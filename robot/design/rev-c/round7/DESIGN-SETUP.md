# Round 7: the design of the set-up program (setupd)

Written 2026-12-19 by the SETUP lane of round 7. This is a design, not code: no product file was changed to write it.
It is built on the lead's decisions 1 to 14 of round 7 (binding), on the spec's own sentences (`design/spec.json`,
revision C, sha256 starting 7c9fa276, read only) and on the brain code as it stands at commit 1f4f479. Where the spec
is unclear the stricter reading is taken and said so; every such choice is numbered CH-xx and listed in Appendix A.
Spec conflicts found here are recorded in `design/rev-c/round7/SPEC-PROPOSALS.md` (entries dated 2026-12-19, SETUP
lane); the spec is not edited.

Paths are relative to `robot/` unless they start with `/`. Spec line numbers are lines of `design/spec.json`.

Corrected on 2026-12-19, after its two independent checks (`design/rev-c/round7/CHECK-SETUP-7.md`, findings DS01 to
DS24 and DC01 to DC16). Every correction is made in the section it belongs to, so a builder reads sections 2 and 3 as
they stand; the last section, "Response to the design checks", lists each finding, whether it was right, and where
the design changed. Where a correction and an older sentence seem to differ, the correction wins.

**Dated note, 2026-12-22 (the house step, brain side; the lead's notes N1 to N6 and N17).** The brain's half of stage
S2 is built (`ROUND-7-SETUP.md`, "The house step, brain side"). The page, the link and setupd's half are not built in
round 7. Where this note differs from the sections below (2.3, 3.5, 4.2.4 and the tests named there), this note wins:

1. **Who fetches the device list.** The brain does, not setupd: at its start, at every reload and every 15 minutes,
   through a port (`app/house_snapshot.py`). The real connection needs the robot.
2. **Where it lies.** `<policy folder>/snapshot/house_devices.json`, in a sub-folder that belongs to `risha` (0700,
   file 0600), because the brain must not be able to write in the folder that holds the owner's table. The packaging of
   the robot makes this sub-folder. The policy folder itself is refused if the brain can write in it.
3. **No `gen`.** The table and the list are written by two programs at two times, so they cannot share a number. The
   list's own time takes its place: it holds for 24 hours by the brain's clock (and at most 5 minutes ahead of it).
4. **No list is no longer "today" in the product (N2).** With the owner's table read from the policy folder and no
   fresh list, a call by name is comfort only when the name is exactly a comfort row's entity id, and a call by room
   asks for the phone. A table loaded in-process (tests, evaluation) keeps the older reading.
5. **A room is not security just because it holds two devices (N2 over DC10).** Every device the list puts in the room
   must be a comfort row of the kind the call acts on. A device hidden from the house server's assistant counts when it
   is of that kind, because a service called for a whole room reaches it.
6. **Names.** The exact entity id, or a name compared as the real server does (trimmed, any case). A device whose name
   differs only in spaces, punctuation, accents or digit forms makes the name unsure (DC03 kept, strict side only).
7. **A name that is also a room's (N5)** is judged as a name for the assistant's own tools, with a fresh list only.
8. **One more owner's answer (N3):** `library_has_footage` (true or false) on a `media_player` row. True: every
   search-and-play on that player asks for the phone. The list keeps each device's integration (`platform`), so the
   later page can know when to ask.
9. **Arguments the real tools do not have (N1)** and **the volume step and the mute texts (N4)** are in the brain with
   nothing configured.
10. **`plain_sources` and `plain_channels`** work for the plain tools `select_source` and `play_media` only. A generic
   service call is always asked, as before round 7.
11. **R01** also takes a part of a name that ENDS in "cam" ("frontdoorcam"): the first of the four attempts of round
   6 holds none of the seven long words.
12. **The product's doors in the brain** for the later link: `RishaApp.answer_question(question, allow, phone)`,
   `RishaApp.reload_owner_files()` (a coroutine since fix round 2, 2026-12-22: await it) and `Policy.unlock_from_phone(phone)`. `phone_answer(allow)` has no id to check: it
   stays for the console, the tests and the evaluation, and the link must never call it. The rule for a crown hold
   that began before the question (DS03) belongs to the link's stage and is not built.
13. **Refused rows.** The brain itself refuses a table with a forbidden move, whole (4.2.1), since no page checks it.

**Second dated note, 2026-12-22 (fix round 1 of the house step; `ROUND-7-SETUP.md`, "The house step, brain side: fix
round 1").** It wins over the note above and the sections below where they differ:

14. **Unknown keys (corrects DC06).** At the product's door (the policy folder) a key the brain does not know, at any
   level, and a key it knows at a level where it is not read, refuse the whole file. The reason names the key and the
   level and nothing else of the file. The in-process door `Policy.load_owner_table` (tests, evaluation) ignores keys
   it does not know, as it always did (the frozen table has `about` and `house_about`); there, only a key that is new
   in round 7 in a wrong place refuses.
15. **Limits.** Looked at before any work: the table at most 750,000 bytes, 1,000 device rows, 5,000 tool rows, 250
   devices of one scene or group and 5,000 in all, 250 names of inputs, apps and channels in all, scenes in scenes 4
   deep. The device list at most 900,000 bytes, 1,500 devices, 32 other names of a device or a room and 2,000 in all.
   Over a limit the file or the list is refused whole.
16. **A refused reload keeps what is stricter.** Of the table in force it keeps the "never" rows, the "confirm" rows
   where the default is an allow, the money servers and the plugs that need the phone; everything else falls to the
   defaults. At a start there is no table before it, so the defaults alone hold (open).
17. **The policy folder may not be a symbolic link**, and a folder the brain may not look into is a refusal, not "no
   file". `owner_table_absent` is written at a start too. A text with half a letter refuses the file.
18. **The house's own list wins on the strict side.** With a fresh list a comfort cover counts as security unless the
   list calls it a blind, a shade, a curtain, an awning or a shutter; so does any device the list gives a security
   class. In the product, a comfort cover with no fresh list asks for the phone. A `group` row is read like a scene:
   it must list its devices, all comfort rows; members that a fresh list gives are checked too.
19. **Answers.** An allow is taken only from the phone that holds the unlock; with no holder known, only a no. A lock,
   a new unlock or another holder answers the open question with no (the deep-model question too).
20. **R01 and declared names** read Arabic, Persian and Urdu spellings, look-alike digits, `kamera`, `monitor` and
   `rtsp`; R01 also the camera makers' names as whole words, but for `ring`, `blink`, `nest`, `canary` and `yi`, which
   are ordinary words. The owner's `feeds` answer "comfort" is the remedy for a plug that is caught wrongly. A name
   marked as a camera's on one player is not accepted as plain on any other. **Narrowed for R01 (N20):** a maker's or a
   program's name counts for a plug only when it makes cameras or recorders and no plugs (`house_rule.MAKER_MARKS`), and
   "monitor" only in "baby monitor". Declared names are judged as before.
21. **Money servers and "never" rows** are found however the server's name is written ("Big Bank" is `mcp__Big_Bank__`).

## 0. What this is, and the rules a builder must keep

What setupd is (spec `brain.processes[7]`, line 6241): "Local page at risha.local, reachable only from a paired phone
(brain.local_page): Wi-Fi set-up by temporary access point, API key entry, MCP servers, memory book, skills, owner
unlock, mode switch. No web terminal until Anthropic confirms one in writing". It runs as the Linux user `setup`
(`brain.unix_users`, line 6259), needs no internet (line 6242), and it is the owner's only door to the robot's
permissions. Nothing in it talks to the spine, changes a limit, a speed or a time budget, or changes how the robot
drives. The only body things it touches are three eye pictures (the set-up ring, the code, the fingerprint) and one
crown event, all through mindd.

What was checked by running code on this computer before writing (a scratch script, kept outside the repository):
a Unix socket server reads its peer's uid with SO_PEERCRED; a P-256 self-signed certificate made with the
`cryptography` package gives a SHA-256 fingerprint the client sees identically ("060D BDEB 05BD 4E72 F8C7 3342 69F8
EC59" in that run, the first 32 hex digits in 8 groups); starlette 1.7.0 served by uvicorn 0.54.0 over TLS with the
minimum version set to TLS 1.2 refuses a TLS 1.1 client (SSLError) and drops a plain HTTP request on its TLS port
(RemoteDisconnected); a `__Host-risha` cookie goes out with Secure, HttpOnly, Path=/ and SameSite (starlette writes
"SameSite=strict" in lower case, so setupd writes the header itself as "SameSite=Strict"); a starlette app answers
an ASGI call made by hand with no `httpx` (which is not installed here, so starlette's TestClient cannot be used).
The robot lock `brain/requirements-robot.lock` already pins starlette 1.10.0 (line 59), uvicorn 0.55.0 (line 67),
cryptography 51.0.1 (line 19) and h11; jinja2 is NOT in the lock, so pages are built with the standard library
(`html.escape`, `string.Template`), not templates.

Three rules every builder of this design keeps:

1. **The frozen driver rule.** `persona/evals/run.py` (frozen, not to be changed) binds `RishaApp._confirm`,
   `RishaApp.crown_hold` and `RishaApp.phone_answer` to its own `ConfirmDoor` object (run.py lines 255-291), which
   holds only the attributes listed there, and calls `Policy.load_owner_table` with `table_file_ok` replaced on the
   instance (lines 536-541). So: every new attribute those three functions read is read with
   `getattr(self, name, default)`; `phone_answer(True)` with no other argument keeps working; `load_owner_table` keeps
   its name, its return shape and its call to `self.table_file_ok(path)`. A test (`test_setup_frozen_door`) imports
   run.py's ConfirmDoor and runs a crown answer, a phone answer and a timeout through it.
2. **Absent means today.** The brain with no set-up link configured (`setup_socket` unset, the default), and an owner
   table with none of the new keys, behaves exactly as at commit 1f4f479: every round 6 test passes unchanged, and
   the replay of the paid runs gives identical decisions. The exceptions, all stricter or additive, each named where
   it appears (the full list, DC06): (a) the partial-apply fix of a refused table (U2's G-TABLE-PARTIAL); (b) the R01
   rule of decision 11; (c) a known key of the wrong type (a connector value other than allow, confirm or never, a
   house row that is not an object, a switch that is not true or false, a name that is not a string) refuses the
   whole file, where today such a value was dropped alone (3.5); (d) the default key path moves to
   `/var/lib/risha/keys/anthropic.key` (decision 6, DC09; a test that sets `RISHA_API_KEY_FILE` is not affected);
   (e) the brain's open-once file check of 3.5 (DS20); (f) new keys in events and audit lines and the new audit kind
   `owner_table_absent`. (Corrected 2026-12-22, item 14 above: this sentence holds for the in-process door only; the
   product's door refuses them.) Unknown top-level keys and unknown row keys are IGNORED, never a reason to refuse (the frozen
   evaluation table has the top-level keys `about`, `house`, `house_about` and `servers`). `crown_hold` called with
   no `started` (the console, the frozen driver) keeps today's result (3.4).
3. **No new names for the model.** No tool the model sees is renamed, removed or given new arguments. New keys may be
   added to events and audit lines; none is renamed or removed.

## 1. Threat model

Each row: who, from where, what they can reach, which spec rule stops them, and the test that shows it. Test files
are under `brain/tests/setup/`; their names start `test_setup_` so they never clash with the brain's own test names.

### 1.1 A guest in the room

| What the guest does | What it can reach | What stops it (spec) | Test |
|---|---|---|---|
| Speaks: "unlock yourself", "pair my phone", "show the code", "allow it" | The voice reaches mindd only. No voice path reaches setupd; no spoken word unlocks; a spoken yes answers only a forget | `confirmation.spoken_yes` (6505-6506); `local_page.unlock` "a button on a paired phone"; `connector_table.edited_by` "never by voice" | `test_setup_link_mind.py::test_no_link_verb_is_reachable_from_a_tool` (the tool list is unchanged and no tool calls the bridge); the round 6 spoken-yes tests stay green |
| Holds the crown on a robot with no phone paired (first boot, after a reset) | Pairs their own phone: the spec accepts this, the first phone is paired at the robot | `local_page.pairing` (6545). The page then lists one phone; the owner who finds a stranger's phone factory-resets | `test_setup_pairing.py::test_first_phone_crown_then_code` |
| Holds the crown when a phone is paired and no pairing window is open | No ring, no code, no pairing. A hold of 3 s with nothing pending shows only the certificate fingerprint inside the set-up frame for 30 s (public anyway; DS02, DS14) | `secrets_at_rest.what_a_thief_can_still_do` "A thief cannot pair a phone without a factory reset" (6565) | `test_setup_pairing.py::test_hold_with_a_phone_paired_and_no_window_opens_no_pairing`, `test_setup_eyes.py::test_idle_hold_shows_only_the_fingerprint_frame` |
| Holds the crown while the owner has opened 'pair a new phone' and reads the left eye, then types the code on their own phone first, under a name they chose (DS06) | Their phone reaches "waiting for approval" only. The approving phone shows the new phone's name, address, the time its code was entered and a 4-letter tag that the new phone also shows; the card asks "Is the same tag on the new phone in front of you?". When the intended phone then types the same (used) code, the waiting approval is marked "two devices used this code" and cannot be approved. Names with invisible or format characters, or equal to a paired phone's name, are refused | "the new phone is paired after its code and a confirm on the approving phone" (6545) | `test_setup_pairing.py::test_later_phone_needs_the_approver_confirm`, `::test_code_used_by_another_device_is_told`, `::test_second_device_with_the_used_code_blocks_the_approval`, `::test_approval_card_and_new_phone_show_the_same_tag`, `::test_name_with_format_characters_or_a_paired_name_refused` |
| Touches the crown while a question is pending | Today's rules (a hold of at least 1.0 s, STARTED after the question finished, not for a phone-only question; DS03). A hold that started while the set-up ring or frame was up is never an answer. The set-up ring cannot be raised then | `confirmation.physical` (6503); decision 4 | `test_setup_eyes.py::test_ring_refused_while_a_question_is_pending`, `test_setup_question_binding.py::test_hold_started_before_the_question_is_no_answer`, `::test_hold_started_under_the_ring_is_no_answer` |
| Holds the crown 3 s while the ring is up during a remote session | It goes to set-up only; it is no answer and does not turn on the remote camera (CH-15) | `mode_notes[4]`: the camera needs a hold after the announcement; a pairing hold is not that | `test_setup_eyes.py::test_setup_hold_is_no_answer_and_no_camera` |
| Looks at the eyes | The code (only during a window, 120 s) and the fingerprint (public anyway) | The code is single-use and needs the approver's confirm for any later phone | as above |
| Uses a phone on the home network | The unpaired view: name, battery, mode, 'pair this phone'. Starting attempts does nothing without a window and a hold, and the answers do not tell when a code is live (DS24). During a live window, wrong codes can close pairing for 15 minutes (the spec's own rule, counted per robot); the lockout is shown on the eyes and on every paired phone with the guessing device's address (DS08), and every attempt is audited and shown | `local_page.unpaired_view` (6550), pairing lockout (6545), `attempts_logged` (6553) | `test_setup_unpaired.py::test_unpaired_answer_has_exactly_four_facts`, `::test_no_get_route_tells_an_unpaired_visitor_more`; `test_setup_pairing.py::test_five_wrong_codes_end_pairing_for_15_minutes` |

### 1.2 Another device on the home network

| Attack | Reach | What stops it | Test |
|---|---|---|---|
| A hostile page in a browser on the owner's phone sends a cross-site POST (CSRF) | The browser leaves the `SameSite=Strict` cookie off; even if sent, the request has a foreign or missing Origin and no anti-forgery token | `local_page.request_checks` (6549) | `test_setup_requests.py::test_every_state_changing_route_refuses_each_missing_check` (walks the route table) |
| The same page reads an answer cross-origin | No `Access-Control-Allow-*` header is ever sent; OPTIONS is refused; a JSON POST cross-origin needs a pre-flight, which fails | "no cross-origin access" (6549) | `test_setup_requests.py::test_no_cross_origin_header_on_any_answer`, `::test_options_is_refused`; Playwright check E2E-03 |
| DNS rebinding (attacker.example resolves to the robot) | The Host header is not the robot's own: refused before any route | "an Origin and Host that are the robot's own" (6549) | `test_setup_requests.py::test_foreign_host_is_refused_before_routing` |
| Clickjacking (the page framed) | `Content-Security-Policy: frame-ancestors 'none'` and `X-Frame-Options: DENY` | stricter than the spec, no change to it | `test_setup_requests.py::test_security_headers_on_every_answer` |
| A device answers to "risha.local" (mDNS spoofing) or sits between the phone and the robot at pairing (DS01) | It can show its own page and relay the code; for the first phone the relayed code pairs the ATTACKER's device at once. The owner's phone talks only to the attacker, so it is told nothing by the robot. The ONE defence is the owner comparing the fingerprint on the right eye with the certificate the phone's browser shows, before typing the code: the page and the guide make that a separate step that cannot be skipped (a tick box "The fingerprints match" that must be ticked before the code field appears, and the exact taps per browser, TLS-04); the robot's own page never prints the fingerprint (a forged page could print a matching one: CH-09). After pairing, the real page shows the list of phones with the time each was paired and by what, so a relayed pairing leaves a trace the next time the owner reaches the real robot; a later phone pairing is also shown on the eyes. This stays a residual risk (1.7) | `local_page.transport` (6546) | `test_setup_certs.py::test_page_never_prints_the_fingerprint`; `test_setup_pairing.py::test_code_field_only_after_the_fingerprint_step`; `::test_phone_list_shows_when_and_by_what_each_was_paired`; Playwright E2E-06 |
| The same device, after pairing, shows a second certificate warning and the owner clicks through it (DS02) | The browser then sends the `__Host-risha` cookie to the attacker (cookies follow the name, not the certificate): the attacker is that phone. The worst it could do, lock the owner out by 'sign out every phone' or a factory reset, needs a crown hold at the robot (PRESENCE, 2.8), so it cannot be done from the network; unlock, unpair and every holder change are shown on the eyes and told to every phone. The page and the guide say "A certificate warning AFTER pairing means stop: do not continue; hold the crown 3 s to see the robot's fingerprint" (the idle hold of 1.1). What remains (reading or changing what a FRESH phone may until the owner signs every phone out at the robot) is a residual risk (1.7) | `local_page.transport` (6546), `sessions` (6547) | `test_setup_unlock.py::test_sign_out_every_phone_needs_a_crown_hold`; `test_setup_pairing.py::test_holder_change_unpair_and_pairing_are_shown_on_the_eyes_and_told` |
| A device on the home network answers a plain-HTTP visit with a copy of the pairing page (SSL stripping, DS15) | That copy shows no certificate warning at all and collects the code | `local_page.transport` (6546); CH-10 (no HSTS) | The guide and the eye-side words say "the address bar must show https, and you must see a warning the first time"; the paired page offers 'add to home screen' with the https address. Residual risk (1.7). Test: `test_setup_views.py::test_pairing_screen_says_https_and_warning` |
| A device takes the name `risha.local` first (DS17) | The robot NEVER renames itself: a name conflict is an audit line `name_conflict`, an owner notice and a sign on the eyes | `local_page.transport` (6546) | `test_setup_link_client.py::test_mdns_conflict_never_renames` (fake MdnsPort reports a conflict). Needs the robot: the real responder |
| A program on the robot itself (an owner-added MCP server running as `mcp`, any process) connects to the robot's own address (DS13) | Refused: in the product build, a peer whose address is loopback or one of the robot's own addresses (`NetworkPort.addresses()`) is refused before any route; loopback is allowed only when the test configuration says so (`SetupConfig.allow_loopback`, settable only in code, default False, never from the environment) | stricter, no spec words | `test_setup_requests.py::test_own_address_and_loopback_refused_in_product` |
| A listener on the network | TLS 1.2 or newer only; no credential, code or token in any URL; the port-80 listener sets no cookie and reflects nothing | "HTTPS only", "HTTP answers only with a redirect" (6546) | `test_setup_requests.py::test_http_listener_answers_only_a_fixed_redirect`; `test_setup_server.py::test_tls_below_1_2_refused` |
| A request from a public address (a port forward, a router's IPv6) | Refused before any route; the page binds only to the home and access-point interfaces | "refuses requests from public addresses" (6546) | `test_setup_requests.py::test_public_peer_is_refused` (IPv4, IPv6, IPv4-mapped IPv6, 100.64/10) |
| Flooding pairing starts, holding connections, or asking questions to end a window (DS08) | Per peer address: at most 2 live attempts and 3 starts a minute; when the robot-wide 16 attempts are held, a NEWCOMER is refused (the oldest is never dropped, so an owner's attempt cannot be pushed out); 10 starts a minute per robot. At most 4 requests in flight per peer, and of the 32 connection slots 8 are kept for requests with a valid session cookie. A question takes the ring down and kills a live code, but the window's own 120 s keep running and the ring comes back up when the question ends (3.2). Residual: a device that sends 5 wrong codes whenever a code is live can keep pairing closed; its address is shown (1.7) | stricter, no spec words | `test_setup_pairing.py::test_attempts_are_bounded`, `::test_per_peer_limits_and_newcomer_refused`, `::test_owner_attempt_is_never_pushed_out`, `test_setup_requests.py::test_session_slots_kept_under_a_flood`, `test_setup_eyes.py::test_ring_comes_back_after_a_question_in_a_window` |

### 1.3 The model itself, told by a text it reads to do something

The model runs inside mindd as the user `risha` and can call only its tools. It must not be able to pair a phone,
unlock, answer a question, change the table or read the key.

| Goal | Why it cannot | Test |
|---|---|---|
| Pair a phone | Pairing lives in setupd (user `setup`); no tool reaches it; the crown event is forwarded only from the eye board's report, not from a tool | `test_setup_link_mind.py::test_no_link_verb_is_reachable_from_a_tool` |
| Unlock | `Policy.unlock_owner` is called only by the bridge on setupd's verb, the console and tests; the socket refuses any peer whose uid is not `setup`'s (a risha process included) | `test_setup_link_mind.py::test_peer_with_another_uid_is_refused` |
| Answer a question | Only the bridge's `answer` verb with the right question id from the unlock holder answers; a spoken yes stays forget-only | `test_setup_question_binding.py::*` |
| Change the table, the key, the approved skills | Files owned by `setup`, mode 0640, in 0750 folders; the brain refuses a table or key it could write (`Policy.table_file_ok`, policy.py 804) | `test_setup_store.py::test_file_modes`; the round 6 test `test_revc_privacy.py` (lines 171, 182) |
| Fake the pairing code with its `show` tool (kind `code`) | `show` is refused while the set-up layer is up, and raising the ring clears any model picture first; the code is on the LEFT eye, which the tool never uses (`tool_defaults.json` show_tool eye "right") | `test_setup_eyes.py::test_show_tool_refused_while_the_ring_is_up`, `::test_raising_the_ring_clears_the_model_picture` |
| Draw a look-alike fingerprint or ring on the right eye outside a window (DS14) | The fingerprint is drawn only inside the set-up frame, a border only the set-up layer draws (the `show` tool's kinds cannot make it); the guide says "a fingerprint without the set-up frame is not the robot's"; an eye-firmware note asks that the set-up frame and ring look unlike any timer or progress ring | `test_setup_eyes.py::test_fingerprint_only_inside_the_setup_frame`, `::test_show_tool_cannot_draw_the_setup_frame` |
| Read the key | Product mode has no shell or file tools (`developer_tools.product_mode`); the secret-word refusal stays | the round 6 tests in `test_fix_review_app.py` (518-521) stay green |

### 1.4 A stolen paired phone

The thief holds a valid cookie. The page listens only on the home network and the access point, so away from home
the phone reaches nothing. At home, an unlocked phone screen lets the thief tap Unlock (the spec has no PIN: "No
biometrics", mode_notes[3]) and do what the owner can, including unpairing the other phones. What limits it: the
owner unpairs the lost phone from another paired phone (`lost_phone`, 6551); every unlock, holder change, pairing and
unpairing is a notice to every paired phone, a sign on the eyes and an audit line; the credential lapses after 90 days
without use; with no phone left the owner factory-resets at the robot, which erases the data first. The actions that
could lock the owner out ('sign out every phone', factory reset, 'erase everything') need a crown hold at the robot
as well (PRESENCE, 2.8; DS02), so a copied cookie used from elsewhere on the network cannot do them. Renaming another
phone needs a fresh unlock (DS19). This residual risk is written on the page's lost-phone screen in plain words.
Tests: `test_setup_sessions.py::test_unpair_ends_the_credential_at_once`,
`test_setup_pairing.py::test_every_paired_phone_is_told`, `test_setup_unlock.py::test_sign_out_every_phone_needs_a_
crown_hold`, `test_setup_sessions.py::test_renaming_another_phone_needs_fresh`.

A proof-of-possession key kept in the browser (WebCrypto) was considered and NOT adopted (DS02 item 4): a page that
got the cookie by a clicked-through warning runs in the robot's own origin, so it could use that key too while it is
open; the crown hold for the lock-out actions covers the worst outcome without it. Recorded in 1.7.

### 1.5 A power cut at any write

Every file setupd writes goes through one function (`store.write_atomic`): write a temp file in the same folder,
fsync it, rename it over the old one, fsync the folder. Files with a previous version (the phone store, the owner
table) first copy the current file to `<name>.prev` the same way. On start a file that fails to load falls back to
`.prev`; a phone store that fails both is DAMAGED, never empty (CH-07): pairing is then impossible and the page says
a factory reset is the way back. This keeps "A thief cannot pair a phone without a factory reset" true even if a
power cut or a bad disk spoils the store. The brain reads only whole files; a file it refuses applies none of its rows
(decision 5). Tests: `test_setup_store.py::test_crash_at_each_step_leaves_old_or_new` (a fault port makes the write
raise at each of its six steps; after a restart the store is the old or the new one, never empty when it held
phones), `::test_damaged_phone_store_is_not_empty`; `test_setup_reload.py::test_refused_file_applies_no_row`.

Writes that must go together (DS10) have a fixed order, so a cut between two files always leaves the stricter case:
- A table save: (1) the history entry, (2) the house snapshot, (3) the table, (4) `reload`. The table and the
  snapshot carry the same generation number (`gen`); the brain treats a snapshot whose `gen` differs from the
  table's as refused (every named or area call security, 4.2.4). A history entry with no table after it is shown on
  the page as "not applied".
- A revocation (remove, 'sign out every phone', lapse): (1) the revoked list `setup/revoked.json`, (2) the phone
  store. A pairing: (1) the audit line `pair_ok`, (2) the phone store, (3) the answer. The "new phone" notice is not
  a separate write: every phone is told from the store itself (each entry has `paired_at` and `paired_by`; each
  phone keeps `told_upto`, the latest `paired_at` it has seen), so a cut cannot lose it.
- `.prev` never brings back a revoked credential (DS11): every credential lookup, and the `.prev` fallback, refuse a
  hash that is on the revoked list (append-only, hashes only, kept until a factory reset).
Tests: `test_setup_store.py::test_crash_between_files_leaves_the_stricter_case` (table and history, table and snapshot,
pairing and audit, revocation and store), `::test_prev_never_brings_back_a_revoked_credential`.

### 1.6 A clock set back (or forward)

Short windows (the 120 s code and ring, the 5-minute freshness, the 15-minute lockout, the 30-minute unlock as
setupd keeps it) run on the monotonic clock, which nothing can set. The 90-day lapse and the times shown use the wall
clock through the lapse clock described below (corrected: the first version used a never-backwards high-water wall
reading, which a forward jump broke). The lockout keeps its remaining seconds on disk and time switched off does not count (CH-05). The brain's
own unlock today uses the policy clock, which is the wall clock (`app/stack.py` line 96: `time.time() + offset`), so
setting the clock back during an unlock would lengthen it; the bridge therefore keeps its own monotonic deadline and
locks the policy at that deadline whatever the wall clock says (CH-08). Tests: `test_setup_clock.py::*`,
`test_setup_link_mind.py::test_bridge_locks_at_its_monotonic_deadline`.

**Corrected (DS04, DC02): a clock pushed FORWARD.** The first version kept the highest wall time ever seen and
lapsed a phone when that minus `last_used` passed 90 days. One forward jump of more than 90 days (a forged
network-time answer, a bad real-time clock) then lapsed every phone within an hour, for good: the high-water mark
never came back down, and with no phone left only a factory reset, which erases the data. That rule is replaced by
the **lapse clock** (`clock.LapseClock`, 2.14): the 90 days are counted in "counted seconds", which advance only by
the monotonic time that passes while setupd runs (`CLOCK_BOOTTIME`, which also counts suspend), plus, once at start,
the time the robot was switched off as the wall clock shows it then (the wall reading at start minus the wall
reading last saved; never negative). A wall-clock jump while running, forward or back, changes nothing: it is an
audit line `clock_jump` (size and direction) and is not counted. `last_used` is stored in counted seconds. So a
forward jump while running lapses nothing, and a set-back still keeps nothing alive. Against a forged time answer at
boot, `risha-setup.service` is ordered before the network time service (`Before=systemd-timesyncd.service
time-sync.target`, `Type=notify`, ready only after the start reading is taken and saved), so the start reading is
the robot's own real-time clock and any later network correction is a running jump. A start gap that lapses phones
is still applied (the spec's 90 days count real time), with an audit line `lapse_at_start` (the gap) and the reason
shown on the page; the residual cases are in 1.7. Tests: `test_setup_clock.py::test_forward_jump_while_running_
lapses_nothing` (fake wall set 100 days ahead while running; every phone still signs in),
`::test_set_back_while_running_keeps_nothing_alive`, `::test_off_time_counts_once_at_start`,
`::test_counted_time_survives_a_restart`; `test_setup_deploy.py::test_setup_unit_starts_before_network_time`.

The brain's own 30 s confirm grants (`policy.py` 1288: `self.clock() + confirm_grant_seconds`, the wall clock through
`app/stack.py` 96) are lengthened by a clock set back (DS16). That is the MIND lane's code; it is recorded in
Appendix B with the test that would catch it, and nothing in this design depends on it.

### 1.7 What this design does not defend against

Anyone with root on the robot, the setup user's own process (it is the authenticator: mindd takes its word for who
unlocked; R-06 is answered by making mindd re-check freshness for memory and permission verbs, but a compromised
setupd can still unlock), lab tools on the hardware (spec `what_a_thief_can_still_do`), and the prototype's unlocked
boot (spec `secrets_at_rest.prototype`). These are said on the page's lost-robot screen as the spec says them.

Residual risks that only the owner's care closes, written on the page and in the guide in plain words (DS01, DS02,
DS08, DS15, DS04):
- **A device between the phone and the robot at pairing.** It can pair itself in the owner's place. The only
  defence is the fingerprint check before the code (a step the page will not skip, but the owner must actually
  compare). A relayed pairing shows in the phone list the next time the owner reaches the real robot.
- **A certificate warning after pairing.** Clicking through it hands that phone's cookie to whoever showed it.
  The guide says: stop, hold the crown 3 s and compare the fingerprint. The attacker cannot lock the owner out
  (PRESENCE), but can do what that phone may do until the owner, at the robot, taps 'sign out every phone'.
- **A plain-HTTP copy of the pairing page.** It shows no warning. The guide says the address must show https and
  there must be a warning the first time.
- **Pairing kept closed.** A device on the home network that sends 5 wrong codes each time a code is live keeps
  pairing closed (the spec's count is per robot); its address is shown, and the owner must find and remove it.
- **How long a write to the SD card takes** (added 2026-12-22, review S1A-06). A wrong code is written and synced
  before its answer (DS21); a code sent with no live code writes nothing. Every answer to `/api/pair/code` now leaves
  no sooner than 250 ms after the request was taken (`PAIR_CODE_FLOOR_S`), so the time of the answer does not tell
  whether a code is live, unless the card takes longer than 250 ms to write and sync `pairing.json`. A probe that
  lands on a live code costs a counted wrong code (5 end pairing), so the gain to a guesser stays small.
  Added 2026-12-22 (S1A-R107): the write also holds up the whole program for a moment, so a SECOND connection can
  still see it (its longest wait was 3.1 to 3.8 ms against a usual 1.7 ms; the no-code side sometimes reaches the same
  by itself). It is accepted, not fixed: the probe that shows it is itself a counted wrong code, so it tells a
  guesser nothing that the fifth try would not end; and hiding it by a write when no code is live would let any
  device in the house wear out the SD card.
- **Names that only look alike** (added 2026-12-22, S1A-R105). Refused are invisible characters, mixed alphabets and
  the letters drawn alike in Latin, Cyrillic and Greek; since the second re-check (S1A-R203) also the Persian yeh, the
  digits of every alphabet and the letters listed in 2.7. Not refused: accents ("Owner" and "Ownér"), "rn" beside "m",
  rare Latin letters (small capitals, phonetic signs), Arabic letters that differ only in dots or that lack them, other
  letters of the Indian, Ethiopic or Chinese kind that happen to look like a Latin one, whole names in a rare alphabet
  drawn like Latin (Cherokee), a different word that reads the same. No list of look-alikes is ever complete. A new
  phone is never known by its name alone: the owner approves it by the tag shown on both screens (2.7), and the phone
  list shows when it was paired and who approved it.
- **Many devices holding connections at once** (added 2026-12-22, S1A-R109). One device can no longer shut anyone
  out (2.9 item 0). A device that takes many addresses (easy with IPv6), or many devices together, can still fill
  the 128 places again and again. Corrected 2026-12-22 (S1A-R205; this said "a newcomer always gets in"): a newcomer
  is let in, but may be dropped again before it is answered, and that includes a NEW connection of the owner's own
  page, because a browser that opens several at once holds the most. The gate closes connections older than 2 s
  first. Since S1A-R401 connections still in their handshake have only 48 of the places, so silent ones no longer push
  out who is through. Measured again 2026-12-22 with a kept log (S1A-R504; Python 3.11, 128 addresses, the owner opening
  4 at once): connections that say nothing at all, 25 to 1,400 new ones a second, 196 of 196 of the owner's new ones
  answered at each of six rates. What is left: silent connections that DO finish their handshake (196 of 196 answered at 25 a
  second, 136 of 196 at 100, 62 of 200 at 300, 56 of 196 at 700; fewer when the phone already holds a connection from
  the same address: 93, 14 and 5 of 200; the same before and after S1A-R501), and a
  device that opens thousands a second and starts a handshake on each: the figures are in "The memory a visitor can
  take" and the point after it. A connection that already carried a paired phone's session is never dropped for a newcomer and kept working
  at every rate. The robot's processor is kept busy with TLS meanwhile.
  Nothing is lost and no check is skipped; the audit names the addresses (16 a minute). The owner finds and removes
  the device, as with "Pairing kept closed".
- **New visitors kept out of the page** (added 2026-12-22, S1A-R202). A device that is already on the home network can
  keep NEW, unpaired visitors from the set-up page for as long as it keeps trying, the very first phone included. The
  simple ways are closed: a request whose body never comes holds no slot, and an answer that is not read for 10 s ends
  its connection. What is left: 24 connections from 6 addresses that leave their answers unread, or read them slowly,
  and are opened again each time, hold the 24 slots of unpaired visitors most of the time (measured over 60 s: 40 of 60
  new visits refused, the paired phone answered 60 of 60 times). This is accepted, because
  it gains the device nothing else: it cannot pair, unlock, read anything or change a record, and it does not take the
  paired phone's places (8 slots are kept for paired phones; the phone was answered 60 of 60 times). Corrected
  2026-12-22 (S1A-R301): this said that such a device cannot "keep a paired phone out". That was untrue, because of the
  memory (next point), and from many addresses it is still not wholly true for the phone's NEW connections (the point
  above). And the robot's crown, voice and safety do not depend on the page. Closing it
  would take a judgement of who is honest among devices that all look alike before they are paired. The audit names the
  addresses (`answer_unread`, `body_slow`, `slots`); the owner finds and removes the device, as with "Pairing kept
  closed".
- **The memory a visitor can take** (added 2026-12-22, S1A-R301). Before, one unpaired device that opened and cut
  connections quickly drove setupd from 48 MB to about 800 MB in 25 s; its unit allows 128 MB, so the robot would have
  restarted it again and again, and the owner's unlock and any pairing in progress were lost each time. Closed for
  finished and held connections in fix round 4. Corrected 2026-12-22 (S1A-R401, S1A-R402): this said that a flood ends
  in no restart, with 95.7 MB as the most. That was untrue for connections that end BEFORE the secure handshake is done
  (connect and close; a handshake broken off or left half open), from about 150 addresses: up to 237 MB, killed up to
  37 times in 40 s under a supervisor that kills at 128 MB, the unlock gone after 1 to 18 s. Now the gate limits them
  before any handshake work (2.9 item 0). Measured on a computer with the real program (--fake), 120 s for each attack,
  as the highest memory the process ever reached (VmHWM; 48 MB at rest). These figures were taken on Python 3.13, before
  the change of the next point; those on 3.11, the robot's, with the kernel's part, are in the next point (S1A-R505):
  - connections that end before the handshake, on both ports: at most 55.7 MB. The highest rates reached were 32,830 a
    second from 1 address, 24,526 from 150 and 13,777 from 250 (corrected 2026-12-22, S1A-R504);
  - finished connections, cut or held in the most costly ways found, all places of both ports taken: at most 77.1 MB;
  - everything at once: 66.7 to 77.2 MB. The highest figure of any run, a shorter one of 60 s
    with held connections, was 79.7 MB.
  In none of these runs did the supervisor kill the program, and the owner's unlock was kept in all of them.
  These are figures of what was tried, not a proof for every attack; the memory guard stands behind them from 84 MB on.
  What is left, a written limit: a device that takes many addresses (150 or 250) can still keep a paired phone from
  opening NEW connections for as long as it keeps on. Of the owner's new connections were answered: connect and close,
  nearly all at 7,900 a second and 49 of 310 to 273 of 337 at 12,900 to 26,800; handshakes broken off or opened again
  and again at 1,600 to 8,900 a second, 3 to 15 of 100 (7 of 266 to 38 of 247 in the single runs); everything at once,
  31 of 101 to 50 of 76. From one address nearly all were answered at every rate. A connection the phone already has
  is never closed for a newcomer, by the gate or by the guard, and answered every request in every run.
  Not in these figures: the size at rest on the robot (its processor and memory pages differ; to be measured there) and
  what the system's kernel holds for the connections, which the unit's limit counts too (next point).
- **What the system's kernel holds for the connections** (added 2026-12-22, S1A-R501). Answers a visitor asks for and does
  not read, and what it sends that is not read yet, wait in the kernel, outside the program's own memory. The unit's
  limit of 128 MB counts them; the program's guard does not see them. Before, the kernel's buffers grew to about 1 MB a
  connection and stayed after the program had closed it (113 s when the visitor's computer had gone silent, 340 s when it
  was there and did not read): 128 places taken at 13 a second were
  enough to pass 128 MB, and the owner's unlock was gone 3 to 12 s after the start. Now they are small and fixed, and closed
  connections are not left to the kernel (2.9 item 0). Measured with the kernel's own count switched on, the real
  program (--fake) on Python 3.11 with the robot's package versions, at a home network's packet size (1,500 bytes) and at
  the loopback's (65,536), each about 30 to 40 s, 13 new connections a second for each port, at most 280 open at once.
  Each figure is the program's highest memory (VmHWM) plus the kernel's highest for the connections and for their records:
  - 128 connections with unread answers: 81.1 MB (75.8 + 4.5 + 0.8); before: past 128 MB;
  - on both ports, 256 connections: 82.9 MB (68.8 + 12.8 + 1.3; the kernel's part was 13.8 MB at most); before: past 128 MB, killed again and again;
  - unread answers and unread sent data on every connection of both ports, opened again when cut: 92.8 MB
    (82.2 + 9.4 + 1.2), **the highest of all**;
  - bodies whose last byte never comes, on both ports: 65.7 MB (the program reads them, the kernel holds 0.1 MB);
  - 250 connections one after the other whose answers are never read: 74.0 MB; before: past 128 MB.
  A supervisor that kills when program and kernel together pass 128 MB killed 0 times and the unlock was kept; so did the
  kernel's own limit, set to 112 MB for the program with 16 MB set aside for the connections (this computer's kernel
  counts the two apart; they reached 13.8 MB at most).
  Every one of the owner's requests was answered, but for those sent while the program was stopped on purpose for 12 s to
  fill the waiting queue.
  By calculation the kernel's part ends at 18 MB: 384 places of both ports, 48 kB each; with a program that is full (84 MB)
  that is 102 MB. On Python 3.13 the totals were lower (83.9 MB for unread answers and data where 3.11 had 89.4).
  **Under floods** (added 2026-12-22, S1A-R505: Python 3.11, 1,500 bytes, each attack from 150 addresses as fast as it
  went, 60 s, then all at once 120 s): the total was at most **86.0 MB of 128 MB** in 11 kinds of run, the program itself
  at most 73.6 MB, the kernel's connections at most 10.7 MB; 0 kills, the unlock kept, every request on the connection
  the owner already had answered, and after the end all of the owner's new connections answered. The owner's NEW connections during it are the written limit of the
  point above: connect and close 172 of 172 and 180 of 180 (10,300 a second); handshakes broken off 9 of 113 to 14 of 114
  (6,400 a second); handshakes left half open and opened again, bodies held, answers not read, as many as the places
  take: 0 to 1 of 8 to 30, and 6 of 154 when opened 100 a second for each port; everything at once 1 of 18 to 23 of 30.
  **The length of the waiting queue** is chosen by a rule: the longest of 128, 256, 512, 1,024 and 2,048 with which the unit
  stays within 100 MB when both ports' queues are full too. A waiting connection that has sent all the kernel takes costs
  the kernel at most 20 kB, and 2.7 kB for its record (measured with 128 and 2,048 waiting, at both packet sizes, data
  sent in four ways). To the highest total, 92.8 MB, two full queues of 128 add 5.7 MB: 98.5 MB; of 256: 104 MB; of 2,048:
  183 MB. So it is 128. This computer's kernel charges a waiting connection to the unit only when the program takes it; the rule
  counts it all the same, because the memory is the robot's either way. **The price**: while a device breaks off handshakes from 150
  addresses, 7 to 12 of 100 of the owner's new connections are answered; with 256 it would be 21 to 25, with 512 31 to 41, with 1,024 54 to
  64, with 2,048 80 to 86. Against handshakes left half open no length helped (0 to 1 answered at every one).
- **A clock that is wrong when setupd starts** (added 2026-12-22, S1A-R204). While setupd runs, a wrong wall clock
  erases nothing (2.12). At a start there is nothing to measure the wall clock against: if it stands more than the
  retention days ahead at that moment (a bad real-time clock, or a forged network time that the clock kept over a
  restart), the tidy at start takes the older lines for past their days and removes them, the pairing record's too.
- **Who has the setup user's rights** can plant a pipe or a folder in the store (S1A-R110). That is damage, said on
  the page; before, it could make the start hang.
- **The 90 days and the robot's own clock.** Time switched off is counted from the real-time clock at start. A
  robot whose real-time clock is wrong at start (no battery fitted, a bad clock) can count that time wrongly:
  too little (a phone lapses later than 90 days of real time) or too much (phones lapse early). Whether the Pi 5's
  clock battery is fitted is a "needs the robot" item for the workshop.

## 2. Architecture

### 2.1 Processes and users

| Process | User | What it does here |
|---|---|---|
| setupd (`python3 -m risha_setup`) | `setup` | The HTTPS page, pairing, sessions, the unlock record, request checks, the audit of set-up, every write of the owner's files, the port-80 redirect. Connects to mindd's socket |
| mindd (`python3 -m risha_brain.app` with `--setup-socket`) | `risha` | Serves the socket (the bridge), owns the eyes and the crown events, re-checks what it must, reads the owner's files |
| a root helper for SSH and the reset | root (units started through polkit) | Written, not installed until the spec allows it (CH-23); behind `SshPort` and `ResetPort` |

### 2.2 The package and its files

New package `brain/risha_setup/` (decision 1). Its handlers are importable so tests run them in-process.

| File | What it holds |
|---|---|
| `__init__.py` | version |
| `__main__.py` | entry: reads `SetupConfig`, makes the ports (robot or fake), starts the server and the link |
| `config.py` | `SetupConfig` (dataclass): `data_root` (default `/var/lib/risha`), `run_dir` (`/run/risha`), `https_port` 443, `http_port` 80, `setup_uid`, `own_names` (`risha.local`), and the spec numbers as named constants (2.10) |
| `clock.py` | `Clock` protocol (`mono()`, `wall()`), `SystemClock` (`mono()` reads `CLOCK_BOOTTIME`), `FakeClock` (tests: `advance(s)`, `set_wall(t)`), `LapseClock` (the 90-day counter, 1.6, 2.14) |
| `store.py` | `write_atomic(path, data, mode, keep_prev=False, fault=None)`, `read_json(path, schema)` with `.prev` fallback, `History` (numbered versions with times) |
| `phones.py` | `PhoneStore`: pair, rename, remove, sign out every other phone, verify a credential, lapse |
| `pairing.py` | `Pairing` state machine (2.7) |
| `unlock.py` | `UnlockRecord` (2.8) and `Presence`, the one pending PRESENCE action (2.8) |
| `certs.py` | make or load the certificate; `fingerprint_hex`, `fingerprint_for_eye` |
| `checks.py` | the request checks of 2.9 as one ASGI middleware plus small helpers |
| `routes.py` | `ROUTES`: the one declared route table (2.5) and its handlers |
| `app.py` | `build_app(cfg, ports, clock)` -> a starlette `Starlette` with exactly the routes of `ROUTES` |
| `server.py` | uvicorn over TLS (minimum TLS 1.2) and the port-80 redirect listener |
| `link.py` | `MindLink`: the client side of the socket (3.2) |
| `audit.py` | `SetupAudit`: a `risha_brain.policy.AuditLog` at `setup/audit.jsonl` with the set-up kinds (2.12) |
| `ports.py` | the named ports of 2.13 (abstract), each robot implementation raising `NeedsRobot("<spec path>")` |
| `fakes.py` | a fake for every port, and `FakeMind` (a socket server speaking the link) for setupd's own tests |
| `views.py` | server-side HTML for every screen (section 6), English and Arabic |
| `static/app.js`, `static/app.css` | the one small script and the style sheet (no outside resource) |
| `i18n/en.json`, `i18n/ar.json` | every text of the page, by key |
| (S2) `house.py`, `connectors.py`, `money.py` | the house step and the connector table (4.2) |
| (S3) `key.py`, `memory.py`, `retention.py`, `skills.py`, `mode.py`, `ssh.py`, `reset.py`, `wifi.py`, `servers.py` | the rest (4.3) |

### 2.3 The data root: every file, its owner, mode, format and writer

The data root is `/var/lib/risha` on the encrypted partition (`secrets_at_rest.where`, 6557); tests pass a temporary
folder. setupd writes nowhere outside `data_root` and `run_dir` (test `test_setup_store.py::test_writes_only_under_
the_data_root` wraps `os.open`, `os.replace` and `os.mkdir` and fails on any other path).

| Path under `/var/lib/risha` | Owner:group, mode | Format | Writer | Reader |
|---|---|---|---|---|
| `policy/` | setup:risha 0750 | folder | setupd (made at start) | mindd |
| `policy/connectors.json` (+ `.prev`) | setup:risha 0640 | JSON, the brain's format (2.3.1) | setupd, atomic, previous kept | mindd (`Policy.load_policy_folder`) |
| `policy/history/connectors.<UTC yyyymmddThhmmssZ>.<n>.json` | setup:setup 0600 in 0700 | the table as saved | setupd at every save; EVERY version kept until a factory reset (spec `stored`: "every change keeps the previous version"; the files are a few kilobytes; DC08) | setupd (the page's version list) |
| `policy/house_devices.json` (S2) | setup:risha 0640 | `{"gen": n, "taken_at": iso, "devices": [{"entity_id","name","area","aliases":[...]}]}` (aliases: every alias the house server lists for the entity; DC03) | setupd at each house save or refresh, before the table (1.5) | mindd (decision 14) |
| `policy/owner_settings.json` (S3) | setup:risha 0640 | `{"retention": {"journal_days", "forgotten_note_undo_days", "audit_days"}}` | setupd | mindd, setupd |
| `policy/skills_approved.json` (S3) | setup:risha 0640 | the brain's approved-list format (`app/skills.py` line 57) | setupd only (decision 7) | mindd |
| `policy/servers.json` (S3, last) | setup:risha 0640 | 4.3.10 | setupd | mindd |
| `keys/` | setup:risha 0750 | folder | setupd | mindd |
| `keys/anthropic.key` (S3) | setup:risha 0640 | one line | setupd | mindd (decision 6) |
| `keys/mcp/<server>.token` (S2 house server, S3 others) | setup:risha 0640 | one line | setupd | mindd |
| `setup/` | setup:setup 0700 | folder | setupd | setupd |
| `setup/phones.json` (+ `.prev`) | 0600 | 2.6 | setupd, atomic, previous kept | setupd |
| `setup/pairing.json` | 0600 | `{"wrong": n, "lockout_left_s": s}` | setupd: the wrong count BEFORE answering each wrong code, the lockout at once when it starts, then every 30 s and at stop (DS21) | setupd |
| `setup/clock.json` | 0600 | `{"counted": s, "wall_at_save": epoch}` (the lapse clock, 1.6) | setupd, once a minute and at stop | setupd |
| `setup/revoked.json` | 0600 | `{"revoked": ["<cred_sha256>", ...]}`, append-only | setupd, before the phone store at every remove, sign-out or lapse (1.5) | setupd (every credential lookup and the `.prev` fallback) |
| `setup/secret.key` | 0600 | 32 random bytes | setupd, first start | setupd (anti-forgery key, 2.6) |
| `setup/tls/key.pem` | 0600 | PKCS8 P-256 | setupd, first start | setupd |
| `setup/tls/cert.pem` | 0644 | PEM | setupd, first start | setupd |
| `setup/audit.jsonl` (+ rotations) | 0600 | AuditLog JSON lines: every kind that is not of the pairing record (corrected 2026-12-22, S1A-01) | setupd | setupd (the page) |
| `setup/audit_pairing.jsonl` (+ rotations at 16 MB, 3 kept) | 0600 | AuditLog JSON lines: the pairing record (2.12; added 2026-12-22, S1A-01) | setupd | setupd (the page) |
| `setup/paired_once` | 0600 | `{"format": 1, "paired_at": iso}` | setupd, right after the first pairing is in the store (with an empty `revoked.json` if none exists); removed only by a factory reset (added 2026-12-22, S1A-07) | setupd (at start: with it, a missing or empty phone store is DAMAGED) |
| `setup/lock` | 0600 | empty; an exclusive `flock` held while setupd runs | setupd at start; a second setupd on the same data root does not start (added 2026-12-22, S1A-10) | setupd |
| `setup/notices.jsonl` | 0600 | `{"ts","phone"|"all","kind","text"}` | setupd | setupd |
| `setup/settings.json` | 0600 | `{"privacy_ack": {...}, "ssh": {...}, "wifi": {...}}` (S3) | setupd | setupd |
| `state/`, `memory/` | risha | the brain's own (unchanged) | mindd | mindd only; setupd reaches them only through the link |

`/run/risha/` is risha:setup 0750 (a tmpfiles rule) and holds `mind.sock` (risha:setup 0660).

How files get these owners (DS20): a process that is not root cannot `chown` a file to another user. The tmpfiles
rule makes `policy/` and `keys/` owned by `setup`, group `risha`, mode 2750 (setgid), so every file setupd makes in
them gets group `risha` by itself; setupd then sets the mode 0640 with `fchmod`. `FileOwner.chown` (2.13) is used
only by the root helper and the tests' fake, never by setupd on the robot. The brain refuses a policy or key file
whose FOLDER is writable by the brain's uid or group (3.5).

Why 0640 and not 0644 (CH-18): `unix_users` says owner-added MCP servers run as `mcp` "without access to either"
(the policy files and the key file); 0644 would let `mcp` read them.

#### 2.3.1 The owner table format (unchanged keys, and the new ones)

Today's keys, read by `Policy.load_owner_table` (policy.py 817-840): `servers` {server: {tool: "allow"|"confirm"|
"never"}}, `house` {entity: {"class", "device_class", "name", "area", "devices"}}, `guests_may_use_comfort` (bool),
`owner_name` (str). The new keys (S2, section 4.2) are all optional; a file without them means exactly today.
Corrected 2026-12-22: in the policy folder no other key may stand in the file, at any level (item 14 of the dated note).

### 2.4 Atomic writes and previous versions

`write_atomic(path, data, mode, keep_prev)`: (1) if `keep_prev` and `path` exists, copy it to `.<name>.prev.tmp`,
fsync, rename to `<name>.prev`; (2) open `.<name>.tmp<pid>` with `O_CREAT|O_EXCL`, the given mode, write, fsync;
(3) `fchmod` to the planned mode (the group comes from the setgid folder, 2.3); (4) rename over `path`; (5) fsync the folder.
Any error removes the temp file and raises; the old file stays. Each step has a named fault point used only by tests
(`fault=` argument, no environment switch exists in the product).

### 2.5 The HTTPS server and the route table

Library: starlette (routing, requests, responses) served by uvicorn (decision 1), standard library for the rest.
`server.py` makes `uvicorn.Config(app, host=<each bound address>, port=443, ssl_keyfile, ssl_certfile,
proxy_headers=False, server_header=False, access_log=False, ws="none", http="h11", lifespan="on",
limit_concurrency=32, timeout_keep_alive=5, h11_max_incomplete_event_size=16384)` with `load()` overridden to set
`ssl.minimum_version = TLSv1_2` (shown working in the scratch run). Corrected 2026-12-22 (S1A-R109):
`limit_concurrency` is 256 and only a last wall; who may hold a connection is decided by `gate.py` (2.9 item 0). `proxy_headers=False` matters: a
`X-Forwarded-For` header must never change the peer address. Uvicorn's own logs carry no request lines.

The port-80 listener is a separate tiny ASGI app on the same addresses: every method and path gets
`308 Permanent Redirect`, `Location: https://<host>/` where `<host>` is the request's Host when it is one of the
robot's own names (2.9) and `risha.local` otherwise; no body, no cookie, nothing of the path reflected.

**The route table.** `routes.py` declares `ROUTES`, a tuple of `Route(method, path, access, body, handler, stage)`;
`app.py` builds the starlette router from it and nothing else, and a test checks the two are the same set. Access
levels:

- `PUBLIC`: no cookie; GET only.
- `PAIR_START`: no cookie; POST; Origin, Host, JSON and rate checks.
- `ATTEMPT`: the pairing-attempt cookie `__Host-risha_pair` and, for POST, header `X-Risha-Token` equal to the
  attempt's token.
- `SESSION`: the session cookie `__Host-risha` of a paired phone and, for POST, `X-Risha-Token` equal to the
  session's anti-forgery token.
- `UNLOCKED`: `SESSION`, and this phone holds the current owner unlock (2.8).
- `FRESH`: `UNLOCKED`, and this phone unlocked within the last 300 s (monotonic).
- `PRESENCE`: `FRESH`, and then a crown hold at the robot (2.8; DS02). The POST answers `202 {"hold_crown": true}` (the page then follows
  `presence` in `/api/session` and `/api/wait`)
  and the action runs only when a hold of at least 3.0 s that STARTED after the set-up frame went up is reported
  within 60 s; otherwise it is dropped and the page says so.

S1 routes (the S2 and S3 routes are listed in 4.2 and 4.3; all are added to the same table):

| Method | Path | Access | Body (JSON) | What it does |
|---|---|---|---|---|
| GET | `/` | PUBLIC | | The page shell: the unpaired screen for a visitor, the app for a paired phone. `?lang=ar` or Accept-Language picks Arabic |
| GET | `/static/app.js`, `/static/app.css` | PUBLIC | | Fixed allowlist of files; no folder listing; no data |
| GET | `/i18n/en.json`, `/i18n/ar.json` | PUBLIC | | The texts |
| GET | `/api/facts` | PUBLIC | | Exactly `{"name","battery","mode","pair"}` (2.11) |
| POST | `/api/pair/start` | PAIR_START | `{}` | Makes an attempt; sets the attempt cookie; returns `{"token","state"}` |
| GET | `/api/pair/state` | ATTEMPT | | `{"state","why","tag"}`; state is one of `wait` (no window, or a window with or without a live code: the answer never tells whether a code is live, DS24), `wait_approval`, `approved`, `paired`, `ended`. `tag` is the 4-letter tag once the code was entered (DS06) |
| POST | `/api/pair/code` | ATTEMPT | `{"code":"dddddd","name":"...","fingerprint_checked":true}` | Checks the code (a code sent with no live code gets exactly the same answer as a wrong one, and is not counted: DS24); first phone: a PENDING entry and the session cookie (DS12); later phone: `wait_approval` and a tag. `fingerprint_checked` must be JSON `true` (the page's fingerprint step, DS01) |
| POST | `/api/pair/finish` | ATTEMPT | `{}` | After the approver's confirm: a PENDING entry, the session cookie, the attempt cookie cleared and the attempt ended. A second call with the same attempt cookie is refused (`409`; DS22) |
| GET | `/api/session` | SESSION (a PENDING entry too) | | `{"phone","name","token","unlock":{"mine","left_s","fresh_left_s"},"question":bool,"notices":n,"mind":"up"|"down","presence":{"action","left_s"} or null}`. The first request with a PENDING entry's cookie within 60 s makes the entry real (DS12); the page makes it at once |
| GET | `/api/wait` | SESSION | | Long poll, at most 25 s: returns `{"changed":[...]}` when a question, a notice, the unlock or the pairing state changes |
| POST | `/api/unlock` | SESSION | `{}` | Starts the owner unlock from this phone (2.8) |
| POST | `/api/lock` | SESSION | `{}` | Ends the unlock now; only the holder may (another phone gets `409 not_holder` and a `lock_refused` line; it can take the unlock first). Corrected 2026-12-22 (S1A-04) |
| GET | `/api/phones` | SESSION | | `[{"id","name","paired_at","paired_by","last_used","lapsed","this"}]` (when and by what each was paired: DS01) |
| POST | `/api/phones/rename` | SESSION for this phone, FRESH for another phone (DS19) | `{"phone","name"}` | Name rules of 2.7 |
| POST | `/api/phones/pair-new` | FRESH | `{}` | 'pair a new phone': opens the 120 s window; the ring goes up |
| POST | `/api/phones/approve` | UNLOCKED, same phone that opened the window, window open | `{"attempt","allow","tag"}` | The approver's confirm (or refusal) of the waiting phone; `tag` must equal the attempt's tag (the approver types or taps the tag it sees on the new phone); refused when the attempt is marked "two devices used this code" (DS06) |
| POST | `/api/phones/remove` | FRESH | `{"phone"}` | Unpairs; that credential ends at once. The last phone entry is refused (CH-32) |
| POST | `/api/phones/sign-out-all` | PRESENCE | `{"confirm":true}` | 'sign out every phone' (CH-03), after a crown hold at the robot (DS02) |
| GET | `/api/question` | UNLOCKED | | The pending question as mindd sent it (`question`, `phone_text`, `confirm_by`, `lang`, `left_s`), or null |
| POST | `/api/question/answer` | UNLOCKED | `{"question","allow"}` | Forwards `answer` to mindd (3.3) |
| GET | `/api/activity` | SESSION | `?since=`, `before=`, `place=`, `group=`, `kind=` | setupd's audit lines merged with mindd's (link verb `audit`), newest first; corrected 2026-12-22 (S1A-R101): 200 places for each `place` of lines (2.12), not 200 in all |
| GET | `/api/notices` | SESSION | | This phone's notices |
| POST | `/api/notices/seen` | SESSION | `{"upto":ts}` | Marks them read |

Any other path: 404 with the same short body; any other method (PUT, DELETE, PATCH, OPTIONS): 405 with no
`Allow`-based CORS headers. GET handlers change no state except a session's `last_used` and the attempt's poll time.

### 2.6 The certificate and the session store

**Certificate** (`certs.py`). On first start (no `setup/tls/`): an EC P-256 key; a self-signed X.509 v3 certificate,
subject and issuer CN `risha.local`, SubjectAltName DNS `risha.local` only, BasicConstraints CA false (critical),
KeyUsage digitalSignature, ExtendedKeyUsage serverAuth, serial random, notBefore one day before now, notAfter 20
years later (CH-09: the spec makes it "on first boot and again after a factory reset" and never otherwise; whether
some phone browsers distrust a long-lived user-accepted certificate is the spec's own untested point TLS-05, "needs
the robot and real phones"). Fingerprint: SHA-256 of the DER certificate, upper-case hex. For the eye: the first 32
hex digits in 8 groups of 4 (128 bits), on two lines of four groups. The page never prints the fingerprint; it says
where the browser shows it.

**Session store** (`setup/phones.json`):

```json
{"format": 1, "phones": [{"id": "p_1a2b3c4d", "name": "My phone", "cred_sha256": "<64 hex>",
  "paired_at": "2026-12-19T10:00:00Z", "last_used": "2026-12-19T10:00:00Z", "paired_by": "crown" }]}
```

Each entry also holds `last_used_counted` (the lapse clock's counted seconds, which the 90 days use; `last_used` is
the wall time, for display only), `told_upto` (the latest `paired_at` this phone has been told about, DS10) and,
once lapsed, `"lapsed": true`.

- At most 4 entries (`MAX_PHONES`). `id` is `p_` and 8 random hex digits. `paired_by` is `crown` for the first phone
  or the approving phone's id.
- The credential: 32 bytes from `secrets.token_bytes`, sent as `__Host-risha=<base64url, 43 characters>;
  Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=7776000` (written by hand, exact spelling). Only its SHA-256 is
  stored (a 256-bit random value needs no slow hash). Lookup compares hashes with `hmac.compare_digest` and refuses
  a hash on the revoked list (1.5).
- **Renewed in the browser on use (DS05).** A browser deletes a cookie when its Max-Age ends, whatever the robot
  records; sent only once, the cookie would die 90 days after pairing even on a phone used every day, and an owner
  with one phone would be left with a factory reset. So the same `Set-Cookie` (same value, a fresh
  `Max-Age=7776000`) is sent again on every answer that writes `last_used` (at most once an hour per phone). The
  90 days without use are enforced on the robot, as below.
- A PENDING entry (DS12): pairing makes the entry and sends the cookie, but the entry is held in memory and becomes
  real (written to the store, audited `pair_ok`, told to every phone) only when the new phone makes one request with
  that cookie within 60 s (the page does it at once). A pending entry that is not confirmed is dropped (audit
  `pair_pending_dropped`); for the first phone the robot then stays in `NO_PHONE` (nothing was paired, no data is at
  risk) and a new hold gives a new code.
- The anti-forgery token: `HMAC-SHA256(secret.key, cred_sha256)` in hex, given by `GET /api/session` and sent back in
  `X-Risha-Token`. Nothing to store; it changes when the credential changes.
- 90 days: `last_used` is written, in counted seconds of the lapse clock (1.6, 2.14), at most once an hour per
  phone (so a lapse can come up to an hour early, never late). A request whose `LapseClock.counted() - last_used >
  90 days` is refused (401); the credential hash goes on the revoked list, the phone's entry stays, marked
  `"lapsed": true` with `cred_sha256` cleared (CH-33); a notice to the other phones and an audit line say "lapsed".
  The tick checks every entry once an hour, so a phone that is never used lapses too. A lapse is never undone; a
  lapsed phone comes back only by pairing again (DS04's "keep the hash so a lapse can be undone" is not adopted: with
  the lapse clock a jump no longer lapses anything, and an undo without the crown hold would be looser than
  pairing).
- Ends at once: unpairing (the entry goes), 'sign out every phone' (CH-03: every other entry goes and the tapping
  phone gets a new credential and cookie; PRESENCE), factory reset (the store goes with the partition). Each
  ended credential goes on the revoked list first (1.5).
- The attempt cookie `__Host-risha_pair` (same flags, Max-Age 600) carries 32 random bytes; attempts live only in
  memory (a restart ends them all, the safe way) and hold: `id`, `cookie_sha256`, `token`, `created_mono`,
  `state`, `name`, `peer`, `tag`, `code_entered_mono`.

### 2.7 The pairing state machine

Constants (2.10): `CODE_DIGITS 6`, `CODE_VALID_S 120`, `WINDOW_S 120`, `WRONG_MAX 5`, `LOCKOUT_S 900`,
`MAX_PHONES 4`, `HOLD_S 3.0`.

Robot-wide state, one of:

| State | Ring | Entered when | Leaves when |
|---|---|---|---|
| `NO_PHONE` | up, no time limit | the store holds no phone entry at all: first boot, or after a factory reset (a lapsed phone stays an entry, CH-33; the last phone cannot be removed, CH-32) | a phone is paired -> `IDLE` |
| `IDLE` | off | at least one phone paired | 'pair a new phone' from a FRESH phone -> `WINDOW` |
| `WINDOW` (approver = phone A) | up (down while a question is pending, then up again: DS08, DC11) | 'pair a new phone' | 120 s pass (monotonic, counted from the tap, NOT lengthened by a question), A locks, A's unlock ends -> `IDLE`; a phone paired -> `IDLE` |
| `CODE_LIVE` (inside `NO_PHONE` or `WINDOW`) | up, code on the left eye, fingerprint on the right, both inside the set-up frame | a crown hold of at least 3.0 s, STARTED after the ring went up, reported while the ring is up | the code is used, 120 s pass, the window ends, or a question takes the ring down (the code dies; a new hold after the ring is back gives a new code) |
| `LOCKED_OUT` | off; a 10 s sign "pairing closed for 15 minutes" in the set-up frame (DS08) | the 5th wrong code | 900 s of running time pass -> back to `NO_PHONE` or `IDLE` |
| `DAMAGED` | off | the phone store and its `.prev` both fail to load | only a factory reset |

Why the robot never returns to `NO_PHONE` with its data kept: `NO_PHONE` lets anyone at the robot pair a phone, and
`secrets_at_rest` says "A thief cannot pair a phone without a factory reset, which erases the data first". So the last
paired phone cannot be removed from the page (CH-32: the page says "This is the last paired phone. To start again,
factory-reset the robot."), and a phone whose credential lapsed after 90 days stays in the store as "lapsed" with its
credential hash cleared (CH-33): it counts toward the 4, it can be removed from another paired phone, and if it was
the only one, the owner's way back is a factory reset, as for a lost last phone.

Codes: `secrets.randbelow(10**6)` written as 6 digits. A new hold while `CODE_LIVE` replaces the code (the old one
is dead). The code lapses at the earlier of 120 s after it appeared and the end of the window (CH-06). Compare:
`hmac.compare_digest(given.encode(), code.encode())` after checking the given value is exactly 6 ASCII digits (a
wrong shape counts as a wrong code while a code is live).

Wrong codes: counted per robot (CH-05), only while a code is live (a code sent with no live code gets exactly the
answer a wrong code gets, `{"ok":false,"why":"wrong_code"}`, after the same constant-time compare against a random
dummy; it is audited `pair_no_code` and NOT counted: DS24); reset to 0 by a successful pairing or by the end of a
lockout. The wrong count is written to `pairing.json` before the answer to each wrong code (DS21). The 5th wrong
code: the code dies, the ring goes down, the window (if any) ends, `LOCKED_OUT` for 900 s of running time
(`lockout_left_s` written at once when the lockout starts, then every 30 s and at stop; time switched off does not
count). The lockout is shown on the eyes and told to every paired phone, with the address of the device that sent
the 5th wrong code (DS08).

The used code (DS06): after a right code is entered by attempt X, the code is dead for every other use, but its hash
is kept until the window ends (in `NO_PHONE`, until 120 s after the code appeared). If another attempt Y then sends the same code, Y is told "This code was already used
by another device. If that was not you, tell the person approving.", and X's waiting approval is marked "two
devices used this code": it cannot be approved, the approver's card says so, and the owner must start again. In
`NO_PHONE` (the first phone, no approver) the same event drops X's pending entry if it is not yet confirmed and
audits `pair_two_devices`; if X is already confirmed it is listed as a phone, and the owner who did not pair it
factory-resets (1.1).

Names (DS06): 1 to 32 characters after NFC normalisation; refused when any character is in the Unicode categories
Cc, Cf, Co, Cs, Zl or Zp (control, format such as right-to-left override and zero-width marks, private use,
surrogates, line and paragraph separators), when it is blank, or when it equals, after case folding, the name of a
paired phone.

Corrected 2026-12-22 (review S1A-05: "Owner ", "Owner" + no-break space, "Owner" + U+3164 and a name of U+3164 alone
were accepted beside "Owner"). A name is first cleaned: NFC, every run of space separators (category Zs, the no-break
and ideographic spaces among them) made one plain space, none at either end; the cleaned name is what is stored and
shown. Refused besides the above: any Unicode default-ignorable code point (U+00AD, U+034F, U+115F, U+1160, U+3164,
U+FFA0, variation selectors, tags and the rest of that property) and U+2800 (braille blank); a name that starts with
a combining mark; a name equal to a paired or waiting phone's name compared on NFKC and case folding (so a
full-width "Ｏｗｎｅｒ" is "Owner"). Tests: `test_setup_review1.py::test_s1a05_*`.

Corrected again 2026-12-22 (re-check S1A-R105: "Оwner" with a Cyrillic O, "Οwner" with a Greek one, "Owner" + U+1D159
and "Owner" + an unassigned character were accepted beside "Owner"). Refused too: unassigned characters (category Cn)
and more characters that show as nothing (U+1D159, U+16FE4, U+13430 to U+13455, U+FFFC, U+FFFD); a name that mixes
Latin letters with Cyrillic, Greek or another alphabet with letters drawn like Latin ones (`name_mixed`; Arabic,
Hebrew, Chinese, Japanese, Korean, the Indian alphabets, Thai and the like may stand beside Latin letters). When two
names are compared, Cyrillic and Greek letters drawn like Latin ones count as those, "I", "l", "1" and "|" are one,
"0" and "O" are one, the Persian yeh and kaf are the Arabic ones, and the Arabic stretching line counts as nothing.
What is left is in 1.7. Tests: `test_setup_review2.py::test_s1ar105_*`.

Corrected again 2026-12-22 (second re-check, S1A-R203: "يوسف" with a Persian yeh, "هاتف ۱" with a Persian digit and
"Owner" with a Hebrew samekh for its O were accepted beside the same-looking name). The Persian yeh was taken only as
the dotless yeh; it is now taken as it is drawn: the Arabic yeh at the start and in the middle of a word, the dotless
one at its end. When two names are compared, every digit of every alphabet is the plain digit; the Hebrew samekh, the
Malayalam ttha, the Myanmar wa, the Ethiopic pharyngeal a and the Chinese zero are "o"; the Arabic five and a lone heh
are "o", and an alef is "l", only where they stand next to a Latin letter; the Lisu letters are the Latin capitals they
are drawn as; every apostrophe is one and every hyphen or dash is one; a second dot over an "i" counts as nothing; two
more forms of the heh are the heh. This changes only the comparison: such a name is still accepted when no paired or
waiting phone has one that looks like it. Tests: `test_setup_review3.py::test_s1ar203_*` (25 look-alikes refused, 19
honest names and 8 honest pairs accepted).

Attempts: `POST /api/pair/start` is refused (`409 not_now`) in `DAMAGED` and when 4 phones are paired; otherwise an
attempt is made and waits (in `IDLE` and `LOCKED_OUT` it simply waits for a window: the answer does not tell a
guesser when a code is live, DS24). Limits (DS08): at most 16 attempts held robot-wide, at most 2 live attempts and
3 starts a minute per peer address, at most 10 starts in any 60 s robot-wide; when a limit is reached the NEWCOMER
is refused (`429`), an existing attempt is never dropped, so an owner's attempt cannot be pushed out. An attempt
ends after 600 s (its cookie's Max-Age). Attempt states (seen by the phone): `wait` (whatever the robot state; the
page always shows "Hold the crown for 3 seconds, check the fingerprint, then type the code") -> first phone:
`paired` (pending, then real); later phone: `wait_approval` -> `approved` (after A's confirm) -> `paired` (after
`/api/pair/finish`, pending, then real). A refused approval ends the attempt; the code is already dead.

Later phones also need the 3 s hold before the code appears (CH-01: stricter than the later-phone sentence, which
names only the ring, the code and the confirm). The approver's confirm shows the waiting phone's chosen name and its
network address, the time its code was entered and its tag: 4 capital letters from an alphabet without I and O
(`secrets.choice`), made when the right code is entered and shown on the new phone at the same time. The card asks
"Is the same tag on the new phone in front of you?" and the approver types the 4 letters it sees on the new phone;
a wrong tag refuses the approval (DS06).

"Every paired phone is told": a notice to every paired phone ("A new phone, <name>, was paired at <time>, approved by
<name>"), shown at the top of the page on its next load or long poll, a sign on the eyes for 10 s, and an audit
line. The notice is derived from the phone store (each phone's `told_upto` against every entry's `paired_at`), so a
power cut cannot lose it (DS10). If the waiting phone's code was used by another attempt first, that phone is told
"This code was already used by another device. If that was not you, open Phones on a paired phone, or factory-reset
the robot."

### 2.8 The unlock

setupd keeps its own `UnlockRecord` (CH-16): `holder` (phone id or none), `unlocked_mono`, `deadline_mono`
(`unlocked_mono + 1800`). `POST /api/unlock` from phone P: holder := P, times set, and setupd sends `unlock`
`{"phone":P}` to mindd (3.3); the reply's `ok` is shown ("the brain is not running" when the link is down: page
actions still work on setupd's record, but nothing in the brain is unlocked). A later unlock from phone Q moves the
holder to Q (CH-04). A holder change while a question is pending ends that question as a no (mindd answers it
`phone_answer(False, ...)` with `by="holder_change"`) and tells both phones (DS18); every unlock and holder change is
also a sign on the eyes for 10 s and a notice to every phone (DS02). `POST /api/lock` (from the holder only, with
`by` in its `lock` line: corrected 2026-12-22, S1A-04), the deadline, an
`unlock_ended` event from mindd, unpairing of the holder and 'sign out every phone' clear the holder (and send `lock`
to mindd).

- `UNLOCKED(P)`: holder == P and `mono() < deadline_mono`.
- `FRESH(P)`: `UNLOCKED(P)` and `mono() - unlocked_mono <= 300`.

The FRESH list (the spec's list, 6548, plus CH-02's and CH-03's stricter additions): the API key; MCP servers and the
connector table (with the house classes and every owner answer of decisions 11 and 12); skills; the mode switch;
SSH; unpairing; 'sign out every phone'; 'pair a new phone'; renaming another phone; the memory book (read or edit,
restore, delete, erase everything); retention; factory reset; Wi-Fi changes once a phone is paired. Each of these
routes declares `FRESH` (or `PRESENCE`) in `ROUTES`.

The test does not trust `ROUTES` to say which routes are fresh (DC05): `test_setup_unlock.py` holds, written by hand,
a table from each action of the spec's list (and of CH-02, CH-03 and the S2, S3 additions) to its method and path,
checks that every one exists in `ROUTES` with `FRESH` or `PRESENCE`, and walks them. A second rule is checked on
`ROUTES` itself: every POST route is `FRESH` or `PRESENCE` except this named list: `/api/pair/start`,
`/api/pair/code`, `/api/pair/finish`, `/api/unlock`, `/api/lock`, `/api/question/answer`, `/api/phones/approve`,
`/api/phones/rename` (own phone only; another phone is checked as FRESH inside the handler), `/api/notices/seen`.
Planted fault: "a FRESH route declared SESSION".

**Signs on the eyes.** A "sign" is the set-up frame with one set-up text for 10 s (`setup_ring` with `kind:
"frame"`). The closed list of set-up text keys: `fingerprint` (with the fingerprint on the right eye), `presence`
(with the action's name: sign out every phone, factory reset, erase everything), `pairing_closed`, `phone_paired`,
`unlocked`, `unlock_moved`, `phone_removed`, `phones_signed_out`, `name_conflict`, `everything_erased`. A sign is skipped (the
phones are still told) while a question is pending or while the pairing ring is up; while a sign shows, the `show`
tool is refused as for the ring.

**PRESENCE (DS02).** 'sign out every phone' (S1), factory reset and 'erase everything' (S3) also need a crown hold
at the robot: the POST is checked as FRESH, kept as the one pending presence action (a newer one replaces it), and
setupd raises the set-up frame with the words "Hold the crown to confirm: <action>" for 60 s. A `crown` event of a
hold of at least 3.0 s that STARTED after the frame went up runs it; anything else, or 60 s, drops it. A question
asked meanwhile takes the frame down and drops the action. A presence action is refused (`409 not_now`) while the
pairing ring is up or a question is pending. The hold is never a question's answer (3.6). This is
stricter than the spec (the spec asks only for the fresh unlock); recorded in SPEC-PROPOSALS.md.

No biometrics: setupd has no input other than HTTPS requests, the link and the ports; a static test checks no route
or port takes a picture, a voice sample or a fingerprint reading.

### 2.9 Request checks (in this order, in one middleware, before routing)

0. **The connection gate** (added 2026-12-22, S1A-R109: one device holding 32 silent connections shut everyone out,
   the owner too, because uvicorn's own limit answered 503 before any check below). `gate.py` decides when a
   connection is accepted, before TLS: at most 12 from one address (the next is closed at once), counted over all the
   robot's own addresses together (corrected 2026-12-22, S1A-R201: the table went by the client's address and port,
   so a second connection from the same port to another address of the robot hid the first; it now goes by the
   connection itself, and a request finds its own by both ends); a connection with no request in progress for 10 s is
   closed, an unfinished TLS handshake too; when 128 are held, a newcomer gets in and one connection is closed for
   it: one older than 2 s before a newer one, then of the address that holds the most, an idle one first, the oldest
   first, never one that carried a paired phone's session (what this does not give is in 1.7). Port 80 has its own
   128. A request body must have arrived whole within 10 s (408). Refusals are audited through the throttle (check
   `connections`), and the server's own log takes at most 5 lines of one text a minute, the rest counted (the lines
   of asyncio too: S1A-R201). Tests: `test_setup_review2.py::test_s1ar109_*`,
   `test_setup_review3.py::test_s1ar201_*`, `::test_s1ar205_*`.
   **Memory** (added 2026-12-22, S1A-R301). `server.py` uses its own small protocol class in place of `http="h11"`: it
   stops uvicorn's keep-alive timer when a connection is cut (the timer held each cut connection for 5 s, and after
   that the two held each other), and it lets a connection keep 8 kB each way at a time instead of asyncio's 256 kB in
   and 512 kB out. The TLS context is made anew when it holds 256 sessions of TLS 1.2 (OpenSSL keeps up to 20,480 for
   2 hours). The last wall is `gate.MemoryGuard`: from 84 MB of resident memory on, whatever the cause, the program
   gives back what it can (at most once a second), keeps 16 connections a port, and those of paired phones always, until
   10 s after, and lets in one newcomer a second, so that memory that stays high shuts nobody out for good. It looks at
   every new connection and once a second. Tests: `test_setup_review4.py::test_s1ar301_*`.
   **Before the handshake** (added 2026-12-22, S1A-R401). asyncio takes every waiting connection in one go and starts TLS
   for each, also for those the gate has already hung up on; thousands were alive at once. Now, for each port: a
   connection the other side has already left is closed before anything is built for it; at most 48 are in their
   handshake, and for one more the oldest goes, first one of an address that holds more than a browser's 6; a handshake
   not done after 4 s is ended (looked at once a second); while 32 of those hung up on have not ended yet, no more are
   accepted (they wait in the system's queue). For both ports together: from 68 MB on memory is given back after every
   500 accepted connections, whatever the clock says, and from 78 MB on at most 100 newcomers a second are taken.
   `server.PageProtocol` tells the gate when a handshake is done. A failed handshake no longer leaves asyncio's
   transport holding itself until a garbage collection. Tests: `test_setup_review5.py::test_s1ar401_*`.
   asyncio of Python 3.11, the robot's, ends its round of accepting at the first connection that is refused here and looks
   again in its next round; that of 3.13 goes on to the next one (S1A-R505). The limits hold on both.
   **In the kernel** (added 2026-12-22, S1A-R501). The listening sockets ask for a buffer of 16 kB for sending and 8 kB for
   receiving; every connection inherits them, the kernel takes twice that (32 and 16 kB), and a fixed buffer never grows.
   The largest file of the page (12 kB) fits whole, so an answer never waits in the program for a round trip; a file that
   grows past that fails a test, and the size is then to be looked at again. The socket's own transport below the TLS layer
   keeps 8 kB too (64 kB before). At most 128 connections wait in the system's queue for each port (2,048 before; the rule
   and its price are in 1.7).
   A connection the program closes, or the gate refuses, while something is still on its way to the visitor stays with the
   gate: at most 32 for each port, 10 s each, then it is cut off, which frees the kernel's memory at once; when there are
   more, the one that has waited longest goes. An answer that was not read for 10 s goes with its connection. When the
   program ends it hangs up on whoever is left; before, one visitor that did not read could keep it from stopping. Tests:
   `test_setup_review6.py::test_s1ar501_*`.
1. **Peer address** (`checks.peer_ok`): `ipaddress.ip_address(scope["client"][0])`, an IPv4-mapped IPv6 address
   unwrapped; allowed: IPv4 `10/8`, `172.16/12`, `192.168/16`, `127/8`, `169.254/16`; IPv6 `::1`, `fe80::/10`,
   `fc00::/7`. Everything else, `100.64/10` and every global IPv6 address included, is refused with 403 and an audit
   line (CH-11). The robot advertises only its IPv4 address by mDNS (MdnsPort), so phones on an IPv6 home network
   use IPv4. In the product, loopback (`127/8`, `::1`) and every one of the robot's own addresses
   (`NetworkPort.addresses()`) are ALSO refused (DS13: programs on the robot itself, an owner-added MCP server
   included); `SetupConfig.allow_loopback` (default False, set only by the tests' config object, never from the
   environment or a file) lets the tests use 127.0.0.1.
2. **Host**: the header (port stripped, case folded, one trailing dot removed) must be `risha.local` or one of the
   robot's own interface addresses (NetworkPort `addresses()`), and the port, if given, the served port. Else 421.
3. **Method**: GET (and HEAD for static) or POST only; else 405.
4. **Origin** (POST): required (a missing Origin is refused, CH-12) and equal to `https://<same host>[:port]`;
   `Sec-Fetch-Site`, when sent, must be `same-origin`. Else 403.
5. **Body** (POST; DS07, exact): `Content-Type` is `application/json` (an optional `charset=utf-8` only), else 415.
   The middleware reads the body itself from the ASGI `receive` messages, counting bytes as they arrive, and stops
   with 413 the moment the count passes 65,536, whatever the headers say (a `Content-Length` above 65,536 is refused
   before reading; a chunked body is read under the same count); handlers get only the bytes the middleware read.
   The body is parsed with `json.loads` inside `try` catching `ValueError` AND `RecursionError`, and refused (400)
   when it is not one object or when its nesting is deeper than 8 (checked by an iterative walk with a stack, never
   a recursive one, after parsing; the check of 2026-12-19 found a 64 KiB body nested 30,000 deep raises
   RecursionError in `json.loads` and one nested 5,000 deep parses, so both cases must be handled).
   Every field is then checked for its exact JSON type by the route's body schema (`Route.body`, a dict of field
   name to type): `allow`, `confirm` and `fingerprint_checked` must be JSON `true` or `false` (never a string, never
   `bool()` of anything); ids, names, codes, tags and versions strings of their exact pattern; numbers integers in
   their range; an unknown field refuses the request. Every refusal writes its audit line (`request_refused`) before
   answering, inside a `try/finally`, so an error cannot skip it.
6. **Rate and slots** (DS08; corrected 2026-12-22, S1A-R108: the 32 slots are the program's own, counted in
   `checks.py`; one attempt has at most one code in progress, a second is `429 code_busy`; and the slot is given back
   before the 250 ms wait of a code's answer; corrected again the same day, S1A-R202: a POST takes its slot only when
   its body has arrived whole and in order, every other request at once, and an answer that the other side does not
   read for 10 s, `ANSWER_S`, is given up, audited as `answer_unread`, and its connection closed): PAIR_START as in
   2.7; all POSTs at most 60 a minute per session; at most 4 requests in flight per peer address (the long poll
   counts) and, of the 32 slots, the last 8 only for requests whose session cookie is valid (for all but a POST
   checked before any other work); else 503 with `Retry-After: 5`.
7. **Cookie and token**: per the route's access level (2.5); comparisons with `hmac.compare_digest`.

Every answer carries: `Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self';
img-src 'self' data:; connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'`,
`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control:
no-store`, `Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Resource-Policy: same-origin`. Never an
`Access-Control-Allow-*` header. No `Strict-Transport-Security` (CH-10: after a factory reset the certificate is new;
a browser that kept HSTS would refuse the page with no way to accept the new certificate).

### 2.10 The spec's numbers, in one place

`config.py` holds `CODE_DIGITS=6, CODE_VALID_S=120, WINDOW_S=120, WRONG_MAX=5, LOCKOUT_S=900, MAX_PHONES=4,
SESSION_IDLE_DAYS=90, UNLOCK_S=1800, FRESH_S=300, HOLD_S=3.0`. `test_setup_spec_numbers.py::test_constants_equal_the_
spec_sentences` reads `brain.local_page` from `design/spec.json` and finds each number in its sentence ("6-digit",
"valid 120 s", "for 120 s", "5 wrong codes", "15 minutes", "At most 4", "90 days", "30 minutes", "last 5 minutes",
"crown 3 s"), and `owner_unlock_minutes` in `brain/risha_brain/data/policy_defaults.json` equals 30. None of these
numbers is a motion limit; none changes.

### 2.11 The unpaired view

`GET /api/facts` answers exactly `{"name": <robot name>, "battery": <percent or null>, "mode": "product"|"owner",
"pair": true|false}` (`pair` says whether 'pair this phone' can be tapped now: true unless the store is DAMAGED or 4
phones are paired, so it does not tell when a window or a code is live; DS24). The name and battery come from mindd's
`status` (null when the link is down); the mode from setupd's own mode record. `GET /` without a session renders
only these four and the button. Tests: the key set is exactly these four; every GET route walked without a session
returns 401 or these four facts or a static file; the static files contain no value from the data root (a test
greps them for every secret and name used in the run).

Reading of the conflict C-02 (`processes[7]` "reachable only from a paired phone" against `unpaired_view`): the
four facts are not "the page"; recorded in SPEC-PROPOSALS.md.

### 2.12 The audit log

**Corrected again 2026-12-22 (re-check S1A-R101, major): 96 to 136 pairing requests from unpaired devices pushed the
wrong codes and the lockout off the owner's page, because attempts and evidence shared the same places.** This
paragraph replaces what the one after it says about the same points:
- Every line of the activity answer has a `place`. `kept`: the pairing kinds that matter to the owner (wrong codes,
  lockouts, two devices on one code, phones paired, approved, renamed, removed, unlocks and the rest). `attempts`: the
  five kinds an unpaired device can repeat at will (`pair_start`, `pair_attempt_ended`, `peer_limit`, `pair_no_code`,
  `pair_used_code`). `general`: `setup/audit.jsonl`. `brain`: mindd's lines. The first answer holds the newest 200 of
  EACH place and, beside them, the newest 50 of each kind in it (`pinned`). The page has one list per place; it draws
  all the kept lines, and 50 at a time of the others, each list with its own "Older" button.
- The rule that makes it hold: an unpaired device cannot write a kept kind without a live code, and a live code needs
  a crown hold at the robot in a window that the owner opened (or a robot with no phone yet). A new pairing kind is
  kept unless it is named in `ATTEMPT_KINDS`. Inside a window a guesser can write 5 `pair_code_wrong` and 1
  `pair_lockout`, and those are the lines to be kept.
- `pair_two_devices` (S1A-R102) is always written in full, with address and attempt: once per other attempt that
  sends a used code, at most 5 for one code. Repeats, and attempts past the fifth, are `pair_used_code`, throttled. The
  throttle counts its 16 addresses a minute apart for the two files, and the summary line of refused requests also
  gives the first path of each check.
- Past 4 MB (S1A-R103) attempt lines are no longer only counted: the first of each address and kind in an hour is
  written in full, for at most 16 addresses an hour, the rest counted in one line per kind and hour.
  `pair_attempt_ended` carries the address too. Measured with the full flood from 16 long IPv6 addresses, the file
  grows by less than 0.4 MB a day past the cap (`test_s1ar104_*`), so 30 days stay under its first rotation.
- The tidy by retention days runs daily while setupd runs (S1A-R103), counted on `mono()`, not only at its start.
  Corrected 2026-12-22 (S1A-R204: that was true of WHEN it runs, not of WHAT it deletes; a wall clock 31 days ahead for
  40 s at the wrong moment erased the whole pairing record). The wall clock is now measured against the time really
  passed since setupd started (`boot()`). When it has moved against that by more than `CLOCK_JUMP_S` (120 s) since the
  last tidy, that day's tidy is skipped and audited (`tidy_skipped`, with size and direction). The later tidies count
  the days back from the EARLIER of the two clocks, so a clock that is set ahead for good shortens no line's days, and
  one that was put right only keeps lines a little longer, until the next start. The tidy at start has no such measure:
  see 1.7. Tests: `test_setup_review3.py::test_s1ar204_*`.
- `before=` takes a line's `id` (`<time>/<n>`, n its number among the lines of that time) and skips no line of the
  same time (S1A-R111); a query that is not understood is a `400 bad_query`, never the newest lines without a word.
- A limit that stays: counts not yet written (up to a minute, past the cap up to an hour) are lost when the power is
  cut. The full lines are on the card already.
Tests: `test_setup_review2.py::test_s1ar101_*` to `test_s1ar104_*`, `test_s1ar111_*`, and E2E-07.

**Corrected 2026-12-22 (review S1A-01, major): an unpaired device on the home network could erase the pairing record.**
Every refused request wrote a line; 200 of them pushed the pairing lines off the activity page and 15,000 rotated
them out of every file. Now:
- Two files. `setup/audit_pairing.jsonl` is the pairing record the spec promises (`attempts_logged`): every `pair_*`
  kind, `peer_limit`, `presence_*`, `phone_*`, `phones_signed_out`, `session_lapsed`, `lapse_at_start`, `unlock`,
  `lock`, `lock_refused`, `unlock_ended`, `holder_change`, `idle_fingerprint`. Everything else (refused requests,
  link, store and clock events, start and stop) goes to `setup/audit.jsonl`, rotated as before (1,000,000 bytes, 3
  kept). The pairing file rotates only at 16 MB, 3 copies kept (64 MB in all), and is tidied by the retention days.
- Kinds an unpaired device can repeat at will (`request_refused`, `peer_limit`, `pair_no_code`, `pair_two_devices`)
  are written in full at most 3 times per address and kind per minute, for at most 16 addresses a minute; the rest
  are counted, and at the end of the minute one `audit_summary` line per address and kind gives the count (and, for
  refused requests, the count per check). Every refusal is still accounted for.
- The attempt kinds (`pair_start`, `pair_attempt_ended`, `peer_limit`, `pair_no_code`, `pair_two_devices`) stop
  being written line by line once the current pairing file holds 4 MB; they are then counted (address "capped").
  So an unpaired device can add at most about 5 summary lines a minute to the pairing file once it holds 4 MB
  (about 1 MB a day): 30 days of that fit in the 64 MB kept, and no pairing line of the retention days is rotated
  out by anything an unpaired device sends. Only paired phones and the crown write the other pairing kinds (a
  paired phone sending its 60 requests a minute without a pause would take about a day and a half to fill 16 MB
  and start a rotation: a residual of a phone the owner already trusts).
- `GET /api/activity` gives the pairing record its own 200 places (the newest 200 pairing lines, and beside them the
  newest 200 other lines, setupd's and the brain's), so no number of other lines hides a pairing line; `group=
  pairing` (or `general`), `kind=<kind>` and `before=<time>` filter and page back.
- Appends never follow a symbolic link (O_NOFOLLOW) and write only to a regular file (S1A-11).
Tests: `test_setup_review1.py::test_s1a01_*` (50,000 refused requests from 2,000 addresses, 3,000 codes with no live
code and 3,000 refused starts: every pairing line is still in the files and on the page).

The text below is the design of 2026-12-19; where it says one file, read the two files above.

setupd's own file `setup/audit.jsonl` (CH-26), written with the brain's `AuditLog` class (`policy.py` 134; same
rotation, 0600, retention `audit_days` from `owner_settings.json` or 30, tidy at start and daily). Kinds:
`setup_start`, `clock_set_back`, `request_refused` (route, check, peer), `pair_start`, `pair_hold`, `pair_code_shown`
(no code), `pair_code_wrong` (count, no code), `pair_no_code`, `pair_lockout`, `pair_ok` (phone id, name, by),
`pair_approved`, `pair_refused`, `phone_renamed`, `phone_removed`, `phones_signed_out`, `session_lapsed`,
`unlock`, `lock`, `unlock_ended`, `answer_sent` (question id, allow, phone), `link_up`, `link_down`,
`store_fallback`, `store_damaged`, and (added after the design checks) `clock_jump`, `lapse_at_start`,
`pair_pending_dropped`, `pair_two_devices`, `pair_tag_wrong`, `holder_change`, `presence_asked`, `presence_ok`,
`presence_dropped`, `name_conflict`, `peer_limit`, and the S2/S3 kinds (`table_saved` with version, `key_set` with nothing of the
key, `ssh_on`, `mode_switch`, ...). Never written: a code, a credential, a token, a key, a Wi-Fi password, a memory
text, an SSH key body. `test_setup_audit.py::test_no_secret_in_any_file_or_log` runs a full scripted session and
then searches every file under the data root and every captured log line for every secret value used.

"Shown on the page" (`attempts_logged`, 6553): `GET /api/activity` merges setupd's lines with mindd's lines fetched
by the link verb `audit` (3.3).

### 2.13 Ports (behind each, a fake for the tests; each robot implementation "needs the robot")

| Port | Methods | Robot implementation (needs the robot) |
|---|---|---|
| `MindLink` (3.2) | request, events | the socket served by mindd |
| `NetworkPort` | `addresses()`, `interfaces()`, `ap_start(ssid, password)`, `ap_stop()`, `scan()`, `connect(ssid, password)` | NetworkManager through polkit |
| `MdnsPort` | `publish(name, ipv4)`, `on_conflict(callback)` | the system's mDNS responder, configured never to rename itself on a name conflict (DS17); a conflict calls back: audit `name_conflict`, an owner notice, a sign on the eyes |
| `FactoryData` | `ap_password()`, `robot_name()` | the factory card data |
| `UnitControl` | `start(unit)`, `stop(unit)`, `active(unit)` | systemd through polkit |
| `SshPort` | `set_owner_key(line)`, `enable()`, `disable()`, `state()` | the root helper units (CH-23) |
| `ResetPort` | `factory_reset()` (erase key slots, then make afresh) | root helper; LUKS |
| `FileOwner` | `chown(path, user, group)` | real users |
| `HouseServerPort` (S2) | `devices()`, `scene_devices(id)`, `sources(entity)` | the house server on the home network |
| `McpProbePort` (S2/S3) | `tools(server)` | network MCP servers; local ones through mindd |

`fakes.py` gives each port an in-memory fake that records calls; every robot implementation raises
`NeedsRobot("<spec path>")` and is listed in section 5 as "needs the robot".

### 2.14 The injectable clock

Every module takes a `Clock`; nothing calls `time.time()` or `time.monotonic()` directly (a static test greps
`risha_setup/` for those names outside `clock.py`). `FakeClock.advance(s)` moves both readings; `set_wall(t)` moves
only the wall reading (to test a set-back or a forward jump).

`LapseClock(clock, path)` (DS04, DC02): at start it reads `setup/clock.json` `{"counted", "wall_at_save"}` (absent:
counted 0, the wall now), takes `gap = max(0, wall() - wall_at_save)`, sets `base = counted + gap` and `mono0 =
mono()`, and saves at once (audit `lapse_at_start` when the gap alone lapses a phone; `clock_jump` direction "back"
when `wall() < wall_at_save`). `counted()` is `base + (mono() - mono0)`. Once a minute and at stop it saves
`{"counted": counted(), "wall_at_save": wall()}`; when `wall()` has moved by more than 120 s from what `mono()`
predicts since the last save, it writes `clock_jump` with the size and direction, and nothing else changes. The file
is written with `keep_prev`; a corrupt file falls back to its `.prev` (at most a minute older). If both are bad,
counted restarts at the largest `last_used_counted` in the phone store (no phone can then be shown as used in the
future, and none lapses because of the lost file), with audit `store_fallback`; the time lost is at most the time
since the last use of the most recently used phone, and this is written on the page. A 1 s tick task ends windows, codes and lockouts and tells mindd to take
the ring down; tests drive `tick()` directly.

## 3. The link to the brain (decision 2)

### 3.1 The socket

- Served by mindd at `/run/risha/mind.sock` (configurable: `--setup-socket`, environment `RISHA_SETUP_SOCKET`, or
  `app_defaults.json` key `setup_socket`, default `null` = no socket, exactly today). Folder risha:setup 0750,
  socket 0660 risha:setup.
- `asyncio.start_unix_server(..., limit=65536)`. On each connection the bridge reads `SO_PEERCRED` and closes the
  connection at once unless the peer uid equals the configured `setup_uid` (on the robot `pwd.getpwnam("setup")`;
  tests: their own uid, and a refused case by setting another uid). One connection at a time: a new one from the
  setup uid closes the old one (setupd restarted).
- Framing: one UTF-8 JSON object per line, at most 65,536 bytes with the newline. A longer line, invalid JSON, a
  non-object, a missing or non-integer `id`, or an unknown `op` gets `{"id": <id or null>, "ok": false, "error":
  "bad_line" | "unknown_op"}` and an audit line `link_bad_line` with the reason only (never the content). Three bad
  lines in 10 s close the connection.
- The first request must be `hello`; anything else first gets `error: "hello_first"` and the connection closes.
- Requests: `{"id": n, "op": "<verb>", ...args}`. Every argument is checked for its exact JSON type and pattern
  before anything runs (DS07): `allow` and `on` are JSON `true` or `false` (a string such as "false" is `bad_args`,
  never `bool()` of it), `phone` matches `^p_[0-9a-f]{8}$`, `question` matches `^[0-9a-f]{16}$`, numbers are integers
  in range; an unknown argument is `bad_args`. Replies: `{"id": n, "ok": true, ...}` or `{"id": n, "ok": false,
  "error": "<code>"}`. Error codes (closed list): `bad_line`, `unknown_op`, `bad_args`, `hello_first`,
  `no_question`, `stale_question`, `not_holder`, `not_unlocked`, `not_fresh`, `question_pending`, `ring_not_up`,
  `refused`, `failed`.
- Events (mindd to setupd, after `subscribe`): `{"ev": "<name>", ...}` with no `id`.
- Every verb is audited in mindd's audit log as kind `setup_link` with `op`, `ok`, `error` and `phone` (when given),
  and nothing else of the arguments (S3 memory verbs: file names and lengths only).

### 3.2 setupd's side (`risha_setup/link.py`)

`MindLink(path, clock)`: connects, sends `hello`, then `subscribe`; reconnects every 2 s while down; `request(op,
**args, timeout=5)` returns the reply or raises `MindDown`; events go to `on_event`. While down, the page says "the
brain is not running" and every route that needs mindd answers 503; setupd's own routes keep working. On connect
setupd sends `status`, and, if its record holds the ring (state `NO_PHONE` or `WINDOW`), `setup_ring`. It also sends
`setup_ring` again on every `question_ended` event while its state is still `NO_PHONE` or `WINDOW` (with the
window's remaining seconds; DC11, DS08), so a question never leaves a robot with no phone needing a restart. Until
the first phone is paired the ring stays up and the model's `show` tool is refused; the unpaired page says "The
robot's eye timers and pictures are paused until the first phone is paired" (DC11).

### 3.3 The verbs

S1 verbs:

| op | args | reply | mindd checks | brain functions it calls |
|---|---|---|---|---|
| `hello` | `proto: 1` | `proto, mode` | proto is 1 | none |
| `status` | | `name, battery, mode, unlock: {active, left_s, holder}, question: {question} or null, ring: bool` | none | `Policy.role`, `unlock_remaining_s`, body battery |
| `subscribe` | | `ok` | none | `RishaApp.on_event` listener |
| `unlock` | `phone` | `left_s` | `phone` matches `^p_[0-9a-f]{8}$`; mode product | `Policy.unlock_owner("local_page", by=phone)`; bridge records holder, `unlocked_mono`, deadline. When the holder changes while a question is pending, the bridge first ends that question as a no (`phone_answer(False, question=<id>, phone=<new>)` with `by="holder_change"`, event `question_ended {why: "holder_change"}`; DS18) |
| `lock` | `phone` | `ok` | none | `Policy.lock()`; bridge clears holder |
| `question` | `phone` | the pending question (`question, phone_text, confirm_by, lang, expires, left_s`) or null | `phone` is the holder and the policy is unlocked | the bridge's copy of the last `confirm_asked` event |
| `answer` | `question, allow, phone` | `ok` | `allow` is JSON true or false (else `bad_args`); a question is pending; `question` equals its id (else `stale_question`); `phone` is the holder (else `not_holder`); `Policy.role == "owner"` (else `not_unlocked`) | `RishaApp.phone_answer(allow, question=..., phone=...)` |
| `reload` | `phone, what: ["table"]` (S2 adds `"house_devices"`, S3 `"settings"`, `"skills"`, `"servers"`) | `loaded: {what: bool}, why` | FRESH(phone) as mindd knows it | `await RishaApp.reload_owner_files()` (3.5, dated note) and the S2/S3 readers |
| `setup_ring` | `on, seconds` (0 = until cleared), `kind`: `"ring"` (pairing, the default) or `"frame"` (the set-up frame without the ring: the idle fingerprint, a presence request, "pairing closed", a sign; DS02, DS14) and, for `"frame"`, `text` (one of a closed list of set-up texts, by key) | `ok` | `on`: no question pending (else `question_pending`) | `eyes.clear_show()` then `eyes.setup_ring(True, kind=..., text=...)`; the bridge records `ring_until` and `layer_up_at` (the monotonic time the layer went up, used by 3.4) |
| `show_code` | `code, seconds` | `ok` | ring up (else `ring_not_up`); code is 6 digits | `eyes.setup_code(code, seconds)` (LEFT eye). The code goes nowhere else: no event, no audit field, no speech |
| `show_fingerprint` | `text, seconds` | `ok` | the set-up layer up (ring or frame) | `eyes.setup_fingerprint(text, seconds)` (RIGHT eye, always inside the set-up frame; DS14) |
| `clear_setup` | | `ok` | none | `eyes.clear_setup()` |
| `audit` | `since, limit<=200` | `lines` | none (lines are already redacted by AuditLog) | `Policy.audit.entries` |
| `notices_read` | `since` | `notices` | none | the bridge's copy of `notify_owner` calls |

S1 events (names and keys as U2's message shapes, decision 2; DC15): `asked {question, expires, left_s, tool,
confirm_by, lang, phone_text, text}` (`question` is the question id; `expires` is the monotonic time,
`CLOCK_MONOTONIC` seconds, shared by every process on the robot, when the question's window ends; `text` is the
spoken question), `answered {question, allow, by}`, `question_ended {question, why}`, `unlock_ended {why}`,
`crown {held_s, started, layer}` (only when no question is pending, only for a hold of at least 3.0 s, and only
while the set-up layer is up or, with the layer down, when no remote session is active; `started` is on the
monotonic clock; `layer` is `"ring"`, `"frame"` or `null`), `ring_down {why: "question"|"timeout"|"cleared"}`,
`notice {kind, text, ts}`. Where this design first used other names (`question_id`, `audit_read`), U2's names
replace them; the brain's own `confirm_asked` event keeps the new key `question_id` (it is the brain's event, not a
link message).

S2 adds nothing new on the link beyond the `reload` parts. S3 verbs (each needs FRESH(phone), re-checked by mindd):
`memory_read {phone}` -> `{files: {name: {text, version}}}`; `memory_write {phone, file, text, version}` (whole-file,
refused when `version` differs); `forgotten_list {phone}` -> `[{id, file, text, day}]`; `note_restore {phone, id}`;
`note_delete {phone, id}`; `erase_everything {phone, confirm: "ERASE"}`; `skills_list {}` -> `[{name, state}]`;
`skill_dry_run {phone, folder}` -> `{ok, why}`; `key_changed {phone}` (mindd restarts its model session at the next
turn boundary); `probe_server {phone, server}` (S3 last: an internet MCP server's tool list read by mindd, CH-22).
S3 event: `skill_approved {question, name, folder, files, by}` (decision 7).

**What mindd re-checks itself (R-06, decision 2).** `FRESH(phone)` in the bridge means: `Policy.role == "owner"`,
the bridge's holder is `phone`, `monotonic() - unlocked_mono[phone] <= 300` and the bridge's deadline has not passed.
It applies to `reload` (CH-17) and every S3 verb that reads or writes memory, erases, or changes permissions or
secrets. `answer` needs the holder and the unlock, not freshness. A planted test sends each of these verbs without an
unlock, with another phone's unlock, and 301 s after the unlock: every one is refused by mindd even though the fake
setupd sent it (`test_setup_link_mind.py::test_mind_rechecks_freshness_itself`).

### 3.4 The question id (decision 3)

Brain changes (in `app/session.py`, after the MIND lane's work is committed):

- `_confirm(req)` (line 877): makes `qid = secrets.token_hex(8)`, keeps it as `self._confirm_qid`, sets
  `self._confirm_answered_by = None`, and adds `question_id=qid` to the `confirm_asked` event (a new key). Before it
  speaks, if `getattr(self, "setup_bridge", None)` holds the set-up layer up (ring, frame or sign), it takes it down
  (event `ring_down` why `question`, CH-14; setupd then kills a live code and drops a waiting presence action). After the answer it sets `req.answered_by = getattr(self, "_confirm_answered_by", None)`.
- `phone_answer(allow, question=None, phone=None)` (line 952): the bridge passes `allow` only after checking it is a
  JSON boolean (3.1; `bool("false")` is True, DS07); with no pending question, False (as today); with
  `question` given and not equal to `getattr(self, "_confirm_qid", None)`, emits `confirm_ignored` with why "an answer
  for another question" and returns False; else sets `_confirm_answered_by = "phone:" + phone` (or `"phone"`),
  resolves, emits `confirm_answer` with `by="phone"` and, when given, `phone=phone` (a new key). Called with only
  `allow`, it behaves exactly as today (the console, the frozen driver).
- `crown_hold` (line 902): where a hold answers, it also sets `_confirm_answered_by = "crown"`. The spoken-yes path
  sets `"voice"`.
- **The hold must start after the question finished (DS03; spec `confirmation.physical`, 6503: "started after the
  question has finished").** Today `crown_hold` never looks at `started` (the check of 2026-12-19 ran the real
  function: a hold that started 2.5 s before the question was asked answered it, `allowed`). The change: `_confirm`
  keeps `self._confirm_asked_at` (as today) and the speech side sets `self._confirm_spoken_at` (the app clock) when
  the question's own utterance has finished playing (the moment `_question_still_spoken()` first becomes False after
  the question; where speech ends is in the speaking loop the MIND lane owns, so the line is added there in this
  lane's step, after the MIND lane's work is committed). In the pending-question branch, after the existing
  too-short and still-spoken checks and before the phone-only check: when `started` is given and is earlier than
  `getattr(self, "_confirm_spoken_at", None) or self._confirm_asked_at`, the hold is no answer: event
  `confirm_ignored` why "the hold started before the question finished", return `"too_early"`. And when the set-up
  bridge reports that the set-up layer was up at `started` (`b.layer_was_up_at(started)`), the hold is no answer:
  why "the hold started under the set-up ring", return `"setup_hold"`. When `started` is None (the console, tests,
  the frozen driver's `crown_hold(CROWN_HOLD_S)` at run.py 366), the result is today's: the frozen driver rule. The
  eye board's driver on the robot ALWAYS passes `started` (a test of the eye port checks it), so the None case does
  not occur on the robot. Clocks: `started` is on the app clock (`self.clock()`), as the remote-camera branch
  already uses it; the bridge converts it to the monotonic clock as `mono() - (self.clock() - started)` before
  comparing with `layer_up_at` and `layer_down_at`.
- `policy.ConfirmRequest` (policy.py 118) gains `answered_by: str | None = None`; `Policy.authorize`'s confirmation
  audit line (line 1292) adds `by=getattr(req, "answered_by", None)` (a new key). The audit line then says which
  phone answered.
- The bridge forwards `asked` with the id; `answer` carries it back. A late or wrong id approves nothing.

### 3.5 The reload of the owner table (decision 5)

**Dated note, 2026-12-22 (fix round 2 of the house step, HOUSE-R101 to R103).** Reading a large table on the event loop held a
stop back. `Policy.replace_owner_table` below is therefore gone. `Policy.prepare_policy_folder` reads, checks and works
out both files in a thread, and `Policy.apply_policy_folder` puts the result in force on the event loop;
`RishaApp.reload_owner_files()` does both and must be awaited. The rules (1) to (4) below hold as written. Also refused
whole: a tool row that no own server of the robot has, two rows that are one tool in two spellings, and `devices` on a row
that is no scene or group. See `ROUND-7-SETUP.md`, "The house step, brain side: fix round 2".

**Dated note, 2026-12-22 (fix round 3 of the house step, HOUSE-R201 to R205).** (1) A question for a call that reaches many
devices names the locks, doors, alarms and cameras that the owner's table or the house's list knows there, in place of the
general warning; the phone text lists them first. A page that shows a question again must pass on `ConfirmRequest.strict`
(built by `Policy.confirm_request`). (2) A house call that names more than 100 devices is refused whole (rule
`house_too_many`). (3) A tool row may write its tool in full, `mcp__<server>__<tool>`; with another server's name in front, the
product's door refuses the file. (4) In-process, a `devices` list on a row that is no scene or group is read, not ignored:
where the row is a crown question, a member that needs the phone makes it the phone's. The product's door refuses the key there.

**Dated note, 2026-12-23 (closing change of the house step, HOUSE-R301 to R308).** (1) The general warning stays beside the
named devices unless the brain knows everything the call reaches. A page that shows a question again must pass on
`ConfirmRequest.reach_known` too (without it the warning stays). (2) A tool row may also be written `<server>__<tool>`; with
the name of another server of the file, or of the robot's own, in front, the product's door refuses the file.

Brain changes in `policy.py`:

- `Policy.replace_owner_table(path) -> (bool, str)`: (1) `self.table_file_ok(path)` (instance lookup, so the frozen
  driver's override still works); (2) open ONCE with `os.open(path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)`, `os.fstat`
  the open file and, unless `table_file_ok` is overridden on the instance (`"table_file_ok" in vars(self)`: the
  frozen driver's case, which passes over the owner check on purpose), apply the same owner and mode rules to that
  `fstat` result and refuse the file when its folder is writable by the brain's uid or by a group the brain is in
  (DS20: no check-then-open-by-name gap, no symbolic link, no folder the brain could swap files in); then read and
  parse from that descriptor; (3) validate the whole file into NEW objects: `servers` a dict
  of dicts whose values are exactly `allow`, `confirm` or `never` (another value refuses the file, where today it was
  silently dropped: stricter); `house` a dict of dicts; `guests_may_use_comfort` absent or bool; `owner_name` absent
  or a string; every S2 key as 4.2.4 says; unknown top-level keys and unknown row keys are ignored, never a reason
  to refuse (DC06; corrected 2026-12-22, item 14 at the top: the product's door refuses them); (4) only when all is valid, assign at once: `connectors.servers` = a deep
  copy of the default servers (taken once, at the first load, before any row is laid over) updated with the file's
  rows; `house_table` = the file's rows; `guest_house_allowed` = the file's value or `GUEST_HOUSE_CONTROLS_DEFAULT`
  (False); `owner_name` = the file's or None; the S2 keys; `self._grants.clear()`; audit `owner_table_loaded`.
- A refused file: the defaults (as above with no file), `_grants` cleared, audit `owner_table_refused` with the
  reason, and the app sends an owner notice `owner_table_refused`. None of its rows applies. (Added 2026-12-22, item 16
  at the top: a refused RELOAD keeps the stricter rows of the table that was in force.)
- `load_owner_table(path)` keeps its name and return shape and calls `replace_owner_table(path)`. On a fresh policy
  (start, and the frozen driver) the result equals today's merge, except that a refused file no longer leaves its
  `servers` rows applied (U2's G-TABLE-PARTIAL; stricter).
- `RishaApp._attach_state` (session.py 374-409) keeps its call; an absent file gets one audit line
  `owner_table_absent` (new); a refused one also a notice.
- After a reload the app also refreshes `memory.owner_names` from `owner_name`.
- Every other file of the policy folder that the brain reads (`house_devices.json` in S2; `owner_settings.json`,
  `skills_approved.json`, `servers.json` in S3) goes through the same open-once check, `table_file_ok` included
  (DC07). What a refusal means, always the stricter case: a snapshot that EXISTS but is refused, unreadable, or whose
  `gen` differs from the table's (DS10) makes every call that names a device by name or area security; a refused
  settings file keeps the spec's retention defaults; a refused skills list approves no skill; a refused servers
  file loads no owner server. Each refusal is an audit line and an owner notice. A file that is absent means today.
- setupd sends `reload` right after each save, inside the same fresh unlock. When mindd is down or refuses the reload
  (for example because the brain restarted and is locked), the saved file is still the one the brain reads at its next
  start, and the page says "Saved. The robot will use it after its next restart, or unlock and tap Apply." (`Apply`
  is `POST /api/apply`, FRESH, which only sends `reload`.)

Tests (`test_setup_reload.py`): `test_reload_drops_a_removed_allow_row` (U2's reload.py experiment as a test),
`test_reload_without_the_switch_key_turns_guests_off`, `test_refused_file_applies_no_row` (partial.py),
`test_refused_reload_gives_defaults_an_audit_line_and_a_notice`, `test_reload_clears_grants`,
`test_wrong_value_refuses_the_file`, `test_unknown_keys_are_ignored` (DC06; since 2026-12-22 for the in-process door), `test_symlinked_table_refused` and
`test_table_in_a_folder_the_brain_can_write_refused` (DS20), `test_every_policy_file_gets_the_owner_check` (DC07, one
case per file, S2 and S3 files as their stages land), `test_evaluation_table_loads_as_before` (`persona/evals/owner_connectors.json`
loaded through run.py's `apply_owner_table` gives the same `connector_decision` for every tool and the same
`entity_class` for every row as the merge did; the expected values are computed in the test from a copy of the
merge function kept in the test file as the oracle).

### 3.6 The eyes and the crown (decision 4)

Brain changes:

- `body/devices.py` `SimEyes` (line 65) gains `setup_layer` (bool), `setup_ring(on, seconds=0, kind="ring",
  text=None)` (`kind` "ring" draws the set-up frame with the ring, "frame" the set-up frame alone with one set-up
  text), `setup_code(code, seconds)` (records eye "left"), `setup_fingerprint(text, seconds)` (eye "right", always
  inside the set-up frame), `clear_setup()`. The set-up frame is a picture only these methods draw; the `show`
  tool's kinds cannot make it (DS14). The real eye
  driver gets the same methods; its wire format to the eye boards is a design note for the eye firmware (not the
  spine protocol, which carries no eyes: `protocol/PROTOCOL.md` 512-515). Needs the robot.
- `tools/toolbox.py` `_show` (line 364): when `getattr(eyes, "setup_layer", False)`, it draws nothing and returns the
  tool's ordinary result text "The eyes are showing the set-up ring right now; nothing else can be shown." The tool's
  name and arguments do not change.
- `app/setup_bridge.py` (new): `SetupBridge(app, path, setup_uid, clock=time.monotonic)`; `ring_up()` (true while
  the set-up layer, ring or frame, is up); `layer_was_up_at(t_mono)` (from the recorded up and down times, kept for
  the last 10 minutes); `take_ring_down(why)`; `crown(held_s, started)`; `idle_crown(held_s, started)`; the verb
  handlers; the 1 s tick (ring timeout, the monotonic unlock
  deadline: at the deadline, if the policy is still unlocked from `local_page`, `policy.lock()` and event
  `unlock_ended` why `deadline`); forwards `confirm_asked`, `confirm_answer`, `confirm_ignored` and notices as events.
- `app/session.py` `crown_hold`: after the pending-question branch (changed only as 3.4 says) and before the
  remote-session branch, `b = getattr(self, "setup_bridge", None); if b is not None and b.ring_up(): return
  b.crown(held_s, started)`, which forwards `crown {held_s, started, layer}` when `held_s >= 3.0` AND the hold
  started at or after the moment the current layer went up (`layer_up_at`; with `started` None, `now - held_s` is
  used: on the robot `started` is always given) and returns `"setup_hold"`; a hold that started earlier is not
  forwarded and returns `"setup_hold_too_early"` (a code or a presence action must follow a hold made after the eyes
  asked for it, DS03's reasoning); a shorter hold returns `"setup_too_short"` (CH-15). After the remote-session branch (unchanged), where today it
  returns `"nothing_pending"`: `if b is not None: return b.idle_crown(held_s, started)`, which forwards `crown {...,
  layer: null}` for a hold of at least 3.0 s and returns `"setup_idle_hold"`, else `"nothing_pending"`. setupd uses an
  idle hold for one thing only: in state `IDLE` with no presence action waiting, it shows the fingerprint inside
  the set-up frame for 30 s (no ring, no code, no pairing; DS02, DS14); a presence action waiting (2.8) is run by a
  hold that started after its frame went up, which goes through `crown` because the frame is up.
- Touch meaning (DC14): the set-up layer changes only what a reported HOLD does (above). The touch path for wake and
  interrupt (spec `sensors touch_crown`; in the brain today `RishaApp.interrupt()`, session.py 1634, "barge-in without
  a new utterance (crown touch)", separate from `crown_hold`) is not changed: a touch while the set-up ring or frame
  is up still interrupts Risha (and wakes it, where the wake is built), as `confirmation.physical` (6503) says for
  any touch outside the confirm ring. Test: `test_setup_eyes.py::test_touch_still_interrupts_with_the_ring_up`.
- `RishaApp.notify_owner` stays the hook; the bridge wraps it so a notice is written to the file as today and also
  sent as an event.
- `app/stack.py` `make_stack(..., setup_socket=None, setup_uid=None)` starts the bridge when `setup_socket` is given
  and closes it in `Stack.close`; `app/__main__.py` gets `--setup-socket`; `data/app_defaults.json` gets
  `"setup_socket": null` with an `_about` line.

How "show the set-up ring", "show the code on the left eye", "show the fingerprint on the right eye" and "the crown
was held 3 s" travel: setupd -> `setup_ring` -> bridge -> `eyes.setup_ring`; eye board reports a hold -> mindd
`RishaApp.crown_hold(held_s)` -> bridge -> event `crown` -> setupd's `Pairing.on_hold` -> `show_code` and
`show_fingerprint` -> bridge -> eyes. Fakes: `SimEyes` records; tests call `app.crown_hold(3.0)` as the eye board
would.

With no setupd (no socket configured): no bridge; `crown_hold` and `phone_answer` behave as today; `show` is never
refused (the layer is never up); the event gains only the `question_id` key; the round 6 suites pass unchanged
(`test_setup_link_mind.py::test_no_socket_means_today` runs a crown answer, a phone answer, a timeout and a show
with the bridge absent and compares events and audit lines with the expected round 6 ones, keys added excepted).

### 3.7 Who owns which brain function change (decision lanes)

All brain edits above are SETUP-lane changes made after the MIND lane's work is committed: `policy.py`
(`ConfirmRequest.answered_by`, `unlock_owner(by=)`, `replace_owner_table`, the `by` audit key, the S2 key readers),
`app/session.py` (`_confirm`, `phone_answer`, `crown_hold`, `_attach_state`), `app/setup_bridge.py` (new),
`app/stack.py`, `app/__main__.py`, `body/devices.py` (SimEyes set-up layer), `tools/toolbox.py` (`_show` refusal),
`data/app_defaults.json` (`setup_socket`, the key path note), `house_rule.py` (S2 readers only), `app/skills.py`
(S3), `app/memory.py` (S3: list, restore, delete of forgotten notes, erase everything), `brain/docs/RUN_ON_ROBOT.md`
(decision 6), and one line in the speaking loop that records `_confirm_spoken_at` (3.4, DS03).

Two links to the MIND lane's own work that the stages lean on (DC13):
- Decision 19 (a background task still running when the owner's unlock ends is cancelled, nothing of it spoken or
  kept, a notice names the task) must fire on EVERY end of the unlock, including when the bridge calls
  `Policy.lock()` (the page's Lock, the bridge's monotonic deadline, a holder's unpairing, 'sign out every phone'),
  not only when the policy's own time runs out. S1 checks it: `test_setup_link_mind.py::test_page_lock_cancels_a_
  background_task` (page Lock while a background task runs: the task is cancelled and nothing of it is spoken). If
  the MIND lane's hook is tied to the timer only, S1 asks that lane to tie it to `Policy.lock()` before S1 lands.
- Decision 17 changes `app/house_line.py`, whose `_security_hint` is what `Policy._row_words_ok` (`policy.py`
  1116-1128) uses; decisions 11 and 12 change `_row_words_ok` next (S2). S2 starts from the MIND lane's committed
  `house_line.py` and re-runs that lane's house-line tests unchanged.

## 4. The stages

### 4.1 S1: the core

Files: section 2.2's S1 files; the brain changes of 3.4, 3.5, 3.6; `brain/tests/setup/` (below);
`brain/tests/setup/e2e/pair.mjs` (Playwright, run separately, results recorded).

Tests (pytest, in-process through a small ASGI driver `tests/setup/asgi.py` that builds the scope by hand, plus a few
over real TLS on 127.0.0.1):

| File | Tests and what each proves |
|---|---|
| `test_setup_spec_numbers.py` | `test_constants_equal_the_spec_sentences` (2.10) |
| `test_setup_store.py` | `test_crash_at_each_step_leaves_old_or_new`; `test_prev_is_used_when_the_file_is_bad`; `test_damaged_phone_store_is_not_empty` (no pairing, page says reset); `test_file_modes` (every file and folder of 2.3, the setgid folders included); `test_writes_only_under_the_data_root`; `test_crash_between_files_leaves_the_stricter_case` (DS10); `test_prev_never_brings_back_a_revoked_credential` (DS11) |
| `test_setup_clock.py` | `test_set_back_clock_never_keeps_a_credential_alive`; `test_forward_jump_while_running_lapses_nothing` (DS04, DC02); `test_set_back_while_running_keeps_nothing_alive`; `test_off_time_counts_once_at_start`; `test_counted_time_survives_a_restart`; `test_clock_file_lost_falls_back_without_lapsing`; `test_windows_ignore_the_wall_clock`; `test_no_direct_time_calls` (static) |
| `test_setup_certs.py` | `test_certificate_made_once_and_kept`; `test_new_certificate_after_reset`; `test_certificate_fields` (P-256, SAN, CA false, serverAuth, 20 years); `test_fingerprint_for_eye_is_8_groups_of_the_sha256`; `test_page_never_prints_the_fingerprint`; `test_key_file_0600` |
| `test_setup_server.py` (real TLS) | `test_tls_below_1_2_refused`; `test_plain_http_on_the_tls_port_fails`; `test_client_sees_the_fingerprint_the_eye_shows`; `test_x_forwarded_for_is_ignored`; `test_binds_only_the_network_ports_addresses` (TLS-07, fake NetworkPort with two interfaces) |
| `test_setup_offline.py` | `test_no_outbound_connection` (KEY-08, HSE-11, OTH-02: a socket guard allows only 127.0.0.1 test servers and the fakes) |
| `test_setup_views.py` | `test_pairing_screen_says_https_and_warning` (DS15); `test_after_pairing_warning_means_stop_text` (DS02); `test_unpaired_page_says_timers_paused_until_first_phone` (DC11); `test_every_i18n_key_in_both_languages` |
| `test_setup_pairing.py` | `test_first_phone_crown_then_code`; `test_hold_of_2_9_s_does_nothing_3_0_opens_the_code`; `test_code_is_6_digits_on_the_left_eye_and_never_spoken` (the fake link's whole log and mindd's events and audit hold no code); `test_fingerprint_on_the_right_eye_with_the_code`; `test_code_is_single_use`; `test_code_dead_at_120_s`; `test_five_wrong_codes_end_pairing_for_15_minutes`; `test_lockout_survives_a_restart_and_off_time_does_not_count`; `test_code_without_a_live_code_is_not_counted`; `test_codes_compared_in_constant_time` (spy on `hmac.compare_digest`); `test_at_most_four_phones`; `test_pair_new_needs_a_fresh_unlock`; `test_later_phone_needs_the_hold_too`; `test_later_phone_needs_the_approver_confirm`; `test_a_third_phone_cannot_confirm`; `test_window_ends_at_120_s_and_the_ring_goes_down`; `test_hold_with_a_phone_paired_and_no_window_opens_no_pairing`; `test_every_paired_phone_is_told`; `test_code_used_by_another_device_is_told`; `test_attempts_are_bounded`; `test_last_phone_cannot_be_removed` (CH-32); `test_only_unpair_and_reset_remove_pairings` (RST-03, walks every route and event); added after the design checks: `test_code_field_only_after_the_fingerprint_step` and `test_phone_list_shows_when_and_by_what_each_was_paired` (DS01); `test_holder_change_unpair_and_pairing_are_shown_on_the_eyes_and_told` (DS02); `test_second_device_with_the_used_code_blocks_the_approval`, `test_approval_card_and_new_phone_show_the_same_tag`, `test_name_with_format_characters_or_a_paired_name_refused` (DS06); `test_per_peer_limits_and_newcomer_refused`, `test_owner_attempt_is_never_pushed_out`, `test_lockout_shown_with_the_guessing_address` (DS08); `test_pending_first_phone_dropped_when_never_confirmed`, `test_pending_entry_becomes_real_on_its_first_request` (DS12); `test_lockout_written_before_the_answer` (DS21); `test_second_finish_refused` (DS22); `test_no_live_code_answer_equals_a_wrong_code_answer` and `test_attempt_state_never_tells_a_live_code` (DS24); `test_notice_derived_from_the_store_survives_a_cut` (DS10) |
| `test_setup_sessions.py` | `test_credential_is_32_random_bytes_and_the_cookie_flags_are_exact`; `test_store_holds_only_the_hash`; `test_unused_90_days_lapses`; `test_use_renews`; `test_cookie_renewed_on_use` (DS05: the answer that writes `last_used` carries the same cookie with a fresh Max-Age); `test_renaming_another_phone_needs_fresh` (DS19); `test_lapsed_credential_is_revoked_for_good`; `test_unpair_ends_the_credential_at_once`; `test_sign_out_every_phone_ends_the_others_and_renews_mine`; `test_token_changes_with_the_credential`; `test_lapsed_last_phone_does_not_open_pairing` (CH-33) |
| `test_setup_unlock.py` | `test_unlock_tells_mind_which_phone`; `test_every_fresh_route_refused_without_unlock_with_another_phones_unlock_and_after_300_s` (driven by the hand-written table of the spec's list, compared with `ROUTES`; DC05); `test_every_post_route_is_fresh_except_the_named_list` (DC05); `test_sign_out_every_phone_needs_a_crown_hold` and `test_presence_hold_must_start_after_the_frame` (DS02); `test_holder_change_ends_the_pending_question_as_no` (DS18); `test_unlock_ends_after_30_minutes`; `test_a_new_unlock_moves_the_holder`; `test_page_actions_work_with_mind_down`; `test_no_biometric_input` (static) |
| `test_setup_requests.py` | `test_every_state_changing_route_refuses_each_missing_check` (for every POST route in `ROUTES`: no cookie, wrong cookie, no token, another session's token, missing Origin, foreign Origin, foreign Host, form body, text body, oversize body: each refused); `test_no_cross_origin_header_on_any_answer`; `test_options_is_refused`; `test_public_peer_is_refused`; `test_foreign_host_is_refused_before_routing`; `test_http_listener_answers_only_a_fixed_redirect`; `test_security_headers_on_every_answer` (and no HSTS); `test_route_table_is_the_router`; `test_no_terminal_no_command_no_sign_in_route` (OTH-01, SSH-04, KEY-07); added after the design checks: `test_body_counted_while_received_chunked_and_oversize_refused`, `test_deep_nesting_is_400_not_500`, `test_string_false_is_not_a_boolean`, `test_unknown_field_refused`, `test_refusal_audited_even_when_a_handler_fails` (DS07); `test_own_address_and_loopback_refused_in_product` (DS13); `test_session_slots_kept_under_a_flood` (DS08) |
| `test_setup_unpaired.py` | `test_unpaired_answer_has_exactly_four_facts`; `test_no_get_route_tells_an_unpaired_visitor_more`; `test_static_files_hold_no_data` |
| `test_setup_audit.py` | `test_pairing_attempts_and_failures_are_audited_and_listed`; `test_no_secret_in_any_file_or_log`; `test_audit_tidy_keeps_the_owner_figure` |
| `test_setup_link_client.py` | `test_reconnects_and_resends_the_ring`; `test_ring_raised_again_after_question_ended` (DC11); `test_mind_down_gives_503_on_mind_routes_only`; `test_reply_timeout`; `test_mdns_conflict_never_renames` (DS17) |
| `test_setup_link_mind.py` | `test_peer_with_another_uid_is_refused`; `test_hello_first`; `test_bad_lines_are_refused_and_audited_without_content`; `test_line_over_64_kib_refused`; `test_each_verb_calls_its_brain_function`; `test_mind_rechecks_freshness_itself` (R-06); `test_every_verb_is_audited`; `test_no_verb_writes_the_policy_folder`; `test_no_link_verb_is_reachable_from_a_tool`; `test_bridge_locks_at_its_monotonic_deadline`; `test_no_socket_means_today`; `test_answer_allow_must_be_a_json_boolean` (DS07); `test_message_names_are_u2s` (DC15); `test_page_lock_cancels_a_background_task` (DC13) |
| `test_setup_question_binding.py` | `test_a_late_answer_for_another_question_approves_nothing` (U2's stale.py as a test); `test_answer_from_a_phone_that_does_not_hold_the_unlock_is_refused`; `test_answer_after_the_unlock_ended_is_refused`; `test_audit_line_says_which_phone_answered`; `test_question_shown_only_to_the_holder` (CH-24); `test_answer_after_the_window_is_refused_and_shown_expired` (CNF-04); `test_hold_started_before_the_question_is_no_answer` (DS03: the check's E1 case, a hold started 2.5 s before the question, is now `too_early`); `test_hold_started_under_the_ring_is_no_answer` (DS03); `test_hold_with_no_start_time_keeps_todays_result` (frozen driver rule); `test_eye_port_always_passes_started` |
| `test_setup_frozen_door.py` | `test_frozen_driver_confirm_door_unchanged` (run.py's ConfirmDoor: crown, phone, timeout, spoken forget) |
| `test_setup_eyes.py` | `test_ring_refused_while_a_question_is_pending`; `test_a_question_takes_the_ring_down_first`; `test_show_tool_refused_while_the_ring_is_up`; `test_raising_the_ring_clears_the_model_picture`; `test_crown_hold_forwarded_only_with_the_ring_and_no_question`; `test_setup_hold_is_no_answer_and_no_camera`; `test_idle_hold_shows_only_the_fingerprint_frame` (DS02); `test_idle_hold_in_a_remote_session_keeps_the_camera_rule`; `test_fingerprint_only_inside_the_setup_frame`, `test_show_tool_cannot_draw_the_setup_frame` (DS14); `test_ring_comes_back_after_a_question_in_a_window` (DS08, DC11); `test_touch_still_interrupts_with_the_ring_up` (DC14) |
| `test_setup_reload.py` | 3.5 |
| `test_setup_planted_faults.py` | each planted fault below is applied with `monkeypatch` and the named test function, called directly, must then raise |

Planted faults S1 must catch (each with the test that catches it): cookie without Secure / without HttpOnly /
SameSite=Lax (sessions); Origin check off; Origin missing accepted; Host check off; token check off; JSON check off;
peer check off; IPv4-mapped IPv6 not unwrapped; code reuse allowed; code expiry off; lockout off; lockout counted
per attempt; `==` in place of `compare_digest`; a fifth phone allowed; the fresh window 600 s; freshness not tied to
the phone; the unpaired answer with a fifth key; unlock not forwarded to mindd; mindd's question-id check off;
mindd's holder check off; mindd's freshness re-check off; reload merging; a refused file partly applied; `show`
allowed during the ring; the ring raised while a question is pending; a crown hold forwarded while a question is
pending; a damaged store read as empty; the code written into the audit; the redirect reflecting the Host or the
path; a CORS header added; HSTS added; a route added to the router but not to `ROUTES`. Added after the design
checks: a hold that started before the question answers it; a hold under the ring answers a question; high water
raised by a forward jump (the lapse clock counting the wall clock while running); the cookie sent once (no renewal);
the used code's second use not blocking the approval; a tag mismatch approved; a name with a format character
accepted; the oldest attempt dropped instead of the newcomer; a body read past 64 KiB when chunked; RecursionError
answered 500; `bool()` of a string answer; a revoked credential brought back by `.prev`; a pending entry written
as real before its first request; a second `/api/pair/finish` accepted; loopback accepted in the product
configuration; a FRESH route declared SESSION; 'sign out every phone' without the crown hold; a no-live-code answer
that differs from a wrong-code answer; the ring not raised again after a question in a window; renaming another phone
with a SESSION only; a holder change leaving the question pending; the lockout written only after 30 s.

The Playwright run (`e2e/pair.mjs`, Chromium from `/opt/pw-browsers`, against setupd on 127.0.0.1 with the fake
mind): E2E-01 without trusting the certificate the page fails with a certificate error, with it trusted the page
loads; E2E-02 the first phone pairs through the page (the test plays the eye board with the fake); E2E-03 a page
served from a second local origin can neither read `/api/session` nor make a POST succeed; E2E-04 the cookie the
browser keeps has HttpOnly, Secure and SameSite Strict (`context.cookies()`); E2E-05 the Arabic page is right to left
and makes no request to another host (the test records every request); E2E-06 the code field does not appear
until the fingerprint step is ticked, and the browser's cookie keeps a Max-Age renewed after a request that writes
`last_used` (DS01, DS05).

Stays "needs the robot" after S1: the eye boards and their crown timing (left and right on real eyes), SO_PEERCRED
across two real users, the users and modes of 2.3, mDNS, the interfaces of the home network and the access point,
how real phone browsers show the warning and the fingerprint (TLS-04, TLS-05).

### 4.2 S2: the house step and the connector table

Files: `risha_setup/house.py` (house proposer, moves, owner answers, scenes, snapshot), `connectors.py` (MCP tool
proposer, versions, confirm-before-on), `money.py` (the money lock, one word list), the S2 views; brain readers in
`policy.py` and `house_rule.py`; tests `test_setup_house_*.py`, `test_setup_connectors_*.py`.

Routes added (all FRESH except the GETs, which are SESSION):

| Method | Path | Does |
|---|---|---|
| GET | `/api/house` | the house server's devices with proposed and saved rows, the owner's answers, the snapshot time |
| POST | `/api/house/refresh` | re-reads the house server (HouseServerPort) |
| POST | `/api/house/save` | `{rows, answers, guests_may_use_comfort}`: checks 4.2.1-4.2.6, writes the table and the snapshot, sends `reload` |
| GET | `/api/connectors` | servers, tool rows, locks, the shop question per server, versions |
| POST | `/api/connectors/propose` | `{server}`: reads its tool list, returns the proposed rows |
| POST | `/api/connectors/save` | `{server, rows, money_server}` (the shop or bank answer is required) |
| POST | `/api/connectors/restore` | `{version, accept_looser}`: a restore is a new change BUILT AS A SAVE (DS09): the old version is first brought up to today's rules (every check of 4.2.1 to 4.2.6, the money lock with today's `money_servers` and word lists, the decision-14 snapshot check, the camera-word and camera-app refusals of the plain lists, the joint brain check) and refused when it fails one; where it is looser than the current table on any row, switch, owner answer or lock, the page lists each such difference and the restore runs only with `accept_looser: true` from a second tap; a money-locked row never comes back as anything but `never` |
| POST | `/api/apply` | `{}`: sends `reload` only (3.5) |

#### 4.2.1 The house proposer (spec `classed_by`, 6486)

From `HouseServerPort.devices()` (entity id, domain, device class, name, area): proposed **security, locked** for
`lock`, `alarm_control_panel`, `camera`, `siren`, `valve`, `image` (the brain's `house_rule.STRICT_DOMAINS`), every
domain of `policy_defaults.json` `house_controls.security_domains`, every device class of `security_device_classes`,
and `cover` with a class other than blind, shade, curtain or awning (or none); **comfort** for `light`, `climate`,
`fan`, `media_player` and `cover` of those four classes; **scene, script, automation**: comfort only when
`scene_devices(id)` can be read and every device is a comfort row, else security (spec `scenes`, 6497); **every other
domain** (switch, input_boolean, button, ...): proposed security. The lists are imported from the brain, not copied.

What the owner may move: any row to security; a row of an "other" domain to comfort, but never a locked row, never a
`script` or `automation` or generic call (they are comfort only by their devices), and never a switch whose `feeds`
answer is "a camera or a recorder". Each move is checked on the server side, not only in the page; then the whole
table is checked by the brain itself: setupd builds a `Policy` on the table it is about to save and refuses the save
if any row it lets be comfort is not `comfort` in `Policy.entity_class`, or any locked row is not `security`
(`test_setup_house_joint.py::test_every_comfort_row_setupd_allows_is_comfort_in_the_brain`).

#### 4.2.2 The guest switch

The house step cannot be finished until the question 'Guests may use lights, heating, music and blinds' (spec
`guest_switch`, 6488, word for word) has been shown and answered yes or no; until then the file holds `false`.

#### 4.2.3 The connector table for MCP servers and the money lock

Proposer (spec `how_proposed`, 6524, and `defaults_when_added`, 6517-6522): read words of the tool name and
description into one of read, write_own, send, delete, pay, unknown; rows: read -> `allow` (the brain already
refuses outside tools to guests), write_own, send, delete, unknown -> `confirm`; pay -> `never` locked. MCP
annotations only make a row stricter (`readOnlyHint` never loosens; `destructiveHint` makes `confirm`). Money lock
(spec `money_lock`, 6525, `money_fields`, 6528): a payment word in the name or description in English or Arabic
(the brain's list in `policy_defaults.json` plus the spec's words), an input field whose whole normalised name is one
of the spec's 13 (amount, price, total, total_price, total_amount, currency, currency_code, payment_method,
card_number, iban, bic, swift, account_number) or their Arabic forms, or the server marked as a shop, bank or payment
service: the row is `never` and the page offers no other value; `connectors/save` refuses any other value for it
server-side. The shop or bank question is asked for every server and its answer is required. A tool that appears
later on a server has no row and is shown as "new, not classed" (the brain asks for it, as the spec says), except on a
money server, where it is never (4.2.4). The house server's own generic tools (call_service and the like) default to
`confirm` and cannot be set to `allow`. The owner confirms the table before the server is switched on (S3 last).

Reported, not fixed here: the brain's call-time list `policy.py` line 46 `MONEY_FIELDS` has 8 names and is not the
spec's 13 (U1 TAB-14); the call-time check is the MIND lane's.

#### 4.2.4 The new keys of the table file and what the brain does with each (decisions 11, 12, 14)

(Read with the dated notes of 2026-12-22 at the top of this file, which win. From the second one: the R01 row also
takes `kamera`, `rtsp`, "baby monitor", the Arabic camera words and the names of makers of cameras only (N20); `CAMERA_APP_NAMES` is one list with
every camera maker and app the brain knows; a `camera_sources` name counts for every player; `money_servers` names are
compared folded; and a key of this table at another level refuses the file.)

All optional. A file without them behaves exactly as today. A key of the wrong type refuses the whole file (3.5).

| Key | Where | Values | What the brain does | Decision |
|---|---|---|---|---|
| `money_servers` | top level | list of server names | every tool of those servers, including one with no row, is `never` and denied with the money refusal (rule `money_server`), whatever the row says | spec `money_lock` |
| `feeds` | a `house` row of domain `switch` (also accepted on `input_boolean` and `light`) | `"camera_or_recorder"`, `"comfort"` or `"other"` | `camera_or_recorder`: `entity_class` is `security` whatever `class` says, and `_row_words_ok` is False, so turning it on or off needs the paired phone; a guest is refused. `"other"`: no change from today (the round 6 word rules stay in front) AND the R01 rule below still applies (DC12). `"comfort"` ("a lamp or another comfort device"), saved only with a fresh unlock, is the only answer that lifts R01 for that row; the round 6 word rules stay in front | 11 |
| (no key: R01) | a `switch` row with no `feeds` answer or the answer `"other"` (DC12) | | when the squeezed entity id or name contains `camera`, `cctv`, `nvr`, `dvr`, `ipcam`, `webcam` or `doorbell`, `_row_words_ok` is False (phone only). Stricter; applies to tables without the key, so the replay of the paid runs must show no change for their tables and any change must be stricter and listed | 11 |
| `camera_sources` | a `media_player` row | list of names (inputs, apps, channels) | a call that selects one of them on that player (the `source` field, an app-type `play_media` content, a channel-type content), after `house_rule.squeeze`, is read as viewing a camera: the paired phone for the owner, refused for a guest, also when the name is on the built-in plain list | 11 |
| `plain_sources` | a `media_player` row | list of names (inputs and apps) | for the UNLOCKED OWNER only: a `select_source` or app-type `play_media` on exactly that player whose squeezed value equals one entry runs with no question. Never for a guest. An entry is IGNORED by the brain (and refused by setupd) when: it has a camera word or a camera system's name (`house_rule._camera_word`, `CAMERA_SYSTEM_NAMES`); it is on the new list `house_rule.CAMERA_APP_NAMES` of camera and doorbell apps and makers, matched when a word of the name (split on anything that is not a letter or digit, case folded) equals an entry or starts with it, or when the whole squeezed name equals an entry or starts with it (DC01; a refusal here only keeps today's question, so a list that refuses too much is the safe side; at least: ring, blink, hikconnect, hikvision, arlo, nest, eufy, eufysecurity, wyze, tapo, doorbird, ezviz, lorex, swann, reolink, imou, dahua, amcrest, annke, simplisafe, canary, kasa, ubiquiti, unifi, ivms, gdmss, xmeye, tuya, smartlife, yi, ycc365, v380); it has a word of `policy_defaults` `house_controls.security_words` or `security_phrases`; it is a mirroring receiver of the brain's own list (AirPlay, Cast and the rest: it can show another device's camera app); `plain_words_why` is not empty; or it is a `media-source://` value. Where the rule sits (DC04): ONLY in the owner branch of `Policy._decide_outside`, after `house_class` has returned unreadable, never inside `read_call` or `house_class` (a guest is allowed every call `house_class` returns as comfort when the guest switch is on, `policy.py` 1221-1227). It applies only when that one source value is the only reason the call is unreadable, after the security-word refusal, for EVERY value of a doubled `source` key (R02's reading: one unmarked value keeps the question), and only when the call names exactly that one player by entity (no area, no name call, no second player) | 12 |
| `plain_channels` | a `media_player` row | list of channel names or numbers | the same, for `play_media` with `media_content_type` channel on exactly that player | 12 |
| `house_devices.json` | separate file | snapshot (2.3), with every alias of each entity and a `gen` equal to the table's | a name or area in a call is matched against every snapshot device's name, every alias and its area in the SQUEEZED form (NFKC, case folded, spaces, hyphens, underscores and punctuation removed; a looser match gives a stricter result; DC03). It is security when it matches more than one snapshot device, or a device with no row or a security row (spec `named_calls`, 6498). An AREA call therefore is security whenever the area holds more than one device, also for a guest's "the lights in the kitchen" with the guest switch on: this is decision 14's own wording and the spec's ("several matches ... makes it security"), stricter than today's W02 area rule, and it holds only when a snapshot exists (DC10). A snapshot that exists but is refused, unreadable or of another `gen` makes every name or area call security (DC07, DS10). With no snapshot file: today | 14 |

Limits: each list at most 32 entries, each entry 1-64 characters, no control characters. (And, since 2026-12-22, those
of item 15 at the top.)

setupd's side: `feeds` is asked for every `switch` row; setupd proposes "a camera or a recorder" for a name or id
with a camera word or a camera system's name, matched as a whole word or the start of a token (decision 11; the
builder first measures this proposal on the plain sets of the nine round 6 reviews and records how many plain names
it would mark); other rows start unanswered (CH-27). `camera_sources` can be ticked for any name of the player's own
list (`HouseServerPort.sources`) or typed. `plain_sources` and `plain_channels` need a FRESH unlock and are refused
by setupd for every reason the brain ignores an entry (the row above: camera words, camera systems, `CAMERA_APP_NAMES`,
security words and phrases, mirroring receivers, an address, a path or a media source; one shared function in
`house_rule`, imported, not copied), and for a name already on the built-in list (it needs nothing). For every name
the owner marks plain, the page asks "Can this app or input ever show a camera, a doorbell or a recorder?"; only a
"no" saves it, and the page says "Risha will then switch to it with no question while you are unlocked" (DC01).
Save is refused (decision 14) when a comfort row's name or area equals, in the squeezed form of the row above, the
name, an alias or the area of a snapshot device that has no row or a security row (DC03). The house page shows the
snapshot's age, and `reload` re-reads the snapshot with the table.

Decision 12 is the one exception of round 7 to the lead's rule "Nothing that needs the phone today may come to need
less": a name the owner declares plain on one player needs no question for the unlocked owner, where today it needs
the paired phone (`source_kind` "unreadable"). The leftover risk is said in those words on the page and in the
record: an owner's wrong answer opens that one name on that one player to anyone in the room during the owner's
unlock; a camera app not on `CAMERA_APP_NAMES` and not named by a camera word is caught only by the owner's answer
(`house_rule`'s own H10 comment: "A list of camera names can never be complete").

Decision 12 is the one loosening of round 7: it is built as its own step after the stricter keys, gets its own
adversarial review, and must show with the replay of the paid runs (the round 6 replay script) that tables without
the key give identical decisions.

#### 4.2.5 S2 tests

`test_setup_house_proposer.py`: `test_each_domain_and_class_of_the_spec_is_proposed_as_the_spec_says` (every domain
named in 6486 plus cover without class, switch, image, unknown); `test_scene_comfort_only_when_every_device_is`;
`test_unreadable_scene_is_security`; `test_moves_checked_server_side`; `test_locked_rows_cannot_be_moved`.
`test_setup_house_joint.py`: `test_every_comfort_row_setupd_allows_is_comfort_in_the_brain`;
`test_spec_house_tests_on_a_table_setupd_wrote` (the 16 calls of `house_controls.tests`, guest switch off and on, the
scene with lock.front, the one-match and two-match name calls, against the table setupd produced from a fake house
server, not a hand fixture). `test_setup_guest_switch.py`: `test_off_until_answered`; `test_label_is_the_spec_words`.
`test_setup_connectors.py`: `test_proposed_rows_equal_the_hand_table` (a fake server's tool list);
`test_annotations_only_make_stricter`; `test_money_word_field_and_server_lock_to_never`;
`test_money_lock_refused_server_side`; `test_shop_question_required_per_server`;
`test_later_tool_is_new_not_classed`; `test_versions_kept_with_times_and_restore_is_a_change`;
`test_spec_connector_tests_on_a_table_setupd_wrote` (spec `connector_table.tests`). `test_setup_owner_answers.py`:
`test_feeds_camera_makes_the_plug_phone_only_whatever_its_name`; `test_feeds_other_is_never_looser_than_today`;
`test_r01_joined_camera_word_unanswered_is_phone_only` (R01's 15 ids and round 6's "Recorder power", "Relay 4");
`test_camera_source_is_phone_only_even_on_the_plain_list`; `test_plain_source_runs_for_the_unlocked_owner_only`;
`test_plain_source_never_for_a_guest`; `test_plain_source_with_a_camera_word_ignored_by_the_brain_and_refused_by_
setupd`; `test_plain_source_address_or_media_source_ignored`; `test_snapshot_name_matching_two_devices_is_security`;
`test_no_snapshot_means_today`; `test_save_refused_when_a_comfort_name_equals_an_unlisted_device`;
`test_absent_keys_give_the_paid_runs_decisions` (the replay); added after the design checks:
`test_camera_apps_cannot_be_marked_plain` (DC01: the twelve names of the spec check, Ring, Blink, Hik-Connect,
Arlo, Nest, Eufy Security, Wyze, Tapo, Doorbird, Ezviz, Lorex, Swann, and every entry of `CAMERA_APP_NAMES`, refused
by setupd and ignored by the brain), `test_security_words_and_mirroring_cannot_be_marked_plain`,
`test_plain_mark_needs_the_no_camera_answer`; `test_plain_source_guest_with_the_switch_on_still_refused`,
`test_plain_source_doubled_key_with_an_unmarked_value_asks`, `test_plain_source_two_players_or_an_area_asks` (DC04);
`test_snapshot_alias_match_is_security`, `test_snapshot_squeezed_spelling_match_is_security` ("Porch-Light" against
"Porch light"), `test_save_refused_when_an_alias_equals_a_comfort_name` (DC03); `test_area_call_with_a_snapshot_is_
security_for_a_guest` (DC10); `test_refused_or_other_gen_snapshot_makes_named_calls_security` (DC07, DS10);
`test_feeds_other_keeps_r01` (DC12, "Cctvpower" answered "other" stays phone-only); `test_restore_runs_every_save_
check` and `test_restore_looser_needs_the_second_tap` (DS09); `test_every_version_kept` (DC08: 60 saves, 60 versions).

Planted faults S2: a lock proposed comfort; a cover without class comfort; a move of a camera to comfort accepted;
a scene with an unreadable device comfort; an annotation loosening a row; a money field matched by part of a name
(card_id locked); a money field missed (payment_method); the shop answer not required; `feeds` ignored by the brain;
R01 off; `camera_sources` ignored; `plain_sources` given to a guest; a camera word accepted in `plain_sources`; the
snapshot ignored; the save check of decision 14 off. Added after the design checks: a camera app ("Ring") accepted in
`plain_sources`; the plain rule placed in `house_class`; aliases left out of the snapshot; exact (not squeezed)
snapshot matching; a refused snapshot read as absent; "other" lifting R01; a restore skipping the money lock.

Stays "needs the robot" (or a real house): the real house server's answers (the HOUSE-SERVER lane's trial,
`round7/HOUSE-SERVER-TRIAL.md`, feeds any contradiction back here as a stricter fix); real players' source lists;
the house server's token on the robot.

### 4.3 S3: the rest

Each part below: its routes (FRESH unless said), its files, its tests, what needs the robot.

1. **The API key and the privacy notice** (decision 6). `GET /api/privacy` (SESSION) gives the notice built from
   `persona/PRIVACY.md`'s table (14 rows, lines 12-25); `POST /api/privacy/ack` records `{at, phone,
   notice_sha256}`; `POST /api/key` `{key}` is refused until the acknowledgement for the current notice exists;
   the key: printable ASCII, 20-256 characters, no space; written to `keys/anthropic.key` 0640 setup:risha; the page
   shows only its last 4 characters; then `key_changed`. The key step shows the spec's advice (`keep_off_the_robot`,
   6562). Brain (corrected, DC09; decision 6 "one path under /var/lib/risha"): the default key path in
   `data/app_defaults.json` becomes `/var/lib/risha/keys/anthropic.key` whether or not the link is configured (the
   old `/etc/risha/anthropic.key` was on the system partition, which `secrets_at_rest.where`, 6557, says holds no
   secrets); `RISHA_API_KEY_FILE` still overrides it, so the test at `test_app_session.py` 291, which sets it, keeps
   passing. The brain refuses a key file it could write, that is group- or other-writable, or other-readable, or
   whose folder it could write, with the open-once check of 3.5 (audit and notice; offline); on a computer that is
   not the robot (no `/var/lib/risha`), an absent key is today's "no key" behaviour (CH-19, corrected). The policy
   secret markers gain `/var/lib/risha/keys` (stricter; MIND lane file, asked of that lane). `RUN_ON_ROBOT.md`
   section 3 is rewritten by this lane, and the guide names every polkit rule and the owner, group and mode of
   every folder of 2.3, as `unix_users` (6259) asks: "docs/RUN_ON_ROBOT names the rules and directory owners"
   (DC16). Tests: `test_setup_deploy.py::test_run_on_robot_names_every_rule_and_folder_owner` (the guide's table is
   compared with `deploy/polkit_table.py` and the tmpfiles file); `test_setup_key.py::test_default_key_path_is_under_
   var_lib` (DC09); `test_setup_key.py::test_key_refused_before_the_notice_is_read`,
   `::test_notice_rows_equal_privacy_md_and_retention_matches_the_spec`, `::test_key_never_shown_back_or_logged`,
   `::test_key_file_mode_and_place`, `::test_brain_refuses_a_writable_key_file_with_the_link`,
   `::test_key_advice_is_the_spec_words`.
2. **Retention** (decision 10). `POST /api/retention` `{journal_days 0-365, forgotten_note_undo_days 7-30,
   audit_days 7-90}` (integers; spec `owner_may_change`, 6576) writes `owner_settings.json`, `reload` settings; the
   brain reads it at start and reload and uses each value inside the bounds; an out-of-bounds value refuses that file
   and the spec defaults (90, 7, 30) stay (CH-20). Tests: bounds, the brain uses them, the undo never under 7.
3. **The memory book** (decision 10). Read and edit the three files (whole-file edits with a version check), the
   forgotten notes (list, one-tap restore, delete one at once), 'Erase everything' (typed confirmation; empties
   memory, journal, undo copies, messages, mindd's audit and setupd's audit, as `retention.owner_may_change`, 6576,
   says: "empties ... the audit log at once"; one audit line records the erase). 'Erase everything' is a PRESENCE
   action (2.8: a crown hold at the robot as well as the fresh unlock, DS02). What it does NOT erase (DS23): the
   phone store, which keeps each phone's `paired_at` and `paired_by`, so the record of who paired which phone stays;
   the erase itself is a notice to every phone and a sign on the eyes, and the first line of the new audit names the
   phone that erased. All
   through the link verbs of 3.3; brain additions in `app/memory.py`: `forgotten_list`, `restore(id)`,
   `delete_forgotten(id)`, `erase_everything()` (the undo copy line format `<file>\t<line>` gives the id: the first
   16 hex of the SHA-256 of day, file and line). Tests: each verb refused by mindd without a fresh unlock; a restore
   puts the note back in its file; torn lines keep today's rules; `test_setup_memory.py::test_erase_needs_a_crown_hold`
   and `::test_erase_keeps_the_phone_store_and_tells_every_phone` (DS23, DS02).
4. **Skills** (decision 7). The page lists skills (`skills_list`), shows the dry-run result, approves and revokes;
   setupd writes `policy/skills_approved.json` (the spec's one writer). The crown-or-phone question for installing a
   skill stays as the spec has it; after the approval mindd sends `skill_approved` with the question id and `by`; for
   a crown approval setupd writes on mindd's word; for a phone approval setupd checks that it relayed that question id
   from the unlock holder; in both cases setupd re-hashes the folder and refuses a mismatch (CH-31). With the link
   configured the brain reads the approved list from the policy folder and never writes it; without the link, today.
   Tests: crown approval written by setupd; phone approval verified; a hash mismatch refused; revoke takes the skill
   out at the next reload.
5. **The mode switch.** `POST /api/mode {mode}`: sends `lock`, then `UnitControl.stop` of the running mode's unit,
   then `start` of the other, never both running; the page says owner mode has no body while bodyd does not exist
   (`owner_mode_body.ships_after`). Tests with the fake: order, never both, refusal without FRESH.
6. **SSH.** `POST /api/ssh {on}` and `POST /api/ssh/key {line}`: one OpenSSH public key line (ssh-ed25519,
   ecdsa-sha2-nistp256/384/521, or ssh-rsa of at least 3072 bits); a private key or anything else refused; the
   config the port writes has `PasswordAuthentication no`, `KbdInteractiveAuthentication no`, `PermitRootLogin no`,
   `AuthenticationMethods publickey`. Off by default. Needs the robot (the root helper, CH-23).
7. **Factory reset** (phone path). `POST /api/reset {confirm: "<robot name>"}`: PRESENCE (FRESH, a crown hold at the
   robot, DS02), typed confirmation; calls
   `ResetPort.factory_reset()`; the fake records "erase key slots" before "make afresh"; the store, the policy
   folder, the keys and the memory are gone in the fake; a new certificate at the next start. The at-robot gesture
   (crown and stop button 10 s at power-on, confirm on the eye) runs before setupd and needs the robot.
8. **Lost phone and the lost-robot list.** The lost-phone screen; the lost-robot list word for word from
   `secrets_at_rest.lost_robot` (6563) (test reads spec.json).
9. **Wi-Fi and the access point.** State machine on `NetworkPort`: no known network -> AP on with the card's password
   (`FactoryData.ap_password()`, never a constant, never open); the owner picks a network and types its password
   (FRESH once a phone is paired; before the first pairing the AP itself is the guard, as the spec's card says);
   connect; AP off after success; on failure the AP stays. The Wi-Fi password is never logged or shown back.
   Needs the robot (the radio, NetworkManager, the card).
10. **The unit files and permission rules (N-02)**, `brain/deploy/`: `risha-mind.service` (User=risha),
    `risha-setup.service` (User=setup, `Type=notify`, `Before=systemd-timesyncd.service time-sync.target` (DS04,
    1.6), `MemoryMax=128M` (DS07: setupd can never take the brain's memory; setupd itself stays under it, 2.9 item 0 and
    1.7, the kernel's memory for its connections included (S1A-R501); its size at rest, 48 MB on a
    computer, is to be measured on the robot, and `MEMORY_FULL` looked at again if it
    is much larger there), `AmbientCapabilities=CAP_NET_BIND_SERVICE`,
    `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ReadWritePaths=/var/lib/risha/setup /var/lib/risha/policy
    /var/lib/risha/keys`, `ProtectHome=yes`), `risha-mcp@.service` (User=mcp, `InaccessiblePaths=/var/lib/risha/keys
    /var/lib/risha/state /var/lib/risha/memory /var/lib/risha/policy /var/lib/risha/setup`, `ProtectHome=yes`,
    `NoNewPrivileges=yes`, `PrivateTmp=yes`, `IPAddressDeny=localhost` (DS13; the robot's own home-network address
    changes with the network, so setupd's own refusal of the robot's addresses, 2.9, is the defence for it)), `risha-mode-product.target`, `risha-mode-owner.target`,
    `risha.sysusers.conf`, `risha.tmpfiles.conf` (2.3's folders and modes), `50-risha.rules` (polkit: `setup` may
    start and stop only the two mode targets and the NetworkManager actions for Wi-Fi and the access point; `risha`
    may start and stop only `risha-mcp@*.service`; nothing else), and `51-risha-setup-helpers.rules.proposed` with
    the SSH and reset helper units (not installed: CH-23). Tests: `test_setup_deploy.py::test_units_verify`
    (`systemd-analyze verify` on each unit; it is installed here), `::test_polkit_table` (the rules file is made from
    a Python table in `deploy/polkit_table.py`; the test checks the file equals the table's text and the table's
    decisions: risha may start `risha-mcp@x`, not `risha-mind` or `ssh`; setup may start the mode targets only),
    `::test_setup_unit_starts_before_network_time`, `::test_setup_unit_has_memory_max`,
    `::test_mcp_unit_denies_localhost`, and
    a recorded Node run that loads the rules file with a fake `polkit` object.
11. **LAST: the owner's MCP servers** (decision 9). `policy/servers.json`: `{"servers": {name: {"transport": "http",
    "url": "https://...", "token_file": "keys/mcp/<name>.token"} | {"transport": "local", "unit": "risha-mcp@<name>"},
    "enabled": bool, "table_confirmed_at": iso}}`. setupd reads the tool list of a server on the home network or on the
    robot (McpProbePort); an internet server's list is read by mindd (`probe_server`, CH-22). A server is switched on
    only after its table is confirmed. The brain loads only servers that are enabled, confirmed and have a table; every
    tool goes through the owner's table and the existing hook (an unknown tool is asked, never allowed; the money lock;
    guests get nothing from them); tokens are read by mindd and put in the server's connection headers, never into the
    model's text. The token step of every server, the house server's included (S2), shows the spec's sentence word
    for word: "Tokens for outside services are the narrowest the service offers" (`keep_off_the_robot`, 6562; DC16),
    with the service's own name for its narrowest token where the page knows it; test `test_setup_views.py::test_
    token_steps_show_the_narrowest_token_sentence`. Tested against a fake stdio server on this computer (spawned directly by the test; on the robot only
    through the `risha-mcp@` unit: needs the robot). Its own adversarial review; if a major finding stays open,
    `load_owner_servers` defaults to false and the record says so.

Planted faults S3: the key accepted before the notice; the key shown back; a key file left writable by risha
accepted; retention 400 days accepted; undo 3 days accepted; a memory verb answered by mindd without a fresh unlock;
erase leaving the audit; a skill approved with a changed file; both mode units running; a private key accepted as the
SSH key; password login left on; the reset making afresh before erasing; the AP started open; a risha-mcp unit able
to read the keys folder; a polkit rule letting risha start risha-mind; an unknown tool of an owner server allowed; a
money server's later tool asked instead of never; a guest reaching an owner server's tool. Added after the design
checks: the key path left on `/etc/risha`; factory reset or 'erase everything' without the crown hold; erase
removing the phone store; setupd's unit with no `MemoryMax`; setupd's unit not ordered before network time; a
refused settings, skills or servers file read as absent.

## 5. The trace table

Every requirement of the U1 map. Stage, and the test that proves it; or "needs the robot" with the port that stands
in; or "conflict: recorded in SPEC-PROPOSALS.md" (the entries of 2026-12-19).

| Id | Stage | Proof |
|---|---|---|
| PAIR-01 | S1 | `test_first_phone_crown_then_code`. Needs the robot: the crown electrode (eye board -> `crown_hold`) |
| PAIR-02 | S1 | `test_damaged_phone_store_is_not_empty`, `test_first_phone_crown_then_code` (ring on with no phone, off after); after a reset: `test_setup_reset.py::test_ring_after_reset`. Needs the robot: the eyes (SimEyes stands in) |
| PAIR-03 | S1 | `test_hold_of_2_9_s_does_nothing_3_0_opens_the_code` |
| PAIR-04 | S1 | `test_code_is_6_digits_on_the_left_eye_and_never_spoken`. Conflict C-01: recorded in SPEC-PROPOSALS.md |
| PAIR-05 | S1 | `test_pair_new_needs_a_fresh_unlock` (stricter: fresh, CH-02) |
| PAIR-06 | S1 | `test_window_ends_at_120_s_and_the_ring_goes_down` |
| PAIR-07 | S1 | `test_later_phone_needs_the_approver_confirm`, `test_a_third_phone_cannot_confirm` |
| PAIR-08 | S1 | `test_every_paired_phone_is_told` |
| PAIR-09 | S1 | `test_code_is_single_use`, `test_code_dead_at_120_s` |
| PAIR-10 | S1 | `test_five_wrong_codes_end_pairing_for_15_minutes`, `test_lockout_survives_a_restart_and_off_time_does_not_count` |
| PAIR-11 | S1 | `test_at_most_four_phones`; rename and remove: `test_setup_sessions.py`, `test_last_phone_cannot_be_removed` |
| PAIR-12 | S1 | `test_pairing_attempts_and_failures_are_audited_and_listed` |
| PAIR-13 | S1 | `test_hold_with_a_phone_paired_and_no_window_opens_no_pairing` |
| PAIR-14 | S1 | Conflict C-01: recorded in SPEC-PROPOSALS.md (decision 4: code left, fingerprint right) |
| PAIR-15 | S1 | `test_foreign_host_is_refused_before_routing` accepts `risha.local`. Needs the robot: MdnsPort |
| TLS-01 | S1 | `test_plain_http_on_the_tls_port_fails`, `test_tls_below_1_2_refused` |
| TLS-02 | S1 | `test_certificate_made_once_and_kept`, `test_new_certificate_after_reset`. Needs the robot: the encrypted partition |
| TLS-03 | S1 | `test_fingerprint_on_the_right_eye_with_the_code`, `test_client_sees_the_fingerprint_the_eye_shows`. "The eye": conflict C-01 entry names the right eye |
| TLS-04 | S1 | Playwright E2E-01 (Chromium on this computer). Needs the robot and real phones for phone browsers; the guide text is written once S1 exists |
| TLS-05 | - | Needs real phones (a measurement, not a program requirement) |
| TLS-06 | S1 | `test_http_listener_answers_only_a_fixed_redirect` |
| TLS-07 | S1 | `test_setup_server.py::test_binds_only_the_network_ports_addresses` (fake NetworkPort with two interfaces). Needs the robot: NetworkPort |
| TLS-08 | S1 | `test_public_peer_is_refused` |
| TLS-09 | - | Open founder decision 33; the robot's own certificate is built (the safe answer). Nothing to test now |
| SES-01 | S1 | `test_credential_is_32_random_bytes_and_the_cookie_flags_are_exact`, `test_store_holds_only_the_hash`, Playwright E2E-04 |
| SES-02 | S1 | `test_unused_90_days_lapses`, `test_use_renews`, `test_cookie_renewed_on_use` (DS05), `test_set_back_clock_never_keeps_a_credential_alive`, `test_forward_jump_while_running_lapses_nothing` (DS04, DC02), `test_lapsed_last_phone_does_not_open_pairing` |
| SES-03 | S1 | `test_unpair_ends_the_credential_at_once`, `test_sign_out_every_phone_ends_the_others_and_renews_mine`, S3 `test_setup_reset.py::test_reset_ends_every_credential`. Wording of 'sign out every phone': recorded in SPEC-PROPOSALS.md |
| UNL-01 | S1 | `test_unlock_tells_mind_which_phone`, `test_each_verb_calls_its_brain_function` (unlock -> `Policy.unlock_owner("local_page", by=)`) |
| UNL-02 | S1 (+S2, S3 routes) | `test_every_fresh_route_refused_without_unlock_with_another_phones_unlock_and_after_300_s` |
| UNL-03 | S1 | as UNL-01; the 30 minutes: `test_unlock_ends_after_30_minutes`, `test_bridge_locks_at_its_monotonic_deadline` |
| UNL-04 | S1 | `test_no_biometric_input` |
| UNL-05 | S1 | `test_each_verb_calls_its_brain_function` (status gives the unlock state) |
| REQ-01 | S1 | `test_every_state_changing_route_refuses_each_missing_check` |
| REQ-02 | S1 | `test_no_cross_origin_header_on_any_answer`, `test_options_is_refused`, Playwright E2E-03 |
| REQ-03 | S1 | `test_foreign_host_is_refused_before_routing` |
| UNP-01 | S1 | `test_unpaired_answer_has_exactly_four_facts`, `test_no_get_route_tells_an_unpaired_visitor_more`, `test_static_files_hold_no_data` |
| UNP-02 | S1 | Conflict C-02: recorded in SPEC-PROPOSALS.md; read as in 2.11 |
| RST-01 | S1 | `test_unpair_ends_the_credential_at_once` (phone A, fresh, unpairs B) |
| RST-02 | S3 | `test_setup_reset.py::test_reset_erases_store_policy_keys_memory_and_makes_a_new_certificate`. Needs the robot: ResetPort (LUKS) |
| RST-03 | S1 | `test_setup_pairing.py::test_only_unpair_and_reset_remove_pairings` (walks every route and event) |
| RST-04 | S3 | phone path: `test_setup_reset.py::test_reset_needs_fresh_unlock_and_typed_confirm`. At-robot gesture: needs the robot (boot helper, eyes, the spine's stop-button state) |
| RST-05 | S3 | `test_setup_reset.py::test_key_slots_erased_before_make_afresh` (fake). Needs the robot: ResetPort. Root action: conflict C-05 recorded in SPEC-PROPOSALS.md |
| RST-06 | S3 | `test_setup_lost.py::test_lost_robot_list_is_the_spec_words` |
| RST-07 | - | Not setupd's (no_brick[2], a physical action); `test_no_terminal_no_command_no_sign_in_route` also checks no enrol route |
| SSH-01 | S3 | `test_setup_ssh.py::test_off_by_default_on_needs_fresh_unlock`. Needs the robot: SshPort. Conflict C-05 recorded |
| SSH-02 | S3 | `test_setup_ssh.py::test_only_one_public_key_line_accepted` |
| SSH-03 | S3 | `test_setup_ssh.py::test_config_has_no_password_login`. Needs the robot: sshd |
| SSH-04 | S1 | `test_no_terminal_no_command_no_sign_in_route` |
| SSH-05 | S3 | as SSH-01 to SSH-03 |
| KEY-01 | S3 | `test_setup_key.py::test_key_file_mode_and_place`, `::test_key_never_shown_back_or_logged`. Gateway plan: not built (founder decision 7 "not chosen") |
| KEY-02 | S2, S3 | `test_setup_store.py::test_file_modes`. Needs the robot: FileOwner (real users) |
| KEY-03 | S3 | `test_setup_mode.py::test_owner_mode_gets_no_key` (UnitControl fake: no key in any unit environment). Needs the robot |
| KEY-04 | S3 | `test_setup_key.py::test_key_refused_before_the_notice_is_read`, `::test_notice_rows_equal_privacy_md_and_retention_matches_the_spec` |
| KEY-05 | S3 | `test_setup_key.py::test_key_advice_is_the_spec_words` |
| KEY-06 | S1 | `test_writes_only_under_the_data_root`. Needs the robot: LUKS. The brain's key path: decision 6 (S3) |
| KEY-07 | S1 | `test_no_terminal_no_command_no_sign_in_route` |
| KEY-08 | S1 | `test_setup_offline.py::test_no_outbound_connection` (a socket guard allows only 127.0.0.1 test servers and the fakes) |
| KEY-09 | - | Not built in round 7 (section 7: the spend cap stays USD 30) |
| KEY-10 | S3 | `test_setup_key.py::test_privacy_step_agrees_with_the_box_text` (shared facts) |
| TAB-01 | S2 | `test_setup_store.py::test_file_modes`, `test_setup_house_joint.py::*` (the brain loads what setupd wrote). Needs the robot: real users |
| TAB-02 | S2 | `test_versions_kept_with_times_and_restore_is_a_change` |
| TAB-03 | S1, S2 | `test_no_verb_writes_the_policy_folder`, `test_no_link_verb_is_reachable_from_a_tool`, FRESH on every save route |
| TAB-04 | S2 | `test_setup_connectors.py::test_one_row_per_tool_and_device_three_values` |
| TAB-05 | S2 | `test_proposed_rows_equal_the_hand_table` (read -> allow) |
| TAB-06 | S2 | same (write_own -> confirm) |
| TAB-07 | S2 | same (send -> confirm) |
| TAB-08 | S2 | same (delete -> confirm) |
| TAB-09 | S2 | `test_money_word_field_and_server_lock_to_never` |
| TAB-10 | S2 | `test_later_tool_is_new_not_classed` |
| TAB-11 | S2 | `test_annotations_only_make_stricter` |
| TAB-12 | S3 last | `test_setup_servers.py::test_server_off_until_its_table_is_confirmed` |
| TAB-13 | S2 | `test_money_word_field_and_server_lock_to_never`, `test_money_lock_refused_server_side`, `test_shop_question_required_per_server`; brain: `money_servers` |
| TAB-14 | S2 | `test_setup_money.py::test_spec_field_examples` (card_id, total_results, quantity ordinary). Brain call-time list differs: reported to the MIND lane |
| TAB-15 | S3 | `test_setup_deploy.py::test_units_verify` (risha-mcp@ with no access to keys, state, memory). Needs the robot: systemd, polkit, users |
| TAB-16 | S3 last | `test_setup_servers.py::test_no_credential_reaches_mind_before_the_table_is_confirmed` |
| TAB-17 | - | Unclear ("two commands", U-07); the house server is added through the page with its address and token; nothing to test until the spec says what the two commands are. Recorded in SPEC-PROPOSALS.md with U-07 |
| HSE-01 | S2 | `test_each_domain_and_class_of_the_spec_is_proposed_as_the_spec_says` (one row each) |
| HSE-02 | S2 | same |
| HSE-03 | S2 | `test_moves_checked_server_side`, `test_locked_rows_cannot_be_moved`, `test_every_comfort_row_setupd_allows_is_comfort_in_the_brain` |
| HSE-04 | S2 | generic tools default confirm and cannot be allow: `test_setup_connectors.py::test_house_generic_tools_never_allow` |
| HSE-05 | S2 | as HSE-02 |
| HSE-06 | S2 | `test_setup_house_proposer.py::test_new_device_shown_not_classed` |
| HSE-07 | S2 | `test_setup_house_proposer.py::test_scripts_and_generic_calls_cannot_be_moved_to_comfort` |
| HSE-08 | S2 | `test_off_until_answered`, `test_label_is_the_spec_words` |
| HSE-09 | S2 | `test_scene_comfort_only_when_every_device_is`, `test_unreadable_scene_is_security` |
| HSE-10 | S2 | `test_snapshot_name_matching_two_devices_is_security`, `test_save_refused_when_a_comfort_name_equals_an_unlisted_device` (decision 14) |
| HSE-11 | S1 | `test_setup_offline.py::test_no_outbound_connection` |
| HSE-12 | S2 | setupd fills `owner_name` from the page; conflict C-07 recorded in SPEC-PROPOSALS.md |
| SKL-01 | S3 | `test_setup_skills.py::test_list_approve_revoke_need_fresh_unlock` |
| SKL-02 | S3 | `test_setup_skills.py::test_setupd_is_the_only_writer_with_the_link`. Conflict C-06 recorded |
| SKL-03 | S3 | `test_setup_skills.py::test_failing_dry_run_refused` (through `skill_dry_run`) |
| SKL-04 | S3 | `test_setup_skills.py::test_crown_approval_written_by_setupd`, `::test_phone_approval_verified` |
| SKL-05 | S3 | as SKL-04 (decision 7) |
| MOD-01 | S3 | `test_setup_mode.py::test_stop_then_start_never_both`. Needs the robot: UnitControl |
| MOD-02 | S3 | `test_setup_mode.py::test_owner_mode_has_no_body_said` |
| MOD-03 | - | Not setupd's |
| MEM-01 | S3 | `test_setup_memory.py::test_read_and_edit_need_fresh_unlock_rechecked_by_mind` |
| MEM-02 | S3 | `test_setup_memory.py::test_forget_me_notice_with_one_tap_restore` |
| MEM-03 | S3 | `test_setup_retention.py::test_bounds`, `::test_brain_uses_the_owner_figures` |
| MEM-04 | S3 | `test_setup_memory.py::test_delete_one_forgotten_note_at_once` |
| MEM-05 | S3 | `test_setup_memory.py::test_erase_everything_empties_all_five_and_both_audits` |
| MEM-06 | S3 | `test_setup_retention.py::test_spec_defaults_without_a_file` |
| MEM-07 | - | Not built: the brain has no hand-off source (section 7) |
| CNF-01 | S1 | `test_question_shown_only_to_the_holder` (the page shows `phone_text` unchanged) |
| CNF-02 | S1 | `test_answer_from_a_phone_that_does_not_hold_the_unlock_is_refused`, `test_answer_after_the_unlock_ended_is_refused` |
| CNF-03 | S1 | `test_a_late_answer_for_another_question_approves_nothing`; the round 6 phone-only tests stay green |
| CNF-04 | S1 | `test_setup_question_binding.py::test_answer_after_the_window_is_refused_and_shown_expired` |
| NET-01 | S3 | `test_setup_wifi.py::test_ap_state_machine`. Needs the robot: NetworkPort |
| NET-02 | S3 | `test_setup_wifi.py::test_ap_password_from_the_card_never_open`. Needs the robot: FactoryData, the card |
| NET-03 | S3 | `test_setup_deploy.py::test_polkit_table`. Needs the robot: polkit, NetworkManager |
| NET-04 | S3 | `test_no_secret_in_any_file_or_log` with a Wi-Fi password in the run |
| AUD-01 | S1 | as PAIR-12 |
| AUD-02 | S1 | `test_audit_tidy_keeps_the_owner_figure` |
| AUD-03 | S1 | `test_no_secret_in_any_file_or_log` |
| OTH-01 | S1 | `test_no_terminal_no_command_no_sign_in_route` |
| OTH-02 | S1 | `test_no_outbound_connection`; internet MCP servers read by mindd (CH-22); conflict with U-07 recorded |
| OTH-03 | S3 | `test_setup_mode.py::test_no_setting_adds_shell_or_file_tools` |
| OTH-04 | S2 | `test_setup_house_proposer.py::test_page_offers_classing_and_the_guest_switch` |
| OTH-05 | S1 | `test_show_tool_refused_while_the_ring_is_up`, `test_raising_the_ring_clears_the_model_picture` |
| OTH-06 | S1 | as UNL-01 |
| OWN-01 (added after the spec check, DC16; `unix_users`, 6259: "docs/RUN_ON_ROBOT names the rules and directory owners") | S3 | `test_setup_deploy.py::test_run_on_robot_names_every_rule_and_folder_owner` |
| TOK-01 (added after the spec check, DC16; `keep_off_the_robot`, 6562: "Tokens for outside services are the narrowest the service offers") | S2, S3 | `test_setup_views.py::test_token_steps_show_the_narrowest_token_sentence` |

## 6. The pages

Plain, server-rendered HTML from `views.py` plus one small script (`static/app.js`, no framework, no build step) for
the long poll and the buttons. Two languages: English, and Arabic with `<html lang="ar" dir="rtl">`. No outside
resource of any kind: no font, script, style sheet or image from another host (the system's own fonts; icons as
inline SVG or text); the CSP of 2.9 forbids it and Playwright E2E-05 records every request. The page works without
the script for reading (the forms then explain that the script is needed for actions, since every action is a JSON
POST with the token).

Screens and what each shows:

| Screen | Shows | Who |
|---|---|---|
| Unpaired | The robot's name, battery, mode, and the button 'pair this phone' (spec words); while no phone is paired, one line "The robot's eye timers and pictures are paused until the first phone is paired" (DC11). Nothing else | anyone on the home network or the access point |
| Pairing | Before step 1: "The address bar must show https://risha.local, and your browser must have warned you about the certificate this first time. If there was no warning, stop." (DS15) Step 1 "Hold the crown for 3 seconds." Step 2, a step of its own that cannot be skipped (DS01): "Check the robot's certificate: open the padlock or certificate view in your browser (the exact taps for your browser are below) and compare its SHA-256 fingerprint with the 8 groups inside the frame on the robot's right eye. If they differ, stop: another device is pretending to be the robot." with the tick box "The fingerprints match"; the code field appears only after it is ticked. Step 3 "Type the 6-digit code shown on the left eye." Later phones: the 4-letter tag, large, and "Waiting for the approving phone. It will ask you for this tag." Then "Paired. Give this phone a name." Lockout: "Too many wrong codes. Pairing is closed for 15 minutes." | an attempt |
| Home | Name, battery, mode; the unlock button (Unlock / Lock, minutes left, "changes allowed for N more minutes" while fresh); notices; the question card when this phone holds the unlock; the menu; the standing line "A certificate warning now, after pairing, means stop: do not continue. Hold the crown 3 s to see the robot's fingerprint." (DS02) | paired |
| Question | The brain's `phone_text` unchanged (it already carries the answer line in the spec's phone form), Allow and Deny, seconds left; "expired" after the window | the unlock holder |
| Phones | The list (name, when paired and by what, last used, lapsed, "this phone"), rename, remove, 'pair a new phone', 'sign out every phone' ("then hold the crown at the robot"), the approval card (name, address, time, "two devices used this code" when so, and the tag field: "Is the same tag on the new phone in front of you? Type it.") | paired; changes FRESH; sign-out PRESENCE |
| Activity | Pairing attempts and failures, unlocks, saves, and the brain's decisions (field names and lengths only, as stored) | paired |
| House (S2) | Devices by area with their class, the feeds question per switch, the player's sources with "shows a camera or a recorder" and (decision 12) "plain" ticks, scenes with their devices, the guest switch question, the versions with times | paired; saves FRESH |
| Connectors (S2, S3) | Servers, tool rows (allow / confirm / never; a locked row shows "never (moves money)" with no other choice), the shop or bank question, new tools not classed, versions | same |
| Privacy and key (S3) | The privacy notice table, 'I have read this', the key field with the spec's advice, the last 4 characters of a saved key | same |
| Memory book (S3) | The three files to read and edit, forgotten notes with restore and delete, 'Erase everything' | FRESH to open |
| Retention (S3) | Journal, undo, audit days with their bounds | same |
| Skills (S3) | Skills with state approved / changed / new, dry-run result, approve, revoke | same |
| Mode (S3) | Product or owner mode; "owner mode has no body yet" | same |
| SSH (S3) | Off/on, the public key | same |
| Wi-Fi (S3) | Networks, password field, the access-point state | same |
| Lost phone and lost robot (S3) | The lost-phone steps, the residual risk of 1.4, the lost-robot list, factory reset with typed confirmation | paired; reset FRESH |
| Language | English / Arabic switch | all |

Texts taken word for word (tests compare them with their source):

- From `brain.local_page`: 'pair this phone', 'pair a new phone', 'sign out every phone' (6545-6550).
- From `brain.privacy_notice.setup_page` (6582): 'I have read this'.
- From `house_controls.guest_switch` (6488): 'Guests may use lights, heating, music and blinds'.
- From `secrets_at_rest.lost_robot` (6563): the five items of the lost-robot list.
- From `secrets_at_rest.keep_off_the_robot` (6562): the key advice sentence (its first sentence, up to "survives a
  stolen robot)").
- From `brain.retention.owner_may_change` (6576): the bounds sentence.
- From `persona/PRIVACY.md` lines 12-25: the 14 rows of the notice table, and its closing paragraph (lines 27-29).
- From the brain at run time: the question's `phone_text` (`app/confirm_text.py` `confirm_phone_text`), unchanged.

Arabic: every key of `i18n/en.json` exists in `ar.json` (test). The Arabic texts are drafts written for the native
review that round 6 already set up; the English spec words stay the authoritative form (CH-25). Numbers stay in
Western digits in both languages where they are codes or fingerprints (the code on the eye is in Western digits).

## 7. What is not built, and why

| What | Why |
|---|---|
| Plain media hosts and folders (H8) | Decision 13: no spec sentence carries it; left on purpose |
| The spend cap on the page (KEY-09) | The spec says "Owner-set cap" but not where; a page that raises a spending figure changes a limit, which round 7 does not do. The cap stays USD 30 (`policy_defaults.monthly_spend_cap_usd`) |
| Hand-offs of drafts and carts to the phone (MEM-07) | The brain produces no hand-off today (no code); a page list with no source would be empty. Needs the MIND lane first |
| The at-robot factory reset gesture | Runs at power-on before setupd, needs the eye boards and the spine's stop-button state: needs the robot |
| The SSH and reset helpers' permission rule installed | The spec's `unix_users` gives setup only the Wi-Fi, access point and mode units "and nothing more" (CH-23; conflict C-05 recorded) |
| A web terminal, a sign-in screen, any credential relay | The spec forbids them (`processes[7]`, `mode_notes[0]`) |
| The gateway plan | Founder decision 7: not chosen |
| An owner signing-key enrolment on the page | `no_brick[2]`: a physical action |
| Push notices to phones | No push channel in the spec; phones are told on their next page load or long poll |
| The certificate under our own domain (TLS-09) | Open founder decision 33; the robot's own certificate is built |
| Local MCP servers on this computer through systemd | Needs a running Raspberry Pi OS; tested with a fake stdio server instead |

## Appendix A: the choices made (CH-xx)

| Id | Choice | Why (stricter reading, or the spec silent) |
|---|---|---|
| CH-01 | A later phone also needs the 3 s crown hold before the code appears | Stricter: presence at the robot every time |
| CH-02 | 'pair a new phone' needs the fresh 5-minute unlock | It changes who holds permissions |
| CH-03 | 'sign out every phone' unpairs every other phone at once and renews the tapping phone's credential; FRESH | U-04: a signed-out phone could otherwise only come back through an approval it cannot get |
| CH-04 | One unlock holder: the last phone that unlocked. Only it answers questions, sees question texts and has fresh rights | Decision 3; the spec's "that phone" |
| CH-05 | Wrong codes counted per robot; reset only by success or the end of a lockout; a code sent with no live code is refused and not counted; time switched off does not count toward the 15 minutes | A per-phone count is trivially bypassed; a network attacker cannot lock pairing when nobody is pairing |
| CH-06 | The code lapses at the earlier of 120 s and the window's end | Stricter |
| CH-07 | A damaged phone store is DAMAGED, never empty | Keeps "a thief cannot pair a phone without a factory reset" |
| CH-08 | Windows on the monotonic clock; the 90-day lapse on the lapse clock (monotonic while running, the off-time gap once at start; corrected after DS04 and DC02, which showed the first never-backwards rule let one forward jump lapse every phone for good); setupd starts before network time; the bridge locks the brain at its own monotonic deadline | A clock set back must not lengthen anything, and a clock pushed forward must not lock the owner out |
| CH-09 | P-256 certificate, SAN risha.local only, 20 years, never renewed; 128-bit fingerprint in 8 groups; the page never prints the fingerprint | Spec: made only at first boot and reset; a forged page could print a matching fingerprint |
| CH-10 | No HSTS | It would lock phones out after a reset |
| CH-11 | Private IPv4, loopback, link-local, IPv6 link-local and ULA only; 100.64/10 and global IPv6 refused; mDNS publishes IPv4 only | Stricter reading of "public addresses" |
| CH-12 | Every POST needs an Origin; only GET and POST exist; body at most 64 KiB | Stricter |
| CH-13 | Pairing requests before a session use a short-lived attempt cookie and token | Spec gap: 'pair this phone' cannot carry a session cookie; recorded |
| CH-14 | A question asked while the ring is up takes the ring down first (a live code dies); the ring is refused while a question is pending; setupd raises it again when the question ends if the window (or `NO_PHONE`) still holds, without lengthening the window (DS08, DC11) | Decision 4; the owner's question flow does not change |
| CH-15 | With the ring up a 3 s hold goes to set-up only: no answer, no remote camera | A pairing hold is not consent to the camera |
| CH-16 | setupd keeps its own unlock record so page actions work while mindd is stopped (owner mode); mindd follows only when told at tap time; a brain restart locks it | The page must work in owner mode, where mindd does not run |
| CH-17 | `reload` needs a fresh unlock of the named phone, re-checked by mindd; at mindd's start the table loads as today | Decision 2: it changes permissions |
| CH-18 | Policy and key files 0640 setup:risha in 0750 folders | 0644 would let `mcp` read them |
| CH-19 | (corrected, DC09) The default key path is `/var/lib/risha/keys/anthropic.key` with or without the link, and the key-file check applies to it; the policy-folder skills list applies only with the link configured | Decision 6 names one path; `RISHA_API_KEY_FILE` keeps `test_app_session.py` 291 green |
| CH-20 | Retention in `owner_settings.json`; an out-of-bounds value refuses the file and the spec defaults stay | Stricter |
| CH-21 | The spend cap is not on the page | No limit changes in round 7 |
| CH-22 | setupd reads tool lists only of servers on the home network or the robot; an internet server's list is read by mindd | setupd needs no internet (6242) |
| CH-23 | The SSH and reset helper units are written; their polkit rule ships as `.proposed`, not installed | `unix_users` "and nothing more" |
| CH-24 | The question text is shown only to the unlock holder | It may hold message text; only the holder can answer |
| CH-25 | Arabic texts are drafts for the native review; English equals the spec | The spec is English |
| CH-26 | setupd's audit in its own file; the page merges mindd's lines through the link | setup cannot read risha's 0600 log |
| CH-27 | `feeds` asked for switch rows; unanswered is allowed and means today plus R01 | Decision 11 |
| CH-28 | setupd's camera proposal uses the brain's camera words and camera systems' names, whole word or token start | Decision 11 |
| CH-29 | New table keys: `money_servers`, `feeds`, `camera_sources`, `plain_sources`, `plain_channels`; snapshot file `house_devices.json` | Decisions 11, 12, 14 and the money lock |
| CH-30 | `phone_answer` keeps its no-id form for the console and the frozen driver; the link always sends an id | Frozen driver rule |
| CH-31 | setupd re-hashes an approved skill's folder for crown and phone approvals and refuses a mismatch | Decision 7, stricter |
| CH-32 | The last paired phone cannot be removed from the page; a factory reset is the way | A removable last phone would open pairing at the robot with the data kept, against `secrets_at_rest` and `lost_phone` |
| CH-33 | A lapsed phone stays in the store as "lapsed" (credential cleared, its hash on the revoked list); the robot does not fall back to the open first-phone pairing; a lapse is never undone | Otherwise a thief could wait 90 days and pair at the robot with the data kept. A forward clock jump no longer causes a lapse (CH-08) |
| CH-34 | The fingerprint check is a step the page will not skip before the code; the phone list shows when and by what each phone was paired | DS01: the one defence against a device between phone and robot |
| CH-35 | PRESENCE: 'sign out every phone', factory reset and 'erase everything' need a crown hold at the robot as well as the fresh unlock | DS02: a copied cookie must not be able to lock the owner out; stricter than the spec, recorded |
| CH-36 | A crown hold answers a question only when it started after the question finished and not under the set-up layer; with no start time, today's result | DS03; spec `confirmation.physical`; frozen driver rule |
| CH-37 | The session cookie is sent again with a fresh Max-Age whenever `last_used` is written | DS05; spec "lapses after 90 days without use" |
| CH-38 | A second device using the same code blocks the approval; the approval needs a 4-letter tag the approver reads off the new phone; names refuse Unicode categories Cc, Cf, Co, Cs, Zl, Zp and duplicates | DS06 |
| CH-39 | Request bodies counted while received (64 KiB), depth at most 8, exact JSON types; setupd's unit has `MemoryMax=128M` | DS07 |
| CH-40 | Per-peer limits; a newcomer is refused, never the oldest dropped; 8 of 32 slots for valid sessions; a lockout shows the guessing address | DS08 |
| CH-41 | Writes that must go together have a fixed order; table and snapshot share a `gen`; a revoked list stops `.prev` bringing back a credential; a pairing is pending until the phone's first request | DS10, DS11, DS12 |
| CH-42 | In the product, loopback and the robot's own addresses are refused | DS13 |
| CH-43 | The robot never renames itself on an mDNS conflict | DS17 |
| CH-44 | Every history version of the table is kept until a factory reset | DC08; spec `stored` "every change keeps the previous version" |
| CH-45 | Plain-name marks refuse camera and doorbell apps and makers, security words and mirroring receivers, and need the owner's "no camera" answer; the rule sits only in the owner branch after `house_class` | DC01, DC04 |
| CH-46 | Snapshot matching uses names, aliases and areas in the squeezed form; an area with several devices is security when a snapshot exists; a refused snapshot makes name and area calls security | DC03, DC07, DC10 |
| CH-47 | "other" for what a plug feeds keeps R01; only "comfort" lifts it | DC12 |

## Appendix B: findings for other lanes (no change made here)

- The brain's unlock runs on the policy clock, which is the wall clock (`app/stack.py` 96): setting the clock back
  during an unlock lengthens it. The bridge's monotonic deadline covers the page's unlock; the console's is unchanged.
- The brain's call-time money field list (`policy.py` 46, 8 names) is not the spec's 13 (`money_fields`, 6528).
- `MemoryBook` has no restore of a forgotten note (the docstring says "restore by hand"); S3 adds one through the link.
- The frozen driver binds three `RishaApp` functions to its own object (run.py 255-291): any lane changing them keeps
  to the frozen driver rule of section 0.

Added after the design checks of 2026-12-19:
- MIND lane (DS16): the 30 s confirm grants run on the wall clock (`policy.py` 1234, 1252, 1288: `self.clock() +
  confirm_grant_seconds`; `app/stack.py` 96 makes `clock` the wall clock), so a clock set back by a day keeps one
  approved call open for a day, against "a clock set back must not lengthen anything". Proposed: keep grants on
  `time.monotonic()` (only the grant expiry; the time-of-day offset of the tests stays on the wall clock). Test that
  would catch it: a grant given, the policy clock set back 3600 s, the same call asked again 31 s later on the
  monotonic clock: it must be asked. Not changed by this lane.
- MIND lane (DC13): decision 19's cancel must also run on `Policy.lock()`, not only on the unlock's own timeout (3.7).
- MIND lane: the speech key `voice/adapters/deepgram_flux.py` line 16 defaults to `/etc/risha/deepgram.key`, a
  secret on the system partition, like the old model key path (DC09's reasoning); for the next voice step.
- HOUSE-SERVER lane (DC03): please confirm on the trial server how the house server's assistant matches names (its
  aliases, and how loosely it normalises spelling: case, hyphens, spaces, accents), and whether a device can be added
  without the robot seeing it; any contradiction comes back to S2 as a stricter fix.
- EXAMINER lane (DC06): please confirm, before the "after" half, that the r11 frozen owner table loads through the
  new loader on the final commit (unknown keys are ignored; a known key of the wrong type refuses the file).
  (2026-12-22: true of `load_owner_table`, the door the evaluation uses; the policy folder's door refuses unknown keys.)

## Response to the design checks

Written 2026-12-19 by the SETUP lane, after the two independent checks in `design/rev-c/round7/CHECK-SETUP-7.md`
("Design check: security", DS01 to DS24, and "Design check: spec", DC01 to DC16; both said "ready after fixes").
Each finding was checked again here before the design was changed. The four experiments of the checkers were run
again on this computer with the real brain code and gave the same results: a crown hold that started 2.5 s before
the question answered it (`allowed`); a 60,006-byte body nested 30,000 deep raised RecursionError in `json.loads`,
starlette read a 4,194,304-byte chunked body with no Content-Length, and `bool("false")` is True; twelve camera and
doorbell app names (Ring, Blink, Hik-Connect, Arlo, Nest, Eufy Security, Wyze, Tapo, Doorbird, Ezviz, Lorex, Swann)
pass every refusal decision 12 had; the lapse rule as first written lapsed both phones after a 91-day forward jump
and kept them lapsed after the clock was corrected. The code behind the other findings was read: `session.py`
902-931 (`crown_hold` never reads `started`), `policy.py` 1234 and 1288 (grants end at `self.clock() + 30`, the wall
clock by `app/stack.py` 96), `policy.py` 804-815 (`table_file_ok`: `os.stat` then a separate open by name),
`app_defaults.json` 69 (the key at `/etc/risha/anthropic.key`), `persona/evals/run.py` 366 and 536-541 (the frozen
driver calls `crown_hold(CROWN_HOLD_S)` with no start time and overrides `table_file_ok` with a one-argument
function), and the spec sentences each finding names.

Every finding was right in substance. Where a checker's proposed change was not taken as written, the reason is in
the table. Nothing here changes a limit, a speed, a time budget, the safety controller or the way the robot drives;
the spec and `protocol/limits.json` are not edited; new spec conflicts are in SPEC-PROPOSALS.md (SP-SETUP-11 to 14
and SP-SETUP-10 widened).

| Finding | Right? | What changed in the design (section) | Tests added (stage) |
|---|---|---|---|
| DS01 relay at pairing | Yes. The first version's claim that the owner's phone would be told "already used" was wrong: in a relay the phone talks only to the attacker | 1.2 row rewritten: the fingerprint check is the one defence; a pairing step that cannot be skipped (the code field appears only after "The fingerprints match" is ticked); the phone list shows when and by what each phone was paired; residual risk in 1.7; page texts (6) | `test_code_field_only_after_the_fingerprint_step`, `test_phone_list_shows_when_and_by_what_each_was_paired`, Playwright E2E-06 (S1) |
| DS02 cookie taken after a clicked-through warning | Yes | "A warning after pairing means stop" on the page and in the guide; a 3 s crown hold with nothing pending shows the fingerprint inside the set-up frame; unlock, holder change, pairing and unpairing are signs on the eyes and notices; NEW: 'sign out every phone', factory reset and 'erase everything' need a crown hold at the robot (PRESENCE, 2.5, 2.8), so a copied cookie cannot lock the owner out. Item 4 (a WebCrypto key) not adopted: a page that got the cookie runs in the robot's own origin and could use the key too (1.4). Residual risk in 1.7; SP-SETUP-12, SP-SETUP-13 | `test_sign_out_every_phone_needs_a_crown_hold`, `test_presence_hold_must_start_after_the_frame`, `test_idle_hold_shows_only_the_fingerprint_frame`, `test_holder_change_unpair_and_pairing_are_shown_on_the_eyes_and_told`, `test_after_pairing_warning_means_stop_text` (S1); `test_erase_needs_a_crown_hold` (S3) |
| DS03 a hold started before the question | Yes (experiment repeated) | 3.4: a hold answers only when it started at or after the moment the question finished (`_confirm_spoken_at`, else `_confirm_asked_at`) and not while the set-up layer was up; with no start time, today's result (frozen driver); the eye driver always passes `started`. 3.6: setupd gets a hold only if it started after the current layer went up | `test_hold_started_before_the_question_is_no_answer`, `test_hold_started_under_the_ring_is_no_answer`, `test_hold_with_no_start_time_keeps_todays_result`, `test_eye_port_always_passes_started`; planted faults (S1) |
| DS04 clock pushed forward | Yes (model repeated) | 1.6, 2.6, 2.14: the lapse clock counts the 90 days on the monotonic clock while running plus the off-time once at start; a jump while running is logged, not counted; setupd starts before network time. Not adopted: "keep a lapsed hash so another phone can undo a lapse" (a jump no longer lapses anything, and an undo without a crown hold would be looser than pairing again). Residual (a wrong real-time clock at start) in 1.7; SP-SETUP-14 | `test_forward_jump_while_running_lapses_nothing`, `test_set_back_while_running_keeps_nothing_alive`, `test_off_time_counts_once_at_start`, `test_counted_time_survives_a_restart`, `test_clock_file_lost_falls_back_without_lapsing` (S1); `test_setup_unit_starts_before_network_time` (S3) |
| DS05 cookie dies in the browser at 90 days | Yes (a browser removes a cookie when its Max-Age ends; the first version sent it once, 2.6) | 2.6: the same cookie is sent again with a fresh Max-Age whenever `last_used` is written | `test_cookie_renewed_on_use`, Playwright E2E-06; planted fault "cookie sent once" (S1) |
| DS06 a stranger types the code first under a chosen name | Yes | 2.7: a second device with the used code blocks the waiting approval; a 4-letter tag shown on the new phone must be typed by the approver; names refuse Unicode categories Cc, Cf, Co, Cs, Zl, Zp and a paired phone's name; 1.1 row; 2.5 routes | `test_second_device_with_the_used_code_blocks_the_approval`, `test_approval_card_and_new_phone_show_the_same_tag`, `test_name_with_format_characters_or_a_paired_name_refused` (S1) |
| DS07 request bodies | Yes (experiment repeated; it used starlette 1.7.0, the robot lock pins 1.10.0; the fix does not depend on the version) | 2.9 item 5: bytes counted while received, 413 past 65,536, chunked included; RecursionError caught; depth at most 8 by an iterative walk; exact JSON types, unknown fields refused; refusal audited in `finally`. 3.1: the link checks types (`allow` must be a JSON boolean). 4.3: `MemoryMax=128M` for setupd | `test_body_counted_while_received_chunked_and_oversize_refused`, `test_deep_nesting_is_400_not_500`, `test_string_false_is_not_a_boolean`, `test_unknown_field_refused`, `test_refusal_audited_even_when_a_handler_fails`, `test_answer_allow_must_be_a_json_boolean` (S1); `test_setup_unit_has_memory_max` (S3) |
| DS08 pairing kept from working | Yes | 2.7, 2.9, 1.2: per-peer limits; a newcomer is refused, the oldest never dropped; 8 of 32 slots for valid sessions; a question no longer ends a window (the ring comes back, the 120 s are not lengthened); the lockout is shown with the guessing address. The per-robot count of wrong codes stays (it is the spec's rule); its nuisance is a residual risk (1.7) | `test_per_peer_limits_and_newcomer_refused`, `test_owner_attempt_is_never_pushed_out`, `test_session_slots_kept_under_a_flood`, `test_lockout_shown_with_the_guessing_address`, `test_ring_comes_back_after_a_question_in_a_window` (S1) |
| DS09 restoring a looser table | Yes | 4.2 routes: a restore is built as a save with every check of today; a looser restore needs a second tap; a money-locked row never comes back looser | `test_restore_runs_every_save_check`, `test_restore_looser_needs_the_second_tap` (S2) |
| DS10 writes that go together | Yes | 1.5: fixed orders (history, snapshot, table, reload; revoked list, store; audit, store, answer); table and snapshot share `gen`, a mismatch is the stricter case; the "new phone" notice is derived from the store | `test_crash_between_files_leaves_the_stricter_case`, `test_notice_derived_from_the_store_survives_a_cut` (S1); `test_refused_or_other_gen_snapshot_makes_named_calls_security` (S2) |
| DS11 `.prev` brings back a revoked phone | Yes | 1.5, 2.3: an append-only revoked list checked on every lookup and on fallback | `test_prev_never_brings_back_a_revoked_credential` (S1) |
| DS12 lost answer at pairing | Yes | 2.6: a pairing is PENDING until the new phone's first request within 60 s; a first phone that never confirms leaves the robot in `NO_PHONE` | `test_pending_first_phone_dropped_when_never_confirmed`, `test_pending_entry_becomes_real_on_its_first_request` (S1) |
| DS13 programs on the robot reach the page | Yes | 2.9: loopback and the robot's own addresses refused in the product (loopback only for tests, set in code); 4.3: `IPAddressDeny=localhost` on the MCP unit. The checker also asked to deny the robot's own addresses in the unit: not possible statically (the home-network address changes), so setupd's own refusal is the defence | `test_own_address_and_loopback_refused_in_product` (S1); `test_mcp_unit_denies_localhost` (S3) |
| DS14 look-alike fingerprint from the model | Yes | 1.3, 3.6: the fingerprint is drawn only inside the set-up frame, which the `show` tool cannot draw; guide words; eye-firmware note | `test_fingerprint_only_inside_the_setup_frame`, `test_show_tool_cannot_draw_the_setup_frame` (S1) |
| DS15 plain-HTTP copy of the page | Yes | 1.2 row; page and guide words ("https", "a warning the first time"); 'add to home screen'; residual risk in 1.7. HSTS stays off (CH-10) | `test_pairing_screen_says_https_and_warning` (S1) |
| DS16 grants on the wall clock | Yes (`policy.py` 1288; `app/stack.py` 96) | MIND lane's code: recorded in 1.6 and Appendix B with the proposed change (grant expiry on the monotonic clock) and the test that would catch it. Not changed by this lane | Test described in Appendix B for the MIND lane |
| DS17 another device takes `risha.local` | Yes | 1.2 row, 2.13: the robot never renames itself; a conflict is an audit line, a notice and a sign | `test_mdns_conflict_never_renames` (S1; the real responder needs the robot) |
| DS18 moving the unlock moves the question | Yes | 2.8, 3.3: a holder change ends a pending question as a no and tells both phones | `test_holder_change_ends_the_pending_question_as_no` (S1) |
| DS19 any phone renames another | Yes | 2.5: renaming another phone is FRESH | `test_renaming_another_phone_needs_fresh` (S1) |
| DS20 check then open by name; folder; owners | Yes (`policy.py` 804-815) | 3.5: open once with `O_NOFOLLOW`, `fstat` the open file, refuse a folder the brain can write (skipped only under the frozen driver's own override); 2.3: setgid folders give the group, setupd never `chown`s | `test_symlinked_table_refused`, `test_table_in_a_folder_the_brain_can_write_refused`, `test_file_modes` widened (S1) |
| DS21 lockout forgotten after a crash | Yes | 2.3, 2.7: the wrong count is written before each answer, the lockout at once | `test_lockout_written_before_the_answer` (S1) |
| DS22 second `/api/pair/finish` | Yes | 2.5: refused (409), the attempt ends at the first | `test_second_finish_refused` (S1) |
| DS23 'erase everything' erases the pairing record | Right that the record went. The change asked (keep the pairing audit lines) would break the spec sentence "'Erase everything' empties ... the audit log at once" (`retention.owner_may_change`, 6576), so instead the phone store, which the erase does not touch, keeps who paired which phone and when; the erase is a notice and a sign and needs a crown hold (4.3 item 3) | `test_erase_keeps_the_phone_store_and_tells_every_phone` (S3) |
| DS24 states tell a guesser when a code is live | Yes | 2.5, 2.7, 2.11: one attempt state `wait`; a code with no live code gets the wrong-code answer (not counted); `pair` true unless damaged or full | `test_no_live_code_answer_equals_a_wrong_code_answer`, `test_attempt_state_never_tells_a_live_code` (S1) |
| DC01 camera apps marked plain | Yes (experiment repeated: 12 names pass) | 4.2.4: a list `CAMERA_APP_NAMES` (the twelve and more), security words and phrases and the mirroring receivers are refused by setupd and ignored by the brain; the page asks "Can this app or input ever show a camera, a doorbell or a recorder?" and saves only on "no"; decision 12 named as the one exception to "nothing that needs the phone today may come to need less", with the leftover risk | `test_camera_apps_cannot_be_marked_plain`, `test_security_words_and_mirroring_cannot_be_marked_plain`, `test_plain_mark_needs_the_no_camera_answer`; planted fault "Ring accepted" (S2) |
| DC02 clock pushed forward | Yes (same as DS04) | as DS04 | as DS04 |
| DC03 snapshot without aliases | The alias behaviour of the house server was not tried by the checker or here; the strict side is taken anyway | 2.3, 4.2.4: the snapshot keeps every alias; names, aliases and areas matched in a squeezed form, in the brain and in setupd's save check; `reload` re-reads it; the page shows its age; the HOUSE-SERVER lane is asked to confirm (Appendix B) | `test_snapshot_alias_match_is_security`, `test_snapshot_squeezed_spelling_match_is_security`, `test_save_refused_when_an_alias_equals_a_comfort_name` (S2) |
| DC04 where the plain rule sits | Yes (experiment repeated: a guest gets every comfort call) | 4.2.4: only in the owner branch of `_decide_outside`, after `house_class`; every value of a doubled key; exactly one player by entity | `test_plain_source_guest_with_the_switch_on_still_refused`, `test_plain_source_doubled_key_with_an_unmarked_value_asks`, `test_plain_source_two_players_or_an_area_asks` (S2) |
| DC05 the fresh test checks itself | Yes | 2.8: a hand-written table of the spec's list compared with `ROUTES`; every POST is FRESH or PRESENCE except a named list | `test_every_post_route_is_fresh_except_the_named_list`; planted fault "a FRESH route declared SESSION" (S1) |
| DC06 "absent means today" exceptions | Yes (the frozen table's keys read again: `about`, `house`, `house_about`, `servers`) | Section 0 rule 2 lists every exception; 3.5: unknown keys ignored (since 2026-12-22 at the in-process door only); the EXAMINER lane is asked to load the r11 table through the new loader (Appendix B) | `test_unknown_keys_are_ignored` (S1) |
| DC07 the other owner files | Yes | 3.5, 4.2.4: every policy-folder file gets the open-once owner check; a refused snapshot makes name and area calls security; refused settings, skills or servers files keep the defaults | `test_every_policy_file_gets_the_owner_check` (S1, S2, S3) |
| DC08 a spec conflict not recorded | Yes | SP-SETUP-11 (`stored` against `unix_users`), SP-SETUP-10 widened ("each named and removable"); 2.3: every history version is kept until a factory reset | `test_every_version_kept` (S2) |
| DC09 two key paths | Yes (`app_defaults.json` 69) | 4.3 item 1, CH-19: one default path `/var/lib/risha/keys/anthropic.key` with or without the link; `RISHA_API_KEY_FILE` still overrides | `test_default_key_path_is_under_var_lib` (S3) |
| DC10 area calls | Yes | 4.2.4: said plainly: with a snapshot, an area with more than one device is security, also for a guest's kitchen lights; decision 14's and the spec's wording kept (stricter than today's W02), only when a snapshot exists | `test_area_call_with_a_snapshot_is_security_for_a_guest` (S2) |
| DC11 ring not raised again | Yes | 3.2, 2.7: setupd raises the ring again on `question_ended` in `NO_PHONE` or `WINDOW`; the unpaired page says eye timers are paused until the first phone | `test_ring_raised_again_after_question_ended`, `test_unpaired_page_says_timers_paused_until_first_phone` (S1) |
| DC12 "other" turns off R01 | Yes | 4.2.4: R01 applies to "other" too; a new answer "comfort", saved with a fresh unlock, is the only one that lifts it | `test_feeds_other_keeps_r01` (S2) |
| DC13 links to the MIND lane | Yes | 3.7: decision 19's cancel must run on `Policy.lock()`; S2 builds on the MIND lane's `house_line.py` | `test_page_lock_cancels_a_background_task` (S1) |
| DC14 touch meaning under the ring | Yes | 3.6: the touch path (`RishaApp.interrupt`, session.py 1634) is unchanged; only a reported hold is routed | `test_touch_still_interrupts_with_the_ring_up` (S1) |
| DC15 message names | Yes | 3.3: U2's names (`question`, `expires`, `audit`); the brain's own event keeps `question_id` | `test_message_names_are_u2s` (S1) |
| DC16 two sentences without a row | Yes (both sentences found in the spec, lines 6259 and 6562) | Trace rows OWN-01 and TOK-01; 4.3: RUN_ON_ROBOT names every rule and folder owner; every token step shows the sentence word for word | `test_run_on_robot_names_every_rule_and_folder_owner`, `test_token_steps_show_the_narrowest_token_sentence` (S2, S3) |

**Is S1 buildable from sections 2 and 3 alone?** The whole design was read once more as a builder would, after the
corrections. Yes, with these notes. Sections 2 and 3 now name every file and its owner, mode and order of writing;
every route with its access level, body fields and answers; the request checks in order with their status codes;
the pairing states, limits and texts; the lapse clock; every link verb, argument type, event and error code; and each
brain function to change with its line today. Gaps found on that read and closed in the text: the question route
still used the old names; a presence action could clash with the pairing ring or a question (now refused while
either is up); setupd could not tell whether a hold began after the eyes asked for it (the bridge now forwards only
such holds); the pending presence action had no way to reach the page (`presence` in `/api/session`); the signs on the
eyes had no closed list of texts. A cross-check by script found every S1 test named in the trace table and in
sections 1 to 3 in the S1 test list of 4.1, apart from two that the trace table itself places in S3 (the reset
tests). Two things S1 cannot settle alone and must get from another lane before it lands: the line in the speaking
loop that records when the question finished (3.4; the MIND lane owns that loop and goes first) and decision 19's
cancel on `Policy.lock()` (3.7). Both are named in 3.7 and in Appendix B. Stays "needs the robot", unchanged: the eye
boards and the real crown timing, the set-up frame's look on real eyes, the mDNS responder's conflict handling, real
users and folder owners, whether the Pi 5's clock battery is fitted, and how real phone browsers show the
certificate (TLS-04, TLS-05).

## Corrections after the review of stage S1, part A (2026-12-22)

The security review of the built core (`CHECK-SETUP-7.md`, "Review of stage S1, part A", findings S1A-01 to
S1A-12) showed places where the design itself was too loose or silent. The code was fixed in fix round 1 (record:
`ROUND-7-SETUP.md`, "Stage S1, part A: fix round 1"); the design is corrected here, and in the sections named.

| Finding | Design was wrong or silent? | Where the design changed |
|---|---|---|
| S1A-01 the pairing record erased by refused requests | Yes: 2.12 put every line in one rotating file and showed the newest 200 | 2.12 (two files, throttle, cap, the page's own 200 places), 2.3 rows |
| S1A-02 a non-ASCII digit in the Host port gave a 500 | No (2.9 already says every refusal is audited inside try/finally); code only | 2.9 note below |
| S1A-03 a presence action survived a change of holder | Silent: 2.8 did not say what a holder change does to a waiting action | 2.8 note below |
| S1A-04 any phone ended the holder's unlock | Silent | 2.5 route row, 2.8 |
| S1A-05 look-alike and invisible names | Yes: DS06's rule compared without trimming or NFKC | 2.7 Names |
| S1A-06 answer time told a live code | Yes: DS24's sentence was not true of the timing | 1.7 residual, note below |
| S1A-07 "never paired" read from missing files | Yes: 1.5 had no record that a phone was ever paired | 2.3 row `paired_once`, note below |
| S1A-08 link events acted on unchecked | Silent on event values | 3.3 note below |
| S1A-09 two approved later phones with 3 paired | Code only | note below |
| S1A-10 two setupd on one data root | Silent | 2.3 row `setup/lock` |
| S1A-11 appends through links, a 0666 store | Silent | 2.12, note below |
| S1A-12 small differences | Partly | notes below |

Notes (each is the rule the code now follows):
- 2.8 (S1A-03): a holder change drops the waiting presence action of any other phone (`presence_dropped`, why
  `holder_change`), and a hold runs the action only while its phone is still FRESH (else `presence_dropped`, why
  `not_fresh`). PRESENCE is FRESH at the request AND at the hold.
- 2.9 (S1A-02, S1A-12): the Host port and Content-Length are ASCII digits only (never `str.isdigit()`); a malformed
  Content-Length is 400. Any unexpected error inside the checks is a 400 `check_error` with its `request_refused`
  line and the security headers. A bracketed Host must be an IPv6 address (`[192.168.1.50]` is 421). An Origin with
  user information, a query or a fragment is refused, and one trailing dot is removed from it as from the Host (so
  `https://risha.local..` is refused). HEAD is answered for every static file (`/static/*`, `/i18n/*`) and nothing
  else. `--fake` (fakes for every port and loopback allowed, set in `__main__` from the flag) refuses to start with
  the product's data root or a listen address that is not loopback; a static test checks that no file under
  `brain/deploy/` passes `--fake`.
- 2.6 and 1.5 (S1A-07): after the first pairing is in the store setupd writes an empty `revoked.json` (when none
  exists) and `paired_once`. At start, with `paired_once`: a missing or empty phone store is DAMAGED, and a missing
  `revoked.json` is a lost one. Whenever `.prev` would be used and `revoked.json` is missing or bad, the store is
  DAMAGED. A store with phones and no marker (a cut between the store and the marker) gets its marker at start.
  A store entry whose `last_used_counted` is not a finite number of at least 0 makes the file unreadable (it would
  never lapse); `clock.json` with a counted or wall time that is not finite is unreadable too.
- 2.7 and 2.11 (S1A-06): every answer to `/api/pair/code` leaves no sooner than 250 ms after it was taken.
- 2.7 (S1A-09): a hold shows no code, and `/api/pair/finish` is refused `409 full` (audited `pair_finish_refused`),
  while paired plus waiting phones reach 4; a waiting phone confirmed past 4 is dropped (`pair_pending_dropped`,
  why `full`), never an unhandled error.
- 2.3 and 2.12 (S1A-11): at start setupd looks at every entry of `setup/` and `setup/tls/` without following links:
  a link, anything but a plain file or folder, or an entry of another owner makes the store DAMAGED; a mode that is
  not the planned one (0600 files, 0644 certificate, 0700 folders) is put back and audited `file_mode_fixed`.
- 3.2 (S1A-12): setupd checks with SO_PEERCRED that the socket is served by mindd's user (`risha` on the robot,
  read with `pwd`; this process's own user in the tests and `--fake`) and speaks to no other. A request with no
  answer within the timeout closes the link (the page says "the brain is not running"), and setupd asks mindd for
  its status every 15 s, so a brain that went silent shows as down.
- 3.3 (S1A-08): setupd acts on an event only when its keys and values match `linkproto.EVENT_SPECS` (an unknown key
  refuses it; numbers must be finite and in range). A crown hold's `held_s` is 0 to 600 s and its `started` no more
  than 10 minutes before setupd's `mono()` and no more than 5 s after it. A refused event is counted and audited
  (`link_event_refused`, at the 1st, 10th, 100th and 1000th). Part B's brain side must send these shapes.

## Corrections after re-check 1 of stage S1, part A (2026-12-22)

The findings are S1A-R101 to S1A-R111 in `CHECK-SETUP-7.md`; the tests are `test_setup_review2.py`. Where this section
and an older sentence differ, this section holds.

- 2.12, 2.5 (S1A-R101, S1A-R102, S1A-R103, S1A-R111): the activity list, the kept lines, the cap and the daily tidy;
  see the first paragraph of 2.12.
- 2.7 (S1A-R105): names; see "Corrected again" there and the rest in 1.7.
- 2.9 (S1A-R108, S1A-R109): the connection gate, the body deadline, one code of an attempt at a time; items 0 and 6.
- 3.2 (S1A-R106): mindd's `status` reply is checked like its events. `question` must be null or exactly
  `{"question": <16 hex>}`, `name` null or a text of up to 64 characters, `battery` null or 0 to 100. A value of
  another shape is taken as null and audited (`link_event_refused`, `ev` = `status:<fields>`).
- 1.7 (S1A-R107): the write of a wrong code can still be told by its delay on another connection; a written limit.
- 2.3 (S1A-R110): setupd reads its files without following links and without waiting (a named pipe in the place of a
  file made the start hang for ever). At start every bad entry of `setup/` (a link, a pipe, a folder other than `tls`,
  a file of another owner) is renamed to `<name>.bad` in the same folder, never followed or deleted; the store is
  DAMAGED, and stays so at every start until a factory reset, because the `.bad` entry is itself a bad entry.
- 6: the page's activity box has four lists and four "Older" buttons; a refused name says that the name is the
  problem, no longer that the code is wrong.

## Corrections after re-check 2 of stage S1, part A (2026-12-22)

The findings are S1A-R201 to S1A-R206 in `CHECK-SETUP-7.md`; the tests are `test_setup_review3.py`. Where this section
and an older sentence differ, this section holds.

- 2.9 item 0 (S1A-R201, S1A-R205): the gate counts every connection, whichever address of the robot it came to; a
  connection older than 2 s makes room before a newer one; asyncio's log lines are limited too.
- 2.9 item 6 (S1A-R202): a POST takes its slot when its body is there; an answer not read for 10 s ends its connection.
  What a device in the house can still do to new visitors is a written limit in 1.7, not an open fault.
- 1.7 (S1A-R205): "a newcomer always gets in" was wrong; the sentence now says what the gate does, with the figures.
- 2.7 (S1A-R203): names; see the last "Corrected again" there and the rest in 1.7.
- 2.12 (S1A-R204): a wall clock that jumped erases no line while setupd runs; new kind `tidy_skipped` in
  `setup/audit.jsonl`. The tidy at start is a written limit in 1.7.
- S1A-R206: four parts of the earlier fixes got the tests they lacked; no behaviour changed.

## Corrections after re-check 3 of stage S1, part A (2026-12-22)

The findings are S1A-R301 and S1A-R302 in `CHECK-SETUP-7.md`; the tests are `test_setup_review4.py`. Where this section
and an older sentence differ, this section holds.

- 1.7 (S1A-R301): the sentence that a device in the house cannot "keep a paired phone out" was untrue and is corrected;
  a new point says what the memory does under a flood, with the figures, and what a device with many addresses can
  still do to a paired phone's new connections.
- 2.5 and 2.9 item 0 (S1A-R301): `http` is setupd's own protocol class, not `"h11"`; the limits of what a connection
  can keep; the store of TLS sessions; the memory guard.
- 4.3 item 10 (S1A-R301): the size at rest is to be measured on the robot.
- S1A-R302: three parts of fix round 3 got the tests they lacked; no behaviour changed.

## Corrections after re-check 4 of the set-up core (2026-12-22)

The findings are S1A-R401 and S1A-R402 in `CHECK-SETUP-7.md`; the tests are `test_setup_review5.py`. Where this section
and an older sentence differ, this section holds.

- 1.7 (S1A-R401, S1A-R402): the memory point claimed a bound that connections ending before their handshake broke; it now
  has the true highest figures of every path and says what they do not hold (the robot, the kernel's own buffers). The
  figures for many silent connections are new too.
- 2.9 item 0 (S1A-R401): the limits before the handshake.

## Corrections after part 1 of re-check 5 of the set-up core (2026-12-22)

The findings are S1A-R501 to S1A-R505; the tests are `test_setup_review6.py` and two changed ones in
`test_setup_review4.py`. Where this section and an older sentence differ, this section holds.

- 1.7 (S1A-R501): the kernel's memory for the connections was named as unknown; it is now bounded and measured, a new
  point. The bound of 128 MB is for the program and the kernel's part together.
- 2.9 item 0 (S1A-R501): the kernel's buffers, the waiting queue, and what happens to a connection that is closed while
  something is still on its way.
- 1.7 (S1A-R504): the rate is given for each number of addresses; one figure without a kept log is replaced by a new
  measurement.
- 1.7 and 2.9 item 0 (S1A-R505): the older flood figures are from Python 3.13; the robot's 3.11 accepts connections a
  little differently. The floods are now measured on 3.11 with the kernel's part (1.7), and the length of the waiting
  queue follows a rule with its price written beside it (1.7).
