"""Sheet 06: keel interface."""
from .draft import Sheet, View, V, S, MIN_FONT, tw, ev as spec_ev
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
    num = m["numbers"]
    # dowels: the round hole and the slot are drawn as cut in the CAD plate (review fix M5), not from the spec numbers
    fh = 'CADF("keel_plate_core", "dowel hole x %+g")' % num["dowel_x_mm"][0]
    fs = 'CADF("keel_plate_core", "dowel slot x %+g")' % num["dowel_x_mm"][1]
    oh, os_ = spec_ev(fh)["cad_opening"], spec_ev(fs)["cad_opening"]
    pr, ps = tv(tuple(oh["centre_xy"])), tv(tuple(os_["centre_xy"]))
    sh.circle(pr[0], pr[1], oh["size_xy"][0] / 2 * k, "acc")
    sl_, sw_ = os_["size_xy"][0] * k, os_["size_xy"][1] * k
    sh.path("M%.2f %.2f h%.2f a%.2f %.2f 0 0 1 0 %.2f h%.2f a%.2f %.2f 0 0 1 0 %.2f Z"
            % (ps[0] - (sl_ - sw_) / 2, ps[1] - sw_ / 2, sl_ - sw_, sw_ / 2, sw_ / 2, sw_, -(sl_ - sw_), sw_ / 2, sw_ / 2, -sw_), "acc")
    # connector window and pin positions (revision B numbers)
    cw_, ch_, cxw, cyw = num["connector_window_mm"]
    c = tv((cxw, cyw))
    sh.rect(c[0] - cw_ / 2 * k, c[1] - ch_ / 2 * k, cw_ * k, ch_ * k, "acc")
    cl = ki["connector_layout"]
    pins = []
    for r_, p0 in enumerate((cl["pin_1_mm"], cl["pin_8_mm"])):
        for i in range(cl["per_row"]):
            pins.append((r_ * cl["per_row"] + i + 1, p0[0] - i * cl["pitch_mm"], p0[1]))
    for n_, x_, y_ in pins:
        q = tv((x_, y_))
        sh.circle(q[0], q[1], 0.45, "ahk")
    # dims: plate size
    a, b = tv((48, 32)), tv((-48, 32))
    sh.dim(tv((48, -32)), tv((-48, -32)), tv((0, -32))[1] - 14, V('P("keel_plate_core")["bbox_mm"][0]'))
    sh.dim(tv((-48, 32)), tv((-48, -32)), tv((-48, 0))[0] + 16, V('P("keel_plate_core")["bbox_mm"][1]'), "v")
    # bolt pattern
    # review fix M10: each dimension also carries the same feature measured on the CAD plate (data-cad)
    def hole(x, y):
        return 'CADF("keel_plate_core", "M4 (%+g, %+g)")["cad_opening"]["centre_xy"]' % (x, y)
    # revision C (prove-cad lane): the pattern may be a trapezoid (front pair y +/-8, rear pair y +/-25), so the
    # dimensions are taken from the spec positions, not from a hard-coded rectangle: x between the front and rear
    # holes on the -y side; "y" across the front pair; "y_rear" across the rear pair when the spec has it
    front = sorted([p_ for p_ in pos if p_[0] > 0], key=lambda q: q[1])      # (x, -y), (x, +y)
    rear = sorted([p_ for p_ in pos if p_[0] < 0], key=lambda q: q[1])
    (fx, fy0), (_, fy1) = front[0], front[-1]
    (rx, ry0), (_, ry1) = rear[0], rear[-1]
    sh.dim(tv((fx, fy0)), tv((rx, ry0)), tv((0, -32))[1] - 7, V(K + '["mechanical"]["bolt_pattern_mm"]["x"]',
           cad="%s[0] - %s[0]" % (hole(fx, fy0), hole(rx, ry0))))
    sh.dim(tv((rx, ry1)), tv((rx, ry0)), tv((-48, 0))[0] + 8, V(K + '["mechanical"]["bolt_pattern_mm"]["y_rear"]' if "y_rear" in m["bolt_pattern_mm"] else K + '["mechanical"]["bolt_pattern_mm"]["y"]',
           cad="%s[1] - %s[1]" % (hole(rx, ry1), hole(rx, ry0))), "v")
    if (fy1 - fy0) != (ry1 - ry0):
        sh.dim(tv((fx, fy1)), tv((fx, fy0)), tv((48, 0))[0] - 16, V(K + '["mechanical"]["bolt_pattern_mm"]["y"]',
               cad="%s[1] - %s[1]" % (hole(fx, fy1), hole(fx, fy0))), "v")
    # dowels from centre
    dw = K + '["mechanical"]["numbers"]["dowel_x_mm"][0]'
    dws = 'abs(%s["mechanical"]["numbers"]["dowel_x_mm"][1])' % K
    sh.dim(pr, tv((0, 0)), tv((0, 32))[1] + 10, V(dw, cad=fh + '["cad_opening"]["centre_xy"][0]'))
    sh.dim(tv((0, 0)), ps, tv((0, 32))[1] + 10, V(dws, cad='abs(%s["cad_opening"]["centre_xy"][0])' % fs))
    sh.dim(tv((0, cyw)), tv((0, 0)), tv((48, 0))[0] - 8, V(K + '["mechanical"]["numbers"]["connector_window_mm"][3]'), "v")
    # leaders
    p = tv(pos[0])
    sh.leader(p[0] + 1.6, p[1] - 1.6, p[0] + 12, tv((0, 32))[1] + 22, "4x M4 tapped (core plate); 4.5 clearance (undercarriage plate)", width=None)
    sh.leader(pr[0], pr[1] + 2, 26, tv((0, -32))[1] - 22, None, val=V(K + '["mechanical"]["numbers"]["dowel_d_mm"]', "Ø{} dowel, round hole x = +%g" % num["dowel_x_mm"][0]), anchor="start")
    sh.leader(ps[0], ps[1] + 2, ps[0] + 6, tv((0, -32))[1] - 22, None, val=V(K + '["mechanical"]["numbers"]["dowel_d_mm"]', "Ø{} slot x = %g, %g x %g, closed" % (num["dowel_x_mm"][1], round(os_["size_xy"][0], 1), round(os_["size_xy"][1], 1))), anchor="start")
    sh.leader(c[0] + 12, c[1] + 3, c[0] + 40, c[1] + 13, None, val=V(K + '["mechanical"]["connector_window"]', "window {}"))
    sh.view_label(tv.ox, 136, "KEEL PLATE, CORE, FROM ABOVE", "1:1. Outline, holes, slot, lightening windows from the CAD; dimensions checked against it")
    # ---- edge view (side from left), 1:1, offset below
    ev = View("side_left", 92, 219, 1.0)
    zk = ki["plane_z_mm"]["glide_sitting"]
    tcore, tuc = num["core_plate_t_mm"], num["undercarriage_plate_t_mm"]
    for name, z0, t in (("keel_plate_core", zk, tcore), ("keel_plate_glide", zk - tuc, tuc)):
        p0, p1 = ev((48, 0, z0 + t)), ev((-48, 0, z0))
        sh.rect(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1], "cut")
    zp = ki["plane_z_mm"]["glide_sitting"]
    l0, l1 = ev((62, 0, zp)), ev((-62, 0, zp))
    sh.line(l0[0], l0[1], l1[0], l1[1], "ctr")
    sh.text(l0[0], l0[1] + 7.5, "keel plane", MIN_FONT)
    bx_ = m["bolt_pattern_mm"]["x"] / 2
    for x in (bx_, -bx_):
        a, b = ev((x, 0, zk - tuc)), ev((x, 0, zk - tuc + 10))
        sh.rect(a[0] - 2, b[1], 4, a[1] - b[1], "boxg")
        h0 = ev((x, 0, zk - tuc - 2.5))
        sh.rect(h0[0] - 3.5, h0[1] - 0, 7, 2.5, "box")      # screw head, from below
    for x in num["dowel_x_mm"]:
        a, b = ev((x, 0, zk - tuc - 1)), ev((x, 0, zk - tuc + 9))
        sh.rect(a[0] - 2, b[1], 4, a[1] - b[1], "box")
    xr = ev((-48, 0, 0))[0]
    sh.dim(ev((-48, 0, zk + tcore)), ev((-48, 0, zk)), xr + 10, V(K + '["mechanical"]["numbers"]["core_plate_t_mm"]'), "v", text_pos="out1")
    sh.dim(ev((-48, 0, zk)), ev((-48, 0, zk - tuc)), xr + 18, V(K + '["mechanical"]["numbers"]["undercarriage_plate_t_mm"]'), "v", text_pos="out2")
    sh.leader(ev((-40, 0, 39))[0] + 3, ev((-40, 0, 39))[1] + 1, ev((-40, 0, 39))[0] + 30, ev((-40, 0, 39))[1] + 6, None,
              val=V(K + '["mechanical"]["screws"]'), anchor="start")
    sh.view_label(ev.ox, 192, "EDGE VIEW, CORE PLATE ON GLIDE PLATE", "1:1. Screws from below through the undercarriage plate")
    # ---- connector pin positions, 4:1, seen from below the core plate (x forward to the page left, +y up)
    kc, cx0, cy0 = 4.0, 96.0, 236.0
    def cp(x_, y_):
        return (cx0 - kc * (x_ - cxw), cy0 - kc * (y_ - cyw))
    a0, a1 = cp(cw_ / 2, cyw + ch_ / 2), cp(-cw_ / 2, cyw - ch_ / 2)
    sh.rect(a0[0], a0[1], a1[0] - a0[0], a1[1] - a0[1], "acc")
    sh.cline(cx0, a0[1] - 4, cx0, a0[1] + 4); sh.cline(cx0, a1[1] - 4, cx0, a1[1] + 4)
    for n_, x_, y_ in pins:
        q = cp(x_, y_)
        sh.rect(q[0] - 4, q[1] - 4, 8, 8, "thin")
        sh.text(q[0], q[1] + 1.3, str(n_), MIN_FONT, "middle", box=False)
    p1, p2, p8 = cp(*cl["pin_1_mm"]), cp(cl["pin_1_mm"][0] - cl["pitch_mm"], cl["pin_1_mm"][1]), cp(*cl["pin_8_mm"])
    CL_ = K + '["connector_layout"]'
    sh.dim((p1[0], p1[1] + 4), (p2[0], p2[1] + 4), a1[1] + 6, V(CL_ + '["pitch_mm"]', "{} pitch"), text_pos="out1")
    sh.dim((cx0, a1[1]), (p1[0], p1[1] + 4), a1[1] + 13, V(CL_ + '["pin_1_mm"][0]', "pin 1 x = {}"), text_pos="out2")
    p7, p14 = cp(cl["pin_1_mm"][0] - 6 * cl["pitch_mm"], cl["pin_1_mm"][1]), cp(cl["pin_8_mm"][0] - 6 * cl["pitch_mm"], cl["pin_8_mm"][1])
    sh.dim((p14[0] + 4, p14[1]), (p7[0] + 4, p7[1]), a1[0] + 8, V(CL_ + '["row_spacing_mm"]'), "v", text_pos="out1")
    sh.text(a1[0] + 12, p7[1] + 1.2, None, MIN_FONT, val=V(CL_ + '["pin_1_mm"][1]', "row 1, y = {}"))
    sh.text(a1[0] + 12, p14[1] + 1.2, None, MIN_FONT, val=V(CL_ + '["pin_8_mm"][1]', "row 2, y = {}"))
    sh.text(a0[0], a0[1] - 5, "Pin positions seen from below the core plate, x forward to the left (spec connector_layout)", MIN_FONT)
    sh.view_label(cx0, a1[1] + 21, "KEEL CONNECTOR PINS, FROM BELOW, 4:1", None)
    # ---- pin table
    rows = []
    for i, p in enumerate(ki["pins"]):
        q = K + '["pins"][%d]' % i
        rows.append([V(q + '["pin"]'), p["name"], p["dir"], p["detail"] or "-"])
    y = sh.table(196, 16, [("Pin", 10, "c"), ("Name", 30, "l"), ("Direction", 44, "l"), ("Detail", 128, "l")], rows,
                 header=["Pin", "Name", "Direction", "Detail"], lead=1.12, pad=0.8)
    y = sh.mtext(196, y + 5, "Connector: " + ki["connector"], 212) + 1
    y = sh.mtext(196, y, "Pin layout: " + ki["connector_layout"]["numbering"] + ". " + ki["connector_layout"]["status"] + ".", 212) + 2
    idc = ki["identity_chip"]
    sh.text(196, y + 1, "Identity chip", 4.0, bold=True)
    y = sh.mtext(196, y + 6, idc["part"] + ". Contents: " + "; ".join(idc["contents"]) + ".", 212)
    y = sh.mtext(196, y + 0.5, "Rule: " + idc["rule"], 212) + 2
    sh.text(196, y + 1, "Power rule", 4.0, bold=True)
    y = sh.mtext(196, y + 6, ki["power_rule"], 212)
    sh.text(196, y + 1, None, MIN_FONT, val=V(K + '["plane_z_mm"]["wade_ready_stance"]', "Keel plane: z = 44 on Glide sitting; z = {} on Wade, ready stance."))
    sh.layout_end = y
    return [sh]
