"""Builds every part of the default robot (duck core on Glide) in the sitting
reference pose and returns them with the build context."""
from __future__ import annotations

import time

from .core import *  # noqa: F401,F403
from . import body, duck, glide, kin


def build_default(verbose=True):
    ctx: dict = {}
    parts: list[Part] = []
    steps = [("torso", body.build_torso), ("tail", body.build_tail), ("tub", body.build_tub), ("fenders", body.build_fenders),
             ("skeg", body.build_skeg), ("bumper", body.build_bumper), ("head", duck.build_head), ("neck", duck.build_neck),
             ("torso internals", duck.build_torso_internals), ("glide", glide.build_glide)]
    for label, fn in steps:
        t = time.time()
        new = fn(ctx)
        parts += new
        if verbose:
            print("  %-16s %2d parts  %5.1f s" % (label, len(new), time.time() - t), flush=True)
    # cuts that need parts from other steps
    by = {p.name: p for p in parts}
    tub = by["glide_tub"]
    tools = [duck.spec_box("servo_HL_hip_left", 0.3), duck.spec_box("servo_HR_hip_right", 0.3), duck.spec_box("belly_contact_board", 0.3)]
    # Revision C (mech lane, P7): the hip servos sit 0.8 mm further inboard, so the servo window would leave a 0.8 mm
    # sliver of the swing-arm recess wall; the window is carried out through that wall, as it was in revision B
    for nm, sg in (("servo_HL_hip_left", 1.0), ("servo_HR_hip_right", -1.0)):
        lo, hi = part_extent(spec_part(nm))
        ry = PARAMS["glide"]["arm_recess_y"]
        y0, y1 = (hi[1], ry + 1.0) if sg > 0 else (-ry - 1.0, lo[1])
        tools.append(box(lo[0] - 0.3, hi[0] + 0.3, y0, y1, lo[2] - 0.3, hi[2] + 0.3))
    tub.bodies[0].shape = cut("glide_tub", tub.bodies[0].shape, *tools, op="servo and contact windows")
    return parts, ctx
