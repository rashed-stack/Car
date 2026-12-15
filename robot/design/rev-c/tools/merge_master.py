#!/usr/bin/env python3
"""Write revision C's MASTER_SPEC.md from the candidate spec.json (merge lane).

    python3 merge_master.py <spec.json> <out.md> [--report <report.txt>]

Steps (each one refuses and writes nothing if a text it expects is not there exactly the expected number of times):
 1. make_master_c.py steps 1 and 2 (revision B's generator on the candidate spec; three revision B-only figures are
    filled with sentinels, see make_master_c.SHIM).
 2. The text lane's 21 MASTER_SPEC edits (proposals/master_spec_edits.json). Two of them quoted text the dyn lane
    changed afterwards (the slope row and the heartbeat row); they are rebuilt here from the candidate spec.
 3. String sync: every spec string (25 characters or more) that changed from the official revision B spec to the
    candidate and that MASTER_SPEC quotes verbatim exactly once is replaced by the candidate's string.
 4. The "Revision B" summary block is frozen to the official revision B text (it is history; the generator would
    otherwise fill it with revision C numbers), and a "Revision C" block, built from the spec, is put before it.
 5. The merge lane's paragraph edits (merge_md_edits below): prose that paraphrases a value revision C changed.
 6. The brain-side edits (mind_md_edits below; final-merge lane): the three proposals-mind/*_master_spec_edits.md files,
    every figure read from the spec; edits the generator or the string sync already make are checked, not repeated.
 7. Refuse if any sentinel figure is left.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_master_c as MM  # noqa: E402

DESIGN = MM.DESIGN
REVC = os.path.normpath(os.path.join(HERE, ".."))
log = []


def must(md, old, new, count=1, tag=""):
    k = md.count(old)
    if k != count:
        raise SystemExit("%s: %r matched %d times (expected %d)" % (tag, old[:160], k, count))
    log.append("%s: replaced %d x %r" % (tag, k, old[:90]))
    return md.replace(old, new)


def g(x):
    return "%g" % x


def flat(x, p=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from flat(v, "%s.%s" % (p, k) if p else k)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from flat(v, "%s[%d]" % (p, i))
    else:
        yield p, x


def text_lane_edits(S):
    E = json.load(open(os.path.join(REVC, "proposals", "master_spec_edits.json"), encoding="utf-8"))
    out = []
    for e in E:
        e = dict(e)
        if e["old"] == "The day-one rating stays 5 degrees | Stop, sit, refuse travel |":
            # the dyn lane appended a slope-mode sentence to safety_limits.slope.rule, which the table row quotes
            e["old"] = S["safety_limits"]["slope"]["rule"] + " | Stop, sit, refuse travel |"
            e["new"] = S["safety_limits"]["slope"]["rule"] + ". " + S["safety_limits"]["slope"]["measurement"] + " | Stop, sit, refuse travel |"
            e["source"] += "; re-based by the merge lane (R-14)"
        elif e["old"] == "(budget 1283 of 1500 ms) |":
            tot = S["safety_limits"]["brain_heartbeat"]["sit_budget_ms"]["total"]
            e["old"] = "(budget %d of 1500 ms) |" % tot
            e["new"] = "(budget %d of 1500 ms). %s |" % (tot, S["safety_limits"]["brain_heartbeat"]["deadline_basis"])
            e["source"] += "; re-based by the merge lane (R-5)"
        out.append(e)
    return out


def _adopted(S):
    """Audit-fix A4: the wording follows the revision label (APPLY.md step 1 sets it to plain "C" before running this tool)."""
    return str(S.get("revision", "")).strip() == "C"


def revc_block(S):
    W = S["safety_limits"]["wheels"]
    SM = W["slope_mode"]
    ST = S["stability"]
    EM = ST["edge_stop_margin_mm"]
    MR = S["mass_rollup_g"]
    KO = S["safety_limits"]["neck_head_keepout"]["envelope_deg"]
    kn = S["safety_limits"]["knock"]
    CL_ = S["safety_limits"]["cliff"]
    pr = S["price"]
    return "\n".join([
        ("## Revision C (%s)" % S["date"]) if _adopted(S) else ("## Revision C (candidate, %s)" % S["date"]),
        "",
        ("Revision C was built from three design lanes (mechanical P1 to P10, motion safety D-1 to D-8, and the spec text sweep), "
         "checked by an independent audit (`design/rev-c/AUDIT.md`), and adopted by the steps in `design/rev-c/APPLY.md`. ") if _adopted(S) else
        ("Revision C is a candidate built from three design lanes (mechanical P1 to P10, motion safety D-1 to D-8, and the spec text sweep) "
         "and is not yet adopted: the official files stay at revision B until the steps in `design/rev-c/APPLY.md` are run. ") +
        "`design/rev-c/CHANGES.md` lists every change (C-1 and up) with its evidence and cost; `FOUNDER_DECISIONS.md` lists what it asks of the founder.",
        "",
        "- **Mass:** %d g design (%d g roll-up plus 6%%), hard cap 2750 g. Side tip on the worst roller row of the tail wheel: %s degrees standing, %s sitting, %s tall (rule 20)."
        % (MR["design_mass"], MR["rollup"], g(ST["side_tip_standing_deg"]), g(ST["side_tip_sitting_deg"]), g(ST["side_tip_tall_deg"])),
        "- **Keel (P1, hard-limit change awaiting the lead):** front screws move inboard to (+40, +/-8) so all four can be driven from below; rear pair unchanged.",
        "- **Head (P2, P3):** head pitch keeps its full -30 to +35 degree range with a 36 mm speaker (was 40 mm) and the pitch axis 3 mm aft; microphone board 56 mm (was 65). "
        "Neck envelope N1 floor %s, N1 + N2 at most %s; tuck N1 %s." % (g(KO["N1"][0]), g(KO["N1_plus_N2_max"]), g(S["expressive_poses_deg"]["tuck"]["N1"])),
        "- **Cliff sensors (D-1):** six, a side pair on outriggers at (80, +/-96, 12) mm; the robot is %d mm wide over them (drawn in the 3D model). Cliff beam assumed a 25 degree cone." % S["envelope_mm"]["width"],
        "- **Pose changes at an edge (audit A1):** every hip move holds the drive wheels' angle in the world, so sitting, standing and rising to tall no longer roll the robot along the desk; "
        "after an edge stop, the back-off and the sit, the closest wheel stays %s mm from the edge ahead (rule 15) and %s mm from an edge behind (rule 10)."
        % (g(S["stability"].get("pose_change_edge_mm", {}).get("forward_stop_then_poses_worst", float("nan"))), g(S["stability"].get("pose_change_edge_mm", {}).get("retrace_stop_then_poses_worst", float("nan"))))
        + _leftover_sentence(S),
        "- **Speeds (D-2 to D-7):** forward %s m/s (was 0.20), %s m/s with the floor confirmed (was 0.25); arcs at most %s deg/s; turn on the spot %s deg/s (was 65); "
        "reverse %s m/s only back along the path just driven, at most %d mm; wheels move only standing; slope mode from the first reading of %s degrees (%s m/s, %s deg/s, brake %s m/s2)."
        % (g(W["speed_m_s"]), g(W["speed_floor_confirmed_m_s"]), g(W["arc_rule"]["yaw_rate_deg_s"]), g(W["yaw_rate_deg_s"]), g(W["reverse_m_s"]),
           W["reverse_rule"]["allowance_max_mm"], g(SM["threshold_deg"]), g(SM["speed_m_s"]), g(SM["turn_on_the_spot_yaw_deg_s"]), g(SM["brake_m_s2"])),
        "- **Desk edge (simulated, cone and 60 ms" + (", square edge, tyre friction 0.3 or more" if CL_.get("desk_assumptions") else "") + "):** forward %s mm (rule 15), single fault %s (rule 10), reversing by retracing %s (rule 10), turning on the spot %s (rule 10), arcs %s (rule 15)."
        % (g(EM["cliff_only_worst"]), g(EM["depth_fault_worst"]), g(EM["reversing_worst"]), g(EM["turn_on_the_spot_worst"]), g(EM["arc_worst"])),
        "- **Knock (D-8):** slow approach from %s mm above the surface with N1 capped at %s N-m; simulated at most %s N held and %s N impact."
        % (g(kn["final_approach_mm"]), g(kn["n1_cap_Nm"]), g(S["contact_forces_N"][0]["simulated_N"]["held_N"]), g(S["contact_forces_N"][0]["simulated_N"]["impact_N"]))
        + (" Off until the week-7 bench gate (audit A11): the measured bill tip must give at most %s N impact and %s N held." % (g(kn["impact_force_max_N"]), g(kn["held_force_max_N"])) if kn.get("bench_gate") else ""),
        "- **Cost:** prototype BOM USD %s (was 1,360.84), first-unit budget USD %s (was 1,565)." % ("{:,.2f}".format(pr["prototype_bom_usd"]), "{:,}".format(pr["prototype_first_unit_budget_usd"])),
        "",
    ])


def line(md, prefix):
    """The one whole line of md that starts with prefix (refuses if not exactly one)."""
    hits = [l for l in md.split("\n") if l.startswith(prefix)]
    if len(hits) != 1:
        raise SystemExit("line starting %r: %d matches" % (prefix[:80], len(hits)))
    return hits[0]


def _leftover_sentence(S):
    """Closeout R4: the tail-contact leftover of a pose change from TALL at an edge, level and on a slope toward the edge."""
    c = S["stability"].get("pose_change_edge_mm", {}).get("closest_with_hold_mm")
    if not c:
        return ""
    lv = c["level"]["tall->sit at 45 deg/s"]
    sk = [k for k in c if k.startswith("slope_")]
    if not sk:
        return ""
    k = max(sk, key=lambda k: float(k.split("_")[1].replace("deg", "")))
    sl = c[k]
    return (" Leftover: from TALL the tail contact still moves with the body; during the reflex sit a robot parked with a wheel 15 mm from an edge behind "
            "comes within %s mm of it on a level desk and within %s mm on a desk sloping %s degrees toward the edge (still on the desk; reverse rule 10 mm)."
            % (g(lv), g(sl["tall->sit at 45 deg/s"]), k.split("_")[1].replace("deg", "")))


def merge_md_edits(S, md):
    """(old, new, count, tag) for prose that paraphrases a value revision C changed. 'new' is built from the spec."""
    W = S["safety_limits"]["wheels"]
    SM = W["slope_mode"]
    ST = S["stability"]
    EM = ST["edge_stop_margin_mm"]
    TS = ST["tail_swing_simulated_mm"]
    SD = ST["stop_distance_mm"]
    KE = ST["kinetic_energy_J"]
    CL = S["safety_limits"]["cliff"]
    kn = S["safety_limits"]["knock"]
    CF = S["contact_forces_N"][0]["simulated_N"]
    SL_ = S["safety_limits"]["slope"]
    LEAD = ST["sensor_lead_mm"]
    env = S["envelope_mm"]
    fwd, conf, rev = W["speed_m_s"], W["speed_floor_confirmed_m_s"], W["reverse_m_s"]
    yaw, arc = W["yaw_rate_deg_s"], W["arc_rule"]["yaw_rate_deg_s"]
    allow = W["reverse_rule"]["allowance_max_mm"]
    E = []
    # header
    old = line(md, "Version 1.2, revision B, ")
    E.append((old, old.replace("Version 1.2, revision B, %s (revision A was 1.1, 2026-12-01)." % S["date"],
                               "Version 1.3, revision C%s, %s (revision B was 1.2, 2026-12-03; revision A was 1.1, 2026-12-01)." % ("" if _adopted(S) else " candidate", S["date"])), 1, "header"))
    # 1. at a glance: width (audit-fix A5: 204 mm is the drawn outrigger width, not an estimate)
    old = line(md, "| Size, sitting (reference pose) |")
    E.append((old, old.replace("176 mm wide,", "176 mm wide (%d mm over the side cliff-sensor outriggers)," % env["width"]), 1, "D-1 width"))
    # audit-fix A5: the at-a-glance parts row, the parts table and its budget sentence, from spec.json
    pr = S["price"]
    old = line(md, "| Prototype parts |")
    E.append((old, "| Prototype parts | USD %s with spares and set-up tools; budget USD %s for the first robot (most prices unverified) |"
              % ("{:,.2f}".format(pr["prototype_bom_usd"]), "{:,}".format(pr["prototype_first_unit_budget_usd"])), 1, "A5 at a glance cost"))
    i0 = md.index("| Item | Qty | Unit USD | Line USD | Verified | Basis |", md.index("## 12. Prototype bill of materials"))
    i1 = md.index("| **Prototype total** |", i0)
    i1 = md.index("\n", i1)
    rows = ["| Item | Qty | Unit USD | Line USD | Verified | Basis |", "|---|---|---|---|---|---|"]
    fmt = lambda v: ("%d" % v) if float(v).is_integer() else ("%.2f" % v)
    for grp in S["bom_prototype_groups_usd"]:
        rows.append("| **%s** |  |  | **%s** |  |  |" % (grp, "{:,}".format(S["bom_prototype_groups_usd"][grp]) if not float(S["bom_prototype_groups_usd"][grp]).is_integer() else "%d" % S["bom_prototype_groups_usd"][grp]))
        for b in [b for b in S["bom_prototype"] if b["group"] == grp]:
            rows.append("| %s | %d | %s | %s | %s | %s |" % (b["item"], b["qty"], ("%g" % b["unit_usd"]), fmt(b["line_usd"]), "yes" if b["verified"] else "no", b["basis"]))
    rows.append("| **Prototype total** |  |  | **%s** |  |  |" % "{:,.2f}".format(pr["prototype_bom_usd"]))
    E.append((md[i0:i1], "\n".join(rows), 1, "A5 parts table from spec.json"))
    old = "budget **about USD 1,565** for the first robot"
    E.append((old, "budget **about USD %s** for the first robot" % "{:,}".format(pr["prototype_first_unit_budget_usd"]), 1, "A5 first-unit budget"))
    # audit-fix A5: two sentences that still quoted revision B's 0.20 m/s
    old = "(at most 35 dB(A) at 1 m gliding at 0.20 m/s)"
    E.append((old, "(at most 35 dB(A) at 1 m gliding at %s m/s)" % g(fwd), 1, "A5 noise test speed"))
    old = "Losing floor confirmation above 0.20 m/s is not a stop: the speed comes down to 0.20 m/s at the brake rate and the motion carries on."
    E.append((old, "Losing floor confirmation above %s m/s is not a stop: the speed comes down to %s m/s at the brake rate and the motion carries on." % (g(fwd), g(fwd)), 1, "A5 floor confirmation"))
    # 6.6 wheel speed
    old = line(md, "- Speed for the 0.25 m/s top speed:")
    E.append((old, "- Speed for the %s m/s top speed (floor confirmed; %s m/s otherwise): %s rpm" % (g(conf), g(fwd), g(S["torque_checks"]["wheels"]["speed_needed_rpm_at_top_speed"])), 1, "D-2 rpm"))
    old = "at most 35 dBA at 1 m at 0.2 m/s;"
    E.append((old, "at most 35 dBA at 1 m at %s m/s;" % g(fwd), 1, "D-2 noise gate"))
    # 6.7 stability
    old = "Sitting, the belly is 6 mm off the surface and the pads carry 76% of the weight"
    E.append((old, old.replace("76%", "%d%%" % round(100 * ST["pad_load_share_sitting"])), 1, "derived pad share"))
    old = line(md, "- Braking: raised slowly,")
    worst_slope = min(ST["brake_margin_by_slope"].values())
    E.append((old, "- Braking: raised slowly, the robot would pitch at %s m/s2 (closed form), a margin of %s times over the 2.0 m/s2 brake. Applied as a step, as every emergency stop is, "
                   "the compliant hips and neck overshoot and the tail wheel lifts at %s m/s2 in the worst simulated level case (standing; the tall pose no longer travels): the stated margin is "
                   "**%s times** (rule: at least %s). Facing down a slope the step lifts the tail sooner (1.93 at 7 degrees with the 2.0 brake), so in slope mode (from %s degrees) the brake is "
                   "%s m/s2: worst margin %.2f at 7 degrees. Planned stops ramp the brake rate over %s s; emergency stops use the step"
                   % (g(ST["pitch_over_limit_m_s2"]), g(ST["brake_margin_quasi_static"]), g(ST["pitch_over_step_m_s2"]), g(ST["brake_margin"]), g(ST["brake_margin_min_rule"]),
                      g(SM["threshold_deg"]), g(SM["brake_m_s2"]), worst_slope, g(W["planned_stop_ramp_s"])), 1, "D-7 brake"))
    old = line(md, "- Slopes (factor of 2 at floor friction 0.5")
    ff = SL_["first_failure_by_friction_deg"]
    E.append((old, "- Slopes (simulated held slopes, standing, the only travelling pose; first failure at floor friction 0.5 / 0.4 / 0.3: %s / %s / %s degrees, so %.1f / %.1f / %.1f times the rule): "
                   "the first failure is not a tip but a slide. The spine stops and sits above **%d degrees** held for 0.5 s; from %s degrees the wheels run in slope mode (%s m/s, turn on the spot %s deg/s, brake %s m/s2); the day-one rating stays 5 degrees"
                   % (g(ff["0.5"]), g(ff["0.4"]), g(ff["0.3"]), ff["0.5"] / SL_["stop_and_sit_deg"], ff["0.4"] / SL_["stop_and_sit_deg"], ff["0.3"] / SL_["stop_and_sit_deg"],
                      SL_["stop_and_sit_deg"], g(SM["threshold_deg"]), g(SM["speed_m_s"]), g(SM["turn_on_the_spot_yaw_deg_s"]), g(SM["brake_m_s2"])), 1, "D-3 slopes"))
    old = line(md, "- Kinetic energy:")
    E.append((old, "- Kinetic energy: %s J at %s m/s, %s J at the %s m/s top speed (revision B's 0.20 and 0.25 m/s: %s and %s J; revision A's 0.35 m/s: %s J). A fall from a 0.75 m desk would be %s J, which is why the edge programme in week 7 exists"
                   % (g(KE["%.2f" % fwd]), g(fwd), g(KE["%.2f" % conf]), g(conf), g(KE["0.20"]), g(KE["0.25"]), g(KE["0.35"]), g(ST["fall_energy_from_0.75m_desk_J"])), 1, "derived energy"))
    old = line(md, "- Stopping distance with the worst-case")
    E.append((old, "- Stopping distance with the worst-case %d ms from edge to brake: %s mm from %s m/s; %s mm from %s m/s; %s mm from %s m/s in slope mode at %s m/s2; %s mm from %s m/s in reverse (revision B's 0.20 and 0.25 m/s: %s and %s mm; revision A's 0.35 m/s: %s mm)"
                   % (CL["worst_case_edge_to_brake_ms"], g(SD["forward_0.15"]), g(fwd), g(SD["forward_0.18"]), g(conf), g(SD["slope_mode_0.12_at_1.8"]), g(SM["speed_m_s"]), g(SM["brake_m_s2"]),
                      g(SD["reverse_0.05"]), g(rev), g(SD["forward_0.20"]), g(SD["forward_0.25"]), g(SD["forward_0.35"])), 1, "D-2 stops"))
    old = line(md, "- Bow cliff sensors look 40 mm ahead")
    side = [q for q in S["sensors"] if q["name"] == "cliff_side_left"][0]["position_mm"]
    E.append((old, "- Bow cliff sensors look 40 mm ahead of the wheel contact and 12 mm outboard of it. The side pair on outriggers at (%s, +/-%s, %s) mm looks %s mm outboard of the wheel centre, its floor spot %s mm ahead of the wheel contact standing, "
                   "and covers edges met nearly parallel or at 50 to 90 degrees, where the bow pair is too close to the tyre. Edge to brake takes at most %d ms (%s). "
                   "The cliff beam is assumed to be a %s degree cone that keeps reading the desk while any part of its spot is on it (VL6180X class, not measured; bench gate in week 7). "
                   "Simulated worst case over design and hard-cap mass, tyre friction 0.3 to 0.8, sampling phase, 45 and 60 ms edge to brake%s, a thin ray and the cone, closest approach of any wheel at any time: "
                   "**%s mm at %s m/s** on the cliff sensors alone (rule at least 15); **%s mm at %s m/s** with the depth sensor confirming 300 mm of floor (rule 15), and %s mm if the depth sensor wrongly confirms floor (single-fault rule 10); "
                   "**%s mm reversing** by the retrace rule (rule 10); **%s mm in arcs** (rule 15). With the cone, revision B's 0.20 m/s left 9.4 mm, so the caps are %s and %s m/s"
                   % (g(side[0]), g(side[1]), g(side[2]), g(LEAD["side_outboard_of_wheel_centre"]), g(LEAD["side_ahead_of_wheel_contact_standing"]), CL["worst_case_edge_to_brake_ms"],
                      ("10 ms sampling, two confirming readings, up to %s ms of loop jitter (realtime_controller.loop_timing), 5 ms latency, 20 ms reaction" % g(S["realtime_controller"]["loop_timing"]["max_single_gap_ms"])
                       if "max_single_gap_ms" in S.get("realtime_controller", {}).get("loop_timing", {}) else "10 ms sampling, 5 ms latency, two confirming readings, 20 ms reaction"),
                      g(CL["beam"]["field_of_view_deg"]), (" (60 ms covers the %d ms worst case)" % CL["worst_case_edge_to_brake_ms"] if CL["worst_case_edge_to_brake_ms"] != 45 else ""), g(EM["cliff_only_worst"]), g(fwd), g(EM["depth_rule_worst"]), g(conf), g(EM["depth_fault_worst"]),
                      g(EM["reversing_worst"]), g(EM["arc_worst"]), g(fwd), g(conf)), 1, "D-1, D-2 edge paragraph"))
    old = line(md, "- Stern cliff sensors sit ")
    i = old.index("Simulated turns on the spot beside a desk edge")
    E.append((old, old[:i] + "Simulated turns on the spot beside a desk edge (cone, 60 ms) leave at least %s mm at %s deg/s, and %s mm at %s deg/s on a 7 degree slope in slope mode; "
                              "65 deg/s slid the tail past the edge on a slippery 7 degree slope, so the cap is %s deg/s (%s in slope mode)"
                   % (g(TS["worst_at_yaw_cap"]), g(yaw), g(TS["worst_on_slopes"]), g(TS["slope_mode_yaw_deg_s"]), g(yaw), g(SM["turn_on_the_spot_yaw_deg_s"])), 1, "D-5 spin"))
    # 6.8 knock paragraph
    old = "The knock has two limits, held force (at most 8 N, simulated 6.4) and impact (at most 12 N, simulated 6.5; 8.4 with a 3x stiffer tip or light damping), met by a slow final 10 mm at N1 10 deg/s and a 4 mm Shore 30A silicone cap on the bill tip; revision A's tap at the full N1 speed simulated at 32 N, which a torque cap cannot prevent."
    E.append((old, "The knock has two limits, held force (at most 8 N) and impact (at most 12 N), met by a slow approach from %s mm above the estimated surface with N1 capped at %s N-m for the whole descent, a press of at most 3 degrees past the measured contact, "
                   "and a 4 mm Shore 30A silicone cap on the bill tip: simulated at most %s N held and %s N impact over surfaces %s mm off the estimate, including a 3x stiffer tip. Revision B's fast move to 10 mm above the estimate met a surface 10 mm high at 36.7 N; revision A's tap at the full N1 speed simulated at 32 N, which a torque cap cannot prevent."
                   % (g(kn["final_approach_mm"]), g(kn["n1_cap_Nm"]), g(CF["held_N"]), g(CF["impact_N"]), g(kn["surface_tolerance_mm"])), 1, "D-8 knock"))
    # 6.9 keel bolt pattern
    old = line(md, "- Bolt pattern: 80 x 50 mm,")
    pos = S["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"]
    E.append((old, "- Bolt pattern (revision C, P1; a hard-limit change awaiting the lead's approval): front pair at (x, y) = %s, rear pair at %s; %d mm long, %d mm apart at the front (between the Glide hip servos), %d at the rear; "
                   "all four driven from below with a plain driver once the battery is out (Wade needs the clearance holes in keel_interface.mechanical.wade_side_access). Screws: M4 x 10 captive, 2.0 N-m"
                   % (", ".join("(%s, %s)" % (g(p[0]), g(p[1])) for p in pos[:2]), ", ".join("(%s, %s)" % (g(p[0]), g(p[1])) for p in pos[2:]),
                      S["keel_interface"]["mechanical"]["bolt_pattern_mm"]["x"], S["keel_interface"]["mechanical"]["bolt_pattern_mm"]["y"],
                      S["keel_interface"]["mechanical"]["bolt_pattern_mm"]["y_rear"]), 1, "P1 keel"))
    # 8.1 Glide, knock pose, day one table
    old = "0.20 m/s by default; 0.25 m/s while the spine's own depth sensor confirms 300 mm of flat floor ahead of the wheels in its last two frames; reverse 0.05 m/s."
    E.append((old, "%s m/s by default; %s m/s while the spine's own depth sensor confirms 300 mm of flat floor ahead of the wheels in its last two frames; arcs at most %s deg/s with the outer wheel at the cap; "
                   "turning on the spot at most %s deg/s; reverse %s m/s only back along the path just driven (at most %d mm); wheels move only when standing; slope mode from %s degrees."
                   % (g(fwd), g(conf), g(arc), g(yaw), g(rev), allow, g(SM["threshold_deg"])), 1, "D-2..D-7 Glide"))
    old = "N1 leans forward until the bill tip is 10 mm above the surface, then finds it at 10 deg/s"
    E.append((old, "N1 leans forward until the bill tip is %s mm above the estimated surface, then descends at 10 deg/s with N1 capped at %s N-m and presses at most 3 degrees past the measured contact" % (g(kn["final_approach_mm"]), g(kn["n1_cap_Nm"])), 1, "D-8 knock pose"))
    old = line(md, "| Glide at 0.20 m/s, and 0.25 m/s where the depth sensor confirms")
    E.append((old, "| %s |%s" % (S["mobility"]["day_one"][1], old.split("|", 2)[2]), 1, "R-3 day one"))
    old = "(final 10 mm at 10 deg/s on N1, silicone-capped tip)"
    if old in md or "final 25 mm" not in [b for b in S["body_tools"] if b["name"] == "knock"][0]["limits"]:
        E.append((old, "(final %s mm at 10 deg/s on N1 capped at %s N-m, silicone-capped tip)" % (g(kn["final_approach_mm"]), g(kn["n1_cap_Nm"])), 1, "D-8 knock tool"))
    else:   # final merge: the brain-side patch (Q16) rewrote body_tools[knock].limits; the generator writes it as it is
        log.append("merge edit [D-8 knock tool]: skipped, body_tools[knock].limits is the brain-side text (Q16)")
    # 10.3 safety layer: new rows after the wheel speed row
    old = line(md, "| Wheel speed, acceleration, yaw |")
    rows = [old,
            "| Arcs | %s | Clamp |" % W["arc_rule"]["rule"],
            "| Reverse | %s | Refuse (REVERSE_NOT_RETRACE) |" % W["reverse_rule"]["rule"],
            "| Travel poses | %s | Refuse (ERR_POSTURE) |" % W["travel_poses"]["rule"],
            "| Slope mode | %s %s | Clamp |" % (SM["rule"], SM.get("entry_rule", "")),
            "| Pose changes (audit A1) | %s | Hold the wheels |" % S["safety_limits"]["posture"]["wheel_hold"]["rule"]]
    E.append((old, "\n".join(rows), 1, "D-3, D-4, D-6, D-7 safety rows"))
    # 15. risk 6 fall energy
    old = "| 6 | A fall from a desk: 18.4 J from 0.75 m |"
    E.append((old, "| 6 | %s |" % S["risks"][5]["risk"], 1, "derived fall energy"))
    # closeout R3: the chest-speaker fallback paraphrases audio.fallback (lower-case "if"), so the string sync misses it
    old = line(md, "- Fallback: if the week-3 head-balance gate")
    fb = S["audio"]["fallback"]
    E.append((old, "- Fallback: " + fb[0].lower() + fb[1:], 1, "R3 chest speaker fallback"))
    # closeout R1: the safety table states the audit-fix rules for a parked robot (A10), the desk rating (A9) and the knock gate (A11)
    old = line(md, "| Cliff | Any of the six sensors")
    E.append((old, old + "\n| Cliff while parked (audit A10) | %s | Hold the wheels; refuse wheel commands toward the tripped row |" % CL["stationary_trip"]
                   + "\n| Desk rating (audit A9) | %s | Stated in the user guide; outside the rating until the week-7 edge bench |" % CL["desk_assumptions"], 1, "R1 parked trip, desk rating"))
    old = line(md, "| Knock | Held force at most 8 N")
    E.append((old, old[:-1].rstrip() + " Disabled until the bench gate is met (audit A11): %s |" % kn["bench_gate"], 1, "R1 knock bench gate"))
    # closeout R3 (tools/stale_figures.py): the stranded-robot sentence quoted revision B's 55 mm
    old = "the hull bottoms out with the centre of mass about 55 mm inboard: the robot is stranded, not dropped"
    E.append((old, "the hull bottoms out with the centre of mass about %d mm inboard: the robot is stranded, not dropped" % round(ST["com_inboard_of_wheel_line_mm"]), 1, "R3 centre of mass inboard"))
    return E


def _human(k):
    return k.replace("_", " ").replace(" s", " (s)") if k.endswith("_s") else k.replace("_", " ")


def _dict_bullets(d, indent=""):
    out = []
    for k, v in d.items():
        if isinstance(v, dict):
            out.append("%s- **%s:**" % (indent, _human(k)))
            out += _dict_bullets(v, indent + "  ")
        elif isinstance(v, list):
            out.append("%s- **%s:** %s" % (indent, _human(k), "; ".join(str(x) for x in v)))
        else:
            out.append("%s- **%s:** %s" % (indent, _human(k), v))
    return out


def mind_md_edits(S, md):
    """Final-merge lane: the brain-side MASTER_SPEC edits (proposals-mind/ctrl_, poses_ and sec_master_spec_edits.md),
    folded into the tool. Edits the generator or the string sync already make (because the brain-side patch changed the
    spec string MASTER_SPEC quotes) are not repeated: each is checked and logged. Every figure is read from the spec."""
    if "loop_timing" not in S.get("realtime_controller", {}):
        log.append("brain-side edits: spec has no brain-side part; none applied")
        return md
    SL = S["safety_limits"]
    HB, SB, LT = SL["brain_heartbeat"], SL["brain_heartbeat"]["sit_budget_ms"], S["realtime_controller"]["loop_timing"]
    PO, CL, W, KN = SL["posture"], SL["cliff"], SL["wheels"], SL["knock"]
    KO = SL["neck_head_keepout"]["envelope_deg"]
    KP = S["expressive_poses_deg"]["knock"]
    CF = [c for c in S["contact_forces_N"] if c["where"] == "Bill tip during a knock"][0]
    sim = CF["simulated_N"]
    PG = S["realtime_controller"]["power_up_grace"]
    SP = W["speed_plausibility"]
    SW = SB["simulated_worst_ms"]

    def present(text, tag):
        if text in md or text.replace(" | ", " / ") in md:   # the generator writes argument choices with " / "
            log.append("brain-side edit [%s]: already made by the generator or string sync" % tag)
            return True
        return False

    # ---- control lane (ctrl_master_spec_edits.md)
    # edit 1 (heartbeat row): made by text_lane_edits from deadline_basis; checked here
    if not present("(budget %d of %d ms). %s" % (SB["total"], SB["deadline"], HB["deadline_basis"]), "ctrl 1 heartbeat row"):
        raise SystemExit("brain-side edit [ctrl 1]: the heartbeat row does not carry the brain-side deadline basis")
    # edit 2: the brain-lost budget paragraph after the limit table
    fw = line(md, "| Firmware update |")
    para = ("**Brain-lost budget.** Brake from the highest wheel speed allowed (%s m/s) at the lowest brake rate (%s m/s2, slope mode), %d ms; "
            "hips from tall to sit at %s deg/s, %d ms; motors off %d ms after the hips are measured at sit; six ticks of the %s ms design-limit loop, %d ms; "
            "total %d ms; with detection (%d ms) %d ms of the %d ms deadline. In simulation the worst case revision C allows (tall, not moving, 7 ms loop) took %d ms "
            "from the last heartbeat. The budget holds only while the spine refuses wheels in TALL and enforces the arc rule: in simulation a spine that let the outer "
            "wheel reach 0.24 m/s in TALL took %d ms. A slow or jammed hip servo can miss the deadline; the spine then raises SERVO_STALL, and motor enable goes low at "
            "the latest about %.1f s after the planned arrival for a jammed hip, or %d s for a slow one. Simulation only; nothing has run on hardware."
            % (g(W["speed_floor_confirmed_m_s"]), g(W["slope_mode"]["brake_m_s2"]), SB["brake_from_highest_wheel_speed"], g(HB["reflex_sit_rate_deg_s"]),
               SB["hips_tall_to_sit_at_45_deg_s"], SB["motor_enable_off_after_sit"], g(LT["design_limit_period_ms"]), SB["tick_allowance"], SB["total"],
               HB["lost_ms"], HB["lost_ms"] + SB["total"], SB["deadline"], SW["worst_allowed_by_revision_c"], SW["not_allowed_tall_arc_0.18_50dps_7ms_brake_1.8"],
               (PO["sit_arrive_margin_ms"] + PO["sit_no_progress_ms"]) / 1000.0, PO["sit_give_up_ms"] // 1000))
    md = must(md, fw + "\n", fw + "\n\n" + para + "\n", 1, "brain-side edit [ctrl 2 brain-lost budget]")
    # edits 3 and 4 (stop button, firmware update): the rows quote safety_limits.stop_button and firmware_update
    for tag, p in (("ctrl 3 stop button", "stop_button"), ("ctrl 4 firmware update", "firmware_update")):
        if not present(SL[p], tag):
            raise SystemExit("brain-side edit [%s]: row does not quote the spec" % tag)
    # edit 5: cliff row (action from the spec; limit column gets the stale-reading rule and the 10 ms time base)
    present(CL["action"], "ctrl 5 cliff action")
    old = "%d ms worst case from edge to brake |" % CL["worst_case_edge_to_brake_ms"]   # final-fix lane: the figure is read from the spec (was typed as 45)
    md = must(md, old, "%d ms worst case from edge to brake. A sensor whose reading counter has not advanced over %d scheduled readings (%d ms at the %d ms sampling) "
                       "counts as giving no reading; cliff sensors are read on a %d ms time base (realtime_controller.loop_timing.cliff_sampling_rule) |"
              % (CL["worst_case_edge_to_brake_ms"], CL["stale_reading"]["stale_after_readings"], CL["stale_reading"]["stale_after_ms"], CL["sensor_sample_period_ms"], CL["sensor_sample_period_ms"]),
              1, "brain-side edit [ctrl 5 cliff limit]")
    # edit 6: four new rows after the cliff rows
    cl = line(md, "| Cliff while parked (audit A10) |")
    brk_long = round(1000.0 * W["speed_floor_confirmed_m_s"] / W["slope_mode"]["brake_m_s2"])
    rows = [cl,
            "| Wheel speed check | Either wheel's measured speed more than %d mm/s from the command for %d ms (longer than the longest brake, %d ms) | Fault WHEEL_BUS; "
            "the travel cap counts the larger of measured and commanded travel. Figures confirmed on the hub-motor bench |" % (SP["mismatch_mm_s"], SP["persist_ms"], brk_long),
            "| Loop timing | Nominal %s ms; design limit %s ms. %s | Fault INTERNAL: stop and sit |" % (g(LT["nominal_period_ms"]), g(LT["design_limit_period_ms"]), LT["late_rule"]),
            "| Power-up grace | %s | Fault SERVO_BUS or WHEEL_BUS |" % PG["rule"],
            "| Spine transmit queue | No room in the USB buffer for %d ms | Link lost: the same as a lost heartbeat (%s) |" % (HB["transmit_blocked_ms"], HB["transmit_rule"])]
    md = must(md, cl, "\n".join(rows), 1, "brain-side edit [ctrl 6 new rows]")
    # edit 7: joint speed row (sit-done rule, hips wait for the wheels)
    js = line(md, "| Joint speed (deg/s) |")
    md = must(md, js, js[:-len("| Clamp |")].rstrip() + ". %s %s | Clamp |" % (PO["sit_done_rule"], PO["hips_wait_for_wheels"]), 1, "brain-side edit [ctrl 7 sit done]")
    # edit 8 (with poses E-8): knock row
    kr = line(md, "| Knock | Held force at most 8 N")
    old = "moves at %s deg/s or less (tip %s m/s)" % (g(KN["final_approach_n1_deg_s"]), g(KN["tip_speed_max_m_s"]))
    new = ("moves at %s deg/s or less (tip at most %s m/s towards the surface; %s degrees of N1 from the knock pose)"
           % (g(KN["final_approach_n1_deg_s"]), g(KN["tip_speed_max_m_s"]), g(KN["approach_n1_deg"])))
    kr2 = kr.replace(old, new).replace("of the knock pose's reach Disabled until", "of the knock pose's reach. Disabled until")
    if kr2.count(new) != 1:
        raise SystemExit("brain-side edit [poses E-8]: knock row text not found")
    FF = KN["firmware_figures"]
    kr2 = kr2[:-1].rstrip() + (" Spine figures: the %s mm approach is %s deg of N1 (safety_limits.knock.approach_n1_deg); N1 is capped at %s N-m (%s %% of stall) for the "
                               "whole descent; %s. %s |" % (g(KN["final_approach_mm"]), g(KN["approach_n1_deg"]), g(KN["n1_cap_Nm"]), g(round(100 * FF["n1_torque_cap_fraction"], 1)),
                                                             FF["contact_rule"], FF["reach_rule"]))
    md = must(md, kr, kr2, 1, "brain-side edit [ctrl 8, poses E-8 knock row]")
    # edits 9, 10: processor paragraph (second checksum, loop timing)
    old = "Link to the brain: USB serial, framed and checksummed, 20 Hz heartbeat, plus one hardware brain-alive line."
    LC = S["realtime_controller"]["limits_checksum"]
    md = must(md, old, old + " The spine's limit table is checked at every connection: %s %s The spine's loop runs every %s ms. %s %s"
              % (LC["rule"], LC["on_mismatch"], g(LT["nominal_period_ms"]), LT["why"], LT["cliff_sampling_rule"]), 1, "brain-side edit [ctrl 9, 10 processors]")
    # edit 11: block diagram
    old = "spine --MOTOR_ENABLE, in series with the stop button--> undercarriage rail switch"
    md = must(md, old, old + "\nstop button second pole (normally closed) --sense--> spine GPIO (pull-up; high = pressed or broken wire)", 1, "brain-side edit [ctrl 11 block diagram]")
    log.append("brain-side edit [ctrl 12 BOM]: none until the switch is quoted (CTRL.md Q8); [ctrl 13] open decisions come from the spec; [ctrl 14] withdrawn")
    # ---- poses lane (poses_master_spec_edits.md)
    old = "head pitch keeps its full -30 to +35 degree range with a 36 mm speaker (was 40 mm) and the pitch axis 3 mm aft;"
    hc = SL["neck_head_keepout"]["head_clearance"]
    new = ("the head pitch joint keeps its -30 to +35 degree travel with a 36 mm speaker (was 40 mm) and the pitch axis 3 mm aft, but commanded head pitch stays "
           "between %s and +%s degrees (safety_limits.neck_head_keepout.head_clearance);" % (g(KO["H2"][0]), g(KO["H2_max_base"])))
    md = must(md, old, new, 1, "brain-side edit [poses E-1]")
    hb = line(md, "- **Head (P2, P3):**")
    md = must(md, hb, hb + "\n- **Head pitch band and knock (brain side, Q16, Q19, Q23):** the spine accepts head pitch from %s to %s - %s |H1| - |H3|/2 degrees; look up is %s degrees; "
              "the knock holds the head at %s degrees and starts its slow, torque-capped descent %s degrees of N1 (%s mm at the bill tip) above the surface. Every spine posture path, "
              "expression, gesture and skill clip was checked on the revision C 3D model, moves between frames included."
              % (g(KO["H2"][0]), g(KO["H2_max_base"]), g(KO["H2_per_abs_H1"]), g(S["expressive_poses_deg"]["look_up"]["H2"]), g(KP["H2"]), g(KN["approach_n1_deg"]),
                 g(KN["final_approach_mm"])), 1, "brain-side edit [poses E-2]")
    old = line(md, "- Sounds are its own:")
    rules = [r for r in S["expression_rules"] if r.startswith("Every expression, gesture, skill clip and look target")]
    md = must(md, old, old + "\n- " + rules[0], 1, "brain-side edit [poses E-3]")
    old = "simulated at most %s N held and %s N impact over surfaces %s mm off the estimate, including a 3x stiffer tip." % (g(sim["held_N"]), g(sim["impact_N"]), g(KN["surface_tolerance_mm"]))
    md = must(md, old, old[:-1] + ", with the head at %s degrees; the held force leaves only %.2f N to the %s N limit, with an unverified head mass, so the force plate at the safety "
              "week must confirm it. A surface more than about %s mm below the knock pose's reach is a miss: the spine never drives N1 past %s degrees, so the bill does not touch it."
              % (g(KP["H2"]), CF["force_N"] - sim["held_N"], g(CF["force_N"]), g(KN["reach_band_mm"]["below"]), g(KO["N1"][1])), 1, "brain-side edit [poses E-4]")
    present("simulated at most %s N held and %s N impact." % (g(sim["held_N"]), g(sim["impact_N"])), "poses E-4b summary bullet")
    present("H2 from %s up to %s - %s |H1| - |H3|/2" % (g(KO["H2"][0]), g(KO["H2_max_base"]), g(KO["H2_per_abs_H1"])), "poses E-5 processors")
    old = line(md, "- **Dabble and knock (done sitting):**")
    i = old.index("the knock pose is N2")
    j = old.index("Confirmed on the week-2 neck rig.")
    md = must(md, old, old[:i] + ("the knock pose is N2 %s and H2 %s degrees, and N1 leans forward to %s degrees short of the pose (the bill tip %s mm above the estimated surface "
                                  "on the revision C model), then descends at %s deg/s with N1 capped at %s N-m and presses at most %s degrees past the measured contact, never "
                                  "past N1 %s degrees (expressive_poses_deg.knock, safety_limits.knock.approach_n1_deg). "
                                  % (g(KP["N2"]), g(KP["H2"]), g(KN["approach_n1_deg"]), g(KN["final_approach_mm"]), g(KN["final_approach_n1_deg_s"]), g(KN["n1_cap_Nm"]),
                                     g(KN["press_past_contact_deg"]), g(KO["N1"][1]))) + old[j:], 1, "brain-side edit [poses E-6]")
    look = [b for b in S["body_tools"] if b["name"] == "look"][0]
    present("yaw_deg: %s; pitch_deg: %s" % (look["args"]["yaw_deg"], look["args"]["pitch_deg"]), "poses E-7 look row")
    old = line(md, "- Head packaging is checked in the revision %s CAD" % ("C" if "revision C CAD" in S["audit"]["still_open"][2] else "B"))   # final-fix F9
    md = must(md, old, old + ". Revision C adds a real-gap map inside the head (Manifold.min_gap, brain-side poses lane): the CAD contact rule (over 0.5 mm3 and 0.1 mm deep) "
              "passed the pitch and roll motor cases while they overlapped 0.3 mm at +41 degrees, so the head pitch band is set by the measured gap, not by the contact rule",
              1, "brain-side edit [poses E-10]")
    # ---- security lane (sec_master_spec_edits.md)
    E = S["electronics"]
    old = "| Eyes | Two Waveshare ESP32-S3 AMOLED boards, radios off | One controller driving two bare panels |"
    md = must(md, old, "| Eyes | Two Waveshare ESP32-S3 AMOLED boards whose firmware contains no radio code (build check, assembly scan) | One controller without a radio (RP2350 class) driving two bare panels |",
              1, "brain-side edit [sec 7.1 eyes row]")
    present(E["radio"], "sec 7.1 radio sentence")
    old = line(md, "| USB-C | ")
    present(E["connectors"][3]["type"], "sec 7.4 USB-C row")
    i = md.index(old)
    j = md.index("\n\n", i)
    SA = E["service_access"]
    md = md[:j] + "\n\n**Service access.** %s. %s. %s." % (SA["external"], SA["internal"], SA["recovery"]) + md[j:]
    log.append("brain-side edit [sec 7.4 service access]: paragraph after the connector table, from electronics.service_access")
    for tag, txt in (("sec 2 audience", S["audience"]["secondary"]), ("sec 3.6 USB note", S["controls_and_ports"][5]["note"]),
                     ("sec 10.1 users", S["brain"]["unix_users"]), ("sec 10.2 go pace", [b for b in S["body_tools"] if b["name"] == "go"][0]["args"]["pace"]),
                     ("sec 10.2 see", [b for b in S["body_tools"] if b["name"] == "see"][0]["limits"]), ("sec 10.4 memory path", S["brain"]["memory"][0]),
                     ("sec 10.4 memory people", S["brain"]["memory"][2]), ("sec 10.6 owner unlock", S["brain"]["mode_notes"][3]),
                     ("sec 10.6 remote sessions", S["brain"]["mode_notes"][4]), ("sec 10.6 product mode", S["brain"]["mode_notes"][5]),
                     ("sec 10.7 no brick", S["brain"]["no_brick"][1]), ("sec 10.7 offline", S["brain"]["offline"]),
                     ("sec 11.1 demo 4", S["demonstrations"][3]["needs"]), ("sec 11.1 demo 5", S["demonstrations"][4]["script"]),
                     ("sec 13 eyes line", S["bom_production_estimate"]["lines"][5]["line"])):
        if not present(txt, tag):
            raise SystemExit("brain-side edit [%s]: the document does not quote the spec text" % tag)
    BR = S["brain"]
    RT, GM = BR["retention"], BR["policy_defaults"]["guest_memory"]
    old = line(md, "- Offline: 'remember this' queues a note for Claude;")
    md = must(md, old, old + ("\n- **Retention.** Journal %d days; a forgotten note stays restorable %d days; audit log %d days; an undelivered guest message %d days. %s. Never kept: %s. %s."
                              % (RT["journal_days"], RT["forgotten_note_undo_days"], RT["audit_days"], RT["undelivered_message_days"], RT["audit_content"], RT["never_kept"], RT["owner_may_change"]))
              + ("\n- **Guests and memory.** %s. %s. %s." % (GM["leave_message"], GM["forget_me"], GM["not_allowed"])), 1, "brain-side edit [sec 10.4 retention, guests]")
    old = line(md, "- Remote sessions are disclosed:")
    OB = BR["owner_mode_body"]
    md = must(md, old, old + "\n- %s. %s" % (OB["path"], OB["ships_after"]), 1, "brain-side edit [sec 10.6 owner-mode body]")
    PD = BR["policy_defaults"]
    sec = ["### 10.11 Permissions, privacy and security", "",
           "Written from the spec (brain.policy_defaults.house_controls, confirmation, connector_table; brain.local_page; brain.secrets_at_rest; brain.privacy_notice).", "",
           "**House controls.**"] + _dict_bullets(PD["house_controls"]) + ["", "**Confirmations.**"] + _dict_bullets(PD["confirmation"]) + \
          ["", "**Connector table.**"] + _dict_bullets(PD["connector_table"]) + ["", "**The local page.**"] + _dict_bullets(BR["local_page"]) + \
          ["", "**Secrets at rest.**"] + _dict_bullets(BR["secrets_at_rest"]) + ["", "**Privacy on the box.** \"%s\"" % BR["privacy_notice"]["box_text"]] + \
          _dict_bullets({k: v for k, v in BR["privacy_notice"].items() if k != "box_text"}) + [""]
    md = must(md, "\n## 11. Wow demonstrations", "\n" + "\n".join(sec) + "\n## 11. Wow demonstrations", 1, "brain-side edit [sec 10.11 new section]")
    old = "one pre-certified radio with its antenna untouched; no Bluetooth;"
    md = must(md, old, "one pre-certified radio with its antenna untouched, and no other radio in the product (the production eye driver has none); no Bluetooth;", 1, "brain-side edit [sec 13 compliance radio]")
    old = "payments kept off the device;"
    md = must(md, old, "payments kept off the device (paying tools locked to 'never' when a connector is added); a charge-only USB-C port; secrets on an encrypted partition keyed to "
                       "the device; a paired, authenticated local page;", 1, "brain-side edit [sec 13 compliance]")
    log.append("brain-side edit [sec 17]: open decisions 24 to 33 come from the spec")
    return md


def build(spec_path):
    S = json.load(open(spec_path, encoding="utf-8"))
    B = json.load(open(os.path.join(DESIGN, "spec.json"), encoding="utf-8"))
    gen_path, added = MM.shimmed(spec_path)
    md = MM.step2(MM.step1(gen_path), S)
    log.append("step 1-2: shimmed %s" % added)
    for e in text_lane_edits(S):
        md = must(md, e["old"], e["new"], e.get("count", 1), "text edit [%s]" % e["source"])
    fb, fc = dict(flat(B)), dict(flat(S))
    for p, v in fb.items():
        if isinstance(v, str) and len(v) >= 25 and p in fc and isinstance(fc[p], str) and fc[p] != v and md.count(v) == 1:
            if v in fc[p] and fc[p] in md:
                # Revision C (reconcile lane): the generator already wrote the new string and the old one is only a part
                # of it; replacing would write the new text twice (seen on the bow cliff-sensor notes and fender roles)
                log.append("string sync %s: skipped, the new text is already there and contains the old" % p)
                continue
            md = must(md, v, fc[p], 1, "string sync %s" % p)
    off = open(os.path.join(DESIGN, "MASTER_SPEC.md"), encoding="utf-8").read()
    a, b = off.index("## Revision B ("), off.index("**At a glance**")
    a2, b2 = md.index("## Revision B ("), md.index("**At a glance**")
    md = md[:a2] + revc_block(S) + "\n" + off[a:b] + md[b2:]
    log.append("revision B block frozen to the official text; revision C block inserted")
    for old, new, count, tag in merge_md_edits(S, md):
        md = must(md, old, new, count, "merge edit [%s]" % tag)
    md = mind_md_edits(S, md)
    left = [x for x in MM.SENTINELS if x in md]
    if left:
        raise SystemExit("sentinel figures left: %s" % left)
    return md


if __name__ == "__main__":
    md = build(sys.argv[1])
    open(sys.argv[2], "w", encoding="utf-8").write(md)
    if "--report" in sys.argv:
        open(sys.argv[sys.argv.index("--report") + 1], "w").write("\n".join(log) + "\n")
    print("wrote %s, %d bytes, %d steps logged" % (sys.argv[2], len(md), len(log)))
