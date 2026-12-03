# Spec issues found while writing the protocol

Errors, inconsistencies and gaps in `design/spec.json` and `design/MASTER_SPEC.md`, with the evidence
and what this package did instead. Entries 1 to 22 were written against revision A; each is marked
where revision B resolves it. New issues found while applying revision B are under "Revision B" at
the end. The spec files were not edited. Numeric decisions are also listed,
with their key paths, in `limits.json` under `decisions` and `spec_inconsistencies`.

## Inconsistencies

| # | Issue | Evidence | What this package does |
|---|---|---|---|
| 1 | The tall hip pose cannot be reached inside the soft range | `joints[HL].range_deg` is [-20, 35] and `poses_deg.tall` is 35.0 (also `stability.hip_arm_deg.tall`). `safety_limits.joint_range` says "Joint table less 2 degrees: clamp", so the soft maximum is 33.0 | `limits.json` clamps the tall pose to 33.00 deg and keeps the spec value as `poses.hips.spec_tall_cdeg`. The tall cliff distances (bow 70.1, stern 19.8 mm) and the tall body pitch (13.3 deg) were computed for 35 deg and are used unchanged, so they are slightly off for 33 deg. Fix in the spec: widen the hip range to 37 deg or define tall as 33 deg and recompute **Resolved in revision B (CHANGES.md M13).** The spec now defines tall as 33 deg; `poses.hips.spec_tall_cdeg` = 3300 and the tall cliff distances (bow 88.2, stern 40.0 mm) and body pitch (12.76 deg) are the spec's revision B values. |
| 2 | Sitting from the tall pose at the stated rate misses the brain-lost deadline | MASTER_SPEC 8.1: sit to stand is 23.6 deg in "0.8 s each way" (29.5 deg/s). Tall to sit is 43.1 deg (33.0 to -10.1): 1.46 s, plus up to 0.175 s to brake from 0.35 m/s at 2 m/s2 = 1.64 s. `safety_limits.brain_heartbeat.action`: "sit within 1.5 s" | Reflex sits and STOP retract the hips at 45 deg/s (half the 90 deg/s cap): worst case 1133 ms (`reflex.worst_case_reflex_sit_ms`). `gen_limits.py` stops with an error if the worst case ever exceeds the deadline. Commanded posture changes keep the 0.8 s rate **Resolved in revision B (CHANGES.md D3f, D5b).** The spec now gives the reflex sit rate (45 deg/s) and the budget: 125 + 958 + 200 = 1283 ms of 1500 ms; `gen_limits.py` checks its own figure against it. |
| 3 | H2 sign and axis disagree | `joints[H2].axis` is [0, 1, 0] and `zero` says "positive looks up". With x forward, y left, z up, a positive rotation about +y pitches down (as it does for N1 "positive leans forward" and the hips "positive lowers the wheel", which have the same axis) | The wire follows the words of `joints[].zero` (H2 positive looks up), which is also what the `look` tool's `pitch_deg` -45..40 expects. The axis vector in the spec should be [0, -1, 0] or the text changed **Resolved in revision B (CHANGES.md D4a).** The spec axis is now (0, -1, 0); the wire is unchanged. |
| 4 | "Raw joint targets only in development builds with a jumper fitted" against tools that need joint targets | `realtime_controller.rule`; `body_tools` `look` (angles) and `play` (clips) need neck, head and tail targets in normal builds | JOINT_MOVE for N1, N2, H1, H2, H3, T1 is treated as an intent frame: a clamped target with a duration and an expiry of at most 250 ms. Only direct hip targets (DEV_HIP_MOVE) need the development build and jumper. Wade leg targets are not on this link at all **Resolved in revision B (CHANGES.md D5d, AF2).** The spec now allows neck, head and tail targets in every build, inside the neck and head envelope; the spine enforces the envelope (PROTOCOL.md 8.12). |

## Gaps (the spec is silent; a decision was made)

| # | Gap | Evidence | Decision |
|---|---|---|---|
| 5 | Sit-to-stand time is not in `spec.json` | Only MASTER_SPEC 8.1 has "0.8 s each way" | `gen_limits.py` reads the sentence from the prose file and fails loudly if it is missing **Resolved in revision B (CHANGES.md D3f).** `safety_limits.posture` gives the rates; the prose file is no longer read. |
| 6 | Brain-alive line: no polarity, timing or pins | `realtime_controller.link_to_brain`: "plus one hardware brain-alive line" | Active high, pulled down at the spine, 20 ms low = brain lost; ignored in a development build with the jumper. Pins left open **Resolved in revision B (CHANGES.md D5a).** |
| 7 | Framing, checksum, sequence numbers, acknowledgement | "USB serial, framed and checksummed" is all the spec says | COBS, CRC-16/CCITT-FALSE, one-byte sequence numbers, 20 ms answer time, 50 ms time-out, two retries **Resolved in revision B (CHANGES.md D5a).** |
| 8 | Slow telemetry rate | Spec gives "100 Hz state" only | SENSORS at 10 Hz **Resolved in revision B (CHANGES.md D5a).** |
| 9 | The "10 named patterns" of the `light` tool are not named | `body_tools[light].args.pattern`: "one of 10 named patterns" | Ten names derived from the light column of the expression table: SOLID, LEVEL_BAR, TRAVEL, FILL, RIPPLE, FLICKER, BLINK, PULSE, REAR_BAR, SLOW_PULSE (plus OFF). The spec should list them **Resolved in revision B (CHANGES.md D5e).** |
| 10 | `go` pace "slow" has no speed | `body_tools[go].args.pace`: "slow / normal" | Left to `bodyd`, which maps pace to `speed_mm_s`; the spine only caps **Resolved in revision B (CHANGES.md D5e).** go pace slow = half the cap and half the yaw rate, a `bodyd` rule. |
| 11 | Thermal step "slow" has no factor | `safety_limits.servo_temperature_C.slow` = 55, action "Slow" | Caps multiplied by 50 %; 3 C hysteresis on every step **Resolved in revision B (CHANGES.md D5c).** |
| 12 | Pick-up detection has no figures | `safety_limits.free_fall_or_pick_up`: "Low acceleration for 60 ms, wheel load gone, or a grip touched: wheels off, neck soft, hips hold" | Low acceleration = under 0.5 g; neck soft = N1 and N2 limited to 15 % of stall; released after 1 s with no cause. How wheel load is measured is left open **Resolved in revision B (CHANGES.md D5c).** |
| 13 | "No reading" from a cliff sensor while moving | `safety_limits.cliff.no_reading`: "blocks travel" | Treated like a cliff (brake, back off, sit) with its own reason code NO_FLOOR **Resolved in revision B (CHANGES.md D5c).** |
| 14 | Cliff and tilt references during a posture change | The spec gives values for sit, stand and tall only | Linear interpolation on the hip angle between the nearest named poses **Resolved in revision B (CHANGES.md D5c).** |
| 15 | Which motion the idle rule watches | `safety_limits.idle_rule`: "Sit after 20 s without motion" | Hips and wheels: a standing robot that only moves its head still sits after 20 s **Resolved in revision B (CHANGES.md D5c).** |
| 16 | Battery thresholds have no persistence or release | `safety_limits.battery` | 1 s persistence; BATTERY_LOW releases at 20 % or on pad power **Resolved in revision B (CHANGES.md D5c).** |
| 17 | Knock "no surface in reach" has no figure | `body_tools[knock].limits` | At least 150 mm of floor confirmed by the depth sensor **Resolved in revision B (CHANGES.md D2c).** 150 mm ahead of the bow and within 10 mm of the knock pose's reach (C12). |
| 18 | Identity memory: contents listed, layout not | `keel_interface.identity_chip.contents`; the CRC-32 variant and byte offsets are not given | Not defined here (it is not on this wire). HELLO_ACK reports type, hardware revision, 8 serial bytes and a status. The host build takes `--body` **Resolved in revision B (CHANGES.md D5f, AF3).** The spec carries a layout proposal with CRC-32 (`realtime_controller.identity_chip_layout_proposed`); PROTOCOL.md 17.1 adopts it. Still pending the lead's approval: see B-7. |
| 19 | Whether the spine can read the stop button | `safety_limits.stop_button`: "No firmware in the path"; `brain.safety_layers`: bodyd refuses motion "when the stop is latched" | Assumed the spine has a sense input on the button; it latches fault STOP_BUTTON so that releasing the button does not restore power until FAULT_CLEAR **Resolved in revision B (CHANGES.md D5c).** |
| 20 | Wade commands through the spine | `keel_interface` pin 7: "gait controller on Wade"; no command set is given | Protocol 1.x recognises Wade and never drives it: MOTOR_ENABLE stays low and HIPS and WHEELS commands get ERR_UNSUPPORTED_BODY **Resolved in revision B (CHANGES.md D5c).** |
| 21 | Hub motor temperature is not in the thermal ladder | `safety_limits.servo_temperature_C` covers servos | Not handled; only the eight servos are in the ladder **Resolved in revision B (CHANGES.md D5c).** |

## Risk in a number the spec fixes

| # | Risk | Evidence | What this package does |
|---|---|---|---|
| 22 | Nuisance sits from heartbeat jitter | `safety_limits.brain_heartbeat.lost_ms` = 100 with a 20 Hz heartbeat: one heartbeat 50 ms late is a lost brain. The brain is a Python process on Linux | Keeps the spec's numbers. PROTOCOL.md asks the brain to hold the gap under 80 ms and lists the measurement as open. If bring-up shows pauses over 50 ms, either the heartbeat moves to a real-time thread or native helper, or the spec's limit is raised **Resolved in revision B (CHANGES.md D5b).** The spec keeps 100 ms and adds the 80 ms gap rule; measuring jitter on the Pi stays open (gate M1). |

## Newer evidence that does not change this package

`research/06-actuator-and-price-spot-check.md` lists the wheel motor at 0.25 N-m rated, 0.85 N-m
locked-rotor and about 260 g. `spec.json` `actuators` has 0.2 N-m rated, a 0.25 N-m placeholder for
stall and 250 g. Neither set of figures is used here: the protocol and `limits.json` carry the wheel
speed, acceleration, braking, yaw and travel caps from `safety_limits.wheels`, and no motor torque
or mass. `limits.json` therefore follows `spec.json` and is unaffected by the newer figures.

## Revision B

Found while bringing the package to revision B (protocol 2.0). In every case the safer reading was
taken; where safety was equal, the one simpler to build and test the same way on both controllers.

| # | Issue | Evidence | What this package does |
|---|---|---|---|
| B-1 | Two different knock lifts | `expressive_poses_deg.knock.what`: "between taps N2 lifts 15 degrees". `safety_limits.knock.profile`: "lift at once at the normal caps", after the final approach on N1 | Follows `safety_limits.knock` (the safety rule): between taps N1 lifts back 4 deg to the approach point and N2 does not move. The revision A N2 lift (`poses.knock_lift_cdeg`) is removed. The pose text should be changed |
| B-2 | Which stops are "emergency" | `wheels.brake_rule` names five: cliff, tilt, slope, stop button, brain lost; the other reflexes, the faults, STOP, HALT and expiries are not named | Every reflex that stops the wheels, every fault and STOP is an emergency stop (2000 mm/s2 at once): it stops in the shortest distance the brake cap allows. HALT, INTENT_EXPIRED and LEASE_EXPIRED are planned stops (ramp over 200 ms). End of move and TRAVEL_CAP use 600 mm/s2 |
| B-3 | How knock contact is detected | `knock.profile`: "press at most 3 deg past first contact"; nothing says how contact is sensed | Contact = N1's measured position lags its command by 1 deg (`safety.knock_contact_lag_cdeg`). The host build takes contact at the knock pose's N1. To be confirmed on the neck rig and force plate |
| B-4 | The final 10 mm of the knock is given as a distance at the tip | `knock.final_approach_mm` 10, `final_approach_n1_deg_s` 10, `tip_speed_max_m_s` 0.025 | 0.025 m/s at 10 deg/s means a 143 mm lever, so 10 mm is 4.0 deg of N1 (`safety.knock_approach_cdeg` = 400). The spine uses the angle, not a measured distance |
| B-5 | The slope rule has no clearing time | `slope.rule`: "refuse travel and standing until the slope is under 6 degrees" | The slope must stay under 6 deg for 500 ms (the same as the trigger time) before SLOPE clears |
| B-6 | "Floor slope measured by the IMU (any direction)" | The IMU measures the torso, which also pitches with the pose | Slope = the torso's attitude error from the pose's commanded pitch, in any direction: pitch error squared plus roll error squared, compared with 7 deg squared, in integers |
| B-7 | The identity layout is only a proposal | `realtime_controller.identity_chip_layout_proposed`: "not part of the keel interface until the lead approves it"; record format after byte 20 not given | PROTOCOL.md 17.1 uses the proposal as written. The lead must approve it; the record format is still open |
| B-8 | Floor confirmation zones | `wheels.floor_confirmation.rule` speaks of "every zone" and "the two zones nearest the bow" without saying which zones of the 8x8 sensor look ahead of the wheels | Left to the firmware's sensor geometry; the host build models it as one "floor ahead" distance. When confirmation is lost the wheels come down to 200 mm/s at 2000 mm/s2 at once (no ramp), as the rule says |
| B-9 | "Only the posture's own return path is accepted" | `neck_head_keepout.applies_to` | Only POSTURE SIT (no lease needed), STOP and a lost link bring the neck back, along the straight line the posture came by; every JOINT_MOVE on N1 to H3 is refused with CURRENT_OUTSIDE until then |
| B-10 | How long "an emergency stop" lasts for "no new neck gesture" | `wheels.brake_rule`: "No new neck gesture starts during an emergency stop" | From the trigger until the wheels are at rest, including a cliff back-off. JOINT_MOVE on N1 to H3, KNOCK and POSTURE TUCK or PREEN are refused (ERR_BUSY, detail 0x80); the tail is not a neck gesture |
| B-11 | Cliff readings that mix "too far" and "no reading" | `cliff.trigger`: "more than 20 mm beyond ... or no reading, for 10 ms (two consecutive readings 10 ms apart)" | Any two consecutive readings that each are beyond the trigger or missing fire the reflex; the reason is NO_FLOOR only if both were missing, otherwise CLIFF |
| B-12 | The knock torque cap is given in N-m | `knock.n1_cap_Nm` 0.48; the wire caps torque in per mille of stall | 0.48 N-m divided by the N1 servo's stall torque in `actuators`, rounded down: 163 per mille (16.3 %) |
| B-13 | The envelope's coupling is given with fractions | `envelope_deg.H2_per_abs_H1` 0.2 and `H2_per_abs_H3` 0.5 | Carried as 200 and 500 per mille and tested as 1000 x H2 <= 1000 x 3300 - 200 x abs(H1) - 500 x abs(H3), so that both controllers agree exactly at the edge |
