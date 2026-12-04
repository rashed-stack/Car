"""Poses lane (revision C, brain side): check poses and the straight moves between them against the built model.

    python posecheck.py cases.json out.json

cases.json: {"cases": [{"name", "body": "sit|stand|tall", "waypoints": [{joint: deg}...], "tip_ground_ok": [i...]
             (waypoint indexes whose neighbourhood may put the soft bill tip on the floor), "path": true|false}]}
Joints not named in a waypoint are at the reference (rest) pose. Between consecutive waypoints the move is a straight line in
joint space (the spine moves every named joint over the same duration), sampled so that no joint moves more than STEP deg
between samples. Collision pairs and the contact rule are those of keepout.py / expressive.py (over 0.5 mm3 and 0.1 mm
mean depth), with the hub motors and swing arms placed for the body pose, the tail at its commanded T1, and the ground
under the robot for that pose. The head (not the tip) must stay 5 mm above the ground in free moves (keepout.py rule).
Clearance: Manifold.min_gap (mm, searched up to 12 mm) between the outside groups and between the neck top and the
head inside, at every waypoint.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

CASES, OUTF = sys.argv[1], sys.argv[2]
STEP = float(os.environ.get("PC_STEP", "1.0"))
sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as C  # noqa: E402
from risha_cad import export, kin  # noqa: E402

JN = ("N1", "N2", "H1", "H2", "H3", "T1")


def load():
    table = json.load(open(os.path.join(C.OUT, "parts.json")))
    meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
    pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in table["parts"]}
    host = {k.split(":")[1]: C.to_manifold(meshes[k]) for k in ("host:head", "host:torso", "host:hull")}
    grp = lambda names: C.union([pm[n] for n in names])
    return dict(
        HEAD=C.union([host["head"], pm["bill_core"], pm["eye_dome_left"], pm["eye_dome_right"]]), TIP=pm["bill_tip"],
        CREST=pm["crest_blade"],
        BODY=C.union([host["torso"], host["hull"], pm["fender_left"], pm["fender_right"], pm["stern_skeg"], pm["bow_skirt_bumper"]]),
        ARM_L=C.union([pm["swing_arm_left"]]), ARM_R=C.union([pm["swing_arm_right"]]),
        HUB_L=pm["hub_motor_left"], HUB_R=pm["hub_motor_right"],
        TAIL=pm["tail"], LOWER=grp(["neck_lower_link", "servo_N2_neck_elbow"]),
        UPPER=grp(["neck_upper_link", "servo_H1_head_yaw"]), WRIST=grp(["servo_H2_head_pitch", "wrist_bracket"]),
        CRADLE=pm["head_cradle"], H3=pm["servo_H3_head_roll"],
        INSIDE=grp(["head_frame_speaker_chamber", "speaker_driver", "eye_module_left", "eye_module_right",
                    "mic_array", "amplifier", "usb_hub_head", "camera_module", "camera_bridge_board", "crest_lever_assembly"]),
        SHELL=grp(["head_shell_upper", "head_shell_lower"]))


def body_q(name):
    p = kin.named_pose(name)
    return {k: p[k] for k in ("HL", "HR", "body_pitch")}


_BODY_CACHE = {}


def evaluate(G, q, body, tip_ok, gaps=False):
    T = kin.link_transforms(dict(q, **body))
    root = T["chassis"]
    key = tuple(sorted(body.items()))
    hd = C.union([C.moved(G["HEAD"], T["head"]), C.moved(G["CREST"], T["crest"])])
    tip = C.moved(G["TIP"], T["head"])
    top = C.union([C.moved(G["UPPER"], T["neck_upper"]), C.moved(G["WRIST"], T["wrist"])])
    cr = C.moved(G["CRADLE"], T["head_cradle"])
    inside = C.union([C.moved(G["INSIDE"], T["head"]), C.moved(G["SHELL"], T["head"])])
    if key not in _BODY_CACHE:      # the body, arms and hub motors do not move with the neck: one union per body pose
        _BODY_CACHE[key] = C.union([C.moved(G["BODY"], root), C.moved(G["ARM_L"], T["swing_arm_left"]), C.moved(G["ARM_R"], T["swing_arm_right"]),
                                    C.moved(G["HUB_L"], T["hub_motor_left"]), C.moved(G["HUB_R"], T["hub_motor_right"])])
    bodym = _BODY_CACHE[key]
    tail = C.moved(G["TAIL"], T["tail"])
    lower = C.moved(G["LOWER"], T["neck_lower"])
    out = {}
    ext = (("head/body", hd, bodym), ("bill tip/body", tip, bodym), ("head/tail", hd, tail), ("bill tip/tail", tip, tail),
           ("head/lower neck", hd, lower), ("neck top/body", C.union([top, cr]), bodym))
    inn = (("neck top/head contents", top, inside), ("neck top/H3 servo", top, C.moved(G["H3"], T["head"])),
           ("head cradle/head contents", cr, inside), ("head cradle/upper link", cr, C.moved(G["UPPER"], T["neck_upper"])))
    for lab, a, b in ext + inn:
        if not C.boxes_touch(C.bounds(a), C.bounds(b), pad=0.2):      # bounding boxes apart: no contact possible
            continue
        v = C.touching(a, b)
        if v:
            out[lab] = round(v, 1)
    zh = float(C.bounds(hd)[0][2])
    zt = float(C.bounds(tip)[0][2])
    if zh < 5.0:
        out["head ground"] = round(zh, 1)
    if zt < (-12.0 if tip_ok else 0.0):
        out["bill tip ground"] = round(zt, 1)
    res = {"hits": out, "head_z": round(zh, 1), "tip_z": round(zt, 1)}
    if gaps:
        go = {lab: round(float(a.min_gap(b, 12.0)), 2) for lab, a, b in ext[:1] + ext[2:]}
        gi = {lab: round(float(a.min_gap(b, 12.0)), 2) for lab, a, b in inn[:2] + inn[3:]}
        res["gap_outside_mm"], res["gap_inside_mm"] = min(go.values()), min(gi.values())
        res["gaps_mm"] = dict(go, **gi)
    return res


def main():
    t0 = time.time()
    G = load()
    cases = json.load(open(CASES))["cases"]
    pi_, pn = (int(x) for x in os.environ.get("PC_PART", "0/1").split("/"))
    cases = [c for i, c in enumerate(cases) if i % pn == pi_]
    bodies = {n: body_q(n) for n in ("sit", "stand", "tall")}
    rest = {j: kin.REFERENCE[j] for j in JN}
    out, nsamp = [], 0
    for c in cases:
        body = bodies[c.get("body", "sit")]
        wps = [dict(rest, **{k: float(v) for k, v in w.items() if k in JN}) for w in c["waypoints"]]
        tip_ok = set(c.get("tip_ground_ok", []))
        bad, wpres = [], []
        for i, w in enumerate(wps):
            r = evaluate(G, w, body, i in tip_ok, gaps=True)
            nsamp += 1
            wpres.append(dict(q={k: round(v, 2) for k, v in w.items()}, **r))
            if r["hits"]:
                bad.append(dict(where="waypoint %d" % i, q={k: round(v, 2) for k, v in w.items()}, hits=r["hits"]))
        if c.get("path", True):
            for i in range(len(wps) - 1):
                a, b = wps[i], wps[i + 1]
                d = max(abs(b[j] - a[j]) / (4.0 if j == "T1" else 1.0) for j in JN)   # the tail far from the head: 4 deg steps
                n = max(1, int(np.ceil(d / STEP)))
                for k in range(1, n):
                    f = k / n
                    q = {j: a[j] + f * (b[j] - a[j]) for j in JN}
                    ok_tip = (i in tip_ok) and (i + 1 in tip_ok)
                    r = evaluate(G, q, body, ok_tip)
                    nsamp += 1
                    if r["hits"]:
                        bad.append(dict(where="move %d->%d at %.2f" % (i, i + 1, f), q={j: round(v, 2) for j, v in q.items()}, hits=r["hits"]))
        go = min(x["gap_outside_mm"] for x in wpres)
        gi = min(x["gap_inside_mm"] for x in wpres)
        out.append(dict(name=c["name"], body=c.get("body", "sit"), free=not bad, n_blocked=len(bad), blocked=bad[:6],
                        min_gap_outside_mm=go, min_gap_inside_mm=gi, waypoints=wpres, source=c.get("source", "")))
        print("%-58s %-5s %s  gaps out %.2f in %.2f %s" % (c["name"], c.get("body", "sit"), "FREE" if not bad else "BLOCKED(%d)" % len(bad), go, gi,
                                                       (bad[0]["where"], bad[0]["hits"]) if bad else ""), flush=True)
    nfree = sum(1 for x in out if x["free"])
    json.dump(dict(generated_by="cad/posecheck.py (poses lane, private)", step_deg=STEP, samples=nsamp, seconds=round(time.time() - t0),
                   contact_rule={"volume_mm3": C.CONTACT_MM3, "mean_thickness_mm": C.CONTACT_THICK_MM}, cases=out), open(OUTF, "w"), indent=1)
    print("posecheck: %d of %d cases free, %d samples, %d s" % (nfree, len(out), nsamp, time.time() - t0))
    return 0 if nfree == len(out) else 1


if __name__ == "__main__":
    sys.exit(main())
