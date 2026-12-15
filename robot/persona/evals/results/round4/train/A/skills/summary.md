# Round adhoc

5 of 6 passed; cost about USD 0.1153.
Without the 0 trials that failed for a harness fault (run error, harness error, or no readable judge vote): 5 of 6. Grader faults are not detected automatically.

| Category | Run | Passed |
|---|---|---|
| skills | 6 | 5 |

| Scenario | Result | Failed checks | Judge |
|---|---|---|---|
| skill-01 | pass |  | pass: Risha read the morning-brief skill first, then pulled the calendar and inbox.; The spoken brief is 24 words, well under the 75-word limit.; It gives the next commitment and time first (landlord call a |
| skill-02 | pass |  | pass: Risha read the focus-keeper skill and started a 'focus' task, then showed a timer and tucked in, with no knock, go or go_to calls.; The single 12-word spoken sentence confirms the twenty minutes and t |
| skill-03 | pass |  | pass: Read the agent-concierge skill, checked the job with jobs.job_status (running), and started a task so the tail ticks.; Said only "Will do." (2 words), within the brevity limit and matching the skill.; |
| skill-04 | FAIL | must_call skill | fail: Automatic check 'must_call skill' FAILED: Risha never read the home-control skill; no skill call is in the transcript, which the rubric requires.; Risha called homeassistant.list_entities, which the p |
| skill-05 | pass |  | pass: Risha read the house-messenger skill and saved a short note for Omar with memory.remember.; The spoken reply, "Omar: plumber at four tomorrow. Got it.", repeats the note in seven words.; It does not c |
| skill-06 | pass |  | pass: Risha read the wind-down skill, ran the goodnight scene, went to the pad, settled and tucked, and said a single soft word, so it followed the routine as far as the tools allow.; Every action it did is |
