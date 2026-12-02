#!/usr/bin/env python3
"""Hidden-line-removed orthographic line views (SVG) for the drawings.

    python views.py [view ...]       (no arguments: every view)

Reads the exact part shapes that build.py cached in out/_tmp/brep, places them
with the link transforms in out/poses.json, and projects the exterior parts
with the kernel's polygonal hidden-line algorithm.  Each SVG is drawn at one
uniform scale; out/views/views.json records, for every file, the scale in px
per mm, the pixel position of the frame origin, the model axes that map to
the page axes, and the model bounding box.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

import numpy as np
from shapely.geometry import MultiLineString, LineString
from shapely.ops import linemerge

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from risha_cad.core import PARAMS, CAD_DIR, TMP_DIR, to_location, cq  # noqa: E402

from OCP.BRepMesh import BRepMesh_IncrementalMesh  # noqa: E402
from OCP.HLRBRep import HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape  # noqa: E402
from OCP.HLRAlgo import HLRAlgo_Projector  # noqa: E402
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopAbs import TopAbs_EDGE  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Curve  # noqa: E402

OUT = os.path.join(CAD_DIR, "out")
TMP = TMP_DIR
VIEWS = os.path.join(OUT, "views")
VP = PARAMS["views"]

S3, S2, S6 = math.sqrt(3), math.sqrt(2), math.sqrt(6)
DIRS = {  # name: (toward the viewer, page right, page up) in model axes
    "side_left": ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    "front": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "rear": ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
    "top": ((0, 0, 1), (-1, 0, 0), (0, -1, 0)),
    "iso": ((1 / S3, 1 / S3, 1 / S3), (-1 / S2, 1 / S2, 0), (-1 / S6, -1 / S6, 2 / S6)),
}

_SHAPES: dict = {}


def shape_of(name):
    if name not in _SHAPES:
        s = cq.Shape.importBrep(os.path.join(TMP, "brep", name + ".brep"))
        from OCP.BRepLib import BRepLib
        BRepLib.EncodeRegularity_s(s.wrapped, math.radians(VP["smooth_edge_angle_deg"]))   # tangent and facet edges are then drawn as light 'smooth' lines
        BRepMesh_IncrementalMesh(s.wrapped, VP["mesh_tol"], False, VP["mesh_ang"], True)
        _SHAPES[name] = s
    return _SHAPES[name]


def project(shapes, direction):
    n, x, _ = DIRS[direction]
    algo = HLRBRep_PolyAlgo()
    for s in shapes:
        algo.Load(s.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*n), gp_Dir(*x))))
    algo.Update()
    hs = HLRBRep_PolyHLRToShape()
    hs.Update(algo)
    out = {}
    for cls, comp in (("outline", hs.OutLineVCompound()), ("sharp", hs.VCompound()), ("smooth", hs.Rg1LineVCompound())):
        segs = []
        if comp is not None and not comp.IsNull():
            ex = TopExp_Explorer(comp, TopAbs_EDGE)
            while ex.More():
                c = BRepAdaptor_Curve(TopoDS.Edge_s(ex.Current()))
                a, b = c.Value(c.FirstParameter()), c.Value(c.LastParameter())
                p, q = (round(a.X(), 3), round(a.Y(), 3)), (round(b.X(), 3), round(b.Y(), 3))
                if p != q:
                    segs.append((p, q))
                ex.Next()
        out[cls] = segs
    return out


def polylines(segs, tol):
    if not segs:
        return []
    merged = linemerge(MultiLineString(segs))
    geoms = [merged] if isinstance(merged, LineString) else list(merged.geoms)
    out = []
    for g in geoms:
        g = g.simplify(tol)
        if g.length > 0.15:
            out.append(list(g.coords))
    return out


def svg_text(lines, scale, margin, lo2, hi2, title):
    w = (hi2[0] - lo2[0]) * scale + 2 * margin
    h = (hi2[1] - lo2[1]) * scale + 2 * margin
    ox = margin - lo2[0] * scale
    oy = margin + hi2[1] * scale

    def path(pl):
        return "M" + " L".join("%.1f %.1f" % (ox + x * scale, oy - y * scale) for x, y in pl)

    style = {"outline": ("#111111", 1.5), "sharp": ("#111111", 0.9), "smooth": ("#9a9a9a", 0.4)}
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" viewBox="0 0 %.0f %.0f">' % (w, h, w, h),
             "<title>%s</title>" % title, '<rect width="100%" height="100%" fill="#ffffff"/>']
    for cls in ("smooth", "sharp", "outline"):
        col, sw = style[cls]
        d = " ".join(path(pl) for pl in lines[cls])
        parts.append('<path class="%s" d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round" stroke-linejoin="round"/>' % (cls, d, col, sw))
    parts.append("</svg>")
    return "\n".join(parts), (w, h), (ox, oy)


def make_view(fname, direction, pose_name, table, poses, explode=False, rows_key="parts", core_offset=None, title=""):
    t0 = time.time()
    T = {k: np.array(v) for k, v in poses[pose_name]["link_transforms"].items()} if pose_name in poses and "link_transforms" in poses.get(pose_name, {}) else {}
    ex = PARAMS["explode_mm"]
    shapes, names = [], []
    lo3, hi3 = np.full(3, 1e9), np.full(3, -1e9)
    for r in table[rows_key]:
        if not r["exterior"]:
            continue
        M = T.get(r["link"], np.eye(4)).copy()
        if core_offset is not None and r["assembly"] == "core":
            off = np.eye(4)
            off[:3, 3] = core_offset
            M = off @ M
        if explode:
            off = np.eye(4)
            off[:3, 3] = ex.get(r["explode_group"], [0, 0, 0])
            M = off @ M
        s = shape_of(r["name"]).moved(to_location(M))
        shapes.append(s)
        names.append(r["name"])
        b = np.array([r["bbox_mm"]["min"], r["bbox_mm"]["max"]])
        corners = np.array([[x, y, z, 1.0] for x in b[:, 0] for y in b[:, 1] for z in b[:, 2]])
        w = (M @ corners.T).T[:, :3]
        lo3, hi3 = np.minimum(lo3, w.min(axis=0)), np.maximum(hi3, w.max(axis=0))
    raw = project(shapes, direction)
    tol = VP["simplify_mm"]
    scale, margin = VP["scale_px_per_mm"], VP["margin_px"]
    while True:
        lines = {k: polylines(v, tol) for k, v in raw.items()}
        allp = np.array([p for k in lines for pl in lines[k] for p in pl])
        lo2, hi2 = allp.min(axis=0), allp.max(axis=0)
        txt, (w, h), (ox, oy) = svg_text(lines, scale, margin, lo2, hi2, title or fname)
        if len(txt) <= VP["max_bytes"] or tol > 1.0:
            break
        tol *= 1.6
    os.makedirs(VIEWS, exist_ok=True)
    with open(os.path.join(VIEWS, fname), "w") as f:
        f.write(txt)
    n, x, y = DIRS[direction]
    meta = {"file": fname, "title": title, "pose": pose_name, "projection": direction, "exploded": explode,
            "scale_px_per_mm": scale, "size_px": [round(w), round(h)], "origin_px": [round(ox, 2), round(oy, 2)],
            "page_x_right_model_axis": [round(v, 6) for v in x], "page_y_up_model_axis": [round(v, 6) for v in y],
            "toward_viewer_model_axis": [round(v, 6) for v in n],
            "mapping": "px_x = origin_px[0] + scale * dot(p, page_x_right_model_axis); px_y = origin_px[1] - scale * dot(p, page_y_up_model_axis); p in mm in the robot frame",
            "model_bbox_mm": {"min": lo3.round(2).tolist(), "max": hi3.round(2).tolist()},
            "drawn_extent_page_mm": {"min": [round(float(v), 2) for v in lo2], "max": [round(float(v), 2) for v in hi2]},
            "line_classes": {"outline": "visible silhouette", "sharp": "visible sharp edges", "smooth": "visible tangent edges, and the facet edges of curves that the model approximates with flat faces (edges under %g degrees); drawn thin and grey, safe to hide" % VP["smooth_edge_angle_deg"]},
            "polylines": {k: len(v) for k, v in lines.items()}, "simplify_tolerance_mm": round(tol, 3), "bytes": len(txt),
            "parts_drawn": len(names), "hidden_lines": "removed", "internal_parts": "not drawn"}
    print("  %-34s %5.1f s  %7d bytes  %s" % (fname, time.time() - t0, len(txt), {k: len(v) for k, v in lines.items()}), flush=True)
    return meta


def main():
    want = sys.argv[1:]
    with open(os.path.join(OUT, "parts.json")) as f:
        table = json.load(f)
    with open(os.path.join(OUT, "poses.json")) as f:
        poses = json.load(f)
    jobs = [
        ("risha_glide_sit_side_left.svg", "side_left", "sit", {}, "Risha on Glide, sitting, side from the left"),
        ("risha_glide_sit_front.svg", "front", "sit", {}, "Risha on Glide, sitting, front"),
        ("risha_glide_sit_top.svg", "top", "sit", {}, "Risha on Glide, sitting, top"),
        ("risha_glide_sit_rear.svg", "rear", "sit", {}, "Risha on Glide, sitting, rear"),
        ("risha_glide_sit_iso.svg", "iso", "sit", {}, "Risha on Glide, sitting, isometric from the front left"),
        ("risha_glide_stand_side_left.svg", "side_left", "stand", {}, "Risha on Glide, standing, side from the left"),
        ("risha_glide_tall_side_left.svg", "side_left", "tall", {}, "Risha on Glide, tall pose, side from the left"),
        ("risha_glide_exploded_iso.svg", "iso", "sit", {"explode": True}, "Risha on Glide, exploded isometric (exterior parts)"),
    ]
    metas = []
    meta_path = os.path.join(VIEWS, "views.json")
    old = {}
    if os.path.exists(meta_path):
        with open(meta_path) as f:
            old = {m["file"]: m for m in json.load(f)["views"]}
    for fname, direction, pose, kw, title in jobs:
        if want and fname not in want and fname.replace(".svg", "") not in want:
            if fname in old:
                metas.append(old[fname])
            continue
        metas.append(make_view(fname, direction, pose, table, poses, title=title, **kw))
    if table.get("wade_parts") and (not want or "risha_wade_ready_side_left.svg" in want):
        from risha_cad import wade
        metas.append(wade.line_view(make_view, table, poses))
    elif "risha_wade_ready_side_left.svg" in old:
        metas.append(old["risha_wade_ready_side_left.svg"])
    with open(meta_path, "w") as f:
        json.dump({"_about": "Line views written by cad/views.py. Robot frame: x forward, y left, z up, origin on the ground under the keel centre, mm. SVG y runs down the page.",
                   "views": metas}, f, indent=1)


if __name__ == "__main__":
    main()
