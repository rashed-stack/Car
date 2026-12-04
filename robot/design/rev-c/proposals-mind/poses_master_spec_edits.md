# Poses lane: MASTER_SPEC.md edits (Q16, Q19, Q23)

(Reconcile lane, 2026-12-04: E-4 re-based on the candidate and its figures re-run (8.39 N); E-4b added; E-6 tip speed
21 to 24 mm/s.)

Against the revision C candidate `design/rev-c/MASTER_SPEC.md`. Each edit names its section, the text to find
(quoted as it stands in the candidate) and the text to put in its place. All figures come from `poses.patch.json`
and the evidence in `POSES.md`.

## E-1. Revision C summary (top of the file, "Head (P2, P3)" bullet)

Find: "head pitch keeps its full -30 to +35 degree range with a 36 mm speaker (was 40 mm) and the pitch axis 3 mm aft;"

Replace with: "the head pitch joint keeps its -30 to +35 degree travel with a 36 mm speaker (was 40 mm) and the pitch
axis 3 mm aft, but commanded head pitch stays between -28 and +29 degrees: inside the head the pitch motor and the
roll motor are only 0.09 mm apart at +33 degrees and touch at +35 in the 3D model (0.61 mm at +29, 0.78 mm at -28);"

## E-2. Revision C summary: add one bullet after the "Head (P2, P3)" bullet

"- **Head pitch band and knock (poses lane, Q16, Q19, Q23):** the spine accepts head pitch from -28 to 29 - 0.175 |H1| - |H3|/2
degrees (was 33 - |H1|/5 - |H3|/2); look up is 29 degrees; the knock holds the head at 28 degrees (was 32) and starts its slow,
torque-capped descent 11 degrees of N1 (25 mm at the bill tip) above the surface. Every spine posture path, expression,
gesture and skill clip was checked on the revision C 3D model, moves between frames included."

## E-3. Section 5, Expression system: add to the rule list (after "Sounds are its own: ...")

"- Every expression, gesture, skill clip and look target stays inside the neck and head envelope (head pitch -28 to 29
degrees at revision C). persona/expressions.json is the one authored copy of the keyframes; it is checked on the
revision's 3D model, moves between frames included."

## E-4. Section 6.8, Contact forces (the paragraph after the table)

Find (re-based by the reconcile lane: the candidate now says 8.12): "simulated at most 7.81 N held and 8.12 N impact over surfaces 10 mm off the estimate, including a 3x stiffer tip."

Replace with: "simulated at most 7.74 N held and 8.39 N impact over surfaces 10 mm off the estimate, including a 3x stiffer
tip, with the head at 28 degrees (7.81 N and 8.12 N with the head at 32 degrees); the held force leaves only 0.26 N to the
8 N limit, with an unverified head mass, so the force plate at the safety week must confirm it. A surface more than about 2 mm below the
knock pose's reach is a miss: the spine never drives N1 past 73 degrees, so the bill does not touch it."

## E-4b. Revision C summary ("Knock (D-8)" bullet, top of the file) (added by the reconcile lane)

Find: "simulated at most 7.81 N held and 8.12 N impact." Replace with: "simulated at most 7.74 N held and 8.39 N impact, with
the head at 28 degrees (poses lane)."

## E-5. Section 7.1, Processors (the spine paragraph)

Find: "H2 from -28 up to 33 - |H1|/5 - |H3|/2);"

Replace with: "H2 from -28 up to 29 - 0.175 |H1| - |H3|/2; the head pitch band -28 to 29 holds for the spine's own postures too);"

## E-6. Section 8.1, How Glide moves ("Dabble and knock" bullet)

Find: "the knock pose is N2 52 and H2 32 degrees, and N1 leans forward until the bill tip is 25 mm above the estimated
surface, then descends at 10 deg/s with N1 capped at 0.4 N-m and presses at most 3 degrees past the measured contact
(expressive_poses_deg.knock; the N1 stop is 75 degrees in revision B)."

Replace with: "the knock pose is N2 52 and H2 28 degrees, and N1 leans forward to 11 degrees short of the pose (N1 61; the
bill tip 25 mm above the estimated surface on the revision C model), then descends at 10 deg/s (the tip comes down at
21 to 24 mm/s) with N1 capped at 0.4 N-m and presses at most 3 degrees past the measured contact, never past N1 73 degrees
(expressive_poses_deg.knock, safety_limits.knock.approach_n1_deg)."

## E-7. Section 10.2, The body tool interface (`look` row)

Find: "yaw_deg: -150..150; pitch_deg: -30..35" and, in the same row, "the tool clamps to the envelope first and says so"

Replace with: "yaw_deg: -148..148; pitch_deg: -28..29" and "the tool clamps every target into the envelope read from
limits.json first (pitch from -28 up to 29 - 0.175 |yaw| - |roll|/2) and tells the model which joints it clamped"

## E-8. Section 10.3, The safety layer (`Knock` row)

Find: "moves at 10 deg/s or less (tip 0.025 m/s)"

Replace with: "moves at 10 deg/s or less (tip at most 0.025 m/s towards the surface; 11 degrees of N1 from the knock pose)"

## E-9. Section 17, Open decisions for the founder: add after decision 22

"24. Revision C head look-up limit: accept 29 degrees (the pitch and roll motors keep at least 0.61 mm apart; look up and
the knock's head angle drop by 4 degrees) until the mechanical owner makes room, or keep 33 degrees with a 0.09 mm gap
that the neck rig will probably find rubbing. Decision 22's 36 mm speaker does not by itself give the full +35 degrees.
[Decide by week 2 (neck rig). Owner: founder, with the mechanical owner.]"

(Use the next free number if the merge has already used 24. Reconcile lane: the same question is now also in
`poses.patch.json` as an `open_decisions[+]` entry, so the spec and MASTER_SPEC carry it in the same words; the
mind lanes' founder questions are numbered in FOUNDER_DECISIONS_MIND.md.)

## E-10. Section 18, Audit corrections ("Head packaging is checked in the revision B CAD ..." sentence)

Add at its end: "Revision C adds a real-gap map inside the head (Manifold.min_gap, poses lane): the CAD contact rule
(over 0.5 mm3 and 0.1 mm deep) passed the pitch and roll motor cases while they overlapped 0.3 mm at +41 degrees, so
the head pitch band is set by the measured gap, not by the contact rule."
