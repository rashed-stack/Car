| # | Rule removed (in a copy) | Tests that fail (of the full suite) |
|---|---|---|
| M01 | G4 single loop gap above max_single_gap_ms latches INTERNAL | 6 of 179: safety.loop_overrun_latches_internal_fault, fixes.fix_p01_brain_lost_sit_finishes_at_every_tick_period, fixes.fix_p01_joint_move_stop_and_wheel_move_by_tick_period, fixes.fix_p08_c6_fault_latched_refuses_with_fault_active, and 2 more |
| M02 | Q1 20-tick window above its sum latches INTERNAL | 3 of 179: fixes.fix_p01_slow_loop_latches_internal_and_still_sits, fixes.fix_p01_late_ticks_latch_internal, revc.ctrl_q1_late_rule_by_period |
| M03 | cliff reads on the 10 ms time base | 8 of 179: safety.cliff_bow_stops_backs_off_and_sits, safety.cliff_no_reading_acts_as_cliff, revb.revb_cliff_needs_two_consecutive_readings, revb.revb_no_floor_needs_two_no_readings_and_mix_is_cliff, and 4 more |
| M04 | side row trips (CLIFF_SIDE) | 3 of 179: revc.revc_cliff_side_row_expected_floor_by_pose, revc.revc_edge_reflex_by_pose, revc.revc_stale_cliff_reading_counts_as_no_floor |
| M05 | stale cliff reading counts as no floor | 1 of 179: revc.revc_stale_cliff_reading_counts_as_no_floor |
| M06 | reverse refused unless a retrace (ERR_REVERSE_NOT_RETRACE) | 2 of 179: fixes.fix_p08_c8_battery_low_and_on_pad_block_wheels_without_their_flags, revc.revc_retrace_allowance_and_reverse_refused |
| M07 | retrace allowance at most 200 mm | 1 of 179: revc.revc_retrace_allowance_and_reverse_refused |
| M08 | retrace allowance cleared off heading (3 deg) or on slip | 1 of 179: revc.revc_retrace_cleared_by_turn_heading_and_tall |
| M09 | reverse run ends at the allowance (RETRACE_LIMIT) | 1 of 179: revc.revc_retrace_velocity_run_ends_at_the_allowance |
| M10 | arc limiter 30 deg/s | 1 of 179: revc.revc_arc_limiter_30dps_and_no_boost |
| M11 | WHEEL_* only in STAND (TALL refused) | 5 of 179: link.s2_check_order_and_refusal_changes_nothing, safety.heartbeat_loss_sits_within_1500ms_from_tall, revb.revb_brain_lost_from_tall_250_20_runs, revc.revc_wheels_refused_outside_stand, and 1 more |
| M12 | slope mode on at the first 2.0 deg reading | 6 of 179: safety.tilt_stops_and_sits, soak.soak_one_hour_random_valid_commands, revc.revc_slope_mode_on_at_once_off_after_persistence, revc.revc_slope_mode_speed_yaw_and_brake_caps, and 2 more |
| M13 | slope mode off only after 500 ms under 1.5 deg | 2 of 179: soak.soak_one_hour_random_valid_commands, revc.revc_slope_mode_on_at_once_off_after_persistence |
| M14 | slope mode speed cap 120 mm/s | 1 of 179: revc.revc_slope_mode_speed_yaw_and_brake_caps |
| M15 | slope mode spin cap 30 deg/s | 1 of 179: revc.revc_slope_mode_speed_yaw_and_brake_caps |
| M16 | slope mode brake 1.8 m/s2 | 1 of 179: revc.revc_slope_mode_speed_yaw_and_brake_caps |
| M17 | slope mode refuses TALL | 2 of 179: soak.soak_one_hour_random_valid_commands, revc.revc_slope_mode_tall_refused_and_tall_lowered |
| M18 | slope mode lowers TALL to STAND | 2 of 179: soak.soak_one_hour_random_valid_commands, revc.revc_slope_mode_tall_refused_and_tall_lowered |
| M19 | wheels wait 200 ms of a valid slope figure (settle) | 3 of 179: safety.cliff_bow_stops_backs_off_and_sits, safety.cliff_no_reading_acts_as_cliff, revc.revc_wheel_start_settle_after_hip_move_and_imu_loss |
| M20 | wheel hold during every hip move | 8 of 179: motion.wheel_compensation_during_hip_swing, fixes.fix_p07_cliff_backoff_distance_and_direction, fixes.fix_p07_backoff_stops_when_floor_again, fixes.fix_p07_backoff_stops_when_the_other_row_triggers, and 4 more |
| M21 | hips wait for the wheels to stop | 2 of 179: fixes.fix_p13_tall_while_driving_hips_wait_for_rest, revc.revc_hips_wait_for_the_wheels_posture |
| M22 | back-off in reverse only inside the retrace allowance | 1 of 179: revc.revc_edge_reflex_by_pose |
| M23 | back-off after a side-row stop too (bow or side row) | 1 of 179: revc.revc_edge_reflex_by_pose |
| M24 | parked bow trip: no back-off (bench gate shut) | 1 of 179: revc.revc_edge_reflex_by_pose |
| M25 | wheels move by themselves only standing (tall: held) | 0 of 179: none: survives, see note |
| M26 | knock behind the bench gate | 2 of 179: revb.revb_knock_missed_tap_stops_tapping, revc.revc_knock_bench_gate |
| M27 | Q2 sit-done bound (no progress 500 ms / give up 10 s) | 1 of 179: fixes.fix_p02_slow_hip_servo_not_powered_off_raised |
| M28 | Q8 stop sense normally closed | 1 of 179: revc.revc_q8_stop_sense_normally_closed_default |
| M29 | Q12 never-answering hip/hub faults at the grace end | 1 of 180: revc.revc_q12_grace_end_without_a_posture_waiting |
| M30 | Q22 limits_ext_crc32 over the LIMITS_EXT values | 3 of 179: vectors.k8_limits_crc32, link.s4_hello_ack_report_and_version, revc.revc_q22_limits_ext_pages_and_crc |
| M31 | Q24 SIM_STATUS every 10 ms | 1 of 179: revc.revc_q24_sim_input_bits_and_sim_status |
| M32 | tall: no back-off (STAND-only rule and the tall figure 0 both removed) | 0 of 180: none: survives, see note |
| M33 | tall: no back-off, all three layers removed (safety.cpp STAND-only rule, motion.cpp tall figure, controller.h config default) | 1 of 180: revc.revc_edge_reflex_by_pose |
| M34 | Q21 brain lost: heartbeat_lost_ms then the reflex sit | 10 of 179: link.s8_commands_do_not_keep_the_link_alive, link.s16_telemetry_rates_and_counters, link.lights_follow_link, safety.heartbeat_loss_sits_within_1500ms_from_tall, and 6 more |
