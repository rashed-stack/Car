"""Sheet 04: core internal layout, centre-plane section and two plan sections."""
from .draft import Sheet, View, V, S, LAYOUT, MIN_FONT, tw
from .partview import PARTS, draw_parts, draw_cut, centre
from .s02_exploded import spaced

CUT_KINDS = ("printed", "machined", "moulded", "soft")
SIDE_LABELS = [  # (cad part, label, side)
    ("mic_array", "Microphone array", "L"),
    ("camera_module", "Camera lens head", "L"),
    ("eye_module_right", "Right eye module", "L"),
    ("servo_H3_head_roll", "H3 head roll servo", "L"),
    ("servo_H2_head_pitch", "H2 head pitch servo", "L"),
    ("servo_H1_head_yaw", "H1 head yaw servo", "L"),
    ("servo_N2_neck_elbow", "N2 elbow servo", "L"),
    ("servo_N1_neck_base", "N1 neck base servo", "L"),
    ("depth_sensor", "Depth sensor", "L"),
    ("spine_controller_imu", "Spine + IMU", "L"),
    ("keel_plate_core", "Keel plate, core", "L"),
    ("crest_lever_assembly", "Crest lever, switches", "R"),
    ("usb_hub_head", "Head USB hub, right wall", "R"),
    ("amplifier", "Amplifier, right wall", "R"),
    ("speaker_driver", "Speaker driver 40 mm", "R"),
    ("head_frame_speaker_chamber", "Speaker chamber, rear of head", "R"),
    ("servo_T1_tail", "T1 tail servo", "R"),
    ("stop_button_power_usbc", "Stop button, power, USB-C", "R"),
    ("power_board", "Power board", "R"),
    ("fan_and_duct", "Fan and duct", "R"),
    ("compute_pi5", "Computer (Raspberry Pi 5)", "R"),
    ("keel_connector_core", "Keel connector", "R"),
]


def build():
    sh = Sheet("04", "Core internal layout", "1:2")
    cad = PARTS()
    k = 0.5
    sv = View("side_left", 136, 174, k)
    # side section: parts that reach the far half (y <= 0); exterior shells cut
    names = [n for n, r in cad.items() if r["bbox_mm"]["min"][1] < 0.5 and r["kind"] not in ("visual",)]
    full = [n for n in names if cad[n]["kind"] not in CUT_KINDS or cad[n]["exterior"] is False and cad[n]["kind"] == "printed" and False]
    cut = [n for n in names if cad[n]["kind"] in CUT_KINDS and cad[n]["kind"] != "soft"]
    glide = [n for n in full if cad[n]["assembly"] == "glide"]
    core_full = [n for n in full if n not in glide]
    draw_parts(sh, sv, glide, ghost=True)
    draw_cut(sh, sv, cut)
    draw_parts(sh, sv, core_full)
    sh.line(sv((140, 0, 0))[0], sv.oy, sv((-140, 0, 0))[0], sv.oy, "thin")
    # trunk cable path (no solid in the CAD): torso connector -> collar -> elbow -> wrist -> head hub
    J = {j["name"]: j["origin_mm"] for j in S["joints"]}
    path = [(-20, 0, 104), (30, 0, 112), J["N1_neck_base_pitch"], J["N2_neck_elbow_pitch"], J["H1_head_yaw"], (20, 0, 248), centre("usb_hub_head")]
    pts = [sv(p) for p in path]
    sh.pline(pts, "accd")
    # plan section lines
    zc = LAYOUT["plan_section_z_mm"]
    for key, lab in (("torso", "A"), ("head", "B")):
        y = sv((0, 0, zc[key]))[1]
        x0, x1 = sv((150, 0, 0))[0], sv((-150, 0, 0))[0]
        sh.line(x0, y, x0 + 8, y, "thick"); sh.line(x1 - 8, y, x1, y, "thick")
        sh.line(x0 + 8, y, x1 - 8, y, "ctr")
        for x in (x0 + 3, x1 - 3):
            sh.line(x, y, x, y + 5, "thick"); sh.arrow(x, y + 7, 1.5708, cls="k", ln=2.5, wd=1.2)
            sh.text(x + (-3 if x < sv.ox else 3), y - 1.5, lab, 4.5, "middle", bold=True)
    # labels
    pts = []
    for n, lab, side in SIDE_LABELS:
        c = centre(n)
        x, y = sv((c[0], 0, c[2]))
        pts.append((y, x, lab, side))
    xl, xr = sv((150, 0, 0))[0] - 4, sv((-140, 0, 0))[0] + 4
    for side, xb in (("L", xl), ("R", xr)):
        grp = sorted(p for p in pts if p[3] == side)
        ys = spaced([p[0] for p in grp], 24, 170, 7.0)
        for (y, x, lab, _), yb in zip(grp, ys):
            sh.leader(x, y, xb, yb, lab, anchor="end" if side == "L" else "start")
    tp = sv((26, 0, 160))
    sh.leader(tp[0], tp[1], xr, 17, None, dot=True,
              val=V('S["electronics"]["trunk_cable"]["count"]', "Trunk cable (dashed), {} wires"), anchor="start")
    sh.view_label(sv.ox, 186, "SECTION ON THE CENTRE PLANE (y = 0), FROM LEFT", "1:2. Shells, links and keel plates sectioned; purchased parts in full; Glide grey")
    # ---- plan A-A (torso) and B-B (head)
    ka = 0.5
    for key, lab, ox, oy, sel in (("torso", "A-A", 336, 66, lambda r: r["bbox_mm"]["min"][2] < zc["torso"] and r["bbox_mm"]["max"][2] <= 140 or r["name"] in ("torso_shell",)),
                                   ("head", "B-B", 336, 176, lambda r: (r["bbox_mm"]["min"][2] + r["bbox_mm"]["max"][2]) / 2 > 195 and r["bbox_mm"]["min"][2] < zc["head"])):
        tv = View("top", ox, oy, ka)
        sel_names = [n for n, r in cad.items() if sel(r) and r["kind"] != "visual"]
        z = zc[key]
        under = [n for n in sel_names if not (cad[n]["kind"] in CUT_KINDS and cad[n]["bbox_mm"]["max"][2] > z)]
        cuts = [n for n in sel_names if cad[n]["kind"] in CUT_KINDS and cad[n]["bbox_mm"]["max"][2] > z]
        gl = [n for n in under if cad[n]["assembly"] == "glide"]
        draw_parts(sh, tv, gl, ghost=True)
        draw_parts(sh, tv, [n for n in under if n not in gl])
        draw_cut(sh, tv, cuts, key)
        sh.view_label(ox, oy + (52 if key == "torso" else 40), "SECTION %s (z = %g)" % (lab, z), "1:2. Balloons are parts-list items (sheet 02)")
        item = {p["name"]: i + 1 for i, p in enumerate(S["parts"])}
        want = {"torso": ["compute_pi5", "power_board", "spine_controller_imu", "fan_and_duct", "servo_N1_neck_base", "servo_T1_tail",
                          "keel_connector_core", "stop_button_power_usbc", "depth_sensor", "torso_frame"],
                "head": ["speaker_driver", "head_frame_speaker_chamber", "amplifier", "usb_hub_head", "camera_module", "eye_module_left",
                         "eye_module_right", "servo_H3_head_roll", "servo_H2_head_pitch"]}[key]
        bal = []
        for n in want:
            c = centre(n)
            x, y = tv(c)
            bal.append((x, y, item[cad[n]["spec_part"]]))
        top = [b for b in bal if b[1] <= oy]
        bot = [b for b in bal if b[1] > oy]
        w = 72 if key == "torso" else 62
        for grp, yb in ((sorted(top), oy - (40 if key == "torso" else 34)), (sorted(bot), oy + (40 if key == "torso" else 32))):
            n = len(grp)
            for i, (x, y, it) in enumerate(grp):
                xb = ox - w + (2 * w) * (i + 0.5) / max(n, 1)
                sh.balloon(x, y, xb, yb, it)
    import json, os
    from .draft import CAD
    chk = {c["id"]: c for c in json.load(open(os.path.join(CAD, "out", "check-report.json")))["checks"]}
    ch = chk["speaker_chamber"]["data"]
    st = lambda i: chk[i]["status"]
    nsc = len(chk["interference_spec"]["data"])
    notes = ["Positions are spec part boxes as modelled in cad/. Fit from the CAD check (cad/out/check-report.json): unlisted overlaps %s; "
             "%d overlaps placed by the spec itself %s (proposals in review/body/SPEC_CHANGES_PROPOSED.md); internal parts inside their shells %s; "
             "head sweep %s; speaker chamber %g cc inside its walls, %g cc after the driver, against %g cc in the spec."
             % (st("interference_all"), nsc, st("interference_spec"), st("containment"), st("sweep_head"), ch["gross_cc"], ch["net_cc"], ch["spec_cc"]),
             "The camera is a split module: a 10 mm lens head behind the brow aperture and a USB bridge board on the left inner wall (off the centre plane, not shown). "
             "The amplifier and head USB hub stand on edge on the right inner wall.",
             "The trunk cable has no solid; its route (dashed) follows the spec text: through the collar, both clutches and the hollow H1 horn to the head hub."]
    y = 206
    for t in notes:
        y = sh.mtext(24, y, t, 190) + 1
    return [sh]
