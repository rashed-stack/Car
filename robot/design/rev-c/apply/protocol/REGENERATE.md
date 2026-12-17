# Protocol 2.1 install: commands in order, each with its expected result

Run from the repository's `robot/` folder, after `../design-mind/REGENERATE.md` (APPLY.md steps 0 and 1;
`design/spec.json` sha256 `7c9fa276...`). `base.sha256` lists every file of `design/`, `protocol/`,
`firmware/`, `brain/`, `persona/` and `integration/` in the base this diff was made against (before
step 0). Do not run any other step of APPLY.md 6: `protocol.diff` already contains
`mind_protocol.diff` and `finalfix_protocol.diff` (both change only `protocol/gen_limits.py`).

Checked again on 2026-12-17 (closing stage 2, round 5): every command below run in order on a fresh copy of the
base `design/` and `protocol/` after the spec step (`design/spec.json` `7c9fa276...`) gave exactly the results printed
here (`logs/close5_regenerate_run.log`). `vectors.json` and the test count are those of the integration lane's
re-made diff of 2026-12-16 (protocol `SPEC_ISSUES.md` C-8; REPORT "Integration lane update"); before it they were
`e272e8b8...` and 333 passed.

## 1. Check the base, then apply the diff

```sh
grep -E "  protocol/" design/rev-c/apply/protocol/base.sha256 | grep -v "__pycache__\|\.pytest_cache" | sha256sum -c --quiet
patch -p1 --dry-run < design/rev-c/apply/protocol/protocol.diff
patch -p1           < design/rev-c/apply/protocol/protocol.diff
```

Expected: the sha256 check prints nothing and exits 0 (23 files; Python and pytest caches are left out,
they change whenever Python runs). Dry run and apply exit 0 and patch these 13 files (text only):

`protocol/PROTOCOL.md`, `README.md`, `SPEC_ISSUES.md`, `VERIFICATION.md`, `gen_limits.py`,
`gen_messages.py`, `gen_vectors.py`, `ref_codec.py`, `tests/test_codec.py`, `tests/test_docs.py`,
`tests/test_generators.py`, `tests/test_revb.py`, and the new `tests/test_revc.py`.

## 2. Regenerate (left out of the diff: generated files)

These generated files are not in `protocol.diff`; the generators write them:
`protocol/limits.json`, `protocol/messages.json`, `protocol/MESSAGES.md`, `protocol/vectors.json`.
Also left out: `protocol/limits.revB.json` (written by step 0) and `__pycache__` folders.
No binary file changed.

```sh
cd protocol
python3 gen_limits.py && python3 gen_messages.py && python3 gen_vectors.py
```

Expected (`logs/proto_generators.log`):

```
wrote .../limits.json: 8 joints, 27 motion fields, 43 safety fields, 46 rule fields, 146 LIMITS_EXT figures in 6 pages, 17 decisions, 0 spec inconsistencies
wrote .../messages.json: 32 messages (20 brain to spine, 12 spine to brain)
wrote .../vectors.json: 379 vectors checksum 2, cliff 41, envelope 35, error 22, frame 171, identity 11, range 21, scenario 31, stream 12, version 12, wheel_check 21
```

and these sha256 (a second run gives the same bytes):

| File | sha256 |
|---|---|
| `limits.json` | `9dc2e59be23aac36ebc850c6a0a868ef521a249f0a4d6f6401bdf9e4fffc2204` |
| `messages.json` | `796c21120fbfd5d09689815db352e2fc89298aa2ea085d45bbf03127273955bd` |
| `MESSAGES.md` | `272d10c0d283b5f6b05b555f31da4cc95a99404beb7f4e54dfb5d815b6de2f36` |
| `vectors.json` | `75e0e7969431812095f043153893992938a2934b8ce2f63ce040bb7432eb7abf` |

## 3. Check and test

```sh
python3 gen_limits.py --check && python3 gen_messages.py --check && python3 gen_vectors.py --check
python3 ref_codec.py --selftest
python3 -m pytest -q tests
cd ..
```

Expected: "limits.json is up to date", "messages.json and MESSAGES.md are up to date", "vectors.json is
up to date"; "ref_codec selftest ok: protocol 2.1, 32 messages, HELLO frame 070101020107b300";
`334 passed` (0 failed, 0 skipped; `logs/close5_regenerate_run.log`; 333 in `logs/proto_after_pytest.log`, before
the integration lane added `tests/test_revc.py::test_c9_scenarios_fit_the_revision_c_rules`).

## 4. Optional: the mutation run and the test inventory

```sh
python3 design/rev-c/apply/protocol/mutate.py . /some/scratch/folder /some/scratch/mutations.log
```

Copies `design/` and `protocol/` into the scratch folder, removes each of 29 revision C rules once,
regenerates, runs the suite, and deletes the copy. Expected: every line names at least one failing
test (`logs/mutations.log`). `test_inventory.py` lists tests as unchanged, rewritten or new
(`logs/tests_inventory.txt`).

## What breaks elsewhere until the other teams apply their steps

Expected, not a fault of this step: `firmware/tools/gen_headers.py` and the brain codec read the 2.0
catalogue (29 messages, four cliff readings, 27-byte HELLO_ACK); `firmware` run_scenarios and the brain
tests read `sim_input_defaults`, whose payload grew from 16 to 20 bytes. See `REPORT.md`.
