# The replay check after fix round 8 (round 6)

No model call, no network, no paid call. Written by the examiner of the unseen sets on 2026-12-19.

The question: the paid measuring of round 6 ran on commit 77c9ecf. Fix round 8 then changed the brain's house rule
(commit f432099). Would any decision of the brain in those measured runs have come out differently on the final tree?

How: two private copies of the repository were made with `git archive`, one from each commit (the brain, the
protocol, the spec and the persona package with the evaluation's settings: `owner_connectors.json`, `run.py`,
`config.json`; these three are byte-identical in the two commits). Every tool call the brain's policy decided in the
result files of r10 `after_r6/t1` and `t2`, r9 `live_r6/t1` and `t2` and the third smoke run was re-decided on both
copies with the real policy and the real question builder, the evaluation driver's own builders, and the speaker,
guest switch, remote session, spend state, crest, hour, stop hold and earlier approvals of that run.

Files (outputs name scenario ids, tools, argument keys and device ids only, never a scenario's words):

- `replay.py`: the script (extract, decide, compare, devicescheck, houseline; see its first lines).
- `replay_compare.out`: the counts per group, the method check, one line per house call, and the differences (0).
- `devicescheck.out`: the six `house_devices` answers of each copy against the answers the runs recorded (6 of 6).
- `houseline_77c9ecf.json`, `houseline_f432099.json`: hashes and lengths of the [house] line and of the
  `house_devices` answers of the evaluation household, owner and guest, switch on and off, and of the six calls the
  runs made. The two files are byte-identical.
- `equiv8_compare_rerun.out`: the fixer's equivalence script run again on the two copies; identical to the fixer's
  own output (613 synthetic call shapes, 8 different, all a play_media call with the media type "channel", S01).
- `plants.out`: two planted faults, both caught by the comparison.

The record is the section "After the measuring: fix round 8 and the replay check" of
`robot/design/rev-c/round6/PAID-R10.md`.
