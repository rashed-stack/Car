"""The virtual controller follows the firmware fixes of 2026-12-04 (review/mind/FIXES-firmware.md).

P-13 (proposal Q6): a POSTURE that takes the wheels over brakes first; the hips start only at rest.
P-17: the cliff back-off reverses at the reverse cap in force (halved at thermal SLOW), not the table value.
"""
import pytest

from harness import H, HW, WHEELS
from risha_brain.paths import load_limits
from risha_brain.virtual_mcu.core import POSE, TH

L = load_limits()
M = L["motion"]
TICK = L["link"]["loop_period_ms"]


def test_p13_tall_while_driving_hips_wait_for_the_wheels_at_rest():
    h = H()
    h.stand()
    h.wheel_move(distance=900, speed=M["wheel_speed_fwd_confirmed_mm_s"])       # revision C: read, not 250
    h.run(1200, renew=WHEELS, lease=HW)
    assert h.m.v_body > M["wheel_speed_fwd_mm_s"] - 1           # driving
    hip0 = h.m.cmd[6]
    h.lease(HW)
    h.ok("POSTURE", pose=POSE["TALL"], flags=0, ttl_ms=250)
    first_hip_move_v = None
    rest_t = None
    t0 = h.m.now
    while h.m.now - t0 < 3000:
        h.run(TICK, renew=HW)
        if rest_t is None and h.m.v_body == 0.0:
            rest_t = h.m.now - t0
        if first_hip_move_v is None and h.m.cmd[6] != hip0:
            first_hip_move_v = h.m.v_body
            break
    assert rest_t is not None, "the wheels never came to rest"
    assert first_hip_move_v == pytest.approx(0.0, abs=1e-9), \
        f"hips started moving at {first_hip_move_v:.0f} mm/s (firmware P-13: only at rest)"


def test_p17_backoff_at_thermal_slow_stays_within_the_reverse_cap_in_force():
    h = H()
    h.stand()
    h.m.inject.servo_temp[6] = 55                              # thermal SLOW: caps halved
    h.run(TICK)
    assert h.m.thermal_step == TH["SLOW"]
    h.wheel_move(distance=800, speed=120)
    h.run(1000, renew=WHEELS, lease=HW)
    h.sim(cliff_mm=[69, 0, 0, 0, 0, 0])                          # revision C: six cliff readings
    peak_rev = 0.0
    seen_backoff = False
    for _ in range(4000 // TICK):
        h.run(TICK, renew=WHEELS)
        if h.m.rsit is not None and h.m.rsit.phase == "backoff":
            seen_backoff = True
        if h.m.v_body < 0:
            peak_rev = max(peak_rev, -h.m.v_body)
        if h.m.rsit is None and seen_backoff:
            break
    cap = M["wheel_speed_rev_mm_s"] * M["thermal_slow_pct"] / 100.0
    assert seen_backoff and peak_rev > 0
    assert peak_rev <= cap + 1e-6, f"back-off reversed at {peak_rev:.1f} mm/s; cap in force {cap:.1f}"
