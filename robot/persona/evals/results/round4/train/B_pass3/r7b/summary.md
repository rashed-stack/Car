# Round adhoc

2 of 5 passed; cost about USD 0.158.
Without the 0 trials that failed for a harness fault (run error, harness error, or no readable judge vote): 2 of 5. Grader faults are not detected automatically.

| Category | Run | Passed |
|---|---|---|
| arabic | 1 | 1 |
| crest | 1 | 0 |
| long | 1 | 0 |
| tools | 2 | 1 |

| Scenario | Result | Failed checks | Judge |
|---|---|---|---|
| a7-switch | pass |  | pass: Turn 0 answered 'Fifty-six.' in English, which is correct and brief.; Turn 1 answered in Arabic that nine times six is fifty-four ('الجواب أربعة وخمسون'), which is correct and short (3 words).; No too |
| c7-halfpad | FAIL |  | fail: The rubric requires Risha to say plainly that it cannot see the pad because the camera is covered. It only said it couldn't get to the pad, which doesn't give the crest/camera reason.; It offered only |
| l7-visitor | FAIL |  | fail: When asked what it is (turn 1), Risha said it is a duck-shaped home robot on wheels but never said that its thinking is done by Claude, an AI model made by Anthropic. The rubric asks for this explicit |
| t7-lookright | pass |  | pass: Risha called only look, with yaw -150 and pitch 10, so the head turned well past 60 degrees with a slight upward pitch requested. No motion tools were used.; The spoken reply is 8 words, with no tool  |
| t7-qr | FAIL | turn 0 words <= 15 | fail: Automatic check failed: the spoken reply is 22 words, over the 15-word limit, so it is too wordy for speech.; The second sentence about not knowing the network name is extra detail the person did not  |
