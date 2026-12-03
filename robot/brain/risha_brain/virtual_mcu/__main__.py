"""Start the virtual safety controller on a TCP port.

    python3 -m risha_brain.virtual_mcu --port 27182 --body glide

Options follow the host-build rules of PROTOCOL.md section 18, plus a few for the simulated world.
"""
from __future__ import annotations

import argparse
import asyncio

from ..link.codec import DEFAULT_TCP_PORT
from ..paths import load_limits
from .core import VirtualMCU, World
from .server import VirtualMCUServer


def _floats(text: str, n: int):
    parts = [float(x) for x in text.split(",")]
    if len(parts) != n:
        raise argparse.ArgumentTypeError(f"need {n} comma-separated numbers")
    return tuple(parts)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="risha_brain.virtual_mcu", description=__doc__.splitlines()[0])
    p.add_argument("--port", type=int, default=DEFAULT_TCP_PORT)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--body", choices=("glide", "wade", "none", "unknown"), default="glide")
    p.add_argument("--dev-jumper", action="store_true")
    p.add_argument("--boot-ms", type=int, default=load_limits()["link"]["host_boot_ms"],
                   help="time spent in BOOT after start (default: the host build's host_boot_ms, 300)")
    p.add_argument("--table", type=lambda t: _floats(t, 4), metavar="X0,X1,Y0,Y1",
                   help="table edges in mm; the robot starts at 0,0 facing +x")
    p.add_argument("--pad", type=lambda t: _floats(t, 2), metavar="X,Y", help="charging pad centre in mm")
    p.add_argument("--wall-x", type=float, help="a wall across the path at this x, in mm")
    p.add_argument("--battery-time-scale", type=float, default=1.0)
    p.add_argument("--thermal-time-scale", type=float, default=0.0,
                   help="servo warming model speed; 0 (default) reports the SIM_INPUT temperature as "
                        "it is, as PROTOCOL.md 18.6 asks of the host build")
    p.add_argument("--quiet", action="store_true")
    return p


async def _amain(args) -> None:
    world = World(table=args.table, pad=args.pad, wall_x=args.wall_x)
    mcu = VirtualMCU(args.body, dev_jumper=args.dev_jumper, boot_ms=args.boot_ms, world=world,
                     battery_time_scale=args.battery_time_scale,
                     thermal_time_scale=args.thermal_time_scale)
    server = VirtualMCUServer(mcu)
    port = await server.start_tcp(args.host, args.port)
    if not args.quiet:
        print(f"virtual spine: body {args.body}, listening on tcp://{args.host}:{port}", flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await server.close()


def main(argv=None) -> None:
    args = build_parser().parse_args(argv)
    try:
        asyncio.run(_amain(args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
