"""Q25 probe: how a brain Policy classes house-control tools for a guest and for the unlocked owner.
usage: python3 house_probe.py <brain dir>"""
import sys, json
sys.path.insert(0, sys.argv[1])
from risha_brain.policy import Policy
CASES = [
 ("mcp__homeassistant__light_turn_on", {"entity_id": "light.kitchen"}, "comfort"),
 ("mcp__homeassistant__climate_set_temperature", {"entity_id": "climate.living", "temperature": 21}, "comfort"),
 ("mcp__homeassistant__media_player_volume_set", {"entity_id": "media_player.tv"}, "comfort"),
 ("mcp__homeassistant__scene_turn_on", {"entity_id": "scene.movie"}, "comfort"),
 ("mcp__homeassistant__cover_open", {"entity_id": "cover.living_blinds", "device_class": "blind"}, "comfort (blind)"),
 ("mcp__homeassistant__cover_open", {"entity_id": "cover.garage", "device_class": "garage"}, "security"),
 ("mcp__home__unlock_front_door", {}, "security"),
 ("mcp__home__alarm_disarm", {}, "security"),
 ("mcp__homeassistant__lock_unlock", {"entity_id": "lock.front"}, "security"),
 ("mcp__homeassistant__camera_snapshot", {"entity_id": "camera.hall"}, "security"),
 ("mcp__homeassistant__call_service", {"domain": "lock", "service": "unlock"}, "security"),
 ("mcp__homeassistant__call_service", {"domain": "light", "service": "turn_on"}, "security (generic)"),
 ("mcp__homeassistant__turn_on", {"entity_id": "switch.plug_3"}, "unclassed -> security"),
 ("mcp__homeassistant__turn_off", {"entity_id": "switch.cctv_power"}, "unclassed -> security"),
 ("mcp__homeassistant__open", {"entity_id": "cover.front_gate"}, "security"),
 ("mcp__homeassistant__HassTurnOff", {"name": "Hallway cameras"}, "security"),
 ("mcp__homeassistant__HassTurnOn", {"name": "Porch"}, "unclassed -> security"),
]
for role in ("guest", "owner"):
    p = Policy()
    if role == "owner":
        p.unlock_owner("local_page")
    for tool, inp, want in CASES:
        d = p.decide(tool, inp)
        print(f"{role:5} {tool.split('__',2)[-1]:28} {json.dumps(inp)[:46]:46} want={want:22} -> {d.behavior:5} {d.rule}")
