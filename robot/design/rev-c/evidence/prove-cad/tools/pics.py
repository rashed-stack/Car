"""prove-cad lane pictures (run from robot/cad after build.py, CAD python; needs node + playwright + three.js):
  revc_three_quarter_front.png  sitting, exterior parts, three-quarter front (as render.py hero)
  revc_head_cutaway.png         render.py's cutaway scene (left halves cut away), camera framed on the head and neck top
  revc_underside_keel.png       sitting, seen from straight below, battery_L removed (the swap removes it first), with
                                the four keel screws of the spec bolt pattern drawn as pale cyan M4 heads (7 mm x 3 mm) under
                                the Glide plate; the screws are not CAD parts, they are drawn here at the spec positions.
Usage: python pics.py <out_dir> <three_root>"""
import json, os, subprocess, sys
import numpy as np, trimesh
out_dir, three = sys.argv[1], sys.argv[2]
sys.argv = sys.argv[:1]; sys.path.insert(0, os.getcwd())
import render as R
from risha_cad import export
from risha_cad.core import SPEC
os.makedirs(out_dir, exist_ok=True)
table, poses, meshes = R.load()
scn = os.path.join(out_dir, "_scenes"); os.makedirs(scn, exist_ok=True)
jobs = []
def job(name, items, pts, az, el, w=1600, h=1200, margin=1.1, **extra):
    path = os.path.join(scn, name + ".glb"); export.write_glb(path, items)
    j = R.camera(pts, az, el, aspect=w / h, margin=margin)
    j.update({"exposure": 0.78, "env": 0.5, "keyIntensity": 2.4, "glb": path, "out": os.path.join(out_dir, name + ".png"),
              "width": w, "height": h, "supersample": 2}); j.update(extra); jobs.append(j)
# 1 three-quarter front
it, pts = R.scene_items(table, poses, meshes, exterior_only=True)
job("revc_three_quarter_front", it, pts, 38, 13)
# 2 head cutaway, framed on the head and the neck top
it, _ = R.scene_items(table, poses, meshes, cutaway=True)
headp = {r["name"] for r in table["parts"] if r["link"] in ("head", "head_cradle", "wrist", "neck_upper")}
T = poses["sit"]["link_transforms"] if "link_transforms" in poses.get("sit", {}) else {}
P = []
for nm, m, c, f, M in it:
    if nm.split("/")[0] in headp:
        P.append((np.asarray(M)[:3, :3] @ m.vertices.T).T + np.asarray(M)[:3, 3])
job("revc_head_cutaway", it, np.vstack(P), 80, 6, margin=1.0)
# 3 underside with the keel screws
it, pts = R.scene_items(table, poses, meshes)
it = [x for x in it if not x[0].startswith("battery_L/")]
rows = {r["name"]: r for r in table["parts"]}
glo = rows["keel_plate_glide"]["bbox_mm"]["min"][2]
Tch = np.array(poses["sit"]["link_transforms"].get("chassis", np.eye(4).tolist())) if "link_transforms" in poses.get("sit", {}) else np.eye(4)
for i, (x, y) in enumerate(SPEC["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"]):
    hd = trimesh.creation.cylinder(radius=3.5, height=3.0, sections=40); hd.apply_translation([x, y, glo - 1.5])
    it.append(("keel_screw_%d/0" % i, hd, "frosted", "light", Tch))
job("revc_underside_keel", it, pts, 0, -89.9, ground=False)
jf = os.path.join(scn, "jobs.json"); json.dump(jobs, open(jf, "w"), indent=1)
r = subprocess.run(["node", os.path.join(os.getcwd(), "render", "render.js"), jf, three], capture_output=True, text=True)
print(r.stdout.strip()); print(r.stderr.strip()[-2000:])
