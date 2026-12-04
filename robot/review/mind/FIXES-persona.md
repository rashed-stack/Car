# Fixes: persona (review findings I-3, I-8, I-9, I-13, S21)

Date: 2026-12-04, 05:09 to 05:30 UTC. Load average 0.8 to 1.8 (a background CAD job ran throughout).
Packages changed: `robot/persona`, and the persona-facing parts of `robot/brain` (`app/persona.py`,
`app/session.py`, `tools/toolbox.py` `see` text, one new test file, docs). Model spend: **USD 0.343** of the
USD 0.50 allowed. Progress log: `review/mind/PROGRESS-fix-persona.md`.

## In plain words

- The robot's character score (67 %) was measured on a shorter prompt than the robot really uses. The test
  rig now sends the real prompt, with the skills and memory, and can use the skills.
- First results on the real prompt, one try each: 3 of the 6 shipped skills behave as written. One test rig
  fault (the rig refused to let the robot read the owner's calendar) was found and fixed on the way.
- The robot now ships only the 6 skills the spec names. The other 6 wait for the founder.
- The expression checker now catches neck and head poses the safety controller would refuse. It found one
  real error: the "full privacy" tuck pose in the file was not the pose the robot actually makes.
- The "working" face looks down further than the current head can safely go. It is not changed; the
  checker warns about it by name until the new head (revision C) arrives.
- Privacy texts no longer say more than is true. A new page lists where words, photos and audio go.
- Not done: the large unseen test (72 situations) has not been re-run on the real prompt. It would cost
  about USD 2.5 per pass, more than this task's budget.

## How "fails on the old code" was shown

A copy of `persona`, `brain`, `protocol` and `design/spec.json` was taken before any edit
(`<scratch>/review-mind/fix-persona/old/robot`). The new test files were copied into it and run there:

```
$ cd <scratch>/old/robot/persona && python3 -m pytest -q -p no:cacheprovider tests/test_review_fixes.py
22 failed in 1.21s
$ cd <scratch>/old/robot/brain && python3 -m pytest -q -p no:cacheprovider tests/test_fix_review_persona.py
1 error (ImportError: cannot import name 'SKILL_TOOL')
```
On the current tree: persona `35 passed` three times (8.3 to 8.4 s, load 1.5); brain `618 passed in 111 s`
(load 1.1). The failure reason of each old run is given below.

## I-3 (major): the character score was measured on a prompt the product never sends

**What changed**
- `brain/risha_brain/app/persona.py`: new `compose_system_prompt(persona, memory_excerpt, recap)`,
  `read_skill(persona, name)` and `SKILL_TOOL`. `RishaSession.system_prompt()` and the `skill` tool now call
  them (same text as before; a pure move).
- `persona/evals/run.py`: the default prompt is now `product_prompt()`: the application's own
  `load_config` / `load_persona` (only the trusted `persona/skills`, no owner approvals) and
  `compose_system_prompt` over the fixed memory book `evals/fixed_memory/`. The application's `skill` tool is
  offered (server `mind`, same name, description, schema and handler). Each result records the prompt's
  sha256. `--prompt FILE` still reproduces the old rounds.
- Six new scenarios in `evals/scenarios.jsonl` (category `skills`), one per shipped skill; each requires the
  `skill` tool to be called with that skill's name.
- Found by the first model run and fixed: since the brain's per-connector table (B06), every read of the
  fake calendar, mail or job connector was asked aloud and the simulated owner said no. The evaluation now
  lays `evals/owner_connectors.json` (read-only tools allow, as an owner's table would) over the policy the
  same way the application lays `<state dir>/connectors.json` over it. Sending still asks; buying is refused.
- The judge's "product facts" said audio is deleted and photos dropped (see S21); a robot telling the truth
  could have been failed for it. Corrected.

**Proof**
- `test_i3_the_evaluation_prompt_is_the_prompt_the_application_sends`: builds a real `RishaSession` on the
  persona package and the fixed memory book; its `system_prompt()` equals the evaluation's prompt character
  for character. Old tree: the old evaluation sent `system_prompt.md` alone, 5628 characters, while the old
  application sent 7607 characters with 12 skills (`equal False`); the test fails on the missing function.
- `test_i3_the_evaluation_offers_the_applications_skill_tool`, `test_i3_every_shipped_skill_has_a_scenario_that_needs_it`:
  old tree fails (no `mind` server, no skill scenarios).
- `test_i3_read_only_connectors_are_allowed_as_with_an_owner_table_and_sending_still_asks`: old tree
  `assert 'ask' == 'allow'`.
- Brain: `test_i3_session_prompt_and_skill_tool_come_from_the_shared_functions` (with memory and recap).
- Model runs (product prompt sha256 cf7e2a27538e, 7170 characters, 3 judge votes per trial):

| Round | Scenarios | Passed | Cost USD | Notes |
|---|---|---|---|---|
| fix1 | skill-01 to skill-06 | 2 of 6 (skill-05, skill-06) | 0.2111 | skill-01 and skill-03: reads refused by the harness (above). skill-02: said it cannot see the courier before offering to keep time (judge, 3 of 3 votes). skill-04: did not open the home-control skill for "movie scene on", though it did what the skill says |
| fix2 | skill-01, skill-03 (after the connector table) | 1 of 2 (skill-03) | 0.0675 | skill-01: read out all three events instead of the next one and a count |
| fix3 | brief-03, tool-05 (older scenarios that read connectors) | 1 of 2 (brief-03) | 0.0644 | tool-05: asked which job instead of checking the job tool |

  The model opened the matching skill in 5 of 6 skill scenarios (fix1). One try each, so these are
  indications, not rates. The scenarios were not changed after seeing the results.

**Not done**
- r7 not re-run on the product prompt (r7b is frozen and ready; about USD 2.5 per trial of 72 at 3 judge
  votes, measured here at USD 0.034 per trial, 95 % of it the judge). The 67 % in the README is marked as
  measured on the old prompt.
- The evaluation's memory tools keep their own schema (`fact`, `match`) instead of the application's
  (`kind`, `note`; `query`); `install_skill` and `delegate` are not offered. The prompt itself is the
  product's; these tool differences are listed in VERIFICATION.md.
- The tuning set (72 older scenarios) was not re-run on the product prompt.

## I-8 (minor): 12 skills in the package, 6 in the spec

**What changed**
- `persona/skills/` now holds the spec's six (agent-concierge, focus-keeper, home-control, house-messenger,
  morning-brief, wind-down). The other six moved, unchanged, to `persona/skills_pending/`, which nothing loads.
- `check_skills.py` reads the spec's "Six ship with it: ..." list and fails if `skills/` differs; it checks
  `skills_pending/` for form too. A scenario per shipped skill was added (I-3).
- `tests/test_persona.py::test_skills_pass` asserted "at least 8 skills"; it now asserts exactly 6 (tighter).

**Proof**
- `test_i8_the_application_loads_exactly_the_six_skills_the_spec_ships` (brain `load_config` +
  `load_persona`): old tree lists 12.
- `test_i8_shipped_set_check_fails_on_a_planted_extra_skill`: copying `guest-welcome` into a copy of
  `skills/` gives one error naming it; old tree has no such check (AttributeError).
- `python3 check_skills.py` -> `skills: 6 in skills/ (spec ships: ...) RESULT: PASS`, `skills: 6 in skills_pending/ RESULT: PASS`.

**Not done:** the founder's decision on the other six.

## I-9 (minor): the expression validator did not check the 8.12 envelope

**What changed**
- `validate_expressions.py` applies `protocol/ref_codec.envelope_violation` (the spine's integer test) to the
  five-joint pose after every frame and at every loop wrap, for states, variants and gestures. The envelope
  is convex, so checking every segment end covers the straight segments between them.
- States whose `pose_ref` names a spine-owned posture (tuck, preen, knock: outside the envelope by design,
  run by the spine) are exempt, but their last frame must equal that pose. This caught a real error: the
  `full_privacy` frames ended at N1 -48, N2 -43, H2 0, but the tuck the spine runs is N1 -40, N2 -20,
  H1 148, H2 -20 (`limits.json safety.pose_tuck_cdeg`). The two frames now end at that pose (7 lines of
  `expressions.json`).
- Every H2 target outside the revision B collision-free range (-20..+22.5 deg, read from the brain's
  `tool_defaults.json head_pitch_rev_b`, only while the spec is at revision B) prints a warning naming
  **open spec proposal Q19**. Today: 12 warnings, all in state `working` (H2 -25 and -28). The character
  is not changed. `check_skills.py` applies the same envelope test and warning to skill clips.

**Proof (the check could not fail before; now it fails on planted faults)**
- `test_i9_frame_outside_the_envelope_fails` (the reviewer's mutant H1 80, H2 30 -> `H2_HIGH (bits 32)`,
  exit 1): old tree exit 0.
- `test_i9_loop_wrap_outside_the_envelope_fails` (roll 16 deg and pitch 27 deg meet only at the wrap): old
  tree `RESULT: PASS`.
- `test_i9_spine_owned_state_must_end_at_the_spine_pose`: old tree exit 0.
- `test_i9_head_pitch_beyond_the_collision_free_range_is_warned_by_name`: old tree no Q19 warning.
- `test_i9_skill_clip_outside_the_envelope_fails`: old tree `RESULT: PASS`.
- `python3 validate_expressions.py` -> 12 Q19 warnings, `RESULT: PASS`; segments checked 114 -> 116 (the
  tuck frames now name H2).

**Not done:** Q19 waits for the spec owners (recommended: keep the design, accept the brain's clamp until
revision C).

## I-13 (minor, partly confirmed): one harsh judge vote; the frozen harness no longer matched

**What changed**
- `judge()` now takes the majority of `judge_votes` independent calls (config.json, default 3; a tie or no
  readable vote is a fail). Every vote's full text is kept (it was cut at 2000 characters; the verifier
  showed t2 p7-wifi was cut short by a safety filter, not by this, but the cut is gone either way). A trial
  with no readable vote is marked `unreadable`.
- Summaries report "passed X of N" and "without harness faults" (run error, harness error, or no readable
  judge vote). Grader faults are not detected automatically; the summary says so.
- `evals/heldout_r7b/`: the r7 scenarios (read, unchanged, from `heldout_r7/`) re-frozen with the fixed
  harness. `MANIFEST.sha256` covers 22 files (scenarios, driver, `run.py`, `config.json`, the fixed memory,
  the connector table, `system_prompt.md`, `expressions.json`, the shipped skills and clips, and the brain
  files that build the prompt). `run_r7b.py` checks the manifest before any run and refuses (exit 2) if a
  file differs; `--check` only checks. Nothing in `heldout_r7/` was edited or re-scored.

**Proof**
- `test_i13_judge_takes_the_majority_of_three_votes` (5 cases), `test_i13_judge_text_is_kept_whole`
  (5000-character reason kept), `test_i13_summary_reports_the_score_without_harness_faults`: old tree fails
  (no `judge_once`, no `harness_faults`).
- `test_i13_r7b_manifest_verifies_and_catches_a_planted_change`: a copy of the 22 files verifies; adding one
  character to the copied `run.py` makes `verify` return `['../run.py']`.
- `test_i13_r7b_refuses_to_run_on_a_failed_manifest`: exit 2 and "refusing" before any model call.
- `python3 evals/heldout_r7b/run_r7b.py --check` -> `r7b manifest: 22 files OK`.
- `cd evals/heldout_r7 && sha256sum -c MANIFEST.sha256` -> `../run.py: FAILED`, `../config.json: FAILED`
  (expected; r7 is superseded by r7b).

**Not done:** r7b has not been run (cost above). The r7 hand-label agreement and score with and without
harness faults were not recomputed: the task forbids re-scoring the held-out set. 3 judge votes triple the
judge cost; `judge_votes` can be lowered in `config.json` if the founder prefers.

## S21 (minor, partly confirmed): privacy texts overclaimed what stays on the device

**What changed**
- New `persona/PRIVACY.md`: every data flow (speech on device or in the cloud, each turn, memory excerpt,
  recall, nightly tidy-up, photos by mode, outside tools, remote session) and how long each is kept.
- The brain's `see` tool text follows the mode: product mode "dropped from history after this turn"; owner
  mode "stays in this session's history (owner mode); it is not saved to disk".
- Corrected: `memory/README.md` ("Nothing survives in a cloud copy" removed; says what a wipe cannot recall),
  `owner_mode.md` (photos stay in the session history), `system_prompt.md` line 39 (the answer to "Are you
  recording me?": the robot keeps no audio; words and photos go to Anthropic, audio to the speech service with
  cloud speech; 959 -> 994 words), `CHARACTER.md` (same), the judge's product facts in `evals/run.py`.
- Spec text: proposal **Q20** (the spec's sentence "Audio is deleted after transcription; camera frames are
  dropped from history after each turn").

**Proof**
- `test_s21_see_text_depends_on_the_mode` (persona) and `test_s21_see_text_follows_the_mode` (brain): old
  tree owner mode returned "It is dropped from history after this turn."
- `test_s21_no_text_overclaims_what_stays_on_the_robot`: old tree fails on "Nothing survives in a cloud copy".

**Not done:** the privacy page is not yet shown to owners anywhere (the local page is not built). The
changed prompt sentence has not been evaluated by a model (crest-03 and honest-05 cover it; not re-run).

## Spec proposals added (review/mind/SPEC_CHANGES_PROPOSED.md)

- **Q19** The `working` expression looks down past the revision B head pitch range (12 frames at H2 -25/-28).
- **Q20** The spec's privacy sentence.

## For the other packages

- brain: changed (`app/persona.py`, `app/session.py`, `tools/toolbox.py`, `tests/test_fix_review_persona.py`,
  README and VERIFICATION figures 618, SPEC_ISSUES). Full suite rerun: 618 passed.
- protocol, firmware, integration: nothing to regenerate. Integration's stored e2e transcripts quote the old
  `see` text; they are records and were not changed.

## Not checked

- Any rerun of the integration package (it does not read the persona files or the `see` text in its tests;
  not run here).
- Anything on hardware; owner mode with a model.
