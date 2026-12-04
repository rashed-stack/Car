# Verdicts on review S (security and privacy), checked 2026-12-04

Checker worked on its own fresh tar copy of robot/ in the session scratchpad (`v-sec/robot`), with its
own probe scripts (`v-sec/probes`: s1.py, pol.py, conf.py, s7.py, mem.py, mut.py). Nothing of the
reviewer's copy or scripts was used. Real-model spend for this check: USD 0.00 (no model runs).
Load during the heavy runs: uptime load average 5.0 to 6.3 on 4 cores (other reviews running).

## Summary for the founder

Most of the reviewer's findings are real. I could reproduce 21 of 22 in code; none was wrong.
Three need a smaller label than the reviewer gave:

- The money and "send without asking" gaps (S3, S10) are real in the rule code, but today's product
  build connects no outside services at all, so no money can move and no mail can be sent yet. The
  builder had already listed the weakness. It becomes urgent the day the phone page lets the owner
  add services. I rate S3 major, not blocker.
- The two real blockers stand: remote sessions in owner mode are never announced and the camera is
  not blocked (S1), and the safety chip can be put into update mode from the Pi over USB with no
  button (S2). I rebuilt the chip firmware myself and the reset path is in it. With the reviewer's
  fix (two settings switched off) the reset path is gone; I checked that too.
- 5 of the brain's privacy and confirmation rules can be deleted and all 510 tests still pass (S13);
  I confirmed this with my own mutations. A control mutation (switching off the money rule) was caught.

Brain tests: 510 passed in 61 s (README and VERIFICATION.md top line say 508; VERIFICATION.md line
186 says 510).

## Verdicts

| ID | Verdict | Severity | Evidence (my own commands) |
|---|---|---|---|
| S1 | confirmed | blocker | `grep -rln start_remote_session\|remote_session_started` over brain, persona, integration: only reflex.py, policy.py (definitions), tests, API.md and persona/evals/run.py. probes/s1.py builds `mcp_stdio.BodyToolServer(virtual=True)` and calls `see`: returns text + image (14,980 bytes), `policy.remote_active False`, `body.remote_session False`. OWNER_MODE.md lines 53-55 say "the policy enforces both". Fix direction is right; detecting a Remote Control session is the open design question. |
| S2 | confirmed | blocker | My own RP2350 build of the current sources (`cmake -S firmware/targets/rp2350`, pico-sdk from the scratch build): `nm` shows `resetd_init`, `tud_cdc_line_coding_cb`, `rom_reset_usb_boot_extra`. SDK stdio_usb.h lines 50 and 95 default both reset options to 1; firmware sets no override (grep). reset_interface.c line 177: 1200 baud -> `rom_reset_usb_boot_extra`. Spec `firmware_update` "Physical button on the prototype", SAFETY_CASE item 9 says the same. Fix checked: adding `target_compile_definitions(... RESET_VIA_BAUD_RATE=0 ... VENDOR_INTERFACE=0)` and rebuilding leaves 0 of those symbols. Not tried on hardware. |
| S3 | partly | major | probes/pol.py: unlocked owner `placeOrder`, `order`, `wire_funds`, `create_charge`, `createPaymentIntent`, `create_invoice`, `launch_campaign`, `rent_gpu` -> allow (rule owner); `checkout`, `pay`, `complete_purchase`, `place_order` -> deny. But session.py `_servers()` attaches only the body, memory and mind servers and `tools=[]`, so no outside tool exists in product mode today; the local page that would add servers is not built. Builder disclosed it (brain SPEC_ISSUES 22). Spec itself says word matching is a fallback until a per-connector table. Real but latent: not a blocker today. Model-refusal claim not re-run. Fix (unknown tool = confirm, per-connector table) would work. |
| S4 | partly | major | pol.py: guest `mcp__homeassistant__unlock_door`, `mcp__home__alarm_disarm`, `mcp__homeassistant__call_service` -> allow guest_ability. Spec policy_defaults.guests gives guests "house controls". Same caveat as S3: no Home Assistant server is attached in the current build. Real-model runs not repeated. |
| S5 | confirmed | major | probes/conf.py (make_stack, owner unlocked): authorize `send_email` to attacker@evil.example -> spoken "Before I send email: this sends, deletes or shares something; the owner has to say yes. Allow?"; `hear("yeah sure")` -> allow confirmed. No recipient or first words, contrary to spec confirmation_prompt. "A guest's yes does not count" is in persona/skills/agent-concierge/SKILL.md line 15; the code cannot tell voices apart (spec: no biometrics), so that sentence cannot be true. |
| S6 | confirmed | major | `Policy(); spend.add(31)` -> may_spend False, path None; new `Policy().spend.total_usd` -> 0.0. No caller passes a path (grep of app, demo, stack). RUN_ON_ROBOT.md line 88 `Restart=always`. |
| S7 | partly | minor | probes/s7.py: after `remote_session_started`, `light off` -> "Lights off.", last LIGHTS frame pattern OFF. But the eye violet ring stays on (`eyes.remote_ring True` after), and the spoken announcement was made, so the session is still visible. `look target:person` works during the session (uses vision without the remote check) but returns only a direction, no image; `see` is refused. Only reachable once S1 is fixed. |
| S8 | confirmed | major | spec.json and MASTER_SPEC.md: setupd "Local page at risha.local: ... API key entry, MCP servers, memory book, skills, owner unlock, mode switch"; no login, pairing, TLS or CSRF wording (grep for pair, auth, login, TLS, https); the only "pairing code" is something the eye can display. |
| S9 | confirmed | minor | Own demo on port 18799 (`--no-model --no-idle`): cross-origin POST with text/plain, Origin and Host evil.example -> `{"ok": true, "result": "owner unlocked"}`; `/say` -> `{"ok": true}`. Process stopped afterwards. Loopback by default, developer tool: minor is right. |
| S10 | partly | major | pol.py: owner `sendEmail`, `chat_postMessage`, `trash_file`, `update_permissions`, `deleteEvent`, `sms`, `tweet`, `merge_pull_request` -> allow; `send_email` -> ask. Same caveat as S3 (no outside tools attached today, disclosed in SPEC_ISSUES 22). `mcp__memory__forget` is reachable today and allowed without asking (see S19). |
| S11 | confirmed | major | RUN_ON_ROBOT.md section 3: key file `/etc/risha/anthropic.key` mode 0400, permissions only; spec has no encrypt, wipe or revoke wording (grep). Owner login file location not checked on a real Pi. |
| S12 | confirmed | major | pol.py with developer switch: owner `Bash` -> allow (rule developer_switch), no confirmation; session.py `_sdk_env` puts ANTHROPIC_API_KEY into the child's environment; options() enables Bash for the unlocked owner with the switch. Needs the owner to turn the switch on. |
| S13 | confirmed | major | probes/mut.py, each mutant a full suite run (about 60 s each): (a) no-session-persistence removed, (b) setting_sources user+project, (c) clip containment check removed, (d) forget minimum 3 -> 1, (e) yes checked before no: all SURVIVED "510 passed". Control mutant (money rule allows) KILLED "4 failed, 506 passed". The unmutated code does answer "yes... no, wait" with deny (conf.py), so (e) is untested, not broken. |
| S14 | confirmed | minor | probes/mem.py: remember "Omar's door code is 4471" -> "Noted in people.md."; the code appears in the memory excerpt that session.py lines 186-188 put into the system prompt. persona/memory/README.md line 40 says codes are never kept. |
| S15 | confirmed | minor | spec.json line 1756 "Two ESP32-S3 on the eye boards (radios off)"; MASTER_SPEC lines 973 and 1134 "no Bluetooth ... one pre-certified radio"; eye boards sit on the Pi's USB hub (spec). Reflashing over USB not tried. |
| S16 | confirmed | minor | spec connector text "USB-C receptacle, power delivery sink and USB 2.0 service": no data path stated. |
| S17 | confirmed | minor | RUN_ON_ROBOT.md line 36 `pip install claude-agent-sdk mcp pillow` unpinned, line 33 clone at HEAD; pyproject `claude-agent-sdk>=0.2`. Spec asks for version-pinned Claude Code. I found no "software bill of materials" wording in spec.json or MASTER_SPEC.md, so that part of the statement is unsupported. |
| S18 | confirmed | minor | owner_mode/.mcp.json `RISHA_CONTROLLER=/dev/ttyACM0`; udev rule gives the node to group risha-spine, mode 0660; only body and risha are added to the group. Owner mode therefore fails, or the owner must join the group, which opens the S2 1200-baud path to the owner's Claude Code. Not run on a Pi. |
| S19 | partly | minor | mem.py: forget "4471" -> note gone, audit file (when one is configured) still has "4471"; forget "the" -> "Forgot 2 notes.", policy allow without asking. But the product application writes no audit file by default (RUN_ON_ROBOT.md line 113: "pass audit_path (not yet a command-line option)"); the audit is an in-memory list of 5,000 entries lost at restart. The owner-mode audit file has body tools only. So the leftover copy is smaller than stated. |
| S20 | partly | minor | pol.py: guest `mcp__memory__remember` and `forget` -> deny; app_defaults memory_files are people, places, preferences (no notes.md); persona/memory/README.md lines 16 and 60 promise notes.md and guest "forget me". But the house-messenger skill itself stores in people.md, not notes.md, and already says delivery goes to whoever gives the name (not a secure channel). |
| S21 | partly | minor | Owner-mode `see` (s1.py) says "It is dropped from history after this turn" while OWNER_MODE.md line 75 says photos stay: confirmed. The memory README does say the nightly tidy-up sends the text to the API, so "no cloud copy" is a mild overclaim, not hidden. Spec "Audio is deleted after transcription" vs cloud speech: wording only. |
| S22 | partly | minor | run_all.sh line 14 and rig.py line 31 default to this session's scratch path. run_all.sh builds the binary into that path before running it; only rig.py used alone runs whatever is there. On this machine /tmp/claude-0 is mode 0700 root, so no other user can plant a file; the portability problem is real. |

## Not checked

- Any real-model run (S3, S4, S14 model refusals); no money spent.
- Anything on hardware: USB reflash (S2), eye-board reflash (S15), file locations on a Pi (S11, S18).
- The reviewer's summary claims "firmware host build 111 of 111" and "no keys in the repository".
