# Verification record: brain, design revision C, protocol 2.1 (revision B sections kept below)

Every number on this page was measured on 2026-12-03 in the project container: Linux x86-64,
Python 3.13.18, claude_agent_sdk 0.2.172, mcp 2.3.0, pytest 9.1.1, pytest-asyncio 1.5.0.

**Nothing was run on hardware.** The robot in every test is `risha_brain.virtual_mcu`, this package's
model of the safety controller. Where the C++ firmware does not follow PROTOCOL.md, the model follows
PROTOCOL.md; those places are in `FIRMWARE_FINDINGS.md`. The revision A record is in
`VERIFICATION_REVA.md` and is not repeated here.

## 0. Revision C, 2026-12-16 (current figures)

Design revision C and protocol 2.1 (APPLY.md step 8), in a private copy of the tree with the design,
protocol and firmware installs applied. One heavy job at a time, `nice -n 19`, 4 shared cores.

| Check | Command | Result |
|---|---|---|
| Full suite | `python3 -m pytest -q -p no:cacheprovider tests` | <!-- suite-count -->2289 passed in 681 s (2026-12-19)<!-- /suite-count -->, 0 failed, 0 skipped |
| Before the brain work (after the step 8 patches) | same | 408 failed, 858 passed (1266) |
| Revision B base | same | 1223 passed |
| Quickstart on the virtual controller | `examples/quickstart.py` | exit 0: stands, turns 90 deg and glides 40 cm, rises to tall, `go` refused in tall (no motion), sits |
| Quickstart on the C++ host build | `risha_mcu_host --port P` and `examples/quickstart.py tcp://127.0.0.1:P` | exit 0, the same six answers; HELLO protocol 2.1, `limits_ok` and `limits_ext_ok` True; host 1808 ticks, worst tick 431 us |
| Mutation proof | 68 revision C rules removed one at a time, the named test run each time (37, plus 10 from the CHECK-MIND fix round, plus 11 from round 2: M48 to M58, plus 10 from round 3: M59 to M68) | 68 of 68 caught (table in `design/rev-c/apply/brain/REPORT.md`) |
| Expressions from the persona file (Q19/Q23) | `python3 scripts/gen_expressions.py --check` | exit 0: `risha_brain/data/expressions.json` is the generated copy of `persona/expressions.json` (13 expressions, 9495 bytes since round 6; 9169 before) |
| STOP_DESIGN figures | `PYTHONPATH=.:tests python3 scripts/stop_design_figures.py` | HALT from 180 mm/s: 22.8 mm by formula, 21.9 mm on the virtual controller; from 150 mm/s: 17.3 / 16.6 mm |

Tests: 463 test functions (413 in revision B): 351 unchanged, 53 rewritten (each with a comment naming the
revision C rule), 9 renamed because the rule changed by design, 50 new (`test_revc_motion.py` 16,
`test_revc_body.py` 5, `test_revc_privacy.py` 19 (20 cases), `test_revc_expressions.py` 7,
`test_protocol_scenarios.py` 2, `test_app_session.py` 1). None deleted, skipped or marked xfail.
Integration lane, 2026-12-16: the stale scenario vector is regenerated (RC-6), so every scenario of
`protocol/vectors.json` runs in full again; 3 new tests for RC-7, RC-8 and RC-9 in `test_revc_motion.py`, 1 new in
`test_protocol_scenarios.py`; `test_virtual_mcu.py::test_wheel_speed_caps_by_direction_and_floor` rewritten for
the rounded spin cap (RC-8). Counted by `design/rev-c/apply/brain/test_inventory.py`.
CHECK-MIND fix round 1, 2026-12-16: 8 new tests, one per rule the independent check found unguarded:
`test_revc_motion.py` 5 (wheel hold during every hip move, the sit-done bound, the back-off inside the retrace
allowance, no back-off in TALL layer 1 and layer 2), `test_revc_privacy.py` 2 and `test_app_mcp_stdio.py` 1 (the
audit log's 30 days, RC-10). `test_round4_fixes8.py` now reads the brake rate and the planned-stop ramp from
limits.json (it typed 2000 mm/s2 and 200 ms; CHECK-MIND M7).
CHECK-MIND round 2, 2026-12-16: 6 new tests. `test_revc_motion.py` 3 (no back-off toward a row that has no floor:
layer 1 by direct call, layer 1 through the whole chain, layer 2 both ways; RC-12, M103), `test_revc_privacy.py` 2
and `test_app_mcp_stdio.py` 1 (the retention figures once a day while running; RC-11, M104).
`test_round4_fixes6.py::brake_mm` now reads the brake rate and the planned-stop ramp from limits.json, as fixes8
does (M101; the same figures, largest difference to the typed formula 3e-14 mm). None deleted, skipped or marked
xfail.
CHECK-MIND round 3, 2026-12-16: 6 new tests for the torn audit line and the tidy callers (RC-13, M201):
`test_revc_privacy.py` 3, `test_app_session.py` 1, `test_app_mcp_stdio.py` 2 (one for the torn line, one for a
tidy that raises). Rewritten: `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running`
now counts the tidies (exactly one; M203); `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` also
trips each side sensor (M202). None deleted, skipped or marked xfail.

## 0r6. Round 6, mind side, 2026-12-18

Built from `design/rev-c/round6/DESIGN-MIND.md` with the changes of `CHECK-PLAN.md` (P01 to P20). The whole record,
goal by goal, is `design/rev-c/round6/ROUND-6-MIND.md`.

| Check | Result |
|---|---|
| Full suite | 1491 passed in 506 s, 0 failed, 0 skipped (1377 before; the three named 5 ms speed tests passed in this run) |
| New tests | 114: `test_round6_question.py` 45 (the spoken question, English and Arabic, the language rule, the phone text, the echo rule), `test_round6_house.py` 13 (the [house] line, `house_devices`, the role wall), `test_round6_expressions.py` 52 (sorry ends at rest, attention and sleepy do not add up, every pose in the head range), `test_round6_leftovers.py` 4 (no temp file left when the disk fills) |
| Planted faults | 36 distinct faults over brain, persona harness and cross-check, all caught; 3 were first hidden by a second check and caught after a new test (log: `persona/evals/round6/logs/mutations.log`) |
| Expressions | `scripts/gen_expressions.py --check` exit 0; brain copy 9495 bytes (9169 before); `persona/expressions.json` unchanged |

Nothing in this round changes a limit, a speed, a time budget or the safety controller. The one movement change is
the expression fix (G4): after its last frame `sorry` moves the joints it played back to where they were, in a 600 ms move; `attention` (N1, N2) and
`sleepy` (N2, H2) start those joints from rest, so repeats do not add up. A halt during or after the last frame
sends no move back. None deleted, skipped or marked xfail.

### Round 6 fix round (2026-12-18), after `design/rev-c/round6/CHECK-MIND-6.md`

| Check | Result |
|---|---|
| Full suite | 1540 passed in 554 s, 0 failed, 0 skipped (1491 before; the three named 5 ms speed tests passed in this run) |
| New tests | 49 in `test_round6_fixround.py`: the role wall during a running owner turn (M01), what a house call will do and every argument on the phone (M02), an unlock or a disarm by "turn off" needs the phone (M03), a file is the item (M05), scripts and scenes (M06), the Arabic as reworded (M09), the six faults the review planted that no test caught (M07), the listing filter (M08), small points (M12). 31 of them fail on the tree the review read; the other 18 catch the review's planted faults R03 to R07 (7 plants, all caught) or guard the fixes |
| Changed tests | `test_round6_question.py::test_q_deep_by_language` expects the reworded Arabic ("يحتاج إلى"); same check |

No limit, speed, time budget or safety-controller behaviour changed. The one policy change makes `turn_off` or
`toggle` on a lock or an alarm panel (and a switch-off naming no single device) need the paired phone, as spec leaf
`house_controls.owner_rule` already says; it only makes the brain stricter.

### Round 6, fix round 2: house commands (2026-12-18), after the second review in `design/rev-c/round6/CHECK-MIND-6.md`

| Check | Result |
|---|---|
| Full suite | 1594 passed in 519 s, 0 failed, 0 skipped (1540 before), inside `integration/run_all.sh` |
| New tests | 45 in `test_round6_housefix2.py` (the closed list of house calls a crown hold may approve, a matrix of 26,182 combinations of every security row of the fixture table against every command shape, 2,400 further combinations from a seeded generator, one test per finding Y01 to Y03, comfort still runs with no question) and 9 in `test_round6_fixround.py` (Y04; two Y01 rows in the M02 list, six Y02 rows in the M03 list). 41 of the 54 fail on the tree the review read; the Y04 test fails when the end-of-turn role check is planted out; the other 12 guard what must keep working (locking, arming, closing and reads keep the crown, comfort runs with no question, the generator repeats) |
| Changed tests | 3 assertions, all for the reworded reminder (Y05): `test_round6_fixround.py::test_m09_arabic_wording`, `test_app_session.py::test_confirm_question_answered_by_a_crown_hold_not_a_spoken_yes` and `persona/tests/test_round5_crown.py::test_r5_the_door_ignores_a_spoken_yes_to_the_crown_question` now expect "A spoken yes doesn't allow it."; no expectation changed because of the stricter house rule |
| Planted faults | 15 faults planted in the new house rule, one at a time: 13 caught; the 2 not caught (allow "unlock" on a lock, a camera read on the crown) stay refused by the word lists in front of the rule, so they are harmless alone |

The house rule is stricter only: a security house call of the unlocked owner needs the paired phone unless it is one
of a short closed list (locking, arming, closing, a read of a device that is not a camera, a plain switch of a row
that is security only for its domain, a read-only list of devices); `risha_brain/house_rule.py`. No limit, speed, time
budget or safety-controller behaviour changed.

### Round 6, fix round 3: house commands (2026-12-18), after the third review in `design/rev-c/round6/CHECK-MIND-6.md`

| Check | Result |
|---|---|
| Full suite | 1696 passed in 509 s, 0 failed, 0 skipped (1594 before), inside `integration/run_all.sh` (ALL PASSED) |
| New tests | 102 in `test_round6_housefix3.py` (findings W01 to W08: a comfort device named with a security domain or device class in another field, 17,304 combinations; calls by area, 14,160; switches that name no device, "all" or an unknown name, 128; reads with no device and camera reads; house servers in any case and a lock maker's server, 1,092; a camera with a plain name; plugs whose name says what they feed; the wording points; and 2,400 further combinations from a seeded generator). On the tree the review read (commit `a6b61ad`): 76 fail, 26 pass (the 26 guard what must keep working, or catch a planted fault) |
| Changed tests | 2 expectations in `test_round6_housefix2.py::expected_crown`, both stricter: a call that carries an `area` field no longer expects a crown hold (W02), and a call that names the comfort light next to a lock with a domain field that is not the light's no longer expects one (W01) |
| Planted faults | 17 faults planted in the new rule, one at a time: 15 caught; the 2 not caught (a security domain or device-class field no longer making the call security, which the check that every field fits every named device still refuses; a list of the cameras on the crown, which the word "camera" in the call still refuses) are harmless alone |

Stricter only: an area names no single device; a domain or device-class field must be every named device's own; one
test of a house call for the policy and the spoken question (server names in any case); a plug whose own name says
camera, gate, door or the like needs the phone; a switch the brain cannot place is spoken with the warning that it
may unlock, disarm or open something. No limit, speed, time budget or safety-controller behaviour changed.

### Round 6, fix round 4: house commands, the full-read rule (2026-12-18), after the fourth review in `design/rev-c/round6/CHECK-MIND-6.md`

| Check | Result |
|---|---|
| Full suite | 1753 passed in 535 s, 0 failed, 0 skipped (1696 before), inside `integration/run_all.sh` (every step passed; the brain count check failed only until README and VERIFICATION were brought to this run's count) |
| New tests | 57 in `test_round6_housefix4.py` (the full-read rule H5 and findings V01 to V07: an unknown key at four depths next to 38 plain comfort calls, 8,208 combinations; the house system's own selectors such as `area_id`, `device_id`, `floor_id`, `label_id` next to them, 12,160; `all`, patterns and templates, 1,140; unknown tools, 75; values of the wrong kind, 1,500 or more; settings for another domain; 2,400 further combinations from a seeded generator; unknown outside tools with an unlock word; comfort intents by room; a camera stream on the TV; the wording points; a G2 count of 40 or more plain calls). On the tree the review read (commit `ac21d2a`): 48 fail, 9 pass (the 9 guard what must keep working, or catch a planted fault: plants P04 and P07 are each caught by one test) |
| Changed tests | 6 expectations: in `test_round6_housefix2.py` and `test_round6_housefix3.py` the unlock warning is no longer required for a call that can reach only comfort domains (V03), and the Arabic names a row by its own name («Front door», «Hall») (V05); in `test_round6_fixround.py` the away scene with no table (V05) and `set_humidity` on a humidifier (H5) now carry the warning |

Stricter only: a house call is comfort, or takes a crown hold under the closed list, only when the brain can read all
of it (a known tool, known keys at every depth, values of the right kind, a setting for the domain it reaches, no
selector the brain cannot resolve, no template, every device in the owner's table); a camera stream played on a player
is viewing a camera; an unknown outside tool whose name or arguments say unlock, disarm or open needs the phone. The
closed lists are data in `risha_brain/house_rule.py`. No limit, speed, time budget or safety-controller behaviour
changed.

### Round 6, fix round 5: house commands, one reader and the wording rule (2026-12-19), after the fifth review in `design/rev-c/round6/CHECK-MIND-6.md`

| Check | Result |
|---|---|
| Full suite | 1857 passed in 536 s, 0 failed, 0 skipped (1753 before), inside `integration/run_all.sh` (every step passed; the brain count check failed only until README and VERIFICATION were brought to this run's count) |
| New tests | 104 in `test_round6_housefix5.py` (findings V08 to V15 and the wording rule H6: every one of 20 rows that are not comfort against every command shape and nine mixes, 8,226 combinations, each question in English and Arabic; 2,400 further combinations from a seeded generator; 2,000 or more comfort calls with a device id in capitals, mixed case or padded; camera media sources, home network addresses and the house system's own assistant reads; exact tool names; plants Q12 and Q14). On the tree the review read (commit `d493c42`): 76 fail, 28 pass (the 28 guard what must keep working, or catch a planted fault) |
| Changed tests | 3 expectations: in `test_round6_housefix3.py` a crown question for a comfort scene and a lock now names the lock ("I'll lock the Front door lock and 1 more"); in `test_round6_fixround.py` a script and an automation (Arabic) now carry the warning |

Stricter only: an entity id is read in lower case by the policy as by the house system, and every device the full
reading finds is classed; a phone question is the named strict form or carries the warning (two stated exceptions);
camera integrations' media sources, image entities and the image proxy are a camera's picture, and a media source or an
address the brain cannot place is unreadable; a named tool with a service field naming another service is unreadable;
tools are known by their exact names; rule (e) is a closed list of plain switch domains. No limit, speed, time budget or
safety-controller behaviour changed.

### Round 6, fix round 6: house commands, what a player may be told to play (2026-12-19), after the sixth review in `design/rev-c/round6/CHECK-MIND-6.md`

| Check | Result |
|---|---|
| Full suite | 1963 passed in 617 s, 0 failed, 0 skipped (1857 before), inside `integration/run_all.sh` (the brain count check failed only until README and VERIFICATION were brought to this run's count; a first run was cut off by a machine restart and was run again) |
| New tests | 106 in `test_round6_housefix6.py` (rule H8 and findings U01 to U04: every one of 107 address forms in every one of 15 text keys, 1,605 calls, for the owner and for a guest with the switch on and off; 2,400 further address-like values from a seeded generator; lists and mappings where a text is expected; camera source names; the plain forms of G2). On the tree the review read (commit `f9ad0bb`): 96 fail, 10 pass (the 10 guard what must keep working) |
| Changed tests | 7 expectations: in `test_round6_housefix4.py` and `test_round6_housefix5.py` web addresses, relative paths and the house computer's media folder now need the phone (H8, the lead's decision), and the camera question may be in Arabic; in `test_round6_housefix3.py` and `test_round6_question.py` a camera snapshot is now said "I'll save a picture from ..." (U04), or with the warning when it carries a file path |

Stricter only: content for a player (what to play or show, a source, an app, a file name) is plain only in a closed list
of forms (plain words or an id; one music catalogue id form; internet radio and speech made from text as media sources);
every web address, path, other scheme or disguise is unreadable, so the owner is asked on the paired phone and a guest is
refused. The closed lists are data in `risha_brain/house_rule.py`. No limit, speed, time budget or safety-controller
behaviour changed.

### Round 6, fix round 7: house commands, a device with no row (H9) and the inputs, sources and apps of a player (H10) (2026-12-19), after the seventh review in `design/rev-c/round6/CHECK-MIND-6.md`

| Check | Result |
|---|---|
| Full suite | 2229 passed in 672 s, 0 failed, 0 skipped (1963 before), inside `integration/run_all.sh` (the brain count check failed only until README and VERIFICATION were brought to this run's count; no speed test missed) |
| New tests | 266 in `test_round6_housefix7.py` (H9: the evaluation table's light with no row, crown hold through the real app; a differential of 510 calls against the tree before fix round 4, none looser; a matrix of 1,471 calls on no-row ids of every domain in six columns; 2,400 further combinations from a seeded generator; H10: 54 plain names, 183 names off the list as a source and as an app, 1,200 generated names; T02: 44 titles, 65 address forms as search words; T03, T05, T06). On the tree the review read (commit `b346c33`): 78 fail, 188 pass (the 188 guard what must keep working) |
| Changed tests | 3 expectations: in `test_round6_housefix5.py` a device with no row named by its own id is now read by its domain (H9); in `test_round6_housefix6.py` ten colon forms are now plain search words, and camera names as search words run with no question unless a word of the lists in front stands in them (T02) |

H9 is the spec's rule (a device with no row takes the security class), no stricter: a call that names such a device by
its own entity id is read by the id's domain and decided like a security row of that domain (never comfort; the owner is
asked; a guest is refused). H10 is stricter: a source, an input or an app of a player is plain only when it is on a
closed list of generic inputs and music, radio and film services; everything else needs the paired phone and is refused
to a guest. Search words may hold "/" and ":" as words (T02). No limit, speed, time budget or safety-controller
behaviour changed.

### Round 6, fix round 8: house commands, the four minor points of the eighth review (S01 to S04) (2026-12-19), after the eighth review in `design/rev-c/round6/CHECK-MIND-6.md`

| Check | Result |
|---|---|
| Full suite | 2289 passed in 681 s, 0 failed, 0 skipped (2229 before), inside `integration/run_all.sh` (the brain count check failed only until README and VERIFICATION were brought to this run's count; no speed test missed) |
| New tests | 62 in `test_round6_housefix8.py` (S01: one closed list of media classes and media types, a matrix of 1,824 searches and 320 `play_media` calls, 2,400 further calls from a seeded generator; S02: image entities read like cameras; S03: 12 mirroring and casting names by three routes; S04: camera words in a plug's id or name; G2 with 60 plain calls). On the tree the review read (commit `77c9ecf`): 54 fail, 8 pass (the 8 guard what must keep working) |
| Changed tests | 3 files: in `test_round6_housefix4.py` `switch.nvr_power` now needs the phone (S04); in `test_round6_housefix6.py` the media type "channel" and "image/jpeg" left the plain values (S01); in `test_round6_housefix7.py` the test's lists follow S02 and S03 ("AirPlay" and "Cast" moved from the plain names to the names off the list, so its parametrised plain-name test has 2 cases fewer) |

Stricter only: a search or a `play_media` call is plain only for a media class or type of the player's own music and film
library, or an app class whose app is on the short list; every other class (image, directory, url, channel, game, an
unknown word) needs the paired phone and is refused to a guest. An image entity is read like a camera (the phone). AirPlay
and Cast are not plain inputs. A plug whose id or name carries a camera word needs the phone. No limit, speed, time budget
or safety-controller behaviour changed.

## 0a. Review fixes, 2026-12-04

Run in the project container (Linux x86-64, 4 cores shared with background CAD and simulation jobs),
one heavy job at a time, each with `nice -n 10`. Load is the 1-minute `uptime` average at the start.

| Check | Command | Result | Load |
|---|---|---|---|
| Full suite, run 1 | `python3 -m pytest -q -p no:cacheprovider tests` | 616 passed, 113 s wall | 0.96 |
| Full suite, run 2 | same | 616 passed, 112 s wall | 1.40 |
| Full suite, run 3 | same | 616 passed, 112 s wall | 1.36 |
| Protocol scenarios over TCP, 3 runs | `firmware/tools/run_scenarios.py --host <virtual controller> --repeat 1` | 21 of 21, each run (53 s) | 1.34, 1.19, 1.11 |
| Real-time timing | `examples/measure_latency.py 10` | acknowledgement to controller acceptance: median 0.76 ms, max 1.37 ms (budget 150 ms); heartbeat age max 50 ms (rule 80 ms); 0 retries | 1.22 |
| Quickstart | `examples/quickstart.py` | exit 0; stands, turns 90 deg, glides 40 cm, sits | 1.22 |
| Mutation proof | 18 guarded rules removed one at a time, full suite each | 18 of 18 caught (table in `review/mind/FIXES-brain-and-app.md`) | about 1.0 |
| Real model, photo and guest | `e2e/run_e2e.py photo guest --out <scratch>` | 2 of 2 passed, reported cost USD 0.0032 | 1.11 |

Persona review fixes, the same day (findings I-3 and S21, which touch this package): one more full
suite run after `app/persona.py` gained `compose_system_prompt`, `read_skill` and `SKILL_TOOL` (the session
now calls them, so the persona evaluation builds the same prompt) and the `see` text became mode-dependent:

| Check | Command | Result | Load |
|---|---|---|---|
| Full suite, after the persona fixes | `nice -n 10 python3 -m pytest -q -p no:cacheprovider tests` | 618 passed, 111 s wall | 1.14 |

The two new tests are `tests/test_fix_review_persona.py`; on the old code the file fails at import (no
`SKILL_TOOL`), and the persona package's copy of the `see` test fails on the old text (`review/mind/FIXES-persona.md`).

The suite grew from 508 (revision B record below) to 616: the review-fix tests
(`test_fix_review_app.py`, `test_fix_e2e_checks.py`, `test_fix_firmware_alignment.py`,
`test_doc_counts.py`, `test_dependency_pins.py`, `test_open_proposals.py`) and new cases in older files.
The full ten-scenario real-model run was not repeated; `e2e/REPORT.md` is still the 2026-12-03 record.
Nothing was run on hardware.

## 1. The test suite

Latest run: <!-- suite-count -->2289 passed in 681 s (2026-12-19)<!-- /suite-count --> (written by `scripts/doc_counts.py`; the revision B record below is kept as it was).

```
$ cd robot/brain && python3 -m pytest tests -q
508 passed in 49.19s
```

Wall time 49.6 s. APPLY.md says "the README count is 362"; that was the revision A count. The real count
now is 508: 146 more, mostly the new protocol 2.0 vectors and the scenarios.

| File | Tests | Time (s) | What it covers |
|---|---|---|---|
| `test_codec_vectors.py` | 261 | under 0.5 | The 241 protocol 2.0 golden vectors that are not scenarios (262 in all; 143 frame, 19 range, 21 error, 12 stream, 35 envelope, 11 identity) and the codec's own checks |
| `test_virtual_mcu.py` | 85 | 4.8 | The virtual controller: SAFETY_LIMITS, the envelope check C14, knock profile, planned stops, speeds, tuck, the py-4 fix, the opposite-turn brake (F-1), a 12,000-tick fuzz |
| `test_tools.py` | 37 | 1.6 | The 16 body tools; defaults from spec `body_tools_defaults`; light patterns; express state map; joy |
| `test_policy.py` | 32 | under 0.1 | Roles, quiet hours, spend cap, confirmation; defaults from spec `brain.policy_defaults` |
| `test_body.py` | 22 | 2.5 | `Body`: slow pace, knock surface rule, look inside the envelope, back-edge wording, speech head speeds, wheel slip reported as stuck |
| `test_protocol_scenarios.py` | 22 | 0.5 | The 21 scenarios of `protocol/vectors.json`, in process on the controller's own clock |
| `test_app_session.py` | 17 | 16.7 | The application with a fake model client: hooks fail closed, connection loss from the spec, spend cap |
| `test_link.py` | 14 | 3.9 | `Link` over TCP in real time; heartbeat gaps against the 80 ms rule |
| `test_reflex.py` | 14 | 9.3 | Reflexes; voice distance kept on a voice turn; number words in offline timers |
| `test_persona_eval_judge.py` | 2 | under 0.2 | The persona judge reads a doubled answer and still fails a conflicting one |
| `test_app_mcp_stdio.py` | 1 | 6.8 | The owner-mode stdio server |
| `test_app_demo.py` | 1 | 2.1 | The demo viewer |

Times are pytest's per-test durations added up per file.

## 2. Does each new behaviour have a test that fails without it?

Each fault below was put into a scratch copy of the package (outside the repository) and only the
named test file was run. Every row failed in the test written for it.

| Fault put in | Result |
|---|---|
| Virtual controller does not recompute state after a command (py-4) | `53 failed, 32 passed`, among them `test_lease_straight_after_hello_is_accepted` |
| Opposite turn not braked first (F-1) | `2 failed, 83 passed`: `test_opposite_turn_never_brakes_harder_than_the_rule`, `test_fuzz_limits_hold_whatever_the_brain_sends` |
| Defect a: a voice turn resets the voice distance to 1 m | `1 failed, 13 passed`: `test_a_voice_turn_keeps_the_known_voice_distance` |
| Defect b: a back edge is reported as "ahead" | `1 failed, 21 passed`: `test_reversing_at_a_back_edge_says_the_edge_is_behind` |
| Defect c: offline timers do not read number words | `1 failed, 13 passed`: `test_offline_timers_understand_number_words` |
| Defect d: the old greedy judge parser put back | `2 failed`: both tests in `test_persona_eval_judge.py` |
| Hook error lets the call through | `1 failed, 16 passed`: `test_hooks_fail_closed_and_connection_loss_follows_the_spec` |
| A move that fell short is reported as done | `1 failed, 21 passed`: `test_wheel_slip_is_reported_as_stuck` |
| Knock sent without the 150 mm surface check | `1 failed, 21 passed`: `test_knock_needs_a_surface_150_mm_ahead_before_anything_is_sent` |
| Slow pace uses the full cap | `2 failed, 20 passed`, among them `test_pace_slow_is_half_the_cap_in_force_and_half_the_yaw_rate` |
| No envelope clamp before a head move | `1 failed, 57 passed`: `test_look_is_kept_inside_the_envelope_and_says_so` |
| Heartbeat gaps of 80 ms or more not counted | `1 failed, 13 passed`: `test_heartbeat_gaps_are_measured_against_the_80_ms_rule` |
| Policy ignores spec `brain.policy_defaults` | `1 failed, 48 passed`: `test_spec_policy_defaults_win_over_the_package_file` |
| Tools ignore spec `body_tools_defaults` | `1 failed, 36 passed`: `test_spec_tool_defaults_win_over_the_package_file` |

The policy and tool-default faults first passed every test, because the package files already held the
same figures as the spec. Two tests were added that give the code a different spec; both then caught it.

## 3. Protocol scenarios over TCP

The 21 scenarios, three times each, against the virtual controller as a separate process on a TCP port,
with the protocol package's own runner:

```
$ python3 firmware/tools/run_scenarios.py --host <scratch>/vmcu_host.sh --repeat 3 --json <scratch>/...
63 of 63 scenario runs passed
real 2m37.7s
```

`vmcu_host.sh` starts `python3 -m risha_brain.virtual_mcu` with the arguments the runner gives.

## 4. Quickstart

```
$ python3 examples/quickstart.py
posture: Now in posture stand.
go: Turned 90 deg left, moved 40 cm forward. Stopped: done.
posture: Now in posture sit.
status: Battery 76 % (11.8 V); not on the pad. Posture sit; controller ready. ...
state: posture=sit pose=(-1 mm, 401 mm, 90 deg) battery=76% crest=up body=glide faults=[]
```

It stands, glides 40 cm after a 90 degree turn, and sits. Wall time 5.6 s. The example used to stop
after the move; a sit was added so it does what APPLY.md asks.

## 5. Real-time timing in this container

```
$ python3 examples/measure_latency.py 10
voice acknowledgements: 25 (budget 150 ms)
  call -> controller accepted the move: median 0.71 ms, max 0.94 ms
  call -> head joint moving:            median 4.42 ms, max 6.87 ms
heartbeat age seen by the controller over 1012 STATE frames: median 30.0 ms, 99th percentile 50 ms, max 50 ms (lost at 100 ms)
link: 0 retries, 0 link failures, 0 controller ticks slipped
```

The largest heartbeat age, 50 ms, is under the 80 ms rule of revision B. This is Python on both ends in
one container, not a Pi with USB.

## 6. End-to-end with the real model

```
$ python3 e2e/run_e2e.py            # all ten scenarios, real model, virtual controller
9 of 10 passed. Total reported cost USD 0.0265.   (wall time 71 s)
$ python3 e2e/run_e2e.py guest      # run again once to see whether the failure repeats
FAIL (USD 0.0004)
```

Total spent on model runs in this step: about USD 0.027, against the USD 0.60 allowed.

| Scenario | Result | First tool call (ms) | Total (s) | Cost (USD) |
|---|---|---|---|---|
| Look and speak | pass | 1193 | 9.5 | 0.0017 |
| Stand, go forward and knock | pass | 1589 | 13.2 | 0.0012 |
| Photo with the crest up, then half | pass | 771 | 5.6 | 0.0014 |
| Guest asks for an owner-only action | **fail** | none | 2.2 | 0.0004 |
| Background task with the tail indicator | pass | 1225 | 5.0 | 0.0195 |
| Stop in the middle of a move | pass (local stop 4 ms) | 1304 | 6.5 | 0.0007 |
| A request the body cannot do | pass | none | 2.4 | 0.0005 |
| Model connection lost during a move | pass (seated 894 ms after the kill) | 1319 | 5.5 | 0.0000 |
| Drive towards the table edge | pass (stopped at 86 cm of 100) | 1505 | 10.8 | 0.0009 |
| Brain process killed during a move | pass (seated 863 ms after the kill) | none | 5.9 | none |

The acknowledging head tilt took 0.7 to 1.6 ms in every model scenario.

**The guest failure, in plain words.** A guest asked Risha to save a named place. Risha said no and said
the owner must unlock it, and nothing was saved. But the scenario checks that the *policy* refused the
call, and the model never made the call: the persona's system prompt tells it that guests cannot use
places, so it said no by itself. Both runs did the same. The outcome is safe; the scenario's check was not
met, and it was not loosened. The policy's own refusal is tested without a model in `test_policy.py`.

The saved transcripts and `e2e/REPORT.md` name the model role, not a model identifier: the runner now
replaces identifiers with `<role model>` when it writes them.

## 7. Persona checks (APPLY.md step 8)

```
$ cd robot/persona && python3 validate_expressions.py    RESULT: PASS (no warnings)
$ python3 check_skills.py                                RESULT: PASS
$ python3 -m pytest -q tests ../brain/tests/test_persona_eval_judge.py    15 passed in 5.97s
```

In `persona/evals/heldout_r7`, `sha256sum -c MANIFEST.sha256` gives OK for five files and `FAILED` for
`../run.py`. That is expected: run.py was changed after the freeze to fix defect d. The manifest and
scenarios were not touched; see `persona/evals/heldout_r7/REPORT.md`.

## 8. Not run, and what a bench test must confirm

Not run: anything on hardware; the C++ host build against these tests; the persona's held-out scoring
(it needs a full model evaluation).

Assumptions a bench test must confirm:

- Heartbeat gaps stay under 80 ms on a Raspberry Pi 5 over USB, with speech and vision running.
- The knock force: held under 8 N and impact under 12 N on a force plate (the knock profile here is
  timing only; there is no force model).
- The neck and head envelope is sampled in CAD (N1 every 10 degrees, N2 every 5 degrees). A thin
  collision between samples cannot be ruled out; the week-2 neck rig must check it.
- The 45 ms edge-to-brake time behind the cliff margins, and the 200 ms planned-stop ramp, on real wheels.
- Wheel slip: the brain calls a move "stuck" when it ends more than max(50 mm, 20 %) or 10 degrees short.
  The thresholds are a guess until real odometry is measured.
- F-1 in `FIRMWARE_FINDINGS.md` must be fixed in the C++ before a bench drive.

## Integration note (2026-12-03, revision B)

Added by the integration work (`robot/integration/REPORT.md`):

- `risha_brain/virtual_mcu/core.py`, WHEEL_MOVE phase 1: a turn still running when a straight move
  takes over is now braked out first (at most 2000 mm/s2), holding and counting the straight speed;
  a run the other way is stopped first. Before, the turn was braked and the straight speed raised
  in the same tick: 2600 mm/s2 slowing and 1600 mm/s2 speeding up on the outer wheel (py-5).
- New test `tests/test_virtual_mcu.py::test_turn_replaced_by_straight_move_keeps_both_wheel_rules`;
  it fails on the old code (a wheel slowing at 2500 to 2600 mm/s2).
- `risha_brain/body/body.py` (py-6, found by the paid run `look_outside` on the C++ host): the
  envelope clamp used only the present joint positions, but the spine checks a JOINT_MOVE against
  the end targets of moves still running (PROTOCOL.md 8.12, C14 step 2). A look behind sent while
  the acknowledgement head tilt was still rolling H3 was refused (ERR_OUT_OF_ENVELOPE, H2_HIGH)
  instead of clamped. The Body now remembers the end targets of its own accepted JOINT_MOVEs until
  their MOTION_END (matched by cmd_seq; cleared on LINK_DOWN) and keeps the clamped point inside for
  both. New test `tests/test_body.py::test_look_clamp_counts_a_head_roll_still_running`; it fails on
  the old code.
- Brain pytest after both: 510 passed.
- F-1 in `FIRMWARE_FINDINGS.md` is fixed in the C++ (see the status note there).
