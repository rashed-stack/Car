"""Sheet 09: sensor placement and fields of view."""
import math
from .draft import Sheet, View, V, S, SN, MIN_FONT

CL = 'S["safety_limits"]["cliff"]'


def cone(sh, v, o, d_pitch_deg, half_deg, L, cls="fov"):
    """Wedge in a side or top view: apex at model point o, axis at d_pitch_deg in page terms."""
    x, y = v(o)
    a0, a1 = math.radians(d_pitch_deg - half_deg), math.radians(d_pitch_deg + half_deg)
    p0 = (x + L * math.cos(a0), y + L * math.sin(a0))
    p1 = (x + L * math.cos(a1), y + L * math.sin(a1))
    sh.pline([(x, y), p0, p1], cls, close=True)
    am = math.radians(d_pitch_deg)
    sh.line(x, y, x + L * 1.05 * math.cos(am), y + L * 1.05 * math.sin(am), "ctr")
    return (x + L * math.cos(am), y + L * math.sin(am))


def build():
    sh = Sheet("09", "Sensor placement and fields of view", "1:2.5")
    cf, df = SN("camera")["fov_deg"], SN("depth_8x8")["fov_deg"]     # revision B: stated in the spec, marked as assumptions there
    k = 0.4
    gy = 150
    sv = View("side_left", 136, gy, k)
    tv = View("top", 330, 66, k)
    sh.cad_view("risha_glide_sit_side_left.svg", sv.ox, sv.oy, k, extra_cls="ghost")
    sh.cad_view("risha_glide_sit_top.svg", tv.ox, tv.oy, k, extra_cls="ghost")
    sh.line(sv((180, 0, 0))[0], gy, sv((-150, 0, 0))[0], gy, "thin")
    # camera: forward (page left = 180 deg in the side view)
    cam = SN("camera")["position_mm"]
    e = cone(sh, sv, cam, 180, cf["vertical"] / 2, 34)
    sh.leader(e[0] + 2, e[1] - 4, e[0] + 1, 24, "Camera, brow aperture, FOV %g x %g deg (spec; assumed until the module is chosen)" % (cf["horizontal"], cf["vertical"]), anchor="end", width=40)
    cone(sh, tv, cam, 180, cf["horizontal"] / 2, 34)
    # depth sensor: forward, tilted 25 deg down (page: 180 - 25 measured clockwise -> 180 - (-25))
    dp = SN("depth_8x8")["position_mm"]
    e = cone(sh, sv, dp, 180 - 25, df["vertical"] / 2, 34)
    sh.leader(e[0] + 2, e[1] - 3, 74, 98, "Depth 8x8 ToF, 25 deg down, FOV %g x %g deg (spec; from memory, unverified)" % (df["horizontal"], df["vertical"]), anchor="end", width=46)
    cone(sh, tv, dp, 180, df["horizontal"] / 2, 30)
    # cliff sensors: straight down
    for nm in ("cliff_bow_left", "cliff_stern_left"):
        p = SN(nm)["position_mm"]
        x, y = sv(p)
        sh.rect(x - 1.5, y - 1.5, 3, 3, "acc")
        sh.line(x, y + 1.5, x, gy, "accd")
        sh.arrow(x, gy, math.pi / 2, ln=2.2, wd=1.0)
    xb, yb = sv(SN("cliff_bow_left")["position_mm"])
    sh.leader(xb - 0.5, yb + 1.5, xb - 8, gy + 8, None, anchor="end", val=V('SN("cliff_bow_left")["position_mm"][2]', "Bow cliff sensors, z = {}"))
    xs, ys = sv(SN("cliff_stern_left")["position_mm"])
    sh.leader(xs + 0.5, ys - 1.5, xs + 10, ys - 22, None, anchor="start", val=V('SN("cliff_stern_left")["position_mm"][2]', "Stern cliff sensors, z = {}"))
    for nm in ("cliff_bow_left", "cliff_bow_right", "cliff_stern_left", "cliff_stern_right"):
        x, y = tv(SN(nm)["position_mm"])
        sh.rect(x - 1.5, y - 1.5, 3, 3, "acc")
    # microphones: four ports on a ring on the crown
    mc = SN("microphones_x4")["position_mm"]
    r = 26
    for a in (45, 135, 225, 315):
        x, y = tv((mc[0] + r * math.cos(math.radians(a)), mc[1] + r * math.sin(math.radians(a))))
        sh.circle(x, y, 1.2, "accf")
    cx, cy = tv(mc)
    sh.circle(cx, cy, r * k, "accd")
    sh.leader(cx + 6, cy - 6, cx + 18, 24, "4 microphone ports on a 26 mm radius ring", anchor="start")
    x, y = sv(mc)
    sh.circle(x, y, 1.2, "accf")
    # touch zones
    tc = SN("touch_crown")["position_mm"]
    x, y = tv(tc)
    sh.circle(x, y, 25 * k, "accf")
    tb = SN("touch_back")["position_mm"]
    x0, y0 = tv((tb[0] + 30, 30)); x1, y1 = tv((tb[0] - 30, -30))
    sh.rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0), "accf")
    sh.leader((x0 + x1) / 2, max(y0, y1) - 2, (x0 + x1) / 2 + 10, 108, "Back touch zone 60 x 60 (hand on back: sit)", anchor="end")
    for side in (1, -1):
        x0, y0 = tv((5, side * 66)); x1, y1 = tv((-45, side * 62))
        sh.rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0) + 1.2, "accf")
    x0, y0 = sv((5, 0, 70)); x1, y1 = sv((-45, 0, 58))
    sh.rect(x0, y0, x1 - x0, y1 - y0, "accf")
    sh.leader((x0 + x1) / 2, y1, (x0 + x1) / 2 + 8, gy + 12, "Grip touch zones (held detection)", anchor="start")
    x, y = sv(tc)
    sh.line(x - 25 * k, y, x + 25 * k, y, "acc")
    sh.leader(x + 8, y, x + 24, 24, "Crown touch disc Ø50", anchor="start")
    x0, _ = sv((tb[0] + 30, 0, 130)); x1, _ = sv((tb[0] - 30, 0, 130))
    yb_ = sv((0, 0, 130))[1]
    sh.line(x0, yb_, x1, yb_, "acc")
    # IMU and bumpers
    x, y = sv(SN("imu")["position_mm"]); sh.circle(x, y, 1.5, "accf")
    sh.leader(x, y, x - 6, gy + 16, "IMU", anchor="end")
    x, y = sv(SN("bumper_left")["position_mm"]); sh.rect(x - 1.2, y - 2, 2.4, 4, "acc")
    sh.leader(x, y, x - 8, gy + 24, "Bumper switches", anchor="end")
    sh.view_label(sv.ox, gy + 26, "SIDE VIEW FROM LEFT, SITTING", "1:2.5. Blue: sensors, fields of view, touch zones")
    sh.view_label(tv.ox, 122, "TOP VIEW", "1:2.5")
    # cliff table
    rows = []
    for end in ("bow", "stern"):
        rows.append([end.capitalize()] + [V(CL + '["expected_floor_distance_mm"]["%s"]["%s"]' % (end, p)) for p in ("seated", "standing", "tall")])
    y = sh.table(252, 140, [("Cliff sensor", 34, "l"), ("Seated", 24, "r"), ("Standing", 26, "r"), ("Tall", 22, "r")], rows,
                 header=["Expected floor, mm", "Seated", "Standing", "Tall"])
    y = sh.mtext(252, y + 5, None or ("Trigger: " + S["safety_limits"]["cliff"]["trigger"]), 154)
    y = sh.mtext(252, y + 1, "Action: " + S["safety_limits"]["cliff"]["action"] + ". " + S["safety_limits"]["cliff"]["no_reading"] + ".", 154)
    sh.text(252, y + 1, None, MIN_FONT, val=V(CL + '["drop_beyond_expected_mm"]', "Trigger margin beyond the expected distance: {} mm."))
    # sensor table
    names = ["camera", "depth_8x8", "microphones_x4", "cliff_bow_left", "cliff_stern_left", "bumper_left", "imu", "touch_crown", "touch_back", "touch_grip_left"]
    rows = [[n, SN(n)["part"], V('SN("%s")["position_mm"]' % n), SN(n)["read_by"]] for n in names]
    sh.table(24, 194, [("Sensor", 32, "l"), ("Part", 74, "l"), ("Position mm", 34, "l"), ("Read by", 52, "l")], rows,
             header=["Sensor", "Part", "Position mm", "Read by"], lead=1.08, pad=0.6)
    return [sh]
