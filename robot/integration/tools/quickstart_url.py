"""brain/examples/quickstart.py, but against a controller given by URL (default the C++ host on 27182).

Usage: python3 quickstart_url.py [tcp://127.0.0.1:27182]
Same three tool calls and the same printout as the brain's quickstart; no virtual controller is started.

Exit status (review I-10): 0 only when the link came up with matching limits, no tool call returned an
error, and the robot ended where the calls put it: standing, 40 cm along +y after a 90 deg left turn
(within 10 mm and 2 deg). Before, the script exited 0 whatever the tools answered, so a refused posture
or go still passed the run_all step.
"""
import asyncio
import math
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "brain"))
from risha_brain.body import Body  # noqa: E402
from risha_brain.policy import Policy  # noqa: E402
from risha_brain.tools import ToolBox  # noqa: E402

CALLS = (("posture", {"pose": "stand"}), ("go", {"distance_cm": 40, "turn_deg": 90}), ("status", {}))
WANT = {"x_mm": 0.0, "y_mm": 400.0, "heading_deg": 90.0, "posture": "stand"}
TOL_MM, TOL_DEG = 10.0, 2.0


async def main(url) -> list[str]:
    t0 = time.monotonic()
    body = Body(url)
    await body.start()
    problems = []
    h = body.link.hello
    print(f"hello: result={h.get('result')} body_type={h.get('body_type')} limits_crc32=0x{h.get('limits_crc32', 0):08X} "
          f"limits_ok={body.link.limits_ok}")
    if h.get("result") != 0 or not body.link.limits_ok:
        problems.append(f"hello result {h.get('result')}, limits_ok {body.link.limits_ok}")
    tools = ToolBox(body, Policy(body=body))
    x0, y0, h0 = body.state.x_mm, body.state.y_mm, body.state.heading_deg
    for name, args in CALLS:
        result = await tools.call_tool(name, args)
        print(f"{name}: {result.text}")
        if result.is_error:
            problems.append(f"{name} {args} returned an error: {result.text[:120]}")
    s = body.state
    print(f"state: posture={s.posture} pose=({s.x_mm:.0f} mm, {s.y_mm:.0f} mm, {s.heading_deg:.0f} deg) "
          f"battery={s.battery_pct}% crest={s.crest} body={s.body_type} faults={list(s.faults)}")
    # the go turned first (heading h0 + 90) and then drove 400 mm along the new heading
    hd = math.radians(h0 + WANT["heading_deg"])
    ex, ey = x0 + 400.0 * math.cos(hd), y0 + 400.0 * math.sin(hd)
    dh = (s.heading_deg - h0 - WANT["heading_deg"] + 540.0) % 360.0 - 180.0
    if math.hypot(s.x_mm - ex, s.y_mm - ey) > TOL_MM or abs(dh) > TOL_DEG:
        problems.append(f"ended at ({s.x_mm:.0f}, {s.y_mm:.0f}) mm heading {s.heading_deg:.1f} deg; wanted "
                        f"({ex:.0f}, {ey:.0f}) mm heading {h0 + 90:.0f} deg (+/- {TOL_MM:.0f} mm, {TOL_DEG:.0f} deg)")
    if s.posture != WANT["posture"]:
        problems.append(f"ended in posture {s.posture}, wanted {WANT['posture']}")
    if s.faults:
        problems.append(f"faults latched: {list(s.faults)}")
    print(f"elapsed {time.monotonic() - t0:.2f} s")
    await body.close()
    return problems


if __name__ == "__main__":
    bad = asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "tcp://127.0.0.1:27182"))
    for b in bad:
        print("QUICKSTART FAILED:", b)
    print("quickstart: " + ("FAILED" if bad else "all three calls accepted, pose as expected"))
    sys.exit(1 if bad else 0)
