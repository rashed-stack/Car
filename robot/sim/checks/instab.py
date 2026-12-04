"""Which lowmu_tilt runs hit MuJoCo's bad-acceleration warning (auto reset)?  Re-runs tilt_run and slope_threshold cases
with a counter on Sim.step.  Usage: python instab.py <sim dir>"""
import sys; sys.path.insert(0, sys.argv[1])
import mujoco, exp_glide as E, simlib
orig = simlib.Sim.step
hits = []
def step(self, n=1):
    r = orig(self, n)
    w = self.d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number
    if w and not getattr(self, "_flag", False):
        self._flag = True; hits.append(float(self.d.time))
    return r
simlib.Sim.step = step
E.Sim.step = step
for mu in E.LOW_MUS + (0.5,):
    for pose in ("sit", "stand", "tall"):
        for d in ("side", "front", "rear"):
            n = len(hits); E.tilt_run(pose, d, "centre", mu=mu)
            if len(hits) > n: print("TILT TABLE unstable:", mu, pose, d, hits[n:], flush=True)
for mu in E.LOW_MUS + (0.5,):
    for pose in ("sit", "stand", "tall"):
        for d in (("side", "front", "rear") if mu == min(E.LOW_MUS) else ("side",)):
            n = len(hits); t = E.slope_threshold(pose, d, mu)
            print("held", mu, pose, d, t["held_deg"], t["fails_deg"], "unstable" if len(hits) > n else "stable", hits[n:], flush=True)
