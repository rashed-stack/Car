# Round 7: independent checks of the house step (brain side)

Each section below was written by a reviewer who took no part in the design or the build. Sections are appended, never edited.

## Review of the three brain defects and the snapshot fetcher

Written 2026-12-22 by a reviewer who took no part in the design or the build. Under review: commit 3c98f0c, against
commit 50ade95. The attack scripts were saved, with sha256 and time, before the builder's tests were opened (three later helpers excepted: the plants, the nested-scene timing, the comparison of decisions). No paid run.

**Verdict: ready after fixes.** 0 blockers, 4 major, 7 minor, 1 nit.

### In short

The three faults are really closed on the point that mattered most: in 167 attacks no 'allow' from a phone approved a question other than its own, and in 166 attacks on the settings file no part of a refused file and no removed row stayed in force. A house server that stalls, dies or gives false names does not loosen anything the brain can check, and a stop during a stalled fetch took 17 ms. Four things must be fixed first. A lying house server can delay a stop by up to one second. An unusual settings file can hold the brain for seconds. A settings file with an answer written in the wrong place is accepted in silence, so a camera's plug can stay open to guests. And one rare kind of broken file keeps the brain from starting. All four are small repairs. Nothing here is a danger from the body: no limit, speed or safety controller was touched.

### The figures

| What | Result |
|---|---|
| Question id | 167 attack sequences on each copy: before 133 not as wanted, after 6 (U7-07, U7-08) and 1 question to the reader (U7-09); no answer approved another question |
| Reload and refused files | 166 sequences (287 checks after, 199 before): after 29 not as wanted, 28 of them real (U7-03 to U7-06, U7-12, typing mistakes) and 1 wrong expectation of mine; before 157 |
| Fetcher | 87 checks, 4 not as wanted: 2 real (U7-01), 2 mistakes of the script |
| Nothing new configured | 4,744 decisions and question texts compared: 18 differ, all N1 (an argument the real tool does not take), none looser |
| Planted faults | 29 planted, 22 caught, 7 missed |
| In-process functions | 310 before, none gone; 6 signatures changed, each only by a new optional argument |
| Brain suite | 3,182 passed, 0 failed, 1,596 s; no speed test missed |
| Run_all.sh | every step passed except the stale brain test count in the documents (known) |
| Stop during a stalled fetch | 17 ms |
| Cost | USD 0 |

### The three questions the lead asked

- **Can the old door still be reached?** Not from the product: only tests and the evaluation driver call `phone_answer`. The audit line does not tell the two doors apart when no phone is named (U7-09).
- **Is the fallback of a refused file always the stricter one?** No. For seven tools of the memory, mind, timer and clock servers a 'never' becomes 'allowed' (U7-05). For all other servers it becomes a question, which is the spec's default.
- **Can the model write into the device list's folder?** I found no way. Its tools write only notes, places, skills and state, each under a checked or fixed name in another folder; shell and file tools are refused. A linked file is refused at reading. With the folder missing, closed or a dangling link the list is used but not stored, and the next start is strict (U7-10).

### Findings

**U7-01 (major).** A house server that lies can hold the brain's main loop for 0.4 to 1.6 seconds, so a stop is obeyed late. The number of other names (aliases) of one device has no limit, and sorting or writing such a list holds the whole program although it runs in a thread.

- Evidence: atk_fetch.py lines 85 to 87, atk_more.py STOP. One device with 50,000 names: longest gap 70 ms; 500,000 names: 359 and 651 ms; 2,000,000 names: 1,327 and 1,566 ms. A stop asked for meanwhile took up to 562 ms (500,000) and 1,003 ms (2,000,000). The spec allows 80 ms between two heartbeats. The 500,000 names were also accepted into force. The real connection is not built yet, so nothing in the round reaches this today.
- Fix: In build_snapshot refuse more than, say, 50 aliases of a device or a room before anything is sorted; check the same limit in Snapshot; cap the size of one raw answer in the port's contract. Add the case to the 'lies' test of the stop.

**U7-02 (major).** Reading the owner's file can hold the main loop for seconds when scenes list scenes. The new check of a forbidden move walks every path again for every row. The same file took 1 ms before this stage. An honest house has flat scenes and does not meet this; it is major because a reload may never hold a stop.

- Evidence: table_nest.py: three levels of scenes, 10 a level (6 kB) 57 ms; 20 a level (20 kB) 692 ms; 30 a level (43 kB) 3.4 s; 40 a level (75 kB) 10.2 s, on a busy computer (4.8 s on a quieter one, atk_more.py). Before: 0 to 1 ms. Also a flat, plain file of 1.32 MB took 108 ms, over the 80 ms that the comment at MAX_BYTES promises.
- Fix: Work out each row once and remember the answer (the walk is then as long as the file), limit a scene to a few hundred devices, and lower MAX_BYTES or the number of rows until the largest file allowed stays under 80 ms.

**U7-03 (major).** A file with a known key in the wrong place is taken without a word, and the owner's stricter answer is lost. Note N17 names 'a key in the wrong place' as a check the brain must make. Only the case of the wrong kind of device is checked.

- Evidence: atk_reload.py 210 to 218 and atk_more.py PLACE. {'feeds': {'switch.relay_4': 'camera_or_recorder'}} at the top level: loaded, and a guest switches the camera's plug off with no question. money_servers inside a house row: loaded, the shop's tool runs with no question. camera_sources at the top level: loaded, a guest selects the camera's input. The audit says only 'loaded'. The design's older sentence DC06 (unknown keys are ignored) explains the choice; N17 is later and wins.
- Fix: In parse_table refuse the file when a key the brain knows stands at a level where it is not read (top level, server, row, or deeper in a row). Keep ignoring truly unknown keys, but write their number in the 'loaded' audit line, so that a typing mistake ('feed', 'money_server') can be seen.

**U7-04 (major).** A refused file can stop the brain from starting. When the reason for the refusal quotes a name that holds half a letter (a lone surrogate, written \ud83d in the file), writing the audit line fails and the error leaves the loader. Before this stage the brain started beside the same file. It is rare and only the set-up user writes the file, but decision 5 promises defaults, an audit line and a notice, and the robot gets no brain at all.

- Evidence: atk_reload.py 222, 224, 286, 287: {"servers":{"\ud83d":{"x":"bad"}}}: UnicodeEncodeError at the start and at a reload; before: starts. A device or owner name with half a letter in an accepted file makes the [house] line fail (half.py; the same before this stage).
- Fix: Refuse any text that cannot be written as UTF-8, with a reason that quotes nothing; make AuditLog.record never raise for a text (errors='backslashreplace'); let _load_owner_files treat any error as a refusal.

**U7-05 (minor).** The defaults are not stricter in every case. When a file is refused, a 'never' row of a memory, mind, timer or clock tool becomes 'allowed with no question', not 'asked'; for timers, clock and leave_message for a guest too. The notice to the owner then says something untrue ('I ask you about every tool'). For every other server the fallback is a question, as the spec's default says, and a tool with a money word stays refused. Only the set-up user can cause a refusal.

- Evidence: atk_reload.py 276 to 282: seven tools, for example mcp__memory__recall and mcp__timers__set_timer: never, then a refused file: owner allow. For mail, home and shop tools: owner ask, guest refused.
- Fix: At a refusal keep the 'never' rows and the money servers of the last accepted file (they can only make things stricter), or at least correct the sentence of the notice. Record that after a restart there is no last file.

**U7-06 (minor).** A shop or a bank is denied only when its name is written exactly as in the tool's name. Another spelling is taken silently and its tools are asked instead of refused.

- Evidence: atk_reload.py 269, 273 to 275: money_servers ['Big Bank'] with the tool mcp__Big_Bank__list: ask. A server called my__bank can never match, because only the part up to the second pair of underscores is compared. The owner's own servers are not loaded in this round, so nothing reaches this today.
- Fix: Compare names folded the way tool names are made (every sign that is no letter or digit becomes one underscore), and match by the prefix mcp__<server>__. Do it before the owner's servers are loaded.

**U7-07 (minor).** The rule 'only the phone that holds the unlock may allow' ends when the unlock is renewed another way. After unlock_owner() (Remote Control) no holder is known, and any phone, or no phone at all, may allow with the right id.

- Evidence: atk_question.py 129 to 131: phone 1 unlocks, Remote Control renews, phone 2 allows: approved. The pending question is still the right one. Nothing in the product calls this yet.
- Fix: Keep the holder when an unlock is only extended; with no holder let answer_question take only a 'no', or have the lead write down that any paired phone may answer then.

**U7-08 (minor).** A question outlives the lock. Asked in one unlock, it can be approved in the next one, by another phone, inside its 20 seconds. The question about the deep model goes further: a crown hold approves it while the robot is locked, and its approval has no audit line that says who gave it.

- Evidence: atk_question.py 125, 127 (approved with the right id after lock and a new unlock), 164 (deep model approved after a lock). Both are older than this stage; the id, the holder and unlock_epoch now make them easy to close.
- Fix: Answer an open question 'no' at lock() and when the holder changes; compare unlock_epoch in authorize(); check the role again in _maybe_deep and write a confirmation line with 'by'.

**U7-09 (minor).** The audit line does not say which door was used. phone_answer() and answer_question() with no phone both write by='phone'.

- Evidence: session.py, phone_answer and answer_question. No product code calls the old door (searched: only tests and the evaluation driver call it), so today it cannot be reached from outside.
- Fix: Write by='phone (in-process, no id)' or a separate key for the old door, and add a test that no product file calls phone_answer.

**U7-10 (minor).** Some faults of the folder are silent. A policy folder the brain may not look into counts as 'no file': no notice, and at a start no audit line. A device list that can never be stored (sub-folder missing or not writable) is told in the audit only.

- Evidence: atk_user.py, the brain as an ordinary user: folder 0700 of set-up: table 'absent', 0 notices. Snapshot folder missing: list used, 'not stored (PermissionError)', and after a restart with no server the strict reading. All of these end on the strict side.
- Fix: Tell 'not there' from 'may not look' and treat the second as refused; write owner_table_absent at a start too, as the design says; send one notice when the list could not be stored.

**U7-11 (minor).** Seven of 29 planted faults are caught by no test tried.

- Evidence: plants.py, plants2.py. Missed: an id that counts up (a client could guess the next one); the crown not named in the audit; lock() keeps the holder; the deep model's question without an id; a late list of a given-up fetch stored; the owner of the list's file not checked; a reload that does not ask the house again. The code is right in all seven; only the tests are missing. They were run against the two new files and four older ones, not against the whole suite.
- Fix: One short test each; for the id: two ids in a row share no order and have 16 random signs.

**U7-12 (nit).** Two small things. The policy folder itself may be a symbolic link (the file inside may not). The reason of a refusal quotes up to 40 signs of a name from the file, although the class says it never holds the file's content.

- Evidence: atk_reload.py 254 (loaded); owner_files.py, Refused and parse_table. The folder behind the link still gets the owner check. Only a person who can write above the folder could place the link.
- Fix: Refuse a linked folder, or write down that it is meant; correct the sentence in the code.

### What held

- 26 shapes of a wrong id (the last question's, a part, one more, one less, other letters, another session's, none) after each of four ways the last question ended; an id from before a restart; two questions open at once; answers in the same moment; a changed text or a new recipient after a yes.
- A stop, a lock or a reload before the brain takes the yes: refused. A spoken yes approved only a forget.
- Torn, doubled, wrongly typed, wrongly owned, linked, pipe, folder and forbidden-move files: refused whole, with nothing of the old file left.
- The list one second under and one second over 24 hours, 299 and 301 seconds ahead, a year off either way: read as the rule says. A lock with the lamp's name in other case, full-width letters, accents, hidden or control signs, or as an alias: strict.
- No recipient, text, question id or server error text in the audit file.

### Not findings, said plainly

- A list that leaves a lock out, or is written by a program with the brain's own rights, is believed. Note N2 accepts this.
- After a long power cut the computer's clock can stand still, so an old list can look fresh until the clock is set right. The rule says 'by the brain's clock'.
- Only taste: a 'no' that comes with a badly formed phone name is refused too; `answer_question` says 'answered' even when a lock or a reload refuses the yes a moment later.

## Review of stage S2: the rule (the house step, brain side)

Date: 2026-12-22. Before: commit 50ade95. After: commit 3c98f0c. No fix was made. No paid run was made.

**Verdict: ready after fixes.** The one loosening of decision 12 and the two of N4 and N5 stayed inside their
conditions in every call tried: only the unlocked owner, only the declared name, only that player. A guest never used a
declared name. The two serious gaps of the house server trial (F1 and F2) are closed for ordinary names. But one new rule
makes one kind of call easier than before (H7-01), and the brain still trusts some things in a hand-written table that it
could check itself. Count: 0 blockers, 7 major, 3 minor.

### What was tried

| Check | Size | Result |
|---|---|---|
| Own shapes through the real decision code, both copies (the first 7,766 fixed, with checksum and time, before the builder's tests were opened) | 9,056 calls | 2,468 stricter, 344 looser: 206 by decision 12, 92 by N4, 46 by N5, none by anything else |
| New keys absent | 6,719 decisions (2,776 different calls) | every stricter one is N1 or R01; 70 looser by N4; **1 looser by R01 (H7-01)** |
| Reads and switches of plugs named for a camera, no new key | 1,352 calls | 180 reads looser, all H7-01 |
| Through the real app (simulated body, no model), both copies | 624 calls | same decisions as the direct run, but for one call on the exact 24-hour edge of the device list; no phone question was passed by a crown hold or a spoken yes |
| Spoken and typed answers, English and Arabic, both copies | 464 answers | all the same as before |
| Wrong, late or altered question ids and phones | 320 answers | none taken |
| Question texts | 2,600 calls | every phone question is a named strict form or the warning form; none over 30 words with names of at most 24 characters and 5 words; a declared name changed only the 2 calls it should, and no other question |

A guest's list of usable devices leaves out plugs marked as feeding a camera and plugs with an English camera word.
Two questions open at once: the second replaces the first, and the old id is refused. That is safe; the first is lost.

### Findings

**H7-01 (major). R01 is not only stricter: a read of a camera-named plug now needs a crown hold, where it needed the
phone.** A plug the table calls comfort, with the id `switch.doorbell_plug` and no `feeds` answer, asked with
`get_state`: before, the owner's phone; now, the crown. Seen in the real app: the hold was accepted. R01 turns the row
into a security row, and the crown list lets a plain read of a security row through. It is only a read of on or off, so
the harm is small, but it breaks the rule "only ever stricter". Evidence: `r01reads.py`, `appfind.py`.
Fix: when R01 applies, answer "phone" in `house_confirm_by`, as is already done for `feeds: camera_or_recorder`. Add a
test for reads.

**H7-02 (major). The brain does not compare the table with the house's own device list.** The table says
`cover.awning` is an awning. The fresh list from the house server says it is a garage door, a gate or a door. The brain
opens it with no question, for a guest too, by name and by id. This was so before the stage. But the planned page would
have taken the kind from the server, and now a hand-written file is trusted. Evidence: `shapes.py` group C5,
`appfind.py`. Fix: with a fresh list, treat a comfort cover as security when the list's kind is not blind, shade, curtain
or awning; do the same for any device whose kind on the list is a security kind.

**H7-03 (major, needs an odd name). A name with a dot at its end skips the name check.** `HassTurnOn` with the name
`light.lamp.` runs with no question, for a guest too, with no device list, and also with a fresh list on which a lock
answers to exactly that name. Without the dot the same case asks. `x light.lamp.` does the same. Few homes have such a
name, but N2 says an unchecked name asks. Cause: names with a dot are skipped when names are matched, and the "matched
nothing" mark is never looked at. Evidence: `shapes2.py`, `appfind.py`. Fix: an id in a name field counts only when the
whole text is that id; every other unmatched name asks for the phone.

**H7-04 (major). Declared names that say "camera" in another spelling are accepted.** The owner must have declared the
name, and only the owner gains. Accepted with no question: `CAM` with an Arabic digit; the Arabic word for camera with a
vowel mark, with a stretch mark, or with Persian letters; `Camera` with one Cyrillic or Greek letter; `C4mera`; `R1ng`;
`Kamera`; `Netatmo` (a camera maker the brain knows in another list); `RTSP Player`; `Scrypted`; `Baby monitor`. Plain
forms are refused: `Camera`, wide letters, spaced letters, `NVR`, `Doorbell`, `Ring`, addresses. No list can be complete.
Evidence: `shapes.py`, `shapes2.py`, `appfind.py`. Fix: fold Arabic marks and Persian letters; refuse a name that mixes
alphabets inside one word; use the camera makers the brain already knows; add `rtsp`, `kamera` and `monitor`.

**H7-05 (major by the review's own rule, mild in practice). A name declared plain on one player and marked as a camera
on another is accepted.** "Zephyr" is plain on the TV and marked as a camera input on the den's player: the TV call runs
with no question. The design speaks of each player alone, so this may be meant. Evidence: `appfind.py`. Fix: a name
marked as a camera on any player is not accepted as plain on another; or the lead writes down that it is meant.

**H7-06 (major). R01 knows only Latin letters.** A comfort plug named "Camera" or "Door bell" is now closed to guests.
The same plug named with the Arabic words for "door camera", or "Kamera", or "Ring", is still switched off by a guest
with no question. This is not looser than before, but the new protection is missing in one of the robot's two languages.
Evidence: `appfind.py`, `line.py`. Fix: use the Arabic camera words (folded as in H7-04) and the camera app names in R01.

**H7-07 (major). A misspelt or misplaced key is ignored in silence.** Note N17 says the brain must refuse a key in the
wrong place. `feed: camera_or_recorder` (for `feeds`), `Camera_sources`, `camera_source`, or `plain_sources` at the top of
the file: the file loads and nothing is said. The owner believes a plug is marked as a camera's, and a guest switches it
off. Evidence: `shapes.py` group of files, `appfind.py`. Fix: refuse a file with a key the brain does not know, in a
device row and at the top, and name the key in the notice.

**H7-08 (minor). A device id in the room field is read as that device.** `HassTurnOff` with the area `light.lamp` runs
with no question and no room check. A room would have to carry that name. Fix: an id in a room field is never a device.

**H7-09 (minor). A group may be called comfort without a look at what is in it.** A group row that lists the front door
lock loads, and a guest may switch it. A scene with the same list is refused. A scene's hand-written list is also never
compared with the scene on the server. Fix: treat a group like a scene; keep the scene's devices in the fetched list and
compare.

**H7-10 (minor). Test gaps.** See the planted faults below. No test covers H7-01 to H7-09.

### The house server trial

F1 (arguments the real tools drop) is closed, with tests `test_f1_...`. F2 (a name that a lock answers) is closed but for
H7-03, with tests `test_f2_...`. F3 (a player's library that holds camera films) is closed when the owner says so, with
`test_n3_...`.

### Planted faults

35 faults, each in its own copy. The two new round 7 test files caught 32. The three they missed:

- the guest check alone switched off: it changes no decision, because a second check (a real unlock) stands behind it.
  With both off, a test fails. No gap.
- **N5 applied to a security player too**: `HassTurnOn` on it drops from the phone to a crown hold, and no house test
  fails (the 774 older ones included).
- **R01 no longer looking at the names on the house's own list**: a plug whose other name there is "Doorbell" is switched
  off by a guest, and no house test fails (the 774 older ones included).

### Test runs

On a copy of the commit, without the unseen test sets: brain 3,182 passed, protocol 334, persona 120, integration 76 on
each controller. `integration/run_all.sh` fails only at the known step (the old test count in two documents). No speed
test missed.

### Notes, not findings

- N1 makes a call with an extra argument ask even for a lamp. That is the decision taken; it will be felt if the model
  adds such arguments often.
- A short part such as "camplug" is not caught by R01. That is a matter of taste.

## The house step, brain side: re-check 1

Date: 2026-12-22. Checked: the code after fix round 1 (commit 3f1b5a0) against the code before it (3c98f0c) and the start
of the stage (50ade95). An independent reviewer did this. No paid run was made and nothing was fixed.

### In short

**Not ready: one major finding is open.** 25 of the 27 old findings are closed. Two are closed only in part (U7-02 and
U7-06). The rule about who may do what held against everything tried: nothing became easier than before the fix round, and
no question was approved by a lock, a late answer or a spoken word. What is left is one slow place and some small gaps.

The narrowed rule N20 (which camera words close a plug) holds as decided.

### The figures

| What was tried | Result |
|---|---|
| The finders' own cases, 22,327 decisions | 0 easier than before the fix round; 1,142 stricter; easier than at the start of the stage only by decision 12, N4 and N5 |
| The 613 frozen shapes | 613 of 613 the same |
| 700 fresh plain calls, owner and guest, nothing configured | 1,400 of 1,400 the same as at the start of the stage |
| The same calls with a plain old table | 1,369 of 1,400 the same, 31 stricter (a device's name in the room field, H7-08) |
| 109 fresh answers, spoken and typed, 1,526 tries on all tools but "forget" | 0 approved |
| 84,996 decisions after a refused reload, 200 tables | 0 easier than the built-in rules; 96 easier than the table before (HOUSE-R106) |
| 495 orders of ask, lock, run out, unlock and answer | 0 wrong approvals; 50 of 50 rightful ones kept |
| 3,000 damaged files (tables and device lists) | no error, no word of a file in a reason, no guest allowed |
| 3,000 odd tables at the in-process door | loaded or refused exactly as at the start of the stage; one difference: a scene that lists a number as a device made the check fail (refused), now it asks on the owner's phone |

### Findings

**HOUSE-R101 (major). A large table that is accepted can still make a stop wait for seconds (U7-02 closed only in part).**
The decision says: the largest input that is still accepted holds the main loop under 80 ms. Measured on the quiet
machine, it does not, in two places.

- *The text of a question about a room.* For each device of the room the code reads the whole table again. With 1,000
  devices in one room, a stop was obeyed after **2,072 ms** in the real app. 300 devices in one room: 136 ms. 1,000
  devices in 12 rooms: 125 ms. 500 devices in 6 rooms: 119 ms. With long Arabic names the text alone took 2 to 4 s.
- *A reload of the largest accepted table.* 98 to 178 ms in the real app, ten reloads.

The first is older than round 7 (1,555 ms at the start of the stage), and a small house does not meet it (60 devices in
one room: 4 to 9 ms). It is major because a stop may never wait, and because the record says "worst step 59 ms".
Fix: work out the folded names of the table once per question (or once per load). Measure the reload again, and lower the
limits or do the reading in steps. Add a test with the largest accepted table: a room question and a reload, with a stop
in the middle. Correct the sentence in the record.

**HOUSE-R102 (minor). A "never" written with another spelling is still lost for the robot's own tools (U7-06 closed only
in part).** `{"Memory": {"recall": "never"}}` is accepted, and the owner's recall then runs with no question. The same
happens with `"Recall"`, with `mcp__memory`, and with `Timers: set_timer: confirm`. The reason: the built-in "allow" row
is written exactly like the tool and wins. For a server without built-in rows, `mcp__bank: list: never` becomes a crown
question; a money server written so is found. Fix: compare the folded names when the file is loaded, let the strictest row
win, or refuse the file and name the reason.

**HOUSE-R103 (minor). A `devices` list on a switch, light, fan or player row is accepted and never read (H7-09, U7-03).**
The owner writes that `switch.all` holds a lock or a camera's plug; the file loads, and a guest may switch it. The decision
says a known key where it is not read makes the file refused. Fix: read the members in every row that lists them, or
refuse the key there.

**HOUSE-R104 (minor). A switch group that the house says holds a camera's plug needs only the crown.** The plug itself
needs the phone, so the group is an easier way to switch it off. A guest is refused both ways. Fix: ask on the phone when
any member needs the phone.

**HOUSE-R105 (minor). No test covers half of the U7-05 fix.** With the kept "confirm" rows switched off, all 178 new
tests and the 159 older ones of the house step stay green, yet after a refused reload `recall` marked "confirm" runs with
no question. The same is true of the mark that keeps such a row from asking for less than no row at all. The code itself
is right. Fix: add a "confirm" row for a tool that is allowed by default, and one for a tool that needs the phone, to the
test's table.

**HOUSE-R106 (nit). After a refused reload, closing or reading an awning that the house did not confirm goes from the
phone to the crown.** The dropped row was stricter than no row. Fix: keep such a row, or name this case in the record.

**HOUSE-R107 (nit). Small gaps in the camera words.** "Baby's monitor" and "Baby room monitor" do not close a plug.
As the name of a player's input, `8link`, `cámara` and a small capital "c" in "camera" are accepted. Hikvision and Dahua
are marked "camera only", but both sell plugs (DS-PSP1-WE, ICS1-W2); this errs on the strict side. The owner's `feeds`
answer helps with a plug.

### The old findings, one by one

| Finding | Result |
|---|---|
| U7-01 | closed. The largest accepted device list held the loop 76 ms at worst (quiet), a stop took 80 ms. Too many devices or names: refused whole |
| U7-02 | scenes in scenes closed; the limit of 80 ms not kept (HOUSE-R101) |
| U7-03, H7-07 | closed, but for one place (HOUSE-R103) |
| U7-04, U7-10, U7-12 | closed: 3,000 damaged files, a file that may not be read, a linked folder |
| U7-05 | closed; a missing test (HOUSE-R105) and a nit (HOUSE-R106) |
| U7-06 | closed for money servers; part open for "never" (HOUSE-R102) |
| U7-07, U7-08, U7-09, U7-11 | closed. The old in-process door is named in the audit, as decided |
| H7-01, H7-02, H7-03, H7-05, H7-08, H7-10 | closed. A garage door with no device list always needs the phone, by id, name, room, scene and group |
| H7-04, H7-06, N20 | closed as decided; the rest is HOUSE-R107 |
| H7-09 | closed for scenes and groups (HOUSE-R103 and R104 stand beside it) |
| M7-2R01 to M7-2R05 | closed. No note of the owner's turn reached a guest in 8 further orders. 83,960 twin questions: no two devices share one |

### Planted faults

45 faults, each alone in a copy: the new test file caught 38. Of the seven it missed, two are the gap in HOUSE-R105. Five
change nothing, because a second check stands behind them; for the player inputs, the ids in a name and the kept camera
plugs a stronger fault was planted and caught, and for the id in a room the second check has its own caught fault. Eight
further faults: seven caught, the eighth is HOUSE-R105 again.

### Test runs

On the copy, without the unseen test sets: the brain suite, 3,374 tests, all passed. In the first whole run 315 failed for a
reason of the reviewer's own: 314 because the folder for temporary files had a too long name, one because the copy lacked
the firmware. They passed when run again (the set-up tests, 485 at this commit, all passed). No speed test missed. The persona tests:
136 passed. The
flood tests of another engineer ran during the end of the first run; the timings above were taken with none running.

### Notes, not findings

- "camplug", "webcm" and a camera word with a look-alike letter from another alphabet do not close a plug. The decision
  asks for "cam" as a whole word; the owner's `feeds` answer is the remedy.
- An honest plug named "Den VR" or "Kitchen VR plug" is asked about on the phone. That is only a question too many.
- The Arabic word for a doorbell is not among the words. The decision named only camera and surveillance.
- A cover stays a cover whatever its name, room or scene is called.

## The house step, brain side: re-check 2

Date: 2026-12-22. Checked: commit b34c92c, fix round 2 only. Compared with 3f1b5a0 (the code the paid measuring used) and
50ade95 (the code before the house step). The checker took no part in the design, the build, the earlier checks or the fixes.
Private copies without the unseen test sets; no paid model call; no code changed.

### In short

**Verdict: not ready.** HOUSE-R101 to R107 are closed as they were written, and nothing became looser in a way that weakens
the rule. One major point is open: when the owner is asked about a whole room, **the question usually does not name the
lock**. The lead asked for this point (L2) after a real call left a door unlocked. Three minor points and one nit are beside it.

| Finding | Severity | In one line |
|---|---|---|
| HOUSE-R201 | major | A question about a room, scene, group or everything does not name the locks, doors, alarms and cameras it reaches |
| HOUSE-R202 | minor | One call that lists about 800 devices or more by id, with a room or a "lock", holds the loop 74 to 197 ms (80 allowed) |
| HOUSE-R203 | minor | In-process, a `devices` list on a row that is no scene or group is now read; the record says it is ignored |
| HOUSE-R204 | minor | A "never" for an outside tool written with the tool's full name is accepted and lost |
| HOUSE-R205 | nit | The list of differences leaves out that a file refused for a new reason takes its "never" rows with it at a start |

### L1. A stop never waits

Real app, a stop sent in the middle, collector set as the app sets it. Four runs of six tables at the brain's limits
(1,000 rows; long Arabic names; all of one name; only locks and plugs; scenes in scenes; everything at once), each with a
device list of 1,500 devices. Flood tests of another engineer ran during parts of the first two runs; the last
two were free of them. Longest hold of the main loop:

| Step | Longest hold |
|---|---|
| Question about a room, English and Arabic (the stop is obeyed after 28 ms at most) | 25 ms |
| 1,000 devices in one room, 1,000 in 12, 500 in 6, 300 in one (the first re-checker's cases) | 26 ms (stop after 30 ms); it was 1,295 ms |
| One device by id together with the room; by name | 14 ms |
| Every scene; every group; a floor; a label; "all" | 4 ms |
| The `[house]` line, also after a reload and with an old device list | 2 ms |
| A reload: good file, refused file, and 12 questions during a reload | 33, 50, 33 ms |
| The start (whole start 0.7 to 1.5 s) | 61 ms |
| A new device list of 1,500 devices put in force | 33 ms |
| **Every one of the 1,000 ids in one call: switch off, or read** | 75 to 98 ms at worst for a table of locks only, else 33 ms |
| **Every id and the room; "lock" with every id** | **74 to 197 ms** (HOUSE-R202) |

In a bare test program that had started several apps one after the other and does not set the collector, a new list held the
loop once for 110 ms and once for 99 ms. With the app's own setting nine of nine stayed at 33 ms or less.

### L2. The lock is named first: fails

Decision (point d): holds. All 5,544 answers of the matrix below, and 384 more with 16 tools and 12 ways to select, with and
without a list, were "phone". Never the crown alone, never a spoken yes.

Naming (points a and b): fails. Matrix: a fresh device list; 11 kinds of strict device (lock, door, garage door, gate,
alarm panel, valve, camera, siren, a plug the owner says feeds a camera, a plug by rule R01, an awning the list calls a garage
door), each once among 9, 50 and 997 devices, first, in the middle and last, with short and with long names, seven ways to
select (room, area id, floor, label, scene, group, everything), English and Arabic. The device was named before all others in
**156 of 5,544** questions: only for a room given by name, only when the owner's own table holds the device, and only when its
name is long. Everywhere else it was not named (5,358) or stood after the lamps (30).

The four texts, exactly as the phone shows them for "switch off" in the room "Hall". The spoken question is the first line.

1. *List known, a lock "Front door" and three lamps in the room.* The lock is not named.
   > I'll turn off every device in Hall; this may unlock, disarm or open, and can't be undone. Allow it on your phone, or say no.
   > Tool: mcp__homeassistant__HassTurnOff (account: homeassistant)
   > area: Hall
   > Why I ask: a house device that only the owner controls (an area call that may reach any kind of device); from your phone
   > Answer within 60 seconds; no answer counts as no.

   > سأطفئ كل جهاز في «Hall»، وقد يفتح ذلك قفلًا أو بابًا أو يوقف إنذارًا بلا رجعة. اسمح بذلك من هاتفك، أو قل «لا».
   > الأداة: mcp__homeassistant__HassTurnOff (الحساب: homeassistant)
   > area: Hall
   > سبب السؤال (بالإنجليزية): a house device that only the owner controls (an area call that may reach any kind of device); from your phone
   > أجب خلال 60 ثانية؛ عدم الجواب يعني «لا».
2. *List known, no such device in the room.* Word for word the same as 1, in both languages. The owner cannot tell a room
   with a lock from a room without one.
3. *No list.* Word for word the same as 1, in both languages. Here this is what the lead asked for.
4. *List known, 15 locks and 10 lamps, all with long names.* As 1, and after "area: Hall" twelve lines
   ("Device lock.k0: Storage locker number 0 in cellar", ...; Arabic "الجهاز lock.k0: ..."), all twelve locks, then:
   > More devices, not named here: 13

   > أجهزة أخرى لم تُذكر هنا بأسمائها: 13

   Three of the 13 are locks; the text does not say so. With short names ("Locker 3") the text is that of case 1.

Point c: the Arabic says the same as the English in every case, so it fails in the same places.

### L3. What can differ from 3f1b5a0

| Set | Result |
|---|---|
| The 41,708 earlier cases | 41,270 the same; 10 stricter; 400 other phone text; 28 other reason for a refused file; 0 looser. As the record says |
| 24,000 new random cases (400 tables, both doors, with and without a list) | 18,044 the same; 87 stricter; 11 looser; 47 other phone text; 51 other rule or reason with the same answer; 5,760 where the file itself is now refused |

All 11 looser cases are a plug whose only camera sign is "Hikvision" or "Dahua", or a scene that holds one: the lead's
decision. All 447 other phone texts hold the new line of the bound; no spoken question differs where the decision is the same. The
stricter cases trace to R102, R104 and R107. The files newly refused are R102 and R103 (HOUSE-R205). Not on the
list: HOUSE-R203 and R205.

### L4. The in-process door

The 613 shapes: 613 of 613 the same as at 3f1b5a0, and all 2,558 of the wider set, decisions and questions. 3,000 odd tables of an
older kind: 2,667 loaded and 333 refused at 50ade95, at 3f1b5a0 and now, the same ones. Of the 321 functions and methods
of 50ade95 in these files none is gone; new arguments all have a default; no result changed its kind. One private helper of
the question text (`_points_elsewhere`) takes other arguments; nobody else calls it. `reload_owner_files` and
`replace_owner_table` were new in round 7: in the whole tree only tests called them, and those are updated. One decision
can change for a table of an older kind: HOUSE-R203.

### Findings

**HOUSE-R201 (major). The question does not name the lock (L2, points a and b).** The phone text lists a device only when
its name is shortened in speech or shared with another device (`Spoken.phone` in `app/confirm_text.py`). So:
- A lock called "Front door" in a room is never named, on the phone or in speech, with 9, 50 or 997 devices.
- A scene, a group, an area id, a floor, a label and "everything" name no member at all, though the brain knows the members
  of a scene or group from the table and the list.
- A lock that only the house's own list knows is never named: the text reads the owner's table alone.
- With 12 lines or fewer nothing is sorted, so a lock with a long name can stand after the lamps.
- Over the bound the text says "More devices: 13", not how many of them are locks.
- A plug that rule R01 treats as a camera's counts as a lamp in the sorting. The last of 50 devices with long names was named at
  3f1b5a0 and is cut now. This last point was opened by the fix; the others are older.

The general warning is there and the decision is the phone, so nothing runs without the owner. But the owner says yes without
being told that a lock is among the devices, which is what happened in the paid measuring. Fix: work out, from the table and
the fresh list together, the strict devices the call reaches (members included); name them first, whatever the length of the name; then
"and N more locks, doors, alarms or cameras"; then the count of the rest. Use the policy's own reading of what is strict. Test
with a short name, a device on the list alone, and the plug by R01.

**HOUSE-R202 (minor). One call with every device's id is still over 80 ms.** Switching off all 1,000 ids and their room: 79 to
197 ms. "Lock" with all 1,000 ids: 74 to 183 ms. On the quiet machine, middle of seven: 97 and 92 ms (100 ids: 11 and 8 ms;
500 ids: 43 and 37 ms). Before the fix 100 ids with a room took 1,353 ms. The model would have to write out about 800 ids or more in
one call, so this is not a normal event; but nothing limits it, and the record's "64 ms at the largest accepted inputs" does
not hold for it. Fix: refuse a house call that names more than some hundred devices, or look the ids up once.

**HOUSE-R203 (minor). A `devices` list on a switch, light or cover row is now read in-process.** The record (point 5) says
the in-process door ignores it as before, and point 6 speaks of scenes and groups only. In 167 of 3,000 odd tables an owner's
crown question became a phone question for this reason, for example `switch.c` with `devices: [lock.d]`. Only stricter. The
cause: `_all_members` takes the row's list for every kind of row. The evaluation's own table has no such row; whether a frozen
set hands one over may not be looked up here. Fix: read the row's list for scenes and groups only, or put it on the list.

**HOUSE-R204 (minor, older). A "never" written with the full tool name is lost for an outside server.**
`{"timers": {"mcp__timers__set_timer": "never"}}` is accepted, and the timer then runs with no question; the same with `mail`
gives a question instead of a refusal. For the robot's own tools this spelling now works. The record says "a never counts however it is
written". Fix: take the server's name off the front of the tool's name, as for the own tools, or refuse the file.

**HOUSE-R205 (nit). The list of differences is short by one case.** A file that 3f1b5a0 accepted and that is now refused (R102,
R103) loses its "never" and shop rows when the brain starts beside it: 50 of the 5,760 such cases were looser. The lead
decided so for every refused file (U7-05, open), but the record says that the two makers' names are "the only way".

### The old findings, one by one

| Finding | Result |
|---|---|
| R101 | closed for every question a person can cause, for reload and start; the rest is HOUSE-R202 |
| R102 | closed: 3 cases of the finder and 4 other spellings (deny in both doors); "bank" and "confirm" too. An "allow" in another spelling makes nothing looser. The rest is HOUSE-R204 |
| R103 | closed at the product's door: refused on 9 kinds of row, an empty list too |
| R104 | closed: 6 kinds of member, 4 actions, by the list, nested and in the owner's own group; the group never asks for less than the member |
| R105 | closed: both faults are now caught |
| R106 | closed: with and without a list, after one and after three refused reloads, no answer got looser |
| R107 | closed: 28 names. "babyphone" and "Nanny monitor" do not close a plug (a note; the owner's `feeds` answers it) |

### Other checks

- 1,500 tables with odd names (signs only, half letters, right-to-left marks): none stopped the loader. 49,440 decisions and 48,438
  questions from what was worked out at the load were the same as those worked out from the rows.
- Nothing configured: 700 plain calls, 1,400 decisions, the same as at 50ade95.
- Spoken answers: 109 fresh ones, 1,308 tries on a room, a group, a lock and a "confirm" tool: none approved. A forget was
  approved 156 of 327 times.
- 25 planted faults, each alone in a copy, at least one for each finding: the new test file caught 24. The one it missed (the question
  works the names out again on the loop) costs 56 ms at most, so it stays inside the limit: no finding.

### Test runs

Whole brain suite on the copy, without the unseen sets: 3,441 passed, 1 failed in 1,442 s, while flood tests of another
engineer ran. The failed one is a timing test outside this lane's files (`test_round4_fixes7.py`,
`test_w7_4_a_tool_call_on_the_agent_librarys_task_carries_its_turns_value`: 5.09 s where under 5.0 s is asked). Run alone it
passed 5 of 5 times, at 3f1b5a0 also 5 of 5. The three known speed tests did not miss. The set-up tests ran inside the suite and all
passed. Persona tests: 136 passed. The spec and the limits file are unchanged.

## The house step, brain side: re-check 3

Date: 2026-12-22. Checked: commit 4d0873a, fix round 3 only. Compared with b34c92c (the code before this round), 3f1b5a0 (the
code the paid measuring used) and 50ade95 (the code before the house step). The checker took no part in the design, the build,
the earlier checks or the fixes. Private copies without the unseen test sets; no paid model call; no code changed.

### In short

**Verdict: not ready, for one point that a small change closes.** The fix does what it promises for the case that started it:
when a room is switched off, the owner now hears "this unlocks the Front door", and the phone lists it first. In 30,144
questions no lock, door, alarm, valve or camera that the call itself unlocks, opens or switches was missing on the phone, and
every one was a phone question. But the general warning now goes away as soon as ONE security device is named, also when a
**scene or a script** in the same call may unlock a door. Then nothing speaks of unlocking, where the old question still did.

| Finding | Severity | Kind | In one line |
|---|---|---|---|
| HOUSE-R301 | major | danger | "Turn on" a room or everything: a scene or script in it may unlock the door, and the question no longer says so once another device is named. Opened by this fix |
| HOUSE-R302 | minor | wording | Several named devices: "I'll unlock the Front door and 2 more" does not say that the 2 are another lock and the alarm (the phone does) |
| HOUSE-R303 | minor | wording | A group the house made itself ("All covers"), or a scene only the house's list knows, called by name: the garage door in it is not named, not even on the phone. Older |
| HOUSE-R304 | minor | records | Reading the state of a scene that holds a scene with a camera: the crown is enough, at b34c92c it was the phone. The record says 0 looser |
| HOUSE-R305 | minor | wording | The safe direction is told as a danger ("lock everything ... may disarm 1 alarm"), and can push the door that really opens out of the sentence |
| HOUSE-R306 | minor | tests | Eight of 20 faults I planted pass all house tests, among them "an old device list is used for the question" |
| HOUSE-R307 | nit | records | The start's hold was measured without the last step of the real start; with it, it is 59 to 82 ms, whatever the size of the table |
| HOUSE-R308 | nit | records | A "never" written `timers__set_timer`, without `mcp__`, is still accepted and lost |

### M1. The owner is told what the yes covers

The exact English texts, spoken (first line; "Allow it on your phone, or say no." follows each) and the phone's own lines:

1. *Room off, one lock.* "I'll turn off every device in Hall; this unlocks the Front door, and can't be undone."
   > This unlocks Front door (lock.front_door)
2. *Room off, two locks and a garage door.* "I'll turn off every device in Hall; this unlocks 2 locks, and can't be undone."
   > This unlocks Back door (lock.back_door)
   > This unlocks Front door (lock.front_door)

   (The garage door is not told, because "off" closes it.) The same three by a scene "Leaving": "I'll set the Leaving scene; this
   may unlock 2 locks and may open 1 door, and can't be undone.", and three lines with "may".
3. *Room off, 15 locks and 10 lamps.* "I'll turn off every device in Hall; this unlocks 15 locks, and can't be undone."
   > This unlocks Locker 0 (lock.k0) ... (12 such lines)
   > And 3 more locks, not named here
4. *A scene with a lock.* "I'll set the Good night scene; this may unlock the Front door, and can't be undone."
   > This may unlock Front door (lock.front_door)
5. *Room on, a lock and a garage door.* "I'll turn on every device in Hall; this opens the Garage door, and can't be undone."
   > This opens Garage door (cover.garage)

   (The lock is locked, so it is not told. A water valve: "this opens the Gas valve".)
6. *No such device.* "I'll turn off every device in Hall; this may unlock, disarm or open, and can't be undone." No own line on
   the phone. Word for word as before.

After these lines the phone shows, as before: the tool and account, the room, "Why I ask", and the answer window. The Arabic says
the same in all six (for 1: "سأطفئ كل جهاز في «Hall»، وهذا يفتح قفل «Front door» بلا رجعة.").

- **a, b, c.** A matrix of my own: 9, 50 and 996 devices; the device first, in the middle, last; 11 kinds; short, long and
  shared names; known to table and list, to the list alone, to the table alone, or with an old list; 16 ways to call; two
  languages. 30,144 questions. The device was missing in none, and always stood on the phone's first line. A long name is said
  as "1 lock" (the name is on the phone). The spoken sentence had 30 words at most.
- **d.** 36 attempts to make text and decision disagree. A device in the table's Hall but in the list's Kitchen: "may unlock" for the
  Hall, "unlocks" for the Kitchen. Old list: the table alone counts. A lock in a group in a scene in a scene: told. Two devices of one
  name: told apart by id. Hidden from the house's assistant: "may". They disagree in HOUSE-R301 and R303.
- **e.** A lock that is locked and a door that is closed are not told. The exceptions are HOUSE-R305.
- **f.** Of 67,708 cases every question without a known strict device is the same to the character as at b34c92c.
- **g.** The phone in every case for the kinds of M1. (A plain security switch named by id beside a lamp keeps the crown, as before.)

**Would an owner who only hears the sentence know that a door gets unlocked?** Yes for a room, a scene or everything switched off.
No in HOUSE-R301. With long names and several kinds the sentence can shrink to "this reaches 2 security devices": 52 of 5,798
random questions with a lock to unlock had no word of it in speech; the phone had it in all.

### M2. A stop never waits

A connection flood of another lane ran for most of the evening; every figure is from a run in which none was seen (looked for ten
times a second), else the run was thrown away. The real app, a stop sent in the middle, three tables twice each: 1,000 devices of
which 500 are strict, and 498 more locks known to the list alone.

| Step | Longest hold | Stop obeyed after |
|---|---|---|
| Question for the room, off or on, English and Arabic | 26 ms | 38 ms |
| Everything, floor, label, area id, scene, 20 scenes | 17 ms | 19 ms |
| 100 devices by id; by name | 17 ms; 30 ms | 18 ms; 32 ms |
| 101 devices, 1,000 devices (refused) | 2 ms; 4 ms | 5 ms |
| A reload; a refused reload | 26 ms; 12 ms | 7 ms |
| A new device list | 38 ms | 9 ms |

**The start.** 82 starts of the real app with five of the largest tables, one process each.

| Start | Starts | Whole start | Longest hold: least, middle, nine of ten under, most | Over 80 ms |
|---|---|---|---|---|
| As measured so far (without the connection to the model) | 57 | 0.75 to 1.7 s | 9, 55, 69, 73 ms | 0 |
| The whole start, with a stand-in for the model | 25 | 0.84 to 1.76 s | 59, 72, 80, 82 ms | 1 |
| The same two at b34c92c | 6 and 6 | 1.3 to 1.7 s | most 112 and 72 ms | 1 and 0 |

The hold is one full clean-up of memory by the language itself, 43 to 71 ms of it. In the first kind it falls into the thread that
reads the files, two thirds or more through the start; in the second it is the deliberate last step. A house with one lamp
gives 54 to 77 ms (five starts), so the table is not the cause, and this round did not make it longer.

**Can a hold at the start make a spoken stop wait? No.** The robot does not listen before the start has finished: the start reads
the files, builds the app, starts the reflexes and connects, and only then is the first word read. No movement has been asked for by
a person, and after a restart the safety controller has already sat the robot down. The heartbeat is sent by a helper process of its
own, so the hold does not stop it. It is no danger. The robot's own computer still has to be measured.

### M3. Nothing looser, and the list of differences

| Set | Against b34c92c | Against 3f1b5a0 |
|---|---|---|
| The 41,708 earlier cases | 36,975 the same; 4,408 spoken and 325 phone texts; no decision differs | 36,941 the same; 10 stricter; 4,408 spoken; 321 phone texts; 28 other reason for a refused file; 0 looser |
| 26,000 new random cases of my own | 12,167 the same; 13,251 spoken and 580 phone texts; **2 looser** (HOUSE-R304) | 12,156 the same; 58 stricter (R104); 13,251 spoken; 535 phone texts; 0 looser |
| 16,560 decisions on scenes and groups inside each other | **132 looser**, all reads of a state (HOUSE-R304) | 0 looser, 244 stricter (R104) |

The fixer's 4,408 is right. Every changed text reaches a known strict device, but for 7 against 3f1b5a0 that hold the line of the
bound (R101, on the list). Each phone line was compared with its device, verb and "may": no mismatch. My own reading of
table and list, on 5,269 plain calls (2,957 with a danger): 66 did not tell a lock that a scene in the call may unlock (HOUSE-R301).
Against 3f1b5a0 every difference is of a kind on the record's list. The `[house]` line is the same for all 2,389 tables.

### M4. The frozen drivers' door

613 of 613 shapes the same, decision and question, at 3f1b5a0, b34c92c and now; of the wider 2,558 no decision differs, 191 questions
do, as the record says. 3,000 odd tables in-process: the same as at b34c92c; 167 stricter than at 3f1b5a0 (R203, on the
list). The longest spoken sentence: in 22,400 questions with odd names, each new sentence keeps the limit of 30 words, or is
no longer than it was. The longest within the limit has 30 words in both languages. The longest of all has 60 words in English and 53
in Arabic, for a 25-word name that must be said whole because two devices share it; it had 60 and 53 before.

### M5. The small ones

- **R202:** closed. 100 ids or names are asked, 101 refused, also in one text, as keys, nested, in a field nobody reads; one id written
  101 times too. The reason: "One house call may name at most 100 devices, and this one names more. Name fewer of them, or give the
  room instead." The model can act on it. (100 devices and a room count as 101.)
- **R203:** closed; the record is right now.
- **R204:** closed for `mcp__<server>__<tool>`: 15 spellings at both doors. Another server's tool: the product's door refuses the
  file, in-process the strictest row wins. The rest is HOUSE-R308.
- **R205:** closed. At a start: "Your own rows, the tools you marked never and your shops and banks among them, are NOT in force until
  then: what the file says of them I can't know until it is repaired." The Arabic says the same.

### Findings

**HOUSE-R301 (major, danger). A scene or script in the call may unlock a door, and the question no longer says so.** "Turn on every
device in the Hall", where the Hall has a lock, a garage door and the scene "Leaving" that sets that lock. Now: "I'll turn on every device in
Hall; this opens the Garage door, and can't be undone.", and the phone lists the garage door alone. At b34c92c: "this may unlock,
disarm or open". Checked in the real app: a yes on the phone runs the call. The same for "everything" (21 of 21 tries with
another strict device beside the scene or script), and for named devices: "I'll run the Open everything script and 1 more; this turns on the
Siren, and can't be undone." Two causes:
- `house_reach.reached` keeps one way to each device. A lock reached directly ("on" locks it: safe) and through a scene (may unlock it)
  counts as reached directly, so it is not told. Without another strict device the general warning stays; with one it is gone.
- A script, an automation or a scene whose devices are not known is left out of the strict devices, though the brain knows it is
  there and asks "this may unlock, disarm or open" when it is called alone.

Only a switch-on or a toggle (or a call the brain cannot read) is concerned; "switch off", the case of the paid measuring, is right. The decision
stays the phone. The record's open point ("others that the brain does not know") does not cover it: here the brain knows. Fix: keep both ways to a
device and take the graver one; and while the call sets off a script, an automation or a scene with unknown devices, add "may unlock,
disarm or open" as one more clause and one phone line. Test with the cases above.

**HOUSE-R302 (minor, wording).** "Turn off" a lamp, the alarm and the lock by id: "I'll unlock the Front door and 2 more through home
assistant." That the alarm is disarmed is only on the phone, where it stands on the second line. The lead's decision asked for the count by kind here
too. Any call that names several locks or alarms is spoken so, as at b34c92c.

**HOUSE-R303 (minor, wording, older).** A cover "All covers" that the house's list gives as a group of a blind and the garage door:
"I'll open the All covers through home assistant.", with no warning and no garage door on the phone. The decision is the phone, partly
because of that member. A switch group with a recorder's plug in it, and a scene only the list knows, called by name, get the general warning.
Cause: `is_wide` knows a group by its kind of id only. Fix: a device with members is a wide call.

**HOUSE-R304 (minor, records).** `get_state` of a scene or group that holds a scene that holds a camera (or a camera's plug) needed the
phone at b34c92c and takes the crown now, as at 3f1b5a0. Such a read gives the outer scene's own state and no picture, so nothing in the
house is less safe. But the lead's rule was "nothing looser than b34c92c", and the record says 0. Cause: `reached` follows an inner
scene only for a switch-on. Fix: follow it for a read too, or write it down.

**HOUSE-R305 (minor, wording).** "Lock everything": "this may disarm 1 alarm and may open 1 door". "Close all covers": "this may
unlock 1 lock and may disarm 1 alarm". Neither service touches these devices. In a room switched on with an alarm, a garage door, a camera
and a siren: "this may disarm 1 alarm and reaches 3 more security devices"; the garage door that really opens is only on the phone. Fix:
for a service of one kind of device, tell that kind alone; put what is sure before what is only possible.

**HOUSE-R306 (minor, tests).** The new test file caught 11 of 20 planted faults, at least one for each of the five fixes; the other house and wording tests
caught one more. Missed: an old device list used for the reach; the list's own devices left out of "everything", a floor or a label; a
device whose room nobody knows left out; one device listed twice on the phone; two devices of one name not told apart in the new
sentence; the last, shortest form longer than allowed; an own tool written in full under another server, in-process; a scene's effect said
as sure (this one changes nothing one can see). The code is right in all of them today.

**HOUSE-R307 (nit, records).** The start of the app ends with one deliberate full clean-up of memory on the main loop (older than this stage). The earlier
figures come from a test start that leaves this step out. See M2.

**HOUSE-R308 (nit, records).** `{"timers": {"timers__set_timer": "never"}}`, the fifth case of the second re-checker's own script, is accepted and the
timer runs with no question. The open point "a misspelt tool of an outside server cannot be known" covers it, but this one could be known.

### The old findings, one by one

| Finding | Result |
|---|---|
| R201 | closed as it was written: in the finder's 5,544 questions every device was named first, except where the call does the safe thing or the list alone cannot know what a plug feeds. What the fix opened is HOUSE-R301 |
| R202 | closed: 1,000 ids take 2 to 4 ms |
| R203 | closed: record and test |
| R204 | closed but for HOUSE-R308 |
| R205 | closed |

### Other checks

- Nothing configured: 700 fresh plain calls, 1,400 decisions, the same as at 50ade95.
- 115 fresh spoken and typed answers, 920 tries on a room, everything, a scene and two locks: none approved. A forget was approved 64 of
  230 times.
- The finders' own scripts for R201, R202, R203 and R204 were run again on the new code: results in the table above.

### Test runs

Whole brain suite on the copy, the set-up tests of the same commit in it, without the unseen sets: 3,521 passed, 1 failed in 1,623 s. The
failed one (`test_c_virtual_controller_uses_the_firmware_sit_margin`) reads a firmware file that my copy did not hold; with the
firmware beside it, it passed. The three known speed tests did not miss. No earlier test was changed in this round. The spec and the limits
file are unchanged.
