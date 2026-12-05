#!/usr/bin/env python3
"""Final-merge lane: the open decisions the audits raised, as spec entries 34 to 37.

    python3 tools/build_final_patch.py <spec after mind.rebased.patch.json> [<out patch>]

Every figure in the text is read from the spec it is built against, so the decision text and spec.json agree.
Default output: proposals/final.patch.json.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_patch as AP  # noqa: E402

SPEC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(HERE), "proposals", "final.patch.json")
s = json.load(open(SPEC))
g = lambda p: AP.get(s, p)  # noqa: E731

assert len(g("open_decisions")) == 33, "expected 33 open decisions before this patch"
emm = g("stability.edge_stop_margin_mm")
cha = g("stability.edge_outside_rating_mm")
pc = g("stability.pose_change_edge_mm")
ks = g("stability.knock_stiffer_tip_N")
kn = g("contact_forces_N[where=Bill tip during a knock].simulated_N")
lim = g("safety_limits.knock")
lvl = pc["closest_with_hold_mm"]["level"]["tall->sit at 45 deg/s"]
slo = pc["closest_with_hold_mm"]["slope_6.9deg_toward_edge"]["tall->sit at 45 deg/s"]
tts = pc["toward_edge_with_hold_mm"]["tall->sit at 45 deg/s"]
k10 = ks["10_10x_stiffer"]["impact_N"]
k3 = ks["12_3x_stiffer"]["impact_N"]
ch2 = cha["chamfer_45deg_forward_to_flat_end"]

texts = [
    ("A9", "Desk rating: the robot is rated for desks with a square edge and a top it grips (tyre friction 0.3 or more) "
           "(safety_limits.cliff.desk_assumptions). On a 2 mm bevel the forward stop ends %s mm from where the flat top ends "
           "(rule %d) and driving slower does not cure it; on a very slippery top a steady 5 N sideways push can slide a parked "
           "robot off. Accept this rating and say it in the user guide, or fund a design change (wider sensor spacing or slower "
           "caps re-derived for bevelled edges) after the week-7 edge bench, which adds a 3 mm bevelled or rounded edge. "
           "Default: the rating as written. [Decide by week 7 (edge bench). Owner: founder.]"
     % (ch2["0.15 m/s, chamfer 2 mm"], cha["rule_mm"])),
    ("A11, Q16", "Knock bench gate: the knock stays switched off until the bill tip's stiffness is measured on the week-7 bench "
                 "and the measured impact is at most %g N and the held force at most %g N (safety_limits.knock.bench_gate). In "
                 "simulation at the knock pose (H2 28) the estimated tip gives %g N held and %g N impact; a tip 3 times stiffer "
                 "%g N and 10 times stiffer %g N impact (over the limit). Accept the gate (the knock may arrive a few weeks after "
                 "the other moves), or ship without the knock. Default: the gate. [Decide by week 7 (tip bench). Owner: founder.]"
     % (lim["impact_force_max_N"], lim["held_force_max_N"], kn["held_N"], kn["impact_N"], k3, k10)),
    ("A1, R4", "Pose change from tall at an edge: with the wheels held, going from tall to sitting still moves the tail contact "
               "%g mm toward an edge behind, because the body changes shape; a robot parked %d mm from an edge ends %g mm from it "
               "on a level desk and %g mm on a desk sloping 6.9 degrees toward the edge (on the desk; the stern sensors then see "
               "the edge and the parked-trip rule applies). Accept, or have the spine refuse TALL whenever a stern sensor is near "
               "an edge (needs a rule and a bench test). Default: accept. [Decide by week 7 (edge bench). Owner: founder, with the "
               "lead.]" % (tts, 15, lvl, slo)),
    ("A10, Q5", "Parked robot at an edge: when an edge sensor trips while the robot stands still, the spine holds the wheels and "
                "refuses to drive toward that edge; only a standing robot moves away by itself (seated or tall it waits for the "
                "brain), and the hub motors cannot resist a sideways push (about 5 N for 1 s on a slippery desk can slide it off). "
                "Not simulated. Accept, or add a hardware brake or a seated-pose escape (new parts or new simulation). Default: "
                "accept, bench-tested in week 7. [Decide by week 7 (edge bench). Owner: founder, with the lead.]"),
]
ops = []
for src, t in texts:
    ops.append({"op": "add", "path": "open_decisions[+]", "new": t,
                "why": "An open decision the audits raised (AUDIT.md), written into the spec so the founder page and the spec agree.",
                "source": src})
json.dump(ops, open(OUT, "w"), indent=1, ensure_ascii=False)
open(OUT, "a").write("\n")
print("%d operations -> %s" % (len(ops), OUT))
for o in ops:
    print(" ", o["new"][:160])
