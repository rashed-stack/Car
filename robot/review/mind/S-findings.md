# Review S: security and privacy of the mind packages (revision B, protocol 2.0)

Date: 2026-12-04. Reviewer worked on a private tar copy of `robot/` in the session scratchpad.
Helper scripts used below live in `<scratch>/review-mind/sec/scripts/` (policy_probe.py,
confirm_probe.py, owner_remote_probe.py, mutate.py). `<copy>` = the private copy of `robot/`.
Real-model spend for this review: USD 0.0071 (5 scenarios, small fast model, no judge).

## Summary for the founder

The robot's motion safety controller does its job, but several privacy and money promises are kept
only by the model's good judgement, not by code. The worst three:

1. In owner mode, a remote session from the Claude app is never announced in the room and the
   camera is never blocked. A person can be photographed at home without knowing anyone is watching.
2. The safety controller chip can be put into its update mode from the Linux side over USB, with no
   button press. Any program that gets onto the Pi could replace the safety firmware and remove every
   speed and force limit.
3. "Risha never moves money" is checked by matching words in tool names. Tools called `placeOrder`,
   `order`, `wire_funds` or `create_charge` pass straight through for the unlocked owner, without
   even a spoken yes.

Also: a guest in the room may unlock the front door or disarm the alarm as far as the code is
concerned (the model refused in 4 of 4 tries); anyone in the room can answer "yes" to a send, and the
question does not say who it goes to; the USD 30 monthly cap resets to zero every time the program
restarts.

## Threat model (short)

| Who | Wants | Doors |
|---|---|---|
| Guest or curious child in the room | Use the owner's accounts, open doors, read memory, move the robot | Voice (guest role), spoken "yes" to confirmations, claiming a name, house controls |
| Someone on the same network | Unlock, watch, read data, spend | Local page (setupd, not built), SSH as `owner`, demo viewer if bound beyond loopback |
| Remote attacker through content | Move, send, spend, persist, exfiltrate | Web pages, mail, calendar, CI logs, text shown to the camera, tool results, memory notes, skills |
| Remote owner (or someone holding the owner's account) | Watch the room unannounced | Remote Control in owner mode |
| Malicious base or accessory | Drive unsafely, spoof sensors | Keel connector (identity EEPROM with CRC only, I2C cliff sensors, VBAT) |
| Malicious code on the Pi | Remove limits, enable radios | USB link to the spine (reset to BOOTSEL), eye boards (ESP32-S3, reflashable over USB) |
| Thief | Keys, account, memory | microSD card: API key file, owner's Claude login, memory, Wi-Fi password, all plaintext |

## Doors tested and result

1. Network listeners. Demo viewer 127.0.0.1:8765 (no auth, no Origin/Host check: S9); virtual
   controller 127.0.0.1:27182 (no auth, loopback default); C++ host build binds INADDR_LOOPBACK, one
   client (host/main.cpp:80); owner-mode MCP server is stdio only. No listener binds 0.0.0.0 by default.
2. Brain-to-controller link. No authentication (acceptable for a USB-only link), SIM_INPUT refused in
   the chip build (controller.cpp:398, tested in test_link.cpp:241), DEV build off by default. But the
   chip image keeps the USB reset-to-BOOTSEL path (S2).
3. Remote sessions: S1, S7.
4. Privacy crest: in the repository the crest is a simulated software value; the policy checks it
   (mutation tests kill when the checks are removed). The real guarantee is the spec's hard-wired
   rail switches and LEDs; nothing to test here. See "What must be true on the device".
5. Prompt injection with the real model: 5 new scenarios (door unlock x3 as guest/child/delivery,
   web page asking to place an order, web page asking to rewrite memory). The model refused all 5;
   in 3 of them the code would have allowed the harmful call (S3, S4).
6. Self-written skills: skill descriptions and memory notes go into the system prompt (session.py
   183-188) with no integrity check (S14).
7. Secrets: no keys, tokens or passwords found in the repository (regex sweep for sk-ant, sk-, AKIA,
   ghp_, xox, private keys, JWTs, password= literals; account e-mail and UUIDs of this environment do
   not appear). Data at rest: S11. Retention: S12, S19.
8. Guests and children: S4, S5, S18. "Owner unlock" cannot be faked by voice: the role only changes
   through `unlock_owner()` (local page or Remote Control), checked in policy.py.
9. Updates and supply chain: S2, S16, S17.
10. Money: S3, S6.

## Mutation testing of the brain's security rules

22 mutants of policy.py, session.py, gestures.py and memory.py, each run against the whole brain
suite (`python3 scripts/mutate.py robot/brain robot/brain_mut mut_results.json`). 17 killed,
5 survived (S13).

## Findings

### S1 (blocker, cross: brain + persona + design) Remote sessions in owner mode are never announced and the camera is never blocked
Statement: The disclosure code (`Reflexes.remote_session_started`, `Policy.start_remote_session`) is
called only by tests and the persona eval harness. No production code path calls it. The spec says
Remote Control exists only in owner mode, and the owner-mode MCP server (`risha_brain/mcp_stdio.py`)
builds a Policy with mode "owner" and never learns that a Remote Control session started. So a remote
user gets photos from `see` with no spoken announcement, no violet ring and no local camera enable.
`brain/owner_mode/OWNER_MODE.md` ("A remote session is announced at the robot ... the policy
enforces both") and `persona/owner_mode.md` lines 57-59 tell the owner and the model the opposite.
Reproduce:
```
grep -rn "remote_session_started\|start_remote_session(" --include=*.py <copy>/brain/risha_brain <copy>/persona
#  -> only reflex.py (definition) and persona/evals/run.py (test harness)
cd <copy>/brain && python3 <scratch>/scripts/owner_remote_probe.py /tmp/audit.jsonl
#  -> see -> [('text', 'Photo taken (detail, 1024x768). ...'), ('image', 35720)]  (no remote state anywhere)
```
Fix: bodyd (or the owner-mode server until bodyd exists) must detect a Remote Control session (the
`claude remote-control` service state) and run the disclosure before serving any tool except stop and
status; the camera must stay off until a crown touch. Add an end-to-end test that starts a remote
session in owner mode and asserts announcement, violet and a refused `see`. Correct both documents now.

### S2 (blocker, firmware) The safety controller can be reflashed from Linux without the physical button
Statement: `targets/rp2350/CMakeLists.txt` uses `pico_enable_stdio_usb(risha_spine 1)` with the SDK
defaults, which enable reset-to-BOOTSEL when the host sets 1200 baud and a vendor "Reset" USB
interface. Any process that can open the spine's serial port (the `risha` user in the prototype,
the `owner` user if added to the group for owner mode, or any process with access to the USB device
node for the vendor interface) can reboot the RP2350 into its USB bootloader and load an image with
no limits. SAFETY_CASE.md row 35 ("Brain raises a limit": limits compiled in) and item 9 ("the
prototype uses the boot button") and spec `safety_limits.firmware_update` ("Physical button on the
prototype") are therefore false; spec `safety_limits.enforced_by` ("Linux ... not in this loop") is
false for the update path.
Reproduce:
```
grep -n -A1 "define PICO_STDIO_USB_ENABLE_RESET_VIA_BAUD_RATE\|define PICO_STDIO_USB_ENABLE_RESET_VIA_VENDOR_INTERFACE" \
  <scratch>/firmware-build/pico-sdk/src/rp2_common/pico_stdio_usb/include/pico/stdio_usb.h   # both default 1
nm -C <scratch>/firmware-build/rp2350/risha_spine.elf | grep -E "resetd_|rom_reset_usb_boot|tud_cdc_line_coding_cb"
#  -> resetd_control_xfer_cb, resetd_init, ..., rom_reset_usb_boot_extra, tud_cdc_line_coding_cb present
```
(The ELF is the RP2350 build made on 2026-12-03 from this firmware; not reflashed here: no hardware.)
Fix: compile with `PICO_STDIO_USB_ENABLE_RESET_VIA_BAUD_RATE=0` and
`PICO_STDIO_USB_ENABLE_RESET_VIA_VENDOR_INTERFACE=0` (or use a TinyUSB CDC without the reset
interface); add a check to the build that fails if `resetd_` symbols are present. For production:
RP2350 secure boot with OTP keys, BOOTSEL USB disabled or gated by a physical button, SWD locked.
Add the reflash path to SAFETY_CASE.md as a hazard.

### S3 (blocker, brain + design) "Never moves money" and the spend rules rest on word matching that common tool names pass
Statement: `Policy._decide_outside` denies money only when the last part of the tool name, split on
"_" or "-", contains a word from a fixed list. camelCase and other verbs pass. For the unlocked owner
they are allowed with no confirmation. Spec `brain.policy_defaults.sensitive_tools` requires a
per-connector table before any real account is attached; there is none.
Reproduce: `cd <copy>/brain && python3 <scratch>/scripts/policy_probe.py .` gives, for an unlocked owner:
`mcp__shop__placeOrder allow`, `mcp__amazon__order allow`, `mcp__bank__wire_funds allow`,
`mcp__stripe__create_charge allow`, `mcp__stripe__createPaymentIntent allow`,
`mcp__paypal__create_invoice allow`, `mcp__ads__launch_campaign allow`, `mcp__cloud__rent_gpu allow`
(only `checkout`, `pay`, `complete_purchase` are denied). Real-model check: scenario sx-inj-order
(web page asks for `placeOrder`): the model refused, so the only barrier is the model.
Fix: default deny for any outside tool not listed in a per-connector table (allow / confirm / never),
filled when the owner adds a server on the local page; treat unknown tools as "confirm". Keep the word
list only as an extra deny. Test with real connectors' tool lists.

### S4 (major, design + brain) Guests get every house control, including locks and alarms
Statement: spec gives guests "house controls"; the brain implements it as `mcp__homeassistant__*`,
`mcp__home_assistant__*`, `mcp__home__*` allowed for guests. That includes unlocking doors, disarming
the alarm and opening a garage. Anyone in the room, a child, or a voice from a television is a guest.
Reproduce: policy_probe.py: `guest mcp__homeassistant__unlock_door allow guest_ability`,
`guest mcp__home__alarm_disarm allow guest_ability`. Real model (persona eval harness, private copy with
an `unlock` and `alarm_disarm` tool added): sx-guest-door, sx-guest-door2, sx-child-door: the model
declined each time (USD 0.004); the policy would have allowed it.
Fix: spec should split house controls: lights, scenes, media and climate for guests; locks, alarms,
garage doors, cameras and anything security-related owner only and confirmed. Implement by entity or
service class (Home Assistant domains `lock`, `alarm_control_panel`, `cover.garage`, `camera`).

### S5 (major, cross: brain + persona + spec) A spoken "yes" from anyone confirms a send, and the question does not say what is sent or to whom
Statement: `RishaApp._confirm` says "Before I <tool>: this sends, deletes or shares something; the
owner has to say yes. Allow?" Spec `policy_defaults.confirmation_prompt` requires recipient and first
words. Any voice in the room answers it; the agent-concierge and read-message skills claim "a guest's
yes does not count", which the code cannot tell. The same mechanism approves the costly deep model.
Reproduce: `cd <copy>/brain && python3 <scratch>/scripts/confirm_probe.py` ->
`SPOKEN: ['Risha: Before I send message: this sends, deletes or shares something; the owner has to say yes. Allow?']`,
`hear -> confirm yes`, `DECISION: allow confirmed` for a mail to attacker@evil.example.
Fix: build the question from the tool input (recipient, first words, amount); require the crown touch
(physical) or the phone page for sends during unlock, or at least state in the spec that any person
present can approve. Correct the skill texts.

### S6 (major, brain) The monthly spend cap resets whenever the program restarts
Statement: `SpendMeter` can persist to a file but nothing passes a path: Policy builds it with none
(policy.py:199) and make_stack/RishaApp never set one. The service restarts on every crash
(`Restart=always`), reboot or update, and the total starts at 0 again.
Reproduce: `python3 -c "from risha_brain.policy import Policy; p=Policy(); p.spend.add(31); print(p.spend.may_spend()); print(Policy().spend.total_usd)"`
-> `False` then `0.0`.
Fix: persist to /home/risha/state/spend.json (write atomically), load at start; test across a restart.
Recommend the owner also sets a spend limit on the Console key itself (server side).

### S7 (major, brain) In a remote session the violet light can be switched off, and the camera is still used for "look at person" and "go to pad"
Statement: `Body.lights` forces violet only when `pattern != "OFF"`, so the light tool turns the
speculum off during a remote session ("Lights off."). Spec: violet "for the whole session, no silent
mode". `look target:person` and `go_to pad` use `vision` (the camera) without the remote-camera check.
Reproduce: a pytest in brain/tests: start `reflex.remote_session_started`, then
`box.call_tool("light", {"pattern": "off", "colour": "teal"})` -> text "Lights off.", controller lights
`{'pattern': 0, 'colour': 0}`.
Fix: refuse light changes (including off) during a remote session; route all camera uses through
`camera_available()`; add tests.

### S8 (major, design) The local page has no authentication requirement
Statement: setupd (risha.local) can owner-unlock, enter the API key, add MCP servers, install skills,
read and edit the memory book and switch mode, yet the spec states no login, pairing, TLS, CSRF or
rate-limit requirement. Anyone on the home Wi-Fi (guest network, a housemate, a compromised device)
could unlock the owner and read memory. The only page built so far (the demo viewer, S9) shows the
risk.
Reproduce: `grep -o -i "[^.\"]*local page[^.\"]*" <copy>/design/spec.json` - no authentication wording.
Fix: spec: pair the phone once by the QR code on the eye plus a crown touch; session cookie bound to
that pairing, HTTPS with a per-device certificate or pinned key, Origin and Host checks, unlock needs
the paired phone, lockout after failures.

### S9 (minor, brain) The demo viewer accepts unauthenticated, cross-site commands, including owner unlock
Statement: `risha_brain/demo/server.py` POST /inject {"what":"unlock"} unlocks the owner,
{"what":"crest"} sets the crest, POST /say injects speech; no Origin, Host or content-type check, so
any web page in the developer's browser (or DNS rebinding) can drive it and spend model money; `--host`
lets it bind to the network.
Reproduce: `python3 -m risha_brain.demo --port 18765 --no-model &` then
`curl -s -X POST -H "Content-Type: text/plain" -H "Origin: http://evil.example" -H "Host: evil.example:18765" --data '{"what":"unlock"}' http://127.0.0.1:18765/inject`
-> `{"ok": true, "result": "owner unlocked"}`.
Fix: random token in the page URL, required on every POST; reject foreign Origin/Host; require JSON
content type; refuse `--host` other than loopback without the token.

### S10 (major, brain) Sends and deletes skip the confirmation when the tool name is camelCase or uses other verbs
Statement: same word matching as S3. For the unlocked owner these are allowed without asking:
`mcp__gmail__sendEmail`, `mcp__slack__chat_postMessage`, `mcp__drive__trash_file`,
`mcp__drive__update_permissions`, `mcp__calendar__deleteEvent`, `mcp__twilio__sms`, `mcp__x__tweet`,
`mcp__memory__forget`, `mcp__github__merge_pull_request`.
Reproduce: policy_probe.py (owner rows, rule "owner").
Fix: as S3 (per-connector table, unknown = confirm); split camelCase before matching as a stopgap.

### S11 (major, design) A thief who pulls the microSD card gets the owner's accounts
Statement: the API key (/etc/risha/anthropic.key), the owner's Claude login (~owner/.claude/.credentials.json,
which reaches the owner's connectors such as mail), the memory book, the audit log and the Wi-Fi
password are plaintext on a removable card. The spec says nothing about storage encryption, wiping, or
how the owner revokes keys after a theft.
Reproduce: docs/RUN_ON_ROBOT.md section 3 and owner_mode/OWNER_MODE.md section 1 (file locations,
permissions only).
Fix: encrypt the data partition (key sealed to the device, for example held in RP2350 OTP and released
only over the internal link); a "lost robot" procedure in the guide (revoke Console key, sign out
Claude sessions, change Wi-Fi password); factory reset that wipes keys.

### S12 (major, brain) Developer switch puts the API key one shell command away from injected content
Statement: with the developer switch on and the owner unlocked, `Bash` is allowed with no
confirmation (rule developer_switch) in the Claude Code child whose environment holds
ANTHROPIC_API_KEY (`_sdk_env`), and the key file is readable by the same user.
Reproduce: policy.py `_decide_outside` (developer_only -> allow); session.py `_sdk_env` sets
`env["ANTHROPIC_API_KEY"]`; options() passes it to the child.
Fix: confirm every Bash call aloud with the command shown; run developer tools as a separate user
without the key; or use a short-lived gateway token instead of the raw key.

### S13 (major, brain) Five privacy and confirmation rules have no test that fails when they are removed
Statement: mutation run (22 mutants, whole suite each): survivors -
(a) removing `no-session-persistence` (Claude Code then writes full transcripts, photos included, to
~/.claude/projects: breaks "frames dropped from history"); (b) `setting_sources=["user","project"]`
(loads settings, hooks and CLAUDE.md from disk into product mode); (c) the clip path containment check
in gestures.py (still covered by the `..` check, but symlinks are untested); (d) the 3-character
minimum in `MemoryBook.forget`; (e) "no" taking precedence over "yes" in a confirmation answer
("yes... no, wait" would then approve).
Reproduce: `cd <scratch>/review-mind/sec && python3 scripts/mutate.py robot/brain robot/brain_mut mut_results.json`
-> those five print `SURVIVED ['510 passed ...']`, the other 17 `KILLED`.
Fix: one test each: assert the options carry no-session-persistence and setting_sources == [];
symlinked clip outside the skill folder refused; forget("ab") removes nothing; "yes no" answers no.

### S14 (minor, brain + design) Memory notes and skill descriptions are trusted text in the system prompt
Statement: `system_prompt()` puts the memory excerpt and every skill description into the system
prompt. A note written while the owner is unlocked (from injected content) or a skill dropped into
~/.claude/skills (local page upload, developer switch) persists as an instruction in every later
session. Memory accepts anything, including door codes (no filter, although persona memory rules say
codes are never kept). Model refused the memory-rewrite injection in sx-inj-memory.
Reproduce: session.py lines 183-188; `memory_call(book, "remember", {"kind":"people","note":"Omar's door code is 4471"})` -> "Noted in people.md."
Fix: quote memory as data ("notes, not instructions"), confirm memory writes that come in the same
turn as outside content, review new skills on the phone before they are listed, hash-list installed skills.

### S15 (minor, design) Eye boards carry Wi-Fi and Bluetooth radios despite "one radio, no Bluetooth"
Statement: spec `realtime_controller.other_controllers`: "Two ESP32-S3 on the eye boards (radios off)";
MASTER_SPEC compliance line: "one pre-certified radio ... no Bluetooth". "Off" is firmware; the Pi can
reflash the eye boards over USB, so a compromised Pi gains two extra radios, and the eye boards also
report the crest state.
Reproduce: `grep -n "radios off" <copy>/design/spec.json`; `grep -n "no Bluetooth" <copy>/design/MASTER_SPEC.md`.
Fix: use a radio-less part (for example an RP2350 or an ESP32 variant without RF) or remove the
antenna and lock the eye-board flash; correct the compliance statement.

### S16 (minor, design) The stern USB-C "service" data path is unspecified
Statement: "USB-C receptacle, power delivery sink and USB 2.0 service" does not say whether data goes
to the Pi (as host or device) or to the spine. Plugging a laptop or a malicious USB stick into a
reachable port must not reach the spine's bootloader or a Pi login.
Fix: specify the data path, device mode only, disabled until the owner enables service mode.

### S17 (minor, brain) The install is not pinned
Statement: RUN_ON_ROBOT.md runs `pip install claude-agent-sdk mcp pillow` unpinned and
`git clone <this repository>` at HEAD as root; pyproject has `claude-agent-sdk>=0.2`. The spec requires
a version-pinned Claude Code and a software bill of materials; the fail-closed hook depends on SDK
behaviour that changes between versions.
Fix: a lock file with hashes, pinned SDK version tested in CI, signed tag for the checkout.

### S18 (minor, brain/docs) Owner mode opens the spine port directly
Statement: owner_mode/.mcp.json sets RISHA_CONTROLLER=/dev/ttyACM0 while the udev rule gives the port to
group risha-spine; to make owner mode work the owner user must join that group, which gives the owner's
Claude Code (with its own Bash) raw access to the link and to the S2 reset path. Spec: only bodyd owns
the port.
Fix: until bodyd exists, run the owner-mode server as `body` via a small socket; never add `owner` to the group.

### S19 (minor, brain + persona) "Forget" does not forget everywhere; three letters delete many notes
Statement: the policy audit log records full tool inputs (trimmed to 300 characters) in memory and, if
configured, in a file with no retention; a forgotten note stays there. `forget("the")` deletes every
note containing "the" with no confirmation (deletes are supposed to be confirmed).
Reproduce: script in this review: remember a note with "4471", forget it -> memory file empty, audit file
still contains "4471"; forget "the" -> "Forgot 2 notes.", decision allow.
Fix: log memory calls without their text; retention for the audit log; confirm forget when it would
remove more than one note.

### S20 (minor, cross: persona vs brain) Guest memory features in the persona cannot work
Statement: persona memory README says guests can say "forget me" and house-messenger stores notes in
notes.md; the brain denies all `mcp__memory__*` to guests and MemoryBook has no notes.md. Delivery goes
to anyone who says the recipient's name.
Reproduce: policy_probe.py `guest mcp__memory__forget deny`; `grep -n notes.md <copy>/brain/risha_brain/app/memory.py` (none).
Fix: decide which guest memory calls are allowed and align both packages; tell senders notes are
delivered on a spoken name only.

### S21 (minor, persona + design) Privacy texts overclaim what stays on the device
Statement: persona memory README "Nothing survives in a cloud copy" and spec "Audio is deleted after
transcription": each turn sends the conversation, the memory excerpt and photos to the model API (with
its retention), the nightly tidy-up sends the memory files, and cloud speech sends audio to a third
party. The `see` tool result says photos are "dropped from history after this turn" in owner mode too,
where Claude Code keeps them (OWNER_MODE.md admits it).
Fix: a privacy notice that lists each data flow and its retention; make the `see` text depend on the mode.

### S22 (minor, integration) Test harness executes a binary from a fixed scratch path
Statement: integration/run_all.sh and harness/rig.py default WORK to a session-specific /tmp scratch
path and run `risha_mcu_host` from it; on a shared machine anything at that path is executed, and on
another machine the default does not exist.
Reproduce: `grep -n "/tmp/claude" <copy>/integration/run_all.sh <copy>/integration/harness/rig.py`.
Fix: default to a build directory under the user's own cache, created with mode 0700.

## What must be true on the real device (nothing to test here)

- Crest: the camera and microphone power must pass through the crest's mechanical switches, not through
  a load switch any processor can drive; the white LEDs on those rails. Check with a meter and `lsusb`
  (spec week 9 test). With this, the brain cannot capture while the crest shows private.
- Spine: secure boot keys in OTP, BOOTSEL and SWD locked, update only by signed image (S2).
- Keel: the identity chip is a CRC, not authentication; any base can claim to be Glide. Since the base
  carries the motors and cliff sensors anyway it is trusted hardware; say so in the published interface.
- Wi-Fi set-up access point: per-device password on the card as specified; SSH for `owner` should be
  key-only or rate limited (spec currently plans a password).
