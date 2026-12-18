# Spec issues and gaps found while building the CAD

Source checked: `design/spec.json` (dated 2026-12-01) and `design/MASTER_SPEC.md`. Nothing in `design/` was edited. Each entry gives the evidence and the value the CAD uses instead. Volumes come from `python check.py` (mesh-based, see CHECK_REPORT.md); the model is design-intent CAD, so treat small figures as indicative. Nothing here was tested on hardware.

Entries 1 to 8 change what the robot can do or how it looks and need a decision. Entries 9 to 20 are packaging details and gaps.

**Status after revision B (2026-12-03):** entries 1 to 18 and 21 are resolved by revision B (the row in `design/rev-b/CHANGES.md` is named under each entry, and the CAD check in this run confirms it). Entries 19, 20 and 22 stay open as CAD choices. New findings from the revision B run are under "Revision B" at the end. The entries below keep their revision A wording so the history is readable; their numbers are revision A numbers.

**Status after revision C (2026-12-16):** the entries the engineering review reopened (1, 5, 10, 13, 14, 15 and 19 in part), the review findings E1 to E7 and the revision B findings B2, B3 and B5 are resolved by revision C. Under each entry, "Revision C" names the row in `design/rev-c/CHANGES.md` and gives the figure from the revision C run of 2026-12-16 (`VERIFICATION.md`, section "Revision C run"). Entries 19 (the hull wall), 20 and 22 stay open as CAD choices; they are not spec text. B1, B4 and B6 were findings without a conflict. Two items are left for the mechanical owner after revision C; they are listed under "Revision C" at the end.

## Need a decision

**1. Head pitch (H2) has no free travel at envelope level.**
*Revision B: Resolved in revision B, rows M1, M2 and M3 (H2 servo turned rearward, H3 moved forward, head ranges H2 -30 to +35 and H3 -20 to +20). This run: head sweep 350 of 350 poses free; purchased-part overlaps 0.*
*Reopened by the engineering review (finding M2): the revision B sweep left out the wrist bracket and head cradle and ignored overlaps under 50 mm3. With them in and the contact rule of review fix M4, the H2 servo body meets the H3 servo body beyond H2 -20 and +22.5 deg. Spec proposal P2 in `review/body/SPEC_CHANGES_PROPOSED.md` (entry E2 below).*

The H2 servo box (`servo_H2_head_pitch`, x 27 to 47) and the H3 servo box (`servo_H3_head_roll`, x 47 to 73) share the face x = 47. The H2 body is on the neck side, so it turns about its own shaft relative to the head, and its corners enter the H3 box at once. Sweep result with the other joints at zero: free at 0 deg only (2.5 deg steps); 77 mm3 of overlap at -2.5 deg, 67 mm3 at +2.5 deg, 2,619 mm3 at -45 deg. The boxes also leave no axial room for the H1 horn (H1 top z = 215.0, H2 bottom z = 215.5) or the H3 horn. The audit's own note says the head was checked as boxes only; this is the result of sweeping them.
Used: boxes as specified; 0.5 mm markers drawn in place of the H1 and H3 horns.
*Revision C: resolved in revision C, C-3 (H2 axis x 37 -> 34, servo 3 mm aft), C-4 (36 mm speaker) and C-5 (H3 up 1 mm); the commanded head pitch is held to -28 to +29 deg (C-103, founder decision 26, safe default). This run: head sweep 350 of 350 poses free, H2 free span -30 to +35; `margin.py` H2 free from -36 to +41 deg, 0 of 2450 head-grid samples blocked; `expressive.py` 15 of 15 named poses free.* The head needs repacking (move H3 forward or the pitch axis back) before the stated -45 to +40 deg range means anything.

**2. Head pitch is also limited by the rear speaker compartment and the head shell.**
*Revision B: Resolved in revision B, rows M3, M4 and M5 (ranges set to what the head clears, head 10 mm longer and 4 mm taller, speaker chamber cut to the neck keep-out). This run: head sweep 350 of 350 free over H1 -150 to +150, H2 -30 to +35, H3 -20 to +20. The knit chin gaiter is still a CAD addition.*

With the neck top swept over the full H1, H2, H3 ranges, 25 of 315 sampled poses are free. Blockers: H3 servo (280 poses), head shell (133), speaker chamber and driver (98). The neck opening in the lower head shell is cut for H2 -25 to +25 deg and H3 -15 to +15 deg (`params.json`); a larger opening removes most of the lower shell. The opening is closed by a knit "chin gaiter", which is a CAD addition.
Used: opening for +/-25 deg pitch and +/-15 deg roll, chin gaiter drawn as a soft part.

**3. Neck elbow: the N2 and H1 servo boxes collide over the whole N2 range.**
*Revision B: Resolved in revision B, row M10 (neck respaced: upper link 57.4 mm, H1 servo raised). This run: N2 sweep free from -45 to +90 deg.*

`servo_N2_neck_elbow` (top z = 189.5) and `servo_H1_head_yaw` (bottom z = 189.0) overlap by 323 mm3 in the reference pose, and the H1 box sweeps through the N2 box as the elbow moves: 4,080 mm3 at N2 = +120 deg. No sampled N2 angle is free.
Used: boxes as specified. The upper link needs to be longer, or the H1 servo moved up, by roughly the 16 mm corner radius of the N2 servo about its shaft.

**4. N1 forward range stops at the chest.**
*Revision B: Resolved in revision B, rows M10 and M11 (N1 lowered 7 mm, 48 mm chest trough, N1 range -50 to +75). This run: N1 sweep free from -50 to +75 deg.*

The N1 axis is 10 mm under the back (z = 120 against 130). The lower link needs a slot in the back from about x = -16 to x = +86 (with its knit cover) just to move between -50 and +45 deg. With that slot the link is clear from -50 to +60 deg and meets the chest shell from +65 deg (125 mm3) to +85 deg (553 mm3). Reaching +85 deg needs a trough about 48 mm wide down the chest (estimate from the link geometry, not modelled).
Used: slot for N1 -50 to +45 deg (`collar_slot_n1_range_deg`), covered by a knit neck gaiter, which is a CAD addition.

**5. Camera module and microphone board do not fit inside the 120 x 98 x 84 egg.**
*Revision B: Resolved in revision B, rows M6, M7 and M8 (split camera module, microphone board 5 mm lower, amplifier and hub stood on edge). This run: 0 internal parts outside their shell; the cutaway renders show nothing outside the head.*
*Reopened by the engineering review (finding M3): the microphone board passed through the eye turrets, the crown wall and the crest pocket; the 50 mm3 threshold hid part of it. The turrets and crest pocket are now trimmed around it; the crown wall overlap (275 mm3) is a spec conflict, proposal P3 (entry E3 below).*

`camera_module` (10 x 32 x 32 at 84, 0, 262) reaches z = 278; the egg surface at x = 84 is at about z = 265. 59% of the box (6,085 mm3) is outside the head. `mic_array` (65 diameter x 8 at z 272 to 280) has 13% (3,420 mm3) outside the crown, even with the fuller cross-section used here (superellipse exponent 2.4; a true ellipse is worse).
Used: both at their spec positions. The exterior renders hide internal parts; the cutaway renders show both boards sticking out. In the tall pose the camera box is the highest point of the model.
*Revision C: the microphone board is resolved in revision C, C-8 (56 mm board at (38.5, 0, 270.5)). This run: no unlisted overlap among 61 rigid parts, 0 internal parts outside their shell, 0 spec-caused overlaps.*

**6. Crest geometry cannot meet all of its own numbers.**
*Revision B: Resolved in revision B, row M9 (pivot moved, blade 40 mm long, crown reference line 31 deg below horizontal now in the spec). This run: blade free at the 5, 35 and 65 deg detents; crest-flat height 290.0 mm against 290.*

A 44 mm blade from the pivot (4, 276) at 65 deg above horizontal reaches z = 315.9, not the stated 300. At 5 deg a straight 44 mm blade from x = 4 runs past the back of the head (x = -28). "Lies flush in a groove when flat" puts the blade in the rear 30 mm of the head, which is the speaker compartment.
Used: blade 44 long, 20 tall at the root, 5 thick; "angle above the crown" measured from a crown line 31.0 deg below horizontal, chosen so the top of the blade is at z = 300 at the 65 deg detent (sitting height 300.0, crest flat 286.0, both as in the spec). Result: the blade overlaps the speaker driver by 73 / 340 / 865 mm3 and the microphone board by 122 / 164 / 256 mm3 at the 65 / 35 / 5 deg detents, and the flat blade tip overhangs the back of the head by about 7 mm.

**7. Standing and tall heights are overstated.**
*Revision B: Resolved in revision B, row M13 (heights measured about the tail-wheel axle; tall pose at hip 33 deg). This run: 308.8 / 315.6 / 318.1 mm against 309.0 / 316.0 / 318.2 in the spec.*

The spec gets 316 and 332 mm by adding the rise at the collar (16.1 and 29.3 mm) to the sitting height. The body rotates about the tail-wheel axle, so points behind the collar rise less. With the neck held in its sitting pose the model gives 306.3 mm standing (crest tip) and 314.8 mm in the tall pose (the protruding camera box; 308.9 mm at the head shell without it). Body pitch (7.01 and 13.34 deg) and collar rise (16.1 and 29.2 mm) match the spec.
Used: the modelled geometry. Overall length also changes: 247.8 mm standing, 253.4 mm tall.

**8. H2 sign convention.**
*Revision B: Resolved in revision B, rows M1 and D4a (H2 axis now (0, -1, 0), so positive looks up by the right-hand rule). The CAD convention is unchanged.*

The joint table gives axis (0, 1, 0) and "positive looks up". Right-hand rotation about +y lowers the bill; N1, N2 and the hips do follow the right-hand rule about the same axis.
Used: positive H2 looks up, as the text says (`risha_cad/kin.py`, `SIGN["H2"] = -1`; also recorded in `out/poses.json`). The simulation and firmware builders need to use the same choice.

## Packaging details

**9. Speaker chamber volume.** The rear compartment as boxed (30 x 64 x 46 clipped to the head interior, 1.6 mm walls) holds 51.2 cc, or 29.2 cc after the 40 mm driver, against the 60 cc stated.
*Revision B: Resolved in revision B, row M4 (full-width chamber). This run: 81.5 cc inside its walls, 61.4 cc after the driver, against 60 cc.*


**10. Tail servo, fan and power board share volume.** `servo_T1_tail` / `fan_and_duct` 1,800 mm3; `power_board` / `fan_and_duct` 1,215 mm3 (both are overlaps of the spec boxes; each is under the audit's 15% threshold).
*Revision B: Resolved in revision B, row M15 (tail servo, power board and fan moved). This run: 0 purchased-part overlaps.*
*Revision C: the fan / torso shell overlap the review found (P4) is resolved in revision C, C-9 (low-profile fan 29 x 30 x 17 at (-71.5, 0, 87.6)) and C-10 (tail servo and T1 2.5 mm lower). This run: 0 unlisted overlaps, 0 spec-caused overlaps; `fan_and_duct` box 29 x 30 x 17 mm in `out/parts.json`.*


**11. No depth for the stop button.** The button is at (-76, 0, 128) and the top of the tail servo box is at z = 125 directly below it. A 14 mm deep switch body (assumed size) overlaps the servo by 2,715 mm3.
*Revision B: Resolved in revision B, row M15 (stop button moved to (-55, 0, 129), clear of the tail servo). This run: 0 purchased-part overlaps.*


**12. `stop_button_power_usbc` part box** (30 x 40 x 20 at -82, 0, 108) reaches x = -97, past the stern at x = -88. Used: bodies placed at the three control positions in `controls_and_ports`.
*Revision B: Resolved in revision B, row M16 (stern panel box 12 x 40 x 16 at (-80, 0, 76)).*


**13. N1 and T1 servo boxes against a rounded torso.** The N1 servo box top is at z = 130, the top of the back, so 4% of it is outside the modelled shell where the chest starts to fall. The T1 box corner (x = -86, z = 125) is 3% outside the rounded stern (12 mm end radius, a CAD choice).
*Revision B: Resolved in revision B, rows M10 (N1 lowered) and M15 (T1 moved forward). This run: 0 internal parts outside their shell.*
*Revision C: the tail servo / shell overlap the review found (P4) is resolved in revision C, C-10 (T1 z 112 -> 109.5). This run: 0 internal parts outside their shell.*


**14. Depth sensor box orientation.** `depth_sensor` is 13 x 18 x 4 lying flat at (78, 0, 84), which reaches x = 84.5, past the bow at x = 82. Used: a 4 x 18 x 13 board facing forward, tilted 25 deg down, at the same centre.
*Revision B: Resolved in revision B, row M17 (board stood up, 4 x 18 x 13 at (76, 0, 84)).*
*Revision C: the depth sensor / chest shell overlap the review found (P6) is resolved in revision C, C-12 (x 76 -> 72). This run: 0 internal parts outside their shell, 0 unlisted overlaps.*


**15. Boards in the hull corner.** `glide_board` (14% outside) and `boost_18v_and_motor_switch` (8% outside) reach y = -62 and -63 at x = -58 to -66, where the hull is about 55 mm wide per side (the landmark table gives 100 mm overall at x = -70).
*Revision B: Resolved in revision B, row M18 (glide board on edge inboard, boost board on the hull floor). This run: 0 internal parts outside their shell.*
*Revision C: the glide board / tub wall overlap the review found (P5) is resolved in revision C, C-11 (glide board at (-32.5, -45, 28)); the boost board lies across the hull at (61, 0, 18) (C-2). This run: 0 unlisted overlaps; boost board box 22 x 45 x 12 mm (x, y, z) in `out/parts.json`.*


**16. Bow bumper box runs into the wheels.** `bow_skirt_bumper` is 120 wide at x 79 to 89, z 6 to 30. The wheels' inner faces are at y = +/-57 and the tyre reaches x = 92 at z = 18; the swing arms occupy y 50 to 56 back to x = 69. Used: a lip 96 mm wide from x = 71 to 88 that follows the bow.
*Revision B: Resolved in revision B, row M19 (bumper 17 x 96 x 24 at (79.5, 0, 18)).*


**17. Hip lower limit.** At HL = -20 deg the wheel centre is at z = 44.0 and the tyre top at 80, above the fender top (z = 78). The wheel or arm meets the modelled fender from -15 deg down; it is clear from -14 to +35 deg.
*Revision B: Resolved in revision B, row M14 (hip range -14 to +35). This run: wheel and arm clear of the fender over the whole range.*


**18. Skeg clearance text.** MASTER_SPEC 6.7 says the skeg "keeps 15 mm or more in every pose". With the stated rake (6 mm at x = -72 to 22 mm at x = -128) the underside at the stern (x = -88) is 12.1 mm standing by hand calculation; the model measures 11.4 mm standing and 13.5 mm tall. The audit's 4 mm limit is met.
*Revision B: Resolved in revision B, row M20 (spec states the measured clearance: sitting 9.2, standing 11.4, tall 13.3 mm). This run: 9.2 / 11.4 / 13.3 mm.*


**19. Hip servo against the hull wall.** The hip servo's outer face is at y = 49.5 and the swing arm starts at y = 50, so there is no room for a hull wall between them. Used: a window in the swing-arm recess wall the size of the servo body.
*Revision B: Still open; a CAD choice, not a spec change (CHANGES.md part 2, "Not resolved"; AUDIT section 5).*
*Engineering review (findings M1 and M4): the hip servo envelopes also sit over the front keel screws (no driver access) and stick out of the hull side by 0.5 mm3. Spec proposals P1 and P7 (entries E1 and E4 below).*

*Revision C: the two review additions are resolved in revision C: C-1 and C-2 (front keel screws at (+40, +/-8), boost board moved) and C-13 (hip servos 0.8 mm inboard). This run: an 8 mm driver reaches all 4 keel screws, blocked by none; 0 internal parts outside their shell. The hull wall between the hip servo and the swing arm is still a CAD window: open, a CAD choice.*


## Gaps filled with CAD choices

**20. Items the spec does not give.** All are in `params.json`: the body outline between the landmark points (half-width and top-profile control points), 12 and 14 mm end radii, head cross-section exponent, wing strake outline and its two 2.6 / 4.0 mm layers, the six M3 hole positions on each keel plate and two lightening windows in both plates, the neck and chin gaiters, the head cradle between H2 and H3 (no part row in the spec; modelled as a placeholder with no spec part), boss and horn sizes on the servo envelopes (nominal, unverified), tyre thickness, and the display colours of internal parts.
*Revision B: Still open; CAD choices kept in params.json (CHANGES.md part 2, "Not resolved").*

*Revision C: still open; CAD choices kept in params.json (not spec text).*


**21. Hub motor.** Research brief 06 lists the motor at about 260 g against 250 g in the spec and did not return a wheel diameter. Used: the spec envelope (72 diameter x 30) and the spec mass in `parts.json`; nothing in the CAD depends on the listing figures.
*Revision B: Resolved in revision B, row D6 (spec hub motor now 260 g, listing figures recorded beside the assumed ones). The CAD envelope (72 x 30 mm) is unchanged; the wheel diameter is still unconfirmed.*


**22. Small servo shaft position.** The spec centres the H1 and H3 boxes on their joint axes. On the real XL330 the output shaft is offset toward one end of the 34 mm side (from memory, unverified here). Not modelled; it will move those servo bodies by several millimetres when the head is repacked.
*Revision B: Still open; a CAD choice (CHANGES.md part 2, "Not resolved"). Revision B places the H2 servo shaft 9.5 mm from its front end as an assumption (row M1); H1 and H3 are still centred.*

*Revision C: still open; a CAD choice. Revisit when real XL330 drawings are in hand.*


## Revision B

Found while bringing this package to revision B (`design/spec.json`, revision B, run of 2026-12-03). Nothing in `design/` was edited. The Wade envelope model was rebuilt here for the first time since revision A. Nothing was tested on hardware.

**B1. Wade ready-stance heights agree.** The rebuilt model with the duck fitted measures 464.8 mm crest up and 446.0 mm crest flat, against 465 and 446 in `undercarriages.wade.envelope_with_duck_mm`. The Wade carriage lifts the duck 156 mm, as the spec's basis says. No change needed.

**B2. Wade walking-carriage heights (406 / 392 mm) cannot be checked: "neck lowered" is not defined.** The spec's basis note asks for these to be recomputed at this step, but no joint angles are given for the walking neck. They are revision A figures: exactly 50 mm under revision A's ready heights (456 / 442), which suggests a round estimate rather than a measured pose. What the model shows with the Wade carriage (crest up / crest flat): tuck 434.5 / 423.7 mm; preen 431.5 / 430.9 mm; the lowest head-level neck inside the spine's normal-build envelope (N1 72, N2 35) 343.7 mm, which puts the head low in front of the chest and is not a walking posture. None of these is 406 / 392.
Safer reading used: the 406 / 392 figures are treated as unconfirmed, and nothing in this package depends on them. The spec should name the walking neck pose (N1, N2, H2) in `expressive_poses_deg` or beside the Wade heights; the CAD can then measure it in a minute.
*Revision C: resolved in revision C, C-36: the spec marks 406 / 392 mm as unconfirmed revision A estimates that nothing depends on. The walking neck pose is still not named; the CAD will measure it once it is.*

**B3. The duck is taller than its stated sitting height in some named poses.** The stated heights (309 sitting, 446 / 465 on Wade) are for the neutral neck. Looking down (`look_down`, H2 -28) tips the head forward and lifts the crest at the back: 330.6 mm crest up on Glide while sitting (21.6 mm over 309), 486.6 mm on Wade. `nod` gives 318.7 mm and `sleepy_droop` 316.7 mm. This is not a conflict, since the spec heights name their pose, but anything that uses the height as a clearance (dock, shelf, carry case, doorway sensor) should use 331 mm on Glide and 487 mm on Wade until the spec gives a "tallest in any named pose" figure.
*Revision C: resolved in revision C, C-36: the spec's new note (`envelope_mm.notes.height_in_named_poses`) says clearances use the tallest named pose measured by `expressive.py`, with no number typed by hand.*

**B4. Wade kit mass: the model agrees within 5 g.** The model draws 24 of the 30 Wade part rows. With purchased parts at their spec mass and the keel plate estimated from its modelled volume, the drawn parts come to 1226.3 g. The 6 rows not drawn (hip crosses, battery bay, harness, fasteners, joint boots) add 150 g, for 1376.3 g against the spec kit of 1372 g (+4.3 g, +0.3%). The difference is the Wade keel plate: 38.3 g modelled (96 x 64 x 3 mm aluminium with the CAD's holes and windows) against 34 g in the spec. With the duck core at its spec 1072 g, the roll-up is 2448 g (spec 2444) and the design mass 2644 g (spec 2640, with the spec's 8% contingency). Both stay under the 2800 g hard cap. The CAD's keel-plate windows are a CAD choice, so the spec figure is not wrong; weigh the plate when it is cut.

**B5. Revision A Wade mass figures are still in the spec text.** The spec gives the Wade design mass as 2640 g, but these places still carry revision A's 2660 g: `undercarriages.wade.torque_checks.design_mass_kg` 2.66; the open decision "Wade mass: accept 2.66 kg ..."; the decision-log reasons "the kit is 2.66 kg" and "the legged robot is 2.66 kg"; the risk "Wade is 160 g over brief 02 guidance" (budgets.py now says 140 g over); and "inside the 203 g contingency" (now 2640 - 2444 = 196 g).
Safer reading used: the torque checks at 2.66 kg are 20 g heavier than revision B and so slightly conservative; they are left as they are. Nothing in the CAD depends on these texts. The documentation builder should update the wording.
*Revision C: resolved in revision C, C-35: the texts now say 2.64 kg, 140 g over and 196 g contingency; the torque checks keep 2.66 kg with a stated (conservative) basis.*

**B6. Wade parts that the envelope model does not draw.** `hip_cross_left` and `hip_cross_right` (12 g each) have spec boxes but are not drawn; the hip servos and yokes around them are. Not a spec issue; noted so the 24-part count is not read as the whole kit.


## Engineering review fixes (findings M1 to M11)

The CAD package was fixed against the engineering review in `review/body/` (findings M1 to M11). What the package could fix, it fixed: see `review/body/FIXES-engineering.md`. The items below need a spec change. Each one is proposed in `review/body/SPEC_CHANGES_PROPOSED.md` (P1 to P10), and `check.py` reports it as a WARN naming the proposal (`params.json`, `known_spec_conflicts`) until the spec owner decides. Nothing in `design/` was edited.

**E1. Front keel screws cannot be reached (M1, proposal P1).** The 8 mm driver column from under the tub at (+40, +/-25) runs through the hip servo envelopes (1253 mm3 each). The rear pair is now reachable: the tub floor and battery liner have access holes, and the torso frame has screw-tip reliefs. Proposed: front bolts at (+40, +/-8) and the boost board turned and moved forward.
*Revision C: resolved in revision C, C-1 and C-2 (keel pattern is a hard limit: founder decision 19 with the lead; built here with its safe default, the new pattern), with the Wade side in C-57. This run: `check.py` "A 8 mm driver can reach each keel screw from below ... blocked by parts that are not removed for the swap: none"; `wade_keel.py` PASS, 4 of 4 screws clear.*

**E2. H2 head pitch is free only from -20 to +22.5 deg (M2, proposal P2).** The spec range is -30 to +35 deg, and the keep-out envelope is -28 to +33 deg. The limit is the H2 servo body against the H3 servo body: 24.9 mm3 at -30 deg and 27.3 mm3 at +35 deg. At +35 deg the upper link also meets the speaker chamber. Six of the 15 expressive poses (look_up, look_down, sleepy_droop, preen_left, preen_right, knock) are blocked by the H3 servo, and `keepout.py check` now finds blocked samples at the H2 corners of the envelope. Proposed: H2 range -20 to +22 deg, with the keep-out envelope and the expressive poses clamped to -18 to +20 deg. A test build with this proposal applied gives 15 of 15 poses free and a clean head sweep. Moving H3 forward was also tested and rejected: H3 then cuts into the bill core.
*Revision C: resolved in revision C, C-3 to C-7 (H2 axis aft, 36 mm speaker, H3 up 1 mm, neck envelope N1 floor -46 and N1 + N2 at most 106, tuck N1 -38); commanded H2 held to -28 to +29 deg (C-103, decision 26). This run: head sweep 350 of 350 free; `expressive.py` 15 of 15 free; `KO_MARGIN=2 keepout.py check` 0 of 9828 samples blocked; `margin.py` 0 of 2450 blocked.*

**E3. Microphone board against the crown wall (M3, proposal P3).** The board at (36, 0, 271) is 65 mm across and cuts the head_shell_upper crown wall (275 mm3). It also touches the speaker chamber (14 mm3) and the crest blade at the 5 deg detent (23 mm3). Proposed: a 56 mm board at x 38.5, which leaves 5.5 mm3 (0.18 mm deep) still to be settled.
*Revision C: resolved in revision C, C-8 (56 mm board at (38.5, 0, 270.5)). This run: no unlisted overlap (contact rule), 0 spec-caused overlaps; `mic_array` box 56 x 56 x 8 mm in `out/parts.json`.*

**E4. Same-link overlaps the 50 mm3 threshold hid (M4, proposals P4 to P7).** All of these were hidden by the old threshold:

| Part | Against | Overlap | Proposal |
|---|---|---|---|
| fan_and_duct | torso shell | 340.7 mm3 | P4 |
| servo_T1_tail | torso shell | 143.3 mm3, and 13.4 mm3 outside the shell | P4 |
| glide_board | tub wall | 189.6 mm3 | P5 |
| depth_sensor | torso shell | 126.3 mm3, and 43.5 mm3 outside the shell | P6 |
| hip servos | hull side | 0.5 mm3 outside the hull | P7 |

Overlaps caused by CAD parts were fixed in the model: bumper/switches, fender/cliff sensors, skeg/cliff sensors, tub/liner, tub/battery, head shell/H3, and shell/crest pin.
*Revision C: resolved in revision C: P4 by C-9 and C-10, P5 by C-11, P6 by C-12, P7 by C-13. This run: "Overlaps caused by spec positions or sizes: 0 pair(s)"; unlisted overlaps 0 among 61 rigid parts; internal parts outside their shell 0.*

**E5. Sitting side tip is 21.5 deg, not 22.7 (M11, proposal P8).** 22.7 deg holds only with the tail wheel as a point on the centreline. On its worst roller row (y +/-6.5 mm) the figure is 21.5 deg with the spec centre of mass, and 21.4 deg with the CAD's. It still meets the 20 deg rule.
*Revision C: resolved in revision C, C-14 (tip basis on the roller row) and C-31 (side tip restated 21.7 deg). This run: `tip.py` worst-row side tip 21.59 / 24.48 / 21.98 deg sitting / standing / tall (rule 20 deg, PASS); `check.py` spec 21.7 deg, model 21.6, "The spec figure is 0.10 deg above the model" (within 0.3 deg).*

**E6. Fender mass (M7, proposal P9).** With the walls raised to a printable 1.8 mm minimum, the fenders estimate 19.2 g each against 14 g in the spec.
*Revision C: resolved in revision C, C-15 (14 -> 19 g) and C-53 (21.5 g with the outrigger beam printed with each fender). This run: `out/parts.json` fender estimate 19.4 g each against the spec's 21.5 g; the mass check finds no fully modelled row over 25% off.*

**E7. Head width across the eyes (M10, proposal P10).** The eye domes measure 114.7 mm across and the shell's eye turrets 118.6 mm, against "about 114" and "up to 8 mm proud". The drawings now dimension the CAD features and warn.
*Revision C: resolved in revision C, C-16 (118.6 mm across the eyes). This run: the drawings check measures the shell across the eye turrets against the CAD (`drawings/VERIFICATION.md`, revision C run) and no longer warns.*


## Revision C

Found while installing revision C in a private copy (run of 2026-12-16, `design/spec.json` revision C, sha256 `7c9fa276...`). Nothing in `design/` was edited. Nothing was tested on hardware.

**C1. The H2 end stop (open, mechanical owner; `design/rev-c/CHANGES.md`, final-fix additions, "Mechanical").** The CAD's free H2 range with the 2-degree margin is -36 to +41 deg (`margin.py`, this run), but the final audit's gap map puts the pitch and roll servo bodies 0.44 mm apart at -30 and touching (0.00 mm) at the +35 joint end stop. Commanded pitch is held to -28 to +29 deg (decision 26, safe default 29 deg), so the end stop is never commanded. Whether the joint range becomes -30 to +31 or the parts move is the mechanical owner's call. Not changed in this install.

**C2. Stop button hole for a normally closed switch (open; founder decision 25, safe default "normally closed").** The CAD cuts a 14 mm hole (`params.json` `stop_button_diameter`). No normally closed switch has been chosen, so the hole was not re-checked against one. Check it when the part is quoted.

**C3. `render.py` had no `underside` view, although APPLY step 2 asks for `python render.py underside cutaway_left`.** Added: sitting, seen from straight below, with the parts the battery swap removes first left out and the four keel screws drawn at the spec bolt pattern (they are not CAD parts). This is a rendering aid only; no check depends on it.
