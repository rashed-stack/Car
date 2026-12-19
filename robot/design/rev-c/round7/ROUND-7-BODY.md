# Round 7, body lane (2026-12-19)

The body lane's work of round 7, under the lead's decisions 24, 25 and 27. Started from commit 1f4f479. Nothing
here changes a limit, a speed, a time budget, the safety controller's behaviour or the way the robot drives.
`design/spec.json`, `design/rev-c/spec.json` and `protocol/limits.json` are not edited: their sha256 are the same at
the end as at the start (`7c9fa276...`, `7c9fa276...`, `9dc2e59b...`). No spec conflict was found, so nothing was
added to `SPEC-PROPOSALS.md`. Nothing was committed.

## In plain words

- The desk-edge film clip now shows the whole stop: the robot drives to the edge, stops, backs off 11.8 mm and sits,
  ending 34.34 mm from the edge. Every other simulation output is byte for byte as landed.
- The drawings check gained one check: the part views must match the 3D model's part list. 157 checks now pass.
- The protocol now writes down three behaviours both controllers already had (I-9, I-10, I-11). No message, field,
  figure or limit changed.
- A hand-over bundle for a workshop can be made with one command. It is collected outside the repository with a
  zip beside it. It holds everything a workshop needs and a list of what is still open. Two runs give the same bytes.
- The chip image was built again. It differs from the round 6 record only in the build date that the build tools
  write into it.
- Films: the two Arabic subtitle times were moved (outside the repository). There is now a listening sheet and one
  film check script. All four newest films pass the machine check. Nobody has listened to them yet.

## A. Row 21: the desk-edge clip (decision 24)

| File | Change |
|---|---|
| `sim/exp_revc.py` | `record` callback in `_hip_move` and `_backoff_then_poses` (called after every physics step; none = unchanged path); new `desk_edge_clip_run` and part `clip_case` |
| `sim/results/desk_edge_clip.json` | new; deterministic (two runs, same sha256 `9fa4c025...`) |
| `sim/media.py` | `clip_cliff` records the clip's own case and refuses to keep a clip whose replay differs from the stored figures |
| `sim/media/desk_edge_stop.mp4`, `.jpg` | re-made: 169 frames, 5.633 s, 89,631 bytes; poster 21,579 bytes |
| `sim/report_text.py` | the clip's report line is written from `desk_edge_clip.json` |
| `sim/SIM_REPORT.md` | that one line (2 lines of text) |
| `sim/VERIFICATION.md` | dated section "Update 2026-12-19 (round 7)" |

The clip's case: stand, the cliff-only cap, edge 0.40 m ahead, 60 ms edge-to-brake, 25 degree beam; trigger
`cliff_bow_left`; closest during the stop 20.11 mm; backs off 11.8 mm; after the sit 34.34 mm; no fall.

Proofs:
- Kept hash list (`design/rev-c/apply/sim/logs/sim_generated.sha256`): before this round 95 OK and 2 FAILED (the two
  known since round 6). Now 93 OK and 4 FAILED: the same 2, plus the clip and its poster.
- sha256 of every file of `results/`, `models/`, `media/` against the copy taken at the start: only the clip, the
  poster and the new json differ.
- `SIM_REPORT.md` against the start: lines 500-501 only. `results/revc_claims.json`: same bytes. "spec stamp: 0 of 52".
- `pose_change` re-run with the hooked code (in a scratch copy, 614 s): equal to `results/revc_pose_change.json` once
  `wall_s` is removed.
- Planted fault: stored end distance changed to 35.34 mm in a scratch copy; `media.py` refused and deleted the mp4.
- Simulation tests: 52 passed, 2 xfailed (at the start and at the end). The simulation count stays 52.
- A contact sheet shows the drive and the stop; the back-off and the sit are small at this camera distance, so a
  person should watch the clip.

## B. T02b: the part views against the 3D model's part list (decision 24)

`drawings/check.py` item 4d (`PART_BOX_TOL_MM = 0.5`): the names in `cad/out/parts.json` and in
`views/partviews.json.gz` must be the same, and every face of every part's box within 0.5 mm. Result: 67 parts,
67 views, worst 0.27 mm (`glide_tub`). **The drawings check count goes from 156 to 157** (157 passed, 0 failed,
0 warnings; `check-report.json` gains this one line).

Planted faults in a scratch copy: a box moved 1 mm: 156 passed, 1 failed. `bill_tip` removed from `parts.json`:
155 passed, 4 failed. The negative test of round 6 repeated (spec height 310, a part renamed, revision D):
137 passed, 22 failed (was 136 and 22 with 156 checks). After each, the real files give 157 passed and the same
`check-report.json`. Texts: `drawings/README.md` (the count) and a new last section of `drawings/VERIFICATION.md`.
No sheet, view, picture or PDF was made again.

## C. Protocol I-9, I-10, I-11 written down

`protocol/PROTOCOL.md` (+47, -4 lines): sections 8.1 (I-9, a new motion that supersedes a running one), 8.5 (motion
end times include the old motion's run-out), 10.1 (I-10, the reported wheel speed and "at rest"), 18 item 6a (I-11,
when the SIM_INPUT cliff and depth values are first read), 19 (the three rulings, each naming the tests that show
it). `integration/PROTOCOL_ISSUES.md`: I-9, I-10 and I-11 marked "decided 2026-12-19" with a short ruling each.

Proofs that this is how both controllers already behave:
- Protocol tests: 334 passed (including `test_docs.py`, which checks every quoted limit key against `limits.json`).
  `gen_limits.py`, `gen_messages.py`, `gen_vectors.py` `--check`: all up to date.
- Firmware host build (Release, scratch folder): `ctest` 187 of 187 passed; `integ_opposite_turn_brakes_first_then_turns`
  and `integ_straight_superseded_by_turn_or_reversal` pass when run alone.
- Differential test, virtual against C++ controller, 3 repeats each: `b_opposite_turn_supersedes`,
  `i4_travel_cap_at_standstill`, `b_no_floor_bow_while_driving`, `b_cliff_two_readings`: 12 of 12 agree exactly.

## D. The hand-over bundle (decision 25)

New files: `tools/make_bundle.py` (standard library only) and `docs/handover/` (`START-HERE.md`, `FLASHING.md`,
`OPEN-ITEMS-FOR-BUILDERS.md`, `BOM-sources.csv`, and four generated pages: `PRINT-SETTINGS.csv`, `PRINT-SETTINGS.md`,
`SPINE-PINS.md`, `MOUNTING-FEATURES.md`).

- `python3 tools/make_bundle.py --pages` writes the four generated pages; `--out DIR --chip-image D` collects
  `DIR/Risha-handover/` and `DIR/Risha-handover.zip` (refused inside the repository); `--check --out DIR` verifies.
- The bundle holds the spec, the decisions, the status page, `parts.json`, the assembly and part STEP files, the
  STL files, the print guide and print settings, the drawing PDF, the BOM and `BOM-sources.csv`, wiring and the spine
  pin table, the build guide with its bench test plan, the open items, the safety pages, the firmware source, the
  chip image with its comparison and the flashing steps, the brain install steps and package lock, the protocol and
  its limits, `SOURCES.txt` and `MANIFEST.sha256`.
- Made twice outside the repository: 210 files each time (209 in the manifest plus the manifest), the two
  manifests the same bytes (sha256 `35748d9e...`), the zip the same bytes (sha256 `e96e5c17...`), **zip 6,926,587 bytes**.
  `--check`: 0 failures. Planted on a copy: a changed file, a missing file, an extra file, a changed `spec.json`:
  each 1 failure, exit 1 (on the first build of the bundle, whose zip was 6,926,376 bytes before the last page edits).
- Print settings: where the repository gives no figure, the page says "not specified". Nozzle 0.4 mm and layer
  0.2 mm are marked as the print guide's assumption.
- Spine pin table: the firmware's `pin_map.h` and the spec's proposed RP2350 pin map agree on every pin.
- `BOM-sources.csv`: 42 rows over BOM lines 1 to 37: 35 candidate parts, every one marked UNVERIFIED, found on
  2026-12-19 with generic searches of part descriptions only; 7 lines marked NOT SEARCHED (generic or made to
  drawing). No price and no line of `docs/BOM.md` or `docs/BOM.csv` changed.
- Mounting features are listed as the workshop's first job; nothing was modelled (decision 25).
- **Chip image:** built as round 6 did (pico-sdk 2.1.1 commit `bddd20f9`, tinyusb `86ad6e56`, arm-none-eabi-gcc 13.2.1,
  `-DPICO_BOARD=pico2`, Release; 0 compiler warnings; "check_image: no USB reset path, no test-only handler").
  Sizes are the same as the record (uf2 227,840; bin 113,548; text 113,548, bss 13,440). The sha256 differ:
  uf2 `45513243...`, bin `7cd02fa9...`. The only difference is the build date that the pico-sdk writes into the
  image ("Dec 19 2026" against "Dec 18 2026"). With that date put back, both equal the record (`8f9707a0...`,
  `ff2eff2e...`). The maker checks this and says so in `8-firmware/CHIP-IMAGE.md`. The `.elf` differs in size
  (1,738,672 against 1,739,932) because it also carries the build folder's path. The image has never run on a chip.

## E. Films (decision 27, outside the repository)

- Both Arabic subtitle files: cue 11 now ends at 00:01:14,800 (was 14,675) and cue 12 starts at 00:01:14,867 (was
  14,715). The text is unchanged. The old files are kept as `.bak`, and the film folder's note has a dated entry.
- A listening sheet lists, film by film, what a person must check: English 80.78 s, the three robot lines, the name at
  9.4 s and 79.8 s; Arabic 2.00 s and 51.75 s, every line for Gulf pronunciation, the subtitle change at 74.7 s.
- One check script prints a PASS/FAIL table for the four newest films: **28 of 28 PASS**. The Arabic films measure
  0.0014 at 2.00 s and 0 frames over 0.1 against their own mixes. With the old subtitle files, both Arabic films
  fail the subtitle check, as they should.

## Left as they are

- Rows 46 and 61 (decision 24).
- `design/rev-c/apply/PREPARED-OUTPUTS.md` and the landing's hash lists are records of the landing day; the clip and
  its poster now differ from them (A above).
- The founder's decisions, the films' brand words (F02), the voice licence, and the listening itself.

## For the records engineer

Counts that moved:
- **Drawings check: 156 to 157 passed** (0 failed, 0 warnings). `docs/check_docs.py` now ends "RESULT: FAIL" with one
  failure, and it is this one: "STATUS.md: 'drawings check: 156 passed, 0 failed, 0 warning': drawings check.py counts
  is 157 in the result files". Lines to bring up: `docs/STATUS.md` line 23 ("drawings check: 156 passed");
  `docs/test_check_docs.py` line 72 (needle "drawings check: 156 passed"); `docs/VERIFICATION.md` where it quotes the
  drawings count. Every other figure of check_docs passes (1029 figures, 232 key figures, 74 measured with this
  1 mismatch, 38 decisions).
- Simulation: tests 52 passed, 2 xfailed (unchanged); simulation count 52 (unchanged); `revc_claims.json` unchanged.
- Protocol tests 334 (unchanged). Firmware `ctest` 187 (unchanged).
- New: `sim/results/desk_edge_clip.json`; `tools/make_bundle.py`; eight files in `docs/handover/`.

Lines still saying "open" that this round closed (other owners' files, left alone):
- Row 21 (the desk-edge clip): `design/rev-c/ROUND-6.md` line 205, and `design/rev-c/AFTER-LANDING.md` line 111 ("Not run: ...
  the desk-edge film clip"). Closed: see A.
- T02b: `design/rev-c/ROUND-6.md` line 220. Closed: see B.
- I-9 to I-11: `integration/README.md` line 56 still says "(new, open)"; `integration/REPORT.md` lines 353-355 say
  "not decided". Decided: see C.
- The chip image "Not run" in `design/rev-c/AFTER-LANDING.md` line 111: the image is built again and in the bundle. It has still never
  run on a chip.
- **G01, to close:** "G01 closed: corrected on 2026-12-18 (credits page reworded; both Arabic films re-encoded at
  320 kbit/s). Measured again in round 7: 0.0014 at 2.00 s and 0 frames over 0.1 in both Arabic films. The films row
  keeps F02, the licence and the listening." Places: `design/rev-c/ROUND-6.md` line 200 and
  `design/rev-c/round6/ROUND-6-OPEN.md` lines 216-219.

The bundle copies `docs/STATUS.md` and the other pages as they are when the maker runs. Make it again after the
records step (`python3 tools/make_bundle.py --out <folder outside the repository> --chip-image <built image>`); its
`--check` fails if a copied page has changed since.

## Fix round (2026-12-19, after the independent check `CHECK-BODY-7.md`)

Every finding was checked again first; all thirteen are right. The fixes touch only the body lane's files and the
house server trial's record. No limit, speed, time budget, controller rule or spec figure changed; `design/spec.json`,
`design/rev-c/spec.json` and `protocol/limits.json` keep their sha256 (`7c9fa276...`, `7c9fa276...`, `9dc2e59b...`).
No firmware source changed. No paid model call (USD 0).

### In plain words

- The flashing page now says plainly that the chip image reads the stop button as normally closed (the safe
  setting), that this is how the image in the bundle was built, and that a normally open button must not be wired.
  The bundle maker now refuses a chip image built any other way and writes the image's build options down.
- The start page now says first that the printed parts cannot be assembled as they are (no screw bosses, insert
  pockets or bearing seats), and puts the mounting page in the reading order.
- The bundle now carries the CAD source and the drawings source, so the workshop can add those features. This was
  tried from the zip alone: the 3D model rebuilt, its check gave the same result as the repository (32 pass, 1 warning,
  0 fail), and the drawings check gave 157 passed.
- The bundle carries no folder path of the computers it was made on any more, and its check now looks for them.
- The desk-edge clip now says "Simulation, not a real robot" on every frame. Nothing else in the simulation changed.
- The bundle zip is now the same bytes even when the chip image is built in two different folders: 296 files,
  7,327,323 bytes.

### Finding by finding

| No. | What was done | Proof |
|---|---|---|
| B7-01 (major) | `docs/handover/FLASHING.md`: new section "The stop button: normally closed" (the build default, decision 25; a pressed button or a broken wire reads as pressed; wire a normally closed contact; OFF is the revision B wiring and not for this robot). It names the two stale texts in the bundled firmware source (`README.md` "Build options", the comment above `STOP_SENSE_NC` in `pin_map.h`), which are the firmware owner's to correct. `tools/make_bundle.py`: the chip image folder must be its build folder; its `CMakeCache.txt` must show `RISHA_DEV_BUILD=OFF`, `RISHA_STOP_SENSE_NC=ON`, Release, pico2, or the maker refuses; `CHIP-IMAGE.md` lists the options; `--check` fails if they are not recorded there. `START-HERE.md` gains the same rule. | Chip image built again (pico-sdk `bddd20f9`, gcc 13.2.1, 0 warnings, "check_image: no USB reset path, no test-only handler"): uf2 227,840 bytes `45513243...`, bin 113,548 bytes `7cd02fa9...`, as before; build cache shows `RISHA_STOP_SENSE_NC:BOOL=ON`, `RISHA_DEV_BUILD:BOOL=OFF`. Planted: the cache changed to `RISHA_STOP_SENSE_NC=OFF`: refused, exit 1; no cache: refused, exit 1 |
| B7-02 | `START-HERE.md`: a bold paragraph right under the opening ("The printed parts cannot be assembled as they are"); `MOUNTING-FEATURES.md` and the source folder's page are step 3 of the reading order. | Bundle `START-HERE.md` |
| B7-03 | New bundle folder `11-source/robot/` in the repository's own layout: the tracked CAD source (`cad/`, with `params.json`, the checks and the top-level reports of `cad/out/`), the drawings source (all but the PNG pages and the PDF, which `make_all.py` makes again), and `design/spec.json` (checked against the official sha256 like the other copy). New page `docs/handover/SOURCE-README.md` (bundled as `11-source/README.md`): what is there, what is left out and why, the order of work. `MOUNTING-FEATURES.md`, `PRINT-SETTINGS.md` and `OPEN-ITEMS-FOR-BUILDERS.md` point to it; `OPEN-ITEMS` and `START-HERE` say that the round records they name are in the repository at the commit in `SOURCES.txt`, not in the bundle. | From the zip alone, in a scratch folder: `build.py` 67 parts (+24 Wade), 0 invalid solids, `parts.json` equal to the repository's; `views.py` done; `cad/check.py` 32 PASS, 1 WARN, 0 FAIL (the official count); drawings `make_all.py` 15 pages, `check.py` 157 passed, 0 failed, 0 warnings |
| B7-04 | The `.elf` is bundled with its debug data removed (`arm-none-eabi-objcopy --strip-debug`; symbols kept, 169,172 bytes); `CHIP-IMAGE.md` says so and describes the bundled files. Development progress notes (`PROGRESS*.md`) are left out of every bundled source tree. Text files copied from the repository have the repository's own folder prefix shortened (only `1-spec/MASTER_SPEC.md` line 5 had it; `SOURCES.txt` marks the file; `--check` compares against the same shortening). `--check` scans every file, text and binary, for a home folder other than the robot's own users, a session or scratch folder: one hit is a failure. | Final bundle: 0 hits. Planted: a session path appended to the bundled `.elf` with its manifest line updated: 1 failure, exit 1. The old checks still work: a changed `START-HERE.md`, a missing STEP file and an extra file: 3 failures |
| B7-05 | `sim/media.py`: a `label` argument of `Recorder` and a `caption()` that burns "Simulation, not a real robot" into every frame; used only by `clip_cliff`. | Replay equal to `results/desk_edge_clip.json` (stop 20.11 mm, back-off 11.8 mm, end 34.34 mm, no fall). Clip 169 frames, 5.633 s, 91,953 bytes (`da74d7c4...`), poster 25,921 bytes (`e885369b...`); made twice, the same bytes. Of the 96 files of `sim/results`, `models`, `media`, only the clip and its poster changed. `SIM_REPORT.md` re-written with the same bytes. Simulation tests 52 passed, 2 xfailed. `sim/VERIFICATION.md` has a dated note. The back-off and the sit are still small on screen: a person should watch it |
| B7-06 | Not reverted: the edit to `integration/PROTOCOL_ISSUES.md` (I-9 to I-11 marked decided) is correct and goes with the PROTOCOL.md text. It is outside the lane's file list, so it is **for the lead to accept, or to move to the records step** with `integration/README.md` line 56 and `REPORT.md` lines 353-355 (listed below). | `git diff` of that file: only the three rulings |
| B7-07 | The checker's replay was run again on the working tree at 17:09 UTC: 495 calls, 1,485 decisions, 0 differ. Recorded in `HOUSE-SERVER-TRIAL.md` section 9 with the command. **Left for the final commit**: it must be run once more there (the mind lane's files are still moving). | `revc/round7/bodyfix/exp/replay_now.log` |
| B7-08 | `HOUSE-SERVER-TRIAL.md`: the H8 row now says "CONFIRMED for the save; the fetch without login NOT SHOWN (no kept output)", the summary says the same, and section 9 says how to show it. The brain's rule does not depend on it (the snapshot call needs the phone). | The record |
| B7-09 (nit) | Kept at 0.5 mm: it is the lead's figure (decision 24). Today's worst is 0.27 mm (`glide_tub`), so 0.3 mm would pass now; proposed for the next drawings change, not made here. | - |
| B7-10 (nit) | The landing records are the records engineer's; added to the list below. | - |
| B7-11 (nit) | `START-HERE.md`: "Of its 42 rows, 35 name a candidate part, each marked UNVERIFIED; 7 are marked NOT SEARCHED". | Counted from `BOM-sources.csv`: 35 and 7 |
| B7-12 (nit) | Right: the bundle copies `docs/STATUS.md` and the other pages as they are. Its `--check` fails if a copied page changed since. Make the bundle again after the records step (command below). | - |
| B7-13 (nit) | Outside the repository: the 2026-12-17 films, their subtitle files (the Arabic one with the old times) and the poster were moved from the top of `film-final/` into `film-final/old-2026-12-17/`; the listening sheet says so. | `film_check.py` again: RESULT: PASS (28 checks, 0 FAIL) |

### Checks at the end of the fix round

| Check | Result |
|---|---|
| Hand-over bundle, made twice from nothing with two separate chip builds | 296 files each (295 in the manifest plus the manifest), zip 7,327,323 bytes, the same bytes both times (sha256 `012e2e27...`), manifest `97fa513d...`; `--check`: 295 in the manifest, 290 from the repository, 0 failures |
| Drawings check | 157 passed, 0 failed, 0 warnings; `check-report.json` the same bytes |
| Simulation tests | 52 passed, 2 xfailed |
| Protocol tests | 334 passed |
| Design check (`design/budgets.py`) | 583 passed, 5 warnings, 0 failures, RESULT: PASS |
| `docs/check_docs.py` | RESULT: FAIL with the one known failure: `docs/STATUS.md` says "drawings check: 156 passed", the result file says 157 (the records engineer's line) |
| `docs/test_check_docs.py` | 67 passed, 1 failed (`test_clean_copy_passes`, the same STATUS line) |
| Films (`film-final/chk/film_check.py`, outside the repository) | 28 of 28 PASS |
| sha256 of the spec and limits files | unchanged |

Files changed in this fix round: `docs/handover/FLASHING.md`, `START-HERE.md`, `OPEN-ITEMS-FOR-BUILDERS.md`,
`MOUNTING-FEATURES.md` and `PRINT-SETTINGS.md` (generated), new `docs/handover/SOURCE-README.md`; `tools/make_bundle.py`;
`sim/media.py`, `sim/media/desk_edge_stop.mp4` and `.jpg`, `sim/VERIFICATION.md`; `design/rev-c/round7/HOUSE-SERVER-TRIAL.md`;
this page and `CHECK-BODY-7.md` (section "Response").

### For the lead and the records engineer (added by the fix round)

- Counts: unchanged by the fix round (drawings 157, simulation 52 and 2 xfailed, protocol 334, design 583/5/0). The
  desk-edge clip is now 91,953 bytes with a 25,921-byte poster (A above quoted 89,631 and 21,579).
- B7-06: accept the `integration/PROTOCOL_ISSUES.md` edit, or move it to the records step.
- B7-07: replay the house trial on the final commit:
  `python3 -I replay_house.py <the final commit's robot/brain> revc/round7/house/exp` (script in
  `revc/round7/bodyfix/exp/`); it must end "decisions differing 0".
- B7-10: `design/rev-c/apply/PREPARED-OUTPUTS.md` and the landing hash list still name the old clip and poster. One dated
  line there should say that round 7 re-made both (now `da74d7c4...` and `e885369b...`), so a fallback unpack of the
  landing archive is not taken to be current.
- B7-01, firmware owner: `firmware/README.md` lines 162-164 and the comment at `firmware/targets/rp2350/pin_map.h`
  line 32 still describe the stop-button option the revision B way (the code's default is normally closed). Text
  only; the bundle's FLASHING page already warns about both.
- B7-12: after the records step, make the bundle again:
  `python3 tools/make_bundle.py --out <folder outside the repository> --chip-image <the chip image's build folder>`,
  then `--check --out` the same folder.
