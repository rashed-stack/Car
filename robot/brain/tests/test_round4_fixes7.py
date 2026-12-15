"""Round 4, fix round 7: one gate for every movement command, closed at the link (SOFTWARE-verdicts-7.md).

  W7.1  The gate (Body._send) checked the hold counter before the command waited for the link's lock. Words heard
        while a light, a status read or a lease held the link let the older command out after the hold. Now the
        link asks the same gate again once it holds the lock, right before the frame is written and before every
        retry; a STOP also gives up movement commands still waiting for the link.
  W7.2  Every POSTURE sit passed the gate, whichever request sent it. Now no sit is exempt; the safety sit is the
        controller's own, part of STOP, which always passes.
  W7.4  The model's tool calls arrive on the agent library's own task, outside the turn; the brain hands them
        their turn's value. A test now fails when that is removed.
  G4    Two utterances a few ms apart and the no-model path, each with its own test, recorded at the wire.

Every frame here is recorded when it is written to the transport (Link._write), after the link's lock: what
really leaves the brain. The whole robot runs in simulated time with an in-process virtual controller. Every test
here fails on the code as it was before this fix round, except the guards named in their docstring; the W7.4 test
fails when the turn's value is taken out of RishaApp._wrap (SOFTWARE.md, round 7).
"""
import ast
import asyncio
import contextvars
import math
import warnings
from pathlib import Path

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from fake_client import FakeClient  # noqa: E402

from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.link import Link, codec  # noqa: E402
from risha_brain.simtime import run_sim  # noqa: E402
from risha_brain.virtual_mcu import VirtualMCUServer, World  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402

try:
    from risha_brain.body.gate import current_request  # noqa: E402
except ImportError:                                # (the code before fix round 6)
    def current_request():
        return None

BRAIN = Path(__file__).resolve().parents[1]
MOTION = {"LEASE", "RENEW", "JOINT_MOVE", "POSTURE", "WHEEL_MOVE", "WHEEL_VELOCITY", "KNOCK", "DEV_HIP_MOVE"}
SIT = codec.ENUMS["pose"]["SIT"]
STAND = codec.ENUMS["pose"]["STAND"]


class ByText(FakeClient):
    """The stand-in model, scripted by the person's words; any other words only talk."""
    by_text: dict = {}

    async def query(self, prompt):
        self.prompts.append(prompt)
        last = str(prompt).strip().splitlines()[-1].strip() if str(prompt).strip() else ""
        steps = ByText.by_text.get(last)
        self._script = list(steps) if steps else [("text", "OK.")]
        self._interrupted = asyncio.Event()


async def robot(tmp_path, owner=True):
    FakeClient.scripts, FakeClient.instances, FakeClient.connect_fails = [], [], False
    ByText.by_text = {}
    server = VirtualMCUServer(body="glide", world=World(pad=(600.0, 0.0)))
    await server.start()
    ref = [None]
    s = await make_stack(controller_url=Link(transport=server.connect_inproc()), memory_dir=str(tmp_path / "mem"),
                         persona_dir=str(tmp_path / "nopersona"), skills_dirs=[], state_dir=str(tmp_path / "state"),
                         tts=ConsoleTTS(out=lambda _x: None, simulate_time=False), client_factory=ByText.factory(ref),
                         time_of_day="10:30", connect_model=False, owner=owner)
    s.server = server
    ref[0] = s.app
    s.app.speak = lambda _t: None
    s.body.devices.vision.set_pad(600.0, 0.0)
    await asyncio.sleep(0.6)
    return s


class Wire:
    """Every frame written to the transport, with the moment and the value of the request it belongs to, and every
    raise of the hold counter, in one order. `at_link(name)` runs when a command reaches the link (after the gate's
    first check, before the link's lock): that is where the words of W7.1 arrive."""

    def __init__(self, s):
        self.s, self.log, self.at_link = s, [], None
        link, loop = s.body.link, asyncio.get_running_loop()
        ow = link._write

        def write(data):
            name, f = codec.decode(data, codec.BRAIN_TO_SPINE)
            if name != "HEARTBEAT":
                req = current_request()
                self.log.append(("frame", loop.time(), name, f, req.token if req is not None else None))
            return ow(data)
        link._write = write
        oc = link.command

        async def cmd(name, **f):
            if self.at_link is not None:
                await self.at_link(name, f)
            return await oc(name, **f)
        link.command = cmd
        note = getattr(s.body, "note_hold", None)
        if note is not None:
            def counted(why):
                n = note(why)
                self.log.append(("hold", loop.time(), why, n, None))
                return n
            s.body.note_hold = counted

    def mark(self) -> int:
        """A place in the record: what comes after it happened after this moment (simulated time may not move)."""
        return len(self.log)

    def hold_after(self, mark):
        """(index, value) of the first raise of the counter after the mark."""
        for i in range(mark, len(self.log)):
            kind, _x, _why, n, _tok = self.log[i]
            if kind == "hold":
                return i, n
        return None, None

    def older_after(self, mark):
        """Movement frames of a request older than the words spoken at the mark, written after their hold. On the
        code before fix round 6 there is no counter: every movement frame written after the mark counts."""
        i, n = self.hold_after(mark)
        start = i if i is not None else mark
        t = self.log[start][1] if start < len(self.log) else 0.0
        return [(round(x - t, 4), name, f.get("pose")) for kind, x, name, f, tok in self.log[start:]
                if kind == "frame" and name in MOTION and (n is None or tok is None or tok < n)]

    def pose(self):
        m = self.s.server.mcu
        return m.odom_x, m.odom_y


async def settle(*tasks, t=40):
    for x in tasks:
        try:
            await asyncio.wait_for(asyncio.shield(x), t)
        except Exception:  # noqa: BLE001
            pass
    await asyncio.sleep(2.0)


async def sit(s):
    await s.body.stop()
    await asyncio.sleep(0.6)


async def stand(s):
    await s.body.posture("stand", owner_asked=True, driver="owner")
    await asyncio.sleep(0.3)


def no_model(s, mode):
    s.app.online = mode != "offline"
    s.app._ensure_reconnect = lambda: None
    if mode == "capped":
        s.policy.spend.cap_usd = 0.0001
        s.policy.spend.add(1.0, "test: cap reached")


def busy(s, how):
    """Put another command on the link now: a light (it holds the link's lock until its answer) or a status read."""
    if how == "lights":
        return asyncio.ensure_future(s.body.lights("solid", "teal"))
    return asyncio.ensure_future(s.body.link.status())


# ================================================================================ G1: the gate reaches into the link

def _fn(tree, name):
    return next(n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)


def test_g1_the_link_asks_the_gate_again_after_its_lock_and_no_sit_is_exempt():
    """Static. (1) Body._send hands its check to every link call that can carry a movement command (command and
    stream). (2) Link.request asks that check inside `async with self._cmd_lock`, before the frame is written; the
    stream asks it before its write; _transact asks it before a retry. (3) Nothing in the brain marks a command as
    exempt from the gate (W7.2)."""
    body_src = (BRAIN / "risha_brain/body/body.py").read_text(encoding="utf-8")
    link_src = (BRAIN / "risha_brain/link/link.py").read_text(encoding="utf-8")
    send = _fn(ast.parse(body_src), "_send")
    calls = [c for c in ast.walk(send) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
             and c.func.attr in ("command", "stream")]
    assert calls and all(any(k.arg == "_gate" for k in c.keywords) for c in calls), ast.unparse(send)
    tree = ast.parse(link_src)
    req = _fn(tree, "request")
    locked = [w for w in ast.walk(req) if isinstance(w, ast.AsyncWith)
              and "_cmd_lock" in ast.unparse(w.items[0].context_expr)]
    assert locked and "_gate()" in ast.unparse(locked[0]), ast.unparse(req)
    assert "_gate()" in ast.unparse(_fn(tree, "stream"))
    assert "gate()" in ast.unparse(_fn(tree, "_transact"))
    for path in sorted((BRAIN / "risha_brain").rglob("*.py")):
        if "/virtual_mcu/" in path.as_posix():
            continue
        assert "_exempt" not in path.read_text(encoding="utf-8"), path


# ================================================================================ W7.1: words while the link is busy

KINDS = {
    # name: (start posture, script for "please do it")
    "model stand-up": ("sit", [("tool", "body.posture", {"pose": "stand"})]),
    "model go 100 cm": ("stand", [("tool", "body.go", {"distance_cm": 100, "turn_deg": 0, "pace": "normal"})]),
    "model go_to voice from sitting": ("sit", [("tool", "body.go_to", {"target": "voice"})]),
    "model express joy": ("stand", [("tool", "body.express", {"name": "joy", "intensity": 1.0})]),
    "model sit": ("stand", [("tool", "body.posture", {"pose": "sit"})]),
}


async def _lock_race(tmp_path, kind, k, how="lights", words="hmm"):
    """The request of `kind` runs; when its k-th movement command (counted from 0) reaches the link, another
    command takes the link first and the person speaks while the movement command waits. Returns (number of
    movement commands that reached the link, older movement frames written after the hold)."""
    pose, script = KINDS[kind]
    s = await robot(tmp_path)
    loop = asyncio.get_running_loop()
    try:
        await (sit(s) if pose == "sit" else stand(s))
        w = Wire(s)
        st = {"n": 0, "t": None}

        async def at_link(name, _f):
            if name not in MOTION or st["t"] is not None:
                return
            if st["n"] == k:
                busy(s, how)
                await asyncio.sleep(0)               # the other command now holds the link
                st["t"] = w.mark()
                asyncio.ensure_future(s.app.hear(words))
            st["n"] += 1
        ByText.by_text["please do it"] = list(script) + [("text", "Done.")]
        w.at_link = at_link
        task = s.app.submit("please do it")
        await settle(task)
        if st["t"] is None:
            return st["n"], None
        return st["n"], w.older_after(st["t"])
    finally:
        await s.close()


@pytest.mark.parametrize("kind", list(KINDS))
def test_w7_1_words_while_a_movement_command_waits_for_the_link_hold_it(kind, tmp_path):
    """At every position of the request's movement commands (up to 8): a light holds the link and the person
    says "hmm" while the movement command waits for it. No movement command of the request is written after the
    hold (verifier 7: 32 of 32 trials sent JOINT_MOVE, LEASE, POSTURE stand or WHEEL_MOVE after it)."""
    fails, tried = [], 0
    for k in range(8):
        n, after = run_sim(_lock_race(tmp_path, kind, k), limit_s=200)
        if after is None:
            break
        tried += 1
        if after:
            fails.append((k, after[:3]))
    assert tried > 0
    assert fails == [], f"{len(fails)} of {tried} positions: {fails[:4]}"


@pytest.mark.parametrize("how,words", [("status", "hmm"), ("lights", "stop")])
def test_w7_1_the_same_with_a_status_read_and_with_a_listed_stop_word(how, words, tmp_path):
    """The model's stand-up from sitting; a status read (or a light) holds the link when its POSTURE stand reaches
    it; the words come meanwhile. With "stop" the verifier saw POSTURE stand, HALT, STOP on the wire."""
    n, after = run_sim(_lock_race(tmp_path, "model stand-up", 0, how=how, words=words), limit_s=200)
    assert after == [], after


def test_w7_1_a_stop_gives_up_a_movement_command_waiting_for_the_link(tmp_path):
    """A LEASE (of no request: the gate has no value to compare) waits for the link; a STOP is sent and answered
    meanwhile. The LEASE is given up, not written after the STOP. A light waiting the same way is still sent (a
    STOP gives up only movement commands)."""
    async def main():
        s = await robot(tmp_path)
        try:
            w = Wire(s)
            link = s.body.link
            await link._cmd_lock.acquire()               # another command holds the link
            lease = asyncio.ensure_future(s.body._send("LEASE", mask=0x80, lease_ms=500))
            light = asyncio.ensure_future(s.body.lights("solid", "teal"))
            await asyncio.sleep(0.01)
            await link.stop()
            m = w.mark()
            link._cmd_lock.release()
            res = await asyncio.gather(lease, light, return_exceptions=True)
            names = [e[2] for e in w.log[m:] if e[0] == "frame"]
            return names, res
        finally:
            await s.close()
    names, res = run_sim(main(), limit_s=60)
    assert "LEASE" not in names, names
    assert "LIGHTS" in names, names
    lease = res[0]
    assert not isinstance(lease, BaseException) and not lease.ok, lease


def test_w7_1_no_retry_of_a_movement_command_after_a_hold(tmp_path):
    """The first frame of a JOINT_MOVE is lost on the wire; while the link waits for its answer, the person speaks.
    The link does not retry the movement command (the hold's HALT is waiting for the link)."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            w = Wire(s)
            tr = s.body.link._transport
            ow = tr.write
            st = {"dropped": 0, "t": None}

            def write(data):
                name, _f = codec.decode(data, codec.BRAIN_TO_SPINE)
                if name == "JOINT_MOVE" and not st["dropped"]:
                    st["dropped"] = 1                    # lost on the wire: no answer will come
                    loop = asyncio.get_running_loop()
                    loop.call_later(0.01, lambda: (st.__setitem__("t", loop.time()),
                                                   s.body.note_hold("test: someone spoke")))
                    return None
                return ow(data)
            tr.write = write
            with s.body.request("test look"):
                r = await s.body.look(30, 0)
            moves = [x for kind, x, name, _f, _t in w.log if kind == "frame" and name == "JOINT_MOVE"]
            return r, moves, st["t"]
        finally:
            await s.close()
    r, moves, t = run_sim(main(), limit_s=60)
    assert t is not None
    assert [x for x in moves if x > t] == [], (moves, t)
    assert not r.ok, r


# ================================================================================ W7.2: no sit is exempt

def test_w7_2_the_models_sit_is_held_like_any_other_movement(tmp_path):
    """Standing; the model asks to sit; the person cries "ow, my hand!" just before the sit command leaves. The sit
    is not sent and the hips do not go down after the words (verifier 7: -23.6 degrees)."""
    async def main():
        s = await robot(tmp_path)
        loop = asyncio.get_running_loop()
        try:
            await stand(s)
            w = Wire(s)
            st = {"t": None, "hip": None}

            async def at_link(name, f):
                if name == "POSTURE" and f.get("pose") == SIT and st["t"] is None:
                    st["t"], st["hip"] = w.mark(), s.server.mcu.hip_mean()
                    asyncio.ensure_future(s.app.hear("ow, my hand!"))
                    await asyncio.sleep(0)
            w.at_link = at_link
            body = s.body
            if hasattr(body, "_send"):                 # the words come at the gate's entry
                inner = body._send

                async def send(c, **kw):
                    if c == "POSTURE" and kw.get("pose") == SIT and st["t"] is None:
                        st["t"], st["hip"] = w.mark(), s.server.mcu.hip_mean()
                        asyncio.ensure_future(s.app.hear("ow, my hand!"))
                        await asyncio.sleep(0)
                    return await inner(c, **kw)
                body._send = send
            ByText.by_text["please do it"] = [("tool", "body.posture", {"pose": "sit"}), ("text", "Sitting.")]
            await settle(s.app.submit("please do it"))
            return w.older_after(st["t"]), (s.server.mcu.hip_mean() - st["hip"]) / 100.0, st["t"]
        finally:
            await s.close()
    after, hip_deg, t = run_sim(main(), limit_s=120)
    assert t is not None
    assert after == [], after
    assert abs(hip_deg) < 1.0, hip_deg


def test_w7_2_the_sit_at_the_end_of_go_to_pad_is_held(tmp_path):
    """go_to pad ends with a sit; the person speaks just before that sit command. It is not sent."""
    async def main():
        s = await robot(tmp_path)
        loop = asyncio.get_running_loop()
        try:
            await stand(s)
            w = Wire(s)
            st = {"t": None}
            inner = s.body._send

            async def send(c, **kw):
                if c == "POSTURE" and kw.get("pose") == SIT and st["t"] is None:
                    st["t"] = w.mark()
                    asyncio.ensure_future(s.app.hear("what's that noise?"))
                    await asyncio.sleep(0)
                return await inner(c, **kw)
            s.body._send = send
            ByText.by_text["please do it"] = [("tool", "body.go_to", {"target": "pad"}), ("text", "Done.")]
            await settle(s.app.submit("please do it"))
            return w.older_after(st["t"]) if st["t"] is not None else None
        finally:
            await s.close()
    after = run_sim(main(), limit_s=120)
    assert after == [], after


def test_w7_2_guard_a_stop_word_still_sits_the_robot_and_a_new_sit_still_sits(tmp_path):
    """Guard (passes on the old code too): "stop" while standing sits the robot (STOP: the controller's own safety
    sit); "sit down" at rest, offline, sits it (a new request of the newer words)."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            await s.app.hear("stop")
            await asyncio.sleep(2.0)
            a = s.body.state.posture
            await stand(s)
            no_model(s, "offline")
            await s.app.hear("sit down")
            await asyncio.sleep(2.0)
            return a, s.body.state.posture
        finally:
            await s.close()
    a, b = run_sim(main(), limit_s=120)
    assert a == "sit" and b == "sit", (a, b)


# ================================================================================ W7.4: a tool call outside its turn

class _Outer(dict):
    """The application's handlers, each run on a fresh task with an empty context, as the real agent library runs
    them (its reader task was started at connect, outside every turn)."""

    def __init__(self, handlers):
        super().__init__()
        self.h = handlers

    def __getitem__(self, key):
        fn = self.h[key]

        async def call(args):
            return await asyncio.get_running_loop().create_task(fn(args), context=contextvars.Context())
        return call


async def _outside_receive(self):
    app = self.app
    self.app = type("A", (), {"handlers": _Outer(app.handlers)})()
    try:
        async for m in FakeClient.receive_response(self):
            yield m
    finally:
        self.app = app


def test_w7_4_a_tool_call_on_the_agent_librarys_task_carries_its_turns_value(tmp_path):
    """The model's turn waits a moment, then asks to drive; the tool call arrives on a task outside the turn, as
    with the real agent library. Meanwhile a stop comes from outside the turn (the stuck reflex, the remote
    console). The drive is refused by the gate: the call carries its turn's value, which is older than the stop.
    Without the value handed in RishaApp._wrap (verifier 7, W7.4) the call would take the counter's value of its
    own moment and drive."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            w = Wire(s)
            ByText.by_text["please do it"] = [("sleep", 4.0),
                                              ("tool", "body.go", {"distance_cm": 50, "turn_deg": 0, "pace": "normal"}),
                                              ("text", "Going.")]
            ByText.receive_response = _outside_receive
            task = s.app.submit("please do it")
            await asyncio.sleep(0.5)
            t = asyncio.get_running_loop().time()
            await s.body.stop()                          # a stop from outside the turn
            await asyncio.sleep(1.0)
            await stand(s)                               # standing again before the model asks to drive
            t2 = asyncio.get_running_loop().time()
            await settle(task)
            drives = [x for kind, x, name, f, _tok in w.log if kind == "frame" and name == "WHEEL_MOVE" and x > t]
            tools = [(c.name, c.text) for c in s.app.turns[-1].tools] if s.app.turns else []
            return drives, tools, t2
        finally:
            ByText.receive_response = FakeClient.receive_response
            await s.close()
    drives, tools, t2 = run_sim(main(), limit_s=120)
    assert t2 < 4.0 + 1.0 and tools and tools[0][0] == "body.go", (t2, tools)
    assert drives == [], (drives, tools)
    assert "held" in tools[0][1], tools


# ================================================================================ G4: pairs and the no-model path, at the wire

def test_g4_two_utterances_ms_apart_with_the_link_busy(tmp_path):
    """While the model's go drives, "what's that?" comes; its turn's stand-in answer drives 40 cm. When that drive's
    first command reaches the link, a light holds the link and the second utterance comes while it waits (in the
    simulation a round trip takes no time, so "a few ms" on the robot is "while it waits" here). The first turn's
    drive is never written. (With 2 ms here the drive is written before the second words, which is correct.)"""
    async def main():
        s = await robot(tmp_path)
        loop = asyncio.get_running_loop()
        try:
            await stand(s)
            w = Wire(s)
            ByText.by_text["please do it"] = [("tool", "body.go", {"distance_cm": 100, "turn_deg": 0,
                                                                   "pace": "normal"}), ("text", "Going.")]
            ByText.by_text["what's that?"] = [("tool", "body.go", {"distance_cm": 40, "turn_deg": 0,
                                                                   "pace": "normal"}), ("text", "a")]
            st = {"t": None}

            async def at_link(name, f):
                if name in ("LEASE", "WHEEL_MOVE") and st["t"] is None and st.get("armed"):
                    busy(s, "lights")
                    await asyncio.sleep(0)
                    st["t"] = w.mark()
                    asyncio.ensure_future(s.app.hear("هذا وش؟"))
            w.at_link = at_link
            t0 = s.app.submit("please do it")
            await asyncio.sleep(1.2)
            a = s.app.submit("what's that?")
            await asyncio.sleep(0)
            st["armed"] = True
            await settle(t0, a)
            first = [x for kind, x, name, f, _tok in w.log if kind == "frame" and name == "WHEEL_MOVE"
                     and f.get("distance_mm") == 400]
            return first + (w.older_after(st["t"]) if st["t"] is not None else []), st["t"]
        finally:
            await s.close()
    first, t = run_sim(main(), limit_s=120)
    assert t is not None, "the first turn's drive never reached the link"
    assert first == [], first


@pytest.mark.parametrize("mode,words", [("offline", "Risha, come here please"), ("capped", "تعالي هنا")])
def test_g4_no_model_come_here_with_the_link_busy(mode, words, tmp_path):
    """The no-model answer (offline, at the spend cap) stands up and comes. When its stand-up reaches the link, a
    light holds the link and the person says something else meanwhile. Nothing of the older answer is written after
    the hold, and the robot does not travel."""
    async def main():
        s = await robot(tmp_path)
        loop = asyncio.get_running_loop()
        try:
            await sit(s)
            no_model(s, mode)
            w = Wire(s)
            st = {"t": None}

            async def at_link(name, f):
                if name == "POSTURE" and f.get("pose") == STAND and st["t"] is None:
                    busy(s, "lights")
                    await asyncio.sleep(0)
                    st["t"] = w.mark()
                    asyncio.ensure_future(s.app.hear("what's that noise?"))
            w.at_link = at_link
            p0 = w.pose()
            await settle(asyncio.ensure_future(s.app.hear(words)))
            p1 = w.pose()
            return w.older_after(st["t"]) if st["t"] is not None else None, math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        finally:
            await s.close()
    after, mm = run_sim(main(), limit_s=120)
    assert after == [] and mm < 5.0, (after, mm)
