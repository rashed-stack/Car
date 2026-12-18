# Week-12 film: shot list and script

**What this means for you.**
- The film shows the wheeled duck doing six things a reviewer could check, all inside day-one scope. It is shot in week 11 and cut for demo day (M5) in week 12.
- It does not show the physical robot walking, because that will not exist yet. First free steps on hardware are estimated for weeks 18-22.
- The leg segment (simulation and the rig) is **internal**. The design settles the old conflict: the stricter rule wins, so legs are not mentioned in public until gate GL5 (robust flat-floor walking, estimated months 6-9). Only you can change that, through open decision 1 ([FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md), decision 1).
- Revision B dropped "waddles" from the film: waddle and bank are deferred and have no command in the first body protocol.
- Revision C changes two shots. Shot 1 shows the robot driving up to a desk edge and stopping, not being set down with its nose over the edge (decision 23; backing off after being set down over an edge stays off until the week-7 bench passes). Shot 5, the knock, can be filmed only after the week-7 bench has measured the bill tip (decision 35); until then the knock is switched off.
- The robot glides slowly in the film: at most 0.18 m/s, and only standing (it does not drive in the tall pose).
- Shoot only what has passed its gate. Shot 6 needs gate G1. Shot 4 needs owner mode working and someone at the robot to enable the remote camera.
- Before anything is shown publicly: counsel's design-rights review (week 10) and the trademark search ([NAME.md](NAME.md)).

Sources: [spec.json](../design/spec.json) `demonstrations`, `mobility.week_12_video`, `milestones`; [MASTER_SPEC.md](../design/MASTER_SPEC.md) sections 8.3 and 11.1.

## Ground rules

- One take per demonstration where possible. No speed-ups and no cuts inside a demonstration, so a viewer can trust it. If a cut is needed, show a clock.
- Real robot, real network. Any screen shown is live.
- The robot's AI disclosure is audible at least once.
- No children on camera. Adult palette, voice and setting (brief 05 toy-classification risk).
- Remote-session names: the spec's script uses the example name "Sara". Use a consenting team member's first name, or keep "Sara" with a team member playing the owner.
- Keep the raw footage: the one-page sheet of measured figures is made from the same week.

## Shot list

| # | Title | Setting | Duration (target) | Needs | Gate before filming |
|---|---|---|---|---|---|
| 1 | Steady gaze and the edge | Desk | About 10 s, no narration | Works before Wi-Fi is set up | Edge programme passed (week 7, decision 23); steady gaze while carried |
| 2 | It teaches itself a trick | Desk, laptop screen | About 1-2 min | Either mode | M2 |
| 3 | Pull the plug | Desk and floor, router in shot, terminal on screen | About 1 min | Safety and privacy shown as physics | M4 safety week |
| 4 | From the phone, across town | Desk; phone screen capture | About 1 min | Owner mode; remote camera enabled beforehand by someone at the robot | Remote-session disclosure working |
| 5 | The knock | Desk with the owner's laptop | About 1-2 min | Product-mode voice; laptop hook | Knock bench passed (week 7, decision 35; see note) |
| 6 | It parks itself | Floor or desk, pad in shot | About 1 min | Gate G1 passed | G1 |
| 7 | Leg track (internal) | Simulation screen; bench rig | About 1 min | L2 simulation video; rig video with temperature trace | L1, L2 |

## Script

**Shot 1. Steady gaze and the edge.** Pick Risha up by its grips and tilt and turn the body. The head stays pointed where it was, one eye on you. Orientation is held, not position. Put it down on the desk, a short way from the edge, facing it, and ask it to come forward. It glides toward the edge, stops before it, backs off a little along the path it came and sits. Ten seconds, no narration. Do not set it down with its nose already over the edge: that back-off stays off until the week-7 bench passes (decision 23).
*Camera:* one locked-off side angle at desk height, so the edge and the wheels are both visible.

**Shot 2. It teaches itself a trick.** Say: "Make a little celebration for when my build passes." About a minute later Claude, running on the robot, has written a skill with a move file, dry-run it, installed it and performed it. Open the folder and read what it wrote.
*Camera:* wide on the robot, with a screen capture of the folder; picture-in-picture is fine.

**Shot 3. Pull the plug.** While it glides, switch off the router or kill the brain process on screen. It stops and sits within 1.5 s, eyes still alive. Say "lamp on": the lamp turns on through the home network. Fold the crest to half: the shutter closes over the camera and the camera light dies. Fold it flat: the microphone light dies, the amber one comes on, and the terminal shows both devices gone from the USB list.
*Camera:* the router or terminal and the robot in one frame for the stop; a close-up of the crest and lights; a screen capture of the USB list.

**Shot 4. From the phone, across town.** In the Claude app, open the Remote Control session named "Risha" and type: "Stand up, look at my desk, and tell me whether I left my keys." Its eyes take a violet ring, it says "Remote session from Sara", stands, looks, answers in the app, then tucks back to sleep.
*Camera:* split screen, phone capture and robot. The violet ring must be visible.

**Shot 5. The knock.** A coding agent on the owner's laptop reaches a step that needs permission. A documented hook on the laptop forwards the question. Risha's tail has been ticking while the job ran. Now it stands, glides into view, sits, taps the desk twice and asks: "Claude on your laptop wants to run the database migration. Allow?" The owner, unlocked from their phone, says yes; the job continues; when the tests pass, the tail wags.
*Camera:* wide enough to see the glide and the laptop; a close-up of the tap.
*Note:* the knock is limited to 8 N held and 12 N at impact. Revision C slows the last part of the approach, caps the neck motor for the whole descent and lift, and puts a soft silicone cap on the bill tip. In the model this gives 7.74 N held and 8.39 N at impact with the desk up to 10 mm from where the depth sensor says. The held force leaves little to spare, and a much stiffer bill tip would go over 12 N. So the knock stays switched off until the week-7 bench measures the real tip (decision 35). If the bench has not passed by week 11, cut this shot or show the tail and the spoken question without the tap. Not tested on hardware.

**Shot 6. It parks itself.** From a metre away on the floor or the desk, it finds its pad, drives on from whatever side it happens to be, settles into the groove, sits and starts charging. While it charges, it turns its head to whoever is speaking.
*Camera:* overhead or high three-quarter, so the approach and the groove are clear.

**Shot 7. Leg track (internal; not for public release before gate GL5 unless you decide otherwise).** The Wade legs walking in simulation with the real duck's weighed mass on top. Then one physical leg on the test rig squatting the true one-leg load, with its temperature trace on screen. Caption: "Simulation and a single-leg test rig. The robot does not walk on legs yet."

## What the film shows and does not show

| Shows | Does not show |
|---|---|
| A finished-looking duck that sits, stands, glides, refuses a desk edge, docks itself, holds its gaze while carried, knocks, and talks through Claude in both modes | The physical robot walking on legs (estimated weeks 18-22 for first free steps, months 6-9 for robust flat-floor walking, months 12-18 for living-room grade) |
| The six demonstrations above | Room-to-room navigation (a month-4 plan) |
| Legs in simulation and one leg on the rig (if released) | Thresholds above 10 mm, deep carpet, stairs |

## Closing card (suggested)

"Risha, Powered by Claude. Prototype, week 12. Measured figures on the sheet. Legs in development." Use the last sentence only if the founder releases the leg segment.
