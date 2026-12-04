#!/usr/bin/env python3
"""Build proposals/dyn.patch.json from the mech-patched spec (old values read from it, never typed) and, when given,
the derived figures written by derive_dyn.py from the revision C simulation results.

    python3 gen_patch.py <spec_after_mech.json> <out_patch.json> [derived_sim.json | -] [derived_mass.json from mech derive.py]
"""
import copy
import json
import sys

spec = json.load(open(sys.argv[1]))
out = sys.argv[2]
der = json.load(open(sys.argv[3])) if len(sys.argv) > 3 and sys.argv[3] != "-" else None
mass_der = json.load(open(sys.argv[4]))["ops"] if len(sys.argv) > 4 else []
ops = []


def get(path):
    sys.path.insert(0, "/home/user/Car/robot/design/rev-c/tools")
    import apply_patch as A
    cur = spec
    for t in A.parse_path(path):
        cur = A._step(cur, t, path)
    return copy.deepcopy(cur)


def op_set(path, new, why, source):
    ops.append(dict(op="set", path=path, old=get(path), new=new, why=why, source=source))


def op_add(path, new, why, source):
    ops.append(dict(op="add", path=path, new=new, why=why, source=source))


SL = "safety_limits"
TRACK_M = get("undercarriages.glide.geometry_mm.track") / 1000.0
ARC_V = lambda cap: cap - 30.0 * 3.141592653589793 / 180.0 * TRACK_M / 2      # body speed with the faster wheel at the cap (arc_rule)
V_FWD_NEW = 0.15                          # forward cap: work/fwdfine.py (0.16 -> 14.63 mm, 0.155 -> 15.08, 0.15 -> 15.53 at the worst start and phase)
YAW_SPIN, YAW_SPIN_SLOPE = 50.0, 30.0      # turn-on-the-spot caps (level, slope mode): work/spindiag3.py, sim/exp_revc.py spin and slope_turns
# ---------------------------------------------------------------------------------------- side cliff sensors (hardware)
SIDE = [80, 96, 12]
for nm, sg, side in (("cliff_side_left", 1, "left"), ("cliff_side_right", -1, "right")):
    op_add("sensors[+]", {
        "name": nm, "row": "side",
        "part": "Single-zone time-of-flight, VL6180X class behind the TCA9548A multiplexer (as the other four cliff sensors)",
        "position_mm": [SIDE[0], sg * SIDE[1], SIDE[2]], "read_by": "spine",
        "use": "Edge stop when the robot travels nearly along an edge or meets it at 50 to 90 degrees (the bow sensors are only 12 mm outboard of the tyre)",
        "note": "Revision C. On an outrigger bracket on the %s fender, 20 mm ahead of the %s wheel axle in the body frame and 24 mm outboard of the wheel "
                "centre, looking straight down (standing, the floor spot is about 24 mm ahead of the wheel contact: stability.sensor_lead_mm); inside the mech lane's 'outboard of the wheel' envelope (x 40 to 80, y 96 to 100, z 12). "
                "Floor spot 34 mm below standing" % (side, side)}, "Extra cliff sensor beside each drive wheel: no position inside the 176 mm body can see a "
           "nearly parallel edge early enough (geometry, any speed)", "D1, D4, P11, P14")
op_set("parts[name=cliff_sensors_x4].role", "Six single-zone time-of-flight sensors (positions in the sensor table; revision C adds the side pair on outrigger brackets)",
       "Two sensors added", "D1")
op_set("parts[name=cliff_sensors_x4].mass_g", 6, "1 g per sensor, as before", "D1")
op_add("parts[name=cliff_sensors_x4].mass_not_modelled_g", {"two side outrigger brackets, PETG (estimate)": 3, "two 4-wire leads to the Glide board, 0.25 m each (estimate)": 2},
       "Bracket and harness for the side pair, estimates", "D1")
op_set("bom_prototype[item=Single-zone time-of-flight breakouts (cliff)].qty", 6, "Side pair", "D1")
op_set("bom_prototype[item=Single-zone time-of-flight breakouts (cliff)].line_usd", 48.0, "6 x USD 8 (estimate)", "D1")
op_set("envelope_mm.width", 204, "Side cliff sensors at y +/-96 on outrigger brackets: sensor body to y +/-100.5 plus a 1.5 mm bracket wall, about 204 mm over the "
       "brackets (estimate; the CAD owner measures it); the shell is unchanged at 176 mm", "D1")
op_add("envelope_mm.notes.width_basis", "Revision C: 204 mm over the two side cliff-sensor outriggers (estimate, not in CAD); the shell and fenders are 176 mm wide",
       "Say what the width covers", "D1")

# ---------------------------------------------------------------------------------------- cliff rule
cl = get(SL + ".cliff")
op_set(SL + ".cliff.trigger", cl["trigger"].replace("Any of the four sensors", "Any of the six sensors").replace(
    "stern 24, 22, 20)", "stern 24, 22, 20; side 12, 34, 53)"), "Six sensors; the side row's expected distance", "D1")
side_exp = der["side_expected_mm"] if der else {"seated": 12.0, "standing": 33.9, "tall": 53.0}
op_add(SL + ".cliff.expected_floor_distance_mm.side", side_exp, "Derived from the posed model (derive_dyn.py)", "D1")
op_add(SL + ".cliff.backoff_max_mm", 20, "The back-off distance as a number (the action text says 'up to 20 mm')", "D1")
op_add(SL + ".cliff.beam", {
    "field_of_view_deg": 25, "source": "VL6180X class: field of view about +/-12.5 deg (ST application note AN4545); not measured",
    "partial_edge": "Assumed worst case: the sensor keeps reading the desk while any part of its floor spot is on the desk (single-zone sensor; the far floor "
                    "returns too little light to count)",
    "spot_radius_mm_standing": {"bow": 10.7, "stern": 4.8, "side": 7.5},
    "bench_gate": "Week-7 edge bench: drive each sensor type slowly over a square edge at its standing height (bow 48, stern 22, side 34 mm) and record where it "
                  "first reports beyond the trigger, relative to its axis. Every revision C speed cap holds if that point is no more than the spot radius above "
                  "past the edge; if it is more, the caps are re-derived (exp_revc.py) before the robot drives near an edge"},
    "The edge margins depend on the beam; revision C states it and uses it", "D4, P14")
op_set(SL + ".cliff.worst_case_basis",
       "Revision C: closest approach of any wheel centre (both tyres and the tail roller) at any time during the stop, worst over design and hard-cap mass, "
       "tyre friction 0.3, 0.5 and 0.8, three sensor sampling phases, edge-to-brake 45 and 60 ms, a thin ray and the 25 deg cone (beam); every approach angle "
       "0 to 89.5 deg (2.5 deg steps, 1.25 deg near the worst); forward at both caps, arcs, turning on the spot, the reverse rule (retrace) and the reflex back-off; "
       "standing (the only travelling pose); slopes in every direction up to the stop-and-sit slope with the slope-mode caps (sim/exp_revc.py)",
       "D1/D2/D4/D6/D9: say what the worst case covers", "P11, P18")

# ---------------------------------------------------------------------------------------- wheels
w = get(SL + ".wheels")
op_set(SL + ".wheels.speed_m_s", V_FWD_NEW, "With the 25 deg beam the bow spot is 10.7 mm wide standing: 0.20 m/s leaves 9.4 mm square-on (rule 15); with the side pair "
       "0.16 m/s leaves 14.63 mm at 51.25 deg with the worst start and sampling phase (work/fwdfine.py), 0.15 leaves 15.5",
       "D4, P14")
op_set(SL + ".wheels.speed_floor_confirmed_m_s", 0.18, "Single fault (depth sensor wrongly confirming): 0.18 m/s leaves 10 mm or more with the cone; 0.19 leaves 10.1 on a 3 deg "
       "slope at friction 0.3", "D4, D6, P16")
op_add(SL + ".wheels.travel_poses", {
    "poses": ["stand"],
    "rule": "Wheels (straight, arcs, turning on the spot, the reflex back-off) move only in the standing pose. In TALL the spine refuses WHEEL_MOVE and "
            "WHEEL_VELOCITY (ERR_POSTURE); the brain lowers to stand first (19.5 deg of hip travel, 0.66 s at the 29.5 deg/s posture rate)",
    "why": "Tall pitches the body 12.8 deg nose up: the stern spot is 13.1 mm behind the tail contact (18.0 seated, 15.2 standing), the bow and side spots are "
           "higher and wider, the brake margin is lower (step tail lift 4.65 m/s2 level, 3.55 at 7 deg) and the robot slides first on side slopes"},
    "Removes every tall travelling case (D2 and the tall halves of D1, D6, D8) for no part", "D2, P12")
op_add(SL + ".wheels.reverse_rule", {
    "mode": "retrace",
    "rule": "The wheels reverse only back along the straight path the robot has just driven forward, by at most the distance it drove (wheel odometry) and at "
            "most allowance_max_mm, at the reverse cap, heading held on the IMU yaw recorded on the way forward (within heading_tolerance_deg), no yaw "
            "command (no reversing arcs). Any other reverse command is refused (reason REVERSE_NOT_RETRACE)",
    "allowance_max_mm": 200, "heading_tolerance_deg": 3,
    "allowance_cleared_by": ["pick-up or held detection (safety_limits.free_fall_or_pick_up)", "a commanded sit, tuck or preen, or sitting by the idle rule",
                             "any turn on the spot or arc", "wheel slip (odometry and IMU disagree by more than 10 percent or 3 deg)", "TALL",
                             "motor enable low (stop button, fault)", "power-up and body change"],
    "kept_by": "A reflex sit after a cliff stop keeps the allowance as long as the wheel encoders and the IMU see no movement while seated, so the robot can stand "
               "and back away along the path it came in on",
    "reflex_backoff": "After a forward cliff stop the spine's back-off (at most backoff_max_mm, stops as soon as the triggered row reads floor) is inside the "
                      "allowance (the robot has just driven that ground). Without an allowance (the robot was set down with its bow over an edge: the week-12 "
                      "edge demonstration) the back-off runs at reflex_backoff_speed_m_s and only when no stern or side sensor reads beyond its trigger. "
                      "Bench gate: that no-allowance back-off is disabled by default (the robot refuses and sits without backing off) until the week-7 edge "
                      "bench shows the stern sensor reports a drop no more than 1.2 mm past its axis; then it is enabled. Reason: on a shelf whose back "
                      "edge is 12 to 25 mm behind the tail wheel the back-off ends 8.6 mm from that edge with the 25 deg cone (11.2 mm with a thin ray)",
    "reflex_backoff_speed_m_s": 0.02,
    "reflex_backoff_without_allowance": "disabled until bench gate",
    "docking": "Docking drives forward onto the pad and sits (dock.behaviour); it never reverses, so the rule does not touch it"},
    "Reversing over unseen floor is what fails: a drive wheel leads every sensor at 72 to 80 deg (D1), the stern spot is too close to the tail wheel for "
    "the cone (D4); over ground just driven the wheels go back where they were", "D1, D2, P11, P12")
op_add(SL + ".wheels.arc_rule", {
    "yaw_rate_deg_s": 30.0, "wheel_speed_cap": "the forward cap in force (%g m/s level, 0.12 in slope mode); no floor-confirmed boost in an arc" % V_FWD_NEW,
    "rule": "While the robot moves forward and turns at once (an arc), the yaw rate is capped at 30 deg/s and the faster drive wheel at the forward cap, "
            "so the body speed is at most %.3f m/s on the level (%.3f in slope mode). " % (ARC_V(V_FWD_NEW), ARC_V(0.12)) + "Turning on the spot (no forward speed) has its own cap (yaw_rate_deg_s, 50 deg/s; 30 in slope mode). "
            "Reversing arcs are refused (reverse_rule)"},
    "In an arc the outer wheel runs faster than the body: at 0.16 m/s and 65 deg/s it runs at 0.24 m/s and stops 7.1 mm from the edge (rule 15)", "D1")
op_add(SL + ".wheels.slope_mode", {
    "threshold_deg": 2.0, "persistence_ms": 200, "measure": "The R24 slope figure (torso pitch error and roll combined, any direction)",
    "speed_m_s": 0.12, "floor_confirmed_boost": False, "brake_m_s2": 1.8, "turn_on_the_spot_yaw_deg_s": YAW_SPIN_SLOPE, "release_deg": 1.5,
    "rule": "While the measured slope is 2 deg or more (200 ms), the forward cap is 0.12 m/s, turning on the spot is capped at 30 deg/s, the floor-confirmed boost is off and every brake (planned and "
            "emergency) is capped at 1.8 m/s2; below 1.5 deg for 500 ms the level caps return. The stop-and-sit rule (slope.stop_and_sit_deg) is unchanged"},
    "A slippery desk sloping towards an edge lengthens the stop (D6), facing down a slope the step brake lifts the tail sooner (D8), and turning on the spot at 65 deg/s on a 7 deg slope at friction 0.3 slides the tail 28.6 mm past the edge (work/spindiag.py; 30 deg/s: 14.0 mm)", "D6, D8, P16, P17")
op_set(SL + ".wheels.brake_rule", w["brake_rule"].replace("Every wheel deceleration the spine commands is capped at 2.0 m/s2",
       "Every wheel deceleration the spine commands is capped at 2.0 m/s2 (1.8 m/s2 in slope mode, wheels.slope_mode)"), "Slope-mode brake", "D8, P17")
op_set(SL + ".wheels.floor_confirmation.rule", w["floor_confirmation"]["rule"].replace("Speed above 0.20 m/s (up to 0.25 m/s)", "Speed above %g m/s (up to 0.18 m/s)" % V_FWD_NEW).replace(
       "the spine brakes to 0.20 m/s", "the spine brakes to %g m/s" % V_FWD_NEW), "New caps", "D4")
op_set(SL + ".wheels.floor_confirmation.residual_risk", w["floor_confirmation"]["residual_risk"].replace("from 0.25 m/s", "from 0.18 m/s").replace(
       "(simulated worst case in stability.edge_stop_margin_mm)", "(simulated worst case with the 25 deg cone and 60 ms in stability.edge_stop_margin_mm)"), "New cap", "D4")

# ---------------------------------------------------------------------------------------- slope
s = get(SL + ".slope")
op_set(SL + ".slope.rule", s["rule"] + ". Revision C: from 2 deg the wheels run in slope mode (wheels.slope_mode)", "Link to slope mode", "D6")
if der:
    op_set(SL + ".slope.first_failure_simulated_deg", der["hold"]["stand_first_failure_mu05"], "Held-slope bisection, standing (the only travelling pose)", "D3, P13")
    op_set(SL + ".slope.first_failure_by_friction_deg", der["hold"]["by_friction"], "Held-slope bisection, standing, worst direction", "D3, P13")
    op_set(SL + ".slope.basis", der["hold"]["basis"], "D3: held slopes, not a ramp; no 'factor of 2' claim", "D3, P13")

# ---------------------------------------------------------------------------------------- knock (P15)
k = get(SL + ".knock")
op_set(SL + ".knock.final_approach_mm", 25, "Covers a surface 10 mm higher than estimated plus the depth sensor's error", "D5, P15")
op_set(SL + ".knock.n1_cap_Nm", 0.40, "With the press set from measured contact, 0.48 N-m holds 8.47 N (over 8); 0.40 holds under 8", "D5, P15")
op_set(SL + ".knock.profile", "Move at the normal caps to the knock pose with the bill tip 25 mm above the estimated surface; from there N1 is torque-capped at "
       "0.40 N-m and moves at 10 deg/s or less (tip 0.025 m/s) until it is lifted clear; first contact is detected from the N1 servo load or position error; "
       "press at most 3 deg past the measured contact; lift at once; at most 5 taps", "D5: no fast move can meet a surface inside the 10 mm tolerance", "D5, P15")
op_add(SL + ".knock.surface_tolerance_mm", 10, "The surface rule's 10 mm as a number; the profile covers it", "D5")

# ---------------------------------------------------------------------------------------- stability (stated figures)
st = get("stability")
lead = dict(st["sensor_lead_mm"])
lead.update({"stern_behind_tail_contact": 15.2, "stern_behind_tail_contact_by_pose": {"seated": 18.0, "standing": 15.2, "tall": 13.1},
             "side_ahead_of_wheel_contact_standing": 20.1 if not der else der["side_lead"]["ahead"],
             "side_outboard_of_wheel_centre": 24.0})
op_set("stability.sensor_lead_mm", lead, "Stern lead: the standing figure (the only travelling pose) and the figure per pose (P12, sim/checks/lead.py); side pair added", "D2, P12")
RE = get(SL + ".cliff.worst_case_edge_to_brake_ms") / 1000.0
BR = get(SL + ".wheels.brake_m_s2")
sd_ = lambda v, a: round(1000 * (v * RE + v * v / (2 * a)), 1)          # the closed form budgets.py checks

vt = round(st["tail_swing_radius_mm"] / 1000.0 * YAW_SPIN * 3.141592653589793 / 180.0, 4)
op_set("stability.stop_distance_mm", dict(st["stop_distance_mm"], **{"forward_%g" % V_FWD_NEW: sd_(V_FWD_NEW, BR), "forward_0.18": sd_(0.18, BR), "slope_mode_0.12_at_1.8": sd_(0.12, 1.8),
                                                                    "tail_swing_at_yaw_cap": sd_(vt, BR)}),
       "Closed form v x edge-to-brake + v^2 / (2 a) for the new caps (2.0 m/s2; slope mode 1.8) and the tail swing at 50 deg/s (computed in gen_patch.py; budgets.py checks it)", "D4")
op_set("stability.tail_swing_speed_m_s_at_yaw_cap", vt, "Tail radius x 50 deg/s (budgets.py checks it)", "derived")
op_set("stability.tail_swing_margin_mm", round(st["sensor_lead_mm"]["stern_outboard_of_tail_contact"] - sd_(vt, BR), 1),
       "Stern lead outboard of the tail contact minus the closed-form tail-swing stop at 50 deg/s", "derived")
op_set("stability.tail_swing_rule", st["tail_swing_rule"].replace("at 65 deg/s it leaves 11.6 mm", "at 65 deg/s it leaves 11.6 mm, at revision C's 50 deg/s %.1f mm" % (
       st["sensor_lead_mm"]["stern_outboard_of_tail_contact"] - sd_(vt, BR))) + ". Revision C: simulated with the 25 deg cone, 45 and 60 ms, and on slopes in four "
       "directions (tail_swing_simulated_mm); 50 deg/s on the level, 30 deg/s in slope mode", "Cone and slopes; the turn caps", "D4, D6")
op_set(SL + ".wheels.yaw_rate_deg_s", YAW_SPIN, "Turning on the spot just under the slope-mode threshold (1.99 deg towards the edge, friction 0.3) at 65 deg/s stops the tail "
       "9.4 mm from the edge (rule 10; work/spindiag2.py); 50 deg/s leaves 14.0 there (spindiag3.py) and the full sweep in sim/results/revc_spin*.json", "D1, D6")
if der:
    em = der["edge_stop_margin_mm"]
    op_set(SL + ".cliff.bench_confirmation",
           "Revision C margins (stability.edge_stop_margin_mm) already include a 60 ms edge-to-brake time and the 25 deg cone: forward %.1f mm (rule 15), "
           "single fault %.1f (rule 10), reversing by the retrace rule %.1f (rule 10), turning on the spot %.1f (rule 10). The week-7 edge programme measures the "
           "edge-to-brake time and where each sensor type first reports a drop (cliff.beam.bench_gate); if the time is over 60 ms or a sensor reports later "
           "than its spot radius past the edge, the caps are re-derived (sim/exp_revc.py) before the robot drives near an edge" % (
               em["cliff_only_worst"], em["depth_fault_worst"], em["reversing_worst"], em["turn_on_the_spot_worst"]),
           "The revision B text quoted the 10.1 mm unrestricted-reverse margin, which the retrace rule replaces", "D1, D4, P18")
    op_set("stability.edge_stop_margin_mm", der["edge_stop_margin_mm"],"Revision C worst cases from sim/exp_revc.py (closest approach, cone, 45 and 60 ms)", "P18")
    op_set("stability.brake_margin", der["brake"]["level_margin"], "Step brake standing, level (exp_revc.py brake)", "D8")
    op_add("stability.brake_margin_by_slope", der["brake"]["by_slope"], "Margins down every slope up to the stop-and-sit slope with the slope-mode brake", "D8, P17")
    op_set("stability.brake_margin_basis", der["brake"]["basis"], "Slope condition stated", "D8, P17")
    op_set("stability.pitch_over_step_m_s2", der["brake"]["level_lift"], "Standing step lift (tall no longer brakes)", "D8")
    op_set("stability.tail_swing_simulated_mm", der["spin"], "Turning on the spot with the side pair and the cone", "D1, D4")
    op_set("contact_forces_N[where=Bill tip during a knock].limit", "N1 torque-limited to 0.40 N-m for the whole descent and the press, press from measured contact; impact "
           "limited by the 10 deg/s final approach from 25 mm and the silicone cap", "P15 profile", "D5")
    op_set("contact_forces_N[where=Bill tip during a knock].simulated_N", der["knock"], "Revision C profile, surface 10 mm low to 12 mm high", "D5")

# ---------------------------------------------------------------------------------------- derived by budgets.py (mass of the side pair)
for o in mass_der:
    op_set(o["path"], o["new"], o["why"].replace("after the fender mass change", "with the two side cliff sensors (+2 g)"), "derived")
tq = get("torque_checks.wheels")
import math
op_set("torque_checks.wheels.speed_needed_rpm_at_top_speed", round(0.18 / (math.pi * 0.072) * 60, 2),
       "Top speed 0.18 m/s on the 72 mm wheel (recomputed by budgets.py)", "derived")

for j in ("DL_wheel_left", "DR_wheel_right"):
    op_set("joints[name=%s].speed_cap_m_s" % j, V_FWD_NEW, "Joint table follows the safety table", "D4")
    op_set("joints[name=%s].speed_cap_floor_confirmed_m_s" % j, 0.18, "Joint table follows the safety table", "D4")
sb = get(SL + ".brain_heartbeat.sit_budget_ms")
op_set(SL + ".brain_heartbeat.sit_budget_ms.brake_from_floor_confirmed_cap", 90, "0.18 m/s / 2.0 m/s2 (recomputed by budgets.py)", "derived")
op_set(SL + ".brain_heartbeat.sit_budget_ms.total", 90 + sb["hips_tall_to_sit_at_45_deg_s"] + sb["motor_enable_off_after_sit"], "Sum of the three terms", "derived")
grp = get("bom_prototype_groups_usd")
op_set("bom_prototype_groups_usd.Brain and electronics".replace(" and ", " and "), round(grp["Brain and electronics"] + 16.0, 2), "Two more cliff breakouts at USD 8", "derived")
pr = get("price")
tot = round(pr["prototype_bom_usd"] + 16.0, 2)
op_set("price.prototype_bom_usd", tot, "Two more cliff breakouts", "derived")
op_set("price.prototype_first_unit_budget_usd", int(round(tot * 1.15 / 10.0) * 10), "Total x 1.15, rounded to 10", "derived")
op_set("bom_production_estimate.lines[line=Depth sensor and four cliff sensors].line", "Depth sensor and six cliff sensors",
       "Two more sensors; the USD 13 line is kept (brief 03's 8-15 range; about USD 1 each at volume, estimate) and the price chain is not reworked", "D1")

json.dump(ops, open(out, "w"), indent=1)
open(out, "a").write("\n")
print("%d ops -> %s" % (len(ops), out))
