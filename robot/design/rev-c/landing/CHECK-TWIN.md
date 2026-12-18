# Check of the landing: an independent twin landing and a file-by-file comparison (2026-12-18)

**In short.** I landed revision C a second time, on my own copy of the tree as it was before the landing (commit
`5c0721920528e628973e55ab05d0ee1517d252a0`), following `apply/LANDING.md` from step 0 to step 13 with my own script, and
then compared every file of the official tree with my copy. They are the same, except two files that carry the time they
were made (the drawings PDF and one zipped file of the drawings) and some old revision B output files that version control
does not keep. Every check came out as the guide promises, on my copy and, where it can be run without writing, on the
official tree too. No speed test missed. **Verdict: landed.** Cost: USD 0 and 51 minutes of computer time (04:39 to 05:30
UTC). No paid model was called (step 14 not run); nothing ran on a robot; the 32-minute 3D model rebuild and the 2 h 45 min
simulation were not re-run (the prepared outputs were used and checked file by file, 155 and 97 files).

## What I did

- Copy: `cp -a` of the untouched export `scratchpad/revc/stage3/base/robot` (no `persona/evals/heldout_r9`) to
  `scratchpad/revc/stage3/twin/robot`. I checked first that this export is the commit: the git blob hash of each of its
  5,947 files equals the commit's (`git ls-tree` against `git hash-object`, no difference). The guides and bundles inside
  the copy equal the repository's (`diff -rq` of `design/rev-c/apply`, exit 0).
- Script and log: `scratchpad/revc/stage3/twin/twin.sh` (one block per step, the guide's commands) and `twin.log`; also
  `brain_pytest.log`, `run_all.log`, `draw_make.log`, `draw_make2.log`, `draw_check.log`, `check_docs.log`,
  `test_check_docs.log`, `compare.sh`, `compare.log`, `official_light.log`, `PROGRESS-twin.md` (`scratchpad` =
  `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad`). Nothing was taken from the landing
  engineer's logs.
- Differences from the guide's text, all allowed by it: my own `B` and `W` (mode 700); the `/tmp` files of
  `cad/REGENERATE.md` section 4 and `sim/REGENERATE.md` section 0 item 3 put in my folder; step 5's `cp` line skipped
  (the copy is of the official tree); in step 3 the host process stopped by its process id instead of `%1` (a script has
  no job control). The private trees `install-body`, `close5-body` and the scratch archive still exist, so steps 7 and 10
  took the guide's main route (the comparison blocks, then `cad/REGENERATE.md` section 4 and the step 10 block with `$A`);
  the landing engineer took the repository archives (`PREPARED-OUTPUTS.md` fallback). Both routes give the same files (the
  hash lists, and the comparison below).
- Rule 5: `heldout_r9` was never opened, read or copied; every tree-wide command left it out (`diff -x heldout_r9`,
  `find -prune`, git pathspec `:!robot/persona/evals/heldout_r9`). One command counted the lines of the commit's file list
  that carry its path (`git ls-tree ... | grep -c`, result 10; no name printed, nothing read). The frozen sets heldout_r7,
  r7b and r8: no scenario file changed; only `heldout_r7b/MANIFEST.sha256` (3 hash lines), the re-freeze record that
  `persona.diff` itself carries, identical on both sides.
- Nothing was written in the official tree except this file; no test, generator or patch ran there. The read-only checks
  ran with `PYTHONDONTWRITEBYTECODE=1`; `git status` (without heldout_r9) gave 507 entries with the same hash before and
  after them.

## The comparison, file by file

`diff -rq -x __pycache__ -x .pytest_cache -x heldout_r9 -x landing /home/user/Car/robot <twin>/robot` (the only folder
named `landing` is `design/rev-c/landing`): exit 1, **5 lines**.

| Difference | What it is | Why |
|---|---|---|
| `Only in official: design/rev-b/cad/out` | 172 revision B 3D-model outputs (with its build cache) of the archived revision B design folder | Ignored by version control (`design/rev-b/.gitignore`: `cad/out/`), so the export from the commit has none. No landing step touches them: none is newer than `ADOPTION.md`, and all 203 files of the three folders match the design bundle's `base.sha256` on the official tree (0 lines not OK). Not a landing result. |
| `Only in official: design/rev-b/sim/models` | 4 revision B simulation models | Same (`sim/results/`, models likewise not kept); in the 203 above. |
| `Only in official: design/rev-b/sim/results` | 27 revision B simulation results | Same; in the 203 above. |
| `drawings/risha-drawing-set.pdf` differs | The drawing set PDF, rebuilt by step 8 on each side | Same size (2,574,693 bytes), same 15 pages; exactly 10 bytes differ, all inside the two date fields: official `/CreationDate (D:20261218043501+00'00')`, `/ModDate (D:20261218043501+00'00')`; twin `D:20261218052923`. A time stamp. |
| `drawings/views/partviews.json.gz` differs | The part line views, remade by step 8 ("gen_views: 67 parts") | Only bytes 5 and 6 differ, the gzip header's time (official 04:34:56 UTC, twin 05:29:19 UTC); unzipped both are `c71e61a2...`, byte for byte. A time stamp. |

Everything else is byte for byte the same, including every source file, the spec, the generated protocol and brain files,
every test, every hash list, every document, all 15 SVG sheets, all 30 PNG sheets and thumbnails, `drawings/check-report.json`,
the 155 3D model outputs and the 97 simulation outputs. No stray file, no `.rej`, `.orig` or `MUJOCO_LOG.TXT` on either side;
the four revision B backups are gone on both. So the official tree is revision C exactly as the bundles define it, and my
copy's test results stand for it.

## Light checks straight on the official tree (read-only)

| Check | Result |
|---|---|
| `design/spec.json` sha256 | `7c9fa276442d...` |
| `design/rev-c/spec.json` sha256 | `7c9fa276442d...` (labelled "C" by step 1, as `design/REGENERATE.md` step 1 promises; it was `9c21c9eb...` before step 1, as in my copy's step 0) |
| `budgets.py` (no `--save`) | exit 0, `RESULT: PASS (no failures; 5 warnings listed above)`, 583 PASS, 5 WARN, 0 FAIL |
| founder page `--check` | exit 0, "0 figures not found in spec.json", "page equals a rebuild from spec.json byte for byte" |
| drawings `check.py -v` | not run on the official tree, because it rewrites `drawings/check-report.json`; run on the twin: "155 passed, 0 failed, 0 warnings". The official `check-report.json` is byte for byte the twin's and reads 155 / 0 / 0 |
| `check_docs.py` | exit 0, `RESULT: PASS` (1,026 figures FAIL 0; 232 / 74 / 38, 0 mismatches) |
| four revision B backups | gone |
| `*.rej`, `*.orig` | none |

## My results beside the landing engineer's

| Step | Guide promises | Twin (this check) | Engineer (`LANDING-RECORD.md` and its logs) |
|---|---|---|---|
| 0 base | named lines only | design: the 6 named `FAILED` lines (`budgets.py` `161860a3`, report `04c2e479`), 24 cache lines, and 203 lines for the git-ignored revision B outputs (T01); cad, drawings: nothing; sim: 4 cache lines; docs exit 0; protocol, firmware, brain, integration: nothing; persona: the 2 named files | 6 named lines, no cache lines (caches present); rest the same |
| 1 design | 229807 bytes, 129 steps; 583/5/0; spec `7c9fa276` | the same; MASTER_SPEC `7dde1882`, `budgets.py` `161860a3` (262,596 bytes), report `04c2e479` (78,722 bytes) | the same |
| 2 protocol | 13; 379 vectors; `9dc2e59b` / `75e0e796`; 334 passed | the same (2.52 s) | the same (8.55 s) |
| 3 firmware | 36; ctest 187/187; smoke; 93/93 | the same (sanitizers on; ctest 33.40 s) | the same (36.62 s) |
| 4 brain | 2, 3, 51; 1377 passed | the same; **1377 passed** (472.25 s); doc_counts exit 0; quickstart "stood, glided, refused to drive in tall, sat" | 1377 passed (468.11 s) |
| 5 persona | 18; PASS x3; 99 passed | the same (122.78 s) | the same (122.30 s) |
| 6 run_all.sh | ALL PASSED | **ALL PASSED** (04:57 to 05:26 UTC, exit 0): ctest 187, 31 scenario runs, protocol 334, persona 99, brain 1377 (465.21 s), count step passed, integration 72 and 72, cross-package 18 pass 0 warnings 0 failed, **differential 82 of 82**, brain lost max **988.3 / 971.7 / 1,283.7 ms** (limit 1,400) | ALL PASSED; brain 1377 (471.04 s); 82 of 82; **989.7 / 969.1 / 1,282.5 ms** |
| timing misses | rule 4 | none of the three 5 ms tests missed, so none was run alone | none |
| 7 cad | 17; 155 OK; 32/1/0 | 17 files; three sha256 as promised; comparison `diff -rq` exit 0, `cmp` exit 0; 155 paths; 155 of 155 OK; "32 pass, 1 findings (WARN), 0 fail" | the same (archive route) |
| 8 drawings | 8; 67 parts; 155/0/0 | 8 files; `layout.json` `484d095f`, `s06_keel.py` `44d63d26`; first `make_all.py` exit 0 but without "gen_views" (T02), so as section 2 says `partviews.json.gz` removed and `make_all.py` run again: "gen_views: 67 parts", 15 pages, 15 sheets; `check.py -v` **155 passed, 0 failed, 0 warnings**, width "spec 204, CAD 204.4" | the same in one run |
| 9 sim apply | `0027e16f`; 18 | the same | the same |
| 10 sim results | 97 OK; stamp 0 of 52; 52 passed, 2 xfailed | comparison exit 0, `cmp` 0; archive `28071542` (scratch and repository copies identical); 97 of 97 OK; make_report 214 / 32 / 25 / 1, "1 listed with a proposal, 0 unlisted", **stamp 0 of 52**; SIM_REPORT.md `214767d5` before and after; **52 passed, 2 xfailed** | the same |
| 11 docs | 23; 19 risks; PASS; 68 passed | 23 files; bom 1376.84 OK, `--check` exit 0; 19 risks; **RESULT: PASS** (1,026 / 232 / 74 / 38); **68 passed** (31.97 s) | the same (34.64 s) |
| 12 final | all PASS | budgets PASS; founder exit 0; drawings 155; docs PASS | the same |
| 13 finish | PASS; backups gone | the same; no `.rej` or `.orig` | the same |

The engineer's figures that the comparison above can test (every file of the tree, the hash lists, the check reports) all
hold; the run-time figures (test times, brain-lost maxima) are their own runs and agree with mine within a few milliseconds
or seconds.

## Findings

- **T01 (minor, guide text).** On a copy made from version control, step 0's design base check prints 203 more
  "FAILED open or read" lines than `LANDING.md` step 0 names (it names 24 cache lines): the revision B outputs under
  `design/rev-b/cad/out`, `design/rev-b/sim/results` and `design/rev-b/sim/models`, which `design/rev-b/.gitignore` keeps out
  of version control but `base.sha256` lists. They are not install inputs, and on the official tree all 203 are OK. The
  guide should name them beside the cache lines.
- **T02 (minor, check strength).** On the guide's main route for step 7 (`cad/REGENERATE.md` section 4: `tar` from the
  private tree, which keeps the files' 2026-12-16 dates), step 8's first `make_all.py` does not remake the part views, and
  `check.py` still printed "155 passed, 0 failed, 0 warnings" on sheets made with the revision B part views (`draw_make.log`;
  the unzipped part views differed, `eba243c5...` before against `c71e61a2...` after). Only the guide's rule "the gen_views
  line must print" catches it; the drawings check itself does not. The landed tree is right (its part views equal mine after
  the rerun). The fallback route (`tar -xzmf`) avoids it. Suggest: give section 4 the `-m` too, and a drawings check that
  compares the part views with `cad/out/parts.json`.
- **T03 (nit, guide text).** `drawings/REGENERATE.md` section 1 shows `9:   "revision": "C",`; the file prints
  `9: "revision": "C"`. The file's sha256 is the promised `484d095f...`. (The engineer noted the same.)

No finding touches a limit, a safety rule, a test, a source file, a spec, a hash list or a document text. No limit, speed or
time budget differs from the bundles; no test was skipped, loosened or marked as expected to fail.

## Verdict

**Landed.** The official tree is revision C as the bundles define it: it equals an independent landing from the commit
before it, file by file, except time stamps and untracked revision B outputs that no step touches; every promised result
came out on the twin, and the checks that can run without writing pass on the official tree. Nothing is left to fix
before the lead commits; T01 to T03 are guide and check improvements for later. Still open, as before: the paid checks of
step 14, and anything on hardware.

The twin copy and its build folders were deleted after this check; the script and logs are kept in
`scratchpad/revc/stage3/twin/`.
