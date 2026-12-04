import os, sys, math
CAD = sys.argv[1]; sys.path.insert(0, CAD); os.chdir(CAD)
import numpy as np
from risha_cad.core import *
from risha_cad import core
import trimesh
HP = PARAMS["head"]
sp = spec_part("head_shell"); c0 = sp["position_mm"]
a, b, c = [v / 2.0 for v in sp["bbox_mm"]]
t, k, ex = HP["wall"], HP["egg_asymmetry"], HP["section_exponent"]
def mesh(s, tol=0.05):
    vs, fs = s.tessellate(tol, 0.1)
    return trimesh.Trimesh(np.array([[v.x, v.y, v.z] for v in vs]), np.array(fs))
E = mesh(egg(c0, a, b, c, k, exponent=ex)); Ei = mesh(egg(c0, a - t, b - t, c - t, k, exponent=ex))
for z in (229, 235, 250):
    so = E.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]).discrete[0]
    si = Ei.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]).discrete[0]
    from scipy.spatial import cKDTree
    d, _ = cKDTree(si[:, :2]).query(so[:, :2])
    j = np.argmin(d)
    print("z", z, "min dist outer->inner section %.2f at" % d.min(), np.round(so[j], 1))
    sel = (so[:, 1] > 40)
    print("   y>40 points:", np.round(so[sel][::3, :2], 1).tolist()[:20])
