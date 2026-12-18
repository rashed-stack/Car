# Build guide: from nothing to the week-12 prototype

**What this means for you.**
- You need three people (mechanical, electronics and firmware, software) for twelve weeks. With three, the spec puts the chance of reaching gliding-and-docking (M3) and demo day (M5) at about 75%, and passing the leg-rig gate by week 10 at about 60% (the spec author's estimates).
- One person can reach a seated talking duck that glides. Paint, self-docking and the leg rig are dropped, and the legs stay in simulation.
- The first two weeks are bench tests of the motors nobody has measured: the wheel hub motor and the leg servo. If the wheel motor fails, a named fallback is declared and the plan carries on.
- Budget about USD 1,580 for the first robot. That is the USD 1,376.84 parts list plus 15% for shipping, duty and mistakes, rounded to USD 10 (revision C adds two side edge sensors, USD 16). The leg track adds its own parts (about USD 1,337, estimate) and rented GPU time (about USD 150, estimate). The week-11 second unit (three-person team only) is a second parts list, about USD 1,580 again, and the bench equipment in section 2 is not priced; see [BUSINESS.md](BUSINESS.md) section 6 for the whole twelve-week cash.
- The week-12 film shows a wheeled duck. It does not show the physical robot walking, and the leg segment stays internal.
- Revision C of the design rests on a few things only a bench can prove: how fast the six edge sensors react (the design assumes at most 55 ms from an edge to the brake), where each one first sees a drop, how the wheel motor behaves on the bare battery, how loud it is and how far the robot coasts after the stop button, whether the real neck is free of collisions over its safe range, how stiff the bill tip is, and how slippery real desks are. Section 6.1 lists these tests, with the week each one runs and what to do if it fails.
- Revision C rules to build in from the first glide: 0.15 m/s on the edge sensors alone, 0.18 m/s only with the floor confirmed; no driving in the tall pose; reversing only by retracing the path just driven; the robot is 204 mm wide over its side sensors. The knock stays switched off until the week-7 bench passes. Brain lost to seated in at most 1,400 ms. The stop button cuts power and the robot coasts (decision 38).
- Open choices: 38 founder decisions, each with a decide-by week ([FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)). Build the safe answer for each; it is the default.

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
| A real Micro-Fit 3.0 housing and header (since revision B) | Checking the keel connector layout before the plates are cut | 0-3 |
| A tilting board with an angle gauge, and samples of the real floors and desk tops (since revision B) | Floor friction behind the slope rule | 8 |
| A fast camera or a logic-analyser trace of the brake line (since revision B) | Edge-to-brake timing of the cliff sensors | 2, 7 |
| Contact paint or a thin feeler (since revision B) | Week-2 neck rig: proving the safe range is free of contact | 2 |
| A drive for the neck-cable flex rig (a spare servo or small geared motor, with a cycle counter) | 20,000 cycles of the neck cable through +/-150 degrees | 3 |
| A fire-safe charging tray | Charging the hand-built pack while someone is present (home-soak charging in FOUNDER_DECISIONS.md) | 6 |

## 3. The week-by-week plan and its gates

The bench gates for the unverified motors come first. Every gate has a pass or fail measurement. "Fallback" is what happens on a fail.

### 3.1 Bench gates for unverified motors (weeks 1-2, and the leg servo as samples arrive)

| Gate | Week | Measurement | Pass | Fallback |
|---|---|---|---|---|
| Hub motor bench (part of G0) | 1 | Hub motor on the bench at 18 V: torque constant, continuous torque with case temperature, speed, noise, protocol | 0.10 N-m continuous, 0.25 N-m for 2 s, 120 rpm, 35 dBA at 1 m | STS3215 in wheel mode with printed 72 mm wheels on the existing bus: about 0.17 m/s, audible, no new electronics |
| Hub motor low-voltage, noise and mass (part of G0; in the spec since revision B) | 1 | Each motor without the 18 V boost stage at 9.0, 10.8 and 12.6 V: no-load rpm, rpm at 0.10 N-m, any drive fault. Sound level at 1 m with the robot (or the mule) gliding at 0.15 m/s (the revision C forward cap) on a hard floor, background under 25 dB(A). Weigh each motor | The boost may be removed only if 0.18 m/s (47.75 rpm, the revision C floor-confirmed cap) holds at 10.2 V under 0.10 N-m. Noise at most 35 dB(A). Mass at most 260 g | Keep the boost stage. Listings give up to 48 dB(A), conditions unstated: noise is the likeliest reason to fail G0; then the wheel-mode fallback |
| STS3215 hold | 1 | Stall torque at 12 V and a 30-minute hold at 0.4 N-m | Holds without overheating (no numeric limit in the spec; log the case temperature) | Rework the neck and hip loads |
| G0: motor gate and mule | 2 | The mule (hub motors, omni tail wheel, spine, inertial and cliff sensors on a flat plate with a 2.5 kg dummy at the true centre of mass) crosses a 6 mm square edge and stops at desk edges | Both | Wheel-mode fallback declared |
| STS3250 bench (leg servo) | 2, or when samples arrive | Stall and rated torque | Spec 4.9 N-m stall, 1.6 N-m rated (brief 06 listings agree). Supply listed 6-12 V against a full pack at 12.6 V: must be settled here | A lighter walking duck, or quasi-direct-drive knees (risk register) |

On wheel-motor figures, the spec and brief 06 differ on torque. The spec keeps its cautious assumptions, 0.2 N-m rated and a 0.25 N-m placeholder peak; listings say 0.25 N-m rated and 0.85 N-m locked-rotor. Revision B takes the listed mass, 260 g. The bench decides. A stronger motor does not mean harder braking: the spine caps braking at 2.0 m/s2 whatever the motor can do, because the listed 0.85 N-m could brake at about 5.6 m/s2 and tip the robot onto its bow.

### 3.2 All twelve weeks

| Week | Body (core and Glide) | Brain | Leg track | Exit test |
|---|---|---|---|---|
| 1 | E: servo IDs, baud, zero return delay; hub motor and STS3215 bench. M: head and neck CAD, test brackets. Real purchasing basket; parts list reissued from it | S: robot computer set up; Claude Code and the Agent SDK run on it; founder signs in; Remote Control from a phone; a "hello" body tool toggles an LED; account-skill sync tested; Arabic and English speech bake-off. Written question to Anthropic | Simulation toolchain pinned; an open duck gait reproduced in simulation. Four STS3250 samples already ordered | Claude runs on the board; hub motor measured |
| 2 | M and E: the mule. E: spine firmware v0 (two buses at 100 Hz, limit table, heartbeat, limp). M: neck rig on a bench plate; it drives the real neck and head to the edges of the revision C safe range (section 6.1) | S: body daemon v0 with the kinematic model; voice loop v0 (wake by touch, cloud speech, the small fast model); first latency log | Leg-servo bench built; STS3250 checked when samples arrive | **G0**: motor accepted or fallback declared; five-joint neck follows a pose; first-word latency measured |
| 3 | M: head v1 printed and assembled; crest lever, shutter, rail switches. E: eye firmware; microphones and speaker in the head. Neck cable flex rig started: 20,000 cycles through +/-150 degrees | S: sound-direction gaze; wake-word data including recordings of our own servos | Wade skeleton model in simulation with estimated duck masses | **M1**: talking head on a neck. Head centre of mass within 20 mm of the pitch axis |
| 4 | M: torso v1 and the chassis tub (battery tunnel, keel plates, pads, belly contacts, no drive yet). E: power board; first run on battery; power table measured; low-battery sag test; speaker sweep; fan noise | S: echo cancelling; barge-in with head servos moving; freeze-while-listening; 12 gestures | First policy in simulation | 30-minute conversation on battery with no thermal throttle; barge-in pass or fallback chosen |
| 5 | M and E: pad v1 with contacts, magnet check and e-fuse; seated charging. Every group weighed; mass ledger and centre of mass updated | S: agent session plus reflex path, body tools, safety hook, spoken confirmations, owner unlock, memory files, three skills, owner mode, offline mode v0, custom wake word | Weighed masses into the model; retrain | **M2**: finished-feeling seated companion in both brain modes |
| 6 | M: hips, arms, fenders, tail wheel, stern skeg. E: hub motor bus, 18 V boost and MOTOR_ENABLE; cliff sensors; body-identity chip. First tethered sit, stand and glide | S: go, posture and stop through leases; remote-session disclosure | M: one leg and the rig printed; STS3250 fitted | Sits and stands 50 times |
| 7 | E and S: speed control, odometry, steady gaze (waddle and bank are deferred in revision B). Edge-to-brake timing measured first (section 6.1). Edge programme on a desk: square, 30, 60, 80 degree approaches, edge-parallel, reversing and turning at the edge, three speeds | S: come-to-voice, place markers, stuck detection | Rig: 30 minutes of squats under the true one-leg load, 5-minute hold, temperatures logged | Zero falls in at least 400 approaches; steady gaze holds while carried |
| 8 | M and E: pad groove tuning; reed marker; charging while seated. Obstacle course: cables, rug edges, 4, 6, 8, 10 mm edges. Two-hour closed-shell thermal run | S: go-to-pad; the knock end to end with the laptop hook | **L1** leg-rig decision (may slip to week 10) | **M3 / G1**: 50 unattended sit, stand, glide 1 m, turn, dock cycles at 95% or better (unattended = nobody touches or helps the robot; a person stays in the room while the hand-built pack charges); thresholds measured; servo cases under 55 C; mixed-use runtime at least 4 h |
| 9 | Safety week: fault injection and force measurements (section 6) | Limit sweep through the tool interface, including asking Claude to drive off the desk. Privacy check with a meter and the USB device list. Hallway test with ten people | Standing and walking policies with pushes, in simulation | **M4**: every row of the safety table demonstrated and logged. This becomes the risk-assessment file |
| 10 | M: looks-like shell v2, sanded and painted; knit sleeve; smoked domes; speculum windows. Images to counsel for a design-rights review before anything is shown publicly | S: 24 sounds; voice chosen. The robot lives in the founder's home with a failure log. Charging rule for the home soak: the home-soak charging question in [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md) (a certified catalogue pack, or charging only while someone is present, on a fire-safe tray) | Pelvis CAD | The robot looks like the drawings |
| 11 | Soak in the founder's home; top ten fixes. Second unit started by a different person from the assembly guide (three-person team only) | Six demonstrations rehearsed and filmed. Latency at median and 95th percentile over 200 turns. Memory after 8-hour sessions. Real cost per day | Robot software run against the simulated legged body | Measured numbers replace the estimates |
| 12 | Fix list. Internal release: body protocol v0.1, keel drawing, exploded view, as-built parts list | Founder demo; one-page sheet of measured figures | **L2**: simulation video with the real duck's mass; rig video; decision memo on building the Wade hardware | **M5**: demo day |

### 3.3 What the G1 tests should also look for (from the simulation)

The simulation builder ran revision C in a physics model, not on hardware ([SIM_REPORT.md](../sim/SIM_REPORT.md)). Revision B broke some of its own rules in the model; revision C changed the rules (retrace-only reversing, no driving tall, slope mode, a slower knock approach, six edge sensors) and the re-run model now agrees with every safety row but one ([SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) sections A6 and A6b). What the week-7 to week-9 tests must confirm:

- **Desk edge.** In the model, the closest a wheel centre comes to the edge, worst over mass, tyre friction, a 60 ms edge-to-brake time and a 25 degree sensor cone: forward at the cliff-only cap, every approach angle, closest 15.53 mm (rule 15 mm); when the depth sensor wrongly confirms floor, closest 12.16 mm (rule 10). Retracing the path backwards: closest 17.5 mm (rule 10). Turning on the spot at every approach angle of the tail: closest 15.2 mm (rule 10 mm). The one row that breaks its rule is the shelf back-off with no retrace allowance, 8.6 mm against 10; it stays switched off. Run the week-7 edge programme with a catch tray below the edge, and measure the edge-to-brake time and each sensor's first drop reading first.
- **Knock.** 7.74 N held and 8.39 N at impact in the model, against limits of 8 N held and 12 N at impact, with the surface anywhere within 10 mm of the depth sensor's estimate. That needs the slow last 25 mm, the 0.40 N-m neck cap and the silicone tip cap. A tip much stiffer than estimated would break the impact limit, so the knock stays off until the week-7 bench measures the tip; confirm on a force plate in week 9, including a surface set higher than the sensor's estimate.
- **Side slope.** The robot slides and turns about its free tail wheel before it tips. Held on a slope with the wheels braked, the model slides at 14 / 12 / 9.25 degrees at floor friction 0.5 / 0.4 / 0.3. The slope rule stops and sits above 7 degrees, and slope mode (from 2 degrees) slows the robot and caps the brake at 1.8 m/s2, so braking facing downhill the margin falls to 2.14 facing down a 7 degree slope (rule 2). Desks with friction under 0.3 are outside the rating; measure the friction of the floors and desks the robot will use.

## 4. Assembly order: the duck first

The duck core is built and talking before any wheel exists (milestones M1 and M2). Part names are the `parts` names in [spec.json](../design/spec.json); masses are the spec's estimates. Revision B repacked the head and respaced the neck so every part fits inside its shell; the 3D model ([cad/](../cad/)) and the drawings ([drawings/](../drawings/)) show the revision C layout.

**Step 1. Head (week 3).** The revision B head is 130 mm long, 98 mm wide and 88 mm tall: 10 mm longer at the back and 4 mm taller than revision A, with the same face, eyes and bill. `head_frame_speaker_chamber` now has a full-width speaker chamber behind the eyes (61.4 cc after the speaker in the CAD; spec 60 cc). Fit `speaker_driver` at the back of the chamber, with its grille at the nape. Stand `amplifier` and `usb_hub_head` on edge on the right inner wall. The camera is now a **split module**: the small `camera_module` (sensor and lens, about 10 mm cube) sits at the brow behind a 10 mm window, on a flex cable to `camera_bridge_board` on the left inner wall. Fit `mic_array` (5 mm lower than in revision A), `eye_module_left` and `eye_module_right`, `head_lights_touch`, and `crest_lever_assembly` in its housing in the crown. The crest's cam pulls a 1 mm shutter slide open over the camera with a steel wire in a plastic sleeve; a spring closes it, so a broken wire leaves the camera covered. The wire, slide and spring are not in the 3D model: build and test them by hand. Fit `servo_H3_head_roll` (moved forward) and close with `head_shell` and `bill`. The bill's tip gets a bonded silicone cap, Shore 30A, 4 mm thick: the knock's impact limit depends on it. Then do the balance check: the head's centre of mass must be within 20 mm of the pitch axis. The speaker driver position is the trim.

**Step 2. Neck (week 3).** `servo_H1_head_yaw` and `servo_H2_head_pitch` at the top (the H2 servo now lies toward the back of the head, clear of the roll servo), `neck_upper_link` (57.4 mm between pivots), `servo_N2_neck_elbow`, `neck_lower_link` (62.6 mm). The neck base pivot is 7 mm lower than in revision A, and a 48 mm trough runs down the chest under the knit gaiter so the neck can lean forward. The neutral S-pose is neck base -13.3 degrees, elbow +25.3. Route `neck_trunk_cable` (8 wires, 400 mm) through the collar, both clutches and the hollow H1 horn, with a service loop at each joint. Pull on `neck_sleeve` last. Start the flex rig on a spare cable before the head is closed. Before the head goes on the robot, run the week-2 neck rig test (section 6.1).

**Step 3. Torso (week 4).** `torso_frame` with `keel_plate_core` and `keel_connector_core` underneath. Fit `compute_pi5`, `power_board`, `spine_controller_imu`, `servo_N1_neck_base`, `servo_T1_tail` with `tail` (the tail servo and the stop button sit further forward than in revision A), `fan_and_duct`, `depth_sensor` (its board stands upright in the bow, facing forward, tilted 25 degrees down), `touch_and_speculum_lights`, `stop_button_power_usbc`. Run `torso_wiring`, then `torso_shell`.

**Step 4. Seated on the chassis tub (weeks 4-5).** `glide_tub` without drive: `keel_plate_glide`, `battery_bay_and_hatch`, `battery_L`, `belly_contact_board`, `front_pad_left` and `front_pad_right`. Before the keel plates are cut, check the connector layout against a real housing (section 6.1 and [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md), decision 13). Bolt the core to the tub through the keel: four M4 captive screws at 2.0 N-m, two dowels. The duck now runs on battery and charges on the pad. This is M2.

**Step 5. Glide undercarriage (week 6).** `servo_HL_hip_left` and `servo_HR_hip_right` (range -14 to +35 degrees), `swing_arm_left` and `swing_arm_right`, `hub_motor_left` and `hub_motor_right`, `tail_wheel`, `stern_skeg`, `fender_left` and `fender_right`, `bow_skirt_bumper` (narrowed to fit between the wheels) with `bumper_switches_x2`, `cliff_sensors_x4` (six sensors in revision C despite the part name: two at the bow, two at the stern and one on an outrigger bracket on each side), `boost_18v_and_motor_switch` (now on the hull floor between the hip servos), `glide_board` (identity chip with a CRC-32 checksum, hold-up capacitors; now on edge along the right hull wall), `glide_wiring`, `glide_fasteners`.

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
8. **Charge only between 0 and 45 C, and never leave the hand-built pack charging unattended.** The robot docks itself, so "unattended" applies to it too: while the hand-built pack is fitted, someone stays in the room whenever it is on its pad, and the pad sits on a fire-safe tray. This holds during the gate G1 docking cycles and the weeks 10-11 home soak (home-soak charging in FOUNDER_DECISIONS.md).

## 6. Safety checks before each first motion

Before each joint, wheel or behaviour moves for the first time. The limits are in [spec.json](../design/spec.json) `safety_limits` (revision C), enforced by the spine firmware, not by Linux or Claude. See [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) for the full table and the evidence.

**Every time**
- Stop button tested: pressing it must open MOTOR_ENABLE and both core servo rails. No firmware is in that path. Releasing it must not restart motion until a fault-clear command. Pressing it while gliding cuts the hub motors' power: the robot coasts to a stop with no brake (decision 38); note the coasting distance on the floor.
- Brain heartbeat lost for 100 ms: wheels stop, the robot sits within 1.5 s (revision C budget: brain lost to seated in at most 1,400 ms).
- The spine stops a motion when a command frame is more than 250 ms old.
- One person's hand is near the robot, not on it. Fingers clear of the neck elbow, the wheel arches and the front pads.

**First neck and head motion (weeks 2-3)**
- Range clamp at the joint table less 2 degrees. Revision C ranges: neck base -50 to +75, neck elbow -45 to +90, head turn -150 to +150, head pitch -30 to +35, head roll -20 to +20 degrees. In the revision C 3D model head pitch is free over its whole range, -30 to 35 degrees.
- In normal builds the spine accepts a neck or head position only inside the safe range (neck base -46 to 73, elbow 10 to 60, the two together at most 106; head turn up to 148, roll up to 18; head pitch from -28 up to 29 at centre, a limit that falls as the head turns or rolls). Test that a position outside it is refused (OUT_OF_ENVELOPE) before any gesture runs.
- Speed caps: N1 and N2 150 deg/s; H1 300; H2 and H3 240; T1 400.
- Neck servos at 50% of stall torque; head and tail servos at 0.6 A. Limp within 100 ms of a stall.
- Neck clutch releases at 1.6 N-m when lifted or forced.
- Servo temperature: slow at 55 C, sit at 62 C, cut at 68 C.

**First sit and stand (week 6)**
- Tethered. Hips at 60% of stall standing and 25% retracting. Hip speed cap 60 deg/s; sit, stand and tall run at 29.5 deg/s (0.8 s each way); safety sits at 45 deg/s.
- Tall is hip 33 degrees, which is exactly the last angle the clamp allows: no margin is left (not changed in revision C). The wheels never move in tall: the spine refuses wheel commands until the robot lowers to stand.
- Wheel hold: during every hip move the spine holds each drive wheel still in the world. Check on the floor that sit, stand and tall do not roll the robot along.
- Finger under a front pad while sitting: about 10 N (weight on one pad). Wheel retracting into its arch: about 15 N.
- Body identity read and CRC-32 checksum good, or MOTOR_ENABLE stays low.
- Hatch switch: the robot sits before the pack can be withdrawn.

**First glide (week 6)**
- Tethered, on the floor, not on a desk.
- Speed 0.15 m/s; reverse 0.05 m/s and only by retracing the path just driven (at most 200 mm, heading held within 3 degrees); acceleration 0.6 m/s2; brake 2.0 m/s2 on every path (1.8 in slope mode); turn on the spot 50 deg/s; arcs at 30 deg/s; at most 1.0 m per command. Test that a free reverse command is refused (REVERSE_NOT_RETRACE).
- Emergency stops brake at once; planned stops ramp the brake over 0.2 s. Check both: the simulation found a brake applied at once lifts the tail at 4.95 m/s2 standing (brake margin 2.48 on level ground, rule at least 2.0; with slope mode it falls to 2.14 facing down a 7 degree slope).
- Tilt more than 15 degrees off the commanded attitude for 100 ms: stop and sit. Slope above 7 degrees for 0.5 s: stop and sit. From 2 degrees slope mode caps forward speed at 0.12 m/s.
- Picked up (low acceleration for 60 ms, wheel load gone, or a grip touched): wheels off.

**First desk work (week 7)**
- Measure the edge-to-brake time first (section 6.1). Until it is measured, treat every edge margin as unproven.
- Cliff rule: any of the six sensors reads more than 20 mm beyond the floor expected for the pose, confirmed by two readings 10 ms apart. Then brake at 2 m/s2, back off up to 20 mm (standing only, inside the retrace allowance), sit with the wheels held. A sensor that sees no floor (glass, glossy black), or whose reading goes stale, counts as a cliff.
- The 0.18 m/s top speed only where the depth sensor confirms 300 mm of flat floor; when confirmation is lost the robot brakes to 0.15 m/s.
- Required gap between wheel centre and edge after the stop: at least 15 mm forward, 10 mm reversing and turning, 10 mm with the depth sensor failed.
- Start at 0.15 m/s with someone ready to catch, on a desk with a square edge and a surface that is not slippery (the desk rating). A fall from a 0.75 m desk is 18.6 J.

**First knock (week 8, only after the week-7 bill-tip bench passes)**
- The knock ships disabled. Enable it only when the week-7 bench has measured the bill-tip stiffness and the re-run model keeps both limits.
- Knock profile: move to the knock pose with the bill 25 mm above the surface; the last 25 mm at the neck base's 10 deg/s or less with N1 capped at 0.40 N-m all the way down; press at most 3 degrees past contact; lift at once; at most 5 taps. Refused unless the depth sensor sees a surface in reach.
- Limits: 8 N held, 12 N at impact. Silicone cap on the bill tip fitted. Measure with a force gauge before the knock is filmed.

### 6.1 Bench tests revision C depends on

Revision C's limits were set in simulation. These tests turn its assumptions into measurements. Each one has a pass rule and a named action if it fails.

| Test | Week | What is measured | Pass | If it fails |
|---|---|---|---|---|
| Keel connector housing | 0-3 | A real Micro-Fit 3.0 housing and header against the drawn layout: 3.0 mm pitch, two rows of seven, pin 1 at (9.0, 24.5) mm, inside the 24 x 12 mm window | Fits with the drawn positions | Redraw the layout before the keel plates are cut; the founder approves the change (decision 13) |
| Hub motor low-voltage and noise (gate G0) | 1 | Section 3.1: runs at 9.0, 10.8 and 12.6 V without the boost; noise at 1 m at 0.15 m/s; mass; coast-down distance from 0.15 and 0.18 m/s with the motor power cut (decision 38) | 47.75 rpm (0.18 m/s) at 10.2 V under 0.10 N-m to drop the boost; at most 35 dB(A); at most 260 g | Keep the boost; on noise, the wheel-mode fallback |
| Week-2 neck rig: safe range | 2 | The real five-joint neck and a printed head driven slowly along the edges and corners of the safe range, and through the tuck, preen and knock paths, with a thin feeler or contact paint on the head and links | No contact anywhere inside the range | Shrink the range in the spec and re-run the CAD check; never widen it without one |
| Brain heartbeat gaps | 3 (gate M1) | Longest gap between heartbeats on the robot computer under load (20 a second) | Under 80 ms (pauses over 50 ms move the heartbeat to a dedicated thread) | Fix before any wheel moves; the 100 ms limit is not raised |
| Edge-sensor timing | 2 on the mule, then 7 | Time from the wheel crossing a desk edge to the brake starting, with the real cliff sensors (two readings 10 ms apart) and spine; repeat at several sampling phases; drive each sensor type slowly over a square edge and record where it first reports the drop | Worst case 55 ms or less (the margins were simulated at 60 ms), and each sensor reports within its spot radius past the edge | Re-derive the speed caps in the simulation before the robot drives near an edge |
| Edge programme | 7 | Section 3.2: at least 400 approaches, including retracing and turning at the edge, plus a 3 mm chamfered edge | Zero falls; gaps at or above 15 / 10 / 10 mm | Lower the speed caps; do not film shot 1 |
| Floor friction for the slope rule | 8 (gate G1 tilt test) | Tilt the standing and tall robot sideways on each real surface (desk, wood, tile, laminate, rug) until it slides; record the angle | First slide well above 7 degrees on every surface (the model: 9.25 degrees at friction 0.3) | Lower the slope rule for that surface class, or declare the surface unsupported |
| Bill-tip stiffness | 7 | Force against deflection of the silicone cap on the bill, on a force plate; re-run the knock model with it | Re-run model: at most 8 N held and 12 N impact | The knock stays disabled |
| Knock force plate | 9 (safety week) | Held force and impact peak at the bill tip, with the silicone cap and the slow approach | At most 8 N held and 12 N impact | Slow the final approach further or thicken the cap; no knock in the film until it passes |
| Identity chip | 6 | A body programmed with the CRC-32 layout is accepted; a corrupted one and an unknown type keep MOTOR_ENABLE low | Both | Fix the firmware before the first glide |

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
| A finished-looking duck that sits, stands, glides, refuses a desk edge, docks itself, holds its gaze while carried, knocks, and talks through Claude in both modes, plus the six demonstrations | Internal only (legs are not mentioned in public until gate GL5, unless the founder decides otherwise): the Wade legs walking in simulation with the real duck's weighed mass on top, and one physical leg on the rig squatting the true one-leg load, with its temperature trace | The physical robot walking on legs. First free steps on hardware are estimated for weeks 18-22 |

Shot list: [WEEK_12_FILM.md](WEEK_12_FILM.md).
