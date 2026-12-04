"""Poses lane: knock geometry on the revision C model. For (N2, H2) find the N1 where the soft bill tip first meets a
flat surface at height s (sitting, floor z 0), the lever (tip distance from the N1 axis, horizontal) and the head clearance."""
import json, os, sys
import numpy as np
OUTF = sys.argv[1]; sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as C
from risha_cad import export, kin
from risha_cad.core import joint
table = json.load(open(os.path.join(C.OUT, "parts.json")))
meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
host = C.to_manifold(meshes["host:head"])
HEAD = C.union([host, pm["bill_core"], pm["eye_dome_left"], pm["eye_dome_right"]])
TIP = pm["bill_tip"]
tipv = np.asarray(TIP.to_mesh().vert_properties)[:, :3]
headv = np.asarray(HEAD.to_mesh().vert_properties)[:, :3]
n1o = np.array(joint("N1")["origin_mm"], float)
def zmin(v, T):
    w = v @ T[:3, :3].T + T[:3, 3]
    i = np.argmin(w[:, 2]); return w[i]
def at(n1, n2, h2):
    T = kin.link_transforms(dict(N1=n1, N2=n2, H2=h2))["head"]
    return zmin(tipv, T), zmin(headv, T)
rows = []
for h2 in [float(x) for x in os.environ.get("KG_H2", "32,30,29,28,27,26,24").split(",")]:
    for n2 in [float(x) for x in os.environ.get("KG_N2", "52").split(",")]:
        for s in (-10.0, -2.5, 0.0, 10.0, 12.0, 25.0):
            lo, hi = 20.0, 90.0
            for _ in range(50):
                mid = 0.5 * (lo + hi)
                if at(mid, n2, h2)[0][2] > s: lo = mid
                else: hi = mid
            p, hz = at(lo, n2, h2)
            lever = float(np.hypot(p[0] - n1o[0], p[2] - n1o[2]))
            rows.append(dict(H2=h2, N2=n2, surface_mm=s, N1_contact=round(lo, 2), tip_xyz=[round(float(x), 1) for x in p],
                             lever_mm=round(lever, 1), head_lowest_z_mm=round(float(hz[2]), 1)))
            print(rows[-1], flush=True)
json.dump(dict(rows=rows), open(OUTF, "w"), indent=0)
