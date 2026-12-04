"""Poses lane: real-gap map (mm, Manifold.min_gap) between the neck top parts and the head parts over H1 x H2 x H3."""
import json, os, sys, time
import numpy as np
OUTF = sys.argv[1]; sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as C
from risha_cad import export, kin
t0 = time.time()
table = json.load(open(os.path.join(C.OUT, "parts.json")))
meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
movers = {"upper link": ("neck_upper_link", "neck_upper"), "H1 servo": ("servo_H1_head_yaw", "neck_upper"),
          "H2 servo": ("servo_H2_head_pitch", "wrist"), "wrist bracket": ("wrist_bracket", "wrist")}
heads = {"H3 servo": "servo_H3_head_roll", "head shell": ["head_shell_upper", "head_shell_lower"],
         "speaker chamber": ["head_frame_speaker_chamber", "speaker_driver"], "camera": ["camera_module", "camera_bridge_board"]}
def g(n): return C.union([pm[x] for x in n]) if isinstance(n, list) else pm[n]
H = {k: g(v) for k, v in heads.items()}
rows = []
H1s = [float(x) for x in os.environ.get("GM_H1", "0,45,90,148,-90,-148").split(",")]
H3s = [float(x) for x in os.environ.get("GM_H3", "-18,0,18").split(",")]
H2s = [float(x) for x in np.arange(float(os.environ.get("GM_LO", -30)), float(os.environ.get("GM_HI", 35)) + 1e-6, float(os.environ.get("GM_STEP", 1)))]
for h1 in H1s:
    for h3 in H3s:
        for h2 in H2s:
            T = kin.link_transforms(dict(H1=h1, H2=h2, H3=h3))
            best = (99.0, "")
            for mk, (pn, ln) in movers.items():
                a = C.moved(pm[pn], T[ln])
                for hk, hm in H.items():
                    d = float(a.min_gap(C.moved(hm, T["head"]), 6.0))
                    if d < best[0]: best = (d, mk + " / " + hk)
            rows.append(dict(H1=h1, H2=h2, H3=h3, gap_mm=round(best[0], 3), pair=best[1]))
    print("H1", h1, "done", round(time.time() - t0), flush=True)
json.dump(dict(generated_by="gapmap.py (poses lane)", rows=rows), open(OUTF, "w"), indent=0)
