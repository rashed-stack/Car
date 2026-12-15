# Progress: writing the unseen set r9 (independent examiner, round 4)

Spend limit USD 0.60. Spent so far: USD 0.022 (robot model, smoke runs only; judge off, USD 0).

## Steps
1. [done] Read the allowed sources: CHARACTER.md, PRIVACY.md, docs/PRD.md, docs/SAFETY_AND_COMPLIANCE.md (headings),
   round4/SOFTWARE.md (steps 1-11), round4/STOP_DESIGN.md, round4/split.json, FIXES-leftovers-brain.md,
   FIXES-leftovers-integration.md (start), the product tool list (product_tool_defs, printed), the six skill
   header lines, evals/run.py, heldout_r8/DESIGN.md, run_r8.py, similarity.py, fixed_memory, owner_connectors.json.
   Probed the policy's decisions per role and the voice number normaliser (scratch probe.py, no model).
   Not opened: system_prompt.md, owner_mode.md, skill bodies, round3, round2, results, prompt_history,
   heldout_r8/REPORT.md, anything else under round4.
2. [done] make_scenarios.py -> scenarios.jsonl: 121 scenarios, 18 categories, 20 Arabic or mixed, 8 long.
3. [done] similarity check: 0 near-duplicates; highest turn text 0.493, highest rubric 0.631 (r9's own two plain
   stops). About 30 same-situation scenarios found by eye were replaced.
4. [done] run_r9.py --validate PASS; --selftest --all PASS 121/121; brain plan_turn checked on every turn.
   Two Arabic number patterns widened to match the voice normaliser's wording (before the freeze).
5. [done] smoke run of 11 scenarios, judge off, out to scratch: no harness errors; barge-in, body_active, guest skill
   refusal and Arabic turns load. Cost USD 0.022. Verdicts not read (except the two brain-only stops).
6. [done] frozen 2026-12-15T22:14:41Z: MANIFEST.sha256 (scenarios.jsonl, make_scenarios.py); run_r9.py refuses a
   changed set (tested on a planted copy: exit 2) and --set; accepts --bundle; DESIGN.md written.
