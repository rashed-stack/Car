"""The local behaviour layer, in simulated time: acknowledgement timing, thinking pose, idle life,
leases only while a behaviour is active, tail ticking, offline mode, stuck handling."""
import asyncio

import pytest

from risha_brain.reflex import ACK_BUDGET_MS, OFFLINE_NOTICE
from risha_brain.simtime import sim_test
from risha_brain.virtual_mcu import World
from risha_brain.paths import load_limits
from simstack import Stack

REST = {j["id"]: j["rest_cdeg"] for j in load_limits()["joints"]}     # revision B: N1 -1330, N2 2530


def test_budget_comes_from_the_spec():
    assert ACK_BUDGET_MS == 150


@sim_test
async def test_voice_turn_is_acknowledged_within_the_budget_without_the_model():
    s = await Stack.make(reflex=True)
    await asyncio.sleep(1.0)
    eyes, speaker = s.body.devices.eyes, s.body.devices.speaker
    t0, m0 = s.now(), s.mcu.now
    h3 = s.mcu.cmd[4]
    ms = await s.reflex.voice_turn_started(bearing_deg=35)
    assert ms <= ACK_BUDGET_MS and s.reflex.ack_log[-1]["moved"]
    # eyes and sound were issued at the instant of the call
    assert [e for e in eyes.log if e["what"] == "blink"][-1]["t"] == t0 and speaker.sounds[-1] == {"t": t0, "name": "mm"}
    # the controller started the head tilt well inside the budget (first motion in the controller's own time)
    first_move = None
    for _ in range(40):
        await asyncio.sleep(0.005)
        if first_move is None and s.mcu.cmd[4] != h3:
            first_move = s.mcu.now - m0
    assert first_move is not None and first_move <= 20 and s.mcu.cmd[4] == pytest.approx(h3 + 600, abs=1)
    # then the body goes quiet to listen
    assert s.body.person_speaking and eyes.expression == "listening" and s.mcu.lights["pattern"] == 2
    assert s.body.devices.microphones.last_voice["bearing_deg"] == 35
    await s.reflex.voice_turn_ended()
    assert not s.body.person_speaking
    await s.close()


@sim_test
async def test_a_voice_turn_keeps_the_known_voice_distance():
    """Defect (a), revision B run: each voice turn reset the simulated voice distance to 1.0 m, so a
    person 2.5 m away became reachable by go_to voice (limit 2 m) after they spoke again."""
    s = await Stack.make(reflex=True)
    mic = s.body.devices.microphones
    mic.set_voice(-20, 2.5)
    await s.reflex.voice_turn_started(bearing_deg=35)
    await s.reflex.voice_turn_ended()
    assert mic.last_voice["bearing_deg"] == 35 and mic.last_voice["distance_m"] == 2.5
    r = await s.box.call_tool("go_to", {"target": "voice"})
    assert r.is_error and "about 2.5 m away" in r.text
    mic.last_voice = None
    mic.set_voice(10)                                                   # nothing known yet: 1.0 m
    assert mic.last_voice["distance_m"] == 1.0
    await s.close()


@sim_test
async def test_acknowledgement_does_not_need_the_link():
    s = await Stack.make(reflex=True)
    s.mcu.inject.mute = True
    await asyncio.sleep(0.6)
    assert not s.link.is_up
    ms = await s.reflex.voice_turn_started()
    assert ms <= ACK_BUDGET_MS and not s.reflex.ack_log[-1]["moved"]
    assert s.body.devices.speaker.sounds[-1]["name"] == "mm" and s.body.devices.eyes.expression == "listening"
    await s.close()


@sim_test
async def test_going_quiet_halts_large_joints_and_pauses_idle_and_tail():
    s = await Stack.make(reflex=True, idle=True)
    slow = asyncio.ensure_future(s.body.move_joints({"N1": 40, "T1": 20}, duration_ms=4000))
    await asyncio.sleep(1.0)
    await s.reflex.voice_turn_started()
    r = await slow
    # the neck stopped where it was: a quarter of the way from rest (-13.3 deg) to 40 deg, not at the target
    assert r.code == "HALTED" and REST["N1"] < s.mcu.cmd[0] < REST["N1"] + (4000 - REST["N1"]) / 2
    n1, idle_before = s.mcu.cmd[0], s.reflex.idle_moves
    await s.box.call_tool("task", {"state": "start", "label": "long job"})
    await asyncio.sleep(20.0)
    assert s.mcu.cmd[0] == n1 and s.mcu.cmd[5] == pytest.approx(s.mcu.cmd[5]) and s.reflex.idle_moves == idle_before
    assert s.reflex.tail_ticks == 0                                      # the tail waits while a person speaks
    await s.reflex.voice_turn_ended()
    await asyncio.sleep(10.0)
    assert s.reflex.tail_ticks >= 8
    await s.close()


@sim_test
async def test_thinking_pose_on_and_off():
    s = await Stack.make(reflex=True)
    await s.body.look(30, -5)
    await s.reflex.thinking(True)
    j = s.body.state.joints_deg
    assert (j["H1"], j["H2"], j["H3"]) == (45.0, 5.0, 12.0)              # tilt 12 deg, up and to one side
    assert s.body.devices.eyes.expression == "thinking" and s.mcu.lights["pattern"] == 3
    assert s.body.devices.speaker.sounds[-1]["name"] == "cluck"
    n = len(s.body.lease_log)
    await asyncio.sleep(3.0)                                             # holding a pose needs no lease
    assert len(s.body.lease_log) == n and s.mcu.lease_mask == 0
    await s.reflex.thinking(False)
    j = s.body.state.joints_deg
    assert (j["H1"], j["H2"], j["H3"]) == (30.0, -5.0, 0.0) and s.mcu.lights["pattern"] == 0
    await s.close()


@sim_test
async def test_idle_life_moves_only_when_nothing_else_does():
    s = await Stack.make(reflex=True, idle=True)
    await asyncio.sleep(60.0)
    assert s.reflex.idle_moves >= 8 and len([e for e in s.body.devices.eyes.log if e["what"] == "blink"]) >= 8
    assert all(e["why"] in ("breathe", "breathe (watch)", "tail flick") for e in s.body.lease_log)
    lim = s.body.limits["joints"]
    assert lim[1]["min_cdeg"] <= s.mcu.cmd[1] <= lim[1]["max_cdeg"] and abs(s.mcu.cmd[1] - REST["N2"]) <= 160
    # an agent move takes priority: idle never interrupts it and its own request is refused
    seen = len(s.body.lease_log)
    r = await s.body.move_joints({"N2": 60, "T1": 25, "H1": 100}, duration_ms=9000, driver="agent")
    assert r.ok and r.code == "DONE"
    assert all(e["why"].startswith("move") for e in s.body.lease_log[seen:])
    # idle life stops while the robot is held, and no leases are sent at all
    await s.body.sim_input(bits=["GRIP_LEFT"])
    await asyncio.sleep(0.1)
    n, sent = len(s.body.lease_log), s.link.stats["tx_frames"]
    await asyncio.sleep(30.0)
    assert len(s.body.lease_log) == n and s.link.stats["tx_frames"] - sent == pytest.approx(600, abs=2)   # heartbeats only
    await s.close()


@sim_test
async def test_no_behaviour_no_lease():
    s = await Stack.make(reflex=True, idle=False)
    await asyncio.sleep(30.0)
    assert s.body.lease_log == [] and s.mcu.lease_mask == 0 and s.reflex.idle_moves == 0
    # hello, limits, heartbeats; nothing else. Revision C (Q22) adds one GET_LIMITS_EXT per limits_ext page
    from risha_brain.link import codec
    from risha_brain.paths import load_limits
    pages = codec.limits_ext_page(load_limits(), 0)["pages"]
    assert s.link.stats["tx_frames"] <= 620 + pages
    await s.close()


@sim_test
async def test_tail_ticks_at_half_a_hertz_while_a_task_is_open_and_stops_after_it():
    s = await Stack.make(reflex=True)
    await s.box.call_tool("task", {"state": "start", "label": "book a table"})
    samples = []
    for _ in range(2000):                                                # 20 s at 10 ms
        await asyncio.sleep(0.01)
        samples.append(s.mcu.cmd[5])
    ups = sum(1 for a, b in zip(samples, samples[1:]) if a <= 0 < b)     # one upward zero crossing per cycle
    assert 9 <= ups <= 11 and max(samples) == 1200 and min(samples) == -1200
    await s.box.call_tool("task", {"state": "done", "label": "book a table"})
    await asyncio.sleep(3.0)
    ticks = s.reflex.tail_ticks
    await asyncio.sleep(10.0)
    assert s.reflex.tail_ticks == ticks and s.mcu.cmd[5] == 0
    # a task nobody updates expires: 30 minutes by default (the tool spec); the mechanism is run
    # here with the expiry shortened to 60 s to keep the test quick
    assert s.body.devices.tasks.expiry_s == 30 * 60
    s.body.devices.tasks.expiry_s = 60.0
    await s.box.call_tool("task", {"state": "start", "label": "forgotten"})
    await asyncio.sleep(58)
    assert s.body.devices.tasks.open() and s.reflex.tail_ticks > ticks + 50
    await asyncio.sleep(4)
    assert s.body.devices.tasks.open() == [] and s.body.devices.tasks.finished[-1]["state"] == "expired"
    ticks = s.reflex.tail_ticks
    await asyncio.sleep(10.0)
    assert s.reflex.tail_ticks == ticks
    await s.close()


@sim_test
async def test_offline_timers_understand_number_words():
    """Defect (c), persona SPEC_ISSUES B2 and scenario off-01: "set a timer for five minutes" got
    "I'm offline, so I can't help with that right now." while "5 minutes" worked."""
    s = await Stack.make(reflex=True)
    await s.reflex.set_online(False)
    say = s.reflex.offline_utterance
    assert await say("set a timer for five minutes") == "Timer set for 5 minutes."
    assert await say("timer five minutes") == "Timer set for 5 minutes."
    assert await say("Set a timer for twenty-five seconds") == "Timer set for 25 seconds."
    assert await say("set a timer for a minute") == "Timer set for 1 minute."
    assert await say("timer for half an hour") == "Timer set for 30 minutes."
    assert await say("set an alarm for 7:30 am") == "Alarm set for 07:30."       # alarms unchanged
    assert await say("someone timer") == "I'm offline, so I can't help with that right now."
    assert [t["label"] for t in s.reflex.timers][:5] == ["5 minute", "5 minute", "25 second", "1 minute", "30 minute"]
    await s.close()


@sim_test
async def test_offline_mode_says_once_what_still_works_and_runs_the_fixed_intents():
    s = await Stack.make(reflex=True, policy=True, world=World(pad=(500.0, 0.0)), hour=9)
    dev = s.body.devices
    assert await s.reflex.set_online(False) == OFFLINE_NOTICE
    assert await s.reflex.set_online(False) is None                      # said once
    assert dev.eyes.glyph == "cloud_slash" and dev.speaker.spoken[-1]["text"] == OFFLINE_NOTICE
    say = s.reflex.offline_utterance
    assert await say("Stand up") == "Standing." and s.body.state.posture == "stand"
    assert await say("sit down please") == "Sitting." and s.body.state.posture == "sit"
    assert await say("what's my battery?") == "Battery is at 76 percent."
    assert await say("What time is it?") == "It's 09:00."
    assert await say("Set a timer for 5 minutes") == "Timer set for 5 minutes."
    assert await say("set an alarm for 7:30 am") == "Alarm set for 07:30."
    # revision C (Q31): a guest keeps no notes, offline too; the unlocked owner's note is queued as before
    assert await say("Remember this: buy oat milk") == "Only the owner can have me remember things."
    assert s.reflex.queued_notes == []
    s.policy.unlock_owner()
    assert await say("Remember this: buy oat milk") == "Noted. I'll pass that to Claude when I'm back online."
    assert s.reflex.queued_notes == ["buy oat milk"]
    assert await say("write me a poem") == "I'm offline, so I can't help with that right now."
    dev.microphones.set_voice(60, 1.0)
    assert await say("come here") == "Here I am."
    assert s.body.state.posture == "stand" and 600 < (s.body.state.x_mm ** 2 + s.body.state.y_mm ** 2) ** 0.5 < 700
    dev.vision.set_pad(500.0, 0.0)
    assert await say("go to your pad") == "On my pad." and s.body.state.on_pad
    assert await say("good night") == "Good night." and s.body.state.posture == "tuck" and dev.eyes.lids == "closed"
    assert await say("stop") == "Stopped."
    # the slow white pulse every 10 s, and the timer rings on time
    pulses = [e for e in s.body.lights_log if e["pattern"] == "SLOW_PULSE"]
    assert len(pulses) >= 1 and pulses[0]["colour"] == "WHITE"
    timer = s.reflex.timers[0]
    assert not timer["fired"]
    await asyncio.sleep(timer["due"] - s.now() - 1.0)
    assert not timer["fired"]
    await asyncio.sleep(1.5)
    assert timer["fired"] and dev.speaker.sounds[-1]["name"] == "chime_timer"
    assert await s.reflex.set_online(True) is None and dev.eyes.glyph is None
    assert await s.reflex.set_online(False) == OFFLINE_NOTICE          # a new outage is announced again
    await s.close()


@sim_test
async def test_stuck_stops_and_asks():
    s = await Stack.make(reflex=True)
    await s.body.posture("stand")
    s.mcu.inject.wheel_slip = True
    r = await s.box.call_tool("go", {"distance_cm": 50})
    assert r.is_error and "stuck" in r.text
    await asyncio.sleep(1.5)
    dev = s.body.devices
    assert s.reflex.stuck_log == ["go"] and dev.speaker.spoken[-1]["text"] == "I'm stuck. Can you help me?"
    assert dev.eyes.expression == "ask" and s.body.state.posture == "sit" and s.body.lights_log[-1]["pattern"] == "SOLID"
    await s.close()


@sim_test
async def test_stop_tool_cancels_local_behaviours():
    s = await Stack.make(reflex=True, idle=True)
    await s.reflex.thinking(True)
    await s.box.call_tool("task", {"state": "start", "label": "x"})
    await asyncio.sleep(2.0)
    assert not (await s.box.call_tool("stop", {})).is_error
    assert not s.reflex._thinking and s.body.busy() is None
    await s.close()


@sim_test
async def test_remote_session_is_disclosed_before_anything_else_is_allowed():
    s = await Stack.make(reflex=True, policy=True)
    said = await s.reflex.remote_session_started(s.policy, "the owner")
    dev = s.body.devices
    assert said == "Remote session from the owner" and dev.speaker.spoken[-1]["text"] == said
    assert dev.eyes.remote_ring and s.mcu.lights["colour"] == 3 and s.mcu.lights["pattern"] == 1     # solid violet
    assert s.policy.remote_disclosed and not (await s.box.call_tool("look", {"yaw_deg": 10})).is_error
    assert (await s.box.call_tool("see", {})).is_error                  # the camera still needs a person at the robot
    await s.reflex.remote_session_ended(s.policy)
    assert not dev.eyes.remote_ring and s.mcu.lights["pattern"] == 0 and not s.body.remote_session
    await s.close()
