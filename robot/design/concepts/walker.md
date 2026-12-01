# Walker concept: Mashi

A two-legged walking character with a Claude agent on board. Concept for the "walk is the wow" brief, 2026-11-30.

**How to read the numbers.** Everything here comes from the five research briefs in `/home/user/Car/robot/research/` or from my own engineering judgement. No web search was available. Three markers are used throughout:

- **(unverified)**: taken from a brief that could not confirm it at a primary source.
- **(est.)**: my engineering estimate, not a measurement.
- **(my memory)**: my own knowledge of a part or fact that is not in the briefs and was not checked.

## At a glance

| Item | Value |
|---|---|
| What it is | A 34 cm, 1.90 kg duck-like creature that walks on two legs, with a full Claude agent running on a computer inside it |
| Joints | 14 powered (5 per leg, 3 in the head, 1 tail) and 1 manual (the crest, which is the privacy lever) |
| Leg actuators | 10 x Feetech STS3215, 12 V version, 2.94 N-m stall |
| Knee margin | 3.4 times the static load at 12 V, 2.9 times at 10 V near empty. The open robot that is known to walk on this servo family runs at about 1.7 times |
| Computer | Raspberry Pi 5 8 GB on board (72 g with cooler). Realtime controller: Teensy 4.1, which owns the motors and the safety limits |
| Battery | 3 x 21700 cells, 54 Wh, user-swappable cartridge. About 5 hours of mixed use, about 8 hours idle, walking in short bouts (est.) |
| Day one (week 12) | Stands, sits, turns, walks on hard flat floors at about 0.10 m/s in supervised bouts; talks, sees, uses the owner's Claude connectors, is driven from the Claude app |
| Deferred | Carpet and thresholds, getting up after a fall, docking itself, walking near table edges, product-grade durability |
| Prototype parts | About $1,415 per unit including spares (several prices unverified) |
| Production estimate | About $645 ex-works at 1,000 units with a 4 GB module, $750 with 8 GB (est.) |
| Retail | $1,590, sold direct |

The decision the brief asked for: **yes, the 4 GB+ computer rides on board.** A Pi 5 with its cooler is 72 g, 3.8% of the robot. The mass budget closes at 1.90 kg by keeping the legs short (65 mm links), the head light (14% of total mass) and the shell thin, not by leaving the brain on a desk.

---

## 1. Name candidates and pitch

| # | Name | Reason | Caveat |
|---|---|---|---|
| 1 | **Mashi** (ماشي) | In everyday Arabic "mashi" means both "walking" and "okay, will do". The name is the robot's two jobs: it walks, and it gets things done. Two syllables, only sounds that English and Arabic share. Wake phrases: "Hey Mashi", "Ya Mashi" | I know of no robot with this name (my memory). Needs a trademark search before any public use |
| 2 | **Zaki** (ذكي) | Means "clever". Strong consonants make a reliable wake word | A common given name, and a children's cartoon character called Zaky exists (my memory), which is the wrong association for an adult product |
| 3 | **Risha** (ريشة) | Means "feather". Names the crest, the robot's signature feature | Soft consonants are weaker for wake-word detection |
| 4 | **Wanas** (ونس) | Means the comfort of having company in the room | Less obvious to pronounce for English speakers on first read |
| 5 | **Hudhud** (هدهد) | The hoopoe: in Arabic tradition the clever crested bird that carries messages. Fits a crested messenger | A different bird from a duck; a Saudi maps app uses the name (my memory) |

Working name in this document: **Mashi**. Product line on the box: "Mashi, Powered by Claude". The name contains neither "Claude" nor "Anthropic".

**Pitch.** Mashi is a small two-legged creature that waddles across your floor, stops and cocks its head when you speak, and carries a complete Claude agent inside it, so the same Claude that runs your code, mail and calendar now has a body that walks over to tell you it is done.

---

## 2. Character and silhouette

### 2.1 The idea

A real duck hides its thighs in its body. What you see is a plump teardrop floating on two short stalks with big flat feet. Mashi is built the same way: a hard cap above, a soft knitted skirt below that covers the hips and thighs, and only the lower legs and feet showing. This is the opposite of the exposed mechanical legs of the film and hobby droids, and it also covers the pinch points and muffles the hip servos.

It is not a copy of any existing robot. Specifically avoided: twin antennae, protruding goggle eyes, a long articulated neck, exposed backward-bending legs, a white and orange palette, panel lines, and a moving beak. No hardware files from any other project are used.

### 2.2 Overall dimensions

All in mm. Origin on the floor under the hip axis; x forward, y left, z up. "Ready stance" is the normal standing pose with the knees bent 60 degrees.

| Measure | Ready stance | Tall stance | Seated on perch |
|---|---|---|---|
| Height to crown | 344 | 359 | about 289 above the perch surface |
| Height to crest tip (crest up) | 368 | 383 | about 313 |
| Width (body, widest) | 150 | 150 | 150 |
| Depth (bill tip to tail tip) | 212 | 212 | about 225 |
| Feet, outer edge to outer edge | 134 | 134 | 134 |

### 2.3 Parts, top to bottom

| Part | Size (mm) | Description |
|---|---|---|
| Crest | 48 long, 22 tall, 4 thick | One soft translucent blade on the centreline of the head, swept back. Not powered. It is a three-position lever (section 2.5) and it wobbles after every head move, which gives free follow-through motion |
| Head | 100 wide, 92 deep, 80 tall (z 264 to 344) | A smooth pebble with rounded-square outline. Centred 22 mm ahead of the hip axis |
| Eyes | Two flush black discs, 42 diameter, display 36 | Set on the front corners of the head, each turned 30 degrees outward, centres 70 apart at z 310. From the front you see both; from the side you see one fully. This gives the bird's one-eyed look |
| Bill | 62 wide at root, 46 at tip, 40 long, 16 thick | Short, wide, slightly upturned, fixed. It is the speaker housing. Root at z 286 to 302, tip at x +108 |
| Neck ring and collar | 52 diameter, 14 tall (z 250 to 264) | A white light ring where a mallard has its white neck band |
| Body cap | 150 wide, 138 long, 100 tall (z 150 to 250) | Hard teardrop, widest behind the midpoint, chest point at x +62, z 200 |
| Skirt | From z 150 down to a hem at z 91 | Open knitted spacer mesh over a soft ring. Covers hips and thighs to just above the knee. Removable, washable |
| Tail | 62 long, 44 wide at root | Stubby rounded wedge, kicks up 25 degrees, wags side to side. Root at x -70, z 205; tip at x -104, z 228 |
| Rump keel | 16 wide, 40 long | A rigid pad under the tail, 71 below and 80 behind the hip axis. Mashi sits back on it, and it carries the two charging contacts |
| Legs | Thigh 65, shank 65, hips 76 apart | Thigh hidden by the skirt. Visible shank is a 26 mm wide stalk sloping back from the knee (x +32, z 84) to the ankle (x 0, z 28). Knees bend forward |
| Feet | 96 long, 58 wide at the toe, 40 at the heel, 10 thick at the toe | Rounded paddles with soft soles and a 3 mm edge radius. Heel 30 behind the ankle, toe 66 ahead. A flexible boot covers the ankle gap |

### 2.4 Drawing notes

**Front view.** Two paddle feet on the ground line, 18 apart at their inner edges. Two stalks rise 76 apart and vanish under a skirt hem 132 wide. The skirt flares to 150 at z 185 and becomes the hard cap, which domes in to a 52 wide collar with a thin light ring. The head sits on the collar as a 100 wide rounded square. The eyes appear as two tall ovals in the outer thirds of the face. The bill is centred below them. A camera window 8 in diameter sits on the centreline at z 326, above and between the eyes. The crest is a thin vertical blade on top.

**Side view.** A forward-leaning teardrop on a bent leg. The chest is the foremost point of the body. The back rises to z 250 and falls to the upturned tail. The head sits forward on the short collar, the bill reaches forward, and the crest sweeps back from the crown. Under the skirt a knee peeks out in front; the shank runs down and back to the ankle; the foot points forward, its toe 4 mm ahead of the chest. The rump keel shows as a small nub under the tail.

**Top view.** An egg 150 wide and 138 long with the blunt end to the rear. A rounded triangle tail behind. A rounded-square head offset forward, a trapezoid bill ahead of it, and the crest as a line along the head's centreline. Toes show just ahead of the body outline.

### 2.5 Where everything sits

| Function | Location |
|---|---|
| Eyes | Two 1.43 inch round AMOLED displays behind flush smoked discs on the front corners of the head |
| Camera | One 12 MP wide-angle camera in the brow, centreline, z 326 |
| Camera shutter | An opaque slide directly behind the camera window, driven mechanically by the crest lever. When shut, the window shows saffron instead of black |
| Microphones | Four on a 64 mm ring under an acoustically open fabric patch on the crown, around the crest root, in rubber boots |
| Microphone mute | A switch on the crest lever that cuts power to the microphones and their processor |
| Speaker | 36 mm driver in a sealed 35 cc chamber inside the bill, firing through a grille on the bill's underside |
| Depth sensor | 8 x 8 zone time-of-flight sensor in the chin under the bill root, pitched 30 degrees down |
| Cliff sensors | One single-zone time-of-flight sensor under each toe |
| Foot contact | Two switches per foot (heel and toe) |
| Touch | Crown, nape and upper back (copper electrodes behind the shell) |
| Lights | Neck ring (12 LEDs), bill underside (speech glow), crest root (lights the crest) |
| Stop button | Saffron, 12 mm, on the back at the tail root |
| Power switch, USB-C port, battery door | Under the tail. The door opens with two captive screws |
| Charging contacts | Two spring pins on the rump keel, 27 apart front to back |
| Vents | Intake under the skirt, exhaust slots under the tail root |

**The crest is the privacy control.** It has three detents that the owner sets by hand:

| Crest | Camera | Microphones | Hard-wired indicators |
|---|---|---|---|
| Up (65 degrees) | Uncovered, powered | Powered | White LED on the camera rail and white LED on the microphone rail are lit |
| Half (35 degrees) | Covered by the shutter and unpowered | Powered | Camera LED off |
| Flat (5 degrees, lying in a groove) | Covered and unpowered | Unpowered | Both LEDs off |

The lever moves the shutter with a cam and opens two switches in the power rails. Each LED is wired to the rail it reports, so software cannot fake it. The controller can read the lever position but cannot change it. The state is visible in silhouette from across the room and from behind: crest down means Mashi cannot see or hear. The fourth combination (camera on, microphones off) is left out on purpose; nobody asks for a robot that watches but cannot be spoken to.

### 2.6 Colour, material, finish

The palette is a mallard's, not a rubber duck's, and reads as a household object for adults.

| Part | Colour | Material and finish (product) | Prototype |
|---|---|---|---|
| Head | Deep blue-green, about #0F4D45 | Flame-rated PC/ABS, fine matte texture | Printed PETG, filled, sprayed matte |
| Neck ring | White light | Diffusing band | Printed translucent PETG |
| Body cap | Warm oat grey, about #B8AFA3 | Same as head | Same |
| Skirt | Heathered barley, about #8F8578 | Knitted polyester spacer mesh, replaceable | Same fabric, hand-sewn |
| Bill, shanks, feet, stop button, shutter face | Saffron, about #E8912D | Bill painted; feet and boots in soft TPU | Printed TPU feet, painted bill |
| Crest | Translucent amber | Cast silicone | Cast silicone from a printed mould |
| Tail | Oat grey | TPU | Printed TPU |
| Eyes | Black discs with warm white eye shapes | Smoked polycarbonate over AMOLED | Same |

### 2.7 What makes it recognisable in silhouette

1. One swept-back crest, which also tells you whether it can see and hear.
2. A skirted teardrop body on two short stalks with oversized paddle feet.
3. Side-set flush eyes and the head-cock that goes with them.
4. A short fixed bill that glows underneath when it speaks.
5. A stubby tail that reports what the agent is doing.
6. Three gestures nothing else on the market has together: the waddle with a counter-swinging tail, the stop-and-cock when addressed, and the sleeping-duck tuck with the bill laid over its shoulder.

---

## 3. Expression system

Mashi expresses; it does not read people. It never infers a person's emotion from their face or voice. Anthropic's usage policy prohibits that use of Claude (brief 04), and brief 05 reads EU law as treating it as high-risk (unverified there). It reacts to words, touch, sound direction and the presence of a person. Presence comes from a small on-device person detector that outputs a box and no identity; frames are not stored.

Four channels: **eyes** (shape, lids, gaze, blink, drawn at 60 frames a second by their own microcontrollers so they never stutter), **posture** (the legs give the body height, pitch, roll and yaw while standing; the head has yaw, pitch and roll; the tail wags), **sound** (about 24 short synthesised chirps, plus the voice) and **light** (neck ring, bill glow, crest glow).

| State | Eyes | Posture | Sound | Light |
|---|---|---|---|---|
| Attention (wake word, touch, or addressed) | Pupils widen and lock on | Head turns to the sound within 150 ms and cocks 12 degrees; if walking, it stops | Rising two-note "pip?" | A white sweep on the neck ring toward the speaker |
| Listening | Wide, slow blinks | Head held still and cocked, body leans 5 degrees toward the speaker, legs still. Stillness is also what keeps servo noise out of the microphones | Silent | A white ring segment facing the speaker that breathes with the level of their voice, proof that it hears |
| Thinking | Half lids, gaze breaks away up and to the side | Small weight shifts from foot to foot; on a long task it paces two steps and back | Soft ticking | Crest pulses amber at 0.5 Hz; tail ticks slowly like a metronome for as long as a background task runs |
| Speaking | Gaze returns to the listener most of the time | Nods on emphasis, small head turns between phrases | Voice | Bill underside glows with the speech level |
| Joy | Lower lids rise into crescents | Two quick knee bounces, fast tail wag at 4 Hz | Rising trill | Warm sparkle around the ring |
| Doubt, or asking for confirmation | One eye narrows more than the other | Head tilts the other way, body leans back 6 degrees, tail drops | Falling "hm-mm?" | Ring dims to a dotted amber segment |
| Task finished | Bright, direct | Tail wag burst; if on the floor and the owner is near, it walks over and looks up | Two-note "ta-da" | Crest steady, then off |
| Low battery | Heavy lids, slow blinks | Stance lowers 15 mm; it heads for the perch or asks to be carried. At 10% it sits where it is and says so | Yawn-like falling chirp | A short amber arc at the nape, sized to the charge left. On the perch the ring fills clockwise |
| Privacy, camera off (crest half) | Open, soft focus, a small notch of upper lid | Looks toward sounds only | Normal | Ring normal |
| Privacy, full (crest flat) | Closed arcs | Sleeping-duck tuck: head turned back 90 degrees and lowered, bill resting over the shoulder | Silent. Wakes by touch or by raising the crest | One dim amber dot at the nape |
| Offline | Normal | Normal | Says once that it is offline and what still works | A broken pale-blue arc at the nape |
| Fallen or fault | Dizzy swirl for 2 s, then looks up | Lies still, limbs relaxed | Soft "oof", then asks for help | Amber ring |

Rules that keep the character honest:

- A physical acknowledgment within 200 ms of the end of the owner's sentence, always, driven locally. Speech follows about a second later (section 7.4).
- The eyes are never red and never human.
- It discloses that it is an AI at first use and in the app, and its voice is a designed, clearly non-human character voice.

---

## 4. Mechanics

### 4.1 Joints

Every powered joint is a serial bus servo with position, speed, load and temperature feedback.

| # | Joint | Axis | Range (degrees) | Actuator |
|---|---|---|---|---|
| 1, 2 | Hip yaw, left and right | Vertical (z) | -25 (toe in) to +40 (toe out) | Feetech STS3215, 12 V |
| 3, 4 | Hip roll | Forward (x) | -20 (leg inward) to +30 (outward) | Feetech STS3215, 12 V |
| 5, 6 | Hip pitch | Sideways (y) | -45 (thigh back) to +95 (thigh forward) | Feetech STS3215, 12 V |
| 7, 8 | Knee | Sideways (y) | 0 (straight) to 140 (folded), bends forward | Feetech STS3215, 12 V |
| 9, 10 | Ankle pitch | Sideways (y) | -50 (toes down) to +55 (toes up) | Feetech STS3215, 12 V |
| 11 | Head yaw | Vertical (z) | -95 to +95 | Dynamixel XL330-M288-T |
| 12 | Head pitch | Sideways (y) | -40 (down) to +35 (up) | Dynamixel XL330-M288-T |
| 13 | Head roll | Forward (x) | -32 to +32 | Dynamixel XL330-M288-T |
| 14 | Tail wag | Tilted 25 degrees back from vertical | -45 to +45 | Dynamixel XL330-M288-T |
| - | Crest lever | Sideways (y) | Three detents: 65, 35, 5 | Manual |

Actuator data used:

- **STS3215, 12 V version.** 30 kg-cm (2.94 N-m) stall at 12 V, corroborated in brief 02. Rated torque 1.0 N-m, 45 rpm and 2.7 A stall current are (unverified). 55 g. Price $19.90 to $22 (unverified). Body 45.2 x 24.7 x 35 mm (my memory). The 12 V, 1:345 version is listed by some sellers as C018 (my memory); confirm the code on the order.
- **XL330-M288-T.** 0.52 N-m stall at 5 V, 1.47 A, 103 rpm, 18 g, current control (confirmed in brief 02). Continuous torque about 0.10 N-m (maker's estimate). Price $27.49 (unverified).

Why five joints per leg and no ankle roll: that is the layout every learned duck walk in the briefs uses, and the sideways rocking it forces is the waddle. Why forward knees: brief 01 asks us to stay away from the backward-knee look.

The leg uses the same servo mounting pattern at every joint. The knee and hip-pitch brackets are drawn to accept a Feetech STS3250 as a swap if more margin is wanted. That the STS3250 shares the STS3215 case size is (my memory), and all its performance figures are (unverified); four samples are ordered in week 1 to find out.

### 4.2 Links

| Link | Length (mm) | Mass (g) | What is in it |
|---|---|---|---|
| Foot, each | 96 x 58; ankle axis 28 above the sole | 34 | Plate, soft sole, two contact switches, toe cliff sensor |
| Shank, each | 65 (ankle to knee) | 75 | Ankle servo (55) and frame |
| Thigh, each | 65 (knee to hip pitch) | 75 | Knee servo (55) and frame |
| Hip cross, each | 0 (roll and pitch axes intersect) | 67 | Hip pitch servo (55) and bracket |
| Hip yoke, each | 31 (yaw horn to the roll and pitch axes) | 69 | Hip roll servo (55) and bracket |
| Pelvis and body | Hips 76 apart; shell 150 x 138 x 100 | 817 | See roll-up |
| Neck collar | 14 | in body | Head yaw servo |
| Head | 100 x 92 x 80, bill 40 | 266 | See roll-up |
| Tail | 62 | 14 (servo in body) | Printed TPU |
| Crest | 48 | 8 (in head) | Silicone blade on the lever |

In ready stance the hip axis is at z 141, the knee at z 84, the ankle at z 28. The centre of mass is about 179 mm above the floor (est.) and is placed over the middle of the foot (18 mm ahead of the ankle) by sliding the battery, which is the trim weight.

### 4.3 Mass roll-up

| Group | Item | g |
|---|---|---|
| **Legs** | 8 servos in the leg links | 440 |
| | Leg frames, brackets, covers, feet | 200 |
| | **Legs subtotal** | **640** |
| **Body** | 2 hip yaw servos | 110 |
| | Pelvis chassis | 85 |
| | Raspberry Pi 5 8 GB, active cooler, microSD | 72 |
| | Realtime controller board, IMU, bus buffers, servo power switch | 28 |
| | Power boards: two converters, charger, fuses, switch | 45 |
| | Battery cartridge: 3 x 21700 (210) plus protection board and case (35) | 245 |
| | Tail servo and tail | 32 |
| | Body cap shell | 95 |
| | Skirt and hem ring | 16 |
| | Rump keel, contacts, stop button, USB-C | 14 |
| | Neck collar and head yaw servo | 30 |
| | Wiring harness | 45 |
| | **Body subtotal** | **817** |
| **Head** | Pitch and roll servos | 36 |
| | Shell and bill | 62 |
| | Gimbal frame | 24 |
| | Two eye displays with their boards | 40 |
| | Camera and cable | 6 |
| | Crest lever, shutter, switches (12) and crest (8) | 20 |
| | Microphone ring and voice processor board | 22 |
| | Speaker, sealed chamber, amplifier | 26 |
| | Depth sensor, touch, LEDs, head microcontroller | 9 |
| | USB hub | 5 |
| | Head wiring | 16 |
| | **Head subtotal** | **266** |
| | Fasteners and inserts | 40 |
| | Contingency, 8% | 141 |
| | **Total** | **1,904** |

These are estimates from part data and printed-shell areas, to be replaced by weighed values in week 4.

- **Design mass 1.90 kg. Hard cap 2.10 kg**, which is the model mass of Open Duck Mini, the heaviest hobby-servo walker in the briefs.
- The moving head is 14% of total mass, inside the 20% limit brief 02 sets.
- If the weigh-in at week 5 is over: an 18650 pack saves 74 g (and 22 Wh), a Compute Module instead of the Pi saves about 25 g (est.), nylon shells from a print bureau save about 40 g (est.).

### 4.4 Torque checks

Method from brief 02. A crouched walker holds its whole weight on one bent knee: torque = m x g x l x sin(flexion / 2), with m the whole robot (conservative) and l the link length. Brief 02 asks for peak torque of at least 2.5 times this static figure, and notes that walking loads the knee at about 75% of static on average. I assume servo torque scales with supply voltage (est.): 2.94 N-m at 12.0 V, 2.72 at the pack's nominal 11.1 V, 2.45 at 10.0 V near empty under load.

**Knee, the hardest joint.**

- m x g x l = 1.90 x 9.81 x 0.065 = 1.212 N-m.
- Ready stance, 60 degrees: 1.212 x sin 30 = **0.61 N-m**. Margin 4.9 times at 12 V.
- Deep crouch, 90 degrees, the working worst case: 1.212 x sin 45 = **0.86 N-m**. Margin 2.94 / 0.86 = **3.4 times** at 12 V, 3.2 at 11.1 V, **2.9 at 10 V**.
- At the 2.10 kg hard cap: 2.10 x 9.81 x 0.065 x 0.707 = 0.95 N-m. Margin 3.1 at 12 V, 2.6 at 10 V. Still above 2.5.
- Continuous while walking: 0.75 x 0.86 = 0.64 N-m, which is 64% of the 1.0 N-m rating (unverified). In ready stance it is 0.45 N-m, 45%.
- Standing up from the perch, 127 degrees, both legs sharing: 1.212 x sin 63.5 / 2 = 0.54 N-m per knee.

For comparison, brief 02 estimates the same ratio at about 1.7 for Open Duck Mini on its datasheet torque, 2.1 to 2.4 for Microduck and 1.7 for Disney's BDX. Mashi has roughly twice the knee margin of the open robot that already walks on this servo family, because it is lighter (1.90 against 2.1 kg), its links are shorter (65 against 78.6 mm) and its servos run at 12 V instead of 7.4 V.

**Hip roll.** On one leg, the stance hip carries everything except the stance leg below the roll axis: 1.904 - 0.251 = 1.653 kg, at a sideways lever of about 42 mm (est.; the hips are 38 mm off centre). Torque = 1.653 x 9.81 x 0.042 = **0.68 N-m**. Margin 4.3 at 12 V, 3.6 at 10 V.

**Hip pitch.** Mass above the hip axes is 1.904 - 2 x 0.184 = 1.536 kg, with its centre about 68 mm above the axis (est.). In the deepest expressive bow (25 degrees, plus a 15 mm design tolerance on the centre of mass) the lever is 68 x sin 25 + 15 = 44 mm. Torque = 1.536 x 9.81 x 0.044 = **0.66 N-m** if one hip carried it all, 0.33 each on two legs. Margin 4.4 at 12 V on one leg.

**Ankle.** The foot caps what the ankle can ever be asked for: weight times the distance from ankle to toe = 1.90 x 9.81 x 0.066 = **1.23 N-m**. Beyond that the heel lifts. Margin 2.4 at 12 V, 2.0 at 10 V. The ankle needs speed and low play more than torque.

**Head pitch.** 0.23 kg above the pitch axis with its centre designed within 15 mm of it: 0.23 x 9.81 x 0.015 = **0.034 N-m**, a third of the XL330's continuous estimate and one fifteenth of its stall torque. If the bill ends up heavier and the offset is 28 mm: 0.063 N-m, still 8 times under stall.

**Speed.** A 70 mm step at two steps a second is 0.14 m/s. That needs about 40 degrees of hip swing in 0.4 s: 17 rpm average, about 27 rpm peak (est.), against 45 rpm no-load (unverified). So servo speed, not torque, sets the top walking speed at about 0.10 to 0.14 m/s. This matches Open Duck's trained range of 0.15 m/s.

**Clamping and fall energy.** Leg servo torque is capped at 70% in the controller (2.06 N-m). At the shortest exposed lever, ankle to heel at 30 mm, that is 69 N, under the 140 N adult-hand figure brief 05 borrows from ISO/TS 15066 (from memory in that brief); at the toe it is 31 N. A stalled joint goes slack within 100 ms. Falling over from standing releases 1.90 x 9.81 x 0.179 = 3.3 J. Falling off a 75 cm table would be 14 J, which is why walking near table edges is disabled on day one.

---

## 5. Electronics

### 5.1 Three processors

| Processor | Part (prototype) | Job |
|---|---|---|
| Brain | Raspberry Pi 5 8 GB, 64-bit Raspberry Pi OS, active cooler | Claude Agent SDK, Claude Code, speech, vision, character engine, local web console. Product: Compute Module 5; ship 4 GB only if the measured footprint after hours of use stays under 3 GB |
| Spine | Teensy 4.1 (600 MHz Cortex-M7, 8 serial ports; my memory) on a hand-soldered carrier with 3.3 V to 5 V bus buffers | Owns every motor. Runs the servo buses at 50 Hz, the IMU, the safety limits, the watchdog, the battery monitor, and from week 9 the walking policy itself. Product: an STM32 on our own board |
| Face | The ESP32-S3 on each eye display, plus one small ESP32-S3 board in the head | Draw the eyes; read touch; drive the LEDs. Radios switched off |

The Pi 5 is chosen because Claude Code's published requirement is 4 GB or more of RAM on 64-bit ARM Linux (briefs 03 and 04). First-day check: Pi 5 boots a 16K-page kernel by default, which has broken some prebuilt ARM64 binaries (memory in brief 04, unverified); if the `claude` binary fails, switch to the 4K kernel.

### 5.2 Audio chain

Four microphones on the crown feed an XMOS XVF3800 voice processor (reSpeaker Flex XVF3800 Circular-4 board, about $52, unverified). It does echo cancellation, beamforming, direction of arrival and noise suppression and appears to the Pi as a USB sound card. All playback goes back through the same board so its echo reference is sample-aligned, then to a 36 mm, 4 ohm, 3 W driver in the sealed bill chamber. If the Flex board has no speaker output (my memory says the USB version has one), a MAX98357A amplifier on its I2S output drives the speaker.

Microphones and speaker are both in the head, one rigid part, as brief 03 requires for stable echo cancellation. The leg servos are 15 to 30 cm away.

Servo noise is not in the echo reference and nobody sells a fix (brief 03). Three design responses: the head and legs hold still while a person is speaking; while Mashi walks it accepts only the wake word and touch, then stops to listen; and the wake word is trained on our own recordings of our own servos.

### 5.3 Camera and sensors

| Sensor | Part | Read by |
|---|---|---|
| Camera | Raspberry Pi Camera Module 3 Wide (12 MP, 120 degrees) | Pi, over a 300 mm flex cable through the hollow neck. Fallback if the flex fatigues in the week 5 test: a USB camera with the same sensor |
| Depth | VL53L8CX 8 x 8 zones, 4 m | Spine |
| Cliff | 2 single-zone time-of-flight sensors under the toes | Spine |
| Foot contact | 4 microswitches | Spine |
| Inertial | BNO085 on the pelvis plate (prototype); BMI088 class in the product | Spine, at 400 Hz |
| Servo feedback | Position, speed, load, temperature, voltage from all 14 | Spine |
| Touch | 3 copper pads | Head ESP32-S3 |
| Privacy lever position | 2 switches | Spine (read-only) |
| Battery | Voltage, current (INA226), pack temperature | Spine |

### 5.4 Displays and lights

Two Waveshare ESP32-S3 round AMOLED boards, 1.43 inch, 466 x 466 (about $30 each). True black, so the eyes disappear into the dark head when closed. The Pi sends gaze, lid and expression commands 50 times a second; each board animates on its own and falls back to a slow dozing animation if commands stop for one second. Eighteen SK6812 RGBW LEDs: 12 in the neck ring, 5 under the bill, 1 at the crest root.

### 5.5 Wiring and buses

| Link | Type | Notes |
|---|---|---|
| Spine to left leg, spine to right leg | Feetech serial bus, half duplex, 1 Mbps, two separate chains | Servo return delay set to zero (the factory default costs 8 ms per tick in brief 02). Pack voltage through a spine-controlled switch and a fuse per leg, 1,000 uF at each hip |
| Spine to head and tail | Dynamixel serial bus, 1 Mbps | 5.0 V rail |
| Pi to spine | USB serial plus a hardware "brain alive" line | 20 Hz heartbeat with counter and checksum |
| Pi to head | One USB 2.0 cable to a 4-port hub: voice processor, left eye, right eye, head microcontroller | Plus the camera flex, a 5 V pair, the 3-wire servo bus and 2 sense wires. Seven conductors and two cables through the neck |
| Leg harness | 3 servo wires plus 6 sensor wires per leg | Two spare conductors reserved at each ankle |

Wi-Fi is the Pi's own pre-certified radio. Setup uses a temporary Wi-Fi access point and a local page, not Bluetooth, so the product can ship with Bluetooth off and avoid a second radio test and the Bluetooth listing fee (brief 05, unverified).

### 5.6 Battery and charging

| Item | Choice |
|---|---|
| Cells | 3 x Samsung 50S 21700 in series, 5.0 Ah, 25 A rated, $9.99 each |
| Energy | 3 x 3.6 V x 5.0 Ah = 54 Wh, under the 100 Wh shipping threshold |
| Voltage | 12.6 V full, 11.1 V nominal, 9.6 V cut-off. Feeds the leg servos directly |
| Protection | 3-cell, 20 A protection and balancing board inside the cartridge; temperature sensor read by the spine |
| Form | A rigid cartridge that slides out under the tail after two captive screws. No glue, no software pairing. This is the user-replaceable battery the EU requires from 2027-02-18 (unverified date) |
| Rails | 5.1 V 5 A converter for the Pi; a second 5 V 3 A converter for head servos, audio, displays and sensors |
| Charger | Prototype: a USB-C power delivery module (IP2368 class) on the robot's own port, and a 3-cell constant-current charger fed from the perch contacts, joined by diodes. About 25 W, a full charge in about 2.6 h (est.). Product: one TI BQ25798 with both inputs |
| Perch | An oval mat, 210 x 170 x 14 mm, weighted to 300 g, USB-C in from a certified third-party 45 W adapter. Contacts: a centre disc 16 mm across and a concentric ring from 44 to 64 mm in a shallow dish. The two pins on the rump keel land on disc and ring at any heading, with 8 mm of position tolerance. The perch energises its contacts only after it reads an identification resistor across them |
| Peak current | About 72 W in a servo burst, 7.5 A at 9.6 V, well inside one cell's rating |

The hand-built prototype pack is never shipped or left charging unattended. The product pack comes from a pack maker with UN 38.3 and IEC 62133-2 already done.

### 5.7 Power budget and runtime

Figures in watts. Computer, sensor and audio rows follow brief 03's prototype budget. Servo rows are my estimates. When Mashi sits on its perch or on the floor, the spine switches the leg servo rail off entirely.

| Load | Idle, seated | Conversing, seated | Moving (walking and talking) |
|---|---|---|---|
| Pi 5 | 3.0 | 4.5 | 6.0 |
| Voice processor and microphones | 0.5 | 0.5 | 0.5 |
| Camera | 0.2 | 1.0 | 1.0 |
| Eyes | 0.6 | 0.8 | 0.8 |
| Spine, IMU, depth and cliff sensors | 0.35 | 0.65 | 0.95 |
| Amplifier and speaker | 0.05 | 0.8 | 0.3 |
| LEDs | 0.1 | 0.3 | 0.3 |
| Fan | 0.1 | 0.3 | 0.5 |
| Head and tail servos | 0.5 | 1.5 | 1.0 |
| Subtotal on the 5 V rails | 5.4 | 10.35 | 11.35 |
| Converter loss, 10% | 0.6 | 1.15 | 1.26 |
| Leg servos, direct from the pack | 0 | 0 | 14.0 |
| **Total** | **6.0** | **11.5** | **26.6** |
| **Runtime on 48.6 Wh usable (90%)** | **8.1 h** | **4.2 h** | **1.8 h** |

- Conversing while standing adds about 2.4 W for the legs: 13.9 W, 3.5 h.
- Mixed use (60% idle, 30% conversing, 10% moving) averages 9.7 W: **5.0 h**.
- The 1.8 h walking figure is what the battery allows. Servo heat allows less: plan walking in bouts of two to three minutes (section 6.4).
- Mashi lives on its perch and gets up for moments. That is the design, not a limitation to hide.

### 5.8 Compliance choices already built in

Adult product: box marked 14+, account holder 18+, adult marketing and channels, no toy retail (brief 05). One pre-certified radio, antenna untouched. USB-C input and someone else's certified adapter. No coin cells. Screws throughout, spare servos, feet and packs sold. Unique per-device password printed inside the battery door, no "skip password" path, signed updates with rollback, a software bill of materials from day one. Joints enclosed or booted to toy-grade pinch rules even though it is not a toy.

---

## 6. Mobility

### 6.1 How it moves

Mashi walks on two legs with a learned gait, and that is its only way of getting around. The walk is a waddle on purpose: with no ankle roll the body rocks from foot to foot, and the tail and head counter-swing against it.

| Mode | What it is | How it is controlled |
|---|---|---|
| Perch | Sits back on the rump keel and both feet, a stable tripod, body pitched back 12 degrees, leg servos off | No control needed |
| Stand and express | Both feet down. Body height 95 to 156 mm at the hip, pitch up to 25 degrees, roll 12, yaw 20 | Week 3: scripted inverse kinematics. Week 9: a learned standing policy that also resists pushes |
| Sit down, stand up | Between perch and stand. The keel stays on the ground until the feet are under the weight, so every frame is statically stable | Scripted keyframes |
| Walk | Forward to 0.14 m/s, back to 0.08, sideways to 0.08, turn to 0.8 rad/s | Learned policy, 50 Hz |

### 6.2 How the control policy is obtained

The recipe is the one both open duck projects follow (brief 02), on our own body.

1. **Model.** Export our CAD to a MuJoCo model. Replace estimated link masses with weighed ones in week 4.
2. **Actuators.** Measure the STS3215 12 V on a pendulum bench with Rhoban's BAM tool: voltage law, friction, back-EMF. A pre-fitted STS3215 model ships with BAM, but for the 7.4 V servo Open Duck uses, so we refit. Model backlash as a passive hinge of 0.5 to 1 degree on every joint.
3. **Training.** mjlab (MuJoCo Warp, Apache-2.0, version pinned at 1.6.1) with PPO and a small network, 4,096 simulated robots in parallel. A usable gait takes 1 to 2 hours on one GPU per Microduck's README (GPU model not stated). One desktop with an RTX 4090 class card is enough.
4. **Reward.** Track the commanded velocity, imitate a reference gait from our own parametric walk generator, small penalties on torque and jerky actions. The reference gait is where the character is designed: sway, cadence, foot lift.
5. **Inputs and outputs.** In: gyro, gravity direction, command, 10 leg joint positions and speeds, last action, gait phase, foot contacts, head yaw and pitch. Out: 10 leg joint targets. The head and tail stay outside the policy so they are free for expression; the policy is trained to tolerate them.
6. **Randomisation.** Floor friction, link masses, centre of mass by 5 cm, servo gains, delays of 0 to 40 ms, pushes every 5 to 10 s, sensor noise, pack voltage from 9.6 to 12.6 V, head pose.
7. **Deployment.** Export to ONNX with the observation normaliser baked in (leaving it out is a recorded failure in brief 02). During development the policy runs on the Pi on an isolated core and the spine passes joint targets through, which gives a daily train-and-try cycle. A frozen policy is then compiled into the spine as plain C, so balance no longer depends on Linux.
8. **Software before hardware.** The whole robot stack runs against the simulated body first.

Open Duck's code is used as reference only; its shape is not used. BAM's licence must be confirmed before product use.

### 6.3 Day one and deferred

"Day one" is the end of week 12.

**Works on day one**

- Stand, crouch, stand tall, bow, sway, sit on the perch, stand up from it.
- Walk forward on hard flat floors (wood, tile, laminate) at about 0.10 m/s, stop, turn on the spot. Target for the demo: walk 2 m, turn 90 degrees, walk 1 m, in at least 8 of 10 attempts. This is a target, not a promise (see below).
- Recover from moderate pushes while standing.
- Walk toward a voice or a person for up to about 1.5 m, stopping for obstacles and floor edges.
- Fall softly, report it, and wait to be stood up.

**Deferred, with honest dates**

| Capability | When | Why not day one |
|---|---|---|
| Robust flat-floor walking (hours without a fall) | Months 3 to 5 | Brief 02's estimate for an original body on the open toolchain |
| Carpet, thresholds of 10 to 15 mm, slopes | Months 4 to 6 | Needs rough-terrain training and more sim-to-real work |
| Getting up after a fall | Months 4 to 6 | A separate learned skill |
| Sitting itself onto the perch | Months 4 to 9 | Precise docking on legs is hard (brief 03). On day one it walks to within about 20 cm and asks |
| Walking on tables | Off by default until cliff sensing has a long clean record | A 75 cm fall is 14 J |
| Going to named rooms | Later | No mapping on day one; moves are relative and short |
| Living-room durability over hundreds of hours | 12 to 18 months | Brief 02's estimate; needs a 500-hour life test |

The honest summary: brief 02 puts first steps on an original body at 6 to 10 weeks and robust walking at 3 to 5 months. This plan aims for first untethered steps in week 8. If the gate in week 9 is missed, the week 12 demo shows standing, turning and stepping on a safety line, and everything in sections 7 and 8 that does not need walking still works. The walk is what makes people fall for Mashi, so it is shown as soon as it is real and not before.

A hedge that costs almost nothing now: each foot shell keeps a 36 x 20 mm empty bay in the heel and each ankle harness carries two spare wires, so a small roller could be tried later. No wheels are part of this concept.

### 6.4 Heat, noise and duty

- **Heat.** One user test in brief 02 tripped the STS3215's 70 C cut-out after about 110 minutes of continuous motion. Mashi's knees work at 45 to 64% of rated torque. The spine reads every servo temperature: at 55 C it slows the gait, at 62 C it finishes the step and sits ("I need to sit a moment"), at 68 C it cuts that servo once seated. Air is drawn in under the skirt, past the hip servos and the Pi, and out under the tail.
- **Noise.** Metal-gear servos whine and feet tap. Soft soles and the skirt help. I expect it to be clearly audible in a quiet room (est., unmeasured). Walking in short purposeful bouts is part of the answer.

---

## 7. The Claude brain

### 7.1 Processes on the robot

| Process | Where | Job | Needs the internet |
|---|---|---|---|
| Spine firmware | Teensy | Motors, limits, watchdog, walking policy | No |
| `spined` | Pi | Link to the spine, heartbeat, state feed, development policy runner on an isolated core | No |
| `charactd` | Pi | Character engine: idle life, attention, expression state machine, arbitration between reflexes and Claude's requests, local motion planner with obstacle and cliff veto | No |
| `voiced` | Pi | Wake word, voice activity, end of turn, speech to text, text to speech, barge-in | Only for cloud speech |
| `seed` | Pi | Camera, person detector (box only, no identity), depth processing | No |
| `braind` | Pi | Product mode: the fast voice path and the Agent SDK session, the body tools, the policy gate, memory | Yes |
| `body-mcp` | Pi | The same body tools as a local MCP server, for the unmodified Claude Code in owner mode | No |
| `claude remote-control` | Pi | Owner mode only: Anthropic's own binary, started as a service | Yes |
| `consoled` | Pi | Local web console on the home network: setup, key entry, memory editor, skills, joystick, logs, a terminal | No |
| `updated` | Pi | Signed updates with two system partitions and rollback | For downloads |

### 7.2 The tool interface to the body

Claude can ask for motion only through these eleven tools. None of them exposes a joint, a torque or a motor command.

| Tool | Arguments | Returns |
|---|---|---|
| `status` | none | Battery, posture, mode, privacy lever position, faults, online or offline |
| `stop` | none | Always allowed; halts motion and stands or sits |
| `pose` | `perch`, `stand`, `tall`, `crouch`; optional lean and tilt in degrees | Final posture |
| `walk` | `forward_m` from -0.3 to 1.0, `turn_deg` from -180 to 180, `speed` slow or normal | Distance actually covered and why it stopped |
| `look` | `person`, `sound`, a direction, or yaw and pitch; optional head tilt | Where it ended up looking |
| `express` | One of about 12 named states, intensity 0 to 1 | Done |
| `gesture` | A named clip: nod, shake, bow, wiggle, stretch, tuck, and any installed by skills | Done |
| `see` | `glance` (640 x 480) or `detail` (1024 x 768) | The image, or "shutter closed" |
| `say` | Text, optional style | Done. For text sessions such as Remote Control |
| `listen` | Seconds, up to 30 | Transcript, or "microphones off" |
| `sound` | A named chirp | Done |

In the Agent SDK these are in-process tools (`mcp__body__*`), marked always-loaded so Claude does not spend a round trip finding them. Whether the Python helper exposes that setting is (unverified); if not, the tools are served by `body-mcp` with the server-level setting.

### 7.3 The safety layer

Three layers sit between Claude and a motor. Only the third is the safety system.

1. **Policy gate (on the Pi, inside the agent).** A `PreToolUse` hook on every body tool with `on_failure="block"` and a 2-second timeout, because hooks otherwise fail open (brief 04). It refuses walking while charging, clamps arguments, rate-limits, and returns `{}` when it has no opinion. Useful, not trusted.
2. **Local motion planner (on the Pi, `charactd`).** Turns "walk 0.5 m" into velocity commands that each expire after 2 seconds, watches the depth and cliff sensors, and stops for obstacles and edges. Useful, not trusted.
3. **The spine (separate microcontroller, final say).** It accepts only a short list of command frames: mode, velocity with expiry, posture with expiry, head target, tail pattern, stored clip, heartbeat, state request. Raw joint targets are accepted only in development builds with a jumper fitted. Whatever arrives, it enforces:

| Limit | Value |
|---|---|
| Joint position | Software stops 3 degrees inside every mechanical stop |
| Joint speed | Legs 4.7 rad/s in the gait, 2 rad/s in scripted moves; head 5 rad/s, 2 rad/s when something is within 250 mm or a touch pad is active |
| Torque | Leg servos capped at 70% of stall, ankles 50%; head and tail servos at 0.6 A. Stall for 100 ms: that joint goes slack and motion stops |
| Temperature | Slow at 55 C, sit at 62 C, cut at 68 C; no charging outside 0 to 45 C |
| Tilt | If the body is past recovery or will be within 150 ms, go to a low-gain damped state and crumple softly (a behaviour brief 02 says to copy from Microduck) |
| Lifted | Both feet off the ground plus the motion signature of being picked up: pause the gait, relax the legs |
| Edges | A toe sensor that loses the floor vetoes forward motion |
| Battery | Sit at 9.9 V under load, shut down at 9.3 V |
| Command expiry | Any velocity or posture command not renewed in time becomes "stand still" |
| Brain lost | No valid heartbeat for 100 ms: stop stepping. For 1 s: sit down. Seated: leg power off |
| Stop button | Press: controlled sit, then leg power off. Hold 2 s: a hardware latch cuts leg power regardless of firmware |

**Network lost.** Because every motion command expires, a brain that loses its connection to Claude simply stops renewing them. Mashi finishes its step, stands, and sits if it was walking. This is the safe state Anthropic's usage policy asks for when the connection to its services is lost, and it is enforced by a controller independent of model output. Whether a robot this small falls under that policy's consumer-device exclusion is (unverified), so the design meets the stricter requirements anyway.

Once the policy runs on the spine (week 9), a brain crash mid-stride gives a controlled stop and sit. Before that, in development, it gives the soft crumple.

**Untrusted content.** Text that Claude reads in mail, web pages or tool results can try to give it instructions. Two things limit the damage: the body tools cannot do harm by design, and any action that writes to the outside world (send, buy, delete) needs the owner's spoken yes. That uses `default` permission mode with the `canUseTool` callback, not `dontAsk`, which would deny silently (brief 04).

### 7.4 Voice loop and latency budget

Anthropic has no public speech API (briefs 03 and 04), so speech is chained around Claude.

1. **Wake.** A wake-word model we train ourselves (openWakeWord's training code is Apache-2.0; its pretrained models are non-commercial and are not used), or a touch on the crown, or a follow-up within 8 seconds.
2. **Hear.** The voice processor's beam and echo cancellation; Silero voice activity detection.
3. **End of turn.** Cloud speech-to-text with built-in end-of-turn, or a silence timer plus the Smart Turn model (BSD licence) on the Pi.
4. **Acknowledge.** At 200 ms the character engine tilts the head, changes the eyes and chirps. No model is involved.
5. **Think.** The transcript goes to the fast path: a direct streaming call to Claude Haiku 5.5 with thinking disabled or effort set low. Haiku 5.5 thinks by default, which delays the first word (brief 03). It answers directly or hands a task to the agent session.
6. **Speak.** Sentences are sent to text-to-speech as they arrive and played through the voice processor.
7. **Barge-in.** If the owner speaks over it, the session is interrupted. Fallback: only the wake word or a touch interrupts.

| Stage | Budget (ms) | Basis |
|---|---|---|
| End-of-turn decision | 250 to 500 | Brief 03 (cloud figure unverified) |
| Final transcript | 0 to 100 | Streaming |
| Claude first token, then a speakable clause | 600 to 1,000 | Third-party figures for the older Haiku (unverified); Haiku 5.5 not measured |
| Text-to-speech first audio | 130 to 250 | (unverified) |
| Playback buffer | 40 to 100 | (est.) |
| **End of speech to first spoken word** | **about 1,000 to 2,000** | Estimate, not measured. Target: half of turns under 1.2 s, 95% under 2.0 s |
| End of speech to physical acknowledgment | 200 | Local |

Agent tasks take seconds to minutes. The fast path says one bridging line, the tail starts ticking, and the result is spoken when it is ready.

Speech services: cloud by default (Deepgram for speech-to-text; Cartesia or ElevenLabs for the voice; all prices and latencies unverified). Offline fallback: Moonshine streaming speech-to-text (MIT for the streaming models) and a local voice. Piper is GPL-3.0, fine for the prototype, and needs a licence review or a replacement for the product. Arabic and English both work through cloud speech on day one, subject to checking each vendor's Arabic support; offline speech is English only until a commercially licensed Arabic model is confirmed.

### 7.5 Which model does what

| Model | ID | Job on Mashi |
|---|---|---|
| Claude Haiku 5.5 | `claude-haiku-5-5` | The voice loop, camera glances, routine tasks (timers, weather, lights), nightly memory tidy-up by batch. Context held to a rolling 8,000 to 12,000 tokens, far below the 100,000-token threshold above which every token costs five times as much |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | The default agent: multi-step tasks with tools, connectors, code |
| Claude Opus 5.5 | `claude-opus-5-5` | Hard planning or coding on request, with a spending cap per task |
| Claude Fable 5.2 | `claude-fable-5-2` | Not used by default. An owner can choose it for long jobs |

### 7.6 Memory and skills

- **Memory** is a folder of plain Markdown files on the robot: `people.md`, `house.md`, `preferences.md`, a dated journal, plus `CLAUDE.md` for identity and the SDK's own memory folder. The owner reads and edits it in the local console. A nightly batch job on Haiku summarises the day and prunes. Nothing is stored on our servers. Audio is deleted after transcription; camera frames are dropped from history after each turn.
- **Skills** are standard `SKILL.md` folders in `~/.claude/skills/`. A skill may carry motion clips as JSON keyframes, which the spine validates against its limits before they can be played. Owners write their own or install ours. The format is open and local.
- **Sessions.** One long-lived agent session on Sonnet with compaction and a memory cap (the SDK process is recycled daily, since its memory grows with session length). The Claude Code version is pinned, because a documented future change to `claude -p` defaults could alter behaviour after an update.
- **Who is asking.** Mashi does not identify people by face or voice. Tools that touch the owner's accounts are unlocked for 30 minutes by the owner from the phone or the console; otherwise anyone in the room gets guest abilities: conversation, timers, the house controls. Face recognition is not in the day-one build. If it is added later it is opt-in per person, enrolled and stored on the device, and off by default.

### 7.7 The two connection modes

| | Product mode | Owner mode |
|---|---|---|
| What runs | Our agent on the Claude Agent SDK | Anthropic's unmodified Claude Code binary, preinstalled |
| Sign-in | An Anthropic API key. Either the owner's own key, typed into the robot's local console and stored only on the robot, or an optional paid plan where our gateway holds the key and the robot holds a device token | The owner runs `claude` in a terminal on the robot (over SSH or the console's terminal page) and signs in through Anthropic's own browser flow. Our software never sees, stores or relays the credential; the binary keeps it in its own file on the robot |
| Branding | "Mashi, Powered by Claude" | Plain text only: "runs Claude Code" |
| Voice conversation | Yes, the fast path on Haiku | Through the `listen` and `say` tools inside the owner's own session. A hands-free voice bridge into that session stays off in shipped units until Anthropic confirms in writing that it is allowed (the docs do not settle it; brief 04). It is on in the founder's own prototype, which is ordinary individual use |
| Agent tasks with the body | Yes | Yes, through the same body tools registered in the workspace `.mcp.json` |
| The owner's claude.ai connectors | No. The owner adds MCP servers locally (Home Assistant takes two commands) | Yes, fetched automatically |
| Remote Control from the Claude app | No | Yes: `claude remote-control --name "Mashi"` runs as a service. The phone sends text and photos; execution stays on the robot |
| Skills | Folders on the robot | The same folders. Whether account skills sync to the robot is (unverified): briefs 01 and 04 disagree |
| Who pays Anthropic | The owner's key, or the plan | The owner's own Claude subscription |
| Environment | API key or gateway address set | No API key and no gateway address in the environment, or Remote Control is refused and connectors do not load |

Owner mode has real costs, stated in the setup flow: a paid Claude plan is required, the sign-in expires and must be renewed in a browser, and plan limits assume ordinary individual use. Mashi reads `claude auth status` and tells the owner a few days before the sign-in ends. The onboarding flow is sent to Anthropic for written confirmation in week 1, and "sign in with your Claude account" does not appear in marketing until it is approved.

The founder's prototype uses owner mode with the founder's own subscription, which is permitted today (brief 04, section 6).

**Offline and no-brick.** With no internet Mashi still wakes to its name, understands a fixed set of spoken commands (come here, sit, stand, quiet, time, timers, battery, lights through a local Home Assistant), walks, expresses, charges, and can be driven from the local console. It needs no account with us for any of this. The body tool protocol is published, skills are an open format, the owner can supply their own API key, and a written end-of-life commitment covers release of the gateway code and of the key that lets owners install their own signed firmware.

### 7.8 Monthly usage cost per owner

Token prices are Anthropic's list prices read in the briefs. Usage counts are assumptions, so every total is an estimate (unverified until measured on a real session).

A typical owner, one or two adults:

| Line | Per day | Per month |
|---|---|---|
| Voice turns on Haiku 5.5 | 40 | $0.28 |
| Conversation starts | 10 | $0.23 |
| Agent tasks on Sonnet 5.5 at $0.116 each | 3 | $10.44 |
| Routine tasks on Haiku 5.5 at $0.007 each | 6 | $1.26 |
| Camera glances on Haiku | 40 | $0.05 |
| Detailed looks on Sonnet | 5 | $0.31 |
| Web searches | 60 a month | $0.60 |
| Nightly memory batch | 1 | $0.30 (est.) |
| **Claude total** | | **about $13.50** |

- With cold caches a Sonnet task costs about $0.17, which lifts the total to about **$18**.
- Brief 04's other profiles: about $4 for a light single user, $26 to $31 for a family of four, about $153 for a power user. Agent task count and model choice are the whole bill.
- Cloud speech is separate: about 10 hours a month at $0.56 to $1.36 an hour is **$6 to $14** (unverified prices). Offline speech brings that to zero.
- In owner mode the Claude cost is the owner's existing subscription, within its limits.

We do not pay for anyone's Claude usage out of the hardware price. That is the cost line that left earlier companion robots dark (brief 01).

---

## 8. What it does that no current robot does

No shipping robot in brief 01 combines a walking character, a finished product, and an agent that works with the owner's own tools. Microduck walks but is a developer kit with no agent on board; the community agents listed for it run on another computer and mostly in simulation. Reachy Mini converses but cannot move around. Loona, EMO and Vector are finished but roll and run shallow cloud chat.

### 8.1 Five demonstrations a reviewer can film

1. **The rubber duck that answers back, and walks over to do it.** The developer explains a failing test aloud. Mashi, with the repository checked out on its own computer, cocks its head, listens, then says which line is wrong. Told to fix it, its tail starts ticking while Claude Code runs the tests on board. When they pass it stands up from its perch, walks a metre and a half across the floor to the developer's chair, looks up and reports, and offers the diff.
2. **One brain, driven from the phone.** From another room the owner opens the Claude app, picks the "Mashi" Remote Control session and types: "Is the balcony door open? Send me a photo." Mashi stands, walks to the door (a short, pre-shown route), looks, and the photo and answer arrive in the app. No custom app is involved.
3. **A morning briefing with its whole body.** The owner walks in. Mashi lifts its head out of the sleeping-duck tuck, stretches one leg and then the other, takes two steps toward them, and gives a briefing from the owner's own calendar and mail through their claude.ai connectors, with nothing set up on the robot. Addressed in Arabic, it answers in Arabic.
4. **Safety you can see.** The reviewer shoves it while it stands; it staggers, recovers and gives a one-eyed look. They fold the crest: the shutter drops over the camera, both indicator lights die, and Mashi tucks its head. They pull the Wi-Fi mid-walk: it stops, sits, says it is offline, and still answers "what time is it" and comes when called. They kill the brain process: it sits down on its own.
5. **It writes its own trick.** "Mashi, when I say 'thank you, thank you', take a stage bow." Claude writes a new skill file and a motion clip, the clip is checked against joint, speed and balance limits on the Pi and again by the spine, and Mashi performs it. The file is there in the console to read, edit and share.

### 8.2 Five everyday uses at month six

1. **Build and job watcher.** It watches long Claude Code jobs and deployments, asks for permission prompts aloud ("Claude wants to run the migration. Okay?"), and walks over or wags when they finish.
2. **Briefings and triage.** Morning and evening summaries from the owner's own mail, calendar and task tools, shaped by what its editable memory says the owner cares about.
3. **House voice.** Lights, heating and scenes through Home Assistant, including the basic commands when the internet is down. "Good night" turns the house off and sends Mashi to its perch to tuck in.
4. **Focus companion.** For a work block it turns its back and tucks (the owner can fold the crest too). At the break it stands, stretches and walks a lap, which gets the owner up as well. Reminders arrive on legs, which are harder to ignore than a notification.
5. **Household memory.** "Remember the plumber comes Thursday." Shopping lists into the owner's own notes app. Recipes read step by step from the kitchen counter, in Arabic or English. Guests can chat with it without reaching anything of the owner's.

---

## 9. Bill of materials

### 9.1 Prototype, one unit with spares

Source classes: **maker** = maker retailers such as DFRobot, Seeed, Adafruit, Pololu, PJRC; **Pi** = Raspberry Pi resellers; **cells** = battery specialist; **market** = Asian marketplaces; **local** = hardware store; **self** = printed or made in-house.

| # | Item | Qty | Unit $ | Line $ | Source | Price status |
|---|---|---|---|---|---|---|
| 1 | Feetech STS3215, 12 V, 30 kg-cm | 12 (10 + 2 spare) | 22.00 | 264.00 | maker | unverified |
| 2 | Dynamixel XL330-M288-T | 5 (4 + 1 spare) | 27.49 | 137.45 | maker | unverified |
| 3 | USB bench adapters for both servo buses | 1 set | 40.00 | 40.00 | maker | est. |
| 4 | Raspberry Pi 5 8 GB | 1 | 180.00 | 180.00 | Pi | unverified; reports range $130 to $180 |
| 5 | Active cooler and 64 GB microSD | 1 | 17.00 | 17.00 | Pi | memory, from brief 03 |
| 6 | Teensy 4.1 | 1 | 31.50 | 31.50 | maker | my memory |
| 7 | Spine carrier: bus buffers, perfboard, connectors | 1 set | 12.00 | 12.00 | maker | est. |
| 8 | BNO085 IMU breakout | 1 | 29.50 | 29.50 | maker | as seen in brief 03 |
| 9 | Small ESP32-S3 board for the head | 1 | 15.00 | 15.00 | maker | memory, from brief 03 |
| 10 | USB 2.0 hub board, 4 ports | 1 | 8.00 | 8.00 | market | est. |
| 11 | reSpeaker Flex XVF3800 Circular-4 | 1 | 52.00 | 52.00 | maker | unverified |
| 12 | 36 mm 4 ohm speaker and MAX98357A | 1 | 10.00 | 10.00 | maker | memory, from brief 03 |
| 13 | Camera Module 3 Wide | 1 | 40.00 | 40.00 | Pi | as seen in brief 03 |
| 14 | 300 mm camera flex cable | 1 | 4.00 | 4.00 | Pi | est. |
| 15 | VL53L8CX carrier | 1 | 24.95 | 24.95 | maker | as seen in brief 03 |
| 16 | Single-zone time-of-flight breakouts | 2 | 8.00 | 16.00 | maker | est. |
| 17 | Foot contact microswitches | 4 | 1.00 | 4.00 | market | from Open Duck's parts list |
| 18 | SK6812 RGBW LEDs and copper tape | 1 set | 5.00 | 5.00 | market | as in brief 03 |
| 19 | Privacy lever parts: 2 switches, 2 LEDs, spring, detent ball | 1 set | 4.00 | 4.00 | market | est. |
| 20 | Waveshare ESP32-S3 round AMOLED 1.43 inch | 2 | 30.00 | 60.00 | maker | $26.99 to $31.99 in brief 03 |
| 21 | Samsung 50S 21700 cells | 6 (two packs) | 9.99 | 59.94 | cells | as seen in brief 03 |
| 22 | 3-cell 20 A protection and balancing board | 2 | 8.00 | 16.00 | market | est. |
| 23 | Cartridge hardware: holders, nickel strip, connector, temperature sensor | 2 sets | 6.00 | 12.00 | market | est. |
| 24 | USB-C charger module and 5.1 V 5 A converter | 1 set | 30.00 | 30.00 | market | est., from brief 03 |
| 25 | Second 5 V 3 A converter | 1 | 8.00 | 8.00 | maker | est. |
| 26 | Servo power switch, fuses, current monitor, power switch, stop button | 1 set | 15.00 | 15.00 | maker | est. |
| 27 | 45 W USB-C adapter, certified | 1 | 20.00 | 20.00 | local | est. |
| 28 | Perch parts: power trigger board, contact disc and ring, spring pins, weight | 1 set | 21.00 | 21.00 | market | est. |
| 29 | Filament: 1.2 kg PETG, 0.25 kg TPU | 1 set | 45.00 | 45.00 | maker | est. |
| 30 | Inserts, screws, 10 idler bearings, horns | 1 set | 40.00 | 40.00 | market | est. |
| 31 | Spacer-mesh fabric, silicone casting kit, primer, paint | 1 set | 35.00 | 35.00 | local | est. |
| 32 | Wire, servo leads, connectors, sleeving | 1 set | 30.00 | 30.00 | market | est. |
| | **Subtotal** | | | **1,286.34** | | |
| | Contingency 10% | | | 128.63 | | |
| | **Prototype total** | | | **about $1,415** | | |

This is inside brief 02's budget of under $1,500 per prototype. Everything is off the shelf, assembled with a desktop printer, hand tools and a soldering iron. There are no custom circuit boards in the prototype.

Programme parts cost for the 12 weeks: unit 1 at $1,415, a second unit at about $1,250, the single-leg test rig at about $90, four STS3250 samples at about $450 (unverified), GPU time at about $150 if rented (est.). **About $3,400.** An optional Open Duck Mini as a practice robot adds about EUR 388.

### 9.2 Production estimate at 1,000 units

All lines are estimates built from brief 03's product stack and brief 05's manufacturing figures.

| Group | Basis | $ |
|---|---|---|
| Leg actuators, 10 | STS3215 class at about $12 in volume. The single-unit marketplace price of the 7.4 V version is $13.89 (brief 02) | 120 |
| Head and tail actuators, 4 | Small bus servos at about $15 | 60 |
| Computer | Compute Module 5, 4 GB, Wi-Fi, storage: $95 to $110 (unverified) | 105 |
| Our main board | Carrier, spine microcontroller, face microcontroller, IMU, power stage, bus drivers, board and assembly | 58 |
| Voice | XVF3800 with 4 microphones, smart amplifier, 36 mm driver | 19 |
| Camera | Wide 12 MP module | 30 |
| Depth, cliff, contact, touch | | 14 |
| Eyes | Two bare 1.43 inch AMOLED panels at $8 to $12 (unverified) | 20 |
| Battery | 3 x 21700 cartridge with fuel gauge, certified by the pack maker | 40 |
| Charger | BQ25798 and USB power delivery | 7 |
| Perch and certified adapter | | 22 |
| Plastics and soft parts | About 18 moulded parts, TPU feet, silicone crest, knitted skirt | 36 |
| Fasteners, bearings, horns, harnesses, shutter mechanism | | 26 |
| Packaging and printed matter | | 10 |
| Assembly and test, 45 to 75 minutes | | 8 |
| **Subtotal** | | **575** |
| Factory margin, 12% | | 69 |
| **Ex-works cost, 4 GB** | | **about $645** |
| **Ex-works cost, 8 GB** | Module at $200 (unverified retail) | **about $750** |

Not in this figure: tooling ($40,000 to $120,000), certification ($60,000 to $130,000 for US, EU, UK and Gulf), freight, duty (US tariffs are volatile; brief 05 holds 10 to 35% uncertainty, unverified), warranty.

Cost-down levers for later runs: volume servo pricing direct from Feetech, a cheaper 4 GB computer module, integration of the small boards.

### 9.3 Retail price

**$1,590, sold direct, including the perch, one battery and a two-year warranty.** If measurement shows the software needs the 8 GB module at today's memory prices, $1,790.

Reasoning:

- Brief 05's rule of thumb is 2.5 to 3 times cost when selling direct, and it notes that crowdfunding at 2 times usually loses money. $1,590 is 2.47 times the 4 GB cost; $1,790 is 2.39 times the 8 GB cost.
- At $1,590 with about 8% for freight and duty the landed cost is about $695, a gross margin of about 56%. After a 7% warranty and returns reserve, payment fees, shipping and support, about $665 per unit remains (est.). A first run of 1,000 units covers the external development spend brief 05 estimates ($270,000 to $620,000) but not salaries. That is thin, and it is the honest position for a 14-servo walker in year one.
- We do not chase Microduck's $399 (unverified whether introductory). Its fifteen servos alone cost about $412 at retail (unverified), so that price is a subsidy a startup cannot match. Mashi sits where buyers expect a finished product, and it is aimed first at people who already pay $100 to $200 a month for Claude and want it to have a body.
- The owner pays for the brain: their own key, their own Claude plan, or an optional plan from us at about $12 a month for cloud voice and a capped managed allowance (est.). Nothing that affects safety, local control or offline use is ever behind that plan.
- Sell only at the stage where units are built with production parts, only into certified regions, and to adults.

---

## 10. Twelve-week prototype plan

Written for three people: **A** mechanics and industrial design, **B** firmware and locomotion, **C** brain and voice. A solo builder skips the second unit and the practice robot, and should expect week 12 to deliver the perch demo plus tethered stepping, with free walking in months 4 to 5.

| Week | Body (A) | Motion (B) | Brain (C) | Exit test |
|---|---|---|---|---|
| 1 | Order every part, servos first. Lock leg geometry and the 1.90 kg mass ledger. First simulation model from the CAD skeleton | Install mjlab with pinned versions; reproduce an open duck gait in simulation to learn train, export, run. Spine firmware: both servo buses at 1 Mbps, zero return delay | Pi bring-up. Install the Agent SDK and Claude Code; check the 16K-page kernel issue. Founder signs in. Remote Control test. Measure Haiku 5.5 time to first word from the Pi. Send Anthropic the written question on owner mode | A tool call from Claude moves one servo through the spine |
| 2 | Print one leg and the test rig: a single leg under a 1.65 kg carriage on a vertical rail, the true one-leg load | Fit the actuator model with BAM for the STS3215 12 V and the STS3250 samples. Heat test: 30 minutes of squats at 0.5 Hz and a 5-minute hold at 90 degrees | Bench voice loop: microphones, placeholder wake word, cloud speech, Haiku streaming, voice out. First latency numbers | **Gate 1.** Knee stays under 60 C and measured peak is at least 2.5 times static. If not, fit STS3250 at the knees or cut mass |
| 3 | Print pelvis and both legs; assemble; zeroing jig | Scripted stand, crouch, sit, weight shift on a safety line. First walking policy trained on the fitted actuator model | Body tools drive the simulated robot through the same code path as hardware. Eye firmware: gaze, lids, blink | Lower body, ballasted to 1.9 kg, squats 50 times |
| 4 | **Gate 2: legs frozen.** Build the head: gimbal, eyes, microphones, speaker, camera, crest lever | Weighed masses into the model; retrain. Learned standing on hardware under a gantry. Limits, watchdog, first soft-fall | Tune echo cancellation in the real head. Record servo noise. Train the wake word with it | Stands 60 s and takes light pushes. Head turns to a voice |
| 5 | Body shell, battery cartridge, power, charging. Full assembly. Neck cable test, 10,000 cycles | Sit-down and stand-up sequences. Picked-up detection. First tethered stepping on the spot | Fast path plus agent session. Policy gate. Memory files. Expression clips: attention, listening, thinking, joy, doubt | **Gate 3.** Complete robot weighs 2.10 kg or less |
| 6 | Fixes from assembly; skirt pattern | Tethered forward steps. Daily train-and-try cycle starts | **Milestone 1, the perch demo:** seated and standing character with voice, Claude agent, the founder's connectors, privacy lever, and a safe sit when the brain process is killed or Wi-Fi is pulled | Milestone 1 filmed |
| 7 | Build the perch; charging on it | Walking iteration. Foot contacts into the policy. Temperature logs while walking | `walk` and `look` through the local planner with obstacle stop and edge veto. First three skills: briefing, rubber-duck debugging, house control | 5 untethered steps |
| 8 | Paint and finish on unit 1 | 10 untethered steps, stop, turn on the spot | Owner mode: the phone drives the body tools through Remote Control. First offline mode | Untethered 1 m walk |
| 9 | Second unit parts printed | **Gate 4, the walking gate.** If 10 consecutive untethered steps on a hard floor: go on to 2-minute bouts and velocity tracking, and compile the frozen stand and walk policies into the spine. If not: scope the demo to standing, turning and stepping on a safety line; walking work continues past week 12 | Low-battery behaviours. Confirmation by voice for outside actions | Gate decision recorded |
| 10 | Second unit assembled | Soft-fall tuning on mats. Push recovery while standing | Five demonstrations scripted end to end. Latency tuned toward 1.2 s median | Each demo runs once without help |
| 11 | Skirt, crest, final finish | Reliability week: 20 cumulative hours of standing and walking across units. Log every fall and fault; fix the top five | Memory editor and skills page in the console. Start the risk assessment file | Fault log closed for the top five |
| 12 | Build and repair guide | Measured figures: mass, knee margins, servo temperatures, walking success rate | Measured figures: runtime, latency median and 95th percentile, monthly cost on real use. Film the five demonstrations | Demo freeze and a one-page sheet of what is proven and what is deferred |

---

## 11. Top risks and how each is retired early

| # | Risk | Why it matters | How it is retired, and when |
|---|---|---|---|
| 1 | The walk is not stable by week 12 | It is the whole premise. Brief 02 gives 6 to 10 weeks to first steps and 3 to 5 months to robust walking, and records builders who stay stuck | Single-leg rig and actuator fitting in week 2. The real software runs against the simulator from week 3. Weighed masses in the model at week 4. Knee margin of 3.4 times. A go or no-go gate at week 9 with a defined smaller demo. Everything else in the product works seated |
| 2 | Leg servos overheat, wear or strip gears | Recorded failures on this servo in brief 02. Limits walking time and product life | Heat test in week 2 before any body exists. Temperature limits in the spine. Walking in short bouts. STS3250 samples bench-tested as a swap (its figures are unverified). Spare servos are a stocked part. A 500-hour life test before any sale |
| 3 | Mass creeps past 2.10 kg | Every 500 g moves the actuator class (brief 02) | One mass ledger, updated weekly. Weigh-in gate at week 5. Three named savings worth about 140 g |
| 4 | Servo noise spoils hearing | Echo cancellation cannot remove it and nobody sells a fix (brief 03) | Stop-and-listen behaviour designed in. Microphones in the head in rubber boots. Wake word trained on our own servo recordings. Word error rate measured still and walking in weeks 4 to 6. Touch as a fallback |
| 5 | Anthropic does not approve the owner-mode flow, or voice into the owner's session | The "your own Claude" promise depends on it | The exact flow goes to Anthropic in week 1. Product mode on an API key needs no approval. The founder's own prototype is permitted now. Remote Control and the unmodified binary are documented routes. No marketing claim until there is a written answer |
| 6 | Replies feel slow | Agent turns take seconds; the 1 to 2 s voice figure is an estimate built on unverified stage figures | Measure first-word time from the Pi in week 1. Haiku with thinking off. A physical acknowledgment at 200 ms that never waits for a model |
| 7 | A fall hurts someone or breaks the robot; or the product is classed as a toy | Safety, liability, and a much heavier rule set | 1.9 kg and 3.3 J of fall energy. Soft-fall, torque caps, covered joints, edge sensors, no table walking. Adult positioning in fact: 18+ account, adult price and channels. Risk assessment file started in week 11 and a compliance lawyer before the design freezes |
| 8 | $1,590 against a $399 anchor | The business only works above 2.4 times cost | Measure the memory footprint to ship 4 GB. Get direct quotes for servos and modules before fixing the price. Sell first to Claude developers. Never fund engineering from pre-orders |
| 9 | The shape or the name collides with someone's rights | An injunction is fatal | Counsel reviews the silhouette against the film droids before anything is shown publicly. Trademark search on Mashi and the four alternates |
| 10 | The Agent SDK misbehaves on the Pi | Page-size and memory-growth issues are reported but unverified | Install on the actual board on day one. Recycle the agent process daily. Log memory over hours, not at start-up |
| 11 | The neck cable fails from flexing | It carries camera, audio and eyes | 10,000-cycle jig test in week 5, with a USB camera as the ready fallback |
| 12 | Prices in this document are wrong | Many are unverified and memory prices are moving | The first purchasing task in week 1 is a real basket with real prices; the bill of materials is reissued from it |
