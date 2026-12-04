# Spec changes proposed

Proposals for the spec and protocol owners. Numbered Q1 and up; a number is never reused or changed.
Each says what the firmware does now, so that the owners can accept it, change it, or reject it.
Nothing in `robot/design` or `robot/protocol` was edited. The firmware package names every proposal
where it is used (code comments and README "Open spec proposals").

## From the firmware fixes (2026-12-04, review findings P-01 to P-19 and S2)

### Q1. A loop that runs late on many ticks in a row is a fault (P-01)

- **Today the spec says:** fault INTERNAL when the loop overruns by more than two ticks (PROTOCOL.md 14.1).
  A loop that is late by 1 to 10 ms on every tick never faults.
- **The firmware now does:** rate limits, ramps and travel use the measured time between ticks, so a
  slow loop no longer slows every move. It also latches INTERNAL when 20 ticks in a row each come more
  than 5 ms after the one before. At a 6 ms loop that is 120 ms.
- **Asked of the owners:** accept a "persistently late" rule and choose the count (20 now) and the
  slack (0 ms now).
- **Firmware:** `kLateTickSlackMs`, `kLateTicksToFault` in `core/include/risha/controller.h`.
  Test: `fix_p01_late_ticks_latch_internal`.

### Q2. The sit counts as done only when the hips are measured there (P-02)

- **Today:** the reflex sit and POSTURE SIT turn MOTOR_ENABLE off 200 ms after the hips are *commanded*
  to the sit angle. A slow hip servo was switched off at -1.7 deg (verifier).
- **The firmware now does:** waits until both hips are *measured* within the pose tolerance. If they
  are not there 300 ms after the planned arrival, it raises SERVO_STALL for the lagging hip and keeps
  the hips powered until they arrive. With a hip servo at 5 deg/s the motors go off after 8,245 ms
  with the hips at -8.1 deg (sit is -10.1).
- **Asked:** accept the rule, and the 300 ms margin. Note that a slow hip now makes the brain-lost
  sit miss its 1,500 ms deadline; that is the honest outcome, and the fault says why.
- **Firmware:** `kSitArriveMarginMs`. Tests: `fix_p02_*`.

### Q3. Wheel speed plausibility (P-04)

- **Today:** nothing checks that the hub motors' reported speed matches the command. With the
  encoders stuck at 0, the travel cap never ends a run.
- **The firmware now does:** raises WHEEL_BUS when the measured speed of either wheel is more than
  50 mm/s from the speed commanded on the previous tick, for 200 ms. The travel cap counts the larger
  of measured and commanded travel.
- **Asked:** accept the rule and the two figures. They need the bench: real hub motors lag and slip,
  and a false WHEEL_BUS stops the robot.
- **Firmware:** `kWheelMismatchMmS`, `kWheelMismatchMs`. Tests: `fix_p04_*`.

### Q4. A cliff sensor that repeats its last reading is a sensor fault (P-14)

- **Today:** R23 faults a cliff sensor only if it stops answering. One that answers with the same
  stale reading forever is trusted.
- **The firmware now does:** a sensor whose reading number has not changed for 20 ms (two sample
  periods) counts as not answering; R23 then raises CLIFF_SENSOR 50 ms later. Measured: 65 ms.
- **Asked:** accept, and add a reading counter (or a "fresh" bit) to the cliff sensor's driver
  contract.
- **Firmware:** `kCliffStaleMs`. Test: `fix_p14_cliff_sensor_stale_reading_faults`.

### Q5. Cliff back-off distance by pose (P-07, a revision C hook)

- **Today:** the cliff back-off reverses up to `cliff_backoff_mm` (20 mm) in every pose. Revision C
  has open questions about reversing near an edge in the tall pose.
- **The firmware now does:** keeps 20 mm in every pose by default, but takes a per-pose allowance
  (sit, stand, tall) from its build settings. 0 turns the back-off off in that pose. The allowance can
  never be above `cliff_backoff_mm`.
- **Asked:** put the per-pose allowance into `limits.json` (and SAFETY_LIMITS) for revision C.
- **Firmware:** `BuildConfig::backoff_mm`, `Controller::backoff_limit_mm()`.
  Test: `fix_p07_backoff_limit_by_posture`.

### Q6. Hips wait for the wheels before a posture change (P-13)

- **Today:** the protocol says a POSTURE takes the wheels over, but not whether the hips wait. TALL
  sent at 250 mm/s started the hips 5 ms later at 244 mm/s.
- **The firmware now does:** brakes (planned stop) and starts the hips only once the wheels are at
  rest. Measured: wheels at rest 225 ms, hips start 230 ms.
- **Asked:** write the rule into PROTOCOL.md 8.4.
- **Firmware:** `motion.cpp`, posture phase `kPhPower`. Test: `fix_p13_tall_while_driving_hips_wait_for_rest`.

### Q7. Knock reach tolerance (P-11)

- **Today:** `knock_reach_tolerance_mm` is 10 mm. The firmware now has a test that refuses KNOCK at
  11 mm and admits it at 10 mm, and the simulator now models the reach error.
- **Asked:** revision C should tighten the tolerance or the approach. The firmware did not change the
  figure, because it is a spec limit.
- **Firmware:** check C12. Test: `fix_p11_knock_refused_beyond_reach_tolerance`.

### Q8. A normally-closed stop-button sense contact (P-18)

- **Today:** the sense line has a pull-up and is low while the button is pressed. A broken sense wire
  reads as "released", so STOP_BUTTON never latches and power returns as soon as the button is
  released. (The button still cuts the rails in hardware while pressed.)
- **The firmware now has:** a build option `RISHA_STOP_SENSE_NC`. Off (default): today's wiring. On:
  a normally-closed contact, so a broken wire reads as pressed and STOP_BUTTON latches.
- **Asked:** change the contact to normally closed (or add a second sense line checked for
  agreement), and bench-test it. Then turn the option on.
- **Firmware:** `targets/rp2350/pin_map.h`, `rp2350_hal.cpp`, `targets/rp2350/CMakeLists.txt`.
  Not tested at run time (no hardware).

### Q9. A stale-sensor bit in SIM_INPUT (P-14)

- **Today:** SIM_INPUT cannot tell the host build "this cliff sensor answers but its reading does not
  change", so the protocol's scenarios cannot test Q4 over TCP. The firmware's own tests do it inside
  the simulator.
- **Asked:** add a per-sensor "stale" bit to SIM_INPUT in the next protocol version.

### Q10. Firmware update and secure boot (S2)

- **Today:** the spec names no way to update the spine's firmware and no image signing. The pico-sdk
  USB reset paths (1200-baud reset, vendor reset interface) were compiled in, so any process on the Pi
  that could open the port could reboot the spine into its bootloader and load an image with no
  limits.
- **The firmware now does:** compiles both reset paths out, and the chip build fails if they come
  back (`targets/rp2350/check_image.cmake`). Updating the spine now needs the BOOTSEL button.
- **Asked:** a firmware-update procedure, and whether the RP2350's signed boot should be used.
  Until then the reflash hazard is in SAFETY_CASE.md.

### Q11. A transmit queue that cannot drain is link loss (P-05)

- **Today:** the USB writes could block the control loop for up to 500 ms (pico-sdk default), past
  the 50 ms watchdog. The protocol has no rule for a brain that stops reading.
- **The firmware now does:** never blocks on a write. It writes whole frames only while the USB
  buffer has room, drops telemetry when it does not, and treats 100 ms with no room as link loss (R17,
  reflex sit).
- **Asked:** add the rule and the 100 ms figure to PROTOCOL.md 11.
- **Firmware:** `kTxBlockedLinkLossMs`, `core/include/risha/tx_pump.h`. Tests: `fix_p05_*`.

### Q12. Power-up grace for the hips and hub motors (P-08, P-12)

- **Today:** SPEC_ISSUES B-11 says "no grace" for silent core servos. That is true for the neck and
  head. The hip servos and hub motors still have 500 ms after MOTOR_ENABLE goes high before a silent
  one raises SERVO_BUS or WHEEL_BUS. This was undocumented and untested.
- **The firmware now:** documents it (SPEC_ISSUES B-16) and tests it: a hip silent from 300 ms after
  power-up gives SERVO_BUS 555 ms after MOTOR_ENABLE.
- **Asked:** accept the 500 ms figure or give another, and have the bench confirm the hips and hub
  motors answer within it.
- **Firmware:** `safety.cpp` R23 loop. Test: `fix_p08_r23_hub_silent_and_hip_grace`.

## From the brain and app fixes (2026-12-04, review findings B01 to B24 and S3 to S19)

The brain package names each of these where it is used, and its `SPEC_ISSUES.md` lists them under
"Open spec proposals (review 2026-12-04)". Nothing in `robot/design` or `robot/protocol` was edited.

### Q13. How long the robot keeps what it hears and does (B19, S6)

- **Today the spec says:** nothing about how long the journal, forgotten notes or the policy audit log are kept.
- **The brain now:** keeps journal files 365 days, keeps a forgotten note restorable for 30 days in
  `memory/.forgotten/`, keeps audit lines 90 days (and rotates the audit file at 1 MB, 3 files kept). Memory
  tool contents are written to the audit log only as their length. All files are mode 0600. The figures are
  `app_defaults.json` `journal_retention_days`, `forget_undo_days`, `audit_retention_days`.
- **Asked:** accept or change the three figures, and say whether the owner may change them from the local page.
- **Brain:** `app/memory.py` `tidy()`, `policy.py` `AuditLog.tidy()`. Tests: `test_b19_*`, `test_s6_*` in `tests/test_fix_review_app.py`.

### Q14. Does "slow" follow the speed cap while a move runs? (B24, SPEC_ISSUES R-B2)

- **Today:** slow pace is half the cap in force when the move starts: 125 mm/s with the floor confirmed.
  If the floor stops being confirmed during the move the spine cap drops to 200 mm/s and slow stays at
  125 mm/s, 25 mm/s above half the new cap (100 mm/s). The spine cap still holds.
- **The brain now:** unchanged. Changing it means re-sending the move mid-way, which is a design choice.
- **Asked:** either "slow is recomputed on every cap change" (the brain re-issues the move at the new half
  cap) or "slow is fixed at the start; the spine cap is the limit". The brain follows whichever is chosen.
- **Brain:** `tools/toolbox.py` `_pace_speed`; SPEC_ISSUES R-B2.

### Q15. The developer switch and the API key (S12)

- **Today:** with the developer switch on and the owner unlocked, Claude Code's own tools (Bash, Write, Edit)
  run in the same process user whose environment holds the product API key.
- **The brain now:** every developer tool call is asked aloud first (rule developer_confirm; the question
  names the command), and any call that names the key file, a key variable or prints the environment is
  refused (rule secret). This narrows the risk; it does not remove it, because an approved command can still
  read the process environment indirectly.
- **Asked:** pick one: run developer tools as a separate Unix user without the key; give the child a
  short-lived gateway token instead of the raw key; or drop the developer switch from product mode (owner
  mode already gives the owner a full Claude Code under their own key).
- **Brain:** `policy.py` `_decide_outside`, `_secret_touch`; `policy_defaults.json` `developer_confirm`, `secret_markers`.

### Q16. The knock pose and the revision B head pitch range (depends on the H2 body finding)

- **Today:** the body review found the revision B head pitch H2 collision-free only from -20 to +22.5 deg
  (revision C fixes the part; not re-reported here). The spec knock pose holds H2 at 32 deg, and the
  spine runs the knock profile itself.
- **The brain now:** keeps every head move it makes (look, express, clips, reflexes, installed skills)
  inside -20 to +22.5 deg while the spec revision is B, and refuses clips that leave the envelope. The knock
  is not covered: the brain cannot change the spine's knock profile.
- **Asked:** until revision C hardware exists, either disable `knock` on revision B robots or move the knock
  pose H2 inside 22.5 deg in `safety_limits.knock`.
- **Brain:** `body/body.py` `head_pitch_safe_range`, `H2_SAFE`; `tool_defaults.json` `head_pitch_rev_b`; SPEC_ISSUES R-C1.

### Q17. The per-connector table and who edits it (B06)

- **Today the spec says:** `brain.policy_defaults.sensitive_tools` asks for a per-connector table first,
  but gives no table, no default for an unknown tool and no place where the owner edits it.
- **The brain now:** an exact-name table (`policy_defaults.json` `connectors`, overlaid by
  `<state dir>/connectors.json`): allow, confirm or never per tool. An outside tool not in the table is
  asked (confirm_unknown) for the owner and refused for a guest; an unknown Claude Code built-in is refused.
  Words (camelCase split, several languages) are kept only as a fallback.
- **Asked:** accept "unknown means ask", and specify where the owner edits the table (the local page,
  `setupd`, not built) and whether a guest may ever use an outside tool.
- **Brain:** `policy.py` `connector_decision`, `_decide_outside`.

### Q18. Owner mode needs `bodyd`, and its camera rule (B12, S18)

- **Today the spec says:** only the `body` user opens the spine's serial port (`brain.unix_users`), and a
  remote session is disclosed (violet light, announcement) with the camera off unless the owner enables it.
- **The brain now:** the owner-mode body server accepts only a `tcp://` controller (or `--virtual`), so it
  never opens the serial port. Every owner-mode session is treated as a remote session: it is announced,
  the light turns violet, and `see` is refused. `--local-console` (owner at the robot) skips this. So on a
  real robot owner mode has no body until `bodyd` exists, and no camera at all.
- **Asked:** schedule `bodyd` (the TCP or Unix-socket server owned by `body`) before owner mode ships, and say
  how the owner enables the camera for a remote session (spec: "unless the owner enables it", no mechanism).
- **Brain:** `mcp_stdio.py`, `owner_mode/.mcp.json`, `owner_mode/OWNER_MODE.md`.

## From the persona fixes (2026-12-04, review findings I-3, I-8, I-9, I-13 and S21)

### Q19. The "working" expression looks down past the revision B head pitch range (depends on the H2 body finding)

- **Today:** the body review found H2 collision-free only from -20 to +22.5 deg on the revision B head
  (revision C fixes the part; not re-reported here). `persona/expressions.json` state `working` (spec state
  "Working (background task)") holds the head down at H2 -25 and -28 deg in 12 of its frames (frames 0 to 10
  and 13). Both values are inside the soft range and the 8.12 envelope, so the spine accepts them.
- **The persona package now:** does not change the character. `validate_expressions.py` prints one warning per
  such frame naming "open spec proposal Q19" (12 warnings today); `check_skills.py` does the same for clips
  (none today). The brain clamps every head move to -20..+22.5 deg while the spec is at revision B (Q16, B14),
  so on a revision B robot `working` plays with the head at -20 deg, flatter than designed.
- **Options:** (a) keep -25/-28 and accept the clamp until revision C hardware; (b) redesign `working` to
  look down at -20 deg for revision B (a visible change of the character); (c) add a revision B variant.
- **Recommended:** (a). Revision C restores the range; until then the clamp is safe and the warning says
  where the expression differs. Spec: state in `expression` that head pitch targets follow the collision-free
  range of the head revision in use.

### Q20. The spec's privacy sentence overclaims what stays on the robot (S21)

- **Today the spec says:** "Audio is deleted after transcription; camera frames are dropped from history after
  each turn" (spec privacy principles). True of the robot's own copy in product mode only. Each turn sends the
  conversation, a memory excerpt and any photo to the model API; the nightly memory tidy-up sends the memory
  files; cloud speech (an option of `voiced`) sends audio to a speech provider; owner mode keeps photos in the
  Claude Code session history.
- **The persona package now:** `persona/PRIVACY.md` lists every flow and its retention. The prompt's answer to
  "Are you recording me?", `CHARACTER.md`, `owner_mode.md`, `memory/README.md`, the judge's product facts and
  the brain's `see` tool text (now by mode) say only what is true; a test forbids the old phrases.
- **Asked:** replace the sentence with: "The robot keeps no audio after transcription and, in product mode,
  drops photos from its history after each turn. Words, photos and a memory excerpt are sent to the model API,
  and audio to the speech provider when cloud speech is on, under those services' retention terms." Decide
  whether the local page shows this list to the owner at set-up.

## From the integration and cross-package fixes (2026-12-04, review findings P-03, P-09, P-10, I-1, I-5, I-12, B07, B25, S4, S5, S8, S11, S15, S16, S20)

The integration package names each of these where it is checked: `integration/tools/cross_check.py` prints a
WARN line naming the proposal on every `run_all.sh`, and `integration/tools/brain_lost.py --turn` names Q21.
Nothing in `robot/design` or `robot/protocol` was edited.

### Q21. The brain-lost budget ignores turning and tick rounding (P-03, I-12)

- **Today the spec says:** `sit_budget_ms` = brake 125 + hips 958 + motors off 200 = 1,283 ms, "worst case",
  for straight driving at 250 mm/s in the tall pose (PROTOCOL.md 11.1). The 1,500 ms deadline runs from the
  last heartbeat (SPEC_ISSUES SI-B1), so the nominal figure is 100 + 1,283 = 1,383 ms.
- **Evidence:** firmware review: driving an arc at 250 mm/s and 65 deg/s puts the outer wheel at 331 mm/s; the
  sit then takes 1,440 ms from the last heartbeat (3 repeats identical) against 1,395 ms straight. Whole stack,
  this run: see `integration/VERIFICATION.md` (straight and turning, 20 runs each). Straight runs already exceed
  the stated 1,283 ms by a few ms because each phase ends on a 5 ms tick (I-12).
- **Options:** (a) budget = brake time from the outer rim speed (v + yaw x half track) + hips + motors off + one
  tick per phase, and keep today's caps (margin about 50 ms); (b) cap speed plus rim speed in the tall pose so the
  outer wheel never exceeds 250 mm/s; (c) start the hips while the wheels brake.
- **Recommended:** (a) now, written as "nominal" with the tick allowance, and (c) for revision C, where reversing
  in the tall pose changes the brake phase anyway. Re-measure after revision C.

### Q22. The limits checksum covers only part of what the spine acts on (P-09)

- **Today:** `limits_crc32` covers JOINT_LIMITS (partly), MOTION_LIMITS and SAFETY_LIMITS: 308 bytes. Computed in
  this run (`cross_check.py`): motion 32/32 and safety 63/63 figures change the checksum; reflex 0/12, link 0/16,
  poses 0/37 (hip sit/stand/tall, body pitch, spine poses) and bodies 0/9 (wheel radius, track) do not.
- **Evidence:** a host build made from a limits.json with the tall body pitch set to 0 answered HELLO with the same
  checksum 0xCC2DDD83 and `limits_ok` True. The firmware simulator computes the IMU pitch from the controller's own
  body-pitch constants, so its tests cannot see such a change either; the chip's mm/s-to-rpm conversion (wheel
  radius) has no test.
- **Integration now:** compares every figure the C++ build carries outside the checksum with limits.json
  (`cross_check.py limits_outside_crc`, FAIL on any difference). This protects the host build only, not a robot.
- **Asked:** protocol 2.1: a second checksum (or an extended one) over every figure the spine acts on, with a
  read-back message; firmware: model the plant pitch from geometry in `sim_hal`, and a test of the rpm conversion.

### Q23. H2 envelope and the spine's own poses for revision C (P-10, I-1; the knock part is Q16)

- **Today:** limits.json allows H2 -28 to +33 deg (`env_h2_min_cdeg`, `env_h2_max_base_cdeg`); the spine-owned
  poses use H2 -28 (preen left and right), +32 (knock) and -20 (tuck, on the edge). The body review found the
  revision B head collision-free only from -20 to +22.5 deg. The firmware's build-time `spec_checks` compares only
  the N1/N2 envelope figures.
- **Integration now:** `cross_check.py head_pitch` warns by name (Q16, Q23) on every run, fails if the brain's
  copy of the range, the brain's expressions or a shipped clip leaves -20..+22.5 deg, and the paid `look_outside`
  scenario now fails if the head pitch leaves -20..+22.5 deg (it used to pass at 27 deg).
- **Options:** (a) narrow the envelope to -20..+22.5 deg in revision C and re-pose preen and knock inside it;
  (b) keep the envelope but re-check preen (with H1 at 120 deg) in CAD, since the -20 limit may not apply with the
  head turned that far.
- **Recommended:** (a) for the envelope and knock; (b) for preen. Add the H2 figures to `spec_checks`; the pinned
  checksum in two firmware tests will change.

### Q24. What the differential test cannot see over the link (I-5, B25)

- **Today:** SIM_INPUT has no way to hold a servo at its cap (R4 stall), no message reports the torque cap in force
  (S23 knock N1 cap) and nothing reads back the light state. Mutants that break these pass the differential test;
  only the firmware's ctest catches them on the C++ side, and the brain's virtual controller is not checked at all.
- **Integration now:** checks per side the telemetry periods (S16), every joint's speed cap (R2) and the final
  joint positions; a SENSORS stream at 5 Hz is now caught.
- **Asked (protocol 2.1, host build only):** a SIM_INPUT bit per joint "stalled" (position frozen, load 100 %),
  a SIM_STATUS or LOG line with the torque cap per joint, and the LIGHTS state in STATUS. Then add scenarios.

### Q25. Guests and house controls: security devices are owner-only (B07, S4)

- **Today the spec says:** guests get "house controls". The brain allows a guest every tool of `mcp__home__*`,
  `mcp__homeassistant__*`, `mcp__home_assistant__*`, before any confirmation. Checked this run: a guest may call
  unlock_front_door, alarm_disarm, open_garage, unlock_door, call_service and others with no question. A guest is
  anyone in the room, a child or a television.
- **Options:** (a) list guest house controls by Home Assistant domain: light, scene, media_player, climate;
  everything else (lock, alarm_control_panel, cover with device class garage, camera, notify, automation, generic
  call_service) owner-only and confirmed; (b) keep today's rule and say so in the spec.
- **Recommended:** (a), enforced by domain or service, not by server name; run the confirmation check for guests
  too. Brain: `policy_defaults.json` `guest_patterns`, `policy.py` guest branch.

### Q26. Who may answer a confirmation (S5)

- **Today:** the brain's question now names the recipient and the first words (review B09). Any voice in the room
  can still answer it, because the spec forbids voice identification. The persona skill agent-concierge says "a
  guest's yes does not count", which no code can enforce. The same mechanism approves the costly deep model.
- **Options:** (a) require a crown touch (physical) or the paired phone for sends, deletes, shares and the deep
  model; (b) state in the spec that anyone present can approve, and correct the skill text.
- **Recommended:** (a) for sends, deletes and money-adjacent actions; (b)'s wording until (a) is built. Persona:
  correct `skills/agent-concierge/SKILL.md` line 15.

### Q27. The local page (setupd) needs authentication (S8)

- **Today:** risha.local can unlock the owner, take the API key, add MCP servers and skills, read and edit memory
  and switch mode; the spec states no pairing, login, TLS, CSRF or rate limit. Anyone on the home Wi-Fi could
  unlock the owner.
- **Recommended:** pair the phone once (QR code on the eye plus a crown touch); a session bound to that pairing;
  HTTPS with a per-device key; Origin and Host checks; unlocking needs the paired phone; lockout after repeated
  failures. Nothing in the mind packages implements setupd yet.

### Q28. Secrets on a removable card (S11)

- **Today:** the API key, the owner's Claude login, memory, the audit log and the Wi-Fi password are plain files
  on the microSD card; the spec has no encryption, wipe or lost-robot procedure.
- **Recommended:** encrypt the data partition with a device-bound key; a lost-robot procedure in the owner guide
  (revoke the API key, sign out Claude sessions, change the Wi-Fi password); a factory reset that wipes secrets.

### Q29. The eye boards carry radios (S15)

- **Today:** "Two ESP32-S3 on the eye boards (radios off)" against the compliance claim "one pre-certified radio,
  no Bluetooth". "Off" is firmware, and the Pi can reflash the eye boards over USB.
- **Recommended:** a part with no radio (or remove the antenna and lock the eye-board flash), and correct the
  compliance text.

### Q30. The stern USB-C service port has no stated data path (S16)

- **Recommended:** state where the data lines go; device mode only, disabled until the owner turns on service
  mode; never the spine's bootloader.

### Q31. Which memory calls a guest may make (S20)

- **Today:** the brain refuses every `mcp__memory__*` call for a guest. The persona's memory README promised guest
  "forget me" and a `notes.md` the brain does not keep (the README is corrected in this fix); house-messenger
  notes from household members who are not the unlocked owner are therefore not kept.
- **Options:** (a) allow a guest `remember`/`recall`/`forget` only in the section under the name they gave, and a
  note for another named person; (b) keep guests out of memory and drop "forget me" and guest notes from the
  persona.
- **Recommended:** (a), with "names are not checked" said to the sender; delivery stays to whoever says the name.
