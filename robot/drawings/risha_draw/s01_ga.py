"""Sheet 01: general arrangement."""
from .draft import Sheet, View, V, S, J, P, fnum, MIN_FONT, cad_views, CADP


def com_marker(sh, x, y, r=2.6):
    sh.circle(x, y, r, "thick")
    sh.path("M%.2f %.2f L%.2f %.2f A%.2f %.2f 0 0 1 %.2f %.2f Z" % (x, y, x + r, y, r, r, x, y + r), "ahk")
    sh.path("M%.2f %.2f L%.2f %.2f A%.2f %.2f 0 0 1 %.2f %.2f Z" % (x, y, x - r, y, r, r, x, y - r), "ahk")


def build():
    sh = Sheet("01", "General arrangement, Risha on Glide", "1:2.5, 1:5")
    k = 0.4
    gy = 232.0                                  # ground line of the main views
    fv = View("front", 64, gy, k)
    sv = View("side_left", 178, gy, k)
    tv = View("top", 178, 60, k)
    sh.cad_view("risha_glide_sit_front.svg", fv.ox, fv.oy, k)
    sh.cad_view("risha_glide_sit_side_left.svg", sv.ox, sv.oy, k)
    sh.cad_view("risha_glide_sit_top.svg", tv.ox, tv.oy, k)
    env = S["envelope_mm"]
    Hh, Ww, Dd = env["height"], env["width"], env["depth"]
    # geometry check: spec envelope against the drawn extent of the CAD views
    cv = cad_views()
    ext = cv["risha_glide_sit_side_left.svg"]["drawn_extent_page_mm"]
    sh.geom = [("height vs side view extent", Hh, ext["max"][1]), ("depth vs side view extent", Dd, ext["max"][0] - ext["min"][0]),
               ("width vs front view extent", Ww, cv["risha_glide_sit_front.svg"]["drawn_extent_page_mm"]["max"][0] * 2)]
    # ground lines and centre lines
    for v_, a, b in ((fv, -100, 100), (sv, -145, 145)):
        p, q = v_((0, a, 0)) if v_ is fv else v_((-a, 0, 0)), v_((0, b, 0)) if v_ is fv else v_((-b, 0, 0))
        sh.line(p[0], p[1], q[0], q[1], "thin")
    sh.cline(fv.ox, gy + 4, fv.ox, gy - 123)
    sh.cline(tv((150, 0))[0], tv.oy, tv((-145, 0))[0], tv.oy)
    # ---- front view dims
    xl, xr = fv((0, -Ww / 2, 0)), fv((0, Ww / 2, 0))
    top = fv((0, 0, Hh))
    sh.dim(fv((0, -88, 0)), fv((0, 88, 0)), gy + 18, V('S["envelope_mm"]["width"]'))
    sh.dim(fv((0, 88, 0)), fv((0, 0, Hh)), xr[0] + 8, V('S["envelope_mm"]["height"]'), "v")
    sh.dim(fv((0, 88, 0)), fv((0, 0, S["envelope_mm"]["notes"]["height_sitting_crest_flat"])), xr[0] + 16,
           V('S["envelope_mm"]["notes"]["height_sitting_crest_flat"]', "{} crest flat"), "v")
    w1, w2 = fv((0, -72, 0)), fv((0, 72, 0))
    sh.dim(w1, w2, gy + 9, V('S["stability"]["track_mm"]', "{} track"))
    sh.cline(w1[0], gy + 2, w1[0], fv((0, -72, 72))[1] - 3)
    sh.cline(w2[0], gy + 2, w2[0], fv((0, 72, 72))[1] - 3)
    # ---- side view dims
    sh.dim(sv((132, 0, 0)), sv((-130, 0, 0)), gy + 18, V('S["envelope_mm"]["depth"]'))
    wc = sv((J("DL_wheel_left")["origin_mm"][0], 0, J("DL_wheel_left")["origin_mm"][2]))
    tc = sv((J("TW_tail_wheel")["origin_mm"][0], 0, J("TW_tail_wheel")["origin_mm"][2]))
    sh.cross(*wc, r=5); sh.cross(*tc, r=4)
    sh.dim((wc[0], gy), (tc[0], gy), gy + 9,
           V('J("DL_wheel_left")["origin_mm"][0] - J("TW_tail_wheel")["origin_mm"][0]', "{} wheel to tail wheel, sitting"))
    # belly clearance (sitting)
    bx = sv((-50, 0, 0))[0]
    sh.dim((bx, gy), (bx, sv((0, 0, S["stability"]["belly_clearance_sitting_mm"]))[1]), bx, V('S["stability"]["belly_clearance_sitting_mm"]', "{} belly"), "v", text_pos="right", ext=False)
    # keel plane
    kz = S["frame"]["keel_plane_z_mm"]
    kp = sv((150, 0, kz)); kq = sv((-150, 0, kz))
    kx = sv((-136, 0, 0))[0]
    sh.line(sv((-60, 0, 0))[0], kp[1], kx + 2, kp[1], "ctr")
    sh.dim((kx, gy), (kx, kp[1]), kx, V('S["frame"]["keel_plane_z_mm"]', "{} keel"), "v", text_pos="right", ext=False)
    # CoM
    c = S["centre_of_mass_mm"]["sitting"]
    for v_ in (sv, fv, tv):
        com_marker(sh, *v_(c))
    p = sv(c)
    sh.leader(p[0] - 1, p[1] - 1, p[0] - 14, p[1] - 22, "CoM")
    # top view: head width across eyes
    # review fix M10: both head widths are the CAD features (eye domes; shell across the eye turrets), each checked against the
    # model. The spec says about 114 across the eye bezels; the turrets measure wider (proposal P10, check.py warns)
    ew = 'CADP("eye_dome_left")["bbox_mm"]["max"][1] - CADP("eye_dome_right")["bbox_mm"]["min"][1]'
    hw = 'CADP("head_shell_upper")["bbox_mm"]["size"][1]'
    eyl, hyl = CADP("eye_dome_left")["bbox_mm"]["max"][1], CADP("head_shell_upper")["bbox_mm"]["max"][1]
    sh.dim(tv((58, eyl, 0)), tv((58, -eyl, 0)), tv((150, 0, 0))[0] - 6, V(ew, "{} eyes", cad=ew), "v")
    sh.dim(tv((44, hyl, 0)), tv((44, -hyl, 0)), tv((150, 0, 0))[0] - 14, V(hw, "{} turrets", cad=hw), "v")
    sh.dim(tv((-130, 88, 0)), tv((-130, -88, 0)), tv((-145, 0, 0))[0] + 6, V('S["envelope_mm"]["width"]'), "v")
    # view labels
    sh.view_label(fv.ox, gy + 27, "FRONT VIEW", "1:2.5")
    sh.view_label(sv.ox, gy + 33, "SIDE VIEW FROM LEFT", "1:2.5")
    sh.view_label(tv.ox - 60, tv.oy + 42, "TOP VIEW", "1:2.5")
    # ---- iso, 1:5
    ki = 0.2
    sh.cad_view("risha_glide_sit_iso.svg", 64, 80, ki)
    sh.view_label(64, 100, "ISOMETRIC, SITTING", "1:5")
    # ---- stand and tall, 1:5
    hip = J("HL_hip_left")["poses_deg"]
    st = S["envelope_mm"]["notes"]
    for i, (pose, fn, hv, rise) in enumerate((("STANDING", "risha_glide_stand_side_left.svg", 'S["envelope_mm"]["notes"]["height_standing_crest_up"]', 'S["stability"]["rise_at_collar_mm"]["stand"]'),
                                              ("TALL", "risha_glide_tall_side_left.svg", 'S["envelope_mm"]["notes"]["height_tall_pose_crest_up"]', 'S["stability"]["rise_at_collar_mm"]["tall"]'))):
        ox, oy = 300 + i * 72, 82
        sh.cad_view(fn, ox, oy, ki)
        sh.line(ox - 32, oy, ox + 33, oy, "thin")
        val = V(hv)
        ytop = oy - ki * val.v
        sh.dim((ox + 26, oy), (ox + 26, ytop), ox + 30, val, "v")
        sh.line(ox - 5, ytop, ox + 30, ytop, "dimx")
        sh.view_label(ox, oy + 18, pose, "1:5")
        sh.text(ox, oy + 28, None, MIN_FONT, "middle", val=V(rise, "collar +{}"))
        sh.text(ox, oy + 33, None, MIN_FONT, "middle", val=V('J("HL_hip_left")["poses_deg"]["%s"]' % ("stand" if i == 0 else "tall"), "hip {} deg"))
        sh.text(ox, oy + 38, None, MIN_FONT, "middle", val=V('S["stability"]["%s"]' % ("stand_pitch_deg" if i == 0 else "tall_pitch_deg"), "pitch {} deg", 2))
    # stand wheelbase
    ox = 300
    wx_st = S["stability"]["wheel_contact_x_mm"]
    wx_st = wx_st.get("standing", 60.0) if isinstance(wx_st, dict) else 60.0
    tw_x = J("TW_tail_wheel")["origin_mm"][0]
    sh.dim((ox - 0.2 * wx_st, 82), (ox - 0.2 * tw_x, 82), 82 + 8, V('S["stability"]["wheelbase_mm"]', "{} wheelbase, standing"))
    # ---- tables (right column)
    x0, y0 = 252, 136
    mr = S["mass_rollup_g"]
    rows = [["Core (head, neck, torso)", V('S["mass_rollup_g"]["core"]')], ["Glide undercarriage", V('S["mass_rollup_g"]["glide"]')],
            ["Parts roll-up", V('S["mass_rollup_g"]["rollup"]')], ["Design mass (+6% contingency)", V('S["mass_rollup_g"]["design_mass"]')],
            ["Hard cap", V('S["mass_rollup_g"]["hard_cap"]')],
            ["CoM sitting x, y, z (mm)", V('S["centre_of_mass_mm"]["sitting"]')], ["CoM standing x, y, z (mm)", V('S["centre_of_mass_mm"]["standing"]')]]
    y = sh.table(x0, y0, [("Mass, estimate", 48, "l"), ("g", 30, "r")], rows, header=["Mass, estimate", "g"])
    rows = [["Belly, sitting", V('S["stability"]["belly_clearance_sitting_mm"]')],
            ["Stern, standing", V('S["stability"]["ground_clearance_standing_mm"]["stern"]')],
            ["Amidships, standing", V('S["stability"]["ground_clearance_standing_mm"]["mid"]')],
            ["Under front pads, standing", V('S["stability"]["ground_clearance_standing_mm"]["under_front_pads"]')]]
    sh.table(x0 + 80, y0, [("Ground clearance", 58, "l"), ("mm", 18, "r")], rows, header=["Ground clearance", "mm"])
    y = max(y, y0 + 30) + 5
    n1z, n2z = (J(n)["zero"].split("neutral S-pose is ")[1].strip() for n in ("N1_neck_base_pitch", "N2_neck_elbow_pitch"))
    cv_st = cv["risha_glide_stand_side_left.svg"]["drawn_extent_page_mm"]["max"][1]
    cv_tl = cv["risha_glide_tall_side_left.svg"]["drawn_extent_page_mm"]["max"][1]
    notes = [
        "1. Reference pose: sitting on the two front pads and the tail wheel, neck in the neutral S-pose (N1 %s, N2 %s), crest up (%g deg)." % (n1z, n2z, J("C1_crest_privacy_lever")["detents_deg"]["up"]),
        "2. Centre of mass (marker) is an estimate from the parts table, to be weighed in week 5.",
        "3. Heights are spec values, measured in the CAD with the whole body turned about the tail-wheel axle. The CAD views here measure %.1f standing and %.1f tall (check.py compares them)." % (cv_st, cv_tl),
        "4. " + S["stability"]["ground_clearance_standing_note"].split(". The skeg")[0] + ".",
        "5. Line views from cad/out/views (hidden lines removed, internal parts not drawn).",
    ]
    for n in notes:
        y = sh.mtext(x0, y + 1, n, 156) + 0.5
    return [sh]
