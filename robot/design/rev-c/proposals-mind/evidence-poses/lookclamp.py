"""Poses lane: the brain's look clamp (Body.move_joints soft clamp + Body._envelope_clamp) on the patched limits.json,
over a grid of look requests; every result must lie in the spec envelope and in the head clearance band."""
import json, sys, types, itertools
sys.path.insert(0, ".")
from risha_brain.body import body as B
from risha_brain.paths import load_limits
L = load_limits()
spec = json.load(open("../design/spec.json"))
E = spec["safety_limits"]["neck_head_keepout"]["envelope_deg"]
print("brain H2_SAFE (revision B clamp):", B.H2_SAFE, "| spec revision:", spec["revision"][:1])
self = types.SimpleNamespace(limits=L, _own_limits=L, _joint_goals={},
                             state=types.SimpleNamespace(joints_deg={"N1": -13.3, "N2": 25.3, "H1": 0.0, "H2": 0.0, "H3": 0.0}))
n = bad = 0; worst = 99
for yaw, pitch, roll in itertools.product(range(-160, 161, 10), range(-35, 41, 5), (None, -20, -10, 0, 10, 20)):
    t = {"H1": yaw, "H2": pitch}
    if roll is not None: t["H3"] = roll
    # soft clamp as in move_joints
    for j in list(t):
        lim = L["joints"][B.JOINTS.index(j)]
        t[j] = min(lim["max_cdeg"] / 100, max(lim["min_cdeg"] / 100, float(t[j])))
    B.Body._envelope_clamp(self, t)
    h1, h2, h3 = t["H1"], t["H2"], t.get("H3", 0.0)
    hmax = min(E["H2"][1], E["H2_max_base"] - E["H2_per_abs_H1"] * abs(h1) - E["H2_per_abs_H3"] * abs(h3))
    ok = abs(h1) <= E["H1"][1] + 1e-9 and abs(h3) <= E["H3"][1] + 1e-9 and E["H2"][0] - 1e-9 <= h2 <= hmax + 0.01
    n += 1; bad += not ok; worst = min(worst, hmax - h2)
print("look requests:", n, "results outside the envelope:", bad, "| highest H2 after clamp:",
      max(0, 0) or "see below")
for yaw, pitch in ((0, 35), (0, 40), (90, 35), (148, 35), (0, -35)):
    t = {"H1": yaw, "H2": pitch}
    for j in list(t):
        lim = L["joints"][B.JOINTS.index(j)]
        t[j] = min(lim["max_cdeg"] / 100, max(lim["min_cdeg"] / 100, float(t[j])))
    ch = B.Body._envelope_clamp(self, t)
    print("look(yaw %4d, pitch %3d) -> H1 %.2f H2 %.2f clamped %s" % (yaw, pitch, t["H1"], t["H2"], ch))
