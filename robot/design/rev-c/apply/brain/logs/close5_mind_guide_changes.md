# Mind lane, closing round 5 (2026-12-17): numbers other texts now have to follow

For the guide engineer who works after the mind lane. Every number below comes from a command run in this round
(`design/rev-c/PROGRESS-close5-mind.md`; logs in this folder and `apply/integration/logs/close5_*`). Old value -> new
value. `design/rev-c/spec.json` is unchanged (`9c21c9eb...`; labelled "C" `7c9fa276...`).

## Counts

| What | Old | New | Where it is quoted today (not edited by the mind lane) |
|---|---|---|---|
| brain test suite | `1368 passed` (round 4.1; `LANDING.md` still says 1359) | **`1370 passed`** (558.8 s private copy, twice; 541.1 s in step 4 of the fresh landing) | `apply/LANDING.md` step 4 row (line 66, "1359 passed") and its proof table (line 233, and line 235 "brain 1359"); the docs bundle's `STATUS.md` brain line ("revision C, 1359 tests passed") and `docs/REGENERATE.md` line 62, `docs/REPORT.md` line 129 |
| brain README / VERIFICATION suite-count markers | `1368 passed in 535 s (2026-12-17)` | `1370 passed in 559 s (2026-12-17)` | read by `docs/check_docs.py` for STATUS.md |
| brain bundle mutations (`apply/brain/mutations.py`) | 104 of 104 (M1 to M104) | **111 of 111** (M1 to M111; M105 to M111 new) | |
| this round's own mutations (`close5/tools/r5_mut.py`) | | 7 of 7 caught (Z07, Z09, R01 to R05) | |
| protocol tests (`apply/protocol/REGENERATE.md`) | `333 passed` | `334 passed` (what `LANDING-MIND.md` and `LANDING.md` already say) | |
| protocol `vectors.json` (`apply/protocol/REGENERATE.md`) | `e272e8b8...` | `75e0e7969431812095f043153893992938a2934b8ce2f63ce040bb7432eb7abf` (as `LANDING-MIND.md` step 2 already said) | |
| firmware ctest, persona tests, integration tests, differential, cross-package | unchanged | 187 of 187; 99 passed; 72 and 72; 82 of 82; 18 pass, 0 warnings, 0 failed (fresh landing, below) | |

## Bundles

| Bundle | Old diff (sha256, bytes, files) | New diff (sha256, bytes, files) |
|---|---|---|
| brain `brain.diff` | `03c9fa3a05706581ed284aeddc673e6f407f5c9c1a7af5a90d9be2d1d38d9d7c`, 423,780, 51 | **`649aa1994f47250b92e574c2d05bf2197eade4857f07a2aa4672f39f70491e1b`, 434,247, 51** |
| persona `persona.diff` | `585e66102d7ee7485ab7816b13a499e6affa36ec073da1486fba6df2a75a9294`, 69,445, 18 | **`ec7122afaf47e11379560ce0329ff90f43a69a7e219e71b344160bb9be88d2ed`, 69,445, 18** |
| persona `persona_full_vs_base.diff` | `381c628068bfb5a944ddb07340f1f70b582355b5db05c507badc81544eba1842`, 76,013, 21 | **`722422414c8b17e22edf6cc9e12eec5957e675f931d70751ceb1a27dc9da2844`, 76,013, 21** |
| persona r7b MANIFEST record line of `brain/risha_brain/app/memory.py` | `ead606af...` | `b4ba14b2e9b94a30ad346523ee769f11fd4e80f13afd0609f72e64bb06dac4fe` (no scenario file changed) |
| firmware `firmware.diff` | `48755390...`, 321,412, 36 | unchanged |
| integration `integration.diff` | `19277d19...`, 20 | unchanged |
| protocol `protocol.diff` | `8ba071ea...`, 339,546, 13 | unchanged (only its REGENERATE and REPORT text) |
| brain `persona_STOP_DESIGN.diff` | `83682a9a...` | unchanged |

## Texts that changed meaning

- **The 5 ms brain speed tests (CHECK-MIND M503, rule 6).** `LANDING-MIND.md` steps 4 and 6, `apply/integration/REGENERATE.md`
  step 4 and the brain REGENERATE's newest figures now say: the three named tests (`test_round4_fixes2.py::test_n1_...`,
  `test_round4_fixes3.py::test_w3_...`, `test_round4_fixes4.py::test_r1_r2_...`) miss on this machine even when it is
  quiet, and on the revision B brain too (9 of 15 on B, 7 of 15 on C); never widened, never skipped; a run that fails
  only there (and at the count step with them) is the expected result here; run each failed one alone **5 times** (was
  3) and record the counts; any other failure is a real failure. `run_all.sh` therefore ends `ALL PASSED` **or** with
  only those failures. `apply/LANDING.md` still promises `ALL PASSED` in its step 6 row (line 68) and in line 159, and
  its timing table (lines 178 to 189) says the 5 ms tests miss "now and then" and to run them alone 3 times: these
  should follow.
- **New open item** in `LANDING-MIND.md` ("Open items for the owners"): the brain's owners decide where the 5 ms limit is
  meant to be measured (the Raspberry Pi 5).
- `LANDING-MIND.md` step 2 no longer says the protocol REGENERATE is older (they agree now).
- `LANDING-MIND.md`'s founder paragraph and proof section now describe this round's fresh landing (below).

## This round's fresh landing (`LANDING-MIND.md`, every ```sh block above the paid checks)

On a fresh copy of the base (`apply/integration/logs/close5_fresh_landing.log`, `close5_fresh_run_all.log`,
`close5_fresh_compare.log`): step 0 nothing printed; step 1 "229807 bytes, 129 steps", budgets "RESULT: PASS (no
failures; 5 warnings ...)", spec `7c9fa276...`; step 2 13 files, `limits.json` `9dc2e59b...`, `vectors.json`
`75e0e796...`, 334 passed; step 3 36 files, ctest 187 of 187, host smoke passed, 93 of 93 scenario runs; step 4 2, 3, 51
files, **1370 passed** (541.1 s), doc_counts exit 0; step 5 18 files, RESULT: PASS x3, 99 passed; step 6 20 files,
collision_free matches, `run_all.sh` **ALL PASSED** (brain 1370 in 544.0 s, integration 72 and 72, cross-package 18 pass
0 warnings 0 failed, differential 82 of 82, brain lost max 988.5 / 975.0 / 1,285.3 ms against 1,400 ms); step 7 budgets
PASS, backups removed. The landed tree equals the private copy in protocol, firmware, brain, persona and integration.
For `apply/LANDING.md`'s proof: the brain lost maxima of this run are 988.5 ms standing, 975.0 ms in arcs and spins,
1,285.3 ms tall.
