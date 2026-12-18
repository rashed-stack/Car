"""Revision C (mech lane, P8): centre of mass and static tip-over angles in the sitting, standing and tall poses, from
the posed model.

    python tip.py            (after build.py; writes out/tip.json)

Centre of mass: every spec row's mass spread over its modelled parts by volume, at their CAD centroids (as check.py's
side_tip_sitting), each part moved with its link's transform for the pose (out/poses.json; the neck keeps its sitting
pose, as in the spec). Spec rows with no solid are placed at their spec position on the chassis / torso.
Support: the lowest points of the posed contact parts, found from the meshes:
- sitting: the two front pads (centres) and the tail wheel (the spec's seated hip angle leaves the drive wheels just
  touching, carrying no load by the spec's definition, so they are not counted);
- standing and tall: the two tyre contact patches (patch centres) and the tail wheel.
The tail wheel is a double-row omni wheel that stands on one roller row at a time, so for each side the tail contact is
taken on the row AWAY from the tip side (the worst case). The figure on the centreline (the spec's old basis) is also given.
Angle about an edge = atan(horizontal distance from the centre of mass to the edge / height of the centre of mass).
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
from risha_cad import export  # noqa: E402
from risha_cad.core import SPEC  # noqa: E402


def hull2(pts):
    pts = sorted(set(map(tuple, pts)))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def edge_angles(support, com):
    hp = hull2([tuple(np.round(p, 4)) for p in support])
    out = []
    for i in range(len(hp)):
        a, b = np.array(hp[i]), np.array(hp[(i + 1) % len(hp)])
        e = b - a
        d = (e[0] * (com[1] - a[1]) - e[1] * (com[0] - a[0])) / np.linalg.norm(e)
        out.append({"edge": [a.round(1).tolist(), b.round(1).tolist()], "inside_mm": round(float(d), 1), "deg": round(math.degrees(math.atan2(d, com[2])), 2)})
    return out


def main():
    table = json.load(open(os.path.join(C.OUT, "parts.json")))
    rows = table["parts"]
    poses = json.load(open(os.path.join(C.OUT, "poses.json")))
    meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
    spec_rows = {p["name"]: p for p in SPEC["parts"]}
    groups = {}
    for r in rows:
        if r["spec_part"]:
            groups.setdefault(r["spec_part"], []).append(r)
    out = {"generated_by": "cad/tip.py", "basis": __doc__.strip().splitlines()[0], "poses": {}}
    for pname in ("sit", "stand", "tall"):
        LT = {k: np.array(v, float) for k, v in poses[pname]["link_transforms"].items()}

        def posed_pts(r, sel=None):
            T = LT.get(r["link"], np.eye(4))
            V = np.vstack([meshes[b["mesh_key"]].vertices for b in r["bodies"]])
            return V @ T[:3, :3].T + T[:3, 3]
        M, mom = 0.0, np.zeros(3)
        for g, rs in groups.items():
            if g not in spec_rows:
                continue
            mg = spec_rows[g]["mass_g"]
            vols, cents = [], []
            for r in rs:
                tm = [meshes[b["mesh_key"]] for b in r["bodies"]]
                v = sum(abs(t.volume) for t in tm)
                c = sum(t.center_mass * abs(t.volume) for t in tm) / max(v, 1e-9) if all(t.is_volume for t in tm) else np.vstack([t.vertices for t in tm]).mean(axis=0)
                T = LT.get(r["link"], np.eye(4))
                vols.append(v)
                cents.append(T[:3, :3] @ np.asarray(c) + T[:3, 3])
            vols = np.array(vols)
            for v, c in zip(vols, cents):
                mm = mg * v / max(vols.sum(), 1e-9)
                M += mm
                mom += mm * c
        for g, p in spec_rows.items():
            if g not in groups and p.get("assembly") in ("core", "glide") and p.get("position_mm"):
                link = "torso" if p.get("assembly") == "core" else "chassis"
                T = LT.get(link, np.eye(4))
                M += p["mass_g"]
                mom += p["mass_g"] * (T[:3, :3] @ np.array(p["position_mm"], float) + T[:3, 3])
        com = mom / M
        by = {r["name"]: r for r in rows}

        def patch(name, band=0.3):
            P = posed_pts(by[name])
            zl = P[:, 2].min()
            return P[P[:, 2] < zl + band], float(zl)
        tw, ztw = patch("tail_wheel")
        # the lowest roller may be on either row depending on the wheel's turn; the rows are symmetric, so the row
        # offset is the largest |y| centre found and both rows are taken at +/- that offset
        cs = [float(tw[sel][:, 1].mean()) for sel in (tw[:, 1] > 0, tw[:, 1] < 0) if sel.any()]
        yr = max(abs(v) for v in cs)
        rows_y = [yr, -yr]
        xt = float(tw[:, 0].mean())
        if pname == "sit":
            front = []
            for nm in ("front_pad_left", "front_pad_right"):
                P, z = patch(nm, 0.2)
                front.append([float(P[:, 0].mean()), float(P[:, 1].mean()), z])
        else:
            front = []
            for nm in ("hub_motor_left", "hub_motor_right"):
                P, z = patch(nm, 0.3)
                front.append([float(P[:, 0].mean()), float(P[:, 1].mean()), z])
        res = {"centre_of_mass_mm": com.round(1).tolist(), "mass_g": round(M, 1), "tail_contact": {"x": round(xt, 1), "rows_y": [round(v, 1) for v in rows_y], "z": round(ztw, 2)},
               "front_contacts": [[round(v, 1) for v in f] for f in front]}
        # worst row: left tip uses the right row and vice versa
        side = {}
        for lab, sgn in (("left", 1), ("right", -1)):
            ty = rows_y[1] if sgn > 0 else rows_y[0]
            sup = [f[:2] for f in front] + [[xt, ty]]
            ea = edge_angles(sup, com)
            # the side edge on this side: the edge from the front contact on this side to the tail
            fs = front[0] if sgn > 0 else front[1]
            e = [q for q in ea if any(abs(v[0] - round(fs[0], 1)) < 0.06 and abs(v[1] - round(fs[1], 1)) < 0.06 for v in q["edge"]) and any(abs(v[0] - round(xt, 1)) < 0.06 for v in q["edge"])]
            side[lab] = e[0]["deg"] if e else None
        cl = edge_angles([f[:2] for f in front] + [[xt, 0.0]], com)
        allw = edge_angles([f[:2] for f in front] + [[xt, rows_y[1]]], com) + edge_angles([f[:2] for f in front] + [[xt, rows_y[0]]], com)
        front_edge = [q for q in cl if abs(q["edge"][0][0] - q["edge"][1][0]) < 0.5]
        res.update({"side_tip_worst_row_deg": side, "side_tip_worst_deg": min(v for v in side.values() if v is not None),
                    "side_tip_centreline_deg": min(q["deg"] for q in cl if abs(q["edge"][0][0] - q["edge"][1][0]) > 0.5),
                    "forward_tip_deg": front_edge[0]["deg"] if front_edge else None,
                    "min_over_all_edges_deg": min(q["deg"] for q in allw),
                    "com_height_mm": round(float(com[2]), 1)})
        out["poses"][pname] = res
        print("%-5s CoM %s (mass %.0f g); side tip worst row %.2f deg (L %.2f / R %.2f), centreline %.2f; forward %.2f deg; tail rows y %s"
              % (pname, res["centre_of_mass_mm"], M, res["side_tip_worst_deg"], side["left"], side["right"], res["side_tip_centreline_deg"],
                 res["forward_tip_deg"] or float("nan"), res["tail_contact"]["rows_y"]), flush=True)
    rule = 20.0
    out["rule_deg"] = rule
    out["pass"] = all(p["side_tip_worst_deg"] >= rule for p in out["poses"].values())
    json.dump(out, open(os.path.join(C.OUT, "tip.json"), "w"), indent=1)
    print("tip rule (>= %.0f deg on the worst roller row, every pose): %s" % (rule, "PASS" if out["pass"] else "FAIL"))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
