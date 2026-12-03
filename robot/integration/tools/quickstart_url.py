"""brain/examples/quickstart.py, but against a controller given by URL (default the C++ host on 27182).

Usage: python3 quickstart_url.py [tcp://127.0.0.1:27182]
Same three tool calls and the same printout as the brain's quickstart; no virtual controller is started.
"""
import asyncio
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "brain"))
from risha_brain.body import Body  # noqa: E402
from risha_brain.policy import Policy  # noqa: E402
from risha_brain.tools import ToolBox  # noqa: E402


async def main(url):
    t0 = time.monotonic()
    body = Body(url)
    await body.start()
    h = body.link.hello
    print(f"hello: result={h.get('result')} body_type={h.get('body_type')} limits_crc32=0x{h.get('limits_crc32', 0):08X} "
          f"limits_ok={body.link.limits_ok}")
    tools = ToolBox(body, Policy(body=body))
    for name, args in (("posture", {"pose": "stand"}), ("go", {"distance_cm": 40, "turn_deg": 90}), ("status", {})):
        result = await tools.call_tool(name, args)
        print(f"{name}: {result.text}")
    s = body.state
    print(f"state: posture={s.posture} pose=({s.x_mm:.0f} mm, {s.y_mm:.0f} mm, {s.heading_deg:.0f} deg) "
          f"battery={s.battery_pct}% crest={s.crest} body={s.body_type} faults={list(s.faults)}")
    print(f"elapsed {time.monotonic() - t0:.2f} s")
    await body.close()


asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "tcp://127.0.0.1:27182"))
