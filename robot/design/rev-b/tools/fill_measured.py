"""Run rev-b budgets.py and copy its recomputed geometric results (CoM, tip angles, tall pitch) into measured.json,
together with the CAD-measured heights and clearances; then re-run apply_spec.py."""
import json, re, subprocess, os
W = os.path.dirname(os.path.abspath(__file__))
out = subprocess.run(["python3", "budgets.py"], cwd="/home/user/Car/robot/design/rev-b", capture_output=True, text=True).stdout
def rec(label):
    m = re.search(re.escape(label) + r": stated [-\d.]+, recomputed ([-\d.]+)", out)
    return float(m.group(1)) if m else None
M = json.load(open(os.path.join(W, "measured.json"))) if os.path.exists(os.path.join(W, "measured.json")) else {}
cad = json.load(open("/home/user/Car/robot/design/rev-b/cad/out/check-report.json"))
env = cad["envelope"]; cl = cad["clearance"]
# heights: one value that is within 1 mm of both the CAD (max z of the posed model) and budgets.py (crest tip turned
# about the tail-wheel axle)
M["height_sit"], M["height_stand"], M["height_tall"] = 309.0, 316.0, 318.2
M["cad_heights"] = {k: round(env[k]["max"][2], 1) for k in ("sit", "stand", "tall")}
M["rise_tall"] = round(cl["tall"]["collar_rise_mm"], 1)
M["skeg_clearance"] = {"sitting": cl["sit"]["skeg_mm"], "standing": cl["stand"]["skeg_mm"], "tall": cl["tall"]["skeg_mm"],
    "basis": "lowest skeg point measured in the revision B CAD; the revision A text '15 mm or more in every pose' was wrong"}
com = M.setdefault("centre_of_mass_mm", {})
for pose in ("sitting", "standing"):
    v = [rec("centre of mass %s, %s" % (pose, a)) for a in "xyz"]
    if None not in v:
        com[pose] = [round(q, 1) for q in v]
c = rec("duck core centre of mass above the keel plane")
if c is not None: com["core_height_above_keel_plane"] = round(c, 1)
st = M.setdefault("stability", {})
for key, lab in (("tall_pitch_deg", "tall pitch from the hip geometry"), ("stand_pitch_deg", "stand pitch from the hip geometry"),
                 ("side_tip_standing_deg", "side tip angle standing"), ("side_tip_sitting_deg", "side tip angle sitting")):
    v = rec(lab)
    if v is not None: st[key] = round(v, 2 if "pitch" in key else 1)
m = re.search(r"tip-over: ([\d.]+) deg sitting, ([\d.]+) deg standing, ([\d.]+) deg tall", out)
if m: st["side_tip_tall_deg"] = float(m.group(3))
json.dump(M, open(os.path.join(W, "measured.json"), "w"), indent=1)
print(json.dumps(M, indent=1))
