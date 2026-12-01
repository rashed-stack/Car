# Concept "Useful": Batuta, the robot you still use in month six

Designer's brief to self: reliability, battery life, great audio, real agentic usefulness, self-docking, quiet operation, low return rate. Everything below serves those seven things.

Markers: **(unverified)** = carried over from the research briefs, where it could not be confirmed at a primary source. **(est.)** = my own engineering estimate. **(memory)** = a part specification or price I recall but could not re-check, because web search is exhausted for this session. Briefs are cited as B01 to B05.

## The concept in one table

| | |
|---|---|
| Working name | **Batuta** ("Batuta, Powered by Claude") |
| What it is | A duck-like house companion that never falls over: two silent wheel-feet on real two-joint legs, a tail that is its third point of contact, an expressive four-joint neck |
| Size | 313 mm tall standing (325 with crest), 184 mm wide, 250 mm long; 279 mm tall when roosting |
| Mass | 2.9 kg (roll-up 2.73 kg plus 6% margin) |
| Actuated joints | 13: four leg, two toe, two wheel, one tail, four neck and head |
| Movement | Glides at 0.35 m/s (0.5 m/s cap); "shuffle-walks" with planted feet at 0.10 m/s; turns on the spot; crosses door bars; docks itself |
| Brain | Raspberry Pi 5 8 GB running the Claude Agent SDK, with unmodified Claude Code also installed; RP2350 microcontroller owns every motor |
| Battery | 3S2P, 65 Wh, user-swappable; about 6 h mixed use, 3.4 h of continuous gliding, 9 h idle (est.) |
| Dock | A floor "lily pad" it can approach from any direction and turn on while charging |
| Prototype parts | about $1,420 including spares (several prices unverified) |
| Retail | $1,299 with dock, sold direct to adults |
| Audience | Adults and their households. Account holder 18 or over; box marked 14+; never sold or styled as a toy |

The one decision that shapes everything: **it does not balance.** A small biped is reported to run about one hour (unverified), has constant gear whine, will fall, and needs an estimated 12 to 18 months to survive a living room (B02's estimate). A statically stable creature with driven feet draws about 17 W when moving against B03's 26 W estimate for a walking prototype, draws nothing in its legs when sitting, is silent when still, cannot fall in normal use, and can be built and made dependable in ten weeks. The legs are real and they work for a living (height, lean, stride, weight shift), so it still reads as an animal and not as a speaker on wheels.

---

## 1. Name candidates and pitch

Collision checks below are from memory only; nobody has run a trademark search **(unverified)**. None contains "Claude" or "Anthropic".

| # | Name | Why |
|---|---|---|
| 1 | **Batuta** (lead) | Arabic pet word for "little duck" (بطوطة) and an echo of the traveller Ibn Battuta. Three open syllables, no p, v or hard g, so it is said the same way in English and Arabic. Rare in everyday speech in both languages, which is what a wake word needs. No robot of this name known to me |
| 2 | **Wadi** | "Valley, riverbed" in Arabic (وادي); sounds like "waddle" in English. Weakness: a common Arabic word, so it would trigger the wake word by accident in Arabic-speaking homes |
| 3 | **Labib** | Arabic for "quick-witted" (لبيب), from the proverb that the clever one understands from a hint. Fits a robot that acts on a gesture. Easy in English ("la-BEEB") |
| 4 | **Sanad** | Arabic for "someone you can lean on" (سند). Says "useful" rather than "cute". Two syllables, reads cleanly in English |
| 5 | **Zaki** | Arabic for "bright, clever" (ذكي). Lively in English. Weakness: close to an existing children's cartoon character name (memory, unverified), which pulls toward the toy category we must avoid |

**Pitch.** Batuta is a calm, duck-like companion that glides and waddles through your home on quiet feet, lives on a charging pad it finds by itself, and gets real things done through your own Claude tools, whether you speak to it, message it from the Claude app, or drive it from Claude Code.

---

## 2. Character and silhouette

### 2.1 The creature

Think of a river pebble that grew a neck. The body is a smooth teardrop, pitched 18 degrees nose-up, heavy and low at the back where it comes down to a tail that rests on the floor. Two short legs in soft coral knit come out of recessed arches under the "wings". Each ends in a round heel (the wheel, under a closed cap) with a flat webbed paddle pointing forward. A short neck carries a rounded head with a broad, short, slightly upturned bill, two flush black bead eyes set a little to the sides, and one soft crest on top. A single curled tail feather rises behind.

It is deliberately not any existing character: no antennae, no protruding goggle eyes, no exposed mechanical legs, no backward knee, no boxy head. No part, proportion or file is taken from Disney's BDX, Microduck, Open Duck Mini or Reachy Mini.

### 2.2 Overall dimensions (standing, nominal)

| Dimension | mm |
|---|---|
| Height to top of head / to crest tip | 313 / 325 |
| Height roosting (legs folded on their stops) / stretched tall | 279 / 333 |
| Width across the feet / across the body | 184 / 136 |
| Length, bill tip to tail-curl tip | 250 |
| Wheel track (centre to centre) / wheel axle to tail contact | 140 / 130 |
| Ground clearance of the belly: roost / stand / tall | 9 / 43 / 63 |

### 2.3 Landmarks for drawing

Coordinates in mm at the standing pose. Origin on the floor under the midpoint of the wheel axle; x forward, y to the robot's left, z up. Front view uses y and z, side view x and z, top view x and y.

| Feature | Position (x, y, z) | Size and notes |
|---|---|---|
| Wheel-heels | (0, ±70, 36) | 72 mm diameter, 26 mm tyre. Closed coral cap ("spat") over the top and outer face, outer face at y = ±92. Only the bottom 12 mm of tyre shows |
| Toe paddles | from axle to (70, ±70, 5) | 10 mm thick, 44 mm wide at the heel, 70 mm at the tip, three shallow toe ridges, soft TPU edge. Hinged on the wheel axle. Underside floats 5 mm above the floor |
| Hips | (0, ±46, 128) | Hidden inside the body arches. Only about 45 mm of knit-covered leg is visible between body and heel |
| Body | chest front (55, 0, 135); belly low point (-10, 0, 43); shoulder top (2, 0, 193); tail root (-118, 0, 100) | Teardrop 200 long, 136 wide, 150 high. A 108 mm wide keel runs between the wheels |
| Wing panels | centre (-55, ±68, 120) | 110 x 70 mm sculpted panels, dark colour. Left is the battery door (two captive screws). Right covers the USB-C port, SD card and reset. Both are touch-sensitive |
| Tail fairing and tail wheel | wheel centre (-130, 0, 29) | 58 mm omni wheel, mostly hidden by a ski-shaped fairing. Rolls forward, slides sideways |
| Tail curl | root (-118, 0, 100), tip (-150, 0, 150) | Soft silicone, one curl of 18 mm radius, wags ±35 degrees |
| Shoulder deck | centre (2, 0, 193) | Flat 70 mm ring around the neck. Four microphone ports on a 64 mm circle at 45, 135, 225, 315 degrees |
| Collar lights | (36, 0, 188) | Two hard-wired LEDs facing forward: white "microphones live", amber "microphones off" |
| Microphone switch | (-32, 0, 192) | Slide switch on the nape, 12 mm travel, shows a coral flag when muted |
| Stop button | (-58, 0, 178) | 16 mm latching button, coral, recessed 2 mm. Cuts motor power in hardware |
| Neck | yaw axis at x = 2; base pitch axis (2, 0, 205); head pitch axis (14, 0, 249) | 46 mm neck link inside a knit sleeve, leaning 15 degrees forward |
| Head | centre (26, 0, 267) | 98 deep, 104 wide, 92 high, rounded |
| Bill | root x = 72, tip (100, 0, 263) | 52 wide, 16 thick, tip turned up 6 degrees. Soft matte TPU |
| Eyes | (64, ±31, 276) | 36 mm round AMOLED behind flush glass, canted 18 degrees outward. Black and glossy when off, so they still look like eyes |
| Camera | (66, 0, 293) | 12 mm window on the brow, between and above the eyes |
| Crest and shutter | slider on top of head, x = 15 to 45 | Soft 12 mm tuft. Slide it forward 14 mm and a coral leaf covers the lens and a switch cuts camera power |
| Bill light | under the upper lip, z = 255 | Six warm RGBW LEDs behind a diffuser, visible as a glowing lip |
| Speaker | grille (48, 0, 128) | 44 mm perforated "bib" on the chest; 40 mm driver in a 70 cc sealed chamber |
| Depth sensor | (52, 0, 98) | 8x8 time-of-flight, behind a 10 x 6 mm window, tilted 20 degrees down |
| Cliff sensors | (38, ±86, 30) and (-146, 0, 34) | One on the front outer corner of each spat, one behind the tail wheel |
| Charging target | centre (0, 0, 43) on the belly | Flush gold-plated board: centre pad 30 mm across, outer ring from 30 to 54 mm radius. Not live unless docked |
| Head and bill touch | top of head; bill tip | Capacitive pads under the shell: pat the head, "boop" the bill |

### 2.4 Colour, material, finish

- **Body:** warm chalk white, matte, with a fine stone-like texture (slicer "fuzzy skin" on the prototype, which also hides layer lines; moulded texture in production).
- **Wing panels and the cap of the head:** deep petrol blue, satin.
- **Feet, leg knit, crest, tail curl, the two privacy flags and the stop button:** coral. Coral means "this is a part you can touch or that tells you something".
- **Bill:** apricot soft-touch TPU. **Eyes:** gloss black glass.
- Prototype: PETG or ASA shells with 1.6 mm skins on a printed spine, TPU 95A bill and toe edges, crest and tail cast in silicone (or printed in soft TPU), knitted polyester leg and neck sleeves. Everything is made on a desktop printer with hand tools and a soldering iron; the one ordered board, the belly charging target, can be cut from brass shim if it is late. Production: flame-rated PC/ABS (UL 94 V-0) around battery and electronics, screws throughout, no glue (B05).

### 2.5 Recognisable in silhouette

1. The pebble body leaning back on its tail, like a bird resting on its rump.
2. The "comma" foot: a round heel with a flat paddle in front.
3. One curled tail feather and one crest. Never a pair of anything on top of the head.
4. The broad short bill with a glowing lip.
5. The sleeping pose: head turned back and tucked onto its own wing. No other robot on the market sleeps like this, and every person recognises it at once.

---

## 3. Expression system

Rules first. **The eyes never lie:** if the camera shutter is closed, the lids drop and the gaze stops following people, because it cannot see them. **The body goes quiet to listen:** while a person is speaking, the legs and neck are held still or limited to 10 degrees per second, so servo noise does not reach the microphones. **Sounds are short and its own:** a small vocabulary of synthesised reed-and-wood "kwa" notes, each under 400 ms, designed from scratch and not sampled from any animal recording or film robot.

Channels: eyes (pupil size, lids, gaze, blink), bill light, sound, neck (four joints), body posture (height, lean, pitch), feet (toe taps), tail (wag), and the crest and tail curl, which wobble passively with every move and give free secondary motion.

| State | Eyes | Sound | Posture and motion | Light |
|---|---|---|---|---|
| **Attention** (heard its name, or someone arrives) | Lids snap open, pupils widen, gaze goes to the sound direction | One rising "kwa?" | Head turns to the voice within 200 ms, then the body turns on its wheels; rises 20 mm; tail up | Bill light off, waiting |
| **Listening** | Steady gaze on the speaker, slow blinks, pupils slightly large | Silent | Frozen except a 10 degree head tilt; leans 5 degrees toward the speaker | Bill light breathes very dimly so you know it is hearing you |
| **Thinking** (a turn or a task is in progress) | Gaze drifts up and to one side; three small dots orbit in one iris | A soft double tick every few seconds on long tasks | Head tilts 15 degrees, one toe taps slowly, tail still | Bill light shimmers left to right |
| **Speaking** | Looks at the listener, natural blinks | The voice, from the chest | Small nods on stressed words; still feet | Bill light follows the loudness of the voice |
| **Joy** (task done, greeting, praise) | Lids curve into upward arcs | Two-note chirp | "Happy feet": both toes patter for one second, tail wags fast, quick 6 degree side-to-side sway | Warm pulse |
| **Doubt** (did not understand, low confidence, needs a yes or no) | One lid lower than the other, pupils small | Falling "mm?" | Head roll 20 degrees, body leans back 5 degrees, tail drops | Dim amber, steady |
| **Low battery** | Slow heavy blinks; at 15% a small battery glyph sits in one iris | A yawn, once | Sinks 15 mm, movements slow by a third, then it says where it is going and heads for the pad | Fading pulse |
| **Camera shut** (crest pulled forward) | Lids half closed, no gaze following | Soft "click" | Orients by sound only | Coral leaf visible in the lens window |
| **Microphones off** (nape switch) | Normal, but a thin amber ring around each iris | None; it cannot hear | Still responds to touch | Amber collar LED, hard-wired; white LED dark |
| **Full privacy / sleep** (both, or asked to sleep) | Closed | None | Head turned back and tucked on the wing, legs folded on their stops, servos unpowered | All light off except the amber collar LED |
| **Remote session** (someone is driving it from the Claude app) | Violet ring around each iris for the whole session | Says "Remote session from (owner)" aloud at the start | Normal | Violet bill light |
| **Brain offline** (network or Linux lost) | Eyes run their own idle blinks; a small cloud-with-slash glyph | Says once: "I have lost my connection" | Stops, then carries on in offline mode | None |

What it never does: guess a person's mood from their face or their tone of voice. It reacts to the words people say and to touch. No emotion recognition exists in the software, the tools or the prompt (B04, B05).

---

## 4. Mechanics

### 4.1 Joints

Leg angles are measured from straight down, positive forward. Each leg is a two-link leg whose two servos both sit inside the body: one turns the thigh directly, the other sets the shank angle through a parallelogram pushrod. The wheel axle is the ankle, so the toe joint carries no body weight.

| # | Joint | Axis | Range | Actuator | Location |
|---|---|---|---|---|---|
| 1, 2 | Thigh, left and right | Lateral (pitch) | -10 to +70 deg (stand: +40) | Feetech STS3215, 12 V version | In body at the hip |
| 3, 4 | Shank, left and right (via pushrod) | Lateral (pitch) | -70 to +10 deg (stand: -40) | Feetech STS3215, 12 V | In body at the hip |
| 5, 6 | Wheel, left and right | Lateral, continuous | Unlimited; 0.5 m/s cap | Direct-drive hub motor, 72 mm, integrated field-oriented drive and encoder (Waveshare DDSM210 class) | In the heel |
| 7, 8 | Toe paddle, left and right | Lateral, on the wheel axle | -15 (pressed down) to +50 deg (raised) | Feetech STS3032 small bus servo, with a breakaway link | On the knuckle |
| 9 | Tail wag | Vertical (yaw) | ±35 deg | STS3032 | Tail root |
| 10 | Neck yaw | Vertical | ±120 deg | STS3215, 12 V | In body, under the shoulder deck |
| 11 | Neck base pitch | Lateral | -20 (back) to +60 deg (forward) | STS3215, 12 V | On the yaw turret |
| 12 | Head pitch | Lateral | -45 (down) to +35 deg | STS3032 | Top of the neck link |
| 13 | Head roll | Fore-aft | ±30 deg | STS3032 | Inside the head |

Mechanical limits and helpers: the hip-to-axle distance runs from 58 mm (legs folded onto rubber stops: the "roost", where the folded leg is a rigid strut and the leg servos are switched off) through 92 mm (stand) to 112 mm (tall). Travel is 54 mm. A torsion spring at each thigh carries part of the standing load. The camera shutter is manual and has no motor.

Six STS3215, five STS3032, two hub motors: three part numbers, thirteen actuators.

### 4.2 Links

| Link | Length (mm) | Mass (g) | Notes |
|---|---|---|---|
| Thigh | 60 | 18 | Printed, two bearings |
| Shank | 60 | 16 | Printed |
| Pushrod and crank | 60 | 14 | Parallelogram to the shank |
| Knuckle (carries hub motor, toe servo, cliff sensor) | 34 wide | 20 | Hub motor bolts on by its fixed shaft |
| Hub motor with tyre | 72 dia. | 250 (memory, unverified) | Unsprung, lowest mass on the robot |
| Spat (wheel cap) | 76 dia. | 22 | Closed outer face |
| Toe paddle | 70 | 18 | TPU edge |
| Tail fairing | 105, body to wheel | 30 | Fixed to the body; ski-shaped underside |
| Tail omni wheel | 58 dia. | 65 (est.) | |
| Tail curl | 55 | 10 | Silicone |
| Neck yaw turret | 40 dia. | 30 | Thin-section bearing, 12 mm cable bore |
| Neck link | 46 | 60 with head pitch servo, sleeve and wiring | |
| Head | 98 x 104 x 92 | 220 complete | |
| Body | 200 x 136 x 150 | 1,375 complete | See roll-up |

### 4.3 Mass roll-up

| Group | Contents | g |
|---|---|---|
| Head | Two eye boards 50; camera 9; crest shutter and switch 12; shell and bill 95; bill light 6; roll servo 21; touch board 6; wiring and fasteners 21 | 220 |
| Neck | Link with pitch servo 60; turret 30; base pitch servo 55; yaw servo 55 | 200 |
| Body | Skins 166; spine, battery bay, speaker chamber 205; Pi 5 with cooler and card 78; motion and power boards 120; microphone array 35; speaker and amplifier 50; sensors 9; battery 330; four leg servos 220; harness 80; charging target 15; switches and LEDs 12; fasteners, inserts, springs 55 | 1,375 |
| Tail | Fairing 30; omni wheel 65; curl 10; wag servo 21; cliff sensor 1 | 127 |
| Legs (two) | Each: thigh 18, shank 16, pushrod 14, bearings 12, knit sleeve 8, spring 4 | 144 |
| Feet (two) | Each: hub motor 250, knuckle 20, spat 22, paddle 18, toe servo 21, cliff sensor 1 | 664 |
| **Roll-up** | | **2,730** |
| Margin 6% | | 164 |
| **Design mass** | | **2,900** |

The head is 7.6% of total mass (B02 asks for 20% or less). A quarter of the mass (the feet) sits 36 mm off the floor. Computed centre of mass: 32 mm behind the wheel axle and 110 mm above the floor (est.). The battery slides ±15 mm in its bay to trim this; in week 7 the robot is weighed wheel by wheel to confirm.

### 4.4 Stability arithmetic

- Weight: 2.9 kg x 9.81 = 28.4 N. Tail share = 28.4 x 32 / 130 = 7.0 N (25%). Wheels carry 21.4 N, so 10.7 N each.
- **Braking:** the robot pitches onto its toes when deceleration exceeds g x 32 / 110 = 2.85 m/s². Firmware caps normal braking at 1.5 m/s² and emergency braking at 2.5 m/s², and shifts both feet forward while braking. If it pitches anyway, the toe paddles touch after 4 degrees and catch it.
- **Sideways:** at the centre of mass the support triangle is 70 x (1 - 32/130) = 52.8 mm wide each side. Tip angle = atan(52.8 / 110) = 25.6 degrees. A 0.35 m/s turn of 0.2 m radius needs 0.61 m/s², or 0.06 g, against a limit of 0.48 g.
- **Backward:** cannot tip; the tail is there.
- **If it is knocked over anyway** (child, dog): it lands on a rounded side from 110 mm. The microcontroller sees more than 25 degrees of tilt, cuts wheel torque and lets the legs go slack. It asks to be set upright. It does not try to get up.

### 4.5 Torque check: hardest joints

**Leg servos.** With the foot under the hip, each leg servo carries (vertical leg force) x (horizontal reach of its link).

- Leg force standing = wheel load - weight of the foot itself = 10.7 - (0.332 x 9.81 = 3.26) = 7.47 N.
- Link reach standing: the two 60 mm links span 92 mm, so each leans acos(92/120) = 39.9 degrees and reaches 60 x sin 39.9 = 38.5 mm.
- **Standing torque = 7.47 N x 0.0385 m = 0.29 N-m per servo.**
- Worst case, a low crouch (span 70 mm, reach 48.7 mm) during a sway that puts 75% of the wheel load on one leg, with a 1.5x bump factor: (0.75 x 21.4 - 3.26) x 1.5 = 19.2 N; 19.2 x 0.0487 = **0.94 N-m peak**.
- Hard braking with the tail fully unloaded: (14.2 - 3.26) x 0.0385 = 0.42 N-m.
- STS3215 12 V: 2.9 N-m stall (corroborated in B02); 1.0 N-m continuous rating **(unverified)**.
- **Margins: stall is 10.1 times the standing load and 3.1 times the worst peak.** Standing uses 29% of the unverified continuous rating and 10% of stall. B02's rule for bipeds is a peak-to-static ratio of 2.5 or more; this design has four times that, because it does not crouch on one leg.
- Roosting: zero. The legs sit on stops with servos off. The robot spends most of its life like this.

**Leg speed.** The shuffle-walk moves each foot ±21 mm at 1.2 Hz; peak foot speed is 0.16 m/s. A 60 mm link at the servo's 45 rpm no-load speed **(unverified)** moves 0.28 m/s. That is 56% of no-load speed, acceptable at 10% of stall torque.

**Wheels.**

- Flat floor, accelerating at 1 m/s² with rolling resistance of 3%: (2.9 + 0.85) N / 2 x 0.036 m = 0.07 N-m per wheel. On carpet at 10% resistance: 0.10 N-m.
- A 15 mm door bar taken at 0.35 m/s: lifting the wheel load takes 21.4 N x 0.015 m = 0.32 J. The robot arrives with 0.5 x 2.9 x 0.35² = 0.18 J. The motors supply the remaining 0.14 J over 29 mm of travel: 4.9 N average, or 0.09 N-m per wheel average, perhaps three times that at first contact (est.).
- Required hub motor: 0.2 N-m continuous, 0.45 N-m peak, 150 rpm or more at 11 V. The DDSM210 class is about 0.2 N-m rated and 210 rpm (memory, unverified), which gives 0.79 m/s at the tyre, capped to 0.5 in firmware. This part is the first thing tested (week 2).
- The legs help: before the front wheels climb, both feet move 21 mm forward, taking 22% of the load off the wheels; then both feet move 30 mm back, which drops the tail load from 7.0 N to about 1 N so the tail wheel is pulled over almost weightless.

**Neck base pitch.** Head and neck link above the joint: 280 g, centre 68 mm out. Leaning 60 degrees forward: 0.28 x 9.81 x 0.068 x sin 60 = 0.16 N-m, plus 0.05 N-m for a 2 Hz head bob. Peak 0.21 N-m against 2.9 N-m stall: 14 times. The servo is oversized on purpose; a lightly loaded servo is a quieter one, and it is the same part number as the legs.

**Head pitch.** 220 g x 9.81 x 0.025 m = 0.054 N-m against about 0.44 N-m stall for the STS3032 (memory, unverified): 8 times.

**Clamping force.** Leg servo torque is limited in firmware to 60% (1.7 N-m). At a 60 mm link that is 29 N at the foot, against the 140 N adult-hand limit quoted in B05. All leg linkages sit inside a knit sleeve; wheels are capped; no gap between 5 and 12 mm is reachable.

---

## 5. Electronics

### 5.1 Blocks

| Function | Prototype part | Notes |
|---|---|---|
| Main computer | Raspberry Pi 5, 8 GB, active cooler, 64 GB card | Meets Claude Code's documented floor of 4 GB RAM on 64-bit ARM Linux (B03, B04). Runs Raspberry Pi OS 64-bit (Debian). Product: Compute Module 5; ship 4 GB only if measured use after hours of running stays under 3 GB |
| Realtime controller | Raspberry Pi Pico 2 (RP2350) | Owns both servo buses, both hub motors, IMU, cliff sensors, depth sensor, battery monitor, motor power switch, watchdog. Signed boot in production |
| Eye controllers | The ESP32-S3 on each AMOLED eye board | Render the eyes locally at 60 frames per second. Linux sends only gaze, lid and expression commands. On silence from Linux they keep blinking and show the offline glyph |
| Microphones and echo cancelling | reSpeaker Flex XVF3800, four microphones, circular, USB | Same voice chip Reachy Mini uses (B03, confirmed). Echo cancelling, beamforming, direction of arrival |
| Speaker | 40 mm, 4 ohm, 5 W full-range in a 70 cc sealed chest chamber | All audio is played through the XVF3800 so its echo reference is sample-aligned. A separate class-D amplifier only if the board's own output proves too weak (unverified) |
| Camera | IMX708 wide-angle, 12 MP, autofocus, USB version | Same sensor as Camera Module 3 Wide (B03). USB so that a round four-wire cable, not a flat flex, passes through the turning neck. Fallback: Camera Module 3 Wide on a 500 mm flex with yaw limited to ±90 degrees |
| Depth | VL53L8CX 8x8 time-of-flight on the chest | Looks forward and down: obstacles, table edges ahead, the dock boss |
| Cliff | Three single-zone time-of-flight sensors | Two at the front outer corners of the feet, one behind the tail. Read by the microcontroller |
| Motion sensing | BNO085 IMU | Tilt, pick-up detection, heading for turns. Product: BMI088 class |
| Touch | Two MPR121 capacitive boards | Head, bill tip, back, both wing panels |
| Displays | Two 1.43 inch round AMOLED, 466 x 466 | Also show a pairing code, a timer ring or a QR code in one eye when asked |
| Light | Six SK6812 RGBW in the bill; two hard-wired collar LEDs; LED ring on the dock | |

No Jetson, no neural accelerator, no LiDAR, no LTE, no coin cell (B03, B05).

### 5.2 Wiring and buses

- **USB to the Pi (three of four ports):** microphone array, camera, Pico 2. The fourth stays free for service.
- **Pi UART, one direction, 921,600 baud:** eye commands, broadcast to both eye boards.
- **Pi I2C:** the two touch boards.
- **Pico bus A (12 V, half-duplex serial, 1 Mbps):** six STS3215. **Pico bus B (6.5 V):** five STS3032. Servo return delay is set to zero on every servo; B02 records that the factory default wastes 40% of a control tick.
- **Pico serial bus C:** the two hub motors.
- **Pico I2C:** IMU, three cliff sensors, depth sensor, battery monitor (INA228).
- **Pico to Pi:** USB serial at 100 Hz both ways, plus one hardware heartbeat line that does not depend on the USB stack.
- **Through the neck (12 mm bore, ±120 degrees):** camera USB, eye UART, I2C, bus B, LED data, 5 V and ground. About fourteen conductors in one silicone-jacketed bundle with a service loop.
- **Down each leg:** hub motor (power and data), toe servo, cliff sensor: nine conductors inside the knit sleeve.

### 5.3 Privacy hardware

- **Camera:** the crest slider moves an opaque coral leaf over the lens, and the same motion opens a switch in the camera's 5 V supply. With the crest forward the camera is covered and unpowered. Software can read the switch but cannot change it.
- **Microphones:** a double-pole slide switch on the nape. One pole opens the supply to the four microphones (on the prototype by a small interposer on the microphone flex cable; in production on the board). The other pole lights the amber collar LED. The white collar LED is wired to the microphone supply rail itself, so it is lit exactly when the microphones have power (B03). The speaker keeps working, so a muted Batuta can still sound a timer.
- **Stop button:** a latching button that opens the enable line of the motor power switch. No firmware is in that path.

### 5.4 Battery and charging

- **Pack:** 3S2P lithium-ion 18650 (Molicel P30B class), 10.8 V nominal, 6.0 Ah, **64.8 Wh**, 330 g, with its own protection board. Under the 100 Wh shipping threshold (B05). Behind the left wing panel on two captive screws, one connector, no glue, no software pairing: the end user can replace it with a screwdriver, which is what the EU battery rule asks for from 2027 (B05, unverified date).
- **Why three cells:** the 12 V servos and the hub motors run directly from 9.0 to 12.6 V with no conversion loss.
- **Production pack:** a catalogue 3S "smart battery" of about 65 to 70 Wh that already carries UN 38.3 and IEC 62133-2 reports, with a fuel gauge. B05 estimates this avoids $25,000 to 35,000 of pack testing (unverified).
- **Rails:** pack voltage to motors through an electronic fuse that the microcontroller and the stop button both control; 5.1 V 5 A buck converter for the Pi; 6.5 V 3 A buck for small servos.
- **Charging:** on the prototype a 3S constant-current, constant-voltage charger module at 2.5 A; in production a BQ25798-class charger with two inputs (dock contacts and the USB-C port behind the right wing) and power-path, so a docked robot runs from the wall (B03). 0 to 80% in about 1.9 h (est.).
- **The dock ("lily pad"):** a 240 mm round floor pad, ramped at the rim, dished 4 degrees toward a central boss 100 mm wide and 6 mm high. Two spring pins stand on the boss, one at the centre and one 42 mm out. They meet the centre pad and the ring on the robot's belly at any heading, with ±12 mm of position tolerance. The pad takes 15 V from a third-party certified 45 W USB-C adapter, so no mains voltage is in our product (B05). The pins are dead until a magnet in the belly and a low-current identity check confirm a robot is sitting there; then an electronic fuse limits current to 3 A.
- **Why this dock matters:** the robot drives on forwards from any direction, with no backing in. The hub motors freewheel when unpowered, so on the dished pad it rolls to the centre by gravity; it then turns 90 degrees and lets itself settle again, which centres the other axis. It looks like a dog circling before lying down. It then folds its legs, and the belly meets the pins. Seated, it can still turn its whole body to face whoever is talking, using only the silent wheels, with the charge ring sliding on the pins.

### 5.5 Power budget and runtime

Watts. Computer, sensor and audio rows follow B03's budget; servo and wheel rows are my estimates for this body and are the numbers most worth measuring.

| Load | Roosting, listening | Conversing | Gliding 0.3 m/s | Shuffle-walk |
|---|---|---|---|---|
| Main computer | 3.0 | 4.5 | 6.0 | 6.0 |
| Microphone array | 0.5 | 0.5 | 0.5 | 0.5 |
| Camera | 0.2 | 1.0 | 1.0 | 1.0 |
| Eyes | 0.6 | 0.8 | 0.8 | 0.8 |
| Microcontroller and sensors | 0.35 | 0.65 | 0.95 | 0.95 |
| Amplifier and speaker | 0.05 | 0.8 | 0.3 | 0.3 |
| LEDs | 0.1 | 0.3 | 0.3 | 0.3 |
| Bus servos (eleven) | 0.8 | 2.5 | 3.4 | 6.8 |
| Hub motors (two) | 0.3 | 0.5 | 2.5 | 2.0 |
| Regulator loss | 0.6 | 1.0 | 1.3 | 1.4 |
| **Total** | **6.5** | **12.6** | **17.1** | **20.1** |

How the servo rows were reached: a leg servo holding 0.29 N-m draws about 0.26 A in its motor, roughly 0.4 W each including electronics; with the legs on their stops that falls to idle electronics only. Moving the body on a hard floor at 0.3 m/s takes 0.26 W of mechanical power; the rest of the 2.5 W is driver and winding loss.

| Use, on 58 Wh usable (90% of 64.8 Wh) | Hours (est.) |
|---|---|
| Roosting and listening, off the dock | 9.0 |
| Continuous conversation | 4.6 |
| Continuous gliding | 3.4 |
| Continuous shuffle-walking | 2.9 |
| Mixed: 60% idle, 30% talking, 10% moving (9.5 W average) | 6.1 |

For comparison, B03 estimates 1.3 to 2.6 h of walking and 3.5 to 7 h mixed for a walking biped on a 36 to 72 Wh pack (B03 arithmetic checked, servo inputs assumed), and small bipeds are reported at about 1 h (unverified). Batuta also goes home by itself, so in practice the owner never sees an empty battery.

Peak current is about 13 A for a fraction of a second (est.), well inside the cells' 30 A rating each.

**Heat.** The Pi sits mid-body with its cooler. Air enters through slots under the rear belly and leaves under the tail. The fan is off while listening whenever the processor is under 65 degrees C. A two-hour soak test in the closed body is part of the week 8 gate.

---

## 6. Mobility

### 6.1 How it moves

| Mode | What you see | Speed | How |
|---|---|---|---|
| **Roost** | Sitting low, legs folded, head free | 0; can still turn on the spot | Legs on stops, leg servos off, wheels only |
| **Glide** | Standing, feet together, a slight sway and lean into turns, head bobbing gently | 0.35 m/s default, 0.5 m/s cap, 0.15 m/s reverse | Wheel speed control; legs set height, roll and pitch |
| **Shuffle-walk** | Feet alternate: one stays planted on the floor while the body passes over it, the other slides forward. Body rocks side to side, tail counter-wags | 0.10 m/s (0.12 stretch) | Each foot moves ±21 mm fore and aft at 1.2 Hz; each wheel turns at exactly (body speed + foot speed relative to body), so the "planted" foot is truly still on the floor. No foot leaves the ground |
| **Turn on the spot** | Pivots about the point between its feet; tail swings round | 120 deg/s cap | Wheels counter-rotate; the omni tail wheel slides sideways |
| **Door-bar routine** | Leans back, front feet climb, leans forward, tail follows | Slow | Depth sensor and wheel current detect the bar; legs shift weight as in 4.5 |
| **Poses** | Tall, bow, crouch, lean, happy feet, look over shoulder, sleep tuck | | Leg and neck inverse kinematics, scripted |

### 6.2 How the control policy is obtained

**Day one needs no learned policy and no balance controller.** The robot is statically stable in every mode, so motion is plain kinematics: a pattern generator on the microcontroller at 200 Hz produces foot paths; leg inverse kinematics turn them into servo targets; wheel speed is computed from the no-slip rule above. An error costs a little tyre scrub, never a fall. This is the main reason the schedule fits ten weeks, where B02 estimates 6 to 10 weeks just to first steps and 3 to 5 months to robust walking for an original biped.

A MuJoCo model of the robot is still built in week 1 from CAD with weighed masses. The real `bodyd` software runs against it before it touches hardware (B02's lesson), and it gives regression tests for docking and the door-bar routine.

**Navigation on day one** is line of sight and landmarks, not a map: turn to a voice (direction of arrival), find a person or the dock in the camera, drive there with the depth sensor guarding; remember the path it drove by odometry and retrace it; go to up to eight owner-placed printed markers ("kitchen door", "desk").

### 6.3 What works on day one, and what is deferred

| Works in the 10-week prototype | Deferred |
|---|---|
| Roost, stand, tall, all poses and gestures | Whole-home mapping and room-to-room errands without markers (camera-plus-depth localisation; product phase) |
| Glide to 0.35 m/s, turn on the spot, lean into turns | 0.5 m/s cruising outside tested rooms |
| Shuffle-walk at 0.10 m/s on hard floors | Shuffle-walk on carpet |
| Hard floors, low-pile rugs up to about 10 mm; door bars: target 15 mm rounded, 10 mm square (est., measured at the week 8 gate) | Deep-pile carpet. Stairs: never |
| Cliff stop on tables and stair heads | |
| Self-docking from up to 4 m in line of sight; turning on the dock | Finding the dock from another room |
| Come to a voice, follow a person in one room, return along its own path | |
| | "Tiptoe" trick: lifting the tail and balancing on two wheels for a few seconds. Tail and toes sit 5 to 8 mm from the floor on either side, so a failed balance just settles back. This is the one place a learned or optimal controller is planned (mjlab, with a measured hub-motor model) |
| | True stepping with a foot in the air. Not planned for version 1. Each leg is a four-screw cartridge with one connector, so a different leg can be fitted later without redesigning the body |

Plain statement for the judges: **on day one nothing walks in the biped sense. It rolls, and it shuffle-walks with both feet on the floor.** That is a choice. The walking ducks already exist at $399; none of them is quiet, lasts an afternoon, or parks itself.

Noise targets (est., measured in weeks 2 and 5): gliding under 35 dBA at 1 m, shuffle-walk under 45 dBA, roosting silent with the fan off.

---

## 7. The Claude brain

### 7.1 Processes on the robot

Each is a systemd service under its own Linux user.

| Process | Job |
|---|---|
| `bodyd` | The only process allowed to open the microcontroller's serial port. Offers a small local API (Unix socket; token-protected WebSocket on the home network, documented and open). Checks every request against policy, issues motion leases, runs the local behaviours (dock, follow, come, retrace, door bar) |
| `sensed` | Camera, person and marker detection on the CPU, depth frames, sound direction |
| `voiced` | Audio in and out through the XVF3800, wake word, voice activity, end-of-turn detection, speech-to-text, text-to-speech, barge-in |
| `faced` | Expression engine: turns the robot's state into eye commands, bill light, sounds and posture requests |
| `mind` | The Claude Agent SDK host: fast voice path, long-lived agent session, tools, hooks, permissions, memory, spend caps |
| `offlined` | Offline intents (7.7) |
| `setupd` | Local web page at `batuta.local`: Wi-Fi set-up over Bluetooth, memory book, skills folder, MCP servers, mode switch, web terminal |
| `updated` | Signed A/B updates with rollback (production) |
| `claude` | The unmodified Claude Code command-line program, installed from Anthropic's own signed package repository, version pinned. Used only in owner mode (7.6) |

### 7.2 The tool interface to the body

Claude never sends joint angles, speeds above the caps, or anything continuous. It asks for intents through one MCP server, `batuta-body`, which is a thin client of `bodyd`. The same server is registered for the Agent SDK and for Claude Code, marked always-loaded so Claude does not spend a round trip searching for it (B04).

| Tool | Arguments (all bounded and schema-checked) | Result |
|---|---|---|
| `look` | target: person, sound, left, right, up, down, behind, or yaw and pitch within joint limits | done |
| `express` | one of: attend, think, joy, doubt, sorry, yes, no, proud, sleepy; intensity 0 to 1 | done |
| `gesture` | one of: happy_feet, tail_wag, shimmy, nod, shake, bow, look_over_shoulder, tall; repeats up to 5 | done |
| `move` | kind: forward, back, turn, come_here, follow; distance up to 2 m; angle up to 360 deg; pace: slow or normal | distance actually moved, and why it stopped |
| `go_to` | dock, last_speaker, or a named marker | arrived or the reason not |
| `pose` | roost, stand, tall, sleep | done |
| `take_photo` | size: small (640 x 480) or large (1024 x 768) | the image, or "shutter closed" |
| `scan_room` | none | six frames from a full turn on the spot |
| `show_in_eye` | timer, code, QR or icon; payload up to 120 characters | done |
| `play_sound` | name from the sound set | done |
| `status` | none | battery, docked, switches, temperatures, faults, mode |
| `stop` | none | stopped |

Speech is not a tool on the voice path: text streamed from the model goes straight to text-to-speech. Owner-mode sessions get one more tool, `say`, so the owner's Claude Code can speak through the robot.

### 7.3 The safety layer

Three layers, and only the last one is trusted.

1. **Policy gate in `mind`:** a `PreToolUse` hook on every `mcp__batuta-body__*` call with `on_failure="block"` and a 2-second timeout. B04 notes hooks fail open by default, so this is treated as manners, not safety.
2. **`bodyd`:** validates arguments again, refuses motion while docked contacts are live, while held, or with the stop latched. It grants motion in 2-second leases that only its own local behaviours can renew; Claude cannot renew one. If the network drops, `bodyd` lets the current short segment finish, stops, and switches to offline mode.
3. **The microcontroller (independent of the model, of Linux and of the network):**

| Limit | Value | Action |
|---|---|---|
| Joint angles | Soft limits 3 degrees inside every hard stop | Clamp |
| Joint speed and acceleration | Per joint; halved in "listening" profile | Clamp |
| Leg and neck torque | 60% of servo maximum | Clamp; a stall of 100 ms releases the joint |
| Servo temperature | Derate at 60 C, release at 70 C | Sit down, report |
| Ground speed | 0.5 m/s forward, 0.15 m/s reverse, 0.1 m/s within 0.5 m of anything the depth sensor sees | Clamp |
| Speed against look-ahead | Speed never higher than can stop inside the floor the depth sensor has confirmed | Clamp |
| Braking | 1.5 m/s² normal, 2.5 m/s² emergency | |
| Cliff | Any foot or tail sensor sees a drop over 40 mm | Brake, back off 30 mm, report |
| Tilt | Roll or pitch beyond 25 degrees | Wheels free, legs slack |
| Picked up | Lift detected by acceleration, wheel load and cliff sensors together | All motion off until set down for 1 s |
| Brain heartbeat | Missed for 100 ms | Brake to a stop within 0.3 s |
| Brain heartbeat | Missed for 2 s | Fold onto the stops, servos off; eyes show "offline" |
| Battery | Under 15%: only "go to dock" is accepted. Under 7% or 9.3 V: roost, motor power off | |
| Stop button | Hardware | Motor power off |

Claude Code in owner mode has a shell on the robot. It runs as a user with no access to the serial port, so it can only reach the body through `bodyd`. The microcontroller's firmware can be replaced only with a physical button press on the prototype and only with a signed image in production. This is how the design meets Anthropic's hardware rule that limits be "enforced by the equipment or a controller independent of model output", with a safe state when the connection is lost (B04). Whether a small home robot falls under the policy's consumer-device exclusion is unconfirmed (unverified), so the design meets the stricter reading anyway.

### 7.4 The voice loop and its latency budget

Path: microphones and echo cancelling (XVF3800), then wake word (our own model trained on synthetic speech with openWakeWord's Apache-licensed code; the pretrained models are non-commercial, B03), then voice activity and end-of-turn (Smart Turn, BSD), then speech-to-text, then Claude Haiku 5.5 streaming, then text-to-speech sentence by sentence, then the speaker.

| Stage | Budget | Basis |
|---|---|---|
| **Acknowledgement: blink, head tilt, bill light** | **under 200 ms** | Local only: triggered by the voice-activity detector, drawn by the eye controllers |
| End-of-turn decision | 250 to 500 ms | B03 (cloud figures unverified) |
| Final transcript | 0 to 100 ms | B03 |
| Claude first token, then first speakable clause | 600 to 1,000 ms plus 100 to 300 ms | B03 (unverified; no published figure for Haiku 5.5) |
| Text-to-speech first audio | 130 to 250 ms | B03 (unverified) |
| Playback buffer | 40 to 100 ms | B03 (est.) |
| **End of speech to first spoken word** | **about 1.0 to 2.0 s (est., not measured)** | Target: median under 1.2 s, 95th percentile under 2.0 s |
| Same, fully on-device speech | about 1.5 to 2.4 s (est.) | Moonshine Small needs 527 ms on a Pi 5 (B03, confirmed, described as pessimistic) |

Settings that make this work:

- The fast path is a direct streaming Messages API call to `claude-haiku-5-5`, with thinking switched off (`thinking: {"type": "disabled"}`, accepted on Haiku 5.5 at effort high or below) or effort `low`; both are measured in week 1. Haiku 5.5 thinks by default at medium effort, which would delay the first word (B03).
- The persona and tool definitions form a byte-stable cached prefix. The fast path keeps a rolling context of at most 20,000 tokens, far below the 100,000-token line above which Haiku 5.5 costs five times as much (B04).
- When the request needs real work, Haiku says one bridging sentence ("Let me look at your calendar") and hands the job to the agent session. The robot goes into its thinking pose. The answer is spoken when it arrives, typically 3 to 20 s later (est.).
- **Barge-in:** echo cancelling lets it hear you over its own voice. If that proves unreliable with servos moving, the fallback is that while speaking it only accepts its name or a touch on the head (B03).
- Speech defaults: on-device speech-to-text and a local voice cost nothing and work offline; a designed cloud voice is the premium option. Arabic recognition and voice quality are unknown for every engine named here and are tested in week 1.

### 7.5 Which model does what

| Job | Model | Why |
|---|---|---|
| Conversation, acknowledgements, choosing gestures, quick camera glances | Claude Haiku 5.5 (`claude-haiku-5-5`), thinking off or effort low | Fastest; $0.10 / $0.50 per million tokens under 100,000 prompt tokens |
| Simple tool tasks (timer, lights, add to list, read calendar) | Haiku 5.5 through the Agent SDK | About $0.007 a task on B04's model (unverified) |
| Default agent session: mail, calendar changes, research, multi-step tasks, careful looks at a photo | Claude Sonnet 5.5 (`claude-sonnet-5-5`), effort low to medium | $2 / $10; the right balance for everyday agent work |
| Hard planning, long tasks, on request | Claude Opus 5.5 (`claude-opus-5-5`) as a subagent | $4 / $20; capped per task |
| Nightly tidy-up of memory | Haiku or Sonnet through the Batch API | Half price, not urgent |

Sonnet 5.5 and Opus 5.5 reject forced tool choice, so the agent uses automatic tool choice with strict schemas (B04). In owner mode the owner's own Claude Code settings decide the model.

### 7.6 The two connection modes

| | **Product mode** (default for everyone) | **Owner mode** (for people with their own Claude plan) |
|---|---|---|
| What runs | Our `mind` process on the Claude Agent SDK | The unmodified `claude` binary, exactly as Anthropic ships it, with every built-in sign-in method intact |
| Sign-in | An API key. Either the owner's own Claude Console key, typed into the robot's local page and stored only on the robot, or our service tier | The owner opens the robot's terminal (SSH, or the web terminal on the local page), runs `claude` and signs in **themselves through Anthropic's own flow**. Our software never sees, stores or forwards the credential; the binary writes its own credential file |
| Branding | "Batuta, Powered by Claude" | Plain text only: "Claude Code is preinstalled" |
| Owner's claude.ai connectors | Not available with an API key (B04, confirmed). The owner adds their own MCP servers on the local page: Home Assistant, calendar, mail, notes | Arrive automatically with the owner's login (B04, confirmed) |
| Skills | `SKILL.md` folders on the robot's disk | The same folders on disk. Whether the owner's account skills also sync into a terminal session is **(unverified)**: B01 says yes, B04 quotes "Custom Skills do not sync across surfaces". The folder on disk is the route we rely on |
| Remote Control from the Claude app | No (refused with an API key) | Yes: `claude remote-control --name Batuta` runs as a service. From the Code tab of the Claude app the owner types or sends photos, and that session can call `batuta-body` to move, look, speak and photograph |
| Voice | Yes, always | The voice persona stays on product mode. A bridge that passes speech into the owner's signed-in session is built and used only on the founder's own unit, which is individual use, and is **not shipped** until Anthropic confirms in writing that it is allowed (B04 lists this as an open question) |
| Bill | API usage, capped | The owner's own plan, at Anthropic's limits |
| Environment | Our gateway address or the owner's key | No API key and no gateway address in its environment, or Remote Control and connectors are refused (B04) |

On the founder's own prototype, the Agent SDK may run on the founder's own plan login, which B04 confirms is permitted for individual use and brings the connectors with it. A letter to Anthropic sales describing both modes goes out in week 1; nothing in product mode depends on the answer.

Things this design never does: show its own "Sign in with Claude" screen, collect or relay a Claude account credential, or pay for a customer's subscription usage.

Permissions in product mode: the agent has the body tools, memory, the owner's MCP servers and web search. It has no shell and no file tools unless the owner turns on a developer switch. It runs in `default` permission mode with a `canUseTool` callback: anything that sends, deletes, shares a photo outside the home, or unlocks something is read back and needs a spoken "yes". **Batuta never moves money.** It prepares the cart or the draft and hands it to the owner's phone. Keeping payments off the device also keeps one part of the EU radio cybersecurity standard out of scope (B05, unverified).

### 7.7 Memory, skills, offline, and not being bricked

- **Memory** is a folder of plain Markdown files on the robot (people who introduced themselves, places, routines, preferences), kept with Claude's client-side memory tool. The owner reads, edits and deletes it in the "memory book" on the local page. Camera frames are dropped from the conversation after each turn. Audio is deleted after transcription.
- **Faces:** no face recognition in the prototype. If added later it is off by default, runs only on the device, needs each person to enrol themselves, and nothing biometric is sent to Claude, which in any case will not name people in images (B04).
- **Skills** are ordinary `SKILL.md` folders. Six ship with it: morning brief, kitchen helper, house messenger, home control, work sidekick, wind-down. Anyone can write another.
- **Offline** (no internet, or no Claude): wake word, on-device speech, and a fixed set of intents: come here, follow me, go home, stop, sleep; timers, alarms, clock; lights and scenes through a Home Assistant on the same network; today's agenda from the last sync; "remember this", which stores a note for Claude to process later. It stays a pet with a few commands, and it says so.
- **If the company disappears:** the local API is documented and open, skills and memory are files, MCP configuration is a standard file, the owner's own API key or owner mode needs none of our servers, and updates are not required to run. The written end-of-life promise is to publish the unlock that lets owners load their own system image.
- **Disclosure:** it introduces itself as an AI on first use and at the start of each remote session.

### 7.8 Monthly usage cost per owner

Claude only, using B04's token model, which was arithmetically checked there but whose inputs are assumptions **(unverified until measured on a real session)**.

| Profile | Per month |
|---|---|
| Light, one adult (B04) | about $4 |
| **Typical, two adults (my profile)** | **about $13** |
| Family of four (B04) | about $26; $31 if caches start cold |
| Power user with 20 Sonnet and 5 Opus tasks a day (B04) | about $153 |

My typical profile: 50 voice turns a day ($0.35), 12 conversation starts a day ($0.27), two Sonnet tasks a day at the cold-cache price of $0.17 ($10.20), two Haiku tasks a day ($0.42), 60 glances ($0.07) and 5 careful looks a day ($0.31), 60 web searches ($0.60), nightly memory tidy ($0.50, est.). Total $12.72.

Speech: nothing on the device. Cloud speech at list prices is about $0.56 to $1.36 per hour of conversation (B03, unverified), so 15 hours a month is $8 to $20. Default spend cap: $30 a month, set by the owner, with a spoken warning at 80%.

---

## 8. What it does that no current robot does

### 8.1 Five demonstrations a reviewer could film

1. **The errand from a phone.** The owner is in a café. In the Code tab of the Claude app they type: "Check whether I left the balcony door open and send me a photo." At home, in one unbroken shot, Batuta's eyes take a violet ring, it says "Remote session from Sara", stands up off its pad, glides to the "balcony" marker, stretches tall, looks, and the photo arrives on the phone with the answer. Then it goes home and circles onto its pad. This is the owner's own Claude Code driving a body, with nothing of ours in between.
2. **A real action by voice, with a real confirmation.** "Batuta, move my three o'clock with Omar to tomorrow and tell him why." It tilts its head, taps a toe, and says: "I will move Design Review to tomorrow at three and send Omar this: ... Shall I?" "Yes." Happy feet. The calendar and the sent mail are shown on a laptop next to it.
3. **Charging without being parked.** Two people talk across a room. Batuta sits on its pad between them, charging, and turns its whole body silently to face whoever is speaking, like a spectator at a tennis match. When the room goes quiet it turns its head back, tucks its bill onto its wing and sleeps. A caption shows the charge current the whole time.
4. **Pull the router's plug.** Mid-conversation the internet goes. Batuta says: "I have lost my connection. I can still keep time, follow you, and work the lights." It then sets a timer, follows the reviewer to the kitchen, turns the lights off, and at 15% battery excuses itself and docks. Plug the router back in and it picks up the note it was asked to remember.
5. **Privacy you can see and it cannot override.** The reviewer pulls the crest forward: coral lens cover, lids drop, it stops following them with its eyes. They slide the nape switch: white light out, amber on. It tucks its head. Then the reviewer opens the wing panel and shows the two switches sitting in the supply wires.

A spare for a developer audience, filmed at a desk: the owner asks Batuta to run a long test suite on their build machine and tell them when it is done. It shows a progress ring in one eye, and when the run ends it perks up, glides over and reports "All 214 passed".

### 8.2 Five everyday uses in month six

1. **Morning brief from the pad.** The first "good morning" gets today's meetings, the weather, anything urgent in the inbox and yesterday's unfinished reminders, then "Shall I do anything about these?"
2. **Hands-busy kitchen helper.** It follows you in, reads a recipe one step at a time, runs several named timers (one shown as a ring in its eye), converts units, and adds to the shopping list in whatever app your MCP server reaches.
3. **House messenger and reminders.** "Tell Omar dinner is ready": it goes to his marker and says it. "Remind me when the washing machine finishes": it watches the Home Assistant sensor and comes to find you.
4. **The home's voice, with a face, that still works offline.** Lights, climate, scenes, "is the garage shut?", through Home Assistant's MCP server; the basic commands keep working without internet.
5. **Work sidekick.** Dictate a note and it lands in your documents; ask for a summary of the pull request that just arrived; get a physical nudge five minutes before a meeting; ask it to keep an eye on a long job and come and tell you.

Why these last: each one is something people already do every day with a phone or a speaker, made better by a thing that comes to you, looks at you and already has your tools. None depends on novelty.

---

## 9. Bill of materials

### 9.1 Prototype (one unit)

Source classes: D = electronics distributor (Pimoroni, DigiKey, Adafruit, Pololu class); R = robotics reseller (Seeed, DFRobot, Waveshare class); M = marketplace (Amazon, AliExpress class); P = printed or made in-house; B = PCB or pack house.

| Item | Qty | Unit $ | Total $ | Source | Price basis |
|---|---|---|---|---|---|
| Raspberry Pi 5, 8 GB | 1 | 175 | 175 | D | B03 gives $130 to 180 **(unverified)** |
| Active cooler, 64 GB card | 1 | 20 | 20 | D | (memory) |
| Raspberry Pi Pico 2 | 2 | 5 | 10 | D | B03 (memory) |
| Carrier board parts, bus buffers, connectors | 1 | 25 | 25 | D | (est.) |
| BNO085 IMU board | 1 | 29.50 | 29.50 | D | B03 |
| VL53L8CX carrier | 1 | 24.95 | 24.95 | D | B03 |
| Single-zone ToF cliff sensors | 3 | 10 | 30 | D | (est.) |
| MPR121 touch boards | 2 | 8 | 16 | D | (memory) |
| reSpeaker Flex XVF3800, circular | 1 | 52 | 52 | R | B03 **(unverified)** |
| Speaker 40 mm 4 ohm 5 W; class-D amplifier | 1 | 16 | 16 | M | B03 (memory) |
| IMX708 wide camera, USB | 1 | 45 | 45 | R | (est., unverified) |
| Round AMOLED 1.43 in ESP32-S3 boards | 2 | 30 | 60 | R | B03: $26.99 to 31.99 |
| RGBW LEDs, light pipes, copper tape | 1 | 8 | 8 | M | (est.) |
| Feetech STS3215, 12 V | 6 | 22 | 132 | R | B02: $19.90 to 22 **(unverified)** |
| Feetech STS3032 | 5 | 18 | 90 | R | (memory, unverified) |
| Direct-drive hub motor, 72 mm (DDSM210 class) | 2 | 40 | 80 | R | (memory, unverified) |
| Bus servo adapter boards | 2 | 5 | 10 | R | B02 |
| Omni wheel 58 mm | 1 | 10 | 10 | M | (est.) |
| 3S2P 18650 pack, 65 Wh, with protection | 1 | 55 | 55 | B | (est.); cells $5.99 to 8.99 each in B03 |
| 3S charger module | 1 | 12 | 12 | M | (est.) |
| Buck converters 5.1 V 5 A and 6.5 V 3 A | 1 | 30 | 30 | D | (est.) |
| Motor power switch with fuse, battery monitor | 1 | 14 | 14 | D | (est.) |
| Switches, stop button, fuses, connectors, wire | 1 | 35 | 35 | M | (est.) |
| Belly charging-target board, magnet | 1 | 12 | 12 | B | (est.) |
| Dock: certified 45 W USB-C adapter and cable | 1 | 22 | 22 | M | (est.) |
| Dock: USB-C trigger, fuse, Hall sensor, small controller, LED ring, two spring pins | 1 | 30 | 30 | D | (est.) |
| Filament: PETG or ASA 2 kg, TPU 0.5 kg | 1 | 68 | 68 | M | (est.) |
| Bearings: 20 small, one thin-section | 1 | 30 | 30 | M | (est.) |
| Inserts, screws, shafts, springs | 1 | 45 | 45 | M | (est.) |
| Knit sleeves, casting silicone, mesh | 1 | 25 | 25 | M | (est.) |
| Cables, sleeving, sundries | 1 | 20 | 20 | M | (est.) |
| **Subtotal** | | | **1,231** | | |
| Spares and contingency, 15% (one spare of each servo, one hub motor) | | | 185 | | |
| **Prototype total** | | | **about $1,420** | | Under B02's $1,500 guide |

Not included: 3D printer, tools, and Claude and speech usage during development (about $30 a month, est.). No GPU workstation is needed for day one.

### 9.2 Production estimate at 1,000 units

All lines are estimates; those resting on brief figures say so.

| Item | $ per unit |
|---|---|
| Compute Module 5, 4 GB, storage, Wi-Fi (B03: about $95 to 110, **unverified**) | 100 |
| Main board: RP2350, power, charger, servo buses, XVF3800 and four microphones, smart amplifier | 45 |
| Eyes: two bare 1.43 in AMOLED panels (B03: $8 to 12 each, **unverified**), one ESP32-S3 | 27 |
| Camera module, IMX708 wide (B03: $25 to 35) | 28 |
| Depth sensor, three cliff sensors, IMU | 15 |
| Speaker and chamber | 6 |
| Actuators: six STS3215 at $15, five small servos at $9, two hub motors at $22 (volume prices **unverified**) | 179 |
| Catalogue certified 3S smart battery | 45 |
| Dock with certified 45 W adapter | 24 |
| Plastics: about 24 moulded parts, soft bill and toe edges | 23 |
| Bearings, shafts, springs, fasteners | 14 |
| Harnesses, belly board | 16 |
| Knit sleeves, silicone crest and tail | 5 |
| Packaging, guide, markers | 8 |
| **Materials** | **535** |
| Assembly, calibration and test (B05: $5 to 10) | 9 |
| Factory margin, 10% | 54 |
| **Ex-works** | **about $600** |
| Landed, with B05's 10 to 35% freight, duty and tariff uncertainty (unverified) | $660 to 810 |

This is within, but at the top of, the $400 to 550 materials range B05 assumed. The reason is 13 actuators and a 4 GB computer in a year when memory is expensive (B03, unverified).

### 9.3 Retail price: $1,299, with the dock, sold direct

- B05's rule: direct retail at 2.5 to 3 times materials, 4 times through stores. 2.5 x $535 = $1,338. So $1,299 is the floor of what direct sale supports, and store distribution is not possible at this price. That is acceptable: B05 and B01 both say adults, direct, low thousands of units.
- Per unit at $1,299 and a mid landed cost of $720: payment, shipping and support about $70; warranty and returns reserve 6%, $78. Contribution about **$430, or 33%**. One thousand units contribute $430,000, against B05's $270,000 to 620,000 of external spend before inventory (est.). The hardware pays for its own tooling and certification at 1,000 to 1,500 units and no more; the business needs the second and third thousand.
- Where it sits: above SwitchBot's $699.99 plush pet (unverified) and Loona at $429 to 499, below Astro at $1,599 (unverified) and far below aibo. It is the only one in that range that does the owner's real work, lasts an afternoon and parks itself. It is 3.3 times a Microduck, and it does not compete with one: that is a kit for learning to make robots walk.
- **No mandatory subscription.** The owner pays Anthropic for their own usage (own key or own plan). An optional plan at about $12 a month adds the designed cloud voice with a fair-use hour limit, managed sign-in for Google and Microsoft connectors, and an encrypted remote relay. Security updates are free for the stated support period, which EU law sets at five years or more (B05, confirmed).
- **Path to $999:** at 5,000 units, with volume servo pricing, our own certified pack, and a cheaper 4 GB compute module once the agent's real memory use is measured, materials fall to about $410 to 430 (est.), and $999 clears the 2.3 to 2.4 multiple.
- **No crowdfunding for engineering money.** A pre-sale of the first 300 at $1,099 opens only when units are at design validation, in regions already certified (B05's lesson from Jibo and Vector).

---

## 10. Prototype plan: ten weeks plus two in reserve

Three roles: M (mechanics and form), F (firmware and control), S (software and agent). Two people can cover three roles in twelve weeks; one person should drop the second unit and the tiptoe work. Long-lead parts (servos, hub motors, microphone array, eye boards) are ordered on day one.

| Week | Work | Proof at the end of the week |
|---|---|---|
| 1 | **Brain on a bench.** S: Pi 5, microphone array, speaker; install the Agent SDK and Claude Code on the actual board (check the 16K-page kernel issue B04 flags); voice loop with cloud speech and Haiku; measure latency; test Arabic and English speech engines. M: CAD skeleton, MuJoCo model, one leg test rig. F: Pico toolchain, servo bus driver. Send the two-mode letter to Anthropic | A talking board with a measured latency histogram; the SDK runs on the Pi or we know why not |
| 2 | **Skateboard mule.** M and F: two hub motors, omni tail wheel, Pico, IMU, cliff sensors on a flat plate with a 2.9 kg dummy at the right centre of mass. Door-bar, rug, braking and cliff tests; sound level of the wheels. Leg rig: two-hour thermal hold at 0.3 N-m and a speed test. S: custom wake word training; eye firmware on one board | Hub motor accepted or replaced by a geared motor; measured door-bar height; leg servo temperature curve |
| 3 | F: safety firmware (limits, watchdog, tilt, pick-up, cliff, leases), `bodyd`. M: spine, battery bay, leg cartridges printed; dock pad with boss, pins and handshake. S: `voiced` end-of-turn and barge-in on the bench | Limits demonstrated by trying to break them from the Pi; dock pins live only with the handshake |
| 4 | **Skeleton stands.** Assemble legs, wheels, tail, spine, computer, no skins. Poses, glide, turn on the spot, first shuffle-walk. Docking by camera and depth sensor, 20 logged attempts | Video of the bare skeleton shuffle-walking and docking; outsiders asked "does this read as walking?" |
| 5 | **Head and voice in the real body.** M: neck, head, eyes, camera, crest shutter, bill light. S: expression engine, head tracking by sound and vision. Audio in final geometry: echo cancelling and barge-in with servos moving; microphone boots; speaker chamber | The seven expressions on video; barge-in success rate measured |
| 6 | **Mind meets body.** S: `batuta-body` tools, hook with fail-closed setting, spoken confirmations, Sonnet agent session, memory book, first MCP servers (Home Assistant, calendar). Owner mode on the founder's login: Remote Control drives the body. Offline mode | A calendar change by voice; an errand from the Claude app |
| 7 | **Skins and finish.** M: shells, wing doors, sleeves, crest and tail casting, texture, wiring tidy. F: privacy switches verified with a meter, by cutting power not by reading a flag. Weigh every group and each wheel | Mass and centre of mass against the roll-up; finished-looking robot |
| 8 | **Gate.** 50 docking cycles; door bar and rug; 30 table-edge approaches; two-hour soak; latency; mixed-use runtime; sound levels | Pass marks: docking 95% or better; 15 mm rounded and 10 mm square bar 9 of 10; zero cliff failures; servo cases under 55 C; median latency 1.3 s or better; 5 h or more mixed use. Each miss has a named fallback in section 11 |
| 9 | **Month-six behaviours.** The six skills; markers and messenger; follow-me; morning brief. The robot starts living in the founder's home around the clock with a failure log | Seven days of logged home use |
| 10 | Film the five demonstrations. Fix the ten worst items in the log. Write the assembly guide, wiring diagram, open local API description and the first risk-assessment file | Demonstration reel; documents; actual cost against section 9 |
| 11 to 12 (reserve) | Second unit built by a different person from the guide. Pre-compliance thinking with a test lab call. Tiptoe balance in simulation only | A second working robot; a list of everything the guide got wrong |

---

## 11. Top risks and how each is retired early

| # | Risk | Why it matters | Retired by | Fallback |
|---|---|---|---|---|
| 1 | The hub motor is not what I remember (torque, mass, noise, bus protocol are all from memory, unverified) | Mobility, door bars and silence depend on it | Week 2 mule with dummy mass, before any body CAD is frozen | 12 V geared motors with encoders and printed 72 mm wheels: louder, proven, same foot envelope |
| 2 | Servo noise reaches the microphones and spoils barge-in. B03 calls this unsolved in the industry | Conversation quality is the product | Week 5 measurement in the real body. Design already helps: leg servos off at rest, body still while listening, silent wheels, microphones in rubber boots, servos on soft mounts | While speaking, accept only the wake word or a head touch; swap neck servos for quieter current-controlled ones |
| 3 | Anthropic does not accept owner mode as drawn, or the voice bridge | The "your own Claude" promise | Letter in week 1 (B01 and B04 both say get it in writing). Product mode is complete without it | Ship product mode only; keep owner mode as a documented do-it-yourself option for developers; never market sign-in until approved |
| 4 | The shuffle-walk does not read as walking, and the robot looks like "a speaker on wheels" | Wow, and the UX judge | Week 4 skeleton video shown cold to ten outsiders | Lean harder on sway, head bob and happy feet; tiptoe trick promoted from deferred |
| 5 | Any-heading dock is unreliable (pins, dish centring, finding the pad) | Self-docking is what makes a 6-hour battery feel endless | Weeks 3 and 4: 20 cycles; week 8: 50 cycles | A backboard dock with a funnel for the tail and the robot reversing in, looking over its shoulder |
| 6 | Classified as a toy or a children's product because it is a cute duck (B05) | Adds toy testing, child privacy law and a stricter cyber class | Adult account, adult price, adult marketing and direct channel from day one; toy-grade pinch, small-part and battery-door rules built in anyway; lawyer review of the look and the marketing before any pre-sale | Sell first where the lawyer is comfortable; tone down the styling of the marketing, not the product |
| 7 | Materials cost of $535 leaves only a 33% contribution at $1,299 | Business survival at low thousands of units | Quote the six largest lines (computer, servos, hub motors, pack, eyes, main board) at volume during weeks 9 to 12 | Hold at $1,399; cut to a three-joint neck and one small servo fewer; start the $999 cost-down earlier |
| 8 | The Agent SDK misbehaves on the Pi 5 (page size, memory growth over days, B04 unverified) | The brain | Day one install on the real board; a 72-hour soak in week 9 with memory logged; the session subprocess is recycled nightly | 4K-page kernel; 8 GB kept for production |
| 9 | Arabic speech is poor on the chosen engines | The founder's own market | Week 1 bake-off of two recognisers and two voices in both languages | Cloud speech for Arabic only; English on-device |
| 10 | Homes defeat a three-point roller: cables, sock piles, rug fringes, the tail wheel catching | Returns | Week 8 obstacle course; stuck detection (wheels turning, no motion) makes it stop and ask for help rather than grind | Larger tail roller under the same fairing; "stay in this room" default |
| 11 | Remote driving and photographs upset other people in the home | Trust, and privacy law | Designed in: violet eyes, spoken announcement, the crest shutter always wins, no silent mode for remote sessions; privacy notice and impact assessment drafted before any unit leaves the founder's home | Remote camera off by default; enabling it needs someone physically at the robot |
| 12 | The look is judged too close to an existing character | Legal and reputational | Counsel reviews front, side and top drawings against BDX, Microduck, Open Duck Mini and Reachy Mini before the skins are printed in week 7 | The differences are structural (tail on the floor, wheel heels, flush eyes, single crest), so changes would be to surface detail only |

Regulatory items carried from B05 that this concept already satisfies by design: pack under 100 Wh and user-replaceable; USB-C input with someone else's certified adapter; one pre-certified radio (the Pi or Compute Module, antenna untouched); no coin cell; screws, no glue; hard-wired microphone and camera cut-offs; no emotion recognition; spoken AI disclosure; payments kept off the device; smart-home control as an optional skill and not the core function, which may matter for the EU cyber-resilience class (unverified, needs an opinion).

---

## What I could not verify

- Hub motor (DDSM210 class) and STS3032 specifications and prices: from memory.
- STS3215 12 V continuous rating, speed and Western prices: unverified in B02.
- Every hardware price marked above; the 2026 Raspberry Pi prices in particular (B03).
- Cloud speech latencies and prices; Claude first-token times (B03).
- The monthly Claude cost model's token counts (B04).
- Whether Anthropic accepts owner mode as designed, and whether account skills sync to a terminal session (briefs disagree).
- Arabic support and quality in the speech engines named.
- Trademark availability of all five names.
- All power, runtime, noise, door-bar and stability figures are my calculations for a robot that does not exist yet. The week 2 mule and the week 8 gate are there to replace them with measurements.
