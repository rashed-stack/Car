"""Locate regions thinner than 0.8 mm on printed STLs (same ray rule as check.py wall_thickness)."""
import os, sys
import numpy as np
CAD = sys.argv[1]; sys.path.insert(0, CAD); os.chdir(CAD)
names = sys.argv[2:]
sys.argv = sys.argv[:1]
import check as C
import trimesh
for nm in names:
    m = trimesh.load(os.path.join("out", "stl", nm + ".stl"))
    pts, fi = trimesh.sample.sample_surface(m, 20000, seed=1)
    nr = m.face_normals[fi]
    d = C._ray_first_hit(pts - nr * 1e-3, -nr, m.triangles)
    bad = np.isfinite(d) & (d < 0.8)
    print("%s: %.1f%% under 0.8 (n=%d)" % (nm, 100 * bad.mean(), len(d)))
    P = pts[bad]
    if len(P) == 0: continue
    # cluster by rounding to 6 mm cells
    from collections import defaultdict
    cl = defaultdict(list)
    for p, dd in zip(P, d[bad]):
        cl[tuple(np.round(p / 6.0).astype(int))].append((p, dd))
    big = sorted(cl.items(), key=lambda kv: -len(kv[1]))[:12]
    for k, v in big:
        a = np.array([x[0] for x in v]); t = np.array([x[1] for x in v])
        print("   %4d pts  centre %s  min %.2f  median %.2f" % (len(v), np.round(a.mean(0), 1), t.min(), np.median(t)))
