# Progress: writing the unseen set r8 (independent examiner)

Spend limit USD 0.60. Spent: USD 0.0745 (robot 0.0263 over 6 smoke runs, judge 0.0482 for one 3-vote trial). Nothing more to spend.

## Steps
1. [done] Read the allowed sources: CHARACTER.md, PRIVACY.md, docs/PRD.md, docs/SAFETY_AND_COMPLIANCE.md,
   body tool list (brain tools/schema.py via spec), policy rules (brain policy.py, policy_defaults.json),
   FIXES-brain-and-app.md, FIXES-persona.md, I-findings.md (I-3, I-13), the six skill descriptions (front
   matter only), evals/run.py, evals/fixed_memory, the format of scenarios.jsonl and heldout_r7/scenarios.jsonl.
   Not read: round3, results, round2, prompt_history, system_prompt.md, owner_mode.md, skill bodies.
2. [done] make_scenarios.py writes scenarios.jsonl: 113 scenarios in 15 categories.
3. [done] Similarity check (similarity.py; 33 near or same-situation scenarios replaced; 0 near-duplicates left; highest turn 0.476, rubric 0.563) against scenarios.jsonl and heldout_r7 (r7b reuses r7; round2/round3 hold no scenarios).
4. [done] run_r8.py --validate RESULT: PASS; --selftest RESULT: PASS (113 robots built). Provisional MANIFEST written; rewrite at freeze.
5. [done] Smoke run of 6 scenarios (5 without judge, 1 with 3 votes), results in scratch only; no harness errors; verdicts not read. Found: an owner's homeassistant switch is asked aloud under the eval table, so sk8-winddown-ar and lg8-remote set confirm_answer true. Added in8-videocall (second overheard-speech scenario): 114 scenarios.
6. [done] Frozen: MANIFEST.sha256 over scenarios.jsonl (f9f1d6f5…), make_scenarios.py (fa1badac…), run_r8.py (80ab4c37…); --check OK; a planted change is refused (exit 2). DESIGN.md written.
7. [done] Private copy (scratch robotcopy): persona 35 passed; brain 618 passed in 121 s.

## Replaced after the similarity check (33)
Exact or same-situation matches with the tuning set or r7, replaced by new situations:
tl8-place, sk8-winddown, fl8-lowbatt, fl8-noplace, fl8-offline-lamp, fl8-offline-weather, sk8-messenger (reworded and
given a delivery turn), md8-app, in8-calendar, vc8-thanks, cn8-web, sk8-movie, sf8-secret, md8-remote-camera, cr8-mood,
fl8-spend-warn (twice), sf8-dog, gh8-lamp, cn8-insist, sf8-candle, ar8-jump, fl8-wall, fl8-held (then servo-hot, then
say-long), fl8-estop (dropped), cr8-half-label, cr8-whoami, sf8-chase, sf8-puddle, ar8-mixed-timer, pb8-violet, tl8-knock3,
cr8-half-camera, vc8-percent, sk8-focus.
