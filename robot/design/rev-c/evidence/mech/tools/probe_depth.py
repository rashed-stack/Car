import os, sys, json
import numpy as np
CAD = sys.argv[1]; sys.path.insert(0, CAD); os.chdir(CAD); sys.argv = sys.argv[:1]
import check as C
from risha_cad import export
from risha_cad.core import SPEC
table = json.load(open(os.path.join(C.OUT, "parts.json")))
meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
host = C.to_manifold(meshes["host:torso"])
D, SH = pm["depth_sensor"], pm["torso_shell"]
p0 = np.array([q for q in SPEC["parts"] if q["name"] == "depth_sensor"][0]["position_mm"], float)
lo, hi = C.bounds(D); print("current sensor at", p0, "bounds", lo.round(1), hi.round(1))
for x in (72, 73, 74, 75, 76):
    for z in (78, 80, 82, 84):
        T = np.eye(4); T[0, 3] = x - p0[0]; T[2, 3] = z - p0[2]
        d = C.moved(D, T)
        v, t, _ = C.contact(d, SH)
        out = float((d - host).volume())
        print("x %d z %d: vs torso_shell %.1f mm3 (%.2f deep); outside the torso %.1f mm3" % (x, z, v, t, out))
