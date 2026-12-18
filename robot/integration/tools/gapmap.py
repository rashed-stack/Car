"""Real-gap map of the head joint (mm) on a built CAD, the source of integration/collision_free.json.

This is the poses lane's tool (design/rev-c/proposals-mind/evidence-poses/gapmap.py) taken into the
integration package so that collision_free.json can be rebuilt from the CAD at each revision. It needs
the CAD environment (CadQuery, manifold3d) and a built CAD folder (cad/build.py has written
cad/out/parts.json and the mesh cache cad/out/_tmp/meshes.npz).

For every head yaw H1 x head roll H3 x head pitch H2 it measures Manifold.min_gap between the neck-top
parts (upper link, H1 servo, H2 servo, wrist bracket) and the head parts (H3 servo, shell, speaker
chamber, camera) and keeps the smallest gap and the pair that gives it.

    <py-cad> integration/tools/gapmap.py --cad robot/cad OUT.json
    GM_H1=0 GM_H3=0 GM_LO=28 GM_HI=30 ...   # a smaller grid (environment variables, as the poses lane ran it)

Then: python3 integration/tools/make_collision_free.py OUT.json (writes integration/collision_free.json).
"""
import argparse
import json
import os
import sys
import time

import numpy as np


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--cad", required=True, help="a built CAD folder (robot/cad after cad/build.py)")
    a = ap.parse_args(argv)
    sys.path.insert(0, os.path.abspath(a.cad))
    import check as C                       # noqa: E402  (the CAD package's own check module)
    from risha_cad import export, kin       # noqa: E402
    t0 = time.time()
    table = json.load(open(os.path.join(C.OUT, "parts.json")))
    meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
    pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
    movers = {"upper link": ("neck_upper_link", "neck_upper"), "H1 servo": ("servo_H1_head_yaw", "neck_upper"),
              "H2 servo": ("servo_H2_head_pitch", "wrist"), "wrist bracket": ("wrist_bracket", "wrist")}
    heads = {"H3 servo": "servo_H3_head_roll", "head shell": ["head_shell_upper", "head_shell_lower"],
             "speaker chamber": ["head_frame_speaker_chamber", "speaker_driver"],
             "camera": ["camera_module", "camera_bridge_board"]}

    def g(n):
        return C.union([pm[x] for x in n]) if isinstance(n, list) else pm[n]
    H = {k: g(v) for k, v in heads.items()}
    rows = []
    H1s = [float(x) for x in os.environ.get("GM_H1", "0,45,90,148,-90,-148").split(",")]
    H3s = [float(x) for x in os.environ.get("GM_H3", "-18,0,18").split(",")]
    H2s = [float(x) for x in np.arange(float(os.environ.get("GM_LO", -30)), float(os.environ.get("GM_HI", 35)) + 1e-6,
                                       float(os.environ.get("GM_STEP", 1)))]
    for h1 in H1s:
        for h3 in H3s:
            for h2 in H2s:
                T = kin.link_transforms(dict(H1=h1, H2=h2, H3=h3))
                best = (99.0, "")
                for mk, (pn, ln) in movers.items():
                    am = C.moved(pm[pn], T[ln])
                    for hk, hm in H.items():
                        d = float(am.min_gap(C.moved(hm, T["head"]), 6.0))
                        if d < best[0]:
                            best = (d, mk + " / " + hk)
                rows.append(dict(H1=h1, H2=h2, H3=h3, gap_mm=round(best[0], 3), pair=best[1]))
        print("H1", h1, "done", round(time.time() - t0), flush=True)
    from risha_cad.core import SPEC_PATH as spec_path   # noqa: E402
    spec_rev = str(json.load(open(spec_path)).get("revision"))
    json.dump(dict(generated_by="integration/tools/gapmap.py (poses lane gapmap.py)",
                   spec_revision=spec_rev, grid=dict(H1=H1s, H3=H3s, H2=[H2s[0], H2s[-1], len(H2s)]), rows=rows),
              open(a.out, "w"), indent=0)


if __name__ == "__main__":
    main()
