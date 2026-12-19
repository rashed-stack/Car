"""Text of SIM_REPORT.md.  render() builds every sentence from results/*.json: every figure in the report (results, spec
limits, speeds, rules) is read from the results files, which carry the spec values they were compared with.  Fixed wording
explains methods and limits only.  make_report.py calls render() and checks the safety rows."""
import mujoco


def _c(claims, sub):
    """The first claim whose text contains `sub` (None if missing)."""
    for c in claims:
        if sub in c["claim"]:
            return c
    return None


def _n(x, f="%.1f"):
    if x is None:
        return "-"
    if isinstance(x, (int, float)) and x <= -998:
        return "fell"
    return f % x


def _mm(x):
    return _n(x) + ("" if (x is not None and x <= -998) else " mm")


def _ranges(xs, allang):
    """'0, 72.5-87.5 deg' style list of angles (consecutive sweep angles joined)."""
    out, run = [], [xs[0]]
    for x in xs[1:]:
        if allang.index(x) == allang.index(run[-1]) + 1:
            run.append(x)
        else:
            out.append(run); run = [x]
    out.append(run)
    return ", ".join(("%g" % r[0]) if len(r) == 1 else ("%g-%g" % (r[0], r[-1])) for r in out) + " deg"


def _g(x):
    return "{:,.0f}".format(x)


def _v(x):
    return "%.3g" % x if isinstance(x, (int, float)) else str(x)


EXPLAIN = {   # why a non-safety row disagrees (method notes only; the figures come from the row)
    "square-on stop from 0.35 m/s": "Revision A comparison row; 0.35 m/s is no longer a permitted speed.",
    "Knock, revision A method": "Revision A comparison row (the old tap at full N1 speed); the rows of the spec's knock profile are the ones that count.",
    "Drive torque per wheel for a 6 mm": "The spec figure is quasi-static at the revision B mass; the model adds the impact at speed. The model still climbs 6 mm with the 0.25 N-m motor figure.",
    "Drive torque per wheel for a 8 mm": "As above; 8 mm square is not a rated threshold.",
    "Side tip angle, sit, static": "The spec takes the tipping line through the front pads; in the model the servo-held arms keep the tyres loaded when sitting, so it tips about the wider tyre-tail line. The spec figure is the cautious one.",
    "Side tilt, stand, contact centres": "The model fails by sliding and yawing before it tips; the spec figure is a tip angle. The slope rule covers both.",
    "Side tilt, sit, contact centres": "As above: a slide before a tip.",
    "Side tilt, tall, contact centres": "As above: a slide before a tip.",
    "Single-leg rig: knee static": "The spec assumes the knee carries the whole one-leg load; on the rig the hip and ankle share it. The spec figure is the cautious one.",
    "Single-leg rig: knee peak command": "Back-EMF drag of the STS3250 at the squat speed, from an unverified no-load speed. The bench gate measures it.",
    "if the edge-to-brake time is 60 ms": "The longer-delay row: it covers the spec's worst-case edge-to-brake time (an even loop plus the loop jitter the spine's loop rule allows). The shorter-delay row is the even-loop sampling figure; the caps are re-derived if the bench measures more.",
    "beyond the 10 mm surface rule": "Sensitivity row outside the spec's 10 mm surface tolerance.",
    "Reversing 0.10 m/s": "Revision A comparison row; 0.10 m/s is no longer the reverse cap.",
}


def _num(pat, text, default=None):
    """A figure the row's own reason text states (`pat` has one group)."""
    import re
    m = re.search(pat, text or "")
    return float(m.group(1)) if m else default


def _sim(claims, sub, f="%.1f"):
    c = _c(claims, sub)
    return (_n(c["sim"], f) if isinstance(c.get("sim"), (int, float)) else str(c.get("sim"))) if c else "-"


def explain_row(c, claims, R):
    """Close-body lane (body check B4): the explanation of one information-only disagreement, built from the row itself (what was
    asked, its figures and its reason text), the spec rule that refuses or changes the move (read from the spec the results are
    stamped with) and the allowed case's row, so that every row says why its two figures differ. None when no family matches
    (the fixed EXPLAIN notes and, last, the 'No explanation written yet' line then apply)."""
    import re
    import simlib
    SP = simlib.SPEC
    W = SP["safety_limits"]["wheels"]
    rr = W.get("reverse_rule") or {}
    if rr.get("mode") != "retrace":
        return None                              # revision B: the rules below do not exist
    sm = W["slope_mode"]
    travel = "/".join(W["travel_poses"]["poses"])
    claim, why = c["claim"], c.get("reason") or ""
    sim, spec = c["sim"], c["spec"]
    short = (spec - sim) if isinstance(sim, (int, float)) and isinstance(spec, (int, float)) else None
    retr = _c(claims, "Revision C: reverse by retracing")
    retr_t = ("a retrace keeps %s mm (rule %g mm; row \"Revision C: %s\")" % (_n(retr["sim"]), retr["spec"], retr["claim"][len("Revision C: "):].split(" (")[0])
              if retr else "the retrace is checked in the Revision C rows")
    REV = ("the wheels reverse only back along the straight path the robot has just driven forward, at most %g mm "
           "(safety_limits.wheels.reverse_rule), so the floor behind it is floor it has just crossed" % rr.get("allowance_max_mm", 0))
    TALL = "the wheels move only in the %s pose (safety_limits.wheels.travel_poses: the spine refuses every wheel command in the tall pose)" % travel
    tall_why = ("raising the hips to the tall pose tilts the body, so the stern sensors' spot moves towards the tail wheel and their lead "
                "over it shrinks (section 1a)")
    info = "Information only: no move revision C allows does this, and the row is not a safety row."
    pose = "tall" if ("tall pose" in claim or "worst: tall" in why or "_tall" in why or "forward tall" in claim) else "stand"
    trig = re.search(r"trigger ([a-z_]+)", why)
    trig = trig.group(1) if trig else None
    # 60 ms row of a refused case (the older sweep does not mark its 60 ms rows)
    if "reversing at the" in claim and "if the edge-to-brake time is 60 ms" in claim and pose == "tall":
        return ("The 60 ms run of the refused case in the row before it (free reversing in the tall pose, towards floor the robot has not "
                "driven over; worst square-on, %s deg): %s mm, %s mm inside the %g mm reversing rule. A longer edge-to-brake time means more "
                "travel before the brake, so it ends closer than the 45 ms run. The 60 ms runs cover the spec's worst-case edge-to-brake time; "
                "the case itself is refused by two rules: %s, and %s. The allowed reverse, with the same timing: %s. %s"
                % (_n(_num(r"worst at ([\d.]+) deg", why), "%.2f"), _n(sim), _n(short), spec, TALL, REV, retr_t, info))
    # free reversing at the reverse cap (cliff and edge_sweep rows, both poses)
    if claim.startswith("Refused by the spec's motion rules") and "reversing at the" in claim and "Arc" not in claim and "floor friction" not in claim:
        ang = _num(r"worst(?: at|:) ([\d.]+) deg", why)
        rest = _num(r"at rest ([\d.]+) mm", why)
        lead = re.search(r"the spec states an? ([^)]*)", why)
        m = re.search(r"\((\d+) of (\d+) angles\)", why)
        src = "the spec's named cases (square-on and 30 degrees)" if c["source"] == "cliff" else "every approach angle from square-on to nearly parallel"
        return ("What was asked: reversing at the %g m/s cap, %s, straight towards an edge the robot has not driven over, over %s. The worst is "
                "square-on (%s deg): the stern sensor %s sees the drop and the closest a wheel centre comes is %s mm, %s mm inside the %g mm "
                "reversing rule%s%s. Why the figures differ: reversing, only the stern sensors look ahead of the tail wheel%s, and the wheel keeps "
                "moving for the edge-to-brake time and the braking distance%s. Revision C refuses this move: %s%s. The allowed reverse: %s. %s"
                % (W["reverse_m_s"], "standing" if pose == "stand" else "in the tall pose", src, _n(ang, "%g"), trig or "", _n(sim), _n(short), spec,
                   ("; it rolls back to %s mm at rest" % _n(rest)) if rest is not None else "",
                   ("; under the rule at %s of the %s approach angles tried" % m.groups()) if m else "",
                   (" (the spec states an %s)" % lead.group(1)) if lead else "", ("; %s" % tall_why) if pose == "tall" else "", REV,
                   (", and %s" % TALL) if pose == "tall" else "", retr_t, info))
    # reversing arcs
    if "Arc at the speed cap" in claim and "reversing" in claim:
        hd = _num(r"heading ([\d.]+) deg", why)
        yc = _num(r"([\d.]+) deg/s yaw cap", claim)
        arc = _c(claims, "Revision C: arc at")
        return ("What was asked: a reversing arc at the speed cap and the %g deg/s yaw cap, %s, from every start heading towards an edge; the "
                "worst, turning %s from a start heading of %s deg (trigger %s), comes to %s mm, %s mm inside the %g mm rule. Why: in a reversing "
                "arc the tail swings out towards the edge while only the stern sensors look ahead of it%s. Revision C refuses reversing arcs: %s, "
                "with no yaw command%s. The allowed arcs are forward only: \"%s\", %s mm (rule %g mm). %s"
                % (yc or 0, "standing" if pose == "stand" else "in the tall pose", "left" if "turning left" in why else "right", _n(hd, "%g"),
                   why.split("trigger ")[1].split(";")[0] if "trigger " in why else "-", _n(sim), _n(short), spec,
                   ("; %s" % tall_why) if pose == "tall" else "", REV, (", and %s" % TALL) if pose == "tall" else "",
                   arc["claim"][len("Revision C: "):].split(" (")[0] if arc else "-", _n(arc["sim"]) if arc else "-", arc["spec"] if arc else 0, info))
    # sensor cone, refused cases
    if "sensor cone, cases the spec's motion rules refuse" in claim:
        half = _num(r"([\d.]+) deg half-angle", claim)
        case = (why.split("worst case ")[1].split(";")[0] if "worst case " in why else "?")
        ok = _c(claims, "Edge margins with a %g deg half-angle sensor cone (" % half)
        okc = (ok.get("reason") or "").split("worst case ")[1].split(";")[0] if ok and "worst case " in (ok.get("reason") or "") else "?"
        return ("What was asked: the desk-edge cases repeated with a cliff sensor that sees a %g degree cone instead of a thin ray and reads "
                "'desk' while any part of its spot is on the desk (the worst reading). Among the cases the rules refuse, the worst is %s, which "
                "ends %s mm inside its rule. A cone reports the drop later than a ray, and this case already had the least room with a ray (the "
                "free-reversing rows above). Revision C refuses it: %s%s. The cases revision C allows, with the same cone, stay %s mm outside "
                "their rules (worst %s; the next row of the table). %s"
                % (2 * half, case.replace("_", " "), _n(-sim), REV, (", and %s" % TALL) if "tall" in case else "", _n(ok["sim"]) if ok else "-",
                   okc.replace("_", " "), info))
    # desk sloping down towards the edge, refused cases
    if "sloping down towards the edge" in claim and "cases the spec's motion rules refuse" in claim:
        case = (why.split("worst case ")[1].split(";")[0] if "worst case " in why else "?")
        at = claim.split("towards the edge at ")[1].split(",")[0]
        ok = _c(claims, "Edge margins at floor friction 0.3 on a desk sloping down towards the edge at %s" % at)
        okc = (ok.get("reason") or "").split("worst case ")[1].split(";")[0] if ok and "worst case " in (ok.get("reason") or "") else "?"
        return ("What was asked: driving towards an edge on a slippery desk (floor friction 0.3) that slopes down towards it, at %s; among the "
                "refused cases the worst is %s, %s mm inside its rule. On a down-slope the brake needs more grip than on the level, so the robot "
                "slides further after the sensor sees the drop, and reversing in the tall pose had the least room even on the level. Revision C "
                "refuses this case by two rules (%s; and %s), and from %g degrees slope mode caps the speed at %g m/s and the brake at %g m/s2 "
                "and lowers a tall robot to stand. The cases it allows, on the same slope, stay %s mm outside their rules (worst %s; the next "
                "row of the table). %s"
                % (at, case.replace("_", " "), _n(-sim), TALL, REV, sm["threshold_deg"], sm["speed_m_s"], sm["brake_m_s2"],
                   _n(ok["sim"]) if ok else "-", okc.replace("_", " "), info))
    # slippery floor, reversing
    if "Edge margin at floor friction 0.3-0.4, worst reversing" in claim:
        fwd = _c(claims, "Edge margin at floor friction 0.3-0.4, worst forward")
        return ("What was asked: reversing at the %g m/s cap towards an edge the robot has not driven over, on slippery floors (friction 0.3 "
                "and 0.4), standing and tall; the worst is tall, square-on: %s mm, %s mm inside the %g mm rule. Friction hardly matters on the "
                "level (section 1d); the shortfall is the one of the free-reversing rows above: the stern sensors' short lead, shorter still in "
                "the tall pose. Revision C refuses this move: %s, and %s. On the same floors, forward at the cliff-only cap keeps %s mm (rule "
                "%g mm), and %s. %s"
                % (W["reverse_m_s"], _n(sim), _n(short), spec, REV, TALL, _n(fwd["sim"]) if fwd else "-", fwd["spec"] if fwd else 0, retr_t, info))
    # held slope, any pose (tall slides first)
    if "first failure on a held slope at floor friction" in claim and "any pose" in claim:
        mu = claim.split("floor friction ")[1].split(",")[0]
        held = _num(r"holds at ([\d.]+)", why)
        ok = _c(claims, "Slope: first failure on a held slope at floor friction %s, poses the robot may hold" % mu)
        tl = _c(claims, "Slope: a refused pose (tall), held only while")
        rule = SP["safety_limits"]["slope"]["stop_and_sit_deg"]
        sit = [h["fails_deg"] for h in R.get("lowmu_tilt", {}).get("held", []) if h.get("pose") == "sit" and "%g" % h.get("floor_friction", -1) == mu]
        return ("What was asked: the steepest slope the robot holds with its wheels braked, at floor friction %s, over every pose and slope "
                "direction tried. The first to fail is %s: it holds at %s and slides at %s degrees, against the spec's %s. The spec's figure is "
                "for the poses the robot may hold on a slope: standing first slides at %s degrees, equal to the spec (the row before "
                "this one), and sitting later, at %s degrees. Revision C refuses the tall pose from the %g degree slope-mode threshold (safety_limits.wheels.slope_mode."
                "poses_allowed) and lowers the robot to stand; while it lowers, the tall pose holds at least %s degrees at every friction tried "
                "(worst at friction 0.3), above the %g degree stop-and-sit rule. %s"
                % (mu, why.split(";")[0].replace("yaw slip", "turning about the free tail wheel as it slips"), _n(held, "%.2f"), _n(sim, "%.2f"),
                   _v(spec), _n(ok["sim"], "%.2f") if ok else "-", _n(min(sit), "%.2f") if sit else "-", sm["threshold_deg"], _n(tl["sim"], "%.2f") if tl else "-", rule, info))
    # revision C motion runs kept for comparison (exp_revc.py, 60 ms and the cone beam)
    st = R.get("revc_straight", {}).get("cases", {})
    if claim.startswith("Revision C (information only, refused by the rules): reverse unrestricted"):
        k, r = next(iter(st.get("info_reverse_unrestricted", {}).get("worst", {}).items()), ("?", {}))
        return ("What was asked: in the revision C motion runs (`exp_revc.py`, %s ms edge-to-brake, %s beam), the free reverse the older rules "
                "allowed: standing, at the %g m/s cap, towards floor not driven over, every approach angle. The worst is square-on (%s deg; the "
                "stern sensor %s sees the drop): %s mm, %s mm inside the %g mm rule (%s mm at rest). It is run only to show what the retrace "
                "rule prevents. Revision C refuses this move: %s. The allowed reverse: %s. %s"
                % (k.split("ms")[0], "%g degree cone" % (2 * R["revc_straight"]["cone_half_deg"]) if "cone" in k else "thin-ray",
                   W["reverse_m_s"], _n(_num(r"at ([\d.]+) deg", why), "%g"), "/".join(r.get("trigger_sensors", [])), _n(sim), _n(short), spec,
                   _n(r.get("worst_at_rest_mm")), REV, retr_t, info))
    if claim.startswith("Revision C (information only, refused by the rules): forward tall"):
        k, r = next(iter(st.get("info_forward_tall", {}).get("worst", {}).items()), ("?", {}))
        fw = _c(claims, "Revision C: forward at the")
        return ("What was asked: in the revision C motion runs (`exp_revc.py`, %s ms edge-to-brake, %s beam), driving forward in the tall pose "
                "at the %g m/s cliff-only cap, every approach angle. The worst is nearly parallel to the edge (%s deg), where the side sensor "
                "%s sees the drop: %s mm, %s mm inside the %g mm forward rule. Why: with a cone beam a sensor reads 'desk' while any part of "
                "its spot is on the desk; the tall pose raises and tilts the body, which moves where each spot falls, and a sensor carried "
                "higher has a larger spot and reports the drop later (section 1e). Revision C refuses this move: %s. Standing, the same runs keep %s mm (rule %g mm; row \"Revision C: %s\"). %s"
                % (k.split("ms")[0], "%g degree cone" % (2 * R["revc_straight"]["cone_half_deg"]) if "cone" in k else "thin-ray",
                   st.get("info_forward_tall", {}).get("speed_m_s", 0), _n(_num(r"at ([\d.]+) deg", why), "%.2f"),
                   "/".join(r.get("trigger_sensors", [])), _n(sim), _n(short), spec, TALL, _n(fw["sim"], "%.2f") if fw else "-",
                   fw["spec"] if fw else 0, fw["claim"][len("Revision C: "):].split(" (")[0].split(",")[0] if fw else "-", info))
    # pose changes beside an edge (audit A1 grid)
    if "nearest wheel 15 mm from an edge" in claim:
        m = re.search(r"Revision C \(information only\): (\S+) at ([\d.]+) deg/s, wheel hold (on|off)", claim)
        chg, rate, hold = m.groups() if m else ("?", "?", "?")
        tw = _num(r"moved ([\d.]+) mm toward", why)
        nrm = _num(r"normal ([\d.]+) deg", why)
        side = {0: "an edge ahead", 90: "an edge to its left", 180: "an edge behind", 270: "an edge to its right"}.get(nrm, "an edge")
        g_ = next((g for g in R.get("revc_pose_change", {}).get("grid", []) if g.get("change") == chg and "%g" % g.get("rate_deg_s", -1) == rate
                   and g.get("wheel_hold") == (hold == "on")), None)
        fell = bool(g_ and g_.get("worst", {}).get("fell"))
        # round 6 (body re-check B203): the simulated figure is the closest approach; the result also holds where the wheel ends
        end_of = lambda g: (" (it ends %s mm from it)" % _n(g["worst"]["end_mm"], "%.2f")) if g and "end_mm" in g.get("worst", {}) else ""
        fs = _c(claims, "Revision C: forward cliff stop, reflex back-off and sit")
        rs = _c(claims, "Revision C: retrace (reverse) stop, back-off and sit")
        rules = ("A robot that stopped at an edge by itself is checked by the rule rows: after a forward stop, back-off and sit, then stand, tall "
                 "and stand, it stays %s mm away (rule %g mm); after a retrace stop %s mm (rule %g mm)."
                 % (_n(fs["sim"], "%.2f") if fs else "-", fs["spec"] if fs else 0, _n(rs["sim"], "%.2f") if rs else "-", rs["spec"] if rs else 0))
        start = ("What was asked: a parked robot, nothing driven, its nearest wheel centre %g mm from %s, changes pose from %s to %s at %s deg/s. "
                 "The %g mm in the spec column is the starting distance and the forward stop rule, not a rule for a parked robot."
                 % (spec, side, chg.split("->")[0], chg.split("->")[-1], rate, spec))
        if hold == "off":
            on = _c(claims, "Revision C (information only): %s at %s deg/s, wheel hold on" % (chg, rate))
            with_hold = ""
            if on:
                g_on = next((g for g in R.get("revc_pose_change", {}).get("grid", []) if g.get("change") == chg
                             and "%g" % g.get("rate_deg_s", -1) == rate and g.get("wheel_hold") is True), None)
                with_hold = "; with the hold the same change moves %s mm and comes within %s mm%s (the 'wheel hold on' row)" % (
                    _n(_num(r"moved ([\d.]+) mm", on.get("reason")), "%.2f"), _n(on["sim"], "%.2f"), end_of(g_on).replace(" from it)", ")"))
            return ("%s Without the wheel hold the tyres roll as the swing arms move, so the robot moves %s mm towards the edge and comes within %s mm "
                    "of it%s%s. This was the behaviour of the earlier revision C draft before audit A1; the spec now requires the hold "
                    "(safety_limits.posture.wheel_hold: during every hip move the spine holds each drive wheel's angle in the world)%s. %s "
                    "Information only: the hold-off case is no longer allowed."
                    % (start, _n(tw, "%.2f"), _n(sim, "%.2f"), end_of(g_), (" (the wheel centre is past the edge line; %s)" % (
                        "the robot fell" if fell else "the robot did not fall in this run")) if sim < 0 else "", with_hold, rules))
        return ("%s With the wheel hold the drive wheels do not roll, but the tail contact still moves with the body (stability.pose_change_edge_mm): "
                "the nearest wheel centre, placed %s mm from %s, moves %s mm towards it and comes within %s mm of it%s, on the desk; no rule sets a margin "
                "for a parked robot. If its stern row then reads the edge, the parked-edge trip applies (safety_limits.cliff.stationary_trip); "
                "that is not simulated. %s Information only."
                % (start, _n(g_["worst"]["start_mm"], "%.2f") if g_ and "start_mm" in g_.get("worst", {}) else "-", side.replace("an edge", "the edge"),
                   _n(tw, "%.2f"), _n(sim, "%.2f"), end_of(g_), rules))
    return None


def render(R, claims, counts, table, matched, unlisted, stale):
    M = R.get("models", {})
    gl = M.get("risha_glide", {}).get("total_mass_g")
    ro = M.get("risha_glide_rollup", {}).get("total_mass_g")
    wa = M.get("risha_wade", {}).get("total_mass_g")
    cl = R["cliff"]["summary_mm"]
    P = R["cliff"]["params"]
    ES = R["edge_sweep"]
    sw = ES["sweeps"]
    ET = R["edge_turn"]
    co = R["edge_cone"]["rows"]
    es = R["edge_slope"]
    sp = R["spin_edge"]["cases"]
    lc = R["lowmu_cliff"]
    lt = R["lowmu_tilt"]
    kn = R["knock"]
    KR = kn["rule"]
    kr = kn["rows"]
    br = R["brake"]
    ss = R["sit_stand"]["revb_summary"]
    ntot = sum(counts.values())
    nsafety = sum(1 for c in claims if c.get("safety"))
    nsafe_bad = sum(1 for c in claims if c.get("safety") and c["verdict"] == "disagrees")
    cap_rate = "%g" % R["spin_edge"]["yaw_cap_deg_s"]
    rule_fwd = sw["forward_stand"]["rule_mm"]
    rule_rev = sw["reverse_stand"]["rule_mm"]
    rule_sf = sw["depth_fault_stand"]["rule_mm"]
    v_rev = sw["reverse_stand"]["speed_m_s"]
    delays = ES["edge_to_brake_ms"]
    d0 = delays[0]
    # Re-check G1: d0 is the model's even-loop sampling figure (sample x readings + latency + reaction); the spec's worst case adds the
    # loop jitter the spine's loop rule allows and is read from the spec the results were stamped with (make_report refuses stale results).
    import simlib
    wc = simlib.SPEC["safety_limits"]["cliff"].get("worst_case_edge_to_brake_ms", d0)
    cover = [d for d in delays if d >= wc]
    t_cover = ("the %s ms runs cover the spec's %g ms worst case" % (" and ".join("%g" % d for d in cover), wc)) if cover else (
        "no run covers the spec's %g ms worst case" % wc)
    slope_rule = lt["rule_deg"]
    L = []
    w = L.append
    rev = simlib.SPEC.get("revision", "?")       # the spec revision the results are stamped with (make_report refuses stale results)
    w("# Risha simulation report: rigid-body check of design revision %s\n" % rev)
    w("Generated by `make_report.py` from `results/*.json`: the table and every figure in the text are read from the results of the last "
      "run (VERIFICATION.md lists the commands). **Nothing here is tested on hardware.** This is a computer model of the robot; it shows "
      "whether the numbers in the design hang together, not how the real robot will behave.%s\n"
      % (" **Quick mode: the sweeps were run on a few points only; these are not the full results.**" if ES.get("quick") else ""))
    # ---------------------------------------------------------------- open safety shortfalls first
    w("## Read this first: safety rules the revision %s design does not meet\n" % rev)
    if not matched and not unlisted:
        w("Every safety row agrees with its rule.\n")
    else:
        w("%d of the %d safety rows in the table disagree with design/spec.json. None of them is hidden and no rule, case or tolerance was "
          "changed to make a row pass. Each is tied to a spec-change proposal in `review/body/SPEC_CHANGES_PROPOSED.md`; until the spec "
          "owner decides, these are open problems of the design:\n" % (nsafe_bad, nsafety))
        for c, k in matched:
            w("- %s (finding %s; proposal %s; row from `results/%s.json`)" % (k["plain"] % dict(sim=c["sim"], spec=c["spec"], neg=-c["sim"] if isinstance(c["sim"], (int, float)) else 0), k["findings"], k["proposal"], c["source"]))
        for c in unlisted:
            w("- **NOT LISTED, make_report fails:** %s: spec %s, simulated %s." % (c["claim"], c["spec"], c["sim"]))
        w("")
    if stale:
        w("Stale entries in `known_conflicts.py` (no longer disagree; make_report fails until removed): %s\n" % "; ".join(k["match"] for k in stale))
    # ---------------------------------------------------------------- in short
    worst = lambda pref: min(((k, s) for k, s in sw.items() if k.startswith(pref)), key=lambda ks: ks[1]["worst"]["worst_mm"])
    fk, fw_s = worst("forward_")
    dk, df_s = worst("depth_fault_")
    fell_any = any(s["any_fell"] for s in sw.values())
    sp_w = {p: ET["spin"][p]["worst"] for p in ET["spin"]}
    arc_w = min(ET["arcs"].values(), key=lambda s: s["worst"]["worst_mm"] - s["rule_mm"])
    w("## In short\n")
    if (simlib.SPEC["safety_limits"]["wheels"].get("reverse_rule") or {}).get("mode") == "retrace":
        w("- Revision %s motion rules: the wheels move only in the standing pose, reverse only back along the path just driven, arcs and "
          "turns on the spot have their own yaw caps, and slope mode slows everything from %g degrees. The older sweeps below (`edge_sweep`, "
          "`edge_turn`, `edge_slope`) still also run cases these rules refuse (driving tall, free reversing), for comparison; where such a "
          "row disagrees it is marked \"Refused by the spec's motion rules (information only)\". The figures that count for revision %s are "
          "the \"Revision C\" rows (`results/revc_*.json`, built by `revc_claims.py`)."
          % (rev, simlib.SPEC["safety_limits"]["wheels"]["slope_mode"]["threshold_deg"], rev))
    if gl:
        w("- The models weigh what the spec says: %s g (Glide, design mass), %s g (parts roll-up), %s g (Wade with the duck)." % (_g(gl), _g(ro), _g(wa)))
    w("- %d claims were compared: %d agree, %d %s beyond a rating, %d cannot be compared (no spec number), and %d disagree. %d rows check a "
      "safety rule; %d of those disagree (listed above)." % (ntot, counts["agrees"], counts["agrees (exceeds rating)"], "goes" if counts["agrees (exceeds rating)"] == 1 else "go", counts["not comparable"],
                                                           counts["disagrees"], nsafety, nsafe_bad))
    f = lt["first_failure"]
    slope_specs = {k: (_c(claims, "first failure on a held slope at floor friction %s" % k) or {}).get("spec") for k in f}
    se = kr["surface_error"]
    bm = _c(claims, "Brake margin (step) facing down the 5 deg")
    bm7 = _c(claims, "Brake margin (step) facing down the %g deg" % slope_rule)
    rc = R.get("revc_claims") and (simlib.SPEC["safety_limits"]["wheels"].get("reverse_rule") or {}).get("mode") == "retrace"
    if rc:
        # Close-body lane (body check B4): "In short" quotes the revision C rows (results/revc_*.json, the sweep that counts for this
        # revision); the older sweeps' figures stay in their sections below, and their refused cases are information-only rows.
        st = R["revc_straight"]
        rdel = st["edge_to_brake_ms"]
        rcover = [d for d in rdel if d >= wc]
        rt_cover = ("the %s ms runs cover the spec's %g ms worst case" % (" and ".join("%g" % d for d in rcover), wc)) if rcover else (
            "no run covers the spec's %g ms worst case" % wc)
        q = lambda sub: _c(claims, "Revision C: " + sub)
        fw, dfl, rtr, spn, arc = q("forward at the"), q("depth sensor wrongly confirming"), q("reverse by retracing"), q("turn on the spot at"), q("arc at")
        sp7 = [c for c in claims if c["claim"].startswith("Revision C: turn on the spot on a")]
        arcs_sl = [c for c in claims if c["claim"].startswith("Revision C: arcs on a")]
        nofall = q("no fall in any exp_revc.py run")
        refd = [c for c in claims if c["verdict"] == "disagrees" and not c.get("safety") and isinstance(c["sim"], (int, float))
                and isinstance(c["spec"], (int, float)) and "nearest wheel 15 mm" not in c["claim"] and "held slope" not in c["claim"]
                and explain_row(c, claims, R)]
        ref_min = max(refd, key=lambda c: c["spec"] - c["sim"], default=None)
        w("- Desk edge, revision C rules, standing (the only travelling pose), every approach angle from square-on to nearly parallel, thin-ray and "
          "%g degree cone sensor beams, %g ms edge-to-brake (the even-loop sampling figure; %s), the closest a wheel centre comes to the edge "
          "during the stop: forward at %.2f m/s %s (rule %g mm); with the depth sensor wrongly confirming floor at %.2f m/s %s (rule %g mm); "
          "reversing by retracing the path just driven %s (rule %g mm). %s (`results/revc_straight.json`, `revc_forward_fine.json`, "
          "`revc_retrace.json`.) The sweeps also run moves these rules refuse (driving tall, free reversing), for comparison: %d such rows end up to "
          "%s mm inside their rules (the worst: %s). They are information-only rows, each explained at the end."
          % (2 * st["cone_half_deg"], rdel[0], rt_cover, st["cases"]["forward"]["speed_m_s"], _mm(fw["sim"]), fw["spec"],
             st["cases"]["depth_fault"]["speed_m_s"], _mm(dfl["sim"]), dfl["spec"], _mm(rtr["sim"]), rtr["spec"],
             "Nothing fell in any revision C run." if nofall and nofall["verdict"] == "agrees" else "**Something fell in a revision C run (see the table).**",
             len(refd), _n(ref_min["spec"] - ref_min["sim"]) if ref_min else "-", ("\"%s\"" % ref_min["claim"]) if ref_min else "-"))
        w("- Turning on the spot at %g deg/s: closest %s (rule %g mm); on slopes, at the cap in force there, %s. Arcs at the %g deg/s arc cap: %s "
          "(rule %g mm); on slopes %s. (`results/revc_spin.json`, `revc_arcs.json`, `revc_slope_turns.json`.)"
          % (R["revc_spin"]["yaw_deg_s"], _mm(spn["sim"]), spn["spec"], "; ".join("%s %s" % (c["claim"].split("slope")[0].replace("Revision C: turn on the spot on a ", "")
                                                                          + "slope" + c["claim"].split("slope")[1].split(",")[0].replace(" at the cap in force there", ""),
                                                                          _mm(c["sim"])) for c in sp7),
             R["revc_arcs"]["yaw_deg_s"], _mm(arc["sim"]), arc["spec"], "; ".join("%s %s" % (c["claim"].replace("Revision C: arcs on a ", "").split(",")[0], _mm(c["sim"])) for c in arcs_sl)))
        hs = {mu: q("held slope, standing, first failure at friction %s" % mu) for mu in ("0.5", "0.4", "0.3")}
        w("- Slope: held on a slope with the wheels braked, standing, the robot first slides at %s / %s / %s degrees at floor friction 0.5 / 0.4 / 0.3 "
          "(spec %s / %s / %s). The %g degree stop-and-sit rule is below all of them (%.2f times at 0.5, %.2f times at 0.3). (`results/revc_hold.json`.)"
          % (_n(hs["0.5"]["sim"], "%.2f"), _n(hs["0.4"]["sim"], "%.2f"), _n(hs["0.3"]["sim"], "%.2f"), _v(hs["0.5"]["spec"]), _v(hs["0.4"]["spec"]),
             _v(hs["0.3"]["spec"]), slope_rule, hs["0.5"]["sim"] / slope_rule, hs["0.3"]["sim"] / slope_rule))
        ki, kh = q("knock impact, surface within"), q("knock held force, same cases")
        w("- Knock, the spec's profile, surface within the %s tolerance, nominal tip and both contact variants: held %s N and impact %s N (limits "
          "%g and %g N): %.2f N to spare on the held force, which the force plate in the safety week must confirm. (`results/revc_knock.json`.)"
          % (ki["claim"].split("within the ")[1].split(" tolerance")[0], _n(kh["sim"], "%.2f"), _n(ki["sim"], "%.2f"), kh["spec"], ki["spec"], kh["spec"] - kh["sim"]))
        brw = R["revc_brake"]["rows"]
        lvl = min(r["margin"] for r in brw.values() if r["slope_deg"] == 0)
        top = max(r["slope_deg"] for r in brw.values())
        w("- Braking, standing, facing downhill, at the brake in force (%g m/s2 level, %g m/s2 from the slope-mode threshold): the pitch-over margin "
          "is %.2f on the level and %.2f at %g degrees, the worst (rule at least %g). (`results/revc_brake.json`.)"
          % (simlib.SPEC["safety_limits"]["wheels"]["brake_m_s2"], simlib.SPEC["safety_limits"]["wheels"]["slope_mode"]["brake_m_s2"], round(lvl, 2),
             R["revc_brake"]["worst_margin"], top, simlib.SPEC["stability"]["brake_margin_min_rule"]))
    else:
        w("- Desk edge, every approach angle from square-on to nearly parallel, standing and tall, %g ms edge-to-brake (the even-loop sampling figure; %s), the "
          "closest a wheel centre comes to the edge during the stop: forward at %.2f m/s %s (rule %g mm, %s pose at %.2f degrees); with the depth "
          "sensor wrongly confirming floor at %.2f m/s %s (rule %g mm); reversing at %.2f m/s %s standing (%.2f degrees) and %s tall (%.2f "
          "degrees) (rule %g mm). %s"
          % (d0, t_cover, fw_s["speed_m_s"], _mm(fw_s["worst"]["worst_mm"]), rule_fwd, fw_s["pose"], fw_s["worst"]["angle_deg"],
             df_s["speed_m_s"], _mm(df_s["worst"]["worst_mm"]), rule_sf, v_rev,
             _mm(sw["reverse_stand"]["worst"]["worst_mm"]), sw["reverse_stand"]["worst"]["angle_deg"],
             _mm(sw["reverse_tall"]["worst"]["worst_mm"]), sw["reverse_tall"]["worst"]["angle_deg"], rule_rev,
             "In at least one case the robot fell." if fell_any else ("Nothing fell, but a figure below zero means the wheel centre went past the edge."
                                                                     if min(s["worst"]["worst_mm"] for s in sw.values()) < 0 else "Nothing fell.")))
        w("- Turning on the spot at %s deg/s: closest %s standing and %s tall (rule %g mm). Arcs at the speed and yaw caps: worst against its rule "
          "is %s %s turning %s, %s (rule %g mm)."
          % (cap_rate, _mm(sp_w["stand"]["worst_mm"]), _mm(sp_w["tall"]["worst_mm"]), rule_rev,
             "forward" if arc_w["case"] == "forward" else "reversing", arc_w["pose"], arc_w["turning"], _mm(arc_w["worst"]["worst_mm"]), arc_w["rule_mm"]))
        w("- Slope: held on a slope with the wheels braked, the robot first slides at %s / %s / %s degrees at floor friction 0.5 / 0.4 / 0.3 "
          "(spec %s / %s / %s). The %g degree stop-and-sit rule is below all of them (%.2f times at 0.5, %.2f times at 0.3)."
          % (_n(f["0.5"]["deg"], "%.2f"), _n(f["0.4"]["deg"], "%.2f"), _n(f["0.3"]["deg"], "%.2f"),
             _v(slope_specs["0.5"]), _v(slope_specs["0.4"]), _v(slope_specs["0.3"]), slope_rule, f["0.5"]["deg"] / slope_rule, f["0.3"]["deg"] / slope_rule))
        w("- Knock: held %s N and impact %s N when the surface is where the depth sensor says (limits %g and %g N); %s N impact if the surface "
          "is %g mm higher, which the spec's surface tolerance allows." % (_n(kr["rule"]["steady_N"], "%.2f"), _n(kr["rule"]["peak_N"]), KR["held_force_max_N"],
                                                                         KR["impact_force_max_N"], _n(se["10"]["peak_N"]), se["10"]["surface_mm"]))
        w("- Braking: the pitch-over margin is %s on the level, %s facing down a 5 degree slope and %s at %g degrees (rule at least %g)."
          % (_n((_c(claims, "Brake margin (step), worst of") or {}).get("sim"), "%.2f"), _n(bm["sim"], "%.2f") if bm else "-",
             _n(bm7["sim"], "%.2f") if bm7 else "-", slope_rule, (bm or {}).get("spec") or 0))
    w("")
    # ---------------------------------------------------------------- method
    w("## What was simulated\n")
    w("- Models: `models/risha_glide.xml` (duck core plus Glide) and `models/risha_wade.xml` (duck core plus the Wade leg kit), generated "
      "from `design/spec.json` by `gen_mjcf.py`. MuJoCo %s (Python package), 1 ms time step, implicit-fast integrator, elliptic friction "
      "cones." % mujoco.__version__)
    if gl:
        g = M["risha_glide"]
        w("- Mass: %s g Glide at design mass (%s g roll-up), %s g Wade; the contingency is spread uniformly over every part. Centre of mass "
          "error against the spec, sitting: %s mm." % (_g(gl), _g(ro), _g(wa), ", ".join("%.2f" % x for x in g.get("com_error_mm", []))))
    w("- Servos: a speed-capped setpoint (the spine's speed limits), clamped to the range less 2 degrees, force clamped to stall x the spec "
      "cap; the servo's torque-speed line is joint damping, so a reported servo torque is the command the cap limits.")
    w("- Hub motors: velocity actuator with an integral correction. All hub-motor figures are unverified until the bench gate.")
    w("- Cliff sensors: each a single downward ray, sampled every %g ms with %g ms latency, %d confirming readings and %g ms reaction "
      "(%g ms from edge to brake on an even loop, the sampling figure; the spec's worst case, %g ms, adds the loop jitter the spine's loop "
      "rule allows); the sweeps repeat everything with %s ms, and %s. `edge_cone` repeats the "
      "worst cases with a cone-shaped beam. Depth sensor 8 x 4 rays at %g Hz."
      % (P["sample_ms"], P["latency_ms"], P["confirm"], P["reaction_ms"], d0, wc, " and ".join("%g" % d for d in delays), t_cover, P["depth_hz"]))
    w("- Desk-edge figures are the closest any wheel centre came to the edge at any time in the run (the wheel overshoots and rolls back, "
      "so this is up to a few mm less than where it comes to rest; the resting figure is given alongside where it differs). Below zero the "
      "wheel centre went past the edge; 'fell' means the robot left the desk.")
    w("- Gains, rotor inertia, friction of pads and shells, contact softness: estimates, listed in `gen_mjcf.ASSUMED`.\n")
    w('"Agrees" means within 15%% of the spec value for a model figure. A row marked (safety) checks a rule: it must be on the safe side of '
      "the rule with no allowance. Rows: %s. The model was not tuned to make any row pass.\n"
      % ", ".join("%d %s" % (n, k) for k, n in counts.items() if n))
    w("## Claims table\n")
    w(table + "\n")
    # ---------------------------------------------------------------- 1 desk edge
    w("## 1. Desk edge\n")
    w("Worst case = minimum over design and hard-cap mass, tyre friction %s and three sensor sampling phases, with the even-loop sampling timing and "
      "the %g m/s2 step brake.\n" % (" / ".join("%g" % m for m in R["cliff"]["worst"][0]["cases_tried"]["floor_friction"]), P["brake"]))
    w("### 1a. The cases the spec names (`cliff`)\n")
    w("| Case (cliff sensors only unless stated) | Closest during the stop | At rest | Rule |")
    w("|---|---|---|---|")
    w("| Forward %.2f m/s, worst of square / 45 / 70 deg, stand and tall | %s | %s | %g mm |" % (P["v_cliff_only"], _mm(cl["cliff_only_worst"]), _mm(cl["cliff_only_worst_at_rest"]), rule_fwd))
    w("| Forward %.2f m/s, depth sensor confirming floor | %s | - | %g mm |" % (P["v_confirmed"], _mm(cl["depth_rule_worst"]), rule_fwd))
    w("| Forward %.2f m/s, depth sensor wrongly confirming floor (single fault) | %s | %s | %g mm |" % (P["v_confirmed"], _mm(cl["depth_fault_worst"]), _mm(cl["depth_fault_worst_at_rest"]), rule_sf))
    for pz in ("stand", "tall"):
        w("| Reversing %.2f m/s, %s, square and 30 deg | %s | %s | %g mm |" % (v_rev, pz, _mm(cl["reversing_worst_by_pose"][pz]), _mm(cl["reversing_worst_by_pose_at_rest"][pz]), rule_rev))
    w("| Reversing 0.10 m/s (revision A cap), stand | %s | - | %g mm |" % (_mm(cl["reversing_at_0.10_worst"]), rule_rev))
    w("| Depth-sensor fault at revision A's 0.35 m/s | %s | - | %g mm |" % (_mm(cl["depth_fault_at_0.35_worst"]), rule_sf))
    w("| Turning on the spot at %s deg/s (`spin_edge`, the spec's cases, %d runs) | %s | %s | %g mm |" % (cap_rate, sp[cap_rate]["runs"], _mm(sp[cap_rate]["worst"]["min_over_run_mm"]),
                                                                                                    _mm(sp[cap_rate]["worst_at_rest_mm"]), rule_rev))
    w("| Turning at revision A's 90 deg/s | %s | %s | %g mm |\n" % (_mm(sp["90"]["worst"]["min_over_run_mm"]), _mm(sp["90"]["worst_at_rest_mm"]), rule_rev))
    w("The stern sensors look a fixed distance behind the tail wheel only in one pose: raising the hips tilts the body, so their spot moves "
      "towards the tail wheel. That is why reversing in the tall pose leaves less than standing. The spec states one stern lead for every "
      "pose and its reversing worst case covered only the standing pose.\n")
    w("### 1b. Every approach angle (`edge_sweep`, %d runs)\n" % ES["runs"])
    angs = ES["angles_deg"]
    steps = sorted(set(round(y - x, 3) for x, y in zip(angs[:-1], angs[1:])))
    fine_from = next((x for x, y in zip(angs[:-1], angs[1:]) if round(y - x, 3) == steps[0]), None) if len(steps) > 1 else None
    w("The spec's worst case named only square-on, 45 and 70 degrees forward and square-on and 30 degrees reversing, yet says 'every "
      "approach'. `edge_sweep` tries %d angles from %g to %g degrees (%s), standing and tall (sitting, the front pads are on the floor and "
      "the robot does not travel), worst over %s mass, tyre friction %s and %d sampling phases, for each edge-to-brake time. A straight run "
      "at exactly 90 degrees never reaches the edge; arcs and turning on the spot (1c) cover that. Plot: `results/edge_sweep.png`.\n"
      % (len(angs), min(angs), max(angs), ("%g degree steps, %g degree steps from %g degrees" % (steps[-1], steps[0], fine_from)) if fine_from is not None
         else ("%g degree steps" % steps[0] if steps else "one angle"),
         " and ".join(ES["masses"]), " / ".join("%g" % m for m in ES["floor_friction"]), len(ES["phases_ms"])))
    w("| Case | Pose | Worst at %g ms (closest) | At angle | Angles under the rule | %s | Rule |" % (d0, " | ".join("Worst at %g ms" % d for d in delays[1:])))
    w("|---|---|---|---|---|%s---|" % ("---|" * len(delays[1:])))
    names = {"forward": "Forward", "depth_fault": "Forward, depth-sensor fault", "reverse": "Reversing"}
    for k, s in sw.items():
        b = s["below_rule_deg"]
        extra = " | ".join("%s at %.2f deg" % (_mm(s["worst_%dms" % d]["worst_mm"]), s["worst_%dms" % d]["angle_deg"]) for d in delays[1:])
        w("| %s %.2f m/s | %s | %s | %.2f deg | %s | %s | %g mm |" % (names[s["case"]], s["speed_m_s"], s["pose"], _mm(s["worst"]["worst_mm"]), s["worst"]["angle_deg"],
                                                                 ("%s (%d of %d)" % (_ranges(b, angs), len(b), len(s["points"]))) if b else "none", extra, s["rule_mm"]))
    w("")
    w("What it means: near-parallel approaches are the weak spot. Reversing at a glancing angle, the first sensor to see the drop is a bow "
      "sensor, which then sits behind the drive wheel in the direction of travel, so the wheel reaches the edge before any sensor does. "
      "Going forward almost parallel to the edge, the bow sensor leads the wheel only by its small outboard offset. The figures by angle are "
      "in `results/edge_sweep.json` (each point names the mass, friction and sampling phase of its worst run).\n")
    w("### 1c. Turning near an edge (`edge_turn`)\n")
    w("Turning on the spot at the %g deg/s yaw cap beside an edge, for every angle at which the tail wheel's path meets the edge (2.5 degree "
      "steps; angles at which the edge would start under a tyre or a cliff sensor are not a turn case), and arcs at the speed cap plus the "
      "yaw cap, turning left and right, from start headings every %g degrees from 0 to 90. Worst over %s mass, tyre friction %s and %d "
      "sampling phases.\n" % (ET["yaw_cap_deg_s"], (ET["arcs"]["forward_stand_left"]["points"][1]["heading_deg"] - ET["arcs"]["forward_stand_left"]["points"][0]["heading_deg"])
                               if len(ET["arcs"]["forward_stand_left"]["points"]) > 1 else 0, " and ".join(ET["masses"]),
                               " / ".join("%g" % m for m in ET["floor_friction"]), len(ET["phases_ms"])))
    w("| Case | Pose | Worst at %g ms (closest) | Where | %s | Rule |" % (d0, " | ".join("Worst at %g ms" % d for d in delays[1:])))
    w("|---|---|---|---|%s---|" % ("---|" * len(delays[1:])))
    for p, s in ET["spin"].items():
        w("| Turn on the spot, %g deg/s | %s | %s | approach %.1f deg, edge %.0f mm from the turn centre (%d angles) | %s | %g mm |" % (
            s["yaw_deg_s"], p, _mm(s["worst"]["worst_mm"]), s["worst"]["approach_deg"], s["worst"]["edge_from_turn_centre_mm"], len(s["points"]),
            " | ".join(_mm(s["worst_%dms" % d]["worst_mm"]) for d in delays[1:]), s["rule_mm"]))
    for k, s in ET["arcs"].items():
        w("| Arc %s %.2f m/s, %g deg/s, turning %s | %s | %s | start heading %.1f deg | %s | %g mm |" % (
            "forward" if s["case"] == "forward" else "reversing", s["speed_m_s"], abs(s["yaw_deg_s"]), s["turning"], s["pose"], _mm(s["worst"]["worst_mm"]),
            s["worst"]["heading_deg"], " | ".join(_mm(s["worst_%dms" % d]["worst_mm"]) for d in delays[1:]), s["rule_mm"]))
    w("")
    w("### 1d. Slippery floors (friction 0.3 and 0.4, `lowmu_cliff`)\n")
    w("| Case | Speed | Closest | At rest | Rule |")
    w("|---|---|---|---|---|")
    for k, r in lc["rows"].items():
        w("| %s | %.2f m/s | %s | %s | %g mm |" % (k.replace("_", " "), r["speed_m_s"], _mm(r["min_axle_to_edge_mm"]), _mm(r.get("at_rest_mm")),
                                                  rule_rev if r["reverse"] else (rule_sf if r["speed_m_s"] > P["v_cliff_only"] + 1e-9 else rule_fwd)))
    w("| turning on the spot | %s deg/s | %s | %s | %g mm |\n" % (cap_rate, _mm(lc["spin_at_yaw_cap"]["min_contact_to_edge_mm"]), _mm(lc["spin_at_yaw_cap"].get("at_rest_mm")), rule_rev))
    w("On a level floor the edge margins hardly change with friction, because the %g m/s2 brake asks for less grip than friction 0.3 gives "
      "when the floor is level. On a slope towards the edge that is no longer true (1f).\n" % P["brake"])
    w("### 1e. The width of the sensor beam (`edge_cone`)\n")
    w("A real time-of-flight sensor sees a cone, not a line. The spec gives no field of view and does not say what the sensor reports when "
      "part of its spot is over the edge. Here the sensor keeps reporting the desk while any part of its spot is on it (the worst reading). "
      "Closest approach, worst of the cases tried:\n")
    halves = [h for h in next(iter(co.values()))["by_half_angle"]]
    w("| Case | %s | Rule |" % " | ".join(("Thin ray" if float(h) == 0 else "Cone, %g deg full angle" % (2 * float(h))) for h in halves))
    w("|---|%s---|" % ("---|" * len(halves)))
    for k, r in co.items():
        h = r["by_half_angle"]
        w("| %s | %s | %g mm |" % (k.replace("_", " "), " | ".join(_mm(h[x]["worst_mm"]) for x in halves), r["rule_mm"]))
    w("\nThe stern sensors are close to the desk, so their spot is small and reversing square-on loses little; the bow sensors are higher in "
      "the standing and tall poses and lose more. The bench must measure where each sensor reports 'no floor' as it crosses an edge, at "
      "each pose height.\n")
    w("### 1f. Slippery desk sloping down towards the edge (`edge_slope`)\n")
    slopes = ["%g" % x for x in es["slopes_deg"]]
    w("| Case | %s | %g deg at friction 0.5 and 1.0 | Rule |" % (" | ".join("%s deg" % x for x in slopes), es["stop_and_sit_deg"]))
    w("|---|%s---|---|" % ("---|" * len(slopes)))
    for k, r in es["rows"].items():
        b = r["by_slope_mu03"]
        w("| %s | %s | %s | %g mm |" % (k.replace("_", " "), " | ".join(_mm(b[x]["worst_mm"]) for x in slopes), _mm(r["control_7deg_mu05_10"]["worst_mm"]), r["rule_mm"]))
    w("\nAll at floor friction 0.3 unless stated; square-on. The drive tyres carry most of the weight but not all (the tail wheel rolls "
      "freely), so the brake needs more grip on a down-slope than on the level. Slopes past the %g degree stop-and-sit rule are shown to see "
      "how fast the margin goes; the IMU rule itself is not modelled.\n" % es["stop_and_sit_deg"])
    # ---------------------------------------------------------------- 2 knock
    w("## 2. Knock\n")
    w("Revision A's tap (N1 at full speed, torque capped) peaks at %s N with the model's contact and about %s N with a TPU 95A tip "
      "stiffness estimate. The spec's knock rule: held force %g N maximum, impact %g N maximum, last %g mm at N1 %g deg/s, press at most %g degrees past "
      "contact with N1 capped at %g N-m, a soft cap on the bill tip. The neck moves to the knock pose at the normal caps (as the spec says)."
      % (_n(kn["revA_n1_tap_full_speed_model_contact"]["peak_N"]), _n(kn["revA_n1_tap_full_speed_TPU_stiffness"]["peak_N"], "%.0f"),
         KR["held_force_max_N"], KR["impact_force_max_N"], KR["final_approach_mm"], KR["final_approach_n1_deg_s"], KR["press_past_contact_deg"], KR["n1_cap_Nm"]))
    w("")
    w("- Surface where the depth sensor says: held **%s N**, impact **%s N**; worst of tip 3x stiffer and light damping %s N. Without the "
      "soft cap %s N; with the final approach at full N1 speed %s N." % (_n(kr["rule"]["steady_N"], "%.2f"), _n(kr["rule"]["peak_N"]),
                                                                   _n(max(kr["rule_tip_3x_stiffer"]["peak_N"], kr["rule_light_damping"]["peak_N"])),
                                                                   _n(kr["rule_without_soft_cap_TPU"]["peak_N"]), _n(kr["fault_full_n1_speed"]["peak_N"])))
    w("- Surface higher or lower than estimated (`%s`), force recorded in every phase:\n" % KR["surface_rule"])
    w("| Surface error | Peak during the move | Peak during approach and press | Held |")
    w("|---|---|---|---|")
    for k, x in sorted(se.items(), key=lambda kv: (kv[1]["surface_mm"], kv[1]["move_scale"])):
        w("| %+g mm%s | %s N | %s N | %s N |" % (x["surface_mm"], " (move at half speed)" if x["move_scale"] < 1 else "", _n(x["peak_move_N"]),
                                               _n(x["peak_press_N"]), _n(x["steady_N"], "%.2f")))
    pr = kr["proposed_profile"]
    pin = {k: x for k, x in pr.items() if "_cap_" not in k and abs(x["surface_mm"]) <= 10 + 1e-9}
    w("\nA lower surface is not reached at all (the press ends at the expected contact angle). A higher one is met during the fast move to "
      "the pre-tap pose, before the torque cap applies, and the press target is set from the expected contact, so it presses further. A "
      "profile that starts the slow approach %.0f mm above the estimate, keeps the N1 cap on for the whole descent and lift, and presses from "
      "the measured first contact gives at most %s N impact and %s N held with a %.2f N-m cap (%s N held with %g N-m) for surfaces %g to "
      "%+g mm (proposal P15). Effective mass at the tip %s kg (reflected servo inertia, unverified). Measure on a force plate before any "
      "knock ships.\n"
      % (pr["0"]["lift_deg"] * 3.141592653589793 / 180 * pr["0"]["lever_mm"], _n(max(x["peak_N"] for x in pin.values())), _n(max(x["steady_N"] for x in pin.values()), "%.2f"),
         pr["0"]["n1_cap_Nm"], _n(max(x["steady_N"] for k, x in pr.items() if "_cap_" in k), "%.2f"), KR["n1_cap_Nm"],
         min(x["surface_mm"] for x in pin.values()), max(x["surface_mm"] for x in pin.values()), _n(kr["rule"]["effective_mass_kg"], "%.2f")))
    # ---------------------------------------------------------------- 3 brake, slope, hips
    bs = br["revb_summary"]
    ds = br["step_lift_down_slope_m_s2"]
    bl = _c(claims, "Brake margin (step), worst of")
    w("## 3. Braking, slopes and hips\n")
    s5 = sorted(k for k in ds if k.endswith("_5"))
    s7 = sorted(k for k in ds if k.endswith("_%g" % slope_rule))
    w("- **Brake.** Raised slowly the tail lifts at %s m/s2. Applied as a step, as every emergency stop is, it lifts at %s m/s2 at design "
      "mass, %s at hard-cap mass and %s in the tall pose: a margin of %s over the %g m/s2 brake on the level. Facing down a slope the slope "
      "adds to the load; first tail lift (m/s2): %s. The margin is %s at 5 degrees and %s at %g degrees (rule at least %g). Stop from %.2f m/s: "
      "%s mm with the step, %s mm with the planned-stop ramp."
      % (_n(bs["quasi_static_lift"], "%.2f"), _n(bs["step_lift_design"], "%.2f"), _n(bs["step_lift_cap_mass"], "%.2f"), _n(bs["step_lift_tall"], "%.2f"),
         _n(bl["sim"], "%.2f"), P["brake"], ", ".join("%s %s" % (k.replace("_", " ") + " deg", ds[k]) for k in s5 + s7),
         _n(bm["sim"], "%.2f"), _n(bm7["sim"], "%.2f"), slope_rule, bl["spec"], P["v_confirmed"], _n(bs["stop_0.25_step_mm"]), _n(bs["stop_0.25_ramped_mm"])))
    w("- **Slope.** Held for 15 s with the wheels braked, the first failure is the uphill tyre sliding and the robot swinging downhill about "
      "the free tail wheel. Bisection on held slopes:\n")
    w("| Floor friction | Holds at | Slides at | Pose and slope | Times the %g degree rule | Spec | Tilt table at 3 deg/s (reports late) |" % slope_rule)
    w("|---|---|---|---|---|---|---|")
    for k in sorted(f, key=float, reverse=True):
        w("| %s | %s deg | %s deg | %s, %s | %.2f | %s deg | %s deg |" % (k, _n(f[k]["held_deg"], "%.2f"), _n(f[k]["deg"], "%.2f"), f[k]["pose"], f[k]["direction"],
                                                                     f[k]["deg"] / slope_rule, _v(slope_specs[k]), _n(lt["first_failure_tilt_table"][k]["deg"])))
    w("\nNose-up lift-off on the tilt table at friction 0.3: from %s degrees. The %g degree stop-and-sit rule stops the robot before anything "
      "slides even at friction 0.3, but the spec's 'factor of 2 at friction 0.5' is %.2f, and the spec's figures came from the ramped tilt "
      "table, which reports late. Friction has not been measured on any real surface.\n" % (_n(lt["rear_lift_off_min_deg"]["0.3"]), slope_rule, f["0.5"]["deg"] / slope_rule))
    rs = _c(claims, "Reflex sit from tall")
    bdl = _c(claims, "Brain lost:")
    w("- **Hips.** At the hard-cap mass the command at 90 deg/s reaches %s N-m; at the cap %s N-m. Peak output at the cap %s N-m. Reflex sit "
      "from tall: %s s (spec term %s s); with the spec's brake and motor-off terms the brain-lost sit takes %s ms against the %s ms deadline."
      % (ss["peak_command_90"], ss["peak_command_cap"], ss["peak_output_cap"], _n(rs["sim"], "%.3f") if rs else "-", _n(rs["spec"], "%.3f") if rs else "-",
         _n(bdl["sim"], "%.0f") if bdl else "-", _n(bdl["spec"], "%.0f") if bdl else "-"))
    # ---------------------------------------------------------------- other
    w("\n## Other results\n")
    for src, title in (("thresholds", "Thresholds"), ("neck_while_gliding", "Neck"), ("static_torques", "Neck static torques"), ("wade_ready", "Wade"),
                       ("wade_squat_double", "Wade squat"), ("wade_squat_rig", "Wade rig"), ("tilt", "Tilt table")):
        rows = [c for c in claims if c["source"] == src]
        if rows:
            w("- **%s.** " % title + "; ".join("%s: %s%s (%s)" % (c["claim"].split(" (")[0], _n(c["sim"], "%.3g") if isinstance(c["sim"], (int, float)) else c["sim"],
                                                                 (" vs spec %s" % (_n(c["spec"], "%.3g") if isinstance(c["spec"], (int, float)) else c["spec"])) if c["spec"] is not None else "",
                                                                 c["verdict"]) for c in rows))
    w("\nNo walking was simulated and no walking policy has been trained.\n")
    # ---------------------------------------------------------------- disagreements
    dis = [c for c in claims if c["verdict"] == "disagrees"]
    w("## All %d disagreements\n" % len(dis))
    w("The %d safety rows are explained at the top. The other %d:\n" % (sum(1 for c in dis if c.get("safety")), sum(1 for c in dis if not c.get("safety"))))
    k = 0
    for c in dis:
        if c.get("safety"):
            continue
        k += 1
        why = explain_row(c, claims, R) or next((v for s, v in EXPLAIN.items() if s in c["claim"]), "No explanation written yet: read the row and its source.")
        w("%d. *%s* (spec %s, simulated %s). %s" % (k, c["claim"], _n(c["spec"], "%.3g") if isinstance(c["spec"], (int, float)) else c["spec"],
                                                   _n(c["sim"], "%.3g") if isinstance(c["sim"], (int, float)) else c["sim"], why))
    w("")
    # ---------------------------------------------------------------- fixed text: media and limits
    w(MEDIA_AND_LIMITS.replace("@@DESK_EDGE_CLIP@@", _desk_edge_clip_line(R)))
    return "\n".join(L) + "\n"


def _desk_edge_clip_line(R):
    """The clip's line of the media list (round 7, row 21): figures read from results/desk_edge_clip.json, which media.py
    replays; without that result, the earlier wording (the clip then ends at the stop)."""
    c = (R.get("desk_edge_clip") or {}).get("clip")
    if not c:
        return ("- `desk_edge_stop.mp4`: drives standing at the cliff-only cap towards the edge and stops on the cliff sensors alone (the clip ends at the\n"
                "  stop; the back-off and sit that follow are not shown).")
    return ("- `desk_edge_stop.mp4`: drives standing at the cliff-only cap towards the edge, stops on the cliff sensors alone, backs off %s mm and\n"
            "  sits; the nearest wheel centre ends %s mm from the edge (`results/desk_edge_clip.json`).") % (_n(c["backoff_mm"]), _n(c["end_mm"], "%.2f"))


MEDIA_AND_LIMITS = r"""## Video clips (media/)

Each clip has a poster image of the same name (`.jpg`). Made by `media.py` from the same model; they illustrate, they are not evidence.

- `stand_and_glide.mp4`: stands up from sitting (hips at the speed cap), glides at the floor-confirmed top speed (standing, the only
  travelling pose), stops and sits.
- `turn_on_the_spot.mp4`: one full turn at the yaw cap, standing.
- `spin_at_desk_edge.mp4`: slow motion, seen from above: turning on the spot beside a desk edge, cliff sensors with the spec's beam; the
  stern cliff sensor sees the drop and the robot stops.
@@DESK_EDGE_CLIP@@
- `reverse_glancing_edge.mp4`: slow motion, seen from above: the robot drives forward almost alongside a desk edge, stops and reverses
  back along the path it came (the retrace rule; free reversing, the fault in "Read this first", is refused).
- `knock_half_speed.mp4`: the knock in slow motion, in the spec's knock pose and profile.
- `threshold_6mm_square.mp4`: climbs a 6 mm square edge.
- `wade_squat_sim.mp4`: the Wade leg kit squats on both legs (no walking).

## What a simulation cannot show

- **Real parts.** Every servo and hub-motor figure is an estimate until the bench fits exist. Results that depend on speed (hip command,
  knock impact, braking overshoot, the Wade squat) will move when real numbers arrive.
- **Real sensors.** The cliff sensors are modelled as rays (and, in `edge_cone`, as cones) with an assumed timing. Real sensors miss dark or
  shiny surfaces, see through glass and get dusty. The bench must measure the edge-to-brake time and where the sensor switches to 'no
  floor' at an edge.
- **Real floors.** Friction values are assumed. Rugs, cables, soft carpet and wet spots are not modelled.
- **Real materials.** Shells, tyres and the bill cap are rigid shapes with chosen softness. Wear, flex, backlash and loose screws are absent.
- **Things that were not modelled:** the IMU slope and tilt rules themselves (the slope cases tilt gravity, they do not run the rule),
  rounded or chamfered desk edges, being picked up, the bumper switches, docking, waddle and bank gestures, Wade walking, heat, battery
  sag, and the software on the real controller.
- **People and pets.** A hand on the robot, a cat pushing it, a child lifting it: none of this is simulated.

## Where the model is weakest

- Servo and hub-motor dynamics are placeholders until the bench fits exist.
- Contacts are rigid primitives with hand-chosen softness; the knock forces depend on the tip stiffness and damping estimates.
- Nothing here is tested on hardware.
"""
