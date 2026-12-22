"""Round 7, the house step, fix round 3 (HOUSE-R201): which devices a house call reaches, and what it does to the ones that
matter. One reading for both: the decision (Policy.house_confirm_by) and the text of the question (ConfirmRequest.strict,
app/confirm_text.py) ask Policy.reached and Policy.strict_reach, so that they cannot disagree on the devices.

A device is STRICT for a call when the call unlocks, disarms or opens it, or toggles it, when it is a camera or a plug that
feeds one, or when the owner's table treats it as a security device. A device to which the call does the safe thing (a lock it
locks, a door it closes, an alarm it arms, a plain read) is not. Pure: the policy hands over what it knows.
"""
from __future__ import annotations

from dataclasses import replace
from typing import NamedTuple

from . import house_rule
from .house_rule import domain_of

# what a call may do to a strict device, the gravest first (the order in which the owner is told)
EFFECTS = ("unlock", "disarm", "open", "show", "save", "camera", "off", "on", "change", "read")
# the nouns the text counts by: a camera is also a plug that feeds one; "device": the owner's own security devices, a siren
NOUNS = ("lock", "alarm", "door", "valve", "blind", "camera", "device")
# nothing of these is itself switched: they only tell, or run something else (their members are looked at apart)
NOT_SWITCHED = frozenset(house_rule.COLLECTIONS + house_rule.GENERIC_DOMAINS + (
    "sensor", "binary_sensor", "event", "device_tracker", "person", "zone", "weather", "calendar", "update", "notify"))
NAMED = 12                       # at most this many devices are named on the phone (confirm_text.PHONE_DEVICES)
WINDOW_CLASSES = house_rule.COMFORT_COVER_CLASSES + ("shutter", "window")


class StrictDevice(NamedTuple):
    entity: str
    effect: str                  # of EFFECTS
    sure: bool                   # False: the call may do it (a scene, a toggle, a place the brain cannot look into)
    noun: str                    # of NOUNS
    name: str = ""               # the owner's name, else the house's own; only of the devices the phone names
    twin: bool = False           # the house's list has another device of that name


def is_wide(r) -> bool:
    """The call reaches more than one device the person named: a room, an area id, a floor, a label, everything, several
    devices, a scene or a group, or nothing at all (then it is every device)."""
    return (bool(r.areas or r.unseen or r.wide) or len(r.devices) > 1
            or any(domain_of(e) in house_rule.COLLECTIONS for e in r.devices)
            or not (r.devices or r.unresolved))


def _values(v, keys, depth: int = 0, key=None) -> list:
    """Every value a call gives under one of these keys, at any depth."""
    if depth > house_rule.MAX_DEPTH:
        return []
    if isinstance(v, dict):
        return [y for k, x in v.items() for y in _values(x, keys, depth + 1, str(k).strip().lower())]
    if isinstance(v, (list, tuple)):
        return [y for x in v for y in _values(x, keys, depth + 1, key)]
    return [v] if key in keys else []


def _filter(r) -> list:
    """The domains a readable call is limited to; [] when it is not, or when a field names no domain the house has."""
    doms = [] if r.unreadable else r.domain_filter
    return list(doms) if all(d in house_rule.HOUSE_DOMAINS for d in doms) else []


def _only_all(args) -> bool:
    """The entity fields hold ids and the word "all", no pattern and no template."""
    texts = _values(args, house_rule.ENTITY_KEYS)
    return all(isinstance(x, str) and (x.strip().lower() == "all" or house_rule._WHOLE_ENTITY_RE.match(x.strip().lower()))
               for x in texts)


def with_verb(r, short: str, args, table: dict):
    """The reading with the verb of a call that says "all": such a call counts as unreadable for the decision (the phone),
    but what it does to each device is as plain as with the word left out ("lock all" unlocks nothing)."""
    if not r.wide or not _only_all(args):
        return r

    def without(v, key=None):
        if isinstance(v, dict):
            return {k: without(x, str(k).strip().lower()) for k, x in v.items()}
        if key in house_rule.ENTITY_KEYS and isinstance(v, (str, list, tuple)):
            return [x for x in ([v] if isinstance(v, str) else v) if x.strip().lower() != "all"]
        return v
    plain = house_rule.read_call(short, without(args), table, require_rows=True)
    if plain.unreadable:
        return r
    return replace(r, op=plain.op, values=plain.values, tool_domains=plain.tool_domains, unreadable="")


def reached(r, args, table: dict, snapshot, members, assistant: bool = False) -> dict:
    """{device: (surely, only through a scene)} of every known device the call may reach, by the owner's rows and by the
    house's fresh list (`snapshot`, or None) together. `members(entity)`: the devices of a scene or a group."""
    if r.op in ("list", "clock"):
        return {}
    out: dict = {}
    doms = _filter(r)

    def add(e: str, sure: bool, scene: bool = False):
        old = out.get(e)
        if old is None or (not scene, sure) > (not old[1], old[0]):
            out[e] = (sure, scene)

    def everything(sure: bool):
        for e in (*table, *(snapshot.ids() if snapshot else ())):
            if not doms or domain_of(e) in doms:
                add(e, sure)

    named = r.entities if r.areas else r.devices         # (the rows of a room are found again below, with the call's domains)
    for e in named:
        add(e, e in r.entities)
    # a room beside a named device: the house's own tools take the devices that are both, a service takes all of them
    both = r.unmatched or bool(r.entities) and assistant
    for a in dict.fromkeys(r.areas):
        _room(a, False, doms, table, snapshot, lambda e, sure: add(e, sure and not both))
    if r.unseen:
        ids = _values(args, ("area_id", "area_ids"))
        ids = list(dict.fromkeys(a if isinstance(a, str) else None for a in ids))
        rooms = [isinstance(a, str) and _room(a, True, doms, table, snapshot, add) for a in ids]
        if not ids or not all(rooms) or set(r.unseen) - {"area_id", "area_ids"}:
            everything(False)             # a floor, a label, a device id: the brain has no list of what is there
    if r.wide:
        everything(_only_all(args))
    if not (r.devices or r.unresolved or r.areas or r.unseen or r.wide):
        everything(False)
    todo = [(e, *out[e]) for e in out]
    begun = set()
    named = set(named)
    while todo:
        e, sure, scene = todo.pop()
        if (e, scene) in begun:
            continue
        begun.add((e, scene))
        if domain_of(e) == "scene":
            if e not in named and not scene and r.op not in ("on", "toggle", "other"):
                continue                  # a scene that is only in the room: a switch-off does not set it
            sure, scene = False, r.op != "read"         # (which way it sets them, the brain cannot tell)
        for d in members(e):
            add(d, sure, scene)
            todo.append((d, sure, scene))
    return out


def _room(a: str, by_id: bool, doms, table: dict, snapshot, add) -> bool:
    """The devices of one room, given by its name or by its id; True when a device is known there. The owner's row and the
    house's list each count; where only one of them says so, or neither knows the device's room, it is "may"."""
    listed = snapshot.in_area(a, house_rule.HOUSE_DOMAINS) if snapshot else set()
    known = bool(listed)
    for e in sorted(listed):
        if not doms or domain_of(e) in doms:
            add(e, snapshot.shown(e))
    if by_id:
        rows = house_rule.area_by_id(a, table)
        known = known or bool(rows)
        rows = [e for e in rows if not doms or domain_of(e) in doms]
        placeless = () if not known else house_rule.area_reach([], doms, table)[1]
    else:
        rows, placeless = house_rule.area_reach([a], doms, table)
    here = set(rows)
    for e in rows:
        add(e, not by_id and not (snapshot and snapshot.device(e)))
    for e in placeless:
        if e not in here and not (snapshot and snapshot.device(e)):
            add(e, False)
    return known


def effect_on(r, bare, short: str, service: str, domain: str, noun: str, sure: bool, scene: bool, kind_for) -> tuple | None:
    """(effect, surely) of the call on one device, or None when what it does there is safe or nothing. `bare`: the reading
    without its domain and class fields, which the reach has already used; `kind_for`: confirm_text's own reading of the verb."""
    doms = _filter(r)
    sure = sure and not (scene or r.unreadable or r.device_classes or r.doubt or (doms and domain not in doms))
    if domain in house_rule.STRICT_DOMAINS and domain != "siren":
        kind = "unsure" if scene else kind_for(bare, domain, short, service)
        if noun == "camera":
            effect = {"camera": "show", "camera_save": "save", "camera_on": "on", "camera_off": "off"}.get(kind, "camera")
            return effect, sure and effect != "camera"
        if kind in ("lock", "lock_on", "arm", "close", "read_state"):
            return None
        effect = {"lock": "unlock", "alarm": "disarm"}.get(noun, "open")
        return effect, sure and kind == effect
    op = "other" if scene else r.op
    if op in ("on", "off"):
        return op, sure
    if op == "toggle":
        return "off", False
    if op == "read":
        return ("read", True) if noun == "camera" else None
    if op in ("state", "setting", "other"):
        return ("off" if scene and noun == "camera" else "change"), False
    return None                           # a lock, open or arm service does nothing to a device of another kind


def strict_devices(r, short: str, args, reach: dict, noun_of) -> list:
    """The strict devices among `reach`, the gravest first; `noun_of(entity)`: "" for a device nobody treats as one."""
    from .app.confirm_text import _kind_for            # (the app package imports the policy)
    service = args.get("service") or args.get("action") or ""
    service = service.split(".", 1)[-1] if isinstance(service, str) else ""
    bare, done, out = replace(r, domains=[], device_classes=[]), {}, []
    for e, (sure, scene) in reach.items():
        noun = noun_of(e)
        if not noun:
            continue
        key = (domain_of(e), noun, sure, scene)
        if key not in done:
            done[key] = effect_on(r, bare, short, service, key[0], noun, sure, scene, _kind_for)
        if done[key]:
            out.append(StrictDevice(e, *done[key], noun))
    rank = {x: n for n, x in enumerate(EFFECTS)}
    return sorted(out, key=lambda d: (rank[d.effect], not d.sure, NOUNS.index(d.noun)))


def needs_phone(d: StrictDevice) -> bool:
    """What the text calls so is never done on a crown hold."""
    return d.noun == "camera" or d.effect in ("unlock", "disarm", "open")
