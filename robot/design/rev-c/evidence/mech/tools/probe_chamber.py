import os, sys, json
import numpy as np
CAD = sys.argv[1]; sys.path.insert(0, CAD); os.chdir(CAD)
sys.argv = sys.argv[:1] + []
import check as C
from risha_cad import export, kin
import keepout as K
table = json.load(open(os.path.join(C.OUT, "parts.json")))
meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
for (h1,h2,h3) in [(-101.33,-32,-22),(101.33,-32,22)]:
    T = kin.link_transforms(dict(H1=h1,H2=h2,H3=h3))
    for a in ("neck_upper_link","servo_H1_head_yaw"):
        A = C.moved(pm[a], T["neck_upper"])
        for b in ("servo_H3_head_roll",):
            B = C.moved(pm[b], T["head"])
            i = A ^ B
            v = i.volume()
            if v > 0.3:
                lo, hi = C.bounds(i)
                # express overlap centre in the head frame and the neck_upper frame
                c = (lo+hi)/2
                Hi = np.linalg.inv(T["head"]); Ui = np.linalg.inv(T["neck_upper"])
                ch = (Hi @ np.r_[c,1])[:3]; cu = (Ui @ np.r_[c,1])[:3]
                print((h1,h2,h3), a, b, round(v,1), "world", np.round(lo,1), np.round(hi,1), "head-frame", np.round(ch,1), "link-frame", np.round(cu,1))
