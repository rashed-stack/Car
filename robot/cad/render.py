#!/usr/bin/env python3
"""Shaded colour renders of the CAD model.

    python render.py [view ...]        (no arguments: every view)

Builds one GLB per scene (sit, stand, exploded, cutaway, underside) from the mesh cache
that build.py leaves in out/_tmp, then renders them with three.js in headless
Chromium (render/render.js).  Scene files go to the directory given by
RISHA_SCRATCH (default: <cache>/scenes).  three.js is looked for in
RISHA_THREE_ROOT (a directory containing node_modules/three; default
<cache>/three).  <cache> is out/_tmp unless RISHA_TMP is set.

The underside view (revision C, keel access) shows the sitting robot from
straight below with the parts the battery swap removes first left out
(params keel_access.removed_for_swap) and the four keel screws drawn as pale
M4 heads (7 x 3 mm) at the spec bolt pattern under the Glide plate.  The
screws are not CAD parts; they are drawn here from
keel_interface.mechanical.bolt_pattern_mm.positions.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from risha_cad.core import PARAMS, SPEC, CAD_DIR, TMP_DIR  # noqa: E402
from risha_cad import export  # noqa: E402

OUT = os.path.join(CAD_DIR, "out")
TMP = TMP_DIR
SCENES = os.environ.get("RISHA_SCRATCH", os.path.join(TMP, "scenes"))
THREE = os.environ.get("RISHA_THREE_ROOT", os.path.join(TMP, "three"))
RENDERS = os.path.join(OUT, "renders")

HIDE_CUTAWAY = ["battery_hatch", "speculum_window_left", "eye_dome_left", "hub_motor_left", "swing_arm_left", "front_pad_left"]


def load():
    with open(os.path.join(OUT, "parts.json")) as f:
        table = json.load(f)
    with open(os.path.join(OUT, "poses.json")) as f:
        poses = json.load(f)
    meshes = export.load_mesh_cache(os.path.join(TMP, "meshes.npz"))
    return table, poses, meshes


def scene_items(table, poses, meshes, pose="sit", explode=False, cutaway=False, rows_key="parts", extra_T=None, exterior_only=False):
    T = {k: np.array(v) for k, v in poses[pose]["link_transforms"].items()} if pose in poses and "link_transforms" in poses[pose] else {}
    ex = PARAMS["explode_mm"]
    items, pts = [], []
    for r in table[rows_key]:
        if cutaway and r["name"] in HIDE_CUTAWAY:
            continue
        if exterior_only and not r["exterior"]:
            continue
        M = T.get(r["link"], np.eye(4)).copy()
        if extra_T is not None:
            M = extra_T(r) @ M
        if explode:
            off = np.eye(4)
            off[:3, 3] = ex.get(r["explode_group"], [0, 0, 0])
            M = off @ M
        for b in r["bodies"]:
            key = b["mesh_key"]
            if cutaway and ("cut:" + key) in meshes:
                key = "cut:" + key
            m = meshes[key]
            items.append(("%s/%d" % (r["name"], b["index"]), m, b["colour"], b["finish"], M))
            v = (M[:3, :3] @ m.vertices.T).T + M[:3, 3]
            pts.append(v[::7])
    return items, np.vstack(pts)


def underside_items(table, poses, meshes):
    """Sitting, every part except those the battery swap removes first, plus the keel screw heads at the spec positions."""
    import trimesh
    removed = set(PARAMS.get("keel_access", {}).get("removed_for_swap", []))
    items, pts = scene_items(table, poses, meshes)
    items = [x for x in items if x[0].split("/")[0] not in removed]
    rows = {r["name"]: r for r in table["parts"]}
    z0 = rows["keel_plate_glide"]["bbox_mm"]["min"][2]
    T = poses.get("sit", {}).get("link_transforms", {})
    Tch = np.array(T["chassis"]) if "chassis" in T else np.eye(4)
    for i, (x, y) in enumerate(SPEC["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"]):
        hd = trimesh.creation.cylinder(radius=3.5, height=3.0, sections=40)
        hd.apply_translation([x, y, z0 - 1.5])
        items.append(("keel_screw_%d/0" % i, hd, "frosted", "light", Tch))
    return items, pts


def camera(pts, az_deg, el_deg, fov=24.0, aspect=4 / 3, margin=1.1):
    """Perspective camera that frames the given points (n x 3) from a direction."""
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    az, el = math.radians(az_deg), math.radians(el_deg)
    d = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    f = -d
    up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.99 else np.array([-1.0, 0, 0])
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    th_v = math.radians(fov) / 2
    th_h = math.atan(math.tan(th_v) * aspect)
    c = (lo + hi) / 2
    for _ in range(6):   # centre the projected extent, then fit the distance
        q = pts - c
        along, pu, pr = q @ d, q @ u, q @ r
        dist = max(float(np.max(along + np.abs(pu) / math.tan(th_v))), float(np.max(along + np.abs(pr) / math.tan(th_h))))
        su, sr = pu / (dist - along), pr / (dist - along)
        c = c + u * (su.max() + su.min()) / 2 * dist + r * (sr.max() + sr.min()) / 2 * dist
    return {"eye": list(c + d * dist * margin), "target": list(c), "fov": fov, "radius": float(np.linalg.norm(hi - lo) / 2),
            "up": [0, 0, 1] if abs(d[2]) < 0.99 else [-1, 0, 0]}


def main():
    want = sys.argv[1:]
    table, poses, meshes = load()
    os.makedirs(SCENES, exist_ok=True)
    os.makedirs(RENDERS, exist_ok=True)
    scenes = {}

    def scene(name, **kw):
        if name not in scenes:
            items, pts = scene_items(table, poses, meshes, **kw)
            path = os.path.join(SCENES, name + ".glb")
            export.write_glb(path, items)
            scenes[name] = (path, pts)
        return scenes[name]

    W, H = 1760, 1320
    views = [
        # name, scene, scene kwargs, az, el, extras
        ("hero_three_quarter_front", "sit", {"exterior_only": True}, 38, 13, {}),
        ("side_left", "sit", {"exterior_only": True}, 90, 3, {}),
        ("front", "sit", {"exterior_only": True}, 0, 5, {}),
        ("top", "sit", {"exterior_only": True}, 0, 89.9, {"width": 1600, "height": 1600}),
        ("rear_three_quarter", "sit", {"exterior_only": True}, 142, 16, {}),
        ("standing_three_quarter_front", "stand", {"pose": "stand", "exterior_only": True}, 38, 11, {}),
        ("standing_side_left", "stand", {"pose": "stand", "exterior_only": True}, 90, 3, {}),
        ("tall_three_quarter_front", "tall", {"pose": "tall", "exterior_only": True}, 38, 11, {}),
        ("tall_side_left", "tall", {"pose": "tall", "exterior_only": True}, 90, 3, {}),
        ("exploded", "exploded", {"explode": True}, 40, 12, {"width": 1600, "height": 2160, "ground": False}),
        ("cutaway_left", "cutaway", {"cutaway": True}, 78, 8, {}),
        ("cutaway_three_quarter", "cutaway", {"cutaway": True}, 52, 16, {}),
        ("underside", "underside", {}, 0, -89.9, {"width": 1600, "height": 1200, "ground": False}),
    ]
    if table.get("wade_parts"):
        views.append(("wade_ready_three_quarter_front", "wade", {"rows_key": "wade_parts"}, 38, 10, {"width": 1600, "height": 1980}))
    jobs = []
    for name, sc, kw, az, el, extra in views:
        if want and name not in want:
            continue
        if sc == "wade":
            from risha_cad import wade
            path, pts = wade.render_scene(table, poses, meshes, SCENES)
        elif sc == "underside":
            if sc not in scenes:
                items, upts = underside_items(table, poses, meshes)
                upath = os.path.join(SCENES, "underside.glb")
                export.write_glb(upath, items)
                scenes[sc] = (upath, upts)
            path, pts = scenes[sc]
        else:
            path, pts = scene(sc, **kw)
        w, h = extra.get("width", W), extra.get("height", H)
        job = camera(pts, az, el, aspect=w / h)
        job.update({"exposure": 0.78, "env": 0.5, "keyIntensity": 2.4})
        job.update({"glb": path, "out": os.path.join(RENDERS, name + ".png"), "width": w, "height": h, "supersample": 2})
        job.update({k: v for k, v in extra.items() if k not in ("width", "height")})
        jobs.append(job)
    jf = os.path.join(SCENES, "jobs.json")
    with open(jf, "w") as f:
        json.dump(jobs, f, indent=1)
    js = os.path.join(CAD_DIR, "render", "render.js")
    r = subprocess.run(["node", js, jf, THREE], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0 or r.stderr.strip():
        print(r.stderr.strip()[-2000:])
    try:   # re-save with stronger PNG compression when Pillow is available (lossless)
        from PIL import Image
        for job in jobs:
            if os.path.exists(job["out"]):
                Image.open(job["out"]).convert("RGB").save(job["out"], optimize=True)
    except ImportError:
        pass


if __name__ == "__main__":
    main()
