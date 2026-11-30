# 04. Claude integration: how the robot gets the same brain as Claude Code

Research date: 2026-11-30. All prices are USD as shown on Anthropic's pages on that date.

**How this was checked.** Web access worked. I read the official Markdown pages on code.claude.com and platform.claude.com directly, plus anthropic.com/legal, claude.com/pricing and support.claude.com. Three hosts were blocked in this session: modelcontextprotocol.io, privacy.claude.com and learn.arm.com. Facts that depend on them are marked **(memory)** or **(unverified)**. The bundled `claude-api` skill (cached 2026-11-03) agreed with the live pages on model IDs and prices.

## 1. Headline findings

1. **The Agent SDK is Claude Code as a library, and it runs on ARM64 Linux.** It spawns the same `claude` binary and gives you the same loop, tools, hooks, subagents, skills, memory, sessions and MCP. Floor: 64-bit ARM, 4 GB RAM, Debian 10+ or Ubuntu 20.04+.
2. **There are two legal ways to put Claude in a product, and they do not mix.** (a) Agent SDK with *our* API key, our brand, our bill. (b) The *unmodified* Claude Code binary preinstalled, where each customer signs in with *their own* Claude account and we may not pay for or intermediate usage. We may not build our own "Sign in with Claude" button.
3. **The owner's claude.ai connectors and Remote Control only work on route (b) or on the founder's own login.** With an API key, Bedrock or Vertex, connectors are not fetched and Remote Control is refused.
4. **Anthropic has no public speech API.** No speech-to-text, text-to-speech or realtime audio endpoint exists in the platform docs or release notes. Speech must come from elsewhere (see brief 03).
5. **Claude Haiku 5.5 makes the voice loop nearly free.** $0.10 / $0.50 per million tokens, but only while each request's prompt stays at or under 100,000 tokens; above that every token in the request costs 5x ($0.50 / $2.50). A family's whole month of conversation costs about $1 on our section 8 assumptions (our estimate, unverified until measured). The bill is driven by agent tasks on Sonnet or Opus.
6. **Anthropic's Usage Policy (effective 2026-11-12) now has rules for hardware.** Safety limits must be "enforced by the equipment or a controller independent of model output". Emotion recognition of people is a prohibited use ("except for medical or safety reasons"). Facial recognition is named as prohibited where it is used to target or track a person without their consent; it is not a stand-alone blanket ban in the text, but Claude also refuses to name people in images, so the practical answer is the same.
7. **A PreToolUse hook is a policy gate, not a safety system.** By default a crashing hook does not block: the tool call carries on to the normal permission flow, and an allow rule then runs it. The real limit belongs in motor firmware.

## 2. Claude Agent SDK: what the robot brain gets

Packages: `claude-agent-sdk` (Python 3.10+) and `@anthropic-ai/claude-agent-sdk` (Node 18.14+). Each `query()` or `ClaudeSDKClient` spawns one `claude` subprocess and talks to it over stdio.

| Capability | How it works | Robot use |
|---|---|---|
| Custom tools | `@tool` + `create_sdk_mcp_server()`: an MCP server inside our own process. Tool names are `mcp__<server>__<tool>`. Results can carry `image` blocks | `walk`, `look_at`, `set_expression`, `take_photo` (returns the frame to Claude) |
| External MCP | stdio, HTTP and SSE servers, in code or `.mcp.json`; headers or OAuth tokens | Home Assistant, calendar, mail |
| Hooks | `PreToolUse` can return `deny`, `ask`, `allow` or rewrite the input (`updatedInput`). `deny` beats everything | Clamp speed, refuse motion when on a table edge or on the charger |
| Permissions | Order: hooks, deny rules, ask rules, mode, allow rules, `canUseTool` callback. Modes: `default`, `dontAsk`, `acceptEdits`, `plan`, `auto`, `bypassPermissions` | Explicit allow list for motion and sensing tools. **Correction:** `dontAsk` cannot be combined with "ask the owner by voice": in `dontAsk` mode any call that would prompt is denied and `canUseTool` is never called. For purchases or messages, run in `default` mode and answer the `canUseTool` callback from a voice confirmation (or do the confirmation inside a `PreToolUse` hook that returns `allow` or `deny`) |
| Subagents | `agents={...}` with their own prompt, tools, model and effort | Cheap Haiku "watcher", Opus "planner" |
| Skills | `SKILL.md` folders in `~/.claude/skills/` or `.claude/skills/`, loaded on demand | Owner-installable abilities (bedtime story, recipe helper) |
| Memory | `CLAUDE.md`, `.claude/rules/`, and auto memory in `~/.claude/projects/<project>/memory/` | Household facts, preferences |
| Sessions | JSONL transcripts on disk; `continue`, `resume` by ID, `fork`; optional `SessionStore` mirror | Survive reboot, keep one long-lived "life" session |
| Streaming input | Keep a session open, push new messages and images, call `interrupt()` | Barge-in when the owner speaks over the robot |
| System prompt | Default is a minimal prompt. Options: `claude_code` preset, preset plus `append`, or a custom string | Custom string: the robot has its own identity and is not a coding tool |
| Budget | `max_turns`, `max_budget_usd`, `model`, `fallback_model`, `effort` | Per-task cost caps |

**Does it need the CLI installed?** No, in most cases: "Both the TypeScript and Python SDKs bundle a native Claude Code binary". Claude Code publishes `linux-arm64` and `linux-arm64-musl` builds. The Python wheel for 64-bit ARM Linux exists and is binary-sized: PyPI lists `claude_agent_sdk-0.2.189-py3-none-manylinux_2_17_aarch64.whl` at 174.4 MB (uploaded 2026-11-25), against a 0.4 MB source distribution, so the binary is bundled (verified on PyPI 2026-11-30; inferred from size, not unpacked). There is no musl (Alpine) ARM wheel for Python, so use a glibc OS such as Raspberry Pi OS or Debian. The npm package `@anthropic-ai/claude-agent-sdk` 0.3.332 lists `linux-arm64` and `linux-arm64-musl` optional dependencies and needs Node 18.14.0 or later. The documented fallback is to install Claude Code natively (signed apt repository exists) and pass `cli_path`.

**Raspberry Pi.** Official requirements: "4 GB+ RAM, x64 or ARM64 processor", Debian 10+, internet. The hosting guide suggests "1 GiB RAM, 5 GiB disk, and 1 CPU per agent" as a starting point and says memory grows with session length. Raspberry Pi OS is not named anywhere; it qualifies as 64-bit Debian. Users report Pi 5 working, with past installer and OAuth bugs on ARM64 **(search summaries, unverified; the fact-check could not confirm or refute this)**. One thing to test on day one **(memory, unverified)**: Raspberry Pi 5 and Compute Module 5 boot a 16K-page kernel by default, which has broken some prebuilt ARM64 binaries in the past; if the bundled `claude` binary fails there, the usual workaround is the 4K-page kernel (`kernel=kernel8.img` in `config.txt`). 32-bit ARM is not supported: binaries are published only for the 64-bit targets listed above.

**Three details that matter for a robot:**

- **Hooks fail open.** If a callback throws, or returns nothing, "the action goes ahead"; for `PreToolUse` the docs say a guard that crashes "lets the tool call reach the normal permission flow", so a tool on the allow list still runs. Set `on_failure="block"` on the matcher (Python SDK 0.2.177+, TypeScript 0.3.317+; current releases on 2026-11-30 are 0.2.189 and 0.3.332). With `"block"` set, a code path with no `return` also blocks, so return `{}` when the hook has no opinion. A timed-out `PreToolUse` hook blocks the call; the default timeout is 600 s, so set a short one.
- **Tool search defers our tools.** SDK MCP tools load their schema on demand by default. Motion tools should be always-loaded so Claude does not spend a round trip finding them (`alwaysLoad: true` in the TypeScript `tool()` extras or `createSdkMcpServer()` options). The MCP docs also describe a server-level `"alwaysLoad": true` field "available on all server types" and a per-tool `_meta` key `"anthropic/alwaysLoad"`; whether the Python `@tool` / `create_sdk_mcp_server()` helpers expose either is **(unverified)**: the Python reference does not mention it.
- **Settings load from disk by default.** Omitting `setting_sources` loads user, project and local settings, exactly like the CLI.

## 3. Claude Code headless and Remote Control

**Headless.** `claude -p "..." --output-format stream-json` runs the same loop from a shell. `--bare` skips hooks, skills, MCP and memory and needs an API key, so do not use it on the robot. Watch this: the headless page says `--bare` "will become the default for `-p` in a future release", so anything on the robot that shells out to `claude -p` and relies on hooks, skills or memory can change behaviour after an update. Pin the Claude Code version and prefer the Agent SDK for the main loop.

**Remote Control.** Yes: a Claude Code session on a small Linux computer can be driven from claude.ai/code and the Claude iOS/Android app (Code tab). Execution stays on the robot, so its local MCP servers (motors, camera) remain available. The phone can send text and photos and receives push notifications.

Setup: `claude auth login` with a claude.ai account, trust the working folder once, then `claude remote-control --name "Duck"` inside tmux or a service. It makes outbound HTTPS only and opens no inbound ports.

| Limit | Detail |
|---|---|
| Plans | Pro, Max, Ultra, Team, Enterprise. "API keys are not supported" |
| Not available with | Bedrock, Vertex, Foundry, any custom `ANTHROPIC_BASE_URL`, the one-year `claude setup-token` token, Zero Data Retention organisations |
| Process | Must keep running. Server mode exits after about 10 minutes without network; stopped sessions can be resumed for about 4 hours |
| Login | The claude.ai login expires and "Using Claude Code doesn't extend the login". It needs a browser sign-in again. Duration is not stated, but the device can read it: `claude auth status --text` prints a `Sign-in ends: between <date> and <date>` line (Claude Code v2.1.318+), and a startup warning appears near expiry |
| Data | The transcript is stored on Anthropic's servers while connected |
| Interface | It is the Code interface: typed text plus photo and file attachments. No voice mode is documented for it **(absence in the docs, not a stated limit)**, and it is not the normal chat tab |
| Agent SDK | The SDK has no documented switch to host Remote Control. Run the CLI for it |

Two related CLI features: **channels** (research preview) let an MCP server push events into a running session, and **scheduled tasks** (`/loop`, cron tools) give proactive behaviour.

## 4. Claude API features that matter

**Models (verified on the models and pricing pages).** All have 1M context, 128K max output, vision and tool use.

| Model | ID | Input / output per MTok | Cache read | Relative speed | Robot role |
|---|---|---|---|---|---|
| Claude Haiku 5.5 | `claude-haiku-5-5` | $0.10 / $0.50 (prompts up to 100K tokens; $0.50 / $2.50 above) | $0.01 | Fastest | Voice loop, ambient vision |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | $2 / $10 | $0.10 | Fast | Default agent loop |
| Claude Opus 5.5 | `claude-opus-5-5` | $4 / $20 | $0.20 | Moderate | Hard planning; Anthropic's suggested default |
| Claude Fable 5.2 | `claude-fable-5-2` | $8 / $40 | $0.20 | Moderate | Rare long-horizon jobs; requires 30-day retention |

**Haiku 5.5 price cliff (verified, design-relevant).** The 100,000-token threshold counts all input tokens in a request, cache reads and writes included, and a request over it pays the higher price on everything. All four models have a 1M-token window, so a long-lived Haiku session can drift past 100K and quietly cost 5x per turn. Keep the Haiku voice loop on a short rolling context (or compact well below 100K) and do not point Haiku at the one long "life" session without a cap.

- **Vision.** JPEG, PNG, GIF (first frame), WebP. Up to 10 MB per image, 8000 x 8000 px, 600 images per request. Cost is `ceil(w/28) x ceil(h/28)` tokens. Newer models accept up to 2,576 px on the long edge (4,784 tokens), so downscale before sending.

| Frame | Tokens | Haiku 5.5 per 1,000 | Sonnet 5.5 per 1,000 | Opus 5.5 per 1,000 |
|---|---|---|---|---|
| 640 x 480 | 414 | $0.04 | $0.83 | $1.66 |
| 1024 x 768 | 1,036 | $0.10 | $2.07 | $4.14 |

  Documented limits: Claude "cannot be used to name people in images", spatial output is approximate, and it cannot generate images.
- **Streaming.** Server-sent events. Feed sentence chunks to text-to-speech as they arrive.
- **Tool use.** `strict: true` guarantees schema-valid arguments. Sonnet 5.5, Opus 5.5 and Fable 5.2 reject forced `tool_choice` (`any` or `tool` return a 400 error); use `auto`. Haiku 5.5 still accepts forced tool use, but a forced call skips thinking.
- **Prompt caching.** Writes cost 1.25x (5 minutes) or 2x (1 hour); reads 0.1x on Haiku 5.5, 0.05x on Sonnet 5.5 and Opus 5.5, 0.025x on Fable 5.2. Minimum cacheable prefix on current models: 512 tokens. Keep persona and tool definitions byte-stable.
- **Memory tool** (`memory_20250818`). Claude reads and writes files in a memory directory that our code stores. Stable, client-side, eligible for zero data retention.
- **Thinking and latency.** Current models use adaptive thinking steered by `effort`. Anthropic's latency guide says to use Haiku 5.5 at `effort: "low"` for speed-critical work. Fast mode (up to 2.5x output speed) exists on Opus and Fable models only (Opus 5.5 at $8 / $40, Fable 5.2 at $16 / $80), not on Haiku or Sonnet. No time-to-first-token figures are published; measure on the Pi **(unverified)**.
- **Batch.** 50% off, most batches finish within 1 hour, 24-hour limit. Use for nightly memory tidy-up.
- **Web search.** $10 per 1,000 searches plus tokens.
- **Speech.** None. Claude Code's `/voice` dictation and the Claude app's voice mode are product features tied to claude.ai login, not APIs. Agent SDK tool results with `audio` blocks are not passed to the model as audio: the TypeScript SDK saves them to disk and gives Claude the file path as text, and the Python SDK drops them with a warning. (Checked 2026-11-30 against the platform docs index, the features overview and the release notes: no speech-to-text, text-to-speech or realtime audio endpoint is listed. A general web search for an announcement outside the docs could not be run in the fact-check.)

## 5. Connecting the robot to the owner's world

| What the owner has | Robot signed in with owner's claude.ai login (CLI or Agent SDK; in a product sold to others only the unmodified CLI may use a customer's login, see section 6) | Robot on our API key, Bedrock or Vertex |
|---|---|---|
| claude.ai connectors (Drive, Gmail, Calendar, Slack) | Fetched automatically. Docs list "Agent SDK sessions" alongside the terminal | Not loaded |
| Remote Control from the Claude app | Yes (CLI) | No |
| claude.ai custom skills | No. "Custom Skills do not sync across surfaces" | No |
| Skills on the robot's disk | Yes | Yes |
| Any MCP server we configure | Yes | Yes |

On the API-key route we connect services ourselves: remote MCP servers over HTTP in the Agent SDK, or the Messages API **MCP connector** (beta, headers `mcp-client-2026-09-15` or `mcp-client-2025-11-20`; `mcp_servers` plus an `mcp_toolset` tool; tool calls only; public HTTP servers only; not ZDR-eligible). We run the OAuth consent in our companion app and hold the tokens. Anthropic-hosted Gmail, Google Calendar and Microsoft 365 connectors "don't support local OAuth", so on this route we need our own Google and Microsoft OAuth apps. MCP itself: stdio and Streamable HTTP transports, OAuth 2.1 authorisation **(memory; spec site blocked)**.

## 6. Authentication and commercial terms

**Founder's own prototype: yes, the personal subscription is allowed.** The legal page says plan limits "assume ordinary, individual usage of Claude Code and the Agent SDK". The help article (updated 2026-10-30) says: "when you're signed in with your Claude plan, the Claude Agent SDK and claude -p still draw from your subscription limits." Plans seen on claude.com/pricing: Pro $20 a month ($17 on annual), Max $100, Ultra $200. Max and Ultra include $100 and $200 a month of API credits, which cover the Agent SDK when run with a Console API key. The credits are not automatic: the subscriber must have been on the plan for seven days, then link one Claude Console organisation under Settings > Billing on claude.ai; unused credit expires at the end of each billing cycle; it covers the Claude API, the Agent SDK and `claude -p` run with that organisation's API key, and does not cover interactive Claude Code or extra usage on the plan (support article 17154008, read 2026-11-30).

Cautions from the Consumer Terms (effective 2025-10-08): "You also may not make your Account available to anyone else", and automated access is barred "except when you are accessing our Services via an Anthropic API Key or where we otherwise explicitly permit it". A robot the whole family talks to all day stretches "ordinary, individual usage".

**Product sold to the public.** The policy language:

> "Unless previously approved, Anthropic does not allow third party developers to offer claude.ai login or rate limits for their products, including agents built on the Claude Agent SDK." (Agent SDK overview)

> "Anthropic does not permit third-party developers to offer Claude.ai login into their own applications, or to route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users. Moreover, developers may not collect, store, or intermediate Claude.ai credentials or session tokens." (Legal and compliance)

So the product's own agent must use API keys (Claude Console, Claude Platform on AWS, Bedrock, Vertex or Foundry; the current docs call Vertex "Google Cloud's Agent Platform"), and we bill customers ourselves. The Commercial Terms (effective 2025-06-17) allow use "to power products and services Customer makes available to its own customers and end users" but not to "resell the Services except as expressly approved".

**The one sanctioned subscription route** is to preinstall Claude Code itself. Conditions, quoted:

> "The Claude Code binary must not be modified. ... customers may not remove, disable, or restrict any authentication method built into it."

> "Customers may not pay for, resell, or intermediate Claude usage on their end users' behalf. Each end user must authenticate with their own Anthropic API key, Claude subscription plan credentials, or 3P inference provider credential."

The docs do not draw a sharp line between "Agent SDK powering our product" and "running Claude Code in our product". Get the reading confirmed in writing by Anthropic sales before launch.

**Scale.** API tiers cap monthly spend: Start $500, Build $1,000, Scale $200,000. Start-tier rate limits for Haiku 5.5 are 4,000 requests, 2M input tokens and 400K output tokens per minute. Two cautions from the same page: a new organisation "may start in the Evaluation tier, with limits below the standard limits" until it has usage history, and when the tier's spend cap is reached the API returns HTTP 429 until the first day of the next month unless a higher limit is requested. At about $26 per family robot a month, the $1,000 Build cap is reached at roughly 38 robots, so ask for a tier increase before any pilot of that size.

## 7. Branding, usage policy, minors, data

**Branding.** For Agent SDK products: allowed "{YourAgentName} Powered by Claude" and "Claude Agent"; not permitted "Claude Code" or "Claude Code Agent" or visuals that mimic it. "Your product should maintain its own branding." For preinstalled Claude Code we may say so "in plain text" only. Logos need approval under the Trademark Guidelines: "only in materials we approve beforehand".

**Usage Policy points for a robot with camera and microphone:**

- Mobile robots are named under High-risk Physical Actions ("navigate a ... mobile robot in a place where people may be present"). Those need a human able to stop it, a safe state "when connection to our services is lost", and limits "enforced by the equipment or a controller independent of model output".
- Excluded: "Consumer and household devices operating within the manufacturer's built-in safety limits, where the worst possible outcome is discomfort or inconvenience." Our robot must be designed to sit inside this exclusion. Whether a walking robot with a battery, in a home with children and pets, actually qualifies is our reading and has not been confirmed by Anthropic **(unverified)**; build to the High-risk requirements anyway (owner can stop it, safe state on lost connection, limits in firmware), since they are cheap at this size.
- Prohibited: to "target or track a person or their property without that person's consent" by monitoring location, biometrics or movements, and the policy adds "This includes using our products for facial recognition"; collecting biometric data "(including facial recognition)" without permission; and "emotional recognition systems or techniques that are used to infer emotions of a natural person, except for medical or safety reasons". So the facial-recognition wording is tied to tracking without consent, while the emotion-recognition ban is general. A feature such as "the robot notices you look sad" is the kind of thing the emotion clause covers; treat it as off limits through Claude.
- Consumer-facing agents "must disclose to users that they are interacting with AI", at least at session start or in the interface.

**Under 18.** Anthropic's own consumer services require users to be 18 or older, so a child cannot hold the Claude account. API products may serve minors if the organisation adds age verification, content filtering, monitoring, AI disclosure, and states COPPA-type compliance publicly. Anthropic "will periodically audit" and may supply a child-safety system prompt.

**Data.**

| Route | Retention | Training |
|---|---|---|
| API, commercial terms | 30 days standard; up to 2 years if flagged | "Anthropic may not train models on Customer Content" |
| Zero Data Retention (the docs now call the API arrangement "Legacy ZDR"; a separate "Enterprise Frontier Safeguards" ZDR is in beta) | By arrangement with sales, per organisation. Not for Fable 5.x "unless expressly authorized by Anthropic". Excludes MCP connector, Batch, Files, code execution, Managed Agents (self-hosted Managed Agents excepted). Flagged content can still be kept for up to 2 years | Same |
| Consumer plan (prototype) | 30 days with the model-improvement setting off; 5 years with it on | Used for training when the setting is on, including Claude Code |

Claude Code also keeps plaintext transcripts on the robot for 30 days (`cleanupPeriodDays`). `inference_geo: "us"` costs 1.1x.

## 8. Monthly Claude cost per robot

Assumptions (ours, not Anthropic's):

- Voice turn on Haiku 5.5: 9,000 cached input tokens, 300 new, 200 output. That is $0.00023. A conversation start writes a 6,000-token prefix: $0.00075.
- Agent task: 8 model calls, 25,000 tokens of context each, 90% cache hits, 600 output tokens per call. Sonnet 5.5: $0.116. Haiku 5.5: $0.007. A 16-call task on Opus 5.5: $0.46.
- Glance: one 640 x 480 frame on Haiku. Detailed look: 1024 x 768 on Sonnet.

| Line | Light (1 adult) | Family (4 people) | Power user |
|---|---|---|---|
| Voice turns per day | 15: $0.10 | 80: $0.55 | 300: $2.05 |
| Conversation starts per day | 5: $0.11 | 20: $0.45 | 40: $0.90 |
| Sonnet agent tasks per day | 1: $3.48 | 6: $20.88 | 20: $69.60 |
| Opus heavy tasks per day | 0 | 0 | 5: $69.60 |
| Camera glances per day | 20: $0.02 | 80: $0.10 | 250: $0.31 |
| Detailed looks per day | 0 | 20: $1.24 | 50: $3.11 |
| Web searches per month | 20: $0.20 | 150: $1.50 | 600: $6.00 |
| Nightly memory batch | $0.06 | $1.20 | $1.20 |
| **Total per month** | **about $4** | **about $26** | **about $153** |

Sensitivity: running the voice loop on Sonnet 5.5 adds $17 a month to the family profile. Running routine agent tasks on Haiku 5.5 cuts the family's $20.88 to $1.21. Agent task count and model choice are the cost. Speech services are a separate bill (brief 03).

Fact-check note on this table: every line with stated inputs was recomputed from the published prices and matches to the cent, with new input tokens charged as 5-minute cache writes. The nightly memory batch line has no stated inputs and could not be recomputed **(unverified)**. The token counts and usage counts are still our guesses **(unverified)**. Three things can push the real bill up. (1) Cold caches: the 5-minute cache expires between tasks, and a task that starts cold writes its whole 25,000-token prefix at 1.25x, which makes a Sonnet 5.5 task about $0.17 instead of $0.116 and the family agent line about $31 instead of $20.88. (2) The Agent SDK's own system prompt, tool definitions and loaded skills add tokens to every call that the 25,000 figure may not cover; measure a real session. (3) Any Haiku 5.5 request over 100,000 prompt tokens costs 5x. Web-search lines count the $10 per 1,000 fee only, not the result tokens.

## 9. Recommended architectures

### A. Founder's prototype (Raspberry Pi 5, 8 GB)

| Component | Choice |
|---|---|
| Auth | Founder's Max plan via `claude auth login`. Model-improvement setting off. Console API key from the plan's $100 credits for API-path tests |
| Brain | One Python process holding a `ClaudeSDKClient` session, custom system prompt, Sonnet 5.5, `setting_sources=["user","project"]` |
| Reflex path | Direct Messages API call to Haiku 5.5, streaming, `effort: "low"`, for small talk and acknowledgements |
| Robot tools | In-process SDK MCP server: motion, gaze, expression, `take_photo`, battery |
| Owner's world | claude.ai connectors arrive automatically; Home Assistant MCP server locally |
| Policy gate | `PreToolUse` hook on `mcp__robot__*`, `on_failure="block"`, 2-second timeout |
| Hard safety | Microcontroller enforces speed, torque, tilt and cliff limits; watchdog stops motion if the Pi goes quiet |
| Remote | `claude remote-control` in tmux, same folder, same MCP config |
| Memory | `CLAUDE.md` plus auto memory on disk |

Flow: microphone, wake word and speech-to-text on the Pi, then text to the reflex path or the SDK session. Claude streams text to text-to-speech and calls tools. Each tool call passes the hook, then the in-process server, then the microcontroller, which has the final say. The founder's phone reaches the same robot through Remote Control.

### B. Commercial product (Compute Module 5)

| Component | Choice |
|---|---|
| Auth | Per-device token to our gateway. The gateway holds the Anthropic key and injects it. Robot sets `ANTHROPIC_BASE_URL` to the gateway. No Anthropic key on the device |
| Brain | Agent SDK on the robot, custom prompt, our brand, "Powered by Claude" |
| Models | Haiku 5.5 voice and vision, Sonnet 5.5 tasks, Opus 5.5 on demand, per-household `max_budget_usd` |
| Owner's world | Our companion app runs OAuth for Google, Microsoft and others; tokens stay in our gateway; robot reaches them as remote MCP servers |
| Skills | Our curated `SKILL.md` packs, installed from the app |
| Safety and policy | As in A, plus AI disclosure at first use, no face or emotion recognition through Claude, child mode with stricter prompt and filters |
| Data | 30-day API retention by default; ask sales about ZDR; frames dropped from history after each turn |
| Optional "bring your own Claude" mode | Unmodified `claude` CLI preinstalled. Owner signs in through Anthropic's own flow and gets connectors and Remote Control on their own plan. We do not touch credentials or billing. This mode must run without `ANTHROPIC_BASE_URL` pointing at our gateway and without any API key in its environment, or Remote Control is refused and connectors are not fetched. Needs Anthropic's written confirmation |

Flow: robot to our gateway (auth, metering, spend caps) to api.anthropic.com. Tool traffic goes from the robot to MCP servers through the same gateway.

Not chosen: Claude Managed Agents (beta), where Anthropic hosts the loop. It keeps transcripts until deleted, is not ZDR-eligible (except with self-hosted sandboxes), and makes the robot depend on a hosted session for every turn. It could suit long background jobs later.

## What this means for our design

1. **Buy 4 GB or more of RAM and 64-bit ARM.** A 1 GB board is below Claude Code's documented 4 GB minimum; whether it would actually fail to run is **(unverified)**. The hosting guide's "1 GiB RAM ... per agent" is described as "a floor, not the ceiling" for the agent process alone, before the OS, speech and vision share the memory.
2. **Put safety in firmware.** Anthropic's policy and good engineering agree: limits independent of model output, and a safe stop on lost connection. Keep mass, speed and torque low enough that the worst case is "discomfort or inconvenience".
3. **Design two brains from day one:** our API-key agent as the default, and an optional unmodified Claude Code mode for owners who want their own account, connectors and phone control.
4. **Do not promise "sign in with your Claude account" in marketing** until Anthropic approves the mechanism in writing.
5. **Do not use Claude to recognise faces or read emotions.** Recognising family members needs a separate on-device model with consent; get legal advice.
6. **Price the plan on agent tasks.** About $4 light and $26 family in Claude cost (our estimate, unverified until measured on a real session; allow for $31 or more on the family profile if caches start cold); cap heavy users or offer a higher tier.
7. **Speech is our problem.** Budget and latency for speech-to-text and text-to-speech sit outside Anthropic.
8. **Call it "Powered by Claude".** Never "Claude Code" in the product name or artwork.
9. **Plan for login expiry and network loss** in the prototype: the subscription login needs a browser again from time to time.

## Not verified

- Raspberry Pi OS as a named supported target; Pi-specific installer and OAuth bugs; behaviour of the bundled binary on the Pi 5 16K-page kernel. (The Python aarch64 wheel was checked on PyPI in the fact-check and is no longer in this list.)
- Whether the Python SDK's in-process tool helpers accept an always-load setting.
- Whether the Usage Policy's consumer-device exclusion covers a small walking robot.
- Time to first token for any model, and the Agent SDK's per-turn overhead. Token sizes in section 8 are estimates.
- How long a claude.ai login lasts on a headless device.
- MCP specification details (site blocked) and privacy.claude.com retention articles (blocked; figures taken from code.claude.com/docs/en/data-usage).
- Whether a robot's voice front end driving a customer-signed-in Claude Code counts as "routing requests through plan credentials". Ask Anthropic.
- Any official "Powered by Claude" badge artwork or programme.

## Sources

- https://code.claude.com/docs/en/agent-sdk/overview
- https://code.claude.com/docs/en/agent-sdk/quickstart
- https://code.claude.com/docs/en/agent-sdk/hosting
- https://code.claude.com/docs/en/agent-sdk/custom-tools
- https://code.claude.com/docs/en/agent-sdk/hooks
- https://code.claude.com/docs/en/agent-sdk/permissions
- https://code.claude.com/docs/en/agent-sdk/sessions
- https://code.claude.com/docs/en/agent-sdk/streaming-vs-single-mode
- https://code.claude.com/docs/en/agent-sdk/modifying-system-prompts
- https://code.claude.com/docs/en/agent-sdk/claude-code-features
- https://code.claude.com/docs/en/agent-sdk/skills
- https://code.claude.com/docs/en/agent-sdk/subagents
- https://code.claude.com/docs/en/agent-sdk/mcp
- https://code.claude.com/docs/en/agent-sdk/secure-deployment
- https://code.claude.com/docs/en/agent-sdk/python
- https://code.claude.com/docs/en/setup
- https://code.claude.com/docs/en/headless
- https://code.claude.com/docs/en/remote-control
- https://code.claude.com/docs/en/channels
- https://code.claude.com/docs/en/authentication
- https://code.claude.com/docs/en/mcp
- https://code.claude.com/docs/en/voice-dictation
- https://code.claude.com/docs/en/legal-and-compliance
- https://code.claude.com/docs/en/data-usage
- https://platform.claude.com/docs/en/about-claude/models/overview
- https://platform.claude.com/docs/en/about-claude/pricing
- https://platform.claude.com/docs/en/build-with-claude/vision
- https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- https://platform.claude.com/docs/en/build-with-claude/batch-processing
- https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency
- https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool
- https://platform.claude.com/docs/en/agents-and-tools/mcp-connector
- https://platform.claude.com/docs/en/agents-and-tools/remote-mcp-servers
- https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- https://platform.claude.com/docs/en/manage-claude/api-and-data-retention
- https://platform.claude.com/docs/en/api/rate-limits
- https://platform.claude.com/docs/en/release-notes/overview
- https://www.anthropic.com/legal/commercial-terms
- https://www.anthropic.com/legal/consumer-terms
- https://www.anthropic.com/legal/aup
- https://www.anthropic.com/legal/trademark-guidelines
- https://claude.com/pricing
- https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan
- https://support.claude.com/en/articles/9307344-responsible-use-of-anthropic-s-models-guidelines-for-organizations-serving-minors
- https://support.claude.com/en/articles/15591275-child-safety-guidance-for-developers

## Verification log

Independent fact-check, 2026-11-30. Method: each source page was fetched again directly (official Markdown pages on code.claude.com and platform.claude.com, the HTML of anthropic.com/legal, claude.com/pricing and support.claude.com, plus the PyPI and npm registry records) and the quoted text was searched for in the raw page. Limits: general web search was not available in this pass (the session's search budget was already spent), so nothing here rests on forum posts or news; modelcontextprotocol.io and privacy.claude.com were still blocked. Status meanings: **confirmed** = found in the primary source; **corrected** = the brief was wrong, incomplete or misleading and has been edited above; **unverifiable** = could not be confirmed and is marked "(unverified)" above.

| # | Claim checked | Status | What the source says | Source |
|---|---|---|---|---|
| 1 | Agent SDK (Python 3.10+, Node 18.14+) runs the Claude Code binary as a subprocess and bundles a native binary | confirmed | Quickstart: "Node.js 18.14+ or Python 3.10+"; "Both the TypeScript and Python SDKs bundle a native Claude Code binary". Hosting: the SDK "spawns a separate `claude` CLI process and talks to it over stdio". npm 0.3.332 declares `node >=18.14.0` | https://code.claude.com/docs/en/agent-sdk/quickstart , https://code.claude.com/docs/en/agent-sdk/hosting , https://registry.npmjs.org/@anthropic-ai%2Fclaude-agent-sdk |
| 2 | Python wheel for 64-bit ARM Linux bundles the binary (was "unverified") | corrected (now verified) | PyPI lists `claude_agent_sdk-0.2.189-py3-none-manylinux_2_17_aarch64.whl`, 174.4 MB, uploaded 2026-11-25; the source distribution is 0.4 MB. No musllinux ARM wheel. Bundling inferred from size, wheel not unpacked | https://pypi.org/pypi/claude-agent-sdk/json |
| 3 | Claude Code needs 4 GB+ RAM, x64 or ARM64, Ubuntu 20.04+ / Debian 10+ / Alpine 3.19+; linux-arm64 builds published; Raspberry Pi OS not named | confirmed | "Hardware: 4 GB+ RAM, x64 or ARM64 processor"; platforms include `linux-arm64` and `linux-arm64-musl`; signed apt, dnf and apk repositories. No mention of Raspberry Pi in the setup page or the docs index | https://code.claude.com/docs/en/setup |
| 4 | "The harness will not run on a 1 GB board" | corrected | Not stated anywhere. 4 GB is the documented minimum; the hosting guide gives 1 GiB per agent as "a floor, not the ceiling". Reworded as below-minimum, failure unverified | https://code.claude.com/docs/en/setup , https://code.claude.com/docs/en/agent-sdk/hosting |
| 5 | Pi 5 works; past installer and OAuth bugs on ARM64 | unverifiable | Not in any Anthropic page or the Claude Code changelog; could not search community reports. A 16K-page-kernel caution was added from memory and labelled as such | (none) |
| 6 | No claude.ai login or plan rate limits in third-party products, Agent SDK included; API keys required; no handling of Claude.ai credentials | confirmed | Exact quotes found in both pages. The legal page adds that "sign-in to a Claude account must complete through Anthropic's own flow" and points to sales for questions | https://code.claude.com/docs/en/agent-sdk/overview , https://code.claude.com/docs/en/legal-and-compliance |
| 7 | Unmodified Claude Code may be preinstalled if each end user authenticates with their own credential; vendor may not pay for, resell or intermediate usage; plain-text mention only | confirmed | Section "Can customers offer Claude Code in their products?": requires agreeing to the Commercial Terms, an unmodified binary with no authentication method removed, and usage "billed directly to the end user" | https://code.claude.com/docs/en/legal-and-compliance |
| 8 | Personal Agent SDK and `claude -p` use on a Claude plan draws from subscription limits; Max and Ultra carry $100 and $200 of monthly API credits | confirmed, caveats added | Article dated October 30, 2026 with the quoted sentence. Prices on claude.com/pricing: Pro $17 a month on annual ($200 up front) or $20 monthly, Max $100, Ultra $200. Credits: Max $100, Ultra $200, Team $20 or $100 per seat pooled and capped at $500; seven days on the plan, must link a Console organisation, no rollover, interactive Claude Code not covered | https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan , https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans , https://claude.com/pricing |
| 9 | Remote Control: claude.ai/code and mobile app drive a local session; Pro, Max, Ultra, Team, Enterprise; no API keys, Bedrock, Vertex, Foundry, gateway `ANTHROPIC_BASE_URL` or `setup-token` tokens; server mode exits after about 10 minutes offline; about 4 hours to resume; outbound HTTPS only | confirmed | "API keys are not supported"; "Server mode: Claude Code gives up after roughly 10 minutes and the `claude remote-control` process exits"; "about four hours after the server stopped"; "never opens inbound ports". Also unavailable for ZDR and HIPAA-configured organisations | https://code.claude.com/docs/en/remote-control |
| 10 | Remote Control interface is "text only" | corrected | Same page says photos and files can be attached from phone or browser. No voice mode is documented; reworded | https://code.claude.com/docs/en/remote-control |
| 11 | claude.ai connectors load only with a claude.ai subscription login, including in Agent SDK sessions; not with API key, cloud provider or `setup-token` token | confirmed | "Connectors from claude.ai are fetched only when your active authentication method is a claude.ai subscription login"; the table lists "Terminal, VS Code, JetBrains, and Agent SDK sessions". Microsoft 365, Gmail and Google Calendar "don't support local OAuth" | https://code.claude.com/docs/en/mcp |
| 12 | Custom Skills do not sync across surfaces | confirmed | "Custom Skills do not sync across surfaces"; Claude Code skills are filesystem-based in `~/.claude/skills/` and `.claude/skills/` | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview |
| 13 | Model IDs and prices: Haiku 5.5 $0.10/$0.50 up to 100K prompt tokens ($0.50/$2.50 above), Sonnet 5.5 $2/$10, Opus 5.5 $4/$20, Fable 5.2 $8/$40; 1M context, 128K output; Batch 50% off; fast mode and web search prices | confirmed | All figures match the pricing and models pages and claude.com/pricing. Cache reads: $0.01, $0.10, $0.20, $0.20. Fast mode: Opus 5.5 $8/$40, Fable 5.2 $16/$80. Web search $10 per 1,000. `inference_geo: "us"` 1.1x. Added: the 100K threshold counts cache reads and writes | https://platform.claude.com/docs/en/about-claude/pricing , https://platform.claude.com/docs/en/about-claude/models/overview |
| 14 | Forced `tool_choice` rejected by Sonnet 5.5 and Opus 5.5; cache reads 0.05x on those two | corrected (incomplete) | Fable 5.2 (and Mythos 5.2, Fable 5.1, Mythos 5.1) also return a 400 on `any` or `tool`; Haiku 5.5 accepts it. Fable 5.2 cache reads are 0.025x | https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools , https://platform.claude.com/docs/en/about-claude/pricing |
| 15 | Vision: JPEG, PNG, GIF, WebP; 10 MB; 8000 x 8000 px; 600 images per request; `ceil(w/28) x ceil(h/28)` tokens; 640 x 480 = 414 tokens; will not name people | confirmed | All found. 23 x 18 = 414 and 37 x 28 = 1,036 recomputed; per-1,000-frame costs recomputed and correct. Extra: above 20 images in one request a stricter per-image size limit applies | https://platform.claude.com/docs/en/build-with-claude/vision |
| 16 | No public Anthropic speech-to-text, text-to-speech or realtime audio API | confirmed against the docs | No such entry in the platform docs index, the features overview or the release notes (latest entry November 30, 2026). `/voice` needs "A Claude.ai account". An announcement outside the docs could not be searched for | https://platform.claude.com/docs/en/release-notes/overview , https://platform.claude.com/llms.txt , https://code.claude.com/docs/en/voice-dictation |
| 17 | Usage Policy effective 2026-11-12: mobile robots under High-risk Physical Actions; independent limits; safe state on lost connection; consumer-device exclusion; AI disclosure | confirmed | "Effective Nov 12, 2026". Quotes found verbatim, including "navigate a vehicle, vessel, aircraft, drone, or mobile robot in a place where people may be present" and "enforced by the equipment or a controller independent of model output". Whether our robot fits the exclusion is our reading, marked unverified | https://www.anthropic.com/legal/aup |
| 18 | Usage Policy "prohibits facial recognition and emotion recognition" | corrected (wording) | Emotion recognition of a natural person is prohibited "except for medical or safety reasons". Facial recognition appears inside the ban on targeting or tracking a person "without that person's consent" and in the ban on collecting biometric data without permission, not as a stand-alone ban. The vision page separately says Claude refuses to name people | https://www.anthropic.com/legal/aup , https://platform.claude.com/docs/en/build-with-claude/vision |
| 19 | `PreToolUse` hooks can deny or rewrite; a throwing callback lets the action proceed unless `on_failure="block"` (Python 0.2.177+, TypeScript 0.3.317+); 600 s default timeout; timeout blocks | confirmed, wording tightened | "the action goes ahead"; "A `PreToolUse` guard that crashes then lets the tool call reach the normal permission flow"; versions as stated; "600 seconds for most events"; on timeout "Claude Code blocks the tool call". Version 0.2.177 exists on PyPI (2026-11-03) and 0.3.317 on npm | https://code.claude.com/docs/en/agent-sdk/hooks |
| 20 | Recommended permission set-up: `dontAsk` plus "ask the owner by voice" | corrected | "In `dontAsk` mode, this step is skipped and the tool is denied": the `canUseTool` callback is never called and every would-be prompt becomes a denial. Voice confirmation needs `default` mode with `canUseTool`, or a hook that decides | https://code.claude.com/docs/en/agent-sdk/permissions |
| 21 | Retention: API 30 days, no training on customer content; consumer 30 days or 5 years; ZDR by sales, not for Fable; 18+ for consumer accounts | confirmed, wording tightened | Data usage page: 5-year and 30-day consumer periods, 30-day commercial standard. Commercial Terms (effective Jun 17, 2025): "Anthropic may not train models on Customer Content from Services". Retention page: Fable models "not available under Legacy ZDR unless expressly authorized"; flagged content "up to 2 years". Consumer Terms (effective Oct 8, 2025): "at least 18 years old or the minimum age required to consent ... whichever is higher" | https://code.claude.com/docs/en/data-usage , https://platform.claude.com/docs/en/manage-claude/api-and-data-retention , https://www.anthropic.com/legal/commercial-terms , https://www.anthropic.com/legal/consumer-terms |
| 22 | API tiers: Start $500, Build $1,000, Scale $200,000; Haiku 5.5 Start tier 4,000 requests and 2M input tokens per minute | confirmed, caveat added | Figures match (plus 400,000 output tokens per minute). New organisations may begin in an "Evaluation tier" with lower limits | https://platform.claude.com/docs/en/api/rate-limits |
| 23 | Section 8 monthly cost table ($4 light, $26 family, $153 power user) | arithmetic confirmed; inputs unverifiable | Every line with stated inputs recomputed from published prices and matches; the nightly memory batch line has no stated inputs. Token counts and usage counts are the researcher's assumptions; cold-cache and 100K-threshold sensitivities added | https://platform.claude.com/docs/en/about-claude/pricing (prices only) |
| 24 | MCP connector beta headers, prompt-cache 512-token minimum, memory tool `memory_20250818`, Batch timing, branding and trademark quotes, minors guidance | confirmed | `mcp-client-2026-09-15, mcp-client-2025-11-20`; "512 tokens" for all four current models; memory tool "stable" and client-side; "most batches completing within 1 hour", 24-hour expiry; branding list and "only in materials we approve beforehand" found; minors page lists age verification, monitoring, COPPA statement and "will periodically audit" | https://platform.claude.com/docs/en/agents-and-tools/mcp-connector , https://platform.claude.com/docs/en/build-with-claude/prompt-caching , https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool , https://platform.claude.com/docs/en/build-with-claude/batch-processing , https://www.anthropic.com/legal/trademark-guidelines , https://support.claude.com/en/articles/9307344-responsible-use-of-anthropic-s-models-guidelines-for-organizations-serving-minors |
| 25 | MCP specification details (transports, OAuth 2.1) | unverifiable | modelcontextprotocol.io still blocked; left marked "(memory; spec site blocked)" | (none) |
| 26 | Python equivalent of `alwaysLoad` for in-process tools | unverifiable | TypeScript option documented; MCP docs describe a server-level `alwaysLoad` field and a per-tool `_meta` key; the Python reference has no mention | https://code.claude.com/docs/en/agent-sdk/custom-tools , https://code.claude.com/docs/en/mcp |

Net effect of the corrections on decisions: nothing in the cost or legal picture moved by more than a caveat. The two changes that alter the build are the permission mode (row 20) and the Haiku 100K price threshold (row 13). The aarch64 wheel (row 2) removes a risk. The Pi-specific runtime behaviour (row 5) is still the main untested item: install the SDK on the actual board before committing to it.
