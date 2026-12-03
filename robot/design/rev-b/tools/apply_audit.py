"""Revision B, after the independent audit (AUDIT.md): must-fix MF1-MF3 and the small should-fix items.

Called by tools/apply_spec.py after apply_part2.after_totals and before the scrub. Every change here has a row in
CHANGES.md under "After audit" (ids AF1...). Figures from the CAD keep-out check are read from tools/keepout.json
(written by hand from cad/out/keepout-check.json) when present.
"""
import copy
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REVA = os.path.join(HERE, "..", "..", "spec.json")

YAW_CAP_DEG_S = 65.0


def after_audit(S):
    A = json.load(open(REVA))
    SL = S["safety_limits"]
    ST = S["stability"]
    CL = SL["cliff"]
    W = SL["wheels"]
    brk = W["brake_m_s2"]
    tw = CL["worst_case_edge_to_brake_ms"] / 1000.0
    mass_kg = S["mass_rollup_g"]["design_mass"] / 1000.0

    def stop_mm(v):
        return round(1000 * (v * tw + v * v / (2 * brk)), 1)

    # ---- AF1 (MF1): yaw cap from the tail swing with the 45 ms edge-to-brake time
    yaw_a = A["safety_limits"]["wheels"]["yaw_rate_deg_s"]                    # 90
    v_tail_a = A["stability"]["tail_swing_speed_m_s_at_yaw_cap"]               # 0.251
    r_tail = v_tail_a / math.radians(yaw_a)                                    # 0.1598 m, revision A's own figure
    W["yaw_rate_deg_s"] = YAW_CAP_DEG_S
    v_exact = r_tail * math.radians(YAW_CAP_DEG_S)
    v_tail = round(v_exact, 3)
    ST["tail_swing_radius_mm"] = round(1000 * r_tail, 1)
    ST["tail_swing_speed_m_s_at_yaw_cap"] = v_tail
    lead_side = ST["sensor_lead_mm"]["stern_outboard_of_tail_contact"]
    ST["stop_distance_mm"] = {
        "forward_0.20": stop_mm(0.20),
        "forward_0.25": stop_mm(0.25),
        "reverse_0.05": stop_mm(0.05),
        "tail_swing_at_yaw_cap": stop_mm(v_exact),
        "forward_0.35": stop_mm(0.35),        # revision A's floor-confirmed cap, for comparison only
        "reverse_0.10": stop_mm(0.10),        # revision A's reverse cap, for comparison only
    }
    ST["stop_distance_basis"] = ("Closed form v x t + v^2 / (2 x 2.0 m/s2) with t = the worst-case edge-to-brake time %d ms "
                                 "(safety_limits.cliff.worst_case_edge_to_brake_ms; revision A used 20 ms). forward_0.35 and reverse_0.10 are "
                                 "revision A's caps, kept for comparison only. The tail swing figure takes the tail-wheel contact as decelerating "
                                 "at 2.0 m/s2, which is conservative: on a turn on the spot the drive wheels brake at 2.0 m/s2 at 72 mm from the "
                                 "turn centre, so the tail at %.0f mm slows at about %.1f m/s2" % (
                                     CL["worst_case_edge_to_brake_ms"], 1000 * r_tail, brk * r_tail / 0.072))
    ST["tail_swing_margin_mm"] = round(lead_side - 1000 * (v_exact * tw + v_exact ** 2 / (2 * brk)), 1)
    sm = json.load(open(os.path.join(HERE, "sim_measured.json"))).get("spin_edge") if os.path.exists(os.path.join(HERE, "sim_measured.json")) else None
    if sm:
        ST["tail_swing_simulated_mm"] = {"worst_at_yaw_cap": sm.get("worst_mm_%g" % YAW_CAP_DEG_S), "worst_at_90_deg_s_revision_A": sm.get("worst_mm_90"),
                                         "runs_each": sm.get("runs_%g" % YAW_CAP_DEG_S), "any_fell": sm.get("any_fell"),
                                         "basis": ("design/rev-b/sim exp_glide.py spin_edge: turn on the spot beside a straight desk edge 90, 115 or 140 mm "
                                                   "from the turn centre, crossed after 30 or 60 degrees of turn; design and hard-cap mass; floor friction 0.5 "
                                                   "and 1.0; two sampling phases; brake rule 2.0 m/s2 at the tyre. Minimum over both tyres and the tail roller "
                                                   "of the contact-to-edge distance after the stop. Yaw ramp and contact model are estimates")}
    ST["tail_swing_rule"] = ("Turning on the spot, the stern cliff sensor (28 mm outboard of the tail-wheel contact) must stop the tail swing "
                             "with at least the reversing margin (safety_limits.cliff.min_axle_to_edge_mm_reversing, 10 mm), closed form, "
                             "worst-case timing. At revision A's 90 deg/s this leaves %.2f mm; at %d deg/s it leaves %.1f mm (simulation: stability.tail_swing_simulated_mm)" % (
                                 lead_side - 1000 * (v_tail_a * tw + v_tail_a ** 2 / (2 * brk)), YAW_CAP_DEG_S, ST["tail_swing_margin_mm"]))
    ST["kinetic_energy_J"]["0.25"] = round(0.5 * mass_kg * 0.25 ** 2, 3)
    for d in S["decision_log"]:
        if d.get("chosen", "").endswith("yaw rate capped at 90 deg/s"):
            d["chosen"] = d["chosen"].replace("yaw rate capped at 90 deg/s", "yaw rate capped at 90 deg/s (65 deg/s in revision B, so the "
                                                                              "stern pair stops the tail swing with the 45 ms worst-case timing)")

    # ---- AF3 (MF3): keel interface back to revision A, byte for byte where revision A had a value
    ki_a = A["keel_interface"]["identity_chip"]
    S["keel_interface"]["identity_chip"] = copy.deepcopy(ki_a)
    S["realtime_controller"]["identity_chip_layout_proposed"] = (
        "Firmware proposal, not part of the keel interface until the lead approves it: bytes 0-1 'R' 'B'; 2 layout version (1); 3 body type; "
        "4 hardware revision; 5-12 serial; 13-16 CRC-32 (IEEE 802.3, the checksum keel_interface.identity_chip names) of bytes 0-12, low "
        "byte first; pack and calibration records follow from byte 20, each ending in its own CRC-32. Wrong magic, version or CRC: "
        "BAD_CHECKSUM. The firmware's CRC-16 layout must change to this")
    cl_ = S["keel_interface"].get("connector_layout")
    if cl_:
        cl_["status"] = ("Revision B addition: revision A named the 14 pins and the 24 x 12 window but not the pin positions. The pitch is from "
                         "memory; check it against a real Micro-Fit 3.0 housing and header before the plates are cut. Needs the lead's approval "
                         "as an addition to the keel interface")
    mn = S["keel_interface"]["mechanical"].get("numbers")
    if mn is not None:
        S["keel_interface"]["mechanical"]["numbers_basis"] = ("Revision B addition: the same figures as revision A's text (dowels at x = +30 and "
                                                              "-30, 4 mm; plates 4 and 3 mm; window 24 x 12 at (0, +26)), written as numbers")

    # ---- AF2 (MF2): neck and head keep-out enforced by the spine on joint targets
    KO = _keepout()
    if KO:
        SL["neck_head_keepout"] = KO
        rc = S["realtime_controller"]
        rc["rule"] = ("Final say on all motion. Accepts intent frames with an expiry of at most 250 ms. Neck, head and tail targets (N1, N2, H1, "
                      "H2, H3, T1) are intent frames in every build (clamped target, duration, expiry), but a neck or head target is accepted "
                      "only inside the CAD-verified envelope of safety_limits.neck_head_keepout (otherwise refused, OUT_OF_ENVELOPE); the "
                      "named postures outside it (tuck, preen, knock) run only as spine-owned posture sequences along their verified paths. "
                      "Direct hip targets only in development builds with a jumper fitted; Wade leg targets are not on this link. "
                      "Revision A allowed raw joint targets only in development builds with a jumper: this is a declared loosening, "
                      "mitigated by the keep-out (CHANGES.md AF2)")
        tl = {t["name"]: t for t in S["body_tools"]}
        if "look" in tl:
            tl["look"]["limits"] = tl["look"]["limits"] + (". Targets outside the neck and head envelope (safety_limits.neck_head_keepout) "
                                                           "are refused by the spine; the tool clamps to the envelope first and says so")
        for i, s in enumerate(S["brain"]["skills"]):
            if s.startswith("Every clip is checked three times"):
                S["brain"]["skills"][i] = s + (" The spine's check includes the neck and head envelope (safety_limits.neck_head_keepout), "
                                              "so a clip that leaves it is refused even if the dry run misses it")
        ep = S["expressive_poses_deg"]
        ep["_basis"] = ("Revision B: named sitting poses (degrees; joints not listed stay at the neutral S-pose, head joints at 0). Each is inside "
                        "the controller clamp (range less 2 degrees) and free of collision in the revision B CAD (cad/expressive.py). The "
                        "spine refuses neck and head targets outside safety_limits.neck_head_keepout; tuck, preen and knock lie outside it and "
                        "run only as spine-owned posture sequences (cad/keepout.py checks their paths)")

    # ---- AF4-AF12: should-fix items
    for r in S["risks"]:
        if r["risk"].startswith("Mass creep: 2.54 kg design"):
            r["risk"] = "Mass creep: %.3f kg design against a 2.75 kg cap on wheels; %.2f kg against 2.80 kg on legs" % (
                mass_kg, S["undercarriages"]["wade"]["mass_g"]["design_mass_with_duck"] / 1000.0)
    so = S["audit"]["still_open"]
    for i, s in enumerate(so):
        if "neck sweep through +/-45 degrees of pitch" in s:
            so[i] = ("Head packaging is checked in the revision B CAD (cad/check.py head sweep over H1 -150..150, H2 -30..35, H3 -20..20; "
                     "cad/keepout.py for the neck and head envelope); the rear-firing speaker (61.4 cc net chamber) still needs the week-3 and "
                     "week-4 gates; the chest audio module remains the fallback")
    for p in S["privacy_crest"]:
        if p["camera"].startswith("Covered by the blade"):
            p["camera"] = p["camera"].replace("Covered by the blade", "Covered by the shutter slide")
    WE = S["undercarriages"]["wade"]["envelope_with_duck_mm"]
    WE["height_ready_stance_crest_flat"] = 446.0          # 442 (revision A) + 4: the duck's crest-flat height went 286 -> 290
    WE["basis"] = ("Ready stance = the Wade carriage under the revision A duck (156 mm) plus the revision B duck: 309 crest up, 290 crest flat. "
                   "The walking-carriage heights (406 / 392) are revision A's: the neck was respaced in revision B and the Wade CAD was not "
                   "rebuilt; recompute at APPLY.md step 2")
    slp = SL["slope"]
    slp["first_failure_by_friction_deg"] = {"0.5": 14.0, "0.4": 12.0, "0.3": 10.0}
    slp["basis"] = ("On the simulated tilt table the first failure is not a tip but a slide: the uphill tyre unloads and slides and the robot "
                    "yaws downhill about the omni tail wheel, from 14.0 degrees (tall pose, side slope, floor friction 0.5; 21.8 degrees "
                    "standing with friction 1.5). The factor of 2 to the 7 degree rule holds at floor friction 0.5 and above; at 0.4 the first "
                    "failure is 12.0 degrees (1.7 times) and at 0.3 it is 10.0 degrees (1.4 times; rear lift-off from 11.6) (audit runs, "
                    "evidence/audit/lowmu_tilt.py, re-run in evidence/final). The rule is kept at 7 degrees: lowering it to keep a factor "
                    "of 2 at friction 0.3 would put it at the day-one 5 degree rating. Simulated only; surface friction is not measured")
    CL["bench_confirmation"] = ("The reversing margin (simulated worst 10.1 mm against the 10 mm rule) rests on the assumed 45 ms edge-to-brake "
                                "time. Each extra 10 ms costs 0.5 mm at 0.05 m/s. The week-7 edge programme measures the edge-to-brake time on "
                                "the bench; if it is over 45 ms the reverse cap is re-derived before the robot reverses near an edge")
    for p in S["parts"]:
        if p["name"] == "glide_tub":
            p["mass_basis"] = ("Estimate: 76.4 g modelled in the revision B CAD plus 22 g of ribs, bosses and inserts not modelled. It may grow "
                               "toward revision A's 120 g or the 138 g surface-times-wall estimate; the 245 g headroom to the 2750 g cap covers it. "
                               "Weigh at week 5")
    od = S["open_decisions"]
    if od and od[0].startswith("Is a week-12 film"):
        od[0] = od[0].replace(" [Decide by", " Until the founder decides, the stricter rule holds: legs are not mentioned in public until gate "
                                             "GL5 is passed, so the leg segment of the film stays internal. [Decide by")
    wv = S["mobility"]["week_12_video"]
    wv[0] = wv[0].replace("sits, stands, glides, waddles, refuses a desk edge", "sits, stands, glides, refuses a desk edge")
    wv[1] = wv[1] + " Internal only until the founder decides open decision 1 (legs are not mentioned in public until gate GL5)"
    for i, s in enumerate(S["brain"]["skills"]):
        if "Six ship with it:" in s:
            S["brain"]["skills"][i] = s + (" Six more may ship as small built-in skills if the persona package's set is adopted (low-battery pad, "
                                           "show-and-tell, guest welcome, quiet hours, read message, teach a place); the founder decides")
    return S


def _keepout():
    p = os.path.join(HERE, "keepout.json")
    if not os.path.exists(p):
        return None
    return json.load(open(p))
