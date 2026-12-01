# Risha: the duck that sits first and walks later

Concept "contrarian", written 2026-11-30 for the three-judge panel.

**Evidence rules used here.** Facts come from the five research briefs in `/home/user/Car/robot/research/`. Where a brief marks a claim "(unverified)", it stays marked. "(est.)" is my own engineering estimate. "(memory)" is my own knowledge, not checked online, because web search is exhausted for this session. All arithmetic in sections 4, 5 and 9 was run in a script and the results pasted in.

---

## 0. The angle, and why it beats the two obvious robots

**The thesis.** Owners spend almost all of their time with a companion robot talking to it, being looked at by it and having it do things for them. They spend a few minutes a day watching it travel. A head-on walker spends most of its parts cost, most of its engineering year and most of its failure modes on those few minutes. Risha reverses the split:

1. **One duck, one brain, a swappable undercarriage.** The duck (torso, neck, head, brain, battery) is the product. It bolts to an undercarriage through a published 4-screw, 12-pin interface called the keel. The first undercarriage, **Glide**, is a sit-stand wheel-leg base. A second, **Wade**, is a pair of true legs sold later as an owner-fitted kit when walking is living-room grade. The owner upgrades the body and keeps the brain, the memory and the character.
2. **Sitting is the home state and the safe state.** Seated, the belly is on the surface, the wheels are lifted clear and every large motor is off. It cannot roll off a desk, it makes no gear noise while it listens, and any fault or lost brain ends in the same place: a sitting duck.
3. **Open where it protects the owner.** Local control protocol, firmware, the keel interface, the skills format and repair documents are published. The battery is a standard camera pack. The brain runs on the robot with the owner's own key or account, so nothing we host can brick it.

**Why this beats a head-on walker.**

| Question | Head-on walker (brief 02's recommended P0: 36-38 cm, 2.5 kg, 10 leg joints) | Risha with Glide |
|---|---|---|
| When does it move dependably? | First steps in 6-10 weeks, robust flat-floor walking in 3-5 months, product grade in 12-18 months (brief 02, estimates) | Glides in week 7, 50 unattended sit-stand-glide-dock cycles by week 8 (section 10) |
| How is motion obtained? | Learned policy, simulator, actuator identification, sim-to-real debugging | Hand-written controllers. No training, no GPU workstation |
| What happens while you talk to it? | Leg servos hold a crouch; servo noise is not in the echo canceller's reference (brief 03) | Sits; hips and wheels unpowered; only eyes and small head servos move |
| Can it fall? | Yes; needs fall prediction and get-up | No. Three ground contacts, 19 degrees of static side margin, and it sits when unsure |
| Motors that must be strong | 10 leg joints, 6 of them STS3250 at US$97-125 each at Western resellers (unverified) | 2 hip servos at about US$18 and 2 small hub motors |
| Mass | 2.5 kg | 1.62 kg |
| Who already owns the claim? | Microduck walks for US$399 (whether that price is introductory is unverified) | Nobody sells a finished, seated, agent-brained character with an upgrade path |

Brief 02 says it directly: "We cannot win on small cheap duck that walks", and "budget one year, not one quarter, between it walks in the lab and it survives a living room". Reachy Mini reportedly sold more than 10,000 units (unverified) with no locomotion at all: "expression and software carried it, not mobility". The walker bets the company on the least differentiated feature. We still get legs, but as a kit sold to people who already love the duck, on our schedule.

**Why this beats a head-on utility robot.** Every utility-first home robot in brief 01 was judged against a US$50 smart speaker and lost: Jibo, Astro ("too much Alexa, not enough Astro"), Kuri ("price versus a single camera-on-wheels use"). A 1.6 kg robot cannot do chores; brief 01 lists "does chores" as hype to avoid. The usefulness Risha offers is real, but it lives in the brain (the owner's Claude, connectors, skills and code), which costs us nothing in parts. The body's job is what a speaker and a phone cannot do: attention, presence, trust and a physical tap on the desk when something matters. So we spend body money on character and brain money on nothing, because the owner already pays for the brain.

**What incumbents cannot follow.**

- Pollen and Hugging Face sell open developer robots whose hardware files are non-commercial and whose default brain is their own backend. A finished Claude-native product with a commercial-friendly body interface is not their business.
- The closed companions (EMO, Loona and similar) depend on their own cloud. They cannot offer "runs without us" without giving up their model.
- The large companies build robots to extend their own assistant. None will ship a robot whose brain is another company's agent under the owner's own account.
- Nobody sells an upgrade instead of a replacement. This is the repairable-laptop play applied to companion robots.

**What the founder still gets.** A duck-style creature that moves on day one (sits, stands, glides, waddles, banks, tucks its head to sleep), is powered by Claude running on the robot in both connection modes, and has five filmable moments no robot on the market can show (section 8).

---

## 1. Names and pitch

| Name | Arabic | Reason |
|---|---|---|
| **Risha** (lead) | ريشة, "feather", also a quill | Light and quiet like the product; a quill writes, and this duck writes code; every sound exists in both languages; a feather is a replaceable part of a bird, which is the repair promise in one word |
| Taj | تاج, "crown" | Named for the crest on its head, which is the physical privacy flag; one syllable, the same word in both languages |
| Sila | صلة, "bond, connection" | It is the link between the owner and their agent; two open syllables |
| Samar | سمر, unhurried evening talk among friends | Names the use, conversation, and sounds like "summer" in English |
| Wanis | ونيس, "one who keeps you company" | The most exact word for a companion in everyday Arabic; easy in English as "WAH-nees" |

None contains "Claude" or "Anthropic". None matches a robot named in the briefs or known to me. I deliberately avoided "Batoot" and close forms (the Arabic name of a famous cartoon duck). A trademark search in classes 7 and 9 has not been run and must be before anything is printed.

Brand line under the name: **"Risha, Powered by Claude"**. Undercarriages are "Glide" and "Wade".

**One-sentence pitch.** Risha is a desk-size duck with Claude for a brain that sits quietly beside you, works through your own tools, glides over and knocks on your desk when something matters, and gains real legs later as a bolt-on kit instead of a replacement.

---

## 2. Character and silhouette

### 2.1 What it is

A pond duck, not a droid. A duck on water shows no legs: a low hull, an upswept tail, a long S-curved neck and a broad bill. Risha takes that reading. In its home state it sits like a brooding duck. To move it rises about 16 mm onto two wheels hidden in its chest flanks and a roller under its tail, chest slightly up like an alert duck, and glides with a small side-to-side roll.

The duck-ness is carried by gesture: head held steady in space while the body moves, tail wag, preening, dabbling, the one-eyed sideways look of a bird, the head tucked into the back to sleep.

### 2.2 Overall size (Glide undercarriage fitted)

| Dimension | Sitting | Standing |
|---|---|---|
| Height to top of head | 269 mm | 284 mm (292 mm at full stretch) |
| Height with crest raised | 281 mm | 296 mm |
| Width | 146 mm over the wheels (hull 126 mm) | same |
| Depth, bill tip to tail tip, neutral neck | 254 mm | same |
| Mass | 1.62 kg (design cap 1.80 kg) | same |

### 2.3 Drawing datum and key points

Axes: x forward, y to the robot's left, z up. Origin: on the ground, on the centreline, under the centre of the keel plate. Sitting pose, neck neutral. All values in mm.

| Feature | x | y | z | Size and note |
|---|---|---|---|---|
| Hull band (Glide chassis) | -92 to +72 | up to +/-63 | 3 to 33 | Boat plan: blunt bow, widest at x = -5, tapering to 70 wide at the stern. Soft bumper lip all round |
| Torso | -92 to +78 | up to +/-63 | 33 to 119 | Rounded loaf, 170 long, 126 wide, 86 tall. Chest rises to the neck collar |
| Tail | -92 to -122 | +/-27 at root, +/-15 at tip | 100 to 126 | Flat wedge, swept up 35 degrees, wags side to side |
| Wings (2) | -58 to +24 | +/-63 (on the flanks) | 62 to 108 | Panels 82 x 46, hinged along the top edge, lift 0-32 degrees |
| Speculum light window (2) | -56 to -22 | on each wing | 66 to 75 | Frosted strip 34 x 9, hidden until lit |
| Back hatch (battery) | -72 to +18 | +/-24 | 119 | Between the wings; one coin-turn fastener |
| Back touch zone | -60 to 0 | +/-30 | 119 | Copper under the shell, wired to the safety controller |
| Neck collar, joint N1 | +38 | 0 | 109 | Pitch axis along y |
| Neck elbow, joint N2 | +22 | 0 | 169 | Lower neck link 62 long, leaning 15 degrees back |
| Wrist, joints H1/H2 | +35.5 | 0 | 219 | Upper neck link 52 long, leaning 15 degrees forward. Neck is 34 wide inside a knit sleeve |
| Head | -8.5 to +89.5 | +/-47 | 189 to 269 | Smooth egg, 98 long, 94 wide, 80 tall, blunt end to the rear |
| Bill | +89.5 to +131.5 | +/-22 at root, +/-20 at tip | 197 to 212 | 42 long, flat spatula end, lower half opens 0-28 degrees, soft tip |
| Eyes (2) | +52 | +/-40 | 236 | 40 mm smoked domes on the cheeks, axis 40 degrees outboard of forward and 5 degrees up |
| Camera | +86 | 0 | 224 | On the brow above the bill root, 7 mm aperture, sliding shutter blade |
| Microphones (4) | +30 centre | ring of radius 26 | 268 | Ports on the crown at 45, 135, 225, 315 degrees, under mesh |
| Crown touch zone | +30 | 0 | 269 | 50 mm disc on top of the head |
| Speaker slot | +80 | +/-15 | 192 | 30 x 4 slot under the bill root; driver sits in the throat |
| Crest (privacy slider) | -2 | 0 | 257 to 281 | Tab 22 long, 6 thick, stands 12 proud when up, flush when down |
| Privacy pin-light | -8 | 0 | 250 | Amber, hard-wired, under the crest |
| Chest depth-sensor window | +76 | 0 | 70 | Tilted 25 degrees down |
| Hip axis (Glide) | +19 | +/-43 at the arm | 16 | Swing arm 48 long |
| Wheels (2), stowed | +63 | +/-62 | 35 | 62 diameter, 22 wide, tucked in arches, 4 clear of the ground |
| Wheels, standing | +67 | +/-62 | 31 | On the ground |
| Tail roller | -84 | 0 | 0 to 12 | 12 mm ball in the stern |
| Belly pads (4) | +45 and -55 | +/-34 | 0 to 3 | Silicone |
| Cliff sensors (3) | +70, +70, -88 | +40, -40, 0 | 12 | Front pair look down and 25 degrees forward |
| Charging pins (2) | -5 and -31 | 0 | 0 | Spring pins on the belly; meet a centre disc and a ring on the nest, so heading does not matter |
| USB-C and power button | -90 | 0 | 50 | In the stern under the tail |
| Cooling | intake under the chest between the wheel arches; exhaust under the tail | | | Fan is in the torso, more than 190 mm from the microphones |

### 2.4 Sketches (not to scale; the table above is the authority)

Side view, sitting, facing right:

```
280 |                         _  crest (up)
270 |                       .-|-''''''''''''''-.
260 |                      /  '   o  o  mics    \
250 |                     |                      \
240 |                     |            (O)        '-.________
230 |                     |            eye    cam   |  bill   )
220 |                     |           + H2        .-'--------'
210 |                      \                   __/  speaker slot
200 |                       '.___         ___.'
190 |                            '--. .--'
180 |                              |   |
170 |                            + N2  |      knit sleeve over
160 |                             \     \     two rigid links
150 |                              \     \
140 |                               \     \
130 | /\                             \     \
120 | \ '-.___________________________\ + N1\___
110 |  '-.|    hatch: battery under here        '-.
100 |     |       .---------------.                \
 90 |     |       |     wing      |                 |
 80 |     |       |  [speculum]   |                 | depth
 70 |     |       '---------------'             .--------.
 60 |     | USB-C                              /          \
 50 |     |___________________________________|   wheel    |
 40 |     |                                   |  + stowed  |
 30 |     |_________ hull band ________________\          /
 20 |      \_______________________________ + hip '-.__.-'
 10 |        o roller     ==== belly pads ====
  0 +---------------------------------------------------------
```

Front view, sitting:

```
              _             crest
          .-'''''-.
         /         \
       (O)    c    (O)      eyes on the cheeks, camera on the brow
         \  _____  /
          '|_____|'         bill, 44 wide
            |   |
            |   |           neck, 34 wide in its sleeve
         .--'   '--.
       .'           '.
      | )           ( |     wings on the flanks
    [|]|     v     |[|]     stowed wheels; chest depth window
      '-------------'       hull band, 126 wide
        ==       ==         belly pads
```

Top view:

```
               tail
                /\
            .--'  '--.
          .'  hatch   '.
         /  .-.    .-.  \      wings; speculum at each rear corner
        |   | |    | |   |
      [w]   '-'    '-'  [w]    wheels at y = +/-62
         \     .--.     /
          '.  ( N1 )  .'
            .-'    '-.         head: 98 long, 94 wide, crest at the rear
           (O   ..   O)        eyes 40 degrees off forward
            '-.    .-'
               |  |            bill: 42 long, 44 wide
               '--'
```

### 2.5 Colour, material, finish

- **Body and head:** warm stone grey, matte, with a fine mineral texture. Prototype: PETG prints, filled, primed and sprayed. First 300 sold units: dyed and smoothed MJF nylon (brief 05: US$3-15 per part from Chinese bureaus, est.). Flame-rated PC/ABS around the battery and electronics when tooled.
- **Bill, crest and wheel tyres:** one warm accent, saffron orange. The only saturated colour on the robot.
- **Neck:** an off-white knit sleeve over the two rigid links, with a foam spacer at the elbow. It reads as a living neck, hides the joint gap and damps servo sound. It unzips for service and is washable.
- **Eyes:** black glossy domes over round AMOLED panels. Rendered as bird eyes (dark iris, thin amber ring, moving highlight), not cartoon pixels.
- **Speculum:** the lit strip on each wing, named after the coloured wing patch real ducks carry. Teal by default, behind a frosted window.
- **Second colourway:** "Ink", a deep blue-black body with the same saffron accent.
- Palette, voice and marketing are adult on purpose (brief 05: classification and COPPA look at appearance and marketing, not the label).

### 2.6 Recognisably itself in silhouette

1. No visible legs: a hull that sits.
2. A long, soft-sleeved S-neck, not exposed robot links.
3. A broad flat bill.
4. One small crest at the back of the head, up or down. No antennas.
5. Eyes on the sides of the head, so it turns its head to look at you with one eye.
6. An upswept wedge tail.

Checked against the looks to avoid in brief 01: no twin antennas, no forward goggle eyes, no backward-knee legs, no box head.

---

## 3. Expression system

Four channels: eyes (two AMOLED panels, rendered locally at 60 fps), posture (neck, head, bill, wings, tail, sit or stand), sound (a designed adult voice plus about 24 short non-verbal sounds: soft clucks, murmurs, two-note chirps; no cartoon duck voice), and light (the two speculum strips, plus one hard-wired amber pin-light).

| State | Eyes | Posture | Sound | Light |
|---|---|---|---|---|
| Idle, awake | Slow blinks, small saccades | Neutral S-neck, slow breathing motion in the neck, occasional tail flick | None | Off |
| Attention | Pupils widen, lock on | Head turns to the sound direction from the mic array, then centres on a detected face; neck extends 10 mm; for scrutiny, turns side-on and looks with one eye | Short "mm?" | Soft white, 20% |
| Listening | Steady on the speaker | Neck tall, 8 degree tilt, large servos frozen so the mics hear | None | Teal bar that follows voice level |
| Thinking (under 3 s) | Slow sideways sweep of a translucent third eyelid, gaze up-left | Bill opens 4 degrees | Soft cluck | One teal segment travelling |
| Working (long agent task) | Half-lidded, glances back every 10 s | **Preens**: head turned back, small nibbling motions at one wing | None | Segment travelling; fills as steps complete |
| Speaking | On the listener | Bill follows the speech envelope (6-14 degrees), small nods on stress | Voice | Steady teal |
| Joy | Lower lids rise (smiling eye) | Tail wag 4 Hz at +/-25 degrees, wing flutter, small bounce on the hips if standing | Rising two-note chirp | Teal ripple |
| Doubt | One pupil larger, slow blink | 18 degree head tilt, one-eyed look, wings lift 12 degrees and drop (a shrug) | Falling "hm" | Amber-white flicker |
| Asking permission | Both eyes to the front | Stands tall, faces the owner squarely, holds still | Asks in words | Solid white until answered |
| Refusal or limit reached | Brief squint | Small head shake | "Can't do that one" | One amber blink |
| "Knock" (needs you) | On the owner | Glides into view, sits, taps the desk twice with the soft bill tip | The tap itself | White pulse |
| Low battery | Half-lidded | Yawn (bill opens wide, slowly), sits | "I'm getting sleepy. Nest?" once | Short amber bar at the rear of each strip |
| Offline | Normal | Normal | States once what still works | Slow white pulse every 10 s |
| Privacy mode | Lids closed | **Crest down** (physical), head turned back and tucked into a felt pocket between the wings, bill and camera covered | Silent | Speculum off; amber pin-light on, hard-wired |
| Fault or held in the hand | Wide | Wheels off, neck soft | One soft note | Amber |

Rules that make it feel alive: every voice turn gets a physical acknowledgement within 150 ms, issued locally and not by the model. Large moves wait until the user has finished speaking. No expression claims to read the user's feelings; Risha reacts to words and events only.

---

## 4. Mechanics

### 4.1 Joints

Twelve powered axes: ten position joints and two wheels. One human-operated slider.

| # | Joint | Axis | Range (degrees) | Actuator | Stall torque | Firmware speed cap |
|---|---|---|---|---|---|---|
| N1 | Neck base pitch | y | -50 (back) to +85 (forward) from vertical | Feetech STS3215, 7.4 V | 1.9 N-m | 150 deg/s |
| N2 | Neck elbow pitch | y | -45 (back) to +120 (forward) | Feetech STS3215, 7.4 V | 1.9 N-m | 150 deg/s |
| H1 | Head yaw | along upper neck link | +/-170 | Dynamixel XL330-M288-T | 0.52 N-m at 5 V | 300 deg/s |
| H2 | Head pitch | y | -45 to +40 | Dynamixel XL330-M288-T | 0.52 N-m | 240 deg/s |
| H3 | Head roll | x | +/-30 | Dynamixel XL330-M288-T | 0.52 N-m | 240 deg/s |
| B1 | Bill (lower half) | y | 0 to 28 open | Dynamixel XL330-M288-T through a link | 0.52 N-m, current-limited | 300 deg/s |
| W1 | Wings, both, cross-linked | x, hinge on top edge | 0 to 32 lift | Dynamixel XL330-M288-T | 0.52 N-m | 200 deg/s |
| T1 | Tail wag | z | +/-30 | Dynamixel XL330-M288-T | 0.52 N-m | 400 deg/s |
| HL | Left hip swing arm (Glide) | y | -25 (stowed) to +32 (below horizontal) | Feetech STS3215, 7.4 V | 1.9 N-m | 90 deg/s |
| HR | Right hip swing arm (Glide) | y | same | Feetech STS3215, 7.4 V | 1.9 N-m | 90 deg/s |
| DL | Left wheel | y | continuous | 3506-class gimbal brushless motor with magnetic encoder, direct drive, 62 mm tyre | about 0.07 N-m at 1 A on a 2S pack (memory, unverified) | 0.20 m/s; 0.35 m/s when the floor ahead is confirmed |
| DR | Right wheel | y | continuous | same | same | same |
| C1 | Crest | slide, 12 mm | 2 positions | The owner's finger | n/a | n/a |

Actuator specifications are from brief 02: STS3215 7.4 V at 1.9 N-m, 55 g, about 50 rpm; XL330-M288 at 0.52 N-m at 5 V, 18 g, 103 rpm, continuous rating about 0.10 N-m (maker's estimate). Reachy Mini puts six XL330-M288-T servos around its head and uses the same microphone chip (both confirmed, briefs 01 and 03), which is why they are used next to our microphones.

Passive parts: tail roller, four belly pads, front skid nub under the chest (5 mm clear when standing, catches a forward pitch), two rear quarter nubs (catch a sideways tip).

### 4.2 Links

| Link | Length or size (mm) | Mass (g) | Contents |
|---|---|---|---|
| Torso | 170 x 126 x 86 | 728 | Shell and frame 195; Pi 5 with cooler and card 73; battery and plate 207; power board 30; safety controller and IMU 18; N1 servo 55; tail and wing servos 36; wing panels and link 28; tail 10; wiring and fasteners 45; depth sensor and touch 6; keel plate and connector 25 |
| Lower neck link | 62 pivot to pivot | 79 | Structure 24; N2 servo 55 at its top |
| Upper neck link | 52 pivot to pivot | 72 | Structure 22; wrist bracket 14; H1 and H2 servos 36 |
| Sleeve and trunk cable | spans both links | 27 | Knit sleeve 12; cable 15 |
| Head | 98 x 94 x 80, plus 42 bill | 237 | Shell and bill 80; two eye boards 32; domes 8; mic array 14; speaker and amp 26; camera 8; hub 4; crest, shutter, switch 8; touch and LEDs 4; H3 servo 18; bill servo 18; wiring 17 |
| Glide chassis | 164 x 126 x 30 | 314 | Frame 86; skirt 16; two hip servos 110; drivers and controller 16; wiring 20; roller and pads 15; cliff sensors 3; bumper switches 10; charge pins 8; keel mate 12; two swing arms 18 |
| Swing arm (2) | 48 pivot to wheel axis | counted above | |
| Wheel (2) | 62 diameter x 22 | 82 each | Motor 70; tyre 12 |

### 4.3 Mass roll-up

| Group | Mass (g) | Share |
|---|---|---|
| Head | 237 | 14.6% |
| Neck | 178 | 11.0% |
| Torso | 728 | 44.9% |
| **The duck (upper body)** | **1,143** | 70.5% |
| Glide undercarriage | 478 | 29.5% |
| **Total** | **1,621** | |

Design cap 1,800 g, which leaves 11% for growth. Centre of mass (est. from group positions): 12.6 mm ahead of the datum, 93 mm above the ground sitting, about 113 mm standing.

### 4.4 Torque checks, arithmetic shown

Gravity 9.81 m/s2. Distances in metres.

**N1, neck base, worst case: both links horizontal, full forward reach.**
This is conservative: the joint stops at 85 degrees, and the real dabble pose works out at 0.39 N-m. Head centre of mass is 20 mm ahead of the wrist.

- Head: 0.237 kg x (0.062 + 0.052 + 0.020) = 0.03176
- Wrist servos and bracket: 0.050 x 0.114 = 0.00570
- Upper link structure: 0.022 x 0.088 = 0.00194
- N2 servo: 0.055 x 0.062 = 0.00341
- Lower link structure: 0.024 x 0.031 = 0.00074
- Sleeve and cable: 0.027 x 0.057 = 0.00154
- Sum 0.04509 kg-m, times 9.81 = **0.44 N-m**
- With 50 g held at the bill tip (0.210 m out): + 0.05 x 9.81 x 0.210 = 0.10, total **0.55 N-m**
- STS3215 stall 1.9 N-m: ratio **4.3x** empty, **3.5x** loaded. Brief 02 asks for 2.5x or more.
- In the neutral S-pose the head sits almost over the collar: holding torque is **0.027 N-m**, 1.4% of stall. The neck is balanced by design, so it holds cool and silent.

**N2, elbow, worst case: upper link horizontal.**
0.237 x 0.072 + 0.050 x 0.052 + 0.022 x 0.026 + 0.0125 x 0.026 = 0.02056 kg-m, times 9.81 = **0.20 N-m** (0.27 with 50 g in the bill). Ratio **9.4x** (6.9x loaded). An XL330 would have been only 2.6x at stall and twice over its continuous rating, so the larger servo is used and runs at about 11% of stall.

**H2, head pitch.** Design rule: pitch axis within 20 mm of the head's centre of mass. 0.237 x 9.81 x 0.020 = **0.047 N-m**, 9% of stall and 47% of the 0.10 N-m continuous rating. With 30 g in the bill: 0.075 N-m (continuous is fine). With 50 g: 0.094 N-m, at the continuous limit, so firmware allows 50 g for 60 s at a time. Bill payload is therefore rated **30 g continuous, 50 g briefly**.

**Hips, standing.** Front wheels carry 64.0% of the weight (centre of mass 12.6 mm ahead of the datum, wheels at +67, roller at -84): 1.621 x 9.81 x 0.640 / 2 = 5.09 N per wheel. Swing arm horizontal projection at nominal stance 48 mm: 5.09 x 0.048 = **0.24 N-m** static, 0.49 N-m with a 2x dynamic factor for waddle and bumps. Ratio **7.8x** static, 3.9x dynamic.

**Wheels, the tightest margin on the robot.**
- Rolling on carpet, coefficient 0.08 (est.): 0.08 x 1.621 x 9.81 = 1.27 N
- Accelerating at 0.6 m/s2: 0.97 N. A 5 degree ramp instead: 1.39 N
- Per wheel, wheel radius 0.031 m: (1.27 + 1.39) / 2 x 0.031 = **0.041 N-m** worst case
- Motor: about 0.07 N-m at 1 A on a 2S pack (memory, unverified). Ratio **about 1.7x**.
- A 4 mm step needs 0.09 N-m static and is crossed only with a run-up. An 8 mm step needs 0.14 N-m and is out of scope.
- So Glide is rated for desks, tables, hard floors and low rugs, and it asks to be carried over door thresholds. This margin is retired in week 1 by measuring three candidate motors on the bench (section 11, risk 3).

**Stability.**
- Braking tip-over limit: 9.81 x (67 - 12.6) / 113 = 4.7 m/s2. Firmware brakes at 2.0 m/s2: margin 2.4x.
- Static side tip, standing: support half-width at the centre of mass is 62 x 0.640 = 39.7 mm; atan(39.7 / 113) = **19 degrees**. Sitting on four pads it is about 28 degrees.
- Kinetic energy at top speed: 0.5 x 1.621 x 0.35^2 = **0.10 J**. At the default 0.20 m/s: 0.03 J.

**Contact forces (borrowed limits from brief 05).**
- Bill tip: current limit sets 0.12 N-m at a 45 mm lever = 2.7 N.
- Neck elbow at the 50% torque limit: 0.95 N-m at 52 mm = 18 N, inside the sleeve and foam spacer. Stall detection goes limp within 100 ms.
- Wheel tucking into its arch: torque limit 25% for that move = 0.48 N-m at 48 mm = 10 N; arch clearance is 12 mm or more all round (toy hinge rule: a gap that admits 5 mm must admit 12 mm).
- All far below the 140 N adult-hand reference, as brief 05 asks.

### 4.5 Proof that the legs will fit later

The duck weighs 1,143 g. A Wade leg module built to brief 02's recipe (six STS3250, four STS3215 12 V, structure, feet, its own controller) is about 1,030 g (est.), and carries its own 3S pack (about 180 g) because its servos want 12 V; the camera pack then comes out. Total about 2.16 kg, under brief 02's 2.5 kg prototype cap. Head plus neck is 415 g, 19% of that total (brief 02 asks for 20% or less). Knee check at a conservative 2.3 kg with 80 mm links, using brief 02's formula: 2.3 x 9.81 x 0.08 x sin(45 degrees) = 1.28 N-m static; STS3250 peak 4.9 N-m (unverified) gives 3.8x. The staged path is physically sound; it is deferred, not hand-waved.

---

## 5. Electronics

### 5.1 Processors

| Role | Prototype part | Product part | Owns |
|---|---|---|---|
| Brain | Raspberry Pi 5, 8 GB, 64-bit Raspberry Pi OS, active cooler, in the lower chest | Compute Module 5 on a socketed carrier, 4 GB if the measured footprint allows (brief 03), owner-replaceable | Claude Agent SDK, Claude Code, speech, vision, behaviour |
| Safety and motion controller ("spine") | Raspberry Pi Pico 2 (RP2350) | RP2350 on the main board | Both servo buses, the wheel-drive enable line, IMU, cliff and depth sensors, back touch, battery monitor, watchdog. Final say on all motion |
| Wheel drive controller | ESP32-S3 dev board running SimpleFOC (MIT; ESP32 support from memory), radio off, with two 2S-capable three-phase driver boards (TMC6300 class: 2-11 V, about 1.2 A RMS, memory, unverified) | Non-radio MCU on the Glide board | Current and speed loops for the two wheels only. It is a smart actuator: the spine commands it and can cut it through a hardware enable line |
| Eyes | Two Waveshare ESP32-S3 AMOLED 1.43 in boards | One MCU driving two bare panels | Eye rendering at 60 fps, crown touch, idle eye animation if the brain goes quiet for 2 s |

The common DRV8313 driver board needs 8 V or more (memory), so it is not usable on a 2S pack; that is why a low-voltage driver is specified.

### 5.2 Buses and wiring

- **Brain to spine:** USB serial, framed and checksummed, 20 Hz heartbeat.
- **Servo bus A (Feetech, 7.4 V, 1 Mbps):** N1, N2, and through the keel connector HL, HR.
- **Servo bus B (Dynamixel protocol 2.0, 5 V, 1 Mbps):** H1, H2, H3, B1, W1, T1. Two buses because the protocols differ; the RP2350's programmable I/O gives exact half-duplex timing on both (brief 03). Servo return delay is set to zero on day one (brief 02: the factory default costs 8 ms per tick).
- **Neck trunk:** one cable of six conductors through five joints: battery voltage, ground, bus B data, USB D+ and D-, shield. Two small 5 V regulators sit at the wrist: one for the head servos, one clean one for audio and logic. A 4-port USB 2.0 hub in the head serves the mic array, the camera and the two eye boards.
- **Keel connector (12 pins, Molex Micro-Fit in the prototype):** battery x2, ground x2, bus A data, serial TX and RX to the undercarriage controller, MOTOR_ENABLE (pulled low, driven only by the spine), I2C clock and data (cliff sensors and a body-ID memory), charge input from the belly pins, body-present. Mechanical: four M3 screws on a 60 x 40 mm pattern and two locating pins.
- **Body ID:** each undercarriage carries a small memory chip naming its type. The spine loads that body's limit table from its own firmware. An unknown body gets no hip or wheel power.

### 5.3 Audio chain

Four MEMS microphones on the crown, reSpeaker Flex XVF3800 Circular-4 (about US$52, unverified) doing beamforming, echo cancellation, noise suppression and direction of arrival, USB audio to the Pi. Playback goes Pi to the XVF3800 over USB so the echo reference is sample-aligned, then to a class-D amplifier (the board's own output if the Flex version has one, which is unverified; otherwise a MAX98357A) and a 32 mm, 4 ohm, 3 W driver in a sealed 32 cc chamber in the throat. Speaker and microphones are in one rigid part, the head, as brief 03 requires. The mic ring is assumed to fit a 65 mm circle; its drawing must be checked before head CAD is frozen, with the Linear-4 version across the brow as the fallback.

Servo noise is handled three ways: the head uses the small servos Reachy Mini already uses beside this chip; while listening, firmware freezes N1, N2, hips and wheels and caps head speed at 20%; microphones sit in rubber boots. While Risha is speaking, interruption is accepted by wake word or a touch on the head until echo cancellation is proven (brief 03's fallback).

### 5.4 Camera and sensors

| Sensor | Part | Read by | Use |
|---|---|---|---|
| Camera | Wide-angle USB (UVC) module in the brow, about US$30 (est., unverified) | Brain | Photos for Claude, face presence for gaze, nest marker. Brief 03 recommends the CSI Camera Module 3 Wide; I use USB because a CSI ribbon through five joints and +/-170 degrees of yaw is a reliability risk and USB lets the whole head run on one trunk. The CSI camera is the fallback |
| Depth, 8 x 8 zones | VL53L8CX carrier in the chest, tilted down | **Spine** (frames forwarded to the brain) | Confirms 250 mm of floor ahead before speed may exceed 0.20 m/s; obstacles |
| Cliff x3 | Single-zone time-of-flight sensors, two at the bow, one at the stern | **Spine** | Edge stop |
| IMU | BNO085 in the torso near the centre of mass | **Spine** | Tilt, pick-up, free fall, steady-gaze control |
| Touch | Copper pad on the back to the spine; crown pad to the eye board | Spine; eye board | Hand on the back means sit, enforced without Linux |
| Bumper | Two switches behind the soft bow skirt | Spine | Contact stop |
| Battery | INA226 current and voltage monitor | Spine | Low-battery sit, current ceiling |

No face recognition and no emotion recognition is built. Face presence (is there a face, where) runs on the device for gaze only. People are known by what they say ("it's Omar"), not by biometrics.

### 5.5 Privacy hardware

The crest is a mechanical slider. Pushing it down does three things by physics, not software: a steel push-rod drags an opaque blade across the camera lens; one pole of a slide switch moves the mic array's supply over to the amber pin-light, so the light is on exactly when the microphones are unpowered; the other pole cuts the camera's supply. The operating system sees both USB devices disappear. Nothing on the robot can raise the crest; only a hand can. In the prototype the speaker is also silent in this mode because playback runs through the mic board; the product head board cuts only the microphone and camera supplies so a chime remains possible.

### 5.6 Battery and charging

- **Pack:** standard NP-F750-format camera battery, 2S, 7.2 V, 4,400 mAh, **31.7 Wh**, about 195 g, about 38 x 41 x 71 mm (memory; third-party capacities vary). It has its own protection, is sold everywhere, is far under 100 Wh, and is removed by lifting the back hatch after a coin turn. This follows brief 05's advice (a standard certified pack answers the EU removability rule and avoids pack lab tests) and Microduck's precedent. The production pack must come from a vendor who supplies the UN 38.3 summary and IEC 62133-2 report. NP-F550 (lighter, about half the energy) also fits.
- **Why 2S:** the 7.4 V STS3215 and the small drivers run straight from it with no conversion loss (brief 03).
- **Rails:** 5.1 V 5 A for the Pi; 5 V 3 A for the head servos; 5 V 3 A clean for audio and logic; a MOSFET on the servo rails that the power button and the spine can open.
- **Charging:** IP2368 USB-C module set for 2S in the prototype, BQ25798 with a second input in the product (brief 03). USB-C in the stern for direct charging and service.
- **The nest:** a shallow dish, 170 x 150 x 14 mm, with a 3 mm ramped lip, a centre contact disc and an outer contact ring, fed at 9 V from a USB-C power-delivery trigger and somebody else's certified adapter (brief 05). The dish is concave and the belly convex, so sitting down centres the robot. Ring contacts make heading irrelevant and give +/-10 mm of position tolerance. A 60 mm reed at the back carries a printed marker for the camera. Output is enabled only when the robot is detected.
- **Clock:** no coin cell anywhere (brief 05); time comes from the network.
- **Power loss while standing** is the one state firmware cannot act in, because unpowered hub wheels roll freely. Exposure is kept small by three rules: it sits whenever it has been still for 20 s, it sits at 15% charge, and a switch on the battery hatch makes it sit before the pack can be lifted. The product board adds a hold-up capacitor sized for one sit (about 10 J, est.).

### 5.7 Power budget and runtime (prototype, watts; servo figures are estimates)

| Load | Idle, sitting, awake | Conversing, sitting | Moving, standing |
|---|---|---|---|
| Pi 5 | 3.0 | 4.5 | 6.0 |
| Mic array | 0.5 | 0.5 | 0.5 |
| Camera | 0.3 | 1.0 | 1.0 |
| Eyes | 0.6 | 0.8 | 0.8 |
| Controllers | 0.25 | 0.3 | 0.5 |
| Depth, cliff, IMU | 0.1 | 0.35 | 0.65 |
| Amplifier and speaker | 0.05 | 0.8 | 0.3 |
| LEDs | 0.1 | 0.3 | 0.3 |
| Regulator loss, 11% of the above | 0.54 | 0.94 | 1.11 |
| Servos and wheels | 1.0 | 2.5 | 6.0 |
| **Total** | **6.4** | **12.0** | **17.2** |

Non-actuator rows follow brief 03's table. The actuator row is where this concept differs from a walker (brief 03 assumes 4 W talking and 15 W walking for a biped).

| Mode | Runtime on 31.7 Wh at 90% usable (28.5 Wh) |
|---|---|
| Idle, awake | 4.4 h |
| Conversing | 2.4 h |
| Gliding continuously | 1.7 h |
| Mixed (60% idle, 30% talking, 10% moving), 9.2 W average | **3.1 h** |

For comparison, brief 03's walking prototype gets 1.5 h walking and 3.7 h mixed from a 43 Wh pack that is 36% larger. Risha lives on its nest and is sold that way; we promise self-docking and a 20-second battery swap, not endurance.

---

## 6. Mobility

### 6.1 How it moves

- **Sit to stand:** the two hip arms swing down, the wheels touch, and the chest rises 16 mm while the tail roller stays down, so the body tips 9 degrees chest-up (17 degrees at full stretch). 0.8 s each way. The neck compensates so the head stays level.
- **Glide:** differential drive on two direct-drive hub wheels. Direct drive is nearly silent, lets a hand push the robot without fighting gears, and gives clean odometry. Default speed cap 0.20 m/s; 0.35 m/s when the spine's own depth sensor sees 250 mm of floor ahead.
- **Waddle and bank:** the hips move differentially, +/-5 mm, which rolls the body +/-4.6 degrees once per 90 mm travelled, with a small counter-wag of the tail. In turns the body leans into the curve.
- **Steady gaze:** the spine uses the torso IMU and the neck's geometry to hold the head's orientation fixed in space at 200 Hz while the body turns, rolls, stands or is carried. Orientation is held over +/-20 degrees of body pitch and roll; translation is held over about +/-40 mm.
- **Dabble and knock (done sitting):** N1 leans 80 degrees forward, the elbow adds 35 degrees, and the head pitches so the bill points 75 degrees down; the soft tip meets the surface about 157 mm ahead of the datum. N1 and H2 are near the ends of their ranges here, so this reach is confirmed on the week-2 neck rig.
- **Tuck:** the head yaws 170 degrees and both neck links lean back (N1 at -40, N2 at -30 degrees), which brings the wrist to about x = -51, z = 174 and lays the bill and brow into the felt pocket between the wings. The head then rests on the body and the neck servos relax.
- Because the head's yaw axis lies along the upper neck link, a level pan with the neck tilted uses yaw and roll together; the neck solver handles this.

### 6.2 How the control is obtained

All of it is conventional control written by hand: field-oriented current and speed loops for the wheels, position servos with trajectory shaping for hips and neck, closed-form inverse kinematics for the five-joint neck, a phase generator for the waddle. No learned policy, no simulator-to-hardware gap, no GPU. Gestures are authored as keyframes with easing and replayed; every gesture is first run on a kinematic model on the robot (limits, self-collision, speed) before any motor moves.

Desk-scale navigation uses odometry, IMU heading, cliff and depth sensors and three behaviours: come to a voice (turn to the sound direction, centre on a face, stop at 35 cm), go to the nest (camera marker, then sit to self-centre), and go to a named spot marked by a small printed "pebble" marker the owner places.

### 6.3 Day one and deferred

**Nothing walks on legs on day one. That is the design decision, stated plainly.**

| Works at the end of the 12-week prototype | Deferred |
|---|---|
| Sit, stand, glide, turn in place, waddle, bank | True legged walking: the Wade undercarriage |
| Edge stop on a desk; bump stop; pick-up detection | Crossing thresholds above about 4 mm; thick carpet |
| Come to a voice; go to a pebble; return to the nest within 1.2 m line of sight | Room-to-room navigation and mapping |
| Steady gaze while driving and while carried | Picking objects up from the surface unaided |
| Dabble, knock, carry 30 g in the bill, tuck to sleep | Drawing with a pen held in the bill (stretch goal) |
| All expression states in section 3 | Robot-triggered crest drop (a latch a servo can release but only a hand can reset) |

**The Wade track** starts after the prototype and never blocks it:

| Step | When | Gate |
|---|---|---|
| Build one Open Duck Mini v2 unchanged as a lab mule to learn train, export, deploy (brief 02's advice; Apache-2.0; never shown as ours) | Months 4-5 | Pretrained policy walks on our bench |
| Original legs on the keel interface: STS3250 at knee, hip pitch, hip roll; STS3215 12 V at hip yaw and ankle; own gait computer and safety controller in the pelvis; mjlab plus BAM actuator models | Months 5-8 | First steps carrying the real duck |
| Robust flat-floor walking, limp-fall, get-up | Months 8-12 (brief 02: 3-5 months for an original body on the open toolchain, est.) | 100 m without a fall, 10 shoves survived |
| Kit sold | Only after 500 hours across 10 homes | Not pre-sold before the flat-floor gate |

The rule "each body brings its own reflexes; the brain only brings intent" means the Wade module carries its own 50 Hz policy computer. The duck and its software do not change.

---

## 7. The Claude brain

### 7.1 Processes on the robot

| Process | Runs on | Unix user | Job |
|---|---|---|---|
| `spine` firmware | RP2350 | n/a | Real-time motion, limits, reflexes, watchdog. Section 7.3 |
| `bodyd` | Pi | `risha` | The only program with the spine's serial port. Gesture engine, gaze, kinematic dry-run, navigation behaviours. Serves the body tools as a local MCP server. Grants the body to one driver at a time |
| `voiced` | Pi | `risha` | Wake word, voice activity, turn detection, speech-to-text, text-to-speech, interruption |
| `visiond` | Pi | `risha` | Camera frames, face presence, nest and pebble markers, `see` snapshots |
| `mindd` | Pi | `risha` | **Product mode.** Claude Agent SDK session plus a fast reflex path. API key only |
| `claude` | Pi | `owner` | **Owner mode.** The unmodified Claude Code binary from Anthropic's signed apt repository, started and signed in by the owner |
| `eyes` firmware | eye boards | n/a | Rendering, crown touch |

`mindd` and the owner's `claude` run as different Unix users. The owner's credential file (`~/.claude/.credentials.json`, mode 0600, per brief 01) is unreadable by anything we wrote.

### 7.2 The tool interface to the body

One MCP server, `body`, fourteen tools. In product mode it is loaded in-process and marked always-loaded so Claude does not spend a round trip finding it (brief 04; if the Python helper cannot do that, which is unverified, it is registered as a local stdio server with the documented server-level `alwaysLoad` field). In owner mode the same server is listed in the owner's `.mcp.json`.

| Tool | Arguments | Notes |
|---|---|---|
| `look` | target: nearest person, sound, named place, or angles | Gaze only |
| `express` | name from the library, intensity 0-1 | Section 3 states |
| `posture` | sit, stand, tall, tuck | |
| `go` | distance up to 100 cm, turn up to 180 degrees, slow or normal | Relative move; re-checked after each |
| `go_to` | nest, pebble name, or voice source | |
| `bill` | open, close, hold, release, tap (up to 5) | |
| `play` | a gesture file from a skill | Schema check, dry-run on the kinematic model, then the spine's limits |
| `stop` | none | Always allowed |
| `see` | glance (640 x 480) or detail (1024 x 768) | Returns an image block; fails when the crest is down because the camera is absent |
| `hear_direction` | none | Bearing of the last voice |
| `say` | text, style | For typed and remote sessions |
| `light` | pattern from a fixed list | Speculum only |
| `status` | none | Battery, posture, on nest, privacy state, temperatures, last fault |
| `places` | list, name the current spot | Pebble bookkeeping |

No tool exposes joint angles, torques, limits, firmware or raw motor commands. Claude asks for intent; it cannot ask for physics.

Policy gate (not the safety system): a `PreToolUse` hook on `mcp__body__*` with `on_failure="block"` and a 2 s timeout (brief 04: hooks otherwise fail open). It applies house rules such as quiet hours and "no travel while charging unless asked". Permission mode is `default`, with `canUseTool` answered by a spoken yes or no or a head touch for sensitive non-body tools such as sending a message. `dontAsk` is not used, because it denies instead of asking (brief 04).

### 7.3 The safety layer, independent of the model

Enforced in the spine firmware. Linux, the network and Claude are not in this loop. Limits are compiled per body ID and cannot be changed through any tool.

| Limit | Value | Action |
|---|---|---|
| Joint range | Table 4.1 less 2 degrees | Clamp |
| Joint speed | Table 4.1 | Clamp |
| Torque | STS3215 at 50% (25% when tucking wheels); XL330 at 0.6 A; bill at 0.35 A | Clamp; stall for 100 ms means limp |
| Servo temperature | Derate at 55 C, off at 65 C | Sit, report |
| Wheel speed, acceleration, yaw rate | 0.20 m/s (0.35 with floor confirmed), 0.6 m/s2, 120 deg/s; reverse 0.10 m/s | Clamp |
| Travel per command | 1.0 m | Stop, wait |
| Cliff | Any cliff sensor reads beyond 45 mm for 10 ms | Brake at 2 m/s2, back off up to 20 mm, sit |
| Tilt | More than 15 degrees off the commanded attitude for 100 ms | Stop, sit |
| Free fall or pick-up | Low acceleration for 60 ms, or wheel load gone | Wheels off, neck soft |
| Hand on the back | Touch pad | Sit |
| Brain heartbeat lost | 100 ms of silence | Stop wheels, sit within 1.5 s, neck to rest, eyes keep idling |
| Battery | 15% | Sit, announce; sleep at the next threshold |
| Unknown body | ID not recognised | Hips and wheels unpowered |

Edge-stop arithmetic: at 0.20 m/s, braking at 2 m/s2 with 20 ms reaction takes 14 mm; the bow sensors see the surface 20 mm ahead of the wheel contact line. At 0.35 m/s it takes 38 mm, which is why that speed needs the depth sensor's view of the floor. On glass or glossy black surfaces time-of-flight sensors may report no floor; the robot then refuses to travel, which is the safe failure.

When the network or Claude is lost, `bodyd` finishes the current gesture, sits, and the offline behaviours take over. This maps to Anthropic's requirements for mobile robots in brief 04: a human can stop it (back touch, pick it up, power button), safe state on lost connection, limits enforced by a controller independent of model output. Whether a small robot like this falls under the Usage Policy's consumer-device exclusion is unverified; we build to the stricter rules anyway.

### 7.4 Memory

Plain Markdown on the robot under `/home/risha/memory/`: `people.md`, `places.md`, `preferences.md`, a dated `journal/`, and the persona in `CLAUDE.md`. The owner can ask "what do you remember about the trip?", open the files, edit them, or say "forget that". No voiceprints, no face templates. A nightly tidy-up runs on the Batch API at half price. This answers brief 01's gap 3 (memory the owner can read and edit).

### 7.5 Skills

Standard skill folders (`SKILL.md` plus files) in `~/.claude/skills/`, which both modes read. A Risha skill may add `moves/*.json` (keyframes in normalised joint units) and `sounds/*.wav`. The format is documented and open. Claude can write a new skill on the robot, dry-run its moves and install it (demo 2 in section 8).

### 7.6 The two connection modes

| | Owner mode | Product mode |
|---|---|---|
| What runs | The unmodified Claude Code binary, version-pinned, installed from Anthropic's repository, no sign-in method removed | Claude Agent SDK in `mindd`, our prompt, our brand: "Risha, Powered by Claude" |
| Sign-in | The owner runs `claude auth login` in a terminal on the robot and completes Anthropic's own browser flow on their own device. SSH is the default; a terminal page served only on the home network ships only if Anthropic confirms that flow in writing. We never see, store or relay the credential | An Anthropic API key. Either the owner's own Console key, typed into the local setup page and kept on the robot, or our optional paid plan through our gateway. Max and Ultra subscribers can fund their own key from the plan's monthly API credit (US$100 or US$200; brief 01) after linking a Console organisation |
| claude.ai connectors (mail, calendar, drive, chat) | Yes, fetched automatically under a subscription login | No. The owner adds MCP servers on the setup page |
| Remote Control from the Claude app and claude.ai/code | Yes: `claude remote-control --name "Risha"` as a service the owner enables | No (API keys are not supported) |
| Skills on the robot's disk, hooks, subagents, sessions, memory files, MCP | Yes | Yes |
| Account skills syncing from claude.ai | The briefs disagree: brief 01 says they sync into terminal sessions, brief 04 quotes "Custom Skills do not sync across surfaces". Treated as unverified; tested in week 1 | No |
| Body tools | Yes, through the local `body` server | Yes |
| Spoken conversation through the robot | Not shipped until Anthropic confirms in writing that a voice front end may drive a customer-signed-in Claude Code (unverified, brief 04). Until then owner mode is driven by typing, the Claude app, or the terminal | Yes. This is the everyday voice |
| Always-on ambient behaviour | No. Plan limits "assume ordinary, individual usage" (brief 01) | Yes |
| Who is billed | The owner, by Anthropic, directly | The owner's key, or our plan |
| Things to manage | The login expires; the robot reads the "Sign-in ends" line of `claude auth status --text` and reminds the owner a week ahead. Remote Control exits after about 10 minutes offline and is restarted by the service | Haiku's price step at 100,000 prompt tokens; spend caps |

The two modes share the body, the skills folder and (if the owner allows it) the memory folder. `bodyd` gives the body to one driver at a time: reflexes first, then the owner's hand, then an active owner-mode session, then the product agent, then idle life. Marketing does not say "sign in with your Claude account" until Anthropic approves the onboarding flow in writing (brief 04). The written question goes to Anthropic in week 1.

For the founder's own prototype, the founder's own plan may drive the Agent SDK directly (brief 04, section 6), so the founder gets voice plus connectors on day one. That is a personal-use arrangement, not the shipped design.

### 7.7 The voice loop and its latency budget

Path: custom wake word "Risha" (our own weights, trained with openWakeWord's Apache-2.0 code on synthetic speech; the pretrained models are non-commercial and Porcupine is not usable, brief 03), voice activity detection, Smart Turn v3.2 for end of turn, streaming speech-to-text, Claude Haiku 5.5 streaming with `effort: "low"` or thinking disabled, sentence-chunked streaming text-to-speech, playback through the mic DSP.

| Stage | Budget, cloud path | Basis |
|---|---|---|
| Physical acknowledgement (blink, tilt, "mm") | within 150 ms | Local, not waiting for anything |
| End-of-turn decision | 280 ms | Deepgram Flux median 260 ms (unverified), or silence timer plus Smart Turn at 50-100 ms on a Pi 5 (est.) |
| Final transcript | 30 ms | Streaming partials already exist |
| Claude first token | 650 ms | Third-party figures of 0.6-1.0 s for the previous Haiku (unverified); Haiku 5.5 unmeasured. Persona and tools cached |
| First speakable clause | 150 ms | (est.) |
| Speech synthesis first audio | 180 ms | 130-250 ms (unverified) |
| Playback buffer | 60 ms | (est.) |
| **End of speech to first word** | **about 1.35 s at the median, target under 2.2 s at the 95th percentile** | Estimate, not measured |

Starting the Claude request speculatively when turn-end confidence passes 70%, and cancelling if the user continues, should save 150-250 ms, for about 1.15 s (est.). The reflex model can call one tool, `delegate`, which hands a task to the long-lived agent session in the background while Risha says "on it" and preens. Interruption calls `interrupt()` on the session.

**Offline path:** Moonshine v2 Small streaming on the Pi (527 ms on a Pi 5 in the project's own table, MIT), a local intent grammar, and a local voice (Piper is fast but GPL-3.0 and needs a licence review; alternatives to benchmark). Offline, Risha keeps: wake word, timers and alarms, clock, "sit", "come here", "sleep", lights and scenes through a Home Assistant server on the home network, dictated notes queued for Claude, recall of stored memory by keyword, and all body language. About 1.0 s to respond (est.).

Arabic and English are both intended. Arabic quality on the chosen speech vendors is unverified and is tested in week 2.

### 7.8 Which model does what

| Model | Job | Guard |
|---|---|---|
| Claude Haiku 5.5 | Voice reflex loop, camera glances, routine tool tasks (timers, lights, lookups) | Rolling context kept under 30,000 tokens so it never nears the 100,000-token price step; never attached to the long session |
| Claude Sonnet 5.5 | The long-lived agent session: multi-step tasks, connectors, writing skills | Session recycled nightly to cap memory growth (brief 03); per-task budget cap |
| Claude Opus 5.5 | On request ("think hard about this"), hard planning and code | Spoken confirmation of cost class |
| Claude Fable 5.2 | Not used by default (cost; 30-day retention requirement) | Owner mode can select whatever the owner's plan offers |

### 7.9 Monthly usage cost per owner

Claude, at list prices, using brief 04's token model (its arithmetic is confirmed; its usage counts are assumptions, unverified until measured):

| Profile | Claude per month | Basis |
|---|---|---|
| Light, one adult | about US$4 | Brief 04 |
| Typical Risha owner: 40 voice turns, 10 conversation starts, 3 routine tasks on Haiku and 1 on Sonnet per day, 30 glances, 5 detailed looks, 40 searches a month | about US$6 (about US$7 with cold caches) | My profile, same unit costs |
| Family of four | about US$13 with routine tasks routed to Haiku; about US$26 unrouted; about US$31 with cold caches | Brief 04, with 4 of 6 daily tasks moved to Haiku |
| Heavy developer use | about US$153 | Brief 04; capped or moved to Owner mode |

Speech: nothing with on-device speech. With cloud speech at 10 hours of talk a month, about US$4.60 for recognition plus US$1-9 for synthesis (unverified prices, brief 03). So a typical owner costs **about US$6 a month with on-device speech and US$12-20 with cloud voice**, paid by the owner. In Owner mode the cost is inside the plan the owner already has.

### 7.10 Not bricked if we disappear

No account with us is needed to set up or run. Wi-Fi setup uses a temporary access point with a per-device password on a card (no Bluetooth, so no Bluetooth SIG listing and no second radio to co-locate; no default or skippable password, per brief 05). The body protocol, spine firmware, keel interface and skills format are published. Keys and memory are on the robot. Updates are signed, with rollback; the owner can enrol their own signing key with a physical action, and our key is escrowed for release if security updates stop.

### 7.11 Positioning and compliance choices built into the design

- **Who it is for:** adults and their households. The account holder is 18 or older (Anthropic's consumer terms require it for Owner mode in any case); the box says 14+. No toy channels, no child profiles, no children's content. It is still built to toy-grade pinch, small-part and battery-door rules because children will be in the room (brief 05).
- **AI disclosure:** spoken at first power-on ("I'm Risha, an AI companion powered by Claude") and shown on the setup page.
- **No emotion recognition** from face or voice, in any mode. **No face recognition** in the first product; if it is ever added it runs on the device, is opt-in per person and is off by default.
- **One radio:** the compute module's own Wi-Fi, used exactly as its grant describes (its modular approval status is from memory, unverified). The ESP32 boards in the prototype run with radios off and are replaced by non-radio parts in the product. No Bluetooth.
- **Battery:** standard, certified, under 100 Wh, removed with a coin. **Charger:** USB-C input and a third-party certified adapter. **No coin cells. Screws, not glue.**
- **Security as an input:** unique per-device credentials, no skippable password, signed updates, a software bill of materials from day one, a public vulnerability contact and at least five years of security updates (brief 05).
- **Smart-home control** is an owner-added MCP server, not a marketed core function, which may keep the robot out of the Cyber Resilience Act's "smart home general purpose virtual assistant" class. That reading is unverified and needs counsel.

---

## 8. What it does that no current robot does

### 8.1 Five demonstrations a reviewer can film

1. **Steady gaze.** Pick Risha up, tilt and turn the body: the head stays locked in space, one eye on you. Put it down at the desk edge and ask it to come forward: it refuses, backs off 2 cm and sits. Ten seconds, no narration needed.
2. **It teaches itself a trick.** Say: "Make a little celebration for when my build passes." About a minute later Claude, running on the robot, has written a skill with a move file, dry-run it on the kinematic model, installed it and performed it. Open the folder and read what it wrote. This is Claude Code's own features (skills, tools, files) with a body.
3. **Pull the plug.** While it glides, switch off the router or kill the brain process on screen. It stops, sits within 1.5 s, eyes still alive. Say "lamp on": the lamp turns on through the home network. Then press the crest down: the camera blade closes, the amber light comes on, and the terminal shows the microphone and camera gone from the USB list. Safety and privacy shown as physics.
4. **From the phone, across town.** In the Claude app, open the Remote Control session named "Risha" (Owner mode) and type: "Stand up, look at my desk, and tell me whether I left my keys." It stands, looks, answers in the app, then tucks back to sleep.
5. **The knock.** A coding agent on the owner's laptop reaches a step that needs permission. A documented `PreToolUse` hook on the laptop forwards the question to the robot. Risha stands, glides into view, sits, taps the desk twice and asks: "Claude on your laptop wants to run the database migration. Allow?" The owner says yes; the job continues; when the tests pass, the tail wags. A physical, polite notification channel for all of the owner's agents.

### 8.2 Five everyday uses at month six

1. **Morning brief and day steward.** As you sit down it lifts its head and gives 30 seconds on calendar and mail, through your connectors (Owner mode) or the MCP servers you added (Product mode), then holds the day's timers.
2. **Agent concierge.** It watches long-running jobs, preens while they run, knocks for approvals and results, and takes spoken follow-ups so you do not switch windows.
3. **Focus keeper.** "Focus for 25 minutes; only interrupt for the deploy or my mother." It tucks, holds everything else and knocks only for what you named.
4. **Home front end with manners.** Lights, climate and scenes through Home Assistant's MCP server (two commands to add, brief 03), still working when the internet is down. "Goodnight" ends with the duck tucking in.
5. **Household memory and messenger.** "Tell Omar the plumber comes at four." When Omar next says hello and gives his name, it tells him. It carries a sticky note across the table in its bill. Everything it remembers is in a file anyone in the house can read.

---

## 9. Bill of materials, cost and price

### 9.1 Prototype (one robot, with the spares and set-up tools a first build needs)

| Item | Qty | Unit US$ | Total | Source class |
|---|---|---|---|---|
| **Brain and electronics** | | | | |
| Raspberry Pi 5, 8 GB | 1 | 155 | 155.00 | Brief 03 gives 130-180 (unverified) |
| Active cooler and 64 GB card | 1 | 17 | 17.00 | Brief 03 (memory) |
| Raspberry Pi Pico 2 | 2 | 5 | 10.00 | Brief 03 (memory); one spare |
| Spine carrier: protoboard, bus buffers, rail switch, connectors | 1 | 14 | 14.00 | Estimate |
| ESP32-S3 dev board, wheel controller | 1 | 15 | 15.00 | Brief 03 (memory) |
| reSpeaker Flex XVF3800 Circular-4 | 1 | 52 | 52.00 | Brief 03 (unverified) |
| Speaker 32 mm 4 ohm 3 W, MAX98357A | 1 | 10 | 10.00 | Brief 03 (memory) |
| Wide-angle USB camera module | 1 | 30 | 30.00 | Estimate (unverified) |
| USB 2.0 hub board | 1 | 6 | 6.00 | Estimate |
| Pololu VL53L8CX carrier | 1 | 24.95 | 24.95 | Brief 03 |
| Single-zone time-of-flight breakouts | 3 | 8 | 24.00 | Estimate |
| Adafruit BNO085 | 1 | 29.50 | 29.50 | Brief 03 |
| Waveshare ESP32-S3 AMOLED 1.43 in | 2 | 30 | 60.00 | Brief 03 (26.99-31.99) |
| RGBW LEDs, copper tape, touch breakout | 1 | 13 | 13.00 | Estimate |
| Slide switch, pin-light, shutter rod and blade | 1 | 8 | 8.00 | Estimate |
| **Power** | | | | |
| NP-F750-format pack with UN 38.3 summary | 2 | 35 | 70.00 | Estimate (unverified); one spare |
| NP-F battery plate | 1 | 8 | 8.00 | Estimate |
| IP2368 USB-C charge module, 2S | 1 | 15 | 15.00 | Brief 03 (6-25) |
| Regulators, monitor, fuse | 1 | 32 | 32.00 | Estimate |
| Nest: power-delivery trigger, ring board, pins, certified 30 W adapter | 1 | 40 | 40.00 | Estimate |
| **Actuators** | | | | |
| Feetech STS3215, 7.4 V | 5 | 18 | 90.00 | Brief 02: EUR 14 in Open Duck's list, US$13.89 on Alibaba; reseller estimate; one spare |
| Dynamixel XL330-M288-T | 7 | 27.49 | 192.43 | Brief 02 (unverified); one spare |
| 3506-class gimbal motor with encoder | 3 | 40 | 120.00 | Memory (unverified); one spare |
| 2S three-phase driver boards | 3 | 10 | 30.00 | Memory (unverified); one spare |
| Servo set-up adapters (Waveshare Bus Servo Adapter A at 5, Dynamixel USB adapter at 32) | 1 | 37 | 37.00 | Brief 02; memory |
| **Structure and finish** | | | | |
| Filament: 1.5 kg PETG, 0.25 kg TPU | 1 | 45 | 45.00 | Estimate |
| Bearings, ball roller, shafts | 1 | 20 | 20.00 | Estimate |
| Fasteners and heat-set inserts | 1 | 25 | 25.00 | Estimate |
| Pads, tyres, felt, knit sleeve, two smoked domes | 1 | 30 | 30.00 | Estimate |
| Wire, USB cable, connectors, sleeving | 1 | 45 | 45.00 | Estimate |
| Filler, primer, paint | 1 | 35 | 35.00 | Estimate |
| **Prototype total** | | | **1,302.88** | |

Group subtotals: brain and electronics 468.45; power 165.00; actuators 469.43; structure 200.00. A repeat unit without spares and set-up tools is about US$1,130. With 15% for shipping, duty and mistakes, budget **about US$1,500** for the first robot. This sits at brief 02's "under US$1,500 per prototype" and needs no GPU workstation. Tools assumed on hand: desktop printer, soldering iron, crimper, multimeter, bench supply.

### 9.2 Production estimate at 1,000 units (all lines are my estimates unless a brief is cited)

| Line | US$ | Note |
|---|---|---|
| Compute Module 5, 4 GB, eMMC, Wi-Fi | 105 | Brief 03: about 95-110 (unverified). 8 GB adds roughly 90 (unverified) |
| Main board assembled (power, charger, hub, RP2350, IMU, bus drivers) | 34 | |
| Head board assembled (XVF3800, four mics, smart amp, hub, privacy switch) | 24 | Brief 03 puts the voice parts at 10-15 (est.) |
| Speaker | 3 | |
| Camera, 5 MP wide | 9 | Frames are downscaled to 1024 px or less for Claude, so a 12 MP sensor is not needed |
| Eyes: two bare AMOLED panels, driver, domes | 26 | Brief 03: panels 8-12 each (unverified) |
| Depth and cliff sensors | 11 | Brief 03: 8-15 |
| Four STS3215 | 46 | Volume estimate from the US$13.89 single price |
| Small actuators: three XL330-class at an assumed 20 each, three feedback micro servos at 5 for bill, wings and tail | 75 | List price 27.49 is unverified; the volume price is an assumption |
| Two hub motors with encoders | 32 | |
| Glide board (controller, two drivers) | 13 | |
| Battery, NP-F750 format, certified | 16 | |
| Nest and third-party adapter | 18 | Brief 03: 15-25 |
| Shells, bearings, fasteners, sleeve, pads | 52 | Tooled shells; see below |
| Harnesses | 12 | |
| Packaging, guide, spares bag | 12 | |
| Assembly and test, about 45 minutes | 8 | Brief 05: 5-10 for a 15-servo robot (est.) |
| **Subtotal** | **496** | Materials alone: 476 |
| Factory margin 10% | 50 | Brief 05: 8-15% (est.) |
| **Ex-works** | **546** | |
| Freight and duty allowance 8% | 44 | Tariffs are volatile (brief 05, unverified) |
| **Landed** | **about 590** | |

Not in the unit cost: tooling. The first 300 units use dyed MJF nylon shells (about 24 parts at US$3-15 each, brief 05 est.), which costs roughly US$80-120 more per unit than tooled plastic and needs no tooling money at all. Steel tools (brief 05: US$40,000-120,000, est.) are bought only after those 300 show the return rate.

### 9.3 Retail price and reasoning

**US$1,199, sold direct, with the nest, one battery and a two-year warranty.**

- Brief 05's rule for direct sales is 2.5 to 3 times the bill of materials. 2.5 x 476 = 1,190.
- Per-unit result at US$1,199: payment fees 3% (36), landed cost 590, warranty and returns reserve 6% (72), fulfilment 25, support 15, leaves **about US$460 contribution, 38%**.
- A walker with the same brain and head carries ten strong leg joints on top. With six STS3250 at the reseller prices in brief 02 (unverified) that alone adds several hundred dollars of parts, which by the same rule puts it at US$1,750 or more, into the band where brief 01 says Sony and Amazon struggled.
- We do not chase Microduck's US$399 (constraint 9). At US$1,199 Risha is three Microducks, less than half an aibo, and below an Astro (all three competitor prices are as reported in brief 01 and unverified), for a finished product with an agent brain, a no-brick promise and an upgrade path.
- **Founders' batch:** the first 200-300 units, MJF shells, hand-built, at US$1,299 to developers who already pay for Claude.
- **Later revenue that does not hold the robot hostage:** the Wade leg kit (target US$499-599, set when its parts list is real); an optional plan at about US$19 a month for cloud voice and a managed, capped Claude key (our cost for a typical owner is about US$12-20, so this is a convenience at thin margin, not the business); spares and second colour shells.
- **A free option on demand:** because the brain is body-agnostic, a body adapter for Reachy Mini Wireless (4 GB, meets Claude Code's floor; its software is Apache-2.0 and we use only its public API) would let us put Risha's brain in front of existing owners before our hardware ships. Microduck's board is reported at 1 GB (unverified), so there the brain would run on the owner's computer. This is a month-4 experiment, not a commitment.

Volume expectation follows brief 01: low thousands in the first year.

---

## 10. Twelve-week prototype plan

Roles: M = mechanical and industrial design, E = electronics and firmware, S = software and Claude. With three people this runs in ten weeks; with one person it takes all twelve, with paint and self-docking as the first things to drop. Long-lead parts are ordered before week 1.

| Week | Work | Exit test |
|---|---|---|
| 1 | S: Pi 5 set up; Claude Code and the Agent SDK installed and run on the default 16K-page kernel (fallback: 4K kernel, brief 04); founder signs in; Remote Control reached from a phone; a "hello" body tool toggles an LED; account-skill sync tested. Written question to Anthropic about owner-mode onboarding and the voice bridge. E: servo IDs, baud, zero return delay; bench stall-torque test of three hub motors at 7.4 V; pick one. M: head and neck CAD; servo test brackets printed | Claude runs on the board; motor chosen or fallback declared |
| 2 | E: spine firmware v0: two buses at 100 Hz, limits table, heartbeat, limp. S: `bodyd` v0 with the kinematic model; voice loop v0 (wake by touch, cloud speech, Haiku); first latency log; Arabic and English speech bake-off. M: neck rig on a bench plate | Five-joint neck follows a pose command; first-word latency measured |
| 3 | M: head v1 printed and assembled. E: eye firmware (gaze, lids, third eyelid); mic array and speaker in the head; crest, shutter and supply switch. S: sound-direction gaze | **M1: a talking head on a neck** answers questions and looks at the speaker |
| 4 | M: torso v1 with battery plate, cooling path, tail, wings. E: power board; first run on battery; power table measured. S: echo-cancel tuning; servo freeze while listening; gesture library v1 (12 gestures) | 30-minute conversation on battery, no thermal throttle |
| 5 | S: `mindd` (agent session plus reflex path), body tools, hook with `on_failure="block"`, spoken confirmations, memory files, three skills (brief, focus timer, Home Assistant); Owner mode with the body server in `.mcp.json`; offline mode v0. Custom wake word trained | **M2: the duck alone is a finished-feeling desk companion** in both modes. Demo 2 attempted |
| 6 | M: Glide chassis, arms, wheels. E: wheel controller with enable line; hips; cliff sensors on the spine; body-ID chip. First tethered sit, stand and glide | Sits and stands 50 times |
| 7 | E and S: speed control, odometry, waddle and bank generator, steady-gaze loop. Edge-stop test: 100 approaches at each of three speeds on a desk | **Zero falls in 300 approaches.** Steady gaze holds while carried |
| 8 | M and E: nest with rings, self-centring dish, marker; charging. S: go-to-nest, come-to-voice, pebbles. Two-hour closed-shell thermal run | **Gate G1: 50 unattended sit, stand, glide 1 m, turn, dock cycles.** If the hub drive is not strong or quiet enough, switch this week to STS3215 in wheel mode on the same bus (memory: the servo supports continuous rotation) |
| 9 | Safety week. Fault injection: kill `bodyd`, kill Wi-Fi, unplug a servo, stall each joint, sag the supply. Limit sweep through the tool interface, including asking Claude to try to drive off the desk. Force measurements at bill, wings, elbow, wheel arch. Privacy check with the USB device list. Hallway test of the motion with ten people | Every row of table 7.3 demonstrated and logged |
| 10 | M: looks-like shell v2, sanded and painted; knit sleeve; smoked domes; speculum windows. S: sound set v1 (24 sounds); voice chosen. Images to counsel for a design-rights review before anything is shown publicly | The robot looks like the drawings |
| 11 | Five demos rehearsed and filmed. Soak: 4 hours a day for 5 days with a failure log. Latency at median and 95th percentile over 200 turns. Memory after 8-hour sessions (4 GB or 8 GB decision). Real cost per day from the API log. Neck cable flex rig: 20,000 cycles | Numbers replace the estimates in sections 5 and 7 |
| 12 | Fix list. Publish internally: body protocol v0.1, keel drawing, exploded view, as-built bill of materials. Founder demo. Decision memo: ten-unit alpha, and start of the Wade track | Demo day |

---

## 11. Top risks and how each is retired early

| # | Risk | Early test or decision | Fallback |
|---|---|---|---|
| 1 | **"A duck without legs is not a wow."** | Week 9: show ten people the sit-stand, waddle and steady-gaze clips beside a walking-duck clip; ask what they remember a day later. Week 11: the five filmed demos | Pull the Wade track forward. The duck is already inside the walker's mass budget (section 4.5), so nothing is thrown away |
| 2 | Servo and motor noise in the microphones spoils conversation | Weeks 3-4: measure speech recognition accuracy with each joint moving. Sitting removes the big motors from the problem by design | Freeze more joints while listening; touch-to-talk while moving |
| 3 | Hub wheel torque and noise on a 2S pack (motor data is from memory, unverified; 1.7x margin) | Week 1 bench test of three motors; week 8 gate | STS3215 in wheel mode on the existing bus, no new electronics: slower (about 0.17 m/s) and audible. Or a small boost converter for the wheel drivers |
| 4 | Claude Code and the Agent SDK on a Pi 5: page-size, memory growth, login expiry (parts unverified, brief 04) | Days 1-2 install test; 8 GB in the prototype; nightly session recycle; week 11 memory measurement | 4K kernel; 8 GB module in the product |
| 5 | Anthropic's position on the owner-mode onboarding flow and on voice into a customer-signed-in Claude Code (unverified) | Written question in week 1 with flow diagrams | The modes are separable by design. Product mode ships regardless; Owner mode ships as typed and app-driven; marketing waits for the answer |
| 6 | Voice latency above 2 s feels dead | Week 2 measurement with thinking disabled and cached prompts | Speculative start; shorter first clauses; the 150 ms physical acknowledgement carries the gap |
| 7 | A fall from a desk | Week 7: 300 edge approaches; glass and glossy black surfaces tested | Default cap stays 0.20 m/s; refuse to travel where no floor is seen; sit when unsure |
| 8 | Classified as a toy, or caught by child-directed rules, because it is a cute duck (brief 05) | Adult palette, adult voice, 18+ account, household label 14+, developer channels; toy-grade pinch and small-part rules followed anyway; lawyer review before any sale | Delay markets where the opinion is unfavourable |
| 9 | Margin below the 2.5x rule if the small-servo volume price or the compute module price is worse than assumed (both unverified) | Quotes in month 4; MJF founders' batch at US$1,299 before any tooling | Feedback micro servos in more joints; LCD eyes; hold price and cut wings |
| 10 | The Wade legs never reach living-room grade | Gates in section 6.3; the kit is not pre-sold | Risha is complete without it; other undercarriages (a taller desk base, a third-party body) use the same keel |
| 11 | The look is judged too close to an existing character | Week 10 review by counsel against the checklist in 2.6 | The undercarriage and shell panels are separate parts and can be restyled without touching the mechanism |
| 12 | USB and power through a five-joint neck fail with flexing | Week 11 flex rig, 20,000 cycles | Service loop at each joint; split the head hub; CSI camera on a short run with the camera moved to the chest |
| 13 | Speaker silent in privacy mode on the prototype's off-the-shelf mic board | Accepted for the prototype | Product head board switches only the microphone and camera supplies |
