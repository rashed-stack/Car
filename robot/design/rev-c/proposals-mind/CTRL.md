# CTRL: control and timing for revision C (brain side)

Lane: control and timing. Proposals Q1 to Q12, Q21, Q22 and Q24 from `review/mind/SPEC_CHANGES_PROPOSED.md`.
Date: 2026-12-04. Nothing here has run on hardware. Every figure comes from the firmware's host simulation, the
TCP host build, or arithmetic, as stated in each section.

| Q | Decision | One line |
|---|---|---|
| Q1 | Accept with changes | A loop is "late" when its mean period over 20 ticks is above **7 ms**, the design limit. A 6.5 ms loop runs; an 8 ms loop stops and sits after 152 ms. |
| Q2 | Accept, with a bound (reconcile) | A sit is done only when the hips are **measured** at the sit angle; 300 ms late raises SERVO_STALL; motors off at the latest when a hip stops moving for 500 ms, or 10 s after the planned arrival. |
| Q3 | Accept, bench-gated | Wheel speed off by more than 50 mm/s for 200 ms raises WHEEL_BUS. 200 ms is longer than the longest revision C brake (100 ms). |
| Q4 | Accept with changes | A cliff sensor that stops updating for 20 ms counts as "no reading", so the **cliff reflex** runs at once, not 65 ms later as a fault. |
| Q5 | Accept with changes | Back-off by pose: seated 0, standing 20 mm, tall 0, and only inside the retrace allowance. |
| Q6 | Accept | Hips wait for the wheels to stop before a posture change. |
| Q7 | Accept DYN's figures | Approach 25 mm (**11 deg of N1**, measured by the poses lane; reconcile), torque cap 0.40 N-m (136 permille) the whole way down, contact = N1 1.0 deg behind; reach tolerance stays 10 mm. |
| Q8 | Accept; hardware change | Stop-button sense contact becomes **normally closed**. Cost 0 to 2 USD, up to about 2 g, to be quoted (reconcile). |
| Q9 | Accept (protocol only) | A per-sensor "stale" bit in SIM_INPUT, host build only. No spec figure. |
| Q10 | Founder decision; safe default taken | Prototype: update only with the BOOTSEL button held. Production: RP2350 signed boot, company key, owner cannot reflash the spine. |
| Q11 | Accept | A transmit queue that cannot drain for 100 ms is link loss (the same as a lost heartbeat). No hardware. |
| Q12 | Accept with changes | Hips and hub motors get up to 500 ms to give their **first** answer; after that the normal 50 ms silence rule applies. |
| Q21 | Accept with changes (budget rebuilt, deadline kept) | Brain lost: worst case allowed by revision C measured **1,288 ms** at a 7 ms loop (212 ms to spare). The spec budget becomes 100 + 1,300 = **1,400 ms** (100 ms to spare). |
| Q22 | Accept | A second checksum over **every** figure the spine acts on; on a mismatch the brain refuses all motion. |
| Q24 | Accept (host build only) | Stall bit, torque cap in force, light state, stop kind, slope flag and retrace allowance must be visible to the differential test. |

## Reconcile lane changes (2026-12-04)

The verifier (`CTRL-verdicts.md`) asked for changes to Q1, Q2, Q4, Q7, Q8, Q10, Q21, Q24 and X1 to X6. The reconcile lane
made all of them; the fixed patch is `ctrl.patch.json` (29 operations, written by `evidence-reconcile/reconcile_lanes.py`
from the lane's original in `evidence-reconcile/lanes-before/`). The table of every item and its answer is in
`MIND.md`, section 3. In short:
- Q21: `brake_from_floor_confirmed_cap` (90) is kept, not deleted, and `total_terms` names the four terms of the total;
  `lost_after_missed_beats` became `lost_after_heartbeat_periods`; the basis gives the TCP tall-arc figure.
- Q1: `loop_timing.why` says what was simulated and what is arithmetic; cliff sensors move to a 10 ms time base.
- Q2: motors off at the latest when a hip stops moving for 500 ms, or 10 s after the planned arrival
  (`sit_no_progress_ms`, `sit_give_up_ms`).
- Q4: stale counted in readings; the "why" sentence corrected; a bench gate on false stops; P-14 answered.
- Q7: one knock approach figure, 11 degrees, at `safety_limits.knock.approach_n1_deg` (poses lane); `reach_rule` reworded.
- Q8: cost 0 to 2 USD, to be quoted; BOM unchanged until then; the question is in `open_decisions`.
- Q10: "shell opened", RP2350 facts marked from memory, `brain.no_brick` unchanged until the founder answers.
- Q24: the light state moves to SIM_STATUS, a new message.
- The two founder questions are added to `open_decisions` in the spec.
The sentences below that were wrong are corrected in place.

## Base and method

- Base spec: `design/rev-c/spec.json` (the revision C candidate; it existed when this lane started), copied as
  `base.spec.json`. sha256 `3369e292f3bd02ebb4fcb75a377e745d8fb6d0562f3d909301f8238f9d98a989`.
- Read first: `proposals/MECH.md`, `DYN.md`, `TEXT.md`, `CHANGES.md`. Every decision below uses revision C's limits:
  forward 0.15 m/s, floor-confirmed 0.18 m/s, spin 50 deg/s (30 in slope mode), arcs 30 deg/s with the outer wheel at
  the forward cap, wheels only when standing, reverse only by retracing, slope mode with a 1.8 m/s2 brake, knock from
  25 mm above.
- Private copy: `scratchpad/revc-mind/ctrl/robot` (protocol, firmware, brain, integration, design). The packages
  themselves were not edited.
- `ctrl.patch.json`: 25 operations (5 set, 19 add, 1 delete). `apply_patch.py --check base.spec.json ctrl.patch.json`:
  **CHECK OK**.
- Evidence files: `evidence-ctrl/` in this folder (test source, raw outputs, the scripts and private diffs).

### Private changes I had to make to run things (none in the real packages)

1. `protocol/gen_limits.py` refuses the candidate on the knock sentence (as the merge lane found). One pattern changed:
   `last (\d+) mm` became `(?:last|bill tip) (\d+) mm`. It then generates: forward 150, confirmed 180, yaw 50,
   worst sit 1,248 ms.
2. `firmware/tools/gen_headers.py` compares limits.json with `design/spec.json`, so in the private copy that file is
   the candidate.
3. For slope mode, a second private build whose spec has the brake at 1.8 m/s2 everywhere (spec text and sit budget
   adjusted so the generators accept it). This is how slope mode's brake was measured; the firmware has no slope
   mode yet.
4. For Q1, the late-loop rule in `controller.cpp` / `controller.h` was replaced by the proposed one
   (`evidence-ctrl/q1_window_rule.diff`).
5. For Q21, `gen_limits_ctrl.py` (`evidence-ctrl/gen_limits_ctrl.diff`) and `budgets.py` (`ctrl_budgets.diff`) learn the
   new budget formula.
6. `protocol/gen_vectors.py` refuses the candidate (`range_wheel_move_yaw_over_cap`). I did not fix it. With revision C
   limits, 15 of 145 firmware tests (soak and fuzz left out) fail because they hard-code revision B figures and the
   revision B checksum. With my Q1 rule, 2 more fail: the two tests that assert the old Q1 rule. That is expected.

---

## Q21. The brain-lost budget

**Decision: accept with changes.** The promise stays: motors off and seated within **1,500 ms** of the last heartbeat.
The timing chain:

| Link in the chain | Figure | Changed? |
|---|---|---|
| Heartbeat | 20 Hz (every 50 ms) | no |
| Lost after | 100 ms = **two heartbeat periods** (field `lost_after_heartbeat_periods`; reconcile: one missed beat is enough when the next beat is even 1 ms late, verifier test) | written down |
| Brake | 2.0 m/s2 level, 1.8 m/s2 in slope mode; budget uses 0.18 m/s at 1.8 m/s2 = **100 ms** | budget term changed (was 90) |
| Hips, tall to sit | 45 deg/s, 43.1 deg = **958 ms** | no |
| Motors off after the hips are measured at sit | **200 ms** | no |
| Tick rounding | **6 ticks of the 7 ms design-limit loop = 42 ms** | new |
| Sit total | 100 + 958 + 200 + 42 = **1,300 ms** | was 1,248 |
| From the last heartbeat | 100 + 1,300 = **1,400 ms** of 1,500: **100 ms to spare** | was 1,348 (152 to spare, but it left out turning and ticks) |

The sum is deliberately cautious. In revision C the robot drives only standing, so a full-speed brake and a
tall-to-sit never happen in the same sit. The sum covers both anyway.

**Spec paths (all in `safety_limits.brain_heartbeat`):** `sit_budget_ms.brake_from_floor_confirmed_cap` kept at 90 as the
level figure, not in the total (reconcile: `sim/exp_glide.py` reads it); `sit_budget_ms.total_terms` (new, reconcile);
`sit_budget_ms.brake_from_highest_wheel_speed` = 100; `sit_budget_ms.tick_allowance` = 42; `sit_budget_ms.total`
1248 -> 1300; `sit_budget_ms.basis` (text); `sit_budget_ms.simulated_worst_ms` (the measured figures);
`deadline_basis` (text, 1,400 ms, 100 to spare); `lost_after_heartbeat_periods` = 2. `lost_ms` 100, `heartbeat_hz` 20,
`reflex_sit_rate_deg_s` 45 and `deadline` 1500 are unchanged.

**Reason.** The old budget assumed straight driving and no tick rounding (review P-03, I-12). Revision C lowers the
speeds, which helps, but adds slope mode, whose softer brake makes a stop from 0.18 m/s take 100 ms instead of 90.

**Evidence 1: firmware host simulation** (`evidence-ctrl/test_ctrl_revc.cpp`, a private test added to the private
firmware copy). Each run: boot, stand (or tall), drive the case for 1.5 s, stop the heartbeat right after one was sent
(the worst alignment), and time from that last heartbeat to "posture SIT and MOTOR_ENABLE low". Each case at loop
periods 5, 6 and 7 ms, with 5 to 7 different start alignments each (table = the worst). Hips measured at -10.1 deg
(the sit angle) at motors-off in every run; no invariant violations.

```
cd scratchpad/revc-mind/ctrl/robot/firmware && cmake --build build --target test_ctrl_revc
build/tests/test_ctrl_revc ctrl_brain_lost_sweep_q1_on      # level brake 2.0, proposed Q1 rule on
../../slope/robot/firmware/build/tests/test_ctrl_revc ctrl_brain_lost_sweep_q1_off   # brake 1.8 build
python3 summ.py <output>
```

Milliseconds from the last heartbeat to seated with motors off:

| Case | Allowed in rev C? | Fastest wheel (mm/s) | 5 ms loop | 6 ms loop | 7 ms loop | Margin at 7 ms |
|---|---|---|---|---|---|---|
| Straight, standing, 0.18 m/s (boost) | yes | 180 | 925 | 936 | 938 | 562 |
| Straight, standing, 0.15 m/s | yes | 150 | 910 | 924 | 924 | 576 |
| Turn on the spot, 50 deg/s | yes | 62 | 870 | 882 | 882 | 618 |
| Arc, 30 deg/s, outer wheel 0.15 m/s (body 0.112) | yes | 150 | 910 | 924 | 924 | 576 |
| **Tall, not moving (longest hip travel)** | yes | 0 | 1,270 | 1,278 | **1,288** | **212** |
| Slope mode: straight 0.12 m/s, brake 1.8 | yes | 120 | 905 | 918 | 917 | 583 |
| Slope mode: spin 30 deg/s, brake 1.8 | yes | 38 | 860 | 870 | 868 | 632 |
| Slope mode: arc 30 deg/s, outer wheel 0.12 | yes | 120 | 905 | 918 | 917 | 583 |
| Slope mode entered at 0.18 m/s, brake 1.8 | yes | 180 | 935 | 948 | 952 | 548 |
| Arc 0.18 m/s + 50 deg/s standing (outer wheel 0.24) | no: arc rule | 242 | 960 | 972 | 973 | 527 |
| Tall, straight 0.18 m/s, brake 2.0 | no: travel poses | 180 | 1,360 | 1,368 | 1,379 | 121 |
| Tall, straight 0.18 m/s, brake 1.8 | no: travel poses | 180 | 1,370 | 1,380 | 1,393 | 107 |
| Tall, arc 0.18 m/s + 50 deg/s, brake 2.0 | no: both | 242 | 1,395 | 1,404 | 1,414 | **86** |
| Tall, arc 0.18 m/s + 50 deg/s, brake 1.8 | no: both | 242 | 1,405 | 1,416 | 1,428 | **72** |

What the table says:
- **Worst case revision C allows: 1,288 ms (tall, not moving, 7 ms loop): 212 ms to spare.** The budget (1,400 ms)
  is above every measured case that revision C allows, and above the "tall, straight" cases it forbids.
- Rounding measured at 7 ms: 35 ms above the plain sum (100 + 100 + 958 + 200 = 1,358 against 1,393). The 42 ms
  allowance covers it with one tick left for a heartbeat that arrives just after a tick (the simulation stamps it on
  the same tick; a real chip stamps it on the next one).
- **The margin depends on two revision C rules the firmware does not enforce yet**: no wheels in TALL, and the arc
  rule. Today's firmware lets the outer wheel reach 0.24 m/s in TALL; that measured 1,428 ms (72 ms to spare). The
  budget's `basis` says so.
- Today's firmware with the old Q1 rule (no slack) could not even stand at 6 or 7 ms loops: it latched INTERNAL first
  (`sweep_q1on_brake2.txt`: every 6 and 7 ms run "ERROR stand"). See Q1.
- The slope build was run with the late-loop rule off; the level build with the proposed Q1 rule on (no run latched
  INTERNAL at 5, 6 or 7 ms).

**Evidence 2: whole stack over TCP** (real brain `Body` and `Link`, C++ host build from the private copy, revision C
limits; `integration/tools/brain_lost.py`, `RISHA_INTEGRATION_WORK` in scratch). This tool still drives TALL (a
revision B scenario that revision C forbids), so it is a check on the old worst case, at the new speeds.

| Run | Runs | Last heartbeat to seated, motors off (upper bound) | Lower bound | Margin |
|---|---|---|---|---|
| Tall, straight 0.18 m/s | 10 | 1,365.9 to 1,419.7 ms (median 1,373.9) | 1,319.5 to 1,360.8 ms | 80 ms |
| Tall, arc 0.18 m/s + 50 deg/s (`--turn`) | 6 | 1,402.8 to 1,412.2 ms (median 1,409.4) | 1,388.0 to 1,395.4 ms | 88 ms |

- The machine was heavily loaded by other work (load average 7 to 11 on 4 cores). The 1,419.7 ms outlier is a late
  status poll: its lower bound is 1,360.8. Two earlier `--turn` attempts failed to start (link lost while standing
  tall, under load); the third ran.
- Both agree with the simulation's forbidden "tall" rows (1,370 and 1,395 ms at 5 ms).
- I did not change `brain_lost.py` to drive standing; it needs that change (below).

**What each package must change when revision C is applied:**
- Protocol: `gen_limits.py` reads the new budget keys (`evidence-ctrl/gen_limits_ctrl.diff`: brake at the lowest brake
  rate of any mode, tick allowance from `realtime_controller.loop_timing`, and a check that detection + sit leaves at
  least 100 ms); `reflex.worst_case_reflex_sit_ms` 1248 -> **1300**, `worst_case_reflex_sit_hips_ms` -> 1058.
  PROTOCOL.md 11.1: the new chain table.
- Design: `budgets.py` must take `ctrl_budgets.diff` (tested: on the patched spec, PASS, 389 PASS lines, 4 WARN; the
  unmodified `budgets.py` stops with a KeyError on the patched spec).
- Firmware: enforce `wheels.travel_poses` (refuse WHEEL_* in TALL) and `wheels.arc_rule` (outer wheel at the forward
  cap, 30 deg/s) **before** this budget is claimed; slope-mode brake 1.8 on every path.
- Integration: `brain_lost.py` drives standing at 0.18 m/s, arcs and spins at the revision C caps, and adds "tall, not
  moving"; the Q21 warning compares with 1,400 ms.
- Brain: none for the budget (the heartbeat stays 20 Hz, gaps under 80 ms).

**Tests that prove it:** firmware `test_ctrl_revc.ctrl_brain_lost_sweep_*` (to be moved into the firmware package):
every allowed case at 5, 6 and 7 ms at or under 1,400 ms; the two forbidden tall cases refused (ERR_POSTURE) once
travel poses are enforced. Integration `brain_lost.py` standing and turning, 20 runs each, under 1,400 ms.

---

## Q1. A loop that runs late on many ticks is a fault

**Decision: accept with changes.**
- Nominal loop: 5 ms (200 Hz, unchanged).
- **Design limit: 7 ms.** The brain-lost figures were measured in simulation at loops up to 7 ms (Q21 table). The edge
  margins were simulated with a 60 ms edge-to-brake time, not a loop period; at a 7 ms loop that time is about 53 ms by
  arithmetic (the chip reads the cliff sensors every other tick, 14 ms apart), not simulated. Reconcile: cliff sensors
  move to a 10 ms time base (`loop_timing.cliff_sampling_rule`).
- **Rule:** fault INTERNAL when the mean loop period over the last **20 ticks** is above 7 ms (their sum above 140 ms),
  or when any single gap is above 15 ms (the protocol's existing "three ticks" rule).
- The firmware's rule today (20 ticks in a row each more than 5 ms after the last, slack 0) is rejected: on the chip's
  estimated **6.5 ms** loop it latches INTERNAL at every start, and the robot never stands.

**Spec path:** `realtime_controller.loop_timing` (new): nominal 5, design limit 7, estimated chip 6.5, window 20,
the rule text, the reason and a bench gate.

**Evidence** (`evidence-ctrl/q1_rule.txt`, private firmware with the new rule, `test_ctrl_revc ctrl_q1_*`):

| Loop | Result |
|---|---|
| 5, 6, 7 ms steady | never latches (2,000 ticks each) |
| 6 and 7 ms alternating (6.5 ms mean, the chip estimate) | never latches (4,000 ticks) |
| 8 ms steady | INTERNAL after 19 ticks (**152 ms**) |
| 10 ms steady | INTERNAL after 19 ticks (190 ms) |
| 7 and 9 ms alternating (8 ms mean) | INTERNAL after 19 ticks; the old "in a row" rule with any slack would miss this pattern |
| Old rule (slack 0), 6 or 7 ms | robot cannot stand: INTERNAL first (`sweep_q1on_brake2.txt`) |

With the late rule off, brain lost from tall still sits in 1,280 ms at 8 and 10 ms loops, so stopping at 8 ms is a
choice for proven figures, not because the sit fails there.

**Firmware constants:** `kLoopDesignLimitMs = 7`, `kLateWindowTicks = 20` (window sum > 140 ms), keep the 15 ms single
overrun; remove `kLateTickSlackMs`. Diff: `evidence-ctrl/q1_window_rule.diff` (12 lines).
**Package changes:** firmware as above; tests `fix_p01_late_ticks_latch_internal` and
`fix_p01_slow_loop_latches_internal_and_still_sits` rewritten to the new rule (they fail with it, as expected);
SAFETY_CASE known risk 2 rewritten (a 6.5 ms loop no longer faults). Protocol 14.1: the rule.
**Bench gate:** measure mean and worst tick on the RP2350 with all buses running before any powered bench test; if the
mean is above 6.5 ms, bus traffic moves to DMA, interrupts or the second core.
**Test:** new `ctrl_q1_late_rule_by_period` (the table above).

## Q2. The sit counts only when the hips are measured there

**Decision: accept.** `safety_limits.posture.sit_done_rule` (text) and `sit_arrive_margin_ms` = 300.
**Reason:** judged from the command, a slow hip was switched off at -1.7 deg (review P-02).
**Evidence:** firmware fix tests `fix_p02_*` (review): hip at 30 / 20 / 5 deg/s, motors off at 1,565 / 2,230 /
8,245 ms with hips measured at the sit angle (-8.1 deg at 5 deg/s). In my Q21 sweep every run ended with the hips
measured at -10.1 deg.
**Cost:** a slow hip misses the 1,500 ms deadline, and says so with SERVO_STALL. That is the honest result; it is
named in the Q21 budget basis.
**Packages:** firmware: none (done). Protocol 13.1: the rule. **Test:** `fix_p02_*` (exists).

## Q3. Wheel speed plausibility

**Decision: accept, bench-gated.** `safety_limits.wheels.speed_plausibility`: 50 mm/s, 200 ms, rule, why, bench gate.
**Check against revision C (calculation):** a hub motor that lags its command with a 50 ms time constant falls behind
by brake x lag = 2.0 m/s2 x 0.05 s = **100 mm/s** while braking, more than 50 mm/s. That lasts only as long as the
brake: at most **100 ms** in revision C (0.18 m/s at 1.8 m/s2). 200 ms is longer, so a full brake does not trip it.
While accelerating (0.6 m/s2) the same lag is 30 mm/s, under the threshold.
**Evidence from the fixers:** encoders stuck at 200 mm/s: WHEEL_BUS after 315 ms, 32 mm moved; encoders 20 % low:
run ends at 999.1 mm (cap 1,000).
**Packages:** firmware none (constants `kWheelMismatchMmS` 50, `kWheelMismatchMs` 200 kept). **Test:** `fix_p04_*`;
bench: brake from 0.18 m/s 20 times on the fitted motors, no WHEEL_BUS.

## Q4. A cliff sensor that repeats its last reading

**Decision: accept with changes.** `safety_limits.cliff.stale_reading`: stale after **20 ms** (two sample periods) =
**no reading**, so the cliff reflex (NO_FLOOR) runs under the normal trigger; CLIFF_SENSOR fault if stale 50 ms more.
Driver contract: a reading counter or fresh flag.
**Reason (calculation):** the firmware today treats a stale sensor only as a sensor fault: 65 ms measured from the
last update to the fault, 5 ms (0.9 mm at 0.18 m/s) beyond the 60 ms edge-to-brake time every revision C margin was
simulated with (corrected by the reconcile lane; the earlier "11.7 mm more" was the whole travel, not the excess).
Stale is now counted in readings: two missed readings (20 ms at 10 ms sampling). Bench gate: no false stop in one
hour of driving at a 7 ms loop. The review's depth cross-check (P-14) is not added; it stays an open point for the
week-7 bench. Through the no-reading trigger the reflex starts after 20 ms + 10 ms
confirmation + 20 ms reaction = 50 ms, inside the simulated 60 ms.
**Firmware constants:** `kCliffStaleMs` = 20 now feeds the cliff trigger as "no reading" (it now feeds only R23).
**Packages:** firmware (`safety.cpp` cliff trigger), drivers (VL6180X reading counter), protocol (Q9 bit).
**Test:** `fix_p14_cliff_sensor_stale_reading_faults` changed to expect REFLEX NO_FLOOR within 50 ms of the last
update, then CLIFF_SENSOR. Not run here.

## Q5. Cliff back-off by pose

**Decision: accept with changes, figures from DYN.md D-3.**
- `safety_limits.cliff.backoff_by_pose_mm` = {seated 0, standing **20**, tall 0}.
- `safety_limits.cliff.backoff_rule`: only after a forward stop (bow or side row), only standing, only inside the
  retrace allowance (at most the smaller of 20 mm and the allowance left), at the reverse cap (0.05 m/s), heading
  held; stops when the triggered row reads floor or another row triggers. Without an allowance: 0.02 m/s and **off**
  until the week-7 bench gate. After a stern-row stop: no back-off.
- `safety_limits.cliff.action` text names these conditions (the generator still reads "Brake at 2 m/s2" and "back off
  up to 20 mm"; checked: `gen_limits` runs on the patched spec).

**Evidence (DYN.md, not re-run here):** retrace worst 17.9 mm (45 ms) / 17.5 mm (60 ms), rule 10; the back-off never
moved a wheel closer to the front edge when set down over it (0.0 mm); without an allowance on a shelf: 8.6 mm with
the cone (rule 10), which is why it stays off. Firmware fixers: bow edge at 150 mm/s: reversed 20.1 mm; allowance
10 mm standing and 0 tall gave 10.1 and 0.0 mm (`fix_p07_backoff_limit_by_posture`).
**Firmware constants:** `BuildConfig::backoff_mm` = {0, 20, 0}; `kBackoffNoAllowanceMmS` = 20 with
`kBackoffNoAllowanceEnabled = false`; a row bit for the side pair (the code knows only bow and stern today); the
back-off is subtracted from the retrace allowance.
**Test:** `fix_p07_*` extended: seated and tall give 0.0 mm; a side-row stop backs off; a stern-row stop does not; no
allowance gives 0.0 mm until the gate flag is set.

## Q6. Hips wait for the wheels

**Decision: accept.** `safety_limits.posture.hips_wait_for_wheels` (text); PROTOCOL.md 8.4.
**Evidence (fixers):** TALL sent at 250 mm/s: wheels at rest 225 ms, hips start 230 ms. My sweep: after a brain-lost
brake the hips started 20 to 28 ms after the wheels stopped, in every run. With revision C (no driving in TALL) this
matters for STAND -> TALL requested while driving.
**Test:** `fix_p13_tall_while_driving_hips_wait_for_rest` (exists).

## Q7. Knock figures

**Decision: accept DYN.md D-8; the reach tolerance stays 10 mm** because the approach grew from 10 to 25 mm, so the
slow torque-capped descent starts 15 mm above the highest surface admitted.
`safety_limits.knock.firmware_figures`: approach 10.0 deg of N1 (25 mm at the bill tip), torque cap fraction 0.136,
contact = N1 1.0 deg behind its command (or a load rise; margin set on the bench), reach tolerance 10 mm.
**Evidence:** `gen_limits` on the candidate: `knock_approach_cdeg` 400 -> **1000**, `knock_n1_torque_permille`
163 -> **136** (0.40 N-m), `knock_contact_lag_cdeg` 100, `knock_reach_tolerance_mm` 10. DYN `exp_revc.py knock`
(surface 10 mm low to 12 mm high): worst impact 7.80 N, held 7.80 N (limits 12 and 8); 3x stiffer tip 8.14 / 7.81 N.
Revision B at +10 mm: 36.7 N.
**Firmware constants:** cap the N1 torque at 136 permille from the start of the approach, not only for the press;
contact from position lag 100 cdeg; press 300 cdeg past the **measured** contact.
**Test:** `fix_p11_knock_refused_beyond_reach_tolerance` (10 / 11 mm, exists); new: surface +10 mm, command at
contact and peak force within DYN's figures in the sim.

## Q8. Normally-closed stop-button sense contact

**Decision: accept; hardware change.** `safety_limits.stop_button` text: the sense contact is normally closed (line
pulled up, held low while released; high while pressed **or if the wire breaks**). Bench test named in the text.
**Bill of materials and wiring (estimates, not quoted):**
- The button needs a second pole whose sense side is normally closed: a 2-pole (DPDT) button of the same family.
  About **+USD 2.00** on line "Battery monitor, e-fuse, rail MOSFETs, fuses, stop button, power switch"
  (22 -> 24 USD), so group "Power and dock" 217.94 -> 219.94 and the prototype parts list 1,376.84 -> 1,378.84.
  **+2 g** (larger switch body). Production not re-priced.
- Wiring: the same two sense wires, moved to the NC terminal; a 10 kOhm pull-up and 100 nF filter on the spine carrier
  (cents).
- CAD must check that a 2-pole button fits the 14 mm hole at (-55, 0, 129) and clears the tail servo below.
**Firmware:** build option `RISHA_STOP_SENSE_NC` on by default. **Test:** bench only (press; pull the wire): both
latch STOP_BUTTON. No run-time test possible without hardware.
I did not apply the BOM numbers in the patch: the merge lane owns the BOM totals and the first-unit budget rounding.

## Q9. A stale-sensor bit in SIM_INPUT

**Decision: accept, protocol only (host build).** No spec figure. Listed in `realtime_controller.host_build_telemetry`
(Q24) so the differential test can drive Q4. Protocol 2.1: one bit per cliff sensor (six).

## Q10. Firmware update and signed boot

**Decision: founder decision; safe default taken** (`ctrl_founder.md`). `safety_limits.firmware_update` text:
- Prototype: update only with the BOOTSEL button held at power-up, reached with the shell opened (reconcile: the spec
  has no service hatch); the USB reset paths stay compiled out
  (the fixers' `check_image.cmake` fails the build if they return).
- Production: RP2350 secure boot, images signed with a key kept off the robot, anti-rollback counter in OTP; the Pi
  cannot update the spine.
**Bill of materials and wiring:** prototype none (the Pico 2's own BOOTSEL button, reached with the shell opened).
Production main board: a BOOTSEL tact switch reached with the shell opened, about USD 0.10 and 0.5 g, inside the main
board line, to be quoted. RP2350 secure-boot facts here are from memory, to confirm on the chip.
Secure boot is on-chip: no part cost. Engineering: key ceremony, signing step in the build, OTP programming at the
factory (irreversible).
**Conflict to resolve:** MASTER_SPEC says "The owner can enrol their own signing key with a physical action". Reconcile:
that promise (`brain.no_brick`, MASTER_SPEC 10.7) is left unchanged until the founder answers; the question is in
`open_decisions` and FOUNDER_DECISIONS_MIND.md M-1.
**Test:** chip build: `check_image.cmake` (exists); production: an unsigned image is refused at boot (bench, later).

## Q11. A transmit queue that cannot drain

**Decision: accept.** `safety_limits.brain_heartbeat.transmit_blocked_ms` = 100 and `transmit_rule`. Same reaction
and budget as a lost heartbeat (100 ms, then the Q21 sit). No hardware, no cost.
**Evidence (fixers):** port stops reading: buffer full 40 ms later, link loss exactly 100 ms after that, 69 frames all
whole, seated 815 ms later; slow reader: telemetry dropped, link kept.
**Test:** `fix_p05_*` (exist). Not run on the chip's USB stack.

## Q12. Power-up grace

**Decision: accept with changes.** `realtime_controller.power_up_grace`: up to **500 ms** after MOTOR_ENABLE for each
hip servo and hub motor's **first** answer; no hip or wheel move before all four answer; after its first answer a
device is under the normal **50 ms** silence rule. Neck and head: no grace.
**Evidence** (`evidence-ctrl/q12.txt`, private test `ctrl_q12_grace_by_period`, run in the lane's copy **with the new
Q1 rule**; in today's firmware at 6 and 7 ms the old Q1 rule latches INTERNAL first, verifier; at 5 ms: 555 ms):

| Loop | Hip silent from 300 ms: SERVO_BUS after MOTOR_ENABLE | Hub motor silent from power-up: WHEEL_BUS |
|---|---|---|
| 5 ms | 555 ms | 505 ms |
| 6 ms | 558 ms | 504 ms |
| 7 ms | 560 ms | 504 ms |

The grace is time-based, so the 6.5 ms loop does not stretch it. The change: today a hip that answers and then goes
silent at 300 ms is not reported until 555 ms; with "first answer ends the grace" it would be about 350 ms. Not
implemented or measured here.
**Firmware:** `safety.cpp` R23: a per-device "answered since power-up" flag; grace only until it is set.
**Bench gate:** 20 power-ups, slowest first answer under 250 ms. **Test:** `fix_p08_r23_hub_silent_and_hip_grace`
changed to expect about 350 ms.

## Q22. What the limits checksum must cover

**Decision: accept.** `realtime_controller.limits_checksum` (new).

**Today** (`cross_check.py --only limits_outside_crc`, private build with revision C limits): the checksum covers
motion 32 of 32 figures, safety 63 of 63, **reflex 0 of 12, link 0 of 16, poses 0 of 37, bodies 0 of 9**; JOINT_LIMITS
leaves out each joint's hard min, hard max and rest angle. The 50 figure groups outside it do match between the build
and limits.json, but on a robot nothing would show if they did not.

**The second checksum must also cover:**
1. Joints: hard min, hard max, rest angle (8 joints).
2. Poses: hip sit, stand, tall; body pitch sit, stand, tall; neck rest; tuck, preen left, preen right, knock (five
   joints each).
3. Body: Glide wheel radius and track (they turn mm/s into motor rpm and yaw into wheel speeds).
4. Reflex: battery persistence and clear level, held and tilt clear times, servo silent time, motor-enable-off delay,
   hip pose tolerance, pick-up acceleration, neck soft torque, worst-case sit figures, thermal hysteresis.
5. Link: loop period, servo bus, state and sensor periods, answer deadline and time-out, retries, brain-alive low
   time, heartbeat gap, boot and retry times, duplicate window, log rate, joint-move and light limits.
6. Revision C wheel rules: arc yaw cap and wheel rule, slope mode (on and off angles and times, speed, spin, brake),
   reverse rule (allowance, heading tolerance, back-off speed, no-allowance back-off on or off), travel poses,
   back-off by pose.
7. Revision C cliff: the trigger distance of each of the six sensors in each pose, stale-reading time.
8. Revision C knock: approach angle, torque cap, contact lag, reach tolerance.
9. Firmware timing figures that this lane makes spec figures: loop design limit and window, sit arrive margin, wheel
   mismatch speed and time, transmit-blocked time, power-up grace.

**How:** HELLO_ACK reports `limits_ext_crc32`: CRC-32 (zlib) over today's 308 bytes followed by the figures above as
little-endian integers in the order of a new read-back message LIMITS_EXT. The spine computes it **at boot from the
constants it was built with** (not a stored number), so a hand-edited header shows. The brain computes the same from
its own limits.json.

**On a mismatch:** the brain takes no lease on wheels, hips or neck and refuses every motion tool; eyes, lights and
voice keep working; it tells the owner in one sentence that the body's safety settings do not match, and logs both
checksums. The spine is unaffected and keeps enforcing its own figures. A development build may override only with the
hardware jumper fitted.

**Packages:** protocol 2.1 (field, message, vectors); firmware (`gen_headers.py` emits the table; boot-time CRC; a test
of the mm/s-to-rpm conversion; plant pitch from geometry in `sim_hal`, as the review asked); brain (`link.py`: compare
with its own value, not only with the spine's read-back; `Body` refuses); integration (`cross_check.py` coverage must
read 100 % in every group). **Test:** the review's own case: a build from a limits.json with tall body pitch 0 must give
a different `limits_ext_crc32` and the brain must refuse a lease.

## Q24. Telemetry the differential test needs

**Decision: accept, host and simulated builds only** (`realtime_controller.host_build_telemetry`). Required:
1. SIM_INPUT "stalled" bit per joint (position frozen, load 100 %), for R4 stall detection.
2. SIM_INPUT "stale" bit per cliff sensor (Q4, Q9).
3. SIM_STATUS: torque cap in force per joint (permille), every state period: compares the knock N1 cap (136 for the
   whole descent) and the neck-soft cap (150).
4. SIM_STATUS: light state (pattern, colour, time left). (Reconcile: moved from STATUS, which the chip build also sends.
   SIM_STATUS is a new message.)
5. SIM_STATUS: stop kind and brake rate in force (2.0 / 1.8 / planned / slowing), slope-mode flag, retrace allowance
   left (revision C rules the two controllers must agree on).
**Test:** integration differential scenarios: stall on N1 at the cap, knock on a surface 10 mm high, every light
pattern, slope mode on and off, cliff stop with back-off; both controllers within one tick. No hardware, no cost.

---

## Observations for the merge lane (outside this lane, not changed)

- MASTER_SPEC.md (candidate) braking row still says "Losing floor confirmation above 0.20 m/s ... comes down to
  0.20 m/s"; `wheels.stop_kinds` in spec.json says 0.15. The prose is stale.
- `protocol/gen_vectors.py` refuses the candidate (`range_wheel_move_yaw_over_cap`).

## What I did not do

- Nothing on hardware. The 6.5 ms loop is an estimate from bit rates, not a measurement.
- I did not implement slope mode, the arc rule or travel poses in firmware. Slope mode was imitated by a build with the
  brake at 1.8 m/s2 everywhere; arcs and spins by commanding the speeds the rules allow.
- Q4's and Q12's changed rules, Q5's side-row back-off and Q22's second checksum were not implemented or tested; only
  the figures and calculations above.
- The TCP runs drive TALL (the old scenario); I did not rewrite `brain_lost.py` for standing.
- No slow-hip case combined with brain lost at 7 ms (Q2 says it misses the deadline by design).
- Real-model spend: **USD 0.00** (no model calls).
