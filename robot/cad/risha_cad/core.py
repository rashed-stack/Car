"""Shared plumbing for the Risha CAD model: spec and params loading, the part
record, and small CadQuery/OCP helpers with fallbacks.

Frame (from spec.json): x forward, y to the robot's left, z up, origin on the
ground under the keel centre.  Units mm.  Reference pose: default robot
(core plus Glide) sitting, neck in the neutral S-pose, crest up.
"""
from __future__ import annotations

import json
import math
import os
import re
from dataclasses import dataclass, field
from typing import Callable, Iterable, Sequence

import cadquery as cq
import numpy as np
from OCP.BRepBuilderAPI import BRepBuilderAPI_GTransform
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.gp import gp_GTrsf, gp_Mat, gp_XYZ

HERE = os.path.dirname(os.path.abspath(__file__))
CAD_DIR = os.path.dirname(HERE)
SPEC_PATH = os.environ.get("RISHA_SPEC", os.path.join(CAD_DIR, "..", "design", "spec.json"))
PARAMS_PATH = os.environ.get("RISHA_PARAMS", os.path.join(CAD_DIR, "params.json"))

with open(SPEC_PATH) as _f:
    SPEC = json.load(_f)
with open(PARAMS_PATH) as _f:
    PARAMS = json.load(_f)

V = cq.Vector
RAD = math.pi / 180.0

# ---------------------------------------------------------------------------
# spec access
# ---------------------------------------------------------------------------
_PARTS = {p["name"]: p for p in SPEC["parts"]}
_WADE_PARTS = {p["name"]: p for p in SPEC["undercarriages"]["wade"]["parts"]}
_JOINTS = {j["name"]: j for j in SPEC["joints"]}
_JOINTS_SHORT = {j["name"].split("_")[0]: j for j in SPEC["joints"]}
_COLOURS = {c["name"]: c["hex"] for c in SPEC["colours"]}


def spec_part(name: str) -> dict:
    return _PARTS[name]


def wade_part(name: str) -> dict:
    return _WADE_PARTS[name]


def joint(short: str) -> dict:
    """Joint record by short name (N1, N2, H1, H2, H3, T1, C1, HL, HR, DL, DR, TW)."""
    return _JOINTS_SHORT[short]


def colour_hex(name: str) -> str:
    """Spec colour by name (Limestone, Saffron, ...) or a params display colour
    for internals (not spec colours), or a literal #RRGGBB."""
    if name.startswith("#"):
        return name
    if name in _COLOURS:
        return _COLOURS[name]
    return PARAMS["display_colours_internal"][name]


def hex_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def landmark(prefix: str) -> dict:
    for lm in SPEC["landmarks"]:
        if lm["feature"].startswith(prefix):
            return lm
    raise KeyError(prefix)


def lm_range(prefix: str, key: str) -> tuple[float, float]:
    """Numeric range parsed from a landmark string such as '-88 to +82' or 'up to +/-66'."""
    txt = landmark(prefix)[key].replace("+/-", "")
    vals = [float(t) for t in re.findall(r"[-+]?\d+\.?\d*", txt)]
    if len(vals) == 1:
        return (-vals[0], vals[0])
    return (min(vals), max(vals))


def part_extent(p: dict) -> tuple[np.ndarray, np.ndarray]:
    c = np.array(p["position_mm"], float)
    h = np.array(p["bbox_mm"], float) / 2.0
    return c - h, c + h


KEEL_Z = float(SPEC["frame"]["keel_plane_z_mm"])
ENVELOPE = SPEC["envelope_mm"]

# ---------------------------------------------------------------------------
# build log: every operation that fell back is recorded and ends up in parts.json
# ---------------------------------------------------------------------------
BUILD_LOG: list[dict] = []


def log(part: str, op: str, status: str, detail: str = "") -> None:
    BUILD_LOG.append({"part": part, "op": op, "status": status, "detail": detail})


# ---------------------------------------------------------------------------
# part record
# ---------------------------------------------------------------------------
@dataclass
class Body:
    shape: cq.Shape
    colour: str                 # spec colour name, params display colour name, or hex
    label: str = ""
    finish: str = "matte"       # matte | satin | gloss | soft | glass | metal | light


@dataclass
class Part:
    name: str
    bodies: list[Body]
    kind: str                   # printed | machined | purchased | soft | moulded | visual
    link: str                   # rigid link the part moves with
    assembly: str               # core | glide | wade
    spec_part: str | None = None  # row of spec.parts this model belongs to
    material: str = ""
    exterior: bool = False      # seen from outside (renders hide the rest)
    host: str | None = None     # shell that is meant to contain it: head | torso | hull
    wall_mm: float | None = None
    shell_method: str | None = None
    density_g_cc: float | None = None
    fill_fraction: float = 1.0  # share of the modelled volume that is material once printed
    printable: bool = False
    fidelity: str = "shaped"    # shaped | envelope | placeholder
    notes: list[str] = field(default_factory=list)

    @property
    def shape(self) -> cq.Shape:
        if len(self.bodies) == 1:
            return self.bodies[0].shape
        return cq.Compound.makeCompound([b.shape for b in self.bodies])


# ---------------------------------------------------------------------------
# small solid helpers
# ---------------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1) -> cq.Shape:
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def box_c(centre, size) -> cq.Shape:
    c, s = centre, size
    return box(c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2)


def cyl(base, direction, r, h) -> cq.Shape:
    return cq.Solid.makeCylinder(r, h, V(*base), V(*direction))


def cyl_c(centre, direction, r, h) -> cq.Shape:
    d = np.array(direction, float)
    d = d / np.linalg.norm(d)
    b = np.array(centre, float) - d * h / 2.0
    return cq.Solid.makeCylinder(r, h, V(*b), V(*d))


def sphere(centre, r) -> cq.Shape:
    return cq.Solid.makeSphere(r, V(*centre))


def frame_from(xdir, zdir) -> np.ndarray:
    """3x3 rotation whose columns are an orthonormal x, y, z built from xdir and zdir hints."""
    z = np.array(zdir, float)
    z /= np.linalg.norm(z)
    x = np.array(xdir, float)
    x = x - z * np.dot(x, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    return np.column_stack([x, y, z])


def mat4(R=None, t=None) -> np.ndarray:
    M = np.eye(4)
    if R is not None:
        M[:3, :3] = R
    if t is not None:
        M[:3, 3] = t
    return M


def rot_about(axis, origin, deg) -> np.ndarray:
    """4x4 rotation by deg (right-hand) about a line through origin."""
    a = np.array(axis, float)
    a /= np.linalg.norm(a)
    th = deg * RAD
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    R = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * (K @ K)
    o = np.array(origin, float)
    return mat4(R, o - R @ o)


def to_location(M: np.ndarray) -> cq.Location:
    from OCP.gp import gp_Trsf
    t = gp_Trsf()
    t.SetValues(M[0, 0], M[0, 1], M[0, 2], M[0, 3],
                M[1, 0], M[1, 1], M[1, 2], M[1, 3],
                M[2, 0], M[2, 1], M[2, 2], M[2, 3])
    return cq.Location(t)


def moved(shape: cq.Shape, M: np.ndarray) -> cq.Shape:
    return shape.moved(to_location(M))


def obox(centre, size, R) -> cq.Shape:
    """Box of the given size centred on centre with its local axes the columns of R."""
    b = box_c((0, 0, 0), size)
    return moved(b, mat4(R, np.array(centre, float)))


def gscale(shape: cq.Shape, sx, sy, sz, about=(0, 0, 0)) -> cq.Shape:
    """Non-uniform scale about a point (converts surfaces to B-splines)."""
    g = gp_GTrsf()
    g.SetVectorialPart(gp_Mat(sx, 0, 0, 0, sy, 0, 0, 0, sz))
    g.SetTranslationPart(gp_XYZ(about[0] * (1 - sx), about[1] * (1 - sy), about[2] * (1 - sz)))
    return cq.Shape.cast(BRepBuilderAPI_GTransform(shape.wrapped, g, True).Shape())


def ellipsoid(centre, rx, ry, rz) -> cq.Shape:
    s = cq.Solid.makeSphere(1.0, V(0, 0, 0))
    g = gp_GTrsf()
    g.SetVectorialPart(gp_Mat(rx, 0, 0, 0, ry, 0, 0, 0, rz))
    g.SetTranslationPart(gp_XYZ(*centre))
    return cq.Shape.cast(BRepBuilderAPI_GTransform(s.wrapped, g, True).Shape())


def closed_spline_wire(pts3: Sequence[Sequence[float]]) -> cq.Wire:
    """Periodic interpolating spline with uniform parameters, so that a stack of such
    wires with the same point count lofts into one compact B-spline surface."""
    n = len(pts3)
    e = cq.Edge.makeSpline([V(*p) for p in pts3], periodic=True,
                           parameters=[i / n for i in range(n + 1)], scale=False)
    return cq.Wire.assembleEdges([e])


def polyline_wire(pts3, close=True) -> cq.Wire:
    return cq.Wire.makePolygon([V(*p) for p in pts3], close=close)


def loft(wires: Sequence[cq.Wire], ruled=False, solid=True) -> cq.Shape:
    mk = BRepOffsetAPI_ThruSections(solid, ruled, 1e-4)
    for w in wires:
        mk.AddWire(w.wrapped)
    mk.Build()
    if not mk.IsDone():
        raise RuntimeError("loft failed")
    return cq.Shape.cast(mk.Shape())


def loft_with_fallback(part: str, wires: Sequence[cq.Wire], op="loft") -> cq.Shape:
    """Smooth loft; falls back to a ruled loft, then to the convex-ish stack of
    ruled segments, so the build always completes."""
    try:
        s = loft(wires, ruled=False)
        if s.isValid() and s.Volume() > 0:
            return s
        raise RuntimeError("smooth loft invalid or zero volume")
    except Exception as ex:  # noqa: BLE001
        log(part, op, "fallback", "smooth loft failed (%s); ruled loft used" % ex)
        s = loft(wires, ruled=True)
        return s


def prism_xz(pts_xz: Sequence[Sequence[float]], y0: float, y1: float, spline=False) -> cq.Shape:
    """Extrude a closed profile drawn in the x-z plane from y0 to y1."""
    pts = [(p[0], y0, p[1]) for p in pts_xz]
    w = closed_spline_wire(pts) if spline else polyline_wire(pts)
    f = cq.Face.makeFromWires(w)
    return cq.Solid.extrudeLinear(f, V(0, y1 - y0, 0))


def prism_xy(pts_xy, z0, z1, spline=False) -> cq.Shape:
    pts = [(p[0], p[1], z0) for p in pts_xy]
    w = closed_spline_wire(pts) if spline else polyline_wire(pts)
    f = cq.Face.makeFromWires(w)
    return cq.Solid.extrudeLinear(f, V(0, 0, z1 - z0))


def prism_yz(pts_yz, x0, x1, spline=False) -> cq.Shape:
    pts = [(x0, p[0], p[1]) for p in pts_yz]
    w = closed_spline_wire(pts) if spline else polyline_wire(pts)
    f = cq.Face.makeFromWires(w)
    return cq.Solid.extrudeLinear(f, V(x1 - x0, 0, 0))


def superellipse_pts(a, b, n=2.0, count=48, centre=(0.0, 0.0)):
    pts = []
    for i in range(count):
        t = 2 * math.pi * i / count
        c, s = math.cos(t), math.sin(t)
        pts.append((centre[0] + a * math.copysign(abs(c) ** (2 / n), c),
                    centre[1] + b * math.copysign(abs(s) ** (2 / n), s)))
    return pts


def stadium_pts(p0, p1, r0, r1=None, n_arc=12):
    """Outline of the convex hull of two circles (2D), as polygon points."""
    r1 = r0 if r1 is None else r1
    p0 = np.array(p0, float)
    p1 = np.array(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    u = d / L
    ang0 = math.atan2(u[1], u[0])
    beta = math.asin(max(-1.0, min(1.0, (r0 - r1) / L)))
    pts = []
    # arc around p1 from (ang0 - 90 + beta) to (ang0 + 90 - beta)
    a_start, a_end = ang0 - math.pi / 2 + beta, ang0 + math.pi / 2 - beta
    for i in range(n_arc + 1):
        a = a_start + (a_end - a_start) * i / n_arc
        pts.append((p1[0] + r1 * math.cos(a), p1[1] + r1 * math.sin(a)))
    b_start, b_end = ang0 + math.pi / 2 - beta, ang0 + 3 * math.pi / 2 + beta
    for i in range(n_arc + 1):
        a = b_start + (b_end - b_start) * i / n_arc
        pts.append((p0[0] + r0 * math.cos(a), p0[1] + r0 * math.sin(a)))
    return pts


# ---------------------------------------------------------------------------
# booleans and finishing with fallbacks
# ---------------------------------------------------------------------------
def is_ok(s: cq.Shape) -> bool:
    try:
        return s is not None and s.isValid() and s.Volume() > 1e-6
    except Exception:  # noqa: BLE001
        return False


def solids_of(s: cq.Shape) -> list[cq.Shape]:
    return list(s.Solids())


def biggest_solid(s: cq.Shape) -> cq.Shape:
    sol = solids_of(s)
    if not sol:
        return s
    return max(sol, key=lambda q: q.Volume())


def cut(part: str, a: cq.Shape, *tools: cq.Shape, op="cut") -> cq.Shape:
    """a minus tools.  If the kernel result is invalid the tools are applied one
    at a time and any tool that breaks the solid is skipped and logged."""
    tools = [t for t in tools if t is not None]
    if not tools:
        return a
    try:
        r = a.cut(*tools)
        if is_ok(r):
            return r
        raise RuntimeError("invalid result")
    except Exception as ex:  # noqa: BLE001
        log(part, op, "fallback", "batch cut failed (%s); cutting tool by tool" % ex)
    r = a
    for i, t in enumerate(tools):
        try:
            q = r.cut(t)
            if is_ok(q):
                r = q
            else:
                log(part, op, "skipped", "tool %d left an invalid solid; not applied" % i)
        except Exception as ex:  # noqa: BLE001
            log(part, op, "skipped", "tool %d failed: %s" % (i, ex))
    return r


def fuse(part: str, a: cq.Shape, *others: cq.Shape, op="fuse") -> cq.Shape:
    others = [t for t in others if t is not None]
    if not others:
        return a
    try:
        r = a.fuse(*others)
        try:
            rc = r.clean()
            if is_ok(rc):
                r = rc
        except Exception:  # noqa: BLE001
            pass
        if is_ok(r):
            return r
        raise RuntimeError("invalid result")
    except Exception as ex:  # noqa: BLE001
        log(part, op, "fallback", "batch fuse failed (%s); fusing one by one" % ex)
    r = a
    for i, t in enumerate(others):
        try:
            q = r.fuse(t)
            if is_ok(q):
                r = q
            else:
                log(part, op, "skipped", "body %d left an invalid solid; not fused" % i)
        except Exception as ex:  # noqa: BLE001
            log(part, op, "skipped", "body %d failed: %s" % (i, ex))
    return r


def common(part: str, a: cq.Shape, b: cq.Shape, op="common") -> cq.Shape | None:
    try:
        r = a.intersect(b)
        if is_ok(r):
            return r
        log(part, op, "empty", "intersection empty or invalid")
    except Exception as ex:  # noqa: BLE001
        log(part, op, "failed", str(ex))
    return None


def fillet(part: str, s: cq.Shape, radius: float, edge_filter: Callable[[cq.Edge], bool] | None = None,
           op="fillet", fallbacks=(0.6, 0.35)) -> cq.Shape:
    """Fillet the edges accepted by edge_filter.  Tries the radius, then smaller
    radii, then leaves the edges sharp; every fallback is logged."""
    edges = [e for e in s.Edges() if (edge_filter is None or edge_filter(e))]
    if not edges:
        log(part, op, "skipped", "no edges matched")
        return s
    for k in (1.0,) + tuple(fallbacks):
        r = radius * k
        try:
            q = s.fillet(r, edges)
            if is_ok(q):
                if k != 1.0:
                    log(part, op, "fallback", "radius reduced from %.2f to %.2f mm" % (radius, r))
                return q
        except Exception:  # noqa: BLE001
            continue
    log(part, op, "fallback", "fillet %.2f mm failed at every radius; edges left sharp" % radius)
    return s


def chamfer(part: str, s: cq.Shape, d: float, edge_filter=None, op="chamfer") -> cq.Shape:
    edges = [e for e in s.Edges() if (edge_filter is None or edge_filter(e))]
    if not edges:
        return s
    try:
        q = s.chamfer(d, None, edges)
        if is_ok(q):
            return q
    except Exception:  # noqa: BLE001
        pass
    log(part, op, "fallback", "chamfer %.2f mm failed; edges left sharp" % d)
    return s


def edge_mid(e: cq.Edge) -> np.ndarray:
    c = e.positionAt(0.5)
    return np.array([c.x, c.y, c.z])


def bbox_of(s: cq.Shape) -> tuple[np.ndarray, np.ndarray]:
    b = s.BoundingBox()
    return np.array([b.xmin, b.ymin, b.zmin]), np.array([b.xmax, b.ymax, b.zmax])


def mirror_y(s: cq.Shape) -> cq.Shape:
    return s.mirror("XZ")


def rot_shape(s: cq.Shape, axis, origin, deg) -> cq.Shape:
    return moved(s, rot_about(axis, origin, deg))
