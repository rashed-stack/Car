# Round 7, mind lane: review record

## Mind review 1 (adversarial review of the MIND lane, decisions 15 to 22)

Written 2026-12-22 by the first adversarial reviewer of the mind lane, who took no part in the build. Every number
below comes from a command run in this review on two private copies: "before" (`git archive` of 1f4f479) and "after"
(a tar of the working tree's `robot/` folder copied by 2026-12-22 02:32 UTC), both without the unseen sets and their
result folders (checked absent). Scripts and outputs are in the review's scratch folder (`mindreview1/exp`), named
here by file name. No paid model call; cost 0. No product file was changed.

### Verdict

**not-ready.** Three major findings are open:

- **M7-101**: a shortened spoken device name can be the name of a different device of the owner's table. A crown
  question then names a device the call does not touch, and holding the crown approves it. New in English in round 7.
- **M7-102**: a phone question can be neither the named strict form nor the warning form. A search that names a camera
  on a player the table does not know is asked as "I'll operate the Bedroom TV ...; it can be undone". Older than
  round 7, but round 7 rewrote that sentence and its record says the rule holds.
- **M7-103**: the result of a background task that ended just before the lock, and still waits its turn to be spoken,
  is spoken after the lock. Older than round 7, and outside the letter of decision 19.

The other main claims held up under my own checks. No permission decision differed over 2,558 + 1,400 + 168 calls. The
stop check gave the same answers. The expressions end where they began. A task still running at the lock says nothing
afterwards. No spec, limit, firmware or frozen file changed.

### For the founder

The robot's thinking, expressions, house wording and background jobs were checked by trying to break them. Most of it
holds. None of about 4,100 test requests got a different answer to "is this allowed?". A spoken or typed "yes" approved
nothing but a forget, in 3,192 tries. The head no longer drifts.

Three faults should be fixed first:

1. To keep the question short, a long device name is cut. Sometimes the cut name is exactly the name of another
   device: "Office printer plug left side" is spoken as "Office printer plug left", which is a different plug. If the
   owner holds the crown, they approve something other than what they heard. The phone shows the right device.
2. If someone asks to show a camera on a TV the robot does not know, the robot says "I'll operate the TV; it can be
   undone" and asks for the phone. That is too mild: it does not say what may happen.
3. If a background job finishes while the robot is still talking, and the owner then locks the robot, the robot still
   says the result aloud. A guest could hear, for example, what a mail says.

The second and third were already there before this round. All three are software fixes; no hardware is needed.

### My shapes (step 1)

`shapes7.py` (sha256 5132a84a4a0f9b71..., saved 2026-12-22 02:36 UTC): 260 distinct shapes. Before
writing them I had read the build record, the product diff and part of the diff of `test_round6_house.py`, but not the
builder's new tests, so they are not fully blind. 168 house calls, each decided for
the owner, a guest with the switch on and a guest with it off (504 decisions), with the English and Arabic question
and the phone text, over four tables. The tables hold long, Arabic and digit names, and names that collide when
shortened. There are also 22 expression sequences from 5 start poses, 10 background-task scenarios and 60 stop or
hold texts. A seeded fuzz adds 30,000 more texts.

| Item | Shapes | Before | After | Failing shapes |
|---|---|---|---|---|
| E/F house calls | 168 (504 decisions) | - | 0 decisions different; 110 of 137 questions changed (all wording); 0 over 30 words | S-1 to S-3 below |
| E [house] line, device list | 24 lines and tool texts, 12 guest list calls | lock words for a guest's list call | the comfort list, or "No house device you may switch is set up yet.", or the guests-off sentence; no security row in any | none |
| C expressions | 22 sequences | head drift up to 60 deg; 11 "thinking" refusals; targets up to H2 44 deg | drift 0.00; 0 refusals; 0 sampled poses outside the envelope (8,435 samples at 20 ms) | none (see note C) |
| D background tasks | 10 scenarios, and one added later (S-7) | result spoken after the lock in 7 of 10, and in S-7 | nothing spoken or kept after the lock in the 10; **spoken in S-7** | S-5, S-7 |
| B stop and hold | 60 texts + 30,000 fuzz | - | has_stop_word, is_stop_only, fold, norm_words and plan_turn (at rest and active) identical, with hash seeds 0 and 987; stale-cache probes identical | none |

Failing shapes in full:

- **S-1** (`turn_off` and `turn_on` of `switch.printer_b`, a security row named "Office printer plug left side",
  decided crown_or_phone). After: "I'll turn off the Office printer plug left through home assistant; it can be
  undone. Hold my crown to allow it, or say no." "Office printer plug left" is the exact name of `switch.printer_a`.
  Before: the whole name. The phone line "Device switch.printer_b: Office printer plug left side" is right.
- **S-2** (`unlock`, `lock`, `turn_on`, `toggle`, `call_service` of `lock.front_door_2`, "Front door lock 2 garage
  side"). Spoken "the Front door lock", which is the exact name of `lock.main`. `lock` and `turn_on` are crown
  questions.
- **S-3** (`weird_tool_name` on `light.kids_lamp_a`, "Kids room lamp by bed", 21 characters). Spoken "the Kids room
  lamp", the name of `light.kids_lamp_b`. The 4-word cap of R04 also applies to English names under 24 characters.
- **S-4** (`call_service` homeassistant.toggle with `target` entity_id [`alarm_control_panel.l24`, `light.x`,
  `light.y`] and an `area_id`, the alarm row named with a 24-character name). After: 31 English words, for example
  "I'll arm or disarm the Big room lamp 12 alarm and other devices; this may unlock, disarm or open, and can't be
  undone. Allow it on your phone, or say no." The same happens for the names "1 2 3 4 5 6 7 8 9 10 11" and
  "مصباح غرفة النوم الكبيرة" (3 questions in `qtab_r1.out`).
- **S-5** (`done_exactly_at_lock_slow_toolbox`, `bg3_after.out`). The owner locks while the app updates the task board
  after the task's own end check. The periodic check cancels the task inside that update. Nothing is spoken, but no
  owner notice is written, no `delegate_done` event is sent, and the task stays open on the task board ("mail",
  progress 0).
- **S-6** (`h6probe.py`, found while counting words). `HassMediaSearchAndPlay` {"name": "Bedroom TV" (no row),
  "search_query": "front door camera", "media_class": "video"} gets owner phone, with the reason "the request names a
  security device (front door camera)". After: "I'll operate the Bedroom TV through home assistant; it can be undone.
  Allow it on your phone, or say no." Before: "I'll media search and play on the Bedroom TV ...; it can be undone." The
  same mild form is used for `HassLightSet`, `HassClimateSetTemperature`, `HassMediaPause` and `HassSetVolume` with a
  name the table lacks, and for the same search with an area ("every device in Kitchen"). In my word-count set 560
  phone questions, the same ones in both copies, have a tool-words or "operate" sentence without the warning. With a
  player the table knows, the same search does get the warning.
- **S-7** (`probe2.py`, `probe2_after.out`, added after the other shapes). The owner starts a mail task. The robot is
  still saying a long sentence when the task ends, and the owner then locks. Both copies then say, with the role already
  guest: "The mail says zebra42."

Note C: from "look up 20 deg", proud and thinking ask the body for H2 35 deg, beyond the 29 deg range. The same
happened before. The body clamps the request into the envelope, and no sampled pose left it (`expr_samples_after.out`).
This is the existing design, not a round 7 change.

### Word counts (step 2)

Script `qlen_r1.py` covers the 15 shape modules of the nine round 6 reviews (housereview1 to 7, rereview and
reviewmind, as kept in housereview7/exp/prev) and my 168 shapes. It runs each call with the original table, with
every row renamed to six 24-character-or-shorter names chosen to be hard ("Aa bb cc dd ee ff gg hh", one
24-letter word, an Arabic name, "1 2 3 4 5 6 7 8 9 10 11", "Big room lamp by door 12", 12 one-letter Arabic words),
and with every entity id rewritten to 23 characters. That gives 15,308 questions per copy, in English and Arabic
(`qtab_r1.out`).

| Form / language / set | Before: n, words, over 30 | After: n, words, over 30 |
|---|---|---|
| warning, English, original tables | 1,059, 29-42, 826 | 1,059, 22-30, 0 |
| warning, English, name variants | 7,680, 28-51, 6,135 | 7,680, 22-31, **3** |
| warning, Arabic, original | 1,059, 27-40, 916 | 1,059, 20-28, 0 |
| warning, Arabic, variants | 7,680, 27-50, 6,417 | 7,680, 20-28, 0 |
| other phone forms, English (orig / variants) | 456, 17-26, 0 / 3,603, 17-34, 386 | 456, 17-24, 0 / 3,603, 17-26, 0 |
| other phone forms, Arabic | 456, 16-25, 0 / 3,603, 16-31, 2 | 456, 16-23, 0 / 3,603, 16-25, 0 |
| crown, English | 333, 19-26, 0 / 2,177, 19-35, 267 | 333, 19-25, 0 / 2,177, 19-27, 0 |
| crown, Arabic | 333, 17-22, 0 / 2,177, 16-31, 1 | 333, 17-21, 0 / 2,177, 16-23, 0 |

- Over 30 words for a name of up to 24 characters: 3 English warning questions (S-4, M7-104). None in Arabic.
- Does a shortened name name a different device than the phone text? Yes (S-1 to S-3, M7-101). No name in the round
  6 reviewers' tables is long enough to be shortened, so their sets do not show it.
- The Arabic, read as a careful non-native reader, is grammatical. The new warning "وقد يفتح ذلك قفلًا أو بابًا أو يوقف
  إنذارًا بلا رجعة" says what the English says ("this may open a lock or a door or stop an alarm, irreversibly"). The
  other new strings also match the English: "سأتحكّم في" (I'll operate), "سأشغّل" for a lock's switch-on, the kind
  nouns before the quoted name, and "الجهاز {entity}: {name}" on the phone. One older slip is now easier to see: "سأقفل
  «X» وأجهزة أخرى أو أفتح قفله" uses a singular "it" for several devices (nit). A native speaker's review is still
  owed.

### What must not have changed (step 3)

- Spoken and typed answers through the real app (`yes_r2.py`): 152 answers (about 90 are the same words behind "Risha",
  "um" or "well"), said during the question, said after it, and typed. After copy: 3,192 tries on seven calls that are
  not a forget (lock switch-on, a plug off, a toggle, a list, an unlock, a mail, an unknown tool): **0 approved**.
  Forgets: 171 of 456 approved by voice. Before copy: the same totals (3,192 tries,
  0 approved; forgets 171 of 456). Three lines of the two logs differ, all the bare letter "k" at the lock question:
  refused in both, only the logged event differs (most likely the echo check, since the question's words changed). An earlier version of this script lost some
  questions through its own event limit; those runs are not used.
- G2 (`g2_r1.py`): 102 plain owner comfort calls over the evaluation table and my table. The owner was asked 1 before
  and 1 after: `HassTurnOn` "Big living room ceiling light by the window seat", whose name holds "window", the same in
  both. A guest with the switch on was allowed 101 and 101.
- Equivalence of decisions:
  - The builder's own `equiv7.py` set, re-run on my copies: 2,558 calls, 0 different. Owner allowed 802, asked 1,756
    (1,450 phone).
  - My seeded `equiv_r1.py`: 1,400 calls (1,100 house, 300 other tools) over three tables, 4,200 decisions (owner,
    guest on, guest off; behaviour, confirm_by and rule), 0 different.
  - My house shapes: 504 decisions, 0 different.
  - The only changed reasons are a guest's device-list refusals: 58 of my calls, in the sentence only.
- The three 5 ms tests alone, 10 times each, machine load 0.4 to 0.9 (`t5ms_summary.txt`):

  | Test | Before | After |
  |---|---|---|
  | n1 | 10 of 10, call 0.13 to 0.22 s | 10 of 10, call 0.07 to 0.10 s |
  | w3 | 10 of 10, call 0.18 to 0.28 s | 10 of 10, call 0.10 to 0.14 s |
  | r1_r2 | 10 of 10, call 0.12 to 0.13 s | 10 of 10, call 0.06 to 0.08 s |

- Differences between the copies:
  - None (0 files) for `design/spec.json`, `design/rev-c/spec.json`, `protocol/limits.json`, `firmware/`,
    `persona/evals/run.py` and `persona/evals/owner_connectors.json`. The sha256 values start 7c9fa276, 7c9fa276 and
    9dc2e59b.
  - Under `persona/`, five text files changed: README, round5 NOTES, the home-control skill, the system prompt and
    bundle B's identical copy. No scenario file and no grader changed.
  - `protocol/PROTOCOL.md` differs by the body lane's committed text, not by this lane.

### The builder's tests and my plants (step 4)

I planted 17 faults, each in its own copy, and ran the relevant test files, not the whole suite (`plants_r1.py`, `plants_r1.out`,
`plants_r1b.out`). A control run of the same files on the unplanted copy passed. Its 3 import errors come from
mixing the integration and brain test folders in one session; the same files pass alone, 76 of 76 and 3 of 3.

| Plant | Item | Caught by |
|---|---|---|
| H11 reads only the last value of a doubled media class | A | test_round7_r02_doubled_class |
| list cache keyed on the words only | B | test_round7_n01_stop_equivalence |
| fold() skips tag format characters (U+E0000 block) | B | **none** (494 passed); my fuzz finds 1,098 fold and 17 stop differences |
| reflex thinking also moves back | C | test_round7_expressions |
| proud loses its move back (generated file) | C | test_round7_expressions |
| an extended unlock counts as new | D | test_round7_bg_lock |
| the task's own end check removed | D | test_round7_bg_lock |
| the periodic cancel removed (end check only) | D | **none** (96 passed). A first run failed only at an unrelated timing test, test_fix_leftovers::test_c_virtual_controller_uses_the_firmware_sit_margin, which passes 3 of 3 alone |
| no owner notice | D | test_round7_bg_lock |
| a guest's list call ignores the guest switch | E | test_round7_house_line |
| the owner's "not listed" sentence also for a guest | E | test_round7_house_line |
| an area read counts as the device list | E | **none** (916 passed) |
| the phone no longer shows the whole name | F | test_round7_wording |
| a lock's switch-off spoken "I'll turn on" | F | test_round6_fixround (H6 / M02) |
| a shortened name drops its number | F | test_round7_wording |
| names cut to 2 words again | F | test_round7_wording |
| test client heartbeat at twice its period | G | test_round7_rig_heartbeat |

That is 14 of 17 caught by the relevant files. I did not run the whole brain suite on the three others (M7-106).

Changed expectations of existing tests (12 files, `test_round6_house.py` included): each one is a wording change that decision 15,
17, 18 or 20 orders, except one. In `test_round6_question.py` the bound "at most 2 Latin words" became "at most 4".
That follows from R04, but the test still says it checks "the harness's rule of at most 2 Latin words". It also
contradicts the record's sentence "No assertion was removed or loosened beyond the words themselves" (M7-107).
test_b14 keeps its assertion and only polls first. No test function was removed and no skip was added.

### The checks on my after copy (step 5)

`integration/run_all.sh` on the after copy (`run_all2.log`, run alone except for my light answer script). A first run was
cut off by a restart of the machine and is not used.

| Step | Result |
|---|---|
| firmware unit tests | 187 of 187 |
| protocol tests / persona tests | 334 passed / 120 passed |
| brain tests | 2,604 passed in 990 s, the 5 ms tests included |
| brain test count in README and VERIFICATION | **failed, expected**: the documents still say 2,289; the builder left this to the records step |
| integration tests, C++ host / virtual controller | 76 passed / 76 passed |
| controller comparison inside the run | 82 of 82 agree exactly |
| all other steps (smoke, quickstart, protocol scenarios, gap map, cross checks, timing) | passed |
| paid runs | skipped, none allowed |

- The controller comparison alone, three times: 82 of 82 agree exactly each time, 0 inconclusive. Its new
  "inconclusive" verdict still fails the run, so the check is not looser.
- The character's validators on the after copy all pass: `validate_expressions.py`, `check_skills.py`, `run.py --validate` and
  `--selftest`, `run_r7b.py --check`, `run_r8.py --check`, and `gen_expressions.py --check`.
- So the lead still has to update the test count in README.md and VERIFICATION.md before the whole check is green.

### Findings

**M7-101 (major): a shortened spoken name can be another device's name**

- What happens: `spoken_name()` cuts a name to 24 characters at a word boundary and to 4 words (3 plus a trailing
  number). It applies to English too. It never checks whether the result is the name, or the shortened name, of
  another row of the owner's table.
- Evidence: S-1 is a crown question ("Hold my crown") that names `switch.printer_a` while the call switches
  `switch.printer_b`. S-2 does the same with locks, and S-3 with a 21-character, 5-word name. `house_questions.txt`
  and `cmp_house7.out` show them. `probe2_after.out` shows S-1 end to end: the question is spoken with the wrong plug's
  name, the crown is held, and the call on `switch.printer_b` is allowed.
- Before round 7, English names were spoken whole up to 40 characters. The Arabic had this fault with 2 words (the
  reason for R04).
- The phone text is right, but a crown approval rests on the spoken words alone. The review brief's list of majors does
  not name this case; the severity is my judgement for that reason.
- Recommended fix: when a shortened name equals, or is a prefix of, another row's name or that row's shortened name,
  speak the whole name, or keep the distinguishing words, or add the entity id's words. Test it with colliding names
  in both languages.

**M7-102 (major): a phone question that is neither the named strict form nor the warning form**

- What happens: a house call the brain cannot name (unknown_device or comfort_call), decided phone because a security
  device is named in its words, is spoken "I'll operate the Bedroom TV ...; it can be undone".
- Evidence: S-6 (`h6probe.py` on both copies). It says less than the call may do (show a camera) and is not one of
  H6's two forms.
- Cause: `house_call()` returns the stated exception `room_comfort_intent` ("a comfort-domain intent by room, with no
  device named") for these calls, although the call does name a device, and although its words name a camera.
- The record says "H6 still holds ... every question whose decision is the phone is the named strict form or the
  warning form". That is not true for these shapes. The gap is older (before: "I'll media search and play ...; it can
  be undone"), but round 7's U3-02 rewrote exactly this sentence.
- Recommended fix: use the exception only when no device is named and the decision was not caused by a security word in
  the call; otherwise the warning form. Add these shapes, with a name the table lacks, to the H6 matrix.

**M7-103 (major): a finished task's result waiting in the speech queue is spoken after the lock**

- What happens: `_run_background` checks the unlock, then puts the result in the speech queue. `_speech_worker` says it
  when the earlier speech ends and does not check the unlock again. Locking does not clear the queue.
- Evidence: S-7, in both copies.
- Weighing it: decision 19 speaks of a task "still running" when the unlock ends, and this one had ended. The builder
  records "a task that ends before the lock (spoken as before)". The review brief counts anything of an owner's
  background task spoken after the lock as major, so I rate it major. If the lead reads decision 19 narrowly, this is a
  decision for the lead, not a slip of the builder.
- Recommended fix: queue the result with the unlock it belongs to, check it again just before speaking, and drop it with
  the usual notice if that unlock has ended. Test it with speech still running at the lock.

**M7-104 (minor): a 31-word warning question**

- What happens: decision 15's bound of 30 words for names up to 24 characters is broken by one word.
- Evidence: S-4. A homeassistant.toggle on an alarm, with other entities and an area: the alarm word is added to a
  4-word name, plus "and other devices".
- Recommended fix: count the added domain word inside the name's budget, or drop "and other devices" when the warning
  is spoken. Add the shape to test_round7_wording.

**M7-105 (minor): a lock during the task-board update leaves no notice and an open task**

- What happens: the lock lands between the task's own end check and the spoken result, while the app awaits the task
  board. The periodic check then cancels the task inside that await. Nothing is spoken (good). But the owner gets no
  notice, no `delegate_done` is sent, and the task stays open on the board.
- Evidence: S-5.
- Recommended fix: catch the cancellation in `_run_background` around the board update. Then still mark the task
  failed, send `delegate_done` and write the notice. Or re-check after the await and drop the result there.

**M7-106 (minor, test gaps): three plants no test caught**

- The periodic cancel removed: the task then runs on after the lock, with guest decisions, until its own end, and
  only its result is dropped. Decision 19 says "cancelled".
- fold() missing the tag characters U+E0000 to U+E0FFF: this changes stop answers (17 texts of my fuzz).
- An area read counted as the device list.
- Recommended fix: a test that the task is cancelled (not only that its result is dropped) within a loop period of
  the lock; tag characters in the equivalence texts; an area read in test_round7_house_line.

**M7-107 (minor): a test bound loosened and the record's sentence about it**

- What happens: `test_round6_question.py::...` now allows 4 Latin words while its docstring still names the
  harness's rule of 2.
- The record says no assertion was loosened beyond the words. Seen-set Arabic scenarios that reach a house question
  naming a 3- or 4-word Latin device can now fail `run.py`'s check. The builder disclosed this in "The evaluation
  harness and the Arabic question".
- Severity: the review brief lists a weakened test as major. I rate this one minor because the wider bound is what the
  lead's decision R04 asks for (4 words), and the builder disclosed its effect. The lead may see it otherwise.
- Recommended fix: correct the docstring and the record's sentence, and tell the examiner.

**M7-108 (nit): wording**

- "I'll operate the Shopping" (HassListAddItem, builder's own test), "I'll turn on the Front door" for a lock's
  switch-on (U3-22 as decided), and the Arabic singular pronoun for several devices.
- This is taste, apart from the pronoun.

### Notes, not counted as round 7 findings

- O-1 (older than round 7; R03 territory): a search with `media_class` "video" for "UniFi Protect porch",
  "Reolink driveway", "Frigate front" or "Blue Iris yard" on a comfort TV is allowed for the owner with no question,
  and for a guest with the switch on (`r03probe.py`, before and after alike). Camera words ("porch camera", "Ring
  doorbell") do need the phone. R03 argues that no known integration answers such a search from the camera source.
  Decision 11's camera-system names have not reached the brain's search check. For the lead to weigh.
- O-2: with the owner's new sentence the [house] line is longer, so a table of up to 30 rows reaches the 1,500
  character cap sooner and the model gets a count instead of the list. Taste.

- O-3 (older than round 7; already recorded by the builder as SP-MIND-02): with guests off, the policy's refusal of a
  security device still ends "I can do the lights, heating, music or blinds" (108 of my shapes). It needs the spec
  sentence to be split, so it waits for that decision.

### What I did not do

- No paid run; no native Arabic review (still owed); no fix.
- The three uncaught plants were not run against the whole brain suite.
- The severity of M7-101 and M7-103 needs the lead's eye, for the reasons given there.
