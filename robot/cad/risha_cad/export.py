"""Tessellation, mesh cache, STEP / STL / GLB writers and the parts table."""
from __future__ import annotations

import json
import os

import numpy as np
import trimesh

from .core import *  # noqa: F401,F403

MAT = PARAMS["materials"]
PR = PARAMS["print"]
TS = PARAMS["tessellation"]

FINISH = {  # finish -> (metallic, roughness, alpha)
    "matte": (0.0, 0.85, 1.0), "satin": (0.0, 0.55, 1.0), "gloss": (0.0, 0.12, 1.0), "soft": (0.0, 0.97, 1.0),
    "glass": (0.0, 0.05, 0.62), "metal": (0.85, 0.35, 1.0), "light": (0.0, 0.4, 1.0),
}


def tessellate(shape: cq.Shape, tol: float, ang: float) -> trimesh.Trimesh:
    from OCP.BRepTools import BRepTools
    BRepTools.Clean_s(shape.wrapped)   # drop any finer mesh so the tolerance asked for is the one used
    verts, tris = shape.tessellate(tol, ang)
    v = np.array([(p.x, p.y, p.z) for p in verts], dtype=np.float64)
    f = np.array(tris, dtype=np.int64).reshape(-1, 3)
    m = trimesh.Trimesh(v, f, process=False)
    m.merge_vertices(digits_vertex=5)
    m.update_faces(m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    return m


def part_density(p: Part) -> float | None:
    key = p.material
    if key in MAT:
        return MAT[key]["density"]
    return None


def mass_estimate(p: Part, volume_mm3: float, area_mm2: float):
    """Mass in grams from the modelled volume, with the method as text; None when
    the part is purchased or soft and carries its spec mass instead."""
    rho = part_density(p)
    if rho is None or p.kind in ("purchased", "soft", "visual"):
        return None, "spec mass (not estimated)"
    v_cc = volume_mm3 / 1000.0
    if p.kind == "machined" or p.kind == "moulded":
        if p.wall_mm:
            return rho * area_mm2 / 2.0 * p.wall_mm / 1000.0, "half the surface area x %.1f mm wall x %.2f g/cm3" % (p.wall_mm, rho)
        return rho * v_cc, "solid volume x %.2f g/cm3" % rho
    if p.wall_mm and p.shell_method:
        return rho * v_cc, "thin wall modelled at %.1f mm, printed solid: volume x %.2f g/cm3" % (p.wall_mm, rho)
    ts, infill = PR["shell_mm"], PR.get("infill_by_part", {}).get(p.name, PR["infill"])
    skin = min(area_mm2 * ts, volume_mm3)
    core = max(volume_mm3 - skin, 0.0)
    return rho * (skin + infill * core) / 1000.0, "%.1f mm skin over the surface plus %d%% infill, x %.2f g/cm3" % (ts, round(100 * infill), rho)


def smooth_for_render(m: trimesh.Trimesh, angle_deg=38.0) -> trimesh.Trimesh:
    try:
        return trimesh.graph.smooth_shade(m, angle=np.radians(angle_deg))
    except Exception:  # noqa: BLE001
        return m


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def body_material(colour_name: str, finish: str):
    rgb = [srgb_to_linear(c) for c in hex_rgb(colour_hex(colour_name))]   # glTF base colour is linear
    met, rough, alpha = FINISH.get(finish, FINISH["matte"])
    return trimesh.visual.material.PBRMaterial(name="%s|%s" % (colour_name, finish), baseColorFactor=[rgb[0], rgb[1], rgb[2], alpha],
                                               metallicFactor=met, roughnessFactor=rough,
                                               alphaMode="BLEND" if alpha < 1.0 else "OPAQUE",
                                               emissiveFactor=[rgb[0] * 0.6, rgb[1] * 0.6, rgb[2] * 0.6] if finish == "light" else None)


def write_glb(path, items, smooth=True):
    """items: list of (node name, trimesh, colour name, finish, 4x4 transform or None)."""
    scene = trimesh.Scene()
    mats = {}
    for name, mesh, colour, finish, T in items:
        m = mesh.copy()
        if T is not None:
            m.apply_transform(T)
        if smooth:
            m = smooth_for_render(m)
        key = (colour, finish)
        if key not in mats:
            mats[key] = body_material(colour, finish)
        m.visual = trimesh.visual.TextureVisuals(material=mats[key])
        scene.add_geometry(m, node_name=name, geom_name=name)
    data = scene.export(file_type="glb", include_normals=True)
    with open(path, "wb") as f:
        f.write(data)
    return len(data)


def save_mesh_cache(path, meshes: dict):
    arrs = {}
    for key, m in meshes.items():
        arrs[key + "|v"] = m.vertices.astype(np.float32)
        arrs[key + "|f"] = m.faces.astype(np.int32)
    np.savez_compressed(path, **arrs)


def load_mesh_cache(path) -> dict:
    z = np.load(path)
    out = {}
    for k in z.files:
        if k.endswith("|v"):
            key = k[:-2]
            out[key] = trimesh.Trimesh(z[k].astype(np.float64), z[key + "|f"].astype(np.int64), process=False)
    return out


_SLIM: dict = {}


def _slim(shape):
    k = id(shape)
    if k not in _SLIM:
        _SLIM[k] = (shape, slim_copy(shape))   # keep the original alive so the id stays unique
    return _SLIM[k][1]


def assembly_step(path, parts, poses, name=None):
    """STEP assembly.  poses: list of (name, link transforms, (dx, dy, dz) offset).
    One pose gives a flat assembly; several give one sub-assembly per pose that
    share the part geometry, so the file is hardly bigger than a single pose."""
    def one(pose_name, transforms, offset):
        assy = cq.Assembly(name=pose_name)
        off = mat4(t=np.array(offset, float))
        for p in parts:
            sub = cq.Assembly(name="%s:%s" % (pose_name, p.name) if len(poses) > 1 else p.name)
            for i, b in enumerate(p.bodies):
                rgb = hex_rgb(colour_hex(b.colour))
                alpha = FINISH.get(b.finish, FINISH["matte"])[2]
                nm = "%s__%d_%s" % (p.name, i, re.sub(r"[^A-Za-z0-9]+", "_", b.label or "body"))
                sub.add(_slim(b.shape), name=("%s:%s" % (pose_name, nm)) if len(poses) > 1 else nm, color=cq.Color(rgb[0], rgb[1], rgb[2], alpha))
            assy.add(sub, name=sub.name, loc=to_location(off @ transforms[p.link]))
        return assy
    if len(poses) == 1:
        assy = one(*poses[0])
    else:
        assy = cq.Assembly(name=name or "poses")
        for pz in poses:
            assy.add(one(*pz), name=pz[0])
    n = sum(len(b.shape.Solids()) for p in parts for b in p.bodies) * len(poses)
    return compact_verified(path, lambda: assy.export(path, write_pcurves=PARAMS["step"]["write_pcurves"]), n,
                            PARAMS["step"].get("assembly_round_decimals"))
