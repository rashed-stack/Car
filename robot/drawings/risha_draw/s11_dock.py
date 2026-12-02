"""Sheet 11: charging pad (dock)."""
import math
from .draft import Sheet, View, V, S, MIN_FONT, cad_views, _cad_paths

D = 'S["dock"]'


def profile(r):
    d = S["dock"]["size_mm"]
    R = d["diameter"] / 2
    run = (d["height_at_centre"] - d["rim_height"]) / math.tan(math.radians(d["rim_ramp_deg"]))
    z = d["height_at_centre"] if r <= R - run else d["height_at_centre"] - (r - (R - run)) * math.tan(math.radians(d["rim_ramp_deg"]))
    g = S["dock"]["wheel_groove"]
    if abs(r - g["radius_mm"]) <= g["width_mm"] / 2:
        z -= g["depth_mm"]
    return z


def build():
    sh = Sheet("11", "Charging pad (dock)", "1:2, 1:1")
    d = S["dock"]
    R = d["size_mm"]["diameter"] / 2
    k = 0.5
    cx, cy = 96, 96
    # plan
    sh.circle(cx, cy, R * k, "thick")
    g = d["wheel_groove"]
    for rr in (g["radius_mm"] - g["width_mm"] / 2, g["radius_mm"] + g["width_mm"] / 2):
        sh.circle(cx, cy, rr * k, "thin")
    sh.circle(cx, cy, 12 * k, "accf"); sh.circle(cx, cy, 20 * k, "acc"); sh.circle(cx, cy, 44 * k, "acc")
    r1, r2 = 44 * k, 20 * k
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
    sh.leader(cx - 8 * k, cy + 6 * k, 40, cy + R * k + 30, "Centre disc Ø24 and ring R20-R44, raised 3 on a boss", anchor="start")
    sh.mtext(26, cy + R * k + 42, "Black dots: wheel contacts. Glide footprint at two headings (blue 0 deg, grey 130 deg); every wheel sits on R96 about the dock point, so any heading docks.", 180)
    sh.view_label(cx, 17, "PLAN, ANY-HEADING GEOMETRY (1:2)", None)
    # section, 1:1, centre to rim
    x0, y0 = 214, 76
    pts = [(x0 + r, y0 - profile(r)) for r in [i * 0.5 for i in range(int(R * 2) + 1)]]
    pts = [(x0, y0)] + pts + [(x0 + R, y0)]
    sh.pline(pts, "cut", close=True)
    # boss contacts
    for r0, r1 in ((0, 12), (20, 44)):
        sh.rect(x0 + r0, y0 - profile(0) - 3, r1 - r0, 3, "accf")
    sh.cline(x0, y0 + 6, x0, y0 - 22)
    sh.line(x0 - 4, y0, x0 + R + 6, y0, "thin")
    sh.dim((x0 + 60, y0), (x0 + 60, y0 - profile(60)), x0 + 66, V(D + '["size_mm"]["height_at_centre"]'), "v", text_pos="out1")
    sh.dim((x0 + R, y0), (x0 + R, y0 - profile(R)), x0 + R + 6, V(D + '["size_mm"]["rim_height"]'), "v", text_pos="out1")
    sh.dim((x0, y0 + 10), (x0 + g["radius_mm"], y0 + 10), y0 + 12, V(D + '["wheel_groove"]["radius_mm"]', "R{}"), ext=False)
    sh.dim((x0, y0 + 20), (x0 + R, y0 + 20), y0 + 22, V(D + '["size_mm"]["diameter"] / 2', "R{}"), ext=False)
    sh.text(x0 + R - 26, y0 - 14, None, MIN_FONT, cls="td", val=V(D + '["size_mm"]["rim_ramp_deg"]', "rim ramp {} deg"))
    sh.view_label(x0 + R / 2, 46, "HALF SECTION, CENTRE TO RIM", "1:1. Contacts shown raised 3 mm on the boss (blue)")
    # notes table
    rows = [["Contacts on the pad", d["contacts"]["on_pad"]], ["Contacts on the robot", d["contacts"]["on_robot"]],
            ["Position tolerance", V(D + '["contacts"]["position_tolerance_mm"]', "{} mm, heading any")],
            ["Safety interlocks", d["safety"]], ["Supply", d["supply"]], ["Behaviour", d["behaviour"]],
            ["Wheel contact radius", V(D + '["wheel_contact_radius_mm"]["drive"]', "drive {} mm, tail %g mm" % d["wheel_contact_radius_mm"]["tail"])],
            ["Mass", V(D + '["mass_g"]', "{} g")], ["Groove", d["wheel_groove"]["purpose"]], ["Wade", d["wade"]], ["Fallback", d["fallback"]]]
    sh.table(214, 112, [("Item", 40, "l"), ("Spec", 154, "l")], rows, header=["Item", "Spec (dock)"], lead=1.1, pad=0.8)
    sh.mtext(24, 238, "Section profile is an interpretation of the spec numbers: flat top at the centre height, a 12 deg ramp down to the rim height, the groove cut into it.", 190)
    return [sh]
