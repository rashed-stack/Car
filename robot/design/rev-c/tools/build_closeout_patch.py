#!/usr/bin/env python3
"""Closeout lane: build proposals/closeout.patch.json (re-audit R1, R2, R4) on top of the candidate spec.

    python3 tools/build_closeout_patch.py <spec.json> <revc_pose_change_slope.json> <revc_pose_change.json> <out.patch.json>

The figures are read from result files, not typed: the slope leftovers from sim/exp_revc.py pose_change_slope (closeout
run), the level leftover from sim/exp_revc.py pose_change (the full run's grid, wheel hold on).  Each operation carries
the current value as "old", so tools/apply_patch.py refuses it on any other spec.
"""
import json
import sys

spec_p, slope_p, pc_p, out_p = sys.argv[1:5]
S = json.load(open(spec_p, encoding="utf-8"))
SL = json.load(open(slope_p))
PC = json.load(open(pc_p))
ST = S["stability"]
CL = S["safety_limits"]["cliff"]
EM = ST["edge_stop_margin_mm"]
ops = []


def op(kind, path, old, new, why, source):
    o = {"op": kind, "path": path}
    if kind != "add":
        o["old"] = old
    if kind != "delete":
        o["new"] = new
    o["why"], o["source"] = why, source
    ops.append(o)


# R1: the bench-confirmation sentence still quoted the margins before the audit-fix re-derivation (15.5, 12.7, 14.8)
old = CL["bench_confirmation"]
a = old.index("forward ")
b = old.index("). The week-7")
new = old[:a] + "forward %g mm (rule %g), single fault %g (rule %g), reversing by the retrace rule %g (rule %g), turning on the spot %g (rule %g" % (
    EM["cliff_only_worst"], CL["min_axle_to_edge_mm_worst_case"], EM["depth_fault_worst"], CL["min_axle_to_edge_mm_single_fault"],
    EM["reversing_worst"], CL["min_axle_to_edge_mm_reversing"], EM["turn_on_the_spot_worst"], CL["min_axle_to_edge_mm_reversing"]) + old[b:]
op("set", "safety_limits.cliff.bench_confirmation", old, new,
   "The sentence still quoted the margins from before the audit-fix re-derivation (15.5, 12.7, 14.8 mm); it now quotes stability.edge_stop_margin_mm", "R1")

# R4: the pose-change leftover on a desk sloping toward the edge, next to the level figure
lvl = [g for g in PC["grid"] if g["wheel_hold"] and g["change"] == "tall->sit"][0]
block = {"level": {"tall->sit at %g deg/s" % lvl["rate_deg_s"]: lvl["worst"]["closest_mm"]}}
for k, v in SL["cases"].items():
    sd, ch = k.split("_", 1)
    if float(sd) == 0.0:
        continue
    block.setdefault("slope_%sdeg_toward_edge" % sd, {})["%s at %g deg/s" % (ch, v["rate_deg_s"])] = v["worst"]["closest_mm"]
s69 = block["slope_6.9deg_toward_edge"]
op("add", "stability.pose_change_edge_mm.closest_with_hold_mm", None, block,
   "Re-audit R4: the leftover was quoted for a level desk only; on a desk sloping 6.9 deg toward an edge behind, tall->sit ends %g mm from it (level %g)"
   % (s69["tall->sit at 45 deg/s"], lvl["worst"]["closest_mm"]), "R4")
old = ST["pose_change_edge_mm"]["basis"]
runs = sum(len(c["rows"]) for c in SL["cases"].values())
falls = sum(r["fell"] for c in SL["cases"].values() for r in c["rows"])
add = (" closest_with_hold_mm: closest approach of any wheel centre to an edge during the pose change, wheel hold on, placed 15 mm from the edge; "
       "level = the pose_change grid (eight directions, friction 0.3/0.8); slope_<d>deg_toward_edge = sim/exp_revc.py pose_change_slope: the desk slopes "
       "d deg down towards the edge (gravity turned), edge ahead, left, behind or right, design and hard-cap mass, friction 0.3/0.5, the creep while "
       "settling on the slope included (%d runs including %d on a level desk with the same set-up, %d falls). On the steepest slope below the stop-and-sit slope (6.9 deg) tall->sit at the reflex rate ends "
       "%g mm from an edge behind and tall->stand (the move slope mode itself commands, wheels.slope_mode.poses_allowed) %g mm, against %g mm on a level desk: "
       "about %.1f mm worse, still on the desk; the stern row then reads the edge and safety_limits.cliff.stationary_trip applies (not simulated)"
       % (runs, sum(len(c["rows"]) for k, c in SL["cases"].items() if float(k.split("_")[0]) == 0.0), falls, s69["tall->sit at 45 deg/s"], s69["tall->stand at 29.5 deg/s"], lvl["worst"]["closest_mm"],
          lvl["worst"]["closest_mm"] - s69["tall->sit at 45 deg/s"]))
op("set", "stability.pose_change_edge_mm.basis", old, old + "." + add if not old.endswith(".") else old + add,
   "Re-audit R4: state the slope figure next to the level one", "R4")

# R2: blocks quoted from attack runs that run_all.sh does not make: say so where they are quoted
eor = ST["edge_outside_rating_mm"]
old = eor["basis"]
op("set", "stability.edge_outside_rating_mm.basis", old,
   old + ". Not made by sim/run_all.sh and read by no automatic check (revc_claims.py, make_report.py, budgets.py): re-run tools/auditfix_attack.py "
         "(chamfer, lowmu, shove) to check these figures after any change to the wheels, brakes, sensors or mass",
   "Re-audit R2: the attack-only figures are checked by nothing; the spec now says so", "R2")
op("add", "stability.knock_stiffer_tip_N_basis", None,
   "stability.knock_stiffer_tip_N: impact and held force at the bill tip, sim/exp_revc.py knock profile with the tip contact stiffness and damping varied "
   "(audit-fix lane, tools/auditfix_attack.py knock; key = surface error in mm, then the tip variant). Not made by sim/run_all.sh and read by no "
   "automatic check: re-run tools/auditfix_attack.py knock after any change to the knock profile, N1 or the bill tip. safety_limits.knock.bench_gate "
   "keeps the knock off until the measured tip gives at most 12 N impact and 8 N held",
   "Re-audit R2: knock_stiffer_tip_N had no basis and is checked by nothing; stated next to it (a sibling key, so the block stays a table of cases)", "R2")

json.dump(ops, open(out_p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
open(out_p, "a").write("\n")
print("wrote %s: %d operations" % (out_p, len(ops)))
