# Protocol 2.0 (design revision B): change checklist for firmware and brain builders

Every change from protocol 1.0 to 2.0, with where it is written, the old value, the new value and how
to check it. "Section" means a section of `PROTOCOL.md`. "Vector" means an entry of `vectors.json`.
Nothing here has been run on hardware. Work down the list; tick each row when your code and its test
both match.

Why 2.0 and not 1.1 (section 5.1): STATE and STATUS payloads changed size; `limits_crc32` now covers
more bytes and BOOTING changed bit; and a revision B brain must never drive a revision A spine (no
envelope check, no slope rule, faster yaw and speed caps). Different major versions refuse each other
with ERR_VERSION, so a mixed pair cannot run.

## 1. Version and link

| # | Section | Old | New | How to test |
|---|---|---|---|---|
| V1 | 5.1, `messages.json` `protocol` | 1.0 | 2.0 | Vector `hello_v2_0` (wire `04 01 01 02 03 26 A3 00`) |
| V2 | 5.2 | A 1.x HELLO was accepted | A 1.x HELLO gets HELLO_ACK ERR_VERSION, link stays down | Vectors `hello_v1_0_old_brain`, `hello_ack_err_version_old_brain` |
| V3 | 3.6 | Worked example HELLO 1.0, CRC 0xF675 | HELLO 2.0, CRC 0xA326 | `tests/test_docs.py` |
| V4 | 5.2, 19 (I-8) | Retry HELLO every 250 ms "until HELLO_ACK" | Also retry while getting ACK ERR_STATE (BOOT) | Vector `ack_err_state_in_boot`; scenario `scn_i8_hello_during_boot` |
| V5 | 18 item 3, `link.host_boot_ms` | Boot length not fixed | Host build: TCP accepted at once, BOOT for exactly 300 ms | Scenario `scn_i8_hello_during_boot` |
| V6 | 11.1, `link.heartbeat_gap_max_ms` | "under 80 ms" in prose only | Constant 80 ms in `limits.json` and `messages.json` constants | `tests/test_docs.py` quoted-limit check |
| V7 | 6.3 | Four queries always executed afresh | Five: GET_SAFETY_LIMITS added | Send GET_SAFETY_LIMITS twice with the same `seq`: two answers built afresh |

## 2. Messages and fields

| # | Message | Old | New | How to test |
|---|---|---|---|---|
| M1 | GET_SAFETY_LIMITS | did not exist | id 0x06, brain to spine, no payload, needs no link, retried, answered with SAFETY_LIMITS | Vectors `get_safety_limits`, `seq0_get_safety_limits`, `seq255_get_safety_limits` |
| M2 | SAFETY_LIMITS | did not exist | id 0x85, spine to brain, 112 bytes, the 43 fields of `limits.json` `safety` in order (the five pose fields are arrays of five i16) | Vectors `safety_limits`, `min_safety_limits`, `max_safety_limits`; `ref_codec.safety_limits_fields` |
| M3 | STATE `inhibit` | u16, payload 47 bytes | u32, range 0 to 131071, payload 49 bytes | Vectors `state_*`, `min_state`, `max_state`, `state_slope_sitting` |
| M4 | STATUS `inhibit` | u16, payload 48 bytes | u32, range 0 to 131071, payload 50 bytes | Vectors `status_*`, `status_boot` (inhibit 0x10000) |
| M5 | POSTURE `pose` | range 0 to 3 | 0, 1, 2, 3, 6, 7; 4 and 5 refused with ERR_RANGE detail 1; 8 refused | Vectors `posture_preen_left`, `posture_preen_right`, `range_posture_pose_5`, `range_posture_pose_8` |
| M6 | STATE, STATUS `posture` | range 0 to 5 | 0 to 7 (PREEN_LEFT 6, PREEN_RIGHT 7) | Vector `posture_preen_left_seq` and `max_state` |
| M7 | WHEEL_MOVE `speed_mm_s` | 1 to 350 | 1 to 250 | Vectors `range_wheel_move_speed_over_confirmed_cap` (251 refused), `max_wheel_move` |
| M8 | WHEEL_MOVE `yaw_rate_dps` | 1 to 90 | 1 to 65 | Vector `range_wheel_move_yaw_over_cap` (66 refused) |
| M9 | WHEEL_VELOCITY `v_mm_s` | -100 to 350 | -50 to 250 | Vectors `range_wheel_velocity_reverse_too_fast`, `min_wheel_velocity`, `max_wheel_velocity` |
| M10 | WHEEL_VELOCITY `yaw_rate_cdps` | -9000 to 9000 | -6500 to 6500 | Vector `range_wheel_velocity_yaw_over_cap` |
| M11 | ACK, HELLO_ACK `result` | range 0 to 30 | 0 to 31 | Vector `max_ack`, `max_hello_ack` |
| M12 | EVENT `reason`, STATUS `last_reflex` | range 0 to 21 | 0 to 23 | Vector `max_event`, `max_status` |
| M13 | `limits_crc32` in HELLO_ACK | over 196 bytes (8 JOINT_LIMITS + MOTION_LIMITS) | over 308 bytes (+ SAFETY_LIMITS, 112 bytes) | Vector `hello_ack_glide` (0xCC2DDD83); `tests/test_revb.py::test_limits_crc_covers_the_safety_block` |

## 3. Codes, enums and bit fields

| # | Table | Old | New | How to test |
|---|---|---|---|---|
| C1 | `result` | up to 0x1E | add 0x1F ERR_OUT_OF_ENVELOPE (detail = `envelope_violation` bits) | Vectors `ack_err_out_of_envelope_n2` (detail 2), `ack_err_out_of_envelope_current_outside` (detail 256) |
| C2 | `reason` | up to 21 | add 22 SLOPE, 23 OUT_OF_ENVELOPE | Vectors `event_reflex_slope`, `event_motion_end_out_of_envelope` |
| C3 | `posture` | 0 to 5 | add 6 PREEN_LEFT, 7 PREEN_RIGHT | M6 |
| C4 | `pose` | SIT, STAND, TALL, TUCK (0 to 3) | add PREEN_LEFT 6, PREEN_RIGHT 7 (same numbers as `posture`) | M5 |
| C5 | `inhibit` bit 15 | BOOTING | SLOPE | Vector `ack_err_inhibit_slope` (detail 0x8000) |
| C6 | `inhibit` bit 16 | did not exist | BOOTING | Vector `status_boot` |
| C7 | `envelope_violation` (new bit field) | did not exist | 0 N1_RANGE, 1 N2_RANGE, 2 N1_N2_SUM, 3 H1_RANGE, 4 H2_LOW, 5 H2_HIGH, 6 H3_RANGE, 8 CURRENT_OUTSIDE | All `envelope` vectors |

## 4. Limits (`limits.json`; every number from `design/spec.json` revision B)

| # | Key | Old | New | How to test |
|---|---|---|---|---|
| L1 | `motion.wheel_speed_fwd_confirmed_mm_s` | 350 | 250 | `tests/test_generators.py::test_motion_limits_match_spec`; vector `motion_limits` |
| L2 | `motion.wheel_speed_rev_mm_s` | 100 | 50 | same |
| L3 | `motion.yaw_rate_dps` (and every `wheel_modes.*.yaw_rate_dps`) | 90 | 65 | same |
| L4 | `motion.cliff_trigger_dmm` | 440, 684, 901, 440, 418, 398 | 440, 684, 882, 440, 418, 400 | same |
| L5 | `joints[N1]` hard max / soft max / rest | 85.00 / 83.00 / -15.00 deg | 75.00 / 73.00 / -13.30 deg | `test_joint_limits_match_spec`; vector `joint_limits_n1_glide` |
| L6 | `joints[N2]` hard max / soft max / rest | 120.00 / 118.00 / 30.00 deg | 90.00 / 88.00 / 25.30 deg | vector `joint_limits_n2_glide` |
| L7 | `joints[H2]` hard / soft range | -45 to 40 / -43 to 38 deg | -30 to 35 / -28 to 33 deg | vector `joint_limits_h2_glide` |
| L8 | `joints[H3]` hard / soft range | -30 to 30 / -28 to 28 deg | -20 to 20 / -18 to 18 deg | vector `joint_limits_h3_glide` |
| L9 | `joints[HL, HR]` hard min / soft min / speed cap | -20 / -18 deg / 90 deg/s | -14 / -12 deg / 60 deg/s | vectors `joint_limits_hl_glide`, `joint_limits_hr_glide` |
| L10 | `poses.hips.spec_tall_cdeg` | 3500 (clamped to 3300) | 3300 (no clamp, no inconsistency) | `test_link_rates_and_bodies` |
| L11 | `poses.body_pitch_cdeg` stand / tall | 700 / 1330 | 701 / 1276 | same; section 13.2 R13 |
| L12 | `poses.neck_rest_cdeg` | -1500, 3000, 0, 0, 0, 0 | -1330, 2530, 0, 0, 0, 0 | vector `joint_move_neck_rest` |
| L13 | `poses.tuck_cdeg` | -4800, -4300, 14800, 0, 0, 0 | -4000, -2000, 14800, -2000, 0, 0 | `test_revb.py::test_named_poses_come_from_the_spec` |
| L14 | `poses.knock_cdeg` | 8300, 4500, 0, -4000, 0, 0 | 7200, 5200, 0, 3200, 0, 0 | same |
| L15 | `poses.knock_lift_cdeg` | 1500 | removed (no N2 lift; SPEC_ISSUES B-1) | same |
| L16 | `poses.preen_left_cdeg`, `preen_right_cdeg` | did not exist | -1600, -4300, +/-12000, -2800, 0, 0 | same |
| L17 | `reflex.hip_pose_rate_cdps`, `hip_reflex_sit_dps`, `sit_stand_ms`, `knock_surface_min_mm` | in `reflex` | moved to `safety` (same values 2950, 45, 800, 150) | `test_reflex_sit_fits_the_brain_lost_deadline` |
| L18 | `reflex.knock_tap_period_ms` | 400 | removed (the profile is now speed-based, section 8.7) | - |
| L19 | `reflex.worst_case_reflex_sit_ms` | 1133 | 1283 (includes the 200 ms to MOTOR_ENABLE low; I-2) | same; spec `sit_budget_ms.total` |
| L20 | `reflex.worst_case_reflex_sit_hips_ms` | did not exist | 1083 | same |
| L21 | `link.host_boot_ms`, `link.heartbeat_gap_max_ms` | did not exist | 300, 80 | V5, V6 |
| L22 | `safety` (new block, 43 keys; on the wire as SAFETY_LIMITS) | did not exist | envelope (13 keys), hip rates (3), cliff timing (4), floor confirmation (5), slope (3), planned-stop ramp (1), knock (8), poses rest, tuck, preen_left, preen_right, knock (5 x 5 values) | `test_revb.py::test_envelope_numbers_come_from_the_spec`, `test_other_rev_b_limits_come_from_the_spec`, `test_safety_limits_list_matches_the_message` |
| L23 | `identity_chip` (new block) | did not exist | layout of section 17.1 | `test_revb.py::test_identity_vectors` |
| L24 | `envelope_check` (new block) | did not exist | the expressive poses inside (11) and outside (tuck, preen_left, preen_right, knock) | `test_revb.py::test_expressive_poses_inside_and_outside` |
| L25 | `limits_crc32` | Glide 0x9BA889B9, no hips 0x76DA83AB | Glide 0xCC2DDD83, no hips (none, Wade, unknown) 0x44414F60 | Section 9.3; K8 |

## 5. Behaviour and state-machine text

| # | Section | Old | New | How to test |
|---|---|---|---|---|
| B1 | 7.3 C13 (new) | - | During an emergency wheel stop (until the wheels are at rest, back-off included): JOINT_MOVE on N1 to H3, KNOCK, POSTURE TUCK/PREEN refused, ERR_BUSY detail 0x80 | Vector `ack_err_busy_emergency_brake`; scenario `scn_b_no_neck_gesture_during_emergency_stop` |
| B2 | 7.3 C14 (new), 8.12 (new) | Neck and head targets only clamped to the soft range | Clamp, then the integer envelope test on the check point; refuse with ERR_OUT_OF_ENVELOPE; CURRENT_OUTSIDE when the present point is outside; skipped only with DEV_BUILD and DEV_JUMPER | All `envelope` vectors; scenario `scn_b_envelope_refusals` |
| B3 | 8.12 | - | Per-tick guard: if the next commanded point would leave the envelope, every JOINT_MOVE on N1 to H3 ends with reason OUT_OF_ENVELOPE and the joints hold | Scenario `scn_b_envelope_guard_stops_two_motions` |
| B4 | 7.3 table | STAND, TALL, WHEEL_* blocked by HELD, TILT, ... | also blocked by SLOPE | Vector `ack_err_inhibit_slope`; scenario `scn_b_slope_rule` |
| B5 | 7.3 table, 8.4 | TUCK only | TUCK, PREEN_LEFT, PREEN_RIGHT: resources HIPS, WHEELS, N1 to H3; leases N1 to H3. SIT from one of them also uses N1 to H3, no lease | Scenario `scn_b_preen_and_return` |
| B6 | 8.1 | Wheels brake at 2000 mm/s2 on every early end | Three kinds: emergency (2000 at once: reflexes, faults, STOP, link loss), planned (HALT, expiries: ramp 0 to 2000 over 200 ms), planned slowing (end of move, TRAVEL_CAP: 600) | Scenario `scn_b_planned_stop_ramp` |
| B7 | 8.1, 8.5 | Floor confirmed = 300 mm ahead | Two frames under 100 ms old, every zone within 10 mm or 3 %, bow zones agree with the bow cliff sensors within 10 mm; on loss above 200 mm/s brake to 200 at 2000 mm/s2 at once | Scenario `scn_b_floor_lost_step_brake` |
| B8 | 8.1, 19 (I-3) | Not said | Posture-change wheel compensation is not odometry and not in MOTION_END | Scenario `scn_i3_posture_change_leaves_odometry` |
| B9 | 8.4 | SIT ends when the hips arrive (unclear) | SIT ends in the tick MOTOR_ENABLE goes low; MOTION_END then (I-2) | Scenarios `scn_i2_*` |
| B10 | 8.4 | TUCK: straight line from wherever the neck is | TUCK, PREEN: to rest in a straight line, then a straight line to the pose; left only by POSTURE SIT, STOP or link loss, along the same line | Scenario `scn_b_preen_and_return` |
| B11 | 8.4, 19 (I-6) | MOTION_END `a` "posture reached" | For an abandoned change: the posture STATE reports in that tick (TRANSITION) | Vector `event_motion_end_posture_abandoned`; scenario `scn_i6_*` |
| B12 | 8.6, 19 (I-4) | TRAVEL_CAP when the path "reaches" 1000 mm, then brake | Stop planned at 600 mm/s2 to rest at or before 1000 mm; later frames cannot raise the speed; MOTION_END at rest | Scenario `scn_i4_travel_cap_never_exceeded` |
| B13 | 8.7 | Move to knock pose with N2 15 deg short; taps by N2 every 400 ms | Approach point = knock pose less 4 deg of N1; last 4 deg at <= 10 deg/s with N1 torque cap 16.3 %; contact = 1 deg lag; press <= 3 deg past contact and never past 73 deg; lift N1 to the approach point; return to rest. `a` = taps with contact | Scenario `scn_b_knock_profile` |
| B14 | 7.3 C12 | Floor confirmed ahead >= 150 mm | Surface >= 150 mm ahead of the bow and within 10 mm of the knock pose's reach | Scenario `scn_b_knock_profile` (65535 refused) |
| B15 | 10.3, 19 (I-1) | STATE_CHANGE reason "of the cause" | Highest-priority cause in row order of 13.2; command-caused change NONE; normal motion end its MOTION_END reason; state recomputed after each command | Vectors `event_state_change_after_halt`, `event_state_change_fault_priority`; scenarios `scn_i1_*` |
| B16 | 10.3, 13.2, 19 (I-5) | REFLEX for a cliff "when it fires" | One REFLEX per row reason in the tick the bit sets, even seated (mask 0); `a` = every sensor meeting the condition | Vectors `event_reflex_cliff_seated`, `event_reflex_cliff_both_rows`; scenarios `scn_i5_*` |
| B17 | 10.3, 19 (I-7) | FAULT_RAISED `b` "joint index, or -1" | Index only when exactly one joint is concerned; hottest-joint ties go to the lowest index | Vectors `event_fault_servo_bus_whole`, `event_thermal_step_tie`; scenarios `scn_i7_*` |
| B18 | 13.2 R10, R11 | Beyond trigger "for 10 ms" | Two consecutive readings 10 ms apart; NO_FLOOR only if both missing; worst case edge to brake 45 ms | Scenario `scn_b_cliff_needs_two_readings` |
| B19 | 13.2 R24 (new) | - | Slope: pitch error squared + roll error squared > 700 squared (cdeg) for 500 ms: emergency brake, sit, inhibit SLOPE; clears under 600 for 500 ms. REFLEX `a` pitch error, `b` roll error | Vectors `event_reflex_slope`, `state_slope_sitting`; scenario `scn_b_slope_rule` |
| B20 | 13.2 order | ... R13, R15 ... | ... R13, R24, R15 ...; this order is also the STATE_CHANGE priority | B15 |
| B21 | 13.1 | Ends 200 ms after the hips arrive (implied) | Ends in the tick MOTOR_ENABLE goes low; ERR_BUSY detail 0xC0 until then | Scenario `scn_i2_reflex_sit_busy_until_motors_off` |
| B22 | 13.2 R17 | Core joints to rest at their caps | In one straight line; from a spine-owned posture, along the line it came by | Bench test only (not in the scenarios) |
| B23 | 11.1, S7 | Worst case 350 mm/s, 1133 ms | 250 mm/s, 1283 ms | `test_docs.py::test_rev_b_figures_are_quoted` |
| B24 | 17.1 (new) | Identity layout open | 'R' 'B', layout 1, type, hw rev, 8 serial bytes, CRC-32 of bytes 0 to 12 low byte first, records from byte 20; status rules | All `identity` vectors |
| B25 | 18 | Cliff and depth timing not modelled | Host build: cliff readings and depth frames when `t_ms` is a multiple of 10; knock contact at N1 72 deg; surface check from `depth_floor_mm` | Scenarios |
| B26 | 19 (new) | - | Binding rulings I-1 to I-8 | Scenarios `scn_i1_*` to `scn_i8_*` |
| B27 | 16 | K1 to K8, S1 to S18, B1 to B10 | adds K9, K10, S19 to S24, B11, B12 and 16.1 (scenario harness) | - |

## 6. Vectors

| # | Change | How to test |
|---|---|---|
| X1 | 163 vectors became 262 | `vectors.json` `counts` |
| X2 | Removed: `hello_v1_0` (replaced by `hello_v2_0`) | - |
| X3 | Added 28 frame vectors (listed in section 2 and 3 rows above, plus `posture_preen_right`, `seq0/seq255/min/max_safety_limits`) | K2 |
| X4 | Added 5 range vectors (pose 5, pose 8, yaw over cap twice, speed over the confirmed cap) | K5 |
| X5 | Added kinds `envelope` (35), `identity` (11), `scenario` (21), with `scenario_setups` and `scenario_rules` at the top level | K9, K10, S24 |
| X6 | 30 existing vectors changed bytes because a limit, size or payload changed: `joint_move_neck_rest`, `wheel_move_forward_300` (yaw 90 to 60), `hello_ack_*`, `status_*`, `state_*`, `joint_limits_{n1,n2,h2,h3,hl,hr}_glide`, `motion_limits`, `max_posture`, `max_wheel_move`, `min/max_wheel_velocity`, `max_ack`, `max_hello_ack`, `min/max_status`, `min/max_state`, `max_event`, `range_wheel_move_too_far`, `range_wheel_velocity_reverse_too_fast` | K2 |

## 7. Files outside this package that must follow (not edited here)

| # | File | What must change |
|---|---|---|
| F1 | `firmware/tools/gen_headers.py` | It reads `poses.knock_lift_cdeg` (removed) and `reflex.hip_pose_rate_cdps`, `hip_reflex_sit_dps`, `sit_stand_ms`, `knock_tap_period_ms`, `knock_surface_min_mm` (moved to `safety` or removed); it must emit the `safety` block, and its own CRC must cover JOINT + MOTION + SAFETY (308 bytes) or be checked against `ref_codec.limits_crc32` |
| F2 | Firmware identity driver | Must use the 17.1 layout with CRC-32 (it used CRC-16) |
| F3 | Firmware and brain codecs | Regenerate from `messages.json` 2.0; STATE and STATUS `inhibit` u32 |
| F4 | `integration/diff/scenarios.py` and the host build | Run the 21 `scenario` vectors; report each as passed, failed or not run |
| F5 | `bodyd` | B11, B12 of section 16; HELLO 2.0; read SAFETY_LIMITS; clamp look targets to the envelope with the same integer test |
