#!/usr/bin/env python3
"""Checks on the CAD package that build.py wrote.  Run build.py first.

    python check.py            all checks (about three minutes)
    python check.py --quick    skip the STEP re-import and the pose sweeps

Writes out/check-report.json and CHECK_REPORT.md.  Interference, clearance and
sweep figures are computed on the triangle meshes of the exact solids (mesh
tolerance in params.json) with the manifold3d boolean library; they are
approximate to that tolerance.
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from risha_cad.core import SPEC, PARAMS, CAD_DIR, TMP_DIR, joint, spec_part, lm_range  # noqa: E402
from risha_cad import export, kin  # noqa: E402

import cadquery as cq  # noqa: E402
import manifold3d as m3  # noqa: E402

OUT = os.path.join(CAD_DIR, "out")
TMP = TMP_DIR
THRESH = 50.0   # mm3: overlaps below this are not reported

CHECKS: list[dict] = []


def add(cid, title, status, detail, data=None):
    CHECKS.append({"id": cid, "title": title, "status": status, "detail": detail, "data": data})
    print("[%s] %s: %s" % (status, title, detail), flush=True)


# ---------------------------------------------------------------------------
# mesh and manifold helpers
# ---------------------------------------------------------------------------
HULLED: list[str] = []


def to_manifold(mesh, label=""):
    v = np.ascontiguousarray(mesh.vertices, dtype=np.float32)
    f = np.ascontiguousarray(mesh.faces, dtype=np.uint32)
    try:
        mf = m3.Manifold(m3.Mesh(vert_properties=v, tri_verts=f))
        if mf.status() == m3.Error.NoError and not mf.is_empty() and mf.volume() > 0:
            return mf
    except Exception:  # noqa: BLE001
        pass
    HULLED.append(label)
    return m3.Manifold.hull_points(np.ascontiguousarray(mesh.vertices, dtype=np.float64))


def union(mfs):
    mfs = [x for x in mfs if x is not None]
    if len(mfs) == 1:
        return mfs[0]
    return m3.Manifold.batch_boolean(mfs, m3.OpType.Add)


def moved(mf, T):
    return mf.transform(np.ascontiguousarray(T[:3, :4], dtype=np.float64))


def overlap(a, b):
    return float((a ^ b).volume())


def bounds(mf):
    b = mf.bounding_box()
    return np.array(b[:3]), np.array(b[3:])


def boxes_touch(a, b, pad=0.0):
    (alo, ahi), (blo, bhi) = a, b
    return bool(np.all(alo - pad <= bhi) and np.all(blo - pad <= ahi))


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    with open(os.path.join(OUT, "parts.json")) as f:
        table = json.load(f)
    with open(os.path.join(OUT, "poses.json")) as f:
        poses = json.load(f)
    meshes = export.load_mesh_cache(os.path.join(TMP, "meshes.npz"))
    rows = table["parts"]
    by = {r["name"]: r for r in rows}

    part_mf = {}
    for r in rows:
        part_mf[r["name"]] = union([to_manifold(meshes[b["mesh_key"]], "%s body %d" % (r["name"], b["index"])) for b in r["bodies"]])
    host_mf = {k.split(":")[1]: to_manifold(meshes[k], k) for k in ("host:head", "host:torso", "host:hull")}

    def pose_T(name=None, **q):
        d = dict(kin.named_pose(name)) if name else {}
        d.update(q)
        return kin.link_transforms(d)

    # ---------------------------------------------------------------- 1 solids
    if not args.quick:
        bad, worst, n_files = [], (0.0, ""), 0
        for r in rows + table.get("wade_parts", []):
            path = os.path.join(OUT, r["files"]["step"])
            n_files += 1
            try:
                s = cq.importers.importStep(path).vals()
                comp = s[0] if len(s) == 1 else cq.Compound.makeCompound(s)
                sol = comp.Solids()
                vol = sum(q.Volume() for q in sol)
                ok = comp.isValid() and len(sol) >= 1 and all(q.Volume() > 0 for q in sol)
                dv = abs(vol - r["volume_mm3"]) / max(r["volume_mm3"], 1e-9)
                if dv > worst[0]:
                    worst = (dv, r["name"])
                if not ok or len(sol) != r["solids"]:
                    bad.append("%s (valid=%s, solids %d vs %d)" % (r["name"], comp.isValid(), len(sol), r["solids"]))
            except Exception as ex:  # noqa: BLE001
                bad.append("%s (import failed: %s)" % (r["name"], str(ex)[:60]))
        add("solids", "Every part STEP re-imports as valid solids with positive volume", "PASS" if not bad else "FAIL",
            "%d STEP files re-imported; %d problem(s)%s. Largest volume difference between the re-imported STEP and the build solid: %.2f %% (%s)"
            % (n_files, len(bad), (": " + "; ".join(bad)) if bad else "", 100 * worst[0], worst[1]),
            {"files": n_files, "problems": bad, "max_volume_difference": {"fraction": worst[0], "part": worst[1]}})
        notvalid = [r["name"] for r in rows if not r["valid"]]
        add("solids_build", "Every solid valid in the kernel at build time", "PASS" if not notvalid else "FAIL",
            "%d parts, %d bodies; invalid: %s" % (len(rows), sum(len(r["bodies"]) for r in rows), notvalid or "none"))
        nb = sum(len(r["bodies"]) for r in rows)
        for fn, npose in (("risha_glide_sit.step", 1), ("risha_glide_stand_tall.step", 2)):
            path = os.path.join(OUT, fn)
            if not os.path.exists(path):
                add("assembly_" + fn, "Assembly %s" % fn, "FAIL", "file missing")
                continue
            s = cq.importers.importStep(path).vals()
            comp = s[0] if len(s) == 1 else cq.Compound.makeCompound(s)
            nsol = len(comp.Solids())
            exp_sol = npose * sum(r["solids"] for r in rows)
            mesh = export.tessellate(comp, 0.5, 0.5)
            v = mesh.vertices
            info = {"solids": nsol, "expected_solids": exp_sol, "valid": bool(comp.isValid()), "bytes": os.path.getsize(path)}
            if npose == 1:
                info["bbox"] = [v.min(axis=0).round(2).tolist(), v.max(axis=0).round(2).tolist()]
            else:
                sh = PARAMS["step"]["tall_pose_shift_mm"][1]
                a, b = v[v[:, 1] < sh / 2], v[v[:, 1] >= sh / 2]
                info["bbox_stand"] = [a.min(axis=0).round(2).tolist(), a.max(axis=0).round(2).tolist()]
                info["bbox_tall_shifted"] = [b.min(axis=0).round(2).tolist(), b.max(axis=0).round(2).tolist()]
            ok = nsol == exp_sol and comp.isValid() and info["bytes"] < 5e6
            add("assembly_" + fn, "Assembly %s re-imports" % fn, "PASS" if ok else "FAIL",
                "%d solids (expected %d), valid=%s, %.2f MB" % (nsol, exp_sol, comp.isValid(), info["bytes"] / 1e6), info)

    # ---------------------------------------------------------------- 2 envelope
    env = SPEC["envelope_mm"]
    env_data = {}
    for pose, spec_h in (("sit", env["height"]), ("stand", env["notes"]["height_standing_crest_up"]), ("tall", env["notes"]["height_tall_pose_crest_up"])):
        T = pose_T(pose)
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        top_part = ("", -1e9)
        for r in rows:
            for b in r["bodies"]:
                v = meshes[b["mesh_key"]].vertices
                w = (T[r["link"]][:3, :3] @ v.T).T + T[r["link"]][:3, 3]
                lo, hi = np.minimum(lo, w.min(axis=0)), np.maximum(hi, w.max(axis=0))
                if w[:, 2].max() > top_part[1]:
                    top_part = (r["name"], float(w[:, 2].max()))
        size = hi - lo
        env_data[pose] = {"min": lo.round(2).tolist(), "max": hi.round(2).tolist(), "size_xyz": size.round(2).tolist(),
                          "spec_height": spec_h, "height_difference": round(float(hi[2] - spec_h), 2), "highest_part": top_part[0]}
    Tf = pose_T("sit", C1=min(joint("C1")["range_deg"]))
    zmax = max(float(((Tf[r["link"]][:3, :3] @ meshes[b["mesh_key"]].vertices.T).T + Tf[r["link"]][:3, 3])[:, 2].max()) for r in rows for b in r["bodies"])
    env_data["sit_crest_flat_height"] = {"model": round(zmax, 2), "spec": env["notes"]["height_sitting_crest_flat"], "difference": round(zmax - env["notes"]["height_sitting_crest_flat"], 2)}
    s = env_data["sit"]
    dd = {"height": s["max"][2] - env["height"], "width": s["size_xyz"][1] - env["width"], "depth": s["size_xyz"][0] - env["depth"]}
    env_data["sit"]["difference_from_envelope"] = {k: round(v, 2) for k, v in dd.items()}
    worst = max(abs(v) for v in dd.values())
    add("envelope_sit", "Sitting envelope against spec %d x %d x %d (depth x width x height), crest up" % (env["depth"], env["width"], env["height"]),
        "PASS" if worst <= 1.5 else "WARN",
        "model %.1f x %.1f x %.1f; differences depth %+.1f, width %+.1f, height %+.1f mm; crest flat %.1f against %d"
        % (s["size_xyz"][0], s["size_xyz"][1], s["max"][2], dd["depth"], dd["width"], dd["height"], zmax, env["notes"]["height_sitting_crest_flat"]), env_data["sit"])
    for pose in ("stand", "tall"):
        e = env_data[pose]
        add("envelope_" + pose, "Height %s, crest up, against spec %.0f" % ("standing" if pose == "stand" else "in the tall pose", e["spec_height"]),
            "PASS" if abs(e["height_difference"]) <= (1.5 if pose == "stand" else 3.5) else "WARN",
            "model %.1f mm (difference %+.1f); width %.1f, depth %.1f; highest part %s. The spec figure is the sitting height plus the rise at the collar; the model rotates the whole body about the tail-wheel axle, so the head also moves back and tips with the body"
            % (e["max"][2], e["height_difference"], e["size_xyz"][1], e["size_xyz"][0], e["highest_part"]), e)

    # ---------------------------------------------------------------- 3 print bed
    bed = sorted(PARAMS["print"]["bed_mm"])
    bedrows, nofit = [], []
    for r in rows:
        if r["printable"]:
            dims = sorted(r["bbox_mm"]["size"])
            fits = all(d <= b for d, b in zip(dims, bed))
            bedrows.append({"part": r["name"], "size_mm": r["bbox_mm"]["size"], "fits": fits})
            if not fits:
                nofit.append(r["name"])
    add("print_bed", "Every printed part fits a %d x %d x %d mm bed" % tuple(PARAMS["print"]["bed_mm"]), "PASS" if not nofit else "FAIL",
        "%d printed parts; largest is %s at %s mm; not fitting: %s" % (len(bedrows), max(bedrows, key=lambda q: max(q["size_mm"]))["part"],
                                                                     max(bedrows, key=lambda q: max(q["size_mm"]))["size_mm"], nofit or "none"), bedrows)

    # ---------------------------------------------------------------- 4 mass
    groups = {}
    for r in rows:
        if r["spec_part"]:
            groups.setdefault(r["spec_part"], []).append(r)
    mrows, flagged = [], []
    for sp, rs in groups.items():
        est = [q for q in rs if q["mass_est_g"] is not None]
        if not est:
            continue
        complete = len(est) == len(rs)
        tot = sum(q["mass_est_g"] for q in est)
        # revision B: items the spec row names as not modelled in the CAD are added to the estimate (like with like)
        _nm = spec_part(sp).get("mass_not_modelled_g", {}) if sp in [p["name"] for p in SPEC["parts"]] else {}
        tot_model = tot
        tot = tot + sum(_nm.values())
        spec_m = rs[0]["spec_mass_g"]
        dev = (tot - spec_m) / spec_m if spec_m else None
        note = PARAMS.get("mass_notes", {}).get(sp, "")
        if not complete and not note:
            note = "spec row also covers purchased or undetailed items; estimate is for the modelled printed portion only"
        row = {"spec_part": sp, "model_parts": [q["name"] for q in rs], "estimated_g": round(tot, 1), "spec_g": spec_m,
               "deviation": None if dev is None else round(dev, 3), "complete": complete, "note": note,
               "modelled_g": round(tot_model, 1), "not_modelled_g": _nm}
        mrows.append(row)
        if dev is not None and abs(dev) > 0.25 and complete:
            flagged.append("%s %+.0f%% (%.0f g against %.0f g)" % (sp, 100 * dev, tot, spec_m))
    est_total = sum(q["estimated_g"] for q in mrows)
    spec_total = sum(q["spec_g"] for q in mrows)
    add("mass", "Estimated mass of printed, machined and moulded parts against the spec part masses", "WARN" if flagged else "PASS",
        "%d spec rows compared; sum of estimates %.0f g (of which %.0f g are items the spec rows name as not modelled) against %.0f g in the spec for the same rows. Over 25%% off (rows fully modelled): %s"
        % (len(mrows), est_total, sum(sum(q["not_modelled_g"].values()) for q in mrows), spec_total, "; ".join(flagged) or "none"), mrows)

    # ---------------------------------------------------------------- 5 interference (sitting)
    nest = {}
    for a, b, why in PARAMS["intended_nesting"]["pairs"]:
        nest[frozenset((a, b))] = why
    bb = {n: bounds(mf) for n, mf in part_mf.items()}
    hard = [r for r in rows if r["kind"] not in ("soft", "visual")]
    found_pp, found_links, nested = [], [], []
    for ra, rb in itertools.combinations(hard, 2):
        both_purchased = ra["kind"] == "purchased" and rb["kind"] == "purchased"
        diff_link = ra["link"] != rb["link"]
        if not (both_purchased or diff_link):
            continue
        if not boxes_touch(bb[ra["name"]], bb[rb["name"]]):
            continue
        vol = overlap(part_mf[ra["name"]], part_mf[rb["name"]])
        if vol <= THRESH:
            continue
        rec = {"a": ra["name"], "b": rb["name"], "volume_mm3": round(vol, 0), "links": [ra["link"], rb["link"]], "kinds": [ra["kind"], rb["kind"]]}
        why = nest.get(frozenset((ra["name"], rb["name"])))
        if why:
            rec["intended"] = why
            nested.append(rec)
        elif both_purchased:
            found_pp.append(rec)
        else:
            found_links.append(rec)
    found_pp.sort(key=lambda q: -q["volume_mm3"])
    found_links.sort(key=lambda q: -q["volume_mm3"])
    add("interference_purchased", "Overlap between purchased-part envelopes, sitting pose (over %d mm3)" % THRESH, "WARN" if found_pp else "PASS",
        "%d pair(s): %s" % (len(found_pp), "; ".join("%s / %s %.0f mm3" % (q["a"], q["b"], q["volume_mm3"]) for q in found_pp) or "none"), found_pp)
    add("interference_links", "Overlap between parts on different links, sitting pose (over %d mm3, intended nestings excluded)" % THRESH,
        "WARN" if found_links else "PASS",
        "%d pair(s): %s" % (len(found_links), "; ".join("%s / %s %.0f mm3" % (q["a"], q["b"], q["volume_mm3"]) for q in found_links) or "none"), found_links)
    add("interference_nested", "Intended nestings found (listed in params.json)", "INFO",
        "%d pair(s): %s" % (len(nested), "; ".join("%s / %s %.0f mm3" % (q["a"], q["b"], q["volume_mm3"]) for q in nested)), nested)

    # parts that poke through the shell that should contain them
    prot = []
    for r in rows:
        if r["host"] in host_mf:
            body0 = to_manifold(meshes[r["bodies"][0]["mesh_key"]], r["name"])   # the envelope itself, without bosses or horns
            v_all = body0.volume()
            outside = float((body0 - host_mf[r["host"]]).volume())
            if outside > THRESH:
                prot.append({"part": r["name"], "host": r["host"], "outside_mm3": round(outside, 0), "share_of_part": round(outside / v_all, 3)})
    prot.sort(key=lambda q: -q["outside_mm3"])
    add("containment", "Internal parts that reach outside the outer surface of their shell (over %d mm3)" % THRESH, "WARN" if prot else "PASS",
        "%d part(s): %s" % (len(prot), "; ".join("%s %.0f mm3 outside the %s (%.0f%%)" % (q["part"], q["outside_mm3"], q["host"], 100 * q["share_of_part"]) for q in prot) or "none"), prot)
    ctx = table["context"]
    add("speaker_chamber", "Speaker chamber volume against the 60 cc in the spec", "WARN" if ctx["speaker_chamber_net_cc"] < 55 else "PASS",
        "modelled rear compartment: %.1f cc inside its walls, %.1f cc after the driver" % (ctx["speaker_chamber_gross_cc"], ctx["speaker_chamber_net_cc"]),
        {"gross_cc": ctx["speaker_chamber_gross_cc"], "net_cc": ctx["speaker_chamber_net_cc"], "spec_cc": 60})

    # crest blade against the head contents at its three detents
    cj = joint("C1")
    crest_rows = []
    others = [r["name"] for r in rows if r["link"] == "head" and r["kind"] not in ("soft", "visual") and r["name"] not in ("crest_lever_assembly",)]
    for det in (5.0, 35.0, 65.0):
        T = pose_T(None, C1=det)
        blade = moved(part_mf["crest_blade"], T["crest"])
        hits = {}
        for n in others:
            v = overlap(blade, part_mf[n])
            if v > THRESH:
                hits[n] = round(v, 0)
        crest_rows.append({"detent_deg": det, "hits": hits})
    anyhit = any(q["hits"] for q in crest_rows)
    add("crest", "Crest blade against the head shell and head contents at the 5, 35 and 65 degree detents", "WARN" if anyhit else "PASS",
        "; ".join("%g deg: %s" % (q["detent_deg"], ", ".join("%s %.0f mm3" % kv for kv in q["hits"].items()) or "free") for q in crest_rows)
        + ". Crown reference line %.1f deg below horizontal (see SPEC_ISSUES.md)" % ctx["crest_crown_line_below_horizontal_deg"], crest_rows)

    # ---------------------------------------------------------------- 6 ground clearance
    st = SPEC["stability"]
    fixed = [r for r in rows if r["link"] == "chassis" and not r["name"].startswith("front_pad")] + [by["torso_shell"]]
    clear = {}
    for pose in ("sit", "stand", "tall"):
        T = pose_T(pose)
        M = T["chassis"]

        def world(name, sel=None):
            vs = []
            for b in by[name]["bodies"]:
                v = meshes[b["mesh_key"]].vertices
                if sel is not None:
                    v = v[sel(v)]
                Tl = T[by[name]["link"]]
                vs.append((Tl[:3, :3] @ v.T).T + Tl[:3, 3])
            return np.vstack(vs)

        low = min(((float(world(r["name"])[:, 2].min()), r["name"]) for r in fixed), key=lambda q: q[0])
        tub = by["glide_tub"]
        d = {"lowest_fixed_point_mm": round(low[0], 2), "lowest_fixed_part": low[1],
             "hull_stern_mm": round(float(world("glide_tub", lambda v: v[:, 0] < -70)[:, 2].min()), 2),
             "hull_amidships_mm": round(float(world("glide_tub", lambda v: np.abs(v[:, 0]) < 12)[:, 2].min()), 2),
             "under_front_pads_mm": round(float((T["chassis"] @ np.array([kin.GEOM["front_pads_xy"][0][0], kin.GEOM["front_pads_xy"][0][1], 0.0, 1.0]))[2]), 2),
             "front_pad_lowest_edge_mm": round(float(world("front_pad_left")[:, 2].min()), 2),
             "skeg_mm": round(float(world("stern_skeg")[:, 2].min()), 2),
             "drive_wheel_bottom_mm": round(float(world("hub_motor_left")[:, 2].min()), 2),
             "tail_wheel_bottom_mm": round(float(world("tail_wheel")[:, 2].min()), 2),
             "body_pitch_deg": round(poses[pose]["joints_deg"]["body_pitch"], 2),
             "collar_rise_mm": round(float((M @ np.array(joint("N1")["origin_mm"] + [1.0]))[2] - joint("N1")["origin_mm"][2]), 2)}
        clear[pose] = d
    gs = st["ground_clearance_standing_mm"]
    c = clear["stand"]
    add("clearance_sit", "Sitting: belly clearance against spec %s mm; wheels and pads on the ground" % st["belly_clearance_sitting_mm"],
        "PASS" if abs(clear["sit"]["hull_amidships_mm"] - st["belly_clearance_sitting_mm"]) <= 0.5 and abs(clear["sit"]["under_front_pads_mm"]) < 0.2 else "WARN",
        "belly %.1f mm, lowest fixed point %.1f mm (%s), pads %.2f, drive wheels %.2f, tail wheel %.2f"
        % (clear["sit"]["hull_amidships_mm"], clear["sit"]["lowest_fixed_point_mm"], clear["sit"]["lowest_fixed_part"], clear["sit"]["under_front_pads_mm"],
           clear["sit"]["drive_wheel_bottom_mm"], clear["sit"]["tail_wheel_bottom_mm"]), clear["sit"])
    ok = abs(c["hull_amidships_mm"] - gs["mid"]) <= 0.6 and abs(c["under_front_pads_mm"] - gs["under_front_pads"]) <= 0.6 and c["lowest_fixed_point_mm"] >= 4.0
    add("clearance_stand", "Standing: clearance against spec (stern %.1f, amidships %.1f, under pads %.1f mm)" % (gs["stern"], gs["mid"], gs["under_front_pads"]),
        "PASS" if ok else "WARN",
        "model: hull stern %.1f, amidships %.1f, under the pad centres %.1f, skeg %.1f, lowest fixed point %.1f mm (%s); pitch %.2f deg (spec %.1f), collar rise %.1f mm (spec %.1f). The spec stern figure is for a square stern corner at z = 6; the modelled stern is rounded, so it sits higher"
        % (c["hull_stern_mm"], c["hull_amidships_mm"], c["under_front_pads_mm"], c["skeg_mm"], c["lowest_fixed_point_mm"], c["lowest_fixed_part"],
           c["body_pitch_deg"], st["stand_pitch_deg"], c["collar_rise_mm"], st["rise_at_collar_mm"]["stand"]), c)
    c = clear["tall"]
    add("clearance_tall", "Tall pose: lowest fixed point at least 4 mm off the ground (the audit's limit)",
        "PASS" if c["lowest_fixed_point_mm"] >= 4.0 else "WARN",
        "model: hull stern %.1f, amidships %.1f, under pads %.1f, skeg %.1f, lowest fixed point %.1f mm (%s); pitch %.2f deg (spec %.1f), collar rise %.1f mm (spec %.1f)"
        % (c["hull_stern_mm"], c["hull_amidships_mm"], c["under_front_pads_mm"], c["skeg_mm"], c["lowest_fixed_point_mm"], c["lowest_fixed_part"],
           c["body_pitch_deg"], st["tall_pitch_deg"], c["collar_rise_mm"], st["rise_at_collar_mm"]["tall"]), c)

    sk = {p_: clear[p_]["skeg_mm"] for p_ in ("sit", "stand", "tall")}
    _skc = spec_part("stern_skeg").get("clearance_mm")
    if _skc:
        # revision B states the measured skeg clearance per pose; the stated figures must match the model within 1 mm
        # and stay at or above the audit's 4 mm limit
        _ok = all(abs(sk[a] - _skc[b]) <= 1.0 for a, b in (("sit", "sitting"), ("stand", "standing"), ("tall", "tall"))) and min(sk.values()) >= 4.0
        add("clearance_skeg", "Skeg underside against the spec clearance_mm (sitting %.1f, standing %.1f, tall %.1f; at least 4 mm)" % (_skc["sitting"], _skc["standing"], _skc["tall"]),
            "PASS" if _ok else "WARN",
            "lowest skeg point: sitting %.1f, standing %.1f, tall %.1f mm" % (sk["sit"], sk["stand"], sk["tall"]), sk)
    else:
      add("clearance_skeg", "Skeg underside against the spec text 'keeps 15 mm or more in every pose'", "PASS" if min(sk["stand"], sk["tall"]) >= 15.0 else "WARN",
        "lowest skeg point: sitting %.1f, standing %.1f, tall %.1f mm. The modelled skeg starts at the stern (x = -88) with the spec rake (6 mm at x = -72 to 22 mm at x = -128)"
        % (sk["sit"], sk["stand"], sk["tall"]), sk)

    # fender against the hip range
    hl = joint("HL")
    fen = part_mf["fender_left"]
    hits = []
    for a in np.arange(hl["range_deg"][0], hl["range_deg"][1] + 0.01, 1.0):
        T = pose_T(None, HL=float(a))
        vol = overlap(moved(part_mf["hub_motor_left"], T["hub_motor_left"]), fen) + overlap(moved(part_mf["swing_arm_left"], T["swing_arm_left"]), fen)
        if vol > THRESH:
            hits.append(float(a))
    free = [a for a in np.arange(hl["range_deg"][0], hl["range_deg"][1] + 0.01, 1.0) if a not in hits]
    add("hip_range", "Wheel and swing arm against the fender over the hip range %s deg" % hl["range_deg"], "WARN" if hits else "PASS",
        "clear from %.0f to %.0f deg; wheel or arm meets the fender at: %s" % (min(free), max(free), ("%.0f to %.0f deg" % (min(hits), max(hits))) if hits else "nowhere"),
        {"colliding_deg": hits, "clear_deg": [min(free), max(free)]})

    # Wade envelope model with the duck fitted
    if table.get("wade_parts"):
        wz = poses["wade_ready"]["core_offset_mm"][2]
        wenv = SPEC["undercarriages"]["wade"]["envelope_with_duck_mm"]
        top = env_data["sit"]["max"][2] + wz
        wrows = table["wade_parts"]
        wid = max(max(abs(r["bbox_mm"]["min"][1]), abs(r["bbox_mm"]["max"][1])) for r in wrows) * 2
        low = min(r["bbox_mm"]["min"][2] for r in wrows)
        path = os.path.join(OUT, "risha_wade_ready.step")
        add("wade", "Wade envelope model with the duck fitted, ready stance", "PASS" if abs(top - wenv["height_ready_stance"]) <= 1.0 and os.path.getsize(path) < 5e6 else "WARN",
            "height crest up %.1f mm against %.0f in the spec; kit width %.1f mm against %s; lowest point %.2f mm; %d kit parts drawn; file %.2f MB. Envelope level only: boxes and plates at the spec positions"
            % (top, wenv["height_ready_stance"], wid, wenv["width"], low, len(wrows), os.path.getsize(path) / 1e6),
            {"height_mm": round(top, 1), "spec_height_mm": wenv["height_ready_stance"], "kit_width_mm": round(wid, 1), "parts": [r["name"] for r in wrows]})

    # ---------------------------------------------------------------- 7 neck and head sweep
    if not args.quick:
        sweep(rows, by, part_mf, host_mf, meshes)

    # ---------------------------------------------------------------- write
    if HULLED:
        add("mesh_fallback", "Bodies whose mesh was not watertight and were replaced by their convex hull in the mesh checks", "INFO", "; ".join(sorted(set(HULLED))))
    counts = {k: sum(1 for q in CHECKS if q["status"] == k) for k in ("PASS", "WARN", "FAIL", "INFO")}
    report = {"generated_by": "cad/check.py", "spec_date": SPEC.get("date"), "seconds": round(time.time() - t0, 1), "quick": args.quick,
              "threshold_mm3": THRESH, "counts": counts, "checks": CHECKS, "envelope": env_data, "clearance": clear}
    with open(os.path.join(OUT, "check-report.json"), "w") as f:
        json.dump(report, f, indent=1)
    write_markdown(report)
    print("checks: %s  (%.0f s)" % (counts, time.time() - t0))
    return 1 if counts["FAIL"] else 0


# ---------------------------------------------------------------------------
def sweep(rows, by, part_mf, host_mf, meshes):
    """Sample N1, N2, H1, H2, H3 over their ranges and report where solids collide."""
    def grp(names):
        return union([part_mf[n] for n in names])

    J = {k: joint(k)["range_deg"] for k in ("N1", "N2", "H1", "H2", "H3")}
    LOWER = grp(["neck_lower_link", "servo_N2_neck_elbow"])
    UPPER = grp(["neck_upper_link", "servo_H1_head_yaw"])
    WRIST = part_mf["servo_H2_head_pitch"]
    head_groups = {
        "head shell": grp(["head_shell_upper", "head_shell_lower"]),
        "speaker chamber and driver": grp(["head_frame_speaker_chamber", "speaker_driver"]),
        "H3 servo": part_mf["servo_H3_head_roll"],
        "eye modules": grp(["eye_module_left", "eye_module_right"]),
        "head boards (microphones, amplifier, hub, camera, crest housing)": grp(["mic_array", "amplifier", "usb_hub_head", "camera_module", "crest_lever_assembly"]),
    }
    HEAD_SOLID = union([host_mf["head"], part_mf["bill_core"], part_mf["bill_tip"], part_mf["eye_dome_left"], part_mf["eye_dome_right"]])
    CREST = part_mf["crest_blade"]
    BODY = union([host_mf["torso"], host_mf["hull"], part_mf["fender_left"], part_mf["fender_right"], part_mf["hub_motor_left"],
                  part_mf["hub_motor_right"], part_mf["stern_skeg"], part_mf["bow_skirt_bumper"]])
    TAIL = part_mf["tail"]
    torso_inside = [r["name"] for r in rows if r["link"] == "torso" and r["kind"] not in ("soft", "visual") and r["name"] != "servo_N1_neck_base"]
    TORSO_INSIDE = {n: part_mf[n] for n in torso_inside}

    def T_of(**q):
        return kin.link_transforms(q)

    # --- A. head joints: neck top (upper link with H1 servo, and the H2 servo) against the head
    def head_hits(h1, h2, h3):
        T = T_of(H1=h1, H2=h2, H3=h3)
        up, wr = moved(UPPER, T["neck_upper"]), moved(WRIST, T["wrist"])
        out = {}
        for gname, g in head_groups.items():
            gg = moved(g, T["head"])
            v = overlap(up, gg) + overlap(wr, gg)
            if v > THRESH:
                out[gname] = round(v, 0)
        return out

    ref_hits = head_hits(0, 0, 0)
    oned = {}
    for jn, others in (("H2", {}), ("H3", {}), ("H1", {})):
        lo, hi = J[jn]
        vals = list(np.arange(lo, hi + 0.01, 2.5 if jn != "H1" else 10.0))
        line = []
        for a in vals:
            q = {"H1": 0.0, "H2": 0.0, "H3": 0.0}
            q[jn] = float(a)
            h = head_hits(q["H1"], q["H2"], q["H3"])
            line.append({"deg": float(a), "hits": h})
        freev = [q["deg"] for q in line if not q["hits"]]
        # widest free interval that contains zero
        span = None
        if any(abs(v) < 1e-9 for v in freev):
            a = b = 0.0
            step = vals[1] - vals[0]
            while (a - step) in freev:
                a -= step
            while (b + step) in freev:
                b += step
            span = [float(a), float(b)]
        oned[jn] = {"samples": line, "free_span_through_zero_deg": span, "range_deg": [lo, hi]}
    grid = []
    # revision B: the grid spans the ranges the spec states, end points included
    def _grid(lo, hi, n):
        return sorted({float(round(v, 1)) for v in list(np.linspace(lo, hi, n)) + [0.0]})
    h1s = _grid(*J["H1"], 7)
    h2s = _grid(*J["H2"], 9)
    h3s = _grid(*J["H3"], 5)
    nfree = 0
    blockers = {}
    for h1 in h1s:
        for h2 in h2s:
            for h3 in h3s:
                h = head_hits(h1, h2, h3)
                grid.append({"H1": h1, "H2": h2, "H3": h3, "hits": h})
                if not h:
                    nfree += 1
                for k in h:
                    blockers[k] = blockers.get(k, 0) + 1
    add("sweep_head", "Head sweep: neck top (upper link, H1 and H2 servos) against the head shell and head contents",
        "WARN" if nfree < len(grid) else "PASS",
        "%d of %d sampled (H1, H2, H3) poses are free of collision. At the reference pose: %s. Free span through zero with the other two joints at zero: H2 %s of %s, H3 %s of %s, H1 %s of %s deg (step 2.5 deg for H2 and H3, 10 deg for H1). Poses blocked, by what is hit: %s"
        % (nfree, len(grid), ("; ".join("%s %.0f mm3" % kv for kv in ref_hits.items()) or "no contact"),
           oned["H2"]["free_span_through_zero_deg"], J["H2"], oned["H3"]["free_span_through_zero_deg"], J["H3"], oned["H1"]["free_span_through_zero_deg"], J["H1"],
           "; ".join("%s in %d" % kv for kv in sorted(blockers.items(), key=lambda q: -q[1])) or "none"),
        {"reference_hits": ref_hits, "one_joint_at_a_time": oned, "grid": grid, "grid_values": {"H1": h1s, "H2": h2s, "H3": h3s}})

    # --- B1. N1 alone: lower link and N2 servo against the torso shell and what is inside it
    n1_line = []
    for a in np.arange(J["N1"][0], J["N1"][1] + 0.01, 5.0):
        T = T_of(N1=float(a))
        low = moved(LOWER, T["neck_lower"])
        blo = bounds(low)
        h = {}
        for n, g in TORSO_INSIDE.items():
            if boxes_touch(blo, bounds(g)):
                v = overlap(low, g)
                if v > THRESH:
                    h[n] = round(v, 0)
        n1_line.append({"deg": float(a), "hits": h})
    free = [q["deg"] for q in n1_line if not q["hits"]]
    add("sweep_N1", "N1 sweep: lower neck link and N2 servo against the torso shell, frame and torso contents",
        "WARN" if len(free) < len(n1_line) else "PASS",
        "free at %s deg of range %s; first contacts: %s"
        % (_spans(free, 5.0), J["N1"], "; ".join("%+.0f deg: %s" % (q["deg"], ", ".join("%s %.0f mm3" % kv for kv in q["hits"].items())) for q in n1_line if q["hits"])[:900] or "none"),
        {"samples": n1_line, "collar_slot_n1_range_deg": PARAMS["torso"]["collar_slot_n1_range_deg"]})

    # --- B2. N2 alone: upper link and H1 servo against lower link and N2 servo
    n2_line = []
    for a in np.arange(J["N2"][0], J["N2"][1] + 0.01, 5.0):
        T = T_of(N2=float(a))
        up = moved(UPPER, T["neck_upper"])
        wr = moved(WRIST, T["wrist"])
        low = moved(LOWER, T["neck_lower"])
        h = {}
        for (an, am), (bn, bm) in ((("servo_H1_head_yaw", part_mf["servo_H1_head_yaw"]), ("servo_N2_neck_elbow", part_mf["servo_N2_neck_elbow"])),
                                   (("servo_H1_head_yaw", part_mf["servo_H1_head_yaw"]), ("neck_lower_link", part_mf["neck_lower_link"])),
                                   (("neck_upper_link", part_mf["neck_upper_link"]), ("neck_lower_link", part_mf["neck_lower_link"]))):
            v = overlap(moved(am, T["neck_upper"]), moved(bm, T["neck_lower"]))
            if v > THRESH:
                h["%s / %s" % (an, bn)] = round(v, 0)
        v = overlap(wr, low)
        if v > THRESH:
            h["servo_H2_head_pitch / lower link and N2 servo"] = round(v, 0)
        n2_line.append({"deg": float(a), "hits": h})
    free = [q["deg"] for q in n2_line if not q["hits"]]
    worst = max(n2_line, key=lambda q: sum(q["hits"].values()) if q["hits"] else 0)
    add("sweep_N2", "N2 sweep: upper link, H1 and H2 servos against the lower link and N2 servo", "WARN" if len(free) < len(n2_line) else "PASS",
        "free at %s deg of range %s; worst at %+.0f deg: %s"
        % (_spans(free, 5.0), J["N2"], worst["deg"], ", ".join("%s %.0f mm3" % kv for kv in worst["hits"].items()) or "none"), {"samples": n2_line})

    # --- B3. N1 x N2 grid with several head settings: head and neck top against the body, the tail, the lower neck and the ground
    n1s = _grid(*J["N1"], 8)
    n2s = _grid(*J["N2"], 7)
    heads = [(0, 0, 0), (0, J["H2"][0], 0), (0, J["H2"][1], 0), (90, 0, 0), (J["H1"][0], 0, 0), (0, 0, J["H3"][1])]
    cells = []
    for n1 in n1s:
        for n2 in n2s:
            for (h1, h2, h3) in heads:
                T = T_of(N1=n1, N2=n2, H1=h1, H2=h2, H3=h3)
                hd = union([moved(HEAD_SOLID, T["head"]), moved(CREST, T["crest"])])
                up = union([moved(UPPER, T["neck_upper"]), moved(WRIST, T["wrist"])])
                h = {}
                v = overlap(hd, BODY)
                if v > THRESH:
                    h["head / body"] = round(v, 0)
                v = overlap(hd, TAIL)
                if v > THRESH:
                    h["head / tail"] = round(v, 0)
                v = overlap(up, BODY)
                if v > THRESH:
                    h["neck top / body"] = round(v, 0)
                v = overlap(hd, moved(LOWER, T["neck_lower"]))
                if v > THRESH:
                    h["head / lower neck"] = round(v, 0)
                zmin = float(bounds(hd)[0][2])
                if zmin < -0.5:
                    h["head below the ground plane"] = round(zmin, 1)
                cells.append({"N1": n1, "N2": n2, "H1": h1, "H2": h2, "H3": h3, "hits": h, "head_min_z": round(zmin, 1)})
    free_cells = [q for q in cells if not q["hits"]]
    base = [q for q in cells if (q["H1"], q["H2"], q["H3"]) == (0, 0, 0)]
    table_rows = []
    for n1 in n1s:
        line = []
        for n2 in n2s:
            q = next(z for z in base if z["N1"] == n1 and z["N2"] == n2)
            line.append("free" if not q["hits"] else "/".join(sorted({k.split(" / ")[-1].replace("head below the ground plane", "ground") for k in q["hits"]})))
        table_rows.append(line)
    add("sweep_neck", "Neck sweep: head, bill, crest and neck top against the body, tail, lower neck and ground over N1 x N2 (six head settings)",
        "WARN" if len(free_cells) < len(cells) else "PASS",
        "%d of %d sampled poses are free of collision; with the head joints at zero %d of %d (N1, N2) cells are free. The N1 and N2 checks above apply on top of this"
        % (len(free_cells), len(cells), sum(1 for q in base if not q["hits"]), len(base)),
        {"N1_values": n1s, "N2_values": n2s, "head_settings_H1_H2_H3": heads, "cells": cells, "table_head_at_zero": table_rows})


def _spans(vals, step):
    if not vals:
        return "no sample"
    vals = sorted(vals)
    out, a, b = [], vals[0], vals[0]
    for v in vals[1:]:
        if abs(v - b - step) < 1e-6:
            b = v
        else:
            out.append((a, b))
            a = b = v
    out.append((a, b))
    return ", ".join("%+.0f to %+.0f" % s if s[0] != s[1] else "%+.0f" % s[0] for s in out)


# ---------------------------------------------------------------------------
def write_markdown(rep):
    L = []
    w = L.append
    w("# CAD check report")
    w("")
    w("Generated by `python check.py` from the files that `python build.py` wrote. Spec date %s. Run time %.0f s." % (rep["spec_date"], rep["seconds"]))
    w("Mesh-based figures (overlaps, clearances, sweeps) use the triangle meshes of the exact solids and are approximate to the mesh tolerance (%.2f mm)."
      % PARAMS["tessellation"]["render_tol"])
    w("Nothing here was tested on hardware.")
    w("")
    c = rep["counts"]
    w("**Result: %d pass, %d findings (WARN), %d fail, %d information.** A WARN is a finding about the design or the spec that the model exposes; a FAIL is a defect in the CAD package itself." % (c["PASS"], c["WARN"], c["FAIL"], c["INFO"]))
    w("")
    w("| Status | Check | Result |")
    w("|---|---|---|")
    for q in rep["checks"]:
        w("| %s | %s | %s |" % (q["status"], q["title"], q["detail"].replace("|", "/")))
    w("")
    by = {q["id"]: q for q in rep["checks"]}

    w("## Envelope by pose")
    w("")
    w("| Pose | Model depth x width x height (mm) | Spec height (mm) | Height difference (mm) | Highest part |")
    w("|---|---|---|---|---|")
    for pose in ("sit", "stand", "tall"):
        e = rep["envelope"][pose]
        w("| %s | %.1f x %.1f x %.1f | %.0f | %+.1f | %s |" % (pose, e["size_xyz"][0], e["size_xyz"][1], e["max"][2], e["spec_height"], e["height_difference"], e["highest_part"]))
    e = rep["envelope"]["sit_crest_flat_height"]
    w("")
    w("Sitting with the crest flat: %.1f mm against %.0f in the spec." % (e["model"], e["spec"]))
    w("")

    w("## Ground clearance by pose (mm)")
    w("")
    w("| Pose | Body pitch (deg) | Collar rise | Hull stern | Hull amidships | Under front pads | Skeg | Lowest fixed point | Drive wheel bottom | Tail wheel bottom |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for pose in ("sit", "stand", "tall"):
        d = rep["clearance"][pose]
        w("| %s | %.2f | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f (%s) | %.2f | %.2f |" % (pose, d["body_pitch_deg"], d["collar_rise_mm"], d["hull_stern_mm"], d["hull_amidships_mm"],
                                                                                 d["under_front_pads_mm"], d["skeg_mm"], d["lowest_fixed_point_mm"], d["lowest_fixed_part"],
                                                                                 d["drive_wheel_bottom_mm"], d["tail_wheel_bottom_mm"]))
    st = SPEC["stability"]
    w("")
    w("Spec: sitting belly %s mm; standing stern %s, amidships %s, under pads %s mm." % (st["belly_clearance_sitting_mm"], st["ground_clearance_standing_mm"]["stern"],
                                                                                 st["ground_clearance_standing_mm"]["mid"], st["ground_clearance_standing_mm"]["under_front_pads"]))
    w("")

    if "mass" in by:
        w("## Mass estimates against the spec")
        w("")
        w("Estimates from modelled volume, handbook density and the wall or infill rule in `params.json`. Not weighed.")
        w("")
        w("| Spec part | Model parts | Estimate (g) | Spec (g) | Deviation | Note |")
        w("|---|---|---|---|---|---|")
        for q in sorted(by["mass"]["data"], key=lambda z: -(abs(z["deviation"]) if z["deviation"] is not None else 0)):
            w("| %s | %s | %.1f | %s | %s | %s |" % (q["spec_part"], ", ".join(q["model_parts"]), q["estimated_g"], q["spec_g"],
                                                  "%+.0f%%" % (100 * q["deviation"]) if q["deviation"] is not None else "", q["note"]))
        w("")

    for cid, title in (("interference_purchased", "Purchased-part envelopes that overlap (sitting)"), ("interference_links", "Parts on different links that overlap (sitting)"),
                       ("interference_nested", "Intended nestings")):
        if cid in by and by[cid]["data"]:
            w("## " + title)
            w("")
            w("| Part A | Part B | Overlap (mm3) | Links | Note |")
            w("|---|---|---|---|---|")
            for q in by[cid]["data"]:
                w("| %s | %s | %.0f | %s / %s | %s |" % (q["a"], q["b"], q["volume_mm3"], q["links"][0], q["links"][1], q.get("intended", "")))
            w("")
    if "containment" in by and by["containment"]["data"]:
        w("## Internal parts reaching outside their shell")
        w("")
        w("| Part | Shell | Volume outside (mm3) | Share of the part |")
        w("|---|---|---|---|")
        for q in by["containment"]["data"]:
            w("| %s | %s | %.0f | %.0f%% |" % (q["part"], q["host"], q["outside_mm3"], 100 * q["share_of_part"]))
        w("")

    if "sweep_head" in by:
        d = by["sweep_head"]["data"]
        w("## Neck and head sweep")
        w("")
        w("Joint senses: right-hand about the spec axis, except H2, where positive looks up as the spec text says. Soft parts (sleeve, gaiters) and the two placeholder brackets are left out. An overlap under %d mm3 counts as free." % rep["threshold_mm3"])
        w("")
        w("### Head joints, one at a time (others at zero)")
        w("")
        for jn in ("H2", "H3", "H1"):
            o = d["one_joint_at_a_time"][jn]
            w("**%s**, range %s deg. Free span through zero: %s. Samples:" % (jn, o["range_deg"], o["free_span_through_zero_deg"]))
            w("")
            w("| %s (deg) | What the neck top hits (mm3) |" % jn)
            w("|---|---|")
            for q in o["samples"]:
                if jn == "H1" or abs(q["deg"] / 5.0 - round(q["deg"] / 5.0)) < 1e-6:
                    w("| %+.1f | %s |" % (q["deg"], "; ".join("%s %.0f" % kv for kv in q["hits"].items()) or "free"))
            w("")
        w("### Head joints together: free poses by H1 (of %d H2 x H3 samples each)" % (len(d["grid_values"]["H2"]) * len(d["grid_values"]["H3"])))
        w("")
        w("| H1 (deg) | Free poses | Free (H2, H3) pairs |")
        w("|---|---|---|")
        for h1 in d["grid_values"]["H1"]:
            fr = [(q["H2"], q["H3"]) for q in d["grid"] if q["H1"] == h1 and not q["hits"]]
            w("| %+d | %d | %s |" % (h1, len(fr), ", ".join("(%d, %d)" % p for p in fr) or "none"))
        w("")
    if "sweep_N1" in by:
        w("### N1 alone (lower link and N2 servo against the torso)")
        w("")
        w("| N1 (deg) | Contact (mm3) |")
        w("|---|---|")
        for q in by["sweep_N1"]["data"]["samples"]:
            w("| %+.0f | %s |" % (q["deg"], "; ".join("%s %.0f" % kv for kv in q["hits"].items()) or "free"))
        w("")
        w("The collar slot in the torso shell is cut for N1 %s deg (`params.json`)." % by["sweep_N1"]["data"]["collar_slot_n1_range_deg"])
        w("")
    if "sweep_N2" in by:
        w("### N2 alone (upper link, H1 and H2 servos against the lower link and N2 servo)")
        w("")
        w("| N2 (deg) | Contact (mm3) |")
        w("|---|---|")
        for q in by["sweep_N2"]["data"]["samples"]:
            w("| %+.0f | %s |" % (q["deg"], "; ".join("%s %.0f" % kv for kv in q["hits"].items()) or "free"))
        w("")
    if "sweep_neck" in by:
        d = by["sweep_neck"]["data"]
        w("### N1 x N2 with the head joints at zero: what the head, bill, crest or neck top hits")
        w("")
        w("| N1 down, N2 across (deg) | " + " | ".join("%+d" % v for v in d["N2_values"]) + " |")
        w("|---|" + "---|" * len(d["N2_values"]))
        for n1, line in zip(d["N1_values"], d["table_head_at_zero"]):
            w("| %+d | %s |" % (n1, " | ".join(line)))
        w("")
        w("Other head settings sampled (H1, H2, H3): %s. Free (N1, N2) cells for each:" % ", ".join(str(tuple(h)) for h in d["head_settings_H1_H2_H3"]))
        w("")
        for h in d["head_settings_H1_H2_H3"]:
            cs = [q for q in d["cells"] if [q["H1"], q["H2"], q["H3"]] == list(h)]
            w("- %s: %d of %d free" % (tuple(h), sum(1 for q in cs if not q["hits"]), len(cs)))
        w("")
    _other_checks(w)
    with open(os.path.join(CAD_DIR, "CHECK_REPORT.md"), "w") as f:
        f.write("\n".join(L) + "\n")


def _other_checks(w):
    """Results of the two separate scripts (expressive.py, keepout.py check), copied in from their output files when
    they exist. They are not counted in the totals above; run those scripts before check.py to have them here."""
    import glob
    ex = os.path.join(OUT, "expressive-poses.json")
    kos = sorted(glob.glob(os.path.join(OUT, "keepout-check-*.json")))
    if not os.path.exists(ex) and not kos:
        return
    w("## Other checks in this package (separate scripts, not counted above)")
    w("")
    if os.path.exists(ex):
        d = json.load(open(ex))
        ps = d.get("poses", {})
        nfree = sum(1 for p in ps.values() if p.get("free"))
        w("**`python expressive.py`** (file written %s): %d of %d named poses in `expressive_poses_deg` inside the controller clamp (range less %s deg) and free of collision (over %s mm3)."
          % (time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(ex))), nfree, len(ps), d.get("clamp_deg"), d.get("threshold_mm3")))
        w("")
        w("| Pose | Joints (deg) | Result |")
        w("|---|---|---|")
        for name, p in ps.items():
            w("| %s | %s | %s |" % (name, ", ".join("%s %+g" % kv for kv in p.get("joints_deg", {}).items()) or "neutral",
                                    "free" if p.get("free") else "; ".join("%s %s" % kv for kv in p.get("hits", {}).items())))
        w("")
    if kos:
        parts = [json.load(open(f)) for f in kos]
        cells = sum(p["cells"] for p in parts)
        samples = sum(p["samples"] for p in parts)
        blocked = [b for p in parts for b in p["blocked"]]
        paths = {}
        for p in parts:
            paths.update(p.get("named_pose_paths", {}))
        names = sorted(p["part"] for p in parts)
        w("**`python keepout.py check`** (parts %s): the spine's normal-build envelope `safety_limits.neck_head_keepout`, %d (N1, N2) cells x %d head settings = %d samples, each also with the tail at both clamp ends; blocked: %d. %s."
          % (", ".join(names), cells, parts[0]["head_settings"], samples, len(blocked), parts[0]["note"]))
        w("")
        if paths:
            w("| Named pose | Inside the envelope | Straight path from neutral |")
            w("|---|---|---|")
            for name, q in paths.items():
                w("| %s | %s | %s |" % (name, "yes" if q["inside_envelope"] else "no (spine posture sequence)", "free" if q["path_from_neutral_free"] else "BLOCKED"))
            w("")
        for b in blocked[:20]:
            w("- BLOCKED: %s" % b)
        if blocked:
            w("")


if __name__ == "__main__":
    sys.exit(main())
