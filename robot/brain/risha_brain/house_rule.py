"""Round 6, fix round 2 (house commands): what a house call does, read from its tool name and its arguments, and the
closed list of security calls that a crown hold may approve.

Spec leaf brain.policy_defaults.house_controls.owner_rule: "Unlocked owner: comfort runs without a question.
Security: locking, arming and closing need the physical confirmation (crown hold) or the paired phone; unlocking,
disarming, opening, and viewing or switching off a camera need the paired phone." Until now the brain found the
phone-only calls with lists of dangerous words; two reviews in a row found house calls that open or unlock without
one of those words. So the rule is turned around: for a security (or unclassed) house call of the unlocked owner the
answer is the paired phone, unless the call is PROVED to be one of the short closed list below (CROWN_LIST). A new
command shape, a verb nobody listed, an argument the brain cannot read: all of them answer "phone" without anyone
adding a word. The word lists of policy.py stay in front as an extra refusal; this module never loosens them.

The same reading builds the spoken question (app/confirm_text.py), so that the question and the decision agree:
"it changes nothing" only for a provable read, the plain verb when the call can be named, and for a lock, alarm
panel, camera or door it cannot name, the tool's own words and a plain warning.

Pure: no model call, no clock, no file, no network.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# ------------------------------------------------------------------ the closed list (H1), as data

# The domains whose every call needs the paired phone unless it is on the closed list ("strict" domains; a cover
# only when its row is not comfort). The generic domains run something the brain cannot see into.
LOCK, ALARM, CAMERA, VALVE, COVER, SIREN = "lock", "alarm_control_panel", "camera", "valve", "cover", "siren"
# fix round 3 (W01, W02): the domains every device of which is comfort by the spec (classes.comfort), and the comfort
# device classes of a cover. A domain or device-class field outside these can reach a security device.
COMFORT_FILTER_DOMAINS = ("light", "climate", "fan", "media_player")
COMFORT_COVER_CLASSES = ("blind", "shade", "curtain", "awning")
# fix round 3 (W08): the house system's entity domains. Outside an entity field, an "x.y" string counts as a device
# only when x is one of these or the string is a row of the owner's table (a file name or a host name is no device).
HOUSE_DOMAINS = frozenset((
    "lock", "alarm_control_panel", "camera", "valve", "cover", "siren", "switch", "light", "climate", "fan",
    "media_player", "scene", "script", "automation", "input_boolean", "input_button", "button", "input_number",
    "input_select", "input_text", "input_datetime", "number", "select", "sensor", "binary_sensor", "vacuum",
    "humidifier", "water_heater", "remote", "lawn_mower", "device_tracker", "person", "zone", "notify", "event",
    "update", "image", "text", "time", "date", "datetime", "todo", "calendar", "weather", "siren", "group",
    "timer", "counter", "homeassistant"))
STRICT_DOMAINS = (LOCK, ALARM, CAMERA, VALVE, COVER, SIREN)
GENERIC_DOMAINS = ("scene", "script", "automation", "notify", "button", "input_button", "shell_command",
                   "rest_command", "homeassistant", "persistent_notification")
ARMED_STATES = ("armed_away", "armed_home", "armed_night", "armed_vacation", "armed_custom_bypass")
CLOSED_POSITION = 0          # the house system's closed value for a cover's or a valve's position and tilt

# H1, (a) to (f). "on" on a lock and "off" on a cover or a valve are the house system's own meaning of switching
# them (its assistant's HassTurnOn locks a lock; HassTurnOff closes a cover or a valve), so they are locking and
# closing; "off" on a lock (unlocks) and "on" on a cover or a valve (opens) are not on the list.
CROWN_LIST = {
    LOCK: {"ops": ("lock", "on"), "state": ("locked",)},                      # (a) locking a lock
    ALARM: {"ops": ("arm",), "state": ARMED_STATES},                          # (b) arming an alarm panel
    COVER: {"ops": ("close", "off"), "state": ("closed",), "position": CLOSED_POSITION},   # (c) closing
    VALVE: {"ops": ("close", "off"), "state": ("closed",), "position": CLOSED_POSITION},   # (c) closing
    "read": "a provable read of a device that is not a camera",              # (d)
    "plain_switch": ("on", "off", "toggle"),                                  # (e) other domains, no security word
    "list": "a read-only list of devices",                                    # (f)
}

# ------------------------------------------------------------------ how a call is read

# A tool's name, its words in order joined by "_" (camelCase split): the operation it performs by itself.
NAME_OPS: dict[str, str] = {}
for _op, _names in {
    "on": ("turn_on", "hass_turn_on", "switch_on", "entity_turn_on", "homeassistant_turn_on"),
    "off": ("turn_off", "hass_turn_off", "switch_off", "entity_turn_off", "homeassistant_turn_off"),
    "toggle": ("toggle", "hass_toggle", "entity_toggle", "homeassistant_toggle"),
    "lock": ("lock", "lock_lock"),
    "unlock": ("unlock", "lock_unlock", "unlock_lock", "lock_open", "open_lock"),
    "arm": tuple(p + s for p in ("alarm_arm", "alarm_control_panel_alarm_arm", "arm")
                 for s in ("", "_away", "_home", "_night", "_vacation", "_custom_bypass")),
    "disarm": ("disarm", "alarm_disarm", "alarm_control_panel_alarm_disarm"),
    "close": ("close_cover", "cover_close_cover", "close_cover_tilt", "cover_close_cover_tilt", "close_valve",
              "valve_close_valve"),
    "open": ("open", "open_cover", "cover_open_cover", "open_cover_tilt", "cover_open_cover_tilt", "open_valve",
             "valve_open_valve"),
    "position": ("set_cover_position", "cover_set_cover_position", "set_cover_tilt_position",
                 "cover_set_cover_tilt_position", "hass_set_position", "set_position", "set_valve_position",
                 "valve_set_valve_position"),
    "state": ("set_state", "set_entity_state", "update_state", "update_entity_state", "hass_set_state",
              "write_state"),
}.items():
    for _n in _names:
        NAME_OPS[_n] = _op
# Tools whose operation is in their arguments (a service or an action field)
GENERIC_NAMES = ("call_service", "call_service_tool", "hass_call_service", "execute_service", "service_call",
                 "perform_action", "entity_action", "call_action", "hass_entity_action")
# A service or action value (after "domain." is taken off): the operation
SERVICE_OPS = {"turn_on": "on", "on": "on", "turn_off": "off", "off": "off", "toggle": "toggle",
               "lock": "lock", "unlock": "unlock", "open": "open", "alarm_disarm": "disarm", "disarm": "disarm",
               "close_cover": "close", "close_cover_tilt": "close", "close_valve": "close", "close": "close",
               "open_cover": "open", "open_cover_tilt": "open", "open_valve": "open",
               "set_cover_position": "position", "set_cover_tilt_position": "position",
               "set_valve_position": "position"}
for _d in ("camera", "switch", "light", "fan", "siren", "media_player", "climate", "input_boolean"):
    NAME_OPS.update({f"{_d}_turn_on": "on", f"{_d}_turn_off": "off", f"{_d}_toggle": "toggle",
                     f"{_d}_on": "on", f"{_d}_off": "off"})
NAME_OPS.update({"cover_open": "open", "cover_close": "close", "valve_open": "open", "valve_close": "close",
                 "alarm_control_panel_disarm": "disarm",
                 **{f"alarm_control_panel_arm{_s}": "arm" for _s in ("", "_away", "_home", "_night", "_vacation",
                                                                     "_custom_bypass")}})
for _s in NAME_OPS:
    if NAME_OPS[_s] == "arm" and _s.startswith("alarm_arm"):
        SERVICE_OPS[_s] = "arm"
# H3: a provable read. Every word of the tool's name is from this list, at least one of them says get, read, list
# or status, and the call carries nothing to write (only the selector keys below).
READ_WORDS = ("get", "read", "list", "status")
READ_VOCAB = frozenset(READ_WORDS + ("state", "states", "entity", "entities", "device", "devices", "hass", "ha",
                                     "all", "info", "details", "current"))
WRITE_WORDS = ("set", "update", "write", "change", "call")
# The keys a readable call may carry; any other key, at any depth, makes it unreadable (phone)
ENTITY_KEYS = ("entity_id", "entity_ids", "entity", "entities")
# fix round 3 (W02): a name names a row by the row's own name; an area (or a name that is only an area's) names every
# device the house system has there, which the brain cannot see: no single device
DEVICE_NAME_KEYS = ("name", "device", "entity_name")
AREA_KEYS = ("area", "room")
NAME_KEYS = DEVICE_NAME_KEYS + AREA_KEYS
SELECTOR_KEYS = ENTITY_KEYS + ("name", "area", "device_class", "domain", "target")
SERVICE_FIELDS = ("service", "action", "service_name")
CONTAINER_KEYS = ("data", "service_data", "target")
VALUE_KEYS = {"state": "state", "position": "position", "tilt_position": "position"}
KNOWN_KEYS = frozenset(SELECTOR_KEYS + SERVICE_FIELDS + CONTAINER_KEYS + tuple(VALUE_KEYS) + ("code",))
MAX_DEPTH = 6
_ENTITY_RE = re.compile(r"(?<![a-z0-9_.])([a-z_]+)\.([a-z0-9_]+)(?![a-z0-9_.])")
_WHOLE_ENTITY_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")


def normal_tool_name(tool_name: str) -> str:
    """Fix round 3 (W05): a tool name with its server part in lower case ("mcp__HomeAssistant__HassTurnOff" ->
    "mcp__homeassistant__HassTurnOff"), so that a house server is found whatever case the set-up gave its name."""
    parts = str(tool_name).split("__")
    if len(parts) >= 3 and parts[0] == "mcp":
        parts[1] = parts[1].lower()
    return "__".join(parts)


def _entity_field_ids(v, depth: int = 0, key: str | None = None) -> list:
    out = []
    if depth > MAX_DEPTH:
        return out
    if isinstance(v, dict):
        for k, x in v.items():
            out += _entity_field_ids(x, depth + 1, str(k).strip().lower())
    elif isinstance(v, (list, tuple)):
        for x in v:
            out += _entity_field_ids(x, depth + 1, key)
    elif isinstance(v, str) and key in ENTITY_KEYS:
        out += [f"{m.group(1)}.{m.group(2)}" for m in _ENTITY_RE.finditer(v.strip().lower())]
    return out


def is_house_call(tool_name: str, args, patterns) -> bool:
    """Fix round 3 (W05): the one test of a house call, used by the policy and by the question alike. A tool of a
    house server (policy_defaults house_controls.patterns, the server's name in any case), or a tool of any other
    server whose entity field names a device of a security domain (a lock maker's own server): such a call is decided
    and spoken as a house call, never by the general path."""
    import fnmatch
    n = normal_tool_name(tool_name)
    if any(fnmatch.fnmatchcase(n, p) for p in patterns or ()):
        return True
    if not str(tool_name).startswith("mcp__"):
        return False
    return any(domain_of(e) in STRICT_DOMAINS for e in _entity_field_ids(args or {}))


def words_of(name: str) -> list[str]:
    """A name's words in order: camelCase split, '_' '-' '.' and spaces as separators, lower case."""
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(name))
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", spaced).lower()
    return [w for w in re.split(r"[_\-.\s]+", spaced) if w]


@dataclass
class Reading:
    """What a house call does, as far as the brain can prove it."""
    op: str = "other"            # on off toggle lock unlock arm disarm open close position state read list other
    values: list = field(default_factory=list)     # the values of a state or position write
    entities: list = field(default_factory=list)   # entity ids named (lower case, trimmed), in order
    candidates: list = field(default_factory=list)  # rows a name or area matched (one or several)
    unresolved: bool = False     # a name, area or entity field that names no single row
    domains: list = field(default_factory=list)    # domains given in the call (a domain field, "lock.unlock")
    device_classes: list = field(default_factory=list)  # device classes given in the call (fix round 3, W01)
    areas: list = field(default_factory=list)      # areas the call selects by (fix round 3, W02)
    unreadable: str = ""         # why the arguments cannot be read ("" when they can)
    tool_words: list = field(default_factory=list)

    @property
    def devices(self) -> list:
        """Every device the call may reach: the entity ids, then the rows a name or area matched."""
        return self.entities + [c for c in self.candidates if c not in self.entities]


def row_names(want: str, table: dict) -> list:
    """The rows whose own name is `want` (any case, trimmed)."""
    w = str(want).strip().lower()
    return [e for e, row in (table or {}).items() if isinstance(row, dict) and w
            and str(row.get("name", "")).strip().lower() == w]


def name_or_area(want: str, table: dict, key: str) -> tuple[list, bool]:
    """(rows, is an area call) for the value of a name or area field. Fix round 3 (W02): an area field, or a name that
    is no row's own name but is an area's, selects an area (the rows recorded there; it names no single device). A
    name that is one row's name and no other row's area names that row; a name that is several rows' names, or a
    row's name and another row's area, names no single row (as before this fix round: nothing gets looser)."""
    by_area = area_reach([want], [], table)[0]
    if key in AREA_KEYS:
        return by_area, True
    by_name = row_names(want, table)
    if not by_name:
        return by_area, bool(by_area)
    return by_name + [e for e in by_area if e not in by_name], False


def is_area(want: str, table: dict) -> bool:
    w = str(want).strip().lower()
    return bool(w) and any(isinstance(row, dict) and str(row.get("area", "")).strip().lower() == w
                           for row in (table or {}).values())


def area_reach(areas, domains, table: dict) -> tuple[list, list]:
    """Fix round 3 (W02): (rows whose recorded area is one of `areas`, rows an area call may reach). The reach adds
    every row with no area recorded, because the house system may have it in that area; with a domain field, only
    rows of those domains. Devices the table does not hold are not in it: see policy.house_class."""
    want = {str(a).strip().lower() for a in areas}
    exact, reach = [], []
    for e, row in sorted((table or {}).items()):
        row = row if isinstance(row, dict) else {}
        if domains and domain_of(e) not in domains:
            continue
        area = str(row.get("area", "")).strip().lower()
        if area in want:
            exact.append(e)
            reach.append(e)
        elif not area:
            reach.append(e)
    return exact, reach


def _device_string(e: str, table: dict) -> bool:
    return domain_of(e) in HOUSE_DOMAINS or e in (table or {})


def _service_op(value: str, domains: list) -> str:
    v = value                                  # exact: "ON" or " lock" is no service of the house system
    if "." in v:
        d, v = v.split(".", 1)
        domains.append(d)
    return SERVICE_OPS.get(v, "other")


def read_call(short: str, args, table: dict | None = None) -> Reading:
    """Read a house call. `short` is the tool's own name (no server prefix), `table` the owner's rows (entity id ->
    row with name and area) for calls that name a device by name or area. Never raises."""
    r = Reading(tool_words=words_of(short))
    table = table or {}
    if args is None:
        args = {}
    if not isinstance(args, dict):
        r.unreadable = "the arguments are not a set of named fields"
        return r
    services: list = []
    values: dict[str, list] = {"state": [], "position": []}
    keys: set = set()

    def walk(v, key: str | None, depth: int):
        if depth > MAX_DEPTH:
            r.unreadable = "the arguments nest too deep to read"
            return
        if isinstance(v, dict):
            for k, x in v.items():
                k2 = str(k).strip().lower()
                keys.add(k2)
                # fix round 3 (W03): a device id used as an argument's name ({"lock.front_door": "unlocked"}) is a
                # device the call reaches (the key itself is unknown, so the call stays unreadable)
                if _WHOLE_ENTITY_RE.match(k2) and _device_string(k2, table) and k2 not in r.entities:
                    r.entities.append(k2)
                walk(x, k2, depth + 1)
            return
        if isinstance(v, (list, tuple)):
            for x in v:
                walk(x, key, depth + 1)
            return
        if key in SERVICE_FIELDS:
            if isinstance(v, str):
                services.append(v)
            else:
                r.unreadable = f"the {key} field is not a name"
            return
        if key == "domain":
            if isinstance(v, str):
                r.domains.append(v)              # exact: "Lock" is no domain of the house system
            else:
                r.unreadable = "the domain field is not a name"
            return
        if key == "device_class":
            if isinstance(v, str):
                r.device_classes.append(v)       # fix round 3 (W01): checked against every device it may reach
            else:
                r.unreadable = "the device class field is not a name"
            return
        if key in VALUE_KEYS:
            values[VALUE_KEYS[key]].append(v)
            return
        if not isinstance(v, str):
            if key in ENTITY_KEYS + NAME_KEYS:
                r.unresolved = True
            return
        found = [f"{m.group(1)}.{m.group(2)}" for m in _ENTITY_RE.finditer(v.strip().lower())]
        if key not in ENTITY_KEYS:
            found = [e for e in found if _device_string(e, table)]     # fix round 3 (W08): "snap.jpg" is no device
        for e in found:
            if e not in r.entities:
                r.entities.append(e)
        if key in ENTITY_KEYS:
            parts = [p for p in re.split(r"[,;\s]+", v.strip().lower()) if p]
            if not parts or not all(_WHOLE_ENTITY_RE.match(p) for p in parts):
                r.unreadable = r.unreadable or "an entity field that is not only entity ids"
        elif key in NAME_KEYS and not found:
            # fix round 3 (W02): a name is a row's own name; an area (or a name that is only an area's) selects every
            # device the house system has there, which the brain cannot see, so it names no single device
            want = v.strip().lower()
            rows, area_here = name_or_area(want, table, key)
            if area_here:
                r.areas.append(want)
            for e in rows:
                if e not in r.candidates:
                    r.candidates.append(e)
            if area_here or len(rows) != 1:
                r.unresolved = True
            elif rows[0] not in r.entities:
                r.entities.append(rows[0])

    walk(args, None, 0)
    unknown = sorted(k for k in keys if k not in KNOWN_KEYS)
    if unknown:
        r.unreadable = r.unreadable or f"an argument the brain cannot read ({unknown[0][:30]})"
    name = "_".join(r.tool_words)
    ops = {_service_op(s, r.domains) for s in services}
    if name in GENERIC_NAMES:
        op = ops.pop() if len(ops) == 1 else "other"
    elif name in NAME_OPS:
        op = NAME_OPS[name]
        if ops and ops != {op}:
            op = "other"                         # the name and a service field disagree
    elif (set(r.tool_words) & set(READ_WORDS) and set(r.tool_words) <= READ_VOCAB
          and not set(r.tool_words) & set(WRITE_WORDS) and not services
          and keys <= set(SELECTOR_KEYS) and not values["state"] and not values["position"]):
        # fix round 3 (W04): a read that names no device is a list only when the tool's words say list; "get_state"
        # with no device reads every device's state, the cameras' included
        op = "list" if ("list" in r.tool_words and not (r.entities or r.candidates or r.unresolved)) else "read"
    else:
        op = "other"
    # a value key belongs only to its own kind of write
    if values["state"] and op != "state":
        r.unreadable = r.unreadable or "a state value in a call that is not a state write"
    if values["position"] and op != "position":
        r.unreadable = r.unreadable or "a position value in a call that is not a position call"
    if op == "state":
        r.values = values["state"]
    elif op == "position":
        r.values = values["position"]
    r.op = "other" if r.unreadable else op
    return r


def domain_of(entity: str) -> str:
    return entity.split(".", 1)[0]


def _is_closed_position(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v == CLOSED_POSITION


def fields_fit(r: Reading, entity: str, row: dict | None) -> bool:
    """Fix round 3 (W01): the call's domain and device-class fields agree with this device (comfort rows included):
    every domain given is the device's own (or the house system's generic one), and every device class given is the
    row's own. A field that names another domain or class can reach another device: the call cannot be read."""
    d = domain_of(entity)
    if any(g not in ("homeassistant", d) for g in r.domains):
        return False
    own = str((row or {}).get("device_class") or "")
    return all(dc == own for dc in r.device_classes)


def entity_on_list(r: Reading, entity: str, *, plain_words_ok: bool = True) -> bool:
    """True when this call is, for this one device (not a comfort row: those are decided before), on the closed
    list (H1). `plain_words_ok`: the call holds no security word (rule (e))."""
    d = domain_of(entity)
    if any(g not in ("homeassistant", d) for g in r.domains):
        return False                             # a domain field that is not this device's: cannot be read
    if r.op == "read":
        return d != CAMERA                       # (d)
    rule = CROWN_LIST.get(d)
    if isinstance(rule, dict):                   # (a), (b), (c)
        if r.op in rule["ops"]:
            return True
        if r.op == "state":
            return bool(r.values) and all(isinstance(v, str) and v in rule["state"] for v in r.values)
        if r.op == "position" and "position" in rule:
            return bool(r.values) and all(_is_closed_position(v) for v in r.values)
        return False
    if d in STRICT_DOMAINS or d in GENERIC_DOMAINS:
        return False                             # a camera, a siren, a scene, a script ...: the phone
    return r.op in CROWN_LIST["plain_switch"] and plain_words_ok      # (e)


def confirm_by(r: Reading, entity_class, plain_words_ok: bool, table: dict | None = None,
               row_words_ok=None) -> tuple[str, str]:
    """('phone' | 'crown_or_phone', why) for a security or unclassed house call of the unlocked owner.
    `entity_class(entity)` gives 'comfort', 'security' or 'unclassed' from the owner's table; `table` is that table
    (for the device-class check); `row_words_ok(entity)` is False when the row's own id, name or area holds a word of
    the spec's security class (rule (e), fix round 3, W07)."""
    if r.op == "list" and not r.devices and not r.unresolved:
        if CAMERA in r.domains or CAMERA in r.device_classes:
            return "phone", "a list of the cameras"
        return "crown_or_phone", "a read-only list of devices"                     # (f)
    if r.unreadable:
        return "phone", r.unreadable
    if r.unresolved or r.areas or not r.entities:
        return "phone", "the call names no single device"
    table = table or {}
    for e in r.devices:
        if not fields_fit(r, e, table.get(e)):                                     # fix round 3 (W01)
            return "phone", f"a domain or device class field that is not {e}'s own"
        c = entity_class(e)
        if c == "comfort":
            continue
        plain_ok = plain_words_ok and (row_words_ok is None or row_words_ok(e))
        if not entity_on_list(r, e, plain_words_ok=plain_ok):
            return "phone", f"{r.op} on {e} is not on the short list a crown hold may approve"
    return "crown_or_phone", "locking, arming, closing, a read or a plain switch"
