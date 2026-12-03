"""Revision B: check the named expressive poses in spec.expressive_poses_deg against the built model.

    python expressive.py            (after build.py; writes out/expressive-poses.json)

For each pose: every joint inside the controller clamp (joint range less 2 degrees, safety_limits.joint_range); no
contact (check.py's contact rule: over 0.5 mm3 and 0.1 mm deep; review fix M2) between the head (shell, bill, eyes,
crest) and the body, tail or lower neck, or between the neck top and the body; the neck top (upper link, H1 and H2
servos, wrist bracket) and the head cradle clear of the head contents, the H3 servo included; nothing below the ground, except the soft
bill tip where the pose says it touches the surface (knock). Mesh-based, approximate to the mesh tolerance.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as C  # noqa: E402
from risha_cad import export, kin  # noqa: E402
from risha_cad.core import SPEC, joint  # noqa: E402

CLAMP = 2.0
OUT = os.path.join(C.OUT, "expressive-poses.json")


def main():
    table = json.load(open(os.path.join(C.OUT, "parts.json")))
    rows = table["parts"]
    meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
    pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in rows}
    host = {k.split(":")[1]: C.to_manifold(meshes[k]) for k in ("host:head", "host:torso", "host:hull")}
    grp = lambda names: C.union([pm[n] for n in names])
    HEAD = C.union([host["head"], pm["bill_core"], pm["eye_dome_left"], pm["eye_dome_right"]])
    TIP = pm["bill_tip"]
    CREST = pm["crest_blade"]
    BODY = C.union([host["torso"], host["hull"], pm["fender_left"], pm["fender_right"], pm["hub_motor_left"], pm["hub_motor_right"],
                    pm["stern_skeg"], pm["bow_skirt_bumper"]])
    TAIL = pm["tail"]
    LOWER = grp(["neck_lower_link", "servo_N2_neck_elbow"])
    UPPER = grp(["neck_upper_link", "servo_H1_head_yaw"])
    WRIST = grp(["servo_H2_head_pitch", "wrist_bracket"])     # review fix M2: the bracket moves with the H2 servo
    CRADLE = pm["head_cradle"]
    H3 = pm["servo_H3_head_roll"]
    INSIDE = grp(["head_frame_speaker_chamber", "speaker_driver", "eye_module_left", "eye_module_right",
                  "mic_array", "amplifier", "usb_hub_head", "camera_module", "camera_bridge_board", "crest_lever_assembly"])
    SHELL = grp(["head_shell_upper", "head_shell_lower"])

    poses = SPEC.get("expressive_poses_deg", {})
    if os.environ.get("RISHA_POSES"):          # trial poses while tuning
        poses = json.load(open(os.environ["RISHA_POSES"]))
    out = {}
    for name, P in poses.items():
        if name.startswith("_"):
            continue
        q = {k: float(v) for k, v in P.items() if k in ("N1", "N2", "H1", "H2", "H3", "T1")}
        T = kin.link_transforms(q)
        hits = {}
        for j, v in q.items():
            lo, hi = joint(j)["range_deg"]
            if not (lo + CLAMP - 1e-6 <= v <= hi - CLAMP + 1e-6):
                hits["%s %.1f outside the clamp [%.0f, %.0f]" % (j, v, lo + CLAMP, hi - CLAMP)] = 1
        hd = C.union([C.moved(HEAD, T["head"]), C.moved(CREST, T["crest"])])
        tip = C.moved(TIP, T["head"])
        top = C.union([C.moved(UPPER, T["neck_upper"]), C.moved(WRIST, T["wrist"])])
        cr = C.moved(CRADLE, T["head_cradle"])
        inside = C.union([C.moved(INSIDE, T["head"]), C.moved(SHELL, T["head"])])
        for lab, a, b in (("head / body", hd, BODY), ("bill tip / body", tip, BODY), ("head / tail", hd, C.moved(TAIL, T["tail"])),
                          ("head / lower neck", hd, C.moved(LOWER, T["neck_lower"])), ("neck top / body", C.union([top, cr]), BODY),
                          ("neck top / head contents", top, inside), ("neck top / H3 servo", top, C.moved(H3, T["head"])),
                          ("head cradle / head contents", cr, inside), ("head cradle / upper link", cr, C.moved(UPPER, T["neck_upper"]))):
            v = C.touching(a, b)
            if v:
                hits[lab] = round(v, 1)
        zmin_head = float(C.bounds(hd)[0][2])
        tip_b = C.bounds(tip)
        zmin_tip = float(tip_b[0][2])
        if zmin_head < -0.5:
            hits["head below the ground"] = round(zmin_head, 1)
        touch = P.get("touches_surface", False)
        if zmin_tip < -0.5 and not touch:
            hits["bill tip below the ground"] = round(zmin_tip, 1)
        if touch and not (-1.5 <= zmin_tip <= 1.5):
            hits["bill tip not at the surface (z %.1f)" % zmin_tip] = 1
        H = T["head"]
        out[name] = {"joints_deg": q, "free": not hits, "hits": hits,
                     "head_lowest_z_mm": round(zmin_head, 1), "bill_tip_lowest_z_mm": round(zmin_tip, 1),
                     "bill_tip_front_x_mm": round(float(tip_b[1][0]), 1),
                     "pitch_axis_mm": [round(float(v), 1) for v in (H @ np.array(joint("H2")["origin_mm"] + [1.0]))[:3]],
                     "what": P.get("what", "")}
        print("%-22s %s  %s" % (name, "FREE" if not hits else "BLOCKED", hits or ""), flush=True)
    json.dump({"generated_by": "cad/expressive.py", "spec_date": SPEC.get("date"), "clamp_deg": CLAMP,
               "contact_rule": {"volume_mm3": C.CONTACT_MM3, "mean_thickness_mm": C.CONTACT_THICK_MM},
               "poses": out}, open(OUT, "w"), indent=1)
    nfree = sum(1 for v in out.values() if v["free"])
    print("expressive poses: %d of %d free" % (nfree, len(out)))
    return 0 if nfree == len(out) else 1


if __name__ == "__main__":
    sys.exit(main())
