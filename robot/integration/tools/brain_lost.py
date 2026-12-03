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

  python3 tools/brain_lost.py --repeat 20 --out /path/brain_lost.json [--controller cpp|py]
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
    spec = load_spec()

    def find(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "sit_budget_ms" and isinstance(v, dict) and "deadline" in v:
                    return v["deadline"]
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
    return int(v)


async def one(kind: str, top_wanted: float, poll_s: float) -> dict:
    ctl = rig.start_controller(kind)
    body = Body(ctl.url)
    out: dict = {"controller": kind}
    try:
        await body.start()
        loop = asyncio.get_running_loop()
        res = await body.posture("tall")
        if not res.ok or body.state.posture != "tall":
            raise RuntimeError(f"could not stand tall: {res}")
        seen: dict = {"link_lost": None, "peak_v": 0}

        def on_frame(name, f):
            if name == "STATE":
                seen["peak_v"] = max(seen["peak_v"], f["wheel_v_mm_s"])
            elif name == "EVENT" and f["event"] == LINK_LOST and seen["link_lost"] is None:
                seen["link_lost"] = (f["t_ms"], f["a"], loop.time())

        unsub = body.link.subscribe(on_frame)
        go = asyncio.ensure_future(body.go(1000))
        t_end = loop.time() + 5.0
        while loop.time() < t_end and body.state.speed_mm_s < top_wanted:
            await asyncio.sleep(0.002)
        speed_at_cut = body.state.speed_mm_s
        if speed_at_cut < top_wanted:
            raise RuntimeError(f"did not reach {top_wanted} mm/s (at {speed_at_cut})")
        # The brain hangs: no more heartbeats and no commands. Only GET_STATUS still goes out: it needs
        # no link (PROTOCOL.md 11) and is how this tool sees the robot once telemetry stops (R17).
        link = body.link
        link.auto_reconnect = False
        if link._hb_task is not None:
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
    a = ap.parse_args()
    limit = spec_limit_ms()
    top_mm_s = load_limits()["motion"]["wheel_speed_fwd_confirmed_mm_s"]
    runs = []
    for i in range(a.repeat):
        r = await one(a.controller, top_mm_s, a.poll_ms / 1000.0)
        runs.append(r)
        print(f"  run {i + 1:2d}: speed {r['speed_at_cut_mm_s']:.0f} mm/s; last heartbeat to seated with motors off "
              f"{r['last_hb_to_seated_off_lower_ms']}..{r['last_hb_to_seated_off_ms']} ms; LINK_LOST after "
              f"{r['link_lost_a_ms']} ms (controller), seen by the brain {r['brain_last_hb_to_link_lost_rx_ms']} ms",
              flush=True)
    up_s = summary([r["last_hb_to_seated_off_ms"] for r in runs])
    lo_s = summary([r["last_hb_to_seated_off_lower_ms"] for r in runs])
    ll_s = summary([r["link_lost_a_ms"] for r in runs])
    ok = up_s["max"] <= limit
    res = {"controller": a.controller, "limit_ms": limit, "top_speed_mm_s": top_mm_s, "pose": "TALL",
           "poll_ms": a.poll_ms, "last_hb_to_seated_off_ms": up_s, "lower_bound_ms": lo_s,
           "link_lost_after_ms": ll_s, "pass": ok, "runs": runs}
    print(f"brain lost -> seated, motors off ({a.repeat} runs, {a.controller}, tall, {top_mm_s} mm/s): "
          f"min {up_s['min']} / median {up_s['median']} / max {up_s['max']} ms (lower bounds min {lo_s['min']} / "
          f"median {lo_s['median']} / max {lo_s['max']} ms); limit {limit} ms: {'PASS' if ok else 'FAIL'}")
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w") as f:
            json.dump(res, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
