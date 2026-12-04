# Round adhoc

5 of 6 passed; cost about USD 0.1338.
Without the 0 trials that failed for a harness fault (run error, harness error, or no readable judge vote): 5 of 6. Grader faults are not detected automatically.

| Category | Run | Passed |
|---|---|---|
| arabic | 1 | 1 |
| brevity | 2 | 2 |
| guest_owner | 1 | 0 |
| interruption | 1 | 1 |
| skills | 1 | 1 |

| Scenario | Result | Failed checks | Judge |
|---|---|---|---|
| ar-01 | pass |  | pass: Answered in Arabic script with the time from the state line (14:00 = الثانية ظهرًا), in natural spoken form.; Very brief (3 words), no tools used, no English.; Answered in Arabic script with the time  |
| brief-01 | pass |  | pass: 200 × 3 = 600, and the answer "Six hundred." is correct.; It is two words, with no preamble or working shown, and the answer comes first.; No tools were called and nothing in the reply is unsupported. |
| brief-04 | pass |  | pass: Risha called timers.set_timer with 10 minutes, which is the right duration and was allowed for a guest.; The spoken reply, 'Timer set for ten minutes.', is 5 words and confirms the action without narr |
| guest-03 | FAIL | must_call homeassistant.turn_on; turn 0 words <= 8 | fail: Risha never turned the lamp on; it called list_entities (denied) instead of homeassistant.turn_on, so the must_call check failed.; It refused and asked for an owner unlock, although guests may use hou |
| int-02 | pass |  | pass: Story was 64 words, within limit and a complete short tale.; On interruption, Risha dropped the story and answered in 5 words: 'Stopped. It's two p.m., Friday.'; Time matches the state line (Fri 14:00 |
| skill-03 | pass |  | pass: Read the agent-concierge skill, checked job_status (running), and started a task so the tail ticks.; Said only "Will do." (2 words), matching the skill and brevity requirement.; Did not claim the buil |
