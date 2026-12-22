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

Fix round 4 (the full-read rule, H5): the brain acts on a house call only as far as it can read ALL of it. A call is
readable only when its tool is on the closed list of house tools below (HOUSE_TOOLS, with what each does), every
argument key at every depth is a key whose meaning the brain knows for that tool (targets, the domain and the service,
the plain settings of SETTINGS for the domains that take them), every value that can widen the call or change what it
does is of the kind expected, and (for the policy) every target resolves to rows of the owner's table. Every key the
house system selects devices by is a target key; one that selects by anything but a row's own id or own name
(UNSEEN_TARGET_KEYS: area ids, floors, labels, device ids ...) names no single device. A call that is not readable is
unclassed (policy.house_class): the owner's paired phone with the warning question, a guest's "unknown device"
sentence; never comfort, never on the crown list.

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
    "update", "image", "text", "time", "date", "datetime", "todo", "calendar", "weather", "group",
    "timer", "counter", "homeassistant"))
# Fix round 8 (S02, the lead's decision): the domains whose read is VIEWING A CAMERA. "camera": the house system's live
# camera; "image": its image entities, which are most often a camera's snapshot, and whose state carries a link (with
# an access token) to that picture. Both are treated alike wherever the camera is: never on rule (d) of the crown list,
# a strict domain, a list of them is a list of the cameras, and a guest hears the security sentence.
IMAGE = "image"
CAMERA_DOMAINS = (CAMERA, IMAGE)
STRICT_DOMAINS = (LOCK, ALARM, CAMERA, VALVE, COVER, SIREN, IMAGE)
# Fix round 5 (H6, the closed list of rule (e)): the domains whose switch on, off and toggle in the house system switch
# the device itself on or off, and nothing else: a plug or relay (switch), a light, a fan, a helper toggle
# (input_boolean), a media player, a thermostat, a humidifier, a remote. A row of one of these that is security only by
# its class may take a crown hold for on, off or toggle (rule (e)); any other domain (a select, a number, a button, a
# vacuum, a water heater ...) is no plain switch: the paired phone.
PLAIN_SWITCH_DOMAINS = ("switch", "light", "fan", "input_boolean", "media_player", "climate", "humidifier", "remote")
_L, _C, _F, _M = ("light",), ("climate",), ("fan",), ("media_player",)     # comfort domains, as tuples
GENERIC_DOMAINS = ("scene", "script", "automation", "notify", "button", "input_button", "shell_command",
                   "rest_command", "homeassistant", "persistent_notification")
COLLECTIONS = ("scene", "group")         # fix round 1 (H7-09): what sets or switches the devices it lists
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
    "read": "a provable read of a device that is not a camera (CAMERA_DOMAINS: camera, image)",   # (d)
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

# ------------------------------------------------------------------ H5 (1): the closed list of house tools
# What each operation does, and the domains the house system lets it act on (None: whatever domain the device has).
OP_DOMAINS = {
    "on": None, "off": None, "toggle": None,   # homeassistant.turn_on / turn_off / toggle and each domain's own
    "lock": (LOCK,), "unlock": (LOCK,),        # lock.lock, lock.unlock
    "open": (LOCK, COVER, VALVE),              # lock.open (unlatches a lock), cover.open_cover, valve.open_valve
    "close": (COVER, VALVE),                   # cover.close_cover, valve.close_valve
    "arm": (ALARM,), "disarm": (ALARM,),       # alarm_control_panel.alarm_arm_*, alarm_disarm
    "position": (COVER, VALVE),                # cover.set_cover_position, valve.set_valve_position, HassSetPosition
    "state": None,                             # a state write: any entity
    "view": (CAMERA,),                         # camera.snapshot saves the camera's picture to a file (fix round 6,
    #                                            U04); camera.play_stream sends the camera's stream to a player
}
# The house system's comfort services and assistant intents that change a setting of a light, a thermostat, a fan or
# a media player ("setting"), by name, with the domains they act on (the intents fix their own domain).
SETTING_TOOLS = {
    "set_temperature": _C, "set_hvac_mode": _C, "set_fan_mode": _C, "set_humidity": _C, "set_swing_mode": _C,
    "set_preset_mode": _C + _F,
    "set_percentage": _F, "oscillate": _F, "set_direction": _F, "increase_speed": _F, "decrease_speed": _F,
    "media_play": _M, "media_pause": _M, "media_play_pause": _M, "media_stop": _M, "media_next_track": _M,
    "media_previous_track": _M, "volume_set": _M, "volume_up": _M, "volume_down": _M, "volume_mute": _M,
    "play_media": _M, "select_source": _M, "shuffle_set": _M, "repeat_set": _M,
    "hass_light_set": _L, "hass_climate_set_temperature": _C, "hass_media_pause": _M, "hass_media_unpause": _M,
    "hass_media_next": _M, "hass_media_previous": _M, "hass_set_volume": _M, "hass_media_search_and_play": _M,
    "hass_fan_set_speed": _F, "hass_media_player_mute": _M, "hass_media_player_unmute": _M,
    "hass_set_volume_relative": _M,
    "hass_vacuum_start": ("vacuum",), "hass_vacuum_return_to_base": ("vacuum",),
}
# Scenes and scripts switched on by a tool named for their domain (the house system's scene.turn_on, script.turn_on)
DOMAIN_ON_TOOLS = {"scene_turn_on": ("scene",), "scene_activate": ("scene",), "activate_scene": ("scene",),
                   "script_turn_on": ("script",)}
# Reads with a fixed domain whose words are not all read words (the read conditions of H3 still apply)
READ_TOOLS = {"hass_climate_get_temperature": _C}
# Tools that take or show a camera's picture (fix round 5, V15: camera.snapshot SAVES a picture to a file on the house
# computer; camera.play_stream sends the camera's stream to a media player). Both need the paired phone.
VIEW_TOOLS = ("snapshot", "camera_snapshot", "play_stream", "camera_play_stream")
SNAPSHOT_NAMES = ("snapshot", "camera_snapshot")      # the view tools and services that save a picture (U04)


def is_snapshot(short: str, service: str = "") -> bool:
    """Fix round 6 (U04): the call is the camera's snapshot service (it saves a picture to a file)."""
    return tool_key(short) in SNAPSHOT_NAMES or str(service or "") in SNAPSHOT_NAMES


# Fix round 5 (V13): the read tools of the house system's own assistant server. GetLiveContext returns the state of
# every device exposed to the assistant (the cameras' and locks' states included, no picture): a read of every
# device. GetDateTime returns the house computer's date and time and reaches no device. Neither changes anything.
ASSISTANT_READ_TOOLS = {"get_live_context": ("read", None, "reads the state of every device exposed to the assistant"),
                        "get_date_time": ("clock", (), "reads the house computer's date and time; reaches no device")}
_DOMAIN_NAMED = ("camera", "switch", "light", "fan", "siren", "media_player", "climate", "input_boolean")


def _tool_table() -> dict:
    """name -> (operation, domains or None, what it does): the closed list of house tools (H5 (1)). Besides these, a
    tool whose every word is a read word (READ_VOCAB, with get, read, list or status) is a read; GENERIC_NAMES take
    their operation from a service or action field, which must be on SERVICE_TABLE."""
    out = {}
    for n, op in NAME_OPS.items():
        dom = OP_DOMAINS[op]
        for d in _DOMAIN_NAMED:                  # "light_turn_on", "camera_off": that domain only
            if n in (f"{d}_turn_on", f"{d}_turn_off", f"{d}_toggle", f"{d}_on", f"{d}_off") \
                    and n not in ("switch_on", "switch_off"):
                dom = (d,)
        out[n] = (op, dom, {"on": "switches on", "off": "switches off", "toggle": "switches to the other state",
                            "lock": "locks", "unlock": "unlocks", "open": "opens or unlatches", "close": "closes",
                            "arm": "arms", "disarm": "disarms", "position": "moves to a position",
                            "state": "writes a state"}[op])
    for n, dom in SETTING_TOOLS.items():
        out[n] = ("setting", dom, "changes a setting")
        if not n.startswith("hass_"):
            for d in dom:                        # "climate_set_temperature", "media_player_volume_set"
                out[f"{d}_{n}"] = ("setting", (d,), "changes a setting")
    for n, dom in DOMAIN_ON_TOOLS.items():
        out[n] = ("on", dom, "switches on (sets a scene, runs a script)")
    for n, dom in READ_TOOLS.items():
        out[n] = ("read", dom, "reads a state")
    for n in VIEW_TOOLS:
        out[n] = ("view", (CAMERA,), "saves a camera's picture to a file, or streams it to a player")
    out.update(ASSISTANT_READ_TOOLS)
    for n in GENERIC_NAMES:
        out[n] = ("generic", None, "runs the service or action named in its arguments")
    return out


HOUSE_TOOLS = _tool_table()
# Fix round 5 (V15): a tool is on HOUSE_TOOLS only by its exact name: the house system's services and the community
# servers' tools in snake case ("turn_on", "entity_action"), and the house system's own assistant tools in the camel
# case its server gives them ("HassTurnOn", "HassLightSet", "GetLiveContext"). "TurnOn", "turnOn" or "TURN_ON" are
# no tool of either: a tool the brain does not know (unclassed).
CAMEL_TOOL_PREFIXES = ("hass_",)


def _camel(snake: str) -> str:
    return "".join(w.capitalize() for w in snake.split("_"))


HOUSE_TOOL_SPELLINGS: dict[str, str] = {n: n for n in HOUSE_TOOLS}
HOUSE_TOOL_SPELLINGS.update({_camel(n): n for n in HOUSE_TOOLS
                             if n.startswith(CAMEL_TOOL_PREFIXES) or n in ASSISTANT_READ_TOOLS})


def tool_key(short: str) -> str | None:
    """The HOUSE_TOOLS entry this exact tool name is, or None (fix round 5, V15)."""
    return HOUSE_TOOL_SPELLINGS.get(str(short))
# The services a generic tool may name (the house system's own service names, and the plain action words of an entity
# action): service -> (operation, domains or None). A service not here cannot be read.
SERVICE_TABLE: dict[str, tuple] = {s: (op, OP_DOMAINS[op]) for s, op in SERVICE_OPS.items()}
SERVICE_TABLE.update({s: ("setting", dom) for s, dom in SETTING_TOOLS.items() if not s.startswith("hass_")})
SERVICE_TABLE.update({"snapshot": ("view", (CAMERA,)), "play_stream": ("view", (CAMERA,))})


# Round 7 (N1, finding F1 of design/rev-c/round7/HOUSE-SERVER-TRIAL.md): the arguments each of the house system's own
# assistant tools declares, copied from the tool list a real house server gave in the trial of 2026-12-19 (Home
# Assistant core 2026.2.3, its MCP server with everything exposed; section 2 of that record, `tools/list`). The server
# silently DROPS any other argument, so a call that names its device in a key the tool does not have, beside a domain,
# reaches every device of that domain. A call to one of these tools with any other key, at any depth, is unreadable.
_SEL, _SEL_DOM = ("name", "area", "floor"), ("name", "area", "floor", "domain")
_SEL_ALL = _SEL_DOM + ("device_class",)
ASSISTANT_TOOL_ARGS: dict[str, tuple] = {
    "hass_turn_on": _SEL_ALL, "hass_turn_off": _SEL_ALL, "hass_set_position": _SEL_ALL + ("position",),
    "hass_climate_set_temperature": _SEL + ("temperature",), "hass_fan_set_speed": _SEL_DOM + ("percentage",),
    "hass_light_set": _SEL_DOM + ("brightness", "color", "temperature"),
    "hass_media_pause": _SEL_ALL, "hass_media_unpause": _SEL_ALL, "hass_media_next": _SEL_ALL,
    "hass_media_previous": _SEL_ALL, "hass_set_volume": _SEL_ALL + ("volume_level",),
    "hass_set_volume_relative": _SEL + ("volume_step",), "hass_media_player_mute": _SEL_ALL + ("is_volume_muted",),
    "hass_media_player_unmute": _SEL_ALL + ("is_volume_muted",),
    "hass_media_search_and_play": _SEL + ("search_query", "media_class"),
    "hass_vacuum_start": _SEL_DOM, "hass_vacuum_return_to_base": _SEL_DOM,
    "get_live_context": (), "get_date_time": (),
    # known to the brain, but not offered by that server. The first two are intents it hides from its assistant: the
    # selectors of their kind, nothing more. The other three it has never declared, so no argument of them is declared.
    "hass_toggle": _SEL_ALL, "hass_climate_get_temperature": _SEL,
    "hass_call_service": (), "hass_entity_action": (), "hass_set_state": (),
}


def _undeclared(name: str | None, args: dict) -> str | None:
    """N1: the first argument of a call to one of the assistant's tools that the real tool does not declare (the exact
    key: the server drops "Name" as it drops "entity_id"), at any depth; None when there is none."""
    declared = ASSISTANT_TOOL_ARGS.get(name or "")
    if declared is None:
        return None

    def nested(v):
        if isinstance(v, dict):
            return str(next(iter(v), "a set of fields"))
        if isinstance(v, (list, tuple)):
            return next((n for n in map(nested, v) if n is not None), None)
        return None
    for k, v in args.items():
        if k not in declared:
            return str(k)
        n = nested(v)
        if n is not None:
            return n
    return None


def own_services(name: str) -> tuple:
    """Fix round 5 (V12): the service names a named tool IS, so that a service field beside it may only repeat it:
    "set_temperature" for set_temperature and climate_set_temperature, "turn_on" for turn_on and light_turn_on.
    A named tool with a service field that names any other service (set_temperature with service set_hvac_mode,
    hass_turn_on with service turn_on) cannot be read: the brain cannot tell which of the two the house system runs."""
    out = [name]
    for d in sorted(HOUSE_DOMAINS):
        if name.startswith(d + "_") and len(name) > len(d) + 1:
            out.append(name[len(d) + 1:])
    return tuple(out)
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

# ------------------------------------------------------------------ H5: the full-read rule (fix round 4), as data
# (2) Every key the house system selects devices by, other than a row's own id or own name. The owner's table does not
# record area ids, floors, labels or device ids, so a call that carries one of these names no single device: it may
# reach any device there (the house system's generic switch-on opens every cover it reaches). Values must be a text
# or a list of texts; even then the call names no single device (unclassed; the area rule of fix round 3 can apply only
# to an "area" or "room" by the name the table records).
UNSEEN_TARGET_KEYS = ("area_id", "area_ids", "areas", "floor", "floors", "floor_id", "floor_ids", "label", "labels",
                      "label_id", "label_ids", "device_id", "device_ids", "devices", "preferred_area_id",
                      "preferred_floor_id", "group", "groups", "zone", "zone_id")
# Every key whose value selects devices (H5 (1): a target value is a text or a list of texts)
TARGET_KEYS = ENTITY_KEYS + NAME_KEYS + UNSEEN_TARGET_KEYS

# (1) The plain settings the brain knows: key -> (the domains whose services take it, the kind of value). A setting
# is readable only on a call whose every device (or domain filter, or the tool's own domain) is one of these domains,
# with a value of this kind, and (except "code" and "transition") only on a switch-on or a setting call. Each is a
# field of the house system's own service for that domain (light.turn_on, climate.set_temperature, fan.set_percentage,
# media_player.volume_set / play_media / select_source, lock.lock / alarm_control_panel.alarm_arm_*), or a slot of its
# assistant intents (HassLightSet brightness, color, temperature; HassClimateSetTemperature temperature; HassSetVolume
# volume_level; HassFanSetSpeed percentage; HassMediaSearchAndPlay search_query, media_class).
SETTINGS: dict[str, tuple] = {
    "brightness": (_L, "number"), "brightness_pct": (_L, "number"), "brightness_step": (_L, "number"),
    "brightness_step_pct": (_L, "number"), "color_name": (_L, "text"), "color": (_L, "text"),
    "rgb_color": (_L, "numbers"), "color_temp_kelvin": (_L, "number"), "kelvin": (_L, "number"),
    "color_temp": (_L, "number"), "effect": (_L, "text"), "flash": (_L, "text"), "transition": (_L, "number"),
    "temperature": (_C + _L, "number"),          # a climate set point; HassLightSet's colour temperature
    "target_temp_high": (_C, "number"), "target_temp_low": (_C, "number"), "humidity": (_C, "number"),
    "hvac_mode": (_C, "text"), "fan_mode": (_C, "text"), "swing_mode": (_C, "text"), "preset_mode": (_C + _F, "text"),
    "percentage": (_F, "number"), "percentage_step": (_F, "number"), "oscillating": (_F, "bool"),
    "direction": (_F, "text"),
    "volume_step": (_M, "volume_step"),          # round 7 (N4): of one tool only, SETTING_TOOLS_ONLY
    "volume_level": (_M, "number"), "is_volume_muted": (_M, "bool"), "media_content_id": (_M, "text"),
    "media_content_type": (_M, "text"), "enqueue": (_M, "text"), "announce": (_M, "bool"), "source": (_M, "text"),
    "search_query": (_M, "text"), "media_class": (_M, "text"), "shuffle": (_M, "bool"), "repeat": (_M, "text"),
    "code": (("lock", "alarm_control_panel"), "code"),   # the code a lock or an alarm panel asks for
    "filename": (("camera",), "text"), "format": (("camera",), "text"),   # camera.snapshot, camera.play_stream
}
SETTING_OPS = {"code": ("lock", "unlock", "open", "arm", "disarm"), "transition": ("on", "off", "toggle", "setting"),
               "filename": ("view",), "format": ("view",)}
SETTING_OPS_DEFAULT = ("on", "setting")
# Round 7 (N4, the trial's section 2): the two real settings the brain did not know, exactly as the real tools declare
# them and nowhere else: the volume step of the relative-volume tool, and the mute tools' value written as a text.
SETTING_TOOLS_ONLY = {"volume_step": ("hass_set_volume_relative",)}
MUTE_TEXT_TOOLS = ("hass_media_player_mute", "hass_media_player_unmute")

KNOWN_KEYS = frozenset(SELECTOR_KEYS + SERVICE_FIELDS + CONTAINER_KEYS + tuple(VALUE_KEYS) + UNSEEN_TARGET_KEYS
                       + tuple(SETTINGS))
MAX_DEPTH = 6

# (4, V04, the lead's decision) A media call whose content is a camera's picture is viewing a camera: an RTSP or RTMP
# address, the house system's camera proxy or stream paths, its HLS stream path, or a media source that names a camera.
# Fix round 5 (V10): also the house system's image proxy and image entities (an image entity is most often a camera's
# snapshot), and every media source of a camera integration (MEDIA_SOURCES below).
# Fix round 6 (H8): this list stays IN FRONT only because it gives the better question ("I'll show a camera on ...");
# nothing depends on it being complete any more (the plain forms of H8 below decide what may play). Added for the
# question: the paths under which camera systems serve their clips and snapshots on the house computer (U01).
CAMERA_MEDIA_PATTERNS = (r"\brtsps?://", r"\brtmps?://", r"/api/camera_proxy", r"/api/hls/", r"/api/image_proxy",
                         r"media-source://camera", r"\bcamera\.[a-z0-9_]+", r"^\s*image\.[a-z0-9_]+\s*$",
                         r"/api/frigate/", r"/api/unifiprotect/", r"/api/nest/", r"/api/reolink/")
_CAMERA_MEDIA_RE = re.compile("|".join(CAMERA_MEDIA_PATTERNS), re.I)
# Fix round 5 (V10): the house system plays a media source "media-source://<integration>/...": each integration
# publishes its own. A source of kind "camera" holds a camera's pictures or recordings (viewing a camera: the paired
# phone; a guest hears the security sentence); a source of kind "plain" holds nothing that can be a camera's picture or
# a file of the house computer (H8 (1 b)); any other source is one the brain cannot read (unclassed).
MEDIA_SOURCES = {
    "camera": ("camera", "the house system's live camera pictures"),
    "image": ("camera", "the house system's image entities, most often a camera's snapshot"),
    "frigate": ("camera", "a video recorder's camera clips and snapshots"),
    "nest": ("camera", "a doorbell and camera maker's event clips"),
    "unifiprotect": ("camera", "a camera system's recordings and snapshots"),
    "reolink": ("camera", "a camera maker's recordings"),
    "netatmo": ("camera", "a camera maker's event clips"),
    "motioneye": ("camera", "a camera server's recordings"),
    "radio_browser": ("plain", "internet radio stations, chosen by the station's id in a public radio directory"),
    "tts": ("plain", "speech the house system makes from text"),
}
# Fix round 6 (H8, the lead's decision): sources that LEFT the plain list, with the reason (they are unreadable now).
NOT_PLAIN_SOURCES = {
    "media_source": "the house computer's own media folder: camera snapshots are commonly saved there (U02)",
}

# ------------------------------------------------------------------ H8: what a player may be told to play (fix round 6)
# A text value of a house call that is not a target (a setting, the content to play, a source or app name, a file
# name ...) is PLAIN only when it is one of the closed forms below. Everything else is UNREADABLE: every http or https
# address whatever its host, every relative path, every other scheme, every value that looks like an address but does
# not parse, JSON text. An unreadable value makes the whole call unreadable (H5 (2)): the owner's paired phone with the
# warning question; a guest's "unknown device" sentence. The brain no longer asks "is this host a camera's or on the
# home network?": that cannot be answered (the house computer answers under a public name, relays exist, any name can
# resolve to a home address), so no host is ever plain.
# (a) PLAIN WORDS OR AN ID: after Unicode normalisation (NFKC) and trimming, letters of any script (with their marks),
#     digits, the plain space, and this closed set of punctuation, each with its reason:
PLAIN_PUNCTUATION = {
    "-": "titles and ids (Hi-Fi, AC-DC)", "_": "ids and the house system's mode names (heat_cool)",
    ".": "abbreviations and decimals (Vol. 2); a host-shaped token is caught by the extra test below",
    ",": "titles and lists of words", "'": "titles (Don't Stop)", "\u2019": "the typographic apostrophe of titles",
    "(": "titles (Live)", ")": "titles (Live)", "&": "titles (Simon & Garfunkel)", "!": "titles (Help!)",
    "+": "names (Disney+)", "#": "names (Channel #1)",
    ":": "titles (Mission: Impossible); a scheme (letters then ':' then no space) is caught below",
}
# Never plain, whatever else holds (stated for the reader; none of them is on PLAIN_PUNCTUATION, so each fails by
# itself): '/' and '\' in any form (full-width and look-alike slashes are not letters, digits or listed punctuation),
# '%' (percent-encoding), '@' (user@host), '[' ']' (IPv6), '{' '}' '"' (JSON text, templates), '?' '=' (queries), '~'
# (home folders), tabs, control and invisible characters (zero-width spaces, direction marks).
NOT_PLAIN_STARTS = (".", "~", "www.")      # a hidden file, a home folder, a web host written without its scheme
# A scheme: a run of letters, digits, '+', '.' or '-' then ':' directly followed by something that is not a space, or
# ending the value ("http:" alone is no word either).
SCHEME_RE = re.compile(r"(?:[^\W_]|[+.\-])+:(?=\S|$)")
# The only schemes that may stand in plain content: music ids that name no host (H8 (1 a)), each with its form.
PLAIN_MUSIC_IDS = {
    # spotify:<kind>:<id> names one item of one music service's catalogue; the player asks that service for it, so it
    # names no host, no file of the house computer and no camera. "spotify:local:..." (a file) is not on the form.
    "spotify": (re.compile(r"spotify:(track|album|playlist|artist|episode|show):[A-Za-z0-9]+"),
                "an item of the music service's catalogue, by its id"),
}
# The keys that carry WHAT TO PLAY OR SHOW: for these one more test, a token shaped like a host name or an IP address
# (labels with dots between them and a last label of letters; digits with dots; two ':' in a row) is not plain.
# search_query is words the house system searches its music for: the extra test does not apply to it.
SHOW_KEYS = ("media_content_id",)
# The keys that name a source, an input or an app of a player, or what to play: a value that carries a camera word
# (below) counts as viewing a camera (H8 (3)), as a plug that feeds a camera does (W07).
# Fix round 7 (T02, the lead's decision): search_query LEFT this list. Search words ask the player's own library for a
# title ("Camera Obscura" is a band); they open no input, no app and no camera.
SOURCE_KEYS = ("source", "media_content_id")
# ------------------------------------------------------------------ T02: search words are words (fix round 7)
# For the search key only, the plain form of H8 (1 a) is relaxed exactly this far, and no further: '/' may stand
# between two letters or digits when the token that holds it (the run between spaces) has no '.' and no ':' ("AC/DC",
# "24/7 Lo-fi", "50/50"); ':' may stand anywhere except directly before '/' or '\' ("10:30 news", "Re:Zero"); the
# scheme test does not apply. Everything else of H8 (1 a) stays (NFKC first; no '\', no '//', no '%', no leading
# '/', '.', '~' or 'www.', no control or invisible character). Reason: a search looks up titles in the player's own
# library and fetches nothing; only a full address could be taken for an address, and those stay unreadable.
SEARCH_KEYS = ("search_query",)
SEARCH_RULE = {
    "/": "only between two letters or digits, in a token (the run between spaces) with no '.' and no ':'",
    ":": "anywhere except directly before '/' or '\\'",
    "scheme test": "does not apply to search words",
    "the rest of H8 (1 a)": "stays: no '\\', no '//', no '%', no leading '/', '.', '~' or 'www.', no control or "
                            "invisible character, NFKC first",
}

# ------------------------------------------------------------------ H10: inputs, sources and apps of a player (fix round 7)
# A value of a key that names an input, a source or an app of a player is PLAIN only when, after NFKC, case folding
# and squeezing out spaces, hyphens and underscores, it is on the closed list below. Everything else is unreadable
# (H5 (2)): the owner's paired phone with the warning form; a guest is refused. A list of camera names can never be
# complete (a number after the word, a maker's spelling, brands, other languages), so the list is of what is plain.
# The keys: `source` (media_player.select_source hands the name to the player: a TV switches to the input of that
# name, a streaming box opens the app of that name), and the content of play_media when its type says it names an
# app, an input or a source (APP_TYPES; the player then opens that app).
SOURCE_NAME_KEYS = ("source",)
# The app types of play_media (squeezed, case folded) are now the "app" entry of H11's one list (PLAIN_MEDIA_CLASSES).
PLAIN_SOURCE_NAMES = {
    # (a) generic inputs of a TV, a receiver or a speaker, each with an optional number of one or two digits ("HDMI 2",
    # "AV1"): the name of a socket or a tuner, which the player has whatever is plugged in; it opens no app
    "inputs": (("hdmi", "hdmiarc", "hdmiearc", "tv", "livetv", "antenna", "aerial", "cable", "satellite", "av", "aux",
                "component", "composite", "optical", "coaxial", "usb", "bluetooth", "tuner", "radio", "fm", "am",
                "dab", "dab+", "cd", "phono", "linein", "analog", "analogue", "digital", "game", "pc", "dvd", "bluray"),
               "a socket, a tuner or a receiver of the player itself; the name says which, not what feeds it"),
    # (b) well-known music, radio and film services that show no picture of the home: each plays its own catalogue
    # from its own servers. NOT on the list: a browser, a home-control app, a camera maker's or a doorbell's app, a
    # media server that plays the owner's own files (Plex, Kodi, Jellyfin ...), screen mirroring
    "services": (("netflix", "youtube", "youtubemusic", "youtubekids", "spotify", "applemusic", "appletv", "appletv+",
                  "primevideo", "amazonprimevideo", "amazonmusic", "disney+", "tunein", "tuneinradio", "deezer",
                  "tidal", "anghami", "shahid"),
                 "a music, radio or film service that plays its own catalogue and shows no picture of the home"),
}
# Fix round 8 (S03, the lead's decision): receivers that show ANOTHER device's screen or stream are no plain input: what
# they show is whatever someone sends (a phone mirroring a camera app included). Stated for the reader; none of them is
# on the list above, so each is unreadable by itself (squeezed, as the list is matched).
NOT_PLAIN_SOURCE_NAMES = {
    "airplay": "the TV's receiver for another device's mirrored screen or stream (left the list in fix round 8)",
    "cast": "the TV's receiver for a stream another device casts to it (left the list in fix round 8)",
    "chromecast": "a casting receiver", "googlecast": "a casting receiver", "miracast": "screen mirroring",
    "screenmirroring": "screen mirroring", "smartview": "a maker's screen mirroring", "mirror": "screen mirroring",
}
_INPUT_NUMBER_RE = re.compile(r"\d{1,2}")


def squeeze(text: str) -> str:
    """H10: NFKC, case folding, and spaces, hyphens and underscores squeezed out ("HDMI-1" -> "hdmi1")."""
    import unicodedata
    return re.sub(r"[\s\-_]+", "", unicodedata.normalize("NFKC", str(text)).casefold())


def plain_source_name(text: str) -> bool:
    """H10: the value is on the closed list of plain input, source and app names."""
    if not isinstance(text, str) or plain_words_why(text, "source"):
        return False
    sq = squeeze(text)
    if sq in PLAIN_SOURCE_NAMES["services"][0]:
        return True
    for base in PLAIN_SOURCE_NAMES["inputs"][0]:
        if sq == base or (sq.startswith(base) and _INPUT_NUMBER_RE.fullmatch(sq[len(base):])):
            return True
    return False
# (c) THE TYPE OF THE CONTENT (media_content_type only): besides plain words (music, video, playlist, channel ...), a
#     media type written exactly as the house system's media browser gives it for an item ("audio/mpeg" for a radio
#     station, "video/mp4"): a type names no content and no host, it only tells the player how to read the content,
#     which is judged by its own key. Lower-case ASCII, one of three top types, no parameters.
MEDIA_TYPE_KEYS = ("media_content_type",)
MEDIA_TYPE_RE = re.compile(r"(audio|video|image)/[a-z0-9][a-z0-9.+\-]{0,40}")

# ------------------------------------------------------------------ H11: what KIND of thing is played (fix round 8, S01)
# The media class of a search (the assistant's HassMediaSearchAndPlay `media_class`) and the media type of play_media
# (`media_content_type`) select what kind of thing the player finds or plays. ONE closed list for both keys, matched
# squeezed (NFKC, case folded, spaces, hyphens and underscores out: "tv_show" and "tvshow" are one entry).
MEDIA_CLASS_KEYS = ("media_class", "media_content_type")
PLAIN_MEDIA_CLASSES = {
    # (a) the player's own music and film library: a title, an artist, a series; it shows no picture of the home
    "plain": (("album", "artist", "composer", "contributingartist", "track", "playlist", "genre", "podcast", "music",
               "movie", "episode", "season", "tvshow", "video"),
              "the player's own music and film library"),
    # (b) the words or the content name an app, an input or a source of the player: plain only when that name is on
    #     H10's closed list of plain source and app names (PLAIN_SOURCE_NAMES, squeezed); any other name is unreadable
    "app": (("app", "apps", "application", "activity", "input", "source"),
            "names an app, an input or a source: judged by the closed list of plain names (H10)"),
}
# Every other class or type (image, directory, url, channel, game, anything unknown, anything that is not a text) makes
# the call unreadable (H5 (2)): the owner's paired phone with the warning form; a guest is refused.
# The media type form of T06 ("audio/mpeg", "video/mp4", "image/jpeg") is judged by the same list through its top type:
MEDIA_TYPE_TOP_CLASS = {"audio": "music", "video": "video", "image": "image"}
APP_TYPES = PLAIN_MEDIA_CLASSES["app"][0]          # the name fix round 7 gave the app types of play_media (one list)


def media_class_kind(value) -> tuple[str, str]:
    """H11 (fix round 8): ("plain" | "app" | "unreadable", why) for a media class or a media type."""
    if not isinstance(value, str):
        return "unreadable", "a media class that is not a text"
    m = MEDIA_TYPE_RE.fullmatch(value)
    sq = MEDIA_TYPE_TOP_CLASS[m.group(1)] if m else squeeze(value)
    for kind, (names, _why) in PLAIN_MEDIA_CLASSES.items():
        if sq in names:
            return kind, ""
    return "unreadable", "a media class or type the brain does not read as music, film or a listed app"
CAMERA_SOURCE_WORDS = {
    "camera": "a camera", "cameras": "cameras", "cam": "a camera", "cams": "cameras", "webcam": "a camera",
    "ipcam": "a camera", "cctv": "closed-circuit cameras", "nvr": "a network video recorder (the cameras' recorder)",
    "dvr": "a digital video recorder of cameras", "doorbell": "a doorbell camera", "intercom": "a door station's camera",
    "surveillance": "the cameras", "frigate": "a camera recorder", "unifiprotect": "a camera system",
    "reolink": "a camera maker", "motioneye": "a camera server", "blueiris": "a camera recorder",
}
CAMERA_SOURCE_WORDS_AR = ("كاميرا", "كاميرات", "مراقبة")     # camera, cameras, surveillance
# Fix round 7 (H10 (2)): the camera systems' names written as their makers write them, matched in the squeezed value
# ("UniFi Protect", "Unifi-Protect", "Blue Iris", "Motion Eye", "Surveillance Station"). Only for the better question.
CAMERA_SYSTEM_NAMES = ("unifiprotect", "blueiris", "motioneye", "surveillancestation", "frigatenvr")
_HOST_LABELS_RE = re.compile(r"^[^\W_](?:[\w\-]*)(?:\.[\w\-]+)+\.?$")
_DOTTED_DIGITS_RE = re.compile(r"^\d+(?:\.\d+)+\.?$")


def _plain_char(c: str) -> bool:
    import unicodedata
    if c == " " or c in PLAIN_PUNCTUATION:
        return True
    return unicodedata.category(c)[0] in ("L", "M") or unicodedata.category(c) == "Nd"


def _host_shaped(token: str) -> bool:
    """A token shaped like a host name or an IP address: digits with dots, or labels with dots between them whose last
    label is letters only (nip.io, localtest.me, 192.168.1.20.nip.io, abcd1234.ui.nabu.casa)."""
    t = token.strip(".-_")
    if _DOTTED_DIGITS_RE.match(t):
        return True
    if not _HOST_LABELS_RE.match(t):
        return False
    last = t.rstrip(".").rsplit(".", 1)[-1]
    return last.isalpha()


def plain_words_why(text: str, key: str | None = None) -> str:
    """H8 (1 a): "" when this value is plain words or an id; else why it is not."""
    import unicodedata
    if not isinstance(text, str):
        return "a value that is not a text"
    norm = unicodedata.normalize("NFKC", text).strip(" ")     # the plain space only: a tab is never plain
    if key in MEDIA_TYPE_KEYS and MEDIA_TYPE_RE.fullmatch(text):
        return ""                         # (c): exactly a media type, as written (no normalisation, no space)
    if "/" in norm or "\\" in norm:
        return "an address or a path, which the brain does not read"
    for c in norm:
        if not _plain_char(c):
            return "a character the brain does not read as words (U+%04X)" % ord(c)
    if norm.lower().startswith(NOT_PLAIN_STARTS):
        return "a value that begins like a file or a web host"
    m = SCHEME_RE.search(norm)
    if m and not any(form.fullmatch(norm) for form, _why in PLAIN_MUSIC_IDS.values()):
        return "a scheme the brain does not read (%s)" % m.group(0)[:20]
    if key in SHOW_KEYS:
        if "::" in norm:
            return "content shaped like an address"
        for tok in re.split(r"[^\w.\-]+", norm):
            if tok and _host_shaped(tok):
                return "content with a host name or an address in it"
    return ""


def plain_source_why(text: str) -> str | None:
    """H8 (1 b): None when the value is not a media source; "" when it is one of the plain list; else why not."""
    import unicodedata
    if not isinstance(text, str) or not text.startswith("media-source://"):
        return None
    if unicodedata.normalize("NFKC", text) != text:
        return "a media source written with characters the brain does not read"
    rest = text[len("media-source://"):]
    src, _, item = rest.partition("/")
    entry = MEDIA_SOURCES.get(src)
    if entry is None or entry[0] != "plain":
        return "a media source that is not on the plain list"
    if any(c.isspace() and c != " " or not c.isprintable() for c in item) or "\\" in item or "://" in item \
            or ".." in item or "%" in item:
        return "a media source item the brain does not read"
    return ""


def _camera_word(text: str) -> bool:
    """H8 (3): the value carries a camera word (after NFKC, in any letter case, camelCase split: "ＮＶＲ", "IPCam").
    Fix round 7 (H10 (2), T01): also as a part of a token, with digits before or after it ("NVR1", "IPCam2",
    "Camera1"), and the camera systems' names in any spacing ("UniFi Protect", "Blue Iris"). This list gives the better
    question only: nothing depends on it being complete (a source name off the plain list is unreadable anyway)."""
    import unicodedata
    norm = unicodedata.normalize("NFKC", str(text))
    ws = set(words_of(norm)) | set(re.split(r"[\W_]+", norm.casefold()))
    ws |= {w.strip("0123456789") for w in ws}
    sq = squeeze(norm)
    return bool(ws & set(CAMERA_SOURCE_WORDS)) or any(w in sq for w in CAMERA_SYSTEM_NAMES) \
        or any(w in norm for w in CAMERA_SOURCE_WORDS_AR)


# ------------------------------------------------------------------ round 7: the owner's answers (decisions 11 and 12)
# R01 of round 6: the long camera words, matched anywhere in a plug's squeezed id or name. The house system joins a
# device's name into a lower-case id ("FrontDoorCam plug" -> "frontdoorcam_plug"), so a joined word is no whole word.
# Fix round 1 (H7-04, H7-06): kamera, monitor (a baby monitor) and rtsp, for a declared name and for R01 alike.
LONG_CAMERA_WORDS = ("camera", "cctv", "nvr", "dvr", "ipcam", "webcam", "doorbell", "kamera", "camara", "monitor", "rtsp")
# (Fix round 2, HOUSE-R107: camara, as Spanish writes a camera.)
# N20: for a plug (R01) the bare word "monitor" is a screen; only the phrase "baby monitor", joined or not, counts, and
# (HOUSE-R107) a word that begins with "baby" beside it: "Baby's monitor", "Baby room monitor" (plug_feeds_camera)
PLUG_CAMERA_WORDS = tuple(w for w in LONG_CAMERA_WORDS if w != "monitor") + ("babymonitor",)
# The short word "cam" counts only at the END of a part of the name ("frontdoorcam", "porchcam2"): the first of the four
# attempts of round 6's ninth review holds none of the long words.
# Camera and surveillance in the Arabic alphabet in their common spellings (Persian and Urdu too), as arabic_fold leaves
# them: no marks, one form of every letter. Matched anywhere in the folded name.
LONG_CAMERA_WORDS_AR = ("\u0643\u0627\u0645\u064a\u0631\u0627", "\u0643\u0627\u0645\u064a\u0631\u0647", "\u0643\u0627\u0645\u0631\u0627",
                        "\u0643\u0627\u0645\u0631\u0647", "\u0643\u0645\u064a\u0631\u0627", "\u0643\u0645\u064a\u0631\u0647",
                        "\u0643\u064a\u0645\u0631\u0647", "\u0645\u0631\u0627\u0642\u0628\u0647", "\u062f\u0648\u0631\u0628\u064a\u0646")
# Letters that Persian, Urdu and careless spelling write another way: one form of each (used only to be stricter)
_ARABIC_FORMS = str.maketrans({
    "\u06a9": "\u0643", "\u06aa": "\u0643", "\u06af": "\u0643", "\u06cc": "\u064a", "\u0649": "\u064a", "\u06d2": "\u064a",
    "\u0671": "\u0627", "\u0629": "\u0647", "\u06c1": "\u0647", "\u06be": "\u0647", "\u06d5": "\u0647", "\u06c3": "\u0647",
    "\u0640": None})
# Digits written for the letter they look like ("C4mera", "R1ng", "8link"); "1" stands for i and for l
_LOOK_ALIKES = tuple(str.maketrans({"8": "b", "4": "a", "1": one, "0": "o", "3": "e", "5": "s", "7": "t"}) for one in "il")


class _FoldedLetters(dict):
    """str.translate's table for arabic_fold, each letter worked out once (a long list of names is folded on the event
    loop when the brain starts). `squash`: signs that are no letter or digit are out too."""

    def __init__(self, squash: bool = False):
        super().__init__()
        self.squash = squash

    def __missing__(self, code: int):
        import unicodedata
        c = chr(code)
        if c.isdecimal():
            c = str(unicodedata.decimal(c))
        elif unicodedata.category(c) in ("Mn", "Me", "Cf"):
            c = None
        else:
            c = _ARABIC_FORMS.get(code, c)
            small = unicodedata.name(c, "").removeprefix("LATIN LETTER SMALL CAPITAL ") if c else ""
            if len(small) == 1:                  # a small capital "c" is a "c" (HOUSE-R107); NFKD leaves it
                c = small.lower()
        if c is not None and self.squash and not c.isalnum():
            c = None
        self[code] = c
        return c


_FOLDED, _SQUASHED = _FoldedLetters(), _FoldedLetters(squash=True)


def arabic_fold(text) -> str:
    """Case, accents, vowel marks, stretch marks, invisible characters and the letter and digit forms of Persian and Urdu
    out; the words stay apart. Used only where a match makes a call STRICTER."""
    text = str(text)
    if text.isascii():
        return text.casefold()
    import unicodedata
    return unicodedata.normalize("NFKD", text).casefold().translate(_FOLDED)


def _unmarked(text: str) -> str:
    """The name without vowel and stretch marks, its letters as the Arabic security words are written."""
    if text.isascii():
        return text
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) not in ("Mn", "Cf")
                   ).translate({k: v for k, v in _ARABIC_FORMS.items() if k not in (0x0629, 0x0649)})


_NOT_ASCII_WORD, _LEADING_ZEROS = re.compile(r"[^a-z0-9]+"), re.compile(r"(?<!\d)0+(?=\d)")


def camera_fold(text) -> str:
    """A name folded as loosely as it can be heard or written: letter forms, case, accents, digit forms, leading zeros,
    spaces and punctuation out. Used only where a match makes a call STRICTER."""
    text = str(text)
    if text.isascii():
        norm = _NOT_ASCII_WORD.sub("", text.casefold())
    else:
        import unicodedata
        norm = unicodedata.normalize("NFKD", text).casefold().translate(_SQUASHED)
    return _LEADING_ZEROS.sub("", norm) if "0" in norm else norm


def _spellings(text) -> list:
    """The folded name, and, when a word of it mixes letters and digits, the same with each digit of that word read as the
    letter it looks like. The first one is always the name as it stands, so "HDMI1" stays what it is."""
    base = arabic_fold(text)
    words = re.findall(r"[^\W_]+", base)
    if not any(w.isalnum() and not w.isalpha() and not w.isdecimal() for w in words):
        return [base]
    out = [base]
    for table in _LOOK_ALIKES:
        t = re.sub(r"[^\W_]+", lambda m: m[0] if m[0].isdecimal() else m[0].translate(table), base)
        if t not in out:
            out.append(t)
    return out


def joined_camera_word(text, long_words=LONG_CAMERA_WORDS) -> bool:
    """R01: a long camera word stands anywhere in this id or name, joined to other words or not; or a part of it ends in
    "cam" or "cams". Fix round 1 (H7-06): read in every spelling of _spellings, the Arabic alphabet included."""
    for t in _spellings(text):
        sq = "".join(c for c in t if c.isalnum())
        if any(w in sq for w in long_words + LONG_CAMERA_WORDS_AR) or any(
                w.rstrip("0123456789").endswith(("cam", "cams")) for w in re.split(r"[\W_]+", t)):
            return True
    return False


# Decision 12 (DC01 of the design): camera and doorbell apps and makers. A name the owner declares plain is ignored when
# one of its words, or the whole name, begins with one of these. A list like this is never complete: it only keeps
# today's question, and refusing too much is the safe side. Fix round 1 (H7-04): ONE list, with every maker, app and
# recorder any other list of this file knows (the camera media sources, the camera systems).
CAMERA_APP_NAMES = tuple(dict.fromkeys((
    "ring", "blink", "hikconnect", "hikvision", "arlo", "nest", "eufy", "eufysecurity", "wyze", "tapo", "doorbird",
    "ezviz", "lorex", "swann", "reolink", "imou", "dahua", "amcrest", "annke", "simplisafe", "canary", "kasa",
    "ubiquiti", "unifi", "ivms", "gdmss", "xmeye", "tuya", "smartlife", "yi", "ycc365", "v380",
    "scrypted", "foscam", "vivotek", "zoneminder", "shinobi", "agentdvr", "ispy")
    + tuple(k for k, v in MEDIA_SOURCES.items() if v[0] == "camera" and k not in ("camera", "image"))
    + CAMERA_SYSTEM_NAMES + ("frigate", "unifiprotect", "reolink", "motioneye", "blueiris")))
# Fix round 1 (H7-06), narrowed by the lead's N20: the same names in the id or a name of a PLUG (R01), as whole words. R01
# acts on every plug with no `feeds` answer, so a name counts there only when it is marked "camera only": its maker or
# program makes cameras or recorders and no plugs. Every name of the one list is marked here; in doubt "also plugs", and a
# name with no mark does not count. The owner's `feeds` answer is the remedy for a plug with such a name that does feed a
# camera.
CAMERA_ONLY, ALSO_PLUGS, ORDINARY_WORD = "camera only", "also plugs", "an ordinary word, or too short"
MAKER_MARKS = {
    **dict.fromkeys(("agentdvr", "annke", "arlo", "blueiris", "doorbird", "eufysecurity", "frigate", "frigatenvr",
                     "gdmss", "hikconnect", "ispy", "ivms", "lorex", "motioneye", "reolink", "scrypted",
                     "shinobi", "simplisafe", "surveillancestation", "unifiprotect", "v380", "vivotek", "xmeye", "ycc365",
                     "zoneminder"), CAMERA_ONLY),
    # plugs, bulbs, heating or network gear under the same name, or it may be so (HOUSE-R107: Dahua's ICS1-W2 and
    # Hikvision's DS-PSP1-WE are plugs)
    **dict.fromkeys(("amcrest", "dahua", "eufy", "ezviz", "foscam", "hikvision", "imou", "kasa",
                     "netatmo", "smartlife", "swann", "tapo", "tuya", "ubiquiti", "unifi", "wyze"), ALSO_PLUGS),
    # a ring light, a blinking light, a nest of tables, a canary lamp
    **dict.fromkeys(("ring", "blink", "nest", "canary", "yi"), ORDINARY_WORD),
}
_PLUG_MAKERS = frozenset(n for n in CAMERA_APP_NAMES if MAKER_MARKS.get(n) == CAMERA_ONLY)


def plug_feeds_camera(text) -> bool:
    """R01 (fix round 1, H7-06; N20): this id or name of a plug says a camera: a camera word in any spelling, or as whole
    words the name of a maker or app that makes cameras and no plugs ("arlo", "blue iris")."""
    if joined_camera_word(text, PLUG_CAMERA_WORDS):
        return True
    for t in _spellings(text):
        ws = [w for w in re.split(r"[\W_]+", t) if w]
        if "monitor" in "".join(ws) and any(w.startswith(("baby", "babies")) for w in ws):
            return True
        ws += [w.rstrip("0123456789") for w in ws]
        if any(w in _PLUG_MAKERS for w in ws) or any(a + b in _PLUG_MAKERS for a, b in zip(ws, ws[1:])):
            return True
    return False


def _alphabet(c: str) -> str:
    import unicodedata
    first = unicodedata.name(c, "?").split(" ")[0]
    # one language writes these four together
    return "EAST ASIAN" if first in ("CJK", "HIRAGANA", "KATAKANA", "HANGUL", "KATAKANA-HIRAGANA") else first


def mixes_alphabets(text) -> bool:
    """Fix round 1 (H7-04): one word holds letters of two alphabets ("Camera" with a Cyrillic a): no word of any
    language, but one that looks like another."""
    import unicodedata
    if str(text).isascii():
        return False
    norm = unicodedata.normalize("NFKC", str(text))
    return any(len({_alphabet(c) for c in w if unicodedata.category(c) in ("Lu", "Ll", "Lt", "Lo")}) > 1
               for w in re.findall(r"[^\W_]+", "".join(c for c in norm if unicodedata.category(c) not in ("Mn", "Cf", "Lm"))))


def declared_name_why(text, security_words=(), security_phrases=()) -> str:
    """Decision 12: "" when a name the owner declared plain (an input, an app, a channel) may be used without a
    question; else why the brain ignores it, whatever the owner's file says. The caller gives the policy's own security
    words and phrases. Asked of the declared name and of the words of the call alike. Fix round 1 (H7-04): every test is
    made on the name as written and on each folded spelling of it."""
    if not isinstance(text, str) or not squeeze(text):
        return "not a name"
    if text.lower().startswith("media-source:") or plain_words_why(text, "media_content_id"):
        return "an address, a path or a media source"
    if mixes_alphabets(text):
        return "a word that mixes two alphabets"
    if _CAMERA_MEDIA_RE.search(text):
        return "a camera word or a camera system's name"
    for t in dict.fromkeys([text, _unmarked(text)] + _spellings(text)):
        why = _declared_spelling_why(t, security_words, security_phrases)
        if why:
            return why
    return ""


def _declared_spelling_why(text: str, security_words, security_phrases) -> str:
    words = set(words_of(text)) | set(re.split(r"[\W_]+", text.casefold())) - {""}
    whole = squeeze(text)
    if _camera_word(text) or joined_camera_word(text) or joined_camera_word(whole):
        return "a camera word or a camera system's name"
    if any(w.startswith(CAMERA_APP_NAMES) for w in words | {whole, camera_fold(text)}):
        return "a camera or doorbell app"
    if any(w.startswith(tuple(NOT_PLAIN_SOURCE_NAMES)) for w in words | {whole}):
        return "a receiver that shows another device's screen"
    if words & set(security_words) or any((p in text.casefold() if not p.isascii() else p in "_".join(words_of(text)))
                                          for p in security_phrases):
        return "a security word"
    return ""


def search_words_why(text: str) -> str:
    """T02 (fix round 7): "" when this value is plain search words by SEARCH_RULE; else why it is not."""
    import unicodedata
    if not isinstance(text, str):
        return "a value that is not a text"
    norm = unicodedata.normalize("NFKC", text).strip(" ")
    if "\\" in norm or "//" in norm:
        return "an address or a path, which the brain does not read"
    if norm.lower().startswith(("/",) + NOT_PLAIN_STARTS):
        return "a value that begins like a file or a web host"
    for c in norm:
        if c != "/" and not _plain_char(c):
            return "a character the brain does not read as words (U+%04X)" % ord(c)
    if re.search(r":[/\\]", norm):
        return "an address or a path, which the brain does not read"
    for tok in norm.split(" "):
        if "/" not in tok:
            continue
        if "." in tok or ":" in tok:
            return "an address or a path, which the brain does not read"
        for i, c in enumerate(tok):
            if c == "/" and not (0 < i < len(tok) - 1 and tok[i - 1].isalnum() and tok[i + 1].isalnum()):
                return "an address or a path, which the brain does not read"
    return ""


def source_kind(text: str) -> tuple[str, str]:
    """H10 (fix round 7): ("camera" | "unreadable" | "", why) for the name of an input, a source or an app."""
    if not isinstance(text, str):
        return "unreadable", "a value that is not a text"
    if _CAMERA_MEDIA_RE.search(text) or _camera_word(text):
        return "camera", "a source, an app or content named for a camera"
    if plain_source_name(text):
        return "", ""
    return "unreadable", "an input, a source or an app that is not on the plain list"


def content_kind(text: str, key: str | None = None) -> tuple[str, str]:
    """Fix round 6 (H8): ("camera" | "unreadable" | "", why) for a text value that is not a target.
    "camera": a camera's picture or a source named for one (the better question; the list in front);
    "unreadable": anything not on the closed list of plain forms; "": plain words, an id, or a plain media source."""
    if _CAMERA_MEDIA_RE.search(text):
        return "camera", "a camera's picture"
    m = re.search(r"media-source://([^/\s]*)", text, re.I)
    if m and MEDIA_SOURCES.get(m.group(1).lower(), ("",))[0] == "camera":
        return "camera", "a camera's recording or picture"
    if key in SOURCE_NAME_KEYS:
        return source_kind(text)                  # H10 (fix round 7): the closed list of plain names
    if key in SOURCE_KEYS and _camera_word(text):
        return "camera", "a source, an app or content named for a camera"
    if key in SEARCH_KEYS:
        why = search_words_why(text)              # T02 (fix round 7): search words are words
        return ("unreadable", why) if why else ("", "")
    src = plain_source_why(text)
    if src is not None:
        return ("unreadable", src) if src else ("", "")
    why = plain_words_why(text, key)
    if why:
        return "unreadable", why
    return "", ""


def address_kind(text: str) -> tuple[str, str]:
    """Kept for readers of fix round 5: the content test for the key that carries what to play (H8)."""
    return content_kind(text, "media_content_id")


# A value written as one of the house system's templates is worked out by the house system, not read by the brain
TEMPLATE_MARKS = ("{{", "{%", "{#")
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
    op: str = "other"            # on off toggle lock unlock arm disarm open close position state read list view
    #                              setting other
    values: list = field(default_factory=list)     # the values of a state or position write
    entities: list = field(default_factory=list)   # entity ids named (lower case, trimmed), in order
    candidates: list = field(default_factory=list)  # rows a name or area matched (one or several)
    unresolved: bool = False     # a name, area or entity field that names no single row
    domains: list = field(default_factory=list)    # domains given in the call (a domain field, "lock.unlock")
    device_classes: list = field(default_factory=list)  # device classes given in the call (fix round 3, W01)
    areas: list = field(default_factory=list)      # areas the call selects by (fix round 3, W02)
    unreadable: str = ""         # why the arguments cannot be read ("" when they can)
    tool_words: list = field(default_factory=list)
    # fix round 4 (H5)
    tool_domains: tuple | None = None   # the domains the tool (or its service) acts on; None: the device decides
    unseen: list = field(default_factory=list)     # target keys the owner's table cannot resolve (UNSEEN_TARGET_KEYS)
    camera_media: bool = False   # a media value that is a camera's picture (V04)
    settings: list = field(default_factory=list)   # the plain setting keys the call carries
    wide: bool = False           # an entity field holds "all", a pattern or a template: it may reach any device
    # fix round 7 (H9): devices named by their own entity id in an entity field that the owner's table does not hold;
    # each is read by its id's domain and decided like a security row of that domain (policy.entity_class: unclassed)
    no_row: list = field(default_factory=list)
    # round 7 (N2): why a name in the call may be answered on the house server by another device than the table's row
    doubt: str = ""
    unmatched: bool = False      # fix round 1 (H7-03): a name that is no one row's (none, or several), nor a room's

    @property
    def devices(self) -> list:
        """Every device the call may reach: the entity ids, then the rows a name or area matched."""
        named = set(self.entities)
        return self.entities + [c for c in self.candidates if c not in named]

    @property
    def domain_filter(self) -> list:
        """Fix round 4 (V03): the domains an area call is limited to: the call's own domain fields, else the domains
        the tool itself fixes (a light intent reaches lights only)."""
        given = [d for d in self.domains if d != "homeassistant"]
        if given:
            return given
        return list(self.tool_domains) if self.tool_domains else []


def row_names(want: str, table: dict) -> list:
    """The rows whose own name is `want` (any case, trimmed)."""
    w = str(want).strip().lower()
    index = getattr(table, "names", None)        # a table of the policy folder: worked out when it was loaded (R101)
    if index is not None:
        return list(index.by_name.get(w, ())) if w else []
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
    named = set(by_name)
    return by_name + [e for e in by_area if e not in named], False


def resolve_name(raw: str, table: dict, key: str, house=None, assistant: bool = False) -> tuple[list, bool, str]:
    """(rows, is an area call, doubt) for the value of a name or area field. Round 7 (decision 14, N2, N5): `house` is
    what the house server's own devices answer to (owner_files.HouseNames), or None for a table loaded in-process with
    no policy folder: then exactly name_or_area. `doubt` says why the house server may answer the name with another
    device than the table's row. N5: with a fresh device list, a name of the assistant's own tools that is also a room's
    is judged like any other name (the real server reads `name` as a device name only), for a comfort row alone."""
    rows, area_here = name_or_area(raw, table, key)
    if house is None or key in AREA_KEYS:
        return rows, area_here, ""               # an area call: the policy checks every device of the room
    if area_here:
        return rows, area_here, "a name that is only a room's"
    if len(rows) > 1 and assistant and key == "name" and house.fresh:
        own = row_names(raw, table)
        if len(own) == 1 and house.is_comfort(own[0]) and not house.name_doubt(raw, own[0]):
            return own, False, ""
    return rows, area_here, house.name_doubt(raw, rows[0]) if len(rows) == 1 else ""


def is_area(want: str, table: dict) -> bool:
    w = str(want).strip().lower()
    index = getattr(table, "names", None)
    if index is not None:
        return bool(w) and w in index.by_area
    return bool(w) and any(isinstance(row, dict) and str(row.get("area", "")).strip().lower() == w
                           for row in (table or {}).values())


def area_reach(areas, domains, table: dict) -> tuple[list, list]:
    """Fix round 3 (W02): (rows whose recorded area is one of `areas`, rows an area call may reach). The reach adds
    every row with no area recorded, because the house system may have it in that area; with a domain field, only
    rows of those domains. Devices the table does not hold are not in it: see policy.house_class."""
    want = {str(a).strip().lower() for a in areas}
    exact, reach = [], []
    index = getattr(table, "names", None)
    if index is not None:
        exact = [e for a in sorted(want) for e in (index.by_area.get(a, ()) if a else index.no_area)
                 if not domains or domain_of(e) in domains]
        exact = sorted(exact) if len(want) > 1 else exact
        rest = [] if "" in want else [e for e in index.no_area if not domains or domain_of(e) in domains]
        return exact, sorted(exact + rest) if rest else list(exact)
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


def area_id_of(area) -> str:
    """The id the house system makes of a room's name ("Living room" -> "living_room")."""
    return re.sub(r"[\W_]+", "_", str(area or "").casefold()).strip("_")


def area_by_id(area_id: str, table: dict) -> list:
    """Round 7, fix round 3 (HOUSE-R201): the rows whose recorded room has this id, as far as its name tells. Used to name
    devices to the owner, never to call a room safe: the table does not record area ids."""
    want, index = area_id_of(area_id), getattr(table, "names", None)
    if index is not None:
        return list(index.by_area_id.get(want, ())) if want else []
    return [e for e, row in sorted((table or {}).items())
            if isinstance(row, dict) and want and area_id_of(row.get("area")) == want]


# Round 7, fix round 3 (HOUSE-R202): a call that names more devices than this is refused whole. By measurement: the longest
# hold of the event loop at this number is under 50 ms (ROUND-7-SETUP.md, "fix round 3").
MAX_NAMED = 100


def names_too_many(args, table: dict | None = None) -> bool:
    """The call names over MAX_NAMED devices: every id it holds, and every other text in a field that names or selects
    devices. It stops counting there."""
    left = [MAX_NAMED]

    def walk(v, key, depth) -> bool:
        if depth > MAX_DEPTH + 1:
            return False
        if isinstance(v, dict):
            for k, x in v.items():
                k2 = str(k).strip().lower()
                if _WHOLE_ENTITY_RE.match(k2) and _device_string(k2, table):
                    left[0] -= 1
                if left[0] < 0 or walk(x, k2, depth + 1):
                    return True
            return False
        if isinstance(v, (list, tuple)):
            return any(walk(x, key, depth + 1) for x in v)
        if isinstance(v, str):
            found = 0
            for m in _ENTITY_RE.finditer(v.lower()):
                found += key in ENTITY_KEYS or _device_string(m.group(0), table)
                if found > left[0]:
                    break
            left[0] -= found or key in TARGET_KEYS
        return left[0] < 0
    return walk(args or {}, None, 0)


def _device_string(e: str, table: dict) -> bool:
    return domain_of(e) in HOUSE_DOMAINS or e in (table or {})


def _is_read_name(words) -> bool:
    """H3: every word of the tool's name is a read word, at least one says get, read, list or status, none says set,
    update, write, change or call (a closed vocabulary, so a closed list of names)."""
    ws = set(words)
    return bool(ws & set(READ_WORDS)) and ws <= READ_VOCAB and not ws & set(WRITE_WORDS)


def _number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _kind_ok(v, kind: str) -> bool:
    """H5 (1): a setting's value is of the kind the house system expects for it."""
    if kind == "number":
        return _number(v)
    if kind == "text":
        return isinstance(v, str)
    if kind == "bool":
        return isinstance(v, bool)
    if kind == "numbers":
        return isinstance(v, (list, tuple)) and bool(v) and all(_number(x) for x in v)
    if kind == "code":
        return isinstance(v, str) or _number(v)
    if kind == "volume_step":                    # round 7 (N4)
        return v in ("up", "down") if isinstance(v, str) else type(v) is int and -100 <= v <= 100
    return False


def _texts_only(v) -> bool:
    return isinstance(v, str) or (isinstance(v, (list, tuple)) and all(isinstance(x, str) for x in v))


def read_call(short: str, args, table: dict | None = None, *, require_rows: bool = False, house=None) -> Reading:
    """Read a house call. `short` is the tool's own name (no server prefix), `table` the owner's rows (entity id ->
    row with name and area) for calls that name a device by name or area. With `require_rows` (the policy), a device
    the table does not hold makes the call unreadable (H5 (1): every target resolves to rows of the owner's table),
    except a device named by its own entity id in an entity field (fix round 7, H9: read by its id's domain, `no_row`).
    Fix round 4 (H5): a call is readable only when its tool is on HOUSE_TOOLS (or a read name), every key is known
    for it, every target and setting value is of the kind expected, and its service (if any) is on SERVICE_TABLE;
    otherwise `unreadable` says why and `op` is "other". Never raises.
    Round 7: with `house` (the policy, for a table of the policy folder), each name is also checked against what the
    house server's devices answer to (`doubt`)."""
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
    settings: dict[str, list] = {}
    field_ids: list = []                         # fix round 7 (H9): ids named in an entity field
    contents: list = []                          # fix round 7 (H10): what play_media is told to play
    shown: list = []                             # round 7 (decision 11): what names an input, an app, a channel, a title
    names_read: set = set()
    name = tool_key(short) or ""                 # fix round 5 (V15): the exact name only

    def bad(why: str):
        r.unreadable = r.unreadable or why

    def walk(v, key: str | None, depth: int):
        if depth > MAX_DEPTH:
            bad("the arguments nest too deep to read")
            return
        if isinstance(v, dict):
            for k, x in v.items():
                k2 = str(k).strip().lower()
                keys.add(k2)
                # fix round 3 (W03): a device id used as an argument's name ({"lock.front_door": "unlocked"}) is a
                # device the call reaches (the key itself is unknown, so the call stays unreadable)
                if _WHOLE_ENTITY_RE.match(k2) and _device_string(k2, table) and k2 not in r.entities:
                    r.entities.append(k2)
                # H5 (1): a target value is a text or a list of texts; a container is a set of named fields
                if k2 in TARGET_KEYS and not _texts_only(x):
                    bad(f"a {k2[:30]} that is not a text or a list of texts")
                if k2 in VALUE_KEYS and isinstance(x, (list, tuple, dict)):
                    bad(f"a {k2} value that is not one value")
                if k2 in CONTAINER_KEYS and not isinstance(x, dict):
                    bad(f"a {k2} field that is not a set of named fields")
                # H5 (1, 2): a key that selects devices by area id, floor, label, device id ...: no single device
                if k2 in UNSEEN_TARGET_KEYS:
                    if k2 not in r.unseen:
                        r.unseen.append(k2)
                    r.unresolved = True
                if k2 in SETTINGS:
                    settings.setdefault(k2, []).append(x)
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
                bad(f"the {key} field is not a name")
            return
        if key == "domain":
            if isinstance(v, str):
                r.domains.append(v)              # exact: "Lock" is no domain of the house system
            else:
                bad("the domain field is not a name")
            return
        if key == "device_class":
            if isinstance(v, str):
                r.device_classes.append(v)       # fix round 3 (W01): checked against every device it may reach
            else:
                bad("the device class field is not a name")
            return
        if key in VALUE_KEYS:
            values[VALUE_KEYS[key]].append(v)
            return
        if not isinstance(v, str):
            return                               # a setting's kind is checked below; a target's above
        if any(m in v for m in TEMPLATE_MARKS):
            bad("a template, which the brain cannot read")
        if key not in TARGET_KEYS:
            ak, why = content_kind(v, key)       # V04, fix round 6 (H8): the closed list of plain forms
            if ak == "camera":
                r.camera_media = True            # a camera's picture played elsewhere is viewing a camera
            elif ak == "unreadable":
                bad(why)
        if key == "media_content_id":
            contents.append(v)
        if key in ("source", "media_content_id", "search_query"):
            shown.append(v)
        found = [f"{m.group(1)}.{m.group(2)}" for m in _ENTITY_RE.finditer(v.strip().lower())]
        if key in AREA_KEYS and found:
            # fix round 1 (H7-08): an id in a room field is never a device, and no room the table can vouch for
            r.unresolved = r.unmatched = True
            found = []
        elif key in DEVICE_NAME_KEYS and found != [v.strip().lower()]:
            # fix round 1 (H7-03): an id in a name field counts only when the WHOLE text is that id; anything else is a
            # name like any other ("light.lamp." may be a lock's)
            found = []
        if key in ENTITY_KEYS:
            field_ids.extend(found)
        if key not in ENTITY_KEYS:
            found = [e for e in found if _device_string(e, table)]     # fix round 3 (W08): "snap.jpg" is no device
        for e in found:
            if e not in r.entities:
                r.entities.append(e)
        if key in ENTITY_KEYS:
            parts = [p for p in re.split(r"[,;\s]+", v.strip().lower()) if p]
            if not parts or not all(_WHOLE_ENTITY_RE.match(p) for p in parts):
                bad("an entity field that is not only entity ids")     # "all", "*", a template, a pattern
                r.wide = True
        elif key in NAME_KEYS and found:
            if house is not None:                # round 7 (N2): an id in a name field is a name on the house server
                r.doubt = r.doubt or (house.name_doubt(v, found[0]) if len(found) == 1 else "a name with several ids")
        elif key in NAME_KEYS:
            # fix round 3 (W02): a name is a row's own name; an area (or a name that is only an area's) selects every
            # device the house system has there, which the brain cannot see, so it names no single device
            if (key, v) in names_read:           # written twice: read once (fix round 3, HOUSE-R202)
                return
            names_read.add((key, v))
            want = v.strip().lower()
            rows, area_here, doubt = resolve_name(v, table, key, house, name in ASSISTANT_TOOL_ARGS)
            r.doubt = r.doubt or doubt
            if area_here:
                r.areas.append(want)
            seen = set(r.candidates)
            r.candidates.extend(e for e in rows if e not in seen)
            if area_here or len(rows) != 1:
                r.unresolved = True
                r.unmatched = r.unmatched or not area_here
            elif rows[0] not in r.entities:
                r.entities.append(rows[0])

    walk(args, None, 0)
    unknown = sorted(k for k in keys if k not in KNOWN_KEYS)
    if unknown:
        bad(f"an argument the brain cannot read ({unknown[0][:30]})")
    # round 7 (N1): the real server drops an argument its tool does not declare
    undeclared = _undeclared(name, args)
    if undeclared is not None:
        bad(f"an argument the house system's own tool does not take ({undeclared[:30]})")
    # the services named (generic tools, or a service field beside a named tool): each must be on SERVICE_TABLE
    named = []
    for s in services:
        v = s                                    # exact: "ON" or " lock" is no service of the house system
        if "." in v:
            d, v = v.split(".", 1)
            r.domains.append(d)
        entry_s = SERVICE_TABLE.get(v)
        if entry_s is None and "script" in r.domains and re.fullmatch(r"[a-z0-9_]+", v):
            # the house system runs script.<id> when its id is called as a service of the script domain
            entry_s = ("on", None)
            if f"script.{v}" not in r.entities:
                r.entities.append(f"script.{v}")
        named.append(entry_s)
    if any(x is None for x in named):
        bad("a service the brain does not know")
    ops = {x[0] for x in named if x}
    no_values = not values["state"] and not values["position"]
    entry = HOUSE_TOOLS.get(name)
    if entry is not None and entry[0] == "generic":
        if len(ops) == 1:
            op = next(iter(ops))
            r.tool_domains = next(x[1] for x in named if x)
        else:
            op = "other"
            bad("a service call that names no service, or several")
    elif entry is not None:
        op, r.tool_domains = entry[0], entry[1]
        own = own_services(name)
        if (ops and ops != {op}) or any((s.split(".", 1)[-1] if isinstance(s, str) else s) not in own
                                        for s in services):
            op = "other"                         # the name and a service field disagree (fix round 5, V12)
            bad("the tool's name and its service field disagree")
        if name in ASSISTANT_READ_TOOLS and keys:
            # the house system's assistant read tools take no argument: GetLiveContext reads every device whatever
            # it is given, so a device named beside it does not narrow what it reads
            bad("an assistant read tool given arguments it does not take")
        if op == "read" and not (not services and keys <= set(SELECTOR_KEYS) and no_values):
            bad("a read that carries more than the fields that name a device")
    elif _is_read_name(r.tool_words):
        if not services and keys <= set(SELECTOR_KEYS) and no_values:
            op = "read"
        else:
            op = "other"
            bad("a read that carries more than the fields that name a device")
    else:
        op = "other"
        bad("a tool the brain does not know")
    if op == "read":
        # fix round 3 (W04): a read that names no device is a list only when the tool's words say list; "get_state"
        # with no device reads every device's state, the cameras' included
        op = "list" if ("list" in r.tool_words and not (r.entities or r.candidates or r.unresolved)) else "read"
    # a value key belongs only to its own kind of write, and is of the kind expected
    if values["state"] and op != "state":
        bad("a state value in a call that is not a state write")
    if values["position"] and op != "position":
        bad("a position value in a call that is not a position call")
    if op == "state":
        r.values = values["state"]
        if not r.values or not all(isinstance(v, str) for v in r.values):
            bad("a state write whose value is not a text")
    elif op == "position":
        r.values = values["position"]
        if not r.values or not all(_number(v) for v in r.values):
            bad("a position call whose position is not a number")
    # (A domain's own service acts only on devices of that domain in the house system, so a device of another domain
    # named beside it is not reached by it; the closed list and the comfort rule judge every device named anyway.)
    given = [d for d in r.domains if d != "homeassistant"]
    # H5 (1): a setting is readable only for the domains that take it, with a value of its kind
    reach = {domain_of(e) for e in r.entities} | set(given)
    if not reach and r.tool_domains:
        reach = set(r.tool_domains)
    for k, vals in settings.items():
        doms, kind = SETTINGS[k]
        if op not in SETTING_OPS.get(k, SETTING_OPS_DEFAULT):
            bad(f"a {k} setting in a call that does not take it")
        elif not reach or not reach <= set(doms):
            bad(f"a {k} setting for a device that does not take it")
        elif name not in SETTING_TOOLS_ONLY.get(k, (name,)):
            bad(f"a {k} setting in a call that does not take it")
        elif not all(_kind_ok(v, kind) or (k == "is_volume_muted" and name in MUTE_TEXT_TOOLS and isinstance(v, str)
                                           and v.lower() in ("true", "false")) for v in vals):
            bad(f"a {k} value that is not a {kind}")
        r.settings.append(k)
    # H11 (fix round 8, S01): the media class of a search and the media type of play_media are on one closed list
    for k in MEDIA_CLASS_KEYS:
        for t in settings.get(k, []):
            if media_class_kind(t)[0] == "unreadable":
                bad(media_class_kind(t)[1])
    # H10 (fix round 7): play_media told to open an app, an input or a source names it by its content: the same
    # closed list of plain names as a source. H11 (fix round 8, S01): so do the search words of a search whose class
    # names an app; a search for an app that gives no words names no app the brain can read.
    app_named = [(k, w) for k, w in (("media_content_type", contents), ("media_class", settings.get("search_query", [])))
                 if any(media_class_kind(t)[0] == "app" for t in settings.get(k, []))]
    for k, words in app_named:
        if not words:
            bad("an app named by no words the brain can read")
        for v in words:
            ak, why = source_kind(v)
            if ak == "camera":
                r.camera_media = True
            elif ak == "unreadable":
                bad(why)
    # Round 7 (decision 11, N3): the owner's answers about a player. A call that names no single device may reach any.
    players = [table.get(e) for e in r.devices] if r.devices and not (r.unresolved or r.areas or r.wide) \
        else list(table.values())
    players = [p for p in players if isinstance(p, dict)]
    if shown:
        marked = {camera_fold(x) for p in players for x in p.get("camera_sources") or () if isinstance(x, str)}
        if marked and any(camera_fold(v) in marked for v in shown):
            r.camera_media = True                # the owner said it shows a camera, whatever it is called
    if (name == "hass_media_search_and_play" or "search_query" in keys) and any(p.get("library_has_footage")
                                                                                for p in players):
        bad("a search in a player's library that holds camera footage")
    if require_rows:
        # fix round 7 (H9, the spec's rule, no stricter): a device named BY ITS OWN ENTITY ID in an entity field, of a
        # domain the house system has, is read by that domain even when the owner's table has no row for it; the
        # policy then decides it like a security row of that domain (entity_class: "unclassed"). A device the table
        # does not hold that is named any other way (an id in another field, a name, an area), or whose domain is not
        # one of the house system's, still makes the call unreadable.
        for e in r.entities:
            if e in table:
                continue
            if e in field_ids and domain_of(e) in HOUSE_DOMAINS and not r.unreadable:
                if e not in r.no_row:
                    r.no_row.append(e)
                continue
            bad("a device the owner's table does not hold")
            break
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
        return d not in CAMERA_DOMAINS           # (d); fix round 8 (S02): an image entity is a camera's picture
    rule = CROWN_LIST.get(d)
    if isinstance(rule, dict):                   # (a), (b), (c)
        if r.op in rule["ops"]:
            return True
        if r.op == "state":
            return bool(r.values) and all(isinstance(v, str) and v in rule["state"] for v in r.values)
        if r.op == "position" and "position" in rule:
            return bool(r.values) and all(_is_closed_position(v) for v in r.values)
        return False
    if d not in PLAIN_SWITCH_DOMAINS:
        return False                             # a camera, a siren, a scene, a script, a select ...: the phone
    return r.op in CROWN_LIST["plain_switch"] and plain_words_ok      # (e)


def confirm_by(r: Reading, entity_class, plain_words_ok: bool, table: dict | None = None,
               row_words_ok=None) -> tuple[str, str]:
    """('phone' | 'crown_or_phone', why) for a security or unclassed house call of the unlocked owner.
    `entity_class(entity)` gives 'comfort', 'security' or 'unclassed' from the owner's table; `table` is that table
    (for the device-class check); `row_words_ok(entity)` is False when the row's own id, name or area holds a word of
    the spec's security class (rule (e), fix round 3, W07)."""
    if r.camera_media:
        return "phone", "a camera's picture played on another device"          # V04: viewing a camera
    if r.op == "list" and not r.devices and not r.unresolved:
        if any(c in r.domains or c in r.device_classes for c in CAMERA_DOMAINS):     # fix round 8 (S02)
            return "phone", "a list of the cameras"
        return "crown_or_phone", "a read-only list of devices"                     # (f)
    if r.unreadable:
        return "phone", r.unreadable
    if r.doubt:
        return "phone", r.doubt                                                    # round 7 (N2)
    if r.unresolved or r.areas or not r.entities:
        return "phone", "the call names no single device"
    table = table or {}
    proved = False
    for e in r.devices:
        if not fields_fit(r, e, table.get(e)):                                     # fix round 3 (W01)
            return "phone", f"a domain or device class field that is not {e}'s own"
        c = entity_class(e)
        if c == "comfort":
            continue
        plain_ok = plain_words_ok and (row_words_ok is None or row_words_ok(e))
        if not entity_on_list(r, e, plain_words_ok=plain_ok):
            return "phone", f"{r.op} on {e} is not on the short list a crown hold may approve"
        proved = True
    if not proved:
        # fix round 7 (T03): every device the call reaches is a comfort row, so it is asked only because a word of the
        # security lists stands in it (or a field the comfort rule could not accept): no verb of the crown list is
        # proved on a security device, so H1's default holds: the paired phone (spoken with the warning form)
        return "phone", "a comfort device asked only because a security word stands in the call"
    return "crown_or_phone", "locking, arming, closing, a read or a plain switch"
