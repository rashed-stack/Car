# PROVE-SIM: the revision C candidate in simulation

Lane prove-sim, 2026-12-04. Simulation only. Nothing here was tested on hardware.

## In short (for the founder)

- **What we did.** We put the revision C candidate spec into a fresh copy of the simulator and ran every experiment from scratch. That is the full `run_all.sh` plus the tests, about 3 hours of computing. We then ran 43 extra cases that the design lane had skipped: slopes between 2 and 7 degrees, and the 45 ms timing on slopes.
- **Result.** At the candidate's limits the robot never fell, in any run.
  - Every edge, brake and knock rule is met, with one exception, and the candidate already switches that function off until a bench test passes.
  - The exception is backing off when set down on a narrow shelf with no path to retrace. It ends 8.6 mm from the back edge against a 10 mm rule.
- **Numbers check out.** All 50 simulation figures quoted in DYN.md and CHANGES.md came out the same on our run, within 0.5 mm, 0.5 N or 0.1 degree. One figure differs by 0.38 mm, which is inside that tolerance. All 70 derived values written into the candidate spec also match.
- **Tests.** 37 passed, 3 expected failures, 0 unexpected failures. The 3 expected failures cover modes revision C refuses, plus the held-slope issue below.
- **One open design problem, not bench-gated, so the candidate is not clean.**
  - The spec's held-slope figures are for the standing pose. The robot can also stand still in the tall pose, and tall slides earlier: at 9.0 / 11.5 / 13.25 degrees, against the spec's 9.25 / 12 / 14 at floor friction 0.3 / 0.4 / 0.5.
  - At friction 0.5 the safety factor over the 7 degree stop-and-sit slope is therefore 1.89, not 2.0.
  - It still stops and sits well before sliding: 9.0 against 7 degrees at the lowest friction.
  - **Suggested fix:** do not allow TALL on any slope of 2 degrees or more (in slope mode the robot lowers to standing). The standing figures then cover every pose the robot can hold on a slope. This costs nothing in hardware.
  - **Alternative:** state the tall figures in the spec and accept a factor of 1.89.
- **Thinnest margins:**
  - forward at 0.15 m/s: 15.53 mm against 15 mm (+0.53 mm);
  - knock held force: 7.81 N against 8 N (+0.19 N);
  - brake on a 7 degree slope: 2.14 against 2.0;
  - set down at the edge, then forward: 15.7 mm against 15 mm.

## What was run (every command)

Private copy: `scratchpad/revc/prove-sim/robot` (design + sim copied with tar). `PY` = the cadquery/mujoco python in the scratchpad (`cadenv/bin/python`), `MUJOCO_GL=egl`. All heavy runs `nice -n 19`, one at a time, in the background with nohup.

| # | Command (in `robot/sim` of the private copy) | Result |
|---|---|---|
| 1 | copy candidate `spec.json`, `MASTER_SPEC.md`, `budgets.py` from `design/rev-c/` into `design/`; `patch -p2 < proposals/dyn_sim.diff` | clean, 5 files |
| 2 | `nice -n 19 sh run_all.sh` (run 1, before the script fixes) | EXIT 1: crash in `exp_glide.spin_edge` (KeyError `worst_at_90_deg_s_revision_A`), then make_report EXIT 1 (rev B safety rows for modes rev C refuses); pytest 31 passed, 5 failed, 4 xfailed. Kept as `results_runall1` |
| 3 | script fixes (listed below), then `nice -n 19 sh run_all.sh` (run 2, with PATH to `PY`), log `logs/run_all2.log` | models 2515.0 g design, 2372.0 g roll-up (`gen_mjcf.py --all --check`); exp_glide, exp_wade, smoke test, `exp_revc.py` (all 12 parts), `revc_claims.py` all ran; make_report crashed in `report_text.py` (a claim looked up by its old text) |
| 4 | fixed `report_text.py`; `nice -n 19 python make_report.py` | EXIT 0: 104 agree, 26 disagree, 22 not comparable; safety rows disagreeing: 5 listed, 0 unlisted, 0 stale |
| 5 | `nice -n 19 python -m pytest -q tests` (as run_all.sh runs it) | **37 passed, 3 xfailed**, 0 failed |
| 6 | `python derive_dyn.py logs/derived_mine.json`; `tools/cmp_derived.py evidence/dyn/derived_dyn.json logs/derived_mine.json` | 70 of 70 derived values match (`prove-sim/derived_check.txt`) |
| 7 | `tools/claims.py results logs/derived_mine.json logs/claims_run2.json` | 50 of 50 quoted figures reproduce (`prove-sim/claims_check.txt`) |
| 8 | `nice -n 19 PY tools/extra_cover.py logs/extra_cover.json` (uses exp_revc's own functions unchanged) | 43 of 43 extra cases pass, 1759 s (`prove-sim/extra_cover.json`) |
| 9 | `PY -c "RC.retrace_run(102.5, leg_mm=120, mass='cap', mu=0.5, phase_ms=6.7, delay_ms=60, start_mm=5)"` (the clip case) | start 23.2 mm, closest 23.04 mm: the DYN clip's figures reproduce |
| 10 | `tools/rule_table.py .` | the safety table below (`prove-sim/safety_rows.md`) |

## Coverage against DYN.md's list

| Required | Where it was run | Covered |
|---|---|---|
| Closest approach (not only where it stops) | every edge figure is `min_over_run_mm` (exp_glide) or the closest during the run (exp_revc) | yes |
| All approach angles | exp_revc straight 0 to 89.5 deg (2.5 deg steps, 1.25 near the worst), forward_fine; exp_glide edge_sweep 0 to 88.75 | yes |
| Standing and tall | standing: everything. Tall: exp_glide sweeps and `straight info_forward_tall` (refused by the candidate: information only) | yes |
| Forward, reverse | forward: straight/forward_fine/depth_rule/depth_fault. Reverse: retrace 0 to 180 deg; unrestricted reverse as information | yes |
| Turning and arcs | spin 50 deg/s (level), 30 deg/s (slopes); arcs 30 deg/s left and right; exp_glide edge_turn | yes |
| Friction 0.3 to 0.8 | exp_revc MUS = 0.3, 0.5, 0.8; lowmu_cliff 0.3 and 0.4 | yes |
| Slopes up to the stop threshold | exp_revc 1.99 and 7 deg; **extra**: 2.0, 3.5, 5.0 deg forward (5 directions), spin/arcs/retrace at 2.0 and 4.5 deg | yes (extra) |
| 45 and 60 ms delay | level: both. Slopes: DYN ran 60 ms only; **extra**: 45 ms forward and depth fault at 1.99 and 7 deg, spin at 7 deg | yes (extra) |
| Cone beam | 25 deg cone and thin ray in exp_revc; 15 and 25 deg cones in edge_cone | yes |
| Knock with surface error | -10 to +12 mm, 3x stiffer tip, light damping (exp_revc knock, exp_glide knock) | yes |
| Brake margin on slopes | 0, 1.99, 2, 5, 7 deg (exp_revc); **extra** 3, 4, 6, 6.5 deg; exp_glide 5 and 7 deg | yes |

## Every safety rule (58 safety rows in `results/*.json` at the candidate limits)

Margin is the worst value less the limit (for "at most" rules, the limit less the worst value): positive means it passes. The case comes from the result file. "FAIL (listed)" means known_conflicts.py lists it.

| # | Rule (claim) | Limit | Worst value | Margin | Case (from the result) | Source | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | Brain lost: brake from the floor-confirmed cap + simulated reflex sit from tall + motor off, against the deadline (ms) | 1500 | 1.25e+03 | +247.00 | spec = safety_limits.brain_heartbeat.sit_budget_ms.deadline; brake and motor-off terms from the spec, sit time from this run | sit_stand | PASS |
| 2 | Brake margin (step), worst of design and hard-cap mass, travelling poses (stand) | 2 | 2.5 | +0.50 | spec = rule minimum (2.0), level floor; tall pose step lift 4.75 m/s2 | brake | PASS |
| 3 | Brake margin (step) facing down the 5 deg rated slope, worst of standing design and hard-cap mass, at the brake rate in force there | 2 | 2.36 | +0.36 | spec = rule minimum (2.0); the spec states 2.48 with no slope condition; tail lift at tall_design_5 4.0, stand_cap_5 4.25, stand_design_5 4.25 m/s2 | brake | PASS |
| 4 | Brake margin (step) facing down the 7 deg stop-and-sit slope, worst of standing design and hard-cap mass, at the brake rate in force there | 2 | 2.22 | +0.22 | spec = rule minimum (2.0); below the stop-and-sit slope the robot may still drive and brake; tail lift at tall_design_7 3.75, stand_cap_7 4.0, stand_design_7 4.0 m/s2 | brake | PASS |
| 5 | Edge stop at the revision B speed rules, the spec's basis cases in every pose, nominal and worst case: stays on the desk | stops on the desk | stops on the desk in all 17 cases | - | 4 of 17 cases leave less than their rule; see results/cliff.json | cliff | PASS |
| 6 | Edge margin, worst case forward at the cliff-only cap (stand and tall; design/cap mass, friction 0.5-1.0, worst phase, square/45/70 deg), closest approach (mm) | 15 | 26 | +11.05 | spec = rule minimum; worst: stand 0.15 m/s 70 deg; at rest 26.8 mm | cliff | PASS |
| 7 | Edge margin, worst case at the floor-confirmed cap with the depth-sensor rule, closest approach (mm) | 15 | 29.9 | +14.93 | spec = rule minimum; pose stand; depth sensor modelled as rays, figures assumed | cliff | PASS |
| 8 | Edge margin at the floor-confirmed cap (0.18 m/s) if the depth sensor wrongly confirms floor (single fault), worst case, closest approach (mm) | 10 | 26.1 | +16.14 | spec = rule minimum; cliff sensors alone; worst pose stand, at rest 28.5 mm; at 0.35 m/s (revision A) the same case gives -4.5 mm | cliff | PASS |
| 9 | Edge margin, every approach angle, stand pose, forward at the 0.15 m/s cliff-only cap, 45 ms edge-to-brake, closest approach (mm) | 15 | 24.2 | +9.20 | spec = rule minimum; worst at 88.75 deg (trigger cliff_side_left; cap mass, tyre friction 0.3); under the rule at no angle | edge_sweep | PASS |
| 10 | Edge margin, every approach angle, stand pose, forward at 0.18 m/s with the depth sensor wrongly confirming floor (single fault), 45 ms edge-to-brake, closest approach (mm) | 10 | 23.8 | +13.80 | spec = rule minimum; worst at 60.00 deg (trigger cliff_bow_left/cliff_side_left; cap mass, tyre friction 0.3); under the rule at no angle | edge_sweep | PASS |
| 11 | Turn on the spot at the 50 deg/s yaw cap, stand pose, every approach angle of the tail to the edge, 45 ms, closest approach (mm) | 10 | 19.6 | +9.60 | spec = reversing rule (the tail-swing rule uses it); worst at approach 77.5 deg (edge 156 mm from the turn centre), trigger cliff_stern_right; at rest 19.9 mm; 16 approach angles | edge_turn | PASS |
| 12 | Arc at the speed cap and the 50 deg/s yaw cap, forward, stand pose, every start heading, 45 ms, closest approach (mm) | 15 | 22.8 | +7.80 | spec = rule minimum; worst turning right from heading 45.0 deg, trigger cliff_bow_left | edge_turn | PASS |
| 13 | Edge margins with a 7.5 deg half-angle sensor cone (15 deg full angle; any part of the spot on the desk reads desk): worst margin less its rule (mm) | 0 | 5.3 | +5.30 | spec gives no beam width (assumption); worst case forward_stand_85deg; under its rule: none | edge_cone | PASS |
| 14 | Edge margins with a 12.5 deg half-angle sensor cone (25 deg full angle; any part of the spot on the desk reads desk): worst margin less its rule (mm) | 0 | 2.3 | +2.30 | spec gives no beam width (assumption); worst case forward_stand_85deg; under its rule: none | edge_cone | PASS |
| 15 | Edge margins at floor friction 0.3 on a desk sloping down towards the edge at the 5 deg day-one rating: worst margin less its rule (mm) | 0 | 13.3 | +13.30 | worst case depth_fault_stand; under the rule: none | edge_slope | PASS |
| 16 | Edge margins at floor friction 0.3 on a desk sloping down towards the edge at the 7 deg stop-and-sit slope: worst margin less its rule (mm) | 0 | 11.1 | +11.10 | worst case depth_fault_stand; under the rule: none | edge_slope | PASS |
| 17 | Turn on the spot at the 50 deg/s yaw cap over a desk edge, the spec's cases (stand): worst closest approach (mm) | 10 | 20.9 | +10.88 | spec = the tail-swing rule (reversing minimum, 10 mm); worst of 32 runs; at rest 21.1 mm; every approach angle and the tall pose in edge_turn | spin_edge | PASS |
| 18 | Edge stop at floor friction 0.3 and 0.4, revision B speed caps: does the robot stay on the desk | stops on the desk | stops on the desk in every case | - | 96 straight-line runs and 32 turning runs; see results/lowmu_cliff.json | lowmu_cliff | PASS |
| 19 | Edge margin at floor friction 0.3-0.4, worst forward at the cliff-only cap (mm) | 15 | 26 | +11.00 | spec = rule minimum; closest approach; worst: stand 70 deg | lowmu_cliff | PASS |
| 20 | Edge margin at floor friction 0.3-0.4, depth sensor wrongly confirming floor at the floor-confirmed cap (mm) | 10 | 26.1 | +16.10 | spec = single-fault rule minimum; closest approach | lowmu_cliff | PASS |
| 21 | Turn on the spot at the 50 deg/s yaw cap over a desk edge at floor friction 0.3-0.4: worst contact-to-edge margin (mm) | 10 | 20.5 | +10.50 | spec = reversing rule (the tail swing uses it); closest approach; worst of 32 runs; at rest 21.1 mm | lowmu_cliff | PASS |
| 22 | Slope: first failure on a held slope at floor friction 0.3, any pose and direction tried (deg) | 9.25 | 9 | -0.25 | tall pose, side slope, yaw slip; holds at 8.75; 1.29x the 7 deg rule; the tilt table at 3 deg/s gives 10.0 (late) | lowmu_tilt | FAIL (listed P13) |
| 23 | Slope: first failure on a held slope at floor friction 0.4, any pose and direction tried (deg) | 12 | 11.5 | -0.50 | tall pose, side slope, yaw slip; holds at 11.25; 1.64x the 7 deg rule; the tilt table at 3 deg/s gives 12.1 (late) | lowmu_tilt | FAIL (listed P13) |
| 24 | Slope: first failure on a held slope at floor friction 0.5, any pose and direction tried (deg) | 14 | 13.2 | -0.75 | tall pose, side slope, yaw slip; holds at 13.00; 1.89x the 7 deg rule; the tilt table at 3 deg/s gives 14.3 (late) | lowmu_tilt | FAIL (listed P13) |
| 25 | Slope: first failure at floor friction 0.5 over the 7 deg rule ('a factor of 2 at friction 0.5') | 2 | 1.89 | -0.11 | spec safety_limits.slope.basis; held-slope first failure 13.25 deg | lowmu_tilt | FAIL (listed P13) |
| 26 | Slope rule below the first failure at the lowest friction tried (0.3) (deg) | 7 | 9 | +2.00 | spec = the stop-and-sit slope; 1.29x | lowmu_tilt | PASS |
| 27 | Knock (rev C profile): held force at the bill tip (N) | 8 | 6.71 | +1.29 | spec = held-force limit; N1 capped at 0.40 N-m, 3.0 deg past contact | knock | PASS |
| 28 | Knock (rev C profile): impact peak at the final-approach speed, soft cap (N) | 12 | 6.73 | +5.27 | spec = impact limit; tip stiffness 30000 N/m and damping ratio 0.50 are estimates; effective mass at the tip 2.02 kg (reflected rotor inertia 0.028 kg m2, unverified) | knock | PASS |
| 29 | Knock (rev C profile): impact peak, worst of tip 3x stiffer and light damping (N) | 12 | 8.15 | +3.85 | sensitivity to the two contact estimates | knock | PASS |
| 30 | Knock (rev C profile): bill tip speed at contact (m/s) | 0.025 | 0.023 | +0.00 |  | knock | PASS |
| 31 | Knock (rev C profile as written): impact peak in any phase with the surface 10 mm lower to 10 mm higher than estimated (N) | 12 | 7.8 | +4.20 | spec surface rule allows 10 mm; a higher surface is met during the move at the normal caps, before the 0.40 N-m cap applies; by surface error -10 mm 0.0 N, +0 mm 6.7 N, +2.5 mm 7.8 N, +5 mm 7.8 N, +8 mm 7.8 N, +10 mm 7.7 | knock | PASS |
| 32 | Knock (rev C profile as written): held force with the surface 10 mm lower to 10 mm higher than estimated (N) | 8 | 7.8 | +0.20 | the press target is set from the estimated contact, so a higher surface is pressed further; worst at +2.5 mm | knock | PASS |
| 33 | Revision C: forward at the 0.15 m/s cliff-only cap, every approach angle, closest approach (mm) | 15 | 15.5 | +0.53 | sweep 16.2 mm at 51.25 deg; finer start and phase grid 15.53 mm at 51.25 deg (exp_revc straight, forward_fine) | revc_claims | PASS |
| 34 | Revision C: depth sensor wrongly confirming floor at 0.18 m/s (single fault), every approach angle (mm) | 10 | 12.7 | +2.71 | sweep 12.8 at 0.00 deg; fine 12.71 | revc_claims | PASS |
| 35 | Revision C: floor-confirmed cap with the depth rule working, braking to the cliff-only cap (mm) | 15 | 16.2 | +1.20 | worst at 52.50 deg | revc_claims | PASS |
| 36 | Revision C: reverse by retracing (allowance 200 mm), headings 0-180 deg, reverse-leg closest approach (mm) | 10 | 17.5 | +7.50 | worst at heading 52.50 deg; reverse leg at most 0.81 mm closer than the forward leg | revc_claims | PASS |
| 37 | Revision C: turn on the spot at 50 deg/s, every approach angle, ray and cone, 45 and 60 ms (mm) | 10 | 14.8 | +4.80 | worst at approach 40.0 deg | revc_claims | PASS |
| 38 | Revision C: arc at 30 deg/s with the faster wheel at the cap (0.112 m/s), left and right, every heading (mm) | 15 | 18 | +3.00 | worst at heading 37.5 deg | revc_claims | PASS |
| 39 | Revision C: forward on a 1.99 deg slope, every direction tried, 60 ms cone (mm) | 15 | 16.1 | +1.10 | worst downhill direction 180 deg from the edge normal, at 52.50 deg | revc_claims | PASS |
| 40 | Revision C: forward on a 7 deg slope, every direction tried, 60 ms cone (mm) | 15 | 16.6 | +1.60 | worst downhill direction 0 deg from the edge normal, at 88.75 deg | revc_claims | PASS |
| 41 | Revision C: depth fault on a 1.99 deg slope, every direction tried, 60 ms cone (mm) | 10 | 12.5 | +2.50 | worst downhill direction 0 deg from the edge normal, at 0.00 deg | revc_claims | PASS |
| 42 | Revision C: retrace on a 1.99 deg slope, every direction tried, 60 ms cone (mm) | 10 | 17.5 | +7.50 | worst downhill direction 0 deg from the edge normal, at 82.50 deg | revc_claims | PASS |
| 43 | Revision C: retrace on a 7 deg slope, every direction tried, 60 ms cone (mm) | 10 | 17.7 | +7.70 | worst downhill direction 0 deg from the edge normal, at 82.50 deg | revc_claims | PASS |
| 44 | Revision C: turn on the spot on a 1.99 deg slope at the cap in force there (50 deg/s), four directions (mm) | 10 | 14.2 | +4.20 | worst 1.99_dir0 at approach 40.0 deg | revc_claims | PASS |
| 45 | Revision C: turn on the spot on a 7 deg slope at the cap in force there (30 deg/s), four directions (mm) | 10 | 12.9 | +2.90 | worst 7_dir0 at approach 60.0 deg | revc_claims | PASS |
| 46 | Revision C: arcs on a 1.99 deg slope, three directions (mm) | 15 | 17.3 | +2.30 | worst 1.99_dir0 at heading 15.0 deg | revc_claims | PASS |
| 47 | Revision C: arcs on a 7 deg slope, three directions (mm) | 15 | 18.1 | +3.10 | worst 7_dir0 at heading 45.0 deg | revc_claims | PASS |
| 48 | Revision C: set down with a floor spot up to 10 mm past the edge (at or behind the rule), then forward from rest (mm) | 15 | 15.7 | +0.70 | 102 placements | revc_claims | PASS |
| 49 | Revision C: set down closer than the rule, then forward: how much closer the robot then moved (mm) | 0 | 0 | +0.00 | lowest placement 14.5 mm | revc_claims | PASS |
| 50 | Revision C: back-off when set down with the bow row over the edge: how much closer any wheel moved (mm) | 0 | -0 | +0.00 | 0-60 deg, bow spot 2-25 mm past | revc_claims | PASS |
| 51 | Revision C: back-off with no retrace allowance on a shelf, cone (mm) | 10 | 8.6 | -1.40 | back edge 12 mm behind the tail; bench-gated | revc_claims | FAIL (listed C-22) |
| 52 | Revision C: brake margin (step), standing, facing downhill, every slope to the stop-and-sit slope, at the brake in force | 2 | 2.14 | +0.14 | design_0 2.475, design_1.99 2.325, design_2 2.583, design_5 2.333, design_7 2.139, cap_0 2.475, cap_1.99 2.35, cap_2 2.611, cap_5 2.333, cap_7 2.167 | revc_claims | PASS |
| 53 | Revision C: held slope, standing, first failure at friction 0.3 (deg) | 9.25 | 9.25 | +0.00 | spec = safety_limits.slope.first_failure_by_friction_deg (standing basis) | revc_claims | PASS |
| 54 | Revision C: held slope, standing, first failure at friction 0.4 (deg) | 12 | 12 | +0.00 | spec = safety_limits.slope.first_failure_by_friction_deg (standing basis) | revc_claims | PASS |
| 55 | Revision C: held slope, standing, first failure at friction 0.5 (deg) | 14 | 14 | +0.00 | spec = safety_limits.slope.first_failure_by_friction_deg (standing basis) | revc_claims | PASS |
| 56 | Revision C: knock impact, surface within the 10 mm tolerance, nominal tip and both contact variants (N) | 12 | 8.14 | +3.86 | -10 0.00, 0 6.73, 2.5 7.80, 5 7.78, 8 7.75, 10 7.71, 12 7.71, 10_tip_3x_stiffer 8.14, 10_light_damping 7.89 | revc_claims | PASS |
| 57 | Revision C: knock held force, same cases (N) | 8 | 7.81 | +0.19 | -10 0.00, 0 6.71, 2.5 7.80, 5 7.77, 8 7.74, 10 7.71, 12 7.68, 10_tip_3x_stiffer 7.81, 10_light_damping 7.37 | revc_claims | PASS |
| 58 | Revision C: no fall in any exp_revc.py run at the revision C limits | no fall | no fall | - | refused information cases excluded | revc_claims | PASS |

safety rows: 58; missing results: none

Rows not shown as safety rows because the candidate refuses those modes are information rows. Their figures are unchanged. Unrestricted reverse: 9.3 mm stand and 5.3 mm tall with a ray, 6.1 mm with the cone. Reversing arcs: 8.9 / 4.5 mm. Forward in tall: 12.7 mm with the cone.

The cliff.json "stays on the desk" row passes. Its "4 of 17 cases under their rule" are the 0.35 m/s fault-speed runs and unrestricted reverse, neither of which is a candidate limit.

### Extra coverage (tools/extra_cover.py, 43 cases, all at the candidate's slope-mode caps where slope >= 2 deg; cone; 60 ms unless the key says 45)

| Key | Case | Rule | Worst | Margin | Verdict |
|---|---|---|---|---|---|
| forward_2_dir0 | forward, slope 2 deg, direction 0.0, at 88.75 deg | 15 | 16.7 | +1.7 | PASS |
| forward_2_dir45 | forward, slope 2 deg, direction 45.0, at 88.75 deg | 15 | 16.7 | +1.7 | PASS |
| forward_2_dir90 | forward, slope 2 deg, direction 90.0, at 88.75 deg | 15 | 16.7 | +1.7 | PASS |
| forward_2_dir135 | forward, slope 2 deg, direction 135.0, at 88.75 deg | 15 | 16.8 | +1.8 | PASS |
| forward_2_dir180 | forward, slope 2 deg, direction 180.0, at 88.75 deg | 15 | 16.8 | +1.8 | PASS |
| forward_3.5_dir0 | forward, slope 3.5 deg, direction 0.0, at 88.75 deg | 15 | 16.7 | +1.7 | PASS |
| forward_3.5_dir45 | forward, slope 3.5 deg, direction 45.0, at 88.75 deg | 15 | 16.7 | +1.7 | PASS |
| forward_3.5_dir90 | forward, slope 3.5 deg, direction 90.0, at 88.75 deg | 15 | 16.8 | +1.8 | PASS |
| forward_3.5_dir135 | forward, slope 3.5 deg, direction 135.0, at 88.75 deg | 15 | 16.8 | +1.8 | PASS |
| forward_3.5_dir180 | forward, slope 3.5 deg, direction 180.0, at 88.75 deg | 15 | 16.8 | +1.8 | PASS |
| forward_5_dir0 | forward, slope 5 deg, direction 0.0, at 88.75 deg | 15 | 16.6 | +1.6 | PASS |
| forward_5_dir45 | forward, slope 5 deg, direction 45.0, at 88.75 deg | 15 | 16.6 | +1.6 | PASS |
| forward_5_dir90 | forward, slope 5 deg, direction 90.0, at 88.75 deg | 15 | 16.8 | +1.8 | PASS |
| forward_5_dir135 | forward, slope 5 deg, direction 135.0, at 88.75 deg | 15 | 16.8 | +1.8 | PASS |
| forward_5_dir180 | forward, slope 5 deg, direction 180.0, at 88.75 deg | 15 | 16.8 | +1.8 | PASS |
| forward45_1.99_dir0 | forward, slope 1.99 deg, direction 0.0, at 88.75 deg | 15 | 16.7 | +1.7 | PASS |
| forward45_1.99_dir90 | forward, slope 1.99 deg, direction 90.0, at 88.75 deg | 15 | 16.7 | +1.7 | PASS |
| forward45_1.99_dir180 | forward, slope 1.99 deg, direction 180.0, at 88.75 deg | 15 | 16.7 | +1.7 | PASS |
| depth_fault45_1.99_dir0 | depth fault, slope 1.99 deg, direction 0.0, at 52.5 deg | 10 | 14.9 | +4.9 | PASS |
| depth_fault45_1.99_dir90 | depth fault, slope 1.99 deg, direction 90.0, at 52.5 deg | 10 | 15.2 | +5.2 | PASS |
| depth_fault45_1.99_dir180 | depth fault, slope 1.99 deg, direction 180.0, at 52.5 deg | 10 | 15.1 | +5.1 | PASS |
| forward45_7_dir0 | forward, slope 7 deg, direction 0.0, at 88.75 deg | 15 | 16.6 | +1.6 | PASS |
| forward45_7_dir90 | forward, slope 7 deg, direction 90.0, at 88.75 deg | 15 | 16.7 | +1.7 | PASS |
| forward45_7_dir180 | forward, slope 7 deg, direction 180.0, at 88.75 deg | 15 | 16.9 | +1.9 | PASS |
| spin_2_dir0 | turn on the spot, slope 2 deg, direction 0.0, at 77.5 deg | 10 | 19.1 | +9.1 | PASS |
| spin_2_dir90 | turn on the spot, slope 2 deg, direction 90.0, at 77.5 deg | 10 | 19.0 | +9.0 | PASS |
| spin_2_dir270 | turn on the spot, slope 2 deg, direction 270.0, at 77.5 deg | 10 | 19.4 | +9.4 | PASS |
| arcs_2_dir0 | arcs, slope 2 deg, direction 0, at 52.5 deg | 15 | 19.5 | +4.5 | PASS |
| spin_4.5_dir0 | turn on the spot, slope 4.5 deg, direction 0.0, at 77.5 deg | 10 | 18.7 | +8.7 | PASS |
| spin_4.5_dir90 | turn on the spot, slope 4.5 deg, direction 90.0, at 77.5 deg | 10 | 18.8 | +8.8 | PASS |
| spin_4.5_dir270 | turn on the spot, slope 4.5 deg, direction 270.0, at 75.0 deg | 10 | 19.7 | +9.7 | PASS |
| arcs_4.5_dir0 | arcs, slope 4.5 deg, direction 0, at 45.0 deg | 15 | 18.7 | +3.7 | PASS |
| spin45_7_dir0 | turn on the spot, slope 7 deg, direction 0.0, at 60.0 deg | 10 | 13.6 | +3.6 | PASS |
| retrace_2_dir0 | retrace, slope 2 deg, direction 0, at 82.5 deg | 10 | 18.0 | +8.0 | PASS |
| retrace_4.5_dir0 | retrace, slope 4.5 deg, direction 0, at 82.5 deg | 10 | 17.9 | +7.9 | PASS |
| brake_design_3 | brake margin, step, standing, facing downhill, 3 deg, design mass, brake 1.8 | 2.0 | 2.5 | +0.50 | PASS |
| brake_cap_3 | brake margin, step, standing, facing downhill, 3 deg, cap mass, brake 1.8 | 2.0 | 2.5 | +0.50 | PASS |
| brake_design_4 | brake margin, step, standing, facing downhill, 4 deg, design mass, brake 1.8 | 2.0 | 2.417 | +0.42 | PASS |
| brake_cap_4 | brake margin, step, standing, facing downhill, 4 deg, cap mass, brake 1.8 | 2.0 | 2.417 | +0.42 | PASS |
| brake_design_6 | brake margin, step, standing, facing downhill, 6 deg, design mass, brake 1.8 | 2.0 | 2.25 | +0.25 | PASS |
| brake_cap_6 | brake margin, step, standing, facing downhill, 6 deg, cap mass, brake 1.8 | 2.0 | 2.25 | +0.25 | PASS |
| brake_design_6.5 | brake margin, step, standing, facing downhill, 6.5 deg, design mass, brake 1.8 | 2.0 | 2.194 | +0.19 | PASS |
| brake_cap_6.5 | brake margin, step, standing, facing downhill, 6.5 deg, cap mass, brake 1.8 | 2.0 | 2.222 | +0.22 | PASS |

Worst of the extra cases:
- forward: 16.6 mm (5 deg slope, 0.12 m/s);
- depth fault at 45 ms on 1.99 deg: 14.9 mm;
- spin at 7 deg with 45 ms: 13.6 mm;
- arcs: 18.7 mm;
- retrace: 17.9 mm;
- brake: 2.19 (6.5 deg, design mass).

## Failures

| ID | What | Evidence | Kind | Suggested fix |
|---|---|---|---|---|
| F1 | Held slope, any pose: the tall pose slides first, at 9.0 / 11.5 / 13.25 deg (friction 0.3 / 0.4 / 0.5). The spec states 9.25 / 12 / 14 for standing. The factor over the 7 deg rule at friction 0.5 is 1.89 (spec basis text 2.00). Four safety rows need known_conflicts entries (P13 / D3), and **none of them is bench-gated** | `exp_glide.lowmu_tilt` (rows 22 to 25 above); test `test_held_slope_first_failure_matches_spec` xfails | design (D3 not closed) | Refuse or leave TALL whenever slope mode is on (2 deg and up): the robot lowers to standing, so the standing figures cover every pose it can hold on a slope. Or state the worst-pose figures (13.25 / 11.5 / 9.0, factor 1.89) as the spec figures |
| F2 | The spec slope basis says tall's held figures are "13.0 / 11.25 / 9.0". The first two are the angles it *holds*; the third is the angle it *fails* at. lowmu_tilt gives holds 13.0 / 11.25 / 8.75 and fails 13.25 / 11.5 / 9.0. A 0.25 deg mismatch (tolerance 0.1) | `results/lowmu_tilt.json` (log lines "slope held: ... tall side") | spec text | Say "fails at 13.25 / 11.5 / 9.0 (holds 13.0 / 11.25 / 8.75)" |
| (gated) | Back-off with no retrace allowance on a shelf: 8.6 mm with the cone (rule 10) | `revc_claims.json` row 51 | bench-gated in DYN.md D-3 and CHANGES.md C-22: allowed in known_conflicts | none needed while the gate holds |

Script bugs found and fixed in the private copy (now in `proposals/dyn_sim.diff`; the version before this lane is kept as `evidence/prove-sim/dyn_sim.diff.before-prove-sim`):
1. `exp_glide.spin_edge` crashed because the candidate's `tail_swing_simulated_mm` no longer has `worst_at_90_deg_s_revision_A`. That information row is now written only when the spec states it. The at-rest row against `worst_at_yaw_cap` is "not comparable" when the spec figure's basis is exp_revc: it is now a closest approach over every angle with the cone, not an at-rest figure.
2. `report_text.py` found the level brake-margin claim by its old wording. It now matches "Brake margin (step), worst of".
3. `make_report.py` named the floor-confirmed glide result `glide_025` by hand. It now takes the name from the spec's floor-confirmed cap, `glide_018`. When the spec has the retrace rule it also requires `revc_claims`.
4. `run_all.sh` never ran `exp_revc.py`. It now runs `exp_revc.py` and the new `revc_claims.py` when the spec's reverse rule is retrace.

## Checks changed (none loosened in its rule or tolerance; scope changes listed openly)

All of these are in `dyn_sim.diff`:
- **Scope changed: rows for modes the candidate refuses.** These are the old safety rows for reverse into floor not driven over, wheels in TALL, and reversing arcs, in edge_sweep, edge_turn, edge_cone, edge_slope and lowmu_cliff. They are now *information* rows ("Refused by the spec's motion rules"), with the figure and verdict unchanged.
  - The safety rows of edge_cone and edge_slope now cover only the allowed cases. The refused cases get their own information row.
  - What rev C does allow (retrace, standing only, 30 deg/s arcs) is checked as safety rows by the new `revc_claims.py`, from exp_revc results.
  - This is a judgement that the firmware will enforce the refusals. Those refusals are not simulated: no firmware exists in the sim.
- **Brake rows.** The level row now takes the worst of the design and cap masses in the travelling poses. Design mass was added, which tightens the check; tall was dropped because tall does not travel. The 5 and 7 deg rows divide by the brake in force at that slope: 1.8 m/s² in slope mode, as the candidate spec says.
- **Knock rows** model the candidate's profile as the spec states it: N1 is capped for the whole descent and presses from the measured contact. A sensitivity row shows that capping only for the press gives 12.9 N at +10 mm, over the 12 N limit. So the firmware must apply the cap from the 25 mm point on.
- **known_conflicts.py.** 17 of the 21 rev B entries were removed. Each was either for a refused mode or is now agreed: knock, and the 7 deg brake with slope mode. Kept: 4 held-slope D3 rows (F1). Added: the bench-gated shelf back-off (C-22).
- **Tests.**
  - The xfail on the glancing reverse (D1) and on the knock 10 mm high (D5) applies only without the side sensors and the rev C knock profile. Both tests now pass outright.
  - The reverse-sweep test checks that the refused rows are information-only.
  - The proposal pattern also accepts C-n.
- **Cosmetic, not fixed.** The 60 ms sensitivity rows for refused cases in edge_sweep are not prefixed "Refused…". They are not safety rows.

## Not done

- No new clip was rendered. DYN already provides the glancing reverse case seen from above at half speed under the candidate rules: `evidence/dyn/reverse_glancing_edge_revc.mp4` (139 KB) and `.jpg` (20 KB). Its figures reproduce (command 9).
- The candidate spec was not changed. The firmware refusals (retrace only, standing only, slope mode) are assumed, not simulated.
- MuJoCo logged 4 "unstable simulation" warnings: three during the lowmu_tilt held-slope bisection (sit, stand and tall at friction 0.3, side), and one in exp_revc brake or hold. No result file reports a fall, and the bisection treats a blow-up as a failure trial. These were not traced one by one.
- Turning on the spot was simulated turning left only, as in DYN.
- Nothing on hardware.
