"""Sheet 11: charging pad (dock)."""
import math, re
from .draft import Sheet, View, V, S, MIN_FONT, cad_views, _cad_paths

D = 'S["dock"]'


def profile(r):
    """Pad top height z (mm) at radius r, from dock.profile (revision B)."""
    pr = S["dock"]["profile"]
    top, r_flat, rim_r, rim_h = pr["top_z_mm"], pr["flat_top_to_radius_mm"], pr["rim_radius_mm"], pr["rim_height_mm"]
    t = math.tan(math.radians(pr["rim_ramp_deg"]))
    z = top if r <= r_flat else max(rim_h, top - (r - r_flat) * t)
    g = S["dock"]["wheel_groove"]
    g0, g1 = g["radius_mm"] - g["width_mm"] / 2, g["radius_mm"] + g["width_mm"] / 2
    ch = float(re.search(r"(\d+(?:\.\d+)?) mm chamfers", pr["groove"]).group(1))
    if g0 - ch <= r <= g1 + ch:
        # groove floor depth below the top, with chamfers of ch at both edges
        dd = g["depth_mm"]
        if r < g0:
            z -= (r - (g0 - ch)) / ch * min(ch, dd) if dd else 0
        elif r > g1:
            z -= ((g1 + ch) - r) / ch * min(ch, dd) if dd else 0
        else:
            z -= dd
    return z


def contacts():
    """(disc radius, ring inner, ring outer) from dock.contacts.on_pad text."""
    t = S["dock"]["contacts"]["on_pad"]
    d = float(re.search(r"disc (\d+(?:\.\d+)?) mm across", t).group(1))
    a, b = re.search(r"from (\d+(?:\.\d+)?) to (\d+(?:\.\d+)?) mm radius", t).groups()
    return d / 2, float(a), float(b)


def build():
    sh = Sheet("11", "Charging pad (dock)", "1:2, 1:1")
    d = S["dock"]
    R = d["size_mm"]["diameter"] / 2
    k = 0.5
    cx, cy = 96, 96
    # plan
    sh.circle(cx, cy, R * k, "thick")
    sh.circle(cx, cy, d["profile"]["flat_top_to_radius_mm"] * k, "hair")      # start of the rim ramp
    g = d["wheel_groove"]
    for rr in (g["radius_mm"] - g["width_mm"] / 2, g["radius_mm"] + g["width_mm"] / 2):
        sh.circle(cx, cy, rr * k, "thin")
    rd, ri, ro = contacts()
    sh.circle(cx, cy, rd * k, "accf"); sh.circle(cx, cy, ri * k, "acc"); sh.circle(cx, cy, ro * k, "acc")
    r1, r2 = ro * k, ri * k
    sh.path("M%.2f %.2f A%.2f %.2f 0 1 0 %.2f %.2f A%.2f %.2f 0 1 0 %.2f %.2f Z M%.2f %.2f A%.2f %.2f 0 1 0 %.2f %.2f A%.2f %.2f 0 1 0 %.2f %.2f Z"
            % (cx + r1, cy, r1, r1, cx - r1, cy, r1, r1, cx + r1, cy, cx + r2, cy, r2, r2, cx - r2, cy, r2, r2, cx + r2, cy), "accf", ' fill-rule="evenodd"')
    sh.cross(cx, cy, R * k + 3)
    # robot footprints at two headings: contacts of the three wheels on r = 96 around the dock point
    from .partview import PV
    dp = d["dock_point_on_robot_mm"]
    for hd, cls in ((0, "acc"), (130, "hair")):
        g_ = ['<g transform="translate(%.3f %.3f) rotate(%g) translate(%.3f %.3f)">' % (cx, cy, hd, k * dp[0], -k * dp[1])]
        for n in ("glide_tub", "fender_left", "fender_right", "hub_motor_left", "hub_motor_right", "tail_wheel", "stern_skeg", "bow_skirt_bumper"):
            for poly in PV()["parts"][n]["sil"]["top"]:
                g_.append('<polygon class="%s" points="%s"/>' % (cls, " ".join("%.2f,%.2f" % (k * u, -k * v) for u, v in poly[0])))
        for wx, wy in ((60.0, 72), (60.0, -72), (-100.0, 0)):
            g_.append('<circle class="ahk" cx="%.2f" cy="%.2f" r="1.6"/>' % (-k * wx, k * wy))
        g_.append("</g>")
        sh.add("".join(g_))
    sh.dim((cx - R * k, cy), (cx + R * k, cy), cy + R * k + 9, V(D + '["size_mm"]["diameter"]', "Ø{}"))
    a = math.radians(-60)
    p1 = (cx + g["radius_mm"] * k * math.cos(a), cy + g["radius_mm"] * k * math.sin(a))
    sh.leader(p1[0], p1[1], p1[0] + 18, p1[1] - 18, None, val=V(D + '["wheel_groove"]["radius_mm"]', "Wheel groove R{} x %g wide x %g deep" % (g["width_mm"], g["depth_mm"])), anchor="start")
    a = math.radians(-150)
    p2 = (cx + 32 * k * math.cos(a), cy + 32 * k * math.sin(a))
    sh.leader(cx - 8 * k, cy + 6 * k, 40, cy + R * k + 30, "Centre disc Ø%g and ring R%g-R%g, 3 mm proud of the flat top (no boss)" % (2 * rd, ri, ro), anchor="start")
    sh.mtext(26, cy + R * k + 42, "Black dots: wheel contacts. Glide footprint at two headings (blue 0 deg, grey 130 deg); every wheel sits on R96 about the dock point, so any heading docks.", 180)
    sh.view_label(cx, 17, "PLAN, ANY-HEADING GEOMETRY (1:2)", None)
    # section, 1:1, centre to rim
    x0, y0 = 214, 76
    pts = [(x0 + r, y0 - profile(r)) for r in [i * 0.5 for i in range(int(R * 2) + 1)]]
    pts = [(x0, y0)] + pts + [(x0 + R, y0)]
    sh.pline(pts, "cut", close=True)
    # boss contacts
    for r0, r1 in ((0, rd), (ri, ro)):
        sh.rect(x0 + r0, y0 - profile(0) - 3, r1 - r0, 3, "accf")
    sh.cline(x0, y0 + 6, x0, y0 - 22)
    sh.line(x0 - 4, y0, x0 + R + 6, y0, "thin")
    sh.dim((x0 + 60, y0), (x0 + 60, y0 - profile(60)), x0 + 66, V(D + '["size_mm"]["height_at_centre"]'), "v", text_pos="out1")
    sh.dim((x0 + R, y0), (x0 + R, y0 - profile(R)), x0 + R + 6, V(D + '["size_mm"]["rim_height"]'), "v", text_pos="out1")
    sh.dim((x0, y0 + 10), (x0 + g["radius_mm"], y0 + 10), y0 + 12, V(D + '["wheel_groove"]["radius_mm"]', "R{}"), ext=False)
    sh.dim((x0, y0 + 20), (x0 + R, y0 + 20), y0 + 22, V(D + '["size_mm"]["diameter"] / 2', "R{}"), ext=False)
    sh.text(x0 + R - 22, y0 - 14, None, MIN_FONT, cls="td", val=V(D + '["profile"]["rim_ramp_deg"]', "rim ramp {} deg"))
    rf = d["profile"]["flat_top_to_radius_mm"]
    sh.dim((x0, y0 - profile(0) - 3), (x0 + rf, y0 - profile(rf)), y0 - 20, V(D + '["profile"]["flat_top_to_radius_mm"]', "flat top to R{}"))
    sh.view_label(x0 + R / 2, 40, "HALF SECTION, CENTRE TO RIM", "1:1. Contacts (blue) 3 mm proud of the flat top")
    # notes table
    rows = [["Contacts on the pad", d["contacts"]["on_pad"]], ["Contacts on the robot", d["contacts"]["on_robot"]],
            ["Position tolerance", V(D + '["contacts"]["position_tolerance_mm"]', "{} mm, heading any")],
            ["Safety interlocks", d["safety"]], ["Supply", d["supply"]], ["Behaviour", d["behaviour"]],
            ["Wheel contact radius", V(D + '["wheel_contact_radius_mm"]["drive"]', "drive {} mm, tail %g mm" % d["wheel_contact_radius_mm"]["tail"])],
            ["Mass", V(D + '["mass_g"]', "{} g")], ["Groove", d["wheel_groove"]["purpose"]], ["Wade", d["wade"]], ["Fallback", d["fallback"]]]
    sh.table(214, 112, [("Item", 40, "l"), ("Spec", 154, "l")], rows, header=["Item", "Spec (dock)"], lead=1.1, pad=0.8)
    pr = d["profile"]
    yy = sh.mtext(24, 230, "Section profile from the spec (dock.profile, revision B): flat top at z %g to R%g, %g deg ramp to the %g mm rim at R%g; groove %s; %s."
                  % (pr["top_z_mm"], pr["flat_top_to_radius_mm"], pr["rim_ramp_deg"], pr["rim_height_mm"], pr["rim_radius_mm"], pr["groove"], pr["boss"]), 190)
    sh.mtext(24, yy + 1, "The contacts row in the table still says 'raised 3 mm on a boss'. Drawn as dock.profile says: the disc and ring stand 3 mm proud of the flat top, with no boss (SPEC_ISSUES.md, revision B).", 190)
    return [sh]
