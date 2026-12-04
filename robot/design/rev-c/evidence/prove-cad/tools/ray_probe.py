"""Material in a 0.4 x 0.4 mm vertical column through each cliff sensor centre (chassis frame), per chassis part,
as separate z intervals (connected pieces), z -1 to 40."""
import json, os, sys
import numpy as np, manifold3d as m3
sys.argv = sys.argv[:1]; sys.path.insert(0, os.getcwd())
import check as C
from risha_cad import export
from risha_cad.core import SPEC
rows = [r for r in json.load(open(os.path.join(C.OUT, "parts.json")))["parts"] if r["link"] == "chassis" and r["kind"] != "visual"]
M = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
mf = {r["name"]: C.union([C.to_manifold(M[b["mesh_key"]]) for b in r["bodies"]]) for r in rows}
for s in SPEC["sensors"]:
    if not s["name"].startswith("cliff_"): continue
    x, y, z = s["position_mm"]
    col = m3.Manifold.cube([0.4, 0.4, 41.0]).translate([x - .2, y - .2, -1.0])
    res = {}
    for n, m in mf.items():
        k = col ^ m
        if k.is_empty() or k.volume() < 1e-4: continue
        res[n] = sorted([(round(float(C.bounds(p)[0][2]), 2), round(float(C.bounds(p)[1][2]), 2)) for p in k.decompose()], reverse=True)
    print(s["name"], s["position_mm"], res)
