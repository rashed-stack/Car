# Owner mode: your own Claude Code on Risha

Owner mode runs the unmodified Claude Code program on the robot, signed in by you with your own Claude
account. Risha adds one thing: a local MCP server named `body` that gives your session the same 16 body
tools as product mode (look, express, posture, go, go_to, knock, play, stop, see, hear_direction, say,
light, show, task, status, places), through the same policy and the same link to the safety controller.

Status: the server and `.mcp.json` were tested in a Linux container against the virtual controller,
including one non-interactive Claude Code run (see "What was tested"). **Not tested on hardware**, and
not tested on a Raspberry Pi.

## 1. Sign in (you do this, on the robot, over SSH)

Risha never sees, stores or relays your Claude credential. You sign in yourself, with Anthropic's own
flow, as the `owner` user that exists only for this:

```
ssh owner@risha.local                 # the password is the one you set on the local page
claude auth login                     # Anthropic's browser flow; open the link on your own phone or laptop
claude auth status --text             # shows the account and when the sign-in ends
```

- The credential stays in `/home/owner/.claude/` (mode 0600). Risha's own services run as the users
  `risha` and `body`, which cannot read that directory; nothing Risha ships opens it.
- Do not put an API key or a gateway address in the owner's environment: with an API key set, Remote
  Control is refused and claude.ai connectors do not load (spec brain.modes).
- The robot reads only the "Sign-in ends" line of `claude auth status --text` to remind you a week
  before the sign-in expires (spec; that reminder is not built in this package).

## 2. Give your session the body

Copy `owner_mode/.mcp.json` into the folder you run Claude Code from on the robot (for example
`/home/owner/risha/.mcp.json`), then start Claude Code there and approve the `body` server once:

```
cd ~/risha && claude
```

The file starts `python3 -m risha_brain.mcp_stdio` from `/opt/risha/brain` and points it at the
controller (`RISHA_CONTROLLER=tcp://127.0.0.1:27182`, the socket `bodyd` will serve). Since review S18 the
server never opens the serial port itself (spec: only the `body` user may): it accepts a `tcp://`
address or `--virtual` and refuses anything else. `bodyd` is not built, so **on a real robot owner mode
has no body tools yet** (open spec proposal Q18). `"alwaysLoad": true` keeps the body
tools in every request instead of behind tool search (measured in `LATENCY.md`: one model round trip
saved per turn that moves). Each tool is also listed with `_meta "anthropic/alwaysLoad": true`.

To try it without a robot:

```
cd robot/brain
python3 -m risha_brain.mcp_stdio --virtual        # its own virtual controller; speaks MCP on stdin/stdout
```

or point a `.mcp.json` at it with `"args": ["-m", "risha_brain.mcp_stdio", "--virtual"]`.

Remote Control (optional, yours to enable): `claude remote-control --name "Risha"` in the same folder,
as a service. It makes outbound connections only.

The body server cannot tell a Remote Control session from a terminal at the robot (review B12), so since
2026-12-04 it treats **every** owner-mode session as remote: when the server starts, Risha says that the
owner is connected (owner mode), the lights go steady violet, `light` requests are kept violet, and `see`
is refused (the camera stays off). This is enforced in `risha_brain/policy.py` and `risha_brain/reflex.py`
and tested in `tests/test_app_mcp_stdio.py`. Revision C (Q18) removed `--local-console`: a session at the
robot's own keyboard is announced the same way. The camera is enabled for a remote session only when a
person at the robot holds the crown for at least 1 s after the announcement
(`Policy.enable_remote_camera(by, hold_started=..., hold_s=...)`); each photo then plays the shutter chime
and flashes the eyes white.

## 3. What works and what does not

| | Owner mode |
|---|---|
| Body tools | All 16, through the same policy (mode "owner") and audit log; against the virtual controller only until `bodyd` exists; `see` refused until a person at the robot holds the crown after the announcement (Q18) |
| Spoken output | Yes, when your session calls `say` |
| Hands-free voice input | No. Not shipped until Anthropic confirms in writing that a voice front end may drive a customer-signed-in Claude Code. Type in the terminal or use the Claude app |
| claude.ai connectors | Yes, under a subscription sign-in (Anthropic's feature, not ours) |
| Guests | No. Nobody but you drives your session |
| Always-on ambient behaviour | No |
| Billing | Your plan, by Anthropic directly; Risha's spend meter does not apply |
| Safety | Unchanged: the safety controller enforces every limit whatever the session asks; stop always works |

Prototype limits:
- The spec's `bodyd` (one daemon owning the serial port and serving both modes over a socket) is not
  built. The stdio server no longer opens the serial port (review S18), so on the robot owner mode has no
  body until `bodyd` exists. Owner mode and the product application cannot drive the body at the same time.
- Photos returned by `see` stay in your session's history; product mode drops them after each turn,
  Claude Code does not.

## 4. Questions still open with Anthropic (none of these is answered here)

1. May a voice front end on the robot drive a Claude Code session the customer signed in to? (spec
   brain.modes; until answered, owner mode has no hands-free voice.)
2. May we ship a terminal page on the robot's local web page for `claude auth login`, or must the owner
   use SSH? (spec setupd: "No web terminal until Anthropic confirms one in writing".)
3. Approval of the onboarding wording; marketing does not say "sign in with your Claude account" until
   then (spec brain.mode_notes).
4. Do account skills from claude.ai sync into terminal sessions? Brief 01 says yes, brief 04 quotes
   "Custom Skills do not sync across surfaces" (unverified either way; the folder on disk is what we rely on).
5. Is a household using the owner's plan through the robot within "ordinary, individual usage"? (brief 04;
   our design assumes no and keeps owner mode to the owner.)

## 5. What was tested (in this container, not on hardware)

- `tests/test_app_mcp_stdio.py`: the mcp package's stdio client starts the server as a subprocess with
  `--virtual`, lists 16 tools (each with `anthropic/alwaysLoad`), calls status (which says "remote
  session"), posture stand, go 500 cm (clamped to the 100 cm cap), see (refused: remote session), an
  invalid express (error flag set) and stop, and checks the audit log. Further tests check the
  announcement and violet light at start, that `--local-console` is gone (revision C), and that a serial
  path is refused.
- The installed `claude` program (2.1.334) ran once with `-p`, `--mcp-config` pointing at a copy of this
  file using `--virtual`, `--strict-mcp-config` and three allowed body tools: it stood up, rolled 30 cm and
  read the battery (exit 0, 4 turns, about 6.7 s). Exact command and output in `VERIFICATION.md`.
