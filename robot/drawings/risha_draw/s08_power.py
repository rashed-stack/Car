"""Sheet 08: power tree and safety chain."""
from .draft import Sheet, V, S, MIN_FONT, fnum
from .blocks import block, wire, region

PW = 'S["power"]'


def rail(name):
    for i, r in enumerate(S["power"]["rails"]):
        if r["name"] == name:
            return i
    raise KeyError(name)


def rail_text(name, with_a=True):
    i = rail(name)
    q = PW + '["rails"][%d]' % i
    r = S["power"]["rails"][i]
    if "A" in r and with_a:
        return V('fnum(%s["V"]) + " V, " + fnum(%s["A"]) + " A"' % (q, q), name + " {}")
    return V(q + '["V"]', name + " {} V")


def build():
    sh = Sheet("08", "Power tree and safety chain", "n/a", mech=False)
    p = S["power"]
    region(sh, 24, 13, 234, 97, "CORE")
    region(sh, 24, 120, 234, 82, "GLIDE UNDERCARRIAGE")
    sh.line(24, 115.5, 258, 115.5, "thick")
    sh.text(128, 114.0, "KEEL: pins 1-2 VBAT, 3-4 GND, 5 DOCK_IN, 9 MOTOR_ENABLE, 14 PACK_NTC", MIN_FONT, "start", cls="ta")
    # --- core
    usbc = block(sh, 28, 22, 44, 14, "USB-C port (stern)", "PD sink")
    chg = block(sh, 28, 44, 44, 22, "Charger", "IP2368 class, %s A, %s to %s C" % (p["charger"]["charge_current_A"], *p["charger"]["temperature_window_C"]))
    wire(sh, [(50, 36), (50, 44)])
    # charger power-good line to the spine (revision B, electronics.block_diagram)
    wire(sh, [(32, 66), (32, 76)], cls="wired")
    pg = S["electronics"]["block_diagram"][0].split("; ")[-1]          # "charger power-good line -> spine GPIO 7 (DOCK_POWER)"
    gp = pg.split("-> ")[-1]
    sh.text(34, 72, "power-good to the spine", MIN_FONT, cls="tsm")
    sh.text(34, 76.4, gp.replace("spine ", ""), MIN_FONT, cls="tsm")
    sh.pline([(124, 24), (124, 104)], "wirea")
    sh.text(125.5, 108, None, MIN_FONT, cls="ta", val=V('S["power"]["rails"][0]["V"]', "VBAT {} V"))
    wire(sh, [(72, 55), (124, 55)], cls="wirea", arrow=False)
    sh.text(76, 53.5, "charge / power path", MIN_FONT, cls="ta")
    # converters and loads
    rows = [("5V1_PI", "Raspberry Pi 5", 20), ("5V_LOGIC", "Head hub, mics*, camera*, amplifier, eyes, sensors, LEDs", 38), ("5V_SERVO", None, 60)]
    for name, load, y in rows:
        bx = 154 if name == "5V1_PI" else 132
        b = block(sh, bx, y, 182 - bx, 14, "", None)
        sh.text((bx + 182) / 2, y + 6, name, MIN_FONT, "middle", bold=True)
        sh.text((bx + 182) / 2, y + 11, None, MIN_FONT, "middle", cls="tsm", val=V('fnum(S["power"]["rails"][%d]["V"]) + " V, " + fnum(S["power"]["rails"][%d]["A"]) + " A"' % (rail(name), rail(name))))
        if name == "5V1_PI":
            block(sh, 129, y + 1, 20, 12, "e-fuse", None)
            wire(sh, [(124, y + 7), (129, y + 7)]); wire(sh, [(149, y + 7), (154, y + 7)])
        else:
            wire(sh, [(124, y + 7), (132, y + 7)])
        if load:
            block(sh, 192, y, 62, 14, load, None, cls="blkg")
            wire(sh, [(182, y + 7), (192, y + 7)])
    sh.text(193, 37.1, "* through the crest switches (sheet 10)", MIN_FONT, cls="tsm")
    g1 = block(sh, 192, 58, 30, 18, "Gate G1", "spine switch")
    block(sh, 226, 58, 28, 18, "H1, H2, H3, T1", None, cls="blkg")
    wire(sh, [(182, 67), (192, 67)]); wire(sh, [(222, 67), (226, 67)])
    g2 = block(sh, 192, 82, 30, 18, "Gate G2", "spine switch")
    block(sh, 226, 82, 28, 18, "N1, N2", "pack voltage", cls="blkg")
    wire(sh, [(124, 91), (192, 91)]); wire(sh, [(222, 91), (226, 91)])
    sh.text(130, 89.5, "VBAT direct", MIN_FONT, cls="ta")
    # --- glide
    pad = block(sh, 28, 130, 46, 22, "Charging pad 15 V", "dead until magnet and identity check; e-fuse 3 A")
    belly = block(sh, 28, 160, 46, 14, "Belly contacts", "disc and ring")
    wire(sh, [(51, 152), (51, 160)])
    wire(sh, [(74, 167), (78, 167), (78, 62), (72, 62)])
    sh.text(79.5, 104, "DOCK_IN, pin 5", MIN_FONT, cls="ta")
    pack = block(sh, 84, 150, 40, 24, "L pack 3S1P", "%s Wh, %s-%s V; thermistor to pin 14" % (fnum(p["capacity_Wh"]), p["empty_V"], p["full_V"]))
    fuse = block(sh, 112, 130, 24, 12, "Fuse 7.5 A", None)
    wire(sh, [(104, 150), (104, 136), (112, 136)], arrow=False)
    wire(sh, [(124, 130), (124, 104)], cls="wirea")
    sh.text(126, 127, "pins 1-2", MIN_FONT, cls="ta")
    g3 = block(sh, 142, 150, 40, 24, "Gate G3: rail switch", "closed only while MOTOR_ENABLE is high")
    wire(sh, [(124, 162), (142, 162)])
    hips = block(sh, 192, 128, 62, 14, "Hip servos HL, HR (VBAT)", None, cls="blkg")
    boost = block(sh, 192, 150, 62, 14, "", None)
    sh.text(223, 156, "Boost stage", MIN_FONT, "middle", bold=True)
    sh.text(223, 161, None, MIN_FONT, "middle", cls="tsm", val=V('fnum(S["power"]["rails"][%d]["V"]) + " V, " + fnum(S["power"]["rails"][%d]["A"]) + " A"' % (rail("18V_DRIVE"), rail("18V_DRIVE"))))
    hubm = block(sh, 192, 172, 62, 14, "Hub motors DL, DR", None, cls="blkg")
    wire(sh, [(182, 156), (186, 156), (186, 135), (192, 135)])
    wire(sh, [(182, 157), (192, 157)])
    wire(sh, [(223, 164), (223, 172)])
    hold = block(sh, 142, 182, 40, 18, "Hold-up 0.33 F", "about 10 J, one sit")
    wire(sh, [(162, 182), (162, 174)], arrow=False)
    # --- safety chain
    sy = 205
    sh.text(26, sy + 3, "SAFETY CHAIN", 4.0, bold=True, fill="#0B5FA5")
    stop = block(sh, 28, sy + 8, 44, 18, "Stop button", "hardware, stern")
    spine = block(sh, 28, sy + 30, 44, 14, "Spine (RP2350)", "drives the gates")
    for i, (t, lab) in enumerate((("G1", "5 V small-servo rail"), ("G2", "pack-voltage neck-servo rail"), ("G3", "MOTOR_ENABLE: undercarriage rail"))):
        x = 96 + i * 54
        block(sh, x, sy + 16, 48, 18, t + " opens", lab)
    sh.pline([(72, sy + 14), (246, sy + 14)], "wirea")
    for i in range(3):
        x = 96 + i * 54 + 24
        wire(sh, [(x, sy + 14), (x, sy + 16)], cls="wirea")
    sh.pline([(72, sy + 38), (228, sy + 38)], "wire")
    for i in range(3):
        x = 96 + i * 54 + 24
        wire(sh, [(x, sy + 38), (x, sy + 34)])
    # --- budget table
    rows = [[r["load"], V(PW + '["budget_table_W"][%d]["idle"]' % i, "{}", 2), V(PW + '["budget_table_W"][%d]["conversing"]' % i, "{}", 2),
             V(PW + '["budget_table_W"][%d]["moving"]' % i, "{}", 2)] for i, r in enumerate(p["budget_table_W"])]
    rows.append(["Total, W", V(PW + '["budget_W"]["idle"]'), V(PW + '["budget_W"]["conversing"]'), V(PW + '["budget_W"]["moving"]')])
    rows.append(["Runtime, h", V(PW + '["runtime_h"]["idle"]'), V(PW + '["runtime_h"]["conversing"]'), V(PW + '["runtime_h"]["moving"]')])
    y = sh.table(264, 16, [("Load (W, estimate)", 88, "l"), ("Idle", 18, "r"), ("Talk", 18, "r"), ("Move", 20, "r")], rows,
                 header=["Load (W, estimate)", "Idle", "Talk", "Move"], lead=1.1, pad=0.75)
    y = sh.mtext(264, y + 5, "Idle: " + p["definitions"]["idle"] + ". Talk: " + p["definitions"]["conversing"] + ". Move: " + p["definitions"]["moving"] + ".", 144)
    y = sh.mtext(264, y + 1, None or ("Usable %s Wh (90%%); travel counted on %s Wh. Mixed 60/30/10: %s W, %s h. " % (p["usable_Wh"], p["usable_Wh_travel"], p["budget_W"]["mixed_60_30_10"], p["runtime_h"]["mixed_60_30_10"]) + p["basis"]), 144)
    y = sh.mtext(264, y + 4, "Stop button: " + S["safety_limits"]["stop_button"] + ". The spine opens the same gates on any fault, and keeps MOTOR_ENABLE low for an unknown body.", 144)
    sh.layout_end = y
    return [sh]
