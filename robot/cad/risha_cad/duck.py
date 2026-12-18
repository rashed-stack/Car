"""Duck core parts other than the torso shell: head, bill, eyes, crest, neck
links and sleeve, and the purchased parts of the head, neck and torso."""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
from shapely import affinity

from .core import *  # noqa: F401,F403
from . import kin
from .body import prism_poly_xz, prism_poly_xy, half_space_above, half_space_below, body_loft, BIG, B

HP = PARAMS["head"]
CP = PARAMS["crest"]
BP = PARAMS["bill"]
NK = PARAMS["neck"]
SB = PARAMS["servo_bosses"]


# ---------------------------------------------------------------------------
# generic purchased envelopes
# ---------------------------------------------------------------------------
def spec_box(name: str, grow: float = 0.0) -> cq.Shape:
    p = spec_part(name)
    return box_c(p["position_mm"], [v + 2 * grow for v in p["bbox_mm"]])


def envelope_part(name, colour, link, assembly, host=None, finish="matte", exterior=False, shape=None, extra=(), notes=()):
    p = spec_part(name)
    bodies = [Body(shape if shape is not None else spec_box(name), colour, "envelope", finish)] + list(extra)
    return Part(name, bodies, "purchased", link, assembly, spec_part=name, material=p["material"], exterior=exterior,
                host=host, fidelity="envelope", notes=list(notes))


def servo_part(name, jshort, boss_sense, link, assembly, host, flush=False) -> Part:
    """Servo as its spec box plus an output boss and horn on the joint axis.
    boss_sense +1 / -1 picks the end of the axis the horn is on.  flush=True
    draws a 0.5 mm marker only (used where the spec leaves no axial room)."""
    p = spec_part(name)
    j = jshort if isinstance(jshort, dict) else joint(jshort)
    model = j["actuator"]
    dims = SB.get(model, SB["Feetech STS3215 12 V"])
    lo, hi = part_extent(p)
    o = np.array(j["origin_mm"], float)
    a = np.array(j["axis"], float)
    a /= np.linalg.norm(a)
    # parameter range of the axis line inside the box
    s0, s1 = -1e9, 1e9
    for k in range(3):
        if abs(a[k]) < 1e-9:
            if not (lo[k] - 1e-6 <= o[k] <= hi[k] + 1e-6):
                s0, s1 = 1, -1
        else:
            t0, t1 = (lo[k] - o[k]) / a[k], (hi[k] - o[k]) / a[k]
            s0, s1 = max(s0, min(t0, t1)), min(s1, max(t0, t1))
    notes = ["%s envelope %s at the spec position; boss and horn sizes nominal (unverified)" % (model, "x".join(str(v) for v in p["bbox_mm"]))]
    if s0 > s1:
        log(name, "servo boss", "note", "joint axis does not pass through the servo box; boss drawn at the joint origin")
        notes.append("joint axis misses the servo box")
        s_exit = 0.0
    else:
        s_exit = s1 if boss_sense > 0 else s0
    d = a * boss_sense
    base = o + a * s_exit
    col = "servo" if "STS" in model else "servo_small"
    bodies = [Body(spec_box(name), col, "body")]
    if flush:
        bodies.append(Body(cyl(base, d, dims["boss_r"], 0.5), "metal", "output marker", "metal"))
        notes.append("the spec boxes leave no axial room for a horn here; a 0.5 mm marker shows the output face")
    else:
        bodies.append(Body(cyl(base, d, dims["boss_r"], dims["boss_h"] + dims["horn_h"]), "metal", "output boss", "metal"))
        bodies.append(Body(cyl(base + d * 0.6, d, dims["horn_r"], dims["horn_h"]), "metal", "horn", "metal"))
        if "STS" in model:  # idler on the far side
            far = o + a * (s0 if boss_sense > 0 else s1)
            bodies.append(Body(cyl(far, -d, dims["boss_r"], 2.0), "metal", "idler", "metal"))
    return Part(name, bodies, "purchased", link, assembly, spec_part=name, material=p["material"], host=host, fidelity="envelope", notes=notes)


# ---------------------------------------------------------------------------
# head
# ---------------------------------------------------------------------------
def eye_frames() -> dict:
    out = {}
    for side, sgn in (("left", 1.0), ("right", -1.0)):
        d = next(x for x in SPEC["displays"] if x["name"] == "eye_" + side)
        nums = [float(v) for v in re.findall(r"\d+\.?\d*", d["axis"])]
        az, el = nums[0] * RAD, nums[1] * RAD
        n = np.array([math.cos(el) * math.cos(az), sgn * math.cos(el) * math.sin(az), math.sin(el)])
        dome_d = float(re.findall(r"\d+\.?\d*", d["cover"])[0])
        out[side] = (np.array(d["position_mm"], float), n, dome_d / 2.0)
    return out


def crest_geometry():
    """Blade outline in world x-z at the three detents, and the pocket outlines."""
    j = joint("C1")
    piv = np.array([j["origin_mm"][0], j["origin_mm"][2]])
    bl = j.get("blade_mm", {})
    L = bl.get("length_pivot_to_tip", CP["length"])
    hr = bl.get("height_root", CP["height_root"])
    ht = bl.get("height_tip", CP["height_tip"])
    prof = Polygon([(-6, -3), (-3, 1.6), (6, 2.0), (L - 8, 1.2), (L, 0.0), (L - 1, -ht), (L * 0.55, -0.62 * hr), (7, -hr), (-3, -0.75 * hr), (-7, -8)])
    prof = prof.buffer(-1.6, 16).buffer(1.6, 16)
    up = max(j["range_deg"])

    def placed(beta_deg):
        b = beta_deg * RAD
        # xi axis (-cos b, sin b), eta axis (sin b, cos b)
        return affinity.affine_transform(prof, [-math.cos(b), math.sin(b), math.sin(b), math.cos(b), piv[0], piv[1]])

    if "crown_reference_deg_below_horizontal" in j:
        # revision B: the crown reference line is stated in the spec
        offset = float(j["crown_reference_deg_below_horizontal"])
        beta_up = up - offset
    else:
        z_tip = float(re.findall(r"tip at (\d+\.?\d*)", landmark("Crest")["z"])[0])
        lo, hi = -30.0, 80.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if placed(mid).bounds[3] < z_tip:
                lo = mid
            else:
                hi = mid
        beta_up = 0.5 * (lo + hi)
        offset = up - beta_up          # crown reference line slopes this far below horizontal
    detents = sorted(set([min(j["range_deg"]), 35.0, up]))
    sweep = unary_union([placed(q - offset) for q in np.arange(min(j["range_deg"]), up + 0.01, 2.5)])
    return {"pivot": piv, "placed": placed, "length": L, "height_root": hr, "offset_deg": offset, "beta_up": beta_up, "sweep": sweep, "detents": detents}


def build_head(ctx) -> list[Part]:
    parts = []
    sp = spec_part("head_shell")
    c0 = sp["position_mm"]
    a, b, c = [v / 2.0 for v in sp["bbox_mm"]]
    t, k = HP["wall"], HP["egg_asymmetry"]
    ex = HP["section_exponent"]
    E = egg(c0, a, b, c, k, exponent=ex)
    Ei = egg(c0, a - t, b - t, c - t, k, exponent=ex)
    ctx["head_egg"], ctx["head_egg_inner"] = E, Ei
    name = "head_shell"
    eyes = eye_frames()
    ctx["eyes"] = eyes
    Rt, Rb, Rs, dep = HP["eye_turret_radius"], HP["eye_bore_radius"], HP["eye_socket_radius"], HP["eye_turret_depth"]
    turrets, wells, sockets, bores = [], [], [], []
    for side, (pc, n, rd) in eyes.items():
        turrets.append(cyl(pc - n * dep, n, Rt, dep))
        wells.append(cyl(pc, n, Rs + t, 40.0))
        sockets.append(cyl(pc, n, Rs, 40.0))
        bores.append(cyl(pc - n * 40.0, n, Rb, 40.01))
    outer = fuse(name, E, *turrets, op="outer with eye turrets")
    ctx["head_outer"] = outer
    # The inward ends of the eye turrets are trimmed where the spec places head contents inside them (the H3 servo
    # and the microphone board), with HP["turret_trim_clearance"] all round. Only the turrets are trimmed: where a
    # spec part runs into the crown wall or the crest pocket wall, the shell is left as it is and check.py reports it.
    _tc = HP.get("turret_trim_clearance", 0.5)
    _mp = spec_part("mic_array")
    _keep = [spec_box("servo_H3_head_roll", _tc),
             cyl((_mp["position_mm"][0], _mp["position_mm"][1], _mp["position_mm"][2] - _mp["bbox_mm"][2] / 2 - _tc), (0, 0, 1),
                 _mp["bbox_mm"][0] / 2 + _tc, _mp["bbox_mm"][2] + 2 * _tc)]
    turrets_in = [cut(name, q, *_keep, op="turret trimmed for the H3 servo and microphone board") for q in turrets]

    # bill (fixed) and crest pocket tools
    bill_parts, bill = build_bill(ctx)
    cg = crest_geometry()
    ctx["crest"] = cg
    th = CP["thickness"] / 2 + CP["pocket_clearance"]
    tool = prism_poly_xz(cg["sweep"].buffer(CP["pocket_clearance"], 8), -th, th, tol=0.1)
    grown = prism_poly_xz(cg["sweep"].buffer(CP["pocket_clearance"] + CP["pocket_wall"], 8), -th - CP["pocket_wall"], th + CP["pocket_wall"], tol=0.1)
    ctx["crest_tool"] = tool

    # cavity keeps a wall round the eye turrets, the eye wells and the crest pocket
    cavity = Ei
    for tl, lab in [(q, "turret") for q in turrets_in] + [(q, "eye well") for q in wells] + [(grown, "crest pocket wall")]:
        cavity = cut(name, cavity, tl, op="cavity less " + lab)
    shell = cut(name, outer, cavity, op="hollow")
    for tl, lab in [(q, "eye socket") for q in sockets] + [(q, "eye bore") for q in bores] + [(bill, "bill socket"), (tool, "crest pocket")]:
        shell = cut(name, shell, tl, op=lab)

    # neck opening: neck top swept over the stated share of H2 and H3
    h2, h3, h1 = joint("H2"), joint("H3"), joint("H1")
    ax = np.array(h1["axis"], float)
    zero_dir = math.degrees(math.atan2(-ax[2], -ax[0]))
    _mg = HP.get("neck_opening_margin_deg", 0.0)      # revision C (mech lane): cut for the joint ranges plus this margin
    # revision C (mech lane): centre the swept neck top on the H1 axis, not on the H2 pivot (they are 4 mm apart once
    # the H2 axis moves aft), so the neck top turned on H1 stays inside the opening and the chamber keep-out
    _off = 0.0
    if HP.get("neck_opening_on_h1_axis", False):
        _u0 = np.array([math.cos(math.radians(zero_dir)), math.sin(math.radians(zero_dir))])
        _v0 = np.array([-_u0[1], _u0[0]])
        _off = float(np.dot(np.array([h1["origin_mm"][0] - h2["origin_mm"][0], h1["origin_mm"][2] - h2["origin_mm"][2]]), _v0))
    _m2 = max(abs(v) for v in h2["range_deg"]) + _mg
    q0, q1 = -_m2, _m2
    poly = swept_rect_polygon((h2["origin_mm"][0], h2["origin_mm"][2]), list(np.arange(q0, q1 + 0.01, 2.5)), HP["neck_opening_radius"], 4.0, 80.0, zero_dir_deg=zero_dir, offset=_off)
    base_tool = prism_poly_xz(poly, -HP["neck_opening_radius"], HP["neck_opening_radius"], tol=0.1)
    _m3 = max(abs(v) for v in h3["range_deg"]) + _mg
    r0, r1 = -_m3, _m3
    _rolls = (r0, 0.0, r1) if not _mg else (r0, r0 / 2.0, 0.0, r1 / 2.0, r1)
    clamp = half_space_below(HP["neck_opening_max_z"])
    tools = []
    for r in _rolls:
        tl = common(name, rot_shape(base_tool, h3["axis"], h3["origin_mm"], r), clamp, op="neck opening tool")
        if tl is not None:
            tools.append(tl)
    # revision B: the same sweep, unclamped and 1.5 mm larger, is the neck keep-out that the speaker chamber is cut to
    _kr = HP["neck_opening_radius"] + HP.get("chamber_neck_clearance", 1.5)
    _kpoly = swept_rect_polygon((h2["origin_mm"][0], h2["origin_mm"][2]), list(np.arange(q0, q1 + 0.01, 2.5)), _kr, 4.0, 80.0, zero_dir_deg=zero_dir, offset=_off)
    _kbase = prism_poly_xz(_kpoly, -_kr, _kr, tol=0.1)
    ctx["neck_keepout"] = [rot_shape(_kbase, h3["axis"], h3["origin_mm"], r) for r in _rolls]
    closed = shell
    for i, tl in enumerate(tools):
        shell = cut(name, shell, tl, op="neck opening %d" % i)
    # knit chin gaiter: the shell material removed by the opening, as a soft part
    gbits = [g for g in (common("chin_gaiter", closed, tl, op="gaiter patch") for tl in tools) if g is not None]
    if gbits:
        g = fuse("chin_gaiter", *gbits) if len(gbits) > 1 else gbits[0]
        parts.append(Part("chin_gaiter", [Body(g, "Oat", finish="soft")], "soft", "head", "core", spec_part="neck_sleeve", material="Knit and foam",
                          exterior=True, fidelity="shaped",
                          notes=["stretch-knit skirt that closes the neck opening in the lower head shell; drawn as the removed shell patch. It is the top of the neck sleeve"]))

    # grille, microphone ports, camera aperture
    cuts = []
    gx, gy, gz = next(q["position_mm"] for q in SPEC["controls_and_ports"] if q["item"] == "Speaker grille")
    pitch, rr = HP["grille_pitch"], 15.0
    for i in range(-4, 5):
        for jx in range(-4, 5):
            y = (i + 0.5 * (jx % 2)) * pitch
            z = jx * pitch * 0.866
            if math.hypot(y, z) <= rr - HP["grille_holes_d"] / 2:
                cuts.append(cyl((gx - 14, gy + y, gz + z), (1, 0, 0), HP["grille_holes_d"] / 2, 26))
    mic = next(q for q in SPEC["sensors"] if q["name"] == "microphones_x4")
    mr = float(re.findall(r"(\d+\.?\d*) mm radius", mic["note"])[0])
    for ang in (45, 135, 225, 315):
        cuts.append(cyl((mic["position_mm"][0] + mr * math.cos(ang * RAD), mr * math.sin(ang * RAD), mic["position_mm"][2] - 12), (0, 0, 1), HP["mic_port_d"] / 2, 30))
    cam = next(q for q in SPEC["sensors"] if q["name"] == "camera")
    cuts.append(cyl((cam["position_mm"][0] - 8, 0, cam["position_mm"][2] - 1.5), (1, 0, 0.12), HP["camera_aperture_d"] / 2, 30))
    # bore for the crest pivot pin through the crest pocket walls (the pin turns in these bores)
    _pj = joint("C1")["origin_mm"]
    cuts.append(cyl_c(_pj, (0, 1, 0), 1.5 + CP.get("pin_bore_clearance", 0.1), 11.0 + 2 * CP.get("pin_bore_clearance", 0.1)))
    shell = cut(name, shell, *cuts, op="grille, mic ports, camera aperture, crest pin bore")
    ctx["head_shell_full"] = shell

    zs = HP["split_z"]
    upper = cut(name, shell, half_space_below(zs), op="split upper")
    lower = cut(name, shell, half_space_above(zs), op="split lower")
    method = "outer egg minus inner egg with every semi-axis reduced %.1f mm" % t
    for nm, sh, note in (("head_shell_upper", upper, "crown half: microphone ports, crest pocket, camera aperture, upper halves of the eye turrets, grille and bill socket"),
                         ("head_shell_lower", lower, "chin half: neck opening, lower halves of the eye turrets, grille and bill socket")):
        nsol = len(solids_of(sh))
        parts.append(Part(nm, [Body(sh, "Limestone", finish="matte")], "printed", "head", "core", spec_part="head_shell", material="PETG",
                          exterior=True, wall_mm=t, shell_method=method, printable=True,
                          notes=[note, "split from the lower/upper shell at z = %.0f" % zs] + (["%d separate solids after the cuts" % nsol] if nsol > 1 else [])))
    parts += bill_parts

    # eye domes and modules
    for side, (pc, n, rd) in eyes.items():
        hd = HP["dome_height"]
        R = (rd * rd + hd * hd) / (2 * hd)
        cap = common("eye_dome_" + side, sphere(pc - n * (R - hd), R), cyl(pc, n, rd, hd + 1.0))
        parts.append(Part("eye_dome_" + side, [Body(cap, "Gloss black", finish="glass")], "moulded", "head", "core", spec_part="eye_module_" + side,
                          material="PC", exterior=True, wall_mm=2.0, fidelity="shaped",
                          notes=["40 mm smoked dome drawn as a solid cap %.0f mm high; real part is a 2 mm PC dome" % hd]))
        pcb = cyl(pc - n * 11.0, n, Rb - 0.5, 9.0)
        face = cyl(pc - n * 2.0, n, Rb - 1.0, 1.0)
        ring = cut("eye_module_" + side, cyl(pc - n * 1.0, n, 9.5, 0.4), cyl(pc - n * 1.5, n, 7.6, 2.0))
        hl = cyl(pc - n * 1.0 + np.array([0.0, 0.0, 4.0]) + np.cross(n, [0, 0, 1]) * 2.5, n, 1.5, 0.6)  # rev B: 1.5 x 0.6 (1.6 x 0.5 did not survive STEP rounding)
        parts.append(Part("eye_module_" + side, [Body(pcb, "pcb_dark", "board and panel"), Body(face, "lens", "display face", "gloss"),
                                                Body(ring, "Amber", "iris ring (display image)", "light"), Body(hl, "white_led", "highlight (display image)", "light")],
                          "purchased", "head", "core", spec_part="eye_module_" + side, material=spec_part("eye_module_" + side)["material"],
                          exterior=True, host="head", fidelity="envelope",
                          notes=["round display module on the eye axis; the spec box is the extent of the tilted module"]))

    # crest blade and lever housing
    bt = joint("C1").get("blade_mm", {}).get("thickness", CP["thickness"])
    blade = prism_poly_xz(cg["placed"](cg["beta_up"]), -bt / 2, bt / 2, tol=0.05)
    pj = joint("C1")["origin_mm"]
    pin = cyl_c(pj, (0, 1, 0), 1.5, 11.0)
    parts.append(Part("crest_blade", [Body(blade, "Saffron", "blade", "satin"), Body(pin, "steel", "pivot pin", "metal")], "printed", "crest", "core",
                      spec_part="crest_lever_assembly", material="TPU 95A", exterior=True, printable=True,
                      notes=["prototype blade printed in TPU in place of the silicone part; drawn at the 65 degree (up) detent",
                             "crown reference line %.1f deg below horizontal (spec C1); blade %.0f long, %.0f tall at the root" % (cg["offset_deg"], cg["length"], cg["height_root"])]))
    housing = common("crest_lever_assembly", spec_box("crest_lever_assembly"), Ei)
    if housing is not None:
        housing = cut("crest_lever_assembly", housing, grown, op="pocket relief")
        parts.append(Part("crest_lever_assembly", [Body(biggest_solid(housing), "frame", "cam housing")], "purchased", "head", "core",
                          spec_part="crest_lever_assembly", material=spec_part("crest_lever_assembly")["material"], host="head", fidelity="envelope",
                          notes=["spec box clipped to the inside of the head and relieved for the blade pocket; cam, detent and switches not detailed"]))

    # speaker chamber (printed) and driver
    nm = "head_frame_speaker_chamber"
    wall = 1.6
    region = common(nm, spec_box(nm), Ei)
    inner_region = common(nm, spec_box(nm, -wall), egg(c0, a - t - wall, b - t - wall, c - t - wall, k, exponent=ex))
    if ctx.get("neck_keepout"):
        region = cut(nm, region, *ctx["neck_keepout"], op="neck keep-out")
        grown_ko = [rot_shape(prism_poly_xz(Polygon(), 0, 1), (1, 0, 0), (0, 0, 0), 0)] if False else None
        inner_region = cut(nm, inner_region, *[q for q in ctx["neck_keepout"]], op="neck keep-out (inner)")
        inner_region = biggest_solid(inner_region)
        region = biggest_solid(region)
    drv = spec_part("speaker_driver")
    dpos = drv["position_mm"]
    drv_r = drv["bbox_mm"][1] / 2.0
    driver = cyl((dpos[0] - drv["bbox_mm"][0] / 2.0, dpos[1], dpos[2]), (1, 0, 0), drv_r, drv["bbox_mm"][0])
    if region is not None and inner_region is not None:
        ctx["chamber_gross_cc"] = inner_region.Volume() / 1000.0
        dv = common(nm, driver, inner_region, op="driver inside chamber")
        ctx["chamber_net_cc"] = (inner_region.Volume() - (dv.Volume() if dv is not None else 0.0)) / 1000.0
        cav = cut(nm, inner_region, prism_poly_xz(cg["sweep"].buffer(CP["pocket_clearance"] + 2 * CP["pocket_wall"], 8), -th - 2 * CP["pocket_wall"], th + 2 * CP["pocket_wall"], tol=0.1), op="cavity less pocket wall")
        ch = cut(nm, region, cav, op="hollow")
        ch = cut(nm, ch, cyl((dpos[0] - 40, dpos[1], dpos[2]), (1, 0, 0), drv_r - 2.0, 40.0), op="driver opening")
        ch = cut(nm, ch, grown, op="crest pocket relief")
        ch = biggest_solid(ch)
        parts.append(Part(nm, [Body(ch, "frame")], "printed", "head", "core", spec_part=nm, material="PETG", host="head", wall_mm=wall,
                          shell_method="spec box clipped to the head interior, hollowed %.1f mm" % wall, printable=True,
                          notes=["rear compartment; internal volume %.1f cc gross, %.1f cc after the driver (spec: 60 cc)" % (ctx["chamber_gross_cc"], ctx["chamber_net_cc"]),
                                 "eye-module and board mounts of the inner frame are not detailed"]))
    parts.append(envelope_part("speaker_driver", "speaker", "head", "core", host="head", shape=driver, notes=["40 mm driver drawn as a cylinder on the x axis"]))

    # boards and sensors in the head
    mp = spec_part("mic_array")
    mic_disc = cyl((mp["position_mm"][0], mp["position_mm"][1], mp["position_mm"][2] - mp["bbox_mm"][2] / 2), (0, 0, 1), mp["bbox_mm"][0] / 2, mp["bbox_mm"][2])
    parts.append(envelope_part("mic_array", "pcb", "head", "core", host="head", shape=mic_disc, notes=["round board drawn as a disc of the spec diameter and height"]))
    parts.append(envelope_part("amplifier", "pcb", "head", "core", host="head"))
    parts.append(envelope_part("usb_hub_head", "pcb", "head", "core", host="head"))
    cp_ = spec_part("camera_module")
    lens = cyl((cp_["position_mm"][0] + cp_["bbox_mm"][0] / 2, 0, cam["position_mm"][2]), (1, 0, 0), 4.0, 2.0)
    parts.append(envelope_part("camera_module", "pcb", "head", "core", host="head", extra=[Body(lens, "lens", "lens", "gloss")]))
    if any(q["name"] == "camera_bridge_board" for q in SPEC["parts"]):
        parts.append(envelope_part("camera_bridge_board", "pcb", "head", "core", host="head", notes=["USB bridge board of the split camera, on the left inner wall"]))
    parts.append(servo_part("servo_H3_head_roll", "H3", -1, "head", "core", "head", flush=False))
    return parts


def build_bill(ctx):
    name = "bill"
    lx = lm_range("Bill", "x")
    lz = lm_range("Bill", "z")
    ly = [float(v) for v in re.findall(r"\d+\.?\d*", landmark("Bill")["y"])]
    x0, xr, xt = BP["root_x"], lx[0], lx[1]
    r = BP["plan_tip_corner_radius"]
    z0, z1 = lz
    tt = BP["thickness_tip"]
    from scipy.interpolate import PchipInterpolator
    zt = PchipInterpolator([x0, xr, xr + 0.3 * (xt - xr), xr + 0.65 * (xt - xr), xt], [z1, z1, z1 - 1.7, z1 - 4.5, z0 + 2.0 + tt])
    zb = PchipInterpolator([x0, xr, xr + 0.65 * (xt - xr), xt], [z0, z0, z0 + 0.6, z0 + 2.0])
    st = []
    for x in (x0, xr - 6, xr, xr + 8, xr + 16, xr + 22, xr + 27, xr + 31, xr + 34.5, xr + 37, xr + 38.6, xr + 39.5, xt):
        w = ly[0] + (ly[1] - ly[0]) * max(x - xr, 0.0) / (xt - xr)
        w = end_round(x, xt, r, w)
        top, bot = float(zt(x)), float(zb(x))
        h = end_round(x, xt, BP["edge_fillet"], (top - bot) / 2)
        st.append((x, w, (top + bot) / 2 + h, (top + bot) / 2 - h))
    s = station_loft(name, st, exponent=3.4)
    xs = BP["tip_split_x"]
    core = cut(name, s, box(xs, BIG, -BIG, BIG, -BIG, BIG), op="split core")
    tip = cut(name, s, box(-BIG, xs, -BIG, BIG, -BIG, BIG), op="split tip")
    parts = [Part("bill_core", [Body(core, "Saffron", finish="satin")], "printed", "head", "core", spec_part="bill", material="PETG", exterior=True, printable=True,
                  notes=["root runs %.0f mm into the head front" % (xr - x0)]),
             Part("bill_tip", [Body(tip, "Saffron", finish="soft")], "printed", "head", "core", spec_part="bill", material="TPU 95A", exterior=True, printable=True,
                  notes=["soft tip, last %.0f mm" % (xt - xs)])]
    return parts, s


# ---------------------------------------------------------------------------
# neck
# ---------------------------------------------------------------------------
def _frame2(Pa, Pb):
    d = np.array([Pb[0] - Pa[0], Pb[2] - Pa[2]], float)
    L = float(np.linalg.norm(d))
    u = d / L
    v = np.array([u[1], -u[0]])
    return u, v, L


def build_neck(ctx) -> list[Part]:
    parts = []
    P1 = np.array(joint("N1")["origin_mm"], float)
    P2 = np.array(joint("N2")["origin_mm"], float)
    P3 = np.array(joint("H1")["origin_mm"], float)
    u1, v1, L1 = _frame2(P1, P2)
    u2, v2, L2 = _frame2(P2, P3)
    ey0, ey1 = NK["ear_y"]
    er, hw, s0, pc = NK["ear_radius"], NK["body_half_width"], NK["body_start_from_pivot"], NK["pocket_clearance"]

    def pt(P, u, v, s, x):
        return (P[0] + u[0] * s + v[0] * x, P[2] + u[1] * s + v[1] * x)

    def ears(P, u, v, length):
        prof = Polygon(stadium_pts((P[0], P[2]), pt(P, u, v, length, 0), er, er - 2.0))
        e = prism_poly_xz(prof, ey0, ey1)
        return [e, mirror_y(e)]

    def through_pocket(name):
        p = spec_part(name)
        lo, hi = part_extent(p)
        return box(lo[0] - pc, hi[0] + pc, -40, 40, lo[2] - pc, hi[2] + pc)

    # lower link
    name = "neck_lower_link"
    hd = NK["lower_body_half_depth"]
    prof = Polygon([pt(P1, u1, v1, s0, -hd), pt(P1, u1, v1, s0, hd), pt(P1, u1, v1, L1 + 12, hd), pt(P1, u1, v1, L1 + 12, -hd)])
    from shapely.geometry import Point as _Pt
    prof = prof.intersection(sbox(-200, 0, 200, P2[2])).union(prof.intersection(_Pt(P2[0], P2[2]).buffer(NK.get("lower_top_radius", 15.5), 32)))
    s = fuse(name, prism_poly_xz(prof, -hw, hw), *ears(P1, u1, v1, s0 + 9.0), op="ears")
    s = cut(name, s, through_pocket("servo_N2_neck_elbow"), cyl_c(P1, (0, 1, 0), 4.6, 60), op="servo pocket and pivot bore")
    parts.append(Part(name, [Body(biggest_solid(s), "frame")], "printed", "neck_lower", "core", spec_part=name, material="PETG", printable=True,
                      notes=["ears straddle the N1 servo (44 wide); 36 wide cage around the N2 servo; clutch K1 not detailed"]))
    parts.append(servo_part("servo_N2_neck_elbow", "N2", +1, "neck_lower", "core", None))

    # upper link
    name = "neck_upper_link"
    hd = NK["upper_body_half_depth"]
    _h1lo, _h1hi = part_extent(spec_part("servo_H1_head_yaw"))
    top = (_h1hi[2] - 0.5 - P2[2]) / u2[1]   # link clamps the H1 servo up to 0.5 mm below its top face
    prof = Polygon([pt(P2, u2, v2, s0, -hd), pt(P2, u2, v2, s0, hd), pt(P2, u2, v2, top, hd), pt(P2, u2, v2, top, -hd)])
    # Revision C (mech lane, P2): the ears that carry the N2 pivot overlap the link body by upper_ear_overlap mm (was
    # 6 mm); their upper ends stood 4 mm proud of the body at the sides and met the speaker driver with the head
    # turned and pitched up
    s = fuse(name, prism_poly_xz(prof, -hw, hw), *ears(P2, u2, v2, s0 + NK.get("upper_ear_overlap", 6.0)), op="ears")
    # Revision C (mech lane, local walls under 0.8 mm): the link leans 12 degrees but the H1 servo pocket is upright, so
    # the rear wall tapered to nothing at the top and a wedge under the pocket floor was 0.3 mm thick. The rear wall is
    # now an upright plate of upper_rear_wall mm behind the pocket and the wedge under the pocket floor is removed.
    _rw = NK.get("upper_rear_wall", 0.0)
    if _rw:
        _l, _h = part_extent(spec_part("servo_H1_head_yaw"))
        _ztop = _h[2] - NK.get("upper_rear_wall_top_below_servo_top", 0.5)
        s = cut(name, s, box(_l[0] - pc - 8.0, _l[0] - pc + 0.5, -hw - 1, hw + 1, _ztop, _h[2] + 10.0), op="rear wedge above the wall top")
        s = fuse(name, s, box(_l[0] - pc - _rw, _l[0] - pc + 0.5, -hw, hw, _l[2] - pc - 1.0, _ztop), op="upright rear wall")
    s = cut(name, s, through_pocket("servo_H1_head_yaw"), cyl_c(P2, (0, 1, 0), 4.6, 60), op="servo pocket and pivot bore")
    if _rw:
        s = cut(name, s, box(_l[0] - pc, _h[0] + pc, -(ey0 - 0.01), ey0 - 0.01, _l[2] - pc - 12.0, _l[2] - pc), op="wedge under the pocket floor")
    # Revision C (mech lane, P2 margin): 45 degree chamfer on the top front edge, so the link clears the H3 servo with
    # the head pitched down and rolled 2 degrees beyond the joint limits
    _ch = NK.get("upper_top_front_chamfer", 0.0)
    if _ch:
        _tri = Polygon([pt(P2, u2, v2, top - _ch, hd + 2.0), pt(P2, u2, v2, top + 2.0, hd + 2.0), pt(P2, u2, v2, top + 2.0, hd - _ch)])
        s = cut(name, s, prism_poly_xz(_tri, -40, 40), op="top front chamfer")
    sol = sorted(solids_of(s), key=lambda q: -q.Volume())
    # The servo pocket cuts through the top of the link profile and leaves a loose 2 mm wafer above the H1 servo
    # (it touches nothing). It is not part of the design: only the link body is kept.
    dropped = sol[1:]
    parts.append(Part(name, [Body(sol[0], "frame")], "printed", "neck_upper", "core", spec_part=name, material="PETG", printable=True,
                      notes=["ears straddle the N2 servo; the side walls clamp the H1 servo; clutch K2 not detailed; one solid"]))
    parts.append(servo_part("servo_H1_head_yaw", "H1", +1, "neck_upper", "core", None, flush=False))

    # wrist bracket and H2 servo
    lo, hi = part_extent(spec_part("servo_H2_head_pitch"))
    # Horn plate under the H2 servo and one rear cheek. The plate stops short of the servo's front end
    # (params neck.wrist_plate_front_x) so that the bracket stays clear of the H3 output boss over the whole H2 range;
    # revision B's front cheek ran into that boss (check.py head sweep).
    xf = NK.get("wrist_plate_front_x", hi[0] - 5.0)
    plate = box(lo[0] - 2, xf, lo[1], hi[1], lo[2] - 2.0, lo[2])
    ch1 = box(lo[0] - 2, lo[0] - 0.2, lo[1], hi[1], lo[2] - 2.0, lo[2] + 13.5)
    wb = fuse("wrist_bracket", plate, ch1)
    parts.append(Part("wrist_bracket", [Body(wb, "frame")], "printed", "wrist", "core", spec_part="neck_upper_link", material="PETG", printable=True,
                      fidelity="placeholder", notes=["horn plate under the H2 servo (ends at x = %.1f, clear of the H3 boss) and one rear cheek; placeholder geometry" % xf]))
    parts.append(servo_part("servo_H2_head_pitch", "H2", +1, "wrist", "core", None))

    # head cradle (H2 output to the H3 horn)
    h2 = joint("H2")["origin_mm"]
    h3lo, h3hi = part_extent(spec_part("servo_H3_head_roll"))
    arm = Polygon(stadium_pts((h2[0], h2[2]), (h3lo[0] + 1.0, h2[2]), 8.0, 4.5))
    a1 = prism_poly_xz(arm, hi[1] + 0.2, hi[1] + 2.7)
    bar = box(h3lo[0], h3lo[0] + 2.0, -(hi[1] + 2.7), hi[1] + 2.7, h2[2] - 4.5, h2[2] + 4.5)
    cr = fuse("head_cradle", a1, mirror_y(a1), bar)
    parts.append(Part("head_cradle", [Body(cr, "frame")], "printed", "head_cradle", "core", spec_part=None, material="PETG", printable=True,
                      fidelity="placeholder", notes=["yoke from the H2 horn and idler to the H3 horn; placeholder geometry; the spec has no part row for it"]))

    # knit sleeve: two tapered tubes that overlap in a foam ball at the elbow
    rx = NK["sleeve_radius_x"]
    sl = spec_part("neck_sleeve")
    z_lo = sl["position_mm"][2] - sl["bbox_mm"][2] / 2
    z_hi = sl["position_mm"][2] + sl["bbox_mm"][2] / 2
    d1 = np.array([u1[0], 0, u1[1]])
    d2 = np.array([u2[0], 0, u2[1]])
    b1 = P1 + d1 * ((z_lo - P1[2]) / d1[2])
    low = cq.Solid.makeCone(rx + 1.5, rx + 0.5, float(np.linalg.norm(P2 - b1)), V(*b1), V(*d1))
    ball = sphere(P2, rx + 0.5)
    upl = (z_hi - P2[2]) / d2[2]
    upp = cq.Solid.makeCone(rx + 0.5, rx - 1.0, upl, V(*P2), V(*d2))
    lows = fuse("neck_sleeve_lower", low, ball)
    upps = fuse("neck_sleeve_upper", upp, ball)
    for nm, sh, lk in (("neck_sleeve_lower", lows, "neck_lower"), ("neck_sleeve_upper", upps, "neck_upper")):
        parts.append(Part(nm, [Body(sh, "Oat", finish="soft")], "soft", lk, "core", spec_part="neck_sleeve", material="Knit and foam", exterior=True,
                          fidelity="shaped", notes=["sleeve envelope drawn as a filled tube; the real part is a knit sock over the links with a foam ball at the elbow"]))
    return parts


# ---------------------------------------------------------------------------
# torso internals
# ---------------------------------------------------------------------------
def build_torso_internals(ctx) -> list[Part]:
    parts = []
    t = B["torso_wall"]
    # frame: base ring on the keel plate, computer standoffs, power tray on posts, collar cheeks
    kp = spec_part("keel_plate_core")
    klo, khi = part_extent(kp)
    pi_lo, pi_hi = part_extent(spec_part("compute_pi5"))
    pw_lo, pw_hi = part_extent(spec_part("power_board"))
    n1_lo, n1_hi = part_extent(spec_part("servo_N1_neck_base"))
    sp_lo, sp_hi = part_extent(spec_part("spine_controller_imu"))
    fan_lo, fan_hi = part_extent(spec_part("fan_and_duct"))
    zb = khi[2]
    base = box(-66, 58, -42, 42, zb, zb + 3.0)
    base = cut("torso_frame", base, box(-40, 12, -18, 18, zb - 1, zb + 4), box(-13, 13, 19, 33, zb - 1, zb + 4), box(18, 60, -12, 12, zb - 1, zb + 4))
    # relief holes over the four keel screws: an M4 x 10 screw from below stands 3 mm proud of the core plate
    base = cut("torso_frame", base, *[cyl((x, y, zb - 1), (0, 0, 1), PARAMS["keel"].get("screw_tip_relief_d", 6.0) / 2, 5.0)
                                      for x, y in SPEC["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"]], op="keel screw relief")
    bits = [base]
    for x in (pi_lo[0] + 3.5, pi_hi[0] - 3.5):
        for y in (pi_lo[1] + 3.5, pi_hi[1] - 3.5):
            bits.append(cyl((x, y, zb + 3.0), (0, 0, 1), 3.0, pi_lo[2] - zb - 3.0))
    tray_x0 = fan_hi[0] + 1.0
    # the tray reaches the post centres (y = +/-(Pi half-width + 3)), so tray and posts overlap instead of meeting
    # edge to edge (an edge-to-edge contact made the exported STL non-manifold)
    _ty = max(pw_hi[1] + 4, pi_hi[1] + 3.0)
    tray = box(tray_x0, pw_hi[0] + 2, -_ty, _ty, pw_lo[2] - 3.0, pw_lo[2] - 0.5)
    bits.append(tray)
    for x in (tray_x0 + 2, pw_hi[0]):
        for y in (pi_hi[1] + 3.0, -(pi_hi[1] + 3.0)):
            bits.append(box(x - 2, x + 2, y - 2, y + 2, zb + 3.0, pw_lo[2] - 3.0))
    for sgn in (1, -1):
        y0, y1 = (n1_hi[1] + 0.2, n1_hi[1] + 3.5) if sgn > 0 else (-(n1_hi[1] + 3.5), -(n1_hi[1] + 0.2))
        bits.append(box(n1_lo[0] - 1.5, n1_hi[0] + 1.5, y0, y1, zb + 3.0, n1_lo[2] + 20.0))
    bits.append(box(n1_lo[0] - 1.5, n1_hi[0] + 1.5, -(n1_hi[1] + 3.5), n1_hi[1] + 3.5, n1_lo[2] - 3.0, n1_lo[2] - 0.2))
    fr = fuse("torso_frame", *bits)
    fr = biggest_solid(fr)
    parts.append(Part("torso_frame", [Body(fr, "frame")], "printed", "torso", "core", spec_part="torso_frame", material="PETG", host="torso",
                      printable=True, fidelity="placeholder",
                      notes=["base ring on the keel plate, computer standoffs, power tray on four posts and two collar cheeks under the N1 servo; design-intent placeholder, not a detailed frame"]))

    # keel plate, core half
    parts.append(keel_plate("keel_plate_core", "core", "torso", tapped=True))
    parts.append(envelope_part("keel_connector_core", "servo_small", "torso", "core", host=None, notes=["14-way connector, core half, through the plate window"]))
    parts.append(envelope_part("compute_pi5", "pcb", "torso", "core", host="torso"))
    parts.append(envelope_part("power_board", "pcb", "torso", "core", host="torso"))
    parts.append(envelope_part("spine_controller_imu", "pcb_dark", "torso", "core", host="torso"))
    parts.append(servo_part("servo_N1_neck_base", "N1", +1, "torso", "core", "torso"))
    parts.append(servo_part("servo_T1_tail", "T1", +1, "torso", "core", "torso", flush=True))
    parts.append(envelope_part("fan_and_duct", "servo", "torso", "core", host="torso"))
    ds = spec_part("depth_sensor")
    bb = sorted(ds["bbox_mm"])
    tilt = float(re.findall(r"tilted (\d+\.?\d*)", next(q["note"] for q in SPEC["sensors"] if q["name"] == "depth_8x8"))[0])
    R = rot_about((0, 1, 0), (0, 0, 0), tilt)[:3, :3]
    dsh = obox(ds["position_mm"], (bb[0], bb[2], bb[1]), R)
    parts.append(envelope_part("depth_sensor", "pcb_dark", "torso", "core", host="torso", shape=dsh,
                               notes=["drawn as a %g x %g x %g board facing forward and tilted %g degrees down; the spec box is 13 x 18 x 4 lying flat (see SPEC_ISSUES.md)" % (bb[0], bb[2], bb[1], tilt)]))
    return parts


def keel_plate(name, assembly, link, tapped) -> Part:
    KP = PARAMS["keel"]
    ki = SPEC["keel_interface"]["mechanical"]
    p = spec_part(name)
    lo, hi = part_extent(p)
    s = box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    s = fillet(name, s, 4.0, lambda e: e.BoundingBox().zlen > 1.0, op="corner fillet")
    z0, h = lo[2] - 1, (hi[2] - lo[2]) + 2
    cuts = []
    d = KP["m4_tap_drill"] if tapped else KP["m4_clearance"]
    for x, y in ki["bolt_pattern_mm"]["positions"]:
        cuts.append(cyl((x, y, z0), (0, 0, 1), d / 2, h))
    dx = [float(v) for v in re.findall(r"x = ([-+]?\d+\.?\d*)", ki["dowels"])]   # +30 round, -30 slot
    cuts.append(cyl((dx[0], 0, z0), (0, 0, 1), KP["dowel_d"] / 2, h))
    sl = KP["dowel_slot_length"]
    cuts.append(prism_xy(stadium_pts((dx[1] - (sl - KP["dowel_d"]) / 2, 0), (dx[1] + (sl - KP["dowel_d"]) / 2, 0), KP["dowel_d"] / 2, n_arc=6), z0, z0 + h))
    wn = [float(v) for v in re.findall(r"[-+]?\d+\.?\d*", ki["connector_window"])]   # 24 x 12 at x = 0, y = +26
    cuts.append(box(wn[2] - wn[0] / 2, wn[2] + wn[0] / 2, wn[3] - wn[1] / 2, wn[3] + wn[1] / 2, z0, z0 + h))
    for x, y in KP["m3_positions_xy"]:
        cuts.append(cyl((x, y, z0), (0, 0, 1), KP["m3_clearance"] / 2, h))
    if True:
        for cx, cy, sx, sy in KP["lightening_pockets_core_xy"]:
            cuts.append(prism_xy(round_rect_pts(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, 3.0, n_arc=3), z0, z0 + h))
    s = cut(name, s, *cuts, op="holes")
    return Part(name, [Body(s, "aluminium", finish="metal")], "machined", link, assembly, spec_part=name, material="6061 aluminium",
                fidelity="shaped",
                notes=["four M4 %s at the 80 x 50 pattern, 4 mm dowel hole at x = +30 and slot at x = -30, 24 x 12 connector window at y = +26, six M3 clearance holes (positions are a CAD choice)" % ("tap-drill holes" if tapped else "4.5 mm clearance holes")]
                + ["two lightening windows (CAD choice)"])
