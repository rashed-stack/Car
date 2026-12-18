"""Start a virtual controller (or connect to the one at the URL given), connect a Body, stand, glide, rise to
tall and try to drive (refused: revision C drives only standing), sit, print the state.

Usage: python3 examples/quickstart.py [tcp://127.0.0.1:PORT]     # e.g. the C++ host build risha_mcu_host
Exit status 1 when a call that should pass was refused, or the drive in tall was not refused."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from risha_brain.body import Body
from risha_brain.policy import Policy
from risha_brain.tools import ToolBox
from risha_brain.virtual_mcu import VirtualMCUServer

# (tool, arguments, should it be refused?)
CALLS = (("posture", {"pose": "stand"}, False), ("go", {"distance_cm": 40, "turn_deg": 90}, False),
         ("posture", {"pose": "tall"}, False), ("go", {"distance_cm": 20}, True),
         ("posture", {"pose": "sit"}, False), ("status", {}, False))


async def main(url: str | None) -> int:
    server = None
    if url is None:
        server = VirtualMCUServer(body="glide")          # the simulated safety controller
        port = await server.start_tcp(port=0)            # port 0 picks a free port
        url = f"tcp://127.0.0.1:{port}"
    body = Body(url)                                     # a serial path such as /dev/ttyACM0 works the same
    await body.start()
    h = body.link.hello
    print(f"hello: result={h.get('result')} proto={h.get('proto_major')}.{h.get('proto_minor')} "
          f"limits_ok={body.link.limits_ok} limits_ext_ok={body.link.limits_ext_ok}")
    tools = ToolBox(body, Policy(body=body))
    bad = 0
    for name, args, refuse in CALLS:
        x0 = body.state.x_mm, body.state.y_mm
        result = await tools.call_tool(name, args)
        moved = abs(body.state.x_mm - x0[0]) + abs(body.state.y_mm - x0[1])
        ok = result.is_error == refuse and not (refuse and moved > 1.0)
        bad += not ok
        print(f"{name} {args}: {'ok' if ok else 'WRONG'}: {result.text}")
    s = body.state
    print(f"state: posture={s.posture} pose=({s.x_mm:.0f} mm, {s.y_mm:.0f} mm, {s.heading_deg:.0f} deg) "
          f"battery={s.battery_pct}% crest={s.crest} body={s.body_type} faults={list(s.faults)}")
    bad += s.posture != "sit"
    await body.close()
    if server is not None:
        await server.close()
    print("quickstart: " + ("FAILED" if bad else "stood, glided, refused to drive in tall, sat"))
    return 1 if bad else 0


sys.exit(asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else None)))
