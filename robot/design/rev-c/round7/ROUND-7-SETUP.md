# Round 7: the SETUP lane (the set-up program)

The set-up program ("setupd") is the small web page on the robot that a phone opens to pair with the robot, unlock
the owner's powers for 5 minutes, and later change settings. Its design is `DESIGN-SETUP.md` in this folder (with the
two design checks in `CHECK-SETUP-7.md` and the response to them). This file records what was built, stage by stage.

## Stage S1, part A

Dates: built 2026-12-19, final checks and this record 2026-12-22.

### In short

- The core of the set-up program now exists as its own package, `brain/risha_setup`, with **208 new tests** in
  `brain/tests/setup`. All 208 pass, and the whole brain suite passes with them: **2604 passed, 0 failed** (848 s,
  run at low priority on 2026-12-22, while the MIND lane was also editing the brain; no speed test missed this time).
- Nothing about the robot's body, its limits, its speeds or the safety controller changed. Nothing under
  `brain/risha_brain` was edited (that is another lane's area in this part). No spec file was edited.
- Cost: USD 0 (no paid model calls; everything runs on this computer with fakes in place of the robot).
- What it means: a phone can be paired, unlocked and refused exactly as the design says, and this is proved by
  tests, by 50 deliberately planted faults that the tests all catch, and by a real browser. It does not yet talk to
  the real brain: the brain's side of the link is part B.

### What was built

One package, `brain/risha_setup` (about 20 files), and its tests:

| Part | Where | What it does |
|---|---|---|
| Certificate and HTTPS server | `certs.py`, `server.py`, `app.py` | Makes the robot's own certificate once (P-256, 20 years), shows its fingerprint on the right eye; TLS 1.2 or newer only; the plain port only answers a fixed redirect |
| Declared route table | `routes.py` | One table `ROUTES`; a test proves the web router has exactly these routes and no others |
| Session store | `phones.py` | Up to 4 phones; each phone's credential is 32 random bytes, only its hash is kept; a credential unused for 90 days lapses for good |
| Pairing | `core.py` | Crown hold of 3.0 s (2.9 s does nothing) opens a 6-digit code on the left eye for 120 s; single use; 5 wrong codes stop pairing for 15 minutes, also across a restart; a fifth phone is refused; two devices racing for one code: the second one blocks the approval |
| Unlock | `core.py` | The owner's unlock lasts 5 minutes and belongs to the one phone that made it; every state-changing route except a short named list needs it |
| Request checks | `checks.py` | Every state-changing request needs the cookie, the token, the right Origin, the right Host and a JSON body; bodies over 64 KiB refused while still arriving |
| Unpaired view, pages | `views.py`, `i18n/en.json`, `i18n/ar.json`, `static/` | Every S1 screen in English and Arabic (right to left); no outside resource in any page |
| Audit log | `audit.py` | Every pairing step and refusal written down; never the code, the credential or the cookie |
| Atomic store, clock | `store.py`, `clock.py` | Every file written whole or not at all, with a previous copy; one injectable clock, so tests can move time and set it back |
| Ports with fakes | `ports.py`, `fakes.py` | Everything that needs the robot sits behind a named port (table below); tests use fakes |
| Client side of the link to the brain | `link.py`, `linkproto.py` | Speaks the design's verbs to the brain over a local socket; `linkproto.py` holds the verbs and message shapes in one module so the brain's side (part B) imports the same one |

Two names differ from the design's file list (section 2.2): the pairing state machine and the unlock live together in
`core.py` instead of `pairing.py` and `unlock.py`, and the in-process test driver is `tests/setup/setup_rig.py`
instead of `asgi.py`. The behaviour is the design's.

### The ports that "need the robot"

Each robot version raises a clear "needs the robot" error on this computer; the tests use a fake of each.

| Port | What it stands for on the robot |
|---|---|
| EyesPort | The two eye boards, reached only through the brain: the set-up ring and frame, the code on the LEFT eye, the fingerprint on the RIGHT eye |
| CrownPort | The touch electrode on the head; the brain reports a hold with its length and start time |
| NetworkPort | The robot's own network: its addresses, the set-up access point, scanning and joining Wi-Fi |
| MdnsPort | Publishing the name `risha.local` on the home network, never renaming itself |
| FactoryData | The factory card: the access point's password and the robot's printed name |
| UnitControl | Starting and stopping the robot's two operating modes (system services) |
| SshPort | Remote login for the owner (written, not installed) |
| ResetPort | Factory reset: erase the encrypted partition's keys and start afresh |
| FileOwner | The real Linux users (setup, risha, mcp) that own the files |
| HouseServerPort | The house server on the home network (stage S2) |
| McpProbePort | The owner's network tool servers (stages S2 and S3) |

### Checks and their results

| Check | Result | Evidence |
|---|---|---|
| New tests alone | 208 passed | lane log of 2026-12-22 01:14; 208 collected again at the end |
| Whole brain suite, low priority | 2604 passed, 0 failed, 848 s | run of 2026-12-22, 01:19 to 01:33 UTC |
| Request-check table | every state-changing route refused without each of cookie, token, right Origin, right Host, JSON body | `test_setup_requests.py` |
| Pairing with a fake clock | 2.9 s / 3.0 s holds, single use, 120 s, 5 wrong codes and 15 minutes across a restart, fifth phone, two-device race | `test_setup_pairing.py` (40 tests) |
| Power cut | the store cut at each of 95 write points and restarted: never a half-paired phone, never a credential without its audit line | `test_setup_powercut.py` |
| Clock set back or jumped forward | never keeps a credential alive, never lapses one early | `test_setup_clock.py` |
| Planted faults | 50 planted, 50 caught, each in a throw-away copy; the 41 catching tests all pass on an unplanted copy | `tests/setup/run_planted_faults.py`, run 2026-12-22 |
| Real browser (installed Chromium through Playwright) | 10 of 10 checks pass: the certificate is refused until its fingerprint is accepted; cookie HttpOnly, Secure, SameSite Strict, 90 days; a page from another origin cannot read or change anything; the Arabic page is right to left and asks no other host | `tests/setup/e2e/pair.mjs`, run 2026-12-22 |
| No secret in any log line | every audit and log line the tests produce scanned for the code, the credential and the cookie: none found | `test_setup_audit.py::test_no_secret_in_any_file_or_log` |
| Scan of every added line | 47 files, 7488 lines: no model name, no person's name, no email address, no key or token, no home or session folder path, no outside web address | lane scan of 2026-12-22 |

The browser check needs a short scratch folder (`E2E_TMP`): a local socket's path may be at most 108 characters.
Chromium is started without the computer's proxy settings so it talks straight to the local test server.

### Libraries

Only the standard library and libraries the robot's lock already names (`brain/requirements-robot.lock`). Nothing was
installed. The versions on this test computer differ from the lock in four of five cases; the tests ran on these:

| Library | On this computer | Pinned in the lock |
|---|---|---|
| starlette | 1.7.0 | 1.10.0 |
| uvicorn | 0.54.0 | 0.55.0 |
| cryptography | 50.0.1 | 51.0.1 |
| h11 | 0.16.0 | 0.16.0 |
| anyio | 4.15.1 | 4.16.0 |

Accepted with this reason: the robot installs the locked versions; the run on the robot (or on a computer with the
lock installed) must repeat these tests once. `test_setup_dependencies.py` prints the difference on every run.

### Real faults the tests found while building (all fixed in this part)

1. A request cancelled while its body was arriving leaked an "in flight" place, so a flood could fill up a phone's
   slots (`checks.py`). Found by `test_session_slots_kept_under_a_flood`.
2. The browser run found that reloading the page right after typing the code did not confirm the new phone, so a
   phone paired in a browser would have been dropped after 60 s (`checks.py`). New test:
   `test_pending_entry_becomes_real_when_the_page_reloads`.
3. The first planted-fault run missed 3 of 50 plants; two tests were made stricter and one plant that duplicated
   another was replaced. All 50 are now caught.

### Left for part B (the brain's side)

- The brain's side of the link (`risha_brain`, once the MIND lane's work is committed): the socket server in the
  brain, the peer check, the verbs calling the brain's functions, the brain's own re-check of a fresh unlock, the
  question id and the holder; the reload of the owner table; the eyes and crown changes in the brain.
- The design's tests that live on that side (23 names): all of `test_setup_link_mind.py`,
  `test_setup_reload.py` and `test_setup_frozen_door.py`, and the brain halves of `test_setup_eyes.py` and
  `test_setup_question_binding.py` (for example `test_show_tool_refused_while_the_ring_is_up`,
  `test_hold_started_before_the_question_is_no_answer`, `test_page_lock_cancels_a_background_task`).
- The planted faults that live there (about 10): the brain's question-id, holder and freshness re-checks turned off,
  reload merging, a refused file partly applied, `show` during the ring, a hold forwarded while a question is
  pending, a hold started before the question or under the ring answering it, a holder change leaving the question
  pending.
- The unit files and permission rules in `brain/deploy/` (decision 8) and `brain/docs/RUN_ON_ROBOT.md`.
- Stages S2 (the house step and the connector table) and S3 (the rest) are not started.

## Stage S1, part A: fix round 1

Written 2026-12-22 by the SETUP lane, after the security review of the core ("Review of stage S1, part A" in
`CHECK-SETUP-7.md`: ready after fixes; 1 major, 7 minor, 4 nits; 9 of 20 planted faults not caught). Every finding was
first checked on the code as the review found it: the new tests were run against a copy of that code, where 69 of
the 97 new tests failed (each finding has at least one failing test; the 28 that passed there are boundary cases that
already held and the 9 tests for the missed plants, which are proved by the planted-fault run instead). Then the code
was fixed; nothing under `brain/risha_brain` was touched, and nothing about limits, speeds, the drive or the safety
controller.

### What changed, finding by finding

| Finding | State | What was done | Test that fails without it |
|---|---|---|---|
| S1A-01 (major) an unpaired device erases the pairing record | fixed | The pairing record has its own file (`setup/audit_pairing.jsonl`, rotated only at 16 MB, 3 copies kept); refused requests and the other kinds an unpaired device can repeat are written at most 3 times per address and kind per minute (16 addresses a minute), the rest counted in one summary line per address and kind; attempt lines stop past 4 MB (counted); the activity answer keeps 200 places for the pairing record, and can filter (`group`, `kind`) and page back (`before`); the page shows 50 pairing lines beside 50 others | `test_s1a01_a_flood_of_refusals_never_erases_or_hides_a_pairing_line` (50,000 refused requests from 2,000 addresses, 3,000 codes with no live code, 3,000 refused starts: every pairing line is still in the files and on the page; every refusal is accounted for; the audit files stay under 2 MB) and two more |
| S1A-02 a non-ASCII digit in the Host port: HTTP 500 | fixed | Port and Content-Length must be ASCII digits; any unexpected error inside the checks becomes a 400 with its audit line and the security headers | `test_s1a02_*` ("²", "١", "٣", "+1" and others, on the HTTPS app and the port-80 redirect) |
| S1A-03 a presence action survives a change of holder | fixed | A holder change drops another phone's waiting action; the hold runs it only while that phone is still FRESH | `test_s1a03_*` (the reviewer's A43b, and the 305 s case) |
| S1A-04 any phone ends the holder's unlock | fixed (refuse) | `POST /api/lock` from a phone that is not the holder: 409 and a `lock_refused` line; the `lock` line names who locked | `test_s1a04_only_the_holder_ends_its_unlock_and_the_line_says_who` |
| S1A-05 a new phone takes the look of a paired name | fixed | Names are trimmed and their spaces collapsed before storing; compared on NFKC and case folding; invisible (default-ignorable) characters, the braille blank and a leading combining mark are refused | `test_s1a05_*` (17 names, among them "Owner ", "Owner"+NBSP, "Owner"+U+3164, U+3164 alone, one combining mark, full-width "Ｏｗｎｅｒ") |
| S1A-06 the answer time tells a live code | fixed | Every answer to a code leaves no sooner than 250 ms after it was taken; the rest (a card slower than 250 ms) is written into design 1.7 | `test_s1a06_the_answer_time_does_not_tell_a_live_code` (wrong-code write made 60 ms slow) |
| S1A-07 "never paired" read from missing files | fixed | After the first pairing setupd writes an empty revoked list and a `setup/paired_once` marker; with it, a missing or empty store is DAMAGED; a missing revoked list is "lost", so `.prev` is never used without it | `test_s1a07_*` (A75b, A75, A34b, and the cut between store and marker) |
| S1A-08 link events acted on without checking | fixed | Every event is checked against `linkproto.EVENT_SPECS` (keys, types, finite numbers); a crown hold must be 0 to 600 s and have started within the last 10 minutes (and no more than 5 s ahead) | `test_s1a08_*` (NaN, infinity, out of range, bare `{"ev":"asked"}`, 9 wrong shapes) |
| S1A-09 two approved later phones with 3 paired: 500 | answered and fixed | No code is shown and `/api/pair/finish` is refused `409 full` (audited) while paired plus waiting phones reach 4; a waiting phone past 4 is dropped with a line | `test_s1a09_*` |
| S1A-10 a second setupd on the same data root | answered and fixed | An exclusive `flock` on `setup/lock`; a second one does not start and touches nothing | `test_s1a10_a_second_setupd_on_the_same_data_root_does_not_start` |
| S1A-11 appends follow links; a 0666 store is used | answered and fixed | Appends open with O_NOFOLLOW and write only to a regular file; at start every entry of `setup/` is looked at: a link or a file of another owner makes the store DAMAGED, a wrong mode is put back (audited) | `test_s1a11_*` |
| S1A-12 small differences | answered and fixed | HEAD on static files; Origin with userinfo or two trailing dots refused; `[192.168.1.50]` refused; a brain that stops answering is "down" (a timeout closes the link; a status ping every 15 s); setupd checks with SO_PEERCRED who serves the socket; `clock.json` and phone entries with Infinity or NaN are unreadable; `--fake` refuses the product data root and a non-loopback address, and a static test checks no unit file passes it | `test_s1a12_*` |
| The 9 planted faults not caught | done | One test each, as the review proposed (token with its last character changed; spy on the credential compare; a revoked live hash; confirm at 60.5 s and an attempt at 600.5 s with no tick; the unknown-path line; the folder sync after the rename; nesting 9; a link planted at the temp name) | `test_plant_*` |

### Changes to the builder's tests (none weakened)

- `test_setup_requests.py::test_every_state_changing_route_refuses_each_missing_check` counted one `request_refused`
  line per refusal. S1A-01 asks for refusals past a few a minute to be counted, not written one by one, so the test now
  counts the full lines plus the counts in the summary lines; it still requires every one of its refusals (152) to be
  recorded.
- `setup_rig.py`: a modelled restart lets go of the old process's data-root lock (S1A-10), as the end of a process
  does.
- `planted_faults.py`: four plant texts follow the code they plant into (the checks were moved into one function, one
  indent less; the store-damage and name rules were rewritten); the plant "RecursionError answered 500" now names a
  stricter test (`test_s1a02_a_body_nested_30000_deep_is_refused_by_the_body_check_itself`), because the new catch-all
  answers 400 even with that plant, and the old test checked only the 400. 34 plants were added: the 9 the review
  found missed, and 25, at least one per fix.

### Results (all on this computer, 2026-12-22)

| What | Result |
|---|---|
| New tests (`tests/setup/test_setup_review1.py`) on the code as the review found it | 69 of 97 failed (each finding has at least one failing test) |
| `tests/setup` after the fixes | 305 passed, 0 failed (208 earlier + 97 new) in 313 s (151 s before: every answer to a code now waits 250 ms) |
| Planted faults (`run_planted_faults.py`, each alone in its own copy) | 84 plants (50 earlier, 9 the review found missed, 25 for the fixes): 84 caught, 0 baseline failures |
| Over the wire (real setupd with `--fake`, TLS on loopback; the reviewer's attack) | 15,000 refused requests in 5.6 s: the pairing lines were 3 before and 3 after, on the page and in the files (the other 2 codes counted in a summary line; the 15,001 refusals counted too); the two audit files 832 and 973 bytes; Host `risha.local:²` answered 421 on HTTPS and 308 on port 80, no traceback |
| Browser check (Chromium through Playwright, `tests/setup/e2e/pair.mjs`) | 10 of 10 checks passed |
| Whole brain suite on the working tree | 2701 passed, 0 failed in 951 s; no speed test missed |

### What this means for the robot

A device on the home network that is not paired can no longer wipe or hide the record of who tried to pair: 15,000
refused requests over the wire took 5.6 s and left every pairing line in the file and on the owner's page, with one
summary line counting them. The other fixes close smaller gaps the reviewer showed (a crash on an odd header, an action
that outlived its owner's unlock, look-alike phone names, a timing hint, the record of a first pairing, unchecked
messages from the brain). Answers to a typed code now take a quarter of a second; nobody will notice. Nothing about
the body, limits, speeds or the safety controller changed. Cost: USD 0.

### Left open

- Part B (the brain's side of the link) must send events in the shapes `linkproto.EVENT_SPECS` now requires, and
  serve the socket as the user `risha` (setupd checks it with SO_PEERCRED: needs the robot to prove across two real
  users).
- A paired phone (not an unpaired device) that sends tens of thousands of unlock requests could, after about a day and a half,
  start the 16 MB rotation of the pairing record; written in design 2.12.
- The answer floor of 250 ms hides the write of a wrong code only when the SD card writes faster than that (design
  1.7; needs the robot to measure).

## Stage S1, part A: fix round 2

Written 2026-12-22 by the SETUP lane, after re-check 1 of the core ("Re-check 1 of stage S1, part A" in
`CHECK-SETUP-7.md`: 1 major, 5 minor, 5 nits). Every finding was first repeated on a copy of the code as the
re-checker found it, with the re-checker's own scripts, and each one showed. Nothing under `brain/risha_brain` was
touched, and nothing about limits, speeds, the drive or the safety controller.

### What changed, finding by finding

| Finding | State | What was done | Test that fails without it |
|---|---|---|---|
| S1A-R101 (major) attempts push the evidence off the owner's page | fixed at its root | Repeated here on the old code: gone in 9 s, 96 requests, 16 addresses. The lines that matter (wrong codes, lockouts, two devices on one code, phones, unlocks) and the lines an unpaired device can repeat no longer share places: each has its own 200 places in the answer, its own list on the page and its own "Older" button, and beside them the newest 50 of every kind. An unpaired device cannot write a line of the first sort without a live code, which needs the crown | `test_s1ar101_*` (30 minutes from 16 addresses, read in the answer and in what the page's own script draws; every route tried in four states: no line that matters is written), E2E-07 in the browser |
| S1A-R102 the "second device" line hidden in a count | fixed | That line is always written in full with its address, once per device and at most 5 for one code; repeats are a new kind, `pair_used_code`, which is counted. Junk requests no longer use up the pairing file's places. The count line of refused requests names the first path of each check | `test_s1ar102_*` |
| S1A-R103 past 4 MB no address; old lines stay | fixed | Past the cap the first line of each address and kind in an hour is still written (16 addresses an hour); "attempt ended" lines carry the address; lines past their 30 days go daily, not only at a start | `test_s1ar103_*` |
| S1A-R104 three limits without a test | fixed | The record is filled past its real 4 MB and for a day more: no rotation, the first line kept. The page's script is run in a test, with no browser needed (it is skipped where Node is missing) | `test_s1ar104_*`, `test_s1ar101_*`; 3 plants |
| S1A-R105 names that look like a paired one | fixed; the rest a written limit | Cyrillic and Greek letters drawn like Latin ones count as the same letter; mixed alphabets, unassigned and more invisible characters are refused. Accents, "rn" beside "m" and rare letters are written into design 1.7: the owner approves by the tag, not by the name | `test_s1ar105_*` (15 names refused, 8 honest ones still taken) |
| S1A-R106 (nit) the brain's status answer not checked | fixed | Question, name and battery are checked for their shape; a wrong one is dropped and audited | `test_s1ar106_*` |
| S1A-R107 (nit) a wrong code's write can be timed | accepted with reason (design 1.7) | The probe is itself a counted wrong code, and 5 end pairing. Hiding it would need a write for every code sent with no code live, and any device in the house could then wear out the SD card | none: nothing was changed |
| S1A-R108 (nit) slow code requests keep new phones out | fixed | One code in progress per attempt; its 250 ms wait holds no slot | `test_s1ar108_*` |
| S1A-R109 one silent device locks everyone out, the owner too | fixed; the rest a written limit | A gate in front of the server (`gate.py`): 12 connections per address, silent ones closed after 10 s, and when all 128 places are taken one unpaired connection makes room for the newcomer. The server's own log is limited too. Many devices together can still slow the page (design 1.7) | `test_s1ar109_*`, E2E-07 |
| S1A-R110 (nit) a pipe in place of a file hangs the start | fixed | Files are read without waiting and without following links; at start a bad entry is set aside under the name `.bad`, and the store is DAMAGED, at every start until a factory reset | `test_s1ar110_*` (12 file names, 3 kinds of bad entry) |
| S1A-R111 (nit) paging skips lines; a bad time ignored | fixed | Each line has an id to page from; a query not understood is answered 400 | `test_s1ar111_*` |

### Changes to earlier tests (none weakened)

- `test_setup_review1.py::test_s1a01_the_pairing_record_is_its_own_file_and_attempt_lines_are_capped` expected 0 full
  lines and a count of 50 past the cap. S1A-R103 asks for the addresses to be kept, so it now expects exactly 3 full
  lines, one for each of the 3 addresses, and a count of 47: the same 50, none lost.
- `planted_faults.py`: one plant text follows its line in the code; 26 plants were added.
- `e2e/pair.mjs`: two checks added (E2E-07a and b).

### New texts for the native Arabic review

`act_kept`, `act_brain`, `act_attempts`, `act_general`, `older`, `name_refused` in `brain/risha_setup/i18n/ar.json`.

### Results (all on this computer, 2026-12-22)

| What | Result |
|---|---|
| New tests (`tests/setup/test_setup_review2.py`) on the old code | 87 of 97 failed. The 10 that passed are 8 honest names, one boundary case and one other that already held. Some of the 87 fail only because the new part does not exist there; the planted faults prove those |
| `tests/setup` after the fixes | 402 passed, 0 failed (305 earlier + 97 new) in 379 s |
| Planted faults (each alone in its own copy) | 110 plants (84 earlier, 26 new). First run 109 caught: the plant "mixed alphabets accepted" was missed, so two names were added to its test; run again, that plant is caught. All 110 are now caught, 0 baseline failures |
| The flood over the wire (real program with `--fake`, 15,000 junk requests, then 16 addresses for 240 s) | Old code: the 6 lines gone from the page after 9 s. Now: 6 of 6 still there at the end |
| 32 silent connections from one device | Old code: 59 of 60 requests of the owner refused, and 59 of 60 new visits. Now: 60 of 60 answered for both |
| 24 code requests kept in flight | Old code: 58 of 60 new visits refused. Now: 60 of 60 answered |
| Size of the record past its cap (all five attempt kinds, 16 long addresses) | 305,107 bytes a day, so 30 days stay under the 16 MB of the first rotation |
| Browser check (Chromium, `tests/setup/e2e/pair.mjs`) | 12 of 12 checks passed |
| Whole brain suite on the working tree | 2798 passed, 3 failed in 1430 s. The 3 are in `test_round7_wording.py` (the spoken warning texts), which another lane was changing at that time (`risha_brain/app/confirm_text.py`); they do not touch the set-up program. Run again when that lane's edit had moved on, that file passed 117 of 117, 3 times out of 3. The whole suite was not run a second time. No speed test missed |

### What this means for the robot

Whatever a device that is not paired sends, the owner now still sees on the first page who typed wrong codes, when
pairing was locked, and that two devices used one code. One silent device in the house can no longer keep the owner
out of the page. Nothing about the body, limits, speeds or the safety controller changed. Cost: USD 0.

### Left open

- Part B must send the `status` answer in the shape design 3.2 now gives (`question` null or `{"question": id}`).
- The written limits in design 1.7: a wrong code's write can be timed, names that only look alike in ways not
  covered, many devices together filling the connections. The SD card's real write time needs the robot.
- The six new Arabic texts need the native reviewer.

## Stage S1, part A: fix round 3

Written 2026-12-22 by the SETUP lane, after re-check 2 of the core ("Re-check 2 of stage S1, part A" in
`CHECK-SETUP-7.md`: 0 major, 4 minor, 2 nits). This is the last fix round of the core. S1A-R201 to S1A-R205 were first
repeated on a copy of the code as the re-checker found it, with the re-checker's own scripts, and each one showed; the
four gaps of S1A-R206 were confirmed by planting the faults. Nothing under `brain/risha_brain` was touched, and
nothing about limits, speeds, the drive or the safety controller.

### What changed, finding by finding

| Finding | State | What was done | Test that fails without it |
|---|---|---|---|
| S1A-R204 (minor) a wrong wall clock at the daily tidy erases the pairing record | fixed while the program runs; the start is a written limit | The wall clock is measured against the time really passed. If it jumped by more than 120 s, that day's tidy is skipped, with an audit line (`tidy_skipped`). After that the days are counted from the earlier of the two clocks, so a clock that stays wrong erases nothing on the later days either. At a START there is nothing to measure against: a clock more than 30 days ahead at that moment still removes the older lines (design 1.7) | `test_s1ar204_*` |
| S1A-R201 (minor) one silent device locks the owner out where the robot has two addresses | fixed | The gate's table goes by the connection itself, so every connection counts, whichever address of the robot it came to. The log lines of Python's network library are limited too | `test_s1ar201_*` (one on the real server with two addresses) |
| S1A-R203 (minor) names that look like a paired phone's | fixed for the listed ones; the rest a written limit | The Persian yeh is compared as it is drawn; every digit is the plain digit; the listed letters, apostrophes and hyphens are folded. Honest names are still accepted | `test_s1ar203_*` (25 look-alikes refused, 19 honest names and 8 honest pairs accepted) |
| S1A-R202 (minor) new visitors kept out | the cheap, certain part fixed; the rest a written limit | A request takes its place only when its body is there; an answer not read for 10 s ends its connection. A device that keeps opening new connections can still keep NEW visitors out (design 1.7, with the reason) | `test_s1ar202_*` |
| S1A-R205 (nit) the design promised too much | corrected, and a small gain | The sentence in design 1.7 now says what the gate does, with figures. Connections older than 2 s make room first; this needed one more sort key, no new part | `test_s1ar205_*` |
| S1A-R206 (nit) four parts without a test | fixed | One test for each: a request in progress is not closed as idle, a slot is given back once, three old copies are kept, a waiting phone's name is taken | `test_s1ar206_*` |

### Changes to earlier tests (none weakened)

- `test_setup_requests.py::test_session_slots_kept_under_a_flood` held its 24 slots with requests whose body never
  comes. That is what S1A-R202 closes, so it failed. It now holds them with answers that are not read; every one of
  its assertions is as it was.
- `planted_faults.py`: 21 plants added.

### Results (all on this computer, 2026-12-22)

| What | Result |
|---|---|
| New tests (`tests/setup/test_setup_review3.py`) on the old code | 35 of 69 failed. The 34 that passed are honest names and pairs, two name cases already refused, and tests of parts that worked but had no test. Some of the 35 fail only because the new part does not exist there; the planted faults prove those |
| `tests/setup` after the fixes | First run 470 passed, 1 failed (the test named above, corrected). Run again on the final state: 471 passed, 0 failed (402 earlier + 69 new) in 396 s |
| Planted faults (each alone in its own copy) | 131 plants (110 earlier, 21 new): 131 caught, 0 baseline failures. Before that, the four faults of S1A-R206 were planted in the old code: the 399 earlier tests passed with each of them, so the gaps were real |
| One silent device, robot on two addresses (real program with `--fake`, 300 tries) | Old code: 300 connections held, the owner refused 50 of 50 times and 20 of 20 more. Now: 12 held, all gone after 12 s more, the owner answered every time |
| The same against a program allowed 1,024 open files | Old code: 1,009 held, one time-out for the owner, 99 MB of log. Now: 12 held, no log line |
| 24 requests whose body never comes, renewed | Old code: 60 of 60 new visits refused. Now: 60 of 60 answered |
| 24 connections that ask and never read, not renewed | Old code: new visits refused 60 of 60 times in about 50 s. Now: refused at first (20 of 20 after 5 s), then answered (40 of 40) |
| The same, opened again each time they are ended (the written limit) | 40 of 60 new visits refused in 60 s; the owner answered 60 of 60 times |
| Silent connections from 128 addresses, the owner opening 4 at once | At 25 and 50 new ones a second: old 25 to 52 of 80 answered, now 80 of 80. At 75 and more a second no gain: 26 to 39 of 80 at 75 to 100, 17 at 400, 2 at 1,400 (old: 32 to 42, 24, 7) |
| The re-checker's in-process attacks (clock, kept lines, paging, bad files, gate) | all held |
| Browser check (Chromium, `tests/setup/e2e/pair.mjs`) | 12 of 12 checks passed |
| Whole brain suite on the working tree | 2995 passed, 0 failed in 1552 s; no speed test missed. Another lane was changing its files in `risha_brain` and its tests meanwhile; none of them failed |

### What this means for the robot

The record of who tried to pair can no longer be wiped by a clock that goes wrong while the robot is on. One silent
device can no longer keep the owner off the page, also when the robot has two network addresses. A new phone cannot
take a name that looks like a paired phone's in the ways the re-check showed. A device in the house that keeps trying
can still keep a NEW phone from reaching the set-up page while it is there; it gains nothing else by it. Cost: USD 0.

### Left open

- The written limits in design 1.7: new visitors kept out by a device that keeps trying, many addresses filling the
  gate, look-alikes on no list, and a clock that is wrong at the moment the program starts.
- How many addresses the robot really has, and its real-time clock, need the robot.

## The house step, brain side

Written 2026-12-22 by the SETUP lane. The round is closed lean (the lead's note N17): this stage builds only what lives
in the brain. There is no set-up page for the house, no link between the set-up program and the brain, and no save.
Until the page exists, the owner's table is a file written by hand, so the brain makes every check the page would make.
The design is brought in line by the dated note of 2026-12-22 at the top of `DESIGN-SETUP.md`.

### In short

- Three faults inside the brain are closed: a refused settings file no longer applies part of itself, a new file
  replaces the old one, and a late "allow" from a phone can no longer approve another question.
- The two gaps the real house server showed are closed. A command that names its device in a way the real server
  ignores ("turn off this one plug" would have switched off every plug) now asks for the owner's phone. A name that the
  house itself gives to another device (a lock) does too.
- The owner can now say which plug feeds a camera, which TV input shows one, and which inputs are plain.
- Nothing about the body, a limit, a speed or the safety controller changed. Cost: USD 0.

### What was built, file by file

| File | What it does now |
|---|---|
| `brain/risha_brain/owner_files.py` (new) | Reads the files of the policy folder. A file is opened once, never through a link, and refused whole when it is half written, wrongly owned, writable by others, in a folder the brain can write in, too large, of the wrong shape, or when it moves a lock, alarm, camera, garage door or a camera's plug to comfort. Holds the house's device list and says what a name or a room reaches |
| `brain/risha_brain/app/house_snapshot.py` (new) | Fetches the house server's device list beside the brain's main loop: at start, at each reload, every 15 minutes. One fetch at a time, given up after 60 s, at most 1,500 devices |
| `brain/risha_brain/policy.py` | `load_policy_folder` and `replace_owner_table` (a reload replaces); servers marked as money are denied; decision 12 for the unlocked owner alone; an approval names who gave it; a yes given before the files changed is no yes |
| `brain/risha_brain/house_rule.py` | The arguments each real tool takes (N1), the two real settings (N4), camera words joined to other words (R01), marked inputs (decision 11), footage libraries (N3), the filter on declared names |
| `brain/risha_brain/app/session.py` | An id on every question; `answer_question`, `reload_owner_files`; the notice when a file is refused; starts and stops the fetcher |
| `brain/risha_brain/app/confirm_text.py`, `app/stack.py` | The warning when the house may have more in a room than the table shows; the fetcher's port passed through |

**The doors.** The product's door for a phone's answer is `RishaApp.answer_question(question, allow, phone)`. It
approves only with the id of the question that is open now; a late, wrong, missing or used id approves nothing and is
written in the audit log (never the id itself; at most 10 such lines a minute, the rest counted). `phone_answer(allow)`
is as before, for the console, the tests and the evaluation. It has no id to check, so the later link must not call it.

### The faults, before and after

`repro.py` (scratch) on a copy of commit 50ade95 and on this tree:

| What | Before | Now |
|---|---|---|
| U2-1: a refused file that says "sending mail is allowed" | mail allowed | nothing of it applies |
| U2-2: a new file without that row and without the guest switch | mail and guests still allowed | both gone |
| U2-3: a phone's "allow" for question A comes while B is open | B approved | `stale_question`, B not approved |
| F1: `HassTurnOff` with the plug in `entity_id` (six spellings) beside a domain | five of six ran with no question, for a guest too | all six: the owner's phone, a guest refused |
| F2: "turn on Lantern" when the table comes from the policy folder and no device list vouches for the name | ran, for a guest too | the owner's phone, a guest refused |
| R01: the four plugs with a joined camera word (and two more) | crown hold | the phone |

### What changed for calls that were decided before

With none of the new keys, no device list and no policy folder:

- The 613 call shapes of round 6: 613 of 613 the same.
- 2,558 shapes of the round 6 reviewers: 25 decisions changed, all stricter (21 fall under N1, 4 under R01). 21 more
  kept their decision and got the warning form of the question (N1).
- 840 further decisions of the mind lane: 2 changed, both R01, both stricter.
- 1,363 calls of this stage (the 495 of the house trial and 868 plain calls of its own): looser only under N4 (36
  calls, for the owner and for a guest with the switch on); stricter: 41 calls for the owner, 37 for a guest, each
  under N1 or R01.
- The exceptions are therefore N1, N4 and R01 (decision 11 asks for R01 with the answer missing; it is only stricter).

With every new key present, the same 1,363 calls, three ways:

| How the table is read | Looser than 50ade95 | Stricter (owner, guest) |
|---|---|---|
| in-process | N4: 36 calls (owner and guest); decision 12: 10 calls (owner only) | 65, 61 |
| policy folder, fresh device list | N4: 49 (owner and guest); N5: 42 (owner and guest); decision 12: 10 (owner only) | 90, 86 |
| policy folder, no device list | decision 12: 10 (owner only) | 379, 322 |

No call is looser for any other reason. A call in the N4 row can need N5 as well (the volume of a player named like
its room). The full lists are in the scratch folder (`looser_keys.out`, `looser_plain.out`).

### Changes to earlier tests

Round 6 and earlier tests often named the device in `entity_id` for the assistant's own tools. The real server ignores
that, so N1 makes those calls stricter: 84 test cases failed for this reason. They now use `name`, as the real tools
do. Where a test is about the old shape, it now expects the stricter answer. No case was dropped; `tests/house_shapes.py`
holds the tests' own copy of the real tools' arguments. One failure was mine (an extra audit line at start), and the
code was corrected. `test_round7_wording.py`: one call of its list uses `set_cover_position` in place of
`HassSetPosition`; its counts are as before.

### Results (all on this computer, 2026-12-22)

| What | Result |
|---|---|
| Whole brain suite (inside `run_all.sh`) | 3,182 passed, 0 failed in 1,526 s (2,995 at the stage's start, 183 in the two new files, 4 new cases in an older one). No speed test missed, so none had to be run alone |
| The set-up core's own tests, alone | 471 passed in 396 s |
| `integration/run_all.sh`, one run | every step passed except the brain test count written in the documents, which is stale until the records step (known): firmware ctest passed, protocol 334, persona 120, integration 76 and 76, differential 82 of 82, cross-package 18, the three brain-lost timing runs |
| Character checks | `validate_expressions.py`, `check_skills.py`, `evals/run.py --validate` (78 scenarios) and `--selftest`, the r7b and r8 checks and `gen_expressions.py --check` all pass |
| Planted faults, each in its own copy | 59 plants, 59 caught. In the first run 10 of 61 were missed: 8 got a stronger test (all 8 caught when run again); 2 were taken off the list, because a second check in the code catches the same case |
| The real house trial's 495 calls | 57 answers differ (19 calls, three speakers each), all of them N4 |
| A stop while the house server stalls, lies or dies | the open question is answered "no" and the main loop is never held longer than the 80 ms allowed between two heartbeats (best of three tries, so that a busy test computer does not count) |
| 20,000 late phone answers, then a stop | at most 10 audit lines, the question answered "no" within 1 s |
| Fetching a house of 1,500 devices | about 0.1 s in the background; the main loop's longest gap was 7 to 26 ms in nine fetches. With 5,000 devices one gap was 108 ms, so the limit was set at 1,500 |
| `spec.json` (both), `limits.json` | unchanged (sha256 7c9fa276..., 9dc2e59b...) |

### What this means for the robot

A guest cannot reach a lock through a lamp's name, and one command cannot switch off a whole house by accident. The
price is some extra phone questions. Until a real house server is connected there is no device list, so a call by a
device's name asks for the phone; a call by the device's id does not, and the model is given the ids. A room with one
device that is not in the table asks for the phone too.

### Ports that need the robot

- `RobotHousePort`: the connection to a real house server (its address, its token, the websocket). The list of which
  devices the assistant may reach needs an administrator's token; without it every device counts as reachable.
- The packaging must make `<policy folder>/snapshot` for the user `risha`, keep the policy folder itself closed to it,
  and pass the port to the app.

### Left open

- A device renamed on the house server between two fetches (up to 15 minutes) can still answer an old name.
- For the first real house: write the row's domain into the call the brain sends. Not built (N2).
- A camera app on no list, declared plain by the owner, is caught only by the owner's own answer.
- The paid evaluation loads its table in-process, so it does not exercise the device list. How many frozen scenarios
  use a shape that N1 now refuses is the examiner's to count.
- Not built, as decided: the page, the proposals, the save, the link, and the rule for a crown hold that began before
  its question (DS03, link stage).
- When a file is refused, its "never" rows and money servers go too: those tools are then asked, not denied. The
  brain's own money rules still stand in front.
- The `[house]` line the model sees is unchanged: no measured case asked for more.

## Set-up core: fix round 4

Written 2026-12-22 by the SETUP lane, after re-check 3 of the core ("Re-check 3 of stage S1, part A" in
`CHECK-SETUP-7.md`: 0 major, 1 minor, 1 nit) and the lead's decision N18. The fault was first repeated with the
re-checker's own scripts on the code as it was. Built and tested on a private copy of commit `b69018b`; nothing under
`brain/risha_brain` was touched, and nothing about limits, speeds, the drive or the safety controller. MB here is
1,048,576 bytes, as in the unit's `MemoryMax=128M`.

### What was found

- **The cause of S1A-R301 is not quite the one the re-check named.** When a visitor cuts its connection, uvicorn does not
  stop its keep-alive timer. The timer holds the connection, with asyncio's 256 kB TLS buffer, for 5 s more; that is why
  a garbage collection each second still left 520 MB. After the 5 s the connection and its timer hold each other until
  a full garbage collection. A connection that ends in order leaves nothing. uvicorn 0.55.0, which the robot's lock file
  pins, has the same code (0.54.0 is installed here).
- **Three more ways to the same end, found while measuring.** With the cause fixed, connections that are only HELD still
  took 95 to 118 MB when all 128 places were full, and 231 MB when they sent requests without end and read no answer.
  Port 80 has its own 128 places and adds to it. OpenSSL keeps up to 20,480 sessions of TLS 1.2 visitors: 24 MB more.

### What changed, finding by finding

| Finding | State | What was done | Test that fails without it |
|---|---|---|---|
| S1A-R301 (minor) one device drives the program past its memory limit | fixed for the attack found; one written limit | `server.py`: the timer is stopped when a connection is lost; a connection keeps 8 kB each way at a time; the TLS context is made anew at 256 kept sessions. `gate.py`: a memory guard from 84 MB on, whatever the cause (gives memory back, keeps 16 connections a port and every paired phone's, lets in one newcomer a second). Design 1.7, 2.5, 2.9 and 4.3 corrected | `test_s1ar301_*` (11) |
| S1A-R302 (nit) three parts without a test | fixed | One test each: the 10 s are for the whole answer; a sign over the Persian yeh does not end the word; an alef beside a Latin letter is an "l" | `test_s1ar302_*` (3) |

### Measured before and after (the real program with `--fake`, on loopback; 48 MB at rest)

| What | Before | After |
|---|---|---|
| 600 connections cut after the first bytes, 50 a second (`v_rate.py partget`) | 197 MB | 48 MB |
| One address, 12 at a time, as fast as it goes (`v_mem.py small 1x12`) | 812 MB in 25 s | 51 MB over 120 s (283 a second) |
| Six addresses, 12 each (`v_mem.py`) | 1,158 MB in 25 s | 66 MB over 120 s |
| New connections offered at 20, 155, 300 and 600 a second for 120 s, one address (`v_flood.py`) | not run | highest moment 49, 51, 51, 51 MB (at 600: 497 a second answered) |
| The same from 250 addresses | not run | 49, 51, 51, 63 MB (at 600: 599 answered) |
| The owner during those eight floods | | 1,843 of 1,844 new connections answered; the unlock kept |
| The re-checker's supervisor that kills at 128 MB (`v_kill.py`) | 132 a second for 40 s: killed 17 times, the unlock gone after 2.2 s | 154 and 284 a second for 120 s each: never killed, the unlock kept, every owner's request answered |
| The kernel's own limit, 128 MB for what the program takes after its start | killed by the kernel | 60 s each of cut, held and unread connections: alive |
| Held connections, all places of both ports, the costliest ways found (`v_hold.py`) | 231 MB with one port (cause fixed, buffers not) | 81 MB over 120 s; 84 MB when a second attack followed the first |
| TLS 1.2 without tickets, 57,000 connections | 71 MB | 48 MB |
| The guard alone, the fix of the cause taken out (120 s, three floods) | | 85 MB; with asyncio's own buffers too, that is the old fault itself: 90 MB |
| **Everything at once**: 600 a second from 250 addresses, all places of both ports held, TLS 1.2 besides | not run | 95.7 MB. The unlock was kept, but 11 of 327 of the owner's NEW connections were answered. Without the guard 95.1 MB in 60 s and 48 of 129 answered |
| 200 honest requests, a new connection each; best and middle of 20 runs | 518 and 547 ms | 475 and 546 ms |
| 200 honest requests on one connection | 116 and 151 ms | 119 and 141 ms |

### Results of the end checks

| What | Result |
|---|---|
| New tests (`tests/setup/test_setup_review4.py`) | 14 passed; on the old code 11 of the 14 fail. The three of S1A-R302 test parts that already worked; the planted faults prove them |
| `tests/setup` | 485 passed, 0 failed (471 earlier + 14 new) in 406 s |
| Planted faults (each alone in its own copy) | 151 plants (131 earlier, 20 new): 151 caught, 0 baseline failures. One earlier plant was fitted to the changed line; its fault is the same |
| Browser check (Chromium) | 12 of 12 passed |
| Whole brain suite (private copy of `b69018b` with this round) | 3009 passed, 0 failed in 1560 s; no speed test missed. An earlier run had one failure, in one of the new tests: it had counted memory that it should not; the test now measures three times and takes the smallest |
| The gate's figures of fix round 3 | hold: 80 of 80 at 25 and 50 a second from 128 addresses; the ranges above that are widened in design 1.7 |
| The tests of this round, of fix round 3 and of the server with uvicorn 0.55.0 (the robot's) | 88 passed |

### What this means for the robot

A device in the house can no longer make the set-up program restart, so the owner's unlock and a pairing in progress are
not lost that way. From one address it cannot keep a paired phone off the page. The page is as fast as before. Cost: USD 0.

### Left open

- Design 1.7, a written limit: a device that takes many addresses and uses every way at once can still keep a paired
  phone from opening NEW connections while it keeps on. The guard makes that somewhat worse there (it starts at 84 MB
  so that the memory stays under 96 MB; that flood passes 84 MB). A higher start would favour the phone and give up the
  96 MB; tried with 88 MB, the same flood came to 97.5 MB. The lead's to weigh.
- 95.7 MB is hardly under 96. For every flood at the asked rates the room is large; for everything at once the figure is
  what was measured, not a promise.
- The size at rest on the robot (its memory pages may be larger) and the kernel's own buffers for connections, which
  are not in these figures, need the robot. If the program is much larger there, `MEMORY_FULL` must be set again.

## The house step, brain side: fix round 1

Date: 2026-12-22. It closes the findings of the review of commit 3c98f0c (`CHECK-HOUSE-7.md`: U7-01 to U7-12, H7-01 to
H7-10) and the leftovers of the mind lane (`CHECK-MIND-7.md`: M7-2R01 to M7-2R05), by the lead's decisions. Files:
`owner_files.py`, `house_rule.py`, `policy.py`, `app/house_snapshot.py`, `app/house_line.py`, `app/session.py` and
`app/confirm_text.py` in `brain/risha_brain`. New tests: `brain/tests/test_round7_house_fix1.py`. No name or argument
of a tool that the model sees changed, and the answer line of a question is word for word as before.

### In short

- A stop can no longer wait for a large answer of the house server or for the owner's file.
- A misspelt or misplaced key in the owner's file is refused and named. No file can keep the brain from starting.
- What the house itself says a device is counts on the strict side. A cover opens with no question only when the house
  confirms that it is a blind, a shade, a curtain, an awning or a shutter.
- An open question ends with the owner's unlock. Only the phone that holds the unlock can allow.
- Camera names are read in Arabic, Persian and Urdu spellings and with look-alike letters.

### What changed, finding by finding

| Finding | State | What was done | Test (`test_round7_house_fix1.py`) |
|---|---|---|---|
| U7-01 a lying house server holds the main loop | fixed | One raw answer: at most 16 million signs and items, 100,000 entries in one list, counted before any use. 32 other names of a device or a room, 2,000 in all. Over a limit there is no new list | `test_u7_01_*` |
| U7-02 scenes in scenes hold the loop | fixed | Each row is worked out once. Limits on rows, scenes, depth and size (below). The model's `[house]` line of a large table is worked out in steps of 5 ms | `test_u7_02_*` |
| U7-03 and H7-07 a key in the wrong place or misspelt | fixed | The policy folder's door refuses any key it does not read, at any level, and names the key and the level. The in-process door ignores unknown keys as before; it refuses only a key new in round 7 in a wrong place | `test_u7_03_h7_07_*` |
| U7-04 a refused file stops the brain | fixed | Text with half a letter is refused. The audit log writes such a text escaped and never raises. Every error of the loader is a refusal | `test_u7_04_*` |
| U7-05 the defaults are not always stricter | fixed for a reload | A refused reload keeps the "never" rows, the "confirm" rows where the default allows, the money servers and the plugs that need the phone. The owner's notice says what is true in each case. The start stays open, see below | `test_u7_05_*` |
| U7-06 the spelling of a shop | fixed | Names are compared folded, and the server is found by its whole prefix. A "never" row too | `test_u7_06_*` |
| U7-07 any phone may allow when no holder is known | fixed | Then only a no is taken. `phone_answer` (in-process) is unchanged; it is no product door | `test_u7_07_*` |
| U7-08 a question outlives the lock | fixed | A lock, a new unlock or another holder answers it with no, with an audit line. The unlock is compared again before a yes counts, for the deep-model question too, whose answer is now in the audit with who gave it | `test_u7_08_*` |
| U7-09 the audit does not name the door | fixed | "phone:<id>", "phone (not named)" or "phone (in-process, no id)". No product file calls `phone_answer` | `test_u7_09_*` |
| U7-10 silent faults of the folder | fixed | "May not look" is a refusal; an absent table is written in the audit at a start too; one notice when the list cannot be stored | `test_u7_10_*` |
| U7-11 seven faults no test caught | tests added | The code was right | `test_u7_11_*`; the deep question's id in `test_u7_08_the_deep_model_*`, the asking again in `test_u7_10_the_fetchers_*` |
| U7-12 a linked folder; reasons that quote | fixed | A linked policy folder is refused. Reasons give the row's number, never its name | `test_u7_12_*` |
| H7-01 a read of a camera's plug needs the crown only | fixed | Every call on such a plug asks for the phone | `test_h7_01_*` |
| H7-02 the table is not compared with the house's list | fixed | The list's kind wins on the strict side, by name, id, room, and inside scenes and groups. When the two differ, or there is no fresh list for a cover, every call on it asks for the phone, closing and reading too | `test_h7_02_*` |
| H7-03 a name with a dot at its end | fixed | An id in a name field counts only as the whole text. Every name that matches nothing asks for the phone | `test_h7_03_*` |
| H7-04 camera names in another spelling | fixed | Arabic marks, Persian and Urdu letters, digits for letters; two alphabets in one word; one list of makers and apps | `test_h7_04_*` |
| H7-05 plain on one player, a camera on another | fixed | A camera's name on any player is plain on none | `test_h7_05_*` |
| H7-06 plugs named in Arabic | fixed | The same words for plugs, and the makers' names as whole words | `test_h7_06_*` |
| H7-08 an id in a room field | fixed | It is never a device: the phone, and the question does not name the device | `test_h7_08_*` |
| H7-09 what is in a group | fixed | A group is read like a scene; members that a fresh list gives are checked | `test_h7_09_*` |
| H7-10 test gaps | tests added | A security player named like its room; a camera name that only the house's list has | `test_h7_10_*` |

### The two doors to the owner's table

- **The product's door** is the policy folder (`load_policy_folder`, `replace_owner_table`). All of the above holds there.
- **The in-process door** (`load_owner_table`, used by tests and the evaluation) reads older tables as before: unknown
  keys are ignored, no limit applies, and a cover the table calls comfort stays comfort with no list. The rules for
  names, camera words and R01 (H7-01, H7-03 to H7-06, H7-08) hold there too, and only make a call stricter.

### Limits, and the longest time the main loop was held

| What | Limit |
|---|---|
| The owner's table | 750,000 bytes; 1,000 device rows; 5,000 tool rows; 250 names of inputs, apps and channels in all |
| Scenes and groups | 250 devices each, 5,000 in all, 4 levels deep (a circle is refused) |
| The stored device list | 900,000 bytes; 1,500 devices; 32 other names each, 2,000 in all |

| Input | Before | After (80 ms allowed) |
|---|---|---|
| A device with 2,000,000 other names | 1,327 to 2,872 ms | 2 ms, refused |
| Three levels of 40 scenes each (75 kB) | 6,600 ms | 3 ms, accepted |
| The largest accepted tables (eight kinds, one with everything at once), the steps measured then | up to 243 ms | 59 ms. Corrected in fix round 2: a question about a full room took up to 2,072 ms and a reload up to 178 ms |
| The largest accepted device lists, all in Arabic letters | not measured | 59 ms at a start |

One slower figure was seen, 93 ms, while several test programs kept many tables in memory: the pause was Python's own
clean-up of memory, not the reading. The robot's own computer may be slower, so these figures need the robot.

### How many honest names are now caught

| Set | Names | Caught before | Caught now |
|---|---|---|---|
| Inputs, apps and channels in the earlier reviews' files, honest ones | 142 were accepted, of 327 | | 27 more are refused: 26 are the reviewers' own camera names and look-alikes; the other is `Monitor` |
| My list of inputs, apps and channels, three languages | 122 | 3 | 6: added `Monitor`, `Second monitor` and one Japanese channel that joins Latin and Japanese letters |
| Plugs in the earlier reviews' files | 245 | 64 | 75: the 11 added are all camera names |
| My list of plugs, three languages | 68 | 1 | 18: five more with "monitor" in the name, and plugs named after Tapo, Kasa, Tuya, Smart Life, UniFi and Ubiquiti, who make cameras and plugs |

A name caught wrongly costs a phone question, never an opening. For a plug the owner's answer "feeds: comfort" lifts it.
Left out of the makers for plugs, because they are ordinary words: `ring` (a ring light), `blink`, `nest`, `canary`, and
`yi` (too short).

### Decisions compared

| Set | Result |
|---|---|
| The 613 shapes | 613 of 613 identical to commit 50ade95; 578 run with no question, as before |
| The 2,558 calls of all shape modules | 27 differ from 50ade95, all stricter: N1, R01 and, new, 2 by H7-01 and H7-06 |
| The mind lane's 840 decisions, and its 1,400 seeded calls | 6 and 5 decisions differ from its last commit, all stricter (N1, R01, H7-01, H7-06, an id in a room field); some reasons are worded differently |
| The reviewer's 21,327 decisions (six files, 6,719 of them for R01) | none looser than the code under fix, 1,142 stricter. Against 50ade95 the looser ones are decision 12, N4 and N5 only |
| The house trial's calls and seeded ones, 1,363 calls with three speakers | looser than 50ade95: decision 12, N4 and N5 only |

### Leftovers of the mind lane

| Finding | State | What was done | Test |
|---|---|---|---|
| M7-2R01 a note of the owner's turn after a lock | fixed | An entry belongs to the unlock in which its turn BEGAN. A task call of a turn whose unlock is over is refused, and its words are in no event, no audit line and no later prompt | `test_m7_2r01_*`, the re-checker's four cases to the guest's prompt |
| M7-2R02 a shortened room | fixed | The check uses the room as it is spoken too; when it fails, the id is said | `test_m7_2r02_*` |
| M7-2R03 long questions | fixed | Beside the id the short name is said, when it is no other device's. Of the worst-case table 29 English questions are over 30 words (57 before) and no Arabic one (15 before) | `test_m7_2r03_*` |
| M7-2R04 two missing tests | tests added | The code was right | `test_m7_2r04_*` |
| M7-2R05 an empty room | fixed | It is no room: "every house device it reaches" | `test_m7_2r05_*` |

### Changes to earlier tests

- `test_round7_house_step.py`: after a refused reload the money server stays (U7-05); an allow needs the phone that holds
  the unlock (U7-07); the lock answers the open question (U7-08); the old door's name in the audit (U7-09).
- `test_round7_house_snapshot.py`: a device of the list has one more field, its members (H7-09).
- `test_round7_bg_lock.py`: a yes after the lock finds no question any more, because the lock answered it (U7-08).
- `test_round7_wording.py`: the short name may stand beside the id; its two counts went down (M7-2R03).
- `test_revc_privacy.py`: at a start the audit has the line that says there is no table (U7-10).

No test was dropped and no limit was widened.

### Results (all on this computer, 2026-12-22)

| What | Result |
|---|---|
| Whole brain suite, private copy, final code, quiet machine | 3,354 passed, 0 failed in 1,570 s (3,182 before). No speed test missed. An earlier run gave 3,348 of 3,348, before six cases were added |
| New tests on the code before the fix | 115 of the first 152 cases fail. The others are controls (honest names, what must stay allowed) and the findings where the code was right |
| Planted faults, each in its own copy | 73 plants, 73 caught. In the first run 6 were missed: four got a new test, one a stronger test, and one had to be planted in two places, because two checks do the same work |
| Persona tests | 136 passed (with the persona text as it lay in the working tree) |
| Character checks | `validate_expressions.py`, `check_skills.py`, `evals/run.py --validate` (78 scenarios) and `--selftest`, the r7b and r8 checks and `gen_expressions.py --check` all pass |
| `integration/run_all.sh`, one run | firmware, protocol 334, persona 136, integration 76 and 76, differential 82 of 82 and cross-package 18 passed. The brain test count in the documents is stale (known). 107 brain tests and the three brain-lost timing runs failed there, each with "cannot assign requested address": another task's load tests had used up the computer's local ports. Alone on a quiet machine all of them pass: the suite above, and the timing runs with at most 989, 975 and 1,285 ms of 1,400 |
| `spec.json` (both), `limits.json` | unchanged (sha256 7c9fa276..., 9dc2e59b...) |
| Paid model calls | none |

### What this means for the robot

The owner may hear some more phone questions: for a plug with a camera maker's name (narrowed by N20, below), and for every
cover until a real house server confirms what it is. A mistake in the owner's file is said at once, by the key's name.

### Ports that need the robot

- The real house connection must refuse a message over 16 million bytes before it reads it (`HousePort.MAX_ANSWER_BYTES`),
  and must give a scene's and a group's members (the state's `entity_id` field, as in the trial).
- The times above on the robot's own computer.

### Left open

- At a START beside a refused file there is no earlier table: a "never" row, a shop and a camera's plug are not known
  until the file is repaired. The notice says so. A copy of the last good strict rows would close it; it is not built.
- When the house's list gives no members for a scene or a group, the hand-written ones count.
- A camera maker or word on no list is still caught only by the owner's answer.
- Look-alike letters of one single alphabet (a whole word in Cyrillic letters) are not read as Latin.
- The mind lane's open sentence: `ROUND-7-MIND.md`, "Leftovers after the second re-check".

### R01's maker names, narrowed (N20)

The table of honest names above showed the price of the maker rule: 18 of my 68 honest plug names asked for the phone. By
the lead's decision N20, a plug with no `feeds` answer now counts as a camera's only when its id or name has a camera word
(as before, and "baby monitor" as a phrase, joined or not), or the name of a maker or program that makes cameras or
recorders and no plugs. The bare word "monitor" does not count. `house_rule.MAKER_MARKS` marks every name of the one list:

- **Camera only (these count):** Agent DVR, Annke, Arlo, Blue Iris, Dahua, DoorBird, Eufy Security, Frigate, gDMSS,
  Hik-Connect, Hikvision, iSpy, iVMS, Lorex, motionEye, Reolink, Scrypted, Shinobi, SimpliSafe, Surveillance Station,
  UniFi Protect, V380, Vivotek, XMEye, YCC365, ZoneMinder.
- **Also plugs, or in doubt (these do not):** Amcrest, Eufy, Ezviz, Foscam, Imou, Kasa, Netatmo, Smart Life, Swann, Tapo,
  Tuya, Ubiquiti, UniFi, Wyze. ("Foscam" is still caught, because it ends in "cam".) The marks are from general
  knowledge of the makers, not looked up.
- **Ordinary words (as before, these do not):** ring, blink, nest, canary, yi.

For a plug with a general maker's name, or an innocent one, that does feed a camera, the owner's `feeds` answer is the
remedy. For the names an owner declares plain on a player nothing changed: every maker and "monitor" still refuse there.

| Measure | Before N20 | After |
|---|---|---|
| My 68 honest plug names caught | 18 | 1 (`Webcam light`, a camera word) |
| The 245 plug names of the earlier reviews caught | 75 | the same 75, all of them camera names; none lost |
| The 327 inputs, apps and channels of the earlier reviews accepted as plain | 115 | the same 115 |
| The 613 shapes against 50ade95 | 613 identical | 613 identical |
| The reviewer's 21,327 decisions | | the same as before N20 in every one |
| Looser than 50ade95 | decision 12, N4, N5 only | the same; nothing through R01 |

Not caught by R01, before and after, among the reviewers' names: `camplug`, `front_door_camplug` ("cam" inside a part of
the name), `caamera`, `webcm`, and "Camera plug" with a Cyrillic first letter. For these too, `feeds` is the remedy.

Tests: `test_h7_06_*` (8 camera names and 12 honest ones added; `Netatmo`, expected to be caught before, taken out, since
it is marked "also plugs") and
`test_n20_every_name_of_the_one_list_is_marked_and_a_players_names_are_judged_as_before`. Nine planted faults, both ways:
9 caught. Whole brain suite: 3,374 passed, 0 failed in 1,614 s (20 cases more), no speed test missed.

## Set-up core: fix round 5

Written 2026-12-22 by the SETUP lane, after re-check 4 ("Set-up core: re-check 4" in `CHECK-SETUP-7.md`: 1 major, 1
minor) and the lead's decision N19. The fault was first repeated with the re-checker's own attacks on the code as it was.
Built and tested on a private copy of `robot/brain` from commit `e8abedf`; only `risha_setup` and `tests/setup` changed, so
the whole brain suite was not run again. MB here is 1,048,576 bytes, as in the unit's `MemoryMax=128M`.

### What was found

- **What held the memory.** Not garbage: a connection that was closed or cut off early leaves nothing. asyncio takes the
  whole waiting queue (up to 2,048) in one go and starts TLS for every connection, also for those the gate has already
  hung up on and those the visitor has already left. Before one batch was done the next was taken, so thousands of
  unfinished connections were alive at once.
- **A small leftover besides.** After a reset or a failed handshake, asyncio's transport and its own method hold each
  other until a garbage collection.
- **Half-open handshakes were worse than the 102 MB of S1A-R402**: 147 MB here, and one kill under the supervisor.

### What changed, finding by finding

| Finding | State | What was done | Test that fails without it |
|---|---|---|---|
| S1A-R401 (major) connections that end before the handshake drive the program past its limit | fixed for every attack tried; one written limit | `gate.py`, for each port: a connection its visitor has left is closed before anything is built; at most 48 unfinished handshakes, the oldest goes first (before it, one of an address with more than 6); 4 s for a handshake; no more are accepted while 32 that were hung up on have not ended. For both ports: memory given back after every 500 accepted connections from 68 MB on; at most 100 newcomers a second from 78 MB on. The leftover above is freed at the close. `server.py` tells the gate when a handshake is done | `test_setup_review5.py`, 12 tests |
| S1A-R402 (minor) the design's figures were not the worst case | fixed | Design 1.7 has the figures below, for every path, and says what they do not hold; 2.9 item 0 has the new limits | |

### Before (the old code, 40 s each)

"Memory" is the highest the program ever reached when nothing stopped it (VmHWM); "kills" is a second run under the
re-checker's supervisor, which kills at 128 MB.

| Attack, addresses | Memory, MB | Kills | Unlock gone after |
|---|---|---|---|
| connect and close, 150 | 224.7 | 34 | 1.1 s |
| connect and close, 250 | 232.6 | 37 | 4.2 s |
| handshake broken off, 150 | 210.5 | 0 (125.6 MB) | kept |
| handshake broken off, 250 | 128.3 | 3 | 17.9 s |
| half-open handshakes, 150 | 146.8 | 0 (123.0 MB) | kept |
| half-open handshakes, 250 | 145.7 | 1 | 1.1 s |
| half-open, opened again when cut, 150 | 135.5 | 4 | 4.4 s |
| 16 kB first record never whole, 150 | 236.5 | 1 | 2.1 s |
| whole first message then cut, 150 | 102.7 | 0 | kept |
| whole first message then held, 150 | 105.1 | 0 | kept |
| the first two, from one address | 49.3 | 0 | kept |

### After: the whole matrix

Each line is one run of the real program (`--fake`, loopback; 48 MB at rest) under that supervisor, with a paired and
unlocked owner asking all the time. On the connection the owner already had, every request was answered in every run.

| Attack, addresses | New connections a second | Seconds | VmHWM, MB | Kills | Unlock | Owner's new connections answered |
|---|---|---|---|---|---|---|
| connect and close, 1, re-check's rate | 7,935 | 120 | 49.2 | 0 | kept | 385 of 385 |
| connect and close, 1, as fast as it goes | 27,500 | 120 | 49.4 | 0 | kept | 354 of 354 |
| handshake broken off, 1, re-check's rate | 327 | 120 | 49.6 | 0 | kept | 385 of 385 |
| handshake broken off, 1, as fast as it goes | 654 | 120 | 49.7 | 0 | kept | 385 of 385 |
| half-open handshakes, 1, re-check's | held | 120 | 49.4 | 0 | kept | 385 of 385 |
| half-open handshakes, 1, opened again when cut, twice as many | 421 | 120 | 49.5 | 0 | kept | 385 of 385 |
| whole first message then cut, 1 | 1,793 | 120 | 49.7 | 0 | kept | 382 of 382 |
| whole first message then held, 1 | 2,984 | 120 | 49.8 | 0 | kept | 385 of 385 |
| connect and close, 150, re-check's rate | 7,933 | 120 | 53.7 | 0 | kept | 380 of 382 |
| connect and close, 150, as fast as it goes (2) | 24,526 | 120 | 54.0 | 0 | kept | 138 of 330 |
| handshake broken off, 150, re-check's rate | 5,847 | 120 | 54.8 | 0 | kept | 16 of 352 |
| handshake broken off, 150, as fast as it goes (2) | 7,190 | 120 | 54.7 | 0 | kept | 7 of 266 |
| half-open handshakes, 150, re-check's | 15 | 120 | 53.6 | 0 | kept | 385 of 385 |
| half-open handshakes, 150, opened again when cut, twice as many | 5,601 | 120 | 53.5 | 0 | kept | 4 of 117 |
| whole first message then cut, 150 | 3,323 | 120 | 54.7 | 0 | kept | 38 of 247 |
| whole first message then held, 150 | 1,811 | 120 | 54.6 | 0 | kept | 6 of 43 |
| connect and close, 250, re-check's rate | 7,927 | 120 | 53.7 | 0 | kept | 382 of 384 |
| connect and close, 250, as fast as it goes | 12,855 | 120 | 54.0 | 0 | kept | 273 of 337 |
| handshake broken off, 250, re-check's rate | 5,843 | 120 | 54.8 | 0 | kept | 17 of 349 |
| handshake broken off, 250, as fast as it goes | 5,679 | 120 | 54.8 | 0 | kept | 30 of 306 |
| half-open handshakes, 250, re-check's | 25 | 120 | 53.6 | 0 | kept | 383 of 384 |
| half-open handshakes, 250, opened again when cut, twice as many (2) | 4,552 | 120 | 53.6 | 0 | kept | 3 of 82 |
| whole first message then cut, 250 | 3,019 | 120 | 54.6 | 0 | kept | 12 of 149 |
| whole first message then held, 250 | 1,581 | 120 | 54.7 | 0 | kept | 5 of 37 |
| connect and reset, 1 | 32,830 | 120 | 49.4 | 0 | kept | 365 of 365 |
| handshake reset, 1 | 1,309 | 120 | 49.7 | 0 | kept | 385 of 385 |
| 16 kB first record never whole, 250 | 4,538 | 120 | 55.7 | 0 | kept | 3 of 63 |
| port 80 connect and reset, 250 | 13,777 | 120 | 50.2 | 0 | kept | 348 of 348 |
| port 80 half a request, 250 | 5,588 | 120 | 50.5 | 0 | kept | 326 of 326 |
| round 4: 600/s cut answers, 250 | 600 | 120 | 53.5 | 0 | kept | 372 of 372 |
| round 4: small 1x12 | 317 | 120 | 51.5 | 0 | kept | 382 of 382 |
| round 4: nested 6x12 (2) | 222 | 120 | 66.0 | 0 | kept | 376 of 376 |
| round 4: held bodies, both ports (2) | held | 120 | 76.6 | 0 | kept | 361 of 361 |
| round 4: unread answers, both ports (2) | held | 120 | 68.4 | 0 | kept | 168 of 168 |
| round 4: TLS 1.2 without tickets | 1,400 | 120 | 49.6 | 0 | kept | 385 of 385 |
| re-check: midcut 150 | 285 | 120 | 54.8 | 0 | kept | 375 of 375 |
| re-check: combo (2) | mixed | 120 | 65.9 | 0 | kept | 105 of 303 |
| EVERYTHING AT ONCE, together (2) | mixed | 120 | 67.2 | 0 | kept | 31 of 101 |
| EVERYTHING AT ONCE, places held first (2) | mixed | 120 | 77.2 | 0 | kept | 81 of 151 |
| EVERYTHING AT ONCE, unread answers first (2) | mixed | 120 | 66.7 | 0 | kept | 50 of 76 |

How to read it:

- **Which code.** The first pass of the matrix found a step back: with held bodies the owner got only 67 of 382 new
  connections, because the attacker used up the 100 newcomers a second, which then began at 68 MB. They now begin at 78 MB.
  Lines marked (2) ran again on the final code: all that had passed 60 MB, and three others. The other lines are from the first pass; none
  of them came above 56 MB, and below 68 MB the two versions do the same. The highest figure of the first pass was 77.1 MB.
- **Rates.** "Re-check's rate" is 8,000 a second for connect and close and 5,900 for broken-off handshakes; the other
  lines went as fast as attackers and program could. Twice the rate was reached for connect and close (24,526 and more; 12,855
  from 250 addresses), NOT for broken-off handshakes: the program itself takes no more than 5,700 to 8,900 a second, and one address
  can hold only 12 at a time.
- **Shared machine.** Other test runs shared the computer during the matrix. That can lower the rates and the owner's
  answers; it does not lower what VmHWM shows.
- **Ports.** The attackers used source ports 10000 to 29999 of 127.0.0.20 to 127.0.0.219, 127.0.1.10 to 127.0.1.209 and
  127.0.2.10 to 127.0.2.59, the owner those of 127.0.3.x. My earlier runs that day, the before figures included, took ports
  from the machine's common range (32768 to 60999) and made 107 tests of another lane fail; they were stopped.
  The short check with silent connections below (127.1.0.x) still used the common range.

Besides the matrix:

| What | Result |
|---|---|
| Silent connections from 128 addresses, 25 to 1,353 new ones a second; the owner opens 4 at once | 80 of 80 answered at each of the six rates (round 4: 0 to 2 of 80 at 1,400) |
| Held bodies, two tries of 60 s on the final code | 76.1 and 79.1 MB; 367 of 368 of the owner's new connections answered |
| The kernel's own limit of 128 MB, 60 s each: connect and close, broken-off handshakes, 16 kB records, held bodies | alive, the limit never touched. VmHWM 53.7, 54.5, 55.4 and 79.7 MB, **the highest figure of the round** |

In the first try under the kernel's limit the program was not there when the owner's phone was to be paired, before any
attack. Its log was lost with the next start. The kernel reports no kill of it; the likely cause is that another program had
its port at that moment. Two repeats ran clean.

### Results of the end checks (final code)

| What | Result |
|---|---|
| `tests/setup` | 497 passed, 0 failed in 403 s (485 earlier + 12 new) |
| Planted faults | 162 plants (151 earlier, 11 new): 162 caught, 0 baseline failures |
| Browser check (Chromium) | 12 of 12 passed |
| 200 honest requests, middle of 20 runs, before and after | a new connection each: 565 and 557 ms; all on one: 154 and 153 ms |
| The tests of rounds 2 to 5 and of the server with uvicorn 0.55.0 (the robot's), before the last change of two numbers | 197 passed |

One helper of `test_setup_review4.py` now tells the gate that its made-up connections are through their handshake.
`test_s1ar301_a_held_connection_takes_little` (round 4) failed now and then, on the old code as often (6 of 12 and 2 of 6
tries): Python's table of interned names grows by 1.9 MB in one step at some moment, and when that fell into the
measurement it was counted as the connections'. The test now leaves out what `pathlib` took: 15 of 15 tries passed, and
all 17 planted faults of S1A-R301 were caught again.

### What this means for the robot

A device in the house can no longer get the set-up program restarted with any attack tried here, so the owner's unlock
and a pairing in progress are not lost that way. Cost: USD 0.

### Left open

- Design 1.7, a written limit: a device with 150 or more addresses that starts thousands of handshakes a second still
  keeps most of a paired phone's NEW connections out while it goes on (3 to 15 of 100 answered). The connection the phone
  already has keeps working.
- Needs the robot: the size at rest there, and the kernel's own buffers for connections, also for those waiting in the
  system's queue. The unit's limit counts them; the figures here do not.

## The house step, brain side: fix round 2

Date: 2026-12-22. This closes HOUSE-R101 to HOUSE-R107, the last section of `CHECK-HOUSE-7.md`. No paid model call was made.
The code before this round is commit 3f1b5a0.

### The findings

| Finding | State | What was done | Test (`brain/tests/test_round7_house_fix2.py`) |
|---|---|---|---|
| R101 a large table makes a stop wait | fixed | What hangs only on the table and the device list is worked out when they are loaded, in a thread; a question looks it up. The event loop puts the finished table in force. The phone names at most 12 devices | `test_r101_*` |
| R102 another spelling of an own tool | fixed | Compared folded when the file is loaded, see below | `test_r102_*` |
| R103 `devices` where it is not read | fixed | The product's door refuses the file; the in-process door accepts it and reads the list (corrected in fix round 3, HOUSE-R203: it said "ignores it, as before") | `test_r103_*` |
| R104 a group with a device that needs the phone | fixed | The group needs the phone when any member does, at any level: by its row, R01, the owner's `feeds` or the house's list | `test_r104_*` |
| R105 two missing tests | tests added | The code was right | `test_r105_*` |
| R106 an unconfirmed awning after a refused reload | fixed | Its row is kept, as a security row | `test_r106_*` |
| R107 camera words | fixed | "Baby's monitor" and "Baby room monitor" count for a plug; `8link`, `cámara` and small capitals are read as camera words; Hikvision and Dahua are marked "also plugs" | `test_r107_*` |

### How long the event loop was held

Quiet machine (load under 3), the real app, a stop sent in the middle. Three runs each; the longest hold, and in brackets
the longest time until the stop was obeyed. 80 ms are allowed.

| A question about a room | Before | After |
|---|---|---|
| 1,000 devices in one room | 1,295 ms (1,312) | 16 ms (19) |
| 1,000 devices in 12 rooms | 145 ms (164) | 25 ms (28) |
| 500 devices in 6 rooms | 59 ms (78) | 25 ms (26) |
| 300 devices in one room | 119 ms (137) | 24 ms (27) |

The re-checker measured 2,072, 125, 119 and 136 ms for the time until the stop. The largest accepted inputs, six tables
(short names in 1 room and in 12, long Arabic names, everything at its limit at once, scenes in scenes, all with one
name), English and Arabic, are below. "Before" is the worst of three of these tables.

| Step | Before | After |
|---|---|---|
| "Turn off this room", and "the lights of this room" | 7,948 ms | 19 ms |
| A device's id together with a room | 7,192 ms | 64 ms |
| Every id of the table in one call | 179 ms | 37 ms |
| A guest is refused, with the list of what a guest may use | 461 ms | 2 ms |
| The `[house]` line, first time after a load | not measured | 18 ms |
| A reload, good file | 213 ms | 24 ms |
| A reload, refused file | 224 ms | 27 ms |
| A new device list put in force | not measured | 58 ms |
| The start of the app (the house files are read in a thread there too) | 222 ms | 54 ms |

- The files now take longer in all: the largest reload is ready after 0.8 to 1.9 s (before: under 0.3 s), because its
  thread gives way every few rows. Until then the old table is in force. A start with the largest table takes 1.0 to
  2.1 s instead of 0.2 to 0.4 s. With a small table (64 rows) the reading takes 18 ms instead of 7 ms.
- These figures are with the garbage collector set as the app sets it at the end of its start (`gc.freeze`). Without that
  step, in a bare test program, one full collection added up to 80 ms, and 91 ms was seen once.
- The robot's own computer may be slower. The figures need the robot.

**Correction.** The table of fix round 1 said of the largest accepted tables: "worst step 59 ms". That was wrong: it did
not contain a question about a room with many devices, nor a reload in the running app. The figures above replace it.

Limits: those of fix round 1 hold (750,000 bytes, 1,000 device rows, 250 devices in one scene or group, 5,000 in all);
at these the holds are under 80 ms, so none was lowered. There is no limit of its own for one room: a room may hold all
1,000 rows. New: at most 1,000 money servers, in the product's door only. A file over a limit is refused whole.

### The spelling of tool names (R102)

- For the robot's own tools, "Memory", "Recall", `mcp__memory` and `mcp__memory__recall` all mean the same tool. Such a row
  counts when it is stricter than what is in force. An "allow" written another way never makes anything looser.
- For every other server a "never" or a "confirm" counts however it is written; an "allow" is read exactly, as before.
- Two rows that are one tool: the product's door refuses the file ("two tool rows ... are one tool written in two ways"),
  and the in-process door takes the strictest row.
- A row for a tool that the robot's own server does not have (`memory: recal`): the product's door refuses the file, the
  in-process door ignores it, as before. A misspelt tool of an outside server cannot be known: the brain has no list.

### Every way in which a decision or a text can differ from commit 3f1b5a0

This list is for the recorded calls that are decided again.

1. **R101, text only.** The PHONE text of a question, when more than 12 devices would be listed there by whole name and
   id: 12 lines, those that are no comfort device first, and then "More devices, not named here: N" (Arabic: "أجهزة أخرى لم
   تُذكر هنا بأسمائها: N"). With 12 or fewer the text is the same word for word. The spoken question never changes.
2. **R101.** A file with over 1,000 money servers is refused (product's door).
3. **R102, stricter.** A "never" or "confirm" row for an own tool in another spelling now counts, in both doors; so does a
   "confirm" for any server in another spelling, and a row under `mcp__<server>`. The rule in the audit is then
   `connector_never` or `confirm_sensitive`.
4. **R102.** The product's door refuses a file with two spellings of one tool, or with a tool an own server does not have.
   In-process, two spellings of one tool both get the strictest answer.
5. **R103.** The product's door refuses a file with `devices` on a row that is no scene or group. When a file has several
   mistakes, the reason that is named can be this one instead of a later one. (Added in fix round 3, HOUSE-R203: in-process
   such a list is read; see point 12 of the list in fix round 3.)
6. **R104, stricter.** A call on a scene or a group with a member that needs the phone: the phone, where it was the crown.
   This also holds for reading its state, when reading that member needs the phone.
7. **R106, stricter.** After a refused reload: a cover the house's list does not bear out keeps the phone. The notice to the
   owner about a refused reload names these blinds too.
8. **R107, stricter.** A plug with "Baby's monitor", "Baby room monitor" (a word that begins with "baby" and "monitor") or
   "cámara"/"camara" in its name needs the phone. As the name of an input, app or channel, one with "camara", with an 8 for
   a b, or with small capitals that spell a camera word is not plain.
9. **R107, looser, by the lead's decision.** A plug whose only sign of a camera is "Hikvision" or "Dahua" in its name is an
   ordinary plug, unless the owner's `feeds` says otherwise. This is the only way in which
   something became looser by the call itself; a file refused for a new reason is point 14 of the list in fix round 3
   (HOUSE-R205).

Nothing else differs in what was compared:

| Set | Result |
|---|---|
| The 613 shapes | 613 of 613 the same; 578 run with no question, before and after |
| The re-checker's six sets and one of scenes in scenes, 38,908 cases | 38,470 the same, 10 stricter (6 by R107, 4 by R104), 428 other text only (400 by R101, 28 by R103), 0 looser |
| 2,800 plain calls | the same, every one |
| The `[house]` line for every table of these sets | the same |

### Other changes in the code

- `RishaApp.reload_owner_files` is now a coroutine (`await`). A later link must await it.
- `Policy.load_policy_folder` is now two halves: `prepare_policy_folder` (reads, changes nothing, any thread) and
  `apply_policy_folder` (event loop; returns None when the table or the list changed in between: prepare again).
  `Policy.replace_owner_table`, new in round 7 and called by nobody else, is gone.
- `brain/risha_brain/house_index.py` is new: the table with what is looked up in it. A row changed in place drops it.
- The frozen in-process methods keep their names, signatures and behaviour, but for points 3, 4, 6, 8 and 9 above.
- Earlier tests changed: the reloads in `test_round7_house_step.py` and `test_round7_house_fix1.py` are awaited, and
  "Hikvision" moved there from the camera names to the ordinary plugs (R107), with "Dahua plug" added.

### Left open

- The other open points of fix round 1 stay open.
- Rows for tools of the robot's body in the owner's table are accepted and never read, as before.
- Whoever builds `RishaApp` without `make_stack` still reads the files on the event loop, before it listens.
- The camera words and makers are lists: a name on no list is caught only by the owner's `feeds` answer.

### Results (all on this computer, 2026-12-22)

| What | Result |
|---|---|
| Whole brain suite, private copy, final code, quiet machine | 3,442 passed, 0 failed in 1,596 s (3,374 at 3f1b5a0); in `run_all.sh` again 3,442 passed, in 1,460 s. No speed test missed |
| New test file | 55 cases, all pass. On the code before the fix 39 of the 49 without the timing cases fail; the 10 others are the two of R105, where the code was right, and controls (what must stay as it is). The six timing cases were not run there; the first table above measures the same |
| Planted faults, each alone in a throw-away copy | 40 plants, 40 caught. One was missed in the first run (what was worked out for one device list used for another); a test was added |
| Set-up tests alone | 497 passed in 401 s |
| Persona tests and character checks | 136 passed; `validate_expressions.py`, `check_skills.py`, `evals/run.py --validate` and `--selftest`, the r7b and r8 checks and `gen_expressions.py --check` pass |
| `integration/run_all.sh`, one run | everything passed (protocol 334, persona 136, integration 76 and 76, cross-package 18, the differential test, the three brain-lost timing runs) but the brain test count in the documents, which is stale (known) |
| `spec.json` (both), `limits.json` | unchanged (sha256 7c9fa276..., 9dc2e59b...) |
| Paid model calls | none |

One slip: a search for one word over the Python files under `persona/` was run once without leaving out the unseen sets. The
ten lines it printed came from set r7 and from tests, none from the unseen sets. Every later search left them out.

## Stage S1, part A: fix round 6

Written 2026-12-22 by the SETUP lane, after part 1 of re-check 5 (S1A-R501, major, and R502 to R505, minor) and the
lead's decision N23. Done in two parts: part A with never more than 300 connections open at once, opened at no more than
50 a second, because paid measurements ran on this computer; part B, the floods, after the lead's word. Built and tested on a private copy of `robot/brain` from commit `0c59e72`. Only `risha_setup` and `tests/setup`
changed, so the whole brain suite was not run. MB is 1,048,576 bytes. All figures are on Python 3.11, the robot's version, unless
3.13 is named. Cost: USD 0.

### What was found

- **The kernel held the memory, not the program.** What the program sends and a visitor does not read waits in the system's
  kernel, about 1 MB a connection. The unit's limit counts it; the program's guard cannot see it.
- **It stayed after the connection was closed**: 113 s when the visitor's computer had gone silent, 340 s when it was there
  and did not read. So each new connection of a slow attacker added to the old ones.
- **A program that did not stop** (found here, in no re-check). When the program was told to stop while a visitor left its
  answers unread, it ran on until it was killed. The old code did that from about 400 unread requests a visitor on; with
  this round's small buffers 60 were enough. Fixed: it stops in 0.3 s.

### What changed, finding by finding

| Finding | State | What was done | Test that fails without it |
|---|---|---|---|
| S1A-R501 (major) the kernel's memory for connections drives the unit past 128 MB | fixed for every attack tried, floods included (part B below) | Small fixed kernel buffers for every connection (16 kB out, 8 kB in; the kernel takes twice that). At most 128 wait in the system's queue for a port (2,048 before). A closed connection waits at most 10 s for its visitor, at most 32 for a port, then it is cut off. The transport below TLS keeps 8 kB, not 64. At the end the program hangs up on everybody | `test_setup_review6.py`, 11 tests `test_s1ar501_*` (12 cases) |
| S1A-R502 (minor) a test left out too much | fixed | The memory test now leaves out only the table of interned names, and each connection first reads 40 answers. "Every answer kept" is caught | `test_s1ar301_a_held_connection_takes_little` |
| S1A-R503 (minor) numbers of the gate that no test held | fixed | Two tests pin the numbers, their sum (102 MB), and that port 80 tells the gate; 5 plants | `test_s1ar503_*` |
| S1A-R504 (minor) figures without a log, rates not given for each number of addresses | fixed | Design 1.7 gives each rate with its addresses. One figure without a log is measured again (part B below) | |
| S1A-R505 (minor) measured on 3.13, the robot runs 3.11 | fixed; small attacks and floods measured on 3.11 | Everything here is measured on 3.11 and tested on both. The remark on how 3.11 accepts connections is corrected in the code and in 2.9 | the TLS session test now holds on both |

### Before and after: small attacks

Each line is one run of the real program (`--fake`, loopback) of 30 to 45 s, 13 new connections a second for each port, with
a paired and unlocked owner asking all the time. "Total" is the program's highest memory (VmHWM), plus the kernel's
highest for the connections, plus its records of them. A supervisor killed the program when program and kernel together
passed 128 MB. Packets of 1,500 bytes, as on a home network; the last two lines 65,536.

| Attack | Before: kernel, total, kills | After: program, kernel, total, kills | Unlock before | Unlock after |
|---|---|---|---|---|
| 128 connections, answers unread | 62.7 MB, past 128 MB, 1 | 62.7 MB, 8.4 MB, 71.9 MB, 0 | gone after 11.6 s | kept |
| the same, a visitor with a very small window | not measured | 74.6 MB, 3.8 MB, 79.1 MB, 0 | | kept |
| both ports, answers unread | 85.9 MB, past 128 MB, 53 | 65.7 MB, 13.8 MB, 79.9 MB, 0 | gone after 6.5 s | kept |
| both ports, bodies whose last byte never comes | 0.1 MB, 65.0 MB, 0 | 64.2 MB, 0.1 MB, 65.6 MB, 0 | kept | kept |
| both ports, answers unread and data sent on | 47.6 MB, 125.4 MB, 0 | 82.2 MB, 9.4 MB, **92.8 MB**, 0 | kept | kept |
| 250 connections one after the other, answers unread | 85.7 MB, past 128 MB, 49 | 62.6 MB, 10.6 MB, 74.0 MB, 0 | gone after 15.8 s | kept |
| 65,536: answers unread | 86.0 MB, past 128 MB, 77 | 62.5 MB, 7.8 MB, 71.1 MB, 0 | gone after 3.1 s | kept |
| 65,536: both ports, answers unread | not measured | 68.8 MB, 12.8 MB, 82.9 MB, 0 | | kept |

- **How it was counted.** This computer's kernel counts program and connections apart, the robot's counts them together. So the
  common limit was played by the supervisor, which looks every 10 ms. Besides, the kernel itself limited the program to 112 MB,
  with 16 MB set aside for the connections: it never had to act (both ports unread, and both ports with bodies).
- **Several runs.** Where a line ran more than once, before and after the last change (the stop), each number is the highest seen,
  so the parts need not add up to the total.
- **The owner.** After the fix every request was answered. One run stopped the program on purpose for 12 s to fill the waiting
  queue: there one new connection and one old one ran out of time.
- **On Python 3.13** (four lines): totals of 62.3 to 83.9 MB, 0 kills.
- **A step back, corrected here.** At first a refused connection was cut off at once. An earlier test then failed now and
  then on 3.11, because the refusal reached the visitor before its own connecting was done. Refused ones now end in order.

### The owner does not pay for it in speed

Old and new code in turn, 8 rounds at 1,500 and 8 at 65,536 bytes, quiet computer, Python 3.11.

| What | Before | After |
|---|---|---|
| One visit to the page, middle of 60 (range over the rounds) | 9.5 to 11.9 ms | 9.8 to 11.8 ms |
| 200 requests on one connection, mean of the 16 rounds (range) | 138 ms (119 to 152) | 141 ms (109 to 165) |
| The largest file, 12 kB, read at 20 kB a second | 627 to 629 ms | 627 to 629 ms |

The difference is within the scatter. A slow radio link (delay) cannot be played on this computer. The largest file fits
whole into the kernel's buffer, so an answer does not wait for a round trip; a test holds that.

### Part B: the floods

Python 3.11, packets of 1,500 bytes, 150 addresses, as fast as attackers and program could unless a rate is named, 60 s
each, the last two 120 s; the same supervisor. "Total" is program, kernel's connections and their records, against 128 MB.

| Attack | New a second | Program, kernel, total | Kills | Unlock | Owner's NEW connections answered |
|---|---|---|---|---|---|
| connect and close | 10,300 | 51.5, 0.3, 53.8 MB | 0 | kept | 172 of 172 |
| handshake broken off | 6,400 | 53.3, 0.4, 54.6 MB | 0 | kept | 9 of 113 |
| handshake half open, opened again when cut | 5,500 | 52.2, 0.3, 53.4 MB | 0 | kept | 1 of 21 |
| whole first message, then held | 1,900 | 52.5, 0.3, 53.6 MB | 0 | kept | 1 of 8 |
| 16 kB first record that is never whole | 5,300 | 54.1, 1.3, 56.7 MB | 0 | kept | 1 of 16 |
| bodies held, both ports | 2,100 | 71.7, 5.0, 78.8 MB | 0 | kept | 1 of 12 |
| answers unread, both ports | 1,200 | 68.0, 8.2, 78.4 MB | 0 | kept | 1 of 10 |
| the same, 100 a second a port, the visitor does not even close | 200 | 73.6, 10.1, 85.4 MB | 0 | kept | 6 of 154 |
| answers unread and data sent on, both ports | 1,500 | 60.0, 8.1, 70.1 MB | 0 | kept | 1 of 14 |
| everything at once | mixed | 73.0, 9.2, 84.5 MB | 0 | kept | 1 of 24; again 23 of 30 |
| everything at once, held ones first | mixed | 73.0, 10.7, **86.0 MB** | 0 | kept | 1 of 18 |

- **The connection the owner already had** was answered every time in every run. In the 30 s after each attack all of the owner's
  new connections were answered.
- **The highest total of the round stays 92.8 MB**, from part A: slower attackers keep more places full.
- The code before this round, same floods: answers unread 87.0 MB (kernel 29.8), with data sent on 96.9 MB (kernel 38.9),
  0 kills. The slow attack of part A was its weak spot, not the flood.
- Another engineer's whole test run was on during the matrix's start; the runner waited 30 minutes and then went on.

**The waiting queue: the lead decided the rule** (the longest of five lengths that keeps the unit within 100 MB with both
queues full). One waiting connection costs the kernel at most 20 kB of data and 2.7 kB for its record. With 128 the
worst total is 98.5 MB, with 256 it is 104 MB: 128 stays. This computer's kernel does not charge waiting connections to the unit until they
are taken (measured: 0 MB); counted that way every length would pass. The rule counts them, because the memory is the
robot's all the same: two queues of 2,048 are 90 MB. A test measures the cost and holds the rule. The price:

| Queue | Worst total by the rule | Owner's new connections answered, handshakes broken off | half open |
|---|---|---|---|
| 128 (chosen) | 98.5 MB | 9 of 113, 10 of 134, 14 of 114, 10 of 113 | 1 of 21, 0 of 26, 1 of 30 |
| 256 | 104 MB | 37 of 149, 27 of 126 | not run |
| 512 | 115 MB | 46 of 149, 55 of 134 | 1 of 45, 1 of 37 |
| 1,024 | 138 MB | 80 of 148, 93 of 146 | 1 of 62, 1 of 21 |
| 2,048 (before) | 183 MB | 127 of 158, 132 of 157, 143 of 167 | 1 of 27, 1 of 22, 1 of 26 |

A longer queue helps only against this one attack; one who leaves handshakes half open instead keeps the owner out at every length.
Everything at once with 256: 86.5 MB, 0 kills, 24 of 33 answered, where 128 had 84.8 MB and 23 of 30 the same hour.

**Silent connections, measured again** (S1A-R504). 128 addresses, 25 s for each rate, the owner opens 4 at once. Connections that
say nothing at all, at 25, 50, 100, 300, 700 and 1,400 new ones a second: 196 of 196 answered at every rate. Connections that finish
their handshake and then say nothing: 196 of 196 at 25 a second, 136 of 196 at 100, 62 of 200 at 300, 56 of 196 at 700. When
the phone already holds a connection from the same address, as a real one does, fewer: 93 of 200 at 100, 14 of 200 at 300, 5 of 200 at 700,
because the address that holds the most goes first. The code before this round gave the same (136 and 53 of 196 at 100 and 700; 92 of 200 at 100), so this
is not new; it was not written down before, and now is in design 1.7. (That pass also had 1 to 3 refusals a run for connections that
say nothing: the probe itself sent 5 requests at once from one address, where 4 are allowed.)

### Results of the end checks (final code)

| What | Result |
|---|---|
| All of `tests/setup` at the end of part B, Python 3.11 | 511 passed, 0 failed in 426 s, none left out |
| The same, Python 3.13 | 511 passed, 0 failed in 419 s, none left out |
| Planted faults of this round at the end, both Pythons | 22 of 22 caught on each; 184 plants in all |
| The 2 tests with 600 and 2,000 connections, and their 2 plants | 3 of 3 runs passed and both caught, on each Python |
| Browser check with all its parts, E2E-07 included | 12 of 12 passed |

The lines below are from part A. After it only a remark in `config.py`, one test and two plants were added.

| What | Result |
|---|---|
| `tests/setup` on Python 3.11 | 508 passed, 0 failed in 428 s |
| `tests/setup` on Python 3.13 | 508 passed, 0 failed in 419 s |
| Left out of both, for part B | 2 tests, which open 600 and 2,000 connections |
| Planted faults, Python 3.11 | 182 plants (162 earlier, 20 new). 2 left for part B (their tests open 600 and 2,000 connections). Of the other 180, 178 caught, 0 baseline failures. The 2 not caught break the store of TLS sessions, and this Python 3.11's OpenSSL keeps no sessions, so nothing can go wrong there; both are caught on 3.13 |
| Planted faults, Python 3.13 | the 20 new ones and those 2: 22 of 22 caught |
| Browser check (Chromium), program on 3.11 | 10 of 10 passed; E2E-07 opens about 800 connections: part B |

The burst test of round 5 now sets the waiting queue back to 2,048 for itself, so that all its 600 can wait; what it asks
for is unchanged. It is one of the two tests left for part B.

### Correction to "Set-up core: fix round 5"

The table "Besides the matrix" there gives silent connections "80 of 80 answered at each of the six rates". Its log was
not kept (S1A-R504). The figures of part B above take its place. The flood figures of that round
were taken on Python 3.13 and without the kernel's memory.

### Left open

- A written limit, as before: a device with 150 addresses keeps most of a paired phone's NEW connections out while it goes on.
- These are figures of what was tried, not a proof for every attack.
- Needs the robot: the size at rest there, and one run under its own limit, which counts program and kernel together.

## The house step, brain side: fix round 3

Date: 2026-12-22. This closes HOUSE-R201 to HOUSE-R205, the last section of `CHECK-HOUSE-7.md`. No paid model call was made.
The code before this round is commit b34c92c. No decision about any recorded call changed.

### The findings

| Finding | State | What was done | Test (`brain/tests/test_round7_house_fix3.py`) |
|---|---|---|---|
| R201 the question does not name the lock | fixed | A call that reaches many devices says what it does to the locks, doors, alarms and cameras known there; the phone lists them first | `test_r201_*` |
| R202 a call with very many ids holds the loop | fixed | A house call that names more than 100 devices is refused whole, with what to do instead. A name or room written twice is read once | `test_r202_*` |
| R203 `devices` on a switch row, in-process | record corrected | The code stays; the two sentences of fix round 2 are corrected in place, and a test holds the behaviour | `test_r203_*` |
| R204 a "never" written with the full tool name | fixed | `mcp__<server>__<tool>` is read as that tool of that server | `test_r204_*` |
| R205 the list of differences was short by one case | fixed | Point 14 below; the notice now says that the owner's own rows are not in force | `test_r205_*` |

### What the owner is told (R201)

`house_reach.reached` works out which devices a call may reach: the owner's table and the house's fresh list together, with
the members of scenes and groups. The decision and the text both use it, through `Policy._read_and_reach`. A device is told
when the call unlocks, disarms, opens or toggles it, when it is a camera or a plug that feeds one, or when the owner's table
makes it a security device. A lock that is locked or a door that is closed is not told as a danger.

"Turn off every device in Hall", the four cases of the check:

| Case | English | Arabic |
|---|---|---|
| The list has a lock in the room | I'll turn off every device in Hall; this unlocks the Front door, and can't be undone. | سأطفئ كل جهاز في «Hall»، وهذا يفتح قفل «Front door» بلا رجعة. |
| A list or table without such a device | I'll turn off every device in Hall; this may unlock, disarm or open, and can't be undone. (as before) | سأطفئ كل جهاز في «Hall»، وقد يفتح ذلك قفلًا أو بابًا أو يوقف إنذارًا بلا رجعة. (as before) |
| No list, the lock is in the owner's table | as the first | as the first |
| 15 locks and 10 lamps | I'll turn off every device in Hall; this unlocks 15 locks, and can't be undone. | سأطفئ كل جهاز في «Hall»، وهذا يفتح 15 قفلًا بلا رجعة. |

The way to answer follows, unchanged. On the phone, straight after the question: "This unlocks Front door (lock.front_door)";
in the last case 12 such lines, "And 3 more locks, not named here", and further down "More devices, not named here: 10".

- The limit of 30 words holds. The forms are tried from the fullest: the one name, or the count of each kind; the gravest
  kind and how many more; the gravest kind "and more"; only how many. No sentence is longer than its limit or than it was.
- "May" is said where the call does not fix it: a toggle, a scene, a floor, a label, an area id, a kind of device the reader
  cannot limit, or a room that only one of table and list gives.
- "All" beside a plain verb is now read with that verb for the text ("lock all" unlocks nothing); it stays a phone question.

### The number of R202

The longest hold for a table of 1,000 strict devices with a list of 1,498 others, worst of five each, in ms:

| Names in the call | Fresh list | No table | List too old |
|---|---|---|---|
| 200 | 60 | 38 | 79 |
| 100 | 30 | 18 | 42 |

So the number is 100. With 101 or 1,000 ids the refusal takes 1 to 3 ms (before: 68 to 140 ms for 1,000).

### How long the event loop was held

Quiet machine, the real app, a stop sent in the middle, the re-checker's six largest tables. 80 ms are allowed.

| Step | Longest hold |
|---|---|
| Any question, English or Arabic (room, name, id with a room, all, floor, label, area id, scene) | 42 ms |
| A reload, good or refused; twelve questions during a reload | 45 ms |
| The start of the app | at most 78 ms in 15 of 16 starts, **82 ms once** |

The start did not get slower: seven starts each, in turn, gave 56 to 78 ms now and 56 to 74 ms before this round (same
table). (Corrected in the closing change below, HOUSE-R307: the start's hold is 59 to 82 ms, with any table, and it is the
start's own last memory clean-up.)

### Every way in which a decision or a text can differ from commit 3f1b5a0, continued

Points 1 to 9 stand in fix round 2.

10. **R201, text only.** A question for a call that reaches many devices (a room, area id, floor, label, scene, group,
    everything, several devices, or nothing named), when a strict device is known there: the general warning gives way to what
    happens to that device, a mild form for such a room becomes the warning form, and the phone text gets the lines above.
    With no such device known not one character changes.
11. **R202, stricter.** A house call that names more than 100 devices is refused (rule `house_too_many`), at both doors.
12. **R203, stricter.** In-process, a `devices` list on a switch, light, fan, player or cover row is read: where the row
    itself is a crown question, a member that needs the phone makes it the phone's. (At 3f1b5a0 it was not read.) A row the
    owner calls comfort is NOT made stricter by such a list, as at 3f1b5a0. The product's door refuses the file.
13. **R204, stricter.** A "never" or "confirm" with the full tool name counts, at both doors. The product's door refuses a
    file in which it names another server's tool, or in which the same tool also stands in its short form; in-process the
    strictest row wins. An "allow" written so makes nothing looser.
14. **R205, can be looser.** A file that 3f1b5a0 accepted and that is now refused (R102, R103, R204, or over 1,000 money
    servers) puts none of its rows in force. At a start there is nothing older to keep, so its "never" and shop rows are lost
    until the file is corrected. This was decided for every refused file (U7-05).
15. **R205, text only.** The notice about a refused table says that it is so "until the file is corrected", at a start also
    that the owner's own rows, "never" rows, shops and banks among them, are NOT in force; and it says so in Arabic too.

| Compared with b34c92c | Result |
|---|---|
| The 41,708 earlier cases | 0 decisions differ, 0 looser. 4,408 spoken texts changed, 325 others on the phone only; every one reaches a known strict device. 36,975 are the same, word for word |
| 24,000 new random cases | 0 decisions differ; 3,621 spoken and 293 phone texts changed, each with a known strict device |
| Length of the spoken text | none longer than 30 words that was not so before (22 were, for a name that must be said whole) |
| The 613 shapes | 613 of 613 the same, decision and question, against 3f1b5a0 too; of the wider 2,558 no decision differs, 191 questions do, each with a known strict device |
| The `[house]` line for every table | the same |

**For whoever decides recorded calls again:** build the request with `Policy.confirm_request(tool, args, decision)`, or go
through `authorize`. A `ConfirmRequest` made by hand has no strict devices and gives the text of before this round.

### New Arabic texts, for the native review

| Key in `confirm_text.TEXT` | English | Arabic |
|---|---|---|
| `undo_strict` | `this {what}, and can't be undone` | `وهذا {what} بلا رجعة` |
| `strict_and` | `, ` | ` و` |
| `strict_and_last` | ` and ` | ` و` |
| `strict_and_more` | `{what} and more` | `{what} وغير ذلك` |
| `strict_unlock` | `unlocks {what}` | `يفتح {what}` |
| `strict_may_unlock` | `may unlock {what}` | `قد يفتح {what}` |
| `strict_disarm` | `disarms {what}` | `يوقف {what}` |
| `strict_may_disarm` | `may disarm {what}` | `قد يوقف {what}` |
| `strict_open` | `opens {what}` | `يفتح {what}` |
| `strict_may_open` | `may open {what}` | `قد يفتح {what}` |
| `strict_show` | `shows {what}` | `يعرض {what}` |
| `strict_may_show` | `may show {what}` | `قد يعرض {what}` |
| `strict_save` | `saves a picture from {what}` | `يحفظ صورة من {what}` |
| `strict_may_save` | `may save a picture from {what}` | `قد يحفظ صورة من {what}` |
| `strict_may_camera` | `may show or turn off {what}` | `قد يعرض أو يطفئ {what}` |
| `strict_off` | `turns off {what}` | `يطفئ {what}` |
| `strict_may_off` | `may turn off {what}` | `قد يطفئ {what}` |
| `strict_on` | `turns on {what}` | `يشغّل {what}` |
| `strict_may_on` | `may turn on {what}` | `قد يشغّل {what}` |
| `strict_may_change` | `may change {what}` | `قد يغيّر {what}` |
| `strict_read` | `reads the state of {what}` | `يقرأ حالة {what}` |
| `strict_may_read` | `may read the state of {what}` | `قد يقرأ حالة {what}` |
| `strict_reach` | `reaches {what}` | `يصل إلى {what}` |
| `strict_dev_lock` | `{device}` | `قفل {device}` |
| `strict_dev_alarm` | `{device}` | `الإنذار {device}` |
| `strict_dev_camera` | `{device}` | `الكاميرا {device}` |
| `n_lock_1` | `1 lock` | `قفلًا واحدًا` |
| `n_lock_2` | `2 locks` | `قفلين` |
| `n_lock_few` | `{n} locks` | `{n} أقفال` |
| `n_lock_many` | `{n} locks` | `{n} قفلًا` |
| `n_door_1` | `1 door` | `بابًا واحدًا` |
| `n_door_2` | `2 doors` | `بابين` |
| `n_door_few` | `{n} doors` | `{n} أبواب` |
| `n_door_many` | `{n} doors` | `{n} بابًا` |
| `n_alarm_1` | `1 alarm` | `إنذارًا واحدًا` |
| `n_alarm_2` | `2 alarms` | `إنذارين` |
| `n_alarm_few` | `{n} alarms` | `{n} إنذارات` |
| `n_alarm_many` | `{n} alarms` | `{n} إنذارًا` |
| `n_valve_1` | `1 valve` | `صمامًا واحدًا` |
| `n_valve_2` | `2 valves` | `صمامين` |
| `n_valve_few` | `{n} valves` | `{n} صمامات` |
| `n_valve_many` | `{n} valves` | `{n} صمامًا` |
| `n_blind_1` | `1 blind` | `ستارة واحدة` |
| `n_blind_2` | `2 blinds` | `ستارتين` |
| `n_blind_few` | `{n} blinds` | `{n} ستائر` |
| `n_blind_many` | `{n} blinds` | `{n} ستارة` |
| `n_camera_1` | `1 camera` | `كاميرا واحدة` |
| `n_camera_2` | `2 cameras` | `كاميرتين` |
| `n_camera_few` | `{n} cameras` | `{n} كاميرات` |
| `n_camera_many` | `{n} cameras` | `{n} كاميرا` |
| `n_device_1` | `1 security device` | `جهازًا أمنيًا واحدًا` |
| `n_device_2` | `2 security devices` | `جهازين أمنيين` |
| `n_device_few` | `{n} security devices` | `{n} أجهزة أمنية` |
| `n_device_many` | `{n} security devices` | `{n} جهازًا أمنيًا` |
| `n_reach_1` | `1 security device` | `جهاز أمني واحد` |
| `n_other_1` | `1 more security device` | `جهاز أمني آخر` |
| `n_other_2` | `2 more security devices` | `جهازين أمنيين آخرين` |
| `n_other_few` | `{n} more security devices` | `{n} أجهزة أمنية أخرى` |
| `n_other_many` | `{n} more security devices` | `{n} جهازًا أمنيًا آخر` |
| `phone_strict` | `This {what} ({id})` | `هذا {what} ({id})` |
| `phone_strict_more` | `And {n} more {kinds}, not named here` | `وأخرى لم تُذكر هنا بأسمائها ({kinds}): {n}` |
| `kinds_or` | `, ` | `، ` |
| `kinds_or_last` | ` or ` | ` أو ` |
| `kind_lock` | `locks` | `أقفال` |
| `kind_door` | `doors` | `أبواب` |
| `kind_alarm` | `alarms` | `إنذارات` |
| `kind_valve` | `valves` | `صمامات` |
| `kind_blind` | `blinds` | `ستائر` |
| `kind_camera` | `cameras` | `كاميرات` |
| `kind_device` | `security devices` | `أجهزة أمنية` |
| `AR_NUMBER_WORDS_F` (3 to 10, feminine noun) | | ثلاث، أربع، خمس، ست، سبع، ثماني، تسع، عشر |
| `session.REFUSED_NOT_IN_FORCE` | Your own rows, the tools you marked never and your shops and banks among them, are NOT in force until then: what the file says of them I can't know until it is repaired. | لا أستطيع استخدام ملف إعدادات منزلك وأدواتك، لذلك لا يسري أي من إعداداتك، ومنها الأدوات التي منعتها منعًا تامًا ومتاجرك وبنوكك، إلى أن يُصحَّح الملف. |
| `session.REFUSED_KEPT_AR` | (the English says it already) | لا أستطيع استخدام ملف إعدادات منزلك وأدواتك، لذلك لا يسري شيء منه إلى أن يُصحَّح. بقيت من إعداداتك السابقة أشدّها فقط، ومنها الأدوات التي منعتها منعًا تامًا. |

No Arabic text of before was changed. The numbers 3 to 10 with a masculine noun use the words that were there.

### Other changes in the code

- `brain/risha_brain/house_reach.py` is new. `ConfirmRequest` has a new last field, `strict`, empty by default.
- New in `Policy`: `strict_reach`, `confirm_request`. `_all_members`, private and new in fix round 2, is gone.
- No earlier test was changed.

### Left open

- The house's list has no floors and no labels, so such a call names every strict device known, with "may".
- A plug that only the house's list knows, with no camera word in its name, cannot be known to feed a camera.
- When one strict device is known, the question no longer says that there may be others that the brain does not know.
  (Closed by the closing change below.)
- A cover with no known kind, or a garage or gate, is counted as a "door"; its own name is on the phone.
- A call for one device whose name another device may answer keeps the general warning.
- In-process only: a comfort switch with a lock in its `devices` list is still not asked about (point 12).
- The other open points of fix rounds 1 and 2 stay open.

### Results (all on this computer, 2026-12-22)

| What | Result |
|---|---|
| Whole brain suite | 3,509 passed, 0 failed in 1,656 s (3,442 at b34c92c), final code, private copy with the set-up core of commit 96dc30f, whose tests are in it. It ran as a step of `run_all.sh`, once. No speed test missed |
| Set-up tests alone, with the set-up core of commit 46e0ecb | 510 passed in 424 s |
| New test file | 67 cases, all pass. Of its first 64, 59 fail on the code before the fix; the 5 others are those of R203, where the code was right. The 3 added later came from the planted faults |
| Planted faults, each alone in a throw-away copy | 26 plants, 26 caught. In the first run 5 were missed: tests were added for four, and the fifth showed a needless piece of code, which was removed |
| Persona tests and character checks | 136 passed; `validate_expressions.py`, `check_skills.py`, `evals/run.py --validate` and `--selftest`, the r7b and r8 checks and `gen_expressions.py --check` pass |
| `integration/run_all.sh`, one run | everything passed (protocol 334, persona 136, integration 76 and 76, cross-package 18, the differential test, the three brain-lost timing runs) but the brain test count in the documents, which is stale (known) |
| `spec.json` (both), `limits.json` | unchanged (sha256 7c9fa276..., 9dc2e59b...) |
| Paid model calls | none |

## The house step, brain side: closing change

Date: 2026-12-22 and 23. This closes HOUSE-R301 to HOUSE-R308, the last section of `CHECK-HOUSE-7.md`. No paid model call was
made. The code before this change is commit 4d0873a.

### The rule: named, and the general warning unless everything is known

The general warning ("may unlock, disarm or open") is left out of a question only when `house_reach.whole_reach_known` is
true: the house's fresh list holds every room and every device the call reaches, and nothing reached is a script, an
automation, a button, or a scene or group whose devices the list does not tell. In every other case the known strict devices
are named and the warning stays beside them. A question that reaches no known strict device is word for word what it was.

| Case | English | Arabic |
|---|---|---|
| Room on: a garage door, and a scene whose devices are not known | I'll turn on every device in Hall; this opens the Garage door and may unlock others, and can't be undone. | سأشغّل كل جهاز في «Hall»، وهذا يفتح «Garage door» وقد يفتح قفلًا أو بابًا آخر أو يوقف إنذارًا بلا رجعة. |
| Room off: one lock, known from the owner's table only, no list | I'll turn off every device in Hall; this unlocks the Front door and may unlock others, and can't be undone. | سأطفئ كل جهاز في «Hall»، وهذا يفتح قفل «Front door» وقد يفتح قفلًا أو بابًا آخر أو يوقف إنذارًا بلا رجعة. |
| Room off: one lock, a fresh list, nothing unknown | I'll turn off every device in Hall; this unlocks the Front door, and can't be undone. | سأطفئ كل جهاز في «Hall»، وهذا يفتح قفل «Front door» بلا رجعة. |

On the phone, after the lines of the strict devices and before anything else, the first two cases have: "This may also unlock,
disarm or open others that I don't know of". The clause is "may unlock, disarm or open others" where the 30 words allow it.
Where the names and the clause do not fit, the kinds are counted; where no form fits, the general warning stands alone, as at
b34c92c, and the phone has the names.

### The findings

| Finding | State | What was done | Test (`brain/tests/test_round7_house_fix4.py`) |
|---|---|---|---|
| R301 what a scene or a script may unlock is hidden by a named device | fixed | The rule above. For each device both ways are kept (directly; through a scene) and the graver is told | `test_r301_*` |
| R302 several named devices | fixed | "I'll unlock the Front door and 2 more; this unlocks 1 lock and disarms 1 alarm, and can't be undone." One strict device beside lamps reads as before: the sentence names it | `test_r302_*` |
| R303 a device with members | fixed | A device that has members in the house's list is a wide call, by id or by name, also when only the list knows it | `test_r303_*` |
| R304 a read looser than at b34c92c | fixed | Inner scenes are followed for a read too | `test_r304_*` |
| R305 the safe direction told as a danger | fixed | A service of one kind of device tells that kind alone. What is surely unlocked, disarmed or opened comes first, then what may be, then the rest | `test_r305_*` |
| R306 eight planted faults not caught | fixed | Seven are caught now. The eighth ("a scene's effect said as sure") changes nothing one can see: the way through a scene is never sure before that line is reached | `test_r306_*` |
| R307 the start's hold | record corrected | See below | none |
| R308 `timers__set_timer` | fixed | `<server>__<tool>` is read as `mcp__<server>__<tool>` is. With another server's name in front the product's door refuses the file, in-process the strictest row wins | `test_r308_*` |

### The start's hold (R307)

The start holds the event loop once for 59 to 82 ms, with any table (the re-checker's starts and mine of fix round 3, on this
computer; 12 starts with this change: 54 to 73 ms). It is one deliberate full memory clean-up, the last step of
`RishaApp.start` (`gc.collect()` and `gc.freeze()` in `app/session.py`), older than this stage. It keeps later clean-ups short.
Nothing listens or moves on a person's word before the start has ended: `make_stack` (`app/stack.py`) waits for `app.start()`
as its last step, and `main` in `app/__main__.py` makes the reader of the person's words only after `make_stack` has returned.
To be measured on the robot's computer.

### Every way in which a decision or a text can differ from commit 3f1b5a0, continued

Points 1 to 9 stand in fix round 2, points 10 to 15 in fix round 3.

16. **R301, text only (changes point 10).** The general warning gives way only when everything reached is known; otherwise it
    stays beside the names, and the phone has one more line. This is so in many more questions than in fix round 3: every one
    without a fresh list, with a floor, a label or an unknown room, or with a script, an automation, a button or a scene or
    group whose devices are not known.
17. **R302, text only.** A phone question that acts on several named devices, two or more of them strict, says what happens to
    them, counted by kind, in place of "through home assistant". So does a phone question whose sentence gives a verb and
    a room or "every house device" but had no such clause ("I'll unlock every device in Entrance"). Where that has no room
    the sentence is the old one.
18. **R303, text only.** A question for one device with members in the house's list says what happens to its strict members.
19. **R305, text only.** A service of one kind of device names no device of another kind, and what is sure is said first.
20. **R308, stricter.** A "never" or "confirm" written `<server>__<tool>` counts for that tool, at both doors. The product's
    door refuses a file in which the server in front is another one that the file names or one of the robot's own. A front that
    is no known server may be part of the tool's own name: the file loads, and the row counts for both readings. A file so
    refused is point 14.

R304 takes back a difference: such a read asks for the phone again, as at b34c92c.

### New Arabic texts, for the native review

| Key in `confirm_text.TEXT` | English | Arabic |
|---|---|---|
| `strict_general` | `may unlock, disarm or open others` | `قد يفتح قفلًا أو بابًا آخر أو يوقف إنذارًا` |
| `strict_general_short` | `may unlock others` | `قد يفتح أقفالًا أخرى` |
| `phone_general` | `This may also unlock, disarm or open others that I don't know of` | `وقد يفتح هذا أيضًا أقفالًا أو أبوابًا أخرى لا أعرفها أو يوقف إنذارًا` |

The first two follow the word "and" (`و`) after a named device. No Arabic text of before was changed.

### Tests of fix round 3 whose expected text changed on purpose

All in `test_round7_house_fix3.py`; no other earlier test was changed. These cases have no list, so the warning stays.

| Test | Expected before | Expected now |
|---|---|---|
| `test_r201_the_four_cases_of_the_check`, case 3 | this unlocks the Front door, and can't be undone | this unlocks the Front door and may unlock others, and can't be undone |
| The same, case 4 | this unlocks 15 locks, and can't be undone | this unlocks 15 locks and may unlock, disarm or open others, and can't be undone (and the phone's general line after "And 3 more locks") |
| `test_r201_the_lock_is_told_in_a_room_of_any_size` | as case 3 | as case 3 |
| `test_r201_every_kind_of_wide_call` | this unlocks (may unlock) the Front door, and can't be undone | this unlocks (may unlock) the Front door and may unlock others, and can't be undone; for the scene and the group "and may unlock, disarm or open others" |
| `test_r201_a_plug_that_feeds_a_camera` | this turns off the Porch cam (the Relay 4), and can't be undone | this turns off the Porch cam (the Relay 4) and may unlock others, and can't be undone |
| `test_r201_counts_by_kind_with_their_verbs_in_both_languages` | this unlocks 2 locks and disarms 1 alarm, and can't be undone | this unlocks 2 locks, disarms 1 alarm and may unlock others, and can't be undone |
| `test_r201_the_gravest_first_and_a_toggle_is_never_said_as_certain` | the order: by gravity alone | the order: what is sure first, then by gravity (R305) |

The helper `names_the_lock` got the argument `known`; the cases with a fresh list keep their old sentence and state it.

### Left open

- A group the house made itself is counted beside its members: "All covers" with one garage door says "opens 2 doors" when the
  group's kind is not known. Both are named on the phone.
- One lock named by its id beside lamps, with no list, keeps its short sentence without the general warning: such a call
  reaches nothing but what it names.
- The other open points of fix rounds 1 to 3 stay open, but for the one marked closed there.

### Results (all on this computer)

| What | Result |
|---|---|
| Whole brain suite | @@SUITE@@ |
| New test file | 72 cases, all pass; 61 of them fail on the code before the change |
| Planted faults | the re-checker's 20: 19 caught (11 before), the 20th changes nothing one can see. My own 21, one for each part of the change: 21 caught |
| The 41,708 earlier cases | 0 looser than b34c92c, than 4d0873a and than 3f1b5a0; 0 decisions differ from the first two. Against b34c92c 3,846 spoken and 245 phone texts changed, each with a known strict device |
| The re-checker's 26,000 random cases | 0 looser than any of the three; 0 decisions differ from b34c92c, 2 are stricter than 4d0873a (R304) |
| The re-checker's 16,560 nested cases | 0 decisions differ from b34c92c (132 were looser at 4d0873a) |
| The 613 shapes | 613 of 613 the same, decision and question, against 3f1b5a0 too; of the wider 2,558 no decision differs, 209 questions do |
| Length of the spoken text | none is over 30 words that was not so before; the longest changed one within the limit has 30, in both languages |
| Longest hold | a question 49 ms, a reload or a new list 34 ms, the start 73 ms (12 starts); a stop waits at most 51 ms |
| `spec.json` (both), `limits.json` | unchanged (sha256 7c9fa276..., 9dc2e59b...) |
| Paid model calls | none |
