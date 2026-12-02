# Founder decisions

**What this means for you.** Twelve questions are open in the design (spec `open_decisions`, MASTER_SPEC section 17). Three of them block week 1 and need an answer before work starts: the week-12 proof (1), who asks Anthropic about owner mode (2), and how the leg track gets its computing (3). The other nine have a latest date, set by when the plan needs the answer. For each one below: the question, the options with money and weeks, a recommendation, and what happens if nobody decides.

Sources: [spec.json](../design/spec.json), [MASTER_SPEC.md](../design/MASTER_SPEC.md) sections 8, 9, 10, 13, 14, 17, research briefs [01](../research/01-market-and-competitors.md), [04](../research/04-claude-integration.md), [05](../research/05-regulatory-and-manufacturing.md), [06](../research/06-actuator-and-price-spot-check.md), and the simulation report [SIM_REPORT.md](../sim/SIM_REPORT.md). The spec does not give a deadline for each decision; the "decide by" dates below are read from the twelve-week plan (see [SPEC_ISSUES.md](SPEC_ISSUES.md), item 1). Money figures are estimates unless a source says otherwise. Where the sources give no figure, this document says so instead of guessing.

## Summary

| # | Decision | Decide by | Recommendation |
|---|---|---|---|
| 1 | Is the week-12 film (duck glides, docks, talks; legs in simulation and one leg on a rig) the first public proof? | Before week 1 | Yes |
| 2 | Owner mode at launch, and who sends the written question to Anthropic | Week 1 | Accept typed/SSH-only owner mode; the founder sends the letter in week 1 |
| 3 | Leg-track computing: rent GPU time or buy a workstation | Week 1 | Rent |
| 4 | Name: confirm Risha and commission the trademark search | Week 6 (before the week-10 shell and anything printed) | Confirm Risha, search all five names |
| 5 | Wade mass: accept 2.66 kg with six STS3250, or fund a lighter walking duck | Week 6 (before leg hardware is built) | Accept 2.66 kg for the prototype, gated by the leg rig |
| 6 | First markets and counsel budget | Week 10 (counsel review of the look) | EU first, as brief 05 advises |
| 7 | Run a gateway at launch? | Week 11 (real cost per day is measured) | Yes, small and capped |
| 8 | Production battery: own cartridge or catalogue certified pack | Month 4 (spec) | Get both quotes; lean to the catalogue pack |
| 9 | Reachy Mini brain-adapter experiment in month 4 | Month 4 | Yes, if the team has slack after demo day |
| 10 | Navigation: fund the month-4 navigation plan, or sell a one-surface robot | Month 4 | Sell one-surface first; fund the plan |
| 11 | Price (USD 1,499, 1,399, or wait for USD 500 materials) and founders' batch size (200-300) | Month 4, before any pre-sale | USD 1,499, 200 units |
| 12 | Head revision: fixed bill for good, or plan a moving bill | After barge-in is proven (week 4), before tooling | Keep the fixed bill for the founders' batch |

---

## The three that block week 1

### 1. Is the week-12 film an acceptable first public proof?

**The question.** The week-12 film shows the real duck sitting, standing, gliding on wheels, docking and talking, plus the legs walking in simulation and one physical leg on a test rig. It does not show the physical robot walking. Is that enough as the first public proof?

| Option | Money | Weeks | What you get |
|---|---|---|---|
| A. Accept the film as planned | Inside the first-robot budget of about USD 1,565 plus the leg-track parts (Wade prototype parts about USD 1,337, estimate, STS3250 price unverified) | Demo at week 12 | A finished wheeled duck. First free steps on hardware are estimated for weeks 18-22 (gate L3) |
| B. Physical walking must come first | The base design changes; no costed plan exists in the sources | Unknown. The engineering judge put the chance of a walking demo at week 12 at about one in three | Possibly a walking duck; very likely no finished wheeled product at week 12 |

**Recommendation.** Option A. Nothing is thrown away: the duck, the brain and the keel are the same for both bodies, and the leg track runs alongside. The risk register's early test for "no legs is not enough wow" is a week-9 test with ten people (see [RISKS.md](RISKS.md)).

**Note.** The spec also says legs are not mentioned in public until gate GL5 (robust flat-floor walking, estimated months 6-9). That conflicts with showing simulated legs in a public film. Decide which rule wins (see [SPEC_ISSUES.md](SPEC_ISSUES.md), item 2).

**If not decided by week 1.** The team starts the wheeled mule in week 2 by default. Changing to "walking first" later wastes the mule and chassis work.

### 2. Owner mode at launch, and who sends the written question

**The question.** "Owner mode" lets an owner run their own Claude account on the robot (see [PRD.md](PRD.md)). Anthropic has not confirmed in writing that the sign-in flow or a voice front end driving the owner's session is allowed (brief 04, unverified). Do we accept that owner mode ships only for developers, signed in through a terminal over SSH and driven by typing or the Claude app, until Anthropic answers? And who sends the question?

| Option | Money | Weeks | Effect |
|---|---|---|---|
| A. Accept SSH-only owner mode; send the letter in week 1 | None beyond your time | Letter drafted in [ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md); the reply time is not known | Product mode (our API-key agent) ships regardless; owner mode is typed and app-driven for developers; marketing waits |
| B. Wait for the answer before building owner mode | None | Owner mode slips by however long the reply takes | Loses the week-5 milestone M2, which requires both modes |

**Recommendation.** Option A, and the founder sends the letter: it is a commercial relationship, not an engineering ticket. Never build a "Sign in with Claude" screen, and never say "sign in with your Claude account" in marketing until the answer is in writing (spec `brain.mode_notes`).

**If not decided by week 1.** The week-1 plan includes the written question. Without it the answer arrives later than the alpha decision (weeks 13-16), and owner mode stays developer-only into the first sale.

### 3. Leg-track computing: rent or buy

**The question.** The Wade legs learn to walk in simulation. Training needs a GPU. Rent time, or buy one workstation?

| Option | Money | Weeks | Notes |
|---|---|---|---|
| A. Rent GPU time | About USD 150 (estimate, spec) | Available in days | Brief 02: a usable gait takes 1-2 hours on one GPU (Microduck's README). An independent reproduction reports about 40 hours for one "paper-scale" run on one high-end card |
| B. Buy a workstation | Not priced in our sources; get a quote | Delivery time unknown | Brief 02 lists "one GPU workstation" in a reference budget |

**Recommendation.** Rent for the twelve weeks. Revisit if training runs become daily after week 12 (weeks 16-22 plan a daily train-and-try cycle). No GPU is needed for the wheeled robot.

**If not decided by week 1.** The week-1 leg task (reproduce an open duck gait in simulation) cannot start, and gate L2 at week 12 is at risk. The simulation builder's learning scaffold runs on a CPU but no walking policy has been trained ([sim/wade_rl/](../sim/wade_rl/)).

---

## The others, in date order

### 4. Name: confirm Risha and commission the trademark search

**The question.** Keep "Risha" (Arabic for "feather; also a quill")? Alternates: Wanis, Sila, Taj, Labib. See [NAME.md](NAME.md).

| Option | Money | Weeks |
|---|---|---|
| A. Confirm Risha and search all five names now | Search cost not in our sources; get a quote from counsel | Search lead time not in our sources |
| B. Pick an alternate | Same search cost | Same |

**Recommendation.** Confirm Risha and search all five at once, so a fallback is ready.

**If not decided by week 6.** The week-10 looks-like shell, any printed matter and the week-12 film carry an unchecked name. The risk register calls an injunction "fatal".

### 5. Wade mass: accept 2.66 kg, or fund a lighter walking duck

**The question.** With the duck on top, the Wade leg kit makes a 2.66 kg robot (hard cap 2.80 kg). That is above the 2.1 kg at which hobby-servo walking has been shown (brief 02). Six STS3250 servos carry it.

| Option | Money | Weeks |
|---|---|---|
| A. Accept 2.66 kg with six STS3250 | STS3250 lines in the Wade prototype list: 8 servos (six plus two spare) at USD 110 = USD 880 (unverified; brief 02 range USD 97-125). The open decision text quotes USD 660-880 | Leg rig gate L1 at week 8 |
| B. Fund a lighter walking duck (audio in the chest, Compute Module in place of the Pi 5) | Not costed in the sources | Not planned; adds design work before the legs are drawn |

The listing check (brief 06) agrees with the spec's STS3250 torque and mass; the supply range is still listed as 6-12 V against a full pack at 12.6 V, which the bench must settle. The simulation found the capped knee has 4.5 times its static load on the single-leg rig (pass rule 2.5) ([SIM_REPORT.md](../sim/SIM_REPORT.md)); not tested on hardware.

**Recommendation.** Option A for the prototype; let the single-leg rig (L1) and the week-13 weigh-in (GL2) decide. The named savings (Compute Module 25 g, drop the pelvis shroud 40 g, nylon leg frames 30 g, all estimates) are the first fallback.

**If not decided by week 6.** One leg and the rig are printed in week 6 around the STS3250. Changing after that re-does the leg CAD.

### 6. First markets and the counsel budget

**The question.** Certify the EU first, as brief 05 advises (the Gulf and UK then follow largely on the same reports), or sell a US developer batch first?

| Option | Money (estimates, brief 05) | Time (estimates) |
|---|---|---|
| A. EU first | CE radio, EMC, safety, RF exposure EUR 10,000-25,000; EN 18031 cybersecurity EUR 6,000-15,000 plus notified body EUR 3,000-8,000 if needed; EU representative EUR 500-2,000 a year; WEEE registration EUR 1,000-3,000 per country per year | 4-8 weeks testing, plus 3-6 (+4-8) for EN 18031 |
| B. US developer batch first | FCC with a pre-certified radio module USD 3,000-10,000 | 2-4 weeks |
| Both plus UK | About USD 50,000-110,000 for US + EU + UK | About 3-4 months |

Counsel fees are not priced in the sources. Brief 05 says to book a product-compliance lawyer and a test-lab scoping call before the design freezes.

**Recommendation.** EU first, as brief 05 advises, with a counsel budget agreed before the week-10 look review. See [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md).

**If not decided by week 10.** The week-10 design-rights review and the toy-classification opinion have no lawyer, and the alpha (weeks 13-16) cannot be lent out under a privacy notice and impact assessment.

### 7. Do we run a gateway at launch?

**The question.** A gateway is our own server that holds our Anthropic API key and meters use. It is needed for the USD 5 starter allowance (so the robot talks in its first five minutes) and the optional USD 19-a-month plan. It is the only recurring cost we would carry.

| Option | Money | Effect |
|---|---|---|
| A. Run a gateway | Running cost not given in the sources. Our API organisation starts on an evaluation tier; the Build tier caps spend at USD 1,000 a month, about 38 family-profile robots (brief 04) | Robot talks out of the box; optional plan possible |
| B. No gateway | None | Owner must paste their own API key or use owner mode before the robot talks |

**Recommendation.** Yes, small and capped, after week 11 measures the real cost per day. Whether a bundled capped plan counts as reselling under Anthropic's Commercial Terms is in the letter ([ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md)).

**If not decided by week 11.** The ten-unit alpha (weeks 13-16) ships with "bring your own key" only.

### 8. Production battery

**The question.** Our own 3S cartridge built by a pack maker, or a catalogue certified 3S smart pack with the battery bay redesigned around it?

| Option | Money | Weeks |
|---|---|---|
| A. Own cartridge | About USD 11,000-17,000 of pack testing (unverified). Brief 05 lists UN 38.3 at USD 5,000-7,000 (4-6 weeks) and IEC 62133-2 at USD 6,000-10,000 (6-8 weeks) | 6-8 weeks of testing |
| B. Catalogue certified pack | Brief 05: an off-the-shelf certified pack avoids roughly USD 25,000-35,000 of pack testing (unverified). Bay redesign cost not in the sources | Bay redesign time not in the sources |

**Recommendation.** Ask two pack makers for quotes and order one catalogue pack sample (the risk register's test). Lean to the catalogue pack: it also answers the EU rule that end users can replace the battery (from 2027-02-18, unverified, confirm with counsel).

**If not decided by month 4.** Battery testing becomes the longest item before certification and holds up the founders' batch.

### 9. Reachy Mini brain-adapter experiment

**The question.** In month 4, build a body adapter so Risha's brain runs on Reachy Mini Wireless (4 GB, public API only), to measure whether owners keep using it after six months, before paying for tooling?

| Option | Money | Weeks |
|---|---|---|
| A. Run it | Not costed in the sources; Reachy Mini Wireless is USD 499 per unit (brief 06 listing) | Month 4, optional |
| B. Skip | None | None |

**Recommendation.** Yes, if the team has slack after demo day. Retention is the number tooling money depends on.

**If not decided by month 4.** Tooling decisions are made without retention data.

### 10. Navigation

**The question.** Fund the month-4 costed plan for room-to-room navigation, or sell the first batch as a one-surface robot (one desk or one floor, line of sight to its pad)?

| Option | Money | Weeks |
|---|---|---|
| A. Fund the plan | Not costed yet; the plan itself is the month-4 deliverable | Month 4 for the plan |
| B. One-surface robot | None | None |

**Recommendation.** Sell the founders' batch as one-surface, as day-one scope already says, and fund the plan so the second batch can do more.

**If not decided by month 4.** The founders' batch is one-surface by default.

### 11. Price and founders' batch size

**The question.** USD 1,499, USD 1,399, or hold the launch until materials reach about USD 500? And 200 or 300 units in the founders' batch?

| Option | Multiple of materials (USD 575) | Contribution per unit (spec) |
|---|---|---|
| USD 1,499 | 2.61 | USD 528 / 464 / 367 at 10% / 20% / 35% freight and duty (35% / 31% / 24%) |
| USD 1,399 | 2.43, under brief 05's 2.5 floor | Not given in the spec |
| Wait for about USD 500 materials | Spec: about USD 1,299 at 2.6 times, at 5,000 units (estimate) | Needs volume first |

**Recommendation.** USD 1,499 and 200 units, sold only after units are built with production-intent parts, only into certified regions, to adults. Engineering is never funded from pre-orders. See [BUSINESS.md](BUSINESS.md).

**If not decided by month 4.** Volume quotes (weeks 13-16) cannot be turned into a launch plan.

### 12. Head revision

**The question.** Keep the fixed bill for good, or plan a moving bill once barge-in (talking over the robot while its servos move) is proven?

| Option | Money | Weeks |
|---|---|---|
| A. Keep the fixed bill | None | None |
| B. Plan a moving bill | Not costed in the sources | After the week-4 barge-in test |

**Recommendation.** Keep the fixed bill for the founders' batch; reopen after real-home use.

**If not decided before tooling.** The head shell is tooled as it is.
