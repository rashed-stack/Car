# Verdicts on review I (integration, persona, consistency)

Checker for findings I-1 to I-14. Date 2026-12-04. Fresh tar copy of the whole of robot/ at
`scratchpad/review-mind/v-integ/robot` (below: `$C`); own builds in `v-integ/build` and `v-integ/mut`.
None of the reviewer's scripts or copies were used. Model spend in this check: USD 0.00 (no paid run).
Load (uptime) was 4 to 7 during the mutant runs and 1 to 4 later.

## Summary for the founder

- 11 findings hold up as written or nearly so, 3 hold only in part, 1 could not be reproduced.
- The most serious ones are real:
  - The "working" expression and the `look` tool send the head further down/up than the 3D model says is safe.
  - The paid robot tests always report "OK". I showed this with a fake failing test that costs nothing.
  - The 67 % character score was measured without the skills list and without the skill tool. The model was never even offered the tool.
  - A model turn cut off by a lost connection counts as USD 0 toward the owner's monthly spend cap, not only in the test reports.
- Two details in the review are wrong:
  - The brain copy of "working" has 4 out-of-range frames, not 8.
  - One judge answer was cut off by a safety filter, not by the 2000-character limit.
- The reviewer's flaky odometry test passed 16 of 16 times for me, under load up to 4.

## Verdicts

| ID | Verdict | Severity | Evidence (my commands) |
|---|---|---|---|
| I-1 | confirmed | major | My own scan: persona `working` has 12 frames with H2 -25/-28; the brain copy has **4** such frames (not 8). The two files differ (`cmp`). limits.json: preen_left/right H2 -2800 cdeg, knock +3200. `look_outside.json` contains "H2 27 deg" (3 times) with `passed: true`. `sc_look_outside` checks only `codec.envelope_violation`. Skill clips celebrate/settle stay inside (max about +13 deg). |
| I-2 | confirmed | major | Stub scenario returning ok=False, run through `run_e2e_revb.py` `__main__` with no model: prints "FAIL: forced failure", exit 0. `run_e2e_cpp.py` ORs that 0. The fix (return the failure count and `sys.exit` it) would work if `pull_plug` is counted too. |
| I-3 | confirmed | major | `persona/evals/run.py` BODY_TOOLS has no `skill` tool, so 0 skill calls is guaranteed by the setup, not by the model's choice. "skill" appears in no r7 result file. `session.system_prompt()` appends expressions, skills (cut at 12), memory and recap. Recomputed 145/216 = 67.1 %. |
| I-4 | partly | major | Confirmed: `model_lost.json` cost_usd 0, and its model turn has cost None although it made 2 tool calls. Worse than reported: the product's `SpendMeter.add` (the monthly spend cap) is also fed only from `ResultMessage` (session.py 749-750), so cut-off turns never count against the owner's cap. Not a real fault: the 0.0055 vs 0.0065 "disagreement" is explained in integration/REPORT.md line 229 (0.0056 first pass + 0.0009 rerun), and the wrong e2e title is already disclosed there (line 231). |
| I-5 | confirmed | minor | Own mutants built from my copy. m2 (SENSORS every 20 ms): full diff 71/71 agree, rc 0. m3 (stall x10): 70 agree + 1 known I-11, rc 0. m8 (N1 knock torque cap removed): 3/3 knock scenarios agree. ctest: base 111/111. m2 fails s16_telemetry_rates_and_counters, m3 fails stall_goes_limp_and_latches, m8 fails revb_knock_profile. `run_diff.py --list` names R5, R7-R24 and S2-S5, S7-S9, S13 only (no R1-R4, R6, S10, S16, S23). |
| I-6 | confirmed | minor | `KNOWN` entry has scenario `None`. m9 (heartbeat loss +30 ms), 3 runs at load 4.0: b_preen_right_from_stand_link_lost reported "known: I-11" each time (py 100-105, cpp 135 ms). heartbeat_loss_mid_move failed only through its `obs.*` lines. Its reaction lines (gap 35 ms) were also excused. |
| I-7 | confirmed | minor | `load_config()` gives skills_dirs [~/.claude/skills, persona/skills]. Calling `load_clip` with the first entry gives "no such clip" for both shipped clips. On this machine one user skill pushes `wind-down` out of the 12-item prompt list (13 found). Workaround: persona/README.md says to copy or link the skills into ~/.claude/skills. The app's automatic append of persona/skills is exactly the case that fails. |
| I-8 | confirmed | minor | spec text "Six ship with it ... the founder decides". 12 skill folders exist. `check_skills.py` passes. It also checks clip joint speeds, so it is slightly more than "structure only". No e2e or eval transcript calls a skill. |
| I-9 | confirmed | minor | Own mutant (idle_awake frame 0 with H1 80, H2 30; envelope bits 32 from `codec.envelope_violation`) gives validate_expressions RESULT: PASS, rc 0. A soft-range mutant (H2 40) gives FAIL. |
| I-10 | confirmed | minor | Host started with `--body none`: posture and go both refused, `quickstart_url.py` exit 0. |
| I-11 | confirmed | minor | firmware README line 52 and VERIFICATION lines 14-35 say 108; ctest says 111. brain README and VERIFICATION line 15 say 508; collect-only finds 510. Both VERIFICATION files give the newer count further down (lines 297 and 186), so only the headline numbers are stale. |
| I-12 | confirmed | minor | My `tools/brain_lost.py --repeat 20` on the C++ host (load 2.1 to 1.1): 1404-1409 ms (upper), lower bounds 1389-1395 ms from the last heartbeat; LINK_LOST a = 100 ms. So the sit took at least 1289 ms from detection, over the stated 1283 ms. The 1500 ms limit holds. The pytest (test_brain_on_cpp.py line 187-190) measures from detection, while SI-B1 adopts "from last heartbeat". |
| I-13 | partly | minor | Confirmed: `sha256sum -c` gives "../run.py: FAILED". The frozen hash 623f75b7 is the 53ac416 version. The parser changed in ab20bc6. The prompt hash 947ecab8 matches. With the new parser, t1 p7-wifi becomes a pass. Wrong: t2 p7-wifi raw text is 351 characters, not cut at 2000. The judge's answer was itself broken off ("stopped by a safety classifier"). Not reproduced: the 31/32 and 22/31 hand labels, and the 15/20 re-score (no spend). |
| I-14 | unverified | minor | 16 of 16 passes (8 at load 1.1-1.6; 8 with five nice'd busy loops, load 2.6-4.0). I could not reach load 6.5. It is true that run_all.sh keeps only `tail -2` of pytest output (lines 59-61). |

## What I did not check

- No paid model runs. I did not re-run the judge, the re-score or the e2e scenarios.
- I did not re-run mutants m1, m4, m5, m6, m7, or the full suites three times.
- I did not check whether the brain's `look` clamp would accept a narrower H2 range without other changes.
- No background process is left running.
