"""P10: head width across the eyes, measured on the built model (sitting, head joints at zero).
Run from robot/cad after build.py:  cadenv python ../../tools/headwidth.py"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.getcwd())
sys.argv = sys.argv[:1]
import check as C
from risha_cad import export
rows = json.load(open(os.path.join(C.OUT, "parts.json")))["parts"]
M = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
out = {}
for r in rows:
    if r["link"] == "head" or r["name"].startswith("eye") or "head_shell" in r["name"]:
        V = np.vstack([M[b["mesh_key"]].vertices for b in r["bodies"]])
        out[r["name"]] = [round(float(V[:, 1].min()), 2), round(float(V[:, 1].max()), 2), round(float(V[:, 2].min()), 1), round(float(V[:, 2].max()), 1)]
for k, v in sorted(out.items(), key=lambda kv: kv[1][0]):
    print("%-28s y %7.2f .. %7.2f  (width %6.2f)  z %6.1f .. %6.1f" % (k, v[0], v[1], v[1] - v[0], v[2], v[3]))
ext = [r for r in rows if r["link"] == "head" and r.get("exterior")]
lo = min(out[r["name"]][0] for r in ext); hi = max(out[r["name"]][1] for r in ext)
print("head exterior parts:", [r["name"] for r in ext])
print("head width (exterior head parts, y extent): %.1f mm" % (hi - lo))
json.dump({"generated_by": "tools/headwidth.py", "parts_y_z_extent": out, "head_width_mm": round(hi - lo, 1)}, open(os.path.join(C.OUT, "headwidth.json"), "w"), indent=1)
