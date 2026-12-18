# Competitive position

**What this means for you.**
- Risha costs more than every companion robot in its size class, and it does not walk on day one. A USD 399 walking duck (Microduck) exists. Those are the two honest losses.
- Risha wins on what it does for an adult who already uses Claude: it works through the owner's own tools, asks before acting, comes to tell you when a job is done, parks itself, has privacy you can see, needs no subscription, and cannot be bricked if we disappear. No shipping product does all of that (brief 01).
- Every loss has a plan, set out at the end.
- Revision C makes Risha slower than before (at most 0.18 m/s) and careful at desk edges. That is a small loss against faster desk robots and does not change the comparison.

Sources: research brief [01](../research/01-market-and-competitors.md) (all rows), with newer dates and prices from brief [06](../research/06-actuator-and-price-spot-check.md); Risha figures from [spec.json](../design/spec.json). Brief 01's own markers are kept: "(unverified)" and "(from memory)" mean what they say. Prices are as reported by the briefs; none was checked by us.

## 1. One table

"Brain" is where the thinking comes from. "Openness" is what an owner or developer may change.

### 1.1 Risha and the companion robots under about USD 1,000

| Robot | Price (USD) | Size and body | Mobility | Brain | Openness | Availability |
|---|---|---|---|---|---|---|
| **Risha** (this design) | 1,499 (open decision) | Duck, about 310 mm tall sitting, 2,522 g design mass; 8 servos and 2 hub motors | Glides on two hub wheels and a tail wheel on desks and hard floors, slowly (at most 0.18 m/s); legs (Wade) later | Claude: our agent (product mode) or the owner's own account (owner mode) | Body protocol, spine firmware, keel interface and skills format published; owner can enrol their own update key for the main computer (the safety chip runs only our signed software, decision 24) | Prototype at week 12; not for sale |
| Vector 2.0 | About 380-400 (date unclear) | Tracked desk bot, 4 motors (from memory) | Desk | Cloud voice; community Wire-Pod server can replace it | Python SDK; Wire-Pod open source | Current sales status unverified |
| Cozmo | 180 at launch | Tracked toy | Desk | Phone, scripted | SDK | Legacy (unverified) |
| EMO | 279; 369 with home station | Desk walker, 4 servos, screen face | Desk | Cloud ChatGPT | Closed (unverified) | Shipping |
| AIBI Pocket | 249 | Pocket, small head motion | None | Cloud ChatGPT | Closed | Shipping |
| Eilik | 139.99 | Desk figure, 4 servos | None | Scripted, no Wi-Fi | Closed | Shipping |
| Loona | 429-499 | 4-wheel pet | Floor | Cloud LLM | Block coding only | Shipping |
| Loona DeskMate | 299 | Motorised phone dock | None | The phone, cloud LLM | Closed | Ship date July 2026 (maker's claim) |
| LOOI | 189-239 | Wheeled phone cradle | Desk | Phone, cloud ChatGPT | Closed | Shipping |
| Miko 3 / Miko Mini | 249-299 / 99-149 | Wheeled tablet face for children | Floor | Proprietary cloud | Closed | Shipping; paid content plan |
| Moflin | 429 | Furry palm pet | None | On-device emotion model, no speech | Closed | Shipping |
| Ropet | 169 early bird; retail unverified | Furry desk pet | None | Optional ChatGPT | Closed | Shipped late in batches |
| Mirumi | About 130 | Bag charm, head turn | None | None | Closed | Japan retail from 2026-04-23 |
| Enabot EBO X / Air 2 | 999 / about 199 | Rolling camera ball | Floor | Voice assistant (from memory) | Closed | Shipping |
| KATA Friends | 699.99 (unverified) | Plush wheeled pet | Floor | On-device LLM; cloud mode (unverified) | Closed | Global launch 2026-05-12 (unverified); plan required in Japan |

### 1.2 Open and developer platforms

| Robot | Price (USD) | Size and body | Mobility | Brain | Openness | Availability |
|---|---|---|---|---|---|---|
| **Microduck** | 399 (brief 06 listings) | About 25 cm biped, about 800 g, 15 servos | **Walks** | Learned walking; autonomy daemon off by default; no official language persona; 44 community agent projects listed | Software Apache-2.0; hardware files non-commercial | Pre-orders from 27 August 2026; a later report says current pre-orders ship after April 2027 (brief 06) |
| Reachy Mini | 399 Lite / 499 Wireless (brief 06 listings) | Desk head and body, 30 x 20 x 15.5 cm, 1.475 kg, 9 servos | None ("cannot move around") | Hugging Face conversation app by default; remember/forget memory | Software Apache-2.0; hardware files non-commercial | 10,000+ sold (unverified) |
| Open Duck Mini v2 | Parts under 400, build it yourself | About 42 cm biped, 14 servos (unverified) | Walks | Walking policy only | Apache-2.0 | Community project |
| StackChan | 59 Kickstarter, 99 retail | Palm-size face, pan and tilt | None | Cloud agent | Open source | Kickstarter January 2026 |
| xiaozhi-esp32 | Free; boards about 10-30 (unverified) | Firmware for ESP32 boards | None | Cloud models; MCP device control | MIT | Active; a voice box, not a robot |
| Doly | About 399 (undated) | Tracked desk bot, two screen eyes | Desk | Edge AI, offline capable | Open design | Delivery record unverified |
| Claude Desktop Buddy | About 30 of hardware (unverified) | ESP32 desk pet | None | Shows Claude permission prompts over Bluetooth | Open reference code | Developer Mode only; "isn't an officially supported product feature" |

### 1.3 Upper references and not-for-sale

| Robot | Price (USD) | Size and body | Mobility | Brain | Openness | Availability |
|---|---|---|---|---|---|---|
| Amazon Astro | 1,599, invite-only (unverified) | Wheeled, periscope camera | Whole home | Alexa | Closed | A few thousand homes (unverified) |
| Samsung Ballie | Never priced | Rolling projector ball | Floor | Not stated | Closed | Shelved January 2026 (unverified) |
| Sony aibo ERS-1000 | 2,899.99 with a 3-year plan (unverified) | Dog, 22 axes (from memory) | Walks | Sony cloud | Closed | Japan sales end when stock runs out (unverified) |
| LOVOT 3.0 | JPY 599,500 plus a monthly plan | Huggable wheeled robot | Floor | Not stated | Closed | Reportedly stops if the plan is cancelled |
| Unitree Go2 | Air 1,600; Pro 2,800; EDU about 3,790 | 15 kg quadruped | Walks | Not stated | SDK on higher models (unverified) | Shipping |
| Hengbot Sirius | 699 Kickstarter, later about 1,299 | Small robot dog | Walks | LLM | Not stated | Not stated |
| Zeroth M1 / W1 | 2,899 / 4,999-5,599 | Small humanoid / tracked hauler | Walks / tracks | Not stated | Not stated | Shipment unverified |
| Unitree R1 | 4,900-5,900 | 25 kg humanoid | Walks | Not stated | Not stated | Shipping since April 2026 |
| Realbotix Echo Tabletop | 11,950 plus from 19.99 a month | 17-joint desk humanoid | None | Can use several third-party AI assistants, Claude among them | Not stated | Deliveries second half of 2027 |
| 1X NEO | 20,000 or 499 a month (unverified) | Home humanoid | Walks | Partly remote-operated | Closed | Deliveries not confirmed |
| Familiar | Not announced | Furry small-dog quadruped | Walks | On-device; does not talk | Not stated | Unveiled May 2026, no date |
| Disney BDX | Not for sale | Park and film character | Walks | Not stated | Closed | Kept in-house |

Robots that died, for the record (brief 01): Jibo (USD 899), Anki Vector and Cozmo, Kuri (USD 699), Moxie (USD 799). Common causes: shipping late into a market that had cheaper alternatives, low-margin hardware with no recurring revenue, or a cloud bill on every unit.

## 2. Where Risha wins

| Strength | Evidence in the design |
|---|---|
| It does real work through the owner's own tools | Agent with body tools, skills, memory and the owner's MCP servers; in owner mode the owner's own Claude account with its connectors and Remote Control |
| It asks before acting and comes to tell you | The knock: it glides into view, taps the desk and asks for approval; spoken yes or crown touch for anything that sends, deletes or shares |
| It parks itself | Pad with any-heading docking; gate G1 asks for 95% over 50 cycles |
| Privacy you can see | Crest lever cuts camera and microphone power; hard-wired lights; violet rings for remote sessions |
| No subscription, cannot be bricked | Runs with no account with us; owner's key or owner mode needs none of our servers; protocols published; update key escrow |
| Safety in hardware | Separate safety controller and a hardware stop button |
| Arabic and English | Wake phrases "Hey Risha" and "Ya Risha" (Arabic quality unverified, tested in week 1) |
| One brain, two bodies | The same duck moves onto Wade legs through the keel |

## 3. Where Risha loses today, and the plan for each

| Loss | Today | Plan |
|---|---|---|
| **It does not walk on day one** | Microduck walks for USD 399; Open Duck Mini walks as a build-it-yourself project | The Wade leg track runs from week 1: simulation and one leg on a rig by week 12, first free steps estimated weeks 18-22, robust flat-floor walking months 6-9. Week-9 test: ten people see the glide, steady-gaze and knock clips beside a walking-duck clip and are asked a day later what they remember. If the wheeled robot loses, pull the Wade hardware forward; nothing is thrown away |
| **It costs more** | USD 1,499 against USD 250-500 for most companions and the open robots. Brief 01 recommends USD 600-1,000 for a finished product | The price is 2.61 times materials of USD 575, the honest price at the direct-sale rule. Cost-down path: about USD 500 materials at 5,000 units would allow about USD 1,299 (estimate). Real basket in week 1; volume quotes for the six largest lines in weeks 13-16; founders' batch before tooling |
| **Not available** | It is a design. Several competitors ship now | Twelve-week prototype; founders' batch of 200-300 only with production-intent parts and only into certified regions |
| **Many figures are unmeasured** | Every price and most motor figures are unverified | Bench gates G0 (week 2) and L1 (week 8); the week-12 one-page sheet of measured figures |
| **Moves on one surface** | No room-to-room navigation on day one; Astro and Loona roam | Costed navigation plan in month 4 (open decision) |
| **Hardware files** | Pollen's robots publish hardware files (non-commercial licence) | Risha publishes the interfaces (protocol, firmware, keel, skills); whether to publish the shell is not decided in the spec |
