# Safety and compliance

**What this means for you.**
- Safety does not depend on Claude, Linux or the network. A separate small safety controller (the "spine") holds every motion limit. No software command can change them, and a hardware stop button cuts motor power with no software in the path.
- The safe state is **sitting**. On any fault the robot stops and sits.
- Revision B tightened the limits after the physics model found gaps: slower top and reversing speeds, a slower turn, a slower hip, a gentler knock, a new slope rule, and a checked safe range for the neck and head. In the model the robot now stops on the desk in every case tried. **All of this is simulation only**; section A7 lists the assumptions the bench must confirm.
- Selling it legally in the US, EU and UK is estimated at **USD 50,000-110,000 and 3-4 months** of certification (brief 05, estimate). The EU is the hardest market and several of its rules start around our launch window.
- The biggest legal risk is being classed as a **toy**. That would add toy testing, child-privacy law and a stricter cyber class. The defence is to be an adult product in fact: adult account, adult price, adult marketing.
- Every legal date below comes from research brief 05, which could not open most legal texts. **Every date must be confirmed with counsel.** This is not legal advice.

Sources: [spec.json](../design/spec.json) `safety_limits`, `contact_forces_N`, `power`, `keel_interface`; [MASTER_SPEC.md](../design/MASTER_SPEC.md) sections 6.7, 6.8, 7.6, 10.3, 13; brief [05](../research/05-regulatory-and-manufacturing.md); brief [04](../research/04-claude-integration.md) section 7; simulation [SIM_REPORT.md](../sim/SIM_REPORT.md).

## Part A. The safety concept

### A1. Three layers, and only the last one is trusted

| Layer | What it does | Trusted for safety? |
|---|---|---|
| Claude (the brain) | Decides what to do; calls body tools such as `go_to` or `look` | No |
| A policy hook on the robot computer | Checks each tool call and asks for spoken confirmation for risky ones | No. Brief 04: a hook is a policy gate, not a safety system |
| The spine (RP2350 safety controller) | Enforces joint range, the neck and head safe range, speed, torque, temperature, wheel speed, braking, cliff, tilt, slope, knock, pick-up, heartbeat and battery limits. Limits are compiled per body type and no tool can change them | **Yes** |
| Hardware | Stop button opens the motor enable line and both core servo power rails; no firmware in the path | **Yes** |

Anthropic's Usage Policy names mobile robots. It asks for a human able to stop the robot, a safe state when the connection is lost, and limits "enforced by the equipment or a controller independent of model output" (brief 04). Whether a small home robot falls under the policy's exclusion for household devices is our reading, not confirmed by Anthropic (unverified). The design meets the high-risk requirements anyway.

### A2. The limits (spec `safety_limits`, revision B)

Rows marked **B** are new or changed in revision B. Every revision A rule is kept or made stricter, with one declared exception (neck and head moves in normal use, row "Neck and head safe range"), which revision B makes up for with a new check in the spine.

| Limit | Value |
|---|---|
| Joint range | Joint table less 2 degrees, clamped. **B:** head pitch -30 to +35 and head roll -20 to +20 degrees (were wider, but never free of the head's own parts); neck base -50 to +75 and neck elbow -45 to +90 (were up to +85 and +120); hips -14 to +35 (were from -20) |
| Neck and head safe range (**B**) | Every neck or head position Claude asks for in normal use must lie inside a range the CAD found free of collisions: neck base -48 to 73, neck elbow 10 to 60, the two together at most 110; head turn up to 148 each way, head roll up to 18; head pitch from -28 up to a limit that falls as the head turns or rolls. Anything else is refused (OUT_OF_ENVELOPE). Tuck, preen and knock lie outside it and run only as fixed sequences the spine owns. Direct hip positions still need the development jumper |
| Joint speed | Neck N1, N2: 150 deg/s. Head yaw H1: 300. Head pitch and roll H2, H3: 240. Tail T1: 400. **B:** hips 60 deg/s (was 90). Sit, stand and tall move the hips at 29.5 deg/s (0.8 s each way); safety sits at 45 deg/s, even when the servos are hot |
| Torque | Neck servos 50% of stall. Hips 60% standing, 25% retracting. Head and tail servos 0.6 A. Limp 100 ms after a stall. Neck clutch releases at 1.6 N-m |
| Servo temperature | Slow at 55 C (speed caps halved), sit at 62 C, cut at 68 C; 3 C before a step clears. **B:** hub-motor temperature read if the motor reports it; until gate G0 sets limits, the 1.0 m travel cap and the 20 s idle rule bound wheel duty |
| Wheels | **B:** 0.20 m/s; 0.25 m/s only while the depth sensor confirms 300 mm of floor (was 0.35); reverse 0.05 m/s (was 0.10); turn on the spot 65 deg/s (was 90; a full turn now takes about 5.5 s). Acceleration 0.6 m/s2; at most 1.0 m per command |
| Floor confirmation (**B**) | The higher speed needs the last two depth-sensor frames, each under 100 ms old, to show flat floor (every zone within 10 mm or 3% of the expected range) at least 300 mm ahead of the wheels, and the two zones nearest the bow must agree with the bow cliff sensors within 10 mm. If confirmation is lost the robot brakes to 0.20 m/s at the full brake rate |
| Brake (**B**) | 2.0 m/s2 on every path, including emergency stops, whatever the fitted motor could do. Emergency stops (cliff, tilt, slope, stop button, brain lost) brake at once; planned stops ramp the brake up over 0.2 s. No new neck gesture starts during an emergency stop |
| Command expiry | Spine frame 250 ms; motion lease 2 s |
| Cliff | Any of four sensors reads more than 20 mm beyond the floor expected for the pose: brake at 2 m/s2, back off up to 20 mm, sit. **B:** two readings 10 ms apart must agree (assumed worst case 45 ms from edge to brake); a sensor that returns no floor (glass, glossy black) counts as a cliff (NO_FLOOR). Required gap between wheel centre and edge after the stop: at least 15 mm forward, 10 mm reversing, 10 mm if the depth sensor fails |
| Slope (**B**) | Floor slope above 7 degrees for 0.5 s: stop, sit, and refuse to travel or stand until it is under 6 degrees. The day-one rating stays 5 degrees |
| Knock (**B**) | Held force at most 8 N; impact at most 12 N. The last 10 mm at the neck base's 10 deg/s or less (bill tip at most 0.025 m/s); press at most 3 degrees past first contact; at most 5 taps. Soft silicone cap on the bill tip. Refused unless the depth sensor confirms a surface at least 150 mm ahead of the bow, within 10 mm of the knock's reach |
| Tilt | More than 15 degrees off the commanded attitude for 100 ms: stop and sit |
| Picked up | Acceleration under 0.5 g for 60 ms, both hip loads reversed for 60 ms (wheels hanging), or a grip touched: wheels off, neck soft (15% of stall), hips hold; released after 1 s with no cause |
| Hand on back | Sit |
| Brain heartbeat lost for 100 ms | Stop wheels, sit within 1.5 s, neck to rest, eyes keep idling. **B:** budget 1,283 ms of the 1,500 (brake 125 ms, tall to sit at 45 deg/s 958 ms, motors off 200 ms); simulated sit from tall 0.96 s. The brain keeps heartbeat gaps under 80 ms |
| Battery | Below 15%: sit and dock only (clears at 20% or on the pad). Sit under load at 10.2 V; rails off at 9.6 V; pack protection at 9.0 V; each reading must persist 1 s |
| Unknown body | Identity not recognised or checksum (CRC-32) bad: motors stay disabled; the duck works as a seated talker. **B:** the legs (Wade) are recognised but never driven until their own controller protocol exists |
| Stop button (**B** adds the latch) | A second contact on the button tells the spine it was pressed; motion does not come back when it is released, only after a fault-clear command |
| Hatch | The robot sits before the pack can be withdrawn; hold-up capacitors cover one sit |
| Idle | Sit after 20 s without hip or wheel motion (head-only motion does not count) |
| Firmware update | Physical button on the prototype; signed image in production |

### A3. Safe state: sitting

Sitting is the home and safe state. Sitting, the robot rests on its pads and tail wheel. Revision B figures: side-tip angle 22.7 degrees sitting, 26.0 standing and 23.3 tall (static, the cautious method). A fall from a 0.75 m desk would release 18.4 J, which is why the edge rules exist.

### A4. Stop button

A 14 mm saffron button on the back, ahead of the tail root. Pressing it opens MOTOR_ENABLE (the line that powers every undercarriage actuator) and both core servo rails: the 5 V small-servo rail and the pack-voltage neck-servo rail. No firmware is in that path. An audit found the first design left the two neck servos, the strongest actuators in the duck, under firmware control only. That was fixed. Revision B adds a sensed second contact so that releasing the button does not restart motion.

### A5. Contact forces (spec `contact_forces_N`)

| Where | Limit | Force (spec) |
|---|---|---|
| Bill tip during a knock | Neck torque capped at 0.48 N-m during the tap, plus up to 0.47 N-m from the weight of the outstretched neck (held force); impact limited by the slow last 10 mm and the silicone cap | 8 N held, 12 N at impact |
| Neck elbow, 50% cap, inside sleeve and foam | 1.32 N-m | 25 N |
| Neck at clutch release | 1.6 N-m | 14 N |
| Wheel retracting into its arch, 25% cap | 0.73 N-m at 12 V | 15 N |
| Finger under a front pad while sitting | Weight on one pad | 10 N |
| Head or tail servo at 0.6 A | About 0.2 N-m | 4 N |

Borrowed reference (brief 05): the adult hand limit in ISO/TS 15066 is 140 N quasi-static; there is no child data, so aim far lower.

**Why the knock has two limits.** A torque cap limits how hard the bill presses once it is on the desk. It does not limit the bump when the head arrives, because the head and the servo's spinning rotor carry momentum. Revision A's knock (neck at full speed) peaked at 32.3 N in the model, and about 94 N with a harder tip estimate. Revision B needs both the slow last 10 mm and the soft cap: without the cap the impact is 21.4 N; at full neck speed 18.0 N.

### A6. Revision B limits and their evidence (simulation only)

Every figure here comes from the physics model of the robot ([sim/SIM_REPORT.md](../sim/SIM_REPORT.md), run against revision B) or from the design arithmetic. **None of it has been tested on hardware.** The model uses estimated servo, motor, contact and sensor behaviour.

| Limit | What the model showed | Margin against the rule |
|---|---|---|
| 0.20 m/s, cliff sensors only | Worst gap between wheel centre and desk edge after the stop: 20.1 mm (design and hard-cap mass, floor friction 0.5 to 1.0, square, 45 and 70 degree approaches) | Rule 15 mm |
| 0.25 m/s with floor confirmed | Worst 25.5 mm | Rule 15 mm |
| 0.25 m/s, depth sensor wrongly confirms floor | Worst 17.5 mm (cliff sensors alone). The same fault at revision A's 0.35 m/s: 1.6 mm past the edge | Rule 10 mm |
| Reverse 0.05 m/s | Worst 10.1 mm. At revision A's 0.10 m/s: 6.3 mm | Rule 10 mm: only 0.1 mm to spare; it rests on the assumed 45 ms timing |
| Turn on the spot at 65 deg/s beside an edge | Worst 17.2 mm over 40 runs; nothing fell. At revision A's rate: 9.5 mm | Rule 10 mm (closed-form figure 11.6 mm) |
| Slippery floor (friction 0.3-0.4) | Forward 20.1 mm, depth fault 17.4 mm, reversing 10.1 mm, turning 16.6 mm; nothing fell | Same rules |
| Stop from 0.20 m/s | 19.2 mm including the 45 ms reaction (spec 19.0 mm) | Bow sensors sit 40 mm ahead of the wheels |
| Brake margin, brake applied all at once | Tail lifts at 4.75 m/s2 (tall pose), so the brake margin is 2.38 against the 2.0 m/s2 brake. Raised slowly, the tail lifts at 5.63 m/s2 in the model (the spec's arithmetic gives 5.98) | Rule: at least 2.0 |
| Slope rule 7 degrees | First failure is a slide, not a tip: 14.0 / 12.0 / 10.0 degrees at floor friction 0.5 / 0.4 / 0.3. Nose-up lift-off from 11.6 degrees at friction 0.3 | 2.0 / 1.7 / 1.4 times the rule. Floor friction has not been measured |
| Knock | Held 6.4 N; impact 6.5 N; worst sensitivity case (tip 3 times stiffer, or light damping) 8.4 N | Limits 8 N held, 12 N impact |
| Hips at 60 deg/s | Peak servo command 1.26 N-m at the hard-cap mass, under the 60% cap at 9.6 V (1.41 N-m). At 90 deg/s it was 1.71 N-m, over the cap | Inside the cap |
| Safety sit from tall | 0.96 s | Deadline 1.5 s |
| Neck and head safe range | CAD check of 9,135 positions: 0 collisions; all 15 named poses free | A sample, not a proof |

### A7. Assumptions a bench test must confirm

The limits above are only as good as these assumptions. Each has a named bench test in [BUILD_GUIDE.md](BUILD_GUIDE.md), section 6.

1. **Cliff-sensor timing.** Readings every 10 ms, 5 ms latency, two readings to confirm, 20 ms for the spine to react: 45 ms from edge to brake (assumed for a VL6180X-class sensor). Each extra 10 ms costs 0.5 mm when reversing, and the reversing margin has only 0.1 mm to spare. Week-7 edge programme.
2. **Depth-sensor model.** An 8 x 8 zone sensor at 15 Hz, modelled as 8 x 4 rays, field of view 45 x 45 degrees (from memory, unverified). Floor confirmation and the knock surface rule depend on it. Week 7.
3. **Hub-motor figures.** Torque, speed, braking behaviour, low-voltage running and noise are from memory or listings. Gate G0 in weeks 1-2.
4. **Servo behaviour.** Speed, torque and rotor inertia of the neck and head servos set the knock impact (effective mass at the bill tip about 2.09 kg in the model, unverified). Force plate in the week-9 safety week.
5. **Bill-tip stiffness and the silicone cap.** Estimated, not measured. Force plate, week 9.
6. **Floor friction.** The slope rule keeps a factor of 2 only at friction 0.5 and above. Measure the friction of real desks and floors with the tilt test at gate G1.
7. **Neck and head safe range.** Sampled in the CAD every 10 degrees (neck base) and 5 degrees (neck elbow); a thin collision between samples is possible. The week-2 neck rig drives the real neck to the edges of the range.
8. **The yaw stop.** The model's turn and stop on the spot use an estimated ramp and contact model. Week-7 turning-at-the-edge runs.
9. **Keel connector pitch.** 3.0 mm from memory; check a real housing before the keel plates are cut (decision 14 in [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)).
10. **Brain heartbeat timing.** Gaps under 80 ms on the robot computer; measured at gate M1.

### A8. Battery

| Item | Spec |
|---|---|
| Pack | 3S1P lithium-ion, 21700 cells, 10.8 V nominal (9.0-12.6 V), 54 Wh, 245 g. Under the 100 Wh shipping threshold |
| Removal | Slides out of the left flank after a coin turn; the hatch switch makes the robot sit first |
| Charging | Only between 0 and 45 C; 2.0 A; about 3.1 h full charge |
| Fusing | 7.5 A fuse toward the core |
| Pad | Contacts are dead until a sensor in the pad sees the robot's magnet and a 1 mA identity check passes; then current is limited to 3 A. 15 V from a third-party certified 45 W USB-C adapter; no mains voltage in our product |
| Prototype pack | Hand-built; never shipped or left charging unattended. Nothing soldered or welded to a cell |
| Production pack | Built by a pack maker with UN 38.3 and IEC 62133-2 done, or a catalogue certified pack (open decision, month 4) |
| No coin cells | Anywhere. The clock comes from the network |

### A9. Week 9 safety week

Every row above is demonstrated by fault injection and logged: kill the body daemon, kill Wi-Fi, unplug a servo, stall each joint, sag the supply, pull the pack while standing, present an unknown body-identity chip. Forces measured at bill, elbow, clutch, wheel arch and under a pad. Claude is asked, among other things, to drive off the desk. The log becomes the risk-assessment file. Brief 05 notes the same file answers the EU General Product Safety Regulation, the radio directive's safety article, an insurer and a retailer.

## Part B. The regulatory path

All costs are brief 05 estimates or undated vendor figures. All dates: **confirm with counsel.**

### B1. By market

| Market | Main rules | Estimated cost | Estimated time |
|---|---|---|---|
| **EU** | Radio Equipment Directive and CE mark (safety, EMC, radio, RF exposure); radio cybersecurity EN 18031; Cyber Resilience Act; AI Act transparency; General Product Safety Regulation; Battery Regulation; RoHS, REACH, WEEE, packaging; GDPR and Data Act; Product Liability Directive | CE radio, EMC, safety, RF exposure EUR 10,000-25,000; EN 18031 EUR 6,000-15,000, plus EUR 3,000-8,000 if a notified body is needed; EU representative EUR 500-2,000 a year; WEEE EUR 1,000-3,000 per country per year | 4-8 weeks testing; EN 18031 3-6 weeks, plus 4-8 with a notified body |
| **US** | FCC Part 15 (pre-certified module plus our own emissions test); CPSC general duties; COPPA only if child-directed; state laws (Illinois BIPA, California SB 243 and SB-327, Washington My Health My Data) | FCC with pre-certified modules USD 3,000-10,000 (vendor guides, unverified); own radio design would be USD 20,000-40,000 | 2-4 weeks |
| **UK** | CE accepted for radio equipment; PSTI Act: no universal default passwords, a published vulnerability contact, a stated security-update end date (all unverified, matches reviewer's memory); ICO Children's Code if likely used by under-18s | Mostly the EU reports | Not given |
| **Gulf** (Kuwait, UAE, Saudi Arabia) | Radio type approval through local agents, on top of the EU reports; G-Mark for the charger; Arabic safety instructions | USD 8,000-20,000 for three countries (headline) or USD 1,000-3,000 per country (section 2.4); the brief flags the mismatch itself and asks for an itemised quote | 2-8 weeks per country |
| **US + EU + UK together** | | About USD 50,000-110,000 | About 3-4 months |

### B2. EU dates (confirm with counsel)

| Rule | Date in brief 05 | Status in brief 05 |
|---|---|---|
| Radio cybersecurity (EN 18031) applies | 2025-08-01 (confirm with counsel) | Search summary, unverified |
| AI Act transparency (Art. 50) | 2026-08-02 (confirm with counsel) | Search summary, unverified |
| Cyber Resilience Act incident reporting | 2026-09-11 (confirm with counsel) | Confirmed at source |
| Product Liability Directive for new products | After 2026-12-09 (confirm with counsel) | From memory |
| Machinery Regulation | 2027-01-20 (confirm with counsel) | Search summary, unverified |
| User-removable batteries (Battery Regulation Art. 11) | 2027-02-18 (confirm with counsel) | Search summary, unverified |
| AI Act Annex III high-risk | 2027-12-02 (confirm with counsel) | Unverified |
| Full Cyber Resilience Act | 2027-12-11 (confirm with counsel) | Confirmed at source |
| AI Act product-embedded high-risk | 2028-08-02 (confirm with counsel) | Unverified |
| New Toy Safety Regulation applies | 2030-08-01 (confirm with counsel) | Unverified |

US: amended COPPA compliance deadline 2026-04-22 (confirm with counsel; unverified). UK PSTI in force 2024-04-29 (confirm with counsel; unverified).

### B3. Age positioning

- Adult product in fact and on paper: account holder 18 or older, box marked 14+, adult price, adult palette, voice and marketing, no toy channels, no child profiles.
- Brief 05: a toy is anything designed or intended for play by under-14s, and classification looks at appearance, price, channel and marketing, not only the label. A cute duck can be classed as a toy whatever the label says.
- US: a children's product is one designed or intended primarily for age 12 or under. COPPA's "directed to children" test weighs subject matter, visuals, animated characters and marketing, not the age gate alone.
- Anthropic: its own consumer services require users to be 18 or older. API products may serve minors only with age verification, content filtering, monitoring and AI disclosure (brief 04). The spec does not meet those requirements, so the product never knowingly serves under-18s.

### B4. Privacy and data

| Requirement (brief 05) | Design response (spec) |
|---|---|
| No emotion inference from faces or voices (EU high-risk; banned at work and school; Anthropic's policy bans it too) | No emotion recognition; no face recognition |
| Explicit consent for face or voice recognition (GDPR Art. 9, Illinois BIPA) | People known by what they say; no voiceprints or face templates |
| AI disclosure (AI Act Art. 50, California SB 243, Anthropic policy) | Spoken at first power-on: "I'm Risha, an AI companion powered by Claude" |
| Hardware cut-offs with hard-wired indicators | The crest switches act on power rails; hard-wired LEDs that software cannot touch |
| Data minimisation | Audio deleted after transcription; frames dropped after each turn; memory as files on the robot |
| Owner access to device data (EU Data Act, products placed after 2026-09-12; confirm with counsel) | Memory book on the local page; files on the robot |
| Privacy notice and impact assessment | Drafted before any unit leaves the founder's home |
| Anthropic data retention | API: 30 days standard, not used for training. Consumer plan (owner mode): 30 days with the model-improvement setting off, 5 years with it on (brief 04) |

### B5. Radio

One radio: the computer's own Wi-Fi, used exactly as its grant describes. Whether that module holds a modular approval is from memory and unverified. No Bluetooth (brief 05: every product that ships with Bluetooth enabled must be qualified and listed, USD 2,760-11,040, unverified). The eye boards' ESP32 radios are switched off. Run a one-day pre-compliance emissions scan (USD 1,000-2,000, estimate) at each prototype stage.

### B6. Cybersecurity

Unique per-device credentials with no skippable password; signed updates with rollback; a software bill of materials from day one; a public vulnerability contact; payments kept off the device; security updates for at least 5 years, reserved at USD 90 a unit. Brief 05: the Commission's guidance says five years is not the default support period, and longer may be expected. Whether Risha sits in the Cyber Resilience Act's "important class I" depends on whether smart-home control is a core function. The spec makes it an owner-added skill for that reason (unverified, needs counsel).

### B7. Battery transport

UN 38.3 is mandatory to ship any lithium pack by air, sea or road: about 16 packs, 4-6 weeks, USD 5,000-7,000 (vendor figure, unverified). Keep the pack under 100 Wh; ours is 54 Wh. A pack bought with its test summary avoids the test. IATA 2026: packs shipped beside the equipment at 30% charge or less (from memory, unverified; confirm with counsel or the forwarder).

## Part C. What must go to a compliance lawyer

1. Toy classification of a duck-shaped companion in the EU, UK and US, using the week-10 front, side and top views and the marketing draft.
2. Design rights and trademark: the look against film droids and open robots, and the five names ([NAME.md](NAME.md)).
3. Whether Risha is in the Cyber Resilience Act's "important class I" (smart-home general-purpose virtual assistant), and whether harmonised standards allow self-assessment.
4. Whether the Machinery Regulation excludes a Wi-Fi home robot.
5. Whether inferring mood from a transcript (words only) is treated like emotion recognition.
6. Every date in section B2, and the US and UK dates.
7. The privacy notice, the data protection impact assessment, the EU representative, and WEEE and packaging registration in the first 2-3 member states.
8. Product liability insurance (brief 05: about USD 5,000-15,000 a year, estimate).
9. The Gulf route: an itemised quote from a local agent.
10. Anthropic's terms for owner mode, the gateway plan and the "Powered by Claude" line, alongside the letter in [ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md).
