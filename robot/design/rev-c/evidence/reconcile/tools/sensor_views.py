"""prove-cad lane: view cone of every cliff_* sensor in the spec against the built model (sit, stand, tall).
Same cone and threshold as cad/cliff.py (12.5 deg half-angle, from 0.5 mm below the face to the floor, block > 0.05 mm3).
Also: is there a chassis part above each sensor face to mount it on (a 1 x 1 mm column within 3 mm above the face)?
Usage (from cad/):  python sensor_views.py  -> prints and writes out/sensor-views.json
"""
import json, math, os, sys
import numpy as np
CAD = os.getcwd(); sys.argv = sys.argv[:1]; sys.path.insert(0, CAD)
import check as C
import manifold3d as m3
from risha_cad import export
CONE_DEG, BLOCK = 12.5, 0.05
spec = json.load(open(os.path.join(CAD, "..", "design", "spec.json")))
sens = [s for s in spec["sensors"] if s["name"].startswith("cliff_")]
rows = json.load(open(os.path.join(C.OUT, "parts.json")))["parts"]
poses = json.load(open(os.path.join(C.OUT, "poses.json")))
meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
mf = {r["name"]: (r, C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]])) for r in rows
      if r["name"] != "cliff_sensors_x4" and r["kind"] != "visual"}
t = math.tan(math.radians(CONE_DEG))
out = {"cone_half_angle_deg": CONE_DEG, "block_mm3": BLOCK, "sensors": {}}
for s in sens:
    p0 = np.array(s["position_mm"], float)
    res = {"position_mm": s["position_mm"]}
    # mount: chassis-link parts within 3 mm above the face, in a 4 x 4 mm column
    col = m3.Manifold.cube([4.0, 4.0, 3.0]).translate([p0[0] - 2, p0[1] - 2, p0[2]])
    res["parts_within_3mm_above_face"] = sorted(n for n, (r, m) in mf.items() if r["link"] == "chassis" and (col ^ m).volume() > 1e-3)
    for p in ("sit", "stand", "tall"):
        LT = {k: np.array(v, float) for k, v in poses[p]["link_transforms"].items()}
        T = LT.get("chassis", np.eye(4))
        sw = T[:3, :3] @ p0 + T[:3, 3]
        ax = T[:3, :3] @ np.array([0, 0, -1.0])
        L = (sw[2] - 0.5) / max(-ax[2], 1e-6) + 2.0
        c = m3.Manifold.cylinder(L, 0.3, 0.3 + L * t, 32)
        M = np.eye(4); M[:3, :3] = T[:3, :3] @ np.diag([1.0, -1.0, -1.0]); M[:3, 3] = T[:3, :3] @ (p0 + [0, 0, -0.5]) + T[:3, 3]
        cone = C.moved(c, M)
        hits = {}
        for n, (r, m) in mf.items():
            mm = C.moved(m, LT.get(r["link"], np.eye(4)))
            v = float((cone ^ mm).volume())
            if v > BLOCK:
                hits[n] = round(v, 1)
        res[p] = {"face_height_mm": round(float(sw[2]), 1), "blocked_by_mm3": hits}
    out["sensors"][s["name"]] = res
    print("%-18s %-16s mount parts within 3 mm above: %s" % (s["name"], s["position_mm"], res["parts_within_3mm_above_face"] or "NONE"))
    for p in ("sit", "stand", "tall"):
        print("    %-5s face %5.1f mm  view blocked by: %s" % (p, res[p]["face_height_mm"], res[p]["blocked_by_mm3"] or "nothing"))
json.dump(out, open(os.path.join(C.OUT, "sensor-views.json"), "w"), indent=1)
