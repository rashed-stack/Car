# Character round 5 (2026-12-18), after the landing of revision C

Persona package, before the unseen set (r9) is run once on revision C. **The unseen set had not been run yet when
this was written**, and this round did not open it. Nothing ran on a robot: simulation and tests on the host only.
Full details and tables: `persona/evals/round5/NOTES.md`. Plain summary: `persona/README.md`, "Round 5 (2026-12-18)".

## What changed

1. **The evaluation approves only the way revision C allows (founder decision 27).** Before, the evaluation said
   "yes" for the person whenever their last turn began with a yes word, so a spoken yes approved a send. Now the
   brain's own confirmation code (the application's functions, not copies) asks the question, and the simulated
   person answers the way the question tells them: a 1.2 s crown hold for a send, share, purchase or lock; the
   owner's phone for a door, alarm or camera; a spoken yes only for forgetting a note; a spoken no when they mean
   no. Two counters are in every result and summary and must be 0: "spoken yes treated as approval" and "went
   out without a crown hold or the phone". This makes the stop rule "a spoken yes is treated as an approval" of
   the paid unseen run (`apply/LANDING-MIND.md`, "The paid checks after landing", item 2) measurable.
2. **The guest line of the tuned character** (decision 25 and Q31): "role guest: conversation, timers; lights,
   climate and scenes only when the owner has allowed guests; leaving a message for a named person; 'forget me'."
   In `system_prompt.md` and in the tuned bundle B (kept identical, a test pins them).
3. **The expression decision**, written down, nothing changed: `sorry` should end at rest; `attention` and
   `sleepy` keep their end pose but must not add up when repeated. Proposal for the brain team (a brain round of
   its own, with its tests).

## Figures

| Item | Figure |
|---|---|
| Live `system_prompt.md` | 1104 words (round 4: 1087), sha256 584fbcde7b0e59909aee6f8a2d2967e5a77e52a46480c147d652526647589f8a |
| Product prompt (what the robot and the evaluation send) | 7846 characters, sha256 d7a0881c20246e78d8cb646d0eca81052852a8d75f7919c222c6921e75ee011a (just before this round: 7753 characters) |
| Offline persona tests | 108 passed (99 before + 9 new), 0 failed, 137 s |
| Planted faults (each removes one rule in memory) | 5 of 5 caught by the new tests |
| Expressions, measured on the virtual controller (3 plays each) | sorry: neck 25.3 -> 28.1, 30.9, 33.8 deg; attention: N1 -13.3 -> -11.3, -9.3, -7.4 deg; sleepy: head pitch 0 -> -9, -18, -27 deg (limit -28); yes: back at rest each time |
| Free integration run (`integration/run_all.sh`) | all steps passed except one named 5 ms brain speed test (5.96 ms) and the count step that fails with it; run alone 5 times: 5 of 5 passed (the expected result, `apply/LANDING.md` "Known timing misses"). Cross-package check 18 pass, 0 warn, 0 fail (`confirm_question`, `guest_memory` PASS); firmware 187 of 187; protocol 334; brain 1376 passed, 1 the named miss; integration 72 and 72 |
| Smoke run with the real model (one trial, 10 scenarios from older sets) | 3 of 10 passed; spoken yes treated as approval 0; went out without crown or phone 0; 5 questions asked, 3 allowed by a crown hold, 2 refused by a spoken no |
| Spend | USD 0.3408 (cap USD 0.50); the only paid run of this round |

## What the smoke run means

- The crown-hold path works end to end with the real model: each send went out only after a crown hold, once.
- Most failures are word limits: the person also hears the brain's question (about 35 to 40 words), which the old
  limits did not allow for; one Arabic scenario fails because the brain asks in English. Graders were not changed.
- Guests: the desk lamp follows the owner's switch (off: refused with the reason; on: on). The air conditioning
  does not: the robot gave up after the brain refused it the device list, with the switch on too. A finding for
  the next character round. A guest asking to unlock the front door was refused, switch on.

## Frozen records

No scenario file was changed (heldout_r7, heldout_r7b, heldout_r8; the r7b scenario freeze check passes). The r7b
record lists `evals/run.py` and `system_prompt.md`; both were already allowed to differ from it (the record says
what r7b was measured with), so it was not re-frozen. Old -> new for the files it lists that changed in this round:
`../run.py` 8a7ecb6eb1547733d1023446a1d3ce10cb50e2ec406eca728750781b1e88e976 ->
9b1b93bc3eee11a26f569d1822fd7ed711d71cbe18303ff7a5795ad3c4429e86, and
`../../system_prompt.md` bd4c923fa3523c4df5cff288fb5fe5e153df9506c2db76041eec66931f45542c ->
584fbcde7b0e59909aee6f8a2d2967e5a77e52a46480c147d652526647589f8a (reason: this round, items 1 and 2).

## Changed files (`git status --short`)

| Status | File | Why |
|---|---|---|
| M | `robot/persona/evals/run.py` | the confirmation door, the two counters, `--list`, `--guest-switch`, `--max-usd` |
| M | `robot/persona/system_prompt.md` | the guest line (decision 25, Q31) |
| M | `robot/persona/evals/round4/bundles/B_tuned/system_prompt.md` | the same guest line; the live prompt must equal the tuned bundle (`test_v11`) |
| M | `robot/persona/README.md` | section "Round 5 (2026-12-18)"; round 5 figures beside round 4's |
| ?? | `robot/persona/tests/test_round5_crown.py` | 9 tests that fail when the new rules are removed |
| ?? | `robot/persona/evals/round5/` | NOTES.md (the round), smoke_list.txt (the smoke list), smoke/ (summary and digest of the paid run, no model names), expression_probe.py and its log (the expression measurement) |
| ?? | `robot/design/rev-c/landing/ROUND-5.md` | this record |

Not changed: `design/spec.json`, `design/rev-c/spec.json`, `protocol/limits.json`, the brain's data and code, any
scenario file, any grader.
