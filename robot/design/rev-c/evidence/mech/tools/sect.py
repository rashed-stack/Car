"""Plot a section of STL parts: sect.py cad out.png axis value part1 part2 ..."""
import os, sys
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
cad, outp, ax, val = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
names = sys.argv[5:]
n = {"x": [1, 0, 0], "y": [0, 1, 0], "z": [0, 0, 1]}[ax]
keep = {"x": (1, 2), "y": (0, 2), "z": (0, 1)}[ax]
fig, a = plt.subplots(figsize=(8, 8))
for i, nm in enumerate(names):
    p = os.path.join(cad, "out", "stl", nm + ".stl")
    if not os.path.exists(p):
        p = os.path.join(cad, "out", "_tmp_stl", nm + ".stl")
    m = trimesh.load(p)
    o = [0, 0, 0]; o["xyz".index(ax)] = val
    s = m.section(plane_origin=o, plane_normal=n)
    if s is None: continue
    for seg in s.discrete:
        a.plot(seg[:, keep[0]], seg[:, keep[1]], lw=0.8, label=nm if seg is s.discrete[0] else None, color="C%d" % i)
a.set_aspect("equal"); a.grid(True, lw=0.3); a.legend(fontsize=7); a.set_title("%s = %g" % (ax, val))
fig.savefig(outp, dpi=110)
