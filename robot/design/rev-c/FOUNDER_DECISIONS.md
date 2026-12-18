# Revision C: decisions for the founder

This page replaces `FOUNDER_DECISIONS_REVC.md` and `proposals-mind/FOUNDER_DECISIONS_MIND.md`. It lists every open decision once, with the numbers they have in `spec.json` (`open_decisions`): decisions 1 to 12 from revision B, decisions 13 to 23 from the spec sweep and revision C, decisions 24 to 33 from the brain-side team (their M-1 to M-10), decisions 34 to 37 from the two audits, and decision 38 from the final audit.

- Revision C is the robot's official design: you said yes on 2026-12-18, and it was landed on the official files the same day (`ADOPTION.md`, `landing/LANDING-RECORD.md`). Revision B is history. No robot has been built.
- For every question the safe answer is already written into revision C, so the design stays on its safe answers while you decide.
- Every figure here comes from `spec.json`: this page is written from it by `tools/make_founder_page.py`, and its check rebuilds the page from the spec and compares the two byte for byte. Safety figures come from simulation or the 3D model. Nothing has been tested on a real robot.
- Most important first: (A) safety and parts that are hard to change later, (B) privacy and security in the home, (C) product and business. Inside each group, the earliest deadline first.

## The big one: adopt revision C at all? (decided: yes)

**Decided: yes, on 2026-12-18** (`ADOPTION.md`). The decisions below stay open, each at its safe answer. Revision C fixes revision B's faults (unreachable keel screws, a head that could not nod its full range, overlapping parts, desk edges met side-on not seen) and adds the brain team's safety and privacy rules. Cost: USD 1,376.84 for the prototype parts (budget USD 1,580 for the first robot), design mass 2522 g (hard cap 2750 g), a slower robot (decision 20) and a wider one (decision 21). The automatic checks pass with 5 warnings.

## At a glance

| # | Question | Safe answer for now | Decide by |
|---|---|---|---|
| 19 | Keel screw pattern (a hard limit) | Yes, in revision C | week 3 |
| 26 | How far up may the head look? (M-3) | 29 degrees | week 2 |
| 14 | Neck and head moves in normal use | Allowed inside the envelope, which the spine enforces (head pitch from -28 up to 29). | week 2 |
| 22 | Smaller speaker | 36 mm, with a listening test on head v1 in week 3. | week 3 |
| 13 | Keel connector pin layout | Approve after the check. | week 3 |
| 20 | Driving limits | These limits. The robot then stops 15.4 mm from a desk edge in the worst forward case (rule 15 mm) and 11.9 mm if the depth sensor fails (rule 10 mm). | week 6 |
| 21 | Side edge sensors on small brackets | The brackets. | week 6 |
| 34 | The desk the robot is rated for | Yes | week 7 |
| 35 | Knock switched off until the bill tip is measured | Off until then. | week 7 |
| 36 | Pose change from tall right at an edge | Accept | week 7 |
| 37 | A parked robot at an edge | Accept | week 7 |
| 23 | The week-12 desk-edge film | Yes | week 7 |
| 25 | Stop button that fails safe (M-2) | Yes (normally closed). | before the spine carrier board |
| 38 | What the stop button does to moving wheels | Keep the plain power cut for now | before the spine carrier board |
| 24 | Who may load software on the safety chip (M-1) | Only our signed software, for the spine only | before the production board |
| 27 | May a spoken yes approve a send? (M-4) | No | week 8 |
| 28 | Guests and the house controls (M-5) | Off until you answer the set-up question | week 8 |
| 29 | How long Risha keeps things (M-6) | 90 / 7 / 30 days | week 8 |
| 32 | The camera when nobody is home (M-9) | No | week 10 |
| 31 | Guest memory (M-8) | No | week 10 |
| 30 | The developer switch (M-7) | No switch | week 10 |
| 33 | The set-up page's certificate (M-10) | The robot's own certificate | month 4 |
| 18 | Counsel and trademark budget for weeks 1 to 10 | Not set yet (the earlier page recommended a small fixed budget now). | week 1 |
| 2 | Name | Risha (the name the spec uses), pending the search. | week 1 |
| 9 | Leg-track computing | Not chosen yet. | week 1 |
| 6 | Owner mode at launch | SSH only until the written answer. | week 1 |
| 1 | First public proof | Legs are not mentioned in public until gate GL5 is passed | week 4 |
| 5 | Wade (legs) mass | Not chosen yet | week 6 |
| 16 | Identity memory layout | The proposed layout, not yet approved. | week 6 |
| 15 | Skills at launch | Six (the spec lists six in brain.skills). | week 10 |
| 17 | Security-update reserve | USD 90, as in the spec today (the earlier page recommended USD 180 if pricing allows). | month 4 |
| 3 | Price and founders' batch | USD 1,499, as in the spec today | month 4 |
| 4 | Production battery | Not chosen | month 4 |
| 7 | A gateway at launch | Not chosen. | month 4 |
| 8 | Reachy Mini brain-adapter experiment | Not chosen. | month 4 |
| 10 | First markets and counsel | Not chosen yet (brief 05 advises EU first). | month 4 |
| 11 | Navigation | Not chosen yet. | month 4 |
| 12 | Head revision later | The fixed bill (as built). | month 6 |

## A. Safety, and parts that are hard to change later

### 19. Keel screw pattern (a hard limit)

*Decide by week 3 (before the keel plates are cut in week 4). Owner: founder, with the lead.*

- **Question:** May the two front keel screws move inboard to (+40, +/-8) so that all four screws can be driven from below?
- **Safe answer taken for now:** Yes, in revision C; the budget check keeps a warning until you and the lead approve.
- **Cost:** Approve: the Wade base parts are drilled on the new pattern; the joint relies more on the rear screws and two dowels (stiffness not analysed).
- **Cost:** Refuse: the front screws cannot be reached with a driver; assembly needs a different tool or order.

### 26. How far up may the head look? (M-3)

*Decide by week 2 (neck rig). Owner: founder, with the mechanical owner.*

- **Question:** Keep head look-up at 29 degrees, or go back to 33 degrees where two motors inside the head are only 0.09 mm apart?
- **Safe answer taken for now:** 29 degrees; the knock holds the head at 28 degrees. The motors keep at least 0.61 mm apart.
- **Cost:** 29 degrees: about 4 degrees less look-up; no expression uses more than 15 degrees, so none changes. The look tool's range becomes -28..29.
- **Cost:** 33 degrees: a 0.09 mm gap, likely to rub on the week-2 neck rig. A third way: the mechanical owner moves a motor about 1 mm and the limit can rise again.
- **Cost:** Note: decision 22's smaller speaker alone does not give the full upward range any more; this decision sets it.
- **Cost:** Also for the mechanical owner: the pitch motor's own hard stop at +35 degrees touches the roll motor in the 3D model (0.00 mm gap; 0.44 mm at -30). The robot never commands it, but a push on the head could reach it. Choice: narrow the joint to -30 to 31 degrees, or move a part.

### 14. Neck and head moves in normal use

*Decide by week 2 (the neck rig). Owner: founder.*

- **Question:** Allow neck, head and tail targets in every build inside the envelope the 3D model checked, or keep revision A's development-only rule?
- **Safe answer taken for now:** Allowed inside the envelope, which the spine enforces (head pitch from -28 up to 29).
- **Cost:** Allow: a declared loosening of revision A's rule; the week-2 neck rig confirms the envelope, and on a fail the envelope shrinks.
- **Cost:** Keep revision A's rule: expressions and skills cannot move the neck and head in normal use.

### 22. Smaller speaker

*Decide by week 3 (head v1). Owner: founder, with the audio owner.*

- **Question:** Accept a 36 mm speaker (was 40 mm) so the head has room to nod?
- **Safe answer taken for now:** 36 mm, with a listening test on head v1 in week 3.
- **Cost:** 36 mm: somewhat quieter, less bass (not measured).
- **Cost:** 40 mm: head pitch narrowed to about -20/+22 degrees; seven expressions change.

### 13. Keel connector pin layout

*Decide by week 3 (before the keel plates are cut in week 4). Owner: founder.*

- **Question:** Approve the keel connector's pin layout after a real Micro-Fit 3.0 housing and header are checked against the 3.0 mm pitch?
- **Safe answer taken for now:** Approve after the check.
- **Cost:** One connector sample. Without approval the keel plates cannot be cut in week 4.

### 20. Driving limits

*Decide by week 6 (first glide). Owner: founder.*

- **Question:** Accept 0.15 m/s forward (0.18 with the floor confirmed by the depth camera), 50 degrees a second turning on the spot, arcs at 30, reverse only along the path just driven, and no driving in the tall pose?
- **Safe answer taken for now:** These limits. The robot then stops 15.4 mm from a desk edge in the worst forward case (rule 15 mm) and 11.9 mm if the depth sensor fails (rule 10 mm).
- **Cost:** Accept: a calmer, slower robot. The forward margin is thin: 15.4 mm against 15 mm. A wider sensor beam or a slower sensor breaks the rule (the robot still does not fall).
- **Cost:** Faster: not safe with the assumed sensor beam. The week-7 edge bench may allow faster figures; they are set in the spec and easy to raise.

### 21. Side edge sensors on small brackets

*Decide by week 6 (fenders and sensors are fitted). Owner: founder.*

- **Question:** Accept a robot 204 mm wide over two side-sensor brackets (shell 176 mm), or keep it narrow and miss edges met nearly side-on?
- **Safe answer taken for now:** The brackets.
- **Cost:** Brackets: USD 16 more in the prototype, about 9 g, and they could catch on things.
- **Cost:** No brackets: the simulation shows the robot going over an edge met nearly parallel.

### 34. The desk the robot is rated for

*Decide by week 7 (edge bench). Owner: founder.*

- **Question:** Rate the robot only for desks with a square edge and a top it grips (tyre friction 0.3 or more)?
- **Safe answer taken for now:** Yes; it goes in the user guide.
- **Cost:** Accept: on a 2 mm bevel the forward stop ends 14.26 mm from where the flat top ends (rule 15), and slower driving does not cure it; a very slippery top lets a steady 5 N sideways push slide a parked robot off.
- **Cost:** Widen the rating: a design change (sensor spacing or slower speeds) after the week-7 bench, which adds a 3 mm bevelled or rounded edge.

### 35. Knock switched off until the bill tip is measured

*Decide by week 7 (tip bench). Owner: founder.*

- **Question:** Keep the knock switched off until the week-7 bench measures the bill tip and shows at most 12 N impact and 8 N held force?
- **Safe answer taken for now:** Off until then.
- **Cost:** Keep the gate: the knock may arrive a few weeks after the other moves. In simulation the estimated tip gives 7.74 N held and 8.39 N impact; a tip 3 times stiffer 9.16 N, 10 times stiffer 14.81 N (over the limit). The held force leaves only 0.26 N to spare.
- **Cost:** Ship without the knock: the agent-permission demonstration loses its tap.

### 36. Pose change from tall right at an edge

*Decide by week 7 (edge bench). Owner: founder, with the lead.*

- **Question:** Accept that going from tall to sitting still moves the tail wheel up to 6.04 mm toward an edge behind, even with the wheels held?
- **Safe answer taken for now:** Accept: a robot parked 15 mm from an edge ends 8.94 mm from it on a level desk and 7.84 mm on a desk sloping 6.9 degrees toward the edge, still on the desk; its rear sensors then see the edge.
- **Cost:** Accept: nothing to pay.
- **Cost:** Refuse: the spine must refuse the tall pose near an edge (a new rule and a bench test).

### 37. A parked robot at an edge

*Decide by week 7 (edge bench). Owner: founder, with the lead.*

- **Question:** Accept how a robot that is standing still reacts when an edge sensor trips: it holds its wheels, refuses to drive toward the edge, and moves away by itself only when standing?
- **Safe answer taken for now:** Accept; tested on the week-7 bench (not simulated).
- **Cost:** Accept: sitting or tall it waits for the brain to stand it first; the wheels cannot resist a sideways push (about 5 N for a second on a slippery desk slides it off).
- **Cost:** More: a hardware brake or an escape while seated: new parts or new simulation.

### 23. The week-12 desk-edge film

*Decide by week 7. Owner: founder.*

- **Question:** Film the robot driving up to the edge and stopping, rather than being set down with its nose over the edge?
- **Safe answer taken for now:** Yes: backing off after being set down over an edge stays off until the week-7 bench passes.
- **Cost:** Accept: the film shows the edge stop only.
- **Cost:** Insist on the set-down shot: only after the bench passes.

### 25. Stop button that fails safe (M-2)

*Decide by before the spine carrier board. Owner: founder.*

- **Question:** Move the stop button's sense wire to the normally-closed contact, so a broken wire reads as pressed?
- **Safe answer taken for now:** Yes (normally closed).
- **Cost:** Yes: USD 0 to 2 a robot and up to about 2 g, not yet quoted; the parts list changes only once quoted.
- **Cost:** No: pressing still cuts motor power by wire; only the spine's memory of the press is lost if the wire breaks.

### 38. What the stop button does to moving wheels

*Decide by before the spine carrier board. Owner: founder, with the lead.*

- **Question:** The stop button cuts the wheel motors' power by wire, so the wheels coast and the robot cannot brake. Keep that, or make the button brake first and cut the power a moment later?
- **Safe answer taken for now:** Keep the plain power cut for now; the week-2 motor bench measures how far the robot rolls.
- **Cost:** Keep: the simplest and most trusted kind of stop, but a robot pressed while driving toward a desk edge at 0.18 m/s may roll further than the 18 mm a braked stop needs (not measured, not simulated).
- **Cost:** Brake first: the safety chip brakes at 2 m/s2 and a small timer part cuts the power about 0.2 s later (one part, price not quoted; a bench test).
- **Cost:** Or choose wheel motors whose drives brake by themselves when unpowered (checked on the same bench).

### 24. Who may load software on the safety chip (M-1)

*Decide by before the production board. Owner: founder.*

- **Question:** In the product, may only our signed software run on the spine, or may owners enrol their own key?
- **Safe answer taken for now:** Only our signed software, for the spine only; the owner's promise for the main computer stays as written.
- **Cost:** Our key only: a button inside the shell (about USD 0.10), a signing step, a key burnt into each chip; a lost key means those spines can never be updated; some tinkerers will dislike it.
- **Cost:** Owner keys too: a hacked computer or a careless owner could remove the limits, unless enrolling needs a physical action.

## B. Privacy and security in the home

### 27. May a spoken yes approve a send? (M-4)

*Decide by week 8 (before household trials). Owner: founder.*

- **Question:** When Risha is about to send, share or delete something in your accounts, may a spoken yes approve it?
- **Safe answer taken for now:** No: a 1-second crown hold or the paired phone; unlocking a door or disarming the alarm needs the phone.
- **Cost:** No: no hands-free sending. A spoken yes still counts for things on the robot that can be undone.
- **Cost:** Yes: a television or a visitor could approve an email (in a software test, 'yeah sure' from an unknown voice did).

### 28. Guests and the house controls (M-5)

*Decide by week 8. Owner: founder.*

- **Question:** May guests use lights, heating, music and blinds from the start, or only after you say yes at set-up?
- **Safe answer taken for now:** Off until you answer the set-up question; locks, alarms, garage, gates and cameras are never for guests.
- **Cost:** Off: one more set-up question; demonstration 3 needs it on unless the presenter is the unlocked owner.
- **Cost:** On: any visitor can switch comfort devices from the start.

### 29. How long Risha keeps things (M-6)

*Decide by week 8. Owner: founder.*

- **Question:** Accept journal 90 days, a forgotten note restorable 7 days, audit log 30 days?
- **Safe answer taken for now:** 90 / 7 / 30 days; you can change them on the set-up page, but the undo never goes under 7 days.
- **Cost:** Shorter: Risha cannot recall more than three months back unless you lengthen it; a problem older than a month leaves no audit trail.
- **Cost:** Longer (today's brain keeps 365 / 30 / 90): more of your life stored on the robot.

### 32. The camera when nobody is home (M-9)

*Decide by week 10. Owner: founder.*

- **Question:** In a remote session from your phone, may you use the camera without someone at the robot allowing it?
- **Safe answer taken for now:** No: a person at the robot holds the crown, once per session.
- **Cost:** No: you cannot look in on an empty house; demonstration 4 needs someone at the robot.
- **Cost:** Yes: anyone who got into your Claude account could look into your home.

### 31. Guest memory (M-8)

*Decide by week 10. Owner: founder.*

- **Question:** Should guests keep notes that Risha remembers and reads back to them?
- **Safe answer taken for now:** No: a guest may leave a message for a named person and say 'forget me', nothing else.
- **Cost:** No: Risha does not remember a visitor's preferences unless you tell it while unlocked.
- **Cost:** Yes: names are not checked, so anyone saying 'I'm Omar' could hear Omar's notes.

### 30. The developer switch (M-7)

*Decide by week 10. Owner: founder.*

- **Question:** Should everyday mode keep a developer switch that gives Claude a shell on the robot?
- **Safe answer taken for now:** No switch; developers use owner mode under their own login.
- **Cost:** No: an owner with only an API key gets no shell through Risha (SSH still works).
- **Cost:** Bring it back: about a week of work as a separate user without the API key; with the old switch one approved command could print the key.

### 33. The set-up page's certificate (M-10)

*Decide by month 4. Owner: founder.*

- **Question:** How does a phone know it talks to your Risha: a certificate the robot makes itself, or one under our own internet domain?
- **Safe answer taken for now:** The robot's own certificate; you compare a short code on the phone with the one on Risha's eye.
- **Cost:** Robot's own: a browser warning at pairing on each phone (later browser behaviour not tried).
- **Cost:** Our domain: no warning, but the robot needs our server, against 'works if we disappear'.

## C. Product and business

### 18. Counsel and trademark budget for weeks 1 to 10

*Decide by week 1. Owner: founder.*

- **Question:** Set the legal budget for the name check (week 1) and the design-rights review (week 10)?
- **Safe answer taken for now:** Not set yet (the earlier page recommended a small fixed budget now).
- **Cost:** Money for counsel; without it the name check cannot start.

### 2. Name

*Decide by week 1 (before anything is printed). Owner: founder.*

- **Question:** Confirm Risha (or Wanis, Sila, Taj, Labib) and commission the trademark search?
- **Safe answer taken for now:** Risha (the name the spec uses), pending the search.
- **Cost:** A search fee; a late change reprints everything.

### 9. Leg-track computing

*Decide by week 1 (simulation starts in week 2). Owner: founder.*

- **Question:** Rent GPU time or buy one workstation?
- **Safe answer taken for now:** Not chosen yet.
- **Cost:** Rent: about USD 150 (estimate).
- **Cost:** Buy: one workstation, more up front.

### 6. Owner mode at launch

*Decide by week 1. Owner: founder.*

- **Question:** Accept SSH-only sign-in for developers until Anthropic answers in writing, and who sends the written question?
- **Safe answer taken for now:** SSH only until the written answer.
- **Cost:** No sign-in screen of our own; developers need SSH.

### 1. First public proof

*Decide by week 4 (before the film is planned). Owner: founder.*

- **Question:** Is a week-12 film of the duck gliding, docking and talking, with legs shown walking only in simulation and on the rig, acceptable as the first public proof?
- **Safe answer taken for now:** Legs are not mentioned in public until gate GL5 is passed; the leg segment stays internal.
- **Cost:** Accept: the film is mostly the wheeled duck.
- **Cost:** Physical walking first: the base changes, and the chance of a walking demo at week 12 is about one in three.

### 5. Wade (legs) mass

*Decide by week 6 (before leg hardware is built). Owner: founder.*

- **Question:** Accept a 2.64 kg walking duck with six STS3250 servos, or fund a lighter design?
- **Safe answer taken for now:** Not chosen yet; the spec carries 2.64 kg.
- **Cost:** Accept: about USD 660-880 of servos in the prototype; 140 g over the brief's guidance.
- **Cost:** Lighter: audio in the chest and a Compute Module, before leg hardware is built.

### 16. Identity memory layout

*Decide by week 6 (the identity chip is fitted). Owner: founder.*

- **Question:** Approve the byte layout of the identity chip in the keel interface and fix the pack and calibration record format from byte 20?
- **Safe answer taken for now:** The proposed layout, not yet approved.
- **Cost:** Approve: layout fixed for every duck and base.

### 15. Skills at launch

*Decide by week 10 (before the robot lives in the founder's home). Owner: founder.*

- **Question:** Launch with the six skills in the spec, or twelve with the persona set?
- **Safe answer taken for now:** Six (the spec lists six in brain.skills).
- **Cost:** Six: fewer things to make reliable.
- **Cost:** Twelve: more to test before week 10.

### 17. Security-update reserve

*Decide by month 4 (before launch pricing). Owner: founder.*

- **Question:** Keep USD 90 a unit for security updates, or raise it to USD 180?
- **Safe answer taken for now:** USD 90, as in the spec today (the earlier page recommended USD 180 if pricing allows).
- **Cost:** USD 90: the low end of the brief.
- **Cost:** USD 180: contribution falls by USD 90 a unit.

### 3. Price and founders' batch

*Decide by month 4 (before founders' batch pre-orders). Owner: founder.*

- **Question:** USD 1,499, USD 1,399, or wait until materials are about USD 500; batch of 200-300?
- **Safe answer taken for now:** USD 1,499, as in the spec today; not yet decided.
- **Cost:** USD 1,499: 2.61 times materials.
- **Cost:** USD 1,399: 2.43 times, under the 2.5 floor.

### 4. Production battery

*Decide by month 4. Owner: founder.*

- **Question:** Our own 3S cartridge from a pack maker, or a certified catalogue smart pack?
- **Safe answer taken for now:** Not chosen; both stay open.
- **Cost:** Own cartridge: about USD 11,000-17,000 of pack testing (unverified).
- **Cost:** Catalogue pack: the battery bay is redesigned around it.

### 7. A gateway at launch

*Decide by month 4 (before launch pricing). Owner: founder.*

- **Question:** Run a gateway at all? It is needed for the USD 5 starter allowance and the USD 19 optional plan.
- **Safe answer taken for now:** Not chosen.
- **Cost:** Yes: the only recurring cost we would carry (not yet quoted).
- **Cost:** No: no starter allowance and no optional plan.

### 8. Reachy Mini brain-adapter experiment

*Decide by month 4. Owner: founder.*

- **Question:** Run it in month 4 to measure retention before tooling?
- **Safe answer taken for now:** Not chosen.
- **Cost:** An experiment's time in month 4.

### 10. First markets and counsel

*Decide by month 4. Owner: founder.*

- **Question:** EU first, as brief 05 advises, or a US developer batch first?
- **Safe answer taken for now:** Not chosen yet (brief 05 advises EU first).
- **Cost:** Counsel budget for the chosen market.

### 11. Navigation

*Decide by month 4. Owner: founder.*

- **Question:** Fund room-to-room navigation, or sell the first batch as a one-surface robot?
- **Safe answer taken for now:** Not chosen yet.
- **Cost:** Navigation: a costed plan in month 4.
- **Cost:** One surface: the first batch is sold for one desk or table.

### 12. Head revision later

*Decide by month 6 (after barge-in is proven). Owner: founder.*

- **Question:** Keep the fixed bill for good, or plan a moving bill?
- **Safe answer taken for now:** The fixed bill (as built).
- **Cost:** Moving bill: a later head revision.

## Engineering approvals (for the lead, not the founder)

- **E-1. Depth-sensor check basis.** The budget check measures the depth sensor's front face against the chest window (before: its centre against the widest point). Measured the old way it would fail, so it can be read as a loosening. The lead looks at the CAD cross-section and signs it.
- **E-2. Bow sensors keep their place.** The front edge sensors stay where every simulation put them; the fender gets a small window. Moving them would mean running the edge simulations again.

## Good to know (no decision needed)

- **Brain lost.** If the main computer stops answering, the robot stops and sits with motors off within 1400 ms of the last message (promise: 1500 ms); if the safety chip's own ticks run uneven, as its timing rule allows, up to 1418 ms (arithmetic). The worst case revision C allows took 1288 ms in simulation. It relies on the safety chip refusing to drive in the tall pose, which the firmware does not do yet.
- **Seeing an edge to braking** takes at most 55 ms, the worst the safety chip's timing rule allows (one slow tick of at most 10 ms); the edge margins were simulated with 60 ms.
- **Slow pace** is now fixed: slow = half the level forward cap, 0.075 m/s, fixed for the whole move and never raised by floor confirmation.
- **Slope mode** starts on the first tilt reading of 2 degrees or more: 0.12 m/s, gentler braking (1.8 m/s2).
- **A hip that sticks** while sitting: the motors switch off at the latest about 0.8 s after the hip should have arrived.
- **Pairing a phone:** after the first phone, a new phone must be approved on a phone already paired; clearing all pairings at the robot is a factory reset that erases all data first.

