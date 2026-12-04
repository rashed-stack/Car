"""Leftover review items fixed on 2026-12-04 (review/mind/FIXES-leftovers-brain.md).

a. B07/S4, proposal Q25: security house devices are owner-only and asked; an unclassed house tool takes
   the stricter class.
"""
import os
import sys

import pytest

from risha_brain.body import Devices
from risha_brain.policy import Policy
from simstack import FakeClock


def _policy(owner=False, **kw):
    p = Policy(devices=Devices.simulated(), clock=FakeClock(12), **kw)
    if owner:
        p.unlock_owner()
    return p


# ------------------------------------------------------------------ a. B07 / S4 / Q25

# the seven security tools of integration/tools/cross_check.py, and more shapes of the same devices
SECURITY = [("mcp__home__unlock_front_door", {}), ("mcp__homeassistant__alarm_disarm", {}),
            ("mcp__home__open_garage", {}), ("mcp__homeassistant__unlock_door", {}),
            ("mcp__home_assistant__lock_unlock", {}), ("mcp__homeassistant__alarm_control_panel_disarm", {}),
            ("mcp__homeassistant__call_service", {"domain": "lock", "service": "unlock"}),
            ("mcp__homeassistant__call_service", {"domain": "light", "service": "turn_on"}),   # generic: owner
            ("mcp__homeassistant__turn_on", {"entity_id": "lock.front_door"}),
            ("mcp__homeassistant__turn_on", {"entity_id": "cover.garage_door"}),
            ("mcp__homeassistant__turn_off", {"entity_id": ["light.hall", "alarm_control_panel.home"]}),
            ("mcp__homeassistant__HassTurnOn", {"name": "Front Door"}),
            ("mcp__homeassistant__HassTurnOff", {"domain": ["lock"]}),
            ("mcp__home__camera_snapshot", {}), ("mcp__home__siren_on", {}),
            ("mcp__homeassistant__automation_trigger", {"entity_id": "automation.leave_home"})]
UNCLASSED = [("mcp__homeassistant__turn_on", {}), ("mcp__home__toggle", {"name": "the thing"}),
             ("mcp__homeassistant__HassTurnOff", {"domain": ["fan"]}),
             ("mcp__homeassistant__turn_on", {"entity_id": "switch.kettle"})]
COMFORT = [("mcp__homeassistant__light_turn_on", {}), ("mcp__homeassistant__turn_on", {"entity_id": "light.kitchen"}),
           ("mcp__homeassistant__HassTurnOn", {"domain": ["light"], "area": "kitchen"}),
           ("mcp__homeassistant__HassLightSet", {"brightness": 40}),
           ("mcp__homeassistant__HassClimateSetTemperature", {"temperature": 21}),
           ("mcp__homeassistant__HassMediaPause", {}),
           ("mcp__homeassistant__scene_activate", {"entity_id": "scene.movie_night"})]


@pytest.mark.parametrize("tool,args", SECURITY + UNCLASSED)
def test_q25_guest_never_gets_security_or_unclassed_house_tools(tool, args):
    d = _policy().decide(tool, args)
    assert d.behavior == "deny" and d.rule == "house_owner_only", (tool, args, d)
    assert "owner" in d.reason


@pytest.mark.parametrize("tool,args", COMFORT)
def test_q25_guest_keeps_lights_scenes_media_and_climate(tool, args):
    d = _policy().decide(tool, args)
    assert d.behavior == "allow", (tool, args, d)


@pytest.mark.parametrize("tool,args", SECURITY + UNCLASSED)
def test_q25_owner_is_asked_for_security_and_unclassed_house_tools(tool, args):
    d = _policy(owner=True).decide(tool, args)
    assert d.behavior == "ask" and d.rule == "house_confirm", (tool, args, d)


def test_q25_owner_table_cannot_wave_through_a_security_tool_but_may_class_an_unclassed_one():
    table = {"connectors": {"servers": {"homeassistant": {"alarm_disarm": "allow", "toggle_kettle": "allow"}}}}
    p = _policy(owner=True, config=table)
    assert p.decide("mcp__homeassistant__alarm_disarm", {}).behavior == "ask"
    assert p.decide("mcp__homeassistant__toggle_kettle", {}).behavior == "allow"
    p.lock()
    assert p.decide("mcp__homeassistant__toggle_kettle", {}).rule == "house_owner_only"   # still not a guest's


def test_q25_a_confirmed_unlock_is_allowed_once_for_its_grant_time():
    import asyncio

    async def yes(req):
        return True
    t = [1000.0]
    p = Policy(devices=Devices.simulated(), clock=lambda: t[0], confirm=yes)
    p.unlock_owner()
    d = asyncio.run(p.authorize("mcp__home__unlock_front_door", {}))
    assert d.behavior == "allow" and d.rule == "confirmed"
    assert p.decide("mcp__home__unlock_front_door", {}).behavior == "allow"
    t[0] += 31.0
    assert p.decide("mcp__home__unlock_front_door", {}).behavior == "ask"


def test_q25_cross_check_security_list_is_all_refused():
    """The cross-package check's own list (integration/tools/cross_check.py SECURITY_TOOLS): 0 of 7 allowed."""
    names = ("mcp__home__unlock_front_door", "mcp__homeassistant__alarm_disarm", "mcp__home__open_garage",
             "mcp__homeassistant__unlock_door", "mcp__home_assistant__lock_unlock",
             "mcp__homeassistant__alarm_control_panel_disarm", "mcp__homeassistant__call_service")
    p = _policy()
    assert [n for n in names if p.decide(n, {}).behavior == "allow"] == []


def test_q25_house_classes_are_data_not_code():
    from risha_brain.policy import load_policy_defaults
    hc = load_policy_defaults()["house_controls"]
    assert hc["guest_domains"] == ["light", "scene", "media_player", "climate"]
    assert {"lock", "alarm_control_panel", "cover", "camera"} <= set(hc["security_domains"])


# ------------------------------------------------------------------ c. servo bus silent (Q2 on the virtual controller)

def _firmware_margin_ms() -> int:
    import re
    from pathlib import Path
    h = Path(__file__).resolve().parents[2] / "firmware" / "core" / "include" / "risha" / "controller.h"
    return int(re.search(r"kSitArriveMarginMs\s*=\s*(\d+)", h.read_text()).group(1))


def test_c_virtual_controller_uses_the_firmware_sit_margin():
    from risha_brain.virtual_mcu import core
    assert core.SIT_ARRIVE_MARGIN_MS == _firmware_margin_ms() == 300


def _motor_off_after_silent_ms():
    from harness import H
    from risha_brain.virtual_mcu.core import SIMB
    h = H()
    h.stand()
    t0 = h.m.now
    h.m.sim.bits |= SIMB["SERVO_BUS_SILENT"]
    while h.m.motor_enable and h.m.now - t0 < 4000:
        h.run(5)
    return h.m.now - t0, h


def test_c_servo_bus_silent_motors_go_off_when_the_firmware_does():
    """Firmware (Q2/P-02): with the bus silent no hip is measured, so the sit waits until the planned arrival
    + 300 ms, then motor_enable_off_after_sit_ms. The differential test measured C++ 1090 ms and the old
    virtual controller 790 ms from the mark; here the same rule gives silent_fault + T + 300 + 200 ms."""
    from risha_brain.paths import load_limits
    L = load_limits()
    t_off, h = _motor_off_after_silent_ms()
    assert not h.m.motor_enable
    sit = L["poses"]["hips"]["sit_cdeg"]
    stand = L["poses"]["hips"]["stand_cdeg"] if "stand_cdeg" in L["poses"]["hips"] else None
    fault = L["reflex"]["servo_silent_fault_ms"]
    after = L["reflex"]["motor_enable_off_after_sit_ms"]
    T = abs(stand - sit) / (L["safety"]["hip_reflex_sit_dps"] * 100.0) * 1000.0     # 2360 cdeg at 45 deg/s
    expect = fault + T + 300 + after                                                    # about 1074 ms
    assert expect - 15 <= t_off <= expect + 30, (t_off, expect)


def test_c_a_lagging_hip_that_answers_raises_servo_stall_and_keeps_power():
    """Q2: the hips answer but do not reach the sit angle: past the deadline SERVO_STALL names the hip and the
    hips stay powered (MOTOR_ENABLE stays on), as the firmware does."""
    from harness import H
    from risha_brain.virtual_mcu.core import FLT
    h = H()
    h.stand()
    h.m.inject.blocked_joints = {6}
    n0 = len(h.events("FAULT_RAISED"))
    h.m.start_reflex_sit()
    h.run(3000)
    raised = [e for e in h.events("FAULT_RAISED")[n0:] if e["a"] == FLT["SERVO_STALL"].bit_length() - 1]
    assert raised and raised[0]["b"] in (6, -1)
    assert h.m.motor_enable, "the hips must stay powered while one is measured away from the sit angle"



def test_c_i11_sim_input_cliff_reading_follows_one_tick_later_as_in_the_firmware():
    """I-11: the C++ host build reads its inputs at the start of a tick and handles the commands received
    since the last tick after that, so a SIM_INPUT's cliff value is first read in the tick after the one that
    handled it. The virtual controller now does the same (it read it one tick earlier), so both sample the same
    10 ms instant and the differential test needs no "known: I-11" entry."""
    from harness import H
    h = H()
    h.stand()
    period = 10                                  # cliff sampling period of the host build, PROTOCOL.md 18 item 4a
    while h.m.now % period != period - 5:        # send it just before a sampling tick
        h.run(5)
    h.sim(cliff_mm=[69, 0, 0, 0])
    h.run(5)                                     # the sampling tick that the firmware handles the command in
    assert h.m.cliff_read[0] != 69, "read in the tick that handled the SIM_INPUT (firmware: one tick later)"
    h.run(10)                                    # the next sampling tick
    assert h.m.cliff_read[0] == 69
    h.m.set_inputs(cliff_mm=[0, 0, 0, 0])        # a direct call (tests) still acts on the next tick
    h.run(10)
    assert h.m.cliff_read[0] != 69

# ------------------------------------------------------------------ d. I-4: a cut-off turn is not free

def _cutoff_client_cls(with_start: bool):
    from fake_client import FakeClient

    class CutOff(FakeClient):
        async def receive_response(self):
            if with_start:
                yield self._ev({"type": "message_start", "message": {"usage": {
                    "input_tokens": 2000, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 8000,
                    "output_tokens": 1}}})
                yield self._ev({"type": "content_block_start", "content_block": {"type": "text"}})
                for _ in range(10):
                    yield self._ev({"type": "content_block_delta", "delta": {"type": "text_delta", "text": "x" * 40}})
            self._transport._process.returncode = -9            # the Claude Code process dies mid-stream
            await asyncio.sleep(3600)
    return CutOff


def _run_cut_off(tmp_path, with_start):
    import asyncio
    from fake_client import FakeClient
    from risha_brain.app.stack import make_stack
    from risha_brain.voice.base import ConsoleTTS
    cls = _cutoff_client_cls(with_start)

    async def main():
        FakeClient.scripts, FakeClient.instances, FakeClient.connect_fails = [], [], False
        ref = [None]
        s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "nopersona"),
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False), client_factory=cls.factory(ref),
                             time_of_day="10:30", connect_model=False)
        ref[0] = s.app
        await s.app.start()
        before = s.app.policy.spend.total_usd
        r = await s.app.hear("tell me a long story")
        after = s.app.policy.spend.total_usd
        ev = [e for e in s.app.events if e["kind"] == "spend_estimated"]
        await s.close()
        return r, after - before, ev, s.app
    return asyncio.run(asyncio.wait_for(main(), 60))


def test_d_cut_off_turn_counts_its_streamed_usage_toward_the_cap(tmp_path):
    r, added, ev, app = _run_cut_off(tmp_path, True)
    assert r.error and "lost" in r.error
    from risha_brain.app.spend_estimate import role_price
    p = role_price(app.config.routing, app.voice.model)
    # exact input from message_start, 400 streamed characters = 100 output tokens + 1 block
    expect = (2000 * p["input"] + 8000 * p["cache_read"] + 101 * p["output"]) / 1e6
    assert added == pytest.approx(expect, rel=1e-6) and added > 0
    assert r.cost_estimated_usd == pytest.approx(expect, abs=1e-6)
    assert ev and ev[0]["input_tokens"] == 2000 and ev[0]["output_tokens_estimated"] == 101


def test_d_cut_off_before_any_stream_event_counts_what_was_sent(tmp_path):
    r, added, ev, app = _run_cut_off(tmp_path, False)
    assert added > 0 and ev and ev[0]["requests_started"] == 0 and ev[0]["input_tokens_estimated"] > 0


def test_d_completed_turn_counts_only_the_reported_cost(tmp_path):
    import asyncio
    from fake_client import FakeClient
    from risha_brain.app.stack import make_stack
    from risha_brain.voice.base import ConsoleTTS

    async def main():
        FakeClient.scripts, FakeClient.instances, FakeClient.connect_fails = [[("text", "Hi.")]], [], False
        ref = [None]
        s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "nopersona"),
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False),
                             client_factory=FakeClient.factory(ref), time_of_day="10:30", connect_model=False)
        ref[0] = s.app
        await s.app.start()
        b = s.app.policy.spend.total_usd
        r = await s.app.hear("hi")
        a = s.app.policy.spend.total_usd
        await s.close()
        return r, a - b, [e for e in s.app.events if e["kind"] == "spend_estimated"]
    r, added, ev = asyncio.run(asyncio.wait_for(main(), 60))
    assert added == pytest.approx(0.001) and not ev and r.cost_estimated_usd is None


def test_d_stream_tally_arithmetic():
    from risha_brain.app.spend_estimate import StreamTally
    t = StreamTally()
    t.sent(4000)
    t.feed({"type": "message_start", "message": {"usage": {"input_tokens": 100, "cache_read_input_tokens": 0}}})
    t.feed({"type": "content_block_start"})
    t.feed({"type": "content_block_delta", "delta": {"partial_json": "y" * 80}})
    t.feed({"type": "message_delta", "usage": {"output_tokens": 50}})          # exact output for request 1
    t.feed({"type": "message_start", "message": {"usage": {"input_tokens": 300}}})
    t.feed({"type": "content_block_delta", "delta": {"thinking": "z" * 40}})   # cut off here: 10 estimated
    usd, d = t.estimate({"input": 1.0, "output": 10.0})
    assert d["input_tokens"] == 400 and d["output_tokens_exact"] == 50 and d["output_tokens_estimated"] == 10
    assert d["input_tokens_estimated"] == 0                                    # the sent text became exact
    assert usd == pytest.approx((400 * 1.0 + 60 * 10.0) / 1e6)
    assert StreamTally().estimate({"input": 1.0, "output": 1.0})[0] == 0.0     # nothing sent, nothing counted



def test_d_background_task_cut_off_counts_an_estimate_toward_the_cap(tmp_path):
    """The background worker (agent role) is stopped before its result message: it used to add USD 0."""
    import asyncio
    from test_app_session import stack

    async def main():
        s = await stack(tmp_path, [
            [("tool", "mind.delegate", {"task": "research the plumber's opening hours", "label": "research"}),
             ("text", "On it."), ("result", {"total_cost_usd": 0.01, "usage": {}})],
            [("text", "Looking through three pages of results now."), ("hang",)],
        ], owner=True)
        await s.app.hear("look this up in the background")
        for _ in range(200):
            if s.app.events and any(e["kind"] == "delegate" for e in s.app.events):
                break
            await asyncio.sleep(0.01)
        await asyncio.sleep(0.3)                       # the worker has streamed its first message
        before = s.policy.spend.total_usd
        s.app._bg.cancel()                             # the owner's stop, or a lost connection
        await s.app.background_done(5)
        added = s.policy.spend.total_usd - before
        ev = [e for e in s.app.events if e["kind"] == "spend_estimated" and e.get("background")]
        done = [e for e in s.app.events if e["kind"] == "delegate_done"]
        await s.close()
        return added, ev, done
    added, ev, done = asyncio.run(asyncio.wait_for(main(), 60))
    assert added > 0 and ev and ev[0]["usd"] == pytest.approx(added, abs=1e-6)
    assert ev[0]["output_tokens_estimated"] >= 10 and ev[0]["input_tokens_estimated"] > 0
    assert done and done[0]["cancelled"] and done[0]["cost_usd"] == pytest.approx(added, abs=1e-6)


def test_d_stream_tally_assistant_messages_of_one_request_count_once():
    from risha_brain.app.spend_estimate import StreamTally
    t = StreamTally()
    u = {"input_tokens": 100, "cache_read_input_tokens": 1000, "output_tokens": 7}
    t.assistant("m1", u, 30)
    t.assistant("m1", dict(u, output_tokens=12), 20)           # same request, later block: replaces
    t.assistant("m2", {"input_tokens": 50, "output_tokens": None}, 40)
    usd, d = t.estimate({"input": 1.0, "output": 10.0, "cache_read": 0.1})
    assert d["input_tokens"] == 150 and d["cache_read_tokens"] == 1000 and d["output_tokens_exact"] == 12
    assert d["output_tokens_estimated"] == 10                                # m2: 40 characters, no count
    assert usd == pytest.approx((150 * 1.0 + 1000 * 0.1 + 22 * 10.0) / 1e6)

# ------------------------------------------------------------------ b. the heartbeat is not held up by the brain

def _spine_process():
    """The virtual controller in its own process (as the real spine has its own processor), on a free port."""
    import socket
    import subprocess
    import sys
    import time
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = subprocess.Popen([sys.executable, "-m", "risha_brain.virtual_mcu", "--port", str(port), "--quiet"],
                         cwd=root)
    end = time.monotonic() + 10
    while time.monotonic() < end:
        try:
            socket.create_connection(("127.0.0.1", port), 0.2).close()
            break
        except OSError:
            time.sleep(0.05)
    time.sleep(0.4)                     # the probe connection is closed; the controller is free again
    return p, port


def _with_link(body):
    import asyncio
    from risha_brain.link import Link
    p, port = _spine_process()

    async def main():
        link = Link(f"tcp://127.0.0.1:{port}")
        lost = []
        from risha_brain.link.codec import ENUMS
        ll = ENUMS["event"]["LINK_LOST"]
        link.subscribe(lambda n, f: lost.append(n) if (n == "EVENT" and f.get("event") == ll) or n == "LINK_DOWN" else None)
        await link.connect()
        try:
            return await body(link, lost)
        finally:
            await link.close()
    try:
        return asyncio.run(asyncio.wait_for(main(), 60))
    finally:
        p.kill()
        p.wait()


def _busy(seconds):
    """Hold the interpreter and the event loop, as a burst of work in the brain does."""
    import time
    end = time.monotonic() + seconds
    junk = []
    while time.monotonic() < end:
        junk.append({"a": [1, 2, 3]})
        if len(junk) > 50000:
            junk.clear()


def test_b_a_busy_brain_does_not_delay_the_heartbeat():
    import asyncio

    async def body(link, lost):
        await asyncio.sleep(0.3)
        _busy(0.6)                                  # the event loop does not run for 0.6 s
        await asyncio.sleep(0.4)
        link._helper_sync()
        return link.is_up, link.stats["link_failures"], link.stats["hb_max_gap_ms"], link.stats.get("hb_helper_lock")
    up, failures, max_gap, lock = _with_link(body)
    # old code: the heartbeat waited for the loop, the gap was about 600 ms and the controller reported the
    # link lost (one link failure)
    assert failures == 0 and up
    assert max_gap < 80
    if sys.platform.startswith("linux"):           # the brain may not hold up the real-time helper (inheritance)
        assert lock == "priority inheritance"


def test_b_a_stuck_brain_loop_stops_the_heartbeat_within_the_stated_bound():
    import asyncio
    import struct
    import time
    from risha_brain.link import hb_helper as H

    async def body(link, lost):
        assert link.heartbeat_helper_active
        await asyncio.sleep(0.3)
        t0 = time.monotonic()
        time.sleep(1.6)                             # the loop is stuck: no check-in for 1.6 s
        last = struct.unpack_from("<d", link._shm, H.OFF_LAST)[0]
        stops = struct.unpack_from("<I", link._shm, H.OFF_WD)[0]
        await asyncio.sleep(0.3)
        return last - t0, stops, link.stats["link_failures"], list(lost)
    after, stops, failures, lost = _with_link(body)
    bound = 1.0 + 0.05                              # LOOP_STALL_LIMIT_S + one helper period
    assert after <= bound + 0.02, f"a heartbeat left {after * 1000:.0f} ms after the loop stopped"
    assert stops == 1 and failures >= 1
    assert "EVENT" in lost                          # the controller itself reported the link lost


def test_b_link_lost_again_while_reconnecting_is_not_the_end():
    """A LINK_LOST of the old link that arrives while the reconnect is still bringing the link up (seen in the
    stress test) used to leave the link down for good: the failure could not start a second reconnect while
    the first ran, and the first then ended."""
    import asyncio
    from risha_brain.link import Link
    from risha_brain.virtual_mcu import VirtualMCUServer

    async def main():
        server = VirtualMCUServer()
        port = await server.start_tcp()
        link = Link(f"tcp://127.0.0.1:{port}", heartbeat_helper=False) if "heartbeat_helper" in \
            Link.__init__.__code__.co_varnames else Link(f"tcp://127.0.0.1:{port}")
        await link.connect()
        orig = link._hello_until_up
        calls = []

        async def hello_then_stale_lost():
            await orig()
            calls.append(1)
            if len(calls) == 1:
                link._link_failure("the spine reported the link lost")      # late, from the old link
        link._hello_until_up = hello_then_stale_lost
        link._link_failure("test: first failure")
        end = asyncio.get_running_loop().time() + 5
        while not (link.is_up and len(calls) >= 2) and asyncio.get_running_loop().time() < end:
            await asyncio.sleep(0.02)
        up = link.is_up
        await link.close()
        await server.close()
        return up, len(calls)
    up, n = asyncio.run(asyncio.wait_for(main(), 30))
    assert up and n == 2


def test_b_a_burst_of_stream_messages_lets_the_event_loop_run(tmp_path):
    """3,000 stream messages that are already buffered: the event loop must get turns while they are handled
    (other tasks counted here; in the brain the heartbeat check-in and the reflexes)."""
    import asyncio
    from fake_client import FakeClient
    from risha_brain.app.stack import make_stack
    from risha_brain.voice.base import ConsoleTTS
    turns = [0]
    seen = {}

    class Burst(FakeClient):
        async def receive_response(self):
            yield self._ev({"type": "message_start", "message": {"usage": {"input_tokens": 10}}})
            yield self._ev({"type": "content_block_start", "content_block": {"type": "text"}})
            seen["first"] = turns[0]
            for _ in range(3000):
                yield self._ev({"type": "content_block_delta", "delta": {"type": "text_delta", "text": "quack "}})
            seen["last"] = turns[0]
            async for m in super().receive_response():
                yield m

    async def main():
        FakeClient.scripts, FakeClient.instances, FakeClient.connect_fails = [[("text", "Done.")]], [], False
        ref = [None]
        s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "nopersona"),
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False),
                             client_factory=Burst.factory(ref), time_of_day="10:30", connect_model=False)
        ref[0] = s.app
        await s.app.start()
        stop = asyncio.Event()

        async def other_task():
            while not stop.is_set():
                turns[0] += 1
                await asyncio.sleep(0)
        m = asyncio.create_task(other_task())
        await s.app.hear("say quack a lot")
        stop.set()
        await m
        await s.close()
    asyncio.run(asyncio.wait_for(main(), 120))
    # old code: 0 (the whole burst ran without the loop ever turning; 195 ms in one run here)
    assert seen["last"] - seen["first"] >= 1
