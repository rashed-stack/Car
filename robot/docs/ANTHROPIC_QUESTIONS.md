# Questions for Anthropic (draft letter)

**What this means for you.**
- Five answers from Anthropic decide how Risha may be sold and marketed. Until they arrive in writing, the plan assumes the cautious reading. Product mode, our own agent on an API key, ships regardless. Owner mode is typed only, for developers. Marketing never says "sign in with your Claude account".
- The spec plans for this letter to go out in week 1 (open decision 6 in [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)). Send it to Anthropic's sales or partnerships contact; the legal pages point use-case questions to sales (brief 04).
- Fill in the two placeholders. Attach simple flow diagrams of the two sign-in routes; the spec asks for them. Do not add personal details beyond what you choose to sign with.
- Keep the reply: it becomes evidence in the compliance file ([SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md), Part C).
- Revision C (the current design) does not change this page. For the robot as a whole: it glides at 0.15 m/s (0.18 m/s only with the floor confirmed), never drives in the tall pose and reverses only by retracing its path; parts cost USD 1,376.84 against a USD 1,580 first-unit budget; 38 founder decisions are open, each with a decide-by week, and the safe answer to each is already built ([FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)).

Sources: brief [04](../research/04-claude-integration.md) sections 6-9 and "Not verified"; brief [01](../research/01-market-and-competitors.md) verification rows 6-10; [spec.json](../design/spec.json) `brain.modes`, `brain.mode_notes`, `brain.monthly_cost`, `brand_line`; [MASTER_SPEC.md](../design/MASTER_SPEC.md) sections 10.6 and 10.10.

---

**Subject:** Hardware product built on the Claude Agent SDK and Claude Code: five questions before launch

Hello,

I am [your name] at [company]. We are building Risha, a small home companion robot for adults. It runs the Claude Agent SDK on the robot's own computer, and optionally the unmodified Claude Code binary. We would like to launch it in a way that fits your Commercial Terms, Consumer Terms, Usage Policy and branding guidelines. Before we finalise the design and marketing, we would be grateful for written answers to the questions below.

**The product in brief.** Risha is about 310 mm tall and sits on a desk or a hard floor. It talks, moves its head and neck, and glides on wheels. Every motion limit is enforced by a separate safety controller and a hardware stop button, independent of model output. It is sold to adults. The account holder is 18 or older, and nothing is marketed to children. It has two ways to use Claude:

- **Product mode (default).** Our agent, built on the Agent SDK with our prompt and our brand. It is paid for by either (a) the owner's own Anthropic API key, typed into a local settings page and kept on the robot, or (b) an optional plan we sell, in which requests go through our own gateway on our own API organisation. The owner never receives our key.
- **Owner mode (optional, for developers).** The unmodified, version-pinned Claude Code binary from your repository, with no authentication method removed. The owner signs in to their own Claude account. We never see, store or relay the credential, and we do not pay for or intermediate their usage. In this mode no API key and no gateway address are set in the environment.

**Question 1. Owner-mode sign-in on a device.** In owner mode the owner opens a terminal on the robot over SSH and runs `claude auth login`. They complete your own browser sign-in flow on their own phone or laptop. We do not build any "Sign in with Claude" screen of our own. Is this flow acceptable under the condition that each end user authenticates with their own credentials? Later we might offer a terminal page on the robot's local web interface that runs the same command. Would that also be acceptable? Until you confirm, we will offer only the SSH route, to developers, and will not advertise it as "sign in with your Claude account".

**Question 2. A voice front end driving a customer-signed-in session.** In owner mode we would like the owner to speak to the robot. On-device speech recognition would turn their words into text for their own signed-in Claude Code session, and the session's replies would be spoken aloud. Does this count as "routing requests through Free, Pro, Max, or Ultra plan credentials", or is it acceptable because the end user is the owner speaking to their own session? Today owner mode is driven only by typing, the Claude app (Remote Control) or the terminal. It is not always-on, and only the account holder uses it. Separately, the founder's own prototype uses the founder's personal plan for development. We understand that is personal use only, and that household trials and filmed demonstrations of product mode run on an API key. Please correct us if that reading is wrong.

**Question 3. "Risha, Powered by Claude" and use of the name.** Your Agent SDK branding guidance allows "{YourAgentName} Powered by Claude". We plan to print "Risha, Powered by Claude" on the box and in marketing, and to have the robot say at first power-on: "I'm Risha, an AI companion powered by Claude". For owner mode we would say in plain text that the robot "can run Claude Code". We will not use "Claude" or "Claude Code" in any product name, and will not use your logos without approval. Is this use acceptable? Is there an official "Powered by Claude" badge or programme we should use, and what approval process applies to packaging and video?

**Question 4. A capped usage plan through our gateway.** For owners without their own key, we would like to offer two things, both running through our gateway on our API organisation. The first is a starter allowance of USD 5 of usage in the first 14 days, so the robot talks in its first five minutes. The second is an optional plan at about USD 19 a month, priced at cost: cloud voice plus capped usage of Risha's own agent. No API key is resold or handed to the owner, and each household has a spend cap. Your Commercial Terms allow use "to power products and services Customer makes available to its own customers and end users" but not to "resell the Services except as expressly approved". Does a bundled, capped usage plan of this kind count as reselling? If it does, what approval would we need?

**Question 5. Rate and spend tier.** On our own estimates (unverified until measured), a family-profile robot uses about USD 26 of API usage a month. The Build tier's USD 1,000 monthly cap would therefore be reached at about 38 robots. We understand a new organisation may start on an evaluation tier. What is the process and lead time to move to a higher tier before a pilot of that size? Is there a way to avoid a hard stop at the cap partway through a month, given that the robot would then stop answering its owners?

**Three smaller points, if you can answer them:**

- Do account-level skills sync from claude.ai into a Claude Code terminal session signed in with a subscription? Your documentation seemed to us to say both yes and no.
- Your Usage Policy excludes "consumer and household devices operating within the manufacturer's built-in safety limits, where the worst possible outcome is discomfort or inconvenience" from the high-risk physical-action rules. Does a small wheeled home robot of about 2.5 kg, with firmware-enforced limits and a hardware stop, fall within that exclusion? We build to the high-risk requirements either way.
- Is zero data retention available for an organisation like ours, and on what terms?

We are happy to share flow diagrams, the safety design and a demonstration. Thank you for your time.

Kind regards,

[your name]
[company]

---

## Notes for the founder (not part of the letter)

- Figures in the letter come from the spec and brief 04: USD 5 starter allowance, USD 19 plan, about USD 26 a month for a family profile (estimate), the USD 1,000 Build cap and about 38 robots.
- What each answer changes:

| Answer | Changes |
|---|---|
| Q1 yes | A local terminal page can ship; owner-mode set-up gets easier |
| Q2 yes | Owner mode can be spoken, not only typed |
| Q3 yes, with any badge rules | Box, film and website wording |
| Q4 yes | The gateway plan and starter allowance can launch (open decision 7) |
| Q5 answered | Size of the alpha and beta pilots |
| Any "no" | Product mode with the owner's own key still works; only the convenience features change |
