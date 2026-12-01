#!/usr/bin/env python3
"""Per-part line views, silhouettes and section cuts for the drawing set.

Reads the part STEP files written by the CAD builder (cad/out/step) and writes,
per part and per view direction, hidden-line polylines (each part on its own),
the projected silhouette polygon and the cut through two section planes.
The sheet scripts compose these with a painter's algorithm, so sub-assemblies,
sections and the exploded view can be redrawn without re-running the kernel.

Output: views/partviews.json.gz (page mm: u to the right, v up, model scale 1:1).
"""
from __future__ import annotations
import gzip, json, math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.normpath(os.path.join(HERE, "..", "cad"))
OUT = os.path.join(HERE, "views")

S3, S2, S6 = math.sqrt(3), math.sqrt(2), math.sqrt(6)
DIRS = {  # name: (toward the viewer, page right, page up) in model axes; same convention as cad/views.py
    "side_left": ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    "front": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "top": ((0, 0, 1), (-1, 0, 0), (0, -1, 0)),
    "iso": ((1 / S3, 1 / S3, 1 / S3), (-1 / S2, 1 / S2, 0), (-1 / S6, -1 / S6, 2 / S6)),
}
SECTION_Y = 0.13      # side section plane (just off the centre plane so symmetric meshes cut cleanly)
MESH_TOL, MESH_ANG, SMOOTH_DEG, SIMPLIFY = 0.1, 0.25, 12.0, 0.05


def hlr(shape, direction):
    from OCP.HLRBRep import HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopoDS import TopoDS
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from shapely.geometry import MultiLineString, LineString
    from shapely.ops import linemerge
    n, x, _ = DIRS[direction]
    algo = HLRBRep_PolyAlgo()
    algo.Load(shape.wrapped)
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
        pls = []
        if segs:
            merged = linemerge(MultiLineString(segs))
            geoms = [merged] if isinstance(merged, LineString) else list(merged.geoms)
            for g in geoms:
                g = g.simplify(SIMPLIFY)
                if g.length > 0.15:
                    pls.append([[round(u, 2), round(v, 2)] for u, v in g.coords])
        out[cls] = pls
    return out


def poly_json(geom, tol=SIMPLIFY):
    """shapely (multi)polygon -> list of [exterior, hole, hole...] rings."""
    from shapely.geometry import Polygon, MultiPolygon
    if geom is None or geom.is_empty:
        return []
    geom = geom.simplify(tol)
    polys = [geom] if isinstance(geom, Polygon) else [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]
    out = []
    for p in polys:
        if p.area < 0.05:
            continue
        rings = [[[round(u, 2), round(v, 2)] for u, v in p.exterior.coords]]
        rings += [[[round(u, 2), round(v, 2)] for u, v in h.coords] for h in p.interiors if abs(Polygon(h).area) > 0.05]
        out.append(rings)
    return out


def silhouette(V, F, direction):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    n, x, y = (np.array(a, float) for a in DIRS[direction])
    P = np.c_[V @ x, V @ y]
    tri = P[F]
    a = 0.5 * ((tri[:, 1, 0] - tri[:, 0, 0]) * (tri[:, 2, 1] - tri[:, 0, 1]) - (tri[:, 2, 0] - tri[:, 0, 0]) * (tri[:, 1, 1] - tri[:, 0, 1]))
    keep = a > 1e-6            # triangles facing the viewer cover the whole silhouette of a closed solid
    polys = [Polygon(t) for t in tri[keep]]
    if not polys:
        return []
    u = unary_union(polys).buffer(0.02).buffer(-0.02)
    return poly_json(u)


def section(V, F, origin, normal, right, up):
    import trimesh
    from shapely.geometry import Polygon
    m = trimesh.Trimesh(V, F, process=True)
    try:
        s = m.section(plane_origin=origin, plane_normal=normal)
    except Exception:
        s = None
    if s is None:
        return []
    right, up = np.array(right, float), np.array(up, float)
    region = None
    for d in s.discrete:
        d = np.asarray(d)
        ring = np.c_[d @ right, d @ up]
        if len(ring) < 4 or np.linalg.norm(ring[0] - ring[-1]) > 0.05:
            continue
        p = Polygon(ring).buffer(0)
        if p.is_empty or p.area < 0.02:
            continue
        region = p if region is None else region.symmetric_difference(p)
    return poly_json(region, 0.03) if region is not None else []


def main():
    import cadquery as cq
    from OCP.BRepLib import BRepLib
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    t0 = time.time()
    table = json.load(open(os.path.join(CAD, "out", "parts.json")))
    zcuts = json.load(open(os.path.join(HERE, "layout.json")))["plan_section_z_mm"]
    out = {"_about": "Generated by drawings/gen_views.py from cad/out/step. Page mm at model scale: u right, v up. "
                     "Per part: lines[direction][class] polylines (hidden lines removed for the part on its own), "
                     "sil[direction] silhouette polygons, cut_side (plane y = %.2f) and cut_top[z] section polygons." % SECTION_Y,
           "dirs": {k: {"toward_viewer": list(v[0]), "right": list(v[1]), "up": list(v[2])} for k, v in DIRS.items()},
           "section_y": SECTION_Y, "plan_section_z": zcuts, "parts": {}}
    for r in table["parts"]:
        t1 = time.time()
        path = os.path.join(CAD, "out", r["files"]["step"])
        shp = cq.importers.importStep(path).val()
        BRepLib.EncodeRegularity_s(shp.wrapped, math.radians(SMOOTH_DEG))
        BRepMesh_IncrementalMesh(shp.wrapped, MESH_TOL, False, MESH_ANG, True)
        verts, tris = shp.tessellate(MESH_TOL, MESH_ANG)
        V = np.array([[v.x, v.y, v.z] for v in verts])
        F = np.array(tris, dtype=int)
        rec = {"lines": {}, "sil": {}, "bbox": [V.min(0).round(2).tolist(), V.max(0).round(2).tolist()]}
        for d in DIRS:
            rec["lines"][d] = hlr(shp, d)
            rec["sil"][d] = silhouette(V, F, d)
        n, x, y = DIRS["side_left"]
        rec["cut_side"] = section(V, F, [0, SECTION_Y, 0], [0, 1, 0], x, y)
        n, x, y = DIRS["top"]
        rec["cut_top"] = {}
        for key, z in zcuts.items():
            if V[:, 2].min() < z < V[:, 2].max():
                rec["cut_top"][key] = section(V, F, [0, 0, z], [0, 0, 1], x, y)
        out["parts"][r["name"]] = rec
        print("  %-30s %5.1f s  tris %6d" % (r["name"], time.time() - t1, len(F)), flush=True)
    os.makedirs(OUT, exist_ok=True)
    fn = os.path.join(OUT, "partviews.json.gz")
    with gzip.open(fn, "wt", compresslevel=9) as f:
        json.dump(out, f, separators=(",", ":"))
    print("gen_views: %d parts, %.0f s, %s %.2f MB" % (len(out["parts"]), time.time() - t0, fn, os.path.getsize(fn) / 1e6))


if __name__ == "__main__":
    main()
