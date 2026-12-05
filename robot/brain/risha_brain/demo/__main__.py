"""The live viewer: virtual controller + application + a local web page.

    cd robot/brain
    python3 -m risha_brain.demo                          # open the address it prints (it carries a token)
    python3 -m risha_brain.demo --model --script demo/hello.json --record   # with the paid model
    python3 -m risha_brain.demo --port 0                 # no model (the default): offline intents only

The viewer uses a new temporary memory folder unless --memory-dir is given, serves loopback only, and
needs the token in the printed address (review B13).

--record writes the run as a JSON timeline (demo/recordings/<script name>.json by default) that the
page can replay without a model or a server; risha_brain.demo.export turns one into a single file.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
import warnings
from pathlib import Path

from ..app.stack import make_stack
from ..voice.base import ConsoleTTS
from .server import DemoServer, Recorder

BRAIN = Path(__file__).resolve().parents[2]


async def run_script(stack, steps: list, log=print):
    app = stack.app
    last_say_mark = 0
    for step in steps:
        mark = len(app.events)
        if "say" in step:
            log(f"> {step['say']}")
            await app.person_started_speaking()        # holds an active body at once (fix round 4, R1)
            t = app.submit(step["say"])
            last_say_mark = mark
            if step.get("wait", True) is True:
                await t
                await app.speech_done()
        if "inject" in step:
            from .server import DemoServer as _  # noqa: F401
            await stack._demo.inject(step["inject"], step.get("value"))
        if "unlock" in step:
            stack.policy.unlock_owner("local_page")
        if "wait_tool" in step:
            since = last_say_mark
            for _ in range(int(step.get("timeout", 60) / 0.02)):
                if any(e["kind"] == "tool_start" and e["name"] == step["wait_tool"] for e in app.events[since:]):
                    break
                await asyncio.sleep(0.02)
        if "sleep" in step:
            await asyncio.sleep(step["sleep"])
        if step.get("wait_idle"):
            while app._turn_active:
                await asyncio.sleep(0.05)
            await app.speech_done()
            await app.background_done(120)


async def main(args):
    import tempfile
    # review B13: the viewer never touches the real memory book or state; it uses a throw-away folder
    # unless --memory-dir is given, and it connects the paid model only with --model
    scratch = Path(args.memory_dir).expanduser() if args.memory_dir else Path(tempfile.mkdtemp(prefix="risha-demo-"))
    use_model = args.model and not args.no_model
    stack = await make_stack(time_of_day=args.time, tts=ConsoleTTS(out=lambda s: print(s, flush=True)),
                             idle=not args.no_idle, connect_model=use_model,
                             memory_dir=str(scratch / "memory"), state_dir=str(scratch / "state"))
    if not use_model:
        stack.app.connected = False
        stack.app.connect = _offline_connect(stack.app)
    rec = Recorder() if args.record else None
    demo = DemoServer(stack, host=args.host, port=args.port, recorder=rec)
    stack._demo = demo
    port = await demo.start()
    print(f"Risha viewer at {demo.url}  (model {'connected' if stack.app.connected else 'OFF'}; "
          f"memory in {scratch})", flush=True)
    try:
        if args.script:
            spec = json.loads(Path(args.script).read_text())
            await asyncio.sleep(spec.get("start_delay_s", 1.0))
            await run_script(stack, spec["steps"])
            await asyncio.sleep(spec.get("end_delay_s", 2.0))
            if rec is not None:
                out = Path(args.out or BRAIN / "demo" / "recordings" / (Path(args.script).stem + ".json"))
                out.parent.mkdir(parents=True, exist_ok=True)
                meta = {"script": Path(args.script).name, "title": spec.get("title", ""),
                        "model_role": "voice" if stack.app.connected else None,
                        "turns": [{k: v for k, v in t.as_dict().items() if k in (
                            "ack_ms", "first_token_ms", "first_tool_ms", "first_speech_ms", "end_ms", "cost_usd",
                            "local", "error")} for t in stack.app.turns]}
                out.write_text(json.dumps({"meta": meta, "timeline": rec.items}, separators=(",", ":")))
                print(f"recording written: {out} ({out.stat().st_size // 1024} KB, {len(rec.items)} items)", flush=True)
            if not args.stay:
                return
        while True:
            await asyncio.sleep(3600)
    finally:
        await demo.close()
        await stack.close()


def _offline_connect(app):
    async def connect(timeout: float = 0.0, **_kw):
        app.emit("model_connect_failed", error="started with --no-model")
        return False
    return connect


def cli(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m risha_brain.demo", description=__doc__.splitlines()[0])
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--script", help="JSON script of utterances and injections to run")
    p.add_argument("--record", action="store_true", help="record a replayable JSON timeline")
    p.add_argument("--out", help="where to write the recording")
    p.add_argument("--stay", action="store_true", help="keep serving after the script")
    p.add_argument("--time", default=None, help="house clock HH:MM (quiet hours)")
    p.add_argument("--model", action="store_true", help="connect the paid model (default: offline intents only)")
    p.add_argument("--no-model", action="store_true", help="do not connect a model (the default; kept for old scripts)")
    p.add_argument("--memory-dir", help="memory and state folder for the demo (default: a new temporary folder)")
    p.add_argument("--no-idle", action="store_true", help="no idle life movements")
    args = p.parse_args(argv)
    warnings.filterwarnings("ignore")
    logging.basicConfig(level=logging.ERROR)
    try:
        asyncio.run(main(args))
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    cli()
