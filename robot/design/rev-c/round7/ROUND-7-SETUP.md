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
