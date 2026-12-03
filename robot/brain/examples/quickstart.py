"""Start a virtual controller, connect a Body, stand, glide, sit, print the state."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from risha_brain.body import Body
from risha_brain.policy import Policy
from risha_brain.tools import ToolBox
from risha_brain.virtual_mcu import VirtualMCUServer


async def main():
    server = VirtualMCUServer(body="glide")              # the simulated safety controller
    port = await server.start_tcp(port=0)                # port 0 picks a free port
    body = Body(f"tcp://127.0.0.1:{port}")               # a serial path such as /dev/ttyACM0 works the same
    await body.start()
    tools = ToolBox(body, Policy(body=body))
    for name, args in (("posture", {"pose": "stand"}), ("go", {"distance_cm": 40, "turn_deg": 90}),
                         ("posture", {"pose": "sit"}), ("status", {})):
        result = await tools.call_tool(name, args)
        print(f"{name}: {result.text}")
    s = body.state
    print(f"state: posture={s.posture} pose=({s.x_mm:.0f} mm, {s.y_mm:.0f} mm, {s.heading_deg:.0f} deg) "
          f"battery={s.battery_pct}% crest={s.crest} body={s.body_type} faults={list(s.faults)}")
    await body.close()
    await server.close()


asyncio.run(main())
