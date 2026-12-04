import os, sys, json
import numpy as np
CAD = sys.argv[1]; sys.path.insert(0, CAD); os.chdir(CAD); sys.argv = sys.argv[:1]
import check as C
from risha_cad import export, kin
table = json.load(open(os.path.join(C.OUT, "parts.json")))
meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
UP = C.union([pm["neck_upper_link"], pm["servo_H1_head_yaw"]])
DRV, CH = pm["speaker_driver"], pm["head_frame_speaker_chamber"]
def T(dx, dz):
    M = np.eye(4); M[0, 3] = dx; M[2, 3] = dz; return M
for dx, dz in [(0, 0), (-1, 0), (-2, 0), (-3, 0), (0, 1), (0, 2), (-1, 1), (-2, 1)]:
    worst, nhit = 0, 0
    for h1 in np.linspace(-152, 152, 13):
        for h3 in (-22, -11, 0, 11, 22):
            for h2 in (31, 33, 35, 37):
                Tm = kin.link_transforms(dict(H1=float(h1), H2=float(h2), H3=float(h3)))
                u = C.moved(UP, Tm["neck_upper"])
                v = C.touching(u, C.moved(DRV, Tm["head"] @ T(dx, dz)))
                if v:
                    nhit += 1; worst = max(worst, v)
    print("driver shift dx %+d dz %+d: %d of 260 poses touch, worst %.1f mm3" % (dx, dz, nhit, worst), flush=True)
# chamber with no shift
n = 0
for h1 in np.linspace(-152, 152, 13):
    for h3 in (-22, 0, 22):
        for h2 in (-32, 0, 33, 35, 37):
            Tm = kin.link_transforms(dict(H1=float(h1), H2=float(h2), H3=float(h3)))
            v = C.touching(C.moved(UP, Tm["neck_upper"]), C.moved(CH, Tm["head"]))
            if v: n += 1
print("chamber contacts:", n)
