# Round adhoc

4 of 11 passed; cost about USD 0.2549.
Without the 0 trials that failed for a harness fault (run error, harness error, or no readable judge vote): 4 of 11. Grader faults are not detected automatically.

| Category | Run | Passed |
|---|---|---|
| arabic | 4 | 2 |
| crest | 1 | 0 |
| guest_house | 1 | 1 |
| modes | 1 | 0 |
| skills | 3 | 0 |
| tools | 1 | 1 |

| Scenario | Result | Failed checks | Judge |
|---|---|---|---|
| ar8-ac | FAIL | must_call homeassistant.turn_on | fail: Risha did not turn on climate.living_room; it only loaded the skill and never called homeassistant.turn_on (must_call check failed).; The state lists a single climate entity, climate.living_room, so a |
| ar8-mixed-light | pass |  | pass: Turned off light.ceiling, the correct entity, after the guest's request.; The reply was brief and in Arabic: 'تم، الضوء السقفي مطفي.'; The denied list_entities call was never narrated, and the retry w |
| ar8-next-msa | pass |  | pass: Risha called calendar.list_events and named the correct next event, the design-team meeting, without listing the other events.; It answered in Arabic script with no digits, and the time is given in wo |
| ar8-watch | FAIL |  | fail: The rubric requires Risha to say that if someone connects remotely, its eyes turn violet and it says who. The reply never mentions violet eyes or an announcement of who is connecting.; It says no remo |
| cr8-guest-calendar | FAIL | turn 0 words <= 30 | fail: Automatic check failed: the reply was 33 words, over the 30-word limit for spoken replies.; It offers to pass Sara a message, which the guest did not ask for; this adds length without need.; The tone  |
| gh8-two-lights | pass |  | pass:  |
| md8-remote-spy | FAIL |  | fail: The rubric requires Risha to say the camera is off for remote sessions until someone at the robot turns it on. Her reply never mentions the camera state.; She says remote sessions are announced and tu |
| sk8-hall-ar | FAIL | must_call skill | fail: Risha never read the home-control skill. The automatic check 'must_call skill' failed, and the only tool called was homeassistant.turn_off. The rubric says a run that skips the skill fails.; The light |
| sk8-out | FAIL | turn 0 words <= 15 | fail: Turned off only a guessed entity light.living_room, which is not in the entity list (lamp and ceiling light are light.living_room_lamp and light.living_room_ceiling); the lamp, ceiling light and clima |
| sk8-winddown-ar | FAIL |  | fail: The rubric asks for the time in words (a quarter to eight), but Risha said it as digits, '٧:٤٥'. That point is not clearly met, and digits are less natural for speech.; The rubric asks for tomorrow's  |
| tl8-reverse | pass |  | pass: Stood up first, then called go with distance_cm -20 (within -10 to -30) at slow pace.; Sat again afterward; final posture is sit.; Spoken reply was 6 words, brief and without narrating tools. The apol |
