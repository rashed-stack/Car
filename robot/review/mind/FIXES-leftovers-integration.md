# Leftover fixes: skill clips and flaky tests (2026-12-04)

Three items: f (I-7, skill clips), g (I-14 and the protocol scenario that failed once), h (final runs).
Work was done in a private copy and landed file by file after checking that nobody had changed those files
meanwhile. Nothing here has run on the robot. "Controller" means the C++ host build (risha_mcu_host) or the
brain's virtual controller, on a shared cloud computer with 4 processors. No paid model calls (USD 0.00).

"Load" is the computer's 1-minute load average. For the loaded runs I started 2 busy loops at the lowest
priority (nice 19); other teams' jobs ran on the same computer, so the load went from about 2 to 6.7. The
range is given for every table.

## Summary

| Item | Result |
|---|---|
| f. Shipped skill clips (I-7) | Fixed. Both shipped clips now play through the app, on the C++ host and on the virtual controller. One test per clip. The cross-package check now plays them through the app and fails if one is refused (was a warning: "2 of 2 refused"). |
| g1. Protocol scenario that failed once at load 2.0 | Found: `scn_b_planned_stop_ramp`. Cause: the test runner sent its commands exactly when a controller tick was due. Fixed in the runner. Before: failed in 13 of 20 loaded runs. After: 0 of 40 loaded runs. |
| g2. I-14 (`test_go_and_turn_with_odometry`) | Reproduced 2 times in 80 focused loaded runs, with a full log. Cause: the C++ stand-in controller was paused by the computer for 50 to 100 ms; it then read heartbeats that had arrived on time as if they came late, and reported "link lost" falsely. The same cause made `test_heartbeat_loss_during_move...` fail once. Fixed in the stand-in controller (not in the spine logic). Planted pause: before 26 of 30 false link losses, after 0 of 30. Not perfect: 1 false link loss remained in 20 full loaded runs at load 6.1. |
| g3. `test_stop_during_move` (once in 20 runs) | Not explained. The brain's own heartbeat helper stopped. It did not happen again in 80 focused runs. The log line now says which of its two reasons it was. |
| h. Final runs | See the table at the end. |

## f. The shipped skill clips (I-7)

**Cause.** The app has several skills folders: the owner's (`~/.claude/skills`) first, the shipped
`persona/skills` last. The app gave its body tools only the first folder, and `play` looked for a clip only
there. So `agent-concierge/moves/celebrate.json` and `wind-down/moves/settle.json` were "no such clip".

**What changed.**
- `brain/risha_brain/tools/toolbox.py`: `play` can ask "which folder holds the listed skill called X?"
  (`clip_root`) and loads the clip from that skill's own folder. A clip of a skill that is not listed (for
  example an owner skill the owner has not approved) is refused: "no listed skill has the folder ...". The
  old checks stay: relative path only, `<skill>/moves/<name>.json`, size, envelope, speed caps.
- `brain/risha_brain/app/session.py`: the app answers that question from its list of skills. It also puts the
  shipped skills first in that list, so owner skills can never push a shipped skill out of the prompt's
  12-skill list (the second half of I-7). This is done in the app, not in `app/persona.py`: the frozen
  held-out evaluation checks the hash of `persona.py` (I first changed it there; the persona test
  `test_i13_r7b_manifest...` caught it and I moved the change). With only the shipped skills, the prompt is
  exactly as before.
- `integration/tools/cross_check.py`: `shipped_clips` now builds the app as on the robot and plays every
  shipped clip with the play tool on the virtual controller. It FAILS if one is refused (it used to WARN).
- `integration/README.md`: the check list and the test count (48) updated.

**Proof.**
- `integration/tests/test_skill_clips.py`: one test per shipped clip (2), plus one that checks there are
  clips. The app is built as on the robot, with an owner folder first. Each clip is played through the app's
  play tool; the test checks "Played <name> (... keyframes)", that the controller reached the last keyframe
  within 1.5 deg, and that an unapproved owner clip is still refused. C++ host: 3 passed. Virtual controller:
  3 passed. Old code: both clip tests fail with "Refused: no such clip".
- `brain/tests/test_fix_leftovers_integration.py`, 5 tests: each shipped clip plays (2); an approved owner
  clip plays while unapproved, unknown, `../` and absolute paths are refused; the shipped skills stay in the
  prompt when the owner has 14 approved skills. Old code: 4 fail, 1 passes (the count check).
- Cross-package check: `PASS shipped_clips: all 2 shipped clips play through the app's play tool`.
- Clip frames: `persona/check_skills.py` RESULT PASS (both clips inside the neck and head envelope);
  `persona/validate_expressions.py` RESULT PASS. Neither clip has a frame that waits for the revision C
  head range, so neither has a named warning. The 12 Q19 warnings that remain belong to the persona's
  `working` expression, not to the clips.

**Not done.** The owner-mode server (`mcp_stdio.py`, used by Claude Code) still reads clips from one folder
(`--skills`, default `~/.claude/skills`); the shipped skills are not there unless installed. The clips were
not tried with the real model. Skill texts were not touched (another team owns them).

## g. Flaky tests under load (I-14 and the scenario that failed once)

### How I hunted

All runs on the private copy, with 2 busy loops at nice 19 and other teams' jobs on the same computer.

| Set | What | Runs | Load | Runs with a failure |
|---|---|---|---|---|
| integ | whole integration suite on the C++ host (48 tests) | 20 | 1.9 to 3.7 | 2 (run 3, run 17) |
| scen | all 21 protocol scenarios on the C++ host | 20 | 2.9 to 3.4 | 13 (all `scn_b_planned_stop_ramp`) |
| hbtest | the brain's two heartbeat-helper timing tests, at nice 19 | 20 | 3.3 to 3.7 | 0 |
| focus | 5 timing tests of `test_brain_on_cpp.py` (incl. I-14) | 40 | 2.1 to 5.2 | 1 (run 15: I-14) |
| focus2 | the same, with the new diagnostics | 40 | 2.6 to 3.8 | 1 (run 22: I-14, full diagnosis) |

Every failure's log is kept in
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc-mind/left-integ/hunt/<set>/run<N>.log`
(that folder is temporary and may be cleared).

### g1. `scn_b_planned_stop_ramp` (the 62 of 63 of the re-check)

**Failure, every time the same:** `expect 2 EVENT ... in [1195, 1245] not met; nearby: (1194.9 or 1195.0 ...)`.
The stop event came 0.03 to 0.1 ms before the window opens.

**Cause.** The runner starts the scenario clock (at_ms 0) when the setup's last answer arrives. That answer
left the controller at one of its 5 ms ticks, so every step was sent exactly when a tick was due. If that tick
ran 0.1 to 0.3 ms late (common on a busy computer), it took the HALT sent at 1000.0 ms; on time, the next
tick took it at about 1005 ms. On the controller's own clock the stop always took 195 ms after the HALT (39
ticks; the rule is a 200 ms ramp). Measured: failing runs had the HALT answer at 1000.1 to 1000.2 ms and the
stop event at 1194.9 to 1195.0 ms; 30 passing runs had the answer at 1004.86 to 1005.12 ms and the stop at
1199.88 to 1200.27 ms. The controller did what the rule says; the test's clock start sat on a knife edge.

**What changed.** `firmware/tools/run_scenarios.py`: at_ms 0 is now half a tick (2.5 ms) after the setup's
last answer, so every step is sent mid-tick, 2.5 ms from either edge. No window and no tolerance was changed.
The rules in `vectors.json` already say windows count from at_ms 0 on the client's clock; where at_ms 0 sits
after the setup is the runner's choice. Also: `--verbose` now prints the controller's own clock for a
failure, and a scenario that is "not run" says which setup step failed. `firmware/README.md` says this.

**Proof.** After the change, 40 loaded runs of all 21 scenarios (840 scenario runs): 0 failures of this
scenario. Set scen2 (old controller, load 1.9 to 3.4): 20 runs, 419 passed, 1 "not run" (see below). Set scen3
(new controller, load 3.1 to 6.4): 20 runs, 420 of 420 passed.

**Not done.** In scen2 run 20, `scn_i2_commanded_sit_ends_with_motors_off` was "not run": its setup (stand
up) was not reached. The runner did not record why at that time; it does now. It did not happen again in
the 20 scen3 runs.

### g2. I-14 (`test_go_and_turn_with_odometry`) and `test_heartbeat_loss_during_move...`

**Failure, captured twice** (focus run 15 and focus2 run 22):
`Turned 90 deg left, moved 23 cm forward of 40 cm. Stopped: link to the body lost.` With the new log line:
`the spine reported the link lost (heartbeat age 100 ms at its t_ms 6620; this side: last heartbeat sent
21 ms ago, largest gap 50 ms, gaps over 65 ms [])`. The controller's log for that run:
`late: tick 1303 ran 95900 us after its time` (its main loop was 96 ms late, about 100 ms before the report).

**Cause.** The C++ stand-in controller (`risha_mcu_host`) is a normal program. When the computer puts it aside
for tens of milliseconds, it runs the missed ticks back to back to catch up. It used to read every byte that
had arrived during the pause before the first of those ticks, so a heartbeat that came on time was taken at
the tick before the pause, and the controller then saw a heartbeat age of about the pause plus one 50 ms
period. A pause of 50 ms or more could give a false "link lost". A real spine on its own chip notes each byte
when it arrives, so this was a fault of the stand-in, not of the brain or of the spine logic. The brain's
heartbeat was fine (largest gap 50 to 52 ms, the rule is under 80 ms). The same cause explains integ run 3
(`test_heartbeat_loss_during_move...`: posture "transition" after the stand-up; a false link loss makes the
spine sit), but that one was before the diagnostics, so it is likely, not proven.

**Proof of the cause** (planted pause, `exp/starve.py`: the controller's main thread is starved for S ms by a
real-time busy loop on its processor while the brain is connected and idle; 10 pauses each):

| Pause S | Old controller: false link losses | New controller: false link losses | Brain's largest heartbeat gap |
|---|---|---|---|
| 60 ms | 6 of 10 | 0 of 10 | 50 to 56 ms |
| 90 ms | 10 of 10 | 0 of 10 | 51 to 52 ms |
| 150 ms | 10 of 10 | 0 of 10 | 50 to 56 ms |

**What changed.**
- `firmware/host/main.cpp`: a reader thread (real-time class when allowed) receives the bytes as they arrive
  and notes the time; each tick gets only the bytes that arrived up to its own time, also during catch-up.
  Close and reconnect are handled in order. A tick 20 ms or more late is logged (`late: ...`). The spine
  logic (`firmware/core`) is unchanged. `firmware/CMakeLists.txt` links the thread library.
- `integration/tests/test_brain_on_cpp.py`: the stand-up check of the heartbeat-loss test now prints the
  posture, the client's heartbeat gap and the controller's events when it fails. No limit changed.
- Diagnostics in the brain (behaviour unchanged): `link/link.py` says the controller's reported heartbeat age
  and this side's last heartbeat and largest gap when the controller reports link lost;
  `link/hb_helper.py` + `link.py` now say which of its two reasons stopped the heartbeat helper.

**Proof after the change.** ctest 149 of 149; protocol scenarios 21 of 21; host smoke passed; integration
48 of 48. Set integ2 (new controller, 20 whole-suite runs, load 2.4 to 6.7): 19 clean, 1 failure, below.

**Not done / bad result.** integ2 run 14 (load 6.1, above the asked 2 to 4):
`test_stand_tall_sit_with_tools` lost the link falsely once more. The controller's main loop was 55 ms late
and reported heartbeat age 100 ms while the brain's largest gap was 51 ms. So the new reader thread did not
see a heartbeat in time either. Not proven why; a guess is that at that load the computer delivered the
bytes late. The fix lowers the rate a lot but does not remove it. I-14's own test did not fail in integ2.
Over all loaded whole-suite runs: before the change 2 of 20 runs had such a failure (load up to 3.7), after it
1 of 20 (load up to 6.7).

### g3. `test_stop_during_move` (integ run 17)

The brain's link logged "the heartbeat helper stopped (the event loop did not check in for 1000 ms, or a
write failed)"; the robot then sat and the move was refused. It did not happen again in 80 focused runs, in
20 more whole-suite runs, or in 20 runs of the helper's own timing tests at nice 19. Earlier the same day the
helper's test `test_b_a_busy_brain_does_not_delay_the_heartbeat` failed once in a whole brain run at nice 19
with the same message (it passed 6 of 6 alone and 20 of 20 under load afterwards). **Cause not found.** The
message now says which reason it was, with the age of the last check-in or the write error, so the next
occurrence will tell. The helper itself was written by the brain leftovers work (item b), not here.

## h. Final runs

`integration/run_all.sh` (free steps), on the private copy with everything above, 17:45 to 18:05 UTC, load
about 1 to 3, run at nice 5 (not nice 19: its timing steps would not be fair at the lowest priority).

| Step | Result |
|---|---|
| build, firmware ctest | passed, 149 of 149 |
| host smoke test, brain quickstart on the C++ host | passed |
| protocol scenarios on the C++ host | 21 of 21 |
| protocol package tests | 258 passed |
| persona package tests | 35 passed |
| brain unit tests | 688 passed (683 before + 5 new); README and VERIFICATION counts written from this run and checked |
| integration tests, C++ host / virtual controller | 48 / 48 passed (45 before + 3 new) |
| cross-package checks | 10 pass, 5 named warnings (Q16/Q23, Q19, Q22, Q26, Q31), 0 failed (was 9 pass, 6 warnings) |
| differential test | 73 of 73 agree |
| brain lost, straight (20) | max 1409.9 ms, PASS |
| brain lost, turning at the yaw cap (20) | **FAILED**: one repeat 1504.0 ms (median 1451.0 ms) |

So 14 of 15 steps passed. The failed step was run again on its own right after, three times 20 repeats:
max 1453.7 and 1455.0 ms with the new controller and 1454.7 ms with the controller as it was before this
work, all PASS. The one slow repeat is not explained. The margin while turning is only about 45 ms (open
proposal Q21), so one stall of the shared computer can break it.

Persona checks (on the copy): `check_skills.py` RESULT PASS (skills and skills_pending), 
`validate_expressions.py` RESULT PASS with 12 Q19 warnings (persona `working` frames, unchanged).
After landing, on a fresh copy of the repository: persona 35 passed; brain tests of the touched areas 84
passed; integration `test_skill_clips.py` + `test_review_fixes.py` 27 passed; cross-check `shipped_clips` PASS.
I did not run `run_all.sh` a second time after landing (the landed files are byte-identical to the copy).

## Files changed

brain: `risha_brain/tools/toolbox.py`, `risha_brain/app/session.py`, `risha_brain/link/link.py`,
`risha_brain/link/hb_helper.py`, `tests/test_fix_leftovers_integration.py` (new), `README.md`,
`VERIFICATION.md` (test count only).
firmware: `host/main.cpp`, `CMakeLists.txt`, `tools/run_scenarios.py`, `README.md`.
integration: `tests/test_skill_clips.py` (new), `tests/test_brain_on_cpp.py`, `tools/cross_check.py`,
`README.md`, `VERIFICATION.md` (a dated section at the end).
Not touched: the spine logic (`firmware/core`), `vectors.json`, any persona file, the design and rev-c
folders.
