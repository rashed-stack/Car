# Safety and compliance

**What this means for you.**
- Safety does not depend on Claude, Linux or the network. A separate small safety controller (the "spine") holds every motion limit. No software command can change them, and a hardware stop button cuts motor power with no software in the path.
- The safe state is **sitting**. On any fault the robot stops and sits.
- **Revision C** is the design these pages describe. It answers the places where revision B broke its own rules: the robot drives at **0.15 m/s** on its edge sensors alone and at 0.18 m/s only while the depth sensor confirms the floor ahead; it **never drives in the tall pose**; it **reverses only by retracing** the path it has just driven forward (at most 200 mm); it has **six edge sensors** (was four), which makes it 204 mm wide over the side sensor pods.
- **Desk rating.** The edge figures hold for a desk with a square edge and a surface that is not slippery (tyre friction 0.3 or more). Rounded edges and very slick tops are outside the rating until the week-7 edge bench says otherwise.
- **The knock stays switched off** until a week-7 bench test measures the bill tip. The model says it is gentle enough (7.74 N held and 8.39 N at impact in the model, limits 8 and 12), but a tip much stiffer than estimated would break the impact limit.
- Two timing promises: **edge to brake in at most 55 ms**, and **brain lost to seated in at most 1,400 ms** (the deadline is 1,500 ms).
- **The stop button cuts power; it does not brake.** A moving robot coasts to a stop. Whether that is acceptable is open decision 38; the week-2 motor bench measures how far it rolls.
- In the physics model 1 of the 159 safety rows in the simulation disagree: the shelf back-off (8.6 mm against a 10 mm rule). That back-off is switched off by default. **All of this is simulation only**; section A7 lists what the bench must confirm.
- Money and choices: parts for one robot cost USD 1,376.84, inside the USD 1,580 first-unit budget. 38 founder decisions are open, each with a decide-by week ([FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)); the safe answer to each is already built in.
- Selling it legally in the US, EU and UK is estimated at **USD 50,000-110,000 and 3-4 months** of certification (brief 05, estimate). The EU is the hardest market and several of its rules start around our launch window.
- The biggest legal risk is being classed as a **toy**. That would add toy testing, child-privacy law and a stricter cyber class. The defence is to be an adult product in fact: adult account, adult price, adult marketing.
- Every legal date below comes from research brief 05, which could not open most legal texts. **Every date must be confirmed with counsel.** This is not legal advice.

Sources: [spec.json](../design/spec.json) `safety_limits`, `stability`, `contact_forces_N`, `power`, `keel_interface`; [MASTER_SPEC.md](../design/MASTER_SPEC.md) sections 6.7, 6.8, 7.6, 10.3, 13; brief [05](../research/05-regulatory-and-manufacturing.md); brief [04](../research/04-claude-integration.md) section 7; simulation [SIM_REPORT.md](../sim/SIM_REPORT.md).

## Part A. The safety concept

### A1. Three layers, and only the last one is trusted

| Layer | What it does | Trusted for safety? |
|---|---|---|
| Claude (the brain) | Decides what to do; calls body tools such as `go_to` or `look` | No |
| A policy hook on the robot computer | Checks each tool call and asks for spoken confirmation for risky ones | No. Brief 04: a hook is a policy gate, not a safety system |
| The spine (RP2350 safety controller) | Enforces joint range, the neck and head safe range, speed, torque, temperature, wheel speed, braking, cliff, tilt, slope, knock, pick-up, heartbeat and battery limits. Limits are compiled per body type and no tool can change them | **Yes** |
| Hardware | Stop button opens the motor enable line and both core servo power rails; no firmware in the path | **Yes** |

Anthropic's Usage Policy names mobile robots. It asks for a human able to stop the robot, a safe state when the connection is lost, and limits "enforced by the equipment or a controller independent of model output" (brief 04). Whether a small home robot falls under the policy's exclusion for household devices is our reading, not confirmed by Anthropic (unverified). The design meets the high-risk requirements anyway.

### A2. The limits (spec `safety_limits`, revision C)

Rows marked **C** are new or changed in revision C. Every earlier rule is kept or made stricter.

| Limit | Value |
|---|---|
| Joint range | Joint table less 2 degrees, clamped: head pitch -30 to +35 and head roll -20 to +20 degrees; neck base -50 to +75 and neck elbow -45 to +90; hips -14 to +35. In the revision C 3D model head pitch is free over its whole range, -30 to 35 degrees |
| Neck and head safe range (**C**: narrowed) | Every neck or head position Claude asks for in normal use must lie inside a range the CAD found free of collisions: neck base -46 to 73, neck elbow 10 to 60, the two together at most 106; head turn up to 148 each way, head roll up to 18; head pitch from -28 up to a limit that falls as the head turns or rolls (29 at centre). Anything else is refused (OUT_OF_ENVELOPE). Tuck, preen and knock lie outside it and run only as fixed sequences the spine owns. Direct hip positions still need the development jumper |
| Joint speed | Neck N1, N2: 150 deg/s. Head yaw H1: 300. Head pitch and roll H2, H3: 240. Tail T1: 400. Hips 60 deg/s. Sit, stand and tall move the hips at 29.5 deg/s (0.8 s each way); safety sits at 45 deg/s, even when the servos are hot |
| Wheel hold (**C**) | During every hip move the spine holds each drive wheel still in the world, so a pose change does not roll the robot along the desk |
| Torque | Neck servos 50% of stall. Hips 60% standing, 25% retracting. Head and tail servos 0.6 A. Limp 100 ms after a stall. Neck clutch releases at 1.6 N-m |
| Servo temperature | Slow at 55 C (speed caps halved), sit at 62 C, cut at 68 C; 3 C before a step clears. Hub-motor temperature read if the motor reports it; until gate G0 sets limits, the 1.0 m travel cap and the 20 s idle rule bound wheel duty |
| Wheels (**C**) | 0.15 m/s on the cliff sensors alone; up to 0.18 m/s only while the depth sensor confirms 300 mm of floor. Turning on the spot 50 deg/s. Arcs at 30 deg/s, with the faster wheel at the forward cap. Acceleration 0.6 m/s2; at most 1.0 m per command. **The wheels move only in the standing pose**: in tall the spine refuses wheel commands |
| Reversing (**C**) | Only by retracing: back along the straight path just driven forward, by at most the distance driven and at most 200 mm, at 0.05 m/s, heading held within 3 degrees, no reversing arcs. Any other reverse is refused (REVERSE_NOT_RETRACE) |
| Slope mode (**C**) | From the first reading of 2 degrees of slope: forward cap 0.12 m/s, spins capped at 30 deg/s, no floor-confirmed boost, every brake capped at 1.8 m/s2; the level caps return below 1.5 degrees for 0.5 s |
| Floor confirmation | The higher speed needs the last two depth-sensor frames, each under 100 ms old, to show flat floor (every zone within 10 mm or 3% of the expected range) at least 300 mm ahead of the wheels, and the two zones nearest the bow must agree with the bow cliff sensors within 10 mm. If confirmation is lost the robot brakes to 0.15 m/s at the full brake rate |
| Brake | 2.0 m/s2 on every path (1.8 in slope mode), whatever the fitted motor could do. Emergency stops (cliff, tilt, slope, brain lost) brake at once; planned stops ramp the brake up over 0.2 s. No new neck gesture starts during an emergency stop. The stop button is not a braked stop (row "Stop button") |
| Command expiry | Spine frame 250 ms; motion lease 2 s |
| Cliff (**C**: six sensors) | Any of six sensors (two at the bow, two at the stern, one on each side) reads more than 20 mm beyond the floor expected for the pose, or no floor, on two readings 10 ms apart: brake, back off up to 20 mm (standing only, inside the retrace allowance), sit with the wheels held. A sensor whose reading goes stale counts as no floor. The spec's worst case from edge to brake is 55 ms; every edge margin was simulated at 60 ms. Required gap between wheel centre and edge after the stop: at least 15 mm forward, 10 mm reversing, 10 mm if the depth sensor fails |
| Desk rating (**C**) | Square desk edge and tyre friction 0.3 or more. Rounded or chamfered edges and slicker tops are outside the rating until the week-7 edge bench shows otherwise |
| Slope | Floor slope above 7 degrees for 0.5 s: stop, sit, and refuse to travel or stand until it is under 6 degrees. The day-one rating stays 5 degrees |
| Knock (**C**) | Held force at most 8 N; impact at most 12 N. The last 25 mm at the neck base's 10 deg/s or less (bill tip at most 0.025 m/s), with the neck base torque-capped at 0.40 N-m all the way down; press at most 3 degrees past first contact; at most 5 taps. Soft silicone cap on the bill tip. Refused unless the depth sensor confirms a surface at least 150 mm ahead of the bow, within 10 mm of the knock's reach. **Disabled until the week-7 bench** measures the bill tip and the re-run model shows both limits held |
| Tilt | More than 15 degrees off the commanded attitude for 100 ms: stop and sit |
| Picked up | Acceleration under 0.5 g for 60 ms, both hip loads reversed for 60 ms (wheels hanging), or a grip touched: wheels off, neck soft (15% of stall), hips hold; released after 1 s with no cause |
| Hand on back | Sit |
| Brain heartbeat lost for 100 ms | Stop wheels, sit within 1.5 s, neck to rest, eyes keep idling. **C:** budget 1,300 ms after the 100 ms of silence (brake from the highest wheel speed 100 ms, tall to sit at 45 deg/s 958 ms, motors off 200 ms, loop-tick allowance 42 ms), so brain lost to seated in at most 1,400 ms against the deadline 1,500 ms. The brain sends 20 heartbeats a second |
| Battery | Below 15%: sit and dock only (clears at 20% or on the pad). Sit under load at 10.2 V; rails off at 9.6 V; pack protection at 9.0 V; each reading must persist 1 s |
| Unknown body | Identity not recognised or checksum (CRC-32) bad: motors stay disabled; the duck works as a seated talker. The legs (Wade) are recognised but never driven until their own controller protocol exists |
| Stop button (**C** states the coasting) | Opens the motor enable line and both core servo rails with no firmware in the path. A second contact tells the spine it was pressed; motion does not come back when it is released, only after a fault-clear command. With the motor power cut, the hub motors give no braking: a moving robot coasts to a stop, and neither the brake nor the cliff reflex can act (open decision 38) |
| Hatch | The robot sits before the pack can be withdrawn; hold-up capacitors cover one sit |
| Idle | Sit after 20 s without hip or wheel motion (head-only motion does not count) |
| Firmware update | Prototype: only with the controller's own boot button, inside the shell; the robot computer cannot put it into update mode. Production: signed images |

### A3. Safe state: sitting

Sitting is the home and safe state. Sitting, the robot rests on its pads and tail wheel. Revision C figures: side-tip angle 21.7 degrees sitting (the tail wheel on its worst roller row; the CAD gives 21.6-21.7 degrees), 24.7 standing and 22.0 tall, all above the 20 degree rule. A fall from a 0.75 m desk would release 18.6 J, which is why the edge rules exist.

### A4. Stop button

A 14 mm saffron button on the back, ahead of the tail root. Pressing it opens MOTOR_ENABLE (the line that powers every undercarriage actuator) and both core servo rails: the 5 V small-servo rail and the pack-voltage neck-servo rail. No firmware is in that path. A sensed second contact means releasing the button does not restart motion. **What the wheels do:** with the motor power cut the hub motors give no designed braking, so a moving robot coasts to a stop on rolling drag; the brake and the cliff reflex cannot act. The coasting distance has not been measured; the week-2 hub-motor bench (gate G0) measures it from 0.15 and 0.18 m/s. Whether a coasting stop is acceptable, or the button should brake first, is open decision 38 in [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md).

### A5. Contact forces (spec `contact_forces_N`)

| Where | Limit | Force (spec) |
|---|---|---|
| Bill tip during a knock | Neck base torque-capped at 0.40 N-m for the whole descent and the press; impact limited by the slow last 25 mm and the silicone cap | 8 N held, 12 N at impact |
| Neck elbow, 50% cap, inside sleeve and foam | 1.32 N-m | 25 N |
| Neck at clutch release | 1.6 N-m | 14 N |
| Wheel retracting into its arch, 25% cap | 0.73 N-m at 12 V | 15 N |
| Finger under a front pad while sitting | Weight on one pad | 10 N |
| Head or tail servo at 0.6 A | About 0.2 N-m | 4 N |

Borrowed reference (brief 05): the adult hand limit in ISO/TS 15066 is 140 N quasi-static; there is no child data, so aim far lower.

**Why the knock has two limits.** A torque cap limits how hard the bill presses once it is on the desk. It does not limit the bump when the head arrives, because the head and the servo's spinning rotor carry momentum. Revision A's knock (neck at full speed) peaked at 32.3 N in the model. Revision C starts the slow approach 25 mm above the surface the depth sensor reports and caps the neck torque all the way down, so a surface up to 10 mm higher than estimated is met at the slow speed.

### A6. Revision C limits and their evidence (simulation only)

Every figure here comes from the physics model of the robot ([sim/SIM_REPORT.md](../sim/SIM_REPORT.md), run against revision C) or from the design arithmetic. **None of it has been tested on hardware.** The model uses estimated servo, motor, contact and sensor behaviour. Edge figures are the closest any wheel centre came to the edge during the stop, worst over design and hard-cap mass, tyre friction 0.3 to 0.8, a 60 ms edge-to-brake time, a thin ray and a 25 degree sensor cone. 1 of the 159 safety rows in the simulation disagree.

| Limit | What the model showed | Margin against the rule |
|---|---|---|
| 0.15 m/s, cliff sensors only | Forward at the cliff-only cap, every approach angle from square to almost parallel: closest 15.53 mm (the spec states 15.4 mm) | Rule 15 mm: met |
| 0.18 m/s with floor confirmed | With the depth rule working and braking to 0.15 m/s: 16.2 mm (spec) | Rule 15 mm: met |
| 0.18 m/s, depth sensor wrongly confirms floor | Closest 12.16 mm at the worst approach angle (the spec states 11.9 mm) | Rule 10 mm: met |
| Reversing by retracing | Retracing the path just driven, every heading: closest 17.5 mm | Rule 10 mm: met |
| Unrestricted reversing (refused by the rules) | For information: unrestricted reversing would leave 6.1 mm, which is why the spine refuses it | Not allowed |
| Arcs at 30 deg/s | Arcs with the faster wheel at the cap, left and right: closest 17.9 mm | Rule 15 mm: met |
| Turning on the spot at 50 deg/s | Turning on the spot at every approach angle of the tail: closest 15.2 mm. On a 7 degree slope, where slope mode slows the spin, 13.0 mm (spec) | Rule 10 mm: met |
| Slopes up to the stop-and-sit slope | Forward on slopes in every direction: worst 16.1 mm (spec). Slope rising under the robot: closest 16.66 mm (at the level cap, slope mode on the first reading), no fall in 672 runs | Rule 15 mm: met |
| Shelf back-off with no retrace allowance | Shelf back-off with no allowance (a bench-gated feature, off by default): 8.6 mm | **Rule 10 mm broken** (finding C-22). The only safety row that disagrees; stays off |
| Pose changes near an edge | With the wheel hold, a nearest wheel 15 mm from an edge and the hips moving: tall to sit at 45 deg/s ends 8.94 mm from the edge on a level desk and 7.84 mm on a 6.9 degree slope towards it (spec) | Information; tall is never a driving pose |
| Brake margin, brake applied all at once | On level ground the tail lifts at 4.95 m/s2 standing: margin 2.48 against the 2.0 m/s2 brake. With slope mode's 1.8 m/s2 cap the margin is 2.14 facing down a 7 degree slope | Rule (at least 2.0): met |
| Slope rule 7 degrees | Held on a slope with the wheels braked, the model slides at 14 / 12 / 9.25 degrees at floor friction 0.5 / 0.4 / 0.3 | First slide over the rule: a ratio of 2.00 at friction 0.5 and 1.32 at 0.3. Floor friction has not been measured |
| Knock | 7.74 N held and 8.39 N at impact in the model, nominal tip and both contact variants; worst sensitivity case (tip 3 times stiffer, or light damping) 8.13 N in the model. With the surface up to 10 mm off: 7.74 N on impact if the surface is up to 10 mm off, and the held force is 7.73 N if the surface is up to 10 mm off. A tip 10 times stiffer than estimated with the surface 10 mm off peaks at 14.81 N (spec) | Limits 8 N held, 12 N impact: met in the model; **stays disabled until the week-7 bench** measures the tip |
| Safety sit from tall | 0.96 s; the firmware's own host simulation, tall and parked: brain lost to seated 1,270 ms in simulation (worst over loop timings 1,288 ms, spec) | Deadline 1.5 s |
| Neck and head safe range | **Free in the revision C CAD.** 0 of 8,631 positions blocked; 15 of 15 named poses free; head sweep 350 of 350 | A sample, not a proof |

### A6b. What revision C fixed, and what is still open

Revision B broke its own rules in the model in seven places. In plain words, here is what revision C did about each, with the evidence in section A6:

1. **Reversing near a desk edge.** Free reversing is gone: the robot only retraces a path it has just driven (closest 17.5 mm, rule 10), and never drives in the tall pose.
2. **A knock on a higher surface.** The slow approach now starts 25 mm out with the torque cap on, so a surface 10 mm off is met slowly. The knock stays off until the week-7 bench measures the real bill tip.
3. **A slippery desk sloping towards an edge.** Slope mode slows the robot from 2 degrees, and desks slicker than friction 0.3 are outside the rating.
4. **Braking on a slope.** Slope mode caps the brake at 1.8 m/s2, keeping the margin above 2 down to the stop-and-sit slope.
5. **Slope figures.** The spec now quotes the held-slope figures the model measures.
6. **Head pitch range.** The neck and head safe range was narrowed and the head redrawn; the CAD finds the whole range free.
7. **Keel screws.** The CAD now finds all four keel screws reachable with a driver.

Still open: the shelf back-off with no retrace allowance (8.6 mm against 10, finding C-22) stays switched off; the stop button coasts (decision 38); and every figure above is from the model, not hardware. The week-7 edge programme and the week-9 force plate test them on the real robot.

### A7. Assumptions a bench test must confirm

The limits above are only as good as these assumptions. Each has a named bench test in [BUILD_GUIDE.md](BUILD_GUIDE.md), section 6.

1. **Cliff-sensor timing.** Readings every 10 ms, 5 ms latency, two readings to confirm, up to 10 ms of loop lateness, 20 ms for the spine to react: at most 55 ms from edge to brake, assumed for a VL6180X-class sensor. On an even 5 ms loop it is 45 ms. The margins were simulated at 60 ms; if the bench measures more, the caps are re-derived before the robot drives near an edge. Week-7 edge programme.
2. **Cliff-sensor beam.** Assumed a 25 degree cone that keeps reading the desk while any part of its spot is on it. The week-7 bench drives each sensor slowly over a square edge and records where it first reports the drop.
3. **Depth-sensor model.** An 8 x 8 zone sensor at 15 Hz, modelled as 8 x 4 rays, field of view 45 x 45 degrees (from memory, unverified). Floor confirmation and the knock surface rule depend on it. Week 7.
4. **Hub-motor figures.** Torque, speed, braking behaviour, low-voltage running, noise and the coast-down after the stop button are from memory or listings. Gate G0 in weeks 1-2.
5. **Servo behaviour.** Speed, torque and rotor inertia of the neck and head servos set the knock impact (effective mass at the bill tip about 2 kg in the model, unverified). Force plate in the week-9 safety week.
6. **Bill-tip stiffness and the silicone cap.** Estimated, not measured. The week-7 bench measures it; the knock stays off until the re-run model holds both limits.
7. **Floor friction and desk edges.** The edge figures assume friction 0.3 or more and a square edge. Measure real desks with the tilt test at gate G1; the week-7 bench adds a 3 mm chamfered edge.
8. **Neck and head safe range.** Sampled in the CAD every 10 degrees (neck base) and 5 degrees (neck elbow); a thin collision between samples is possible. The week-2 neck rig drives the real neck to the edges of the range.
9. **The yaw stop.** The model's turn and stop on the spot use an estimated ramp and contact model. Week-7 turning-at-the-edge runs.
10. **Keel connector pitch.** 3.0 mm from memory; check a real housing before the keel plates are cut (decision 13 in [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)).
11. **Brain heartbeat timing.** 20 heartbeats a second from the robot computer; measured at gate M1.
12. **Control-loop timing.** The 55 ms and 1,400 ms figures allow a loop tick of up to 7 ms; one hour of driving at a 7 ms loop with every bus running must give no stop from a stale sensor reading.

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

### A10. Hazards with borrowed limits (brief 05, section 4)

No consumer standard covers a small companion robot, so brief 05 borrows limits from neighbouring standards. The PRD promises "toy-grade pinch, small-part and battery-door rules". Sections A2 to A8 cover motion, force and the battery's electrical limits; this table covers the rest. **Every row needs counsel** to confirm which standard and which figure apply. None has been measured on the robot yet.

| Hazard | Borrowed limit (brief 05) | Design response (spec) | Week-9 test | Status |
|---|---|---|---|---|
| Finger crush in a gap that closes (hips, wheel arches, neck, crest lever, tail root) | ISO 13854: keep gaps above 25 mm, or closed. EN 71-1 hinge rule: a gap that admits 5 mm must also admit 12 mm | The knit sleeve with foam spacer covers the neck elbow and closes its pinch gaps. Retracting wheel force 15 N; finger under a sitting pad 10 N (section A5). The other gaps have not been checked against the 5 mm / 12 mm rule in the CAD | Probe every moving gap with 5 mm and 12 mm rods over its full range, in every pose | Open; needs counsel |
| Small parts, cords and sharp edges | EN 71-1 / ASTM F963: no detachable part that fits the small-parts cylinder; radiused edges | No coin cells anywhere. Parts a hand could remove (eye domes, silicone bill cap, felt pads, grip inserts) are not yet rated for pull-off. Edges of the printed shells are not yet specified | Small-parts cylinder on every part that comes off by hand; pull and twist each one (force to be set with counsel); run a finger over every shell edge | Open; needs counsel |
| Touch temperature of the shell | IEC 62368-1 touch-temperature classes, about 48 C for held plastic (brief 05, unverified) | The servo limits (slow at 55 C, sit at 62 C, cut at 68 C) are internal case temperatures, above 48 C. The spec sets no limit for the outside of the shell. The lifting grips are on the fixed wing strakes, away from the servos, but this has not been measured | Thermocouples on the grips, back, head and underside after the hottest run the limits allow; record the highest shell temperature | Open: no shell limit in the spec; needs counsel |
| Battery abuse | IEC 62133-2 abuse tests | Tool-opened hatch (coin turn), rigid pack shell, charging only between 0 and 45 C, a fuse toward the core, dead pad contacts until the identity check (section A8). The production pack comes certified; the hand-built prototype pack is never charged unattended (the home-soak charging question in [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)) | Hatch, fuse and pad faults in week 9; the abuse tests themselves are the pack maker's | Production: pack maker; prototype: needs counsel |

Not in brief 05 and not yet assessed: pets, light emitters (the depth sensor's infrared emitter class) and magnets (the pad magnet). Add them to the risk-assessment file with counsel.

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

One radio: the computer's own Wi-Fi, used exactly as its grant describes. Whether that module holds a modular approval is from memory and unverified. No Bluetooth (brief 05: every product that ships with Bluetooth enabled must be qualified and listed, USD 2,760-11,040, unverified). Prototype only: the two ESP32-S3 eye boards contain radios, but their firmware is built without the Wi-Fi and Bluetooth libraries and the build fails if radio code appears in the image; the production eye driver has no radio at all (revision C, Q29). Run a one-day pre-compliance emissions scan (USD 1,000-2,000, estimate) at each prototype stage.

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
