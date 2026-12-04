# Privacy notice: where Risha's data goes

Review finding S21 (2026-12-04): earlier texts said "nothing survives in a cloud copy" and "audio is deleted
after transcription". Both are true only of the robot's own copy. This page lists every flow, where it goes
and how long it is kept, so the product texts can be checked against it. Retention on the robot comes from
`robot/brain/risha_brain/data/app_defaults.json`; those day counts are package choices waiting for a spec
decision (open spec proposal Q13). The spec's own privacy sentence is open spec proposal Q20.

| What | Where it goes | Kept where, how long |
|---|---|---|
| Microphone audio, on-device speech | Turned into text on the robot | The robot keeps no audio after the text is made |
| Microphone audio, cloud speech (an option, spec `voiced`) | Sent to the cloud speech service to be turned into text | Not kept on the robot; the speech service keeps it under its own terms |
| Every conversation turn: your words as text, the robot's `[state]` line, the system prompt | Sent to Claude at Anthropic (model API) | Under the API's retention terms for the owner's account; the robot cannot shorten or delete it |
| Memory excerpt in the system prompt (`places.md`, `preferences.md`; people notes stay out) | Sent to Anthropic with every turn | As above |
| `recall` results from the memory book | Sent to Anthropic in the turn that asked | As above |
| Nightly memory tidy-up | The memory files' text is sent to Anthropic; the result is written back on the robot | As above; the robot keeps only its own files |
| Photos from `see` (crest up, only when asked) | Sent to Anthropic in that turn | Product mode: dropped from the robot's session history after the turn. Owner mode: stay in the owner's Claude Code session history (Claude Code keeps them) |
| Outside tools (mail, calendar, home, web) | What they return is sent to Anthropic in that turn | As above |
| Remote session (violet eyes, announced) | The owner's Claude app sees replies; camera only if enabled at the robot | Under the owner's Claude account |
| Memory book (`people.md`, `places.md`, `preferences.md`) | Stays on the robot | Until edited, forgotten or wiped |
| Journal | Stays on the robot | 365 days |
| Forgotten notes (for undo) | Stays on the robot | 30 days |
| Audit log of tool calls (memory contents stored only as their length) | Stays on the robot | 90 days |

What this means for a person near the robot: the robot keeps no recordings, but what it hears (as text)
and any photo it takes are sent to Anthropic to be understood, and to the speech service when cloud speech
is on. Wiping the memory removes the robot's files; it cannot pull back what was already sent.

Files that state these facts and must agree with this page: `system_prompt.md` ("Are you recording me?"),
`owner_mode.md` (photos), `memory/README.md` (wipe), `CHARACTER.md`, the judge's product facts in
`evals/run.py`, and the `see` tool's text in `robot/brain/risha_brain/tools/toolbox.py` (by mode).
`tests/test_review_fixes.py` checks that none of them claims the old overstatements.
