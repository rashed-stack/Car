"""Sheet 07: electronics block diagram."""
from .draft import Sheet, V, S, SN, MIN_FONT, BR
from .blocks import block, wire, region


def build():
    sh = Sheet("07", "Electronics block diagram", "n/a", mech=False)
    e = S["electronics"]
    rc = S["realtime_controller"]
    # regions
    region(sh, 24, 13, 228, 77, "HEAD")
    region(sh, 24, 98, 228, 98, "CORE TORSO AND NECK", at=(98, 103))
    region(sh, 24, 206, 190, 74, "GLIDE UNDERCARRIAGE (through the keel connector)", at=(26, 277))
    sh.line(24, 92, 252, 92, "thick"); sh.text(150, 95.6, "NECK TRUNK, 8 conductors (USB, 5 V logic, 5 V servo, DXL data)", MIN_FONT, "middle", cls="ta")
    sh.line(24, 201, 252, 201, "thick"); sh.text(180, 204.6, "KEEL CONNECTOR, 14-way (sheet 06)", MIN_FONT, "start", cls="ta")
    # head blocks
    hub = block(sh, 30, 44, 36, 16, "Head USB hub", "4-port, USB 2.0")
    mic = block(sh, 80, 24, 50, 16, "Microphone array", "XVF3800, 4 mics")
    cam = block(sh, 136, 24, 40, 16, "Camera", "split module, USB (UVC)")
    crest = block(sh, 186, 24, 62, 16, "Crest switches (2)", "cut camera and mic supplies")
    eyl = block(sh, 80, 62, 50, 16, "Left eye", "ESP32-S3 + AMOLED")
    eyr = block(sh, 136, 62, 40, 16, "Right eye", "ESP32-S3 + AMOLED")
    amp = block(sh, 186, 48, 28, 14, "Amplifier", "class-D")
    spk = block(sh, 220, 48, 28, 14, "Speaker", "40 mm, 4 ohm")
    touch = block(sh, 186, 66, 62, 12, "Crown touch electrode", None)
    # torso blocks
    pi = block(sh, 30, 104, 54, 24, "Brain: Raspberry Pi 5", "8 GB, Wi-Fi (no Bluetooth)")
    sp = block(sh, 100, 136, 52, 26, "Spine: RP2350", "%d Hz loop, final say on motion" % rc["loop_hz"])
    sens = [("Inertial sensor", SN("imu")["part"].split(" ")[0]), ("Depth sensor", SN("depth_8x8")["part"]),
            ("Battery monitor", SN("battery_monitor")["part"]), ("Touch controller", "MPR121")]
    sb = []
    for i, (t, s_) in enumerate(sens):
        sb.append(block(sh, 196, 104 + i * 14, 52, 12, t + ", " + s_, None, cls="blkg"))
    busa = block(sh, 30, 172, 40, 18, "N1, N2", "STS3215, bus A")
    busb = block(sh, 78, 172, 52, 18, "H1, H2, H3, T1", "XL330, bus B, 5 V")
    leds = block(sh, 196, 172, 52, 18, "LED strings", "speculum L/R, speech glow")
    # glide blocks
    hips = block(sh, 30, 216, 40, 16, "HL, HR hips", "STS3215, bus A")
    hubm = block(sh, 78, 216, 52, 16, "Hub motors DL, DR", "serial, 18 V")
    rail = block(sh, 138, 216, 70, 16, "Rail switch + 18 V boost", "closed only with MOTOR_ENABLE")
    ident = block(sh, 30, 246, 48, 16, "Identity EEPROM", "0x50")
    cliff = block(sh, 84, 246, 56, 16, "Cliff sensors x4", SN("cliff_bow_left")["part"].split(" (")[0].replace("Single-zone time-of-flight, ", "").replace(" behind a ", ", "))
    gpio = block(sh, 146, 246, 62, 16, "GPIO expander", "bumpers x2, hatch switch; bit 3 reserved")
    # head wiring: one USB fan-out at y 52
    wire(sh, [(40, 104), (40, 60)], label="USB 2.0 (trunk)", at=0, dx=1.5)
    sh.pline([(66, 52), (160, 52)], "wire")
    for x, y1 in ((100, 40), (156, 40)):
        wire(sh, [(x, 52), (x, y1)])
    for x in (96, 152):
        wire(sh, [(x, 52), (x, 62)])
    wire(sh, [(130, 30), (133, 30), (133, 45), (200, 45), (200, 48)])
    sh.text(134.5, 43.7, "audio out", MIN_FONT, cls="ta")                 # split around the USB wire to the camera (x = 156)
    sh.text(158, 49.6, "(echo reference)", MIN_FONT, cls="ta")
    wire(sh, [(118, 78), (118, 84), (180, 84), (180, 58), (186, 58)], label="PWM chimes", at=1, dx=-14, dy=-1.2)
    wire(sh, [(214, 55), (220, 55)])
    wire(sh, [(200, 40), (200, 42), (180, 42), (180, 32), (176, 32)], cls="wired")
    wire(sh, [(240, 78), (240, 88), (110, 88), (110, 78)], label="touch", at=1, dx=40, dy=-1.2)
    # torso wiring
    wire(sh, [(57, 128), (57, 149), (100, 149)], label="USB + brain-alive line", at=1, dx=-21, dy=-1.5, anchor="start")
    wire(sh, [(110, 162), (110, 168), (50, 168), (50, 172)], label="bus A, 1 Mbps", at=1, dx=-4, dy=-1.2)
    wire(sh, [(126, 162), (126, 172)], label="bus B", at=0, dx=1.0)
    wire(sh, [(148, 162), (148, 166), (222, 166), (222, 172)], label="LED data", at=1, dx=14, dy=-1.2)
    wire(sh, [(152, 150), (190, 150), (190, 110), (196, 110)], label="I2C 400 kHz", at=0, dx=-16, dy=-1.2)
    for b in sb[1:]:
        wire(sh, [(190, b[1] + 6), (196, b[1] + 6)])
    # through the keel
    wire(sh, [(50, 190), (50, 216)])
    sh.text(51.5, 213.5, "pin 6", MIN_FONT, cls="ta")
    wire(sh, [(152, 158), (176, 158), (176, 216)], cls="wirea")
    sh.text(174.5, 213, "MOTOR_ENABLE, pin 9", MIN_FONT, "end", cls="ta")
    sh.text(174.5, 176, "stop button in series", MIN_FONT, "end", cls="ta")
    wire(sh, [(138, 162), (138, 208), (104, 208), (104, 216)], label="UART pins 7, 8", at=0, dx=1.5)
    wire(sh, [(100, 158), (74, 158), (74, 240), (54, 240), (54, 246)])
    sh.text(75.5, 193.6, "keel I2C, pins 10, 11", MIN_FONT, cls="ta")
    wire(sh, [(74, 240), (112, 240), (112, 246)])
    wire(sh, [(112, 240), (177, 240), (177, 246)])
    wire(sh, [(138, 224), (130, 224)])
    wire(sh, [(146, 232), (146, 236), (60, 236), (60, 232)])
    # bus table
    rows = [[b["bus"], b["type"], b["rate"], b["devices"]] for b in e["buses"]]
    y = sh.table(258, 16, [("Bus", 26, "l"), ("Type", 44, "l"), ("Rate", 34, "l"), ("Devices", 46, "l")], rows,
                 header=["Bus", "Type", "Rate", "Devices"], lead=1.12, pad=0.8)
    pm = rc["pin_map_rp2350_proposed"]
    pins = sorted(((v if isinstance(v, list) else [v]), k) for k, v in pm.items() if k != "basis")
    pin_txt = "; ".join("%s %s" % ("-".join(str(a) for a in (g[0], g[-1])) if len(g) > 1 else g[0], k.replace("_", " ")) for g, k in pins)
    notes = ["Processors: " + e["processor_count"], "Radio: " + e["radio"],
             "Charger: " + e["block_diagram"][0].split("; ")[-1] + ".",
             "Spine GPIO (RP2350, proposal, unverified against a layout): " + pin_txt + ".",
             "Spine rule: " + rc["rule"],
             "Bold black lines: data. Blue line: MOTOR_ENABLE safety line. Dashed: crest switch acts on supplies (sheet 10). Power is on sheet 08."]
    y += 4
    for n in notes:
        y = sh.mtext(258, y + 1, n, 150) + 0.5
    sh.layout_end = y
    return [sh]
