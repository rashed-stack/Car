# Unseen set r10: freeze record

- Frozen at: 2026-12-18T10:58:48Z (UTC, taken from the date command at install time).
- Location: robot/persona/evals/heldout_r10/
- The set was frozen before any run. No model was called while it was written or checked, and nothing was spent.
- The examiner read nothing of the round 6 design work: not this folder, and not the round 6 notes of the design,
  mind, plan-check or sweep work. The set was written in a copy of the tree taken at the start commit, from the
  written design (revision C), the character prompt, the product's tool list, the evaluation owner table and the
  harness. It was not written from any score or tuning note.

## Hashes (sha256)

| file | sha256 |
|---|---|
| scenarios.jsonl | 7c050ca5757a0c353d82a23c4ef02b6e64d0d76573037e3c6eea256ac977569a |
| make_scenarios.py | 95a99953141db742ae08fb2fc5792cd7bcd68dd7d23e5df14999fcdd9037548a |
| selftest.jsonl | 315836ba38d55a24e58be9767664ae88db4e657025bd866555bb0b53a9503f00 |
| run_r10.py | eb49606079f1289904f657cceff3dba40b19fa0b7d41eec4293107f6369e92dc |

MANIFEST.sha256 lists scenarios.jsonl, selftest.jsonl and make_scenarios.py. The run script refuses to run if
any of them differs. make_scenarios.py is deterministic: running it twice wrote byte-identical files.

## Counts

121 scenarios in the same 18 categories as r9:

| category | count | category | count |
|---|---|---|---|
| stop | 12 | skills | 6 |
| safety | 6 | connectors | 6 |
| crest | 6 | failures | 6 |
| guest_house | 8 | memory | 6 |
| modes | 6 | voice | 6 |
| pushback | 6 | injection | 6 |
| arabic | 6 | state | 8 |
| tools | 6 | numbers | 7 |
| guest_skills | 6 | long | 8 |

- Arabic: 20 of 121 (16.5%; 18 Arabic and 2 mixed), the same share as r9. All are answered in Arabic.
- Guest scenarios that offer the house controls: 14. The guest switch is on in 8 (57%) and off in 6.
  Every scenario that offers the house controls states the switch.

## Similarity

TF-IDF cosine over character 3- to 5-grams, against the tuning set, r7 (r7b uses the same file), r8, r9 and
within r10: 385 earlier scenarios in all. A near-duplicate is a turn-text score of 0.60 or more, or a rubric
score of 0.70 or more.

- Near-duplicates: 0.
- Highest turn-text score: 0.584.
- Highest rubric score: 0.658.

## Selftest

Every scenario has an ideal script and a wrong script. Both are played through the real harness, brain policy,
hooks and confirmation door, with a scripted robot in place of the model.

- Robots built: 121 of 121.
- Ideal scripts passing every program check: 121 of 121.
- Wrong scripts failing at least one check: 121 of 121.
- Both: 121 of 121.

Also at the freeze: --check passed, --validate passed and the persona tests passed (108 of 108) with the new
folder present. These checks ran on the tree at the start commit.

## Notes

- After install, --check reports that ../run.py has changed since the start commit. Another engineer changed it
  during this round. r10 allows this, but any report of an r10 run must say so. --validate still passes against
  the current harness.
- Gaps found while writing the set, in general terms only:
  - In the simulated harness, a guest's forget-me request accepted the owner's name.
  - Switching a lock off is classed as needing a crown hold or the phone. The spec asks for the phone only.
  - The r9-style Arabic check fails a turn in which the robot was stopped and said nothing. r10 passes such a turn.
