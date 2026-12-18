"""Revision C (mech lane): cliff-sensor position study near the drive wheels.

    python cliff.py            (after build.py; writes out/cliff-study.json)

Candidate sensor faces on a grid on the left side of the chassis (the right side mirrors it). Each sensor looks straight
down in the chassis frame (as the spec's bow and stern sensors do), so in the standing and tall poses its view tilts
with the hull. A candidate counts as having a clear view when a cone of half-angle CONE_DEG round its axis, from 0.5 mm
below the face to the floor, meets no modelled part in that pose (overlap volume over BLOCK_MM3) - every part is posed
with out/poses.json, wheels and swing arms included.
Mount height: the lowest point of the fender, tub, bumper or skeg in a 1 x 1 mm column at the candidate (the face sits
flush in that underside). Where no chassis part is above the point the sensor would need a bracket (face at z 12, level with the fender underside at the bow, assumed) and
the column is flagged; a point beyond y 88 also widens the body (spec width 176).
Categories, measured from the drive-wheel contact in the standing pose (lowest points of the posed tyre):
  behind          dx < -18 and |dy| <= 15
  outboard        |dx| <= 20 and dy > 15
  ahead-outboard  dx > 20 and dy >= 8
A candidate also needs its sensor body (9 x 9 x 4 mm above the face) clear of the wheel and swing arm over the whole
hip range.
Assumptions: VL6180X-class sensor, about 25 deg full cone (half-angle 12.5 deg, the datasheet's emitter / collector
cone); the sensor board and its pocket are not modelled here (cliff_sensors_x4 is left out of the obstacles).
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as C  # noqa: E402
import manifold3d as m3  # noqa: E402
from risha_cad import export, kin  # noqa: E402

CONE_DEG = 12.5
BLOCK_MM3 = 0.05
HOSTS = ("fender_left", "glide_tub", "bow_skirt_bumper", "stern_skeg")


def main():
    rows = json.load(open(os.path.join(C.OUT, "parts.json")))["parts"]
    poses = json.load(open(os.path.join(C.OUT, "poses.json")))
    meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
    by = {r["name"]: r for r in rows}
    mf = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in rows
          if r["name"] != "cliff_sensors_x4" and r["kind"] not in ("visual",)}
    hostU = C.union([mf[h] for h in HOSTS])
    out = {"generated_by": "cad/cliff.py", "cone_half_angle_deg": CONE_DEG, "block_mm3": BLOCK_MM3, "poses": {}, "candidates": []}
    LTs = {p: {k: np.array(v, float) for k, v in poses[p]["link_transforms"].items()} for p in ("sit", "stand", "tall")}
    posed = {}
    for p, LT in LTs.items():
        posed[p] = {}
        for n, m in mf.items():
            T = LT.get(by[n]["link"], np.eye(4))
            mm = C.moved(m, T)
            lo, hi = C.bounds(mm)
            posed[p][n] = (mm, lo, hi)
        V = np.vstack([meshes[b["mesh_key"]].vertices for b in by["hub_motor_left"]["bodies"]])
        T = LT.get(by["hub_motor_left"]["link"], np.eye(4))
        W = V @ T[:3, :3].T + T[:3, 3]
        zl = W[:, 2].min()
        pt = W[W[:, 2] < zl + 0.3]
        out["poses"][p] = {"wheel_contact_left_mm": [round(float(pt[:, 0].mean()), 1), round(float(pt[:, 1].mean()), 1), round(float(zl), 2)],
                           "chassis_pitch_deg": round(math.degrees(math.atan2(-LT["chassis"][2, 0], LT["chassis"][0, 0])), 2) if "chassis" in LT else 0.0}
    wc = out["poses"]["stand"]["wheel_contact_left_mm"]
    t = math.tan(math.radians(CONE_DEG))

    def cone_world(p, s):
        LT = LTs[p]
        T = LT.get("chassis", np.eye(4))
        sw = T[:3, :3] @ s + T[:3, 3]
        ax = T[:3, :3] @ np.array([0, 0, -1.0])
        L = (sw[2] - 0.5) / max(-ax[2], 1e-6) + 2.0
        c = m3.Manifold.cylinder(L, 0.3, 0.3 + L * t, 32)            # along +z from 0 to L
        R = np.diag([1.0, -1.0, -1.0])                                # turn it to point down (-z) in the chassis frame
        M = np.eye(4)
        M[:3, :3] = T[:3, :3] @ R
        M[:3, 3] = T[:3, :3] @ (s + np.array([0, 0, -0.5])) + T[:3, 3]
        return C.moved(c, M), sw

    # sensor body: a 9 x 9 x 4 mm board-and-holder block above the face; it must stay clear of the wheel and swing arm
    # over the whole hip range (chassis frame) - chassis parts are its host, so they are not obstacles to it
    from risha_cad.core import joint
    hr = joint("HL")["range_deg"]
    sweep = []
    for a in np.arange(hr[0], hr[1] + 0.01, 1.0):
        T = kin.link_transforms({"HL": float(a)})
        sweep.append(C.moved(mf["hub_motor_left"], T["hub_motor_left"]))
        sweep.append(C.moved(mf["swing_arm_left"], T["swing_arm_left"]))
    sweepU = C.union(sweep)
    out["sensor_body_mm"] = [9, 9, 4]
    out["hip_range_deg"] = hr
    for x in np.arange(-10, 121, 2.5):
        for y in np.arange(56, 101, 4.0):
            col = hostU ^ m3.Manifold.cube([1.0, 1.0, 46.0]).translate([x - 0.5, y - 0.5, -1.0])
            if not col.is_empty() and col.volume() > 1e-3:
                z, mount = round(float(C.bounds(col)[0][2]), 1), "flush in chassis underside"
            else:
                z, mount = 12.0, "needs a pod or bracket (no chassis part above)"
            s = np.array([x, y, z])
            body = m3.Manifold.cube([9.0, 9.0, 4.0]).translate([x - 4.5, y - 4.5, z])
            bw = float((body ^ sweepU).volume())
            res = {"chassis_xyz_mm": [float(x), float(y), round(z, 1)], "mount": mount, "widens_body": bool(y + 4.5 > 88.0),
                   "body_hits_wheel_or_arm_over_hip_range_mm3": round(bw, 2)}
            for p in ("sit", "stand", "tall"):
                cone, sw = cone_world(p, s)
                clo, chi = C.bounds(cone)
                hits = {}
                for n, (m, lo, hi) in posed[p].items():
                    if np.any(hi < clo) or np.any(lo > chi):
                        continue
                    v = float((cone ^ m).volume())
                    if v > BLOCK_MM3:
                        hits[n] = round(v, 2)
                pc = out["poses"][p]["wheel_contact_left_mm"]
                res[p] = {"world_xyz_mm": [round(float(v), 1) for v in sw], "height_above_floor_mm": round(float(sw[2]), 1),
                          "dx_from_wheel_contact_mm": round(float(sw[0] - pc[0]), 1), "dy_outboard_of_wheel_contact_mm": round(float(sw[1] - pc[1]), 1),
                          "clear": not hits, "blocked_by": hits}
            dx, dy = res["stand"]["dx_from_wheel_contact_mm"], res["stand"]["dy_outboard_of_wheel_contact_mm"]
            cat = "behind" if dx < -18 and abs(dy) <= 15 else "outboard" if abs(dx) <= 20 and dy > 15 else "ahead-outboard" if dx > 20 and dy >= 8 else None
            res["category"] = cat
            out["candidates"].append(res)
    best = {}
    for cat in ("behind", "outboard", "ahead-outboard"):
        ok = [c for c in out["candidates"] if c["category"] == cat and c["stand"]["clear"] and c["tall"]["clear"] and c["body_hits_wheel_or_arm_over_hip_range_mm3"] <= BLOCK_MM3]
        flush = [c for c in ok if c["mount"].startswith("flush") and not c["widens_body"]]
        pick = lambda L: min(L, key=lambda c: math.hypot(c["stand"]["dx_from_wheel_contact_mm"], c["stand"]["dy_outboard_of_wheel_contact_mm"])) if L else None
        best[cat] = {"clear_candidates": len(ok), "clear_flush_inside_body": len(flush), "closest_clear": pick(ok), "closest_clear_flush_inside_body": pick(flush),
                     "x_range_clear_flush": [min(c["chassis_xyz_mm"][0] for c in flush), max(c["chassis_xyz_mm"][0] for c in flush)] if flush else None,
                     "y_range_clear_flush": [min(c["chassis_xyz_mm"][1] for c in flush), max(c["chassis_xyz_mm"][1] for c in flush)] if flush else None}
    out["best"] = best
    json.dump(out, open(os.path.join(C.OUT, "cliff-study.json"), "w"), indent=1)
    print("wheel contact (left):", {p: out["poses"][p] for p in out["poses"]})
    for cat, b in best.items():
        print("%-15s clear in stand+tall, body clear of the wheel sweep: %3d (flush, inside the body: %3d)" % (cat, b["clear_candidates"], b["clear_flush_inside_body"]))
        for lab in ("closest_clear_flush_inside_body", "closest_clear"):
            c = b[lab]
            if c:
                print("   %-32s chassis %s %s; stand h %.1f dx %+.1f dy %+.1f; tall h %.1f dx %+.1f dy %+.1f; sit clear %s" % (
                    lab, c["chassis_xyz_mm"], c["mount"], c["stand"]["height_above_floor_mm"], c["stand"]["dx_from_wheel_contact_mm"], c["stand"]["dy_outboard_of_wheel_contact_mm"],
                    c["tall"]["height_above_floor_mm"], c["tall"]["dx_from_wheel_contact_mm"], c["tall"]["dy_outboard_of_wheel_contact_mm"], c["sit"]["clear"]))
    # the spec's bow sensor as placed (z 24, inside the fender), for reference
    sb = np.array([100.0, 84.0, 24.0])
    ref = {}
    for p in ("sit", "stand", "tall"):
        cone, sw = cone_world(p, sb)
        ref[p] = {n: round(float((cone ^ m).volume()), 1) for n, (m, lo, hi) in posed[p].items() if float((cone ^ m).volume()) > BLOCK_MM3}
    out["spec_bow_sensor_view_blocked_by"] = ref
    print("spec bow sensor (100, 84, 24): view cone blocked by", ref)
    return 0


if __name__ == "__main__":
    sys.exit(main())
