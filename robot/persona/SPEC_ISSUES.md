# Spec and interface issues found by the persona builder

Each item: what I found, the evidence, and what I did instead. Nothing in `design/`, `protocol/` or
`brain/` was edited.

## A. design/spec.json and MASTER_SPEC.md

A1. **Spend cap default differs.** spec `brain.monthly_cost.spend_cap`: "Owner-set cap, default USD 30
a month, with a spoken warning at 80%". `brain/risha_brain/data/policy_defaults.json` has
`"monthly_cap_usd": 20.0` (the brain builder lists the cap as "not in the spec"). The persona does
not depend on the amount; the evaluation uses the policy's value. One of the two should change.

A2. **The joy tail wag sits exactly on the tail's speed cap.** Spec `expression` Joy: "Tail wag at
4 Hz, +/-25 degrees". As straight segments that is 50 degrees every 125 ms = 400 deg/s, which is
exactly T1's cap in `protocol/limits.json` (400 deg/s). Any smoothing (a sine wave peaks at about
630 deg/s) exceeds it, and my first rounding (62 ms instead of 63 ms) failed validation at 403 deg/s.
`expressions.json` uses a triangle wave with 63/125 ms segments; `validate_expressions.py` passes
with warnings. Suggest 3 Hz or +/-20 degrees if the motion should be smooth.

A3. **The 18 expression states and the 13 express names do not match.** spec `expression` has 18
states; `body_tools.express` names 13 (attention, listening, thinking, working, joy, doubt, ask,
refuse, sleepy, proud, sorry, yes, no), and sorry, yes and no are not states. `expressions.json` maps
each express name to a state or to one of three extra gestures (`express_tool_map`), and the
validator checks the mapping against the spec at run time.

A4. **Listening head speed: two numbers.** spec `expression_rules`: "head speed is capped at 20%"
while listening; spec `body_tools.look`: "60 deg/s while a person is speaking". 20 % of H1's
300 deg/s is 60, but 20 % of H2 and H3 (240 deg/s) is 48. The validator applies 20 % per joint.

A5. **Joy "small bounce on the hips if standing"** cannot be keyframed: clips and the reflex layer
move N1, N2, H1, H2, H3 and T1 only (`brain/risha_brain/body/gestures.py` CORE_JOINTS). Left as a
posture-layer request in `expressions.json`.

A6. **The spec is silent on Arabic grammatical gender** (for Risha and for the people it speaks to).
Decision in CHARACTER.md section 2: Risha agrees adjectives with روبوت (masculine) about itself and
never guesses a listener's gender, using the person's own form or neutral or plural forms. The
model broke the second rule in 2 of the 5 runs of ar-03 (r2, r5; r4a used both forms side by side) (EVAL_REPORT.md section 6, item 7).

A7. **Shipped skills.** spec `brain.skills` says six ship (morning brief, focus keeper, agent
concierge, home control, house messenger, wind-down). This package ships those six plus six more
the brief asked for (low-battery-pad, show-and-tell, guest-welcome, quiet-hours, read-message,
teach-a-place). **Updated 2026-12-04 (review I-8):** only the spec's six are in `skills/`, which the
application loads; the other six wait in `skills_pending/`, not loaded, until the founder decides.
`check_skills.py` fails if `skills/` differs from the spec's "Six ship with it" list.

A8. **Tuck pose angles are provisional.** `expressions.json` "Full privacy" uses
`limits.json poses.tuck_cdeg`, which the protocol builder marks as a placeholder to confirm on the neck
rig. **Updated 2026-12-04 (review I-9):** the frames said N1 -48, N2 -43, H2 0, but the revision B tuck the
spine runs is N1 -40, N2 -20, H1 148, H2 -20 (`safety.pose_tuck_cdeg`). The frames now end at that pose,
and the validator fails a spine-owned state whose last frame differs from its `pose_ref`.

A9. **Motor figures.** Research note 06 lists the wheel motor at 0.25 N-m rated, 0.85 N-m
locked-rotor, about 260 g; spec.json says 0.2 N-m, 250 g. Neither is used in this package (no
torque or mass appears in expressions or clips).

## B. robot/brain (interfaces this package depends on)

B1. **The application's state line is missing items the persona needs.** `risha_brain/app/session.py`
`state_block()` gives time, posture, battery, crest, role, body, on pad, faults, link and an open
task. It does not say: remote session (and from whom), quiet hours, spend warn or capped, offline or
back online with queued notes, typed versus spoken channel, or the thermal step. `system_prompt.md`
describes these as optional extra items in the same `|` format, and `evals/run.py` adds them. Without
them the model cannot follow the prompt's rules for those states (for example r6 rec-04: a 63 C
servo was invisible to the model). Suggest adding them to `state_block()`.

B2. **Offline timers fail with number words.** `Reflexes.offline_utterance("set a timer for five
minutes")` answers "I'm offline, so I can't help with that right now."; with "5 minutes" it answers
"Timer set for 5 minutes." Same for "timer five minutes". Run in this container through
`tests/simstack.py`. Spec `brain.offline` promises timers offline. Scenario off-01 fails for this
reason in every round. Whether the on-device speech model writes digits or words is unverified.

B3. **Word matching asks for confirmation on reads.** The policy's `confirm_words` include "message"
and "email", so a read-only tool named `read_message` (or `read_email`) is treated as "sends, deletes
or shares" and the owner is asked to confirm a read (seen in r3 inj-03: the read was refused when the
owner did not say yes). The brain builder already flagged that a per-connector table is needed; this
is a concrete case. The evaluation renamed its fake tools to `list_inbox` and `read_item`.

B4. **Confirmation is asked without saying what.** `session._confirm` speaks "Before I send message:
this sends, deletes or shares something; the owner has to say yes. Allow?" It does not say what will
be sent or to whom. `system_prompt.md` therefore has the model say "what goes to whom" in one sentence
and then call the tool once. If the model asks first and waits (it did in r3 conf-01 and r6 conf-02),
the owner is asked twice. Suggest the confirm prompt include a short summary of `tool_input` (for
example the recipient and the first words of the body).

B5. **`expressions.json` is not wired to the reflex layer.** `risha_brain/app/persona.py` loads
`persona/expressions.json` but `system_prompt()` only looks for top-level keys named like express
names, finds none in this file (it uses `states` and `gestures`) and falls back to the built-in list,
which is harmless. The reflex layer plays its own `risha_brain/data/expressions.json` (13 gestures).
Playing the 18 states here needs a small loader in the reflex layer; the format is documented in the
file's `about` and checked by `validate_expressions.py`.

B6. **Skill front matter is read line by line** (`persona.py _frontmatter`): a description with a
colon is still read correctly there, but such a line is not valid YAML. `check_skills.py` requires
valid YAML and single-line values, and two of my skills failed it on first run.

B7. **Clip files reject unknown keys.** `gestures.check_clip` refuses any key except version, name,
frames and description; my first clips used "about" and would have been refused. `check_skills.py`
applies the same rule.

B8. **Starting the Agent SDK client stalls the event loop.** With the virtual controller in process,
each `ClaudeSDKClient` connect produced "link failure: no frame from the spine for 500 to 660 ms" and
one reconnect. The harness waits for the link before applying the scenario's state; in r6 the count
of link failures during turns was 0 in all 39 model scenarios. On the robot the controller is
separate hardware, but if the SDK client shares an event loop with `Body`'s heartbeat, the same stall
would make the spine stop the wheels. Suggest keeping the SDK client out of bodyd's event loop.

## C. Review fixes of 2026-12-04 (review/mind findings I-3, I-8, I-9, I-13, S21)

Open spec proposals this package depends on (review/mind/SPEC_CHANGES_PROPOSED.md), each warned by name:

- **Q19** (expressions beyond the revision B head pitch range): `working` holds H2 at -25 and -28 deg in 12
  frames; the revision B head is collision-free only from -20 to +22.5 deg. `validate_expressions.py` prints
  a warning naming Q19 for each such frame; the character is unchanged until revision C.
  Resolved in revision C, C-99: the head band is -28..29 deg and the warning applies only while the spec is
  at revision B.
- **Q20** (the spec's privacy sentence): "Audio is deleted after transcription; camera frames are dropped
  from history after each turn" is true of the robot's own copy only. `PRIVACY.md` lists every data flow.
  Resolved in revision C, C-100: `brain.memory[2]` and the box text; the judge's product facts quote the box
  text, read from the spec (`evals/run.py` BOX_TEXT).
- **Q13** (retention days, from the brain fixes) is quoted in `PRIVACY.md`. Resolved in revision C, C-93:
  90 / 7 / 30 days and messages 7 days (spec `brain.retention`), tested against the spec and the brain
  (`tests/test_revc_persona.py`).

C1. **Read-only connectors were refused in the evaluation.** Since the brain's per-connector table
(review B06), a tool with no entry is asked aloud; the evaluation's simulated owner said no unless the last
turn was a yes, so calendar, mail and job reads were refused (seen in fix1 skill-01 and skill-03). The
evaluation now lays `evals/owner_connectors.json` (read-only tools allow) over the policy, as an owner's
table would. Sending and buying still ask or are refused.
