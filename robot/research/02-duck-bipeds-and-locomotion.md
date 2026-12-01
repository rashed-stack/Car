# 02: Duck-style bipeds and how a small team makes one walk

Research brief, 2026-11-30. Prices are as seen on 2026-11-30 unless a date is given. A dash in a table cell means the figure was not found.

**How this was checked.** Web search worked. Direct page fetches worked only for GitHub (github.com, raw.githubusercontent.com); arXiv, Disney Research, Pollen Robotics, Google Sheets and most news and shop sites were blocked from this session. So: anything cited to a GitHub file was read directly (several numbers below were computed from the published source files); anything cited to another site was seen through search-result extracts only. Items I could not confirm are marked "(unverified)".

**Fact-check pass (2026-11-30, second reviewer).** Seventeen claims were re-checked; the results are in the "Verification log" at the end, and corrections are written into the text. In that pass web search was not available at all, and page fetches reached only GitHub and the npm and PyPI package registries. So repository contents, licences, training configurations, Dynamixel and Robstride specifications were re-checked against primary sources, while every US$ shop price, the press figures and the K-Scale story could not be re-checked and now carry "(unverified)".

---

## 1. Bottom line

1. **A $399 walking duck already exists.** Hugging Face / Pollen Robotics opened pre-orders for **Microduck** on 2026-08-27: 25 cm, 800 g, 15 servos, walks, gets up, kicks, and roller-skates on passive wheels that the owner fits by hand. Press reported more than 10,000 pre-orders; the 20,000+ figure and the slip of new orders past Christmas 2026 are (unverified). No retail unit is confirmed shipped as of 2026-11-30. It is the productised descendant of Open Duck Mini. We cannot win on "small cheap duck that walks".
2. **Microduck ships no LLM agent, but the gap is narrower than it first looked.** The roadmap dated 2026-08-26 called the autonomous brain "The biggest untracked gap". Since then the repository has gained `autod`, an autonomy daemon (design doc dated 2026-11-12): idle behaviour, laser-dot and ball play, obstacle avoidance from the head depth sensor and a map. It is a scripted behaviour engine, off by default, with no language model. The FAQ says "the NPU takes a small detector and little more", so "anything larger belongs off the robot". But the architecture document explicitly designs for "a server-side program (e.g. an LLM) that observes and controls the robot" and says this "must be easy", through a JSON-RPC control lane that needs no WebRTC. A community list already shows 44 agent projects for Microduck, including MCP servers and command-line agents driven by Claude, OpenAI or Gemini; 30 are marked simulation-only and the list says none has run on a shipped retail unit. Pollen's other robot, Reachy Mini, already has an official LLM conversation app. So a Claude-driven Microduck is something any owner can assemble. What remains open is a finished, integrated companion product, not the idea.
3. **Walking is now a repeatable, open recipe on hobby servos, demonstrated up to about 2.1 kg** (Open Duck Mini's model mass; "under about 2.5 kg" is my extrapolation). The whole toolchain is open (mostly Apache-2.0). A usable gait trains in 1 to 2 hours on one GPU and runs as an ONNX file at 50 Hz on a Raspberry Pi Zero 2 W. It is not effortless: Open Duck's issue tracker still has builders stuck ("Not moving forward", 2026-09-03), and one university Microduck replica reports servo overheating that slows its loop to about 40 Hz until the walk diverges.
4. **Mass decides everything.** The working duck bipeds hold one bent leg at roughly one third to 60% of actuator peak torque (my estimate, see section 5). Up to about 2.5 kg, Feetech bus servos cope (about US$20 for an STS3215, about US$100 at Western resellers for the stronger STS3250; both prices unverified); at 4 kg you need quasi-direct-drive motors at US$125-190 each from resellers (unverified). The maker's own list price in China is far lower: CNY 499 for the Robstride RS05 and CNY 598 for the RS00.
5. **Recommendation:** prototype a true walker at about 36-38 cm and no more than 2.5 kg on Feetech STS3250 servos, with driven wheels in the feet as a designed-in second mode. Ship a product that walks for character and rolls for distance. Note that driven wheels in the feet with automatic switching have no precedent among the robots surveyed here: Microduck's roller mode uses passive wheels that the owner fits by hand (section 7).

---

## 2. Reference robots

| Robot | Height / mass | Joints | Actuators | Compute | Price or BOM | Licence | Status (Nov 2026) |
|---|---|---|---|---|---|---|---|
| **Disney BDX** | 0.66 m / 15.4 kg | 5 per leg + 4 neck/head | Unitree A1 (34.0 N-m peak) at hip roll, hip pitch, knee; Unitree Go1 (23.7 N-m) at hip yaw, ankle, neck pitch; Dynamixel XH540 (4.8 N-m) in the head (paper's Table VI as transcribed by the librebdx reproduction) | 2x Jetson (secondary source, unverified) | Not for sale | Proprietary | Park character; RSS 2024 paper |
| **Microduck** | 25 cm / 0.8 kg (0.74 kg in the published model) | 14 + beak | 15x Dynamixel XL330 (M288 variant per community build logs; the official repos say only "XL330"), run from a 2-cell pack at 6.5-8.2 V | Rockchip RK3566: Radxa Zero 3W on development units; the docs also describe a custom "beta" board, which a community index says is in bring-up for production; 1 GB RAM (unverified) | US$399 | Software Apache-2.0; STL meshes CC BY-NC-SA 4.0 (non-commercial); no CAD, BOM or PCB files are published | Pre-order; first deliveries targeted Dec 2026; none confirmed shipped |
| **Open Duck Mini v2** | 42 cm / about 2.1 kg (sum of link masses in the published model) | 5 per leg + 4 head, + 2 antenna | 14x Feetech STS3215 7.4 V | Pi Zero 2 W | EUR 321-388 BOM | Apache-2.0 | Walking since spring 2025; 4.8k stars, issues still opened Nov 2026 |
| **BDX-R** (student thesis) | Full BDX size | Legs; head on roadmap | 16x Robstride | (unverified) | About US$2,800 (motors or whole build; sources differ) | MIT / Apache-2.0 | Walks according to press (unverified); the mjlab repo's own roadmap still lists "Deploy the policy on real robot" as open (last commit 2026-06-02) |
| **OpenBDX** | Full size | BDX layout | Unitree A1 (hip roll/pitch, knee), Unitree Go-M8010-6 (ankle, hip yaw, neck), Dynamixel XH540 (head) | (unverified) | Files behind registration | (unverified) | Walks; mjlab + PPO |
| **Berkeley Humanoid Lite** | About 0.8-1 m / 16 kg (height and mass unverified) | 22 (unverified) | BLDC + 3D-printed cycloidal gearboxes | — | Under US$5,000 | Code MIT; other assets CC BY-SA 4.0 | Active |
| **ToddlerBot 2.0** | 0.56 m / 3.4 kg | 30 | Off-the-shelf servos (Dynamixel, unverified) | Jetson Orin NX 16 GB | Under US$6,000 | Code MIT; design CC BY-NC-SA | Active (2.0 Aug 2025; new paper Jan 2026) |
| **Zeroth-01 / Z-Bot** | About 40 cm / 2 kg (unverified) | 12-18 (sources conflict) | Feetech bus servos | RISC-V | BOM from US$350 | MIT | Orphaned: see K-Scale |
| **K-Scale K-Bot** | Full humanoid | — | — | — | US$8,999 (unverified) | Hardware CERN-OHL-S-2.0; software MIT per the repo's licence files, GPL v3 per its README | **Company wound down Nov 2025**, deposits refunded, IP open-sourced (unverified in the fact-check pass) |
| **Hiwonder AiNex** | Small humanoid | 20-24 | HX-35H / HX-12H bus servos | Pi 5 | About EUR 1,044 (sold out) / $1,399.99 (RobotShop Canada, currency unstated) | Closed kit | On sale; scripted inverse-kinematics gait, not learned |
| **ODRI Bolt** | Small, point feet | 3 per leg | Torque-controlled modules shared with Solo | — | (unverified) | BSD-3 | Research; RL walking paper Aug 2025 |
| **Reachy Mini** (does not walk) | 28 x 16 cm / 1.5 kg | 6-DOF head, body yaw, 2 antennas | — | Lite: host PC. Wireless: Pi CM4 | US$399 / US$499 (launched at $299 / $449) (unverified) | Software Apache-2.0; hardware files CC BY-SA-NC | More than 10,000 sold (unverified) |

**K-Scale:** the company no longer exists (unverified in the fact-check pass: the news sites were unreachable, and the company's GitHub organisation page and K-Bot README carry no shutdown notice). As first reported: financing failed, it had under a month of runway, and the founder's letter of 2025-11-04 cancelled K-Bot orders and released the IP. The K-Bot repository's licence files are CERN-OHL-S-2.0 and MIT, but its README says the software is GPL v3; have counsel read the files before reusing anything. Treat Zeroth-bot code as reference only; its last commit is dated 2025-05-23.

**Reachy Mini** matters as proof that a US$399-499 expressive robot with no locomotion at all sells five figures (sales figure unverified). Expression and software carried it, not mobility. Its official repository lists a "Conversation App: Talk naturally with Reachy Mini (powered by LLMs)", so the same vendor that sells Microduck already ships an LLM companion experience on its other robot.

---

## 3. Open Duck Mini v2 in detail

**BOM** (official spreadsheet as transcribed by a community build log on 2026-11-17; euro prices, mostly Amazon France). The fact-check pass re-read the transcription and re-added the lines (they sum to EUR 387.60); the official Google Sheet itself was not reachable. The project README says only "The full BOM cost should be under $400".

| Item | Qty | EUR each | EUR total |
|---|---|---|---|
| Feetech STS3215 **7.4 V** (C001, 1:345, "19 kg") | 14 | 14.00 | 196.00 |
| BNO055 IMU | 1 | 40.00 | 40.00 |
| Raspberry Pi Zero 2 W | 1 | 26.08 | 26.08 |
| microSD | 1 | 10.00 | 10.00 |
| Waveshare Bus Servo Adapter (A) | 1 | 5.00 | 5.00 |
| Molicel P30B 18650, 3000 mAh, 30 A | 2 | 5.00 | 10.00 |
| 2S holder, 2S BMS, 5 V UBEC, switch, charger, connectors | — | — | 41.87 |
| Foot contact switches (SS-10) | 4 | 1.00 | 4.00 |
| 9 g servos for antennas | 2 | 3.33 | 6.66 |
| Inserts, about 500 g PLA, sleeving, cables | — | — | 47.99 |
| **Total** | | | **387.60** (floor 321.10) |

Servos are just over half the cost. Not in the sheet but needed for expression: I2S amplifier (MAX98357A) and speaker, eye LEDs, camera, microphone, bearings, screws. Battery is about 22 Wh.

**How it walks** (read from the source):

- **Simulation:** Open Duck Playground, built on the JAX/MJX generation of MuJoCo Playground, PPO via Brax, reusing the Berkeley Humanoid hyper-parameters. Physics at 500 Hz, **policy at 50 Hz**. Install caution: its `pyproject.toml` asks for `playground>=0.0.3` with no upper bound, and the `playground` package on PyPI moved to the MuJoCo Warp rewrite at version 1.0.0 on 2026-11-06 (1.1.0 on 2026-11-23, Python 3.12+ only). Pin `playground<=0.2.0` to reproduce Open Duck's training; the repository's last commit is 2025-08-05.
- **Actuator model:** each STS3215 was characterised on a pendulum bench with Rhoban's BAM tool and is modelled as a position actuator with kp 13.37 N-m/rad, force limit +/-3.23 N-m, armature 0.027, friction loss 0.068, damping 0.56, plus a passive +/-0.5 degree backlash hinge on every joint. Joint speed is clipped to 5.24 rad/s (50 rpm).
- **Reward:** velocity tracking plus an imitation term against a reference gait from a parametric walk engine (the approach of the Disney paper), plus alive bonus and small torque and action-rate penalties.
- **Domain randomisation:** floor friction 0.5-1.0; joint friction x0.9-1.1; armature x1.0-1.05; link masses x0.9-1.1; torso mass +/-0.1 kg; centre of mass +/-5 cm; kp x0.9-1.1; action and IMU delay configured as 0-3 control steps, but the code draws both delays with an exclusive upper bound (`jax.random.randint`), so the effective range is 0-2 steps (0-40 ms); random pushes every 5-10 s; sensor noise.
- **Deployment:** ONNX file run by a Python loop at 50 Hz on the Pi Zero 2 W; targets = default pose + 0.25 x action; servo firmware P gain 30 on legs, 8 on head.
- **Performance envelope:** the commanded range it is trained for is only **+/-0.15 m/s forward**, +/-0.2 m/s sideways, +/-1 rad/s turning. That is about 0.5 km/h.
- **Timeline:** README says mechanical design "pretty much finalized" 2025-01-22, "big progress on sim2real" 2025-02-07; press reported it "waddling nicely" and surviving shoves by 2025-04-05. Roughly ten weeks from frozen mechanics to robust walking, by two specialists who had already built a v1.

**Licence caveat.** The files are Apache-2.0, but the design is explicitly "a miniature version of Disney's BDX Droid". The licence does not clear Disney/Lucasfilm rights in the look. Use the software and method; do not use the shape.

---

## 4. What Disney published about BDX

The paper (Grandia, Knoop, Hopkins, Wiedebach, Bishop, Pickles, Müller, Bächer; RSS 2024, arXiv 2501.05204) gives the method, not the CAD:

- 15.4 kg total (torso 5.8, neck and head 2.4, each leg 3.6); 0.66 m tall without antennas.
- 5 joints per leg, 4 in neck and head. Leg actuators are quasi-direct-drive, chosen for "high-bandwidth open-loop torque control"; the strongest have 34 N-m peak. The actuator types are in the paper itself, not a community inference: the librebdx reproduction transcribes the paper's Table VI as Unitree A1 (34.0 N-m; hip roll, hip pitch, knee), Unitree Go1 (23.7 N-m; hip yaw, ankle, neck pitch) and Dynamixel XH540 (4.8 N-m; head pitch, yaw, roll). The paper could not be opened in either pass, so this rests on that transcription.
- Design was driven by "creative intent and simplicity rather than functional requirements", with animators and mechanical designers iterating together.
- Control: RL policies trained with PPO to track artist-made reference animations, driven live by an animation engine and an operator interface. That the simulator was Isaac Gym is (unverified): no reachable source states it. The split into separate policies per motion type is supported by the reproduction, which builds seven policies in three classes (perpetual standing, periodic walking, episodic clips). Policy rate is 50 Hz and the low-level rate 600 Hz according to the same reproduction.
- An independent reproduction (librebdx) describes "paper-scale" training as 8,192 environments x 24 steps x 100,000 PPO iterations at 600 Hz physics, and reports that one such run takes about 40 hours on an idle RTX 4090 in mjlab. Per policy that is 20 to 40 times the 1-2 hours a Microduck gait needs; the reproduction's seven policies come to roughly 280 GPU-hours, which one desktop card can still do in under two weeks.
- Disney, NVIDIA and Google DeepMind are co-developing the open-source Newton physics engine (announced March 2025), which integrates with Isaac Lab and MuJoCo Playground.
- No consumer BDX robot exists. The only product found is a US$49.99 four-pack of poseable figures (May 2026) (unverified).

---

## 5. Actuators

| Actuator | Peak / stall | Continuous | No-load speed | Volts | Mass | Feedback and control | Backlash | Price |
|---|---|---|---|---|---|---|---|---|
| Feetech **STS3215** 7.4 V | 19 kg-cm (1.9 N-m); the SO-ARM100 project quotes 16.5 kg-cm at 6 V | — | about 50 rpm | 6-8.4 | 55 g | 12-bit magnetic encoder; position, speed, load, temp over TTL bus | 0.5 deg spec; about 1 deg measured by users | EUR 14 (BOM); US$13.89 / EUR 12.2 on Alibaba and CNY 97.72 on Taobao per the SO-ARM100 README |
| Feetech **STS3215** 12 V | 30 kg-cm (2.9 N-m), 2.7 A (stall torque corroborated by the SO-ARM100 README; current unverified) | 10 kg-cm (1.0 N-m) (unverified) | 45 rpm (unverified) | 4-14 | 55 g | Same | Same | US$19.90 DFRobot; US$22 Seeed; US$49.22 RobotShop (all unverified) |
| Feetech **STS3250** (all figures unverified) | 50 kg-cm (4.9 N-m), 4.2 A | 16 kg-cm (1.6 N-m) | 0.133 s/60 deg (about 75 rpm) | 6-12 | 74.5 g | Same; coreless motor, steel gears, aluminium case | Not published | US$97-125 at Western resellers, both out of stock; factory-direct far lower (unverified) |
| Feetech **HL-3625** | 25 kg-cm (2.5 N-m) | — | — | 5-8.4 | (unverified) | Adds a torque ("constant force") setpoint | — | About US$39 (unverified) |
| Dynamixel **XL330-M288** | 0.52 N-m at 5 V, 1.47 A (0.60 N-m at 6 V) | 0.10 N-m (maker's estimate, 20% of stall) | 103 rpm at 5 V | 3.7-6 | 18 g | 12-bit; current control | Not published by ROBOTIS; Microduck models +/-1 deg | US$27.49 (unverified) |
| Dynamixel **XC330-T288** | 0.92 N-m at 11.1 V, 0.80 A | — | 65 rpm at 11.1 V | 6.5-12 | 23 g | 12-bit; current control; metal gears | Not published | US$103.39 (unverified) |
| Dynamixel **XL430-W250** | 1.5 N-m at 12 V, 1.4 A | — | 61 rpm at 12 V | 6.5-12 | 57.2 g | 12-bit; no current control mode | Not published | US$49.90 (unverified) |
| Dynamixel **XM430-W350** | 4.1 N-m at 12 V, 2.3 A | — | 46 rpm at 12 V | 10-14.8 | 82 g | 12-bit; current (torque) control | 15 arcmin (0.25 deg), ROBOTIS e-manual | US$310.39 (unverified) |
| **Robstride RS05** | 5.5 N-m | 1.8 N-m at 100 rpm per the maker, and only with the aluminium heat sink its spec names (some resellers list 1.6) | 480 rpm | 15-60 (48 nominal) | 191 g | Two magnetic encoders (14-bit unverified); FOC torque control on CAN; 7.75:1 | Low, backdrivable (figure unverified) | Maker's list price CNY 499 (about US$70 at roughly 7.1 CNY per US$, rate unverified); US$110-155 at Western resellers (unverified) |
| **Robstride RS00** | 14 N-m | 5 N-m at 100 rpm (same heat-sink condition) | 315 rpm | 24-60 (48 nominal) | 310 g | Same; 10:1 | Same | Maker's list price CNY 598 (about US$84); US$159-185 at Western resellers (unverified) |
| **Damiao DM-J4310-2EC** (all figures unverified) | 7 N-m (newer variant 12.5) | 3 N-m (3.5) | 200 rpm | 24 | 300 g | Dual encoders; torque control on CAN; 10:1 | Same | US$125-186 |

Dynamixel specifications in this table were re-checked against the ROBOTIS e-manual source data, and Robstride specifications and list prices against the maker's own product table (specification dated 2026-07-13). No shop page could be opened in the fact-check pass, so every US$ price here is as the first researcher saw it in search extracts.

What the table means in practice:

- **Feetech** gives the most torque per dollar by a wide margin, but is slow, has about a degree of play, and overheats when held near stall (one user test tripped the 70 degree C cut-out after about 110 minutes of continuous motion). There is a recent report of stripped STS3215 gears on a robot arm.
- **Dynamixel** is better documented and more consistent, at roughly 5 to 11 times the price per N-m of stall torque (about US$7 per N-m for the STS3215 12 V against US$33 for the XL430, US$53 for the XL330 and US$76 for the XM430; computed from the unverified prices above). Its value is at the small end (XL330), which is exactly why Microduck is 800 g. Note what this says about Microduck's price: 15 XL330 servos at the US$27.49 retail price come to about US$412, more than the whole US$399 robot. If that retail price is right, Pollen must be buying far below retail or selling close to cost (my inference); a newcomer paying list prices cannot match it.
- **Quasi-direct-drive** motors are fast, quiet, backdrivable and give real torque control, so the simulator matches reality far better and a child grabbing a leg meets compliance, not a locked gearbox. They weigh roughly 3 to 5 times more per joint than a Feetech servo, cost 5 to 8 times an STS3215 at Western reseller prices (about 3.5 to 4 times at the maker's China list price), and need a 24-48 V bus. Their rated torque assumes a metal heat sink, which a plastic leg does not provide.

### Torque needed for a 35-45 cm, 2.5-4 kg duck

Reasoning: a duck walk is a permanent crouch. In single support the stance knee holds body weight times the horizontal distance from knee to the hip-ankle line: torque = m x g x l x sin(flexion/2), with l the thigh/shank length. I use 90 degrees of knee flexion as the working case. For scale, Open Duck Mini's published model has a 78.6 mm thigh, a 78.6 mm shank and hips 70 mm apart.

Checking this against three working robots gives ratios between about 1.7 and 3 (the first draft said "the same ratio each time"; the fact-check pass widened it):

| Robot | Static knee torque, one bent leg (my estimate) | Actuator peak | Peak / static |
|---|---|---|---|
| Microduck (0.8 kg, 42-49 mm links in the published model) | about 0.25 N-m | 0.52 N-m at 5 V, 0.60 N-m at 6 V (datasheet). The robot feeds its servos from a 2-cell pack (6.5-8.2 V in the training randomisation), so real peak is at least the 6 V figure | about 2.1-2.4x, more at full pack voltage |
| Open Duck Mini (2.1 kg) | about 1.1 N-m | 1.9 N-m datasheet (3.2 N-m in its fitted model) | 1.7-3x |
| Disney BDX (15.4 kg) | about 20 N-m, assuming thigh and shank of about 0.19 m (leg lengths unverified) | 34 N-m | about 1.7x |

Working robots therefore run at a peak-to-static ratio of roughly 2 to 3, and the full-size robot with torque-controlled motors gets by on less. For a product I would hold **2.5x or more**, because cheap servos are only rated for 20-33% of stall continuously and walking loads the knee at roughly 75% of the static figure on average. These are my estimates from a static formula, not measurements.

| Design point | Knee (peak / continuous) | Hip pitch peak | Hip roll peak | Hip yaw | Ankle | Cheapest actuator that fits the knee |
|---|---|---|---|---|---|---|
| 2.5 kg, 8 cm links | 3.5 / 1.1 N-m | 2.5-3 | 2 | 1 | 1.5 | STS3250, if its unverified 4.9 / 1.6 N-m figures hold. The STS3215-12V falls short of the rule: 2.9 N-m stall is only 2.1x the 1.4 N-m static load and its 1.0 N-m rating is below the continuous need |
| 3 kg, 8-9 cm links | 4.5 / 1.3 N-m | 3-4 | 2.5-3 | 1-1.5 | 2 | STS3250 at its limit; RS05 fits with better heat and speed margins |
| 4 kg, 10 cm links | 7 / 2.1 N-m | 5 | 4 | 2 | 2.5 | RS00; DM-J4310 only at its peak limit |

Only the knee column is derived from the formula; the other columns are my estimates from typical proportions.

Hip roll is set by the sideways offset of the body from the stance hip (about 4-5 cm). Ankle torque is capped by foot length (weight x distance from ankle to toe), so the ankle needs speed and low backlash more than torque. Speed also matters: the STS3215's 45-50 rpm is the likely reason Open Duck trains for only 0.15 m/s (my inference; 0.15 m/s is the commanded range in its config, not a measured top speed). For comparison, a university Microduck replica on 103 rpm XL330 servos reports walking at 0.25 m/s on the official policies.

---

## 6. Training and deploying a walking policy in late 2026

**Tooling has moved.** MuJoCo Playground's main branch is now built on MuJoCo Warp with RSL-RL (PyTorch); the original JAX/MJX/Brax environments are parked in a legacy `rss2025` folder and, in the README's words, "are no longer uploaded to PyPI after playground==0.2.0". PyPI confirms the timing: 0.2.0 on 2026-03-16, then 1.0.0 on 2026-11-06 and 1.1.0 on 2026-11-23, now depending on `mujoco-warp` and `torch`. The change is three weeks old, so expect rough edges and stale tutorials. **mjlab** (Isaac Lab's manager-style API on MuJoCo Warp, Apache-2.0, version 1.6.1 on PyPI since 2026-11-15; the UC Berkeley origin is unverified) is what Microduck, OpenBDX and BDX-R all train on. Isaac Lab remains a sound choice (BDX-R maintains both) but is a heavier install. For a servo robot, the MuJoCo route is the practical default because BAM's servo models ship for it, including pre-fitted STS3215 and XL330 models.

**Recipe that both duck projects follow:**

1. Export CAD to a MuJoCo model; overwrite link masses with slicer estimates or weighed parts.
2. Fit each actuator type on a pendulum bench (BAM): voltage law, back-EMF, Stribeck and load-dependent friction.
3. Model backlash as a passive hinge in series (+/-0.5 to 1 degree), with the encoder reading through the play.
4. PPO, small MLP, 50 Hz, outputs joint position targets. Observations: gyro, projected gravity, joint positions and velocities, last action, command (Microduck: 61 values in, 14 out).
5. Reward = command tracking + imitation of a reference gait + regularisers.
6. Randomise friction, masses, centre of mass, gains, delays, pushes, and (Microduck) battery voltage and sag.
7. Export ONNX with the observation normaliser baked in; run it with ONNX Runtime on the robot.
8. Run the real robot software against a simulated body before touching hardware.

**Cost of training:** Microduck's README says a usable gait takes **1-2 hours at 4,096 environments on one CUDA GPU** (it does not name the GPU model); its `AGENTS.md` notes say gaits and fall recovery need 4,000-6,000 iterations and simple tricks about 1,000. A community toolkit times the whole path from a bare Linux machine to a usable gait and an exported ONNX file at about four hours on an RTX 5060 Ti (as described in a community list; not re-run). NVIDIA quotes about 4 hours on an RTX 4090 for a quadruped in Isaac Lab (unverified). One desktop with a 4090-class card is enough.

**On the robot:** 50 Hz on a Pi Zero 2 W is proven by Open Duck. Microduck holds 50.0 Hz on a non-real-time kernel (3 missed ticks in 15,022) with servos and IMU on one 1 Mbps bus.

**Failure modes actually recorded by these teams:**

- A policy that looks perfect in the viewer and fails on hardware because the exported network lacked the observation normaliser.
- A randomiser that silently accumulated centre-of-mass offsets "degraded every long run for months".
- A 5 mm error in a hand-typed standing height made a target unreachable for days.
- Penalties with the wrong sign were farmed by the policy (hopping on its rear).
- Joints parking on hard limits.
- IMU mounting bias: randomisation teaches tolerance but cannot remove a constant offset; calibrate per unit.
- Sim and real motor timing mismatch (the BDX-R student's main bug).
- Servo return-delay left at factory default costs 8 ms per tick across 16 devices, 40% of the budget.
- Servo overheating and overload latching; brown-outs as the pack sags.

**Realistic schedule for 1-3 people:**

| Path | To first steps | To robust flat-floor walking | To product-grade (carpet, thresholds, self-righting, hundreds of hours) |
|---|---|---|---|
| Build an existing open duck unchanged | 2-4 weeks | Immediate (pretrained policy) | Not applicable |
| Original body, reusing the open toolchain and bus servos | 6-10 weeks | 3-5 months | 12-18 months |
| Original body with custom or QDD actuators | 3-4 months | 6-9 months | 18-24 months |

These are my estimates, anchored on Open Duck's roughly ten weeks from frozen design to shove-proof walking (after a prior version) and the BDX-R bachelor thesis.

---

## 7. Alternatives to true walking

| | True walking | Passive or driven wheels in the feet | Wheel-leg balancer | Wheeled or tracked base with fake waddle |
|---|---|---|---|---|
| Precedent | Microduck, Open Duck | Passive wheels only: Microduck "roller" mode (wheels fitted by hand, then separate learned skating policies); several 2026 skating papers. No driven-wheel duck was found | Diablo (22.9 kg, US$2,899-5,999); TITA (24 kg, US$12,999); Upkie, StackForce, XGO-Rider kits (weights and prices unverified) | Most desk companions |
| Falls | Will fall; needs get-up | Statically stable if both feet stay down | Falls when power or control is lost | Essentially never |
| Speed | 0.15-0.3 m/s | 0.5-1 m/s | 1 m/s+ | 0.5-1 m/s |
| Noise | Constant gear whine and footfalls | Quiet while rolling | Quiet hub motors | Quietest |
| Runtime | About 1 h (Microduck: 2,600 mAh for about 1 h, from press, unverified) | Several hours rolling with driven wheels (my estimate; passive-wheel skating still works the leg servos) | Hours, but burns power standing | Longest |
| Leg actuator cost | 10 strong joints | 10 weaker joints + 2 wheel motors | 4-6 strong joints + 2 hub motors | 0-2 |
| Children and pets | Topple and pinch risk; scales with mass | Low | Moderate: fast, heavy for its size | Lowest |
| Carpet and thresholds | Can step over if trained on rough terrain | Small wheels stop at about 10 mm; can switch to stepping | Good | Depends on wheel size |
| Wow factor | Highest | High if legs still move | High but reads as "machine", not creature | Lowest |

Judgements in this table (noise, safety, wow) are engineering opinion, not measurements.

The important observation is that **the leading duck robot already supports wheels as a second mode**. Walking and rolling are not either/or. Two limits on that precedent, found in the fact-check pass: Microduck's wheels are passive (its training repo says "passive wheels under the feet"; the legs skate), and the switch is manual (its README says "Put wheels on, ask for roller mode, and it loads the other brain"). Whether the wheels come in the US$399 box is (unverified). Driven wheels in the feet with automatic switching, as recommended below, are therefore our own design risk, not a copied feature.

---

## 8. Recommendation

### (a) First prototype, 8-12 weeks

- **Weeks 1-3, learn the stack on known hardware.** Build one Open Duck Mini v2 (about EUR 400) and order a Microduck. Get train, export, deploy working end to end. These are lab mules, never shown as our design. Do not plan around the Microduck arriving in this window: first deliveries are only targeted for December 2026 and a new order will come later (date unverified). Its simulator, policies and daemons run today without hardware, which is enough to learn the stack.
- **Weeks 2-12, original body "P0".** About 36-38 cm, hard cap 2.5 kg. Ten leg joints: STS3250 at knee, hip pitch and hip roll; STS3215 12 V at hip yaw and ankle. Head and neck 3-4 joints on STS3215 or XL330. 3S pack, about 40-50 Wh.
- **Split the computer.** A small board (Pi Zero 2 W or Radxa Zero 3W) owns the 50 Hz loop and safety. A separate Pi 5 / CM5 class board runs the Claude Agent SDK harness and talks to the first through high-level intents (walk here, look there, sit). The agent must never be in the balance loop. Checked on the package registries: the Agent SDK publishes 64-bit ARM Linux builds (npm `@anthropic-ai/claude-agent-sdk` 0.3.332 has `linux-arm64` and `linux-arm64-musl` packages and needs Node 18.14 or later; PyPI `claude-agent-sdk` 0.2.189 has an `aarch64` wheel and needs Python 3.10 or later). There is no 32-bit ARM build, so the board must run a 64-bit OS. Memory needs were not checked (unverified); do not assume a 512 MB or 1 GB board is enough. Microduck's own architecture document reaches the same split: because of LLM latency the agent is a high-level controller ("go to the kitchen", "look at the person"), and "Reactive control stays local in `robotd`".
- **Train with mjlab + BAM**, reference-gait imitation, backlash and voltage-sag modelling from day one.
- **Design the feet to take a small driven wheel** so the fallback exists mechanically.
- **Gate at week 8:** if it cannot cross carpet and a 15 mm threshold reliably, demo in rolling mode and keep walking for flat floors.
- **Budget:** under US$1,500 per prototype in parts, one GPU workstation.

### (b) Product version

- **Hybrid locomotion:** learned walking for short, expressive moves; driven wheels in the feet for distance, quiet operation and battery life; automatic switch between them.
- **Mass target 3 kg or less.** Above that, actuator cost and fall energy both climb steeply.
- **Actuators:** small quasi-direct-drive units (RS05 class, about 5 N-m peak, under 200 g) at knee and hip pitch for quietness, compliance when grabbed, lifetime and simulator fidelity; bus servos elsewhere. At 4-6 QDD joints this adds roughly US$450-900 to BOM at today's Western reseller prices (unverified), so price the product accordingly or negotiate volume. Buying at the maker's China list price (CNY 499 per RS05) would put the same joints at roughly US$280-420 before shipping and duty, so get a direct quote before fixing the BOM. Check the heat path too: the maker's 1.8 N-m rating assumes an aluminium heat sink.
- **Copy Microduck's safety behaviours, not its hardware:** limp-fall predictor (goes slack when a fall is inevitable), self-righting, held-in-hand detection that pauses the policy, servo current limits, low-battery sit-down, signed updates with rollback.
- **Per-unit calibration** of joint zeros and IMU at the factory; it is on Microduck's own unfinished list.

---

## What this means for our design

- **Do not position against Microduck on price or on "it walks".** Position on character, size, and a brain that does real work through the owner's Claude account. Do not assume "it talks to Claude" is a moat by itself: Microduck's API is designed for off-robot LLM control and community MCP servers and Claude-driven agents for it already exist, in simulation for now. The defensible part is the finished experience: on-device voice and presence, skills and connectors working out of the box, safety, and a body designed around them. One point for counsel, outside this brief and from memory only (unverified): Anthropic's Agent SDK terms have restricted third-party products from offering claude.ai subscription login without approval, which bears directly on "the owner's Claude account".
- **Decide the mass budget before the look.** Every 500 g moves the actuator class. Give industrial design a hard 2.5 kg (prototype) / 3 kg (product) ceiling and a head that is no more than about 20% of total mass.
- **A short-legged, crouched silhouette is expensive**: it is the worst case for knee torque. Straighter legs or shorter links cut torque directly.
- **Reuse the open software, never the open shapes.** Open Duck's form is a miniature BDX; Microduck's meshes are non-commercial (CC BY-NC-SA 4.0) and its CAD, BOM and boards are not published at all; ToddlerBot's design is non-commercial (CC BY-NC-SA). Their training code (Apache-2.0 / MIT) is fine to build on. Microduck's robot description files (MJCF) are Apache-2.0, but they reference the non-commercial meshes, so do not ship anything derived from those meshes.
- **Plan for wheels from the first CAD sketch.** Foot volume, ankle clearance and wiring for a 30-40 mm driven wheel are cheap now and impossible to retrofit.
- **Keep the agent out of the reflex loop.** Policy at 50 Hz on a microcontroller-class board; Claude issues intents.
- **Budget one year, not one quarter, between "it walks in the lab" and "it survives a living room".**

---

## Not verified

- The Disney paper itself: arXiv and Disney Research were unreachable in both passes. Mass, height, actuator types, torque limits and control rates now rest on the librebdx reproduction's transcription of the paper's tables. The simulator (Isaac Gym), the on-board computers and Disney's own training wall-clock remain unverified.
- Microduck battery life "about one hour" is from press; Pollen's own roadmap lists "battery under load" among "two numbers deliberately left unmeasured".
- Microduck IMUs: for the head IMU the official cheat sheet names an LSM6DSV16X on the "beta" face board and a BMI088 on the Radxa development HAT. The part on the body IMU board (`imu_to_dxl`) is not named in the official docs read; a community clone of that board uses an LSM6DSV16X.
- Microduck RAM, battery capacity, whether roller wheels are in the box, and the exact servo variant (M288) are not stated in the official repositories.
- Microduck price, pre-order date and December 2026 delivery target: corroborated by an independent community index that links the store, but the store and press pages themselves could not be opened. Pre-order counts above 10,000 and the delivery date for new orders (one source says after April 2027) are unverified.
- All US$ shop prices are single-day reseller listings seen in search extracts; several items were out of stock; none could be re-opened in the fact-check pass. Factory-direct Feetech pricing was not checked. The CNY/US$ rate used for Robstride list prices is approximate.
- Feetech STS3250 specifications and STS3215 12 V rated torque, speed and current.
- Damiao DM-J4310-2EC specifications and prices.
- Backlash figures for Dynamixel XL330, XC330 and XL430 (ROBOTIS publishes none; XM430 is 0.25 degrees), Robstride and Damiao.
- Open Duck Mini's real weighed mass (2.1 kg is the simulation model).
- Open Duck Playground has no top-level LICENSE file; its source headers state Apache-2.0. Have counsel confirm before building a product on it.
- K-Scale's shutdown, refunds and the date of the founder's letter.
- Berkeley Humanoid Lite height, mass and joint count; Hiwonder AiNex, Diablo and TITA prices and weights; Reachy Mini current prices and units sold.
- Whether a third-party product may sign users in with their claude.ai subscription through the Agent SDK. This is a terms question for counsel, not checked here.

Resolved since the first draft: Microduck's roadmap was three months old, and an autonomy daemon (`autod`) has indeed been added since; no first-party LLM or agent feature has.

To close these gaps the session needs working web search and network access to arxiv.org, la.disneyresearch.com, pollen-robotics.com, store.pollen-robotics.com, docs.google.com, feetechrc.com, robotis.us, the reseller sites and the news sites cited below.

---

## Sources

Read directly (GitHub):

- https://github.com/apirrone/Open_Duck_Mini (README, LICENSE, docs/sim2real.md, docs/assembly_guide.md)
- https://github.com/apirrone/Open_Duck_Playground (README; `playground/open_duck_mini_v2/joystick.py`; `xmls/open_duck_mini_v2.xml`; `playground/common/randomize.py`; `runner.py`)
- https://github.com/apirrone/Open_Duck_Mini_Runtime (README; `scripts/v2_rl_walk_mujoco.py`)
- https://github.com/Johnyu88/duckbot-build-log/blob/main/docs/01-parts.md (community transcription of the official BOM, 2026-11-17)
- https://github.com/pollen-robotics/microduck (README; docs/design/robotd-design.md; docs/project/roadmap.md; docs/faq.md)
- https://github.com/pollen-robotics/microduck_rl (README; CLAUDE.md)
- https://github.com/Rhoban/bam
- https://github.com/google-deepmind/mujoco_playground
- https://github.com/homalozoa/librebdx
- https://github.com/BDX-R/BDX-R-MjLab , https://github.com/BDX-R/BDX-R-IsaacLab , https://github.com/KaydenKnapik/BDX-R-Description
- https://github.com/zeroth-robotics/zeroth-bot
- https://github.com/hshi74/toddlerbot
- https://github.com/mujocolab/mjlab

Added in the fact-check pass (read directly on 2026-11-30):

- https://github.com/pollen-robotics/microduck (main at commit 1f24c19, 2026-11-30: `docs/design/autonomous.md`, `docs/design/architecture.md` section 5, `docs/design/robotd-design.md`, `docs/project/slice-2-bringup.md`, `autod/`)
- https://github.com/pollen-robotics/microduck_rl (main at commit 0daab16, 2026-11-10: `README.md`, `AGENTS.md`, `LICENSE-MODELS.md`, `robot_walk.xml`, `microduck_constants.py`)
- https://github.com/joeynyc/awesome-microduck (community index: launch facts, agent tools, replicas, press links)
- https://github.com/rokbenko/quackd (agent CLI listing Claude among its model providers; Microduck support simulation-only)
- https://github.com/pollen-robotics/reachy_mini (README: Conversation App, licences)
- https://github.com/homalozoa/librebdx (`docs/REPORT.md`, `librebdx/rl/disney_actuator.py`: transcription of the Disney paper's Table VI)
- https://github.com/ROBOTIS-GIT/emanual (`_data/dxl_x_info.yml`: the data behind the official Dynamixel X-series specification tables)
- https://github.com/RobStride/Product_Information (README: maker's specification and list-price table, specification dated 2026-07-13)
- https://github.com/TheRobotStudio/SO-ARM100 (README: STS3215 variants, stall torque and Alibaba/Taobao prices)
- https://github.com/BDX-R/BDX-R-MjLab (README roadmap)
- https://github.com/kscalelabs and https://github.com/kscalelabs/kbot (organisation page and README)
- https://github.com/HybridRobotics/Berkeley-Humanoid-Lite (README)
- https://pypi.org/project/playground/ and https://pypi.org/project/mjlab/ (release dates and dependencies)
- https://www.npmjs.com/package/@anthropic-ai/claude-agent-sdk and https://pypi.org/project/claude-agent-sdk/ (supported platforms)

Seen through search results only:

- Disney paper: https://arxiv.org/abs/2501.05204 ; https://la.disneyresearch.com/wp-content/uploads/BD_X_paper.pdf ; https://la.disneyresearch.com/publication/design-and-control-of-a-bipedal-robotic-character/
- Official Open Duck BOM sheet: https://docs.google.com/spreadsheets/d/1gq4iWWHEJVgAA_eemkTEsshXqrYlFxXAPwO515KpCJc/
- Open Duck coverage: https://hackaday.com/2025/04/05/disneys-bipedal-bdx-series-droid-gets-the-diy-treatment ; https://botsnbeans.com/build-a-bot/open-duck-mini/
- Microduck: https://pollen-robotics.com/microduck/blog/introducing-microduck/ ; https://techcrunch.com/2026/08/27/hugging-face-is-selling-a-cute-399-open-source-duck-robot-microduck/ ; https://thenextweb.com/news/hugging-face-microduck-399-open-source-robot ; https://www.popsci.com/technology/microduck-robot-fall-learn-new-skills/ ; https://mezha.ua/en/news/hugging-face-microduck-robot-sales-314731/ ; https://www.digitaltoday.co.kr/en/view/99384/hugging-face-microduck-ai-duck-robot-sells-over-10000-units ; https://openelab.io/blogs/learn/microduck-vs-open-duck-mini
- OpenBDX: https://makezine.com/article/technology/robotics/openbdx-duck-robot-learning-to-waddle/
- BDX-R student build: https://www.tech360.tv/student-builds-bd-x-star-wars-droid-2026-18-05 ; https://www.techeblog.com/custom-built-disneyland-star-wars-droid-robot/
- K-Scale: https://www.humanoidsdaily.com/news/k-scale-labs-cancels-k-bot-orders-open-sources-all-ip-after-funding-fails ; https://www.therobotreport.com/6-lessons-learned-watching-a-robotics-startup-die-from-the-inside/
- Berkeley Humanoid Lite: https://arxiv.org/abs/2504.17249 ; https://engineering.berkeley.edu/news/2025/11/building-bots-on-a-budget/
- ToddlerBot: https://arxiv.org/abs/2502.00893 ; https://toddlerbot.github.io
- Bolt: https://open-dynamic-robot-initiative.github.io ; https://arxiv.org/html/2508.02194v1
- Hiwonder AiNex: https://openelab.io/products/ainex-pi5
- Reachy Mini: https://huggingface.co/blog/reachy-mini ; https://www.cnx-software.com/2026/03/24/hugging-face-reachy-mini-open-source-ai-robot-computer-raspberry-pi-cm4/
- Feetech: https://www.dfrobot.com/product-2962.html ; https://www.seeedstudio.com/STS3215-30KG-Serial-Servo-p-6340.html ; https://robotshop.com/products/feetech-12v-30kgcm-magnetic-encoding-servo-sts3215 ; https://openelab.io/products/feetech-sts3250-c001-ttl-servo ; https://rcdrone.top/products/feetech-sts3250-servo-motor ; https://rcdrone.top/products/feetech-hl-3625-servo-motor ; https://github-users.yhajoa.workers.dev/TheRobotStudio/SO-ARM100/issues/134 ; https://groups.google.com/g/hbrobotics/c/wMPp7it97i4
- Dynamixel: https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/ ; https://emanual.robotis.com/docs/en/dxl/x/xl430-w250/ ; https://emanual.robotis.com/docs/en/dxl/x/xm430-w350 ; https://robotis.us/dynamixel-xl330-m288-t ; https://www.robotshop.com/products/robotis-dynamixel-xm430-w350-t-smart-servo-actuator
- Robstride and Damiao: https://www.roboticscenter.ai/store/product/robstride-05/ ; https://www.roboticscenter.ai/store/product/robstride-00 ; https://rcdrone.top/collections/robstride ; https://openelab.io/blogs/learn/what-is-robstride05-lightweight-qdd-motor-wrists-grippers ; https://rcdrone.top/products/damiao-dm-j4310-2ec-v1-1-servo-motor ; https://openelab.io/de/products/damiao-brushless-servo-dm-j4310
- Training: https://arxiv.org/abs/2502.08844 (MuJoCo Playground) ; https://arxiv.org/abs/2601.22074 (mjlab) ; https://arxiv.org/abs/2410.08650 (BAM friction models) ; https://developer.nvidia.com/blog/closing-the-sim-to-real-gap-training-spot-quadruped-locomotion-with-nvidia-isaac-lab ; https://developer.nvidia.com/blog/announcing-newton-an-open-source-physics-engine-for-robotics-simulation/
- Skating bipeds: https://arxiv.org/abs/2601.04948 ; https://arxiv.org/pdf/2606.31807
- Wheel-leg robots: https://top3dshop.com/product/direct-drive-diablo-wheeled-bipedal-robot ; https://top3dshop.com/product/direct-drive-tita ; https://www.generationrobots.com/en/404099-diablo-self-balancing-wheel-leg-robot.html ; https://upkie.github.io/upkie ; https://wiki.seeedstudio.com/stackforce_mini_wheeled_legged_robot/
- Disney toys: https://www.disneystore.com/bdx-droid-factory-figure-set-star-wars-the-mandalorian-and-grogu-418140526647.html

---

## Verification log

Second-reviewer fact-check, 2026-11-30. Status is one of: **confirmed** (re-read in a primary source), **corrected** (the text above was changed), **unverifiable** (no reachable source in this pass; marked "(unverified)" above).

Limits of this pass, stated plainly: web search was not available (the shared search budget was already used up), and page fetches reached only github.com, raw.githubusercontent.com and the npm and PyPI registries. News sites, shop pages, arXiv, Disney Research, pollen-robotics.com and Google Sheets were blocked. Nothing below was confirmed from a shop page or a news article.

| # | Claim checked | Status | What was found | Source |
|---|---|---|---|---|
| 1 | Microduck: pre-orders 2026-08-27 at US$399; about 25 cm, about 800 g; walks, stands up, roller-skates; first deliveries before Christmas 2026 | Confirmed, with two additions | Size, mass, 15 servos and the skill list are in the official repos. Price, pre-order date and the December 2026 target are corroborated by an independent community index that links the store; the store and press pages were not reachable. Added: roller mode uses passive wheels fitted by hand; no retail unit is confirmed shipped | github.com/pollen-robotics/microduck (README); github.com/pollen-robotics/microduck_rl (README); github.com/joeynyc/awesome-microduck |
| 2 | Pre-orders above 10,000 and above 20,000; new orders slipped beyond Christmas 2026 | Unverifiable | The community index cites a business report of "sales passing 10,000 units". The 20,000+ figure and the slip could not be checked | github.com/joeynyc/awesome-microduck (press list); news sites blocked |
| 3 | Microduck: 14 XL330 + beak servo, RK3566 (Radxa Zero 3W), 50 Hz ONNX policy in Rust; software Apache-2.0, hardware files CC BY-SA-NC | Corrected | Confirmed: fifteen servos, XL330, RK3566, 50 Hz, Rust, ONNX, Apache-2.0. Corrected: the only hardware files published are STL meshes under CC BY-NC-SA 4.0; MJCF and export configs are Apache-2.0; no CAD, BOM or PCB files exist publicly ("CC BY-SA-NC" is the wording of the Reachy Mini repo). The Radxa Zero 3W is the development board; docs also describe a custom "beta" RK3566 board. RAM size and the M288 variant are not in the official repos. Servos run from a 2-cell pack (6.5-8.2 V) | microduck_rl `LICENSE-MODELS.md`, `README.md`, `microduck_constants.py`; microduck `README.md`, `docs/design/updater-design.md`, `docs/design/robotd-design.md` |
| 4 | Microduck roadmap (2026-08-26) lists the brain as not started and mentions no LLM or agent; FAQ says the NPU handles only a small detector | Corrected (out of date) | The roadmap text is as described, but the repo now contains `autod`, "the autonomous brain" (design doc dated 2026-11-12, status draft, off by default, no language model). The architecture doc explicitly targets "a server-side program (e.g. an LLM) that observes and controls the robot" and adds a JSON-RPC control lane for agents. Exact FAQ wording: "the NPU takes a small detector and little more". 44 community agent projects are listed, 30 marked sim-only | microduck `docs/project/roadmap.md`, `docs/design/autonomous.md`, `docs/design/architecture.md` (5.1-5.3), `docs/faq.md`; awesome-microduck |
| 5 | Open Duck Mini v2: about 42 cm, Apache-2.0, 14x STS3215 7.4 V, Pi Zero 2 W, BNO055; BOM EUR 387.60 (floor EUR 321.10), servos EUR 196 | Confirmed (BOM via a transcription) | README: "about 42 centimeters tall", "under $400"; LICENSE is Apache-2.0; 4.8k stars; newest issue dated 2026-11-29. BOM lines re-added to EUR 387.60 from the community transcription dated 2026-11-17; the official sheet was not reachable | github.com/apirrone/Open_Duck_Mini; github.com/Johnyu88/duckbot-build-log `docs/01-parts.md` |
| 6 | Open Duck training config: 50 Hz policy, 500 Hz physics, +/-3.23 N-m, +/-0.5 degree backlash, delay 0-3 steps, +/-0.15 m/s, about 2.1 kg | Corrected (one detail) | All values confirmed in the source (kp 13.37, armature 0.027, friction loss 0.068, damping 0.56, speed clip 5.24 rad/s; 15 bodies sum to 2.107 kg; links 78.65 mm; hips 70 mm apart). Correction: the delay is drawn with `jax.random.randint`, whose upper bound is exclusive, so the effective delay is 0-2 steps (0-40 ms). Added: the unpinned `playground>=0.0.3` dependency now resolves to the incompatible 1.x rewrite | Open_Duck_Playground `joystick.py`, `xmls/open_duck_mini_v2.xml`, `common/randomize.py`, `pyproject.toml` |
| 7 | Microduck training: usable gait in 1-2 hours at 4,096 environments on one CUDA GPU (mjlab, MuJoCo Warp, PPO); gaits and recovery need 4,000-6,000 iterations | Confirmed | README: "~1-2 h for a usable gait at 4096 envs"; notes: "simple episodic tricks ≈ 1000 iters at 4096 envs; gaits and curriculum-heavy recovery need 4000–6000". The notes are in `AGENTS.md` (`CLAUDE.md` only includes it). The GPU model is not stated | microduck_rl `README.md`, `AGENTS.md` |
| 8 | MuJoCo Playground main is on MuJoCo Warp + RSL-RL; JAX/MJX environments in `rss2025`, not on PyPI after 0.2.0 | Confirmed | README: JAX/MJX envs "are no longer uploaded to PyPI after playground==0.2.0". PyPI: 0.2.0 on 2026-03-16, 1.0.0 on 2026-11-06, 1.1.0 on 2026-11-23, depending on mujoco-warp and torch | github.com/google-deepmind/mujoco_playground; pypi.org/project/playground |
| 9 | Disney BDX: 15.4 kg, 0.66 m without antennas, 5 joints per leg + 4 neck/head, quasi-direct-drive legs with 34 N-m peak, PPO in Isaac Gym | Corrected (two points); paper itself not reachable | An independent from-the-paper reproduction gives the same mass split (5.8 / 3.6 x2 / 2.4 kg), 0.66 m, 50 Hz policy and 600 Hz low-level rate, and transcribes Table VI: Unitree A1 34.0 N-m, Unitree Go1 23.7 N-m, Dynamixel XH540 4.8 N-m. So the actuator types come from the paper, not from community inference. "Days of GPU time, far above hobby budgets" replaced by the measured figure: about 40 hours per policy on one RTX 4090. "Isaac Gym" could not be checked | github.com/homalozoa/librebdx `docs/REPORT.md`, `README.md`, `librebdx/rl/disney_actuator.py` |
| 10 | K-Scale Labs wound down in November 2025, refunded K-Bot orders, open-sourced K-Bot and Zeroth Bot | Unverifiable | Both cited news sites were blocked. The GitHub organisation page and the K-Bot README show no shutdown notice. Found: the kbot README says software is GPL v3 while the repo's licence files are MIT and CERN-OHL-S-2.0; zeroth-bot's last commit is 2025-05-23, MIT, "BoM starts at $350" | github.com/kscalelabs; github.com/kscalelabs/kbot; github.com/zeroth-robotics/zeroth-bot |
| 11 | Feetech STS3215 12 V (30 kg-cm stall, 10 kg-cm rated, 45 rpm, 55 g, US$19.90-22) and STS3250 (50 kg-cm, 16 kg-cm rated, 74.5 g, US$97-125) | Unverifiable (partly corroborated) | Corroborated: "The 12V version has a stall torque of 30kg.cm"; 7.4 V C001 at US$13.89 / EUR 12.2 / CNY 97.72. Not checkable: STS3215 rated torque, speed, current and Western prices; every STS3250 figure | github.com/TheRobotStudio/SO-ARM100 (README); dfrobot.com, seeedstudio.com, openelab.io, rcdrone.top blocked |
| 12 | Robstride RS05 (5.5 N-m peak, 1.6 N-m rated, 191 g, US$110-155), RS00 (14 N-m peak, 310 g, US$159-185), Damiao DM-J4310-2EC (7 / 3 N-m, 300 g, US$125-186) | Corrected (Robstride); unverifiable (Damiao, US$ prices) | Maker's table: RS05 rated 1.8 N-m at 100 rpm, 5.5 N-m peak, 191 g, 7.75:1, 48 V (15-60 V), 480 rpm, list price CNY 499. RS00 rated 5 N-m, 14 N-m peak, 310 g, 10:1, 48 V (24-60 V), 315 rpm, CNY 598. Rated torque requires the specified aluminium heat sink. No Damiao source reachable | github.com/RobStride/Product_Information (README) |
| 13a | Dynamixel specifications: XL330-M288 0.52 N-m, 18 g; XL430-W250 1.5 N-m, 57.2 g; XC330-T288 0.92 N-m at 11.1 V; XM430-W350 4.1 N-m, 82 g | Confirmed | All match the ROBOTIS e-manual data. Gaps filled: XC330-T288 is 23 g, 65 rpm; XL430 61 rpm at 12 V and has no current control mode; XM430 46 rpm at 12 V, 10-14.8 V, backlash 15 arcmin (0.25 degrees) | github.com/ROBOTIS-GIT/emanual `_data/dxl_x_info.yml` |
| 13b | Dynamixel prices: US$27.49, US$49.90, US$103.39, US$310.39 | Unverifiable | robotis.us and robotshop.com blocked. Note: 15 x US$27.49 is about US$412, above Microduck's US$399 retail price | — |
| 14 | Sizing rule: working ducks run at about 2x peak-to-static knee torque; knee targets 3.5 / 4.5 / 7 N-m at 2.5 / 3 / 4 kg; schedule 6-10 weeks to first steps, 12-18 months to product grade | Corrected (wording); the rest are the author's estimates | The arithmetic reproduces (static 1.39 / 1.77 / 2.77 N-m times 2.5). The "same ratio each time" claim was too tidy: Microduck feeds its XL330s from a 6.5-8.2 V pack, so its ratio is 2.1-2.4x or more; the three robots span about 1.7-3x. The STS3215 12 V does not meet the 2.5x rule at 2.5 kg. Schedules are estimates and cannot be verified | microduck_rl `robot_walk.xml`, `microduck_constants.py`; Open_Duck_Playground XML; ROBOTIS e-manual data |
| 15 | "The leading duck robot already ships wheels as a second mode" (basis for driven wheels in the feet) | Corrected | Microduck's wheels are passive and fitted by hand: "passive wheels under the feet"; "Put wheels on, ask for roller mode, and it loads the other brain". No driven-wheel duck precedent was found; in-box status of the wheels is unverified | microduck_rl `README.md` (task table); microduck `README.md` |
| 16 | "Walking is a solved recipe under about 2.5 kg on hobby servos" | Corrected (softened) | Largest hobby-servo walker in the cited sources is Open Duck at about 2.1 kg (model mass). Open issues and a replica's overheating report show it is repeatable but not effortless | Open_Duck_Mini issues list; awesome-microduck (CMU replica entry) |
| 17 | A Pi 5 / CM5 class board can run the Claude Agent SDK harness | Confirmed at package level | npm `@anthropic-ai/claude-agent-sdk` 0.3.332 (published 2026-11-24) ships `linux-arm64` and `linux-arm64-musl` builds, Node 18.14+; PyPI `claude-agent-sdk` 0.2.189 ships a `manylinux_2_17_aarch64` wheel, Python 3.10+. No 32-bit ARM build. Memory needs not checked | registry.npmjs.org; pypi.org/project/claude-agent-sdk |

Smaller fixes made while checking: Dynamixel's premium over Feetech is 5-11x per N-m by the brief's own prices (it said 5-15x); BDX-R's mjlab repo still lists real-robot deployment as open; ToddlerBot licences (code MIT, design CC BY-NC-SA) and the 2.0 release date (2025-08-25) were confirmed; BAM's library does include pre-fitted Feetech STS3215 and Dynamixel XL330-M288-T models; Microduck's 50.0 Hz loop figure (3 missed ticks in 15,022) and the 8 ms return-delay cost were confirmed in its docs.
