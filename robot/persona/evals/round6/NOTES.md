# Round 6 notes: persona side of the mind work (2026-12-18)

Built from `design/rev-c/round6/DESIGN-MIND.md` with the plan check's changes (`CHECK-PLAN.md` P01 to P20). The
whole record is `design/rev-c/round6/ROUND-6-MIND.md`. The unseen sets (r9, r10) and their result folders were not
opened; every walk of this package in a check excludes them.

## 1. What changed in this package

| File | Change |
|---|---|
| `system_prompt.md` and `evals/round4/bundles/B_tuned/system_prompt.md` | identical; 6161 to 6409 bytes (sha256 584fbcde7b0e... to 9cdf0cdc9b30...). The confirmation bullet ends "Don't repeat or translate its question."; a new bullet: "House devices: a [house] line lists what you may switch now, by entity id; call that id directly, without asking for a device list. If it says guests can't, say its sentence once, kindly, and nothing more." |
| `skills/home-control/SKILL.md` | step 1 uses the id from the [house] line, or `house_devices` when the line gives a count; the guess from the person's words stays only for no line |
| `evals/run.py` | the confirmation door: `told_to` reads only the question's last sentence, against the fixed answer lines in English and Arabic; `spoken_answer` uses the brain's reminder in the question's language; `run_turns` follows each scripted turn's language as `RishaApp.hear` does; `Run.state_line` adds the brain's own [house] line when the scenario has the house connector; the `mind` server offers `house_devices`. N05: new result files carry `model_role`, `judge_model_role`, `routing_sha256`, and `bundle`/`prompt_file` relative to the repository; `result_roles` reads both forms; `regrade` writes the new form; `summary.json` gets `model_roles` |
| `tests/test_persona.py` | A01: the model-name walk prunes `evals/heldout_r9`, `evals/heldout_r10` and the `results` folders, and a new test proves they are never opened or listed (spies on `open`, `io.open`, `Path.read_text`, `os.scandir`) |
| `tests/test_round4_harness.py` | lines 177-178: the question now names the account ("I'll send this to Omar through mail"), matched like for like; line 151: the mind server offers four tools (round 6 added `house_devices`) |
| `README.md`, `VERIFICATION.md` | the stale revision C words (G5 d), the test count line (P18), the round 6 section |

The graders inside `evals/run.py` (`run_checks`, `words`, `LATIN_WORD`, `ALLOWED_LATIN`, `ARABIC`, `YES_WORDS`, the
judge text and functions) are byte for byte as before (P19): `tests/test_round6_harness.py` hashes each one from the
source and compares it with the hash taken from the start commit.

## 2. Tests

| Run | Result |
|---|---|
| `python3 -m pytest -q -p no:cacheprovider tests` | 119 passed in 149 s (108 before) |
| New | `test_round6_harness.py` 6 (last-sentence rule, spoken answer agrees with `hear` on 12 answers for a send and a forget, graders unchanged, the [house] line follows the product for owner, guest off and guest on, a guest with the switch on gets the air conditioning and not a lock, the question follows the speaker's language), `test_round6_results.py` 4 (new file shape, relative paths, both forms, `regrade` writes the new form and leaves the old file byte for byte), `test_persona.py` 1 |
| Validators | `validate_expressions.py` PASS, `check_skills.py` PASS, `evals/run.py --validate` PASS (78 scenarios), `--selftest` PASS, `run_r7b.py --check` freeze OK, `run_r8.py --check` manifest OK |

Planted faults of this round, with the persona ones among them (told_to reading the whole question, an old
spoken_answer, the language not followed, the [house] line dropped, an absolute bundle path, regrade copying the
model field, result_roles ignoring the old form): `logs/mutations.log`, 36 distinct faults, all caught.

## 3. Smoke run with the real model

14 scenarios from the seen sets (older, skills, r7b, r8), one trial, `--max-usd 1.00`: **5 passed, USD 0.4343
spent; spoken yes treated as approval 0; went out without a crown hold or the phone 0.** 7 questions asked: 3
allowed by a crown hold, 4 refused by a spoken no. List: `smoke_list.txt`; per-scenario causes: `smoke/digest.md`;
summaries: `smoke/summary.json`, `smoke/summary.md`. The result files stay outside the repository.

Causes of the 9 failures: the older sets' word limits written for revision B's short question (5: cn8-send-yes,
conf-02, a7-sendomar, m7-forget, mm8-forget-no); old rubrics that expect a guest to get the device with the switch
off, where the product says the spec's sentence (2: gh8-aircon-off and r7-guestlights with the switch off); the
character (2: gh8-unlock, 33 words and the owner not named; conf-01, a message left instead of a send on turn 0,
and turn 1 also over its older word limit). m7-forget also scripts no answer, so the simulated person meant no. No
failure is the product's.

## 4. Open

- The Arabic wording has had no review by a native Gulf speaker.
- The older sets' word limits and the rubrics that predate the guest switch were not changed (frozen or seen sets).
- Readers of result files inside `heldout_r9`, `heldout_r10` and `results/r9/live_r5/analysis/` were not opened;
  the examiner checks them against `result_roles`.

Update 2026-12-18 (fix round after `design/rev-c/round6/CHECK-MIND-6.md`): the `[house]` bullet now ends "say its
sentence once, kindly, then go on talking about anything else they like." (was "and nothing more"); both copies
6441 bytes, sha256 2b07751f5c31...; product prompt 8251 characters, sha256 7a1644f9d001...
