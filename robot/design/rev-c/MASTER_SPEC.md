# Risha: master specification

Version 1.3, revision C candidate, 2026-12-04 (revision B was 1.2, 2026-12-03; revision A was 1.1, 2026-12-01). This is the single specification that CAD, drawings, electronics, brain software, simulation and documentation build from. The same design is in `spec.json` beside this file; the two are checked against each other by `budgets.py` (section 7 of `budgets-report.txt`). If they ever differ, `spec.json` is the authority.

**Evidence rules.** Facts come from the five research briefs in `/home/user/Car/robot/research/` and from the three judges' reports. A claim marked **(unverified)** there stays marked here. **(estimate)** is my own engineering estimate. **(memory)** is a part figure recalled but not checked, because web search is exhausted for this session. Every motor figure taken from memory has a bench gate in the first two weeks. All arithmetic in this document was computed by script from the parts table, then recomputed independently by `budgets.py`, whose output is `budgets-report.txt`; what that audit changed is listed in section 18.

## Revision C (candidate, 2026-12-04)

Revision C is a candidate built from three design lanes (mechanical P1 to P10, motion safety D-1 to D-8, and the spec text sweep) and is not yet adopted: the official files stay at revision B until the steps in `design/rev-c/APPLY.md` are run. `design/rev-c/CHANGES.md` lists every change (C-1 and up) with its evidence and cost; `FOUNDER_DECISIONS.md` lists what it asks of the founder.

- **Mass:** 2522 g design (2379 g roll-up plus 6%), hard cap 2750 g. Side tip on the worst roller row of the tail wheel: 24.7 degrees standing, 21.7 sitting, 22 tall (rule 20).
- **Keel (P1, hard-limit change awaiting the lead):** front screws move inboard to (+40, +/-8) so all four can be driven from below; rear pair unchanged.
- **Head (P2, P3):** the head pitch joint keeps its -30 to +35 degree travel with a 36 mm speaker (was 40 mm) and the pitch axis 3 mm aft, but commanded head pitch stays between -28 and +29 degrees (safety_limits.neck_head_keepout.head_clearance); microphone board 56 mm (was 65). Neck envelope N1 floor -46, N1 + N2 at most 106; tuck N1 -38.
- **Head pitch band and knock (brain side, Q16, Q19, Q23):** the spine accepts head pitch from -28 to 29 - 0.175 |H1| - |H3|/2 degrees; look up is 29 degrees; the knock holds the head at 28 degrees and starts its slow, torque-capped descent 11 degrees of N1 (25 mm at the bill tip) above the surface. Every spine posture path, expression, gesture and skill clip was checked on the revision C 3D model, moves between frames included.
- **Cliff sensors (D-1):** six, a side pair on outriggers at (80, +/-96, 12) mm; the robot is 204 mm wide over them (drawn in the 3D model). Cliff beam assumed a 25 degree cone.
- **Pose changes at an edge (audit A1):** every hip move holds the drive wheels' angle in the world, so sitting, standing and rising to tall no longer roll the robot along the desk; after an edge stop, the back-off and the sit, the closest wheel stays 16.71 mm from the edge ahead (rule 15) and 29.09 mm from an edge behind (rule 10). Leftover: from TALL the tail contact still moves with the body; during the reflex sit a robot parked with a wheel 15 mm from an edge behind comes within 8.94 mm of it on a level desk and within 7.84 mm on a desk sloping 6.9 degrees toward the edge (still on the desk; reverse rule 10 mm).
- **Speeds (D-2 to D-7):** forward 0.15 m/s (was 0.20), 0.18 m/s with the floor confirmed (was 0.25); arcs at most 30 deg/s; turn on the spot 50 deg/s (was 65); reverse 0.05 m/s only back along the path just driven, at most 200 mm; wheels move only standing; slope mode from the first reading of 2 degrees (0.12 m/s, 30 deg/s, brake 1.8 m/s2).
- **Desk edge (simulated, cone and 60 ms, square edge, tyre friction 0.3 or more):** forward 15.4 mm (rule 15), single fault 11.9 (rule 10), reversing by retracing 17.5 (rule 10), turning on the spot 15.2 (rule 10), arcs 17.9 (rule 15).
- **Knock (D-8):** slow approach from 25 mm above the surface with N1 capped at 0.4 N-m; simulated at most 7.74 N held and 8.39 N impact. Off until the week-7 bench gate (audit A11): the measured bill tip must give at most 12 N impact and 8 N held.
- **Cost:** prototype BOM USD 1,376.84 (was 1,360.84), first-unit budget USD 1,580 (was 1,565).

## Revision B (2026-12-03)

Revision B corrects the mechanical conflicts found by the CAD and drawing builders (part 1) and the dynamics, safety limits and sign conventions found by the simulation and protocol builders (part 2). `spec.json` beside this file is the authority; every table here that mirrors it was rebuilt from it, and `design/rev-b/CHANGES.md` lists every changed number with its old value, evidence and the packages that must regenerate. Nothing has been tested on hardware; figures from the simulation depend on estimated contact, servo and motor models.

- **Mass:** 2505 g design (2360 g roll-up plus 6%), hard cap 2750 g; hub motors at the listed 260 g each. Side tip 26.0 degrees standing, 22.7 sitting, 23.3 tall.
- **Head and neck (part 1):** head repacked (10 mm longer at the rear, 4 mm taller), crest 40 mm blade, neck respaced (N1 lowered 7 mm, upper link 57.4 mm), ranges set to what clears the body, tall pose at hip 33 degrees. H2 axis (0, -1, 0) so that positive looks up.
- **Desk edge:** cliff-only speed 0.20 m/s (worst simulated margin 20.1 mm); floor-confirmed speed 0.35 -> **0.25 m/s** (25.5 mm; 17.5 mm if the depth sensor fails 'confirmed'); reverse 0.10 -> **0.05 m/s** (10.1 mm). Edge to brake at most 45 ms.
- **Knock:** held force at most 8 N and impact at most 12 N, slow final approach (10 mm at N1 10 deg/s), silicone tip cap. Simulated 6.4 N held, 6.5 N impact.
- **Braking:** margin stated for a step brake, 2.38 (rule at least 2.0); quasi-static 2.99 kept beside it; planned stops ramp over 0.2 s.
- **Slope:** stop and sit above 7 degrees (first simulated failure 14.0 degrees, a slide and yaw at friction 0.5).
- **Hips:** static torque 0.261 N-m by the corrected formula; speed cap 90 -> **60 deg/s**; posture moves 29.5 deg/s, reflex sits 45 deg/s.
- **Wade conventions:** hip pitch axis (0, -1, 0); right-leg yaw and roll ranges mirrored.
- **After the independent audit:** yaw cap 90 -> **65 deg/s** (tail swing stop 16.4 mm, 11.6 mm left of the 28 mm stern lead with the 45 ms timing); stopping distances restated with 45 ms; neck and head joint targets in normal builds only inside a CAD-verified envelope (safety_limits.neck_head_keepout), a declared loosening of revision A's development-only rule; keel interface identical to revision A (identity chip CRC-32 kept; the firmware layout must change).
- **Protocol decisions** (heartbeat, reflex sit rate and sit budget, battery persistence, stop-button sense line, cliff no-reading, idle rule, link framing, pin map) are in `spec.json` under safety_limits and realtime_controller.

**At a glance**

| Item | Value |
|---|---|
| Name | Risha (ريشة, "feather; also a quill"). On the box: "Risha, Powered by Claude" |
| What it is | One duck (head, neck, torso, brain) that bolts to a swappable undercarriage through a published interface, the keel. Default undercarriage: Glide, a sit-stand wheel base. Second undercarriage: Wade, a pair of legs, designed here and released when it has passed its gates |
| Size, sitting (reference pose) | 309 mm tall with the crest up (290 mm crest flat), 176 mm wide (204 mm over the side cliff-sensor outriggers), 262 mm long |
| Mass | 2522 g design (2379 g roll-up plus 6%); hard cap 2750 g |
| Powered axes | 10 on the default robot: neck 2, head 3, tail 1 (core); hips 2, wheels 2 (Glide). One manual lever (the crest) |
| Brain | Raspberry Pi 5, 8 GB, on the robot, running the Claude Agent SDK and the unmodified Claude Code; a separate RP2350 owns every motor |
| Battery | 3S1P lithium-ion, 54.0 Wh, user-swappable; about 4.3 h mixed use, 6.2 h idle, 2.4 h gliding (estimate) |
| Home | A 260 mm pad on a desk or a hard floor that it drives onto from any direction |
| Day one (week 12) | Sits, stands, glides, docks, talks, sees and acts through Claude in both connection modes. Nothing walks on legs on day one |
| Legs | Wade: 10 joints, 65 mm links, 2640 g with the duck fitted. Walking in simulation and one leg on a test rig by week 12; first free steps on hardware estimated for weeks 18-22 |
| Prototype parts | USD 1,376.84 with spares and set-up tools; budget USD 1,580 for the first robot (most prices unverified) |
| Retail | USD 1,499 sold direct to adults, on an estimated USD 575 of materials at 1,000 units |

## 1. Identity and pitch

**Pitch.** Risha is a small duck-like companion with Claude running inside it: it sits beside you, works through your own tools, glides across a desk or a hard floor to knock when something matters, parks itself on its pad, and can later move the same brain onto a pair of walking legs.

**The idea in three lines.**

- One duck, one brain, a swappable undercarriage. The owner can change the body and keep the brain, the memory and the character.
- Sitting is the home state and the safe state. Seated, the body rests on friction pads and every large motor is off. Every fault ends in the same place: a sitting duck.
- Open where it protects the owner: local body protocol, spine firmware, keel interface, skills format and repair documents are published, and the brain runs on the robot with the owner's own key or account.

**Names.**

| Name | Arabic | Meaning | Status |
|---|---|---|---|
| Risha | ريشة | feather; also a quill | Chosen. Wake phrases: "Hey Risha" or "Ya Risha" |
| Wanis | ونيس | one who keeps you company | Alternate |
| Sila | صلة | bond, connection | Alternate |
| Taj | تاج | crown; the crest on its head | Alternate |
| Labib | لبيب | quick-witted | Alternate |

Ruled out, and why:

- **Batuta**: One suffix from Batoot, which the judges recall as the established Arabic name of Disney's Donald Duck (their own knowledge, unverified). On a duck product it invites a Disney objection and a children's-cartoon reading.
- **Mashi**: An everyday Arabic word for 'okay', so it would cause false wake-ups in Arabic-speaking homes, and it promises walking.
- **Wadi**: A common Arabic word, so it would trigger the wake word by accident.
- **Zaki**: Close to a children's cartoon character name (memory, unverified), which pulls toward the toy category.
- **Hudhud**: A different bird, and a maps app is recalled under that name (memory, unverified).

None of the five names contains "Claude" or "Anthropic", and none matches a robot named in the briefs or known to me. A trademark search has not been run and must be before anything is printed. Undercarriages are called Glide and Wade.

## 2. Who it is for

- **First buyers.** Adults who already pay for Claude and use it for real work: developers on Claude Code first, then other Pro, Max and Ultra subscribers. They want their agent to have presence, to ask before it acts, and to come and tell them when it is done.
- **Around them.** The other people in that household, who get guest abilities (conversation, timers, and lights, heating, music and blinds when the owner allows it; never locks, alarms or cameras) and visible privacy controls.
- **Positioning.** A household object for adults. Box marked 14+; the account holder is 18 or older. No toy channels, no child profiles, no children's content. Built to toy-grade pinch, small-part and battery-door rules anyway, because children will be in the room.
- **Not for.** Children as primary users, chores, security patrols, or anyone who wants a walking robot on day one.

## 3. Character and silhouette

### 3.1 What it is

A pond duck, not a droid. A duck on water shows no legs: a low hull, an upswept tail, a long S-curved neck and a broad bill. In its home state Risha sits like a brooding duck. To move it rises onto two wheels in its chest flanks and a wheel under its tail, chest slightly up like an alert duck, and glides with a small side-to-side roll. The duck-ness is carried by gesture: the head held steady while the body moves, the tail wag, preening, dabbling, the one-eyed sideways look of a bird, the head tucked into the back to sleep.

It copies no existing character or product. Checked against the looks to avoid in brief 01: no twin antennas, no forward goggle eyes, no backward-knee legs, no box head. No hardware file from any other project is used.

Recognisable in silhouette by six things: a hull that sits with no visible legs; a long soft-sleeved S-neck; a broad flat bill; one crest at the back of the head whose angle tells you whether it can see and hear; eyes on the sides of the head; an upswept wedge tail that ticks while it works.

### 3.2 Frame and overall size

Origin: on the ground plane, on the body centreline, directly under the centre of the keel plate. Axes: x forward, y to the robot's left, z up. Units: mm, g, N-m, degrees. Reference pose: default robot (core plus Glide) sitting on its two front pads and tail wheel, neck in the neutral S-pose, crest up. The keel plane (the joint between duck and undercarriage) is at z = 44.

| Dimension (default robot) | mm |
|---|---|
| Height sitting, crest up (envelope) | 309 |
| Height sitting, crest flat | 290 |
| Height standing, crest up | 316 |
| Height in the tall pose, crest up | 318.2 |
| Width over the fenders (envelope) | 204 |
| Depth, bill tip to tail tip (envelope) | 262 |
| Wheelbase standing / track | 160 / 144 |
| Swept circle when turning on the spot (about the axle midpoint) | 380 |

The heights above are for the neutral neck. Some named poses are taller (look_down tips the head forward and lifts the crest at the back). Anything that uses the height as a clearance (dock, shelf, carry case, doorway sensor) uses the tallest named pose, measured in the CAD (cad/expressive.py) for each revision, on Glide and on Wade.

### 3.3 Body parts: where they are and how big

Sitting pose, mm.

| Feature | x | y | z | Size and note |
|---|---|---|---|---|
| Hull band (Glide tub) | -88 to +82 | up to +/-66 | 6 to 44 | Boat plan: blunt bow, widest at x = -5, tapering to 100 wide at the stern. Soft bow lip |
| Torso | -88 to +82 | up to +/-66 | 44 to 130 | Rounded loaf 170 x 132 x 86; 100 wide at x = -70; chest rises to the neck collar |
| Wing strakes (2, fixed) | -60 to +22 | +/-66, 4 proud | 70 to 118 | Sculpted panels 82 x 48. Not actuated |
| Lifting grips, flank (2) | -45 to +5 | +/-64 | 58 to 70 | 12 mm deep undercut along the lower edge of each wing, soft-touch insert, touch-sensing. Two-hand lift |
| Lifting grips, stern saddle (2) | -84 to -50 | +/-46 to +/-50 | 70 to 100 | Finger scoops where the body narrows to 100 mm. One-hand lift |
| Speculum light windows (2) | -58 to -22 | on each wing | 78 to 87 | Frosted strip 36 x 9, hidden until lit |
| Tail | -88 to -130 | +/-27 at root, +/-15 at tip | 112 to 136 | Flat wedge, swept up 30 degrees, wags side to side |
| Neck collar, joint N1 | +38 | 0 | 113 | Pitch axis along y. The collar slot runs forward down the chest (48 wide) so the lower link can lean to +75 degrees; a knit gaiter closes it |
| Neck elbow, joint N2 | +23.6 | 0 | 173.9 | Lower link 62.6 long, leaning 13.3 degrees back |
| Wrist, joints H1 and H2 | +35.5 | 0 | 230 | Upper link 57.4 long, leaning 12 degrees forward. Neck is 44 wide at the two pitch joints and 36 between them, inside its knit sleeve |
| Head | -38 to +92 | +/-49 | 202 to 290 | Smooth egg 130 long, 98 wide, 88 tall, blunt end to the rear (revision B: 10 mm longer at the rear and 4 mm taller than revision A, front, eyes and bill unchanged); the rear 40 mm is the speaker chamber. The eye bezels stand up to 8 mm proud of the egg (118.6 across the eyes, measured on the revision C CAD by tools/headwidth.py) |
| Bill (fixed) | +92 to +132 | +/-22 at root, +/-20 at tip | 230 to 246 | 40 long, flat spatula end, soft tip |
| Eyes (2) | +58 | +/-42 | 251 | 40 mm smoked domes on the cheeks, axis 40 degrees outboard of forward and 5 degrees up |
| Crest (privacy lever) | pivot at +6; blade sweeps back | 0 | 287; tip at 309.4 when up | Blade 40 long, 12 tall at the root, 5 thick. Detents at 65, 35 and 5 degrees above a crown line 31 degrees below horizontal. Lies in a groove in the crown when flat, inside the head outline |
| Fenders (2) | +20 to +100 | 56 to 88 each side | 6 to 78 | Wheel arches on the chest flanks; bow cliff sensors at their front outer corners |
| Drive wheels (2) | +60.9 seated, +60.0 standing | +/-72 | centre 36 | 72 diameter, 30 wide. Seated they rest on the surface under their own weight only |
| Hip axis (Glide) | +13.6 | arms at +/-53 | 27.6 | Swing arm 48 long |
| Tail wheel and stern skeg | wheel centre -100; skeg -128 to -72 | +/-13 wheel; +/-32 skeg | wheel 0 to 48; skeg 6 to 52, underside raked up to 22 at the rear | 48 mm omni wheel on a snap-out axle |
| Front pads (2) | +48 | +/-46 | 0 to 6 | Silicone, 20 diameter |

### 3.4 Sensors

| Sensor | Part | Position (x, y, z) | Read by | Use | Note |
|---|---|---|---|---|---|
| camera | Wide-angle USB (UVC) camera | (89, 0, 255) | brain | Photos for Claude, face presence for gaze, pad and place markers | 10 mm aperture on the brow, lens 5 mm behind it; covered by the shutter slide and unpowered unless the crest is up |
| microphones_x4 | reSpeaker Flex XVF3800 Circular-4 | (38.5, 0, 288) | brain (USB audio) | Beamforming, echo cancellation, direction of arrival | Ports on a 26 mm radius ring on the crown at 45, 135, 225 and 315 degrees, under mesh, in rubber boots |
| depth_8x8 | VL53L8CX | (72, 0, 84) | spine | Confirms floor ahead before speed may exceed 0.15 m/s (up to 0.18); obstacles | Chest window, tilted 25 degrees down |
| cliff_bow_left | Single-zone time-of-flight, VL6180X class behind a TCA9548A multiplexer (class choice; verify the private register settings) | (100, 84, 24) | spine | Edge stop | Front outer corner of the left fender, looking straight down: 40 mm ahead of and 12 mm outboard of the wheel contact. Revision C: a conical sight window through the fender (the sensor's 25 deg cone, its radius grown by 1 mm; the trial model had 112.7 mm3 of fender in the cone): cad/cliff.py and the sensor-view probe find the cone clear sitting, standing and tall; the position is kept because every revision C edge margin was simulated with it |
| cliff_bow_right | Single-zone time-of-flight, VL6180X class behind a TCA9548A multiplexer (class choice; verify the private register settings) | (100, -84, 24) | spine | Edge stop | Mirror of the left. Revision C: a conical sight window through the fender (the sensor's 25 deg cone, its radius grown by 1 mm; the trial model had 112.7 mm3 of fender in the cone): cad/cliff.py and the sensor-view probe find the cone clear sitting, standing and tall; the position is kept because every revision C edge margin was simulated with it |
| cliff_stern_left | Single-zone time-of-flight, VL6180X class behind a TCA9548A multiplexer (class choice; verify the private register settings) | (-118, 28, 24) | spine | Edge stop when reversing and when the tail swings in a turn | 18 mm (seated; 15.2 standing, 13.1 tall: stability.sensor_lead_mm) behind and 28 mm outboard of the tail wheel contact. Revision C: a conical sight window through the skeg's aft edge (25 deg cone + 1 mm; the revision B skeg clipped the cone by 2.8 mm3): view clear in every pose |
| cliff_stern_right | Single-zone time-of-flight, VL6180X class behind a TCA9548A multiplexer (class choice; verify the private register settings) | (-118, -28, 24) | spine | Edge stop when reversing and when the tail swings in a turn | Mirror of the left. Revision C: a conical sight window through the skeg's aft edge (25 deg cone + 1 mm; the revision B skeg clipped the cone by 2.8 mm3): view clear in every pose |
| bumper_left | Microswitch behind the bow skirt | (84, 30, 18) | spine | Contact stop |  |
| bumper_right | Microswitch behind the bow skirt | (84, -30, 18) | spine | Contact stop |  |
| imu | BNO085 (product: BMI088 class) | (44, 0, 60) | spine | Tilt, pick-up, free fall, heading, steady gaze |  |
| touch_crown | Capacitive electrode, 50 mm disc | (36, 0, 289) | eye board | Wake by touch; interrupt while speaking |  |
| touch_back | Capacitive electrode, 60 x 60 mm | (-15, 0, 130) | spine | Hand on the back means sit, enforced without Linux |  |
| touch_grip_left | Capacitive electrodes in the left lifting grips | (-20, 64, 64) | spine | Held detection: wheels off, hips hold, neck soft |  |
| touch_grip_right | Capacitive electrodes in the right lifting grips | (-20, -64, 64) | spine | Held detection |  |
| crest_position | Two switches on the crest cam | (6, 0, 282) | eye board, reported to the brain and spine | Read-only report of the privacy state |  |
| battery_monitor | INA226 | (-16.5, 0, 96) | spine | Voltage, current, low-battery sit |  |
| pack_temperature | Thermistor in the cartridge | (-36, 0, 24) | spine | Charge only between 0 and 45 C |  |
| hatch_switch | Microswitch on the battery latch | (-36, 64, 24) | spine | Sit before the pack can be withdrawn |  |
| wheel_encoders | Inside the hub motors | (60.9, 0, 36) | spine | Odometry, stall and slip detection |  |
| servo_feedback | Position, load, temperature and voltage from all eight bus servos | (0, 0, 0) | spine | Limits, stall detection, thermal ladder |  |
| cliff_side_left | Single-zone time-of-flight, VL6180X class behind the TCA9548A multiplexer (as the other four cliff sensors) | (80, 96, 12) | spine | Edge stop when the robot travels nearly along an edge or meets it at 50 to 90 degrees (the bow sensors are only 12 mm outboard of the tyre) | Revision C. On an outrigger printed with the left fender (drawn in the revision C CAD: a beam outboard of the tyre, 1.6 mm clear of it, from the sensor pocket to the fender nose; the pocket is open underneath), 20 mm ahead of the left wheel axle in the body frame and 24 mm outboard of the wheel centre, looking straight down (standing, the floor spot is about 24 mm ahead of the wheel contact: stability.sensor_lead_mm); inside the mech lane's 'outboard of the wheel' envelope (x 40 to 80, y 96 to 100, z 12). Floor spot 34 mm below standing |
| cliff_side_right | Single-zone time-of-flight, VL6180X class behind the TCA9548A multiplexer (as the other four cliff sensors) | (80, -96, 12) | spine | Edge stop when the robot travels nearly along an edge or meets it at 50 to 90 degrees (the bow sensors are only 12 mm outboard of the tyre) | Revision C. On an outrigger printed with the right fender (drawn in the revision C CAD: a beam outboard of the tyre, 1.6 mm clear of it, from the sensor pocket to the fender nose; the pocket is open underneath), 20 mm ahead of the right wheel axle in the body frame and 24 mm outboard of the wheel centre, looking straight down (standing, the floor spot is about 24 mm ahead of the wheel contact: stability.sensor_lead_mm); inside the mech lane's 'outboard of the wheel' envelope (x 40 to 80, y 96 to 100, z 12). Floor spot 34 mm below standing |

No face recognition and no emotion recognition is built. Person presence (is there a person, where) runs on the device for gaze only and outputs a box with no identity.

### 3.5 Displays and lights

| Display | Part | Position (x, y, z) | Driven by |
|---|---|---|---|
| eye_left | 1.43 in round AMOLED, 466 x 466, with ESP32-S3; 40 degrees outboard of forward, 5 degrees up | (58, 42, 251) | local, 60 fps; idles by itself if the brain is silent for 2 s |
| eye_right | 1.43 in round AMOLED, 466 x 466, with ESP32-S3; 40 degrees outboard of forward, 5 degrees up | (58, -42, 251) | local, 60 fps; also shows a pairing code, QR code, timer ring or progress ring |
| speculum_left | 6 RGBW LEDs behind a frosted strip, 36 x 9 mm | (-40, 67, 82) | brain via spine |
| speculum_right | 6 RGBW LEDs behind a frosted strip, 36 x 9 mm | (-40, -67, 82) | brain via spine |
| speech_glow | 4 RGBW LEDs under the bill root | (95, 0, 229) | follows the speech envelope, locally |
| camera_live_led | White LED wired to the camera supply rail after the crest switch | (86, 8, 266) | hard-wired; software cannot change it |
| microphones_live_led | White LED wired to the microphone supply rail after the crest switch | (14, 0, 283) | hard-wired |
| microphones_off_led | Amber LED on the off throw of the microphone switch | (-8, 0, 262) | hard-wired |

### 3.6 Switches, ports, grips and vents

| Item | Position (x, y, z) | Note |
|---|---|---|
| Crest privacy lever | (6, 0, 287) | Rear of the crown, three detents, hand-operated only |
| Camera window and shutter slide | (89, 0, 255) | 10 mm aperture on the brow; behind it a 1 mm shutter slide, pulled open by a steel wire in a PTFE sleeve from the crest cam and closed by a spring, so a broken wire leaves the camera covered; shows saffron when shut |
| Speaker grille | (-35, 0, 242) | 30 mm perforated patch at the nape, at the back of the head |
| Stop button | (-55, 0, 129) | 14 mm, saffron, on the back ahead of the tail root, clear of the tail servo below; hardware cut |
| Power switch | (-88, 12, 76) | Stern, under the tail |
| USB-C port (charge and service) | (-88, -12, 76) | Stern, under the tail. Charge only: no data path (electronics.service_access). The item name is kept because the CAD reads it |
| Battery hatch | (-36, 66, 25) | Left flank of the hull band, 78 x 30, one coin-turn fastener, hatch switch |
| Chest depth-sensor window | (80, 0, 84) | 10 x 6, tilted 25 degrees down |
| Cooling intake slots (2) | (-45, 66, 64) | Under the trailing edge of each wing (mirror at y = -66); not on the belly |
| Cooling exhaust | (-88, 0, 95) | Under the tail root; fan about 220 mm from the microphones |
| Belly charging contacts (2) | (-4, 0, 6) | Second contact at (-36, 0, 6); dock magnet at (-20, 0, 8) |
| Keel connector | (0, 26, 44) | 14-way, in the keel plane |
| Back touch zone | (-15, 0, 130) | 60 x 60 under the shell, wired to the spine; ends 3 mm ahead of the stop button |
| Crown touch zone | (36, 0, 289) | 50 mm disc |

### 3.7 The crest is the privacy control

One lever, three detents, set by hand. It pulls the camera shutter slide with a wire from a cam and opens two switches in the supply rails. Each white LED is wired to the rail it reports, and the amber LED sits on the off throw of the microphone switch, so software cannot fake any of them. The controller can read the lever and cannot move it. The state is readable in silhouette from across the room and from behind. Camera on with microphones off is left out on purpose.

| Crest | Camera | Microphones | Hard-wired indicators |
|---|---|---|---|
| Up (65 degrees) | Uncovered and powered | Powered | Camera-live white LED lit; microphones-live white LED lit |
| Half (35 degrees) | Covered by the shutter slide and unpowered (USB device disappears) | Powered | Camera-live LED dark; microphones-live LED lit |
| Flat (5 degrees, in its groove) | Covered and unpowered | Unpowered (USB device disappears) | Both white LEDs dark; amber microphones-off LED lit |

### 3.8 Schematic side view

Not to scale; the tables are the authority. Sitting, facing right.

```
 z
309 |                    /  crest (up)
290 |             .-----'------------.
    |           /       o o  mics     \      camera
251 |          | [spkr]        (O) eye  '-.________
238 | grille ->| [spkr]  H2 +             |  bill   )   fixed, soft tip
222 |           \                    __.-'---------'
202 |            '-------.       .--'
180 |                    + N2    |
    |                     \      \     knit sleeve over two links,
    |                      \      \    clutch at N1 and N2
136 | tail                  \      \
130 |  '-.___________________\_ + N1\____
118 |      |  [stop]    .-----------.     '-.
 90 |      |            |   wing    |  depth \
 70 |      | USB-C      '--grips----'  .--------.
 44 |======|==========keel plane=====/==fender===\==
 36 |  .-. |   [ battery ]    hip + ( wheel 72 mm )|
  6 | (48 )|__________________________'-.______.-'
  0 +--'-'--------contacts-------==pad==----'-'--------> x
      -100            -4            +48   +61       +132
```

## 4. Colour, material, finish

| Role | Name | Hex |
|---|---|---|
| Body and head | Limestone | #B9B2A6 |
| Bill, crest, stop button, hatch coin slot | Saffron | #E39A2D |
| Neck sleeve | Oat | #E9E3D6 |
| Hull band, fenders, stern skeg | Basalt | #2F3437 |
| Tyres and pads | Soot | #1C1C1C |
| Eye domes | Gloss black | #0B0B0C |
| Iris ring | Amber | #D98E2B |
| Speculum light, default | Teal | #1FA6A0 |
| Remote-session ring and speculum | Violet | #7A5CFF |
| Warning light, microphones-off LED | Signal amber | #FFB000 |
| Second colourway body | Ink | #1E2A38 |

- **Body and head:** Limestone, matte, with a fine mineral texture. Prototype: PETG prints, filled, primed and sprayed. Founders' batch: dyed and smoothed MJF nylon (brief 05: USD 3-15 a part from Chinese bureaus, estimate) with a flame-rated liner around the battery and an electronics tray in flame-rated material, because that nylon is not flame-rated. Tooled product: PC/ABS rated UL 94 V-0 around battery and electronics.
- **Hull band, fenders, skeg:** Basalt, satin. It reads as the shadow under a floating bird and hides scuffs. Tyres and pads in Soot.
- **Bill, crest, stop button:** Saffron, the only saturated colour. It marks the parts that tell you something or that you may touch. The shutter slide shows Saffron in the camera window when shut.
- **Neck:** an Oat knit sleeve over the two rigid links with a foam spacer at the elbow. It reads as a living neck, closes the joint gaps, damps servo sound, unzips for service and is washable.
- **Eyes:** gloss black domes over round AMOLED panels, rendered as bird eyes (dark iris, thin Amber ring, moving highlight), never red and never human.
- **Light:** the speculum strips on the wings (named after the coloured wing patch real ducks carry) are Teal by default, Violet only for remote sessions, Signal amber for warnings.
- **Second colourway:** Ink body with the same Saffron accent.
- Screws throughout, no glue, no coin cells. Palette, voice and marketing are adult on purpose: classification and child-privacy rules look at appearance and marketing, not the label (brief 05).

## 5. Expression system

Four channels: eyes (two AMOLED panels rendered locally at 60 frames a second), posture (neck, head, tail, sit or stand), sound, and light (speculum strips, speech glow, and the three hard-wired privacy LEDs).

- Every voice turn gets a physical acknowledgement within 150 ms, issued locally and not by the model.
- The body goes quiet to listen: hips and hub motors are off when seated, N1, N2 and the tail freeze, head speed is capped at 20%.
- Nothing moves in time with speech except light and small nods. The bill is fixed.
- The eyes never lie: when the camera is covered the lids drop and the gaze stops following people, because it cannot see them.
- Risha reacts to words, touch, sound direction and the presence of a person. It never infers a person's emotion from face or voice, in any mode.
- Sounds are its own: a designed adult voice and about 24 short synthesised sounds (soft clucks, murmurs, two-note chirps). No cartoon duck voice, no sampled animal or film sounds.
- Every expression, gesture, skill clip and look target stays inside the neck and head envelope (safety_limits.neck_head_keepout, head pitch -28 to 29 degrees at revision C); persona/expressions.json is the one authored copy of the keyframes and is checked on the revision's 3D model, moves between frames included.

| State | Eyes | Posture | Sound | Light |
|---|---|---|---|---|
| Idle, awake | Slow blinks, small saccades | Neutral S-neck, slow breathing motion, occasional tail flick | None | Off |
| Attention | Pupils widen and lock on | Head turns to the sound direction, then centres on a detected person; neck extends 10 mm; for scrutiny turns side-on and looks with one eye | Short 'mm?' | Soft white, 20% |
| Listening | Steady on the speaker | Neck tall, 8 degree tilt, large joints frozen | None | Teal bar that follows the level of the speaker's voice, proof that it hears |
| Thinking (under 3 s) | Slow sweep of a translucent third eyelid, gaze up and to one side | Head tilts 12 degrees | Soft cluck | One teal segment travelling |
| Working (background task) | Half-lidded, glances back every 10 s | Preens: head turned back, small nibbling motions at one wing. The tail ticks like a metronome at 0.5 Hz for as long as the task runs | None | Segment travelling; fills as steps complete; progress ring in one eye on request |
| Speaking | On the listener | Small nods on stress; bill still | Voice | Speech glow under the bill follows the speech envelope; speculum steady teal |
| Joy | Lower lids rise | Tail wag at 3 Hz, +/-20 degrees (a sine peaks at 377 deg/s, under the 400 deg/s tail cap; revision A's 4 Hz +/-25 sat on the cap); no hip bounce (no posture message for it) | Rising two-note chirp | Teal ripple |
| Doubt | One pupil larger, slow blink | 18 degree head tilt, one-eyed look, tail drops to one side | Falling 'hm' | Amber-white flicker |
| Asking permission | Both eyes to the front | Stands tall if it may, faces the owner squarely, holds still | Asks in words | Solid white until answered |
| Refusal or limit reached | Brief squint | Small head shake | 'Can't do that one' | One amber blink |
| Knock (needs you) | On the owner | Glides into view, sits, taps the surface twice with the soft bill tip | The tap itself | White pulse |
| Task finished | Bright, direct | Tail wag burst; if on the same surface and within 2 m, glides over and looks up | Two-note chirp, then the report | Teal fills, then off |
| Low battery | Half-lidded; a battery glyph in one eye at 15% | Slow head droop, then goes to the pad or sits and asks | 'I'm getting sleepy. Pad?' once | Short amber bar at the rear of each strip |
| Offline | Normal, small cloud-with-slash glyph | Normal | Says once what still works | Slow white pulse every 10 s |
| Remote session | Violet ring around each iris for the whole session | Normal | Says 'Remote session from (owner)' aloud at the start; no silent mode | Speculum violet |
| Camera off (crest half) | Lids half closed, no gaze following | Orients by sound only | Soft click | Camera-live LED dark (hard-wired) |
| Full privacy (crest flat) | Closed | Head turned back and tucked into the felt pocket between the wings; neck servos relax | Silent; chimes for timers still sound | Both live LEDs dark, amber microphones-off LED lit (hard-wired) |
| Held or fault | Wide | Wheels off, hips hold, neck soft | One soft note | Amber |

## 6. Mechanics

### 6.1 Joints

Ten powered axes on the default robot, one passive wheel and one manual lever. Origins are in the sitting reference pose.

| Joint | Assembly | Parent > child | Axis | Origin (x, y, z) | Range (deg) | Actuator | Peak needed (N-m) | Continuous needed (N-m) | Notes |
|---|---|---|---|---|---|---|---|---|---|
| N1_neck_base_pitch | core | torso > neck_lower_link | (0, 1, 0) | (38, 0, 113) | -50 to 75 | Feetech STS3215 12 V | 0.73 | 0.17 | lower link vertical; positive leans forward; neutral S-pose is -13.3 |
| N2_neck_elbow_pitch | core | neck_lower_link > neck_upper_link | (0, 1, 0) | (23.6, 0, 173.9) | -45 to 90 | Feetech STS3215 12 V | 0.34 | 0.08 | upper link in line with lower link; positive folds forward; neutral S-pose is +25.3 |
| H1_head_yaw | core | neck_upper_link > wrist | (0.259, 0, 0.966) | (35.5, 0, 230) | -150 to 150 | Dynamixel XL330-M288-T | 0.06 | 0.015 | head facing forward |
| H2_head_pitch | core | wrist > head_cradle | (0, -1, 0) | (34, 0, 240) | -30 to 35 | Dynamixel XL330-M288-T | 0.08 | 0.039 | bill level; positive looks up (right-hand rule about the stated axis, which points to the robot's right) |
| H3_head_roll | core | head_cradle > head | (1, 0, 0) | (40, 0, 240) | -20 to 20 | Dynamixel XL330-M288-T | 0.05 | 0.02 | head level |
| T1_tail_wag | core | torso > tail | (0, 0, 1) | (-70, 0, 109.5) | -30 to 30 | Dynamixel XL330-M288-T | 0.02 | 0.005 | tail on the centreline |
| C1_crest_privacy_lever | core | head > crest | (0, 1, 0) | (6, 0, 287) | 5 to 65 | Manual, three detents at 65, 35 and 5 degrees | 0 | 0 | blade top edge along the crown reference line, which falls 31 degrees below horizontal toward the rear with the head level; angles are measured upward from that line; No motor. The controller can read the detent, never move it |
| HL_hip_left | glide | glide_tub > swing_arm_left | (0, 1, 0) | (13.6, 53, 27.6) | -14 to 35 | Feetech STS3215 12 V | 0.87 | 0.26 | arm along body +x; positive lowers the wheel |
| HR_hip_right | glide | glide_tub > swing_arm_right | (0, 1, 0) | (13.6, -53, 27.6) | -14 to 35 | Feetech STS3215 12 V | 0.87 | 0.26 | arm along body +x; positive lowers the wheel |
| DL_wheel_left | glide | swing_arm_left > hub_motor_left | (0, 1, 0) | (60.9, 72, 36) | -180 to 180 | Direct-drive hub motor, 72 mm (DDSM210 class) | 0.25 | 0.1 | Bench-gate requirements, not datasheet values |
| DR_wheel_right | glide | swing_arm_right > hub_motor_right | (0, 1, 0) | (60.9, -72, 36) | -180 to 180 | Direct-drive hub motor, 72 mm (DDSM210 class) | 0.25 | 0.1 | Bench-gate requirements, not datasheet values |
| TW_tail_wheel | glide | stern_skeg > tail_wheel | (0, 1, 0) | (-100, 0, 24) | -180 to 180 | Passive 48 mm omni wheel | 0 | 0 |  |

Hip arm angles: -10.1 degrees seated (servo off, the wheel rests on the surface under its own weight), 13.5 degrees standing, 33 degrees in the tall pose (2 degrees inside the 35 degree stop, so the spine clamp does not cut it). Peak and continuous needs for the wheels are the bench-gate requirements, not datasheet values.

Passive and protective parts: the two front pads; breakaway clutches K1 at N1 and K2 at N2 (three sprung balls in an asymmetric pattern between servo horn and link, release at 1.6 N-m, re-seat in one position only so no extra sensor is needed); the soft bow skirt; the hull itself, which bottoms out on a desk edge if a wheel ever leaves it.

### 6.2 Actuators

| Model | Qty | Used at | Stall (N-m) | Rated (N-m) | Volts | Mass (g) | Unit USD | Verified | Note |
|---|---|---|---|---|---|---|---|---|---|
| Feetech STS3215 12 V | 4 | N1, N2, HL, HR | 2.94 | 1 | 12 | 55 | 22 | no | Stall torque at 12 V corroborated in brief 02; rated torque, speed (45 rpm), stall current and price are unverified |
| Dynamixel XL330-M288-T | 4 | H1, H2, H3, T1 | 0.52 | 0.1 | 5 | 18 | 27.49 | yes | Specifications confirmed against the maker's data in brief 02; continuous torque is the maker's estimate; price is unverified |
| Direct-drive hub motor, 72 mm (DDSM210 class) | 2 | DL, DR | 0.25 (assumed) | 0.2 | 18 | 260 | 40 | no | Torque and speed are from memory (rated about 0.2 N-m, stall placeholder 0.25 N-m = the bench-gate peak, about 210 rpm no-load at 18 V); listings (research brief 06) give 0.25 N-m rated, 0.85 N-m locked rotor, 260 g. Mass 260 g (listing) is used in the roll-up. Bench gate G0 in weeks 1-2 replaces every figure |

The STS3215 torque is taken as proportional to supply voltage (estimate): 2.94 N-m at 12.0 V, 2.65 at the pack's nominal 10.8 V, 2.35 at 9.6 V.

Hub motor: the budgets keep the conservative assumed figures (0.25 N-m peak, 0.2 N-m rated, 210 rpm) until the bench gate; the listings in research brief 06 give 0.25 N-m rated, 0.85 N-m locked rotor and 260 g, and the heavier listed mass is in the roll-up. The bench gate adds a low-voltage run (9.0, 10.8 and 12.6 V without the boost stage) and a noise measurement (at most 35 dB(A) at 1 m gliding at 0.15 m/s).

### 6.3 Links

| Link | Length or size (mm) | Mass (g) | Contents |
|---|---|---|---|
| Torso | 170 x 132 x 86 | 622 | Shell and wing strakes, frame, keel plate, computer, power board, spine and inertial sensor, N1 servo, tail servo and tail, fan, sensors, wiring |
| Lower neck link | 62.6 pivot to pivot | 85 | Structure with clutch K1; N2 servo at its top |
| Upper neck link | 57.4 pivot to pivot | 66 | Structure with clutch K2, wrist bracket, H1 and H2 servos |
| Sleeve and trunk cable | spans both links | 32 | Knit sleeve, foam spacer, eight-conductor trunk |
| Head | 130 x 98 x 88, plus 40 bill | 267 | Shell, fixed bill, speaker and chamber, two eye modules, microphone board, camera, hub, crest lever, H3 servo |
| Glide chassis | 170 x 132 x 38 hull band | 695 | Tub, fenders, keel plate, two hip servos, battery and bay, boost stage, board, sensors, contacts, pads, skeg |
| Swing arm (2) | 48 pivot to wheel axis | 20 | Each; printed arm with outboard bearing |
| Drive wheel (2) | 72 diameter x 30 | 260 | Each; hub motor with tyre (mass unverified) |
| Tail wheel | 48 diameter x 26 | 52 | Omni wheel, axle, bracket |

### 6.4 Parts table

Every part of the default robot. Box is the approximate bounding box (x, y, z extents); centre is the position of its centre in the sitting frame. Masses are estimates until the week-5 weigh-in.

| Part | Assembly | Role | Material | Box (mm) | Centre (x, y, z) | Mass (g) |
|---|---|---|---|---|---|---|
| head_shell | core | Upper and lower head shells; carries crown mesh and eye bezels | PETG print 1.6 mm (product: PC/ABS V-0) | 130 x 98 x 88 | (27, 0, 246) | 70 |
| bill | core | Fixed bill with a soft silicone-capped tip used for the desk knock; no actuator | PETG core, TPU 95A tip with a bonded silicone cap (Shore 30A, 4 mm thick over the tip) | 40 x 44 x 15 | (112, 0, 238) | 16 |
| head_frame_speaker_chamber | core | Inner frame and sealed speaker chamber in the rear 40 mm of the head, outside the reach of the neck and the head-pitch servo; the crest groove is moulded into its roof | PETG print, gasketed | 42 x 90 x 60 | (-17, 0, 242) | 18 |
| eye_module_left | core | 1.43 in round AMOLED with ESP32-S3 behind a 40 mm smoked dome; the box is the extent of the tilted module, whose bezel stands proud of the egg | Waveshare board, PC dome | 40 x 44 x 46 | (52, 37, 250) | 24 |
| eye_module_right | core | 1.43 in round AMOLED with ESP32-S3 behind a 40 mm smoked dome; the box is the extent of the tilted module, whose bezel stands proud of the egg | Waveshare board, PC dome | 40 x 44 x 46 | (52, -37, 250) | 24 |
| mic_array | core | reSpeaker Flex XVF3800: four-microphone ring under the crown mesh plus DSP board | PCB, rubber microphone boots | 56 x 56 x 8 | (38.5, 0, 270.5) | 20 |
| speaker_driver | core | 36 mm 4 ohm 3 to 5 W full-range driver, 15 mm deep or less at the back of the head, firing rearward through the nape grille; its magnet is balance mass behind the head pitch axis | Off-the-shelf driver | 15 x 36 x 36 | (-20.5, 0, 246) | 22 |
| amplifier | core | Analog-input class-D amplifier fed by the XVF3800 output and by a filtered PWM chime output of the left eye controller (chimes still sound when the microphone board is unpowered); stands on the right inner wall | PCB module | 30 x 6 x 20 | (20, -35.5, 236) | 5 |
| camera_module | core | Wide-angle USB (UVC) camera, split type: sensor and lens head at the brow behind the crest-driven shutter, on a flex to its bridge board (camera_bridge_board) | Lens and sensor head on flex (module class, listing not yet chosen; unverified) | 10 x 10 x 10 | (78, 0, 255) | 3 |
| camera_bridge_board | core | USB (UVC) bridge board of the split camera, standing on the left inner wall behind the eye | PCB module (size assumed from 32 x 32 mm UVC boards; unverified) | 32 x 5 x 32 | (20, 36, 244) | 5 |
| usb_hub_head | core | 4-port USB 2.0 hub: microphone board, camera, left eye board, right eye board; stands on the right inner wall above the amplifier | PCB module | 30 x 5 x 20 | (20, -35.5, 258) | 5 |
| crest_lever_assembly | core | Manual three-detent privacy lever: cam, detent, two rail switches, three LEDs in a 10 mm housing above the microphone board; the cam pulls the camera shutter wire | Silicone blade, PETG cam, steel detent ball | 24 x 12 x 10 | (6, 0, 282) | 14 |
| head_lights_touch | core | Speech-glow LEDs under the bill root and crown touch electrode | SK6812 RGBW, copper tape | 30 x 30 x 4 | (60, 0, 236) | 5 |
| servo_H3_head_roll | core | Head roll actuator inside the head, ahead of the pitch axis with its output face 15 mm in front of it, shaft along x | Dynamixel XL330-M288-T | 26 x 34 x 20 | (64, 0, 240) | 18 |
| head_wiring_fasteners | core | Head harness, heat-set inserts, screws | Mixed | 60 x 60 x 40 | (40, 0, 244) | 18 |
| neck_lower_link | core | Lower neck link, 62.6 mm pivot to pivot, with breakaway clutch K1 at the collar | PETG print, steel detent balls | 36 x 44 x 63 | (30.8, 0, 143.5) | 30 |
| servo_N2_neck_elbow | core | Neck elbow pitch actuator standing in the lower link with its shaft at the elbow, along y | Feetech STS3215 12 V | 25 x 35 x 45 | (23.6, 0, 160.9) | 55 |
| neck_upper_link | core | Upper neck link, 57.4 mm pivot to pivot, with clutch K2 and the wrist bracket | PETG print | 36 x 44 x 57 | (29.6, 0, 202) | 30 |
| servo_H1_head_yaw | core | Head yaw actuator in the upper neck link below the pitch servo, axis along the link, hollow horn for the trunk cable | Dynamixel XL330-M288-T | 20 x 34 x 26 | (28.5, 0, 204) | 18 |
| servo_H2_head_pitch | core | Head pitch actuator at the wrist, shaft along y, body lying rearward from the pitch axis (shaft 9.5 mm from its front end), clear of the roll servo over the whole pitch range | Dynamixel XL330-M288-T | 34 x 26 x 20 | (26.5, 0, 240) | 18 |
| neck_sleeve | core | Knit sleeve with foam spacer at the elbow; hides joints, damps servo sound, closes pinch gaps | Polyester knit, PU foam | 50 x 52 x 120 | (29, 0, 175) | 12 |
| neck_trunk_cable | core | Eight-conductor trunk: 5 V logic, 5 V servo, 2 x ground, Dynamixel data, USB D+ and D-, shield | 22 AWG silicone power, shielded twisted pair USB | 10 x 10 x 180 | (29, 0, 175) | 20 |
| torso_shell | core | Back, flanks, chest and the two fixed wing strakes with the lifting grips | PETG print 1.6 to 2.0 mm (product: PC/ABS V-0) | 170 x 132 x 86 | (-3, 0, 87) | 150 |
| torso_frame | core | Inner frame: collar for N1, computer tray, power tray, bolts to the keel plate | PETG print | 150 x 110 x 70 | (-3, 0, 80) | 75 |
| keel_plate_core | core | Structural half of the keel interface: four tapped M4 holes and two dowel holes | 6061 aluminium, 4 mm, lightened | 96 x 64 x 4 | (0, 0, 46) | 48 |
| keel_connector_core | core | 14-way keel connector, core half | Molex Micro-Fit 3.0 class (rating from memory, unverified) | 24 x 12 x 10 | (0, 26, 49) | 8 |
| compute_pi5 | core | Brain: Raspberry Pi 5 8 GB with active cooler and 64 GB card | PCB | 85 x 56 x 22 | (-30, 0, 66) | 75 |
| power_board | core | Charger, three 5 V buck converters, Pi-branch e-fuse, small-servo rail switch, battery monitor | Protoboard with modules (product: main board) | 80 x 50 x 15 | (-16.5, 0, 96) | 45 |
| spine_controller_imu | core | Realtime safety and motion controller (RP2350) with bus buffers, plus BNO085 IMU | Pico 2 on carrier | 55 x 30 x 12 | (44, 0, 60) | 22 |
| servo_N1_neck_base | core | Neck base pitch actuator standing inside the collar with its shaft at the collar, along y | Feetech STS3215 12 V | 25 x 35 x 45 | (38, 0, 100.5) | 55 |
| servo_T1_tail | core | Tail wag actuator | Dynamixel XL330-M288-T | 20 x 34 x 26 | (-70, 0, 109.5) | 18 |
| tail | core | Upswept tail wedge; background-task metronome | TPU 95A print, 60% infill | 42 x 54 x 24 | (-108, 0, 124) | 16 |
| fan_and_duct | core | 30 mm exhaust fan (low-profile, 30 x 30 x 15 class) and duct to the stern vent | Fan, PETG duct | 29 x 30 x 17 | (-71.5, 0, 87.6) | 10 |
| depth_sensor | core | VL53L8CX 8x8 time-of-flight sensor behind the chest window, board facing forward and tilted 25 degrees down | PCB carrier | 4 x 18 x 13 | (72, 0, 84) | 3 |
| touch_and_speculum_lights | core | Back and grip touch electrodes, touch controller, two speculum light strips | Copper tape, MPR121, SK6812 RGBW | 120 x 132 x 40 | (-20, 0, 100) | 12 |
| stop_button_power_usbc | core | Hardware stop button (on the back at x = -55), power switch and USB-C port (stern panel, this box); the box bounds the stern panel only | Panel parts | 12 x 40 x 16 | (-80, 0, 76) | 10 |
| torso_wiring | core | Torso harness | Silicone wire, JST and Micro-Fit | 120 x 100 x 60 | (0, 0, 80) | 45 |
| torso_fasteners | core | Heat-set inserts and screws | Brass, steel | 120 x 100 x 60 | (0, 0, 80) | 30 |
| glide_tub | glide | Hull band: chassis tub with battery tunnel, hip mounts and belly | PETG print | 170 x 132 x 38 | (-3, 0, 25) | 98 |
| fender_left | glide | Wheel arch over the left wheel, carries the left bow cliff sensor (with a conical sight window) and, on an outrigger printed with it, the left side cliff sensor | PETG print | 80 x 32 x 72 | (60, 72, 42) | 21.5 |
| fender_right | glide | Wheel arch over the right wheel, carries the right bow cliff sensor (with a conical sight window) and, on an outrigger printed with it, the right side cliff sensor | PETG print | 80 x 32 x 72 | (60, -72, 42) | 21.5 |
| bow_skirt_bumper | glide | Soft bow lip, 96 wide, following the bow inside the wheels, that presses the two bumper switches | TPU 95A print | 17 x 96 x 24 | (79.5, 0, 18) | 11 |
| keel_plate_glide | glide | Undercarriage half of the keel interface with connector | 6061 aluminium, 3 mm | 96 x 64 x 3 | (0, 0, 42.5) | 38 |
| servo_HL_hip_left | glide | Left hip swing-arm actuator | Feetech STS3215 12 V | 45 x 35 x 25 | (26, 31.2, 27.6) | 55 |
| servo_HR_hip_right | glide | Right hip swing-arm actuator | Feetech STS3215 12 V | 45 x 35 x 25 | (26, -31.2, 27.6) | 55 |
| swing_arm_left | glide | 48 mm swing arm with outboard bearing | PETG print, steel shaft | 60 x 6 x 16 | (37, 53, 31) | 20 |
| swing_arm_right | glide | 48 mm swing arm with outboard bearing | PETG print, steel shaft | 60 x 6 x 16 | (37, -53, 31) | 20 |
| hub_motor_left | glide | Direct-drive hub motor with tyre, integrated drive and encoder | DDSM210 class (listing mass 260 g; torque figures unverified) | 72 x 30 x 72 | (60.9, 72, 36) | 260 |
| hub_motor_right | glide | Direct-drive hub motor with tyre, integrated drive and encoder | DDSM210 class (listing mass 260 g; torque figures unverified) | 72 x 30 x 72 | (60.9, -72, 36) | 260 |
| tail_wheel | glide | 48 mm double-row omni wheel on a snap-out axle | Off-the-shelf omni wheel | 48 x 26 x 48 | (-100, 0, 24) | 52 |
| stern_skeg | glide | Fairing around the tail wheel, carries the two stern cliff sensors; underside raked from 6 mm at the front to 22 mm at the rear so the stern clears the floor when the chest rises | PETG print | 56 x 64 x 46 | (-100, 0, 29) | 22 |
| battery_L | glide | 3S1P 21700 cartridge, 54 Wh, slides out of the left flank | Li-ion cells, protection board, rigid shell | 72 x 78 x 25 | (-36, 0, 24.5) | 245 |
| battery_bay_and_hatch | glide | Battery tunnel liner (0.5 mm flame-rated sheet), latch, coin-turn hatch and hatch switch | Flame-rated liner, PETG hatch | 72.6 x 105.8 x 27.2 | (-37, 13.1, 24.3) | 22 |
| boost_18v_and_motor_switch | glide | 18 V boost stage for the hub motors and the undercarriage actuator rail switch gated by MOTOR_ENABLE; on the hull floor ahead of the hip servos, turned across the hull, clear of the front keel-screw columns | PCB modules | 22 x 45 x 12 | (61, 0, 18) | 18 |
| glide_board | glide | Body-identity memory, I2C multiplexer for the cliff sensors, GPIO expander, hold-up capacitors; stands on edge along the right hull wall | Protoboard | 60 x 10 x 20 | (-32.5, -45, 28) | 10 |
| cliff_sensors_x4 | glide | Six single-zone time-of-flight sensors (positions in the sensor table; revision C adds the side pair on outrigger brackets) | PCB breakouts | 8 x 8 x 3 | (-9, 0, 24) | 8 |
| bumper_switches_x2 | glide | Two switches behind the bow skirt | Microswitches | 6 x 12 x 6 | (84, 0, 18) | 6 |
| belly_contact_board | glide | Two sprung leaf charging contacts and the dock magnet | FR4, phosphor bronze | 60 x 20 x 3 | (-20, 0, 7) | 10 |
| front_pad_left | glide | Seat pad | Silicone 40A | 20 x 20 x 6 | (48, 46, 3) | 2 |
| front_pad_right | glide | Seat pad | Silicone 40A | 20 x 20 x 6 | (48, -46, 3) | 2 |
| glide_wiring | glide | Undercarriage harness | Silicone wire | 150 x 110 x 20 | (0, 0, 25) | 28 |
| glide_fasteners | glide | Heat-set inserts and screws | Brass, steel | 150 x 110 x 20 | (0, 0, 25) | 22 |

### 6.5 Mass roll-up

| Group | Mass (g) | Share of roll-up |
|---|---|---|
| Head | 267 | 11.2% |
| Neck | 183 | 7.7% |
| Torso | 622 | 26.1% |
| **The duck core** | **1072** | 45.1% |
| Glide undercarriage (with battery) | 1307 | 54.9% |
| **Roll-up** | **2379** |  |
| Contingency 6% | 143 |  |
| **Design mass (mass_g_target)** | **2522** |  |
| Hard cap | 2750 |  |

Centre of mass from the parts table (estimate): sitting (13.5, -0.1, 79.8), standing (6.3, -0.1, 88.8). The duck core alone has its centre of mass 96 mm above the keel plane. The head is 10.6% of design mass. One mass ledger is kept and updated weekly; all checks below use the design mass of 2.522 kg, with the 2.75 kg cap where stated.

### 6.6 Torque checks, arithmetic shown

Gravity 9.81 m/s2. Every margin is after the firmware torque cap, which is what the joint can actually use.

**N1, neck base. Worst case: both links horizontal at full forward reach** (conservative: the joint stops at 75 degrees in revision B).

- Head: 0.267 kg x 0.134 m = 0.03578
- Wrist servos and bracket: 0.05 kg x 0.114 m = 0.0057
- Upper link structure: 0.024 kg x 0.088 m = 0.00211
- N2 servo: 0.055 kg x 0.062 m = 0.00341
- Lower link: 0.03 kg x 0.031 m = 0.00093
- Sleeve and trunk cable: 0.032 kg x 0.057 m = 0.00182
- Sum 0.04975 kg-m, times 9.81 = **0.488 N-m**
- STS3215 with the 50% cap: 1.47 N-m at 12 V, 1.32 at 10.8 V, 1.18 at 9.6 V. Margin **2.71 times at nominal voltage**, 3.01 at 12 V, 2.41 at 9.6 V
- Leaning 20 degrees forward to listen: 0.167 N-m. In the neutral S-pose (N1 -13.3, N2 +25.3) the head sits almost over the collar and the holding torque is about 0.03 N-m (simulated 0.032), so the neck holds cool and quiet
- The clutch releases at 1.6 N-m, above the capped servo torque at nominal voltage and far below gear damage

**N2, elbow, upper link horizontal:** 0.224 N-m; margin 5.9 times after the cap at 10.8 V.

**H2, head pitch (the small servo with the least room).** Design rule: head centre of mass within 15 mm of the pitch axis, with the speaker magnet behind the axis as balance. 0.267 kg x 9.81 x 0.015 m = **0.039 N-m**, 39% of the 0.1 N-m continuous estimate. At 25 mm it is 0.065 N-m (65%). The week-3 gate accepts up to 20 mm; beyond that the audio moves to the chest.

**Hips, standing.** Each wheel carries 8.12 N at the design mass. The hub motor hangs on the swing arm, so its weight does not load the hip servo: (wheel load less the hub-motor weight) x the 47.7 mm horizontal lever, less half the arm's weight x the lever, = **0.261 N-m** static (9% of stall; revision A's 0.392 multiplied the whole contact load by the lever; the simulation gives 0.229). 0.522 N-m with a factor of 2 for bumps. With the 60% cap the servo gives 1.59 N-m at 10.8 V: margin **6.09 times static, 1.83 times dynamic** (1.62 at 9.6 V; 0.287 N-m static at the 2.75 kg cap). Dynamics set the hip speed, not statics: sitting, standing and going tall at the hard-cap mass, the servo command (which includes the motor's own speed-dependent drag, unverified) peaked at 1.71 N-m at 90 deg/s, over the 60% cap at 10.2 V (1.50 N-m), and at **1.26 N-m at 60 deg/s**, under the cap at 9.6 V (1.41 N-m). So the hip speed cap is **60 deg/s**; commanded posture moves run at 29.5 deg/s (0.8 s) and reflex sits at 45 deg/s (0.96 s from tall in simulation). Peak output torque at the cap 0.87 N-m. It sits after 20 s without motion, so the hips never hold for long.

**Wheels.** Radius 36 mm. Per wheel:

- Hard floor, accelerating at 0.6 m/s2 with 3% rolling resistance: **0.040 N-m**
- Low rug at 8% rolling resistance on a 5 degree slope: **0.074 N-m**, the worst continuous case
- Emergency braking at 2.0 m/s2: 0.090 N-m
- Speed for the 0.18 m/s top speed (floor confirmed; 0.15 m/s otherwise): 47.75 rpm
- Motor (all unverified, from memory): about 0.2 N-m rated, about 210 rpm no-load at 18 V. If that holds, the rated torque is 2.7 times the worst continuous case and 5 times the hard-floor case
- Bench gate G0 (weeks 1-2), which replaces the remembered figures: at least 0.1 N-m continuous (1.35 times the worst case), at least 0.25 N-m for 2 s, at least 120 rpm, at most 260 g, at most 35 dBA at 1 m at 0.15 m/s; plus a run at 9.0, 10.8 and 12.6 V without the boost stage

Edges and cables. Static torque for a driven wheel to climb a square edge of height h is wheel load x sqrt(h x (2R - h)); the tail wheel (radius 24 mm, load 8.33 N) must then be pulled over by tyre traction (friction 0.7 assumed, estimate).

| Edge (mm) | Drive torque per wheel (N-m) | Friction needed at the edge | Force to pull the tail over (N) | Traction available (N) |
|---|---|---|---|---|
| 4 | 0.134 | 0.52 | 5.5 | 11.4 |
| 6 | 0.162 | 0.66 | 7.4 | 11.4 |
| 8 | 0.184 | 0.81 | 9.3 | 11.4 |
| 10 | 0.202 | 0.96 | 11.6 | 11.4 |

Reading the table: 6 mm is inside both the remembered rated torque and ordinary tyre friction; 8 mm needs more friction than a tyre on a square wooden edge reliably gives; at 10 mm the tail cannot be pulled over. So the day-one rating is **6 mm square edges, 8 mm rounded thresholds, cables up to about 6 mm**, all to be measured at gate G1. Above that it asks to be carried.

### 6.7 Stability, stopping and edges

- Stand pose: body pitched 7 degrees chest-up about the tail wheel (12.76 degrees in the tall pose at hip 33); the collar rises 16.1 mm (28.3 mm tall). Ground clearance standing: 7.6 mm at the stern of the hull (the skeg behind it is raked; its measured clearance in each pose is in the parts table entry for stern_skeg), 18.3 mm amidships, 18.2 mm under the pads. Sitting, the belly is 6 mm off the surface and the pads carry 77% of the weight
- Braking: raised slowly, the robot would pitch at 5.93 m/s2 (closed form), a margin of 2.97 times over the 2.0 m/s2 brake. Applied as a step, as every emergency stop is, the compliant hips and neck overshoot and the tail wheel lifts at 4.95 m/s2 in the worst simulated level case (standing; the tall pose no longer travels): the stated margin is **2.48 times** (rule: at least 2). Facing down a slope the step lifts the tail sooner (1.93 at 7 degrees with the 2.0 brake), so in slope mode (from 2 degrees) the brake is 1.8 m/s2: worst margin 2.14 at 7 degrees. Planned stops ramp the brake rate over 0.2 s; emergency stops use the step
- Side tip, static: 24.7 degrees standing, 21.7 degrees sitting on the pads (then a wheel or the hull edge takes over), 22.0 degrees in the tall pose. Support: Revision C: support at the contact centres (pad centres sitting, tyre centres standing and tall) and the tail wheel on its roller row away from the tip side (stability.tail_wheel_roller_row_y_mm), the worst case. Recomputed by budgets.py from the parts table; cross-checked on the posed CAD by cad/tip.py
- Slopes (simulated held slopes, standing, the only travelling pose; first failure at floor friction 0.5 / 0.4 / 0.3: 14 / 12 / 9.25 degrees, so 2.0 / 1.7 / 1.3 times the rule): the first failure is not a tip but a slide. The spine stops and sits above **7 degrees** held for 0.5 s; from 2 degrees the wheels run in slope mode (0.12 m/s, turn on the spot 30 deg/s, brake 1.8 m/s2); the day-one rating stays 5 degrees
- Kinetic energy: 0.028 J at 0.15 m/s, 0.041 J at the 0.18 m/s top speed (revision B's 0.20 and 0.25 m/s: 0.05 and 0.079 J; revision A's 0.35 m/s: 0.154 J). A fall from a 0.75 m desk would be 18.6 J, which is why the edge programme in week 7 exists
- Stopping distance with the worst-case 55 ms from edge to brake: 13.9 mm from 0.15 m/s; 18 mm from 0.18 m/s; 10.6 mm from 0.12 m/s in slope mode at 1.8 m/s2; 3.4 mm from 0.05 m/s in reverse (revision B's 0.20 and 0.25 m/s: 21 and 29.4 mm; revision A's 0.35 m/s: 49.9 mm)
- Bow cliff sensors look 40 mm ahead of the wheel contact and 12 mm outboard of it. The side pair on outriggers at (80, +/-96, 12) mm looks 24 mm outboard of the wheel centre, its floor spot 24.1 mm ahead of the wheel contact standing, and covers edges met nearly parallel or at 50 to 90 degrees, where the bow pair is too close to the tyre. Edge to brake takes at most 55 ms (10 ms sampling, two confirming readings, up to 10 ms of loop jitter (realtime_controller.loop_timing), 5 ms latency, 20 ms reaction). The cliff beam is assumed to be a 25 degree cone that keeps reading the desk while any part of its spot is on it (VL6180X class, not measured; bench gate in week 7). Simulated worst case over design and hard-cap mass, tyre friction 0.3 to 0.8, sampling phase, 45 and 60 ms edge to brake (60 ms covers the 55 ms worst case), a thin ray and the cone, closest approach of any wheel at any time: **15.4 mm at 0.15 m/s** on the cliff sensors alone (rule at least 15); **16.2 mm at 0.18 m/s** with the depth sensor confirming 300 mm of floor (rule 15), and 11.9 mm if the depth sensor wrongly confirms floor (single-fault rule 10); **17.5 mm reversing** by the retrace rule (rule 10); **17.9 mm in arcs** (rule 15). With the cone, revision B's 0.20 m/s left 9.4 mm, so the caps are 0.15 and 0.18 m/s
- Stern cliff sensors sit 18 mm (seated; 15.2 standing, 13.1 tall: stability.sensor_lead_mm) behind and 28 mm outboard of the tail wheel contact. Revision C: a conical sight window through the skeg's aft edge (25 deg cone + 1 mm; the revision B skeg clipped the cone by 2.8 mm3): view clear in every pose. Turning on the spot at the 50 deg/s cap swings the tail at 0.1395 m/s and stops it in 12.5 mm with the 55 ms worst case, leaving 15.5 mm of the 28 mm lead (rule at least 10 mm, as reversing). Revision A's 90 deg/s cap would leave under 1 mm with that timing, so the yaw cap is 50 deg/s (closed form, conservative). Simulated turns on the spot beside a desk edge (cone, 60 ms) leave at least 15.2 mm at 50 deg/s, and 13 mm at 30 deg/s on a 7 degree slope in slope mode; 65 deg/s slid the tail past the edge on a slippery 7 degree slope, so the cap is 50 deg/s (30 in slope mode)
- If a drive wheel does leave a desk edge, the hull bottoms out with the centre of mass about 54 mm inboard: the robot is stranded, not dropped
- On glass or glossy black surfaces time-of-flight sensors may report no floor; the robot then refuses to travel, which is the safe failure

### 6.8 Contact forces

Borrowed reference: 140 N quasi-static for an adult hand (brief 05, from memory there); the aim is far lower because children will be in the room.

| Where | Limit | Lever (mm) | Force (N) |
|---|---|---|---|
| Bill tip during a knock | N1 torque-limited to 0.40 N-m for the whole descent and the press, press from measured contact; impact limited by the 10 deg/s final approach from 25 mm and the silicone cap | 117 | 8 held; 12 impact |
| Neck elbow at the 50% cap, nominal voltage, inside sleeve and foam | 1.32 N-m | 52 | 25 |
| Neck at clutch release (lifting or forcing the neck) | 1.6 N-m | 114 | 14 |
| Wheel retracting into its arch at the 25% cap | 0.73 N-m at 12 V | 48 | 15 |
| Finger under a front pad while sitting down | Weight on one pad | - | 10 |
| Head or tail servo at 0.6 A | About 0.2 N-m | 50 | 4 |

Wheel arches keep at least 12 mm clear all round (toy hinge rule: a gap that admits 5 mm must admit 12 mm). The knock has two limits, held force (at most 8 N) and impact (at most 12 N), met by a slow approach from 25 mm above the estimated surface with N1 capped at 0.4 N-m for the whole descent, a press of at most 3 degrees past the measured contact, and a 4 mm Shore 30A silicone cap on the bill tip: simulated at most 7.74 N held and 8.39 N impact over surfaces 10 mm off the estimate, including a 3x stiffer tip, with the head at 28 degrees; the held force leaves only 0.26 N to the 8 N limit, with an unverified head mass, so the force plate at the safety week must confirm it. A surface more than about 2 mm below the knock pose's reach is a miss: the spine never drives N1 past 73 degrees, so the bill does not touch it. Revision B's fast move to 10 mm above the estimate met a surface 10 mm high at 36.7 N; revision A's tap at the full N1 speed simulated at 32 N, which a torque cap cannot prevent. Sitting down takes 0.8 s and stops and re-stands if the hip load does not fall as expected, which is how a hand under the hull is detected. Stall for 100 ms makes any joint limp.

### 6.9 The keel interface

The one mechanical and electrical joint between the duck core and any undercarriage. Published.

- Keel plane: z = 44 mm with Glide sitting; z = 200 mm with Wade in its ready stance
- Core plate: 6061 aluminium, 96 x 64 x 4 mm, four tapped M4 holes on the revision C pattern (front pair 16 apart, rear pair 50 apart). Undercarriage plate: 6061 aluminium, 96 x 64 x 3 mm, four 4.5 mm clearance holes on the revision C pattern (front pair 16 apart, rear pair 50 apart)
- Bolt pattern (revision C, P1; a hard-limit change awaiting the lead's approval): front pair at (x, y) = (40, 8), (40, -8), rear pair at (-40, 25), (-40, -25); 80 mm long, 16 mm apart at the front (between the Glide hip servos), 50 at the rear; all four driven from below with a plain driver once the battery is out (Wade needs the clearance holes in keel_interface.mechanical.wade_side_access). Screws: M4 x 10 captive, 2.0 N-m
- Location: two 4 mm steel pins on the centreline: a round hole at x = +30 and a slot at x = -30. Connector window: 24 x 12 mm at x = 0, y = +26
- Plates to printed frames: six M3 screws into heat-set inserts on each side, spread over the plate
- Connector: 14-way, two rows of seven, Molex Micro-Fit 3.0 class in the prototype (current rating from memory, unverified; no pin carries more than 5 A)
- Each undercarriage carries its own pack and powers its own actuators through a rail switch gated by MOTOR_ENABLE. The core draws at most 5.5 A from VBAT for a moment (computer at full load with both neck servos and all four small servos at their caps) and under 1.5 A on average, and holds the charger

| Pin | Name | Direction | Detail |
|---|---|---|---|
| 1 | VBAT | undercarriage to core | Pack voltage, 9.0-12.6 V, fused at 7.5 A in the undercarriage |
| 2 | VBAT | undercarriage to core | Second pin |
| 3 | GND | both |  |
| 4 | GND | both |  |
| 5 | DOCK_IN | undercarriage to core | 15 V from the charging contacts to the charger in the core, 3 A |
| 6 | BUS_A | both | Feetech servo data, half duplex, 1 Mbps (Glide hips) |
| 7 | UC_TX | core to undercarriage | Serial to the undercarriage: hub motor bus on Glide, gait controller on Wade |
| 8 | UC_RX | undercarriage to core | Serial return |
| 9 | MOTOR_ENABLE | core to undercarriage | Driven only by the spine and broken by the stop button; pulled low in the undercarriage; low removes power from every undercarriage actuator |
| 10 | I2C_SCL | core to undercarriage | Identity memory, cliff sensors, GPIO expander |
| 11 | I2C_SDA | both |  |
| 12 | BODY_PRESENT | undercarriage to core | Tied to ground in the undercarriage |
| 13 | 3V3_AUX | core to undercarriage | 300 mA for the identity memory and sensors |
| 14 | PACK_NTC | undercarriage to core | Pack thermistor |

**Body identity.** I2C EEPROM with a factory serial number (24AA02E64 class, from memory) at address 0x50; an authenticated chip is the production option. Contents: body type (0x01 Glide, 0x02 Wade); hardware revision; serial number; pack types allowed and charge current; calibration: wheel radius, hip zero offsets or leg joint zeros; CRC-32. The limit tables live in the spine's own firmware; the chip only selects one. Unknown type or bad checksum: MOTOR_ENABLE stays low and the duck works as a seated talker.

### 6.10 The pad

- Any-heading contact pad for desk or floor: 260 mm across, 9 mm high at the centre, 2 mm rim with a 16 degree ramp, 320 g with a non-slip base
- Contacts on the pad: centre disc 24 mm across and a concentric ring from 20 to 44 mm radius, both standing 3 mm proud of the flat top (no boss; see dock.profile). On the robot: two sprung leaf contacts on the belly at (-4, 0) and (-36, 0), 32 mm apart. Any heading; position tolerance about 10 mm
- Wheel groove: radius 96 mm, 16 mm wide, 2 mm deep. All three wheels sit at 96 mm from the dock point, so the standing robot settles into the groove and is centred before it sits. Unproven; tested at gate G1 (drive wheels at 96.3 mm, tail wheel at 96 mm from the dock point (-4, 0))
- Contacts are dead until a Hall sensor in the pad sees the belly magnet and a 1 mA identity check passes; then an e-fuse limits current to 3 A
- 15 V from a USB-C power-delivery trigger and a third-party certified 45 W adapter; no mains voltage in our product
- A clip-on upright reed marker for finding from up to 1.5 m, four small markers on the pad top for the last 0.5 m; line of sight only on day one. The fixed bill hides the camera's central view more than about 12 degrees below its axis (budgets.py: the bill tip sits 12 degrees below the camera axis), so the last half metre is done with the head turned to one side (proven or not at gate G1)
- Drive on standing, settle in the groove, sit; the belly contacts meet disc and ring. Seated on the pad the body does not turn; the head turns to whoever speaks
- The Wade rump rest carries the same two contacts at the same 32 mm pitch, so the same pad charges it; self-docking on legs is deferred
- Fallback: if the groove does not centre reliably: camera-only alignment and a 30 mm centre disc with a 16-48 mm ring

## 7. Electronics

### 7.1 Processors

| Role | Prototype | Product | Owns |
|---|---|---|---|
| Brain | Raspberry Pi 5, 8 GB, 64-bit Raspberry Pi OS, active cooler, 64 GB card | Compute Module 5 on a socketed carrier; 4 GB only if the measured footprint after 8-hour sessions stays under 3 GB | Claude Agent SDK (product mode); unmodified Claude Code (owner mode); bodyd; voiced; visiond; mindd; setupd; updated |
| Spine (safety and motion) | Raspberry Pi Pico 2 (RP2350) on a carrier | RP2350 on the main board, signed boot | Feetech bus A (N1, N2, hips); Dynamixel bus B (H1, H2, H3, T1); hub motor serial bus; MOTOR_ENABLE line; small-servo rail switch; inertial sensor; cliff, depth and bumper sensors; back and grip touch; battery monitor; body-identity check; watchdog |
| Eyes | Two Waveshare ESP32-S3 AMOLED boards whose firmware contains no radio code (build check, assembly scan) | One controller without a radio (RP2350 class) driving two bare panels | Eye rendering at 60 fps, crown touch, crest report, stored chimes; they idle by themselves if the brain is silent for 2 s |
| Gait controller (Wade only) | Raspberry Pi Pico 2 in the pelvis | RP2350 on the pelvis board | Frozen walking policy at 50 Hz, ten leg servos, leg limits |

Final say on all motion. Accepts intent frames with an expiry of at most 250 ms. Neck, head and tail targets are intent frames in every build, but a neck or head target is accepted only inside the CAD-verified envelope of safety_limits.neck_head_keepout (N1 -46 to 73, N2 10 to 60, N1 + N2 at most 106; H1 -148 to 148, H3 -18 to 18, H2 from -28 up to 29 - 0.175 |H1| - |H3|/2); tuck, preen and knock run only as spine-owned posture sequences; direct hip targets only in development builds with a jumper fitted (revision A allowed raw joint targets only there: a declared loosening, CHANGES.md AF2). Link to the brain: USB serial, framed and checksummed, 20 Hz heartbeat, plus one hardware brain-alive line. The spine's limit table is checked at every connection: The spine reports a second checksum, limits_ext_crc32, in HELLO_ACK: CRC-32 (the zlib one) over the 308 bytes above followed by every figure in must_also_cover, packed as little-endian integers in the order of a new read-back message LIMITS_EXT. The spine computes it at boot from the constants it was built with, not from a stored copy. The brain computes the same value from its own limits.json The brain does not take a lease on the wheels, hips or neck: it refuses every motion tool, keeps the eyes, lights and voice, tells the owner in one sentence that the body's safety settings do not match its own, and logs both checksums and the build identity. The spine is not changed by a mismatch; it keeps enforcing its own figures. A development build may override the refusal only with the hardware jumper fitted The spine's loop runs every 5 ms. The brain-lost budget (tick_allowance) was measured in the firmware host simulation at loop periods of 5, 6 and 7 ms. The edge margins were simulated with a 60 ms edge-to-brake time, not with a loop period. With no gap above 10 ms no 10 ms cliff mark is skipped, so the second confirming reading comes at most 30 ms after the reading before the edge: edge-to-brake at most 55 ms (safety_limits.cliff.worst_case_edge_to_brake_ms; 45 ms on an even 5 ms loop), inside the 60 ms simulated, by arithmetic and not simulated. A search over tick sequences that obey this rule found 54.5 ms at worst; with the earlier 15 ms single-gap limit it found 69.5 ms (final audit F1). A mean above 7 ms, or one gap above 10 ms, and the spine stops and sits instead of running on figures that were never checked Each cliff sensor is read on a 10 ms time base (safety_limits.cliff.sensor_sample_period_ms), not on every second loop tick: a read falls on the first tick at or after its 10 ms mark, so at a 7 ms loop two readings are at most 14 ms apart and 10 ms apart on average. Today's firmware reads them every second tick (14 ms apart at a 7 ms loop): that changes. Under the loop rule (no gap above 10 ms) each read comes less than 10 ms after its mark, so no mark is skipped Three processor types: Raspberry Pi (brain), RP2350 (spine; a second one in the Wade pelvis; production eye driver), ESP32-S3 on the two prototype eye boards with no radio code. Three actuator protocols: Feetech, Dynamixel, hub-motor serial. Radio: one: the computer's own Wi-Fi, used exactly as its grant describes (modular approval status from memory, unverified). No Bluetooth. The computer needs at least 4 GB of RAM for Claude Code (8 GB in the prototype); first-day checks: bundled claude binary on the default 16K-page kernel (fallback: 4K kernel); memory growth over 8 hours.

### 7.2 Block diagram

```
PAD (15 V; dead until magnet and identity check) -> belly contacts -> DOCK_IN (keel pin 5) -> CHARGER (core) <- USB-C port (stern); charger power-good line -> spine GPIO 7 (DOCK_POWER)
CHARGER <-> VBAT (keel pins 1-2) <-> L PACK 3S1P 54 Wh (Glide; 7.5 A fuse toward the core; thermistor on pin 14)
VBAT -> Pi-branch e-fuse -> 5V1_PI converter -> Raspberry Pi 5 (the e-fuse guards the Pi branch only)
VBAT -> 5V_LOGIC converter -> head hub, XVF3800 board (through the crest switch), camera (through the crest switch), amplifier, eyes, sensors, LEDs
VBAT -> 5V_SERVO converter -> spine-controlled switch, in series with the stop button -> H1, H2, H3, T1 (Dynamixel bus B)
VBAT -> spine-controlled switch, in series with the stop button -> N1, N2 (Feetech bus A)
L PACK -> undercarriage rail switch (closed only while MOTOR_ENABLE is high) -> hip servos HL, HR (bus A through keel pin 6)
L PACK -> same rail switch -> 18 V boost -> hub motors DL, DR (serial through keel pins 7-8)
Raspberry Pi 5 --USB--> spine (RP2350), plus one hardware brain-alive line
Raspberry Pi 5 --USB through the neck trunk--> head hub -> XVF3800 board, camera, left eye, right eye
spine --I2C--> inertial sensor, depth sensor, battery monitor, touch controller; --keel I2C--> identity memory, cliff sensors (multiplexer), GPIO expander (bumpers, hatch; bit 3 reserved)
spine --MOTOR_ENABLE, in series with the stop button--> undercarriage rail switch
stop button second pole (normally closed) --sense--> spine GPIO (pull-up; high = pressed or broken wire)
XVF3800 output -> amplifier -> speaker; left eye controller -> filtered PWM chimes -> amplifier
```

### 7.3 Buses

| Bus | Type | Rate | Devices |
|---|---|---|---|
| Brain to spine | USB serial, framed and checksummed, plus a brain-alive line | 20 Hz heartbeat, 100 Hz state | Pi, RP2350 |
| Servo bus A | Feetech serial, half duplex, pack voltage | 1 Mbps, 100 Hz, return delay set to zero | N1, N2 in the core; HL, HR through the keel |
| Servo bus B | Dynamixel protocol 2.0, 5 V | 1 Mbps, 100 Hz, return delay set to zero | H1, H2, H3, T1 |
| Undercarriage serial | UART through keel pins 7 and 8 | 115,200 baud (unverified for the hub motor) | Glide: both hub motors. Wade: the gait controller |
| Spine I2C | I2C, 400 kHz | 100 Hz polling | Inertial sensor, depth sensor, battery monitor, touch controller |
| Keel I2C | I2C, 400 kHz, through keel pins 10 and 11 | 100 Hz polling | Identity memory, six cliff sensors behind a multiplexer, GPIO expander |
| Head USB | USB 2.0 through the neck trunk to a 4-port hub | High speed | XVF3800 board, camera, left eye, right eye |

### 7.4 Connectors and the neck trunk

| Connector | Type | Where |
|---|---|---|
| Keel | 14-way Micro-Fit 3.0 class, two rows of seven | Keel plane, x = 0, y = +26 |
| Neck trunk | 8-way locking wire-to-board at the torso and at the head hub | Through the collar, both clutches and the hollow H1 horn, with a service loop at each joint |
| Battery cartridge | XT30-class power pair plus a 3-way signal (thermistor, pack-type resistor) | Inner end of the battery tunnel |
| USB-C | USB-C receptacle, power delivery sink only: charge only, the USB data lines are not connected | Stern, under the tail |
| Belly contacts | Two sprung leaf contacts, 32 mm apart | Belly at (-4, 0) and (-36, 0) |
| Servo leads | Feetech 3-pin and Dynamixel JST 3-pin, daisy-chained | Each joint |

**Service access.** None. The stern USB-C charges only; servicing is done over the network through the paired local page and, when the owner turns it on, key-only SSH (brain.local_page). Factory and repair only, with the shell opened: the compute module's USB boot pads and the spine's BOOTSEL button and SWD pads, none reachable from outside. A failed update falls back to the other system partition (updated); a robot that will not start is re-imaged in service, not by the owner over USB.

Neck trunk: 8 conductors (5V_LOGIC, 5V_SERVO, GND, GND, DXL_DATA, USB_D+, USB_D-, SHIELD), about 400 mm, through +/-150 degrees of head yaw. 22 AWG silicone for power, shielded twisted pair for USB. About 0.13 V drop at 2 A (estimate). The privacy switches act on rails inside the head, so no privacy wire runs through the neck.

### 7.5 Audio

- Microphones: four MEMS microphones on the crown, XMOS XVF3800 (reSpeaker Flex Circular-4, about USD 52, unverified)
- Speaker: 36 mm, 4 ohm, 3 to 5 W full-range, 15 mm deep or less driver in a 60 cc sealed chamber (61.4 cc net in the revision B CAD) in the rear 40 mm of the head, outside the reach of the neck and the head-pitch servo, firing rearward through a 30 mm perforated patch at the nape at (-35, 0, 242). The lower half of a head that pitches 45 degrees about its centre is swept by the neck, so the chamber cannot sit there; the head is 130 mm long (revision B) to give it a rear compartment the full width of the head. How a rear-firing voice sounds from the front is measured in the week-4 speaker sweep. Amplifier: analog-input class-D, about 3 W at 5 V (product: smart amplifier with limiter and speaker protection)
- Microphones and speaker are in one rigid part (the head). All normal playback goes through the XVF3800 so its echo reference is sample-aligned
- Bill: fixed. Nothing in the head moves in time with speech; speech is shown by the speech-glow light and small nods
- Prototype: the left eye controller plays stored chimes (timer, alarm, low battery) through a filtered PWM output summed into the amplifier input, so they still sound when the crest is flat and the microphone board is unpowered. Product: the head board cuts only the microphone supply, so full speech still works when muted
- Hips and hub motors are unpowered when seated
- N1, N2 and T1 freeze and head speed is capped at 20% while a person is speaking
- Fan off while listening whenever the processor is under 65 C
- While Risha speaks, interruption is by wake word or crown touch until echo-cancelled barge-in passes its week-4 test
- Targets (estimates, measured in week 4): voice band 250 Hz to 12 kHz, up to 80 dBA at 0.5 m, fan at most 30 dBA at 0.5 m, gliding at most 35 dBA at 1 m
- Wake word: own model trained with openWakeWord's Apache-2.0 code on synthetic speech plus recordings of this robot's own servos; pretrained models are not used
- Fallback: if the week-3 head-balance gate or the week-4 barge-in test fails, the speaker and the microphone board move together to the chest as one rigid part (Linear-4 array across the chest, the 36 mm driver (revision C) in 70 cc)
- Whether the Flex board has its own speaker output is unverified and is checked in week 1

### 7.6 Battery, power tree and charging

- Pack (L pack): 3S1P, lithium-ion, 21700 cells (prototype: Samsung 50S), 10.8 V nominal (9.0 to 12.6 V), 5.0 Ah, **54.0 Wh**, 245 g, under the 100 Wh shipping threshold. Glide undercarriage, slides out of the left flank after a coin turn; a hatch switch makes the robot sit first
- Production pack: same cartridge built by a pack maker with UN 38.3 and IEC 62133-2 already done; a catalogue certified 3S smart pack is the alternative (open decision). The hand-built prototype pack is never shipped or left charging unattended, and nothing is soldered or welded to a cell (cell holders or factory-tabbed cells; a ready-made protected 3S pack is the alternative)
- Charging: USB-C power-delivery charge module set for 3S (IP2368 class), fed from the pad contacts or the USB-C port; product: BQ25798-class charger with two inputs and power path. 2.0 A, about 3.1 h for a full charge (2.5 h at constant current plus the taper; estimate), only between 0 and 45 C. A docked robot runs from the wall
- Hold-up: 0.33 F at 16 V (three 1 F 5.5 V supercapacitors in series, low-resistance type, under 0.5 ohm in total: coin-type parts cannot supply servo current) in the Glide board, about 10 J, enough for one sit if the pack is lost while standing
- No coin cell anywhere; the clock comes from the network

| Rail | Volts | Amps | Feeds |
|---|---|---|---|
| VBAT | 9.0-12.6 | - | N1, N2, hip servos (through the undercarriage rail switch), converters |
| 5V1_PI | 5.1 | 5 | Raspberry Pi |
| 5V_SERVO | 5 | 3 | H1, H2, H3, T1 through a spine-controlled switch |
| 5V_LOGIC | 5 | 3 | Audio, eyes, hub, sensors, LEDs |
| 18V_DRIVE | 18 | 2.5 | Hub motors; boost stage in the Glide undercarriage, enabled only by MOTOR_ENABLE |

### 7.7 Power budget and runtime

Watts. Estimate. Computer figures follow the project lead's 4 to 5 W listening budget; actuator rows are estimates to be measured in weeks 4 and 8. Idle means sitting, awake, listening for the wake word; conversing means sitting, talking; moving means standing and gliding continuously.

| Load | Idle | Conversing | Moving |
|---|---|---|---|
| Raspberry Pi 5 (wake word, detector, Wi-Fi, agent process) | 4.5 | 5.5 | 6.5 |
| Microphone array and DSP | 0.5 | 0.5 | 0.5 |
| Camera | 0.3 | 1 | 1 |
| Eyes (two AMOLED boards) | 0.6 | 0.8 | 0.8 |
| Spine controller and USB hub | 0.3 | 0.35 | 0.5 |
| Depth, cliff and inertial sensors | 0.1 | 0.35 | 0.65 |
| Amplifier and speaker | 0.05 | 0.8 | 0.3 |
| LEDs | 0.1 | 0.3 | 0.3 |
| Fan | 0 | 0.2 | 0.4 |
| Head and tail servos (four XL330) | 0.4 | 1.2 | 0.8 |
| Converter loss, 10% of the rows above | 0.69 | 1.1 | 1.18 |
| Neck servos N1 and N2 (direct from the pack) | 0.3 | 1 | 1.2 |
| Hip servos (rail off when seated) | 0 | 0 | 1.6 |
| Hub motors and 18 V boost stage (rail off when seated) | 0 | 0 | 3.5 |
| **Total** | **7.8** | **13.1** | **19.2** |

| Mode | Runtime on 48.6 Wh usable (90% of 54.0 Wh); travel stops at the 15% reserve, so the last two rows use 45.9 Wh | Minutes |
|---|---|---|
| Idle, awake | 6.2 h | 372 |
| Conversing | 3.7 h | 223 |
| Gliding continuously, to the 15% reserve | 2.4 h | 143 |
| Mixed (60% idle, 30% talking, 10% moving), 10.6 W average, to the 15% reserve | **4.3 h** | 260 |

Risha lives on its pad and is sold that way: the promise is self-docking and a quick battery swap, not endurance.

## 8. Mobility plan

**Nothing walks on legs on day one. The wheeled body ships first; the legs are a designed second body on their own gates.**

### 8.1 How Glide moves

- **Sit to stand:** the two hip arms swing down 23.6 degrees (at 29.5 deg/s), the wheels take the load and the chest rises while the tail wheel stays down, so the body tips 7 degrees chest-up. 0.8 s each way; reflex sits run at 45 deg/s. The neck compensates so the head stays level.
- **Glide:** differential drive on two direct-drive hub wheels. Direct drive is close to silent and lets a hand push the robot without fighting gears. 0.15 m/s by default; 0.18 m/s while the spine's own depth sensor confirms 300 mm of flat floor ahead of the wheels in its last two frames; arcs at most 30 deg/s with the outer wheel at the cap; turning on the spot at most 50 deg/s; reverse 0.05 m/s only back along the path just driven (at most 200 mm); wheels move only when standing; slope mode from 2 degrees.
- **Waddle and bank (deferred in revision B):** the hips moving differentially by +/-5 mm would roll the body about +/-4 degrees once per 90 mm travelled; the hip dynamics, brake and slope margins in revision B were not checked with it running, so it is not in the day-one scope. The tail counter-wag stays.
- **Steady gaze:** the spine uses the torso inertial sensor and the neck geometry to hold the head's orientation fixed in space at 200 Hz while the body turns, rolls, stands or is carried, over +/-20 degrees of body pitch and roll. It holds orientation, not position.
- **Dabble and knock (done sitting):** the knock pose is N2 52 and H2 28 degrees, and N1 leans forward to 11 degrees short of the pose (the bill tip 25 mm above the estimated surface on the revision C model), then descends at 10 deg/s with N1 capped at 0.4 N-m and presses at most 3 degrees past the measured contact, never past N1 73 degrees (expressive_poses_deg.knock, safety_limits.knock.approach_n1_deg). Confirmed on the week-2 neck rig.
- **Tuck:** the head yaws 150 degrees and both neck links lean back, laying bill and brow into the felt pocket between the wings. The head then rests on the body and the neck servos relax.
- **How the control is obtained:** conventional control written by hand: speed loops inside the hub motors, position servos with trajectory shaping for hips and neck, closed-form inverse kinematics for the five-joint neck, a phase generator for the tail. No learned policy and no GPU for Glide. Desk-scale navigation uses odometry, heading, cliff and depth sensors and three behaviours: come to a voice, go to the pad, go to a place marker.

### 8.2 Day one and later

| Works at the end of week 12 | Later, or never |
|---|---|
| Sit, stand, tall, tuck; sit and stand 50 times unattended | True legged walking: the Wade undercarriage, on its own milestones |
| Glide at 0.15 m/s, and 0.18 m/s where the depth sensor confirms 300 mm of floor; arcs at up to 30 deg/s with the outer wheel at the cap (about 0.11 m/s); reverse at 0.05 m/s only back along the path just driven, up to 200 mm; turn on the spot at up to 50 deg/s; on slopes of 2 degrees or more 0.12 m/s and 30 deg/s; wheels move only when standing (not in the tall pose) | Thresholds above 10 mm, deep-pile carpet (asks to be carried); stairs never |
| Desks, tables, wood, tile, laminate, low-pile rugs up to about 8 mm pile; 5 degree slopes (stops and sits above 7) | Glass and glossy black surfaces where the cliff sensors see no floor (it refuses to travel, which is the safe failure) |
| Cables up to about 6 mm, square edges up to 6 mm, rounded thresholds up to 8 mm (estimates, measured at gate G1) | Room-to-room navigation, mapping and finding the pad from another room. A costed navigation plan is a month-4 deliverable, not part of the twelve weeks |
| Edge stop on desks and at stair heads, forward, reversing and turning; bump stop; pick-up and held detection | Moving bill, a robot-triggered crest drop, waddle and bank (deferred: no message in protocol 1.0 or 2.0) |
| Come to a voice from up to 2 m; go to a place marker; return to the pad from up to 1.5 m in line of sight |  |
| Steady gaze (orientation) while driving and while carried; knock, dabble, preen, tuck to sleep |  |

Surfaces on day one: desks, tables, wood, tile, laminate, low-pile rugs up to about 8 mm pile. It refuses: glass and glossy black surfaces where the cliff sensors see no floor; deep-pile carpet; thresholds above 10 mm (asks to be carried); stairs, always. Basis: estimate from the step table and unverified motor data; measured at gate G1. Fallback drive: STS3215 in wheel mode with printed 72 mm wheels on the existing Feetech bus: about 0.17 m/s at 45 rpm (unverified), audible, no new electronics. Upkeep: tail wheel on a snap-out axle for hair removal; belly contacts wipe clean; tyres replaceable.

On a desk Risha is at eye level and within arm's reach, which is where conversation works best. On a hard floor it is at ankle height: fine for going somewhere and for its pad, weaker for talking, and the microphones' 5 m pickup (maker's claim, brief 03) has to carry it.

### 8.3 What the founder can show on video at week 12

- Shown on the real robot: a finished-looking duck that sits, stands, glides, refuses a desk edge, docks itself, holds its gaze while carried, knocks, and talks through Claude in both modes, plus the six demonstrations.
- Shown for the legs: the Wade legs walking in simulation with the real duck's weighed mass on top, and one physical leg on the test rig squatting the true one-leg load with its temperature trace. Internal only until the founder decides open decision 1 (legs are not mentioned in public until gate GL5).
- Not shown, because it will not exist yet: the physical robot walking on legs. First free steps on hardware are estimated for weeks 18 to 22, robust flat-floor walking for months 6 to 9 and living-room grade for months 12 to 18 (brief 02's estimates for an original body on the open toolchain).

## 9. The leg undercarriage: Wade

**Status.** Designed second body. Simulation and the single-leg rig run inside the first twelve weeks; hardware walking follows. Not sold and not owner-fitted until gates GL1 to GL7 are passed.

Ten-joint leg undercarriage for the same duck: five joints per leg, forward knees, 65 mm links, its own pack and gait controller in the pelvis. Same axis convention. Positions are for the ready stance (knees bent 60 degrees) with the origin on the ground under the keel plate centre; keel plane at z = 200. It bolts to the same keel, reads as body type 0x02, and the duck above it is unchanged.

### 9.1 Geometry

| Dimension | mm |
|---|---|
| Thigh / shank (pivot to pivot) | 65 / 65 |
| Hips apart | 76 |
| Hip yaw horn down to the roll and pitch axes | 31 |
| Ankle axis above the sole | 28 |
| Foot length x width | 92 x 56 |
| Ankle to toe / ankle to heel | 56 / 36 |
| Ready stance: hip axis z / knee (x, z) / ankle (x, z) | 141 / (32, 84) / (0, 28) |
| Height with the duck, crest up: ready stance / walking carriage (neck lowered) | 465 / 406 (crest flat: 446 / 392; the walking-carriage figures are unconfirmed revision A estimates: the walking neck pose is not named yet) |
| Width / depth with the duck | 150 / 262 |

Knees bend forward, which keeps the silhouette away from the backward-knee film droids. Thigh and shank are offset sideways so the knee cannot scissor, and knees and ankles wear flexible boots. Five joints per leg with no ankle roll is the layout every learned duck walk in the briefs uses; the sideways rocking it forces is the waddle.

### 9.2 Joints

| Joint | Parent > child | Axis | Origin (x, y, z) | Range (deg) | Actuator | Peak needed (N-m) | Continuous needed (N-m) | Note |
|---|---|---|---|---|---|---|---|---|
| hip_yaw_left | pelvis_frame > hip_yoke_left | (0, 0, 1) | (0, 38, 172) | -25 to 40 | Feetech STS3215 12 V | 1 | 0.2 | foot pointing forward; positive turns the toe to the robot's left (right-hand rule about +z); Peak from brief 02's proportions table (estimate) |
| hip_roll_left | hip_yoke_left > hip_cross_left | (1, 0, 0) | (0, 38, 141) | -20 to 30 | Feetech STS3250 | 2.46 | 0.74 | leg vertical in the front view; positive swings the foot to the robot's left (right-hand rule about +x) |
| hip_pitch_left | hip_cross_left > thigh_left | (0, -1, 0) | (0, 38, 141) | -45 to 95 | Feetech STS3250 | 2.83 | 0.57 | thigh vertical; positive flexes the hip (thigh swings forward, right-hand rule about the stated axis, which points to the robot's right) |
| knee_left | thigh_left > shank_left | (0, 1, 0) | (32, 38, 84) | 0 to 130 | Feetech STS3250 | 3 | 0.9 | shank in line with the thigh; positive bends the knee (foot moves back); Bends forward; 60 degrees in the ready stance |
| ankle_pitch_left | shank_left > foot_left | (0, 1, 0) | (0, 38, 28) | -50 to 55 | Feetech STS3215 12 V | 1.46 | 0.58 | foot square to the shank; positive points the toe down (right-hand rule about +y); Peak is the most the foot can ask for before the heel lifts |
| hip_yaw_right | pelvis_frame > hip_yoke_right | (0, 0, 1) | (0, -38, 172) | -40 to 25 | Feetech STS3215 12 V | 1 | 0.2 | foot pointing forward; positive turns the toe to the robot's left (right-hand rule about +z); Peak from brief 02's proportions table (estimate) |
| hip_roll_right | hip_yoke_right > hip_cross_right | (1, 0, 0) | (0, -38, 141) | -30 to 20 | Feetech STS3250 | 2.46 | 0.74 | leg vertical in the front view; positive swings the foot to the robot's left (right-hand rule about +x) |
| hip_pitch_right | hip_cross_right > thigh_right | (0, -1, 0) | (0, -38, 141) | -45 to 95 | Feetech STS3250 | 2.83 | 0.57 | thigh vertical; positive flexes the hip (thigh swings forward, right-hand rule about the stated axis, which points to the robot's right) |
| knee_right | thigh_right > shank_right | (0, 1, 0) | (32, -38, 84) | 0 to 130 | Feetech STS3250 | 3 | 0.9 | shank in line with the thigh; positive bends the knee (foot moves back); Bends forward; 60 degrees in the ready stance |
| ankle_pitch_right | shank_right > foot_right | (0, 1, 0) | (0, -38, 28) | -50 to 55 | Feetech STS3215 12 V | 1.46 | 0.58 | foot square to the shank; positive points the toe down (right-hand rule about +y); Peak is the most the foot can ask for before the heel lifts |

### 9.3 Actuators

| Model | Qty | Used at | Stall (N-m) | Rated (N-m) | Volts | Mass (g) | Unit USD | Verified | Note |
|---|---|---|---|---|---|---|---|---|---|
| Feetech STS3250 | 6 | knees, hip pitch, hip roll | 4.9 | 1.6 | 12 | 74.5 | 110 | no | Every figure is unverified in brief 02 (4.9 N-m stall, 1.6 N-m rated, about 75 rpm, 74.5 g, USD 97-125 at Western resellers). That it shares the STS3215 case is from memory. Four samples go on the bench before the legs are drawn. Brief 02 lists its supply range as 6-12 V (unverified) and a full 3S pack is 12.6 V: the bench gate runs it at 12.6 V, and if that fails the leg rail gets a 12 V regulator |
| Feetech STS3215 12 V | 4 | hip yaw, ankles | 2.94 | 1 | 12 | 55 | 22 | no | Stall torque corroborated; rated torque, speed and price unverified |

### 9.4 Parts and mass with the duck fitted

| Part | Role | Material | Box (mm) | Centre (x, y, z) | Mass (g) |
|---|---|---|---|---|---|
| pelvis_frame | Pelvis: hip yaw mounts, battery bay, keel mate, rump rest mount | PETG print | 150 x 110 x 50 | (-9, 0, 175) | 80 |
| keel_plate_wade | Undercarriage half of the keel interface with connector | 6061 aluminium, 3 mm | 96 x 64 x 3 | (0, 0, 198.5) | 34 |
| servo_hip_yaw_left | Hip yaw actuator lying in the pelvis, shaft pointing down at the hip | Feetech STS3215 12 V | 45 x 25 x 35 | (12.5, 38, 182.5) | 55 |
| hip_yoke_left | Yoke from the yaw horn down to the roll and pitch axes (31 mm) | PETG print | 40 x 40 x 36 | (0, 38, 154) | 14 |
| servo_hip_roll_left | Hip roll actuator behind the hip, shaft along x, body outboard and below the battery | Feetech STS3250 (all figures unverified) | 35 x 45 x 25 | (-30, 52, 141) | 74.5 |
| hip_cross_left | Cross bracket where the roll and pitch axes intersect | PETG print | 40 x 30 x 30 | (0, 38, 141) | 12 |
| servo_hip_pitch_left | Hip pitch actuator | Feetech STS3250 (all figures unverified) | 45 x 35 x 25 | (6, 38, 141) | 74.5 |
| thigh_left | Thigh link, 65 mm, offset sideways from the shank so the knee cannot scissor | PETG print | 26 x 20 x 80 | (16, 38, 112) | 22 |
| servo_knee_left | Knee actuator at the lower end of the thigh | Feetech STS3250 (all figures unverified) | 45 x 35 x 25 | (30, 38, 88) | 74.5 |
| shank_left | Shank link, 65 mm | PETG print | 26 x 20 x 80 | (16, 38, 56) | 22 |
| servo_ankle_left | Ankle pitch actuator at the lower end of the shank | Feetech STS3215 12 V | 45 x 35 x 25 | (2, 38, 30) | 55 |
| foot_left | Foot plate with soft sole, heel and toe contact switches, toe cliff sensor | PETG plate, TPU sole | 92 x 56 x 14 | (10, 38, 7) | 34 |
| servo_hip_yaw_right | Hip yaw actuator lying in the pelvis, shaft pointing down at the hip | Feetech STS3215 12 V | 45 x 25 x 35 | (12.5, -38, 182.5) | 55 |
| hip_yoke_right | Yoke from the yaw horn down to the roll and pitch axes (31 mm) | PETG print | 40 x 40 x 36 | (0, -38, 154) | 14 |
| servo_hip_roll_right | Hip roll actuator behind the hip, shaft along x, body outboard and below the battery | Feetech STS3250 (all figures unverified) | 35 x 45 x 25 | (-30, -52, 141) | 74.5 |
| hip_cross_right | Cross bracket where the roll and pitch axes intersect | PETG print | 40 x 30 x 30 | (0, -38, 141) | 12 |
| servo_hip_pitch_right | Hip pitch actuator | Feetech STS3250 (all figures unverified) | 45 x 35 x 25 | (6, -38, 141) | 74.5 |
| thigh_right | Thigh link, 65 mm, offset sideways from the shank so the knee cannot scissor | PETG print | 26 x 20 x 80 | (16, -38, 112) | 22 |
| servo_knee_right | Knee actuator at the lower end of the thigh | Feetech STS3250 (all figures unverified) | 45 x 35 x 25 | (30, -38, 88) | 74.5 |
| shank_right | Shank link, 65 mm | PETG print | 26 x 20 x 80 | (16, -38, 56) | 22 |
| servo_ankle_right | Ankle pitch actuator at the lower end of the shank | Feetech STS3215 12 V | 45 x 35 x 25 | (2, -38, 30) | 55 |
| foot_right | Foot plate with soft sole, heel and toe contact switches, toe cliff sensor | PETG plate, TPU sole | 92 x 56 x 14 | (10, -38, 7) | 34 |
| battery_S | 3S1P 18650 cartridge, 32.4 Wh, same shell and connector as the L pack; behind the hip yaw servos, which leave only 51 mm between them | Li-ion cells, protection board | 72 x 78 x 25 | (-46, 0, 172) | 171 |
| battery_bay_wade | Battery bay liner and latch | Flame-rated liner | 76 x 82 x 28 | (-46, 0, 172) | 12 |
| gait_controller | RP2350 gait controller with its own IMU, per-leg fused rail switches gated by MOTOR_ENABLE, bulk capacitors | Protoboard (product: pelvis board) | 60 x 40 x 14 | (24, 0, 182) | 30 |
| leg_harness | Two leg harnesses and the pelvis trunk | Silicone wire | 100 x 100 x 150 | (0, 0, 110) | 55 |
| wade_fasteners | Heat-set inserts, screws, idler bearings | Brass, steel | 100 x 100 x 150 | (0, 0, 120) | 35 |
| joint_boots_x4 | Flexible bellows boots over both knees and both ankles | TPU 85A print | 30 x 30 x 30 | (16, 0, 56) | 24 |
| rump_rest_with_contacts | Rigid rest the robot sits back on; carries the two charging contacts at the pad pitch | PETG print, phosphor bronze | 40 x 30 x 40 | (-76, 0, 138) | 16 |
| pelvis_shroud | Rigid vented shroud that hides the hip servos and does not touch the legs | PETG print 1.2 mm | 158 x 120 x 60 | (-9, 0, 165) | 40 |

| Line | g |
|---|---|
| Wade kit (with S pack) | 1372 |
| Duck core | 1072 |
| **Roll-up with the duck** | **2444** |
| Contingency 8% | 196 |
| **Design mass with the duck** | **2640** |
| Hard cap | 2800 |

Above brief 02's 2.5 kg prototype guidance and above the 2.1 kg at which hobby-servo walking is demonstrated; this is why six joints use the stronger servo. The head is 10% and head plus neck 17.2% of design mass (brief 02 asks for a head of no more than about 20%). Named savings if the weigh-in is over: Compute Module in place of the Pi 5 (estimate) 25 g; drop the pelvis shroud 40 g; nylon leg frames from a bureau (estimate) 30 g. Centre of mass about 201 mm above the floor and 2 mm ahead of the ankles (estimate); standing on both feet it tips at 10.7 degrees backward, 15 degrees forward and 18 degrees sideways; falling over from standing releases 5.3 J.

### 9.5 Torque checks with honest margins

Brief 02: knee torque = m x g x l x sin(flexion / 2) with the whole robot on one leg. Servo torque assumed proportional to supply voltage. Margins are after the 80% firmware cap.

- m x g x l = 2.66 x 9.81 x 0.065 = 1.696 N-m (revision A's 2.66 kg is kept here; revision B's 2.64 kg makes every figure below about 1% more favourable)
- **Knee**, deep crouch at 90 degrees (the working worst case): 1.696 x sin 45 = **1.199 N-m**. Ready stance at 60 degrees: 0.848 N-m
- STS3250 (unverified) with the 80% cap: 3.92 N-m at 12 V, 3.53 at 10.8 V, 3.33 at 10.2 V. Usable margin **3.27 times at 12 V, 2.94 at 10.8 V, 2.78 at 10.2 V** (the uncapped figure, 4.09 times, is not the one to quote). The robot sits at 10.2 V under load, so it never walks below that
- At the 2.8 kg hard cap: 1.262 N-m static; 3.11 / 2.8 / 2.64 times
- The cap was 70% in the first issue. That gave 2.86 / 2.57 / 2.43 times at design mass and 2.31 at the hard cap and the sit voltage: under brief 02's 2.5 times rule exactly where the robot is heaviest and the pack lowest. At 80% the rule holds over the whole walking window. The price is contact force: 4.1 N-m at a full pack is about 63 N at the end of a 65 mm link (it was 55 N), which is why gate GL6 rests on stall detection and the booted, non-scissoring knee and not on the cap alone
- If the knee used the STS3215 instead: 1.96 / 1.77 / 1.67 times, which is why it does not
- Continuous while walking (75% of static, brief 02): 0.9 N-m, 56% of the unverified 1.6 N-m rating. Heat is settled on the rig, not on paper
- **Hip roll**, one leg carrying 2.329 kg with its centre of mass 43 mm inboard of the roll axis (from the parts table): 0.984 N-m; 3.98 / 3.59 / 3.39 times
- **Hip pitch**, 2.185 kg above the hips at a 52.8 mm lever (25 degree bow plus 15 mm centre-of-mass tolerance; the centre of the mass above the hips is 89.5 mm above the hip axis in the parts table, where the first issue assumed 110 mm): 1.132 N-m if one hip carried it all; 3.46 / 3.12 / 2.94 times
- **Ankle** (STS3215): 1.461 N-m at most; 1.61 / 1.45 / 1.37 times. Demand is capped by the foot: beyond it the heel lifts. The ankle uses the same 80% cap as the other leg joints
- **Speed:** A 70 mm step at two steps a second is 0.14 m/s and needs about 27 rpm peak at the hip (estimate) against 45 rpm no-load for the STS3215 (unverified)
- Read plainly: with the 80% cap, brief 02's 2.5 times rule is met at the knee, hip roll and hip pitch from full charge down to the sit threshold, at design mass and at the 2.8 kg hard cap (2.64 at worst). The ankle keeps 1.37 times its foot-limited demand at worst. All of it rests on unverified STS3250 figures until the rig has run, including whether that servo accepts a full 12.6 V pack (brief 02 lists 6-12 V, unverified)

### 9.6 Power, thermal limits and safety limits

- S pack: 3S1P 18650 (Molicel P30B class, 3.0 Ah, 30 A), 10.8 V, 32.4 Wh, 171 g. Walking draws about 28 W (estimate), peaks about 72 W, so the battery alone allows about 59 minutes to the 15% reserve. Heat, not the battery, limits walking; plan bouts of about 3 minutes until measured. The L pack fits the same bay at 74 g more
- Thermal ladder in the gait controller: slow at 55 C, finish the step and sit at 62 C, cut that servo once seated at 68 C (the servo's own cut-out tripped at 70 C in a user test, brief 02)
- Speed limits: 0.14 m/s forward, 0.08 back, 0.08 sideways, 0.8 rad/s turning. Leg torque capped at 80% of stall on every leg joint
- Commands expire after 250 ms. Brain lost: 100 ms: stop stepping; 1 s: sit; seated: leg rail off. Fall: when a fall is inevitable within 150 ms, go to a low-gain damped state and crumple
- Hard flat floors only at first; walking on raised surfaces is disabled. Raw joint targets: development builds with a jumper only
- The duck's spine stays the safety master: it holds MOTOR_ENABLE, the stop button and the body-identity check, and relays intent with expiry to the gait controller

### 9.7 The single-leg test rig

One complete leg under a ballasted carriage on a vertical linear rail, loaded to 2.33 kg, which is the design mass less the stance leg below the hip roll axis. Tests: 30 minutes of squats at 0.5 Hz between 30 and 90 degrees of knee flexion; 5-minute hold at 90 degrees; peak torque with the 80% cap at 10.8 V; BAM pendulum fit of both servo types. Pass: knee case under 60 C; capped peak at least 2.5 times the static load; no gear damage on teardown.

### 9.8 How the walking policy is trained and deployed

- Simulator: mjlab 1.6.1 (MuJoCo Warp), version pinned. PPO, small MLP, 4,096 parallel robots, 50 Hz policy
- Actuator models: BAM pendulum fits of the STS3215 12 V and the STS3250 on our own bench; backlash as a passive hinge of 0.5 to 1 degree on every joint
- Observations: gyro, projected gravity, velocity command, 10 leg joint positions and speeds, last action, gait phase, foot contacts, neck pose (N1, N2, H1)
- Actions: 10 leg joint targets = default pose + 0.25 x action
- Reward: command tracking, imitation of a reference gait from our own parametric walk generator, small torque and action-rate penalties
- Randomisation: floor friction 0.5-1.0, link masses +/-10%, torso mass +/-0.15 kg, centre of mass +/-5 cm, servo gain +/-10%, delays 0-40 ms, pushes every 5-10 s, pack voltage 9.6-12.6 V, neck pose over its whole workspace, sensor noise
- Deployment: ONNX with the observation normaliser baked in. During development it runs on the Pi on an isolated core through the jumper-enabled pass-through. The frozen policy is then compiled into the gait controller as C, so a Linux crash gives a controlled sit
- Training cost: A usable gait in 1-2 hours on one GPU (brief 02, from Microduck's README; GPU model not stated). One desktop card or about USD 150 of rented time (estimate)
- Open training code only (Apache-2.0 and MIT). No shapes, meshes or hardware files from any other robot
- Recorded failure modes from brief 02 are on the checklist: exported network without its normaliser, hand-typed standing height, wrong-sign penalties, inertial-sensor mounting bias (calibrate per unit), servo return delay left at the factory default

### 9.9 Gates before an owner fits it

| Gate | Name | Pass |
|---|---|---|
| GL1 | Single-leg rig | Knee case under 60 C; capped peak at least 2.5 times the static load; no gear damage on teardown |
| GL2 | Weigh-in | Duck plus kit at or under 2800 g |
| GL3 | Simulation | Policy tracks 0.10 m/s with full randomisation; the robot software stack runs against the simulated body |
| GL4 | First steps | Ten consecutive untethered steps on a hard floor carrying the real duck |
| GL5 | Robust flat floor | 100 m without a fall; ten shoves survived; soft fall; get-up; a 3-minute bout at 25 C without reaching the sit step of the thermal ladder |
| GL6 | Safety week for legs | Every Wade limit demonstrated by fault injection; pinch force at the booted knee under 50 N, achieved by stall detection within 100 ms and the non-scissoring knee (the torque cap alone allows about 63 N at the end of a link) |
| GL7 | Field and conformity | 500 hours across 10 homes; conformity review of the legged configuration; owner-run calibration of joint zeros and inertial sensor with the jig in the kit |

Cost: prototype kit parts about USD 1,340 with spares and the rig (STS3250 price unverified). At reseller list prices the six STS3250 alone are USD 582-750 (unverified), which would put kit materials near USD 850-1,000 and retail above USD 2,000 by the 2.5 times rule. The kit only makes sense at factory-direct servo pricing, which brief 02 says is far lower but did not check: at an assumed USD 45 a servo (assumption), materials are about USD 500 and retail about USD 1,250. The kit is never pre-sold and legs are not mentioned in public until gate GL5 is passed. This rule takes precedence over the week-12 film: the leg segment stays internal unless the founder decides otherwise (open decision 1).

| Wade prototype kit item | Qty | Unit USD | Line USD | Basis |
|---|---|---|---|---|
| Feetech STS3250 (six plus two spare) | 8 | 110 | 880 | Brief 02: 97-125 at Western resellers, out of stock (unverified) |
| Feetech STS3215, 12 V version (four plus two spare) | 6 | 22 | 132 | Brief 02: 19.90-22 (unverified) |
| Molicel P30B 18650 cells (two S packs) | 6 | 6.99 | 41.94 | Brief 03: 5.99-8.99 |
| 3S protection boards and cartridge hardware | 2 | 14 | 28 | Estimate |
| Raspberry Pi Pico 2 gait controller, carrier, inertial sensor, rail switches, capacitors | 1 | 38 | 38 | Estimate |
| Foot switches (4) and toe time-of-flight sensors (2) | 1 | 20 | 20 | Brief 02 parts list; estimate |
| Aluminium keel plate, filament, TPU for soles and boots | 1 | 42 | 42 | Estimate |
| Bearings, inserts, screws, horns | 1 | 40 | 40 | Estimate |
| Wire, connectors, sleeving | 1 | 25 | 25 | Estimate |
| Single-leg test rig: linear rail, carriage, ballast, thermocouples | 1 | 90 | 90 | Walker concept estimate |
| **Total** |  |  | **1,336.94** | All prices unverified |

## 10. The Claude brain

### 10.1 Processes on the robot

| Process | Runs on | Linux user | Job | Needs the internet |
|---|---|---|---|---|
| spine firmware | RP2350 | n/a | Realtime motion, limits, reflexes, watchdog, body-identity check. Final say on motion | No |
| eyes firmware | Two eye boards | n/a | Eye rendering, crown touch, crest report, stored chimes | No |
| bodyd | Pi | body | The only program with the spine's serial port. Gesture engine, neck solver, steady gaze, kinematic dry run, navigation behaviours, motion leases, driver arbitration. Serves the body tools as a local MCP server | No |
| voiced | Pi | risha | Wake word, voice activity, end of turn, speech to text, text to speech, interruption, offline intents | Only for cloud speech |
| visiond | Pi | risha | Camera frames, person presence (a box, no identity), pad and place markers, snapshots for see | No |
| mindd | Pi | risha | Product mode: reflex voice path and the long-lived Claude Agent SDK session, hooks, permissions, memory, spend caps. API key only | Yes |
| claude | Pi | owner | Owner mode: the unmodified Claude Code binary from Anthropic's signed repository, version-pinned, started and signed in by the owner; optional claude remote-control service | Yes |
| setupd | Pi | risha | Local page at risha.local, reachable only from a paired phone (brain.local_page): Wi-Fi set-up by temporary access point, API key entry, MCP servers, memory book, skills, owner unlock, mode switch. No web terminal until Anthropic confirms one in writing | No |
| updated | Pi | root | Signed updates on two system partitions with rollback (production) | For downloads |
| gait controller firmware | RP2350 in the Wade pelvis | n/a | Wade only: frozen walking policy at 50 Hz, leg servo buses, leg limits | No |

Four Linux users. `body` owns the spine's serial port and nothing else can open it. `risha` runs our services (voiced, visiond, mindd). `setup` runs setupd and alone may write the owner's policy files (connector table, approved skills, house classes) and the key file, which risha may read; owner-added local MCP servers run as `mcp` without access to either. `owner` runs the owner's Claude Code; its credential file (~/.claude/.credentials.json, mode 0600) is never read, copied or sent anywhere by anything we wrote (our services run as other users without access to it, and the root-owned updater does not open that home directory), and it reaches the body only through bodyd's socket. setupd as `setup` gets, through polkit rules and nothing more, control of the Wi-Fi connection and the set-up access point (NetworkManager) and start and stop of the product-mode and owner-mode units; docs/RUN_ON_ROBOT names the rules and directory owners (not yet written).

Who drives the body, in order: spine reflexes; then the owner's hand (stop button, back touch, grips, pick-up); then an active owner-mode session; then the product agent; then idle life.

### 10.2 The body tool interface

One MCP server, `body`. In product mode it is loaded in process and marked always-loaded so Claude does not spend a round trip finding it (if the Python helper cannot do that, which is unverified, it is registered as a local stdio server with the documented server-level setting). In owner mode the same server is listed in the owner's `.mcp.json`. No tool exposes joint angles, torques, limits, firmware or raw motor commands: Claude asks for intent and cannot ask for physics.

| Tool | What it does | Arguments | Limits |
|---|---|---|---|
| `look` | Point the gaze | target: person / sound / place:NAME / angles; yaw_deg: -148..148; pitch_deg: -28..29 | Head joints only. Head speed at most the joint caps (H1 300, H2 and H3 240 deg/s); while a person is speaking each head joint at most 20% of its cap (H1 60, H2 and H3 48 deg/s). The tool clamps every target into the neck and head envelope read from limits.json (safety_limits.neck_head_keepout: yaw -148..148, roll -18..18, pitch from -28 up to 29 - 0.175 /yaw/ - /roll//2; joints it does not name stay where they are) before sending it, and reports the joints it clamped to the model; the spine refuses anything outside |
| `express` | Play one of the built-in expression states | name: attention / listening / thinking / working / joy / doubt / ask / refuse / sleepy / proud / sorry / yes / no; intensity: 0..1 | At most 6 s. Large joints stay frozen while a person is speaking |
| `posture` | Change the whole-body posture | pose: sit / stand / tall / tuck | Stand and tall are refused when held, when the stop is latched, below 15% battery, or on the pad unless the owner asked. Sits by itself after 20 s without motion |
| `go` | Relative move | distance_cm: -20..100; turn_deg: -180..180; pace: slow / normal (slow = half the level forward cap, 0.075 m/s, fixed for the whole move and never raised by floor confirmation; 0.025 m/s back along the path; half the turn rates, 25 deg/s on the spot and 15 deg/s in an arc; normal = the cap in force, which the spine lowers by itself during the move) | 0.15 m/s (0.18 m/s only while the depth sensor confirms 300 mm of floor ahead, safety_limits.wheels.floor_confirmation); turning while moving at most 30 deg/s with the outer wheel at the cap (safety_limits.wheels.arc_rule); turn on the spot at most 50 deg/s; slope mode from 2 deg (0.12 m/s, 30 deg/s); a negative distance_cm only backs along the straight path just driven (safety_limits.wheels.reverse_rule), at 0.05 m/s (REVERSE_NOT_RETRACE otherwise); 1.0 m per call; runs under a 2 s lease that only bodyd can renew; returns the distance covered and why it stopped; refused while seated or tall ('posture stand first') |
| `go_to` | Go to the pad, a named place marker, or the last voice | target: pad / place:NAME / voice | Line of sight only; pad from up to 1.5 m, voice from up to 2 m, stops 35 cm from a person; at most 3 m of path; stops and asks if stuck for 3 s; stands up by itself first |
| `knock` | Tap the surface with the soft bill tip | taps: 1..5 | Only when sitting; held tip force at most 8 N and impact at most 12 N (final 25 mm at 10 deg/s on N1 capped at 0.4 N-m, silicone-capped tip); refused unless the depth sensor confirms a surface 150 mm ahead; at most 5 taps |
| `play` | Play a motion clip that an installed skill carries | clip: path inside a skill folder: <skill>/moves/<name>.json, {version 1, frames [{t_ms, joints}]}; joint units normalised, -1 = soft minimum, +1 = soft maximum | Schema check, kinematic dry run in bodyd, then validated again against the spine's limit table; at most 20 s; clips cannot command the wheels |
| `stop` | Stop everything and sit | none | Always allowed |
| `see` | Take a photo and return it to Claude | mode: glance (640x480) / detail (1024x768) | Returns 'shutter closed' unless the crest is up. In a remote session, and every owner-mode session is one, the camera stays off until a person at the robot holds the crown after the announcement; that allows the camera for that session only, and each photo is marked by a shutter chime and a white flash of both eyes. In product mode frames are dropped from the session history after the turn; in owner mode they stay in the owner's Claude Code history |
| `hear_direction` | Bearing of the last voice | none | Returns 'microphones off' when the crest is flat |
| `say` | Speak text through the robot | text: up to 600 characters; style: plain / soft / bright | For typed, remote and owner-mode sessions. Volume cap and quiet hours apply |
| `light` | Show a pattern on the speculum strips | pattern: solid / level_bar / travel / fill / ripple / flicker / blink / pulse / rear_bar / slow_pulse (or off); colour: teal / white / amber | Cannot touch the hard-wired privacy LEDs. Violet is reserved for remote sessions |
| `show` | Show something in one eye | kind: timer / code / qr / icon / progress; payload: up to 120 characters | One eye only, at most 10 minutes |
| `task` | Report a background task so the tail can tick while it runs | state: start / progress / done / failed; label: up to 40 characters; progress: 0..1 | Tail ticks at 0.5 Hz while a task is open and pauses while a person speaks; expires after 30 minutes without an update |
| `status` | Read the robot's state | none | Read-only: battery, posture, on pad, crest position, body identity, temperatures, last fault, mode, unlock state |
| `places` | Manage named place markers | op: list / name_here / forget; name: text | At most 8 places |

### 10.3 The safety layer

Three layers sit between Claude and a motor. Only the third is the safety system.

1. Policy gate in mindd: a PreToolUse hook on every mcp__body__* call with on_failure="block" and a 2 s timeout (hooks otherwise fail open, brief 04). It applies house rules such as quiet hours. Manners, not safety. Until the agent SDK offers the block-on-failure option (brief 04: version 0.2.177 or later), the policy hook and can_use_tool deny on any error themselves (fail closed).
2. bodyd: validates arguments again, runs the kinematic dry run, refuses motion when held, when the stop is latched or on live charging contacts unless asked. It grants motion in 2 s leases that only its own local behaviours can renew; Claude cannot renew or hold one.
3. The spine: independent of the model, of Linux and of the network. It accepts only intent frames with an expiry of at most 250 ms and enforces the limit table for the body it has identified. This is the safety system.

Spine firmware on the RP2350. Linux, the network and Claude are not in this loop. Limits are compiled per body identity and no tool can change them.

| Limit | Value | Action |
|---|---|---|
| Joint range | Joint table less 2 degrees | Clamp |
| Joint speed (deg/s) | N1 150, N2 150, H1 300, H2 240, H3 240, T1 400, hips 60; commanded sit, stand and tall move the hips at 29.5 deg/s, reflex sits at 45 deg/s. A sit (reflex or commanded) counts as done only when both hips are measured within 3 deg of the sit angle; motor enable goes low 200 ms after that. If a hip is not there sit_arrive_margin_ms (300 ms) after the planned arrival, the spine raises SERVO_STALL for that hip and keeps driving the hips while they still move. Motor enable goes low at the latest, and never before the planned arrival plus sit_arrive_margin_ms, when a hip has moved less than 1 deg in sit_no_progress_ms (500 ms), when the stall rule makes a hip limp (torque.stall_ms_to_limp), or sit_give_up_ms (10000 ms) after the planned arrival, whichever comes first; the robot then rests unpowered where the hips stopped. A jammed hip so keeps the motors on at most about 0.8 s past the planned arrival, a slow hip at most 10 s. What the body does when the hips lose power part-way down is not simulated: bench check A posture change that finds the wheels moving brakes them (planned stop) and starts the hips only when both wheels are at rest; the reflex sit does the same with an emergency stop; during the hip move the wheels are then held in place (posture.wheel_hold) | Clamp |
| Torque | Neck STS3215 at 50% of stall; hips 60% standing and 25% retracting; XL330 at 0.6 A | Clamp; stall for 100 ms means limp |
| Servo temperature | 55 C / 62 C / 68 C (3 C hysteresis); hub motors: Read the hub motors' temperature and fault flags if their bus reports them (unverified); thresholds set at gate G0 from the bench run. Until then the 1.0 m travel cap and the 20 s idle rule bound wheel duty | Slow (speed caps x 0.5) / sit and say so / cut that servo |
| Wheel speed, acceleration, yaw | 0.15 m/s (0.18 m/s with 300 mm of floor confirmed by the depth sensor, see below); reverse 0.05 m/s; 0.6 m/s2; 50 deg/s | Clamp |
| Arcs | While the robot moves forward and turns at once (an arc), the yaw rate is capped at 30 deg/s and the faster drive wheel at the forward cap, so the body speed is at most 0.112 m/s on the level (0.082 in slope mode). Turning on the spot (no forward speed) has its own cap (yaw_rate_deg_s, 50 deg/s; 30 in slope mode). Reversing arcs are refused (reverse_rule) | Clamp |
| Reverse | The wheels reverse only back along the straight path the robot has just driven forward, by at most the distance it drove (wheel odometry) and at most allowance_max_mm, at the reverse cap, heading held on the IMU yaw recorded on the way forward (within heading_tolerance_deg), no yaw command (no reversing arcs). Any other reverse command is refused (reason REVERSE_NOT_RETRACE) | Refuse (REVERSE_NOT_RETRACE) |
| Travel poses | Wheels (straight, arcs, turning on the spot, the reflex back-off) move only in the standing pose. In TALL the spine refuses WHEEL_MOVE and WHEEL_VELOCITY (ERR_POSTURE); the brain lowers to stand first (19.5 deg of hip travel, 0.66 s at the 29.5 deg/s posture rate) | Refuse (ERR_POSTURE) |
| Slope mode | From the first reading of 2 deg or more (entry_rule), the forward cap is 0.12 m/s, turning on the spot is capped at 30 deg/s, the floor-confirmed boost is off and every brake (planned and emergency) is capped at 1.8 m/s2; below 1.5 deg for 500 ms the level caps return. The stop-and-sit rule (slope.stop_and_sit_deg) is unchanged. While slope mode is on the robot holds only SIT or STAND (poses_allowed): the spine refuses TALL (ERR_POSTURE) and, if the robot is in TALL when slope mode starts, lowers it to STAND (19.5 deg of hip travel, 0.66 s at the 29.5 deg/s posture rate), because tall slides first on a held side slope (sim/results/lowmu_tilt.json); it may rise to TALL again once slope mode has cleared Slope mode starts on the first R24 reading of 2 deg or more (no persistence to enter). A robot faster than the slope-mode cap when it starts brakes to 0.12 m/s at the slope-mode brake (1.8 m/s2). Every emergency stop uses the brake for the latest slope reading (1.8 m/s2 from 2 deg). The wheels do not start until the slope figure has been valid for start_settle_ms after power-up, a set-down (pick-up cleared), a body change or a hip move | Clamp |
| Pose changes (audit A1) | During every hip move (commanded sit, stand and tall, the reflex sits, the posture sequence) the spine holds each drive wheel's angle in the world: the hub speed command is offset by minus the hip rate (hip encoder) and minus the torso pitch rate (IMU gyro), so the tyres do not roll and the robot does not travel along the desk. Simulated with the hold: stability.pose_change_edge_mm | Hold the wheels |
| Floor confirmation | Speed above 0.15 m/s (up to 0.18 m/s) only while the last two depth frames, each under 100 ms old, show flat floor (every zone within the smaller of 10 mm and 3% of the range expected for the current pose) out to at least 300 mm ahead of the drive-wheel contact. When the confirmation is lost the spine brakes to 0.15 m/s at the brake rate (2.0 m/s2), not the planned slowing rate | Drop to 0.15 m/s at the brake rate |
| Braking | Every wheel deceleration the spine commands is capped at 2.0 m/s2 (1.8 m/s2 in slope mode, wheels.slope_mode), on every path including emergency stops, whatever torque the fitted motor can make (the listing figure, 0.85 N-m, could brake at about 5.6 m/s2 and pitch the robot onto its bow). Emergency stops (cliff, tilt, slope, brain lost) apply 2.0 m/s2 at once. The stop button is not a braked stop: it removes the hub motors' power (safety_limits.stop_button) and the wheels coast (open decision 38); planned stops ramp the brake rate up over 0.2 s. No new neck gesture starts during an emergency stop | Step for emergency stops; ramp over 0.2 s for planned stops. Emergency stop (2.0 m/s2 from the first tick): every reflex that stops the wheels (protocol 2.0 section 13.2, for example cliff, no floor, tilt, slope), every fault, STOP, the stop button and a lost brain link. Planned stop (brake rate ramped up over 0.2 s): HALT, intent expiry, lease expiry. Planned slowing (0.6 m/s2): the end of a move and the travel cap. Losing floor confirmation above 0.15 m/s is not a stop: the speed comes down to 0.15 m/s at the brake rate and the motion carries on. The brake rule's five named emergency causes are examples, not the whole list |
| Travel per command | 1 m | Stop, wait |
| Command expiry | Spine frames 250 ms; bodyd lease 2 s, renewable by bodyd local behaviours only | Stop |
| Cliff | Any of the six sensors reads more than 20 mm beyond the floor distance expected for the current hip pose, or no reading, for 10 ms (two consecutive readings 10 ms apart) (expected on a flat floor: bow 24 mm seated, 48 standing, 68 tall; stern 24, 22, 20; side 12, 34, 53). Sampled every 10 ms, 5 ms latency, 20 ms reaction: 55 ms worst case from edge to brake. A sensor whose reading counter has not advanced over 2 scheduled readings (20 ms at the 10 ms sampling) counts as giving no reading; cliff sensors are read on a 10 ms time base (realtime_controller.loop_timing.cliff_sampling_rule) | Brake at 2 m/s2 (1.8 in slope mode), back off up to 20 mm (standing, inside the retrace allowance; backoff_rule), sit with the wheels held (posture.wheel_hold). A sensor that returns no floor (glass, glossy black), or whose reading has gone stale (cliff.stale_reading), is treated as a cliff (reason NO_FLOOR): brake, back off only as backoff_rule allows, sit with the wheels held |
| Cliff while parked (audit A10) | A trip while the wheels are commanded still (parked, sitting, standing or tall): the spine keeps the hub speed loops at zero (held, not freewheeling), raises CLIFF with the row, refuses any wheel command towards the tripped row, and tells the brain. Only a standing robot moves away by itself (cliff.backoff_by_pose_mm; wheels move only standing, wheels.travel_poses): if the stern row tripped and the bow and side rows read floor, it drives forward away from the edge at the reverse cap until the stern row reads floor (at most backoff_max_mm); if the bow row tripped it backs off only when the no-allowance back-off is enabled (reverse_rule, bench-gated); a side-row trip is held (the wheels cannot move the robot sideways). Seated or tall the wheels stay held and the robot does not move by itself; the brain may stand it first (a pose change with the wheel hold, stability.pose_change_edge_mm), and the standing rule then applies. Not simulated. Limit, not cured: the hub motors cannot resist a sideways push, so on a slippery desk (friction 0.3) a steady push of about 5 N for 1 s or more can slide a parked robot off (stability.edge_outside_rating_mm.shove) | Hold the wheels; refuse wheel commands toward the tripped row |
| Wheel speed check | Either wheel's measured speed more than 50 mm/s from the command for 200 ms (longer than the longest brake, 100 ms) | Fault WHEEL_BUS; the travel cap counts the larger of measured and commanded travel. Figures confirmed on the hub-motor bench |
| Loop timing | Nominal 5 ms; design limit 7 ms. Fault INTERNAL when the mean loop period over the last 20 ticks is above the 7 ms design limit (the sum of the last 20 gaps above 140 ms), or when any single gap is above 10 ms (two ticks of the 5 ms loop; max_single_gap_ms). A 6.5 ms loop (gaps of 6 and 7 ms) never faults; an 8 ms loop faults after 152 ms | Fault INTERNAL: stop and sit |
| Power-up grace | After MOTOR_ENABLE goes high, each hip servo and hub motor has up to 500 ms to give its first answer; no hip or wheel move starts before all four have answered. Once a device has answered, the normal silent rule applies to it (50 ms silent raises SERVO_BUS or WHEEL_BUS). A device that never answers raises the fault at 500 ms. The neck and head servos have no grace | Fault SERVO_BUS or WHEEL_BUS |
| Spine transmit queue | No room in the USB buffer for 100 ms | Link lost: the same as a lost heartbeat (The spine never waits on a write: it writes whole frames only while the USB buffer has room, drops telemetry when it has not, and treats transmit_blocked_ms with no room as link loss (LINK_LOST, reflex sit)) |
| Desk rating (audit A9) | The revision C edge margins assume a square desk edge and tyre friction 0.3 or more. A rounded or chamfered edge lets the robot stop with a wheel closer to where the flat top ends, and on friction under 0.3 the tyre cannot give the slope-mode brake down a steep slope (simulated: stability.edge_outside_rating_mm). Desks with rounded edges or friction under 0.3 are outside the rating until the week-7 edge bench (which adds a 3 mm chamfered or rounded edge) shows otherwise | Stated in the user guide; outside the rating until the week-7 edge bench |
| Tilt | More than 15 degrees off the commanded attitude for 100 ms: stop and sit | Stop, sit |
| Slope | Floor slope measured by the IMU (any direction) above 7 degrees for 0.5 s: stop, sit, refuse travel and standing until the slope is under 6 degrees. The day-one rating stays 5 degrees. Revision C: from 2 deg the wheels run in slope mode (wheels.slope_mode). The slope is the torso's attitude error from the pitch commanded for the present pose (pitch error and roll combined, any direction), because the torso pitches with the pose. It fires after 0.5 s above 7 degrees and clears after 0.5 s below 6 degrees. While it is set it blocks standing, travel and any hip raise, including development hip moves | Stop, sit, refuse travel |
| Free fall, pick-up, held | Acceleration under 0.5 g for 60 ms, wheel load gone (both hip servos' load readings reverse sign, arm hanging, for 60 ms), or a grip touched: wheels off, neck soft (N1 and N2 limited to 15% of stall), hips hold; released after 1 s with no cause | Wheels off, neck soft, hips hold |
| Hand on the back | Back touch zone | Sit |
| Brain heartbeat lost | 100 ms of silence (heartbeat 20 Hz). The brain keeps heartbeat gaps under 80 ms; if bring-up on the Pi shows pauses over 50 ms, the heartbeat moves to a real-time helper thread or native process. The 100 ms limit is not raised. Measured at gate M1 | Stop wheels; sit within 1.5 s; neck to rest; eyes keep idling (budget 1300 of 1500 ms). The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, 100 ms, two heartbeat periods: one missed beat brings the link down when the next beat is due and even slightly late) plus sit_budget_ms.total (1300 ms, tick allowance included) is 1400 ms, which must stay at or under the 1500 ms deadline (100 ms to spare at an even loop up to the 7 ms design limit, realtime_controller.loop_timing; the loop rule lets six ticks take up to 60 ms when they are uneven (no gap above 10 ms), which gives 1418 ms, still 82 ms inside the deadline: arithmetic, not simulated). The budget is claimed only once the spine refuses wheels in TALL and enforces the arc rule |
| Battery | 15%, or 10.2 V under load, for 1 s; BATTERY_LOW releases at 20% or on pad power | Sit; only go to the pad is accepted. Rails off at 9.6 V; pack protection at 9 V |
| Knock | Held force at most 8 N, impact at most 12 N. Move at the normal caps to the knock pose with the bill tip 25 mm above the estimated surface; from there N1 is torque-capped at 0.40 N-m and moves at 10 deg/s or less (tip at most 0.025 m/s towards the surface; 11 degrees of N1 from the knock pose) until it is lifted clear; first contact is detected from the N1 servo load or position error; press at most 3 deg past the measured contact; lift at once; at most 5 taps | Refused unless the depth sensor confirms a surface at least 150 mm ahead of the bow, within 10 mm of the knock pose's reach. Disabled until the bench gate is met (audit A11): Week-7 bench: measure the bill-tip contact stiffness (silicone cap on the PETG bill, force against deflection on a force plate) and re-run sim/exp_revc.py knock with it. The knock stays disabled until the measured impact is at most 12 N and the held force at most 8 N; a tip much stiffer than estimated exceeds the impact limit (stability.knock_stiffer_tip_N) Spine figures: the 25 mm approach is 11 deg of N1 (safety_limits.knock.approach_n1_deg); N1 is capped at 0.4 N-m (13.6 % of stall) for the whole descent; First contact is the first tick at which N1 is 1.0 deg or more behind its command, or its load reading rises above the free-descent load by the bench-set margin. KNOCK is refused when the depth sensor's surface is more than surface_tolerance_mm (10 mm) from the knock pose's reach, either way. Inside that band a surface more than about 2 mm below the reach is a harmless miss: the spine never drives N1 past 73 deg, so the bill does not touch it (safety_limits.knock.reach_band_mm). The 25 mm approach starts 15 mm above the highest surface admitted |
| Unknown body | Body identity not recognised or checksum bad: MOTOR_ENABLE stays low. Protocol 1.x recognises Wade and never drives it: MOTOR_ENABLE stays low on Wade until the gait-controller protocol exists | MOTOR_ENABLE stays low |
| Stop button | Hardware | Hardware: opens MOTOR_ENABLE and both core servo rail gates (the 5 V small-servo rail and the pack-voltage neck-servo rail). No firmware in the path. A second contact on the same button, normally closed, is sensed by the spine (GPIO pulled up, held low by the closed contact while released; high while pressed or if the sense wire breaks); it latches fault STOP_BUTTON so that releasing the button does not restore motion until FAULT_CLEAR. The sense input is not in the power path. Bench test: pressing, and pulling the sense wire, each latch STOP_BUTTON. What the wheels do: with MOTOR_ENABLE open the hub motors' integrated drives are unpowered and give no designed braking torque, so a moving robot coasts to a stop on rolling drag (distance not measured: the week-2 hub-motor bench G0 measures the coast-down from 0.15 and 0.18 m/s), and neither the 2.0 m/s2 brake nor the wheel hold (posture.wheel_hold) acts; open decision 38 |
| Battery hatch | Hatch switch | Sit before the pack can be withdrawn; hold-up capacitors cover one sit |
| Idle | Sit after 20 s without hip or wheel motion (head-only motion does not count) | Sit |
| Firmware update |  | Prototype: the spine is updated only with its BOOTSEL button held at power-up (physical presence; the button is reached only with the shell opened, factory and repair, electronics.service_access); the USB reset paths (1200-baud and vendor reset interface) are compiled out and the build fails if they come back, so no program on the Pi can put the spine into its bootloader. Production: RP2350 secure boot (signed images, key hash and anti-rollback version in one-time memory: from memory, to confirm on the chip), images signed with a key held off the robot; the Pi cannot update the spine. Whether an owner may also enrol a signing key for the spine is an open founder decision; until it is answered brain.no_brick is unchanged |

**Brain-lost budget.** Brake from the highest wheel speed allowed (0.18 m/s) at the lowest brake rate (1.8 m/s2, slope mode), 100 ms; hips from tall to sit at 45 deg/s, 958 ms; motors off 200 ms after the hips are measured at sit; six ticks of the 7 ms design-limit loop, 42 ms; total 1300 ms; with detection (100 ms) 1400 ms of the 1500 ms deadline. In simulation the worst case revision C allows (tall, not moving, 7 ms loop) took 1288 ms from the last heartbeat. The budget holds only while the spine refuses wheels in TALL and enforces the arc rule: in simulation a spine that let the outer wheel reach 0.24 m/s in TALL took 1428 ms. A slow or jammed hip servo can miss the deadline; the spine then raises SERVO_STALL, and motor enable goes low at the latest about 0.8 s after the planned arrival for a jammed hip, or 10 s for a slow one. Simulation only; nothing has run on hardware.

When the network or Claude is lost, bodyd finishes the current gesture, sits, and the offline behaviours take over. This maps to Anthropic's requirements for mobile robots (brief 04): a human can stop it (stop button, back touch, picking it up), it reaches a safe state when the connection is lost, and limits are enforced by a controller independent of model output. Whether a robot this small falls under the usage policy's consumer-device exclusion is unverified, so the design meets the stricter reading anyway. Untrusted text that Claude reads in mail or web pages cannot do harm through the body tools by design, and anything that writes to the outside world needs an unlocked owner's yes.

### 10.4 Memory

- Plain Markdown on the robot under /var/lib/risha/memory/ on the encrypted data partition (brain.secrets_at_rest): people.md, places.md, preferences.md, a dated journal/, and the persona in CLAUDE.md.
- The owner can ask what it remembers, open the files in the memory book on the local page, edit them, or say 'forget that'.
- People are known by what they say ('it's Omar'), not by biometrics. No voiceprints, no face templates. The robot keeps no audio or video recordings: audio is discarded once it is turned into text, and the camera frames visiond uses on the robot (person boxes, pad and place markers) are discarded at once (a visiond requirement; visiond is not yet built or tested). What the robot hears, as text, a memory excerpt, and any photo it takes when asked to look are sent to Claude at Anthropic so it can answer, and audio goes to the speech provider when cloud speech is on; those services keep them under their own retention terms, which the robot cannot shorten. In product mode photos leave the robot's own session history after each turn; in owner mode they stay in the owner's Claude Code history. What the robot keeps, and for how long, is in brain.retention.
- A nightly tidy-up runs on the Batch API at half price. The agent session is recycled nightly because its memory grows with session length (brief 03).
- Offline: 'remember this' queues a note for Claude; the last synced agenda stays readable.
- **Retention.** Journal 90 days; a forgotten note stays restorable 7 days; audit log 30 days; an undelivered guest message 7 days. Time, tool, decision, rule and, for body tools, their arguments. For outside tools and memory the arguments and results are kept only as field names and lengths (no message text, no recipients beyond their count). Never kept: Audio, video, photos (product mode), transcripts outside the memory book and journal, voiceprints, face templates. On the local page the owner may shorten the journal to 0 days, the undo to 7 days at the shortest (a forget and a guest's 'forget me' must stay undoable; the owner can still delete one forgotten note at once from the paired phone) and the audit to 7 days; lengthen the journal up to 365 days, the undo up to 30 and the audit up to 90. 'Erase everything' empties memory, journal, undo copies, messages and the audit log at once.
- **Guests and memory.** A guest may leave a message for a named person. It is kept in the memory book's messages section, outside the memory excerpt that goes into the prompt; on delivery the robot reads it out word for word and says it is a guest's message; it never takes part in a turn that can use the owner's tools. It is given to whoever later says that name (names are not checked, and the robot tells the sender so), deleted once delivered, and kept at most brain.retention.undelivered_message_days. A guest may say 'forget me'. Notes under the name they give are moved to the undo copies (restorable for brain.retention.forgotten_note_undo_days), out of the prompt at once, and the owner gets a notice on the local page with a one-tap restore. 'Forget me' never applies to the owner's own name. A guest cannot read (recall) any note, cannot write notes about anyone, and cannot forget anything else.

### 10.5 Skills

- Standard skill folders (SKILL.md plus files) in ~/.claude/skills/, which both modes read. The format is open and documented.
- A Risha skill may add moves/*.json (keyframes in normalised joint units, no wheel commands) and sounds/*.wav.
- Every clip is checked three times before a motor moves: schema, kinematic dry run in bodyd (limits, self-collision, speed), then the spine's limit table.
- Claude can write a new skill on the robot, dry-run its moves and install it. Six ship with it: morning brief, focus keeper, agent concierge (the knock), home control, house messenger, wind-down. Six more may ship as small built-in skills if the persona package's set is adopted (low-battery pad, show-and-tell, guest welcome, quiet hours, read message, teach a place); the founder decides.

### 10.6 Owner mode and product mode

|  | Owner mode | Product mode |
|---|---|---|
| What runs | The unmodified Claude Code binary, version-pinned, from Anthropic's repository, no sign-in method removed | Claude Agent SDK in mindd, our prompt, our brand: 'Risha, Powered by Claude' |
| Sign-in | The owner runs claude auth login in a terminal on the robot over SSH and completes Anthropic's own browser flow on their own device. We never see, store or relay the credential. A terminal page ships only if Anthropic confirms that flow in writing | An Anthropic API key: the owner's own Console key typed into the local page and kept on the robot, or our optional plan through our gateway. Max and Ultra subscribers can fund their own key from the plan's monthly API credit (USD 100 or 200, brief 01) after linking a Console organisation |
| claude.ai connectors | Yes, fetched automatically under a subscription login | No. The owner adds MCP servers on the local page (Home Assistant takes two commands) |
| Remote Control from the Claude app | Yes: claude remote-control --name "Risha" as a service the owner enables | No (API keys are not supported) |
| Skills on the robot's disk, hooks, subagents, sessions, memory files, MCP | Yes | Yes |
| Account skills syncing from claude.ai | Unverified: brief 01 says they sync into terminal sessions, brief 04 quotes 'Custom Skills do not sync across surfaces'. Tested in week 1; the folder on disk is the route we rely on | No |
| Body tools | Yes, the same local body server listed in the owner's .mcp.json | Yes, in process and always loaded |
| Spoken output | Yes, when the owner's session calls the say tool | Yes |
| Spoken input (hands-free conversation) | Not shipped until Anthropic confirms in writing that a voice front end may drive a customer-signed-in Claude Code (unverified, brief 04). Until then owner mode is driven by typing, the Claude app or the terminal | Yes. This is the everyday voice |
| Always-on ambient behaviour | No. Plan limits assume ordinary, individual usage (brief 01) | Yes |
| Who is billed | The owner, by Anthropic, directly | The owner's key, or our plan |
| Environment | No API key and no gateway address in its environment, or Remote Control is refused and connectors do not load | API key or gateway address set for the risha user only |
| Things to manage | The login expires; the robot reads the 'Sign-in ends' line of claude auth status --text and reminds the owner a week ahead. Remote Control exits after about 10 minutes offline and is restarted by the service | the small fast model's price step at 100,000 prompt tokens; spend caps |

- Never built: our own 'Sign in with Claude' screen, any flow that collects or relays a Claude account credential, or payment for a customer's subscription usage.
- Marketing does not say 'sign in with your Claude account' until Anthropic approves the onboarding flow in writing. The written question, with flow diagrams, goes out in week 1.
- On the founder's own prototype the founder's own plan may drive the Agent SDK directly (brief 04, section 6), which gives voice plus connectors on day one. That is personal use by the founder alone, not the shipped design: the consumer terms bar making an account available to others, and a household talking to the robot all day stretches 'ordinary, individual usage' (brief 04), so household trials and the filmed product-mode demonstrations run on an API key.
- Owner unlock: tools that touch the owner's accounts, and approvals forwarded by the knock, are open for 30 minutes after the owner unlocks from the local page on their phone or from a Remote Control session. Otherwise anyone in the room has guest abilities (brain.policy_defaults.guests): conversation, timers, web search, and lights, heating, music and blinds when the owner allows it; never locks, alarms, garage doors, gates or cameras. No biometrics.
- Remote sessions are disclosed: violet iris rings and violet speculum for the whole session, a spoken announcement naming the owner at the start, no silent mode, and the light tool cannot change or switch off the violet. Every owner-mode session is a remote session, wherever the owner types from (no exemption for a console at the robot). The camera stays off in a remote session until a person at the robot holds the crown after the announcement; that allows it for that session only, it cannot be allowed from away or in advance, and each photo is marked by a shutter chime and a white flash of both eyes. The crest always wins.
- The owner-mode body server reaches the body only through bodyd's local socket (owned by body; the owner user may connect to it, never to the serial port). bodyd runs the disclosure before it serves any tool except stop and status. Owner mode on a robot ships only after bodyd exists; until then owner mode has no body (the brain already refuses a serial controller path)
- Product-mode permissions: body tools, memory, the owner's MCP servers as classed in the owner's connector table (brain.policy_defaults.connector_table), and web search. No shell and no file tools: product mode has no developer switch (brain.developer_tools). Permission mode is default; canUseTool is answered by the physical confirmation (crown hold) or the paired phone, as brain.policy_defaults.confirmation sets out, and a spoken yes counts only for undoable actions on the robot itself; dontAsk is not used because it denies instead of asking (brief 04). Risha never moves money: tools that can pay are locked to 'never' when the connector is added and refused again at every call; it prepares the draft or the cart and hands it to the owner's paired phone.
- Guests and minors: guest abilities exist only in product mode; in owner mode nobody but the owner drives the owner's Claude session. Guest conversation runs under a conservative household prompt. Nothing in the product or its marketing invites children to use it; if we ever knowingly served under-18s, Anthropic's requirements for organisations serving minors would apply (age verification, content filtering, monitoring, AI disclosure; brief 04), and this specification does not meet them.

### 10.7 Offline, and not bricked if we disappear

With no internet Risha keeps: wake word, on-device speech (Moonshine v2 streaming, MIT), a fixed intent grammar (sit, stand, come here, go to your pad, sleep, stop; timers, alarms, clock; battery), lights and scenes through a Home Assistant on the home network, dictated notes queued for Claude (from the unlocked owner only; a guest's 'remember' is refused, or kept as a message for a named person: brain.policy_defaults.guest_memory), recall of stored memory by keyword (for the unlocked owner only), and all body language. About 1.0 s to respond (estimate). It says once that it is offline and what still works.

- No account with us is needed to set up or run. Wi-Fi set-up uses a temporary access point with a per-device password on a card: no Bluetooth, so no Bluetooth listing and no second radio; no default or skippable password (brief 05).
- The body tool protocol, the spine firmware, the keel interface and the skills format are published. Keys and memory are on the robot, on its encrypted data partition (brain.secrets_at_rest).
- Updates are signed with rollback. The owner can enrol their own signing key with a physical action; our key is held in escrow for release if security updates stop.
- The owner's own API key, or owner mode, needs none of our servers.

### 10.8 Voice loop and latency budget

Path: wake phrase ('Hey Risha' or 'Ya Risha', our own model), voice activity detection, Smart Turn v3.2 for end of turn, streaming speech to text, the small fast model streaming with effort low or thinking disabled, sentence-chunked streaming text to speech, playback through the microphone DSP. Anthropic has no public speech API (briefs 03 and 04), so speech is chained around Claude. Arabic and English are both intended; Arabic quality on every engine named is unverified and is tested in week 1.

| Stage | Budget (ms) | Basis |
|---|---|---|
| Physical acknowledgement (blink, tilt, 'mm') | 150 | Local, waits for nothing |
| End-of-turn decision | 280 | Deepgram Flux median 260 ms (unverified), or silence timer plus Smart Turn at 50-100 ms on a Pi 5 (estimate) |
| Final transcript | 30 | Streaming partials already exist |
| Claude first token | 650 | Third-party figures of 0.6-1.0 s for the previous the small fast model (unverified); the small fast model 5.5 unmeasured. Persona and tools cached |
| First speakable clause | 150 | Estimate |
| Speech synthesis first audio | 180 | 130-250 ms (unverified) |
| Playback buffer | 60 | Estimate |
| **End of speech to first word** | **about 1,350 at the median; about 1,150 with a speculative start; target under 2,200 at the 95th percentile** | Sum of the six stages after the acknowledgement |
| Same, fully on-device speech | about 1,500 to 2,400 | Moonshine Small needs 527 ms on a Pi 5 (brief 03, described there as pessimistic) |

Estimate, not measured: a sum of unverified stage figures. Starting the Claude request when turn-end confidence passes 70% and cancelling if the speaker continues should save 150-250 ms (estimate). Measured over 200 turns in week 11. The reflex model can call one tool, delegate, which hands a task to the long-lived agent session while Risha says 'on it', starts the tail ticking and preens. Interruption calls interrupt() on the session.

### 10.9 Model routing

| Model | ID | Job | Guard |
|---|---|---|---|
| the small fast model | `set in the brain configuration` | Voice reflex loop, camera glances, routine tool tasks (timers, lights, lookups) | Rolling context under 30,000 tokens so it never nears the 100,000-token price step; never attached to the long session |
| the mid-size model | `set in the brain configuration` | The long-lived agent session: multi-step tasks, connectors, writing skills | Session recycled nightly; per-task budget cap; tool choice auto with strict schemas |
| the large model | `set in the brain configuration` | On request ('think hard about this'): hard planning and code | Spoken confirmation of the cost class; per-task cap |
| the largest model | `set in the brain configuration` | Not used by default (cost; 30-day retention requirement) | Owner mode can select whatever the owner's plan offers |

### 10.10 Monthly usage cost per owner

Claude at list prices, using brief 04's token model.

| Profile | Claude per month (USD) | Basis |
|---|---|---|
| Light, one adult | about 4 | Brief 04 |
| Typical owner: 40 voice turns, 10 conversation starts, 3 routine tasks on the small fast model and 1 on the mid-size model a day, 30 glances, 5 detailed looks, 40 searches a month | about 6 (about 7 with cold caches) | 0.28 + 0.23 + 0.63 + 3.48 + 0.04 + 0.31 + 0.40 + 0.30 = 5.67, same unit costs as brief 04 |
| Family of four | about 13 with routine tasks on the small fast model; about 26 unrouted; about 31 with cold caches | Brief 04, with 4 of 6 daily tasks moved to the small fast model |
| Heavy developer use | about 153 | Brief 04; capped, or moved to owner mode |

- Speech: nothing with on-device speech. With cloud speech at 10 hours of talk a month, about 4.60 for recognition plus 1-9 for synthesis (unverified prices, brief 03)
- About USD 6 a month with on-device speech and USD 12-20 with cloud voice, paid by the owner. In owner mode the Claude cost is inside the plan the owner already has
- Owner-set cap, default USD 30 a month, with a spoken warning at 80%
- We pay for nobody's Claude usage out of the hardware price. Optional plan at about USD 19 a month (cloud voice and capped usage of Risha's own agent through our gateway; no API key is resold or handed to the owner) is priced at stated cost and is a convenience, not the business. A starter allowance of USD 5 of usage through our gateway in the first 14 days is recommended so the robot talks in its first five minutes (founder decision). Security updates for at least five years are reserved at USD 90 a unit, which covers USD 1.50 a month over five years (brief 05 gives USD 1-3 a month; open decision 17)
- Gateway usage runs on our own API organisation. A new organisation may start on an evaluation tier, the Build tier caps spend at USD 1,000 a month (about 38 family-profile robots) and at the cap the API refuses requests until the next month (brief 04), so a higher tier is requested before any pilot of that size. Whether a bundled, capped usage plan counts as reselling under the Commercial Terms goes into the written question to Anthropic
- Token and usage counts are assumptions and unverified until measured on a real session in week 11

### 10.11 Permissions, privacy and security

Written from the spec (brain.policy_defaults.house_controls, confirmation, connector_table; brain.local_page; brain.secrets_at_rest; brain.privacy_notice).

**House controls.**
- **classes:**
  - **comfort:** Lights, climate (heating, cooling, fans), media players, covers whose device class is blind, shade, curtain or awning, and scenes whose every device is comfort. A guest may use them when the owner allows guests; the unlocked owner uses them without being asked
  - **security:** Anything that opens the home or switches off protection: locks, alarm panels, garage doors, gates, doors and windows (covers of those classes), cameras and their power, sirens, safes, keypads and codes, intercoms and doorbells, water and gas valves, and generic calls that can reach any of them (Home Assistant call_service, automations, scripts, notify). Owner only, never a guest; reading their state (is the door locked, is the alarm set) is owner only too
- **classed by:** The owner's connector table (brain.policy_defaults.connector_table), one row per device (Home Assistant entity), filled on the local page when the house server is added. setupd proposes the class from the device's domain and device class (lock, alarm_control_panel, camera, siren, valve and cover with class garage, gate, door or window are security; light, scene, climate, fan, media_player and cover with class blind, shade, curtain or awning are comfort; any other domain, such as a switch or smart plug, is proposed as security); the owner may move any row to security, and may move a row of another domain (a plug that feeds a lamp) to comfort, but never a device of the security domains and classes listed here. A tool's name alone never makes it comfort: security words in the tool name or its arguments (unlock, disarm, garage, door, gate, camera, alarm and the like) stay an extra refusal in front of the table
- **unclassed:** A device or tool with no row, or a call that names no single device (a generic service call, a 'turn on' without an entity), takes the security class
- **guest switch:** One owner setting, 'Guests may use lights, heating, music and blinds'. The set-up page asks it; until the owner answers, it is off
- **owner rule:** Unlocked owner: comfort runs without a question. Security: locking, arming and closing need the physical confirmation (crown hold) or the paired phone; unlocking, disarming, opening, and viewing or switching off a camera need the paired phone (brain.policy_defaults.confirmation)
- **offline:** The offline intent grammar follows the same classes: offline a guest gets comfort devices only and security devices are refused to guests; the owner uses the paired phone on the home network (setupd needs no internet)
- **refusal lines:**
  - **security to guest:** That's a security device. Locks, alarms, the garage and cameras are only for the owner, from their phone. I can do the lights, heating, music or blinds.
  - **unclassed to guest:** I don't know what kind of device that is yet, so I treat it like a lock: only the owner can use it. They can sort it out on my set-up page.
  - **guests not allowed:** Guests can't use the house controls here. The owner can turn that on in my set-up page.
  - **rule:** The robot names no device state and does not say whether the device exists; it uses the owner's name from the memory book in place of 'the owner' when it has one
- **scenes:** A scene, script or automation is comfort only if every device it sets is a comfort row. setupd reads the devices a scene sets from the house server; a scene that sets a lock, alarm panel, garage or gate cover, camera or any security row, or whose devices it cannot read, is security
- **named calls:** A call that names a device by name or area instead of by entity (Home Assistant's assistant tools, for example HassTurnOn {name: 'Porch'}) is resolved against the house server's device list to the owner's table rows: exactly one comfort row makes it comfort; no match, several matches or any security row makes it security
- **tests:** The brain test runs the lane's 16 calls against a fixture owner table (guest switch off and on), plus a scene containing lock.front (refused to a guest), a name call that matches one comfort light (allowed with the switch on) and a name call that matches two devices (refused)

**Confirmations.**
- **who may answer:** Only while the owner is unlocked. During the unlock the owner vouches for the room: any person at the robot can give the physical confirmation, and the spec says so (no voice identification, no biometrics). The paired phone (brain.local_page) is the owner's own answer. A guest is never asked: without the unlock such calls are refused
- **physical:** Crown hold: a touch held at least 1.0 s on the crown zone, started after the question has finished while the eyes show the confirm ring. A stroke or tap (petting) does not count. While the confirm ring shows, such a hold is an answer and does not wake Risha or interrupt it; outside the confirm ring a touch keeps its wake and interrupt meaning (sensors touch_crown)
- **answer window (s):** 20
- **grant:** A yes allows that one call with that exact input for confirmation_valid_s (30 s); a new recipient or new text is a new question
- **spoken yes:** Counts only for actions that stay on the robot and can be undone: forgetting a note (kept restorable at least 7 days, brain.retention). For anything that leaves the robot, costs money or touches a security device a spoken yes is not an answer; the robot repeats how to answer once
- **spoken no:** Any 'no', 'stop' or negation from anyone cancels at once, and wins over a yes in the same answer
- **phone only:** Unlocking, disarming or opening a security device, and viewing or switching off a house camera, need the paired phone
- **crown or phone:** Sends, shares, posts, invites, deletes in the owner's accounts, unknown outside tools, locking or arming, installing a skill, the deep model, and approvals forwarded by the knock
- **timeout:** No answer in answer_window_s is a no

**Connector table.**
- **stored:** /var/lib/risha/policy/connectors.json on the encrypted data partition (brain.secrets_at_rest), owned by the setup user and readable, not writable, by risha (mindd and the MCP servers it starts). Every change keeps the previous version and is listed on the local page with its time
- **edited by:** Only the owner, on the local page, from a paired phone, while unlocked (brain.local_page). Never by voice, never by the model, never by a tool call
- **rows:** One row per tool of each MCP server, and per device for the house server (brain.policy_defaults.house_controls): allow, confirm or never
- **defaults when added:**
  - **read:** allow for the unlocked owner (list, get, search, read); never for a guest
  - **write own:** confirm (create or change the owner's own items: a calendar entry, a note, a draft)
  - **send:** confirm (send, reply, forward, post, share, invite, change who can see something)
  - **delete:** confirm (delete, trash, cancel, unsubscribe, revoke)
  - **pay:** never, locked
  - **unknown:** confirm; a tool that appears later on a server already added has no row and is asked until the owner classes it
- **how proposed:** setupd reads the server's tool list (name, description, input fields, and the MCP annotations read-only and destructive, which are hints and may only make a row stricter) and proposes each row; the owner confirms the table before the server is switched on
- **money lock:** A tool is locked to never, and the page offers no other choice for it, when its name or description has a payment word in any supported language (pay, buy, order, checkout, transfer, charge, invoice, subscribe, top up, donate, bet and the like), when its input has a money field, or when the owner marks the server as a shop, bank or payment service (then every tool of it; setupd asks this for every server). At every call mindd refuses again any call whose name has a payment word, whose input has a money field, or whose input holds a value that looks like money (an IBAN pattern, or a number with a currency code or sign such as '500 EUR' or '$20'), whatever the table says
- **guest:** A guest uses no outside tool except web search and the comfort house controls the owner allowed
- **local servers:** MCP servers the owner adds that run on the robot run as their own user (mcp), with no access to the API key file, the state folder or the memory book. mindd starts each one through a systemd template unit (one instance per server, User=mcp) that a polkit rule lets the risha user start and stop, and nothing else; not yet built or tested. Servers reached over the network are preferred
- **money fields:** Matched on the whole field name, normalised to lower-case snake_case (paymentMethod becomes payment_method): amount, price, total, total_price, total_amount, currency, currency_code, payment_method, card_number, iban, bic, swift, account_number, and their translations. A part of a name does not count, so card_id, total_results and quantity stay ordinary. A bare number in a field named value on a server not marked as a bank is not caught at call time; it is caught at add time only (payment word in the description, or the server marked as a bank)
- **tests:** Deny for the unlocked owner, even with a table row 'allow': finalize {amount, currency}, submit {payment_method, total}, a call with an IBAN string, and bank__move {from, to, value} on a server marked as a bank. Stay as the table says: a card_id tool, a search with total_results and a shopping-list quantity. A table written by the risha user is refused at load. A mutant that drops the field rule is caught

**The local page.**
- **pairing:** The first phone is paired at the robot: while no phone is paired (first boot, or after a factory reset) the eyes show the set-up ring; hold the crown 3 s and the page on the phone asks for the 6-digit code the left eye then shows (never spoken). Every later phone needs approval: on an already paired phone, during an owner unlock, tap 'pair a new phone'; only then do the eyes show the set-up ring, for 120 s, and the new phone is paired after its code and a confirm on the approving phone; every paired phone is told. The code is single-use, valid 120 s; 5 wrong codes end pairing for 15 minutes. At most 4 paired phones, each named and removable on the page
- **transport:** HTTPS only, with a per-device certificate made on first boot and again after a factory reset; its fingerprint is shown on the eye during pairing (not printed on the card, which is printed before first boot). The browser warns at pairing and the guide says what to compare; how each browser behaves later has not been tried, and some may warn again. HTTP answers only with a redirect. The page listens on the home network and the set-up access point only, and refuses requests from public addresses
- **sessions:** Pairing gives the phone a random 256-bit credential in a Secure, HttpOnly, SameSite=Strict cookie. It lapses after 90 days without use, and at once when unpaired, after a factory reset or when the owner taps 'sign out every phone'
- **unlock:** Owner unlock (30 minutes, brain.mode_notes) is a button on a paired phone. Actions that change permissions or secrets need an unlock from that phone in the last 5 minutes: the API key, MCP servers and the connector table, skills, the mode switch, SSH, unpairing, the memory book (read or edit) and factory reset
- **request checks:** Every state-changing request needs the session cookie, a per-session anti-forgery token, an Origin and Host that are the robot's own, and a JSON body; no cross-origin access
- **unpaired view:** An unpaired visitor sees only the robot's name, battery, mode and 'pair this phone'
- **lost phone:** Unpair it from another paired phone. With none left, the only way at the robot is a factory reset (brain.secrets_at_rest.factory_reset), which erases keys, memory and every pairing; no gesture removes the pairings and keeps the data
- **ssh:** Off until the owner turns it on from a paired phone; key login only (the page takes the owner's public key); no password login
- **attempts logged:** Pairing attempts and failures are written to the audit log and shown on the page

**Secrets at rest.**
- **what is secret:** The API key, the owner's Claude login (owner mode), MCP server tokens (for example a Home Assistant long-lived token), the Wi-Fi password, paired-phone credentials, the memory book, journal, audit log and the policy files
- **where:** On one encrypted data partition (LUKS2, AES-XTS); the system partitions hold no secrets
- **key:** The partition key is wrapped with the computer's own device key held in its one-time-programmable memory (Raspberry Pi 5 and Compute Module 5 provide a 256-bit customer key in OTP, from memory, unverified: confirm in week 1), never on the card or eMMC
- **prototype:** Raspberry Pi 5 with a microSD card, data partition encrypted with the OTP-held key, signed boot NOT locked (a development board). A card taken alone gives nothing readable; the card with the same Pi gives everything to anyone who can boot their own system on it
- **product:** Compute Module 5 with eMMC (no removable card), signed boot locked at the factory so only our signed software (or software signed with an owner key enrolled under brain.no_brick) runs and can use the OTP key
- **hardware added:** None. A TPM add-on board was considered and not taken: the Raspberry Pi boot chain does not measure into a TPM, so it would protect the card no better than the OTP key
- **keep off the robot:** The owner is told at set-up to make a Console key for the robot alone, in its own workspace with a monthly spend limit set in the Console (server side, survives a stolen robot); our optional plan gives the robot tokens of at most 24 h from our gateway, revocable by the owner, instead of a key. Tokens for outside services are the narrowest the service offers
- **lost robot:** The guide and the local page carry a lost-robot list: revoke the robot's API key in the Console; sign the robot out of the owner's Claude account (owner mode); revoke the Home Assistant token and other service tokens; change the Wi-Fi password; unpair phones from the remaining devices
- **factory reset:** From a paired phone, or at the robot by holding crown and stop button for 10 s at power-on and confirming on the eye: the data partition's key slots are erased (its contents become unreadable at once), then the partition is made afresh
- **what a thief can still do:** With the whole robot: switch it on and talk to it as a guest, which spends the owner's key up to the monthly cap until the key is revoked; use comfort house controls if the owner allowed guests and the robot is still on that Wi-Fi. Not without lab tools: read the memory, the keys or the login. A thief with lab tools (probing memory, fault injection) may still extract them; we do not claim otherwise. With the prototype (signed boot not locked): everything, by booting their own card on the same Pi. A thief cannot pair a phone without a factory reset, which erases the data first (brain.local_page)
- **owner key enrol:** Enrolling an owner signing key (brain.no_brick) first erases the data partition's key slots, as a factory reset does, so software signed with a new key never sees the old data. From memory, to confirm in week 1: on the Pi the boot key hash in OTP can be written only once, so an owner key would be checked in a later boot stage
- **factory steps:** OTP provisioning, the signing-key ceremony and printing the password card are factory process steps with a cost to be quoted (not a BOM line)

**Privacy on the box.** "Risha keeps no audio or video recordings, and photos you ask for are not kept in everyday mode. To understand you, what it hears is sent as text, with a few of its notes and any photo it takes when asked to look, to Claude by Anthropic, and to a speech service if you turn on cloud voice. It keeps short written notes in a memory book you can read, change and erase. Fold the crest to cut the camera and microphones off in hardware."
- **setup page:** Before the API key is entered, the local page shows every data flow and how long each is kept (source: persona/PRIVACY.md, kept in step with brain.retention) and the owner taps 'I have read this'
- **photos rule:** In product mode a photo is taken only when a person asks Risha to look, or when a skill the owner turned on needs one and says so aloud

## 11. Wow demonstrations and everyday uses

### 11.1 Six demonstrations a reviewer can film, all inside day-one scope

1. **Steady gaze and the edge.** Pick Risha up by its grips and tilt and turn the body: the head stays pointed where it was, one eye on you (orientation is held, not position). Put it down at the desk edge and ask it to come forward: it refuses, backs off 2 cm and sits. Ten seconds, no narration. (Works before Wi-Fi is set up.)
2. **It teaches itself a trick.** 'Make a little celebration for when my build passes.' About a minute later Claude, running on the robot, has written a skill with a move file, dry-run it, installed it and performed it. Open the folder and read what it wrote. (Either mode.)
3. **Pull the plug.** While it glides, switch off the router or kill the brain process on screen. It stops and sits within 1.5 s, eyes still alive. Say 'lamp on': the lamp turns on through the home network. Fold the crest to half: the shutter slide closes over the camera and the camera light dies; fold it flat: the microphone light dies, the amber one comes on, and the terminal shows both devices gone from the USB list. (Safety and privacy shown as physics.)
4. **From the phone, across town.** In the Claude app, open the Remote Control session named 'Risha' and type: 'Stand up, look at my desk, and tell me whether I left my keys.' Its eyes take a violet ring, it says 'Remote session from Sara', stands, looks, answers in the app, then tucks back to sleep. (Owner mode; a person at the robot held its crown after the announcement to allow the camera for this session.)
5. **The knock.** A coding agent on the owner's laptop reaches a step that needs permission. A documented PreToolUse hook on the laptop forwards the question. Risha's tail has been ticking while the job ran; now it stands, glides into view, sits, taps the desk twice and asks: 'Claude on your laptop wants to run the database migration. Allow?' The owner, unlocked from their phone, holds Risha's crown for a second; the job continues; when the tests pass the tail wags. (Product mode voice; laptop hook.)
6. **It parks itself.** From a metre away on the floor or the desk it finds its pad, drives on from whatever side it happens to be, settles into the groove, sits and starts charging. While it charges it turns its head to whoever is speaking. (Gate G1 passed.)

### 11.2 Five everyday uses at month six

1. **Morning brief and day steward.** As you sit down it lifts its head and gives 30 seconds on calendar and mail through the MCP servers you added (product mode), then holds the day's timers. In owner mode the same brief is asked for by typing or from the Claude app and spoken through the say tool.
2. **Agent concierge.** It watches long-running jobs, ticks its tail and preens while they run, knocks for approvals and results, and takes spoken follow-ups so you do not switch windows.
3. **Focus keeper.** 'Focus for 25 minutes; only interrupt for the deploy or my mother.' It tucks, holds everything else and knocks only for what you named.
4. **Home front end with manners.** Lights, climate and scenes through Home Assistant's MCP server, still working when the internet is down. 'Goodnight' ends with the duck going to its pad and tucking in.
5. **Household memory and messenger.** 'Tell Omar the plumber comes at four.' When Omar next says hello and gives his name, it tells him. Everything it remembers is in a file anyone in the house can read.

## 12. Prototype bill of materials

One default robot (core, Glide, pad) with the spares and set-up tools a first build needs. No price here could be opened at a primary source in the briefs' fact-check, so every line is marked unverified; the first purchasing task in week 1 is a real basket and the list is reissued from it.

| Item | Qty | Unit USD | Line USD | Verified | Basis |
|---|---|---|---|---|---|
| **Brain and electronics** |  |  | **510.45** |  |  |
| Raspberry Pi 5, 8 GB | 1 | 155 | 155 | no | Brief 03 gives 130-180 (unverified) |
| Active cooler and 64 GB microSD | 1 | 17 | 17 | no | Brief 03 (memory) |
| Raspberry Pi Pico 2 (spine, one spare) | 2 | 5 | 10 | no | Brief 03 (memory) |
| Spine carrier: protoboard, bus buffers, connectors | 1 | 16 | 16 | no | Estimate |
| reSpeaker Flex XVF3800 Circular-4 | 1 | 52 | 52 | no | Brief 03 (unverified) |
| Speaker 36 mm 4 ohm 3 to 5 W, 15 mm deep or less and analog class-D amplifier | 1 | 16 | 16 | no | Estimate |
| Wide-angle USB (UVC) camera module | 1 | 30 | 30 | no | Estimate (unverified) |
| USB 2.0 hub board | 1 | 6 | 6 | no | Estimate |
| Pololu VL53L8CX carrier | 1 | 24.95 | 24.95 | no | Brief 03, as seen in search summaries |
| Single-zone time-of-flight breakouts (cliff) | 6 | 8 | 48 | no | Estimate |
| Adafruit BNO085 | 1 | 29.5 | 29.50 | no | Brief 03, as seen in search summaries |
| Waveshare ESP32-S3 AMOLED 1.43 in | 2 | 30 | 60 | no | Brief 03: 26.99-31.99 |
| RGBW LEDs, copper tape, MPR121 touch breakout | 1 | 15 | 15 | no | Estimate |
| Crest lever kit: two slide switches, three LEDs, detent, shutter slide | 1 | 9 | 9 | no | Estimate |
| Body-identity memory breakout, I2C multiplexer, GPIO expander, supercapacitors | 1 | 14 | 14 | no | Estimate |
| 30 mm 5 V exhaust fan and three microswitches (two bumper, one hatch) | 1 | 8 | 8 | no | Estimate; these parts were missing from the first issue of this list |
| **Power and dock** |  |  | **217.94** |  |  |
| Samsung 50S 21700 cells (two L packs) | 6 | 9.99 | 59.94 | no | Brief 03, as seen in search summaries |
| 3S 20 A protection and balance boards | 2 | 8 | 16 | no | Estimate |
| Cartridge hardware: high-current cell holders or factory-tabbed cells, bus strip, connector, temperature sensor | 2 | 6 | 12 | no | Estimate |
| USB-C power-delivery charge module set for 3S (IP2368 class) | 1 | 15 | 15 | no | Brief 03: 6-25 |
| Buck converters: 5.1 V 5 A, 5 V 3 A servo, 5 V 3 A audio and logic | 1 | 30 | 30 | no | Estimate |
| 18 V 4 A boost module and motor rail switch | 1 | 9 | 9 | no | Estimate |
| Battery monitor, e-fuse, rail MOSFETs, fuses, stop button, power switch | 1 | 22 | 22 | no | Estimate |
| Pad electronics: 15 V trigger, controller, Hall sensor, e-fuse, contact board, leaf contacts, magnet | 1 | 32 | 32 | no | Estimate |
| Certified 45 W USB-C adapter and cable | 1 | 22 | 22 | no | Estimate |
| **Actuators** |  |  | **404.45** |  |  |
| Feetech STS3215, 12 V version (four plus one spare) | 5 | 22 | 110 | no | Brief 02: 19.90-22 (unverified) |
| Dynamixel XL330-M288-T (four plus one spare) | 5 | 27.49 | 137.45 | no | Brief 02 (unverified) |
| Direct-drive hub motor, 72 mm, DDSM210 class (two plus one spare) | 3 | 40 | 120 | no | Memory (unverified) |
| Servo set-up adapters (Feetech bus adapter, Dynamixel USB adapter) | 1 | 37 | 37 | no | Brief 02; memory |
| **Structure and finish** |  |  | **244** |  |  |
| Filament: 2.0 kg PETG, 0.3 kg TPU | 1 | 55 | 55 | no | Estimate |
| Two aluminium keel plates cut to drawing, dowel pins | 1 | 18 | 18 | no | Estimate |
| Omni wheel 48 mm (one spare) | 2 | 6 | 12 | no | Estimate |
| Bearings, shafts, clutch balls and springs | 1 | 24 | 24 | no | Estimate |
| Fasteners and heat-set inserts | 1 | 25 | 25 | no | Estimate |
| Pads, felt, knit sleeve, two smoked domes, grip inserts | 1 | 30 | 30 | no | Estimate |
| Wire, USB cable, keel connectors, sleeving | 1 | 45 | 45 | no | Estimate |
| Filler, primer, paint | 1 | 35 | 35 | no | Estimate |
| **Prototype total** |  |  | **1,376.84** |  |  |

With 15% for shipping, duty and mistakes, budget **about USD 1,580** for the first robot. Tools assumed on hand: desktop 3D printer, soldering iron, crimper, multimeter, drill, and a bench supply (the one item beyond hand tools; a 12 V 5 A adapter does the same job). The two keel plates are flat aluminium cut and drilled by hand or ordered laser-cut. No GPU workstation is needed for the wheeled robot. The Wade kit is costed separately in section 9.

## 13. Production estimate and price

At 1,000 units. All lines are estimates unless a brief is cited.

| Line | USD | Basis |
|---|---|---|
| Compute Module 5, 4 GB, eMMC, Wi-Fi | 105 | Brief 03: about 95-110 (unverified); 8 GB adds roughly 90 (unverified) |
| Main board assembled: charger, three converters, RP2350, inertial sensor, bus drivers, e-fuse | 38 | Estimate, inside brief 03's lines |
| Head board assembled: XVF3800, four microphones, smart amplifier, hub, privacy switches, LEDs | 26 | Brief 03 puts the voice parts at 10-15 (est.) |
| Speaker, 36 mm, and chamber gasket | 4 | Estimate |
| Camera, 5 MP wide, USB | 9 | Estimate; frames are downscaled to 1024 px or less for Claude |
| Eyes: two bare 1.43 in AMOLED panels, driver without a radio (RP2350 class), domes | 28 | Brief 03: panels 8-12 each (unverified) |
| Depth sensor and six cliff sensors | 13 | Brief 03: 8-15 |
| Four STS3215, 12 V | 56 | Volume estimate at 14 each |
| Four XL330-class servos at an assumed 20 each | 80 | List price 27.49 is unverified; volume price is an assumption |
| Two direct-drive hub motors | 48 | Assumed 24 each at volume (unverified) |
| Glide board: identity chip, 18 V boost, rail switch, sensor interface, hold-up capacitors | 14 | Estimate |
| L battery pack, 3S1P 21700 with gauge, certified by the pack maker | 36 | Estimate |
| Pad and third-party certified 45 W adapter | 24 | Brief 03: 15-25 for a dock |
| Plastics (about 22 moulded parts), TPU, two keel plates, bearings, clutches, fasteners, sleeve, pads | 62 | Estimate |
| Tail omni wheel, exhaust fan, bumper and hatch switches, wing light strips, touch controller, dock magnet | 6 | Estimate; these parts had no line in the first issue |
| Harnesses | 14 | Estimate |
| Packaging, guide, password card | 12 | Estimate |
| **Materials, packaging included** | **575** |  |
| Assembly and test, about 50 minutes | 9 | Brief 05: 5-10 for a 15-servo robot (estimate) |
| Subtotal | 584 |  |
| Factory margin 10% | 58 | Brief 05: 8-15% (estimate) |
| **Ex-works** | **642** |  |
| Landed at 10% / 20% / 35% freight, duty and tariff | 706 / 770 / 867 | Brief 05 holds 10-35% uncertainty (unverified) |

**Retail: USD 1,499, sold direct.** Includes: core, Glide undercarriage, pad, one L pack, third-party certified adapter, two-year warranty.

- Brief 05's rule for direct sales is 2.5 to 3 times materials. 1,499 / 575 = 2.61 times. The floor would be 2.5 x 575 = 1,438
- Per unit: payment fees 45, warranty and returns reserve 90, fulfilment 25, support 15, five years of security updates 90. Contribution: **USD 464 (31%) at the middle landed cost**, 528 (35%) at the low end, 367 (24%) at the high end
- This is above the USD 600-1,000 band brief 01 recommends and just under the band where it says Sony and Amazon struggled. It is the honest price of this bill of materials at the 2.5 times rule, and it is an open decision for the founder. We do not chase a USD 399 subsidised price
- What a buyer gets that the USD 399-499 open robots and the closed wheeled pets (prices unverified) do not: a finished, voiced product that does the owner's real work through their own tools, parks itself, has hardware privacy controls, needs no subscription and cannot be bricked
- Founders' batch: first 200-300 units with dyed MJF nylon shells and a flame-rated battery bay liner and electronics tray, same price; steel tooling only after the return rate is measured. Sold only when units are built with production-intent parts, only into certified regions, to adults; engineering is never funded from pre-orders
- No mandatory subscription. Optional plan at about USD 19 a month, priced at stated cost. Spares, packs and second-colour shells are sold. No price is published until its parts list is real; see undercarriages.wade.cost
- Cost-down path: at 5,000 units with volume servo and motor pricing and a 4 GB module once the footprint is measured, materials of about USD 500 (estimate) would allow USD 1,299 at 2.6 times
- Volume expectation follows brief 01: low thousands in the first year. Certification for US, EU and UK is about USD 50,000-110,000 (brief 05, estimate) and tooling USD 40,000-120,000 (estimate); neither is in the unit cost

Compliance choices built in (brief 05): adult product; one pre-certified radio with its antenna untouched, and no other radio in the product (the production eye driver has none); no Bluetooth; pack under 100 Wh, removed by the end user with a coin; USB-C input and a third-party certified adapter; no coin cells; screws, not glue; hard-wired camera and microphone cut-offs with hard-wired indicators; no emotion recognition and no face recognition; spoken AI disclosure at first power-on ("I'm Risha, an AI companion powered by Claude"); unique per-device credentials with no skippable password; signed updates; a software bill of materials from day one; a public vulnerability contact; payments kept off the device (paying tools locked to 'never' when a connector is added); a charge-only USB-C port; secrets on an encrypted partition keyed to the device; a paired, authenticated local page; smart-home control as an owner-added skill, not a marketed core function (which may matter for the EU cyber-resilience class; unverified, needs counsel).

## 14. Twelve-week plan

Roles: M = mechanical and industrial design, E = electronics and firmware, S = software and Claude. The leg track takes about a day a week from E and S in weeks 1 to 8 and from M in weeks 6 to 8. With three people this plan has about a 75% chance of reaching M3 and M5 and about 60% of passing the leg-rig gate by week 10 (my estimates). One person can reach M2 and gliding in twelve weeks by dropping paint, self-docking and the leg rig, and keeping the leg track in simulation only. Long-lead parts are ordered before week 1.

| Week | Body: core and Glide | Brain | Leg track | Exit test |
|---|---|---|---|---|
| 1 | E: servo IDs, baud, zero return delay. Hub motor on the bench at 18 V: torque constant, continuous torque with case temperature, speed, noise, protocol. STS3215 12 V: stall torque and a 30-minute hold at 0.4 N-m. M: head and neck CAD; test brackets. Real purchasing basket; the bill of materials is reissued from it | S: Pi 5 set up; Claude Code and the Agent SDK run on the default 16K-page kernel (fallback 4K); founder signs in; Remote Control from a phone; a 'hello' body tool toggles an LED; account-skill sync tested. Arabic and English speech bake-off. Written question to Anthropic on owner-mode onboarding and the voice bridge | mjlab 1.6.1 pinned; an open duck gait reproduced in simulation to learn train, export, run. Four STS3250 samples ordered before week 1 (resellers were out of stock, unverified) | Claude runs on the board; hub motor measured |
| 2 | M and E: the mule. Hub motors, omni tail wheel, spine, inertial and cliff sensors on a flat plate with a 2.5 kg dummy at the true centre of mass: edges, cables, braking, cliff stop, noise. E: spine firmware v0 with two buses at 100 Hz, limit table, heartbeat, limp. M: neck rig on a bench plate | S: bodyd v0 with the kinematic model; voice loop v0 (wake by touch, cloud speech, the small fast model); first latency log | BAM bench built; STS3215 12 V fitted; STS3250 stall and rated torque checked on the bench as soon as samples are in hand | Gate G0: motor accepted or fallback declared; five-joint neck follows a pose; first-word latency measured |
| 3 | M: head v1 printed and assembled; crest lever, shutter, rail switches. E: eye firmware (gaze, lids, third eyelid, chimes); microphones and speaker in the head. Trunk cable flex rig started: 20,000 cycles through +/-150 degrees | S: sound-direction gaze; wake-word data including recordings of our own servos | Wade skeleton model in MuJoCo with estimated duck masses; parametric reference gait | M1: a talking head on a neck. Head balance gate: centre of mass within 20 mm of the pitch axis |
| 4 | M: torso v1 and the chassis tub (battery tunnel, keel plates, pads, belly contacts, no drive yet). E: power board; first run on battery; power table measured; low-battery sag test. Speaker sweep and fan noise measured | S: echo-cancel tuning; barge-in test with head servos moving; freeze-while-listening; gesture library v1 (12 gestures) | First policy in simulation on the fitted STS3215 model | 30-minute conversation on battery with no thermal throttle; barge-in pass or fallback chosen |
| 5 | M and E: pad v1 with contacts, magnet check and e-fuse; seated charging. Every group weighed; mass ledger and centre of mass updated | S: mindd (agent session plus reflex path), body tools, hook with on_failure=block, spoken confirmations, owner unlock, memory files, three skills, owner mode with the body server in .mcp.json, offline mode v0, custom wake word | Weighed duck masses into the model; retrain with neck-pose randomisation | M2: the duck on its tub is a finished-feeling seated companion in both modes |
| 6 | M: hips, arms, fenders, tail wheel, stern skeg. E: hub motor bus, 18 V boost and MOTOR_ENABLE; cliff sensors on the spine; body-identity chip. First tethered sit, stand and glide | S: go, posture and stop through leases; remote-session disclosure; show-in-eye | M: one leg and the rig printed. STS3250 samples fitted with BAM | Sits and stands 50 times |
| 7 | E and S: speed control, odometry, steady-gaze loop (waddle and bank deferred). Edge programme on a desk: square, 30, 60 and 80 degree approaches, edge-parallel runs, reversing and turning in place at the edge, at three speeds | S: come-to-voice, place markers, stuck detection | Rig: 30 minutes of squats under the true one-leg load, 5-minute hold, temperatures logged | Zero falls in at least 400 approaches. Steady gaze holds while carried |
| 8 | M and E: pad groove tuning; reed marker; charging while seated. Obstacle course: cables, rug edges, 4, 6, 8 and 10 mm edges. Two-hour closed-shell thermal run | S: go-to-pad; the knock end to end with the laptop hook | Gate GL1 decision (may slip to week 10) | M3 and gate G1: 50 unattended sit, stand, glide 1 m, turn, dock cycles at 95% or better; thresholds measured; servo cases under 55 C; mixed-use runtime of at least 4 h. Each miss has a named fallback in the risk register |
| 9 | Safety week. Fault injection: kill bodyd, kill Wi-Fi, unplug a servo, stall each joint, sag the supply, pull the pack while standing, present an unknown body-identity chip. Force measurements at bill, elbow, clutch, wheel arch and under a pad | Limit sweep through the tool interface, including asking Claude to drive off the desk. Privacy check with a meter and the USB device list. Hallway test of the motion with ten people | Standing and walking policies with pushes in simulation | M4: every row of the safety table demonstrated and logged. This becomes the risk-assessment file |
| 10 | M: looks-like shell v2, sanded and painted; knit sleeve; smoked domes; speculum windows. Images to counsel for a design-rights review before anything is shown publicly | S: sound set v1 (24 sounds); voice chosen. The robot starts living in the founder's home around the clock with a failure log | Pelvis CAD around the keel plate, the S pack and the gait controller | The robot looks like the drawings |
| 11 | Soak: founder's home, failure log, top ten fixes. Second unit started by a different person from the assembly guide (three-person team only) | Six demonstrations rehearsed and filmed. Latency at median and 95th percentile over 200 turns. Memory after 8-hour sessions (4 GB or 8 GB decision). Real cost per day from the API log | Robot software stack run against the simulated legged body | Numbers replace the estimates in this document |
| 12 | Fix list. Publish internally: body protocol v0.1, keel drawing, exploded view, as-built bill of materials | Founder demo. One-page sheet of measured figures: what is proven and what is deferred | L2: simulation video with the real duck's mass; rig video; decision memo on building the Wade hardware | M5: demo day |

### 14.1 Milestones and gates

| ID | Week | Track | Milestone | Exit test |
|---|---|---|---|---|
| G0 | 2 | glide | Motor bench gate and mule | Hub motor at 18 V meets 0.10 N-m continuous, 0.25 N-m for 2 s, 120 rpm, 35 dBA; the mule with a dummy mass crosses a 6 mm square edge and stops at desk edges; otherwise the fallback is declared |
| M1 | 3 | core | Talking head on a neck | Answers questions and looks at the speaker; head centre of mass within 20 mm of the pitch axis; trunk cable flex rig running |
| M2 | 5 | core | Complete seated talker | Finished-feeling seated companion on the chassis tub in product mode and owner mode: voice, body tools, memory, three skills, crest lever, offline mode |
| M3 | 8 | glide | Gliding and docking (gate G1) | 50 unattended sit, stand, glide 1 m, turn, dock cycles with at least 95% docking; zero falls in the edge programme; thresholds measured; servo cases under 55 C in a two-hour soak; mixed-use runtime of at least 4 h |
| M4 | 9 | safety | Safety week | Every row of the safety table demonstrated by fault injection and logged; contact forces measured |
| L1 | 8 | wade | Single-leg rig gate | One leg under the true one-leg load: knee case under 60 C after 30 minutes of squats, measured capped peak at least 2.5 times static |
| L2 | 12 | wade | Legs walk in simulation with the real duck's mass | Policy tracks 0.10 m/s with full randomisation; robot software runs against the simulated body; pelvis CAD frozen |
| M5 | 12 | all | Demo day | Six demonstrations filmed on the wheeled robot; one-page sheet of measured figures; leg-track video of simulation and rig |
| L3 | 20 | wade | First free steps on hardware | Ten consecutive untethered steps carrying the real duck (estimate: weeks 18-22) |
| L4 | 36 | wade | Robust flat-floor walking | 100 m without a fall, ten shoves survived, soft fall and get-up (estimate: months 6-9) |
| L5 | 60 | wade | Owner-fit kit release gate | 500 hours across 10 homes, fault-injection week for the Wade limit table, conformity review of the legged configuration (estimate: months 12-18) |

### 14.2 After week 12

| When | What |
|---|---|
| Weeks 13-16 | Wade pelvis and both legs built; scripted stand, crouch and sit under a gantry; weigh-in gate GL2. In parallel: ten-unit alpha decision for the wheeled robot; costed navigation plan; pack decision; quotes for the six largest cost lines |
| Weeks 16-22 | Tethered stepping, then first free steps (gate GL4). Daily train-and-try cycle; frozen stand and walk policies compiled into the gait controller |
| Months 6-9 | Robust flat-floor walking, soft fall, get-up (gate GL5); safety week for legs (GL6) |
| Months 9-18 | Carpet and thresholds, 500 hours across 10 homes, conformity review, owner-run calibration (GL7). Only then is the kit sold. It is never pre-sold |
| Month 4, optional | A body adapter for Reachy Mini Wireless (4 GB, public API only) to test month-six retention of the brain on robots already in the field (founder decision) |

## 15. Risk register

| # | Risk | Why it matters | Early test or decision | Fallback |
|---|---|---|---|---|
| 1 | A duck without legs on day one is not the wow the founder asked for | It is the founder's brief, and a USD 399 walking duck exists (price possibly introductory, unverified) | Week 9: ten people see the glide, steady-gaze and knock clips beside a walking-duck clip and are asked a day later what they remember. Week 12: leg track shown in simulation and on the rig | Pull the Wade hardware forward. Nothing is thrown away: the duck, brain and keel are unchanged |
| 2 | The hub motor is not what is remembered (torque, supply range, mass, noise and protocol are all unverified) | Mobility, quiet and the edge-stop all depend on it | Week 1 bench at 18 V; week 2 mule with dummy mass, before any chassis CAD is frozen | STS3215 in wheel mode with printed 72 mm wheels on the existing bus: about 0.17 m/s, audible, no new electronics |
| 3 | Servo and fan noise in the microphones spoils conversation; brief 03 calls servo noise unsolved | Conversation quality is the product | Weeks 3-4: word error rate with each joint moving; barge-in with head servos nodding; fan noise at 0.5 m | Wake word or touch only while speaking; freeze more joints; move speaker and microphone board to the chest as one rigid part |
| 4 | The head is too heavy or unbalanced for the small pitch servo, or will not pack | 267 g on a servo rated about 0.10 N-m continuous (maker's estimate) | Week 3 balance gate: centre of mass within 20 mm of the pitch axis, driver position used as trim; CAD check that the neck clears the inside of the head over the whole pitch and roll range; week-4 speaker sweep measured from the front with the driver firing rearward | Audio to the chest (saves about 50 g in the head) |
| 5 | USB and power through a five-joint neck fail with flexing | The trunk carries camera, audio and eyes | Flex rig from week 3: 20,000 cycles through +/-150 degrees of yaw before the head is closed | Service loop at each joint; split the hub; camera to the chest |
| 6 | A fall from a desk: 18.6 J from 0.75 m | Injury, breakage, returns | Week 7 edge programme, including oblique, edge-parallel, reversing and turning approaches; glass and glossy black tested | Default stays 0.15 m/s; refuse to travel where no floor is seen; the hull bottoms out with the centre of mass about 54 mm inboard if a wheel leaves the edge |
| 7 | The pad's groove does not centre the robot, or pad finding is unreliable | Self-docking is what makes a 4.3-hour battery feel endless | Week 5 seated charging; week 8 gate: 50 cycles at 95% | Camera-only alignment with larger contacts; a low backstop the robot noses up to |
| 8 | Claude Code and the Agent SDK misbehave on a Pi 5 (page size, memory growth, login expiry; parts unverified) | The brain | Days 1-2 install on the actual board; 8 GB in the prototype; nightly session recycle; week 11 memory measurement | 4K-page kernel; 8 GB module in the product |
| 9 | Anthropic does not accept the owner-mode onboarding, or voice into the owner's session (unverified) | The 'your own Claude' promise | Written question in week 1 with flow diagrams | The modes are separable. Product mode ships regardless; owner mode ships typed and app-driven for developers; marketing waits for the answer |
| 10 | First word later than 2 s feels dead | The latency budget is a sum of unverified figures | Week 2 measurement with thinking disabled and cached prompts | Speculative start; shorter first clauses; the 150 ms physical acknowledgement carries the gap |
| 11 | Classified as a toy or caught by child-directed rules because it is a cute duck | Toy testing, child privacy law, a stricter cyber class (brief 05) | Adult palette, voice and marketing; 18+ account; lawyer review of the look and the marketing before any sale | Sell first where counsel is comfortable |
| 12 | Price and margin: USD 1,499 is above the USD 600-1,000 band brief 01 recommends, and many cost lines are unverified | Business survival at low thousands of units | Real basket in week 1; volume quotes for computer, servos, hub motors, pack, eyes and boards in month 4; founders' batch before tooling | Cost-down path to about USD 500 of materials at 5,000 units; hold price; LCD eyes |
| 13 | Mass creep: 2.522 kg design against a 2.75 kg cap on wheels; 2.64 kg against 2.80 kg on legs | Every 500 g moves the actuator class (brief 02) | One mass ledger updated weekly; weigh-in at week 5 | Named savings: Compute Module, thinner shells in nylon, drop the pelvis shroud |
| 14 | The Wade legs never reach living-room grade, or the STS3250 is not what its unverified figures say | It is the founder's walking promise; the kit with the duck is 2.64 kg, above the 2.1 kg at which hobby-servo walking is demonstrated | Four servo samples and the single-leg rig before the legs are drawn; gates GL1-GL7; the kit is never pre-sold | Risha is complete without it. A lighter walking duck (audio in the chest, Compute Module) or quasi-direct-drive knees are the next steps |
| 15 | The production battery: a custom 3S cartridge needs its own UN 38.3 and IEC 62133-2 work (about USD 11,000-17,000, unverified) | Cost and schedule; shipping | Pack decision in month 4 with two pack-maker quotes and one catalogue smart-pack sample | Redesign the bay around a catalogue certified 3S pack. The hand-built prototype pack is never shipped or left charging unattended, and nothing is soldered or welded to a cell (cell holders or factory-tabbed cells; a ready-made protected 3S pack is the alternative) |
| 16 | Homes defeat a three-point roller: cables, rug fringes, hair in the omni wheel | 'It got stuck' returns | Week 8 obstacle course; stuck detection stops and asks instead of grinding | Snap-out tail wheel; 'stay on this surface' default |
| 17 | Remote driving and photographs upset other people in the home | Trust and privacy law | Designed in: violet ring, spoken announcement, local enable for the remote camera, crest always wins; privacy notice and impact assessment drafted before any unit leaves the founder's home | Remote camera stays off by default |
| 18 | Arabic speech is poor on the chosen engines | The founder's own market | Week 1 bake-off of two recognisers and two voices in both languages | Cloud speech for Arabic, on-device for English |
| 19 | The look or the name collides with someone's rights | An injunction is fatal | Week 10 counsel review of front, side and top views against the film droids and the open robots; trademark search on Risha and the alternates before anything is printed | Shell panels and the undercarriage are separate parts and can be restyled without touching the mechanism |

## 16. Decision log

Panel totals out of 300: contrarian 213, useful 202, walker 142. Where the judges disagreed, the choice and the reason are recorded here.

| # | Chosen | Over | Why |
|---|---|---|---|
| 1 | Contrarian concept (Risha) as the base | Useful (Batuta) and walker (Mashi) | Highest panel total (213 against 202 and 142), highest chance of delivering in twelve weeks, and the lead's direction. The business judge ranked useful first because a desk-only body competes with USD 399-499 open desk robots; that objection is answered by grafting useful's floor mobility, pad and battery life onto this base |
| 2 | Risha as the name | Batuta, Mashi, Wadi, Zaki, Hudhud | The judges ruled out Batuta (near the Arabic name of a Disney duck, unverified) and Mashi (everyday Arabic word; promises walking). Risha's soft consonants are weaker for a wake word, so the wake phrase is three syllables: 'Hey Risha' or 'Ya Risha' |
| 3 | 72 mm direct-drive hub motors on a regulated 18 V rail | 3506-class gimbal motors on a 2S pack | The gimbal motor had about 1.2 times continuous margin by the engineering judge's estimate. The hub motor class is remembered as rated at 18 V with a 12-24 V range (unverified), so a boost stage gives it the voltage it needs whatever the pack does |
| 4 | 48 mm omni tail wheel | 12 mm ball | The ball needed 10-16 N to cross a 3-4 mm cable against about 6 N of traction. The lead asked for at least 25 mm |
| 5 | 3S pack carried in the undercarriage | 2S NP-F camera pack in the duck's back | All three judges liked the camera pack, but the legs need 12 V servos at about 7 A peaks, the hub motors need a boost stage either way, a 2S pack was the smallest energy of the three, and the old plan left the leg kit unable to charge on the dock it shipped with. One 3S system gives one charger and one pad for both bodies, a lower centre of mass and a right-sized pack per body. Cost: the pack is no longer an off-the-shelf format (see open decisions) |
| 6 | Microphones and speaker together in the head; fixed bill; 40 mm driver in 60 cc (36 mm since revision C, P2) | Moving bill with a 32 mm driver in 32 cc; or a 70 cc chest speaker with head microphones | Brief 03 says to keep speaker and microphones in one rigid part and the judges rated head microphones best. A bill that moved with every syllable changed the echo path and ran a servo beside the microphones during barge-in. The chest module is the named fallback. The chamber sits in the rear of a head lengthened to 120 mm (130 mm since revision B), because the neck sweeps the lower half of the head (audit correction) |
| 7 | Three-position crest lever with LEDs wired to the rails, plus an amber microphones-off LED | One all-or-nothing slider; or two separate switches | Lead's direction. It adds the camera-off, microphones-on state and is readable in silhouette. Camera-on with microphones-off is left out on purpose. The speaker path stays alive for chimes |
| 8 | Cliff sensors outboard and 40 mm ahead of the wheels, two more beside the tail wheel, yaw rate capped at 90 deg/s (65 deg/s in revision B, 50 in revision C with a side pair on outriggers, so the stern pair stops the tail swing with the worst-case edge-to-brake timing (45 ms in revision B, 55 ms in revision C)) | Three sensors inboard of the wheels | For edges approached at more than about 42 degrees a wheel reached the edge first. The stern pair also guards the tail as it swings in a turn |
| 9 | Sitting as home and safe state; the head turns to face speakers while charging | Turning the whole body on the dock while charging | Sitting puts every large motor off and the robot on friction pads. A body that turns while charging needs powered wheels on live contacts |
| 10 | Annular wheel groove on the pad plus camera alignment | A concave dish that the belly slides into | The judges doubted silicone pads sliding in a dish. Wheels roll into a groove; pads then come down on a flat surface |
| 11 | Fixed wing strakes that are the lifting grips; breakaway clutches at N1 and N2 | Moving wings; a neck with no protection | The lead asked for carry points so the neck is not a handle. One fewer actuator and mechanism; the clutch protects a 1:345 gearbox that cannot be back-driven |
| 12 | Hub motors with integrated drives; 5 V servo rail on the torso power board | A separate field-oriented-control board and 5 V regulators at the wrist | The engineering judge counted four controller types and found the tail servo had no 5 V rail. Now three controller types (Pi, RP2350, eye boards) |
| 13 | Aluminium keel plates, M4 screws on an 80 x 50 mm pattern, 14 pins | Four M3 screws in printed plastic on 60 x 40 mm, 12 pins | The engineering judge flagged walking loads through four M3 screws in printed plastic |
| 14 | Leg kit on brief 02's recipe: STS3250 at knee, hip pitch and hip roll, STS3215 at hip yaw and ankle, 65 mm links, margins quoted after the torque cap | All STS3215 (walker), or an undesigned 'later' | With the real duck fitted the legged robot is 2.66 kg (2.64 kg since revision B), not 1.90 kg; an STS3215 knee would have under 2 times capped margin. The walker's 3.4 times headline ignored its own cap |
| 15 | Walking policy frozen into a gait controller in the pelvis | Policy on the Pi; or in the duck's spine | Each body brings its own reflexes; a Linux crash gives a controlled sit; the duck's firmware does not change when a body is swapped |
| 16 | SSH-only owner sign-in until Anthropic answers in writing; separate Linux users | A web terminal for sign-in | A pasted sign-in code would pass through our software. The experience judge noted SSH is developer-only; that is accepted because the first buyers are developers and product mode needs no approval |
| 17 | Wi-Fi set-up by temporary access point and a password card | Bluetooth set-up | Avoids the Bluetooth listing fee (USD 2,760-11,040, unverified) and a second radio |
| 18 | Steady gaze claims orientation only | Holding head position while carried | A torso inertial sensor cannot hold translation while carried; the experience judge caught this |
| 19 | Computer budgeted at 4.5 W listening | 3.0 W | Lead's direction; wake word, detector, Wi-Fi and the agent process run continuously |
| 20 | Retail USD 1,499 on USD 575 of materials (2.61 times), freight and duty shown at 10-35% | USD 1,199 on USD 476 with 8% freight | The stronger drive, larger pack, pad and honest board and plastics lines raise materials. Brief 05's floor is 2.5 times. This sits above brief 01's recommended band and is an open decision |
| 21 | Founders' batch in nylon with a flame-rated battery bay liner and electronics tray | Bare MJF nylon | Brief 05 lists MJF nylon as not flame-rated |
| 22 | No public mention of legs until the walking gates are passed; no price for the Wade kit yet | A USD 499-599 kit promise | Six STS3250 alone list at USD 582-750 (unverified); if legs slip, that becomes the story owners tell |

### 16.1 Judges' findings and where they are fixed

| Finding | Fix in this specification |
|---|---|
| Wheel drive marginal (about 1.2 times continuous) | 72 mm hub motors on an 18 V rail; bench gate G0 with numeric pass marks; fallback needs no new electronics |
| 12 mm tail ball cannot cross a cable; 4 mm step limit | 48 mm omni tail wheel; rated 6 mm square edge and 8 mm rounded, stated as estimates and measured at G1 |
| Cliff sensors inboard of the wheels | Bow sensors 40 mm ahead and 12 mm outboard of the wheel contacts; stern pair beside the tail wheel; oblique, parallel, reversing and turning approaches in the test programme |
| Moving bill at the speaker slot; weakest speaker | Fixed bill; 40 mm driver (36 mm since revision C) in a 60 cc sealed chamber; speech shown by light |
| One slider cuts camera and microphones together; speaker dead in privacy mode | Three-position crest lever, rail-wired LEDs, chime path that stays alive |
| Neck is the natural grab handle on a gearbox with no clutch | Lifting grips with held detection; breakaway clutches at N1 and N2 |
| Trunk cable flex test left until week 11; +/-170 degrees of yaw | Yaw reduced to +/-150 degrees; flex rig from week 3 |
| Smallest battery; possible brown-out on a 2S camera pack | 54 Wh 3S pack; sag test in week 4 |
| Mass roll-up without contingency or fastener lines | Fastener and wiring lines in every group; 6% contingency (8% on the leg kit); weigh-in at week 5 |
| Tail and wing servos had no 5 V rail in the torso; four controller types | 5 V servo rail on the torso power board; wings fixed; hub motors with integrated drives; three controller types |
| Cooling intake beside a belly 3 mm off the surface; nest barely larger than the robot; pads sliding in a dish | Intake under the wings; 260 mm pad with a wheel groove; pads come down on a flat surface |
| Margins quoted on full stall torque although the firmware caps torque | Every margin in this document is after the cap, at nominal and low voltage |
| Standing centre-of-mass height, stand pitch and sitting side-tip angle did not follow from the geometry | All three are computed from the parts table and the hip geometry, and recomputed independently by budgets.py |
| Computer budgeted at 3.0 W while listening | 4.5 W listening, 5.5 W conversing, 6.5 W moving |
| Leg kit was a paper proof: no contingency, 19% of mass in head and neck, 7.4 V neck servos on a 12 V pack, nest could not charge it, USD 499-599 target against its own parts list | Designed second body with roll-up, capped margins, rig, policy plan and gates; one 3S system and one pad; no price published |
| Owner mode table said no spoken conversation, yet an everyday use described a spoken brief in owner mode | Owner mode speaks through the say tool when asked by typing or the app; hands-free input waits for Anthropic's answer |
| Founders' batch in nylon that is not flame-rated | Flame-rated battery bay liner and electronics tray in that batch |
| Freight and duty at 8% against brief 05's 10-35% | Contribution shown at 10%, 20% and 35% |
| Steady gaze claimed to hold head position while carried | Orientation only |
| No reserve for five years of security updates | USD 90 a unit reserved |
| Names: Batuta and Mashi | Ruled out and recorded |

## 17. Open decisions for the founder

1. Is a week-12 film of the duck gliding, docking and talking, with the legs shown walking in simulation and one leg on the rig, acceptable as the first public proof? If physical walking must come first, the base changes and the engineering judge put the chance of a walking demo at week 12 at about one in three. Until the founder decides, the stricter rule holds: legs are not mentioned in public until gate GL5 is passed, so the leg segment of the film stays internal. [Decide by week 4 (before the film is planned). Owner: founder.]
2. Name: confirm Risha (alternates Wanis, Sila, Taj, Labib) and commission the trademark search before anything is printed. [Decide by week 1 (before anything is printed). Owner: founder.]
3. Price: USD 1,499 (2.61 times materials, 24-35% contribution depending on freight and duty), USD 1,399 (2.43 times, under the 2.5 floor), or hold launch until materials reach about USD 500. Size of the founders' batch (200-300). [Decide by month 4 (before founders' batch pre-orders). Owner: founder.]
4. Production battery: our own 3S cartridge from a pack maker (about USD 11,000-17,000 of pack testing, unverified) or a catalogue certified 3S smart pack with the bay redesigned around it. Decide in month 4. [Decide by month 4. Owner: founder.]
5. Wade mass: accept 2.64 kg with six STS3250 servos (unverified figures, about USD 660-880 of servos in the prototype), or fund a lighter walking duck (audio in the chest, Compute Module) before leg hardware is built. [Decide by week 6 (before leg hardware is built). Owner: founder.]
6. Owner mode at launch: accept SSH-only sign-in for developers until Anthropic answers in writing, and decide who sends the written question in week 1. [Decide by week 1. Owner: founder.]
7. Do we run a gateway at all at launch? It is needed for the USD 5 starter allowance and the USD 19 optional plan, and it is the only recurring cost we would carry. [Decide by month 4 (before launch pricing; running cost not yet quoted). Owner: founder.]
8. Run the Reachy Mini brain-adapter experiment in month 4 to measure retention before tooling? [Decide by month 4. Owner: founder.]
9. Leg-track computing: rent GPU time (about USD 150, estimate) or buy one workstation. [Decide by week 1 (simulation starts in week 2). Owner: founder.]
10. First markets and the counsel budget: EU first as brief 05 advises, or a US developer batch first. [Decide by month 4. Owner: founder.]
11. Navigation: fund the month-4 costed plan for room-to-room navigation, or sell the first batch as a one-surface robot. [Decide by month 4. Owner: founder.]
12. Head revision later: keep the fixed bill for good, or plan a moving bill once barge-in is proven. [Decide by month 6 (after barge-in is proven). Owner: founder.]
13. Keel connector pin layout (keel_interface.connector_layout): approve it after a real Micro-Fit 3.0 housing and header are checked against the 3.0 mm pitch. [Decide by week 3 (before the keel plates are cut in week 4). Owner: founder.]
14. Neck and head moves in normal use (safety_limits.neck_head_keepout): accept neck, head and tail targets in every build inside the CAD-checked envelope (a declared loosening of revision A's development-only rule), or keep revision A's rule. [Decide by week 2 (the neck rig). Owner: founder.]
15. Skills at launch: the six in brain.skills, or twelve with the persona package's set. [Decide by week 10 (before the robot lives in the founder's home). Owner: founder.]
16. Identity memory (realtime_controller.identity_chip_layout_proposed): approve the byte layout into the keel interface, and fix the format of the pack and calibration records from byte 20. [Decide by week 6 (the identity chip is fitted). Owner: founder.]
17. Security-update reserve: keep USD 90 a unit (USD 1.50 a month over five years) or raise it to USD 180 (USD 3 a month, the top of brief 05's range; contribution falls by USD 90 a unit). [Decide by month 4 (before launch pricing). Owner: founder.]
18. Counsel and trademark-search budget for weeks 1 to 10 (the name check in week 1, the design-rights review in week 10), separate from the month-4 market choice in decision 10. [Decide by week 1. Owner: founder.]
19. Revision C keel bolt pattern (keel_interface.mechanical.bolt_pattern_mm, a hard limit): approve moving the two front screws inboard to (+40, +/-8) so all four can be driven from below; Wade prototype parts must be drilled on the new pattern. [Decide by week 3 (before the keel plates are cut in week 4). Owner: founder, with the lead.]
20. Revision C driving limits: accept 0.15 m/s forward (0.18 with the floor confirmed), 50 deg/s turning on the spot, arcs at 30 deg/s, reverse only back along the path just driven, and no driving in the tall pose, all of which the simulated desk-edge margins need with the assumed sensor beam; the week-7 bench may allow faster figures. [Decide by week 6 (first glide). Owner: founder.]
21. Revision C side cliff sensors on outriggers: accept a robot 204 mm wide over the brackets (176 mm shell), USD 16 more in the prototype and about 9 g (two sensors 2 g, outriggers about 4.4 g, leads 2 g), or keep 176 mm and accept that edges met nearly parallel are not covered. [Decide by week 6 (fenders and sensors are fitted). Owner: founder.]
22. Revision C speaker: accept a 36 mm driver (was 40 mm; somewhat less loudness and bass) so the head pitch joint keeps room for its -30 to +35 degree travel (commanded head pitch is still held to -28 to +29 degrees, decision 26), or keep 40 mm and narrow head pitch to about -20/+22 degrees (seven expressions change). [Decide by week 3 (head v1). Owner: founder, with the audio owner.]
23. Week-12 desk-edge film: the robot backs away by itself only along ground it has just driven; backing off after being set down with its nose already over an edge stays off until the week-7 bench passes. Accept filming it set down at or just short of the edge. [Decide by week 7. Owner: founder.]
24. Spine firmware signing: production spines accept only images signed with the company key, so owners cannot load their own safety-controller software (the owner-key promise in brain.no_brick then covers the Pi's software only); or an owner may enrol a key for the spine too. Default until decided: company key only for the spine, brain.no_brick text unchanged. [Decide before the production board. Owner: founder.]
25. Stop button sense contact: change it to normally closed so that a broken sense wire reads as 'pressed' (cost 0 to 2 USD a robot and up to about 2 g, to be quoted; CAD must check the 14 mm hole), or keep today's contact (the hardware cut is the same; only the software latch is lost if the wire breaks). Default: normally closed. [Decide before the spine carrier board. Owner: founder.]
26. Revision C head look-up limit: accept 29 degrees (the pitch and roll motors keep at least 0.61 mm apart in the 3D model; look up and the knock's head angle drop by 4 degrees) until the mechanical owner makes room, or keep 33 degrees with a 0.09 mm gap that the neck rig will probably find rubbing. Separately, the pitch motor's own hard stop at +35 degrees is a touch in the 3D model (0.00 mm; 0.44 mm at -30): commanded pitch never goes there, but whether the joint range becomes -30 to 31 or the parts move is the mechanical owner's call (safety_limits.neck_head_keepout.head_clearance.joint_end_stops). Default: 29 degrees. [Decide by week 2 (neck rig). Owner: founder, with the mechanical owner.]
27. Confirming outside actions: a spoken yes no longer counts for sends, deletes, shares, the deep model or the knock; the answer is a 1-second crown hold or the paired phone (unlocking a door or disarming the alarm: phone only). Accept, or allow a spoken yes for sends while the owner is unlocked? [Decide by week 8 (before household trials). Owner: founder.]
28. Guests and house controls: lights, heating, music and blinds for guests only after the owner says yes at set-up (off until answered); locks, alarms, garage, gates and cameras never. Accept, or turn guest comfort controls on by default? [Decide by week 8. Owner: founder.]
29. Retention: journal 90 days, forgotten notes restorable 7 days, audit log 30 days; the owner may shorten or lengthen them within limits (undo never under 7 days). Accept, or keep the brain's current 365 / 30 / 90? [Decide by week 8. Owner: founder.]
30. Developer switch: removed from product mode (developers use owner mode). Accept, or bring it back as a separate Unix user without the API key? [Decide by week 10. Owner: founder.]
31. Guest memory: guests may leave a message and say 'forget me', nothing else. Accept, or let guests keep and recall their own notes under the name they give? [Decide by week 10. Owner: founder.]
32. Remote camera: allowed only by a crown hold at the robot, per session; never in advance (so no 'check on the house while everyone is out'). Accept, or allow a standing owner permission for an empty house? [Decide by week 10. Owner: founder.]
33. Local page certificate: a per-device certificate made by the robot, with a browser warning at pairing and the fingerprint compared on the eye (no dependency on us; browser behaviour not yet tried), or a certificate under our own domain (no warning, needs our server). [Decide by month 4. Owner: founder.]
34. Desk rating: the robot is rated for desks with a square edge and a top it grips (tyre friction 0.3 or more) (safety_limits.cliff.desk_assumptions). On a 2 mm bevel the forward stop ends 14.26 mm from where the flat top ends (rule 15) and driving slower does not cure it; on a very slippery top a steady 5 N sideways push can slide a parked robot off. Accept this rating and say it in the user guide, or fund a design change (wider sensor spacing or slower caps re-derived for bevelled edges) after the week-7 edge bench, which adds a 3 mm bevelled or rounded edge. Default: the rating as written. [Decide by week 7 (edge bench). Owner: founder.]
35. Knock bench gate: the knock stays switched off until the bill tip's stiffness is measured on the week-7 bench and the measured impact is at most 12 N and the held force at most 8 N (safety_limits.knock.bench_gate). In simulation at the knock pose (H2 28) the estimated tip gives 7.74 N held and 8.39 N impact; a tip 3 times stiffer 9.16 N and 10 times stiffer 14.81 N impact (over the limit). Accept the gate (the knock may arrive a few weeks after the other moves), or ship without the knock. Default: the gate. [Decide by week 7 (tip bench). Owner: founder.]
36. Pose change from tall at an edge: with the wheels held, going from tall to sitting still moves the tail contact 6.04 mm toward an edge behind, because the body changes shape; a robot parked 15 mm from an edge ends 8.94 mm from it on a level desk and 7.84 mm on a desk sloping 6.9 degrees toward the edge (on the desk; the stern sensors then see the edge and the parked-trip rule applies). Accept, or have the spine refuse TALL whenever a stern sensor is near an edge (needs a rule and a bench test). Default: accept. [Decide by week 7 (edge bench). Owner: founder, with the lead.]
37. Parked robot at an edge: when an edge sensor trips while the robot stands still, the spine holds the wheels and refuses to drive toward that edge; only a standing robot moves away by itself (seated or tall it waits for the brain), and the hub motors cannot resist a sideways push (about 5 N for 1 s on a slippery desk can slide it off). Not simulated. Accept, or add a hardware brake or a seated-pose escape (new parts or new simulation). Default: accept, bench-tested in week 7. [Decide by week 7 (edge bench). Owner: founder, with the lead.]
38. Stop button while driving: the button opens MOTOR_ENABLE in hardware, so the hub motors lose power and the wheels coast; the spine cannot brake them (safety_limits.stop_button). Pressed while the robot drives toward a desk edge at up to 0.18 m/s it may roll further than the 18 mm the braked stop needs (coast-down not measured, not simulated). Accept the plain power cut (the person pressing is at the robot), or make the button brake first: the sense contact makes the spine brake at 2 m/s2 and a hardware delay (about 0.2 s; one timer part, not quoted) opens MOTOR_ENABLE after, or choose hub-motor drives that short-brake when unpowered (bench G0 checks). Default: the power cut as built, with the coast-down measured on bench G0. [Decide before the spine carrier board. Owner: founder, with the lead.]

## 18. Audit corrections (2026-12-01)

An independent audit recomputed every budget with `budgets.py`; its output is `budgets-report.txt`. The first issue failed 40 checks. What changed:

| # | Change | Why |
|---|---|---|
| 1 | Wade leg torque cap raised from 70% to 80% | After the 70% cap the knee had 2.43 times its static load at the sit voltage and 2.31 at the hard cap, under brief 02's 2.5 rule. Now 2.78 and 2.64. Cost: the capped knee can press about 63 N at the end of a link (was 55 N); gate GL6 reworded |
| 2 | Wade hip-pitch load recomputed from the parts table | 1.132 N-m on one hip, not 1.354: the mass above the hips is 2.185 kg with its centre 89.5 mm above the hip axis |
| 3 | Wade pelvis repacked | The 78 mm wide S pack was drawn between hip yaw servos that leave 51 mm; it now sits behind them and the pelvis frame and shroud are 18 mm longer. Hip yaw and hip roll servo boxes turned so their shafts lie on their joint axes; roll and pitch servos no longer share a volume |
| 4 | Wade height with the duck is 456 mm crest up | 442 mm was the crest-flat figure |
| 5 | Head repacked and lengthened from 104 to 120 mm | The speaker and its 60 cc chamber were drawn in the same volume as the neck entry, the wrist and the three head servos, in the half of the head the neck sweeps. The chamber is now a rear compartment and the grille is at the nape; the three head servos have their own places and their boxes follow their axes |
| 6 | Neck is 44 mm wide at the joints, not 34 | An STS3215 is 35 mm along its shaft before horn and idler |
| 7 | Cliff trigger made relative to the pose | A fixed 45 mm threshold would have tripped on a flat floor whenever the robot stood: the bow sensors read 48 mm standing and 70 mm in the tall pose. Now 20 mm beyond the expected distance for the pose |
| 8 | Stern skeg raked | Its rear lower corner had 2.7 mm of clearance standing and none in the tall pose. Stated stern clearance corrected from 8.6 to 7.6 mm |
| 9 | Runtime restated | Travel stops at the 15% reserve, so gliding is 2.4 h (was 2.5) and mixed use 4.3 h (was 4.6). Full charge about 3.1 h (was 2.6): the taper was missing |
| 10 | Keel fuse 7.5 A and core current stated honestly | The core can draw about 5.4 A for a moment, above the 5 A fuse and the stated 3 A limit |
| 11 | Stop button opens every core actuator rail | It left the two neck servos, the strongest actuators in the duck, under firmware control only |
| 12 | Side-tip angles 25.5 degrees standing and 22.3 sitting | 27.9 and 23.5 could not be reproduced from the geometry |
| 13 | Torso and hull boxes corrected | Power board and fan, and computer and spine controller, shared volumes; the battery bay box passed through the hull side |
| 14 | Prototype bill of materials | Exhaust fan and three microswitches were missing: total USD 1,360.84, first-robot budget USD 1,565 |
| 15 | Knock force | 3 N ignored the weight of the neck; the bound is about 8 N |
| 16 | Wording against Anthropic's terms | Optional plan described as usage through our gateway, not a resold key, and added to the written question; founder-plan use limited to the founder; note on guests and minors; credential statement corrected for the root-owned updater |
| 17 | Production estimate | Tail wheel, fan, switches, light strips, touch controller and magnet had no line: materials USD 575 (was 569), ex-works 642, contribution USD 464 at the middle landed cost (was 471), 2.61 times materials |
| 18 | Prototype pack and hold-up capacitors | Nothing is soldered or welded to a cell, so the build stays within hand tools; hold-up capacitors specified as a low-resistance type |

Still open after the audit:

- STS3250 torque, rating and supply range (brief 02 lists 6-12 V; a full 3S pack is 12.6 V): bench gate before the legs are drawn
- Hub motor data: bench gate G0
- Head packaging is checked in the revision C CAD (cad/check.py head sweep over H1 -150..150, H2 -30..35, H3 -20..20; cad/margin.py; cad/keepout.py for the neck and head envelope; the real-gap map in safety_limits.neck_head_keepout.head_clearance); the rear-firing speaker (61.4 cc net chamber) still needs the week-3 and week-4 gates; the chest audio module remains the fallback. Revision C adds a real-gap map inside the head (Manifold.min_gap, brain-side poses lane): the CAD contact rule (over 0.5 mm3 and 0.1 mm deep) passed the pitch and roll motor cases while they overlapped 0.3 mm at +41 degrees, so the head pitch band is set by the measured gap, not by the contact rule
- Wade is 140 g over brief 02 guidance for hobby-servo walking and its rear tip margin on both feet is 10.7 degrees
- Resolved in revision B: the floor-confirmed cap is 0.25 m/s, from which the cliff sensors alone still stop with at least 10 mm (simulated worst case); 0.35 m/s would need a longer bow sensor lead; revision C lowers it to 0.18 m/s (forward cap 0.15) after the 25 deg cone was assumed (DYN.md D-2)
- The longer Wade pelvis frame and shroud are not yet in the mass table: about 12 g, inside the 196 g contingency, to be settled at weigh-in gate GL2

## What could not be verified

- The hub motor: every figure (torque, speed, supply range, mass, protocol, price) is from memory. Gate G0.
- The STS3250: every figure, including whether it accepts a full 12.6 V pack. The STS3215's rated torque, speed and Western prices. The 14-way connector's current rating.
- Every hardware price, the 2026 Raspberry Pi prices in particular (brief 03).
- Cloud speech latencies and prices; Claude first-token times; the monthly cost model's token counts (briefs 03 and 04).
- Whether Anthropic accepts owner mode as designed, whether a voice front end may drive a customer-signed-in Claude Code, and whether account skills sync to a terminal session (the briefs disagree).
- Arabic support and quality in the speech engines named; trademark availability of all five names.
- All masses, power, runtime, noise, edge-climbing and stability figures are calculations for a robot that does not exist yet. The mule, the week-5 weigh-in, gate G1 and the week-12 sheet replace them with measurements.

