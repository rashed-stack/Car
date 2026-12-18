"""The lofted body (torso shell above the keel plane, Glide tub below it) and
the parts that are trimmed against it: wing strakes, neck gaiter, tail, fenders,
stern skeg, bow bumper, battery hatch, pads."""
from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union

from .core import *  # noqa: F401,F403
from . import kin

B = PARAMS["body"]
TP = PARAMS["torso"]
GP = PARAMS["glide"]
W = PchipInterpolator(*zip(*B["half_width_xy"]))
ZT = PchipInterpolator(*zip(*B["top_xz"]))
XA, XB = lm_range("Hull band", "x")
ZB = lm_range("Hull band", "z")[0]
BIG = 400.0


def _section(x_eval, off, x_actual):
    w = float(W(x_eval)) + off
    zt = float(ZT(x_eval)) + off
    zb = ZB - off
    zm = B["beam_line_z"]
    nu, nl, n = B["upper_exponent"], B["lower_exponent"], B["points_per_section"]
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        if s >= 0:
            y = w * math.copysign(abs(c) ** (2 / nu), c)
            z = zm + (zt - zm) * abs(s) ** (2 / nu)
        else:
            y = w * math.copysign(abs(c) ** (2 / nl), c)
            z = zm - (zm - zb) * abs(s) ** (2 / nl)
        pts.append((x_actual, y, z))
    return closed_spline_wire(pts)


_LOFTS: dict = {}


def body_loft(d: float = 0.0) -> cq.Shape:
    """The whole body solid offset by d (negative inward).  Ends are quarter-rounds
    built from extra stations, because kernel fillets on the loft caps fail."""
    key = round(d, 4)
    if key in _LOFTS:
        return _LOFTS[key]
    R0, R1 = B["end_round_stern"], B["end_round_bow"]
    phis = tuple(B["end_round_phis_deg"])
    st = []
    for phi in phis:
        s, c = math.sin(phi * RAD), math.cos(phi * RAD)
        st.append((XA + R0 - (R0 + d) * s, XA + R0 * (1 - s), (R0 + d) * c - R0))
    for x in [XA + R0] + [x for x in B["stations_x"] if XA + R0 + 1 < x < XB - R1 - 1] + [XB - R1]:
        st.append((x, x, d))
    for phi in reversed(phis):
        s, c = math.sin(phi * RAD), math.cos(phi * RAD)
        st.append((XB - R1 + (R1 + d) * s, XB - R1 * (1 - s), (R1 + d) * c - R1))
    wires = [_section(xe, off, xa) for xa, xe, off in st]
    s = loft_with_fallback("body", wires, op="body loft d=%+.1f" % d)
    _LOFTS[key] = s
    return s


def half_space_below(z):  # everything with z' <= z
    return box(-BIG, BIG, -BIG, BIG, -BIG, z)


def half_space_above(z):
    return box(-BIG, BIG, -BIG, BIG, z, BIG)


def smooth_pts(poly, n=40):
    """n points evenly spaced along the outline of a smooth shapely polygon."""
    ring = poly.exterior
    return [(p.x, p.y) for p in (ring.interpolate(i / n, normalized=True) for i in range(n))]


def prism_poly_xz(poly, y0, y1, tol=0.2, smooth=0):
    """Prism from a shapely outline in x-z.  smooth=n uses one closed spline
    through n points (for outlines without corners), which keeps STEP files small."""
    if smooth:
        return prism_xz(smooth_pts(poly, smooth), y0, y1, spline=True)
    return prism_xz(poly_pts(poly, tol), y0, y1)


def prism_poly_xy(poly, z0, z1, tol=0.2, smooth=0):
    if smooth:
        return prism_xy(smooth_pts(poly, smooth), z0, z1, spline=True)
    return prism_xy(poly_pts(poly, tol), z0, z1)


# ---------------------------------------------------------------------------
# torso
# ---------------------------------------------------------------------------
def collar_slot_polygon():
    n1 = joint("N1")
    a0, a1 = TP["collar_slot_n1_range_deg"]
    angs = list(np.arange(a0, a1 + 0.01, 2.5))
    poly = swept_rect_polygon((n1["origin_mm"][0], n1["origin_mm"][2]), angs, TP["collar_link_half_depth"], 0.0, 95.0,
                              hub_radius=TP["collar_link_half_depth"] + 2.0)
    return poly.intersection(sbox(-200, 96, 200, 300))


def build_torso(ctx) -> list[Part]:
    parts = []
    name = "torso_shell"
    t = B["torso_wall"]
    body = body_loft(0.0)
    outer = cut(name, body, half_space_below(KEEL_Z), op="split at keel plane")
    ctx["body"] = body

    # wing strakes: stacked panels proud of the flank, fused onto the solid outer
    e0 = closed_spline_wire([(x, 0.0, z) for x, z in TP["strake_profile_xz"]]).Edges()[0]
    prof = Polygon([(q.x, q.z) for q in (e0.positionAt(i / 120.0) for i in range(120))])
    ctx["strake_profile"] = prof
    strakes = []
    for inset, proud in TP["strake_layers"]:
        pr = prof.buffer(inset, 24) if inset else prof
        st = common(name, prism_poly_xz(pr, 15.0, 120.0, smooth=48), body_loft(proud), op="strake")
        if st is not None:
            strakes += [st, mirror_y(st)]
    outer_s = fuse(name, outer, *strakes, op="strakes")
    ctx["torso_outer"] = outer_s

    # pockets sunk into the shell: flank grips below each wing and stern saddle scoops.
    # The cavity is reduced by the grown tools so every pocket keeps a wall.
    gx = lm_range("Lifting grips, flank", "x")
    gz = lm_range("Lifting grips, flank", "z")
    wmax = float(max(W(x) for x in np.linspace(gx[0], gx[1], 20)))
    y_in = wmax - TP["grip_depth"]
    gw = TP["grip_wall"]
    grip = Polygon(round_rect_pts(gx[0], gx[1], gz[0], gz[1], 5.0))
    tools, grown = [], []
    for sgn in (1, -1):
        tl = prism_poly_xz(grip, y_in, 100.0)
        gr = prism_poly_xz(grip.buffer(gw, 16), y_in - gw, 100.0)
        tools.append(tl if sgn > 0 else mirror_y(tl))
        grown.append(gr if sgn > 0 else mirror_y(gr))
    sx = lm_range("Lifting grips, stern saddle", "x")
    sz = lm_range("Lifting grips, stern saddle", "z")
    cx, cz = TP.get("saddle_scoop_centre_x", sum(sx) / 2), sum(sz) / 2
    rx, ry, rz = TP["saddle_scoop_radii"]
    cy = float(W(cx)) * (1 - ((cz - B["beam_line_z"]) / (float(ZT(cx)) - B["beam_line_z"])) ** B["upper_exponent"]) ** (1 / B["upper_exponent"]) + TP["saddle_scoop_centre_abs_y_offset"]
    for sgn in (1, -1):
        tools.append(ellipsoid((cx, sgn * cy, cz), rx, ry, rz))
        grown.append(ellipsoid((cx, sgn * cy, cz), rx + gw, ry + gw, rz + gw))
    cavity = cut(name, body_loft(-t), *grown, op="cavity less pocket walls")
    shell = cut(name, outer_s, cavity, op="hollow")
    shell = cut(name, shell, *tools, op="grip pockets and saddle scoops")

    # neck collar slot
    slot = collar_slot_polygon()
    ctx["collar_slot_poly"] = slot
    hw = TP["collar_slot_half_width"]
    shell = cut(name, shell, prism_poly_xz(slot, -hw, hw), op="collar slot")

    # tail slot, stern ports, chest window, wheel clearance
    tz = TP["tail_slot_z"]
    tx = TP["tail_slot_x"]
    cuts = [box(tx[0], tx[1], -TP["tail_slot_half_width"], TP["tail_slot_half_width"], tz[0], tz[1])]
    ports = {c["item"]: c["position_mm"] for c in SPEC["controls_and_ports"]}
    px, py, pz = ports["Power switch"]
    cuts.append(box(px - 8, px + 8, py - 6.5, py + 6.5, pz - 3.5, pz + 3.5))
    px, py, pz = ports["USB-C port (charge and service)"]
    cuts.append(box(px - 8, px + 8, py - 4.7, py + 4.7, pz - 1.8, pz + 1.8))
    px, py, pz = ports["Cooling exhaust"]
    for k in range(-2, 3):
        cuts.append(box(px - 8, px + 8, -11, 11, pz + 4.0 * k - 1.1, pz + 4.0 * k + 1.1))
    px, py, pz = ports["Chest depth-sensor window"]
    cuts.append(box(px - 12, px + 12, -5, 5, pz - 3, pz + 3))
    px, py, pz = ports["Stop button"]
    cuts.append(cyl((px, py, pz - 12), (0, 0, 1), TP["stop_button_diameter"] / 2 + 0.4, 20))
    tw = joint("TW")["origin_mm"]
    cuts.append(cyl_c((tw[0], 0, tw[2]), (0, 1, 0), GP["skeg_well_radius"], 2 * GP["skeg_well_half_width"]))
    shell = cut(name, shell, *cuts, op="slots and ports")
    shell = biggest_solid(shell) if len(solids_of(shell)) > 1 else shell
    sp = spec_part("torso_shell")
    parts.append(Part(name, [Body(shell, "Limestone", finish="matte")], "printed", "torso", "core", spec_part="torso_shell",
                      material="PETG", exterior=True, wall_mm=t, shell_method="outer loft minus inner loft offset %.1f mm" % t,
                      printable=True, notes=["wing strakes, flank grip pockets, saddle scoops, collar slot, tail slot and stern ports are part of this print"]))

    # speculum light windows (thin inlays on the wings)
    wx = lm_range("Speculum light windows", "x")
    wz = lm_range("Speculum light windows", "z")
    proud = TP["strake_layers"][-1][1]
    win = Polygon(round_rect_pts(wx[0], wx[1], wz[0], wz[1], 3.0)).intersection(ctx["strake_profile"].buffer(TP["strake_layers"][-1][0] - 1.0, 24))
    band = cut("speculum_window", body_loft(proud + TP["speculum_proud"]), body_loft(proud - 0.4), op="window band")
    wl = common("speculum_window", prism_poly_xz(win, 0.0, 120.0), band)
    if wl is not None:
        for nm, sh in (("speculum_window_left", wl), ("speculum_window_right", mirror_y(wl))):
            parts.append(Part(nm, [Body(sh, "Teal", finish="light")], "visual", "torso", "core", spec_part="touch_and_speculum_lights",
                              material="Frosted PC strip", exterior=True, fidelity="shaped",
                              notes=["36 x 9 frosted strip, shown lit in the default Teal"]))

    # stop button, power switch, USB-C
    bx, by, bz = ports["Stop button"]
    top = float(ZT(bx))
    _cd = TP.get("stop_button_cap_depth", 6.0)   # how far the cap reaches below the outer surface (assumed)
    cap = cyl((bx, by, top - _cd), (0, 0, 1), TP["stop_button_diameter"] / 2, _cd + TP["stop_button_proud"])
    body_sw = cyl((bx + 3, by, top - 20), (0, 0, 1), 7.0, 14.0)
    px, py, pz = ports["Power switch"]
    psw = box(px + 0.5, px + 14, py - 6, py + 6, pz - 3, pz + 3)
    ux, uy, uz = ports["USB-C port (charge and service)"]
    usb = box(ux + 0.5, ux + 12, uy - 4.5, uy + 4.5, uz - 1.6, uz + 1.6)
    parts.append(Part("stop_button_power_usbc", [Body(cap, "Saffron", "cap", "satin"), Body(body_sw, "servo", "switch body"),
                                               Body(psw, "servo", "power switch"), Body(usb, "metal", "USB-C", "metal")],
                      "purchased", "torso", "core", spec_part="stop_button_power_usbc", material="Panel parts", exterior=True,
                      host=None, fidelity="envelope",
                      notes=["bodies placed at the control positions in spec.controls_and_ports, not at the part box", "the 14 mm deep switch body under the stop button is an assumed size"]))

    # knit gaiter over the collar slot (soft; closes the slot the neck needs)
    xs = [p[0] for p in poly_pts(slot.intersection(sbox(-200, 116, 200, 135)), 0)]
    m = TP["gaiter_margin"]
    plan = Polygon(round_rect_pts(min(xs) - m, max(xs) + m, -(hw + m), hw + m, hw + m - 1.0))
    band = cut("neck_gaiter", body_loft(TP["gaiter_proud"]), body, op="gaiter band")
    g = common("neck_gaiter", prism_poly_xy(plan, 80.0, 160.0, smooth=36), band)
    if g is not None:
        g = biggest_solid(g)
        parts.append(Part("neck_gaiter", [Body(g, "Oat", finish="soft")], "soft", "torso", "core", spec_part="neck_sleeve",
                          material="Knit and foam", exterior=True, fidelity="shaped",
                          notes=["base skirt of the knit sleeve; covers the collar slot. Its plan size follows collar_slot_n1_range_deg"]))
        ctx["gaiter_x"] = (min(xs) - m, max(xs) + m)
    return parts


def build_tail(ctx) -> list[Part]:
    name = "tail"
    lx = lm_range("Tail", "x")       # -130 .. -88
    lz = lm_range("Tail", "z")       # 112 .. 136
    ly = [float(v) for v in re.findall(r"\d+\.?\d*", landmark("Tail")["y"])]  # root 27, tip 15
    xr, xt = lx[1], lx[0]
    x0 = xr + 1.5
    z0, z1 = lz
    zt = PchipInterpolator([xt, xr - 30, xr - 15, xr, x0], [z1, z1 - 4.6, z1 - 10.2, z1 - 13.6, z1 - 14.0])
    zb = PchipInterpolator([xt, xr - 31, xr - 16, xr, x0], [z1 - 4.6, z0 + 12.5, z0 + 4.5, z0, z0])
    st = []
    for x in (x0, xr - 6, xr - 14, xr - 22, xr - 29, xr - 34, xr - 37.5, xr - 39.8, xr - 41.2, xt):
        w = ly[0] + (ly[1] - ly[0]) * (xr - x) / (xr - xt)
        w = end_round(x, xt, 9.0, w)
        top, bot = float(zt(x)), float(zb(x))
        h = end_round(x, xt, 2.2, (top - bot) / 2)
        st.append((x, w, (top + bot) / 2 + h, (top + bot) / 2 - h))
    s = station_loft(name, st, exponent=4.0)
    return [Part(name, [Body(s, "Limestone", finish="matte")], "printed", "tail", "core", spec_part="tail", material="TPU 95A",
                 exterior=True, printable=True, notes=["flat wedge; the horn yoke to the tail servo is not detailed"])]


# ---------------------------------------------------------------------------
# Glide tub and the parts trimmed against the body
# ---------------------------------------------------------------------------
def wheel_centre_body(hip_deg):
    phi = hip_deg * RAD
    return kin.HIP_XZ + kin.ARM * np.array([math.cos(phi), -math.sin(phi)])


def build_tub(ctx) -> list[Part]:
    parts = []
    name = "glide_tub"
    t = B["tub_wall"]
    body = ctx["body"]
    hull = cut(name, body, half_space_above(KEEL_Z), op="split at keel plane")
    ry = GP["arm_recess_y"]
    rx0, rx1 = GP["arm_recess_x"]
    rec = [box(rx0, rx1, s * ry if s > 0 else -BIG, BIG if s > 0 else -ry, -BIG, BIG) for s in (1, -1)]
    rec_g = [box(rx0 - t, rx1 + t, (ry - t) if s > 0 else -BIG, BIG if s > 0 else -(ry - t), -BIG, BIG) for s in (1, -1)]
    hull = cut(name, hull, *rec, op="swing-arm recess")
    ctx["hull_outer"] = hull
    inner = cut(name, body_loft(-t), *rec_g, op="inner recess")
    tub = cut(name, hull, inner, op="hollow")
    # pad posts
    pads_xy = kin.GEOM["front_pads_xy"]
    posts = [cyl((x, y, ZB), (0, 0, 1), 10.0, 10.0) for x, y in pads_xy]
    tub = fuse(name, tub, *posts, op="pad posts")
    # tail-wheel well with wall, hip shaft holes, battery hatch opening
    tw = joint("TW")["origin_mm"]
    wr, wh = GP["skeg_well_radius"], GP["skeg_well_half_width"]
    tub = pocket(name, tub, hull, cyl_c((tw[0], 0, tw[2]), (0, 1, 0), wr, 2 * wh), cyl_c((tw[0], 0, tw[2]), (0, 1, 0), wr + t, 2 * (wh + t)), op="tail-wheel well")
    hip = joint("HL")["origin_mm"]
    holes = [cyl_c((hip[0], s * ry, hip[2]), (0, 1, 0), 11.0, 3 * t) for s in (1, -1)]
    hx, hy, hz = next(c["position_mm"] for c in SPEC["controls_and_ports"] if c["item"] == "Battery hatch")
    sx, sz = GP["hatch_size_xz"]
    opening = prism_xz(round_rect_pts(hx - sx / 2, hx + sx / 2, hz - sz / 2, hz + sz / 2, 4.0), 30.0, 120.0)
    # access holes in the tub floor under the four keel screws (the screws go in from below, through the Glide plate,
    # into the tapped core plate; spec keel_interface)
    _ad = GP.get("keel_access_hole_d", 9.0)
    acc = [cyl((x, y, -5.0), (0, 0, 1), _ad / 2, 20.0) for x, y in SPEC["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"]]
    tub = cut(name, tub, *holes, opening, *acc, op="hip holes, hatch opening and keel-screw access holes")
    tub = biggest_solid(tub) if len(solids_of(tub)) > 1 else tub
    parts.append(Part(name, [Body(tub, "Basalt", finish="satin")], "printed", "chassis", "glide", spec_part="glide_tub", material="PETG",
                      exterior=True, wall_mm=t, shell_method="outer loft minus inner loft offset %.1f mm" % t, printable=True,
                      notes=["open at the keel plane; swing-arm recesses, tail-wheel well, pad posts, the battery hatch opening and %.0f mm access holes under the four keel screws are modelled; keel-plate bosses and battery rails are not" % _ad]))
    # hatch plate with coin slot
    g = GP["hatch_gap"]
    plate_tool = prism_xz(round_rect_pts(hx - sx / 2 + g, hx + sx / 2 - g, hz - sz / 2 + g, hz + sz / 2 - g, 4.0 - g), 30.0, 120.0)
    wall = cut("battery_hatch", ctx["hull_outer"], body_loft(-t), op="hull wall")
    plate = common("battery_hatch", plate_tool, wall)
    wy = float(W(hx))
    coin = cyl((hx, wy - t - 0.5, hz), (0, 1, 0), 6.0, t + 1.3)
    _hf = GP.get("hatch_edge_fix", False)
    if plate is not None and _hf:
        # Revision C (mech lane, local walls under 0.8 mm): (1) the coin hole is cut right through the curved wall (the
        # short cutter left a thin skin on the outside); (2) the hatch's lower edge, a horizontal cut through the
        # sloping bilge, left a knife edge along the inside. It is trimmed square to a 45 degree line through the outer
        # bottom corner at every station along the hatch.
        import trimesh as _tm
        from .export import tessellate as _tess
        zb = hz - sz / 2 + g
        hm = _tess(ctx["hull_outer"], 0.1, 0.3)
        sec = hm.section(plane_origin=[0, 0, zb], plane_normal=[0, 0, 1])
        segs = [q for q in sec.discrete]
        xs = np.linspace(hx - sx / 2 - 1.0, hx + sx / 2 + 1.0, 21)
        wires = []
        for x in xs:
            ys = []
            for q in segs:
                for a_, b_ in zip(q[:-1], q[1:]):
                    if (a_[0] - x) * (b_[0] - x) <= 0 and abs(b_[0] - a_[0]) > 1e-9:
                        ys.append(a_[1] + (b_[1] - a_[1]) * (x - a_[0]) / (b_[0] - a_[0]))
            ys = [v for v in ys if v > 0]
            if not ys:
                raise RuntimeError("hatch trim: no hull section at x %.1f, z %.1f" % (x, zb))
            yo = float(max(ys))
            wires.append(polyline_wire([(x, yo + 1.0, zb - 1.0), (x, yo - 30.0, zb - 1.0), (x, yo - 30.0, zb + 30.0)]))
        trim = loft(wires, ruled=True)
        plate = cut("battery_hatch", plate, trim, op="square lower edge")
        coin_hole = cyl((hx, wy - 12.0, hz), (0, 1, 0), 6.0, 16.0)
        plate = cut("battery_hatch", biggest_solid(plate), coin_hole, op="coin hole")
    elif plate is not None:
        plate = cut("battery_hatch", biggest_solid(plate), coin, op="coin hole")
    if plate is not None:
        parts.append(Part("battery_hatch", [Body(plate, "Basalt", "hatch", "satin"), Body(coin, "Saffron", "coin-turn fastener", "satin")],
                          "printed", "chassis", "glide", spec_part="battery_bay_and_hatch", material="PETG", exterior=True, printable=True,
                          wall_mm=t, notes=["hatch plate 78 x 30 cut from the hull wall; latch and hatch switch not detailed"]))
    # pads
    for (x, y), side in zip(pads_xy, ("left", "right")):
        sp = spec_part("front_pad_" + side)
        parts.append(Part("front_pad_" + side, [Body(cyl((x, y, 0), (0, 0, 1), sp["bbox_mm"][0] / 2, sp["bbox_mm"][2]), "Soot", finish="soft")],
                          "moulded", "chassis", "glide", spec_part="front_pad_" + side, material="Silicone 40A", exterior=True, fidelity="shaped"))
    return parts


def build_fenders(ctx) -> list[Part]:
    name = "fender_left"
    cx, cz = GP["fender_centre_xz"]
    ax, az = GP["fender_semi_axes_xz"]
    y0, y1 = GP["fender_y"]
    arch = [(cx + ax * math.cos(a), cz + az * math.sin(a)) for a in np.linspace(0, math.pi, 49)]
    rc = GP["fender_corner_radius"]
    outer = Polygon(arch + [(cx - ax, ZB), (cx + ax, ZB)]).buffer(-rc, 24).buffer(rc, 24)
    a0, a1 = GP["fender_hip_range_deg"]
    rw = kin.RW + GP["fender_tyre_clearance"]
    sweep = unary_union([Point(*wheel_centre_body(a)).buffer(rw, 48) for a in np.linspace(a0, a1, 25)])
    sweep = unary_union([sweep, sbox(-50, -60, 200, ZB + 0.01)])
    # keep at least fender_min_wall of material over the wheel sweep (the arch alone left 0.9 to 1.5 mm in places)
    _mw = GP.get("fender_min_wall", 0.0)
    if _mw > 0:
        _band = unary_union([Point(*wheel_centre_body(a)).buffer(rw + _mw, 48) for a in np.linspace(a0, a1, 25)])
        outer = outer.union(_band.intersection(sbox(-200, ZB, 300, 300)).intersection(outer.buffer(_mw + 0.5, 24)))
    prof = outer.difference(sweep)
    solid = prism_poly_xz(prof, 40.0, y1) if prof.geom_type == "Polygon" else compound([prism_poly_xz(g, 40.0, y1) for g in prof.geoms])
    # swing-arm sweep clearance inboard of the wheel
    r = GP["arm_end_radius"] + 1.5
    hip = kin.HIP_XZ
    arm = unary_union([Polygon(stadium_pts(hip, wheel_centre_body(a), r)) for a in np.linspace(a0, a1, 25)])
    arm_tool = prism_poly_xz(arm, 30.0, GP["arm_thickness_y"][1] + 1.5)
    s = cut(name, solid, arm_tool, ctx["body"], op="trim to flank and arm sweep")
    s = biggest_solid(s)
    s = cut(name, s, *sensor_pockets("cliff_bow"), op="cliff sensor pocket")
    _ct = GP.get("cliff_trial_pair")
    if _ct:
        # Revision C (mech lane) trial fit: a pod on the fender nose carries a downward-looking cliff sensor ahead of and
        # outboard of the wheel (cad/cliff.py: clear view of the floor sitting, standing and tall); the pod is cut back
        # for the wheel and arm sweep and the board pocket is open underneath (the sensor face is the pod's underside)
        cxp, cyp, czp = _ct["position_mm"]
        (px0, px1), (py0, py1), ztop = _ct["pod_x"], _ct["pod_y"], _ct["pod_top_z"]
        pod = box(px0, px1, py0, py1, czp, ztop)
        pod = cut(name, pod, prism_poly_xz(sweep.buffer(0.5, 24), 30.0, 120.0), op="trial pod: wheel sweep")
        s = fuse(name, s, pod, op="trial cliff pod")
        c = GP.get("sensor_pocket_clearance", 0.2)
        sz = spec_part("cliff_sensors_x4")["bbox_mm"]
        s = cut(name, s, box(cxp - sz[0] / 2 - c, cxp + sz[0] / 2 + c, cyp - sz[1] / 2 - c, cyp + sz[1] / 2 + c, czp - 1.0, czp + sz[2] + c), op="trial cliff pocket")
        s = biggest_solid(s)
    _sb = GP.get("cliff_side_bracket")
    if _sb:
        # Revision C (reconcile lane, F-1): outrigger for the side cliff sensor, printed with the fender (params
        # glide.cliff_side_bracket).  A beam outboard of the tyre carries the sensor in a pocket open underneath; a tab
        # trimmed to the outside of the wheel sweep joins it to the fender nose.
        c = GP.get("sensor_pocket_clearance", 0.2)
        ssz = spec_part("cliff_sensors_x4")["bbox_mm"]
        for q in SPEC["sensors"]:
            if not (q["name"].startswith("cliff_side") and q["position_mm"][1] > 0):
                continue
            sx, sy, sz_ = (float(v) for v in q["position_mm"])
            px0, px1 = sx - ssz[0] / 2 - c, sx + ssz[0] / 2 + c
            py1 = sy + ssz[1] / 2 + c
            ztop = sz_ + ssz[2] / 2 + c
            beam = box(px0 - _sb["side_wall"], _sb["beam_x_max"], _sb["inner_y"], py1 + _sb["outer_wall"], sz_, ztop + _sb["roof"])
            tx0, tx1 = _sb["tab_x"]
            tab = box(tx0, tx1, _sb["tab_y_min"], _sb["inner_y"] + 0.5, sz_, _sb["tab_z_max"])
            tab = cut(name, tab, prism_poly_xz(sweep, -BIG, BIG), arm_tool, ctx["body"], op="side bracket tab: wheel sweep, arm sweep, flank")
            s = fuse(name, s, beam, tab, op="side cliff bracket")
            pocket = box(px0, px1, sy - ssz[1] / 2 - c, py1, sz_ - ssz[2] / 2 - 2.0, ztop)
            s = cut(name, s, pocket, *sensor_pockets("cliff_bow"), op="side cliff sensor pocket (open underneath); bow sensor pocket again (the tab reaches it)")
            if len(solids_of(s)) != 1:
                raise RuntimeError("side cliff bracket did not join the fender (%d solids)" % len(solids_of(s)))
    s = cut(name, s, *sensor_windows("cliff_bow"), op="bow cliff sensor sight window")
    s = biggest_solid(s)
    ctx["fender_left"] = s
    out = []
    for nm, sh in (("fender_left", s), ("fender_right", mirror_y(s))):
        out.append(Part(nm, [Body(sh, "Basalt", finish="satin")], "printed", "chassis", "glide", spec_part=nm, material="PETG",
                        exterior=True, printable=True,
                        notes=["arch band trimmed to the flank; cut back for the wheel and swing-arm sweep over hip %.0f to %.0f deg" % (a0, a1)]))
    return out


def build_skeg(ctx) -> list[Part]:
    name = "stern_skeg"
    sp = spec_part(name)
    lo, hi = part_extent(sp)
    c = sp["position_mm"]
    plan = superellipse_pts(sp["bbox_mm"][0] / 2, sp["bbox_mm"][1] / 2, GP["skeg_plan_exponent"], 56, (c[0], c[1]))
    s = prism_xy(plan, lo[2], hi[2], spline=True)
    s = fillet(name, s, GP["skeg_top_fillet"], lambda e: abs(e.BoundingBox().zmin - hi[2]) < 1e-3 and abs(e.BoundingBox().zmax - hi[2]) < 1e-3, op="top fillet")
    zf, zr = sp["raked_bottom_mm"][1], sp["raked_bottom_mm"][0]   # 6 at the front, 22 at the rear
    k = (zr - zf) / (lo[0] - hi[0])
    rake = prism_xz([(hi[0] + 30, -50), (lo[0] - 30, -50), (lo[0] - 30, zr + k * (-30)), (hi[0] + 30, zf + k * 30)], -BIG, BIG)
    tw = joint("TW")["origin_mm"]
    wr, wh = GP["skeg_well_radius"], GP["skeg_well_half_width"]
    well = [cyl_c((tw[0], 0, tw[2]), (0, 1, 0), wr, 2 * wh), box(tw[0] - wr, tw[0] + wr, -wh, wh, -50, tw[2])]
    for tl, lab in ((rake, "rake"), (well[0], "wheel well"), (well[1], "wheel slot"), (ctx["body"], "trim to stern")) + tuple((q, "cliff sensor pocket") for q in sensor_pockets("cliff_stern")) \
            + tuple((q, "stern cliff sensor sight window") for q in sensor_windows("cliff_stern")):
        s = cut(name, s, tl, op=lab)
    sol = sorted(solids_of(s), key=lambda q: -q.Volume())
    keep = [q for q in sol if q.Volume() > 0.05 * sol[0].Volume()]
    s = compound(keep)
    return [Part(name, [Body(s, "Basalt", finish="satin")], "printed", "chassis", "glide", spec_part=name, material="PETG", exterior=True,
                 printable=True, notes=["%d solid(s) after trimming to the stern; the bridge over the tail wheel joins the two side pods" % len(keep)])]


def build_bumper(ctx) -> list[Part]:
    name = "bow_skirt_bumper"
    z0, z1 = GP["bumper_z"]
    band = cut(name, body_loft(GP["bumper_thickness"]), ctx["body"], op="bumper band")
    ym = GP["bumper_max_abs_y"]
    s = common(name, band, box(GP["bumper_x_min"], XB + 40, -ym, ym, z0, z1))
    s = biggest_solid(s)
    s = cut(name, s, *sensor_pockets("bumper_"), op="switch pockets")
    return [Part(name, [Body(s, "Basalt", finish="soft")], "printed", "chassis", "glide", spec_part=name, material="TPU 95A", exterior=True,
                 printable=True, notes=["lip wraps the bow and stops short of the swing arms and wheels (see SPEC_ISSUES.md: the spec box is 120 wide and would run into the wheels)",
                                        "two pockets for the bumper switch bodies at the sensor-table positions; the lip presses the plungers"])]


def sensor_windows(prefix):
    """Revision C (reconcile lane, F-2 and F-5): conical sight windows under the cliff sensors whose names start with
    prefix, when params glide.cliff_sight_window lists the prefix.  Each is the sensor's view cone as cad/cliff.py
    tests it (half-angle 12.5 deg, axis straight down in the chassis frame, from 0.5 mm below the face at radius 0.3 mm)
    grown by extra_radius_mm, run from the face to 20 mm below the floor."""
    w = GP.get("cliff_sight_window")
    if not w or not any(prefix.startswith(p) for p in w["prefixes"]):
        return []
    t = math.tan(math.radians(w["half_angle_deg"]))
    out = []
    for q in SPEC["sensors"]:
        if not q["name"].startswith(prefix):
            continue
        x, y, z = (float(v) for v in q["position_mm"])
        ztop, zbot = z - 0.5, -20.0
        r_top = 0.3 + w["extra_radius_mm"]
        r_bot = r_top + (ztop - zbot) * t
        out.append(cq.Solid.makeCone(r_bot, r_top, ztop - zbot, cq.Vector(x, y, zbot), cq.Vector(0, 0, 1)))
        out.append(cyl((x, y, ztop - 0.01), (0, 0, 1), r_top, 0.52))   # up to the face
    return out


def sensor_pockets(prefix):
    """Pockets for the small sensor and switch boards that the spec places inside a printed part: each board's box
    at its sensor-table position, grown by GP["sensor_pocket_clearance"]."""
    c = GP.get("sensor_pocket_clearance", 0.2)
    sz = spec_part("cliff_sensors_x4" if prefix.startswith("cliff") else "bumper_switches_x2")["bbox_mm"]
    return [box_c(q["position_mm"], [v + 2 * c for v in sz]) for q in SPEC["sensors"] if q["name"].startswith(prefix)]
