"""Measure, in real time over TCP on this machine, what the simulated-time tests cannot: how long the
local voice acknowledgement takes to reach the controller, and how late heartbeats get.

    python3 examples/measure_latency.py [seconds]

These are numbers for a Python process talking to the virtual controller in the same process over
the loopback interface. They say nothing about USB latency on the robot (not tested on hardware).
"""
import asyncio
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from risha_brain.body import Body
from risha_brain.reflex import ACK_BUDGET_MS, Reflexes
from risha_brain.virtual_mcu import VirtualMCUServer


async def main(seconds: float):
    server = VirtualMCUServer()
    port = await server.start_tcp(port=0)
    body = Body(f"tcp://127.0.0.1:{port}")
    await body.start()
    reflex = Reflexes(body, idle=False)
    ages = []
    body.link.subscribe(lambda n, f: ages.append(f["hb_age_ms"]) if n == "STATE" else None)
    acks, moves = [], []
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        h3 = server.mcu.cmd[4]
        t0 = time.perf_counter()
        ms = await reflex.voice_turn_started()
        while server.mcu.cmd[4] == h3:
            await asyncio.sleep(0.0005)
        moves.append((time.perf_counter() - t0) * 1000.0)
        acks.append(ms)
        await reflex.voice_turn_ended()
        await asyncio.sleep(0.4)
    q = lambda xs, p: sorted(xs)[min(len(xs) - 1, int(len(xs) * p))]
    print(f"voice acknowledgements: {len(acks)} (budget {ACK_BUDGET_MS} ms)")
    print(f"  call -> controller accepted the move: median {statistics.median(acks):.2f} ms, max {max(acks):.2f} ms")
    print(f"  call -> head joint moving:            median {statistics.median(moves):.2f} ms, max {max(moves):.2f} ms")
    print(f"heartbeat age seen by the controller over {len(ages)} STATE frames: "
          f"median {statistics.median(ages)} ms, 99th percentile {q(ages, 0.99)} ms, max {max(ages)} ms (lost at 100 ms)")
    print(f"link: {body.link.stats['retries']} retries, {body.link.stats['link_failures']} link failures, "
          f"{server.ticks_slipped} controller ticks slipped")
    await body.close()
    await server.close()


asyncio.run(main(float(sys.argv[1]) if len(sys.argv) > 1 else 10.0))
