"""Compose per-part line views (views/partviews.json.gz from gen_views.py) on a sheet."""
from __future__ import annotations
import gzip, json, os
from functools import lru_cache
from .draft import ROOT, CAD, View


@lru_cache(maxsize=1)
def PV():
    fn = os.path.join(ROOT, "views", "partviews.json.gz")
    with gzip.open(fn, "rt") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def PARTS():
    return {r["name"]: r for r in json.load(open(os.path.join(CAD, "out", "parts.json")))["parts"]}


@lru_cache(maxsize=1)
def EXPLODE():
    return json.load(open(os.path.join(CAD, "params.json")))["explode_mm"]


def centre(name):
    b = PARTS()[name]["bbox_mm"]
    return [(a + c) / 2 for a, c in zip(b["min"], b["max"])]


def _pts(ring, view, du, dv):
    return " ".join("%.2f,%.2f" % (view.ox + view.k * (u + du), view.oy - view.k * (v + dv)) for u, v in ring)


def draw_parts(sheet, view: View, names, offsets=None, classes=("outline", "sharp"), fill=True, cls_prefix="pv",
               ghost=False, min_len=0.0):
    """Painter's algorithm: farthest part first, each silhouette filled white, then its lines."""
    offsets = offsets or {}
    pv = PV()["parts"]
    order = []
    for n in names:
        if n not in pv:
            continue
        off = offsets.get(n, (0, 0, 0))
        c = [a + b for a, b in zip(centre(n), off)]
        order.append((view.depth(c), n, off))
    order.sort()
    out = []
    for _, n, off in order:
        du = sum(a * b for a, b in zip(off, view.r))
        dv = sum(a * b for a, b in zip(off, view.u))
        rec = pv[n]
        g = ['<g data-part="%s">' % n]
        if fill:
            for poly in rec["sil"][view.d]:
                d = " ".join("M" + _pts(r_, view, du, dv).replace(" ", " L") + " Z" for r_ in poly)
                g.append('<path class="silw" fill-rule="evenodd" d="%s"/>' % d)
        for c in classes:
            for pl in rec["lines"][view.d].get(c, []):
                g.append('<polyline class="%s-%s%s" points="%s"/>' % (cls_prefix, c, " ghost" if ghost else "", _pts(pl, view, du, dv)))
        g.append("</g>")
        out.append("".join(g))
    sheet.add("\n".join(out))


def draw_cut(sheet, view: View, names, key=None, cls="cut"):
    """Section polygons: key None -> side cut (plane y = section_y); else the named plan cut."""
    pv = PV()["parts"]
    out = []
    for n in names:
        rec = pv.get(n)
        if not rec:
            continue
        polys = rec["cut_side"] if key is None else rec["cut_top"].get(key, [])
        for poly in polys:
            d = " ".join("M" + _pts(r_, view, 0, 0).replace(" ", " L") + " Z" for r_ in poly)
            out.append('<path class="%s" fill-rule="evenodd" d="%s" data-cut="%s"/>' % (cls, d, n))
    sheet.add("\n".join(out))


def bbox_page(view: View, name, off=(0, 0, 0)):
    """Page-space bounding box of a part's silhouette."""
    rec = PV()["parts"][name]
    du = sum(a * b for a, b in zip(off, view.r))
    dv = sum(a * b for a, b in zip(off, view.u))
    xs, ys = [], []
    for poly in rec["sil"][view.d]:
        for u, v in poly[0]:
            xs.append(view.ox + view.k * (u + du)); ys.append(view.oy - view.k * (v + dv))
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)
