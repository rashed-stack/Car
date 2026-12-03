# Engineering review fixes (M1 to M11): what changed and the proof

Packages changed: `robot/cad` and `robot/drawings`, plus `review/body/SPEC_CHANGES_PROPOSED.md` (new) and the two files named in the brief. Nothing in `design/` was edited. No git command that changes anything was run.

Method:
- The old state was rebuilt in a private copy, and the new `check.py` was run on it. It fails there, and each section below quotes that run.
- The fixes were made and tested in a second private copy.
- Spec proposals were tested in a third copy built from a modified spec.json (variant A).
- The sources were then copied into `robot/cad`, `out/` was removed, and every step was run from clean, one heavy job at a time under `nice -n 19`:
  - `build.py` (with Wade)
  - `expressive.py`
  - `keepout.py check` (three parts in sequence)
  - `check.py`
  - `views.py`
  - `render.py`
  - `print_guide.py`
  - drawings `make_all.py` and `check.py -v`

Every number below comes from that run unless it is marked "old state" or "variant A".

## Check rules (applies to M2, M3, M4)

The old `check.py` ignored overlaps under 50 mm3 and skipped pairs on the same link. Its interference checks could only WARN.

The new rule: an overlap counts as contact when it is over 0.5 mm3 AND its mean depth (2 x volume / surface) is over 0.1 mm. The depth test drops coincident faces within the mesh tolerance.

Every pair of rigid parts is tested, same link or not:
- An overlap that is not listed is a FAIL (`interference_all`).
- Overlaps the spec places there are listed in `params.json` `known_spec_conflicts`, each with a proposal id, and WARN (`interference_spec`).
- Intended nestings (horns in their cradles, servos in their links) are INFO.
- Listed pairs that no longer overlap are reported, so that the lists stay honest.

`check.py` on the old state: 18 PASS, 3 WARN, 11 FAIL, 2 INFO (`proof_oldstate_check.txt`; the old package with its own `params.json`). On the fixed state: 24 PASS, 9 WARN, 0 FAIL, 1 INFO. Each WARN is either a spec conflict with a proposal id or a measured finding.

Spec conflicts are listed in `SPEC_CHANGES_PROPOSED.md` (P1 to P10). Variant A, a private build from a spec copy with P1 to P7 applied, gives:
- `check.py`: 25 PASS, 5 WARN, no model FAIL.
- `expressive.py`: 15 of 15 free.
- `keepout.py check`: see M2.

---

## M1. Keel M4 screws cannot be reached. Partly fixed: the rest needs spec proposal P1.

**What changed (package side):**
- The tub floor has 9 mm access holes under all four spec bolt positions (`glide.keel_access_hole_d`).
- The battery liner has 9 mm holes under the rear pair.
- The torso frame base has 6 mm screw-tip reliefs (`keel.screw_tip_relief_d`).
- Two new checks:
  - `keel_screw_length`: an M4 x 10 shank from the Glide plate underside may touch only the two keel plates.
  - `keel_screw_access`: an 8 mm driver column from z -5 up to the plate, with the battery taken out for the swap (`params.json` `keel_access`). It FAILs on package parts and WARNs on parts at spec positions.

**Files:** `risha_cad/body.py`, `glide.py`, `duck.py`, `params.json`, `check.py`.

**Proof:**
- Old state: `keel_screw_length` FAIL, torso_frame 37.6 mm3 at every screw tip.
- Old state: `keel_screw_access` FAIL, with the glide tub 96 to 100 mm3, the liner 50 mm3, and the hip servos 1253 mm3 in the way.
- Now: `keel_screw_length` PASS ("screw tips meet: nothing").
- Now: `keel_screw_access` WARN. The rear pair is clear. The front pair is blocked only by servo_HL/HR_hip (1253 mm3 each, at the spec positions).
- Variant A (front bolts at (+40, +/-8), boost board moved): all four clear.

**Still wrong:** the front pair cannot be reached until the spec moves the bolts or the hip servos (P1).

## M2. H2/H3 head-pitch range not free. Check fixed and placeholder fixed; the range needs spec proposal P2.

**What changed:**
- The head sweep in `check.py`, `expressive.py` and `keepout.py` now includes the wrist bracket and head cradle as moving parts, and tests the H3 servo against the neck top.
- It uses the contact rule instead of the 50 mm3 threshold.
- A contact made by a package placeholder (bracket or cradle) is a FAIL.
- The wrist bracket was redrawn: a plate from behind the H1 servo to x 41.5 (`neck.wrist_plate_front_x`) plus the rear cheek only. The front cheek ran into the H3 servo.
- The head shell's eye turrets are trimmed 0.5 mm clear of the H3 servo box.
- The 1-D sweep table in `CHECK_REPORT.md` lists every 2.5 deg sample.

**Files:** `risha_cad/duck.py`, `params.json`, `check.py`, `expressive.py`, `keepout.py`.

**Proof:**
- Old state, head sweep FAIL: 70 of 350 poses free, H2 free only from -2.5 to +2.5 deg. Blockers:
  - wrist bracket / H3 servo in 245 poses
  - H2 servo / H3 servo in 140
  - cradle / bracket in 35
  - upper link / speaker chamber in 30
  - upper link / shell in 4
- Now, head sweep WARN: 210 of 350 free, H2 free from -20.0 to +22.5 deg of the spec's -30 to +35. Blockers:
  - H2 servo / H3 servo in 140 poses (24.9 mm3 at -30, 27.3 mm3 at +35)
  - upper link / speaker chamber in 30
  - upper link / shell in 4
  - Placeholder contacts: none.
- `expressive.py`: 9 of 15 free. look_up, look_down, sleepy_droop, preen_left, preen_right and knock are blocked by the H3 servo.
- `keepout.py check`: 3,770 of 9,135 samples blocked. All are the H3 servo at the H2 corners -28 / +33 of `safety_limits.neck_head_keepout`. The revision B run reported 0, because it did not test H3.
- Variant A (H2 -20 to +22, envelope and named poses clamped to -18 to +20): the head sweep passes and expressive is 15 of 15. `keepout.py check`: 0 of 9,135 samples blocked, PASS in all three parts, and every straight path from neutral is free.
- The H3-forward alternative (H3 at x 67.6) was rejected: it puts 1347 mm3 of H3 into the bill core.

**Still wrong:** the robot cannot pitch its head over the spec's range. The spec, and with it the other team's controller clamps and persona frames, must take P2.

## M3. Microphone board passes through the turrets, crown wall and crest pocket. Partly fixed: the rest needs spec proposal P3.

**What changed:**
- The eye turrets are trimmed 0.5 mm clear of the microphone board disc (`head.turret_trim_clearance`).
- A pin bore for the crest pivot pin is cut in the shell. The shell / crest pin overlap was 25 mm3 at every detent.
- The crest check uses the contact rule.
- The crown wall overlap is listed as a spec conflict (P3).

**Files:** `risha_cad/duck.py`, `params.json`, `check.py`.

**Proof:**
- head_shell_upper / mic_array: 800.2 mm3 in the old state, 275.3 mm3 now (the crown wall only, WARN [M3]).
- Crest: 25.0 mm3 at all three detents in the old state; now only mic_array 23.2 mm3 at 5 deg.
- Variant A (56 mm board at x 38.5): 5.5 mm3, 0.18 mm deep.

**Still wrong:** the 65 mm board does not fit under the crown (P3).

## M4. check.py skipped same-link pairs, had a 50 mm3 threshold and could not fail. Fixed.

**What changed:** the check rules above:
- `interference_all` (FAIL)
- `interference_spec` (WARN, with proposal ids)
- `interference_nested` (INFO)
- a stale-list report
- containment with the contact rule

Unlisted overlaps found by the new check were fixed in the model:

| Overlap | Old volume | Fix |
|---|---|---|
| Bumper / switches | 376.8 mm3 | Switch pockets |
| Skeg / cliff sensors | 160.5 mm3 | Sensor pockets |
| Fender / cliff sensors | listed as an intended nesting before | Sensor pockets |
| Tub / liner | 314.2 mm3 | Liner trimmed 0.2 mm clear of the tail-wheel well; well radius 25.5 |
| Tub / battery | 118.6 mm3 | Same as above |
| Head shell / H3 | 111.5 + 50.7 mm3 | Turrets trimmed (M2) |
| Shell / crest pin | 25 mm3 | Pin bore (M3) |
| Stop button / T1 | 18.2 mm3 | Cap depth 4 mm |

Stale entries were pruned from `intended_nesting`.

**Files:** `check.py`, `params.json`, `risha_cad/body.py`, `glide.py`, `duck.py`.

**Proof:**
- Old state: `interference_all` FAIL with 12 unlisted overlaps, and `containment` FAIL with 4 unlisted parts.
- Now: `interference_all` PASS (0 unlisted). `interference_spec` WARN with 7 pairs. `containment` WARN with 4 parts, all at spec positions, each naming P4 to P7.

**Still wrong:** the spec positions of the fan, T1, glide board, depth sensor and hip servos (P4 to P7).

## M5. Keel dowel slot opens into the lightening window; sheet 06 drew a closed slot. Fixed.

**What changed:**
- The lightening windows in all three keel plates were moved (`keel.lightening_pockets_core_xy`), leaving a 3 mm web round the slot and 2 mm round every hole.
- New check `keel_plate_features`: every spec hole and slot is cut (void at its centre) and keeps its web. It also records each opening as cut.
- Sheet 06 draws the hole and slot from those CAD openings, and its dimensions are checked against them (M10).

**Files:** `params.json`, `check.py`, `drawings/risha_draw/s06_keel.py`, `drawings/check.py`, `drawings/risha_draw/draft.py`.

**Proof:**
- Old state: `keel_plate_features` FAIL, with slot web missing 74.9 mm3 (core) and 54.1 mm3 (glide).
- Now: PASS, 24 features. The slot is 7.0 x 4.0 at (-30, 0), web missing 0.0.
- The drawings check passes "keel plates: every hole and slot drawn on sheet 06 is cut in the CAD with its web (24 features)". On the old CAD report, the slot features are not ok, so this fails.

## M6. Battery liner was 0.5 mm but listed as a PETG print. Fixed.

**What changed:**
- The liner is kind `sheet`, not printable, material "UL94 V-0 PC sheet 0.5 mm" (`battery_liner`), with wall 0.5 mm.
- Its mass is estimated as sheet.
- It is trimmed clear of the tail-wheel well and has the keel-screw holes.
- The print guide lists it under "not printed"; sheets 13 and 13b drop it.
- New checks: `battery_liner` (sheet, not printed) and `stated_walls` (stated wall within 20% of the measured median).

**Files:** `risha_cad/glide.py`, `export.py`, `core.py`, `params.json`, `check.py`, `print_guide.py`, `drawings/risha_draw/s13_printed.py`.

**Proof:**
- Old state: `battery_liner` FAIL ("material PETG, printed True, kind printed"); `stated_walls` FAIL ("stated 1.2 mm, measured median 0.5 mm").
- Now: both PASS. The print guide has 21 printed parts (was 22).

## M7. Fender walls 0.9 to 1.5 mm. Fixed; it changes the fender mass (proposal P9).

**What changed:**
- The fender is unioned with a band round the wheel sweep, so no wall is under 1.8 mm (`glide.fender_min_wall`).
- New check `wall_thickness`: 2,000 inward rays per printed STL.
  - FAIL if a part printed solid has its 25th percentile under 1.2 mm.
  - WARN if over 5% of any part's area is under 0.8 mm.

**Files:** `risha_cad/body.py`, `params.json`, `check.py`, `print_guide.py`, which now prints the measured walls.

**Proof:**
- Old state: `wall_thickness` FAIL, fender p25 1.09 mm, p5 0.86 mm.
- Now: fender p5 1.64, p25 1.70, median 1.76 mm.
- Mass: modelled fender 17.2 g each, or 19.2 g with the items the spec names as not modelled, against 14 g in the spec (mass WARN). The robot gains about 10 g.
- The same check found three local thin regions it does not FAIL on: battery_hatch 5.9%, head_shell_lower 5.5% and neck_upper_link 8.6% of area under 0.8 mm. These are reported as WARN and not fixed here.

## M8. neck_upper_link had a loose plate; torso_frame.stl was not watertight. Fixed.

**What changed:**
- neck_upper_link keeps its single connected solid.
- The torso frame tray now overlaps its posts instead of meeting them edge to edge, which left 4 edges shared by more than two faces.
- New check `stl_bodies`: every printed STL is one watertight body.

**Files:** `risha_cad/duck.py`, `check.py`.

**Proof:**
- Old state: FAIL, "neck_upper_link (watertight True, 2 bodies); torso_frame (watertight False, 1 bodies)".
- Now: PASS, 21 STL files, no problems.

## M9. Printed sizes included the steel pins. Fixed.

**What changed:**
- `build.py` writes `print_bbox_mm`, the printed body alone, for every printable part.
- `check.py` (`print_sizes` and `print_bed`), `print_guide.py` and drawing sheets 13 and 13b use it.
- New check `print_sizes`: the listed size must match the STL extent within 0.3 mm.

**Files:** `build.py`, `check.py`, `print_guide.py`, `drawings/risha_draw/s13_printed.py`.

**Proof:**
- Old state: FAIL, "crest_blade: listed 37.7 x 11.0 x 31.9, STL 37.7 x 5.0 x 31.9; swing_arm_left: listed 63.2 x 8.0 x 24.3, STL 63.2 x 6.0 x 24.3; swing_arm_right ...".
- Now: PASS, 21 parts. Sheet 13 shows swing_arm 6.0 and crest 5.0.

## M10. The drawings check compared dimension text with the spec only. Fixed for sheets 01 and 06.

**What changed:**
- A value can carry `data-cad`, an expression measuring the same feature on the CAD.
- `drawings/check.py` fails when the value shown and the CAD differ by more than 0.5 mm, and when a dimension on its required list has no `data-cad`.
- Sheet 01 now dimensions the eye domes (114.7) and the shell across the eye turrets (118.6) from the CAD.
- Sheet 06's bolt pattern and dowel dimensions carry CAD measurements of the cut openings.
- `check.py` warns that the CAD head is wider than the spec's "about 114" (proposal P10).
- Sheet 04 read the old check ids; it now reads the new ones.

**Files:** `drawings/check.py`, `risha_draw/draft.py`, `s01_ga.py`, `s04_internal.py`, `s06_keel.py`, `s13_printed.py`, plus `cad/check.py`, which records the openings.

**Proof:**
- The new check on the old sheet sources gives 6 failed, because the required dimensions carry no `data-cad`.
- With the old sheet 01's spec dimension measured against the CAD: "FAIL CAD feature 01 '114 eyes': shown 114, CAD 114.72".
- Now: `make_all.py` gives 154 passed, 0 failed, 1 warning (P10). Six CAD-feature lines pass: 114.72 / 114.72, 118.56 / 118.56, 80 / 80, 50 / 50, 30 / 30, 30 / 30.

**Still wrong:** the head width against the spec (P10). Other sheets still dimension spec values without a CAD measurement where the feature is not in the model or has no measurement yet.

## M11. 22.7 deg side tip is not conservative. Check added; the figure needs spec proposal P8.

**What changed:** new check `side_tip_sitting`:
- Centre of mass from the spec masses at the CAD centroids.
- Pad edge to the tail-wheel contact on the roller row away from the tip (y +/-6.5 mm, measured from the CAD rollers).
- WARN if below the spec figure less 0.3 deg, or below 20 deg.

**Files:** `check.py`.

**Proof:**
- Now: 21.4 deg with the CAD centre of mass and 21.5 deg with the spec's, on the worst row.
- On the centreline (the spec's basis): 22.6 / 22.7 deg. WARN.
- Old state, same check: 21.2 / 21.5 deg, WARN.

**Still wrong:** the spec states 22.7 deg as conservative (P8). The figure still meets the 20 deg rule.

---

## Other changes made on the way

- **STEP size:** the fixes took `risha_glide_stand_tall.step` to 5.09 MB. `compact_step_file` now drops the spaces round `=` in entity lines. This is lossless; every file is re-imported and checked, and the assembly is 4.90 MB.
- **Docs:** updated from this run. In the cad package: README.md, VERIFICATION.md, SPEC_ISSUES.md (entries 1, 5 and 19 reopened with notes, new section E1 to E7), CHECK_REPORT.md (generated), PRINT_GUIDE.md (generated) and PROGRESS_REVB.md. In the drawings: README.md, VERIFICATION.md, SPEC_ISSUES.md and PROGRESS_REVB.md.

## Runs (this session, clean, one at a time, `nice -n 19`)

| Step | Result |
|---|---|
| `build.py` (with Wade) | 67 + 24 parts, 0 fallbacks, 0 invalid; sit 4.71 MB, stand/tall 4.90 MB, Wade 3.84 MB, GLB 1.82 MB |
| `expressive.py` | 9 of 15 free (M2) |
| `keepout.py check`, 3 parts | 3,770 of 9,135 blocked, FAIL (M2) |
| `check.py` | 24 PASS, 9 WARN, 0 FAIL, 1 INFO |
| `views.py` | 9 SVG |
| `render.py` | 13 PNG |
| `print_guide.py` | 21 printed parts, about 534 g, about 19 h |
| drawings `make_all.py` / `check.py -v` | 154 passed, 0 failed, 1 warning; PDF 15 pages, 2.57 MB |
| Files | none over 5 MB |
