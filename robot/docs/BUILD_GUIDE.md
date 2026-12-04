# Build guide: from nothing to the week-12 prototype

**What this means for you.**
- You need three people (mechanical, electronics and firmware, software) for twelve weeks. With three, the spec puts the chance of reaching gliding-and-docking (M3) and demo day (M5) at about 75%, and passing the leg-rig gate by week 10 at about 60% (the spec author's estimates).
- One person can reach a seated talking duck that glides. Paint, self-docking and the leg rig are dropped, and the legs stay in simulation.
- The first two weeks are bench tests of the motors nobody has measured: the wheel hub motor and the leg servo. If the wheel motor fails, a named fallback is declared and the plan carries on.
- Budget about USD 1,565 for the first robot. That is the USD 1,360.84 parts list plus 15% for shipping, duty and mistakes. The leg track adds its own parts (about USD 1,337, estimate) and rented GPU time (about USD 150, estimate). The week-11 second unit (three-person team only) is a second parts list, about USD 1,565 again, and the bench equipment in section 2 is not priced; see [BUSINESS.md](BUSINESS.md) section 6 for the whole twelve-week cash.
- The week-12 film shows a wheeled duck. It does not show the physical robot walking, and the leg segment stays internal.
- Revision B of the design rests on a few things only a bench can prove: how fast the cliff sensors react, how the wheel motor behaves on the bare battery and how loud it is, whether the real neck is free of collisions over its safe range, and how slippery real floors are. Section 6.1 lists these tests, with the week each one runs and what to do if it fails.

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
| A real Micro-Fit 3.0 housing and header (revision B) | Checking the keel connector layout before the plates are cut | 0-3 |
| A tilting board with an angle gauge, and samples of the real floors and desk tops (revision B) | Floor friction behind the slope rule | 8 |
| A fast camera or a logic-analyser trace of the brake line (revision B) | Edge-to-brake timing of the cliff sensors | 2, 7 |
| Contact paint or a thin feeler (revision B) | Week-2 neck rig: proving the safe range is free of contact | 2 |
| A drive for the neck-cable flex rig (a spare servo or small geared motor, with a cycle counter) | 20,000 cycles of the neck cable through +/-150 degrees | 3 |
| A fire-safe charging tray | Charging the hand-built pack while someone is present (decision 19) | 6 |

## 3. The week-by-week plan and its gates

The bench gates for the unverified motors come first. Every gate has a pass or fail measurement. "Fallback" is what happens on a fail.

### 3.1 Bench gates for unverified motors (weeks 1-2, and the leg servo as samples arrive)

| Gate | Week | Measurement | Pass | Fallback |
|---|---|---|---|---|
| Hub motor bench (part of G0) | 1 | Hub motor on the bench at 18 V: torque constant, continuous torque with case temperature, speed, noise, protocol | 0.10 N-m continuous, 0.25 N-m for 2 s, 120 rpm, 35 dBA at 1 m | STS3215 in wheel mode with printed 72 mm wheels on the existing bus: about 0.17 m/s, audible, no new electronics |
| Hub motor low-voltage, noise and mass (part of G0; in the spec since revision B) | 1 | Each motor without the 18 V boost stage at 9.0, 10.8 and 12.6 V: no-load rpm, rpm at 0.10 N-m, any drive fault. Sound level at 1 m with the robot (or the mule) gliding at 0.20 m/s on a hard floor, background under 25 dB(A). Weigh each motor | The boost may be removed only if 0.25 m/s (66 rpm) holds at 10.2 V under 0.10 N-m. Noise at most 35 dB(A). Mass at most 260 g | Keep the boost stage. Listings give up to 48 dB(A), conditions unstated: noise is the likeliest reason to fail G0; then the wheel-mode fallback |
| STS3215 hold | 1 | Stall torque at 12 V and a 30-minute hold at 0.4 N-m | Holds without overheating (no numeric limit in the spec; log the case temperature) | Rework the neck and hip loads |
| G0: motor gate and mule | 2 | The mule (hub motors, omni tail wheel, spine, inertial and cliff sensors on a flat plate with a 2.5 kg dummy at the true centre of mass) crosses a 6 mm square edge and stops at desk edges | Both | Wheel-mode fallback declared |
| STS3250 bench (leg servo) | 2, or when samples arrive | Stall and rated torque | Spec 4.9 N-m stall, 1.6 N-m rated (brief 06 listings agree). Supply listed 6-12 V against a full pack at 12.6 V: must be settled here | A lighter walking duck, or quasi-direct-drive knees (risk register) |

On wheel-motor figures, the spec and brief 06 differ on torque. The spec keeps its cautious assumptions, 0.2 N-m rated and a 0.25 N-m placeholder peak; listings say 0.25 N-m rated and 0.85 N-m locked-rotor. Revision B takes the listed mass, 260 g. The bench decides. A stronger motor does not mean harder braking: the spine caps braking at 2.0 m/s2 whatever the motor can do, because the listed 0.85 N-m could brake at about 5.6 m/s2 and tip the robot onto its bow.

### 3.2 All twelve weeks

| Week | Body (core and Glide) | Brain | Leg track | Exit test |
|---|---|---|---|---|
| 1 | E: servo IDs, baud, zero return delay; hub motor and STS3215 bench. M: head and neck CAD, test brackets. Real purchasing basket; parts list reissued from it | S: robot computer set up; Claude Code and the Agent SDK run on it; founder signs in; Remote Control from a phone; a "hello" body tool toggles an LED; account-skill sync tested; Arabic and English speech bake-off. Written question to Anthropic | Simulation toolchain pinned; an open duck gait reproduced in simulation. Four STS3250 samples already ordered | Claude runs on the board; hub motor measured |
| 2 | M and E: the mule. E: spine firmware v0 (two buses at 100 Hz, limit table, heartbeat, limp). M: neck rig on a bench plate; it drives the real neck and head to the edges of the revision B safe range (section 6.1) | S: body daemon v0 with the kinematic model; voice loop v0 (wake by touch, cloud speech, the small fast model); first latency log | Leg-servo bench built; STS3250 checked when samples arrive | **G0**: motor accepted or fallback declared; five-joint neck follows a pose; first-word latency measured |
| 3 | M: head v1 printed and assembled; crest lever, shutter, rail switches. E: eye firmware; microphones and speaker in the head. Neck cable flex rig started: 20,000 cycles through +/-150 degrees | S: sound-direction gaze; wake-word data including recordings of our own servos | Wade skeleton model in simulation with estimated duck masses | **M1**: talking head on a neck. Head centre of mass within 20 mm of the pitch axis |
| 4 | M: torso v1 and the chassis tub (battery tunnel, keel plates, pads, belly contacts, no drive yet). E: power board; first run on battery; power table measured; low-battery sag test; speaker sweep; fan noise | S: echo cancelling; barge-in with head servos moving; freeze-while-listening; 12 gestures | First policy in simulation | 30-minute conversation on battery with no thermal throttle; barge-in pass or fallback chosen |
| 5 | M and E: pad v1 with contacts, magnet check and e-fuse; seated charging. Every group weighed; mass ledger and centre of mass updated | S: agent session plus reflex path, body tools, safety hook, spoken confirmations, owner unlock, memory files, three skills, owner mode, offline mode v0, custom wake word | Weighed masses into the model; retrain | **M2**: finished-feeling seated companion in both brain modes |
| 6 | M: hips, arms, fenders, tail wheel, stern skeg. E: hub motor bus, 18 V boost and MOTOR_ENABLE; cliff sensors; body-identity chip. First tethered sit, stand and glide | S: go, posture and stop through leases; remote-session disclosure | M: one leg and the rig printed; STS3250 fitted | Sits and stands 50 times |
| 7 | E and S: speed control, odometry, steady gaze (waddle and bank are deferred in revision B). Edge-to-brake timing measured first (section 6.1). Edge programme on a desk: square, 30, 60, 80 degree approaches, edge-parallel, reversing and turning at the edge, three speeds | S: come-to-voice, place markers, stuck detection | Rig: 30 minutes of squats under the true one-leg load, 5-minute hold, temperatures logged | Zero falls in at least 400 approaches; steady gaze holds while carried |
| 8 | M and E: pad groove tuning; reed marker; charging while seated. Obstacle course: cables, rug edges, 4, 6, 8, 10 mm edges. Two-hour closed-shell thermal run | S: go-to-pad; the knock end to end with the laptop hook | **L1** leg-rig decision (may slip to week 10) | **M3 / G1**: 50 unattended sit, stand, glide 1 m, turn, dock cycles at 95% or better (unattended = nobody touches or helps the robot; a person stays in the room while the hand-built pack charges); thresholds measured; servo cases under 55 C; mixed-use runtime at least 4 h |
| 9 | Safety week: fault injection and force measurements (section 6) | Limit sweep through the tool interface, including asking Claude to drive off the desk. Privacy check with a meter and the USB device list. Hallway test with ten people | Standing and walking policies with pushes, in simulation | **M4**: every row of the safety table demonstrated and logged. This becomes the risk-assessment file |
| 10 | M: looks-like shell v2, sanded and painted; knit sleeve; smoked domes; speculum windows. Images to counsel for a design-rights review before anything is shown publicly | S: 24 sounds; voice chosen. The robot lives in the founder's home with a failure log. Charging rule for the home soak: decision 19 in [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md) (a certified catalogue pack, or charging only while someone is present, on a fire-safe tray) | Pelvis CAD | The robot looks like the drawings |
| 11 | Soak in the founder's home; top ten fixes. Second unit started by a different person from the assembly guide (three-person team only) | Six demonstrations rehearsed and filmed. Latency at median and 95th percentile over 200 turns. Memory after 8-hour sessions. Real cost per day | Robot software run against the simulated legged body | Measured numbers replace the estimates |
| 12 | Fix list. Internal release: body protocol v0.1, keel drawing, exploded view, as-built parts list | Founder demo; one-page sheet of measured figures | **L2**: simulation video with the real duck's mass; rig video; decision memo on building the Wade hardware | **M5**: demo day |

### 3.3 What the G1 tests should also look for (from the simulation)

The simulation builder ran revision B in a physics model, not on hardware ([SIM_REPORT.md](../sim/SIM_REPORT.md)). Revision A's three findings (desk edge at the old top speed, the knock's impact, sliding on a side slope) were fixed in the design by lowering limits. A fuller re-run after the independent review found that **revision B still breaks some of its own rules** ([SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) section A6b); revision C of the spec is being designed to fix them. What the week-7 to week-9 tests must now confirm:

- **Desk edge.** In the model, the closest a wheel centre comes to the edge: 19.2 mm forward for square, 45 and 70 degree approaches, but forward almost parallel to the edge 12.5 mm (rule 15 mm); 14.8 mm if the depth sensor wrongly confirms floor (rule 10). Reversing square-on in the tall pose leaves 5.3 mm, and reversing at a glancing angle, closest -0.3 mm standing and -3.3 mm tall: the wheel centre goes past the edge (rule 10 mm; P11, P12). Turning on the spot at every approach angle of the tail: closest 15.9 mm standing and 13.1 mm tall (rule 10 mm). Nothing fell in the model, but the edge rules are broken. Until revision C changes the reversing rules, never let the robot reverse near a desk edge in the tall pose or at a slant, and run the week-7 edge programme with a catch tray below the edge. All figures assume 45 ms from edge to brake and a thin sensor beam. Measure both first.
- **Knock.** 6.4 N held and 6.5 N at impact in the model when the surface is where the depth sensor says (P15 covers the case where it is not), against limits of 8 N held and 12 N at impact. That needs both the slow last 10 mm and the silicone tip cap. But the spec lets the surface estimate be 10 mm off: 26.3 N on impact if the surface is 10 mm higher (P15). Measure on a force plate in week 9, including a surface set higher than the sensor's estimate.
- **Side slope.** The robot slides and turns about its free tail wheel before it tips. Held on a slope with the wheels braked, the model slides at 13.0 / 11.25 / 9.0 degrees at floor friction 0.5 / 0.4 / 0.3 (the spec states 14 / 12 / 10; P13). The slope rule stops and sits above 7 degrees. A slippery desk sloping down towards an edge breaks the edge rule from about 5 degrees (P16), and braking facing downhill the margin falls to 1.88 facing down a 7 degree slope (rule 2; P17). Measure the friction of the floors and desks the robot will use.

## 4. Assembly order: the duck first

The duck core is built and talking before any wheel exists (milestones M1 and M2). Part names are the `parts` names in [spec.json](../design/spec.json); masses are the spec's estimates. Revision B repacked the head and respaced the neck so every part fits inside its shell; the 3D model ([cad/](../cad/)) and the drawings ([drawings/](../drawings/)) show the revision B layout.

**Step 1. Head (week 3).** The revision B head is 130 mm long, 98 mm wide and 88 mm tall: 10 mm longer at the back and 4 mm taller than revision A, with the same face, eyes and bill. `head_frame_speaker_chamber` now has a full-width speaker chamber behind the eyes (61.4 cc after the speaker in the CAD; spec 60 cc). Fit `speaker_driver` at the back of the chamber, with its grille at the nape. Stand `amplifier` and `usb_hub_head` on edge on the right inner wall. The camera is now a **split module**: the small `camera_module` (sensor and lens, about 10 mm cube) sits at the brow behind a 10 mm window, on a flex cable to `camera_bridge_board` on the left inner wall. Fit `mic_array` (5 mm lower than in revision A), `eye_module_left` and `eye_module_right`, `head_lights_touch`, and `crest_lever_assembly` in its housing in the crown. The crest's cam pulls a 1 mm shutter slide open over the camera with a steel wire in a plastic sleeve; a spring closes it, so a broken wire leaves the camera covered. The wire, slide and spring are not in the 3D model: build and test them by hand. Fit `servo_H3_head_roll` (moved forward) and close with `head_shell` and `bill`. The bill's tip gets a bonded silicone cap, Shore 30A, 4 mm thick: the knock's impact limit depends on it. Then do the balance check: the head's centre of mass must be within 20 mm of the pitch axis. The speaker driver position is the trim.

**Step 2. Neck (week 3).** `servo_H1_head_yaw` and `servo_H2_head_pitch` at the top (the H2 servo now lies toward the back of the head, clear of the roll servo), `neck_upper_link` (57.4 mm between pivots), `servo_N2_neck_elbow`, `neck_lower_link` (62.6 mm). The neck base pivot is 7 mm lower than in revision A, and a 48 mm trough runs down the chest under the knit gaiter so the neck can lean forward. The neutral S-pose is neck base -13.3 degrees, elbow +25.3. Route `neck_trunk_cable` (8 wires, 400 mm) through the collar, both clutches and the hollow H1 horn, with a service loop at each joint. Pull on `neck_sleeve` last. Start the flex rig on a spare cable before the head is closed. Before the head goes on the robot, run the week-2 neck rig test (section 6.1).

**Step 3. Torso (week 4).** `torso_frame` with `keel_plate_core` and `keel_connector_core` underneath. Fit `compute_pi5`, `power_board`, `spine_controller_imu`, `servo_N1_neck_base`, `servo_T1_tail` with `tail` (the tail servo and the stop button sit further forward than in revision A), `fan_and_duct`, `depth_sensor` (its board stands upright in the bow, facing forward, tilted 25 degrees down), `touch_and_speculum_lights`, `stop_button_power_usbc`. Run `torso_wiring`, then `torso_shell`.

**Step 4. Seated on the chassis tub (weeks 4-5).** `glide_tub` without drive: `keel_plate_glide`, `battery_bay_and_hatch`, `battery_L`, `belly_contact_board`, `front_pad_left` and `front_pad_right`. Before the keel plates are cut, check the connector layout against a real housing (section 6.1 and [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md), decision 14). Bolt the core to the tub through the keel: four M4 captive screws at 2.0 N-m, two dowels. The duck now runs on battery and charges on the pad. This is M2.

**Step 5. Glide undercarriage (week 6).** `servo_HL_hip_left` and `servo_HR_hip_right` (range -14 to +35 degrees), `swing_arm_left` and `swing_arm_right`, `hub_motor_left` and `hub_motor_right`, `tail_wheel`, `stern_skeg`, `fender_left` and `fender_right`, `bow_skirt_bumper` (narrowed to fit between the wheels) with `bumper_switches_x2`, `cliff_sensors_x4`, `boost_18v_and_motor_switch` (now on the hull floor between the hip servos), `glide_board` (identity chip with a CRC-32 checksum, hold-up capacitors; now on edge along the right hull wall), `glide_wiring`, `glide_fasteners`.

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
8. **Charge only between 0 and 45 C, and never leave the hand-built pack charging unattended.** The robot docks itself, so "unattended" applies to it too: while the hand-built pack is fitted, someone stays in the room whenever it is on its pad, and the pad sits on a fire-safe tray. This holds during the gate G1 docking cycles and the weeks 10-11 home soak (decision 19).

## 6. Safety checks before each first motion

Before each joint, wheel or behaviour moves for the first time. The limits are in [spec.json](../design/spec.json) `safety_limits` (revision B), enforced by the spine firmware, not by Linux or Claude. See [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) for the full table and the evidence.

**Every time**
- Stop button tested: pressing it must open MOTOR_ENABLE and both core servo rails. No firmware is in that path. Releasing it must not restart motion until a fault-clear command (revision B latch).
- Brain heartbeat lost for 100 ms: wheels stop, the robot sits within 1.5 s.
- The spine stops a motion when a command frame is more than 250 ms old.
- One person's hand is near the robot, not on it. Fingers clear of the neck elbow, the wheel arches and the front pads.

**First neck and head motion (weeks 2-3)**
- Range clamp at the joint table less 2 degrees. Revision B ranges: neck base -50 to +75, neck elbow -45 to +90, head turn -150 to +150, head pitch -30 to +35 (the spec's range, which P2 narrows), head roll -20 to +20 degrees. The spec's head pitch range is not free in the 3D model: head pitch is free only from -20 to +22.5 degrees (P2). Clamp the bench rig to -20 to +22 until revision C settles it.
- In normal builds the spine accepts a neck or head position only inside the safe range (neck base -48 to 73, elbow 10 to 60, the two together at most 110; head turn up to 148, roll up to 18; head pitch from -28 up to a limit that falls as the head turns or rolls). Test that a position outside it is refused (OUT_OF_ENVELOPE) before any gesture runs.
- Speed caps: N1 and N2 150 deg/s; H1 300; H2 and H3 240; T1 400.
- Neck servos at 50% of stall torque; head and tail servos at 0.6 A. Limp within 100 ms of a stall.
- Neck clutch releases at 1.6 N-m when lifted or forced.
- Servo temperature: slow at 55 C, sit at 62 C, cut at 68 C.

**First sit and stand (week 6)**
- Tethered. Hips at 60% of stall standing and 25% retracting. Hip speed cap 60 deg/s; sit, stand and tall run at 29.5 deg/s (0.8 s each way); safety sits at 45 deg/s.
- Tall is hip 33 degrees, which is exactly the last angle the clamp allows: no margin is left (revision B, not resolved).
- Finger under a front pad while sitting: about 10 N (weight on one pad). Wheel retracting into its arch: about 15 N.
- Body identity read and CRC-32 checksum good, or MOTOR_ENABLE stays low.
- Hatch switch: the robot sits before the pack can be withdrawn.

**First glide (week 6)**
- Tethered, on the floor, not on a desk.
- Speed 0.20 m/s; reverse 0.05 m/s; acceleration 0.6 m/s2; brake 2.0 m/s2 on every path; turn on the spot 65 deg/s; at most 1.0 m per command.
- Emergency stops brake at once; planned stops ramp the brake over 0.2 s. Check both: the simulation found a brake applied at once lifts the tail at 4.75 m/s2 in the tall pose (brake margin 2.38 on level ground, rule at least 2.0; facing down a 7 degree slope it falls to 1.88, P17).
- Tilt more than 15 degrees off the commanded attitude for 100 ms: stop and sit. Slope above 7 degrees for 0.5 s: stop and sit.
- Picked up (low acceleration for 60 ms, wheel load gone, or a grip touched): wheels off.

**First desk work (week 7)**
- Measure the edge-to-brake time first (section 6.1). Until it is measured, treat every edge margin as unproven.
- Cliff rule: any of the four sensors reads more than 20 mm beyond the floor expected for the pose, confirmed by two readings 10 ms apart. Then brake at 2 m/s2, back off up to 20 mm, sit. A sensor that sees no floor (glass, glossy black) counts as a cliff.
- The 0.25 m/s top speed only where the depth sensor confirms 300 mm of flat floor; when confirmation is lost the robot brakes to 0.20 m/s.
- Required gap between wheel centre and edge after the stop: at least 15 mm forward, 10 mm reversing and turning, 10 mm with the depth sensor failed.
- Start at 0.20 m/s with someone ready to catch. A fall from a 0.75 m desk is 18.4 J.

**First knock (week 8)**
- Knock profile: move to the knock pose with the bill 10 mm above the surface; the last 10 mm at the neck base's 10 deg/s or less; press at most 3 degrees past contact with N1 capped at 0.48 N-m; lift at once; at most 5 taps. Refused unless the depth sensor sees a surface in reach.
- Limits: 8 N held, 12 N at impact. Silicone cap on the bill tip fitted. Measure with a force gauge before the knock is filmed.

### 6.1 Bench tests revision B depends on

Revision B's limits were set in simulation. These tests turn its assumptions into measurements. Each one has a pass rule and a named action if it fails.

| Test | Week | What is measured | Pass | If it fails |
|---|---|---|---|---|
| Keel connector housing | 0-3 | A real Micro-Fit 3.0 housing and header against the drawn layout: 3.0 mm pitch, two rows of seven, pin 1 at (9.0, 24.5) mm, inside the 24 x 12 mm window | Fits with the drawn positions | Redraw the layout before the keel plates are cut; the founder approves the change (decision 14) |
| Hub motor low-voltage and noise (gate G0) | 1 | Section 3.1: runs at 9.0, 10.8 and 12.6 V without the boost; noise at 1 m at 0.20 m/s; mass | 66 rpm (0.25 m/s) at 10.2 V under 0.10 N-m to drop the boost; at most 35 dB(A); at most 260 g | Keep the boost; on noise, the wheel-mode fallback |
| Week-2 neck rig: safe range | 2 | The real five-joint neck and a printed head driven slowly along the edges and corners of the safe range, and through the tuck, preen and knock paths, with a thin feeler or contact paint on the head and links | No contact anywhere inside the range | Shrink the range in the spec and re-run the CAD check; never widen it without one |
| Brain heartbeat gaps | 3 (gate M1) | Longest gap between heartbeats on the robot computer under load | Under 80 ms (pauses over 50 ms move the heartbeat to a dedicated thread) | Fix before any wheel moves; the 100 ms limit is not raised |
| Edge-sensor timing | 2 on the mule, then 7 | Time from the wheel crossing a desk edge to the brake starting, with the real cliff sensors (two readings 10 ms apart) and spine; repeat at several sampling phases | 45 ms or less in the worst case | Each extra 10 ms costs 0.5 mm reversing; re-derive the reverse and turn caps before the robot reverses or turns near an edge |
| Edge programme | 7 | Section 3.2: at least 400 approaches, including reversing and turning at the edge | Zero falls; gaps at or above 15 / 10 / 10 mm | Lower the speed caps; do not film shot 1 |
| Floor friction for the slope rule | 8 (gate G1 tilt test) | Tilt the standing and tall robot sideways on each real surface (desk, wood, tile, laminate, rug) until it slides; record the angle | First slide well above 7 degrees on every surface (the model: 10 degrees at friction 0.3) | Lower the slope rule for that surface class, or declare the surface unsupported |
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
