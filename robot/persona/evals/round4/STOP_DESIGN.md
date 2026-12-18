# The stop reflex, redesigned (round 4, fix round 4; corrected in fix round 5; one gate in fix round 6; the gate reaches into the link in fix round 7; the hold never waits for the link in fix round 8)

Written for the founder. One page: what the robot does when someone speaks while it moves, and why.

## The idea

Four checks in a row found stop words the list missed, in some dialect or spelling. A list will always miss
some. So the body's safety no longer rests on the list. The brain acts on what it can know for certain:
**someone spoke while the body was moving.** It holds the body at once, whatever the words, before the
model is asked. The list is kept for one thing: a clear stop word still sits the robot down.

Two verifiers in a row then found a tool that sent its *next* movement after the hold: first gestures, then
go_to from sitting (it stands up, then drives). A check inside each tool will always miss one. Since fix round 6
the safety rests on **one gate** that every movement command passes through (next section). Verifier 7 found the
gate's two gaps: it looked before the command waited its turn on the link, and it let every sit through. Fix round
7 closes both (below). Verifier 8 found that the gate held, but the hold itself could come late: its HALT waited its
turn on the link behind a light whose answer was lost, and a listed stop word's STOP waited for that HALT. Fix round 8
sends the hold's HALT the way STOP is sent and sends STOP first for a listed word (below, "The hold never waits").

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

**The rule.** The gate refuses a movement command (lease, renewal, joint move, posture change, sit included,
drive, velocity frame, knock, hip move) whose request carries a value older than the counter: someone spoke or a
stop came after the request began. Nothing is sent; the tool ends and says "held: someone spoke, so this movement
was not sent". It does not matter which tool sent it or how many steps it has. **Always allowed:** STOP and HALT.
STOP makes the controller sit by itself: that is the safety sit. Lights and the rest are not movement.

**The gate looks again at the last moment (fix round 7, W7.1).** A command can wait a moment for the link while
another command (a light, a status read, a lease renewal) is on it. The gate's question ("is this request older
than the counter?") is handed to the link with the command. The link asks it again once the command holds the
link, right before the frame is written, and again before any retry. If someone spoke meanwhile, the frame is never
written and the tool ends with "held". A STOP also makes every movement command still waiting for the link give
up. There is no wait between this last check and the write.

**No sit is exempt (fix round 7, W7.2).** Until fix round 6 every POSTURE sit passed the gate, whichever request
sent it: the model's sit, the sit at the end of a trip to the pad, the offline "sit" answer. Now a sit is an
ordinary movement of the request that asked for it. A sit asked for by the newer words is a new request and still
goes; a listed stop word still sits the robot (STOP).

**The brain's own small reflex moves** take the value of the words that caused them: the nod and the thinking
pose belong to the turn of those words; idle breathing and the tail tick take a new value for each move, so the
next words end the move in progress.

## The hold never waits (fix round 8, W8.1)

**The hold's HALT goes ahead.** The link to the body answers one command at a time: a command waits for its answer
before the next one is written (PROTOCOL.md 6.2). STOP has always had its own place: it is written at once, and a
command still waiting for its answer is given up. Until fix round 8 the hold's HALT was an ordinary command: it
waited behind a light or a status read, and when that command's answer was lost it waited for up to two more tries
(the verifier measured 46 ms late with one lost answer, 96 ms with two; up to three answer timeouts, 150 ms, are
possible). Now the hold's HALT (and only it) is sent the way STOP is sent: it does not wait; the command that waits
for its answer is given up. If that command moves nothing (a light, a status read, a fault clear), it is sent again
as a new command once the HALT is answered, so the light is not lost. If it is a movement command, it is given up
for good and its tool ends "held". While the HALT waits for its answer, no other command is written (only STOP may
be), so there is never more than one ordinary command waiting for an answer. A STOP gives up a waiting HALT, as it
gives up any other command (`link.py` `request`, `_halt_request`, `_stop_request`; `body.py` `halt(urgent=True)`,
`_send`; `session.py` `hold_on_speech`, `_urgent_halt`). Every other HALT the brain sends (the end of a movement,
the stuck reflex, a refused command) is an ordinary command, as before: it must not give up another request's
command.

**A listed stop word sends STOP first.** Since fix round 4 the brain held first and sent the STOP of a listed word
only after the hold's HALT was answered. Now `hear()` checks the list first: for a listed word it reads what was
going on (so the turn is still restricted), sends STOP at once, and then holds. For any other words the hold comes
first, as before. The evaluation does the same (`run.py`: the brain's stop before its hold).

**The checks inside the tools stay** (gestures check between steps, go_to's drive checks its behaviour, a
movement call of an older turn is dropped before it starts). They end a tool early and with clearer words; the
safety no longer depends on them.

**What the gate cannot do.** A command already written before the words arrived finishes its braking: the HALT
of the hold stops it over the protocol's planned-stop ramp (at most about 23 mm from the top speed of 180 mm/s, revision C; 37 mm from the revision B 250 mm/s; figures from `brain/scripts/stop_design_figures.py`). Until fix round 8
this document said the hold's HALT "may wait one round trip" behind another command; that understated it (W8.1): with
lost answers and retries it could wait up to three answer timeouts (150 ms). Since fix round 8 it does not wait at
all; what remains is the time to write one frame on the real serial link (not measured). With the real agent
library, a tool call that an interrupted model still sends *after* the next turn has begun would carry the newer
turn's value; the library is told to stop the old turn (interrupt) and the brain's older-turn check drops movement
calls that arrive while the old turn is still current (W7.7: not tested with the real library). A movement call that
arrives while no turn is open at all is refused since fix round 8 (W8.4).

### Every function that can send a movement command

All of them are in `brain/risha_brain/body/body.py` and all go through the gate (line numbers as of fix round 8):

| Function | Line | What it sends |
|---|---|---|
| `Body._send` (**the gate**) | 504 (link calls at 533 STOP, 535 stream, 537 the hold's urgent HALT, 538 every other command; 535, 537 and 538 carry the gate's check) | everything; refuses old movement commands |
| `Body._lease` | 464 (send at 467) | LEASE |
| `Body._keeper` | 546 (send at 557) | RENEW, and LEASE through `_lease` |
| `Body._motion` | 571 (send at 596) | JOINT_MOVE, POSTURE (sit included), WHEEL_MOVE, KNOCK, and LEASE |
| `Body._hold_move` | 792 (send at 806) | JOINT_MOVE (steady gaze), and LEASE |
| `Body.drive_to` | 969 (send at 1024) | WHEEL_VELOCITY, and LEASE |

The gate's last check, in the link (`brain/risha_brain/link/link.py`): `Link.request` 229 asks it at 268, inside
the link's lock and right before the write, and gives up a movement command when a STOP was sent while it waited
(265); `Link.stream` 294 asks it at 305 before the write; `Link._transact` 378 asks it before a retry (387). Since fix
round 8 `Link.request` sends an urgent HALT through `_halt_request` (357) before the lock (257); a movement command
that the urgent HALT gave up (368) is never written again.

Commands that never move a motor, also through the gate: HALT (`halt` 1120, send at 1127, urgent only from the hold;
`_watch_stuck` 960, `_motion` 594, 605, 620, `_hold_move` 803, `drive_to` 1049), STOP (`stop` 1107, send at 1115),
LIGHTS (1150), FAULT_CLEAR (1161), SIM_INPUT (1176). The link itself is the transport; it reports to the body any
movement command that reaches it without passing the gate (`motion_tripwire`, lines 246, 299; it only counts,
because raw protocol tests send commands directly on purpose).

Where requests start (each takes the counter's value): `Body.move_joints`, `start_move`, `look`, `posture`, `go`,
`drive_to`, `knock` (body.py 715, 777, 821, 830, 883, 969, 1070: one request each, unless called inside one);
`ToolBox.call_tool` (tools/toolbox.py 83); `GestureEngine.express`, `play_clip` (body/gestures.py 78, 203);
`Reflexes` idle move, tail rest, tail tick (reflex.py 266, 297, 308); `RishaApp.hear` raises the counter (app/session.py
972), its turn (1030), the model's tool calls (`_wrap` 435, request at 459; since fix round 8 a movement call with no
turn open is refused at 452), the acknowledgement at the start of speech (828), the offline replay after a lost model
(1110); the evaluation does the same (persona/evals/run.py 640, 818, and 932 for the movement it starts when a
scenario declares the body moving).

Tests: `brain/tests/test_round4_fixes6.py` (`test_g1_every_command_to_the_body_leaves_through_the_one_gate`
fails if any code outside the link and `Body._send` hands a command to the link; the systematic G3 tests) and
`brain/tests/test_round4_fixes7.py` (`test_g1_the_link_asks_the_gate_again_after_its_lock_and_no_sit_is_exempt`
fails if `Body._send` stops handing its check to the link, if the link stops asking it inside its lock, or if
anything is marked exempt again; the W7.1 tests at every position with the link busy; W7.2; W7.4) and
`brain/tests/test_round4_fixes8.py` (`test_g1_only_the_hold_sends_urgently_and_only_halt_can_be_urgent` fails if any
other code asks for the urgent path, if it is opened to another command, or if `hear()` stops sending STOP before the
hold; the W8.1 tests with lost answers; W8.4; two utterances and the no-model path with a lost answer).

## The six rules

| Rule | In plain words | Where it lives |
|---|---|---|
| R1 hold on speech | When anything said reaches the brain while the body is active, the body is held at once, before any model call (since fix round 8 the hold's HALT does not wait for the link; for a listed stop word the STOP goes first): the running movement ends where it is, background work that can move the body is cancelled, and movement calls still pending from the model's turn are dropped and never run. A gesture or clip of several steps ends at the hold: no later step is sent (fix round 5). Since fix round 6 every utterance also raises the gate's counter, so no request that began before the words sends any further movement command, whatever tool it is (the one gate, above). The model is told what was interrupted and may start it again. The same hold runs the moment the voice part says that speech began; that hold is kept for the spoken words, even if a typed message comes first (fix round 5). | `brain/risha_brain/app/session.py`: `hold_on_speech`, `body_activity`, `person_started_speaking`, `_take_early_hold`, `_wrap` (drops pending moves); `body/body.py` (a move cancelled before it began is never sent; `halt_mark`, `halted_since`; the gate `_send`, `note_hold`, fix round 6); `body/gate.py` (requests, fix round 6); `body/gestures.py` (`express`, `play_clip` check before every step); `reflex.py` (`hush`: idle life waits) |
| R2 stop words | A stop word on the list still sends the full stop (stop and sit), first, before the hold (fix round 8). If the body was active, no tool that moves the body runs in that turn. At rest, the stop is sent but the turn is not restricted. A stop and nothing else is answered by the brain alone. | `app/hold.py` (`plan_turn`), `session.py` (`hear`, `local_stop`), `policy.py` (`stop_hold`) |
| R3 restricted turns | In that turn only tools that move the body are refused (and the stop and sitting down stay allowed). Every tool says whether it moves the body; a tool that says nothing counts as moving. | `brain/risha_brain/data/tool_motion.json`, `tool_motion.py`, `policy.py` |
| R4 an honest list | The list keeps only words whose everyday meaning is "stop moving" or "wait". Words that mostly mean something else at home were taken out or now count only when said alone. Whole words only. | `data/stop_stems.json`, `data/app_defaults.json`, `app/stop_words.py`; every change with its reason in `SOFTWARE.md` |
| R5 the evaluation follows the same path | A scenario turn may say whether the body was moving (`body_active`). Since fix round 8 a declared `false` does not hide a robot that really is active (W8.3), a barge-in reads what was going on the product's way (W8.2), and a listed stop word stops before the hold (W8.1). Since fix round 7 (W7.3): if it says nothing, it counts as moving only when the simulated robot really is active when the words come, judged by the product's own `body_activity` (a movement still running, an open task, a background task); a movement that has already finished leaves it at rest. A declared `body_active: true` while nothing moves is made true first with a real slow movement (a turn in place standing, a head turn sitting). The hold shows in the transcript as made by the brain. | `persona/evals/run.py` (`activity`, `start_declared_motion`, `settle_between_turns`, `turn_plan`, `brain_hold`), the same `plan_turn` as the product |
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
| The person speaks while an older movement command waits for the link behind a light, a status read or a lease (verifier 7, W7.1) | 32 of 32 engineered trials wrote the older command after the hold (POSTURE stand, WHEEL_MOVE, JOINT_MOVE, LEASE) | the link asks the gate again right before the write and before a retry; a STOP gives up waiting movement commands (fix round 7): 0 in every position and moment tested (SOFTWARE.md, round 7) |
| A sit the model, the trip to the pad or the offline answer asked for just before the words still runs (verifier 7, W7.2) | the hips went down 23.6 degrees after "ow, my hand!" | no sit is exempt: refused like any movement of an older request (fix round 7); STOP still sits |
| The evaluation tells the model "held" after a movement had already finished (verifier 7, W7.3) | 24 of 24 real-model trials read "arrived", then "held" | the evaluation holds only a robot that really is active (fix round 7) |
| The person speaks while a light or a status read waits for a lost answer (verifier 8, W8.1) | the hold's HALT went out 46 ms late with one lost answer, 96 ms with two; 111 of 132 and 227 of 227 trials rolled past braking + 5 mm (most 61.1 mm) | the hold's HALT is sent the way STOP is sent and the waiting command is given up (a light is sent again after): HALT at once, inside braking + 5 mm (SOFTWARE.md, round 8) |
| A listed stop word while a command waits for a lost answer (W8.1) | the STOP went out only after the hold's HALT was answered: 45 of 45 trials past STOP braking + 5 mm | STOP first, at once |
| The evaluation tells the model "was doing: go_to voice" after a barge-in, when the trip was refused (W8.2) | 1 real-model run (v8-p01) | the barge-in reads what was going on the product's way ("a reply that could still move") |
| A movement call arrives while no turn is open (W8.4, not confirmed) | it would take the counter's value of its moment and move | refused |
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
4. How far the real robot travels during the 200 ms HALT ramp at full speed (the simulation, revision C: 21.9 mm from 180 mm/s and 16.6 mm from 150 mm/s, `brain/scripts/stop_design_figures.py`).
5. Whether the tail and the hips behave well under HALT in the middle of standing up.
