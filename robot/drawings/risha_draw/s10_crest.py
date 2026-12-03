"""Sheet 10: privacy crest."""
import math
from .draft import Sheet, View, V, S, J, DS, SN, MIN_FONT, wrap
from .blocks import block, wire

C1 = J("C1_crest_privacy_lever")
CROWN_DEG = C1["crown_reference_deg_below_horizontal"]     # revision B: a stated spec number (was a CAD choice)
BLADE = C1["blade_mm"]


def _lm(feature):
    return [l for l in S["landmarks"] if l["feature"].startswith(feature)][0]


def _rng(t):
    a, b = t.replace("+", "").split(" to ")
    return float(a), float(b)


def head_panel(sh, ox, oy, k, ang, lit):
    v = View("side_left", ox, oy, k)
    # egg outline from the head landmark box (schematic ellipse), blunt end to the rear
    hx, hz = _rng(_lm("Head")["x"]), _rng(_lm("Head")["z"])
    xc, zc, ax_, az_ = (hx[0] + hx[1]) / 2, (hz[0] + hz[1]) / 2, (hx[1] - hx[0]) / 2, (hz[1] - hz[0]) / 2
    pts = []
    for i in range(73):
        t = 2 * math.pi * i / 72
        pts.append(v((xc + ax_ * math.cos(t), 0, zc + az_ * math.sin(t))))
    sh.pline(pts, "thin", close=True)
    bx, bz = _rng(_lm("Bill")["x"]), _rng(_lm("Bill")["z"])
    sh.pline([v((bx[0], 0, bz[1])), v((bx[1], 0, bz[1] - 5)), v((bx[1], 0, bz[0] + 5)), v((bx[0], 0, bz[0]))], "thin")
    piv = C1["origin_mm"]
    a = math.radians(ang - CROWN_DEG)            # blade top edge, above the crown line, sweeping back (-x)
    L = BLADE["length_pivot_to_tip"]
    d = (-math.cos(a), math.sin(a))
    n = (math.sin(a), math.cos(a))               # upward normal to the top edge
    P = (piv[0], piv[2])
    T = (P[0] + d[0] * L, P[1] + d[1] * L)
    corners = [P, T, (T[0] - n[0] * BLADE["height_tip"], T[1] - n[1] * BLADE["height_tip"]),
               (P[0] - n[0] * BLADE["height_root"], P[1] - n[1] * BLADE["height_root"])]
    sh.pline([v((x, 0, z)) for x, z in corners], "thick", close=True)
    px, py = v(piv)
    sh.circle(px, py, 1.0, "ahk")
    # crown line and angle arc
    c = (piv[0] - 30 * math.cos(math.radians(CROWN_DEG)), 0, piv[2] - 30 * math.sin(math.radians(CROWN_DEG)))
    cx, cy = v(c)
    sh.line(px, py, cx, cy, "ctr")
    a0 = math.degrees(math.atan2(cy - py, cx - px))
    tip = v((T[0], 0, T[1]))
    a1 = math.degrees(math.atan2(tip[1] - py, tip[0] - px))
    sh.arc_range(px, py, 14, min(a0, a1), max(a0, a1), cls="dimx", arrows=True)
    # LEDs: camera-live, microphones-live (white), microphones-off (amber)
    for nm, key in (("camera_live_led", "cam"), ("microphones_live_led", "mic"), ("microphones_off_led", "off")):
        x, y = v(DS(nm)["position_mm"])
        if key in lit:
            sh.circle(x, y, 2.0, "accf", ' style="fill-opacity:1"')
        else:
            sh.circle(x, y, 2.0, "thin", ' style="fill:#fff"')
    cam = v(SN("camera")["position_mm"])
    ap = float(SN("camera")["note"].split(" mm aperture")[0]) * k      # "10 mm aperture on the brow ..."
    sh.rect(cam[0] - 1, cam[1] - ap / 2, 2, ap, "ahk" if "cam" in lit else "thin")
    return v, T


def build():
    sh = Sheet("10", "Privacy crest", "1:2")
    pc = S["privacy_crest"]
    det = [C1["detents_deg"][k_] for k_ in ("up", "half", "flat")]
    lits = [("cam", "mic"), ("mic",), ("off",)]
    for i, (p, ang, lit) in enumerate(zip(pc, det, lits)):
        ox = 78 + i * 112
        head_panel(sh, ox, 212, 0.5, ang, lit)
        sh.view_label(ox, 48, p["position"].upper(), None)
        y = 126
        for lab, key in (("Camera", "camera"), ("Microphones", "microphones"), ("Indicators", "indicators")):
            y = sh.mtext(ox - 44, y, lab + ": " + p[key], 92) + 0.6
    hx, hz = _rng(_lm("Head")["x"]), _rng(_lm("Head")["z"])
    sh.text(26, 22, "Head outline schematic (egg %g x %g from the head landmark). Blade %g long, %g tall at the root, %g at the tip. Filled circle: LED lit. Open circle: LED dark. Bar: camera aperture (black: open)."
            % (hx[1] - hx[0], hz[1] - hz[0], BLADE["length_pivot_to_tip"], BLADE["height_root"], BLADE["height_tip"]), MIN_FONT)
    sh.text(26, 27, None, MIN_FONT, val=V('J("C1_crest_privacy_lever")["note"]', "{}."))
    # wiring
    y0 = 200
    sh.text(26, y0 - 5, "LIGHTS WIRED TO THE SUPPLY RAILS", 4.0, bold=True)
    sh.text(26, y0, "No software path. Switches shown with the crest up.", MIN_FONT)
    rail = block(sh, 26, y0 + 8, 34, 14, "5V_LOGIC", "5 V rail, head")
    # switch S1 (camera)
    def switch(x, y, closed_up=True):
        sh.circle(x, y, 0.9, "ahk"); sh.circle(x + 10, y - 4, 0.9, "thin"); sh.circle(x + 10, y + 4, 0.9, "thin")
        sh.line(x, y, x + 9.5, y - 3.6 if closed_up else y + 3.6, "thick")
    sh.pline([(60, y0 + 12), (70, y0 + 12)], "wire")
    switch(70, y0 + 12)
    sh.text(62, y0 + 4, "S1 camera switch", MIN_FONT)
    sh.pline([(80, y0 + 8), (96, y0 + 8)], "wire")
    block(sh, 96, y0 + 2, 34, 12, "Camera supply", None)
    block(sh, 136, y0 + 2, 50, 12, "Camera-live LED (white)", None, cls="blkg")
    sh.pline([(130, y0 + 8), (136, y0 + 8)], "wire")
    sh.pline([(60, y0 + 18), (64, y0 + 18), (64, y0 + 32), (70, y0 + 32)], "wire")
    switch(70, y0 + 32)
    sh.text(26, y0 + 40, "S2 mic switch", MIN_FONT)
    sh.pline([(80, y0 + 28), (96, y0 + 28)], "wire")
    block(sh, 96, y0 + 22, 34, 12, "Mic board supply", None)
    block(sh, 136, y0 + 22, 50, 12, "Mics-live LED (white)", None, cls="blkg")
    sh.pline([(130, y0 + 28), (136, y0 + 28)], "wire")
    sh.pline([(80, y0 + 36), (90, y0 + 36), (90, y0 + 46), (136, y0 + 46)], "wire")
    block(sh, 136, y0 + 40, 50, 12, "Mics-off LED (amber)", "off throw", cls="blkg")
    sh.text(100, y0 + 50.5, "off throw", MIN_FONT, cls="tsm")
    notes = ["Chimes: " + S["audio"]["chime_path"], "Neck: " + S["electronics"]["trunk_cable"]["note"].split(". ")[-1] + ".",
             "Crest: " + _lm("Crest")["note"] + ". Tip z = " + _lm("Crest")["z"].split("tip at ")[1] + ".",
             "Camera shutter: " + C1["shutter"] + "."]
    yy = y0 - 2
    for t in notes:
        yy = sh.mtext(196, yy, t, 210) + 1
    return [sh]
