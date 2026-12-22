"""The injectable clock (design 2.14) and the lapse clock (1.6, DS04, DC02).

Every module of risha_setup takes a Clock; nothing else in the package reads the time (a static test greps for it).
- mono(): the monotonic clock the robot's processes share (CLOCK_MONOTONIC); the short windows (code, ring, fresh
  unlock, lockout, presence) and the `started` and `expires` times of link events are on it.
- boot(): CLOCK_BOOTTIME, which also counts suspend; only the lapse clock counts on it.
- wall(): the wall clock, for display and for the time switched off (once, at start).
Design 2.2 names mono() as CLOCK_BOOTTIME; mindd stamps its events on CLOCK_MONOTONIC (3.3), so the two readings
are kept apart here and the lapse clock takes the one that counts suspend (recorded in ROUND-7-SETUP.md)."""
from __future__ import annotations

import json
import math
import time

from . import config as C


class Clock:
    def mono(self) -> float:
        raise NotImplementedError

    def boot(self) -> float:
        raise NotImplementedError

    def wall(self) -> float:
        raise NotImplementedError

    def real(self) -> float:
        """Real elapsed seconds (CLOCK_MONOTONIC), also under a FakeClock: only for how long an ANSWER takes
        (the floor of /api/pair/code, review S1A-06), never for a rule of the state machine."""
        return time.clock_gettime(time.CLOCK_MONOTONIC)


class SystemClock(Clock):
    def mono(self) -> float:
        return time.clock_gettime(time.CLOCK_MONOTONIC)

    def boot(self) -> float:
        return time.clock_gettime(getattr(time, "CLOCK_BOOTTIME", time.CLOCK_MONOTONIC))

    def wall(self) -> float:
        return time.clock_gettime(time.CLOCK_REALTIME)


class FakeClock(Clock):
    """Tests: advance(s) moves every reading; set_wall(t) moves only the wall reading (a set-back or a jump)."""

    def __init__(self, wall: float = 1_800_000_000.0, mono: float = 1000.0):
        self._wall, self._mono = float(wall), float(mono)

    def mono(self) -> float:
        return self._mono

    def boot(self) -> float:
        return self._mono

    def wall(self) -> float:
        return self._wall

    def advance(self, s: float) -> None:
        self._mono += float(s)
        self._wall += float(s)

    def set_wall(self, t: float) -> None:
        self._wall = float(t)


class LapseClock:
    """The 90 days are counted in counted seconds: boot-clock time while setupd runs, plus, once at start, the time
    the robot was off as the wall clock shows it then (never negative). A wall jump while running changes nothing but
    writes `clock_jump`. Saved once a minute and at stop with a previous copy; both copies bad: counted restarts at
    the largest last_used_counted of the phone store (no phone lapses because of the lost file)."""

    def __init__(self, clock: Clock, path, *, audit=None, store_floor=None, fault=None):
        from . import store
        self._store = store
        self.clock, self.path, self.audit, self.fault = clock, path, audit, fault
        data, how = store.read_json(path, _clock_ok)
        wall = clock.wall()
        self.start_gap = 0.0
        if data is None:
            floor = float(store_floor() if store_floor else 0.0)
            counted, saved_wall = floor, wall
            if how == "bad" and audit:
                audit.record("store_fallback", file="clock.json", counted_from="phone_store")
        else:
            counted, saved_wall = float(data["counted"]), float(data["wall_at_save"])
            if how == "prev" and audit:
                audit.record("store_fallback", file="clock.json", counted_from="prev")
        if wall < saved_wall and audit:
            audit.record("clock_jump", direction="back", size_s=round(saved_wall - wall, 3), at="start")
        self.start_gap = max(0.0, wall - saved_wall)
        self._base = counted + self.start_gap
        self._boot0 = clock.boot()
        self._mono_at_save = clock.mono()
        self._wall_at_save = wall
        self.save()

    def counted(self) -> float:
        return self._base + (self.clock.boot() - self._boot0)

    def save(self) -> None:
        wall, mono = self.clock.wall(), self.clock.mono()
        predicted = self._wall_at_save + (mono - self._mono_at_save)
        if abs(wall - predicted) > C.CLOCK_JUMP_S and self.audit:
            self.audit.record("clock_jump", direction="forward" if wall > predicted else "back",
                              size_s=round(abs(wall - predicted), 3))
        self._store.write_atomic(self.path, json.dumps({"counted": self.counted(), "wall_at_save": wall}).encode(),
                                 0o600, keep_prev=True, fault=self.fault)
        self._wall_at_save, self._mono_at_save = wall, mono


def _clock_ok(d) -> bool:
    return (isinstance(d, dict) and isinstance(d.get("counted"), (int, float)) and not isinstance(d.get("counted"), bool)
            and isinstance(d.get("wall_at_save"), (int, float)) and not isinstance(d.get("wall_at_save"), bool)
            and math.isfinite(d["counted"]) and math.isfinite(d["wall_at_save"])     # review S1A-12: no Infinity
            and d["counted"] >= 0)
