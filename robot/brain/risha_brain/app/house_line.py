"""Round 6 (G2, G3): the [house] line and the house_devices tool.

The policy already lets the unlocked owner switch a comfort device without a question, and lets a guest do so when
the owner's guest switch is on (spec leaves brain.policy_defaults.house_controls.owner_rule, classes.comfort,
guests), but only for a call that names one device. The model had no device ids, so it asked the house connector for
the device list, a call that names no single device and so takes the security class (house_controls.unclassed, kept
in force and unchanged). This module gives the model, from the owner's table the brain already holds, the comfort
devices the present speaker may switch: entity ids and the owner's names only. Nothing here changes a decision; the
policy decides every call as before. Design: design/rev-c/round6/DESIGN-MIND.md sections 3 and 4 with the plan check's
changes P12 and P13.

What the line and the tool never carry: a device's state; a security or unclassed row; how many security devices
there are; for a guest with the switch off, any device at all (only the spec's sentence).
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time

from .. import owner_files
from ..house_index import HouseTable

HOUSE_TOOL = "mcp__homeassistant__turn_on"      # the probe call: what deciding one device's comfort call would see
MAX_LISTED = 30
MAX_CHARS = 1500
MAX_FOUND = 20
NAME_CHARS = 40
KINDS = {"light": ("light",), "climate": ("climate",), "fan": ("fan",), "media": ("media_player",),
         "blind": ("cover",), "scene": ("scene",), "switch": ("switch",)}

# P13: the words of the spec's security class (house_controls.classes.security), English and Arabic. A row whose
# entity id, name or area holds one is left out of the line and the tool, whatever its class (extra caution: it can
# still be switched by its id, which the policy decides; only its listing is dropped).
SECURITY_WORDS = ("lock", "locks", "alarm", "alarms", "garage", "gate", "gates", "door", "doors", "window", "windows",
                  "camera", "cameras", "siren", "sirens", "safe", "keypad", "code", "codes", "intercom", "doorbell",
                  "valve", "valves", "water", "gas", "security",
                  "cctv", "cam", "cams")                       # fix round (M08): hints a camera
SECURITY_WORDS_AR = ("قفل", "إنذار", "انذار", "كراج", "جراج", "مرآب", "بوابة", "باب", "نافذة", "شباك", "كاميرا",
                     "صفارة", "سارينة", "خزنة", "لوحة المفاتيح", "رمز", "انتركم", "إنتركم", "جرس", "صمام", "ماء",
                     "مياه", "غاز", "أمن")

# round 7 (decision 17): the guests-off line gives the sentence that fits what a guest asks for, so a guest who asks
# for a lock, an alarm, a door or a camera never hears that the owner can turn it on; the security sentence is the
# spec's security_to_guest without its last sentence ("I can do the lights ..."), which is not true while guests are
# off (design/rev-c/round7/SPEC-PROPOSALS.md)
LINE_GUESTS_OFF = ('[house] guests can\'t use the house controls here; for lights, heating, music or blinds, if asked, '
                   'say: "{sentence}"; for locks, alarms, doors, the garage or cameras, if asked, say: "{security}"')
# round 7 (decision 17, U3-07): the owner's line says that a device it does not list can still be asked for
LINE_OWNER_MORE = (". A device not listed can still be asked for: call it by its entity id (the domain and the room "
                   "from their words), and the robot asks the owner first, with a crown hold or the phone.")
LINE_NONE = "[house] no house devices you may switch are set up yet"
LINE_LIST = "[house] devices you may switch now, by entity id: {rows}"
LINE_COUNT = ("[house] {n} devices you may switch now; find the one meant with house_devices (words from the "
              "request, or a kind: light, climate, fan, media, blind, scene)")
TOOL_NOTHING = "No device you may switch matches that."

HOUSE_DEVICES_TOOL = (
    "house_devices",
    "Find the house devices you may switch now (entity id and the owner's name), from the owner's device table. "
    "Use it when the [house] line gives a count instead of a list. It never shows a device's state.",
    {"type": "object", "properties": {"words": {"type": "string", "description": "words from the request"},
                                      "kind": {"type": "string", "enum": sorted(KINDS)}},
     "required": []})


def _words(text: str) -> list[str]:
    return [w for w in re.split(r"[\W_]+", str(text or "").lower()) if w]


def _security_hint(entity: str, row: dict) -> bool:
    texts = [entity.replace(".", " "), str(row.get("name") or ""), str(row.get("area") or "")]   # domain included
    ws = set()
    for tx in texts:
        ws.update(_words(tx))
    if ws & set(SECURITY_WORDS):
        return True
    joined = " ".join(texts)
    return any(w in joined for w in SECURITY_WORDS_AR)


def usable_rows(policy, known: dict | None = None) -> list[tuple[str, str]]:
    """[(entity id, owner's name or "")] of the rows the present speaker may switch, sorted by id: the row is comfort
    by the owner's table (security domains and classes stay security whatever the row says), a one-device call to it
    is classed comfort by the policy's own house_class, and its id, name and area hold no security word. For a guest
    with the guest switch off: none."""
    if getattr(policy, "role", "guest") != "owner" and not getattr(policy, "guest_house_allowed", False):
        return []
    return [x for e, row in sorted((getattr(policy, "house_table", None) or {}).items())
            for x in (_usable(policy, e, row, known),) if x is not None]


def _usable(policy, e: str, row, known: dict | None = None) -> tuple[str, str] | None:
    """(id, owner's name) of a row that may be listed, or None. `known`: what was worked out before (HouseLine.warm)."""
    if known is not None and e in known:
        return known[e]
    row = row if isinstance(row, dict) else {}
    if _security_hint(e, row) or policy.entity_class(e) != "comfort" \
            or policy.house_class(HOUSE_TOOL, {"entity": e})[0] != "comfort":
        return None
    return e, str(row.get("name") or "").strip()[:NAME_CHARS]


def _row_text(e: str, name: str) -> str:
    if name and " ".join(_words(name)) != " ".join(_words(e.split(".", 1)[-1])):
        return f"{e} {json.dumps(name, ensure_ascii=False)}"
    return e


def connected(policy, servers=()) -> bool:
    """The house is set up: the owner's table has rows, or a house connector is offered."""
    return bool(getattr(policy, "house_table", None)) or any(str(s).lower() in ("homeassistant", "home_assistant",
                                                                                 "home", "hass", "ha") for s in servers)


def build_house_line(policy, is_connected: bool | None = None, known: dict | None = None) -> str:
    """The [house] line for this turn, or "" when the house is not set up."""
    if not (connected(policy) if is_connected is None else is_connected):
        return ""
    owner = getattr(policy, "role", "guest") == "owner"
    if not owner and not getattr(policy, "guest_house_allowed", False):
        return LINE_GUESTS_OFF.format(sentence=policy.house_refusal("guests_off"),
                                      security=security_sentence_guests_off(policy))
    more = LINE_OWNER_MORE if owner else ""
    rows = usable_rows(policy, known)
    if not rows:
        return LINE_NONE + more
    if len(rows) <= MAX_LISTED:
        line = LINE_LIST.format(rows="; ".join(_row_text(e, n) for e, n in rows)) + more
        if len(line) <= MAX_CHARS:                 # the cap counts the whole line
            return line
    return LINE_COUNT.format(n=len(rows)) + more


def security_sentence_guests_off(policy) -> str:
    """The spec's security_to_guest sentence (as the policy says it) up to its offer of the lights, heating, music
    or blinds, which a guest cannot have while the owner has not allowed guests."""
    full = policy.house_refusal("security")
    cut = full.split(" I can do ", 1)[0]
    return cut if cut != full else full


class HouseLine:
    """build_house_line with a cache keyed by the table, the speaker's role and the guest switch (P13: a lock between
    two turns changes the role, so the next line is built again)."""

    WARM_ROWS = 40                   # a table of more rows is worked out in steps (fix round 1, U7-02)
    WARM_S = 0.005                   # the event loop gets a turn after so long

    def __init__(self):
        self._key = None
        self._line = ""
        self._known: dict = {}       # row -> what _usable says of it, under _known_key
        self._known_key = None

    def known(self, policy) -> dict | None:
        """The rows worked out when the table was loaded (HOUSE-R101) or by warm(), when they still hold for this table,
        device list and time."""
        ready = policy._known("usable") if hasattr(policy, "_known") else None
        if ready is not None:
            return ready
        if self._known_key is None or self._known_key != (self.rows_key(policy), self._digest(policy)):
            return None
        return self._known

    @staticmethod
    def _digest(policy) -> str:
        if isinstance(getattr(policy, "house_table", None), HouseTable):     # it counts its own changes (HOUSE-R101)
            return f"{id(policy.house_table)}.{policy.house_table.version}"
        table = json.dumps(getattr(policy, "house_table", None) or {}, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256(table.encode("utf-8", "backslashreplace")).hexdigest()

    @staticmethod
    def rows_key(policy) -> tuple:
        """What a row's place in the line hangs on besides the speaker: the table, the house's own list, and whether that
        list is fresh (H7-02: a blind is no comfort device without it)."""
        snap = getattr(policy, "house_snapshot", None)
        return (id(getattr(policy, "house_table", None)), len(getattr(policy, "house_table", None) or ()),
                getattr(policy, "files_epoch", 0), bool(getattr(policy, "from_policy_folder", False)), id(snap),
                owner_files.snapshot_fresh(snap, policy.clock()) if snap is not None else False)

    async def warm(self, policy):
        """Work out the rows of a large table in small steps, so that building the line or answering house_devices never
        holds the event loop (a stop, the heartbeat). A change of the table while it runs: nothing is kept."""
        table = getattr(policy, "house_table", None) or {}
        if len(table) <= self.WARM_ROWS or self.known(policy) is not None:
            return
        key, digest = self.rows_key(policy), self._digest(policy)
        known, began = {}, time.perf_counter()
        for e, row in list(table.items()):
            known[e] = _usable(policy, e, row)
            if time.perf_counter() - began > self.WARM_S:
                await asyncio.sleep(0)
                if self.rows_key(policy) != key:
                    return
                began = time.perf_counter()
        self._known, self._known_key = known, (key, digest)

    @staticmethod
    def key(policy, is_connected) -> str:
        return hashlib.sha256("|".join((HouseLine._digest(policy), str(getattr(policy, "role", "guest")),
                                        str(bool(getattr(policy, "guest_house_allowed", False))),
                                        str(HouseLine.rows_key(policy)[2:] if hasattr(policy, "clock") else ""),
                                        str(policy.owner_name), str(is_connected))).encode("utf-8", "backslashreplace")).hexdigest()

    def line(self, policy, is_connected: bool | None = None) -> str:
        k = self.key(policy, is_connected)
        if k != self._key:
            self._line = build_house_line(policy, is_connected, self.known(policy))
            self._key = k
        return self._line


def house_devices_result(policy, args: dict | None, known: dict | None = None) -> tuple[str, bool]:
    """(text, is_error) of the house_devices tool: at most MAX_FOUND usable rows matching the words or the kind, id
    and name only. The same "nothing found" whether or not a security row matched; for a guest with the switch off,
    the spec's sentence."""
    args = args or {}
    if getattr(policy, "role", "guest") != "owner" and not getattr(policy, "guest_house_allowed", False):
        return policy.house_refusal("guests_off"), True
    rows = usable_rows(policy, known)
    kind = str(args.get("kind") or "").strip().lower()
    if kind in KINDS:
        rows = [(e, n) for e, n in rows if e.split(".", 1)[0] in KINDS[kind]]
    elif kind:
        rows = []                         # fix round (M12): a kind outside the list matches nothing, not every row
    want = set(_words(args.get("words") or "")) - {"the", "a", "an", "on", "off", "turn", "switch", "please"}
    if want:
        scored = []
        for e, n in rows:
            row = (policy.house_table or {}).get(e) or {}
            have = set(_words(e.replace(".", " "))) | set(_words(n)) | set(_words(row.get("area") or ""))
            hit = len(want & have)
            if hit:
                scored.append((-hit, e, n))
        rows = [(e, n) for _h, e, n in sorted(scored)]
    rows = rows[:MAX_FOUND]
    if not rows:
        return TOOL_NOTHING, False
    return "Devices you may switch: " + "; ".join(_row_text(e, n) for e, n in rows), False
