#!/usr/bin/env python3
"""Build merge.patch.json: the merge lane's conflict resolutions and follow-on text for revision C.

    python3 build_merge_patch.py <spec after mech + dyn + text.rebased> <merge.patch.json>

Every "old" value is read from the input spec (never typed), so apply_patch.py refuses the patch if the input is
not the expected state. Numbers that are derived (deadline sum, fall and kinetic energy) are computed here from the
spec's own fields and design mass; the formulas are the ones budgets.py uses (m g h, m v^2 / 2), and budgets.py
re-checks the stated values on the candidate.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_patch as A  # noqa: E402

spec = json.load(open(sys.argv[1]))
ops = []


def cur(path):
    return A.get(spec, path)


def put(path, new, why, source):
    global spec
    ops.append({"op": "set", "path": path, "old": cur(path), "new": new, "why": why, "source": source})
    spec = A.apply_ops(spec, ops[-1:])   # later operations read the state after this one


def add(path, new, why, source):
    global spec
    ops.append({"op": "add", "path": path, "new": new, "why": why, "source": source})
    spec = A.apply_ops(spec, ops[-1:])


def repl(path, old_sub, new_sub, why, source, count=1):
    v = cur(path)
    if v.count(old_sub) != count:
        raise SystemExit("%s: %r found %d times, expected %d" % (path, old_sub, v.count(old_sub), count))
    put(path, v.replace(old_sub, new_sub), why, source)


W = spec["safety_limits"]["wheels"]
SM = W["slope_mode"]
fwd, conf, rev, yaw = W["speed_m_s"], W["speed_floor_confirmed_m_s"], W["reverse_m_s"], W["yaw_rate_deg_s"]
arc_yaw = W["arc_rule"]["yaw_rate_deg_s"]
allow = W["reverse_rule"]["allowance_max_mm"]
g = lambda x: ("%g" % x)

# ---- R-3: text lane's mobility line was written against revision B limits; the dyn lane changed them
put("mobility.day_one[1]",
    "Glide at %s m/s, and %s m/s where the depth sensor confirms 300 mm of floor; arcs at up to %s deg/s with the outer wheel at the cap "
    "(about 0.11 m/s); reverse at %s m/s only back along the path just driven, up to %d mm; turn on the spot at up to %s deg/s; "
    "on slopes of %s degrees or more %s m/s and %s deg/s; wheels move only when standing (not in the tall pose)"
    % (g(fwd), g(conf), g(arc_yaw), g(rev), allow, g(yaw), g(SM["threshold_deg"]), g(SM["speed_m_s"]), g(SM["turn_on_the_spot_yaw_deg_s"])),
    "Merge: the text lane's revision B wording (0.20/0.25 m/s, 65 deg/s) is replaced by the revision C limits in safety_limits.wheels",
    "merge R-3 (text docs-13 x D-2..D-7)")

# ---- R-4: stop_kinds (added by the text lane) quotes the old floor-confirmed threshold
repl("safety_limits.wheels.stop_kinds", "Losing floor confirmation above 0.20 m/s is not a stop: the speed comes down to 0.20 m/s",
     "Losing floor confirmation above %s m/s is not a stop: the speed comes down to %s m/s" % (g(fwd), g(fwd)),
     "Merge: the text lane's new stop_kinds quotes revision B's 0.20 m/s threshold; revision C's is the forward cap", "merge R-4 (text B-2 x D-2)")
repl("safety_limits.wheels.stop_kinds", "Emergency stop (2.0 m/s2 from the first tick)",
     "Emergency stop (%.1f m/s2 from the first tick; %.1f m/s2 in slope mode)" % (spec["stability"]["brake_decel_m_s2"], SM["brake_m_s2"]),
     "Merge: the brake rate is 1.8 m/s2 in slope mode (dyn D-7)", "merge R-4 (text B-2 x D-7)")

# ---- R-5: the text lane's deadline sum quoted revision B's sit budget total; the dyn lane recomputed the total
HB = spec["safety_limits"]["brain_heartbeat"]
tot = HB["sit_budget_ms"]["total"]
dl = HB["sit_budget_ms"]["deadline"]
put("safety_limits.brain_heartbeat.deadline_basis",
    "The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, %d ms) plus sit_budget_ms.total (%d ms) is %d ms, "
    "which must stay at or under the %d ms deadline (%d ms to spare)" % (HB["lost_ms"], tot, HB["lost_ms"] + tot, dl, dl - HB["lost_ms"] - tot),
    "Merge: recomputed from lost_ms + sit_budget_ms.total after the dyn lane's brake time fell from 125 to 90 ms (cap 0.18 m/s)",
    "merge R-5 (text SI-B1 x D-2), derived")

# ---- R-7: bow cliff sensors: the CAD found their cone cut by the fender; revision C keeps their position (the dyn
# lane's margins were simulated with it) and requires a sight window
bow_note_add = (". Revision C: the fender needs a sight window for the sensor's 25 deg cone (cad/cliff.py on the revision C trial "
                "model found 112.7 mm3 of fender inside the cone in every pose); the position is kept because every revision C edge "
                "margin was simulated with it")
for side in ("left", "right"):
    p = "sensors[name=cliff_bow_%s].note" % side
    put(p, cur(p) + bow_note_add, "Merge: mech lane cliff study vs dyn lane sensor positions: keep the simulated position, open the fender",
        "merge R-7 (mech cliff study x D-1)")
for side in ("left",):  # the right stern note says "Mirror of the left"
    p = "sensors[name=cliff_stern_%s].note" % side
    repl(p, "18 mm behind", "18 mm (seated; 15.2 standing, 13.1 tall: stability.sensor_lead_mm) behind",
         "Merge: the dyn lane restated the stern lead per pose", "merge R-11 (D-3)")

# ---- R-11: text that still describes revision B speeds, sensor count, speaker size or head width
put("sensors[name=depth_8x8].use", "Confirms floor ahead before speed may exceed %s m/s (up to %s); obstacles" % (g(fwd), g(conf)),
    "Revision C forward caps (D-2)", "merge R-11 (D-2)")
put("stability.sensor_lead_note",
    "The 40 mm bow lead (38.5 recomputed by budgets.py) covers the stop from %s m/s with the worst-case 45 ms edge-to-brake time and the 25 deg "
    "cone assumed in revision C (simulated, stability.edge_stop_margin_mm); revision B's 0.20 m/s left 9.4 mm with that cone, and 0.35 m/s "
    "(revision A's floor-confirmed cap) simulated at -1 to -5 mm even with a thin ray" % g(fwd),
    "Revision C forward cap and beam assumption (D-2, D-4 in DYN.md)", "merge R-11 (D-2)")
put("body_tools[name=go].args.distance_cm", "-%d..100 (negative = back along the straight path just driven only, safety_limits.wheels.reverse_rule)" % (allow // 10),
    "Revision C reverse rule: reverse only by retracing, at most 200 mm", "merge R-11 (D-3)")
put("body_tools[name=go].limits",
    "%s m/s (%s m/s only while the depth sensor confirms 300 mm of floor ahead, safety_limits.wheels.floor_confirmation); turning while moving at most "
    "%s deg/s with the outer wheel at the cap (safety_limits.wheels.arc_rule); turn on the spot at most %s deg/s; slope mode from %s deg (%s m/s, "
    "%s deg/s); reverse %s m/s only back along the path just driven (REVERSE_NOT_RETRACE otherwise); 1.0 m per call; runs under a 2 s lease that "
    "only bodyd can renew; returns the distance covered and why it stopped; refused while seated or tall ('posture stand first')"
    % (g(fwd), g(conf), g(arc_yaw), g(yaw), g(SM["threshold_deg"]), g(SM["speed_m_s"]), g(SM["turn_on_the_spot_yaw_deg_s"]), g(rev)),
    "Revision C wheel limits (D-2 to D-7); wheels move only standing (D-6)", "merge R-11 (D-2..D-7)")
repl("risks[5].fallback", "Default stays 0.20 m/s", "Default stays %s m/s" % g(fwd), "Revision C forward cap", "merge R-11 (D-2)")
repl("risks[5].fallback", "about 55 mm inboard", "about %s mm inboard" % g(round(spec["stability"]["com_inboard_of_wheel_line_mm"])),
     "Derived figure (com_inboard_of_wheel_line_mm, budgets.py) changed with the mass roll-up", "merge R-11 (derived)")
repl("decision_log[7].chosen", "(65 deg/s in revision B,", "(65 deg/s in revision B, %s in revision C with a side pair on outriggers,"
     % g(yaw), "History line updated with the revision C cap", "merge R-11 (D-1, D-5)")
put("audit.still_open[4]", cur("audit.still_open[4]") + "; revision C lowers it to %s m/s (forward cap %s) after the 25 deg cone was assumed (DYN.md D-2)" % (g(conf), g(fwd)),
    "Revision C caps", "merge R-11 (D-2)")
BG = "actuators[2].bench_gate_requirements"
assert "hub" in spec["actuators"][2]["model"].lower(), spec["actuators"][2]["model"]
rpm = spec["torque_checks"]["wheels"]["speed_needed_rpm_at_top_speed"]
repl(BG + ".low_voltage_test", "only if 0.25 m/s (66 rpm) holds", "only if %s m/s (%s rpm, revision C floor-confirmed cap; revision B 0.25 m/s, 66 rpm) holds" % (g(conf), g(rpm)),
     "The boost-removal test follows the floor-confirmed cap, which revision C lowers to 0.18 m/s", "merge R-11 (D-2)")
repl(BG + ".noise_test", "gliding at 0.20 m/s", "gliding at %s m/s (the revision C forward cap)" % g(fwd), "Revision C forward cap", "merge R-11 (D-2)")
repl("undercarriages.glide.summary", "four cliff sensors", "six cliff sensors (two on side outriggers)", "Revision C adds the side pair", "merge R-11 (D-1)")
repl("electronics.buses[bus=Keel I2C].devices", "four cliff sensors", "six cliff sensors", "Revision C adds the side pair", "merge R-11 (D-1)")
repl("plan.weeks[6].body", "at three speeds",
     "at three speeds; bench gates of revision C: edge-to-brake time and where each cliff sensor type first reports a drop (safety_limits.cliff.beam.bench_gate), which also enables the no-allowance back-off",
     "Revision C bench gates belong to the week-7 edge programme", "merge R-11 (D-1, D-3)")
repl("landmarks[10].note", "(about 114 across the eyes)", "(%s across the eyes, measured on the revision C CAD by tools/headwidth.py)" % g(spec["envelope_mm"]["notes"]["head_width_across_eye_bezels"]),
     "P10 follow-on the mech lane left for the editor", "merge R-10 (P10)")
repl("bom_prototype[5].item", "Speaker 40 mm 4 ohm 5 W", "Speaker 36 mm 4 ohm 3 to 5 W, 15 mm deep or less", "P2 smaller driver (price unchanged, not re-quoted)", "merge R-10 (P2)")
repl("bom_production_estimate.lines[3].line", "Speaker, 40 mm,", "Speaker, 36 mm,", "P2 smaller driver (price unchanged, not re-quoted)", "merge R-10 (P2)")
repl("judges_findings_resolved[3].fix", "40 mm driver in a 60 cc sealed chamber", "40 mm driver (36 mm since revision C) in a 60 cc sealed chamber",
     "P2 history note", "merge R-10 (P2)")
repl("decision_log[5].chosen", "40 mm driver in 60 cc", "40 mm driver in 60 cc (36 mm since revision C, P2)", "P2 history note", "merge R-10 (P2)")
repl("envelope_mm.notes.height_basis", "Measured in the revision B CAD",
     "Measured in the revision B CAD (the revision C trial build agrees within 0.4 mm: sitting 308.8, standing 315.6, tall 318.1, mech lane check.py)",
     "Heights not changed by revision C; recorded where the check came from", "merge R-12 (MECH.md)")

# ---- R-12: derived energies follow the design mass (budgets.py recomputes them; formulas m g h and m v^2/2)
m = spec["mass_rollup_g"]["design_mass"] / 1000.0
fe = round(m * 9.81 * 0.75, 1)
fe_old = cur('stability["fall_energy_from_0.75m_desk_J"]')
put('stability["fall_energy_from_0.75m_desk_J"]', fe, "Derived: design mass x g x 0.75 m with the revision C design mass", "merge R-12, derived")
repl("risks[5].risk", "%s J" % g(fe_old), "%s J" % g(fe), "Derived fall energy (the text lane quoted 18.4 at 2505 g)", "merge R-12 (text P19 x mass)")
ke = dict(cur("stability.kinetic_energy_J"))
for k in list(ke) + ["%.2f" % fwd, "%.2f" % conf]:
    v = float(k)
    ke[k] = round(0.5 * m * v * v, 3)
put("stability.kinetic_energy_J", ke, "Derived: m v^2 / 2 at the design mass; adds the revision C caps 0.15 and 0.18 m/s", "merge R-12, derived")

# ---- R-15: what revision C asks of the founder, as dated open decisions (FOUNDER_DECISIONS_REVC.md)
for txt, src in [
    ("Revision C keel bolt pattern (keel_interface.mechanical.bolt_pattern_mm, a hard limit): approve moving the two front screws inboard to (+40, +/-8) so all four can be driven from below; "
     "Wade prototype parts must be drilled on the new pattern. [Decide by week 3 (before the keel plates are cut in week 4). Owner: founder, with the lead.]", "P1"),
    ("Revision C driving limits: accept %s m/s forward (%s with the floor confirmed), %s deg/s turning on the spot, arcs at %s deg/s, reverse only back along the path just driven, and no driving in the tall pose, "
     "all of which the simulated desk-edge margins need with the assumed sensor beam; the week-7 bench may allow faster figures. [Decide by week 6 (first glide). Owner: founder.]"
     % (g(fwd), g(conf), g(yaw), g(arc_yaw)), "D-2 to D-6"),
    ("Revision C side cliff sensors on outriggers: accept a robot %d mm wide over the brackets (176 mm shell), USD 16 more in the prototype and about 7 g, or keep 176 mm and accept that edges met nearly parallel are not covered. "
     "[Decide by week 6 (fenders and sensors are fitted). Owner: founder.]" % spec["envelope_mm"]["width"], "D-1"),
    ("Revision C speaker: accept a 36 mm driver (was 40 mm; somewhat less loudness and bass) so the head can nod its full range, or keep 40 mm and narrow head pitch to about -20/+22 degrees (seven expressions change). "
     "[Decide by week 3 (head v1). Owner: founder, with the audio owner.]", "P2"),
    ("Week-12 desk-edge film: the robot backs away by itself only along ground it has just driven; backing off after being set down with its nose already over an edge stays off until the week-7 bench passes. "
     "Accept filming it set down at or just short of the edge. [Decide by week 7. Owner: founder.]", "D-3 (DYN.md)"),
]:
    add("open_decisions[+]", txt, "A decision revision C asks of the founder (merge lane)", "merge R-15 (" + src + ")")

# ---- R-13: revision label and date
put("revision", "C (candidate, not adopted: mechanical P1-P10, motion safety D-1 to D-8, text sweep; built by the merge lane on revision B)",
    "Revision label", "merge")
put("date", "2026-12-04", "Date of the candidate", "merge")

json.dump(ops, open(sys.argv[2], "w"), indent=2, ensure_ascii=False)
print("wrote %d operations to %s" % (len(ops), sys.argv[2]))
