# Independent review of the founder documents (docs/) and cross-package agreement: findings F1-F11

Reviewer's private copy: `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-body/docs/robot` (made with `tar`, as `rsync` is not installed; same exclusions as the brief). Nothing was run inside `/home/user/Car/robot`. All heavy runs used `nice -n 19`, one at a time.
`$S` below = `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-body/docs`; `$P` = `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin/python`.

## What reproduced

| Claim | Command (in the copy) | Result |
|---|---|---|
| `bom.py` totals 1,360.84 / 1,336.94 / 575 | `python3 bom.py` | Same; BOM.csv/BOM.md byte-identical to the repository |
| `gen_risks.py` 19 risks | `python3 gen_risks.py` | Same, byte-identical |
| `check_docs.py` PASS, 573 figures, 90 labelled | `python3 check_docs.py` | Same |
| `budgets.py` PASS, 3 warnings | `python3 budgets.py` | 377 passed, 3 warnings, 0 failures |
| drawings `check.py` 141 passed | `$P check.py` | 141 passed, 0 failed |
| sim masses 2,505 / 2,360 / 2,640 g | `$P gen_mjcf.py --all --check` | Same |
| sim desk edge 20.1 / 25.5 / 17.5 / 10.1 mm; knock 6.45 / 6.47 N | `$P exp_glide.py cliff knock` | Same (60 s) |
| BUSINESS.md money: 642 ex-works; landed 706/770/867; contribution 528/464/367 and 437/373/276; multiple 2.61 / 2.43; floor 1,438; batch cash; payback 580-1,340 | recomputed by hand | All arithmetic correct |

The arithmetic is right. The problems are in what was not simulated, what was not checked, and what the documents tell people to do.

---

## F1. Reversing in the tall pose leaves 6.0 mm at a desk edge, under the 10 mm rule (in the builders' own model)

- **Package:** sim (the false headline is repeated in docs: STATUS.md, SAFETY_AND_COMPLIANCE.md A6, BUILD_GUIDE.md 3.3, FOUNDER_DECISIONS.md 13, RISKS.md notes)
- **Severity:** blocker (a headline safety number is false; the robot could back off a desk)
- **Claim contradicted:** "Reversing at 0.05 m/s: worst 10.1 mm (rule 10 mm)" and "the robot stopped on the desk in every simulated case" (SIM_REPORT.md "In short"; STATUS.md; SAFETY A6). spec `safety_limits.cliff.worst_case_basis` says the worst case covers "every approach (... reversing square and at 30 degrees)".
- **Evidence:** `sim/exp_glide.py` line 879-881 runs the reversing worst case only in the `stand` pose. Nothing in the spec forbids reversing in `tall` (the go tool is refused only while seated; the cliff table has a tall stern figure, 20.0 mm). Running the package's own `cliff_run` in the tall pose:

```
pose mass   mu  phase  min margin (mm)  fell  sensor
tall design 0.5 0.0    6.38             False cliff_stern_left
tall design 0.5 6.7    6.03             False cliff_stern_left
tall cap    0.5 3.3    6.15             False cliff_stern_left
tall design 0.3 6.7    6.03 (tail roller 6.0; drive wheels 161 mm)
stand design 0.5 6.7   10.10  (the published figure)
MIN ('tall', 'design', 0.5, 6.7, 6.03)
```

  Every tall-pose reversing case is 6.0-6.5 mm, 4 mm below the 10 mm rule. That leaves even less room for the unmeasured 45 ms edge-to-brake time (each extra 10 ms costs 0.5 mm). Reversing at 30 degrees in tall is fine (19.2 mm). Turning on the spot in tall is fine (15.7 mm worst, `spin_tall.py`).
- **Reproduce:** `cd $S/robot/sim && nice -n 19 $P $S/rev_phase.py $S/robot/sim` (about 3 min), and `$S/rev_phase2.py` for the low-friction and 30-degree cases.
- **Suggested fix:** add `("tall", reverse_m_s, 0, True)` and the 30-degree tall case to the worst-case list in `exp_glide.cliff()`. Until the margin is restored, the spine should refuse reversing in tall, or cap reversing in tall lower. Update the 10.1 mm figure in SIM_REPORT, STATUS, SAFETY A6, BUILD_GUIDE 3.3, FOUNDER_DECISIONS 13 and RISKS. Add tall-pose reversing to the week-7 edge programme.

## F2. The plan charges the hand-built battery pack unattended, which the same documents forbid

- **Package:** docs (the conflict is also in spec.json)
- **Severity:** blocker (lithium-ion fire risk in the founder's home)
- **Claim contradicted:** BUILD_GUIDE.md line 114: "never leave the hand-built pack charging unattended". The same rule is in SAFETY A8, BOM.md line 194 and spec `risks[14].fallback`.
- **Evidence:** the documents also require the following:
  - BUILD_GUIDE.md week 8 / gate M3-G1 (line 73), PRD.md P3 (line 34) and PRD 10.4: "50 **unattended** sit, stand, glide 1 m, turn, **dock** cycles". A dock cycle makes the pad live, so the pack is charging.
  - BUILD_GUIDE week 10-11 (spec `plan.weeks[9..10]`): "The robot lives in the founder's home ... Soak in the founder's home", a self-docking robot.
  - RISKS.md risk 7: "Self-docking is what makes a 4.3-hour battery feel endless."
  - Only hand-built packs exist during the 12 weeks (BOM: 6 cells, 2 protection boards).

  No document says how the unattended docking gate or the home soak is to be run without unattended charging. One way would be a certified catalogue pack, a fire-safe enclosure or supervision.
- **Reproduce:** `grep -n -i unattended robot/design/spec.json robot/docs/*.md`
- **Suggested fix:** use a catalogue pack with UN 38.3 and IEC 62133 (or a ready-made protected 3S pack) for G1 and the home soak, or require a person present plus a fire-safe charging tray. State this in BUILD_GUIDE section 5 and in the G1 row. The founder decides; record it as a decision with an owner and a date.

## F3. `check_docs.py` misses 8 of 13 realistic wrong figures, including five safety limits

- **Package:** docs
- **Severity:** major (a check that cannot fail for most safety numbers; README tells the founder "must print RESULT: PASS")
- **Claim contradicted:** README.md: the checker "extracts mass, size, price, runtime and torque figures from every document and looks each one up in spec.json". VERIFICATION.md calls the broad scan "still weak" but does not measure how weak.
- **Evidence:** 13 one-line mutations applied to a copy (`$S/mutate.py`):

| Mutation | Caught? |
|---|---|
| STATUS: design mass 2,505 -> 2,550 g | yes |
| STATUS: budget USD 1,565 -> 1,465 | yes |
| STATUS: "0.25 m/s at most" -> 0.30 m/s | **no** |
| BUSINESS: materials USD 575 -> 625 | yes |
| BUSINESS: payment fees 45 -> 54 (table) | **no** |
| BUSINESS: "Contribution at USD 464" -> 484 | yes (broad scan only; the labelled rule skips "at USD") |
| BUILD_GUIDE: fall energy 18.4 J -> 8.4 J | **no** |
| BUILD_GUIDE: servo cut 68 C -> 78 C | **no** |
| BUILD_GUIDE: neck clutch release 1.6 -> 2.6 N-m | **no** (2.6 occurs somewhere in the spec) |
| BUILD_GUIDE: heartbeat loss 100 ms -> 300 ms | **no** |
| BUILD_GUIDE: edge gap "at least 15 mm forward" -> 5 mm | **no** |
| BUILD_GUIDE: pack protection 9.0 V -> 8.0 V | **no** |
| SAFETY: "8 N held" -> 18 N held | yes |

  Result: `FAIL 4` figures plus `mismatches 2` labelled, i.e. 5 of 13 caught. The 8 misses include five safety limits a builder would set on the bench (clutch torque, edge gap, servo cut-off temperature, heartbeat timeout, pack cut-off voltage). Units J, C, ms, V and deg are not extracted at all. Torque and size are accepted if the number appears anywhere in the spec (653 indexed numbers).
- **Reproduce:** `S=$S; mkdir -p $S/mut/robot; cd $S/mut/robot; for d in design research sim cad drawings; do ln -sfn $S/robot/$d $d; done; cp -r $S/robot/docs docs; cd docs; python3 $S/mutate.py; python3 check_docs.py | tail -9` (the extra `../integration/` link failure is only from the symlink set).
- **Suggested fix:** add labelled rules tying each `safety_limits` number in BUILD_GUIDE section 6 and SAFETY A2 to its named field (temperatures, ms, V, N-m, mm gaps). Extract J, C, ms and V. Check the unit-economics table cells. Say plainly in README that PASS does not cover safety numbers until then.

## F4. SAFETY_AND_COMPLIANCE.md leaves out hazards that its own source (brief 05 section 4) lists

- **Package:** docs
- **Severity:** major (a builder or counsel reading the safety page would not see these)
- **Claim contradicted:** PRD.md line 26: "built to toy-grade pinch, small-part and battery-door rules, because children will be in the room". SAFETY A9: the week-9 log "becomes the risk-assessment file".
- **Evidence:** brief 05 lines 93-100 list borrowed limits for finger crush (ISO 13854 gaps above 25 mm; EN 71-1: a gap that admits 5 mm must admit 12 mm), small parts, heat (IEC 62368-1, about 48 C for held plastic) and drops (about 1 m). In SAFETY_AND_COMPLIANCE.md:
  - **Heat:** none. The spine lets servo cases reach 55 C (slow), 62 C (sit) and 68 C (cut), and gate M3 accepts "servo cases under 55 C". All three are above the brief's 48 C touch figure, and the robot is meant to be picked up by its grips.
  - **Crush gaps:** none. Only forces are listed (neck elbow 25 N, wheel arch 15 N). The neck elbow closes over -45 to +90 degrees and the swing arms meet the fenders, but there is no gap rule and no gap check in the CAD.
  - **Small parts and magnets:** none. The robot carries a dock magnet and small detachable parts (domes, pads, silicone cap).
  - **Pets:** `grep -c -i "pet\b\|pets\|dog\|cat\b"` gives 0.
  - **Laser or infrared emitters:** none. Five time-of-flight emitters face the floor and the room; IEC 60825-1 class needs counsel.
- **Reproduce:** `grep -n -i "pet\|small part\|magnet\|pinch\|touch temp\|60825" robot/docs/SAFETY_AND_COMPLIANCE.md`; compare with `sed -n 88,104p robot/research/05-regulatory-and-manufacturing.md`.
- **Suggested fix:** add a hazard table (pinch and crush gaps at neck, hips, swing arms and pads; surface temperature; small parts and magnets; pets; children; optical emitters; battery abuse) with the borrowed limit, the design response and the week-9 test. Mark every legal limit "needs counsel".

## F5. The cash for the 12-week prototype is understated

- **Package:** docs
- **Severity:** major (the founder would budget about USD 3,050 for a phase that the plan makes cost more)
- **Claim contradicted:** BUSINESS.md section 6: "Twelve-week prototype: about USD 1,565 for the robot, plus about USD 1,337 for the Wade prototype parts and about USD 150 of GPU time". BUILD_GUIDE "Budget about USD 1,565 for the first robot".
- **Evidence:**
  - BUILD_GUIDE week 11 (spec `plan.weeks[10]`): "Second unit started by a different person from the assembly guide". The BOM is one robot with one spare of a few parts (for example 5 STS3215 for 4 joints). A second unit is about another USD 1,360-1,565, and it is in no budget.
  - The revision B bench equipment (force gauge or plate, sound level meter, logic analyser or fast camera, tilting board, flex-rig drive, real Micro-Fit housing) is "not priced" (BUILD_GUIDE section 2).
  - The very next row quotes brief 05's "proof of concept, 1-2 units: USD 5,000-15,000". That is a much larger figure for the same kind of build, and the page does not reconcile the two.
- **Reproduce:** `grep -n "Second unit" robot/docs/BUILD_GUIDE.md robot/design/spec.json`; `sed -n '/## 6. Cash/,/^End to end/p' robot/docs/BUSINESS.md`
- **Suggested fix:** add the second unit and an equipment line (get quotes) to BUSINESS section 6 and BUILD_GUIDE, or drop the second unit from the plan.

## F6. The USD 90 security-update reserve does not cover the running cost it is said to cover

- **Package:** docs
- **Severity:** major (contribution per robot overstated by up to USD 90)
- **Claim contradicted:** BUSINESS.md section 5: "Updates, accounts, telemetry: USD 1-3 a month per robot; covered by the USD 90 reserve".
- **Evidence:** the reserve is for 5 years. 5 x 12 x USD 1-3 = **USD 60-180**. USD 90 covers only USD 1.50 a month. At USD 3 a month the shortfall is USD 90 a robot, so the middle contribution falls from USD 464 to USD 374 (25% of price, not 31%). At USD 1,399 it falls from 373 to 283.
- **Reproduce:** arithmetic; `grep -n "covered by the USD 90" robot/docs/BUSINESS.md`
- **Suggested fix:** either reserve USD 180, or state that the reserve assumes USD 1.50 a month, and show the contribution at the high end.

## F7. PRD promise P4 "lasts a working day" is tested against 4 hours

- **Package:** docs
- **Severity:** major (a customer-facing promise that the spec's own estimate does not meet)
- **Claim contradicted:** PRD.md line 35: "P4 | It lasts a working day between charges | Mixed-use runtime of at least 4 h (spec estimate 4.3 h)".
- **Evidence:** `budgets.py`: mixed use 10.6 W, usable 45.9 Wh, so 4.33 h; moving alone 2.4 h. A working day is about 8 h. The phrase is not in spec.json or MASTER_SPEC (grep finds it only in PRD.md).
- **Reproduce:** `grep -n -i "working day" robot/design/spec.json robot/design/MASTER_SPEC.md robot/docs/*.md`
- **Suggested fix:** reword it as "about 4 hours of mixed use, then it docks itself", or set a promise the pack can meet.

## F8. STATUS.md (the first page) misquotes its own package and the worst-case edge figures

- **Package:** docs
- **Severity:** minor
- **Claim contradicted:** STATUS.md line 19: "check_docs.py: PASS. 550 figures ... 79 labelled figures". It also says: "Desk edge, worst case: ... 17.2 mm turning; nothing fell, also on slippery floors".
- **Evidence:** the final run (VERIFICATION.md and my run) gives **573 figures, 90 labelled**. 550/79 is an intermediate run (PROGRESS_REVB.md). On slippery floors the worst turning case is **16.6 mm** and the depth-fault case **17.4 mm** (SIM_REPORT.md section 1b), so 17.2 mm is not the worst case. With F1, the true worst reversing figure is 6.0 mm.
- **Reproduce:** `python3 check_docs.py | tail -3`; `sed -n 165,185p robot/sim/SIM_REPORT.md`
- **Suggested fix:** take STATUS figures from the final run, and quote the minimum over all simulated floors.

## F9. Parts named in the build steps and the buy-first list are missing from the BOM or its ordering plan

- **Package:** docs
- **Severity:** minor
- **Claim contradicted:** STATUS.md 3.1: buy "two candidate split camera modules" and "one real Micro-Fit 3.0 housing and header" in week 0. BOM.md 4.3 says the same for the camera.
- **Evidence:**
  - BOM.md 4.2 orders **one** "Wide-angle USB (UVC) camera module" in **week 1** at USD 30, which contradicts 4.3 and STATUS.
  - The Micro-Fit housing and header are in no BOM line and no ordering row.
  - The shutter wire, its sleeve and the spring (BUILD_GUIDE step 1) and the bonded Shore 30A cap are not lines. The BOM keeps "shutter blade".
  - The flex-rig drive (20,000 cycles) is in neither the BOM nor the tools table.
  - The hub motor price, USD 40 x 3 = 120, says "Memory (unverified)". Brief 06 checked torque, mass and noise for this motor but gives **no price**, so one of the largest lines in the parts list has no source.
- **Reproduce:** `grep -n -i "camera\|Micro-Fit" robot/docs/BOM.md robot/docs/STATUS.md`; `grep -n -i "usd\|price" robot/research/06-actuator-and-price-spot-check.md`
- **Suggested fix:** let `bom.py` emit the camera as 2 units in week 0, and add lines for the housing and header, the shutter hardware, the silicone kit and the flex-rig drive. Get a real DDSM210 quote.

## F10. More revision A text left in spec.json and MASTER_SPEC.md (not in any SPEC_ISSUES list)

- **Package:** design
- **Severity:** minor
- **Evidence (searched with grep; already-known items excluded):**
  1. **Input e-fuse.** MASTER_SPEC.md line 549: "VBAT -> input e-fuse -> 5V1_PI converter". spec `parts` power_board role (spec.json line 614) and MASTER_SPEC line 365: "Charger, three 5 V buck converters, **input e-fuse**". Revision B says "Pi-branch e-fuse ... guards the Pi branch only" (spec.json line 5464, WIRING.md 1.2).
  2. **"Blade" over the camera, beyond the two known places** (docs item 18: demo script and BOM item). Also in spec `landmarks` "Camera window and shutter blade" (spec.json line 5343), MASTER_SPEC line 172 (same), line 188 ("It moves the camera blade with a cam") and line 242 ("The shutter blade shows Saffron"). Revision B uses a 1 mm shutter slide on a wire (row AF8).
  3. **18.7 J in MASTER_SPEC's risk table** (line 1190). docs item 15 names only `risks[5]` in spec.json.
  4. Contingency: `mass_rollup_g.contingency_fraction` 0.06 gives 2,360 x 1.06 = 2,501.6 g, not the stated 2,505 g design mass (factor 1.0614, as sim/README says).

  The other suggested leftovers (0.35 m/s, 0.10 m/s, 90 deg/s, 2.99, 12 degree, 2.66 kg, 406 mm) are each either labelled "revision A" or already listed (docs 13-19, cad B5, drawings B2-B3).
- **Reproduce:** `grep -n "input e-fuse\|blade\|18\.7" robot/design/spec.json robot/design/MASTER_SPEC.md`
- **Suggested fix:** correct these in the next spec revision (the reviewer did not edit design/).

## F11. Decision 10's date leaves no counsel budget for counsel work the plan needs in week 10

- **Package:** docs
- **Severity:** minor
- **Claim contradicted:** FOUNDER_DECISIONS.md summary: decision 10 "First markets and counsel budget: Month 4 (spec); a lawyer is needed by week 10".
- **Evidence:** BUILD_GUIDE week 10 sends "Images to counsel for a design-rights review before anything is shown publicly". RISKS 11 and 19 test in week 10 through counsel. The name check of decision 2 (week 1) also needs a trademark search with no budget ("get a quote"). The counsel budget decision is dated month 4, which is after the work it pays for. No decision covers the week-10 spend.
- **Reproduce:** `grep -n -i "counsel" robot/docs/FOUNDER_DECISIONS.md robot/docs/BUILD_GUIDE.md | head`
- **Suggested fix:** split decision 10. Approve a small counsel and trademark budget by week 1 (owner: founder), and keep the market choice in month 4.

---

## Cross-package table (40 headline figures)

"=" means agrees with spec.json; "-" means the figure is not stated there. Disagreements are marked **bold** and appear in the findings.

| # | Figure | spec.json | cad CHECK_REPORT | drawings sheet 01 | sim SIM_REPORT | docs STATUS | docs BUILD_GUIDE | docs PRD |
|---|---|---|---|---|---|---|---|---|
| 1 | Design mass (g) | 2505 | - | 2505 | 2505 | 2505 | - | 2505 |
| 2 | Parts roll-up (g) | 2360 | - | 2360 | 2360 | - | - | 2360 |
| 3 | Hard cap (g) | 2750 | - | 2750 | - | 2750 | - | 2750 |
| 4 | Wade with duck (g) | 2640 (+2.66 kg leftovers) | B4 within 5 g | - | 2640 | 2640 | - | - |
| 5 | Core / Glide (g) | 1072 / 1288 | - | 1072 / 1288 | = | - | - | - |
| 6 | Sitting height (mm) | 309.0 | 308.8 | 309 | - | 308.8 | - | 309 |
| 7 | Standing height (mm) | 316.0 | 315.6 | 316 | 15.9 collar rise = | 315.6 | - | 316 |
| 8 | Tall height (mm) | 318.2 | 318.1 (vs "spec 318") | 318.2 | - | 318.1 | - | 318.2 ("revision B CAD") |
| 9 | Crest flat (mm) | 290 | 290.0 | 290 | - | - | - | 290 |
| 10 | Width x depth (mm) | 176 x 262 | 176 x 262 | 176 x 262 | - | - | - | 176, 262 |
| 11 | Head size (mm) | links: **120x98x84** (known) | 130x98x88 | - | - | - | 130x98x88 | - |
| 12 | Speaker chamber (cc) | 60 | 61.4 | - | - | 61.4 | 61.4 | - |
| 13 | Belly clearance sitting (mm) | 6 | 6.0 | 6 | - | - | - | - |
| 14 | Stand pitch (deg) | 7.0 | 7.01 | 7 | 6.88 | - | - | - |
| 15 | Tall hip (deg) | 33 | - | 33 | 32.6 | no margin | 33 | - |
| 16 | Normal speed (m/s) | 0.20 | - | - | 0.20 | - | 0.20 | 0.20 |
| 17 | Floor-confirmed speed (m/s) | 0.25 | - | - | 0.25 | 0.25 | 0.25 | 0.25 |
| 18 | Reverse (m/s) | 0.05 | - | - | 0.05 | - | 0.05 | 0.05 |
| 19 | Yaw (deg/s) | 65 (day_one 90, known) | - | - | 65 | 5.5 s/turn = | 65 | 65 |
| 20 | Hip cap / posture rate (deg/s) | 60 / 29.5 | - | - | 60 | - | 60 / 29.5 | - |
| 21 | Brake (m/s2) / margin | 2.0 / 2.38 | - | - | 4.75 -> 2.38 | - | 2.0 / 2.38 | - |
| 22 | Edge forward worst (mm) | rule 15 | - | - | 20.1 | 20.1 | 20.1 | - |
| 23 | Edge floor-confirmed (mm) | rule 15 | - | - | 25.5 | - | 25.5 | - |
| 24 | Depth-sensor fault (mm) | rule 10 | - | - | 17.5 (17.4 low friction) | - | 17.5 | - |
| 25 | Reversing worst (mm) | rule 10 | - | - | 10.1 (**tall: 6.0, F1**) | 10.1 | 10.1 | - |
| 26 | Turning worst (mm) | rule 10, closed form 11.6 | - | - | 17.2 (**16.6 low friction**) | **17.2 "also slippery"** | 17.2 | - |
| 27 | Knock held / impact (N) | 6.4 / 6.5, limits 8 / 12 | - | - | 6.45 / 6.47 | 6.4 / 6.5 | 6.4 / 6.5 | 8 / 12 |
| 28 | Slope rule / first slide (deg) | 7 / 14, 12, 10 | - | - | 14.0 / 12.0 / 10.0 | 7, slides at 10 | 7 | 7 |
| 29 | Mixed runtime (h) | 4.3 | - | - | - | - | 4 h gate | 4.3 (**"working day", F7**) |
| 30 | Pack (Wh / g) | 54 / 245 | - | - | - | - | - | 54 / 245 |
| 31 | Fall energy (J) | 18.4 (risks: 18.7, known) | - | - | - | - | 18.4 | - |
| 32 | Sit from tall (s) | 0.96, deadline 1.5 | - | - | 0.963 | - | 1.5 | 1.5 |
| 33 | Stop from 0.20 m/s (mm) | 19.0 | - | - | 19.2 | - | - | - |
| 34 | Prototype BOM (USD) | 1360.84 / 1565 | - | - | - | 1,360.84 / 1,565 | 1,360.84 / 1,565 (**no 2nd unit, F5**) | - |
| 35 | Wade BOM (USD) | 1336.94 | - | - | - | - | about 1,337 | - |
| 36 | Materials / retail / multiple | 575 / 1499 / 2.61 | - | - | - | - | - | - |
| 37 | Contribution mid (USD) | 464 | - | - | - | - | - | - (BUSINESS 464, **F6**) |
| 38 | CAD checks | - | 23 / 1 / 0 | - | - | 23 / 1 / 0 | - | - |
| 39 | Drawing checks / sim tests / claims | - | - | 141 (reproduced) | 22; 89 = 60/20/1/8 | 141; 22; 60/20/1/8 | - | - |
| 40 | docs checker | - | - | - | - | **550 / 79** | - | - (VERIFICATION 573 / 90, **F8**) |

## Not done

- I did not re-run the CAD build, `check.py`, `keepout.py` or the renders (heavy; another team is timing the machine). I did not look at any images.
- I did not re-run the full sim suite or the media. I re-ran only `gen_mjcf --all --check` and `exp_glide.py cliff knock`, plus targeted reversing and turning cases.
- I spot-checked BOM prices against the briefs for eight lines: Pi 5 155 vs 175 / 130-180; XVF3800 52; VL53L8CX 24.95; BNO085 29.50; AMOLED 30; 50S cells 9.99; XL330 27.49; STS3215 22. All are within 30%. The hub motor has no source (F9). I did not check prices on the web.
- I did not read COMPETITIVE.md, NAME.md, GLOSSARY.md or WEEK_12_FILM.md line by line. I grepped them for numbers only.
- Per the brief, I did not review the protocol, firmware, brain, persona, integration or app packages, or their STATUS rows.
