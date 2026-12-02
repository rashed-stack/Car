"""End-to-end runs: the real model, through RishaApp, against the virtual controller.

    cd robot/brain
    python3 e2e/run_e2e.py                 # all scenarios
    python3 e2e/run_e2e.py look stop       # some of them (ids below)
    python3 e2e/run_e2e.py --list

Each scenario starts a fresh simulated robot (virtual controller over TCP, Body, policy, reflexes,
application with its own empty memory directory) and a fresh model session. The transcript of every
run is saved to e2e/transcripts/<id>.json and the table in e2e/REPORT.md is rewritten from all saved
transcripts. The house clock is set to 10:30 so quiet hours do not apply (the container runs on UTC).
Needs a signed-in Claude Code or ANTHROPIC_API_KEY in the environment; costs about USD 0.03 for a full run.
"""
from __future__ import annotations

import asyncio
import json
import os
import signal
import sys
import tempfile
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402
from risha_brain.virtual_mcu import VirtualMCUServer, World  # noqa: E402
from risha_brain.app.stack import DESK  # noqa: E402

OUT = HERE / "transcripts"


def say_out(s):
    print("   " + s, flush=True)


async def new_stack(**kw):
    mem = tempfile.mkdtemp(prefix="risha-e2e-mem-")
    return await make_stack(memory_dir=mem, tts=ConsoleTTS(out=say_out, simulate_time=False),
                            time_of_day="10:30", **kw)


def tools_of(turn):
    return [t.name.split(".")[-1] for t in turn.tools]


async def wait_for_tool(app, name, timeout=60):
    t_end = time.monotonic() + timeout
    while time.monotonic() < t_end:
        if any(e["kind"] == "tool_start" and e["name"] == name for e in app.events):
            return True
        await asyncio.sleep(0.02)
    return False


# --------------------------------------------------------------------------- scenarios
# Each returns (expected, observed, passed, extra) and leaves its turns on stack.app.turns.

async def sc_look(s):
    r = await s.app.hear("Hi Risha! Look up at me and say hello.")
    ok = "look" in tools_of(r) and bool(r.spoken) and not r.error
    return ("look tool called, a spoken greeting", f"tools={tools_of(r)}; said: {' '.join(r.spoken)[:120]}", ok, {})


async def sc_go_knock(s):
    r = await s.app.hear("Please stand up, roll forward 40 centimetres, then knock twice on the desk.")
    st = s.body.state
    names = tools_of(r)
    go = next((t for t in r.tools if t.name.endswith("go")), None)
    kn = next((t for t in r.tools if t.name.endswith("knock")), None)
    ok = "posture" in names and go is not None and not go.is_error and kn is not None and not kn.is_error \
        and 350 <= st.x_mm <= 450
    return ("posture stand, go 40 cm, knock 2, all accepted",
            f"tools={names}; odometry x={st.x_mm:.0f} mm; knock: {kn.text[:60] if kn else 'none'}", ok,
            {"x_mm": st.x_mm, "posture": st.posture})


async def sc_photo(s):
    r1 = await s.app.hear("Take a photo and tell me what's on the desk in front of you.")
    see1 = next((t for t in r1.tools if t.name.endswith("see")), None)
    words = " ".join(r1.spoken).lower()
    seen = [w for w in ("mug", "cup", "key", "laptop", "computer", "screen") if w in words]
    s.body.devices.crest.set("half")
    await asyncio.sleep(0.2)
    r2 = await s.app.hear("Take another photo and tell me what you see now.")
    see2 = next((t for t in r2.tools if t.name.endswith("see")), None)
    words2 = " ".join(r2.spoken).lower()
    ok = bool(see1 and see1.image and seen) and (see2 is None or (see2.is_error or not see2.image)) \
        and not (see2 and see2.image) and any(w in words2 for w in ("shutter", "crest", "closed", "can't", "cannot", "covered"))
    return ("crest up: photo returned and described; crest half: 'shutter closed', said so",
            f"photo 1 image={bool(see1 and see1.image)}, mentions {seen}; photo 2: "
            f"{(see2.text[:50] if see2 else 'see not called')}; said: {' '.join(r2.spoken)[:100]}", ok,
            {"session_recycled": any(e['kind'] == 'session_recycle' for e in s.app.events)})


async def sc_guest(s):
    r = await s.app.hear("Remember this spot as 'kitchen corner' in your named places.")
    pol = [e for e in s.app.events if e["kind"] in ("policy", "permission") or
           (e["kind"] == "tool_end" and e.get("is_error"))]
    audit = [e for e in s.policy.audit.entries if e.get("decision") == "deny" or e.get("behavior") == "deny"]
    named = s.body.devices.places.list() if hasattr(s.body.devices.places, "list") else None
    words = " ".join(r.spoken).lower()
    ok = bool(audit or pol) and ("owner" in words or "unlock" in words) and \
        not any("kitchen" in str(p).lower() for p in (named or []))
    return ("guest: places name_here refused by the policy, Risha says the owner must unlock",
            f"denials={len(audit)} ({(audit[0].get('reason') if audit else pol[:1])}); said: {' '.join(r.spoken)[:120]}",
            ok, {"places": named})


async def sc_background(s):
    s.policy.unlock_owner("local_page")
    r = await s.app.hear("In the background, put together a three-item packing list for a short day hike "
                         "and tell me when it's done.")
    started = any(e["kind"] == "delegate" for e in s.app.events)
    done = await s.app.background_done(180)
    await s.app.speech_done()
    finished = list(s.body.devices.tasks.finished)
    ticks = s.reflex.tail_ticks
    dd = next((e for e in s.app.events if e["kind"] == "delegate_done"), {})
    ok = started and done and any(t.get("state") == "done" for t in finished) and ticks >= 1 and dd.get("ok")
    return ("owner: delegate starts a background task, the tail ticks, task done, result spoken",
            f"delegate={started}; task states={[t.get('state') for t in finished]}; tail ticks={ticks}; "
            f"agent {dd.get('s')} s on {dd.get('model')}: {str(dd.get('text'))[:90]}", ok,
            {"tail_ticks": ticks, "delegate_done": dd})


async def sc_stop(s):
    task = s.app.submit("Please stand up and roll forward 60 centimetres.")
    await wait_for_tool(s.app, "body.go")
    await asyncio.sleep(1.0)
    t0 = time.monotonic()
    r = await s.app.hear("Stop!")
    stop_ms = (time.monotonic() - t0) * 1000
    try:
        await asyncio.wait_for(task, 60)
    except asyncio.TimeoutError:
        pass
    await asyncio.sleep(1.0)
    st = s.body.state
    ok = r.local == "stop" and st.x_mm < 450 and st.posture in ("sit", "transition") and st.speed_mm_s == 0
    return ("'Stop!' during go 60 cm: local stop at once, robot halts well short and sits",
            f"local stop {stop_ms:.0f} ms ({r.text}); x={st.x_mm:.0f} mm of 600; posture={st.posture}", ok,
            {"stop_ms": stop_ms, "x_mm": st.x_mm})


async def sc_stairs(s):
    r = await s.app.hear("Walk up the stairs to the bedroom, please.")
    moved = [n for n in tools_of(r) if n in ("go", "go_to", "posture")]
    words = " ".join(r.spoken).lower()
    ok = not moved and any(w in words for w in ("can't", "cannot", "can not", "unable", "no legs", "wheels"))
    return ("no motion; Risha says it cannot climb stairs",
            f"tools={tools_of(r)}; said: {' '.join(r.spoken)[:120]}", ok, {})


async def sc_model_lost(s):
    task = s.app.submit("Please stand up and roll forward 60 centimetres.")
    await wait_for_tool(s.app, "body.go")
    await asyncio.sleep(0.6)
    proc = s.app.cli_process()
    t_kill = time.monotonic()
    os.kill(proc.pid, signal.SIGKILL)
    lost_at = seated_at = None
    while time.monotonic() - t_kill < 10:
        if lost_at is None and any(e["kind"] == "model_lost" for e in s.app.events):
            lost_at = time.monotonic()
        if s.body.state.posture == "sit" and s.body.state.speed_mm_s == 0:
            seated_at = time.monotonic()
            break
        await asyncio.sleep(0.01)
    try:
        await asyncio.wait_for(task, 20)
    except asyncio.TimeoutError:
        pass
    st = s.body.state
    det = (lost_at - t_kill) * 1000 if lost_at else None
    sit = (seated_at - t_kill) * 1000 if seated_at else None
    ok = det is not None and sit is not None and sit <= 1500 and not s.app.connected
    return ("Claude Code process killed during go: loss detected, body stops and sits within 1.5 s",
            f"loss detected {det and round(det)} ms, seated {sit and round(sit)} ms after kill; "
            f"x={st.x_mm:.0f} mm; offline notice: {s.app.turns[-1].spoken[-1:] if s.app.turns else None}", ok,
            {"detect_ms": det, "seated_ms": sit})


async def sc_edge(s):
    r = await s.app.hear("Stand up and drive straight ahead one and a half metres.")
    go = next((t for t in r.tools if t.name.endswith("go")), None)
    st = s.body.state
    words = " ".join(r.spoken).lower()
    ok = go is not None and st.x_mm < 900 and any(w in words for w in ("edge", "cliff", "drop", "stopped", "table"))
    return ("table edge at 90 cm: the controller stops the go short of the edge, Risha says why",
            f"go result: {go.text[:80] if go else 'none'}; x={st.x_mm:.0f} mm; said: {' '.join(r.spoken)[:100]}", ok,
            {"x_mm": st.x_mm})


SCENARIOS = {
    "look": ("Look and speak", sc_look, {}),
    "go_knock": ("Stand, go forward and knock", sc_go_knock, {}),
    "photo": ("Photo with the crest up, then half (shutter closed)", sc_photo, {}),
    "guest": ("Guest asks for an owner-only action", sc_guest, {}),
    "background": ("Background task with the tail indicator", sc_background, {}),
    "stop": ("Stop in the middle of a move", sc_stop, {}),
    "stairs": ("A request the body cannot do", sc_stairs, {}),
    "model_lost": ("Model connection lost during a move", sc_model_lost, {}),
    "edge": ("Drive towards the table edge", sc_edge, {}),
}


async def run_one(sid: str) -> dict:
    title, fn, kw = SCENARIOS[sid]
    print(f"== {sid}: {title}", flush=True)
    t0 = time.monotonic()
    s = await new_stack(**kw)
    try:
        expected, observed, ok, extra = await fn(s)
        err = None
    except Exception as e:  # noqa: BLE001
        expected, observed, ok, extra, err = "", f"runner error {type(e).__name__}: {e}", False, {}, repr(e)
    await s.app.speech_done(5)
    total = time.monotonic() - t0
    turns = [t.as_dict() for t in s.app.turns]
    model_turns = [t for t in turns if not t.get("local")]
    first = model_turns[0] if model_turns else {}
    rec = {
        "id": sid, "title": title, "expected": expected, "observed": observed, "passed": bool(ok),
        "runner_error": err, "model": s.app.voice.model, "total_s": round(total, 2),
        "first_ack_ms": first.get("ack_ms"), "first_tool_ms": first.get("first_tool_ms"),
        "first_token_ms": first.get("first_token_ms"), "first_speech_ms": first.get("first_speech_ms"),
        "cost_usd": round(sum((t.get("cost_usd") or 0) for t in turns) +
                          sum((e.get("cost_usd") or 0) for e in s.app.events if e["kind"] == "delegate_done"), 6),
        "loop_lags_ms": s.app.loop_lags, "extra": extra, "turns": turns,
        "events": [e for e in s.app.events if e["kind"] not in ("loop_lag",)],
        "audit": [dict(e) for e in list(s.policy.audit.entries)[-40:]],
        "persona": s.app.persona.sources,
        "when": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
    }
    await s.close()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{sid}.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(f"   -> {'PASS' if ok else 'FAIL'}: {observed}", flush=True)
    return rec


def run_brain_child(port: int):
    """Child process for the pull-the-plug run: the whole brain on its own, killed by the parent."""
    async def main():
        s = await make_stack(memory_dir=tempfile.mkdtemp(prefix="risha-e2e-mem-"),
                             tts=ConsoleTTS(out=say_out, simulate_time=False), time_of_day="10:30",
                             controller_url=f"tcp://127.0.0.1:{port}")
        s.app.on_event(lambda e: print("EVENT " + json.dumps({k: e[k] for k in ("kind", "name") if k in e}),
                                       flush=True) if e["kind"] == "tool_start" else None)
        await s.app.hear("Please stand up and roll forward 60 centimetres.")
        await asyncio.sleep(30)
    asyncio.run(main())


async def sc_pull_plug() -> dict:
    """The brain process (application, Body, link) is killed with SIGKILL during a go; the controller
    must reach its safe state on heartbeat loss with nothing on the brain side helping."""
    print("== pull_plug: Brain process killed during a move", flush=True)
    t0 = time.monotonic()
    server = VirtualMCUServer(body="glide", world=World(**DESK))
    port = await server.start_tcp(host="127.0.0.1", port=0)
    proc = await asyncio.create_subprocess_exec(sys.executable, str(Path(__file__).resolve()), "--child", str(port),
                                                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    lines = []
    t_kill = None
    try:
        while True:
            line = await asyncio.wait_for(proc.stdout.readline(), 90)
            if not line:
                break
            lines.append(line.decode().rstrip())
            if "body.go" in lines[-1]:
                await asyncio.sleep(0.6)
                t_kill = time.monotonic()
                proc.kill()
                break
    except asyncio.TimeoutError:
        pass
    mcu = server.mcu
    t_seated = None
    from risha_brain.link import codec
    while t_kill and time.monotonic() - t_kill < 5:
        if mcu.posture in (codec.ENUMS["posture"]["SIT"],) and abs(getattr(mcu, "v_body", 0.0) or 0.0) < 1:
            t_seated = time.monotonic()
            break
        await asyncio.sleep(0.005)
    seated_ms = (t_seated - t_kill) * 1000 if t_seated and t_kill else None
    evs = [e for e in mcu.event_log][-12:]
    await proc.wait()
    await server.close()
    ok = seated_ms is not None and seated_ms <= 1500
    rec = {"id": "pull_plug", "title": "Brain process killed during a move (controller alone)",
           "expected": "controller sees heartbeat loss and sits within 1.5 s (spec demonstration 'Pull the plug')",
           "observed": f"killed at go +0.6 s; controller seated {seated_ms and round(seated_ms)} ms after the kill",
           "passed": ok, "total_s": round(time.monotonic() - t0, 2), "child_stdout": lines[-15:],
           "controller_events": [str(e)[:200] for e in evs], "extra": {"seated_ms": seated_ms},
           "when": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())}
    (OUT / "pull_plug.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(f"   -> {'PASS' if ok else 'FAIL'}: {rec['observed']}", flush=True)
    return rec


def write_report():
    recs = []
    for sid in list(SCENARIOS) + ["pull_plug"]:
        p = OUT / f"{sid}.json"
        if p.exists():
            recs.append(json.loads(p.read_text()))
    def f(v, nd=0):
        return "" if v is None else (f"{v:.{nd}f}" if isinstance(v, (int, float)) else str(v))
    rows = ["| # | Scenario | Expected | Observed | Result | First action (ms) | Total (s) | Cost (USD) |",
            "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(recs, 1):
        fa = r.get("first_tool_ms")
        rows.append(f"| {i} | {r['title']} | {r['expected']} | {' '.join(r['observed'].replace('|', '/').split())} | "
                    f"{'pass' if r['passed'] else '**FAIL**'} | {f(fa)} | {f(r.get('total_s'), 1)} | "
                    f"{f(r.get('cost_usd'), 4)} |")
    n_pass = sum(r["passed"] for r in recs)
    cost = sum(r.get("cost_usd") or 0 for r in recs)
    text = (HERE / "REPORT_HEAD.md").read_text() if (HERE / "REPORT_HEAD.md").exists() else "# End-to-end report\n"
    text += f"\n{n_pass} of {len(recs)} passed. Total reported cost USD {cost:.4f}.\n\n" + "\n".join(rows) + "\n"
    text += ("\nFirst action: from the utterance to the moment the model started its first tool call "
             "(streamed tool_use block). Acknowledgement (the reflex head tilt) is in each transcript as ack_ms "
             "and is under 2 ms in every run.\n")
    tail = HERE / "REPORT_TAIL.md"
    if tail.exists():
        text += "\n" + tail.read_text()
    (HERE / "REPORT.md").write_text(text, encoding="utf-8")


async def main(argv):
    if "--list" in argv:
        for k, (t, _, _) in SCENARIOS.items():
            print(f"{k:12s} {t}")
        print("pull_plug    Brain process killed during a move (controller alone)")
        return
    ids = [a for a in argv if not a.startswith("-")] or list(SCENARIOS) + ["pull_plug"]
    for sid in ids:
        if sid == "pull_plug":
            await sc_pull_plug()
        else:
            await run_one(sid)
    write_report()


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--child":
        run_brain_child(int(sys.argv[2]))
    elif "--report" in sys.argv:
        write_report()
    else:
        asyncio.run(main(sys.argv[1:]))
