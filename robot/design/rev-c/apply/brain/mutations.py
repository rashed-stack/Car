"""One mutation per new refusal and privacy rule: apply it to a copy of brain/, run the named test, expect a
failure, restore. Usage: python3 mutations.py <brain copy> > mutations.log"""
import os
import subprocess
import sys
from pathlib import Path

B = Path(sys.argv[1])
VM, BODY, POL, SES, MEM = ("risha_brain/virtual_mcu/core.py", "risha_brain/body/body.py", "risha_brain/policy.py",
                           "risha_brain/app/session.py", "risha_brain/app/memory.py")
M = "tests/test_revc_motion.py::"
BD = "tests/test_revc_body.py::"
PR = "tests/test_revc_privacy.py::"
# (id, rule, file, old, new, test)
MUT = [
    ("M1", "wheels only in STAND (C9)", VM, "glide=True, posture_ok=self.travel_postures(),", "glide=True, posture_ok=None,",
     M + "test_wheels_move_only_in_stand_and_say_the_posture"),
    ("M2", "reverse only as a retrace (C9a)", VM, "            if reverse_refused(allow):", "            if False:",
     M + "test_reverse_is_a_retrace_capped_at_the_allowance_max"),
    ("M3", "retrace allowance capped at 200 mm", VM,
     "min(self.retrace_mm + v * self.dt, float(self.R[\"retrace_allowance_max_mm\"]))", "self.retrace_mm + v * self.dt",
     M + "test_reverse_is_a_retrace_capped_at_the_allowance_max"),
    ("M4", "arc rule caps speed and yaw together", VM,
     "fcap, ycap = min(fcap, self.arc_speed_cap()), min(ycap, self.R[\"arc_yaw_dps\"])", "pass",
     M + "test_speed_and_yaw_together_only_inside_the_arc_caps"),
    ("M5", "wheel start settle 200 ms", VM, "        return self.motor_enable and self.glide and \\\n", "        return False and \\\n",
     M + "test_wheels_wait_the_start_settle_after_the_hips_stop"),
    ("M6", "no TALL in slope mode", VM, "if self.slope_mode and pose <= POSE[\"TALL\"]", "if False and pose <= POSE[\"TALL\"]",
     M + "test_slope_mode_lowers_tall_refuses_tall_and_caps_speed_and_spin"),
    ("M7", "side cliff row reason", VM, "first = RE[\"CLIFF_SIDE\"] if s_cliff & 0x30 else (", "first = (",
     M + "test_side_cliff_stops_both_ways_with_its_own_reason"),
    ("M8", "stale cliff sensor = no floor", VM, "                    self.cliff_stale_now |= 1 << i", "                    pass",
     M + "test_a_stale_cliff_sensor_counts_as_no_floor_then_raises_a_fault"),
    ("M9", "knock bench gate (DEV_ONLY on the robot)", VM, "if not (self.R[\"knock_enabled\"] or self.host_build):", "if False:",
     M + "test_knock_is_refused_dev_only_on_the_robot_build"),
    ("M10", "HELLO below proto_minor_min refused", VM,
     " or f[\"proto_minor\"] < codec.CONSTANTS[\"proto_minor_min\"]:", ":",
     M + "test_hello_below_proto_minor_min_is_refused"),
    ("M11", "envelope guard on the revision C envelope", VM,
     "        if not codec.envelope_violation(self.S, self.envelope_point()):\n            return\n        for j in range(5):",
     "        return\n        for j in range(5):",
     "tests/test_protocol_scenarios.py::test_revc_envelope_guard_stops_two_motions"),
    ("M12", "Q22 link compares limits_ext_crc32", "risha_brain/link/link.py",
     "self.limits_ext_ok = self.limits_ext_reported == self.limits_ext_own", "self.limits_ext_ok = True",
     BD + "test_q22_a_spine_with_other_settings_gets_no_lease_and_no_motion"),
    ("M13", "Q22 body refuses every motion tool", BODY,
     "        if self.limits_mismatch:\n            # Q22", "        if False:\n            # Q22",
     BD + "test_q22_a_spine_with_other_settings_gets_no_lease_and_no_motion"),
    ("M14", "go refused while seated or tall (body)", BODY, "        if s0.posture != \"stand\":", "        if False:",
     BD + "test_go_is_refused_tall_in_plain_words_and_go_to_stands_first"),
    ("M15", "go: no turning reverse (body)", BODY, "        if distance_mm < 0 and round(turn_deg * 100) != 0:",
     "        if False:", BD + "test_go_back_only_as_a_retrace_of_what_was_driven"),
    ("M16", "go_to stands first", "risha_brain/tools/toolbox.py",
     "        if body.state.posture != \"stand\":          # revision C", "        if False:          # revision C",
     BD + "test_go_is_refused_tall_in_plain_words_and_go_to_stands_first"),
    ("M17", "slow pace fixed at half the level cap", BODY, "            return max(1, cap // self.SLOW_DIVISOR)",
     "            return max(1, m[\"wheel_speed_fwd_confirmed_mm_s\"] // self.SLOW_DIVISOR) if distance_mm > 0 else max(1, cap // self.SLOW_DIVISOR)",
     "tests/test_body.py::test_pace_slow_is_fixed_at_half_the_level_cap_and_half_the_yaw_rate"),
    ("M18", "side row has a spoken name", BODY,
     "            return \"edge of the surface beside me\" + (f\" on my {sides.pop()}\" if len(sides) == 1 else \"\")",
     "            return \"edge of the surface\"", BD + "test_the_side_row_has_a_spoken_name"),
    ("M19", "Q25 guest switch off by default", POL, "GUEST_HOUSE_CONTROLS_DEFAULT = False", "GUEST_HOUSE_CONTROLS_DEFAULT = True",
     PR),
    ("M20", "Q25 security devices owner-only", POL,
     "                if klass != \"comfort\":\n                    return Decision(\"deny\"",
     "                if klass not in (\"comfort\", \"security\"):\n                    return Decision(\"deny\"", PR),
    ("M21", "Q25 guests off unless the switch is on", POL,
     "                if not self.guest_house_allowed:\n", "                if False:\n", PR),
    ("M22", "Q26 spoken yes only for forget", SES, "            if ans is True and self._confirm_by != \"voice_ok\":",
     "            if False:", "tests/test_app_session.py::test_confirm_by_phone_and_a_spoken_yes_only_for_forget"),
    ("M23", "Q26 crown hold at least 1.0 s", POL, "CROWN_HOLD_MIN_S = 1.0 ", "CROWN_HOLD_MIN_S = 0.0 ",
     "tests/test_app_session.py"),
    ("M24", "Q17 money values refused", POL, "        if self.money_in_input(tool_input):", "        if False:", PR),
    ("M25", "Q17 owner table read-only", POL, "        if st.st_uid == os.geteuid():\n", "        if False:\n", PR),
    ("M26", "Q13 audit redacts outside tools", POL, "        if tool and not body_tool:", "        if False:", PR),
    ("M27", "Q13 undo never under 7 days", MEM, "        undo_days = max(float(undo_days), float(UNDO_DAYS_MIN))",
     "        undo_days = float(undo_days)", PR),
    ("M28", "Q15 developer tools always refused", POL,
     "            return Decision(\"deny\", \"shell and file tools are not part of everyday mode;",
     "            return Decision(\"allow\", \"shell and file tools are not part of everyday mode;", PR),
    ("M29", "Q18 camera only after a crown hold after the announcement", POL,
     "              and (hold_started if hold_started is not None else self.clock()) >= self._disclosed_at)",
     "              )", PR),
    ("M30", "Q18 shutter chime on a remote photo", "risha_brain/tools/toolbox.py",
     "                dev.speaker.sound(\"shutter\")", "                pass",
     "tests/test_policy.py"),
    ("M31", "Q31 guests may leave a message", "risha_brain/data/policy_defaults.json",
     "      \"mcp__memory__leave_message\",\n", "", PR),
    ("M32", "Q26 crown/phone asked, voice only for forget (policy)", POL,
     "            by = \"voice_ok\" if tool_name in SPOKEN_YES_ANSWERS else \"crown_or_phone\"",
     "            by = \"voice_ok\"", PR),
]


# the privacy entries name the one test that proves each rule
_P = "tests/test_revc_privacy.py::"
TEST_BY_ID = {
    "M19": _P + "test_q25_guest_switch_is_off_until_the_owner_answers",
    "M20": _P + "test_q25_guest_house_calls_follow_the_owner_table",
    "M21": _P + "test_q25_guest_house_calls_follow_the_owner_table",
    "M22": "tests/test_app_session.py",
    "M24": _P + "test_q17_money_fields_and_values_are_refused_whatever_the_table_says",
    "M25": _P + "test_q17_owner_table_writable_by_the_brain_is_refused",
    "M26": _P + "test_q13_audit_log_redacts_outside_tools_and_keeps_body_tools",
    "M27": _P + "test_q13_retention_defaults_and_tidy",
    "M28": _P + "test_q15_no_developer_switch",
    "M29": _P + "test_q18_camera_only_after_a_crown_hold_after_the_announcement",
    "M31": _P + "test_q31_guest_memory_calls",
    "M32": _P + "test_q26_confirm_by_follows_the_kind_of_call",
}
MUT = [(m[0], m[1], m[2], m[3], m[4], TEST_BY_ID.get(m[0], m[5])) for m in MUT]
_M14 = ("        if s0.posture != \"stand\":\n            return self._refused(\"ERR_POSTURE\", self._posture_refusal_text(\n"
        "                \"WHEEL_MOVE\"")
MUT = [(m[0], m[1], m[2], _M14, _M14.replace("if s0.posture != \"stand\":", "if False:"), m[5]) if m[0] == "M14" else m
       for m in MUT]

# Q19/Q23 (continuation 2): the brain plays a generated copy of persona/expressions.json
GEN, EXD, EXM = "scripts/gen_expressions.py", "risha_brain/data/expressions.json", "risha_brain/data/expression_map.json"
EX = "tests/test_revc_expressions.py::"
MUT += [
    ("M33", "Q19 rel offsets are measured from the rest pose", GEN,
     'value = changed[j] - rest[j] if mode == "rel" else changed[j]', "value = changed[j]",
     EX + "test_every_persona_pose_is_reached_by_the_brain_frames"),
    ("M34", "Q19 the brain file is the generated copy (a hand edit)", EXD,
     '"persona_state": "gesture:yes"', '"persona_state": "gesture:yes", "edited": true',
     EX + "test_brain_expressions_are_the_generated_copy_of_the_persona_file"),
    ("M35", "Q19 thinking is held by the reflex layer (played up to its hold)", EXM,
     '"thinking": "the reflex', '"thinking_off": "the reflex',
     EX + "test_brain_expressions_are_the_generated_copy_of_the_persona_file"),
    ("M36", "Q19 spoken cues play no sound", GEN, '    if s.startswith("voice"):\n        return None',
     '    if False:\n        return None', EX + "test_brain_expressions_are_the_generated_copy_of_the_persona_file"),
    ("M37", "Q19 a gesture lasts at most the express tool's 6 s", GEN, "    if total > max_ms:", "    if False:",
     EX + "test_the_generator_refuses_a_state_longer_than_the_express_tool_allows"),
]
if os.environ.get("ONLY"):
    MUT = [m for m in MUT if m[0] in os.environ["ONLY"].split(",")]

env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
print("| id | rule | file | test | result with the mutation |")
print("|---|---|---|---|---|")
bad = 0
for mid, rule, f, old, new, test in MUT:
    p = B / f
    orig = p.read_text(encoding="utf-8")
    n = orig.count(old)
    if n != 1:
        print(f"| {mid} | {rule} | {f} | {test} | ANCHOR FOUND {n} TIMES |")
        bad += 1
        continue
    p.write_text(orig.replace(old, new), encoding="utf-8")
    try:
        r = subprocess.run(["nice", "-n", "19", sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test],
                           cwd=B, env=env, capture_output=True, text=True, timeout=900)
    finally:
        p.write_text(orig, encoding="utf-8")
    last = [ln for ln in r.stdout.splitlines() if " passed" in ln or " failed" in ln or " error" in ln]
    failed = [ln.split(" - ")[0].replace("FAILED ", "") for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
    verdict = ("caught: " + (failed[0] if failed else "") + " (" + (last[-1] if last else "?") + ")") if r.returncode else \
        "NOT CAUGHT (" + (last[-1] if last else "?") + ")"
    bad += r.returncode == 0
    print(f"| {mid} | {rule} | `{f}` | `{test}` | {verdict} |", flush=True)
print(f"\n{len(MUT)} mutations, {len(MUT) - bad} caught, {bad} not caught or not applied")
