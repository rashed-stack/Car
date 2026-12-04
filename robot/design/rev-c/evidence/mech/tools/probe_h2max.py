import os, sys, json
import numpy as np
CAD = sys.argv[1]; sys.path.insert(0, CAD); os.chdir(CAD); sys.argv = sys.argv[:1]
import check as C
from risha_cad import export, kin
table = json.load(open(os.path.join(C.OUT, "parts.json")))
meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
UP = C.union([pm["neck_upper_link"], pm["servo_H1_head_yaw"]])
HEADC = C.union([pm[n] for n in ("speaker_driver", "head_frame_speaker_chamber", "head_shell_upper", "head_shell_lower")])
for h2 in np.arange(24, 38, 1.0):
    worst = 0; n = 0; where = None
    for h1 in np.linspace(-152, 152, 17):
        for h3 in (-22, -11, 0, 11, 22):
            Tm = kin.link_transforms(dict(H1=float(h1), H2=float(h2), H3=float(h3)))
            v = C.touching(C.moved(UP, Tm["neck_upper"]), C.moved(HEADC, Tm["head"]))
            if v:
                n += 1
                if v > worst: worst, where = v, (round(h1), h3)
    print("H2 %4.0f: %3d of 85 (H1,H3) blocked; worst %.1f mm3 at %s" % (h2, n, worst, where), flush=True)
