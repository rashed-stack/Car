"""Revision B part 2: dynamics, safety limits, conventions and the remaining spec issues.

Called by apply_spec.py in two steps:
  before_totals(S)  - changes to part rows and joints (run before the mass and price totals are derived)
  after_totals(S)   - limits, claims and rules (run after the totals, before spec.json is written)
Simulation figures quoted here come from design/rev-b/sim (see CHANGES.md part 2 and evidence/).
"""
import json, math, os, re

W = os.path.dirname(os.path.abspath(__file__))
SIMF = os.path.join(W, "sim_measured.json")   # written by hand from rev-b/sim/results (see CHANGES.md)


def _sim():
    return json.load(open(SIMF)) if os.path.exists(SIMF) else {}


def _part(S, n):
    return next(p for p in S["parts"] if p["name"] == n)


def _joint(S, n):
    return next(j for j in S["joints"] if j["name"].startswith(n + "_"))


# --------------------------------------------------------------------------------------------- scrubbing
# Model tier words are found by pattern in revision A's text and labelled by a hash of the word, so that this file
# names no model itself.
import hashlib
_TIER_LABEL = {"86df64465c": "the small fast model", "8bee08a01a": "the mid-size model", "9a7f98601a": "the large model",
               "625441aa2f": "the largest model"}


def _label(word):
    return _TIER_LABEL.get(hashlib.sha1(word.encode()).hexdigest()[:10], "a model tier")


def _scrub_text(o):
    o = re.sub(r"Claude ([A-Z][a-z]+) [0-9]+(\.[0-9]+)?", lambda m: _label(m.group(1)) if m.group(1) not in ("Code", "Agent") else m.group(0), o)
    o = re.sub(r"claude-([a-z]+)-[0-9]+(-[0-9]+)*", lambda m: "set in the brain configuration" if _label(m.group(1).capitalize()) != "a model tier" else m.group(0), o)
    words = [w for w in set(re.findall(r"\b[A-Z][a-z]+\b", o)) if _label(w) != "a model tier"]
    for w in words:
        o = re.sub(r"\b%s\b" % w, _label(w), o)
    return o


def scrub(o):
    """Revision B carries no model identifiers (project document rule; docs SPEC_ISSUES 9)."""
    if isinstance(o, dict):
        return {k: scrub(v) for k, v in o.items()}
    if isinstance(o, list):
        return [scrub(v) for v in o]
    if isinstance(o, str):
        return _scrub_text(o)
    return o


# --------------------------------------------------------------------------------------------- before totals
def before_totals(S):
    # ---- D6 wheel motor: listing figures beside the assumed ones; heavier listed mass in the roll-up
    hub = next(a for a in S["actuators"] if "hub motor" in a["model"])
    hub["mass_g"] = 260
    hub["listing_figures_research_06"] = {
        "source": "research/06-actuator-and-price-spot-check.md (search-result summaries of listings, 1 December 2026; no datasheet read)",
        "rated_torque_Nm": 0.25, "locked_rotor_torque_Nm": 0.85, "no_load_rpm": "210 +/- 10 at 14.4 V; 14 rpm/V",
        "rated_rpm_at_14.4V": 98, "rated_voltage_V": 14.4, "supply_range_V": "11-22 (Waveshare table) or 9-28 (reseller): sources conflict",
        "rated_current_A": "0.5 (product page) or 1.1 (wiki): sources conflict", "mass_g": "260 (one page says 240)",
        "noise_dBA": "at most 48 (product page) or 40 (reseller), conditions unstated", "wheel_diameter_mm": "not returned"}
    hub["assumed_figures_used_in_budgets"] = {
        "stall_torque_Nm": 0.25, "rated_torque_Nm": 0.2, "no_load_rpm": 210, "mass_g": 260,
        "basis": "Revision B keeps the conservative torque figures (the bench gate decides) and uses the heavier listed mass"}
    hub["verification_note"] = ("Torque and speed are from memory (rated about 0.2 N-m, stall placeholder 0.25 N-m = the bench-gate peak, about "
        "210 rpm no-load at 18 V); listings (research brief 06) give 0.25 N-m rated, 0.85 N-m locked rotor, 260 g. Mass 260 g (listing) is used "
        "in the roll-up. Bench gate G0 in weeks 1-2 replaces every figure")
    g = hub["bench_gate_requirements"]
    g["low_voltage_test_V"] = [9.0, 10.8, 12.6]
    g["low_voltage_test"] = ("Run each motor without the 18 V boost stage at 9.0, 10.8 and 12.6 V: record no-load rpm, rpm at 0.10 N-m, "
        "whether the drive faults; the boost stage may be removed only if 0.35 m/s (93 rpm) holds at 10.2 V under 0.10 N-m")
    g["noise_test"] = "A-weighted sound level at 1 m, robot gliding at 0.20 m/s on a hard floor, background under 25 dB(A); gate 35 dB(A)"
    g["mass_g_max"] = 260
    for side in ("left", "right"):
        p = _part(S, "hub_motor_" + side)
        p["mass_g"] = 260
        p["material"] = "DDSM210 class (listing mass 260 g; torque figures unverified)"

    for ln in S["links"]:
        if ln["link"].startswith("Drive wheel"):
            ln["mass_g"] = 260

    # ---- D4 Wade conventions: hip pitch flexion positive (right-hand rule about -y); right leg mirrored
    wade = S["undercarriages"]["wade"]
    for j in wade["joints"]:
        n = j["name"]
        if n.startswith("hip_pitch"):
            j["axis"] = [0, -1, 0]
            j["zero"] = ("thigh vertical; positive flexes the hip (thigh swings forward, right-hand rule about the stated axis, which "
                         "points to the robot's right)")
        elif n.startswith("knee"):
            j["zero"] = "shank in line with the thigh; positive bends the knee (foot moves back)"
        elif n.startswith("ankle_pitch"):
            j["zero"] = "foot square to the shank; positive points the toe down (right-hand rule about +y)"
        elif n.startswith("hip_yaw"):
            j["zero"] = "foot pointing forward; positive turns the toe to the robot's left (right-hand rule about +z)"
            if n.endswith("right"):
                j["range_deg"] = [-40, 25]
        elif n.startswith("hip_roll"):
            j["zero"] = "leg vertical in the front view; positive swings the foot to the robot's left (right-hand rule about +x)"
            if n.endswith("right"):
                j["range_deg"] = [-30, 20]
    wade["joint_convention"] = ("Every joint follows the right-hand rule about its stated axis (x forward, y left, z up). The right leg's yaw "
        "and roll ranges are the left leg's mirrored (negated and swapped), so both legs turn out and in by the same amount")


# --------------------------------------------------------------------------------------------- after totals
def after_totals(S):
    S["torque_checks"]["design_mass_kg"] = round(S["mass_rollup_g"]["design_mass"] / 1000.0, 3)
    S["revision"] = "B (part 1: mechanical; part 2: dynamics, limits and conventions)"
    S["date"] = "2026-12-03"
    sm = _sim()
    SL = S["safety_limits"]
    ST = S["stability"]

    # ---- D1 desk-edge stop: sensor timing stated, cliff-only cap kept, floor-confirmed cap lowered, depth rule defined
    V_CONF = 0.25
    cl = SL["cliff"]
    cl["trigger"] = ("Any of the four sensors reads more than 20 mm beyond the floor distance expected for the current hip pose, or no reading, "
        "for 10 ms (two consecutive readings 10 ms apart) (expected on a flat floor: bow 24 mm seated, 48 standing, 70 tall; stern 24, 22, 20)")
    efd = cl["expected_floor_distance_mm"]
    efd["bow"]["tall"] = 68.2       # tall pose is hip 33 deg in revision B (budgets.py geometry); revision A 70.1 was for 35 deg
    efd["stern"]["tall"] = 20.0
    cl["trigger"] = cl["trigger"].replace("70 tall", "68 tall")
    cl["sensor_sample_period_ms"] = 10
    cl["sensor_latency_ms"] = 5
    cl["confirm_readings"] = 2
    cl["reaction_ms"] = 20
    cl["worst_case_edge_to_brake_ms"] = 10 + 10 + 5 + 20
    cl["timing_basis"] = ("Assumed for a VL6180X-class single-zone sensor ranging continuously at 100 Hz with a 5 ms maximum convergence time "
        "(a lost floor reports as no convergence after that time); worst case: the edge is crossed just after a reading (10 ms), a second "
        "reading confirms (10 ms), 5 ms latency, 20 ms spine reaction. Unverified until the cliff sensor is on the bench")
    cl["min_axle_to_edge_mm_worst_case"] = 15
    cl["min_axle_to_edge_mm_reversing"] = 10
    cl["min_axle_to_edge_mm_single_fault"] = 10
    cl["worst_case_basis"] = ("Drive-wheel centre to the edge after the stop, worst over design and hard-cap mass, floor friction 0.5, 0.7 and 1.0, "
        "and the sensor sampling phase, every approach (square, 45 and 70 degrees; reversing square and at 30 degrees, with its own minimum because the stern lead is 18 mm); single fault = the depth sensor wrongly "
        "confirming floor at the floor-confirmed cap, so only the cliff sensors stop the robot")
    w = SL["wheels"]
    w["speed_floor_confirmed_m_s"] = V_CONF
    w["reverse_m_s"] = 0.05
    ST["stop_distance_mm"]["reverse_0.05"] = round(1000 * (0.05 * 0.020 + 0.05 ** 2 / (2 * 2.0)), 1)
    w["floor_confirmation"] = {
        "sensor": "depth_8x8", "frame_rate_hz": 15, "max_frame_age_ms": 100, "consecutive_frames": 2,
        "distance_ahead_of_wheel_contact_mm": 300, "tolerance_mm": 10, "tolerance_fraction": 0.03,
        "rule": ("Speed above 0.20 m/s (up to %.2f m/s) only while the last two depth frames, each under 100 ms old, show flat floor (every zone "
                 "within 10 mm or 3%% of the range expected for the current pose) out to at least 300 mm ahead of the drive-wheel contact. "
                 "When the confirmation is lost the spine brakes to 0.20 m/s at the brake rate (2.0 m/s2), not the planned slowing rate" % V_CONF),
        "cross_check": "The two zones nearest the bow must agree with the bow cliff sensors' floor reading within 10 mm, or the frame does not confirm",
        "residual_risk": ("If the depth sensor wrongly confirms floor, the cliff sensors alone stop the robot from %.2f m/s; the cap is set so that "
                          "this single fault still leaves at least 10 mm (simulated worst case in stability.edge_stop_margin_mm)" % V_CONF)}
    for k in ("DL", "DR"):
        _joint(S, k)["speed_cap_floor_confirmed_m_s"] = V_CONF
    import math
    TW = S["torque_checks"]["wheels"]
    TW.pop("speed_needed_rpm_at_0.35", None)
    TW["speed_needed_rpm_at_top_speed"] = round(V_CONF / (TW["radius_mm"] / 1000.0) * 60 / (2 * math.pi), 1)
    em = sm.get("edge", {})
    ST["edge_stop_margin_mm"] = {
        "cliff_only_0.20_nominal": em.get("cliff_only_0.20_nominal"), "cliff_only_worst": em.get("cliff_only_worst"),
        "depth_rule_worst": em.get("depth_rule_worst"), "depth_fault_worst": em.get("depth_fault_worst"),
        "depth_fault_at_0.35_worst": em.get("depth_fault_at_0.35_worst"), "reversing_worst": em.get("reversing_worst"),
        "reversing_at_0.10_worst": em.get("reversing_at_0.10_worst"),
        "basis": "Simulated (design/rev-b/sim, exp_glide.py cliff): wheel centre to the edge after the stop; sensor timing and the depth sensor "
                 "model are assumptions; not tested on hardware"}
    # ---- D2 knock: separate held and impact limits; slow final approach; soft tip cap
    SL["knock"] = {
        "pose": "expressive_poses_deg.knock (N2 52, H2 32); N1 finds the surface",
        "held_force_max_N": 8.0, "impact_force_max_N": 12.0,
        "final_approach_mm": 10, "final_approach_n1_deg_s": 10, "tip_speed_max_m_s": 0.025, "press_past_contact_deg": 3.0,
        "n1_cap_Nm": 0.48, "taps_max": 5,
        "profile": ("Move at the normal caps to the knock pose with the bill tip 10 mm above the surface (the spine knows the head pose and "
                    "the depth sensor's range to the surface); the last 10 mm at N1 10 deg/s or less (tip 0.025 m/s); press at most 3 deg "
                    "past first contact with N1 capped at 0.48 N-m; lift at once at the normal caps; at most 5 taps"),
        "surface_rule": "Refused unless the depth sensor confirms a surface at least 150 mm ahead of the bow, within 10 mm of the knock pose's reach",
        "basis": ("A torque cap bounds the held force but not the impact: the head and the servo's reflected rotor inertia (effective mass at "
                  "the tip about 2 kg in the model, unverified) arrive with momentum. Revision A's 8 N was the held figure; the simulated "
                  "revision A tap peaked at 32 N (model contact) and about 90 N with a TPU 95A tip stiffness estimate. Limits to be "
                  "measured on a force plate at the safety week (M4)")}
    b = _part(S, "bill")
    b["material"] = "PETG core, TPU 95A tip with a bonded silicone cap (Shore 30A, 4 mm thick over the tip)"
    b["role"] = "Fixed bill with a soft silicone-capped tip used for the desk knock; no actuator"
    kn = next(c for c in S["contact_forces_N"] if "knock" in c["where"].lower() or c["where"].startswith("Bill tip"))
    kn["limit"] = ("N1 torque-limited to 0.48 N-m during the tap, plus up to 0.47 N-m from the weight of the outstretched neck (held force); "
                   "impact limited by the final-approach speed (10 deg/s at N1) and the silicone cap")
    kn["force_N"] = 8.0
    kn["impact_force_N"] = 12.0
    kn["simulated_N"] = sm.get("knock", {})
    kt = next(t for t in S["body_tools"] if t["name"] == "knock")
    kt["limits"] = ("Only when sitting; held tip force at most 8 N and impact at most 12 N (final 10 mm at 10 deg/s on N1, silicone-capped "
                    "tip); refused unless the depth sensor confirms a surface 150 mm ahead; at most 5 taps")

    # ---- D3c hips: static torque formula corrected; dynamic figures from the simulation; hip speed cap 90 -> 60 deg/s
    HIP_RATE = 60
    SL["joint_speed_deg_s"]["hips"] = HIP_RATE
    for k in ("HL", "HR"):
        j = _joint(S, k)
        j["speed_cap_deg_s"] = HIP_RATE
    hs = sm.get("sit_stand", {})
    H = S["torque_checks"]["hips"]
    H["static_Nm"] = 0.261
    H["static_formula"] = ("(wheel contact load - hub motor weight) x horizontal lever - swing arm weight x lever / 2: the hub motor hangs on the "
                           "arm, so its weight does not load the hip servo (revision A multiplied the whole contact load by the lever)")
    H["dynamic_x2_Nm"] = round(2 * 0.261, 3)
    H["dynamic_simulated"] = {
        "peak_output_Nm_at_speed_cap": hs.get("peak_output_cap", 0.87), "peak_command_Nm_at_speed_cap": hs.get("peak_command_cap", 1.26),
        "peak_command_Nm_at_posture_rate": hs.get("peak_command_posture", 0.80), "peak_command_Nm_at_reflex_rate": hs.get("peak_command_reflex", 1.03),
        "peak_command_Nm_at_90_deg_s": hs.get("peak_command_90", 1.71),
        "basis": ("design/rev-b/sim sit > stand > tall > sit at each rate, hard-cap mass; the command includes the motor's speed-dependent drag "
                  "(stall / no-load speed, unverified). At 90 deg/s the command (1.71 N-m) exceeded the 60% cap at 10.2 V (1.50 N-m), so the hip "
                  "speed cap is 60 deg/s")}
    H["margin_static_after_cap_10.8V"] = round(1.59 / 0.261, 2)
    H["margin_dynamic_after_cap_10.8V"] = round(1.59 / H["dynamic_simulated"]["peak_output_Nm_at_speed_cap"], 2)
    H["margin_dynamic_after_cap_9.6V"] = round(1.41 / H["dynamic_simulated"]["peak_output_Nm_at_speed_cap"], 2)
    H["static_at_cap_mass_Nm"] = round(0.261 * 2.75 / (S["mass_rollup_g"]["design_mass"] / 1000.0), 3)
    H["margin_dynamic_at_cap_mass_10.8V"] = H["margin_dynamic_after_cap_10.8V"]
    H["share_of_stall_standing"] = round(0.261 / 2.94, 3)
    for k in ("HL", "HR"):
        j = _joint(S, k)
        j["required_peak_torque_Nm"] = H["dynamic_simulated"]["peak_output_Nm_at_speed_cap"]
        j["required_continuous_torque_Nm"] = 0.26
    SL["posture"] = {
        "sit_stand_time_s": 0.8, "posture_rate_deg_s": 29.5, "reflex_sit_rate_deg_s": 45,
        "note": ("Commanded sit, stand and tall move the hips at 23.6 deg in 0.8 s (29.5 deg/s); reflex sits (brain lost, cliff, tilt, stop) at "
                 "45 deg/s; the 60 deg/s cap is the limit the spine never exceeds")}

    H["wheel_load_N"] = 8.12
    # wheel figures follow the revision B design mass (revision A's 24.92 N was for 2.54 kg)
    TWh = S["torque_checks"]["wheels"]
    dkg = S["mass_rollup_g"]["design_mass"] / 1000.0
    Wn = dkg * 9.81
    R = TWh["radius_mm"]
    TWh["weight_N"] = round(Wn, 2)
    TWh["load_per_wheel_N"] = 8.12                       # budgets.py standing geometry: 66.1% on the drive wheels
    TWh["tail_load_N"] = round(Wn - 2 * 8.12, 2)
    TWh["hard_floor_accel_Nm"] = round((dkg * 0.6 + 0.03 * Wn) / 2 * R / 1000.0, 3)
    TWh["rug_plus_5deg_ramp_Nm"] = round((0.08 * Wn + Wn * math.sin(math.radians(5))) / 2 * R / 1000.0, 3)
    TWh["emergency_brake_Nm"] = round(dkg * 2.0 / 2 * R / 1000.0, 3)
    TWh["margin_rated_over_worst_continuous"] = round(TWh["assumed_rated_Nm_unverified"] / TWh["rug_plus_5deg_ramp_Nm"], 2)
    TWh["margin_rated_over_hard_floor"] = round(TWh["assumed_rated_Nm_unverified"] / TWh["hard_floor_accel_Nm"], 2)
    TWh["bench_gate"]["margin_gate_continuous_over_worst"] = round(TWh["bench_gate"]["continuous_Nm_min"] / TWh["rug_plus_5deg_ramp_Nm"], 2)
    k_tail = TWh["tail_load_N"] / 8.48
    for r in TWh["step_table"]:
        h = r["height_mm"]
        r["drive_torque_per_wheel_Nm"] = round(8.12 * math.sqrt(h * (2 * R - h)) / 1000.0, 3)
        r["tail_pull_force_N"] = round(r["tail_pull_force_N"] * k_tail, 1)
        r["tail_pull_torque_per_wheel_Nm"] = round(r["tail_pull_torque_per_wheel_Nm"] * k_tail, 3)
        r["traction_available_N"] = round(TWh["assumed_tyre_friction"] * 2 * 8.12, 1)
    n1 = S["torque_checks"]["N1"]
    n1["neutral_pose_Nm"] = 0.03
    n1["neutral_pose_basis"] = "Simulated gravity torque at the revision B neutral S-pose (N1 -13.3, N2 +25.3): 0.032 N-m; revision A stated 0.01"

    # ---- D3a braking: margin restated from the real failure mode (step overshoot); emergency vs planned stops
    bs = sm.get("brake", {})
    ST["brake_margin_quasi_static"] = ST["brake_margin"]
    step_d = bs.get("step_lift_design", 5.0)
    worst = min(x for x in (bs.get("step_lift_design", 5.0), bs.get("step_lift_cap_mass", 5.0), bs.get("step_lift_tall", 4.75)) if x)
    ST["pitch_over_step_m_s2"] = worst
    ST["brake_margin"] = round(worst / ST["brake_decel_m_s2"], 2)
    ST["brake_margin_min_rule"] = 2.0
    ST["brake_margin_basis"] = ("Revision B states the margin for a brake applied as a step (unlimited jerk): the compliant hips and neck overshoot and "
        "the tail wheel lifts at %.2f m/s2 in the worst simulated case (tall pose; %.2f standing at design and hard-cap mass), against %.2f m/s2 "
        "when the deceleration is raised slowly (the closed form, brake_margin_quasi_static). Rule: at least 2.0" % (worst, step_d, ST["pitch_over_limit_m_s2"]))
    w["planned_stop_ramp_s"] = 0.2
    w["brake_rule"] = ("Every wheel deceleration the spine commands is capped at 2.0 m/s2, on every path including emergency stops, whatever torque the "
        "fitted motor can make (the listing figure, 0.85 N-m, could brake at about 5.6 m/s2 and pitch the robot onto its bow). Emergency stops "
        "(cliff, tilt, slope, stop button, brain lost) apply 2.0 m/s2 at once; planned stops ramp the brake rate up over 0.2 s. No new neck "
        "gesture starts during an emergency stop")

    # ---- D3b slopes: operating limits from the real failure mode (slide and yaw about the omni tail wheel)
    ts = sm.get("tilt", {})
    SL["slope"] = {
        "stop_and_sit_deg": 7, "persistence_ms": 500,
        "rule": ("Floor slope measured by the IMU (any direction) above 7 degrees for 0.5 s: stop, sit, refuse travel and standing until the slope "
                 "is under 6 degrees. The day-one rating stays 5 degrees"),
        "first_failure_simulated_deg": round(ts["first_failure_any_deg"], 1) if ts.get("first_failure_any_deg") else None,
        "basis": ("On the simulated tilt table the first failure is not a tip but a slide: the uphill tyre unloads and slides and the robot yaws "
                  "downhill about the omni tail wheel, from %s degrees (tall pose, side slope, floor friction 0.5; %s degrees standing with "
                  "friction 1.5). The rule leaves a factor of 2 to that" % (round(ts.get("first_failure_any_deg", 0), 1), round(ts.get("first_failure_side_stand_1.5_deg", 0), 1)))}

    # ---- D5 protocol decisions carried into the spec (protocol/SPEC_ISSUES, firmware/SPEC_ISSUES, brain/SPEC_ISSUES A)
    hb = SL["brain_heartbeat"]
    hb["heartbeat_hz"] = 20
    hb["reflex_sit_rate_deg_s"] = 45
    brake_ms = round(1000 * V_CONF / 2.0)
    sit_ms = round(1000 * (33.0 - (-10.1)) / 45.0)
    hb["sit_budget_ms"] = {"brake_from_floor_confirmed_cap": brake_ms, "hips_tall_to_sit_at_45_deg_s": sit_ms, "motor_enable_off_after_sit": 200,
                           "total": brake_ms + sit_ms + 200, "deadline": 1500,
                           "simulated_sit_from_tall_s": sm.get("sit_stand", {}).get("reflex_sit_from_tall_s")}
    hb["jitter_rule"] = ("The brain keeps heartbeat gaps under 80 ms; if bring-up on the Pi shows pauses over 50 ms, the heartbeat moves to a real-time "
                         "helper thread or native process. The 100 ms limit is not raised. Measured at gate M1")
    hb["reflex_sits_and_thermal_slow"] = ("Reflex sits run at 45 deg/s even at thermal step SLOW (which halves the 60 deg/s hip cap to 30): a sit is the "
                                          "safety action and at 30 deg/s the tall-to-sit budget would be 1.76 s, over the 1.5 s deadline")
    SL["servo_temperature_C"]["slow_factor"] = 0.5
    SL["servo_temperature_C"]["hysteresis_C"] = 3
    SL["servo_temperature_C"]["hub_motors"] = ("Read the hub motors' temperature and fault flags if their bus reports them (unverified); thresholds set at "
                                               "gate G0 from the bench run. Until then the 1.0 m travel cap and the 20 s idle rule bound wheel duty")
    SL["free_fall_or_pick_up"] = ("Acceleration under 0.5 g for 60 ms, wheel load gone (both hip servos' load readings reverse sign, arm hanging, for 60 ms), "
        "or a grip touched: wheels off, neck soft (N1 and N2 limited to 15% of stall), hips hold; released after 1 s with no cause")
    cl["no_reading"] = "A sensor that returns no floor (glass, glossy black) is treated as a cliff (reason NO_FLOOR): brake, back off, sit"
    cl["pose_interpolation"] = "Between named poses the expected floor distances (and tilt references) are interpolated linearly on the hip angle"
    SL["idle_rule"] = "Sit after 20 s without hip or wheel motion (head-only motion does not count)"
    SL["battery"]["persistence_s"] = 1
    SL["battery"]["low_release"] = "BATTERY_LOW releases at 20% or on pad power"
    SL["stop_button"] = (SL["stop_button"] + ". A second contact on the same button is sensed by the spine (GPIO, low while pressed); it latches fault "
                         "STOP_BUTTON so that releasing the button does not restore motion until FAULT_CLEAR. The sense input is not in the power path")
    SL["unknown_body"] = SL["unknown_body"] + ". Protocol 1.x recognises Wade and never drives it: MOTOR_ENABLE stays low on Wade until the gait-controller protocol exists"
    rc = S["realtime_controller"]
    rc["rule"] = ("Final say on all motion. Accepts intent frames with an expiry of at most 250 ms. Neck, head and tail targets (N1, N2, H1, H2, H3, T1) "
                  "are intent frames in every build (clamped target, duration, expiry); direct hip targets only in development builds with a jumper fitted; "
                  "Wade leg targets are not on this link")
    rc["link_to_brain"] = ("USB serial: COBS framing, CRC-16/CCITT-FALSE, one-byte sequence numbers, answer within 20 ms, 50 ms time-out, two retries; "
                           "20 Hz heartbeat and 100 Hz state, sensor summary at 10 Hz; plus one hardware brain-alive line (active high, pulled down at the "
                           "spine, 20 ms low = brain lost; ignored only in a hardware development build with the jumper fitted; the host and simulated "
                           "builds always act on it)")
    rc["protocol_decisions"] = [
        "The controller recomputes posture and state after every accepted command, so LEASE right after HELLO_ACK is not refused",
        "MOTION_END reports the distance after the wheels are at rest (braking and any back-off included)",
        "A velocity run ends early enough that braking finishes inside the 1.0 m travel cap",
        "OK_CLAMPED bits are not set for an axis the command does not use",
        "A response is sent before the events the command causes",
        "Sequence counters restart at the HELLO_ACK frame itself",
        "A posture sequence ends as a whole when any of its resources is taken; after HALT of the hips they hold and the idle rule sits later",
        "When a cap falls during a motion (floor no longer confirmed) the wheels slow at the brake rate; when the thermal step changes, at the planned rate",
        "All joint positions read 32767 while the core rails are off",
        "Motor start waits until both hip servos and both hub motors answer, at most 500 ms, then faults",
        "Wheels compensate during sit and stand so the tyre contact stays put: wheel speed = -(L sin(theta) + r) x d(theta)/dt (to be checked on the bench)",
        "Steady gaze stage 1: H2 cancels torso pitch and H3 torso roll; yaw and the full neck geometry come later",
        "Waddle and bank have no message in protocol 1.0 and are deferred",
    ]
    rc["pin_map_rp2350_proposed"] = {
        "basis": "Firmware proposal (firmware/targets/rp2350/pin_map.h), adopted for revision B; unverified against a board layout",
        "bus_A_tx_rx_dir": [0, 1, 2], "lights_data": 3, "bus_B_tx_rx_dir": [4, 5, 6], "undercarriage_uart_pio_tx_rx": [8, 9],
        "i2c_spine_sda_scl": [12, 13], "i2c_keel_sda_scl": [14, 15], "motor_enable": 16, "neck_rail_en": 17, "servo5v_rail_en": 18,
        "stop_sense": 19, "brain_alive": 20, "body_present": 21, "dev_jumper": 22, "charger_power_good": 7, "imu_int": 28,
        "adc_pack_ntc": 26, "adc_vbat": 27}
    for sn in S["sensors"]:
        if sn["name"].startswith("cliff_"):
            sn["part"] = "Single-zone time-of-flight, VL6180X class behind a TCA9548A multiplexer (class choice; verify the private register settings)"
    ki = S["keel_interface"]["identity_chip"]
    ki["layout"] = ("Bytes 0-1 'R' 'B'; 2 layout version (1); 3 body type; 4 hardware revision; 5-12 serial; 13-14 CRC-16/CCITT-FALSE of bytes 0-12, "
                    "low byte first; pack and calibration records follow from byte 16 with their own CRC. Wrong magic, version or CRC: BAD_CHECKSUM")
    ki["contents"] = [c.replace("CRC-32", "CRC-16/CCITT-FALSE per record (was CRC-32; the firmware layout uses CRC-16)") for c in ki["contents"]]
    eb = S["electronics"]["block_diagram"]
    for i, line in enumerate(eb):
        if line.startswith("VBAT -> input e-fuse"):
            eb[i] = "VBAT -> Pi-branch e-fuse -> 5V1_PI converter -> Raspberry Pi 5 (the e-fuse guards the Pi branch only)"
        if line.startswith("PAD (15 V"):
            eb[i] = line + "; charger power-good line -> spine GPIO 7 (DOCK_POWER)"
        if line.startswith("spine --I2C-->"):
            eb[i] = line.replace("GPIO expander (bumpers, hatch)", "GPIO expander (bumpers, hatch; bit 3 reserved)")

    # ---- D7 brain, persona and body-tool gaps (brain SPEC_ISSUES B, D; persona A)
    tools = {t["name"]: t for t in S["body_tools"]}
    tools["go"]["limits"] = ("0.20 m/s (0.25 m/s only while the depth sensor confirms 300 mm of floor ahead, safety_limits.wheels.floor_confirmation); "
                             "reverse 0.05 m/s; 1.0 m per call; runs under a 2 s lease that only bodyd can renew; returns the distance covered and why it "
                             "stopped; refused while seated ('posture stand first')")
    tools["go"]["args"]["pace"] = "slow | normal (slow = half the cap in force and half the yaw rate; normal = the cap in force)"
    tools["go_to"]["limits"] = tools["go_to"]["limits"] + "; stands up by itself first"
    tools["light"]["args"]["pattern"] = "solid | level_bar | travel | fill | ripple | flicker | blink | pulse | rear_bar | slow_pulse (or off)"
    tools["play"]["args"]["clip"] = ("path inside a skill folder: <skill>/moves/<name>.json, {version 1, frames [{t_ms, joints}]}; joint units normalised, "
                                     "-1 = soft minimum, +1 = soft maximum")
    tools["express"]["state_map"] = {"attention": "Attention", "listening": "Listening", "thinking": "Thinking (under 3 s)",
                                     "working": "Working (background task)", "joy": "Joy", "doubt": "Doubt", "ask": "Asking permission",
                                     "refuse": "Refusal or limit reached", "sleepy": "Low battery", "proud": "Task finished",
                                     "sorry": "gesture: head droop and slow blink", "yes": "gesture: nod", "no": "gesture: head shake",
                                     "note": "The other expression states are driven by the body's own state, not by the express tool"}
    tools["look"]["limits"] = ("Head joints only. Head speed at most the joint caps (H1 300, H2 and H3 240 deg/s); while a person is speaking each head "
                               "joint at most 20% of its cap (H1 60, H2 and H3 48 deg/s)")
    S["body_tools_defaults"] = {"look": {"target": "angles", "yaw_deg": 0, "pitch_deg": 0}, "go": {"distance_cm": 0, "turn_deg": 0, "pace": "normal"},
                                "knock": {"taps": 2}, "express": {"intensity": 0.6}, "rule": "An argument without a default is required",
                                "schema_note": "Ranges are stated in the tool descriptions and enforced (clamped, with a note) by the tool layer, not as JSON Schema bounds"}
    for e in S["expression"]:
        if e.get("state") == "Joy":
            e["posture"] = ("Tail wag at 3 Hz, +/-20 degrees (a sine peaks at 377 deg/s, under the 400 deg/s tail cap; revision A's 4 Hz +/-25 sat on the cap); "
                            "no hip bounce (no posture message for it)")
    S["expression_rules"].append("Arabic: Risha uses the masculine form for itself (agreeing with robot) and never guesses a listener's gender: it uses "
                                 "the person's own form, or neutral or plural forms")
    br = S["brain"]
    br["policy_defaults"] = {"monthly_spend_cap_usd": 30, "spend_warning_fraction": 0.8, "quiet_hours": "22:00-07:00 local (say forced soft at 30% volume; knock refused)",
                             "confirmation_valid_s": 30, "guests": ("conversation, timers, house controls and every body tool except changing the named places; "
                                                                    "leaving the pad needs the owner"),
                             "confirmation_prompt": "Says what will be sent and to whom (recipient and first words) before asking",
                             "sensitive_tools": ("Send, delete, share and payment rules are applied from a per-connector table before any real account "
                                                 "is attached; word matching on tool names is a fallback only")}
    br["safety_layers"][0] = br["safety_layers"][0] + (". Until the agent SDK offers the block-on-failure option (brief 04: version 0.2.177 or later), "
                                                       "the policy hook and can_use_tool deny on any error themselves (fail closed)")
    br["process_rule"] = ("bodyd is its own process; the agent SDK client never shares bodyd's event loop (an SDK start stalled a shared loop for 0.5 s "
                          "in the brain prototype, long enough to lose the link)")
    br["connection_loss_s"] = 12
    br["photo_frames"] = "After a turn with a photo the session is recycled between turns (fresh session, short text recap), so frames leave the history"
    br["voice_session_hidden_tools"] = ["say"]

    # ---- docs gaps: decision dates and owners; derived price figures
    due = ["week 4 (before the film is planned)", "week 1 (before anything is printed)", "month 4 (before founders' batch pre-orders)", "month 4",
           "week 6 (before leg hardware is built)", "week 1", "month 4 (before launch pricing; running cost not yet quoted)", "month 4",
           "week 1 (simulation starts in week 2)", "month 4", "month 4", "month 6 (after barge-in is proven)"]
    S["open_decisions"] = [d + (" [Decide by %s. Owner: founder.]" % due[i] if i < len(due) else " [Owner: founder.]") for i, d in enumerate(S["open_decisions"])]
    PR = S["price"]
    pe = S["bom_production_estimate"]["landed_usd"]
    pu = PR["per_unit_usd"]
    fixed = pu["fulfilment"] + pu["support"] + pu["security_update_reserve_5_years"]
    per1399 = round(0.03 * 1399) + round(0.06 * 1399) + fixed
    PR["contribution_usd_at_1399"] = {k: round(1399 - v - per1399) for k, v in pe.items()}
    PR["founders_batch_inventory_cash_usd"] = {"200_units": {k: round(200 * v) for k, v in pe.items()},
                                               "300_units": {k: round(300 * v) for k, v in pe.items()},
                                               "basis": "landed cost per unit x batch size; arithmetic on spec estimates"}

    ST["sensor_lead_note"] = ("The 40 mm bow lead covers the stop from 0.20 m/s with the worst-case 45 ms edge-to-brake time; it does not cover "
        "0.35 m/s (revision A's floor-confirmed cap), which simulated at -1 to -5 mm when the cliff sensors act alone")

    _replace_all(S, [
        ("Glide at 0.20 m/s, and 0.35 m/s where the depth sensor confirms 300 mm of floor", "Glide at 0.20 m/s, and 0.25 m/s where the depth sensor confirms 300 mm of floor"),
        ("; waddle and bank", "; waddle and bank (deferred: no protocol message in 1.0)"),
        ("At 0.35 m/s the bow cliff sensors alone cannot stop the robot at an edge; that speed depends on the depth sensor",
         "Resolved in revision B: the floor-confirmed cap is 0.25 m/s, from which the cliff sensors alone still stop with at least 10 mm (simulated worst case); 0.35 m/s would need a longer bow sensor lead"),
        ("may be removed only if 0.35 m/s (93 rpm) holds", "may be removed only if 0.25 m/s (66 rpm) holds"),
    ])


def _replace_all(o, pairs):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, str):
                for a, b in pairs:
                    v = v.replace(a, b)
                o[k] = v
            else:
                _replace_all(v, pairs)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str):
                for a, b in pairs:
                    v = v.replace(a, b)
                o[i] = v
            else:
                _replace_all(v, pairs)
