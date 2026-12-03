#!/usr/bin/env python3
"""Still renders and short H.264 clips of the experiments (MUJOCO_GL=egl, 1280x720, 30 fps).

    python media.py             # everything
    python media.py stills glide turn threshold cliff knock wade
"""
from __future__ import annotations

import math
import os
import sys
import time

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np  # noqa: E402
import mujoco  # noqa: E402

import exp_glide as E  # noqa: E402
import simlib as S  # noqa: E402
from simlib import Camera, Sim, Video  # noqa: E402

MEDIA = S.MEDIA
FPS = 30


class Recorder:
    """Hook for the experiment functions: renders a frame every 1/FPS s of simulated time / slow."""

    def __init__(self, path, slow=1.0, max_s=None, **cam):
        self.path, self.slow, self.cam_kw = path, slow, cam
        self.video = Video(path, FPS)
        self.cam = None
        self.next_t = None
        self.max_s = max_s
        self.t0 = None

    def __call__(self, sim):
        if self.cam is None or self.cam.sim is not sim:      # experiments may build a new Sim
            if self.cam is not None:
                self.cam.close()
            self.cam = Camera(sim, **self.cam_kw)
            self.next_t = sim.d.time
            self.t0 = self.t0 if self.t0 is not None else sim.d.time
        if sim.d.time + 1e-9 >= self.next_t:
            if self.max_s is None or self.video.n < self.max_s * FPS:
                self.video.add(self.cam.frame())
            self.next_t += self.slow / FPS          # slow < 1: more frames per simulated second (slow motion)

    def close(self):
        if self.cam is not None:
            self.cam.close()
        p = self.video.close()
        print("  wrote %s (%d frames, %.2f MB)" % (p, self.video.n, p.stat().st_size / 1e6))
        return p


def still(sim, name, **cam):
    import matplotlib.image as mpimg
    c = Camera(sim, **cam)
    for _ in range(12):     # let the tracking filter settle
        img = c.frame()
    c.close()
    MEDIA.mkdir(exist_ok=True)
    mpimg.imsave(MEDIA / (name + ".png"), img)
    print("  wrote", MEDIA / (name + ".png"))


def stills():
    for pose in ("sit", "stand", "tall"):
        s = Sim(pose=pose)
        E.settle(s, pose, 0.6)
        still(s, "glide_%s_three_quarter" % pose, distance=0.5, azimuth=215, elevation=-12, lookat=[0, 0, 0.14])
    s = Sim(pose="stand")
    E.settle(s, "stand", 0.6)
    still(s, "glide_stand_side", distance=0.5, azimuth=90, elevation=-4, lookat=[0, 0, 0.14])
    still(s, "glide_stand_front", distance=0.5, azimuth=180, elevation=-6, lookat=[0, 0, 0.14])
    w = Sim(undercarriage="wade", pose="ready")
    w.run(0.5)
    still(w, "wade_ready_three_quarter", distance=0.75, azimuth=215, elevation=-10, lookat=[0, 0, 0.22])


def clip_glide():
    rec = Recorder(MEDIA / "stand_and_glide.mp4", distance=0.55, azimuth=135, elevation=-12, lookat=[0.03, 0, 0.13])
    s = Sim(pose="sit")
    s.hooks.append(E.hip_cap_logic)
    s.hooks.append(rec)
    s.run(0.6)
    s.pose_target("stand"); s.run(0.8)
    s.drive(0.20); s.run(3.0)
    s.drive(0.0); s.run(0.6)
    s.pose_target("sit"); s.run(1.0)
    rec.close()


def clip_turn():
    rec = Recorder(MEDIA / "turn_on_the_spot.mp4", distance=0.75, azimuth=110, elevation=-28, lookat=[0.0, 0, 0.1], track=False)
    E.turn(record=rec)
    rec.close()


def clip_threshold():
    rec = Recorder(MEDIA / "threshold_6mm_square.mp4", distance=0.6, azimuth=90, elevation=-6, lookat=[0.0, 0, 0.1])
    E.threshold_run("square", 6, 0.20, record=rec, tmax=4.0)
    s = rec.cam.sim
    for _ in range(int(0.6 / s.dt)):
        s.step(); rec(s)
    rec.close()


def clip_cliff():
    rec = Recorder(MEDIA / "desk_edge_stop.mp4", distance=0.85, azimuth=35, elevation=-18, lookat=[0.24, 0, 0.06], track=False)
    E.cliff_run(0.20, "stand", 0, False, record=rec)
    s = rec.cam.sim
    for _ in range(int(0.8 / s.dt)):
        s.step(); rec(s)
    rec.close()


def clip_knock():
    rec = Recorder(MEDIA / "knock_half_speed.mp4", slow=0.5, distance=0.62, azimuth=75, elevation=-8, lookat=[0.08, 0, 0.12], track=False)
    E.knock(record=rec, caps={"knock_cap_0.48": 0.48})
    rec.close()


def clip_wade():
    import exp_wade as W
    rec = Recorder(MEDIA / "wade_squat_sim.mp4", distance=0.7, azimuth=125, elevation=-8, lookat=[0, 0, 0.19], track=False)
    W.squat_double(record=rec)
    rec.close()


JOBS = dict(stills=stills, glide=clip_glide, turn=clip_turn, threshold=clip_threshold, cliff=clip_cliff, knock=clip_knock, wade=clip_wade)

if __name__ == "__main__":
    for n in sys.argv[1:] or list(JOBS):
        t = time.time()
        print("==", n)
        JOBS[n]()
        print("   %.1f s" % (time.time() - t))
