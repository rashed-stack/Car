"""Wade side of P1, proposed changes tested on the envelope model (comparison probe, not a spec change):
 - pelvis shroud and pelvis deck: a 9 mm clearance hole at each screw column (removed from the test);
 - gait controller board: a 10 mm hole at each front screw column (cut from the board in the test);
 - hip roll servos: DY mm further outboard (env DY, default 1.5);
 - feet: inner edge trimmed FT mm (env FT, default 0: the test cuts the foot at |y| < 10 + FT).
Columns: 8 mm, from the floor (z -5) or from above the feet (z 15), up to the Wade keel plate underside."""
import json, os, sys
sys.argv = sys.argv[:1]
sys.path.insert(0, os.getcwd())
import numpy as np
import check as C
from risha_cad import export
from risha_cad.core import SPEC
DY = float(os.environ.get("DY", "1.5"))
t = json.load(open(os.path.join(C.OUT, "parts.json")))
rows = t["wade_parts"]; by = {r["name"]: r for r in rows}
M = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
pm = {r["name"]: C.union([C.to_manifold(M[b["mesh_key"]]) for b in r["bodies"]]) for r in rows}
pos = SPEC["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"]
for s, n in ((1, "servo_hip_roll_left"), (-1, "servo_hip_roll_right")):
    T = np.eye(4); T[1, 3] = s * DY
    pm[n] = C.moved(pm[n], T)
FT = float(os.environ.get("FT", "0"))
if FT:
    import manifold3d as m3
    cut = m3.Manifold.cube([200, 2 * (10 + FT), 40]).translate([-100, -(10 + FT), -10])
    for n in ("foot_left", "foot_right"):
        pm[n] = pm[n] - cut
g = pm["gait_controller"]
for x, y in pos:
    if x > 0:
        g = g - C._cyl(x, y, 150, 200, 5.0)
pm["gait_controller"] = g
print("gait controller volume left after the two 10 mm holes: %.0f of %.0f mm3" % (g.volume(), 60 * 40 * 14))
glo = by["keel_plate_wade"]["bbox_mm"]["min"][2]
for z0, lab in ((-5.0, "from the floor"), (15.0, "from above the feet")):
    for x, y in pos:
        col = C._cyl(x, y, z0, glo - 0.05, 4.0)
        hits = {}
        for r in rows:
            n = r["name"]
            if n in ("battery_S", "pelvis_shroud", "pelvis_frame") or n.startswith("keel_plate") or r["kind"] in ("soft", "visual"):
                continue
            v = C.touching(col, pm[n])
            if v:
                hits[n] = round(v, 1)
        print("%-20s screw (%+g, %+g): %s" % (lab, x, y, hits or "clear"))
