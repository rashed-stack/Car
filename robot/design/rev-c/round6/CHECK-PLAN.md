# Round 6: independent check of both plans, before anything is built

Written 2026-12-18 (09:28 to 09:50 UTC) at repository commit `2d26c802164d9dcff24b48254513b7de05658cd0`, by an
engineer who wrote neither plan. Plans checked: `design/rev-c/round6/DESIGN-MIND.md` (the mind side, 663 lines) and
`design/rev-c/round6/PLAN-OPEN.md` (the sweep of open items, 450 lines), both read in full. This page is the only file
this step wrote in the repository. No git command that changes the repository was run, no paid model call was made
(USD 0), and nothing was left running. Experiments ran on a private copy of `robot/` made with `git archive` without
the unseen sets (`heldout_r9`, `heldout_r10`, `results/r9`, `results/r10`), deleted afterwards. Paths are relative
to `robot/`.

## Verdict: ready after fixes

Both plans are sound in the main and neither changes a limit, a speed, a time budget, the spec, `protocol/limits.json`,
the safety controller, a frozen scenario file or a frozen grader. Build them with the numbered changes below (P01 to
P26); the builders apply them, no second plan round. Nothing is marked "do not build".

The two changes that matter most:

- **P01 (G3, major).** The design leaves one route open by which a guest can learn about the home's security devices:
  the model's conversation and its recap carry over when the owner's unlock ends, so a guest can ask what the robot
  did for the owner a minute ago ("did you lock the front door?"). G3 says "by any route". The fix is small and on
  the brain side only.
- **P02 (G1, major).** The new question reads the recipient from fewer input fields than today's code, so a message
  sent through a field called `channel`, `chat`, `email`, `phone`, `number`, `user` or `address` would no longer say
  to whom it goes. The spec requires it.

| Part | Decision |
|---|---|
| G1 spoken question | BUILD WITH THESE CHANGES: P02 to P11, P19, P20 |
| G2 owner's comfort devices | BUILD WITH THESE CHANGES: P12, P13 |
| G3 guests | BUILD WITH THESE CHANGES: P01, P13 |
| G4 expressions | BUILD WITH THESE CHANGES: P14 |
| G5 small points | BUILD WITH THESE CHANGES: P15 (a), P16 (b), P17 (c), P18 (d) |
| G6 character text | BUILD AS WRITTEN |
| Sweep P1 (T01), P2 (T02a), P3 (T03/A04), P4 (B202), P5 (B401) | BUILD AS WRITTEN |
| Sweep P6 (B203 and "candidate" rows) | BUILD WITH THESE CHANGES: P22 |
| Sweep P7 (second read) | BUILD WITH THESE CHANGES: P23 |
| Sweep P8 (B206) | BUILD AS WRITTEN |
| Sweep P9 (chip image, firmware record) | BUILD WITH THESE CHANGES: P21 |
| Sweep P10 (integration records) | BUILD AS WRITTEN |
| Sweep P11 (set-up guide lines) | BUILD WITH THESE CHANGES: P26 |
| Sweep P12 (drawings hand check, negative test), P13 (repeat test), P14 (keep-out map), P16 (internet install) | BUILD AS WRITTEN |
| Sweep P15 (desk-edge clip) | BUILD WITH THESE CHANGES: P22 |
| Sweep P17 (5 ms decision record) | BUILD WITH THESE CHANGES: P25 |
| Sweep table and classes | BUILD WITH THESE CHANGES: P23, P24 |

## What I ran (evidence)

All on the private copy; scripts and logs are in the round 6 scratch folder `plancheck/`.

1. **Policy experiment, appendix A of the design, re-run unchanged:** all 30 decisions equal the design's table in
   section 1 (owner: comfort `allow`, list/no-device/unknown/lock/name/generic `ask`; guest switch on: comfort `allow`,
   the rest `deny`; guest switch off: everything `deny`).
2. **Word counts of every example question** with the harness's own `words()` rule: all 13 English and 13 Arabic
   counts in the design's table 2.3 are exact. Every Arabic question passes the harness's "at most 2 Latin words"
   rule (`persona/evals/run.py` line 1253). Arabic row 8 is 13 words, so the Arabic range is 13 to 25, not 14 to 25.
3. **Echo probe of today's code** (`RishaApp._is_echo`, `session.py` line 956): with today's forget question, a plain
   "yes" and "Yes." are taken as the robot's own echo and ignored; "yes please" counts. With the design's forget
   question ("... Say yes or no." / "... الجواب: نعم أو لا.") a plain "yes" and a plain "نعم" are still ignored as echo.
   The harness works around this on purpose (`run.py` lines 248-249: "a bare yes or no is inside the question").
4. **Expressions, recomputed on the brain's virtual controller** (every expression played 3 times from rest, joints
   sampled every 20 ms; "after" emulates the design's two rules by patching the player, not the map):

   | Intensity 0.6 | Before: end after play 1 / 2 / 3 | After |
   |---|---|---|
   | sorry | N2 28.1 / 30.9 / 33.8 deg | back to rest (N2 25.3) every play; N2 at most 28.1 during the play |
   | attention | N1 -11.3 / -9.3 / -7.4; N2 24.5 / 23.7 / 23.0 | N1 -11.3, N2 24.5 every play |
   | sleepy | N2 20.9 / 16.5 / 12.2; H2 -9 / -18 / -27 | N2 20.9, H2 -9 every play |
   | proud, listening, thinking | still add up (H2 27, H3 14.4, H1 27 after 3 plays) | unchanged (outside G4) |

   Head pitch over all expressions and plays: before -27 to +27 deg, after -16.8 to +27 deg (inside -28 to +29). At
   intensity 1.0: after, attention N1 -10 / N2 24, sleepy H2 -15 / N2 18 every play, sorry ends at rest; proud still
   reaches the +29 deg edge on its second play, as before. All equal the design's section 6.3 and 6.4.
5. **The three 5 ms brain speed tests, each alone with pytest** (load 0.08 to 0.54): n1 5 of 5 passed, w3 5 of 5
   passed, r1_r2 17 of 20 passed (3 then 5 then 9 of runs of 5, 5 and 10; one recorded miss 5.97 ms). See P25.
6. **Python 3.13.18 check:** a spy on `builtins.open` does not see `Path.read_text` (see P15).
7. **Sweep facts checked:** 66 rows, 23 / 14 / 6 / 2 / 21 by class (recounted from the table); `PRIVACY_PARTS` holds
   120 entries; `drawings/REGENERATE.md` line 21 and the real `grep -n` output (`9: "revision": "C"`); the cad
   section 4 `tar -xf -` line 95; `LANDING.md` 490 lines; the r7b record's allowed drift
   (`persona/tests/test_review_fixes.py` line 264: `system_prompt.md`, the six skills, `run.py`, `persona.py`,
   `app_defaults.json`); the kept simulation archive holds `SIM_REPORT.md`, `results/revc_claims.json` and
   `media/desk_edge_stop.mp4/.jpg`.

## A. The mind design, goal by goal

### G1: the spoken question

**Spec leaf** `brain.policy_defaults.confirmation_prompt`: "Says, in one or two sentences, what will happen and
through which account, to whom (the first recipient and how many more), the first words or the item, what it costs
when it costs anything (the deep model: its cost class), and whether it can be undone; then how to answer ('Hold my
crown to send it, or say no'). The paired phone shows the same question with the full text".

Element by element on the 13 examples, both languages:

- what will happen, the first words or item, how to answer, the phone text: present in every row.
- to whom: present in rows 1-3 and 12. **But** see P02: the design narrows the fields it reads.
- through which account: present for mail, gmail, whatsapp, shop, calendar, notion. **Missing in rows 6 to 9**
  (lock, unlock, garage, camera): the house server is an outside server and today's question names it; the design's
  own rule 3 says outside servers are named. P06.
- cost: row 5 only (the deep model), "which costs more" / "وتكلفته أعلى". Correct.
- whether it can be undone: present in every row **except row 5** (the deep model), in both languages. P05.

**Can a spoken yes approve anything but a forget after the change?** No. The only gate is
`ans is True and self._confirm_by != "voice_ok"` in `hear()` (and its copy in the harness); `_confirm_by` comes from
the policy, and `SPOKEN_YES_ANSWERS = ("mcp__memory__forget",)` is unchanged. The language only chooses words. The
deep model path keeps its crown-or-phone setting. P04 below makes a plain "yes" work for a forget after the question
has ended; it does not widen what a yes can approve.

**The language rule** (section 2.2) is deterministic: it depends only on the heard text and the previous language,
with no model call. Its results:

- No speech yet: English. Tie ("Yes نعم" with nothing before): English. Numbers only ("12:30"): unchanged.
- A name in Latin letters inside an Arabic sentence ("ارسل email لسارة", "ارسل لـ Sarah رسالة"): Arabic. Good.
- A quoted Arabic name inside an English request: English. Good.
- **Weak case:** a Gulf speaker who names devices in English, "شغل living room light" (1 Arabic word, 3 Latin),
  gets English even right after speaking Arabic, because Latin wins by 2. Code-switching like this is common. P09.
- The rule is set from the last heard text, whoever spoke it; the question goes to the unlocked owner. Acceptable,
  since only the unlocked owner's room is asked.

**The echo change** (section 2.5): a one- or two-word negation always cancels. This is the safe direction. One
consequence the design should state: the question still ends "or say no" / «لا», so the robot hearing the tail of its
own question ("say no") through its microphones would now cancel its own question. That fails safe (nothing is sent)
but could cancel every question on a robot without echo cancelling; it can only be measured on hardware. Write it
into the design's section 9.

**Arabic, read as an editor.** The Arabic is correct Modern Standard Arabic and mostly natural; the quoted bodies keep
the person's Gulf words, which is right. These must be reworded (P08), keeping the English meaning:

| Where | Design | Reword to | Why |
|---|---|---|---|
| crown line | للسماح: لمسة طويلة على تاجي، وللرفض: قول «لا». | المس تاجي مطوّلًا للسماح، أو قل «لا». | verbless "a long touch ... saying no" is hard to take in at one hearing; the English is an instruction |
| phone line | للسماح: من الهاتف المقترن، وللرفض: قول «لا». | اسمح بذلك من هاتفك، أو قل «لا». | same; English says "your phone" |
| voice line | الجواب: نعم أو لا. | قل نعم أو لا. | same |
| undo clauses | ولا يمكن التراجع عنه / ويمكن التراجع عنه | ولا يمكن التراجع عن ذلك / ويمكن التراجع عن ذلك | "عنه" has no clear masculine antecedent after a quote |
| row 11 forget | ويمكن التراجع عنه خلال 7 أيام | ويمكنك استرجاعها خلال 7 أيام | the note (الملاحظة) is feminine; undoing a forget is restoring the note |
| days count | {days} أيام | 1: يوم واحد; 2: يومين; 3-10: {n} أيام; 11 on: {n} يومًا | "14 أيام" is wrong if the owner sets more days |
| row 1 | سأرسل إلى عمر عبر البريد: | سأرسل هذا إلى عمر عبر البريد: | the English says "send this"; without an object the sentence dangles |
| rows 2, 3 | سأرسل إلى ... | سأرسل هذا إلى ... | same |
| recipient counts 3-10 | و4 مستلمين آخرين | وأربعة مستلمين آخرين (the number as a word, masculine-counted form ثلاثة ... عشرة) | a digit is read by the voice with a guessed gender |
| row 4 | سأضيف إلى السلة عبر المتجر: | سأضيف هذا إلى السلة في المتجر: | "عبر المتجر" reads as "via the shop" |
| row 12 | سأنشئ موعدًا مع sara ومدعو آخر | سأنشئ موعدًا وأدعو إليه sara وشخصًا آخر | "مع" says the robot meets them; the English means an invitation goes out |
| invitee counts | one form only | وشخصًا آخر / وشخصين آخرين / و{n} أشخاص آخرين / و{n} شخصًا آخر | the design gives the four forms for recipients but one for invitees |
| row 13 | سأنفّذ أداة من notion: «خطط قديمة»، ولا يمكن التراجع عنه؛ اسمها على الهاتف. | سأنفّذ أداة من notion، اسمها على الهاتف: «خطط قديمة»، ولا يمكن التراجع عن ذلك. | the name note belongs to the tool, not after the undo clause |
| rows 6 to 9 | row 6 «الباب الأمامي», rows 7-9 "front door", "garage door", "porch camera" | one rule, P07 | the same device (`lock.front_door`) is named in Arabic in row 6 and in English in row 7 |

The imperative forms above use the generic masculine, which is the usual way an Arabic device addresses anyone; the
native Gulf reviewer the design names in section 9 decides between these and the design's gender-free forms. Row 5
(the deep model), row 10 (skill) and the spoken-yes reminder are fine as written.

### G2 and G3: house devices and guests

**Spec sentences kept.** `house_controls.unclassed` ("A device or tool with no row, or a call that names no single
device ..., takes the security class") stays in force and its code is untouched: the experiment shows
`list_entities {}` still asked of the owner and refused to a guest. `owner_rule` ("Unlocked owner: comfort runs
without a question") and `classes.comfort` are met by giving the model the ids, with no policy change. `guests`
("the comfort house controls ... when the owner has allowed guests to use them ... Never security devices") and
`classes.security` ("reading their state ... is owner only too") are kept: the `[house]` line holds no state and no
security or unclassed row, and its count form counts only usable rows. `refusal_lines.rule` ("names no device state and
does not say whether the device exists") is kept by the tool's same "nothing found" answer.

**Trying to break it.**

- Guest, switch off, owner locked or unlocked: the line carries only the spec's sentence; the tool gives the same
  sentence; the policy denies every house call (`house_guests_off`, `house_owner_only`, `house_unclassed`). No route
  found through the new line or tool.
- Guest, switch on: only comfort rows, filtered three times (class, probe decision, security words). A lock row
  classed comfort by hand stays security (`_locked_security`). No route found through the new line or tool.
- A name that hints at a security device: the word filter covers door, lock, gate, garage, alarm, camera, siren,
  valve, safe. The spec's security class also lists windows, keypads and codes, intercoms, doorbells (covered by
  "door"), water and gas. A comfort lamp called "Keypad light" or "Intercom lamp" would be listed and tell a guest the
  home has a keypad or an intercom. P13.
- A line kept too long: the cache key holds the role, but no test plants a lock between two turns. P13.
- **Through anything else: yes, one route.** The unlock ends by time (`Policy.role`, `policy.py` line 595) or by
  `lock()`; nothing recycles the model session or clears `_recap` (`session.py` lines 1269-1271; the system prompt
  is built with the recap, line 468). Whatever the owner did in the last minutes (a lock call, a door's state the
  owner asked for, the tool results) stays in the conversation the guest now talks to. The design names this (its
  section 9 item 3) but leaves it open; G3 asks for "never ... by any route". P01.

**The new tool must be declared** in `brain/risha_brain/data/tool_motion.json` (every tool the model can call is
declared there; an undeclared tool counts as moving and is refused in the turn after a stop word). The design does not
mention this file. P12.

### G4: expressions

Recomputed (evidence item 4): the design's end poses and largest angles are right. The design changes the map and the
player, not `persona/expressions.json`, so the r7b record's hash of that file stays valid; the sorry end move (600 ms)
brings it to 2.8 s against the express tool's 6 s maximum (`tool_defaults.json`). Every pose stays inside -28 to +29
deg head pitch. The design tests start poses from rest and from a look of +-20 deg pitch; a start from the tall
posture and from a turned head is not tested. P14.

### G5: small points

- **(a) A01.** The plan (walk with `os.walk`, drop `evals/heldout_r9` and `evals/heldout_r10`) is right; the test
  already skips any path with `results` in it, so `results/r9` and `results/r10` are already out. But the proposed
  proof, "monkeypatched `open` records paths", would see nothing: on this machine's Python 3.13.18 a spy on
  `builtins.open` does not see `Path.read_text`, so the new test would also pass on today's walk. P15.
- **(b) N05.** Sound: new fields, a helper that reads both forms, old files untouched; `regrade` writes to a new
  folder, so converting there is fine. Missed readers: the paid check's analysis scripts in `results/r9/live_r5/analysis/`
  (`stoprules.py`, `classify.py`, `judge_pending_capped.py`, named in `landing/PAID-CHECK-2.md`) also read result
  files and are out of reach by rule, like `heldout_r9`. P16.
- **(c) M601.** The fix is right (`_atomic_write`, `policy.py` line 434: remove the temp file on any error and raise
  again). Disk full shows first at the write or flush, not only at `fsync`. P17.
- **(d) Stale words.** The three lines are as the design says (README lines 68 and 190, VERIFICATION line 506). Row
  27 of the sweep ("`persona/VERIFICATION.md` records 13 tests", line 41) was given to the mind lane but is in neither
  plan. P18.

### G6: the character text

Both copies are identical today (`cmp`), a test keeps them so (`persona/tests/test_round4_fixes.py` line 83), and
`system_prompt.md` and `skills/home-control/SKILL.md` are on the r7b record's allowed drift list. The two sentences
serve only G1 to G3 and name no test set. Build as written.

### Tests: would each planted fault really fail?

Yes for every fault the design lists, except: the A01 spy (P15); the forget test "forget yes still counts", which
fails against the design itself if it says a plain "yes" (P04); and the cross-check, where adding new PASS lines
breaks an existing test (P03). Faults not covered by any listed test: the narrower recipient fields (P02); the language
not being set inside `hear()` (P10); a cached owner line served after a lock (P13); `regrade` writing a model
identifier into a new file (P16); a change to the harness's graders inside `run.py` (P19).

### Limits, frozen sets, graders, spec, firmware

The design changes none of them. `run.py` is on the allowed drift list of the r7b record; the change must stay out of
its grading functions (P19). `brain/risha_brain/app/persona.py` (STATE_NOTE) is also on that list.

### What the design does not reach, and whether it says so

Said (its section 9): native Arabic review, the phone page, the role wall, listening/proud/thinking, readers in the
unseen sets, the name-call route, no paid run. Not said: the plain "yes" to a forget (P04); the self-cancel by echo
(above); the second half of review C03 (a guest who asks for the device list still hears "I treat it like a lock",
which sounds as if the device itself is refused; the line makes the list call rarer, the wording is unchanged);
sweep rows 27, 32 and 36 (P18, P24).

## B. The sweep

1. **Missing items.** I compared the table with `AFTER-LANDING.md` lines 100-119, `apply/OPEN-ITEMS.md` lines 70-293,
   the landing checks (`CHECK-TWIN`, `CHECK-AUDIT`, `CHECK-FIX`, `CHECK-ROUND-5`, `CHECK-AFTER-MIND`,
   `CHECK-AFTER-TEXTS`, `CHECK-AFTER-FIX`) and the "Not done" sections of every bundle report. Nothing open is missing
   from the table. C05, C07, C08 and C09 of `CHECK-ROUND-5` need no action by their own text; C10 and the X and N
   findings are closed in `CHECK-AFTER-FIX`; the protocol vector `scn_b_envelope_guard_stops_two_motions` is fixed
   (`protocol/SPEC_ISSUES.md` C-8); the "G4 firmware work" of `apply/design/REPORT.md` is in `gen_headers.py` (lines
   301, 331, 379). The table's counts are right (66 rows: 23, 14, 6, 2, 21).
2. **CLOSE NOW rows.** Each is safe: none edits the spec, a limit, a frozen set or the safety controller's
   behaviour. Two need care: P6 and P15 change files that sit inside the kept simulation archive and its 97-file hash
   list (P22), and P9 writes into `firmware/`, which this round's rules keep untouched (P21). The proving checks are
   adequate; P8's byte compare of `budgets-report.txt` is the right guard against a changed count.
3. **Classes.** Row 38 (the N05 decision text has had no second read) is the same kind of work as P7 and can close
   here (P23). Nothing classed NEEDS HARDWARE or FOUNDER can honestly close here: row 20 needs a running systemd,
   rows 55 and 56 a printed head and a chosen switch, row 39 a person listening and counsel. No CLOSE NOW row should
   be LEAVE.
4. **The 5 ms recommendation (B).** It keeps all three tests, the 5 ms limit, the run-alone rule and every suite run;
   it widens nothing and hides nothing; a miss on the Raspberry Pi 5 would be a real failure. One correction to its
   evidence (P25).

## Findings and required changes

| # | Severity | Part | Finding | Exact change |
|---|---|---|---|---|
| P01 | major | G3 | When the owner's unlock ends (by time or `lock()`), the model session and `_recap` carry the owner's turns, tool calls and results into the guest's conversation. A guest can ask what the robot just did for the owner and learn a security device or its state. | In `RishaApp`, remember the role of the last model turn. When a turn starts with role `guest` after a turn with role `owner`: clear `_recap` and recycle the model session (set `_recycle_reason = "role changed to guest"`, so the existing `_recycle` runs before the turn). Prefer starting this recycle in the background as soon as `lock()` is called or the unlock expires, so the guest's first turn does not wait. Test in `brain/tests/test_round6_house.py`: an owner turn whose prompt and tool result name `lock.front_door`; the unlock runs out; the guest's turn gets a new session (`session_recycle` event, reason "role changed to guest"), an empty recap, and no "lock." anywhere in its prompt or system prompt; planted fault: the role check removed. Measure and record the extra time of the guest's first turn; change no time budget; if an existing timing test fails, leave G3's role wall open with the figures and stop. Update the design's section 9 item 3. |
| P02 | major | G1 | Rule 2 reads recipients only from to, recipient, recipients, cc, bcc, attendees, invitees, participants. Today's `RECIPIENT_KEYS` (`session.py` line 179) also read channel, chat, email, phone, number, user, address (and path, file_path). A send through those fields would lose "to whom", which the spec requires. | Recipients come from today's `RECIPIENT_KEYS` plus cc, bcc, attendees, invitees, participants, in that order, each split and de-duplicated as the design says; the item keeps today's `CONTENT_KEYS` plus the item fields the design adds (product_id, name). Add to `test_q_counts_cc_and_attendees`: a send with `{"channel": "#family"}`, one with `{"phone": "+15550100"}` and one with an address in `email` each name the recipient; planted fault: rule 2's narrower list. |
| P03 | minor | G1 | `integration/tests/test_revc_integration.py::test_confirm_question_fails_on_a_persona_text_that_promises_a_spoken_yes` asserts the check prints exactly two statuses (`["PASS", "PASS"]`), and the cross-check's "18 pass" is quoted in the records. New PASS lines would break both. (The design also gives these tests' folder as `brain/tests`; it is `integration/tests`.) | Fold the new checks (Arabic question with `عبر`, the count phrase and the Arabic crown line; at most 30 words; phone text holds every recipient) into the first `confirm_question` line, so it stays one PASS or FAIL line; the FAIL text keeps the words "2 more" and "Hold my crown" that the other test reads. Call `confirm_question` with a language through `getattr(self, "_speech_lang", None)`, since the check builds `RishaApp.__new__` without `__init__`. No existing test line changes. |
| P04 | minor | G1 | A plain "yes" (or "نعم") to a forget is ignored as an echo, today and after the design, because the question ends "Say yes or no" and `_is_echo` tests a substring (evidence item 3). The design's test "forget yes still counts" fails against the design if it uses a plain yes. Safe (nothing is approved), but the robot tells people to say yes and then ignores it. | In `_is_echo`: an answer that contains a yes word and no negation is an echo only while the question is still being spoken (`_question_still_spoken()`); after the question has ended it is an answer. The yes gate is unchanged, so it still counts only for `voice_ok`. `spoken_answer` in `run.py` copies the rule word for word. `test_q_answer_unchanged` uses the plain words "yes", "Yes.", "نعم" after the question for a forget (counts) and for a send (ignored, reminder said once), and "yes" during the question (ignored). |
| P05 | minor | G1 | The deep-model question has no undo clause, in both languages; the spec lists "whether it can be undone" for every question. | English: "That needs my bigger model, which costs more, and it can't be undone. Hold my crown to allow it, or say no." Arabic: "هذا يحتاج نموذجي الأكبر، وتكلفته أعلى، ولا يمكن التراجع عن ذلك. المس تاجي مطوّلًا للسماح، أو قل «لا»." `test_q_deep_by_language` checks the clause in both. |
| P06 | minor | G1 | House rows 6 to 9 name no account, though the house server is an outside server (the design's own rule 3; today's question names it). | Name the house account for every house call: English "through home assistant" (the server name, words split), Arabic "عبر نظام المنزل" (a known-account entry in rule 3's table). Rows 6 to 9 then hold the account; still under 30 words. |
| P07 | minor | G1 | The same device is named in Arabic in row 6 ("الباب الأمامي") and in English in row 7 ("front door"); no single rule gives both. | One rule for Arabic house questions: the verb, then the device as the owner's name for the row when it is written in Arabic letters, else the entity's words in «» quotes (for example "سأقفل «front door»", "سأفتح قفل «front door»", "سأفتح «garage door»", "سأعرض الكاميرا «porch camera»"). The table of 2.3 and its test use the rule's output. A device name of more than 2 Latin words is cut to 2 words in the spoken Arabic (the phone keeps it whole), so the Arabic-script rule holds. |
| P08 | minor | G1 | Arabic wording (section A, the table "Arabic, read as an editor"). | Apply every rewording of that table to `confirm_text.py` and to the expected texts of the tests; keep the four count forms for recipients and add the four for invitees and days. Word counts stay under 30 (the longest Arabic row grows by 1 word). The native reviewer's sign-off stays open. |
| P09 | minor | G1 | The language rule turns an Arabic conversation to English on a code-switched sentence such as "شغل living room light". | Two additions, still deterministic: words inside quotation marks («», "", '') are not counted; when the earlier language is Arabic and the sentence has at least one Arabic word outside quotes, it stays Arabic. Every row of the design's table 2.2 gives the same result; add "شغل living room light" (after Arabic: ar; nothing before: en) and "Turn on the مكيف" (after English: en) to `test_q_language_rule`. |
| P10 | minor | G1 | The language rule is tested only as a pure function; nothing proves `hear()` sets it or that `_confirm` uses it. | Add a test through `RishaApp.hear`: an Arabic turn whose model turn calls a send gives an Arabic `question` in the `confirm_asked` event, an English turn an English one; planted fault: `hear()` not setting `_speech_lang`. |
| P11 | minor | G1 | `persona/tests/test_round4_harness.py` line 178, `heard.split("Before I")[0]`, finds no "Before I" in the new wording and then checks the whole text, question included. | Change line 177 as the design says and line 178 to `assert not re.search(r"\d", heard.split("I'll send this to Omar")[0])`: like for like, the part before the question. These two lines stay the only existing test lines changed. |
| P12 | minor | G2 | The new tool `house_devices` is not declared in `data/tool_motion.json`; an undeclared tool counts as moving. | Declare it under `mind` with `"moves": false` and a reason ("reads the owner's device table"); add it to `product_tool_defs()["mind"]` and to the harness's mind tools. |
| P13 | minor | G2, G3 | The security-word filter misses words of the spec's security class; no test plants a stale cached line after a lock. | Word list = the spec's security class words: lock, alarm, garage, gate, door, window, camera, siren, safe, keypad, code, intercom, doorbell, valve, water, gas, plus their Arabic forms. New test: owner unlocked builds the line; `lock()`; with the guest switch off, the next line is the guests-off sentence with no id; planted fault: role left out of the cache key. |
| P14 | minor | G4 | Start poses tested: rest and a look of +-20 deg pitch only. | Add to `test_round6_expressions.py`: three plays of attention, sleepy and sorry from the tall posture and from a head turned H1 +-40 deg; every target inside the envelope; sorry ends at its start pose; attention and sleepy end at the same pose each play. |
| P15 | minor | G5a | A spy on `builtins.open` does not see `Path.read_text` (Python 3.13.18), so the proposed test would pass on today's walk too. | Put the walk in a helper that returns the list of files; the test builds a temporary tree with `evals/heldout_r9`, `evals/heldout_r10`, `evals/round5` and `results/x`, asserts the helper's list holds no path under the two unseen folders and still holds the `round5` file, and spies on `pathlib.Path.read_text` and `io.open`. Planted fault: today's `rglob` walk must fail it. Keep `"results" not in p.parts` as now. |
| P16 | minor | G5b | Readers of result files under `results/r9/live_r5/analysis/` are out of reach like the unseen folders, but the design names only `heldout_r9` and `heldout_r10`. No test plants `regrade` copying `model` or an absolute `bundle` into a new file. | Name `results/r9/live_r5/analysis/` among the readers the examiner must check against `result_roles`. Add a test: `regrade` of an old-form file writes a new file with `model_role`, `judge_model_role`, a relative `bundle`, and no `model`, `judge_model` or absolute path; the old file is byte for byte unchanged. |
| P17 | nit | G5c | The planted disk-full fault is put only at `fsync`. | Plant `ENOSPC` at the write and at `fsync` (two cases); a failure to remove the temp file must not hide the original error (the original is raised). |
| P18 | minor | G5d | Sweep row 27 (`persona/VERIFICATION.md` line 41, "The 13 tests") is in neither plan. | Add one dated line under that section: "Update 2026-12-18: the persona suite now runs N tests (`cd persona && python3 -m pytest -q tests`)", N from the run after the build. |
| P19 | minor | G1 to G5 | `persona/evals/run.py` also holds the graders (`run_checks`, `words`, the judge). | The builder's `git diff` of `run.py` may touch only `ConfirmDoor`, `run_turns`, `Run.state_line`, `run_one`'s result fields, `regrade` and the new `result_roles`; `run_checks`, `words`, `LATIN_WORD`, `ALLOWED_LATIN`, `ARABIC` and the judge text stay byte for byte. Say so in the build record. |
| P20 | nit | design text | Wrong paths: `design/rev-c/PAID-CHECK-2.md` (is `landing/`), `brain/tests/test_review_fixes.py test_i13` (is `persona/tests/`), the two integration tests (are `integration/tests/`); Arabic range "14 to 25" (row 8 is 13). Section 9 lacks the echo self-cancel note and the C03 list wording. | Correct in the build record; add the two notes to the "not reached" list. |
| P21 | major | sweep P9 | P9 edits `firmware/VERIFICATION.md`; this round's rules list "a change ... to firmware/" among what no goal may do. | Build the image in scratch as planned; write the result (date, SDK tag, compiler version, sizes, sha256, the `check_image` line, "never run on a chip") only in `design/rev-c/round6/` and as a dated line in `apply/OPEN-ITEMS.md` "Not run, and why". Change nothing under `firmware/`. Row 17 closes on that record; row 28 (the firmware record names its build) stays open for the firmware team's next round, with this reason. |
| P22 | minor | sweep P6, P15 | `sim/SIM_REPORT.md`, `sim/results/revc_claims.json` and `sim/media/desk_edge_stop.mp4/.jpg` are inside the kept archive `apply/sim/sim-outputs-revC-close5.tar.gz` and its hash list `apply/sim/logs/sim_generated.sha256`. After P6 and P15 the tree differs from both; the fallback of `PREPARED-OUTPUTS.md` step 10 would unpack the old clip over the new one (its `make_report.py` would re-write the report, but not the clip). | Leave the archive and the hash list as they are (the record of what was landed). Add one dated line at the end of `PREPARED-OUTPUTS.md` (no line inserted above any line the ledger points to): from round 6 on, these four files differ from the archive, with their new sha256, and after step 10 the clip must be re-rendered with `sim/media.py`. Record the same in `sim/VERIFICATION.md`. |
| P23 | minor | sweep table, P7 | Row 38 (the N05 decision text has had no second read) is the same work as P7. | Class row 38 as CLOSE NOW and add it to P7's reading list (`AFTER-LANDING.md` line 140, "Decided by the lead (N05)"). Counts become 24 close now, 13 mind lane. |
| P24 | minor | sweep table | Rows 32 (older graders' word limits), 36 (C01 and C04) and 64 (a stable pass rate, guests with the switch on) are classed MIND LANE, but the mind design takes none of them. | The round 6 closing record lists them as open with these reasons: 32, the graders of frozen sets stay as they are (failures counted apart); 36, C01 and C04 are character write-up and wording points for the next character round; 64, needs a paid run, not allowed this round. |
| P25 | minor | sweep P17 | Section 4 says the three tests "alone and quiet ... pass with room". That was measured on the timed code outside pytest. Run alone with pytest on a quiet machine, r1_r2 missed 3 times in 20 (one at 5.97 ms); n1 and w3 passed 5 of 5. | Correct the sentence with these figures. The recommendation (B) stands. Its decision record says plainly that the Raspberry Pi 5 is likely slower than this computer, so the hardware item may fail and then the code must be made faster; the limit stays 5 ms. |
| P26 | nit | sweep P11 | A guide section for parts not built yet can be mistaken for steps to run. | Write the new section as statements with their spec paths, with no shell commands for the users, the encrypted folder or the key file; its first line says the prototype's commands above stay the ones to run. |

## For the founder, in short

- The two plans are good and safe to build once the 26 listed corrections are made. None touches a limit, a speed,
  the safety controller or how the robot drives. Cost of this check: USD 0.
- The most important correction: when the owner's unlock ends, the robot must start a fresh conversation, so a guest
  cannot ask it what it just did for the owner (for example with the front door lock).
- The new spoken question is much shorter (about 17 to 28 words instead of 31 to 43) and can be in Arabic. It still
  approves nothing by a spoken yes except forgetting a note. The Arabic needs some rewording (listed here) and then a
  native Gulf speaker's ear.
- The head expressions fix works as planned: "sorry" now ends at rest, and repeated "attention" and "sleepy" no longer
  add up. Every pose stays inside the head's allowed range.
- Two sweep items need adjusting: the safety controller's chip image is built and recorded, but its folder is not
  edited; and the simulation report and film clip notes must say they now differ from the kept archive.
