"""Sheet 10: privacy crest."""
import math
from .draft import Sheet, View, V, S, J, DS, MIN_FONT, wrap
from .blocks import block, wire

CROWN_DEG = 31.0   # crown line below horizontal at the pivot, toward the rear (CAD choice, see SPEC_ISSUES)


def head_panel(sh, ox, oy, k, ang, lit):
    v = View("side_left", ox, oy, k)
    # egg outline: x -28..92, z 202..286 (landmarks), blunt end to the rear
    pts = []
    for i in range(73):
        t = 2 * math.pi * i / 72
        x = 32 + 60 * math.cos(t)
        z = 244 + 42 * math.sin(t)
        pts.append(v((x, 0, z)))
    sh.pline(pts, "thin", close=True)
    b0, b1 = v((92, 0, 238)), v((132, 0, 240))
    sh.pline([v((92, 0, 246)), v((132, 0, 241)), v((132, 0, 235)), v((92, 0, 230))], "thin")
    piv = J("C1_crest_privacy_lever")["origin_mm"]
    a = math.radians(ang - CROWN_DEG)            # above the crown line, sweeping back (-x)
    L, T = 44, 5
    d = (-math.cos(a), math.sin(a))
    n = (-d[1], d[0])
    corners = [(piv[0] + n[0] * T / 2, piv[2] + n[1] * T / 2), (piv[0] + d[0] * L + n[0] * T / 2, piv[2] + d[1] * L + n[1] * T / 2),
               (piv[0] + d[0] * L - n[0] * T / 2, piv[2] + d[1] * L - n[1] * T / 2), (piv[0] - n[0] * T / 2, piv[2] - n[1] * T / 2)]
    sh.pline([v((x, 0, z)) for x, z in corners], "thick", close=True)
    px, py = v(piv)
    sh.circle(px, py, 1.0, "ahk")
    # crown line and angle arc
    c = (piv[0] - 30 * math.cos(math.radians(CROWN_DEG)), 0, piv[2] - 30 * math.sin(math.radians(CROWN_DEG)))
    cx, cy = v(c)
    sh.line(px, py, cx, cy, "ctr")
    a0 = math.degrees(math.atan2(cy - py, cx - px))
    tip = v((piv[0] + d[0] * L, 0, piv[2] + d[1] * L))
    a1 = math.degrees(math.atan2(tip[1] - py, tip[0] - px))
    sh.arc_range(px, py, 14, min(a0, a1), max(a0, a1), cls="dimx", arrows=True)
    # LEDs: camera-live, microphones-live (white), microphones-off (amber)
    for nm, key in (("camera_live_led", "cam"), ("microphones_live_led", "mic"), ("microphones_off_led", "off")):
        x, y = v(DS(nm)["position_mm"])
        if key in lit:
            sh.circle(x, y, 2.0, "accf", ' style="fill-opacity:1"')
        else:
            sh.circle(x, y, 2.0, "thin", ' style="fill:#fff"')
    cam = v((87, 0, 262))
    sh.rect(cam[0] - 1, cam[1] - 2, 2, 4, "ahk")
    return v


def build():
    sh = Sheet("10", "Privacy crest", "1:2")
    pc = S["privacy_crest"]
    det = [65, 35, 5]
    lits = [("cam", "mic"), ("mic",), ("off",)]
    for i, (p, ang, lit) in enumerate(zip(pc, det, lits)):
        ox = 78 + i * 112
        head_panel(sh, ox, 212, 0.5, ang, lit)
        sh.view_label(ox, 48, p["position"].upper(), None)
        y = 126
        for lab, key in (("Camera", "camera"), ("Microphones", "microphones"), ("Indicators", "indicators")):
            y = sh.mtext(ox - 44, y, lab + ": " + p[key], 92) + 0.6
    sh.text(26, 22, "Head outline schematic (egg 120 x 84). Lever angle above the crown line; three detents. Filled circle: LED lit. Open circle: LED dark. Black bar: camera aperture.", MIN_FONT)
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
             "Crest: %s; the crown line is drawn %g deg below horizontal at the pivot so the tip is at z = 300 when up (cad/SPEC_ISSUES.md)." % (
                 [l for l in S["landmarks"] if l["feature"].startswith("Crest")][0]["note"].split(".")[0].lower(), CROWN_DEG)]
    yy = y0 - 2
    for t in notes:
        yy = sh.mtext(196, yy, t, 210) + 1
    return [sh]
