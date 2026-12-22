"""Round 7 (decision 14, note N2): the brain's own fetcher of the house server's device list.

It asks a PORT (HousePort) for the raw answers of the house server, joins them into one list (owner_files.Snapshot),
stores the list with its time, and hands it to the policy. The shapes are those a real house server gave in the trial
(design/rev-c/round7/HOUSE-SERVER-TRIAL.md, section 6). The real connection NEEDS THE ROBOT (RobotHousePort): the tests
use a fake server with the same shapes.

Everything that can wait runs in a thread of its own: the port, the join, the write to the disk. The event loop, which
carries the turns, the stop and the heartbeat to the safety controller, only starts a thread and takes a finished list.
A fetch that stalls is given up at a deadline and its late answer is thrown away; a list that is not whole is not used,
and the last good list stays until it is 24 hours old (then the strict reading of N2 begins by itself).
"""
from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
from pathlib import Path

from ..owner_files import ENTITY_RE, MAX_ALIASES, MAX_BYTES, MAX_DEVICES, MAX_MEMBERS, MAX_TEXT, Refused, Snapshot

log = logging.getLogger("risha.house")

MAX_PERIOD_S = 900.0          # N2: at most 15 minutes
DEADLINE_S = 60.0             # for one whole fetch
MAX_ROWS = 20_000             # of one answer of the house server
# Fix round 1 (U7-01): one raw answer, counted as signs of text plus items. The real port must refuse a longer message
# before it reads it (HousePort.MAX_ANSWER_BYTES); the join counts it again, whatever the port is.
MAX_ANSWER = 16_000_000
MAX_ITEMS = 100_000           # of one list or set of fields in an answer
# hidden from the assistant and only ever read: not kept (N2 asks for the devices the server shows; a hidden device that
# can be switched is kept too, because a service called for a whole room reaches it)
READ_ONLY = frozenset({"binary_sensor", "calendar", "device_tracker", "event", "image", "person", "sensor", "sun",
                       "update", "weather", "zone"})
PIECE = 50                    # devices worked on before the event loop gets a turn: a thread, too, holds the interpreter
MAX_STUCK = 2                 # fetches given up whose thread still hangs in the port: at this many, no new one starts


class NeedsRobot(RuntimeError):
    """This port has no real connection until there is a robot in a house."""


class HousePort:
    """What the fetcher asks the house server. `ask` sends one request of the server's websocket interface by its own
    name and returns its `result`; it may block, and it is never called on the event loop. Read-only requests alone."""

    REQUESTS = ("get_states", "config/entity_registry/list", "config/entity_registry/get",
                "config/device_registry/list", "config/area_registry/list", "homeassistant/expose_entity/list")
    MAX_ANSWER_BYTES = MAX_ANSWER      # part of the contract: a longer message is an error before it is parsed

    def ask(self, request: str, **fields):
        raise NotImplementedError


class RobotHousePort(HousePort):
    def ask(self, request: str, **fields):
        raise NeedsRobot("the connection to a real house server needs the robot")


def _text(v) -> str | None:
    if isinstance(v, str) and len(v) > MAX_TEXT:
        raise Refused("a name of the house server longer than a name is")
    return v if isinstance(v, str) and v.strip() else None


def _other_names(v) -> list:
    """The aliases of a device or a room: counted before anything is done with them (U7-01)."""
    if not isinstance(v, (list, tuple, set, frozenset)) or len(v) > MAX_ALIASES:
        raise Refused("a device or a room of the house server with no proper list of other names")
    return sorted(a for a in v if _text(a))                  # a set on the server: no order of its own


def _members(entity: str, attrs: dict) -> list | None:
    """The devices a scene or a group sets, as the server lists them (its state's `entity_id`), or None: it does not say
    (fix round 1, H7-09)."""
    v = attrs.get("entity_id")
    if v is None:
        return None
    if not isinstance(v, (list, tuple)) or len(v) > MAX_MEMBERS or not all(
            isinstance(x, str) and len(x) <= MAX_TEXT and ENTITY_RE.fullmatch(x) for x in v):
        raise Refused("a scene or a group of the house server with no proper list of devices")
    return [x for x in v if x != entity]


class _Counted:
    """The port, each answer counted before it is used: a list too long for one step, or an answer too long as a whole,
    ends the fetch. Counting is done in small steps, so the event loop keeps its turns."""

    def __init__(self, port):
        self.port = port

    def ask(self, request: str, **fields):
        v = self.port.ask(request, **fields)
        left, todo, n = MAX_ANSWER, [v], 0
        while todo:
            x = todo.pop()
            if isinstance(x, (str, bytes)):
                left -= len(x)
            elif isinstance(x, (dict, list, tuple, set, frozenset)):
                if len(x) > MAX_ITEMS:
                    raise Refused("an answer of the house server too long to read")
                left -= len(x)
                todo.extend(x)
                if isinstance(x, dict):
                    todo.extend(x.values())
            if left < 0:
                raise Refused("an answer of the house server too long to read")
            n += 1
            if n % 20_000 == 0:
                time.sleep(0.0005)
        return v


def _rows(v, what: str) -> list:
    if not isinstance(v, list) or len(v) > MAX_ROWS or not all(isinstance(x, dict) for x in v):
        raise Refused(f"the house server's {what} is not a list of rows")
    return v


def build_snapshot(port: HousePort, taken_at: float, go_on=lambda: True) -> Snapshot:
    """One whole device list, or Refused (or the port's own error). `go_on()` false: the fetch was given up."""
    port = _Counted(port)
    states = _rows(port.ask("get_states"), "device list")
    registry = {r.get("entity_id"): r for r in _rows(port.ask("config/entity_registry/list"), "registry")}
    devices = {r.get("id"): r for r in _rows(port.ask("config/device_registry/list"), "hardware list")}
    areas = {r.get("area_id"): r for r in _rows(port.ask("config/area_registry/list"), "room list")}
    try:
        shown = port.ask("homeassistant/expose_entity/list")["exposed_entities"]      # needs an administrator's token
        if not isinstance(shown, dict):
            raise TypeError
    except (NeedsRobot, Refused):
        raise
    except Exception:  # noqa: BLE001 - not allowed to ask: every device then counts as shown (the stricter reading)
        shown = None
    out = []
    for i, st in enumerate(states):
        if i % PIECE == 0:
            time.sleep(0.0005)
        e, attrs = st.get("entity_id"), st.get("attributes")
        if not isinstance(e, str) or "." not in e or not isinstance(attrs, dict):
            raise Refused("a device of the house server with no id or no fields")
        if not go_on():
            raise Refused("given up")
        flags = (shown or {}).get(e)
        exposed = shown is None or bool(isinstance(flags, dict) and flags.get("conversation"))
        if not exposed and e.split(".", 1)[0] in READ_ONLY:
            continue
        if len(out) >= MAX_DEVICES:
            raise Refused("more devices than a house has")
        reg = registry.get(e)
        aliases = []
        if reg is not None:
            more = port.ask("config/entity_registry/get", entity_id=e)
            if not isinstance(more, dict) or not isinstance(more.get("aliases"), list):
                raise Refused("a device of the house server with no list of other names")
            aliases = _other_names(more["aliases"])
        reg = reg or {}
        area_id = reg.get("area_id") or (devices.get(reg.get("device_id")) or {}).get("area_id")
        area = areas.get(area_id) or {}
        out.append({
            "entity_id": e, "name": _text(attrs.get("friendly_name")) or e.split(".", 1)[1].replace("_", " "),
            "registry_name": _text(reg.get("name")) or _text(reg.get("original_name")), "aliases": aliases,
            "area": _text(area.get("name")), "area_id": _text(area_id),
            "area_aliases": _other_names(area.get("aliases") or []), "members": _members(e, attrs),
            "domain": e.split(".", 1)[0], "device_class": _text(attrs.get("device_class")),
            "platform": _text(reg.get("platform")),
            "exposed": exposed})
    if not out:
        raise Refused("the house server shows no device at all")
    return Snapshot(taken_at, sorted(out, key=lambda d: d["entity_id"]))


def store_snapshot(snapshot: Snapshot, path: Path, go_on=lambda: True):
    """Whole or not at all, in a folder only the brain writes."""
    from ..policy import _atomic_write
    head = snapshot.as_json()
    rows = []
    for i, d in enumerate(head.pop("devices")):
        if i % PIECE == 0:
            time.sleep(0.0005)
        rows.append(json.dumps(d, ensure_ascii=False))
    text = json.dumps(head)[:-1] + ', "devices": [\n' + ",\n".join(rows) + "\n]}\n"
    if len(text.encode()) > MAX_BYTES:
        raise Refused("too large to store")
    path.parent.mkdir(mode=0o700, exist_ok=True)          # never the policy folder itself: that is setup's to make
    if go_on():
        _atomic_write(path, text, 0o600)


class HouseFetcher:
    def __init__(self, port: HousePort, path, *, clock, on_snapshot, on_event, period_s: float = MAX_PERIOD_S,
                 deadline_s: float = DEADLINE_S, prepare=None, fits=None):
        """Fix round 2 (HOUSE-R101): with `prepare(snapshot, pause)`, what the policy makes of the list is worked out in the
        fetch's own thread and given to on_snapshot(snapshot, ready); `fits(snapshot, ready)` false on the event loop: the
        owner's table changed in between, so it is worked out again, in a thread again."""
        self.prepare, self.fits = prepare, fits
        self.port, self.path, self.clock = port, Path(path), clock
        self.on_snapshot, self.on_event = on_snapshot, on_event
        self.period_s, self.deadline_s = min(float(period_s), MAX_PERIOD_S), float(deadline_s)
        self._loop: asyncio.AbstractEventLoop | None = None
        self._timer = self._deadline = None
        self._turn = 0                     # the number of the fetch whose answer is wanted; any other is late
        self._running = self._again = False
        self._threads: list[threading.Thread] = []

    def start(self):
        self._loop = asyncio.get_running_loop()
        self._tick()

    def close(self):
        self._turn += 1
        self._running, self._loop = False, None
        for h in (self._timer, self._deadline):
            if h is not None:
                h.cancel()
        self._timer = self._deadline = None

    def _tick(self):
        if self._loop is None:
            return
        self._timer = self._loop.call_later(self.period_s, self._tick)
        self.request("timer")

    def request(self, why: str = ""):
        """Ask for a new list. Returns at once; one fetch at a time."""
        if self._loop is None:
            return
        if self._running:
            self._again = self._again or why == "reload"       # the running one may have begun before the change
            return
        self._threads = [t for t in self._threads if t.is_alive()]
        if len(self._threads) >= MAX_STUCK:
            self._note(False, "the house server hangs")
            return
        self._turn += 1
        self._running = True
        t = threading.Thread(target=self._work, args=(self._loop, self._turn, self.clock()), daemon=True,
                             name="house-devices")
        self._threads.append(t)
        self._deadline = self._loop.call_later(self.deadline_s, self._done, self._turn, None, "no answer in time")
        try:
            t.start()
        except RuntimeError:                                    # no thread to be had
            self._threads.remove(t)
            self._done(self._turn, None, "could not start")

    def _work(self, loop, turn: int, now: float):
        snapshot, why = None, ""
        wanted = lambda: turn == self._turn  # noqa: E731
        try:
            snapshot = build_snapshot(self.port, now, wanted)
            try:
                store_snapshot(snapshot, self.path, wanted)
            except UnicodeEncodeError:                          # half a letter in a name (U7-04): no list to rely on
                snapshot = None
                raise Refused("a text that is not clean text (half a letter)") from None
            except (OSError, Refused) as e:
                why = f"not stored ({e.__class__.__name__})"    # it is still true, and used until the next start
        except NeedsRobot:
            why = "needs the robot"
        except Refused as e:
            why = str(e)
        except BaseException as e:  # noqa: BLE001 - whatever the port raises; never its text, which may hold a secret
            why = f"the house server failed ({e.__class__.__name__})"
        self._hand_over(loop, turn, snapshot, why)

    def _hand_over(self, loop, turn: int, snapshot: Snapshot | None, why: str):
        """The end of the thread's work: what the policy makes of the list, then the event loop takes both."""
        ready = None
        if snapshot is not None and self.prepare is not None:
            try:
                ready = self.prepare(snapshot, lambda: time.sleep(0.0005))
            except Exception as e:  # noqa: BLE001 - never without the list for that
                log.error("house list: %s", type(e).__name__)
                ready = False
        try:
            loop.call_soon_threadsafe(self._done, turn, snapshot, why, ready)
        except RuntimeError:                                    # the loop is closed
            pass

    def _done(self, turn: int, snapshot: Snapshot | None, why: str, ready=None):
        if turn != self._turn or not self._running:
            return
        if snapshot is not None and ready is not False and self.fits is not None and not self.fits(snapshot, ready):
            t = threading.Thread(target=self._hand_over, args=(self._loop, turn, snapshot, why), daemon=True,
                                 name="house-devices")
            self._threads.append(t)
            try:
                t.start()
                return
            except RuntimeError:                                # no thread to be had: the policy works it out as it goes
                self._threads.remove(t)
        self._running = False
        self._turn += 1                                         # a late answer of this fetch is nobody's
        if self._deadline is not None:
            self._deadline.cancel()
            self._deadline = None
        if snapshot is not None:
            self.on_snapshot(snapshot, *([ready or None] if self.prepare is not None else []))
        self._note(snapshot is not None, why, len(snapshot.devices) if snapshot else None)
        if self._again:
            self._again = False
            self.request("reload")

    def _note(self, ok: bool, why: str, devices: int | None = None):
        self.on_event("house_devices_fetched" if ok else "house_devices_not_fetched", why=why or None, devices=devices)
