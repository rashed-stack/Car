#!/usr/bin/env python3
"""Build ctrl.patch.json (control and timing lane, Q1-Q12, Q21, Q22, Q24) against base.spec.json.
Every "old" value is read from the base, never typed by hand."""
import json
import sys

base = json.load(open(sys.argv[1]))
out = sys.argv[2]
sl = base["safety_limits"]
hb = sl["brain_heartbeat"]
ops = []


def get(path):
    node = base
    for k in path.split("."):
        node = node[k]
    return node


def op_set(path, new, src, why):
    ops.append({"op": "set", "path": path, "old": get(path), "new": new, "why": why, "source": src})


def op_add(path, new, src, why):
    ops.append({"op": "add", "path": path, "new": new, "why": why, "source": src})


def op_del(path, src, why):
    ops.append({"op": "delete", "path": path, "old": get(path), "why": why, "source": src})


# ---------------------------------------------------------------- Q21 brain-lost budget
SB = "safety_limits.brain_heartbeat.sit_budget_ms"
op_del(SB + ".brake_from_floor_confirmed_cap", "Q21",
       "Replaced by the brake from the highest wheel speed any revision C mode allows, which includes slope mode.")
op_add(SB + ".brake_from_highest_wheel_speed", 100, "Q21",
       "0.18 m/s braked at 1.8 m/s2 (slope mode entered at the floor-confirmed speed) = 100 ms; level 90 ms; arcs keep the outer wheel at 0.15 m/s and a spin at 50 deg/s puts the rim at 0.063 m/s, both lower.")
op_add(SB + ".tick_allowance", 42, "Q21",
       "Six loop ticks at the 7 ms design-limit loop: heartbeat arrival stamped on the next tick, the lost check, brake end, hip plan, hips measured, motors off. Measured rounding at 7 ms: 35 ms.")
op_set(SB + ".total", 1300, "Q21",
       "100 + 958 + 200 + 42 = 1300 ms. With detection (lost_ms 100) this is 1400 ms of the 1500 ms deadline: 100 ms to spare at every loop period up to 7 ms.")
op_add(SB + ".basis", (
    "Conservative sum, worst case of every revision C mode: brake from the highest wheel rim speed allowed (0.18 m/s; "
    "arcs and spins are lower) at the lowest brake rate (1.8 m/s2, slope mode), then the hips from TALL to SIT at the reflex "
    "rate, then motor enable off, plus six ticks of the 7 ms design-limit loop. Revision C drives only standing, so braking "
    "and a tall-to-sit never happen in the same sit; the sum covers both. It holds only while the spine enforces "
    "wheels.travel_poses and wheels.arc_rule; a spine that still lets the outer wheel reach 0.24 m/s in TALL measured "
    "1428 ms (72 ms to spare). A slow hip servo (safety_limits.posture.sit_done_rule) may miss the deadline; it then "
    "raises SERVO_STALL"), "Q21", "States what the budget covers and what it relies on.")
op_add(SB + ".simulated_worst_ms", {
    "basis": "Firmware host simulation (test_ctrl_revc, 2026-12-04), last heartbeat to seated with motor enable low, worst over 5 to 7 loop alignments, loop periods 5, 6 and 7 ms; brake 2.0 m/s2 and 1.8 m/s2 builds",
    "tall_still_7ms": 1288,
    "stand_straight_0.18_7ms": 938,
    "stand_spin_50dps_7ms": 882,
    "stand_arc_rule_7ms": 924,
    "slope_mode_straight_0.12_7ms": 917,
    "slope_mode_entry_at_0.18_7ms": 952,
    "worst_allowed_by_revision_c": 1288,
    "not_allowed_tall_arc_0.18_50dps_7ms_brake_1.8": 1428
}, "Q21", "Measured evidence for the budget (CTRL.md Q21 table).")
op_set("safety_limits.brain_heartbeat.deadline_basis",
       "The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, 100 ms, two missed 50 ms beats) plus "
       "sit_budget_ms.total (1300 ms, tick allowance included) is 1400 ms, which must stay at or under the 1500 ms deadline "
       "(100 ms to spare at loop periods up to the 7 ms design limit, realtime_controller.loop_timing)",
       "Q21", "Re-derived with the revision C budget; the deadline is not relaxed.")
op_add("safety_limits.brain_heartbeat.lost_after_missed_beats", 2, "Q21",
       "lost_ms 100 at heartbeat_hz 20 is two missed beats; written down so that neither figure changes alone.")

# ---------------------------------------------------------------- Q11 transmit queue
op_add("safety_limits.brain_heartbeat.transmit_blocked_ms", 100, "Q11",
       "A transmit queue that cannot drain into the USB buffer for 100 ms is link loss (same reaction and budget as a lost heartbeat).")
op_add("safety_limits.brain_heartbeat.transmit_rule",
       "The spine never waits on a write: it writes whole frames only while the USB buffer has room, drops telemetry when it has not, and treats transmit_blocked_ms with no room as link loss (LINK_LOST, reflex sit)",
       "Q11", "A brain that stops reading must not stall the 200 Hz loop (review P-05).")

# ---------------------------------------------------------------- Q1 loop timing
op_add("realtime_controller.loop_timing", {
    "nominal_period_ms": 5,
    "design_limit_period_ms": 7,
    "estimated_chip_period_ms": 6.5,
    "late_window_ticks": 20,
    "late_rule": "Fault INTERNAL when the mean loop period over the last 20 ticks is above the 7 ms design limit (the sum of the last 20 gaps above 140 ms), or when any single gap is above 15 ms (three ticks). A 6.5 ms loop (gaps of 6 and 7 ms) never faults; an 8 ms loop faults after 152 ms",
    "why": "Every reaction time, the brain-lost budget (tick_allowance) and the edge margins (60 ms edge-to-brake) were proven at loop periods up to 7 ms. Above it the spine stops and sits instead of running on figures that were never checked",
    "bench_gate": "Measure the worst and mean tick on the RP2350 with every bus running before the first powered bench test; bus traffic moves to DMA, interrupts or the second core if the mean is above 6.5 ms"
}, "Q1", "Replaces the firmware's 20-late-ticks-with-no-slack rule, which latches INTERNAL at every start on a 6.5 ms loop.")

# ---------------------------------------------------------------- Q12 power-up grace
op_add("realtime_controller.power_up_grace", {
    "grace_ms": 500,
    "silent_fault_ms": 50,
    "rule": "After MOTOR_ENABLE goes high, each hip servo and hub motor has up to 500 ms to give its first answer; no hip or wheel move starts before all four have answered. Once a device has answered, the normal silent rule applies to it (50 ms silent raises SERVO_BUS or WHEEL_BUS). A device that never answers raises the fault at 500 ms. The neck and head servos have no grace",
    "bench_gate": "Week-2 bench: time from MOTOR_ENABLE to the first answer of each STS3215 hip and each hub motor, 20 power-ups; pass if the slowest is under 250 ms"
}, "Q12", "Documents the firmware's undocumented 500 ms grace (SPEC_ISSUES B-16) and ends it at the first answer.")

# ---------------------------------------------------------------- Q2 sit done
op_add("safety_limits.posture.sit_done_rule",
       "A sit (reflex or commanded) counts as done only when both hips are measured within 3 deg of the sit angle; motor enable goes low 200 ms after that. If a hip is not there sit_arrive_margin_ms after the planned arrival, the spine raises SERVO_STALL for that hip and keeps the hips powered until they arrive",
       "Q2", "A slow hip was switched off at -1.7 deg when the sit was judged from the command (review P-02).")
op_add("safety_limits.posture.sit_arrive_margin_ms", 300, "Q2", "Firmware figure kSitArriveMarginMs, adopted.")

# ---------------------------------------------------------------- Q6 hips wait
op_add("safety_limits.posture.hips_wait_for_wheels",
       "A posture change that finds the wheels moving brakes them (planned stop) and starts the hips only when both wheels are at rest; the reflex sit does the same with an emergency stop",
       "Q6", "PROTOCOL.md 8.4 gets the rule; with travel_poses the robot never drives tall, so the hips must not rise under a moving robot.")

# ---------------------------------------------------------------- Q3 wheel plausibility
op_add("safety_limits.wheels.speed_plausibility", {
    "mismatch_mm_s": 50,
    "persist_ms": 200,
    "rule": "Either wheel's measured speed more than 50 mm/s from the speed commanded on the previous tick for 200 ms raises WHEEL_BUS; the travel cap counts the larger of measured and commanded travel",
    "why_200_ms": "Longer than the longest revision C brake (100 ms from 0.18 m/s at 1.8 m/s2), so a hub motor that lags its command by up to 50 ms (100 mm/s behind at 2.0 m/s2) does not trip it while braking",
    "bench_gate": "Week-7 hub-motor bench: lag and slip of the fitted motor at 0.6 and 2.0 m/s2; the figures change if a full-speed brake trips it"
}, "Q3", "Stuck encoders defeated the travel cap (review P-04).")

# ---------------------------------------------------------------- Q4 stale cliff reading
op_add("safety_limits.cliff.stale_reading", {
    "stale_after_ms": 20,
    "rule": "A cliff sensor whose reading counter has not advanced for 20 ms (two sample periods) counts as giving no reading: the cliff reflex runs (reason NO_FLOOR) under the normal trigger, and if it stays stale for 50 ms more the spine raises CLIFF_SENSOR",
    "driver_contract": "Each cliff sensor reading carries a counter (or a fresh flag) set by the driver only when the sensor delivers a new range",
    "why": "A stale sensor reached the brake 65 ms after it stopped updating (fault path); at 0.18 m/s that is 11.7 mm more travel than the 60 ms edge-to-brake time every revision C margin was simulated with. Through the no-reading trigger it brakes within that time"
}, "Q4", "A sensor that repeats its last reading was trusted (review P-14).")

# ---------------------------------------------------------------- Q5 back-off by pose
op_add("safety_limits.cliff.backoff_by_pose_mm", {"seated": 0, "standing": 20, "tall": 0}, "Q5",
       "Wheels move only standing (travel_poses); the back-off is inside the retrace allowance at most 20 mm (DYN D-3).")
op_add("safety_limits.cliff.backoff_rule",
       "Only after a forward stop on the bow or side row, only standing, and only inside the retrace allowance (wheels.reverse_rule): at most the smaller of backoff_max_mm and the allowance left, at the reverse cap, heading held; it stops as soon as the triggered row reads floor or any other row triggers. Without an allowance it runs at reflex_backoff_speed_m_s only once the bench gate enables it (off by default). After a stern-row stop the spine brakes and sits with no back-off",
       "Q5", "Per-pose allowance for the firmware's BuildConfig::backoff_mm (review P-07), fitted to revision C.")
op_set("safety_limits.cliff.action", "Brake at 2 m/s2 (1.8 in slope mode), back off up to 20 mm (standing, inside the retrace allowance; backoff_rule), sit",
       "Q5", "The action sentence names the revision C conditions; gen_limits still reads 'Brake at 2 m/s2' and 'back off up to 20 mm'.")

# ---------------------------------------------------------------- Q7 knock
op_add("safety_limits.knock.firmware_figures", {
    "approach_n1_deg": 10.0,
    "approach_basis": "25 mm at the bill tip is 10 deg of N1 from the knock pose (limits.json knock_approach_cdeg 1000)",
    "n1_torque_cap_fraction": 0.136,
    "contact_position_lag_deg": 1.0,
    "contact_rule": "First contact is the first tick at which N1 is 1.0 deg or more behind its command, or its load reading rises above the free-descent load by the bench-set margin",
    "reach_tolerance_mm": 10,
    "reach_rule": "KNOCK is refused when the depth sensor's surface is more than surface_tolerance_mm (10 mm) from the knock pose's reach; the 25 mm approach starts 15 mm above the highest surface admitted"
}, "Q7", "Constants the spine needs for the revision C knock (DYN D-8); the tolerance stays 10 mm because the approach grew to 25 mm.")

# ---------------------------------------------------------------- Q8 stop button sense
op_set("safety_limits.stop_button",
       "Hardware: opens MOTOR_ENABLE and both core servo rail gates (the 5 V small-servo rail and the pack-voltage neck-servo rail). No firmware in the path. A second contact on the same button, normally closed, is sensed by the spine (GPIO pulled up, held low by the closed contact while released; high while pressed or if the sense wire breaks); it latches fault STOP_BUTTON so that releasing the button does not restore motion until FAULT_CLEAR. The sense input is not in the power path. Bench test: pressing, and pulling the sense wire, each latch STOP_BUTTON",
       "Q8", "With the old normally-open sense a broken wire read as released and STOP_BUTTON never latched (review P-18).")

# ---------------------------------------------------------------- Q10 firmware update
op_set("safety_limits.firmware_update",
       "Prototype: the spine is updated only with its BOOTSEL button held at power-up (physical presence; reached with the service hatch open); the USB reset paths (1200-baud and vendor reset interface) are compiled out and the build fails if they come back, so no program on the Pi can put the spine into its bootloader. Production: RP2350 secure boot, images signed with a key held off the robot, anti-rollback version in OTP; the Pi cannot update the spine",
       "Q10", "The spec named no update path and no signing (review S2).")

# ---------------------------------------------------------------- Q22 checksum coverage
op_add("realtime_controller.limits_checksum", {
    "today": "limits_crc32 (HELLO_ACK) covers JOINT_LIMITS x 8 (min, max, speed, torque, retract torque, current, temperatures, stall), MOTION_LIMITS and SAFETY_LIMITS: 308 bytes",
    "must_also_cover": [
        "joints: hard_min, hard_max and rest of each joint",
        "poses: hip sit, stand and tall angles; body pitch sit, stand and tall; neck rest; tuck, preen left, preen right and knock (all five joints)",
        "bodies: Glide wheel radius and track",
        "reflex: battery persistence and clear level, held and tilt clear times, servo silent time, motor-enable-off delay, hip pose tolerance, pick-up acceleration, neck soft torque, worst-case sit figures, thermal hysteresis",
        "link: loop period, servo bus, state and sensor periods, answer deadline and time-out, retries, brain-alive low time, heartbeat gap, boot and retry times, duplicate window, log rate, joint move and light limits",
        "revision C wheel rules: arc yaw cap and wheel-speed rule, slope mode (on and off angles and times, speed, spin, brake), reverse rule (allowance, heading tolerance, back-off speed, no-allowance back-off enabled or not), travel poses, back-off by pose",
        "revision C cliff figures: six trigger distances per pose (bow, stern, side), stale-reading time",
        "revision C knock figures: approach angle, torque cap, contact lag, reach tolerance",
        "firmware timing figures: loop design limit and late window, sit arrive margin, wheel mismatch speed and time, transmit-blocked time, power-up grace"
    ],
    "rule": "The spine reports a second checksum, limits_ext_crc32, in HELLO_ACK: CRC-32 (the zlib one) over the 308 bytes above followed by every figure in must_also_cover, packed as little-endian integers in the order of a new read-back message LIMITS_EXT. The spine computes it at boot from the constants it was built with, not from a stored copy. The brain computes the same value from its own limits.json",
    "on_mismatch": "The brain does not take a lease on the wheels, hips or neck: it refuses every motion tool, keeps the eyes, lights and voice, tells the owner in one sentence that the body's safety settings do not match its own, and logs both checksums and the build identity. The spine is not changed by a mismatch; it keeps enforcing its own figures. A development build may override the refusal only with the hardware jumper fitted"
}, "Q22", "A spine built from a different limits.json answered with the same checksum (review P-09).")

# ---------------------------------------------------------------- Q24 telemetry for the differential test
op_add("realtime_controller.host_build_telemetry", {
    "scope": "Host and simulated builds only (the differential test between the C++ spine and the brain's virtual controller); not sent by the chip build",
    "required": [
        "SIM_INPUT: one 'stalled' bit per joint (position frozen, load reported 100 percent), to exercise R4 stall detection",
        "SIM_INPUT: one 'stale' bit per cliff sensor (reading counter frozen), to exercise the stale-reading rule (Q4, Q9)",
        "SIM_STATUS: the torque cap in force per joint (permille), every state period, to compare the knock N1 cap (136 permille for the whole descent) and the neck-soft cap",
        "STATUS: the light state (pattern, colour, timer left), to compare lights",
        "SIM_STATUS: the active stop kind and brake rate (emergency 2.0 or 1.8, planned, slowing), the slope-mode flag and the retrace allowance left, for the revision C wheel rules"
    ],
    "test": "integration differential scenarios: stall on N1 at the cap, knock on a surface 10 mm high, every light pattern, slope mode on and off, cliff stop with back-off; both controllers must match within one tick"
}, "Q24", "Mutants that break stall detection, the knock cap or the lights passed the differential test (review I-5, B25).")

json.dump(ops, open(out, "w"), indent=1, ensure_ascii=False)
print("%d operations" % len(ops))
