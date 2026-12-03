# Revision B apply progress (sim package)

Steps from the task (APPLY.md step 6). Mark each done when finished.

- [x] 1. Sources copied from design/rev-b/sim; lowmu experiments adopted with tests; spec path points at design/spec.json
- [x] 2. run_all.sh run; counts compared with the working copy
- [x] 3. SIM_REPORT.md regenerated (claim table, disagreements, low-friction section)
- [x] 4. Video clips re-rendered at revision B limits; spin-at-edge clip added; frames checked by eye
- [x] 5. README, VERIFICATION, SPEC_ISSUES updated (Revision B section, resolved marks)

## Notes
- Step 1 done: exp_glide, gen_mjcf (spec path -> design/spec.json), make_report, media, report_text copied from design/rev-b/sim.
  New: lowmu_cliff and lowmu_tilt experiments in exp_glide.py (plus spin at the yaw cap at friction 0.3/0.4), tests/test_lowmu.py,
  media.py: glide clip at 0.25 m/s, spin_edge clip, poster JPEGs, 3 MB check. Revision A sources backed up in scratch apply-work/sim-revA-backup.
- Baseline run_all.sh (before lowmu added to the report): 2505/2360/2640 g, 15 passed, 80 rows 51/20/1/8; claim table and every
  results/*.json byte-identical to design/rev-b/sim. lowmu alone: matches the audit (25.6/36.5/20.1/17.4/10.1/22.7 mm; 14/12/10 deg); spin at low friction 16.6 mm.
- Removed stale results/glide_035.* (revision A speed, no longer produced).
- Step 2 done (full run with lowmu): 2505/2360/2640 g; 22 passed; 89 rows: 60 agree, 20 not comparable, 1 exceeds, 8 disagree (the 80 baseline rows unchanged + 9 lowmu rows, all agree). Log in scratch apply-work/run2.log.
- Step 3 done: report_text.py rewritten parts (In short, 1b low friction, plain disagreements, clips, cannot-show). make_report.py rerun.
- Step 4 done: media.py run (all jobs); spin clip re-rendered at 115 mm / 90 deg, half speed, from above. Every clip under 0.25 MB with a .jpg poster.
  Frame sheets of every clip looked at: wheels on the surface, poses right, nothing apart. results/*.json still identical to the working copy.
- Step 5 done: README, VERIFICATION rewritten; SPEC_ISSUES items 1-9 marked, Revision B section B1-B3 added.
