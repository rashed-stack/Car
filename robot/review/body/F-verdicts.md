# Verdicts on findings F1-F11 (founder documents and cross-package consistency)

Independent verification on a fresh private copy (made with tar, since rsync is not installed), using my own scripts. Every heavy run was done under `nice -n 19`, one at a time.

## Summary for the founder

Two problems matter most. First, the desk-edge number everyone quotes for reversing (10.1 mm left on the desk, against a 10 mm rule) only covers the robot in its normal standing pose. When it reverses in its tall pose, the model stops with only 6.0 to 6.5 mm left. That is 4 mm under the safety rule. It still does not fall in the model, but the headline figure is wrong in the spec and in six documents. Second, the document checker reports "PASS" even when safety limits are changed to dangerous values: none of the 8 safety-limit edits I tried were caught. Its PASS says nothing about temperatures, voltages, times or fall energy.

The other findings are smaller but real:
- The plan asks for "50 unattended docking cycles" and a home stay, but the hand-built battery must never be left charging alone. Nothing explains how both can be true.
- The safety document leaves out three hazards its own research brief lists: finger gaps, small parts and hot surfaces.
- The prototype budget does not include the second robot planned for week 11.
- The USD 90 update reserve covers USD 1.50 a month, not the USD 1-3 a month it is said to cover.
- "Lasts a working day" is tested against 4 hours of use.
- STATUS has some stale figures, the parts ordering table has the wrong camera quantity and week, and there are a few revision A leftovers in the spec.
- The counsel budget is set later than the work that first needs a lawyer.

None of these needs a redesign. Most are document fixes. F1 also needs a spec change and a firmware rule.

## Verdicts

### F1. Reversing in the tall pose leaves 6.0 mm. Confirmed, blocker.
- **Reproduced:** with my own script calling `exp_glide.cliff_worst(0.05, pose, angle, reverse=True)` over design and cap mass, friction 0.3/0.5/0.7/1.0 and phases 0/3.3/6.7 ms:
  - stand, square: 10.10 mm (matches the published figure)
  - stand, 30 deg: 22.73 mm
  - tall, square: **6.03 mm** (tail roller; the stern sensor triggers)
  - tall, 30 deg: 19.21 mm
  - Nothing fell in any run.
- **Second method:** single `cliff_run` calls, cap mass, friction 0.7, phase 6.7 ms, with the edge at 0.30 m and at 0.40 m. Stand gives 10.56 / 10.57 mm and tall gives 6.48 / 6.50 mm, so the shortfall does not depend on where the edge is placed.
- **Why it is not already known:**
  - `exp_glide.cliff()` only runs `("stand", reverse_m_s, 0/30, True)` (lines 872-873 and 881). `lowmu_cliff` has the same gap.
  - The spec's `worst_case_basis` lists "reversing square and at 30 degrees" with no pose restriction.
  - No spec rule forbids reversing in tall.
  - sim/SPEC_ISSUES B3 records only the 10.1 mm standing figure.
- **Where the false 10.1 mm appears:**
  - spec `stability.reversing_worst` and `safety_limits.cliff.bench_confirmation`
  - SIM_REPORT (lines 17, 102, 109, 153 and 180)
  - STATUS 18 and 30
  - SAFETY 87 and 89
  - BUILD_GUIDE 83
  - FOUNDER_DECISIONS 89
  - RISKS 35
- **Fix:**
  - Package: add tall (and seated, if reverse is allowed seated) reversing cases to `cliff()` and `lowmu_cliff()`, and correct the documents.
  - **Spec:** change `stability.reversing_worst` and `bench_confirmation`, and add a rule that slows or refuses reversing in tall (or lowers the hips before reversing) until the margin is at least 10 mm. Add tall reversing to the week-7 edge programme.

### F2. Unattended docking cycles and home soak vs "never charging unattended". Partly, major.
- **What is true:**
  - The never-charging-unattended rule is in BUILD_GUIDE 114, BOM 194, SAFETY table line 122 and spec risks[14].
  - Gate G1 requires "50 unattended ... dock cycles" (spec 3555, 6172; BUILD_GUIDE 73; PRD 34).
  - Weeks 10-11 have the robot living in the founder's home.
  - The 12-week BOM buys only hand-built packs; the certified pack at BOM line 103 is production only.
  - No document says how G1 or the home soak respects the charging rule.
- **Restated:** this is an unresolved conflict, not a strict contradiction. "Unattended" in a cycle test can mean "with no human intervention" while a person is present. The real gap is that no document says so. The home soak, where the robot docks itself at will, has no supervision or charging rule at all. Battery fire risk makes it worth fixing before week 8.
- **Fix (package only):**
  - Define "unattended" in the G1 row as "no intervention, a person present".
  - For the home soak, require a certified catalogue 3S pack, or charging only while someone is present on a fire-safe tray.
  - Add a founder decision with an owner and a date.

### F3. check_docs.py misses wrong safety figures. Confirmed, major.
- **Reproduced:** I wrote my own mutator on a full private copy, applying one edit per run. All 8 safety edits were missed and RESULT stayed PASS:
  - servo cut 68 -> 78 C
  - neck clutch 1.6 -> 2.6 N-m
  - pack protection 9.0 -> 8.0 V
  - fall energy 18.4 -> 8.4 J
  - heartbeat 100 -> 300 ms
  - stall limp 100 -> 900 ms
  - edge rule "at least 15 mm forward" -> 5 mm, in SAFETY and in RISKS
- **Cause:** `PATTERNS` (check_docs.py lines 144-152) extracts only g/kg, mm, USD, h/min, N-m, "times" and "margin". Unlabelled mm and N-m values pass if the number appears anywhere in the spec.
- **Not already disclosed:** VERIFICATION section 5 only discloses unit-less table cells and prose.
- **Not re-checked:** the reviewer's price and payment-fee misses. The safety-limit misses alone confirm the finding.
- **Fix (package only):**
  - Add labelled rules tying each `safety_limits` figure in SAFETY A2 and BUILD_GUIDE 6 to its spec field.
  - Extract C, V, ms and J.
  - Add a planted-error test that must fail.
  - Until then, state in README and VERIFICATION that PASS does not cover safety figures.

### F4. Hazards missing from SAFETY_AND_COMPLIANCE.md. Partly, major.
- **What is true:** brief 05 section 4 gives borrowed limits that the safety document does not carry:
  - finger crush gaps (ISO 13854 above 25 mm; EN 71-1 5 mm / 12 mm rule)
  - small parts, cords and sharp edges (EN 71-1 / ASTM F963)
  - touch temperature about 48 C for held plastic (IEC 62368-1)

  A search of SAFETY_AND_COMPLIANCE.md finds no 13854, small part or touch temperature; "pinch" appears only as the 10 N finger-under-pad force. PRD 26 (from spec `positioning`) promises "toy-grade pinch, small-part and battery-door rules".
- **What is overstated:**
  - Pets, optical emitters (IEC 60825) and magnets are **not** in brief 05, so they are not "hazards listed in its own source".
  - Servo case limits (55/62/68 C) are internal case temperatures, not shell touch temperatures, so the comparison with 48 C is loose. The missing item is a shell or grip surface-temperature limit and test.
- **Fix (package only):** add a hazard table for crush gaps, small parts, touch temperature and battery abuse, each with its borrowed limit, design response and week-9 test. Pets, emitters and magnets are worthwhile additions, but as the reviewer's suggestion, not as source omissions.

### F5. Prototype cash omits the second unit and equipment. Partly, major.
- **What is true:** BUSINESS section 6 budgets about USD 1,565 + 1,337 + 150, while week 11 (spec plan.weeks[10]; BUILD_GUIDE 76) starts a second unit. That is roughly another USD 1,360-1,565 of parts, which is unbudgeted. The page also does not reconcile its own figure with brief 05's USD 5,000-15,000 proof-of-concept row.
- **Smaller than reported:**
  - The second unit applies to the "three-person team only".
  - The test equipment is openly listed as "not priced in the spec" in BUILD_GUIDE lines 27-45, so it is disclosed, though not carried into BUSINESS.
- **Fix (package only):**
  - Add a conditional second-unit line and an "equipment, not priced" line to BUSINESS section 6.
  - Say how the 12-week figure relates to the brief 05 range.

### F6. USD 90 reserve vs USD 1-3 a month. Confirmed, major.
- **The claim:** BUSINESS.md section 5 says "USD 1-3 a month per robot; covered by the USD 90 reserve", quoting brief 05 line 171 ("OTA, accounts, telemetry, security updates | $1-3").
- **The arithmetic:**
  - Five years at USD 1-3 a month is USD 60-180.
  - USD 90 covers USD 1.50 a month.
  - At USD 3 a month the mid contribution falls by 90: 464 -> 374, and 373 -> 283 at USD 1,399.
- **Fix:**
  - Package: state the USD 1.50 a month assumption and show the high case.
  - Raising the reserve to USD 180 is a change to spec `price.per_unit_usd.security_update_reserve_5_years`.

### F7. "Lasts a working day" tested against 4 h. Confirmed, major.
- **Reproduced:**
  - PRD 35: P4 "It lasts a working day between charges", tested as mixed use of at least 4 h.
  - spec `power.runtime_h.mixed_60_30_10` = 4.3 h and moving = 2.4 h.
  - "working day" appears in neither spec.json nor MASTER_SPEC.
- **Severity:** major because the promise is false as worded, but the fix is wording only.
- **Fix (package only):** reword to "about 4 hours of mixed use, then it docks itself".

### F8. STATUS misquotes counts and edge figures. Confirmed, minor.
- **Counts:** my run of check_docs.py gives 573 figures and 90 labelled checks; STATUS 19 says 550 / 79.
- **Edge figures:** STATUS 18 says "17.2 mm turning; nothing fell, also on slippery floors", but SIM_REPORT 1b gives 16.6 mm turning and 17.4 mm depth-fault at friction 0.3-0.4.
- **Reversing:** with F1, the reversing worst case is 6.0 mm.
- **Fix (package only):** take figures from the final runs, and quote the minimum over all floors and poses.

### F9. Buy-first parts missing from BOM ordering. Partly, minor.
- **What is true:** the BOM ordering table says one camera in week 1 (BOM 154), which contradicts the BOM's own note (175: "order two candidates in week 0") and STATUS 40. This is an internal inconsistency a buyer would trip on.
- **What is already disclosed:**
  - The Micro-Fit housing and header are listed in BUILD_GUIDE 41 as "buy or borrow; not priced".
  - The silicone cap kit is explicitly "not a separate line" (BOM 176).
  - The shutter blade is inside the crest lever kit line.
  - The hub-motor price is honestly labelled "Memory (unverified)".
  - Brief 06 indeed gives no price.
- **Still missing:** the flex-rig drive is in no list.
- **Fix (package only):**
  - Order two cameras in week 0 in BOM 4.2.
  - Add zero-cost or estimated lines for the Micro-Fit sample and the flex-rig drive.
  - Get a DDSM210 quote.

### F10. Revision A leftovers in spec.json and MASTER_SPEC.md. Partly, minor.
Item by item:
1. **Confirmed.**
   - MASTER_SPEC 549 says "VBAT -> input e-fuse -> 5V1_PI", while spec.json block_diagram says "Pi-branch e-fuse ... guards the Pi branch only". The two files disagree.
   - power_board role (spec 614; MASTER 365) still says "input e-fuse".
   - drawings/SPEC_ISSUES 10 marks this resolved.
2. **Confirmed, cosmetic.** Camera "blade" wording remains:
   - spec landmark 5343 "Camera window and shutter blade"
   - MASTER 172 and 242
   - MASTER 188: "moves the camera blade with a cam"

   docs item 18 covers only the demo script and the BOM line. The crest blade itself is a real part.
3. **Duplicate.** MASTER 1190 "18.7 J" is the Markdown mirror of spec risks[5], which docs item 15 already lists. It is the same issue, not a new one.
4. **Refuted.** 2,360 x 1.06 = 2,501.6 g, and the stated 2,505 g is allowed by design: budgets.py line 230 accepts a design mass from the computed value up to +10 g (rounding up).

- **Fix:** spec revision for items 1 and 2.

### F11. Counsel budget timing. Partly, minor.
- **Already addressed:** FOUNDER_DECISIONS already flags the week-10 problem. The summary row 31 says "a lawyer is needed by week 10", and the recommendation at line 277 says "agree a counsel budget by week 10". So that part of the finding is answered in the document.
- **Remaining gap:** decision 2 (week 1) says to get the trademark-search quote "from counsel", with no budget or owner for that week-1 spend.
- **Fix (package only):** add a small week-1 counsel and trademark budget (owner: founder), keeping the market choice in month 4.
