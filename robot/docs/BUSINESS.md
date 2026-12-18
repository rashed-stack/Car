# Business: price, unit economics and cash

**What this means for you.**
- At USD 1,499, each robot leaves about **USD 464** after materials, factory, freight and the per-unit costs below (31% of price, middle case). The range is USD 367-528, depending on freight and duty. All of these are estimates.
- Before the first sale you need roughly **USD 270,000-620,000 of outside spend** (tooling, certification, builds, design help, fixtures; brief 05 estimate), plus the team. At USD 464 a robot, that is about 580-1,340 robots to earn it back (our arithmetic on those estimates).
- We never pay for an owner's Claude use out of the hardware price. Owners pay for their own brain. That is what keeps the numbers from breaking (brief 05 section 7).
- The founders' batch is 200-300 robots at full price, built after the design is real. Engineering is never paid for from pre-orders.
- Revision C does not change the price or the production estimate. It adds two side edge sensors and their brackets to the prototype: parts USD 1,376.84 (was USD 1,360.84 in revision B), budget USD 1,580 for the first robot.

Every figure here is an estimate unless marked otherwise. Sources: [spec.json](../design/spec.json) `price`, `bom_production_estimate`, `brain.monthly_cost`; [MASTER_SPEC.md](../design/MASTER_SPEC.md) section 13; briefs [01](../research/01-market-and-competitors.md), [04](../research/04-claude-integration.md), [05](../research/05-regulatory-and-manufacturing.md). Parts detail: [BOM.md](BOM.md). Arithmetic marked "derived" is ours, on the spec's numbers; `check_docs.py` recomputes it.

## 1. Price

| Item | Value |
|---|---|
| Retail, sold direct | USD 1,499 (open decision) |
| What is in the box | Core, Glide undercarriage, pad, one battery pack, third-party certified adapter, two-year warranty |
| Materials at 1,000 units | USD 575 (estimate) |
| Multiple of materials | 2.61. Brief 05's rule for direct sales is 2.5-3 times; the floor would be USD 1,438 |
| Market band | Above the USD 600-1,000 band brief 01 recommends for a finished product; just under the USD 1,500-3,000 band where brief 01 says Sony and Amazon struggled |
| Subscription | None required. Optional plan about USD 19 a month, priced at stated cost |
| Cost-down path | About USD 500 materials at 5,000 units would allow about USD 1,299 at 2.6 times (estimate) |

## 2. Unit economics at USD 1,499

| Line (USD per robot) | Low freight (10%) | Middle (20%) | High (35%) |
|---|---:|---:|---:|
| Materials | 575 | 575 | 575 |
| Assembly and test | 9 | 9 | 9 |
| Factory margin | 58 | 58 | 58 |
| **Ex-works** | **642** | **642** | **642** |
| **Landed** (freight, duty, tariff) | **706** | **770** | **867** |
| Payment fees (3%) | 45 | 45 | 45 |
| Warranty and returns reserve (6%) | 90 | 90 | 90 |
| Fulfilment | 25 | 25 | 25 |
| Support | 15 | 15 | 15 |
| Security updates, 5 years | 90 | 90 | 90 |
| **Contribution** | **528 (35%)** | **464 (31%)** | **367 (24%)** |

### At USD 1,399 (spec `price.contribution_usd_at_1399`)

With fees and warranty at the same percentages (USD 42 and 84) and the other per-unit lines unchanged, contribution is USD 437 / 373 / 276 at low, middle and high freight (revision B puts these figures in the spec; they match our earlier arithmetic). The multiple is 2.43, under the 2.5 floor.

### The prototype is not the product

The first hand-built robot costs USD 1,376.84 in parts (budget about USD 1,580 for the first robot, the parts plus 15%, rounded to USD 10). The production estimate is lower because it assumes a Compute Module in place of the Raspberry Pi, custom boards, volume servo prices and moulded plastics.

## 3. The founders' batch

The first 200-300 units, at the same price. Shells are dyed MJF nylon (a 3D-printing process), with a flame-rated battery-bay liner and electronics tray. Steel tooling comes only after the return rate is measured. They are sold only when built with production-intent parts, only into certified regions, and only to adults. Engineering is never funded from pre-orders.

| Founders' batch | 200 units | 300 units |
|---|---:|---:|
| Revenue at USD 1,499 | 299,800 | 449,700 |
| Contribution at USD 464 (middle) | 92,800 | 139,200 |
| Cash tied up at landed cost USD 706-867 (spec `price.founders_batch_inventory_cash_usd`) | 141,200-173,400 | 211,800-260,100 |

Caution: the spec's landed cost assumes 1,000 units with moulded parts. Printed shells for the founders' batch are not costed in the spec, so the batch's real unit cost is likely higher. Get quotes.

## 4. One-off costs to reach sale

| Item | Estimate (USD) | Source |
|---|---|---|
| Injection tooling, 15-part shell | 40,000-120,000; 30-45 days to first shots, then 2-4 weeks of tuning | Brief 05 |
| Certification, US + EU + UK | 50,000-110,000; about 3-4 months | Brief 05 |
| Certification including the Gulf | 60,000-130,000 | Brief 05 |
| Own battery cartridge testing (if chosen) | 11,000-17,000 (unverified) | Spec, open decision |
| Prototype, alpha and beta builds (about 110 units) | 110,000-200,000 | Brief 05 |
| Outside design and engineering help | 40,000-120,000 | Brief 05 |
| Fixtures, packaging, reliability rigs | 20,000-50,000 | Brief 05 |
| **Outside spend before inventory** | **270,000-620,000** | Brief 05 |
| Team, 4-6 people for 18-24 months | 0.8M-2.5M at Western rates | Brief 05 |
| Security updates | Reserved per unit (USD 90 for 5 years) rather than up front | Spec |
| Product liability insurance | 5,000-15,000 a year | Brief 05 |

Payback of outside spend at USD 464 a robot (derived): about 580 robots at the low end, about 1,340 at the high end, before the team's cost.

## 5. Running costs after launch

| Item | Estimate | Source |
|---|---|---|
| Owner's Claude usage | Paid by the owner: about USD 6 a month typical with on-device speech, USD 12-20 with cloud voice. Not our cost | Spec, brief 04 |
| Our gateway (only if we run the starter allowance and optional plan) | Running cost not given in the sources. API spend caps: Build tier USD 1,000 a month, about 38 family-profile robots; ask for a higher tier before a pilot that size | Spec, brief 04 |
| Starter allowance | USD 5 of usage in the first 14 days per robot (recommended, founder decision) | Spec |
| Updates, accounts, telemetry | USD 1-3 a month per robot (brief 05). The USD 90 five-year reserve covers USD 1.50 a month; at USD 3 a month the five years cost USD 180, and the middle case loses USD 90 a robot (see below) | Brief 05; our arithmetic |
| EU authorised representative | EUR 500-2,000 a year | Brief 05 |
| WEEE and recycling registration | EUR 1,000-3,000 per country per year | Brief 05 |
| Insurance | USD 5,000-15,000 a year | Brief 05 |
| Spares | Packs, spare servos and second-colour shells are sold | Spec |

**If running costs reach the top of brief 05's range.** The spec reserves USD 90 per robot for five years of updates, accounts and telemetry, which is USD 1.50 a month (derived). Brief 05 puts these costs at USD 1-3 a month, so the reserve covers the lower half of that range only. At USD 3 a month (USD 180 over five years) the middle case leaves USD 374 a robot at USD 1,499 (25%), and USD 283 at USD 1,399 (our arithmetic). Raising the reserve to USD 180 would need a spec change (`price.per_unit_usd`); it is proposed in `review/body/SPEC_CHANGES_PROPOSED.md` (P20).

## 6. Cash need by phase

The twelve-week prototype is the spec's plan; the later phases are brief 05's staged plan. Outside spend only, not salaries.

| Phase | Time | Outside cash (estimate) | Exit |
|---|---|---|---|
| Twelve-week prototype (spec) | 12 weeks | About USD 1,580 for the robot, plus about USD 1,337 for the Wade prototype parts and about USD 150 of GPU time | Demo day (M5) |
| Second unit, week 11 (spec plan; three-person team only) | Weeks 11-12 | About USD 1,376.84 in parts, about USD 1,580 with 15% contingency (the same parts list again; the first robot's spares do not cover it) | A second person builds from the assembly guide |
| Bench and test equipment for the twelve weeks | Weeks 1-9 | Not priced in the spec or the briefs: force plate, sound meter, logic analyser, tilting board, flex-rig drive, Micro-Fit 3.0 sample (list in [BUILD_GUIDE.md](BUILD_GUIDE.md) section 2). Buy or borrow; get prices in week 0 | The bench gates and the safety week |
| Proof of concept, 1-2 units (brief 05) | 2-3 months | USD 5,000-15,000 | Works, talks, docks |
| Alpha, 10 units, lent not sold | 3-4 months | USD 30,000-70,000 | 10 homes for 4 weeks, failure log |
| Beta, 100 units, sold to adults in certified regions | 6-8 months | USD 170,000-350,000 | Return and repair rates measured |
| Production, 1,000-5,000 units | 6-9 months | USD 90,000-240,000 of one-off costs plus USD 0.5M-3M of inventory | Yield above 95%, repairs under 10% |

How the twelve-week figure relates to brief 05's proof-of-concept row: the spec's plan costs about USD 3,050 of parts and GPU time for one robot, the Wade parts and the leg computing, or about USD 4,650 with the second unit. That is below brief 05's USD 5,000-15,000 for a 1-2 unit proof of concept because the spec's figure leaves out the unpriced bench equipment, shipping and rework (our arithmetic; both are estimates). Budget toward the brief 05 range.

End to end, brief 05 estimates 17-24 months and roughly USD 0.3M-0.7M of outside spend before inventory. In the spec, the founders' batch (200-300) sits in the beta-to-production step.

## 7. Assumptions that would break this

| Assumption | If it fails |
|---|---|
| Freight, duty and tariff stay inside 10-35% | Brief 05 calls US tariffs on China-made goods volatile. At the high case, contribution is already down to USD 367 |
| Servo and hub-motor volume prices (USD 14, 20 and 24 each, assumed) | These are the largest unverified lines. Quotes for the six largest lines are due in weeks 13-16 |
| Returns and warranty stay within 6% | Brief 05: plan 5-10% returns and 5-15% first-year repairs for a servo-heavy robot |
| Owners pay for their own Claude use | If we paid, a heavy user would consume the whole hardware margin within a year (brief 05). The spec's heavy-use profile is about USD 153 a month |
| Anthropic accepts owner mode and a capped plan through our gateway | If not, product mode with the owner's own key still works; marketing changes. See [ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md) |
| It is not classed as a toy | Toy testing, child-privacy law and a stricter cyber class (brief 05) |
| A certified battery path | Own cartridge testing about USD 11,000-17,000 (unverified) and 6-8 weeks |
| Volume of low thousands in year one | Brief 01's expectation. One-off costs are spread over fewer units if sales are lower |
| Price holds at USD 1,499 above the recommended band | If the market will not pay, USD 1,399 drops contribution to about USD 373 (spec) and goes under the 2.5 floor |
