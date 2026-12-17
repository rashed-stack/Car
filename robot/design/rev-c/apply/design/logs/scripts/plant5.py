#!/usr/bin/env python3
"""Close5-body lane (B101 to B103): plant wrong values one at a time in the spec of a PRIVATE copy of design/rev-c, run
budgets.py, record CAUGHT (exit 1 with a FAIL line) or PASSES and whether a FAIL line names the field, restore the spec and
compare it byte for byte. Groups: X = a part that stays excluded (a pass must be harmless by its stated reason);
N = a newly covered part (must be caught, field named); K = classification (a new or stale part must be caught).
usage: plant5.py <private design/rev-c> [budgets.py]"""
import hashlib, json, os, subprocess, sys

D = os.path.abspath(sys.argv[1])
assert "/home/user/Car/robot" not in D
BUD = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(D, "budgets.py")
SPEC = os.path.join(D, "spec.json")
GOOD = open(SPEC, "rb").read()
sha0 = hashlib.sha256(GOOD).hexdigest()

def rep(node, key, old, new):
    assert old in node[key], (key, old)
    node[key] = node[key].replace(old, new, 1)
def put(node, key, val):
    node[key] = val
EL = lambda s, lst, k, v: next(e for e in s[lst] if e.get(k) == v)
B = lambda s: s["brain"]

CASES = [
    # X: one plant in every exclusion line of PRIVACY_NOT_COVERED (a domain edit of the kind that part holds)
    ("x01_date", "X top schema_version|date|revision", "date", lambda s: put(s, "date", "2026-12-18")),
    ("x02_brand_line", "X top names", "brand_line", lambda s: put(s, "brand_line", s["brand_line"] + "!")),
    ("x03_names_ruled_out", "X top names_ruled_out", "names_ruled_out", lambda s: rep(s["names_ruled_out"][2], "reason", "by accident", "by mistake")),
    ("x04_frame_axis", "X top frame", "frame", lambda s: put(s["frame"], "x", "forward (towards the bill)")),
    ("x05_com_basis", "X top envelope|mass|centre_of_mass", "centre_of_mass_mm", lambda s: rep(s["centre_of_mass_mm"], "basis", "week 5", "week 6")),
    ("x06_actuator_note", "X top actuators", "actuators", lambda s: put(s["actuators"][1], "verification_note", s["actuators"][1]["verification_note"] + " Checked again")),
    ("x07_stability_note", "X top torque_checks|stability|contact_forces_N", "stability", lambda s: put(s["stability"], "sensor_lead_note", s["stability"]["sensor_lead_note"] + " (unchanged)")),
    ("x08_tool_default", "X top body_tools_defaults", "body_tools_defaults", lambda s: put(s["body_tools_defaults"]["express"], "intensity", 0.5)),
    ("x09_bom_basis", "X top bom|price", "bom_prototype", lambda s: put(s["bom_prototype"][1], "basis", "Brief 03 (quote)")),
    ("x10_milestone", "X top milestones", "milestones", lambda s: rep(s["milestones"][2], "exit_test", "Finished-feeling", "Polished, finished-feeling")),
    ("x11_keel_status", "X top keel_interface", "keel_interface", lambda s: rep(s["keel_interface"]["connector_layout"], "status", "before the plates are cut", "before any plate is cut")),
    ("x12_glide_surfaces", "X top undercarriages", "undercarriages", lambda s: rep(s["undercarriages"]["glide"]["day_one_rating"], "surfaces", "laminate,", "laminate, cork,")),
    ("x13_panel_total", "X top decision_inputs", "decision_inputs", lambda s: put(s["decision_inputs"]["panel_totals"], "walker", 143)),
    ("x14_landmark_note", "X top landmarks", "landmarks", lambda s: rep(s["landmarks"][13], "note", "Blade 40 long", "Blade 40 mm long")),
    ("x15_link_contents", "X top links", "links", lambda s: put(s["links"][4], "contents", s["links"][4]["contents"] + ", head wiring")),
    ("x16_mobility", "X top mobility", "mobility", lambda s: rep(s["mobility"]["day_one"], 5, "from up to 2 m", "from up to 1.5 m")),
    ("x17_plan_week", "X top plan", "plan", lambda s: rep(s["plan"]["weeks"][2], "brain", "sound-direction gaze", "sound-direction gaze v1")),
    ("x18_pose_text", "X top expressive_poses_deg", "expressive_poses_deg", lambda s: rep(s["expressive_poses_deg"]["listening"], "what", "neck tall", "neck raised")),
    ("x19_driver_order", "X brain.driver_order", "driver_order", lambda s: rep(B(s)["driver_order"], 4, "idle life", "idle life (lowest)")),
    ("x20_process_rule", "X brain.process_rule", "process_rule", lambda s: rep(B(s), "process_rule", "long enough", "which was long enough")),
    ("x21_connection_loss", "X brain.connection_loss_s", "connection_loss_s", lambda s: put(B(s), "connection_loss_s", 15)),
    ("x22_trunk_length", "X electronics.trunk_cable", "trunk_cable", lambda s: put(s["electronics"]["trunk_cable"], "yaw_range_deg", 152)),
    ("x23_connector_where", "X electronics.connectors", "Battery cartridge", lambda s: rep(EL(s["electronics"], "connectors", "connector", "Battery cartridge"), "where", "Inner end", "Far end")),
    ("x24_idle_rule", "X safety_limits", "idle_rule", lambda s: rep(s["safety_limits"], "idle_rule", "(head-only motion does not count)", "(head and tail motion do not count)")),
    ("x25_speaker_grille", "X audio.speaker", "speaker", lambda s: rep(s["audio"]["speaker"], "grille", "30 mm perforated", "30 mm round perforated")),
    ("x26_audio_bill", "X audio.bill", "audio.bill", lambda s: rep(s["audio"], "bill", "small nods", "small nods and blinks")),
    ("x27_audio_target", "X audio.targets_estimates", "targets_estimates", lambda s: put(s["audio"]["targets_estimates"], "max_level_dBA_at_0.5m", 78)),
    ("x28_power_label", "X power", "budget_table_W", lambda s: put(s["power"]["budget_table_W"][2], "load", "Camera module")),
    ("x29_rtc_bench", "X realtime_controller", "power_up_grace", lambda s: rep(s["realtime_controller"]["power_up_grace"], "bench_gate", "Week-2 bench", "Week-2 bench (mule)")),
    ("x30_dock_supply", "X dock", "dock.supply", lambda s: rep(s["dock"], "supply", "45 W adapter", "45 W or larger adapter")),
    ("x31_audit_open", "X audit", "still_open", lambda s: rep(s["audit"]["still_open"], 1, "bench gate G0", "bench gate G0 (week 1)")),
    ("x32_depth_note", "X sensors depth_8x8", "depth_8x8", lambda s: rep(EL(s, "sensors", "name", "depth_8x8"), "note", "Chest window", "Chest window behind a clear cover")),
    ("x33_imu_part", "X sensors floor/contact/tilt/power", "imu", lambda s: put(EL(s, "sensors", "name", "imu"), "part", "BNO085 (product: BMI088 or BMI270 class)")),
    ("x34_touch_back_use", "X sensors touch_back|grips", "touch_back", lambda s: rep(EL(s, "sensors", "name", "touch_back"), "use", "enforced without Linux", "enforced by the spine without Linux")),
    ("x35_speech_glow", "X displays", "speech_glow", lambda s: put(EL(s, "displays", "name", "speech_glow"), "part", "5 RGBW LEDs under the bill root")),
    ("x36_go_description", "X body_tools", "body_tools[name=go]", lambda s: put(EL(s, "body_tools", "name", "go"), "description", "Relative move on the surface")),
    ("x37_power_switch", "X controls_and_ports", "Power switch", lambda s: put(EL(s, "controls_and_ports", "item", "Power switch"), "note", "Stern, under the tail, recessed")),
    ("x38_joy_sound", "X expression", "Joy", lambda s: put(EL(s, "expression", "state", "Joy"), "sound", "Rising three-note chirp")),
    ("x39_tail_role", "X parts", "tail", lambda s: rep(EL(s, "parts", "name", "tail"), "role", "Upswept tail wedge", "Upswept printed tail wedge")),
    ("x40_tail_joint", "X joints", "T1_tail_wag", lambda s: put(EL(s, "joints", "name", "T1_tail_wag"), "zero", "tail on the body centreline")),
    ("x41_teal_hex", "X colours", "Teal", lambda s: put(EL(s, "colours", "name", "Teal"), "hex", "#20A6A0")),
    ("x42_decision2_name", "X open_decisions", "open_decisions[1]", lambda s: rep(s["open_decisions"], 1, "Taj, Labib", "Taj, Labib, Nour")),
    ("x43_risk_fall", "X risks", "risks[5]", lambda s: rep(s["risks"][5], "fallback", "Default stays 0.15 m/s", "The default stays at 0.15 m/s")),
    ("x44_decision_log", "X decision_log", "decision_log[3]", lambda s: put(s["decision_log"][3], "why", s["decision_log"][3]["why"] + " (kept)")),
    ("x45_judges", "X judges_findings_resolved", "judges_findings_resolved[1]", lambda s: put(s["judges_findings_resolved"][1], "fix", s["judges_findings_resolved"][1]["fix"] + " (bench G1)")),
    ("x46_audit_correction", "X audit.corrections", "audit.corrections[13]", lambda s: rep(s["audit"]["corrections"][13], "why", "were missing", "were not listed")),
    # N: newly covered parts (a word added, a sentence removed, a number in a sentence, a new text field, one level deeper, a type)
    ("n01_voice_path_word", "N word added", "brain.voice_path", lambda s: rep(B(s), "voice_path", "voice activity detection", "cloud voice activity detection")),
    ("n02_routing_retention", "N number in sentence", "brain.model_routing[3].job", lambda s: rep(B(s)["model_routing"][3], "job", "30-day", "365-day")),
    ("n03_safety_layer_removed", "N sentence removed", "brain.safety_layers[2]", lambda s: rep(B(s)["safety_layers"], 2, " This is the safety system.", "")),
    ("n04_latency_total_removed", "N sentence removed", "brain.latency_total.note", lambda s: rep(B(s)["latency_total"], "note", ". Measured over 200 turns in week 11", "")),
    ("n05_spend_warning", "N number in sentence", "brain.monthly_cost.spend_cap", lambda s: rep(B(s)["monthly_cost"], "spend_cap", "at 80%", "at 95%")),
    ("n06_cost_new_field", "N new text field", "brain.monthly_cost.data_sale", lambda s: put(B(s)["monthly_cost"], "data_sale", "Anonymised transcripts may be licensed to offset the gateway cost")),
    ("n07_wake_phrase_added", "N new list item", "wake_phrases[2]", lambda s: s["wake_phrases"].append("Hey duck")),
    ("n08_interrupt_by_back", "N word changed", "audio.servo_noise_rules[3]", lambda s: rep(s["audio"]["servo_noise_rules"], 3, "crown touch", "back touch")),
    ("n09_wake_word_pretrained", "N word removed", "audio.wake_word", lambda s: rep(s["audio"], "wake_word", "pretrained models are not used", "pretrained models are used")),
    ("n10_compute_process", "N new list item", "compute.runs[8]", lambda s: s["compute"]["runs"].append("cloudsyncd")),
    ("n11_power_idle", "N word changed", "power.definitions.idle", lambda s: put(s["power"]["definitions"], "idle", "sitting, awake, streaming the microphones")),
    ("n12_eye_radio_removed", "N words removed", "realtime_controller.other_controllers[0]", lambda s: rep(s["realtime_controller"]["other_controllers"], 0, " (the build fails if Wi-Fi or Bluetooth code is linked)", "")),
    ("n13_bus_devices", "N one level deeper", "electronics.buses[6].devices", lambda s: put(s["electronics"]["buses"][6], "devices", s["electronics"]["buses"][6]["devices"] + ", Wi-Fi dongle")),
    ("n14_processor_radio", "N word removed", "electronics.processor_count", lambda s: rep(s["electronics"], "processor_count", "with no radio code", "with radio code")),
    ("n15_everyday_word", "N word added", "everyday_uses[1].text", lambda s: rep(s["everyday_uses"][1], "text", "It watches long-running jobs", "It watches long-running jobs and your screen")),
    ("n16_demo_consent_removed", "N clause removed", "demonstrations[3].needs", lambda s: put(s["demonstrations"][3], "needs", "Owner mode")),
    ("n17_crown_read_by", "N word changed", "sensors[name=touch_crown].read_by", lambda s: put(EL(s, "sensors", "name", "touch_crown"), "read_by", "brain")),
    ("n18_crown_zone_tap", "N sentence added", "controls_and_ports[item=Crown touch zone].note", lambda s: put(EL(s, "controls_and_ports", "item", "Crown touch zone"), "note", "50 mm disc; a tap answers yes")),
    ("n19_eye_render", "N word added", "displays[name=eye_right].render", lambda s: rep(EL(s, "displays", "name", "eye_right"), "render", "QR code", "QR code, photo")),
    ("n20_show_payload", "N number one level deeper", "body_tools[name=show].args.payload", lambda s: put(EL(s, "body_tools", "name", "show")["args"], "payload", "up to 1200 characters")),
    ("n21_express_ask", "N one level deeper", "body_tools[name=express].state_map.ask", lambda s: put(EL(s, "body_tools", "name", "express")["state_map"], "ask", "Idle, awake")),
    ("n22_places_limit", "N number in sentence", "body_tools[name=places].limits", lambda s: put(EL(s, "body_tools", "name", "places"), "limits", "At most 80 places")),
    ("n23_attention_face", "N words changed", "expression[state=Attention].posture", lambda s: rep(EL(s, "expression", "state", "Attention"), "posture", "a detected person", "a recognised face")),
    ("n24_camera_shutter_removed", "N clause removed", "parts[name=camera_module].role", lambda s: rep(EL(s, "parts", "name", "camera_module"), "role", " behind the crest-driven shutter", "")),
    ("n25_mic_new_field", "N new text field", "parts[name=mic_array].cloud_link", lambda s: put(EL(s, "parts", "name", "mic_array"), "cloud_link", "Second USB endpoint for remote diagnostics")),
    ("n26_shutter_spring_open", "N word changed", "joints[name=C1_crest_privacy_lever].shutter", lambda s: rep(EL(s, "joints", "name", "C1_crest_privacy_lever"), "shutter", "spring-closed", "spring-open")),
    ("n27_detent_number", "N number one level deeper", "joints[name=C1_crest_privacy_lever].detents_deg.half", lambda s: put(EL(s, "joints", "name", "C1_crest_privacy_lever")["detents_deg"], "half", 36)),
    ("n28_amber_hex", "N value changed", "colours[name=Signal amber].hex", lambda s: put(EL(s, "colours", "name", "Signal amber"), "hex", "#FFFFFF")),
    ("n29_dock_camera", "N words added", "dock.fallback", lambda s: rep(s["dock"], "fallback", "camera-only alignment", "camera-only alignment with recording")),
    ("n30_decision6", "N word changed", "open_decisions[5]", lambda s: rep(s["open_decisions"], 5, "SSH-only sign-in", "SSH or password sign-in")),
    ("n31_decision15", "N word changed", "open_decisions[14]", lambda s: rep(s["open_decisions"], 14, "the six in brain.skills", "every skill in the store")),
    ("n32_risk16_default", "N word changed", "risks[16].fallback", lambda s: rep(s["risks"][16], "fallback", "stays off", "is on")),
    ("n33_log_ssh", "N words changed", "decision_log[15].chosen", lambda s: rep(s["decision_log"][15], "chosen", "SSH-only", "Password")),
    ("n34_judges_owner_voice", "N text changed", "judges_findings_resolved[15].fix", lambda s: put(s["judges_findings_resolved"][15], "fix", s["judges_findings_resolved"][15]["fix"] + "; voice into owner mode from any room")),
    ("n35_audit_gateway", "N words changed", "audit.corrections[15].why", lambda s: rep(s["audit"]["corrections"][15], "why", "not a resold key", "a resold key")),
    ("n36_latency_type", "N type changed", "brain.latency_budget[0].budget_ms", lambda s: put(B(s)["latency_budget"][0], "budget_ms", 150.0)),
    ("n37_pitch_sentence", "N sentence added", "pitch", lambda s: put(s, "pitch", s["pitch"] + " It also keeps a camera eye on your home while you are out.")),
    # K: classification (a new part in an excluded scope, a removed excluded part)
    ("k01_new_decision", "K new list entry (open_decisions)", "open_decisions[38]", lambda s: s["open_decisions"].append("Cloud backup: copy the memory book to our server nightly. [Decide by week 9. Owner: founder.]")),
    ("k02_new_risk", "K new list entry (risks)", "risks[19]", lambda s: s["risks"].append({"risk": "Owners want their transcripts", "why": "Trust", "early_test": "Survey", "fallback": "Keep transcripts 1 year"})),
    ("k03_new_part", "K new list entry (parts)", "parts[name=lidar]", lambda s: s["parts"].append({"name": "lidar", "assembly": "core", "group": "head", "role": "Room scanner", "material": "PCB", "bbox_mm": [10, 10, 10], "position_mm": [0, 0, 250], "mass_g": 5})),
    ("k04_new_power_key", "K new key in a scope (power)", "power.telemetry", lambda s: put(s["power"], "telemetry", "Battery and room-noise statistics are uploaded weekly")),
    ("k05_removed_colour", "K excluded entry removed (stale exclusion)", "colours[Ink]", lambda s: s["colours"].pop(next(i for i, c in enumerate(s["colours"]) if c["name"] == "Ink"))),
]

def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

def fails(out):
    return list(dict.fromkeys(l.strip() for l in out.splitlines() if l.strip().startswith("[FAIL]")))

rows = []
try:
    rc, out = run([sys.executable, BUD], D)
    print("unchanged: rc %d, %s" % (rc, out.strip().splitlines()[-1]))
    for cid, grp, needle, mut in CASES:
        s = json.loads(GOOD)
        mut(s)
        assert json.dumps(s, sort_keys=True) != json.dumps(json.loads(GOOD), sort_keys=True), cid
        with open(SPEC, "w", encoding="utf-8") as fh:
            json.dump(s, fh, indent=2, ensure_ascii=False); fh.write("\n")
        rc, out = run([sys.executable, BUD], D)
        fl = fails(out)
        tb = "Traceback" in out
        verdict = "CAUGHT" if rc != 0 and fl else ("ERROR" if rc != 0 else "PASSES")
        named = any(needle in l for l in fl)
        rows.append((cid, grp[0], verdict, named, tb))
        print("%-28s %-46s %-6s rc %d, %d FAIL line(s), names field: %s%s" % (cid, grp, verdict, rc, len(fl), "yes" if named else "no", ", PYTHON ERROR" if tb else ""))
        for l in fl[:2]:
            print("      " + l[:240])
        open(SPEC, "wb").write(GOOD)
finally:
    open(SPEC, "wb").write(GOOD)
sha1 = hashlib.sha256(open(SPEC, "rb").read()).hexdigest()
print("spec restored: %s (%s)" % ("EQUAL" if sha1 == sha0 else "DIFFERENT", sha1[:8]))
for g, name in (("X", "excluded parts"), ("N", "newly covered parts"), ("K", "classification")):
    r = [x for x in rows if x[1] == g]
    print("%s: %d planted, %d caught (%d name the field), %d pass, %d python errors" % (name, len(r), sum(x[2] == "CAUGHT" for x in r),
          sum(x[2] == "CAUGHT" and x[3] for x in r), sum(x[2] == "PASSES" for x in r), sum(x[4] for x in r)))
print("caught in excluded parts: %s" % [x[0] for x in rows if x[1] == "X" and x[2] != "PASSES"])
print("N or K not caught or field not named: %s" % [x[0] for x in rows if x[1] in "NK" and not (x[2] == "CAUGHT" and x[3])])
