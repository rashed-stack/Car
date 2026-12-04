# Glossary

**What this means for you.** One line for each term in these documents that a non-engineer might stumble on. Terms are in alphabetical order.

| Term | Meaning |
|---|---|
| 3S | A battery of three lithium-ion cells in series: 10.8 V nominal, 9.0 V empty, 12.6 V full |
| Agent SDK | Anthropic's toolkit for building an agent that works like Claude Code inside your own product; Risha's product mode uses it |
| AI Act | The EU law on artificial intelligence; for Risha, mainly the duty to tell people they are talking to an AI |
| API key | A secret code that lets software use Claude and be billed per use, separate from a Claude subscription |
| Barge-in | Talking over the robot while it is speaking or moving, and having it stop and listen |
| Bench gate | A pass or fail test of one part on a workbench before the design depends on it |
| Bill of materials (BOM) | The list of every part, its quantity and price |
| Body tool | One action Claude can ask the robot to do, such as look, express, or go to the pad |
| Brain heartbeat | A regular "I am alive" signal from the robot computer; if it stops, the robot sits |
| Bus | A shared wire or set of wires that several devices talk over in turn |
| CE mark | The mark that says a product meets EU rules |
| Centre of mass | The point where the robot's weight acts; it decides how easily it tips |
| Claude Code | Anthropic's agent program; in owner mode the unmodified program runs on the robot |
| Cliff sensor | A small distance sensor pointing at the floor; if the floor vanishes, the robot stops |
| Compute Module | A smaller, cheaper board version of the Raspberry Pi computer, meant for products |
| Connector (claude.ai) | A link from a Claude account to an outside service such as mail or calendar |
| Contribution | What each sale leaves after materials, freight, fees, warranty, support and update costs |
| Counsel | A lawyer, here a product-compliance and trademark lawyer |
| CRA (Cyber Resilience Act) | The EU law requiring secure design and security updates for connected products |
| Crest | The lever on top of the head; its three positions control camera and microphone power |
| Depth sensor | A forward-looking sensor that measures distance over a small grid; it confirms floor ahead |
| Design mass | The planned mass with a contingency added: 2,505 g on wheels (the parts add to 2,360 g, plus 6%) |
| Dock / pad | The flat round charging pad the robot drives onto and sits on |
| DVT, EVT, PVT | Engineering, design and production validation builds, in that order, before mass production |
| E-fuse | An electronic fuse that cuts current above a limit and can reset |
| Edge-to-brake time | The time from a wheel crossing a desk edge to the brake starting; assumed 45 ms in revision B, to be measured in week 7 |
| EN 18031 | The EU standard for the cybersecurity of radio products |
| Estimate | A figure worked out on paper, not measured; it will change |
| Ex-works | The factory's price before freight, duty and tax |
| Fault injection | Breaking something on purpose (pulling a cable, killing a program) to prove the safe reaction |
| FCC | The US regulator for radio and electronic emissions |
| Firmware | Software that runs on a small chip inside the product, such as the safety controller |
| Floor confirmation | The depth sensor showing flat floor at least 300 mm ahead; only then may the robot go faster than 0.20 m/s |
| Gate | A milestone with a pass or fail measurement; on a fail, a named fallback is used |
| Gateway | Our own server between robots and Anthropic that holds our key and meters use |
| Glide | The wheeled undercarriage: two hub wheels on hip arms and a tail wheel; the default body |
| GPU | A graphics processor; used to train the walking legs in simulation |
| Hard cap | The mass the design must never exceed: 2,750 g on wheels, 2,800 g on legs |
| Hold-up capacitors | Small energy stores that let the robot sit safely if the battery is pulled out |
| Hook | A check that runs before each action Claude takes; a policy gate, not a safety system |
| Hub motor | A motor built into the wheel itself |
| I2C | A simple two-wire bus for sensors |
| Identity chip | A memory chip in each undercarriage that tells the duck which body it is on |
| Keel | The bolted plate and 14-pin connector where the duck meets its undercarriage |
| Knock | Risha tapping the desk twice with its bill to get your attention |
| L pack | Risha's 54 Wh battery cartridge in the Glide body |
| Landed cost | The cost of one robot delivered to our warehouse, including freight, duty and tariff |
| Leg rig | A bench fixture that tests one leg under the load it will carry |
| Long-lead item | A part that takes weeks to arrive, so it is ordered early |
| MCP server | A standard plug-in that gives Claude access to a tool or service, such as Home Assistant |
| MJF nylon | A 3D-printing process for strong nylon parts; used for founders'-batch shells |
| MOTOR_ENABLE | The single line that must be on for any undercarriage motor to get power |
| Mule | A bare test chassis with the real motors and a dummy weight, built before the real body |
| N-m (newton-metre) | Unit of turning force (torque) |
| Notified body | An independent organisation that must check a product when self-declaration is not allowed |
| Offline mode | What Risha still does with no internet: wake word, basic commands, timers, local home control |
| Owner mode | The owner's own Claude account running on the robot, through Anthropic's own sign-in |
| Owner unlock | 30 minutes in which the owner's account tools and approvals are open, started from the owner's phone |
| Pitch-over | The robot tipping forward or back, for example under hard braking |
| Product mode | Risha's own agent with our brand, paid for by the owner's API key or our optional plan |
| Remote Control | A Claude app feature that lets the owner drive their Claude Code session from a phone |
| Return delay | A servo setting; set to zero so the bus runs fast |
| Revision A, revision B | The first design specification, and the corrected one now in force; revision B fixed the conflicts the 3D model and the simulation found, but a later review found rules it still breaks |
| Revision C | The next spec, being designed from proposals P1 to P20 to fix the rules revision B breaks in the model; not adopted yet (decision 20) |
| RP2350 / spine | The small safety controller that owns every motion limit |
| Safe range (neck and head) | The set of neck and head positions meant to be free of collisions; the spine refuses any position outside it in normal use. The current 3D model finds the revision B range blocked in part, so revision C narrows it (P2) |
| Servo | A motor with its own position control, used in the neck, head, tail and hips |
| Shutter slide | A thin plate behind the camera window that the crest pulls open; a spring closes it, so a broken wire leaves the camera covered |
| Simulation | A physics model of the robot on a computer; useful, but not a test on hardware |
| Skill | A folder of instructions and files that teaches Claude a new task |
| Slope rule | On a floor tilted more than 7 degrees for half a second the robot stops and sits |
| SSH | A way to open a text terminal on the robot from another computer |
| Stall torque | The most turning force a motor gives when held still; it cannot sustain it |
| STS3215, STS3250, XL330 | Model names of the hobby servos used: neck and hips, Wade legs, head and tail |
| Swing arm | The arm that carries each wheel and swings to make the robot sit or stand |
| Torque margin | How many times stronger a motor is than the load it must hold |
| Toy classification | When regulators treat a product as a toy; it brings extra testing and child-privacy rules |
| UN 38.3 | The transport test every lithium battery needs before it can be shipped |
| Unverified | A figure from memory or a search summary that nobody has checked at the source |
| Waddle and bank | Small side-to-side and tilting body moves while gliding, for character. Deferred in revision B: not on day one |
| Wade | The two-legged undercarriage, designed but not built; a second body |
| Wake word | The phrase that makes the robot start listening: "Hey Risha" or "Ya Risha" |
