# Week-12 film: shot list and script

**What this means for you.**
- The film shows the wheeled duck doing six things a reviewer could check, all inside day-one scope. It is shot in week 11 and cut for demo day (M5) in week 12.
- It does not show the physical robot walking, because that will not exist yet. First free steps on hardware are estimated for weeks 18-22.
- The leg segment (simulation and the rig) is marked **internal unless you decide otherwise**. The spec says legs are not mentioned in public until gate GL5 ([SPEC_ISSUES.md](SPEC_ISSUES.md), item 2; open decision 1).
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
| 1 | Steady gaze and the edge | Desk | About 10 s, no narration | Works before Wi-Fi is set up | Edge programme passed (week 7); steady gaze while carried |
| 2 | It teaches itself a trick | Desk, laptop screen | About 1-2 min | Either mode | M2 |
| 3 | Pull the plug | Desk and floor, router in shot, terminal on screen | About 1 min | Safety and privacy shown as physics | M4 safety week |
| 4 | From the phone, across town | Desk; phone screen capture | About 1 min | Owner mode; remote camera enabled beforehand by someone at the robot | Remote-session disclosure working |
| 5 | The knock | Desk with the owner's laptop | About 1-2 min | Product-mode voice; laptop hook | Knock force measured (see note) |
| 6 | It parks itself | Floor or desk, pad in shot | About 1 min | Gate G1 passed | G1 |
| 7 | Leg track (internal unless decided) | Simulation screen; bench rig | About 1 min | L2 simulation video; rig video with temperature trace | L1, L2 |

## Script

**Shot 1. Steady gaze and the edge.** Pick Risha up by its grips and tilt and turn the body. The head stays pointed where it was, one eye on you. Orientation is held, not position. Put it down at the desk edge and ask it to come forward. It refuses, backs off 2 cm and sits. Ten seconds, no narration.
*Camera:* one locked-off side angle at desk height, so the edge and the wheels are both visible.

**Shot 2. It teaches itself a trick.** Say: "Make a little celebration for when my build passes." About a minute later Claude, running on the robot, has written a skill with a move file, dry-run it, installed it and performed it. Open the folder and read what it wrote.
*Camera:* wide on the robot, with a screen capture of the folder; picture-in-picture is fine.

**Shot 3. Pull the plug.** While it glides, switch off the router or kill the brain process on screen. It stops and sits within 1.5 s, eyes still alive. Say "lamp on": the lamp turns on through the home network. Fold the crest to half: the blade closes and the camera light dies. Fold it flat: the microphone light dies, the amber one comes on, and the terminal shows both devices gone from the USB list.
*Camera:* the router or terminal and the robot in one frame for the stop; a close-up of the crest and lights; a screen capture of the USB list.

**Shot 4. From the phone, across town.** In the Claude app, open the Remote Control session named "Risha" and type: "Stand up, look at my desk, and tell me whether I left my keys." Its eyes take a violet ring, it says "Remote session from Sara", stands, looks, answers in the app, then tucks back to sleep.
*Camera:* split screen, phone capture and robot. The violet ring must be visible.

**Shot 5. The knock.** A coding agent on the owner's laptop reaches a step that needs permission. A documented hook on the laptop forwards the question. Risha's tail has been ticking while the job ran. Now it stands, glides into view, sits, taps the desk twice and asks: "Claude on your laptop wants to run the database migration. Allow?" The owner, unlocked from their phone, says yes; the job continues; when the tests pass, the tail wags.
*Camera:* wide enough to see the glide and the laptop; a close-up of the tap.
*Note:* the simulation found the tap's impact can peak well above the spec's 8 N steady figure (18-31 N in the model) unless the last 10-15 mm are approached slowly. Measure it with a force gauge before filming.

**Shot 6. It parks itself.** From a metre away on the floor or the desk, it finds its pad, drives on from whatever side it happens to be, settles into the groove, sits and starts charging. While it charges, it turns its head to whoever is speaking.
*Camera:* overhead or high three-quarter, so the approach and the groove are clear.

**Shot 7. Leg track (internal unless decided).** The Wade legs walking in simulation with the real duck's weighed mass on top. Then one physical leg on the test rig squatting the true one-leg load, with its temperature trace on screen. Caption: "Simulation and a single-leg test rig. The robot does not walk on legs yet."

## What the film shows and does not show

| Shows | Does not show |
|---|---|
| A finished-looking duck that sits, stands, glides, waddles, refuses a desk edge, docks itself, holds its gaze while carried, knocks, and talks through Claude in both modes | The physical robot walking on legs (estimated weeks 18-22 for first free steps, months 6-9 for robust flat-floor walking, months 12-18 for living-room grade) |
| The six demonstrations above | Room-to-room navigation (a month-4 plan) |
| Legs in simulation and one leg on the rig (if released) | Thresholds above 10 mm, deep carpet, stairs |

## Closing card (suggested)

"Risha, Powered by Claude. Prototype, week 12. Measured figures on the sheet. Legs in development." Use the last sentence only if the founder releases the leg segment.
