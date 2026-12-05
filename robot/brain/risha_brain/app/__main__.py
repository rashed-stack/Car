"""Talk to Risha in a terminal (product mode, text console standing in for the voice pipeline).

    cd robot/brain
    python3 -m risha_brain.app                         # starts its own virtual controller on a desk
    python3 -m risha_brain.app --controller /dev/ttyACM0
    python3 -m risha_brain.app --time 10:30 --owner    # house clock at 10:30, owner unlocked

Type a line and press Enter: it is one utterance ("hey risha" at the start is optional). "stop" works at
any time without the model. Lines starting with "/" are console commands: /crest up|half|flat,
/unlock, /lock, /status, /quit.
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import warnings

from ..voice.base import ConsoleTTS, ConsoleWake
from .stack import make_stack


async def main(args):
    s = await make_stack(time_of_day=args.time, owner=args.owner, controller_url=args.controller,
                         tts=ConsoleTTS(simulate_time=not args.fast), idle=not args.no_idle)
    app = s.app
    print(f"Risha is ready ({'model connected' if app.connected else 'OFFLINE: model not reachable'}; "
          f"persona: {app.persona.sources['prompt']}). Type to talk, /quit to leave.", flush=True)
    wake = ConsoleWake()
    reader = asyncio.create_task(wake.read_stdin())
    pending: set[asyncio.Task] = set()
    try:
        while True:
            line = await wake.lines.get()
            if line is None:
                break
            text = line.strip()
            if text.startswith("/"):
                cmd, *rest = text[1:].split()
                if cmd == "quit":
                    break
                if cmd == "crest" and rest:
                    s.body.devices.crest.set(rest[0])
                elif cmd == "unlock":
                    s.policy.unlock_owner("local_page")
                elif cmd == "lock":
                    s.policy.lock()
                elif cmd == "status":
                    print((await s.toolbox.call_tool("status", {})).text)
                continue
            low = text.lower()
            for p in ConsoleWake.PHRASES:
                if low.startswith(p):
                    text = text[len(p):].lstrip(" ,")
            await app.person_started_speaking()        # holds an active body at once (fix round 4, R1)
            t = app.submit(text)
            pending.add(t)
            t.add_done_callback(pending.discard)
        for t in list(pending):
            await t
        await app.speech_done()
        await app.background_done(60)
    finally:
        reader.cancel()
        await s.close()


def cli(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m risha_brain.app", description=__doc__.splitlines()[0])
    p.add_argument("--controller", help="tcp://host:port or a serial path; default: start a virtual controller")
    p.add_argument("--time", help="house clock HH:MM (for quiet hours); default: the real local time")
    p.add_argument("--owner", action="store_true", help="start with the owner unlocked")
    p.add_argument("--fast", action="store_true", help="do not wait the simulated speaking time")
    p.add_argument("--no-idle", action="store_true", help="no idle life movements")
    args = p.parse_args(argv)
    warnings.filterwarnings("ignore")
    logging.basicConfig(level=logging.ERROR)
    asyncio.run(main(args))


if __name__ == "__main__":
    cli()
