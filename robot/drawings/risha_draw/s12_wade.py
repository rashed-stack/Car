"""Sheet 12: Wade leg kit (specified, not built)."""
from .draft import Sheet, View, V, S, WJ, WP, MIN_FONT

W = 'S["undercarriages"]["wade"]'


def build():
    sh = Sheet("12", "Wade leg kit, specified, not built", "1:2.5")
    w = S["undercarriages"]["wade"]
    k = 0.4
    gy = 222
    sv = View("side_left", 106, gy, k)
    fv = View("front", 190, gy, k)
    sh.cad_view("risha_wade_ready_side_left.svg", sv.ox, sv.oy, k, extra_cls="ghost")
    for v_, lo, hi in ((sv, (150, 0, 0), (-150, 0, 0)), (fv, (0, -110, 0), (0, 110, 0))):
        a, b = v_(lo), v_(hi)
        sh.line(a[0], a[1], b[0], b[1], "thin")
    # boxes for the left leg (side view) and both legs (front view)
    for p in w["parts"]:
        c, b = p["position_mm"], p["bbox_mm"]
        for v_ in (sv, fv):
            if v_ is sv and c[1] < 0:
                continue
            lo = v_([c[0] - b[0] / 2, c[1] - b[1] / 2, c[2] - b[2] / 2])
            hi = v_([c[0] + b[0] / 2, c[1] + b[1] / 2, c[2] + b[2] / 2])
            cls = "boxg" if "servo" in p["name"] else "box"
            sh.rect(min(lo[0], hi[0]), min(lo[1], hi[1]), abs(hi[0] - lo[0]), abs(hi[1] - lo[1]), cls, ' style="fill-opacity:.55"')
    # stick: hip -> knee -> ankle
    rs = w["ready_stance_mm"]
    hip, knee, ank = (0, 38, rs["hip_axis_z"]), (rs["knee"][0], 38, rs["knee"][1]), (rs["ankle"][0], 38, rs["ankle"][1])
    for v_ in (sv, fv):
        pts = [v_(hip), v_(knee), v_(ank)]
        sh.pline(pts, "wirea")
        for p in pts:
            sh.circle(p[0], p[1], 1.5, "bal")
    pts = [fv((0, -38, rs["hip_axis_z"])), fv((32, -38, rs["knee"][1])), fv((0, -38, rs["ankle"][1]))]
    sh.pline(pts, "wirea")
    for p in pts:
        sh.circle(p[0], p[1], 1.5, "bal")
    # dims (side)
    ph, pk, pa = sv(hip), sv(knee), sv(ank)
    sh.dim_aligned(ph, pk, 6, V(W + '["links_mm"]["thigh"]', "thigh {}"))
    sh.dim_aligned(pk, pa, 6, V(W + '["links_mm"]["shank"]', "shank {}"))
    xl = sv((140, 0, 0))[0] - 6
    sh.dim((xl + 6, gy), (xl + 6, sv((0, 0, w["envelope_with_duck_mm"]["height_ready_stance"]))[1]), xl - 12, V(W + '["envelope_with_duck_mm"]["height_ready_stance"]', "{} ready stance"), "v")
    sh.dim((xl + 12, gy), (xl + 12, sv((0, 0, rs["keel_plane_z"]))[1]), xl - 6, V(W + '["ready_stance_mm"]["keel_plane_z"]', "keel {}"), "v", text_pos="out1")
    sh.dim((xl + 16, gy), (xl + 16, sv((0, 0, rs["hip_axis_z"]))[1]), xl, V(W + '["ready_stance_mm"]["hip_axis_z"]', "hip {}"), "v", text_pos="out1")
    sh.dim(sv((56, 0, 0)), sv((-36, 0, 0)), gy + 8, V(W + '["links_mm"]["foot_length"]', "foot {}"))
    sh.dim((pa[0] + 14, gy), (pa[0] + 14, pa[1]), pa[0] + 14, V(W + '["links_mm"]["ankle_axis_above_sole"]'), "v", text_pos="right", ext=False)
    # dims (front)
    a, b = fv((0, -38, rs["hip_axis_z"])), fv((0, 38, rs["hip_axis_z"]))
    sh.dim(a, b, a[1] - 22, V(W + '["links_mm"]["hip_spacing"]', "hip spacing {}"))
    sh.dim(fv((0, -75, 0)), fv((0, 75, 0)), gy + 8, V(W + '["envelope_with_duck_mm"]["width"]', "width {}"))
    sh.view_label(sv.ox, gy + 18, "SIDE, LEFT LEG, READY STANCE", "1:2.5. Boxes: spec envelopes; grey: servos")
    sh.view_label(fv.ox, gy + 18, "FRONT", "1:2.5")
    # status
    # joint table
    rows = []
    for j in w["joints"]:
        if not j["name"].endswith("left"):
            continue
        q = 'WJ("%s")' % j["name"]
        rows.append([j["name"].replace("_left", " (x2)"), V(q + '["axis"]'), V('RG(%s["range_deg"])' % q), j["actuator"],
                     V(q + '["required_peak_torque_Nm"]', "{}", 2), V(q + '["required_continuous_torque_Nm"]', "{}", 2)])
    y = sh.table(226, 16, [("Joint", 34, "l"), ("Axis", 20, "l"), ("Range deg", 26, "l"), ("Actuator", 50, "l"), ("Peak", 25, "r"), ("Cont.", 25, "r")], rows,
                 header=["Joint", "Axis", "Range deg", "Actuator", "Peak N-m", "Cont. N-m"], lead=1.1, pad=0.8)
    tc = w["torque_checks"]
    rows = []
    for nm, key in (("Knee", "knee"), ("Hip roll", "hip_roll"), ("Hip pitch", "hip_pitch"), ("Ankle", "ankle")):
        rows.append([nm] + [V(W + '["torque_checks"]["%s"]["margin_after_cap"]["%s"]' % (key, vv), "{}", 2) for vv in ("12V", "10.8V", "10.2V")])
    y = sh.table(226, y + 8, [("Margin after the 80% cap", 66, "l"), ("12 V", 38, "r"), ("10.8 V", 38, "r"), ("10.2 V", 38, "r")], rows,
                 header=["Margin after 80% cap", "12 V", "10.8 V", "10.2 V"])
    m = w["mass_g"]
    rows = [["Kit mass", V(W + '["mass_g"]["kit"]', "{} g")], ["Duck core", V(W + '["mass_g"]["duck_core"]', "{} g")],
            ["Design mass with duck", V(W + '["mass_g"]["design_mass_with_duck"]', "{} g")], ["Hard cap with duck", V(W + '["mass_g"]["hard_cap_with_duck"]', "{} g")],
            ["Height, ready stance, crest flat", V(W + '["envelope_with_duck_mm"]["height_ready_stance_crest_flat"]', "{} mm")],
            ["Height, walking carriage (rev. A figure *)", V(W + '["envelope_with_duck_mm"]["height_walking_carriage"]', "{} mm")],
            ["Centre of mass height (estimate)", V(W + '["centre_of_mass_height_mm_estimate"]', "{} mm")],
            ["Pack", V(W + '["power"]["capacity_Wh"]', "S pack {} Wh, 3S1P 18650")],
            ["Speed limit forward", V(W + '["limits"]["speed_m_s"]["forward"]', "{} m/s", 2)]]
    y = sh.table(226, y + 8, [("Envelope and mass", 76, "l"), ("Value", 104, "l")], rows, header=["Envelope and mass", "Value"])
    y = sh.mtext(226, y + 4, "* Revision A figure, unconfirmed: the spec does not say what neck pose 'walking carriage' means, so the rebuilt CAD could not measure it (cad/SPEC_ISSUES.md B2; drawings SPEC_ISSUES.md).", 180)
    y = sh.mtext(226, y + 1, "Method: " + tc["method"] + ". STS3250 figures are unverified. Leg boxes from spec.json; hip cross brackets, battery bay, harness and boots are not drawn.", 180)
    sh.rect(226, y + 1, 180, 12, "thick")
    sh.text(316, y + 9.2, "STATUS: SPECIFIED, NOT BUILT", 5.0, "middle", bold=True)
    sh.mtext(226, y + 19, w["status"], 180)
    return [sh]
