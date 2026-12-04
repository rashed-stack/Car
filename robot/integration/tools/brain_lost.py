"""Brain lost, through the whole stack (revision B, step 3).

Each repeat starts a fresh controller (the C++ host build by default), connects the real brain Body
and Link to it over TCP, stands TALL, and drives forward with Body.go at normal pace (250 mm/s while
the floor is confirmed). Once the wheels are at top speed the brain "hangs": the heartbeat task is
cancelled and every later write is dropped, but the brain keeps reading what the controller sends.

Telemetry stops when the link is lost (PROTOCOL.md 10, R17), so the tool polls GET_STATUS (which
needs no link) every --poll-ms and times, on the brain's clock, from the moment the last heartbeat
was sent to the arrival of the first STATUS that shows posture SIT with io MOTOR_ENABLE low. That
arrival time is an upper bound (it includes the TCP hops and up to one poll period); the send time of
the last poll that was not yet seated is reported as the lower bound. The controller's LINK_LOST
event `a` (age of the last heartbeat when it fired) is reported too.

Limit: the brain-lost sit_budget_ms deadline in spec.json (1500 ms).

--turn (review P-03): instead of a straight go, the brain streams WHEEL_VELOCITY at the top speed and
the yaw cap (250 mm/s and 65 deg/s while the floor is confirmed, tall), an arc, and hangs once both
are reached. The outer wheel then runs at about 331 mm/s, so braking takes longer than straight: the
spec budget (sit_budget_ms, PROTOCOL.md 11.1) assumes straight driving. The run reports the margin to
the 1500 ms deadline and names proposal Q21 (review/mind/SPEC_CHANGES_PROPOSED.md) when the turning
case is slower than the straight budget, so the gap stays visible until the spec takes it in.

  python3 tools/brain_lost.py --repeat 20 --out /path/brain_lost.json [--controller cpp|py] [--turn]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import sys
import time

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


async def _arc(link, v: int, yaw_cdps: int, stop: asyncio.Event):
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


async def one(kind: str, top_wanted: float, poll_s: float, turn_cdps: int = 0) -> dict:
    ctl = rig.start_controller(kind)
    body = Body(ctl.url)
    out: dict = {"controller": kind}
    try:
        await body.start()
        loop = asyncio.get_running_loop()
        res = await body.posture("tall")
        if not res.ok or body.state.posture != "tall":
            raise RuntimeError(f"could not stand tall: {res}")
        seen: dict = {"link_lost": None, "peak_v": 0, "yaw_cdps": 0}

        def on_frame(name, f):
            if name == "STATE":
                seen["peak_v"] = max(seen["peak_v"], f["wheel_v_mm_s"])
                seen["yaw_cdps"] = f["wheel_yaw_cdps"]
            elif name == "EVENT" and f["event"] == LINK_LOST and seen["link_lost"] is None:
                seen["link_lost"] = (f["t_ms"], f["a"], loop.time())

        unsub = body.link.subscribe(on_frame)
        stop_arc = asyncio.Event()
        if turn_cdps:
            go = asyncio.ensure_future(_arc(body.link, int(top_wanted), turn_cdps, stop_arc))
        else:
            go = asyncio.ensure_future(body.go(1000))
        t_end = loop.time() + 5.0
        yaw_wanted = 0.98 * abs(turn_cdps)          # STATE reports 64.45 deg/s for a 65 deg/s request
        while loop.time() < t_end and (body.state.speed_mm_s < top_wanted
                                       or abs(seen["yaw_cdps"]) < yaw_wanted):
            await asyncio.sleep(0.002)
        speed_at_cut = body.state.speed_mm_s
        yaw_at_cut = seen["yaw_cdps"]
        if speed_at_cut < top_wanted or abs(yaw_at_cut) < yaw_wanted:
            raise RuntimeError(f"did not reach {top_wanted} mm/s and {turn_cdps} cdeg/s (at {speed_at_cut}, {yaw_at_cut})")
        stop_arc.set()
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
        go.cancel()
        if upper is None:
            raise RuntimeError(f"never seated with the motors off: {seen}")
        ll_t, ll_a, ll_rx = seen["link_lost"]
        out.update(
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
        try:
            await asyncio.wait_for(body.close(), 2.0)
        except Exception:
            pass
        ctl.stop()


def summary(vals: list[float]) -> dict:
    return {"min": min(vals), "median": statistics.median(vals), "max": max(vals), "n": len(vals)}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=20)
    ap.add_argument("--controller", choices=("cpp", "py"), default="cpp")
    ap.add_argument("--out", default=None)
    ap.add_argument("--poll-ms", type=float, default=5.0)
    ap.add_argument("--turn", action="store_true", help="drive an arc at the yaw cap (review P-03)")
    a = ap.parse_args()
    limit = spec_limit_ms()
    lim = load_limits()
    top_mm_s = lim["motion"]["wheel_speed_fwd_confirmed_mm_s"]
    turn = lim["motion"]["yaw_rate_dps"] * 100 if a.turn else 0
    runs = []
    for i in range(a.repeat):
        r = await one(a.controller, top_mm_s, a.poll_ms / 1000.0, turn_cdps=(turn if i % 2 == 0 else -turn))
        runs.append(r)
        print(f"  run {i + 1:2d}: speed {r['speed_at_cut_mm_s']:.0f} mm/s, yaw {r['yaw_at_cut_cdps'] / 100:.0f} deg/s; "
              f"last heartbeat to seated with motors off "
              f"{r['last_hb_to_seated_off_lower_ms']}..{r['last_hb_to_seated_off_ms']} ms; LINK_LOST after "
              f"{r['link_lost_a_ms']} ms (controller), seen by the brain {r['brain_last_hb_to_link_lost_rx_ms']} ms",
              flush=True)
    up_s = summary([r["last_hb_to_seated_off_ms"] for r in runs])
    lo_s = summary([r["last_hb_to_seated_off_lower_ms"] for r in runs])
    ll_s = summary([r["link_lost_a_ms"] for r in runs])
    ok = up_s["max"] <= limit
    res = {"controller": a.controller, "limit_ms": limit, "top_speed_mm_s": top_mm_s, "pose": "TALL",
           "yaw_cdps": turn, "poll_ms": a.poll_ms, "last_hb_to_seated_off_ms": up_s, "lower_bound_ms": lo_s,
           "link_lost_after_ms": ll_s, "margin_ms": round(limit - up_s["max"], 1), "pass": ok, "runs": runs}
    how = f"arc at {turn / 100:.0f} deg/s" if turn else "straight"
    print(f"brain lost -> seated, motors off ({a.repeat} runs, {a.controller}, tall, {top_mm_s} mm/s, {how}): "
          f"min {up_s['min']} / median {up_s['median']} / max {up_s['max']} ms (lower bounds min {lo_s['min']} / "
          f"median {lo_s['median']} / max {lo_s['max']} ms); limit {limit} ms, margin {limit - up_s['max']:.0f} ms: "
          f"{'PASS' if ok else 'FAIL'}")
    if turn:
        # the spec's own budget is for straight driving: name the open proposal while turning is slower
        # detection (heartbeat_lost_ms) + the spec's sit budget total (PROTOCOL.md 11.1), straight driving
        spec_nominal = lim["motion"]["heartbeat_lost_ms"] + int(spec_budget()["total"])
        if lo_s["min"] > spec_nominal:
            print(f"WARNING (open proposal Q21, review P-03/I-12): turning at the yaw cap the sit takes at least "
                  f"{lo_s['min']:.0f} ms from the last heartbeat, more than the spec's straight-line budget "
                  f"({spec_nominal} ms nominal); margin to {limit} ms is only {limit - up_s['max']:.0f} ms.")
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w") as f:
            json.dump(res, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
