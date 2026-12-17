"""One mutation per new refusal and privacy rule: apply it to a copy of brain/, run the named test, expect a
failure, restore. Usage: python3 mutations.py <copy of robot/>/brain > mutations.log
The brain/ folder must sit in a copy of the whole robot/ tree (its tests read ../protocol/limits.json and
../design/spec.json); a brain/ folder on its own gives collection errors, which are reported, never counted."""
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
# CHECK-MIND fix round 1 (M2, M3, M4): one test per rule the independent check found unguarded
MUT += [
    ("M38", "wheel hold during hip moves (check V01)", VM,
     "        if self.rsit is not None and self.rsit.phase == \"hips\":\n            return True\n        pm = self._owner(6)",
     "        return False\n        pm = self._owner(6)", M + "test_wheel_hold_during_every_hip_move_posture_and_reflex_sit"),
    ("M39", "wheel hold during the reflex sit's hip move", VM,
     "        if self.rsit is not None and self.rsit.phase == \"hips\":\n            return True\n        pm = self._owner(6)",
     "        pm = self._owner(6)", M + "test_wheel_hold_during_every_hip_move_posture_and_reflex_sit"),
    ("M40", "back-off decided only standing, layer 1 (check V10)", VM,
     "        if self.posture != PO[\"STAND\"]:\n            return 0\n        if moving:",
     "        if self.posture not in (PO[\"STAND\"], PO[\"TALL\"]):\n            return 0\n        if moving:",
     M + "test_no_backoff_in_tall_layer_1_the_decision"),
    ("M41", "TALL back-off figure, layer 2", VM, "             PO[\"TALL\"]: self.R[\"backoff_tall_mm\"]}.get(self.posture, 0)",
     "             PO[\"TALL\"]: self.R[\"backoff_stand_mm\"]}.get(self.posture, 0)", M + "test_no_backoff_in_tall_layer_2_the_figure"),
    ("M42", "sit-done bound, no progress 500 ms (check V11)", VM,
     "self.now - rs.prog_t >= self.R[\"sit_no_progress_ms\"]", "self.now - rs.prog_t >= 100 * self.R[\"sit_no_progress_ms\"]",
     M + "test_sit_done_bound_ends_a_sit_whose_hips_stop_progressing"),
    ("M43", "back-off in reverse only inside the retrace allowance (check V13)", VM,
     "        if allow > 0:\n            return float(min(v, allow))", "        if allow > 0:\n            return float(v)",
     M + "test_edge_backoff_in_reverse_stays_inside_the_retrace_allowance"),
    ("M44", "Q13 the app applies audit_retention_days (check B17)", SES,
     "        self.policy.audit.retention_days = float(d.get(\"audit_retention_days\", AUDIT_RETENTION_DAYS))\n", "",
     PR + "test_q13_the_app_applies_its_audit_figure_before_the_first_tidy"),
    ("M45", "Q13 the app sets the figure before the first tidy", SES,
     "        self.policy.audit.retention_days = float(d.get(\"audit_retention_days\", AUDIT_RETENTION_DAYS))\n"
     "        if self.policy.audit.path is None:\n",
     "        if self.policy.audit.path is None:\n            self.policy.audit.retention_days = 90.0\n",
     PR + "test_q13_the_app_applies_its_audit_figure_before_the_first_tidy"),
    ("M46", "Q13 AuditLog default is the app figure (was 90 days)", POL,
     "keep: int = 3, retention_days: float = AUDIT_RETENTION_DAYS):", "keep: int = 3, retention_days: float = 90.0):",
     PR + "test_q13_audit_log_default_is_the_app_figure"),
    ("M47", "Q13 the owner-mode stdio server tidies its audit log at start", "risha_brain/mcp_stdio.py",
     "                try:\n                    audit.tidy()\n", "                try:\n                    pass\n",
     "tests/test_app_mcp_stdio.py::test_stdio_server_tidies_its_audit_log_to_the_app_figure"),
    # CHECK-MIND round 2 (M103): each layer of "no back-off toward a row that has no floor", and the whole chain
    ("M48", "the edge reflex asks edge_backoff_dir (inline decision, no posture check; check N06)", VM,
     "d = self.edge_backoff_dir(self.v_c != 0.0 or self.d_c != 0.0, rising, now_rows)",
     "d = (-1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) and not now_rows & ROW_STERN else 0) "
     "if (self.v_c != 0.0 or self.d_c != 0.0) else (1 if now_rows == ROW_STERN else 0)",
     M + "test_no_backoff_in_tall_layer_1_the_decision"),
    ("M49", "no reverse back-off with the stern row off, layer 1 (check N07)", VM,
     "            return -1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) and not now_rows & ROW_STERN else 0",
     "            return -1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) else 0",
     M + "test_no_backoff_toward_a_row_with_no_floor_layer_1_whole_chain"),
    ("M50", "no forward back-off with the bow or side row off, layer 1", VM,
     "        if now_rows == ROW_STERN:\n            return 1", "        if now_rows & ROW_STERN:\n            return 1",
     M + "test_no_backoff_toward_a_row_with_no_floor_layer_1_whole_chain"),
    ("M51", "reverse back-off stops when the stern row trips, layer 2", VM,
     "trig, other = (ROW_BOW | ROW_SIDE, ROW_STERN) if rs.backoff_dir < 0 else (ROW_STERN, ROW_BOW | ROW_SIDE)",
     "trig, other = (ROW_BOW | ROW_SIDE, 0) if rs.backoff_dir < 0 else (ROW_STERN, ROW_BOW | ROW_SIDE)",
     M + "test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2"),
    ("M52", "forward back-off stops when the bow or side row trips, layer 2", VM,
     "trig, other = (ROW_BOW | ROW_SIDE, ROW_STERN) if rs.backoff_dir < 0 else (ROW_STERN, ROW_BOW | ROW_SIDE)",
     "trig, other = (ROW_BOW | ROW_SIDE, ROW_STERN) if rs.backoff_dir < 0 else (ROW_STERN, 0)",
     M + "test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2"),
    # CHECK-MIND round 2 (M104): the retention figures at start and once a day while running
    ("M53", "M104 the app's lag watch applies the retention figures", SES,
     "            try:\n                self.retention_tidy_if_due()\n", "            try:\n                pass\n",
     PR + "test_m104_the_app_applies_the_retention_figures_once_a_day_while_running"),
    ("M54", "M104 the stdio server starts its retention loop", "risha_brain/mcp_stdio.py",
     "                self._tidy_task = asyncio.create_task(self._retention_loop(audit))\n", "",
     "tests/test_app_mcp_stdio.py::test_stdio_server_tidies_its_audit_log_once_a_day_while_running"),
    ("M55", "M104 AuditLog.tidy_if_due is due after a day", POL,
     "        if self._clock() - self.tidied_at < period_s:\n            return None",
     "        if True:\n            return None",
     PR + "test_m104_audit_log_tidies_once_a_day_on_its_own_clock"),
    ("M56", "M104 the app's daily tidy includes the audit log", SES,
     "        if self.policy.audit.path is not None:\n            try:\n                self.policy.audit.tidy()",
     "        if False:\n            try:\n                self.policy.audit.tidy()",
     PR + "test_m104_the_app_applies_the_retention_figures_once_a_day_while_running"),
    ("M57", "M104 the app's daily tidy includes the journal and messages", SES,
     "        try:\n            self._memory_tidy()\n        except (OSError, ValueError):           # CHECK-MIND M201: as at start\n"
     "            log.exception(\"memory tidy failed\")\n        if self.policy.audit.path",
     "        if self.policy.audit.path",
     PR + "test_m104_the_app_applies_the_retention_figures_once_a_day_while_running"),
    ("M58", "M104 the app's check is once a day (not every 100 days)", SES,
     "        if self.clock() - self._tidied_at < period_s:\n            return False",
     "        if self.clock() - self._tidied_at < 100 * period_s:\n            return False",
     PR + "test_m104_the_app_applies_the_retention_figures_once_a_day_while_running"),
    # CHECK-MIND round 3 (M202): the forward back-off's stop on the side row, alone
    ("M59", "forward back-off stops when a side sensor trips, layer 2 (check R08)", VM,
     "trig, other = (ROW_BOW | ROW_SIDE, ROW_STERN) if rs.backoff_dir < 0 else (ROW_STERN, ROW_BOW | ROW_SIDE)",
     "trig, other = (ROW_BOW | ROW_SIDE, ROW_STERN) if rs.backoff_dir < 0 else (ROW_STERN, ROW_BOW)",
     M + "test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2"),
    # CHECK-MIND round 3 (M203): the app's daily tidy runs once a day, not on every loop period
    ("M60", "M203 the app's daily tidy records when it ran (check R09)", SES,
     "            return False\n        self._tidied_at = self.clock()\n", "            return False\n",
     PR + "test_m104_the_app_applies_the_retention_figures_once_a_day_while_running"),
    # CHECK-MIND round 3 (M201): a torn audit line, and a tidy that raises, never stop the brain
    ("M61", "M201 AuditLog.tidy decodes line by line (a torn UTF-8 line goes)", POL,
     "            for raw in p.read_bytes().splitlines():\n                try:\n                    line = raw.decode(\"utf-8\")\n",
     "            for line in p.read_text(encoding=\"utf-8\").splitlines():\n                try:\n",
     PR + "test_m201_audit_tidy_drops_a_torn_last_line_and_keeps_the_rest"),
    ("M62", "M201 the app starts when the audit tidy raises ValueError", SES,
     "            except (OSError, ValueError):       # CHECK-MIND M201: a bad file never stops the app from starting",
     "            except OSError:",
     PR + "test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy"),
    ("M63", "M201 the daily tidy survives an audit tidy that raises ValueError", SES,
     "            except (OSError, ValueError):       # CHECK-MIND M201: a torn line never ends the lag watch",
     "            except OSError:",
     PR + "test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy"),
    ("M64", "M201 a memory tidy error does not skip the daily audit tidy", SES,
     "        except (OSError, ValueError):           # CHECK-MIND M201: as at start", "        except OSError:",
     PR + "test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy"),
    ("M65", "M201 the lag watch outlives any tidy error", SES,
     "            except Exception:  # noqa: BLE001 - CHECK-MIND M201: the stall report outlives any tidy fault",
     "            except OSError:",
     PR + "test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy"),
    ("M66", "M201 start() survives a memory tidy that raises ValueError", SES,
     "        except (OSError, ValueError):           # CHECK-MIND M201\n", "        except OSError:\n",
     "tests/test_app_session.py::test_m201_app_start_survives_a_tidy_that_raises_value_error"),
    ("M67", "M201 the stdio server starts when its audit tidy raises ValueError", "risha_brain/mcp_stdio.py",
     "                except (OSError, ValueError):   # CHECK-MIND M201: a bad file never stops the server's start",
     "                except OSError:",
     "tests/test_app_mcp_stdio.py::test_stdio_server_survives_a_tidy_that_raises_value_error"),
    ("M68", "M201 the stdio retention loop survives a tidy that raises ValueError", "risha_brain/mcp_stdio.py",
     "            except (OSError, ValueError):       # CHECK-MIND M201: nor ends its daily tidy", "            except OSError:",
     "tests/test_app_mcp_stdio.py::test_stdio_server_survives_a_tidy_that_raises_value_error"),
    # CHECK-MIND round 4 (M301 and the same fault class, T1b, M302, M303, M304, the heartbeat helper)
    ("M69", "T1b a line with a bad byte is dropped, never kept with a replacement character", POL,
     "            out.append(raw.decode(\"utf-8\"))\n", "            out.append(raw.decode(\"utf-8\", errors=\"replace\"))\n",
     PR + "test_t1b_a_bad_byte_inside_a_line_drops_the_line_even_when_its_json_would_parse"),
    ("M70", "M301 recall reads the book line by line (a torn line goes)", MEM,
     "            for line in read_lines(p):\n", "            for line in p.read_text(encoding=\"utf-8\").splitlines():\n",
     PR + "test_m301_every_memory_read_drops_a_torn_line_and_keeps_the_rest"),
    ("M71", "M301 forget and forget_me find notes line by line", MEM,
     "            for ln in read_lines(p):\n                if ln.startswith(\"- \") and pat.search",
     "            for ln in p.read_text(encoding=\"utf-8\").splitlines():\n                if ln.startswith(\"- \") and pat.search",
     PR + "test_m301_every_memory_read_drops_a_torn_line_and_keeps_the_rest"),
    ("M72", "M301 take_messages reads the message days line by line", MEM,
     "            for ln in read_lines(p):           # a line that does not decode is dropped (round 4, M301)",
     "            for ln in p.read_text(encoding=\"utf-8\").splitlines():",
     PR + "test_m301_every_memory_read_drops_a_torn_line_and_keeps_the_rest"),
    ("M73", "M301 the prompt excerpt reads the book line by line", MEM,
     "notes = [ln[2:] for ln in read_lines(p) if", "notes = [ln[2:] for ln in p.read_text(encoding=\"utf-8\").splitlines() if",
     PR + "test_m301_every_memory_read_drops_a_torn_line_and_keeps_the_rest"),
    ("M74", "M301 forget's rewrite reads the file line by line", MEM,
     "            old = read_lines(p)                # a line that does not decode is dropped here (rule T1b)",
     "            old = p.read_text(encoding=\"utf-8\").splitlines()",
     PR + "test_m301_forget_rewrites_a_file_with_a_torn_line_without_a_tidy_first"),
    ("M75", "M301 a message delivery error never takes the answer from heard words", SES,
     "        except (OSError, ValueError):   # CHECK-MIND M301", "        except OSError:   # CHECK-MIND M301",
     PR + "test_m301_a_message_delivery_error_never_takes_the_answer_away"),
    ("M76", "round 4: an append first ends a torn last line", POL,
     "        if size and os.pread(fd, 1, size - 1) != b\"\\n\":", "        if False:",
     PR + "test_m301_a_note_written_after_a_torn_line_is_not_lost_with_it"),
    ("M77", "round 4: forget writes the file whole, then renames it", MEM,
     "            _atomic_write(p, \"\".join(x + \"\\n\" for x in keep))\n        return removed",
     "            with _private_open(p, \"w\") as f:\n                f.write(\"\".join(x + \"\\n\" for x in keep))\n        return removed",
     PR + "test_m301_a_rewrite_cut_by_a_power_cut_leaves_the_old_notes"),
    ("M78", "round 4: take_messages writes the message day whole, then renames it", MEM,
     "                _atomic_write(p, \"\".join(x + \"\\n\" for x in keep))\n        return out",
     "                with _private_open(p, \"w\") as f:\n                    f.write(\"\".join(x + \"\\n\" for x in keep))\n        return out",
     PR + "test_m301_a_rewrite_cut_by_a_power_cut_leaves_the_old_notes"),
    ("M79", "same class: a torn SKILL.md leaves that skill out, the brain starts", "risha_brain/app/persona.py",
     "            except (OSError, ValueError):\n                # CHECK-MIND round 4", "            except OSError:\n                # CHECK-MIND round 4",
     PR + "test_round4_a_torn_skill_file_never_stops_the_brain"),
    ("M80", "same class: the skill tool answers a plain error for a damaged SKILL.md", "risha_brain/app/persona.py",
     "    except (OSError, ValueError):                 # round 4", "    except OSError:                 # round 4",
     PR + "test_round4_a_torn_skill_file_never_stops_the_brain"),
    ("M81", "same class: a cut places file leaves no places, the body starts", "risha_brain/body/devices.py",
     "            except (OSError, ValueError):\n                self._places = {}", "            except OSError:\n                self._places = {}",
     PR + "test_round4_a_cut_places_file_never_stops_the_body"),
    ("M82", "same class: the places file is written whole, then renamed", "risha_brain/body/devices.py",
     "            _atomic_write(self.path, json.dumps(self._places, indent=1), mode=0o644)",
     "            self.path.write_text(json.dumps(self._places, indent=1), encoding=\"utf-8\")",
     PR + "test_round4_a_cut_places_file_never_stops_the_body"),
    ("M83", "same class: install_skill writes SKILL.md whole and last", "risha_brain/app/skills.py",
     "    _atomic_write(folder / \"SKILL.md\", f\"---\\nname: {name}\\ndescription: {json.dumps(desc, ensure_ascii=False)}\\n\"\n"
     "                                       f\"---\\n\\n{body}\\n\", mode=0o644)",
     "    (folder / \"SKILL.md\").write_text(f\"---\\nname: {name}\\ndescription: {json.dumps(desc, ensure_ascii=False)}\\n\"\n"
     "                                       f\"---\\n\\n{body}\\n\", encoding=\"utf-8\")",
     PR + "test_round4_install_skill_leaves_no_half_written_skill"),
    ("M84", "M302 a failed daily tidy waits a day like a good one (checker's S07)", SES,
     "                log.exception(\"audit tidy failed\")\n        return True",
     "                log.exception(\"audit tidy failed\")\n                self._tidied_at = float(\"-inf\")\n        return True",
     PR + "test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy"),
    ("M85", "M303 the stdio server tidies once a day, not every hour (checker's S08)", "risha_brain/mcp_stdio.py",
     "                audit.tidy_if_due()\n", "                audit.tidy()\n",
     "tests/test_app_mcp_stdio.py::test_stdio_server_tidies_its_audit_log_once_a_day_while_running"),
    ("M86", "M304 the virtual reflex clears the observer at each new trip (checker's S12)", VM,
     "                    self.edge_dir_last = 0       # a new trip; start_reflex_sit records what it is given (M204)\n", "",
     M + "test_m304_the_edge_observer_after_a_second_trip"),
    ("M87", "M304 the virtual observer is recorded before the early return while held", VM,
     "        if self.inh_held:\n            if not lower_only:\n                self.sit_pending = True\n            return\n",
     "        if self.inh_held:\n            if not lower_only:\n                self.sit_pending = True\n            self.edge_dir_last = 0\n            return\n",
     M + "test_m304_the_edge_observer_after_a_second_trip"),
    ("M88", "heartbeat helper: the loop's check-in is written under the device lock", "risha_brain/link/link.py",
     "        with self._dev_lock():\n            struct.pack_into(\"<d\", self._shm, H.OFF_BEAT, time.monotonic())\n\n",
     "        struct.pack_into(\"<d\", self._shm, H.OFF_BEAT, time.monotonic())\n\n",
     "tests/test_fix_leftovers.py::test_round4_the_loop_checks_in_under_the_device_lock"),
    ("M89", "heartbeat helper: the check-in time is read under the lock (round 3 code: read before it)",
     "risha_brain/link/hb_helper.py",
     "        w0 = time.monotonic()\n        with lock:\n",
     "        beat_seen = struct.unpack_from(\"<d\", mm, OFF_BEAT)[0]\n        w0 = time.monotonic()\n        with lock:\n",
     "tests/test_fix_leftovers.py::test_round4_the_helper_never_stops_on_a_check_in_time_caught_mid_write",
     ("            beat = struct.unpack_from(\"<d\", mm, OFF_BEAT)[0]\n            now = time.monotonic()\n",
      "            beat = beat_seen\n            now = time.monotonic()\n")),
    # round 4.1 (the re-check's findings M401 to M406; its mutations A02, H04, T01, T03 that had survived)
    ("M90", "M404 the app's owner notice ends a torn last line first (re-check A02)", SES,
     "            fd = open_append(p)                  # round 4", "            fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)  # round 4",
     PR + "test_m404_the_apps_owner_notice_ends_a_torn_line_first"),
    ("M91", "M403 the helper measures the silence after its wait for the lock (re-check H04)", "risha_brain/link/hb_helper.py",
     "            beat = struct.unpack_from(\"<d\", mm, OFF_BEAT)[0]\n            now = time.monotonic()\n",
     "            beat = struct.unpack_from(\"<d\", mm, OFF_BEAT)[0]\n",
     "tests/test_fix_leftovers.py::test_m403_the_helper_measures_the_silence_after_its_wait_for_the_lock"),
    ("M92", "M402 a failed memory tidy also waits a day (re-check T01)", SES,
     "        self._tidied_at = self.clock()\n        try:\n            self._memory_tidy()\n        except (OSError, ValueError):           # CHECK-MIND M201: as at start\n",
     "        try:\n            self._memory_tidy()\n            self._tidied_at = self.clock()\n        except (OSError, ValueError):           # CHECK-MIND M201: as at start\n",
     PR + "test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy"),
    ("M93", "M402 the stdio server tidies once a day, not once an hour (re-check T03)", "risha_brain/mcp_stdio.py",
     "                audit.tidy_if_due()\n", "                audit.tidy_if_due(3600.0)\n",
     "tests/test_app_mcp_stdio.py::test_stdio_server_tidies_its_audit_log_once_a_day_while_running"),
    ("M94", "M401 the memory tidy cleans power-cut leftovers", MEM,
     "        self.clean_power_cut_leftovers()\n", "",
     PR + "test_m401_temp_files_a_power_cut_left_are_deleted_by_the_tidy"),
    ("M95", "M401 leftover temp files are deleted", POL, "            p.unlink()\n            gone += 1", "            gone += 0",
     PR + "test_m401_the_audit_tidy_deletes_temp_files_left_in_the_state_folder"),
    ("M96", "M401 a file with a torn line is rewritten without it", POL,
     "    _atomic_write(path, \"\".join(x + \"\\n\" for x in good))\n    return len(raws) - len(good)", "    return 0",
     PR + "test_m401_a_guests_torn_note_is_gone_after_the_tidy_at_start"),
    ("M97", "M401 the audit tidy deletes leftovers in the state folder", POL,
     "        remove_leftover_temps(self.path.parent)\n", "",
     PR + "test_m401_the_audit_tidy_deletes_temp_files_left_in_the_state_folder"),
    ("M98", "M401 a fresh temp file of a live process (a rewrite under way) is left alone", POL,
     "            if not (now - st.st_mtime > LEFTOVER_TMP_AGE_S or st.st_mtime < boot\n                    or not _pid_running(int(m.group(1)))):\n                continue\n", "",
     PR + "test_m401_temp_files_a_power_cut_left_are_deleted_by_the_tidy"),
    ("M99", "M401 an old temp file goes even when its process id is alive again", POL,
     "now - st.st_mtime > LEFTOVER_TMP_AGE_S or st.st_mtime < boot", "False or st.st_mtime < boot",
     PR + "test_m401_temp_files_a_power_cut_left_are_deleted_by_the_tidy"),
    ("M104", "M401 a temp file written before this computer started is a leftover (its process id may be alive again)", POL,
     " or st.st_mtime < boot\n", "\n",
     PR + "test_m401_a_temp_file_from_before_the_restart_goes_even_if_its_process_id_is_reused"),
    ("M100", "M401 the scrub reaches the journal, message and undo days", MEM,
     "[f for d in folders[1:] for f in sorted(d.glob(\"*.md\"))]", "[]",
     PR + "test_m401_a_guests_torn_note_is_gone_after_the_tidy_at_start"),
    ("M101", "M401 temp files in the journal, message and undo folders go too", MEM,
     "        for d in folders:\n            out[\"temps\"] += remove_leftover_temps(d)",
     "        out[\"temps\"] += remove_leftover_temps(self.root)",
     PR + "test_m401_temp_files_a_power_cut_left_are_deleted_by_the_tidy"),
    ("M102", "M406 a folder without SKILL.md does not block the name", "risha_brain/app/skills.py",
     "    if folder.exists() and (folder / \"SKILL.md\").exists():", "    if folder.exists():",
     PR + "test_m406_a_skill_folder_a_power_cut_left_without_skill_md_does_not_block_the_name"),
    ("M103", "M406 the cut install's old clips are removed", "risha_brain/app/skills.py",
     "                old.unlink()\n        for old in folder.glob", "                pass\n        for old in folder.glob",
     PR + "test_m406_a_skill_folder_a_power_cut_left_without_skill_md_does_not_block_the_name"),
]
if os.environ.get("ONLY"):
    MUT = [m for m in MUT if m[0] in os.environ["ONLY"].split(",")]

env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
print("| id | rule | file | test | result with the mutation |")
print("|---|---|---|---|---|")
bad = 0
for mid, rule, f, old, new, test, *more in MUT:
    p = B / f
    orig = p.read_text(encoding="utf-8")
    n = orig.count(old)
    mutated = orig.replace(old, new)
    for o2, n2 in more:                # a second edit in the same file (round 4, M89)
        n = min(n, 1 if mutated.count(o2) == 1 else 0)
        mutated = mutated.replace(o2, n2)
    if n != 1:
        print(f"| {mid} | {rule} | {f} | {test} | ANCHOR FOUND {n} TIMES |")
        bad += 1
        continue
    p.write_text(mutated, encoding="utf-8")
    try:
        r = subprocess.run(["nice", "-n", "19", sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test],
                           cwd=B, env=env, capture_output=True, text=True, timeout=900)
    finally:
        p.write_text(orig, encoding="utf-8")
    last = [ln for ln in r.stdout.splitlines() if " passed" in ln or " failed" in ln or " error" in ln]
    failed = [ln.split(" - ")[0].replace("FAILED ", "") for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
    # only a failing test is a catch; a collection error (e.g. a brain/ copy without the robot/ tree around it, so
    # protocol/limits.json is missing) is reported as such and counted as not caught (CHECK-MIND fix round 1)
    if failed:
        verdict = "caught: " + failed[0] + " (" + (last[-1] if last else "?") + ")"
    else:
        verdict = ("ERROR, NOT A CATCH (" if r.returncode else "NOT CAUGHT (") + (last[-1] if last else "?") + ")"
        bad += 1
    print(f"| {mid} | {rule} | `{f}` | `{test}` | {verdict} |", flush=True)
print(f"\n{len(MUT)} mutations, {len(MUT) - bad} caught, {bad} not caught or not applied")
