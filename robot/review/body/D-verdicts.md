# Verdicts on the dynamics findings D1-D10 (sim package and the design limits)

Independent verification of the findings in `D-findings.md`. Everything was re-run in a fresh private copy
(`scratchpad/review-body/v-dyn/robot`, made from `/home/user/Car/robot` without results or media). The reviewer's
scripts were not used. The new scripts are in `scratchpad/review-body/v-dyn/work`:

- `vclf.py`: a separate desk-edge test rig. It uses a 4 x 6 m desk, places the edge for each approach angle so that
  the first wheel or sensor spot starts 30 mm (reversing) or 100 mm (forward) from it, and applies the spine's
  sampled cliff rule (10 ms samples, 5 ms latency, 2 readings, 20 ms reaction, 2.0 m/s2). Sensing is either the
  model's own ray or a cone worked out by hand. It can tilt gravity to simulate a slope, and it records both the
  closest point during the stop and the margin after the robot settles. Worst case over design and hard-cap mass,
  friction 0.5 and 1.0 (or 0.3), and three sampling phases (12 runs).
  Baseline check: it gives forward 25.6, 70 deg 20.0, depth fault 17.5 and reversing 10.2 mm. The builder's figures
  are 25.6 / 20.1 / 17.5 / 10.1, so the rig agrees with the builder's model.
- `vslope.py` (held slope), `vknock.py` (raised plate under the bill), `vpitch.py` (step brake on a slope).
- `teeth/`: a copy of sim and design with the knock final approach set to 150 deg/s, used for D7.

Machine: shared, every run under `nice -n 19`, one at a time. Nothing in the sim package's `SPEC_ISSUES.md` or
`VERIFICATION.md` describes any of D1-D9 at the size reported. B3 there covers only the 10.1 mm square-on reversing
margin and the 45 ms timing.

| id | verdict | severity | one line |
|---|---|---|---|
| D1 | confirmed | blocker | Reversing at 75-77.5 deg leaves 1.0-1.5 mm; forward at 85-87.5 deg leaves 13-14 mm |
| D2 | confirmed | blocker | Tall reversing: 6.0 mm square-on, -0.8 / -1.7 mm at 75 / 77.5 deg |
| D3 | confirmed | major | Held slope fails at about 9 / 11.5 / 13-13.5 deg, not 10 / 12 / 14 |
| D4 | partly | major | A beam spot costs 6-11 mm going forward, but only 0.7-2.5 mm when reversing (the reviewer said 5-9) |
| D5 | confirmed (smaller peaks) | major | A surface 8-10 mm higher than expected gives 12-26 N impacts during the fast move |
| D6 | confirmed | major | At friction 0.3 on a 7 deg down-slope: depth fault 6.2 mm, reversing 8.4 mm; at 9 deg the depth-fault case falls |
| D7 | confirmed | major | Report prose is fixed text; an 18 N knock fails no test and the summary still says "8 disagree" |
| D8 | confirmed | minor | Step-brake margin 2.00 at 5 deg and 1.88 at 7 deg down-slope (tall) |
| D9 | confirmed | minor | Closest approach during the stop is 0.9-2.7 mm closer than the settled margin |
| D10 | partly | minor | Two of the three rows could be compared and they agree; the knock fault row is a fault case, not a hidden failure |

## D1: confirmed, blocker

Reproduced with my own rig (stand pose, worst of 12 runs, wheel or tail-roller centre to the edge after the stop):

| Reversing 0.05 m/s, angle | 0 | 30 | 60 | 65 | 70 | 72.5 | 75 | 77.5 | 80 | 82.5 | 85 | 87.5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| margin (mm), rule 10 | 10.2 | 22.8 | 29.3 | 29.7 | 16.8 | 9.2 | **1.5** | **1.0** | 3.2 | 5.4 | 7.7 | 9.8 |
| sensor that fired | stern | stern | stern | stern | stern | stern | stern | bow | bow | bow | bow | bow |

Forward at 0.20 m/s: 0 deg 25.6, 45 deg 26.6, 70 deg 20.0, 75 deg 18.2, 80 deg 16.3, 82.5 deg 15.2, 85 deg **14.2**,
87.5 deg **13.1** mm (rule 15). Nothing fell.

Second method, from the geometry alone. Reversing at angle a, the bow sensor is 40 cos a - 12 sin a ahead of the
drive wheel along the edge normal. That is -3.0 mm at 77.5 deg: the wheel reaches the edge before that sensor does.
The stern sensors sit 28 mm inboard of the drive wheels, so they help only up to about 72 deg.

The spec's `worst_case_basis` lists only reversing at 0 and 30 deg and forward at 0, 45 and 70 deg, yet calls them
"every approach". The headline reversing figure of 10.1 mm is therefore false: the true worst is about 1 mm. That
leaves no room for the sensor timing that the spec already says is unverified.

Fix: sweep 0-90 deg in 2.5 deg steps, forward and reverse, in every pose (package). Then a design change, which
needs spec.json: a cliff sensor outboard of and behind each drive wheel, or a rule that allows reversing only along
the path just driven. Restate `edge_stop_margin_mm.reversing_worst` and `worst_case_basis` in spec.json.

## D2: confirmed, blocker

Stern sensor spot behind the tail-roller centre, from the settled model: sit 18.0, stand 15.2, tall 13.1 mm (the
spec says 18 mm for every pose). Outboard 28.0 mm in every pose.

Tall reversing at 0.05 m/s, worst of 12 runs: square-on **6.0 mm** after settling (5.2 mm during the stop),
30 deg 19.2, 70 deg 13.8, 72.5 deg 6.5, 75 deg **-0.8**, 77.5 deg **-1.7** (wheel centre past the edge), 80 deg 1.0,
85 deg 6.5 mm. The rule is 10 mm. The model did not fall, but a wheel centre past the edge is the spec's own
definition of tipping.

`cliff()` and `lowmu_cliff()` reverse only in the stand pose. Nothing in the spec or MASTER_SPEC.md forbids
reversing in tall.

Fix: needs spec.json. Either forbid reversing in tall or give tall its own lower reverse cap, state the stern lead per
pose, and add tall to the reversing worst case in the package.

## D3: confirmed, downgraded to major

My held-slope runs (tall pose, side slope, wheels locked, gravity ramped over 1 s, then held 5 s):

| friction | holds at | slides at |
|---|---|---|
| 0.3 | 8.75 deg (0.07 deg of yaw) | 9.0 deg (88 deg of yaw, 502 mm) |
| 0.4 | 11.0 deg | 11.5 deg (748 mm) |
| 0.5 | 13.0 deg | 13.5 deg (991 mm) |

With a longer hold (3 s ramp, 15 s hold), friction 0.5 slides even at **13.0 deg** (447 mm), and friction 0.3 at
8.75 deg creeps 0.34 deg. Second method: the builder's own `tilt_run` at a slower 0.5 deg/s ramp gives 9.15 deg
(0.3) and 13.4 deg (0.5), against 10.0 and 14.1 at the 3 deg/s ramp.

So the spec's 10 / 12 / 14 deg are about 1 deg high. The ratio to the 7 deg rule at friction 0.5 is about 1.86-1.9,
not 2.0. The test tolerance (±1 deg, same ramp) cannot catch this.

Severity is lowered from blocker to major. The 7 deg stop-and-sit rule still stays below every failure (1.25 times
at friction 0.3), so nobody is put at risk. What is wrong is a stated spec figure and the "factor of 2" sentence.

Fix: needs spec.json (`first_failure_by_friction_deg`, `first_failure_simulated_deg` and the `basis` text). In the
package, find the threshold with held angles (bisection with a 10 s or longer hold) and make the test use that.

## D4: partly, major

The effect is real, but its size depends entirely on the beam width and on how the sensor reads a spot that is
partly on the desk. The spec states neither. My cone model: the sensor reports the desk while any part of its spot,
of radius range x tan(half angle), is on the desk.

| case (rule) | ray | 7.5 deg half angle | 12.5 deg half angle |
|---|---|---|---|
| forward square 0.20 (15) | 25.6 | 19.0 | 15.0 |
| forward 70 deg 0.20 (15) | 20.0 | **13.8** | **9.2** |
| depth fault 0.25 (10) | 17.5 | 11.5 | **7.5** |
| reversing square 0.05 (10) | 10.2 | **9.5** | **7.7** |

The forward losses (6-11 mm) are about what the reviewer reported. The reversing losses do not match: the stern
sensors are only about 22 mm off the floor, so their spot is small, and they cost 0.7-2.5 mm, not the reported 5.3-8.8
mm (4.7 / 1.2 mm). With a "half the spot off the desk" rule the result equals the ray model, as the reviewer says.

Even so, a 15 deg (full angle) cone already breaks the 15 mm rule for the 70 deg forward approach.

Fix: needs spec.json for an assumed field of view and a partial-edge behaviour as a stated assumption. Model it in
the package. Bench-measure the edge position at which the sensor reports "no floor", at the bow and stern heights
of each pose.

## D5: confirmed (with smaller peaks than reported), major

My rig adds a 80 x 80 mm plate of height h under the bill. It sets the soft-cap tip stiffness before the move and
records the force in every phase. The move to "10 mm above the expected surface" is made at the builder's half
speed (0.5) or at the full normal cap (1.0):

| plate h | move speed | peak during the move | press peak | held |
|---|---|---|---|---|
| 0 | 0.5 | 0 | 6.5 N | 6.45 N |
| 5 mm | 0.5 | 0 | 8.6 N | **8.44 N** (limit 8) |
| 8 mm | 0.5 | **12.4 N** | 8.3 | 8.28 |
| 10 mm | 0.5 | **18.1 N** | 8.3 | 8.24 |
| 10 mm | 1.0 | **26.3 N** | 8.1 | 8.14 |
| 12 mm | 1.0 | **30.3 N** | 7.9 | 7.85 |

The reviewer reported 22.6 / 36.7 / 42.6 N. My peaks are lower, but the conclusion is the same. The spec's
`surface_rule` accepts a surface up to 10 mm off the expected reach, and the slow final approach is also exactly
10 mm. So a surface at the edge of the tolerance is hit at the normal caps, with the 0.48 N-m cap not yet applied.
The impact limit (12 N) is exceeded from about 8 mm of error. The held limit (8 N) is exceeded by about 0.4 N at
5 mm, because the 3 deg press is set from the expected contact angle.

Fix: needs spec.json for the knock profile. Start the slow approach at 10 mm plus the depth-sensor error (for example
25 mm), apply the 0.48 N-m cap for the whole descent, and end the press on measured contact. In the package, add
surface-error cases and a test.

## D6: confirmed, major

Gravity was tilted toward the edge, friction 0.3, design and cap mass, three phases:

| down-slope | forward 0.20 (15) | depth fault 0.25 (10) | reversing 0.05 (10) |
|---|---|---|---|
| 0 | 25.6 | 17.5 | 10.2 |
| 5 deg (rated) | 21.4 | 12.0 | **9.6** (9.0 during) |
| 7 deg (rule) | 17.6 | **6.2** | **8.4** |
| 9 deg | **10.0** | **fell** | **2.9** |

Control run: at 7 deg with friction 0.5 and 1.0 the margins are unchanged (17.6 and 10.0). So the problem comes from
low friction and a down-slope together. That contradicts SIM_REPORT 1b, "the brake rule asks for less grip than even
friction 0.3 gives", which is true only on a level floor.

The 9 deg row is beyond the 7 deg stop-and-sit rule, so the IMU should prevent it. The 5-7 deg rows are inside the
permitted envelope and break the rules.

Fix: either a spine rule that lowers the speed caps on a measured down-slope (needs spec.json), or state in the spec
and the report that the low-friction margins hold on level floors only. In the package, run the edge worst case on
down-slopes up to 7 deg at friction 0.3.

## D7: confirmed, major

`make_report.py` substitutes only `{{TABLE}}` and `{{COUNTS}}`. Everything else, "In short" included, is fixed text
in `report_text.py`. Its docstring says the text is hand-written, but nothing checks that the text agrees with the
table.

In `teeth/` I set `knock.final_approach_n1_deg_s` to 150 and ran `exp_glide.py knock`, then pytest, then
`make_report.py`. The impact came out at 18 N (limit 12), the tip speed at 0.334 m/s (limit 0.025) and the worst
contact case at 24.1 N, all "disagrees". The table counts moved to 57 / 11. Even so, **22 tests passed**, and
"In short" still said "60 agree ... 8 disagree. None of the 8 is a safety problem", and section 5 still said
"held 6.4 N, impact 6.5 N".

The tests cover only `test_gen` and `test_lowmu` (lowmu_cliff, lowmu_tilt, spin_edge claims). They do not cover the
knock rows or the main `cliff` claims. I did not repeat the reviewer's speed-cap and yaw-cap variant; the knock
variant is enough to show the test gap.

Fix (package only): generate every number in the prose from results/*.json, make `make_report.py` exit non-zero when
a safety row disagrees, and add tests for the knock and cliff claims.

## D8: confirmed, minor

My script settles the robot on a slope (friction 1.5, wheels held), then steps the braking load in 0.25 m/s2 steps.
The result is the first step at which the tail roller is unloaded for 30 ms or more:

| pose, mass | level | 5 deg down | 7 deg down |
|---|---|---|---|
| tall, design | 4.75 (2.38) | 4.00 (**2.00**) | 3.75 (**1.88**) |
| stand, hard cap | 5.00 (2.50) | 4.25 (2.12) | 4.00 (2.00) |

As a hand check, the slope adds about g sin(theta) to the braking load: 0.85 and 1.20 m/s2.
`stability.brake_margin` 2.38 has no slope condition, and the rule is at least 2.0.

Fix: needs spec.json. State the margin at the 7 deg rule slope (1.88), or cap the brake rate on a measured
down-slope.

## D9: confirmed, minor

From the same runs, closest point during the stop against the settled margin: reversing 9.3 against 10.2 (9.0
against 9.6 on a 5 deg slope), forward square 23.1 against 25.6, depth fault 14.8 against 17.5 mm.

The square-on reversing case drops under the 10 mm rule during the stop. Severity stays minor because the
difference is 1-3 mm. The geom position is the wheel centre, which moves with the hip compliance, so part of the
overshoot is the body rocking rather than the contact point travelling.

Fix (package, plus the `worst_case_basis` wording in spec.json): report the minimum over the whole stop and say so.

## D10: partly, minor

- Reflex sit 0.963 s: the spec has `sit_budget_ms.hips_tall_to_sit_at_45_deg_s` = 958 and
  `simulated_sit_from_tall_s` = 0.96. It could be compared, and it agrees.
- Spin at 90 deg/s, 9.49 mm: the spec has `tail_swing_simulated_mm.worst_at_90_deg_s_revision_A` = 9.5. It could be
  compared against that figure and agrees. Against the 10 mm rule it fails, but 90 deg/s is not a permitted speed in
  revision B, and the spec documents this (tail_swing_rule: 0.95 mm closed form at 90 deg/s).
- Knock fault case, 18 N: this is a fault case (the spine fails to apply the final-approach speed limit), and the
  12 N impact limit is stated for the normal profile. Labelling it "not comparable" with that reason is honest, not
  hidden. The real gap is D5 and D7.

Fix (package only): compare the first two rows against their spec figures, so that a regression changes the counts.

## What needs spec.json and what is package-only

- Needs spec.json: D1, D2, D3, D4 (sensor assumption), D5, D6 (rule or scope statement), D8, and D9 (wording only).
- Package only: D7, D10. Each of the others also needs package work (sweeps, tests, report text).
