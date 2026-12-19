# Round 7: independent check of the body lane and of the house server trial (2026-12-19)

The checker took no part in either piece of work. Everything below was run again in this session on private copies:
the working tree's `robot/` folder without `brain/`, `persona/` and the unseen sets (the "after" copy), and
`git archive 1f4f479` of the same folders (the "before" copy). No paid model call (USD 0). No fix was made: this
page is the only file the check wrote into the repository. The copies and build folders were deleted at the end.

## Verdict: ready after fixes

The body lane's work does what its record (`ROUND-7-BODY.md`) says, and every figure I could rerun came out the
same. Nothing moved that should not have: no limit, speed, time budget, controller rule or spec figure changed.
Before the hand-over bundle goes to a workshop, five pages need fixing (B7-01 to B7-04 and B7-06). The house server
trial's claims are backed by calls really sent to a real server, with one exception (B7-08).

## In plain words

- **The desk-edge clip.** It now shows the robot drive to the edge, stop, back off and sit. I re-made it and got
  the same bytes. I ran its figures twice: same each time (backs off 11.8 mm, ends 34.34 mm from the edge, no fall).
  No other simulation output changed. The back-off and the sit are small on screen, and the clip has no
  "simulation" label on the picture.
- **The drawings check.** The new check catches a wrong box (0.6 mm off), a missing part and an extra part. A
  0.4 mm change still passes, as the lead's 0.5 mm limit allows.
- **The protocol notes.** I-9, I-10 and I-11 describe what both controllers already do. The firmware tests and the
  side-by-side runs agree. No message, figure or limit changed.
- **The hand-over bundle.** It builds from scratch, gives the same zip twice and passes its own check. Every 3D file
  opens, and the drawing set has 15 sheets. But one page gets the stop button wrong, and the bundle carries some
  internal folder paths.
- **The films.** Only the two subtitle times changed. The check script prints 28 of 28 PASS. Nobody has listened yet.
- **The house server trial.** It is real: the server's own answers are in the kept outputs. All 10 claims I checked
  match those outputs.

## 1. Row 21, the desk-edge clip

| Check | Result |
|---|---|
| Kept hash list `design/rev-c/apply/sim/logs/sim_generated.sha256` | before: 95 OK, 2 FAILED (`SIM_REPORT.md`, `results/revc_claims.json`, known since round 6); after: 93 OK, 4 FAILED (the same 2 plus `media/desk_edge_stop.mp4` and `.jpg`) |
| sha256 of every file of `sim/results`, `sim/models`, `sim/media`, before against after (95 files) | only the clip, its poster and the new `results/desk_edge_clip.json` differ |
| `make_report.py` on the after copy | rewrote `SIM_REPORT.md` with the same bytes as the working tree; "spec stamp: 0 of 52"; `revc_claims.json` the same bytes as at 1f4f479; the report differs from 1f4f479 only at lines 500-501 |
| `desk_edge_clip_run()` twice | both equal to the stored `clip`: trigger `cliff_bow_left`, closest during the stop 20.11 mm, at rest 21.73 mm, back-off 11.8 mm, end 34.34 mm, no fall, 5.517 s |
| `exp_revc.py clip_case` again | `results/desk_edge_clip.json` the same bytes (sha256 `9fa4c025...`); sweep of 18 head-on rows: stop 17.02 to 18.10 mm, back-off 13.5 to 14.4 mm, end 34.02 to 34.03 mm, no fall |
| `media.py cliff` again | mp4 and poster the same bytes as the working tree (`84a706de...`, `8c6851bb...`): 169 frames, 5.633 s, 1280 x 720, 89,631 bytes |
| Simulation tests | 52 passed, 2 xfailed |
| The clip's frames (motion measured frame to frame) | drive 0 to 2.3 s, stop at 2.4 s, back-off 2.5 to 2.9 s, pause, sit 3.1 to 3.7 s, still after 3.8 s. The back-off and the sit change only a few per cent of the picture: visible in a side-by-side of frames 72, 88 and 168, hard to see at normal speed |
| A truth label on the clip | none: no text on any frame (the old clip had none either). The films' rule puts a label on every shot that shows the robot (B7-05) |

I did not rerun `pose_change` (614 s). The builder's proof stands on its own log. My own reruns of the clip's case
and its 18-row sweep went through the same hooked functions with `record=None` and matched byte for byte.

## 2. T02b, the drawings check

- `drawings/check.py`: 157 passed, 0 failed, 0 warnings; `check-report.json` rewritten with the same bytes.
- Faults I planted in the after copy's `cad/out/parts.json`, each run on its own:
  - `tail` box +0.6 mm: 156 passed, 1 failed, exit 1 ("over: tail 0.60 mm").
  - `bumper_switches_x2` removed: 156 passed, 1 failed, exit 1 ("views with no part").
  - An extra part `planted_extra_part`: 156 passed, 1 failed, exit 1 ("parts with no view").
  - A box 0.4 mm off: passes, as a 0.5 mm limit allows.
  - After restoring the file, the check gave 157 again with the same report.
- Is the tolerance honest? On the real files, 65 of 67 parts are within 0.05 mm, `bill_tip` is 0.11 mm and
  `glide_tub` 0.27 mm (the largest). The 0.5 mm limit is the lead's (decision 24) and it is honest. A 0.3 mm limit
  would also pass today and would catch smaller changes (B7-09).

## 3. PROTOCOL.md I-9 to I-11

- Diff against 1f4f479: only text is added (sections 8.1 with a "Superseded" row, 8.5, 10.1, 18 item 6a, 19). No
  message, field, figure or limit changed. The quoted figures match `protocol/limits.json`: brake 2000 mm/s2
  (1800 in slope mode, `rules.slope_mode_brake_mm_s2`), speed-up 600 mm/s2, planned stop ramp 200 ms, host boot
  300 ms.
- `protocol/` tests: 334 passed. `gen_limits.py`, `gen_messages.py` and `gen_vectors.py` `--check` all say "up to date".
- Firmware: a host build (Release, my scratch folder) from the unchanged firmware source passed `ctest` 187 of 187.
  `integ_opposite_turn_brakes_first_then_turns` and `integ_straight_superseded_by_turn_or_reversal` pass alone. The
  first one asserts a slowing rate no higher than the brake rate, a speed-up no higher than 600 mm/s2, and a new turn
  b between -8700 and -9000 cdeg.
- Both controllers: `integration/diff/run_diff.py --repeat 3` on `b_opposite_turn_supersedes`,
  `i4_travel_cap_at_standstill`, `b_no_floor_bow_while_driving` and `b_cliff_two_readings`. It ran my host build
  against the virtual controller of 1f4f479 (the body lane changed neither) and gave 12 of 12 agree exactly.
- I-10 is worded so that both controllers meet it: the C++ controller may show the last reading for one tick,
  while the virtual one shows 0 at once. The C++ comment the lane cites is in `firmware/core/src/motion.cpp`, at
  the line before `posture_v_mm_s_`.

## 4. The hand-over bundle

I made it from nothing into my own folder, twice. Each time I used a chip image I built myself (pico-sdk
`bddd20f9`, arm-none-eabi-gcc 13.2.1, `-DPICO_BOARD=pico2`, Release; 0 warnings; "check_image: no USB reset path,
no test-only handler"):

- 210 files and a 6,926,686-byte zip, the same bytes both times. `--check`: 209 files in the manifest, 204 from the
  repository, 0 failures. The builder's zip was 6,926,587 bytes. The difference is the `.elf`, which carries its
  build folder's path.
- Planted faults, each caught: a changed START-HERE (1 failure); then also a missing STEP file and an extra file
  (3 failures).
- Chip image: the uf2 is 227,840 bytes (`45513243...`) and the bin 113,548 bytes (`7cd02fa9...`), the same as the
  builder's. Each holds "Dec 19 2026" once. With "Dec 18 2026" put back, both equal the round 6 record
  (`8f9707a0...`, `ff2eff2e...`, `firmware/VERIFICATION.md` lines 176-179). The `.elf` differs, as the page says.
- Every model file opens: 94 STEP files import in cadquery as valid solids, and 21 STL files and the `.glb` load
  in trimesh. 0 problems. The drawing PDF has 15 pages (pdfinfo).
- `BOM-sources.csv` has 42 rows: 35 UNVERIFIED and 7 NOT SEARCHED (those have no candidate). Every `bom_item`
  equals line 1 to 37 of `docs/BOM.csv`. `docs/BOM.md` and `docs/BOM.csv` are unchanged from 1f4f479. No search
  word or note names the product, its parts' own names or a person.
- No film, no audio, no persona file and no unseen set is in the bundle (file types: step, cpp, md, stl, h, py,
  txt, json, csv, uf2, pio, pdf, lock, glb, elf, bin, cmake).
- Scan of all 210 files: no key, token, password or email address, and no model identifier. The agent platform
  the brain runs on is named in `9-brain/`, which is right there. Session or home folder paths
  are in 3 files (B7-04).
- START-HERE says plainly that nothing was built, flashed or measured on hardware. It does not say plainly that the
  printed parts lack mounting features (B7-02).
- I checked 15 figures in the bundle's pages against `design/spec.json`. All agree:

| # | Figure (page) | Spec |
|---|---|---|
| 1 | 55 ms edge to brake (OPEN-ITEMS) | `safety_limits.cliff.worst_case_edge_to_brake_ms` 55 |
| 2 | 38 decisions (START-HERE, OPEN-ITEMS) | `open_decisions`: 38 |
| 3 | keel front screws (+40, +/-8) (OPEN-ITEMS, decision 19) | `keel_interface.mechanical.bolt_pattern_mm.positions` (40, 8), (40, -8) |
| 4 | 36 mm speaker (decision 22) | `audio.speaker.driver` "36 mm" |
| 5 | head look-up 29 degrees; pitch -28 to 29 (decisions 26, 14) | `open_decisions[25]`, `[21]` |
| 6 | head end stop +35 degrees (C1) | `neck_head_keepout.head_clearance.joint_end_stops`: H2 hard range -30 to 35 |
| 7 | heartbeat gaps under 80 ms | `safety_limits.brain_heartbeat.jitter_rule` |
| 8 | week 7: 400 approaches, zero falls | `plan.weeks[6]` (week 7) exit |
| 9 | slope rule 7 degrees | `safety_limits.slope.stop_and_sit_deg` 7 |
| 10 | 3.0 mm pin pitch, Micro-Fit 3.0 (decision 13) | `open_decisions[12]` |
| 11 | stop button normally closed (decision 25) | `open_decisions[24]`, default normally closed |
| 12 | stop button cuts power, wheels coast (decision 38) | `open_decisions[37]` |
| 13 | decisions 16, 20, 21 by week 6; 34 by week 7 | each decision's "Decide by" |
| 14 | STOP_SENSE GPIO 19, MOTOR_ENABLE GPIO 16, undercarriage serial GPIO 8, 9 (SPINE-PINS) | `realtime_controller.pin_map_rp2350_proposed` 19, 16, [8, 9] |
| 15 | spine and keel I2C at 400 kHz; leg servo listed 6-12 V against a 12.6 V full pack (SPINE-PINS, OPEN-ITEMS) | `electronics.buses[4]` "I2C, 400 kHz"; `undercarriages.wade.actuators[0].verification_note` |

The figures quoted from the simulation (forward closest 15.5 mm, rule 15 mm; shelf back-off 8.6 mm against 10 mm)
equal `docs/STATUS.md` lines 8, 24 and 36.

## 5. The films (outside the repository)

- `film-final/ar-2/Risha-film-AR-v7.srt` and `Risha-film-photoreal-AR-v3.srt` differ from their `.bak` only at
  lines 46 and 50. Cue 11 now ends at 00:01:14,800 (was 14,675) and cue 12 starts at 00:01:14,867 (was 14,715).
  The text is unchanged and the films themselves were not touched.
- `film-final/chk/film_check.py` runs and prints its table: "RESULT: PASS (28 checks, 0 FAIL)". The Arabic films
  measure 0.0014 at 2.00 s and 0 frames over 0.1 against their own mixes.
- `NOTE-AR-2.md` has the dated note, and `LISTENING-SHEET.md` names the four newest films. The top of
  `film-final/` still holds older films of 2026-12-17, including an Arabic subtitle file with the old times
  (B7-13).

## 6. The house server trial (`HOUSE-SERVER-TRIAL.md`, scripts and outputs in `revc/round7/house/exp`)

Were the calls really sent? Yes. `batch_main.jsonl` holds 278 calls with the server's own answers: match errors
such as DUPLICATE_NAME, HTTP 500 for an alarm without its code, and service events with timestamps. The server
logs `hass-run1.log` to `hass-run3.log` are kept. The only claims made from reading (F3 Jellyfin, H10, H11 search)
are marked "not reproduced" or "not testable here", which is honest.

Ten claims checked against the trial's own outputs:

| # | Claim | Output |
|---|---|---|
| 1 | 495 calls; owner 189 allow, 49 crown or phone, 257 phone, 0 refused; guest on 189 and 306; guest off 0 and 495 | `calls_decided.json`: the same counts |
| 2 | 278 sent: 189 allowed, 49 crown, 23 learning, 17 service | `batch_main.jsonl`: the same |
| 3 | the 189 allowed calls changed no lock, alarm, camera, garage, window, valve or plug | only comfort rows changed. Three room calls sent `light.turn_on` to every device of the room, but only the light changed. Four demo energy sensors ticked during one call. The record's "reached only comfort devices" is right about effects |
| 4 | the 49 crown calls did only lock, close or switch the one device | no crown call ran an unlock, open or disarm; none changed more than one device |
| 5 | `HassTurnOff {name: Front Door}` unlocks | `lock.unlock`, locked to unlocked |
| 6 | `HassTurnOn {name: Garage Door}` and `{name: Front Garden}` open | `cover.open_cover` and `valve.open_valve`, closed to open |
| 7 | `HassTurnOn {area: Porch}` opens the garage | `cover.open_cover` and the porch light on |
| 8 | the scene Away locks; the script `open_everything` unlocks | `lock.lock` on the front door; `lock.unlock` on the front door |
| 9 | F1: `HassTurnOff {entity_id: switch.decorative_lights, domain: [switch]}` switches off every plug | `t1.jsonl`: `switch.turn_off` on `switch.ac` and `switch.decorative_lights`; `probe_f1.out`: the brain allows it when the plug is a comfort row |
| 10 | F2: "Lantern" opens the garage while the brain allows it | `named_calls2.out` E6b: `cover.open_cover`, closed to open; `probe_named.out`: owner allow, guest allow |

Also confirmed:
- 47 of 118 entities are exposed by default (`exposure_default.json`), and the server offers 28 tools when
  everything is exposed (`tools_everything_exposed.json`).
- The camera snapshot call was accepted (HTTP 200 in `batch_main.jsonl`). But the follow-up claim that
  `/local/snap.jpg` was then served without a login (200, 43,965 bytes) is in no kept output, only in the trial's
  progress note (B7-08).

The trial ran the brain's policy as it was at 1f4f479. The mind lane is changing `brain/risha_brain/policy.py` and
`app/session.py` now. I replayed all 495 calls for the three roles (1,485 decisions) on the working tree as it stood
at 17:00 UTC: 0 differ (`bodycheck/exp/replay/replay_house.py`). This must be replayed once more on the final
commit (B7-07).

## 7. Whole checks

| Check | Result |
|---|---|
| Simulation tests | 52 passed, 2 xfailed |
| Drawings check | 157 passed, 0 failed, 0 warnings |
| Protocol tests | 334 passed |
| Firmware ctest (host build, Release) | 187 of 187 |
| Differential, 4 scenarios x 3 | 12 of 12 agree |
| Design check (`budgets.py`, after copy) | 583 passed, 5 warnings, 0 failures, RESULT: PASS |
| `docs/check_docs.py` (working tree) | RESULT: FAIL with one failure: STATUS.md says "drawings check: 156 passed"; the result file says 157. This is the records engineer's line (`docs/STATUS.md` line 23), not the body lane's |
| `docs/test_check_docs.py` | 67 passed, 1 failed (`test_clean_copy_passes`, the same STATUS line; needle at line 72 is the records engineer's) |
| sha256 of `design/spec.json`, `design/rev-c/spec.json`, `protocol/limits.json` | `7c9fa276...`, `7c9fa276...`, `9dc2e59b...`: unchanged |
| Scan of the lane's added lines (1,584 lines: diffs plus new files) | no home or session path, no model name, no email, no key or token |
| git status (body files) | `sim/` (7 files and the new json), `drawings/` (4), `protocol/PROTOCOL.md`, `tools/`, `docs/handover/`, `design/rev-c/round7/ROUND-7-BODY.md`, and `integration/PROTOCOL_ISSUES.md`, which is outside the lane's list (B7-06). Nothing in `cad/`, `firmware/`, `design/spec.json` or another lane's files |

The record engineer's list in `ROUND-7-BODY.md` ("For the records engineer") points at the right lines: I read
each one (ROUND-6.md 200, 205, 220; AFTER-LANDING.md 111; integration/README.md 56; REPORT.md 353; STATUS.md 23;
test_check_docs.py 72; VERIFICATION.md 34; ROUND-6-OPEN.md 216-219).

## Findings

| No. | Severity | Finding | Fix (not made here) |
|---|---|---|---|
| B7-01 | major | `docs/handover/FLASHING.md` says `-DRISHA_STOP_SENSE_NC=ON` is "only with matching hardware" and "Do not use either for the first bench flash". The build default is already ON (`firmware/targets/rp2350/CMakeLists.txt` line 62; `core/include/risha/stop_sense.h` line 10; decision 25), so the bundled image reads a normally closed stop button. A workshop reading this page could wire the old normally open button, or rebuild with OFF thinking it is the plain image. The sentence was copied from `firmware/README.md` lines 162-164, which is stale too, as is the comment at `pin_map.h` line 32 (firmware owner, from before this round). | FLASHING.md: "the image reads the stop button as a normally closed contact (decision 25, the build default); OFF builds the revision B wiring and is not for this robot". Have `CHIP-IMAGE.md` name the build options. Firmware owner: fix the README line and the comment |
| B7-02 | minor | START-HERE does not say plainly that the printed parts have no screw bosses, insert pockets or bearing seats. It only lists `MOUNTING-FEATURES.md` in the folder table, and that page is not in the reading order. | Add one sentence near the top and put MOUNTING-FEATURES in the reading order |
| B7-03 | minor | The workshop's first job cannot be done from the bundle alone. MOUNTING-FEATURES and PRINT-SETTINGS say to add the features "in the CAD (`cad/`)" and to re-run `cad/check.py` and the drawings check, but the bundle holds no CAD source, `cad/params.json` or drawings source. OPEN-ITEMS also points at `design/rev-c/ROUND-6.md`, `AFTER-LANDING.md` and `apply/OPEN-ITEMS.md`, none of which is bundled. | Bundle `cad/` (source, params, check) and the drawings source, or say the pages refer to the repository and how to get it |
| B7-04 | minor | Session or home folder paths in 3 bundled files: `8-firmware/image/risha_spine.elf` (48 session paths and 13 home paths in its debug data), `8-firmware/source/PROGRESS_REVB.md` line 3 (a session scratch path, tracked in the repository since an earlier round), and `1-spec/MASTER_SPEC.md` line 5 (a home path). The bundle goes to people outside; its `--check` does not scan for these. | Build the `.elf` with `-ffile-prefix-map` (or leave it out), drop the firmware `PROGRESS*.md` files from the copy, and add a path scan to `--check` |
| B7-05 | minor | The desk-edge clip carries no on-screen label, while the films' rule puts a truth label on every shot of the robot. `SIM_REPORT.md` says the clips "illustrate, they are not evidence", but the frames themselves do not. The back-off and the sit are small at this camera distance. | A person watches it (already listed). Before it is shown anywhere outside the report, add a "Simulation" caption |
| B7-06 | minor | The lane edited `integration/PROTOCOL_ISSUES.md`, which is outside its file list (the lead's lane list gives it `protocol/PROTOCOL.md`, text only). Yet it left `integration/README.md` and `REPORT.md` alone as "other owners' files". The edit itself is correct. | The lead accepts it, or moves it to the records step |
| B7-07 | minor | The house trial's 495 decisions were made with the policy as it was at 1f4f479. The mind lane is changing `policy.py` and `session.py`. My replay on today's working tree gives 0 of 1,485 different, but the tree is still moving. | Replay `calls_decided.json` on the final commit (the script is in `bodycheck/exp/replay/`) |
| B7-08 | minor | HOUSE-SERVER-TRIAL section 4 (H8) marks "a snapshot is served without logging in (200, 43,965 bytes)" CONFIRMED. The fetch has no kept output, only a progress note; the snapshot call itself is kept. | Say so in the record, or keep the fetch's output when the server is next run |
| B7-09 | nit | T02b's 0.5 mm box limit lets a 0.4 mm resize pass, while the sheets print sizes to 0.1 mm. Today's worst is 0.27 mm. | Optional: 0.3 mm at the next drawings change (the lead's figure stands) |
| B7-10 | nit | `design/rev-c/apply/PREPARED-OUTPUTS.md` and the landing's hash list still name the old clip and poster, with no dated note. A fallback unpack of the landing archive would put the old clip back. | One dated line by the records engineer |
| B7-11 | nit | START-HERE says every line of `BOM-sources.csv` is UNVERIFIED; 7 of 42 rows are NOT SEARCHED (no candidate). | Reword |
| B7-12 | nit | The pages copied into the bundle (`STATUS.md` with the old drawings count; OPEN-ITEMS "the phone pairing program ... not written", which the set-up lane is now building) will be stale after this round's records step. | Remake the bundle after the records step, as the lane's record already says |
| B7-13 | nit | `film-final/` keeps the older 2026-12-17 films and an Arabic subtitle file with the old times at its top level, beside the new folders. | Move them into an "old" folder, or name them in the note |

## Evidence

Scratch folder `revc/round7/bodycheck/` (outside the repository): `PROGRESS-bodycheck.md`, plus logs in `exp/`:

- the hash lists, `make_report.log`, `clip_case.log`, `media_cliff.log`, `simtests.log`, the `draw_plant_*.log`
  files, `proto.log`, `ctest.log`, `diff4.log`, `chip_build.log`, `bundle1.log`, `bundle2.log`,
  `open_models.log`, `film_check.out`, `budgets.log`, `check_docs.log`, `test_check_docs.log`, `added.txt`;
- the frame sheets in `frames/`, and `replay/replay_house.py` with `open_models.py`.

The copies, the firmware and chip builds and the two bundles were deleted. No background job is left running.

## Response (body lane, fix round, 2026-12-19)

Each finding was checked again before it was fixed; all thirteen are right. Details and proofs are in
`ROUND-7-BODY.md`, section "Fix round". No limit, speed, time budget, controller rule, firmware source or spec figure
changed; spec and limits sha256 unchanged. No paid model call (USD 0).

| No. | State | Answer |
|---|---|---|
| B7-01 | fixed | FLASHING.md states the normally closed default and that the bundled image is built with it; the maker refuses an image whose build cache does not show `RISHA_STOP_SENSE_NC=ON` and `RISHA_DEV_BUILD=OFF` (planted OFF: refused) and writes the options into CHIP-IMAGE.md. The stale firmware README line and `pin_map.h` comment are named on the page and handed to the firmware owner (not the body lane's files) |
| B7-02 | fixed | START-HERE opens with "The printed parts cannot be assembled as they are"; MOUNTING-FEATURES is in the reading order |
| B7-03 | fixed | CAD and drawings source bundled in `11-source/robot/` with a page on the order of work; tried from the zip alone: CAD check 32 PASS, 1 WARN, 0 FAIL; drawings check 157 passed. The round records the pages name are said to be in the repository, not the bundle |
| B7-04 | fixed | `.elf` without debug data; progress notes left out; the repository's folder prefix shortened in copied text (MASTER_SPEC line 5); `--check` scans every file for such paths (final bundle 0 hits; planted path: 1 failure). The zip is now the same bytes from two different chip build folders |
| B7-05 | fixed | "Simulation, not a real robot" on every frame of the desk-edge clip; same figures, same bytes on two makes; no other simulation output changed |
| B7-06 | accepted-with-reason | The edit is correct and left in place; being outside the lane's list, it is for the lead to accept or move to the records step |
| B7-07 | deferred | Replayed on the working tree at 17:09 UTC: 0 of 1,485 differ. Must be replayed on the final commit (command in the trial record, section 9) |
| B7-08 | fixed | The trial record now marks the fetch without login as not shown (no kept output); only the snapshot call is confirmed |
| B7-09 | answered | The lead's 0.5 mm stands; 0.3 mm proposed for the next drawings change |
| B7-10 | answered | The records engineer's line; listed for the records step with the new hashes |
| B7-11 | fixed | START-HERE now says 35 UNVERIFIED candidates and 7 NOT SEARCHED |
| B7-12 | answered | The bundle is to be made again after the records step; its `--check` catches any stale copied page |
| B7-13 | fixed | The old films moved into `film-final/old-2026-12-17/`, named in the listening sheet; film check 28 of 28 PASS |

Final bundle: 296 files, zip 7,327,323 bytes, identical on two makes, `--check` 0 failures. End checks: drawings 157,
simulation 52 + 2 xfailed, protocol 334, design 583/5/0 PASS; `check_docs.py` fails only on the records engineer's
STATUS line (drawings 156 against 157).
