#!/usr/bin/env python3
"""Final-merge lane: re-base the brain-side patch (proposals-mind/mind.patch.json) on the current candidate.

    python3 tools/build_mind_rebase.py <candidate spec.json> [<out patch> <out log>]

mind.patch.json was made against an older candidate (sha256 6d1f8b71...). Since then the audit fixes
(proposals/auditfix.patch.json, 28 ops) and the close-out (proposals/closeout.patch.json, 5 ops) moved it.
This tool does not force the patch through. It:
  1. re-reads every "old" value from the spec the operation is applied to (as reconcile_lanes.py does) and logs it;
  2. makes the content decisions where an audit fix and a brain-side decision speak about the same rule (DECISIONS
     below: each says what changed, why, and which evidence supports it);
  3. takes the knock figures from this lane's re-runs on the merged sim (proposals-mind/evidence-final/);
  4. writes the patch and a JSON log of every operation that changed (index, path, what, why).
Defaults: proposals-mind/mind.rebased.patch.json and proposals-mind/evidence-final/rebase_final.json.
"""
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REVC = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import apply_patch as AP  # noqa: E402

SPEC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REVC, "proposals-mind", "mind.rebased.patch.json")
LOG = sys.argv[3] if len(sys.argv) > 3 else os.path.join(REVC, "proposals-mind", "evidence-final", "rebase_final.json")
EV = os.path.join(REVC, "proposals-mind", "evidence-final")

cand = json.load(open(SPEC))
ops = json.load(open(os.path.join(REVC, "proposals-mind", "mind.patch.json")))
log = []


def find(path, kind=None):
    hits = [i for i, o in enumerate(ops) if o["path"] == path and (kind is None or o["op"] == kind)]
    if len(hits) != 1:
        raise SystemExit("expected one op at %s, found %d" % (path, len(hits)))
    return hits[0]


def change(i, field, value, why, evidence):
    before = ops[i].get(field)
    ops[i][field] = value
    ops[i]["final_merge"] = (ops[i].get("final_merge", "") + " " + why).strip()
    log.append(dict(kind="content", index=i, path=ops[i]["path"], field=field, before=before, after=value, why=why, evidence=evidence))


def insert_after(i, op, why, evidence):
    op = dict(op)
    op["final_merge"] = why
    ops.insert(i + 1, op)
    log.append(dict(kind="added", index=i + 1, path=op["path"], field="op", before=None, after=op.get("new"), why=why, evidence=evidence))
    return i + 1


# ------------------------------------------------------------------ D1: the edge reflex action (Q5 x audit A1)
i = find("safety_limits.cliff.action")
change(i, "new",
       "Brake at 2 m/s2 (1.8 in slope mode), back off up to 20 mm (standing, inside the retrace allowance; backoff_rule), "
       "sit with the wheels held (posture.wheel_hold)",
       "D1: keeps the audit-fix wheel hold (A1, re-audit R1 note) and adds the brain-side back-off conditions (Q5). "
       "gen_limits still finds 'Brake at 2 m/s2' and 'back off up to 20 mm'.",
       "evidence/closeout (R1 table: 'keep with the wheels held'); stability.pose_change_edge_mm (sim/exp_revc.py pose_change)")

# ------------------------------------------------------------------ D2: back-off rule and the parked trip (Q5 x audit A10)
i = find("safety_limits.cliff.backoff_rule")
change(i, "new", ops[i]["new"] + ". A trip while the wheels are commanded still follows cliff.stationary_trip, with the same "
       "per-pose rule (backoff_by_pose_mm): only a standing robot moves its wheels",
       "D2: one rule for moving and parked trips; links Q5 to the audit-fix parked-trip rule (A10).",
       "wheels.travel_poses (wheels move only standing, the basis of every simulated edge margin, sim/exp_revc.py)")
i = insert_after(i, {
    "op": "set", "path": "safety_limits.cliff.stationary_trip", "old": None,
    "new": ("A trip while the wheels are commanded still (parked, sitting, standing or tall): the spine keeps the hub speed loops "
            "at zero (held, not freewheeling), raises CLIFF with the row, refuses any wheel command towards the tripped row, and "
            "tells the brain. Only a standing robot moves away by itself (cliff.backoff_by_pose_mm; wheels move only standing, "
            "wheels.travel_poses): if the stern row tripped and the bow and side rows read floor, it drives forward away from the "
            "edge at the reverse cap until the stern row reads floor (at most backoff_max_mm); if the bow row tripped it backs off "
            "only when the no-allowance back-off is enabled (reverse_rule, bench-gated); a side-row trip is held (the wheels "
            "cannot move the robot sideways). Seated or tall the wheels stay held and the robot does not move by itself; the "
            "brain may stand it first (a pose change with the wheel hold, stability.pose_change_edge_mm), and the standing rule "
            "then applies. Not simulated. Limit, not cured: the hub motors cannot resist a sideways push, so on a slippery desk "
            "(friction 0.3) a steady push of about 5 N for 1 s or more can slide a parked robot off "
            "(stability.edge_outside_rating_mm.shove)"),
    "why": "One back-off rule: the audit-fix parked trip drove the wheels forward in any pose, which contradicts wheels.travel_poses and the brain-side backoff_by_pose_mm (seated 0, tall 0).",
    "source": "Q5, A10"},
    "D2: the parked-trip escape is limited to the standing pose (was: any pose).",
    "wheels.travel_poses; backoff_by_pose_mm (Q5); A10 response (rule not simulated)")
i = insert_after(i, {
    "op": "set", "path": "safety_limits.cliff.no_reading", "old": None,
    "new": ("A sensor that returns no floor (glass, glossy black), or whose reading has gone stale (cliff.stale_reading), is "
            "treated as a cliff (reason NO_FLOOR): brake, back off only as backoff_rule allows, sit with the wheels held"),
    "why": "Names the stale-reading path (Q4) and the per-pose back-off (Q5) in the audit-fix no-reading sentence (A1).",
    "source": "Q4, Q5, A1"},
    "D3: the no-reading sentence now names the stale reading and the back-off rule.",
    "cliff.stale_reading (Q4, CTRL.md); cliff.backoff_rule (Q5)")

# ------------------------------------------------------------------ D4: posture changes and the wheel hold (Q6 x audit A1)
i = find("safety_limits.posture.hips_wait_for_wheels")
change(i, "new", ops[i]["new"] + "; during the hip move the wheels are then held in place (posture.wheel_hold)",
       "D4: Q6 (hips wait for the wheels to stop) and A1 (wheels held during every hip move) are one sequence: stop, then hold.",
       "stability.pose_change_edge_mm (sim/exp_revc.py pose_change, with the hold)")

# ------------------------------------------------------------------ D5: brain-lost budget (Q21 x audit A1, A2)
i = find("safety_limits.brain_heartbeat.sit_budget_ms.basis")
change(i, "new", ops[i]["new"] + ". Since audit A2 slope mode starts on the first slope reading, so a robot driving at 0.18 m/s "
       "onto a slope brakes at 1.8 m/s2: that is the 100 ms term. The wheel hold during the reflex sit (posture.wheel_hold, "
       "audit A1) acts on the hub motors only and does not lengthen the hip move",
       "D5: the budget already uses the slope-mode brake from 0.18 m/s; states that the audit-fix rules do not change its terms.",
       "budgets.py brain-lost checks; CTRL.md Q21 table (firmware host sim, simulated_worst_ms)")

# ------------------------------------------------------------------ D6: knock forces (Q16 x audit A11): re-run on the merged sim
i = find("contact_forces_N[where=Bill tip during a knock].simulated_N")
res = json.load(open(os.path.join(EV, "revc_knock_h2_28_merged.json")))
assert res["rows"]["0"]["pose_deg"]["H2"] == 28
bys = {k: {"impact_N": round(v["peak_N"], 2), "held_N": round(v["steady_N"], 2)} for k, v in res["rows"].items()}
new = copy.deepcopy(ops[i]["new"])
assert new["by_surface_error_mm"] == bys, "the re-run differs from the brain-side lane's figures"
new["held_N"] = max(v["held_N"] for v in bys.values())
new["impact_N"] = max(v["impact_N"] for v in bys.values())
new["basis"] = new["basis"] + (". Re-run by the final-merge lane on the merged simulation (dyn, audit-fix and close-out sim "
                               "diffs): identical rows (proposals-mind/evidence-final/revc_knock_h2_28_merged.json)")
change(i, "new", new, "D6: knock rows re-run at H2 28 on the merged simulation; identical to the brain-side lane's rows (7.74 N held, 8.39 N impact).",
       "proposals-mind/evidence-final/revc_knock_h2_28_merged.json (sim/exp_revc.py knock)")
stiff = json.load(open(os.path.join(EV, "knock_stiffer_tip_h2_28.json")))["rows"]
i = insert_after(i, {
    "op": "set", "path": "stability.knock_stiffer_tip_N", "old": None,
    "new": {k: {"impact_N": v["peak_N"], "held_N": v["held_N"]} for k, v in stiff.items()},
    "why": "The audit-fix stiffer-tip figures were made at the old knock pose (H2 32); re-run at the brain-side knock pose (H2 28).",
    "source": "Q16, A11"},
    "D6: stiffer-tip knock figures re-run at H2 28 (10x stiffer tip on a 10 mm high surface: 14.81 N impact, was 12.9 N at H2 32).",
    "proposals-mind/evidence-final/knock_stiffer_tip_h2_28.json (audit-fix tools/auditfix_attack.py knock; H2 32 control reproduces the old figures exactly)")
i = insert_after(i, {
    "op": "set", "path": "stability.knock_stiffer_tip_N_basis", "old": None,
    "new": ("stability.knock_stiffer_tip_N: impact and held force at the bill tip, sim/exp_revc.py knock profile at the revision C "
            "knock pose (N2 52, H2 28) with the tip contact stiffness and damping varied (audit-fix tools/auditfix_attack.py knock, "
            "re-run by the final-merge lane after the knock pose moved from H2 32 to 28; key = surface error in mm, then the tip "
            "variant). Not made by sim/run_all.sh and read by no automatic check: re-run tools/auditfix_attack.py knock after any "
            "change to the knock profile, N1, the knock pose or the bill tip. safety_limits.knock.bench_gate keeps the knock off "
            "until the measured tip gives at most 12 N impact and 8 N held"),
    "why": "Basis names the pose the figures were made at.",
    "source": "Q16, A11"},
    "D6: basis says the figures are at H2 28.", "same")

# ------------------------------------------------------------------ re-base every old value in order, and check
spec = copy.deepcopy(cand)
for k, op in enumerate(ops):
    if op["op"] in ("set", "delete"):
        cur = AP.get(spec, op["path"])
        if op.get("old", "<missing>") is None or not AP._eq(cur, op["old"]):
            if op.get("old") is not None:
                log.append(dict(kind="old re-read", index=k, path=op["path"], field="old", before=op["old"], after=cur,
                                why="old value moved in the candidate (audit fix or close-out); new value decided above",
                                evidence="apply_patch --check refusal"))
            op["old"] = cur
    spec = AP.apply_ops(spec, [op])

for e in log:   # indices in the final patch (inserts shift later operations)
    e["index"] = [k for k, o in enumerate(ops) if o["path"] == e["path"]][0]
with open(OUT, "w") as f:
    json.dump(ops, f, indent=1, ensure_ascii=False)
    f.write("\n")
with open(LOG, "w") as f:
    json.dump(log, f, indent=1, ensure_ascii=False)
    f.write("\n")
print("%d operations (was 92); %d log entries -> %s" % (len(ops), len(log), OUT))
for e in log:
    print("  %-11s #%d %s (%s)" % (e["kind"], e["index"], e["path"], e["why"][:90]))
