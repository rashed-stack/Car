> Replaced by `design/rev-c/FOUNDER_DECISIONS.md` (final-merge lane, 2026-12-05). Kept as the record; do not use for decisions.

# Founder decisions from the brain-side lanes (revision C)

These are the choices from the three brain-side lanes (control, poses, security) that are yours to make.
There are ten. For each one the safer option is already written into `mind.patch.json`, so revision C is safe
even if you have not answered yet. Each question is also in the spec itself, as an entry of `open_decisions` (entries 24 to 33 once the patch is applied).

Nothing here has been tried on a robot, a Raspberry Pi, a phone or a browser. Figures come from simulation,
the 3D model, the brain's own code run on a computer, or arithmetic.

Where they came from: M-1 and M-2 from `ctrl_founder.md`, M-3 from `poses_founder.md`, M-4 to M-10 from
`sec_founder.md` (decisions 1 to 7). Those files have the longer explanations. The reconcile lane corrected
their wording after the verifiers (2026-12-04).

| # | Question | Safe default taken | Decide by |
|---|---|---|---|
| M-1 | Who may load software on the safety chip? | Only our signed software | before the production board |
| M-2 | Pay up to USD 2 for a stop button that fails safe? | Yes, normally-closed contact | before the spine board |
| M-3 | How far up may the head look? | 29 degrees (was 33) | week 2 (neck rig) |
| M-4 | May a spoken "yes" approve a send? | No: crown hold or phone | week 8 |
| M-5 | May guests use lights, heating, music, blinds? | Only after you say yes at set-up | week 8 |
| M-6 | How long are notes, journal and audit kept? | 90 / 7 / 30 days | week 8 |
| M-7 | Keep a developer switch in everyday mode? | No | week 10 |
| M-8 | May guests keep their own notes? | No: a message and "forget me" only | week 10 |
| M-9 | Camera from away when nobody is home? | No: a person at the robot must allow it | week 10 |
| M-10 | Which security certificate for the set-up page? | The robot's own | month 4 |

---

## M-1. Who may put new software on the safety chip? (Q10)

**The question.** In the product, should only our signed software run on the spine (the small chip that
enforces every speed, edge and force limit), or may owners load their own?

**Options.**
1. Only software signed with our key. A hacked brain computer or a careless owner cannot remove the limits.
2. Owners may also enrol their own key, with a physical action, and load their own spine software.
3. No signing at all (how the prototype works today, kept in the product).

**Safe default taken: option 1, for the spine only.** The spec's existing promise, "the owner can enrol their own
signing key", is left word for word as it is until you answer. Your answer decides whether it also covers the spine.

**What the default costs.** No part cost (signing is built into the chip, from memory, to be confirmed on the
chip). A button inside the shell: about USD 0.10. Engineering: a signing step, a key kept off the robot in the same
escrow as the brain's key, and burning the key into each chip at the factory. Burning is permanent: if the key is
lost, those spines can never be updated. Some tinkerers will dislike not being able to change the safety chip.

## M-2. Pay up to USD 2 a robot for a stop button that fails safe? (Q8)

**The question.** Should the wire that tells the spine "the stop button is pressed" be moved to the button's
normally-closed contact, so that a broken wire looks like "pressed" instead of "released"?

**Options.**
1. Yes.
2. No. Pressing the button still cuts motor power by wire either way; only the spine's memory of the press (which
   stops the robot moving again when the button is released) is lost if the wire breaks.

**Safe default taken: option 1.**

**What the default costs.** Between USD 0 and 2 a robot, and up to about 2 g, not yet quoted. The spec already gives
the button a second contact, so it may cost nothing. If a different button is needed, the 3D model must check it
fits the 14 mm hole on the back and clears the tail motor. The parts list is not changed until the switch is quoted.

## M-3. How far up may the head look? (Q23, Q16)

**The question.** Inside the head, two small motors are only 0.09 mm apart in the 3D model when the head tips up to
33 degrees, and they touch at 35. Keep 33 degrees, or lower it to 29 degrees until the parts are moved?

**Options.**
1. 29 degrees, and the knock holds the head at 28 degrees (was 32). The gap is at least 0.61 mm everywhere.
2. Keep 33 degrees: 0.09 mm gap; likely rubbing, found on the week-2 neck rig.
3. Ask the mechanical owner to move a motor about 1 mm, then measure again; the limit can go back up if the gap allows.

**Safe default taken: option 1** (option 3 can lift it later).

**What the default costs.** About 4 degrees less upward look. With the head turned sideways (90 degrees) it can look
up 13.25 degrees (was 15). No expression or skill uses more than 15 degrees of look-up, so none changes. The knock
taps about 6 mm closer to the body. In simulation the forces stay inside the limits: 7.74 N held against 8 N, and
8.39 N impact against 12 N. The held force leaves only 0.26 N to spare, with a head mass that is not yet measured, so
the force plate test in the safety week must confirm it.

## M-4. May a spoken "yes" approve a send? (Q26)

**The question.** When Risha is about to send, share or delete something in your accounts, may a spoken "yes"
approve it, or must someone hold Risha's crown for a second (or tap Allow on your paired phone)?

**Options.**
1. Crown hold of 1 second, or the phone. Unlocking a door or disarming the alarm: phone only.
2. A spoken "yes" counts for sends while you are unlocked. Locks and alarms stay phone only.

**Safe default taken: option 1.**

**What the default costs.** No hands-free sending; you reach the robot or your phone. Why: in a software test, the
words "yeah sure", typed in as if heard from an unknown person, approved an email to anyone. A real robot would hear
a television the same way. A spoken "yes" still counts for things that stay on the robot and can be undone, such as
forgetting a note.

## M-5. Guests and the house controls (Q25)

**The question.** May guests use lights, heating, music and blinds from the start, or only after you say yes at
set-up? Locks, alarms, the garage, gates and cameras are never for guests either way.

**Options.**
1. Off until you answer the set-up question.
2. On by default; you can turn it off.

**Safe default taken: option 1.**

**What the default costs.** One more set-up question. If you skip it, visitors cannot switch a lamp on by voice.
Demonstration 3 ("lamp on") needs the setting on, unless the presenter is the unlocked owner. If your house uses
Home Assistant's own name-based commands ("turn on the porch"), the robot must match the name to exactly one lamp in
your table; otherwise it treats it like a lock.

## M-6. How long Risha keeps things (Q13)

**The question.** Do you accept these periods?

| What | Default | Today's brain |
|---|---|---|
| Journal | 90 days | 365 days |
| A forgotten note stays restorable | 7 days | 30 days |
| Audit log | 30 days | 90 days |

**Options.** 90 / 7 / 30; keep 365 / 30 / 90; or other figures.

**Safe default taken: 90 / 7 / 30.** You can change them on the set-up page within limits. A forgotten note always
stays restorable for at least 7 days, because a spoken "forget" and a guest's "forget me" rely on that.

**What the default costs.** Risha cannot recall more than three months back unless you lengthen the journal; an
accidental forget can be undone for a week; a problem older than a month leaves no audit trail.

## M-7. The developer switch (Q15)

**The question.** Should everyday mode keep a "developer switch" that gives Claude a shell on the robot?

**Options.**
1. No switch. Developers use owner mode, their own Claude Code under their own login.
2. Bring it back as a separate Linux user that cannot see the API key (about a week of work, estimate).
3. Bring it back with a short-lived token from our gateway instead of the key (needs our gateway).

**Safe default taken: option 1.**

**What the default costs.** An owner with only an API key and no Claude plan gets no shell through Risha (they can
still log in over SSH). Why: with the switch on, in a software test one approved command could print the API key.

## M-8. Guest memory (Q31)

**The question.** Should guests have notes that Risha remembers and reads back to them?

**Options.**
1. Guests may only leave a message for a named person, and say "forget me".
2. Guests also keep and recall their own notes under the name they give.

**Safe default taken: option 1.**

**What the default costs.** Risha does not remember a visitor's preferences unless you tell it while unlocked. Why:
names are not checked, so anyone who says "I'm Omar" could hear Omar's notes. Guest messages are kept apart from
Risha's notes and read out word for word, so a message cannot instruct Risha to use your accounts.

## M-9. The camera when nobody is home (Q18)

**The question.** In a remote session from your phone, may you use the camera without someone at the robot allowing
it?

**Options.**
1. Only after a person at the robot holds the crown, once per session.
2. Add a standing permission for "nobody is home" (still announced aloud, violet eyes, a chime for every photo).

**Safe default taken: option 1.**

**What the default costs.** You cannot look in on an empty house, a pet or a forgotten stove. Demonstration 4 needs
someone at the robot. Why: anyone who got into your Claude account could otherwise look into your home.

## M-10. The set-up page's security certificate (Q27)

**The question.** How does a phone know it is talking to your Risha and not an impostor on your Wi-Fi?

**Options.**
1. A certificate the robot makes itself. The browser shows a warning when you pair, and you compare the short code
   your phone shows with the one on Risha's eye. It needs no server of ours.
2. A certificate under our own internet domain. No warning, but the robot needs our server to get and renew it,
   which goes against "works if we disappear".

**Safe default taken: option 1.**

**What the default costs.** A warning screen at pairing on each phone, which may alarm non-technical owners; the guide
must walk them through it. How each browser behaves later has not been tried; some may warn again.

---

## Not yours, but you should know

- **Pairing a phone (Q27).** The first verifier found a real hole: a visitor alone with the robot for a minute could
  clear the pairings and make themselves the owner. Fixed: after the first phone, a new phone must be approved on a
  phone already paired, and clearing all pairings at the robot is a factory reset that erases all data first.
- **Brain lost (Q21).** The promise "motors off and seated within 1.5 s of losing the brain" is kept. The written
  budget is 1.4 s. The worst case revision C allows took 1.29 s in simulation. It depends on the safety chip refusing
  to drive in the tall pose and limiting arcs, which the firmware does not do yet.
- **A hip that sticks (Q2).** If a hip jams while sitting, the safety chip now switches the motors off at the latest
  about 0.8 s after the hip should have arrived. Before, there was no limit. What the body does when the hips lose
  power part-way down has not been simulated; it is a bench check.
