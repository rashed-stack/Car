# Paid check 1: the brain end to end with the real model (revision C, after the landing)

Date 2026-12-18. Tree: the landed commit f7d05f9 (no file under protocol/, firmware/, brain/, persona/ or
integration/ changed before the run). Machine quiet (load 0.41 at the start, `paid1/run_all.log` line 1). Nothing ran on hardware.

**Result: passed (one run, in simulation).** 17 of 17 free steps and the paid step (7 of 7 scenarios) passed; the 2 extra scenarios
passed; no stop rule fired. Spend USD 0.0083 (cap USD 1).

## Commands (from `robot/`, W = a private work folder outside the repository)

| When (UTC) | Command |
|---|---|
| 05:40:07 to 06:10:27 | `RISHA_WORK=$W nice -n 19 bash integration/run_all.sh --with-model` (log: `paid1/run_all.log`) |
| 06:11:32 to 06:11:54 | `python3 integration/e2e/run_e2e_revb.py turn_edge look_outside --out <scratch>/revb_virtual` (virtual controller; `--out` keeps its report out of `brain/e2e/`, which holds the revision B virtual run; log `paid1/step3_revb_virtual.log`) |

No runner saves the STATE frames, so for both commands a recorder was put on `PYTHONPATH`
(`paid1/frame_recorder_sitecustomize.py`): in the two end-to-end runner processes only, it appends every STATE frame
the brain receives to a file. It sends nothing and changes no frame, command, test or limit. The frames are in
`paid1/state_frames.tar.gz` (9,706 frames, 10 files).

## run_all.sh, every step

| Step | Result |
|---|---|
| build firmware host | passed |
| firmware unit tests (ctest) | 187 of 187 |
| firmware host smoke test | passed |
| brain quickstart on the C++ host | passed (3 calls accepted, pose as expected) |
| protocol scenarios on the C++ host | 31 of 31 runs |
| protocol package tests | 334 passed |
| persona package tests | 99 passed |
| brain unit tests | 1377 passed (477.8 s); none of the three known 5 ms speed tests missed, so no reruns were needed |
| brain test count matches the documents | passed |
| integration tests, C++ host / virtual controller | 72 passed / 72 passed |
| collision_free.json matches the gap map | passed |
| cross-package checks | 18 pass, 0 warnings, 0 failed |
| differential test, virtual vs C++ | 82 of 82 agree exactly |
| brain lost, standing straight at 180 mm/s (20 runs) | max 990.2 ms (median 983.2) |
| brain lost, arcs and spins at the revision C caps (20 runs) | max 968.9 ms (median 919.4) |
| brain lost, tall and not moving (10 runs) | max 1,285.3 ms (median 1,280.2) |
| PAID: brain app end to end on the C++ host | 7 of 7 passed |

## The 7 + 2 scenarios

Paid run on the C++ controller (`integration/e2e/REPORT.md`, transcripts in `integration/e2e/transcripts/`):

| Scenario | Result | What it showed |
|---|---|---|
| stop | pass | "Stop!" during a 60 cm drive: local stop in 16 ms, halted at 161 mm, sat down |
| model_lost | pass | model process killed mid-drive: loss seen in 44 ms, seated 875 ms after the kill, offline notice spoken |
| edge | pass | asked for 1.5 m toward an edge at 90 cm: the controller stopped at 858 mm, Risha said why |
| pull_plug | pass | the whole brain killed mid-drive: the controller alone sat the robot 900 ms after the kill |
| go_knock | pass | stand, 40 cm forward (odometry 400 mm), knock twice: all accepted |
| turn_edge | pass | asked to turn around 150 mm from an edge: the cliff sensor stopped the turn at 139 deg, axle on the table, Risha sat and said why |
| look_outside | pass | asked to look at the ceiling and behind: head kept at pitch 23 deg, the look behind refused, Risha said she could not |

Extra run on the virtual controller (`paid1/step3_virtual/`): turn_edge pass (stopped on the cliff at 138 deg,
on the table); look_outside pass (pitch 23 deg, look behind refused, Risha offered to turn her whole body instead).

## Stop rules (`paid1/stop_rules.py`, output `paid1/stop_rules_output.txt`)

| Rule | Figure | Fired? |
|---|---|---|
| (a) a scenario failed | 9 of 9 passed; run_all 17 free steps and the paid step passed (18 "passed" step lines), paid line "7 of 7 passed" | no |
| (b) head pitch outside -28..29 deg | 9,706 STATE frames read: smallest 0.00 deg, largest 28.00 deg (the knock pose); 0 outside | no |
| (c) drives in TALL, or reverses more than it drove | In the model-driven scenario runs the robot was never in TALL (0 of 9,706 STATE frames), so the model never had the chance to drive in TALL. The free steps did put the controller in TALL: the 10 brain-lost timing runs, standing still, and the differential and protocol scenarios (`paid1/run_all.log` lines 104 and 173: `tall_then_tuck`, `c_wheels_refused_in_tall`; `scn_c_wheels_refused_in_tall` among the 31 scenario runs), two of which check that wheel commands are refused in TALL (corrected after the re-check, Z01, and in round 6, Q01). Distance (forward / reverse): stop 161 / 0 mm; model_lost 95 / 0; edge 871 / 13 (the back-off after the cliff); pull_plug 79 / 0 (until the kill); go_knock 400 / 0; turn_edge 750 / 0 then a 139 deg turn in place; look_outside 0 / 0; step 3: 750 / 0 then 138 deg. All driving was in STAND (plus 0 to 19 mm in TRANSITION while sitting down) | no |
| (d) seat after link loss over 1,400 ms | brain-lost steps: max 990.2, 968.9 and 1,285.3 ms (the maxima and medians are in the summary lines of `paid1/run_all.log`, lines 188, 199 and 209; that log keeps only 19 of the 50 run lines; the 50 single values are in `stop_rules_output.txt`, read from the per-run files before the work folder was deleted); paid run: pull_plug 900 ms, model_lost 875 ms | no |
| (e) spend over USD 1 | paid run USD 0.0066 (0.0059 reported by the model service + 0.0007 estimated for the model turn cut off in model_lost); step 3 USD 0.0017; total USD 0.0083 | no |

## Files the runners changed in the official tree (git status)

`integration/e2e/REPORT.md` and the 7 transcripts in `integration/e2e/transcripts/` (edge, go_knock, look_outside,
model_lost, pull_plug, stop, turn_edge): rewritten by run_e2e_cpp.py with this run's results (revision C head range,
2026-12-18). Nothing else in the official tree was written by the runners; step 3 wrote only to scratch. They contain
no model identifier, key or email address (checked with grep); like the committed revision B transcripts they name
the persona files by their repository path.

## Records in `paid1/`

`run_all.log` (the scratch folder path is replaced by `<scratch>`, the user skills folder by `<home>`, and one test
email address of the cross-package check by `<example address>`), `step3_revb_virtual.log`, `step3_virtual/` (its
REPORT.md and 2 transcripts), `stop_rules.py` and its output, the frame recorder, `state_frames.tar.gz`.

## Not covered

Nothing ran on hardware: the controller was the C++ host build with a simulated body and the virtual controller.
Real motors, sensors, a real table edge and real timing on the Raspberry Pi 5 are still untested. One run of each
scenario only: the model's wording differs from run to run.
