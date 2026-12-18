"""Envelope-level model of the Wade leg kit in its ready stance with the duck
core fitted.  Boxes and simple links at the positions in
spec.undercarriages.wade; nothing here is detailed for manufacture."""
from __future__ import annotations

import os

import numpy as np
from shapely.geometry import Polygon

from .core import *  # noqa: F401,F403
from . import kin, export
from .body import prism_poly_xz
from .duck import servo_part, keel_plate, spec_box

WADE = SPEC["undercarriages"]["wade"]
WP = PARAMS["wade"]
WJ = {j["name"]: j for j in WADE["joints"]}


def core_offset():
    kz = SPEC["keel_interface"]["plane_z_mm"]
    return [0.0, 0.0, float(kz["wade_ready_stance"] - kz["glide_sitting"])]


def _box_part(name, colour, exterior=False, finish="matte", kind="purchased", shape=None, notes=()):
    p = spec_part(name)
    return Part(name, [Body(shape if shape is not None else spec_box(name), colour, "envelope", finish)], kind, "wade", "wade", spec_part=name,
                material=p["material"], exterior=exterior, fidelity="envelope", notes=list(notes))


def build_wade(core_parts):
    parts = []
    parts.append(keel_plate("keel_plate_wade", "wade", "wade", tapped=False))
    # pelvis: deck plate under the keel plate, and the shroud as an open-bottom shell
    pf = spec_part("pelvis_frame")
    lo, hi = part_extent(pf)
    deck = box(lo[0], hi[0], lo[1], hi[1], hi[2] - 4.0, hi[2] - 2.0)
    # Revision C (reconcile lane, F-4; spec keel_interface.mechanical.wade_side_access): driver access to the keel screws
    KA = WP.get("keel_access")
    screws = SPEC["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"]
    if KA:
        deck = cut("pelvis_frame", deck, *[cyl((x, y, hi[2] - 10.0), (0, 0, 1), KA["deck_and_shroud_hole_d"] / 2, 20.0) for x, y in screws], op="keel screw access holes")
    parts.append(_box_part("pelvis_frame", "frame", kind="printed", shape=deck, notes=["drawn as the deck plate only; the frame around the hip servos and battery is not detailed"]))
    sh = spec_part("pelvis_shroud")
    lo, hi = part_extent(sh)
    r, t = WP["shroud_corner_radius"], WP["shroud_wall"]
    outer = prism_xy(round_rect_pts(lo[0], hi[0], lo[1], hi[1], r, n_arc=6), lo[2], hi[2])
    inner = prism_xy(round_rect_pts(lo[0] + t, hi[0] - t, lo[1] + t, hi[1] - t, r - t, n_arc=6), lo[2] - 5, hi[2] - t)
    shroud = cut("pelvis_shroud", outer, inner, op="hollow")
    if KA:
        shroud = cut("pelvis_shroud", shroud, *[cyl((x, y, lo[2] - 5.0), (0, 0, 1), KA["deck_and_shroud_hole_d"] / 2, hi[2] - lo[2] + 10.0) for x, y in screws], op="keel screw access holes")
    parts.append(_box_part("pelvis_shroud", "Basalt", exterior=True, finish="satin", kind="printed", shape=shroud,
                           notes=["rounded open-bottom shell of the spec box, %.1f mm wall" % t]))
    for side, sgn in (("left", 1), ("right", -1)):
        for nm, jn, sense in (("servo_hip_yaw_", "hip_yaw_", -1), ("servo_hip_roll_", "hip_roll_", 1), ("servo_hip_pitch_", "hip_pitch_", sgn),
                              ("servo_knee_", "knee_", sgn), ("servo_ankle_", "ankle_pitch_", sgn)):
            sp_ = servo_part(nm + side, WJ[jn + side], sense, "wade", "wade", None)
            parts.append(sp_)
        hip = np.array(WJ["hip_pitch_" + side]["origin_mm"], float)
        knee = np.array(WJ["knee_" + side]["origin_mm"], float)
        ank = np.array(WJ["ankle_pitch_" + side]["origin_mm"], float)
        yaw = np.array(WJ["hip_yaw_" + side]["origin_mm"], float)
        tp, rr = WP["link_plate_thickness"], WP["link_end_radius"]
        for nm, a, b, offs in (("thigh_", hip, knee, WP["thigh_plate_abs_y_offsets"]), ("shank_", knee, ank, WP["shank_plate_abs_y_offsets"])):
            prof = Polygon(stadium_pts((a[0], a[2]), (b[0], b[2]), rr))
            plates = []
            for o in offs:
                yc = a[1] + sgn * o
                plates.append(prism_poly_xz(prof, yc - tp / 2, yc + tp / 2))
            parts.append(_box_part(nm + side, "Basalt", exterior=True, finish="satin", kind="printed", shape=compound(plates),
                                   notes=["two side plates between the joint axes; envelope level"]))
        # yoke from the yaw horn down to the roll and pitch axes
        yk = spec_part("hip_yoke_" + side)
        ylo, yhi = part_extent(yk)
        top = box(ylo[0], yhi[0], ylo[1], yhi[1], yhi[2] - 10.0, yhi[2] - 7.0)
        parts.append(_box_part("hip_yoke_" + side, "frame", kind="printed", shape=top, notes=["drawn as the horn plate only"]))
        ft = spec_part("foot_" + side)
        flo, fhi = part_extent(ft)
        st = WP["sole_thickness"]
        sole = prism_xy(round_rect_pts(flo[0], fhi[0], flo[1], fhi[1], 14.0, n_arc=6), flo[2], flo[2] + st)
        plate = prism_xy(round_rect_pts(flo[0], fhi[0], flo[1], fhi[1], 14.0, n_arc=6), flo[2] + st, fhi[2])
        if KA:
            # notch in the inner edge round each front keel screw column (driver from the floor, kit standing)
            ny, nh, nr = KA["foot_notch_abs_y"], KA["foot_notch_half_length_x"], KA["foot_notch_corner_radius"]
            for x, y in screws:
                if x > 0 and y * sgn > 0:
                    tool = prism_xy(round_rect_pts(x - nh, x + nh, -ny, ny, nr, n_arc=6), flo[2] - 1.0, fhi[2] + 1.0)
                    sole = cut("foot_" + side, sole, tool, op="keel screw notch")
                    plate = cut("foot_" + side, plate, tool, op="keel screw notch")
        parts.append(Part("foot_" + side, [Body(plate, "Basalt", "plate", "satin"), Body(sole, "Soot", "sole", "soft")], "printed", "wade", "wade",
                          spec_part="foot_" + side, material=ft["material"], exterior=True, fidelity="envelope", notes=["plate and soft sole; switches and toe sensor not drawn"]))
    parts.append(_box_part("battery_S", "battery"))
    if KA:
        gc = spec_part("gait_controller")
        glo, ghi = part_extent(gc)
        gshape = cut("gait_controller", spec_box("gait_controller"),
                     *[cyl((x, y, glo[2] - 1.0), (0, 0, 1), KA["gait_board_hole_d"] / 2, ghi[2] - glo[2] + 2.0) for x, y in screws if x > 0], op="keel screw access holes")
        parts.append(_box_part("gait_controller", "pcb", shape=gshape, notes=["envelope box with two 10 mm holes under the front keel screws (spec wade_side_access)"]))
    else:
        parts.append(_box_part("gait_controller", "pcb"))
    parts.append(_box_part("rump_rest_with_contacts", "Basalt", exterior=True, finish="satin", kind="printed"))
    wT = {"core_offset": core_offset()}
    return parts, wT


def _transforms(core_parts_links):
    off = mat4(t=np.array(core_offset()))
    T = {k: off @ v for k, v in kin.link_transforms(kin.named_pose("sit")).items()}
    T["wade"] = np.eye(4)
    return T


def assembly(path, core_parts, wade_parts, wT):
    core = [p for p in core_parts if p.assembly == "core"]
    T = _transforms(None)
    return export.assembly_step(path, core + wade_parts, [("risha_wade_ready", T, (0, 0, 0))])


def render_scene(table, poses, meshes, scenes_dir):
    off = mat4(t=np.array(poses["wade_ready"]["core_offset_mm"]))
    items, pts = [], []
    for r in [q for q in table["parts"] if q["assembly"] == "core"] + table["wade_parts"]:
        if not r["exterior"]:
            continue
        M = off if r["assembly"] == "core" else np.eye(4)
        for b in r["bodies"]:
            m = meshes[b["mesh_key"]]
            items.append(("%s/%d" % (r["name"], b["index"]), m, b["colour"], b["finish"], M))
            pts.append(((M[:3, :3] @ m.vertices.T).T + M[:3, 3])[::7])
    path = os.path.join(scenes_dir, "wade.glb")
    export.write_glb(path, items)
    return path, np.vstack(pts)


def line_view(make_view, table, poses):
    tmp = dict(table)
    tmp["_wade_view"] = [q for q in table["parts"] if q["assembly"] == "core"] + table["wade_parts"]
    return make_view("risha_wade_ready_side_left.svg", "side_left", "sit", tmp, poses, rows_key="_wade_view",
                     core_offset=poses["wade_ready"]["core_offset_mm"], title="Risha on Wade (envelope model), ready stance, side from the left")
