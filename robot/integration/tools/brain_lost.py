"""Brain lost, through the whole stack (revision C).

Each repeat starts a fresh controller (the C++ host build by default), connects the real brain Body
and Link to it over TCP, puts the robot in the case's posture and motion, and then the brain "hangs":
the heartbeat task is cancelled and every later write is dropped, but the brain keeps reading what the
controller sends.

Cases (revision C drives only standing, spec wheels.travel_poses; arcs follow wheels.arc_rule):
  straight  (default) standing, Body.go at normal pace: the floor-confirmed top speed
            (motion.wheel_speed_fwd_confirmed_mm_s, 180 mm/s at revision C); cut at top speed.
  --turn    standing, turning: even runs an arc at the arc rule's caps (WHEEL_VELOCITY v and yaw; the
            spine holds the yaw at rules.arc_yaw_dps and the faster wheel at rules.arc_wheel_speed_mm_s),
            odd runs a spin on the spot at motion.yaw_rate_dps; the direction alternates. Cut once the
            controller reports the caps reached.
  --tall    tall, not moving: the longest hip travel of a sit (spec sit_budget_ms, the worst allowed
            case of Q21).

Telemetry stops when the link is lost (PROTOCOL.md 10, R17), so the tool polls GET_STATUS (which
needs no link) every --poll-ms and times, on the brain's clock, from the moment the last heartbeat
was sent to the arrival of the first STATUS that shows posture SIT with io MOTOR_ENABLE low. That
arrival time is an upper bound (it includes the TCP hops and up to one poll period); the send time of
the last poll that was not yet seated is reported as the lower bound. The controller's LINK_LOST
event `a` (age of the last heartbeat when it fired) is reported too.

Limits, both read from spec.json safety_limits.brain_heartbeat:
  - the promise: seated with the motors off within sit_budget_ms.deadline (1,500 ms) of the last
    heartbeat. A run over it FAILS.
  - the claimed budget (Q21): detection (motion.heartbeat_lost_ms, 100 ms) + sit_budget_ms.total
    (1,300 ms) = 1,400 ms. A run over it prints a WARNING naming Q21; with --budget the budget is the
    pass limit (run_all.sh uses --budget: every run must be under 1,400 ms).

  python3 tools/brain_lost.py --repeat 20 --out /path/brain_lost.json [--controller cpp|py] [--turn|--tall] [--budget]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "harness"))
sys.path.insert(0, os.path.join(HERE, ".."))

from harness import rig  # noqa: E402
from risha_brain.body.body import Body  # noqa: E402
from risha_brain.link import codec  # noqa: E402
from risha_brain.link.codec import BITFIELDS, ENUMS  # noqa: E402
from risha_brain.paths import load_limits, load_spec  # noqa: E402

SIT = ENUMS["posture"]["SIT"]
LINK_LOST = ENUMS["event"]["LINK_LOST"]
MOTOR_BIT = 1 << BITFIELDS["io"]["MOTOR_ENABLE"]


def spec_limit_ms() -> int:
    return int(spec_budget()["deadline"])


def spec_budget() -> dict:
    spec = load_spec()

    def find(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "sit_budget_ms" and isinstance(v, dict) and "deadline" in v:
                    return v
                r = find(v)
                if r is not None:
                    return r
        elif isinstance(o, list):
            for v in o:
                r = find(v)
                if r is not None:
                    return r
        return None

    v = find(spec)
    if v is None:
        raise SystemExit("sit_budget_ms.deadline not found in spec.json")
    return v


def budget_ms(lim: dict | None = None) -> int:
    """Q21: detection + the spec's sit budget total (1,400 ms at revision C)."""
    lim = lim or load_limits()
    return int(lim["motion"]["heartbeat_lost_ms"]) + int(spec_budget()["total"])


def turn_plan(lim: dict, i: int) -> dict:
    """Run i of --turn: even runs an arc at the arc rule's caps, odd runs a spin on the spot; the direction
    alternates every two runs. Returns the frame to stream and the speeds the controller should reach."""
    ru, mo = lim["rules"], lim["motion"]
    sign = 1 if (i // 2) % 2 == 0 else -1
    if i % 2 == 0:
        yaw = ru["arc_yaw_dps"]
        track_mm = lim["bodies"]["glide"]["track_um"] / 1000.0
        # the faster wheel at the arc cap: body speed = wheel cap - yaw (rad/s) x half the track
        v_body = ru["arc_wheel_speed_mm_s"] - math.radians(yaw) * track_mm / 2.0
        return {"kind": "arc", "v_cmd": mo["wheel_speed_fwd_confirmed_mm_s"], "yaw_cmd_cdps": sign * 100 * mo["yaw_rate_dps"],
                "v_want": 0.97 * v_body, "yaw_want_cdps": 0.98 * 100 * yaw}
    return {"kind": "spin", "v_cmd": 0, "yaw_cmd_cdps": sign * 100 * mo["yaw_rate_dps"], "v_want": 0.0,
            "yaw_want_cdps": 0.98 * 100 * mo["yaw_rate_dps"]}


async def _stream(link, v: int, yaw_cdps: int, stop: asyncio.Event):
    """WHEEL_VELOCITY every 50 ms (ttl 250 ms) and a LEASE every second, until `stop` is set."""
    n = 0
    while not stop.is_set():
        if n % 20 == 0:
            await link.command("LEASE", mask=0xC0, lease_ms=2000)
        await link.stream("WHEEL_VELOCITY", v_mm_s=v, yaw_rate_cdps=yaw_cdps, flags=0, ttl_ms=250)
        n += 1
        try:
            await asyncio.wait_for(stop.wait(), 0.05)
        except asyncio.TimeoutError:
            pass


async def one(kind: str, case: str, plan: dict, poll_s: float) -> dict:
    ctl = rig.start_controller(kind)
    body = Body(ctl.url)
    out: dict = {"controller": kind, "case": case if case != "turn" else plan["kind"]}
    go = None
    try:
        await body.start()
        loop = asyncio.get_running_loop()
        pose = "tall" if case == "tall" else "stand"
        res = await body.posture(pose)
        if not res.ok or body.state.posture != pose:
            raise RuntimeError(f"could not {pose}: {res}")
        seen: dict = {"link_lost": None, "peak_v": 0, "yaw_cdps": 0}

        def on_frame(name, f):
            if name == "STATE":
                seen["peak_v"] = max(seen["peak_v"], f["wheel_v_mm_s"])
                seen["yaw_cdps"] = f["wheel_yaw_cdps"]
            elif name == "EVENT" and f["event"] == LINK_LOST and seen["link_lost"] is None:
                seen["link_lost"] = (f["t_ms"], f["a"], loop.time())

        unsub = body.link.subscribe(on_frame)
        stop_stream = asyncio.Event()
        if case == "turn":
            go = asyncio.ensure_future(_stream(body.link, plan["v_cmd"], plan["yaw_cmd_cdps"], stop_stream))
        elif case == "straight":
            go = asyncio.ensure_future(body.go(1000))
        t_end = loop.time() + 6.0
        if case == "tall":
            await asyncio.sleep(0.3)                    # settled, not moving
        else:
            while loop.time() < t_end and (body.state.speed_mm_s < plan["v_want"]
                                           or abs(seen["yaw_cdps"]) < plan["yaw_want_cdps"]):
                await asyncio.sleep(0.002)
        speed_at_cut = body.state.speed_mm_s
        yaw_at_cut = seen["yaw_cdps"]
        if case != "tall" and (speed_at_cut < plan["v_want"] or abs(yaw_at_cut) < plan["yaw_want_cdps"]):
            raise RuntimeError(f"did not reach {plan['v_want']:.0f} mm/s and {plan['yaw_want_cdps']:.0f} cdeg/s "
                               f"(at {speed_at_cut}, {yaw_at_cut})")
        stop_stream.set()
        # The brain hangs: no more heartbeats and no commands. Only GET_STATUS still goes out: it needs
        # no link (PROTOCOL.md 11) and is how this tool sees the robot once telemetry stops (R17).
        link = body.link
        link.auto_reconnect = False
        if hasattr(link, "stop_heartbeat"):     # since 2026-12-04 the heartbeat may come from a helper process (item b)
            link.stop_heartbeat()
        elif link._hb_task is not None:
            link._hb_task.cancel()
        real_write = link._write

        def only_status(data: bytes):
            try:
                name, _ = codec.decode(data)
            except Exception:
                return
            if name == "GET_STATUS":
                real_write(data)

        link._write = only_status
        last_hb_loop = link._last_hb
        t_end = loop.time() + 4.0
        lower = upper = None
        polls = 0
        while loop.time() < t_end:
            await asyncio.sleep(poll_s)
            sent = loop.time()
            try:
                st = await link.status()
            except Exception:
                continue
            got = loop.time()
            polls += 1
            if st["posture"] == SIT and not (st["io"] & MOTOR_BIT) and seen["link_lost"] is not None:
                upper = got
                break
            lower = sent
        unsub()
        if upper is None:
            raise RuntimeError(f"never seated with the motors off: {seen}")
        ll_t, ll_a, ll_rx = seen["link_lost"]
        out.update(
            pose=pose,
            speed_at_cut_mm_s=speed_at_cut,
            yaw_at_cut_cdps=yaw_at_cut,
            peak_speed_mm_s=seen["peak_v"],
            link_lost_a_ms=ll_a,
            brain_last_hb_to_link_lost_rx_ms=round((ll_rx - last_hb_loop) * 1000.0, 1),
            # conservative: the time the first STATUS reply showing seated with the motors off arrived
            last_hb_to_seated_off_ms=round((upper - last_hb_loop) * 1000.0, 1),
            # the latest time it can have happened before: the send time of the last poll that was not yet seated
            last_hb_to_seated_off_lower_ms=round(((lower or last_hb_loop) - last_hb_loop) * 1000.0, 1),
            status_polls=polls,
        )
        return out
    finally:
        if go is not None:
            go.cancel()
        try:
            await asyncio.wait_for(body.close(), 2.0)
        except Exception:
            pass
        ctl.stop()


def summary(vals: list[float]) -> dict:
    return {"min": min(vals), "median": round(statistics.median(vals), 1), "max": max(vals), "n": len(vals)}


async def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=20)
    ap.add_argument("--controller", choices=("cpp", "py"), default="cpp")
    ap.add_argument("--out", default=None)
    ap.add_argument("--poll-ms", type=float, default=5.0)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--turn", action="store_true", help="arcs at the arc rule's caps and spins at the yaw cap, standing")
    g.add_argument("--tall", action="store_true", help="tall, not moving (the longest hip travel)")
    ap.add_argument("--budget", action="store_true",
                    help="fail above the claimed budget (detection + sit_budget_ms.total, Q21), not only the deadline")
    a = ap.parse_args(argv)
    deadline = spec_limit_ms()
    lim = load_limits()
    budget = budget_ms(lim)
    case = "turn" if a.turn else "tall" if a.tall else "straight"
    top_mm_s = lim["motion"]["wheel_speed_fwd_confirmed_mm_s"]
    runs = []
    for i in range(a.repeat):
        if case == "turn":
            plan = turn_plan(lim, i)
        else:
            plan = {"kind": case, "v_want": top_mm_s if case == "straight" else 0.0, "yaw_want_cdps": 0.0}
        r = await one(a.controller, case, plan, a.poll_ms / 1000.0)
        runs.append(r)
        print(f"  run {i + 1:2d} ({r['case']}, {r['pose']}): speed {r['speed_at_cut_mm_s']:.0f} mm/s, yaw "
              f"{r['yaw_at_cut_cdps'] / 100:.0f} deg/s; last heartbeat to seated with motors off "
              f"{r['last_hb_to_seated_off_lower_ms']}..{r['last_hb_to_seated_off_ms']} ms; LINK_LOST after "
              f"{r['link_lost_a_ms']} ms (controller), seen by the brain {r['brain_last_hb_to_link_lost_rx_ms']} ms",
              flush=True)
    up_s = summary([r["last_hb_to_seated_off_ms"] for r in runs])
    lo_s = summary([r["last_hb_to_seated_off_lower_ms"] for r in runs])
    ll_s = summary([r["link_lost_a_ms"] for r in runs])
    limit = budget if a.budget else deadline
    ok = up_s["max"] <= limit
    over_budget = [i + 1 for i, r in enumerate(runs) if r["last_hb_to_seated_off_ms"] > budget]
    res = {"controller": a.controller, "case": case, "deadline_ms": deadline, "budget_ms": budget, "limit_ms": limit,
           "top_speed_mm_s": top_mm_s, "pose": "TALL" if case == "tall" else "STAND",
           "poll_ms": a.poll_ms, "last_hb_to_seated_off_ms": up_s, "lower_bound_ms": lo_s,
           "link_lost_after_ms": ll_s, "margin_to_budget_ms": round(budget - up_s["max"], 1),
           "margin_to_deadline_ms": round(deadline - up_s["max"], 1), "runs_over_budget": over_budget,
           "pass": ok, "runs": runs}
    how = {"straight": f"standing, straight at {top_mm_s} mm/s", "tall": "tall, not moving",
           "turn": f"standing, arcs at {lim['rules']['arc_yaw_dps']} deg/s (faster wheel "
                   f"{lim['rules']['arc_wheel_speed_mm_s']} mm/s) and spins at {lim['motion']['yaw_rate_dps']} deg/s"}[case]
    print(f"brain lost -> seated, motors off ({a.repeat} runs, {a.controller}, {how}): "
          f"min {up_s['min']} / median {up_s['median']} / max {up_s['max']} ms (lower bounds min {lo_s['min']} / "
          f"median {lo_s['median']} / max {lo_s['max']} ms); budget {budget} ms (margin {budget - up_s['max']:.0f} ms), "
          f"deadline {deadline} ms (margin {deadline - up_s['max']:.0f} ms); limit used {limit} ms: "
          f"{'PASS' if ok else 'FAIL'}")
    if over_budget:
        print(f"WARNING (Q21, spec sit_budget_ms): {len(over_budget)} of {a.repeat} runs took longer than the claimed "
              f"budget of {budget} ms (detection {lim['motion']['heartbeat_lost_ms']} + sit {spec_budget()['total']} ms): "
              f"runs {over_budget}; worst {up_s['max']} ms")
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w") as f:
            json.dump(res, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
