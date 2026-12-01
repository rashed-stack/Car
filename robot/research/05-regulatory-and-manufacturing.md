# 05. Regulatory and manufacturing: what it takes to sell and build the robot legally

Research date: 2026-11-30. Costs are in the currency shown, as seen on that date. This is an engineering brief, not legal advice: book a product-compliance lawyer and a test-lab scoping call before the design freezes.

**How this was checked.** Web access was partial. Sixteen web searches ran and returned summaries; then the shared search budget for this session ran out, so six planned searches (Gulf G-Mark detail, US state AI-companion laws, UK PSTI, CPSC, EU toy grey-zone guidance, ISO 13482) never ran. Direct page fetches were DNS-blocked for every host tried (ul.com, gov.uk, artificialintelligenceact.eu, predictabledesigns.com), so nothing was read in full. Markers:

- **[S]** confirmed today through search-result summaries of the cited pages.
- **[M]** from memory, not re-checked today. Treat as unverified until confirmed.
- **(est.)** my engineering estimate. **(unverified)** specifically doubtful.

**Second pass (fact check, 2026-11-30).** A second reviewer tried to re-verify the claims that most affect design, cost and legality. Web search was not available (the session's search budget was already used up). Page fetches failed for eur-lex.europa.eu and www.federalregister.gov, so no legal text was opened; only platform.claude.com and github.com were reachable. Result: the Claude list prices, the two Cyber Resilience Act dates and the CRA product-class list were confirmed; six items were corrected; every other checked claim could not be re-opened and now carries **(unverified)** after its original marker. "Matches memory" means the reviewer's recollection of the legal text agrees, which is weaker than reading it. **[confirmed]** means read at a source in the second pass. Details are in the Verification log at the end.

## 1. Headline findings

1. **The EU is the hard market and its deadlines cluster around our launch window.** Radio cybersecurity (EN 18031) has applied since 2025-08-01 [S] (unverified). AI Act transparency since 2026-08-02 [S] (unverified). Cyber Resilience Act (CRA) incident reporting since 2026-09-11 [confirmed]. Machinery Regulation from 2027-01-20 [S] (unverified). User-removable batteries from 2027-02-18 [S] (unverified). Full CRA from 2027-12-11 [confirmed]. A robot shipping in 2027-28 must meet all of them. The four unverified dates match the second reviewer's memory of the legal texts but were not re-read.
2. **Do not become a toy.** Toy or children's-product status adds third-party toy testing, COPPA, the child-access clauses of EN 18031-2, a stricter CRA class [confirmed], and from 2030 a mental-health assessment for AI toys [S] (unverified). A cute duck can be classed as a toy whatever the label says. The defence is an adult product in fact: an 18+ account requirement, adult price, adult channels.
3. **Two buying decisions remove most radio and battery lab cost.** Pre-certified radio modules bring FCC work to about $3,000-10,000 instead of $20,000-40,000 [S] (unverified). An off-the-shelf certified battery pack avoids roughly $25,000-35,000 of pack testing [S for the component figures] (unverified). These are undated vendor-guide figures that the fact check could not re-open; get two lab quotes before relying on them.
4. **Do not infer emotion from faces or voices.** In the EU that is a high-risk AI use, and it is banned outright at work and in education [S] (unverified; matches memory). Systems that infer mood from text rather than biometric data fall outside the ban [S] (unverified); whether a transcript of speech is treated the same way needs a lawyer's view. Tone of voice is biometric data, so inferring mood from how something is said is covered; only inference from the words alone is the open question (from memory, unverified).
5. **Certification for US + EU + UK is about $50,000-110,000 and 3-4 months (est.).** Kuwait, UAE and Saudi add about $8,000-20,000, mostly paperwork on top of the EU reports (est.).
6. **Injection tooling for a 15-part shell is about $40,000-120,000 and 4-7 weeks (30-45 days) to first shots, then 2-4 weeks of tuning (est.).** [corrected: this line said 5-8 weeks, which contradicted the 30-45 days in section 5.1; both are estimates]
7. **A one-time hardware price cannot pay for monthly cloud AI.** Owner-paid Claude plus a paid voice tier is the only structure that survives; see section 7.

## 2. Regulatory map

### 2.1 European Union

| Rule | What it means in practice | Date | Cheaper by design |
|---|---|---|---|
| Radio Equipment Directive 2014/53/EU (CE mark) | Covers safety, EMC and radio for the whole robot. Typical standards: EN 62368-1 (safety), EN 301 489-1/-17 (EMC), EN 300 328 and EN 301 893 (2.4/5 GHz), EN 62311 (RF exposure) [M]. Self-declaration is allowed when harmonised standards are fully applied [M] | In force | Pre-certified module used exactly as its grant describes; reuse the module's radio reports and test only the finished product's emissions, EMC and safety [M] |
| RED cybersecurity, Delegated Reg. 2022/30, EN 18031-1/-2/-3 | Network protection, privacy, fraud. Standards were cited on 2025-01-30 **with restrictions**: if the user may skip setting a password, or the product relies on the toy/childcare access-control clauses, the standard no longer gives presumption of conformity [S] and a notified body is needed [M] (unverified: Implementing Decision 2025/138 could not be re-opened. It matches the reviewer's memory, which adds a third restriction on part of the secure-update clause of EN 18031-3; Part 3 applies only to equipment that can move money, so keep payment functions off the device) | Applies since 2025-08-01 [S] (unverified; matches memory) | Unique per-device credentials, no "skip password" path, signed OTA updates, no open debug ports; stay out of the toy clauses |
| Cyber Resilience Act 2024/2847 | Report actively exploited vulnerabilities and severe incidents now, for products already on the market too: early warning within 24 hours of becoming aware, notification within 72 hours, final report within 14 days of a fix (vulnerability) or one month (incident) [confirmed]. Fines to EUR 15M or 2.5% of turnover [S] (unverified; matches memory of Art. 64). Micro and small enterprises cannot be fined for missing the 24-hour early-warning deadline (Art. 64(10)(a)) [confirmed]; every other duty and fine still applies. From 2027: secure-by-default, SBOM, free security updates for a support period of at least 5 years, and longer when the product is expected to stay in use longer; the Commission's guidance says five years is not the default [confirmed]. "Smart home general purpose virtual assistants" and internet-connected toys with social interactive features sit in "important class I" [confirmed]. The Commission's March 2025 draft description of the first is "internet-connected products with digital elements that process natural language prompts allowing users to interact with the assistant and control connected devices in residential settings", smart speakers included (draft text; the final Implementing Regulation 2025/2392 was not read). Class is decided by core functionality, so a talking robot sold as a controller of home devices would fit, while one that only offers device control as an optional add-on may not (unverified, get an opinion). A class I product may self-assess only if it applies a harmonised standard covering its core functionality; otherwise a notified body is required [confirmed] | Reporting 2026-09-11; full 2027-12-11 [confirmed] | Build to EN 18031 now; keep an SBOM from day one; budget at least 5 years of update infrastructure per unit; decide early whether smart-home control is a core function, because that sets the CRA class |
| AI Act 2024/1689 | Tell people they are talking to an AI; machine-readable marking of synthetic output (Art. 50(2)) [S]. Emotion recognition from biometric data is Annex III high-risk and prohibited at work and school [S] (unverified; matches memory of Art. 3(39), Art. 5(1)(f) and Annex III point 1(c)). No manipulation exploiting age or vulnerability (Art. 5) [M]. AI that is a safety component of a toy becomes high-risk [M]. Anthropic carries the model-level duties; we are the provider of the robot system [M] | Art. 50 from 2026-08-02; Annex III high-risk 2027-12-02; product-embedded high-risk 2028-08-02 (Digital Omnibus, OJ 2026-07-24) [S] (unverified: the three dates match the reviewer's memory of the May 2026 political agreement; the OJ publication date is later than that memory and no source could be opened) | Spoken and in-app AI disclosure; no face or voice emotion inference; take legal advice on face recognition of household members |
| Toy Safety Directive 2009/48/EC, replaced by Reg. 2025/2509 | A toy is anything designed or intended, exclusively or not, for play by under-14s [M] (unverified; matches memory). Classification looks at play value, appearance, price, channel and marketing, not only the label [M] (unverified). If a toy: EN 71-1/-2/-3 and EN IEC 62115 [M]; the new regulation adds a digital product passport and a mental-health assessment for connected and AI toys [S] (unverified) | New regulation in force 2026-01-01, applies 2030-08-01 [S] (unverified; matches memory) | Stay out: adult account, adult marketing, no toy retail. Still design to toy-grade mechanical rules (section 4) |
| Machinery Regulation 2023/1230 | Excludes household appliances, audio/video and IT equipment insofar as they fall under the Low Voltage Directive or RED [S] (unverified; matches memory of Art. 2(2)). A Wi-Fi home robot can argue it is excluded (unverified, get an opinion) | 2027-01-20 [S] (unverified; matches memory) | Do an ISO 12100-style risk assessment anyway; it also serves the next row |
| General Product Safety Reg. 2023/988 | Written risk analysis including cyber and "evolving, learning" behaviour; an EU-based responsible person; accident reporting [M] | Since 2024-12-13 [M] | Appoint an EU authorised representative, about EUR 500-2,000 per year (est.) |
| LVD 2014/35/EU, EMC Directive | Apply to the mains adapter and any dock without a radio [M] | In force | USB-C input; ship a third-party certified adapter or none |
| RoHS, REACH, WEEE, packaging | Restricted substances file; producer registration and recycling fees per member state before the first sale; packaging rules (Reg. 2025/40 from 2026-08-12) [M] | In force | Launch in 2-3 member states first; about EUR 1,000-3,000 per country per year (est.) |
| Battery Regulation 2023/1542 | Portable batteries must be removable and replaceable **by the end user** with commercially available tools, no heat or solvents [S] (unverified; matches memory of Art. 11); spare packs available 5 years after the last unit [M]. Delegated Reg. 2026/1770 added narrow derogations (wet-use devices, some wearables, toys where size or nature requires) [S] (unverified: this act is later than the reviewer's memory and could not be opened); none fits us. The design conclusion does not depend on it: from memory, the derogations already in Art. 11(2) only move replacement from the end user to an independent professional; they do not make the battery non-replaceable (unverified) | Art. 11 from 2027-02-18 [S] (unverified; matches memory); label 2026-08-18, QR code 2027-02-18 [M] | A clip-in or two-screw pack, no glue, no software pairing. A standard certified pack format (as Microduck does with NP-F) solves this and the lab cost together |
| GDPR, Data Act | Lawful basis; explicit consent for face or voice recognition (Art. 9); a DPIA; child consent age 13-16 by country (Art. 8) [M]. Data Act: owner access to device data by design for products placed after 2026-09-12 [M] | In force | Templates and memory stored on the device; hardware mic and camera cut-off with a hard-wired LED; no child profiles |
| Product Liability Directive 2024/2853 | Software and AI are "products"; missing security updates can be a defect [M] | Products placed after 2026-12-09 [M] | Product liability insurance, about $5,000-15,000 per year (est.) |

### 2.2 United States

| Rule | What it means in practice | Cheaper by design |
|---|---|---|
| FCC Part 15 | Subpart B (unintentional emissions) by Supplier's Declaration; Subpart C/E radios need certification unless a pre-certified module is used within its grant (same antenna, labelling "Contains FCC ID") [S] (unverified; matches memory of the FCC's module-integration guidance, KDB 996369). The finished robot still needs its own Subpart B emissions test. Two radios transmitting at once need a co-location check [M] | One module family; do not modify the antenna [S]. Check the lab is still FCC-recognised: the FCC moved in 2025 against labs controlled by "foreign adversaries" [M] (unverified) |
| CPSC | A children's product is one designed or intended primarily for age 12 or under (unverified; matches memory of the statutory definition, which also weighs packaging, marketing and how consumers commonly see the product): then third-party testing, a Children's Product Certificate, tracking label, lead and phthalate limits and ASTM F963-23 [M]. Any consumer product: duty to report hazards within 24 hours; Reese's Law (16 CFR 1263) for coin cells [M] | General-use adult product; no coin cells at all (use a supercapacitor for the clock) |
| COPPA (amended) | Effective 2025-06-23, compliance deadline 2026-04-22; separate parental consent before disclosing a child's data to third parties [S] (unverified: federalregister.gov could not be opened; dates and content match memory). Voiceprints and face templates count as personal information [M]. Triggered by child-directed services or actual knowledge of under-13 users. Caution (from memory, unverified): whether a service is "directed to children" is judged on subject matter, visual content, animated characters and marketing, not on the age gate alone, so a cute duck character needs adult-looking marketing as well as adult accounts | Adult-only accounts; adult-styled marketing and app; delete audio after transcription; no voiceprints of non-owners |
| UL 62368-1, UL 2054, IEC 62133-2 | Not federal law, but large retailers, marketplaces and insurers ask for a nationally recognised lab mark [M] | Listed external power supply; certified pack; decide on NRTL listing only when a retailer demands it |
| UN 38.3 | Mandatory to ship any lithium pack by air, sea or road. About 16 packs, 4-6 weeks, $5,000-7,000 [S] (unverified vendor figure). IATA 2026: packs shipped beside the equipment at 30% charge or less [M] (unverified) | Keep the pack under 100 Wh (ours is 36-72 Wh); buy a pack that already has the test summary |
| State law | Illinois BIPA: written consent for face geometry and voiceprints, private lawsuits at $1,000-5,000 per violation [M]. California SB 243 (companion chatbots, from 2026-01-01): AI disclosure, self-harm protocol, extra duties for known minors [M]. California SB-327: no shared default passwords [M]. Washington My Health My Data Act [M] | On-device recognition, opt-in, off by default; crisis-response behaviour in the system prompt |

### 2.3 United Kingdom

CE marking is accepted indefinitely for radio equipment, so no separate UKCA testing is needed [M]. The UK did not adopt EN 18031; instead the PSTI Act (in force 2024-04-29) requires no universal default passwords, a published vulnerability-reporting contact, and a stated security-update end date at the point of sale, with a statement of compliance in the box. Penalties reach GBP 10M or 4% of worldwide revenue [M]. (All of this paragraph so far is unverified: gov.uk was blocked in both passes. It matches the second reviewer's memory, including the indefinite CE recognition for radio equipment in Great Britain and the PSTI penalty ceiling, with up to GBP 20,000 a day for a continuing breach.) The ICO Children's Code applies to connected devices likely to be used by under-18s [M].

### 2.4 Gulf region

| Item | What it means in practice |
|---|---|
| GSO G-Mark, low-voltage regulation BD-142004-01 | Covers mains equipment (50-1,000 V AC). The robot runs below that, but its mains charger is in scope and chargers are on the list that needs a GSO notified body [M] (unverified). Ship a charger that already carries the G-Mark, with a Type G plug |
| GSO G-Mark, toys regulation BD-131704-01 | Applies only if the product is a toy (under 14) [M]. Another reason to stay adult |
| Kuwait, CITRA | Type approval is compulsory for ICT equipment. ETSI standards (EN 300 328, EN 301 893) are accepted and no local testing is required. File: request letter, specifications, manufacturer authorisation letter, declaration of conformity. Certificate valid 3 years. About 8 weeks per one consultancy [S] (unverified: citra.gov.kw not opened in the fact check; validity and lead time are single-source). Shipments may also need a KUCAS inspection report [M] |
| UAE, TDRA | Type approval through a TDRA-registered local entity; valid 3 years [S] (unverified; matches memory). Chargers fall under the ministry's ECAS scheme; UAE RoHS applies [M] |
| Saudi Arabia | The telecom regulator CST no longer issues wireless type-approval certificates; the route is an IECEE recognition certificate plus a CST certificate in the SASO SABER system [S] (unverified: ul.com blocked in both passes), then a shipment certificate per consignment [M] |

All three rest on the EU test reports, so do CE first. Budget $1,000-3,000 and 2-8 weeks per country for the radio type-approval filing through a local agent (est.), plus Arabic safety instructions [M]. [corrected: three such filings come to $3,000-9,000, less than the $8,000-20,000 used for the Gulf in the headline and in sections 3 and 5.4. The larger figure presumably also covers SABER and IECEE certificates, per-shipment certificates, samples and translation, but the brief never itemised it; neither figure is sourced, so ask a Gulf agent for an itemised quote before budgeting.]

## 3. Certification budget

| Item | Cost | Time | Basis |
|---|---|---|---|
| FCC with pre-certified modules | $3,000-8,000 (Predictable Designs); $4,900-10,000 (Compliance Testing) | 2-4 weeks | [S] (unverified), undated vendor guides |
| FCC, own radio design | $20,000-40,000 (Lantronix, older) | 6-10 weeks | [S] (unverified) |
| CE RED radio, EMC, safety, RF exposure | EUR 10,000-25,000 | 4-8 weeks | (est.); the one public figure found (EUR 1,500-3,000) looks too low |
| EN 18031 assessment | EUR 6,000-15,000; notified body adds EUR 3,000-8,000 | 3-6 weeks, +4-8 | (est.); labs publish no prices [S] |
| UN 38.3 | $5,000-7,000 | 4-6 weeks | [S] (unverified) Epec |
| IEC 62133-2 | $6,000-10,000 | 6-8 weeks | [S] (unverified) Epec, table layout ambiguous |
| UL 2054 pack listing | $15,000-20,000 | 10-12 weeks | [S] (unverified) Epec, same caveat |
| UL/ETL listing to UL 62368-1 | $10,000-25,000 plus factory inspections | 6-12 weeks | (est.) |
| RoHS and REACH screening | $1,000-3,000 | 1-2 weeks | (est.) |
| Toy testing (EN 71, EN 62115, ASTM F963) | $3,000-8,000, avoid | 2-4 weeks | (est.) |
| Bluetooth SIG qualification and listing | $2,760-11,040 | days | [M] (unverified). [corrected: the line said "if the logo is used". From the reviewer's memory of the SIG's licence terms, every product that uses Bluetooth must be qualified and listed, logo or not, even on a pre-qualified module; the module only removes the testing. The low figure is the SIG's reduced fee for companies under $1M revenue. Treat the line as mandatory if Bluetooth ships enabled] |
| Gulf approvals, three countries | $8,000-20,000 | 2-8 weeks each | (est.) |

Labs test production-equivalent units. Run a one-day pre-compliance emissions scan ($1,000-2,000, est.) at each prototype stage; servo PWM and long leg harnesses are classic radiated-emission failures.

## 4. Mechanical safety for a 2.5-4 kg walking robot

No consumer standard is written for small legged companions. ISO 13482 (personal care robots) gives the method, risk assessment by hazard, not numeric limits; a 2025 revision is reported (unverified). Borrow numbers from neighbours [M]:

| Hazard | Borrowed limit | Design response |
|---|---|---|
| Finger crush in a joint | ISO 13854: keep gaps above 25 mm, or closed. EN 71-1 hinge rule: a gap that admits 5 mm must also admit 12 mm | Covered joints or flexible boots; no scissoring links |
| Clamping force | ISO/TS 15066 adult hand limit 140 N quasi-static; no child data, so aim far lower | A 30 kg-cm (2.9 N-m) servo gives about 98 N at a 3 cm arm. Limit current in firmware, detect stalls within 100 ms, go limp on fault |
| Tip-over and falls | IEC 62368-1 and ASTM F963 use roughly 1 m drop tests | Cliff sensors, soft corners, pack survives a desk fall, limp-fall behaviour |
| Small parts, cords, sharp edges | EN 71-1 / ASTM F963 | No detachable part that fits the small-parts cylinder; radiused edges |
| Heat | IEC 62368-1 touch-temperature classes, about 48 C for held plastic (unverified) | Servo thermal derating; vents away from hands |
| Battery | IEC 62133-2 abuse tests | Tool-opened battery door, rigid pack shell, charge only on the dock between 0 and 45 C |
| Speed and mass | No fixed limit | Walk below 0.5 m/s; keep mass under 4 kg |

Write this up as the risk assessment file. The same document answers GPSR, RED Article 3.1(a), an insurer and a retailer.

## 5. Manufacturing path

### 5.1 Prototype and bridge processes (est. unless marked)

| Process | Use it for | Cost and lead time | Limits |
|---|---|---|---|
| FDM printing | Proof of concept, jigs | $1-5 material per part, hours | Layer lines, weak across layers, +/-0.3 mm |
| SLA resin | Cosmetic models, lenses, casting masters | $5-40 per part, 1-3 days | Brittle, creeps under screw load |
| MJF/SLS nylon (PA12) | Functional alpha shells, 10-50 sets, even the first 100 | $3-15 per part from Chinese bureaus, $20-80 Western; 3-7 days | Grainy surface, grey or dyed black, not flame-rated |
| Urethane casting | 20-100 looks-like, works-like sets | Silicone mould $200-1,000 per part, good for 15-25 shots; $10-60 per piece; 2-3 weeks | Hand labour, mould wear, ageing |
| Injection moulding | 1,000 and up | P20 steel tools in China $3,000-12,000 per part; 15-part shell with family moulds $40,000-120,000; 30-45 days to first shots, then 2-4 weeks tuning; pieces $0.30-3 each | Design must be frozen; each side-action adds $1,000-3,000 |

Use flame-rated PC/ABS (UL 94 V-0) around the battery and electronics. Draft 1-2 degrees, walls 2-2.5 mm, screws rather than glue so the robot stays repairable and the battery removable.

**PCBs.** Prototype boards and assembly from JLCPCB or PCBWay cost tens to a few hundred dollars per batch in 3-7 days [M]. Plan three board revisions before DVT and a functional test fixture ($2,000-10,000 each, est.) before any factory build.

### 5.2 Validation stages

| Stage | Units | Proves | Typical content |
|---|---|---|---|
| EVT (engineering validation) | 10-50 | It works | Printed shells, revision A/B boards, firmware bring-up, pre-compliance scans |
| DVT (design validation) | 50-200 | It works when built with production parts and survives | First tooled or cast parts, formal certification, drop, thermal and 500-hour walking life tests, packaging drop tests |
| PVT (production validation) | 200-500 | The line makes it at speed and yield | Real line, real fixtures, first-pass yield above 95%, sellable units |

### 5.3 Contract manufacturer

The servo, toy-robot and small-electronics supply chain is densest in Shenzhen and Dongguan [M]. Smaller factories accept 500-1,000 units; 1,000-3,000 is the usual minimum for a custom-moulded product (est.). Expect 30% deposit and 70% before shipment, and a factory margin of 8-15% on materials plus labour (est.). Assembly and test of a 15-servo robot is about 45-75 minutes, $5-10 per unit in China (est.). Protect yourself with a contract that says you own the tooling, an agreement enforceable in the factory's jurisdiction, firmware signing keys that never leave your control, and third-party inspection (about $300 per man-day, est.). US tariffs on China-made goods are volatile; hold 10-35% landed-cost uncertainty (unverified).

### 5.4 Money

| Item | Range (est.) |
|---|---|
| Tooling | $40,000-120,000 |
| Certification, US + EU + UK + Gulf | $60,000-130,000 |
| Prototype, alpha and beta builds (about 110 units) | $110,000-200,000 |
| Outside design and engineering help (industrial design, mould review, compliance consultant) | $40,000-120,000 |
| Fixtures, packaging, reliability rigs | $20,000-50,000 |
| External spend before inventory | $270,000-620,000 |
| Team, 4-6 people for 18-24 months | $0.8M-2.5M at Western rates |

**Price multiple.** Retail at about 4x the bill of materials through stores, 2.5-3x selling direct [M, rule of thumb]. At a $400-550 BOM (est., the actuator brief fixes it) that is $1,000-1,650, matching brief 01. Crowdfunding prices at 2x usually lose money after freight, tax and returns.

**Returns and warranty.** No robot-specific public figure was found. Online retail returns run near 17% of sales overall and roughly 8-12% for electronics [M] (unverified). For a servo-heavy walker plan 5-10% returns and 5-15% first-year repairs (est.), and hold 4-8% of revenue in reserve. The EU gives a 2-year legal guarantee and a 14-day withdrawal right on distance sales [M]. Sell spare servos, feet and packs.

## 6. Crowdfunding lessons

| Campaign | Outcome [M] |
|---|---|
| Jibo, Indiegogo 2014, about $3.7M | Shipped 2017, two years late, at $899; international backers refunded; servers off 2019 |
| Buddy, Indiegogo 2015, about $0.6M | Years late, few delivered (unverified) |
| Aido, Indiegogo 2016, about $0.9M | Never delivered (unverified) |
| Anki Vector, Kickstarter 2018, about $1.9M | Delivered on time: the product was already engineered and funded. Company still failed in 2019 |
| Loona, Kickstarter 2022, about $2.9M | Delivered 2023 by a team with a prior shipped robot |
| Reachy Mini 2025, Microduck 2026, direct preorders | Open, low-priced, shipped or shipping by an established team (brief 01) |
| Humane AI Pin, $699 plus $24 per month | Shut down 2025-02-28; devices stopped working |

The pattern: campaigns succeed when the product is already at DVT and the money is a pre-sale. They fail when the money is meant to pay for engineering. Sell only into regions already certified, and price in freight, VAT and tariffs.

## 7. The cloud-cost trap

List prices (Anthropic pricing page, read live in the fact check on 2026-11-30 [confirmed]): Claude Haiku 5.5 $0.10/$0.50 per million tokens in/out for prompts up to 100,000 tokens and $0.50/$2.50 above that, Sonnet 5.5 $2/$10, Opus 5.5 $4/$20. Cached prompt reads cost $0.01 (Haiku), $0.10 (Sonnet) and $0.20 (Opus) per million tokens; five-minute cache writes cost 1.25x the input price. An agent harness resends a large tool-and-skill prompt on every turn. My estimate for one owner at 30 minutes of talk and five agent tasks a day:

| Cost line | Per month (est.) |
|---|---|
| Sonnet-class agent, cached prompt, about $0.01 per chat turn and $0.30 per task | $30-80 [corrected from $30-75: at these unit costs five tasks a day are $45 a month and 60-120 chat turns a day add $18-36, so $63-81. Brief 04's token-level model is cheaper per task ($0.116) and gives about $26-43 for a comparable household, and about $153 for a power user running 20 Sonnet and 5 Opus tasks a day] |
| Haiku-class voice loop only | $2-4 |
| Cloud speech-to-text and text-to-speech (brief 03: $0.56-1.36 per hour) | $8-20 |
| OTA, accounts, telemetry, security updates | $1-3 |

If we paid, a heavy user would consume the whole hardware margin within a year, and CRA requires at least 5 years of security updates regardless [confirmed]. Moxie shows the end state: every unit carried a cloud AI cost, and when a funding round failed in December 2024 the servers and the robots went dark (brief 01; unverified there too) [corrected: the earlier wording said cloud cost alone killed it]. The structure that survives: the owner's own Claude plan or API key pays for the brain (brief 01 sets out Anthropic's permitted routes), speech runs on the device by default, cloud voice is a paid tier, and the robot keeps a useful offline mode.

## 8. Staged plan

Cash is external spend and excludes salaries. All ranges are estimates.

| Stage | Time | Cash | Build | Compliance | Exit test |
|---|---|---|---|---|---|
| Proof of concept, 1-2 units | 2-3 months | $5,000-15,000 | FDM and MJF, dev boards, bus servos, certified off-the-shelf pack | None; start the risk assessment file | Walks, talks, docks |
| Alpha, 10 units | 3-4 months | $30,000-70,000 | MJF shells, custom board rev A, pre-certified modules | Lent, not sold, labelled as prototypes; one pre-compliance scan; privacy notice and DPIA draft | 10 homes for 4 weeks, failure log |
| Beta, 100 units | 6-8 months | $170,000-350,000 | Urethane or soft-tooled shells, board rev C, factory chosen | Full FCC, CE (with EN 18031), UK PSTI, UN 38.3 evidence; EU representative; WEEE registration in launch states | Sold to adults in certified regions; return and repair rates measured |
| Production, 1,000-5,000 | 6-9 months | $90,000-240,000 NRE plus inventory of $0.5M-3M | Steel tools, PVT on the real line | Gulf approvals, NRTL listing if a retailer asks, CRA process live | Yield above 95%, repairs under 10% |

End to end: 17-24 months and roughly $0.3M-0.7M external spend before inventory, in line with the table in 5.4. Inventory assumes a landed cost of about $500-650 per unit (est.).

## What this means for our design

1. **Adults only, in fact and on paper.** 18+ account, adult marketing, no toy channels. Still build to toy-grade pinch, small-part and battery-door rules, because children will be in the room.
2. **One pre-certified radio module family, antenna untouched.** Any second radio is co-location tested.
3. **A user-swappable standard battery pack under 100 Wh,** already carrying UN 38.3 and IEC 62133-2, behind a tool-opened door. It satisfies the 2027 EU rule and removes the largest lab line.
4. **No emotion recognition from face or voice.** Face and voice recognition of the owner is opt-in, on the device, off by default.
5. **Hardware mic and camera cut-off with a hard-wired indicator,** and an audible "I am an AI" disclosure.
6. **Security as a certification input:** unique credentials, signed updates, SBOM, a public vulnerability contact and a stated update end date of at least 5 years.
7. **USB-C input and someone else's certified charger.** This keeps mains-voltage rules, G-Mark notified bodies and plug variants off our product.
8. **No coin cells, no glue, screws throughout, spare parts sold.**
9. **Certify the EU first; the Gulf and the UK then follow largely on the same reports.**
10. **Owner pays for the brain.** Price the hardware at 2.5-3x BOM and never promise free cloud AI for life.

## Not verified

- Every [M] item above, in particular: GSO list membership of chargers, CPSC and ASTM details, PSTI penalties, California SB 243, IATA 2026 charge limits, FCC lab restrictions, Bluetooth SIG fees.
- Whether the Machinery Regulation exclusion covers a companion robot.
- EN 18031 lab prices: no public figure found.
- ISO 13482 revision status.
- All crowdfunding amounts and all return-rate figures.
- US tariff rates.
- Hosts that failed and must be allowed in the session's network settings before their pages can be read in full: www.ul.com, www.gov.uk, artificialintelligenceact.eu, predictabledesigns.com. After four failures no further hosts were tried, so eur-lex.europa.eu and the regulators' own sites are untested.
- Second pass: eur-lex.europa.eu and www.federalregister.gov also failed to resolve, and web search was unavailable. Every EU, US, UK and Gulf legal claim therefore still rests on search-result summaries or on memory. Before money is committed, a person should open the texts listed under Sources, or allow these hosts and rerun the check: eur-lex.europa.eu, www.federalregister.gov, www.ecfr.gov, www.legislation.gov.uk, www.gov.uk, digital-strategy.ec.europa.eu, www.fcc.gov, www.cpsc.gov, www.bluetooth.com, www.iata.org, citra.gov.kw, tdra.gov.ae, www.cst.gov.sa, www.epectec.com, compliancetesting.com, predictabledesigns.com, www.ul.com.
- The CRA class of the robot. The draft description of "smart home general purpose virtual assistants" was read; the final Implementing Regulation (EU) 2025/2392 was not.
- The two acts that are later than the second reviewer's memory and so have no independent support at all: Delegated Regulation (EU) 2026/1770 on battery removability, and the Official Journal publication of the AI Act Digital Omnibus.
- US state AI-companion laws other than California's. The second reviewer recalls a New York law on AI companions in force since November 2025 (safety protocol for self-harm, recurring AI disclosure); unverified.

## Sources

Found through search summaries on 2026-11-30; pages were not opened in full.

- RED cybersecurity: https://eur-lex.europa.eu/eli/dec_impl/2025/138/oj/eng ; https://www.sgs.com/en-es/news/2025/02/safeguards-02625-eu-harmonizes-en-18031-standards ; https://intertek.se/kunskapsbank/blogg/new-series-of-cyber-security-standards-now-harmonised-with-red-article-33 ; https://nemko.com/blog/cybersecurity-requirements-ce-marking-postponed-till-1-august-2025 ; https://www.ezurio.com/resources/blog/understanding-eu-commission-implementation-of-decision-eu-2025-138-new-harmonized-standards-and-restrictions
- Battery removability: https://eur-lex.europa.eu/eli/reg_del/2026/1770/oj ; https://www.ul.com/news/eu-expands-portable-battery-removability-derogations ; https://eur-lex.europa.eu/eli/C/2025/214/oj/eng ; https://eur-lex.europa.eu/eli/C/2026/5531/oj/eng ; https://www.tuvsud.com/en-gb/resource-centre/blogs/uk/testing-and-certification-blog/eu-battery-regulation-2027-article-11 ; https://www.compliancegate.com/removable-and-replaceable-battery-requirements-european-union/
- Cyber Resilience Act: https://digital-strategy.ec.europa.eu/en/policies/cra-reporting ; https://www.traverssmith.com/knowledge/knowledge-container/the-eu-cyber-resilience-acts-vulnerability-and-incident-reporting-requirements-are-now-live/ ; https://www.goodwinlaw.com/en/insights/publications/2026/09/alerts-lifesciences-technology-preparing-for-eu-cyber-resilience-act ; https://www.penningtonslaw.com/insights/eu-cyber-resilience-act-new-reporting-obligations-in-force/
- AI Act: https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/ ; https://www.lewissilkin.com/insights/2026/07/27/the-digital-omnibus-on-ai-enters-into-force-today-102nedo ; https://fpf.org/blog/the-ai-act-implementation-timeline-what-changes-under-the-ai-omnibus ; https://www.loyensloeff.com/insights/news--events/news/eu-ai-act-key-amendments-adopted-under-digital-omnibus-package/ ; https://fpf.org/blog/red-lines-under-eu-ai-act-unpacking-the-prohibition-of-emotion-recognition-in-the-workplace-and-education-institutions/ ; https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-5
- Toy Safety Regulation: https://eur-lex.europa.eu/eli/reg/2025/2509/oj ; https://www.intertek.com/products-retail/insight-bulletins/2025/1504-eu-published-the-regulation-on-the-safety-of-toys/ ; https://www.sgs.com/en-dz/news/2025/12/safeguards-18725-eu-toy-safety-regulation-2025-2509-published ; https://www.noerr.com/en/insights/new-european-toy-safety-regulation-2025-2509-comes-into-force-key-points-at-a-glance
- Machinery Regulation: https://eur-lex.europa.eu/eli/reg/2023/1230 ; https://osha.europa.eu/en/legislation/directive/regulation-20231230eu-machinery ; https://www.ul.com/resources/navigating-new-eu-machinery-regulation-eu-20231230
- COPPA: https://www.federalregister.gov/documents/2025/04/22/2025-05904/childrens-online-privacy-protection-rule ; https://www.hunton.com/privacy-and-cybersecurity-law-blog/coppa-rule-amendment-compliance-deadline-approaches ; https://www.finnegan.com/en/insights/articles/coppas-amended-rule-is-now-in-full-effect-what-operators-need-to-know.html
- FCC cost: https://predictabledesigns.com/certification-costs-what-it-really-takes/ ; https://compliancetesting.com/fcc-certification-faqs/fcc-certification-cost/ ; https://www.lantronix.com/?p=22935 ; https://www.compliancegate.com/?p=7230
- CE cost and timing: https://ecocomply.ai/cn/blog/what-does-ce-marking-cost-for-your-product ; https://compliancegate.com/electronic-product-lab-testing-european-union
- Battery testing: https://www.epectec.com/batteries/battery-pack-certifications.html ; https://blog.epectec.com/what-is-un38-3-testing-and-why-is-it-necessary ; https://intertek.com/batteries/un-38-3-testing
- Kuwait: https://citra.gov.kw/sites/en/Pages/ServiceDetails.aspx?SrvcID=44 ; https://ib-lenhardt.com/type-approval/kuwait ; https://gma.caict.ac.cn/en/regulatory/KW
- UAE and Saudi Arabia: https://www.tuvsud.com/en/services/global-market-access/united-arab-emirates ; https://www.ul.com/insights/saudi-arabia-wireless-regulatory-updates ; https://tuv.com/ae-ar/market-access-services/market-access-knowledge/saudi-arabia-cst-approval-16270
- Claude list prices: https://platform.claude.com/docs/en/about-claude/pricing (opened in the fact check, 2026-11-30); also the Anthropic API reference bundled with this toolchain (cached 2026-11-03).
- Cyber Resilience Act dates, reporting deadlines, small-enterprise fine exemption, support period, product classes and conformity routes (opened in the fact check): Open Regulatory Compliance Working Group (Eclipse Foundation) CRA FAQ, https://github.com/orcwg/cra-hub at commit 2dc8127 of 2026-11-11, files faq/cra-itself/timeline.md, faq/vulnerability-handling/deadlines.md, faq/vulnerability-handling/what-to-report.md, faq/manufacturers/mistakes.md, faq/manufacturers/support-period.md, faq/manufacturers/self-assessment.md, faq/important-and-critical-products/what-qualifies.md, standards.md and product-definitions/input-to-draft-regulation.md (the Commission's March 2025 draft product descriptions). This is a secondary source that quotes the regulation and the Commission's and ENISA's FAQs; the regulation itself was not opened.
- Cross-references: /home/user/Car/robot/research/01-market-and-competitors.md, /home/user/Car/robot/research/03-compute-sensors-audio-power.md, /home/user/Car/robot/research/04-claude-integration.md (monthly Claude cost model, used in the fact check)

## Verification log

Second-reviewer fact check, 2026-11-30. Status meanings: **confirmed** = read at a source in this pass; **corrected** = the brief was wrong, incomplete or inconsistent with itself and the text above was changed; **unverifiable** = no source could be opened in this pass, so the claim rests on the first researcher's search-result summaries or on memory and is marked (unverified) above.

Limits of this pass. Web search was not available: the session's shared search budget was already used up, so no fresh search ran. Page fetches failed with a DNS error for eur-lex.europa.eu and www.federalregister.gov, and after two failures no further regulator or vendor hosts were tried. Only platform.claude.com and github.com were reachable. So no EU, US, UK or Gulf legal text and no lab or vendor price page was read. "Matches memory" below is the reviewer's recollection of the legal text; it lowers the chance of a gross error but is not verification. Two acts are later than that memory and have no independent support at all (rows 2 and 5).

| # | Claim | Status | What was found | Source |
|---|---|---|---|---|
| 1 | RED cybersecurity (Delegated Reg. 2022/30) applies since 2025-08-01; EN 18031-1/-2/-3 cited in the OJ on 2025-01-30 with restrictions (Implementing Decision 2025/138) | unverifiable | Not opened. Matches memory: the date was moved from 2024-08-01 to 2025-08-01; restrictions cover products that let the user skip setting a password (all three parts), the parental-access clauses for toys and childcare equipment (Part 2), and part of the secure-update criteria (Part 3). Added to the text: Part 3 applies only to equipment that can transfer money, so keeping payments off the device avoids it | not opened: https://eur-lex.europa.eu/eli/dec_impl/2025/138/oj/eng |
| 2 | Battery Regulation Art. 11 (end-user removable and replaceable portable batteries, commercially available tools) applies from 2027-02-18; Delegated Reg. (EU) 2026/1770 of 2026-07-14 adds only narrow derogations | unverifiable | Not opened. The Art. 11 date and wording match memory. The delegated regulation is later than the reviewer's memory, so its number, date and content rest only on the first researcher's search summaries. The design decision (user-swappable pack, no glue, no software pairing) is safe either way, because it follows the strict reading | not opened: https://eur-lex.europa.eu/eli/reg_del/2026/1770/oj |
| 3 | CRA: reporting of actively exploited vulnerabilities and severe incidents mandatory since 2026-09-11; other obligations from 2027-12-11; fines up to EUR 15M or 2.5% of turnover | corrected | Both dates confirmed ("Reporting obligations ... start to apply on September 11, 2026. All other obligations ... December 11, 2027"), and the duty covers products already on the market. Deadlines confirmed: 24 hours, 72 hours, then 14 days or one month. The fine ceiling was not re-read (matches memory of Art. 64). Added: micro and small enterprises cannot be fined for missing the 24-hour early-warning deadline (Art. 64(10)(a)); the support period is at least five years and longer when the product is expected to be used longer | https://github.com/orcwg/cra-hub (faq/cra-itself/timeline.md, faq/vulnerability-handling/deadlines.md, what-to-report.md, faq/manufacturers/mistakes.md, support-period.md), commit 2dc8127; Commission page not opened |
| 4 | "Smart home general purpose virtual assistants" and connected interactive toys are CRA important class I; unknown whether the robot is one | confirmed | Both are listed in Annex III class I (points 16 and 18). Added the Commission's March 2025 draft description of point 16 and the rule that class follows core functionality. A class I product needs a notified body unless it applies a harmonised standard covering its core functionality. Whether the robot falls in the class is still open: the final Implementing Regulation (EU) 2025/2392 was not read | https://github.com/orcwg/cra-hub (standards.md, product-definitions/input-to-draft-regulation.md, faq/important-and-critical-products/what-qualifies.md, faq/manufacturers/self-assessment.md) |
| 5 | AI Act after the Digital Omnibus (OJ 2026-07-24): Art. 50 from 2026-08-02; Annex III high-risk 2027-12-02; product-embedded high-risk 2028-08-02 | unverifiable | Not opened. The three application dates match memory of the May 2026 political agreement. The OJ publication date is later than that memory. From memory, the agreement also gave systems already on the market before 2026-08-02 until 2026-12-02 to meet Art. 50(2) marking; this does not help a product launched in 2027 | not opened: https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/ |
| 6 | Emotion recognition is prohibited in workplaces and education (medical and safety uses excepted) and Annex III high-risk elsewhere; inference from text rather than biometric data is outside the ban | unverifiable | Not opened. Matches memory of Art. 3(39), Art. 5(1)(f), Annex III point 1(c) and the Commission's February 2025 guidelines. Added: voice is biometric data, so mood inferred from tone of voice is in scope. From memory, detecting physical states such as pain or fatigue, or merely noting an obvious expression such as a smile, is not emotion recognition unless it is used to infer emotion | not opened: https://fpf.org/blog/red-lines-under-eu-ai-act-unpacking-the-prohibition-of-emotion-recognition-in-the-workplace-and-education-institutions/ |
| 7 | Toy Safety Regulation (EU) 2025/2509 in force 2026-01-01, applies 2030-08-01; adds a digital product passport and mental-health assessment for connected and AI toys | unverifiable | Not opened. Dates and the digital product passport match memory. The regulation widens "health" to include mental health and cognitive development in the safety assessment; the exact wording for AI toys was not checked | not opened: https://eur-lex.europa.eu/eli/reg/2025/2509/oj |
| 8 | Machinery Regulation (EU) 2023/1230 applies from 2027-01-20 and excludes household appliances, audio/video and IT equipment insofar as they fall under the LVD or RED | unverifiable | Not opened. Date (set by corrigendum) and the Art. 2(2) exclusion list match memory. Whether a companion robot counts as one of the excluded product types remains a legal question, as the brief already says | not opened: https://eur-lex.europa.eu/eli/reg/2023/1230 |
| 9 | Amended COPPA rule: effective 2025-06-23, compliance deadline 2026-04-22; separate verifiable parental consent before disclosure to third parties | unverifiable | federalregister.gov did not resolve. Dates and content match memory. Added a caution: "directed to children" is judged on subject matter, visual content, animated characters and marketing, so adult-only accounts alone may not keep a duck character outside COPPA | not opened: https://www.federalregister.gov/documents/2025/04/22/2025-05904/childrens-online-privacy-protection-rule |
| 10 | FCC with pre-certified modules about $3,000-8,000 or $4,900-10,000; own radio design $20,000-40,000; finished product still needs an unintentional-emissions test | unverifiable | No vendor page opened; the figures are undated vendor guides and one is described as old. The technical point (host product still needs Part 15 Subpart B testing, module used within its grant) matches memory of FCC guidance. Get two lab quotes | not opened: https://compliancetesting.com/fcc-certification-faqs/fcc-certification-cost/ ; https://predictabledesigns.com/certification-costs-what-it-really-takes/ |
| 11 | Pack testing: UN 38.3 about $5,000-7,000, 4-6 weeks, 16 packs; IEC 62133 about $6,000-10,000, 6-8 weeks; UL about $15,000-20,000, 10-12 weeks | unverifiable | Not opened; the first researcher already flagged that the table columns were ambiguous. The 16-pack sample count is consistent with memory of the UN test plan for small rechargeable packs. The sum (about $26,000-37,000) is consistent with the "$25,000-35,000 avoided" headline | not opened: https://www.epectec.com/batteries/battery-pack-certifications.html |
| 12 | Kuwait CITRA approval compulsory, ETSI standards accepted, no local testing, valid 3 years, about 8 weeks; UAE TDRA valid 3 years; Saudi route is an IECEE recognition certificate plus a CST certificate in SABER | unverifiable | No regulator or lab page opened. UAE validity and the Saudi move to SABER match memory; the Kuwait validity and lead time are single-source. Corrected separately: the per-country budget ($1,000-3,000) did not add up to the three-country total ($8,000-20,000); the gap is now flagged in section 2.4 | not opened: https://citra.gov.kw/sites/en/Pages/ServiceDetails.aspx?SrvcID=44 ; https://www.ul.com/insights/saudi-arabia-wireless-regulatory-updates |
| 13 | UK: CE marking accepted indefinitely for radio equipment; PSTI regime in force 2024-04-29 (no universal default passwords, vulnerability contact, stated update period); penalties up to GBP 10M or 4% of worldwide revenue | unverifiable | gov.uk and legislation.gov.uk not opened. All points match memory, including a further penalty of up to GBP 20,000 a day for a continuing breach. The three PSTI requirements and the statement of compliance are also described in the ORC inventory, a weak secondary source | none opened (www.gov.uk and www.legislation.gov.uk are needed); https://github.com/orcwg/cra-hub (inventory.md) for the three requirements only |
| 14 | Age thresholds: under 14 (EU toy), 12 and under (US children's product), under 13 (COPPA); classification depends on play value, appearance, price, channel and marketing | unverifiable | Not opened. All three thresholds match memory of the statutory definitions. The "designed or intended primarily" wording for the US definition was added | none opened |
| 15 | Claude list prices: Haiku 5.5 $0.10/$0.50, Sonnet 5.5 $2/$10, Opus 5.5 $4/$20 per million tokens | confirmed | Read live. Added: the Haiku price applies to prompts up to 100,000 tokens ($0.50/$2.50 above); cache reads are $0.01, $0.10 and $0.20 per million tokens; five-minute cache writes are 1.25x | https://platform.claude.com/docs/en/about-claude/pricing |
| 16 | Sonnet-class agent costs $30-75 a month for 30 minutes of talk and five tasks a day at $0.01 per turn and $0.30 per task | corrected | At the stated unit costs the tasks alone are $45 a month, so the range could not start at $30. Recomputed to $63-81 at those unit costs; brief 04's token-level model gives about $26-43 for a comparable household and about $153 for a power user. The row now reads $30-80 with both derivations | arithmetic; /home/user/Car/robot/research/04-claude-integration.md section 8 |
| 17 | Injection tooling: 5-8 weeks to first shots (headline) | corrected | Section 5.1 gives 30-45 days to first shots plus 2-4 weeks of tuning. The headline now says 4-7 weeks plus tuning. Both figures, and the $40,000-120,000 cost, are unsourced estimates | internal consistency |
| 18 | Bluetooth SIG listing needed only "if the logo is used", $2,760-11,040 | corrected | From memory of the SIG's licence terms, every product that uses Bluetooth must complete qualification and listing, with or without the logo; a pre-qualified module removes testing, not the fee. Fees not re-read. This turns an optional line into a likely mandatory one | from memory; bluetooth.com not opened |
| 19 | "Moxie died this way" (cloud cost consumed the margin) | corrected | Brief 01's own fact check records a failed funding round in December 2024 as the trigger, with the per-unit cloud cost as the underlying weakness. Wording aligned; still unverified at source | /home/user/Car/robot/research/01-market-and-competitors.md, section 3 and its verification log row 14 |
| 20 | Estimates: certification US + EU + UK $50,000-110,000; external spend $0.3M-0.7M over 17-24 months; retail 2.5-3x BOM direct, 4x through stores | unverifiable | These are the first researcher's estimates with no source. Arithmetic rechecked and consistent: section 5.4 lines sum to $270,000-620,000; section 8 stages sum to $295,000-675,000 and 17-24 months. A 30 kg-cm servo is 2.94 N-m and gives 98 N at 3 cm, as stated | arithmetic only |
