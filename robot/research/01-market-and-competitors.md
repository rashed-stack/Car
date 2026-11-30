# 01. Market and competitor landscape: companion, character and home robots

Research date: 2026-11-30. Prices are as seen on that date in the cited sources (source date given where it matters).

**How this was checked.** Web search worked. Direct page fetches worked for github.com, code.claude.com and support.claude.com, but failed (DNS blocked in this session) for pollen-robotics.com, techcrunch.com, thenextweb.com and jeffgeerling.com, so facts from those came through search-result summaries of the pages, not a full read. Much "review" content for small desk robots is published by KEYi (maker of Loona) on keyirobot.com; treat it as a competitor's marketing. Markers used below: **(unverified)** = could not confirm online; **(from memory)** = model knowledge, not re-checked.

**Fact-check pass (2026-11-30, second reviewer).** The claims that most affect design, cost and legality were re-checked. In that pass web search was not available (the session's search budget was used up) and direct page fetches worked only for github.com, raw.githubusercontent.com, code.claude.com, support.claude.com and anthropic.com. Every other host (news sites, pollen-robotics.com, huggingface.co, microduck.shop, Wikipedia, vendor stores) was blocked by the session's network policy. So Anthropic's policy pages and everything published in GitHub repositories were opened and read at source; everything else stands as the first researcher read it from search summaries and is tagged **(unverified)** wherever a decision rests on it. Changes made by the fact-check are marked **[corrected]** or **[added]**. The full list is in the Verification log at the end.

## 1. Headline findings

1. **A $399 open-source walking duck already exists.** Pollen Robotics / Hugging Face opened preorders for **Microduck** on 2026-08-27 at $399 (date and price as given by an unofficial community index of the project on GitHub; Pollen's own pages could not be opened, and whether $399 is an introductory price is (unverified)). Confirmed in Pollen's own GitHub repositories: about 25 cm and about 800 g **[corrected from 780 g]**, 15 Dynamixel XL330 servos on one bus **[added]**, Rockchip RK3566 on a Radxa Zero 3W board, camera, 8x8 time-of-flight sensor (VL53L5/8CX class), an IMU board plus a head IMU, mic and speaker, a 2S NP-F550 camera battery, 50 Hz policy loop. Not confirmed: 1 GB RAM / 32 GB storage (unverified), about 1 hour runtime (unverified). Reported demand: about $2.6M of orders in 24 hours and 20,000 preorders (unverified; attributed to Hugging Face's CEO through secondary sites, and one of the cited headlines says "over 10,000 units"). First deliveries are targeted for December 2026; new orders reportedly wait 4-6 months (unverified). It is sold as a reinforcement-learning testbed, not a finished companion. No independent hands-on review exists yet; the community index says almost nobody outside Pollen has a physical unit.
2. **Nobody sells a finished walking character with a real agent brain.** Microduck walks but ships as a developer platform. Disney's BDX droids are not sold (only a $49.99 non-electronic figure 4-pack and a $29 popcorn bucket were found; (unverified) in the fact-check pass). Every finished companion under $1,000 rolls, shuffles or sits. **[corrected]** The agent-brain gap is already being filled on the open side: an unofficial community index lists 44 agent, MCP and LLM-brain projects for Microduck (two MCP servers, an agent CLI that sequences the duck's skills with Claude, OpenAI, Gemini or Grok, voice and memory layers). 30 of the 44 are marked simulator-only and none has run on a retail unit, because none has shipped.
3. **The big companies have retreated** (every item in this point is (unverified): its sources could not be re-opened in the fact-check pass). Samsung shelved Ballie (Jan 2026). Sony is ending aibo sales in Japan (June 2026). Amazon's Astro is still invite-only at $1,599 after five years, and Amazon is starting over (bought Fauna Robotics, March 2026). Apple's roughly $1,000 tabletop robot has slipped to 2027-2028.
4. **The category is small.** Hugging Face's CEO says the best-selling robots of this kind have sold about 20,000 units (unverified); Reachy Mini passed 10,000 (unverified); Casio reportedly sold about 10,000 Moflin in Japan (unverified). Plan first-year volume in the low thousands.
5. **Cloud dependence is what kills owners' robots.** Jibo, Vector and Moxie all went dark or degraded when servers or funding stopped. Open robots (Reachy Mini, Microduck, StackChan) cannot be bricked this way.
6. **Anthropic's rules shape the "use your own Claude account" feature** (confirmed on Anthropic's own pages, 2026-11-30). Third-party products may not offer Claude.ai login or route requests through a user's Free/Pro/Max/Ultra subscription "unless previously approved"; products built on the Agent SDK should use API keys. The one documented subscription route is preinstalling the *unmodified* Claude Code binary, under Anthropic's Commercial Terms and with none of its built-in sign-in methods removed, and letting the owner sign in through Anthropic's own flow. **[corrected]** Naming: the "Claude Code" and "Anthropic" names and logos may not be part of a product, feature or company name or logo. Plain-text "runs Claude Code" is allowed, and Anthropic's Agent SDK branding guidelines allow "{YourName} Powered by Claude". Any other use of Anthropic's marks, which includes putting "Claude" in the product name, needs Anthropic's written permission.
7. **[added] Two facts in Anthropic's docs decide the architecture.** (a) The owner's claude.ai connectors and account skills load only when Claude Code is signed in with the owner's claude.ai subscription. With an API key or a long-lived token they do not load; only MCP servers and skill files set up locally on the robot work. (b) Claude Code needs 4 GB+ RAM on x64 or ARM64 Linux. A Raspberry Pi Zero 2W (512 MB, from memory) or a 1 GB board cannot host it.

## 2. Comparison tables

### A. Finished companion robots under about $1,000

| Product | Price | Form, DoF | Compute | AI | Battery | Subscription | Open? | Status | Main owner complaints |
|---|---|---|---|---|---|---|---|---|---|
| Vector 2.0 (Anki, now Digital Dream Labs) | about $380-400 (retailer listings, date unclear) | Tracked desk bot; lift + head, 4 motors (from memory) | Qualcomm APQ8009 quad Cortex-A7 | Cloud voice; community Wire-Pod server can replace it | 30-60 min | DDL membership needed for voice (price unverified) | Python SDK; Wire-Pod open source | Servers reported down 2023-24, restored Nov 2024 (secondary source). Current sales status (unverified) | Short battery, weak voice recognition, paywalled voice, unfilled orders (Pennsylvania AG sued DDL, Sept 2024) |
| Cozmo (Anki / DDL) | $180 at launch | Tracked toy, phone-tethered | Phone does the work | Scripted | about 45 min (from memory) | None originally | SDK | Legacy; availability (unverified) | App dependence, novelty fades |
| EMO (Living.AI) | $279; $369 with home station | Desk "walker", 4 servos, screen face | Alchip NN chip, 1.2 TOPS | Cloud ChatGPT integration | 2-4 h claimed; owners report 1.5-3 h | None | Closed (unverified) | Shipping | Wi-Fi setup, 14-28 day shipping, email-only support, slow firmware, voice data to China-based servers |
| AIBI Pocket (Living.AI) | $249 | Pocket/wearable, small head motion | (unverified) | Cloud ChatGPT | about 2 h claimed; one buyer reports 20 min | None | Closed | Shipping | "Not worth the price", battery |
| Eilik (Energize Lab) | $139.99 | Desk figure, 4 EM3 servos | MCU | None; scripted emotions, no Wi-Fi | 450 mAh, about 1.5 h | None | Closed | Shipping; successor Eiliko from $59.90 | Defects, support, repetitive |
| Loona (KEYi) | $429-499 | 4-wheel pet, moving ears; DoF (unverified) | Quad Cortex-A53 + 5 TOPS NPU | Cloud GPT-4o, free "for the moment" | 1350 mAh, 1.5-2 h play | None today | Block coding only | Shipping | Battery, connectivity, app crashes, voice reliability, novelty gone "within a few weeks", thick carpet |
| Loona DeskMate (KEYi) | $299 | Motorised MagSafe iPhone dock + 165 W charger | The iPhone | Cloud LLM, "screen-aware" Slack/Zoom features | Mains | (unverified) | Closed | Kickstarter Apr 2026: $721,816, 3,166 backers; ship date July 2026 (maker's claim) | Too new |
| LOOI | $189-239 (Kickstarter $129) | Wheeled phone cradle | Your phone | Cloud ChatGPT | Phone | (unverified) | Closed | Shipping | Phone overheats after 1-2 h, ties up phone, refunds |
| Miko 3 / Miko Mini | $249-299 / $99-149 | Wheeled tablet-face for kids | Android-class | Proprietary cloud | (unverified) | Miko Max $99-180 per year | Closed | Shipping | "A small tablet dressed as a robot", content behind paywall, billing/cancellation |
| Moflin (Casio) | $429 / £369 | Furry palm pet, head/neck motion | MCU | On-device emotion model, no speech, no LLM | about 5 h | Optional care club (Japan) | Closed | Shipping; about 10,000 sold in Japan (secondary source, date unclear) | Price, motor whir, limited behaviour |
| Ropet | $169 Kickstarter early bird; retail (unverified) | Furry desk pet, screen eyes | (unverified) | Optional ChatGPT; moving to own multimodal model | (unverified) | (unverified) | Closed | Shipped 5 months late in batches | Delays |
| Mirumi (Yukai) | ¥19,800 (about $130) | Bag charm, head turn | MCU | None | (unverified) | None | Closed | Japan retail from 2026-04-23 | Does very little, by design |
| Enabot EBO X / Air 2 | $999 / about $199 | Rolling camera ball | (unverified) | Alexa (from memory); LLM chat mode (unverified) | (unverified) | Optional cloud storage (unverified) | Closed | Shipping | Rugs and thresholds, software bugs, poor audio |
| KATA Friends (SwitchBot) | $699.99 / €599.99; Japan ¥129,800 (unverified in fact-check) | Plush wheeled pet | (unverified) | **On-device LLM**; cloud chat mode (unverified) | (unverified) | Required in Japan from ¥1,980 per month; terms vary by market (unverified) | Closed | Global launch 2026-05-12 (unverified) | Camera plus subscription criticised in French press |

### B. Open and developer platforms

| Product | Price | Form, DoF | Compute | AI | Battery | Open? | Status | Complaints / limits |
|---|---|---|---|---|---|---|---|---|
| **Microduck** (Pollen / Hugging Face) | $399 preorder (whether introductory: unverified); packs $39 / $39 / $119 (unverified) | About 25 cm biped, about 800 g **[corrected]**, 15 Dynamixel XL330 servos **[added]** | RK3566 on a Radxa Zero 3W, 50 Hz policy loop; 1 GB RAM / 32 GB (unverified) | RL locomotion; an official `autod` autonomy daemon (wander, laser chase, ball play, ToF obstacle avoidance) ships switched off; no official LLM persona, but 44 community agent/MCP projects are listed **[corrected]** | NP-F550 (2S), about 1 h (runtime unverified) | Software Apache-2.0; hardware design files CC BY-SA-NC (non-commercial) | Preorder; first units targeted Dec 2026 | Lifts about 100 g (unverified); "not a household helper"; unreviewed |
| Reachy Mini (Pollen / Hugging Face) | Lite $399, Wireless $499 (unverified); launched at $299 / $449 (from memory) | Desk head-and-body, 30 x 20 x 15.5 cm extended, 1.475 kg **[corrected]**, 9 Dynamixel servos: 6-DoF head on 6x XL330-M288-T, body yaw on 1x XC330-M288-PG, 2 antennas on XL330-M077-T | Raspberry Pi CM4, 4 GB RAM / 16 GB flash (Wireless) | Conversation app defaults to Hugging Face realtime backend, no API key; has remember/forget memory; MCP tools only from Hugging Face Spaces, not arbitrary MCP URLs | Wireless: LiFePO4 2,000 mAh, 6.4 V, 12.8 Wh; runtime (unverified) | Software Apache-2.0; hardware design files CC BY-SA-NC (non-commercial) **[corrected from "fully open source"]** | 10,000+ sold (unverified); about 90-day delivery (unverified) | Dead doc links, first-boot failures, motor overload/vibration needing PID tuning; cannot move around |
| Open Duck Mini v2 | BOM target under $400, DIY | About 42 cm biped; 14 servos (kit reseller, unverified; Feetech STS3215) | Raspberry Pi Zero 2W + BNO055 IMU | RL walking policy only | (unverified) | Apache-2.0 | Community project | **[corrected]** Eye LEDs, a projector, antennas and a speaker amp are now optional "expression features" in the runtime and wiring docs; a camera is still a to-do and no microphone is documented (the README line that calls all four missing dates from Jan 2025). Thin docs; describes itself as a mini Disney BDX |
| StackChan (M5Stack) | $59 Kickstarter, $99 retail ($125 with remote) | Palm-size face, pan + tilt servos | ESP32-S3 | XiaoZhi cloud agent in factory firmware | Small | Open source | Kickstarter Jan 2026; about $3.58M raised per BackerKit listing | Toy-grade; cloud-only brains |
| xiaozhi-esp32 firmware | Free (MIT); boards about $10-30 (unverified) | Any of 70+ ESP32 boards | ESP32-C3/S3/P4 | Qwen / DeepSeek via cloud; MCP for device control | n/a | MIT, about 34k GitHub stars on 2026-11-30 **[corrected from 28k]** | Active | Voice box, not a robot |
| Doly (Limitbit) | about $399 (aggregator, undated) | Tracked desk bot, two round-screen eyes | Raspberry Pi CM4 | Edge AI, offline capable | (unverified) | Open design | Delivery record (unverified) | Little independent review |
| Claude Desktop Buddy (Anthropic) | about $30 of hardware (unverified; the repo gives no cost) | ESP32 desk pet (M5StickC Plus) | ESP32 | Shows Claude Cowork / Claude Code Desktop permission prompts and recent messages over BLE; approve/deny from the device | Small | Open reference code (MIT-style licence) | Developer Mode only; "isn't an officially supported product feature" **[quote corrected]** | Not a robot; shows Anthropic tolerates maker hardware around Claude |

### C. Upper references and not-for-sale

| Product | Price | What it is | Status and lesson |
|---|---|---|---|
| Amazon Astro | $1,599, invite-only (May 2026) (unverified) | Wheeled Alexa robot with periscope camera | Sold to a few thousand homes (unverified). Verdict: "too much Alexa, not enough Astro". Successor in development; Fauna Robotics purchase, March 2026 (unverified) |
| Samsung Ballie | Never priced | Rolling projector ball | Shelved Jan 2026; "active innovation platform" (unverified in fact-check: Bloomberg was blocked; consistent with reviewer's memory) |
| Sony aibo ERS-1000 | $2,899.99 incl. 3-year cloud plan (unverified); renewal about $300 per year (third-party figure) | 22-axis dog (from memory), about 2 h battery | Japan sales end when stock runs out, announced 2026-06-25 (unverified); personality growth stops without the plan |
| LOVOT 3.0 (GROOVE X) | ¥599,500 + from ¥9,900 per month | Wheeled huggable robot | Reportedly stops operating if the plan is cancelled |
| Unitree Go2 | Air $1,600; Pro $2,800; EDU about $3,790 | 15 kg quadruped, 12 motors (from memory), 4D LiDAR, 8,000 mAh, 1-2 h, 7-8 kg payload | Price/performance anchor. Air is not programmable; SDK needs Pro/EDU (unverified; the reviewer's memory is that only EDU officially supports SDK development, so check before buying one as a dev platform) |
| Hengbot Sirius | $699 Kickstarter, later about $1,299 | Small LLM robot dog | "Built for nerds" (TechRadar) |
| Zeroth M1 / W1 | $2,899 / $4,999-5,599 | Small humanoid / tracked hauler | CES 2026; shipment (unverified) |
| Unitree R1 | $4,900-5,900 (US resellers up to $8,990) | 25 kg humanoid, about 1 h | Shipping since April 2026 |
| Realbotix Echo Tabletop | $11,950 + from $19.99 per month | 17-DoF desk humanoid; can use ChatGPT, Claude or Gemini | Deliveries second half of 2027 |
| 1X NEO | $20,000 or $499 per month (unverified in fact-check: both sources were blocked; the two prices match the reviewer's memory of the Oct 2025 launch, the six-month minimum is not re-checked) | Home humanoid, remote-operator "Expert Mode" | Customer deliveries not independently confirmed in the latest coverage found |
| Familiar (Colin Angle) | Not announced | Furry small-dog quadruped, Jetson Orin, on-device, does not talk | Unveiled May 2026; no date |
| Disney BDX | Not for sale | Park and film character; 2 Nvidia Jetsons, 5 actuators per leg, 4 in head/neck | Proves the appeal; Disney keeps it in-house |

## 3. Why Jibo, Anki, Kuri and Moxie died, and what happened to the robots

| Company | Product, price | Money | Cause | Owners' robots |
|---|---|---|---|---|
| Jibo | $899 desk social robot | About $76M raised (venture plus crowdfunding) | Shipped years late into a market where smart speakers did more for under $100; thin skills | Assets sold to SQN Venture Partners (2018). In March 2019 robots told owners the servers would be switched off. Later bought by NTT Disruption for health/education (from memory) |
| Anki | Cozmo $180, Vector $249 | More than $200M raised (unverified in fact-check; consistent with reviewer's memory) | Low-margin toy hardware, seasonal sales, no recurring revenue; a funding round collapsed in April 2019 | Digital Dream Labs bought the assets (Dec 2019), added a paid membership, then suffered outages and unfilled orders; Pennsylvania AG lawsuit, Sept 2024 (unverified in fact-check). The community's Wire-Pod kept Vectors alive (confirmed: free, open-source MIT server for the Anki Vector, Vector 2.0 included; it needs a computer left running at home) |
| Mayfield Robotics (Bosch) | Kuri, $699 | Bosch-funded | Bosch found "no business fit"; price versus a single camera-on-wheels use | Cancelled July 2018 before broad shipping; deposits refunded; company closed 2018-10-31 |
| Embodied | Moxie, $799 kids' robot | Venture-funded | Cloud LLM cost on every unit; a funding round failed in Dec 2024 (unverified in fact-check; consistent with reviewer's memory) | No refunds, no support staff (unverified). OpenMoxie (local server, MIT) is confirmed on GitHub: it needs a home computer running Docker and the owner's own OpenAI account, and newer content modules are missing. Only robots that took the enabling OTA before servers closed on 2025-01-30 can use it (unverified; the brief's version number 24.10.803 could not be confirmed, and OpenMoxie's own docs name release 24.10.801 as the one that enabled a custom server endpoint) |

Common pattern: (a) the robot's mind lived on the company's servers; (b) one-time hardware revenue was paying for recurring cloud cost; (c) scripted content ran out in weeks (the IEEE Spectrum post-mortem names "canned simplicity and limited scope"); (d) the price was judged against a $50 smart speaker.

## 4. Gaps nobody fills today

1. **Real agentic usefulness.** No shipping consumer robot acts on the owner's own mail, calendar, files, code or tools. Closest: Reachy Mini's app (MCP tools limited to Hugging Face Spaces), xiaozhi (MCP for gadget control), Loona DeskMate (screen-aware Slack/Zoom). None carries the owner's existing skills and connectors. **[corrected]** This gap is narrower than it looks: hobbyists have already published MCP servers and Claude-driven agent layers for Microduck (44 listed in a community index, mostly simulator-only). Anyone with Claude Code and one of those MCP servers can point their own agent at a duck for free once units ship. The open ground is the finished, supported, voiced product, not the idea.
2. **A finished walking character.** Microduck walks but is a kit for learners. BDX is not sold.
3. **Long-term memory the owner can read and edit.** Reachy Mini has basic remember/forget tools; the closed robots have shallow or opaque memory.
4. **No-brick guarantee.** Only the open platforms give one, and they are not finished products.
5. **Repairability.** Servo-level spares are rarely sold. Microduck's swappable camera battery is the best precedent.
6. **Fair AI pricing.** Robots either hide the cost (Loona's "free for the moment") or charge a fee (Miko, KATA, aibo, LOVOT). Nobody offers "bring the AI plan you already pay for".
7. **Trust.** AI toys were hit by a safety scandal (PIRG's Nov 2025 report on FoloToy's GPT-4o bear; OpenAI suspended the developer). An adult-first, transparent product is open ground.

## 5. How a Claude-brained duck can win, and what would be hype

**Defensible**

- **Bring your own Claude, zero inference cost to us.** This removes the cost line that killed Moxie. Routes per Anthropic's docs (read 2026-11-30 and re-read at source in the fact-check pass):
  - **Route A, the owner's own API key.** This is what Anthropic tells developers who build on the Agent SDK to use. Since 2026-10-07 Max, Ultra and Team plans include monthly API credits that work with the Agent SDK and `claude -p` through a key from a linked Console organization: $100 per month on Max, $200 on Ultra, $20 / $100 per Standard / Premium Team seat (pooled, capped at $500). Unused credits expire each billing cycle. Free, Pro and Enterprise plans get none. **[added]** On this route the owner's claude.ai connectors and account skills do **not** load.
  - **Route B, the unmodified Claude Code binary, preinstalled, with the owner signing in through Anthropic's own flow**, usage billed to the owner. We must accept Anthropic's Commercial Terms and may not remove, disable or restrict any sign-in method built into the binary. **[added]** This is the only route on which the owner's claude.ai connectors and account skills arrive without manual setup (connectors are fetched in terminal and Agent SDK sessions; account skills are documented as syncing in terminal sessions, and a non-interactive run needs `CLAUDE_CODE_SYNC_SKILLS=1`). Its costs: sign-in is a browser flow (the robot must hand the owner a link or code), the login expires and has to be renewed in a browser, the credential sits in a plain file on the robot (`~/.claude/.credentials.json`, mode 0600), and plan limits "assume ordinary, individual usage", which an always-on robot may exceed. A one-year token from `claude setup-token` avoids the renewals but cannot fetch claude.ai connectors.
  - **Not permitted "unless previously approved":** our own "Sign in with Claude" screen, collecting or relaying subscription credentials, or an agent we build on the Agent SDK that runs on the owner's claude.ai login.

  Agent SDK, `claude -p` and third-party app usage currently "still draw from your subscription limits" when signed in with a plan (help article; a planned change was paused on 2026-06-15). The help article and the legal page are not perfectly aligned on third-party apps, and the legal page itself says to contact Anthropic sales about permitted authentication for a given use case, so **get the exact onboarding flow confirmed in writing by Anthropic before building it.**
- **The robot as a body for the owner's existing agent.** Expose motion, gaze, voice and sensors as tools (an MCP server on the robot). On Route B the owner's connectors and account skills come along; on Route A they must be set up again on the robot as local MCP servers and skill files. **[corrected]** No shipping product has this, but it is not an empty field: community MCP servers and Claude-driven agent layers for Microduck already exist (simulator-only so far).
- **Unbrickable by design.** Published local protocol, owner-held credentials, an offline personality tier, and a written end-of-life commitment. This is a direct answer to Jibo, Vector and Moxie.
- **Character-grade motion.** RL walking with animation-style expressiveness is now proven at low cost (Open Duck Mini, Microduck). Their *software* is Apache-2.0 (confirmed). Microduck's and Reachy Mini's hardware design files are Creative Commons BY-SA-NC, non-commercial (confirmed in Pollen's READMEs), so the body must be our own.
- **Repairable.** Standard bus servos, swappable battery, sold spares, published exploded views.

**Hype to avoid**

- "Does chores" or "home helper": a 25-40 cm biped lifts about 100 g and cannot handle stairs or thick carpet.
- "All-day battery": small bipeds get about 1 hour active. Promise self-docking, not endurance.
- "Instant conversation": agent turns with tools take seconds. A fast voice layer must cover the gap.
- "Private / on-device AI": not true if the brain is a cloud model. Say what leaves the house.
- "Learns and feels like a pet", "safe for kids": unprovable, and the area with active regulatory heat.
- "Best in class against everything": Microduck will be cheaper and Hugging Face has the larger community. Win on finished experience and agent usefulness, not on price or DoF count.

## 6. Realistic price bands

| Band | Who is there | What a buyer expects |
|---|---|---|
| Under $150 | Eilik, Mirumi, StackChan, Miko Mini | Charm, 2-4 servos, no walking. Impulse gift |
| $250-500 | EMO, Loona, Vector, Moflin, Reachy Mini, **Microduck** | Works out of the box, voice chat, about 1-2 h battery. Microduck sets the hardware anchor: 15 motors and legs for $399 |
| $600-1,000 | KATA Friends, Sirius, EBO X, Apple (future, about $1,000) | Finished product: self-docking, reliable speech, premium materials, 2-year warranty, real daily use |
| $1,500-3,000 | Astro, aibo, Go2, Zeroth M1 | Whole-home mobility or very high build quality. Sony and Amazon struggled here |
| $5,000+ | R1, W1, Echo, NEO | Humanoid body or labour. Different market |

Cost sanity check: Open Duck Mini's BOM target is under $400 for 14 hobby bus servos (STS3215 class, roughly $16 each in one unrelated published BOM (unverified)) plus a Pi Zero. At a normal 2.5-4x hardware multiple that is a $1,000-1,600 retail product. **[corrected]** Microduck does not use custom actuators: Pollen's repositories show 15 off-the-shelf Dynamixel XL330 servos, the same family as Reachy Mini (XL330-M288-T). At single-unit list price those are about $24-27 each (from memory, unverified), so about $360-400 of servos alone before the board, battery, sensors and plastics. Pollen's $399 therefore implies volume servo pricing far below list and a thin, strategically subsidised margin (inference, not a sourced fact). A startup cannot match $399 on a comparable body.

## 7. What this means for our design

1. **Do not fight Microduck on price or as a dev kit.** Position one band up ($600-1,000) as the finished, voiced, self-docking character with an agent brain. Microduck owners are our warmest audience, not our rival's.
2. **Consider shipping the brain first.** If the reported preorders hold, about 30,000 open Pollen robots (10,000+ Reachy Mini plus about 20,000 Microduck; both figures unverified) will be in the field by mid-2027. A Claude agent harness that runs on them validates usefulness and memory before we tool a body. **[corrected]** Two cautions. (a) Claude Code needs 4 GB+ RAM. Reachy Mini Wireless's CM4 has exactly 4 GB; Microduck's board is reported at 1 GB (unverified). So on the duck the harness would run on the owner's computer or phone and reach the robot over its published JSON-RPC / WebRTC interface, not on the robot. (b) Free community agent layers for Microduck already exist in number, so a brain-only product has to win on finish, memory and the owner's own connectors, not on being first.
3. **Make the body original and visibly not BDX.** Open Duck Mini calls itself a mini BDX; Disney owns that look. Avoid the twin-antenna, goggle-eye, backward-knee silhouette. Take legal advice on trade dress.
4. **Design for the 1-hour reality.** Dock-first behaviour: the robot lives on its charger as a desk companion and gets up to walk for short, delightful moments.
5. **Owner-held brain, published protocol, offline tier, spare parts.** Put the no-brick promise in writing; it is the cheapest differentiator available.
6. **Adults and developers first.** Avoid the children's market until the safety and policy position is clear.
7. **Naming.** **[corrected]** "Claude Code" and "Anthropic" cannot be in the product, feature or company name or logo; plain-text "runs Claude Code" or "has Claude Code preinstalled" is allowed. For products built on the Agent SDK, Anthropic's branding guidelines allow "{YourName} Powered by Claude" and forbid "Claude Code" branding. "Claude" as part of the product name is not covered by any written allowance and needs Anthropic's written permission, so plan a name without it.
8. **Plan for low thousands of units in year one** and a business that survives on that.
9. **[added] Size the robot's computer for the agent.** Running Claude Code on the robot needs 4 GB+ RAM on ARM64 Linux (Debian 10+ / Ubuntu 20.04+) and a live internet connection. That rules out the Pi Zero 2W used by Open Duck Mini and puts a 4 GB CM4/CM5-class module at the floor, which adds cost and power draw against the hobby designs. The alternative is a thin robot that takes commands from Claude Code running on the owner's computer or phone.
10. **[added] Decide early between Route A and Route B (section 5).** "Uses your own connectors and skills with no setup" is only true on Route B (subscription sign-in in the unmodified binary), which is also the route that needs a browser sign-in, periodic renewal and Anthropic's written comfort. Route A (API key) is simpler and clearly allowed, but the owner re-adds their tools on the robot.

## Sources

Opened and read at source in the fact-check pass (2026-11-30)
- https://github.com/pollen-robotics/microduck (README, docs/design/architecture.md, docs/design/robotd-design.md, docs/design/autonomous.md, docs/project/roadmap.md, docs/faq.md; Apache-2.0)
- https://github.com/pollen-robotics/microduck_rl (README: Dynamixel XL330 actuator model, about 800 g, hardware files CC BY-SA-NC)
- https://github.com/joeynyc/awesome-microduck (unofficial community index: preorder date, $399 store listing, 44 agent/MCP projects; secondary source)
- https://github.com/pollen-robotics/reachy_mini (README and docs/source/platforms/reachy_mini/hardware.md: datasheet, licences)
- https://github.com/pollen-robotics/reachy_mini_conversation_app (README)
- https://github.com/apirrone/Open_Duck_Mini (README) and https://github.com/apirrone/Open_Duck_Mini_Runtime (README: expression features)
- https://github.com/jbeghtol/openmoxie (README, doc/MoxieOverview.md)
- https://github.com/kercre123/wire-pod/wiki/FAQ
- https://github.com/anthropics/claude-desktop-buddy (README, LICENSE)
- https://github.com/78/xiaozhi-esp32 (star count and licence through the GitHub API)
- https://code.claude.com/docs/en/legal-and-compliance
- https://code.claude.com/docs/en/agent-sdk/overview (login note, branding guidelines)
- https://code.claude.com/docs/en/setup (system requirements)
- https://code.claude.com/docs/en/authentication (login flow, expiry, long-lived token, credential storage)
- https://code.claude.com/docs/en/mcp (claude.ai connectors: when they load)
- https://code.claude.com/docs/en/skills (account skill sync)
- https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-plan
- https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans
- https://www.anthropic.com/legal/trademark-guidelines
- https://www.anthropic.com/legal/commercial-terms

Microduck, Reachy Mini, Open Duck Mini
- https://pollen-robotics.com/microduck/blog/introducing-microduck/ (blocked for direct fetch; via search)
- https://techcrunch.com/2026/08/27/hugging-face-is-selling-a-cute-399-open-source-duck-robot-microduck/ (via search)
- https://www.microduck.shop/md-01-specifications/ (not re-opened; the community index gives Pollen's product page as pollen-robotics.com/microduck and its store as store.pollen-robotics.com, so check who runs microduck.shop before relying on it)
- https://www.eesel.ai/blog/microduck
- https://www.cnx-software.com/2026/08/28/microduck-a-duck-like-biped-robot-designed-for-physical-ai-experimentation-and-fun/
- https://www.thestandard.com.hk/finance/article/341576/Hugging-Faces-duck-robot-powered-by-a-Chinese-chip-sold-over-10000-units
- https://www.businessinsider.jp/article/2608-hugging-faces-duck-robot-hits-sales-roller-skate/
- https://resellcalendar.com/news/news/pollen-robotics-microduck-preorder-sold-out-reseller/
- https://openelab.io/blogs/learn/microduck-vs-open-duck-mini
- https://huggingface.co/blog/reachy-mini
- https://github.com/pollen-robotics/reachy_mini_conversation_app (fetched)
- https://www.seeedstudio.com/blog/2026/01/06/reachy-mini-an-open-journey-built-together-with-hugging-face-pollen-robotics-seeed-studio
- https://www.jeffgeerling.com/blog/2026/testing-reachy-mini-hugging-face-robot/ (via search)
- https://github.com/apirrone/Open_Duck_Mini (fetched)
- https://hackaday.com/2025/04/05/disneys-bipedal-bdx-series-droid-gets-the-diy-treatment
- https://aifitlab.com/products/openduckmini-open-source-version-of-the-bdx-droid
- https://arxiv.org/html/2603.09051 (STS3215 unit cost in a published BOM)

Anthropic policy and Claude hardware
- https://code.claude.com/docs/en/legal-and-compliance (fetched)
- https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-plan (fetched)
- https://github.com/anthropics/claude-desktop-buddy (fetched)
- https://www.cnx-software.com/2026/05/16/anthropics-open-source-claude-desktop-buddy-turns-esp32-s3-devices-into-interactive-ai-desk-companions/

Disney BDX
- https://www.techradar.com/streaming/entertainment/disney-store-is-finally-releasing-bdx-droids-figures-and-they-look-fantastic
- https://bleedingcool.com/collectibles/disney-parks-debuts-new-star-wars-bdx-droid-factory-figure-set/
- https://wdwnt.com/2026/05/bdx-droid-bucket-release-date-details-for-walt-disney-world/
- https://thewaltdisneycompany.com/behind-the-bdx-droids/

Desk and companion robots
- https://www.attorneygeneral.gov/?p=30224 (Pennsylvania AG v. Digital Dream Labs)
- https://github.com/kercre123/wire-pod/wiki/FAQ
- https://ifixit.com/Device/Anki_Vector
- https://os-vector.github.io/vector-docs/5.-Hardware/index.html
- https://www.originofbots.com/news/digital-dream-labs-restores-vector-server-access-november-2024-revives-discontinued-robot
- https://www.hackster.io/news/living-ai-s-emo-pet-uses-1-2-tops-of-neural-compute-performance-to-liven-up-your-desk-cc42a5372c04
- https://keyirobot.com/en-us/blogs/buying-guide/emo-robot-technical-review-problems (competitor source)
- https://keyirobot.com/blogs/buying-guide/aibi-pocket-pet (competitor source)
- https://store.energizelab.com/products/eilik
- https://www.notebookcheck.net/Eiliko-pre-orders-go-live-Energize-Lab-s-next-gen-AI-charm-bot-starts-at-59-90.1125100.0.html
- https://keyirobot.com/products/loona
- https://blog.robozaps.com/b/loona-robot-review
- https://www.cnx-software.com/2026/04/20/loona-deskmate-an-iphone-powered-ai-desk-companion-that-doubles-as-a-165w-gan-charging-station/
- https://www.trustpilot.com/review/looirobot.com
- https://the-gadgeteer.com/2025/03/27/miko-3-the-ai-powered-learning-robot-review-a-small-tablet-dressed-as-a-robot/
- https://www.notebookcheck.net/Casio-brings-its-Moflin-furry-robot-to-the-more-markets-including-the-US-for-429.1117319.0.html
- https://www.tomsguide.com/ai/this-ai-pet-is-the-cutest-thing-i-ever-reviewed-and-my-cat-loves-it-too
- https://www.engadget.com/home/ropet-is-the-cute-as-hell-emotional-robot-at-ces-2025-that-the-modern-furby-wishes-it-could-be-214046211.html
- https://www.huxiu.com/article/4849087.html
- https://techbuzz.ai/articles/mirumi-companion-robot-launches-on-kickstarter-for-118
- https://www.techradar.com/home/home-security/enabot-ebo-x-review
- https://www.prnewswire.com/de/pressemitteilungen/switchbot-officially-launches-kata-friends-ai-pets-that-truly-grow-with-you-302768017.html
- https://www.watch.impress.co.jp/docs/news/2082227.html
- https://www.cnx-software.com/2026/01/13/m5stack-stackchan-is-a-cute-open-source-ai-desktop-robot/
- https://www.backerkit.com/projects/m5stack/stackchan-the-first-co-created-open-source-ai-desktop-robot
- https://github.com/78/xiaozhi-esp32
- https://www.cnx-software.com/2024/02/20/doly-autonomous-ai-powered-robot-raspberry-pi-cm4/
- https://www.originofbots.com/robot/doly-by-limitbit-inc-details-specifications-rating

Upper references
- https://the-gadgeteer.com/2026/05/20/home-robots-available-2026/
- https://www.techrepublic.com/article/news-amazon-new-home-robot-astro-fauna-robotics/
- https://www.eweek.com/news/amazon-acquires-fauna-robotics-humanoid-sprout/
- https://www.bloomberg.com/news/articles/2026-01-07/samsung-s-rolling-ballie-robot-indefinitely-shelved-after-delays
- https://www.ctvnews.ca/sci-tech/article/sony-discontinues-japan-sales-of-robot-puppy-aibo/
- https://helpguide.sony.net/aibo/ers1000/v1/en/contents/TP0001970140.html
- https://blog.robozaps.com/b/sony-aibo-review
- https://bestcalendar.jp/press/150016 (LOVOT pricing)
- https://www.unitree.com/go2
- https://www.hackster.io/news/unitree-launches-next-generation-go2-quadrupedal-robot-platforms-starting-at-1-600-17fa0d4304c8
- https://www.roboticscenter.ai/blog/unitree-price-list-2026
- https://shop.unitree.com/products/unitree-r1
- https://www.cnx-software.com/2025/08/04/hengbot-sirius-is-a-trainable-ai-robotic-dog-for-consumers-and-developers/
- https://www.techradar.com/computing/i-went-hands-on-with-hengbot-sirius-an-ai-robot-that-left-me-wanting-more
- https://www.notebookcheck.net/WALL-E-is-back-Zeroth-Robotics-unveils-affordable-home-robot.1198035.0.html
- https://www.originofbots.com/news/realbotix-launches-echo-tabletop-a-11950-lifelike-desktop-humanoid-that-speaks-over-100-languages
- https://www.businesswire.com/news/home/20251027434628/en/1X-Launches-NEO-The-Robot-Redefining-Life-at-Home
- https://1x.tech/order
- https://www.therobotreport.com/inside-colin-angle-bid-build-companion-robots-familiar/
- https://www.macrumors.com/guide/apple-robot/
- https://www.androidheadlines.com/2026/11/apple-homeview-ultra-robot-delay-2028.html

Failures and safety
- https://techcrunch.com/2019/03/04/the-lonely-death-of-jibo-the-social-robot/
- https://techcrunch.com/2019/04/29/cozmo-maker-anki-is-shutting-its-doors
- https://en.wikipedia.org/wiki/Anki_(American_company)
- https://www.therobotreport.com/anki-assets-acquired-by-digital-dream-labs/
- https://spectrum.ieee.org/mayfield-robotics-cancels-kuri-social-home-robot
- https://spectrum.ieee.org/anki-jibo-and-kuri-what-we-can-learn-from-social-robotics-failures
- https://www.axios.com/2024/12/10/moxie-kids-robot-shuts-down
- https://pirg.org/articles/moxie-robot-open-source/
- https://www.npr.org/2025/11/20/nx-s1-5612689/ai-toys
- https://pirg.org/texas/resources/ai-toys-fine-print/

## Verification log

Fact-check pass, 2026-11-30. Status meanings: **confirmed** = opened at a primary source and it says this; **corrected** = the source says something different and the brief was changed; **unverifiable** = the source could not be opened in this pass, so the claim is neither confirmed nor refuted and carries "(unverified)" in the text. "Memory" means the reviewer's model knowledge, which is weak or absent for events after mid-2026 and is not a substitute for a source.

Limits of this pass: web search was unavailable (session budget used up), and the network policy allowed only github.com, raw.githubusercontent.com, code.claude.com, support.claude.com and anthropic.com. Blocked hosts that have to be allowed for a second pass: pollen-robotics.com, store.pollen-robotics.com, huggingface.co, www.microduck.shop, techcrunch.com, www.cnx-software.com, en.wikipedia.org, www.attorneygeneral.gov, pirg.org, www.axios.com, www.bloomberg.com, www.ctvnews.ca, helpguide.sony.net, www.prnewswire.com, www.businesswire.com, 1x.tech, www.thestandard.com.hk, www.techradar.com.

| # | Claim checked | Status | What the check found | Source opened |
|---|---|---|---|---|
| 1 | Microduck hardware: 25 cm, about 780 g, 15 motors, RK3566 with 1 GB / 32 GB, camera, 8x8 ToF, two IMUs, mic, speaker, NP-F550, about 1 h | corrected | Pollen's repos say "about 25 cm and 800 g", "fifteen servos" that are Dynamixel XL330 on one Dynamixel-protocol bus, RK3566 on a Radxa Zero 3W, 50 Hz loop, camera, 8x8 ToF (VL53L5/8CX), IMU board plus head IMU, mic and speaker, 2S NP-F550. Weight changed to about 800 g; servo type added. RAM, storage and runtime are not stated in the repos: unverified | github.com/pollen-robotics/microduck (README, docs/design/architecture.md, robotd-design.md); github.com/pollen-robotics/microduck_rl |
| 2 | Microduck price $399 introductory, preorders 2026-08-27, deliveries before Christmas 2026, packs $39/$39/$119, lifts 100 g | unverifiable | Pollen's pages and store were blocked. A community index on GitHub repeats $399 preorders, the 27 Aug 2026 date and a December 2026 shipping target, and Pollen's roadmap says "Preorders are open". "Introductory", pack prices and payload are not corroborated anywhere reachable. The brief's spec source microduck.shop is not the store the index names (store.pollen-robotics.com) | github.com/joeynyc/awesome-microduck (secondary); microduck docs/project/roadmap.md |
| 3 | Microduck demand: $2.6M in 24 h, 20,000 preorders, 4-6 month wait; Reachy Mini 10,000+ sold; best sellers about 20,000 | unverifiable | All three sources blocked. Note the cited Hong Kong headline itself says "over 10,000 units" for the duck, so the 20,000 figure and the split between duck and Reachy Mini need a direct read. Do not size a market or a partner base on these numbers yet | none reachable |
| 4 | Microduck software Apache-2.0, 3D files CC BY-NC-SA | confirmed | GitHub lists both repos as Apache-2.0; the microduck_rl README says "Hardware design files are licensed under Creative Commons BY-SA-NC". Several derivative projects restate CC BY-NC-SA 4.0 for the meshes | github.com/pollen-robotics/microduck; github.com/pollen-robotics/microduck_rl |
| 5 | Open Duck Mini v2: Apache-2.0, BOM under $400, Pi Zero 2W, about 42 cm, "miniature BDX Droid", eyes/camera/speaker/mic missing | corrected | First five points confirmed word for word. The "missing" line is a README update dated 22/01/2025; the runtime and wiring docs now cover eye LEDs, a projector, antennas and a MAX98357 speaker amp as optional expression features. Camera is still a to-do; no microphone is documented. Servo count (14) is not stated in the README | github.com/apirrone/Open_Duck_Mini; github.com/apirrone/Open_Duck_Mini_Runtime |
| 6 | Anthropic: no third-party Claude.ai login or routing through Free/Pro/Max/Ultra credentials; Agent SDK developers use API keys; unmodified Claude Code binary may be preinstalled if each end user signs in and is billed directly | confirmed | The legal page says all of this. Extra conditions the brief lacked, now added: we must agree to the Commercial Terms, may not "remove, disable, or restrict any authentication method built into it", may not "pay for, resell, or intermediate" usage, and plan limits "assume ordinary, individual usage". The Agent SDK page words the ban as "Unless previously approved", and the legal page points to Anthropic sales for use-case questions | code.claude.com/docs/en/legal-and-compliance; code.claude.com/docs/en/agent-sdk/overview |
| 7 | "Claude" may not be part of the product, feature or company name | corrected | The written rule covers "the Claude Code or Anthropic names or logos". Plain-text "has Claude Code preinstalled" / "runs Claude Code" is allowed. Agent SDK branding guidelines allow "Claude Agent" and "{YourAgentName} Powered by Claude" and forbid "Claude Code" branding. Other uses of Anthropic's marks need written permission (Trademark Guidelines: only "as specifically permitted by us") | code.claude.com/docs/en/legal-and-compliance; code.claude.com/docs/en/agent-sdk/overview; anthropic.com/legal/trademark-guidelines |
| 8 | Agent SDK, `claude -p` and third-party app usage draw from plan limits (change paused 2026-06-15); since 2026-10-07 Max, Ultra and Team get monthly API credits usable with the Agent SDK through a linked Console API key | confirmed | Both dates and both statements are on the help page. The linked article gives the amounts: Max $100 per month, Ultra $200, Team $20 per Standard seat and $100 per Premium seat pooled up to $500; no rollover; Free, Pro and Enterprise are not eligible; claimable after seven days on the plan | support.claude.com/en/articles/15036540; support.claude.com/en/articles/17154008 |
| 9 | "Inherit the owner's skills and connectors" on either route | corrected | Connectors "are fetched only when your active authentication method is a claude.ai subscription login"; they are not loaded with `ANTHROPIC_API_KEY`, `apiKeyHelper`, a third-party provider or a `claude setup-token` token. Account skills sync into terminal sessions signed in with a claude.ai account, not into API-key sessions. So the promise holds only on the subscription-login route | code.claude.com/docs/en/mcp; code.claude.com/docs/en/skills; code.claude.com/docs/en/authentication |
| 10 | "A Claude agent harness that runs on [Reachy Mini and Microduck]" | corrected | Claude Code's system requirements are "4 GB+ RAM, x64 or ARM64 processor" on Ubuntu 20.04+/Debian 10+/Alpine 3.19+ with internet. Reachy Mini Wireless has a CM4 with 4 GB (meets the floor). Microduck's RAM is unconfirmed (1 GB reported) and a Pi Zero 2W has 512 MB, so on those the harness runs off-robot. Login is a browser flow, expires, and is stored in `~/.claude/.credentials.json` | code.claude.com/docs/en/setup; code.claude.com/docs/en/authentication; reachy_mini hardware datasheet |
| 11 | Reachy Mini: $399 / $499 now, $299 / $449 at launch; 9 servos; CM4; app defaults to Hugging Face backend with no API key, remember/forget memory, MCP limited to Hugging Face Spaces; "fully open source" | corrected | Confirmed at source: 9 Dynamixel servos (6x XL330-M288-T, 2x XL330-M077-T, 1x XC330-M288-PG), CM4 with 4 GB / 16 GB, 1.475 kg, 30 x 20 x 15.5 cm, LiFePO4 2,000 mAh 12.8 Wh, and all three app claims. Corrected: hardware design files are CC BY-SA-NC, not open for commercial use; size and mass updated. Prices and units sold: unverified (store and blog blocked; launch prices match memory) | github.com/pollen-robotics/reachy_mini (README, hardware.md); github.com/pollen-robotics/reachy_mini_conversation_app |
| 12 | Section 6: $399 "implies custom low-cost actuators" | corrected | Microduck uses 15 off-the-shelf Dynamixel XL330 servos (firmware v46 or newer), the family Reachy Mini uses. The price therefore implies volume pricing and thin margin, not a cheaper actuator design. XL330 list price is from memory and unverified | microduck docs/design/robotd-design.md; microduck_rl README |
| 13 | "No competitor has this" (robot as body for the owner's agent); "no shipped companion persona known" | corrected | Still true of shipping products. But a community index lists 44 agent, MCP and LLM-brain projects for Microduck, 30 marked simulator-only, including MCP servers and a Claude-capable agent CLI; and Pollen ships an `autod` autonomy daemon (off by default). The index is unofficial and its entries are self-described | github.com/joeynyc/awesome-microduck (secondary); microduck docs/design/autonomous.md |
| 14 | Embodied closed Dec 2024 after a failed round; $799 Moxie left without refunds; OpenMoxie works only for robots that took OTA 24.10.803 before 2025-01-30 | unverifiable | Axios and PIRG blocked. Closure and price match memory. OpenMoxie's repo is real (MIT, local Docker server, needs the owner's OpenAI account); its docs name firmware 24.10.801, not 24.10.803, as the release that enabled a custom endpoint, and give no cut-off date | github.com/jbeghtol/openmoxie (README, doc/MoxieOverview.md) |
| 15 | Anki raised $200M+, closed April 2019; DDL bought assets Dec 2019; Pennsylvania AG sued DDL Sept 2024; Wire-Pod keeps Vectors working | unverifiable (Wire-Pod part confirmed) | Wikipedia and the AG site blocked; the dates match memory. Wire-Pod confirmed: "a free and open-source server solution for Vector", MIT, last pushed Nov 2026, needs a computer left on. Its FAQ says DDL's servers "have been down for a long time", which sits awkwardly with the brief's "restored Nov 2024" | github.com/kercre123/wire-pod/wiki/FAQ |
| 16 | Samsung shelved Ballie indefinitely, Jan 2026, "active innovation platform", never priced | unverifiable | Bloomberg blocked. Consistent with memory | none reachable |
| 17 | Sony to stop aibo ERS-1000 sales in Japan (announced 2026-06-25); US price $2,899.99 with 3-year plan; about 2 h battery | unverifiable | Both sources blocked; the announcement postdates the reviewer's reliable memory | none reachable |
| 18 | Amazon Astro still invite-only at $1,599 (May 2026); Amazon bought Fauna Robotics, March 2026 | unverifiable | All three sources blocked. $1,599.99 and invite-only match memory of earlier years; current status not checked | none reachable |
| 19 | SwitchBot KATA Friends: global launch 2026-05-12, $699.99 / EUR 599.99, on-device LLM, Japan plan from JPY 1,980 per month | unverifiable | Both sources blocked | none reachable |
| 20 | 1X NEO: $20,000 or $499 per month (six-month minimum), partly remote-operated, deliveries unconfirmed | unverifiable | Both sources blocked. The two prices and the remote "Expert Mode" match memory of the Oct 2025 launch; the minimum term and delivery status were not re-checked | none reachable |
| 21 | Disney BDX not sold as a robot; only a $49.99 figure 4-pack and a $29 popcorn bucket | unverifiable | Both sources blocked | none reachable |
| 22 | Claude Desktop Buddy: about $30 ESP32 desk pet, BLE, approve/deny, Developer Mode, "not a supported product feature" | confirmed (quote and cost adjusted) | Targets ESP32 with the M5StickCPlus library; shows permission prompts over BLE with approve/deny buttons; needs Developer Mode; exact words are "isn't an officially supported product feature". No hardware cost is given in the repo | github.com/anthropics/claude-desktop-buddy |
| 23 | xiaozhi-esp32: MIT, about 28k stars | corrected | MIT confirmed; 34,028 stars on 2026-11-30 | GitHub API, repo 78/xiaozhi-esp32 |
