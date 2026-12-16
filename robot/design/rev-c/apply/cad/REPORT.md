# CAD (3D model): revision C install bundle, report

Mechanical owner, install stage 2 (prepare, do not install), 2026-12-16. Nothing in the official `cad/` folder was changed. All work was done in a private copy of the repository.

## For the founder

**What changed.** The 3D model of the duck on its wheeled base now follows revision C. You can see three changes from outside and three inside:
- The robot is 204 mm wide instead of 176 mm. Two small side arms ("outriggers") beside the wheels carry the extra cliff sensors. Length and height are the same: 262 mm long, 309 mm tall sitting.
- A screwdriver now reaches all four screws that hold the duck on the base, from below, with only the battery taken out. In revision B the check found two of the four screws blocked (by the leg kit's hip servos, where the spec placed them).
- Inside: a smaller speaker (36 mm instead of 40 mm), a flatter fan, a smaller microphone board, and the power board turned across the body.

**What it means.** The model's own checks went from 24 passed and 9 warnings to **32 passed, 1 warning, 0 failed**. The one warning is a map of neck-and-head positions that hit the body. It was a warning in revision B too, and the robot's software keeps the neck out of those positions. All 15 expressive head poses are free. The robot needs a 21.6-degree sideways tilt before it tips over sitting (the rule is at least 20 degrees). The model weighs 2,379 g.

**What it costs.** No money. The parts to print stay at 21, about 536 g of plastic and about 19 hours of printing (estimates). When the founder says yes, applying the change takes under a minute. Rebuilding the model files takes about 32 minutes of computer time.

**What is not done.** Nothing has been printed or tested on hardware. Two mechanical points are still open: the head's nodding end stops (C1 in `cad/SPEC_ISSUES.md`) and the stop-button hole for a normally closed switch (C2, founder decision 25, built with the safe default).

## What is in this bundle

| File | What |
|---|---|
| `cad.diff` | One unified diff of `cad/` (text files only), base copy against the private copy, `diff -ruN`. 17 files: 13 changed, 4 new. sha256 `6d6cf24261a64be2c9e86123f70b7b6478b936777e4fd87ec1abdf65b5343582`. |
| `base.sha256` | sha256 of the 172 files under `cad/` in the base copy (`__pycache__` left out). |
| `REGENERATE.md` | How to apply the diff, then the 13 commands that rebuild `cad/out/`, `CHECK_REPORT.md` and `PRINT_GUIDE.md`, each with its expected result and run time; where the finished outputs lie. |
| `REPORT.md` | This file. |
| `logs/` | The run logs named below, the scripts that ran them (`cad_chain.sh`, `cad_chain2.sh`, `cad_chain3.sh`, `before_chain.sh`, `make_media.py`, `make_bundles.sh`, `bundle_test.sh`, `draw_chain.sh`), the generated-file list (`cad_generated_vs_base.txt`) and its sha256 list (`cad_generated.sha256`). Every file is under 20 KB. |

**Use `cad.diff` instead of the three `patch` lines of APPLY step 2**, not in addition to them (it already holds `mech_cad.diff`'s `cad/` part and `auditfix_cad.diff`). Details in `REGENERATE.md`.

### What `cad.diff` changes

| File | Lines +/- | Source |
|---|---|---|
| `params.json` | +53 / -92 | `proposals/mech_cad.diff` (C-1 to C-16, C-53 to C-57) |
| `risha_cad/body.py`, `core.py`, `duck.py`, `glide.py`, `model.py`, `wade.py` | +94/-2, +47/-4, +36/-7, +6/-0, +7/-0, +23/-1 | `mech_cad.diff` |
| `keepout.py` | +15 / -3 | `mech_cad.diff` (`KO_MARGIN`) |
| `cliff.py`, `margin.py`, `tip.py`, `wade_keel.py` (new) | +156, +170, +159, +70 | `mech_cad.diff` |
| `check.py` | +12 / -6 | `proposals/auditfix_cad.diff` (audit A6, A13; makes the checks stricter) |
| `render.py` | +34 / -2 | this install: the `underside` view APPLY step 2 asks for did not exist |
| `README.md` | +40 / -28 | this install: revision C figures from this run |
| `SPEC_ISSUES.md` | +36 / -1 | this install: APPLY step 11, each entry resolved by revision C with its CHANGES.md row; new open items C1 to C3 |
| `VERIFICATION.md` | +144 / -1 | this install: a "Revision C run" section; the revision B record kept below it |

Proof that nothing else differs from the APPLY route: on a fresh copy of the base, `mech_cad.diff` + `auditfix_cad.diff` + the step 3 sed give the same code as this bundle except `render.py` and the documents (`logs/apply_route_vs_bundle.log`).

## Detail: every command run, with its result

Environment: the private copy `scratchpad/revc/install-body/robot` (design files already at revision C there: spec sha256 `7c9fa276...`, budgets 457 PASS, 5 WARN, 0 FAIL by the install lead). Python: `scratchpad/cadenv/bin/python` (`logs/cad_python.log`). Every heavy command under `nice -n 19`, one at a time, in background chains with logs. Run times are wall clock on 4 shared cores.

### APPLY step 2, exactly as written (`logs/cad_patch.log`, `logs/cad_chain.txt`)

| Command | Result | APPLY expects |
|---|---|---|
| `patch -p1 --dry-run < design/rev-c/proposals/mech_cad.diff` | 16 "checking file" lines, exit 0 | 16 lines, exit 0 |
| `patch -p1 < .../mech_cad.diff` | 16 files patched, exit 0 | exit 0 |
| `patch -p1 < .../auditfix_cad.diff` | `cad/check.py`, exit 0 | exit 0 |
| `build.py` (95 s) | 67 parts + 24 Wade, 0 invalid solids; sit 4.15 MB, stand-tall 4.32 MB, Wade 3.31 MB | the same |
| `views.py` (6 s) | 9 SVG | (runs) |
| `check.py` (53 s) | 32 PASS, 1 WARN, 0 FAIL, 1 INFO; envelope 262.0 x 204.4 x 308.8; standing 315.6, tall 318.1; driver "blocked by ... none"; side tip within 0.3 deg of 21.7 | the same |
| `expressive.py` (4 s) | 15 of 15 free | 15 of 15 |
| `cliff.py` (27 s) | bow sensor cone blocked by nothing sitting, standing, tall | clear |
| `tip.py` (3 s) | 21.59 / 24.48 / 21.98 deg, 2379 g, PASS | the same |
| `margin.py` (65 s) | PASS, H2 free -36 to +41, 0 of 2450 blocked | the same |
| `KO_MARGIN=2 python cad/keepout.py check` (872 s) | PASS, 156 cells, 0 of 9828 blocked | PASS, 0 of 9828 |
| `python cad/wade_keel.py` (3 s) | PASS, 4 of 4 screws blocked by nothing | PASS, 4 of 4 |

Every result figure equals APPLY's expected figure; only run times differ (keepout 872 s here against "15 min").

### Found while running the guide, and what was done

1. **The guide leaves the tracked safe-range results at revision B.** Step 2 runs `keepout.py check` only with `KO_MARGIN=2`, which writes `out/keepout-margin-0.json`. The tracked `out/keepout-check-0.json` to `-2.json` stay revision B, and `CHECK_REPORT.md` then still says "blocked: 3770". Done: the plain check in three parts (`KO_PART=0/3, 1/3, 2/3`: PASS each, 46 + 46 + 45 = 137 cells, 8631 samples, 0 blocked; 254, 246, 196 s; `logs/cad_keepout_plain_*.log`) and `check.py` again (32 / 1 / 0 / 1, 45 s; `logs/cad_check2.log`). `CHECK_REPORT.md` now quotes the revision C result. These are steps 10 and 11 of `REGENERATE.md`. Suggest adding them to APPLY step 2.
2. **`render.py` had no `underside` view**, although the guide's check by eye runs `python render.py underside cutaway_left`. Added (34 lines): sitting, seen from straight below, the parts the battery swap removes first left out, the four keel screws drawn at the spec bolt pattern. A rendering aid; no check reads it.
3. The machine restarted once during the plain keepout run (part 1 of 3 was killed). Part 0 had finished; parts 1 and 2 were run again from the start (`cad_chain3.sh`). No result was taken from the killed run.

### The rest of step 2 (`logs/cad_chain3.txt`)

| Command | Result |
|---|---|
| `render.py underside cutaway_left` (11 s) | 2 PNG, exit 0 (`cad_render_byeye.log`) |
| `render.py` (38 s) | 14 PNG, exit 0 (`cad_render.log`) |
| `print_guide.py` (1 s) | "21 printed parts, about 536 g, about 19 h (estimates)" (`cad_print_guide.log`) |

**Looked at by eye:** `underside`: four keel screws visible from below, front pair 16 mm apart just behind the bill, rear pair 50 mm apart, nothing in front of them; the outriggers outboard of the wheels. `cutaway_left`: the boost board lies low across the hull (22 x 45 x 12 mm in `out/parts.json`, was 45 x 22 x 12 along the hull), the low-profile fan in the stern (29 x 30 x 17, was 30 x 30 x 20), the smaller speaker (36 mm across, was 40).

### Tests before and after

There is no pytest suite in `cad/`; `check.py` is the package's test.

| | Revision B (copy of the untouched base, run 2026-12-16) | Revision C (private copy) |
|---|---|---|
| `build.py` | 67 + 24 parts, 0 invalid, 59 s (`logs/before_cad_build.log`) | 67 + 24 parts, 0 invalid, 95 s |
| `check.py` | **24 PASS, 9 WARN, 0 FAIL, 1 INFO** (`logs/before_cad_check.log`) | **32 PASS, 1 WARN, 0 FAIL, 1 INFO** |
| sitting envelope | 262.0 x 176.0 x 308.8 mm | 262.0 x 204.4 x 308.8 mm |
| assemblies | sit 4.71 MB, stand-tall 4.90 MB, Wade 3.84 MB | 4.15, 4.32, 3.31 MB |

The nine revision B warnings were mass, spec-placed overlaps, parts outside their shell, keel screw access, crest, printed walls, side tip, head sweep and the neck map. Revision C clears eight; the neck map stays a WARN. No check was loosened, skipped or removed. The texts were brought to revision C with figures from this run, not typed from the spec.

### Founder-page media (not in the repository)

In `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body/media/`, made by `logs/make_media.py` (`logs/media.log`) from `cad/out/renders/` and `drawings/png/` of the private copy. The renders use `render.py`'s camera settings, so the framing is the same as the revision B renders in `cad/out/renders/`.

| File | From | Size |
|---|---|---|
| `three_quarter_front.jpg` | `hero_three_quarter_front.png` | 1500 x 1125, 51 KB |
| `side.jpg` | `side_left.png` | 1500 x 1125, 55 KB |
| `rear.jpg` | `rear_three_quarter.png` | 1500 x 1125, 52 KB |
| `standing.jpg` | `standing_side_left.png` | 1500 x 1125, 58 KB |
| `tall.jpg` | `tall_side_left.png` | 1500 x 1125, 60 KB |
| `cutaway.jpg` | `cutaway_three_quarter.png` | 1500 x 1125, 67 KB |
| `exploded.jpg` | `exploded.png` | 1500 x 2025, 102 KB |
| `underside.jpg` | `underside.png` (new view) | 1500 x 1125, 49 KB |
| `sheet01.png` to `sheet08.png` (sheets 1, 2, 3, 4, 6, 8) | `drawings/png/sheet-0N-*.png` | 2000 x 1414, 269 to 355 KB |

All JPEGs are under 400 KB. Looked at: `three_quarter_front.jpg` (the outriggers beside the wheels) and `underside.jpg` (four screw holes, bill at the bottom).

### Bundle made and checked (`logs/make_bundles.log`, `logs/bundle_test.log`)

1. `make_bundles.sh`: `diff -ruN -x __pycache__ -x _tmp -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md base/robot/cad robot/cad > cad.diff` (exit 1 = differences found, as expected); `base.sha256` from `find cad -type f` in the base, `__pycache__` left out.
2. Official tree against `base.sha256`, 2026-12-16 03:35 UTC: all OK (`logs/official_vs_base.log`, empty).
3. `bundle_test.sh`: a second fresh copy of the base; `patch -p2 < design/rev-c/apply/design/design.diff` (the design step; exit 0); `patch -p1 --dry-run < cad.diff` exit 0, 17 files; `patch -p1 < cad.diff` exit 0; no `.rej` or `.orig`; `diff -r` of every text file of `cad/` (27 files) against the working tree: **0 differences**. The same for `drawings.diff`.

## Not done

- No hardware: nothing printed, assembled or measured.
- `keepout.py map` (the denser map that set the spine's safe range) was not re-run.
- Byte-for-byte reproducibility of the STEP, GLB and PNG files was not tested.
- C1 (H2 end stops) and C2 (stop button hole for a normally closed switch) stay open for the mechanical owner (`cad/SPEC_ISSUES.md`).
- No git command was run; nothing was committed.
