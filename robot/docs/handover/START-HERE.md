# Risha: start here

This folder is the hand-over to a workshop that builds the first Risha prototype (revision C, the desk robot).
Nothing in it has been built, flashed or measured on real hardware. Every figure comes from the 3D model, the
physics simulation, or tests run on a computer. The bench tests in `6-build-and-test/BUILD_GUIDE.md` section 6.1
turn those figures into measurements.

**The printed parts cannot be assembled as they are.** They are shape models: they have no screw bosses, no heat-set
insert pockets and no bearing seats, so the shells have nothing to screw into. Adding those features in the CAD,
after measuring the bought parts, is the workshop's first job (`2-model/MOUNTING-FEATURES.md`; the CAD source is in
`11-source/`).

## Read in this order

1. `1-spec/STATUS.md`: what is proven, what is only simulated, and the path to a prototype in order.
2. `6-build-and-test/OPEN-ITEMS-FOR-BUILDERS.md`: what is still open and who decides it.
3. `2-model/MOUNTING-FEATURES.md`: the features every printed part still needs, part by part, and
   `11-source/README.md`: how to add them in the CAD source and check them.
4. `1-spec/FOUNDER_DECISIONS.md`: the 38 open decisions. Each has a safe answer that is already in the design.
   The earliest are due in weeks 1 to 3, before the keel plates are cut.
5. `6-build-and-test/BUILD_GUIDE.md`: the twelve-week plan, the bench gates (section 3.1) and the bench test
   plan (section 6.1).
6. `7-safety/`: the safety and compliance notes and the spine firmware's safety case.

## What is in each folder

| Folder | What it holds |
|---|---|
| `1-spec/` | `spec.json` (the official revision C spec; its sha256 is in `MANIFEST.sha256` and checked by the bundle maker), the master spec, the decisions, the status page |
| `2-model/` | `parts.json` (every part, mass, material, box), the assembly STEP files and a 3D view (`.glb`), one STEP per part in `step/`, one STL per printed part in `print/stl/`, the print guide, print settings per part (`print/PRINT-SETTINGS.csv` and `.md`), and the mounting features (`MOUNTING-FEATURES.md`) |
| `3-drawings/` | the drawing set as one PDF |
| `4-parts/` | the official bill of materials (`BOM.md`, `BOM.csv`) and `BOM-sources.csv`: candidate suppliers found by generic searches. Of its 42 rows, 35 name a candidate part, each marked UNVERIFIED; 7 are marked NOT SEARCHED (generic items or parts made to drawing, with no candidate) |
| `5-electrical/` | the wiring page and the spine pin table (`SPINE-PINS.md`, which shows the spec and the firmware agree) |
| `6-build-and-test/` | the build guide with the bench test plan, and the open items for builders |
| `7-safety/` | safety and compliance notes, the spine safety case |
| `8-firmware/` | the spine firmware source (`source/`), the chip image built from it (`image/`), how it compares with the recorded build (`CHIP-IMAGE.md`) and how to flash it (`FLASHING.md`) |
| `9-brain/` | how to install and run the brain on the robot computer, with its locked package list |
| `10-protocol/` | the protocol between the brain and the spine, its messages and its limits (`limits.json`) |
| `11-source/` | the CAD source and the drawings source in the repository's own layout, to add the mounting features and check them again (`11-source/README.md`) |

`SOURCES.txt` says which repository file each bundle file was copied from, and at which commit. Some pages name
other records of the repository (round records, landing notes) that are not in this bundle; they are in the
repository at that commit: ask the design team for it.
`MANIFEST.sha256` holds the sha256 of every file; check it with `sha256sum -c MANIFEST.sha256` inside this folder.

## Rules that do not change in the workshop

- The limits in `10-protocol/limits.json` and `1-spec/spec.json` are not raised to make a test pass. A bench result
  that misses a limit goes back to the founder and the lead as a spec question.
- The chip image has never run on a chip. Flash a bare Pico 2 first, on the bench, with no motor power connected
  (`8-firmware/FLASHING.md`).
- The knock and the back-off after being set down over an edge stay switched off until the week-7 bench
  (decisions 35 and 23).
- The stop button's sense contact is normally closed: a pressed button or a broken wire stops the robot
  (decision 25; the chip image is built this way, `8-firmware/FLASHING.md`). Do not wire a normally open contact.
- Today the stop button cuts the wheel motors' power and the wheels coast; they are not braked (decision 38).
- Figures marked "from memory" or "unverified" (the wheel motor, the servos, the camera, the keel connector's pin
  pitch) are checked against the real part before anything is cut or ordered in quantity.
