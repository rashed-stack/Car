"""Evidence pictures for the mech lane (run from robot/cad after build.py, with the CAD python):
  head_cutaway.png   centre section (y = 0) of the head and neck top at H2 = -32 and +37 deg (each limit plus 2 deg),
                     H1 = H3 = 0, with the smallest gap between the moving neck top and the head in each section
  underside_keel.png the Glide seen from below with the battery removed: every part's footprint, and the four 8 mm
                     driver columns of the revision C keel-screw pattern (green = clear by check.py's test)
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
sys.path.insert(0, os.getcwd())
sys.argv = sys.argv[:1]
import check as C
from risha_cad import export, kin
from risha_cad.core import SPEC, joint
out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(C.OUT, "pics")
os.makedirs(out_dir, exist_ok=True)
rows = json.load(open(os.path.join(C.OUT, "parts.json")))["parts"]
by = {r["name"]: r for r in rows}
M = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
import trimesh


def mesh(name, T=np.eye(4)):
    m = trimesh.util.concatenate([M[b["mesh_key"]].copy() for b in by[name]["bodies"]])
    m.apply_transform(T)
    return m


MOVING = ["neck_upper_link", "servo_H1_head_yaw", "servo_H2_head_pitch", "wrist_bracket", "head_cradle"]
HEAD = ["head_shell_upper", "head_shell_lower", "head_frame_speaker_chamber", "speaker_driver", "servo_H3_head_roll", "mic_array", "bill_core"]
cols = {"neck_upper_link": "#c0392b", "servo_H1_head_yaw": "#e67e22", "servo_H2_head_pitch": "#d35400", "wrist_bracket": "#8e44ad", "head_cradle": "#9b59b6",
        "head_shell_upper": "#34495e", "head_shell_lower": "#2c3e50", "head_frame_speaker_chamber": "#16a085", "speaker_driver": "#27ae60",
        "servo_H3_head_roll": "#2980b9", "mic_array": "#7f8c8d", "bill_core": "#95a5a6"}
lo, hi = joint("H2")["range_deg"]
fig, axs = plt.subplots(1, 2, figsize=(12, 6.2))
for ax, h2 in zip(axs, (lo - 2, hi + 2)):
    T = kin.link_transforms(dict(H2=float(h2)))
    secs = {}
    for nm in MOVING + HEAD:
        m = mesh(nm, T[by[nm]["link"]])
        s = m.section(plane_origin=[0, 0, 0], plane_normal=[0, 1, 0])
        if s is None:
            continue
        P = [seg[:, [0, 2]] for seg in s.discrete]
        secs[nm] = P
        for i, seg in enumerate(P):
            ax.fill(seg[:, 0], seg[:, 1], color=cols[nm], alpha=0.35 if nm in MOVING else 0.18, lw=0)
            ax.plot(seg[:, 0], seg[:, 1], color=cols[nm], lw=0.8, label=nm.replace("_", " ") if i == 0 else None)
    # smallest gap in this section between the moving group and the head group
    # gap measured from the neck top (upper link, H1 and H2 servos) only: the wrist bracket and head cradle are bolted
    # to the H3 servo by design (the INFO nesting in check.py), so their contact with it is not a clearance
    A = np.vstack([np.vstack(secs[n]) for n in MOVING[:3] if n in secs])
    B = np.vstack([np.vstack(secs[n]) for n in HEAD if n in secs])
    from scipy.spatial import cKDTree
    d, i = cKDTree(B).query(A)
    k = int(np.argmin(d))
    ax.plot([A[k, 0], B[i[k], 0]], [A[k, 1], B[i[k], 1]], "k-", lw=1.5)
    print("H2 %+.0f closest neck top to head %.2f mm" % (h2, d[k])); ax.annotate("closest, neck top to head: %.1f mm" % d[k], (A[k, 0], A[k, 1]), xytext=(10, -40), textcoords="offset points", fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.set_title("H2 %+.0f deg (limit %+.0f, plus 2 deg margin); H1 = H3 = 0; section y = 0" % (h2, lo if h2 < 0 else hi), fontsize=9)
    ax.set_aspect("equal"); ax.grid(True, lw=0.3); ax.set_xlabel("x mm (forward)"); ax.set_ylabel("z mm (up)")
    ax.set_xlim(-50, 110); ax.set_ylim(185, 300)
axs[1].legend(fontsize=6.5, loc="lower right", ncol=2)
fig.suptitle("Revision C head pitch: H2 axis 3 mm aft, 36 mm speaker driver, H3 servo 1 mm aft and 1 mm up (centre section, posed model)", fontsize=10)
fig.tight_layout()
p1 = os.path.join(out_dir, "head_cutaway.png")
fig.savefig(p1, dpi=100)
print(p1, os.path.getsize(p1))

# underside
rep = json.load(open(os.path.join(C.OUT, "check-report.json")))
ks = next(c for c in rep["checks"] if c["id"] == "keel_screw_access")
removed = set(ks["data"]["removed_for_swap"])
fig, ax = plt.subplots(figsize=(9, 7.5))
names = [r["name"] for r in rows if r["assembly"] == "glide" and r["kind"] not in ("visual",) and r["name"] not in removed]
names += [r["name"] for r in rows if r["name"].startswith("keel_plate")]
from shapely.geometry import Polygon
from shapely.ops import unary_union
glo = by["keel_plate_glide"]["bbox_mm"]["min"][2]
for j, nm in enumerate(sorted(set(names))):
    m = mesh(nm)
    tri = m.vertices[m.faces][:, :, :2]
    keep = m.vertices[m.faces][:, :, 2].min(axis=1) < glo
    polys = [Polygon(t) for t in tri[keep] if Polygon(t).area > 1e-4]
    if not polys:
        continue
    u = unary_union(polys)
    for g in getattr(u, "geoms", [u]):
        x, y = g.exterior.xy
        ax.fill(x, y, alpha=0.18, color="C%d" % (j % 10), lw=0)
        ax.plot(x, y, lw=0.5, color="C%d" % (j % 10))
        for hole in g.interiors:
            hx, hy = hole.xy
            ax.plot(hx, hy, lw=0.5, color="C%d" % (j % 10))
for s in ks["data"]["screws"]:
    x, y = s["screw_xy"]
    ok = not s["hits"]
    ax.add_patch(Circle((x, y), ks["data"]["driver_column_d_mm"] / 2, fill=False, lw=2, color="green" if ok else "red"))
    ax.annotate("(%+g, %+g)\n%s" % (x, y, "clear" if ok else "blocked"), (x, y), xytext=(8, 8), textcoords="offset points", fontsize=8,
                color="green" if ok else "red")
for nm in ("servo_HL_hip_left", "servo_HR_hip_right", "boost_18v_and_motor_switch"):
    r = by[nm]["bbox_mm"]
    ax.plot([r["min"][0], r["max"][0], r["max"][0], r["min"][0], r["min"][0]], [r["min"][1], r["min"][1], r["max"][1], r["max"][1], r["min"][1]], "k--", lw=0.8)
    ax.text(r["min"][0], r["max"][1] + 1, nm.replace("_", " "), fontsize=7)
ax.set_aspect("equal"); ax.grid(True, lw=0.3); ax.set_xlabel("x mm (forward)"); ax.set_ylabel("y mm (left)")
ax.invert_yaxis()
ax.set_title("Glide from below, battery removed (%s): the four keel-screw driver columns (8 mm)\n"
             "outlines = everything below the keel plate; dashed = hip servos and the turned boost board" % ", ".join(sorted(removed)), fontsize=9)
fig.tight_layout()
p2 = os.path.join(out_dir, "underside_keel.png")
fig.savefig(p2, dpi=100)
print(p2, os.path.getsize(p2))
