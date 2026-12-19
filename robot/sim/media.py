#!/usr/bin/env python3
"""Still renders and short H.264 clips of the experiments (MUJOCO_GL=egl, 1280x720, 30 fps).

    python media.py             # everything
    python media.py stills glide turn threshold cliff spin_edge reverse_glancing knock wade
    python media.py reverse_glancing_revb   # the revision B free-reversing fault, for the record (not part of "everything")

Speeds, the yaw cap, the cliff-sensor beam and the knock pose are read from design/spec.json, so the clips follow the spec
the model is built from.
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
SL = S.SPEC["safety_limits"]


def _beam_half_deg():
    """Cliff-sensor beam half angle from the spec (revision C: cliff.beam, 25 deg cone); 0 = single ray (revision B)."""
    b = SL["cliff"].get("beam") or {}
    return b.get("field_of_view_deg", 0.0) / 2.0
FPS = 30
MAX_CLIP_BYTES = 3_000_000       # every clip kept in the repository stays under 3 MB


LABEL_FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"


def caption(img, text):
    """Burn a plain truth label into the top-left corner of a frame (white text on a dark box).  Deterministic for
    the same frame and text; fails if the font is missing rather than writing an unlabelled clip."""
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype(LABEL_FONT, 30)
    im = Image.fromarray(np.ascontiguousarray(img))
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = d.textbbox((24, 20), text, font=font)
    d.rectangle((x0 - 12, y0 - 10, x1 + 12, y1 + 10), fill=(20, 20, 20))
    d.text((24, 20), text, font=font, fill=(255, 255, 255))
    return np.asarray(im)


class Recorder:
    """Hook for the experiment functions: renders a frame every 1/FPS s of simulated time / slow.  label: a truth
    label burnt into every frame (round 7 fix round: the desk-edge clip carries "Simulation, not a real robot")."""

    def __init__(self, path, slow=1.0, max_s=None, poster_frac=0.5, label=None, **cam):
        self.label = label
        self.path, self.slow, self.cam_kw = path, slow, cam
        self.poster_frac = poster_frac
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
                f = self.cam.frame()
                self.video.add(caption(f, self.label) if self.label else f)
            self.next_t += self.slow / FPS          # slow < 1: more frames per simulated second (slow motion)

    def close(self):
        if self.cam is not None:
            self.cam.close()
        p = self.video.close()
        print("  wrote %s (%d frames, %.2f MB)" % (p, self.video.n, p.stat().st_size / 1e6))
        if p.stat().st_size >= MAX_CLIP_BYTES:
            raise RuntimeError("%s is %.2f MB, over the %.0f MB limit for clips kept in the repository" % (p.name, p.stat().st_size / 1e6, MAX_CLIP_BYTES / 1e6))
        poster(p, self.poster_frac * self.video.n / FPS)
        return p


def poster(mp4, t_s):
    """Poster JPEG beside the clip: one frame at t_s seconds of video time."""
    import subprocess
    jpg = mp4.with_suffix(".jpg")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "%.3f" % t_s, "-i", str(mp4), "-frames:v", "1", "-q:v", "3", str(jpg)], check=True)
    print("  wrote %s (poster at %.2f s)" % (jpg, t_s))
    return jpg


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
    rec = Recorder(MEDIA / "stand_and_glide.mp4", poster_frac=0.45, distance=0.55, azimuth=135, elevation=-12, lookat=[0.03, 0, 0.13])
    s = Sim(pose="sit")
    s.hooks.append(E.hip_cap_logic)
    s.hooks.append(rec)
    s.run(0.6)
    s.pose_target("stand"); s.run(0.8)
    s.drive(E.SL["wheels"]["speed_floor_confirmed_m_s"]); s.run(3.0)      # the floor-confirmed top speed from the spec (revision C 0.18 m/s, standing only)
    s.drive(0.0); s.run(0.6)
    s.pose_target("sit"); s.run(1.0)
    rec.close()


def clip_turn():
    rec = Recorder(MEDIA / "turn_on_the_spot.mp4", distance=0.75, azimuth=110, elevation=-28, lookat=[0.0, 0, 0.1], track=False)
    E.turn(record=rec)
    rec.close()


def clip_threshold():
    rec = Recorder(MEDIA / "threshold_6mm_square.mp4", distance=0.6, azimuth=90, elevation=-6, lookat=[0.0, 0, 0.1])
    E.threshold_run("square", 6, SL["wheels"]["speed_floor_confirmed_m_s"], record=rec, tmax=4.0)   # the spec's top speed (rev B clip: 0.20 m/s)
    s = rec.cam.sim
    for _ in range(int(0.6 / s.dt)):
        s.step(); rec(s)
    rec.close()


def clip_cliff():
    """Round 7 (row 21): the clip's own case, then the reflex back-off and the sit, replayed by exp_revc.desk_edge_clip_run
    (the cliff-only cap from the spec, standing, head-on, the spec's cliff-sensor beam).  The figures of the replay must
    equal results/desk_edge_clip.json (exp_revc.py clip_case), or the clip is not kept."""
    import json
    import exp_revc as RC
    stored = json.loads((S.RESULTS / "desk_edge_clip.json").read_text())["clip"]
    rec = Recorder(MEDIA / "desk_edge_stop.mp4", label="Simulation, not a real robot",
                   distance=0.85, azimuth=35, elevation=-18, lookat=[0.24, 0, 0.06], track=False)
    got = RC.desk_edge_clip_run(record=rec, tail_s=0.5)
    got = json.loads(json.dumps(got, default=float))
    print("  replay: stop %.2f mm, at rest %.2f mm, back-off %.1f mm, after the sit %.2f mm, fell %s"
          % (got["closest_during_stop_mm"], got["at_rest_mm"], got["backoff_mm"], got["end_mm"], got["fell"]))
    if got != stored:
        if rec.cam is not None:
            rec.cam.close()
        p = rec.video.close()
        p.unlink(missing_ok=True)
        raise RuntimeError("desk_edge_stop.mp4 not kept: the replay %s differs from results/desk_edge_clip.json %s" % (got, stored))
    rec.close()


def clip_knock():
    rec = Recorder(MEDIA / "knock_half_speed.mp4", slow=0.5, distance=0.62, azimuth=75, elevation=-8, lookat=[0.08, 0, 0.12], track=False)
    E.knock(record=rec, caps={"knock_cap_0.48": 0.48})
    rec.close()


def clip_spin_edge():
    """Turn on the spot at the yaw cap beside a desk edge (the revision B spin_edge experiment), in half-speed slow
    motion seen from above: the tail swings towards the edge, the stern cliff sensor sees the drop and the spine
    brakes.  Edge 115 mm from the turn centre, crossed by the tail after 90 degrees of
    turn, so the turn is long enough to see; the worst case in results/spin_edge.json is a 90 mm edge at 30 degrees."""
    cap = E.SL["wheels"]["yaw_rate_deg_s"]
    d_mm, th = 115.0, 90.0
    rec = Recorder(MEDIA / "spin_at_desk_edge.mp4", slow=0.5, poster_frac=0.85, distance=0.62, azimuth=180, elevation=-62,
                   lookat=[0.0, 0.0, 0.03], track=False)
    r = E.spin_edge_run(cap, d_mm, th, record=rec, beam_half_deg=_beam_half_deg())
    s = rec.cam.sim
    for _ in range(int(1.0 / s.dt)):
        s.step(); rec(s)
    rec.close()
    print("  spin at %g deg/s, edge %g mm from the turn centre, theta %g: min contact-to-edge %.1f mm, triggered %s by %s, fell %s"
          % (cap, d_mm, th, r["min_contact_to_edge_mm"], r["triggered"], r["trigger_sensor"], r["fell"]))


def clip_reverse_glancing_revb():
    """Revision B only (free reversing; revision C refuses it, wheels.reverse_rule = retrace).  Reversing in the standing pose almost alongside a desk edge (77.5 deg between the direction of travel and the edge
    normal), seen from above, half speed: the stern sensors never see the drop first; a bow sensor does, after the drive
    wheel has reached the edge (edge_sweep).  Hard-cap mass, tyre friction 0.5, sampling phase 6.7 ms (a worst case)."""
    v, ang = E.SL["wheels"]["reverse_m_s"], 77.5
    rec = Recorder(MEDIA / "reverse_glancing_edge_revB.mp4", slow=0.5, poster_frac=0.97, distance=0.85, azimuth=180, elevation=-88,
                   lookat=[0.0, 0.0, 0.0], track=True)
    r = E.cliff_run(v, "stand", ang, True, mass="cap", mu=0.5, phase_ms=6.7, start_mm=E.start_for(v, ang), record=rec)
    s = rec.cam.sim
    for _ in range(int(0.6 / s.dt)):
        s.step(); rec(s)
    rec.close()
    print("  reverse stand %g deg: closest %.1f mm, at rest %.1f mm, trigger %s, fell %s" % (ang, r["min_over_run_mm"], r["min_axle_to_edge_mm"],
                                                                                          r["trigger_sensor"], r["fell"]))


def clip_reverse_glancing_revc():
    """Revision C, the same glancing case seen from above at half speed: the robot has driven forward almost alongside a desk edge
    (heading 102.5 deg to the edge normal, i.e. 77.5 deg from the edge on the way out), stops, and reverses back along that path
    (the revision C reverse rule), with the side cliff sensor pair and the 25 deg beam.  Hard-cap mass, tyre friction 0.5."""
    import exp_revc as RC
    path = MEDIA / "reverse_glancing_edge.mp4"      # the founder page's clip name; revision C has no free reversing
    rec = Recorder(path, slow=0.5, poster_frac=0.97, distance=0.85, azimuth=180, elevation=-88, lookat=[0.0, 0.0, 0.0], track=True)
    r = RC.retrace_run(102.5, leg_mm=120.0, mass="cap", mu=0.5, phase_ms=6.7, delay_ms=60, start_mm=5.0, record=rec)
    s = rec.cam.sim
    for _ in range(int(0.6 / s.dt)):
        s.step(); rec(s)
    rec.close()
    print("  rev C retrace 102.5 deg: start %.1f mm, forward leg closest %.1f, reverse leg closest %.1f, moved %.0f / %.0f mm, fell %s" % (
        r["start_margin_mm"], r["closest_leg1_mm"], r["closest_leg2_mm"], r["leg1_mm"] or 0, r["leg2_mm"], r["fell"]))


def clip_wade():
    import exp_wade as W
    rec = Recorder(MEDIA / "wade_squat_sim.mp4", distance=0.7, azimuth=125, elevation=-8, lookat=[0, 0, 0.19], track=False)
    W.squat_double(record=rec)
    rec.close()


JOBS = dict(stills=stills, glide=clip_glide, turn=clip_turn, threshold=clip_threshold, cliff=clip_cliff, spin_edge=clip_spin_edge,
            reverse_glancing=clip_reverse_glancing_revc, knock=clip_knock, wade=clip_wade)
EXTRA_JOBS = dict(reverse_glancing_revb=clip_reverse_glancing_revb, reverse_glancing_revc=clip_reverse_glancing_revc)

if __name__ == "__main__":
    for n in sys.argv[1:] or list(JOBS):
        t = time.time()
        print("==", n)
        dict(JOBS, **EXTRA_JOBS)[n]()
        print("   %.1f s" % (time.time() - t))
