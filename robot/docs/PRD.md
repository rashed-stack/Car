# Product requirements: Risha

**What this means for you.**
- Risha is a desk-and-floor companion for adults who already pay for Claude. It is not a toy and not a walking robot on day one.
- It ships on wheels (the "Glide" body). The legs ("Wade") are a separate body on their own gates, and are never pre-sold.
- It connects to Claude in two ways. In **product mode** our own agent talks out loud, using an API key the owner provides or our optional plan; this works for everyone. In **owner mode** the owner's own Claude account runs on the robot; this is for developers, typed rather than spoken, until Anthropic confirms the details in writing.
- With on-device speech, running costs the owner about USD 6 a month in Claude usage. With cloud voice it is about USD 12-20 (estimates, unverified until measured in week 11).
- Every promise below has a test. The prototype has passed none of them yet; the robot does not exist yet.
- Revision C of the design makes the duck slower and more careful near desk edges, so that the physics model keeps every allowed move inside its edge-gap rules: top speed 0.18 m/s only where the depth camera confirms floor ahead, 0.15 m/s otherwise; no driving in the tall pose; reversing only back along the path just driven (0.05 m/s, at most 200 mm); arcs at 30 deg/s and turning on the spot at 50 deg/s (about 7.2 s for a full circle). Waddling is deferred.
- Six edge sensors (two on small side brackets) make it 204 mm wide over the brackets. It is rated only for desks with a square edge and a top the tyres grip (decision 34).
- The knock stays switched off until the week-7 bench measures the bill tip (decision 35). The stop button cuts the wheel motors' power and the wheels coast (decision 38).

Sources: [spec.json](../design/spec.json) (`audience`, `mobility`, `brain`, `privacy_crest`, `power`, `safety_limits`, `everyday_uses`, `demonstrations`), [MASTER_SPEC.md](../design/MASTER_SPEC.md) sections 2, 3, 8, 10, 11; briefs [03](../research/03-compute-sensors-audio-power.md) and [04](../research/04-claude-integration.md).

## 1. The product in one paragraph

Risha is a small duck-like companion with Claude running inside it. It sits beside you and works through your own tools. It glides across a desk or a hard floor to knock when something matters, and parks itself on its pad. Later the same brain can move onto a pair of walking legs. On the box: "Risha, Powered by Claude". The robot is about 309 mm tall sitting with the crest up, 204 mm wide over its side edge-sensor brackets (the shell is 176 mm) and 262 mm deep, and has a design mass of 2,522 g on wheels.

## 2. Who it is for, and who it is not for

| For | Not for |
|---|---|
| **Primary:** adults who already pay for Claude and use it for real work. Developers on Claude Code first, then other Pro, Max and Ultra subscribers. They want their agent to have presence, to ask before it acts, and to come and tell them when it is done | Children as primary users |
| **Secondary:** the other people in that household. They get guest abilities (conversation, timers, house controls) and visible privacy controls | Chores |
| | Security patrols |
| | Anyone who wants a walking robot on day one |

**Positioning.** A household object for adults. The box is marked 14+, and the account holder is 18 or older. No toy channels, no child profiles, no children's content. It is still meant to meet toy-grade pinch, small-part and battery-door rules, because children will be in the room; [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) section A10 lists the borrowed limits, none yet checked.

## 3. Promises, each with its test

| # | Promise | Test (pass when) | Where tested |
|---|---|---|---|
| P1 | It talks back quickly | End of speech to first spoken word: median at or under 1,350 ms, 95th percentile at or under 2,200 ms, over 200 turns (targets are estimates) | Week 11 |
| P2 | It never falls off a desk | Zero falls in at least 400 edge approaches (square, 30, 60, 80 degrees, edge-parallel, reversing, turning, three speeds) | Week 7, gate G1 |
| P3 | It parks and charges itself | At least 95% docking over 50 unattended sit, stand, glide 1 m, turn, dock cycles. "Unattended" means nobody touches or helps the robot; a person stays in the room, because the hand-built prototype pack is never left charging unattended | Week 8, gate G1 |
| P4 | It runs about 4 hours of mixed use, then docks itself to recharge | Mixed-use runtime of at least 4 h on one pack (spec estimate 4.3 h; 2.4 h if it moves all the time) | Week 8, gate G1 |
| P5 | It stops when the brain or the network fails | Brain or Wi-Fi killed while gliding: it stops and sits within 1.5 s, eyes still alive | Week 9 safety week |
| P6 | Privacy is physical | Crest flat: microphone and camera disappear from the computer's USB device list, amber light on; crest half: camera gone. Checked with a meter and the device list | Week 9 |
| P7 | It asks before acting for you | Anything that sends, deletes or shares needs a spoken yes or a crown touch from an unlocked owner. It never moves money | Week 9 limit sweep |
| P8 | It keeps working offline | With the internet off: wake word, sit, stand, come here, go to your pad, sleep, stop, timers, alarms, clock, battery, home lights through a local Home Assistant, notes queued; it says once that it is offline. Response about 1.0 s (estimate) | Week 5 (offline v0), week 9 |
| P9 | It cannot be bricked by us | Sets up and runs with no account with us. The body protocol, spine firmware, keel interface and skills format are published. Keys and memory stay on the robot. Updates are signed with rollback | Week 12 internal release |
| P10 | You can read everything it remembers | Memory is plain text files on the robot. The owner can list, open, edit or say "forget that" | Week 5 |
| P11 | It is quiet enough to talk over | Barge-in works with head servos moving, or the fallback is chosen | Week 4 |
| P12 | Its touch is gentle | Contact forces measured at bill, elbow, clutch, wheel arch and under a pad, against the spec table (knock at most 8 N held and 12 N at impact; see [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md)) | Week 9 |

**Where these promises stand in the model (revision C).** P2: every move revision C allows keeps the edge-gap rules in the model: the worst forward stop ends 15.4 mm from the edge (rule 15 mm), 11.9 mm with a depth-sensor fault (rule 10 mm), and reversing as a retrace 17.5 mm (rule 10 mm). One move still breaks its rule: the shelf back-off with no room to retrace leaves 8.6 mm (rule 10 mm), so it stays switched off until the week-7 bench (C-22). P12: the knock gives 7.74 N held and 8.39 N at impact in the model with the desk up to 10 mm from where the sensor thinks; it stays switched off until the week-7 bench measures the real bill tip (decision 35). Figures in [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) section A6b. Neither promise is tested on hardware.

## 4. Day one against later

| Day one (wheeled robot) | Later |
|---|---|
| Sit, stand, tall, tuck; sit and stand 50 times unattended | True legged walking: the Wade body, on its own milestones |
| Glide at 0.15 m/s, and 0.18 m/s where the depth sensor confirms 300 mm of floor; arcs at up to 30 deg/s; reverse at 0.05 m/s only back along the path just driven, up to 200 mm; turn on the spot at up to 50 deg/s (a full circle in about 7.2 s); on slopes of 2 degrees or more 0.12 m/s; wheels move only when standing, not in the tall pose | Thresholds above 10 mm; deep-pile carpet (it asks to be carried). Stairs never |
| Desks, tables, wood, tile, laminate, low-pile rugs up to about 8 mm pile; 5 degree slopes (on a steeper floor, above 7 degrees, it stops and sits) | Glass and glossy black surfaces, where the cliff sensors see no floor. Today it refuses to travel there, which is the safe failure |
| Cables up to about 6 mm, square edges up to 6 mm, rounded thresholds up to 8 mm (estimates, measured at gate G1) | Room-to-room navigation, mapping, finding the pad from another room. A costed plan is a month-4 deliverable |
| Edge stop on desks and at stair heads, forward, reversing and turning; bump stop; pick-up and held detection | Moving bill; a robot-triggered crest drop |
| | Waddle and bank (side-to-side moves while gliding): deferred in revision B, because the first body protocol has no command for them and the safety margins were not checked with them running |
| Come to a voice from up to 2 m; go to a place marker; return to the pad from up to 1.5 m in line of sight | |
| Steady gaze while driving and while carried; knock, dabble, preen, tuck to sleep | |
| Conversation in English and Arabic (Arabic quality unverified, tested in week 1) | |
| Five everyday uses: morning brief, agent concierge, focus keeper, home front end, household memory and messenger | |

## 5. The two ways Risha connects to Claude

Risha has no brain of its own in the cloud. The thinking is Claude's, reached over the internet. Anthropic's rules allow two legal routes. They do not mix (brief 04).

### Product mode: our agent, our name

- **What it is.** Risha's own assistant, built on Anthropic's agent toolkit, with our instructions and our brand: "Risha, Powered by Claude". This is the everyday voice. It is always on, it talks out loud, and guests in the house can talk to it.
- **What the owner must do.** Either type their own Anthropic API key into the robot's local settings page (the key stays on the robot), or buy our optional plan at about USD 19 a month, which runs through our server. Max and Ultra subscribers can fund their own key from their plan's monthly API credit (USD 100 or 200) after linking a Console organisation (brief 04).
- **What it cannot do.** It does not see the owner's claude.ai connectors. The owner adds home and work tools on the local page instead; Home Assistant takes two commands. It cannot be controlled from the Claude app.

### Owner mode: your own Claude account on the robot

- **What it is.** The unmodified Claude Code program from Anthropic, running on the robot. The owner signs in to their own Claude account through Anthropic's own sign-in page, on their own phone or laptop. We never see, store or pass on the login.
- **What the owner must do.** Have a Claude subscription. Connect to the robot from a terminal (SSH) and run the sign-in command; finish the sign-in in a browser. Optionally switch on Remote Control so the robot can be driven from the Claude app anywhere.
- **What they get.** Their own claude.ai connectors, Remote Control from the Claude app, their plan's usage. Anthropic bills them directly.
- **What it cannot do yet.** Hands-free voice into the owner's own session is not shipped until Anthropic confirms in writing that it is allowed (unverified, brief 04). Until then owner mode is driven by typing, the Claude app or the terminal. It is not always-on, because plan limits assume ordinary, individual use. Only the owner drives it: guests get nothing in owner mode.
- **What we never build.** Our own "Sign in with Claude" screen, anything that collects or relays a Claude login, or payment for a customer's subscription use. Marketing does not say "sign in with your Claude account" until Anthropic approves the flow in writing.

| | Product mode | Owner mode |
|---|---|---|
| Who pays for Claude | Owner's API key, or our optional plan | Owner's Claude plan, billed by Anthropic |
| Talks out loud, hands-free | Yes | Not until Anthropic confirms |
| Guests can use it | Yes, with guest abilities | No |
| Owner's claude.ai connectors | No (add tools on the local page) | Yes |
| Driven from the Claude app | No | Yes (Remote Control) |
| Set-up skill needed | Paste a key, or buy the plan | Terminal and SSH |

**Owner unlock (both modes).** Tools that touch the owner's accounts, and approvals forwarded by the knock, are open for 30 minutes after the owner unlocks from their phone or a Remote Control session. Otherwise anyone in the room has guest abilities. No biometrics.

**Remote sessions are always visible.** Violet rings in the eyes and violet wing lights for the whole session, a spoken announcement naming the owner at the start, no silent mode. The camera stays off in a remote session until a person at the robot enables it. The crest always wins.

## 6. Privacy hardware

The crest on the head is the privacy control: a hand-operated lever with three positions.

| Crest position | Camera | Microphones | Lights |
|---|---|---|---|
| Up (65 degrees) | Uncovered and powered | Powered | White camera-live and microphones-live lights on |
| Half (35 degrees) | Covered by a spring-closed shutter slide and unpowered; the USB device disappears | Powered | Camera light dark; microphone light on |
| Flat (5 degrees) | Covered and unpowered | Unpowered; the USB device disappears | Both white lights dark; amber microphones-off light on |

Other rules (spec `brain.memory`, MASTER_SPEC 13): people are known by what they say ("it's Omar"), not by face or voice. No voiceprints, no face templates, no emotion recognition. Audio is deleted after transcription. Camera frames are dropped from history after each turn. One radio only (the computer's Wi-Fi), no Bluetooth. Unique per-device password on a card; no default or skippable password.

## 7. Offline behaviour

With no internet, Risha keeps: wake word, on-device speech, a fixed set of commands (sit, stand, come here, go to your pad, sleep, stop; timers, alarms, clock; battery), lights and scenes through a Home Assistant on the home network, dictated notes queued for Claude, recall of stored memory by keyword, and all body language. It answers in about 1.0 s (estimate). It says once that it is offline and what still works. Safety does not depend on the network: the motion limits live in the robot's own safety controller.

## 8. What it costs the owner per month

Estimates from the spec and brief 04. Token and usage counts are unverified until measured on a real session in week 11.

| Owner profile | Claude usage per month (USD) |
|---|---|
| Light, one adult | About 4 |
| Typical owner (40 voice turns, 10 conversation starts, 4 routine tasks, 30 glances, 5 detailed looks a day; 40 searches a month) | About 6 (about 7 with cold caches) |
| Family of four | About 13 with routine tasks on the small fast model; about 26 unrouted; about 31 with cold caches |
| Heavy developer use | About 153; capped, or moved to owner mode |

| Speech | Per month |
|---|---|
| On-device speech (default) | Nothing |
| Cloud speech at 10 hours of talk a month | About USD 4.60 for recognition plus USD 1-9 for synthesis (unverified prices, brief 03) |

**Typical total:** about USD 6 a month with on-device speech and USD 12-20 with cloud voice, paid by the owner. In owner mode the Claude cost is inside the plan the owner already has. **Spend cap:** set by the owner, default USD 30 a month, with a spoken warning at 80%. **Optional plan:** about USD 19 a month (cloud voice and capped usage through our server). No subscription is required.

## 9. Physical figures (spec estimates for a robot that does not exist yet)

| Figure | Value |
|---|---|
| Height: sitting crest flat / sitting crest up / standing / tall (crest up) | 290 / 309 / 316 / 318.2 mm (revision C spec; the body tips back as it rises, so tall adds only 2 mm over standing) |
| Width, depth | 204 mm wide over the side sensor brackets (shell 176 mm), 262 mm deep |
| Design mass (wheeled) / hard cap | 2,522 g / 2,750 g (parts 2,379 g plus 6%) |
| Battery | 54 Wh lithium-ion pack, 245 g, removable by the owner with a coin |
| Runtime: idle / conversing / moving / mixed | 6.2 / 3.7 / 2.4 / 4.3 h |
| Full charge | About 3.1 h, only between 0 and 45 C |
| Speed | 0.15 m/s default; 0.18 m/s where the depth sensor confirms 300 mm of floor; reverse 0.05 m/s, as a retrace only; turning on the spot 50 deg/s; arcs 30 deg/s; standing only |
| Slope | Rated for 5 degrees; above 7 degrees for half a second it stops and sits |
| Pad | 260 mm across, 320 g, any heading; powered by a third-party certified 45 W USB-C adapter |

## 10. Acceptance criteria for the week-12 prototype

The prototype is accepted at demo day (M5) when all of these are measured and logged:

1. G0: hub motor at 18 V meets 0.10 N-m continuous, 0.25 N-m for 2 s, 120 rpm, 35 dBA, or the fallback is declared. Revision B added: mass at most 260 g, a run without the 18 V boost at 9.0, 10.8 and 12.6 V, and a noise test at 1 m while gliding at the top speed. Revision C adds: the coast-down distance after the stop button from 0.15 and 0.18 m/s (decision 38).
2. M1: head centre of mass within 20 mm of the pitch axis; it answers questions and looks at the speaker.
3. M2: seated companion in both modes: voice, body tools, memory, three skills, crest lever, offline mode.
4. M3 / G1: 50 unattended cycles (no one touches the robot; a person stays in the room) with at least 95% docking; zero falls in the edge programme; thresholds measured; servo cases under 55 C in a two-hour soak; mixed-use runtime at least 4 h. Revision C needs the measured time from desk edge to brake (at most 55 ms allowed; the simulations used 60 ms), where each edge sensor first reports a drop, and the floor friction behind the slope rule.
5. M4: every row of the safety table demonstrated by fault injection and logged; contact forces measured, including the knock's held force (limit 8 N) and impact (limit 12 N) on a force plate.
6. P1 latency measured over 200 turns; memory use after 8-hour sessions; real cost per day from the usage log.
7. Six demonstrations filmed on the wheeled robot ([WEEK_12_FILM.md](WEEK_12_FILM.md)); a one-page sheet of measured figures, saying what is proven and what is deferred.
8. Leg track: simulation video with the real duck's mass and rig video (L2), or a written reason for the slip.
