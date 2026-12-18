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
import math
import re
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
# Contact rule for rigid parts (every check that asks whether two rigid parts touch): an overlap counts when its volume
# is over CONTACT_MM3 AND its mean thickness (2 x volume / surface area of the overlap) is over CONTACT_THICK_MM. The
# thickness test only drops coincident faces within the mesh tolerance (a part clipped to the inside of a shell, two
# parts sharing a face); any real overlap of 0.1 mm or more counts, however small its volume.
CONTACT_MM3 = 0.5
CONTACT_THICK_MM = 0.1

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


def contact(a, b):
    """(volume mm3, mean thickness mm, smallest side of the overlap's bounding box mm) of the overlap of a and b."""
    i = a ^ b
    v = float(i.volume())
    if v <= 0:
        return 0.0, 0.0, 0.0
    lo, hi = bounds(i)
    return v, 2.0 * v / max(float(i.surface_area()), 1e-9), float((hi - lo).min())


def touching(a, b):
    """Overlap volume if a and b are in contact by the contact rule, else 0."""
    v, t, _ = contact(a, b)
    return v if (v > CONTACT_MM3 and t > CONTACT_THICK_MM) else 0.0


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
    # Revision C (audit-fix, A6): the envelope is a hard figure (width over the outriggers, doorways, cases); a difference
    # over 3 mm FAILs (it only warned, so a spec width 14 mm off passed the CAD check), 1.5 to 3 mm WARNs
    add("envelope_sit", "Sitting envelope against spec %d x %d x %d (depth x width x height), crest up (PASS within 1.5 mm, FAIL over 3 mm)" % (env["depth"], env["width"], env["height"]),
        "PASS" if worst <= 1.5 else ("WARN" if worst <= 3.0 else "FAIL"),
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
            sz = (r.get("print_bbox_mm") or r["bbox_mm"])["size"]
            dims = sorted(sz)
            fits = all(d <= b for d, b in zip(dims, bed))
            bedrows.append({"part": r["name"], "size_mm": sz, "fits": fits})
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
    # Review fix M4: every pair of rigid parts is tested, on the same link or not, with the contact rule (not a 50 mm3
    # threshold). An overlap must be listed in params.json, either as an intended nesting (INFO) or as a known conflict
    # with the spec (WARN, with the entry in review/body/SPEC_CHANGES_PROPOSED.md). Anything else is a FAIL.
    nest = {}
    for a, b, why in PARAMS["intended_nesting"]["pairs"]:
        nest[frozenset((a, b))] = why
    known = {}
    for q in PARAMS.get("known_spec_conflicts", {}).get("items", []):
        known[frozenset((q["a"], q["b"]))] = q
    bb = {n: bounds(mf) for n, mf in part_mf.items()}
    hard = [r for r in rows if r["kind"] not in ("soft", "visual")]
    found_bad, found_known, nested, seen = [], [], [], set()
    for ra, rb in itertools.combinations(hard, 2):
        if not boxes_touch(bb[ra["name"]], bb[rb["name"]]):
            continue
        vol, thick, side = contact(part_mf[ra["name"]], part_mf[rb["name"]])
        if not (vol > CONTACT_MM3 and thick > CONTACT_THICK_MM):
            continue
        key = frozenset((ra["name"], rb["name"]))
        seen.add(key)
        rec = {"a": ra["name"], "b": rb["name"], "volume_mm3": round(vol, 1), "mean_thickness_mm": round(thick, 2), "bbox_min_side_mm": round(side, 2),
               "links": [ra["link"], rb["link"]], "kinds": [ra["kind"], rb["kind"]], "same_link": ra["link"] == rb["link"]}
        if key in nest:
            rec["intended"] = nest[key]
            nested.append(rec)
        elif key in known:
            rec["intended"] = "known spec conflict %s: %s" % (known[key]["proposal"], known[key]["note"])
            found_known.append(rec)
        else:
            found_bad.append(rec)
    for lst in (found_bad, found_known, nested):
        lst.sort(key=lambda q: -q["volume_mm3"])
    fmt = lambda q: "%s / %s %.1f mm3 (%.2f mm deep)" % (q["a"], q["b"], q["volume_mm3"], q["mean_thickness_mm"])
    add("interference_all", "Every pair of rigid parts, sitting pose: no unlisted overlap (contact rule: over %.1f mm3 and %.1f mm deep)" % (CONTACT_MM3, CONTACT_THICK_MM),
        "FAIL" if found_bad else "PASS",
        "%d rigid parts, all pairs on the same link and on different links; unlisted overlaps: %d%s" % (len(hard), len(found_bad), (": " + "; ".join(fmt(q) for q in found_bad)) if found_bad else ""),
        found_bad)
    add("interference_spec", "Overlaps caused by spec positions or sizes (known_spec_conflicts in params.json; proposals in review/body/SPEC_CHANGES_PROPOSED.md)",
        "WARN" if found_known else "PASS",
        "%d pair(s): %s" % (len(found_known), "; ".join(fmt(q) + " [" + known[frozenset((q["a"], q["b"]))]["proposal"] + "]" for q in found_known) or "none"), found_known)
    add("interference_nested", "Intended nestings found (listed in params.json)", "INFO",
        "%d pair(s): %s" % (len(nested), "; ".join(fmt(q) for q in nested)), nested)
    stale = [" / ".join(sorted(k)) for k in list(nest) + list(known) if k not in seen and all(n in part_mf for n in k)]
    if stale:
        add("interference_stale", "Listed nestings or spec conflicts that no longer overlap (the lists in params.json should be pruned)", "INFO", "; ".join(sorted(stale)))

    # parts that poke through the outer surface of the shell that should contain them (contact rule)
    prot, prot_known = [], []
    for r in rows:
        if r["host"] in host_mf:
            body0 = to_manifold(meshes[r["bodies"][0]["mesh_key"]], r["name"])   # the envelope itself, without bosses or horns
            v_all = body0.volume()
            o = body0 - host_mf[r["host"]]
            outside = float(o.volume())
            thick = 2.0 * outside / max(float(o.surface_area()), 1e-9) if outside > 0 else 0.0
            if outside > CONTACT_MM3 and thick > CONTACT_THICK_MM:
                rec = {"part": r["name"], "host": r["host"], "outside_mm3": round(outside, 1), "mean_thickness_mm": round(thick, 2), "share_of_part": round(outside / v_all, 4)}
                kq = known.get(frozenset((r["name"], "outside:" + r["host"])))
                if kq:
                    rec["known"] = kq["proposal"]
                    prot_known.append(rec)
                else:
                    prot.append(rec)
    prot.sort(key=lambda q: -q["outside_mm3"])
    fmtp = lambda q: "%s %.1f mm3 outside the %s (%.2f mm deep)%s" % (q["part"], q["outside_mm3"], q["host"], q["mean_thickness_mm"], (" [%s]" % q["known"]) if q.get("known") else "")
    add("containment", "Internal parts that reach outside the outer surface of their shell (contact rule)", "FAIL" if prot else ("WARN" if prot_known else "PASS"),
        "%d unlisted part(s)%s; %d caused by spec positions: %s" % (len(prot), (": " + "; ".join(fmtp(q) for q in prot)) if prot else "", len(prot_known), "; ".join(fmtp(q) for q in prot_known) or "none"),
        prot + prot_known)

    keel_checks(rows, by, part_mf, known)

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
            v = touching(blade, part_mf[n])
            if v:
                hits[n] = round(v, 1)
        crest_rows.append({"detent_deg": det, "hits": hits})
    anyhit = any(q["hits"] for q in crest_rows)
    add("crest", "Crest blade against the head shell and head contents at the 5, 35 and 65 degree detents", "WARN" if anyhit else "PASS",
        "; ".join("%g deg: %s" % (q["detent_deg"], ", ".join("%s %.1f mm3" % kv for kv in q["hits"].items()) or "free") for q in crest_rows)
        + ". Crown reference line %.1f deg below horizontal (see SPEC_ISSUES.md)" % ctx["crest_crown_line_below_horizontal_deg"]
        + (". The microphone board contact is the spec conflict M3" if any("mic_array" in q["hits"] for q in crest_rows) else ""), crest_rows)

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
        vol = touching(moved(part_mf["hub_motor_left"], T["hub_motor_left"]), fen) + touching(moved(part_mf["swing_arm_left"], T["swing_arm_left"]), fen)
        if vol:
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

    # ---------------------------------------------------------------- printed parts and stability
    print_checks(rows, meshes)
    side_tip_check(rows, by, meshes)

    # ---------------------------------------------------------------- 7 neck and head sweep
    if not args.quick:
        sweep(rows, by, part_mf, host_mf, meshes)

    # ---------------------------------------------------------------- write
    if HULLED:
        add("mesh_fallback", "Bodies whose mesh was not watertight and were replaced by their convex hull in the mesh checks", "INFO", "; ".join(sorted(set(HULLED))))
    counts = {k: sum(1 for q in CHECKS if q["status"] == k) for k in ("PASS", "WARN", "FAIL", "INFO")}
    report = {"generated_by": "cad/check.py", "spec_date": SPEC.get("date"), "seconds": round(time.time() - t0, 1), "quick": args.quick,
              "contact_rule": {"volume_mm3": CONTACT_MM3, "mean_thickness_mm": CONTACT_THICK_MM}, "counts": counts, "checks": CHECKS, "envelope": env_data, "clearance": clear}
    with open(os.path.join(OUT, "check-report.json"), "w") as f:
        json.dump(report, f, indent=1)
    write_markdown(report)
    print("checks: %s  (%.0f s)" % (counts, time.time() - t0))
    return 1 if counts["FAIL"] else 0


# ---------------------------------------------------------------------------
def _cyl(x, y, z0, z1, r, n=48):
    return m3.Manifold.cylinder(z1 - z0, r, r, n).translate((x, y, z0))


def _stadium(x0, x1, y, z0, z1, r):
    return m3.Manifold.hull(m3.Manifold.batch_boolean([_cyl(x0, y, z0, z1, r), _cyl(x1, y, z0, z1, r)], m3.OpType.Add))


def keel_checks(rows, by, part_mf, known):
    """Review fixes M1 and M5.
    (a) A driver column for each keel screw: the screws go in from below (spec: core plate tapped, undercarriage plate
        clearance holes), so the column runs from under the robot up to the underside of the Glide plate. Parts that the
        swap procedure removes first (params keel_access.removed_for_swap) are left out; any other part in the column
        blocks the screw.
    (b) Every spec hole and slot in both keel plates is cut (void at its centre) and has at least keel.min_web_mm of
        plate all round it (the connector window is a notch in the spec and is not tested)."""
    ki = SPEC["keel_interface"]["mechanical"]
    KA = PARAMS.get("keel_access", {})
    dd = KA.get("driver_column_d", 8.0)
    removed = set(KA.get("removed_for_swap", []))
    glo = by["keel_plate_glide"]["bbox_mm"]["min"][2]
    cand = [r for r in rows if r["kind"] not in ("soft", "visual") and r["name"] not in removed and not r["name"].startswith("keel_plate")]
    res, bad, kn = [], [], []
    for x, y in ki["bolt_pattern_mm"]["positions"]:
        col = _cyl(x, y, -5.0, glo - 0.05, dd / 2)
        hits = []
        for r in cand:
            v = touching(col, part_mf[r["name"]])
            if v:
                k = known.get(frozenset((r["name"], "keel_screw")))
                hits.append({"part": r["name"], "volume_mm3": round(v, 1), "known": k["proposal"] if k else None})
        res.append({"screw_xy": [x, y], "hits": hits})
        for h in hits:
            (kn if h["known"] else bad).append("(%+g, %+g): %s %.0f mm3%s" % (x, y, h["part"], h["volume_mm3"], (" [%s]" % h["known"]) if h["known"] else ""))
    # the screw itself: M4, from the underside of the Glide plate up its length (spec "M4 x 10"); only the two plates may
    # be in its way (the core plate is drawn with the tap-drill hole, so the thread overlaps it by design)
    m = re.search(r"M4 x (\d+)", ki["screws"])
    L = float(m.group(1)) if m else 10.0
    shank = []
    for x, y in ki["bolt_pattern_mm"]["positions"]:
        sc = _cyl(x, y, glo, glo + L, 2.0)
        for r in rows:
            if r["kind"] in ("soft", "visual") or r["name"].startswith("keel_plate"):
                continue
            v = touching(sc, part_mf[r["name"]])
            if v:
                shank.append("(%+g, %+g): %s %.1f mm3" % (x, y, r["name"], v))
    add("keel_screw_length", "Each M4 x %g keel screw has room for its full length above the Glide plate (only the two keel plates in its way)" % L,
        "FAIL" if shank else "PASS", "screw tips meet: %s" % ("; ".join(shank) or "nothing"), shank)
    add("keel_screw_access", "A %.0f mm driver can reach each keel screw from below (screws M4, into the tapped core plate; removed first: %s)" % (dd, ", ".join(sorted(removed)) or "nothing"),
        "FAIL" if bad else ("WARN" if kn else "PASS"),
        "%d screws; blocked by parts that are not removed for the swap: %s; blocked because of spec positions: %s" % (len(res), "; ".join(bad) or "none", "; ".join(kn) or "none"),
        {"driver_column_d_mm": dd, "removed_for_swap": sorted(removed), "screws": res})

    KP = PARAMS["keel"]
    web = KP.get("min_web_mm", 2.0)
    sweb = KP.get("slot_min_web_mm", web)
    dx = [float(v) for v in re.findall(r"x = ([-+]?\d+\.?\d*)", ki["dowels"])]
    sl = KP["dowel_slot_length"]
    out, fails = [], []
    for pn, tapped in (("keel_plate_core", True), ("keel_plate_glide", False)):
        lo, hi = by[pn]["bbox_mm"]["min"][2], by[pn]["bbox_mm"]["max"][2]
        z0, z1 = lo + 0.2, hi - 0.2
        d = KP["m4_tap_drill"] if tapped else KP["m4_clearance"]
        feats = [("M4 (%+g, %+g)" % (x, y), _cyl(x, y, z0, z1, d / 2), _cyl(x, y, z0, z1, d / 2 + web), (x, y)) for x, y in ki["bolt_pattern_mm"]["positions"]]
        feats.append(("dowel hole x %+g" % dx[0], _cyl(dx[0], 0, z0, z1, KP["dowel_d"] / 2), _cyl(dx[0], 0, z0, z1, KP["dowel_d"] / 2 + web), (dx[0], 0)))
        a0, a1 = dx[1] - (sl - KP["dowel_d"]) / 2, dx[1] + (sl - KP["dowel_d"]) / 2
        feats.append(("dowel slot x %+g" % dx[1], _stadium(a0, a1, 0, z0, z1, KP["dowel_d"] / 2), _stadium(a0, a1, 0, z0, z1, KP["dowel_d"] / 2 + sweb), (dx[1], 0)))
        feats += [("M3 (%+g, %+g)" % (x, y), _cyl(x, y, z0, z1, KP["m3_clearance"] / 2), _cyl(x, y, z0, z1, KP["m3_clearance"] / 2 + web), (x, y)) for x, y in KP["m3_positions_xy"]]
        plate = part_mf[pn]
        for lab, hole, grown, (cx, cy) in feats:
            ring = grown - hole
            mg = ring - plate
            missing = float(mg.volume())
            mthick = 2.0 * missing / max(float(mg.surface_area()), 1e-9) if missing > 0 else 0.0
            centre = float((_cyl(cx, cy, z0, z1, 0.4, 16) ^ plate).volume())
            ok = not (missing > CONTACT_MM3 and mthick > CONTACT_THICK_MM) and centre < 0.01
            # the opening as cut in the CAD, inside the grown feature: its plan extent is what the drawings dimension (M10)
            vb = (grown - plate).bounding_box()
            opening = {"centre_xy": [round((vb[0] + vb[3]) / 2, 2), round((vb[1] + vb[4]) / 2, 2)], "size_xy": [round(vb[3] - vb[0], 2), round(vb[4] - vb[1], 2)]}
            out.append({"plate": pn, "feature": lab, "web_missing_mm3": round(missing, 2), "material_at_centre_mm3": round(centre, 3), "ok": ok,
                        "cad_opening": opening})
            if not ok:
                fails.append("%s %s (%s)" % (pn, lab, "not cut" if centre >= 0.01 else "%.1f mm3 of the web is missing" % missing))
    add("keel_plate_features", "Keel plates: every spec hole and slot is cut and keeps plate all round (%.1f mm; %.1f mm round the dowel slot)" % (web, sweb), "FAIL" if fails else "PASS",
        "%d features on 2 plates; problems: %s" % (len(out), "; ".join(fails) or "none"), out)


def print_checks(rows, meshes):
    """Review fixes M7 and M8. Every printed STL is one watertight body, and its wall thickness (sampled from the
    surface, inward along the normal) is stated. FAIL: an STL that is not watertight or holds more than one body, or a
    part printed solid (no wall_mm) whose walls are thinner than print.shell_mm (the guide's skin) over more than a
    quarter of its area. WARN: any printed part with more than 5% of its area under print.min_wall_mm (two perimeters)."""
    import trimesh
    PR = PARAMS["print"]
    mw, sk = PR.get("min_wall_mm", 0.8), PR["shell_mm"]
    stl_bad, thin_bad, thin_warn, data, size_bad, wall_bad = [], [], [], [], [], []
    for r in rows:
        if r["wall_mm"] and not r["printable"] and r["kind"] == "sheet":
            t = wall_thickness(meshes[r["bodies"][0]["mesh_key"]])
            if t["p50"] is None or abs(t["p50"] - r["wall_mm"]) > 0.2 * r["wall_mm"]:
                wall_bad.append("%s: stated %.1f mm, measured median %s mm" % (r["name"], r["wall_mm"], t["p50"]))
        if not r["printable"]:
            continue
        m = trimesh.load(os.path.join(OUT, r["files"]["stl"]), force="mesh")
        ext = (m.bounds[1] - m.bounds[0])
        listed = np.array((r.get("print_bbox_mm") or r["bbox_mm"])["size"], float)
        if np.abs(ext - listed).max() > 0.3:
            size_bad.append("%s: listed %s, STL %s" % (r["name"], " x ".join("%.1f" % v for v in listed), " x ".join("%.1f" % v for v in ext)))
        nb = len(m.split(only_watertight=False))
        wt = bool(m.is_watertight)
        if not wt or nb != 1:
            stl_bad.append("%s (watertight %s, %d bodies)" % (r["name"], wt, nb))
        t = wall_thickness(m)
        t.update({"part": r["name"], "watertight": wt, "bodies": nb})
        data.append(t)
        t["printed_solid"] = not r["wall_mm"]
        if r["wall_mm"] and r.get("shell_method") is None and (t["p50"] is None or abs(t["p50"] - r["wall_mm"]) > 0.2 * r["wall_mm"]):
            wall_bad.append("%s: stated %.1f mm, measured median %s mm" % (r["name"], r["wall_mm"], t["p50"]))
        if t["printed_solid"] and t["p25"] is not None and t["p25"] < sk:
            thin_bad.append("%s: a quarter of its area is under %.2f mm (p5 %.2f, p50 %.2f mm)" % (r["name"], t["p25"], t["p5"], t["p50"]))
        elif t["share_under_min"] > 0.05:
            thin_warn.append("%s %.1f%% of its area under %.1f mm (p5 %.2f mm)" % (r["name"], 100 * t["share_under_min"], mw, t["p5"]))
    add("print_sizes", "Printed-part sizes in parts.json (and so in PRINT_GUIDE.md and drawing sheet 13) are the sizes of the STL that is printed", "FAIL" if size_bad else "PASS",
        "%d printed parts; differences over 0.3 mm: %s" % (len(data), "; ".join(size_bad) or "none"), size_bad)
    add("stated_walls", "Stated wall thickness of single-wall parts matches the model (within 20%)", "FAIL" if wall_bad else "PASS",
        "problems: %s" % ("; ".join(wall_bad) or "none"), wall_bad)
    lin = next((r for r in rows if r["name"] == "battery_bay_liner"), None)
    if lin is not None:
        ok = (not lin["printable"]) and ("V-0" in lin["material"] or "flame" in lin["material"].lower())
        add("battery_liner", "The battery tunnel liner is the spec's flame-rated sheet, not a printed part (spec battery_bay_and_hatch)", "PASS" if ok else "FAIL",
            "battery_bay_liner: material %s, printed %s, kind %s" % (lin["material"], lin["printable"], lin["kind"]))
    add("stl_bodies", "Every printed STL is one watertight body", "FAIL" if stl_bad else "PASS",
        "%d STL files; problems: %s" % (len(data), "; ".join(stl_bad) or "none"), [{k: q[k] for k in ("part", "watertight", "bodies")} for q in data])
    add("wall_thickness", "Printed walls: parts the guide prints as solid have walls of at least %.1f mm over 75%% of their area; parts with over 5%% of their area under %.1f mm are reported" % (sk, mw),
        "FAIL" if thin_bad else ("WARN" if thin_warn else "PASS"),
        "solid parts thinner than the %.1f mm skin over more than a quarter of their area: %s; local regions under %.1f mm (over 5%% of the area): %s" % (sk, "; ".join(thin_bad) or "none", mw, "; ".join(thin_warn) or "none"), data)


def wall_thickness(m, n=2000, seed=0):
    """Area-weighted wall thickness of a closed mesh: from n surface samples, the distance inward along the normal to
    the next surface. Returns percentiles (mm) and the area shares under print.min_wall_mm and print.shell_mm."""
    import trimesh
    PR = PARAMS["print"]
    rng = np.random.default_rng(seed)
    pts, fi = trimesh.sample.sample_surface(m, n, seed=int(rng.integers(1 << 30)))
    nr = m.face_normals[fi]
    d = _ray_first_hit(pts - nr * 1e-3, -nr, m.triangles)
    d = d[np.isfinite(d)]
    if not len(d):
        return {"p5": None, "p25": None, "p50": None, "share_under_min": 0.0, "share_under_skin": 0.0}
    q = np.percentile(d, [5, 25, 50, 75, 95])
    return {"p5": round(float(q[0]), 2), "p25": round(float(q[1]), 2), "p50": round(float(q[2]), 2), "p75": round(float(q[3]), 2), "p95": round(float(q[4]), 2),
            "share_under_min": round(float(np.mean(d < PR.get("min_wall_mm", 0.8))), 4), "share_under_skin": round(float(np.mean(d < PR["shell_mm"])), 4),
            "area_under_skin_mm2": round(float(np.mean(d < PR["shell_mm"]) * m.area), 0)}


def _ray_first_hit(o, dirs, tri, chunk=32):
    """Distance along each ray to the first triangle it hits (Moller-Trumbore, brute force in chunks)."""
    v0 = tri[:, 0]
    e1, e2 = tri[:, 1] - v0, tri[:, 2] - v0
    out = np.full(len(o), np.inf)
    for s in range(0, len(o), chunk):
        O, D = o[s:s + chunk, None, :], dirs[s:s + chunk, None, :]
        p = np.cross(D, e2[None])
        det = (e1[None] * p).sum(-1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = O - v0[None]
        u = (tv * p).sum(-1) * inv
        q = np.cross(tv, e1[None])
        v = (D * q).sum(-1) * inv
        t = (e2[None] * q).sum(-1) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 2e-3)
        out[s:s + chunk] = np.where(hit, t, np.inf).min(1)
    return out


def side_tip_check(rows, by, meshes):
    """Review fix M11. Sitting side-tip angle (first lift off the front pads) from the model: centre of mass from the
    spec masses placed at the modelled parts (each spec row's mass spread over its parts by volume; rows with no solid
    at their spec position), the pad centres, and the tail-wheel contact taken at its worst lateral position: the
    lowest roller row on the side away from the tip (a double-row omni wheel stands on one row at a time)."""
    import trimesh
    spec_rows = {p["name"]: p for p in SPEC["parts"]}
    groups = {}
    for r in rows:
        if r["spec_part"]:
            groups.setdefault(r["spec_part"], []).append(r)
    M, mom = 0.0, np.zeros(3)
    for g, rs in groups.items():
        if g not in spec_rows:
            continue
        mg = spec_rows[g]["mass_g"]
        vols, cents = [], []
        for r in rs:
            tm = [meshes[b["mesh_key"]] for b in r["bodies"]]
            v = sum(abs(t.volume) for t in tm)
            c = sum(t.center_mass * abs(t.volume) for t in tm) / max(v, 1e-9) if all(t.is_volume for t in tm) else np.vstack([t.vertices for t in tm]).mean(axis=0)
            vols.append(v)
            cents.append(c)
        vols = np.array(vols)
        for v, c in zip(vols, cents):
            mm = mg * v / max(vols.sum(), 1e-9)
            M += mm
            mom += mm * np.asarray(c)
    for g, p in spec_rows.items():
        if g not in groups and p.get("assembly") in ("core", "glide") and p.get("position_mm"):
            M += p["mass_g"]
            mom += p["mass_g"] * np.array(p["position_mm"], float)
    com_cad = mom / M
    com_spec = np.array(SPEC["centre_of_mass_mm"]["sitting"], float) if isinstance(SPEC["centre_of_mass_mm"].get("sitting"), list) else com_cad
    tw = np.vstack([meshes[b["mesh_key"]].vertices for b in by["tail_wheel"]["bodies"]])
    zl = tw[:, 2].min()
    patch = tw[tw[:, 2] < zl + 0.3]
    ylo, yhi = float(patch[:, 1].min()), float(patch[:, 1].max())
    yrow = max(abs(ylo), abs(yhi)) - (yhi - ylo) / 2 if ylo * yhi > 0 else 0.0     # centre of the lowest roller row, off the centreline
    rowc = [float(patch[patch[:, 1] > 0][:, 1].mean()) if (patch[:, 1] > 0).any() else None, float(patch[patch[:, 1] < 0][:, 1].mean()) if (patch[:, 1] < 0).any() else None]
    yr = max(abs(v) for v in rowc if v is not None)
    xt = float(patch[:, 0].mean())
    pads = kin.GEOM["front_pads_xy"]

    def angle(com, yt):
        best = 1e9
        for (px, py) in pads:
            s = 1.0 if py > 0 else -1.0
            a, b = np.array([px, py]), np.array([xt, -s * yt])      # tail contact on the row away from the tip side
            d = b - a
            nrm = np.array([d[1], -d[0]]) / np.linalg.norm(d)
            best = min(best, abs(float(np.dot(com[:2] - a, nrm))))
        return math.degrees(math.atan2(best, com[2]))

    st = SPEC["stability"]
    res = {"com_model_mm": com_cad.round(1).tolist(), "com_spec_mm": com_spec.round(1).tolist(), "tail_contact_x_mm": round(xt, 1),
           "tail_roller_row_y_mm": round(yr, 1), "pads_xy": pads,
           "centreline": {"model_com": round(angle(com_cad, 0.0), 1), "spec_com": round(angle(com_spec, 0.0), 1)},
           "worst_row": {"model_com": round(angle(com_cad, yr), 1), "spec_com": round(angle(com_spec, yr), 1)},
           "spec_deg": st["side_tip_sitting_deg"]}
    worst = min(res["worst_row"].values())
    rule = 20.0
    # Revision C (audit-fix, A6 and A13): the spec figure is the parts-table value budgets.py recomputes; it must agree with the
    # posed model within 0.3 deg.  A spec figure more than 0.3 deg above the model overstates the stability: FAIL (it only
    # warned).  A spec figure more than 0.3 deg below the model is cautious: WARN.  Below the 20 deg rule: FAIL.
    _d = st["side_tip_sitting_deg"] - worst
    add("side_tip_sitting", "Sitting side-tip angle with the tail wheel on its worst roller row, against the spec %.1f deg (within 0.3 deg of the model) and the 20 deg rule" % st["side_tip_sitting_deg"],
        "FAIL" if (worst < rule or _d > 0.3) else ("WARN" if _d < -0.3 else "PASS"),
        "tail-wheel rollers touch at y = +/-%.1f mm (x %.1f); pads at %s. Edge pad to tail contact on the row away from the tip: %.1f deg with the model's centre of mass %s, %.1f deg with the spec's %s; on the centreline (spec basis) %.1f / %.1f deg. %s"
        % (yr, xt, pads, res["worst_row"]["model_com"], res["com_model_mm"], res["worst_row"]["spec_com"], res["com_spec_mm"], res["centreline"]["model_com"], res["centreline"]["spec_com"],
           ("The spec figure is %.2f deg above the model" % _d) if _d > 0 else ("The spec figure is %.2f deg below the model (cautious)" % -_d)), res)


# ---------------------------------------------------------------------------
def sweep(rows, by, part_mf, host_mf, meshes):
    """Sample N1, N2, H1, H2, H3 over their ranges and report where solids collide."""
    def grp(names):
        return union([part_mf[n] for n in names])

    J = {k: joint(k)["range_deg"] for k in ("N1", "N2", "H1", "H2", "H3")}
    LOWER = grp(["neck_lower_link", "servo_N2_neck_elbow"])
    UPPER = grp(["neck_upper_link", "servo_H1_head_yaw"])
    WRIST = grp(["servo_H2_head_pitch", "wrist_bracket"])      # review fix M2: the bracket moves with the H2 servo
    CRADLE = part_mf["head_cradle"]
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

    # --- A. head joints: the neck top (upper link with the H1 servo; H2 servo and wrist bracket; head cradle) against
    # the head shell and the head contents. Review fix M2: the wrist bracket and the head cradle are included and the
    # contact rule replaces the 50 mm3 threshold. Intended nestings (cradle on the H2 horn and on the H3 horn) are skipped.
    movers = {"upper link and H1 servo": (UPPER, "neck_upper"), "H2 servo": (part_mf["servo_H2_head_pitch"], "wrist"),
              "wrist bracket": (part_mf["wrist_bracket"], "wrist"), "head cradle": (CRADLE, "head_cradle")}
    skip = {("head cradle", "H3 servo")}
    PLACEHOLDERS = ("wrist bracket", "head cradle")

    def head_hits(h1, h2, h3):
        T = T_of(H1=h1, H2=h2, H3=h3)
        mv = {k: moved(m, T[lk]) for k, (m, lk) in movers.items()}
        out = {}
        for gname, g in head_groups.items():
            gg = moved(g, T["head"])
            for mname, m in mv.items():
                if (mname, gname) in skip:
                    continue
                v = touching(m, gg)
                if v:
                    out["%s / %s" % (mname, gname)] = round(v, 1)
        for a_, b_ in (("head cradle", "upper link and H1 servo"), ("head cradle", "wrist bracket")):
            v = touching(mv[a_], mv[b_])
            if v:
                out["%s / %s" % (a_, b_)] = round(v, 1)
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
    allhit = set(blockers) | {k for q in oned.values() for z in q["samples"] for k in z["hits"]} | set(ref_hits)
    placeholder_hit = sorted(k for k in allhit if k.split(" / ")[0] in PLACEHOLDERS or k.split(" / ")[-1] in PLACEHOLDERS)
    add("sweep_head", "Head sweep: neck top (upper link, H1 and H2 servos, wrist bracket, head cradle) against the head shell and head contents (contact rule)",
        "FAIL" if placeholder_hit else ("WARN" if nfree < len(grid) or any(z["hits"] for q in oned.values() for z in q["samples"]) else "PASS"),
        "%d of %d sampled (H1, H2, H3) poses are free of contact. At the reference pose: %s. Free span through zero with the other two joints at zero: H2 %s of %s, H3 %s of %s, H1 %s of %s deg (step 2.5 deg for H2 and H3, 10 deg for H1). Poses blocked, by what is hit: %s. Contacts made by the package's own placeholder brackets (a FAIL): %s"
        % (nfree, len(grid), ("; ".join("%s %.1f mm3" % kv for kv in ref_hits.items()) or "no contact"),
           oned["H2"]["free_span_through_zero_deg"], J["H2"], oned["H3"]["free_span_through_zero_deg"], J["H3"], oned["H1"]["free_span_through_zero_deg"], J["H1"],
           "; ".join("%s in %d" % kv for kv in sorted(blockers.items(), key=lambda q: -q[1])) or "none", ", ".join(placeholder_hit) or "none"),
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
                v = touching(low, g)
                if v:
                    h[n] = round(v, 1)
        n1_line.append({"deg": float(a), "hits": h})
    free = [q["deg"] for q in n1_line if not q["hits"]]
    add("sweep_N1", "N1 sweep: lower neck link and N2 servo against the torso shell, frame and torso contents (contact rule)",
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
            v = touching(moved(am, T["neck_upper"]), moved(bm, T["neck_lower"]))
            if v:
                h["%s / %s" % (an, bn)] = round(v, 1)
        v = touching(wr, low)
        if v:
            h["H2 servo and wrist bracket / lower link and N2 servo"] = round(v, 1)
        n2_line.append({"deg": float(a), "hits": h})
    free = [q["deg"] for q in n2_line if not q["hits"]]
    worst = max(n2_line, key=lambda q: sum(q["hits"].values()) if q["hits"] else 0)
    add("sweep_N2", "N2 sweep: upper link, H1 and H2 servos and wrist bracket against the lower link and N2 servo (contact rule)", "WARN" if len(free) < len(n2_line) else "PASS",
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
                up = union([moved(UPPER, T["neck_upper"]), moved(WRIST, T["wrist"]), moved(CRADLE, T["head_cradle"])])
                h = {}
                v = touching(hd, BODY)
                if v:
                    h["head / body"] = round(v, 1)
                v = touching(hd, TAIL)
                if v:
                    h["head / tail"] = round(v, 1)
                v = touching(up, BODY)
                if v:
                    h["neck top / body"] = round(v, 1)
                v = touching(hd, moved(LOWER, T["neck_lower"]))
                if v:
                    h["head / lower neck"] = round(v, 1)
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
    add("sweep_neck", "Neck sweep: head, bill, crest and neck top against the body, tail, lower neck and ground over N1 x N2 (six head settings; contact rule)",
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

    for cid, title in (("interference_all", "Overlaps that are not listed (each one fails the check)"),
                       ("interference_spec", "Overlaps the spec places there (listed spec conflicts, proposals in review/body/SPEC_CHANGES_PROPOSED.md)"),
                       ("interference_nested", "Intended nestings")):
        if cid in by and by[cid]["data"]:
            w("## " + title)
            w("")
            w("| Part A | Part B | Overlap (mm3) | Mean depth (mm) | Links | Note |")
            w("|---|---|---|---|---|---|")
            for q in by[cid]["data"]:
                w("| %s | %s | %.1f | %.2f | %s / %s | %s |" % (q["a"], q["b"], q["volume_mm3"], q.get("mean_thickness_mm", 0), q["links"][0], q["links"][1], q.get("intended", "")))
            w("")
    if "containment" in by and by["containment"]["data"]:
        w("## Internal parts reaching outside their shell")
        w("")
        w("| Part | Shell | Volume outside (mm3) | Mean depth (mm) | Share of the part | Listed as |")
        w("|---|---|---|---|---|---|")
        for q in by["containment"]["data"]:
            w("| %s | %s | %.1f | %.2f | %.1f%% | %s |" % (q["part"], q["host"], q["outside_mm3"], q.get("mean_thickness_mm", 0), 100 * q["share_of_part"], q.get("known", "") or "not listed"))
        w("")
    if "keel_screw_access" in by:
        w("## Keel screws (review fix M1)")
        w("")
        w("**%s** %s: %s" % (by["keel_screw_length"]["status"], by["keel_screw_length"]["title"], by["keel_screw_length"]["detail"]))
        w("")
        d = by["keel_screw_access"]["data"]
        w("Driver column %.0f mm from below the tub floor up to the glide plate, with %s taken out for a swap:" % (d["driver_column_d_mm"], ", ".join(d["removed_for_swap"])))
        w("")
        w("| Screw (x, y) | What the driver column hits (mm3) |")
        w("|---|---|")
        for s in d["screws"]:
            w("| (%+.0f, %+.0f) | %s |" % (s["screw_xy"][0], s["screw_xy"][1], "; ".join("%s %.1f%s" % (h["part"], h["volume_mm3"], " (listed: %s)" % h["known"] if h.get("known") else "") for h in s["hits"]) or "clear"))
        w("")
        w("| Plate | Feature | Web missing (mm3) | Material at the centre (mm3) | OK |")
        w("|---|---|---|---|---|")
        for q in by["keel_plate_features"]["data"]:
            w("| %s | %s | %.2f | %.2f | %s |" % (q["plate"], q["feature"], q["web_missing_mm3"], q["material_at_centre_mm3"], "yes" if q["ok"] else "NO"))
        w("")
    if "wall_thickness" in by:
        w("## Printed parts: size and measured walls (review fixes M6 to M9)")
        w("")
        for cid in ("print_sizes", "stated_walls", "battery_liner", "stl_bodies"):
            if cid in by:
                w("- **%s** %s: %s" % (by[cid]["status"], by[cid]["title"], by[cid]["detail"]))
        w("")
        w("Wall thickness by inward ray from %d surface samples per part (mm). Solid parts must have p25 at least 1.2 mm." % 2000)
        w("")
        w("| Part | p5 | p25 | Median | Share under 0.8 mm | Printed solid |")
        w("|---|---|---|---|---|---|")
        for q in by["wall_thickness"]["data"]:
            w("| %s | %.2f | %.2f | %.2f | %.1f%% | %s |" % (q["part"], q["p5"], q["p25"], q["p50"], 100 * q["share_under_min"], "yes" if q["printed_solid"] else "no"))
        w("")
    if "side_tip_sitting" in by:
        d = by["side_tip_sitting"]["data"]
        w("## Sitting side tip (review fix M11)")
        w("")
        w("| Basis | Model centre of mass | Spec centre of mass |")
        w("|---|---|---|")
        w("| Tail contact on the centreline (the spec's basis) | %.1f deg | %.1f deg |" % (d["centreline"]["model_com"], d["centreline"]["spec_com"]))
        w("| Tail contact on the roller row away from the tip (worst case) | %.1f deg | %.1f deg |" % (d["worst_row"]["model_com"], d["worst_row"]["spec_com"]))
        w("")
        w("The spec states %.1f deg (recomputed by budgets.py from the parts table; it must agree with the model within 0.3 deg). %s" % (d["spec_deg"], by["side_tip_sitting"]["detail"]))
        w("")

    if "sweep_head" in by:
        d = by["sweep_head"]["data"]
        w("## Neck and head sweep")
        w("")
        w("Joint senses: right-hand about the spec axis; in revision B positive H2 looks up. Soft parts (sleeve, gaiters) are left out. The wrist bracket and head cradle are included (review fix M2). Contact rule: an overlap over %.1f mm3 and %.1f mm deep counts as contact." % (rep["contact_rule"]["volume_mm3"], rep["contact_rule"]["mean_thickness_mm"]))
        w("")
        w("### Head joints, one at a time (others at zero)")
        w("")
        for jn in ("H2", "H3", "H1"):
            o = d["one_joint_at_a_time"][jn]
            w("**%s**, range %s deg. Free span through zero: %s. Samples:" % (jn, o["range_deg"], o["free_span_through_zero_deg"]))
            w("")
            w("| %s (deg) | What touches what (mm3) |" % jn)
            w("|---|---|")
            for q in o["samples"]:
                w("| %+.1f | %s |" % (q["deg"], "; ".join("%s %.1f" % kv for kv in q["hits"].items()) or "free"))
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
        w("**`python expressive.py`** (file written %s): %d of %d named poses in `expressive_poses_deg` inside the controller clamp (range less %s deg) and free of contact (over %s mm3 and %s mm deep)."
          % (time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(ex))), nfree, len(ps), d.get("clamp_deg"),
             d.get("contact_rule", {}).get("volume_mm3"), d.get("contact_rule", {}).get("mean_thickness_mm")))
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
