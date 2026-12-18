# Simulation (`sim/`): how to apply this bundle and rebuild the generated outputs

All paths are relative to `robot/`. "Py-sim" is the Python environment with MuJoCo 4.0.1, numpy, scipy, matplotlib and pytest
(here: `scratchpad/cadenv/bin/python`, first on `PATH` so that `python` is Py-sim). Set `MUJOCO_GL=egl`. `media.py` also needs
`ffmpeg`. Run every heavy command at low priority (`nice -n 19`), one at a time. Total run time here: about 2 h 45 min
(4 shared cores).
The pinned package list of Py-sim (the same environment as Py-cad) and its install lines: `../PREPARED-OUTPUTS.md`, "Tools a landing team must install".

## 0. Before you start

1. Revision C design files are installed (APPLY step 1): `sha256sum design/spec.json` prints
   `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059`. Every simulation script reads `design/spec.json` at run time.
2. The official `sim/` has not moved since this bundle was made:
   ```sh
   sha256sum -c design/rev-c/apply/sim/base.sha256 | grep -v ': OK$'     # prints nothing
   ```
   `base.sha256` lists the 92 files under `sim/` of the base copy (`__pycache__` left out). Checked against the official tree on
   2026-12-16 06:32 UTC: 0 lines not OK (`logs/sim_official_vs_base.log`). If a line prints, look at that change first.
3. Keep the revision B desk-edge sweep for the comparison plot (step 3 deletes `sim/results/`):
   ```sh
   cp sim/results/edge_sweep.json /tmp/edge_sweep_revB.json
   sha256sum /tmp/edge_sweep_revB.json      # 0027e16f4e483040affa8765dece3392322a97693d386ee19b28bd3ceaf4a998
   ```
   The same file is in this bundle: `data/edge_sweep_revB.json` (same sha256).

## 1. Apply the diff (under 1 s)

**`sim.diff` replaces the five `patch` lines of APPLY step 4.** It already contains `proposals/dyn_sim.diff`,
`auditfix_sim.diff`, `closeout_sim.diff`, `finalfix_sim.diff` and `recheck_sim.diff` (G1), plus this install's own changes:
`media.py`, `plot_revc.py`, `report_text.py`, `README.md`, `SPEC_ISSUES.md`, `VERIFICATION.md`. Do **not** also apply the five
proposal diffs: the patches would be applied twice and fail.

```sh
patch -p1 --dry-run < design/rev-c/apply/sim/sim.diff     # 18 "checking file sim/..." lines, exit 0
patch -p1           < design/rev-c/apply/sim/sim.diff     # 18 "patching file" lines, exit 0
```

Expected: exit 0 both times, no `.rej` or `.orig` files. Files: `README.md`, `SPEC_ISSUES.md`, `VERIFICATION.md`,
`exp_glide.py`, `known_conflicts.py`, `make_report.py`, `media.py`, `report_text.py`, `run_all.sh`, `simlib.py`,
`tests/test_claims.py`, `tests/test_lowmu.py`, and new `derive_dyn.py`, `exp_revc.py`, `plot_revc.py`, `revc_claims.py`,
`tests/test_stamp.py`, `tests/test_report_explanations.py` (close-body lane, 2026-12-17). `sim.diff` sha256
`29b6bdd0abe0fcab2905f12aec8de3c6b1ab51f753989d29987b78306935f92e` (284,317 bytes, 18 files; close5-body lane, 2026-12-17; was
`fc5b2cf8...` (280,296 bytes) after the close-body lane and `249eda4b...`, 17 files, before it).
Tested on a fresh copy of the base with the design step applied (`../design/design.diff`): dry run and apply exit 0, the 29
text files equal the working tree (`logs/sim_bundle_test.log`). Tested again on 2026-12-17 (close-body lane) on a fresh copy of
the base after APPLY steps 0 and 1, `cad.diff` and `drawings.diff`: dry run and apply exit 0, 18 files, the `sim/` text tree
equals the close-body private copy (`logs/close_body_fresh_proof.log`). Tested again by the close5-body lane (2026-12-17) the same
way with the bundle as it is now: dry run and apply exit 0, 18 files, the `sim/` text tree equals the close5-body private copy
(`logs/close5_body_fresh_proof.log`). The APPLY route (the five proposal diffs) gives the same tree
except the six files of this install named above (same log).

## 2. What changed beyond APPLY step 4 (all text; no simulation input)

- `plot_revc.py`: its "rev B" curves read `results/edge_sweep.json`, which after the revision C run is a revision C file
  (0.15 m/s, six sensors). It now reads `results/edge_sweep_revB.json` (or `RISHA_REVB_EDGE_SWEEP`) and stops with exit 1 if
  that file is stamped with another revision.
- `media.py`: the desk-edge and threshold clips read the speed from the spec (were a typed 0.20 m/s); the edge and spin clips
  use the spec's cliff beam; the job `reverse_glancing` renders the revision C retrace into `reverse_glancing_edge.mp4` (the
  founder page's clip name); the revision B free-reversing clip is the extra job `reverse_glancing_revb`.
- `report_text.py`: the title and "Read this first" heading name the spec revision (were a typed "revision B"); one "In short"
  line on the revision C motion rules; the media list; two knock sentences.
- Close-body lane (2026-12-17, body check B4): `report_text.py` writes an explanation for each information-only disagreeing
  row from the row itself, its source and the spec rule that refuses or changes the move (`explain_row`; before, 24 of the 32
  rows read "No explanation written yet"), and on revision C builds "In short" from the Revision C rows (`results/revc_*.json`)
  instead of the older sweeps. New `tests/test_report_explanations.py` (3 tests). `README.md` and `VERIFICATION.md` (new
  section 0) record it. No simulation input, result or figure changed.
- Close5-body lane (2026-12-17, body re-check B104): three wording fixes in `explain_row` (rows 4 and 5 quote the 18 mm stern
  lead as what the spec states; rows 16 to 18 say standing slides first and sitting later, 10.25 / 13.00 / 15.00 degrees from
  `results/lowmu_tilt.json`; the parked pose-change rows say the robot was placed 14.99 mm from the edge). One new test in
  `tests/test_report_explanations.py` (now 4). `README.md` (52 passed) and `VERIFICATION.md` (new section 0, the current record)
  record it. No simulation input, result or figure changed; 7 rows of `SIM_REPORT.md` reworded.

## 3. Rebuild the generated outputs (in this order)

```sh
export MUJOCO_GL=egl
cd sim && rm -rf results && mkdir results && nice -n 19 ./run_all.sh > run_all.log 2>&1; echo $? && cd ..     # 1
cd sim && nice -n 19 python derive_dyn.py results/derived_dyn.json && cd ..                                  # 2
cp /tmp/edge_sweep_revB.json sim/results/edge_sweep_revB.json                                                # 3a (or data/edge_sweep_revB.json)
cp design/rev-c/evidence/dyn/results/revc_spin_65_slope7_rejected.json sim/results/                          # 3b
cd sim && nice -n 19 python plot_revc.py results/edge_margins.png results/spin.png && cd ..                  # 3c
rm sim/results/edge_sweep_revB.json sim/results/revc_spin_65_slope7_rejected.json                            # 3d
cd sim && nice -n 19 python media.py glide turn cliff spin_edge reverse_glancing knock threshold stills && cd ..   # 4
rm -f sim/run_all.log sim/MUJOCO_LOG.TXT                                                                     # 5 (not tracked)
```

| # | Command | Run time here | Expected result (this run; log in `logs/`) |
|---|---|---|---|
| 1 | `run_all.sh` | 9,665 s (2 h 41 min) at `nice -n 19` | exit 0. Models 2522.0 g (Glide), 2379.0 g (roll-up), 2639.9999 g (Wade). `revc_claims: 143 rows, 1 safety rows disagree`. `wrote SIM_REPORT.md: {'agrees (exceeds rating)': 1, 'agrees': 214, 'disagrees': 32, 'not comparable': 25}; safety rows disagreeing: 1 listed with a proposal, 0 unlisted; stale list entries: 0; missing results: none`. `spec stamp: 0 of 52 results run with other spec values or unstamped`. `48 passed, 2 xfailed` in this run (`run_all.txt`, `report_summary.txt`); with this bundle's four report tests it prints **`52 passed, 2 xfailed`** (pytest alone on the same results, 2026-12-17: `logs/sim_close5_body.log`; the run itself was not repeated; 51 passed with the close-body lane's three, `logs/sim_close_body.log`) |
| 2 | `derive_dyn.py` | under 2 s | exit 0; 156 numeric values (`derived_dyn.json`): forward 15.5, depth rule 16.2, depth fault 12.2, reversing (retrace) 17.5, arcs 17.9 (17.5 on slopes), spin 15.2 level / 13.0 slopes; brake 2.48 level, 2.139 at 7 deg; held slope 14.0 / 12.0 / 9.25 deg; knock held 7.74 N, impact 8.39 N (`named_figures.txt`) |
| 3 | `plot_revc.py` | under 2 s | exit 0, "wrote results/edge_margins.png", "wrote results/spin.png". By eye: every revision C (blue) point above the dashed 15 mm line (forward) and 10 mm line (reversing); the orange revision B curve falls to 12.5 mm at 88.75 deg (`edge_margins.revC.png`). Without 3a the script stops with exit 1 (`plot_fix.log`) |
| 4 | `media.py ...` | 193 s | exit 0; 7 clips 70 to 260 KB with poster JPEGs, 6 stills (`media_sim.txt`, `media_stills.txt`; sha256 of the clips: `media_sim.sha256`) |

Other figures to compare (APPLY step 4): `grep -c "spec's 45 ms\|spec assumes 45" sim/SIM_REPORT.md` prints 0; the G1 sentence
"45 ms edge-to-brake (the even-loop sampling figure; the 60 ms runs cover the spec's 55 ms worst case)" is on **line 16**, not
15 (this bundle adds one line above it); the one safety row that disagrees is the bench-gated back-off with no retrace
allowance, 8.6 mm against 10 (C-22); pose changes on a 6.9-degree desk: tall to sit 7.84, tall to stand 8.94, stand to sit
12.76 mm, no falls; rising slope 16.66 mm. A difference over 0.5 mm (0.05 for margins) must be explained before going on.
The model is deterministic: this run equals the final-fix lane's on every number (42,892 JSON leaves compared, 37 differ,
all run times or G1 wording; `results_vs_finalfix.txt`).

## 4. Outputs the repository tracks, and where the finished ones are

Tracked and generated (not in `sim.diff`): `sim/results/` (54 JSON, 15 PNG; `glide_025.json` and `glide_025.png` are no
longer made and go away with `rm -rf results`), `sim/models/*.xml` (4), `sim/SIM_REPORT.md`, `sim/media/` (clips, posters,
stills; `wade_squat_sim.*` unchanged), `sim/wade_rl/smoke_test_result.json`. Not tracked (`.gitignore`): `__pycache__/`,
`.pytest_cache/`, `MUJOCO_LOG.TXT`.

The finished outputs of this run (instead of running step 3 again, only if `sim/` and `design/spec.json` are byte-identical
to this bundle's result, and then `python make_report.py` must print "spec stamp: 0 of 52 ..."):
- `scratchpad/revc/close5-body/sim-outputs-revC-close5.tar.gz` (3,253,730 bytes; sha256 `2807154223509a8f87d3d32ef74887e4543742b4c211869ff31a8552b7c9effc`;
  97 file entries (no directory entries; `tar` makes the folders); holds `results/`, `models/`, `media/`, `SIM_REPORT.md`,
  `wade_rl/smoke_test_result.json`; unpack inside `sim/`). It is the earlier
  `scratchpad/revc/close-body/sim-outputs-revC-close.tar.gz` (sha256 `fe24c61b...`) and
  `scratchpad/revc/install-body/sim-outputs-revC.tar.gz` (sha256 `858fff21...`) with the report regenerated by the close5-body
  lane: 96 of the 97 files are the same bytes, `SIM_REPORT.md` is new (`214767d5...`; it was `1f189933...` in the close-body
  archive). With either earlier archive, run `python make_report.py` after unpacking: it rewrites `SIM_REPORT.md` to the same bytes;
  per-file sha256 in `logs/sim_generated.sha256` (97 files; the paths are relative to `sim/`, so run
  `cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256`, unlike the cad and drawings lists, which run from `robot/`);
- the same archive, byte for byte, in the repository since 2026-12-17: `design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz` (sha256 `28071542...`, 3,253,730 bytes; if the scratch copy is gone, use the step 10 fallback in `../PREPARED-OUTPUTS.md`);
- the working tree itself: `scratchpad/revc/close5-body/robot/sim/` (the earlier `scratchpad/revc/close-body/robot/sim/` and
  `scratchpad/revc/install-body/robot/sim/` have older reports);
- the seven clips and posters for the founder page: `scratchpad/revc/install-body/media/sim/`.
The generated `SIM_REPORT.md` (close5-body regeneration) is also in `logs/SIM_REPORT.revC.md` (for reading).
