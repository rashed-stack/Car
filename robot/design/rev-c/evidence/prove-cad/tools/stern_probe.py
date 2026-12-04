import json, math, os, sys
import numpy as np
sys.argv = sys.argv[:1]; sys.path.insert(0, os.getcwd())
import check as C, manifold3d as m3
from risha_cad import export
from risha_cad.core import SPEC
rows = {r["name"]: r for r in json.load(open(os.path.join(C.OUT, "parts.json")))["parts"]}
M = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
bb = [p for p in SPEC["parts"] if p.get("name") == "cliff_sensors_x4"] if isinstance(SPEC.get("parts"), list) else None
print("cliff part bbox:", bb[0]["bbox_mm"] if bb else "?")
for host, pos in (("stern_skeg", [-118, 28, 24]), ("fender_left", [100, 84, 24])):
    m = C.union([C.to_manifold(M[b["mesh_key"]]) for b in rows[host]["bodies"]])
    t = math.tan(math.radians(12.5)); L = pos[2] - 0.5 + 2
    c = m3.Manifold.cylinder(L, 0.3, 0.3 + L * t, 32)
    Mx = np.eye(4); Mx[:3, :3] = np.diag([1.0, -1, -1]); Mx[:3, 3] = np.array(pos) + [0, 0, -0.5]
    x = C.moved(c, Mx) ^ m
    lo, hi = C.bounds(x)
    print(host, "cone hit volume %.2f mm3, z %.2f..%.2f, x %.2f..%.2f, y %.2f..%.2f" % (x.volume(), lo[2], hi[2], lo[0], hi[0], lo[1], hi[1]))
    # material directly under sensor centre: vertical ray column 1x1
    col = m3.Manifold.cube([1.0, 1.0, 30.0]).translate([pos[0] - .5, pos[1] - .5, -2])
    y = col ^ m
    if not y.is_empty(): print("   material in 1x1 column below/at sensor: z %.2f..%.2f" % (C.bounds(y)[0][2], C.bounds(y)[1][2]))
