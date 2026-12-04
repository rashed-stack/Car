import os, sys, json
import numpy as np
CAD = sys.argv[1]; sys.path.insert(0, CAD); os.chdir(CAD); sys.argv = sys.argv[:1]
import check as C
from risha_cad import export, kin
import manifold3d as m3
table = json.load(open(os.path.join(C.OUT, "parts.json")))
meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
UP = C.union([pm["neck_upper_link"], pm["servo_H1_head_yaw"]])
SH = C.union([pm["head_shell_upper"], pm["head_shell_lower"], pm["crest_lever_assembly"], pm["mic_array"]])
def drv(r, x0, x1, zc):
    c = m3.Manifold.cylinder(x1 - x0, r, r, 96)       # along z
    T = np.array([[0, 0, 1, x0], [0, 1, 0, 0], [-1, 0, 0, zc]], float)   # z -> x
    return c.transform(T)
for (r, x0, x1, zc) in [(20, -28, -10, 244), (18, -28, -13, 246), (18, -28, -12, 245), (18, -29, -14, 247), (16, -28, -14, 247), (18, -30, -15, 245)]:
    D = drv(r, x0, x1, zc)
    vs = C.touching(D, SH)
    res = []
    for h2 in (33, 35, 37):
        n = 0; w = 0
        for h1 in np.linspace(-152, 152, 17):
            for h3 in (-22, -11, 0, 11, 22):
                Tm = kin.link_transforms(dict(H1=float(h1), H2=float(h2), H3=float(h3)))
                v = C.touching(C.moved(UP, Tm["neck_upper"]), C.moved(D, Tm["head"]))
                if v: n += 1; w = max(w, v)
        res.append("H2 %d: %d blocked (worst %.1f)" % (h2, n, w))
    print("driver d%d x %d..%d zc %d: vs shell/crest/mic %.1f mm3; %s" % (2 * r, x0, x1, zc, vs, "; ".join(res)), flush=True)
