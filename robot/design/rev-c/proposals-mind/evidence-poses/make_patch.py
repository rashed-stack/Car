"""Poses lane: write poses.patch.json against base.spec.json (Q16, Q19, Q23). Figures come from work/*.json."""
import json, sys
BASE, OUT, KN = sys.argv[1], sys.argv[2], sys.argv[3]
s = json.load(open(BASE))
kn = json.load(open(KN))
ops = []
def get(path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("ap", "/home/user/Car/robot/design/rev-c/tools/apply_patch.py")
    ap = importlib.util.module_from_spec(spec); spec.loader.exec_module(ap)
    node = s
    for t in ap.parse_path(path):
        node = ap._step(node, t, path)
    return node
def op_set(path, new, why, src):
    ops.append(dict(op="set", path=path, old=get(path), new=new, why=why, source=src))
def op_add(path, new, why, src):
    ops.append(dict(op="add", path=path, new=new, why=why, source=src))
KO = "safety_limits.neck_head_keepout"
# ---------------------------------------------------------------- Q23: the head pitch band
op_set(KO + ".envelope_deg.H2", [-28, 29],
       "The H2 servo case and the H3 servo case close as the head pitches: 0.61 mm real gap at +29 deg, 0.09 mm at +33, 0 at +35 "
       "(revision C model, Manifold.min_gap). +29 keeps at least 0.6 mm; -28 keeps 0.78 mm.", "Q23")
op_set(KO + ".envelope_deg.H2_max_base", 29, "Same as the top of envelope_deg.H2 (gen_limits.py requires the two to match).", "Q23")
op_set(KO + ".envelope_deg.H2_per_abs_H1", 0.175,
       "With the top at 29 the revision B slope (0.2) would forbid a level head when fully turned (29 - 29.6 < 0). 0.175 keeps the "
       "line 29 - 0.175 |H1| at or under the revision C line that the mechanical lane checked (33 - 0.2 |H1|, 0 blocked samples, also "
       "2 deg beyond) for every |H1| up to 148: at 148 it is 3.1 deg (was 3.4).", "Q23")
op_set(KO + ".summary", "N1 -46 to 73, N2 10 to 60, N1 + N2 at most 106; H1 -148 to 148, H3 -18 to 18, H2 from -28 up to 29 - 0.175 |H1| - |H3|/2",
       "Summary follows the head pitch band (Q23).", "Q23")
op_add(KO + ".head_clearance", {
    "rule": "Every head pitch the spine commands, in a JOINT_MOVE or in a spine-owned posture (tuck, preen, knock), lies in the band "
            "envelope_deg.H2 (-28 to 29 deg). Inside the head the H2 servo case and the H3 servo case then stay at least 0.6 mm apart in the "
            "3D model. The band depends on H2 only (H1, H3, N1 and N2 do not change this gap).",
    "gap_mm_by_H2_deg": {"-30": 0.44, "-28": 0.78, "-25": 1.26, "-20": 1.99, "0": 4.0, "20": 1.99, "25": 1.26, "28": 0.78, "29": 0.61,
                         "30": 0.44, "32": 0.14, "33": 0.09, "35": 0.0},
    "basis": "Revision C candidate CAD (mech_cad.diff applied, cad/build.py), poses lane gapmap.py: Manifold.min_gap between the neck-top "
             "parts (upper link, H1 servo, H2 servo, wrist bracket) and the head parts (H3 servo, shell, speaker chamber, camera), H1 "
             "0/+-45/+-90/+-148, H3 -18/0/18, H2 every 1 deg. The closest pair is always the H2 servo against the H3 servo. The CAD contact "
             "rule (over 0.5 mm3 and 0.1 mm deep) does not see this: the two cases overlap 0.35 mm3, 0.3 mm deep, at +41 deg and still pass. "
             "Servos are modelled as sharp-edged boxes; the real cases' rounded edges may add a few tenths of a millimetre (not measured).",
    "rig_check": "Week-2 neck rig: at H2 -28 and +29 a 0.5 mm feeler passes between the H2 and H3 servo cases; the band is widened only "
                 "after a CAD change that adds room and a new gap map"}, "The clearance rule behind the head pitch band, and its evidence.", "Q23")
op_add(KO + ".single_source", {
    "rule": "The neck and head envelope and every spine pose are written once, here and in expressive_poses_deg. protocol/gen_limits.py "
            "turns them into protocol/limits.json; the firmware header (firmware/tools/gen_headers.py, with build-time checks against this "
            "file) and the limits checksum come from limits.json; the brain (look clamp, express, play, clip dry run), persona "
            "validate_expressions.py and check_skills.py, and integration cross_check.py read limits.json. No package keeps its own copy of "
            "a range, a pose or a knock figure.",
    "expressions": "persona/expressions.json is the one authored copy of the expression keyframes. The brain plays that file (or a copy "
                   "generated from it byte for byte, checked by integration cross_check.py); a hand-kept second copy is not allowed.",
    "proof": "At each spec revision: cad/expressive.py and cad/keepout.py check (the envelope), and the poses lane's posecheck run over every "
             "spine posture path, every expression and gesture frame and the moves between them, and every skill clip, on the revision's CAD."},
    "Review found two differing copies of the expressions and a brain-only head range (Q19, Q23).", "Q23")
op_set(KO + ".postures_outside",
       "tuck, preen_left, preen_right and knock (expressive_poses_deg) lie outside the envelope (their N1 or N2); they run only as "
       "spine-owned posture sequences (POSTURE, KNOCK), straight joint-space lines through rest, checked in the CAD (cad/keepout.py and the "
       "posecheck run) and on the week-2 neck rig. Their head pitch stays inside the head_clearance band",
       "The spine-owned poses are outside the envelope only in the neck; their H2 must keep the head clearance (Q23).", "Q23")
op_set("expressive_poses_deg.look_up", {"H2": 29, "what": "Looks up (envelope limit, head facing forward)"},
       "33 left 0.09 mm between the H2 and H3 servo cases; 29 leaves 0.61 mm (Q23).", "Q23")
op_set("expressive_poses_deg._basis",
       "Revision C: named sitting poses (degrees; joints not listed stay at the neutral S-pose, head joints at 0). Each is inside the controller "
       "clamp (range less 2 degrees), inside the head pitch band of safety_limits.neck_head_keepout.head_clearance, and free of collision in the "
       "revision C CAD (cad/expressive.py; poses lane posecheck: also in the standing and tall body poses and along the straight move from "
       "rest). The spine refuses neck and head targets outside safety_limits.neck_head_keepout; tuck, preen and knock lie outside it and run "
       "only as spine-owned posture sequences",
       "Revision C basis; the head pitch band applies to every pose (Q23).", "Q23")
# ---------------------------------------------------------------- Q16: knock
op_set("expressive_poses_deg.knock", {"N1": 72, "N2": 52, "H2": 28, "touches_surface": True,
       "what": "Knock (sitting): soft bill tip on the surface about 160 mm ahead of the origin, bill nearly upright; between taps N1 lifts back "
               "to the approach point and N2 holds (safety_limits.knock.profile is the rule)"},
       "H2 32 left 0.14 mm between the H2 and H3 servo cases while the bill is pressed; 28 leaves 0.78 mm and cuts the H2 load from a 8 N "
       "tip force from 0.09 to 0.04 N-m. The revision C model puts first contact on a flat surface at N1 71.95 (H2 28), so N1 72 stays.", "Q16")
op_set("safety_limits.knock.pose", "expressive_poses_deg.knock (N2 52, H2 28); N1 finds the surface", "Knock head pitch 32 -> 28 (Q16).", "Q16")
op_add("safety_limits.knock.approach_n1_deg", 11,
       "Measured on the revision C model at N2 52, H2 28: the bill tip meets a flat surface at N1 71.95 and a surface 25 mm higher at N1 61.06; "
       "11 deg short of the knock pose (N1 61) puts the tip 25.1 mm above. The tip-speed formula (25 mm / 25 mm/s x 10 deg/s = 10 deg) gives "
       "only about 23 mm, because the vertical tip speed at 10 deg/s is 22 to 24 mm/s, not 25.", "Q16")
op_add("safety_limits.knock.tip_speed_basis",
       "Revision C model, N2 52, H2 28: at 10 deg/s of N1 the bill tip moves 29 mm/s along its arc (166 mm from the N1 axis) and 22 to 24 mm/s "
       "towards a flat surface between 25 mm above it and contact; tip_speed_max_m_s (0.025) is the speed towards the surface",
       "Makes the 0.025 m/s figure testable (Q16).", "Q16")
op_add("safety_limits.knock.reach_band_mm",
       {"below": 2, "above": 10,
        "note": "The spine never drives N1 past 73 deg (the clamp). On the revision C model the tip reaches 2.5 mm below the nominal surface "
                "at N1 73.14, so a surface more than about 2 mm lower than the knock pose's reach is a miss: no contact, no force, the KNOCK "
                "ends reporting no contact. A surface up to 10 mm higher is met inside the slow, torque-capped approach (25 mm). The press "
                "is also cut at N1 73: on a nominal surface it is about 1 deg, not 3."},
       "States what the surface tolerance means with the N1 clamp (Q16; reach part of Q7 stays with the control lane).", "Q16")
rows = kn["rows"]
op_set("contact_forces_N[where=Bill tip during a knock].simulated_N", {
    "held_N": round(kn["worst_held_N"], 2), "impact_N": round(kn["worst_impact_N"], 2),
    "by_surface_error_mm": {k: {"impact_N": round(r["peak_N"], 2), "held_N": round(r["steady_N"], 2)} for k, r in rows.items()},
    "basis": "Revision C profile with the poses lane's knock pose (N2 52, H2 28): sim/exp_revc.py knock (DYN's script, unchanged) on the "
             "candidate spec with only expressive_poses_deg.knock.H2 set to 28; 25 mm slow approach, N1 capped at 0.40 N-m for the whole "
             "descent, press 3 deg past measured contact (the sim does not apply the spine's N1 73 deg clamp, so its press is deeper than the "
             "spine's on surfaces at or below nominal: conservative); surface 10 mm low to 12 mm high; contact stiffness and damping are "
             "estimates. At H2 32 the same run gives 7.81 N held and 8.14 N impact (DYN's figures)"},
       "Forces re-simulated for the H2 28 knock pose: still under 8 N held and 12 N impact (Q16).", "Q16")
op_set("body_tools[name=knock].limits",
       "Only when sitting; held tip force at most 8 N and impact at most 12 N (final 25 mm at 10 deg/s on N1 capped at 0.4 N-m, silicone-capped "
       "tip); refused unless the depth sensor confirms a surface 150 mm ahead; at most 5 taps",
       "The tool text still said 'final 10 mm' (revision B); MASTER_SPEC already says 25 mm (Q16).", "Q16")
# ---------------------------------------------------------------- look clamp (Q19 / brain side)
op_set("body_tools[name=look].args", {"target": "person | sound | place:NAME | angles", "yaw_deg": "-148..148", "pitch_deg": "-28..29"},
       "The tool's ranges are the envelope's, not the joint table's: yaw -148..148, pitch -28 up to 29 - 0.175 |yaw| - |roll|/2 (Q19, Q23).", "Q19")
op_set("body_tools[name=look].limits",
       "Head joints only. Head speed at most the joint caps (H1 300, H2 and H3 240 deg/s); while a person is speaking each head joint at most "
       "20% of its cap (H1 60, H2 and H3 48 deg/s). The tool clamps every target into the neck and head envelope read from limits.json "
       "(safety_limits.neck_head_keepout: yaw -148..148, roll -18..18, pitch from -28 up to 29 - 0.175 |yaw| - |roll|/2; joints it does not "
       "name stay where they are) before sending it, and reports the joints it clamped to the model; the spine refuses anything outside",
       "Names the clamp the brain applies and where its figures come from (Q19, Q23).", "Q19")
op_add("expression_rules[+]",
       "Every expression, gesture, skill clip and look target stays inside the neck and head envelope (safety_limits.neck_head_keepout, "
       "head pitch -28 to 29 degrees at revision C); persona/expressions.json is the one authored copy of the keyframes and is checked "
       "on the revision's 3D model, moves between frames included.",
       "Q19 recommendation: expressions follow the head revision's collision-free range; one copy (review found two).", "Q19")
json.dump(ops, open(OUT, "w"), indent=1, ensure_ascii=False)
print(len(ops), "operations")
