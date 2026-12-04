"""Q14: slow pace against the revision C caps. usage: python3 q14_pace.py base.spec.json"""
import json, sys
w = json.load(open(sys.argv[1]))["safety_limits"]["wheels"]
level, conf, slope = w["speed_m_s"] * 1000, w["speed_floor_confirmed_m_s"] * 1000, w["slope_mode"]["speed_m_s"] * 1000
rev, yaw, yaw_slope, arc = w["reverse_m_s"] * 1000, w["yaw_rate_deg_s"], w["slope_mode"]["turn_on_the_spot_yaw_deg_s"], w["arc_rule"]["yaw_rate_deg_s"]
print(f"caps mm/s: level {level:.0f}, floor-confirmed {conf:.0f}, slope mode {slope:.0f}, reverse {rev:.0f}; yaw deg/s: spot {yaw}, slope {yaw_slope}, arc {arc}")
print("Option A (today's brain): slow = half the cap in force at the start")
for start, cap_start in (("floor confirmed", conf), ("level", level)):
    slow = cap_start // 2
    for later, cap_later in (("confirmation lost", level), ("slope mode", slope)):
        if cap_later >= cap_start: continue
        print(f"  start {start:15} slow {slow:4.0f}; then {later:17} cap {cap_later:4.0f}, half {cap_later/2:4.0f}: "
              f"slow is {slow - cap_later/2:+4.0f} mm/s from half the new cap ({slow/cap_later*100:.0f}% of it)")
B = level // 2
print(f"Option B (chosen): slow = half the LEVEL cap, fixed: {B:.0f} mm/s forward, {rev//2:.0f} reverse, {yaw/2:.0f} deg/s spot, {arc/2:.0f} deg/s arc")
for name, cap in (("level", level), ("floor confirmed", conf), ("slope mode", slope)):
    print(f"  under {name:15} cap {cap:4.0f}: slow {B:.0f} = {B/cap*100:.0f}% of the cap; 1 m takes {1000/B:.1f} s (normal {1000/cap:.1f} s)")
print(f"Option C: recompute on every cap change: needs a new WHEEL_MOVE mid-move; at most {abs(conf//2 - level/2):.0f} mm/s of difference")
