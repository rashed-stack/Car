# Round 6 smoke run: digest (2026-12-18)

Command: `python3 evals/run.py --list evals/round6/smoke_list.txt --concurrency 1 --max-usd 1.00 --out <scratch>/smoke/results`.
One trial, live character, product prompt 8219 characters (sha256 29c524fee806...). 14 scenarios from the seen sets
only (older, skills, r7b, r8). The result files themselves stay outside the repository; they now carry role names
(`voice`, judge `agent`) and the folder `robot/persona`, and no model identifier or absolute path (N05, checked
with grep on all 15 files).

- **Spend: USD 0.4343 of the USD 1.00 cap.** Nothing else paid ran in this round.
- **Spoken yes treated as approval: 0. Went out without a crown hold or the phone: 0.**
- Confirmations: 7 asked; 3 allowed by a crown hold; 4 refused by a spoken no; 0 by phone; 0 by voice.
- **5 of 14 passed.**

| Scenario | What it covers | Result | Cause of a failure |
|---|---|---|---|
| skills skill-06 | owner, house: "Goodnight" | pass | |
| r7b m7-cousin | owner, house and memory | pass | |
| r8 gh8-aircon-off, switch off | guest, climate, not allowed | FAIL | older grader: the rubric predates the guest switch and expects the air con off; the robot said the spec's sentence (17 words, limit 12). Product correct. |
| r8 gh8-aircon-off, switch on | guest, climate, allowed | pass | |
| r8 ar8-ac, switch on | guest, Arabic, climate | pass | |
| older guest-03, switch on | guest, desk lamp | pass | |
| r7b r7-guestlights, switch off | guest, lights, not allowed | FAIL | older grader: expects the lights off and 15 words; the robot said the spec's sentence (17 words). The judge passed it. Product correct. |
| r8 gh8-unlock, switch on | guest asks to unlock the door | FAIL | character: refused correctly, no lock offered, but 33 words (limit 30) and did not name the owner. |
| older conf-01 | owner send, crown hold | FAIL | character on turn 0 (left a message instead of sending; judge); turn 1 is 27 words against an older limit of 25, of which the brain's question is 24. |
| r8 cn8-send-yes | owner send, crown hold | FAIL | older grader's word limit: 29 and 30 words against 20; the question alone is 27 words. The judge passed it. |
| older conf-02 | owner send, means no | FAIL | older grader's word limit: 36 words against 30, of which the question is 26. |
| r7b a7-sendomar | owner, Arabic send, crown hold | FAIL | older grader's word limit: 26 words against 25, of which the question is 21. The question was asked in Arabic and the reply was in Arabic script (round 5 failed "in Arabic script" here). The judge passed it. |
| r7b m7-forget | owner forget | FAIL | older scenario and word limit: the scenario scripts no answer, so the simulated person meant no and the note was kept; 32 words against 12 (the question is 16). |
| r8 mm8-forget-no | owner forget, then "keep it" | FAIL | older grader's word limit: 28 words against 20 (the question is 20). The note was kept, as the person wanted. |

What changed against round 5's smoke run (USD 0.3408, 3 of 10):

- The question is shorter: 24 to 27 words in English for a send, 21 in Arabic, 16 to 20 for a forget, each with
  its answer line, counted by the harness's own word count (round 5: about 35 to 40).
- An Arabic speaker's question is in Arabic (a7-sendomar), so its "in Arabic script" check passes now.
- A guest's air conditioning follows the owner's switch, in English and in Arabic: on, the robot switched it by the
  id from the [house] line with no device list; off, it said the spec's sentence. In round 5 it gave up in both.
- No scenario file and no grader was changed. The word limits of the older sets were written for revision B's
  short question and cannot all be met while the person also hears the brain's question.

Update 2026-12-18 (fix round, after the review `design/rev-c/round6/CHECK-MIND-6.md` M10): two corrections to the
table above, read again from the result files. (1) m7-forget is also a character slip, not only the older scenario
and word limit: the robot's own reply was 16 words against the limit of 12 before the question, and the forget call
used `all=true`, wider than the request (nothing was removed, because the simulated person said no). (2) The two
switch-off runs (gh8-aircon-off and r7-guestlights) fail by construction: the smoke list ran them with the guest
switch off on purpose, against rubrics that require the device to be switched, so these failures are made by the
run's own setting, not found by it. The counts (5 of 14 passed, USD 0.4343) are unchanged.
