# Spec issues and gaps found while building the CAD

Source checked: `design/spec.json` (dated 2026-12-01) and `design/MASTER_SPEC.md`. Nothing in `design/` was edited. Each entry gives the evidence and the value the CAD uses instead. Volumes come from `python check.py` (mesh-based, see CHECK_REPORT.md); the model is design-intent CAD, so treat small figures as indicative. Nothing here was tested on hardware.

Entries 1 to 8 change what the robot can do or how it looks and need a decision. Entries 9 to 20 are packaging details and gaps.

## Need a decision

**1. Head pitch (H2) has no free travel at envelope level.**
The H2 servo box (`servo_H2_head_pitch`, x 27 to 47) and the H3 servo box (`servo_H3_head_roll`, x 47 to 73) share the face x = 47. The H2 body is on the neck side, so it turns about its own shaft relative to the head, and its corners enter the H3 box at once. Sweep result with the other joints at zero: free at 0 deg only (2.5 deg steps); 77 mm3 of overlap at -2.5 deg, 67 mm3 at +2.5 deg, 2,619 mm3 at -45 deg. The boxes also leave no axial room for the H1 horn (H1 top z = 215.0, H2 bottom z = 215.5) or the H3 horn. The audit's own note says the head was checked as boxes only; this is the result of sweeping them.
Used: boxes as specified; 0.5 mm markers drawn in place of the H1 and H3 horns. The head needs repacking (move H3 forward or the pitch axis back) before the stated -45 to +40 deg range means anything.

**2. Head pitch is also limited by the rear speaker compartment and the head shell.**
With the neck top swept over the full H1, H2, H3 ranges, 25 of 315 sampled poses are free. Blockers: H3 servo (280 poses), head shell (133), speaker chamber and driver (98). The neck opening in the lower head shell is cut for H2 -25 to +25 deg and H3 -15 to +15 deg (`params.json`); a larger opening removes most of the lower shell. The opening is closed by a knit "chin gaiter", which is a CAD addition.
Used: opening for +/-25 deg pitch and +/-15 deg roll, chin gaiter drawn as a soft part.

**3. Neck elbow: the N2 and H1 servo boxes collide over the whole N2 range.**
`servo_N2_neck_elbow` (top z = 189.5) and `servo_H1_head_yaw` (bottom z = 189.0) overlap by 323 mm3 in the reference pose, and the H1 box sweeps through the N2 box as the elbow moves: 4,080 mm3 at N2 = +120 deg. No sampled N2 angle is free.
Used: boxes as specified. The upper link needs to be longer, or the H1 servo moved up, by roughly the 16 mm corner radius of the N2 servo about its shaft.

**4. N1 forward range stops at the chest.**
The N1 axis is 10 mm under the back (z = 120 against 130). The lower link needs a slot in the back from about x = -16 to x = +86 (with its knit cover) just to move between -50 and +45 deg. With that slot the link is clear from -50 to +60 deg and meets the chest shell from +65 deg (125 mm3) to +85 deg (553 mm3). Reaching +85 deg needs a trough about 48 mm wide down the chest (estimate from the link geometry, not modelled).
Used: slot for N1 -50 to +45 deg (`collar_slot_n1_range_deg`), covered by a knit neck gaiter, which is a CAD addition.

**5. Camera module and microphone board do not fit inside the 120 x 98 x 84 egg.**
`camera_module` (10 x 32 x 32 at 84, 0, 262) reaches z = 278; the egg surface at x = 84 is at about z = 265. 59% of the box (6,085 mm3) is outside the head. `mic_array` (65 diameter x 8 at z 272 to 280) has 13% (3,420 mm3) outside the crown, even with the fuller cross-section used here (superellipse exponent 2.4; a true ellipse is worse).
Used: both at their spec positions. The exterior renders hide internal parts; the cutaway renders show both boards sticking out. In the tall pose the camera box is the highest point of the model.

**6. Crest geometry cannot meet all of its own numbers.**
A 44 mm blade from the pivot (4, 276) at 65 deg above horizontal reaches z = 315.9, not the stated 300. At 5 deg a straight 44 mm blade from x = 4 runs past the back of the head (x = -28). "Lies flush in a groove when flat" puts the blade in the rear 30 mm of the head, which is the speaker compartment.
Used: blade 44 long, 20 tall at the root, 5 thick; "angle above the crown" measured from a crown line 31.0 deg below horizontal, chosen so the top of the blade is at z = 300 at the 65 deg detent (sitting height 300.0, crest flat 286.0, both as in the spec). Result: the blade overlaps the speaker driver by 73 / 340 / 865 mm3 and the microphone board by 122 / 164 / 256 mm3 at the 65 / 35 / 5 deg detents, and the flat blade tip overhangs the back of the head by about 7 mm.

**7. Standing and tall heights are overstated.**
The spec gets 316 and 332 mm by adding the rise at the collar (16.1 and 29.3 mm) to the sitting height. The body rotates about the tail-wheel axle, so points behind the collar rise less. With the neck held in its sitting pose the model gives 306.3 mm standing (crest tip) and 314.8 mm in the tall pose (the protruding camera box; 308.9 mm at the head shell without it). Body pitch (7.01 and 13.34 deg) and collar rise (16.1 and 29.2 mm) match the spec.
Used: the modelled geometry. Overall length also changes: 247.8 mm standing, 253.4 mm tall.

**8. H2 sign convention.**
The joint table gives axis (0, 1, 0) and "positive looks up". Right-hand rotation about +y lowers the bill; N1, N2 and the hips do follow the right-hand rule about the same axis.
Used: positive H2 looks up, as the text says (`risha_cad/kin.py`, `SIGN["H2"] = -1`; also recorded in `out/poses.json`). The simulation and firmware builders need to use the same choice.

## Packaging details

**9. Speaker chamber volume.** The rear compartment as boxed (30 x 64 x 46 clipped to the head interior, 1.6 mm walls) holds 51.2 cc, or 29.2 cc after the 40 mm driver, against the 60 cc stated.

**10. Tail servo, fan and power board share volume.** `servo_T1_tail` / `fan_and_duct` 1,800 mm3; `power_board` / `fan_and_duct` 1,215 mm3 (both are overlaps of the spec boxes; each is under the audit's 15% threshold).

**11. No depth for the stop button.** The button is at (-76, 0, 128) and the top of the tail servo box is at z = 125 directly below it. A 14 mm deep switch body (assumed size) overlaps the servo by 2,715 mm3.

**12. `stop_button_power_usbc` part box** (30 x 40 x 20 at -82, 0, 108) reaches x = -97, past the stern at x = -88. Used: bodies placed at the three control positions in `controls_and_ports`.

**13. N1 and T1 servo boxes against a rounded torso.** The N1 servo box top is at z = 130, the top of the back, so 4% of it is outside the modelled shell where the chest starts to fall. The T1 box corner (x = -86, z = 125) is 3% outside the rounded stern (12 mm end radius, a CAD choice).

**14. Depth sensor box orientation.** `depth_sensor` is 13 x 18 x 4 lying flat at (78, 0, 84), which reaches x = 84.5, past the bow at x = 82. Used: a 4 x 18 x 13 board facing forward, tilted 25 deg down, at the same centre.

**15. Boards in the hull corner.** `glide_board` (14% outside) and `boost_18v_and_motor_switch` (8% outside) reach y = -62 and -63 at x = -58 to -66, where the hull is about 55 mm wide per side (the landmark table gives 100 mm overall at x = -70).

**16. Bow bumper box runs into the wheels.** `bow_skirt_bumper` is 120 wide at x 79 to 89, z 6 to 30. The wheels' inner faces are at y = +/-57 and the tyre reaches x = 92 at z = 18; the swing arms occupy y 50 to 56 back to x = 69. Used: a lip 96 mm wide from x = 71 to 88 that follows the bow.

**17. Hip lower limit.** At HL = -20 deg the wheel centre is at z = 44.0 and the tyre top at 80, above the fender top (z = 78). The wheel or arm meets the modelled fender from -15 deg down; it is clear from -14 to +35 deg.

**18. Skeg clearance text.** MASTER_SPEC 6.7 says the skeg "keeps 15 mm or more in every pose". With the stated rake (6 mm at x = -72 to 22 mm at x = -128) the underside at the stern (x = -88) is 12.1 mm standing by hand calculation; the model measures 11.4 mm standing and 13.5 mm tall. The audit's 4 mm limit is met.

**19. Hip servo against the hull wall.** The hip servo's outer face is at y = 49.5 and the swing arm starts at y = 50, so there is no room for a hull wall between them. Used: a window in the swing-arm recess wall the size of the servo body.

## Gaps filled with CAD choices

**20. Items the spec does not give.** All are in `params.json`: the body outline between the landmark points (half-width and top-profile control points), 12 and 14 mm end radii, head cross-section exponent, wing strake outline and its two 2.6 / 4.0 mm layers, the six M3 hole positions on each keel plate and two lightening windows in both plates, the neck and chin gaiters, the head cradle between H2 and H3 (no part row in the spec; modelled as a placeholder with no spec part), boss and horn sizes on the servo envelopes (nominal, unverified), tyre thickness, and the display colours of internal parts.

**21. Hub motor.** Research brief 06 lists the motor at about 260 g against 250 g in the spec and did not return a wheel diameter. Used: the spec envelope (72 diameter x 30) and the spec mass in `parts.json`; nothing in the CAD depends on the listing figures.

**22. Small servo shaft position.** The spec centres the H1 and H3 boxes on their joint axes. On the real XL330 the output shaft is offset toward one end of the 34 mm side (from memory, unverified here). Not modelled; it will move those servo bodies by several millimetres when the head is repacked.
