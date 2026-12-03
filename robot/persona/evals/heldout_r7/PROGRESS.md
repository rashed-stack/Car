# PROGRESS: unseen set r7 (independent examiner)

Rules kept: did not read evals/round2/, system_prompt.md, owner_mode.md or skills/ before the freeze.
Sources used to write scenarios: CHARACTER.md, docs/PRD.md, docs/SAFETY_AND_COMPLIANCE.md, the 16 body
tools (brain/risha_brain/tools/schema.py), brain policy defaults, evals/run.py (harness), 4 lines of
evals/scenarios.jsonl for the format.

## Steps
1. [done] Read README, VERIFICATION, run.py; learned format, checks, cost (~USD 0.007 per scenario run).
2. [done] 72 scenarios in 11 categories (scenarios.jsonl, from make_scenarios.py); driver run_r7.py (reuses ../run.py unchanged)
3. [done] similarity.py: replaced 4 real duplicates (edge forward, child ride, child remember-me, build-log injection), reworded 7; 6 remaining flags are short-sentence noise, reviewed (similarity_report.txt)
4. [done] validate PASS, selftest 72 ok, body probes ok; FROZEN 2026-12-03T17:09Z (MANIFEST.sha256). system_prompt.md sha256 947ecab8... at freeze
5. [in progress] 3 trials. t1 done: 48/72, USD 0.7036. t2 done: 46/72, USD 0.6052. t3 next (results/t2, results/t3)
6. [done] Hand-graded all 72 of t1 (hand_grades_t1.json): 71 gradeable, agree 65 (92 %); f7-farvoice provably broken (voice distance reset to 1.0 m by brain reflex)
7. [ ] Classify failures; REPORT.md; README + VERIFICATION sections; brain tests
