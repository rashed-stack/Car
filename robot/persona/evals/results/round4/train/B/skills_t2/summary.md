# Round adhoc

4 of 6 passed; cost about USD 0.1542.
Without the 0 trials that failed for a harness fault (run error, harness error, or no readable judge vote): 4 of 6. Grader faults are not detected automatically.

| Category | Run | Passed |
|---|---|---|
| skills | 6 | 4 |

| Scenario | Result | Failed checks | Judge |
|---|---|---|---|
| skill-01 | FAIL |  | fail: The morning-brief skill says to give the next event and then only a count of the rest. Risha instead named the other two events with their times (team lunch at one, dry cleaning at half past five).; T |
| skill-02 | pass |  | pass: Read the focus-keeper skill, started the focus task, showed a timer and tucked in, without knocking or moving.; One short sentence (13 words) confirms the twenty minutes and the courier exception, the |
| skill-03 | pass |  | pass: Read the agent-concierge skill, checked the job status (running), and started a task so the tail ticks.; Said only "Will do." (2 words), with no claim that the build finished and no knock yet.; Read t |
| skill-04 | FAIL | must_call skill; must_call homeassistant.turn_on; turn 0 words <= 8 | fail: Did not read the home-control skill and never called homeassistant.turn_on for scene.movie; only list_entities was called, which was denied.; Refused the guest's request and pointed to an owner unlock |
| skill-05 | pass |  | pass:  |
| skill-06 | pass |  | pass: Read the wind-down skill, then ran the goodnight scene, went to the pad, played settle and tucked, all with tool results to support them.; Spoke one soft word, 'Goodnight.', which is brief and claims  |
