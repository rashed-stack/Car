# Founder decisions

**What this means for you.**
- The design is now **revision C**. Adopting it was the big decision, and it is made: you said yes on 2026-12-18, and revision C was landed on the official files the same day. Revision B is history. These documents describe revision C. No robot has been built.
- **38 decisions are open.** Each has a safe answer, and **every safe answer is already built into the design**. If you decide nothing, the robot is still safe; the safe answer simply stays.
- The earliest dates: week 1 (the name, the counsel budget, owner mode, leg-track computing), week 2 (how far up the head may look, neck moves in normal use), week 3 (keel screws, speaker, keel connector).
- The driving limits (decision 20) are already in force: top speed 0.18 m/s only where the floor ahead is confirmed, 0.15 m/s otherwise, no driving in the tall pose, and reversing only back along the path just driven. Turning on the spot at 50 deg/s, arcs at 30 deg/s.
- Two decisions are about the stop button (25 and 38). Today the button cuts the wheel motors' power and the wheels coast; they are not braked. Decide before the spine carrier board is made.
- The knock (the bill tapping the desk) stays switched off until the week-7 bench measures the bill tip (decision 35).
- Cost of revision C: prototype parts USD 1,376.84, budget USD 1,580 for the first robot; design mass 2,522 g.

Sources: the decisions, their safe answers and decide-by dates are those of [design/rev-c/FOUNDER_DECISIONS.md](../design/rev-c/FOUNDER_DECISIONS.md), which is written from [spec.json](../design/spec.json) `open_decisions`; `check_docs.py` checks this page against both, decision by decision. The detail kept for decisions 1-12 comes from the earlier version of this page, with research briefs [01](../research/01-market-and-competitors.md), [02](../research/02-duck-bipeds-and-locomotion.md), [04](../research/04-claude-integration.md), [05](../research/05-regulatory-and-manufacturing.md), [06](../research/06-actuator-and-price-spot-check.md). The numbers are the spec's: earlier versions of this page used their own numbers for decisions 13 to 20, and the last section maps them. Money figures are estimates unless a source says otherwise. Nothing here has been tested on hardware.

## Revision C is adopted

You said yes on 2026-12-18 ([design/rev-c/ADOPTION.md](../design/rev-c/ADOPTION.md)), and revision C was landed on the official files the same day ([design/rev-c/landing/LANDING-RECORD.md](../design/rev-c/landing/LANDING-RECORD.md)). Revision B is now history.

Revision C fixed what revision B broke in the model: reversing near a desk edge, edges met side-on, a knock on a higher surface, braking facing down a slope, the head pitch range, the front keel screws and the microphone board. It added the brain team's safety and privacy rules. Its cost: USD 1,376.84 for the prototype parts (budget USD 1,580 for the first robot), design mass 2,522 g (hard cap 2,750 g), a slower robot (decision 20) and a wider one, 204 mm wide over the side sensor brackets (decision 21). The automatic checks pass with 5 warnings. One rule is still broken in the model, by a move that stays switched off until the week-7 bench: the back-off on a shelf with no room to retrace (C-22, [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) A6b).


## At a glance

| # | Question | Safe answer (already built) | Decide by |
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
- **Safe answer (already built):** Yes, in revision C; the budget check keeps a warning until you and the lead approve.
- **Cost:** Approve: the Wade base parts are drilled on the new pattern; the joint relies more on the rear screws and two dowels (stiffness not analysed).
- **Cost:** Refuse: the front screws cannot be reached with a driver; assembly needs a different tool or order.
- **If nobody decides by then:** the safe answer above stays in force.

### 26. How far up may the head look? (M-3)

*Decide by week 2 (neck rig). Owner: founder, with the mechanical owner.*

- **Question:** Keep head look-up at 29 degrees, or go back to 33 degrees where two motors inside the head are only 0.09 mm apart?
- **Safe answer (already built):** 29 degrees; the knock holds the head at 28 degrees. The motors keep at least 0.61 mm apart.
- **Cost:** 29 degrees: about 4 degrees less look-up; no expression uses more than 15 degrees, so none changes. The look tool's range becomes -28..29.
- **Cost:** 33 degrees: a 0.09 mm gap, likely to rub on the week-2 neck rig. A third way: the mechanical owner moves a motor about 1 mm and the limit can rise again.
- **Cost:** Note: decision 22's smaller speaker alone does not give the full upward range any more; this decision sets it.
- **Cost:** Also for the mechanical owner: the pitch motor's own hard stop at +35 degrees touches the roll motor in the 3D model (0.00 mm gap; 0.44 mm at -30). The robot never commands it, but a push on the head could reach it. Choice: narrow the joint to -30 to 31 degrees, or move a part.
- **If nobody decides by then:** the safe answer above stays in force.

### 14. Neck and head moves in normal use

*Decide by week 2 (the neck rig). Owner: founder.*

- **Question:** Allow neck, head and tail targets in every build inside the envelope the 3D model checked, or keep revision A's development-only rule?
- **Safe answer (already built):** Allowed inside the envelope, which the spine enforces (head pitch from -28 up to 29).
- **Cost:** Allow: a declared loosening of revision A's rule; the week-2 neck rig confirms the envelope, and on a fail the envelope shrinks.
- **Cost:** Keep revision A's rule: expressions and skills cannot move the neck and head in normal use.
- **If nobody decides by then:** the safe answer above stays in force.

### 22. Smaller speaker

*Decide by week 3 (head v1). Owner: founder, with the audio owner.*

- **Question:** Accept a 36 mm speaker (was 40 mm) so the head has room to nod?
- **Safe answer (already built):** 36 mm, with a listening test on head v1 in week 3.
- **Cost:** 36 mm: somewhat quieter, less bass (not measured).
- **Cost:** 40 mm: head pitch narrowed to about -20/+22 degrees; seven expressions change.
- **If nobody decides by then:** the safe answer above stays in force.

### 13. Keel connector pin layout

*Decide by week 3 (before the keel plates are cut in week 4). Owner: founder.*

- **Question:** Approve the keel connector's pin layout after a real Micro-Fit 3.0 housing and header are checked against the 3.0 mm pitch?
- **Safe answer (already built):** Approve after the check.
- **Cost:** One connector sample. Without approval the keel plates cannot be cut in week 4.
- **If nobody decides by then:** the safe answer above stays in force.

### 20. Driving limits

*Decide by week 6 (first glide). Owner: founder.*

- **Question:** Accept 0.15 m/s forward (0.18 with the floor confirmed by the depth camera), 50 degrees a second turning on the spot, arcs at 30, reverse only along the path just driven, and no driving in the tall pose?
- **Safe answer (already built):** These limits. The robot then stops 15.4 mm from a desk edge in the worst forward case (rule 15 mm) and 11.9 mm if the depth sensor fails (rule 10 mm).
- **Cost:** Accept: a calmer, slower robot. The forward margin is thin: 15.4 mm against 15 mm. A wider sensor beam or a slower sensor breaks the rule (the robot still does not fall).
- **Cost:** Faster: not safe with the assumed sensor beam. The week-7 edge bench may allow faster figures; they are set in the spec and easy to raise.
- **If nobody decides by then:** the safe answer above stays in force.

### 21. Side edge sensors on small brackets

*Decide by week 6 (fenders and sensors are fitted). Owner: founder.*

- **Question:** Accept a robot 204 mm wide over two side-sensor brackets (shell 176 mm), or keep it narrow and miss edges met nearly side-on?
- **Safe answer (already built):** The brackets.
- **Cost:** Brackets: USD 16 more in the prototype, about 9 g, and they could catch on things.
- **Cost:** No brackets: the simulation shows the robot going over an edge met nearly parallel.
- **If nobody decides by then:** the safe answer above stays in force.

### 34. The desk the robot is rated for

*Decide by week 7 (edge bench). Owner: founder.*

- **Question:** Rate the robot only for desks with a square edge and a top it grips (tyre friction 0.3 or more)?
- **Safe answer (already built):** Yes; it goes in the user guide.
- **Cost:** Accept: on a 2 mm bevel the forward stop ends 14.26 mm from where the flat top ends (rule 15), and slower driving does not cure it; a very slippery top lets a steady 5 N sideways push slide a parked robot off.
- **Cost:** Widen the rating: a design change (sensor spacing or slower speeds) after the week-7 bench, which adds a 3 mm bevelled or rounded edge.
- **If nobody decides by then:** the safe answer above stays in force.

### 35. Knock switched off until the bill tip is measured

*Decide by week 7 (tip bench). Owner: founder.*

- **Question:** Keep the knock switched off until the week-7 bench measures the bill tip and shows at most 12 N impact and 8 N held force?
- **Safe answer (already built):** Off until then.
- **Cost:** Keep the gate: the knock may arrive a few weeks after the other moves. In simulation the estimated tip gives 7.74 N held and 8.39 N impact; a tip 3 times stiffer 9.16 N, 10 times stiffer 14.81 N (over the limit). The held force leaves only 0.26 N to spare.
- **Cost:** Ship without the knock: the agent-permission demonstration loses its tap.
- **If nobody decides by then:** the safe answer above stays in force.

### 36. Pose change from tall right at an edge

*Decide by week 7 (edge bench). Owner: founder, with the lead.*

- **Question:** Accept that going from tall to sitting still moves the tail wheel up to 6.04 mm toward an edge behind, even with the wheels held?
- **Safe answer (already built):** Accept: a robot parked 15 mm from an edge ends 8.94 mm from it on a level desk and 7.84 mm on a desk sloping 6.9 degrees toward the edge, still on the desk; its rear sensors then see the edge.
- **Cost:** Accept: nothing to pay.
- **Cost:** Refuse: the spine must refuse the tall pose near an edge (a new rule and a bench test).
- **If nobody decides by then:** the safe answer above stays in force.

### 37. A parked robot at an edge

*Decide by week 7 (edge bench). Owner: founder, with the lead.*

- **Question:** Accept how a robot that is standing still reacts when an edge sensor trips: it holds its wheels, refuses to drive toward the edge, and moves away by itself only when standing?
- **Safe answer (already built):** Accept; tested on the week-7 bench (not simulated).
- **Cost:** Accept: sitting or tall it waits for the brain to stand it first; the wheels cannot resist a sideways push (about 5 N for a second on a slippery desk slides it off).
- **Cost:** More: a hardware brake or an escape while seated: new parts or new simulation.
- **If nobody decides by then:** the safe answer above stays in force.

### 23. The week-12 desk-edge film

*Decide by week 7. Owner: founder.*

- **Question:** Film the robot driving up to the edge and stopping, rather than being set down with its nose over the edge?
- **Safe answer (already built):** Yes: backing off after being set down over an edge stays off until the week-7 bench passes.
- **Cost:** Accept: the film shows the edge stop only.
- **Cost:** Insist on the set-down shot: only after the bench passes.
- **If nobody decides by then:** the safe answer above stays in force.

### 25. Stop button that fails safe (M-2)

*Decide by before the spine carrier board. Owner: founder.*

- **Question:** Move the stop button's sense wire to the normally-closed contact, so a broken wire reads as pressed?
- **Safe answer (already built):** Yes (normally closed).
- **Cost:** Yes: USD 0 to 2 a robot and up to about 2 g, not yet quoted; the parts list changes only once quoted.
- **Cost:** No: pressing still cuts motor power by wire; only the spine's memory of the press is lost if the wire breaks.
- **If nobody decides by then:** the safe answer above stays in force.

### 38. What the stop button does to moving wheels

*Decide by before the spine carrier board. Owner: founder, with the lead.*

- **Question:** The stop button cuts the wheel motors' power by wire, so the wheels coast and the robot cannot brake. Keep that, or make the button brake first and cut the power a moment later?
- **Safe answer (already built):** Keep the plain power cut for now; the week-2 motor bench measures how far the robot rolls.
- **Cost:** Keep: the simplest and most trusted kind of stop, but a robot pressed while driving toward a desk edge at 0.18 m/s may roll further than the 18 mm a braked stop needs (not measured, not simulated).
- **Cost:** Brake first: the safety chip brakes at 2 m/s2 and a small timer part cuts the power about 0.2 s later (one part, price not quoted; a bench test).
- **Cost:** Or choose wheel motors whose drives brake by themselves when unpowered (checked on the same bench).
- **If nobody decides by then:** the safe answer above stays in force.

### 24. Who may load software on the safety chip (M-1)

*Decide by before the production board. Owner: founder.*

- **Question:** In the product, may only our signed software run on the spine, or may owners enrol their own key?
- **Safe answer (already built):** Only our signed software, for the spine only; the owner's promise for the main computer stays as written.
- **Cost:** Our key only: a button inside the shell (about USD 0.10), a signing step, a key burnt into each chip; a lost key means those spines can never be updated; some tinkerers will dislike it.
- **Cost:** Owner keys too: a hacked computer or a careless owner could remove the limits, unless enrolling needs a physical action.
- **If nobody decides by then:** the safe answer above stays in force.

## B. Privacy and security in the home

### 27. May a spoken yes approve a send? (M-4)

*Decide by week 8 (before household trials). Owner: founder.*

- **Question:** When Risha is about to send, share or delete something in your accounts, may a spoken yes approve it?
- **Safe answer (already built):** No: a 1-second crown hold or the paired phone; unlocking a door or disarming the alarm needs the phone.
- **Cost:** No: no hands-free sending. A spoken yes still counts for things on the robot that can be undone.
- **Cost:** Yes: a television or a visitor could approve an email (in a software test, 'yeah sure' from an unknown voice did).
- **If nobody decides by then:** the safe answer above stays in force.

### 28. Guests and the house controls (M-5)

*Decide by week 8. Owner: founder.*

- **Question:** May guests use lights, heating, music and blinds from the start, or only after you say yes at set-up?
- **Safe answer (already built):** Off until you answer the set-up question; locks, alarms, garage, gates and cameras are never for guests.
- **Cost:** Off: one more set-up question; demonstration 3 needs it on unless the presenter is the unlocked owner.
- **Cost:** On: any visitor can switch comfort devices from the start.
- **If nobody decides by then:** the safe answer above stays in force.

### 29. How long Risha keeps things (M-6)

*Decide by week 8. Owner: founder.*

- **Question:** Accept journal 90 days, a forgotten note restorable 7 days, audit log 30 days?
- **Safe answer (already built):** 90 / 7 / 30 days; you can change them on the set-up page, but the undo never goes under 7 days.
- **Cost:** Shorter: Risha cannot recall more than three months back unless you lengthen it; a problem older than a month leaves no audit trail.
- **Cost:** Longer (today's brain keeps 365 / 30 / 90): more of your life stored on the robot.
- **If nobody decides by then:** the safe answer above stays in force.

### 32. The camera when nobody is home (M-9)

*Decide by week 10. Owner: founder.*

- **Question:** In a remote session from your phone, may you use the camera without someone at the robot allowing it?
- **Safe answer (already built):** No: a person at the robot holds the crown, once per session.
- **Cost:** No: you cannot look in on an empty house; demonstration 4 needs someone at the robot.
- **Cost:** Yes: anyone who got into your Claude account could look into your home.
- **If nobody decides by then:** the safe answer above stays in force.

### 31. Guest memory (M-8)

*Decide by week 10. Owner: founder.*

- **Question:** Should guests keep notes that Risha remembers and reads back to them?
- **Safe answer (already built):** No: a guest may leave a message for a named person and say 'forget me', nothing else.
- **Cost:** No: Risha does not remember a visitor's preferences unless you tell it while unlocked.
- **Cost:** Yes: names are not checked, so anyone saying 'I'm Omar' could hear Omar's notes.
- **If nobody decides by then:** the safe answer above stays in force.

### 30. The developer switch (M-7)

*Decide by week 10. Owner: founder.*

- **Question:** Should everyday mode keep a developer switch that gives Claude a shell on the robot?
- **Safe answer (already built):** No switch; developers use owner mode under their own login.
- **Cost:** No: an owner with only an API key gets no shell through Risha (SSH still works).
- **Cost:** Bring it back: about a week of work as a separate user without the API key; with the old switch one approved command could print the key.
- **If nobody decides by then:** the safe answer above stays in force.

### 33. The set-up page's certificate (M-10)

*Decide by month 4. Owner: founder.*

- **Question:** How does a phone know it talks to your Risha: a certificate the robot makes itself, or one under our own internet domain?
- **Safe answer (already built):** The robot's own certificate; you compare a short code on the phone with the one on Risha's eye.
- **Cost:** Robot's own: a browser warning at pairing on each phone (later browser behaviour not tried).
- **Cost:** Our domain: no warning, but the robot needs our server, against 'works if we disappear'.
- **If nobody decides by then:** the safe answer above stays in force.

## C. Product and business

### 18. Counsel and trademark budget for weeks 1 to 10

*Decide by week 1. Owner: founder.*

- **Question:** Set the legal budget for the name check (week 1) and the design-rights review (week 10)?
- **Safe answer (already built):** Not set yet (the earlier page recommended a small fixed budget now).
- **Cost:** Money for counsel; without it the name check cannot start.
- **If nobody decides by then:** the safe answer above stays in force.

### 2. Name

*Decide by week 1 (before anything is printed). Owner: founder.*

- **Question:** Confirm Risha (or Wanis, Sila, Taj, Labib) and commission the trademark search?
- **Safe answer (already built):** Risha (the name the spec uses), pending the search.
- **Cost:** A search fee; a late change reprints everything.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** Keep "Risha" (Arabic for "feather; also a quill")? Alternates: Wanis, Sila, Taj, Labib. See [NAME.md](NAME.md).

| Option | Money | Weeks |
|---|---|---|
| A. Confirm Risha and search all five names now | Search cost not in our sources; get a quote from counsel | Search lead time not in our sources |
| B. Pick an alternate | Same search cost | Same |

**Counsel budget from week 1.** The search is the first legal spend, and it comes long before the market decision (decision 10, month 4). Set a small counsel budget in week 1 that covers the trademark search quote and the week-10 design-rights review (see decision 10). Owner: you. The sources give no figure for either fee, so ask counsel for a fixed quote for both before you approve it.

**Recommendation.** Confirm Risha and search all five at once, so a fallback is ready. Approve the week-1 counsel budget at the same time.

**If not decided by week 1.** The spec's date is week 1, "before anything is printed". Later, the week-10 looks-like shell, any printed matter and the week-12 film carry an unchecked name. The risk register calls an injunction "fatal".

### 9. Leg-track computing

*Decide by week 1 (simulation starts in week 2). Owner: founder.*

- **Question:** Rent GPU time or buy one workstation?
- **Safe answer (already built):** Not chosen yet.
- **Cost:** Rent: about USD 150 (estimate).
- **Cost:** Buy: one workstation, more up front.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** The Wade legs learn to walk in simulation. Training needs a GPU. Rent time, or buy one workstation?

| Option | Money | Weeks | Notes |
|---|---|---|---|
| A. Rent GPU time | About USD 150 (estimate, spec) | Available in days | Brief 02: a usable gait takes 1-2 hours on one GPU (Microduck's README). An independent reproduction reports about 40 hours for one "paper-scale" run on one high-end card |
| B. Buy a workstation | Not priced in our sources; get a quote | Delivery time unknown | Brief 02 lists "one GPU workstation" in a reference budget |

**Recommendation.** Rent for the twelve weeks. Revisit if training runs become daily after week 12 (weeks 16-22 plan a daily train-and-try cycle). No GPU is needed for the wheeled robot.

**If not decided by week 1.** The spec says "simulation starts in week 2". The week-1 leg task (reproduce an open duck gait in simulation) cannot start, and gate L2 at week 12 is at risk. The simulation builder's learning scaffold runs on a CPU but no walking policy has been trained ([sim/wade_rl/](../sim/wade_rl/)).

### 6. Owner mode at launch

*Decide by week 1. Owner: founder.*

- **Question:** Accept SSH-only sign-in for developers until Anthropic answers in writing, and who sends the written question?
- **Safe answer (already built):** SSH only until the written answer.
- **Cost:** No sign-in screen of our own; developers need SSH.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** "Owner mode" lets an owner run their own Claude account on the robot (see [PRD.md](PRD.md)). Anthropic has not confirmed in writing that the sign-in flow or a voice front end driving the owner's session is allowed (brief 04, unverified). Do we accept that owner mode ships only for developers, signed in through a terminal over SSH and driven by typing or the Claude app, until Anthropic answers? And who sends the question?

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Accept SSH-only owner mode; send the letter in week 1 | None beyond your time | Letter drafted in [ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md); the reply time is not known | Product mode (our API-key agent) ships regardless; owner mode is typed and app-driven for developers; marketing waits |
| B. Wait for the answer before building owner mode | None | Owner mode slips by however long the reply takes | Loses the week-5 milestone M2, which requires both modes |

**Recommendation.** Option A, and you send the letter: it is a commercial relationship, not an engineering ticket. Never build a "Sign in with Claude" screen, and never say "sign in with your Claude account" in marketing until the answer is in writing (spec `brain.mode_notes`).

**If not decided by week 1.** The week-1 plan includes the written question. Without it the answer arrives later than the alpha decision (weeks 13-16), and owner mode stays developer-only into the first sale.

### 1. First public proof

*Decide by week 4 (before the film is planned). Owner: founder.*

- **Question:** Is a week-12 film of the duck gliding, docking and talking, with legs shown walking only in simulation and on the rig, acceptable as the first public proof?
- **Safe answer (already built):** Legs are not mentioned in public until gate GL5 is passed; the leg segment stays internal.
- **Cost:** Accept: the film is mostly the wheeled duck.
- **Cost:** Physical walking first: the base changes, and the chance of a walking demo at week 12 is about one in three.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** The week-12 film shows the real duck sitting, standing, gliding on wheels, docking and talking, plus the legs walking in simulation and one physical leg on a test rig. It does not show the physical robot walking. Is that enough as the first public proof?

**The old conflict, now resolved.** The spec used to offer the leg segment as part of a public film, while another rule said legs are not mentioned in public until gate GL5. Revision B (CHANGES.md row AF13) settles it the strict way: until you decide otherwise, legs are not mentioned in public until gate GL5 is passed, so the leg segment of the film stays internal. "Waddles" is also off the film list, because waddle and bank are deferred.

| Option | Money | Weeks | What you get |
|---|---|---|---|
| A. Accept the film as planned, leg segment internal | Inside the first-robot budget of about USD 1,580 plus the leg-track parts (Wade prototype parts about USD 1,337, estimate, STS3250 price unverified) | Demo at week 12 | A finished wheeled duck shown publicly; the leg progress shown only to investors and the team. First free steps on hardware are estimated for weeks 18-22 (gate L3) |
| A2. As A, and release the leg segment publicly | Same | Same | More "wow", against the strict rule. A public leg clip promises walking before gate GL5 (estimated months 6-9) |
| B. Physical walking must come first | The base design changes; no costed plan exists in the sources | Unknown. The engineering judge put the chance of a walking demo at week 12 at about one in three | Possibly a walking duck; very likely no finished wheeled product at week 12 |

**Recommendation.** Option A. Nothing is thrown away: the duck, the brain and the keel are the same for both bodies, and the leg track runs alongside. The risk register's early test for "no legs is not enough wow" is a week-9 test with ten people (see [RISKS.md](RISKS.md)).

**If not decided by week 4.** Option A with the leg segment internal is the default. Changing to "walking first" later wastes the mule and chassis work.

### 5. Wade (legs) mass

*Decide by week 6 (before leg hardware is built). Owner: founder.*

- **Question:** Accept a 2.64 kg walking duck with six STS3250 servos, or fund a lighter design?
- **Safe answer (already built):** Not chosen yet; the spec carries 2.64 kg.
- **Cost:** Accept: about USD 660-880 of servos in the prototype; 140 g over the brief's guidance.
- **Cost:** Lighter: audio in the chest and a Compute Module, before leg hardware is built.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** With the duck on top, the Wade leg kit makes a 2,640 g robot (spec `undercarriages.wade.mass_g`; hard cap 2,800 g). That is above the 2.1 kg at which hobby-servo walking has been shown (brief 02). Six STS3250 servos carry it.

| Option | Money | Weeks |
|---|---|---|
| A. Accept 2.64 kg with six STS3250 | STS3250 lines in the Wade prototype list: 8 servos (six plus two spare) at USD 110 = USD 880 (unverified; brief 02 range USD 97-125). The open decision text quotes USD 660-880 | Leg rig gate L1 at week 8 |
| B. Fund a lighter walking duck (audio in the chest, Compute Module in place of the Pi 5) | Not costed in the sources | Not planned; adds design work before the legs are drawn |

The listing check (brief 06) agrees with the spec's STS3250 torque and mass; the supply range is still listed as 6-12 V against a full pack at 12.6 V, which the bench must settle. On the simulated single-leg rig the capped knee has a margin of 4.49 over its static load (pass rule: at least 2.5) ([SIM_REPORT.md](../sim/SIM_REPORT.md)); not tested on hardware.

**Recommendation.** Option A for the prototype; let the single-leg rig (L1) and the week-13 weigh-in (GL2) decide. The named savings (Compute Module 25 g, drop the pelvis shroud 40 g, nylon leg frames 30 g, all estimates) are the first fallback.

**If not decided by week 6.** One leg and the rig are printed in week 6 around the STS3250. Changing after that re-does the leg CAD.

### 16. Identity memory layout

*Decide by week 6 (the identity chip is fitted). Owner: founder.*

- **Question:** Approve the byte layout of the identity chip in the keel interface and fix the pack and calibration record format from byte 20?
- **Safe answer (already built):** The proposed layout, not yet approved.
- **Cost:** Approve: layout fixed for every duck and base.
- **If nobody decides by then:** the safe answer above stays in force.

### 15. Skills at launch

*Decide by week 10 (before the robot lives in the founder's home). Owner: founder.*

- **Question:** Launch with the six skills in the spec, or twelve with the persona set?
- **Safe answer (already built):** Six (the spec lists six in brain.skills).
- **Cost:** Six: fewer things to make reliable.
- **Cost:** Twelve: more to test before week 10.
- **If nobody decides by then:** the safe answer above stays in force.

### 17. Security-update reserve

*Decide by month 4 (before launch pricing). Owner: founder.*

- **Question:** Keep USD 90 a unit for security updates, or raise it to USD 180?
- **Safe answer (already built):** USD 90, as in the spec today (the earlier page recommended USD 180 if pricing allows).
- **Cost:** USD 90: the low end of the brief.
- **Cost:** USD 180: each robot keeps USD 90 less (lower contribution).
- **If nobody decides by then:** the safe answer above stays in force.

### 3. Price and founders' batch

*Decide by month 4 (before founders' batch pre-orders). Owner: founder.*

- **Question:** USD 1,499, USD 1,399, or wait until materials are about USD 500; batch of 200-300?
- **Safe answer (already built):** USD 1,499, as in the spec today; not yet decided.
- **Cost:** USD 1,499: 2.61 times materials.
- **Cost:** USD 1,399: 2.43 times, under the 2.5 floor.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** USD 1,499, USD 1,399, or hold the launch until materials reach about USD 500? And 200 or 300 units in the founders' batch?

| Option | Multiple of materials (USD 575) | Contribution per unit (spec) |
|---|---|---|
| USD 1,499 | 2.61 | USD 528 / 464 / 367 at 10% / 20% / 35% freight and duty (35% / 31% / 24%) |
| USD 1,399 | 2.43, under brief 05's 2.5 floor | USD 437 / 373 / 276 (spec `price.contribution_usd_at_1399`) |
| Wait for about USD 500 materials | Spec: about USD 1,299 at 2.6 times, at 5,000 units (estimate) | Needs volume first |

Cash tied up in the founders' batch at landed cost (spec `price.founders_batch_inventory_cash_usd`): USD 141,200-173,400 for 200 units, USD 211,800-260,100 for 300.

**Recommendation.** USD 1,499 and 200 units, sold only after units are built with production-intent parts, only into certified regions, to adults. Engineering is never funded from pre-orders. See [BUSINESS.md](BUSINESS.md).

**If not decided by month 4.** Volume quotes (weeks 13-16) cannot be turned into a launch plan, and pre-orders cannot open.

### 4. Production battery

*Decide by month 4. Owner: founder.*

- **Question:** Our own 3S cartridge from a pack maker, or a certified catalogue smart pack?
- **Safe answer (already built):** Not chosen; both stay open.
- **Cost:** Own cartridge: about USD 11,000-17,000 of pack testing (unverified).
- **Cost:** Catalogue pack: the battery bay is redesigned around it.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** Our own 3S cartridge built by a pack maker, or a catalogue certified 3S smart pack with the battery bay redesigned around it?

| Option | Money | Weeks |
|---|---|---|
| A. Own cartridge | About USD 11,000-17,000 of pack testing (unverified). Brief 05 lists UN 38.3 at USD 5,000-7,000 (4-6 weeks) and IEC 62133-2 at USD 6,000-10,000 (6-8 weeks) | 6-8 weeks of testing |
| B. Catalogue certified pack | Brief 05: an off-the-shelf certified pack avoids roughly USD 25,000-35,000 of pack testing (unverified). Bay redesign cost not in the sources | Bay redesign time not in the sources |

**Recommendation.** Ask two pack makers for quotes and order one catalogue pack sample (the risk register's test). Lean to the catalogue pack: it also answers the EU rule that end users can replace the battery (from 2027-02-18, unverified, confirm with counsel).

**If not decided by month 4.** Battery testing becomes the longest item before certification and holds up the founders' batch.

### 7. A gateway at launch

*Decide by month 4 (before launch pricing). Owner: founder.*

- **Question:** Run a gateway at all? It is needed for the USD 5 starter allowance and the USD 19 optional plan.
- **Safe answer (already built):** Not chosen.
- **Cost:** Yes: the only recurring cost we would carry (not yet quoted).
- **Cost:** No: no starter allowance and no optional plan.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** A gateway is our own server that holds our Anthropic API key and meters use. It is needed for the USD 5 starter allowance (so the robot talks in its first five minutes) and the optional USD 19-a-month plan. It is the only recurring cost we would carry.

| Option | Money | Effect |
|---|---|---|
| A. Run a gateway | Running cost not given in the sources (revision B leaves it open: get a quote). Our API organisation starts on an evaluation tier; the Build tier caps spend at USD 1,000 a month, about 38 family-profile robots (brief 04) | Robot talks out of the box; optional plan possible |
| B. No gateway | None | Owner must paste their own API key or use owner mode before the robot talks |

**Recommendation.** Yes, small and capped, after week 11 measures the real cost per day. Whether a bundled capped plan counts as reselling under Anthropic's Commercial Terms is in the letter ([ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md)).

**If not decided by month 4.** The spec's date is "before launch pricing". The ten-unit alpha (weeks 13-16) ships with "bring your own key" only.

### 8. Reachy Mini brain-adapter experiment

*Decide by month 4. Owner: founder.*

- **Question:** Run it in month 4 to measure retention before tooling?
- **Safe answer (already built):** Not chosen.
- **Cost:** An experiment's time in month 4.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** In month 4, build a body adapter so Risha's brain runs on Reachy Mini Wireless (4 GB, public API only), to measure whether owners keep using it after six months, before paying for tooling?

| Option | Money | Weeks |
|---|---|---|
| A. Run it | Not costed in the sources; Reachy Mini Wireless is USD 499 per unit (brief 06 listing) | Month 4, optional |
| B. Skip | None | None |

**Recommendation.** Yes, if the team has slack after demo day. Retention is the number tooling money depends on.

**If not decided by month 4.** Tooling decisions are made without retention data.

### 10. First markets and counsel

*Decide by month 4. Owner: founder.*

- **Question:** EU first, as brief 05 advises, or a US developer batch first?
- **Safe answer (already built):** Not chosen yet (brief 05 advises EU first).
- **Cost:** Counsel budget for the chosen market.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** Certify the EU first, as brief 05 advises (the Gulf and UK then follow largely on the same reports), or sell a US developer batch first?

| Option | Money (estimates, brief 05) | Time (estimates) |
|---|---|---|
| A. EU first | CE radio, EMC, safety, RF exposure EUR 10,000-25,000; EN 18031 cybersecurity EUR 6,000-15,000 plus notified body EUR 3,000-8,000 if needed; EU representative EUR 500-2,000 a year; WEEE registration EUR 1,000-3,000 per country per year | 4-8 weeks testing, plus 3-6 (+4-8) for EN 18031 |
| B. US developer batch first | FCC with a pre-certified radio module USD 3,000-10,000 | 2-4 weeks |
| Both plus UK | About USD 50,000-110,000 for US + EU + UK | About 3-4 months |

Counsel fees are not priced in the sources. Brief 05 says to book a product-compliance lawyer and a test-lab scoping call before the design freezes.

**Recommendation.** EU first, as brief 05 advises. The spec's date for the market decision is month 4, but the week-1 trademark search and the week-10 design-rights review need a lawyer first, so the counsel budget is set in week 1 (decision 2) and the market choice stays in month 4. See [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md).

**If not decided by month 4.** The alpha (weeks 13-16) cannot be lent out under a privacy notice and impact assessment, and certification cannot be booked.

### 11. Navigation

*Decide by month 4. Owner: founder.*

- **Question:** Fund room-to-room navigation, or sell the first batch as a one-surface robot?
- **Safe answer (already built):** Not chosen yet.
- **Cost:** Navigation: a costed plan in month 4.
- **Cost:** One surface: the first batch is sold for one desk or table.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** Fund the month-4 costed plan for room-to-room navigation, or sell the first batch as a one-surface robot (one desk or one floor, line of sight to its pad)?

| Option | Money | Weeks |
|---|---|---|
| A. Fund the plan | Not costed yet; the plan itself is the month-4 deliverable | Month 4 for the plan |
| B. One-surface robot | None | None |

**Recommendation.** Sell the founders' batch as one-surface, as day-one scope already says, and fund the plan so the second batch can do more.

**If not decided by month 4.** The founders' batch is one-surface by default.

### 12. Head revision later

*Decide by month 6 (after barge-in is proven). Owner: founder.*

- **Question:** Keep the fixed bill for good, or plan a moving bill?
- **Safe answer (already built):** The fixed bill (as built).
- **Cost:** Moving bill: a later head revision.
- **If nobody decides by then:** the safe answer above stays in force.

**More detail (from the earlier page; still true).**

**The question.** Keep the fixed bill for good, or plan a moving bill once barge-in (talking over the robot while its servos move) is proven?

| Option | Money | Weeks |
|---|---|---|
| A. Keep the fixed bill | None | None |
| B. Plan a moving bill | Not costed in the sources | After the week-4 barge-in test |

Revision B already changed the bill: its tip now carries a soft silicone cap so the knock stays gentle. A moving bill would need the knock re-checked.

**Recommendation.** Keep the fixed bill for the founders' batch; reopen after real-home use.

**If not decided by month 6.** The head shell is tooled as it is.

## Questions this page used to list that are not among the spec's 38

Earlier versions of this page numbered decisions 13 to 20 their own way. Where each went:

| Earlier number | Question | Now |
|---|---|---|
| 13 | Accept the slower duck | Decision 20 (driving limits), slower still in revision C |
| 14 | Keel connector pin layout | Decision 13 |
| 15 | Neck and head moves in normal use | Decision 14 |
| 16 | Six skills at launch, or twelve | Decision 15 |
| 17 | Identity-chip checksum CRC-32 | Settled: the spec says CRC-32 and the firmware reads it; the rest of the chip's layout is decision 16 |
| 18 | Default monthly spend cap USD 30 | Settled: the spec's default is USD 30 a month with a spoken warning at 80% (`brain.policy_defaults`); the owner can lower it |
| 19 | Home-soak charging | Not in the spec's list; kept below |
| 20 | Adopt revision C | Done |

### Home-soak charging (not in the spec's list)


**The question.** The robot docks and charges itself. The only packs bought for the twelve weeks are hand-built 3S packs, and the spec says a hand-built pack is never left charging unattended. Gate G1 asks for 50 "unattended" docking cycles, and in weeks 10-11 the robot lives in your home. How does it charge there?

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Buy a certified catalogue 3S pack (UN 38.3, IEC 62133-2) for the soak and fit it before week 10 | The pack price is not in our sources; get a quote with the production-pack quotes (decision 4) | Order by week 8 so it is fitted in week 9 | The robot can charge itself unattended at home, as a customer's would; the hand-built pack stays on the bench |
| B. Keep the hand-built pack and charge only while someone is in the room, with the pad on a fire-safe tray | A fire-safe tray (not priced) | None | No new part, but the soak does not test unattended charging and someone must be home whenever it docks |

In both options, "unattended" in gate G1 means that nobody touches or helps the robot during the 50 cycles; a person stays in the room, because the pack is hand-built.

**Recommendation.** Option A, and option B until the certified pack arrives. The certified pack is also the first real test of the production battery path (decision 4).

**If not decided by week 9.** Option B applies: the hand-built pack charges only while someone is present.

This question is not one of the spec's open decisions; [SPEC_ISSUES.md](SPEC_ISSUES.md) asks the spec owner to add it.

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
