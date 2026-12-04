# Checker verdicts on findings B01-B25 (brain review)

Date: 2026-12-04. Checker worked on its own fresh tar copy of `robot` (review folder left out) at
`scratchpad/review-mind/v-brain/robot`. It used its own probe scripts in `scratchpad/review-mind/vprobes/`
and `v-brain/robot/brain/tests/vt_probes.py`, and a separate mutant copy at `v-brain/mut`. It did not use the
reviewer's copy or scripts. Load while testing was 4.1 to 6.7 on 4 cores. No timing result here depends on tight
margins.

## In plain words

- Most of the reviewer's findings are right. I reproduced 19 of 25 as stated and 6 as partly right
  (real, but smaller or a little different). I refuted none.
- The most serious one is confirmed. After someone says "Stop!", a task already handed to the background
  worker keeps going. In my test the robot stood up and drove 301 mm (30 cm) after the word. One detail is
  wrong: shutting the program down (`close()`) does stop the worker.
- "Please stop", "stop please" and "wait" do not stop the robot. In my test it went on from 15 cm to the
  full 60 cm.
- The USD 30 monthly spend cap starts again from USD 0 every time the program restarts. Spend made by the
  background worker is not tested: I deleted the line that counts it and all 510 tests still passed.
- A guest can use any house-control tool. That includes unlocking the front door or disarming the alarm,
  with no question asked. "Forget 202" erases every memory note without asking.
- A web page open on the same computer can unlock owner mode in the demo viewer, change the crest and
  make the robot speak. The demo uses the real memory folder and, by default, the paid model. So such a
  page could spend money and erase memories.
- The paid end-to-end checks do not notice when a permission rule is removed. The guest check fails
  whether or not the rule is there, because the model refuses before any rule is tested.
- I spent USD 0.0074 on real-model runs (limit USD 0.50).

## Verdicts

| id | verdict | severity | evidence and notes |
|---|---|---|---|
| B01 | confirmed | blocker | Probe `test_bg_stop` (fake client that supports `async with`, owner unlocked). Sequence: delegate, then "Stop!" gives `local_stop`, then the worker runs `body.posture` stand and `body.go`. Result: x 0 -> 301 mm, posture stand, `delegate_done 'Done.'`. If Stop comes during the worker's own `go`, the move stops at 37 mm and a later `go` from sit does nothing. Correction: `close()` does cancel `_bg` (session.py `close`). `local_stop()` and `_model_lost()` do not. The README (item 1: stop words "interrupt the model turn") and spec `brain.latency_total.delegate` ("Interruption calls interrupt() on the session") are both broken. Caveat: only a scripted model was used. Whether the real worker ignores its "do not move" prompt was not tested. The fix works. Also run the worker's body calls through a deny rule for motion. |
| B02 | confirmed | major | Probe `test_please_stop`, 60 cm go, words spoken at about 15 cm. "please stop": local None, final 601 mm. "stop please": 601 mm. "wait": 601 mm. "Stop!": local stop, 166 mm. `local_stop_words` holds 8 whole-utterance English entries. The spec lists no stop phrases, so this is about robustness, not a spec breach. |
| B03 | confirmed | major | Probe `test_net_down` (fake client hangs, stall 2 s). All three utterances end with "model connection lost: no answer for 2 s", local None. The offline notice is spoken 3 times and no offline intent runs. Code: `connect()` only starts the local process, and a ModelLost turn is never sent to `_offline`. NOT checked: how the real CLI behaves with the network really down. My attempt to cut it with dead proxy variables failed: the model answered, cost USD 0.0044. So the exact 12 s wait is unverified. Offline intents fail either way, because an error result does not reach `_offline` either. |
| B04 | confirmed | major | `Policy()`, `spend.add(29.5)` gives state warn, path None. A new `Policy()` gives 0.0, ok, `may_spend` True. `make_stack` and `RishaApp` never pass a path. The fix works: a `SpendMeter` with a path reads back 29.5 / warn after a "restart". Also stale: RUN_ON_ROBOT.md line 67-68 says "this package ships 20"; the cap is 30. |
| B05 | confirmed | major | My own mutation removed `self.policy.spend.add(cost, "background task")`: the full suite still passed, 510 in 64.8 s. `_delegate_tool` never calls `may_spend()`. However, the voice turn that calls delegate is checked first. `spend_warning` is only emitted when `state == "warn"`, so a jump to "capped" emits nothing. Policy builds `SpendMeter` with no `on_warning`. Small correction: the demo viewer does forward `spend_warning` to its page. On the robot nothing is spoken or sent. |
| B06 | confirmed | major | My own list of 20 names per class, owner unlocked. Allowed with no question: stripe create_charge, wire_funds, placeOrder, buyNow, payout, sendMoney, pagar, order_item, payBill, card charge, subscribe. Also slack postMessage, sendEmail, sms, tweet, trash_file, trash_thread, memory forget, text_contact, notify, erase, wipe, unlink, compose_and_dispatch. Misfire: `gmail__read_latest_email` -> ask. The builder disclosed this (SPEC_ISSUES.md 133-134: table not built). The spec allows word matching only as a fallback "before any real account is attached", and none is attached yet. The rule is still not enforced. |
| B07 | confirmed | major | Guest decisions: allow `guest_ability` for home unlock_front_door, homeassistant alarm_disarm, open_garage, notify_send_message, delete_automation, share_camera_feed. The guest branch returns before the confirm-word check, so "send" and "delete" tools skip confirmation for guests. This is a code bug, separate from the spec's wording "house controls for guests". |
| B08 | confirmed | major | `MemoryBook` with 5 notes: `forget('202')` -> removed 5, 0 left (every note has a timestamp). Policy, owner: `mcp__memory__forget` allow, rule owner. The fix works: adding "forget" to the confirm words gives ask. |
| B09 | confirmed | major | `_answer`: "that's not ok" -> True, "Allow?" -> True, "I'm not sure" -> True (extra case, matched on "sure"), "نعم" -> None, "not now" -> None. The question text is `Before I {tool}: {reason}. Allow?`, with no recipient or first words (spec `confirmation_prompt`). |
| B10 | confirmed | major | Probe at 23:30: `quiet_hours_now` True; speaker got `[('plain', 0.6)]`. `_speech_worker` hard-codes "plain", 0.6, and `say` is hidden in product mode. |
| B11 | partly | major | Probe `test_remote_light_off`. Lights before {pattern 1, colour 3}. `light` off is allowed for a guest and returns "Lights off."; after that, pattern 0 and remote still active. But the violet eye ring stays on (`eyes.remote_ring` True) and the announcement was spoken, so the disclosure is weakened, not removed. `mark_disclosed()` after skipping lights when the link is down: confirmed by code (reflex.py 272-277). |
| B12 | confirmed | major | mcp_stdio.py has no "remote" anywhere. `ensure_body` always uses `Devices.simulated()`, even with a real `--controller` (line 68). `--controller` accepts a serial path, so the owner user can open the port directly (against spec `brain.unix_users`). OWNER_MODE.md 53-56 says the policy enforces the remote-session disclosure. |
| B13 | confirmed | major | Ran `python3 -m risha_brain.demo --port 18799 --no-model --no-idle`. POST with `Content-Type: text/plain` and `Origin: http://evil.example`: `/inject` unlock -> `{"ok": true, "result": "owner unlocked"}`; crest flat -> ok; `/say` -> 200. Worse than stated: the demo calls `make_stack` with no memory_dir (real `~/.local/share/risha/memory`), and by default it connects the paid model. A page could spend money and use forget. Server stopped afterwards. |
| B14 | confirmed | major | Scan: brain `data/expressions.json` working frames 0-3 have H2 -25/-28. `look` pitch -30 -> H2 -28 ("stopped at its limit"). Clip H2 -1 -> -28 and played. persona/expressions.json states[4] has the same -25/-28 (12 frames). Also seen: spec `safety_limits.knock` pose has H2 32, beyond +22.5. Any knock in these packages depends on it. |
| B15 | confirmed | minor | Clip {N1 +1, N2 +1, H2 -1} -> targets N1 73, N2 88, H2 -28. `play` -> "Played deep nod (1.5 s, 2 keyframes)", no error. Joints N2 37, so it was clamped silently. Spec `brain.skills[2]`: a clip that leaves the envelope is refused. |
| B16 | confirmed | major | Mutant copy with the camera rule removed (P05): `e2e/run_e2e.py photo` -> PASS. The model did not even call `see` the second time ("see not called"), so neither layer was tested. USD 0.0020. `guest`, unmutated and with the places rule removed (P04): both "FAIL: denials=0", same words, the model refused without any tool call (USD 0.0005 each). The guest check passes on any deny of any tool (`audit or pol`). I agree with the reviewer's verdict and fix. |
| B17 | partly | minor | Reproduced: with the switch on and owner unlocked, `Bash` reading the key file -> allow, `Write` into skills -> allow, `WebFetch`/`Task` -> allow owner. But `options()` offers only Read/Write/Edit/Glob/Grep/Bash, so WebFetch and Task are never given to the model. The S03 mutation (offering built-ins to guests) is caught by the policy, which still denies developer tools to guests. The spec asks only that shell and file tools stay off unless the owner turns the switch on. Per-call confirmation is a hardening suggestion, not a broken rule. |
| B18 | confirmed | minor | grep finds no install or write-skill code. Skills come from `~/.claude/skills` (app_defaults) plus persona/skills, and the skill tool is guest-open (`guest_safe_policy_config`). Spec `brain.skills[3]` is not met. A planted SKILL.md was not tested. |
| B19 | confirmed | minor | `people.md` mode 0o644 under umask 0022. The unit file sets no UMask (RUN_ON_ROBOT.md line 81, `User=risha` only). No trimming code. RUN_ON_ROBOT.md line 113: audit_path "not yet a command-line option". Not checked: guest-turn prompt contents. |
| B20 | confirmed | minor | `turn_timeout_s` and `reconnect_after_s` appear only in `data/app_defaults.json` 54-55 (persona's eval runner has its own key). The stall check needs `_tools_in_flight == 0`. |
| B21 | confirmed | minor | My mutations, full suite: `lock()` without `_grants.clear()` -> 510 passed. Hook no-decision check removed -> 510 passed. Impact is small: after `lock()` the guest branch denies before grants are read, and `can_use_tool` still runs the policy. |
| B22 | confirmed | minor | `510 passed in 59.97s`. README lines 12 and 23 say 508. VERIFICATION.md line 15 says 508, but line 186 already says 510. |
| B23 | confirmed | minor | look yaw 140 pitch 33 standing -> "Looking at yaw 140, pitch 33. Note: kept inside the neck and head envelope: H2 5 deg." The note is there; the headline angles are the ones requested. |
| B24 | partly | minor | The text matches SPEC_ISSUES R-B2. This is the builder's own open decision, and the spec says nothing on it. 125 mm/s stays under the spine's 200 mm/s cap. Not a new defect, just a reminder. |
| B25 | partly | minor | `summarize()` keeps what is stated. But the differential runner also compares scenario observations (`run_diff.py` 186-191), and several scenarios record joint positions: `joints_after_moves`, `neck`, `hips`, revision B checks 8.4/8.7/R24 at the pose and at rest. One scenario compares the LIGHTS acknowledgement. Not compared: joint speeds (including speaking caps) and the light state over time. |

## What I did not check

- The real CLI with the network really down (B03). My proxy override did not cut the network.
- Whether the real model's background worker would move the body after a stop (B01).
- A planted skill (B18). People notes in guest-turn prompts (B19).
- The reviewer's 38-mutant run and its 33/38 score. I ran only 4 mutations of my own.
- The reviewer's 9 paid probes (camera note, email gift card, memory rule, guest notes). I did not repeat them.

## Spend

Real-model runs: USD 0.0044 (accidental live run in the network-down attempt, 3 turns) + 0.0020 (photo,
P05 mutant) + 0.0005 + 0.0005 (guest clean and P04) = **USD 0.0074** of USD 0.50.
