"""python3 -m risha_setup: read SetupConfig, make the ports (robot, or the fakes with --fake for a run on a
computer that is not the robot), start the link to mindd, the 1 s tick and the listeners.

--fake also starts a FakeMind on the configured socket, so the page can be tried in a browser on this computer
(the end-to-end check does this); it is never the product's mode."""
from __future__ import annotations

import argparse
import asyncio
import os
import signal
from pathlib import Path

from . import config as C
from .clock import SystemClock
from .core import SetupCore
from .gate import MemoryGuard
from .link import MindLink
from .ports import robot_ports
from .server import servers


async def run(args):
    clock = SystemClock()
    fake = None
    if args.fake:
        # review S1A-12: --fake (fakes for every port, loopback allowed) is a development run on a computer, never
        # the product: it refuses the product's data root and any listen address but loopback
        import ipaddress
        if Path(args.data_root).resolve() == Path("/var/lib/risha") or not ipaddress.ip_address(args.host).is_loopback:
            raise SystemExit("--fake runs only on a loopback address with its own data root")
        from .fakes import FakeMind, FakeNetwork, fake_ports
        ports = fake_ports(network=FakeNetwork(addresses=[args.host], interfaces={"lo": [args.host]}))
    else:
        ports = robot_ports()
    cfg = C.SetupConfig(data_root=Path(args.data_root), run_dir=Path(args.run_dir), https_port=args.https_port,
                        http_port=args.http_port, allow_loopback=bool(args.fake),
                        own_names=tuple(args.name or ["risha.local"]))
    core = SetupCore(cfg, clock, ports)
    if args.fake:
        os.makedirs(cfg.run_dir, exist_ok=True)
        fake = FakeMind(cfg.mind_socket, clock)
        await fake.start()
    if not args.fake:
        import pwd                                      # mindd runs as the spec's user risha (needs the robot)
        cfg.mind_uid = pwd.getpwnam("risha").pw_uid
    link = MindLink(cfg.mind_socket, on_event=core.on_event, on_up=core.on_link_up, on_down=core.on_link_down,
                    peer_uid=cfg.mind_uid)
    core.link = link
    await link.start()
    srvs = servers(core, hosts=[args.host] if args.fake else None, memory=MemoryGuard(clock))
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)

    async def ticker():
        ping = None
        while not stop.is_set():
            core.tick()
            if fake:
                fake.tick()
            await core.flush()
            if ping is None or ping.done():
                ping = asyncio.create_task(core.ping())
            await asyncio.sleep(1.0)
    tasks = [asyncio.create_task(s.serve()) for s in srvs] + [asyncio.create_task(ticker())]
    if args.fake and args.control:
        tasks.append(asyncio.create_task(control_server(args.control, fake, clock)))
    await stop.wait()
    for s in srvs:
        s.should_exit = True
    await asyncio.sleep(0.2)
    for t in tasks:
        t.cancel()
    await link.close()
    if fake:
        await fake.stop()
    core.stop()


async def control_server(path, fake, clock):
    """--fake only: a Unix socket where a test plays the eye board (`hold 3.0`) and reads the left eye (`code`)."""
    async def handle(reader, writer):
        line = (await reader.readline()).decode().strip()
        if line.startswith("hold "):
            out = fake.crown_hold(float(line.split()[1]))
        elif line == "code":
            out = fake.left[1] if fake.left else ""
        elif line == "fingerprint":
            out = fake.right[1] if fake.right else ""
        else:
            out = "?"
        writer.write((str(out) + "\n").encode())
        await writer.drain()
        writer.close()
    srv = await asyncio.start_unix_server(handle, path=path)
    async with srv:
        await srv.serve_forever()


def main():
    p = argparse.ArgumentParser(prog="risha_setup")
    p.add_argument("--data-root", default="/var/lib/risha")
    p.add_argument("--run-dir", default="/run/risha")
    p.add_argument("--https-port", type=int, default=443)
    p.add_argument("--http-port", type=int, default=80)
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--name", action="append")
    p.add_argument("--fake", action="store_true", help="fakes for every port and a FakeMind (not the product)")
    p.add_argument("--control", default=None, help="--fake only: a socket to play the eye board")
    asyncio.run(run(p.parse_args()))


if __name__ == "__main__":
    main()
