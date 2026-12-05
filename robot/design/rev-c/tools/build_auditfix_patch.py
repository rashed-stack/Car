#!/usr/bin/env python3
"""Audit-fix lane: write proposals/auditfix.patch.json, the spec operations that answer the revision C audit (AUDIT.md,
findings A1 to A13).  Every 'old' value is read from the spec given.

    python3 build_auditfix_patch.py inputs  <candidate spec.json> <out.json>
    python3 build_auditfix_patch.py derived <spec after inputs.json> <derived_dyn.json> <results_audit dir> <patch_in.json> <patch_out.json>

'inputs' holds the lane's rule decisions (text and limits the simulations read).  'derived' appends the figures the
spec quotes from results: derive_dyn.py's output (its "quoted" block, computed by revc_claims.figures()) and the
audit-fix attack runs (tools/auditfix_attack.py: chamfer, low friction, knock with a stiffer tip, shove).  Nothing in
the derived part is typed by hand: every value is read from those files.
"""
import copy
import json
import re
import sys


def finder(spec):
    def find(path):
        cur = spec
        for key, sel in re.findall(r"\.?([^.\[\]]+)|\[([^\]]*)\]", path):
            if key:
                cur = cur[key]
            elif "=" in sel:
                f, v = sel.split("=", 1)
                cur = next(x for x in cur if str(x.get(f)) == v)
            elif sel.startswith('"'):
                cur = cur[sel.strip('"')]
            else:
                cur = cur[int(sel)]
        return copy.deepcopy(cur)
    return find


def exists(find, path):
    try:
        find(path)
        return True
    except (KeyError, IndexError, StopIteration, TypeError):
        return False


def inputs(spec):
    find = finder(spec)
    ops = []
    setp = lambda p, new, why, src: ops.append({"op": "set", "path": p, "old": find(p), "new": new, "why": why, "source": src})
    addp = lambda p, new, why, src: ops.append({"op": "add", "path": p, "new": new, "why": why, "source": src})
    W = "safety_limits.wheels.slope_mode"
    sm = find(W)
    # ---------------------------------------------------------------- A2: slope mode starts on the first reading
    setp(W + ".persistence_ms", 0,
         "Slope mode now starts on the first reading over the threshold; the 200 ms persistence left the level caps and the 2.0 m/s2 brake on a steep slope for 0.2 s", "A2")
    addp(W + ".release_persistence_ms", 500, "The 500 ms persistence for leaving slope mode (was only in the rule text) is kept and stated as a field", "A2")
    addp(W + ".start_settle_ms", 200,
         "After power-up, a set-down, a body change or a hip move the wheels wait until the slope figure has been valid for 200 ms, so they never start on a slope with the level caps", "A2")
    addp(W + ".entry_rule",
         "Slope mode starts on the first R24 reading of %g deg or more (no persistence to enter). A robot faster than the slope-mode cap when it starts brakes to "
         "%g m/s at the slope-mode brake (%g m/s2). Every emergency stop uses the brake for the latest slope reading (%g m/s2 from %g deg). The wheels do not start "
         "until the slope figure has been valid for start_settle_ms after power-up, a set-down (pick-up cleared), a body change or a hip move"
         % (sm["threshold_deg"], sm["speed_m_s"], sm["brake_m_s2"], sm["brake_m_s2"], sm["threshold_deg"]),
         "Audit A2: closes the 200 ms window in which the level caps ran on a slope (6.9 deg: 14.1 mm against the 15 mm rule, brake margin 1.95)", "A2")
    old_rule = sm["rule"]
    new_rule = old_rule.replace("While the measured slope is 2 deg or more (200 ms), ", "From the first reading of 2 deg or more (entry_rule), ")
    assert new_rule != old_rule, "slope_mode.rule text changed"
    setp(W + ".rule", new_rule, "The rule text says slope mode starts on the first reading (A2)", "A2")
    # ---------------------------------------------------------------- A1: pose changes hold the wheels
    po = find("safety_limits.posture")
    addp("safety_limits.posture.wheel_hold", {
        "rule": "During every hip move (commanded sit, stand and tall, the reflex sits, the posture sequence) the spine holds each drive wheel's angle "
                "in the world: the hub speed command is offset by minus the hip rate (hip encoder) and minus the torso pitch rate (IMU gyro), so the "
                "tyres do not roll and the robot does not travel along the desk. Simulated with the hold: stability.pose_change_edge_mm",
        "why": "Audit A1: with the wheels held still against the swing arm a pose change rolls the tyres with the arm; standing to sitting moved the "
               "tail wheel 11 mm and tall to sitting at the reflex rate 26 mm, so a robot that had stopped at an edge could sit itself over it",
        "motors_disabled": "With MOTOR_ENABLE low (stop button, fault, unknown body) the hold is not available: the spine starts no hip move then "
                           "(the stop button also cuts the servo rails; that slump is not simulated)",
        "brain_side": "None: the hold is inside the spine's hip moves; the brain's pose commands are unchanged"},
         "Audit A1: pose changes near an edge moved the wheels with no driving; the hold cancels the tyre roll", "A1")
    cl = find("safety_limits.cliff")
    setp("safety_limits.cliff.action", "Brake at 2 m/s2 (1.8 in slope mode), back off up to 20 mm, sit with the wheels held (posture.wheel_hold)",
         "The reflex ends with a sit; the sit holds the wheels so it does not roll the robot toward the edge (A1)", "A1")
    setp("safety_limits.cliff.no_reading", cl["no_reading"].replace("brake, back off, sit", "brake, back off, sit with the wheels held"),
         "Same as cliff.action (A1)", "A1")
    # ---------------------------------------------------------------- A10: a cliff trip while the wheels are still
    addp("safety_limits.cliff.stationary_trip",
         "A trip while the wheels are commanded still (parked, sitting, standing or tall): the spine keeps the hub speed loops at zero (held, not "
         "freewheeling), raises CLIFF with the row, refuses any wheel command towards the tripped row, and tells the brain. If the stern row "
         "tripped and the bow and side rows read floor, it drives forward away from the edge at the reverse cap until the stern row reads floor "
         "(at most backoff_max_mm); if the bow row tripped it backs off only when the no-allowance back-off is enabled (reverse_rule, "
         "bench-gated); a side-row trip is held (the wheels cannot move the robot sideways). Not simulated. "
         "Limit, not cured: the hub motors cannot resist a sideways push, so on a slippery desk (friction 0.3) a steady push of about 5 N for 1 s "
         "or more can slide a parked robot off (stability.edge_outside_rating_mm.shove)",
         "Audit A10: the spec did not say what the robot does when a cliff sensor trips while it is still", "A10")
    # ---------------------------------------------------------------- A9: the desk the margins assume
    addp("safety_limits.cliff.desk_assumptions",
         "The revision C edge margins assume a square desk edge and tyre friction 0.3 or more. A rounded or chamfered edge lets the robot "
         "stop with a wheel closer to where the flat top ends, and on friction under 0.3 the tyre cannot give the slope-mode brake down a "
         "steep slope (simulated: stability.edge_outside_rating_mm). Desks with rounded edges or friction under 0.3 are outside the rating "
         "until the week-7 edge bench (which adds a 3 mm chamfered or rounded edge) shows otherwise",
         "Audit A9: rounded edges and low friction break the forward margin and were not stated as limits", "A9")
    # ---------------------------------------------------------------- A11: knock tip stiffness on the bench
    addp("safety_limits.knock.bench_gate",
         "Week-7 bench: measure the bill-tip contact stiffness (silicone cap on the PETG bill, force against deflection on a force plate) and "
         "re-run sim/exp_revc.py knock with it. The knock stays disabled until the measured impact is at most 12 N and the held force at most "
         "8 N; a tip much stiffer than estimated exceeds the impact limit (stability.knock_stiffer_tip_N)",
         "Audit A11: the knock's impact depends on an unmeasured tip stiffness", "A11")
    # ---------------------------------------------------------------- A3: the brain parses "lo..hi" ranges from the go tool's args
    go = "body_tools[name=go]"
    dist = find(go + ".args.distance_cm")
    assert dist.startswith("-20..100 ")
    setp(go + ".args.distance_cm", "-20..100",
         "The brain reads each argument as a range 'lo..hi'; the note after the range made it read distance_cm as free text and refuse every go (audit A3: 31 brain tests failed)", "A3")
    lim = find(go + ".limits")
    setp(go + ".limits", lim.replace("reverse 0.05 m/s only back along the path just driven (REVERSE_NOT_RETRACE otherwise)",
                                     "a negative distance_cm only backs along the straight path just driven (safety_limits.wheels.reverse_rule), at 0.05 m/s (REVERSE_NOT_RETRACE otherwise)"),
         "The retrace note moves from the argument range to the limits text (A3)", "A3")
    # ---------------------------------------------------------------- A5: stale text in the spec
    fb = find("audio.fallback")
    assert "40 mm driver in 70 cc" in fb
    setp("audio.fallback", fb.replace("40 mm driver in 70 cc", "the 36 mm driver (revision C) in 70 cc"),
         "Revision C's speaker is 36 mm; the chest fallback quoted the 40 mm driver (audit A5)", "A5")
    return ops


def derived(spec, der, attack_dir):
    """Figures the spec quotes from results, read from derive_dyn.py output and the audit-fix attack files."""
    import os
    find = finder(spec)
    ops = []

    def put(path, new, why, src):
        if exists(find, path):
            old = find(path)
            if old != new:
                ops.append({"op": "set", "path": path, "old": old, "new": new, "why": why, "source": src})
        else:
            ops.append({"op": "add", "path": path, "new": new, "why": why, "source": src})
    q = der["quoted"]
    # A8: the depth-fault figure is the lower of forward_fine (start offsets to 10 mm) and the audit's finer angle and
    # phase grid (tools/attack.py fine, re-run in this lane: 0.5 deg, 1 ms, offsets 3 to 10 mm); rounded down to 0.1 mm
    import math
    fine = json.load(open(os.path.join(attack_dir, "fine.json")))
    em = "stability.edge_stop_margin_mm."
    q = dict(q)
    why_fine = {}
    for key, case in (("cliff_only_worst", "forward"), ("depth_fault_worst", "depth_fault")):
        f = fine[case]["worst"]["worst_mm"]
        if f < q[em + key]:
            q[em + key] = math.floor(f * 10 + 1e-9) / 10.0
            why_fine[em + key] = ("The finer search grid (attack fine: %s mm at %g deg, start %g mm) is lower than forward_fine; the lower figure is quoted (A8)"
                                  % (f, fine[case]["worst"]["angle_deg"], fine[case]["worst"]["start_mm"]))
    new_blocks = {}
    for path, v in q.items():
        if path.startswith("stability.pose_change_edge_mm.") or path.startswith("stability.slope_entry_edge_mm."):
            blk, key = path.rsplit(".", 1)
            new_blocks.setdefault(blk, {})[key] = v
            continue
        put(path, v, why_fine.get(path) or "Re-derived from the full simulation run at %d g (derive_dyn.py 'quoted', revc_claims.figures)" % spec["mass_rollup_g"]["design_mass"],
            "A8" if path in why_fine else "A12")
    simres = os.environ.get("AUDITFIX_SIM_RESULTS")
    if simres:
        pc = json.load(open(os.path.join(simres, "revc_pose_change.json")))
        held = {g["change"] + " at %g deg/s" % g["rate_deg_s"]: g["worst"]["toward_mm"] for g in pc["grid"] if g["wheel_hold"]}
        free = {g["change"] + " at %g deg/s" % g["rate_deg_s"]: g["worst"]["toward_mm"] for g in pc["grid"] if not g["wheel_hold"]}
        der = dict(der)
        der["pose_change_extra"] = {
            "rule_mm": {"forward_stop_then_poses_worst": 15, "retrace_stop_then_poses_worst": 10},
            "toward_edge_with_hold_mm": held,
            "toward_edge_without_hold_mm": free,
            "basis": pc["method"] + ". With the hold the drive wheels do not roll; the tail contact still moves with the body (tall to sit "
                     "%.1f mm, tall to stand %.1f mm toward an edge behind): a parked robot changing pose 15 mm from an edge can end "
                     "%.1f mm from it, on the desk; the stern row then reads the edge and safety_limits.cliff.stationary_trip applies (not simulated)"
                     % (held["tall->sit at 45 deg/s"], held["tall->stand at 29.5 deg/s"], min(g["worst"]["closest_mm"] for g in pc["grid"] if g["wheel_hold"]))}
        se = json.load(open(os.path.join(simres, "revc_slope_entry.json")))
        der["slope_entry_extra"] = {
            "rule_mm": 15,
            "started_on_slope_by_deg": {k.replace("start_on_slope_", ""): v["worst"]["worst_mm"] for k, v in se.items() if k.startswith("start_on_slope_")},
            "rising_slope_runs": se["rising_slope"]["runs"], "rising_slope_falls": se["rising_slope"]["falls"],
            "brake_margin_before_first_reading": se["brake_before_first_reading"]["worst_margin"],
            "brake_margin_before_first_reading_slope_deg": max(r["slope_deg"] for r in se["brake_before_first_reading"]["rows"].values()),
            "basis": se["method"]}
    if "stability.pose_change_edge_mm" in new_blocks:
        b = dict(new_blocks["stability.pose_change_edge_mm"])
        b.update(der.get("pose_change_extra", {}))
        put("stability.pose_change_edge_mm", b, "Simulated pose changes at an edge with the wheel hold (exp_revc.py pose_change)", "A1")
    if "stability.slope_entry_edge_mm" in new_blocks:
        b = dict(new_blocks["stability.slope_entry_edge_mm"])
        b.update(der.get("slope_entry_extra", {}))
        put("stability.slope_entry_edge_mm", b, "Simulated slope-mode entry (exp_revc.py slope_entry)", "A2")
    # A12: the spin figures by case (derive_dyn.py 'spin' block) were not re-run after +7 g in the candidate
    put("stability.tail_swing_simulated_mm.worst_by_case", der["spin"]["worst_by_case"],
        "Spin re-run at %d g (derive_dyn.py 'spin')" % spec["mass_rollup_g"]["design_mass"], "A12")
    b = find(em + "basis")
    b2 = b.replace("forward includes a finer start and phase grid near the worst angles (forward_fine)",
                   "forward and depth fault include a finer start and phase grid near the worst angles (forward_fine, start offsets up to 10 mm) "
                   "and a 0.5 deg / 1 ms grid (audit-fix lane, tools/attack.py fine); the lower figure is quoted")
    assert b2 != b
    put(em + "basis", b2 + ". The desk is assumed square-edged with tyre friction 0.3 or more (safety_limits.cliff.desk_assumptions)",
        "Basis names the finer grids and the desk assumptions (A8, A9)", "A8")
    # attack runs (outside the rating, A9 / A10 / A11)
    ld = lambda n: json.load(open(os.path.join(attack_dir, n + ".json")))
    ch = ld("auditfix_chamfer")
    sl = ld("slope")
    sh = ld("shove")
    kn = ld("knock")
    out = {"chamfer_45deg_forward_to_flat_end": {k.replace("forward_", "").replace("_chamfer", " m/s, chamfer ") + " mm": v["closest_to_flat_end_mm"]
                                                  for k, v in sorted(ch.items())},
           "friction_0.25_slope_mode_6.9deg_downhill_forward": min(v["worst"]["worst_mm"] for k, v in sl.items() if k.startswith("forward_6.9")),
           "friction_0.25_level_caps_1.99deg_forward": min(v["worst"]["worst_mm"] for k, v in sl.items() if k.startswith("forward_1.99")),
           "shove": "5 N on the chassis towards the edge, standing, hard-cap mass, nearest wheel 15 mm from the edge: friction 0.5 moved %.1f to %.1f mm, "
                    "never fell; friction 0.3 pushed off in %d of %d cases (1 s or longer)" % (
                        min(r["moved_toward_edge_mm"] for r in sh["rows"] if r["mu"] == 0.5), max(r["moved_toward_edge_mm"] for r in sh["rows"] if r["mu"] == 0.5),
                        sum(r["fell"] for r in sh["rows"] if r["mu"] == 0.3), sum(1 for r in sh["rows"] if r["mu"] == 0.3)),
           "rule_mm": spec["safety_limits"]["cliff"]["min_axle_to_edge_mm_worst_case"],
           "basis": "Audit-fix lane, tools/auditfix_attack.py (the audit's attack.py functions): cone, 60 ms, design and hard-cap mass, friction 0.3 "
                    "and 0.5 (chamfer) or 0.25 (low friction), 0.5 deg-coarse approach angles; closest approach of any wheel centre to where the flat "
                    "desk top ends. Outside the rating (safety_limits.cliff.desk_assumptions); no run fell off"}
    put("stability.edge_outside_rating_mm", out, "Edge cases outside the stated rating, simulated (A9, A10)", "A9")
    put("stability.knock_stiffer_tip_N", {k: {"impact_N": v["peak_N"], "held_N": v["held_N"]} for k, v in kn["rows"].items()},
        "Knock forces with a stiffer, softer or lightly damped tip (tools/auditfix_attack.py knock), for the bench gate (A11)", "A11")
    return ops


if __name__ == "__main__":
    if sys.argv[1] == "inputs":
        spec = json.load(open(sys.argv[2]))
        ops = inputs(spec)
        json.dump(ops, open(sys.argv[3], "w"), indent=1, ensure_ascii=False)
        print("inputs: %d operations" % len(ops))
    else:
        spec = json.load(open(sys.argv[2]))
        der = json.load(open(sys.argv[3]))
        ops = json.load(open(sys.argv[5])) + derived(spec, der, sys.argv[4])
        json.dump(ops, open(sys.argv[6], "w"), indent=1, ensure_ascii=False)
        print("total: %d operations" % len(ops))
