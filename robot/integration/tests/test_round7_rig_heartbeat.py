"""Round 7 (decision 20): the comparison's test client keeps its heartbeat while its own event loop stalls.

No controller is started: a plain TCP listener in a thread stands in for it and records when each frame arrives.
The protocol's heartbeat period and the brain's 80 ms gap rule (protocol B2) are read, never changed.
"""
from __future__ import annotations

import asyncio
import os
import socket
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from harness.rig import RawClient  # noqa: E402

from risha_brain.link import codec  # noqa: E402
from risha_brain.link.codec import CONSTANTS  # noqa: E402

GAP_RULE_MS = 80.0          # the brain's own heartbeat rule (protocol B2), as run_diff.py uses it
STALL_S = 0.40              # the event loop is blocked this long, five times the rule


class Listener:
    """Accepts one connection; decodes every brain-to-spine frame with its arrival time."""

    def __init__(self):
        self.srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(1)
        self.port = self.srv.getsockname()[1]
        self.frames: list[tuple[float, str, dict]] = []
        self.errors = 0
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def _run(self):
        conn, _ = self.srv.accept()
        reader = codec.FrameReader(codec.BRAIN_TO_SPINE)
        with conn:
            while True:
                try:
                    data = conn.recv(4096)
                except OSError:
                    break
                if not data:
                    break
                t = time.monotonic()
                for item in reader.feed(data):
                    if isinstance(item, codec.ProtocolError):
                        self.errors += 1
                    else:
                        self.frames.append((t, item[0], item[1]))

    def close(self):
        self.srv.close()
        self._t.join(timeout=2.0)

    def heartbeat_gaps_ms(self, t_from: float, t_to: float) -> list[float]:
        ts = [t for t, name, _ in self.frames if name == "HEARTBEAT" and t_from <= t <= t_to]
        return [(b - a) * 1000.0 for a, b in zip(ts, ts[1:])]


async def _with_client(body):
    lst = Listener()
    cli = await RawClient(lst.port).open()
    try:
        return await body(cli, lst)
    finally:
        cli.stop_heartbeat()
        await cli.close()
        lst.close()


def test_heartbeat_keeps_its_period_while_the_event_loop_is_blocked():
    """Before round 7 the heartbeat was a task of the client's event loop: a 400 ms stall gave a 400 ms gap."""
    async def body(cli, lst):
        cli.start_heartbeat()
        await asyncio.sleep(0.3)
        t0 = time.monotonic()
        time.sleep(STALL_S)                 # the loop is stalled: no task of the loop runs
        t1 = time.monotonic()
        await asyncio.sleep(0.3)
        return t0, t1, cli, lst

    t0, t1, cli, lst = asyncio.run(_with_client(body))
    period_ms = CONSTANTS["heartbeat_period_ms"]
    during = lst.heartbeat_gaps_ms(t0, t1)       # frames that arrived while the loop was blocked
    assert during, "no heartbeat reached the listener during the stall"
    assert len(during) >= int(STALL_S * 1000 / period_ms) - 2
    assert max(during) < GAP_RULE_MS, during
    assert max(lst.heartbeat_gaps_ms(t0 - 0.3, t1 + 0.3)) < GAP_RULE_MS
    assert cli.hb_gap_max_ms < GAP_RULE_MS
    assert lst.errors == 0


def test_heartbeat_and_commands_never_interleave_bytes_and_sequences_stay_in_order():
    """The heartbeat thread and the loop write to one socket: every frame must decode whole, and the stream
    sequence numbers of the heartbeats must count up by one."""
    async def body(cli, lst):
        cli.start_heartbeat()
        t_end = time.monotonic() + 0.6
        n = 0
        while time.monotonic() < t_end:
            cli.write(codec.encode("GET_STATUS", {"seq": cli.next_seq()}))
            n += 1
            await asyncio.sleep(0)
        await asyncio.sleep(0.1)
        return n, lst

    n, lst = asyncio.run(_with_client(body))
    assert n > 100
    assert lst.errors == 0
    assert len(lst.frames) >= n
    hb = [f["seq"] for _, name, f in lst.frames if name == "HEARTBEAT"]
    assert all((b - a) & 0xFF == 1 for a, b in zip(hb, hb[1:])), "heartbeat sequence numbers out of order"


def test_stop_heartbeat_means_no_further_heartbeat():
    async def body(cli, lst):
        cli.start_heartbeat()
        await asyncio.sleep(0.2)
        cli.stop_heartbeat()
        t_stop = time.monotonic()
        await asyncio.sleep(0.3)
        return t_stop, lst

    t_stop, lst = asyncio.run(_with_client(body))
    late = [t for t, name, _ in lst.frames if name == "HEARTBEAT" and t > t_stop + 0.005]
    assert late == []
