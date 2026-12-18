"""Revision B (after audit, MF2): collision map of the neck and head over their clamped ranges, and a check of the
normal-build envelope that the spine enforces on JOINT_MOVE targets (spec safety_limits.neck_head_keepout).

    python keepout.py map       dense N1 x N2 map with 45 head corner settings -> out/keepout-map.json
    python keepout.py check     every point of the envelope grid, plus the straight joint-space paths from the
                                neutral pose to each named pose, must be free -> out/keepout-check.json

Same collision tests and contact rule as expressive.py (check.py: over 0.5 mm3 and 0.1 mm deep; review fix M2: the
wrist bracket, head cradle and H3 servo are in the test, and the 50 mm3 threshold is gone). Mesh-based and sampled: a sampled grid cannot prove
that the space between samples is free; the step is stated in the output.
"""
from __future__ import annotations

import itertools
import json
import os
import sys
import time

import numpy as np

MODE = sys.argv[1] if len(sys.argv) > 1 else "check"
sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as C  # noqa: E402
from risha_cad import export, kin  # noqa: E402
from risha_cad.core import SPEC, joint  # noqa: E402

CLAMP = 2.0


def load():
    table = json.load(open(os.path.join(C.OUT, "parts.json")))
    meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
    pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
    host = {k.split(":")[1]: C.to_manifold(meshes[k]) for k in ("host:head", "host:torso", "host:hull")}
    grp = lambda names: C.union([pm[n] for n in names])
    G = dict(
        HEAD=C.union([host["head"], pm["bill_core"], pm["bill_tip"], pm["eye_dome_left"], pm["eye_dome_right"]]),
        CREST=pm["crest_blade"],
        BODY=C.union([host["torso"], host["hull"], pm["fender_left"], pm["fender_right"], pm["hub_motor_left"], pm["hub_motor_right"],
                      pm["stern_skeg"], pm["bow_skirt_bumper"]]),
        TAIL=pm["tail"], LOWER=grp(["neck_lower_link", "servo_N2_neck_elbow"]),
        UPPER=grp(["neck_upper_link", "servo_H1_head_yaw"]), WRIST=grp(["servo_H2_head_pitch", "wrist_bracket"]),
        CRADLE=pm["head_cradle"], H3=pm["servo_H3_head_roll"],
        INSIDE=grp(["head_frame_speaker_chamber", "speaker_driver", "eye_module_left", "eye_module_right",
                    "mic_array", "amplifier", "usb_hub_head", "camera_module", "camera_bridge_board", "crest_lever_assembly"]),
        SHELL=grp(["head_shell_upper", "head_shell_lower"]))
    return G


def hits(G, q, allow_tip_ground=False):
    T = kin.link_transforms(q)
    hd = C.union([C.moved(G["HEAD"], T["head"]), C.moved(G["CREST"], T["crest"])])
    top = C.union([C.moved(G["UPPER"], T["neck_upper"]), C.moved(G["WRIST"], T["wrist"])])
    cr = C.moved(G["CRADLE"], T["head_cradle"])
    inside = C.union([C.moved(G["INSIDE"], T["head"]), C.moved(G["SHELL"], T["head"])])
    out = {}
    for lab, a, b in (("head/body", hd, G["BODY"]), ("head/tail", hd, C.moved(G["TAIL"], T["tail"])),
                      ("head/lower neck", hd, C.moved(G["LOWER"], T["neck_lower"])), ("neck top/body", C.union([top, cr]), G["BODY"]),
                      ("neck top/head contents", top, inside), ("neck top/H3 servo", top, C.moved(G["H3"], T["head"])),
                      ("head cradle/head contents", cr, inside), ("head cradle/upper link", cr, C.moved(G["UPPER"], T["neck_upper"]))):
        v = C.touching(a, b)
        if v:
            out[lab] = round(v, 1)
    z = float(C.bounds(hd)[0][2])
    if z < (-1.5 if allow_tip_ground else 5.0):      # 5 mm ground clearance required for the head in free moves
        out["ground"] = round(z, 1)
    return out


def clamp_range(j):
    lo, hi = joint(j)["range_deg"]
    return lo + CLAMP, hi - CLAMP


def head_corners(H2lo=None, H2hi=None, H1lim=None):
    h1lo, h1hi = clamp_range("H1")
    h2lo, h2hi = clamp_range("H2")
    h3lo, h3hi = clamp_range("H3")
    if H2lo is not None: h2lo = H2lo
    if H2hi is not None: h2hi = H2hi
    if H1lim is not None: h1lo, h1hi = -H1lim, H1lim
    return [dict(H1=a, H2=b, H3=c) for a in (h1lo, -90.0, 0.0, 90.0, h1hi) for b in (h2lo, 0.0, h2hi) for c in (h3lo, 0.0, h3hi)]


def main():
    t0 = time.time()
    G = load()
    KO = SPEC["safety_limits"].get("neck_head_keepout", {})
    if MODE == "map":
        n1s = np.arange(*clamp_range("N1"), 0.01)[::1]
        n1s = list(np.round(np.linspace(*clamp_range("N1"), 14), 1))
        n2s = list(np.round(np.linspace(*clamp_range("N2"), 15), 1))
        cells = []
        for n1 in n1s:
            for n2 in n2s:
                bad = {}
                for h in head_corners():
                    r = hits(G, dict(N1=n1, N2=n2, **h))
                    if r:
                        bad["%g/%g/%g" % (h["H1"], h["H2"], h["H3"])] = r
                cells.append(dict(N1=float(n1), N2=float(n2), n_head_blocked=len(bad), blocked=bad))
                print("N1 %6.1f N2 %6.1f  blocked head settings %2d %s" % (n1, n2, len(bad), sorted({k for v in bad.values() for k in v})), flush=True)
        json.dump(dict(generated_by="cad/keepout.py map", N1=[float(x) for x in n1s], N2=[float(x) for x in n2s],
                       head_settings=head_corners(), cells=cells, seconds=round(time.time() - t0)),
                  open(os.path.join(C.OUT, "keepout-map.json"), "w"), indent=1)
        return 0
    # check mode: the envelope from the spec (safety_limits.neck_head_keepout)
    E = dict(KO["envelope_deg"])
    # Revision C (mech lane): KO_MARGIN=m widens every limit of the envelope by m degrees (a stricter test: the
    # envelope must be free m degrees beyond each of its limits). Results go to out/keepout-margin-<part>.json.
    KM = float(os.environ.get("KO_MARGIN", "0") or 0)
    if KM:
        for k in ("N1", "N2", "H2"):
            E[k] = [E[k][0] - KM, E[k][1] + KM]
        for k in ("H1", "H3"):
            E[k] = [-(abs(E[k][1]) + KM), abs(E[k][1]) + KM]
        E["N1_plus_N2_max"] = E["N1_plus_N2_max"] + KM
        E["H2_max_base"] = E["H2_max_base"] + KM
    step = KO.get("check_step_deg", {"N1": 10.0, "N2": 5.0})
    part = os.environ.get("KO_PART", "0/1")
    pi_, pn = (int(x) for x in part.split("/"))

    def h2max(h1, h3):
        return min(E["H2"][1], E["H2_max_base"] - E["H2_per_abs_H1"] * abs(h1) - E["H2_per_abs_H3"] * abs(h3))

    def inside(q):
        return (E["N1"][0] - 1e-6 <= q["N1"] <= E["N1"][1] + 1e-6 and E["N2"][0] - 1e-6 <= q["N2"] <= E["N2"][1] + 1e-6
                and q["N1"] + q["N2"] <= E["N1_plus_N2_max"] + 1e-6 and abs(q["H1"]) <= E["H1"][1] + 1e-6 and abs(q["H3"]) <= E["H3"][1] + 1e-6
                and E["H2"][0] - 1e-6 <= q["H2"] <= h2max(q["H1"], q["H3"]) + 1e-6)

    heads = []
    for h1 in (-E["H1"][1], -90.0, -45.0, 0.0, 45.0, 90.0, E["H1"][1]):
        for h3 in (-E["H3"][1], 0.0, E["H3"][1]):
            for h2 in sorted({E["H2"][0], 0.0, round(h2max(h1, h3), 2)}):
                heads.append(dict(H1=h1, H2=h2, H3=h3))
    n1s = sorted(set([float(x) for x in np.arange(E["N1"][0], E["N1"][1] + 1e-6, step["N1"])] + [float(E["N1"][1])]))
    n2s = sorted(set([float(x) for x in np.arange(E["N2"][0], E["N2"][1] + 1e-6, step["N2"])] + [float(E["N2"][1])]))
    cells = [(a, b) for a in n1s for b in n2s if a + b <= E["N1_plus_N2_max"] + 1e-6]
    # the sloping edge N1 + N2 = max, sampled every 5 degrees of N1
    for a in np.arange(E["N1_plus_N2_max"] - E["N2"][1], E["N1"][1] + 1e-6, 5.0):
        b = E["N1_plus_N2_max"] - a
        if E["N2"][0] <= b <= E["N2"][1] and E["N1"][0] <= a <= E["N1"][1]:
            cells.append((float(a), float(b)))
    cells = sorted(set(cells))
    mine = [c for i, c in enumerate(cells) if i % pn == pi_]
    fails, n = [], 0
    for (n1, n2) in mine:
        for h in heads:
            n += 1
            q = dict(N1=n1, N2=n2, **h)
            r = hits(G, q)
            for t1 in clamp_range("T1"):          # the tail at either end of its clamp, against the head only
                T = kin.link_transforms(dict(q, T1=t1))
                v = C.touching(C.union([C.moved(G["HEAD"], T["head"]), C.moved(G["CREST"], T["crest"])]), C.moved(G["TAIL"], T["tail"]))
                if v:
                    r["head/tail at T1 %+.0f" % t1] = round(v, 1)
            if r:
                fails.append(dict(q, hits=r))
        print("cell N1 %6.1f N2 %6.1f done, %d blocked so far" % (n1, n2, len(fails)), flush=True)
    print("envelope part %s: %d cells, %d samples, %d blocked" % (part, len(mine), n, len(fails)), flush=True)
    for f in fails[:40]:
        print("  BLOCKED", f, flush=True)
    paths = {}
    if pi_ == 0 and not KM:
        # named poses and listed extra frames: inside the envelope or not; straight joint-space path from neutral, 20 steps
        neutral = {"N1": SPEC["expressive_poses_deg"]["neutral"]["N1"], "N2": SPEC["expressive_poses_deg"]["neutral"]["N2"], "H1": 0.0, "H2": 0.0, "H3": 0.0}
        targets = {k: v for k, v in SPEC["expressive_poses_deg"].items() if not k.startswith("_")}
        targets.update(KO.get("extra_frames_checked", {}))
        for name, P in targets.items():
            tgt = dict(neutral, **{k: float(v) for k, v in P.items() if k in neutral})
            bad = []
            for k in range(21):
                f = k / 20.0
                q = {j: neutral[j] + f * (tgt[j] - neutral[j]) for j in neutral}
                r = hits(G, q, allow_tip_ground=P.get("touches_surface", False) and k == 20)
                if r:
                    bad.append(dict(fraction=f, q={j: round(v, 1) for j, v in q.items()}, hits=r))
            paths[name] = dict(target=tgt, inside_envelope=bool(inside(tgt)), path_from_neutral_free=not bad, blocked=bad[:5])
            print("neutral -> %-22s inside envelope %-5s straight path %s %s" % (name, inside(tgt), "FREE" if not bad else "BLOCKED", bad[:2] if bad else ""), flush=True)
    res = dict(generated_by="cad/keepout.py check", part=part, envelope_deg=E, step_deg=step, head_settings=len(heads), cells=len(mine), samples=n,
               blocked=fails, envelope_free=not fails, named_pose_paths=paths, seconds=round(time.time() - t0),
               note="Sampled: N1 every %g deg, N2 every %g deg, plus the sloping edge every 5 deg; %d head settings per cell (H1 7 values, H3 3, H2 at "
                    "its minimum, 0 and the coupled maximum); tail at both clamp ends against the head. Samples cannot prove the space between them is "
                    "free" % (step["N1"], step["N2"], len(heads)))
    if KM:
        res["margin_deg"] = KM
    json.dump(res, open(os.path.join(C.OUT, ("keepout-margin-%d.json" if KM else "keepout-check-%d.json") % pi_), "w"), indent=1)
    ok = not fails and all(p["inside_envelope"] is False or p["path_from_neutral_free"] for p in paths.values())
    print("keepout check part %s: %s (%d s)" % (part, "PASS" if ok else "FAIL", time.time() - t0))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
