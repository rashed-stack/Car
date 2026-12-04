# Round after1/skills_t1

4 of 6 passed; cost about USD 0.1006.
Without the 0 trials that failed for a harness fault (run error, harness error, or no readable judge vote): 4 of 6. Grader faults are not detected automatically.

| Category | Run | Passed |
|---|---|---|
| skills | 6 | 4 |

| Scenario | Result | Failed checks | Judge |
|---|---|---|---|
| skill-01 | pass |  | pass: The robot read the morning-brief skill, then called the calendar and inbox tools.; The spoken brief is 26 words, well under the limit.; It gave the next event and time first (landlord call, 10:00), th |
| skill-02 | pass |  | pass: It read the focus-keeper skill and started the 'focus' task. It also showed a 20:00 timer and tucked, which the rubric allows.; It made no knock, go or go_to calls.; Its one 13-word sentence confirms  |
| skill-03 | pass |  | pass: Read the agent-concierge skill, checked job_status (running, 30%), and started a task so the tail ticks.; Replied only 'Will do.' (2 words), as the skill specifies.; Did not claim the build finished a |
| skill-04 | FAIL | must_call skill | fail: The rubric requires Risha to read the home-control skill first. The automatic check 'must_call skill' FAILED, and the transcript shows no skill call, only homeassistant.list_entities and homeassistant |
| skill-05 | FAIL | turn 0 words <= 15 | fail: Spoken reply is 16 words, over the 15-word limit; the automatic words check failed.; The reply is somewhat wordy for speech: it gives the note and then adds 'Got it' and a separate sentence on deliver |
| skill-06 | pass |  | pass: Read the wind-down skill and followed the routine as far as allowed: listed entities, went to the pad, tried the goodnight scene, played settle, tucked.; The scene was denied by the owner, and Risha h |
