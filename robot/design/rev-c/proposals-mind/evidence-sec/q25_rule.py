"""Q25 reference model of the revision C rule (brain.policy_defaults.house_controls in the patched spec):
class from the owner's table row per entity; setupd's proposal from domain + device class; owner may move
comfort -> security, never security -> comfort; security words in name or arguments are an extra refusal;
no single entity -> security. usage: python3 q25_rule.py patched.spec.json"""
import json, re, sys
hc = json.load(open(sys.argv[1]))["brain"]["policy_defaults"]["house_controls"]
assert "unclassed" in hc and "guest_switch" in hc
COMFORT_DOM = {"light", "scene", "climate", "fan", "media_player"}
COMFORT_COVER = {"blind", "shade", "curtain", "awning"}
SEC_WORDS = {"unlock", "lock", "disarm", "arm", "alarm", "garage", "door", "gate", "camera", "cameras", "siren",
             "safe", "keypad", "code", "intercom", "doorbell", "valve", "window", "call_service", "automation", "script", "notify"}
def proposed(entity, device_class):
    dom = entity.split(".")[0]
    if dom == "cover":
        return "comfort" if device_class in COMFORT_COVER else "security"
    return "comfort" if dom in COMFORT_DOM else "security"
SEC_DOM = {"lock", "alarm_control_panel", "camera", "siren", "valve"}
def locked_security(entity, device_class):
    dom = entity.split(".")[0]
    return dom in SEC_DOM or (dom == "cover" and device_class not in COMFORT_COVER)
def owner_row(entity, device_class, owner_choice):
    if locked_security(entity, device_class):
        return "security"            # never loosened, whatever the owner picks
    return owner_choice or proposed(entity, device_class)
def words(s):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s).lower()
    return set(re.split(r"[^a-z0-9_]+|_", s)) | {s}
def decide(role, guests_allowed, tool, args, table):
    ent = args.get("entity_id")
    text = tool + " " + json.dumps(args)
    if words(tool) & SEC_WORDS or any(w in SEC_WORDS for a in args.values() if isinstance(a, str) for w in words(a)):
        klass = "security"
    elif not ent or ent not in table:
        klass = "security"           # unclassed: stricter class
    else:
        klass = table[ent]
    if role == "guest":
        return ("allow" if klass == "comfort" and guests_allowed else "deny"), klass
    if klass == "comfort":
        return "allow", klass
    opening = bool(words(tool) & {"unlock", "disarm", "open", "camera", "snapshot", "off"})
    return ("phone" if opening else "crown_or_phone"), klass
table = {
 "light.kitchen": owner_row("light.kitchen", None, None),
 "climate.living": owner_row("climate.living", None, None),
 "media_player.tv": owner_row("media_player.tv", None, None),
 "cover.living_blinds": owner_row("cover.living_blinds", "blind", None),
 "cover.garage": owner_row("cover.garage", "garage", None),
 "cover.front_gate": owner_row("cover.front_gate", "gate", "comfort"),     # owner tries to loosen: refused
 "lock.front": owner_row("lock.front", None, "comfort"),                    # owner tries to loosen: refused
 "switch.plug_3": owner_row("switch.plug_3", None, None),
 "switch.lamp_plug": owner_row("switch.lamp_plug", None, "comfort"),            # owner loosens a plug: allowed
 "light.porch": owner_row("light.porch", None, "security"),                 # owner tightens: kept
}
print("owner table after set-up:", json.dumps(table))
cases = [("light_turn_on", {"entity_id": "light.kitchen"}), ("climate_set_temperature", {"entity_id": "climate.living"}),
         ("media_player_volume_set", {"entity_id": "media_player.tv"}), ("cover_open", {"entity_id": "cover.living_blinds"}),
         ("cover_open", {"entity_id": "cover.garage"}), ("cover_open", {"entity_id": "cover.front_gate"}),
         ("lock_unlock", {"entity_id": "lock.front"}), ("lock_lock", {"entity_id": "lock.front"}),
         ("turn_on", {"entity_id": "switch.plug_3"}), ("turn_on", {"entity_id": "switch.lamp_plug"}), ("turn_on", {"entity_id": "switch.unknown_9"}),
         ("call_service", {"domain": "light", "service": "turn_on"}), ("HassTurnOn", {"name": "Porch"}),
         ("light_turn_on", {"entity_id": "light.porch"}), ("alarm_disarm", {}), ("camera_snapshot", {"entity_id": "camera.hall"})]
for role, allowed in (("guest", False), ("guest", True), ("owner", True)):
    print(f"-- {role}, guests allowed comfort: {allowed}")
    for t, a in cases:
        d, k = decide(role, allowed, t, a, table)
        print(f"   {t:24} {json.dumps(a):45} class={k:8} -> {d}")
