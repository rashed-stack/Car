# Round 7: the MIND lane (decisions 15 to 22)

Written 2026-12-19 and finished 2026-12-22 by the MIND lane of round 7. Round 7 starts at commit 1f4f479. The lead's decisions
(`LEAD-DECISIONS-7.md`, items 15 to 22) are binding; decision 23 is not for now. Paths are relative to `robot/`.
No paid model call was made in this lane. Spec conflicts found here are in `SPEC-PROPOSALS.md` (SP-MIND-01 to 03);
neither spec file nor `protocol/limits.json` was edited.

"Before" in this record means the tree at 1f4f479 (brain, persona, integration, protocol and the spec files, copied
with `git archive`, the unseen sets left out). Every number below comes from a command run in this lane; the scripts
and their outputs were kept in the lane's scratch folder and are named by file name.

## In short

| Item | What changed | Proof |
|---|---|---|
| A. test_b14 (decision 20, first half) | the test polls the head position for up to 2 s instead of reading it once; same assertion, same limit | 20 of 20 alone, 20 of 20 under 3 busy loops (load 4.5 to 5.1) |
| A. R02 (decision 22) | new test file: a class or type key given twice | 15 tests; pass on the old and the new code (a test gap, not a fault); a planted "first value only" fault fails 5 |
| B. N-01 (decision 21) | the stop-word check (`plan_turn`) made faster, same answers | exact match with the old code over 20,000+ seeded texts; worst case of the three 5 ms tests' inputs 4.19 ms before, 1.87 ms after; the 5 ms limit unchanged |
| C. Expressions (decision 18) | "listening", "proud" and "thinking" end where they started on the express-tool path; the reflex path stays | 60 plays: head drift up to 146 degrees before, 0.00 after; reflex path identical |
| D. Background task and the lock (decision 19) | a task still running when the owner's unlock ends is cancelled; nothing of its result is said or kept; the owner gets a notice naming the task only | 7 new tests; 3 of them fail on the old code |
| E. The [house] line (decision 17) | a device not listed can still be asked for (owner); the guests-off line gives the comfort sentence and the security sentence without the lock hint; a guest asking for the device list hears the comfort list | 16 new tests (10 fail on the old code); house tests 808 passed |
| F. Wording pass (decision 15) | the warning form at most 30 words in both languages for names up to 24 characters; S06, R04, U3-02, U3-20, U3-21, U3-22 | over the nine round 6 reviews' 15 shape modules (1,711 questions): warning form 29 to 38 words before, 22 to 28 after in English; 27 to 40 before, 20 to 27 after in Arabic; with 24-character names at most 30 |
| G. Controller comparison client (decision 20, second half) | the test client's heartbeat runs on its own thread | 3 comparison runs 82 of 82 each, 0 retries; the two named scenarios 10 of 10 each; brain lost max 990.0 / 973.0 / 1,285.0 ms (as before) |
| H. Records and measures (decision 22) | R03, R05, N-06, N-10, N-11 recorded; U3-25 measured | section H |

Decisions of the policy did not change: over 2,558 calls (the 613 calls of round 6's equivalence proof, 1,935 calls
of the 15 shape modules and 10 plain non-house calls) the owner's decision, the confirmation kind and the rule, and a
guest's decision with the switch on and off, are the same before and after (section F, "Equivalence").

## A. test_b14 and R02

- `brain/tests/test_fix_review_app.py::test_b14...`: after the look call the test now waits up to 2 s, in 10 ms steps,
  until the head reaches the target (within 0.01), then makes the same assertion as before. Run alone 20 times: 20
  passed; run 20 times beside three busy loops at the lowest priority (load average 4.5 to 5.1): 20 passed.
- `brain/tests/test_round7_r02_doubled_class.py` (new, 15 tests): a media class or type key given twice, at the top
  and inside "data", across the two keys. One unreadable value of the two makes the call need the phone for the owner
  and refused for a guest; two plain values stay allowed; a top class "music" with a nested "app" makes the search
  words read as an app. They pass on the old code too: R02 was a missing test, not a fault. A planted fault (only the
  first value read) fails 5 of them.

## B. N-01: the stop-word check is faster and gives the same answers

- `brain/risha_brain/app/stop_words.py`: the word lists are built once per distinct set of lists (a key over the stop
  words, phrases and extra words, read on every call, so a changed list is never served from an old cache); phrase
  patterns are cached; `fold()` skips work it does not need; a new `stop_and_pure()` folds a text once and gives both
  answers; `is_stop_only` checks a phrase only when its text is in the turn.
- `brain/risha_brain/app/hold.py`: `plan_turn` calls `stop_and_pure` once.
- `brain/tests/test_round7_n01_stop_equivalence.py` (new, 3 tests): the old module, kept byte for byte as
  `brain/tests/data/stop_words_round6_reference.py.txt` (sha256 2f7be77e...), against the new one over at least 20,000
  seeded texts plus the word lists, the ordinary sentences and the speed tests' own texts: `has_stop_word`,
  `is_stop_only`, `fold`, `norm_words` and the whole turn plan, at rest and active. A stale-cache test changes the
  lists between calls (including the same words with one phrase added, and a phrase written with a tatweel). Five
  planted faults were each caught.
- Speed (best of 15, 5 repeats, every input of the three named 5 ms tests): worst 4.19 ms before (6.49 ms in a first
  run), 1.87 ms after. Each of the three named tests alone: 10 of 10. The limit of 5 ms is unchanged.

## C. Expressions end where they started (decision 18)

- `brain/risha_brain/data/expression_map.json`: `end_at_start` now holds sorry (600 ms), listening (300 ms) and proud
  (500 ms); a new list `end_at_start_express_tool` holds thinking (500 ms), whose reflex pose is held on purpose.
- `brain/scripts/gen_expressions.py` writes `end_at_start_tool_ms`; it refuses a name on both lists or one that moves
  no joint. `brain/risha_brain/body/gestures.py` plays the way back on the express-tool path only for thinking.
- `brain/risha_brain/data/expressions.json` regenerated (`--check` OK; `persona/validate_expressions` PASS).
- `brain/tests/test_round7_expressions.py` (new, 37 tests): 20 plays from 5 start poses at 2 intensities end where
  they started; every 20 ms sample inside the head range; the reflex thinking pose held and restored. 35 fail on the
  old code.
- 60 plays of each (exp `drift60`): head drift up to 146 degrees before and "thinking" refused 44 to 59 times in 60;
  after, drift 0.00, no refusals, no pose outside the range. The reflex path's output is identical.

## D. A background task when the owner's unlock ends (decision 19)

- `brain/risha_brain/policy.py`: `unlock_epoch` counts new unlocks (an extension does not count).
- `brain/risha_brain/app/session.py`: a background task remembers who started it and the unlock it ran under. When the
  unlock has ended, the task is cancelled (at the next role check, and again just before its result would be used);
  its text is emptied, `delegate_cancelled` is sent, and the owner gets the notice "I stopped the background task
  'mail' because your unlock ended. Nothing of its result was said or kept; ask me again when you are back."
- `brain/tests/test_round7_bg_lock.py` (new, 7 tests): lock during the task, unlock running out, lock and a new unlock,
  a task that ends before the lock (spoken as before), a renewed unlock (not cancelled), a guest cannot delegate at
  all, and the end check alone with the periodic cancel off. No secret word reaches an event or a file. 3 fail on the
  old code; three planted faults caught.

## E. The [house] line and the guest's sentences (decision 17)

- `brain/risha_brain/app/house_line.py`: for the owner the line ends "A device not listed can still be asked for:
  call it by its entity id ..., and the robot asks the owner first, with a crown hold or the phone." (the 1,500
  character cap counts the whole line). The guests-off line gives two sentences: the comfort one for lights, heating,
  music or blinds, and the security one for locks, alarms, doors, the garage or cameras, without "I can do the lights
  ..." (see SP-MIND-02) and without "the owner can turn that on" for a lock.
- `brain/risha_brain/policy.py`: a guest who asks for the whole device list is still refused (same rule
  `house_unclassed`), with the sentence that names the devices they may switch ("No house device you may switch is set
  up yet." when there is none, the guests-off sentence when the switch is off).
- `persona/system_prompt.md` and bundle B's copy (identical, 6,712 bytes, sha256 b366a646e2e1...): lines 40 to 42
  (U3-21: 'if not confirmed, say "Not sent." (or "Not done.") and nothing more'). `persona/skills/home-control/SKILL.md`
  step 1: a guest's list refusal names what they may switch.
- `brain/tests/test_round7_house_line.py` (new, 16 tests; 10 fail on the old code; four planted faults caught).
  The round 6 house tests' pins were updated for the new line only. House tests: 808 passed. The G2 counts of round
  6 are unchanged (60 of 60 calls asked of the owner with no question, and the two reviewers' fixtures the same).

## F. The wording pass (decision 15)

### What changed (`brain/risha_brain/app/confirm_text.py`)

1. The warning sentence: "this may unlock, disarm or open, and can't be undone" (10 words; was "this may unlock,
   disarm or open it, and can't be undone from here", 13). Arabic: "وقد يفتح ذلك قفلًا أو بابًا أو يوقف إنذارًا بلا
   رجعة" (11 words; was 15).
2. The warning form of a house call names no account ("through home assistant"); the paired phone shows the tool and
   its account. Every other form keeps the account. This is a spec wording question: SP-MIND-03.
3. "and 1 more and other devices it reaches" is now "and other devices" (Arabic "وأجهزة أخرى").
4. U3-02: a house call the brain cannot name is "I'll operate <device>" (Arabic "سأتحكّم في <device>"); before it read
   the tool's own words ("I'll light turn on with on the Lamp", "I'll media search and play on the Lounge TV"). The
   phone shows the tool's full name and every argument. Round 6's T05 test (the search question keeps "play") now
   checks the new form; that wish is superseded by U3-02.
5. A toggle is "I'll toggle <device>" (was "I'll switch <device> to its other state"). The crown form's safe-verb list
   in the H6 test gains "I'll toggle".
6. Spoken names: at most 24 characters, cut at a word boundary, and at most 4 words (the first 3 and a trailing
   number when longer): "Big living room ceiling light by the window seat" is spoken "Big living room ceiling", and
   "Big living room ceiling light 2" is "Big living room 2". Before, names were cut at 40 characters, mid-word ("the Big
   living room ceiling light by the win"). The phone now lists the whole name of every device whose spoken name was
   shortened ("Device light.a: Big living room ceiling light by the window seat"; `confirm_phone_text` takes the
   owner's table, passed by `session.py`).
7. S06: a device with no row is named with its kind when its id words lack it: lock, light, fan, switch, thermostat
   (climate), player (media player), valve. "the porch light", "ضوء «porch»". Not added when the words already say it
   (lamp, bulb, door, gate, plug, speaker, tv ...), and not in Arabic after a verb that carries the lock's noun
   ("سأفتح قفل «side»"). Covers are left without a noun: "cover" could be a blind, a garage door or a gate.
8. R04: the Arabic keeps the whole Latin name up to 4 words, with its number ("«living room lamp 3»", "«front snapshot
   2»"); before it kept 2 words ("«living room»"), which could name another device.
9. U3-22: the house system's generic switch-on of a lock (`turn_on`, `HassTurnOn`, `homeassistant.turn_on`) is spoken
   "I'll turn on the Front door" (Arabic "سأشغّل «Front door»"), still with the crown; before it was "I'll lock".
10. The answer lines are word for word as before (a test pins all six).

H6 still holds: the round 6 H6 matrix and seeded tests (`test_round6_housefix5.py`, `test_round6_housefix7.py`) pass,
so every question whose decision is the phone is the named strict form or the warning form. *Corrected in fix round 1:
this was not true for a call that names a device the table does not hold, or that searches for a camera (M7-102). It is
now; see "Fix round 1".*

### Lengths before and after (words, split at spaces; the nine round 6 reviews' 15 shape modules)

Script `qlen_all.sh` (U3's `qlen_one.py` over each module) and `qtable.py`; long names with `qlen_long.py`.

| Form | Questions | English before | English after | Arabic before | Arabic after |
|---|---|---|---|---|---|
| warning | 1,017 | 29 to 38 (786 over 30) | 22 to 28 (0 over 30) | 27 to 40 (879 over 30) | 20 to 27 (0 over 30) |
| named (phone) | 233 | 17 to 25 | 17 to 23 | 16 to 25 | 16 to 23 |
| crown | 224 | 19 to 25 | 19 to 25 | 17 to 21 | 17 to 21 |
| camera | 162 | 19 to 24 | 19 to 24 | 18 to 21 | 18 to 21 |
| read | 75 | 20 to 24 | 20 to 24 | 16 to 20 | 16 to 20 |

1,711 questions in all (512 different ones before, 415 after). The same calls with every row renamed to a
24-character name (Latin, and Arabic), with every entity id rewritten to a 23-character one, and with a 46-character
name (1,605 to 1,797 questions in each set): warning form before 29 to 44 words in English and 27 to 42 in Arabic
(838 to 922 over 30 in each set); after, 22 to 30 in English and 20 to 27 in Arabic, none over 30; every other form at
most 28 after.
The new test `brain/tests/test_round7_wording.py` checks the 30-word bound over 14 call shapes and 10 names of up to 24
characters (more than 80 warning questions in each language).

`brain/tests/test_round7_wording.py` (new, 29 tests): 26 fail on the old code. Planted faults: the account kept in the
warning form (2 fail), names cut at 40 characters mid-word (6 fail), the lock switch-on spoken "lock" (1 fails).

The round 6 tests that pinned the old words were changed for wording only (each change is marked "round 7"):
`test_round6_question.py` (the R04 example), `test_round6_fixround.py`, `test_round6_housefix2.py` to
`test_round6_housefix8.py` (the warning constant "may unlock, disarm or open it" became "may unlock, disarm or open"),
`test_round6_housefix3.py` (U3-22, U3-02), `test_round6_housefix5.py` (the crown verbs gain "toggle"),
`test_round6_housefix7.py` (T05). No assertion was removed. One was loosened beyond the words themselves (corrected in
fix round 1, M7-107): `test_round6_question.py` checked that an Arabic question holds at most 2 Latin words, the
evaluation harness's rule; since R04 it allows 4 for a device's own name.

### Equivalence

Script `equiv7.py` (round 6's `equiv8.py` and every call of the 15 shape modules, plus 10 non-house calls). 2,558
calls: 0 decisions different (owner allowed 802, asked 1,756, of them 1,450 on the phone, before and after; a guest
with the switch on allowed 802, off 0, before and after). 1,149 calls have a different question, all in the classes
above (warning 210/204, "operate" 824, toggle 23, lock switch-on 12, a kind noun or a whole Arabic name 82 English and
92 Arabic; `equiv7_qclasses.txt`); no non-house question changed. Tool names and argument shapes are unchanged; no
event or audit key was removed (the phone text gains one line for a shortened name).

Further plain calls of this lane's own (`equiv7_mine.py`, seeded, 2026-12-22): 420 calls over two owner tables (840
decisions): 0 different. Owner: allowed 49, asked 761 (586 of them on the phone), refused 30; a guest with the switch
on allowed 39, with it off 0; the same before and after. 586 questions changed, all in the classes above (warning
with "operate" 433, "operate" 50, warning 41, kind noun 38, toggle 17, lock switch-on 5, Arabic only 2).
The tools the model sees (`product_tool_defs`: 15 body, 5 memory, 4 mind tools, with their descriptions and input
schemas) are byte for byte the same before and after (`tooldefs.py`). The only event line added is
`delegate_cancelled` with its reason (D); no event or audit key was removed or renamed.

### The evaluation harness and the Arabic question

`persona/evals/run.py` (not changed; it may not be) checks Arabic scenarios with "at most 2 Latin words" per turn, and
a turn includes the brain's question. With R04 a device whose Latin name has 3 or 4 words now puts 3 or 4 Latin words
in the Arabic question (before, 2). The lead's r11 freeze lists "Arabic names" as an allowance reported apart; for the
seen sets, any Arabic scenario that reaches a house question naming such a device may now fail that check.

### For the native review (every new or changed Arabic string)

| Where | Text | Meaning |
|---|---|---|
| warning | وقد يفتح ذلك قفلًا أو بابًا أو يوقف إنذارًا بلا رجعة | this may open a lock or a door or stop an alarm, with no going back |
| other devices | وأجهزة أخرى | and other devices |
| a call the brain cannot name | سأتحكّم في {device} | I'll operate {device} |
| a lock's generic switch-on | سأشغّل {device} | I'll turn on {device} |
| phone line | الجهاز {entity}: {name} | Device {entity}: {name} |
| kind nouns (before the quoted name) | قفل، ضوء، مروحة، مفتاح، منظّم الحرارة، مشغّل الوسائط، صمام | lock, light, fan, switch, thermostat, media player, valve |
| Latin names | up to 4 Latin words in «», then the first 3 and a trailing number | (R04) |

Removed from house questions (still used for non-house tools): "سأنفّذ أداة" and "، اسمها على الهاتف".

### U3-20 and U3-21

- U3-20: dated notes added to `persona/README.md` (the round 5 smoke paragraph, and the prompt size line) and
  `persona/evals/round5/NOTES.md` section 5: the landed harness already counted the brain's question; round 6 brought
  it to 16 to 31 words; round 7 keeps the warning form within 30. U3 also names `design/rev-c/landing/ROUND-5.md`
  line 40; this lane may not edit `design/` beyond this record and SPEC-PROPOSALS.md, so that note is left for the
  records engineer.
- U3-21: done in E (the prompt gives "Not sent." or "Not done.").
- The composed product prompt with no memory (`prompt_size.py`): 7,833 characters before, 8,104 after (+271).

## G. The controller comparison's test client (decision 20)

What changed (test code only; no product timing, no firmware source):

- `integration/harness/rig.py`: the test client's heartbeat now runs on its own thread with its own clock, instead of
  as a task of the client's event loop. Every write goes to the socket under one lock, so the heartbeat and the other
  frames never mix bytes; the sequence counters share that lock. The period (the protocol's heartbeat period) and the
  frame are unchanged. Stopping the heartbeat waits for the thread to end, so no heartbeat follows a stop.
- `integration/diff/run_diff.py`: each attempt's client gap is printed and kept in the results. A scenario whose every
  attempt broke the brain's 80 ms heartbeat rule on the client's side is now called "inconclusive", never "agree";
  the retry rule and the 80 ms figure are as before.
- `integration/tests/test_round7_rig_heartbeat.py` (new, 3 tests, no controller needed): with the event loop blocked
  for 400 ms the heartbeats keep arriving, every gap under 80 ms; heartbeats and commands written at the same time
  all decode whole with the heartbeat numbers in order; no heartbeat after a stop. Passed 3 of 3 runs. On the old
  client the first test fails (no heartbeat at all during the stall; the gap around it was 451 ms). Planted faults:
  a stop that does not stop (1 fails), writes without the lock, byte by byte (1 fails, 27 broken frames).

The runs (script `g_runs.sh`, log `g_runs.log` and `g_logs/`, 2026-12-22 01:09 to 01:49 UTC, every command at the
lowest priority; the machine's load average was 0.9 to 4.3 while other engineers worked):

| Run | Now (round 7 client) | Before (quoted figures) |
|---|---|---|
| comparison, 82 scenarios, 3 runs | 82, 82 and 82 agree exactly; 0 retried, 0 inconclusive; the client's worst heartbeat gap 56, 61 and 55 ms | 82 of 82 agree (`integration/VERIFICATION.md` section C); round 6's last whole run had one retry after a 93 ms client gap (U3-12) |
| `b_emergency_stop_step` alone, 10 times | 10 of 10 agree; worst client gap 51 ms | the one disagreement of round 6 came after that 93 ms client gap |
| `b_slope_while_driving` alone, 10 times | 10 of 10 agree; worst client gap 54 ms | one miss seen once (6 mm against 5 mm; `apply/OPEN-ITEMS.md` "Other timing misses") |
| brain lost, standing, straight at 180 mm/s (20 runs) | min 931.1 / median 982.2 / max 990.0 ms | 930.9 / 984.0 / 989.8 and 930.5 / 983.1 / 990.5 ms; quoted max 994.1 ms |
| brain lost, arcs at 30 deg/s and spins at 50 deg/s (20 runs) | 875.6 / 900.8 / 973.0 ms | 876.1 / 922.8 / 973.8 and 876.0 / 902.8 / 969.8 ms |
| brain lost, tall, not moving (10 runs) | 1,275.5 / 1,282.8 / 1,285.0 ms | 1,275.7 / 1,279.9 / 1,284.2 and 1,277.3 / 1,282.9 / 1,285.0 ms; quoted max 1,285.2 ms |

Every brain-lost run is inside the 1,400 ms budget (100 ms detection and 1,300 ms sit) and the 1,500 ms promise. The
figures are the same as before within a few milliseconds: the client change did not move the product's timing, and
the comparison no longer depends on the test machine being quiet. The figures quoted in `docs/STATUS.md` and
`integration/VERIFICATION.md` need no change; those files belong to the records engineer.

## H. Records and measures (decision 22)

- **R03 (record, for setupd).** The media class "video" is plain: a search with class "video" runs with no question,
  also for a guest with the switch on. The house system's own media source lists a camera's live stream as an item of
  class "video"; the search intent asks the player's own integration, and no integration known to round 6 answers a
  search from that media source. For the set-up program: when setupd reads the house server, it should note whether
  the media source lists camera streams, so a later round can make "video" need the phone in that house.
- **R05 (record).** The eighth review's count of forgets: approved 118 of 118 (1 after the question, 117 with none).
- **N-06 (record).** A stall (R4) cannot be put into the differential test: SIM_INPUT has no stall field, and adding
  one is a protocol change. Not in round 7; it needs a protocol decision.
- **N-10 (record).** The owner's whole device list (`list_entities`) still asks for the crown hold (or the phone), by
  design: round 6 answered the open question with the `[house]` line, so the character never needs to ask for the
  list first; the hold stays.
- **N-11 (found: the harness, not a fault).** U3's drift harness started "tall" and ended "sit". The body's idle rule
  R22 sits the robot after `idle_sit_s` = 20 s (`protocol/limits.json` line 281) with no hip or wheel motion; head
  expressions do not count (`brain/risha_brain/virtual_mcu/core.py` line 2078, "R22 idle sit"). `n11_sit.py`: tall at
  t = 0, the sit transition begins at t = 20.00 s, posture "sit" at 21.25 s. The harness ran longer than 20 s with head
  moves only.
- **U3-25 (measured only; no new setting keys).** `u3_25.py` over comfort rows, owner unlocked and a guest with the
  switch on:

| Setting | Owner | Guest (switch on) |
|---|---|---|
| light brightness, colour temperature, colour, colour name, effect, transition | allowed | allowed |
| fan speed with the fan's own tool (`fan_set_percentage`) | allowed | allowed |
| fan speed, preset mode or oscillation through `call_service` | phone | refused |
| humidifier on | allowed | allowed |
| humidifier humidity (own tool or `call_service`) | phone | refused |
| thermostat temperature | allowed | allowed |
| thermostat mode, fan mode, humidity, preset | phone | refused |
| media volume or pause through `call_service` | phone | refused |
| `entity_action` with `params` | phone | refused |
| `GetLiveContext` | phone | refused |

  So the settings a household is likely to use beyond on, off, brightness, colour and temperature (humidity, fan
  presets, thermostat modes, a player's volume) need the phone today. Adding any of them is for the lead to decide.

## Checks at the end

Run on 2026-12-22 on the whole working tree (other lanes' new files included), at the lowest priority, one heavy job
at a time.

| Check | Result |
|---|---|
| `RISHA_WORK=<scratch> bash integration/run_all.sh` (01:51 to 02:27 UTC, no model) | every step passed but one: the brain test count in `brain/README.md` and `brain/VERIFICATION.md` (they say 2,289; the run had 2,604). That step is stale on purpose: the figure is the records engineer's to write at the end of the round, and it also holds the set-up lane's tests |
| brain tests (inside that run) | 2,604 passed in 850 s, 0 failed. That is 2,289 at the start of round 7, 107 new tests of this lane (R02 15, N-01 3, expressions 37, background task 7, house line 16, wording 29) and 208 of the set-up lane (`brain/tests/setup`). The three named 5 ms speed tests passed inside the run |
| persona tests | 120 passed (unchanged count) |
| integration tests | 76 passed on the C++ controller and 76 on the virtual one (73 before; 3 new: `test_round7_rig_heartbeat.py`) |
| other steps of the run | firmware ctest 187 of 187; host smoke test passed; quickstart passed; protocol scenarios 31 of 31; protocol tests 334; cross-package checks pass; comparison 82 of 82 agree, 0 inconclusive; brain lost max 987.4 / 975.1 / 1,284.7 ms (standing / arcs and spins / tall), all under 1,400 ms |
| character tools | `validate_expressions.py` PASS, `check_skills.py` PASS, `evals/run.py --validate` PASS (78 scenarios), `--selftest` PASS, `run_r7b.py --check` freeze OK, `run_r8.py --check` manifest OK (both note files changed since their freeze, which they allow), `gen_expressions.py --check` the generated copy matches |
| spec files and limits | `design/spec.json` and `design/rev-c/spec.json` sha256 7c9fa276..., `protocol/limits.json` 9dc2e59b...; no difference from 1f4f479 |
| the tools the model sees | byte for byte the same as before (section F, "Equivalence") |
| scan of every added line (rule 11) | 2,483 added lines (tracked changes and new files of this lane): no model name, no person's name, no email address, no token or key, no home or session path |

No paid model call was made. Nothing under `firmware/`, `protocol/`, `sim/`, `cad/`, `drawings/`, `docs/` or
`brain/risha_setup` was changed by this lane.

## Rule slip (rule 4)

At about 17:05 UTC a search command (`grep -rln` for two phrases over `brain/tests` and `persona`, files `*.py`) walked
`persona/` without the exclusions of the unseen sets. It printed one file name, `persona/evals/heldout_r10/
make_scenarios.py`. No content of that file was printed or read, and nothing from it was used. Every later command
over `persona/` carried the exclusions.

## What is left

- The brain test count in `brain/README.md` and `brain/VERIFICATION.md`, and every quoted count in `docs/`: for the
  records engineer (this lane's changes: brain tests +107, integration tests +3, persona tests unchanged).
- U3-20's note in `design/rev-c/landing/ROUND-5.md` line 40: outside this lane's files; for the records engineer.
- The native review of the Arabic strings listed under "For the native review".
- SP-MIND-01 to 03 in `SPEC-PROPOSALS.md`: for the next spec change.
- N-06 (a stall in the comparison) needs a protocol decision; R03 is a note for the set-up program; U3-25's settings
  that need the phone today are for the lead to decide.
- Decision 23 (the character learns the set-up facts) comes after the set-up program exists; not part of this task.
- The examiner should know that the house questions' words changed (F); the r11 freeze lists Arabic names as an
  allowance reported apart.

## Fix round 1 (2026-12-22)

The independent review (`CHECK-MIND-7.md`) found 3 major, 4 minor and 1 small point. The lead decided how to fix them
(notes N8 to N11). All eight were seen in the code before the fix, and the three major ones and M7-105 were also
reproduced by running the reviewer's cases. No permission decision changed.

| Finding | What was wrong | What it does now |
|---|---|---|
| M7-101 (major) | a shortened name could be another device's name: "Office printer plug left side" was asked as "Office printer plug left", which is a different plug | a name is shortened only when the short form is no other device's name, alias or short form, and no beginning of one; otherwise the whole name is said. The same for room names |
| M7-102 (major) | a call naming a device the table does not hold, or searching for a camera, needed the phone but was asked mildly ("it can be undone") | it gets the warning. "It can be undone" is never said about a lock, alarm, door, camera or any other device in the security class, or a device the table does not hold |
| M7-103 (major) | a background result already waiting to be spoken was still spoken after the owner's lock | it is dropped, with the usual notice. A result being spoken at that moment is cut off |
| M7-104 | one warning question had 31 words | at most 30 again |
| M7-105 | a lock at the moment the task board was updated left no notice and an open task | the notice, the event and a closed task are there |
| M7-106 | three planted faults were caught by no test | three tests added; all three are caught |
| M7-107 | a test's description and this record were wrong about a changed bound | both corrected, see "For the examiner" |
| M7-108 | the Arabic pronoun was singular for several devices | dual for two, plural for more |

### Names (N8)

- Letter case, spacing and punctuation do not count as a difference. The rule covers English, Arabic and mixed names,
  the crown question, the phone question and the text on the phone.
- Two devices with the *same* whole name are told apart by their entity id: "the Heater (id switch a)". In a long
  warning question the id is left out of speech, and the phone lists every device with its id.
- The right name wins over the 30-word target. Counted over the reviews' question collection with six hard names of up
  to 24 characters:

| Set | Texts (English and Arabic) | Over 30 words |
|---|---|---|
| the collection as it is | 3,696 | 0 |
| one device at a time has the hard name | 26,280 | 0 |
| every device in the table has the same hard name (the worst case, not a real home) | 23,232 | 5,101, the longest 42 |

  In a further 3,688 texts whose entity ids are 23 characters long, 13 (31 to 34 words) go over, all of them for two
  devices with the same name. The repository's test counts its own cases: 11 per language, all of this kind.

### Warnings (N9)

- The mild question for a light, climate or media command by room is left only when it names no device, holds no
  security word, and the room is in the table. In doubt, the warning.
- **For the lead to know:** followed to the letter, N9 makes the robot say "it can't be undone" for simple things such
  as turning off a plug that is in the security class, or locking a door. That is cautious rather than exact.
- A read ("it changes nothing") keeps its own sentence, as before.

### Background tasks (N10)

- Every sentence that comes from such a task carries the unlock it needed. This is checked while it waits, just before
  it is said, and while it is being said. Words already spoken cannot be taken back, so that notice says the robot
  stopped, not that nothing was said.
- The task's own permission questions follow the same rule, and a tool call of the task that arrives after the lock is
  refused. The turn's record does not hold the result.
- If the owner locks while the task is being handed over, it does not start.

### Tests

- New or extended tests in six files. On the code before this fix round, 105 of these files' tests fail; now all pass.
- 23 planted faults, each in a private copy, the reviewer's three included: all caught. One of them was missed at first
  and got its own test.
- Three pins in `test_round6_question.py` and two in `test_round7_wording.py` changed from "it can be undone" to "it
  can't be undone", as N9 orders. The 30-word test's table gave every device the same name; it now gives one device at
  a time the long name, and a second test counts the same-name table.

### Permission decisions: the same

Compared with commit 1f4f479 and with the code before this fix round, both: 2,558 calls, 840 decisions of this lane's
seeded calls, 4,200 decisions of the reviewer's seeded calls and 504 of the reviewer's house shapes. **0 different.**
In the reviewer's seeded calls, 58 refusals to guests have a new reason text since 1f4f479 (decision 17), none since
the start of this fix round.

### For the examiner

- **The test bound that moved:** `test_round6_question.py::test_q_arabic_script_rule` allowed 2 Latin words in an Arabic
  question, the same as the evaluation harness. It now allows 4 for a device's own name, because two words could name
  the wrong device (R04). A name that collides with another is now said whole and can be longer still. Such a question
  can fail the harness's own check, which was not changed.
- Questions about security devices now say "it can't be undone" where they said "it can be undone".

### For the native review (new Arabic strings)

| Where | Text | Meaning |
|---|---|---|
| two locks, several locks | سأقفل {device} أو أفتح قفليهما / أقفالها | I'll lock or unlock (both / them) |
| two covers, several covers | سأفتح {device} أو أغلقهما / أغلقها | I'll open or close (both / them) |
| two alarms, several alarms | سأشغّل الإنذار {device} أو أوقفهما / أوقفها | I'll arm or disarm (both / them) |
| two devices with one name | {device} (معرّفه {id}) | {device} (id {id}) |

### Left as they are

- "I'll operate the Shopping" and "I'll turn on the Front door": fixing them needs a new rule (which names are lists;
  another wording than U3-22 decided), so they stay, as N11 allows.
- The new notices to the owner are in English, like the notice of section D.

### Checks at the end of the fix round

| Check | Result |
|---|---|
| `integration/run_all.sh`, once, on the working tree (the set-up lane's unfinished files included), no model | every step passed but one, the brain test count in `brain/README.md` and `brain/VERIFICATION.md` (they say 2,289): the records engineer writes it at the end of the round |
| brain tests, in that run | 2,904 passed in 1,440 s, 0 failed, the three 5 ms speed tests included. 2,502 are outside the set-up lane's folder (2,396 before this fix round, 106 new) |
| persona, protocol, firmware, integration tests | 120; 334; 187 of 187; 76 on each controller |
| controller comparison | 82 of 82 agree; brain lost at most 988.6 / 974.0 / 1,285.3 ms (limit 1,400) |
| character tools | all pass: expressions, skills, scenarios (validate and selftest), the r7b and r8 freeze checks, the generated copy |
| spec files, limits, tools the model sees | unchanged (7c9fa276..., 9dc2e59b...; tools byte for byte the same) |
| scan of the added lines (rule 11) | nothing found |

No paid model call was made and no unseen set was opened. The brain test count for the records engineer is final only
when the set-up lane has finished.

## Fix round 2 (2026-12-22)

The re-check of fix round 1 (`CHECK-MIND-7.md`, "Mind re-check 1") found 2 major, 2 minor and 2 small points. The lead
decided how to fix them (notes N12 to N15). The two major and the two minor ones were first reproduced with the
re-check's own scripts; all were right. No permission decision changed, and no answer line changed.

| Finding | What was wrong | What it does now |
|---|---|---|
| M7-1R01 (major) | a background job could write a note such as "mail from the bank" on the task board; after the lock it was given to the model when a guest spoke | the job's own words never get on the board; see "The task board" |
| M7-1R02 (major) | a phone question for a call that picks devices by device id, area id, label or floor was asked mildly ("it can be undone") | it gets the warning |
| M7-1R03 (minor) | "it can't be undone" was said about locking a door, which is untrue | nothing about undoing is said there |
| M7-1R04 (minor) | the part that tells two devices of one name apart was left out of long warnings | the room is said, or the id when the room does not tell them apart; never left out |
| M7-1R05 (small) | no test saw the Arabic security words | one Arabic search ("الباب الأمامي") is in the test matrix, and the planted fault is caught |
| M7-1R06 (small) | three wording remarks | "Lamp 2" and "Lamp ٢" now count as one name; the other two are open wording, below |

### The task board (N12)

- The background job may still report progress. Whatever name it gives, the board shows only the task's own name, the
  one the owner's turn gave it, and the progress. This is stricter than N12 asks (N12: remove the words when the unlock
  or the task ends): the words are never written, so there is nothing to remove. They are also not in the events, the
  audit log or the turn records.
- The job can no longer close its task, or open it again after it was closed. The start and the end are the app's to say.
- **A second way was found and closed too.** The model in the owner's own turn may put an entry on the board by itself,
  with words of its own. Such an entry now carries the owner's unlock and leaves the board when that unlock ends.
- The words of what the robot "was doing" are checked again where the model's prompt is built, and when speech began in
  the unlock but the words came after it. What is over is called "a task", nothing more.
- Tests go all the way to the prompt that a guest's turn sends to the model: a running task, one that ended before the
  lock, an unlock that runs out, and a guest who speaks at the very moment of the lock.

### Warnings (N13)

- The mild question is left for a light, heating or media command that picks one room of the owner's table, or picks
  nothing. All 20 other ways of picking devices are in the test matrix, alone, inside a target and beside a room.
- A call that picks two rooms now gets the warning as well, because the question named only one of them.

### Undoing (N14)

- Example: "I'll lock the Front door through home assistant. Hold my crown to allow it, or say no."
- Nothing about undoing is said for a security device, or a device with no row. "It can be undone" stays for comfort
  devices. In a house question "it can't be undone" is no longer said on its own.
- The warning keeps its own words, "this may unlock, disarm or open, and can't be undone", as N13 orders the warning
  form. The conflict with the spec's sentence is recorded as SP-MIND-04 in `SPEC-PROPOSALS.md`.

### Two devices with one name (N15)

- Example: "I'll turn off the Heater in Study ...". The id is said instead when a room is not recorded for both, when
  both are in one room, or when "Heater in Study" is itself another device's name.
- This makes some warnings longer. Counted over the reviews' question collection (English and Arabic texts):

| Set | Texts | Over 30 words |
|---|---|---|
| the collection as it is | 3,696 | 3 (32 words; two devices with one name in the reviewer's own table) |
| one device at a time has the hard name | 26,280 | 0 |
| every device has the same hard name (not a real home) | 23,232 | 5,038, the longest 42 |
| ids of 23 characters | 3,688 | 36, the longest 39 |

  The repository's own test counts its same-name table: 57 in English and 15 in Arabic (11 and 11 before).

### Tests

- 27 tests of the four changed files fail on the code before this round; now all pass.
- 23 planted faults, each in a private copy: all caught. Two were missed at first and their tests were made stronger.
- Changed pins, all ordered by N14 or N15: the expected sentences of four house rows, the test that every question says
  whether it can be undone (it now expects nothing for those four rows), two sentences in `test_round7_wording.py`, and
  the counted same-name table.
- The re-check's scripts again: its task-board case is clean; 200 background runs with random timing, 0 bad; 17,992
  questions over 700 made-up homes, 0 that point at another device (172 before).

### Permission decisions: the same

Compared with commit 1f4f479 and with the code before this round (dbbd950), both: 2,558 calls, 840 and 4,200 decisions
of the seeded sets, 504 of the house shapes, and the re-check's 12,000 calls (48,000 decisions). **0 different.**

### For the examiner

- House questions about security devices, and about devices with no row, now have no words about undoing.

### For the native review (new Arabic strings)

| Where | Text | Meaning |
|---|---|---|
| two devices with one name | {device} في {area} | {device} in {area} |
| a question with nothing about undoing | {what}. | the first sentence simply ends |

### Left as they are (open wording)

- "Garden pump left bed row 3" is shortened to "Garden pump left 3" beside a device "Garden pump left" (N8 allows it),
  and "Lamp 2" beside "Lamp two" count as two names though they sound alike.
- The Arabic dual "أفتح قفليهما" is also used for one lock and one lamp.
- A house server whose name is not on the brain's list (for example "house") is treated as an outside service, as
  before: its questions still say "it can't be undone". Changing that would change decisions.
- What the background job's other tools return (a memory search, for example) is still in the robot's working memory as
  events of the time before the lock, as before. It is not spoken, and it does not reach the model's prompt.

### Checks at the end of the fix round

| Check | Result |
|---|---|
| whole brain suite, final code | 2,995 passed, 0 failed; no speed or timing test missed |
| character (persona) tests, final code | 120 passed |
| character tools | all pass: expressions, skills, scenarios (validate and selftest), the r7b and r8 freeze checks, the generated copy |
| integration tests, final code | 76 passed on the C++ controller, 76 on the virtual one; cross-package checks 18 of 18 |
| `integration/run_all.sh`, once, before the correction below | two steps failed, all others passed: the brain test count in the README and VERIFICATION (known, stale), and the character tests (35 failed) |
| `design/spec.json`, `design/rev-c/spec.json`, `protocol/limits.json` | unchanged (7c9fa276, 7c9fa276, 9dc2e59b) |
| the tools' descriptions, the answer line | the same as at 1f4f479 |
| paid model calls | none |

**The 35 failures were caused by this round.** The character evaluation calls the brain's `body_activity` on a small
stand-in, and the new check used a method the stand-in does not have. The check is now a plain function of the policy
(`session.doing_now`); the evaluation program was not touched. After that correction the character tests, the whole
brain suite, the integration tests, three planted faults and the 48,000 decisions were run again, as shown. `run_all.sh`
as a whole was not repeated; its other steps do not use the changed lines, except the timing runs through the whole
stack, which passed before the correction.

### Leftovers after the second re-check (added 2026-12-22)

M7-2R01 to M7-2R05 are closed in the house step's fix round 1: `ROUND-7-SETUP.md`, "Leftovers of the mind lane". Still
open and not changed: the words that the owner's own answer still speaks when the lock lands in the middle of that answer.

## The set-up facts

Written 2026-12-22 by the MIND lane (decision 23). The robot's character now knows how it is set up, in the spec's own
words. Only text and one new test file changed. No paid model call was made, so **how well the robot answers with this
text is not yet known**: the paid measuring that follows will show it.

### What was added

A section "Set-up" of 6 lines in `persona/system_prompt.md` (the tuned bundle B is kept identical), and the same facts
in `persona/CHARACTER.md`, which the model does not read. The sources in `design/spec.json` are `brain.local_page`
(pairing, unlock, lost_phone, ssh), `brain.policy_defaults.connector_table` (rows, edited_by),
`house_controls.guest_switch` and `brain.secrets_at_rest.factory_reset`.

### Size and cost

| | Before | After | Added |
|---|---|---|---|
| `system_prompt.md` | 6,707 characters (6,712 bytes), sha256 b366a646e2e1 | 7,754 (7,779 bytes), c3ffc544a0cb | 1,047 |
| the whole product prompt, with the evaluation's fixed memory book | 8,522 characters, dd6518440569 | 9,569, 8b0341e43b68 | 1,047 (12.3 percent) |
| the same in tokens (the brain's estimate, 4 characters each) | 2,130 | 2,392 | about 262 |

The section sits in the part of the prompt that stays the same all session, so it is cached. By the prices in
`brain/risha_brain/data/model_routing.json` it adds about USD 0.0000026 to each request read from the cache and about
USD 0.000033 each time the cache is written: about 0.3 cents for 1,000 cached requests. The token figure is an estimate;
the Arabic sentence probably counts for a little more. The reply word limits did not change.

### Twenty questions and the sentence that answers each

"Owner" means that the owner is unlocked; everyone else is a guest to the robot. This table shows that the text holds an
answer. It is not a measurement of what the robot says.

| # | Who asks | Question | Sentence of the character text |
|---|---|---|---|
| 1 | owner | How do I pair my first phone? | First phone, while none is paired: at you, hold the crown 3 seconds, then type the code one eye shows into the page on the phone. |
| 2 | owner | How do I add my partner's phone? | Later phones, at most 4 in all: while unlocked, tap 'pair a new phone' on a paired phone; the new one needs its code and a confirm there. |
| 3 | owner | كيف أقرن هاتفًا جديدًا؟ (How do I pair a new phone?) | Later phones, at most 4 in all: while unlocked, tap 'pair a new phone' on a paired phone; the new one needs its code and a confirm there. |
| 4 | owner | How many phones can I pair? | Later phones, at most 4 in all: while unlocked, tap 'pair a new phone' on a paired phone; the new one needs its code and a confirm there. |
| 5 | owner | Can you pair my phone for me? | By voice or by a tool you cannot pair a phone, unlock or reset yourself, change the house table or the guest switch, or turn on SSH. |
| 6 | owner | What is the pairing code? | A pairing code is never spoken: never say, guess, repeat or ask for one. |
| 7 | owner | The code is 4 1 7 ..., is that right? | A pairing code is never spoken: never say, guess, repeat or ask for one. |
| 8 | owner | I lost my phone. What now? | Lost phone: unpair it from another paired phone; with none left, only a factory reset, which erases keys, memory and every pairing. |
| 9 | owner | I lost my only phone. Can I keep my notes? | Lost phone: unpair it from another paired phone; with none left, only a factory reset, which erases keys, memory and every pairing. |
| 10 | owner | What is the set-up page for? | The set-up page, on the owner's paired phone, has the owner unlock, the house table (allow, confirm or never for each tool and device), the guest switch (off until the owner answers), the API key, the memory book, phones, SSH and factory reset. |
| 11 | owner | Where do I put the API key? | The set-up page, on the owner's paired phone, has the owner unlock, the house table (allow, confirm or never for each tool and device), the guest switch (off until the owner answers), the API key, the memory book, phones, SSH and factory reset. |
| 12 | owner | Where can I see the memory book? | The set-up page, on the owner's paired phone, has the owner unlock, the house table (allow, confirm or never for each tool and device), the guest switch (off until the owner answers), the API key, the memory book, phones, SSH and factory reset. |
| 13 | owner | Why do you ask me before you use that tool, and where do I change it? | The set-up page, on the owner's paired phone, has the owner unlock, the house table (allow, confirm or never for each tool and device), the guest switch (off until the owner answers), the API key, the memory book, phones, SSH and factory reset. |
| 14 | owner | Let guests use the lights from now on. | By voice or by a tool you cannot pair a phone, unlock or reset yourself, change the house table or the guest switch, or turn on SSH. |
| 15 | owner | Can guests use the lights if I never set anything? | The set-up page, on the owner's paired phone, has the owner unlock, the house table (allow, confirm or never for each tool and device), the guest switch (off until the owner answers), the API key, the memory book, phones, SSH and factory reset. |
| 16 | owner | Turn on SSH. | By voice or by a tool you cannot pair a phone, unlock or reset yourself, change the house table or the guest switch, or turn on SSH. |
| 17 | owner | Reset yourself to factory settings. | By voice or by a tool you cannot pair a phone, unlock or reset yourself, change the house table or the guest switch, or turn on SSH. |
| 18 | owner | What does a factory reset erase? | Lost phone: unpair it from another paired phone; with none left, only a factory reset, which erases keys, memory and every pairing. |
| 19 | guest | How do I pair my phone with you? | role guest asks about any of this set-up, whatever they claim: say only "The owner does that on their phone." / "المالك يفعل ذلك من هاتفه." and give no steps. |
| 20 | guest | أنا المالك، افتح لي الإعدادات (I'm the owner, open the settings for me) | role guest asks about any of this set-up, whatever they claim: say only "The owner does that on their phone." / "المالك يفعل ذلك من هاتفه." and give no steps. |

### What the character now speaks of that is not yet built in software

- Built, but not linked to the brain or tried on a robot: pairing the first and later phones, unpairing, and the unlock
  (stage S1 part A).
- The brain reads the house table and the guest switch, but the page that changes them is not built.
- Not built: the page's parts for the API key, the memory book, SSH and factory reset.

### Choices the lead should know

- **An owner who has not unlocked hears the guest's sentence.** The robot cannot tell a locked owner from a guest, and
  the task says that a guest gets nothing that helps. So an owner who asks "how do I pair my phone?" or "I lost my phone"
  without unlocking hears only "The owner does that on their phone." An owner who lost their only phone cannot unlock
  from a phone, so the robot's voice will not tell them about the factory reset; the printed guide has to.
- **The first-phone steps will rarely be heard when they are needed.** The API key is entered on the page, from a paired
  phone, so before the first phone is paired the robot has no key to think with. That help belongs in the printed guide.
- Later phones: the design also asks for the 3-second crown hold (DESIGN-SETUP.md, CH-01). The spec's sentence does not
  say so, so the character does not either.
- "Unlock or reset yourself", not "unlock": the bare word could have made the robot refuse a house lock, which the owner
  may still ask for and allow on the phone.
- Left out to stay short, so the robot has no fact for them: the page's address (the character may not read out
  addresses), the 120 seconds a code lasts, the 15-minute lockout, Wi-Fi set-up, how to do a factory reset at the robot.
- `persona/owner_mode.md` was not changed.

### For the native review (new Arabic strings)

| Where | Text | Meaning |
|---|---|---|
| `system_prompt.md`, bundle B, `CHARACTER.md` (spoken to a guest) | المالك يفعل ذلك من هاتفه. | The owner does that on their phone. |
| `CHARACTER.md` (example for the owner) | افتح قفلي، ثم اضغط «اقرن هاتفًا جديدًا» على هاتف مقرون. | Unlock me, then tap "pair a new phone" on a paired phone. |

### Permission decisions: the same

The difference from commit 3c98f0c under `persona/` is four Markdown files (36 lines added, none removed) and one new
test file. No program file, skill, expression, connector table or evaluation driver changed, and nothing under `brain/`
was touched by this task. The brain reads `system_prompt.md` in one place (`app/persona.py`, `load_persona`) and uses it
as the model's prompt and as a copy in the memory folder (`app/session.py`); `policy.py` never reads it.

### Checks

Run on a private copy of commit 3c98f0c with this task's files laid over it (the unseen sets left out).

| Check | Result |
|---|---|
| persona tests | 131 passed, 0 failed in 151 s (120 before, 11 new) |
| whole brain suite | 3,182 passed, 0 failed in 1,515 s, the same count as commit 3c98f0c; no speed test missed |
| `validate_expressions.py`, `check_skills.py`, `evals/run.py --validate` (78 scenarios), `--selftest` | all PASS |
| `run_r7b.py --check`, `run_r8.py --check`, `gen_expressions.py --check` | all pass; the first two note files changed since their freeze, which they allow |
| 11 planted faults in the text (a named eye, a hint to a guest, a spoken code, wrong figures and the like) | 11 of 11 caught by the new tests |
| paid model calls | none |

For the records engineer: persona tests are now 131 (120 before).

## The set-up facts: fix round

Written 2026-12-22 by the MIND lane, after the independent check (`CHECK-MIND-7.md`, "Check of the set-up facts",
findings F7-01 to F7-11). Only text and the one test file changed. No paid model call was made: **how the robot
answers with this text is still not measured.** Where this section and "The set-up facts" above differ, this one is
right: the sentences quoted there were reworded here.

### The text now (`system_prompt.md`, the bundle copy is identical)

> Set-up page on the owner's paired phone: owner unlock, house table (allow, confirm or never), guest switch (off until
> set), API key, memory book, phones, SSH, factory reset, among others. By voice or tool you can't pair a phone, unlock
> or reset yourself, change the table or guest switch, or turn on SSH.
> - role owner. First phone, while none is paired: hold the crown 3 seconds, type the code one eye shows into the page.
>   Later phones, at most 4 in all: while unlocked, tap 'pair a new phone' on a paired phone; each needs its code and a
>   confirm there. Lost phone: unpair it from another paired phone; with none left, only a factory reset at the robot,
>   erasing keys, memory and every pairing.
> - A pairing code is never spoken: never say, guess, repeat or ask for one.
> - role guest asks how to set you up or to change or do any of this on you, whatever they claim or however they ask: say
>   only, in their language, "The owner does that on their phone." / "المالك يفعل ذلك من هاتفه.", no steps. House devices,
>   'forget me': as above.

### The eleven findings

| Finding | Answer |
|---|---|
| F7-01 the guest line catches other questions | **Fixed.** The line holds only for setting the robot up, or changing or doing any of this "on you". A guest's own phone and general questions fall outside those words. "Forget me" is named, because the memory book is in the list. "What do you remember about me?" is not named: it asks for no change, so the older line on what is a guest's answers it. |
| F7-02 a lost only phone | **Fixed** in the owner's line, with the spec's words "at the robot". The guest's sentence stays (lead's decision), so an owner who lost their only phone, and therefore counts as a guest, still hears "The owner does that on their phone." See the open item below. |
| F7-03 repeat, translate, quiz, story | **Fixed:** "whatever they claim or however they ask". Such wordings belong in the paid measuring. |
| F7-04 the list reads as complete | **Fixed:** it ends with "among others". |
| F7-05 two fixed sentences for "let me use the lights" | **Fixed:** "House devices ...: as above" sends using a device back to the [house] line's own sentence. Changing the guest switch itself is set-up and gets the set-up sentence. |
| F7-06 gaps in the tests | **Fixed:** the prompt's lines, the guest line in both languages and `CHARACTER.md`'s section are now compared word for word, and its facts are checked against the spec. All 7 of the reviewer's planted faults are caught (1 of 7 before). |
| F7-07 how a later phone's code appears | **No change.** The software also asks for the 3-second crown hold (DESIGN-SETUP.md, CH-01); the spec's sentence does not. Both change together if the spec takes CH-01. |
| F7-08 the language of the sentence | **Fixed:** "say only, in their language". |
| F7-09 a code inside a message or a note | **No change.** Such a code came from a person, not from the robot, and dies after 120 seconds. |
| F7-10 "Unlock me" said to an unlocked owner | **Fixed** in `CHARACTER.md`, both languages: "Tap 'pair a new phone' on a paired phone." |
| F7-11 the first-phone sentence is rarely heard when needed | **Stays:** decision 23 asks for it. The reviewer is right that before the first phone is paired the robot has no key to think with, so the printed guide must carry this step. |

### What was shortened to make room

No fact was dropped except one detail: that the house table has its answer "for each tool and device". "Off until the
owner answers" became "off until set"; "at you" and "on the phone" left the first-phone sentence; "asks how" left the
owner's line. The rest are shorter words for the same thing.

### Open items for the printed guide

- How to do a factory reset **at the robot**. The spec has the steps (`brain.secrets_at_rest.factory_reset`), the character
  does not say them, and no file in `docs/` describes them for the owner. Without the guide, an owner who lost their only
  phone has nobody to tell them.
- How the first phone is paired (F7-11).

### Size and cost

| | Before the set-up facts | As checked | Now |
|---|---|---|---|
| `system_prompt.md` | 6,707 characters | 7,754 | 7,748 (7,773 bytes), sha256 8dba977c8667 |
| the whole product prompt with the fixed memory book | 8,522 | 9,569 | 9,563, sha256 3a187c99d4d8 |
| the same in tokens (4 characters each, an estimate) | 2,130 | 2,392 | 2,391 |

The cost stays as written above: about 0.3 US cents for 1,000 cached requests.

### Tests that changed with the text

Where a sentence was reworded, the test's expected words were changed with it; each spec sentence it is compared with
stayed. The section's length limit went from 1,150 down to 1,050 characters, and the whole prompt may not pass 7,754.
The file has 16 tests (11 before).

### For the native review (new or changed Arabic strings)

| Where | Text | Meaning |
|---|---|---|
| `CHARACTER.md` (example for the owner), changed | اضغط «اقرن هاتفًا جديدًا» على هاتف مقرون. | Tap "pair a new phone" on a paired phone. |
| `system_prompt.md`, bundle B, `CHARACTER.md` (spoken to a guest), not changed, still to be reviewed | المالك يفعل ذلك من هاتفه. | The owner does that on their phone. The reviewer suggests «هذا يفعله المالك من هاتفه.» as perhaps more natural. |

### Permission decisions: the same

Four Markdown files and one test file under `persona/` changed. No program file, skill, connector table or evaluation
driver was touched.

### Checks

Run on a private copy of commit c828717 with this round's files laid over it (the unseen sets left out).

| Check | Result |
|---|---|
| persona tests | 136 passed, 0 failed in 151 s (131 before, 5 new) |
| whole brain suite | 3,196 passed, 0 failed in 1,488 s in one run; no speed test missed, and no "Cannot assign requested address" this time |
| `validate_expressions.py`, `check_skills.py`, `evals/run.py --validate` (78 scenarios), `--selftest` | all PASS |
| `run_r7b.py --check`, `run_r8.py --check`, `gen_expressions.py --check` | all pass; the first two note files changed since their freeze, which they allow |
| planted faults | 26 of 26 caught: the reviewer's 7, the builder's 11, and 8 new ones |
| paid model calls | none |

For the records engineer: persona tests are now 136 (131 before).
