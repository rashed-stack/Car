#!/usr/bin/env python3
"""Final-fix lane: the spec changes that answer the final audit (AUDIT-FINAL.md, findings F1, F5, F7, F9, F10).

    python3 tools/build_finalfix_patch.py <spec after proposals/final.patch.json> [<out patch>]

Default output: proposals/finalfix.patch.json. Every "old" value is read from the spec the patch is built against, and
every figure written is computed here from the spec (derived values are never typed):
- F1: the loop rule's single-gap limit goes from 15 ms to 10 ms (realtime_controller.loop_timing.max_single_gap_ms).
  With no gap above 10 ms no 10 ms cliff mark is skipped, so the second confirming reading comes at most
  2 x 10 + 10 ms after the reading before the edge: worst edge-to-brake = 2 x 10 + 10 + 5 + 20 = 55 ms (one figure,
  safety_limits.cliff.worst_case_edge_to_brake_ms). The stopping distances and the tail-swing figures are recomputed
  with it (closed form, the same formula budgets.py checks). The margins stay simulated at 60 ms.
- F5: the stop button removes hub-motor power; the wheels coast. brake_rule and stop_kinds no longer call it a braked
  stop; stop_button says what the hub motors do; open decision 38 asks the founder.
- F7: deadline_basis states the uneven-tick worst case the loop rule allows (6 ticks of at most 10 ms).
- F9: decision 22's 'full range' and audit.still_open[2]'s 'revision B CAD'.
- F10: decision 26 names the H2 servo's +35 degree end stop (a touch in the 3D model).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_patch as AP  # noqa: E402

SPEC = sys.argv[1]
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(HERE), "proposals", "finalfix.patch.json")
s = json.load(open(SPEC))
g = lambda p: AP.get(s, p)  # noqa: E731
ops = []


def op_set(path, new, why, src):
    old = g(path)
    if old == new:
        return
    ops.append({"op": "set", "path": path, "old": old, "new": new, "why": why, "source": src})
    _advance()


def _advance():
    """Later operations read the spec as the earlier ones leave it (two edits of one text chain)."""
    global s
    s = AP.apply_ops(s, ops[-1:])


def op_add(path, new, why, src):
    ops.append({"op": "add", "path": path, "new": new, "why": why, "source": src})
    _advance()


def repl(path, old_txt, new_txt, why, src, count=1):
    t = g(path)
    k = t.count(old_txt)
    assert k == count, "%s: %r found %d times (expected %d)" % (path, old_txt[:80], k, count)
    op_set(path, t.replace(old_txt, new_txt), why, src)


def r1(x):
    return round(x + 1e-9, 1)


assert len(g("open_decisions")) == 37, "expected 37 open decisions before this patch"
LT = g("realtime_controller.loop_timing")
CL = g("safety_limits.cliff")
W = g("safety_limits.wheels")
ST = g("stability")
HB = g("safety_limits.brain_heartbeat")
SB = HB["sit_budget_ms"]
assert CL["worst_case_edge_to_brake_ms"] == 45 and "any single gap is above 15 ms (three ticks)" in LT["late_rule"], "spec is not the one the final audit read"

# ------------------------------------------------------------------ F1: loop rule and the one edge-to-brake figure
GAP = 10                                     # two ticks of the 5 ms nominal loop
assert GAP <= CL["sensor_sample_period_ms"], "with a gap longer than the sample period a 10 ms mark can be skipped"
E2B = CL["confirm_readings"] * CL["sensor_sample_period_ms"] + GAP + CL["sensor_latency_ms"] + CL["reaction_ms"]
E2B_EVEN = CL["confirm_readings"] * CL["sensor_sample_period_ms"] + CL["sensor_latency_ms"] + CL["reaction_ms"]
SIM_MS = 60
assert E2B <= SIM_MS, E2B
op_add("realtime_controller.loop_timing.max_single_gap_ms", GAP,
       "The loop rule's single-gap limit as a number, so budgets.py and the firmware read one figure; 10 ms (two ticks) keeps every 10 ms cliff mark.", "F1")
repl("realtime_controller.loop_timing.late_rule", "or when any single gap is above 15 ms (three ticks)",
     "or when any single gap is above %d ms (two ticks of the %g ms loop; max_single_gap_ms)" % (GAP, LT["nominal_period_ms"]),
     "Final audit F1: with a 15 ms single gap a burst of slow ticks let the cliff edge-to-brake time reach 69.5 ms; 10 ms bounds it at 55 ms.", "F1")
op_set("realtime_controller.loop_timing.why",
       "The brain-lost budget (tick_allowance) was measured in the firmware host simulation at loop periods of 5, 6 and 7 ms. "
       "The edge margins were simulated with a %d ms edge-to-brake time, not with a loop period. With no gap above %d ms no %g ms cliff mark is skipped, "
       "so the second confirming reading comes at most %g ms after the reading before the edge: edge-to-brake at most %d ms "
       "(safety_limits.cliff.worst_case_edge_to_brake_ms; %d ms on an even %g ms loop), inside the %d ms simulated, by arithmetic and not simulated. "
       "A search over tick sequences that obey this rule found 54.5 ms at worst; with the earlier 15 ms single-gap limit it found 69.5 ms (final audit F1). "
       "A mean above %g ms, or one gap above %d ms, and the spine stops and sits instead of running on figures that were never checked"
       % (SIM_MS, GAP, CL["sensor_sample_period_ms"], CL["confirm_readings"] * CL["sensor_sample_period_ms"] + GAP, E2B, E2B_EVEN, LT["nominal_period_ms"], SIM_MS,
          LT["design_limit_period_ms"], GAP),
       "Final audit F1: one edge-to-brake figure (the worst case the loop rule allows) instead of 45 ms 'worst case' and 53 ms.", "F1")
op_set("realtime_controller.loop_timing.cliff_sampling_rule",
       LT["cliff_sampling_rule"] + ". Under the loop rule (no gap above %d ms) each read comes less than %d ms after its mark, so no mark is skipped" % (GAP, GAP),
       "Final audit F1: the reason the 55 ms bound holds.", "F1")
op_set("safety_limits.cliff.worst_case_edge_to_brake_ms", E2B,
       "Final audit F1: the worst case the loop rule allows (2 x 10 ms readings + 10 ms single-gap jitter + 5 ms latency + 20 ms reaction); was 45 ms, which held only for an even 5 ms loop.", "F1")
op_set("safety_limits.cliff.timing_basis",
       "Assumed for a VL6180X-class single-zone sensor ranging continuously at 100 Hz with a 5 ms maximum convergence time (a lost floor reports as no convergence after that time); "
       "worst case: the edge is crossed just after a reading, two more readings on the %g ms time base confirm it (%g ms), a read falls on the first loop tick at or after its mark, "
       "which the loop rule lets be up to %d ms late (realtime_controller.loop_timing.max_single_gap_ms), %g ms latency, %g ms spine reaction: %d ms (%d ms on an even %g ms loop). "
       "The edge margins were simulated at %d ms. Unverified until the cliff sensor is on the bench"
       % (CL["sensor_sample_period_ms"], CL["confirm_readings"] * CL["sensor_sample_period_ms"], GAP, CL["sensor_latency_ms"], CL["reaction_ms"], E2B, E2B_EVEN,
          LT["nominal_period_ms"], SIM_MS),
       "Final audit F1: the timing basis adds the loop jitter the rule allows.", "F1")
t = E2B / 1000.0
brk = W["brake_m_s2"]
stop = lambda v, b=brk: 1000 * (v * t + v * v / (2 * b))  # noqa: E731
SD = ST["stop_distance_mm"]
for k in SD:
    if k == "tail_swing_at_yaw_cap":
        vt = ST["tail_swing_radius_mm"] / 1000.0 * math.radians(W["yaw_rate_deg_s"])
        new = r1(stop(vt))
    elif k.startswith("slope_mode_"):
        v, b = k[len("slope_mode_"):].split("_at_")
        b = float(b)
        assert abs(float(v) - W["slope_mode"]["speed_m_s"]) < 1e-9 and abs(b - W["slope_mode"]["brake_m_s2"]) < 1e-9, k
        new = r1(stop(float(v), b))
    else:
        new = r1(stop(float(k.split("_")[1])))
    op_set("stability.stop_distance_mm[\"%s\"]" % k, new, "Closed-form stop recomputed with the %d ms worst-case edge-to-brake time (final audit F1)." % E2B, "F1")
repl("stability.stop_distance_basis", "t = the worst-case edge-to-brake time 45 ms (safety_limits.cliff.worst_case_edge_to_brake_ms; revision A used 20 ms)",
     "t = the worst-case edge-to-brake time %d ms (safety_limits.cliff.worst_case_edge_to_brake_ms; revision B used 45 ms, revision A 20 ms)" % E2B,
     "Final audit F1: one edge-to-brake figure.", "F1")
repl("stability.sensor_lead_note", "with the worst-case 45 ms edge-to-brake time", "with the worst-case %d ms edge-to-brake time" % E2B,
     "Final audit F1: one edge-to-brake figure.", "F1")
lead_t = ST["sensor_lead_mm"]["stern_outboard_of_tail_contact"]
marg = {}
for yaw in (90, 65, W["yaw_rate_deg_s"]):
    marg[yaw] = r1(lead_t - stop(ST["tail_swing_radius_mm"] / 1000.0 * math.radians(yaw)))
op_set("stability.tail_swing_margin_mm", marg[W["yaw_rate_deg_s"]], "Recomputed with the %d ms worst-case edge-to-brake time (final audit F1)." % E2B, "F1")
repl("stability.tail_swing_rule", "At revision A's 90 deg/s this leaves 0.95 mm; at 65 deg/s it leaves 11.6 mm, at revision C's 50 deg/s 16.9 mm",
     "With revision C's worst-case timing (%d ms): at revision A's 90 deg/s this would leave %s mm and at revision B's 65 deg/s %s mm (both under the rule); "
     "at revision C's %g deg/s %s mm (revision B's 45 ms gave 0.95, 11.6 and 16.9 mm)" % (E2B, "%g" % marg[90], "%g" % marg[65], W["yaw_rate_deg_s"], "%g" % marg[W["yaw_rate_deg_s"]]),
     "Final audit F1: the closed-form tail-swing figures with the one edge-to-brake figure.", "F1")
note = "edge-to-brake 45 and 60 ms (60 ms covers the %d ms worst case the loop rule allows, cliff.worst_case_edge_to_brake_ms)" % E2B
repl("safety_limits.cliff.worst_case_basis", "edge-to-brake 45 and 60 ms", note, "Final audit F1: says which simulated time covers the worst case.", "F1")
repl("stability.edge_stop_margin_mm.basis", "edge-to-brake 45 and 60 ms", note, "Final audit F1: says which simulated time covers the worst case.", "F1")
repl("decision_log[7].chosen", "with the 45 ms worst-case timing", "with the worst-case edge-to-brake timing (45 ms in revision B, %d ms in revision C)" % E2B,
     "Final audit F1: the figure the decision quoted is no longer the worst case.", "F1")

# ------------------------------------------------------------------ F7: uneven ticks in the brain-lost budget
six = 6 * GAP
worst_uneven = HB["lost_ms"] + SB["total"] - SB["tick_allowance"] + six
assert worst_uneven <= SB["deadline"], worst_uneven
repl("safety_limits.brain_heartbeat.deadline_basis", "(100 ms to spare at loop periods up to the 7 ms design limit, realtime_controller.loop_timing)",
     "(%d ms to spare at an even loop up to the %g ms design limit, realtime_controller.loop_timing; the loop rule lets six ticks take up to %d ms when they are uneven "
     "(no gap above %d ms), which gives %d ms, still %d ms inside the deadline: arithmetic, not simulated)"
     % (SB["deadline"] - HB["lost_ms"] - SB["total"], LT["design_limit_period_ms"], six, GAP, worst_uneven, SB["deadline"] - worst_uneven),
     "Final audit F7: the 42 ms tick allowance assumes even 7 ms ticks; state the uneven worst case.", "F7")

# ------------------------------------------------------------------ F5: the stop button removes wheel power
repl("safety_limits.wheels.brake_rule", "Emergency stops (cliff, tilt, slope, stop button, brain lost) apply 2.0 m/s2 at once;",
     "Emergency stops (cliff, tilt, slope, brain lost) apply 2.0 m/s2 at once. The stop button is not a braked stop: it removes the hub motors' power "
     "(safety_limits.stop_button) and the wheels coast (open decision 38);",
     "Final audit F5: the button cuts MOTOR_ENABLE, so the spine cannot brake the wheels after a press.", "F5")
repl("safety_limits.wheels.stop_kinds", "every fault, STOP, the stop button and a lost brain link.",
     "every fault, STOP and a lost brain link. Power cut (no brake): the stop button opens MOTOR_ENABLE at once; the hub motors' integrated drives lose power "
     "and give no designed braking torque, so the wheels coast and the cliff reflex cannot brake them (any drag from the unpowered drives is unverified; not simulated; "
     "open decision 38).",
     "Final audit F5: the stop button is a power cut, not a 2.0 m/s2 stop.", "F5")
repl("safety_limits.wheels.stop_kinds", "The brake rule's five named emergency causes are examples", "The brake rule's four named emergency causes are examples",
     "Final audit F5: the stop button left the list.", "F5")
op_set("safety_limits.stop_button", g("safety_limits.stop_button") + ". What the wheels do: with MOTOR_ENABLE open the hub motors' integrated drives are unpowered "
       "and give no designed braking torque, so a moving robot coasts to a stop on rolling drag (distance not measured: the week-2 hub-motor bench G0 measures the "
       "coast-down from 0.15 and 0.18 m/s), and neither the 2.0 m/s2 brake nor the wheel hold (posture.wheel_hold) acts; open decision 38",
       "Final audit F5: state what the hub motors do with power removed.", "F5")
op_add("open_decisions[+]",
       "Stop button while driving: the button opens MOTOR_ENABLE in hardware, so the hub motors lose power and the wheels coast; the spine cannot brake them "
       "(safety_limits.stop_button). Pressed while the robot drives toward a desk edge at up to %g m/s it may roll further than the %d mm the braked stop needs "
       "(coast-down not measured, not simulated). Accept the plain power cut (the person pressing is at the robot), or make the button brake first: the sense "
       "contact makes the spine brake at %g m/s2 and a hardware delay (about 0.2 s; one timer part, not quoted) opens MOTOR_ENABLE after, or choose hub-motor drives "
       "that short-brake when unpowered (bench G0 checks). Default: the power cut as built, with the coast-down measured on bench G0. "
       "[Decide before the spine carrier board. Owner: founder, with the lead.]"
       % (W["speed_floor_confirmed_m_s"], round(stop(W["speed_floor_confirmed_m_s"])), brk),
       "Final audit F5: the stop button's behaviour at a desk edge is the founder's call.", "F5")

# ------------------------------------------------------------------ F9: two stale lines
repl("open_decisions[21]", "so the head can nod its full range,",
     "so the head pitch joint keeps room for its -30 to +35 degree travel (commanded head pitch is still held to %g to +%g degrees, decision 26),"
     % (g("safety_limits.neck_head_keepout.envelope_deg.H2")[0], g("safety_limits.neck_head_keepout.envelope_deg.H2_max_base")),
     "Final audit F9: the smaller speaker alone no longer gives the full range (decision 26 sets it).", "F9")
repl("audit.still_open[2]", "Head packaging is checked in the revision B CAD (cad/check.py head sweep over H1 -150..150, H2 -30..35, H3 -20..20; cad/keepout.py for the neck and head envelope)",
     "Head packaging is checked in the revision C CAD (cad/check.py head sweep over H1 -150..150, H2 -30..35, H3 -20..20; cad/margin.py; cad/keepout.py for the neck and head envelope; "
     "the real-gap map in safety_limits.neck_head_keepout.head_clearance)",
     "Final audit F9: the check named is the revision C one.", "F9")

# ------------------------------------------------------------------ F10: the H2 end stop on decision 26
HC = g("safety_limits.neck_head_keepout.head_clearance")["gap_mm_by_H2_deg"]
repl("open_decisions[25]", " Default: 29 degrees.",
     " Separately, the pitch motor's own hard stop at +35 degrees is a touch in the 3D model (%s mm; %s mm at -30): commanded pitch never goes there, but whether "
     "the joint range becomes -30 to 31 or the parts move is the mechanical owner's call (safety_limits.neck_head_keepout.head_clearance.joint_end_stops). Default: 29 degrees."
     % ("%.2f" % HC["35"], "%.2f" % HC["-30"]),
     "Final audit F10: the H2 end-stop touch belongs with decision 26.", "F10")

json.dump(ops, open(OUT, "w"), indent=1, ensure_ascii=False)
open(OUT, "a").write("\n")
print("%d operations -> %s" % (len(ops), OUT))
print("edge-to-brake %d ms (even loop %d ms); stop distances %s; tail swing margin %s; brain lost uneven worst %d ms" % (
    E2B, E2B_EVEN, {k: o["new"] for k, o in ((o["path"].split(".")[-1], o) for o in ops if o["path"].startswith("stability.stop_distance_mm"))}, marg, worst_uneven))
