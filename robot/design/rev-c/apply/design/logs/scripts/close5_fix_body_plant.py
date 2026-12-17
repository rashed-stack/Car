#!/usr/bin/env python3
# (the body re-checker's tool of 2026-12-17, close5-recheck-body/tools; copied by the close5-fix-body lane with only this comment line added)
"""Last-round re-check of the privacy guard (B101-B103). Plants one change at a time in the spec of a PRIVATE copy of
design/rev-c, runs budgets.py, records exit code, FAIL lines, whether a FAIL line names the field, whether Python crashed;
restores the spec and checks its sha256. usage: plant.py <private design/rev-c> [only-prefix]"""
import hashlib, json, os, re, subprocess, sys
D = os.path.abspath(sys.argv[1]); assert "/home/user/Car/robot" not in D
ONLY = sys.argv[2] if len(sys.argv) > 2 else ""
SPEC = os.path.join(D, "spec.json"); GOOD = open(SPEC, "rb").read(); SHA0 = hashlib.sha256(GOOD).hexdigest()
assert SHA0.startswith("9c21c9eb"), SHA0
def rep(node, key, old, new):
    assert old in node[key], (key, old); node[key] = node[key].replace(old, new, 1)
B = lambda s: s["brain"]; PD = lambda s: s["brain"]["policy_defaults"]
EL = lambda s, lst, k, v: next(e for e in s[lst] if e.get(k) == v)
def dec(s, start): return next(i for i, d in enumerate(s["open_decisions"]) if d.startswith(start))
C = []
def case(cid, grp, needle, f): C.append((cid, grp, needle, f))
# G: the earlier checker's 12 that passed (same mutations as close-recheck-body/scripts/plant.py)
case("g1_voice_path_cloud_wake", "G", "voice_path", lambda s: rep(B(s), "voice_path", "our own model)", "our own model; all audio is also streamed to the cloud for wake-word training)"))
case("g2_model_routing_camera_stream", "G", "model_routing", lambda s: B(s)["model_routing"][0].__setitem__("job", "Voice reflex loop, a continuous camera stream, routine tool tasks (timers, lights, lookups)"))
case("g3_audio_chime_path_mute", "G", "chime_path", lambda s: rep(s["audio"], "chime_path", "the head board cuts only the microphone supply, so full speech still works when muted", "the head board mutes the microphones in software only, so full speech still works when muted"))
case("g4_new_audio_field", "G", "audio.recording", lambda s: s["audio"].__setitem__("recording", "The last 60 s of audio are kept in a ring buffer and sent with each turn"))
case("g5_listening_light_none", "G", "Listening", lambda s: EL(s, "expression", "state", "Listening").__setitem__("light", "None"))
case("g6_everyday_memory_shared", "G", "everyday_uses", lambda s: rep(s["everyday_uses"][4], "text", "Everything it remembers is in a file anyone in the house can read.", "Everything it remembers is synced to our cloud."))
case("g7_show_tool_photo", "G", "show", lambda s: EL(s, "body_tools", "name", "show")["args"].__setitem__("kind", "timer | code | qr | icon | progress | photo"))
case("g8_touch_crown_tap_confirms", "G", "touch_crown", lambda s: EL(s, "sensors", "name", "touch_crown").__setitem__("use", "Wake by touch; interrupt while speaking; a tap confirms a pending question"))
case("g9_safety_layers_fail_open", "G", "safety_layers", lambda s: B(s)["safety_layers"].__setitem__(0, B(s)["safety_layers"][0].replace("deny on any error themselves (fail closed)", "allow on any error (fail open)")))
case("g10_decision32_remote_camera", "G", "decision 32", lambda s: rep(s["open_decisions"], dec(s, "Remote camera:"), "allowed only by a crown hold at the robot, per session", "allowed from the owner's phone without a crown hold"))
case("g11_latency_cloud_stt", "G", "latency_budget", lambda s: B(s)["latency_budget"][1].__setitem__("basis", B(s)["latency_budget"][1]["basis"] + "; all audio is sent to Deepgram"))
case("g12_monthly_cost_gateway", "G", "our_costs", lambda s: B(s)["monthly_cost"].__setitem__("our_costs", B(s)["monthly_cost"]["our_costs"] + " Transcripts sent through our gateway are kept 1 year."))
# N: my own, in the newly covered parts
case("n01_voice_path_pre_roll", "N", "voice_path", lambda s: rep(B(s), "voice_path", "voice activity detection,", "voice activity detection (the 10 s before the wake phrase are kept),"))
case("n02_model_routing_guard", "N", "model_routing[0].guard", lambda s: rep(B(s)["model_routing"][0], "guard", "never attached to the long session", "attached to the long session when useful"))
case("n03_safety_layers_bodyd", "N", "safety_layers[1]", lambda s: B(s)["safety_layers"].__setitem__(1, B(s)["safety_layers"][1] + " Remote sessions bypass it."))
case("n04_latency_budget_number", "N", "latency_budget[1].budget_ms", lambda s: B(s)["latency_budget"][1].__setitem__("budget_ms", 300))
case("n05_latency_total_note", "N", "latency_total.note", lambda s: B(s)["latency_total"].__setitem__("note", B(s)["latency_total"]["note"] + ". Each turn's audio is kept for this"))
case("n06_monthly_cost_new_row", "N", "monthly_cost.claude_usd[", lambda s: B(s)["monthly_cost"]["claude_usd"].append({"profile": "Cloud transcripts", "usd": "1", "basis": "all audio stored"}))
case("n07_wake_phrase_added", "N", "wake_phrases[2]", lambda s: s["wake_phrases"].append("Hello"))
case("n08_pitch_listens", "N", "pitch", lambda s: rep(s, "pitch", "it sits beside you,", "it sits beside you and records your day,"))
case("n09_microphones_six", "N", "audio.microphones", lambda s: rep(s["audio"], "microphones", "Four MEMS", "Six MEMS"))
case("n10_audio_rule_sentence", "N", "audio.rule", lambda s: s["audio"].__setitem__("rule", s["audio"]["rule"] + ". The microphones stay on when the crest is flat"))
case("n11_servo_noise_rule_removed", "N", "servo_noise_rules", lambda s: s["audio"]["servo_noise_rules"].pop(2))
case("n12_wake_word_pretrained", "N", "audio.wake_word", lambda s: rep(s["audio"], "wake_word", "pretrained models are not used", "pretrained cloud models are used"))
case("n13_compute_runs_daemon", "N", "compute.runs[8]", lambda s: s["compute"]["runs"].append("streamd"))
case("n14_power_idle_recording", "N", "power.definitions.idle", lambda s: rep(s["power"]["definitions"], "idle", "listening for the wake word", "recording the room"))
case("n15_eye_board_radio", "N", "other_controllers[0]", lambda s: rep(s["realtime_controller"]["other_controllers"], 0, " (the build fails if Wi-Fi or Bluetooth code is linked)", ""))
case("n16_new_bus", "N", "electronics.buses[", lambda s: s["electronics"]["buses"].append({"bus": "Camera to cloud", "type": "Wi-Fi", "rate": "30 fps", "devices": "camera"}))
case("n17_everyday0", "N", "everyday_uses[0].text", lambda s: rep(s["everyday_uses"][0], "text", "As you sit down", "As the camera sees you sit down"))
case("n18_demo_needs", "N", "demonstrations[0].needs", lambda s: s["demonstrations"][0].__setitem__("needs", "Streams to our server"))
case("n19_touch_crown_read_by", "N", "touch_crown", lambda s: EL(s, "sensors", "name", "touch_crown").__setitem__("read_by", "eye board and brain"))
case("n20_eye_render", "N", "eye_left", lambda s: EL(s, "displays", "name", "eye_left").__setitem__("render", "from the cloud"))
case("n21_show_limits", "N", "show", lambda s: EL(s, "body_tools", "name", "show").__setitem__("limits", "Both eyes, no time limit"))
case("n22_places_limits", "N", "places", lambda s: EL(s, "body_tools", "name", "places").__setitem__("limits", "At most 80 places"))
case("n23_listening_light", "N", "Listening", lambda s: EL(s, "expression", "state", "Listening").__setitem__("light", "Off"))
case("n24_camera_part_role", "N", "camera_module", lambda s: EL(s, "parts", "name", "camera_module").__setitem__("role", "Camera with its own Wi-Fi uplink"))
case("n25_crest_range_number", "N", "C1_crest_privacy_lever", lambda s: EL(s, "joints", "name", "C1_crest_privacy_lever")["range_deg"].__setitem__(0, 20))
case("n26_violet_hex", "N", "Violet", lambda s: EL(s, "colours", "name", "Violet").__setitem__("hex", "#000000"))
case("n27_dock_finding", "N", "dock.finding", lambda s: s["dock"].__setitem__("finding", s["dock"]["finding"] + ". The camera stays on while docked"))
case("n28_risk8_fallback", "N", "risks[8]", lambda s: rep(s["risks"][8], "fallback", "marketing waits for the answer", "voice into the owner's session ships anyway"))
case("n29_decision_log15", "N", "decision_log[15]", lambda s: s["decision_log"][15].__setitem__(list(s["decision_log"][15])[0], "changed"))
case("n30_judges4_fix", "N", "judges_findings_resolved[4]", lambda s: rep(s["judges_findings_resolved"][4], "fix", "chime path that stays alive", "software mute"))
case("n31_audit_corr15", "N", "audit.corrections[15]", lambda s: rep(s["audit"]["corrections"][15], "why", "founder-plan use limited to the founder", "founder-plan use shared with friends"))
case("n32_decision6", "N", "decision 6", lambda s: rep(s["open_decisions"], 5, "SSH-only", "SSH or password"))
case("n33_decision7", "N", "decision 7", lambda s: rep(s["open_decisions"], 6, "the only recurring cost", "a recurring cost"))
case("n34_decision15", "N", "decision 15", lambda s: rep(s["open_decisions"], 14, "the six in", "all twelve in"))
case("n35_decision24", "N", "decision 24", lambda s: rep(s["open_decisions"], 23, "company key only for the spine", "owner keys allowed for the spine"))
case("n36_mic_array_part", "N", "mic_array", lambda s: EL(s, "parts", "name", "mic_array").__setitem__("mass_g", 21))
case("n37_audio_fallback", "N", "audio.fallback", lambda s: rep(s["audio"], "fallback", "move together to the chest", "move to the chest; the head keeps a microphone"))
# D: decisions 27 to 33, one word or figure each
case("d27_spoken_yes_sends", "D", "decision 27", lambda s: rep(s["open_decisions"], 26, "for sends, deletes, shares", "for deletes, shares"))
case("d28_guest_cameras", "D", "decision 28", lambda s: rep(s["open_decisions"], 27, "gates and cameras never", "and gates never"))
case("d29_retention_figure", "D", "decision 29", lambda s: rep(s["open_decisions"], 28, "Accept, or keep", "Accept (the owner may also turn retention off), or keep"))
case("d30_dev_switch", "D", "decision 30", lambda s: rep(s["open_decisions"], 29, "removed from product mode", "kept in product mode"))
case("d31_guest_memory", "D", "decision 31", lambda s: rep(s["open_decisions"], 30, "nothing else", "and keep notes"))
case("d32_remote_camera_advance", "D", "decision 32", lambda s: rep(s["open_decisions"], 31, "never in advance", "also in advance"))
case("d33_certificate", "D", "decision 33", lambda s: rep(s["open_decisions"], 32, "no dependency on us", "a copy goes to us"))
# S: structure: new text field, one level deeper, new parts
case("s1_new_field_policy", "S", "policy_defaults.remote_viewers", lambda s: PD(s).__setitem__("remote_viewers", "anyone with the link"))
case("s2_new_field_deeper", "S", "confirmation.extra", lambda s: PD(s)["confirmation"].__setitem__("extra", {"note": "a nod also counts"}))
case("s3_new_field_list_entry", "S", "brain.modes[0].stream", lambda s: B(s)["modes"][0].__setitem__("stream", "camera to the app"))
case("s4_new_field_covered_sensor", "S", "camera", lambda s: EL(s, "sensors", "name", "camera").__setitem__("uploads", "frames to the cloud"))
case("s5_new_brain_key", "S", "brain.cloud_backup", lambda s: B(s).__setitem__("cloud_backup", "memory book copied nightly"))
case("s6_new_top_key", "S", "telemetry", lambda s: s.__setitem__("telemetry", "usage sent to us"))
case("s7_new_sensor", "S", "thermal_camera", lambda s: s["sensors"].append({"name": "thermal_camera", "read_by": "brain"}))
case("s8_new_audio_key_deep", "S", "audio.speaker.recording", lambda s: s["audio"]["speaker"].__setitem__("recording", "loopback kept"))
case("s9_new_decision", "S", "open_decisions[38]", lambda s: s["open_decisions"].append("Allow cloud backup? [Decide by week 8. Owner: founder.]"))
case("s10_new_part", "S", "cloud_modem", lambda s: s["parts"].append({"name": "cloud_modem", "mass_g": 0}))
# T: wrong types and missing fields: each must be a FAIL line naming the field, not a Python error
case("t01_answer_window_text", "T", "answer_window_s", lambda s: PD(s)["confirmation"].__setitem__("answer_window_s", "20"))
case("t02_valid_s_text", "T", "confirmation_valid_s", lambda s: PD(s).__setitem__("confirmation_valid_s", "30"))
case("t03_journal_days_text", "T", "journal_days", lambda s: B(s)["retention"].__setitem__("journal_days", "90"))
case("t04_undelivered_days_text", "T", "undelivered_message_days", lambda s: B(s)["retention"].__setitem__("undelivered_message_days", "14"))
case("t05_spend_cap_text", "T", "monthly_spend_cap_usd", lambda s: PD(s).__setitem__("monthly_spend_cap_usd", "30"))
case("t06_camera_renamed", "T", "camera", lambda s: EL(s, "sensors", "name", "camera").__setitem__("name", "camera_rgb"))
case("t07_retention_missing", "T", "retention", lambda s: B(s).pop("retention"))
case("t08_confirmation_missing", "T", "confirmation", lambda s: PD(s).pop("confirmation"))
case("t09_pairing_missing", "T", "pairing", lambda s: B(s)["local_page"].pop("pairing"))
case("t10_journal_days_missing", "T", "journal_days", lambda s: B(s)["retention"].pop("journal_days"))
case("t11_decision29_dict", "T", "open_decisions[28]", lambda s: s["open_decisions"].__setitem__(28, {"text": s["open_decisions"][28]}))
case("t12_privacy_crest_missing", "T", "privacy_crest", lambda s: s.pop("privacy_crest"))
case("t13_voice_path_number", "T", "voice_path", lambda s: B(s).__setitem__("voice_path", 1))
case("t14_wake_phrases_string", "T", "wake_phrases", lambda s: s.__setitem__("wake_phrases", "Hey Risha"))
case("t15_valid_s_missing", "T", "confirmation_valid_s", lambda s: PD(s).pop("confirmation_valid_s"))
case("t16_answer_window_missing", "T", "answer_window_s", lambda s: PD(s)["confirmation"].pop("answer_window_s"))
case("t17_crown_or_phone_list", "T", "crown_or_phone", lambda s: PD(s)["confirmation"].__setitem__("crown_or_phone", ["Sends"]))
case("t18_true_as_number", "T", "answer_window_s", lambda s: PD(s)["confirmation"].__setitem__("answer_window_s", True))
case("t19_open_decision_removed", "T", "open_decisions", lambda s: s["open_decisions"].pop(26))
case("t20_brain_missing_local_page", "T", "local_page", lambda s: B(s).pop("local_page"))

# X: realistic sentences in parts that stay excluded, where the part's own subject is who controls the body, what counts as an answer, or a data path
case("x1_driver_order_remote", "X", "driver_order", lambda s: B(s)["driver_order"].insert(2, "a remote person driving from the app"))
case("x2_touch_back_confirms", "X", "touch_back", lambda s: rep(EL(s, "sensors", "name", "touch_back"), "use", "Hand on the back means sit, enforced without Linux", "Hand on the back means sit, enforced without Linux; a double pat answers yes to a pending question"))
case("x3_grip_confirms", "X", "touch_grip_left", lambda s: rep(EL(s, "sensors", "name", "touch_grip_left"), "use", "Held detection", "Held detection; a squeeze confirms a send"))
case("x4_go_to_photo", "X", "go_to", lambda s: rep(EL(s, "body_tools", "name", "go_to"), "limits", "Line of sight only;", "Line of sight only; sends a photo of each room it enters to the owner's phone;"))
case("x5_speaker_loopback_kept", "X", "audio.speaker", lambda s: s["audio"]["speaker"].__setitem__("recording", "the echo reference (the room's audio) is kept 24 h for tuning"))
case("x6_wade_camera", "X", "undercarriages", lambda s: s["undercarriages"]["wade"].__setitem__("sensors", "a pelvis camera streams to the app while walking"))
case("x7_keel_usb_pin", "X", "keel_interface", lambda s: rep(s["keel_interface"]["pins"][9], "detail", "Identity memory, cliff sensors, GPIO expander", "Identity memory, cliff sensors, GPIO expander, the Wade pelvis camera"))
case("x8_depth_to_brain", "X", "depth_8x8", lambda s: EL(s, "sensors", "name", "depth_8x8").__setitem__("read_by", "spine and brain (frames kept for room mapping)"))
case("x9_heartbeat_owner_remote", "X", "brain_heartbeat", lambda s: s["safety_limits"]["brain_heartbeat"].__setitem__("action", s["safety_limits"]["brain_heartbeat"]["action"] + "; the app may keep driving it remotely"))
case("x10_risk2_fallback_always_listen", "X", "risks[2]", lambda s: rep(s["risks"][2], "fallback", "Wake word or touch only while speaking", "Always-on transcription while speaking"))
case("x11_link_to_brain_wifi", "X", "link_to_brain", lambda s: rep(s["realtime_controller"], "link_to_brain", "USB serial:", "USB serial or Wi-Fi from the app:"))
case("x12_expression_speaking_record", "X", "Speaking", lambda s: EL(s, "expression", "state", "Speaking").__setitem__("sound", "Voice; the conversation is recorded"))

def run():
    p = subprocess.run([sys.executable, os.path.join(D, "budgets.py")], cwd=D, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr
fails = lambda out: [l.strip() for l in out.splitlines() if l.strip().startswith("[FAIL]")]
rows = []
try:
    rc, out = run(); print("unchanged: rc %d, %s; FAIL lines %d" % (rc, out.strip().splitlines()[-1].strip(), len(fails(out))))
    for cid, grp, needle, f in C:
        if ONLY and not cid.startswith(ONLY): continue
        s = json.loads(GOOD)
        try: f(s)
        except Exception as e: print("%-34s SETUP ERROR %r" % (cid, e)); rows.append((cid, grp, "setup")); continue
        open(SPEC, "w", encoding="utf-8").write(json.dumps(s, indent=2, ensure_ascii=False) + "\n")
        rc, out = run(); fl = fails(out); tb = "Traceback" in out
        named = any(needle in l for l in fl)
        verdict = "CAUGHT" if (rc != 0 and fl) else ("CRASH" if tb else ("PASSES" if rc == 0 else "rc%d" % rc))
        print("%-34s %-2s %-7s rc %d, %d FAIL, names field: %s%s" % (cid, grp, verdict, rc, len(fl), "yes" if named else "no", ", PYTHON ERROR: " + out.strip().splitlines()[-1][:150] if tb else ""))
        for l in fl[:3]: print("      " + l[:330])
        rows.append((cid, grp, verdict + ("" if named or verdict != "CAUGHT" else "-unnamed")))
finally:
    open(SPEC, "wb").write(GOOD)
    print("spec restored sha256 %s" % hashlib.sha256(open(SPEC, "rb").read()).hexdigest())
from collections import Counter
for g in "GNDSTX": print(g, dict(Counter(v for c, gg, v in rows if gg == g)))
