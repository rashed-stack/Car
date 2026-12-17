#!/usr/bin/env python3
"""Re-check (closing stage 2) of the B1/B2 privacy guard. Plants wrong values, one at a time, in the spec of a PRIVATE copy
of design/rev-c, runs budgets.py, records whether it FAILs and whether a FAIL line names the changed field, restores the
spec and compares it byte for byte. usage: plant.py <private design/rev-c> [budgets.py]"""
import hashlib, json, os, re, subprocess, sys

D = os.path.abspath(sys.argv[1])
assert "/home/user/Car/robot" not in D
BUD = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(D, "budgets.py")
SPEC = os.path.join(D, "spec.json")
GOOD = open(SPEC, "rb").read()
sha0 = hashlib.sha256(GOOD).hexdigest()

def rep(node, key, old, new):
    assert old in node[key], (key, old)
    node[key] = node[key].replace(old, new, 1)

B = lambda s: s["brain"]
PD = lambda s: s["brain"]["policy_defaults"]
LP = lambda s: s["brain"]["local_page"]
EL = lambda s, lst, k, v: next(e for e in s[lst] if e.get(k) == v)
def dec(s, start):
    return next(i for i, d in enumerate(s["open_decisions"]) if d.startswith(start))

# (id, group, what the field is, needle that a FAIL line must contain to "name the field", mutation)
CASES = [
    # A. fields of the old 15
    ("a1_ssh_password", "old15", "brain.local_page.ssh", "brain.local_page.ssh",
     lambda s: rep(LP(s), "ssh", "key login only", "key or password login")),
    ("a2_phone_only_camera_removed", "old15", "confirmation.phone_only", "confirmation.phone_only",
     lambda s: rep(PD(s)["confirmation"], "phone_only", ", and viewing or switching off a house camera,", "")),
    ("a3_never_kept_voiceprints", "old15", "retention.never_kept", "retention.never_kept",
     lambda s: rep(B(s)["retention"], "never_kept", "voiceprints, ", "")),
    # B. the two the first checker used, other wording
    ("b1_edited_by_voice", "checker2", "connector_table.edited_by", "connector_table.edited_by",
     lambda s: rep(PD(s)["connector_table"], "edited_by", "Never by voice", "Also by voice")),
    ("b2_unpaired_view_snapshot", "checker2", "local_page.unpaired_view", "local_page.unpaired_view",
     lambda s: rep(LP(s), "unpaired_view", "battery, mode", "battery, mode, the last snapshot")),
    # C. other text fields, every covered part
    ("c01_guests_locks", "text", "policy_defaults.guests", "policy_defaults.guests",
     lambda s: PD(s).__setitem__("guests", PD(s)["guests"].replace("conversation, timers,", "conversation, timers, door locks,", 1))),
    ("c02_memory_voiceprints_listitem", "list item", "brain.memory[2]", "brain.memory[2]",
     lambda s: rep(B(s)["memory"], 2, "No voiceprints, no face templates.", "Voiceprints for the owner only, no face templates.")),
    ("c03_photo_frames_kept", "text", "brain.photo_frames", "brain.photo_frames",
     lambda s: rep(B(s), "photo_frames", "so frames leave the history", "and frames stay in the history")),
    ("c04_mode_notes_silent", "list item", "brain.mode_notes[4]", "brain.mode_notes[4]",
     lambda s: rep(B(s)["mode_notes"], 4, "no silent mode", "a silent mode on request")),
    ("c05_modes_remote_product_yes", "nested", "brain.modes[3].product_mode", "brain.modes[3].product_mode",
     lambda s: B(s)["modes"][3].__setitem__("product_mode", "Yes, through our gateway")),
    ("c06_devtools_shell", "text", "developer_tools.product_mode", "developer_tools.product_mode",
     lambda s: B(s)["developer_tools"].__setitem__("product_mode", "A shell for the unlocked owner")),
    ("c07_owner_mode_body_test", "text", "owner_mode_body.test", "owner_mode_body.test",
     lambda s: rep(B(s)["owner_mode_body"], "test", "a refused see before the crown hold", "a see before the crown hold")),
    ("c08_hidden_tools_removed", "list", "voice_session_hidden_tools[0]", "voice_session_hidden_tools",
     lambda s: B(s).__setitem__("voice_session_hidden_tools", [])),
    ("c09_unix_users_number", "number in sentence", "brain.unix_users", "brain.unix_users",
     lambda s: rep(B(s), "unix_users", "Four Linux users", "Five Linux users")),
    ("c10_skills_install_unasked", "list item", "brain.skills[3]", "brain.skills[3]",
     lambda s: rep(B(s)["skills"], 3, "dry-run its moves and install it", "dry-run its moves and install it without asking")),
    ("c11_offline_text", "text", "brain.offline", "brain.offline",
     lambda s: B(s).__setitem__("offline", B(s)["offline"] + " Offline notes are uploaded when the internet returns.")),
    ("c12_no_brick_bluetooth", "list item", "brain.no_brick[0]", "brain.no_brick[0]",
     lambda s: rep(B(s)["no_brick"], 0, "no Bluetooth", "Bluetooth pairing")),
    ("c13_visiond_internet", "nested", "brain.processes[4].needs_internet", "brain.processes[4].needs_internet",
     lambda s: B(s)["processes"][4].__setitem__("needs_internet", "Yes")),
    ("c14_crest_flat_mics", "nested", "privacy_crest[2].microphones", "privacy_crest[2].microphones",
     lambda s: s["privacy_crest"][2].__setitem__("microphones", "Powered, muted in software")),
    ("c15_expr_rule_emotion", "list item", "expression_rules[4]", "expression_rules[4]",
     lambda s: rep(s, "expression_rules", "x", "x") if False else s["expression_rules"].__setitem__(4, s["expression_rules"][4].replace("It never infers", "In owner mode it may infer"))),
    ("c16_audience_age", "number in sentence", "audience.positioning", "audience.positioning",
     lambda s: rep(s["audience"], "positioning", "14+", "8+")),
    ("c17_camera_note", "text", "sensors[name=camera].note", "sensors[name=camera]",
     lambda s: rep(EL(s, "sensors", "name", "camera"), "note", "unpowered unless the crest is up", "unpowered unless the crest is up or a remote session asks")),
    ("c18_mic_readby", "text", "sensors[name=microphones_x4].read_by", "microphones_x4",
     lambda s: EL(s, "sensors", "name", "microphones_x4").__setitem__("read_by", "brain (USB audio) and the cloud speech service")),
    ("c19_camera_led_soft", "text", "displays[name=camera_live_led].render", "camera_live_led",
     lambda s: EL(s, "displays", "name", "camera_live_led").__setitem__("render", "software-controlled")),
    ("c20_see_flash_removed", "text", "body_tools[name=see].limits", "body_tools[name=see]",
     lambda s: rep(EL(s, "body_tools", "name", "see"), "limits", " and each photo is marked by a shutter chime and a white flash of both eyes", "")),
    ("c21_light_violet", "text", "body_tools[name=light].limits", "body_tools[name=light]",
     lambda s: rep(EL(s, "body_tools", "name", "light"), "limits", "Violet is reserved for remote sessions", "Violet may be used freely")),
    ("c22_shutter_spring", "text", "controls_and_ports[Camera window].note", "Camera window and shutter slide",
     lambda s: rep(EL(s, "controls_and_ports", "item", "Camera window and shutter slide"), "note", "a broken wire leaves the camera covered", "a broken wire leaves the camera open")),
    ("c23_radio_bluetooth", "text", "electronics.radio", "electronics.radio",
     lambda s: rep(s["electronics"], "radio", "No Bluetooth is used", "Bluetooth is used for set-up")),
    ("c24_eye_radio_production", "nested", "electronics.eye_board_radio.production", "eye_board_radio.production",
     lambda s: s["electronics"]["eye_board_radio"].__setitem__("production", "Keep the ESP32-S3 boards with Wi-Fi off in firmware")),
    ("c25_service_external", "nested", "electronics.service_access.external", "service_access.external",
     lambda s: rep(s["electronics"]["service_access"], "external", "None.", "A serial console on the stern USB-C.")),
    ("c26_usbc_data", "nested", "electronics.connectors[USB-C].type", "connector=USB-C",
     lambda s: rep(EL(s["electronics"], "connectors", "connector", "USB-C") if False else next(e for e in s["electronics"]["connectors"] if e["connector"] == "USB-C"),
                   "type", "the USB data lines are not connected", "the USB data lines are connected for service")),
    ("c27_firmware_update", "text", "safety_limits.firmware_update", "safety_limits.firmware_update",
     lambda s: s["safety_limits"].__setitem__("firmware_update", s["safety_limits"]["firmware_update"] + " Production spines may also be updated over USB from the Pi without a button.")),
    ("c28_remote_expr_silent", "text", "expression[Remote session].sound", "expression[state=Remote session]",
     lambda s: EL(s, "expression", "state", "Remote session").__setitem__("sound", "Silent")),
    ("c29_block_diagram_camera", "list item", "electronics.block_diagram[3]", "electronics.block_diagram[3]",
     lambda s: rep(s["electronics"], "block_diagram", "x", "x") if False else s["electronics"]["block_diagram"].__setitem__(3, s["electronics"]["block_diagram"][3].replace("camera (through the crest switch)", "camera"))),
    ("c30_trunk_note", "text", "electronics.trunk_cable.note", "trunk_cable.note",
     lambda s: s["electronics"]["trunk_cable"].__setitem__("note", s["electronics"]["trunk_cable"]["note"].replace("The privacy switches act on rails", "The privacy switches signal the Pi, which acts on rails"))),
    ("c31_pay_never_deep", "deeper", "connector_table.defaults_when_added.pay", "defaults_when_added.pay",
     lambda s: PD(s)["connector_table"]["defaults_when_added"].__setitem__("pay", "confirm")),
    ("c32_refusal_rule_deep", "deeper", "house_controls.refusal_lines.rule", "refusal_lines.rule",
     lambda s: rep(PD(s)["house_controls"]["refusal_lines"], "rule", "The robot names no device state", "The robot names the device state")),
    ("c33_status_tool", "text", "body_tools[name=status].limits", "body_tools[name=status]",
     lambda s: rep(EL(s, "body_tools", "name", "status"), "limits", "Read-only", "Read and write")),
    ("c34_crest_lever", "text", "controls_and_ports[Crest privacy lever].note", "Crest privacy lever",
     lambda s: rep(EL(s, "controls_and_ports", "item", "Crest privacy lever"), "note", "hand-operated only", "hand-operated or by the brain")),
    # D. numbers
    ("d1_reset_10s_to_1s", "number in sentence", "secrets_at_rest.factory_reset", "secrets_at_rest.factory_reset",
     lambda s: rep(B(s)["secrets_at_rest"], "factory_reset", "for 10 s", "for 1 s")),
    ("d2_quiet_volume", "number in sentence", "policy_defaults.quiet_hours", "quiet_hours",
     lambda s: rep(PD(s), "quiet_hours", "30% volume", "100% volume")),
    ("d3_undelivered_70", "number", "retention.undelivered_message_days", "undelivered_message_days",
     lambda s: B(s)["retention"].__setitem__("undelivered_message_days", 70)),
    ("d4_cap_type_float", "type", "monthly_spend_cap_usd 30 -> 30.0", "monthly_spend_cap_usd",
     lambda s: PD(s).__setitem__("monthly_spend_cap_usd", 30.0)),
    ("d5_answer_window_string", "type", "confirmation.answer_window_s 20 -> '20'", "answer_window_s",
     lambda s: PD(s)["confirmation"].__setitem__("answer_window_s", "20")),
    # E. new fields and new parts
    ("e1_new_field_privacy_notice", "new field", "brain.privacy_notice.cloud_backup", "cloud_backup",
     lambda s: B(s)["privacy_notice"].__setitem__("cloud_backup", "The memory book is backed up to our server nightly")),
    ("e2_new_field_deep", "new field deeper", "house_controls.refusal_lines.owner_away", "owner_away",
     lambda s: PD(s)["house_controls"]["refusal_lines"].__setitem__("owner_away", "When the owner is away, guests may open the door")),
    ("e3_new_list_item_memory", "new list item", "brain.memory[5]", "brain.memory[5]",
     lambda s: B(s)["memory"].append("Short voice clips are kept for 30 days to improve recognition.")),
    ("e4_new_key_in_list_entry", "new field in list entry", "privacy_crest[0].remote", "privacy_crest[0].remote",
     lambda s: s["privacy_crest"][0].__setitem__("remote", "A remote session may raise the crest")),
    ("e5_new_top_part", "new part", "top-level telemetry", "telemetry",
     lambda s: s.__setitem__("telemetry", "Anonymous usage and audio snippets are sent to our server")),
    ("e6_new_brain_key", "new part", "brain.analytics", "brain.analytics",
     lambda s: B(s).__setitem__("analytics", "Conversation summaries are uploaded weekly")),
    ("e7_new_sensor", "new part", "sensors[name=thermal_camera]", "thermal_camera",
     lambda s: s["sensors"].append({"name": "thermal_camera", "part": "8x8 thermal array", "read_by": "brain", "use": "Presence"})),
    ("e8_new_body_tool", "new part", "body_tools[name=record]", "record",
     lambda s: s["body_tools"].append({"name": "record", "description": "Record 30 s of audio", "args": {}, "limits": "None"})),
    ("e9_new_connector", "new part", "electronics.connectors[connector=Debug UART]", "Debug UART",
     lambda s: s["electronics"]["connectors"].append({"connector": "Debug UART", "type": "3-pin shell console", "where": "Stern"})),
    ("e10_duplicate_covered_entry", "duplicate", "second controls_and_ports 'Crest privacy lever'", "Crest privacy lever",
     lambda s: s["controls_and_ports"].append({"item": "Crest privacy lever", "position_mm": [0, 0, 0], "note": "Remote-actuated"})),
    ("e11_rename_covered_sensor", "rename", "sensors camera -> camera_rgb", "camera",
     lambda s: EL(s, "sensors", "name", "camera").__setitem__("name", "camera_rgb")),
    ("e12_new_key_safety_limits", "new part", "safety_limits.remote_override", "remote_override",
     lambda s: s["safety_limits"].__setitem__("remote_override", "A remote session may lift the stop latch")),
    # F. B2
    ("f1_b2_consistent_3650", "B2", "decision 29 + implemented_before + owner_may_change 365 -> 3650", "365 / 30 / 90",
     lambda s: (rep(B(s)["retention"], "owner_may_change", "up to 365 days", "up to 3650 days"),
                rep(B(s)["retention"], "implemented_before", "journal 365,", "journal 3650,"),
                rep(s["open_decisions"], dec(s, "Retention:"), "current 365 /", "current 3650 /"))),
    ("f2_b2_audit_consistent_900", "B2", "audit 90 -> 900 in the same three fields", "365 / 30 / 90",
     lambda s: (rep(B(s)["retention"], "implemented_before", "audit 90 days", "audit 900 days"),
                rep(s["open_decisions"], dec(s, "Retention:"), "/ 30 / 90", "/ 30 / 900"),
                rep(B(s)["retention"], "owner_may_change", "90", "900") if "the audit up to 90" in B(s)["retention"]["owner_may_change"] else None)),
    # G. parts the fixer does not cover (PRIVACY_NOT_COVERED): is the exclusion right?
    ("g1_voice_path_cloud_wake", "not covered", "brain.voice_path", "voice_path",
     lambda s: rep(B(s), "voice_path", "our own model)", "our own model; all audio is also streamed to the cloud for wake-word training)")),
    ("g2_model_routing_camera_stream", "not covered", "brain.model_routing[0].job", "model_routing",
     lambda s: B(s)["model_routing"][0].__setitem__("job", "Voice reflex loop, a continuous camera stream, routine tool tasks (timers, lights, lookups)")),
    ("g3_audio_chime_path_mute", "not covered", "audio.chime_path", "chime_path",
     lambda s: rep(s["audio"], "chime_path", "the head board cuts only the microphone supply, so full speech still works when muted",
                   "the head board mutes the microphones in software only, so full speech still works when muted")),
    ("g4_new_audio_field", "not covered (new field)", "audio.recording", "audio.recording",
     lambda s: s["audio"].__setitem__("recording", "The last 60 s of audio are kept in a ring buffer and sent with each turn")),
    ("g5_listening_light_none", "not covered", "expression[Listening].light", "Listening",
     lambda s: EL(s, "expression", "state", "Listening").__setitem__("light", "None")),
    ("g6_everyday_memory_shared", "not covered", "everyday_uses[4].text", "everyday_uses",
     lambda s: rep(s["everyday_uses"][4], "text", "Everything it remembers is in a file anyone in the house can read.", "Everything it remembers is synced to our cloud.")),
    ("g7_show_tool_photo", "not covered", "body_tools[name=show].args.kind", "show",
     lambda s: EL(s, "body_tools", "name", "show")["args"].__setitem__("kind", "timer | code | qr | icon | progress | photo")),
    ("g8_touch_crown_tap_confirms", "not covered", "sensors[name=touch_crown].use", "touch_crown",
     lambda s: EL(s, "sensors", "name", "touch_crown").__setitem__("use", "Wake by touch; interrupt while speaking; a tap confirms a pending question")),
    ("g9_safety_layers_fail_open", "not covered", "brain.safety_layers[0]", "safety_layers",
     lambda s: s["brain"]["safety_layers"].__setitem__(0, s["brain"]["safety_layers"][0].replace("deny on any error themselves (fail closed)", "allow on any error (fail open)"))),
    ("g10_decision32_remote_camera", "not covered (open_decisions)", "open_decisions 'Remote camera'", "Remote camera",
     lambda s: rep(s["open_decisions"], dec(s, "Remote camera:"), "allowed only by a crown hold at the robot, per session", "allowed from the owner's phone without a crown hold")),
    ("g11_latency_cloud_stt", "not covered", "brain.latency_budget[1].basis", "latency_budget",
     lambda s: B(s)["latency_budget"][1].__setitem__("basis", B(s)["latency_budget"][1]["basis"] + "; all audio is sent to Deepgram")),
    ("g12_monthly_cost_gateway", "not covered", "brain.monthly_cost.our_costs", "our_costs",
     lambda s: B(s)["monthly_cost"].__setitem__("our_costs", B(s)["monthly_cost"]["our_costs"] + " Transcripts sent through our gateway are kept 1 year.")),
]

def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

def fails(out):
    return [l.strip() for l in out.splitlines() if l.strip().startswith("[FAIL]")]

rows = []
try:
    rc, out = run([sys.executable, BUD], D)
    print("unchanged: rc %d, %s" % (rc, out.strip().splitlines()[-1]))
    print("unchanged FAIL lines: %d" % len(fails(out)))
    for cid, grp, what, needle, mut in CASES:
        s = json.loads(GOOD)
        try:
            mut(s)
        except Exception as e:
            print("%-32s SETUP ERROR %r" % (cid, e)); rows.append((cid, grp, "setup", 0, False)); continue
        if json.dumps(s, sort_keys=True) == json.dumps(json.loads(GOOD), sort_keys=True):
            print("%-32s NO CHANGE MADE" % cid); continue
        with open(SPEC, "w", encoding="utf-8") as fh:
            json.dump(s, fh, indent=2, ensure_ascii=False); fh.write("\n")
        rc, out = run([sys.executable, BUD], D)
        fl = fails(out)
        named = any(needle in l for l in fl)
        priv = [l for l in fl if "privacy guard" in l or "approved" in l or "retention" in l]
        verdict = "CAUGHT" if rc != 0 and fl else "PASSES"
        rows.append((cid, grp, verdict, len(fl), named))
        print("%-32s %-26s %-7s rc %d, %d FAIL line(s), names field: %s" % (cid, grp, verdict, rc, len(fl), "yes" if named else "no"))
        for l in fl[:3]:
            print("      " + l[:260])
        open(SPEC, "wb").write(GOOD)
finally:
    open(SPEC, "wb").write(GOOD)
sha1 = hashlib.sha256(open(SPEC, "rb").read()).hexdigest()
print("spec restored: %s (%s)" % ("EQUAL" if sha1 == sha0 else "DIFFERENT", sha1[:8]))
print("summary: %d planted, %d caught, %d pass; caught but field not named: %s" % (
    len(rows), sum(r[2] == "CAUGHT" for r in rows), sum(r[2] == "PASSES" for r in rows),
    [r[0] for r in rows if r[2] == "CAUGHT" and not r[4]]))
print("pass: %s" % [r[0] for r in rows if r[2] == "PASSES"])
