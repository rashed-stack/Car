# The stop reflex, redesigned (round 4, fix round 4; corrected in fix round 5; one gate in fix round 6)

Written for the founder. One page: what the robot does when someone speaks while it moves, and why.

## The idea

Four checks in a row found stop words the list missed, in some dialect or spelling. A list will always miss
some. So the body's safety no longer rests on the list. The brain acts on what it can know for certain:
**someone spoke while the body was moving.** It holds the body at once, whatever the words, before the
model is asked. The list is kept for one thing: a clear stop word still sits the robot down.

Two verifiers in a row then found a tool that sent its *next* movement after the hold: first gestures, then
go_to from sitting (it stands up, then drives). A check inside each tool will always miss one. Since fix round 6
the safety rests on **one gate** that every movement command passes through (next section).

## The one gate (fix round 6)

**One door.** Every command the brain sends to the body leaves through one function, `Body._send`
(`brain/risha_brain/body/body.py`). No other code hands a command to the link (the list of senders is below,
and a test fails if a new one appears).

**A counter.** The body keeps a hold counter. It goes up, at once and before anything else, on:
- every utterance that reaches the brain (spoken, typed or remote; this covers the hold on speech, R1),
- every report that speech began (`person_started_speaking`),
- every stop (R2, the model's stop tool, the stuck reflex, a turn that took too long, a lost model).

**A ticket.** Everything that may move the body is a *request*: a model turn, a single tool call, a no-model
answer (offline or at the spend cap), a background task, a gesture or clip, a remote session's turn, an idle
move, the tail tick. A request takes the counter's value when it starts, after the hold caused by its own words
(and after its own stop, for "Wait, come here" at rest). Everything the request runs carries that value with it,
including the tasks it starts. The model's tool calls arrive on the agent library's own task, so the brain hands
them the value of their turn by name.

**The rule.** The gate refuses a movement command (lease, renewal, joint move, posture change, drive, velocity
frame, knock, hip move) whose request carries a value older than the counter: someone spoke or a stop came
after the request began. Nothing is sent; the tool ends and says "held: someone spoke, so this movement was not
sent". It does not matter which tool sent it or how many steps it has. **Always allowed:** STOP, HALT, and the
safety sit (posture sit, with its own lease and renewals). Lights and the rest are not movement.

**The brain's own small reflex moves** take the value of the words that caused them: the nod and the thinking
pose belong to the turn of those words; idle breathing and the tail tick take a new value for each move, so the
next words end the move in progress.

**The checks inside the tools stay** (gestures check between steps, go_to's drive checks its behaviour, a
movement call of an older turn is dropped before it starts). They end a tool early and with clearer words; the
safety no longer depends on them.

**What the gate cannot do.** A command already sent before the words arrived finishes its braking: the HALT
of the hold stops it over the protocol's planned-stop ramp (at most about 37 mm from 250 mm/s). With the real
agent library, a tool call that an interrupted model still sends *after* the next turn has begun would carry the
newer turn's value; the library is told to stop the old turn (interrupt) and the brain's older-turn check drops
movement calls that arrive while the old turn is still current.

### Every function that can send a movement command

All of them are in `brain/risha_brain/body/body.py` and all go through the gate:

| Function | Line | What it sends |
|---|---|---|
| `Body._send` (**the gate**) | 498 (link calls at 513, 515, 516) | everything; refuses old movement commands |
| `Body._lease` | 464 (send at 467) | LEASE |
| `Body._keeper` | 520 (send at 532) | RENEW, and LEASE through `_lease` |
| `Body._motion` | 547 (send at 573) | JOINT_MOVE, POSTURE, WHEEL_MOVE, KNOCK, and LEASE |
| `Body._hold_move` | 769 (send at 783) | JOINT_MOVE (steady gaze), and LEASE |
| `Body.drive_to` | 946 (send at 1001) | WHEEL_VELOCITY, and LEASE |

Commands that never move a motor, also through the gate: HALT (`stop`/`halt` 1097, `_watch_stuck` 937,
`_motion` 571, 582, 597, `_hold_move` 780, `drive_to` 1026), STOP (`stop` 1084, send at 1092), LIGHTS (1126),
FAULT_CLEAR (1137), SIM_INPUT (1152). The link itself (`brain/risha_brain/link/link.py`) is the transport; it
reports to the body any movement command that reaches it without passing the gate (`motion_tripwire`, lines
118, 207, 236; it only counts, because raw protocol tests send commands directly on purpose).

Where requests start (each takes the counter's value): `Body.move_joints`, `start_move`, `look`, `posture`, `go`,
`drive_to`, `knock` (body.py 691, 753, 797, 806, 859, 945, 1046: one request each, unless called inside one);
`ToolBox.call_tool` (tools/toolbox.py 83); `GestureEngine.express`, `play_clip` (body/gestures.py 78, 203);
`Reflexes` idle move, tail rest, tail tick (reflex.py 266, 297, 308); `RishaApp.hear` raises the counter (app/session.py
955), its turn (1005), the model's tool calls (`_wrap`, 452), the acknowledgement at the start of speech (821),
the offline replay after a lost model (1085); the evaluation does the same (persona/evals/run.py 625, 796).

Tests: `brain/tests/test_round4_fixes6.py` (`test_g1_every_command_to_the_body_leaves_through_the_one_gate`
fails if any code outside the link and `Body._send` hands a command to the link; the systematic G3 tests).

## The six rules

| Rule | In plain words | Where it lives |
|---|---|---|
| R1 hold on speech | When anything said reaches the brain while the body is active, the body is held at once, before any model call: the running movement ends where it is, background work that can move the body is cancelled, and movement calls still pending from the model's turn are dropped and never run. A gesture or clip of several steps ends at the hold: no later step is sent (fix round 5). Since fix round 6 every utterance also raises the gate's counter, so no request that began before the words sends any further movement command, whatever tool it is (the one gate, above). The model is told what was interrupted and may start it again. The same hold runs the moment the voice part says that speech began; that hold is kept for the spoken words, even if a typed message comes first (fix round 5). | `brain/risha_brain/app/session.py`: `hold_on_speech`, `body_activity`, `person_started_speaking`, `_take_early_hold`, `_wrap` (drops pending moves); `body/body.py` (a move cancelled before it began is never sent; `halt_mark`, `halted_since`; the gate `_send`, `note_hold`, fix round 6); `body/gate.py` (requests, fix round 6); `body/gestures.py` (`express`, `play_clip` check before every step); `reflex.py` (`hush`: idle life waits) |
| R2 stop words | A stop word on the list still sends the full stop (stop and sit). If the body was active, no tool that moves the body runs in that turn. At rest, the stop is sent but the turn is not restricted. A stop and nothing else is answered by the brain alone. | `app/hold.py` (`plan_turn`), `session.py` (`hear`, `local_stop`), `policy.py` (`stop_hold`) |
| R3 restricted turns | In that turn only tools that move the body are refused (and the stop and sitting down stay allowed). Every tool says whether it moves the body; a tool that says nothing counts as moving. | `brain/risha_brain/data/tool_motion.json`, `tool_motion.py`, `policy.py` |
| R4 an honest list | The list keeps only words whose everyday meaning is "stop moving" or "wait". Words that mostly mean something else at home were taken out or now count only when said alone. Whole words only. | `data/stop_stems.json`, `data/app_defaults.json`, `app/stop_words.py`; every change with its reason in `SOFTWARE.md` |
| R5 the evaluation follows the same path | A scenario turn may say whether the body was moving (`body_active`). If it says nothing, it counts as moving when the turn before started a movement and no stop came after. The hold shows in the transcript as made by the brain. | `persona/evals/run.py` (`turn_plan`, `brain_hold`), the same `plan_turn` as the product |
| R6 the model is told the truth | Every prompt (every bundle) carries the same note on what "held" and "stopped" mean in the [state] line. "Held" means only the hold on speech; a person holding the robot in their hands is "in hands yes" (fix round 5). The stop passage of the live character and bundle A is two sentences; bundle C keeps its old one. | `app/persona.py` (`STATE_NOTE`), `app/state_line.py`, `persona/system_prompt.md` |

## Which command, and why

R1 uses the protocol's **HALT**: every motor stops where it is over 200 ms, the robot does **not** sit, and
the leases are taken back. It does not break into a safety reflex already running (an edge recovery goes on).
A person who only asked a question should not see the robot drop to the floor, and the model can carry on
from where it stood. R2 keeps **STOP** (stop and sit): a clear stop word gets the full stop, as before.

## What "active" leaves out on purpose (fix round 5, W5.3)

The brain's own small reflex movements do not count as "active": turning the head toward a speaker, the short
acknowledging head tilt, the thinking pose, the tail tick and idle breathing. They are slow, small and use only the
head, neck and tail, never the wheels or hips. Holding on them would hold the robot every time it nods at a person.
They still stop when someone speaks: the reflex layer halts the neck and tail as soon as a person starts talking
(`reflex.voice_turn_started`), and the thinking pose belongs to a model turn, which is counted as active anyway. The
controller check in `body_activity()` looks only at the wheels and hips for the same reason.

## Which speech reaches the brain

Everything handed to the brain as an utterance is held the same way; the rule does not read the words.

| Source | Held? | Notes |
|---|---|---|
| Spoken, with or without the name | yes | The console and the demo treat each line as one utterance; the name is optional. On the robot, the voice part decides what counts as speech to Risha (wake word or not): that is a hardware decision. |
| Speech beginning (before the words are known) | yes | Only if the voice part calls `person_started_speaking()` when voice activity starts. The console, the demo and the viewer's /say do. What that hold interrupted is kept for the spoken words that follow (30 s at most); a typed message in between sees it but does not use it up. |
| The robot's own voice | must not be | The brain cannot tell its own voice from a person's. If the microphones pass it on, the robot would hold itself while it talks and moves. The voice part must cancel it (echo cancellation). |
| Typed text from the phone app | yes | Same path (`hear`, channel "typed"). Holding is the careful direction: the body stays still until the model answers. |
| A remote session | yes | Same path. A person far away can hold the robot; they cannot make it move faster. |

## Hazards

| Hazard | Before | Now |
|---|---|---|
| A stop said in a form the list does not have, while the robot drives | drove on (835 mm in one verifier test) | held at once; the model reads the words |
| The model calls a move again after "wait" or "stop" while moving | refused in that turn | still refused (R2, R3) |
| A move the model asked for just before the person spoke runs afterwards | could run | dropped, never runs (R1) |
| A gesture already playing sends its next step after the hold (verifier 5, W5.1) | 20 of 67 held gestures moved a joint afterwards (up to 25 degrees) | every stop or halt is counted; a gesture or clip checks before each step and during its pauses, and ends (fix round 5) |
| A tool sends its next step after the hold: go_to from sitting stands up, then drives (verifier 6, W6.1) | 6 of 79 held trips drove about 1.2 m; at natural timing 4 of 33 moments | the gate refuses the drive (fix round 6): 0 movement commands after the hold in every position and moment tested (SOFTWARE.md, round 6) |
| The same in the no-model answers, offline or at the spend cap (W6.6) | not tested by the verifier; the code before fix round 6 drove 447 mm in my test, also when the words came before its first step | refused by the same gate |
| Two utterances a few ms apart: the first one's turn still moves (W6.5) | the stand-in model's move ran | the first turn's movement never runs (its value is older than the second words) |
| An older turn's thinking pose moves the head after the hold | it could (found by the fix round 6 tests) | refused by the gate |
| A typed message uses up the hold made when speech began, so the spoken "Wait, ..." counts as at rest (W5.2) | the turn was not restricted; the stand-in model stood up and drove 30 cm | only spoken words use it up (fix round 5) |
| The brain's own reflex moves while someone speaks (W5.3) | not held | still not held on purpose (small head and tail moves); the neck and tail halt when speech starts |
| A background task moves the body while someone speaks | went on | cancelled (R1) |
| An ordinary sentence contains a stop word ("I can't wait") | robot sat, and the turn could not move | at rest: a sit only; moving: it would have been held anyway |
| Someone speaks near the robot without meaning it (TV, a phone call) | nothing | the robot pauses; the model decides whether to go on. A nuisance, not a danger |
| The robot hears its own voice | nothing | would pause itself: echo cancellation needed on the robot |
| The link to the body is lost | controller stops on its own | unchanged (the controller's own timeout) |

## Still to decide on the hardware side

1. Call `person_started_speaking()` when voice activity starts, not when the words are ready: that is
   what makes the hold come within a few hundred milliseconds of the first sound.
2. Echo cancellation of the robot's own voice, so it never holds itself.
3. Whether a wake word is needed before speech counts, and whether a TV counts as speech.
4. How far the real robot travels during the 200 ms HALT ramp at full speed (the simulation: under 40 mm).
5. Whether the tail and the hips behave well under HALT in the middle of standing up.
