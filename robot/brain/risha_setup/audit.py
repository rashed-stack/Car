"""setupd's own audit log (design 2.12, CH-26), stamped with the wall clock of the injected Clock.

Two files, both written through the brain's AuditLog class (same line format, mode 0600, retention, tidy):
- `setup/audit_pairing.jsonl`, THE PAIRING RECORD the spec promises the owner (`attempts_logged`): every pairing
  attempt and failure, every unlock, presence action and phone change (PAIRING_KINDS). It is never rotated by the
  lines of other kinds, and an unpaired device cannot push its lines out within the retention days (review S1A-01,
  2026-12-22): it rotates only at 16 MB with 3 old copies kept, and the kinds an unpaired device can repeat
  (ATTEMPT_KINDS) stop being written line by line once the current file holds 4 MB. Past that, the first line of
  each address and kind in an hour is still written in full, for at most CAPPED_PEERS addresses an hour, and the rest
  counted, one summary line per kind and hour (re-check S1A-R103).
- `setup/audit.jsonl`: everything else (refused requests, link and store events, start and stop), rotated as the
  brain's own log (1,000,000 bytes, 3 old copies).
Kinds an unpaired device can send again and again (THROTTLED_KINDS: a refused request, a refused start, a code sent
with no live code, a used code sent again) are written in full at most THROTTLE_FULL times per address and kind per
minute, and for at most THROTTLE_PEERS addresses a minute (counted apart for the two files, so junk requests use up
no place of the pairing record: S1A-R102); the rest are counted and written as one `audit_summary` line per address
and kind when the minute ends (a count, and for refused requests the count and the first path per check), so every
refusal is still accounted for.
KEPT_KINDS are the lines that matter to the owner: wrong codes, lockouts, two devices on one code, phones paired or
approved, unlocks. None of them can be written by an unpaired device at will (each needs a live code, so a crown hold
at the robot, or a paired phone), and each kind has its own places on the page (`page_lines`, S1A-R101), so nothing an
unpaired device sends moves one off it.

Never written: a code, a credential, a token, a key, a Wi-Fi password, a memory text. Callers pass only ids,
counts, reasons and addresses; `record` refuses a field whose name says it is a secret (a guard, tested).
Lines that must come before a store write (pair_ok before the phone store, design 1.5) go through `record_sync`,
which fsyncs the file and has a fault point for the power-cut tests. Appends never follow a symbolic link
(O_NOFOLLOW) and write only to a regular file (review S1A-11)."""
from __future__ import annotations

import datetime as _dt
import json
import logging
import os
import stat
from pathlib import Path

from risha_brain.policy import AuditLog

from . import config as C
from .store import read_plain

log = logging.getLogger(__name__)

PAIRING_KINDS = frozenset((
    "pair_start", "pair_hold", "pair_code_shown", "pair_code_wrong", "pair_no_code", "pair_used_code",
    "pair_lockout", "pair_lockout_end", "pair_ok", "pair_approved", "pair_refused", "pair_pending_dropped",
    "pair_two_devices", "pair_tag_wrong", "pair_window", "pair_window_end", "pair_attempt_ended", "peer_limit",
    "phone_renamed", "phone_removed", "phones_signed_out", "session_lapsed", "lapse_at_start", "unlock", "lock",
    "lock_refused", "unlock_ended", "holder_change", "presence_asked", "presence_ok", "presence_dropped",
    "idle_fingerprint", "pair_finish_refused"))
# What an unpaired device can repeat at will, with no live code and no paired phone. Every OTHER pairing kind is kept:
# a new kind is kept unless it is named here, and test_s1ar101_* proves the list against the running program.
ATTEMPT_KINDS = frozenset(("pair_start", "pair_attempt_ended", "peer_limit", "pair_no_code", "pair_used_code"))
KEPT_KINDS = PAIRING_KINDS - ATTEMPT_KINDS
GENERAL_KINDS = frozenset((
    "setup_start", "setup_stop", "clock_set_back", "request_refused", "answer_sent", "link_up", "link_down",
    "store_fallback", "store_damaged", "clock_jump", "tidy_skipped", "name_conflict", "file_mode_fixed",
    "link_event_refused"))
KINDS = PAIRING_KINDS | GENERAL_KINDS | {"audit_summary"}
THROTTLED_KINDS = frozenset(("request_refused", "peer_limit", "pair_no_code", "pair_used_code"))
SECRET_FIELDS = frozenset(("code", "credential", "cred", "cookie", "token", "key", "password", "secret"))
AUDIT_DAYS_DEFAULT = 30
THROTTLE_WINDOW_S = 60.0
THROTTLE_FULL = 3              # full lines per address and kind per minute
THROTTLE_PEERS = 16            # addresses a minute that get full lines; the rest are counted as "others"
PAIRING_MAX_BYTES = 16_000_000
PAIRING_KEEP = 3
ATTEMPT_CAP_BYTES = 4_000_000  # past this, attempt kinds: one full line per address, kind and hour, the rest counted
CAPPED_WINDOW_S = 3600.0
CAPPED_PEERS = 16              # addresses an hour that still get full lines past the cap
TIDY_EVERY_S = 86400.0         # S1A-R103: lines past their days go daily while setupd runs, not only at its start
PLACES = ("kept", "attempts", "general")
PAGE_LINES = 200               # the newest lines of each place in one answer
KEPT_PER_KIND = 50             # and beside them the newest of every kept kind


def open_append_nofollow(path, mode: int = 0o600) -> int:
    """Open a line file for appending without following a symbolic link; refuse anything but a regular file.
    A file that does not end with a line end gets one first (the brain's open_append rule, M301)."""
    fd = os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise OSError(f"not a regular file: {Path(path).name}")
        if st.st_size and os.pread(fd, 1, st.st_size - 1) != b"\n":
            os.write(fd, b"\n")
    except OSError:
        os.close(fd)
        raise
    return fd


class _LineLog(AuditLog):
    """The brain's AuditLog (line format, rotation, retention tidy), with appends that never follow a link."""

    write_failures = 0

    def tidy(self) -> int:
        """The brain's tidy, but never on anything that is not a plain file (a FIFO would hang it: S1A-R110)."""
        for p in self.files():
            try:
                if not stat.S_ISREG(os.lstat(p).st_mode):
                    return 0
            except OSError:
                continue
        try:
            return super().tidy()
        except OSError:
            log.warning("set-up audit tidy failed (%s)", self.path.name)
            return 0

    def record(self, kind: str, **fields) -> dict:
        entry = {"ts": _dt.datetime.fromtimestamp(self._clock(), _dt.timezone.utc).isoformat(timespec="milliseconds"),
                 "kind": kind}
        entry.update({k: self._trim(v) for k, v in fields.items() if v is not None})
        try:
            self._rotate_if_needed()
            fd = open_append_nofollow(self.path)
            with os.fdopen(fd, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        except OSError:
            self.write_failures += 1
            log.warning("set-up audit write failed (%s)", self.path.name)
        return entry

    def size(self) -> int:
        try:
            return os.lstat(self.path).st_size
        except OSError:
            return 0

    def files(self) -> list:
        return [self.path.with_name(f"{self.path.name}.{i}") for i in range(self.keep, 0, -1)] + [self.path]


class SetupAudit:
    def __init__(self, path, clock, *, retention_days: float = AUDIT_DAYS_DEFAULT, fault=None):
        self.path = Path(path)
        self.pairing_path = self.path.with_name(self.path.stem + "_pairing" + self.path.suffix)
        self.clock = clock
        self.fault = fault
        self.log = _LineLog(self.path, clock=clock.wall, retention_days=retention_days)
        self.pairing = _LineLog(self.pairing_path, clock=clock.wall, retention_days=retention_days,
                                max_bytes=PAIRING_MAX_BYTES, keep=PAIRING_KEEP)
        self._window_start = None
        self._full: dict = {}          # (peer, kind) -> full lines written this window
        self._peers: dict = {}         # file -> the addresses that got full lines this window
        self._counted: dict = {}       # (peer, kind) -> {"count": n, "checks": {check: n}, "routes": {check: path}}
        self._cap_start = None         # the hour of the lines past the cap
        self._cap_full: set = set()    # (peer, kind) written in full this hour
        self._cap_peers: set = set()
        self._cap_counted: dict = {}   # kind -> count this hour
        self._tidied = clock.mono()
        self._wall0, self._boot0 = clock.wall(), clock.boot()      # what the wall clock is measured against
        self._off = 0.0                # how far the wall clock was off that at the last tidy that was due

    # ---- writing
    def _log_for(self, kind: str, of_kind: str | None = None):
        k = of_kind or kind
        return self.pairing if k in PAIRING_KINDS else self.log

    def record(self, kind: str, **fields) -> dict:
        if kind not in KINDS:
            raise ValueError(f"unknown set-up audit kind {kind}")
        bad = SECRET_FIELDS.intersection(fields)
        if bad:
            raise ValueError(f"a secret field may not be audited: {sorted(bad)}")
        self.roll()
        target = self._log_for(kind)
        capped = kind in ATTEMPT_KINDS and target.size() >= ATTEMPT_CAP_BYTES
        peer = str(fields.get("peer") or "-")[:64]
        if capped:
            if (peer, kind) in self._cap_full or (peer not in self._cap_peers
                                                  and len(self._cap_peers) >= CAPPED_PEERS):
                self._cap_counted[kind] = self._cap_counted.get(kind, 0) + 1
                return {"kind": kind, "counted": True, **fields}
            self._cap_full.add((peer, kind))
            self._cap_peers.add(peer)
        elif kind in THROTTLED_KINDS:
            peers = self._peers.setdefault(target.path.name, set())       # each file its own addresses (S1A-R102)
            if peer not in peers and len(peers) >= THROTTLE_PEERS:
                peer = "others"
            n = self._full.get((peer, kind), 0)
            if peer != "others" and n < THROTTLE_FULL:
                self._full[(peer, kind)] = n + 1
                peers.add(peer)
            else:
                c = self._counted.setdefault((peer, kind), {"count": 0, "checks": {}, "routes": {}})
                c["count"] += 1
                if "check" in fields:
                    ck = str(fields["check"])[:32]
                    if ck in c["checks"] or len(c["checks"]) < 16:
                        c["checks"][ck] = c["checks"].get(ck, 0) + 1
                        c["routes"].setdefault(ck, str(fields.get("route") or "-")[:64])
                return {"kind": kind, "counted": True, **fields}
        return target.record(kind, **fields)

    def roll(self, force: bool = False) -> int:
        """End the throttle minute when it is over (or now, with force): one summary line per address and kind
        that had lines not written in full. Called by every record and by setupd's 1 s tick."""
        now = self.clock.mono()
        done = self._roll_capped(now, force)
        if self._window_start is None:
            self._window_start = now
            return done
        if not force and now - self._window_start < THROTTLE_WINDOW_S:
            return done
        counted, self._counted = self._counted, {}
        start = self._window_start
        self._window_start, self._full, self._peers = now, {}, {}
        for (peer, kind), c in sorted(counted.items()):
            fields = {"of_kind": kind, "peer": peer, "count": c["count"], "window_s": round(now - start, 1)}
            if c["checks"]:
                fields["checks"] = dict(sorted(c["checks"].items()))
                fields["routes"] = dict(sorted(c["routes"].items()))
            self._log_for("audit_summary", kind).record("audit_summary", **fields)
        return done + len(counted)

    def _roll_capped(self, now: float, force: bool) -> int:
        """The same for the lines past the 4 MB cap, once an hour (S1A-R103)."""
        if self._cap_start is None:
            self._cap_start = now
        if not force and now - self._cap_start < CAPPED_WINDOW_S:
            return 0
        counted, self._cap_counted = self._cap_counted, {}
        start, self._cap_start = self._cap_start, now
        self._cap_full, self._cap_peers = set(), set()
        for kind, n in sorted(counted.items()):
            self.pairing.record("audit_summary", of_kind=kind, peer="capped", count=n, window_s=round(now - start, 1))
        return len(counted)

    def tidy_if_due(self) -> int | None:
        """Design 2.12, "tidy at start and daily": setupd's 1 s tick calls it (S1A-R103). Counted on mono(), so a
        change of the wall clock neither brings a tidy forward nor holds one back.

        WHAT it deletes goes by the wall clock (the lines' times are of it), so a wall clock that is wrong must not
        decide it alone (S1A-R204: 40 s of a clock 31 days ahead erased the whole pairing record). The wall clock is
        measured against the time that has really passed since setupd started: when it has moved against that by more
        than CLOCK_JUMP_S since the last tidy, this day's tidy is skipped, with an audit line; and as long as it
        stands ahead, the later ones count the days on the time really passed, so a clock set ahead for good never
        shortens them either."""
        if self.clock.mono() - self._tidied < TIDY_EVERY_S:
            return None
        wall = self.clock.wall()
        real = self._wall0 + (self.clock.boot() - self._boot0)
        off, was = wall - real, self._off
        self._off = off
        if abs(off) > C.CLOCK_JUMP_S and abs(off - was) > C.CLOCK_JUMP_S:
            self._tidied = self.clock.mono()
            self.record("tidy_skipped", why="clock_jump", direction="forward" if off > was else "back",
                        size_s=round(abs(off - was), 3))
            return 0
        return self.tidy(min(wall, real))

    def record_sync(self, kind: str, **fields) -> dict:
        if self.fault is not None:
            self.fault("audit", kind)
        entry = self.record(kind, **fields)
        try:
            fd = os.open(self._log_for(kind).path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError:
            pass
        return entry

    # ---- reading
    @staticmethod
    def _read(files) -> list:
        out = []
        for p in files:
            try:
                raw = read_plain(p)
            except OSError:
                continue
            for line in raw.splitlines():
                try:
                    d = json.loads(line.decode("utf-8"))
                except ValueError:
                    continue
                if isinstance(d, dict):
                    out.append(d)
        return out

    def lines(self, group: str | None = None) -> list:
        """Every line of both files and their rotations, oldest first (stable by time). group "pairing" gives the
        pairing record only, "general" the other file only."""
        out = []
        if group in (None, "pairing"):
            out += self._read(self.pairing.files())
        if group in (None, "general"):
            out += self._read(self.log.files())
        out.sort(key=lambda d: str(d.get("ts", "")))
        return out

    @staticmethod
    def place_of(line: dict) -> str:
        """The list on the page a line belongs to; a summary line belongs where the lines it counts do."""
        kind = line.get("of_kind") if line.get("kind") == "audit_summary" else line.get("kind")
        if kind in KEPT_KINDS:
            return "kept"
        return "attempts" if kind in ATTEMPT_KINDS else "general"

    def page_lines(self, group: str) -> list:
        """The lines of one file as the page gets them, newest first, each with `group`, `place` and `id`. The id is
        the line's time and its number among the lines of that time, "<ts>/<n>": a place to page back from that skips
        no line of the same time (S1A-R111)."""
        out, same = [], {}
        for d in self._read((self.pairing if group == "pairing" else self.log).files()):
            ts = str(d.get("ts", ""))
            n = same[ts] = same.get(ts, -1) + 1
            out.append(((ts, n), dict(d, source="setup", group=group, place=self.place_of(d), id=f"{ts}/{n}")))
        out.sort(key=lambda x: x[0], reverse=True)
        return out

    def tidy(self, now: float | None = None) -> int:
        """Lines past their days go, counted back from `now` (the wall clock when not given: the tidy at start)."""
        self._tidied = self.clock.mono()
        clocks = [x._clock for x in (self.log, self.pairing)]
        if now is not None:
            self.log._clock = self.pairing._clock = lambda: now
        try:
            return self.log.tidy() + self.pairing.tidy()
        finally:
            self.log._clock, self.pairing._clock = clocks
