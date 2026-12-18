"""The Link against the virtual controller: over TCP in real time, over a pseudo-terminal (the
serial path), and in process in simulated time."""
import asyncio
import os
import sys

import pytest

from risha_brain.link import Ack, CommandAbandoned, Link, LinkDown, VersionMismatch, codec
from risha_brain.virtual_mcu import VirtualMCUServer

pytestmark = pytest.mark.asyncio


async def _tcp(**kw):
    server = VirtualMCUServer(**kw)
    port = await server.start_tcp()
    return server, Link(f"tcp://127.0.0.1:{port}")


async def _wait(cond, timeout=3.0):
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while not cond():
        assert loop.time() < end, "timed out"
        await asyncio.sleep(0.005)


async def test_tcp_hello_limits_telemetry_and_heartbeat():
    server, link = await _tcp()
    seen = {}
    link.subscribe(lambda n, f: seen.setdefault(n, []).append(f))
    try:
        hello = await link.connect()
        assert hello["result"] == 0 and hello["body_type"] == 1 and link.is_up
        assert link.limits_ok is True and len(link.limits["joints"]) == 8
        from risha_brain.paths import load_limits                 # revision C figures are read, not quoted
        lim = load_limits()
        assert link.limits["motion"]["wheel_speed_fwd_mm_s"] == lim["motion"]["wheel_speed_fwd_mm_s"]
        assert link.limits["joints"][2]["max_cdeg"] == lim["joints"][2]["max_cdeg"]
        assert link.limits_ext_ok is True                         # Q22: the second checksum agrees too
        ack = await link.command("LEASE", mask=0x1C, lease_ms=2000)
        assert ack == Ack("LEASE", "OK", 0, ack.seq) and ack.ok
        await asyncio.sleep(0.5)                               # five heartbeat-loss periods
        assert link.is_up and server.mcu.link_up and link.stats["link_failures"] == 0
        assert len(seen["STATE"]) >= 30 and len(seen["SENSORS"]) >= 3 and "LINK_UP" in seen and "LOG" in seen
        assert link.stats["gaps"] == {"STATE": 0, "SENSORS": 0, "EVENT": 0, "LOG": 0}
        st = await link.status()
        assert st["state"] == 2 and st["lease_ms_left"][2] > 1000
    finally:
        await link.close()
        await asyncio.sleep(0.02)
        assert not server.mcu.link_up                          # closing the connection is a link loss
        await server.close()


async def test_heartbeat_gaps_are_measured_against_the_80_ms_rule():
    """Spec safety_limits.brain_heartbeat.jitter_rule: gaps under heartbeat_gap_max_ms = 80 ms. The
    link measures every gap; a late one is counted (hb_late) and logged, not hidden."""
    assert codec.CONSTANTS["heartbeat_gap_max_ms"] == 80
    server, link = await _tcp()
    try:
        await link.connect()
        await asyncio.sleep(0.6)
        assert link.stats["hb_late"] == 0 and 0 < link.stats["hb_max_gap_ms"] < 80
        t = link._last_hb
        link._note_heartbeat(t + 0.079)                        # 79 ms: within the rule
        assert link.stats["hb_late"] == 0
        link._note_heartbeat(t + 0.079 + 0.080)                # 80 ms: not under 80, counted
        assert link.stats["hb_late"] == 1 and link.stats["hb_max_gap_ms"] == pytest.approx(80, abs=0.01)
    finally:
        await link.close()
        await server.close()


async def test_out_of_range_fields_are_refused_before_sending():
    server, link = await _tcp()
    try:
        await link.connect()
        sent = link.stats["tx_frames"]
        with pytest.raises(ValueError):
            await link.command("LEASE", mask=0x80, lease_ms=2001)
        with pytest.raises(ValueError):
            await link.stream("RENEW", mask=1, ttl_ms=251)
        assert link.stats["tx_frames"] - sent <= 1             # at most a heartbeat in between
    finally:
        await link.close()
        await server.close()


async def test_retry_after_a_lost_response_does_not_execute_twice():
    server, link = await _tcp()
    try:
        await link.connect()
        server.mcu.inject.drop_responses = 1
        ack = await link.command("LEASE", mask=1, lease_ms=1000)
        assert ack.ok and link.stats["retries"] == 1
        until = server.mcu.lease_until[0]
        server.mcu.inject.drop_commands = 2                    # lost on the way in, twice: third attempt lands
        ack = await link.command("LEASE", mask=2, lease_ms=1000)
        assert ack.ok and link.stats["retries"] == 3 and server.mcu.lease_until[0] == until
        assert link.is_up
    finally:
        await link.close()
        await server.close()


async def test_three_failed_attempts_stop_the_heartbeat_then_reconnect():
    server, link = await _tcp()
    events = []
    link.subscribe(lambda n, f: events.append(n) if n.startswith("LINK") else None)
    try:
        await link.connect()
        server.mcu.inject.mute = True
        with pytest.raises(LinkDown):
            await link.command("LEASE", mask=1, lease_ms=1000)
        assert not link.is_up and link.stats["link_failures"] == 1
        await _wait(lambda: not server.mcu.link_up)            # no heartbeats: the spine drops the link
        server.mcu.inject.mute = False
        await _wait(lambda: link.stats["reconnects"] == 1)
        assert events == ["LINK_UP", "LINK_DOWN", "LINK_UP"] and link.is_up
        assert (await link.command("LEASE", mask=1, lease_ms=1000)).ok
    finally:
        await link.close()
        await server.close()


async def test_silence_is_noticed_without_any_command():
    server, link = await _tcp()
    try:
        await link.connect()
        server.mcu.inject.mute = True
        await _wait(lambda: not link.is_up, timeout=1.0)
        server.mcu.inject.mute = False
        await _wait(lambda: link.is_up)
    finally:
        await link.close()
        await server.close()


async def test_server_restart_is_survived():
    server = VirtualMCUServer()
    port = await server.start_tcp()
    link = Link(f"tcp://127.0.0.1:{port}")
    try:
        await link.connect()
        await server.close()
        await _wait(lambda: not link.is_up)
        with pytest.raises(LinkDown):
            await link.command("LEASE", mask=1, lease_ms=100)
        server = VirtualMCUServer()
        await server.start_tcp(port=port)
        await _wait(lambda: link.is_up, timeout=5.0)
        assert (await link.command("LEASE", mask=1, lease_ms=100)).ok
    finally:
        await link.close()
        await server.close()


async def test_stop_gives_up_the_waiting_command():
    server, link = await _tcp()
    try:
        await link.connect()
        server.mcu.inject.drop_commands = 1                    # the LEASE is lost; its retry is due in 50 ms
        waiting = asyncio.ensure_future(link.command("LEASE", mask=1, lease_ms=1000))
        await asyncio.sleep(0.01)
        ack = await link.stop()
        assert ack.ok and ack.command == "STOP"
        with pytest.raises(CommandAbandoned):
            await waiting
        await asyncio.sleep(0.12)
        assert server.mcu.lease_until[0] == 0                  # it was never retried afterwards
    finally:
        await link.close()
        await server.close()


async def test_stream_commands_and_three_misses():
    server, link = await _tcp()
    try:
        await link.connect()
        assert (await link.stream("RENEW", mask=1, ttl_ms=250)).ok
        with pytest.raises(ValueError):
            await link.request("RENEW", mask=1, ttl_ms=250)
        server.mcu.inject.drop_responses = 2
        assert await link.stream("RENEW", mask=1, ttl_ms=250) is None
        assert await link.stream("RENEW", mask=1, ttl_ms=250) is None
        assert link.is_up
        assert (await link.stream("RENEW", mask=1, ttl_ms=250)).ok   # an answer resets the count
        server.mcu.inject.drop_responses = 3
        for _ in range(3):
            await link.stream("RENEW", mask=1, ttl_ms=250)
        assert not link.is_up
    finally:
        await link.close()
        await server.close()


async def test_boot_and_version_mismatch(monkeypatch):
    server, link = await _tcp(boot_ms=300)
    try:
        hello = await link.connect()                           # ACK ERR_STATE while booting, then HELLO_ACK
        assert hello["result"] == 0 and hello["uptime_ms"] >= 300 and link.stats["retries"] == 0
    finally:
        await link.close()
        await server.close()
    server, link = await _tcp()
    server.mcu.proto_major = codec.PROTO_MAJOR + 1             # a spine from another major version
    try:
        with pytest.raises(VersionMismatch):
            await link.connect()
        assert not link.is_up
    finally:
        await link.close()
        await server.close()


async def test_second_client_is_closed_at_once():
    server, link = await _tcp()
    try:
        await link.connect()
        r, w = await asyncio.open_connection("127.0.0.1", server.port)
        assert await asyncio.wait_for(r.read(10), 1.0) == b""
        w.close()
        assert link.is_up and (await link.command("LEASE", mask=1, lease_ms=100)).ok
    finally:
        await link.close()
        await server.close()


async def test_event_gap_fetches_status_and_unknown_frames_are_dropped():
    server, link = await _tcp()
    got = []
    link.subscribe(lambda n, f: got.append(n) if n in ("EVENT", "STATUS") else None)
    try:
        await link.connect()
        server.mcu.counters["EVENT"] += 1                      # as if one EVENT frame had been dropped
        server.mcu.out += codec.encode_raw(0xEE, 1, b"\x01\x02")      # an id from a newer minor version
        server.mcu.out += codec.encode("STATE", dict(server.mcu.state_fields(), seq=0, state=99), strict=False)
        await link.command("LEASE", mask=4, lease_ms=500)
        await link.command("JOINT_MOVE", mask=4, flags=0, duration_ms=0, ttl_ms=100, target_cdeg=[0, 0, 500, 0, 0, 0])
        await _wait(lambda: "STATUS" in got)
        assert link.stats["gaps"]["EVENT"] == 1 and link.stats["rx_errors"] >= 1 and link.is_up
    finally:
        await link.close()
        await server.close()


async def test_serial_device_path_through_a_pseudo_terminal():
    """The serial transport, opened raw on a pty whose other end feeds a virtual controller."""
    master, slave = os.openpty()
    path = os.ttyname(slave)
    loop = asyncio.get_running_loop()
    server = VirtualMCUServer()
    mcu = server.mcu

    def from_brain():
        try:
            mcu.feed(os.read(master, 4096))
        except OSError:
            pass

    async def pump():
        while True:
            await asyncio.sleep(0.005)
            for _ in range(1):
                mcu.tick()
            data = mcu.take_output()
            if data:
                os.write(master, data)

    import termios
    import tty
    tty.setraw(master)
    loop.add_reader(master, from_brain)
    task = loop.create_task(pump())
    link = Link(path)
    try:
        hello = await link.connect()
        assert hello["result"] == 0 and link.limits_ok
        # bytes that a cooked terminal would mangle: 0x0A, 0x0D, 0x11, 0x13, 0x7F in the payload
        ack = await link.command("LIGHTS", pattern=10, colour=0, brightness_pct=13, param=0x11, duration_ms=0x7F13)
        assert ack.ok and mcu.lights["param"] == 0x11 and mcu.lights["brightness_pct"] == 13
        st = await link.status()
        assert st["state"] == 2
    finally:
        await link.close()
        task.cancel()
        loop.remove_reader(master)
        os.close(master)
        os.close(slave)


async def test_command_line_server_in_another_process():
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-m", "risha_brain.virtual_mcu", "--port", "0", "--body", "unknown",
        cwd=os.path.join(os.path.dirname(__file__), ".."), stdout=asyncio.subprocess.PIPE)
    try:
        line = (await asyncio.wait_for(proc.stdout.readline(), 10)).decode()
        url = line.split("listening on ")[1].strip()
        link = Link(url)
        hello = await link.connect()
        assert hello["body_type"] == 255 and hello["identity_status"] == 3 and hello["build_flags"] & 4
        assert (await link.status())["inhibit"] & 2            # BODY_UNKNOWN
        await link.close()
    finally:
        proc.terminate()
        await proc.wait()
