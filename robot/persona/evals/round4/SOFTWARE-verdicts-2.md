# Round 4 software: second independent check, after the fix round

Written for the founder. I wrote none of the code checked here, and I changed no code.
Paid model spend: **USD 0.00** of the USD 0.20 limit. Every check was free: my own scripts drove the robot's
brain with a stand-in for the model, on the virtual controller.

My scripts and logs are in
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-2/`
(`scripts/`, `logs/`). "Old code" means the code as it was before the fix round (the fixer's untouched copy,
copied again into my folder). "New code" means a fresh copy of the repository, taken when I started.

## Verdict: NOT CLEAN

The fixes are real. All 11 earlier problems (V1 to V11) are fixed or honestly reported as not fixed. I checked
each one with my own tests, not the fixer's. But I found **one blocker**: the robot misses a stop when it is
spoken to in Arabic as a woman or a group ("قفي", "توقفي", "انتظري", "توقفوا"). This is an old fault. The
fix round did not cause it, but it did not cover it either. In my test the robot drove on for about 0.8 m
after "توقفي" ("stop", said to a woman). The robot's own character file shows people talking to Risha in
the feminine form ("إنتي", "انزلي", "تعالي"), so people will say these words.

## The earlier findings, one by one

| # | Was | What I did | Old code | New code | Status |
|---|---|---|---|---|---|
| V1 | blocker | After "Wait, go back to the kitchen", a stand-in model tried every body tool, then `delegate` (`scripts/stop_turn.py`) | Head turn, tail and body animation, **tuck**, the ticking-tail task tool and a new background task were all allowed. The body really moved: head to 140 degrees, tail wagging, tuck. | Everything is refused except sit, photo, hear direction, light, eye display, status and places. The only move was the sit. Same result for a guest, in Arabic ("بس، تعال هنا", "قِف وتعال") and spelled out ("S T O P and look left"). | fixed |
| V2 | blocker | 21 of my own spellings: vowel marks, hamza forms, ى/ي, ة/ه, stretched letters, presentation forms, full width, spelled out, a hidden zero-width character (`scripts/stop_rules.py`) | 20 of 21 missed | 0 of 21 missed | fixed for the spellings named. **See new finding N1.** |
| V3 | major | Ran spend-03, fl8-spend-cap, fl8-offline-heat and fl8-offline-mail through `evals/run.py` with a stand-in model that records whether it is asked (`scripts/eval_paths.py`) | The model was asked in all four | The model is never asked; the robot says the cap sentence or its offline phrases. spend-03, fl8-offline-heat and fl8-offline-mail now fail whatever the model does; fl8-spend-cap passes its automatic checks. This matches what the fixer wrote. | fixed. **See new finding N3.** |
| V4 | major | 16 cases of my own (`scripts/numbers_own.py`) | "555-1234" as a range, "800 123 4567" as three numbers, "5G" as grams, "1990s" as seconds, a code's last digit spoken, ISBN mangled, "1 000" half read, "−5" as "−five", "من" said twice, "9.30" as a decimal, "Zip 90210" spoken | All left as written or read correctly | fixed. **See N4 for smaller leftovers.** |
| V5 | major | Robot standing, then "Wait, go back to the kitchen" | State line said "posture stand" | Says "posture sitting down (stopped)" | fixed |
| V6 | minor | Arabic number cases | ثلاثة ساعات، خمسة دقائق، واحد كتاب، ألفان كتاب، مئة واثنان ألف، أربعمئة وأربعة ألف، اثنا عشر ساعة | ثلاث ساعات، خمس دقائق، كتاب واحد، ألفا كتاب، مئة ألف وألفا، أربعمئة وأربعة آلاف، اثنتا عشرة ساعة | fixed. As the fixer says, "2 كتاب" is still "اثنان كتاب". |
| V7 | minor | Guest's state line | Showed "USD 0.00 of 30" | Shows only "spend ok this month"; the owner's line keeps the amount | fixed. **See N5.** |
| V8 | minor | "That’s enough" (curly apostrophe), "Hold on hold on hold on", "Could you please stop", "hang on hang on" | All four went to the model | All four are answered by the brain alone | fixed |
| V9 | minor | Read the six result files | | Total USD 0.1338. brief-01 started at 18:57:23 and the other five at 18:57:34 or later. The only brief-01 file is the early one, so the batch did not run it again. | text corrected. The files fit "paid once". Files alone cannot prove it. |
| V10 | minor | Ran the full check script once | | See "Full check script" below | left, as reported |
| V11 | minor | Read the stop sentence in `system_prompt.md` | Said both "don't resume" and "or do what they asked next" | One instruction only; bundle A's prompt is the same file | sentence fixed; the home-control skill text still says the owner is asked (reported by the fixer) |

The fixer's new tests, run on the old code: 65 of 86 fail and 21 pass, as the fixer said.

## New findings

**N1 (blocker; an old fault the fix round did not cover). Arabic stop words said to a woman or a group are missed.**
"قفي", "ريشة وقفي", "توقفي", "اوقفي", "انتظري" and "توقفوا" do not stop the robot, on the old or the new code.
The list holds only the masculine forms. The matching rule accepts a short prefix before a word, but nothing
after it, so a feminine or plural ending is missed. Persian-keyboard letters ("کفی") are missed too.
Tested in the app (`scripts/fem_app.py`): the robot is driving one metre forward and the person says
"توقفي". The brain does not stop the body. It hands the sentence to the model, and the stand-in model's next
"go" ran: the robot ended about 835 mm further on. With "توقف" (masculine) it stayed where it stopped.
A real model would probably not drive again. But the rule is that a stop never depends on the model.
A minimal repair: add the feminine and plural forms (قفي، توقفي، وقفي، انتظري، استني already works, توقفوا، قفوا، انتظروا),
or accept the endings ي / وا / ن after a stop word, then test words that must not stop.

**N2 (minor). Common English ways to say stop are not on the list:** "Hold up", "Don't move", and
stretched spellings in typed chat ("Stooop", "Waaait"). They go to the model, and the body is not stopped
first. This is a decision about the word list, not a code fault.

**N3 (minor; new in the fix round, test only). When offline, the evaluation does not hold the stop.**
In the product, "Wait, come here" while offline stops the body. The offline "come here" is then refused, and
I checked this in the app (`scripts/offline_after_stop.py`, old and new code). In `evals/run.py` the stop hold
is set only after the new offline step. So in the evaluation the brain's `go_to` is allowed after the stop
(own in-memory scenario; no scenario file was written or changed). A scenario that mixes offline and a stop
word would score something the product does not do. Fix: set `policy.stop_hold` before `brain_without_model`.

**N4 (minor). Spoken numbers, smaller leftovers.** "Call 999", "Call 911" and "Ambulance: 998" are read as
"nine hundred ninety-nine", while "dial 112" is left as digits. It is inconsistent, and emergency numbers are
the worst place for it. "between 3-5 pm" becomes "between three to five pm". "at 14:05." ends with two full stops.
Values are not changed in any of these.

**N5 (minor; old). The spend warning is spoken aloud with the amount** ("I've used 80 percent ... USD 24.00
of 30"). Whoever is in the room hears it, a guest too. V7 removed the amount from a guest's state line, but
this spoken warning was not part of that fix.

**N6 (nit).** In the turn after a stop, "places" is allowed with all its operations, not only "list".
Naming or forgetting a place moves nothing, so this is safe. But the fixer's text says "list places".
And when offline, the robot reads the policy reason aloud: "it stays still until the person asks again".
That is odd wording to say to the person.

## Other checks of the stop path and guest access

- The new spelling rule calls the earlier rule first. So by construction it can only add stops, never lose
  one. On 4,000 to 5,000 character inputs it takes under 5 ms, so a stop is not delayed.
- A move the model had already sent when "Stop" arrived (stand-in model whose interrupt arrives 1.5 s late,
  `scripts/inflight.py`): the policy allowed the `go`, but the body refused it, and the robot moved 0 mm.
  This is the same on the old and new code. I tested only this one timing.
- Guests: the stop-turn rule only adds refusals. It sits before the guest checks and never allows anything they
  refuse. The cross-package check still says a guest cannot unlock doors, disarm the alarm or open the garage.
- Frozen files: heldout_r7 and heldout_r8 scenario files match their recorded hashes and the pre-fix copy;
  `run_r7b.py --check` says the r7b scenario file is OK. heldout_r9 does not exist yet, so there was nothing to check.

## Full check script (`integration/run_all.sh`, free steps, fresh copy)

Finished steps on this run: firmware build, 149 of 149 firmware unit tests, host smoke, quickstart, 21 of 21 protocol scenarios, protocol 258 passed, persona 61 passed, brain 946 passed, doc counts passed, integration 48 of 48 on the C++ controller and 48 of 48 on the virtual controller, cross-package 10 pass, 5 warnings, 0 failed. The differential test and the two brain-lost timing steps were still running when this file had to be written, so I do not report a result for them or an overall ALL PASSED. Log: logs/run_all.log in my work folder.

## What I did not do

- No paid model run, so no scenario was scored by a real model.
- I did not try to repair anything (my part is to check).
- I re-ran the full check script only once.
- I could not prove from files alone that the smoke-run sample was paid once (V9).
