"""Explore: side cliff sensors + speed caps, cone beam, worst over a few cases."""
import sys, json, math, time
sys.path.insert(0, ".")
import simlib, exp_glide as E
SP = simlib.SPEC
cfg = json.loads(sys.argv[1])
side = cfg.get("side")          # [x, y, z] left
if side:
    for nm, sg in (("cliff_side_left", 1), ("cliff_side_right", -1)):
        SP["sensors"].append(dict(name=nm, row="side", position_mm=[side[0], sg * side[1], side[2]], part="probe"))
    # expected floor distance per pose from the settled model
    ex = {}
    for pose, key in (("sit", "seated"), ("stand", "standing"), ("tall", "tall")):
        g = simlib.Sim(pose=pose); E.settle(g, pose, 0.4)
        ex[key] = round(E._expected_floor_range(g, "cliff_side_left")[0] * 1000, 1)
    SP["safety_limits"]["cliff"]["expected_floor_distance_mm"]["side"] = ex
    print("side expected", ex)
E._EDGE_POINTS.clear()
for k, val in cfg.get("rules", {}).items(): SP["safety_limits"]["cliff"][k] = val
v = cfg.get("v", 0.2); rev = cfg.get("rev", False); pose = cfg.get("pose", "stand")
half = cfg.get("half", 12.5); delay = cfg.get("delay", 60)
angs = cfg.get("angles", [0, 30, 50, 60, 65, 70, 75, 80, 85, 87.5, 88.75])
t = time.time()
row = []
for a in angs:
    w = E.cliff_worst(v, pose, float(a), rev, masses=tuple(cfg.get("masses", ["design", "cap"])), mus=tuple(cfg.get("mus", [0.3, 0.8])),
                      phases=tuple(cfg.get("phases", [0.0, 6.7])), rules=E._delay_rules(delay), start_mm=E.start_for(v, float(a)), beam_half_deg=half,
                      slope_deg=cfg.get("slope", 0.0), slope_dir_deg=cfg.get("sdir", 0.0), brake_m_s2=cfg.get("brake"))
    row.append((a, round(w["worst_mm"], 1), w["trigger_sensors"]))
print(json.dumps(cfg), "%.0fs" % (time.time() - t))
for r in row: print("  %6.2f %6.1f %s" % r)
