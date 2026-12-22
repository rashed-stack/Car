# Round 7: checks of the set-up program

## Design check: security

Written 2026-12-19 by an independent checker who did not write the design. Read in full: `DESIGN-SETUP.md` (all 1137
lines), the lead's decisions of round 7, the two maps of the set-up program's requirements and of the brain's side, the
spec's `brain.local_page`, `secrets_at_rest` and `confirmation` sentences (`design/spec.json` 6500-6567), and the brain
code the design names (`policy.py` unlock 608-631, table check and load 808-848, grants 1234-1289; `app/session.py`
`_confirm`, `crown_hold`, `phone_answer` 877-958; `tools/toolbox.py` `_show` 364-367; `body/devices.py` `SimEyes`
65-110; `app/stack.py` clock 90-97). No file in the repository was changed except this section. No paid run.

Two small experiments were run on this computer (scratch scripts kept outside the repository):

- E1 (real `RishaApp.crown_hold`, called on a stand-in object): a pending crown-or-phone question asked at t=1000 s;
  a hold reported as 3.5 s long that STARTED at t=997.5 s, before the question. Result: `allowed`, the question's
  answer became True, event `confirm_answer allow=True by=crown`. The `started` argument is never compared with the
  question.
- E2 (standard library and starlette 1.7.0, in-process ASGI call): a 60,006-byte JSON body nested 30,000 deep makes
  `json.loads` raise RecursionError, which is not a ValueError; a POST with `Transfer-Encoding: chunked` and no
  Content-Length was read whole by `request.body()` (4,194,304 bytes, status 200); `bool("false")` is True, and the
  brain's `phone_answer` does `bool(allow)`.

### What held up under attack

- Cross-site request from a page open on the owner's phone: the SameSite=Strict `__Host-` cookie, the required
  Origin, the anti-forgery token and the JSON-only body each stop it alone; no CORS header; OPTIONS refused (2.9).
- DNS rebinding: the Host check runs before any route and a rebinding page cannot send Host `risha.local` (2.9 item 2).
- Clickjacking: `frame-ancestors 'none'` and `X-Frame-Options: DENY`.
- Session fixation before pairing: the attempt cookie is `__Host-`, set by the robot only, and the session credential
  is minted for the attempt that entered the code; a foreign page cannot plant either.
- Guessing the code: counted per robot, only while a code is live, 5 wrong then 15 minutes, the lockout kept across a
  restart with time switched off not counted (2.7, CH-05). At most 5 guesses per live code: a chance of at most 5 in
  1,000,000 per crown hold, whatever the number of phones guessing.
- Replaying a phone answer or a socket message: the question id (64 random bits) binds an answer to one question and a
  resolved question takes no second answer; only the `setup` user's process passes the socket's peer check.
- The model: it runs as `risha`; the socket refuses that uid; the policy and key files are `setup`-owned 0640; the
  pairing code is on the left eye, which the `show` tool never uses (the eye comes from `tool_defaults.json`, not from
  the model); `show` is refused while the ring is up and raising the ring clears the model's picture.
- The short windows (120 s code and window, 5-minute freshness, 15-minute lockout, setupd's 30-minute unlock) run on
  the monotonic clock, and the bridge locks the brain at its own monotonic deadline (CH-08).
- Error answers and timing: codes and credentials compared with `hmac.compare_digest`; only hashes of credentials are
  stored.

### Findings

**DS01 (major). A device that sits between the phone and the robot at pairing wins, and the design's claimed second
defence does not exist.** Place: 1.2, the row "A device answers to risha.local (mDNS spoofing) or intercepts the first
plain HTTP visit". The row says that if the attacker relays a code, "the owner's own phone is then told 'this code was
already used by another device' and the phone list shows the stranger". In a relay the owner's phone never talks to the
robot: it talks only to the attacker's page, so it is never told, and the attacker can show it any phone list. Any
device on the home network can answer to `risha.local` (mDNS has no authentication) or poison the network. The owner
expects a certificate warning at pairing anyway (spec: "The browser warns at pairing"), so the attacker's warning looks
normal. For the first phone the relayed code pairs the attacker's device at once, with no confirm. The ONLY defence is
the owner comparing the certificate fingerprint on the right eye with the one the phone's browser shows, and that is
hard on a phone (32 hex digits behind two or three taps). Change: correct the row and section 1.7 to say plainly that
the fingerprint comparison is the one defence against a device on the home network at pairing; make it a separate,
unskippable step in the page and the guide with the exact taps per browser (TLS-04); after pairing, show on the new
phone's real page the list of phones and the time each was paired, so a relayed pairing leaves a visible trace the next
time the owner reaches the real robot.

**DS02 (major). After pairing, a repeated certificate warning lets a network attacker take the phone's cookie, and a
stolen cookie is the whole owner.** Place: 1.4, 2.6, 2.8, CH-03, CH-04. The spec says some browsers "may warn again";
the owner has been taught to click through a warning. If they click through an attacker's warning, the browser sends
the `__Host-risha` cookie to the attacker (cookies follow the name, not the certificate). With the cookie: `POST
/api/unlock` needs only a session (any paired phone may unlock and becomes the holder), then every FRESH route is open:
read the memory book, change the table, replace the key, unpair the owner's other phones. With a copy of the owner's
own cookie the attacker can tap 'sign out every phone' first: the shared phone entry gets a new credential that only
the attacker holds, the owner's phone is out, and since the last phone cannot be removed (CH-32) the owner's only way
back is a factory reset that erases the data. Change: (1) the page and guide say "a warning AFTER pairing means stop;
do not continue" (record for the next spec change beside "some may warn again"); (2) the fingerprint can be shown on
the eye on demand from the robot (for example, a 3 s crown hold with nothing pending and no question, shown inside the
set-up frame the model cannot draw), so the owner can check a later warning; (3) 'sign out every phone', 'remove' and
a holder change send a notice to every phone AND are shown on the eyes; (4) consider a proof-of-possession key made at
pairing (WebCrypto, not extractable, kept in the browser) that signs every state-changing request, so a copied cookie
alone is useless after the page is closed. Spell out in 1.7 what remains.

**DS03 (major). A crown hold that began before a question can answer it.** Place: 3.6 (`crown_hold` order), CH-14,
CH-15; brain `app/session.py` `crown_hold` (902-931). Spec `confirmation.physical`: the hold must be "started after the
question has finished". E1 shows the code ignores `started`. The design makes this reachable on purpose: during a
pairing window the owner is unlocked (FRESH), people are told to hold the crown for 3 s, and a question asked at that
moment takes the ring down (CH-14); the hold then falls into the unchanged pending-question branch, and when it ends
after the question was spoken it is a yes the holder never heard. A prompt-injected model can time a crown-or-phone
call to the moment someone is told to hold. Change: in `crown_hold`, a hold counts as an answer only when `started` is
at or after the moment the question finished speaking (keep that time); a hold that started while the set-up ring was
up is never an answer (the bridge records the ring's down time); add both as planted faults and tests. This is a brain
change in the SETUP lane's step that already edits `crown_hold`; the frozen driver passes no `started`, so the default
must keep today's result for a hold reported with no start time.

**DS04 (major). A clock pushed forward makes every phone lapse for good, and the owner must erase everything.** Place:
1.6, 2.6 (90 days), CH-08, CH-33. `NeverBack` keeps the highest wall time ever seen and lapses a phone when that minus
`last_used` passes 90 days; a lapsed phone's credential is cleared; a lapsed last phone leaves a factory reset as the
only way back. The robot sets its clock from the network (NTP is not authenticated), and a fresh real-time-clock battery
or a bad clock can jump too. One forward jump of more than 90 days, from any device on the home network, lapses every
phone within an hour (the hourly tick), and the high-water mark never comes back down, so fixing the clock does not
help: the robot is unusable until the owner erases all its data. Change: while running, let the lapse clock advance
only by the monotonic time that passed (CLOCK_BOOTTIME), taking the wall clock only at start; at start accept a wall
reading more than, say, 1 day ahead of the high-water mark only with an audit line and a notice, and never lapse ALL
phones from one jump without that notice; keep a lapsed credential's hash (refused, not cleared) so a mistaken lapse
can be undone by another phone's FRESH action. A test: set the fake wall clock 100 days ahead while running; no phone
lapses.

**DS05 (major). The cookie dies in the browser 90 days after pairing even when the phone is used every day.** Place:
2.6 "sent once as `__Host-risha=...; Max-Age=7776000`". A browser deletes a cookie when its Max-Age ends; renewing
`last_used` on the robot does not renew the browser's copy. An owner with one phone who uses the page daily loses it on
day 90, and with one phone the only way back is a factory reset (CH-32, CH-33). Spec `sessions`: it "lapses after 90
days WITHOUT USE". Change: send the Set-Cookie again with a fresh Max-Age whenever `last_used` is written (at most once
an hour), or give the cookie a long Max-Age (browsers cap at 400 days) and enforce the 90 days on the robot only. Add
`test_cookie_renewed_on_use` and the planted fault "cookie sent once".

**DS06 (major). A stranger can win the race for the code during the owner's pairing window and appear on the approval
card under a name they chose.** Place: 2.7 (approval card: "the waiting phone's chosen name and its network address"),
1.1 row 4. Anyone who sees the left eye (a guest in the room, or a house camera that looks at the desk) can type the
code before the intended phone and name their phone "Sam's phone". The approver sees the expected name and taps allow;
the intended phone is told "already used" but only on its own screen, possibly after the approval. Names may hold
invisible Unicode format characters (right-to-left override, zero-width), which 'no control characters' does not
exclude. Once paired, the stranger is a full owner (DS02). Change: (1) when the right code (already used) is typed
again during the same window by another attempt, the waiting approval is marked "two devices used this code" and cannot
be approved; keep the used code's hash until the window ends for this; (2) the approval card and the waiting phone both
show the same short random word pair or 4-digit tag made at code entry, and the card asks "Is the same tag on the new
phone in front of you?"; (3) refuse Unicode categories Cc, Cf, Co, Cs, Zl, Zp in names and refuse a name equal (after
case folding) to a paired phone's name.

**DS07 (minor). Request bodies: the 64 KiB limit and the JSON check need exact wording.** Place: 2.9 item 5; 3.1.
E2: a nested body under 64 KiB raises RecursionError (a handler catching ValueError answers 500, and an unhandled error
in the middleware may skip the refusal's audit line); starlette reads a chunked body of any size when there is no
Content-Length (a device on the network could fill memory on the Pi that also runs the brain); `bool("false")` is
True. Change: count bytes while receiving and stop at 65,536 whatever the headers say (refuse chunked bodies or cap
them); parse with a depth limit and catch RecursionError as a 400; check types exactly (`allow` must be JSON true or
false; ids, names and versions their exact types) in setupd AND in the bridge (`bad_args`); give `risha-setup.service`
a `MemoryMax=` so setupd can never take the brain's memory; planted faults for each.

**DS08 (minor). Any device on the home network can keep pairing from ever working.** Place: 2.7 (16 attempts, oldest
dropped; 10 starts a minute per robot; wrong codes per robot), 2.5 (`limit_concurrency=32`, long poll 25 s), 3.6
(a question takes the ring down). A device can: start attempts to push the owner's attempt out (the owner starts it,
then walks to the robot); use up the 10 starts a minute; send 5 wrong codes the moment a code is live, every time,
which ends the window for 15 minutes; hold 32 slow connections so the page answers 503. A prompt-injected model can end
any window by asking a question. The design calls the lockout "a nuisance the spec accepts"; repeated, it is a robot
nobody can pair (first boot or after a reset). Change: limits per peer address (at most 2 live attempts and 3 starts a
minute each; when full, refuse the newcomer instead of dropping the oldest); count `limit_concurrency` per peer and
keep a few slots for SESSION cookies; when a lockout starts, say so on the eyes and on every paired phone with the
guessing device's address; a question during a window waits, or is refused, rather than ending the window when the
question came from the model's own call (the owner's flow then stays whole). Record the residual risk.

**DS09 (minor). Restoring an old table version must pass today's save checks.** Place: 4.2 `POST
/api/connectors/restore` ("a restore is a new change"). An old version can lack later owner answers (`money_servers`,
`feeds: camera_or_recorder`, `camera_sources`) or predate the decision-14 snapshot check and the camera-word refusal of
`plain_sources`. Restored as is, it silently loosens the table, and for a server marked as a shop it breaks the money
lock sentence "the page offers no other choice". Change: a restore is built as a save: the same server-side checks,
the joint brain check, the money lock, the snapshot check; the page shows what becomes looser and asks for it
explicitly; test `test_restore_runs_every_save_check`.

**DS10 (minor). Writes that must go together are not ordered.** Place: 1.5, 2.4, 2.7, 4.2. Each file is atomic, but
a power cut can fall between two files: the table without its history entry (a change not listed, against
`connector_table.stored`); the table without its new house snapshot (the brain then resolves names against the old
snapshot, skipping decision 14's check); a paired phone without its audit line and without the notice to the other
phones ("every paired phone is told"). Change: name the order (history first, then the snapshot, then the table, then
`reload`; for pairing, derive the "new phone" notice from the phone store itself, since each entry has `paired_at` and
`paired_by`, so it cannot be lost; write the audit line before answering), give table and snapshot a shared generation
number and let the brain treat a mismatch as the stricter case; extend `test_crash_at_each_step_leaves_old_or_new` to
the pairs.

**DS11 (minor). Falling back to `phones.json.prev` can bring back a removed phone.** Place: 1.5, 2.4. After 'remove' or
'sign out every phone' the `.prev` file still holds the revoked credentials; if the main file later fails to load, the
fallback brings them back, against "at once when unpaired". Change: never restore a credential from `.prev` that a
later change revoked (keep a small append-only list of revoked credential hashes, checked on every lookup), or on
fallback keep the entries but clear every credential that is not in both files; test it.

**DS12 (minor). A lost answer at pairing leaves a phone entry with no phone.** Place: 2.5 `/api/pair/code` (first
phone) and `/api/pair/finish`. The store is written before the answer that carries the cookie; a Wi-Fi drop or a power
cut in between leaves an entry no browser holds. For the first phone this makes the robot leave `NO_PHONE` with no
usable phone: a factory reset. Change: a pending entry that becomes real only when the phone makes one follow-up
request with the new cookie within 60 s; a pending first-phone entry that never confirms is dropped and the robot stays
in `NO_PHONE` (nothing was ever paired, so no data is at risk).

**DS13 (minor). Programs on the robot itself can reach the page.** Place: 2.9 item 1 (127/8 and ::1 allowed), 4.3 item
10. A process on the robot can connect to the robot's own home-network address (a private address, allowed), including
an owner-added MCP server running as `mcp` (third-party code). It sees the unpaired view and can do every pairing
nuisance of DS08. Change: in product, refuse peers whose address is one of the robot's own addresses, and keep loopback
for tests only; add `IPAddressDeny=` for the robot's own addresses to `risha-mcp@.service` and to the brain's unit.

**DS14 (minor). The model can draw a look-alike fingerprint or ring on the right eye outside the window.** Place: 3.6,
CH-09; the fingerprint shares the right eye with the `show` tool, whose kinds include `code`, `timer` and `progress`
(rings) with 120 characters. A prompt-injected model can show "8 groups of 4" for an attacker's certificate when the
owner, facing a later warning (DS02), asks the robot to show its fingerprint. Change: the fingerprint is drawn only
inside the set-up frame the tool cannot draw; the guide says "a fingerprint without the set-up ring is not the robot's";
an eye-firmware note that the set-up ring looks unlike any timer or progress ring.

**DS15 (minor). The HTTP redirect can be stripped.** Place: 2.5 port-80 listener, CH-10 (no HSTS, rightly: a reset
changes the certificate). An owner who types `risha.local` usually starts on plain HTTP; an attacker on the network
answers that request with a plain-HTTP copy of the pairing page, which shows NO warning at all and collects the code.
Change: the guide and the eye-side instructions say "the address bar must show https, and you must see a warning the
first time"; the page offers 'add to home screen' with the https address; record the residual risk in 1.7.

**DS16 (minor; brain, MIND lane). The 30 s grant runs on the wall clock.** Place: 1.6 ("A clock set back must not
lengthen anything") against `policy.py` 1234, 1252, 1288, where a yes allows the same call until `clock() + 30`;
`app/stack.py` 96 makes that the wall clock. A clock set back by a day keeps one approved call open for a day. Change:
grants on the monotonic clock (Appendix B names only the unlock); report to the MIND lane.

**DS17 (minor). Another device can take the name `risha.local`.** Place: 2.13 `MdnsPort`, 2.9 Host check. A device that
claims the name first makes the robot's mDNS responder rename itself (for example `risha-2.local`), which the Host
check then refuses: the owner reaches only the impostor. Change: the robot never renames itself; a name conflict is an
audit line, a notice and a sign on the eyes; listed as needs the robot.

**DS18 (nit). Moving the unlock moves the pending question.** CH-04: any paired phone tapping Unlock becomes the holder
and then sees and answers the question the first phone was reading. Change: a holder change while a question is
pending ends that question as a no, with a notice.

**DS19 (nit).** `POST /api/phones/rename` is SESSION: any phone may rename another (useful to confuse a later
'remove'). Make renaming another phone FRESH.

**DS20 (nit).** The brain checks a file with `os.stat` and then opens it again by name (`policy.py` 808-829; the key
check of 4.3 item 1 the same). Open once with `O_NOFOLLOW`, then `fstat` the open file, and also refuse the file when
its folder is writable by the brain's uid or group. Say how files get group `risha` and the socket group `setup` (a
setgid folder; a non-root process cannot `chown` to another user, as 2.4 step 3 suggests).

**DS21 (nit).** 2.7: `lockout_left_s` is "written every 30 s and at stop"; a crash in the first 30 s of a lockout
forgets it. Write the wrong count before answering each wrong code and the lockout at once when it starts.

**DS22 (nit).** 2.5: say that a second `POST /api/pair/finish` with the same attempt cookie is refused (else a second
credential could be minted for one approval); test it.

**DS23 (nit).** 4.3 item 3: 'Erase everything' (FRESH) empties both audit logs, so someone holding a phone can erase
the record of their own pairing. Keep the pairing notices and the erase's own line, and tell every phone and the eyes.

**DS24 (nit).** 2.11 and 2.5: `pair` in the four facts and the attempt states (`enter_code`, `seconds_left`) tell a
guesser exactly when a code is live; answer a code sent with no live code exactly like a wrong one (still not counted),
so the timing is not given away.

### Verdict

**Ready after fixes.** The structure is sound: one route table walked by the tests, the request checks in one place,
the peer-checked socket, the question id, the monotonic windows, the code on the eye the model cannot reach. No
finding needs a spec change or a limit change, and nothing here touches motion or the safety controller. Before
building S1, the design text should take DS01 to DS06 (four of them change what S1 builds: DS03 in `crown_hold`,
DS04 the lapse clock, DS05 the cookie renewal, DS06 the approval card), with DS07 to DS17 as named tests and planted
faults. DS02 and DS15 leave a residual risk that only the owner's care can close; the design should say so in 1.7.

## Design check: spec

Written 2026-12-19 by an engineer of round 7 who did not write the design. Subject: `design/rev-c/round7/DESIGN-SETUP.md`
as it stood at 16:31 UTC, read in full, against the lead's decisions, the U1 and U2 maps, the spec's own leaves
(`design/spec.json`, sha256 starting 7c9fa276, read only: `brain.local_page`, `processes[7]`, `unix_users`,
`secrets_at_rest`, `privacy_notice`, `retention`, `modes`, `mode_notes`, `policy_defaults` with `house_controls`,
`confirmation` and `connector_table`, `guest_memory`, `skills`, `no_brick`, `offline`, `developer_tools`,
`owner_mode_body`) and the brain code it names (`policy.py` 560-1300, `app/session.py` 370-960, `house_rule.py`
400-800, `body/devices.py` 60-110, `tools/toolbox.py` 364-367, `app/stack.py` 92-99, `persona/evals/run.py`
250-295 and 530-550). No product file was changed; no paid call was made. Two small experiments were run with the real
brain package in a scratch folder outside the repository (outputs quoted below).

### Verdict: ready after fixes

The design keeps the spec's numbers exactly, changes no limit, speed, time budget or way the robot drives, edits no
frozen file and renames no tool or argument. Every one of the 105 requirement rows of U1 (TAB-05 to TAB-10 counted
one by one) is in the trace table: a script compared the two id lists and found none missing and none extra. Most
proofs are tests that would fail if the requirement broke. Three findings are major: one through the one loosening
of round 7 (decision 12), one an attack on the 90-day lapse, and one a gap in how named calls are matched. None
stops building S1; each needs its fix before the stage it belongs to is built.

### Answers to the questions of this check

- Looser than the spec, or than the brain today (round 6, H1 to H11)? Nothing in S1 or S3. In S2, only through
  decision 12 (DC01, DC04), and in the name matching of decision 14, which stays looser than the spec's words though
  stricter than today (DC03).
- Decision 11 fits. Its carrier: `house_controls.classes.security` (spec line 6484) "cameras and their power", with
  `confirmation.phone_only` (6508) "viewing or switching off a house camera, need the paired phone". The design makes a
  plug that feeds a camera phone-only for on and off, which is stricter than the spec (switching on is not named).
- Decision 12 fits only for names that truly show no camera. Its carrier, not quoted in the design:
  `classes.comfort` (6483) "media players" and `owner_rule` (6489) "Unlocked owner: comfort runs without a
  question". The limit is `phone_only` (6508): "viewing ... a house camera, need the paired phone", and
  `classed_by` (6486): "security words in the tool name or its arguments ... stay an extra refusal in front of the
  table". It is also the one exception to the lead's own rule "Nothing that needs the phone today may come to need
  less"; the design should say so in those words.
- Decision 14 fits. Its carrier: `house_controls.named_calls` (6498) "resolved against the house server's device list
  to the owner's table rows: exactly one comfort row makes it comfort; no match, several matches or any security row
  makes it security". The snapshot is a stand-in for that list; see DC03 and DC10.
- With the new keys absent and no set-up socket, the brain is as today except: the partial-apply fix and R01 (both
  named), the whole-file refusal of a wrongly typed table (named in 3.5 but missing from rule 2 of section 0), new keys
  in events and audit lines, and one new audit kind (`owner_table_absent`). All are stricter or additive (DC06).
- A spec change that the design needs and does not record: one (DC08).
- Two stages on one function: S1 and S2 both change `replace_owner_table`, in order, with no conflict. The MIND lane
  touches two things S1 and S2 lean on (DC13). With the MIND lane first on the brain's files, the order holds.

### Findings

**DC01 (major). Decision 12 lets the owner mark camera apps as plain.**
- Where: section 4.2.4, rows `plain_sources` and `plain_channels`, and "setupd's side" below the table.
- Evidence: the save refusal and the brain's ignore rule use only the camera words, the camera systems' names, and
  the address, path and media-source tests. Run on the real functions, these names pass all of them and are
  phone-only today (`source_kind` says "unreadable"): Ring, Blink, Hik-Connect, Arlo, Nest, Eufy Security, Wyze, Tapo,
  Doorbird, Ezviz, Lorex, Swann. Ring, Blink and Hik-Connect are in round 6's own test list of unlisted apps
  (`brain/tests/test_round6_housefix8.py`, `UNLISTED_APPS`). Once one is marked plain, anyone in the room during the
  owner's unlock can say "put the doorbell app on the TV" and see the camera without the paired phone. That breaks
  `phone_only`. The code says it itself (`house_rule.py` H10 comment): "A list of camera names can never be complete".
- Change: (1) setupd refuses, and the brain ignores, a plain mark for any name on a list of camera and doorbell apps
  and makers (at least the twelve above), and for any name with a word of `house_controls.security_words` or
  `security_phrases`. (2) The page asks, for every name the owner marks plain, "Can this app or input ever show a
  camera, a doorbell or a recorder?" Only a "no" saves it, and the page says plainly that the robot will then show it
  with no question. (3) The S2 tests and decision 12's adversarial review include these names. (4) The record states
  the leftover risk: an owner's wrong answer opens that one name on that one player.

**DC02 (major). A clock pushed forward lapses every phone, and only a factory reset brings them back.**
- Where: sections 1.6 and 2.6 (the 90 days), CH-08 and CH-33.
- Evidence: a model of the rule as written (the wall time is the larger of the clock and the highest value seen; a
  phone lapses when that time minus its last use is more than 90 days; a lapsed phone keeps its entry with its
  credential cleared) gives: "after a 91-day forward jump: {'p_aaaa': False, 'p_bbbb': False}"; "after the clock is
  corrected: high water stays 91 days ahead; phones with a credential: 0". One forged time answer on the home network
  (network time is unsigned) or one bad clock reading is enough. With no phone that can sign in, pairing needs a
  factory reset, which erases the memory book and the keys. The design guards against a clock set back, not one set
  forward.
- Change: while the robot runs, count toward the 90 days only the time the steady (monotonic) clock has passed. A
  forward jump of the wall clock beyond that is written to the audit log and not counted, and it does not raise the
  high-water mark. Time while switched off counts from the wall clock as now (the residual risk is written down).
  Add `test_forward_jump_does_not_lapse` and a planted fault "high water raised by a jump".

**DC03 (major, to confirm on a real house server). The snapshot matches names only, but the house server also
matches aliases and spellings.**
- Where: section 2.3 (the format of `house_devices.json`), section 4.2.4 (row `house_devices.json`), and the save
  check under the table.
- Evidence: the snapshot keeps `entity_id`, `name` and `area`. The brain matches a name by `strip().lower()`
  equality (`house_rule.row_names`). The save check uses trimming and case folding. The house system's assistant also
  matches an entity's aliases, and it normalises names more loosely than exact equality. This is from memory and has
  not been checked here; the HOUSE-SERVER lane's trial can check it. If so, take a comfort lamp "Porch light" and a
  camera plug with the alias "Porch light", or named "Porch-Light". The brain sees one comfort row, but the house
  system can reach both. That breaks `named_calls` ("several matches ... makes it security") and `phone_only`
  (switching off a camera). Today's brain has the same gap; decision 14 narrows it but does not close it. Also, a
  device added after the last refresh is missing from the snapshot.
- Change: keep every alias in the snapshot. Match snapshot names, aliases and areas in a squeezed form (NFKC, case
  folded, spaces, hyphens, underscores and punctuation removed); a looser match here gives a stricter result. Use the
  same form in setupd's save check. Re-read the snapshot at every `reload` and show its age on the page. Ask the
  HOUSE-SERVER trial to confirm how the server matches names and aliases, and feed the answer back as a stricter
  fix.

**DC04 (minor). The design does not say where the owner-only plain-name rule sits, and the obvious place would reach
guests.**
- Where: section 4.2.4, row `plain_sources`.
- Evidence: `house_class` takes no role. A guest is allowed every call it returns as comfort when the guest switch is
  on (`policy.py` 1221-1227). Experiment: "'HDMI 1' guest house_class=comfort decide=allow"; "'Kodi' guest
  house_class=unclassed decide=deny". So a builder who makes a marked name readable inside `read_call` or
  `house_class` gives it to guests.
- Change: say that the rule sits in the owner branch of `_decide_outside`, after `house_class`. It applies only when
  that one value is the only reason the call is unreadable, after the security-word refusal, for every value of a
  doubled `source` key (R02's reading), and only when the call names exactly that one player (no area, no second
  player). Tests: a guest with the switch ON, a doubled key with an unmarked second value, two players, an area call.

**DC05 (minor). The fresh-unlock test checks itself.**
- Where: section 2.8 ("Each of these routes declares FRESH in ROUTES; the test walks them") and UNL-02 in the trace
  table.
- Evidence: the test walks the routes that say FRESH. A route for the API key or SSH that wrongly says SESSION is never
  walked, so the test passes while `local_page.unlock` (6548) is broken. No planted fault covers this.
- Change: write the spec's list by hand in the test, as a table from each action to its path, and compare it with
  `ROUTES`. Add a rule that every POST route is FRESH except a short named list (pair, unlock, lock, question answer,
  phone approval, notices). Add the planted fault "a FRESH route declared SESSION".

**DC06 (minor). "Absent means today" has more exceptions than it lists, and the strict loader could refuse the
evaluation tables.**
- Where: section 0, rule 2, and section 3.5 step 3.
- Evidence: section 3.5 refuses a whole file for a value other than allow, confirm or never, a house row that is not
  a dict, a switch that is not true or false, or a name that is not a string. Today these are dropped one by one. The
  frozen evaluation table has the top-level keys `about`, `house`, `house_about` and `servers` (read in this check). A
  loader that also refused unknown keys would refuse it, and the frozen driver would stop with "evaluation owner table
  refused". The r11 table cannot be read by this lane.
- Change: list every exception in rule 2. Say that unknown top-level keys and unknown row keys are ignored. Ask the
  EXAMINER lane to confirm, before the "after" half, that its frozen table loads through the new loader on the final
  commit.

**DC07 (minor). The new owner files are not given the table's ownership check.**
- Where: section 2.3 (`house_devices.json`, `owner_settings.json`, `skills_approved.json`, `servers.json`) and
  section 4.3.
- Evidence: `table_file_ok` (`policy.py` 804) guards only `connectors.json`. The spec gives `setup` alone the right to
  write the owner's policy files (`unix_users`, 6259). As written, a snapshot the brain refuses or cannot read means
  "today", which is looser than having one.
- Change: the brain checks every file in the policy folder with `table_file_ok`. A snapshot that exists but is refused
  makes every named or area call security; a refused settings, skills or servers file keeps the defaults (already
  stricter). Add one test for each file.

**DC08 (minor). A spec conflict not recorded.**
- Where: CH-18; SPEC-PROPOSALS.md.
- Evidence: `connector_table.stored` (6513) says the table is "readable, not writable, by risha (mindd and the MCP
  servers it starts)". `unix_users` (6259) says owner-added local MCP servers "run as `mcp` without access to either",
  and `local_servers` (6527) says the same. The design follows `unix_users` (mode 0640), which is the right choice, but
  does not record the clash. Two smaller points: SP-SETUP-10 should also change `pairing`'s "each named and removable on
  the page" (CH-32 makes the last phone not removable), and "every change keeps the previous version" (6513) is not
  fully met by keeping only the 50 newest versions (the files are small; keep them all, or record the cut).
- Change: add an SP entry for `stored` against `unix_users`; widen SP-SETUP-10; keep every version or record the
  cut.

**DC09 (minor). Decision 6 says one key path; the design keeps two.**
- Where: section 4.3 item 1 and CH-19.
- Evidence: without the link, the brain still reads `/etc/risha/anthropic.key` (`app_defaults.json` line 69). That is
  on the system partition, and `secrets_at_rest.where` (6557) says "the system partitions hold no secrets". The test
  the design keeps green (`test_app_session.py` 291) sets `RISHA_API_KEY_FILE`, so a new default path does not affect
  it.
- Change: make `/var/lib/risha/keys/anthropic.key` the only default path. Keep only the owner check tied to the link,
  if it must be.

**DC10 (minor). Area calls under decision 14 are not spelled out.**
- Where: section 4.2.4, row `house_devices.json`.
- Evidence: "a name or an area ... that matches more than one device of the snapshot ... is security". An area nearly
  always holds several devices, so with a snapshot every area call becomes security, including "the lights in the
  kitchen" for a guest. That fits the spec's words; today's W02 rule allows it. The design neither says this nor
  tests it.
- Change: say it and test it, or carry W02 over to the snapshot (comfort only when every snapshot device of that area
  within the domain filter has a comfort row). Record which was chosen.

**DC11 (minor). The ring is not raised again after a question in the no-phone state.**
- Where: sections 2.7 and 3.2, and CH-14.
- Evidence: a question takes the ring down (`ring_down` why `question`). setupd raises it again only on connect. On a
  robot with no phone yet, the first pairing then needs a restart. While the ring is up with no phone, the `show` tool
  is refused for as long as that lasts (days, if the owner waits).
- Change: setupd raises the ring again on `question_ended` while its state is still NO_PHONE or WINDOW. Add a test.
  Say on the page that eye timers are paused until the first phone is paired.

**DC12 (nit). The answer "other" turns off R01.**
- Where: section 4.2.4, row `feeds` "other".
- Evidence: R01 applies only to an unanswered row. A plug named "Cctvpower" answered "other" goes back to round 6's
  rules. That is allowed by decision 11, but it is looser than the same plug left unanswered.
- Change: keep R01 for "other" too. Only "a lamp or comfort device", given with a fresh unlock, should lift it.

**DC13 (minor). Links to the MIND lane's work that the design does not name.**
- Where: section 3.7.
- Evidence: decision 19 (a background task is cancelled when the unlock ends) must also fire when the bridge calls
  `Policy.lock()` (page Lock, the steady-clock deadline), not only when the time runs out. Decision 17 changes
  `app/house_line.py`, whose `_security_hint` is what `_row_words_ok` (`policy.py` 1116-1128) uses, and decisions 11
  and 12 change that function next.
- Change: list both in 3.7. Add a test: page Lock while a background task runs; the task is cancelled and nothing of
  it is spoken.

**DC14 (nit). The touch meaning while the set-up ring is up is not stated.**
- Where: CH-15.
- Evidence: `confirmation.physical` (6503): "outside the confirm ring a touch keeps its wake and interrupt meaning".
  The design says what a 3 s hold does with the set-up ring up, but not whether the touch also wakes or interrupts.
- Change: keep wake and interrupt as the spec says, or record a spec proposal.

**DC15 (nit). The link's names differ from U2's shapes, which decision 2 names.**
- Where: section 3.3.
- Evidence: `asked` carries `question_id` and `left_s` where U2 has `question` and `expires`; `audit_read` is U2's
  `audit`.
- Change: use U2's names, or record why not.

**DC16 (nit). Two spec sentences that the trace table misses.**
- Where: section 5 and section 6 (texts).
- Evidence: `unix_users` (6259): "docs/RUN_ON_ROBOT names the rules and directory owners (not yet written)".
  `keep_off_the_robot` (6562): "Tokens for outside services are the narrowest the service offers". No row and no
  page text carries either.
- Change: add rows. RUN_ON_ROBOT.md (this lane's file) names the polkit rules and folder owners of `brain/deploy/`. The
  token steps of the house server and the MCP servers show the second sentence word for word.

### What this check did not do

It ran no test suite: there is no code yet. It did not check the security of the transport or the request checks in
depth (other design checks cover those). It did not open the unseen sets, so whether the r11 table loads under the
new loader is left to the EXAMINER lane (DC06). DC03 rests on how the house server matches names, which was not tried
here.

## Review of stage S1, part A

Written 2026-12-22 by an independent security reviewer who took no part in the design or the build. Reviewed: the
built package `brain/risha_setup` (every file), the design `DESIGN-SETUP.md` (sections 0 to 4.1), the record
`ROUND-7-SETUP.md`, and, after the attacks were run, the builder's tests in `brain/tests/setup`. Everything ran on a
private copy of the working tree's `robot/brain` (with `design/spec.json`, and later `persona/` without the unseen sets
and `protocol/` for the whole brain suite), never on the repository. No file in the repository was changed except this
section. No paid run. No fix was made.

### How the review was done

- An attack list of 85 attacks was written from the threat model and the reviewer's own head BEFORE the builder's tests
  were read (sha256 `ba636131d118b91b04f0d5c8713872ba5d6697bae91749ef6de344962ebad286`, 2026-12-22 01:39 UTC).
- The real program (`python3 -m risha_setup --fake`) was started on loopback ports (HTTPS 18443, plain HTTP 18080) and
  attacked with the reviewer's own client scripts over real TLS; the state-machine attacks (fake clock: 121 s, 15
  minutes, 90 days, clock set back) ran against the real `SetupCore` and the real request checks through the
  reviewer's own in-process driver (not the builder's), with the shipped `FakeMind` on a real Unix socket; the link
  client was attacked with the reviewer's own hostile stand-in for the brain; one browser check used the installed
  Chromium through Playwright.
- Then 20 faults were planted by the reviewer, each alone in its own copy, and the whole `tests/setup` suite was run
  against each.
- Scripts and outputs are kept outside the repository (the reviewer's scratch folder `setupreview1/exp`).

### Results in one table

| What | Result |
|---|---|
| Attacks run | 85 planned, 109 checks run (some attacks have several checks) |
| Checks that held | 82 (3 of them re-run after a fault in the reviewer's own script: A06, A61, A73) |
| Checks that broke something | 27: 25 grouped below into 12 findings (1 major, 7 minor, 4 nits); 1 is the residual the design already names in 1.7 (A32b: a clock that is days ahead when setupd STARTS lapses phones); 1 was a fault of the reviewer's own driver (A50b, two Content-Length headers; re-run correctly as A50c: held) |
| Own planted faults | 20 planted; 11 caught by a test of behaviour; 9 not caught (2 of these were "caught" only by the builder's bookkeeping test that checks its own plant texts still apply, which is not a catch) |
| New tests on the copy | 208 passed, 0 failed (151 s) |
| Whole brain suite on the copy | 2603 passed, 1 failed in 872 s; the one failure (`test_fix_leftovers.py::test_c_virtual_controller_uses_the_firmware_sit_margin`) reads a firmware header that the copy did not hold; with that header copied it passes alone. So 2604 of 2604, as the builder reported; no speed test missed |
| Browser (Chromium) | a page of another origin on the same site (which DOES get the SameSite cookie) could not read the session, and its form and fetch posts were refused at the Origin check; the unlock stayed |

### What held up under attack

Pairing: 5 wrong codes lock pairing for 900 s, also with the codes spread over 5 phones and 5 addresses; the lockout and
the wrong count survive a restart (4 wrong, restart, 1 wrong locks); the count is on disk before the answer; Arabic-Indic,
full-width and padded digits never match and are counted; the code is single use, dead at 121 s, killed by a question;
2.9 s shows no code and 3.0 s does; two devices racing the right code: exactly one gets a credential; a second device
with the used code blocks the approval (later phone) or drops the pending first phone; a pending first phone is dropped
after 60 s and by a restart; attempt cookies die at a restart; finish before approval, a second finish, a wrong tag,
another attempt's id and an approval by a phone that did not open the window are all refused; per-address and robot-wide
start limits refuse the newcomer; the attempt state, the four facts and the unpaired page are identical with no window,
a window, a live code and a lockout, and the no-code answer is byte-identical to the wrong-code answer.

Sessions and unlock: a planted cookie value is never adopted; a removed phone and the other phones after 'sign out every
phone' get 401 at once and the tapping phone's old cookie dies; 89 days of use keep a phone, 90 days unused lapse it; a
wall clock pushed 200 days forward lapses nothing and a set-back keeps nothing alive; no credential or token is stored in
clear (only SHA-256), and the stored hash is not a login; `.prev` never brings back a removed phone while `revoked.json`
exists; odd, long and duplicate cookies never give a 5xx; another phone's token, an empty token and an upper-case token are
refused; every FRESH route is refused without an unlock, with another phone's unlock and at 301 s; renaming another phone
at 301 s is refused; a phone that does not hold the unlock can neither read nor answer the question; the unlock ends at
1800 s whatever the wall clock; presence holds that started before the frame, of 2.9 s or after 60 s do nothing; the last
phone cannot be removed.

Request checks: all 9 cookie-level POST routes refuse each of 11 broken requests (no cookie, no token, no Origin, Origin
`null`, `http://`, a look-alike host, a foreign Host, text, form and missing content types, Sec-Fetch-Site cross-site);
PUT, DELETE, PATCH, OPTIONS, TRACE, CONNECT, PROPFIND and lower-case methods are 405 with no CORS header; method override
headers and `_method` are ignored; non-JSON, arrays, scalars, nesting 9 and 30,000, NaN, lone surrogates, a BOM,
duplicate keys and Latin-1 bodies are 400 or 413, never 5xx; a chunked body of 80,000 bytes over the wire and a
Content-Length of 99,999,999 are refused 413; DNS rebinding (a valid cookie with Host `attacker.example`) is 421; 23 peer
addresses (public IPv4 and IPv6, carrier NAT, IPv4-mapped, NAT64, 6to4, multicast, broadcast, unspecified, loopback, the
robot's own address) are refused in the product configuration and private ones allowed; X-Forwarded-For and Forwarded
are ignored; security headers are on 200, 404, 405, 413 and 421 answers and HSTS never; no path outside the fixed static
list is served; TLS 1.1 and plain HTTP on the TLS port fail; the port-80 listener reflects neither a foreign Host nor the
path and sets no cookie.

Audit, store, link, clock: every attempt and refusal has a line with the peer address; JSON injection through a phone
name or a path leaves one valid JSON object per line; file modes are as in design 2.3; a symbolic link at `phones.json`
is not written through (the store is refused); a link planted at the temp file name is not written through; a 0777
`setup/` folder is put back to 0700; a store with both copies bad is DAMAGED and pairing refused; wrong shapes in the
store are DAMAGED, not a crash; wrong reply shapes, a 5 MB line and an endless line from the brain neither crash setupd
nor grow its memory past 10 MB; a name with markup from the brain is escaped on the page; a lockout and a window are not
shortened by moving the wall clock.

### Findings

**S1A-01 (major). An unpaired device erases the record of pairing attempts in seconds.**
- Spec: `brain.local_page.attempts_logged`: "Pairing attempts and failures are written to the audit log and shown on the
  page" (also design 2.12, 1.1 "every attempt is audited and shown").
- What happens: every refused request writes a `request_refused` line, with no limit. The audit file is rotated at
  1,000,000 bytes with 3 old copies kept (the brain's `AuditLog`, `policy.py` 146), and `GET /api/activity` shows only
  the newest 200 lines with no way to page back.
- Shown (`att_auditflush2.py`, live server, one connection, no cookie, `GET /x...` with Host `risha.local`): after 5
  pairing attempts with wrong codes, 200 refused requests (0.34 s) took every one of them off the owner's activity page,
  and 15,000 refused requests (6.3 s) removed them from `audit.jsonl` and all 3 kept copies. A longer run
  (`att_auditflush.py`, 3 connections, 240 s, 768,199 requests) did the same with 4 `pair_code_wrong` lines. So a device
  that guesses codes, or that relayed a pairing, can wipe the evidence the spec promises the owner. (The lockout notice
  in `notices.jsonl` and the phone list survive; the audit lines do not.)
- Fix: do not write one line per refused request; count refusals per peer and write at most one summary line per peer
  per minute (a count and the first check). Keep pairing kinds (`pair_*`, `peer_limit`, `presence_*`, `phone_*`,
  `unlock*`) where refusals cannot push them out (their own file, or a rotation that never drops them within the
  retention days). Let `/api/activity` filter by kind and page back. Add a test: flood 50,000 refused requests, then
  every pairing line is still in the files and on the page.

**S1A-02 (minor). A Host header with a non-ASCII digit crashes the request: HTTP 500, no audit line, no security
headers.**
- Design 2.9: every refusal writes its audit line before answering, inside try/finally so an error cannot skip it.
- What happens: `checks.norm_host` tests the port with `str.isdigit()`, which is True for "²" (U+00B2, a valid Latin-1
  header byte), then `int("²")` raises ValueError outside the refusal path.
- Shown (`att_live_wire.py`, over the wire): `Host: risha.local:\xb2` gives `HTTP/1.1 500 Internal Server Error` on the
  HTTPS port (A51d) and on the port-80 redirect listener (A56b); no `request_refused` line is written (`att_cl.py`: 0
  lines added), the 500 carries none of the security headers, and the server log gets a traceback that quotes the header
  value. The same `isdigit` test guards `Content-Length` (in-process it raises the same error; h11 refuses it on the
  wire).
- Fix: accept only `[0-9]{1,5}` (`re.fullmatch`, or `isascii() and isdigit()`) in `norm_host` and for Content-Length;
  wrap the middleware so any unexpected exception becomes a 400 with its `request_refused` line and the headers; same in
  `redirect_app`. Test with "²", "١", "٣" and "+1".

**S1A-03 (minor). A presence action survives a change of holder and is not re-checked at the hold.**
- Design 2.5 and 2.8: PRESENCE is "FRESH, and then a crown hold".
- Shown (`att_sessions.py` A43b): phone A unlocks and asks 'sign out every phone' (frame up); phone B unlocks (the holder
  moves to B, so A is no longer FRESH); a crown hold then runs A's action: B, the current holder, is signed out (its
  session 401) and only A is left. `SetupCore.unlock` does not drop a waiting presence action of the previous holder, and
  `_run_presence` never checks `fresh(p["phone"])`.
- Why it matters: an owner who sees an unexpected "sign out every phone" frame and takes the unlock from their own phone
  has not cancelled it; any later hold (for example the "hold the crown 3 s to see the fingerprint" that the guide gives
  for a certificate warning) runs it for the other phone. It still needs a hold at the robot.
- Fix: in `unlock()`, drop the presence action when the holder changes (audit `presence_dropped`, why
  `holder_change`); in `_run_presence`, run only when `fresh(p["phone"])`. Add both to the tests.

**S1A-04 (minor). Any paired phone ends the holder's unlock, and the audit line names the holder as the one who did.**
- Shown (A47): with phone A unlocked, phone B's `POST /api/lock` (SESSION) ends A's unlock (200); the audit line is
  `lock` with `phone` = A and nothing saying B did it (`clear_unlock` records only the holder).
- Fix: either refuse `/api/lock` from a phone that is not the holder (409), or keep it and add `by` to the line and a
  notice to the holder. Write the choice in design 2.5.

**S1A-05 (minor). A new phone can take exactly the look of a paired phone's name.**
- Design 1.1 and 2.7 (DS06): names "with invisible or format characters, or equal to a paired phone's name, are
  refused".
- Shown (A23b, A23c): with "Owner" paired, "Owner " (trailing space), " Owner", "Owner" + no-break space and "Owner" +
  U+3164 (Hangul filler, category Lo, invisible) are all accepted; a name made only of U+3164 or of one combining mark is
  accepted. The comparison is NFC plus case folding without trimming.
- Fix: trim and collapse every space separator (Zs) before storing and comparing; compare on NFKC plus case folding;
  refuse Unicode default-ignorable code points (U+3164, U+115F, U+1160, U+FFA0 and the rest of that property) and a name
  that starts with a combining mark.

**S1A-06 (minor). The time of the answer tells whether a code is live.**
- Design 2.7, 2.11 (DS24): the answers "do not tell when a code is live".
- Shown (`att_timing.py`, live, loopback): no-code answers took 0.25 / 0.73 / 5.11 ms (min / median / max, 160
  answers); wrong-code answers 1.59 / 1.88 / 3.11 ms (4 answers); only 0.6 % of no-code answers were as slow as the
  fastest wrong one. The wrong-code path writes and fsyncs `pairing.json`; the no-code path does not. On the robot's SD
  card the gap will be larger.
- Weight: a probe that lands on a live code costs a counted wrong code, and guessing outside a live code is free anyway,
  so the gain to a guesser is small; but the design's sentence is not true.
- Fix: either give both paths the same floor (answer `/api/pair/code` no sooner than a fixed 50 ms after it arrived), or
  write the residual into design 1.7 and correct DS24's wording.

**S1A-07 (minor). "No phone was ever paired" is read from files being absent.**
- Spec `secrets_at_rest`: "A thief cannot pair a phone without a factory reset"; design 1.5 (CH-07, DS11).
- Shown (A75b): with phones paired, `phones.json` and `.prev` both missing at start gives state `NO_PHONE` (anyone at
  the robot pairs, data kept); (A75) a valid but empty store does the same; (A34b) `phones.json` bad and `revoked.json`
  missing: `.prev` is used and a removed phone's cookie works again (200), because a missing revoked list is read as
  "never revoked", not as "lost". Only the setup user, root, or a damaged disk can cause these, so the weight is minor.
- Fix: write a marker at the first pairing (for example a `setup/paired_once` file, written before `pair_ok`, removed
  only by a factory reset); with the marker present, an absent or empty phone store is DAMAGED, and an absent
  `revoked.json` is treated as lost (DAMAGED when `.prev` would be used).

**S1A-08 (minor). setupd acts on link events without checking their values.**
- Shown (A12, A81b; a hostile or faulty brain): a `crown` event with `held_s` NaN or +infinity, or `started` NaN, shows a
  new code (`on_crown` returns `code`: NaN fails every `<` test); a bare `{"ev": "asked"}` sets a pending question (the
  ring stays down, presence refused).
- Fix: `crown_event_ok` must require finite numbers (`math.isfinite`), `held_s` within 0 to 600 and `started` within the
  last 10 minutes of `mono()`; check every event's keys and types against `linkproto.EVENTS` before acting (the brain's
  side is held to the same shapes).

**S1A-09 (nit). Two approved later phones with 3 paired: the second confirm is an unhandled error.**
- Shown (A13): never a fifth phone, but `PhoneStore.confirm_pending` raises `ValueError("full")` out of the request (a
  500), and the pending entry is dropped with no audit line. Fix: refuse `/api/pair/finish` when phones plus pending
  reach 4, and audit the drop.

**S1A-10 (nit). No guard against a second setupd on the same data root.**
- Shown (A69): a second `SetupCore` on the same data root starts without complaint, deletes the first one's temp files
  at start, and its later write of its (old) phone store undid a pairing (2 phones on disk became 1). Fix: take an
  exclusive `flock` on `setup/lock` at start and refuse to start without it.

**S1A-11 (nit). Appends follow symbolic links; a world-writable store is accepted.**
- Shown (A70b, A70c, A72): a symbolic link at `setup/notices.jsonl` or `setup/audit.jsonl` is written through (lines
  appended to the link's target); `phones.json` left 0666 is used as it is. Only the setup user or root can plant these
  in a 0700 folder. Fix: open appends with `O_NOFOLLOW`; at start `fstat` every file of `setup/` and refuse (DAMAGED) or
  fix one that is not a regular file owned by setupd with mode 0600.

**S1A-12 (nit). Small differences from the design.**
- HEAD on a static file is 405 (design 2.9: GET and HEAD for static) (A49b).
- Origin `https://x@risha.local` and `https://risha.local..` are accepted (all trailing dots are stripped from the
  Origin, one from the Host) (A52b); Host `[192.168.1.50]` is accepted.
- A brain that answers hello and subscribe and then nothing stays "up" (`mind_up` True), so the page does not say "the
  brain is not running" (A79).
- setupd does not check who serves the socket it connects to (no SO_PEERCRED on its side); it rests on `/run/risha`
  being risha:setup 0750 (A83).
- `clock.json` with `"counted": Infinity` is accepted and lapses every phone at start (A85; only the setup user writes
  it).
- `python3 -m risha_setup --fake` turns on `allow_loopback` from the command line; design 2.9 says it is set "only in
  code, never from the environment or a file". The unit file must never pass `--fake`; a static test of `brain/deploy`
  should say so.

### Own planted faults: what the tests did not catch

20 plants, each alone in its own copy, whole `tests/setup` suite run against each. Caught by a test of behaviour (11):
Origin scheme not checked; the code kept alive after a right code; the lockout not restored at start; carrier-NAT
100.64/10 accepted; `Path=/` dropped from the cookie; the credential stored in place of its hash; files written in place
(no temp, no rename); no `pair_code_wrong` line; Sec-Fetch-Site not checked; the Host port not checked; lapse after 900
days.

Not caught (9):

| Plant | Why it matters | Test to add |
|---|---|---|
| Session token compared on its first 8 characters only | the anti-forgery token falls to 32 bits | send the right token with its last character changed: 403 |
| Credential lookup with `==` in place of `compare_digest` | timing leak on the credential compare | spy on `hmac.compare_digest` in `PhoneStore.lookup`, as is done for the code |
| Revoked list not consulted at lookup | every current path also clears the hash, so this check is a second wall nobody tests | put a live entry's hash on the revoked list: 401 |
| Pending entry's 60 s not checked at confirm | the 1 s tick covers it today | confirm at 60.5 s with no tick in between: 401 |
| No `request_refused` line for an unknown path | the audit of refusals (2.9) is tested on other checks only | GET of an unknown path writes one line |
| No folder fsync after the rename | a power cut can lose the rename | a fault point on `dir_fsync` must be reached |
| Body nesting limit 64 in place of 8 | design 2.9 says deeper than 8 is refused | nesting 9: 400 (the test only tries 30,000) |
| An attempt's 600 s end not checked at lookup | the tick covers it today | use an attempt cookie at 600.5 s with no tick: 401 |
| Temp file opened without `O_EXCL` | a link planted at the temp name would be written through | plant a link at `.phones.json.tmp<pid>`: the target is untouched |

### Verdict: ready after fixes

The core holds against every direct attempt to pair, unlock or act without the owner: no attack paired a phone, read a
credential, passed a request check from another origin or host, or got around the lockout, the 5-minute rule or the
single-use code. One major finding is open: an unpaired device can wipe the pairing record that the spec says the owner
is shown (S1A-01). Fix S1A-01 to S1A-03 and add the tests for the 9 uncaught plants before part B builds on this; the
other minors and nits can ride with part B.

### What this review did not do

It did not test the brain's side of the link (part B does not exist yet), SO_PEERCRED across two real users, real file
owners (everything ran as one user), the robot's real network, mDNS, eye boards or real phone browsers. It did not run
the tests with the locked library versions. It made no paid run and changed no code.

## Re-check 1 of stage S1, part A

Written 2026-12-22 by a security re-checker who took no part in the design, the build, the review or the fix. Checked:
fix round 1 of the set-up program's core (`brain/risha_setup`, `brain/tests/setup/test_setup_review1.py`) against the
findings S1A-01 to S1A-12 above. Everything ran on a private copy of the working tree (without the unseen sets), with
its own data folder; the reviewed files were the same at the end as at the start (43 sha256 sums). No fix was made, no
paid run. This section is the only change in the repository.

### Verdict: ready after fixes

Ten of the twelve findings are closed as they were stated. **S1A-01, the major one, is closed in the files but not on
the owner's page**: a device that is not paired can still push the pairing record off the page, now with pairing
requests in place of junk requests. S1A-05 (look-alike names) is closed for the listed names only. Nobody paired,
unlocked or acted without the owner in any attack. New findings: 1 major, 5 minor, 5 nits.

### Is each finding closed?

"Finder" is the first reviewer's own script, run again on the fixed code. The variations are the re-checker's.

| Finding | Finder's attack now | Variations | Closed? |
|---|---|---|---|
| S1A-01 record erased or hidden | 15,000 refused requests over TLS in 5.0 s: all 6 lines of an attack (5 wrong codes, 1 lockout) still on the page and in the files | a flood of pairing requests in place of junk (live, 1 and 16 addresses); hiding one line in a summary; filling the file to its cap | Files yes, **page no** (S1A-R101); see also S1A-R102, R103 |
| S1A-02 odd digit in Host | 421 on HTTPS, 308 on port 80, no traceback | 22 odd Hosts, 300,000 random Host strings (0 exceptions), 17 Origins | Yes |
| S1A-03 presence outlives the holder | refused, the holder stays signed in | A asks, B unlocks, A unlocks again; asked at 290 s and held at 305 s; asked, locked, unlocked again: nobody is signed out. The honest case still works | Yes |
| S1A-04 any phone ends the unlock | 409, unlock kept | with a presence action waiting: 409, action and unlock kept | Yes |
| S1A-05 look-alike names | the finder's names are all refused | 19 names | Listed names yes; the same look is still possible (S1A-R105) |
| S1A-06 answer time | wrong code 251.9 to 253.1 ms, no live code about 251.9 ms | the wait of a second connection; the stall question | The answer yes; a weaker hint is left (S1A-R107) |
| S1A-07 "never paired" from missing files | DAMAGED in all three cases | 7 states of lost or bad files (a dangling link as marker among them), a full card while the marker is written (healed at the next start) | Yes |
| S1A-08 link events unchecked | ignored | 19 hostile events, none acted on; a bad `status` answer | Events yes; the status answer has the same gap (S1A-R106) |
| S1A-09 fifth phone | never a fifth, no error | with 4 paired: window and start both 409 | Yes |
| S1A-10 second setupd | `AlreadyRunning` | second real process (exit 1), files and temp files untouched, a link at `lock` | Yes |
| S1A-11 links, wrong modes | nothing written through a link; 0666 put back to 0600 | links, a folder and FIFOs in place of the files | Yes (S1A-R110: a FIFO hangs the start) |
| S1A-12 small differences | all fixed | HEAD on 8 paths, 17 Origins | Yes |

Four finder checks still print BROKEN or stop, and none is a gap: A50b (a fault of that script, held when run
correctly as A50c), A51 (its only odd case left is blanks around the Host value, which HTTP allows), A32b (the residual
that design 1.7 names), A69 (the script stops at `AlreadyRunning`, which is the fix).

### The questions the lead asked

- **Can a flood still push pairing attempts off the page?** Yes, in 9 s from 16 addresses (S1A-R101).
- **Can a flood fill the disk?** No. An unpaired device writes about 13 KB a minute at most, and past 4 MB only
  summaries. All of the pairing record is bounded at 64 MB.
- **Can a meaningful refusal be hidden in a summary?** Yes: the "second device used the code" line (S1A-R102).
- **Can the 250 ms wait stall the program?** It does not stop the program or the owner's page (60 of 60 requests
  answered, 8.6 ms). It does let 24 slow requests keep new visitors out (S1A-R108). A cheaper stall, older than the
  fix, does lock the owner out (S1A-R109).
- **Is the changed builder test weaker?** No. It still accounts for all 152 refusals, as full lines plus counts.
  Dropping the counts made a test fail (plant 01c).

### Findings

**S1A-R101 (major). An unpaired device still pushes the pairing record off the owner's page, in seconds.**
- Spec `brain.local_page.attempts_logged`: attempts and failures are "written to the audit log and shown on the page".
- The page shows the newest 50 pairing lines and has no button for older ones. Pairing starts and codes sent with no
  live code write pairing lines too, so an attacker fills the 50 places with those.
- Shown live over TLS (`live_push.py`): after 5 wrong codes and the lockout, one address removed all 6 lines from the
  page in 341 s with 428 requests; 16 addresses (one device can hold that many) did it in 9 s with 96 requests. In the
  fake-clock run they also left the 200 lines of `/api/activity`: after 24 minutes from one address, 3 from 16.
- What limits it: the lines stay in the file, `?kind=pair_code_wrong` still finds them, and the lockout notice with
  the address stays until it is read. The design's sentence "no number of other lines hides a pairing line" is true
  only of lines from the other file.
- Fix: give the lines that matter (`pair_code_wrong`, `pair_lockout`, `pair_two_devices`, `pair_ok`, `pair_approved`,
  phone and unlock lines) their own places, apart from the kinds an unpaired device can repeat (`ATTEMPT_KINDS`), in
  the answer and on the page; add an "older" button. Test: the lockout lines, then 30 minutes of starts and codes
  from 16 addresses; the lines must still be on the page.

**S1A-R102 (minor). The line that says a second device used the code can be hidden in a summary.**
- Shown (`sim_audit.py`, TWO): 16 addresses send one junk request each, then a 17th device sends the used code. The
  record holds only `audit_summary ... pair_two_devices, peer "others", count 1`: no address, no attempt. The approval
  is still blocked and the owner's card still says two devices.
- Within one address, 3 junk requests are enough to lose the path of a fourth, meaningful refusal (its check is still
  counted by name). Counts also wait in memory for up to 60 s, so a power cut loses them.
- Fix: always write the first `pair_two_devices` of each attempt in full, outside the 16-address limit, and do not let
  `request_refused` use up places of the pairing kinds.

**S1A-R103 (minor). The 4 MB cap can be reached on purpose, and then lasts.**
- Shown: 16 addresses reach 4 MB in 308 minutes (13 KB a minute). From then on a new device's `pair_start` leaves only
  `peer "capped", count 1`, with no address. Wrong codes against a live code are still written in full.
- The cap does not end by itself: the old lines are removed only when setupd starts. After 40 simulated days of
  running, all 30,304 lines older than the 30 kept days were still there. Design 2.12 says "tidy at start and daily".
  The missing daily tidy is older than the fix.
- Fix: tidy daily from the tick; past the cap keep one full line per address and hour, or cap per address.

**S1A-R104 (minor). Two numbers that carry the S1A-01 fix have no test.**
- With the pairing file rotating at 1 MB, and separately with the 4 MB cap removed, the other 302 set-up tests all
  pass. With the 1 MB rotation the cap is never reached, so by the measured rate the record would again be erased, in
  about 5 hours. The page's own 50 places (`app.js`) are not tested either.
- Fix: a test that fills the pairing file past the cap and asserts size, rotation and that the first line is kept; a
  browser check of the page's list.

**S1A-R105 (minor). A new phone can still look exactly like a paired one.**
- With "Owner" paired, "Оwner" with a Cyrillic or Greek capital O is accepted, and so is "Owner" + U+1D159 (a musical
  sign that shows as nothing). The person still has to approve the phone and type its tag.
- Fix: refuse a name that mixes Latin with Cyrillic or Greek letters, refuse U+1D159 and unassigned characters; or
  write the rest into design 1.7.

**S1A-R109 (minor; older than the fix). 32 idle connections from one device lock everyone out, the owner too.**
- Shown live: one address opens 32 TLS connections, sends nothing and renews them every 4 s. The owner's page got 503
  in 59 of 60 tries. It ends when the device stops.
- Why: uvicorn's own `limit_concurrency=32` answers before the program's checks, so the 8 slots design 2.9 keeps for
  paired phones do not help, and no audit line is written. Each such refusal also writes one line to the server's
  log without a limit (4,413 lines in the stall runs).
- Fix: set uvicorn's limit well above 32, limit connections per address when they are accepted, and limit that log.

**S1A-R106 (nit).** The brain's `status` answer is not checked as events now are: `question` = "x", 5 or an object is
taken as a pending question (presence is refused, the ring stays down). Only a faulty or hostile brain can send it.
Fix: check the reply's `question` for its shape.

**S1A-R107 (nit).** The write of a wrong code still shows on a second connection, because the whole program waits for
the disk: its longest wait was 2.6 to 3.4 ms, against a median of 1.5 ms and at most 2.9 ms with no live code (4 and
30 samples). A slower card would show it more clearly. The probe still costs a counted wrong code. Fix: write it into
design 1.7, or write the file in a thread.

**S1A-R108 (nit; opened by the fix).** 24 code requests kept in flight from 6 addresses, all with ONE attempt cookie,
hold all the slots open to unpaired visitors: 59 of 60 new visits got 503, so a new phone cannot pair meanwhile. With
the wait removed, the same attack blocked none of 60. Fix: at most one code request in flight per attempt, and release
the slot while waiting.

**S1A-R110 (nit).** A FIFO at `phones.json` or `audit.jsonl` makes the start hang, and a folder at
`audit_pairing.jsonl` stops it with an error, in place of DAMAGED. Only the setup user or root can plant these. Fix:
stop reading once `check_folder` reports a bad entry.

**S1A-R111 (nit).** Paging with `before=` skips lines with the same time as the last one shown, and a time whose "+"
is not encoded is ignored without a word (the newest lines come back). Fix: page on a line number; answer 400 to a
malformed time.

### Planted faults

21 faults planted by the re-checker, at least one per fix, each alone in its own copy: 17 caught, 4 not. Of the 4, 3
are S1A-R104 (rotation size, the 4 MB cap, the page's 50 places). The fourth, removing the "finite number" test for
link events, changes nothing: the range tests refuse NaN and infinity by themselves (checked).

### Test runs on the copy

| What | Result |
|---|---|
| `tests/setup` | 305 passed, 0 failed, 321 s |
| Whole brain suite | 2701 passed, 0 failed, 1278 s; no speed test missed |
| Finder's browser attack (Chromium) | held |

### What this re-check did not do

No real phone, robot, SD card or home network; one user on one computer, so the check of the brain's user across two
real users is not proved. The many addresses were loopback addresses. The S1A-R103 times and the 24 and 3 minutes of
S1A-R101 come from a fake clock. The fixer's own 84 planted faults were not run again apart from the check that is part
of the test suite.

---

## Re-check 2 of stage S1, part A

Written 2026-12-22 by a security re-checker who took no part in the design, the build, the review or the fixes. Checked:
fix round 2 of the set-up program's core, on a private copy taken from commit `fde736c` (without the unseen sets), with
its own data folder, never the product's. Against: findings S1A-R101 to S1A-R111 above. No fix was made, no paid run.
This section is the only change in the repository. Scripts and logs are kept outside it (`setupreview1-recheck2/exp`).

### Verdict: ready after fixes

**The major finding, S1A-R101, is closed**, in the files, in the answer and on the page as a browser draws it. Of the
ten others, six are closed and one (S1A-R107) is rightly accepted. Three are closed only for the attack as it was
written: S1A-R108 and S1A-R109 come back through another door, and S1A-R105 through other letters. Nobody paired,
unlocked, read or acted without the owner in any attack. New findings: 0 blockers, 0 major, 4 minor, 2 nits.

### Is each finding closed?

| Finding | Finder's attack now | Variations | Closed? |
|---|---|---|---|
| R101 record pushed off the page | 6 of 6 lines still in the answer after the flood from 16 addresses | 150 s of everything an unpaired device can send (31,648 requests, 16 addresses): Chromium still draws 5 wrong codes and the lockout; every route with 4 cookies and 7 bodies writes no kept line; 320 crown holds do not hide the lockout | Yes (but see S1A-R204) |
| R102 second device hidden | full line with address and attempt | 8 other attempts, 3 tries each: 5 kept lines, the rest attempt lines | Yes |
| R103 cap, no daily tidy | past the cap the address is written; old lines gone after 40 simulated days | wall clock wrong at the daily tidy | As stated yes; opens S1A-R204 |
| R104 untested numbers | rotation and cap are tested now | no old copy kept (planted) | Yes; a small gap is in S1A-R206 |
| R105 look-alike names | all its names refused | 27 look-alikes, 30 honest names | For Cyrillic and Greek yes; others no (S1A-R203) |
| R106 status answer | 4 wrong questions ignored | 11 status answers | Yes |
| R107 timing hint | 2.8 to 3.0 ms with a wrong code, median 1.5 ms without (one wait of 20.8 ms) | | Accepted: the reason is sound |
| R108 slots held by codes | 60 of 60 new visits answered | bodies that never come; answers never read | **No** (S1A-R202) |
| R109 silent connections | owner 60 of 60 | the same source port on two addresses; many addresses | One listening address yes; **two no** (S1A-R201) |
| R110 FIFO or folder | DAMAGED in all cases | FIFO at 10 other names, two starts each | Yes |
| R111 paging | odd times answered 400 | 503 lines, most of one time: all seen, none twice; 13 odd queries | Yes |

### The questions the lead asked

- **Can an unpaired device use the gate to shut the owner out?** Yes, in two ways: S1A-R201 (one address, two listening
  addresses) and S1A-R205 (many addresses). From one address against one listening address it cannot (80 of 80 answered
  at 1,410 new connections a second).
- **Can it be treated as a paired phone?** No. A false cookie, half a cookie, or a true cookie on a refused request
  never marks a connection. A removed phone's connection keeps the mark until it closes, but gets 401.
- **Can it write a kept line, or make a real one disappear, without a live code?** Not through the page. A wrong wall
  clock can remove them all (S1A-R204).
- **Does the name rule refuse honest names?** Arabic, Arabic with Latin, Hebrew, Chinese, Japanese and accented names
  are taken. Refused: Russian or Greek words beside Latin ones ("Виктор iPhone"), as designed; and, from before this
  round, emoji made of several signs and Persian words with a joiner.
- **Was the older test weakened?** No. It still accounts for all 50 lines (3 written, 47 counted) and now also asks for
  the 3 addresses.
- **Is the reason for S1A-R107 sound?** Yes. Seeing the hint costs one of the five wrong codes, and is audited.

### Findings

**S1A-R201 (minor). One silent device still locks the owner out where the robot listens on two addresses.**
- The gate knows a connection by the client's address and port only, and one gate serves every listening address. A
  device opens a connection to address A, then one to address B from the SAME source port: the second entry replaces the
  first, which is then neither counted nor closed.
- Shown live (`v_twohosts_tls.py`): one address held 300 connections, all open after 45 s without a byte sent. The
  owner and new visitors got 503 in 50 of 50 tries each on the attacked address; the other address still answered.
- With 1,024 open files allowed (the usual system default) the same device used them up from the other address
  (`v_fd.py`): the owner's page, on an address not attacked, had 1 time-out in 5 tries and then answers of 0.2 to 1 s,
  and the server's own log grew by 102 MB in under a minute: `LogLimit` does not cover the `asyncio` logger.
- When: `bind_addresses` takes every address of both interfaces. Two IPv6 addresses on one interface are usual; with a
  single IPv4 address only, the attack does not work. It ends when the device leaves. No test uses two addresses.
- Fix: key the table by the connection itself, or by both ends; limit the `asyncio` logger; test with two addresses.

**S1A-R202 (minor). New visitors can still be kept out, more easily than before (S1A-R108 again).**
- The 250 ms wait holds no slot now, but two other waits do, and neither needs an attempt or a cookie. 24 connections
  from 6 addresses (one device can hold that many) fill the 24 slots:
  - `v_slowbody.py`: a POST whose body never comes holds its slot for 10 s, then is sent again: 60 of 60 new visits 503.
  - `v_noread_long.py`: a device that asks for the page's script many times and never reads the answers holds its slots
    without end: 20 of 20 new visits 503 after 240 s, with nothing more sent. The gate calls these connections busy, so
    it never closes them.
- The owner's page is not touched (all answered). A new phone cannot pair meanwhile, the very first one included.
- Fix: read the body before taking a slot (or a shorter time and fewer slots for it); a time limit on sending an
  answer; when the visitors' slots are full, end the oldest waiting one.

**S1A-R203 (minor). Names that look exactly like a paired phone's are still accepted, Arabic ones among them.**
- Arabic: "يوسف" and "ليلى" written with the Persian yeh (U+06CC), which looks the same at the start or in the middle
  of a word; "هاتف ١" with the Persian digit one (U+06F1). The design says that the Persian yeh is taken as the Arabic
  one; the code takes it only as the dotless form.
- Beside Latin letters: a Hebrew samekh, a Malayalam or Myanmar letter, or an Arabic, Devanagari or Telugu digit in
  place of the "O" of "Owner"; "OWNER" all in Lisu letters; "Sami" with an extra dot on the "i"; three kinds of
  apostrophe. The comment in `phones.py` that none of the mixable alphabets has letters drawn like Latin ones is wrong.
- What limits it: the owner still approves the phone by the tag. Design 1.7 lists other leftovers, not these.
- Fix: take U+06CC as both yeh forms when names are compared; make all digits plain ones; add the letters above, or
  Unicode's own look-alike table; write the rest into 1.7.

**S1A-R204 (minor; opened by the fix of S1A-R103). A wrong wall clock at the daily tidy erases the whole pairing record.**
- Shown on a fake clock (`core2.py`, C1): 5 wrong codes and a lockout on record; the wall clock 31 days ahead for 40 s
  when the day is up; all of them gone, from the page and from every file. Before the fix this could happen only at a
  start.
- Who can do it: a device that can forge the network time, or nobody at all (a clock that is wrong and then corrected).
  Design 2.12 says the tidy is counted on `mono()`; that is true of WHEN it runs, not of WHAT it deletes.
- Fix: skip the tidy when the wall clock has moved more than `CLOCK_JUMP_S` against `mono()` since the last one, and
  audit it.

**S1A-R205 (nit). The written limit for many devices promises more than the gate gives.**
- Design 1.7 says "a newcomer always gets in". With silent connections from 128 addresses (one device can take that
  many with IPv6), an owner opening 4 connections at once, as a browser does, got 44 of 80 through at 100 new
  connections a second, 15 of 80 at 394, 2 of 80 at 1,419 (`v_many.py`). The gate drops from the address that holds the
  most, and that is then the owner's browser. A connection that already carried the owner's session kept working.
- Fix: do not drop a connection in its first second or two while older silent ones exist; correct the sentence.

**S1A-R206 (nit). Parts of the fixes have no test that fails without them.**
- Not caught by the set-up tests: a request in progress closed as idle after 10 s (it would cut the page's 25 s long
  poll); a slot given back twice (the count of slots in use then runs too low); no old copy of the pairing record kept;
  the name of a phone that is still waiting not compared.
- Fix: one test for each.

### Planted faults

18 faults planted by the re-checker, at least one for each fix with code, each alone in its own copy: 13 caught, 5 not.
Four are S1A-R206. The fifth, the check of the battery figure in the status answer, does little harm, because the
facts answer drops a value that is no whole number.

### Test runs on the copy

| What | Result |
|---|---|
| `tests/setup` | 402 passed, 0 failed, 380 s |
| Whole brain suite | 2798 passed, 0 failed, 1331 s; no speed test missed |
| First reviewer's scripts | the known four that are no gaps (A50b, A51, A32b, A69); all else held |
| First reviewer's browser attack (Chromium) | held |

The 3 failures the fixer saw in another lane's file did not appear on the committed state.

### What this re-check did not do

No real phone, robot, SD card or home network; the many addresses and the two listening addresses were loopback
addresses on one computer, and how many IPv6 addresses the robot will really bind is not known until its network port
exists. S1A-R204 was shown on a fake clock. The fixer's 110 planted faults were not run again, apart from the check that
is part of the test suite. The 6 new Arabic texts were not judged; they still need a native reader.

## Re-check 3 of stage S1, part A

Written 2026-12-22 by a security re-checker who took no part in the design, the build, the review or the fixes.
Checked: fix round 3 of the set-up program's core (the last one), on a private copy taken from commit `fc8b2ed`
(without the unseen sets), with its own data folder, never the product's `/var/lib/risha`. Against: findings
S1A-R201 to S1A-R206 above. No fix was made, no paid run. This section is the only change in the repository.
Scripts and logs are kept outside it (`setupreview1-recheck3/exp`).

### Verdict: ready after fixes

All six findings of the second re-check (S1A-R201 to S1A-R206) are closed: each attack that showed the fault was
re-run and is now held, honest Arabic, Persian, Urdu, Latin and mixed names are still accepted, and a fault planted
in each fix is caught by a test. Nobody paired, unlocked, read, changed a record, or hid or erased a kept line in any
attack; the owner's own page answered every time in every connection attack. But one door the design says is shut is
not: an unpaired device on the home network can, from a SINGLE address, drive setupd past its own memory limit and so
keep a PAIRED phone from holding an unlock or finishing a pairing. It was there before this fix round, but design 1.7
now states in so many words that this cannot happen, so it is a finding. New findings: 0 blockers, 0 major, 1 minor,
1 nit.

### Is each finding closed?

"Finder" is the second re-checker's own script, re-run on the fixed code; the variations are this re-checker's.

| Finding | Finder's attack now | Variations | Closed? |
|---|---|---|---|
| R201 one silent device, two listening addresses | `v_twohosts_tls.py` 300: only 12 held (the per-address limit), all gone in 12 s, owner and new visitors 20 of 20 on both addresses; `v_fd.py` only 12 held, server log 0 bytes | same source port on both addresses and port 80 (120 made, 12 held); `unit_gate.py`; two-address unit test | Yes |
| R202 new visitors kept out, cheap part | `v_slowbody.py` 60 of 60 new visits answered; `v_noread.py` end in 10 s | trickled body (408 after 10 s), chunked-no-chunk (408), 64 kB nested body, GET with a body that never comes, connect-and-reset, half a head: owner and new visitors 40 of 40 each | Cheap part yes; the renewed-unread limit is honestly written (see R202 in 1.7, and S1A-R301) |
| R203 look-alike names | all 25 finder look-alikes refused, 19 honest names and 8 honest pairs taken | 50 more look-alikes, 2,464 honest names (24 refused, all Russian/Greek beside Latin as designed), 0 honest Arabic/Persian/Urdu pair folded wrongly, 200,000 fuzz names 0 errors | Listed ones yes; the rest a written limit in 1.7 |
| R204 wrong wall clock erases the record | `core2.py` C1: 5 wrong codes + lockout kept, `tidy_skipped` written | 45 jumps (9 sizes x 5 moments), +31 days at every tidy, in-and-out, a 5,000 s/hour creep, a clock flapping every minute for 3 days: nothing erased while running | While running yes; the tidy at START is a written limit in 1.7 |
| R205 the design promised too much | `v_many.py`/`v_many_low.py`: 80 of 80 at 25 and 50 new/s, no gain above; the 2 s sort key spares older silent ones | `unit_gate.py` | Yes; the figures in 1.7 match |
| R206 four parts without a test | all four tests present and each fails on its planted fault | 22 own plants | Yes for the four; three other sub-branches still untested (S1A-R302) |

### The questions the lead asked

- **A clock more than 30 days ahead at START still removes older lines — a real risk for the kept lines, and can an
  unpaired device cause it?** It removes the kept lines too (wrong codes, lockouts), shown by restarting the real
  program with the clock 31 and 40 days ahead: every pairing line went (`clock3.py` T3). An unpaired device cannot
  cause it on its own; it needs a forged network time that survives a restart, or a real-time clock that is wrong at
  power-on. The design records it in 1.7 as a start-only limit, and setupd is ordered before the network-time service,
  so this matches the written text. Not a finding on its own.
- **Was `test_session_slots_kept_under_a_flood` weakened when it changed?** No. It now holds its 24 slots with answers
  that are never read instead of bodies that never come (the latter is what R202 closes); every assertion is the same,
  and two faults that remove the 8-slot reserve for paired phones both make it fail.
- **The gate keys its table by the connection — can the owner's own connections be made to "make room first"?** Only a
  connection that has not yet carried a paired phone's session, and only under a flood, as design 1.7 (R205) says; a
  connection that carried the owner's session is never dropped (held 19 of 19 through every rate). Consistent with the
  written limit.
- **Does the wider name fold refuse an honest Arabic, Persian, Urdu or mixed name?** No. 2,464 honest names built from
  real Arabic, Persian, Urdu and Latin given names across 14 patterns: the only refusals were Russian or Greek words
  beside Latin ones, as designed. The genuine Arabic/Persian spelling pairs (حسين/حسین, مريم/مریم, ليلى/لیلی,
  فاطمه/فاطمہ) are correctly taken as the SAME name (they look the same), which is the point of the fold.

### Findings

**S1A-R301 (minor; older than fix round 3). An unpaired device on the home network can keep a paired phone out by
driving setupd past its 128 MB memory limit, from a single address.**
- Each finished TLS connection leaves about 256 KB of reference-cycle garbage in Python's asyncio TLS transport that
  the automatic garbage collector does not reclaim promptly. A connection that opens, sends any request (even one GET
  of the page's script, which has no per-address rate limit) and closes is enough; the connection gate does not help,
  because these connections are not held and do not fill slots.
- Shown live against the real program (`--fake`, own data, loopback): from ONE address, setupd's memory went from
  48 MB to 1.3–1.7 GB in about 25 seconds and did not come back (`v_mem.py`, `v_rate.py`); a forced garbage collection
  each second holds it near 520 MB, still far above 128 MB. It reproduces the same on commit `fde736c`, so it is older
  than this fix round.
- Design 4.3 item 10 sets `MemoryMax=128M` on setupd's unit "so setupd can never take the brain's memory". Modelled
  with a supervisor that SIGKILLs and restarts setupd when it passes 128 MB (as systemd would): at 155 requests a
  second from one address setupd was killed 19 times in 40 s, and the owner's unlock — which lives only in memory —
  was lost 2.3 s in, the owner's own requests refused during each restart (`v_kill.py`, `supervisor.py`). Even at a
  gentle 20 requests a second one address still pushed it past 128 MB in 27 s and cost one kill and the unlock.
- What this means: a device already in the house can keep a paired phone from holding an unlock or finishing a
  pairing, for as long as it keeps sending. It still cannot pair, unlock, read, change a record or hide a kept line,
  and the robot's crown, voice and safety do not depend on the page (the owner can still pair and approve by the crown
  at the robot). But design 1.7 (S1A-R202) now says in so many words that a device in the house "cannot ... keep a
  paired phone out"; that sentence is untrue, which is why this is a finding and not just a written limit.
- Fix: break the reference cycle of each closed connection (a periodic `gc.collect()` on the tick is enough to hold
  memory far below 128 MB, as shown), or bound the number of finished connections per address per minute; and either
  way correct the sentence in 1.7. A test: feed N finished TLS connections from one address and assert the process's
  memory stays bounded.

**S1A-R302 (nit). Three more sub-branches of the fix round 3 folds and timeouts have no test that fails without them.**
- Planting a fault in each of the round's changes, each alone in its own copy, 19 of 22 were caught by the set-up
  tests; three were not: the answer-timeout budget not counted down per message (so a two-message answer could wait
  2×`ANSWER_S` instead of `ANSWER_S`; the connection still closes), a combining mark right after the Persian yeh
  deciding the word break, and the alef folded to "l" only beside a Latin letter. None lets a listed look-alike through
  (the controls still refuse the Persian yeh and Persian digit), and none changes a limit; they are the same class as
  S1A-R206 (parts of a fix without a test).
- Fix: one test for each, or leave them recorded.

### Planted faults

22 faults planted by this re-checker, at least one for each fix with code, each alone in its own copy: 19 caught by
the set-up tests, 3 not (S1A-R302). The two faults that remove the 8-slot reserve for paired phones are both caught by
the changed `test_session_slots_kept_under_a_flood`, so that test is not weaker.

### Test runs on the copy

| What | Result |
|---|---|
| `tests/setup` | 471 passed, 0 failed, 401 s |
| Whole brain suite (clean copy of `fc8b2ed`) | 2973 passed, 0 failed, 1554 s; no speed test missed. (The fixer's 2995 was measured on the working tree, which carries another lane's uncommitted `risha_brain` edits; the clean copy has fewer tests and none fail.) |
| Second re-checker's in-process attacks (clock, kept lines, paging, bad files, gate, status) | all held |
| New tests `test_setup_review3.py` | 69 passed |

### What this re-check did not do

No real phone, robot, SD card or home network; the many addresses and the two listening addresses were loopback
addresses on one computer. The 128 MB kill was modelled with a supervisor, not systemd's own `MemoryMax`; the real
real-time clock and how many IPv6 addresses the robot binds need the robot. S1A-R204's start case and the memory
figures come from a fake clock and loopback. The six new Arabic design texts still need a native reader. The fixer's
131 planted faults were not re-run apart from the check that is part of the test suite.

## Set-up core: re-check 4 (of fix round 4 only)

Written 2026-12-22 by a security re-checker who took no part in the design, the build, the review or any fix.
Scope: fix round 4 only (commit `5d4d144`, finding S1A-R301 and the three S1A-R302 details; the lead's order N18).
Method: a private copy of `5d4d144` ("after") and of `b69018b` ("before"), each taken with `git archive` of
`robot/brain` with its own data root under a scratch folder, the real program in `--fake` mode on loopback only,
never the product's `/var/lib/risha`; the heldout sets were never opened. No fix was made, no paid run. Scripts and
logs are kept outside the repository (`setupreview1-recheck4/exp`). This section is the only change here. MB is
1,048,576 bytes, as in the unit's `MemoryMax=128M`. Heavy runs were niced.

### Verdict: not-ready

The three S1A-R302 details are closed and each has a test that catches a planted fault. The attacks the fixer
measured reproduce as reported: finished connections leave nothing, held connections stay bounded, TLS 1.2 churn is
flat, and a supervisor that kills at 128 MB killed 0 times after the fix (14 times before) with the owner's unlock
kept. BUT the central claim of the round is false. An unpaired device on the home network, using many source
addresses (the design itself notes this is easy with IPv6, and the fixer's own tests use 250), can still drive
setupd past its 128 MB unit and get it restarted — so the owner's unlock and any pairing in progress are still
lost — by churning connections that die BEFORE the HTTP layer: bare TCP connect-and-close, or an aborted/partial
TLS handshake. The fixer's repairs all live in or above the HTTP protocol class (`PageProtocol`), which only exists
once a TLS handshake has completed; a connection that never completes TLS never reaches that code, and the only
backstop left, `MemoryGuard`'s once-a-second `gc.collect()`+`malloc_trim`, cannot keep pace with thousands of
aborted connections a second. New findings: 1 major, 1 minor.

### What I ran, before and after (the real program, --fake, loopback; 48 MB at rest)

| What (script) | before `b69018b` | after `5d4d144` |
|---|---|---|
| `v_mem.py small 1x12` (one address, 12 at a time) | 1065 MB in ~15 s | 51 MB over 120 s |
| `v_mem.py nested 6x12` | ~1158 MB | 72 MB over 120 s |
| `v_rate.py partget 50/s` and `100/s` (cut after first bytes; N18 rate and 2x) | 1065 MB | 48 MB flat, both |
| `supervisor.py`+`v_kill.py` (kills at 128 MB, one address) | 14 kills/40 s, unlock gone 2.7 s | 154 and 284/s for 120 s: 0 kills, unlock kept |
| Own held attacks: `slowhs` (half-open TLS handshakes, 150 addr) | — | transient peak 102 MB, settles 55, no kill, owner answered |
| Own: `resume12/resume13` (TLS 1.2/1.3 ± resumption), `pipeline`, `bodyjust` (65 kB body), `idlekeep`, `silent` | — | 54, 55, 73, 70, 56, 56 MB; no kill; owner answered |
| **Own: `vx.py hs_tcp` bare-TCP connect/close churn, ~150 addresses, 90 s** | (fault present) | **peak 210 MB, final 177, VmHWM 213; would exceed 128 MB** |
| **Own: `vx.py hs_rec` partial-TLS-record churn, ~150 addresses, 90 s** | (fault present) | **peak 198 MB, VmHWM 233; would exceed 128 MB** |
| **Own: `v_kill_churn.py hs_tcp` under the 128 MB supervisor, 150 addr, 90 s** | — | **killed 12 times; unlock gone after 0.5 s; owner's NEW connections 1 of 61** |
| Own: `v_kill_churn.py hs_rec` under the supervisor, 150 addr, 70 s | — | killed 1 time at 130 MB; unlock dropped |
| Honest use, 200 requests, interleaved before/after ×4 (`hspeed.py`) | new-conn ≈524 ms, one-conn ≈144 ms | new-conn ≈534 ms, one-conn ≈151 ms (within noise) |
| New tests `tests/setup/test_setup_review4.py` on the after copy | — | pass; 14 of 14 of my plants of these fixes caught |
| `tests/setup` on the after copy | — | 485 tests (483 passed in a `robot/brain`-only copy; the 2 that read `robot/design/spec.json` pass on the full tree) |

### The tests: planted faults

Each fault planted in its own fresh copy of the after tree; the mapped test re-run. 14 of 14 caught (the keep-alive
timer cancel removed; the cut-connection cycle restored; the read buffer limit removed; `small_tls_buffers` removed;
the TLS session store never emptied; the guard threshold doubled to 168 MB; the guard never shedding on tick; the
guard letting everyone in while full; the guard freeing nothing; `gc.collect` removed; the guard not wired to the
program/gates; `checks.py` never marking a paired connection trusted; and the two S1A-R302 details — the alef fold
and the yeh sign). Two plants that no test caught, neither a security defect: removing only `malloc_trim` from
`give_back` (the test still passes because `gc.collect` alone returns the memory here), and raising `CONN_IDLE_S`
(a constant the fix round did not touch). There is no test that exercises the bare-TCP or aborted-handshake churn
path at all — see S1A-R401.

### Findings

**S1A-R401 (MAJOR). The memory-exhaustion door S1A-R301 claimed closed is still open on the pre-HTTP path.**
An unpaired device using many source addresses can still make setupd grow without bound and, under the unit's
128 MB limit, be killed and restarted again and again, dropping the owner's unlock and any pairing in progress.
The repairs (keep-alive timer cancel, 8 kB connection buffers, TLS session-store reset) are all in `server.py`'s
`PageProtocol`/`PageTls`, reached only after a TLS handshake completes; connections that die earlier (bare TCP
connect/close, or a partial/aborted handshake) never touch them. `MemoryGuard` runs at accept and once a second,
but it only limits how many connections are *held* and does `gc.collect` once a second — it does nothing about the
rate of accept-and-die churn, which at ~8,000 connections a second outpaces it. Evidence: `exp/mine/vx.py hs_tcp`
(peak 210 MB, VmHWM 213) and `hs_rec` (peak 198 MB, VmHWM 233); decisively `exp/mine/v_kill_churn.py hs_tcp` under
`exp/mine/supervisor.py` (killed 12 times in 90 s, the owner's unlock gone after 0.5 s, 1 of 61 of the owner's new
connections answered). Design 1.7's "Closed: a finished connection leaves nothing … no restart, the owner's unlock
kept" is therefore untrue for this path. Recommended fix: bound the pre-HTTP path where the gate already stands, at
accept, before TLS — refuse or slow new accepts when the recent accept-rate is high while memory is elevated (a
rate limit, not only the concurrency cap); call `give_back` more often under a high accept-rate rather than once a
second; and look for a reference cycle on the asyncio `SSLProtocol`/transport path for aborted handshakes and break
it in `connection_lost`, as was done for `PageProtocol`. Add a test that opens and drops connections before TLS
completes. (That a restart drops the unlock at all, rather than restoring it, is a separate hardening the robot
would need; the kill itself is reproducible here.)

**S1A-R402 (MINOR). The design's memory figures are not the worst case, and one holds a margin that breaks.**
Beyond S1A-R401, even a no-kill variation exceeds what 1.7 states. A burst of half-open TLS handshakes from ~150
addresses (`exp/mine/vx.py slowhs`) reached 102 MB resident for a moment before settling to 55 MB — above the
design's stated held worst ("at most 81 MB, 84 MB … 95.7 MB all at once") and above the 96 MB target, without a
kill. So "95.7 MB" is not the ceiling, and on the robot, where the kernel's own connection buffers add on top (a
"needs the robot" item the design already notes), the headroom under 128 MB is thinner than written. Evidence:
`exp/mine/vx.py slowhs`. Recommended fix: once S1A-R401 is addressed, correct 1.7 to state the pre-HTTP path and
the true peak figures, and stop presenting 95.7 MB as the whole of what a flood can reach.

### Needs the robot
The size at rest on the robot (larger memory pages, a different processor) and the kernel's own per-connection
buffers are not in any figure here; both bear on the 128 MB headroom and on whether S1A-R401's kill happens even
sooner there. The unit's restart dropping the unlock, rather than preserving it, is a robot-side behaviour.
