"""Revision C (mech lane): joint-limit margin check.

    python margin.py [margin_deg]      (after build.py; default margin 2 deg; writes out/margin-check.json)

Asks whether the model stays free of contact a stated margin BEYOND each limit, using exactly the collision groups
and the contact rule of check.py / expressive.py / keepout.py (over 0.5 mm3 and over 0.1 mm mean depth):

A. Head joints: the head sweep of check.py (neck top, H2 servo, wrist bracket and head cradle against the head shell,
   the H3 servo and the head contents) on a grid that runs from (range low - margin) to (range high + margin) for
   H1 (7 values), H2 (every 1 deg) and H3 (5 values), plus a 1-D H2 sweep every 0.5 deg with H1 and H3 at zero.
B. N1 alone and N2 alone, each over (range - margin, range + margin) every 2.5 deg, with check.py's pairs.
C. Every named expressive pose, each listed joint moved by -margin and +margin in turn (one joint at a time), with the
   collision pairs of expressive.py. The controller clamp and the ground test are not applied to these perturbed
   poses (a pose at a clamp limit is by definition outside it once moved); the knock pose's bill tip is allowed to
   reach 2 mm below the surface it touches.
The neck-and-head envelope (safety_limits.neck_head_keepout) is checked with margin by `KO_MARGIN=2 python keepout.py check`.
Sampled, mesh-based: samples cannot prove the space between them is free.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

MARGIN = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as C  # noqa: E402
import keepout as K  # noqa: E402
from risha_cad import export, kin  # noqa: E402
from risha_cad.core import SPEC, joint  # noqa: E402


def main():
    t0 = time.time()
    table = json.load(open(os.path.join(C.OUT, "parts.json")))
    meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
    pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
    G = K.load()
    grp = lambda names: C.union([pm[n] for n in names])
    UPPER = grp(["neck_upper_link", "servo_H1_head_yaw"])
    movers = {"upper link and H1 servo": (UPPER, "neck_upper"), "H2 servo": (pm["servo_H2_head_pitch"], "wrist"),
              "wrist bracket": (pm["wrist_bracket"], "wrist"), "head cradle": (pm["head_cradle"], "head_cradle")}
    head_groups = {
        "head shell": grp(["head_shell_upper", "head_shell_lower"]),
        "speaker chamber and driver": grp(["head_frame_speaker_chamber", "speaker_driver"]),
        "H3 servo": pm["servo_H3_head_roll"],
        "eye modules": grp(["eye_module_left", "eye_module_right"]),
        "head boards": grp(["mic_array", "amplifier", "usb_hub_head", "camera_module", "crest_lever_assembly", "camera_bridge_board"]),
    }
    skip = {("head cradle", "H3 servo")}

    def head_hits(h1, h2, h3):
        T = kin.link_transforms(dict(H1=h1, H2=h2, H3=h3))
        mv = {k: C.moved(m, T[lk]) for k, (m, lk) in movers.items()}
        out = {}
        for gname, g in head_groups.items():
            gg = C.moved(g, T["head"])
            for mname, m in mv.items():
                if (mname, gname) in skip:
                    continue
                v, t, _ = C.contact(m, gg)
                if v > C.CONTACT_MM3 and t > C.CONTACT_THICK_MM:
                    out["%s / %s" % (mname, gname)] = round(v, 1)
        for a_, b_ in (("head cradle", "upper link and H1 servo"), ("head cradle", "wrist bracket")):
            v = C.touching(mv[a_], mv[b_])
            if v:
                out["%s / %s" % (a_, b_)] = round(v, 1)
        return out

    res = {"generated_by": "cad/margin.py", "margin_deg": MARGIN, "contact_rule": {"volume_mm3": C.CONTACT_MM3, "mean_thickness_mm": C.CONTACT_THICK_MM}}
    R = {k: joint(k)["range_deg"] for k in ("N1", "N2", "H1", "H2", "H3")}
    # A1: 1-D H2 every 0.5 deg, from range - 6 to range + 6 so the free span is visible
    lo, hi = R["H2"]
    line = []
    for a in np.arange(lo - MARGIN - 4, hi + MARGIN + 4 + 1e-6, 0.5):
        h = head_hits(0.0, float(a), 0.0)
        line.append({"deg": round(float(a), 2), "hits": h})
    free = [q["deg"] for q in line if not q["hits"]]
    a = b = 0.0
    while round(a - 0.5, 2) in free:
        a = round(a - 0.5, 2)
    while round(b + 0.5, 2) in free:
        b = round(b + 0.5, 2)
    res["H2_1d"] = {"samples": line, "free_span_through_zero_deg": [a, b], "range_deg": [lo, hi],
                    "margin_low_deg": round(lo - a, 2), "margin_high_deg": round(b - hi, 2)}
    print("H2 alone: free %s of range %s -> margin %.1f below, %.1f above" % ([a, b], [lo, hi], lo - a, b - hi), flush=True)
    # A2: grid over the ranges extended by the margin
    h1s = sorted(set(np.round(np.linspace(R["H1"][0] - MARGIN, R["H1"][1] + MARGIN, 7), 2).tolist() + [0.0]))
    h2s = sorted(set(np.round(np.arange(R["H2"][0] - MARGIN, R["H2"][1] + MARGIN + 1e-6, 1.0), 2).tolist() + [R["H2"][1] + MARGIN]))
    h3s = sorted(set(np.round(np.linspace(R["H3"][0] - MARGIN, R["H3"][1] + MARGIN, 5), 2).tolist()))
    grid_bad, n = [], 0
    for h1 in h1s:
        for h3 in h3s:
            for h2 in h2s:
                n += 1
                h = head_hits(h1, h2, h3)
                if h:
                    grid_bad.append({"H1": h1, "H2": h2, "H3": h3, "hits": h})
        print("  head grid H1 %+.0f done, %d blocked so far" % (h1, len(grid_bad)), flush=True)
    res["head_grid"] = {"H1": h1s, "H2": h2s, "H3": h3s, "samples": n, "blocked": grid_bad}
    from collections import Counter
    cnt = Counter(k for q in grid_bad for k in q["hits"])
    res["head_grid"]["blockers"] = dict(cnt)
    print("head grid (ranges + %.0f deg): %d of %d blocked; by %s" % (MARGIN, len(grid_bad), n, dict(cnt)), flush=True)
    for q in grid_bad[:12]:
        print("    ", q, flush=True)
    # B: N1 and N2 alone, range +/- margin
    LOWER = grp(["neck_lower_link", "servo_N2_neck_elbow"])
    WRIST = grp(["servo_H2_head_pitch", "wrist_bracket"])
    torso_inside = [r["name"] for r in table["parts"] if r["link"] == "torso" and r["kind"] not in ("soft", "visual") and r["name"] != "servo_N1_neck_base"]
    nb = {"N1": [], "N2": []}
    for ang in np.arange(R["N1"][0] - MARGIN, R["N1"][1] + MARGIN + 1e-6, 2.5):
        T = kin.link_transforms(dict(N1=float(ang)))
        low = C.moved(LOWER, T["neck_lower"])
        h = {nm: round(v, 1) for nm in torso_inside for v in [C.touching(low, pm[nm])] if v}
        if h:
            nb["N1"].append({"deg": float(ang), "hits": h})
    for ang in np.arange(R["N2"][0] - MARGIN, R["N2"][1] + MARGIN + 1e-6, 2.5):
        T = kin.link_transforms(dict(N2=float(ang)))
        h = {}
        for an, bn in (("servo_H1_head_yaw", "servo_N2_neck_elbow"), ("servo_H1_head_yaw", "neck_lower_link"), ("neck_upper_link", "neck_lower_link")):
            v = C.touching(C.moved(pm[an], T["neck_upper"]), C.moved(pm[bn], T["neck_lower"]))
            if v:
                h["%s / %s" % (an, bn)] = round(v, 1)
        v = C.touching(C.moved(WRIST, T["wrist"]), C.moved(LOWER, T["neck_lower"]))
        if v:
            h["wrist / lower link"] = round(v, 1)
        if h:
            nb["N2"].append({"deg": float(ang), "hits": h})
    res["neck_single_joint"] = {"N1_range": R["N1"], "N2_range": R["N2"], "blocked": nb}
    print("N1 alone over range +/- %.0f: %d blocked; N2: %d blocked" % (MARGIN, len(nb["N1"]), len(nb["N2"])), flush=True)
    # C: named poses, each joint +/- margin
    poses = {k: v for k, v in SPEC["expressive_poses_deg"].items() if not k.startswith("_")}
    pres = {}
    for name, P in poses.items():
        q0 = {k: float(v) for k, v in P.items() if k in ("N1", "N2", "H1", "H2", "H3")}
        base = {"N1": kin.REFERENCE["N1"], "N2": kin.REFERENCE["N2"], "H1": 0.0, "H2": 0.0, "H3": 0.0}
        base.update(q0)
        bad = []
        for jn in q0:
            for d in (-MARGIN, MARGIN):
                q = dict(base)
                q[jn] = q[jn] + d
                h = K.hits(G, q, allow_tip_ground=True)
                h.pop("ground", None)
                if h:
                    bad.append({"joint": jn, "delta": d, "hits": h})
        pres[name] = {"joints": q0, "perturbed": 2 * len(q0), "blocked": bad}
        print("  pose %-18s %d perturbations, %d blocked %s" % (name, 2 * len(q0), len(bad), bad[:2] if bad else ""), flush=True)
    res["poses"] = pres
    nbad = sum(len(v["blocked"]) for v in pres.values())
    res["summary"] = {"H2_free_span": [a, b], "H2_margin_low": round(lo - a, 2), "H2_margin_high": round(b - hi, 2),
                      "head_grid_blocked": len(grid_bad), "head_grid_samples": n, "N1_blocked": len(nb["N1"]), "N2_blocked": len(nb["N2"]),
                      "pose_perturbations_blocked": nbad, "pose_perturbations": sum(v["perturbed"] for v in pres.values()),
                      "seconds": round(time.time() - t0)}
    ok = (lo - a >= MARGIN and b - hi >= MARGIN and not grid_bad and not nb["N1"] and not nb["N2"] and nbad == 0)
    res["pass"] = bool(ok)
    json.dump(res, open(os.path.join(C.OUT, "margin-check.json"), "w"), indent=1)
    t1 = time.time() - t0
    print("seconds", round(t1))
    print("margin check (%.0f deg): %s  %s" % (MARGIN, "PASS" if ok else "FAIL", json.dumps(res["summary"])))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
