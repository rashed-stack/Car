# Independent audit of revision B

Audit date 2026-12-03. The auditor did not write revision B. Nothing was changed outside this file and `evidence/audit/`. Every rebuild and re-run happened on copies in a scratch directory, never in `rev-b/cad/out` or `rev-b/sim/results`. Nothing has been tested on hardware. Every simulated figure below depends on the estimates in `sim/gen_mjcf.py` ASSUMED and on the assumed cliff-sensor timing.

## Verdict: sound after fixes

The mechanical part of revision B reproduces exactly, and so do the budget and simulation figures. The authors' numbers are honest: every figure they report came out the same when re-run. Three problems must be fixed before parts are ordered:

1. **Spinning on the spot near the stern edge.** Turning at the 90 deg/s yaw cap with the new 45 ms edge-to-brake time leaves 0.95 mm, where revision B's own reversing rule asks for at least 10 mm. Revision B still quotes the old 20 ms figure for this case.
2. **Joint targets now allowed in normal builds.** Revision B lets neck, head and tail joint targets through in normal builds. Revision A allowed raw joint targets only in development builds. The change is not declared as a loosening, and the stated neck and head ranges still contain combinations that drive the head into the body.
3. **"Keel interface unchanged" is not literally true.** The identity chip's checksum inside `keel_interface` changed from CRC-32 to CRC-16, and a byte layout was added.

## 1. Budgets

Command: `cd design/rev-b && python3 budgets.py`, saved as `evidence/audit/budgets-run.txt`.

- Result: `RESULT: PASS (no failures; 3 warnings)`, with 369 PASS lines. The output is byte-identical in size (44,945 bytes) to the authors' `budgets-report.txt`.
- The 3 warnings are the same three as revision A: Wade is 140 g over brief 02's 2.5 kg guidance, the STS3250 at 12.6 V is unconfirmed, and the bill hides the camera's view below 12 degrees.

I diffed `design/budgets.py` against `rev-b/budgets.py` (`evidence/audit/budgets-revA-vs-revB.diff`).

**No check was removed. Every changed check is equal or stricter, with one note:**

- **Heights.** The tolerance tightened from 1.5 / 3.5 mm to 1.0 mm, but the method changed: the crest tip is now turned about the tail-wheel axle. The new method agrees with the CAD.
- **Brake margin.** The closed form is kept as `brake_margin_quasi_static` (2.99). The headline `brake_margin` is now the simulated step value (2.38) against a new rule of at least 2.0. Revision A had no numeric rule, so this is new, not loosened.
- **Bow cliff.** Revision A checked a 40 ms reaction. Revision B checks a 45 ms worst case with stated margins of 15, 10 and 10 mm, plus four simulated margins. This is stricter.
- **Hip static torque.** The formula now subtracts the hub-motor weight and half the arm's weight. I checked the physics: (8.12 − 2.55) N × 47.7 mm − 0.196 N × 23.9 mm = 0.261 N-m, which is correct. The simulation gives 0.229.
- **Prose checks.** These fall back to WARN only if `rev-b/MASTER_SPEC.md` is missing. It exists, so they run at FAIL level, and all pass.
- **Note: stopping distances are not re-checked with the 45 ms timing.** The stopping-distance checks still use `react = 0.020` (`forward_0.20`, `forward_0.35`, `reverse_0.10`). Neither budgets.py checks the tail swing at the yaw cap. This is where must-fix 1 hides.

## 2. CAD

Commands, run in a clean scratch copy of `rev-b/cad` plus `rev-b/spec.json`, with no `out/` directory:

- `build.py --no-wade`: 67 parts, 0 fallbacks, 0 invalid solids, 68 s (`evidence/audit/cad-build.txt`).
- `check.py`: **22 PASS, 1 WARN, 0 FAIL, 1 INFO** (`cad-check.txt`). This matches the authors.
- `expressive.py`: **15 of 15 poses free**, each inside the clamp of range less 2 degrees (`expressive.txt`).

I diffed `cad/check.py` against the revision B copy (`cad-check-revA-vs-revB.diff`):

- **Mass check.** The CAD estimate now adds each row's `mass_not_modelled_g`. This is legitimate bookkeeping, but it can absorb anything. For example, glide_tub is 76.4 g modelled plus 22 g of estimated ribs and inserts.
- **Skeg check, loosened.** The threshold went from "at least 15 mm" to "matches the stated figure within 1 mm and at least 4 mm". This is loosened, but it is declared in M20 as a correction of a false revision A claim. The measured clearance is 9.2 / 11.4 / 13.3 mm.
- **Sweep grids.** These now follow the spec ranges, end points included, which is better than before. But the ranges themselves were cut (M3, M11): H2 from −45..+40 to −30..+35, H3 from ±30 to ±20, N1 from +85 to +75, N2 from +120 to +90. The sweeps pass partly because the ranges shrank. This is declared, but the stated minimums ("yaw 90, pitch 25, roll 15") have no source in revision A's spec or prose.

Acceptance points, all confirmed in my run:

| Point | Result |
|---|---|
| Purchased-part overlaps | 0 pairs |
| Different-link overlaps | 0 pairs |
| Parts outside their shell | 0 |
| Head sweep | 350 of 350 poses free; H1 ±150, H2 −30..+35, H3 ±20 |
| N1 and N2 sweeps | N1 free over −50..+75; N2 free over −45..+90 |
| Combined neck map | **WARN: 310 of 378 free.** With the head at zero, 7 of 63 (N1, N2) cells collide; at N1 −50 / N2 −45 the head overlaps the body by about 170 cc |
| Heights | CAD 308.8 / 315.6 / 318.1 against spec 309.0 / 316.0 / 318.2, all within 1 mm |
| Tall pose | Hip 33 degrees, exactly at the clamp (35 − 2), with no margin; the simulation reaches 32.6 |
| Crest | Free at 5, 35 and 65 degrees; crest-flat 290.0. The camera shutter wire, slide and spring are not modelled |
| Speaker chamber | 61.4 cc net |
| STEP files | Both assemblies re-import valid: 4.78 MB and 4.97 MB |

I rendered side by side with the revision A renders and looked at all four images: `evidence/audit/audit_compare_*.jpg` (hero, side, standing side, cutaway). **It is the same calm duck.** The head is slightly longer at the back and taller, the crest is a little smaller, and the eyes, bill and body are unchanged. In the cutaway nothing sticks out of the head.

## 3. Simulation

Commands, run in a scratch copy of `rev-b/sim` with `MUJOCO_GL=egl`:

| Command | Result |
|---|---|
| `gen_mjcf.py --all --check` | 2505.0 / 2360.0 / 2640.0 g; centre of mass error under 0.05 mm |
| `exp_glide.py` | All experiments ran, 133 s |
| `exp_wade.py` | Ran |
| `pytest -q tests` | 15 passed |
| `make_report.py` | 50 agree, 19 not comparable, 1 exceeds rating, 8 disagree, the same as CHANGES.md |

Logs are in `evidence/audit/sim-*.txt`.

My figures against what CHANGES.md claims:

| Item | Claimed | My run |
|---|---|---|
| Cliff-only, worst case | 20.1 mm | 20.1 |
| Depth rule, worst case | 25.5 mm | 25.5 |
| Depth single fault | 17.5 mm | 17.5 |
| Reversing | 10.1 mm | 10.1 (rule 10: **0.1 mm to spare**) |
| Knock, held / impact / sensitivity | 6.4 / 6.5 / 8.4 N | 6.45 / 6.47 / 8.39 |
| Knock tip speed | ≤ 0.025 m/s | 0.0223 |
| Brake step margin | 2.38 (rule 2) | 2.38 |
| Slope, first failure at friction 0.5 | 14.0 deg | 14.0 |
| Hip command at 60 deg/s, cap mass | 1.26 N-m (cap 1.41) | 1.26 |
| Hip peak output | 0.87 N-m | 0.867 |
| Hip static | 0.261 N-m | sim 0.229 |

**Low friction, my addition** (`evidence/audit/lowmu.py`, `lowmu_tilt.py` and their JSON). The authors' worst case stops at floor friction 0.5.

- **Desk edge.** At friction 0.3 and 0.4, design and cap mass, three sampling phases, no case fell. Minimum margins: forward square 25.6, forward 70 deg 20.1, tall 36.5, depth single fault at 0.25 m/s 17.4, reverse 10.1, reverse at 30 deg 22.7 mm. **The edge margins hold at low friction.**
- **Slope.** The first failure falls with friction:

  | Friction | First failure (tall pose, side slope) | Ratio to the 7 degree rule |
  |---|---|---|
  | 0.5 | 14.0 deg | 2.0x |
  | 0.4 | 12.0 deg | 1.7x |
  | 0.3 | 10.0 deg | 1.4x |

  Rear lift-off at friction 0.3 comes from 11.6 degrees. **The "factor of 2" for slopes is true only at friction 0.5 and above.**

- **Tilt table, tall pose.** The first failure at friction 1.5 is 20.1 degrees, only 0.1 degrees above the 20 degree floor. The spec's static figure is 23.3 degrees.

## 4. Consistency

**Changes are in the spec.** Every joint, part and safety-limit value named in the M and D rows is in `spec.json`. I diffed every joint field and every `safety_limits` leaf from A to B. Spot checks also matched for:

- dock, wheelbase, fields of view, skeg and link;
- pin map, gender rule, policy defaults and Joy;
- envelope and hub motor;
- the contribution at USD 1,399 (recomputed: 437 / 373 / 276).

**Totals.** budgets.py recomputes mass, links, price lines, power and runtime, and all pass. Separately:

- Fall energy: 2.505 × 9.81 × 0.75 = 18.4 J. Correct.
- Sit budget: 125 + 958 + 200 = 1283 ms. Adding the 100 ms heartbeat detection, which the budget leaves out, gives 1383 ms, still under 1500.

**Stale values still in the spec or prose:**

- **Tail swing.** `stability.stop_distance_mm.tail_swing_at_yaw_cap` 20.8, and MASTER_SPEC "stops it in 20.8 mm, inside the 28 mm lead". Both use 20 ms; see must-fix 1.
- **Stopping distances.** MASTER_SPEC "Stopping distance with 20 ms reaction: 14.0 mm from 0.20 m/s" and the `stop_distance_mm` values all use 20 ms, not the stated 45 ms worst case.
- **Kinetic energy** is not given at the new 0.25 m/s top speed (0.078 J).
- `risks[12]` still says "2.54 kg design".
- `audit.still_open[2]` and MASTER_SPEC line 1303 still say "+/-45 degrees of pitch".
- **Wade heights.** `undercarriages.wade.envelope_with_duck_mm` updates only the ready stance (465). The crest-flat 442 should be 446 (sitting crest-flat 286 → 290), and walking carriage 406 / 392 are revision A's. This is acknowledged as not done.
- `privacy_crest[1]` "Covered by the blade" should say the shutter slide.

**Less safe than revision A?** Every speed cap is equal or lower, and the new rules add to the old ones. Two exceptions:

- **D5d** loosens `realtime_controller.rule` (must-fix 2).
- **The skeg check** is loosened, which is declared and is not a safety rule.

Other changes:

- **Thermal SLOW and reflex sits.** Reflex sits are exempt from thermal SLOW at 45 deg/s, which is above the halved 30 deg/s. This is stated and reasoned, and is no faster than revision A's halved 45.
- **Pick-up detection.** It now needs *both* hip loads to reverse. Revision A's "wheel load gone" was undefined, so this is not a loosening.

**Hard limits.**

| Limit | Status |
|---|---|
| Mass | 2505 g ≤ 2750: holds |
| Tip-over | 22.7 / 26.0 / 23.3 deg: holds |
| Ten powered joints | Holds |
| Keel interface unchanged | Not literally (must-fix 3) |

**Files.**

- No file over 5 MB outside the git-ignored `cad/out`.
- `.gitignore` covers `cad/out`, `sim/results`, `sim/media`, `sim/models` and `__pycache__` (checked with `git check-ignore`).
- 6 JPEG evidence images, each under 300 KB.
- No model tier names or IDs: a grep for opus, sonnet, haiku, claude-<digit> and gpt- finds none.

**Choices to note:**

- **glide_tub 98 g** was set to clear budgets' surface-times-wall floor of 97 g (M21 says so). The CAD models 76.4 g, the surface estimate is 138 g, and revision A had 120 g. The 245 g headroom covers it, but it is a number chosen to pass a check, not a measurement.

## 5. SPEC_ISSUES coverage

R = resolved by a spec change; D = deferred with a reason; **M = missed** (no row and no note).

| Package | Resolved | Deferred | Missed |
|---|---|---|---|
| cad (22) | 1–18 (M1–M20), 21 (D6) | 19, 20, 22 (CAD choices) | none |
| drawings (14) | 1 M13, 2 M20, 3 M25, 4 M28, 5 M26, 6–7 M27, 8 M9, 9 D6, 10 D5f, 13 M4, 14 M6 | 11, 12 (bookkeeping, a few grams) | none |
| sim (9) | 1 M1/D4a, 2 M13, 3 D4b, 4 D4c, 5 D6, 6 D3d, 7 D2a, 8 D3a/D3b | 9 (assumptions remain, cliff timing now stated) | none |
| protocol (22) | 1 M13, 2 D5b, 3 D4a, 4 D5d (see must-fix 2), 5 D3f, 6–8 D5a, 9 D5e, 10 (go pace via D5e, uncited), 11–16 D5c, 17 D2c, 18 D5f, 19–21 D5c, 22 D5b | none | none |
| firmware (15) | 1 D5a, 2–4 D5f, 5–6 D5c, 8 D6, 14 D3f/D5b, 15 D5b | 12 D7g | **7** (hub-motor protocol unverified), **9** (depth driver missing, so the cap stays 0.20), **10** (wheel compensation during sit/stand, spec silent), **11** (steady gaze), **13** (protocol state transitions) |
| brain A1–A13 | 8 (floor-loss slowing at the brake rate), 12 (cap now 0.25) | Rest left to packages, listed in "not resolved" | none |
| brain B14–B26 | 14–19 D5e, 20–23 D7d, 25 M13, 26 D6, 24 (`schema_note`, no CHANGES row) | none | none |
| brain D1–D13 | 1, 3, 6, 9, 11 (12 s), 13 | 2, 4, 5, 7, 8, 10 | **12** (output-style rule) |
| persona A1–A9 | 1 D7d, 2 D7a, 4 D7b, 5 D7a, 6 D7c, 9 D6 (uncited) | 3, 8 | **7** (spec says six skills ship; the package ships twelve) |
| persona B1–B8 | none | 1 | **2–8** (implementation items, not spec, but not mentioned) |
| docs (12) | 1, 11, 12 D7e, 3 D6, 4 D1, 5 D2, 6 D3a, 9 D7f | none | **2** (legs-in-public: a genuine spec self-conflict), **7** (gateway cost), **8** (trademark/counsel cost), **10** (Gulf certification figure inconsistent) |

## 6. APPLY.md dry read

- **Step 2.** The copy list and the `sed` on `core.py` are correct (revision A's line is `os.path.join(CAD_DIR, "..", "design", "spec.json")`). Missing: `print_guide.py` / `PRINT_GUIDE.md` regeneration, and updating `cad/SPEC_ISSUES.md`, `README.md` and `VERIFICATION.md`. The Wade build runs for the first time here, untried.
- **Step 4.** The required `gen_limits.py` code change is described, not supplied. The step cannot be run as written until someone writes it.
- **Step 6.** The expected counts are **stale**: "51 agree … 7 disagree". The final run, and mine, give 50 agree and 8 disagree. As written, the step would report a false mismatch.
- **Step 8.** Missing: `persona/expressions.json` and `brain/risha_brain/data/expressions.json` "working" frames use **H2 −31**, outside the new clamp of −28. Without an edit they will be clamped silently or rejected.
- **Steps 3, 7, 8 and 9** (drawings, brain, persona, docs) were not tried. Their expected results are predictions.
- **No step marks the packages' SPEC_ISSUES.md entries** as resolved.
- **Steps 0, 1, 5 and 10:** no failure expected. Step 5's nine failing firmware tests are listed with fixes.

## Must-fix

**MF1. Tail swing at the yaw cap.**
- **Evidence:** the spec's tail speed at 90 deg/s is 0.251 m/s. With the stated 45 ms worst case, the stop is 0.251 × 0.045 + 0.251² / (2 × 2.0) = 27.05 mm against the 28 mm stern outboard lead: 0.95 mm left. Revision B's reversing rule is at least 10 mm. The spec and MASTER_SPEC still quote 20.8 mm, computed with 20 ms.
- **Fix:** cap the yaw rate at 65 deg/s (69.2 deg/s leaves exactly 10 mm), or prove a larger figure with a spin-at-edge simulation. Add a budgets.py check, and restate every `stop_distance_mm` with the 45 ms timing.

**MF2. Joint targets in normal builds (D5d).**
- **Evidence:** revision A allowed raw joint targets only in development builds with the jumper fitted. Revision B accepts N1, N2, H1, H2, H3 and T1 targets in every build. The CAD neck map shows 68 of 378 in-range combinations colliding, 7 of 63 with the head at zero, for example N1 −50 / N2 −45 with about 170 cc of head-into-body overlap. The kinematic dry run is "not implemented". The acceptance table says no rule was loosened.
- **Fix:** either keep revision A's rule, or add a spine-enforced neck and head keep-out (the CAD map) to `safety_limits` and the firmware before enabling joint targets. In both cases, declare D5d as a loosening in CHANGES.md.

**MF3. Keel interface.**
- **Evidence:** `keel_interface.identity_chip.contents[5]` changed from CRC-32 to CRC-16/CCITT-FALSE, and a byte layout was added (D5f). The acceptance table says "keel interface unchanged".
- **Fix:** keep CRC-32 and change the firmware, or record this as an explicit keel-interface change approved by the lead, with the hard-limit statement corrected. The connector layout (3.0 mm pitch, from memory) should also be marked as an addition to check against a real Micro-Fit housing.

## Should-fix

- **Slope rule.** State its friction basis or lower it. At friction 0.3 the first failure is 10.0 degrees, 1.4x the 7 degree rule.
- **Reverse margin.** At 10.1 mm against the 10 mm rule, there is no room for error in the assumed sensor timing. Confirm it on the bench before relying on it.
- **Stale text.** Fix everything listed in section 4: stopping distances, kinetic energy at 0.25 m/s, `risks[12]`, ±45 pitch, Wade heights, privacy crest wording.
- **Head range minimums.** Cite the source of "yaw 90, pitch 25, roll 15", or drop it.
- **APPLY.md.** Fix step 6's counts and step 8's H2 −31 frames, and add a step to close the SPEC_ISSUES files.
- **Missed SPEC_ISSUES.** Write the missed entries into CHANGES.md as deferred with a reason, at least docs 2 (a spec self-conflict).
- **glide_tub.** Mark 98 g as an estimate that may grow toward 120–138 g.

## Not done in this audit

- The protocol and firmware apply trial was not re-run. The authors' `evidence/apply-trial.txt` is taken as reported.
- Drawings, brain, persona and docs were not regenerated.
- The Wade CAD was not rebuilt.
- No spin-at-edge simulation was written. MF1 rests on the spec's own closed form.
- The camera shutter and keel connector fit were not checked in the CAD, because they are not modelled.
