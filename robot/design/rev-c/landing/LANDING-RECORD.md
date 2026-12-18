# Landing record: revision C on the official files (2026-12-18)

**In short.** Revision C is now in all ten parts of the robot's official files. Every step of `apply/LANDING.md`
(steps 0 to 13) ran on the real tree and every result came out as the guide promises. No test missed, not even the
three brain speed tests that often miss on this machine. Nothing was bought, nothing ran on a robot, and no paid model
was called: the landing cost USD 0. Computer time: 56 minutes (03:40 to 04:36 UTC), most of it the whole-robot check
(29 minutes) and the brain tests (8 minutes). The changes are not committed yet: the lead commits them.

- Date: 2026-12-18. Base checks 03:40:58 UTC; step 13 ended 04:36:25 UTC. Machine load 0.1 to 0.9 (4 cores).
- Commit before the landing: `5c0721920528e628973e55ab05d0ee1517d252a0` (tree clean before step 0).
- Script and log: `landing.sh` (every command, in order) and `landing.log` (every output, a date line before each block).
  Kept beside them: `brain_pytest.log`, `run_all.log`, `draw_make.log`, `draw_check.log`, `docs_bom.log`, `check_docs.log`,
  `test_check_docs.log`, `git_status_after.txt`, `PROGRESS-landing.md`.

## The ten bundles (sha256 first 8 / files / bytes; all checked before step 0)

design 2f0bc504 / 8 / 773,108; protocol 8ba071ea / 13 / 339,546; firmware 48755390 / 36 / 321,412; brain 3b852c28 / 51 /
450,043; persona 230713a8 / 18 / 70,231; integration 19277d19 / 20 / 301,872; cad 6d6cf242 / 17 / 134,653; drawings
b3e7bc70 / 8 / 33,171; sim 29b6bdd0 / 18 / 284,317; docs 3cff3594 / 23 / 339,188. Also: poses_brain.diff 1c6a0dbc,
expressions.diff c10f744c, persona_STOP_DESIGN.diff 83682a9a; archives cad 8a45a1ba, sim 28071542.

## Step by step

| Step | Guide promised | What came out |
|---|---|---|
| 0 base checks | only the named lines | design: the six named `FAILED` lines (budgets.py 161860a3, report 04c2e479), no cache lines (caches present); cad, drawings, sim: nothing; docs: exit 0; protocol, firmware, brain, integration: nothing; persona: the two round 4 files |
| 1 design | 229807 bytes, 129 steps; 583 PASS, 5 WARN, 0 FAIL; spec 7c9fa276 | the same; MASTER_SPEC 7dde1882, budgets.py 161860a3, report 04c2e479; grep nothing; four backups made |
| 2 protocol | 13 files; 379 vectors; 9dc2e59b / 75e0e796; up to date; selftest ok; 334 passed | the same (334 passed in 8.55 s) |
| 3 firmware | 36 files; build ok; ctest 187 of 187; smoke passed; 93 of 93 | the same (sanitizers on; ctest 36.6 s) |
| 4 brain | 2, 3, 51 files; 13 expressions; 1377 passed; doc_counts quiet; quickstart line | the same; **1377 passed** (468.1 s), no timing miss; doc_counts exit 0 |
| 5 persona | 18 files (cp line skipped); nothing left over; PASS three times; 99 passed | the same (99 passed, 122.3 s) |
| 6 integration | 20 files; collision_free matches; run_all ALL PASSED (or only the named 5 ms misses) | 20 files; matches; **ALL PASSED** (04:00:48 to 04:29:33): ctest 187, 31 of 31 scenario runs, protocol 334, persona 99, brain 1377, integration 72 and 72, cross-package 18 pass 0 warnings 0 failed, **differential 82 of 82 agree**; paid step skipped |
| 7 cad | 17 files; 3 sha256; 155 of 155 OK; 32 pass, 1 WARN, 0 fail | the same; repository archive used (PREPARED-OUTPUTS.md); the guide's comparison against the private trees also ran: exit 0 (install-body and install-body-check) |
| 8 drawings | 8 files; revision C; make_all exit 0, 67 parts; 155 passed, 0 failed, 0 warnings | the same; width "spec 204, CAD 204.4" |
| 9 sim apply | revision B sweep kept 0027e16f; 18 files | the same |
| 10 sim results | 97 of 97 OK; stamp 0 of 52; 52 passed, 2 xfailed | the same; repository archive used; comparison with the private tree also exit 0; SIM_REPORT.md rewritten byte for byte |
| 11 docs | 23 files; 19 risks; bom --check 0; RESULT: PASS (1026 / 232 / 74 / 38); 68 passed | the same (68 passed in 34.6 s) |
| 12 final | budgets PASS; founder page check exit 0; drawings 155; docs PASS; run_all as step 6 | the same |
| 13 finish | budgets PASS; four backups gone | the same; no `.rej` or `.orig` anywhere |

**Losing the brain sat the robot down** within at most **989.7 ms** standing at 180 mm/s (20 runs), **969.1 ms** in
arcs and spins (20 runs) and **1,282.5 ms** tall (10 runs); the limit is 1,400 ms. **Timing misses:** none, so nothing had
to be run alone. No limit, speed or time budget was changed or widened; no test was skipped.

## Not run

- The paid checks of step 14 (they wait for their own go-ahead); `run_all.sh` skipped its paid step.
- Anything on hardware: every result is from tests, simulation and the 3D model on this computer.
- The 32-minute 3D model rebuild and the 2 h 45 min simulation sweep: the prepared outputs kept in the repository were
  used and checked file by file (155 and 97 files), as the guide allows.

## Things the lead should know

- `design/rev-c/spec.json` is now `7c9fa276...` (labelled "C"), not `9c21c9eb...`: step 1 labels it in place, and
  `design/REGENERATE.md` step 1 expects exactly that. The task text expected `9c21c9eb...`; the guide is followed.
- The persona bundle changes one file of a frozen set: `persona/evals/heldout_r7b/MANIFEST.sha256` (3 hashes of input
  files, the re-freeze record). No scenario file of heldout_r7, r7b or r8 changed. No command of the landing script
  opened `persona/evals/heldout_r9`, and every tree-wide command of the script left it out. But one persona test that the
  guide runs, `persona/tests/test_persona.py::test_no_model_ids_outside_config` (line 107), reads every `.md`, `.py`,
  `.json` and `.jsonl` file under `persona/`, so on the real tree it read the heldout_r9 files too (step 5 and inside
  `run_all.sh`). It passed, so it printed nothing from them. (Corrected after the audit, finding A01.)
- `drawings/REGENERATE.md` shows the grep result as `9:   "revision": "C",`; the file's line 9 is ` "revision": "C"`
  (last key). The file's sha256 is the promised `484d095f...`, so only the guide's text is off.
- `expressions.diff` no longer reverses cleanly: the persona bundle and `gen_expressions.py` change its files later, as
  the order intends. Every other bundle reverses cleanly (dry run), so each is fully applied.

## Strays (task item 5)

None found. `git status --short` lists 507 entries (435 changed, 2 deleted: `sim/results/glide_025.json` and `.png`, which
the guide says go away; 70 new entries: new code from the patches, new outputs, and this `landing/` folder; a new
folder counts as one entry, so counted file by file with `git status --short -uall` there were 81 new files, 12 of them
in this `landing/` folder). No `MUJOCO_LOG.TXT`,
no build folder, no stray log in the packages; caches (`__pycache__`, `.pytest_cache`) are ignored by version control.

## How to go back

Nothing is committed. The lead returns the official folders to commit `5c0721920528e628973e55ab05d0ee1517d252a0`
(for example by dropping the landing branch, or restoring those folders from that commit and removing the new files: 81 at the landing, counted file by file,
which `git status --short -uall` lists; the check pages added since are in `landing/` too).
The four revision B backups are gone after step 13, so version control is the only way back.

## Response to the checks (2026-12-18, fix round)

Both checks say **landed** (`CHECK-TWIN.md`, `CHECK-AUDIT.md`). I checked each finding against the official tree myself
(read-only commands; evidence and times in `PROGRESS-landing-fix.md`). All nine findings are correct. None shows a fault
in the landed files. No official file, test, limit, guide or bundle was changed in this round. No stray file was found,
so nothing was removed. No guide step was missing, so no step was re-run. Only this record was corrected (A01, A06).
Cost: USD 0, a few minutes of light computer work. Nothing ran on hardware; no paid model was called.

| Finding | Checked | What was done |
|---|---|---|
| T01 (step 0 prints 203 more lines on a copy made from version control) | True. The design `base.sha256` lists 203 files under `design/rev-b/cad/out` (172), `sim/results` (27) and `sim/models` (4). Version control ignores them (`design/rev-b/.gitignore`; `git ls-files` 0). On the official tree all 203 match (0 not OK), and none is newer than `ADOPTION.md`. `LANDING.md` lines 110-116 name only the 24 + 4 cache lines. | Not removed: they are older revision B outputs that the base list names, not something the landing made. Naming them in `LANDING.md` step 0 and `design/REGENERATE.md` is a guide edit: **left for the lead**. |
| T02 (drawings check passes even with old part views) | True as a weakness of the guide's main route, not of the landed tree. `cad/REGENERATE.md` line 95's second `tar` has no `-m`. This landing took the archive route (`tar -xzmf`) and printed "gen_views: 67 parts" (`landing.log` line 468, `draw_make.log` line 68). The official part views unzip to `c71e61a2...`, the same as the twin's. | Nothing to do on the tree. Adding `-m` to the guide and a drawings check that ties the part views to `cad/out/parts.json` are guide and check edits: **left for the lead**. |
| T03 / A04 (grep line in the drawings guide) | True. `apply/drawings/REGENERATE.md` line 20 shows `9:   "revision": "C",`; the file prints `9: "revision": "C"`; sha256 `484d095f...` as promised. Already noted above. | Guide text edit: **left for the lead**. |
| A01 (a persona test reads the unseen set) | True. `persona/tests/test_persona.py` lines 104-109 walk all of `persona/` and read every text file, heldout_r9 included. It is unchanged since commit `5c07219`. It passed and printed nothing. No other persona test walks the whole folder (the other `rglob`, `test_round4_harness.py` lines 415-416, is limited to `prompt_history` and the bundles). | Record corrected (section "Things the lead should know"). Excluding `evals/heldout_r9` in that test is a test change: **left for the lead** (note it in the commit message). |
| A02 (heldout_r7b manifest changed) | True. `git status` shows no change in heldout_r7 or heldout_r8. In heldout_r7b only `MANIFEST.sha256` changed (3 lines, written by `persona.diff`). The 3 new hashes match the landed files (`fa1d394a`, `504f278c`, `9feb22fd`). No scenario file changed. Already noted above. | Nothing changed. Accepting it is the lead's decision, in the commit message. |
| A03 (archive route used while the private trees existed) | True and harmless. The comparison blocks exited 0 and the scratch archive equals the repository archive (`landing.log` lines 409-415, 525-530). Re-checked now: 155 of 155 3D model files and 97 of 97 simulation files OK against the bundles' lists. | Not re-run: the main route would only rewrite the same bytes with older dates. |
| A05 (texts that still say "candidate") | True (e.g. `design/rev-c/FOUNDER_DECISIONS.md` line 5, `apply/LANDING.md` lines 10-11). | Another round handles these (generator and reviewed guide edits): **not done here**. |
| A06 ("70 new files") | True. 70 is the count of `git status --short` entries. Counted file by file there were 81 new files (69 outside `landing/`, 12 in it). Now there are 84, because of `CHECK-AUDIT.md`, `CHECK-TWIN.md` and `PROGRESS-landing-fix.md`. | Record corrected (sections "Strays" and "How to go back"). |

**For the lead's commit message:** A01 (a guide-run persona test read the unseen set's files; it passed, nothing shown)
and A02 (the heldout_r7b manifest's 3 re-freeze lines from `persona.diff`). **Still open, as before:** the paid checks
of step 14, anything on hardware, and the guide/test improvements T01, T02, T03, A01, A05.
