"""Heartbeat stress test: what delays the brain's heartbeat, and does it stop when the brain is stuck?

    python3 scripts/hb_stress.py --host PATH/risha_mcu_host --seconds 600 --load 2
    python3 scripts/hb_stress.py --host PATH/risha_mcu_host --seconds 20 --freeze-at 10 --freeze-for 3

No model is called. The whole application (RishaApp, Body, Link, reflexes, toolbox, policy) runs against the C++
host build of the controller in its own process over TCP, as in the paid end-to-end runs, while:
  * a recorded-style model stream is replayed through a real pipe (`cat` of a JSON-lines file, parsed line by
    line on the event loop as the Agent SDK does): about 1,500 text deltas per turn, a tool call, and a 400 KB
    tool result line (a photo in base64);
  * tools run for real, among them `see`, which draws and JPEG-encodes a frame on the event loop (a slow tool);
  * `--load N` busy processes add CPU load, logging goes to a file at INFO, and a task churns garbage so that
    the collector runs (generation 2 included).
Every heartbeat the brain's event loop sends is time-stamped (Link._note_heartbeat); gaps are counted within one
link (a gap across a link failure is not a heartbeat gap). With the heartbeat helper process (link.py, hb_helper.py)
the helper measures its own gaps where it sends, and the report takes them from the link's counters
(`helper_max_gap_ms`, `helper_gaps_ge_80ms`). The report also gives the link failures, the LINK_LOST events the
controller reported (the receiver's verdict), and the load average.

--freeze-at T --freeze-for F: at T seconds the event loop is blocked for F seconds (time.sleep on the loop: a
truly stuck brain). The report gives the time from the freeze to the last heartbeat sent and whether the
controller reported the link lost.
"""
from __future__ import annotations

import argparse
import asyncio
import gc
import json
import logging
import os
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
BRAIN = os.environ.get("RISHA_BRAIN_DIR") or os.path.join(HERE, "..")    # another copy of the brain, for a before/after
sys.path.insert(0, BRAIN)
sys.path.insert(0, os.path.join(BRAIN, "tests"))


def make_recording(path: str, seed: int = 1):
    """A model turn as stream lines: text deltas, a tool call, a large tool result, the assistant message."""
    rnd = random.Random(seed)
    words = "the quick small duck rolls across the desk and looks at the red mug near the laptop".split()
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps({"type": "stream_event", "event": {"type": "message_start", "message": {"usage": {
            "input_tokens": 1200, "cache_read_input_tokens": 9000, "output_tokens": 1}}}}) + "\n")
        for _ in range(1500):
            f.write(json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {
                "type": "text_delta", "text": rnd.choice(words) + " "}}}) + "\n")
        f.write(json.dumps({"type": "tool", "name": "body.see", "input": {"mode": "glance"}}) + "\n")
        blob = "".join(rnd.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/")
                       for _ in range(400_000))
        f.write(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "content": [
            {"type": "image", "source": {"type": "base64", "data": blob}}]}]}}) + "\n")
        f.write(json.dumps({"type": "tool", "name": "body.look",
                            "input": {"target": "angles", "yaw_deg": 20, "pitch_deg": 5}}) + "\n")
        f.write(json.dumps({"type": "assistant", "text": "I see a red mug next to the laptop."}) + "\n")


def replay_client_cls(recording: str, turns_done: list):
    from claude_agent_sdk import AssistantMessage, ResultMessage, StreamEvent, TextBlock, UserMessage
    from fake_client import FakeClient

    class Replay(FakeClient):
        async def receive_response(self):
            proc = await asyncio.create_subprocess_exec("cat", recording, stdout=asyncio.subprocess.PIPE,
                                                        limit=8 * 1024 * 1024)
            hook = self.options.hooks["PreToolUse"][0].hooks[0]
            try:
                while True:
                    line = await proc.stdout.readline()
                    if not line:
                        break
                    d = json.loads(line)                    # on the event loop, as the SDK parses each line
                    t = d["type"]
                    if t == "stream_event":
                        yield StreamEvent(uuid=str(uuid.uuid4()), session_id="replay", event=d["event"])
                    elif t == "tool":
                        full = "mcp__" + d["name"].replace(".", "__")
                        out = await hook({"tool_name": full, "tool_input": d["input"]}, "t", None)
                        if out["hookSpecificOutput"]["permissionDecision"] != "deny":
                            await self.app.handlers[d["name"]](d["input"])
                    elif t == "user":
                        yield UserMessage(content=[])
                    elif t == "assistant":
                        yield AssistantMessage(content=[TextBlock(d["text"])], model="replay")
            finally:
                await proc.wait()
            turns_done.append(time.monotonic())
            yield ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=1,
                                session_id="replay", total_cost_usd=0.0,
                                usage={"input_tokens": 1200, "output_tokens": 300})
    return Replay


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


async def churn(stop: asyncio.Event, keep_batches: int = 50):
    """Garbage with reference cycles, so that the collector runs, generation 2 included."""
    keep = []
    while not stop.is_set():
        batch = []
        for i in range(2000):
            a, b = {"i": i}, {"j": i}
            a["b"], b["a"] = b, a
            batch.append(a)
        keep.append(batch)
        if len(keep) > keep_batches:
            keep.pop(0)
        await asyncio.sleep(0.02)


async def lag_monitor(stop: asyncio.Event, out: list):
    """How long the event loop was held: the overshoot of a 10 ms sleep."""
    while not stop.is_set():
        t = time.monotonic()
        await asyncio.sleep(0.01)
        out.append((time.monotonic() - t - 0.01) * 1000.0)


async def main(a) -> dict:
    from risha_brain.app.stack import make_stack
    from risha_brain.link.link import Link
    from risha_brain.voice.base import ConsoleTTS

    if a.debug_slow_ms:                          # name every event-loop callback slower than this
        loop = asyncio.get_running_loop()
        loop.set_debug(True)
        loop.slow_callback_duration = a.debug_slow_ms / 1000.0
    sent: list[float] = []                       # monotonic time of every heartbeat sent
    lock = threading.Lock()
    orig = Link._note_heartbeat

    def note(self, now):
        with lock:
            sent.append((time.monotonic(), self.stats.get("link_failures", 0)))
        return orig(self, now)
    Link._note_heartbeat = note

    tmp = tempfile.mkdtemp(prefix="hb_stress_", dir=a.workdir)
    rec = os.path.join(tmp, "turn.jsonl")
    make_recording(rec)
    logging.basicConfig(filename=os.path.join(tmp, "brain.log"), level=logging.INFO,
                        format="%(asctime)s %(name)s %(message)s")
    port = free_port()
    # The spine is a microcontroller with its own processor; on this shared computer its stand-in gets the
    # real-time class (chrt) so that its own clock is not starved, or it reports link losses that no heartbeat
    # gap caused. --host-ordinary runs it as an ordinary process.
    rt = [] if a.host_ordinary or not shutil.which("chrt") else ["chrt", "-f", "20"]
    host = subprocess.Popen(rt + [a.host, "--port", str(port)], stdout=open(os.path.join(tmp, "host.log"), "w"),
                            stderr=subprocess.STDOUT)
    hogs = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(a.load)]
    time.sleep(0.5)
    turns: list[float] = []
    ref = [None]
    lost_events = []
    try:
        s = await make_stack(controller_url=f"tcp://127.0.0.1:{port}", memory_dir=os.path.join(tmp, "mem"),
                             persona_dir=os.path.join(tmp, "nopersona"), skills_dirs=[],
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False),
                             client_factory=replay_client_cls(rec, turns).factory(ref), time_of_day="10:30",
                             connect_model=False)
        ref[0] = s.app
        await s.app.start()
        evlog = open(os.path.join(tmp, "events.jsonl"), "w")
        s.app.on_event(lambda ev: evlog.write(json.dumps(ev, default=str) + "\n"))
        link = s.body.link
        from risha_brain.link.codec import ENUMS
        LINK_LOST = ENUMS["event"]["LINK_LOST"]

        def on_frame(name, f):
            if (name == "EVENT" and f.get("event") == LINK_LOST) or name == "LINK_DOWN":
                lost_events.append((time.monotonic(), name, dict(f)))
        link.subscribe(on_frame)
        stop = asyncio.Event()
        ch = asyncio.create_task(churn(stop, a.churn_keep)) if a.churn_keep else None
        lags: list[float] = []
        gc_ms: list[tuple[int, float]] = []
        gc_t0 = [0.0]

        def gc_cb(phase, info):                  # how long each garbage collection holds the interpreter
            if phase == "start":
                gc_t0[0] = time.perf_counter()
                gc_t0.append(time.thread_time())
            else:
                gc_ms.append((info["generation"], (time.perf_counter() - gc_t0[0]) * 1000.0,
                              (time.thread_time() - gc_t0.pop()) * 1000.0))
        gc.callbacks.append(gc_cb)
        lm = asyncio.create_task(lag_monitor(stop, lags))
        if a.stack_dump_ms:                      # name what holds the loop: a thread samples the loop thread's stack
            import collections
            import traceback
            beat = [time.monotonic()]
            samples = collections.Counter()

            async def beater():
                while not stop.is_set():
                    beat[0] = time.monotonic()
                    await asyncio.sleep(0.005)
            asyncio.create_task(beater())
            main_id = threading.get_ident()

            def sampler():
                while not stop.is_set():
                    time.sleep(0.02)
                    if time.monotonic() - beat[0] > a.stack_dump_ms / 1000.0:
                        fr = sys._current_frames().get(main_id)
                        if fr is not None:
                            st = traceback.extract_stack(fr)[-6:]
                            samples["  <  ".join(f"{os.path.basename(x.filename)}:{x.lineno} {x.name}"
                                                 for x in reversed(st))] += 1
            threading.Thread(target=sampler, daemon=True).start()
        t0 = time.monotonic()
        freeze_t = None
        helper_last = helper_wd = None
        loads = []
        up_samples = []

        async def talker():
            while not stop.is_set():
                try:
                    await s.app.hear("Have a look at the desk and tell me what you see.", source="text")
                except Exception:  # noqa: BLE001
                    logging.exception("turn failed")
                await asyncio.sleep(0.2)
        tk = asyncio.create_task(talker())
        while time.monotonic() - t0 < a.seconds:
            await asyncio.sleep(1.0)
            loads.append(os.getloadavg()[0])
            up_samples.append(bool(link.is_up))
            if a.freeze_at is not None and freeze_t is None and time.monotonic() - t0 >= a.freeze_at:
                freeze_t = time.monotonic()
                time.sleep(a.freeze_for)         # the event loop is stuck: nothing else on it runs
                shm = getattr(link, "_shm", None)
                if shm is not None:              # the helper's last heartbeat, read before the loop runs again
                    import struct
                    from risha_brain.link import hb_helper as H
                    helper_last = struct.unpack_from("<d", shm, H.OFF_LAST)[0]
                    helper_wd = struct.unpack_from("<I", shm, H.OFF_WD)[0]
        stop.set()
        tk.cancel()
        if ch:
            ch.cancel()
        lm.cancel()
        if hasattr(link, "_helper_sync"):
            link._helper_sync()
        stats = dict(link.stats)
        if a.stack_dump_ms:
            with open(os.path.join(tmp, "held_stacks.txt"), "w") as f:
                for k, v in samples.most_common(40):
                    f.write(f"{v:5d}  {k}\n")
        rt = link._reconnect_task
        link_state = {"is_up": link.is_up, "open": link._open, "cmd_lock_held": link._cmd_lock.locked(),
                      "reconnect_task": None if rt is None else ("done" if rt.done() else repr(rt.get_stack(limit=3)))[:600],
                      "slots": {k: (v.seq if v else None) for k, v in link._slots.items()}}
        await s.close()
    finally:
        for h in hogs:
            h.kill()
        host.kill()
        host.wait()
        for h in hogs:
            h.wait()
    with lock:
        ts = [t for t, _ in sent]
        series = [n for _, n in sent]
    gaps = [(ts[i] - ts[i - 1]) * 1000.0 if series[i] == series[i - 1] else 0.0 for i in range(1, len(ts))]
    # a gap that spans a planned link failure (freeze) is not a jitter gap
    out = {"seconds": a.seconds, "host_realtime": not a.host_ordinary and bool(shutil.which("chrt")), "load_procs": a.load, "loadavg_mean": round(sum(loads) / max(1, len(loads)), 2),
           "loadavg_max": round(max(loads or [0]), 2), "turns": len(turns), "heartbeats": len(ts),
           "hb_max_gap_ms": round(max(gaps or [0]), 1), "gaps_ge_80ms": sum(g >= 80 for g in gaps),
           "gaps_ge_50ms": sum(g >= 50 for g in gaps), "link_failures": stats.get("link_failures"),
           "hb_late_link_stat": stats.get("hb_late"),
           "heartbeat_helper_used": "hb_helper" in stats,
           "helper_max_gap_ms": stats.get("hb_max_gap_ms") if "hb_helper" in stats else None,
           "helper_gaps_ge_80ms": stats.get("hb_late") if "hb_helper" in stats else None,
           "helper_watchdog_stops": stats.get("hb_stopped_by_watchdog"),
           "helper_sched": stats.get("hb_helper_sched"), "helper_lock": stats.get("hb_helper_lock"),
           "helper_lock_wait_max_ms": stats.get("hb_helper_lock_wait_ms"),
           "helper_memory_locked": stats.get("hb_helper_memory_locked"),
           "helper_last_gaps_over_65ms": stats.get("hb_helper_gaps_over_65ms"),
           "controller_link_lost_detail": [{"t": round(t, 3), "frame": n, **{k: v for k, v in f.items()
                                            if k in ("reason", "t_ms", "a", "b", "event")}}
                                           for t, n, f in lost_events][:10],
           "controller_link_lost": sum(1 for _, n, _ in lost_events if n == "EVENT"),
           "link_up_fraction": round(sum(up_samples) / max(1, len(up_samples)), 3), "link_stats": {
               k: stats.get(k) for k in ("reconnects", "retries", "rx_frames", "tx_frames")}, "gc_counts": gc.get_count(), "link_state_at_end": link_state, "tmp": tmp}
    if freeze_t is not None:
        before = [t for t in ts if t <= freeze_t]
        during = [t for t in ts if freeze_t < t <= freeze_t + a.freeze_for]
        out["freeze"] = {"for_s": a.freeze_for,
                         "last_hb_after_freeze_ms": round(((during[-1] if during else before[-1]) - freeze_t) * 1000, 1),
                         "heartbeats_during_freeze": len(during),
                         "helper_last_hb_after_freeze_ms": None if helper_last is None else
                         round((helper_last - freeze_t) * 1000, 1),
                         "helper_watchdog_stops_at_unfreeze": helper_wd,
                         "link_lost_reported": [(round((t - freeze_t) * 1000), n) for t, n, _ in lost_events
                                                if t >= freeze_t][:3]}
        out["hb_max_gap_ms_outside_freeze"] = round(max(
            [g for i, g in enumerate(gaps, 1) if not (freeze_t - 1 <= ts[i] <= freeze_t + a.freeze_for + 3)] or [0]), 1)
    g2 = sorted(ms for g, ms, _ in gc_ms if g == 2)
    out["gc"] = {"collections": len(gc_ms), "gen2": len(g2), "gen2_max_ms": round(g2[-1], 1) if g2 else None,
                 "max_ms": round(max((ms for _, ms, _ in gc_ms), default=0), 1),
                 "gen2_max_cpu_ms": round(max((c for g, _, c in gc_ms if g == 2), default=0), 1),
                 "objects_tracked_end": len(gc.get_objects()), "frozen": gc.get_freeze_count()}
    out["cpu_s"] = round(time.process_time(), 1)
    lags.sort()
    out["loop_held_ms"] = {"max": round(lags[-1], 1) if lags else None,
                           "p99": round(lags[int(len(lags) * 0.99)], 1) if lags else None,
                           "over_100": sum(x > 100 for x in lags), "over_250": sum(x > 250 for x in lags),
                           "over_500": sum(x > 500 for x in lags)}
    worst = sorted(gaps, reverse=True)[:5]
    out["worst_gaps_ms"] = [round(g, 1) for g in worst]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", required=True, help="the C++ host build risha_mcu_host")
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--load", type=int, default=2, help="busy processes for CPU load")
    ap.add_argument("--freeze-at", type=float)
    ap.add_argument("--freeze-for", type=float, default=3.0)
    ap.add_argument("--out")
    ap.add_argument("--host-ordinary", action="store_true", help="run the controller stand-in without chrt")
    ap.add_argument("--stack-dump-ms", type=float,
                    help="sample the loop thread's stack while the loop has been held longer than this")
    ap.add_argument("--churn-keep", type=int, default=50,
                    help="garbage churn: batches of 2,000 linked pairs kept alive (0: no churn)")
    ap.add_argument("--debug-slow-ms", type=float, help="asyncio debug: log callbacks slower than this")
    ap.add_argument("--workdir", help="where the logs go (default: the system temporary folder)")
    a = ap.parse_args()
    r = asyncio.run(main(a))
    print(json.dumps(r, indent=1))
    if a.out:
        with open(a.out, "w") as f:
            json.dump(r, f, indent=1)
