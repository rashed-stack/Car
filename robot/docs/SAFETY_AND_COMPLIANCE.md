# Safety and compliance

**What this means for you.**
- Safety does not depend on Claude, Linux or the network. A separate small safety controller (the "spine") holds every motion limit. No software command can change them, and a hardware stop button cuts motor power with no software in the path.
- The safe state is **sitting**. On any fault the robot stops and sits.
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
| The spine (RP2350 safety controller) | Enforces joint range, speed, torque, temperature, wheel speed, cliff, tilt, pick-up, heartbeat and battery limits. Limits are compiled per body type and no tool can change them | **Yes** |
| Hardware | Stop button opens the motor enable line and both core servo power rails; no firmware in the path | **Yes** |

Anthropic's Usage Policy names mobile robots. It asks for a human able to stop the robot, a safe state when the connection is lost, and limits "enforced by the equipment or a controller independent of model output" (brief 04). Whether a small home robot falls under the policy's exclusion for household devices is our reading, not confirmed by Anthropic (unverified). The design meets the high-risk requirements anyway.

### A2. The limits (spec `safety_limits`)

| Limit | Value |
|---|---|
| Joint range | Joint table less 2 degrees, clamped |
| Joint speed | Neck N1, N2: 150 deg/s. Head yaw H1: 300. Head pitch and roll H2, H3: 240. Tail T1: 400. Hips: 90 |
| Torque | Neck servos 50% of stall. Hips 60% standing, 25% retracting. Head and tail servos 0.6 A. Limp 100 ms after a stall. Neck clutch releases at 1.6 N-m |
| Servo temperature | Slow at 55 C, sit at 62 C, cut at 68 C |
| Wheels | 0.20 m/s; 0.35 m/s only where 300 mm of floor is confirmed; reverse 0.10 m/s; acceleration 0.6 m/s2; brake 2.0 m/s2; turn 90 deg/s; at most 1.0 m per command |
| Command expiry | Spine frame 250 ms; motion lease 2 s |
| Cliff | Any of four sensors reads more than 20 mm beyond the expected floor for 10 ms: brake at 2 m/s2, back off up to 20 mm, sit. A sensor that sees no floor blocks travel |
| Tilt | More than 15 degrees off the commanded attitude for 100 ms: stop and sit |
| Picked up | Low acceleration for 60 ms, wheel load gone, or a grip touched: wheels off, neck soft, hips hold |
| Hand on back | Sit |
| Brain heartbeat lost for 100 ms | Stop wheels, sit within 1.5 s, neck to rest, eyes keep idling |
| Battery | Below 15%: sit and dock only. Sit under load at 10.2 V; rails off at 9.6 V; pack protection at 9.0 V |
| Unknown body | Identity not recognised or checksum bad: motors stay disabled; the duck works as a seated talker |
| Hatch | The robot sits before the pack can be withdrawn; hold-up capacitors cover one sit |
| Idle | Sit after 20 s without motion |
| Firmware update | Physical button on the prototype; signed image in production |

### A3. Safe state: sitting

Sitting is the home and safe state. Sitting, the robot rests on its pads and tail wheel; the spec gives a side-tip angle of 22.3 degrees sitting and 25.5 degrees standing. A fall from a 0.75 m desk would release 18.7 J, which is why the edge rules exist.

### A4. Stop button

A 14 mm saffron button on the back at the tail root. Pressing it opens MOTOR_ENABLE (the line that powers every undercarriage actuator) and both core servo rails: the 5 V small-servo rail and the pack-voltage neck-servo rail. An audit found the first design left the two neck servos, the strongest actuators in the duck, under firmware control only. That was fixed.

### A5. Contact forces (spec `contact_forces_N`)

| Where | Limit | Force (spec) |
|---|---|---|
| Bill tip during a knock | Neck torque capped at 0.48 N-m during the tap, plus up to 0.47 N-m from the weight of the outstretched neck | 8 N |
| Neck elbow, 50% cap, inside sleeve and foam | 1.32 N-m | 25 N |
| Neck at clutch release | 1.6 N-m | 14 N |
| Wheel retracting into its arch, 25% cap | 0.73 N-m at 12 V | 15 N |
| Finger under a front pad while sitting | Weight on one pad | 10 N |
| Head or tail servo at 0.6 A | About 0.2 N-m | 4 N |

Borrowed reference (brief 05): the adult hand limit in ISO/TS 15066 is 140 N quasi-static; there is no child data, so aim far lower.

**Simulation finding.** The 8 N knock is a steady figure. In the physics model the steady press is 9.1 N, but the impact peaks at 18-31 N, because a torque cap does not bound an impact. The peak depends on estimated servo inertia. Recommendation: approach slowly for the last 10-15 mm, and measure the peak on a force plate at gate G1. Not tested on hardware.

### A6. Other simulation findings for the safety file

| Item | Spec | Simulation | Action |
|---|---|---|---|
| Desk-edge stop at 0.35 m/s | 2.4 mm margin | 0.7 mm | 0.35 m/s only while the depth sensor confirms floor ahead; consider moving the bow sensors forward |
| Brake margin against pitching over | 2.99 | 2.5 when the brake is applied all at once | Ramp the brake over about 0.2 s; keep the 2.0 m/s2 cap in every path |
| Side slope | Tips at 25.5 degrees standing | Slides and turns about the tail wheel at about 20-24 degrees first | Look for the slide at the G1 tilt test; day-one slope is 5 degrees |

### A7. Battery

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

### A8. Week 9 safety week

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
