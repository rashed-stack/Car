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

import hashlib
import json
import re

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


def usable_rows(policy) -> list[tuple[str, str]]:
    """[(entity id, owner's name or "")] of the rows the present speaker may switch, sorted by id: the row is comfort
    by the owner's table (security domains and classes stay security whatever the row says), a one-device call to it
    is classed comfort by the policy's own house_class, and its id, name and area hold no security word. For a guest
    with the guest switch off: none."""
    if getattr(policy, "role", "guest") != "owner" and not getattr(policy, "guest_house_allowed", False):
        return []
    out = []
    for e, row in sorted((getattr(policy, "house_table", None) or {}).items()):
        row = row if isinstance(row, dict) else {}
        if policy.entity_class(e) != "comfort":
            continue
        if policy.house_class(HOUSE_TOOL, {"entity": e})[0] != "comfort":
            continue
        if _security_hint(e, row):
            continue
        name = str(row.get("name") or "").strip()[:NAME_CHARS]
        out.append((e, name))
    return out


def _row_text(e: str, name: str) -> str:
    if name and " ".join(_words(name)) != " ".join(_words(e.split(".", 1)[-1])):
        return f"{e} {json.dumps(name, ensure_ascii=False)}"
    return e


def connected(policy, servers=()) -> bool:
    """The house is set up: the owner's table has rows, or a house connector is offered."""
    return bool(getattr(policy, "house_table", None)) or any(str(s).lower() in ("homeassistant", "home_assistant",
                                                                                 "home", "hass", "ha") for s in servers)


def build_house_line(policy, is_connected: bool | None = None) -> str:
    """The [house] line for this turn, or "" when the house is not set up."""
    if not (connected(policy) if is_connected is None else is_connected):
        return ""
    owner = getattr(policy, "role", "guest") == "owner"
    if not owner and not getattr(policy, "guest_house_allowed", False):
        return LINE_GUESTS_OFF.format(sentence=policy.house_refusal("guests_off"),
                                      security=security_sentence_guests_off(policy))
    more = LINE_OWNER_MORE if owner else ""
    rows = usable_rows(policy)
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

    def __init__(self):
        self._key = None
        self._line = ""

    @staticmethod
    def key(policy, is_connected) -> str:
        table = json.dumps(getattr(policy, "house_table", None) or {}, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256("|".join((table, str(getattr(policy, "role", "guest")),
                                        str(bool(getattr(policy, "guest_house_allowed", False))),
                                        str(policy.owner_name), str(is_connected))).encode()).hexdigest()

    def line(self, policy, is_connected: bool | None = None) -> str:
        k = self.key(policy, is_connected)
        if k != self._key:
            self._line = build_house_line(policy, is_connected)
            self._key = k
        return self._line


def house_devices_result(policy, args: dict | None) -> tuple[str, bool]:
    """(text, is_error) of the house_devices tool: at most MAX_FOUND usable rows matching the words or the kind, id
    and name only. The same "nothing found" whether or not a security row matched; for a guest with the switch off,
    the spec's sentence."""
    args = args or {}
    if getattr(policy, "role", "guest") != "owner" and not getattr(policy, "guest_house_allowed", False):
        return policy.house_refusal("guests_off"), True
    rows = usable_rows(policy)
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
