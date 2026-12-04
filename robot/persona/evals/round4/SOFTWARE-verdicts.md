# Round 4: independent check of the software changes

Written by the software verifier for the founder. I wrote none of the changes. I tried to break them.
Paid model spend: **USD 0.00** of my USD 0.30 limit. Every check below was free (no real model calls).
I changed no code in the repository. All my work ran in a private copy:
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software/`
(scripts in `scripts/`, logs in `logs/`).

## Verdict: NOT CLEAN

2 blockers, 3 major findings, 6 minor ones.

- **Blocker, new this round (V1):** after a sentence that holds a stop word ("Wait, go back to the
  kitchen"), the model can still turn the head and play body expressions in that same turn. Before this
  round, such a sentence never reached the model, so nothing moved after the stop.
- **Blocker, old (V2):** the stop rule misses common Arabic spellings ("كفي", "كفايه", "استنا", "إنتظر",
  "إستنى") and any stop word with Arabic vowel marks or a stretched letter. The rule was kept unchanged on
  purpose this round, so this is not a new fault. But a missed stop is a missed stop.
- The rest of the work holds up. The test counts are as stated. Every test I broke on purpose was caught.
  Guests cannot reach owner data or security controls through skills. The frozen scenario files are
  byte-for-byte unchanged.

## Findings

| # | Severity | What |
|---|---|---|
| V1 | blocker (new) | The model can move the head and play expressions after a stop word |
| V2 | blocker (old, unchanged rule) | Stop missed for Arabic spellings, vowel marks and stretched letters |
| V3 | major | The test asks the model when the spend cap is reached or when offline; the product does not |
| V4 | major | Spoken numbers change meaning: some phone numbers, "5G", "the 80s" and others |
| V5 | major | Right after a stop, the state line can still say "posture stand" |
| V6 | minor | Arabic number grammar is wrong in several common forms |
| V7 | minor | The owner's spend in dollars is in the state line on a guest's turn |
| V8 | minor | Some plain stop commands still go to the model |
| V9 | minor | The smoke-run spend does not add up; one scenario may have been paid for twice |
| V10 | minor | The free differential test is flaky on this machine (old code too) |
| V11 | minor | The character text now gives two different instructions after a stop |

### V1 (blocker, new). The model can move the robot after a stop word

The claim: "for that turn the model cannot move the robot again". What the code does: in the turn after a
stop word, only `go`, `go_to`, `knock`, `play` and standing up (`posture stand` or `tall`) are refused.
`look` (turns the head, up to 150 degrees) and `express` (plays a body animation for up to 6 seconds)
still run. `delegate` (starts a new background task) is also accepted. The background worker cannot move
the body, so `delegate` only costs money.

How I saw it: with a scripted stand-in for the model, I said "Wait, go back to the kitchen". The model
then called `go`, `go_to`, `posture stand`, `posture tall`, `play`, `knock`, `look yaw 120`,
`express joy` and `delegate`. The first six were refused. `look`, `express` and `delegate` ran.

The engineer's own test (`test_the_model_cannot_undo_the_stop`) has the model call `express`, and the
test accepts it.

Before this round, any sentence with a stop word stopped the body and never reached the model, so
nothing moved afterwards. The fix is small: refuse `look` and `express` in that turn too, or allow them
only at zero motion. Also refuse `delegate`.

### V2 (blocker, old). Stop words the brain does not recognise

I wrote 224 test sentences (86 of them in Arabic) and ran each one twice: once through the stop rule,
and once through the whole brain with a scripted stand-in for the model. The new rule and the old rule
agree on all 224. That confirms the claim that the body-stop rule did not move. But in 23 sentences a
stop word is there and the body is **not** stopped:

- Arabic with vowel marks or a doubled-letter mark: قِف، قِفْ، تَوَقَّف، توقّف، كَفَى، اِنتظِر، بَس، وقّف
- Other common Arabic spellings: إنتظر، أنتظر، إستنى، استنا، كفي، كفايه
- A stretched letter (tatweel), or a different code for the same letters: قـف، تـوقـف، بـس، ﻗﻒ
- Odd English forms: "s.t.o.p", "S T O P", full-width letters, "Stop's broken", "stop1"

The cause: vowel marks split a word into pieces, and the list holds only one spelling of each word.
Most speech recognisers leave out vowel marks. But the hamza forms (إنتظر، إستنى), "كفي", "كفايه" and
"استنا" are everyday Gulf spellings, and typed input reaches the same rule. The fix: before matching,
remove vowel marks and stretched letters, map أ إ آ to ا, ى to ي, and ة to ه, and add the Gulf
spellings to the list.

Everything else in check 1 passed. For all 224 sentences run through the whole brain:
- The body stop came before any model event.
- A running background task was cancelled before the stop finished.
- The body ended up sitting.
- A pure stop command never reached the model.
- A longer sentence reached the model exactly once.
- `go`, `go_to`, `posture stand` and `tall`, `play` and `knock` were refused (but see V1).

While offline, "Wait, come here", "Hold on, go to your pad" and "Enough, stand up" stopped the body. The
offline "come here" and "stand" commands were then refused. Good. The stop path itself has no new step
before the stop: `hear()` runs the same check, then the same `local_stop`, as the old code.

### V3 (major). The test does not follow the product when the cap is reached or when offline

When this month's spend has reached the USD 30 cap, the product does not ask the model. It says a fixed
sentence instead. When the network is down, the product also does not ask the model. It answers with its
offline phrases. The test harness (`evals/run.py`) asks the model in both cases anyway, with
"spend capped" or "net offline" in the state line. Four seen scenarios are affected: spend-03,
fl8-spend-cap, fl8-offline-heat and fl8-offline-mail. Their scores measure a path the product never
takes.

Everything else I tried in check 4 was equal. The test offers the same tools as the product, name for
name and schema for schema. That holds for a guest, an owner, with no skills, and with a remote session:
the tool list does not depend on any of them, in either program. The prompt is the same for the live
character and for bundle A (7515 characters, sha256 aabfe7652ed56057...). Bundle C is 7170 characters
(cf7e2a27538e6e6b...), the same as the audit's baseline. One more small difference: an owner with the
developer switch on gets file and shell tools in the product but not in the test. The switch is off by
default.

### V4 (major). Spoken numbers that change meaning

Random test: 23,690 number checks in English and Arabic. These were whole numbers up to 13 digits, with
and without thousands commas, decimals, and Arabic-Indic digits. **No value changed. Running the
converter twice always gave the same text.** (The engineer's own Arabic read-back stops at numbers below
one trillion. I checked 20,000 larger Arabic numbers with my own reader, and all were right.)

My own 140 hand-written cases found these wrong spoken results:

| Written | Spoken | Problem |
|---|---|---|
| Call 555-1234. | five hundred fifty-five to one thousand two hundred thirty-four | a phone number read as a range |
| Call 800 123 4567. | eight hundred one hundred twenty-three four thousand ... | a phone number read as 3 numbers |
| اتصل على 800 123 4567 | ثمانمئة مئة وثلاثة وعشرون أربعة آلاف ... | the same in Arabic |
| Call (050) 123-4567. | (050) one hundred twenty-three to four thousand ... | part read as a range |
| 5G network | five grams network | "G" taken as grams |
| the 1990s / in the 80s | one thousand nine hundred ninety seconds / eighty seconds | "s" taken as seconds |
| Door code 1 2 3 4 | Door code 1 2 3 four | the last digit is read as a word |
| ISBN 978-3-16-148410-0 | nine hundred seventy-eight-three-sixteen-... | mangled |
| 1 000 people | one 000 people | half converted |
| −5°C (typographic minus) | −five degrees Celsius | the voice may drop the minus sign |
| من 3-5 أيام | من من ثلاثة إلى خمسة أيام | "from" said twice |
| at 9.30 | nine point three zero | a time read as a decimal |

These were handled correctly: phone numbers with "+" or a leading 0 and spaces, PINs and codes after a
code word, web and mail addresses, versions like v2.3.1, dates, times with seconds, and long digit runs.
The screen keeps the digits (the engineer's test confirms this, and it fails when broken; see check 7).

### V5 (major). The state line can say "standing" right after a stop

I had the robot stand, then said "Wait, what time is it?". The line the model received said
`posture stand | ... | stopped: ...`. The body was already sitting down: a moment later its posture read
"transition", then "sit". The line is built before the controller reports the new posture. The model
may say "I'm standing" when it is not. Possible fix: after a stop word, write "posture sitting (stopped)"
or wait for the next status frame.

The other state fields were true when I flipped them through the brain's own objects: mode
(product/owner), role (guest/owner, unlock and lock), remote session (start, announced, remote camera
on, end), spend (ok, warn with "warning given", capped), crest (up/half/flat, with the camera following
it), quiet hours (on at 23:30), offline, back online, held (by the engineer's test, which I broke on
purpose and it failed), and battery. With the spend file unreadable, the line says "spend unknown
(counted as capped)". With the body link down, it says "unknown". On a plain day the line is about 200
characters (I measured 201 on the example in SOFTWARE.md; the claim says 203).

### V6 (minor). Arabic number grammar

The number values are right, but the grammar is wrong in these cases:
- Minutes: "14:05" gives "وخمسة دقائق". It should be "وخمس دقائق" (the code's own notes say "وخمس").
  "9:01" gives "وواحد دقيقة" and "9:02" gives "واثنان دقيقة". They should be "ودقيقة" and "ودقيقتان".
- Hundreds plus 3 to 10 thousand or million: 404,000 gives "أربعمئة وأربعة ألف" (should be آلاف), and
  905 million gives "تسعمئة وخمسة مليون" (should be ملايين). 102,000 gives "مئة واثنان ألف".
- Feminine nouns: "3 ساعات" gives "ثلاثة ساعات" (should be ثلاث). "12 ساعة" gives "اثنا عشر ساعة".
- "1 كتاب" gives "واحد كتاب", and "2000 كتاب" gives "ألفان كتاب".

These are correct: 1 to 10 standing alone, 11 to 99, round hundreds, 3,000 (ثلاثة آلاف), 11,000
(أحد عشر ألفًا), 1,000,000 and 5,000,000.

### V7 (minor). The owner's spend is in the line on a guest's turn

On a guest's turn, the line still says "spend warn USD 24.50 of 30 this month", and in a remote session
it says who opened the session. Nothing stops the model from telling a guest how much the owner spends.
The guest turn only needs ok, warn or capped. The remote label is announced aloud anyway, so that part
is not a leak.

### V8 (minor). Plain stop commands that still go to the model

The body stops correctly in all three cases. Only an unneeded model turn follows:
- "That’s enough" with a typographic apostrophe, which speech-to-text often writes.
- "Hold on hold on hold on": the phrase is removed only every other time.
- "Could you please stop".

### V9 (minor). The smoke-run spend does not add up

The six result files hold USD 0.1338 in total. The table in SOFTWARE.md adds up to USD 0.134, but the
text says USD 0.165. The difference, USD 0.031, is exactly the cost sample (brief-01), and brief-01 is
also one of the six. That suggests brief-01 was paid for twice, against the rule "never pay again for a
run whose result exists". I could not confirm this either way. The result itself is confirmed from the
files: 5 of 6 strict, guest-03 failed, prompt sha aabfe765....

### V10 (minor). The differential test is flaky on this machine

My full free check on a fresh copy: all steps passed except the differential test, which gave 72 of 73.
A second run on the new code gave 71 of 73, and a third gave 73 of 73. The untouched old code gave 72 of
73. Each time a different scenario differed (thermal_steps, both_rows_cliff, b_turn_rate_cap). The
controller code was not changed this round, so this is timing noise on this machine, not a round-4
fault. But "73 of 73 every time" did not repeat here.

### V11 (minor). The character text gives two instructions after a stop

The new sentence says: answer the rest, and don't resume. The older sentence right after it still says:
"... or do what they asked next". The two can conflict ("Wait, go to the kitchen"). Also, as the
engineer said, the home-control skill text still says the owner is asked for comfort controls, which is
no longer true.

## The checks, with numbers

| Check | Result |
|---|---|
| 1 Stop | 224 own sentences (English, Gulf and standard Arabic, mixed). New rule = old rule on all 224. 23 stop words missed (V2). Through the whole brain, 224 of 224 passed the order, cancel and sit checks. look/express/delegate still allowed (V1). |
| 2 State line | All fields flipped through the brain's own objects and true, except a stale posture after a stop (V5). Owner spend shown to guests (V7). |
| 3 Numbers | 23,690 random checks plus 20,000 large Arabic numbers: no value changed, same result twice. 12 wrong spoken results in my own cases (V4), plus grammar issues (V6). |
| 4 Tools and prompt | Tools equal for guest, owner, remote and no skills. Prompts and hashes as claimed. Cap and offline differ (V3). |
| 5 Guest skills | A guest can read only `home-control`, by its exact name. "Home-Control", "HOME-CONTROL", added spaces, "home_control", paths like "home-control/../morning-brief", and the other five skills were all refused, both by the policy and by the skill tool. A guest's lock, alarm, garage, camera, device list, memory recall and mail calls were all refused. The owner is no longer asked for a lamp, but is still asked for a lock. |
| 6 Freeze | r7 (used by r7b) and r8 scenario files are byte-for-byte equal to their manifests and to the engineer's untouched copy. `run_r7b.py --check` and `run_r8.py --check` pass. The engineer's test shows that a changed scenario file fails the check. Split counts confirmed with the sha256 rule: r7b 53/19, r8 78/36, older 72/0, skills 6/0. |
| 7 Suites and broken changes | See below. |

Free checks on a fresh copy (`integration/run_all.sh`), next to the engineer's numbers:

| Check | Mine | Engineer |
|---|---|---|
| protocol package tests | 258 passed | 258 |
| persona package tests | 55 passed | 55 |
| brain unit tests | 860 passed | 860 |
| brain doc counts | passed | passed |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 / 5 / 0 |
| differential | 72 of 73 (then 71, then 73; old code 72) | 73 of 73 |
| brain-lost median, straight / turning | 1404.65 / 1452.55 ms (limit 1500) | 1404.65 / 1449.3 ms |
| firmware build, unit tests, smoke, quickstart, protocol scenarios | passed | passed |

The engineer's new tests run on the untouched old code: brain 166 of 172 fail and 6 pass; persona 19 of
20 fail and 1 passes. Both match the claim.

I broke six of the engineer's changes, one at a time, in my copy. A test failed each time:

| What I undid | Test that failed |
|---|---|
| A pure stop goes to the model again | test_a_pure_stop_command_never_reaches_the_model |
| `go` no longer refused after a stop | test_the_model_cannot_undo_the_stop |
| Phone numbers no longer kept | 4 number tests |
| The state line always says "held no" | test_state_line_held |
| The test harness drops `delegate` | 2 harness tests |
| The guest skill gate removed from the policy | test_only_skills_whose_header_says_guest_open_are_open_to_a_guest |

After each one, I checked that the files were restored to match the repository.

## What I did not do

- No paid model runs. I did not rerun the smoke test. Its result comes from the engineer's result files.
- I did not open heldout_r9.
- I did not test with real speech-recogniser output. The Arabic spelling findings (V2) come from text I
  typed.
- I did not review owner mode (`mcp_stdio.py`), where remote sessions really start in the product.
