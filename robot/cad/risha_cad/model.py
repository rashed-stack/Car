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
    tub.bodies[0].shape = cut("glide_tub", tub.bodies[0].shape, *tools, op="servo and contact windows")
    return parts, ctx
