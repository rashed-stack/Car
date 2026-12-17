#!/usr/bin/env python3
"""close5-fix-body lane: B201 (cover 10 more parts, exact reasons for the rest) and B205 (no exclusion also covered) in a
PRIVATE copy of design/rev-c/budgets.py. usage: make_budgets_fix.py <in budgets.py> <spec.json> <out budgets.py>"""
import json, re, sys
src = open(sys.argv[1], encoding="utf-8").read(); S = json.load(open(sys.argv[2], encoding="utf-8")); out = sys.argv[3]
def sub1(old, new):
    global src
    assert src.count(old) == 1, (src.count(old), old[:80]); src = src.replace(old, new)
NEW = ["brain.driver_order", "sensors[name=touch_back]", "sensors[name=touch_grip_left]", "sensors[name=touch_grip_right]",
       "sensors[name=depth_8x8]", "body_tools[name=go_to]", "audio.speaker", "expression[state=Speaking]",
       "realtime_controller.link_to_brain", "risks[2]"]
# 1. PRIVACY_PARTS
sub1('''        "judges_findings_resolved[4]", "judges_findings_resolved[15]", "audit.corrections[15]",
    ]
''', '''        "judges_findings_resolved[4]", "judges_findings_resolved[15]", "audit.corrections[15]",
        # close5-fix-body lane (body re-check B201): who may move the robot, what a touch means, where go_to looks, the loudspeaker,
        # the speaking state, the depth sensor's reader, the brain link and risk 3's fallback (11 planted sentences passed here)
        "brain.driver_order", "sensors[name=touch_back]", "sensors[name=touch_grip_left]", "sensors[name=touch_grip_right]",
        "sensors[name=depth_8x8]", "body_tools[name=go_to]", "audio.speaker", "expression[state=Speaking]",
        "realtime_controller.link_to_brain", "risks[2]",
    ]
''')
# 2. PRIVACY_NOT_COVERED: the ten names leave it, decision 27 leaves it (B205), exact reasons for what stays
sub1('''            "undercarriages": "Glide and Wade mechanics, motion, masses and costs",''',
     '''            "undercarriages": "Glide and Wade mechanics, motion, masses and costs. A sentence here adds no sensor: an undercarriage reaches the core only "
                              "through the keel, whose lines are revision A's (keel_interface, a hard-limit check) and whose devices are listed in "
                              "electronics.buses (covered: the hub motors or the gait controller, identity memory, cliff sensors, GPIO expander)",''')
sub1('''            "driver_order": "the order in which drivers of motion win (spine reflexes first); it ranks motion and opens no sensor, data flow or permission",
''', "")
sub1('''            "brain_heartbeat|battery|unknown_body|stop_button|hatch_switch|idle_rule|knock|posture|slope|neck_head_keepout":
                "motion and safety limits enforced by the spine, which has no camera, microphone, storage or network; never loosened here (the knock's approval is in brain.policy_defaults, covered)",
''', '''            "battery|unknown_body|stop_button|hatch_switch|idle_rule|knock|posture|slope|neck_head_keepout":
                "motion and safety limits enforced by the spine, which has no camera, microphone, storage or network; never loosened here (the knock's approval is in brain.policy_defaults, covered)",
            "brain_heartbeat": "the spine's brain-lost timer and safe sit (its figures are checked by the brain-loss lines above). It is not a rule on who may "
                               "drive: that order is brain.driver_order, and what a remote session may do is brain.mode_notes, body_tools[see] and "
                               "expression[Remote session], all covered",
''')
sub1('''            "speaker": "the loudspeaker: driver, chamber, grille, amplifier (sound out, not in)",
''', "")
sub1('''            "name|prototype|product|owns|loop_hz|servo_bus_hz|link_to_brain|rule|protocol_decisions|pin_map_rp2350_proposed|"
            "identity_chip_layout_proposed|loop_timing|power_up_grace|limits_checksum|host_build_telemetry":
                "the spine's motion link to the brain, loop, pins, identity layout, checksums and simulated telemetry; the spine has no camera, microphone, storage or network (the eye-board radio rule, other_controllers, is covered)",''',
'''            "name|prototype|product|owns|loop_hz|servo_bus_hz|rule|protocol_decisions|pin_map_rp2350_proposed|"
            "identity_chip_layout_proposed|loop_timing|power_up_grace|limits_checksum|host_build_telemetry":
                "the spine's loop, pins, identity layout, checksums and simulated telemetry; the spine has no camera, microphone, storage or network (its link to the brain, link_to_brain, and the eye-board radio rule, other_controllers, are covered)",''')
sub1('''            "depth_8x8": "64 distance zones read by the spine to confirm the floor ahead; no picture of a person and no sound",
''', "")
sub1('''            "touch_back|touch_grip_left|touch_grip_right": "touch that makes the robot sit or go soft when held, read by the spine; never an answer to a question (the crown is, covered)",
''', "")
sub1('''        "body_tools": {"look|posture|go|go_to|knock|play|stop|task": "move the head, posture, wheels or bill, play a skill's motion clip, stop, or tick the tail; none sees, hears, keeps, sends or shows content (limits by bodyd and the spine)"},''',
     '''        "body_tools": {"look|posture|go|knock|play|stop|task": "move the head, posture, wheels or bill, play a skill's motion clip, stop, or tick the tail; none sees, hears, keeps, sends or shows content (limits by bodyd and the spine; go_to, which finds the pad by camera and the last voice, is covered)"},''')
sub1('''            "Idle, awake|Thinking (under 3 s)|Working (background task)|Speaking|Joy|Doubt|Refusal or limit reached|Knock (needs you)|"
            "Task finished|Low battery|Offline|Held or fault": "eyes, posture, sound and light of states that show no listening, looking, asking or privacy (those six states are covered)",''',
'''            "Idle, awake|Thinking (under 3 s)|Working (background task)|Joy|Doubt|Refusal or limit reached|Knock (needs you)|"
            "Task finished|Low battery|Offline|Held or fault": "eyes, posture, sound and light of states that show no listening, looking, speaking, asking or privacy (those seven states are covered)",''')
sub1('''            "0|1|2|3|4|7|8|9|10|11|12|13|15|16|17|18|19|20|21|22|24|25|26|33|34|35|36|37":''',
     '''            "0|1|2|3|4|7|8|9|10|11|12|13|15|16|17|18|19|20|21|22|24|25|33|34|35|36|37":''')
sub1('''        "risks": {"0|1|2|3|4|5|6|7|9|11|12|13|14|15|18": "risk records on legs, motors, noise, head mass, cable flex, falls, docking, the Pi, latency, price, mass, batteries, wheels and design rights (2 to 4 and 6 move the microphones or the camera to the chest as a fallback: a place, not a permission)"},''',
     '''        "risks": {"0|1|3|4|5|6|7|9|11|12|13|14|15|18": "risk records on legs, motors, head mass, cable flex, falls, docking, the Pi, latency, price, mass, batteries, wheels and design rights (3, 4 and 6 move the microphones or the camera to the chest as a fallback: a place, not a permission; risk 3, whose fallback says when it listens, is covered)"},''')
# 3. approved values of the ten new parts, read from the candidate spec (as the close5-body lane did for its 65)
def sel(s):
    node = S
    for seg in re.findall(r"[^.\[]+(?:\[[^\]]*\])?", s):
        m = re.match(r"([^\[]+)(?:\[(?:([^=\]]+)=([^\]]*)|(\d+))\])?$", seg); k, f, v, i = m.groups(); node = node[k]
        if i is not None: node = node[int(i)]
        elif f is not None: node = next(e for e in node if e.get(f) == v)
    return node
def leaves(p, n):
    if isinstance(n, dict):
        for k, v in n.items(): yield from leaves(p + "." + k, v)
    elif isinstance(n, list):
        for i, v in enumerate(n): yield from leaves("%s[%d]" % (p, i), v)
    else: yield p, n
rows = ["        # close5-fix-body lane (B201): the ten parts added to PRIVACY_PARTS, values as in the candidate spec 9c21c9eb"]
n = 0
for s in NEW:
    for p, v in leaves(s, sel(s)):
        rows.append("        %s: %r," % (json.dumps(p), v)); n += 1
anchor = '''        "audit.corrections[15].why": '''
i = src.index(anchor); j = src.index("\n    }\n", i)
src = src[:j + 1] + "\n".join(rows) + "\n" + src[j + 1:]
# 4. B205: no exclusion may also be a covered part (or lie under one, or hold one)
sub1('''    R.ok("privacy guard: every exclusion in PRIVACY_NOT_COVERED names a part that is in the spec (%d exclusions, each with its reason)"
         % sum(len(v) for v in _nc.values()), not _stale, ("not in the spec: " + ", ".join(_stale)) if _stale else "all present")
''', '''    R.ok("privacy guard: every exclusion in PRIVACY_NOT_COVERED names a part that is in the spec (%d exclusions, each with its reason)"
         % sum(len(v) for v in _nc.values()), not _stale, ("not in the spec: " + ", ".join(_stale)) if _stale else "all present")
    # close5-fix-body lane (body re-check B205): open_decisions[26] was both covered and excluded, so the exclusion count was one
    # too high and an exclusion could hide that a covered part was meant to leave the guard. A name may now be in one list only.
    _both = []
    for _scope, _names in _nc.items():
        for _nm in sorted(_names):
            _x = _nm if _scope == "top" else ("%s[%s]" % (_scope, _nm) if _LISTKEY.get(_scope, "") is None else
                                              "%s[%s=%s]" % (_scope, _LISTKEY[_scope], _nm) if _scope in _LISTKEY else _scope + "." + _nm)
            if _x in _cov_roots or any(_x.startswith(p + ".") or _x.startswith(p + "[") for p in PRIVACY_PARTS):
                _both.append(_x)
    R.ok("privacy guard: no exclusion in PRIVACY_NOT_COVERED is also a covered part (each part is in one list only)",
         not _both, ("excluded and covered: " + ", ".join(_both)) if _both else "%d exclusions, %d covered parts, none in both" % (
             sum(len(v) for v in _nc.values()), len(PRIVACY_PARTS)))
''')
open(out, "w", encoding="utf-8").write(src)
print("new parts %d, approved values added %d" % (len(NEW), n))
