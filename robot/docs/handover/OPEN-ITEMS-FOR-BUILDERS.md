# Open items for builders

What is still open when the workshop starts, taken from `design/rev-c/ROUND-6.md` ("What stays open"),
`design/rev-c/AFTER-LANDING.md` ("What stays open"), `docs/STATUS.md` section 2 and the 38 decisions in
`docs/FOUNDER_DECISIONS.md` ("At a glance"). Only the items a builder meets are here; open points about the brain's
words, the character and the films stay in those pages. In this bundle the status page is `1-spec/STATUS.md` and the
decisions are `1-spec/FOUNDER_DECISIONS.md`; the round records and `design/rev-c/apply/OPEN-ITEMS.md` named on this
page are not bundled: they are in the repository at the commit named in `SOURCES.txt` (ask the design team).

## 0. The workshop's first job: mounting features

The printed parts are shape models. Screw bosses, heat-set insert pockets, clutches, switch mounts and the other
features that hold bought parts are not modelled, on purpose, because none of the bought parts has been measured.
Buy the week-0 parts, measure them, add these features in the CAD and re-run the CAD and drawings checks before
printing anything that must hold a part. The list, part by part: `2-model/MOUNTING-FEATURES.md`. The CAD and drawings
source and the order of work: `11-source/README.md`.

## 1. Nothing has been tested on hardware

Every figure is from the 3D model, the simulation or tests on a computer. Buy the unmeasured parts first and bench
them in weeks 1 and 2 (`BUILD_GUIDE.md` sections 3.1 and 6.1).

| Item | Why it is open | What settles it | When |
|---|---|---|---|
| Hub wheel motor: torque, speed, noise, mass, low-voltage runs, coast-down after the stop button | figures are from memory or listings; the spec and the listings disagree on torque | motor bench, gate G0 | weeks 1-2 |
| Head servos and leg-servo samples | figures from listings; the leg servo's listed supply (6-12 V) against a full pack at 12.6 V | STS3215 hold test, STS3250 bench | weeks 1-2 |
| Camera | figures from memory | buy the two candidate split camera modules and bench them | bought in week 0 |
| Keel connector | 3.0 mm pin pitch from memory (decision 13) | a real Micro-Fit 3.0 housing and header against the drawn layout | weeks 0-3, before the keel plates are cut |
| Neck and head safe range | free in the 3D model only | the week-2 neck rig: no contact anywhere inside the range | week 2 |
| Desk-edge stop | rests on a spine brake within 55 ms of an edge sensor (the simulation used 60 ms) and an assumed sensor beam; forward closest 15.5 mm against a 15 mm rule | edge-sensor timing on the mule (week 2), then the edge programme (week 7: 400 approaches, zero falls) | weeks 2 and 7 |
| Slope rule (7 degrees) | real floor friction is unknown | tilt test on each real surface | week 8 |
| Brain heartbeat gaps | not yet measured on the robot computer | longest gap under load on the robot computer, under 80 ms | week 3 |
| The chip image | built on a computer, never run on a chip | flash a Pico 2 on the bench (`8-firmware/FLASHING.md`), then the production board | first weeks |
| Head end stop at +35 degrees (C1); the stop-button hole (C2) | drawn, not fitted | the printed head; the chosen switch | head v1 |
| The three 5 ms brain speed tests | miss on the build computer; the limit stays 5 ms | run them on a Raspberry Pi 5 | with the robot computer |
| The brain's service unit and the rule for owner-added servers | written, never run on the robot's operating system | a running Raspberry Pi OS | with the robot computer |

## 2. Switched off until a bench says otherwise

- **The knock** (the bill tapping the desk): off until the week-7 bench measures the bill tip (decision 35).
- **Backing off after being set down over an edge:** off; the simulation gave 8.6 mm against a 10 mm rule
  (decision 23, the week-7 edge bench).
- **The stop button** cuts the wheel motors' power; the wheels coast, they are not braked (decision 38). How far
  the robot coasts is measured on the week-2 motor bench.

## 3. Founder decisions a builder waits on

All 38 have a safe answer that is already in the design; a builder can go ahead on the safe answer. These are the
ones with a date inside the build:

| Decision | Safe answer (already built) | Decide by |
|---|---|---|
| 26 How far up the head may look | 29 degrees | week 2 |
| 14 Neck and head moves in normal use | allowed inside the envelope (head pitch -28 to 29) | week 2 |
| 19 Keel screw pattern | front screws at (+40, +/-8) | week 3, before the keel plates are cut in week 4 |
| 22 Smaller speaker | 36 mm, with a listening test on head v1 | week 3 |
| 13 Keel connector pin layout | approve after the check | week 3 |
| 20 Driving limits | the revision C limits | week 6 |
| 21 Side edge sensors on small brackets | the brackets | week 6 |
| 16 Identity memory layout | the proposed layout | week 6 |
| 34, 35, 36, 37, 23 The rated desk, the knock, pose change at an edge, a parked robot at an edge, the desk-edge film | as in `FOUNDER_DECISIONS.md` | week 7 |
| 25 Stop button that fails safe | normally closed | before the spine carrier board |
| 38 What the stop button does to moving wheels | the plain power cut | before the spine carrier board |
| 24 Who may load software on the safety chip | only our signed software, for the spine | before the production board |

Any answer other than the safe one is a spec change: the spec, the limits and the bundles are re-made and
re-checked before the workshop builds to it.

## 4. Smaller open points that touch the build

- Deferred findings B203 and B206 (body team), B5 and B202 (lead): small code or text changes with a re-check
  (`design/rev-c/apply/OPEN-ITEMS.md`).
- The denser head keep-out map was not run (`design/rev-c/apply/OPEN-ITEMS.md`, "Not run, and why").
- Protocol points B-5, B-7, B-8 and part name B5 wait for the next real spec change (lead).
- The phone pairing program and its guide are not written (brain team).
