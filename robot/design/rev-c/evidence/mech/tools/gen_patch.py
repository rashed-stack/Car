"""Writes the mech lane's revision C spec patch (mech.patch.json) from the official revision B spec.

    python3 gen_patch.py <spec.json> <out.patch.json> [--stage explore|final] [--derived derived.json]

Every 'old' value is read from the spec given, so the patch refuses to apply to anything but revision B.
Derived numbers (mass roll-up, centre of mass, tip angles, heights) are NOT typed here: with --derived they are taken
from a JSON file written by the tools that compute them (budgets.py on the patched spec; cad/tip.py on the posed model).
"""
import copy
import json
import os
import sys

sys.path.insert(0, "/home/user/Car/robot/design/rev-c/tools")
import apply_patch as AP  # noqa: E402

spec = json.load(open(sys.argv[1]))
out = sys.argv[2]
stage = "final"
derived = None
for i, a in enumerate(sys.argv):
    if a == "--stage":
        stage = sys.argv[i + 1]
    if a == "--derived":
        derived = json.load(open(sys.argv[i + 1]))
ENV = os.environ
ops = []


def g(path):
    return AP.get(spec, path)


def setv(path, new, why, source):
    old = g(path)
    if json.dumps(old, sort_keys=True) == json.dumps(new, sort_keys=True):
        return
    ops.append({"op": "set", "path": path, "old": old, "new": new, "why": why, "source": source})


def add(path, new, why, source):
    ops.append({"op": "add", "path": path, "new": new, "why": why, "source": source})


P = lambda n: "parts[name=%s]" % n
S = lambda n: "sensors[name=%s]" % n
J = lambda n: "joints[name=%s]" % n

# ---------------------------------------------------------------- P1 keel screws
setv("keel_interface.mechanical.bolt_pattern_mm.positions", [[40, 8], [40, -8], [-40, 25], [-40, -25]],
     "The front pair moves inboard between the hip servos so all four M4 screws can be fitted and driven straight up from below.", "P1")
setv("keel_interface.mechanical.bolt_pattern_mm.y", 16,
     "The front pair is now 16 mm apart (the rear pair stays 50 mm apart; see y_rear).", "P1")
add("keel_interface.mechanical.bolt_pattern_mm.y_rear", 50, "Rear pair spacing, unchanged, stated separately now that the pattern is mixed.", "P1")
add("keel_interface.mechanical.bolt_pattern_mm.note",
    "Revision C: trapezoid pattern. Front pair at x +40, y +/-8 (16 apart, between the Glide hip servos); rear pair at x -40, y +/-25 (50 apart). "
    "Screws go up from below through the undercarriage plate into the tapped core plate. Every undercarriage (Glide, Wade) keeps an 8 mm "
    "driver column clear from the floor to each screw head, with only the battery removed",
    "Says how the mixed pattern is driven and what every undercarriage must keep clear.", "P1")
setv("keel_interface.mechanical.undercarriage_plate", "6061 aluminium, 96 x 64 x 3 mm, four 4.5 mm clearance holes on the revision C pattern (front pair 16 apart, rear pair 50 apart)",
     "Names the new pattern on the undercarriage half (Glide and Wade plates).", "P1")
setv("keel_interface.mechanical.core_plate", "6061 aluminium, 96 x 64 x 4 mm, four tapped M4 holes on the revision C pattern (front pair 16 apart, rear pair 50 apart)",
     "Names the new pattern on the core half.", "P1")
add("keel_interface.mechanical.wade_side_access",
    "Revision C, Wade side of the keel-screw access rule (tested on the Wade envelope model, tools/wade_keel_fix.py): a 9 mm clearance hole "
    "in the pelvis deck and the pelvis shroud under each of the four screws; two 10 mm holes in the gait controller board at (+40, +/-8) "
    "(about 6.5% of its area); the hip roll servos 1.5 mm further outboard (inner faces at y +/-29.5); the feet's inner edges at y +/-13 "
    "(were +/-10) so a straight driver reaches the front pair from the floor with the kit standing",
    "With the revision B pattern the front columns ran through the Wade knee servos (1253 mm3); with the new pattern only these four small changes are needed on the Wade side.", "P1")
bb = g(P("boost_18v_and_motor_switch"))
nb = copy.deepcopy(bb)
nb["position_mm"] = [61, 0, 18]
nb["bbox_mm"] = [22, 45, 12]
nb["role"] = bb["role"].replace("on the hull floor between the hip servos", "on the hull floor ahead of the hip servos, turned across the hull, clear of the front keel-screw columns")
setv(P("boost_18v_and_motor_switch"), nb, "The board sat over the new front screw columns; it turns 90 degrees and moves ahead of the hips.", "P1")

# ---------------------------------------------------------------- P2 head pitch
H2AFT = float(ENV.get("H2AFT", "3.0"))
if H2AFT:
    j = g(J("H2_head_pitch"))
    nj = copy.deepcopy(j)
    nj["origin_mm"] = [round(37 - H2AFT, 2), 0, 240]
    setv(J("H2_head_pitch"), nj, "The H2 axis and servo move %.1f mm aft so the H2 servo clears the H3 servo over the full -30 to +35 range plus 2 degrees." % H2AFT, "P2")
    sp = g(P("servo_H2_head_pitch"))
    ns = copy.deepcopy(sp)
    ns["position_mm"] = [round(29.5 - H2AFT, 2), 0, 240]
    setv(P("servo_H2_head_pitch"), ns, "The H2 servo moves aft with its axis.", "P2")

# The 40 mm x 18 driver's lower front edge is met by the neck top when the head is pitched up past about +31 deg with
# H1 turned (rev B already: upper link / speaker in 30 of 350 sweep poses at +35). A 36 mm x 15 driver with the same top
# and rear clears the whole H1 x H3 range at H2 +37 (tools/probe_driver2.py).
d = copy.deepcopy(g(P("speaker_driver")))
d["position_mm"] = [-20.5, 0, 246]
d["bbox_mm"] = [15, 36, 36]
d["role"] = d["role"].replace("40 mm 4 ohm 5 W full-range driver", "36 mm 4 ohm 3 to 5 W full-range driver, 15 mm deep or less")
setv(P("speaker_driver"), d, "A 36 mm x 15 mm driver, top and rear where the 40 mm one was, leaves room for the neck top with the head pitched up to +37 deg and turned to +/-152 deg.", "P2")
setv("audio.speaker.driver", "36 mm, 4 ohm, 3 to 5 W full-range, 15 mm deep or less", "The driver is smaller so the neck clears the back of the head over the whole head-pitch range.", "P2")
h = copy.deepcopy(g(P("servo_H3_head_roll")))
h["position_mm"] = [64, 0, 240]
setv(P("servo_H3_head_roll"), h, "The H3 servo moves 1 mm aft along its axis (its front lower corners touched the inside of the chin, 0.6 mm3) and 1 mm up with its axis (the H1 servo's top corner reached it 2 deg beyond the H2 and H3 limits).", "P2")
j3 = copy.deepcopy(g(J("H3_head_roll")))
j3["origin_mm"] = [40, 0, 240]
setv(J("H3_head_roll"), j3, "The H3 axis rises 1 mm with its servo, to the height of the H2 axis.", "P2")
# Keepout envelope with 2 deg margin (KO_MARGIN=2 run of cad/keepout.py): the only blocked samples were at the corner
# N1 -50 / N2 8 (head on the tail with H1 +/-150, head on the body at H2 +35). N1 -48/N2 8 and N1 -50/N2 10 are free
# (tools/probe_kom.py), so the envelope's N1 floor rises 2 deg. No pose inside the envelope uses N1 below -13.3.
ko = g("safety_limits.neck_head_keepout.envelope_deg.N1")
setv("safety_limits.neck_head_keepout.envelope_deg.N1", [-46, ko[1]],
     "With every envelope limit widened by 2 deg the corner N1 -50 / N2 8 puts the head on the tail or body; raising the N1 floor 2 deg gives the 2 deg margin everywhere.", "P2")
# Second corner found by the same 2 deg margin run (final2): N1 50 / N2 62 (N1 + N2 = 112) with H2 -30 and H3 +/-20
# puts the head on the body (53 to 194 mm3); N1 + N2 = 110 at that margin is still blocked (48/62: 35 mm3), 108 is free
# along the whole edge (tools/probe_q.py: 46/62, 50/58, 58/48, 70/40, 75/35 free). So the sum limit drops 110 -> 106.
setv("safety_limits.neck_head_keepout.envelope_deg.N1_plus_N2_max", 106,
     "With the limits widened by 2 deg the head, pitched down and rolled, meets the body where the neck is folded furthest forward; a sum limit of 106 keeps 2 deg of margin.", "P2")
sm = g("safety_limits.neck_head_keepout.summary")
setv("safety_limits.neck_head_keepout.summary", sm.replace("N1 -48 to", "N1 -46 to").replace("N1 + N2 at most 110", "N1 + N2 at most 106"),
     "Summary follows the N1 floor.", "P2")
setv("expressive_poses_deg.tuck.N1", -38, "Tuck with N1 -40 had no margin: 2 deg more of N1, N2 or H2 put the head on the tail; at -38 every joint can move 2 deg either way without contact.", "P2")

# ---------------------------------------------------------------- P3 microphone board
MICX = float(ENV.get("MICX", "38.5"))
MICD = float(ENV.get("MICD", "56"))
MICZ = float(ENV.get("MICZ", "270.5"))
m = copy.deepcopy(g(P("mic_array")))
m["position_mm"] = [MICX, 0, MICZ]
m["bbox_mm"] = [MICD, MICD, 8]
setv(P("mic_array"), m, "A %.0f mm board at x %.1f fits under the crown wall and clear of the crest blade at every detent." % (MICD, MICX), "P3")
sm = g(S("microphones_x4"))
setv(S("microphones_x4") + ".position_mm", [MICX, 0, sm["position_mm"][2]], "The microphone ring follows the board.", "P3")

# ---------------------------------------------------------------- P4 to P7 internal parts through shells
f = copy.deepcopy(g(P("fan_and_duct")))
f["position_mm"] = [-71.5, 0, 87.6]
f["bbox_mm"] = [29, 30, 17]
f["role"] = "30 mm exhaust fan (low-profile, 30 x 30 x 15 class) and duct to the stern vent"
setv(P("fan_and_duct"), f, "The fan box ran 0.8 mm into the stern wall; a lower-profile fan sits inside it.", "P4")
t = copy.deepcopy(g(P("servo_T1_tail")))
t["position_mm"] = [-70, 0, 109.5]
setv(P("servo_T1_tail"), t, "The T1 box ran through the roof of the back; it drops 2.5 mm.", "P4")
tj = copy.deepcopy(g(J("T1_tail_wag")))
tj["origin_mm"] = [-70, 0, 109.5]
setv(J("T1_tail_wag"), tj, "The T1 axis follows its servo.", "P4")
gb = copy.deepcopy(g(P("glide_board")))
gb["position_mm"] = [-32.5, -45, 28]
setv(P("glide_board"), gb, "The board ran through the swing-arm recess wall and the bilge; it moves 4.5 mm aft and 6 mm up.", "P5")
ds = copy.deepcopy(g(P("depth_sensor")))
ds["position_mm"] = [72, 0, 84]
setv(P("depth_sensor"), ds, "The tilted board ran through the chest wall; it moves 4 mm aft (window unchanged).", "P6")
setv(S("depth_8x8") + ".position_mm", [72, 0, 84], "Sensor frame follows the board.", "P6")
for side, sg in (("HL_hip_left", 1), ("HR_hip_right", -1)):
    hp = copy.deepcopy(g(P("servo_" + side)))
    hp["position_mm"] = [26, sg * 31.2, 27.6]
    setv(P("servo_" + side), hp, "The hip servo's lower outer edge poked through the bilge; it moves 0.8 mm inboard (axis unchanged).", "P7")

if stage == "explore":
    json.dump(ops, open(out, "w"), indent=1)
    print("explore patch: %d operations" % len(ops))
    sys.exit(0)

# ---------------------------------------------------------------- P8 tip angles: basis
add("stability.tail_wheel_roller_row_y_mm", 6.5,
    "The tail omni wheel stands on one of its two roller rows (y +/-6.5 mm in the model), never on the centreline; the side tip angle is taken on the row away from the tip.", "P8")
setv("stability.side_tip_basis",
     "Revision C: support at the contact centres (pad centres sitting, tyre centres standing and tall) and the tail wheel on its roller row away from the tip side "
     "(stability.tail_wheel_roller_row_y_mm), the worst case. Recomputed by budgets.py from the parts table; cross-checked on the posed CAD by cad/tip.py",
     "The old basis put the tail wheel on the centreline and called it conservative; it is not, by about 1.3 degrees.", "P8")

# ---------------------------------------------------------------- P9 fender mass
for side in ("fender_left", "fender_right"):
    fp = copy.deepcopy(g(P(side)))
    fp["mass_g"] = 19
    setv(P(side), fp, "The modelled fender (arch band kept at 1.8 mm over the wheel sweep since review fix M7) estimates at 19 g including the 2 g sensor bracket; 14 g was the pre-M7 figure.", "P9")

# ---------------------------------------------------------------- P10 head width
setv("envelope_mm.notes.head_width_across_eye_bezels", 118.6,
     "Measured on the revision C CAD (eye bezels proud of the shell); 114 was the shell alone.", "P10")

# ---------------------------------------------------------------- derived values (recomputed by tools, never typed)
if derived:
    for d in derived["ops"]:
        setv(d["path"], d["new"], d["why"], d["source"])

json.dump(ops, open(out, "w"), indent=1)
print("%s patch: %d operations" % (stage, len(ops)))
sys.exit(0)
if False:
    json.dump(ops, open(out, "w"), indent=1)
    print("explore patch: %d operations" % len(ops))
    sys.exit(0)
