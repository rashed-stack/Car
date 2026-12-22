"""Round 7 (decisions 3, 5, 11, 12 and 14; design/rev-c/round7/DESIGN-SETUP.md 3.5 and 4.2.4 with its dated notes): the
files of the policy folder as the brain reads them, and what the house server's own devices answer to.

The policy folder is setupd's: until the set-up page exists its files are written by hand. So every check the page would
make is made here, and a file that fails one is refused WHOLE: none of its rows applies (Policy.prepare_policy_folder).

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
from functools import lru_cache

from . import house_rule

TABLE_FILE = "connectors.json"
SNAPSHOT_FILE = os.path.join("snapshot", "house_devices.json")
# Far more than a real house needs; more is refused. Reading such a file takes the event loop less time than the gap the
# spec allows between two heartbeats (measured: design/rev-c/round7/ROUND-7-SETUP.md, "The house step, brain side").
MAX_BYTES = 900_000                    # of the device list (fix round 1: was 1_500_000)
MAX_DEVICES = 1500
MAX_TEXT = 300
# Fix round 1 (U7-01, U7-02): hard limits, looked at before any work is done on what they limit; over one of them the
# file or the list is refused whole. Chosen by measurement (ROUND-7-SETUP.md, "fix round 1": the largest input accepted
# and the longest time it held the event loop).
MAX_ALIASES = 32                       # other names of one device, and of one room
MAX_ALIASES_ALL = 2000                 # and of the whole list
MAX_HOUSE_ROWS = 1000                  # device rows of the owner's table
MAX_MEMBERS = 250                      # devices of one scene or group
MAX_MEMBERS_ALL = 5000                 # and of the whole file or list
MAX_SCENE_LEVELS = 4                   # a scene in a scene in a scene in a scene
MAX_TABLE_BYTES = 750_000
MAX_NAMES_ALL = 250                    # names of inputs, apps and channels (NAME_LISTS) in the whole file
MAX_TOOL_ROWS = 5000                   # of all servers
MAX_MONEY_SERVERS = 1000               # fix round 2 (HOUSE-R101)
SNAPSHOT_MAX_AGE_S = 24 * 3600.0       # N2: an older device list gives the strict reading
SNAPSHOT_AHEAD_S = 300.0               # a list "from the future" (a clock set back) is not trusted either

ENTITY_RE = re.compile(r"[a-z_]+\.[a-z0-9_]+")
FEEDS = ("camera_or_recorder", "comfort", "other")
FEEDS_DOMAINS = ("switch", "input_boolean", "light")
NAME_LISTS = ("camera_sources", "plain_sources", "plain_channels")     # of a media_player row
FOOTAGE_KEY = "library_has_footage"    # N3, of a media_player row
MAX_NAMES, MAX_NAME_CHARS = 32, 64
# Fix round 1 (U7-03, H7-07): the keys of the owner's table, by level (design 2.3.1 and 4.2.4). At the product's door
# (parse_table) any other key refuses the file; at the in-process door (check_new_keys) only a key that is new in round
# 7 in a wrong place does, because an older table may carry notes of its own.
TOP_KEYS = ("servers", "house", "guests_may_use_comfort", "owner_name", "money_servers")
ROW_KEYS = ("class", "device_class", "name", "area", "devices", "feeds", *NAME_LISTS, FOOTAGE_KEY)
NEW_ROW_KEYS = ("feeds", *NAME_LISTS, FOOTAGE_KEY)
NEW_KEYS = ("money_servers", *NEW_ROW_KEYS)
# known keys that are never the name of a server or of a tool ("name", "devices" or "feeds" could be a tool's, or a news
# server's; a `feeds` answer written there is no allow, confirm or never, and is refused for that)
_NEVER_A_TOOL = ("money_servers", *NAME_LISTS, FOOTAGE_KEY, "guests_may_use_comfort", "owner_name", "device_class")
_KEY_RE = re.compile(r"[a-z_]{1,32}")


class Refused(ValueError):
    """Why a file is not used, in words fit for the audit log and the owner's notice. The reason names a key, the level
    or the row's number, and the kind of fault. It quotes nothing else of the file: no value, no name, no device id."""


def _key(k) -> str:
    """A key as a reason may name it: only when it looks like a key of this file."""
    return k if isinstance(k, str) and _KEY_RE.fullmatch(k) else "a key of another form"


@lru_cache(maxsize=2 * MAX_TOOL_ROWS)
def server_fold(name) -> str:
    """Fix round 1 (U7-06): a server's name as tool names are made: every run of signs that are no Latin letter or digit
    is one underscore; case and outer underscores do not count. A name with no Latin letter or digit folds to ""."""
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


@lru_cache(maxsize=4)
def money_folds(marked: frozenset) -> frozenset:
    """The servers the owner marked as a shop or a bank, folded; one marked as "mcp__bank" is the server "bank" too."""
    out = {server_fold(m) for m in marked}
    return frozenset(out | {m[len("mcp_"):] for m in out if m.startswith("mcp_")})


# Fix round 2 (HOUSE-R102): the tool rows are compared folded when a table is loaded.
_STRICTNESS = {"allow": 0, "confirm": 1, "never": 2}


def own_tools() -> dict:
    """{server: its tools} of the robot's own servers, the tools the brain knows by name."""
    from .tool_motion import OWN_SERVERS, declarations
    return {srv: tuple(declarations()["servers"].get(srv, ())) for srv in OWN_SERVERS}


def own_name(srv: str, tool: str) -> tuple[str, str | None] | None:
    """(the robot's own server, its tool or None: no tool of it) that a tool row means, however it is written ("Memory",
    "mcp__memory", "Recall", "mcp__memory__recall"); None for a row of any other server."""
    s = server_fold(srv).removeprefix("mcp_")
    known = own_tools().get(s)
    if known is None:
        return None
    t = server_fold(tool).removeprefix("mcp_").removeprefix(s + "_")
    return s, next((k for k in known if server_fold(k) == t), None)


def fronted(tool) -> tuple[str, str] | None:
    """Fix round 3 (HOUSE-R204): (server, tool) of a tool row whose tool is written in full, mcp__<server>__<tool>; None for
    any other. The tool's own name is the last part, as the brain reads a tool's name in a call."""
    parts = str(tool).strip().split("__")
    if len(parts) < 3 or parts[0].lower() != "mcp" or not all(parts):
        return None
    return "__".join(parts[1:-1]), parts[-1]


def _server_name(srv) -> str:
    return _same_name(srv).removeprefix("mcp_")


def _same_name(text: str) -> str:
    """Two names that are one name to a reader: any case, spaces and signs; the letters of every alphabet count."""
    return re.sub(r"[\W_]+", "_", str(text).casefold()).strip("_") or str(text)


def _row_name(srv: str, tool: str) -> tuple[str, str]:
    own = own_name(srv, tool)
    if own and own[1]:
        return own
    front = fronted(tool)
    return _row_name(*front) if front else (_server_name(srv), _same_name(tool))


def strictest_spelling(servers: dict) -> dict:
    """The in-process door: of several rows of one file that are the same tool written in several ways, each gets the
    strictest answer among them. Rows written once stay as they are."""
    groups: dict[tuple, list] = {}
    for srv, tools in servers.items():
        for tool in tools:
            groups.setdefault(_row_name(srv, tool), []).append((srv, tool))
    out = {srv: dict(tools) for srv, tools in servers.items()}
    for rows in groups.values():
        if len(rows) > 1:
            most = max((servers[s][t] for s, t in rows), key=_STRICTNESS.get)
            for s, t in rows:
                out[s][t] = most
    return out


def lay_own_rows(in_force: dict, servers: dict):
    """A row for one of the robot's own tools that is written another way ("Memory": {"Recall": "never"}) counts for that
    tool when it is stricter than what is in force: such a spelling never makes anything looser, as an allow of any other
    server is read exactly (U7-06). Fix round 3 (HOUSE-R204): so does a row whose tool is written in full, for the
    server in front (for a server that is not the robot's own: Policy._fold_tools)."""
    for srv, tools in servers.items():
        for tool, v in tools.items():
            front = fronted(tool)
            own = own_name(*front) if front and own_name(srv, tool) is None else own_name(srv, tool)
            if own is None or own[1] is None or own == (srv, tool):
                continue
            row = in_force.setdefault(own[0], {})
            if _STRICTNESS[v] > _STRICTNESS.get(row.get(own[1]), 0 if own[1] in row else 1):
                row[own[1]] = v


def servers_of_tool(tool_name: str) -> set:
    """Every server a tool name mcp__<server>__<tool> may belong to, folded (a server's own name may hold "__")."""
    rest = tool_name[len("mcp__"):] if tool_name.startswith("mcp__") else ""
    return {server_fold(rest[:i]) for i in range(len(rest) - 1) if rest[i:i + 2] == "__"}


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
        limit = MAX_TABLE_BYTES if writer == "setup" else MAX_BYTES
        if st.st_size > limit:
            raise Refused("too large")
        with os.fdopen(os.dup(fd), "rb") as f:
            raw = f.read(limit + 1)
        if len(raw) > limit:                              # it grew while it was read
            raise Refused("too large")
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
        if b"\\u" in raw:                                  # the only way half a letter gets into a decoded text
            json.dumps(data, ensure_ascii=False).encode("utf-8")
    except Refused:
        raise
    except UnicodeEncodeError:                            # fix round 1 (U7-04)
        raise Refused("a text that is not clean text (half a letter)") from None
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


def check_answers(entity: str, row: dict, where: str = "a device row"):
    """The round 7 keys of one row: the right kind of value, on the right kind of device. Raises Refused."""
    domain = house_rule.domain_of(entity)
    if "feeds" in row:
        if domain not in FEEDS_DOMAINS:
            raise Refused(f"feeds in {where}, which is no plug or switch")
        if not isinstance(row["feeds"], str) or row["feeds"] not in FEEDS:
            raise Refused(f"feeds in {where} is not one of its answers")
    for k in NAME_LISTS + (FOOTAGE_KEY,):
        if k in row and domain != "media_player":
            raise Refused(f"{k} in {where}, which is no player")
    for k in NAME_LISTS:
        if k in row and not (isinstance(row[k], list) and len(row[k]) <= MAX_NAMES and all(map(_name_ok, row[k]))):
            raise Refused(f"{k} in {where} is not a list of at most {MAX_NAMES} short names")
    if FOOTAGE_KEY in row and not isinstance(row[FOOTAGE_KEY], bool):
        raise Refused(f"{FOOTAGE_KEY} in {where} is not true or false")


def _money_servers(data: dict, most: int | None = None) -> frozenset:
    ms = data.get("money_servers", [])
    if not isinstance(ms, list) or not all(isinstance(x, str) and x.strip() for x in ms):
        raise Refused("money_servers is not a list of names")
    if most is not None and len(ms) > most:
        raise Refused(f"money_servers has more than {most} names")
    return frozenset(x.strip().lower() for x in ms)


def _new_key_out_of_place(v, depth: int = 0, keys=NEW_KEYS) -> str | None:
    """A round 7 key anywhere inside this value."""
    if depth > 20:
        return None
    if isinstance(v, dict):
        for k, x in v.items():
            if k in keys:
                return k
            found = _new_key_out_of_place(x, depth + 1, keys)
            if found:
                return found
    elif isinstance(v, list):
        for x in v:
            found = _new_key_out_of_place(x, depth + 1, keys)
            if found:
                return found
    return None


def check_new_keys(data: dict) -> frozenset:
    """For the in-process door (Policy.load_owner_table), which reads the older keys as leniently as it always did, and
    passes over keys it does not know: only the round 7 keys are checked, their values and (fix round 1, U7-03) their
    place. Returns the money servers."""
    for k, v in data.items():
        if k in NEW_ROW_KEYS:
            raise Refused(f"{k} at the top of the file, where it is not read")
        if k in ("house", "money_servers"):
            continue
        # a server or a tool of an older table may be called "feeds"
        found = _new_key_out_of_place(v, keys=[x for x in NEW_KEYS if x != "feeds"] if k == "servers" else NEW_KEYS)
        if found:
            raise Refused(f"{found} {'among the servers' if k == 'servers' else 'inside another key'}, where it is not read")
    for n, (e, row) in enumerate((data.get("house") or {}).items(), 1):
        if e in NEW_KEYS:
            raise Refused(f"{e} among the device rows, where it is not read")
        if isinstance(row, dict):
            for k, v in row.items():
                found = k if k == "money_servers" else _new_key_out_of_place(v)
                if found:
                    raise Refused(f"{found} in device row {n}, where it is not read")
            check_answers(str(e), row, f"device row {n}")
    return _money_servers(data)


def _only_keys(d: dict, keys, where: str):
    for k in d:
        if k not in keys:
            known = k in TOP_KEYS or k in ROW_KEYS
            raise Refused(f"{_key(k)} {where}, " + ("where it is not read" if known else "which the brain does not know"))


def _servers(servers) -> dict:
    if not isinstance(servers, dict) or not all(isinstance(t, dict) for t in servers.values()):
        raise Refused("servers is not a table of tool rows")
    if sum(map(len, servers.values())) > MAX_TOOL_ROWS or len(servers) > MAX_TOOL_ROWS:
        raise Refused("more tool rows than the brain reads")
    out, seen, rows = {}, {}, 0
    for n, (srv, tools) in enumerate(servers.items(), 1):
        if srv in _NEVER_A_TOOL:
            raise Refused(f"{srv} among the servers, where it is not read")
        if ENTITY_RE.fullmatch(srv) and house_rule.domain_of(srv) in house_rule.HOUSE_DOMAINS:
            raise Refused(f"server {n} is a device, which belongs in house")
        for tool, v in tools.items():
            if tool in _NEVER_A_TOOL:
                raise Refused(f"{tool} among the tool rows of server {n}, where it is not read")
            if not isinstance(v, str) or v not in ("allow", "confirm", "never"):
                raise Refused(f"a tool row of server {n} is not allow, confirm or never")
            own, front = own_name(srv, tool), fronted(tool)
            if front and _server_name(front[0]) != _server_name(srv):             # HOUSE-R204
                raise Refused(f"a tool row of server {n} names a tool of another server")
            if own is not None and own[1] is None:           # HOUSE-R102: misspelt, until proven otherwise
                raise Refused(f"a tool row of server {n} names no tool that the robot's own {own[0]} has")
            first = seen.setdefault(_row_name(srv, tool), n)
            if first != n or len(seen) != (rows := rows + 1):
                raise Refused(f"two tool rows (server {first} and server {n}) are one tool written in two ways")
        out[srv] = dict(tools)
    return out


def parse_table(data: dict, locked) -> OwnerTable:
    """The whole table, checked, or Refused. `locked(entity, row)`: the policy's own test of a device that is security
    whatever its row says."""
    _only_keys(data, TOP_KEYS, "at the top of the file")
    out = OwnerTable(money_servers=_money_servers(data, MAX_MONEY_SERVERS))
    out.servers = _servers(data.get("servers", {}))
    house = data.get("house", {})
    if not isinstance(house, dict):
        raise Refused("house is not a table of device rows")
    if len(house) > MAX_HOUSE_ROWS:
        raise Refused("more device rows than a house has")
    names = members = 0
    for n, (e, row) in enumerate(house.items(), 1):
        where = f"device row {n}"
        if not ENTITY_RE.fullmatch(e):
            raise Refused(f"{where} is not named by a device id")
        if not isinstance(row, dict):
            raise Refused(f"{where} is not a set of named fields")
        _only_keys(row, ROW_KEYS, f"in {where}")
        if row.get("class") not in (None, "comfort", "security"):
            raise Refused(f"class in {where} is not comfort or security")
        for k in ("device_class", "name", "area"):
            if row.get(k) is not None and not (isinstance(row[k], str) and len(row[k]) <= MAX_TEXT):
                raise Refused(f"{k} in {where} is not a text of at most {MAX_TEXT} signs")
        devs = row.get("devices")
        if devs is not None:
            if house_rule.domain_of(e) not in house_rule.COLLECTIONS:           # fix round 2 (HOUSE-R103)
                raise Refused(f"devices in {where}, which is no scene or group, where it is not read")
            if not isinstance(devs, list) or len(devs) > MAX_MEMBERS or not all(isinstance(d, str) for d in devs):
                raise Refused(f"devices in {where} is not a list of at most {MAX_MEMBERS} device ids")
            members += len(devs)
        check_answers(e, row, where)
        names += sum(len(row.get(k) or ()) for k in NAME_LISTS)
        if names > MAX_NAMES_ALL or members > MAX_MEMBERS_ALL:
            raise Refused("more names or devices in lists than the brain reads")
        out.house[e] = dict(row)
    _check_moves(out.house, locked)
    for k, kind in (("guests_may_use_comfort", bool), ("owner_name", str)):
        if data.get(k) is not None and not isinstance(data[k], kind):
            raise Refused(f"{k} is of the wrong kind")
    out.guests = data.get("guests_may_use_comfort")
    out.owner_name = (data.get("owner_name") or "").strip()[:40] or None
    return out


def _check_moves(house: dict, locked):
    """What the owner may not move to comfort (design 4.2.1): a device of a security domain or class, a plug that feeds
    a camera or a recorder, a scene or (fix round 1, H7-09) a group that does not list its devices or sets one that is
    not a comfort row. And scenes in scenes deeper than MAX_SCENE_LEVELS (a circle too) refuse the file. Every row is
    worked out once (U7-02): the work is as long as the file."""
    number = {e: n for n, e in enumerate(house, 1)}
    levels: dict[str, int] = {}
    fine: dict[str, bool] = {}

    def level(e: str, depth: int) -> int:
        if e not in levels:
            row = house.get(e)
            if row is None or house_rule.domain_of(e) not in house_rule.COLLECTIONS:
                levels[e] = 0
            elif depth >= MAX_SCENE_LEVELS:
                raise Refused(f"device row {number[e]}: scenes or groups inside each other deeper than {MAX_SCENE_LEVELS}")
            else:
                here = 1 + max((level(d, depth + 1) for d in row.get("devices") or ()), default=0)
                if here > MAX_SCENE_LEVELS:
                    raise Refused(f"device row {number[e]}: scenes or groups inside each other deeper than "
                                  f"{MAX_SCENE_LEVELS}")
                levels[e] = here
        return levels[e]

    def may(e: str) -> bool:
        if e not in fine:
            row = house.get(e)
            ok = not (row is None or row.get("class") != "comfort" or locked(e, row)
                      or row.get("feeds") == "camera_or_recorder")
            if ok and house_rule.domain_of(e) in house_rule.COLLECTIONS:
                devs = row.get("devices") or []
                ok = bool(devs) and all([may(d) for d in devs])
            fine[e] = ok
        return fine[e]

    for e in house:
        level(e, 0)
    for n, (e, row) in enumerate(house.items(), 1):
        if row.get("class") == "comfort" and not may(e):
            raise Refused(f"device row {n} may not be moved to comfort")


# ------------------------------------------------------------------ the house server's device list (N2)

_TEXTS = ("name", "registry_name", "area", "area_id", "domain", "device_class", "platform")
_LISTS = {"aliases": MAX_ALIASES, "area_aliases": MAX_ALIASES, "members": MAX_MEMBERS}   # members: of a scene or a group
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
        self._by_id: dict[str, dict] = {}
        aliases = members = 0
        for d in devices:
            e = d.get("entity_id") if isinstance(d, dict) else None
            if not isinstance(e, str) or not ENTITY_RE.fullmatch(e) or e in self._own:
                raise Refused("a device with no id of its own in the device list")
            for k in _TEXTS:
                v = d.get(k)
                if v is not None and not (isinstance(v, str) and len(v) <= MAX_TEXT):
                    raise Refused("a device in the device list with a field of the wrong kind or size")
            for k, most in _LISTS.items():
                v = d.get(k)
                if v and not (isinstance(v, list) and len(v) <= most
                              and all([isinstance(x, str) and len(x) <= MAX_TEXT for x in v])):
                    raise Refused("a device in the device list with a field of the wrong kind or size")
            aliases += len(d.get("aliases") or ())
            members += len(d.get("members") or ())
            if aliases > MAX_ALIASES_ALL or members > MAX_MEMBERS_ALL:
                raise Refused("more names in the device list than a house has")
            self._by_id[e] = d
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

    def ids(self):
        return self._own.keys()

    def shown(self, entity: str) -> bool:
        """The house server shows this device to its assistant."""
        return entity not in self._hidden

    def names_of(self, entity: str) -> list:
        return self._own.get(entity, [])

    def device(self, entity: str) -> dict | None:
        return self._by_id.get(entity)


def snapshot_fresh(snapshot: Snapshot | None, now: float) -> bool:
    return snapshot is not None and -SNAPSHOT_AHEAD_S <= now - snapshot.taken_at <= SNAPSHOT_MAX_AGE_S


class HouseNames:
    """What a name or an area in a call reaches on the house server, for a table of the policy folder. With no fresh
    device list only a row's exact id in the name field is sure (N2)."""

    def __init__(self, snapshot: Snapshot | None, now: float, is_comfort):
        self.snapshot, self.is_comfort = snapshot, is_comfort
        self.fresh = snapshot_fresh(snapshot, now)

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
