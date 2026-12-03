#!/usr/bin/env python3
"""Rebuild the Risha CAD package from design/spec.json and params.json.

    python build.py            everything
    python build.py --no-wade  skip the Wade envelope model
    python build.py --no-assemblies  skip the three assembly STEP files (faster)

Outputs under out/ :
    step/<part>.step            every part (sitting reference pose, robot frame)
    stl/<part>.stl              printed parts (same frame; see PRINT_GUIDE.md for orientation)
    risha_glide_sit.step        full assembly, sitting
    risha_glide_stand_tall.step two sub-assemblies sharing one set of part geometry: standing at the
                                origin and the tall pose shifted sideways (params.json step.tall_pose_shift_mm)
    risha_glide.glb             coloured mesh of the sitting robot
    risha_wade_ready.step       envelope model of the Wade kit with the duck fitted
    parts.json                  part table (files, bounding boxes, volumes, masses, colours)
    poses.json                  link transforms for sit, stand and tall
    build-log.json              every fallback taken by a kernel operation
    _tmp/                       mesh and BREP caches used by check.py, render.py and views.py (not committed;
                                set RISHA_TMP to keep them somewhere else)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from risha_cad.core import *  # noqa: E402,F401,F403
from risha_cad import model, kin, export  # noqa: E402

OUT = os.path.join(CAD_DIR, "out")
TMP = TMP_DIR

EXPLODE_GROUP = [  # first match wins: (predicate on part, group)
    (lambda p: p.name == "head_shell_upper", "head_upper"),
    (lambda p: p.name == "head_shell_lower", "head_lower"),
    (lambda p: p.name.startswith("bill"), "bill"),
    (lambda p: p.name in ("eye_dome_left", "eye_module_left"), "eye_left"),
    (lambda p: p.name in ("eye_dome_right", "eye_module_right"), "eye_right"),
    (lambda p: p.link == "crest", "crest"),
    (lambda p: p.link == "head", "head_internal"),
    (lambda p: p.kind == "soft", "sleeve"),
    (lambda p: p.link in ("neck_lower", "neck_upper", "wrist", "head_cradle"), "neck"),
    (lambda p: p.name in ("torso_shell", "speculum_window_left", "speculum_window_right", "stop_button_power_usbc"), "torso_shell"),
    (lambda p: p.link == "tail", "tail"),
    (lambda p: p.name == "keel_plate_core", "keel_core"),
    (lambda p: p.link == "torso", "torso_internal"),
    (lambda p: p.name == "keel_plate_glide", "keel_glide"),
    (lambda p: p.name in ("glide_tub", "battery_hatch"), "tub"),
    (lambda p: p.name.startswith("fender_"), lambda p: "fender_" + p.name.split("_")[-1]),
    (lambda p: p.link.startswith("hub_motor"), lambda p: "wheel_" + p.name.split("_")[-1]),
    (lambda p: p.link.startswith("swing_arm"), lambda p: "arm_" + p.name.split("_")[-1]),
    (lambda p: p.name == "stern_skeg", "skeg"),
    (lambda p: p.link == "tail_wheel", "tail_wheel"),
    (lambda p: p.name == "bow_skirt_bumper", "bumper"),
    (lambda p: p.name.startswith("front_pad"), "pads"),
    (lambda p: p.assembly == "glide", "glide_internal"),
]

CUTAWAY = ["torso_shell", "neck_gaiter", "chin_gaiter", "glide_tub", "head_shell_upper", "head_shell_lower", "neck_sleeve_lower", "neck_sleeve_upper",
           "stern_skeg", "bow_skirt_bumper", "tail", "bill_core", "bill_tip", "head_frame_speaker_chamber", "battery_bay_liner"]


def explode_group(p):
    for pred, g in EXPLODE_GROUP:
        if pred(p):
            return g(p) if callable(g) else g
    return "torso_internal"


def _bb(m):
    lo, hi = m.vertices.min(axis=0), m.vertices.max(axis=0)
    return {"min": [round(float(v), 2) for v in lo], "max": [round(float(v), 2) for v in hi], "size": [round(float(v), 2) for v in hi - lo]}


def export_parts(parts, label, t0):
    """STEP, STL, meshes and table rows for a list of parts."""
    TS = PARAMS["tessellation"]
    rows, meshes = [], {}
    os.makedirs(os.path.join(OUT, "step"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)
    os.makedirs(os.path.join(TMP, "brep"), exist_ok=True)
    spec_rows = {q["name"]: q for q in SPEC["parts"]}
    spec_rows.update({q["name"]: q for q in SPEC["undercarriages"]["wade"]["parts"]})
    for p in parts:
        shape = p.shape
        step = os.path.join("step", p.name + ".step")
        export_step(shape, os.path.join(OUT, step))
        shape.exportBrep(os.path.join(TMP, "brep", p.name + ".brep"))
        bodies, vol, area = [], 0.0, 0.0
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for i, b in enumerate(p.bodies):
            m = export.tessellate(b.shape, TS["render_tol"], TS["render_ang"])
            key = "%s|%d" % (p.name, i)
            meshes[key] = m
            v, a = b.shape.Volume(), b.shape.Area()
            vol += v
            area += a
            lo, hi = np.minimum(lo, m.vertices.min(axis=0)), np.maximum(hi, m.vertices.max(axis=0))
            bodies.append({"index": i, "label": b.label or "body", "colour": b.colour, "hex": colour_hex(b.colour), "finish": b.finish,
                           "volume_mm3": round(v, 1), "mesh_key": key, "mesh_watertight": bool(m.is_watertight), "triangles": int(len(m.faces))})
        stl = None
        if p.printable:
            stl = os.path.join("stl", p.name + ".stl")
            ms = export.tessellate(p.bodies[0].shape, TS["stl_tol"], TS["stl_ang"])
            ms.export(os.path.join(OUT, stl))
        mass, method = export.mass_estimate(p, p.bodies[0].shape.Volume() if p.printable else vol, p.bodies[0].shape.Area() if p.printable else area)
        srow = spec_rows.get(p.spec_part) if p.spec_part else None
        rows.append({
            "name": p.name, "assembly": p.assembly, "link": p.link, "kind": p.kind, "fidelity": p.fidelity, "spec_part": p.spec_part,
            "material": p.material, "exterior": p.exterior, "host": p.host, "printable": p.printable,
            "wall_mm": p.wall_mm, "shell_method": p.shell_method,
            "files": {"step": step, "stl": stl},
            "colour": p.bodies[0].colour, "colour_hex": colour_hex(p.bodies[0].colour),
            "bbox_mm": {"min": [round(float(v), 2) for v in lo], "max": [round(float(v), 2) for v in hi], "size": [round(float(v), 2) for v in hi - lo]},
            # review fix M9: the printed body alone (the STL), without steel pins, axle stubs or other bodies
            "print_bbox_mm": _bb(meshes["%s|0" % p.name]) if p.printable else None,
            "solids": len(solids_of(shape)), "valid": bool(shape.isValid()),
            "volume_mm3": round(vol, 1), "area_mm2": round(area, 1),
            "mass_est_g": None if mass is None else round(mass, 1), "mass_method": method,
            "spec_mass_g": srow["mass_g"] if srow else None,
            "spec_bbox_mm": srow["bbox_mm"] if srow else None, "spec_position_mm": srow["position_mm"] if srow else None,
            "explode_group": explode_group(p), "bodies": bodies, "notes": p.notes,
            "fallbacks": [l for l in BUILD_LOG if l["part"] == p.name or (l["part"] in ("head_shell", "bill") and p.name.startswith(l["part"]))],
        })
    print("  %s: %d parts exported  (%.0f s)" % (label, len(parts), time.time() - t0), flush=True)
    return rows, meshes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-wade", action="store_true")
    ap.add_argument("--no-assemblies", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    os.makedirs(TMP, exist_ok=True)
    TS = PARAMS["tessellation"]

    print("Building the default robot (duck core on Glide), sitting reference pose", flush=True)
    parts, ctx = model.build_default()
    rows, meshes = export_parts(parts, "default robot", t0)

    # cutaway versions of the shells (left half removed) for the cutaway render
    keep = box(-500, 500, -500, 0, -500, 500)
    for p in parts:
        if p.name in CUTAWAY:
            for i, b in enumerate(p.bodies):
                c = common(p.name, b.shape, keep, op="cutaway half")
                if c is not None:
                    meshes["cut:%s|%d" % (p.name, i)] = export.tessellate(c, TS["render_tol"], TS["render_ang"])

    # filled outer solids of the three shells, used by check.py for containment and sweep tests
    for key, ck in (("host:head", "head_outer"), ("host:torso", "torso_outer"), ("host:hull", "hull_outer")):
        meshes[key] = export.tessellate(ctx[ck], TS["render_tol"] * 2, TS["render_ang"])

    # poses
    poses = {}
    for name in ("sit", "stand", "tall"):
        q = kin.named_pose(name)
        T = kin.link_transforms(q)
        poses[name] = {"joints_deg": {k: round(float(v), 3) for k, v in q.items()}, "link_transforms": {k: np.round(v, 6).tolist() for k, v in T.items()}}
    poses["_about"] = "4x4 transforms taking a link's sitting-pose coordinates to the pose. Joint signs: right-hand about the spec axis, except H2 where positive looks up as the spec text says."
    poses["reference_deg"] = {k: round(v, 3) for k, v in kin.REFERENCE.items()}
    poses["joint_sign"] = kin.SIGN
    with open(os.path.join(OUT, "poses.json"), "w") as f:
        json.dump(poses, f, indent=1)

    # assemblies
    sizes = {}
    if not args.no_assemblies:
        T = {name: kin.link_transforms(kin.named_pose(name)) for name in ("sit", "stand", "tall")}
        shift = PARAMS["step"]["tall_pose_shift_mm"]
        jobs = [("risha_glide_sit.step", [("risha_glide_sit", T["sit"], (0, 0, 0))], None),
                ("risha_glide_stand_tall.step", [("risha_glide_stand", T["stand"], (0, 0, 0)), ("risha_glide_tall", T["tall"], shift)], "risha_glide_stand_tall")]
        for fname, pz, nm in jobs:
            sizes[fname] = export.assembly_step(os.path.join(OUT, fname), parts, pz, nm)
            print("  assembly %s: %.2f MB  (%.0f s)" % (fname, sizes[fname] / 1e6, time.time() - t0), flush=True)

    # coloured GLB of the sitting robot; the tolerance is coarsened until the file fits the size limit
    glb = os.path.join(OUT, "risha_glide.glb")
    tol, ang = TS["repo_tol"], TS["repo_ang"]
    while True:
        items = []
        for p in parts:
            for i, b in enumerate(p.bodies):
                items.append(("%s/%d_%s" % (p.name, i, (b.label or "body").replace(" ", "_")), export.tessellate(b.shape, tol, ang), b.colour, b.finish, None))
        n = export.write_glb(glb, items)
        if n <= TS["glb_max_bytes"] or tol > 3.0:
            break
        tol, ang = tol * 1.35, min(ang * 1.2, 0.9)
    sizes["risha_glide.glb"] = n
    glb_tol = (round(tol, 3), round(ang, 3))
    print("  GLB: %.2f MB at tolerance %.2f mm / %.2f rad  (%.0f s)" % (n / 1e6, tol, ang, time.time() - t0), flush=True)

    # Wade envelope model
    wade_rows = []
    if not args.no_wade:
        try:
            from risha_cad import wade
            wparts, wT = wade.build_wade(parts)
            wade_rows, wmeshes = export_parts(wparts, "Wade kit", t0)
            meshes.update(wmeshes)
            path = os.path.join(OUT, "risha_wade_ready.step")
            sizes[os.path.basename(path)] = wade.assembly(path, parts, wparts, wT)
            poses["wade_ready"] = {"core_offset_mm": wT["core_offset"]}
            with open(os.path.join(OUT, "poses.json"), "w") as f:
                json.dump(poses, f, indent=1)
            print("  Wade assembly: %.2f MB  (%.0f s)" % (sizes[os.path.basename(path)] / 1e6, time.time() - t0), flush=True)
        except ImportError:
            print("  Wade model not present; skipped", flush=True)

    export.save_mesh_cache(os.path.join(TMP, "meshes.npz"), meshes)

    not_modelled = []
    for nm in PARAMS["not_modelled"]["parts"]:
        q = spec_part(nm)
        not_modelled.append({"name": nm, "assembly": q["assembly"], "group": q["group"], "spec_mass_g": q["mass_g"], "role": q["role"],
                             "reason": "distributed item (wiring, fasteners, light strips, electrodes); no solid"})
    table = {
        "_about": "Generated by cad/build.py. Frame: x forward, y left, z up, origin on the ground under the keel centre, mm; sitting reference pose. Masses of printed, machined and moulded parts are estimates from modelled volume; purchased parts carry the spec mass.",
        "spec_date": SPEC.get("date"), "pose": "sit",
        "context": {"speaker_chamber_gross_cc": round(ctx.get("chamber_gross_cc", 0.0), 1), "speaker_chamber_net_cc": round(ctx.get("chamber_net_cc", 0.0), 1),
                    "crest_crown_line_below_horizontal_deg": round(ctx["crest"]["offset_deg"], 2),
                    "glb_tessellation_mm_rad": glb_tol,
                    "gaiter_x_mm": [round(v, 1) for v in ctx.get("gaiter_x", (0, 0))],
                    "body_pitch_deg": {k: poses[k]["joints_deg"]["body_pitch"] for k in ("sit", "stand", "tall")}},
        "file_sizes_bytes": sizes,
        "parts": rows, "wade_parts": wade_rows, "not_modelled": not_modelled,
    }
    with open(os.path.join(OUT, "parts.json"), "w") as f:
        json.dump(table, f, indent=1)
    with open(os.path.join(OUT, "build-log.json"), "w") as f:
        json.dump(BUILD_LOG, f, indent=1)
    bad = [r["name"] for r in rows + wade_rows if not r["valid"]]
    print("Done: %d parts (+%d Wade), %d fallback log entries, %d invalid solids %s, %.0f s"
          % (len(rows), len(wade_rows), len(BUILD_LOG), len(bad), bad or "", time.time() - t0))


if __name__ == "__main__":
    main()
