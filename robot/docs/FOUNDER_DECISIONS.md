# Founder decisions

**What this means for you.**
- Twelve questions were already open in the design (spec `open_decisions`, MASTER_SPEC section 17). Revision B of the design gives each one a decide-by date and names you as the owner. It also adds six new questions that only you can answer, and the independent review of the body packages added two more: how the self-docking prototype charges during the home soak (19), and whether to adopt revision C of the spec, which fixes the safety rules revision B breaks in the model (20). That makes twenty.
- Four are due in week 1: the name (2), owner mode and the letter to Anthropic (6), renting computer time for the legs (9), and approving the slower, safer duck (13).
- The biggest change revision B asks you to accept: the duck is slower than first promised. Top speed is 0.25 m/s (was 0.35), reversing 0.05 m/s (was 0.10), and a full turn on the spot takes about 5.5 s (was about 4 s). The physics model showed the faster figures could let a wheel go over a desk edge. A fuller re-run after the review found that even the slower revision B reversing is not enough near an edge in the tall pose or at a slant (decision 20).
- The old conflict about showing legs in public is settled the strict way: legs are not mentioned in public until the legs pass gate GL5 (robust walking, estimated months 6-9). Only you can loosen that (decision 1).
- For each decision below: the question, the options with money and weeks, a recommendation, and what happens if nobody decides by the date.

Sources: [spec.json](../design/spec.json) `open_decisions`, `safety_limits`, `keel_interface`, `brain.skills`; [MASTER_SPEC.md](../design/MASTER_SPEC.md) sections 8, 9, 10, 13, 14, 17; the revision B change record [CHANGES.md](../design/rev-b/CHANGES.md) and audit [AUDIT.md](../design/rev-b/AUDIT.md); research briefs [01](../research/01-market-and-competitors.md), [04](../research/04-claude-integration.md), [05](../research/05-regulatory-and-manufacturing.md), [06](../research/06-actuator-and-price-spot-check.md); the simulation report [SIM_REPORT.md](../sim/SIM_REPORT.md). Decisions 1-12 use the spec's own numbering and its decide-by dates. Decisions 13-18 are new in revision B; their dates are our reading of the twelve-week plan and are marked so. Money figures are estimates unless a source says otherwise. Where the sources give no figure, this document says so instead of guessing. Nothing here has been tested on hardware.

## Summary, by decide-by date

| # | Decision | Decide by | Recommendation |
|---|---|---|---|
| 2 | Name: confirm Risha and commission the trademark search, with a small counsel budget for it | Week 1 (spec) | Confirm Risha, search all five names; you own the counsel budget from week 1 |
| 6 | Owner mode at launch, and who sends the written question to Anthropic | Week 1 (spec) | Accept typed/SSH-only owner mode; you send the letter in week 1 |
| 9 | Leg-track computing: rent GPU time or buy a workstation | Week 1 (spec) | Rent |
| 13 | Accept the slower duck, or fund faster edge sensing (revision B) | Week 1 (ours: the mule is built in week 2) | Accept now; re-derive the limits after the week-7 edge bench |
| 15 | Allow neck and head moves in normal use inside the checked safe range (revision B) | Week 2 (ours: the neck rig) | Accept, on condition that the week-2 neck rig confirms the range |
| 14 | Approve the keel connector pin layout after checking a real housing (revision B) | Week 3 (ours: before the keel plates are cut in week 4) | Buy one housing and header now; approve if it fits |
| 20 | Adopt revision C: the spec changes P1 to P20 that fix what revision B breaks (review) | Week 3 (ours: the keel plates are cut in week 4 and the head is printed in weeks 3-5) | Adopt each change once the model and simulation re-runs confirm it; until then use the interim bench rules in section 20 |
| 1 | Is the week-12 film (duck glides, docks, talks; legs in simulation and on a rig) the first public proof? | Week 4 (spec) | Yes for the wheeled duck; keep the leg segment internal |
| 5 | Wade mass: accept 2.64 kg with six STS3250, or fund a lighter walking duck | Week 6 (spec) | Accept 2.64 kg for the prototype, gated by the leg rig |
| 17 | Identity-chip checksum: keep CRC-32 and change the firmware (revision B) | Week 6 (ours: the identity chip is fitted in week 6) | Keep CRC-32, as the spec says |
| 19 | Home-soak charging: certified catalogue pack, or attended charging of the hand-built pack (review) | Week 9 (ours: the robot moves into your home in week 10) | Buy a certified catalogue 3S pack for the soak; until it arrives, charge only while someone is present, on a fire-safe tray |
| 16 | Six skills at launch, or twelve (revision B) | Week 10 (ours: before the robot lives in your home) | Six at launch; the other six after the alpha |
| 18 | Default monthly spend cap for Claude use: USD 30 (revision B) | Week 5 (ours: owner mode and spoken confirmations, M2) | Keep USD 30 with a warning at 80% |
| 3 | Price (USD 1,499, 1,399, or wait for USD 500 materials) and founders' batch size (200-300) | Month 4 (spec) | USD 1,499, 200 units |
| 4 | Production battery: own cartridge or catalogue certified pack | Month 4 (spec) | Get both quotes; lean to the catalogue pack |
| 7 | Run a gateway at launch? | Month 4 (spec) | Yes, small and capped, once week 11 has measured the cost per day |
| 8 | Reachy Mini brain-adapter experiment in month 4 | Month 4 (spec) | Yes, if the team has slack after demo day |
| 10 | First markets and counsel budget | Month 4 (spec); a lawyer is needed by week 10, and the counsel budget starts in week 1 (decision 2) | EU first, as brief 05 advises |
| 11 | Navigation: fund the month-4 navigation plan, or sell a one-surface robot | Month 4 (spec) | Sell one-surface first; fund the plan |
| 12 | Head revision: fixed bill for good, or plan a moving bill | Month 6 (spec) | Keep the fixed bill for the founders' batch |

---

## Due in week 1

### 2. Name: confirm Risha and commission the trademark search

**The question.** Keep "Risha" (Arabic for "feather; also a quill")? Alternates: Wanis, Sila, Taj, Labib. See [NAME.md](NAME.md).

| Option | Money | Weeks |
|---|---|---|
| A. Confirm Risha and search all five names now | Search cost not in our sources; get a quote from counsel | Search lead time not in our sources |
| B. Pick an alternate | Same search cost | Same |

**Counsel budget from week 1.** The search is the first legal spend, and it comes long before the market decision (decision 10, month 4). Set a small counsel budget in week 1 that covers the trademark search quote and the week-10 design-rights review (see decision 10). Owner: you. The sources give no figure for either fee, so ask counsel for a fixed quote for both before you approve it.

**Recommendation.** Confirm Risha and search all five at once, so a fallback is ready. Approve the week-1 counsel budget at the same time.

**If not decided by week 1.** The spec's date is week 1, "before anything is printed". Later, the week-10 looks-like shell, any printed matter and the week-12 film carry an unchecked name. The risk register calls an injunction "fatal".

### 6. Owner mode at launch, and who sends the written question

**The question.** "Owner mode" lets an owner run their own Claude account on the robot (see [PRD.md](PRD.md)). Anthropic has not confirmed in writing that the sign-in flow or a voice front end driving the owner's session is allowed (brief 04, unverified). Do we accept that owner mode ships only for developers, signed in through a terminal over SSH and driven by typing or the Claude app, until Anthropic answers? And who sends the question?

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Accept SSH-only owner mode; send the letter in week 1 | None beyond your time | Letter drafted in [ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md); the reply time is not known | Product mode (our API-key agent) ships regardless; owner mode is typed and app-driven for developers; marketing waits |
| B. Wait for the answer before building owner mode | None | Owner mode slips by however long the reply takes | Loses the week-5 milestone M2, which requires both modes |

**Recommendation.** Option A, and you send the letter: it is a commercial relationship, not an engineering ticket. Never build a "Sign in with Claude" screen, and never say "sign in with your Claude account" in marketing until the answer is in writing (spec `brain.mode_notes`).

**If not decided by week 1.** The week-1 plan includes the written question. Without it the answer arrives later than the alpha decision (weeks 13-16), and owner mode stays developer-only into the first sale.

### 9. Leg-track computing: rent or buy

**The question.** The Wade legs learn to walk in simulation. Training needs a GPU. Rent time, or buy one workstation?

| Option | Money | Weeks | Notes |
|---|---|---|---|
| A. Rent GPU time | About USD 150 (estimate, spec) | Available in days | Brief 02: a usable gait takes 1-2 hours on one GPU (Microduck's README). An independent reproduction reports about 40 hours for one "paper-scale" run on one high-end card |
| B. Buy a workstation | Not priced in our sources; get a quote | Delivery time unknown | Brief 02 lists "one GPU workstation" in a reference budget |

**Recommendation.** Rent for the twelve weeks. Revisit if training runs become daily after week 12 (weeks 16-22 plan a daily train-and-try cycle). No GPU is needed for the wheeled robot.

**If not decided by week 1.** The spec says "simulation starts in week 2". The week-1 leg task (reproduce an open duck gait in simulation) cannot start, and gate L2 at week 12 is at risk. The simulation builder's learning scaffold runs on a CPU but no walking policy has been trained ([sim/wade_rl/](../sim/wade_rl/)).

### 13. Accept the slower duck, or fund faster edge sensing (new in revision B)

**The question.** The physics model of revision A found that at its top speeds a wheel could end up over a desk edge. Revision B fixed it by slowing the duck down, not by changing the sensors. Do you accept the slower duck?

| | Revision A | Revision B (now in the spec) |
|---|---|---|
| Normal speed | 0.20 m/s | 0.20 m/s (unchanged) |
| Top speed, only where the depth sensor confirms 300 mm of flat floor ahead | 0.35 m/s | 0.25 m/s |
| Reversing | 0.10 m/s | 0.05 m/s |
| Turning on the spot | 90 deg/s, a full turn in about 4 s | 65 deg/s, a full turn in about 5.5 s |

Why, in the model (simulation only): at the old top speed, if the depth sensor wrongly reported floor, the wheel stopped 1.6 mm past the edge. At 0.25 m/s the same fault leaves 14.8 mm at its closest (17.5 mm at rest). Reversing at the old speed left 6.3 mm; at 0.05 m/s the spec says 10.1 mm, the resting gap standing square-on (rule: at least 10 mm). Turning beside an edge at the old rate left 9.5 mm; turning on the spot at 65 deg/s, every approach angle: closest 15.9 mm standing and 13.1 mm tall. All of these assume the cliff sensors react within 45 ms of the edge, which nobody has measured.

**What the fuller re-run found (after the review).** The slower speeds are not enough when reversing. Reversing square-on in the tall pose leaves 5.3 mm, and reversing at a glancing angle the stern sensors see the edge too late: closest -0.3 mm standing and -3.3 mm tall, so a wheel centre goes past the edge. Nothing fell in the model, but the 10 mm rule is broken (P11, P12). Slowing down further does not fix the tall pose. This is now part of decision 20.

| Option | Money | Weeks | What you get |
|---|---|---|---|
| A. Accept the slower duck | None | None | Forward edge cases in the model keep their gap at most angles; reversing does not (decision 20). The duck feels calmer; demos take a little longer |
| B. Fund faster edge sensing (cliff sensors further ahead of the wheels, or faster sensors) | Not costed in the sources. It means new bow and stern sensor positions in the CAD, a new edge simulation and new bench tests | Adds design time before the week-6 undercarriage | Possibly the old speeds back, if the bench and the model both agree |

**Recommendation.** Option A. The duck is a desk companion; 0.20 m/s is its normal speed either way. The week-7 edge programme measures the real time from edge to brake. If it is shorter than 45 ms, the speed limits can be re-derived upward with evidence; if it is longer, every margin shrinks further. Accepting the slower duck does not settle reversing near an edge: that needs the revision C rules in decision 20.

**If not decided by week 1.** Our date: the mule (week 2) and the undercarriage (week 6) fix the sensor positions. The spec already carries option A, so the team builds the slower duck by default.

---

## Due in weeks 2-6

### 15. Neck and head moves in normal use, inside the checked safe range (new in revision B)

**The question.** Revision A allowed direct neck, head and tail moves only on a development robot with a jumper fitted. Revision B lets Claude's `look` and `play` tools send neck, head and tail positions on every robot, because the character needs them. That is a loosening of a safety rule. Revision B makes up for it: the safety controller (the spine) refuses any neck or head position outside a "safe range" that the 3D model shows free of collisions, and the poses outside it (tuck, preen, knock) run only as fixed sequences the spine owns. Do you accept this?

The safe range, in plain words: the neck base leans between -48 and 73 degrees, the neck elbow folds between 10 and 60 degrees, the two together at most 110; the head turns up to 148 degrees each way and rolls up to 18; the head pitches between -28 degrees and an upper limit that falls as the head turns or rolls. **The tightened CAD check after the review finds this range is not free:** 3,770 of 9,135 positions blocked, all where the head pitch servos meet; head pitch is free only from -20 to +22.5 degrees, and 6 of the 15 named poses collide. Proposal P2 narrows the range (decision 20). Even then the check is a sample, not a proof: a thin collision between two sampled positions cannot be ruled out.

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Accept, conditional on the week-2 neck rig | Firmware work for the safe-range check (estimate: a few days of the electronics and firmware engineer; not costed in the spec). The neck rig is already in the plan | Week 2 rig; the firmware check before the first gesture library (week 4) | Gestures and gaze work on every robot; every one is checked by the spine first |
| B. Keep revision A's rule | None | None | Neck and head move only through fixed postures in normal use; the 12-gesture library, expressions and skills that move the head lose most of their range |

**Recommendation.** Option A, on two conditions: the range is first narrowed as proposal P2 says (decision 20), and the week-2 neck rig drives the real neck through the edges of the narrowed range and finds no contact. If the rig finds a collision, the range shrinks; it is never widened without a new CAD check.

**If not decided by week 2.** The brain and character packages are written to option A. Without a decision the neck rig runs without a pass rule, and the week-4 gesture library is built on an unconfirmed range.

### 14. Keel connector pin layout (new in revision B)

**The question.** The keel is the one joint between the duck and any body it rides on. Revision A named the 14 connector pins but not where they sit. Revision B writes the positions down: 3.0 mm between pins, two rows of seven, pin 1 at (9.0, 24.5) mm seen from below. The 3.0 mm figure is from memory (Micro-Fit 3.0 class), and the keel interface is meant to be fixed and published. Do you approve the layout after it is checked against a real connector?

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Buy one real housing and header, check the pitch and the 24 x 12 mm window, then approve | A few dollars of samples (not priced in the spec) | Order in week 0; check by week 3 | The keel plates are cut once |
| B. Approve from the drawing now | None | None | If the pitch is wrong, both aluminium keel plates are cut again and the published interface changes |

**Recommendation.** Option A. It is cheap, and the keel interface is the one thing every future body must match.

**If not decided by week 3.** The keel plates are cut and drilled in week 4 with an unchecked window.

### 20. Adopt revision C of the spec (new: body review)

**The question.** An independent review of the 3D model, the drawings, the simulation and these documents, and a fuller re-run of the model afterwards, found places where the revision B design breaks its own rules. Each has a written change, P1 to P20 in `review/body/SPEC_CHANGES_PROPOSED.md`, and revision C of the spec is being designed from them. Only you, as the spec owner, can adopt them. Do you adopt revision C?

What it fixes, in plain words ([SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) section A6b has the figures):
- Reversing near a desk edge, in the tall pose or at a slant (P11, P12, P18): new reversing rules in the safety controller, and perhaps another sensor.
- A knock on a surface higher than the sensor thinks (P15): a gentler knock profile.
- A slippery desk sloping towards an edge, and braking facing downhill (P16, P17).
- The slope and side-tip figures (P8, P13), the sensor beam width (P14).
- The head pitch range (P2), the front keel screws (P1), the microphone board (P3), and part positions that overlap in the 3D model (P4 to P7, P9, P10).
- Wording and money: revision A leftovers (P19) and the running-cost reserve (P20, see [BUSINESS.md](BUSINESS.md) section 5).

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Adopt revision C once each change is re-run in the 3D model and the simulation | No parts so far. Design and firmware time: the 3D model, the simulation and the safety controller each need a re-run and new rules (not costed) | Before the keel plates are cut (week 4) and the head is printed (weeks 3-5) | The design meets its own rules in the model again before anything is built |
| B. Build revision B and fix it after the bench | None now | None now | The keel plates and the head shell would likely be cut or printed twice; the bench would run without the reversing, knock and slope rules it needs |

**Recommendation.** Option A. Until revision C is adopted, use these interim bench rules: no reversing within reach of a desk edge in the tall pose or at a slant; no knock on a real desk until the force plate shows the impact stays under 12 N with the surface set 10 mm high; head pitch clamped to -20 to +22 degrees on the neck rig; charge as decision 19 says.

**If not decided by week 3.** The keel plates are cut in week 4 to revision B, with two screws nobody can reach, and the head is printed with a microphone board that does not fit. The week-7 edge programme runs against rules the model already breaks.

### 1. Is the week-12 film an acceptable first public proof?

**The question.** The week-12 film shows the real duck sitting, standing, gliding on wheels, docking and talking, plus the legs walking in simulation and one physical leg on a test rig. It does not show the physical robot walking. Is that enough as the first public proof?

**The old conflict, now resolved.** The spec used to offer the leg segment as part of a public film, while another rule said legs are not mentioned in public until gate GL5. Revision B (CHANGES.md row AF13) settles it the strict way: until you decide otherwise, legs are not mentioned in public until gate GL5 is passed, so the leg segment of the film stays internal. "Waddles" is also off the film list, because waddle and bank are deferred.

| Option | Money | Weeks | What you get |
|---|---|---|---|
| A. Accept the film as planned, leg segment internal | Inside the first-robot budget of about USD 1,565 plus the leg-track parts (Wade prototype parts about USD 1,337, estimate, STS3250 price unverified) | Demo at week 12 | A finished wheeled duck shown publicly; the leg progress shown only to investors and the team. First free steps on hardware are estimated for weeks 18-22 (gate L3) |
| A2. As A, and release the leg segment publicly | Same | Same | More "wow", against the strict rule. A public leg clip promises walking before gate GL5 (estimated months 6-9) |
| B. Physical walking must come first | The base design changes; no costed plan exists in the sources | Unknown. The engineering judge put the chance of a walking demo at week 12 at about one in three | Possibly a walking duck; very likely no finished wheeled product at week 12 |

**Recommendation.** Option A. Nothing is thrown away: the duck, the brain and the keel are the same for both bodies, and the leg track runs alongside. The risk register's early test for "no legs is not enough wow" is a week-9 test with ten people (see [RISKS.md](RISKS.md)).

**If not decided by week 4.** Option A with the leg segment internal is the default. Changing to "walking first" later wastes the mule and chassis work.

### 5. Wade mass: accept 2.64 kg, or fund a lighter walking duck

**The question.** With the duck on top, the Wade leg kit makes a 2,640 g robot (spec `undercarriages.wade.mass_g`; hard cap 2,800 g). That is above the 2.1 kg at which hobby-servo walking has been shown (brief 02). Six STS3250 servos carry it. (The spec's decision text still says 2.66 kg, the revision A figure; see [SPEC_ISSUES.md](SPEC_ISSUES.md), "Revision B".)

| Option | Money | Weeks |
|---|---|---|
| A. Accept 2.64 kg with six STS3250 | STS3250 lines in the Wade prototype list: 8 servos (six plus two spare) at USD 110 = USD 880 (unverified; brief 02 range USD 97-125). The open decision text quotes USD 660-880 | Leg rig gate L1 at week 8 |
| B. Fund a lighter walking duck (audio in the chest, Compute Module in place of the Pi 5) | Not costed in the sources | Not planned; adds design work before the legs are drawn |

The listing check (brief 06) agrees with the spec's STS3250 torque and mass; the supply range is still listed as 6-12 V against a full pack at 12.6 V, which the bench must settle. On the simulated single-leg rig the capped knee has a margin of 4.49 over its static load (pass rule: at least 2.5) ([SIM_REPORT.md](../sim/SIM_REPORT.md)); not tested on hardware.

**Recommendation.** Option A for the prototype; let the single-leg rig (L1) and the week-13 weigh-in (GL2) decide. The named savings (Compute Module 25 g, drop the pelvis shroud 40 g, nylon leg frames 30 g, all estimates) are the first fallback.

**If not decided by week 6.** One leg and the rig are printed in week 6 around the STS3250. Changing after that re-does the leg CAD.

### 17. Identity-chip checksum: keep CRC-32 (new in revision B)

**The question.** Each body (wheels or legs) carries a small memory chip that tells the duck which body it is on. A checksum proves the contents are intact; if it fails, the motors stay off. The spec says the checksum is CRC-32. The first firmware used a different one (CRC-16). An early draft of revision B changed the spec to match the firmware; the audit pointed out that this changed the keel interface, which is meant to stay fixed. Revision B now keeps CRC-32, and the firmware must change.

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Keep CRC-32; change the firmware | Firmware and test changes (estimate: about a day of the electronics and firmware engineer; not costed in the spec) | Before the identity chip is programmed in week 6 | The published keel interface stays exactly as revision A wrote it |
| B. Change the keel interface to CRC-16 | None in firmware | Needs a formal interface change | Every future body, and anyone building one from the published interface, must follow the change |

**Recommendation.** Option A. It is cheaper to change one firmware routine than a published interface.

**If not decided by week 6.** The spec already says CRC-32. A body programmed with the other checksum fails the check, and its motors stay off (the safe failure).

### 18. Default monthly spend cap: USD 30 (new in revision B)

**The question.** The owner sets a monthly cap on Claude usage, with a spoken warning at 80%. Revision B puts the default in the spec as USD 30 a month (`brain.policy_defaults`). The brain package had used USD 20. Which default ships?

| Option | Effect |
|---|---|
| A. USD 30 (spec) | Covers the typical owner (about USD 6 a month) and a family of four (about USD 13-31), so the cap rarely interrupts a household |
| B. USD 20 | Safer for the owner's wallet; a family with cold caches (about USD 31) would hit it |

**Recommendation.** Option A, USD 30, with the 80% warning. The owner can lower it.

**If not decided by week 5.** The spec's USD 30 applies.

---

## Due in weeks 7-12

### 16. Six skills at launch, or twelve (new in revision B)

**The question.** A skill is a folder of instructions that teaches Risha a task. The spec says six ship: morning brief, focus keeper, agent concierge (the knock), home control, house messenger, wind-down. The character package has written six more as small built-in skills: low-battery pad, show-and-tell, guest welcome, quiet hours, read message, teach a place. Revision B says the founder decides.

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Six at launch | None | None | Less to test before the alpha |
| B. Twelve at launch | Testing time for six more skills (not costed in the sources). Every move in a skill is checked three times before a motor moves: schema, dry run, then the spine's limits and safe range | Weeks 9-11 | A richer first week for owners |

**Recommendation.** Option A for the alpha in your home; add the other six one at a time after each has been run for a week without a fault.

**If not decided by week 10.** Six ship, as the spec says.

### 19. Home-soak charging (new: document review, 2026-12-03)

**The question.** The robot docks and charges itself. The only packs bought for the twelve weeks are hand-built 3S packs, and the spec says a hand-built pack is never left charging unattended. Gate G1 asks for 50 "unattended" docking cycles, and in weeks 10-11 the robot lives in your home. How does it charge there?

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Buy a certified catalogue 3S pack (UN 38.3, IEC 62133-2) for the soak and fit it before week 10 | The pack price is not in our sources; get a quote with the production-pack quotes (decision 4) | Order by week 8 so it is fitted in week 9 | The robot can charge itself unattended at home, as a customer's would; the hand-built pack stays on the bench |
| B. Keep the hand-built pack and charge only while someone is in the room, with the pad on a fire-safe tray | A fire-safe tray (not priced) | None | No new part, but the soak does not test unattended charging and someone must be home whenever it docks |

In both options, "unattended" in gate G1 means that nobody touches or helps the robot during the 50 cycles; a person stays in the room, because the pack is hand-built.

**Recommendation.** Option A, and option B until the certified pack arrives. The certified pack is also the first real test of the production battery path (decision 4).

**If not decided by week 9.** Option B applies: the hand-built pack charges only while someone is present.

---

## Due in month 4 or later

### 3. Price and founders' batch size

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

**The question.** Our own 3S cartridge built by a pack maker, or a catalogue certified 3S smart pack with the battery bay redesigned around it?

| Option | Money | Weeks |
|---|---|---|
| A. Own cartridge | About USD 11,000-17,000 of pack testing (unverified). Brief 05 lists UN 38.3 at USD 5,000-7,000 (4-6 weeks) and IEC 62133-2 at USD 6,000-10,000 (6-8 weeks) | 6-8 weeks of testing |
| B. Catalogue certified pack | Brief 05: an off-the-shelf certified pack avoids roughly USD 25,000-35,000 of pack testing (unverified). Bay redesign cost not in the sources | Bay redesign time not in the sources |

**Recommendation.** Ask two pack makers for quotes and order one catalogue pack sample (the risk register's test). Lean to the catalogue pack: it also answers the EU rule that end users can replace the battery (from 2027-02-18, unverified, confirm with counsel).

**If not decided by month 4.** Battery testing becomes the longest item before certification and holds up the founders' batch.

### 7. Do we run a gateway at launch?

**The question.** A gateway is our own server that holds our Anthropic API key and meters use. It is needed for the USD 5 starter allowance (so the robot talks in its first five minutes) and the optional USD 19-a-month plan. It is the only recurring cost we would carry.

| Option | Money | Effect |
|---|---|---|
| A. Run a gateway | Running cost not given in the sources (revision B leaves it open: get a quote). Our API organisation starts on an evaluation tier; the Build tier caps spend at USD 1,000 a month, about 38 family-profile robots (brief 04) | Robot talks out of the box; optional plan possible |
| B. No gateway | None | Owner must paste their own API key or use owner mode before the robot talks |

**Recommendation.** Yes, small and capped, after week 11 measures the real cost per day. Whether a bundled capped plan counts as reselling under Anthropic's Commercial Terms is in the letter ([ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md)).

**If not decided by month 4.** The spec's date is "before launch pricing". The ten-unit alpha (weeks 13-16) ships with "bring your own key" only.

### 8. Reachy Mini brain-adapter experiment

**The question.** In month 4, build a body adapter so Risha's brain runs on Reachy Mini Wireless (4 GB, public API only), to measure whether owners keep using it after six months, before paying for tooling?

| Option | Money | Weeks |
|---|---|---|
| A. Run it | Not costed in the sources; Reachy Mini Wireless is USD 499 per unit (brief 06 listing) | Month 4, optional |
| B. Skip | None | None |

**Recommendation.** Yes, if the team has slack after demo day. Retention is the number tooling money depends on.

**If not decided by month 4.** Tooling decisions are made without retention data.

### 10. First markets and the counsel budget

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

**The question.** Fund the month-4 costed plan for room-to-room navigation, or sell the first batch as a one-surface robot (one desk or one floor, line of sight to its pad)?

| Option | Money | Weeks |
|---|---|---|
| A. Fund the plan | Not costed yet; the plan itself is the month-4 deliverable | Month 4 for the plan |
| B. One-surface robot | None | None |

**Recommendation.** Sell the founders' batch as one-surface, as day-one scope already says, and fund the plan so the second batch can do more.

**If not decided by month 4.** The founders' batch is one-surface by default.

### 12. Head revision

**The question.** Keep the fixed bill for good, or plan a moving bill once barge-in (talking over the robot while its servos move) is proven?

| Option | Money | Weeks |
|---|---|---|
| A. Keep the fixed bill | None | None |
| B. Plan a moving bill | Not costed in the sources | After the week-4 barge-in test |

Revision B already changed the bill: its tip now carries a soft silicone cap so the knock stays gentle. A moving bill would need the knock re-checked.

**Recommendation.** Keep the fixed bill for the founders' batch; reopen after real-home use.

**If not decided by month 6.** The head shell is tooled as it is.
