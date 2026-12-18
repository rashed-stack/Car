"""Revision C scenarios for the differential test (protocol 2.1; spec realtime_controller.host_build_telemetry, Q24).

The spec's test for the host-build telemetry: "stall on N1 at the cap, knock on a surface 10 mm high, every light
pattern, slope mode on and off, cliff stop with back-off; both controllers must match within one tick". Each scenario
below runs unchanged on the Python virtual controller and on the C++ host build and returns:

  - `*_seq`: what SIM_STATUS (every state period) showed, consecutive repeats removed: compared exactly;
  - `*_tick_ms`: a time between two points both controllers report on their own clock (an EVENT, a STATE or a
    SIM_STATUS frame), so the link's delay is not in it: compared within one STATE/SIM_STATUS period
    (`state_period_ms`, 10 ms: the finest step either controller reports; run_diff.py TICK_MS);
  - `checks`: rules of PROTOCOL.md checked on each side on its own (the arc rule, the slope-mode caps, the back-off).

Three more revision C rules are compared here because the older scenarios could not reach them: the wheels refused
in TALL, reverse only as a retrace, and the arc caps. Every figure is read from protocol/limits.json.
"""
from __future__ import annotations

import asyncio
import math

from harness.rig import codec
from harness.scen import HIPS_WHEELS, NECK_HEAD, POSE, Keeper, connect, go, stand, wait_ev

from scenarios import LIMITS, MOTION, SAFETY, TOP, scenario

RULES = LIMITS["rules"]
EV = dict(codec.ENUMS["event"])
RS = dict(codec.ENUMS["reason"])
SSF = {k: 1 << v for k, v in codec.BITFIELDS["sim_status_flags"].items()}
STOP = {v: k for k, v in codec.ENUMS["stop_kind"].items()}
LIGHT = dict(codec.ENUMS["light_pattern"])
HALF_TRACK_MM = LIMITS["bodies"]["glide"]["track_um"] / 2000.0
FWD = MOTION["wheel_speed_fwd_mm_s"]
YAW = MOTION["yaw_rate_dps"]
TICK = LIMITS["link"]["state_period_ms"]          # 10 ms: one STATE / SIM_STATUS period


class Checks(dict):
    def __call__(self, name, cond):
        self[name] = bool(cond)
        return bool(cond)


def frames(c, name, start=0):
    return [r.f for r in c.frames[start:] if r.name == name]


def dedup(seq):
    out = []
    for x in seq:
        if not out or out[-1] != x:
            out.append(x)
    return out


def first(seq, pred):
    return next((x for x in seq if pred(x)), None)


async def stream(c, v_mm_s, yaw_cdps, n, period_s=0.05):
    """WHEEL_VELOCITY frames every period_s, written without waiting for an answer, so both controllers get the
    same pacing whatever they answer to a stream frame (OK frames have no ACK; clamped ones do)."""
    t0 = c.now()
    for k in range(n):
        c.write(codec.encode("WHEEL_VELOCITY", {"seq": c.next_seq(stream=True), "v_mm_s": v_mm_s,
                                                 "yaw_rate_cdps": yaw_cdps, "flags": 0, "ttl_ms": 250}, strict=False))
        await asyncio.sleep(max(0.0, t0 + (k + 1) * period_s - c.now()))


def flag_names(v):
    return "+".join(k for k, b in SSF.items() if v & b) or "-"


# ------------------------------------------------------------------ stall on N1 at the cap

@scenario("c_q24_stall_n1_at_the_cap", "Q24 SIM_INPUT stalled, R4 stall, SIM_STATUS torque cap")
async def c_stall_n1(c):
    """N1 moves; SIM_INPUT freezes it with the load at its cap (stalled bit 0). After stall_ms R4 makes it limp
    (fault SERVO_STALL, b = the joint). SIM_STATUS shows N1's torque cap all along."""
    ck = Checks()
    await connect(c)
    await c.cmd("LEASE", mask=NECK_HEAD, lease_ms=2000)
    k = Keeper(c, NECK_HEAD)
    i = len(c.frames)
    r = await c.cmd("JOINT_MOVE", mask=0x01, flags=0, duration_ms=1500, ttl_ms=250, target_cdeg=[3000, 0, 0, 0, 0, 0])
    await asyncio.sleep(0.3)
    c.mark("stall")
    await c.sim(stalled=1 << 0)
    f = await wait_ev(c, "FAULT_RAISED", "FAULT", start=i, timeout=2)
    await asyncio.sleep(0.3)
    k.cancel()
    ss = frames(c, "SIM_STATUS", i)
    caps = dedup(s["torque_cap_permille"][0] for s in ss)
    ck("R4: FAULT_RAISED SERVO_STALL for N1", f is not None and f["a"] == codec.BITFIELDS["faults"]["SERVO_STALL"]
       and f["b"] == 0)
    st = frames(c, "STATE", i)
    t_f = f["t_ms"] if f else None
    # N1 limp after the fault: STATE stops reporting a moving N1, and SIM_STATUS shows its cap from the fault on
    after = [s for s in ss if t_f is not None and s["t_ms"] >= t_f]
    await c.sim()
    return {"move": r, "fault_b": f["b"] if f else None, "n1_cap_seq": caps,
            "n1_cap_after_fault": after[0]["torque_cap_permille"][0] if after else None,
            "fault_to_status_tick_ms": (after[0]["t_ms"] - t_f) if after else None,
            "n1_final_cdeg_moved": bool(st and st[-1]["joint_pos_cdeg"][0] != st[0]["joint_pos_cdeg"][0]),
            "checks": ck}


# ------------------------------------------------------------------ knock on a surface

@scenario("c_q24_knock_on_a_surface", "Q24 SIM_STATUS knock N1 cap, 8.7 knock, C12 surface")
async def c_knock_surface(c):
    """The host build lets the knock run (the chip build keeps it compiled off: rules.knock_enabled 0). SIM_STATUS
    shows N1's torque cap: the normal cap on the approach, knock_n1_torque_permille from the final approach on, the
    normal cap again on the way back. A surface at knock_surface_min_mm is accepted, 1 mm nearer is refused.
    The reach error (the surface 10 mm above or below the reach, rules.knock_surface_tolerance_mm) is not a
    SIM_INPUT field: the virtual controller does not model it (integration SPEC_ISSUES)."""
    ck = Checks()
    await connect(c)
    await c.sim(depth_floor_mm=SAFETY["knock_surface_min_mm"])
    await asyncio.sleep(0.1)
    await c.cmd("LEASE", mask=NECK_HEAD, lease_ms=2000)
    k = Keeper(c, NECK_HEAD)
    i = len(c.frames)
    r = await c.cmd("KNOCK", taps=1, ttl_ms=250)
    e = await wait_ev(c, "MOTION_END", start=i, timeout=6)
    await asyncio.sleep(0.1)
    ss = frames(c, "SIM_STATUS", i)
    caps = dedup(s["torque_cap_permille"][0] for s in ss)
    low = [s["t_ms"] for s in ss if s["torque_cap_permille"][0] == SAFETY["knock_n1_torque_permille"]]
    ck("Q24 SIM_STATUS: N1 at knock_n1_torque_permille during the final approach", bool(low))
    ck("8.7 MOTION_END DONE with one tap", e is not None and e["reason"] == RS["DONE"] and e["a"] == 1)
    await c.sim(depth_floor_mm=SAFETY["knock_surface_min_mm"] - 1)
    await asyncio.sleep(0.1)
    r2 = await c.cmd("KNOCK", taps=1, ttl_ms=250)
    ck("C12 surface 1 mm under the minimum: ERR_NO_SURFACE", r2[0] == "ERR_NO_SURFACE")
    k.cancel()
    await c.sim()
    return {"knock": r, "taps": e["a"] if e else None, "n1_cap_seq": caps,
            "knock_cap_span_tick_ms": (low[-1] - low[0]) if low else None,
            "knock_cap_to_end_tick_ms": (e["t_ms"] - low[-1]) if (low and e) else None,
            "near_surface": r2, "checks": ck}


# ------------------------------------------------------------------ every light pattern

@scenario("c_q24_every_light_pattern", "Q24 SIM_STATUS lights, LIGHTS")
async def c_lights(c):
    """Every pattern of the light_pattern enum, each with its own colour, brightness and parameter and a 300 ms
    duration: SIM_STATUS shows what was asked, the time left counts down, and the lights go OFF when it ends."""
    ck = Checks()
    await connect(c)
    out = {}
    for name, p in sorted(LIGHT.items(), key=lambda kv: kv[1]):
        colour, bright, param = p % 4, 10 + 8 * p, 3 * p + 1
        i = len(c.frames)
        r = await c.cmd("LIGHTS", pattern=p, colour=colour, brightness_pct=bright, param=param, duration_ms=300)
        await asyncio.sleep(0.45)
        ss = frames(c, "SIM_STATUS", i)
        on = [s for s in ss if s["light_pattern"] == p and s["light_ms_left"] > 0]
        shown = dedup((s["light_pattern"], s["light_colour"], s["light_brightness_pct"], s["light_param"]) for s in on)
        off = first(ss, lambda s: on and s["t_ms"] > on[-1]["t_ms"])
        left = [s["light_ms_left"] for s in on]
        ck(f"LIGHTS {name}: accepted", r[0] == "OK")
        if p != LIGHT["OFF"]:
            ck(f"LIGHTS {name}: SIM_STATUS shows pattern, colour, brightness, param",
               shown == [(p, colour, bright, param)])
            ck(f"LIGHTS {name}: time left counts down", left == sorted(left, reverse=True))
            ck(f"LIGHTS {name}: OFF after the duration", off is not None and off["light_pattern"] == LIGHT["OFF"])
        out[name] = {"ack": r, "shown": shown,
                     "on_tick_ms": (on[-1]["t_ms"] - on[0]["t_ms"]) if on else None,
                     "first_left_tick_ms": left[0] if left else None,
                     "after": (off["light_pattern"], off["light_ms_left"]) if off else None}
    out["checks"] = ck
    return out


# ------------------------------------------------------------------ slope mode on and off

@scenario("c_q24_slope_mode_on_and_off", "Q24 SIM_STATUS slope flag, stop kind and brake, wheels.slope_mode caps")
async def c_slope_mode(c):
    """Standing, the torso error goes to slope_mode_on_cdeg: slope mode starts on that reading (REFLEX SLOPE_MODE,
    SIM_STATUS flag). A drive at the forward cap runs at slope_mode_speed_mm_s; HALT stops it as a planned stop whose
    brake never passes slope_mode_brake_mm_s2; a spin runs at slope_mode_spin_dps; a cliff during a second drive is an
    emergency stop at slope_mode_brake_mm_s2. The error falls to just under slope_mode_off_cdeg: slope mode ends
    slope_mode_off_persist_ms later."""
    ck = Checks()
    await connect(c)
    k = await stand(c)
    await asyncio.sleep(RULES["wheel_start_settle_ms"] / 1000.0 + 0.05)
    i = len(c.frames)
    c.mark("slope_on")
    await c.sim(pitch_err_cdeg=RULES["slope_mode_on_cdeg"])
    e_on = await wait_ev(c, "REFLEX", "SLOPE_MODE", start=i, timeout=2)
    await asyncio.sleep(0.1)
    j = len(c.frames)
    c.mark("slope_drive")
    r_go = await go(c, 600, speed=FWD)
    await asyncio.sleep(1.2)
    c.mark("slope_halt")
    r_halt = await c.cmd("HALT", mask=0x80)
    e_halt = await wait_ev(c, "MOTION_END", start=j, timeout=6)
    await asyncio.sleep(0.1)
    j2 = len(c.frames)
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)        # HALT gave the wheels back (8.4)
    c.mark("slope_spin")
    r_spin = await go(c, 0, turn_cdeg=9000, yaw=YAW)
    await wait_ev(c, "MOTION_END", start=j2, timeout=6)
    await asyncio.sleep(0.2)
    i_off = len(c.frames)
    p_before = c.last_state["pitch_cdeg"] if c.last_state else 0
    c.mark("slope_off")
    await c.sim(pitch_err_cdeg=RULES["slope_mode_off_cdeg"] - 1)
    await asyncio.sleep(RULES["slope_mode_off_persist_ms"] / 1000.0 + 0.25)
    # slope mode again, and a cliff during a drive: an emergency stop at the slope-mode brake rate
    j3 = len(c.frames)
    c.mark("slope_on_again")
    await c.sim(pitch_err_cdeg=RULES["slope_mode_on_cdeg"])
    await asyncio.sleep(RULES["wheel_start_settle_ms"] / 1000.0 + 0.1)
    c.mark("slope_drive_again")
    r_go2 = await go(c, 600, speed=FWD)
    await asyncio.sleep(0.8)
    c.mark("slope_cliff")
    await c.sim(pitch_err_cdeg=RULES["slope_mode_on_cdeg"], cliff_mm=[MOTION["cliff_drop_mm"] + 100, 0, 0, 0, 0, 0])
    e_cl = await wait_ev(c, "REFLEX", "CLIFF", start=j3, timeout=2)
    await asyncio.sleep(0.6)
    i_end = len(c.frames)
    k.cancel()
    ss_on = [r.f for r in c.frames[i:i_off] if r.name == "SIM_STATUS"]
    st_drive = [r.f for r in c.frames[j:j2] if r.name == "STATE"]
    st_spin = [r.f for r in c.frames[j2:i_off] if r.name == "STATE"]
    # up to the HALT's MOTION_END on the controller's clock (the frame order of that one tick is not compared)
    ss_drive = [r.f for r in c.frames[j:j2] if r.name == "SIM_STATUS" and (e_halt is None or r.f["t_ms"] < e_halt["t_ms"])]
    ss_cliff = [r.f for r in c.frames[j3:i_end] if r.name == "SIM_STATUS"]
    peak_v = max((abs(s["wheel_v_mm_s"]) for s in st_drive), default=0)
    peak_yaw = max((abs(s["wheel_yaw_cdps"]) for s in st_spin), default=0) / 100.0
    sb = RULES["slope_mode_brake_mm_s2"]
    halt_seq = dedup((STOP.get(s["stop_kind"]), s["brake_mm_s2"] if s["brake_mm_s2"] in (0, sb) else "ramp")
                     for s in ss_drive)
    cliff_seq = dedup((STOP.get(s["stop_kind"]), s["brake_mm_s2"]) for s in ss_cliff)
    flag_on = first(ss_on, lambda s: s["flags"] & SSF["SLOPE_MODE"])
    ss_off = [r.f for r in c.frames[i_off:j3] if r.name == "SIM_STATUS"]
    st_off = [r.f for r in c.frames[i_off:j3] if r.name == "STATE"]
    # the controller's own clock for "the error fell": the first STATE whose pitch moved by the step asked
    step = RULES["slope_mode_on_cdeg"] - (RULES["slope_mode_off_cdeg"] - 1)
    low = first(st_off, lambda s: abs(s["pitch_cdeg"] - p_before) >= step - 2)
    cleared = first(ss_off, lambda s: not s["flags"] & SSF["SLOPE_MODE"])
    ck("slope mode: REFLEX SLOPE_MODE on the first reading", e_on is not None)
    ck("slope mode: SIM_STATUS flag set", flag_on is not None)
    ck("slope mode: drive at most slope_mode_speed_mm_s", 0 < peak_v <= RULES["slope_mode_speed_mm_s"] + 1)
    ck("slope mode: HALT is a planned stop, its brake never above slope_mode_brake_mm_s2",
       any(x[0] == "PLANNED" for x in halt_seq) and 0 < max(s["brake_mm_s2"] for s in ss_drive) <= sb)
    ck("slope mode: spin at most slope_mode_spin_dps", 0 < peak_yaw <= RULES["slope_mode_spin_dps"] + 0.5)
    ck("slope mode: a cliff is an emergency stop at slope_mode_brake_mm_s2",
       e_cl is not None and ("EMERGENCY", sb) in cliff_seq and max(s["brake_mm_s2"] for s in ss_cliff) == sb)
    ck("slope mode: ends slope_mode_off_persist_ms after the error falls under slope_mode_off_cdeg",
       cleared is not None and low is not None
       and abs(cleared["t_ms"] - low["t_ms"] - RULES["slope_mode_off_persist_ms"]) <= TICK)
    await c.sim()
    return {"go": r_go, "halt": r_halt, "spin": r_spin, "go2": r_go2, "peak_v_mm_s": peak_v,
            "peak_yaw_dps": round(peak_yaw, 1),
            "flags_seq": dedup(flag_names(s["flags"] & SSF["SLOPE_MODE"]) for s in ss_on + ss_off + ss_cliff),
            "halt_seq": halt_seq,
            "halt_end_tick_ms": next((s["t_ms"] - e_halt["t_ms"] for s in frames(c, "SIM_STATUS", j)
                                      if e_halt and s["t_ms"] >= e_halt["t_ms"] - TICK and s["stop_kind"] == 0), None), "cliff_seq": cliff_seq,
            "event_to_flag_tick_ms": (flag_on["t_ms"] - e_on["t_ms"]) if (flag_on and e_on) else None,
            "cliff_to_stop_tick_ms": next((s["t_ms"] - e_cl["t_ms"] for s in ss_cliff
                                           if e_cl and s["stop_kind"] != 0 and s["t_ms"] >= e_cl["t_ms"]), None),
            "off_after_tick_ms": (cleared["t_ms"] - low["t_ms"]) if (cleared and low) else None,
            "checks": ck}


# ------------------------------------------------------------------ cliff stop with back-off

@scenario("c_q24_cliff_stop_with_backoff", "Q24 SIM_STATUS stop kind and back-off, cliff reflex standing")
async def c_cliff_backoff(c):
    """Driving forward standing, the bow-left sensor sees a drop: REFLEX CLIFF, an emergency stop at the brake
    rate (SIM_STATUS stop_kind EMERGENCY, brake_mm_s2), then the standing back-off of backoff_stand_mm (flag BACKOFF),
    then still."""
    ck = Checks()
    await connect(c)
    k = await stand(c)
    await asyncio.sleep(RULES["wheel_start_settle_ms"] / 1000.0 + 0.05)
    i = len(c.frames)
    r = await go(c, 600, speed=FWD)
    await asyncio.sleep(0.8)
    j = len(c.frames)
    c.mark("cliff")
    await c.sim(cliff_mm=[MOTION["cliff_drop_mm"] + 100, 0, 0, 0, 0, 0])
    e = await wait_ev(c, "REFLEX", start=j, timeout=2)
    await asyncio.sleep(0.8)
    k.cancel()
    ss = frames(c, "SIM_STATUS", j)
    st = frames(c, "STATE", i)
    peak_x = max(s["odom_x_mm"] for s in st)
    back = peak_x - st[-1]["odom_x_mm"]
    stop = first(ss, lambda s: s["stop_kind"] != 0)
    bo = [s for s in ss if s["flags"] & SSF["BACKOFF"]]
    seq = dedup((STOP.get(s["stop_kind"]), s["brake_mm_s2"], flag_names(s["flags"] & (SSF["BACKOFF"] | SSF["SETTLE"])))
                for s in ss)
    ck("cliff: REFLEX CLIFF", e is not None and e["reason"] == RS["CLIFF"])
    ck("cliff: emergency stop at the brake rate", stop is not None and STOP.get(stop["stop_kind"]) == "EMERGENCY"
       and stop["brake_mm_s2"] == MOTION["wheel_brake_mm_s2"])
    ck("cliff: back-off standing is backoff_stand_mm (5 mm)", abs(back - RULES["backoff_stand_mm"]) <= 5)
    ck("cliff: SIM_STATUS BACKOFF shown", bool(bo))
    await c.sim()
    return {"go": r, "reason": e["reason"] if e else None, "status_seq": seq, "back_mm": back,
            "event_to_stop_tick_ms": (stop["t_ms"] - e["t_ms"]) if (stop and e) else None,
            "backoff_tick_ms": (bo[-1]["t_ms"] - bo[0]["t_ms"]) if bo else None,
            "checks": ck}


# ------------------------------------------------------------------ wheels only standing, retrace, arc

@scenario("c_wheels_refused_in_tall", "wheels.travel_posture_mask, ERR_POSTURE")
async def c_tall(c):
    ck = Checks()
    await connect(c)
    k = await stand(c, "TALL")
    r1 = await go(c, 100)
    r2 = await c.send("WHEEL_VELOCITY", quiet=True, v_mm_s=100, yaw_rate_cdps=0, flags=0, ttl_ms=250)
    r2 = (r2[1].get("result") if r2 and r2[0] == "ACK" else None)
    k.cancel()
    ck("TALL: WHEEL_MOVE refused ERR_POSTURE, detail TALL", r1 == ("ERR_POSTURE", codec.ENUMS["posture"]["TALL"]))
    ck("TALL: WHEEL_VELOCITY refused ERR_POSTURE", r2 == codec.ENUMS["result"]["ERR_POSTURE"])
    return {"wheel_move": r1, "wheel_velocity_result": r2, "checks": ck}


@scenario("c_reverse_is_a_retrace", "wheels.reverse_rule retrace, SIM_STATUS retrace allowance")
async def c_retrace(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    await asyncio.sleep(RULES["wheel_start_settle_ms"] / 1000.0 + 0.05)
    r0 = await go(c, -50, speed=MOTION["wheel_speed_rev_mm_s"])
    i = len(c.frames)
    r1 = await go(c, 100)
    await wait_ev(c, "MOTION_END", start=i, timeout=4)
    await asyncio.sleep(0.1)
    allow = frames(c, "SIM_STATUS")[-1]["retrace_allowance_mm"]
    r2 = await go(c, -150, speed=MOTION["wheel_speed_rev_mm_s"])
    r3 = await go(c, -50, turn_cdeg=1000, speed=MOTION["wheel_speed_rev_mm_s"])
    j = len(c.frames)
    r4 = await go(c, -100, speed=MOTION["wheel_speed_rev_mm_s"])
    await wait_ev(c, "MOTION_END", start=j, timeout=5)
    await asyncio.sleep(0.1)
    left = frames(c, "SIM_STATUS")[-1]["retrace_allowance_mm"]
    k.cancel()
    ck("retrace: reverse refused with no forward travel", r0[0] == "ERR_REVERSE_NOT_RETRACE")
    ck("retrace: allowance = the straight forward travel (5 mm)", abs(allow - 100) <= 5)
    ck("retrace: more than the allowance refused", r2[0] == "ERR_REVERSE_NOT_RETRACE")
    ck("retrace: a turn backwards refused", r3[0] == "ERR_REVERSE_NOT_RETRACE")
    ck("retrace: straight back inside the allowance accepted, allowance used up", r4[0] == "OK" and left <= 5)
    return {"no_travel": r0, "forward": r1, "allowance_mm": allow, "too_far": r2, "with_turn": r3, "back": r4,
            "allowance_left_mm": left, "checks": ck}


@scenario("c_arc_and_spin_caps", "wheels.arc_rule, yaw cap")
async def c_arc(c):
    """An arc asked at the confirmed top speed and the spin cap is held to arc_yaw_dps with the faster wheel at
    arc_wheel_speed_mm_s; a spin keeps the yaw cap. Checked on each side from STATE."""
    ck = Checks()
    await connect(c)
    k = await stand(c)
    await asyncio.sleep(RULES["wheel_start_settle_ms"] / 1000.0 + 0.05)
    i = len(c.frames)
    c.mark("arc")
    await stream(c, TOP, YAW * 100, 25)        # 1.25 s of arc frames
    j = len(c.frames)
    c.mark("spin")
    await stream(c, 0, -YAW * 100, 20)         # 1 s of spin frames the other way
    c.mark("halt")
    await c.cmd("HALT", mask=0x80)
    await asyncio.sleep(0.5)
    k.cancel()
    arc = frames(c, "STATE", i)[:len(frames(c, "STATE", i)) - len(frames(c, "STATE", j))]
    spin = frames(c, "STATE", j)
    worst_yaw, worst_wheel = 0.0, 0.0
    for s in arc + spin:                    # the rule holds whenever the body moves forward and turns
        v, w = s["wheel_v_mm_s"], s["wheel_yaw_cdps"] / 100.0
        if v > 0 and w != 0:
            worst_yaw = max(worst_yaw, abs(w))
            worst_wheel = max(worst_wheel, abs(v) + math.radians(abs(w)) * HALF_TRACK_MM)
    spin_yaw = max((abs(s["wheel_yaw_cdps"]) / 100.0 for s in spin), default=0)
    ck("arc rule: yaw at most arc_yaw_dps while moving", 0 < worst_yaw <= RULES["arc_yaw_dps"] + 0.5)
    ck("arc rule: faster wheel at most arc_wheel_speed_mm_s (2 mm/s rounding)",
       0 < worst_wheel <= RULES["arc_wheel_speed_mm_s"] + 2)
    ck("spin: yaw at most the yaw cap", 0 < spin_yaw <= YAW + 0.5)
    return {"arc_peak_yaw_dps": round(worst_yaw, 1), "arc_faster_wheel_mm_s": round(worst_wheel),
            "spin_peak_yaw_dps": round(spin_yaw, 1), "checks": ck}


@scenario("c_hip_move_with_the_wheels_commanded", "posture.wheel_hold, slope_mode.entry_rule start settle, TALL refusal")
async def c_hip_wheels(c):
    """CHECK-MIND M2 (after the independent check's own scenario): wheels commanded during a hip move, in TALL, and
    right after TALL to STAND. Both controllers hold the wheels through the hip move (SIM_STATUS WHEEL_HOLD), refuse
    the drive in TALL, and start the drive only after wheel_start_settle_ms; neither reports a body speed inside the
    settle (CHECK-MIND M5: the C++ controller once reported a hold's last 4 mm/s as travel)."""
    ck = Checks()
    await connect(c)
    k = await stand(c)
    await asyncio.sleep(RULES["wheel_start_settle_ms"] / 1000.0 + 0.05)
    x0 = c.last_state["odom_x_mm"]
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    i = len(c.frames)
    r_tall = await c.cmd("POSTURE", pose=POSE["TALL"], flags=0, ttl_ms=250)
    await asyncio.sleep(0.1)
    r_go_during = await go(c, 100)
    await wait_ev(c, "MOTION_END", start=i, timeout=4)
    await asyncio.sleep(0.1)
    x_tall = c.last_state["odom_x_mm"]
    r_go_tall = await go(c, 100)
    j = len(c.frames)
    r_stand = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    end = await wait_ev(c, "MOTION_END", start=j, timeout=4)
    m = len(c.frames)
    r_go = await go(c, 100)
    await asyncio.sleep(1.6)
    k.cancel()
    after = [s for s in frames(c, "STATE", m) if end and s["t_ms"] >= end["t_ms"]]
    first_move = first(after, lambda s: s["wheel_v_mm_s"] > 0)
    start = (first_move["t_ms"] - end["t_ms"]) if (first_move and end) else None
    early = [s["wheel_v_mm_s"] for s in after
             if s["t_ms"] - end["t_ms"] < RULES["wheel_start_settle_ms"] - TICK and s["wheel_v_mm_s"] != 0]
    hold = [s["flags"] for s in frames(c, "SIM_STATUS", i)]
    ck("a drive during the hip move is not obeyed", r_go_during[0] != "OK" or abs(x_tall - x0) <= 2)
    ck("odometry still within 2 mm after STAND to TALL (wheel hold)", abs(x_tall - x0) <= 2)
    ck("TALL: WHEEL_MOVE refused ERR_POSTURE", r_go_tall[0] == "ERR_POSTURE")
    ck("after TALL to STAND the wheels wait the start settle", start is not None
       and start >= RULES["wheel_start_settle_ms"] - TICK)
    ck("no body speed reported inside the settle", not early)
    ck("SIM_STATUS showed WHEEL_HOLD", any(f & SSF["WHEEL_HOLD"] for f in hold))
    return {"tall": r_tall, "go_during": r_go_during, "odom_moved_mm": x_tall - x0, "go_tall": r_go_tall,
            "stand": r_stand, "go": r_go, "start_after_hip_end_tick_ms": start, "speed_inside_settle": early,
            "wheel_hold_seen": any(f & SSF["WHEEL_HOLD"] for f in hold), "checks": ck}
