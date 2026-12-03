# Dynamics and safety review of the simulation (sim/) and the revision B safety limits

Reviewer: independent dynamics and safety review, 2026-12-03. Everything below was run on a private copy
(`<scratch>/review-body/dyn/robot`, where `<scratch>` = `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad`)
with the provided Python environment, every heavy job under `nice -n 19`, one at a time. Reviewer scripts are in
`<scratch>/review-body/dyn/work/`. Nothing in `robot/` was changed except this file.

What reproduced: `run_all.sh` in the copy gives a SIM_REPORT.md identical to the committed one and every
`results/*.json` byte-identical (89 rows: 60 / 20 / 1 / 8; 22 tests pass). Halving the time step (1 ms to 0.5 ms)
moves the desk-edge margins by at most 0.6 mm. A 50 % weaker left wheel motor, the 0.85 N-m listing motor and tyre
friction 0.2 on a level desk keep every straight-line case on the desk. Forward arcs at 0.20 m/s with 65 deg/s of
turn (32 edge placements) stay at 15.9 mm or more. Five "agrees" rows hand-checked: stop from 0.20 m/s with 45 ms
= 9.0 + 10.0 = 19.0 mm; 0.25 m/s on a 72 mm wheel = 66.3 rpm; tail speed 1.134 rad/s x 0.160 m = 0.181 m/s;
wheel load from moments about the tail (com x 5.8, tyre 60.0, tail -100.3 mm) = 8.13 N; pitch-over
9.81 x (60.0 - 5.8) / 89 = 5.97 m/s2. All agree.

Helper used by most runs: `work/xcliff.py` re-uses `exp_glide.cliff_run` unchanged except: a larger desk (so the
robot can meet an edge at a glancing angle), an optional cone-shaped sensor beam, optional tilted gravity, optional
yaw while driving, and it also records the smallest margin reached during the stop.

---

## D1 (blocker, sim): reversing at a glancing angle leaves 1 mm; the worst-case search never tried it

- Claim contradicted: spec `safety_limits.cliff.worst_case_basis` and `min_axle_to_edge_mm_reversing` (simulated
  worst 10.1 mm "every approach"); SIM_REPORT "the robot stopped on the desk in every simulated case ... the tightest
  margin is reversing: 10.1 mm". The search covers reversing only square-on and at 30 degrees, forward only at
  0, 45 and 70 degrees.
- Evidence (builder's own model and rules, stand pose, design and hard-cap mass, friction 0.5 and 1.0, three
  sampling phases, 12 runs per row; `work/run1.json`, `work/run2.json`):

  | Reversing at 0.05 m/s, edge angle | 0 | 30 | 60 | 70 | 72.5 | 75 | 77.5 | 80 | 85 |
  |---|---|---|---|---|---|---|---|---|---|
  | worst wheel centre to edge (mm), rule 10 | 10.0 | 22.7 | 29.3 | 16.9 | **9.2** | **1.5** | **1.0** | **3.2** | **7.6** |

  | Forward at 0.20 m/s, edge angle | 70 | 75 | 80 | 85 | 87.5 |
  |---|---|---|---|---|---|
  | worst (mm), rule 15 | 20.0 | 18.3 | 16.2 | **14.2** | **13.1** |

  Cause, by hand: reversing nearly along an edge, the right drive wheel (x 60, y -72 mm) leads the stern sensors
  (x -118, y +-28). The first sensor to see the drop is the bow sensor (x 100, y -84), only 12 mm outboard of the
  wheel centre and 40 mm *behind* it in the direction of travel: 12 x sin 77.5 - 40 x cos 77.5 = 3.0 mm, the
  simulated 1.0 to 3.2 mm. In the tall pose the same case ends at **-1.7 mm** (wheel centre past the edge, D2).
- Reproduce: `cd <scratch>/review-body/dyn/work && nice -n 19 <python> run2.py` (about 3 min; rows `rev_75`, `rev_77.5`).
- Suggested fix: sweep every approach 0 to 90 degrees in 2.5 degree steps forward and reverse, every pose, before
  quoting a worst case. Hardware: add a cliff sensor outboard and behind each drive wheel, or forbid reversing
  except straight back along the path just driven (and say what the spine does when a turn ends near an edge).

## D2 (blocker, sim): reversing in the tall pose leaves 6.0 mm; tall reversing was never simulated

- Claim contradicted: reversing worst 10.1 mm (rule 10); "stern lead 18 mm" (`stability.sensor_lead_mm`).
- Evidence: in the tall pose the stern sensor beam lands 13.1 mm behind the tail-wheel centre (standing 15.2 mm,
  sitting 18.0 mm), because the body pitches 12.7 degrees nose up (`work/probe_geom.py`). Reversing square-on at
  0.05 m/s, tall: worst **6.0 mm** (5.2 mm during the stop). At 77.5 degrees, tall: **-1.7 mm** (`work/run7.json`).
  The cliff worst-case list in `exp_glide.cliff()` and `lowmu_cliff()` reverses only in "stand"; the forward cases
  include tall.
- Reproduce: `nice -n 19 <python> run7.py` (rows `tall_0`, `tall_77.5`); `nice -n 19 <python> probe_geom.py ../robot/sim`.
- Suggested fix: add tall to the reversing worst case; either refuse reversing in tall or lower the reverse cap
  for tall; state the stern lead per pose (18.0 / 15.2 / 13.1 mm) instead of 18 mm.

## D3 (blocker, sim + design): the slope "first failure" figures are 0.5 to 1.1 degrees too high; the factor of 2 at friction 0.5 is false

- Claim contradicted: spec `safety_limits.slope.first_failure_by_friction_deg` 14.0 / 12.0 / 10.0 at friction
  0.5 / 0.4 / 0.3, "The factor of 2 to the 7 degree rule holds at floor friction 0.5 and above"; SIM_REPORT
  "first failure ... 14.0 degrees", "2.0x".
- Evidence: the tilt table ramps the slope at 3 deg/s and calls a failure only when the heading has moved
  2 degrees, so it reports the angle after the slide has started. Holding the builder's own model (tall, side
  slope, contact-centre, wheels locked) at a fixed slope for 5 s (`work/slopehold.py`):

  | friction | holds at | slides at (moves in 5 s) | spec |
  |---|---|---|---|
  | 0.3 | 8.75 deg (0.3 mm) | **9.0 deg (501 mm, 88 deg of yaw)** | 10.0 |
  | 0.4 | 11.0 deg | **11.5 deg (744 mm)** | 12.0 |
  | 0.5 | 13.0 deg | **13.5 deg (941 mm)** | 14.0 |

  Independent hand calculation (`work/slopehand.py`; tyre loads and centre of mass from the settled model; the
  omni tail wheel gives no side force, so the tyres carry all the side force, the roll moment and a yaw couple
  W sin(theta) x (x_tyre - x_com) / track): first slide 8.9 / 11.4 / 13.3 degrees (tall) and 9.2 / 11.8 / 14.1
  (stand). Ratio to the 7 degree rule at friction 0.5: 13.3 / 7 = 1.9, not 2.0; at 0.3: 1.27, not 1.43.
  `tests/test_lowmu.py::test_slope_first_failure_at_low_friction_matches_spec` uses the same ramp, so it cannot
  catch this.
- Reproduce: `nice -n 19 <python> slopehold.py` and `... slopehold.py '[[0.4,[10.5,11.0,11.5]]]'`;
  `<python> slopehand.py`.
- Suggested fix: find the threshold with held angles (bisection) or subtract the detection lag; restate the
  figures (about 9 / 11 / 13 degrees); either lower the rule or drop the "factor of 2 at 0.5" sentence.

## D4 (major, sim): the cliff sensor is modelled as a zero-width ray; a real beam can cost 6 to 13 mm

- Claim contradicted: every desk-edge margin (20.1 / 17.4 / 10.1 / 16.6 mm). The spec gives no beam width
  ("looking straight down"); the model is one ray (`gen_mjcf.py` rangefinder per cliff site).
- Evidence: the same runs with the beam as a 25 degree or 15 degree cone (17 rays), where the sensor still reports
  the desk while any part of its spot is on the desk (nearest return wins, as a single-zone time-of-flight sensor
  reports the strongest return), worst over both masses and three phases, friction 0.5 (`work/run3.json`):

  | case (rule) | ray (model) | cone 15 deg | cone 25 deg |
  |---|---|---|---|
  | forward square, 0.20 m/s (15) | 26.0 | 19.2 | **13.2** |
  | forward 70 deg (15) | 20.0 | **12.5** | **6.8** |
  | depth-sensor fault, 0.25 m/s (10) | 17.4 | 10.9 | **4.9** |
  | reversing square (10) | 10.0 | **4.7** | **1.2** |

  If the sensor only gives up when half the spot is off the desk, the margins equal the ray model except
  reversing (7.6 mm). The real behaviour lies between; the spec's 0.5 mm per 10 ms sensitivity does not cover it.
- Reproduce: `nice -n 19 <python> run3.py`.
- Suggested fix: put the sensor's field of view and its partial-edge behaviour in the spec as an assumption; model
  the cone in the sim; add a bench test that drives a sensor slowly over an edge and records where it reports
  "no floor" relative to its axis, at 22, 48 and 70 mm height.

## D5 (major, sim + design): the knock impact passes 12 N whenever the surface is 10 mm higher than the spine thinks

- Claim contradicted: knock impact 6.5 N (limit 12 N), held 6.4 N (limit 8 N); the fault row "the spine enforces it"
  marked "not comparable".
- Evidence: the knock profile moves "at the normal caps to the knock pose with the bill tip 10 mm above the surface"
  and the surface rule accepts a surface "within 10 mm of the knock pose's reach". In `knock_tap` the move to 10 mm
  above is at half the N1 cap (75 deg/s, not the normal cap) and the force is not recorded during it. Adding a plate
  under the bill (surface higher than the spine's estimate) and recording force in every phase (`work/knockx.py`):

  | surface higher by | move speed | peak impact | held |
  |---|---|---|---|
  | 0 mm | half cap / full cap | 6.5 / 6.4 N | 6.4 N |
  | 5 mm | half cap | 8.6 N | **8.4 N (limit 8)** |
  | 10 mm | half cap (model) | **22.6 N** | 8.3 N |
  | 10 mm | full cap (profile) | **36.7 N** | 8.1 N |
  | 12 mm | full cap | **42.6 N** | 7.8 N |

  The held force goes over 8 N because the press target is 3 degrees past the *expected* contact; with N1 at its
  0.48 N-m cap the held force is about 8.1 to 8.6 N, so the cap alone does not keep it under 8 N.
- Reproduce: `nice -n 19 <python> knockx.py`.
- Suggested fix: start the slow final approach at least 10 mm plus the depth sensor's error above the surface
  (say 25 mm), keep N1 at the 0.48 N-m cap for the whole descent, end the press on measured contact (servo load)
  not on the expected angle, and add the surface-error cases to the knock experiment and a test.

## D6 (major, sim): on a gentle down-slope with a slippery floor the desk-edge margins fall below the rules

- Claim contradicted: SIM_REPORT 1b "the edge margins hardly change on a slippery floor, because the brake rule
  (2.0 m/s2) asks for less grip than even friction 0.3 gives"; low-friction rows 17.4 / 10.1 mm.
- Evidence: the drive tyres carry only 66 % of the weight (the tail wheel rolls freely), so braking at 2.0 m/s2
  needs friction 0.26 on the level (with load transfer) and about 0.37 on a 5 degree down-slope. Gravity tilted
  toward the edge, worst of both masses and three phases (`work/run5.json`, `work/run6.json`):

  | down-slope, friction | forward 0.20 (15) | depth fault 0.25 (10) | reversing 0.05 (10) |
  |---|---|---|---|
  | 5 deg, 0.3 (day-one rated slope) | 21.7 | 11.4 | **9.6 (8.9 during)** |
  | 7 deg, 0.3 (the stop-and-sit slope) | 17.8 | **5.2** | **8.5** |
  | 9 deg, 0.3 (before the 0.5 s rule acts) | **10.2** | **slides off the desk** | **3.7** |
  | 7 deg, 0.4 | 25.3 | 16.9 | **9.7** |

- Reproduce: `nice -n 19 <python> run6.py`; `run5.py` rows `down5_*`.
- Suggested fix: run the edge worst case on slopes up to the 7 degree rule at friction 0.3; either lower the speed
  caps when the IMU reads a down-slope, or state that the low-friction margins are for level floors only.

## D7 (major, sim): the report text cannot change when the results do; the knock has no test

- Claim contradicted: VERIFICATION.md "'Disagrees' rows are results"; the report's "In short" section and the
  figures in its prose look generated but are fixed text in `report_text.py`.
- Evidence: in a second copy (`dyn/teeth`) I set the forward cap to 0.35 m/s, the yaw cap to 90 deg/s and the knock
  final approach to 150 deg/s in the copy's spec.json, ran `exp_glide.py cliff lowmu_cliff spin_edge knock`, pytest
  and `make_report.py`. Tests: 4 failed (all in test_lowmu: lowmu_cliff and spin_edge) - good. But the knock
  impact of 18.0 N (limit 12) fails no test, and SIM_REPORT.md then says in its table "Rows: 52 agrees ...
  16 disagrees" and "Edge stop ... fails in 2 of 17 cases", while its "In short" still says "89 claims ... 60 agree
  ... 8 disagree. None of the 8 is a safety problem", "the robot stopped on the desk in every simulated case",
  section 1 "worst 20.1 mm", section 2 "held 6.4 N, impact 6.5 N".
- Reproduce: `cd <scratch>/review-body/dyn/teeth/sim && sed -n 8,22p SIM_REPORT.md; grep -n "Rows:\|fails in" SIM_REPORT.md`;
  `grep -n "60 agree\|6.4 N\|20.1" report_text.py`.
- Suggested fix: build every number in the prose from results/*.json; make make_report.py exit non-zero when a
  safety row disagrees; add tests for the knock rows and for the `cliff` claims (not only lowmu_cliff).

## D8 (minor, design): the brake margin drops to 2.0 on the rated 5 degree slope and 1.88 at 7 degrees

- Claim contradicted: `stability.brake_margin` 2.38, rule at least 2.0, stated without a slope condition.
- Evidence: the builder's step pitch-over test (`_tilted_sim`, 1 s, tail unloaded 30 ms) with the slope added
  (`work/pitchslope.py`): tall pose tail lifts under a step brake of 4.75 m/s2 on the level (reproduced),
  4.0 m/s2 on a 5 degree down-slope (margin 2.00) and 3.75 m/s2 at 7 degrees (margin **1.88**); standing hard-cap
  mass 5.0 / 4.25 / 4.0.
- Reproduce: `nice -n 19 <python> pitchslope.py`.
- Suggested fix: state the margin at the 7 degree slope rule, or cap the brake rate when the IMU reads a down-slope.

## D9 (minor, sim): margins are measured after the robot settles, not at its closest point

- Claim contradicted: reversing worst 10.1 mm against the 10 mm rule (and the other margins).
- Evidence: the wheel overshoots and rolls back a little after the stop (the wheel speed loop's integral term).
  Smallest margin during the stop versus the reported resting margin, builder's worst cases (`work/run5.json`):
  reversing 9.3 vs 10.0 mm (hard-cap mass 9.2), forward square 23.5 vs 26.0, depth fault 14.8 vs 17.4.
  The reversing case therefore already goes under the 10 mm rule during the stop.
- Reproduce: `nice -n 19 <python> run5.py` (rows `baseline|*`, field `during`).
- Suggested fix: report the minimum over the whole stop; say so in `worst_case_basis`.

## D10 (minor, sim): three "not comparable" rows are comparable

- Evidence: "Reflex sit from tall at 45 deg/s 0.963 s" - spec `brain_heartbeat.sit_budget_ms.hips_tall_to_sit_at_45_deg_s`
  is 958 ms (agrees). "Same at revision A's 90 deg/s 9.49 mm" - spec `tail_swing_simulated_mm.worst_at_90_deg_s_revision_A`
  9.5 and rule 10 (disagrees with the rule). "Knock fault case ... 18 N" - spec `knock.impact_force_max_N` 12
  (disagrees); the reason given, "the spine enforces it", is the point under test (see D5).
- Reproduce: `grep -n "not comparable" robot/sim/SIM_REPORT.md`; compare with the spec keys above.
- Suggested fix: compare them, so a regression shows up in the counts.

## Not done

Rounded or chamfered desk edges, edges met during stand-up or sit-down, a 5 N shove near an edge, centre of mass
moved 10 mm, mass +10 % beyond the hard cap, bill-cap stiffness beyond 3x, servo overshoot and stall torque at full
battery in the knock, and the low-friction depth-rule (0.25 m/s with confirmation) on slopes. The IMU slope
detection itself is not modelled (known); D6 shows what happens before it acts.
