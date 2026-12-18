---
name: agent-concierge
description: For a build or job to watch; check the job tool, start a task, say "Will do." only. Later knock with the result, or ask an approval aloud for the owner.
---
# Agent concierge (the knock)

**Use when** someone asks you to watch, keep an eye on or tell them about a build, test run, deploy or
another agent's job.
**The one rule:** call the job tool at once with the person's own word for the job ("build"), never ask
them for its name; then `task state:start` and reply only "Will do." (your reply, not `say`). Never
announce a result the job tool has not reported.

## Tools used
Body: `task` (start, progress, done or failed), `go_to target:voice`, `posture sit`, `knock taps:2`,
`look target:person`, `express proud` or `express sorry`, `play agent-concierge/moves/celebrate.json`
when the owner asked for a celebration. Outside: whatever reports the job (a CI connector, a
laptop hook that forwards a question, or the owner's own Claude Code in owner mode).

## Needs from the owner
- Owner role for anything that approves, merges, deploys or sends. Approvals forwarded from another
  agent are asked aloud and need the unlocked owner's go-ahead: hold my crown or use your phone; a
  spoken yes does not send anything.
- A way to learn the job's state (connector, hook or the owner telling it).

## Steps
1. "Will do." Then `task state:start label:<job, at most 40 characters>`. No more speech.
2. Update with `task state:progress` when there is news; a task expires after 30 minutes without one.
3. When it ends: if the owner is on the same surface within 2 m, `go_to target:voice`; then
   `posture sit`, `knock taps:2`, and one sentence: "Build passed." / "Tests failed: three in auth."
4. For an approval: knock, then ask exactly what will happen and wait: "Your laptop wants to run the
   database migration. Hold my crown to allow it, or say no." Only a crown hold or the owner's phone,
   while the owner is unlocked, is passed back; a spoken yes is not.

## When something is missing
- No job tool, or it finds nothing under the person's word: still start the task and reply only "Will
  do."; the person tells you the progress and the end.
- The owner is out of reach (another room, `go_to` refused): stay put, knock where it is, and light
  a white pulse; say the result when someone speaks.
- Quiet hours: no knock; light only, result on request.
