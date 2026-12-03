# Risha persona package

Risha's character and its "training": who it is, how it speaks and moves, what it will and will not
do, the skills it ships with, its memory rules, and an evaluation that runs the real model in the
simulated body. No model weights are changed; "training" here means the prompt, examples, skills,
memory rules and evaluation. Nothing here was tested on hardware.

## What the application loads

| File | Used by | Notes |
|---|---|---|
| `system_prompt.md` | Product mode: the Agent SDK application's whole system prompt (`risha_brain/app/persona.py` already reads `persona/system_prompt.md`) | About 930 words. Expects a `[state] ...` line before each user turn (format in the file; extra items listed in SPEC_ISSUES.md B1) |
| `owner_mode.md` | Owner mode: copy the part below its line into the owner's Claude Code working directory as `CLAUDE.md`, next to an `.mcp.json` listing the `body` server | Not evaluated with a model (see VERIFICATION.md) |
| `skills/` | Both modes: copy or link the folders into `~/.claude/skills/` (or point the application's skills directories here) | 12 skills; `play` clips in `agent-concierge/moves/` and `wind-down/moves/` |
| `expressions.json` | The reflex layer (not yet wired, SPEC_ISSUES.md B5) | 18 spec states + yes/no/sorry gestures, absolute joint angles in degrees |
| `memory/templates/` | Copied to `/home/risha/memory/` on a new robot | Rules in `memory/README.md` |
| `CHARACTER.md` | People: the reference for every other file | 20 example exchanges in English and Arabic |

## Commands

```
cd robot/persona
python3 validate_expressions.py          # expressions vs spec states and protocol/limits.json
python3 check_skills.py                  # skill front matter, sections, tool names, clip limits
python3 -m pytest tests -q               # all offline checks, including mutation tests and clip playback
python3 evals/run.py --validate          # scenario file
python3 evals/run.py --selftest          # build every scenario's simulated robot, no model
python3 evals/run.py --round NAME --ids body-01,crest-03    # real model + judge
python3 evals/run.py --round NAME --pick 16                 # round-robin over the 16 categories
python3 evals/run.py --round NAME --all                     # all 72 (about USD 0.6, 10 minutes)
python3 evals/failures_appendix.py NAME  # every failure of a round as Markdown
```

The evaluation needs `claude_agent_sdk` and model access; set `RISHA_EVAL_SCRATCH` to a scratch
directory. Model identifiers live only in `evals/config.json`.

## Layout

```
CHARACTER.md            character bible (who, voice, body, situations, 20 examples, never list)
system_prompt.md        product-mode system prompt (the version evaluated in rounds r4 to r6)
owner_mode.md           owner-mode project instructions
expressions.json        18 expression states as playable data
validate_expressions.py checker for expressions.json
skills/<name>/SKILL.md  12 skills (+ moves/*.json clips in two of them)
check_skills.py         checker for skills
memory/README.md        memory layout and rules; memory/templates/ the starting files
evals/scenarios.jsonl   72 scenarios in 16 categories (edit this file directly)
evals/run.py            evaluation runner (simulated robot from robot/brain, Agent SDK, judge)
evals/config.json       models, turn limits, concurrency
evals/failures_appendix.py
evals/prompt_history/   the prompt text used in each round
evals/results/<round>/  one JSON per scenario + summary.json + summary.md
tests/test_persona.py   offline tests (no model)
EVAL_REPORT.md          rounds, pass rates, every failure, changes, what still fails
TRAINING.md             one page for the founder: how to change Risha and measure it
SPEC_ISSUES.md          problems found in the spec and in robot/brain
VERIFICATION.md         commands run here and their output
PROGRESS.md             build log for interrupted runs
```

## Headline numbers

Final prompt: 26/32 (81 %) on the scenarios it was revised against (r5), 23/32 and 28/32 on two
identical earlier runs (r4a, r4b), and **23/40 (58 %) on 40 held-out scenarios** (r6). Details and
every failure: `EVAL_REPORT.md`.

Round 2 (2026-12-03) re-graded r6 with a corrected judge (27/40), changed the prompt by cause and
re-ran all 72: 60 to 65 of 72 over two runs of the final prompt; r6 is now a seen set (35/40). Details:
`evals/round2/TUNING_NOTES.md`.
