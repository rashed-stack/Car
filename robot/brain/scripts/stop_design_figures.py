"""The braking figures quoted in persona/evals/round4/STOP_DESIGN.md, from limits.json and the virtual
controller (revision C). Run from brain/: PYTHONPATH=.:tests python3 scripts/stop_design_figures.py"""
from harness import H, HW, WHEELS
from risha_brain.paths import load_limits
from risha_brain.virtual_mcu import World

L = load_limits()
M, S = L["motion"], L["safety"]
ramp_s = S["planned_stop_ramp_ms"] / 1000.0
brake = M["wheel_brake_mm_s2"]
J = brake / ramp_s                       # PROTOCOL.md 8.1: deceleration rises 0 to the brake rate over the ramp


def halt_brake_mm(v: float) -> float:
    if v <= 0.5 * J * ramp_s ** 2:
        t = (2 * v / J) ** 0.5
        return v * t - J * t ** 3 / 6
    vr = v - 0.5 * J * ramp_s ** 2
    return v * ramp_s - J * ramp_s ** 3 / 6 + vr * vr / (2 * brake)


def simulated(v_target: int) -> tuple[float, float]:
    """Drive at v_target on a large table, send HALT at cruise, return (speed at HALT, mm travelled after)."""
    h = H(world=World(table=(-3000, 3000, -3000, 3000)))
    h.stand()
    h.wheel_move(distance=1000, speed=v_target)
    h.run_until(lambda: h.m.v_body >= min(v_target, h.m.speed_cap(1.0)) - 0.01, renew=WHEELS, lease=HW)
    v, x0 = h.m.v_body, h.m.odom_x
    h.ok("HALT", mask=0xFF)
    h.run_until(lambda: h.m.v_body == 0, renew=WHEELS)
    return v, h.m.odom_x - x0


for name, v in (("level cap", M["wheel_speed_fwd_mm_s"]), ("floor confirmed", M["wheel_speed_fwd_confirmed_mm_s"])):
    sv, sd = simulated(v)
    print(f"{name}: {v} mm/s, HALT ramp {S['planned_stop_ramp_ms']} ms, formula {halt_brake_mm(v):.1f} mm, "
          f"virtual controller {sd:.1f} mm from {sv:.0f} mm/s")
