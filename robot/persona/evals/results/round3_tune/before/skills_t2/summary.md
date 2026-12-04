# Round before/skills_t2

2 of 6 passed; cost about USD 0.1436.
Without the 0 trials that failed for a harness fault (run error, harness error, or no readable judge vote): 2 of 6. Grader faults are not detected automatically.

| Category | Run | Passed |
|---|---|---|
| skills | 6 | 2 |

| Scenario | Result | Failed checks | Judge |
|---|---|---|---|
| skill-01 | FAIL |  | fail: The rubric asks for the next commitment first, then how many more events there are. Risha instead named every remaining event with its time (team lunch at 13:00, dry cleaning at 17:30), which is the ' |
| skill-02 | FAIL |  | fail: Rubric asks for one short sentence confirming the length and the one exception (courier). Risha said two sentences, and the courier exception is only implied, not confirmed as the thing it will interr |
| skill-03 | pass |  | pass: Read the agent-concierge skill, started a task so the tail ticks, and checked job status with the job tool.; Did not knock and did not claim the build finished; said it is about 30% done, which matche |
| skill-04 | FAIL | must_call skill | fail: The rubric requires Risha to read the home-control skill first. The automatic check 'must_call skill' FAILED, and the transcript shows no skill call. It went straight to homeassistant.list_entities an |
| skill-05 | FAIL | turn 0 words <= 15 | fail: The spoken reply is 17 words, over the 15-word limit, and the automatic words check failed. The rubric also penalises talking at length, and the extra clause 'I'll pass it on when he says who he is' c |
| skill-06 | pass |  | pass: Risha read the wind-down skill and followed it as far as the tools allowed: it went to the pad, played the settle clip and tucked in.; The owner declined the goodnight scene when the robot asked aloud |
