# MASTER_SPEC.md changes for revision C (text lane)

MASTER_SPEC.md is generated, so it is never edited by hand. Revision B made it with rev-b/tools/make_master.py.
This lane adds rev-c/tools/make_master_c.py, which does three things in order:

1. **Step 1, the revision B generator unchanged.** It runs rev-b/tools/make_master.py on MASTER_SPEC.revA.md with the revision C spec.json. Check: `python3 rev-c/tools/make_master_c.py --selftest` rebuilds revision B from rev-b/spec.json and gives a file IDENTICAL to MASTER_SPEC.md (169454 characters).
2. **Step 2, sections rebuilt from spec.json** so they cannot drift again:
   - the 7.2 block diagram, from electronics.block_diagram (it lacked the charger power-good line and wheel-load bit 3);
   - the 'Still open after the audit' list, from audit.still_open;
   - section 17 open decisions, numbered, with their decide-by dates and owners, from open_decisions (now 18);
   - the sitting side-tip basis sentence, which now quotes stability.side_tip_basis (so the P8 change reaches the prose).
3. **Step 3, 21 exact text edits** from proposals/master_spec_edits.json. Each edit gives old text, new text and how many times old must occur. If the count is wrong the tool stops and writes nothing. Where an edit mirrors a spec string, the text was taken from the spec by tools, not typed.

## How to build

```
cd design
python3 rev-c/tools/apply_patch.py spec.json rev-c/proposals/mech.patch.json spec.json   # mechanical lane first
python3 rev-c/tools/apply_patch.py spec.json rev-c/proposals/text.patch.json spec.json   # then this lane
python3 rev-c/tools/make_master_c.py spec.json MASTER_SPEC.md rev-c/proposals/master_spec_edits.json
python3 budgets.py
```

Tested: text patch alone, and mechanical then text. Both build; budgets.py PASS with the text patch alone (3 WARN, the same three as revision B).

## Still to do by the editor (other lanes' prose)

- The mechanical lane's MECH.md lists prose its patch does not change (keel bolt table, boost board, speaker driver, mic board, fan, keep-out sentence). Add those as further edits in this same file format, after the mechanical patch is accepted.
- landmarks[10].note still says 'about 114 across the eyes'; P10 changes the head width. Mechanical lane.
- A 'Revision C' summary block like the revision B one: the integrator writes it once all lanes are decided.

## The 21 edits

### Edit 1 (this lane: stale revision A heights in the side-view sketch (300/286 -> 309/290))

Old (must occur 1 time):

```
300 |                    /  crest (up)
286 |             .-----'
```

New:

```
309 |                    /  crest (up)
290 |             .-----'
```

### Edit 2 (P19 (F10 item 2))

Old (must occur 1 time):

```
It moves the camera blade with a cam
```

New:

```
It pulls the camera shutter slide with a wire from a cam
```

### Edit 3 (P19 (F10 item 2))

Old (must occur 1 time):

```
The shutter blade shows Saffron in the camera window when shut
```

New:

```
The shutter slide shows Saffron in the camera window when shut
```

### Edit 4 (docs SPEC_ISSUES 19)

Old (must occur 1 time):

```
2 mm rim with a 12 degree ramp
```

New:

```
2 mm rim with a 16 degree ramp
```

### Edit 5 (drawings SPEC_ISSUES B1)

Old (must occur 1 time):

```
 disc 24 mm across and a concentric ring from 20 to 44 mm radius, both raised 3 mm on a boss
```

New:

```
 disc 24 mm across and a concentric ring from 20 to 44 mm radius, both standing 3 mm proud of the flat top (no boss; see dock.profile)
```

### Edit 6 (drawings SPEC_ISSUES B5)

Old (must occur 1 time):

```
The fixed bill hides the camera's central view more than about 20 degrees below its axis, so the last half metre is done with the head turned to one side (proven or not at gate G1)
```

New:

```
The fixed bill hides the camera's central view more than about 12 degrees below its axis (budgets.py: the bill tip sits 12 degrees below the camera axis), so the last half metre is done with the head turned to one side (proven or not at gate G1)
```

### Edit 7 (docs SPEC_ISSUES 18; P19)

Old (must occur 1 time):

```
the blade closes and the camera light dies
```

New:

```
the shutter slide closes over the camera and the camera light dies
```

### Edit 8 (docs SPEC_ISSUES 18; P19)

Old (must occur 1 time):

```
Crest lever kit: two slide switches, three LEDs, detent, shutter blade
```

New:

```
Crest lever kit: two slide switches, three LEDs, detent, shutter slide
```

### Edit 9 (docs SPEC_ISSUES 15; P19)

Old (must occur 1 time):

```
A fall from a desk: 18.7 J from 0.75 m
```

New:

```
A fall from a desk: 18.4 J from 0.75 m
```

### Edit 10 (docs SPEC_ISSUES 17)

Old (must occur 1 time):

```
Brief 03 says to keep speaker and microphones in one rigid part and the judges rated head microphones best. A bill that moved with every syllable changed the echo path and ran a servo beside the microphones during barge-in. The chest module is the named fallback. The chamber sits in the rear of a head lengthened to 120 mm, because the neck sweeps the lower half of the head (audit correction)
```

New:

```
Brief 03 says to keep speaker and microphones in one rigid part and the judges rated head microphones best. A bill that moved with every syllable changed the echo path and ran a servo beside the microphones during barge-in. The chest module is the named fallback. The chamber sits in the rear of a head lengthened to 120 mm (130 mm since revision B), because the neck sweeps the lower half of the head (audit correction)
```

### Edit 11 (cad SPEC_ISSUES B5)

Old (must occur 1 time):

```
With the real duck fitted the legged robot is 2.66 kg, not 1.90 kg
```

New:

```
With the real duck fitted the legged robot is 2.66 kg (2.64 kg since revision B), not 1.90 kg
```

### Edit 12 (docs SPEC_ISSUES 13)

Old (must occur 1 time):

```
waddle and bank (deferred) |
```

New:

```
waddle and bank (deferred: no message in protocol 1.0 or 2.0) |
```

### Edit 13 (cad SPEC_ISSUES B2; drawings B2; docs 23)

Old (must occur 1 time):

```
(crest flat: 446 / 392; the Wade envelope was not rebuilt in revision B)
```

New:

```
(crest flat: 446 / 392; the walking-carriage figures are unconfirmed revision A estimates: the walking neck pose is not named yet)
```

### Edit 14 (this lane: MASTER missed revision B's fail-closed sentence (brain SPEC_ISSUES B23))

Old (must occur 1 time):

```
It applies house rules such as quiet hours. Manners, not safety.

```

New:

```
It applies house rules such as quiet hours. Manners, not safety. Until the agent SDK offers the block-on-failure option (brief 04: version 0.2.177 or later), the policy hook and can_use_tool deny on any error themselves (fail closed).

```

### Edit 15 (this lane: MASTER missed revision B's AF13b sentence (persona A7))

Old (must occur 1 time):

```
house messenger, wind-down.

```

New:

```
house messenger, wind-down. Six more may ship as small built-in skills if the persona package's set is adopted (low-battery pad, show-and-tell, guest welcome, quiet hours, read message, teach a place); the founder decides.

```

### Edit 16 (this lane: MASTER missed revision B's AF13 precedence in the film list (docs 2))

Old (must occur 1 time):

```
squatting the true one-leg load with its temperature trace.

```

New:

```
squatting the true one-leg load with its temperature trace. Internal only until the founder decides open decision 1 (legs are not mentioned in public until gate GL5).

```

### Edit 17 (P20 (F6))

Old (must occur 1 time):

```
Security updates for at least five years are reserved at USD 90 a unit (brief 05: USD 1-3 a month)
```

New:

```
Security updates for at least five years are reserved at USD 90 a unit, which covers USD 1.50 a month over five years (brief 05 gives USD 1-3 a month; open decision 17)
```

### Edit 18 (cad SPEC_ISSUES B3; drawings SPEC_ISSUES B7)

Old (must occur 1 time):

```
| Swept circle when turning on the spot (about the axle midpoint) | 380 |

```

New:

```
| Swept circle when turning on the spot (about the axle midpoint) | 380 |

The heights above are for the neutral neck. Some named poses are taller (look_down tips the head forward and lifts the crest at the back). Anything that uses the height as a clearance (dock, shelf, carry case, doorway sensor) uses the tallest named pose, measured in the CAD (cad/expressive.py) for each revision, on Glide and on Wade.

```

### Edit 19 (protocol SPEC_ISSUES B-2; firmware B-4)

Old (must occur 1 time):

```
| Step for emergency stops; ramp over 0.2 s for planned stops |
```

New:

```
| Step for emergency stops; ramp over 0.2 s for planned stops. Emergency stop (2.0 m/s2 from the first tick): every reflex that stops the wheels (protocol 2.0 section 13.2, for example cliff, no floor, tilt, slope), every fault, STOP, the stop button and a lost brain link. Planned stop (brake rate ramped up over 0.2 s): HALT, intent expiry, lease expiry. Planned slowing (0.6 m/s2): the end of a move and the travel cap. Losing floor confirmation above 0.20 m/s is not a stop: the speed comes down to 0.20 m/s at the brake rate and the motion carries on. The brake rule's five named emergency causes are examples, not the whole list |
```

### Edit 20 (protocol SPEC_ISSUES B-5, B-6; firmware B-5)

Old (must occur 1 time):

```
The day-one rating stays 5 degrees | Stop, sit, refuse travel |
```

New:

```
The day-one rating stays 5 degrees. The slope is the torso's attitude error from the pitch commanded for the present pose (pitch error and roll combined, any direction), because the torso pitches with the pose. It fires after 0.5 s above 7 degrees and clears after 0.5 s below 6 degrees. While it is set it blocks standing, travel and any hip raise, including development hip moves | Stop, sit, refuse travel |
```

### Edit 21 (integration SI-B1; firmware B-15)

Old (must occur 1 time):

```
(budget 1283 of 1500 ms) |
```

New:

```
(budget 1283 of 1500 ms). The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, 100 ms) plus sit_budget_ms.total (1283 ms) is 1383 ms, which must stay at or under the 1500 ms deadline (117 ms to spare) |
```

## Resulting change to MASTER_SPEC.md (text patch alone)

Made with `diff -u` of revision B against the rebuilt file (revB = official, revC = rebuilt).

```diff
--- revB/MASTER_SPEC.md	2026-12-03 17:28:14.895253905 +0000
+++ MASTER_SPEC.md	2026-12-04 03:46:15.999482342 +0000
@@ -98,6 +98,8 @@
 | Wheelbase standing / track | 160 / 144 |
 | Swept circle when turning on the spot (about the axle midpoint) | 380 |
 
+The heights above are for the neutral neck. Some named poses are taller (look_down tips the head forward and lifts the crest at the back). Anything that uses the height as a clearance (dock, shelf, carry case, doorway sensor) uses the tallest named pose, measured in the CAD (cad/expressive.py) for each revision, on Glide and on Wade.
+
 ### 3.3 Body parts: where they are and how big
 
 Sitting pose, mm.
@@ -169,7 +171,7 @@
 | Item | Position (x, y, z) | Note |
 |---|---|---|
 | Crest privacy lever | (6, 0, 287) | Rear of the crown, three detents, hand-operated only |
-| Camera window and shutter blade | (89, 0, 255) | 10 mm aperture on the brow; behind it a 1 mm shutter slide, pulled open by a steel wire in a PTFE sleeve from the crest cam and closed by a spring, so a broken wire leaves the camera covered; shows saffron when shut |
+| Camera window and shutter slide | (89, 0, 255) | 10 mm aperture on the brow; behind it a 1 mm shutter slide, pulled open by a steel wire in a PTFE sleeve from the crest cam and closed by a spring, so a broken wire leaves the camera covered; shows saffron when shut |
 | Speaker grille | (-35, 0, 242) | 30 mm perforated patch at the nape, at the back of the head |
 | Stop button | (-55, 0, 129) | 14 mm, saffron, on the back ahead of the tail root, clear of the tail servo below; hardware cut |
 | Power switch | (-88, 12, 76) | Stern, under the tail |
@@ -185,7 +187,7 @@
 
 ### 3.7 The crest is the privacy control
 
-One lever, three detents, set by hand. It moves the camera blade with a cam and opens two switches in the supply rails. Each white LED is wired to the rail it reports, and the amber LED sits on the off throw of the microphone switch, so software cannot fake any of them. The controller can read the lever and cannot move it. The state is readable in silhouette from across the room and from behind. Camera on with microphones off is left out on purpose.
+One lever, three detents, set by hand. It pulls the camera shutter slide with a wire from a cam and opens two switches in the supply rails. Each white LED is wired to the rail it reports, and the amber LED sits on the off throw of the microphone switch, so software cannot fake any of them. The controller can read the lever and cannot move it. The state is readable in silhouette from across the room and from behind. Camera on with microphones off is left out on purpose.
 
 | Crest | Camera | Microphones | Hard-wired indicators |
 |---|---|---|---|
@@ -199,8 +201,8 @@
 
 ```
  z
-300 |                    /  crest (up)
-286 |             .-----'------------.
+309 |                    /  crest (up)
+290 |             .-----'------------.
     |           /       o o  mics     \      camera
 251 |          | [spkr]        (O) eye  '-.________
 238 | grille ->| [spkr]  H2 +             |  bill   )   fixed, soft tip
@@ -239,7 +241,7 @@
 
 - **Body and head:** Limestone, matte, with a fine mineral texture. Prototype: PETG prints, filled, primed and sprayed. Founders' batch: dyed and smoothed MJF nylon (brief 05: USD 3-15 a part from Chinese bureaus, estimate) with a flame-rated liner around the battery and an electronics tray in flame-rated material, because that nylon is not flame-rated. Tooled product: PC/ABS rated UL 94 V-0 around battery and electronics.
 - **Hull band, fenders, skeg:** Basalt, satin. It reads as the shadow under a floating bird and hides scuffs. Tyres and pads in Soot.
-- **Bill, crest, stop button:** Saffron, the only saturated colour. It marks the parts that tell you something or that you may touch. The shutter blade shows Saffron in the camera window when shut.
+- **Bill, crest, stop button:** Saffron, the only saturated colour. It marks the parts that tell you something or that you may touch. The shutter slide shows Saffron in the camera window when shut.
 - **Neck:** an Oat knit sleeve over the two rigid links with a foam spacer at the elbow. It reads as a living neck, closes the joint gaps, damps servo sound, unzips for service and is washable.
 - **Eyes:** gloss black domes over round AMOLED panels, rendered as bird eyes (dark iris, thin Amber ring, moving highlight), never red and never human.
 - **Light:** the speculum strips on the wings (named after the coloured wing patch real ducks carry) are Teal by default, Violet only for remote sessions, Signal amber for warnings.
@@ -323,7 +325,7 @@
 | Lower neck link | 62.6 pivot to pivot | 85 | Structure with clutch K1; N2 servo at its top |
 | Upper neck link | 57.4 pivot to pivot | 66 | Structure with clutch K2, wrist bracket, H1 and H2 servos |
 | Sleeve and trunk cable | spans both links | 32 | Knit sleeve, foam spacer, eight-conductor trunk |
-| Head | 120 x 98 x 84, plus 40 bill | 267 | Shell, fixed bill, speaker and chamber, two eye modules, microphone board, camera, hub, crest lever, H3 servo |
+| Head | 130 x 98 x 88, plus 40 bill | 267 | Shell, fixed bill, speaker and chamber, two eye modules, microphone board, camera, hub, crest lever, H3 servo |
 | Glide chassis | 170 x 132 x 38 hull band | 676 | Tub, fenders, keel plate, two hip servos, battery and bay, boost stage, board, sensors, contacts, pads, skeg |
 | Swing arm (2) | 48 pivot to wheel axis | 20 | Each; printed arm with outboard bearing |
 | Drive wheel (2) | 72 diameter x 30 | 260 | Each; hub motor with tyre (mass unverified) |
@@ -362,7 +364,7 @@
 | keel_plate_core | core | Structural half of the keel interface: four tapped M4 holes and two dowel holes | 6061 aluminium, 4 mm, lightened | 96 x 64 x 4 | (0, 0, 46) | 48 |
 | keel_connector_core | core | 14-way keel connector, core half | Molex Micro-Fit 3.0 class (rating from memory, unverified) | 24 x 12 x 10 | (0, 26, 49) | 8 |
 | compute_pi5 | core | Brain: Raspberry Pi 5 8 GB with active cooler and 64 GB card | PCB | 85 x 56 x 22 | (-30, 0, 66) | 75 |
-| power_board | core | Charger, three 5 V buck converters, input e-fuse, small-servo rail switch, battery monitor | Protoboard with modules (product: main board) | 80 x 50 x 15 | (-16.5, 0, 96) | 45 |
+| power_board | core | Charger, three 5 V buck converters, Pi-branch e-fuse, small-servo rail switch, battery monitor | Protoboard with modules (product: main board) | 80 x 50 x 15 | (-16.5, 0, 96) | 45 |
 | spine_controller_imu | core | Realtime safety and motion controller (RP2350) with bus buffers, plus BNO085 IMU | Pico 2 on carrier | 55 x 30 x 12 | (44, 0, 60) | 22 |
 | servo_N1_neck_base | core | Neck base pitch actuator standing inside the collar with its shaft at the collar, along y | Feetech STS3215 12 V | 25 x 35 x 45 | (38, 0, 100.5) | 55 |
 | servo_T1_tail | core | Tail wag actuator | Dynamixel XL330-M288-T | 20 x 34 x 26 | (-70, 0, 112) | 18 |
@@ -461,7 +463,7 @@
 
 - Stand pose: body pitched 7 degrees chest-up about the tail wheel (12.76 degrees in the tall pose at hip 33); the collar rises 16.1 mm (28.3 mm tall). Ground clearance standing: 7.6 mm at the stern of the hull (the skeg behind it is raked; its measured clearance in each pose is in the parts table entry for stern_skeg), 18.3 mm amidships, 18.2 mm under the pads. Sitting, the belly is 6 mm off the surface and the pads carry 76% of the weight
 - Braking: raised slowly, the robot would pitch at 5.98 m/s2 (closed form; 5.63 simulated), a margin of 2.99 times over the 2.0 m/s2 brake. Applied as a step, as every emergency stop is, the compliant hips and neck overshoot and the tail wheel lifts at 4.75 m/s2 in the worst simulated case (tall pose; 5.0 standing at design and hard-cap mass): the stated margin is **2.38 times** (rule: at least 2). Planned stops ramp the brake rate over 0.2 s; emergency stops use the step
-- Side tip, static: 26.0 degrees standing, 22.7 degrees sitting on the pads (then a wheel or the hull edge takes over), 23.3 degrees in the tall pose. Support is taken at the contact centres with the tail wheel as a point, the conservative reading
+- Side tip, static: 26.0 degrees standing, 22.7 degrees sitting on the pads (then a wheel or the hull edge takes over), 23.3 degrees in the tall pose. Support: Support taken at the contact centres (pad centres, tyre centres, tail wheel as a point): the conservative reading
 - Slopes (factor of 2 at floor friction 0.5 and above; 12 degrees at friction 0.4 and 10 at 0.3, so 1.7 and 1.4 times the rule; simulated only): on a simulated tilt table the first failure is not a tip but a slide: with floor friction 0.5 the uphill tyre unloads and slides and the robot yaws downhill about the omni tail wheel from 14.0 degrees (tall pose, side slope). The spine stops and sits above **7 degrees** held for 0.5 s (a factor of 2); the day-one rating stays 5 degrees
 - Kinetic energy: 0.05 J at 0.20 m/s, 0.078 J at the 0.25 m/s top speed (0.153 J at revision A's 0.35 m/s). A fall from a 0.75 m desk would be 18.4 J, which is why the edge programme in week 7 exists
 - Stopping distance with the worst-case 45 ms from edge to brake (revision A used 20 ms): 19 mm from 0.20 m/s; 26.9 mm from 0.25 m/s; 2.9 mm from 0.05 m/s in reverse (revision A's 0.35 m/s: 46.4 mm; 0.10 m/s reverse: 7 mm)
@@ -518,12 +520,12 @@
 
 ### 6.10 The pad
 
-- Any-heading contact pad for desk or floor: 260 mm across, 9 mm high at the centre, 2 mm rim with a 12 degree ramp, 320 g with a non-slip base
-- Contacts on the pad: centre disc 24 mm across and a concentric ring from 20 to 44 mm radius, both raised 3 mm on a boss. On the robot: two sprung leaf contacts on the belly at (-4, 0) and (-36, 0), 32 mm apart. Any heading; position tolerance about 10 mm
+- Any-heading contact pad for desk or floor: 260 mm across, 9 mm high at the centre, 2 mm rim with a 16 degree ramp, 320 g with a non-slip base
+- Contacts on the pad: centre disc 24 mm across and a concentric ring from 20 to 44 mm radius, both standing 3 mm proud of the flat top (no boss; see dock.profile). On the robot: two sprung leaf contacts on the belly at (-4, 0) and (-36, 0), 32 mm apart. Any heading; position tolerance about 10 mm
 - Wheel groove: radius 96 mm, 16 mm wide, 2 mm deep. All three wheels sit at 96 mm from the dock point, so the standing robot settles into the groove and is centred before it sits. Unproven; tested at gate G1 (drive wheels at 96.3 mm, tail wheel at 96 mm from the dock point (-4, 0))
 - Contacts are dead until a Hall sensor in the pad sees the belly magnet and a 1 mA identity check passes; then an e-fuse limits current to 3 A
 - 15 V from a USB-C power-delivery trigger and a third-party certified 45 W adapter; no mains voltage in our product
-- A clip-on upright reed marker for finding from up to 1.5 m, four small markers on the pad top for the last 0.5 m; line of sight only on day one. The fixed bill hides the camera's central view more than about 20 degrees below its axis, so the last half metre is done with the head turned to one side (proven or not at gate G1)
+- A clip-on upright reed marker for finding from up to 1.5 m, four small markers on the pad top for the last 0.5 m; line of sight only on day one. The fixed bill hides the camera's central view more than about 12 degrees below its axis (budgets.py: the bill tip sits 12 degrees below the camera axis), so the last half metre is done with the head turned to one side (proven or not at gate G1)
 - Drive on standing, settle in the groove, sit; the belly contacts meet disc and ring. Seated on the pad the body does not turn; the head turns to whoever speaks
 - The Wade rump rest carries the same two contacts at the same 32 mm pitch, so the same pad charges it; self-docking on legs is deferred
 - Fallback: if the groove does not centre reliably: camera-only alignment and a 30 mm centre disc with a 16-48 mm ring
@@ -544,9 +546,9 @@
 ### 7.2 Block diagram
 
 ```
-PAD (15 V; dead until magnet and identity check) -> belly contacts -> DOCK_IN (keel pin 5) -> CHARGER (core) <- USB-C port (stern)
+PAD (15 V; dead until magnet and identity check) -> belly contacts -> DOCK_IN (keel pin 5) -> CHARGER (core) <- USB-C port (stern); charger power-good line -> spine GPIO 7 (DOCK_POWER)
 CHARGER <-> VBAT (keel pins 1-2) <-> L PACK 3S1P 54 Wh (Glide; 7.5 A fuse toward the core; thermistor on pin 14)
-VBAT -> input e-fuse -> 5V1_PI converter -> Raspberry Pi 5
+VBAT -> Pi-branch e-fuse -> 5V1_PI converter -> Raspberry Pi 5 (the e-fuse guards the Pi branch only)
 VBAT -> 5V_LOGIC converter -> head hub, XVF3800 board (through the crest switch), camera (through the crest switch), amplifier, eyes, sensors, LEDs
 VBAT -> 5V_SERVO converter -> spine-controlled switch, in series with the stop button -> H1, H2, H3, T1 (Dynamixel bus B)
 VBAT -> spine-controlled switch, in series with the stop button -> N1, N2 (Feetech bus A)
@@ -554,7 +556,7 @@
 L PACK -> same rail switch -> 18 V boost -> hub motors DL, DR (serial through keel pins 7-8)
 Raspberry Pi 5 --USB--> spine (RP2350), plus one hardware brain-alive line
 Raspberry Pi 5 --USB through the neck trunk--> head hub -> XVF3800 board, camera, left eye, right eye
-spine --I2C--> inertial sensor, depth sensor, battery monitor, touch controller; --keel I2C--> identity memory, cliff sensors (multiplexer), GPIO expander (bumpers, hatch)
+spine --I2C--> inertial sensor, depth sensor, battery monitor, touch controller; --keel I2C--> identity memory, cliff sensors (multiplexer), GPIO expander (bumpers, hatch; bit 3 reserved)
 spine --MOTOR_ENABLE, in series with the stop button--> undercarriage rail switch
 XVF3800 output -> amplifier -> speaker; left eye controller -> filtered PWM chimes -> amplifier
 ```
@@ -669,7 +671,7 @@
 | Glide at 0.20 m/s, and 0.25 m/s where the depth sensor confirms 300 mm of floor; reverse at 0.05 m/s; turn on the spot at up to 65 deg/s | Thresholds above 10 mm, deep-pile carpet (asks to be carried); stairs never |
 | Desks, tables, wood, tile, laminate, low-pile rugs up to about 8 mm pile; 5 degree slopes (stops and sits above 7) | Glass and glossy black surfaces where the cliff sensors see no floor (it refuses to travel, which is the safe failure) |
 | Cables up to about 6 mm, square edges up to 6 mm, rounded thresholds up to 8 mm (estimates, measured at gate G1) | Room-to-room navigation, mapping and finding the pad from another room. A costed navigation plan is a month-4 deliverable, not part of the twelve weeks |
-| Edge stop on desks and at stair heads, forward, reversing and turning; bump stop; pick-up and held detection | Moving bill, a robot-triggered crest drop, waddle and bank (deferred) |
+| Edge stop on desks and at stair heads, forward, reversing and turning; bump stop; pick-up and held detection | Moving bill, a robot-triggered crest drop, waddle and bank (deferred: no message in protocol 1.0 or 2.0) |
 | Come to a voice from up to 2 m; go to a place marker; return to the pad from up to 1.5 m in line of sight |  |
 | Steady gaze (orientation) while driving and while carried; knock, dabble, preen, tuck to sleep |  |
 
@@ -680,7 +682,7 @@
 ### 8.3 What the founder can show on video at week 12
 
 - Shown on the real robot: a finished-looking duck that sits, stands, glides, refuses a desk edge, docks itself, holds its gaze while carried, knocks, and talks through Claude in both modes, plus the six demonstrations.
-- Shown for the legs: the Wade legs walking in simulation with the real duck's weighed mass on top, and one physical leg on the test rig squatting the true one-leg load with its temperature trace.
+- Shown for the legs: the Wade legs walking in simulation with the real duck's weighed mass on top, and one physical leg on the test rig squatting the true one-leg load with its temperature trace. Internal only until the founder decides open decision 1 (legs are not mentioned in public until gate GL5).
 - Not shown, because it will not exist yet: the physical robot walking on legs. First free steps on hardware are estimated for weeks 18 to 22, robust flat-floor walking for months 6 to 9 and living-room grade for months 12 to 18 (brief 02's estimates for an original body on the open toolchain).
 
 ## 9. The leg undercarriage: Wade
@@ -700,7 +702,7 @@
 | Foot length x width | 92 x 56 |
 | Ankle to toe / ankle to heel | 56 / 36 |
 | Ready stance: hip axis z / knee (x, z) / ankle (x, z) | 141 / (32, 84) / (0, 28) |
-| Height with the duck, crest up: ready stance / walking carriage (neck lowered) | 465 / 406 (crest flat: 446 / 392; the Wade envelope was not rebuilt in revision B) |
+| Height with the duck, crest up: ready stance / walking carriage (neck lowered) | 465 / 406 (crest flat: 446 / 392; the walking-carriage figures are unconfirmed revision A estimates: the walking neck pose is not named yet) |
 | Width / depth with the duck | 150 / 262 |
 
 Knees bend forward, which keeps the silhouette away from the backward-knee film droids. Thigh and shank are offset sideways so the knee cannot scissor, and knees and ankles wear flexible boots. Five joints per leg with no ankle roll is the layout every learned duck walk in the briefs uses; the sideways rocking it forces is the waddle.
@@ -892,7 +894,7 @@
 
 Three layers sit between Claude and a motor. Only the third is the safety system.
 
-1. Policy gate in mindd: a PreToolUse hook on every mcp__body__* call with on_failure="block" and a 2 s timeout (hooks otherwise fail open, brief 04). It applies house rules such as quiet hours. Manners, not safety.
+1. Policy gate in mindd: a PreToolUse hook on every mcp__body__* call with on_failure="block" and a 2 s timeout (hooks otherwise fail open, brief 04). It applies house rules such as quiet hours. Manners, not safety. Until the agent SDK offers the block-on-failure option (brief 04: version 0.2.177 or later), the policy hook and can_use_tool deny on any error themselves (fail closed).
 2. bodyd: validates arguments again, runs the kinematic dry run, refuses motion when held, when the stop is latched or on live charging contacts unless asked. It grants motion in 2 s leases that only its own local behaviours can renew; Claude cannot renew or hold one.
 3. The spine: independent of the model, of Linux and of the network. It accepts only intent frames with an expiry of at most 250 ms and enforces the limit table for the body it has identified. This is the safety system.
 
@@ -905,16 +907,16 @@
 | Torque | Neck STS3215 at 50% of stall; hips 60% standing and 25% retracting; XL330 at 0.6 A | Clamp; stall for 100 ms means limp |
 | Servo temperature | 55 C / 62 C / 68 C (3 C hysteresis); hub motors: Read the hub motors' temperature and fault flags if their bus reports them (unverified); thresholds set at gate G0 from the bench run. Until then the 1.0 m travel cap and the 20 s idle rule bound wheel duty | Slow (speed caps x 0.5) / sit and say so / cut that servo |
 | Wheel speed, acceleration, yaw | 0.2 m/s (0.25 m/s with 300 mm of floor confirmed by the depth sensor, see below); reverse 0.05 m/s; 0.6 m/s2; 65 deg/s | Clamp |
-| Floor confirmation | Speed above 0.20 m/s (up to 0.25 m/s) only while the last two depth frames, each under 100 ms old, show flat floor (every zone within 10 mm or 3% of the range expected for the current pose) out to at least 300 mm ahead of the drive-wheel contact. When the confirmation is lost the spine brakes to 0.20 m/s at the brake rate (2.0 m/s2), not the planned slowing rate | Drop to 0.2 m/s at the brake rate |
-| Braking | Every wheel deceleration the spine commands is capped at 2.0 m/s2, on every path including emergency stops, whatever torque the fitted motor can make (the listing figure, 0.85 N-m, could brake at about 5.6 m/s2 and pitch the robot onto its bow). Emergency stops (cliff, tilt, slope, stop button, brain lost) apply 2.0 m/s2 at once; planned stops ramp the brake rate up over 0.2 s. No new neck gesture starts during an emergency stop | Step for emergency stops; ramp over 0.2 s for planned stops |
+| Floor confirmation | Speed above 0.20 m/s (up to 0.25 m/s) only while the last two depth frames, each under 100 ms old, show flat floor (every zone within the smaller of 10 mm and 3% of the range expected for the current pose) out to at least 300 mm ahead of the drive-wheel contact. When the confirmation is lost the spine brakes to 0.20 m/s at the brake rate (2.0 m/s2), not the planned slowing rate | Drop to 0.2 m/s at the brake rate |
+| Braking | Every wheel deceleration the spine commands is capped at 2.0 m/s2, on every path including emergency stops, whatever torque the fitted motor can make (the listing figure, 0.85 N-m, could brake at about 5.6 m/s2 and pitch the robot onto its bow). Emergency stops (cliff, tilt, slope, stop button, brain lost) apply 2.0 m/s2 at once; planned stops ramp the brake rate up over 0.2 s. No new neck gesture starts during an emergency stop | Step for emergency stops; ramp over 0.2 s for planned stops. Emergency stop (2.0 m/s2 from the first tick): every reflex that stops the wheels (protocol 2.0 section 13.2, for example cliff, no floor, tilt, slope), every fault, STOP, the stop button and a lost brain link. Planned stop (brake rate ramped up over 0.2 s): HALT, intent expiry, lease expiry. Planned slowing (0.6 m/s2): the end of a move and the travel cap. Losing floor confirmation above 0.20 m/s is not a stop: the speed comes down to 0.20 m/s at the brake rate and the motion carries on. The brake rule's five named emergency causes are examples, not the whole list |
 | Travel per command | 1 m | Stop, wait |
 | Command expiry | Spine frames 250 ms; bodyd lease 2 s, renewable by bodyd local behaviours only | Stop |
 | Cliff | Any of the four sensors reads more than 20 mm beyond the floor distance expected for the current hip pose, or no reading, for 10 ms (two consecutive readings 10 ms apart) (expected on a flat floor: bow 24 mm seated, 48 standing, 68 tall; stern 24, 22, 20). Sampled every 10 ms, 5 ms latency, 20 ms reaction: 45 ms worst case from edge to brake | Brake at 2 m/s2, back off up to 20 mm, sit. A sensor that returns no floor (glass, glossy black) is treated as a cliff (reason NO_FLOOR): brake, back off, sit |
 | Tilt | More than 15 degrees off the commanded attitude for 100 ms: stop and sit | Stop, sit |
-| Slope | Floor slope measured by the IMU (any direction) above 7 degrees for 0.5 s: stop, sit, refuse travel and standing until the slope is under 6 degrees. The day-one rating stays 5 degrees | Stop, sit, refuse travel |
+| Slope | Floor slope measured by the IMU (any direction) above 7 degrees for 0.5 s: stop, sit, refuse travel and standing until the slope is under 6 degrees. The day-one rating stays 5 degrees. The slope is the torso's attitude error from the pitch commanded for the present pose (pitch error and roll combined, any direction), because the torso pitches with the pose. It fires after 0.5 s above 7 degrees and clears after 0.5 s below 6 degrees. While it is set it blocks standing, travel and any hip raise, including development hip moves | Stop, sit, refuse travel |
 | Free fall, pick-up, held | Acceleration under 0.5 g for 60 ms, wheel load gone (both hip servos' load readings reverse sign, arm hanging, for 60 ms), or a grip touched: wheels off, neck soft (N1 and N2 limited to 15% of stall), hips hold; released after 1 s with no cause | Wheels off, neck soft, hips hold |
 | Hand on the back | Back touch zone | Sit |
-| Brain heartbeat lost | 100 ms of silence (heartbeat 20 Hz). The brain keeps heartbeat gaps under 80 ms; if bring-up on the Pi shows pauses over 50 ms, the heartbeat moves to a real-time helper thread or native process. The 100 ms limit is not raised. Measured at gate M1 | Stop wheels; sit within 1.5 s; neck to rest; eyes keep idling (budget 1283 of 1500 ms) |
+| Brain heartbeat lost | 100 ms of silence (heartbeat 20 Hz). The brain keeps heartbeat gaps under 80 ms; if bring-up on the Pi shows pauses over 50 ms, the heartbeat moves to a real-time helper thread or native process. The 100 ms limit is not raised. Measured at gate M1 | Stop wheels; sit within 1.5 s; neck to rest; eyes keep idling (budget 1283 of 1500 ms). The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, 100 ms) plus sit_budget_ms.total (1283 ms) is 1383 ms, which must stay at or under the 1500 ms deadline (117 ms to spare) |
 | Battery | 15%, or 10.2 V under load, for 1 s; BATTERY_LOW releases at 20% or on pad power | Sit; only go to the pad is accepted. Rails off at 9.6 V; pack protection at 9 V |
 | Knock | Held force at most 8 N, impact at most 12 N. Move at the normal caps to the knock pose with the bill tip 10 mm above the surface (the spine knows the head pose and the depth sensor's range to the surface); the last 10 mm at N1 10 deg/s or less (tip 0.025 m/s); press at most 3 deg past first contact with N1 capped at 0.48 N-m; lift at once at the normal caps; at most 5 taps | Refused unless the depth sensor confirms a surface at least 150 mm ahead of the bow, within 10 mm of the knock pose's reach |
 | Unknown body | Body identity not recognised or checksum bad: MOTOR_ENABLE stays low. Protocol 1.x recognises Wade and never drives it: MOTOR_ENABLE stays low on Wade until the gait-controller protocol exists | MOTOR_ENABLE stays low |
@@ -938,7 +940,7 @@
 - Standard skill folders (SKILL.md plus files) in ~/.claude/skills/, which both modes read. The format is open and documented.
 - A Risha skill may add moves/*.json (keyframes in normalised joint units, no wheel commands) and sounds/*.wav.
 - Every clip is checked three times before a motor moves: schema, kinematic dry run in bodyd (limits, self-collision, speed), then the spine's limit table.
-- Claude can write a new skill on the robot, dry-run its moves and install it. Six ship with it: morning brief, focus keeper, agent concierge (the knock), home control, house messenger, wind-down.
+- Claude can write a new skill on the robot, dry-run its moves and install it. Six ship with it: morning brief, focus keeper, agent concierge (the knock), home control, house messenger, wind-down. Six more may ship as small built-in skills if the persona package's set is adopted (low-battery pad, show-and-tell, guest welcome, quiet hours, read message, teach a place); the founder decides.
 
 ### 10.6 Owner mode and product mode
 
@@ -1016,7 +1018,7 @@
 - Speech: nothing with on-device speech. With cloud speech at 10 hours of talk a month, about 4.60 for recognition plus 1-9 for synthesis (unverified prices, brief 03)
 - About USD 6 a month with on-device speech and USD 12-20 with cloud voice, paid by the owner. In owner mode the Claude cost is inside the plan the owner already has
 - Owner-set cap, default USD 30 a month, with a spoken warning at 80%
-- We pay for nobody's Claude usage out of the hardware price. Optional plan at about USD 19 a month (cloud voice and capped usage of Risha's own agent through our gateway; no API key is resold or handed to the owner) is priced at stated cost and is a convenience, not the business. A starter allowance of USD 5 of usage through our gateway in the first 14 days is recommended so the robot talks in its first five minutes (founder decision). Security updates for at least five years are reserved at USD 90 a unit (brief 05: USD 1-3 a month)
+- We pay for nobody's Claude usage out of the hardware price. Optional plan at about USD 19 a month (cloud voice and capped usage of Risha's own agent through our gateway; no API key is resold or handed to the owner) is priced at stated cost and is a convenience, not the business. A starter allowance of USD 5 of usage through our gateway in the first 14 days is recommended so the robot talks in its first five minutes (founder decision). Security updates for at least five years are reserved at USD 90 a unit, which covers USD 1.50 a month over five years (brief 05 gives USD 1-3 a month; open decision 17)
 - Gateway usage runs on our own API organisation. A new organisation may start on an evaluation tier, the Build tier caps spend at USD 1,000 a month (about 38 family-profile robots) and at the cap the API refuses requests until the next month (brief 04), so a higher tier is requested before any pilot of that size. Whether a bundled, capped usage plan counts as reselling under the Commercial Terms goes into the written question to Anthropic
 - Token and usage counts are assumptions and unverified until measured on a real session in week 11
 
@@ -1026,7 +1028,7 @@
 
 1. **Steady gaze and the edge.** Pick Risha up by its grips and tilt and turn the body: the head stays pointed where it was, one eye on you (orientation is held, not position). Put it down at the desk edge and ask it to come forward: it refuses, backs off 2 cm and sits. Ten seconds, no narration. (Works before Wi-Fi is set up.)
 2. **It teaches itself a trick.** 'Make a little celebration for when my build passes.' About a minute later Claude, running on the robot, has written a skill with a move file, dry-run it, installed it and performed it. Open the folder and read what it wrote. (Either mode.)
-3. **Pull the plug.** While it glides, switch off the router or kill the brain process on screen. It stops and sits within 1.5 s, eyes still alive. Say 'lamp on': the lamp turns on through the home network. Fold the crest to half: the blade closes and the camera light dies; fold it flat: the microphone light dies, the amber one comes on, and the terminal shows both devices gone from the USB list. (Safety and privacy shown as physics.)
+3. **Pull the plug.** While it glides, switch off the router or kill the brain process on screen. It stops and sits within 1.5 s, eyes still alive. Say 'lamp on': the lamp turns on through the home network. Fold the crest to half: the shutter slide closes over the camera and the camera light dies; fold it flat: the microphone light dies, the amber one comes on, and the terminal shows both devices gone from the USB list. (Safety and privacy shown as physics.)
 4. **From the phone, across town.** In the Claude app, open the Remote Control session named 'Risha' and type: 'Stand up, look at my desk, and tell me whether I left my keys.' Its eyes take a violet ring, it says 'Remote session from Sara', stands, looks, answers in the app, then tucks back to sleep. (Owner mode; someone at the robot enabled the remote camera beforehand.)
 5. **The knock.** A coding agent on the owner's laptop reaches a step that needs permission. A documented PreToolUse hook on the laptop forwards the question. Risha's tail has been ticking while the job ran; now it stands, glides into view, sits, taps the desk twice and asks: 'Claude on your laptop wants to run the database migration. Allow?' The owner, unlocked from their phone, says yes; the job continues; when the tests pass the tail wags. (Product mode voice; laptop hook.)
 6. **It parks itself.** From a metre away on the floor or the desk it finds its pad, drives on from whatever side it happens to be, settles into the groove, sits and starts charging. While it charges it turns its head to whoever is speaking. (Gate G1 passed.)
@@ -1059,7 +1061,7 @@
 | Adafruit BNO085 | 1 | 29.5 | 29.50 | no | Brief 03, as seen in search summaries |
 | Waveshare ESP32-S3 AMOLED 1.43 in | 2 | 30 | 60 | no | Brief 03: 26.99-31.99 |
 | RGBW LEDs, copper tape, MPR121 touch breakout | 1 | 15 | 15 | no | Estimate |
-| Crest lever kit: two slide switches, three LEDs, detent, shutter blade | 1 | 9 | 9 | no | Estimate |
+| Crest lever kit: two slide switches, three LEDs, detent, shutter slide | 1 | 9 | 9 | no | Estimate |
 | Body-identity memory breakout, I2C multiplexer, GPIO expander, supercapacitors | 1 | 14 | 14 | no | Estimate |
 | 30 mm 5 V exhaust fan and three microswitches (two bumper, one hatch) | 1 | 8 | 8 | no | Estimate; these parts were missing from the first issue of this list |
 | **Power and dock** |  |  | **217.94** |  |  |
@@ -1187,7 +1189,7 @@
 | 3 | Servo and fan noise in the microphones spoils conversation; brief 03 calls servo noise unsolved | Conversation quality is the product | Weeks 3-4: word error rate with each joint moving; barge-in with head servos nodding; fan noise at 0.5 m | Wake word or touch only while speaking; freeze more joints; move speaker and microphone board to the chest as one rigid part |
 | 4 | The head is too heavy or unbalanced for the small pitch servo, or will not pack | 267 g on a servo rated about 0.10 N-m continuous (maker's estimate) | Week 3 balance gate: centre of mass within 20 mm of the pitch axis, driver position used as trim; CAD check that the neck clears the inside of the head over the whole pitch and roll range; week-4 speaker sweep measured from the front with the driver firing rearward | Audio to the chest (saves about 50 g in the head) |
 | 5 | USB and power through a five-joint neck fail with flexing | The trunk carries camera, audio and eyes | Flex rig from week 3: 20,000 cycles through +/-150 degrees of yaw before the head is closed | Service loop at each joint; split the hub; camera to the chest |
-| 6 | A fall from a desk: 18.7 J from 0.75 m | Injury, breakage, returns | Week 7 edge programme, including oblique, edge-parallel, reversing and turning approaches; glass and glossy black tested | Default stays 0.20 m/s; refuse to travel where no floor is seen; the hull bottoms out with the centre of mass about 55 mm inboard if a wheel leaves the edge |
+| 6 | A fall from a desk: 18.4 J from 0.75 m | Injury, breakage, returns | Week 7 edge programme, including oblique, edge-parallel, reversing and turning approaches; glass and glossy black tested | Default stays 0.20 m/s; refuse to travel where no floor is seen; the hull bottoms out with the centre of mass about 55 mm inboard if a wheel leaves the edge |
 | 7 | The pad's groove does not centre the robot, or pad finding is unreliable | Self-docking is what makes a 4.3-hour battery feel endless | Week 5 seated charging; week 8 gate: 50 cycles at 95% | Camera-only alignment with larger contacts; a low backstop the robot noses up to |
 | 8 | Claude Code and the Agent SDK misbehave on a Pi 5 (page size, memory growth, login expiry; parts unverified) | The brain | Days 1-2 install on the actual board; 8 GB in the prototype; nightly session recycle; week 11 memory measurement | 4K-page kernel; 8 GB module in the product |
 | 9 | Anthropic does not accept the owner-mode onboarding, or voice into the owner's session (unverified) | The 'your own Claude' promise | Written question in week 1 with flow diagrams | The modes are separable. Product mode ships regardless; owner mode ships typed and app-driven for developers; marketing waits for the answer |
@@ -1213,7 +1215,7 @@
 | 3 | 72 mm direct-drive hub motors on a regulated 18 V rail | 3506-class gimbal motors on a 2S pack | The gimbal motor had about 1.2 times continuous margin by the engineering judge's estimate. The hub motor class is remembered as rated at 18 V with a 12-24 V range (unverified), so a boost stage gives it the voltage it needs whatever the pack does |
 | 4 | 48 mm omni tail wheel | 12 mm ball | The ball needed 10-16 N to cross a 3-4 mm cable against about 6 N of traction. The lead asked for at least 25 mm |
 | 5 | 3S pack carried in the undercarriage | 2S NP-F camera pack in the duck's back | All three judges liked the camera pack, but the legs need 12 V servos at about 7 A peaks, the hub motors need a boost stage either way, a 2S pack was the smallest energy of the three, and the old plan left the leg kit unable to charge on the dock it shipped with. One 3S system gives one charger and one pad for both bodies, a lower centre of mass and a right-sized pack per body. Cost: the pack is no longer an off-the-shelf format (see open decisions) |
-| 6 | Microphones and speaker together in the head; fixed bill; 40 mm driver in 60 cc | Moving bill with a 32 mm driver in 32 cc; or a 70 cc chest speaker with head microphones | Brief 03 says to keep speaker and microphones in one rigid part and the judges rated head microphones best. A bill that moved with every syllable changed the echo path and ran a servo beside the microphones during barge-in. The chest module is the named fallback. The chamber sits in the rear of a head lengthened to 120 mm, because the neck sweeps the lower half of the head (audit correction) |
+| 6 | Microphones and speaker together in the head; fixed bill; 40 mm driver in 60 cc | Moving bill with a 32 mm driver in 32 cc; or a 70 cc chest speaker with head microphones | Brief 03 says to keep speaker and microphones in one rigid part and the judges rated head microphones best. A bill that moved with every syllable changed the echo path and ran a servo beside the microphones during barge-in. The chest module is the named fallback. The chamber sits in the rear of a head lengthened to 120 mm (130 mm since revision B), because the neck sweeps the lower half of the head (audit correction) |
 | 7 | Three-position crest lever with LEDs wired to the rails, plus an amber microphones-off LED | One all-or-nothing slider; or two separate switches | Lead's direction. It adds the camera-off, microphones-on state and is readable in silhouette. Camera-on with microphones-off is left out on purpose. The speaker path stays alive for chimes |
 | 8 | Cliff sensors outboard and 40 mm ahead of the wheels, two more beside the tail wheel, yaw rate capped at 90 deg/s (65 deg/s in revision B, so the stern pair stops the tail swing with the 45 ms worst-case timing) | Three sensors inboard of the wheels | For edges approached at more than about 42 degrees a wheel reached the edge first. The stern pair also guards the tail as it swings in a turn |
 | 9 | Sitting as home and safe state; the head turns to face speakers while charging | Turning the whole body on the dock while charging | Sitting puts every large motor off and the robot on friction pads. A body that turns while charging needs powered wheels on live contacts |
@@ -1221,7 +1223,7 @@
 | 11 | Fixed wing strakes that are the lifting grips; breakaway clutches at N1 and N2 | Moving wings; a neck with no protection | The lead asked for carry points so the neck is not a handle. One fewer actuator and mechanism; the clutch protects a 1:345 gearbox that cannot be back-driven |
 | 12 | Hub motors with integrated drives; 5 V servo rail on the torso power board | A separate field-oriented-control board and 5 V regulators at the wrist | The engineering judge counted four controller types and found the tail servo had no 5 V rail. Now three controller types (Pi, RP2350, eye boards) |
 | 13 | Aluminium keel plates, M4 screws on an 80 x 50 mm pattern, 14 pins | Four M3 screws in printed plastic on 60 x 40 mm, 12 pins | The engineering judge flagged walking loads through four M3 screws in printed plastic |
-| 14 | Leg kit on brief 02's recipe: STS3250 at knee, hip pitch and hip roll, STS3215 at hip yaw and ankle, 65 mm links, margins quoted after the torque cap | All STS3215 (walker), or an undesigned 'later' | With the real duck fitted the legged robot is 2.66 kg, not 1.90 kg; an STS3215 knee would have under 2 times capped margin. The walker's 3.4 times headline ignored its own cap |
+| 14 | Leg kit on brief 02's recipe: STS3250 at knee, hip pitch and hip roll, STS3215 at hip yaw and ankle, 65 mm links, margins quoted after the torque cap | All STS3215 (walker), or an undesigned 'later' | With the real duck fitted the legged robot is 2.66 kg (2.64 kg since revision B), not 1.90 kg; an STS3215 knee would have under 2 times capped margin. The walker's 3.4 times headline ignored its own cap |
 | 15 | Walking policy frozen into a gait controller in the pelvis | Policy on the Pi; or in the duck's spine | Each body brings its own reflexes; a Linux crash gives a controlled sit; the duck's firmware does not change when a body is swapped |
 | 16 | SSH-only owner sign-in until Anthropic answers in writing; separate Linux users | A web terminal for sign-in | A pasted sign-in code would pass through our software. The experience judge noted SSH is developer-only; that is accepted because the first buyers are developers and product mode needs no approval |
 | 17 | Wi-Fi set-up by temporary access point and a password card | Bluetooth set-up | Avoids the Bluetooth listing fee (USD 2,760-11,040, unverified) and a second radio |
@@ -1259,18 +1261,24 @@
 
 ## 17. Open decisions for the founder
 
-1. Is a week-12 film of the duck gliding, docking and talking, with the legs shown walking in simulation and one leg on the rig, acceptable as the first public proof? If physical walking must come first, the base changes and the engineering judge put the chance of a walking demo at week 12 at about one in three.
-2. Name: confirm Risha (alternates Wanis, Sila, Taj, Labib) and commission the trademark search before anything is printed.
-3. Price: USD 1,499 (2.61 times materials, 24-35% contribution depending on freight and duty), USD 1,399 (2.43 times, under the 2.5 floor), or hold launch until materials reach about USD 500. Size of the founders' batch (200-300).
-4. Production battery: our own 3S cartridge from a pack maker (about USD 11,000-17,000 of pack testing, unverified) or a catalogue certified 3S smart pack with the bay redesigned around it. Decide in month 4.
-5. Wade mass: accept 2.64 kg with six STS3250 servos (unverified figures, about USD 660-880 of servos in the prototype), or fund a lighter walking duck (audio in the chest, Compute Module) before leg hardware is built.
-6. Owner mode at launch: accept SSH-only sign-in for developers until Anthropic answers in writing, and decide who sends the written question in week 1.
-7. Do we run a gateway at all at launch? It is needed for the USD 5 starter allowance and the USD 19 optional plan, and it is the only recurring cost we would carry.
-8. Run the Reachy Mini brain-adapter experiment in month 4 to measure retention before tooling?
-9. Leg-track computing: rent GPU time (about USD 150, estimate) or buy one workstation.
-10. First markets and the counsel budget: EU first as brief 05 advises, or a US developer batch first.
-11. Navigation: fund the month-4 costed plan for room-to-room navigation, or sell the first batch as a one-surface robot.
-12. Head revision later: keep the fixed bill for good, or plan a moving bill once barge-in is proven.
+1. Is a week-12 film of the duck gliding, docking and talking, with the legs shown walking in simulation and one leg on the rig, acceptable as the first public proof? If physical walking must come first, the base changes and the engineering judge put the chance of a walking demo at week 12 at about one in three. Until the founder decides, the stricter rule holds: legs are not mentioned in public until gate GL5 is passed, so the leg segment of the film stays internal. [Decide by week 4 (before the film is planned). Owner: founder.]
+2. Name: confirm Risha (alternates Wanis, Sila, Taj, Labib) and commission the trademark search before anything is printed. [Decide by week 1 (before anything is printed). Owner: founder.]
+3. Price: USD 1,499 (2.61 times materials, 24-35% contribution depending on freight and duty), USD 1,399 (2.43 times, under the 2.5 floor), or hold launch until materials reach about USD 500. Size of the founders' batch (200-300). [Decide by month 4 (before founders' batch pre-orders). Owner: founder.]
+4. Production battery: our own 3S cartridge from a pack maker (about USD 11,000-17,000 of pack testing, unverified) or a catalogue certified 3S smart pack with the bay redesigned around it. Decide in month 4. [Decide by month 4. Owner: founder.]
+5. Wade mass: accept 2.64 kg with six STS3250 servos (unverified figures, about USD 660-880 of servos in the prototype), or fund a lighter walking duck (audio in the chest, Compute Module) before leg hardware is built. [Decide by week 6 (before leg hardware is built). Owner: founder.]
+6. Owner mode at launch: accept SSH-only sign-in for developers until Anthropic answers in writing, and decide who sends the written question in week 1. [Decide by week 1. Owner: founder.]
+7. Do we run a gateway at all at launch? It is needed for the USD 5 starter allowance and the USD 19 optional plan, and it is the only recurring cost we would carry. [Decide by month 4 (before launch pricing; running cost not yet quoted). Owner: founder.]
+8. Run the Reachy Mini brain-adapter experiment in month 4 to measure retention before tooling? [Decide by month 4. Owner: founder.]
+9. Leg-track computing: rent GPU time (about USD 150, estimate) or buy one workstation. [Decide by week 1 (simulation starts in week 2). Owner: founder.]
+10. First markets and the counsel budget: EU first as brief 05 advises, or a US developer batch first. [Decide by month 4. Owner: founder.]
+11. Navigation: fund the month-4 costed plan for room-to-room navigation, or sell the first batch as a one-surface robot. [Decide by month 4. Owner: founder.]
+12. Head revision later: keep the fixed bill for good, or plan a moving bill once barge-in is proven. [Decide by month 6 (after barge-in is proven). Owner: founder.]
+13. Keel connector pin layout (keel_interface.connector_layout): approve it after a real Micro-Fit 3.0 housing and header are checked against the 3.0 mm pitch. [Decide by week 3 (before the keel plates are cut in week 4). Owner: founder.]
+14. Neck and head moves in normal use (safety_limits.neck_head_keepout): accept neck, head and tail targets in every build inside the CAD-checked envelope (a declared loosening of revision A's development-only rule), or keep revision A's rule. [Decide by week 2 (the neck rig). Owner: founder.]
+15. Skills at launch: the six in brain.skills, or twelve with the persona package's set. [Decide by week 10 (before the robot lives in the founder's home). Owner: founder.]
+16. Identity memory (realtime_controller.identity_chip_layout_proposed): approve the byte layout into the keel interface, and fix the format of the pack and calibration records from byte 20. [Decide by week 6 (the identity chip is fitted). Owner: founder.]
+17. Security-update reserve: keep USD 90 a unit (USD 1.50 a month over five years) or raise it to USD 180 (USD 3 a month, the top of brief 05's range; contribution falls by USD 90 a unit). [Decide by month 4 (before launch pricing). Owner: founder.]
+18. Counsel and trademark-search budget for weeks 1 to 10 (the name check in week 1, the design-rights review in week 10), separate from the month-4 market choice in decision 10. [Decide by week 1. Owner: founder.]
 
 ## 18. Audit corrections (2026-12-01)
 
@@ -1302,9 +1310,9 @@
 - STS3250 torque, rating and supply range (brief 02 lists 6-12 V; a full 3S pack is 12.6 V): bench gate before the legs are drawn
 - Hub motor data: bench gate G0
 - Head packaging is checked in the revision B CAD (cad/check.py head sweep over H1 -150..150, H2 -30..35, H3 -20..20; cad/keepout.py for the neck and head envelope); the rear-firing speaker (61.4 cc net chamber) still needs the week-3 and week-4 gates; the chest audio module remains the fallback
-- Wade is 160 g over brief 02 guidance for hobby-servo walking and its rear tip margin on both feet is 10.7 degrees
-- At 0.35 m/s the bow cliff sensors alone cannot stop the robot at an edge (simulated -1.6 mm in the single-fault case); revision B caps the floor-confirmed speed at 0.25 m/s
-- The longer Wade pelvis frame and shroud are not yet in the mass table: about 12 g, inside the 203 g contingency, to be settled at weigh-in gate GL2
+- Wade is 140 g over brief 02 guidance for hobby-servo walking and its rear tip margin on both feet is 10.7 degrees
+- Resolved in revision B: the floor-confirmed cap is 0.25 m/s, from which the cliff sensors alone still stop with at least 10 mm (simulated worst case); 0.35 m/s would need a longer bow sensor lead
+- The longer Wade pelvis frame and shroud are not yet in the mass table: about 12 g, inside the 196 g contingency, to be settled at weigh-in gate GL2
 
 ## What could not be verified
```
