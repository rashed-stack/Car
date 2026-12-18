"""Glide undercarriage parts that are not trimmed against the body loft:
keel plate, hip servos, swing arms, hub wheels, tail wheel, battery and boards."""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import Polygon

from .core import *  # noqa: F401,F403
from . import kin
from .body import prism_poly_xz, GP, BIG
from .duck import envelope_part, servo_part, keel_plate, spec_box


def build_glide(ctx) -> list[Part]:
    parts = []
    parts.append(keel_plate("keel_plate_glide", "glide", "chassis", tapped=False))
    for side, sgn, jn in (("left", 1, "HL"), ("right", -1, "HR")):
        hs = servo_part("servo_%s_hip_%s" % (jn, side), jn, sgn, "chassis", "glide", "hull")
        hs.exterior = True   # seen through its window in the swing-arm recess
        parts.append(hs)
        # swing arm
        name = "swing_arm_" + side
        hip = joint(jn)["origin_mm"]
        whl = joint("D" + jn[1])["origin_mm"]
        y0, y1 = GP["arm_thickness_y"]
        r = GP["arm_end_radius"]
        prof = Polygon(stadium_pts((hip[0], hip[2]), (whl[0], whl[2]), r))
        arm = prism_poly_xz(prof, y0, y1)
        arm = fillet(name, arm, 1.5, lambda e: e.BoundingBox().ylen < 0.01, op="edge fillet")
        arm = cut(name, arm, cyl((hip[0], y0 - 1, hip[2]), (0, 1, 0), 3.0, 10), cyl((whl[0], y0 - 1, whl[2]), (0, 1, 0), 4.0, 10), op="bores")
        axle = cyl((whl[0], y0, whl[2]), (0, 1, 0), 4.0, (y1 - y0) + 2.0)
        if sgn < 0:
            arm, axle = mirror_y(arm), mirror_y(axle)
        parts.append(Part(name, [Body(arm, "Basalt", "arm", "satin"), Body(axle, "steel", "axle stub", "metal")], "printed", "swing_arm_" + side, "glide",
                          spec_part=name, material="PETG", exterior=True, printable=True,
                          notes=["48 mm arm between the hip horn and the wheel axle; steel axle stub is a separate purchased pin; outboard bearing not detailed"]))
        # hub motor with tyre
        name = "hub_motor_" + side
        sp = spec_part(name)
        lo, hi = part_extent(sp)
        rw = sp["bbox_mm"][0] / 2.0
        tt = GP["tyre_thickness"]
        ya, yb = lo[1], hi[1]
        tyre = cut(name, cyl((whl[0], ya, whl[2]), (0, 1, 0), rw, yb - ya), cyl((whl[0], ya - 1, whl[2]), (0, 1, 0), rw - tt, yb - ya + 2), op="tyre bore")
        tyre = fillet(name, tyre, GP["tyre_shoulder_radius"], lambda e: e.BoundingBox().ylen < 0.01 and e.BoundingBox().xlen > 2 * rw - 1, op="tyre shoulder")
        hubb = cyl((whl[0], ya + 1.0, whl[2]), (0, 1, 0), rw - tt + 0.2, (yb - ya) - 2.0)
        yo = yb if sgn > 0 else ya
        cap = cyl((whl[0], yo - (0.2 if sgn > 0 else -0.2), whl[2]), (0, sgn, 0), 9.0, 0.8)
        parts.append(Part(name, [Body(hubb, "servo", "motor body", "satin"), Body(tyre, "Soot", "tyre", "soft"), Body(cap, "metal", "hub cap", "metal")],
                          "purchased", "hub_motor_" + side, "glide", spec_part=name, material=sp["material"], exterior=True, fidelity="envelope",
                          notes=["72 x 30 hub motor drawn as a wheel with a %.0f mm tyre; every motor dimension is unverified (research brief 06 did not return the wheel diameter)" % tt]))

    # tail wheel: hub and two staggered rows of rollers
    sp = spec_part("tail_wheel")
    c = np.array(sp["position_mm"], float)
    R, wdt = sp["bbox_mm"][0] / 2.0, sp["bbox_mm"][1]
    hub = cyl_c(c, (0, 1, 0), R - 8.5, wdt)
    rollers = []
    for row, yoff, phase in ((0, -wdt / 4, 0.0), (1, wdt / 4, 22.5)):
        for k in range(8):
            e = ellipsoid((R - 4.5, 0, 0), 4.5, wdt / 4 - 0.5, 8.0)
            e = rot_shape(e, (0, 1, 0), (0, 0, 0), phase + 45.0 * k)
            rollers.append(e.moved(cq.Location(V(c[0], c[1] + yoff, c[2]))))
    parts.append(Part("tail_wheel", [Body(hub, "servo", "hub", "satin"), Body(compound(rollers), "Soot", "rollers", "soft")], "purchased", "tail_wheel", "glide",
                      spec_part="tail_wheel", material=sp["material"], exterior=True, fidelity="envelope",
                      notes=["48 x 26 double-row omni wheel drawn as a hub and sixteen rollers"]))

    # battery, bay liner, boards, sensors
    parts.append(envelope_part("battery_L", "battery", "chassis", "glide", host="hull"))
    bl = spec_part("battery_bay_and_hatch")
    lo, hi = part_extent(bl)
    blo, bhi = part_extent(spec_part("battery_L"))
    liner = cut("battery_bay_liner", box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]),
                box(blo[0] - 0.8, bhi[0] + 0.8, blo[1] - 0.8, hi[1] + 5, blo[2] - 0.8, bhi[2] + 0.4), op="tunnel")
    from .body import body_loft, B
    lc = common("battery_bay_liner", liner, body_loft(-B["tub_wall"] - 0.2), op="clip to the inside of the hull")
    if lc is not None:
        liner = biggest_solid(lc)
    # trimmed 0.2 mm clear of the tail-wheel well wall, and holed under the two rear keel screws (driver access, battery out)
    tw = joint("TW")["origin_mm"]
    wr, wh, tt = GP["skeg_well_radius"], GP["skeg_well_half_width"], B["tub_wall"]
    _ad = GP.get("keel_access_hole_d", 9.0)
    acc = [cyl((x, y, -5.0), (0, 0, 1), _ad / 2, 60.0) for x, y in SPEC["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"]]
    liner = cut("battery_bay_liner", liner, cyl_c((tw[0], 0, tw[2]), (0, 1, 0), wr + tt + 0.2, 2 * (wh + tt + 0.2)), *acc, op="well clearance and screw access")
    liner = biggest_solid(liner)
    parts.append(Part("battery_bay_liner", [Body(liner, "liner")], "sheet", "chassis", "glide", spec_part="battery_bay_and_hatch",
                      material=PARAMS["battery_liner"]["material"], host="hull", printable=False, wall_mm=PARAMS["battery_liner"]["sheet_mm"], fidelity="placeholder",
                      notes=["battery tunnel liner: %s, cut and folded; not a printed part, on the prototype as on the product (spec: 0.5 mm flame-rated sheet)" % PARAMS["battery_liner"]["material"],
                             "drawn from the spec box, trimmed at the inside of the hull wall and 0.2 mm clear of the tail-wheel well, open at the left flank; %.0f mm holes under the two rear keel screws" % _ad]))
    parts.append(envelope_part("boost_18v_and_motor_switch", "pcb", "chassis", "glide", host="hull"))
    parts.append(envelope_part("glide_board", "pcb_dark", "chassis", "glide", host="hull"))
    cb = spec_part("belly_contact_board")
    cps = next(q for q in SPEC["controls_and_ports"] if q["item"].startswith("Belly charging contacts"))
    c1 = cps["position_mm"]
    c2 = [float(v) for v in re.findall(r"[-+]?\d+\.?\d*", cps["note"].split(";")[0])]
    extra = [Body(cyl((p[0], p[1], cb["position_mm"][2] - cb["bbox_mm"][2] / 2 - 0.6), (0, 0, 1), 4.0, 0.8), "copper", "contact", "metal") for p in (c1, c2)]
    parts.append(envelope_part("belly_contact_board", "pcb", "chassis", "glide", host=None, exterior=True, extra=extra,
                               notes=["sits in a window in the belly; two contact pads at the spec positions"]))
    sz = spec_part("cliff_sensors_x4")["bbox_mm"]
    bodies = [Body(box_c(q["position_mm"], sz), "pcb_dark", q["name"]) for q in SPEC["sensors"] if q["name"].startswith("cliff_")]
    parts.append(Part("cliff_sensors_x4", bodies, "purchased", "chassis", "glide", spec_part="cliff_sensors_x4", material="PCB breakouts", fidelity="envelope",
                      notes=["four boards at the positions in the sensor table"]))
    _ct = GP.get("cliff_trial_pair")
    if _ct:
        cxp, cyp, czp = _ct["position_mm"]
        tb = [Body(box_c((cxp, sgn * cyp, czp + sz[2] / 2), sz), "pcb_dark", "cliff_trial_" + lab) for lab, sgn in (("left", 1), ("right", -1))]
        parts.append(Part("cliff_trial_pair", tb, "purchased", "chassis", "glide", spec_part=None, material="PCB breakouts", fidelity="envelope",
                          notes=["revision C trial fit (params glide.cliff_trial_pair): two more cliff sensors in pods on the fender noses, not in the spec"]))
    sz = spec_part("bumper_switches_x2")["bbox_mm"]
    bodies = [Body(box_c(q["position_mm"], sz), "servo", q["name"]) for q in SPEC["sensors"] if q["name"].startswith("bumper_")]
    parts.append(Part("bumper_switches_x2", bodies, "purchased", "chassis", "glide", spec_part="bumper_switches_x2", material="Microswitches", fidelity="envelope",
                      notes=["two switches at the positions in the sensor table"]))
    return parts
