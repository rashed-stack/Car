# Founder decisions: control and timing lane

Only the choices that are yours. Everything else in CTRL.md is an engineering decision already taken. In each case
the safe default is already written into `ctrl.patch.json`; you can change it. Every figure here comes from simulation
or arithmetic; nothing has run on hardware. (Corrected by the reconcile lane after the verifier, 2026-12-04.)

## F-1 (Q10). Who may put new software on the safety controller?

**Question.** In the product, should only our signed software run on the spine (the chip that enforces every speed and
force limit), or should owners also be able to load their own?

**Options.**
1. **Company key only (default taken).** The spine checks a signature at every start-up and refuses anything else.
   The owner's right to their own signing key (already promised in the spec) covers the brain's software only.
2. Owner key too. An owner can enrol a key with a physical action and load their own spine software.
3. No signing. Anyone with the robot open and a USB cable can load anything (prototype behaviour, kept in production).

**Default taken: option 1, for the spine only.** The spec's promise that the owner can enrol their own signing key
(section 10.7, `brain.no_brick`) is left word for word as it is until you answer; your answer decides whether it also
covers the spine. On the prototype, the spine updates only with its BOOTSEL button held at power-up (the button is
reached only with the shell opened); no program on the Pi can reflash it.

**What the default costs.**
- No parts cost: signing is built into the RP2350 (from memory, to confirm on the chip). A BOOTSEL button on the
  production board, reached with the shell opened: about USD 0.10 and 0.5 g, inside the main board line, to be quoted.
- Engineering: a signing step in the build, a key kept off the robot (and in the same escrow as the brain's key, so
  owners are not stranded if the company stops), and burning the key into the chip at the factory. Burning is
  permanent: a lost key means those spines can never be updated again (from memory of how the RP2350 works; to
  confirm on the chip).
- Owners cannot change the safety controller, even to fix it themselves. Some tinkerers will dislike that. In return,
  a hacked Pi or a careless owner cannot remove the speed, edge and force limits.

## F-2 (Q8). Pay about USD 2 a robot for a stop button that fails safe?

**Question.** Should the stop button's sense wire be changed so that a broken wire looks like "pressed" instead of
"released"?

**Options.**
1. **Yes: a 2-pole button whose sense contact is normally closed (default taken).**
2. Keep today's button. Pressing it still cuts the motor power in hardware; only the software latch (which stops the
   robot from moving again when the button is released) is lost if the wire breaks.

**Default taken: option 1.**

**What the default costs (not quoted).** Between USD 0 and 2 per robot: the spec already gives the button a second
contact, so moving the sense wire to its normally-closed side may cost nothing; a different 2-pole button may cost up
to about USD 2 and 2 g. No part is named yet; the parts list stays unchanged until the switch is quoted. CAD must
confirm any new button fits the 14 mm hole on the back and clears the tail servo.

## Not yours, but you should know

- **Brain lost (Q21).** The promise "motors off and seated within 1.5 s of losing the brain" is kept. The written
  budget is 1.4 s (100 ms to spare). The worst case revision C allows took 1.29 s in simulation (212 ms to spare).
  Nothing has run on hardware. It relies on two revision C rules the firmware must enforce first (no driving tall,
  slower arcs). Without them the old worst case took 1.43 s in simulation.
- **A hip that sticks (Q2).** If a hip servo jams on the way down, the spine now switches the motors off at the latest
  about 0.8 s after the hip should have arrived (10 s for a hip that is only slow). Before, there was no limit.
- **Loop speed (Q1).** The safety chip's loop is estimated at 6.5 ms instead of 5 ms. The rules now accept up to 7 ms;
  slower, and the robot stops and sits. The real figure must be measured before the first powered bench test.
