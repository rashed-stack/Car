# Spec issues found while writing the protocol

Errors, inconsistencies and gaps in `design/spec.json` and `design/MASTER_SPEC.md`, with the evidence
and what this package did instead. The spec files were not edited. Numeric decisions are also listed,
with their key paths, in `limits.json` under `decisions` and `spec_inconsistencies`.

## Inconsistencies

| # | Issue | Evidence | What this package does |
|---|---|---|---|
| 1 | The tall hip pose cannot be reached inside the soft range | `joints[HL].range_deg` is [-20, 35] and `poses_deg.tall` is 35.0 (also `stability.hip_arm_deg.tall`). `safety_limits.joint_range` says "Joint table less 2 degrees: clamp", so the soft maximum is 33.0 | `limits.json` clamps the tall pose to 33.00 deg and keeps the spec value as `poses.hips.spec_tall_cdeg`. The tall cliff distances (bow 70.1, stern 19.8 mm) and the tall body pitch (13.3 deg) were computed for 35 deg and are used unchanged, so they are slightly off for 33 deg. Fix in the spec: widen the hip range to 37 deg or define tall as 33 deg and recompute |
| 2 | Sitting from the tall pose at the stated rate misses the brain-lost deadline | MASTER_SPEC 8.1: sit to stand is 23.6 deg in "0.8 s each way" (29.5 deg/s). Tall to sit is 43.1 deg (33.0 to -10.1): 1.46 s, plus up to 0.175 s to brake from 0.35 m/s at 2 m/s2 = 1.64 s. `safety_limits.brain_heartbeat.action`: "sit within 1.5 s" | Reflex sits and STOP retract the hips at 45 deg/s (half the 90 deg/s cap): worst case 1133 ms (`reflex.worst_case_reflex_sit_ms`). `gen_limits.py` stops with an error if the worst case ever exceeds the deadline. Commanded posture changes keep the 0.8 s rate |
| 3 | H2 sign and axis disagree | `joints[H2].axis` is [0, 1, 0] and `zero` says "positive looks up". With x forward, y left, z up, a positive rotation about +y pitches down (as it does for N1 "positive leans forward" and the hips "positive lowers the wheel", which have the same axis) | The wire follows the words of `joints[].zero` (H2 positive looks up), which is also what the `look` tool's `pitch_deg` -45..40 expects. The axis vector in the spec should be [0, -1, 0] or the text changed |
| 4 | "Raw joint targets only in development builds with a jumper fitted" against tools that need joint targets | `realtime_controller.rule`; `body_tools` `look` (angles) and `play` (clips) need neck, head and tail targets in normal builds | JOINT_MOVE for N1, N2, H1, H2, H3, T1 is treated as an intent frame: a clamped target with a duration and an expiry of at most 250 ms. Only direct hip targets (DEV_HIP_MOVE) need the development build and jumper. Wade leg targets are not on this link at all |

## Gaps (the spec is silent; a decision was made)

| # | Gap | Evidence | Decision |
|---|---|---|---|
| 5 | Sit-to-stand time is not in `spec.json` | Only MASTER_SPEC 8.1 has "0.8 s each way" | `gen_limits.py` reads the sentence from the prose file and fails loudly if it is missing |
| 6 | Brain-alive line: no polarity, timing or pins | `realtime_controller.link_to_brain`: "plus one hardware brain-alive line" | Active high, pulled down at the spine, 20 ms low = brain lost; ignored in a development build with the jumper. Pins left open |
| 7 | Framing, checksum, sequence numbers, acknowledgement | "USB serial, framed and checksummed" is all the spec says | COBS, CRC-16/CCITT-FALSE, one-byte sequence numbers, 20 ms answer time, 50 ms time-out, two retries |
| 8 | Slow telemetry rate | Spec gives "100 Hz state" only | SENSORS at 10 Hz |
| 9 | The "10 named patterns" of the `light` tool are not named | `body_tools[light].args.pattern`: "one of 10 named patterns" | Ten names derived from the light column of the expression table: SOLID, LEVEL_BAR, TRAVEL, FILL, RIPPLE, FLICKER, BLINK, PULSE, REAR_BAR, SLOW_PULSE (plus OFF). The spec should list them |
| 10 | `go` pace "slow" has no speed | `body_tools[go].args.pace`: "slow / normal" | Left to `bodyd`, which maps pace to `speed_mm_s`; the spine only caps |
| 11 | Thermal step "slow" has no factor | `safety_limits.servo_temperature_C.slow` = 55, action "Slow" | Caps multiplied by 50 %; 3 C hysteresis on every step |
| 12 | Pick-up detection has no figures | `safety_limits.free_fall_or_pick_up`: "Low acceleration for 60 ms, wheel load gone, or a grip touched: wheels off, neck soft, hips hold" | Low acceleration = under 0.5 g; neck soft = N1 and N2 limited to 15 % of stall; released after 1 s with no cause. How wheel load is measured is left open |
| 13 | "No reading" from a cliff sensor while moving | `safety_limits.cliff.no_reading`: "blocks travel" | Treated like a cliff (brake, back off, sit) with its own reason code NO_FLOOR |
| 14 | Cliff and tilt references during a posture change | The spec gives values for sit, stand and tall only | Linear interpolation on the hip angle between the nearest named poses |
| 15 | Which motion the idle rule watches | `safety_limits.idle_rule`: "Sit after 20 s without motion" | Hips and wheels: a standing robot that only moves its head still sits after 20 s |
| 16 | Battery thresholds have no persistence or release | `safety_limits.battery` | 1 s persistence; BATTERY_LOW releases at 20 % or on pad power |
| 17 | Knock "no surface in reach" has no figure | `body_tools[knock].limits` | At least 150 mm of floor confirmed by the depth sensor |
| 18 | Identity memory: contents listed, layout not | `keel_interface.identity_chip.contents`; the CRC-32 variant and byte offsets are not given | Not defined here (it is not on this wire). HELLO_ACK reports type, hardware revision, 8 serial bytes and a status. The host build takes `--body` |
| 19 | Whether the spine can read the stop button | `safety_limits.stop_button`: "No firmware in the path"; `brain.safety_layers`: bodyd refuses motion "when the stop is latched" | Assumed the spine has a sense input on the button; it latches fault STOP_BUTTON so that releasing the button does not restore power until FAULT_CLEAR |
| 20 | Wade commands through the spine | `keel_interface` pin 7: "gait controller on Wade"; no command set is given | Protocol 1.x recognises Wade and never drives it: MOTOR_ENABLE stays low and HIPS and WHEELS commands get ERR_UNSUPPORTED_BODY |
| 21 | Hub motor temperature is not in the thermal ladder | `safety_limits.servo_temperature_C` covers servos | Not handled; only the eight servos are in the ladder |

## Risk in a number the spec fixes

| # | Risk | Evidence | What this package does |
|---|---|---|---|
| 22 | Nuisance sits from heartbeat jitter | `safety_limits.brain_heartbeat.lost_ms` = 100 with a 20 Hz heartbeat: one heartbeat 50 ms late is a lost brain. The brain is a Python process on Linux | Keeps the spec's numbers. PROTOCOL.md asks the brain to hold the gap under 80 ms and lists the measurement as open. If bring-up shows pauses over 50 ms, either the heartbeat moves to a real-time thread or native helper, or the spec's limit is raised |

## Newer evidence that does not change this package

`research/06-actuator-and-price-spot-check.md` lists the wheel motor at 0.25 N-m rated, 0.85 N-m
locked-rotor and about 260 g. `spec.json` `actuators` has 0.2 N-m rated, a 0.25 N-m placeholder for
stall and 250 g. Neither set of figures is used here: the protocol and `limits.json` carry the wheel
speed, acceleration, braking, yaw and travel caps from `safety_limits.wheels`, and no motor torque
or mass. `limits.json` therefore follows `spec.json` and is unaffected by the newer figures.
