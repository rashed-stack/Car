"""Sheet 05: Glide undercarriage."""
import math
from .draft import Sheet, View, V, S, J, P, SN, MIN_FONT, BL
from .partview import PARTS, draw_parts, centre
from .s02_exploded import spaced

G = 'S["undercarriages"]["glide"]'


def build():
    sh = Sheet("05", "Glide undercarriage", "1:2, 1:4")
    cad = PARTS()
    glide = [n for n, r in cad.items() if r["assembly"] == "glide" and r["kind"] != "visual"]
    g = S["undercarriages"]["glide"]["geometry_mm"]
    # ---- side view 1:2
    k = 0.5
    sv = View("side_left", 130, 100, k)
    draw_parts(sh, sv, glide)
    sh.line(sv((150, 0, 0))[0], sv.oy, sv((-150, 0, 0))[0], sv.oy, "thin")
    hip = J("HL_hip_left")["origin_mm"]; wc = J("DL_wheel_left")["origin_mm"]; tw_ = J("TW_tail_wheel")["origin_mm"]
    ph, pw, pt = sv(hip), sv(wc), sv(tw_)
    for p in (ph, pw, pt):
        sh.cross(*p, r=4)
    sh.line(ph[0], ph[1], pw[0], pw[1], "ctr")
    sh.dim_aligned(ph, pw, -7, V(G + '["geometry_mm"]["arm_length"]', "arm {}"))
    gy = sv.oy
    sh.dim((pw[0], gy), (pt[0], gy), gy + 10, V('J("DL_wheel_left")["origin_mm"][0] - J("TW_tail_wheel")["origin_mm"][0]', "{} sitting"))
    sh.dim((sv((0, 0, 0))[0], gy), (ph[0], gy), gy + 18, V('J("HL_hip_left")["origin_mm"][0]', "{}"), text_pos="out2")
    sh.dim((sv((0, 0, 0))[0], gy), (pw[0], gy), gy + 26, V('J("DL_wheel_left")["origin_mm"][0]'))
    sh.dim((sv((0, 0, 0))[0], gy), (pt[0], gy), gy + 26, V('-J("TW_tail_wheel")["origin_mm"][0]'))
    sh.cline(sv((0, 0, 0))[0], gy + 28, sv((0, 0, 0))[0], sv((0, 0, 50))[1])
    xr = sv((105, 0, 0))[0]
    sh.dim((pw[0], gy), (pw[0], pw[1]), xr - 2, V('J("DL_wheel_left")["origin_mm"][2]'), "v")
    sh.dim((ph[0], gy), (ph[0], ph[1]), xr - 10, V('J("HL_hip_left")["origin_mm"][2]'), "v", text_pos="out1")
    sh.leader(pw[0] - 12, pw[1] - 14, pw[0] - 14, pw[1] - 30, None, val=V(G + '["geometry_mm"]["wheel_diameter"]', "hub wheel Ø{} x %s wide" % g["wheel_width"]))
    sh.leader(pt[0] + 8, pt[1] - 9, pt[0] + 16, pt[1] - 30, None, val=V(G + '["geometry_mm"]["tail_wheel_diameter"]', "omni tail wheel Ø{}"), anchor="start")
    # skeg rake
    sk = P_ = None
    sh.view_label(sv.ox, 40, "GLIDE, SIDE FROM LEFT (CORE REMOVED)", "1:2, sitting")
    # ---- plan 1:2
    tv = View("top", 130, 182, k)
    draw_parts(sh, tv, [n for n in glide if n not in ("keel_plate_glide",)])
    lab = [("hub_motor_left", "Hub motor L"), ("swing_arm_left", "Swing arm L"), ("servo_HL_hip_left", "Hip servo HL"),
           ("battery_L", "%s %s %g Wh" % (S["power"]["pack_name"], S["power"]["cells"], S["power"]["capacity_Wh"])), ("battery_hatch", "Battery hatch, left flank"), ("stern_skeg", "Stern skeg"),
           ("tail_wheel", "Tail wheel"), ("bow_skirt_bumper", "Bow skirt bumper"), ("glide_board", "Glide board"),
           ("boost_18v_and_motor_switch", "18 V boost, floor"), ("belly_contact_board", "Belly contacts"), ("fender_right", "Fender R")]
    pts = []
    for n, t in lab:
        x, y = tv(centre(n))
        pts.append((y, x, t))
    _cl = [q["name"] for q in S["sensors"] if q["name"].startswith("cliff_")]
    _lab = [("cliff_bow_right", "Cliff sensor (%d)" % len(_cl)), ("bumper_left", "Bumper switch (2)")]
    if "cliff_side_right" in _cl:
        _lab.append(("cliff_side_right", "Side cliff sensor"))
    for nm, t in _lab:
        x, y = tv(SN(nm)["position_mm"])
        pts.append((y, x, t))
    left = sorted(p for p in pts if p[1] < tv.ox)
    right = sorted(p for p in pts if p[1] >= tv.ox)
    for grp, xb, anc in ((left, tv((140, 0))[0] - 2, "end"), (right, tv((-140, 0))[0] + 2, "start")):
        ys = spaced([p[0] for p in grp], 128, 236, 7)
        for (y, x, t), yb in zip(grp, ys):
            sh.leader(x, y, xb, yb, t, anchor=anc)
    # cliff sensors and bumpers
    for nm in [q["name"] for q in S["sensors"] if q["name"].startswith("cliff_")]:
        x, y = tv(SN(nm)["position_mm"])
        sh.rect(x - 2, y - 2, 4, 4, "acc"); sh.circle(x, y, 0.6, "dot")
    for nm in ("bumper_left", "bumper_right"):
        x, y = tv(SN(nm)["position_mm"])
        sh.rect(x - 1.5, y - 3, 3, 6, "acc")
    w1, w2 = tv((wc[0], 72, 0)), tv((wc[0], -72, 0))
    sh.cline(w1[0] - 0, w1[1] + 6, w2[0], w2[1] - 6)
    sh.dim(w1, w2, w1[0], V('S["stability"]["track_mm"]', "track {}"), "v", ext=False, text_pos="out2")     # on the axle line, clear of the label leaders
    sh.view_label(tv.ox, 244, "GLIDE PLAN (CORE REMOVED)", None)
    # ---- pose overlay 1:4
    kp = 0.25
    ox, oy = 318, 112
    cl = ("outline", "sharp")
    sh.cad_view("risha_glide_tall_side_left.svg", ox, oy, kp, classes=cl, extra_cls="ghost")
    sh.cad_view("risha_glide_stand_side_left.svg", ox, oy, kp, classes=cl, extra_cls="ghostacc")
    sh.cad_view("risha_glide_sit_side_left.svg", ox, oy, kp, classes=cl)
    sh.line(ox - 42, oy, ox + 42, oy, "thin")
    for i, (t, cls) in enumerate((("sit (black)", "thick"), ("stand (blue)", "acc"), ("tall (grey)", "hair"))):
        yy = 60 + 6 * i
        sh.line(372, yy - 1.2, 382, yy - 1.2, cls)
        sh.text(384, yy, t, MIN_FONT)
    sh.view_label(ox, oy + 9, "SIT, STAND AND TALL OVERLAID", "1:4. Rigid pitch about the tail-wheel axle")
    # ---- tables
    SK = 'P("stern_skeg")["clearance_mm"]'
    rows = [["Seated (float)", V('J("HL_hip_left")["poses_deg"]["seated_float"]'), "0", V('S["stability"]["belly_clearance_sitting_mm"]', "belly {}"), V(SK + '["sitting"]', "{}", 2)],
            ["Stand", V('J("HL_hip_left")["poses_deg"]["stand"]'), V('S["stability"]["stand_pitch_deg"]', "{}", 2), V('S["stability"]["ground_clearance_standing_mm"]["stern"]', "stern {}"), V(SK + '["standing"]', "{}", 2)],
            ["Tall", V('J("HL_hip_left")["poses_deg"]["tall"]'), V('S["stability"]["tall_pitch_deg"]', "{}", 2), V('S["stability"]["rise_at_collar_mm"]["tall"]', "collar +{}"), V(SK + '["tall"]', "{}", 2)]]
    y = sh.table(252, 136, [("Pose", 30, "l"), ("Hip deg", 20, "r"), ("Pitch deg", 22, "r"), ("Clearance / rise mm", 38, "l"), ("Skeg mm", 20, "r")], rows,
                 header=["Pose", "Hip deg", "Pitch deg", "Clearance / rise mm", "Skeg mm"])
    r = 'S["undercarriages"]["glide"]["day_one_rating"]'
    rows = [["Square edge", V(r + '["square_edge_mm"]', "{} mm")], ["Rounded threshold", V(r + '["rounded_threshold_mm"]', "{} mm")],
            ["With run-up", V(r + '["attempt_with_run_up_mm"]', "{} mm")], ["Slope", V(r + '["slope_deg"]', "{} deg")],
            ["Cables", V(r + '["cables"]')], ["Surfaces", V(r + '["surfaces"]')],
            ["Refuses", "; ".join(S["undercarriages"]["glide"]["day_one_rating"]["refuses"])]]
    y = sh.table(252, y + 9, [("Day-one surface rating (estimate)", 46, "l"), ("Value", 108, "l")], rows,
                 header=["Day-one rating (estimate)", "Value"], lead=1.15, pad=0.9)
    y = sh.mtext(252, y + 5, "Ratings are estimates from the step table and unverified motor data; measured at gate G1.", 154)
    sl = S["safety_limits"]["slope"]
    sh.mtext(252, y + 1, "Slope rule (revision B): " + (sl["rule"] if isinstance(sl, dict) and "rule" in sl else str(sl)), 154)
    return [sh]
