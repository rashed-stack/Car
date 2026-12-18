"""Sheet 03: joint and motion layout."""
import math
from .draft import Sheet, View, V, S, J, MIN_FONT, BL, BR, BB, TB_H, fnum


def axis_mark(sh, x, y, r=2.2):
    sh.circle(x, y, r, "thick")
    sh.circle(x, y, 0.5, "ahk")


def build():
    sh = Sheet("03", "Joint and motion layout", "1:2.5")
    k = 0.4
    gy = 140.0
    sv = View("side_left", 118, gy, k)
    tv = View("top", 318, 74, k)
    sh.cad_view("risha_glide_sit_side_left.svg", sv.ox, sv.oy, k, extra_cls="ghost")
    sh.cad_view("risha_glide_sit_top.svg", tv.ox, tv.oy, k, extra_cls="ghost")
    sh.line(sv((150, 0, 0))[0], gy, sv((-150, 0, 0))[0], gy, "thin")
    sh.view_label(sv.ox, gy + 9, "SIDE VIEW FROM LEFT, SITTING", "1:2.5. Pitch axes (along y) shown as points")
    sh.view_label(tv.ox, 136, "TOP VIEW", "1:2.5")

    def pitch(name, zero_page_deg, sign, r, lab_side, lab_dx, lab_dy, tag=None):
        j = J(name)
        o = j["origin_mm"]
        x, y = sv(o)
        axis_mark(sh, x, y)
        lo, hi = j["range_deg"]
        a0, a1 = zero_page_deg + sign * lo, zero_page_deg + sign * hi
        sh.arc_range(x, y, r, a0, a1, cls="acc")
        za = math.radians(zero_page_deg)
        sh.line(x, y, x + (r + 3) * math.cos(za), y + (r + 3) * math.sin(za), "ctr")
        sh.leader(x + 1.5 * (1 if lab_dx > 0 else -1), y, x + lab_dx, y + lab_dy, None,
                  val=V('RG(J("%s")["range_deg"])' % name, (tag or name.split("_")[0]) + " {} deg"))
    # zero directions in page degrees (0 = page right = robot -x, -90 = up)
    n1 = -90.0
    pitch("N1_neck_base_pitch", n1, -1, 12, 1, -30, 10)
    n1_neutral = float(J("N1_neck_base_pitch")["zero"].split("neutral S-pose is ")[1])
    pitch("N2_neck_elbow_pitch", n1 - n1_neutral, -1, 9, 1, 30, -6)   # in line with the lower link (N1 in the neutral S-pose)
    pitch("H2_head_pitch", 180.0, 1, 16, 1, -45, 18)
    pitch("C1_crest_privacy_lever", 0.0, -1, 10, 1, 30, 4, "C1 crest")
    pitch("HL_hip_left", 180.0, -1, 13, 1, -34, 16, "HL/HR hips")
    # wheels: continuous
    for nm, lab, dx, dy in (("DL_wheel_left", "DL/DR wheels, continuous", -20, 4), ("TW_tail_wheel", "TW tail wheel, passive", 20, 12)):
        x, y = sv(J(nm)["origin_mm"])
        axis_mark(sh, x, y)
        sh.leader(x, y + 2, x + dx, y + dy + 4, lab)
    # H1 yaw axis and H3 roll axis as lines in the side view
    j1 = J("H1_head_yaw"); o = j1["origin_mm"]; a = j1["axis"]
    p0, p1 = sv([o[i] - 22 * a[i] for i in range(3)]), sv([o[i] + 60 * a[i] for i in range(3)])
    sh.line(p0[0], p0[1], p1[0], p1[1], "ctr")
    sh.leader(p1[0], p1[1], p1[0] - 22, p1[1] - 6, None, val=V('J("H1_head_yaw")["axis"]', "H1 yaw axis {}", 3))
    j3 = J("H3_head_roll"); o3 = j3["origin_mm"]
    q0, q1 = sv((o3[0] - 30, 0, o3[2])), sv((o3[0] + 75, 0, o3[2]))
    sh.line(q0[0], q0[1], q1[0], q1[1], "ctr")
    sh.leader(q1[0] + 1, q1[1], q1[0] - 4, q1[1] + 34, "H3 roll axis (x)")
    # T1 axis (z) in side view
    jt = J("T1_tail_wag")["origin_mm"]
    t0, t1 = sv((jt[0], 0, jt[2] - 14)), sv((jt[0], 0, jt[2] + 22))
    sh.line(t0[0], t0[1], t1[0], t1[1], "ctr")
    sh.leader(t1[0], t1[1], t1[0] + 12, t1[1] - 8, "T1 tail axis (z)")
    # ---- top view
    x, y = tv(jt)
    axis_mark(sh, x, y)
    sh.arc_range(x, y, 14, -30, 30, cls="acc")
    sh.line(x, y, x + 17, y, "ctr")
    sh.leader(x + 14, y - 6, x + 20, y - 18, None, val=V('RG(J("T1_tail_wag")["range_deg"])', "T1 {} deg"))
    x, y = tv(j1["origin_mm"])
    axis_mark(sh, x, y)
    sh.arc_range(x, y, 26, 180 - 150, 180 + 150, cls="acc")
    sh.line(x, y, x - 29, y, "ctr")
    sh.leader(x - 18, y - 19, x - 30, y - 30, None, val=V('RG(J("H1_head_yaw")["range_deg"])', "H1 {} deg (about its tilted axis)"))
    for nm in ("HL_hip_left", "HR_hip_right", "DL_wheel_left", "DR_wheel_right"):
        o = J(nm)["origin_mm"]
        a_, b_ = tv((o[0], o[1] - 18 * (1 if o[1] > 0 else -1) * 0 - 10, 0)), tv((o[0], o[1] + 22 * (1 if o[1] > 0 else -1), 0))
        sh.line(a_[0], a_[1], b_[0], b_[1], "ctr")
    o = J("TW_tail_wheel")["origin_mm"]
    a_, b_ = tv((o[0], -20, 0)), tv((o[0], 20, 0))
    sh.line(a_[0], a_[1], b_[0], b_[1], "ctr")
    q0, q1 = tv((o3[0] - 30, 0, 0)), tv((o3[0] + 100, 0, 0))
    sh.line(q0[0], q0[1], q1[0], q1[1], "ctr")
    hp = tv(J("HL_hip_left")["origin_mm"]); wp = tv(J("DL_wheel_left")["origin_mm"])
    sh.leader(hp[0], hp[1] + 4, hp[0] + 16, hp[1] + 26, "hip axes y = +/-53")
    sh.leader(wp[0], wp[1] + 4, wp[0] - 6, wp[1] + 26, "wheel axes")
    # ---- table
    rows = []
    for j in S["joints"]:
        n = j["name"]
        q = 'J("%s")' % n
        if "speed_cap_deg_s" in j:
            sp = V(q + '["speed_cap_deg_s"]', "{} deg/s")
        elif "speed_cap_floor_confirmed_m_s" in j:
            sp = V('fnum(%s["speed_cap_m_s"], 2) + " / " + fnum(%s["speed_cap_floor_confirmed_m_s"], 2)' % (q, q), "{} m/s")
        elif "speed_cap_m_s" in j:
            sp = V(q + '["speed_cap_m_s"]', "{} m/s", 2)
        else:
            sp = "-"
        if "torque_cap_fraction" in j:
            tc = V(q + '["torque_cap_fraction"]', "{} of stall", 2)
        elif "current_cap_A" in j:
            tc = V(q + '["current_cap_A"]', "{} A current", 2)
        else:
            tc = "-"
        rng = "continuous" if j.get("continuous") else V('RG(%s["range_deg"])' % q)
        rows.append([n, j["parent"], j["child"], j["actuator"], V(q + '["origin_mm"]'), rng, sp, tc,
                     V(q + '["required_peak_torque_Nm"]', "{}", 3), V(q + '["required_continuous_torque_Nm"]', "{}", 3)])
    cols = [("Joint", 44, "l"), ("Parent", 30, "l"), ("Child", 33, "l"), ("Actuator", 64, "l"), ("Origin mm", 33, "l"),
            ("Range deg", 24, "l"), ("Speed cap", 22, "l"), ("Torque cap", 30, "l"), ("Req. peak", 18, "r"), ("Req. cont.", 18, "r")]
    y0 = 160
    yb = sh.table(BL + 4, y0, cols, rows, header=[c[0] for c in cols], size=MIN_FONT, lead=1.15, pad=0.9)
    yn = sh.mtext(BL + 4, yb + 5, "Senses: right-hand about the spec axis for every joint. H2's axis points to the robot's right, so positive H2 looks up. "
                  "Required torques are spec estimates; the wheel figures are bench-gate requirements, not datasheet values. "
                  "Wheel speed cap: cliff sensors only / with the depth sensor confirming floor.", 192)
    # neck and head envelope (revision B): what the spine accepts in a normal build
    kx = 346
    sh.text(kx, 164, "NECK AND HEAD ENVELOPE", 4.0, bold=True)
    env = 'S["safety_limits"]["neck_head_keepout"]["envelope_deg"]'
    rows = [["N1", V('RG(%s["N1"])' % env)], ["N2", V('RG(%s["N2"])' % env)], ["N1 + N2", V(env + '["N1_plus_N2_max"]', "at most {}")],
            ["H1", V('RG(%s["H1"])' % env)], ["H3", V('RG(%s["H3"])' % env)],
            ["H2 from", V(env + '["H2"][0]')], ["H2 up to", V('fnum(%s["H2_max_base"], 3) + " - " + fnum(%s["H2_per_abs_H1"], 3) + " |H1| - " + fnum(%s["H2_per_abs_H3"], 3) + " |H3|"' % (env, env, env))]]
    yy = sh.table(kx, 167, [("Joint", 16, "l"), ("Accepted, deg", 45, "l")], rows, header=["Joint", "Accepted, deg"], lead=1.12, pad=0.8)
    sh.mtext(kx, yy + 4.5, "Normal builds: the spine refuses a neck or head target outside this box (OUT_OF_ENVELOPE). Tuck, preen and knock run only as spine posture sequences. Sampled in the CAD, not on hardware.", 61)
    return [sh]
