"""Write design/rev-b/MASTER_SPEC.md from design/MASTER_SPEC.md (revision A) and design/rev-b/spec.json.

Every table that mirrors spec.json is rebuilt from it; prose that states a changed figure is replaced
sentence by sentence (each replacement must match exactly once, or the script stops); a short
"Revision B" section goes at the top; model names are scrubbed as in spec.json.

    python3 tools/make_master.py          (from design/rev-b)
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REVB = os.path.dirname(HERE)
SRC = os.path.join(REVB, "..", "MASTER_SPEC.md")
OUT = os.path.join(REVB, "MASTER_SPEC.md")
sys.path.insert(0, HERE)
import apply_part2  # noqa: E402  (scrub)

S = json.load(open(os.path.join(REVB, "spec.json")))
W = S["undercarriages"]["wade"]
SL = S["safety_limits"]
ST = S["stability"]
TC = S["torque_checks"]
MR = S["mass_rollup_g"]
md = open(SRC, encoding="utf-8").read()


def g(v):
    return "%g" % v if isinstance(v, (int, float)) else str(v)


def vec(v):
    return "(%s)" % ", ".join(g(x) for x in v)


def box(b):
    return " x ".join(g(x) for x in b)


def cell(s):
    return str(s).replace("|", "/").replace("\n", " ")


def row(*c):
    return "| " + " | ".join(cell(x) for x in c) + " |"


def regen(header, rows, after=None):
    """Replace the body rows of the markdown table whose header line starts with `header`
    (the first one after the text `after`, if given)."""
    global md
    start = md.index(after) if after else 0
    i = md.index("\n" + header, start) + 1
    lines = md[i:].split("\n")
    assert lines[1].startswith("|---"), header
    n = 2
    while n < len(lines) and lines[n].startswith("|"):
        n += 1
    md = md[:i] + "\n".join(lines[:2] + rows + lines[n:])


def rep(old, new, count=1):
    global md
    k = md.count(old)
    if k != count:
        raise SystemExit("replacement matched %d times (expected %d): %r" % (k, count, old[:90]))
    md = md.replace(old, new)


def rng(r):
    return "continuous" if r is None else "%s to %s" % (g(r[0]), g(r[1]))


# ------------------------------------------------------------------------------------------- tables from spec
E = S["envelope_mm"]
EN = E["notes"]
regen("| Dimension (default robot) |", [
    row("Height sitting, crest up (envelope)", g(E["height"])),
    row("Height sitting, crest flat", g(EN["height_sitting_crest_flat"])),
    row("Height standing, crest up", g(EN["height_standing_crest_up"])),
    row("Height in the tall pose, crest up", g(EN["height_tall_pose_crest_up"])),
    row("Width over the fenders (envelope)", g(E["width"])),
    row("Depth, bill tip to tail tip (envelope)", g(E["depth"])),
    row("Wheelbase standing / track", "%s / %s" % (g(ST["wheelbase_mm"]), g(ST["track_mm"]))),
    row("Swept circle when turning on the spot (about the axle midpoint)", g(EN["turning_circle_diameter_about_axle_midpoint"])),
])
regen("| Feature | x | y | z |", [row(l["feature"], l["x"], l["y"], l["z"], l["note"]) for l in S["landmarks"]])
regen("| Sensor | Part | Position", [row(s["name"], s["part"], vec(s["position_mm"]), s["read_by"], s["use"], s.get("note", "")) for s in S["sensors"]])
regen("| Display | Part |", [row(d["name"], d["part"] + ("; " + d["axis"] if d.get("axis") else ""), vec(d["position_mm"]), d["render"]) for d in S["displays"]])
regen("| Item | Position (x, y, z) | Note |", [row(c["item"], vec(c["position_mm"]), c["note"]) for c in S["controls_and_ports"]])
regen("| Crest | Camera | Microphones |", [row(c["position"], c["camera"], c["microphones"], c["indicators"]) for c in S["privacy_crest"]])
regen("| State | Eyes | Posture | Sound | Light |", [row(x["state"], x["eyes"], x["posture"], x["sound"], x["light"]) for x in S["expression"]])


def joint_note(j):
    return "; ".join(x for x in (j.get("zero"), j.get("note")) if x)


regen("| Joint | Assembly | Parent > child |", [
    row(j["name"], j["assembly"], "%s > %s" % (j["parent"], j["child"]), vec(j["axis"]), vec(j["origin_mm"]), rng(j.get("range_deg")),
        j["actuator"], g(j["required_peak_torque_Nm"]), g(j["required_continuous_torque_Nm"]), joint_note(j)) for j in S["joints"]])


def act_rows(acts):
    out = []
    for a in acts:
        stall = g(a["stall_torque_Nm"]) + (" (assumed)" if "hub motor" in a["model"] else "")
        out.append(row(a["model"], a["qty"], ", ".join(a["used_at"]), stall, g(a["rated_torque_Nm"]), g(a["voltage_V"]), g(a["mass_g"]),
                       g(a["unit_usd"]), "yes" if a["verified"] else "no", a["verification_note"]))
    return out


regen("| Model | Qty | Used at |", act_rows(S["actuators"]), after="### 6.2 Actuators")
regen("| Link | Length or size (mm) |", [row(l["link"], l["size_mm"], g(l["mass_g"]), l["contents"]) for l in S["links"]])
regen("| Part | Assembly | Role |", [row(p["name"], p["assembly"], p["role"], p["material"], box(p["bbox_mm"]), vec(p["position_mm"]), g(p["mass_g"])) for p in S["parts"]])
roll = MR["rollup"]
regen("| Group | Mass (g) |", [
    row("Head", MR["head"], "%.1f%%" % (100 * MR["head"] / roll)), row("Neck", MR["neck"], "%.1f%%" % (100 * MR["neck"] / roll)),
    row("Torso", MR["torso"], "%.1f%%" % (100 * MR["torso"] / roll)), row("**The duck core**", "**%d**" % MR["core"], "%.1f%%" % (100 * MR["core"] / roll)),
    row("Glide undercarriage (with battery)", MR["glide"], "%.1f%%" % (100 * MR["glide"] / roll)), row("**Roll-up**", "**%d**" % roll, ""),
    row("Contingency %d%%" % round(100 * MR["contingency_fraction"]), MR["design_mass"] - roll, ""),
    row("**Design mass (mass_g_target)**", "**%d**" % MR["design_mass"], ""), row("Hard cap", MR["hard_cap"], "")])


def force_cell(c):
    if c.get("impact_force_N"):
        return "%s held; %s impact" % (g(c["force_N"]), g(c["impact_force_N"]))
    return g(c["force_N"])


regen("| Where | Limit | Lever (mm) | Force (N) |", [row(c["where"], c["limit"], "-" if c["lever_mm"] is None else g(c["lever_mm"]), force_cell(c)) for c in S["contact_forces_N"]])
regen("| Joint | Parent > child | Axis |", [
    row(j["name"], "%s > %s" % (j["parent"], j["child"]), vec(j["axis"]), vec(j["origin_mm"]), rng(j["range_deg"]), j["actuator"],
        g(j["required_peak_torque_Nm"]), g(j["required_continuous_torque_Nm"]), joint_note(j)) for j in W["joints"]])
regen("| Part | Role | Material | Box (mm) |", [row(p["name"], p["role"], p["material"], box(p["bbox_mm"]), vec(p["position_mm"]), g(p["mass_g"])) for p in W["parts"]])
WM = W["mass_g"]
regen("| Line | g |", [
    row("Wade kit (with S pack)", g(WM["kit"])), row("Duck core", g(WM["duck_core"])), row("**Roll-up with the duck**", "**%s**" % g(WM["rollup_with_duck"])),
    row("Contingency %d%%" % round(100 * WM["contingency_fraction"]), g(WM["design_mass_with_duck"] - WM["rollup_with_duck"])),
    row("**Design mass with the duck**", "**%d**" % WM["design_mass_with_duck"]), row("Hard cap", g(WM["hard_cap_with_duck"]))])


def tool_args(a):
    return "; ".join("%s: %s" % (k, str(v).replace(" | ", " / ")) for k, v in a.items()) or "none"


regen("| Tool | What it does | Arguments | Limits |", [row("`%s`" % t["name"], t["description"], tool_args(t["args"]), t["limits"]) for t in S["body_tools"]])

# safety-limit table (10.3), from safety_limits
W_ = SL["wheels"]
CL = SL["cliff"]
BH = SL["brain_heartbeat"]
BA = SL["battery"]
KN = SL["knock"]
SLO = SL["slope"]
TQ = SL["torque"]
TMP = SL["servo_temperature_C"]
regen("| Limit | Value | Action |", [
    row("Joint range", "Joint table less 2 degrees", "Clamp"),
    row("Joint speed (deg/s)", ", ".join("%s %s" % (k, g(v)) for k, v in SL["joint_speed_deg_s"].items()) +
        "; commanded sit, stand and tall move the hips at %s deg/s, reflex sits at %s deg/s" % (g(SL["posture"]["posture_rate_deg_s"]), g(SL["posture"]["reflex_sit_rate_deg_s"])), "Clamp"),
    row("Torque", "Neck STS3215 at %d%% of stall; hips %d%% standing and %d%% retracting; XL330 at %s A" % (
        100 * TQ["neck_STS3215_fraction_of_stall"], 100 * TQ["hips_standing_fraction"], 100 * TQ["hips_retracting_fraction"], g(TQ["XL330_current_A"])),
        "Clamp; stall for %d ms means limp" % TQ["stall_ms_to_limp"]),
    row("Servo temperature", "%d C / %d C / %d C (%d C hysteresis); hub motors: %s" % (TMP["slow"], TMP["sit"], TMP["cut"], TMP["hysteresis_C"], TMP["hub_motors"]),
        "Slow (speed caps x %s) / sit and say so / cut that servo" % g(TMP["slow_factor"])),
    row("Wheel speed, acceleration, yaw", "%s m/s (%s m/s with %d mm of floor confirmed by the depth sensor, see below); reverse %s m/s; %s m/s2; %s deg/s" % (
        g(W_["speed_m_s"]), g(W_["speed_floor_confirmed_m_s"]), W_["floor_confirm_mm"], g(W_["reverse_m_s"]), g(W_["accel_m_s2"]), g(W_["yaw_rate_deg_s"])), "Clamp"),
    row("Floor confirmation", W_["floor_confirmation"]["rule"], "Drop to %s m/s at the brake rate" % g(W_["speed_m_s"])),
    row("Braking", W_["brake_rule"], "Step for emergency stops; ramp over %s s for planned stops" % g(W_["planned_stop_ramp_s"])),
    row("Travel per command", "%s m" % g(W_["travel_per_command_m"]), "Stop, wait"),
    row("Command expiry", "Spine frames %d ms; bodyd lease %d s, renewable by bodyd local behaviours only" % (SL["command_expiry"]["spine_frame_ms"], SL["command_expiry"]["bodyd_lease_s"]), "Stop"),
    row("Cliff", CL["trigger"] + ". Sampled every %d ms, %d ms latency, %d ms reaction: %d ms worst case from edge to brake" % (
        CL["sensor_sample_period_ms"], CL["sensor_latency_ms"], CL["reaction_ms"], CL["worst_case_edge_to_brake_ms"]), CL["action"] + ". " + CL["no_reading"]),
    row("Tilt", SL["tilt"], "Stop, sit"),
    row("Slope", SLO["rule"], "Stop, sit, refuse travel"),
    row("Free fall, pick-up, held", SL["free_fall_or_pick_up"], "Wheels off, neck soft, hips hold"),
    row("Hand on the back", "Back touch zone", SL["hand_on_back"]),
    row("Brain heartbeat lost", "%d ms of silence (heartbeat %d Hz). %s" % (BH["lost_ms"], BH["heartbeat_hz"], BH["jitter_rule"]), BH["action"] +
        " (budget %d of %d ms)" % (BH["sit_budget_ms"]["total"], BH["sit_budget_ms"]["deadline"])),
    row("Battery", "%d%%, or %s V under load, for %s s; %s" % (BA["sit_and_dock_only_percent"], g(BA["sit_under_load_V"]), g(BA["persistence_s"]), BA["low_release"]),
        "Sit; only go to the pad is accepted. Rails off at %s V; pack protection at %s V" % (g(BA["rails_off_V"]), g(BA["pack_protection_V"]))),
    row("Knock", "Held force at most %s N, impact at most %s N. %s" % (g(KN["held_force_max_N"]), g(KN["impact_force_max_N"]), KN["profile"]), KN["surface_rule"]),
    row("Unknown body", SL["unknown_body"], "MOTOR_ENABLE stays low"),
    row("Stop button", "Hardware", SL["stop_button"]),
    row("Battery hatch", "Hatch switch", SL["hatch_switch"]),
    row("Idle", SL["idle_rule"], "Sit"),
    row("Firmware update", "", SL["firmware_update"]),
])

# ------------------------------------------------------------------------------------------- prose
CM = S["centre_of_mass_mm"]
H = TC["hips"]
rep("Version 1.1, 2026-12-01 (audited).", "Version 1.2, revision B, %s (revision A was 1.1, 2026-12-01)." % S["date"])
rep("| Size, sitting (reference pose) | 300 mm tall with the crest up (286 mm crest flat), 176 mm wide, 262 mm long |",
    "| Size, sitting (reference pose) | %s mm tall with the crest up (%s mm crest flat), 176 mm wide, 262 mm long |" % (g(E["height"]), g(EN["height_sitting_crest_flat"])))
rep("| Mass | 2540 g design (2392 g roll-up plus 6%); hard cap 2750 g |",
    "| Mass | %d g design (%d g roll-up plus 6%%); hard cap %d g |" % (MR["design_mass"], roll, MR["hard_cap"]))
rep("2660 g with the duck fitted", "%d g with the duck fitted" % WM["design_mass_with_duck"])
rep("| Head | -28 to +92 |", "| Head | -38 to +92 |") if "| Head | -28 to +92 |" in md else None
rep("Hip arm angles: -10.1 degrees seated (servo off, the wheel rests on the surface under its own weight), 13.5 degrees standing, 35 degrees in the tall pose.",
    "Hip arm angles: -10.1 degrees seated (servo off, the wheel rests on the surface under its own weight), 13.5 degrees standing, 33 degrees in the tall pose (2 degrees inside the 35 degree stop, so the spine clamp does not cut it).")
rep("The STS3215 torque is taken as proportional to supply voltage (estimate): 2.94 N-m at 12.0 V, 2.65 at the pack's nominal 10.8 V, 2.35 at 9.6 V.",
    "The STS3215 torque is taken as proportional to supply voltage (estimate): 2.94 N-m at 12.0 V, 2.65 at the pack's nominal 10.8 V, 2.35 at 9.6 V.\n\n"
    "Hub motor: the budgets keep the conservative assumed figures (0.25 N-m peak, 0.2 N-m rated, 210 rpm) until the bench gate; the listings in research brief 06 give 0.25 N-m rated, 0.85 N-m locked rotor and 260 g, and the heavier listed mass is in the roll-up. The bench gate adds a low-voltage run (9.0, 10.8 and 12.6 V without the boost stage) and a noise measurement (at most 35 dB(A) at 1 m gliding at 0.20 m/s).")
rep("Centre of mass from the parts table (estimate): sitting (12.7, -0.4, 80.7), standing (5.3, -0.4, 89.7). The duck core alone has its centre of mass 97.5 mm above the keel plane. The head is 10.5% of design mass.",
    "Centre of mass from the parts table (estimate): sitting (%s, %s, %s), standing (%s, %s, %s). The duck core alone has its centre of mass %s mm above the keel plane. The head is %.1f%% of design mass." % (
        tuple(g(v) for v in CM["sitting"]) + tuple(g(v) for v in CM["standing"]) + (g(CM["core_height_above_keel_plane"]), 100 * MR["head_share_of_design_mass"])))
rep("all checks below use the design mass of 2.54 kg, with the 2.75 kg cap where stated.", "all checks below use the design mass of %.3f kg, with the 2.75 kg cap where stated." % (MR["design_mass"] / 1000))
rep("In the neutral S-pose the head sits almost over the collar and the holding torque is about 0.01 N-m, so the neck holds cool and quiet",
    "In the neutral S-pose (N1 -13.3, N2 +25.3) the head sits almost over the collar and the holding torque is about %s N-m (simulated 0.032), so the neck holds cool and quiet" % g(TC["N1"]["neutral_pose_Nm"]))
rep("**Hips, standing.** The wheels carry 66.0% of 24.92 N, so 8.22 N per wheel. Lever 47.7 mm: 8.22 x 0.0477 = **0.392 N-m** static (15% of stall), 0.784 N-m with a factor of 2 for waddle and bumps. With the 60% cap the servo gives 1.59 N-m at 10.8 V: margin **4.05 times static, 2.03 times dynamic** (1.8 at 9.6 V; 1.87 at the 2.75 kg cap). It sits after 20 s without motion, so the hips never hold for long.",
    "**Hips, standing.** Each wheel carries %s N at the design mass. The hub motor hangs on the swing arm, so its weight does not load the hip servo: (wheel load less the hub-motor weight) x the 47.7 mm horizontal lever, less half the arm's weight x the lever, = **%s N-m** static (%d%% of stall; revision A's 0.392 multiplied the whole contact load by the lever; the simulation gives 0.229). %s N-m with a factor of 2 for bumps. With the 60%% cap the servo gives 1.59 N-m at 10.8 V: margin **%s times static, %s times dynamic** (%s at 9.6 V; %s N-m static at the 2.75 kg cap). "
    "Dynamics set the hip speed, not statics: sitting, standing and going tall at the hard-cap mass, the servo command (which includes the motor's own speed-dependent drag, unverified) peaked at 1.71 N-m at 90 deg/s, over the 60%% cap at 10.2 V (1.50 N-m), and at **%s N-m at 60 deg/s**, under the cap at 9.6 V (1.41 N-m). So the hip speed cap is **60 deg/s**; commanded posture moves run at %s deg/s (0.8 s) and reflex sits at %s deg/s (0.96 s from tall in simulation). Peak output torque at the cap %s N-m. It sits after 20 s without motion, so the hips never hold for long." % (
        g(H["wheel_load_N"]), "%.3f" % H["static_Nm"], round(100 * H["share_of_stall_standing"]), g(H["dynamic_x2_Nm"]), g(H["margin_static_after_cap_10.8V"]),
        g(H["margin_dynamic_after_cap_10.8V"]), g(H["margin_dynamic_after_cap_9.6V"]), g(H["static_at_cap_mass_Nm"]),
        g(H["dynamic_simulated"]["peak_command_Nm_at_speed_cap"]), g(SL["posture"]["posture_rate_deg_s"]), g(SL["posture"]["reflex_sit_rate_deg_s"]),
        g(H["dynamic_simulated"]["peak_output_Nm_at_speed_cap"])))
rep("- Speed for 0.35 m/s: 92.8 rpm", "- Speed for the 0.25 m/s top speed: %s rpm" % g(TC["wheels"]["speed_needed_rpm_at_top_speed"]))
rep("at least 0.1 N-m continuous (1.33 times the worst case), at least 0.25 N-m for 2 s, at least 120 rpm, at most 260 g, at most 35 dBA at 1 m at 0.2 m/s",
    "at least 0.1 N-m continuous (1.33 times the worst case), at least 0.25 N-m for 2 s, at least 120 rpm, at most 260 g, at most 35 dBA at 1 m at 0.2 m/s; plus a run at 9.0, 10.8 and 12.6 V without the boost stage")
rep("- Stand pose: body pitched 7 degrees chest-up about the tail wheel (13.3 degrees in the tall pose); the collar rises 16.1 mm (29.3 mm tall).",
    "- Stand pose: body pitched 7 degrees chest-up about the tail wheel (%s degrees in the tall pose at hip 33); the collar rises %s mm (%s mm tall)." % (
        g(ST["tall_pitch_deg"]), g(ST["rise_at_collar_mm"]["stand"]), g(ST["rise_at_collar_mm"]["tall"])))
rep("(the skeg behind it is raked and keeps 15 mm or more in every pose)", "(the skeg behind it is raked; its measured clearance in each pose is in the parts table entry for stern_skeg)")
rep("- Braking: the robot would pitch onto its bow at 5.98 m/s2; firmware brakes at 2.0 m/s2, a margin of 2.99 times",
    "- Braking: raised slowly, the robot would pitch at 5.98 m/s2 (closed form; 5.63 simulated), a margin of %s times over the 2.0 m/s2 brake. Applied as a step, as every emergency stop is, the compliant hips and neck overshoot and the tail wheel lifts at %s m/s2 in the worst simulated case (tall pose; 5.0 standing at design and hard-cap mass): the stated margin is **%s times** (rule: at least %s). Planned stops ramp the brake rate over %s s; emergency stops use the step" % (
        g(ST["brake_margin_quasi_static"]), g(ST["pitch_over_step_m_s2"]), g(ST["brake_margin"]), g(ST["brake_margin_min_rule"]), g(W_["planned_stop_ramp_s"])))
rep("- Side tip, static: 25.5 degrees standing, 22.3 degrees sitting on the pads (then a wheel or the hull edge takes over), 22.6 degrees in the tall pose.",
    "- Side tip, static: %s degrees standing, %s degrees sitting on the pads (then a wheel or the hull edge takes over), %s degrees in the tall pose." % (
        ST["side_tip_standing_deg"], ST["side_tip_sitting_deg"], ST["side_tip_tall_deg"]))
rep("Support is taken at the contact centres with the tail wheel as a point, the conservative reading",
    "Support is taken at the contact centres with the tail wheel as a point, the conservative reading\n"
    "- Slopes: on a simulated tilt table the first failure is not a tip but a slide: with floor friction 0.5 the uphill tyre unloads and slides and the robot yaws downhill about the omni tail wheel from %.1f degrees (tall pose, side slope). The spine stops and sits above **%d degrees** held for 0.5 s (a factor of 2); the day-one rating stays 5 degrees" % (
        SLO["first_failure_simulated_deg"], SLO["stop_and_sit_deg"]))
rep("- Kinetic energy: 0.051 J at 0.20 m/s, 0.156 J at 0.35 m/s. A fall from a 0.75 m desk would be 18.7 J",
    "- Kinetic energy: %s J at 0.20 m/s, %s J at the 0.25 m/s top speed (%s J at revision A's 0.35 m/s). A fall from a 0.75 m desk would be %s J" % (
        g(ST["kinetic_energy_J"]["0.20"]), g(ST["kinetic_energy_J"]["0.25"]), g(ST["kinetic_energy_J"]["0.35"]), g(ST["fall_energy_from_0.75m_desk_J"])))
rep("- Stopping distance with 20 ms reaction: 14.0 mm from 0.20 m/s; 37.6 mm from 0.35 m/s; 4.5 mm from 0.10 m/s in reverse",
    "- Stopping distance with the worst-case %d ms from edge to brake (revision A used 20 ms): %s mm from 0.20 m/s; %s mm from 0.25 m/s; %s mm from 0.05 m/s in reverse (revision A's 0.35 m/s: %s mm; 0.10 m/s reverse: %s mm)" % (
        SL["cliff"]["worst_case_edge_to_brake_ms"], g(ST["stop_distance_mm"]["forward_0.20"]), g(ST["stop_distance_mm"]["forward_0.25"]), g(ST["stop_distance_mm"]["reverse_0.05"]),
        g(ST["stop_distance_mm"]["forward_0.35"]), g(ST["stop_distance_mm"]["reverse_0.10"])))
rep("- Stern cliff sensors sit 18 mm behind and 28 mm outboard of the tail wheel contact. Turning on the spot at the 90 deg/s cap swings the tail at 0.251 m/s and stops it in 20.8 mm, inside the 28 mm lead",
    "- Stern cliff sensors sit 18 mm behind and 28 mm outboard of the tail wheel contact. Turning on the spot at the %s deg/s cap swings the tail at %s m/s and stops it in %s mm with the %d ms worst case, leaving %s mm of the 28 mm lead (rule at least 10 mm, as reversing). Revision A's 90 deg/s cap would leave under 1 mm with that timing, so the yaw cap is %s deg/s (closed form, conservative). Simulated turns on the spot beside a desk edge leave at least %s mm at %s deg/s and %s mm at 90 deg/s" % (
        g(SL["wheels"]["yaw_rate_deg_s"]), g(ST["tail_swing_speed_m_s_at_yaw_cap"]), g(ST["stop_distance_mm"]["tail_swing_at_yaw_cap"]), SL["cliff"]["worst_case_edge_to_brake_ms"],
        g(ST["tail_swing_margin_mm"]), g(SL["wheels"]["yaw_rate_deg_s"]), g(ST["tail_swing_simulated_mm"]["worst_at_yaw_cap"]), g(SL["wheels"]["yaw_rate_deg_s"]),
        g(ST["tail_swing_simulated_mm"]["worst_at_90_deg_s_revision_A"])))
EM = ST["edge_stop_margin_mm"]
rep("- Bow cliff sensors look 40 mm ahead of the wheel contact and 12 mm outboard of it, so for any forward approach angle the sensor spot reaches the edge before the wheel. At 0.20 m/s the margin is 26 mm; at 0.35 m/s only 2.4 mm, which is why that speed needs the depth sensor's view of 300 mm of floor",
    "- Bow cliff sensors look 40 mm ahead of the wheel contact and 12 mm outboard of it, so for any forward approach angle the sensor spot reaches the edge before the wheel. Edge to brake takes at most %d ms (10 ms sampling, 5 ms latency, two confirming readings, 20 ms reaction). Simulated worst case over design and hard-cap mass, tyre friction 0.5 to 1.0 and sampling phase, wheel axle to edge after the stop: **%s mm at 0.20 m/s** on the cliff sensors alone (rule at least 15; nominal %s); **%s mm at 0.25 m/s** with the depth sensor confirming 300 mm of floor (rule 15), and %s mm if the depth sensor wrongly confirms floor (single-fault rule 10); **%s mm reversing at 0.05 m/s** (rule 10). Revision A's 0.35 m/s floor-confirmed cap gave %s mm in that fault case, so the cap is 0.25 m/s; restoring 0.35 m/s would need the bow sensors about 20 mm further forward" % (
        CL["worst_case_edge_to_brake_ms"], g(EM["cliff_only_worst"]), g(EM["cliff_only_0.20_nominal"]), g(EM["depth_rule_worst"]), g(EM["depth_fault_worst"]),
        g(EM["reversing_worst"]), g(EM["depth_fault_at_0.35_worst"])))
rep("Sitting down takes 0.8 s and stops and re-stands if the hip load does not fall as expected",
    "The knock has two limits, held force (at most 8 N, simulated 6.4) and impact (at most 12 N, simulated 6.5; 8.4 with a 3x stiffer tip or light damping), met by a slow final 10 mm at N1 10 deg/s and a 4 mm Shore 30A silicone cap on the bill tip; revision A's tap at the full N1 speed simulated at 32 N, which a torque cap cannot prevent. Sitting down takes 0.8 s and stops and re-stands if the hip load does not fall as expected")
rep("- **Sit to stand:** the two hip arms swing down 23.6 degrees, the wheels take the load and the chest rises while the tail wheel stays down, so the body tips 7 degrees chest-up. 0.8 s each way.",
    "- **Sit to stand:** the two hip arms swing down 23.6 degrees (at 29.5 deg/s), the wheels take the load and the chest rises while the tail wheel stays down, so the body tips 7 degrees chest-up. 0.8 s each way; reflex sits run at 45 deg/s.")
rep("0.20 m/s by default; 0.35 m/s while the spine's own depth sensor sees 300 mm of floor ahead.",
    "0.20 m/s by default; 0.25 m/s while the spine's own depth sensor confirms 300 mm of flat floor ahead of the wheels in its last two frames; reverse 0.05 m/s.")
rep("- **Waddle and bank:** the hips move differentially by +/-5 mm, which rolls the body about +/-4 degrees once per 90 mm travelled, with a small counter-wag of the tail. In turns the body leans into the curve.",
    "- **Waddle and bank (deferred in revision B):** the hips moving differentially by +/-5 mm would roll the body about +/-4 degrees once per 90 mm travelled; the hip dynamics, brake and slope margins in revision B were not checked with it running, so it is not in the day-one scope. The tail counter-wag stays.")
rep("- **Dabble and knock (done sitting):** N1 leans to its 85 degree limit, the elbow adds about 45 degrees and the head pitches about 40 degrees down, so the soft bill tip meets the surface about 155 mm ahead of the origin (estimate, confirmed on the week-2 neck rig).",
    "- **Dabble and knock (done sitting):** the knock pose is N2 52 and H2 32 degrees, and N1 leans forward until the bill tip is 10 mm above the surface, then finds it at 10 deg/s (expressive_poses_deg.knock; the N1 stop is 75 degrees in revision B). Confirmed on the week-2 neck rig.")
rep("a phase generator for the waddle.", "a phase generator for the tail.")
rep("| Glide at 0.20 m/s, and 0.35 m/s where the depth sensor confirms 300 mm of floor; turn on the spot at up to 90 deg/s; waddle and bank |",
    "| Glide at 0.20 m/s, and 0.25 m/s where the depth sensor confirms 300 mm of floor; reverse at 0.05 m/s; turn on the spot at up to %s deg/s |" % g(SL["wheels"]["yaw_rate_deg_s"]))
rep("| Desks, tables, wood, tile, laminate, low-pile rugs up to about 8 mm pile; 5 degree slopes |",
    "| Desks, tables, wood, tile, laminate, low-pile rugs up to about 8 mm pile; 5 degree slopes (stops and sits above 7) |")
rep("| Moving bill, and a robot-triggered crest drop |", "| Moving bill, a robot-triggered crest drop, waddle and bank (deferred) |")
rep("sits, stands, glides, waddles, refuses a desk edge,", "sits, stands, glides, refuses a desk edge,")
rep("waddle and bank generator, steady-gaze loop.", "steady-gaze loop (waddle and bank deferred).")
rep("| 13 | Mass creep: 2.54 kg design against a 2.75 kg cap on wheels; 2.66 kg against 2.80 kg on legs |",
    "| 13 | Mass creep: %.3f kg design against a 2.75 kg cap on wheels; %.2f kg against 2.80 kg on legs |" % (MR["design_mass"] / 1000, WM["design_mass_with_duck"] / 1000))
rep("- At 0.35 m/s the bow cliff sensors alone cannot stop the robot at an edge; that speed depends on the depth sensor",
    "- At 0.35 m/s the bow cliff sensors alone cannot stop the robot at an edge (simulated -1.6 mm in the single-fault case); revision B caps the floor-confirmed speed at 0.25 m/s")
rep("| Tail wag at 4 Hz, +/-25 degrees; small bounce on the hips if standing |", "| Tail wag at 3 Hz, +/-20 degrees |") if "| Tail wag at 4 Hz, +/-25 degrees; small bounce on the hips if standing |" in md else None

rep("(conservative: the joint stops at 85 degrees).", "(conservative: the joint stops at 75 degrees in revision B).")
AU = S["audio"]["speaker"]
rep("driver in a 60 cc sealed chamber in the rear 30 mm of the head, firing rearward through a 30 mm perforated patch at the nape at (-26, 0, 244).",
    "driver in a %d cc sealed chamber (61.4 cc net in the revision B CAD) %s, firing rearward through a 30 mm perforated patch at the nape at %s." % (
        AU["chamber_cc"], AU["chamber"].replace("sealed, ", ""), vec(AU["grille_position_mm"])))
rep("the head is 120 mm long to give it a rear compartment.", "the head is 130 mm long (revision B) to give it a rear compartment the full width of the head.")
WE = W["envelope_with_duck_mm"]
rep("| Height with the duck, crest up: ready stance / walking carriage (neck lowered) | 456 / 406 (crest flat: 442 / 392) |",
    "| Height with the duck, crest up: ready stance / walking carriage (neck lowered) | %s / %s (crest flat: %s / %s; the Wade envelope was not rebuilt in revision B) |" % (
        g(WE["height_ready_stance"]), g(WE["height_walking_carriage"]), g(WE["height_ready_stance_crest_flat"]), g(WE["height_walking_carriage_crest_flat"])))
rep("the kit is 2.66 kg, above the 2.1 kg", "the kit with the duck is %.2f kg, above the 2.1 kg" % (WM["design_mass_with_duck"] / 1000))
rep("5. Wade mass: accept 2.66 kg with six", "5. Wade mass: accept %.2f kg with six" % (WM["design_mass_with_duck"] / 1000))
rep("- m x g x l = 2.66 x 9.81 x 0.065 = 1.696 N-m", "- m x g x l = 2.66 x 9.81 x 0.065 = 1.696 N-m (revision A's 2.66 kg is kept here; revision B's 2.64 kg makes every figure below about 1% more favourable)")

TW = TC["wheels"]
rep("- Hard floor, accelerating at 0.6 m/s2 with 3% rolling resistance: **0.041 N-m**", "- Hard floor, accelerating at 0.6 m/s2 with 3%% rolling resistance: **%.3f N-m**" % TW["hard_floor_accel_Nm"])
rep("- Low rug at 8% rolling resistance on a 5 degree slope: **0.075 N-m**", "- Low rug at 8%% rolling resistance on a 5 degree slope: **%.3f N-m**" % TW["rug_plus_5deg_ramp_Nm"])
rep("- Emergency braking at 2.0 m/s2: 0.091 N-m", "- Emergency braking at 2.0 m/s2: %.3f N-m" % TW["emergency_brake_Nm"])
rep("the rated torque is 2.67 times the worst continuous case and 4.89 times the hard-floor case",
    "the rated torque is %s times the worst continuous case and %s times the hard-floor case" % (g(TW["margin_rated_over_worst_continuous"]), g(TW["margin_rated_over_hard_floor"])))
rep("at least 0.1 N-m continuous (1.33 times the worst case)", "at least 0.1 N-m continuous (%s times the worst case)" % g(TW["bench_gate"]["margin_gate_continuous_over_worst"]))
rep("the tail wheel (radius 24 mm, load 8.48 N)", "the tail wheel (radius 24 mm, load %s N)" % g(TW["tail_load_N"]))
regen("| Edge (mm) | Drive torque per wheel (N-m) |", [row(r["height_mm"], "%.3f" % r["drive_torque_per_wheel_Nm"], "%.2f" % r["friction_needed_at_edge"],
                                                      g(r["tail_pull_force_N"]), g(r["traction_available_N"])) for r in TW["step_table"]])

# ------------------------------------------------------------------------------------------- after the audit (CHANGES.md AF rows)
rep("yaw rate capped at 90 deg/s |", "yaw rate capped at 90 deg/s (65 deg/s in revision B, so the stern pair stops the tail swing with the 45 ms worst-case timing) |")
rep("- Head packaging is checked as boxes only: neck sweep through +/-45 degrees of pitch and a rear-firing speaker need CAD and the week-3 and week-4 gates; the chest audio module remains the fallback",
    "- " + S["audit"]["still_open"][2])
rep("The kit is never pre-sold and legs are not mentioned in public until gate GL5 is passed.",
    "The kit is never pre-sold and legs are not mentioned in public until gate GL5 is passed. This rule takes precedence over the week-12 film: the leg segment stays internal unless the founder decides otherwise (open decision 1).")
rep("- Slopes: on a simulated tilt table", "- Slopes (factor of 2 at floor friction 0.5 and above; %s degrees at friction 0.4 and %s at 0.3, so 1.7 and 1.4 times the rule; simulated only): on a simulated tilt table" % (
    g(SL["slope"]["first_failure_by_friction_deg"]["0.4"]), g(SL["slope"]["first_failure_by_friction_deg"]["0.3"])))
_KO = SL.get("neck_head_keepout")
if _KO:
    rep("Accepts intent frames with an expiry of at most 250 ms; raw joint targets only in development builds with a jumper fitted.",
        "Accepts intent frames with an expiry of at most 250 ms. Neck, head and tail targets are intent frames in every build, but a neck or head target is accepted only inside the CAD-verified envelope of safety_limits.neck_head_keepout (%s); tuck, preen and knock run only as spine-owned posture sequences; direct hip targets only in development builds with a jumper fitted (revision A allowed raw joint targets only there: a declared loosening, CHANGES.md AF2)." % _KO["summary"])

# ------------------------------------------------------------------------------------------- revision B summary
REVB_TXT = """
## Revision B (%s)

Revision B corrects the mechanical conflicts found by the CAD and drawing builders (part 1) and the dynamics, safety limits and sign conventions found by the simulation and protocol builders (part 2). `spec.json` beside this file is the authority; every table here that mirrors it was rebuilt from it, and `design/rev-b/CHANGES.md` lists every changed number with its old value, evidence and the packages that must regenerate. Nothing has been tested on hardware; figures from the simulation depend on estimated contact, servo and motor models.

- **Mass:** %d g design (%d g roll-up plus 6%%), hard cap 2750 g; hub motors at the listed 260 g each. Side tip %s degrees standing, %s sitting, %s tall.
- **Head and neck (part 1):** head repacked (10 mm longer at the rear, 4 mm taller), crest 40 mm blade, neck respaced (N1 lowered 7 mm, upper link 57.4 mm), ranges set to what clears the body, tall pose at hip 33 degrees. H2 axis (0, -1, 0) so that positive looks up.
- **Desk edge:** cliff-only speed 0.20 m/s (worst simulated margin %s mm); floor-confirmed speed 0.35 -> **0.25 m/s** (%s mm; %s mm if the depth sensor fails 'confirmed'); reverse 0.10 -> **0.05 m/s** (%s mm). Edge to brake at most %d ms.
- **Knock:** held force at most 8 N and impact at most 12 N, slow final approach (10 mm at N1 10 deg/s), silicone tip cap. Simulated 6.4 N held, 6.5 N impact.
- **Braking:** margin stated for a step brake, %s (rule at least 2.0); quasi-static %s kept beside it; planned stops ramp over 0.2 s.
- **Slope:** stop and sit above 7 degrees (first simulated failure %.1f degrees, a slide and yaw at friction 0.5).
- **Hips:** static torque %s N-m by the corrected formula; speed cap 90 -> **60 deg/s**; posture moves 29.5 deg/s, reflex sits 45 deg/s.
- **Wade conventions:** hip pitch axis (0, -1, 0); right-leg yaw and roll ranges mirrored.
- **After the independent audit:** yaw cap 90 -> **%s deg/s** (tail swing stop %s mm, %s mm left of the 28 mm stern lead with the 45 ms timing); stopping distances restated with 45 ms; neck and head joint targets in normal builds only inside a CAD-verified envelope (safety_limits.neck_head_keepout), a declared loosening of revision A's development-only rule; keel interface identical to revision A (identity chip CRC-32 kept; the firmware layout must change).
- **Protocol decisions** (heartbeat, reflex sit rate and sit budget, battery persistence, stop-button sense line, cliff no-reading, idle rule, link framing, pin map) are in `spec.json` under safety_limits and realtime_controller.
""" % (S["date"], MR["design_mass"], roll, ST["side_tip_standing_deg"], ST["side_tip_sitting_deg"], ST["side_tip_tall_deg"],
       g(EM["cliff_only_worst"]), g(EM["depth_rule_worst"]), g(EM["depth_fault_worst"]), g(EM["reversing_worst"]), CL["worst_case_edge_to_brake_ms"],
       g(ST["brake_margin"]), g(ST["brake_margin_quasi_static"]), SLO["first_failure_simulated_deg"], "%.3f" % H["static_Nm"],
       g(SL["wheels"]["yaw_rate_deg_s"]), g(ST["stop_distance_mm"]["tail_swing_at_yaw_cap"]), g(ST["tail_swing_margin_mm"]))
i = md.index("**At a glance**")
md = md[:i] + REVB_TXT.lstrip("\n") + "\n" + md[i:]

md = apply_part2.scrub(md)
open(OUT, "w", encoding="utf-8").write(md)
print("wrote", OUT, len(md), "bytes")
