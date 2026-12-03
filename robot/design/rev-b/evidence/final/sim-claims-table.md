# Simulation claim table (design/rev-b/sim/SIM_REPORT.md, final run after the audit)

Rows: 51 agrees, 20 not comparable, 1 agrees (exceeds rating), 8 disagrees. The model was not tuned to make any row pass. Every remaining disagreement is

| Claim | Spec | Simulated | Difference | Verdict | Notes and source |
|---|---|---|---|---|---|
| Stand pitch (deg) | 7.01 | 6.88 | -2% | **agrees** |  (`results/sit_stand.json`) |
| Tall pitch (deg) | 12.8 | 12.7 | -1% | **agrees** |  (`results/sit_stand.json`) |
| Hip static torque standing (N-m) | 0.261 | 0.229 | -12% | **agrees** | revision B formula: (contact load - hub motor weight) x lever - arm weight x lever / 2 (`results/sit_stand.json`) |
| Wheel contact load standing, per wheel (N) | 8.12 | 8.13 | +0% | **agrees** |  (`results/sit_stand.json`) |
| Hip peak output torque, sit-stand-tall-sit at the 60 deg/s hip cap, hard-cap mass (N-m) | 0.87 | 0.867 | -0% | **agrees** |  (`results/sit_stand.json`) |
| Hip peak command at the 60 deg/s cap, hard-cap mass, vs the 60% cap at 9.6 V (N-m) | 1.41 | 1.26 | -11% | **agrees** | the command includes the motor's speed-dependent drag; at 90 deg/s it is 1.71 N-m (revision A cap) (`results/sit_stand.json`) |
| Reflex sit from tall at 45 deg/s (s) | - | 0.963 | - | **not comparable** | input to the 1.5 s brain-lost budget (safety_limits.brain_heartbeat) (`results/sit_stand.json`) |
| Tall pose reached (hip deg) | 33 | 32.6 | -1% | **agrees** | revision B: tall = 33 deg, the last angle inside the spine's clamp (`results/sit_stand.json`) |
| Rise at collar, stand (mm) | 16.1 | 15.9 | -1% | **agrees** |  (`results/sit_stand.json`) |
| Rise at collar, tall (mm) | 28.3 | 28.1 | -1% | **agrees** |  (`results/sit_stand.json`) |
| Sit to stand time (s) | - | 0.436 | - | **not comparable** | at the hip speed cap; commanded posture changes take 0.8 s (safety_limits.posture); cap implies 0.39 s (`results/sit_stand.json`) |
| Wheel torque, hard-floor acceleration at 0.6 m/s2 (N-m per wheel) | 0.04 | 0.0413 | +3% | **agrees** | median over the ramp after the first 0.1 s; sim includes the 3% rolling resistance assumption (`results/glide_020.json`) |
| Glide 0.20 m/s: speed tracking error (m/s) | - | -0.00383 | - | **not comparable** | spec states no tracking figure; speed loop gain is an estimate (`results/glide_020.json`) |
| Glide 0.25 m/s: speed tracking error (m/s) | - | -0.00582 | - | **not comparable** | spec states no tracking figure; speed loop gain is an estimate (`results/glide_025.json`) |
| Wheel speed needed at the 0.25 m/s top speed (rpm) | 66.3 | 66.3 | +0% | **agrees** |  (`results/glide_025.json`) |
| Tail swing speed at the 65 deg/s yaw cap (m/s) | 0.181 | 0.184 | +2% | **agrees** | peak yaw rate reached 65 deg/s (`results/turn.json`) |
| Turn on the spot 360 deg: final heading error (deg) | - | -0.12 | - | **not comparable** | no spec figure (`results/turn.json`) |
| Stop distance from 0.20 m/s incl. 45 ms edge-to-brake (mm) | 19 | 19.2 | +1% | **agrees** |  (`results/brake.json`) |
| Stop distance from 0.35 m/s incl. 45 ms edge-to-brake (mm) | 46.4 | 48.4 | +4% | **agrees** |  (`results/brake.json`) |
| Pitch-over (tail lift) deceleration, standing, quasi-static (m/s2) | 5.98 | 5.63 | -6% | **agrees** | deceleration raised slowly; the spec's closed-form case (`results/brake.json`) |
| Pitch-over (tail lift) deceleration, standing, applied as a step (m/s2) | 4.75 | 5 | +5% | **agrees** | unlimited jerk: the compliant hips and neck overshoot; 0.25 m/s2 sweep steps; revision B spec = worst step figure (tall) (`results/brake.json`) |
| Brake margin = pitch-over / 2.0 m/s2 (step), design mass, stand | 2.38 | 2.5 | +5% | **agrees** | revision B states the step (dynamic) margin; the quasi-static closed form is stability.brake_margin_quasi_static (`results/brake.json`) |
| Brake margin (step), worst of hard-cap mass and tall pose | 2 | 2.38 | +19% | **agrees** | spec = rule minimum (2.0) (`results/brake.json`) |
| Planned stop from 0.25 m/s with the brake rate ramped over 0.2 s (mm) | - | 42.8 | - | **not comparable** | emergency stops (cliff, tilt, stop button, brain lost) use the step; step stop 21.4 mm (`results/brake.json`) |
| Hardest stop the motors can make from 0.35 m/s, spec 0.25 N-m placeholder (m/s2) | - | 4.64 | - | **not comparable** | no spec figure; shows whether the wheel motor can pitch the robot over (`results/brake.json`) |
| Braking at 2.0 m/s2 from 0.35: tail load kept (fraction of static) | - | 0.427 | - | **not comparable** | spec gives the margin as a deceleration ratio, not a load (`results/brake.json`) |
| Square edge 4 mm at 0.20 and 0.25 m/s | rated | climbs (spec motor) | - | **agrees** | tyre friction 0.7 assumed; spec motor 0.25 N-m placeholder; listing 0.85 N-m (`results/thresholds.json`) |
| Square edge 6 mm at 0.20 and 0.25 m/s | rated | climbs (spec motor) | - | **agrees** | tyre friction 0.7 assumed; spec motor 0.25 N-m placeholder; listing 0.85 N-m (`results/thresholds.json`) |
| Square edge 8 mm at 0.20 and 0.25 m/s | not rated | climbs (spec motor) | - | **agrees (exceeds rating)** | tyre friction 0.7 assumed; spec motor 0.25 N-m placeholder; listing 0.85 N-m (`results/thresholds.json`) |
| Rounded edge 8 mm at 0.20 and 0.25 m/s | rated | climbs (spec motor) | - | **agrees** | tyre friction 0.7 assumed; spec motor 0.25 N-m placeholder; listing 0.85 N-m (`results/thresholds.json`) |
| Highest square edge climbed at a 0.05 m/s creep, spec motor (mm) | - | 6 | - | **not comparable** | spec step table: friction needed reaches 0.81 at 8 mm and 0.96 at 10 mm against 0.7 assumed (`results/thresholds.json`) |
| Drive torque per wheel for a 4 mm square edge (N-m) | 0.134 | 0.15 | +12% | **agrees** | sim peak includes the impact at speed; spec is quasi-static (`results/thresholds.json`) |
| Drive torque per wheel for a 6 mm square edge (N-m) | 0.162 | 0.188 | +16% | **disagrees** | sim peak includes the impact at speed; spec is quasi-static (`results/thresholds.json`) |
| Drive torque per wheel for a 8 mm square edge (N-m) | 0.184 | 0.224 | +22% | **disagrees** | sim peak includes the impact at speed; spec is quasi-static (`results/thresholds.json`) |
| Slope: first failure (slip, yaw or lift) on the tilt table, any pose and direction, friction 0.5 to 1.5 (deg) | 7 | 14 | +100% | **agrees** | spec = the IMU slope at which the spine stops and sits; failure is 2.0x that (`results/tilt.json`) |
| Side tip angle, sit, static, from the simulated centre of mass and contacts (deg) | 22.7 | 30.2 | +33% | **disagrees** | rigid-body check; tyre-tail tipping line (in sit the servo-held arms keep the tyres loaded, the spec takes the pads) (`results/tilt.json`) |
| Side tilt, sit, contact centres: first failure on the tilt table (deg) | 22.7 | 24.4 | +8% | **agrees** | failure mode: yaw slip (uphill tyre slides, omni tail swings); floor friction 1.5, wheels locked (`results/tilt.json`) |
| Side tip angle, sit, full tyre and pad width (deg) | - | 29.5 | - | **not comparable** | spec states only the conservative contact-centre reading (`results/tilt.json`) |
| Rear (nose-up) tip angle, sit (deg) | - | 32.7 | - | **not comparable** | no spec figure (`results/tilt.json`) |
| Side tip angle, stand, static, from the simulated centre of mass and contacts (deg) | 26 | 26.8 | +3% | **agrees** | rigid-body check; tyre-tail tipping line (in sit the servo-held arms keep the tyres loaded, the spec takes the pads) (`results/tilt.json`) |
| Side tilt, stand, contact centres: first failure on the tilt table (deg) | 26 | 21.8 | -16% | **disagrees** | failure mode: yaw slip (uphill tyre slides, omni tail swings); floor friction 1.5, wheels locked (`results/tilt.json`) |
| Side tip angle, stand, full tyre and pad width (deg) | - | 24.9 | - | **not comparable** | spec states only the conservative contact-centre reading (`results/tilt.json`) |
| Rear (nose-up) tip angle, stand (deg) | - | 29.4 | - | **not comparable** | no spec figure (`results/tilt.json`) |
| Side tip angle, tall, static, from the simulated centre of mass and contacts (deg) | 23.3 | 24.4 | +5% | **agrees** | rigid-body check; tyre-tail tipping line (in sit the servo-held arms keep the tyres loaded, the spec takes the pads) (`results/tilt.json`) |
| Side tilt, tall, contact centres: first failure on the tilt table (deg) | 23.3 | 20.1 | -14% | **agrees** | failure mode: yaw slip (uphill tyre slides, omni tail swings); floor friction 1.5, wheels locked (`results/tilt.json`) |
| Side tip angle, tall, full tyre and pad width (deg) | - | 23.1 | - | **not comparable** | spec states only the conservative contact-centre reading (`results/tilt.json`) |
| Rear (nose-up) tip angle, tall (deg) | - | 28.2 | - | **not comparable** | no spec figure (`results/tilt.json`) |
| Edge stop at the revision B speed rules, every approach, nominal and worst case | stops on the desk | stops on the desk in every case | - | **agrees** | see results/cliff.json (`results/cliff.json`) |
| Wheel axle to desk edge, square-on stop from 0.20 m/s, cliff sensors only, nominal (mm) | 25.9 | 25.9 | +0% | **agrees** |  (`results/cliff.json`) |
| Wheel axle to desk edge, square-on stop from 0.35 m/s, cliff sensors only, nominal (mm) | 2.4 | -3.62 | -251% | **disagrees** | revision A's figure (40 mm lead less the 37.6 mm stop); 0.35 m/s is no longer a permitted speed in revision B (`results/cliff.json`) |
| Edge margin, worst case forward at the cliff-only cap (design/cap mass, friction 0.5-1.0, worst phase, square/45/70 deg) (mm) | 15 | 20.1 | +34% | **agrees** | spec = rule minimum; worst: stand 0.20 m/s 70 deg (`results/cliff.json`) |
| Edge margin, worst case reversing at the reverse cap (mm) | 10 | 10.1 | +1% | **agrees** | spec = rule minimum (stern lead 18 mm); worst: 0.05 m/s 0 deg (`results/cliff.json`) |
| Edge margin, worst case at the floor-confirmed cap with the depth-sensor rule (mm) | 15 | 25.5 | +70% | **agrees** | spec = rule minimum; pose stand; depth sensor modelled as rays, figures assumed (`results/cliff.json`) |
| Edge margin at the floor-confirmed cap (0.25 m/s) if the depth sensor wrongly confirms floor (single fault), worst case (mm) | 10 | 17.5 | +75% | **agrees** | spec = rule minimum; cliff sensors alone; at 0.35 m/s (revision A) the same case gives -1.6 mm (`results/cliff.json`) |
| Turn on the spot at the 65 deg/s yaw cap over a desk edge: worst contact-to-edge margin (mm) | 11.6 | 17.2 | +49% | **agrees** | closed form takes the tail as braking at 2.0 m/s2 (conservative); rule 10 mm; worst of 40 runs (`results/spin_edge.json`) |
| Same at revision A's 90 deg/s (mm) | - | 9.49 | - | **not comparable** | revision A comparison; rule 10 mm (`results/spin_edge.json`) |
| Fast nod while gliding: body pitch disturbance (deg) | - | 0.0856 | - | **not comparable** | spec states the gesture is allowed but gives no figure; tail load min 1.0 N (never lifts if > 0) (`results/neck_while_gliding.json`) |
| Knock, revision A method (N1 at 150 deg/s, 0.48 N-m cap, model contact 10 ms): impact peak (N) | 8 | 32.3 | +304% | **disagrees** | not permitted in revision B; with the TPU 95A stiffness estimate the same tap peaks at 94 N (`results/knock.json`) |
| Knock (rev B): held force at the bill tip (N) | 8 | 6.45 | -19% | **agrees** | spec = held-force limit; N1 capped at 0.48 N-m, 3.0 deg past contact (`results/knock.json`) |
| Knock (rev B): impact peak at the final-approach speed, soft cap (N) | 12 | 6.47 | -46% | **agrees** | spec = impact limit; tip stiffness 30000 N/m and damping ratio 0.50 are estimates; effective mass at the tip 2.09 kg (reflected rotor inertia 0.028 kg m2, unverified) (`results/knock.json`) |
| Knock (rev B): impact peak, worst of tip 3x stiffer and light damping (N) | 12 | 8.39 | -30% | **agrees** | sensitivity to the two contact estimates (`results/knock.json`) |
| Knock (rev B): bill tip speed at contact (m/s) | 0.025 | 0.0223 | -11% | **agrees** |  (`results/knock.json`) |
| Knock without the soft cap (TPU 95A tip, rev B approach) (N) | - | 21.4 | - | **not comparable** | why the soft cap is required (`results/knock.json`) |
| Knock fault case: final approach at the 150 deg/s N1 cap, soft cap (N) | - | 18 | - | **not comparable** | if the gesture speed cap were not applied; the spine enforces it (`results/knock.json`) |
| N1 worst static torque (N-m) | 0.488 | 0.504 | +3% | **agrees** |  (`results/static_torques.json`) |
| N2 worst static torque (N-m) | 0.224 | 0.238 | +6% | **agrees** |  (`results/static_torques.json`) |
| N1 torque at the neutral S-pose (N-m) | 0.03 | 0.0316 | +5% | **agrees** | small number; agrees if within 0.01 N-m (`results/static_torques.json`) |
| N1 torque, 20 deg lean (N-m) | 0.167 | 0.143 | -15% | **agrees** |  (`results/static_torques.json`) |
| H2 worst static torque (N-m) vs spec at a 15 mm offset | 0.039 | 0.0264 | -32% | **agrees** | model head centre of mass is 9.5 mm from the H2 axis (parts table) (`results/static_torques.json`) |
| N1 margin after the 50% cap at 12 V | 3.01 | 2.92 | -3% | **agrees** |  (`results/static_torques.json`) |
| Wade ready stance holds, every joint inside its 80% cap (largest fraction of cap) | - | 0.0957 | - | **not comparable** | spec states the stance; largest share: knee_left (`results/wade_ready.json`) |
| Wade knee torque in the ready stance, per knee, double support (N-m) | 0.424 | 0.375 | -12% | **agrees** | spec gives 0.848 N-m for the whole robot on one knee (brief 02 formula); half of it is the even double-support share (`results/wade_ready.json`) |
| Wade double-leg squat to 91 deg: knee torque per knee (N-m) | 0.6 | 0.539 | -10% | **agrees** | spec 1.199 N-m is the whole robot on one knee at 90 deg; half is the double-support share (`results/wade_squat_double.json`) |
| Single-leg rig: knee static torque at 90 deg (N-m) | 1.2 | 0.873 | -27% | **disagrees** | rig load 2.66 kg; spec formula puts it all on the knee; in the sim hip 0.11 and ankle 0.59 N-m share it (`results/wade_squat_rig.json`) |
| Single-leg rig: knee capped peak / static at 90 deg (pass if >= 2.5) | 2.5 | 4.49 | +80% | **agrees** | rig pass rule; sim cap at 12 V (80% of the STS3250 stall in the spec) (`results/wade_squat_rig.json`) |
| Single-leg rig: ankle peak torque in the 0.5 Hz squat (N-m) | 1.46 | 1.12 | -23% | **agrees** | spec max demand includes toe loading; agrees if at or under (`results/wade_squat_rig.json`) |
| Single-leg rig: knee peak command in the 0.5 Hz squat (N-m) | 1.2 | 1.96 | +64% | **disagrees** | command includes the motor drag at speed; output peak 1.24 N-m (`results/wade_squat_rig.json`) |
| Wade rear tip angle, double support (deg) | 10.7 | 10.8 | +1% | **agrees** |  (`results/wade_tilt.json`) |
| Wade front tip angle, double support (deg) | 15 | 15.4 | +3% | **agrees** |  (`results/wade_tilt.json`) |
| Wade side tip angle, double support (deg) | 18.1 | 18.8 | +4% | **agrees** |  (`results/wade_tilt.json`) |
