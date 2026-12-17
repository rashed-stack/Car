# Persona bundle (revision C, APPLY step 9): how to apply it and what to expect

All commands run from the `robot/` folder of a copy of the base. Every expected result below was seen on a
second fresh copy of the base on 2026-12-16 (`logs/fresh_persona_check.log`; the script is `tools/fresh_check.sh`).

## 1. Check the base

    sha256sum -c --quiet design/rev-c/apply/persona/base.sha256

Expected against the base snapshot: no output. Against today's official tree: exactly 2 files differ, both
round 4's own later changes, not this bundle's:
`persona/evals/round4/PROGRESS-audit.md` and `persona/tests/test_round4_fixes.py` (base e231e5a3..., official 85b6871b...).
3994 files are listed.

## 2. Apply the earlier bundles first, in this order

1. design steps 0 and 1 (spec revision C; `design/spec.json` sha256 7c9fa276...)
2. `design/rev-c/apply/protocol/protocol.diff`, then `gen_limits.py`, `gen_messages.py`, `gen_vectors.py`
   (`protocol/limits.json` sha256 9dc2e59b...)
3. `design/rev-c/apply/firmware/firmware.diff`
4. `design/rev-c/proposals-mind/poses_brain.diff` and `design/rev-c/proposals-mind/expressions.diff` (APPLY step 8)
5. `design/rev-c/apply/brain/brain.diff`, then `design/rev-c/apply/brain/persona_STOP_DESIGN.diff`
6. round 4's `persona/tests/test_round4_fixes.py` as the official tree holds it (sha256 85b6871b...). It is round 4's
   change, not part of this bundle; without it `test_v11_the_stop_sentence_gives_one_instruction` fails on the base too.

Every patch: rc 0.

## 3. Apply this bundle

    patch -p1 --dry-run < design/rev-c/apply/persona/persona.diff     # rc 0
    patch -p1 < design/rev-c/apply/persona/persona.diff               # 18 files patched, rc 0
    find . -name '*.rej' -o -name '*.orig'                            # nothing

`persona.diff` sha256 230713a8... (70,231 bytes; re-made again 2026-12-17 in the last round of stage 2 for the memory
README's "Save them as UTF-8" and the r7b record line of the brain's `app/memory.py`, REPORT section "Closing stage 2,
last round"; before: ec7122af..., the same record line in round 5; before that: 585e6610..., the same line in round 4.1;
before that: e4d09c67..., re-made for one wording line in
`skills/home-control/SKILL.md` and the same record line, REPORT section "Closing stage 2"; before that: e4f68994...); it is made against the state
after step 2 (the "landing base"). Still 18 files.
`persona_full_vs_base.diff` (21 files) is the same work against the untouched base, for reading only; do not apply both.

## 4. Regenerate the brain's copy of the expressions

    cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check

Expected: "13 expressions, 9169 bytes" and "matches the generated copy", rc 0. Only `generated_from` changes.

## 5. Check

    cd persona
    python3 validate_expressions.py        # RESULT: PASS
    python3 check_skills.py                # RESULT: PASS
    nice -n 19 python3 -m pytest -q tests  # 99 passed, 0 failed, 0 skipped (about 124 s)

`expressions.json` sha256 after: fa1d394a6f8beabaf37881bc4430479f80f420392cc7ecb70bb6182c8804a800.
The fresh copy was compared with the private working copy folder by folder (design, protocol, firmware, brain,
persona): 0 differences.

## 6. Optional: the mutation run (slow: each mutation runs its tests)

    python3 design/rev-c/apply/persona/tools/mutations.py            # mutations: 24, caught: 24
    python3 design/rev-c/apply/persona/tools/mutations.py --only M3,M7

Each mutation removes one rule, runs the named tests, expects a failure, and restores the file.

## 7. Optional: brain tests that read persona files

    cd brain && nice -n 19 python3 -m pytest -q -p no:cacheprovider $(grep -l "persona" tests/*.py)
    # 17 test files, 735 passed (446 s), logs/brain_persona_subset.log
