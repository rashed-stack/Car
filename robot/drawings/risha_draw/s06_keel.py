"""Sheet 06: keel interface."""
from .draft import Sheet, View, V, S, MIN_FONT, tw
from .partview import draw_parts

K = 'S["keel_interface"]'


def build():
    sh = Sheet("06", "Keel interface", "1:1, 4:1")
    ki = S["keel_interface"]
    m = ki["mechanical"]
    k = 1.0
    tv = View("top", 92, 72, k)              # plan from above, x forward to the left
    draw_parts(sh, tv, ["keel_plate_core"])
    sh.cline(tv((60, 0))[0], tv.oy, tv((-60, 0))[0], tv.oy)
    sh.cline(tv.ox, tv((0, 40))[1], tv.ox, tv((0, -40))[1])
    # bolt pattern (spec) drawn over the CAD outline
    pos = m["bolt_pattern_mm"]["positions"]
    for i, (x, y) in enumerate(pos):
        p = tv((x, y))
        sh.circle(p[0], p[1], 2.25, "acc")
        sh.cross(p[0], p[1], 4)
    # dowels
    pr, ps = tv((30, 0)), tv((-30, 0))
    sh.circle(pr[0], pr[1], 2.0, "acc")
    sh.path("M%.2f %.2f h3 a2 2 0 0 1 0 4 h-3 a2 2 0 0 1 0 -4 Z" % (ps[0] - 1.5, ps[1] - 2), "acc")
    # connector window 24 x 12 at (0, +26)
    c = tv((0, 26))
    sh.rect(c[0] - 12, c[1] - 6, 24, 12, "acc")
    # dims: plate size
    a, b = tv((48, 32)), tv((-48, 32))
    sh.dim(tv((48, -32)), tv((-48, -32)), tv((0, -32))[1] - 14, V('P("keel_plate_core")["bbox_mm"][0]'))
    sh.dim(tv((-48, 32)), tv((-48, -32)), tv((-48, 0))[0] + 16, V('P("keel_plate_core")["bbox_mm"][1]'), "v")
    # bolt pattern
    sh.dim(tv((40, -25)), tv((-40, -25)), tv((0, -32))[1] - 7, V(K + '["mechanical"]["bolt_pattern_mm"]["x"]'))
    sh.dim(tv((-40, 25)), tv((-40, -25)), tv((-48, 0))[0] + 8, V(K + '["mechanical"]["bolt_pattern_mm"]["y"]'), "v")
    # dowels from centre
    dw = 'float(S["keel_interface"]["mechanical"]["dowels"].split("x = +")[1].split(" ")[0])'
    dws = 'abs(float(S["keel_interface"]["mechanical"]["dowels"].split("x = ")[2].split(" ")[0]))'
    sh.dim(tv((30, 0)), tv((0, 0)), tv((0, 32))[1] + 10, V(dw))
    sh.dim(tv((0, 0)), tv((-30, 0)), tv((0, 32))[1] + 10, V(dws))
    sh.dim(tv((0, 26)), tv((0, 0)), tv((48, 0))[0] - 8, V(K + '["mechanical"]["connector_window"].split("y = +")[1]'), "v")
    # leaders
    p = tv(pos[0])
    sh.leader(p[0] + 1.6, p[1] - 1.6, p[0] + 12, tv((0, 32))[1] + 22, "4x M4 tapped (core plate); 4.5 clearance (undercarriage plate)", width=None)
    sh.leader(pr[0], pr[1] + 2, 26, tv((0, -32))[1] - 22, "Ø4 dowel, round hole x = +30", anchor="start")
    sh.leader(ps[0], ps[1] + 2, ps[0] + 6, tv((0, -32))[1] - 22, "Ø4 dowel, slot x = -30", anchor="start")
    sh.leader(c[0] + 12, c[1] + 3, c[0] + 40, c[1] + 13, None, val=V(K + '["mechanical"]["connector_window"]', "window {}"))
    sh.view_label(tv.ox, 136, "KEEL PLATE, CORE, FROM ABOVE", "1:1. Outline, lightening windows and M3 holes from the CAD (design choices)")
    # ---- edge view (side from left), 1:1, offset below
    ev = View("side_left", 92, 219, 1.0)
    for name, z0, t in (("keel_plate_core", 44, 4), ("keel_plate_glide", 41, 3)):
        p0, p1 = ev((48, 0, z0 + t)), ev((-48, 0, z0))
        sh.rect(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1], "cut")
    zp = ki["plane_z_mm"]["glide_sitting"]
    l0, l1 = ev((62, 0, zp)), ev((-62, 0, zp))
    sh.line(l0[0], l0[1], l1[0], l1[1], "ctr")
    sh.text(l0[0], l0[1] + 4.8, "keel plane", MIN_FONT)
    for x in (40, -40):
        a, b = ev((x, 0, 41)), ev((x, 0, 51))
        sh.rect(a[0] - 2, b[1], 4, a[1] - b[1], "boxg")
        h0 = ev((x, 0, 38.5))
        sh.rect(h0[0] - 3.5, h0[1] - 0, 7, 2.5, "box")      # screw head, from below
    for x in (30, -30):
        a, b = ev((x, 0, 40)), ev((x, 0, 50))
        sh.rect(a[0] - 2, b[1], 4, a[1] - b[1], "box")
    xr = ev((-48, 0, 0))[0]
    sh.dim(ev((-48, 0, 48)), ev((-48, 0, 44)), xr + 10, V('S["keel_interface"]["mechanical"]["core_plate"].split(", ")[1].split(" x ")[2].split(" ")[0]'), "v", text_pos="out1")
    sh.dim(ev((-48, 0, 44)), ev((-48, 0, 41)), xr + 18, V('S["keel_interface"]["mechanical"]["undercarriage_plate"].split(", ")[1].split(" x ")[2].split(" ")[0]'), "v", text_pos="out2")
    sh.leader(ev((-40, 0, 39))[0] + 3, ev((-40, 0, 39))[1] + 1, ev((-40, 0, 39))[0] + 30, ev((-40, 0, 39))[1] + 6, None,
              val=V(K + '["mechanical"]["screws"]'), anchor="start")
    sh.view_label(ev.ox, 192, "EDGE VIEW, CORE PLATE ON GLIDE PLATE", "1:1. Screws from below through the undercarriage plate")
    # ---- connector face, 4:1, two rows of seven (pitch 3.0 mm, Micro-Fit 3.0 class)
    kx, x0, y0 = 4.0, 52, 226
    sh.rect(x0 - 2, y0 - 2, 6 * 3 * kx + 12, 3 * kx + 12, "thick")
    for i in range(14):
        row, col = divmod(i, 7)
        cx, cy = x0 + 4 + col * 3 * kx, y0 + 4 + row * 3 * kx
        sh.rect(cx - 4, cy - 4, 8, 8, "thin")
        sh.text(cx, cy + 1.3, str(i + 1), MIN_FONT, "middle", box=False)
    sh.text(x0, y0 - 5, "Connector mating face (pin numbering assumed: row 1 = pins 1-7)", MIN_FONT)
    sh.view_label(x0 + 42, y0 + 34, "KEEL CONNECTOR, 4:1", None)
    # ---- pin table
    rows = []
    for i, p in enumerate(ki["pins"]):
        q = K + '["pins"][%d]' % i
        rows.append([V(q + '["pin"]'), p["name"], p["dir"], p["detail"] or "-"])
    y = sh.table(196, 16, [("Pin", 10, "c"), ("Name", 30, "l"), ("Direction", 44, "l"), ("Detail", 128, "l")], rows,
                 header=["Pin", "Name", "Direction", "Detail"], lead=1.12, pad=0.8)
    y = sh.mtext(196, y + 5, "Connector: " + ki["connector"], 212) + 2
    idc = ki["identity_chip"]
    sh.text(196, y + 1, "Identity chip", 4.0, bold=True)
    y = sh.mtext(196, y + 6, idc["part"] + ". Contents: " + "; ".join(idc["contents"]) + ".", 212)
    y = sh.mtext(196, y + 0.5, "Rule: " + idc["rule"], 212) + 2
    sh.text(196, y + 1, "Power rule", 4.0, bold=True)
    y = sh.mtext(196, y + 6, ki["power_rule"], 212)
    sh.text(196, y + 1, None, MIN_FONT, val=V(K + '["plane_z_mm"]["wade_ready_stance"]', "Keel plane: z = 44 on Glide sitting; z = {} on Wade, ready stance."))
    sh.layout_end = y
    return [sh]
