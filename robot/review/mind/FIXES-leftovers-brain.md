# Leftover fixes: brain and controllers (2026-12-04)

Five review items that needed no spec decision. Work was done in a private copy and landed file by file
after a check that nobody had changed those files meanwhile. Nothing here has run on the robot: the
controller was the C++ host build (risha_mcu_host) or the brain's virtual controller, on a shared cloud
computer. No paid model calls were made (USD 0.00 spent).

"Old code" below means an untouched copy of the packages taken at the start of this work (07:10 UTC).
Every new test was run against it to show that it fails there.

## Summary

| Item | Result |
|---|---|
| a. Guests and door locks (B07, S4, proposal Q25) | Fixed. A guest now gets 0 of the 7 security tools of the cross-package check (was 7 of 7). The check now fails instead of warning. |
| b. Heartbeat gap (101 ms in a paid "Stop!" run) | Much better, not perfect. Old code at load 5: 15 gaps of 80 ms or more in 10 min, largest 298 ms, 20 link losses. New code, three 11-minute runs at load 4.2 to 4.9: largest gaps 89.8, 97.2 and 78.7 ms; 1, 1 and 0 gaps of 80 ms or more. A stuck brain still loses the link: last heartbeat 958 and 980 ms after the brain froze. |
| c. Servo bus silent (virtual controller 300 ms early) | Fixed, and a second known difference (I-11) removed too. Differential test: 73 of 73 agree, 0 known (was 71 agree and 2 known). The table of known differences is now empty. |
| d. Cut-off model turn counted as USD 0 (I-4) | Fixed for voice turns and for the background worker. Estimate from the tokens sent and received; method and error below. |
| e. Depth sensor plausibility check (P-14 remainder) | Not coded. It needs spec figures that do not exist yet; listed below. |

Test counts, before -> after (same computer, same day):

| Suite | Before | After |
|---|---|---|
| brain (pytest) | 618 passed | 683 passed (65 new, none removed) |
| persona (pytest) | 35 passed | 35 passed (persona not touched) |
| firmware (ctest) | 149 passed | 149 passed (firmware not touched) |
| integration tests, brain on the C++ host / on the virtual controller | 44 / 44 passed | 45 / 45 passed (1 new) |
| cross-package checks | 8 pass, 7 warnings, 0 failed (guests: WARN, 7 security tools) | 9 pass, 6 warnings, 0 failed |
| differential test (73 scenarios) | 71 agree, 2 known (I-11, Q2), 0 unexplained | 73 agree, 0 known, 0 unexplained (see item c for one bad run) |
| integration/run_all.sh, free steps | 15 of 15 steps passed | 14 of 15 passed; the differential test failed in that run (72 of 73, item c) and passed when run again on its own (73 of 73); run_all.sh itself was not run a second time |
| brain lost -> seated, straight / turning, worst of 20 (limit 1500 ms) | 1409 / 1454 ms | 1410 / 1455 ms |

"Before" is run_all.sh on the untouched copy at 14:33 to 14:51 UTC (load average about 1); "after" is run_all.sh on
the new code at 14:13 to 14:32 UTC (load average 1 to 3.7), plus a second differential run at 14:51 to 15:01 (load 1.1).
An earlier baseline at 07:10 UTC, with the computer at load average 8 to 36, had 3 failed steps on the old code
(protocol scenarios 18 of 21, one integration test, differential 67 of 73): those were load, not code.
Brain and persona tests and the cross-package check were also run on a fresh copy of the repository after
landing, with the other team's persona changes in it: 683, 35, and 0 failed.

## a. Guests and house controls (B07, S4, proposal Q25)

**What changed.**
- `brain/risha_brain/policy.py`: every house-control tool (`mcp__homeassistant__*`, `mcp__home_assistant__*`,
  `mcp__home__*`, `mcp__hass__*`, `mcp__ha__*`) is put in one of three classes before anything else is decided:
  - comfort: lights, scenes, media players, climate (by tool-name words, or by every Home Assistant entity
    or domain named in the request being one of `light`, `scene`, `media_player`, `climate`);
  - security: locks, alarms, garage and other covers, cameras, sirens, notifications, automations,
    scripts, the generic `call_service`, and anything whose name or arguments say lock, door, alarm, garage
    and similar words (the list is data, in `policy_defaults.json` under `house_controls`);
  - unclassed: everything else, for example `turn_on` with no entity, or a kettle switch.
- A guest gets only the comfort class. Security and unclassed are refused for a guest ("the owner has to
  unlock first"). The owner is asked every time for a security tool. The owner's connector table can mark
  an unclassed tool "allow"; it cannot do that for a security tool.
- `integration/tools/cross_check.py`: `guest_house_controls` now FAILS (it warned before) if a guest is
  allowed any of its 7 security tools.
- `review/mind/FIXES-brain-and-app.md`: a dated correction under the sentence "Guests get no sensitive house
  tools", which was wrong; the old text is kept.

**Proof.**
- `brain/tests/test_fix_leftovers.py`, 51 tests for this item. Old code: 43 fail, 8 pass. The 8 that pass on
  both are guards that must keep passing: 7 comfort tools a guest keeps, and "a confirmed unlock is allowed
  once for its grant time". New code: 51 pass.
- Cross-package check: old brain with the new check: `FAIL guest_house_controls: ... may use 7 of 7 security
  tools` (exit 1). New brain: `PASS: a guest may not unlock doors, disarm the alarm or open the garage`, and
  guests keep the lights.
- Two old assertions were made stricter, not looser: a guest's `turn_on` with no entity named used to be
  allowed and is now refused (`test_policy.py`, `test_fix_review_app.py`); with an entity such as
  `light.kitchen` it is still allowed.

**Not done.** Words and domains are matched in English and in Home Assistant's own names; a house server that
names a lock "verrou" would be unclassed, which means refused for guests and asked for the owner (the safe
side). Who may answer the owner's question is still proposal Q26. The real-model guest scenario was not re-run.

## b. Heartbeat gap

**What delayed the heartbeat (found with `brain/scripts/hb_stress.py`, no paid calls).** The heartbeat used to be
sent by a task on the brain's event loop. Anything that held the loop held the heartbeat:
1. A burst of model stream messages already waiting in memory: the stream loops never gave the event loop a
   turn while they worked through them (held up to about 0.5 s).
2. Full garbage collections: up to 0.64 s at the start of this work, longer under heavy load.
3. A slow tool on the loop (the camera frame is drawn and encoded there).
4. Logging and CPU load make all of these longer.
A heartbeat thread inside the brain was tried first: it still showed gaps of 146 to 228 ms, because a thread
still waits for the interpreter lock that a garbage collection holds. It was dropped.

**What changed.**
- `brain/risha_brain/link/hb_helper.py` (new): a small separate process sends the heartbeat. It has its own
  interpreter, so nothing the brain process does can hold it. It runs in the real-time class when allowed and
  locks its memory in RAM. Every write to the link, from either process, takes one shared lock with priority
  inheritance, so frames never interleave and the brain cannot keep the helper waiting.
- The safety property is kept: the helper sends only while the brain's event loop "checks in" (every 20 ms).
  If the loop has not checked in for 1.0 s, the helper stops. Stated bound: the last heartbeat leaves at most
  1.0 s + one 50 ms period after the loop's last check-in; the spine then declares the link lost 100 ms later,
  so 1.15 s at most, inside the 2 s motion lease. If the brain process dies, the helper ends at its next tick.
  Motions still stop much sooner on their own: they need renewals that come from the event loop (250 ms
  time-to-live).
- `brain/risha_brain/link/link.py`: starts and stops the helper; falls back to the old event-loop heartbeat
  where there is no device descriptor (tests in simulated time, in-process links) or the helper does not start
  in 2 s. Also fixed a race: a "link lost" from the old link arriving while the reconnect was still bringing
  the link up used to leave the link down for good.
- `brain/risha_brain/app/session.py`: the stream loops give the event loop a turn every 5 ms; everything loaded
  at start is moved out of the garbage collector's reach (`gc.freeze()`), which shortens full collections.
- The trade-off, stated plainly: before, a brain loop stuck for just over 100 ms lost the link. Now the link is
  lost about 1.0 to 1.15 s after the loop sticks. `integration/tests/test_brain_on_cpp.py` was changed to match:
  a 300 ms stall must now keep the link (new assertion), and a 1.3 s stall must drop it.

**Proof.** All runs: brain at the lowest priority (nice 19), two extra busy processes, a recorded model stream
of about 1,500 text pieces and a 400 KB tool result replayed every turn, real tools (the camera tool included),
INFO logging, and a task that churns garbage so that full collections happen. The computer was shared with
another team's simulations, so the load average was higher than the asked 2 to 4; it is given for each run.

| Run | Length | Load avg (mean / max) | Largest gap | Gaps >= 80 ms | Link lost (spine) |
|---|---|---|---|---|---|
| old code | 600 s | 5.03 / 5.62 | 298.1 ms | 15 (198 of 50 ms or more) | 20; link up only 3.8 % of the time |
| new, run 1 | 660 s | 4.83 / 5.50 | 89.8 ms | 1 | 2 |
| new, run 2 | 660 s | 4.92 / 5.35 | 97.2 ms | 1 | 4 (1 from a gap; 3 because the helper stopped on purpose, see below) |
| new, run 3 | 660 s | 4.18 / 4.85 | 78.7 ms | 0 | 1 (see below) |

Frozen brain (the event loop blocked for 3 s, load about 4.9):

| Run | Last heartbeat after the freeze | Spine reported link lost |
|---|---|---|
| old code | the loop heartbeat stops at once (it is on the loop) | yes |
| new, try 1 | 958 ms | yes |
| new, try 2 | 980 ms | yes |

Both inside the stated 1.05 s. Unit tests: `test_b_a_stuck_brain_loop_stops_the_heartbeat_within_the_stated_bound`
(1.6 s stall: heartbeat stops within 1.07 s, the spine reports the link lost) and
`test_b_a_busy_brain_does_not_delay_the_heartbeat` (0.6 s of busy work: no gap of 80 ms, no link loss).
Old code: all 4 item-b tests fail.

**Bad results, reported as measured.**
- The rule "under 80 ms" was broken once in run 1 (89.8 ms) and once in run 2 (97.2 ms). In run 3, four
  independent real-time probe processes, one pinned to each processor, recorded stalls of the whole
  processor of 29 to 204 ms (no Python work involved). The one link loss in run 3 came at the same moment as
  a 204 ms stall of one processor; the helper itself had no gap of 80 ms in that run. A probe in an earlier
  run saw a 77 ms stall. This computer is a virtual machine that loses about 1.5 % of its time to its host
  ("steal" in /proc/stat). No program inside it can promise 80 ms through such stalls. The 97.2 ms gap of run 2
  had no matching probe record (that probe was not pinned and may have been on another processor): its cause
  is not proven.
- The C++ stand-in controller counts simulated time: after a stall of its own process it works through the
  missed ticks at once and can see a heartbeat silence that a real spine on its own chip would not see.
- In run 2 the brain's event loop was held for up to 1.0 s three times (a full garbage collection of 0.99 s
  wall time, 0.49 s of processor time, at nice 19 with the computer fully loaded). Each time the helper stopped
  on purpose, as designed for a stuck brain, and the link dropped and came back. Runs 1 and 3 had none. On the
  robot the brain will not run at nice 19 behind other jobs, but this was not measured on the Raspberry Pi.
- None of this was measured on the Raspberry Pi or the real spine. The paid run that showed 101 ms was not
  repeated (no paid calls).

## c. Servo bus silent, and the last known difference

**What changed.**
- `brain/risha_brain/virtual_mcu/core.py`: the virtual controller now follows the firmware's sit rule from
  fix Q2: motors go off only once both hips are measured at the sit pose, otherwise 300 ms after the planned
  arrival (`SIT_ARRIVE_MARGIN_MS = 300`, the firmware's `kSitArriveMarginMs`); a hip that answers but lags
  raises SERVO_STALL and keeps power, as the firmware does.
- The differential test still had one other excuse, I-11 (a simulated sensor input was seen one 10 ms sample
  earlier by the virtual controller). The virtual controller now reads a SIM_INPUT's cliff and depth values
  from the tick after the one that handled it, exactly as the C++ host build does.
- `integration/diff/run_diff.py`: the Q2 and I-11 entries are removed. The table of known differences is
  empty; any such difference now counts as unexplained.
- `brain/tests/test_virtual_mcu.py`: two cliff tests measured time from the moment the SIM_INPUT was sent.
  They now measure from one tick before the first cliff sample that can read it (which, with the old timing,
  was the send time). The window widths are unchanged; nothing was loosened.
- `integration/tests/test_review_fixes.py`: the I-6 test that expected "known: I-11" for a 30 ms gap now expects
  DIFFER; the Q2 test expects DIFFER for the old 300 ms difference.
- `integration/PROTOCOL_ISSUES.md` and `integration/README.md`: updated.

**Proof.**
- Old code: the 3 new Q2 tests and the new I-11 test fail (motors off at 785 ms on the old virtual controller
  against about 1,074 ms expected from the firmware rule; the cliff value was read one tick early).
- Sensor scenarios (11 of them) plus servo_bus_silent, 3 runs each: 33 of 33 agree; largest reaction gap 20 ms
  (the tolerance is 25 ms).
- Full differential test, 73 scenarios. Old code: 71 agree, 2 known: I-11 in cliff_bow_while_driving, and Q2 in
  servo_bus_silent (motors off 790 ms after the stimulus on the virtual controller, 1,090 ms on the C++ one).
  New code, second full run (load 1.1): 73 of 73 agree, 0 known, 0 unexplained; servo_bus_silent now 1,090 ms on
  both.
- Bad result: the first full run of the new code (inside run_all.sh, load 1 to 3.7) gave 72 of 73. In
  b_cliff_two_readings the virtual controller read a 3 ms simulated cliff glitch twice and reacted to it. For
  that, the test client's second message ("glitch over") must have come more than 10 ms late; the client and
  the virtual controller share one process at the lowest priority. The same scenario then ran 8 times and
  agreed 8 of 8, and the second full run agreed. I believe it was timing, not the change, but one bad run in
  three full runs is what was measured.

**Not done.** PROTOCOL.md section 18 still does not say in which tick a SIM_INPUT takes effect (I-11 stays an
open protocol question; both controllers now follow the C++ reading). Q2 itself is still a spec proposal.

## d. A cut-off model turn now counts toward the monthly cap (I-4)

**What changed.**
- `brain/risha_brain/app/spend_estimate.py` (new) and `session.py`: if a voice turn ends without its result
  message (connection lost, process killed, time-out), the brain estimates its cost and adds it to the
  monthly cap, marked "estimated", with an event `spend_estimated`. The same now holds for the background
  worker when it is stopped or fails before its result.
- `brain/risha_brain/data/model_routing.json`: a list price per role (USD per million tokens), checked against
  the API reference today. Only the deep role's cache-write price is an assumption (1.25 times input).

**Method.**
- Tokens sent: the stream's `message_start` carries the exact input, cache-write and cache-read token counts of
  each request. If the turn died before that arrived, the characters the brain sent (prompt and system prompt)
  are counted at 4 characters per token at the uncached price.
- Tokens received: a `message_delta` carries the exact output count. For a message cut off before it, the
  streamed characters are counted at 4 per token, plus one token per block.
- Background worker: no stream events there, so each reply's reported usage is used when present (one per
  request), otherwise its characters at 4 per token.

**Error.**
- With `message_start` received: input exact; output exact if `message_delta` came, otherwise about plus or
  minus 30 % on the output part, and tokens generated but not yet delivered when the link broke are missed
  (under about 100 tokens for the voice model, a fraction of a US cent).
- With nothing received: tool definitions and earlier conversation are not counted (too low), and a cached
  prefix is priced as uncached (too high, up to 10 times on that part). For this brain the system prompt is
  the largest part and is usually cached, so this case usually over-counts. Over-counting is the safe side
  for a spending cap.

**Proof.** 6 tests in `test_fix_leftovers.py`; old code: all 6 fail (the old code added USD 0.00 for a cut-off
turn). A completed turn still counts only the cost its result reports (no double count).

**Not done.** A model not listed in model_routing.json has no price and is counted at USD 0 (logged in the
event). Prices change; the file has to be kept up to date by hand.

## e. Depth sensor plausibility check (P-14 remainder)

**Decision: not coded; it needs spec figures.** From design/spec.json: the depth sensor sits 76 mm forward and
84 mm up, tilted 25 degrees down, with a 45 by 45 degree field (marked "from memory, unverified"). Its steepest
view meets the floor about 153 mm forward of the body origin, about 93 mm ahead of the drive-wheel contact,
and its field is only about 95 mm wide there (47 mm to each side of the centre line). The bow cliff sensors look straight down 40 mm ahead of the
wheel contact and 84 mm to each side. So the two sensors never look at the same patch of floor at the same
time. A check could only compare them over time ("the depth sensor said floor here, the cliff sensor now
finds a drop here"), by carrying the depth map forward with the wheel odometry. That needs figures the spec
does not have:
1. a confirmed depth field of view and mounting angle per pose (the spec marks them unverified);
2. a distance tolerance for "the same spot" (odometry drift, zone footprint, edge sharpness), in mm;
3. how many readings or how long a disagreement must last before it counts, given 100 ms old frames;
4. what the spine does then (withdraw floor confirmation until restart, or raise a fault) and, for a fault,
   a fault or reason code in PROTOCOL.md.
The firmware side (stale cliff readings, Q4; brown-out reporting) was done earlier; nothing was changed in the
firmware in this work.

## Files changed

brain: `risha_brain/policy.py`, `risha_brain/data/policy_defaults.json`, `risha_brain/data/model_routing.json`,
`risha_brain/app/session.py`, `risha_brain/app/spend_estimate.py` (new), `risha_brain/link/link.py`,
`risha_brain/link/hb_helper.py` (new), `risha_brain/link/transport.py`, `risha_brain/virtual_mcu/core.py`,
`scripts/hb_stress.py` (new), `tests/test_fix_leftovers.py` (new), `tests/test_policy.py`,
`tests/test_fix_review_app.py`, `tests/test_virtual_mcu.py`, `README.md`, `VERIFICATION.md`.
integration: `diff/run_diff.py`, `tools/cross_check.py`, `tools/brain_lost.py`, `tests/test_review_fixes.py`,
`tests/test_brain_on_cpp.py`, `README.md`, `SPEC_ISSUES.md`, `PROTOCOL_ISSUES.md`.
review/mind: this file, `FIXES-brain-and-app.md` (dated note), `PROGRESS-fix-leftovers-brain.md`.
Not touched: design, cad, drawings, sim, docs, firmware, protocol, persona.

Raw results (scratch, may be cleared): heartbeat runs in
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc-mind/left-brain/hb2/`,
run_all logs `run_all_final.log` and `run_all_old2.log` in the folder above it.
