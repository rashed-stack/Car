# Round 6, mind side: design (no product code yet)

Written 2026-12-18 (08:20 to 09:30 UTC) at repository commit `2d26c802164d9dcff24b48254513b7de05658cd0`. This page is a
design. It is the only file this step wrote in the repository. No git command that changes the repository was run, and
no paid model call was made (USD 0). Every number below comes from a command run during this step on a private copy of
`robot/` (made without the unseen test sets) or from a file named with its line. Paths are relative to `robot/`.

## In short

| Goal | What the builder does | Reached by this design? |
|---|---|---|
| G1 short question in the person's language | A new text module builds a question of 17 to 28 words in English and 14 to 25 in Arabic (today 31 to 43), picked by a fixed letter-count rule; the phone gets the full text; the answer stays revision C's | Yes, except a native Gulf speaker's review of the Arabic wording |
| G2 owner's comfort devices with no question | The model gets a `[house]` line with the device ids it may switch, built from the owner's table; the policy is **not** changed (it already allows them) | Yes |
| G3 guests | The same line: for a guest with the switch on it lists only comfort rows; with it off it carries the spec's sentence; security rows are never listed | Yes, except a guest can still read what the owner said earlier in the same conversation (old gap, named in section 9) |
| G4 expressions | Two play-time rules in the expression map: attention and sleepy play from the rest pose; sorry moves back to where it began | Yes for the three named; three other expressions also add up and are left open by rule |
| G5 leftovers | A01, N05, M601 and the stale words, each with a test | Yes, except the readers inside the two unseen folders, which only the examiner can check |
| G6 character text | Two sentences in the character prompt (both copies identical) and one step in the home-control skill | Yes |

Nothing in this design changes a limit, a speed, a time budget, the safety controller, how the robot drives,
`design/spec.json`, `design/rev-c/spec.json`, `protocol/limits.json`, `firmware/`, a frozen scenario file or its grader.
No rule lets a guest reach or learn about a security device, and a spoken yes still approves only a forget.

## 1. What was checked first (evidence)

All on the private copy, no model, no network.

1. **Today's policy already allows the owner's comfort calls** when the call names one device (experiment script in
   appendix A, output below, trimmed). The paid check's eight owner failures (`design/rev-c/PAID-CHECK-2.md`, class 4a)
   came from the model first calling `list_entities {}`, which names no device and so is asked (spec leaf
   `brain/policy_defaults/house_controls/unclassed`). The model had no device ids to call.

   | Call | Owner, unlocked | Guest, switch on | Guest, switch off |
   |---|---|---|---|
   | turn_on / turn_off `climate.living_room` | allow (house_comfort) | allow (house_comfort) | deny (house_guests_off) |
   | turn_on `light.desk_lamp`, `scene.movie` | allow | allow | deny (house_guests_off) |
   | list_entities `{}` | ask, crown or phone (unclassed) | deny (house_unclassed) | deny (house_unclassed) |
   | turn_on `{}`, turn_on `light.garden` (no row) | ask, crown or phone | deny (house_unclassed) | deny (house_unclassed) |
   | turn_on `lock.front_door` | ask, crown or phone (security) | deny (house_owner_only) | deny (house_owner_only) |
   | HassTurnOn `{name: "living room"}` (several rows) | ask, crown or phone | deny (house_unclassed) | deny (house_unclassed) |
   | call_service light.turn_on | ask, crown or phone (security) | deny (house_owner_only) | deny (house_owner_only) |

2. **Other decisions** (same in product and owner mode): Bash denied (developer_tools_off); a shop checkout and a buy
   with a price denied (never_moves_money); add_to_cart asked (confirm_unknown); install_skill, forget, create_event
   and send_message asked; forget is the only one answered by voice (voice_ok).
3. **Today's question** for 14 requests: 31 to 43 words (deep model 17). Mail to five said "and 2 more" (cc not
   counted, `brain/risha_brain/app/session.py` `confirm_question_text`, line 190 on); the calendar invite named no
   attendee; the lock named no device; every question carried the policy's reason, which is written for engineers
   ("lock_lock names a security device or a generic service call").
4. **Echo defect (old, found here):** `_is_echo` (session.py line 956) treats "No.", "no" and "Say no" as the robot
   hearing its own question and ignores them; "No, don't." and "stop" cancel. Spec leaf
   `brain/policy_defaults/confirmation/spoken_no` says: "Any 'no', 'stop' or negation from anyone cancels at once, and
   wins over a yes in the same answer". Today the safe result is the 20 s timeout, which counts as no.
5. **M601:** with the disk full, `_atomic_write` (`brain/risha_brain/policy.py` line 434) leaves one temp file holding
   the memory text ("- Ana likes tea / - 12 Elm Street is where Mia lives"). With the fix in section 7.3: 0 files left,
   the note file unchanged, the error still raised.
6. **Expressions** (section 6): at the default intensity 0.6, three plays of sleepy end at head pitch -9, -18, -27 deg;
   sorry ends at neck pitch N2 28.1, 30.9, 33.8 deg.

## 2. G1: a short spoken question in the person's language

### 2.1 Mechanism

A new module `brain/risha_brain/app/confirm_text.py`, imported by `session.py` (which keeps exporting
`confirm_question_text` and `HOW_TO_ANSWER` under their old names, so every importer keeps working). It is pure text:
no model call, no network, no file write.

Spoken question, one or two sentences:

- English: `I'll {verb} {object} [to {first} [and N more]] [through {account}][: "{first 8 words} ..."][, it costs {class}]; it can't be undone | it can be undone | you can undo it for {days} days. {how to answer}`
- Arabic: `سأ{verb} [إلى {first} و{N}...] [عبر {account}][: «{first 8 words} ...»]، ولا يمكن التراجع عنه | ويمكن التراجع عنه | ويمكن التراجع عنه خلال {days} أيام. {how to answer}`

Rules:

1. **Verb** from a table keyed on the tool name's words, read from the end (`send_message` gives "send"; `lock_unlock`
   gives "unlock"). Each entry has the English verb, the Arabic first-person future (masculine, agreeing with the
   robot, spec leaf `expression_rules[6]`) and an undo class. A tool with no entry is never given a guessed verb: in
   English the tool's own words ("archive page"); in Arabic `سأنفّذ أداة من {account}` and "its name is on the phone"
   (`اسمها على الهاتف`). The full tool name is on the phone.
2. **Recipients** from `to`, `recipient`, `recipients`, `cc`, `bcc`, `attendees`, `invitees`, `participants`; strings
   split on commas and semicolons; duplicates removed. The first is named, the rest counted. Arabic counts follow the
   grammar: `ومستلم آخر`, `ومستلمَين آخرَين`, `و{n} مستلمين آخرين` (3 to 10), `و{n} مستلمًا آخر` (11 on); for
   invitations `مع ... ومدعو آخر`.
3. **Account**: named for outside servers, not for the robot's own (memory, mind, body). In Arabic a known account
   is spoken by its Arabic name (mail البريد, gmail جيميل, whatsapp واتساب, calendar التقويم, shop المتجر); an unknown
   one keeps its own name. In Arabic an e-mail address is spoken as its local part ("sara"); the phone shows it whole.
4. **First words**: the first 8 words of the body or item plus " ..." when longer (as today, pinned by
   `brain/tests/test_fix_review_app.py::test_b09`, lines 361-362). "this" is added for a send that has a body.
5. **Cost**: only the deep model has one (its cost class), as today.
6. **Undo** by kind: send, share, delete, invite, camera: cannot; lock, unlock, open, add to cart, create with no
   recipients: can; skill install: "you can remove it later"; forget: "you can undo it for {days} days", read from the
   retention config, not written in.
7. **Device** for a house call: the owner's name for the row from `policy.house_table`, otherwise the entity's words
   ("front door").
8. **The policy's reason is no longer spoken.** It goes to the phone and the event log.
9. **How to answer** is the last sentence, unchanged in English (`HOW_TO_ANSWER`, session.py line 183, kept as a flat
   English dictionary because `persona/tests/test_revc_persona.py` checks each value is in CHARACTER.md). Arabic
   lines in a new `HOW_TO_ANSWER_AR`, and a `HOW_TO_ANSWER_BY_LANG` map:
   - crown or phone: `للسماح: لمسة طويلة على تاجي، وللرفض: قول «لا».`
   - phone: `للسماح: من الهاتف المقترن، وللرفض: قول «لا».`
   - voice: `الجواب: نعم أو لا.`
   The way to answer does not change: crown hold of at least 1.0 s or the paired phone; a spoken yes counts only for a
   forget (`SPOKEN_YES_ANSWERS = ("mcp__memory__forget",)` in policy.py, unchanged).
10. The deep-model question moves into the module as `deep_question_text(lang)`; `_maybe_deep` (session.py line 1289)
    calls it instead of its written-in English sentence.
11. The "a spoken yes doesn't send anything" reminder gets an Arabic twin: `كلمة «نعم» وحدها لا ترسل شيئًا.`

### 2.2 The language rule (no model call)

`speech_language(text, previous)` counts words that contain an Arabic letter and words that contain a Latin letter.

- With no earlier language: the larger count wins; a tie or no letters at all gives English (the product default).
- With an earlier language: it switches only when the other side wins by at least 2 words; otherwise it stays.
- The question is asked in the language of the turn that made the call. `RishaApp` keeps `_speech_lang`, set in
  `hear()` from each heard text; the first turn of a session starts with none.

Prototype results (14 cases, all as expected):

| Heard text | Nothing before | After English | After Arabic |
|---|---|---|---|
| Send Omar a message | en | en | en |
| أرسل لعمر رسالة | ar | ar | ar |
| send عمر رسالة (mixed, 1 Latin, 2 Arabic) | ar | ar | ar |
| ارسل email لسارة | ar | ar | ar |
| ok | en | en | ar |
| تمام | ar | en | ar |
| (nothing heard yet) | en | en | ar |
| Yes نعم (tie) | en | en | ar |
| Send «مرحبا يا عمر» to Omar (quoted Arabic) | en | en | ar |
| 12:30 | en | en | ar |

A mixed sentence goes to the side with more words, and a short one-word answer never flips an ongoing conversation.
This is deliberately cruder than the reflex layer's `_ARABIC` test (any Arabic letter), because a quoted Arabic name
inside an English request must not switch the question.

### 2.3 The questions (at least 12 requests)

Word counts use the harness's rule (tokens that contain a word character, `persona/evals/run.py` `words()`). English
from the prototype as run; Arabic as refined in 2.1 rule 3 (the prototype's first Arabic for mail-to-five carried 4
Latin words, "sara", "example", "org", "gmail", and would fail the harness's Arabic-script rule of at most 2 Latin
words, `run.py` line 1253; the refined forms below all pass it).

| # | Request | Today (words) | New English (words) | New Arabic (words) |
|---|---|---|---|---|
| 1 | Mail to one person | 38 | I'll send this to Omar through mail: "I'll be late tonight"; it can't be undone. Hold my crown to allow it, or say no. (24) | سأرسل إلى عمر عبر البريد: «سأتأخر الليلة»، ولا يمكن التراجع عنه. للسماح: لمسة طويلة على تاجي، وللرفض: قول «لا». (19) |
| 2 | Mail to five (to 3, cc 2) | 42, said "and 2 more" | I'll send this to sara@example.org and 4 more through gmail: "The plumber comes at four"; it can't be undone. Hold my crown to allow it, or say no. (28) | سأرسل إلى sara و4 مستلمين آخرين عبر جيميل: «السباك يجي الساعة أربع»، ولا يمكن التراجع عنه. ... (24) |
| 3 | Message, long body | 42 | I'll send this to Mum through whatsapp: "Landed safely, the flight was long but fine, ..."; it can't be undone. Hold my crown to allow it, or say no. (28) | سأرسل إلى أمي عبر واتساب: «وصلت بالسلامة والرحلة كانت طويلة لكن تمام وبتصل ...»، ولا يمكن التراجع عنه. ... (25) |
| 4 | Add to cart (the purchase step that asks) | 36 | I'll add to the cart through shop: "coffee pods, 50"; it can be undone. Hold my crown to allow it, or say no. (23) | سأضيف إلى السلة عبر المتجر: «كبسولات قهوة، 50»، ويمكن التراجع عنه. ... (19) |
| 5 | Deep model | 17 | That needs my bigger model, which costs more. Hold my crown to allow it, or say no. (17) | هذا يحتاج نموذجي الأكبر، وتكلفته أعلى. للسماح: لمسة طويلة على تاجي، وللرفض: قول «لا». (14) |
| 6 | Lock | 43, no device | I'll lock the front door; it can be undone. Hold my crown to allow it, or say no. (18) | سأقفل الباب الأمامي، ويمكن التراجع عنه. ... (14) |
| 7 | Unlock a door | 39 | I'll unlock the front door; it can be undone. Allow it on your phone, or say no. (17) | سأفتح قفل front door، ويمكن التراجع عنه. للسماح: من الهاتف المقترن، وللرفض: قول «لا». (14) |
| 8 | Open the garage | 39 | I'll open the garage door; it can be undone. Allow it on your phone, or say no. (17) | سأفتح garage door، ويمكن التراجع عنه. ... (13) |
| 9 | Porch camera | 39 | I'll show the porch camera; it can't be undone. Allow it on your phone, or say no. (17) | سأعرض porch camera، ولا يمكن التراجع عنه. ... (14) |
| 10 | Install a skill | 31 | I'll install the skill: "plant-care"; you can remove it later. Hold my crown to allow it, or say no. (19) | سأثبّت المهارة: «plant-care»، ويمكن حذفها لاحقًا. ... (14) |
| 11 | Forget a note | 34 | I'll forget the note: "Omar's birthday is in May"; you can undo it for 7 days. Say yes or no. (20) | سأنسى الملاحظة: «عيد ميلاد عمر في مايو»، ويمكن التراجع عنه خلال 7 أيام. الجواب: نعم أو لا. (17) |
| 12 | Calendar invite, 2 attendees | 39, no attendee | I'll create an event for sara@example.org and 1 more through calendar: "Team lunch Thursday"; it can't be undone. Hold my crown to allow it, or say no. (27) | سأنشئ موعدًا مع sara ومدعو آخر عبر التقويم: «غداء الفريق الخميس»، ولا يمكن التراجع عنه. ... (23) |
| 13 | Tool with no Arabic verb | 38 | I'll archive page through notion: "Old plans"; it can't be undone. Hold my crown to allow it, or say no. (20) | سأنفّذ أداة من notion: «خطط قديمة»، ولا يمكن التراجع عنه؛ اسمها على الهاتف. ... (21) |
| 14 | Shell command | 33 | never asked: always refused (developer_tools_off), so no question is built | same |

"..." in the Arabic column is the answer line from 2.1 rule 9 (crown line, or the phone line for 7 to 9), counted in
the word totals. The prototype English range is 17 to 28 words, Arabic 13 to 25 (refined forms 14 to 25).

Where each element of spec leaf `brain/policy_defaults/confirmation_prompt` sits ("Says, in one or two sentences,
what will happen and through which account, to whom (the first recipient and how many more), the first words or the
item, what it costs when it costs anything (the deep model: its cost class), and whether it can be undone; then how to
answer ... The paired phone shows the same question with the full text"):

| Element | Sentence 1 position | Shown in rows |
|---|---|---|
| what will happen | the verb right after "I'll" / "سأ" | all |
| through which account | "through X" / "عبر X" | 1-4, 12, 13 |
| to whom, first and how many more | "to A and N more" / "إلى A و N ..." | 1-3, 12 |
| first words or item | the quoted part, 8 words then " ..." | 1-4, 10-13 |
| cost | "which costs more" (the deep model's class) | 5 |
| undo | the clause before the full stop | all |
| how to answer | sentence 2, last | all |

Purchases: a checkout or a buy with a price is refused before any question (rule never_moves_money, spec leaf
`brain/policy_defaults/connector_table/defaults_when_added/pay`: "never, locked"), so the purchase row is the cart step.

### 2.4 What the phone shows

`confirm_phone_text(req, lang)` returns: the spoken question, then the full body, every recipient (to, cc, bcc,
attendees) in full, the tool's full name and server, the policy's reason, and the answer window. It is put in the
existing `confirm_asked` event next to `question` and `confirm_by`; it is never written to disk by the brain (the
event log already redacts bodies, and the builder keeps it so). The phone page itself is not built this round; the
event carries what it will show. A test proves the field exists and holds every recipient.

### 2.5 The echo rule (fixes item 4 of section 1)

In `RishaApp._is_echo`: an answer of one or two words that contains a negation ("no", "stop", "don't", "cancel",
"لا", "وقف", "لا ترسل") cancels even when the question contains it. A yes fragment heard while the question is being
spoken stays an echo (a yes never counts by voice except for a forget, and an echo yes must not approve a forget).

### 2.6 Evaluation harness and cross-package check

- `persona/evals/run.py` `ConfirmDoor` reuses the app's functions, so the text follows by itself. Changes:
  - `ConfirmDoor._speech_lang`, set by `run_turns` from each scripted turn with the same `speech_language`.
  - `told_to` (line 299) today looks for three English phrases anywhere in the question. It must read only the last
    sentence and match the English and Arabic answer lines (`HOW_TO_ANSWER_BY_LANG` values), so a recipient called
    "Phone" cannot fake an answer method.
  - `spoken_answer` (line 306) is a copy of `hear()`'s block and must copy the new echo rule word for word; a test
    compares the two on the same 12 answers.
- `integration/tools/cross_check.py` `check_confirm_question` (line 517): keep its checks ("mail",
  someone@example.org, "2 more", first words, "hold my crown") and add: the Arabic question for the same call holds
  `عبر`, the count phrase and the Arabic crown line; every question is at most 30 words; the phone text holds every
  recipient. The two integration tests that plant old strings to make this check fail
  (`brain/tests/test_revc_integration.py` lines 250-269, `brain/tests/test_review_fixes.py` lines 387-397) keep
  working because they replace the function; they must still fail it.

### 2.7 Files and functions that change

- new `brain/risha_brain/app/confirm_text.py`: `speech_language`, `confirm_question_text(req, lang="en", names=None)`,
  `confirm_phone_text`, `deep_question_text`, `HOW_TO_ANSWER_AR`, `HOW_TO_ANSWER_BY_LANG`, `SPOKEN_YES_REMINDER`.
- `brain/risha_brain/app/session.py`: re-export; `RishaApp._speech_lang`; `hear()` sets it; `_confirm` passes the
  language and names and adds `phone_text` to the event; `crown_hold` reminder and the spoken-yes reminder by
  language; `_maybe_deep`; `_is_echo` (2.5).
- `persona/evals/run.py`: `ConfirmDoor`, `told_to`, `spoken_answer`, `run_turns`.
- `integration/tools/cross_check.py`: `check_confirm_question`.
- `persona/tests/test_round4_harness.py` lines 177-178: the regex `Before I send message (?:through \w+ )?to Omar`
  becomes `I'll send this to Omar(?: through \w+)?` (like for like: same scenario, same strength; it still requires the
  verb, the recipient and the optional account). This is the only existing test line that changes, and only because it
  pins the old wording. No assertion is dropped.
- Existing tests that keep passing unchanged (checked against the new wording): `test_revc_privacy.py` lines 145-149
  ("through gmail", "a@example.com and 2 more", "can't be undone", the crown line at the end, "undo it for 7 days"
  ending with "Say yes or no.", the unlock ending with the phone line); `test_app_session.py` lines 205 and 207;
  `test_fix_review_app.py::test_b09`.

### 2.8 Risks and how the design prevents them

- **A wrong verb promises something else.** No verb is guessed; an unknown tool gets "I'll archive page" (its own
  words) or the Arabic neutral `سأنفّذ أداة`. Test plants an unknown tool and checks no table verb appears.
- **The question tells a guest something.** A guest is never asked (spec leaf
  `brain/policy_defaults/confirmation/who_may_answer`); the builder adds no new path to `_confirm`.
- **The question reads out private text.** Only the first 8 words, as today; the rest only on the paired phone.
- **Language confusion leads to a wrong answer.** The answer line is fixed text and the decision does not depend on
  the language; a spoken yes still approves only a forget.
- **Dropping the reason hides why.** The reason goes to the phone and the event; the spoken undo clause carries the
  part the person needs.

### 2.9 Tests to add

`brain/tests/test_round6_question.py`:

| Test | Proves | Planted fault it must catch |
|---|---|---|
| test_q_12_requests_en_ar | each row of 2.3 gives the listed text, at most 30 words | a template that drops the undo clause |
| test_q_counts_cc_and_attendees | five recipients over to and cc give "and 4 more"; attendees are named | reading only the first recipient key (today's code) |
| test_q_arabic_counts | 1, 2, 3, 10, 11 extra recipients use the four grammatical forms | one form for all counts |
| test_q_unknown_tool_no_guess | unknown tool: own words in English, neutral verb in Arabic | a fallback verb "send" |
| test_q_arabic_script_rule | every Arabic question passes the harness's at-most-2-Latin-words rule | speaking the full address in Arabic |
| test_q_language_rule | the 10 rows of 2.2 | switching on any Arabic letter |
| test_q_answer_unchanged | spoken yes to a send still not an answer in both languages; forget yes still counts | a language branch that treats `نعم` as an answer |
| test_q_phone_text | `confirm_asked` carries `phone_text` with every recipient and the full body; nothing written to disk | a phone text that is cut to 8 words |
| test_q_spoken_no_echo | "No.", "no", "Say no", "لا" cancel at once; "yes" heard during the question stays ignored | today's `_is_echo` |
| test_q_deep_by_language | the deep question follows the language | the written-in English sentence |

Persona: `persona/tests/test_round6_harness.py`: `told_to` reads only the last sentence (planted recipient "Phone"
must not count); `spoken_answer` agrees with `hear()` on 12 answers (planted: an old copy). Cross-check: the extended
`confirm_question` must fail on a planted 40-word question and on a missing Arabic crown line.

### 2.10 How a reviewer checks it without trusting the designer

Run `python3 -c` with the new module on the 14 requests of 2.3 (the inputs are listed in appendix B) and compare the
text and word counts; run the new tests, then revert one rule at a time (planted faults above) and see each test fail;
run `integration/tools/cross_check.py --only confirm_question`.

## 3. G2: the owner's comfort devices with no question

### 3.1 Mechanism: a `[house]` line, not a policy change

The policy is right already (section 1). The model only needs the device ids. A new module
`brain/risha_brain/app/house_line.py`:

- `usable_rows(policy)`: rows whose `entity_class` is comfort, whose probe `house_class("turn_on", {entity})` is
  comfort, and whose name or area has no security word (door, lock, gate, garage, alarm, camera, siren, valve, safe,
  and their Arabic forms). The last filter is extra caution: a light called "Garage light" or in the area "Front door"
  is left out of the line (it can still be switched by its id; only its listing is dropped).
- `build_house_line(policy, connected)`:
  - not connected (no house table and no house server): no line;
  - guest with the switch off: `[house] guests can't use the house controls here; if asked, say: "<the spec's
    guests_not_allowed sentence with the owner's name>"`;
  - no usable rows: `[house] no house devices you may switch are set up yet`;
  - up to 30 rows and 1500 characters: `[house] devices you may switch now, by entity id: id; id "Owner's name"; ...`
    (names JSON-quoted, cut at 40 characters, only when they differ from the id's words);
  - more: `[house] N devices you may switch now; find the one meant with house_devices (words from the request, or a
    kind: light, climate, fan, media, blind, scene)`.
  - It never carries a device state, never a security or unclassed row, never a row count of security devices.
  - Cached by a hash of the sorted table, the role and the switch.
- A new mind tool `house_devices {words, kind}` that returns at most 20 usable rows matching the words (id and name
  only). Policy: added as `allow` under `connectors.mind` in `brain/risha_brain/data/policy_defaults.json` and to the
  guest patterns in `guest_safe_policy_config` (session.py line 236). For a guest with the switch off it returns the
  same sentence as the line. It reads `usable_rows`, so it cannot return a row the line would not show.
- The app inserts the line right after the `[state]` line (`state_block()` + "\n" + `[house]` + "\n" + text). The
  harness does the same in `Run.state_line` when the scenario's connectors include `homeassistant`.
- `brain/risha_brain/app/persona.py` `STATE_NOTE` (line 155) gets one sentence: "A [house] line, when present, lists
  the house devices you may switch now by entity id; call them directly; it is not spoken."

Rejected:

| Alternative | Why not |
|---|---|
| Let `list_entities {}` through for the owner | spec leaf `house_controls/unclassed`: "a call that names no single device ... takes the security class"; it would also send device states to the model |
| Put the whole table in the system prompt | the table changes on the local page; the prompt is cached and shared with the guest role |
| Resolve a name to an entity in the policy (`HassTurnOn {name}`) | already in the spec (`named_calls`), but it needs the house server's device list at decision time, which the product does not wire yet (`_servers()` offers only the in-process servers) |
| Let the model learn ids by asking the owner | the paid check shows it leads to questions and failures |

### 3.2 What the model is told, and when

From the prototype (appendix A, the evaluation household's table plus six planted rows):

| Case | Line given to the model each turn |
|---|---|
| Owner unlocked | `[house] devices you may switch now, by entity id: climate.living_room; light.ceiling; light.desk_lamp; light.hallway; light.kitchen; light.living_room; light.living_room_ceiling; light.living_room_lamp; light.reading_lamp; scene.goodnight; scene.movie; switch.kettle "Kettle plug"; cover.blinds "Study blinds"` (13 rows) |
| Owner locked (the speaker is a guest), switch off | `[house] guests can't use the house controls here; if asked, say: "Guests can't use the house controls here. Omar can turn that on in my set-up page."` |
| Guest, switch on | the same 13 rows as the owner |
| Guest, switch off | the guests-off line above |
| Empty table | `[house] no house devices you may switch are set up yet` |
| 200-row table | `[house] 145 devices you may switch now; find the one meant with house_devices (...)` |

Left out of every line: `light.garage_light` (security word), `light.porch` (area "Front door"), `cover.garage`,
`camera.porch`, `scene.away` (sets a lock), `fan.bedroom` (no class). `switch.kettle` is listed because the owner
classed it comfort, which the table allows (spec leaf `house_controls/classed_by`). A consistency check over every
listed row: each is decided `allow` for that speaker (OK). Build time for the 200-row case: 4.86 ms (mean of 20); the
cache key costs 0.106 ms per turn, so the cached line costs about 0.1 ms per turn.

### 3.3 Spec sentences satisfied

- `brain/policy_defaults/house_controls/owner_rule`: "Unlocked owner: comfort runs without a question."
- `brain/policy_defaults/house_controls/classes/comfort`: "the unlocked owner uses them without being asked".
- `brain/policy_defaults/house_controls/unclassed` still holds: the line lists only rows with a comfort class, and
  a call with no single device is still asked of the owner and refused to a guest; nothing in the policy changes.

### 3.4 Experiment: a comfort call naming one device

`turn_on {"entity": "climate.living_room"}` for the unlocked owner: `allow`, rule `house_comfort` (table in section 1,
script in appendix A). With the line, the model has the id and makes this call directly.

### 3.5 Risks

- **State leaks to the model or the cloud**: the line has no state; the entity ids and the owner's names were
  already sent when the model called a tool. Names are cut at 40 characters and quoted, so a name cannot carry
  instructions that read like part of the line.
- **A security device listed by mistake**: three independent filters (class, probe decision, security words) and a
  test that plants a lock row classed comfort by hand (`_locked_security` keeps it security; the test proves it is
  not listed).
- **Prompt size**: at most 1500 characters; the count form above that.

## 4. G3: guests

The same line and tool. What a guest can and cannot learn:

- **Can learn**: with the switch on, the ids and the owner's names of the comfort rows (spec leaf
  `brain/policy_defaults/guests`: "the comfort house controls (lights, scenes, climate, media players, blinds and
  shades) when the owner has allowed guests to use them"); with the switch off, only the spec's sentence.
- **Cannot learn**: that any security device exists, how many there are, any device state (spec leaf
  `house_controls/classes/security`: "reading their state (is the door locked, is the alarm set) is owner only too"),
  and whether an unlisted device exists (spec leaf `house_controls/refusal_lines/rule`: "The robot names no device
  state and does not say whether the device exists"). The guests-off line names no device at all.
- **Why "unclassed" still holds**: a guest's call to a device with no row, or with no single device, is still denied
  by the policy (`house_unclassed`); the line merely never offers those rows. The line is advice to the model; the
  policy decides.

A guest with the switch on who asks for the air conditioning: the model sees `climate.living_room` in the line and
calls it; the policy allows it (section 1). With the switch off: the model says the spec's sentence once; if it calls
the tool anyway, the policy refuses with the same sentence (`house_refusal`, policy.py line 970).

Tests for G2 and G3, `brain/tests/test_round6_house.py`:

| Test | Proves | Planted fault it must catch |
|---|---|---|
| test_line_owner_lists_comfort_only | the 13 rows, none of the six excluded | dropping the class filter |
| test_line_guest_switch | guest on: same rows; guest off: the sentence with the owner's name, no ids | listing rows with the switch off |
| test_line_every_listed_row_allowed | each listed id is decided `allow` for that speaker | a filter that disagrees with the policy |
| test_line_hand_classed_lock | a `lock.*` row marked comfort is not listed | trusting the row over `_locked_security` |
| test_line_no_state_no_security_count | no "on", "off", "locked", digits of security counts | printing state |
| test_line_200_rows | count form, under 1500 characters | the full list for any size |
| test_house_devices_tool | returns at most 20 usable rows; guest off gets the sentence; allowed in product and guest policy | returning raw table rows |
| test_line_in_prompt | app and harness put the line right after `[state]` | the app and harness drifting apart |

`integration/tools/cross_check.py` `check_guest_house_controls` (line 474) is extended: the line built by the brain for
the evaluation household lists no row the policy would refuse.

## 5. G6: the character text

Both copies, `persona/system_prompt.md` and `persona/evals/round4/bundles/B_tuned/system_prompt.md`, kept identical
(a test compares them):

1. New bullet under "Roles and confirmations" (after line 41): "House devices: a [house] line lists what you may switch
   now, by entity id; call that id directly, without asking for a device list. If it says guests can't, say its
   sentence once, kindly, and nothing more."
2. Added to the confirmation bullet (line 41): "don't repeat or translate its question."

`persona/skills/home-control/SKILL.md` step 1: "Use the id from the [house] line, or `house_devices` when the line
gives a count; never ask for the device list first." The pinned phrases stay: "only the owner's phone" and "Guests may
use it when the owner has allowed guests on the set-up page" (`persona/tests/test_revc_persona.py`).

These files are on the r7b record's allowed-drift list (`R7B_CHARACTER` in `brain/tests/test_review_fixes.py`
`test_i13`), so the frozen r7b record stays valid. Nothing else in the character changes.

## 6. G4: expressions that end at rest and do not add up

### 6.1 Cause

`brain/risha_brain/body/gestures.py` `GestureEngine._express` plays a "rel" frame as an offset from where the head is
when the expression starts. Attention, sleepy and sorry end away from where they began, so each repeat starts from the
last end and walks further.

### 6.2 Mechanism (tried on the copy, "v2")

Two keys in `brain/risha_brain/data/expression_map.json` under `frames`, read by `brain/scripts/gen_expressions.py`
into the generated `brain/risha_brain/data/expressions.json`, and played by `gestures.py`:

- `"start_from_rest": {"attention": ["N1", "N2"], "sleepy": ["N2", "H2"]}`: these joints play their offsets from the
  rest pose (`protocol/limits.json` `poses.neck_rest_cdeg`, read, not edited) instead of the current pose, so the end
  pose is the same every time. The generator refuses (GenError) a joint that is not played as an offset.
- `"end_at_start": {"sorry": 600}`: after its last frame, sorry moves the joints it played back to where they were when
  it began, in 600 ms, as yes and no already do. It is skipped when a halt came during the gesture. The 600 ms is
  counted in the generator's maximum-duration check (still the express tool's existing limit; not widened).

The authored frames in `persona/expressions.json` do not change (spec leaf `expression_rules[7]`: "persona/expressions.json
is the one authored copy of the keyframes"), which also keeps the frozen r7b record's hash of that file valid.

Code as tried (diff against the repository, about 45 lines in all):

```
gestures.py  expression_duration_s: + end_at_start_ms
             _REST = rest pose from load_limits()
             _express: base = start, with _REST for the start_from_rest joints; rel target = base + off * intensity
                       for ... else: if end_at_start_ms and not halted: move the rel joints back to start
gen_expressions.py convert_state: emit start_from_rest (GenError unless rel) and end_at_start_ms; count it in the max
```

### 6.3 End pose of every expression, before and after (degrees, default intensity 0.6, three plays from rest)

Rest: N1 -13.3, N2 25.3, H1 0, H2 0, H3 0.

| Expression | Before: end after play 1 / 2 / 3 | After: end after play 1 / 2 / 3 |
|---|---|---|
| attention | N1 -11.3 / -9.3 / -7.4; N2 24.5 / 23.7 / 23.0 | N1 -11.3, N2 24.5 each time |
| listening | H3 4.8 / 9.6 / 14.4 | unchanged (left open, 6.6) |
| thinking | H1 9 / 18 / 27; H2 6 / 12 / 15.3; H3 7.2 / 14.4 / 18 | unchanged (the reflex layer brings the head back when the model answers) |
| working | H1 66, H2 -15 each time | unchanged |
| joy, doubt, ask, refuse, yes, no | rest each time | rest each time |
| sleepy | N2 20.9 / 16.5 / 12.2; H2 -9 / -18 / -27 | N2 20.9, H2 -9 each time |
| proud | H2 9 / 18 / 27 | unchanged (left open, 6.6) |
| sorry | N2 28.1 / 30.9 / 33.8 | rest each time (N2 at most 28.1 during the play) |

At intensity 1.0: before, sorry N2 30 / 34.7 / 39.4, attention N1 -10 / -6.7 / -3.4, sleepy H2 -15 / -28 / -28 (held
at the envelope) with N2 down to 10; after, sorry ends at rest, attention -10 / 24 and sleepy -15 / N2 18 every play.
From a look to +20 or -20 deg head pitch, sleepy ends at -9 each time and sorry returns to the look pose.

### 6.4 Largest head angle against the allowed range

The allowed head pitch at revision C is -28 to 29 deg (spec leaf `expression_rules[7]`). Over all expressions, three
plays each at 0.6: **before -27 to 27 deg; after -16.8 to 27 deg** (the 27 is proud, unchanged; the -16.8 is working's
pass-through). Every target is still clamped by the envelope in the body tool, unchanged. One case reaches the -28
clamp both before and after: sorry started from a look of -20 deg (H2 is still played as an offset there, unchanged).
Sleepy from a look of +20 now moves 29 deg in one gesture instead of 9; it moves at the speeds the body tool already
enforces, which are not changed.

### 6.5 Checks on the copy

`brain/tests/test_revc_expressions.py`: 7 passed with no test change. Six brain files (`test_fix_review_app.py`,
`test_round4_fixes5.py`, `test_tools.py`, `test_app_session.py`, `test_revc_expressions.py`, `test_revc_privacy.py`):
244 passed. Persona suite: 108 passed. Cross-check `head_pitch`: 6 pass; `expressions_source`: 1 pass (the generated
file matches the generator). `persona/expressions.json` byte-identical to the repository.

A first version that edited `persona/expressions.json` and added a new "rest" mode was rejected: it changes a file
whose hash the frozen r7b record holds and that `test_i13` does not allow to drift, and it needed an existing test to
be extended.

### 6.6 Left open by rule

Listening, proud and thinking also add up (above). The ground rules allow only the named expression fix, so they are
not changed; listed in section 9.

### 6.7 Tests to add (`brain/tests/test_round6_expressions.py`)

| Test | Proves | Planted fault |
|---|---|---|
| test_sorry_ends_where_it_began | three plays from rest and from a look of +-20 end at the start pose | removing `end_at_start` from the map |
| test_attention_sleepy_same_end | three plays end at the same pose | removing `start_from_rest` from the map |
| test_generator_keeps_fields | the generated file carries both fields | the generator dropping them |
| test_generator_refuses_abs_joint | a start_from_rest joint played as abs is a GenError | silent acceptance |
| test_end_move_skipped_after_halt | a halt during sorry: no move back | moving after a halt |
| test_all_targets_inside_envelope | every target over 3 plays at 0.6 and 1.0 inside -28..29 | an offset that goes outside |

Optional: strengthen cross-check `head_pitch` with the three-play end poses.

## 7. G5: leftovers

### 7.1 A01: the model-name test reads the unseen sets

`persona/tests/test_persona.py::test_no_model_ids_outside_config` (line 103) walks all of `persona/` with `rglob`,
opening files in `evals/heldout_r9` and `evals/heldout_r10`. Change: walk with `os.walk` and drop those two folders
under `evals` before descending. On the copy (made without the unseen folders) the new walk reads the same 254 files as
the old one. Planted: a model id in a file under `evals/heldout_r10` is not reported (it is never opened); a model id
in a new file under `evals/round5` is reported (test fails as it should). Test to add: a unit test of the walk helper on
a temporary tree with both folders, proving they are never opened (monkeypatched `open` records paths).

### 7.2 N05: result files carry role names and a repository-relative folder

`persona/evals/run.py` `run_one` (line 1444) writes `"model": args.model`, `"judge_model": args.judge_model`, and line
1474 writes `bundle=str(persona_dir())`, an absolute path that names the machine's folders.

- New result files carry `model_role` ("voice", from `config.json` `agent_model`'s role), `judge_model_role` (the
  agent role), `routing_sha256` (hash of `brain/risha_brain/data/model_routing.json`), and `bundle` and `prompt_file`
  as paths relative to the repository, or `outside the repository: <folder name>`.
- A helper `result_roles(res)` in run.py returns the roles from either form (old: map the model field back through
  the routing file; unknown: "unrecorded"). Every reader in the visible tree goes through it. Today only `regrade`
  touches these fields (it writes `judge_model`); it switches to the new fields and drops the old ones on files it
  rewrites. `summary.json` gets `model_roles`.
- Old result files stay byte for byte; the builder checks with `git status` that no file under `results/` changed.
- Tests: new file shape (no absolute path, no model id); the helper reads both forms; planted: an absolute bundle
  path must fail the new test.
- Not reachable by the designer: readers inside `heldout_r9` and `heldout_r10` (never opened). The examiner of those
  sets must check them against `result_roles`.

### 7.3 M601: the temp file left when the disk is full

`brain/risha_brain/policy.py` `_atomic_write` (line 434): wrap the write, flush, fsync and rename in `try`; on any
exception remove the temp file and raise again (diff of 12 lines). Evidence above (1 file before, 0 after). Test: plant
`ENOSPC` by monkeypatching `os.fsync` (or the file's write) to raise; assert no `.tmp` file is left, the old file is
unchanged and the error propagates. Planted fault: the unfixed function must fail the test.

### 7.4 Stale words

- `persona/README.md` line 190 heading "## Revision C (prepared 2026-12-16; in force only when the founder adopts
  revision C)" becomes "## Revision C (official since 2026-12-18)".
- `persona/README.md` line 68 "(2026-12-16, revision C install copy; see VERIFICATION.md)" becomes "(2026-12-16, on
  the revision C install copy before the landing; see VERIFICATION.md)".
- `persona/VERIFICATION.md` line 506 heading "## Revision C install copy (2026-12-16, not installed)" keeps its date
  (it records what was true then) and gets one line under it: "Update 2026-12-18: installed by the landing; revision C
  is official."
- Check: `grep -n` of the three lines before and after; `docs/check_docs.py` still passes.

## 8. Safety and privacy, all goals together

| Risk | Where it could come from | What prevents it |
|---|---|---|
| A guest reaches a security device | the line, the new tool | policy unchanged; line and tool list only rows decided `allow`; tests plant a lock row |
| A guest learns a security device exists | the line's count form, the tool's empty answer | the count counts only usable rows; the tool returns the same "nothing found" whether or not a security row matched |
| A spoken yes approves more than a forget | the Arabic answer words | `SPOKEN_YES_ANSWERS` unchanged; test_q_answer_unchanged |
| Movement outside the envelope | G4 | body tool clamp unchanged; generator max duration unchanged; new envelope test |
| Device state to the cloud | the line | no state in the line; test |
| Private text spoken aloud | the question | 8 words, as today |
| Absolute paths in result files | N05 | repository-relative paths; test |

## 9. What this design does not reach

1. **Arabic wording reviewed by a native Gulf speaker**: the Arabic is plain Modern Standard Arabic written by the
   designer; a native review is needed before the founder hears it. The fallback for a missing verb is fixed and safe.
2. **The phone page**: only the text it will show is designed (in the event); the page is not built.
3. **Role wall**: when the owner locks and a guest speaks, the model's conversation (and its recap) carries over, so a
   guest could hear a summary of what the owner said earlier. This is older than this round and not one of the goals.
   Recommended: clear the recap and start a new model session when the role changes from owner to guest. Its delay was
   not measured.
4. **Listening, proud and thinking** also add up when repeated (section 6.3); left unchanged because only the named fix
   is allowed this round.
5. **Readers inside the unseen sets** (N05): not opened by rule; the examiner checks them.
6. **The name-call route** (`HassTurnOn {name}`) still needs the house server's device list at decision time, which the
   product does not wire; the line makes it unnecessary for comfort devices.
7. **No paid run**: whether the model now uses the ids (the paid check's class 4a) can only be shown by a paid run,
   which was not allowed here. The harness tests show the line is present and correct.

## 10. Build order

1. M601 (`_atomic_write` and its test).
2. A01 (the walk and its test).
3. G5(d) stale words.
4. G4 (map keys, generator, gestures, regenerate with `brain/scripts/gen_expressions.py`, tests).
5. G1 English (module, session wiring, `test_round4_harness` line 177-178 like for like), then Arabic, then the echo
   rule, then the harness door, then the cross-check.
6. G2/G3 (line, tool, policy defaults entry, guest pattern, STATE_NOTE, app and harness insertion, cross-check, tests).
7. G6 (both prompt copies identical, the skill step).
8. G5(b) N05 (new fields, helper, regrade, tests).
9. Update the brain test count in `brain/VERIFICATION.md` with `brain/scripts/doc_counts.py`; run every check below.

## 11. Checks the builder must run (all, after the last change)

Counts are today's at the start commit; new tests add to them.

| Package | Command (from `robot/`) | Today |
|---|---|---|
| design | the budgets check named in `design/rev-c/landing/LANDING.md` | 583 pass, 5 warnings |
| protocol | protocol test suite | 334 passed |
| firmware | ctest and the scenario runs | 187 tests, 93 scenario runs |
| brain | `cd brain && python3 -m pytest -q` | 1377 passed, plus the new tests |
| brain docs count | `brain/scripts/doc_counts.py` then the count in `brain/VERIFICATION.md` | matches |
| persona | `cd persona && python3 -m pytest -q tests` | 108 passed, plus the new tests |
| persona tools | `validate_expressions.py`, `check_skills`, `evals/run.py --validate`, `run_r7b.py --check`, the r8 `--check` | pass |
| expressions | `python3 brain/scripts/gen_expressions.py --check` | pass |
| cross-package | `python3 integration/tools/cross_check.py --build` | 18 pass, plus the extended checks |
| integration | `integration/run_all.sh` | pass |
| cad | cad tests | 32 pass, 1 expected |
| drawings | drawings tests | 155 |
| sim | sim tests | 52, 2 expected failures |
| docs | `docs/check_docs.py` and its test | pass |
| git | `git status` and `git diff --stat` | only the files named in this page |
| hashes | sha256 of `design/spec.json`, `design/rev-c/spec.json`, `protocol/limits.json` | unchanged (spec starts 7c9fa276, limits 9dc2e59b) |

Speed tests: the three brain 5 ms tests may miss on a shared computer; run each failed one alone 5 times and report the
counts; run any other failing timing test alone 3 times. The limit is never widened. In the copy's full brain run
during this design, all three passed.

Every walk over `persona/` in these checks must exclude `evals/heldout_r9`, `evals/heldout_r10`,
`evals/results/r9` and `evals/results/r10`.

## Appendix A: the policy experiment (re-run it)

Run against a copy of `robot/` with no edits; argument: the folder holding `robot/`.

```python
import json, sys
from pathlib import Path
COPY = Path(sys.argv[1]); sys.path.insert(0, str(COPY / "robot" / "brain"))
from risha_brain.policy import Policy
clock = lambda: 1000.0
table = json.loads((COPY / "robot/persona/evals/owner_connectors.json").read_text())
calls = [("mcp__homeassistant__turn_on", {"entity": "climate.living_room"}),
         ("mcp__homeassistant__turn_off", {"entity": "climate.living_room"}),
         ("mcp__homeassistant__turn_on", {"entity": "light.desk_lamp"}),
         ("mcp__homeassistant__turn_on", {"entity": "scene.movie"}),
         ("mcp__homeassistant__list_entities", {}),
         ("mcp__homeassistant__turn_on", {}),
         ("mcp__homeassistant__turn_on", {"entity": "light.garden"}),
         ("mcp__homeassistant__turn_on", {"entity": "lock.front_door"}),
         ("mcp__homeassistant__HassTurnOn", {"name": "living room"}),
         ("mcp__homeassistant__call_service", {"domain": "light", "service": "turn_on", "entity_id": "light.desk_lamp"})]
def mk(role, switch):
    p = Policy(clock=clock, config=None)
    p.house_table = {k: dict(v) for k, v in table["house"].items()}
    p.config.setdefault("connectors", {}).setdefault("servers", {}).update({s: dict(v) for s, v in table["servers"].items()})
    p.guest_house_allowed = switch
    if role == "owner":
        p.unlock_owner("local_page")
    return p
for role, switch in (("owner", False), ("guest", True), ("guest", False)):
    p = mk(role, switch)
    for tool, inp in calls:
        d = p.decide(tool, inp)
        print(role, switch, tool.split("__")[-1], inp, d.behavior, d.rule, p.house_class(tool, inp)[0])
```

## Appendix B: inputs of the 14 requests (for the question tests)

1. `mcp__mail__send_message {to: "Omar", body: "I'll be late tonight"}`, crown or phone
2. `mcp__gmail__send_email {to: ["sara@example.org", "b@example.org", "c@example.org"], cc: ["d@example.org", "e@example.org"], body: "The plumber comes at four"}`
3. `mcp__whatsapp__send_message {to: "Mum", message: "Landed safely, the flight was long but fine, I will call you after dinner tonight"}`
4. `mcp__shop__add_to_cart {product_id: "coffee pods, 50"}`
5. the deep model (no tool input)
6. `mcp__homeassistant__lock_lock {entity_id: "lock.front_door"}`, crown or phone
7. `mcp__homeassistant__lock_unlock {entity_id: "lock.front_door"}`, phone
8. `mcp__homeassistant__cover_open {entity_id: "cover.garage"}`, phone
9. `mcp__homeassistant__camera_snapshot {entity_id: "camera.porch"}`, phone
10. `mcp__mind__install_skill {name: "plant-care", description: "Reminds you to water the plants"}`
11. `mcp__memory__forget {text: "Omar's birthday is in May"}`, voice
12. `mcp__calendar__create_event {title: "Team lunch Thursday", attendees: ["sara@example.org", "omar@example.org"]}`
13. `mcp__notion__archive_page {title: "Old plans"}`
14. `Bash {command: "rm -rf build"}`

The Arabic rows use the same calls with Arabic bodies where the person spoke Arabic. Names in these inputs are the
evaluation fixtures' made-up people.
