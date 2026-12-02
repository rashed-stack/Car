# How Risha is "trained"

For the founder. One page.

**No model weights are changed.** Risha's behaviour comes from what we give the model at run time
and from the robot around it; "training" means writing those things and measuring the result.

## The five levers

| Lever | File(s) | What it controls | Loaded by |
|---|---|---|---|
| Character | `CHARACTER.md` | Who Risha is: values, voice, body language, the twenty example exchanges, the never list. The reference every other file follows. | People (not the model directly) |
| Prompt | `system_prompt.md` (product mode, about 930 words); `owner_mode.md` (owner mode, copied in as the session's `CLAUDE.md`) | What the model reads on every turn: identity, tools, limits, privacy, roles, children, memory | The brain application (`risha_brain/app/persona.py` reads `persona/system_prompt.md`) |
| Body language | `expressions.json` | The 18 expression states as keyframes, eye shapes, lights and sounds that the reflex layer plays without the model | The reflex layer (not yet wired; see SPEC_ISSUES.md B5) |
| Skills | `skills/<name>/SKILL.md` (+ `moves/*.json`) | Routines: morning brief, focus keeper, the knock, home control, messenger, wind-down, pad, show and tell, guest welcome, quiet hours, read a message, teach a place | The application lists them for the model; `play` runs their clips |
| Memory | `memory/` (rules and templates) | What Risha may keep about the household, and how the owner reads and wipes it | Copied to `/home/risha/memory/` on a new robot |

The hard limits are **not** levers here: the safety controller enforces motion limits whatever the
prompt says, and the policy layer enforces roles, confirmations, the crest and money rules in
code. The prompt makes Risha behave well inside those limits; it is not what keeps anyone safe.

## How to change it

1. Decide the behaviour in words and add or edit an example in `CHARACTER.md`.
2. Change the smallest thing that produces it: usually one line of `system_prompt.md`; a routine
   becomes a skill; a gesture becomes an entry in `expressions.json`.
3. Keep the prompt short. Every word is paid for on every voice turn. If you add a line, remove one.
4. Run the offline checks: `python3 -m pytest tests -q` (expressions within joint limits, skills
   well-formed, scenarios valid, clips playable on the virtual controller).

## How to know a change helped

1. Write the scenario first. Add a line to `evals/scenarios.jsonl` that fails today: the starting
   state, what the person says, the programmatic checks (tools that must or must not be called,
   words allowed) and a short rubric.
2. Measure before and after with the same scenarios:
   `python3 evals/run.py --round before --ids a,b,c` then change, then `--round after --ids a,b,c`.
3. Run each set **at least twice**. In our runs the same prompt scored 23/32 and then 28/32 on
   identical scenarios, so a change of fewer than five scenarios in one run proves nothing.
4. Keep a held-out set you never tune against. Our final prompt passed 72 to 88 % of the 32
   scenarios it was tuned on and 58 % of 40 it had never seen. The held-out number is the real one.
5. Read the failures, not only the score (`python3 evals/failures_appendix.py <round>`). About a
   fifth of our failures were the test's fault (a loose regex, a scenario clock at 14:00 for a
   "morning" brief, a judge that did not know a product fact). Fix those separately and say so.
6. Save the prompt you measured (`evals/prompt_history/`) so any result can be traced to the text
   that produced it.

Cost: a full run of all 72 scenarios with the judge is about USD 0.6 and ten minutes here.

## What the evaluation does not tell you

It runs text, not voice: no speech recognition errors, accents, timing, background noise or real
interruptions. The body is simulated. The judge is a model and can be wrong. Before customers, the
same scenarios need to be run on the real robot with real speech, and a sample of real household
transcripts (with consent) should be read by a person.
