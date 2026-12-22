"""Round 7 (decisions 3, 5, 11, 12 and 14; design/rev-c/round7/DESIGN-SETUP.md 3.5 and 4.2.4 with its dated notes): the
files of the policy folder as the brain reads them, and what the house server's own devices answer to.

The policy folder is setupd's: until the set-up page exists its files are written by hand. So every check the page would
make is made here, and a file that fails one is refused WHOLE: none of its rows applies (Policy.replace_owner_table).

  <policy folder>/connectors.json              the owner's table (written by setup, never writable by the brain)
  <policy folder>/snapshot/house_devices.json  the house server's device list, written by the brain's own fetcher
                                               (app/house_snapshot.py). It has a sub-folder of its own because the brain
                                               must not be able to write in the folder that holds the owner's table.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import stat
from dataclasses import dataclass, field

from . import house_rule

TABLE_FILE = "connectors.json"
SNAPSHOT_FILE = os.path.join("snapshot", "house_devices.json")
# Far more than a real house needs; more is refused. Reading such a file takes the event loop less time than the gap the
# spec allows between two heartbeats (measured: design/rev-c/round7/ROUND-7-SETUP.md, "The house step, brain side").
MAX_BYTES = 1_500_000
MAX_DEVICES = 1500
MAX_TEXT = 300
SNAPSHOT_MAX_AGE_S = 24 * 3600.0       # N2: an older device list gives the strict reading
SNAPSHOT_AHEAD_S = 300.0               # a list "from the future" (a clock set back) is not trusted either

ENTITY_RE = re.compile(r"[a-z_]+\.[a-z0-9_]+")
FEEDS = ("camera_or_recorder", "comfort", "other")
FEEDS_DOMAINS = ("switch", "input_boolean", "light")
NAME_LISTS = ("camera_sources", "plain_sources", "plain_channels")     # of a media_player row
FOOTAGE_KEY = "library_has_footage"    # N3, of a media_player row
MAX_NAMES, MAX_NAME_CHARS = 32, 64


class Refused(ValueError):
    """Why a file is not used, in words fit for the audit log and the owner's notice (never the file's content)."""


# ------------------------------------------------------------------ reading a file once

def _folder_writable(st: os.stat_result) -> bool:
    if st.st_uid == os.geteuid() or st.st_mode & stat.S_IWOTH:
        return True
    return bool(st.st_mode & stat.S_IWGRP) and st.st_gid in {os.getegid(), *os.getgroups()}


def read_json(path, *, writer: str = "setup", check_owner: bool = True):
    """The JSON object in this file. It is opened once, without following a link, and the checks are made on the open
    file. `writer` "setup": the file must be another user's and its folder one the brain cannot write in. "brain": the
    brain's own file, or one of the policy folder's owner. Raises Refused; a pipe or a device never blocks the caller."""
    path = os.fspath(path)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    except OSError as e:
        raise Refused(f"unreadable ({e.__class__.__name__})") from None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise Refused("not an ordinary file")
        if check_owner:
            folder = os.stat(os.path.dirname(path) or ".")
            if st.st_mode & 0o022:
                raise Refused("writable by group or others")
            if writer == "setup":
                if st.st_uid == os.geteuid():
                    raise Refused("owned by the user the brain runs as (it could widen its own permissions)")
                if _folder_writable(folder):
                    raise Refused("its folder is writable by the user the brain runs as")
            else:
                above = os.stat(os.path.dirname(os.path.dirname(path)) or ".")
                if st.st_uid not in (os.geteuid(), above.st_uid) or folder.st_mode & 0o022:
                    raise Refused("owned by another user, or in a folder others can write in")
        if st.st_size > MAX_BYTES:
            raise Refused("too large")
        with os.fdopen(os.dup(fd), "rb") as f:
            raw = f.read(MAX_BYTES + 1)
    except OSError as e:
        raise Refused(f"unreadable ({e.__class__.__name__})") from None
    finally:
        os.close(fd)

    def once(pairs):
        out = dict(pairs)
        if len(out) != len(pairs):
            raise Refused("a key written twice")
        return out
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=once)
    except Refused:
        raise
    except (ValueError, RecursionError):
        raise Refused("unreadable (not whole JSON)") from None
    if not isinstance(data, dict):
        raise Refused("not a set of named fields")
    return data


# ------------------------------------------------------------------ the owner's table

@dataclass
class OwnerTable:
    servers: dict = field(default_factory=dict)
    house: dict = field(default_factory=dict)
    guests: bool | None = None
    owner_name: str | None = None
    money_servers: frozenset = frozenset()


def _name_ok(x) -> bool:
    return isinstance(x, str) and 1 <= len(x.strip()) and len(x) <= MAX_NAME_CHARS and x.isprintable()


def check_answers(entity: str, row: dict):
    """The round 7 keys of one row: the right kind of value, on the right kind of device. Raises Refused."""
    domain = house_rule.domain_of(entity)
    if "feeds" in row:
        if domain not in FEEDS_DOMAINS:
            raise Refused(f"feeds on {entity}, which is no plug or switch")
        if not isinstance(row["feeds"], str) or row["feeds"] not in FEEDS:
            raise Refused(f"a feeds answer of {entity} that is not on the list")
    for k in NAME_LISTS + (FOOTAGE_KEY,):
        if k in row and domain != "media_player":
            raise Refused(f"{k} on {entity}, which is no player")
    for k in NAME_LISTS:
        if k in row and not (isinstance(row[k], list) and len(row[k]) <= MAX_NAMES and all(map(_name_ok, row[k]))):
            raise Refused(f"{k} of {entity} is not a list of at most {MAX_NAMES} short names")
    if FOOTAGE_KEY in row and not isinstance(row[FOOTAGE_KEY], bool):
        raise Refused(f"{FOOTAGE_KEY} of {entity} is not true or false")


def _money_servers(data: dict) -> frozenset:
    ms = data.get("money_servers", [])
    if not isinstance(ms, list) or not all(isinstance(x, str) and x.strip() for x in ms):
        raise Refused("money_servers is not a list of names")
    return frozenset(x.strip().lower() for x in ms)


def check_new_keys(data: dict) -> frozenset:
    """For the in-process door (Policy.load_owner_table), which reads the older keys as leniently as it always did:
    only the round 7 keys are checked. Returns the money servers."""
    for e, row in (data.get("house") or {}).items():
        if isinstance(row, dict):
            check_answers(str(e), row)
    return _money_servers(data)


def parse_table(data: dict, locked) -> OwnerTable:
    """The whole table, checked, or Refused. `locked(entity, row)`: the policy's own test of a device that is security
    whatever its row says."""
    out = OwnerTable(money_servers=_money_servers(data))
    servers, house = data.get("servers", {}), data.get("house", {})
    if not isinstance(servers, dict) or not all(isinstance(t, dict) for t in servers.values()):
        raise Refused("servers is not a table of tool rows")
    for srv, tools in servers.items():
        if any(v not in ("allow", "confirm", "never") if isinstance(v, str) else True for v in tools.values()):
            raise Refused(f"a tool row of {srv[:40]} that is not allow, confirm or never")
        out.servers[srv] = dict(tools)
    if not isinstance(house, dict):
        raise Refused("house is not a table of device rows")
    for e, row in house.items():
        if not ENTITY_RE.fullmatch(e):
            raise Refused(f"a house row whose name is no device id ({e[:40]})")
        if not isinstance(row, dict):
            raise Refused(f"the row of {e} is not a set of named fields")
        if row.get("class") not in (None, "comfort", "security"):
            raise Refused(f"the class of {e} is not comfort or security")
        for k in ("device_class", "name", "area"):
            if row.get(k) is not None and not (isinstance(row[k], str) and len(row[k]) <= MAX_TEXT):
                raise Refused(f"the {k} of {e} is not a text")
        devs = row.get("devices")
        if devs is not None and not (isinstance(devs, list) and all(isinstance(d, str) for d in devs)):
            raise Refused(f"the devices of {e} are not a list of device ids")
        check_answers(e, row)
        out.house[e] = dict(row)
    for e, row in out.house.items():
        if row.get("class") == "comfort" and _forbidden_move(e, out.house, locked):
            raise Refused(f"{e} may not be moved to comfort")
    for k, kind in (("guests_may_use_comfort", bool), ("owner_name", str)):
        if data.get(k) is not None and not isinstance(data[k], kind):
            raise Refused(f"{k} is of the wrong kind")
    out.guests = data.get("guests_may_use_comfort")
    out.owner_name = (data.get("owner_name") or "").strip()[:40] or None
    return out


def _forbidden_move(e: str, house: dict, locked, depth: int = 0) -> bool:
    """What the owner may not move to comfort (design 4.2.1): a device of a security domain or class, a plug that feeds
    a camera or a recorder, a scene that does not list its devices or sets one that is not a comfort row."""
    row = house.get(e)
    if row is None or row.get("class") != "comfort" or locked(e, row) or row.get("feeds") == "camera_or_recorder":
        return True
    if house_rule.domain_of(e) == "scene":
        devs = row.get("devices") or []
        return not devs or depth > 3 or any(_forbidden_move(d, house, locked, depth + 1) for d in devs)
    return False


# ------------------------------------------------------------------ the house server's device list (N2)

_TEXTS = ("name", "registry_name", "area", "area_id", "domain", "device_class", "platform")
_LISTS = ("aliases", "area_aliases")
_FLAG = "exposed"                      # false: the house server does not show it to its assistant; absent: it may


def _fold(text: str) -> str:
    """As the real server compares names (trial, section 2 (b)): trimmed and case-folded."""
    return text.strip().casefold()


def _loose(text: str) -> str:
    """The same with spaces and punctuation out: used only to find MORE devices that may answer, never fewer."""
    return house_rule.camera_fold(text)


class Snapshot:
    """The house server's device list at one moment. Checked when built; never changed after."""

    def __init__(self, taken_at: float, devices: list):
        if not isinstance(devices, list) or len(devices) > MAX_DEVICES:
            raise Refused("the device list is not a list of a house's devices")
        self.taken_at, self.devices = float(taken_at), devices
        self._names: dict[str, set] = {}
        self._loose: dict[str, set] = {}
        self._areas: dict[str, set] = {}
        self._own: dict[str, list] = {}
        self._hidden: set = set()
        for d in devices:
            e = d.get("entity_id") if isinstance(d, dict) else None
            if not isinstance(e, str) or not ENTITY_RE.fullmatch(e) or e in self._own:
                raise Refused("a device with no id of its own in the device list")
            if any(d.get(k) is not None and not (isinstance(d[k], str) and len(d[k]) <= MAX_TEXT) for k in _TEXTS) \
                    or any(not isinstance(d.get(k) or [], list) or any(
                        not isinstance(x, str) or len(x) > MAX_TEXT for x in d.get(k) or []) for k in _LISTS):
                raise Refused("a device in the device list with a field of the wrong kind")
            if d.get(_FLAG) not in (None, True, False):
                raise Refused("a device in the device list with a field of the wrong kind")
            if d.get(_FLAG) is False:
                self._hidden.add(e)
            names = [x for x in [d.get("name"), d.get("registry_name"), *(d.get("aliases") or [])] if x and x.strip()]
            self._own[e] = names
            for n in names:
                self._names.setdefault(_fold(n), set()).add(e)
            for n in names + [e]:
                self._loose.setdefault(_loose(n), set()).add(e)
            for a in [d.get("area"), d.get("area_id"), *(d.get("area_aliases") or [])]:
                if a and a.strip():
                    self._areas.setdefault(_loose(a), set()).add(e)

    @classmethod
    def from_json(cls, data: dict) -> "Snapshot":
        try:
            at = _dt.datetime.fromisoformat(data["taken_at"])
            if at.tzinfo is None:
                raise ValueError("no time zone")
            return cls(at.timestamp(), data["devices"])
        except (KeyError, TypeError, ValueError, OverflowError) as e:
            raise e if isinstance(e, Refused) else Refused("a device list with no time or no devices") from None

    def as_json(self) -> dict:
        at = _dt.datetime.fromtimestamp(self.taken_at, _dt.timezone.utc)
        return {"format": 1, "taken_at": at.isoformat(timespec="seconds"), "devices": self.devices}

    def answering(self, raw: str) -> tuple[set, set]:
        """(exact, near): every device that answers to this name on the house server (the exact id, or a name of its own), and those
        with every device whose name differs from it only in spaces or punctuation."""
        exact = set(self._names.get(_fold(raw), ())) | ({raw} if raw in self._own else set())
        return exact, exact | (self._loose.get(_loose(raw), set()) if _loose(raw) else set())

    def in_area(self, raw: str, domains) -> set:
        """The devices of this room: every one the assistant may reach, and of the others those of the domains the call
        acts on (a service called for a whole room reaches them too; a room's hidden battery sensors do not count)."""
        return {e for e in self._areas.get(_loose(raw), ())
                if e not in self._hidden or house_rule.domain_of(e) in domains}

    def names_of(self, entity: str) -> list:
        return self._own.get(entity, [])


class HouseNames:
    """What a name or an area in a call reaches on the house server, for a table of the policy folder. With no fresh
    device list only a row's exact id in the name field is sure (N2)."""

    def __init__(self, snapshot: Snapshot | None, now: float, is_comfort):
        self.snapshot, self.is_comfort = snapshot, is_comfort
        self.fresh = snapshot is not None and -SNAPSHOT_AHEAD_S <= now - snapshot.taken_at <= SNAPSHOT_MAX_AGE_S

    def name_doubt(self, raw: str, entity: str) -> str:
        """"" when this name surely reaches this device and no other; else why not."""
        if not self.fresh:
            return "" if raw == entity else "a name, with no fresh device list of the house to check it"
        exact, near = self.snapshot.answering(raw)
        if exact == {entity} and near == {entity}:
            return ""
        return "a name that the house's own device list does not give to that one device"

    def area_doubt(self, raw: str, domains) -> str:
        """"" when every device the house has in this area is a comfort row of these domains; else why not."""
        if not self.fresh:
            return "a room, with no fresh device list of the house to check it"
        devs = self.snapshot.in_area(raw, domains)
        if devs and all(house_rule.domain_of(e) in domains and self.is_comfort(e) for e in devs):
            return ""
        return "a room that holds other devices too on the house's own device list"
