"""Round 4, fix round 8: one gate for every movement command, and a hold that never waits (SOFTWARE-verdicts-8.md).

  W8.1  The hold's HALT waited its turn on the link (the command lock) behind a light or a status read. When that
        command's answer was lost, the HALT went out 40 to 100 ms late and the robot rolled further than the
        protocol's braking distance + 5 mm. A listed stop word's STOP was sent only after the hold's HALT. Now the
        hold's HALT is sent the way STOP is sent (it does not wait for the lock; the command waiting for its answer
        is given up, and sent again after the HALT if it moves nothing), and a listed stop word sends STOP first.
  W8.4  A movement call of the model that arrives while no turn is open took the hold counter's value of its own
        moment and passed the gate. Now it is refused.
  G1    The urgent path is HALT only, and only the hold uses it; the gate's static tests of fix rounds 6 and 7 still
        hold (every command leaves through Body._send).
  G4    Two utterances a few ms apart and the no-model path, each again with a lost answer on the link.

Every frame is recorded when it is written to the transport (Link._write). The whole robot runs in simulated time
with an in-process virtual controller. Every test here fails on the code as it was before this fix round, except
the guards named in their docstring (SOFTWARE.md, round 8, has the counts).
"""
import ast
import asyncio
import math
import warnings
from pathlib import Path

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from test_round4_fixes7 import MOTION, ByText, Wire, no_model, robot, settle, sit, stand  # noqa: E402

from risha_brain.link import codec  # noqa: E402
from risha_brain.paths import load_limits  # noqa: E402
from risha_brain.simtime import run_sim  # noqa: E402

BRAIN = Path(__file__).resolve().parents[1]
LIGHTS_ID = codec.MESSAGES_BY_NAME["LIGHTS"]["id"]
# PROTOCOL.md 8.1 planned stop: the deceleration rises from 0 to the brake rate over planned_stop_ramp_ms. Both
# figures are read from limits.json (revision C keeps both at their revision B values).
_LIM = load_limits()
BRAKE = float(_LIM["motion"]["wheel_brake_mm_s2"])
RAMP_S = _LIM["safety"]["planned_stop_ramp_ms"] / 1000.0
J = BRAKE / RAMP_S


def halt_brake_mm(v: float) -> float:
    """PROTOCOL.md 8.1, planned stop (HALT): the distance to stop from v mm/s."""
    v = abs(v)
    if v <= 0.5 * J * RAMP_S ** 2:
        t = math.sqrt(2 * v / J)
        return v * t - J * t ** 3 / 6
    vr = v - 0.5 * J * RAMP_S ** 2
    return v * RAMP_S - J * RAMP_S ** 3 / 6 + vr * vr / (2 * BRAKE)


def stop_brake_mm(v: float) -> float:
    """PROTOCOL.md 8.1, emergency stop (STOP): the brake rate from the first tick."""
    return v * v / (2 * BRAKE)


def lose_light_answers(s, n: int) -> dict:
    """The next n answers to a LIGHTS command are lost on the wire (verifier 8's `lost` lane)."""
    link = s.body.link
    st = {"n": n}
    of = link._on_frame

    def on_frame(name, f):
        if name == "ACK" and f.get("cmd_id") == LIGHTS_ID and st["n"] > 0:
            st["n"] -= 1
            return None
        return of(name, f)
    link._on_frame = on_frame
    return st


async def _drive_then_lost_light(tmp_path, drops: int, words: str, *, speak_after_s: float = 0.9):
    """The robot drives (go 150 cm, normal pace); a light is sent and its answer is lost (drops times); 10 ms later,
    while the light waits for its answer, the person speaks. Returns the speed at the words, the frames written
    after the words (ms after the words, name), the travel after the words, and the light's result."""
    s = await robot(tmp_path)
    loop = asyncio.get_running_loop()
    try:
        await stand(s)
        w = Wire(s)
        with s.body.request("drive"):
            drive = asyncio.ensure_future(s.body.go(1500, 0.0, pace="normal"))
        await asyncio.sleep(speak_after_s)
        lose_light_answers(s, drops)
        light = asyncio.ensure_future(s.body.lights("solid", "teal"))
        await asyncio.sleep(0.01)                        # the light is on the wire; its answer will not come
        mcu = s.server.mcu
        v, p0, t0, m = abs(mcu.v_body), (mcu.odom_x, mcu.odom_y), loop.time(), w.mark()
        heard = asyncio.ensure_future(s.app.hear(words))
        await settle(drive, heard, light)
        frames = [(round((x - t0) * 1000, 2), name) for kind, x, name, _f, _tok in w.log[m:] if kind == "frame"]
        travel = math.hypot(mcu.odom_x - p0[0], mcu.odom_y - p0[1])
        return v, frames, travel, light.result() if light.done() and not light.exception() else light
    finally:
        await s.close()


# ================================================================================ W8.1: the hold's HALT does not wait

@pytest.mark.parametrize("drops", [1, 2])
def test_w8_1_the_holds_halt_does_not_wait_behind_a_light_whose_answer_is_lost(drops, tmp_path):
    """The person says "what's that noise?" while the robot drives and a light waits for a lost answer. The hold's
    HALT is written at once (verifier 8: 46 ms late with one lost answer, 96 ms with two) and the robot stops inside
    the planned-stop braking distance for its speed + 5 mm. The light is not lost: it is sent again after the HALT
    and succeeds."""
    v, frames, travel, light = run_sim(_drive_then_lost_light(tmp_path, drops, "what's that noise?"), limit_s=120)
    assert v > 100.0, v                                   # the robot was driving
    halts = [t for t, n in frames if n == "HALT"]
    assert halts and halts[0] <= 1.0, frames[:6]
    assert travel <= halt_brake_mm(v) + 5.0, (travel, halt_brake_mm(v) + 5.0, v)
    assert getattr(light, "ok", False), light
    names = [n for _t, n in frames]
    assert "LIGHTS" in names[names.index("HALT") + 1:], frames[:8]          # sent again after the HALT


def test_w8_1_a_listed_stop_word_sends_stop_first_and_at_once(tmp_path):
    """"Stop!" while the robot drives and a light waits for a lost answer: the STOP is the first command written
    after the words, at once, before any HALT (verifier 8: STOP only after the hold's HALT was answered, 45 of 45
    trials past STOP braking + 5 mm). The robot stops inside the emergency braking distance + 5 mm."""
    v, frames, travel, _light = run_sim(_drive_then_lost_light(tmp_path, 2, "Stop!"), limit_s=120)
    assert v > 100.0, v
    cmds = [(t, n) for t, n in frames if n in ("STOP", "HALT")]
    assert cmds and cmds[0][1] == "STOP" and cmds[0][0] <= 1.0, frames[:6]
    assert travel <= stop_brake_mm(v) + 5.0, (travel, stop_brake_mm(v) + 5.0, v)


def test_w8_1_a_listed_stop_word_sends_stop_before_the_hold_even_on_a_quiet_link(tmp_path):
    """Nothing is lost on the link. "Wait, what is that?" while the robot drives: STOP is written before the hold's
    HALT, and the turn is still restricted (the body was active: what was going on is read before the STOP)."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            w = Wire(s)
            with s.body.request("drive"):
                drive = asyncio.ensure_future(s.body.go(1500, 0.0, pace="normal"))
            await asyncio.sleep(0.9)
            m = w.mark()
            res = await s.app.hear("Wait, what is that?")
            await settle(drive)
            names = [name for kind, _x, name, _f, _tok in w.log[m:] if kind == "frame" and name in ("STOP", "HALT")]
            return names, res
        finally:
            await s.close()
    names, res = run_sim(main(), limit_s=120)
    assert names and names[0] == "STOP", names
    assert res.plan and res.plan.get("restrict") and res.plan.get("active"), res.plan


def test_w8_1_the_link_sends_an_urgent_halt_ahead_of_a_waiting_command_and_resends_the_light(tmp_path):
    """On the link alone: a light's answer is lost; an urgent HALT is written at once (not after the light's three
    tries, 150 ms), the light is given up while the HALT waits for its answer (never two retried commands waiting,
    PROTOCOL.md 6.2) and is sent again afterwards as a new command, which succeeds."""
    async def main():
        s = await robot(tmp_path)
        loop = asyncio.get_running_loop()
        try:
            w = Wire(s)
            link = s.body.link
            lose_light_answers(s, 1)
            light = asyncio.ensure_future(link.command("LIGHTS", pattern=1, colour=1, brightness_pct=50, param=0,
                                                       duration_ms=0))
            await asyncio.sleep(0.01)
            t0, m = loop.time(), w.mark()
            ack = await link.command("HALT", _urgent=True, mask=0xFF)
            lack = await light
            frames = [(round((x - t0) * 1000, 2), name, f.get("seq")) for kind, x, name, f, _t in w.log[m:]
                      if kind == "frame"]
            return ack, lack, frames
        finally:
            await s.close()
    ack, lack, frames = run_sim(main(), limit_s=60)
    assert ack.ok and lack.ok, (ack, lack)
    assert frames[0][1] == "HALT" and frames[0][0] <= 1.0, frames
    lights = [f for f in frames if f[1] == "LIGHTS"]
    assert lights and lights[0][2] != frames[0][2], frames         # a new command, after the HALT


def test_w8_1_an_urgent_halt_gives_up_a_movement_command_waiting_for_its_answer(tmp_path):
    """A head move's answer is lost; the person speaks while it waits. The hold's HALT goes out at once and the
    head move is not tried again (it ends "held")."""
    async def main():
        s = await robot(tmp_path)
        loop = asyncio.get_running_loop()
        try:
            await stand(s)
            w = Wire(s)
            link = s.body.link
            jm = codec.MESSAGES_BY_NAME["JOINT_MOVE"]["id"]
            st = {"n": 1}
            of = link._on_frame

            def on_frame(name, f):
                if name == "ACK" and f.get("cmd_id") == jm and st["n"] > 0:
                    st["n"] -= 1
                    return None
                return of(name, f)
            link._on_frame = on_frame
            with s.body.request("look"):
                look = asyncio.ensure_future(s.body.move_joints({"H1": 30.0}, duration_ms=1500, driver="agent",
                                                                name="look"))
            for _ in range(200):
                if any(e[0] == "frame" and e[2] == "JOINT_MOVE" for e in w.log):
                    break
                await asyncio.sleep(0.001)
            await asyncio.sleep(0.005)
            s.app._turn_active = True                      # a reply is running: the body counts as active
            t0, m = loop.time(), w.mark()
            await s.app.hear("hmm")
            s.app._turn_active = False
            r = await look
            frames = [(round((x - t0) * 1000, 2), name) for kind, x, name, _f, _t in w.log[m:] if kind == "frame"]
            return r, frames
        finally:
            await s.close()
    r, frames = run_sim(main(), limit_s=60)
    assert frames and frames[0][1] == "HALT" and frames[0][0] <= 1.0, frames
    assert "JOINT_MOVE" not in [n for _t, n in frames], frames
    assert not r.ok, r


# ================================================================================ W8.4: no turn, no movement

def test_w8_4_a_movement_call_while_no_turn_is_open_is_refused(tmp_path):
    """A movement call of the model arrives while no turn is open (a late call of a turn that has ended). It has no
    turn's value; before this round it took the counter's value of its own moment and drove. Now it is refused and
    nothing moves. A call that moves nothing (status) still runs."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            if not s.app.handlers:
                s.app._servers()
            w = Wire(s)
            assert s.app._turn is None
            m = w.mark()
            r = await s.app.handlers["body.go"]({"distance_cm": 50, "turn_deg": 0, "pace": "normal"})
            st = await s.app.handlers["body.status"]({})
            await asyncio.sleep(2.0)
            moved = [name for kind, _x, name, _f, _t in w.log[m:] if kind == "frame" and name in MOTION]
            return r, st, moved
        finally:
            await s.close()
    r, st, moved = run_sim(main(), limit_s=60)
    assert moved == [], moved
    assert r.get("is_error") and "no turn is open" in r["content"][0]["text"], r
    assert not st.get("is_error"), st


# ================================================================================ G1: the urgent path is the hold's only

def _fn(tree, name):
    return next(n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)


def test_g1_only_the_hold_sends_urgently_and_only_halt_can_be_urgent():
    """Static. (1) Link.request routes `_urgent` to _halt_request before the command lock, and refuses it for any
    command but HALT. (2) In the brain, only RishaApp.hold_on_speech (through _urgent_halt) asks for an urgent HALT;
    no movement command can use the path. (3) hear() checks the stop list and calls local_stop before
    hold_on_speech."""
    link = ast.parse((BRAIN / "risha_brain/link/link.py").read_text(encoding="utf-8"))
    req = ast.unparse(_fn(link, "request"))
    assert "_halt_request" in req and req.index("_halt_request") < req.index("_cmd_lock"), req
    assert "only HALT may be sent urgently" in req
    users = []
    for path in sorted((BRAIN / "risha_brain").rglob("*.py")):
        src = path.read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Call):
                for k in node.keywords:
                    if k.arg in ("urgent", "_urgent") and not (isinstance(k.value, ast.Constant) and k.value.value is False):
                        users.append((path.relative_to(BRAIN).as_posix(), ast.unparse(node)[:80]))
    files = sorted({u[0] for u in users})
    assert files == ["risha_brain/app/session.py", "risha_brain/body/body.py", "risha_brain/link/link.py"], users
    assert [u for u in users if u[0] == "risha_brain/app/session.py"] == [
        ("risha_brain/app/session.py", "self.body.halt(255, urgent=True)")], users     # the hold's HALT only
    body = ast.parse((BRAIN / "risha_brain/body/body.py").read_text(encoding="utf-8"))
    assert "self._send('HALT', _urgent=urgent" in ast.unparse(_fn(body, "halt"))
    assert "if _urgent and cmd == 'HALT':" in ast.unparse(_fn(body, "_send"))
    assert len([u for u in users if u[0] == "risha_brain/body/body.py"]) == 2, users
    assert all("self.request(name" in u[1] for u in users if u[0] == "risha_brain/link/link.py"), users
    session = ast.parse((BRAIN / "risha_brain/app/session.py").read_text(encoding="utf-8"))
    hear = ast.unparse(_fn(session, "hear"))
    assert hear.index("has_stop_word") < hear.index("local_stop") < hear.index("hold_on_speech"), hear


# ================================================================================ G4: pairs and no-model, a lost answer

def test_g4_two_utterances_ms_apart_with_a_lost_answer(tmp_path):
    """While the model's go drives, "what's that?" comes (its stand-in answer drives 40 cm); a light's answer is
    lost; 3 ms later "هذا وش؟" comes. The first turn's drive is never written, and the robot stops inside the HALT
    braking distance + 5 mm from the first words."""
    async def main():
        s = await robot(tmp_path)
        loop = asyncio.get_running_loop()
        try:
            await stand(s)
            w = Wire(s)
            ByText.by_text["please do it"] = [("tool", "body.go", {"distance_cm": 150, "turn_deg": 0,
                                                                   "pace": "normal"}), ("text", "Going.")]
            ByText.by_text["what's that?"] = [("tool", "body.go", {"distance_cm": 40, "turn_deg": 0,
                                                                   "pace": "normal"}), ("text", "a")]
            t0 = s.app.submit("please do it")
            await asyncio.sleep(1.4)
            lose_light_answers(s, 2)
            light = asyncio.ensure_future(s.body.lights("solid", "teal"))
            await asyncio.sleep(0.01)
            mcu = s.server.mcu
            v, p0 = abs(mcu.v_body), (mcu.odom_x, mcu.odom_y)
            a = s.app.submit("what's that?")
            await asyncio.sleep(0.003)
            b = s.app.submit("هذا وش؟")
            await settle(t0, a, b, light)
            first = [x for kind, x, name, f, _tok in w.log if kind == "frame" and name == "WHEEL_MOVE"
                     and f.get("distance_mm") == 400]
            return v, first, math.hypot(mcu.odom_x - p0[0], mcu.odom_y - p0[1])
        finally:
            await s.close()
    v, first, travel = run_sim(main(), limit_s=120)
    assert v > 100.0, v
    assert first == [], first
    assert travel <= halt_brake_mm(v) + 5.0, (travel, halt_brake_mm(v) + 5.0)


@pytest.mark.parametrize("mode,words", [("offline", "Risha, come here please"), ("capped", "تعالي هنا")])
def test_g4_no_model_come_here_with_a_lost_answer(mode, words, tmp_path):
    """The no-model answer (offline, at the spend cap) stands up and drives to the voice. While it drives, a light's
    answer is lost and the person says something else. Nothing of the older answer is written after the hold, the
    HALT goes out at once, and the robot stops inside the HALT braking distance + 5 mm."""
    async def main():
        s = await robot(tmp_path)
        loop = asyncio.get_running_loop()
        try:
            await sit(s)
            no_model(s, mode)
            s.body.devices.microphones.set_voice(0, 1.6)
            w = Wire(s)
            task = s.app.submit(words)
            mcu = s.server.mcu
            for _ in range(4000):
                # revision C: the wait reads the level cap (150 mm/s; revision B 200) and keeps the old
                # share of it (150 of 200 = 3/4); a literal 150 is never passed at a cap of 150
                if abs(mcu.v_body) > 0.75 * mcu.M["wheel_speed_fwd_mm_s"]:
                    break
                await asyncio.sleep(0.005)
            lose_light_answers(s, 2)
            light = asyncio.ensure_future(s.body.lights("solid", "teal"))
            await asyncio.sleep(0.01)
            v, p0, t0, m = abs(mcu.v_body), (mcu.odom_x, mcu.odom_y), loop.time(), w.mark()
            heard = s.app.submit("what's that noise?")
            await settle(task, heard, light)
            halts = [round((x - t0) * 1000, 2) for kind, x, name, _f, _t in w.log[m:] if kind == "frame"
                     and name == "HALT"]
            return v, w.older_after(m), halts, math.hypot(mcu.odom_x - p0[0], mcu.odom_y - p0[1])
        finally:
            await s.close()
    v, older, halts, travel = run_sim(main(), limit_s=200)
    assert v > 100.0, v
    assert older == [], older
    assert halts and halts[0] <= 1.0, halts
    assert travel <= halt_brake_mm(v) + 5.0, (travel, halt_brake_mm(v) + 5.0)
