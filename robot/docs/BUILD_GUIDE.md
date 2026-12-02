# Build guide: from nothing to the week-12 prototype

**What this means for you.**
- You need three people (mechanical, electronics and firmware, software) for twelve weeks. With three, the spec puts the chance of reaching gliding-and-docking (M3) and demo day (M5) at about 75%, and passing the leg-rig gate by week 10 at about 60% (the spec author's estimates).
- One person can reach a seated talking duck that glides. Paint, self-docking and the leg rig are dropped, and the legs stay in simulation.
- The first two weeks are bench tests of the motors nobody has measured: the wheel hub motor and the leg servo. If the wheel motor fails, a named fallback is declared and the plan carries on.
- Budget about USD 1,565 for the first robot. That is the USD 1,360.84 parts list plus 15% for shipping, duty and mistakes. The leg track adds its own parts (about USD 1,337, estimate) and rented GPU time (about USD 150, estimate).
- The week-12 film shows a wheeled duck. It does not show the physical robot walking.

Sources: [MASTER_SPEC.md](../design/MASTER_SPEC.md) sections 6, 7, 9, 12, 14; [spec.json](../design/spec.json) `plan`, `milestones`, `safety_limits`, `parts`, `electronics`; [SIM_REPORT.md](../sim/SIM_REPORT.md). The parts list is in [BOM.md](BOM.md), the harness in [WIRING.md](WIRING.md). The engineering detail for the people you hire is in the sibling directories: [cad/](../cad/), [drawings/](../drawings/), [sim/](../sim/), [protocol/](../protocol/), [brain/](../brain/), [firmware/](../firmware/) and [persona/](../persona/).

## 1. Who you need

| Role | Letter in the plan | Owns | Leg track share |
|---|---|---|---|
| Mechanical and industrial design | M | CAD, printing, head, neck, torso, chassis tub, shell, paint | About a day a week in weeks 6-8 |
| Electronics and firmware | E | Servo set-up, motor bench, power board, spine firmware, harness, sensors | About a day a week in weeks 1-8 |
| Software and Claude | S | Robot computer, voice loop, body tools, memory, skills, both brain modes | About a day a week in weeks 1-8 |

Long-lead parts are ordered before week 1 (see the ordering plan in [BOM.md](BOM.md)).

## 2. Tools and bench equipment

From MASTER_SPEC section 12: desktop 3D printer, soldering iron, crimper, multimeter, drill, and a bench supply (the one item beyond hand tools; a 12 V 5 A adapter does the same job). The two aluminium keel plates are cut and drilled by hand or ordered laser-cut. No GPU workstation is needed for the wheeled robot.

Also named in the plan and gates (buy or borrow; not priced in the spec):

| Item | Used for | Week |
|---|---|---|
| Servo set-up adapters (Feetech bus adapter, Dynamixel USB adapter) | Servo IDs, baud rate, return delay | 1 (in the parts list) |
| Thermocouples or a probe thermometer | Motor and servo case temperature, 2-hour soak, leg rig | 1, 7, 8 |
| Sound level meter | Motor noise gate (35 dBA at 1 m), fan noise | 1-2, 4 |
| Kitchen or parcel scale | Weighing every group, mass ledger | 5, weekly |
| 2.5 kg dummy mass | The mule | 2 |
| A desk with a square edge, and test edges of 4, 6, 8, 10 mm, cables, rug edge | Edge programme and obstacle course | 7, 8 |
| A force gauge or force plate | Contact forces at bill, elbow, clutch, wheel arch, under a pad | 9 |
| A current meter and the computer's USB device list | Privacy check of the crest switches | 9 |
| Rented GPU time | Leg-track training | From week 1 |
| Linear rail, carriage, ballast | Single-leg test rig (in the Wade parts list) | 6 |

## 3. The week-by-week plan and its gates

The bench gates for the unverified motors come first. Every gate has a pass or fail measurement. "Fallback" is what happens on a fail.

### 3.1 Bench gates for unverified motors (weeks 1-2, and the leg servo as samples arrive)

| Gate | Week | Measurement | Pass | Fallback |
|---|---|---|---|---|
| Hub motor bench (part of G0) | 1 | Hub motor on the bench at 18 V: torque constant, continuous torque with case temperature, speed, noise, protocol | 0.10 N-m continuous, 0.25 N-m for 2 s, 120 rpm, 35 dBA at 1 m | STS3215 in wheel mode with printed 72 mm wheels on the existing bus: about 0.17 m/s, audible, no new electronics |
| Hub motor extras (brief 06 suggestion) | 1 | Behaviour at 9.0, 10.8 and 12.6 V without the boost stage; noise at 1 m at 0.2 m/s; mass | Runs from the pack: the 18 V boost can be removed. Mass at or under 250 g | Keep the boost stage. Listings say 260 g (adds about 20 g) and up to 48 dB(A), conditions unstated |
| STS3215 hold | 1 | Stall torque at 12 V and a 30-minute hold at 0.4 N-m | Holds without overheating (no numeric limit in the spec; log the case temperature) | Rework the neck and hip loads |
| G0: motor gate and mule | 2 | The mule (hub motors, omni tail wheel, spine, inertial and cliff sensors on a flat plate with a 2.5 kg dummy at the true centre of mass) crosses a 6 mm square edge and stops at desk edges | Both | Wheel-mode fallback declared |
| STS3250 bench (leg servo) | 2, or when samples arrive | Stall and rated torque | Spec 4.9 N-m stall, 1.6 N-m rated (brief 06 listings agree). Supply listed 6-12 V against a full pack at 12.6 V: must be settled here | A lighter walking duck, or quasi-direct-drive knees (risk register) |

On wheel-motor figures, the spec and brief 06 differ. The spec assumed 0.2 N-m rated, a 0.25 N-m placeholder peak and 250 g. Listings say 0.25 N-m rated, 0.85 N-m locked-rotor and about 260 g. The spec figures are used here. The bench decides.

### 3.2 All twelve weeks

| Week | Body (core and Glide) | Brain | Leg track | Exit test |
|---|---|---|---|---|
| 1 | E: servo IDs, baud, zero return delay; hub motor and STS3215 bench. M: head and neck CAD, test brackets. Real purchasing basket; parts list reissued from it | S: robot computer set up; Claude Code and the Agent SDK run on it; founder signs in; Remote Control from a phone; a "hello" body tool toggles an LED; account-skill sync tested; Arabic and English speech bake-off. Written question to Anthropic | Simulation toolchain pinned; an open duck gait reproduced in simulation. Four STS3250 samples already ordered | Claude runs on the board; hub motor measured |
| 2 | M and E: the mule. E: spine firmware v0 (two buses at 100 Hz, limit table, heartbeat, limp). M: neck rig on a bench plate | S: body daemon v0 with the kinematic model; voice loop v0 (wake by touch, cloud speech, the small fast model); first latency log | Leg-servo bench built; STS3250 checked when samples arrive | **G0**: motor accepted or fallback declared; five-joint neck follows a pose; first-word latency measured |
| 3 | M: head v1 printed and assembled; crest lever, shutter, rail switches. E: eye firmware; microphones and speaker in the head. Neck cable flex rig started: 20,000 cycles through +/-150 degrees | S: sound-direction gaze; wake-word data including recordings of our own servos | Wade skeleton model in simulation with estimated duck masses | **M1**: talking head on a neck. Head centre of mass within 20 mm of the pitch axis |
| 4 | M: torso v1 and the chassis tub (battery tunnel, keel plates, pads, belly contacts, no drive yet). E: power board; first run on battery; power table measured; low-battery sag test; speaker sweep; fan noise | S: echo cancelling; barge-in with head servos moving; freeze-while-listening; 12 gestures | First policy in simulation | 30-minute conversation on battery with no thermal throttle; barge-in pass or fallback chosen |
| 5 | M and E: pad v1 with contacts, magnet check and e-fuse; seated charging. Every group weighed; mass ledger and centre of mass updated | S: agent session plus reflex path, body tools, safety hook, spoken confirmations, owner unlock, memory files, three skills, owner mode, offline mode v0, custom wake word | Weighed masses into the model; retrain | **M2**: finished-feeling seated companion in both brain modes |
| 6 | M: hips, arms, fenders, tail wheel, stern skeg. E: hub motor bus, 18 V boost and MOTOR_ENABLE; cliff sensors; body-identity chip. First tethered sit, stand and glide | S: go, posture and stop through leases; remote-session disclosure | M: one leg and the rig printed; STS3250 fitted | Sits and stands 50 times |
| 7 | E and S: speed control, odometry, waddle and bank, steady gaze. Edge programme on a desk: square, 30, 60, 80 degree approaches, edge-parallel, reversing and turning at the edge, three speeds | S: come-to-voice, place markers, stuck detection | Rig: 30 minutes of squats under the true one-leg load, 5-minute hold, temperatures logged | Zero falls in at least 400 approaches; steady gaze holds while carried |
| 8 | M and E: pad groove tuning; reed marker; charging while seated. Obstacle course: cables, rug edges, 4, 6, 8, 10 mm edges. Two-hour closed-shell thermal run | S: go-to-pad; the knock end to end with the laptop hook | **L1** leg-rig decision (may slip to week 10) | **M3 / G1**: 50 unattended sit, stand, glide 1 m, turn, dock cycles at 95% or better; thresholds measured; servo cases under 55 C; mixed-use runtime at least 4 h |
| 9 | Safety week: fault injection and force measurements (section 6) | Limit sweep through the tool interface, including asking Claude to drive off the desk. Privacy check with a meter and the USB device list. Hallway test with ten people | Standing and walking policies with pushes, in simulation | **M4**: every row of the safety table demonstrated and logged. This becomes the risk-assessment file |
| 10 | M: looks-like shell v2, sanded and painted; knit sleeve; smoked domes; speculum windows. Images to counsel for a design-rights review before anything is shown publicly | S: 24 sounds; voice chosen. The robot lives in the founder's home with a failure log | Pelvis CAD | The robot looks like the drawings |
| 11 | Soak in the founder's home; top ten fixes. Second unit started by a different person from the assembly guide (three-person team only) | Six demonstrations rehearsed and filmed. Latency at median and 95th percentile over 200 turns. Memory after 8-hour sessions. Real cost per day | Robot software run against the simulated legged body | Measured numbers replace the estimates |
| 12 | Fix list. Internal release: body protocol v0.1, keel drawing, exploded view, as-built parts list | Founder demo; one-page sheet of measured figures | **L2**: simulation video with the real duck's mass; rig video; decision memo on building the Wade hardware | **M5**: demo day |

### 3.3 What the G1 tests should also look for (from the simulation)

The simulation builder ran the design in a physics model, not on hardware. Three findings to add to the week-7 to week-9 tests:

- **Desk edge at 0.35 m/s.** The model stops 0.7 mm from the edge; the spec's own arithmetic gives 2.4 mm. Keep 0.35 m/s only while the depth sensor confirms 300 mm of floor ahead.
- **Knock.** The steady press is 9.1 N (spec 8 N). The impact peaks at 18-31 N, because a torque cap does not limit an impact. Approach slowly for the last 10-15 mm, and measure the peak on a force plate.
- **Side slope.** The robot slides and turns about its free tail wheel at about 20-24 degrees before it tips. The day-one slope is 5 degrees.

## 4. Assembly order: the duck first

The duck core is built and talking before any wheel exists (milestones M1 and M2). Part names are the `parts` names in [spec.json](../design/spec.json); masses are the spec's estimates.

**Step 1. Head (week 3).** `head_frame_speaker_chamber` carries `speaker_driver` (rear compartment, grille at the nape) and `amplifier`. Fit `mic_array`, `camera_module`, `usb_hub_head`, `eye_module_left` and `eye_module_right`, `head_lights_touch`, `crest_lever_assembly` (with its two slide switches and the shutter blade), and `servo_H3_head_roll`. Close with `head_shell` and `bill`. Then do the balance check: the head's centre of mass must be within 20 mm of the pitch axis. The speaker driver position is the trim.

**Step 2. Neck (week 3).** `servo_H1_head_yaw` and `servo_H2_head_pitch` at the top, `neck_upper_link`, `servo_N2_neck_elbow`, `neck_lower_link`. Route `neck_trunk_cable` (8 wires, 400 mm) through the collar, both clutches and the hollow H1 horn, with a service loop at each joint. Pull on `neck_sleeve` last. Start the flex rig on a spare cable before the head is closed.

**Step 3. Torso (week 4).** `torso_frame` with `keel_plate_core` and `keel_connector_core` underneath. Fit `compute_pi5`, `power_board`, `spine_controller_imu`, `servo_N1_neck_base`, `servo_T1_tail` with `tail`, `fan_and_duct`, `depth_sensor`, `touch_and_speculum_lights`, `stop_button_power_usbc`. Run `torso_wiring`, then `torso_shell`.

**Step 4. Seated on the chassis tub (weeks 4-5).** `glide_tub` without drive: `keel_plate_glide`, `battery_bay_and_hatch`, `battery_L`, `belly_contact_board`, `front_pad_left` and `front_pad_right`. Bolt the core to the tub through the keel: four M4 captive screws at 2.0 N-m, two dowels. The duck now runs on battery and charges on the pad. This is M2.

**Step 5. Glide undercarriage (week 6).** `servo_HL_hip_left` and `servo_HR_hip_right`, `swing_arm_left` and `swing_arm_right`, `hub_motor_left` and `hub_motor_right`, `tail_wheel`, `stern_skeg`, `fender_left` and `fender_right`, `bow_skirt_bumper` with `bumper_switches_x2`, `cliff_sensors_x4`, `boost_18v_and_motor_switch`, `glide_board` (identity chip, hold-up capacitors), `glide_wiring`, `glide_fasteners`.

**Step 6. Looks-like shell (week 10).** Shell v2 sanded and painted, knit sleeve, smoked domes, speculum windows.

## 5. First power-on

The spec fixes the bring-up order through the plan: robot computer alone in week 1, spine and servo buses on a bench supply in week 2, the power board and first run on battery in week 4, the undercarriage rail and MOTOR_ENABLE in week 6. The steps below are the procedure for the power board's first run in week 4. The order is our recommendation; the limits are the spec's.

1. **Visual check, no power.** Pack out. Every rail in [WIRING.md](WIRING.md) checked with the multimeter for shorts to ground. Stop button pressed in.
2. **Bench supply, not the pack.** Set 10.8 V (nominal pack voltage), current limit low. Connect at the battery cartridge connector. Measure each converter output with nothing connected downstream: 5V1_PI at 5.1 V, 5V_SERVO and 5V_LOGIC at 5.0 V.
3. **Computer and spine only.** Connect the robot computer and the spine controller. Confirm the brain-to-spine link, the 20 Hz heartbeat and the 100 Hz state frames.
4. **Limit table loaded before any servo is powered.** Confirm the spine has its compiled limit table for the body type. With no undercarriage, or an unknown identity chip, MOTOR_ENABLE must stay low.
5. **Head on 5V_LOGIC.** Hub, microphone board, camera, eyes. Check the crest: flat removes the microphone and camera USB devices from the list; half removes the camera.
6. **Servo rails one at a time, stop button released.** 5V_SERVO (head and tail), then the pack-voltage neck rail. Each servo answers on its bus with the right ID before it is commanded.
7. **Pack instead of the bench supply.** Watch the sag. Sit below 10.2 V under load; rails off at 9.6 V; pack protection at 9.0 V.
8. **Charge only between 0 and 45 C, and never leave the hand-built pack charging unattended.**

## 6. Safety checks before each first motion

Before each joint, wheel or behaviour moves for the first time. The limits are in [spec.json](../design/spec.json) `safety_limits`, enforced by the spine firmware, not by Linux or Claude.

**Every time**
- Stop button tested: pressing it must open MOTOR_ENABLE and both core servo rails. No firmware is in that path.
- Brain heartbeat lost for 100 ms: wheels stop, the robot sits within 1.5 s.
- The spine stops a motion when a command frame is more than 250 ms old.
- One person's hand is near the robot, not on it. Fingers clear of the neck elbow, the wheel arches and the front pads.

**First neck and head motion (weeks 2-3)**
- Range clamp at the joint table less 2 degrees. Speed caps: N1 and N2 150 deg/s; H1 300; H2 and H3 240; T1 400.
- Neck servos at 50% of stall torque; head and tail servos at 0.6 A. Limp within 100 ms of a stall.
- Neck clutch releases at 1.6 N-m when lifted or forced.
- Servo temperature: slow at 55 C, sit at 62 C, cut at 68 C.

**First sit and stand (week 6)**
- Tethered. Hips at 60% of stall standing and 25% retracting; hip speed 90 deg/s.
- Finger under a front pad while sitting: about 10 N (weight on one pad). Wheel retracting into its arch: about 15 N.
- Body identity read and checksum good, or MOTOR_ENABLE stays low.
- Hatch switch: the robot sits before the pack can be withdrawn.

**First glide (week 6)**
- Tethered, on the floor, not on a desk.
- Speed 0.20 m/s; reverse 0.10 m/s; acceleration 0.6 m/s2; brake 2.0 m/s2; turn 90 deg/s; at most 1.0 m per command.
- Tilt more than 15 degrees off the commanded attitude for 100 ms: stop and sit.
- Picked up (low acceleration for 60 ms, wheel load gone, or a grip touched): wheels off.
- Brake ramp: the simulation found that a brake applied all at once lifts the tail at 5.0 m/s2, not the spec's 5.98. Ramp the brake over about 0.2 s, and keep the 2.0 m/s2 cap in every path. If the stronger motor from the brief 06 listing is fitted, the cap matters more.

**First desk work (week 7)**
- Cliff rule: any of the four sensors reads more than 20 mm beyond the floor expected for the pose, for 10 ms. Then brake at 2 m/s2, back off up to 20 mm, sit.
- A sensor that sees no floor (glass, glossy black) blocks travel.
- 0.35 m/s only where the depth sensor confirms 300 mm of floor. At that speed the simulation leaves 0.7 mm of margin.
- Start at 0.20 m/s with someone ready to catch. A fall from a 0.75 m desk is 18.7 J.

**First knock (week 8)**
- N1 capped at 0.48 N-m during the tap. Spec steady force 8 N. The simulation peak is up to 31 N at full neck speed. Approach slowly for the last 10-15 mm, and measure with a force gauge before the knock is filmed.

## 7. The Wade leg track, alongside

| Week | Leg track | Gate |
|---|---|---|
| Before 1 | Four STS3250 samples ordered (resellers were out of stock, unverified) | |
| 1 | Simulation toolchain pinned; an open duck gait reproduced to learn train, export, run | |
| 2 | Leg-servo bench; STS3250 stall and rated torque checked when samples arrive | |
| 3 | Wade skeleton model with estimated duck masses; reference gait | |
| 4-5 | First policy in simulation; weighed masses in; retrain | |
| 6 | One leg and the rig printed; STS3250 fitted | |
| 7 | Rig: 30 minutes of squats under the true one-leg load, 5-minute hold, temperatures logged | |
| 8 (may slip to 10) | Rig decision | **L1 / GL1**: knee case under 60 C after 30 minutes; capped peak at least 2.5 times static; no gear damage on teardown |
| 9 | Standing and walking policies with pushes, in simulation | |
| 10 | Pelvis CAD around the keel plate, the leg pack and the gait controller | |
| 11 | Robot software run against the simulated legged body | |
| 12 | Simulation video with the real duck's mass; rig video; decision memo | **L2 / GL3**: policy tracks 0.10 m/s with full randomisation; robot software runs against the simulated body; pelvis CAD frozen |

After week 12 (estimates): pelvis and both legs built and weigh-in GL2 (at or under 2,800 g) in weeks 13-16; first free steps (L3 / GL4, ten untethered steps carrying the duck) in weeks 18-22; robust flat-floor walking (L4 / GL5) in months 6-9; the owner-fit kit gate (L5 / GL7, 500 hours across 10 homes) in months 12-18. The kit is never pre-sold.

Today's simulation status ([sim/](../sim/)): the Wade model stands; no walking policy has been trained.

## 8. What the week-12 film shows and does not show

| Shown on the real robot | Shown for the legs | Not shown |
|---|---|---|
| A finished-looking duck that sits, stands, glides, waddles, refuses a desk edge, docks itself, holds its gaze while carried, knocks, and talks through Claude in both modes, plus the six demonstrations | The Wade legs walking in simulation with the real duck's weighed mass on top, and one physical leg on the rig squatting the true one-leg load, with its temperature trace | The physical robot walking on legs. First free steps on hardware are estimated for weeks 18-22 |

Shot list: [WEEK_12_FILM.md](WEEK_12_FILM.md).
