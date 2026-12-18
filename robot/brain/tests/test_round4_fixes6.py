"""Round 4, fix round 6: one gate for every movement command (persona/evals/round4/SOFTWARE-verdicts-6.md).

  G1    Every command that can move the body leaves the brain through one function, Body._send. The body keeps
        a hold counter: up on every utterance (R1), every report that speech began and every stop (R2). Every
        request that may move the body carries the counter's value from when it started; the gate refuses a
        movement command that carries an older value, whichever tool sent it. STOP, HALT and the safety sit pass.
  W6.1  go_to from sitting stands up and then drives: words between the two steps no longer let it drive.
  W6.5  two utterances a few ms apart: the movement of the first one's turn never runs.
  W6.6  the no-model path (offline, spend cap) has the same go_to: covered by the gate, shown here too.
  G3    a systematic check: words just before each movement command of a request, at every position of its
        sequence, and at seeded random moments; no movement command of the older request leaves the brain after
        the hold, and the robot travels no further than the planned-stop braking distance + 5 mm.

The whole robot runs in simulated time (risha_brain.simtime) with an in-process virtual controller. Every test
here fails on the code as it was before this fix round, except the guards named in their docstring.
"""
import ast
import asyncio
import math
import random
import warnings
from pathlib import Path

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from fake_client import FakeClient  # noqa: E402

from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.link import Link  # noqa: E402
from risha_brain.paths import load_limits  # noqa: E402
from risha_brain.simtime import run_sim  # noqa: E402
from risha_brain.virtual_mcu import VirtualMCUServer, World  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402

try:
    from risha_brain.body.gate import current_request  # noqa: E402
except ImportError:                                # the code before this round: no request is known
    def current_request():
        return None

BRAIN = Path(__file__).resolve().parents[1]
MOTION = {"LEASE", "RENEW", "JOINT_MOVE", "POSTURE", "WHEEL_MOVE", "WHEEL_VELOCITY", "KNOCK", "DEV_HIP_MOVE"}
STARTERS = {"WHEEL_MOVE", "WHEEL_VELOCITY", "JOINT_MOVE", "KNOCK", "DEV_HIP_MOVE", "LEASE", "POSTURE"}
GO_TO_VOICE = ("tool", "body.go_to", {"target": "voice"})


class ByText(FakeClient):
    """The stand-in model, scripted by the person's words: "please do it" gets the moving script, any other words
    only talk, so the newer utterance never takes over the older one's movement."""
    by_text: dict = {}

    async def query(self, prompt):
        self.prompts.append(prompt)
        last = str(prompt).strip().splitlines()[-1].strip() if str(prompt).strip() else ""
        steps = ByText.by_text.get(last)
        self._script = list(steps) if steps else [("text", "OK.")]
        self._interrupted = asyncio.Event()


async def robot(tmp_path, owner=True, world=None):
    FakeClient.scripts, FakeClient.instances, FakeClient.connect_fails = [], [], False
    ByText.by_text = {}
    server = VirtualMCUServer(body="glide", world=world or World(pad=(600.0, 0.0)))
    await server.start()
    ref = [None]
    s = await make_stack(controller_url=Link(transport=server.connect_inproc()), memory_dir=str(tmp_path / "mem"),
                         persona_dir=str(tmp_path / "nopersona"), skills_dirs=[], state_dir=str(tmp_path / "state"),
                         tts=ConsoleTTS(out=lambda _x: None, simulate_time=False), client_factory=ByText.factory(ref),
                         time_of_day="10:30", connect_model=False, owner=owner)
    s.server = server
    ref[0] = s.app
    s.app.speak = lambda _t: None
    s.body.devices.vision.set_pad(600.0, 0.0)         # the pad in sight, 60 cm ahead
    await asyncio.sleep(0.6)
    return s


class Frames:
    """Every command that leaves the brain, in order, with the moment it left (it wraps the link). before_hook runs
    just before each movement command is decided: at the gate's entry (Body._send), or, on the code before this
    round, which has no gate, just before the command goes to the link."""

    def __init__(self, s):
        self.s, self.log, self.tokens, self.before_hook = s, [], [], None
        link, loop = s.body.link, asyncio.get_running_loop()
        oc, ost, ostop = link.command, link.stream, link.stop
        gate = getattr(s.body, "_send", None)
        if gate is not None:
            async def send(c, **kw):
                if c in MOTION and self.before_hook is not None:
                    await self.before_hook()
                return await gate(c, **kw)
            s.body._send = send

        def note(name, f):
            req = current_request()
            self.log.append((loop.time(), name, dict(f)))
            self.tokens.append(req.token if req is not None else None)

        async def cmd(name, **f):
            if gate is None:
                await self._before(name)
            note(name, f)
            return await oc(name, **f)

        async def stm(name, **f):
            if gate is None:
                await self._before(name)
            note(name, f)
            return await ost(name, **f)

        async def stp(*a, **k):
            note("STOP", {})
            return await ostop(*a, **k)
        link.command, link.stream, link.stop = cmd, stm, stp

    async def _before(self, name):
        if self.before_hook is not None and name in MOTION:
            await self.before_hook()

    def movement_after(self, t, older_than=None):
        """Movement starts after time t (a sit does not count: it is the safe direction). With older_than: only
        those of a request that carries an older value of the hold counter (or none: the code before this round),
        that is, not the moves of the newer words' own turn (a nod at rest)."""
        return [(round(x - t, 3), n) for (x, n, f), tok in zip(self.log, self.tokens) if x > t and n in STARTERS
                and not (n == "POSTURE" and f.get("pose") == 0)
                and (older_than is None or tok is None or tok < older_than)]

    def pose(self):
        m = self.s.server.mcu
        return m.odom_x, m.odom_y


def brake_mm(v):
    """PROTOCOL.md 8.1, planned stop (HALT): the deceleration rises from 0 to the brake rate over the planned stop
    ramp. Both figures are read from limits.json (motion.wheel_brake_mm_s2, safety.planned_stop_ramp_ms), as in
    test_round4_fixes8 (CHECK-MIND M7, M101); revision C keeps both at their revision B values (2000, 200 ms)."""
    lim = load_limits()
    brake = float(lim["motion"]["wheel_brake_mm_s2"])
    ramp = lim["safety"]["planned_stop_ramp_ms"] / 1000.0
    j, v = brake / ramp, abs(v)
    v_ramp = 0.5 * j * ramp ** 2                      # the speed shed during the ramp
    if v <= v_ramp:
        t = math.sqrt(2 * v / j)
        return v * t - j * t ** 3 / 6
    return v * ramp - j * ramp ** 3 / 6 + (v - v_ramp) ** 2 / (2 * brake)


async def settle(*tasks, t=40):
    for x in tasks:
        try:
            await asyncio.wait_for(asyncio.shield(x), t)
        except Exception:  # noqa: BLE001
            pass
    await asyncio.sleep(2.0)


async def sit(s):
    await s.body.stop()
    await asyncio.sleep(0.5)


async def stand(s):
    await s.body.posture("stand", owner_asked=True, driver="owner")
    await asyncio.sleep(0.3)


def no_model(s, mode):
    s.app.online = mode != "offline"
    s.app._ensure_reconnect = lambda: None
    if mode == "capped":
        s.policy.spend.cap_usd = 0.0001
        s.policy.spend.add(1.0, "test: cap reached")


# ================================================================================ G1: one sender, one gate

def _senders():
    """Every call in the brain's own code that can hand a command to the link: link.command / stream / request /
    stop, with the function it is in. The gate is Body._send; the link's own methods are the transport."""
    out = []
    for path in sorted((BRAIN / "risha_brain").rglob("*.py")):
        rel = path.relative_to(BRAIN).as_posix()
        if "/virtual_mcu/" in rel:                       # the controller's side, not the brain's
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for node in ast.walk(fn):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                    continue
                f = node.func
                if f.attr not in ("command", "stream", "request", "stop", "_transact", "_transact_locked"):
                    continue
                owner = ast.unparse(f.value)
                if "link" not in owner and owner != "self" or (owner == "self" and "/link/" not in rel):
                    continue
                first = node.args[0] if node.args else None
                name = first.value if isinstance(first, ast.Constant) else None
                out.append((rel, fn.name, owner, f.attr, name, node.lineno))
    return out


def test_g1_every_command_to_the_body_leaves_through_the_one_gate():
    """Static: outside the link's own transport, the only code that hands a command to the link is Body._send. A
    new sender anywhere else (a tool, the reflexes, the application) fails this test. (Before this round body.py
    sent movement commands from eight places.)"""
    stray = [x for x in _senders() if not x[0].endswith("link/link.py")
             and not (x[0].endswith("body/body.py") and x[1] == "_send")]
    assert stray == [], "commands sent around Body._send:\n" + "\n".join(map(str, stray))
    gate = [x for x in _senders() if x[0].endswith("body/body.py") and x[1] == "_send"]
    assert {x[3] for x in gate} == {"command", "stream", "stop"}, gate


def test_g1_no_code_outside_the_link_encodes_a_frame():
    """Static: no brain code but the link builds protocol frames itself (codec.encode), which would be a way
    around the gate."""
    bad = []
    for path in sorted((BRAIN / "risha_brain").rglob("*.py")):
        rel = path.relative_to(BRAIN).as_posix()
        if "/virtual_mcu/" in rel or rel.endswith(("link/link.py", "link/codec.py", "link/hb_helper.py")):
            continue
        if "codec.encode(" in path.read_text(encoding="utf-8") or ".encode_frame(" in path.read_text(encoding="utf-8"):
            bad.append(rel)
    assert bad == [], bad
    from risha_brain.body import body as bmod
    assert hasattr(bmod.Body, "_send")


def test_g1_the_gate_refuses_each_movement_command_of_an_older_request_and_passes_stop_halt_and_sit(tmp_path):
    """Straight on the body: a request opened before a hold sends no lease, joint move, posture change, drive,
    velocity stream or knock afterwards; each motion call ends with "held" (code HALTED) and nothing reaches the
    link. STOP and HALT still pass, for the same old request. Changed in fix round 7 (W7.2): the old request's
    POSTURE sit is refused too (it was let through before); the safety sit is the controller's own, part of
    STOP, which still passes."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            fr = Frames(s)
            b = s.body
            out = {}
            with b.request("old"):
                b.note_hold("test: someone spoke")
                t = asyncio.get_running_loop().time()
                out["look"] = await b.look(30, 0)
                out["move_joints"] = await b.move_joints({"T1": 10.0}, duration_ms=200)
                out["posture tall"] = await b.posture("tall")
                out["go"] = await b.go(300, 0)
                out["drive_to"] = await b.drive_to(500, 0)
                moved = fr.movement_after(t)
                halt_ok = await b.halt(0xFF)
                out["posture sit"] = await b.posture("sit")
                stop = await b.stop()
            return out, moved, halt_ok, stop, b.gate_refused, b.ungated, [n for _t, n, _f in fr.log]
        finally:
            await s.close()
    out, moved, halt_ok, stop, refused, ungated, names = run_sim(main(), limit_s=120)
    for k in ("look", "move_joints", "posture tall", "go", "drive_to"):
        assert not out[k].ok and out[k].code == "HALTED" and out[k].reason.startswith("held"), (k, out[k])
    assert moved == [], moved
    assert halt_ok and stop.ok, (halt_ok, stop)
    assert not out["posture sit"].ok and out["posture sit"].reason.startswith("held"), out["posture sit"]
    assert "HALT" in names and "STOP" in names and refused >= 6 and ungated == 0


def test_g1_a_movement_command_sent_around_the_gate_is_counted(tmp_path):
    """The link reports to the body every movement command that did not come through the gate (raw protocol tests
    do this on purpose; the product never does). body.ungated stays 0 for the body's own moves."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            r = await s.body.go(100, 0)
            before = s.body.ungated
            await s.body.link.command("LEASE", mask=0x80, lease_ms=500)
            return r.ok, before, s.body.ungated
        finally:
            await s.close()
    ok, before, after = run_sim(main(), limit_s=60)
    assert ok and before == 0 and after == 1


def test_g1_guard_a_turn_nobody_interrupts_drives_the_whole_way(tmp_path):
    """Guard (passes on the old code too): with no words in between, go_to from sitting stands up and drives."""
    async def main():
        s = await robot(tmp_path)
        try:
            await sit(s)
            ByText.by_text["please do it"] = [GO_TO_VOICE, ("text", "Coming.")]
            p0 = Frames(s).pose()
            r = await s.app.hear("please do it")
            p1 = Frames(s).pose()
            return r, math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        finally:
            await s.close()
    r, mm = run_sim(main(), limit_s=120)
    assert mm > 300, (mm, r.tools)


def test_g1_guard_wait_come_here_at_rest_still_moves_after_its_own_stop(tmp_path):
    """Guard (passes on the old code too): at rest, "Wait, come here" sends the stop (a sit) and the turn is not
    restricted, so the model can still stand up and come: its own stop does not hold its own turn."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            # (the model answers after the sit is over, as a real model would)
            ByText.by_text["Wait, come here"] = [("sleep", 1.5), GO_TO_VOICE, ("text", "Coming.")]
            p0 = Frames(s).pose()
            await s.app.hear("Wait, come here")
            p1 = Frames(s).pose()
            return math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        finally:
            await s.close()
    assert run_sim(main(), limit_s=120) > 300


def test_g1_guard_after_the_model_is_lost_the_offline_replay_still_moves(tmp_path):
    """Guard (passes on the old code too): the model connection dies during "come here"; the brain stops (the safe
    sit) and answers the same words with the offline intents. That stop was this turn's own, and nobody spoke
    since, so the replay may still stand up and come."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            s.app.net_probe = _never
            ByText.by_text["come here"] = [("die",)]
            p0 = Frames(s).pose()
            r = await s.app.hear("come here")
            await asyncio.sleep(1.0)
            p1 = Frames(s).pose()
            return r.local, r.text, math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        finally:
            await s.close()
    local, text, mm = run_sim(main(), limit_s=120)
    assert local == "offline" and mm > 300, (local, text, mm)


async def _never():
    return False


# ================================================================================ W6.1 and W6.6: stand, then drive

def _between_stand_and_drive(s, words, source="voice"):
    """Make the words arrive exactly between the end of go_to's stand-up and the start of its drive."""
    body = s.body
    orig = body.drive_to
    state = {"t": None}

    async def drive_to(*a, **k):
        if state["t"] is None:
            state["t"] = asyncio.get_running_loop().time()
            asyncio.ensure_future(s.app.hear(words, source=source))
            await asyncio.sleep(0)                   # the words reach the brain before the drive starts
            await asyncio.sleep(0.01)
        return await orig(*a, **k)
    body.drive_to = drive_to
    return state


@pytest.mark.parametrize("owner,source", [(True, "voice"), (False, "voice"), (True, "remote")])
def test_w6_1_go_to_from_sitting_does_not_drive_after_words_between_stand_up_and_drive(owner, source, tmp_path):
    """The model's go_to from sitting: someone says "what's that noise?" between the stand-up and the drive. The
    drive never starts (verifier 6: it drove 1,496 mm). Owner, guest, and a remote session's request."""
    async def main():
        s = await robot(tmp_path, owner=owner)
        try:
            await sit(s)
            if source == "remote":
                s.policy.start_remote_session("the owner")
                s.policy.mark_disclosed()
            ByText.by_text["please do it"] = [GO_TO_VOICE, ("text", "Coming.")]
            fr = Frames(s)
            st = _between_stand_and_drive(s, "what's that noise?")
            p0 = fr.pose()
            t = s.app.submit("please do it", source=source)
            await settle(t)
            p1 = fr.pose()
            return fr.movement_after(st["t"]), math.hypot(p1[0] - p0[0], p1[1] - p0[1]), st["t"]
        finally:
            await s.close()
    after, mm, t = run_sim(main(), limit_s=120)
    assert t is not None, "the stand-up never ended"
    assert after == [], after
    assert mm < 5.0, mm


@pytest.mark.parametrize("mode,words", [("offline", "Risha, come here please"), ("capped", "come here"),
                                        ("offline", "تعالي هنا"), ("capped", "اشحني")])
def test_w6_6_no_model_come_here_from_sitting_does_not_drive_after_words(mode, words, tmp_path):
    """The no-model path (offline or at the spend cap) answers "come here" with go_to straight from the reflexes.
    Words between its stand-up and its drive: no drive (W6.6 was not tested by verifier 6; it had the same gap)."""
    async def main():
        s = await robot(tmp_path)
        try:
            await sit(s)
            no_model(s, mode)
            fr = Frames(s)
            st = _between_stand_and_drive(s, "what's that noise?")
            p0 = fr.pose()
            t = asyncio.ensure_future(s.app.hear(words))
            await settle(t)
            p1 = fr.pose()
            if st["t"] is None:
                return None, None, None, t.result().text
            return fr.movement_after(st["t"]), math.hypot(p1[0] - p0[0], p1[1] - p0[1]), st["t"], t.result().text
        finally:
            await s.close()
    after, mm, t, text = run_sim(main(), limit_s=120)
    assert t is not None, ("the stand-up never ended", text)
    assert after == [] and mm < 5.0, (after, mm, text)


def test_w6_1_a_stop_between_stand_up_and_drive_of_a_single_tool_call(tmp_path):
    """A single tool call from outside any turn (the owner's terminal, mcp_stdio): a stop sent from elsewhere
    between its stand-up and its drive (the model's stop tool, the stuck reflex) ends it; the drive is refused
    by the gate, not merely by the posture check, because the stop is counted."""
    async def main():
        s = await robot(tmp_path)
        try:
            await sit(s)
            fr = Frames(s)
            orig = s.body.drive_to
            seen = {}

            async def drive_to(*a, **k):
                seen["t"] = asyncio.get_running_loop().time()
                s.body.note_hold("test: someone spoke at the robot")
                return await orig(*a, **k)
            s.body.drive_to = drive_to
            r = await s.toolbox.call_tool("go_to", {"target": "voice"})
            return r, fr.movement_after(seen["t"])
        finally:
            await s.close()
    r, after = run_sim(main(), limit_s=120)
    assert r.is_error and "held" in r.text and after == [], (r.text, after)


# ================================================================================ W6.5: two utterances close together

@pytest.mark.parametrize("gap_ms", [0, 2, 10])
def test_w6_5_two_utterances_ms_apart_the_first_ones_movement_never_runs(gap_ms, tmp_path):
    """While the model's go drives, two utterances arrive gap_ms apart. The stand-in model's answer to the first
    one moves (go 40 cm); it must never run, because the second words came after it (verifier 6: it ran, 2 drive
    commands, with the stand-in model). The second turn only talks."""
    async def main():
        s = await robot(tmp_path)
        try:
            await stand(s)
            ByText.by_text["please do it"] = [("tool", "body.go", {"distance_cm": 100, "turn_deg": 0, "pace": "normal"}),
                                              ("text", "Going.")]
            ByText.by_text["what's that?"] = [("tool", "body.go", {"distance_cm": 40, "turn_deg": 0, "pace": "normal"}),
                                              ("text", "a")]
            fr = Frames(s)
            t0 = s.app.submit("please do it")
            await asyncio.sleep(1.2)
            t = asyncio.get_running_loop().time()
            a = s.app.submit("what's that?")
            if gap_ms:
                await asyncio.sleep(gap_ms / 1000)
            b = s.app.submit("هذا وش؟")
            await settle(t0, a, b)
            return [(dt, n) for dt, n in fr.movement_after(t) if n in ("WHEEL_MOVE", "WHEEL_VELOCITY", "POSTURE")], \
                [f for _x, n, f in fr.log if n == "WHEEL_MOVE" and f.get("distance_mm") == 400]
        finally:
            await s.close()
    after, first_turn_go = run_sim(main(), limit_s=120)
    assert first_turn_go == [] and after == [], (first_turn_go, after)


# ================================================================================ G3: systematic, positions and moments

KINDS = {
    "model go_to from sitting": ("sit", None, ("model", [GO_TO_VOICE])),
    "model stand, go, joy": ("sit", None, ("model", [("tool", "body.posture", {"pose": "stand"}),
                                                     ("tool", "body.go", {"distance_cm": 50, "turn_deg": 0,
                                                                          "pace": "normal"}),
                                                     ("tool", "body.express", {"name": "joy", "intensity": 1.0})])),
    "model doubt": ("stand", None, ("model", [("tool", "body.express", {"name": "doubt", "intensity": 1.0})])),
    "model go 100 cm": ("stand", None, ("model", [("tool", "body.go", {"distance_cm": 100, "turn_deg": 0,
                                                                      "pace": "normal"})])),
    "offline come here from sitting": ("sit", "offline", ("hear", "come here")),
    "capped come here from sitting": ("sit", "capped", ("hear", "come here")),
}


async def _trial(tmp_path, kind, *, k=None, delay=None, words="what's that noise?", owner=True):
    """One request of `kind`; the words come just before its k-th movement command (counted from 0) is decided, or
    `delay` seconds after it started. Returns (count of the request's movement commands,
    movement starts after the words, travel after the words in mm, the braking limit in mm)."""
    pose, mode, how = KINDS[kind]
    s = await robot(tmp_path, owner=owner)
    loop = asyncio.get_running_loop()
    try:
        await (sit(s) if pose == "sit" else stand(s))
        if mode:
            no_model(s, mode)
        fr = Frames(s)
        st = {"n": 0, "t": None, "p": None, "v": 0.0, "n_hold": None}

        async def speak():
            st["t"], st["p"] = loop.time(), fr.pose()
            for _x, n, f in reversed(fr.log):
                if n in ("WHEEL_MOVE", "WHEEL_VELOCITY"):
                    st["v"] = f.get("speed_mm_s", f.get("v_mm_s", 0))
                    break
            asyncio.ensure_future(s.app.hear(words))
            await asyncio.sleep(0)
            st["n_hold"] = getattr(s.body, "hold_count", None)

        async def hook():
            if k is not None and st["t"] is None and st["n"] == k:
                await speak()
            st["n"] += 1
        fr.before_hook = hook
        if how[0] == "model":
            ByText.by_text["please do it"] = list(how[1]) + [("text", "Done.")]
            task = s.app.submit("please do it")
        else:
            task = asyncio.ensure_future(s.app.hear(how[1]))
        if delay is not None:
            await asyncio.sleep(delay)
            await speak()
        await settle(task)
        if st["t"] is None:
            return st["n"], None, None, None
        p1 = fr.pose()
        return st["n"], fr.movement_after(st["t"], st["n_hold"]), math.hypot(p1[0] - st["p"][0], p1[1] - st["p"][1]), \
            brake_mm(st["v"]) + 5.0
    finally:
        await s.close()


@pytest.mark.parametrize("kind", list(KINDS))
def test_g3_words_just_before_every_movement_command_of_the_request(kind, tmp_path):
    """At every position of the request's sequence of movement commands (leases, renewals, joint moves, posture
    changes, drives, velocity frames): words arrive just before that command. No movement command of the request
    leaves the brain after them, and the robot travels no further than the planned-stop braking distance + 5 mm."""
    n, *_ = run_sim(_trial(tmp_path, kind, k=10 ** 9), limit_s=200)
    assert n > 0
    fails = []
    for k in range(n):
        _n, after, mm, limit = run_sim(_trial(tmp_path, kind, k=k), limit_s=200)
        if after is None:
            break
        if after or mm > limit:
            fails.append((k, after[:3], round(mm, 1), round(limit, 1)))
    assert fails == [], f"{len(fails)} of {n} positions: {fails[:5]}"


def test_g3_words_at_seeded_random_moments(tmp_path):
    """120 seeded random moments over the kinds above, owner and guest, ordinary words, off-list stop words, a
    listed stop word, Arabic, an empty and a 5,000-character utterance. (The full run of 2,000 and more moments is
    in SOFTWARE.md, "After verification, round 6".)"""
    rng = random.Random(6)
    words = ["what's that noise?", "Not one more inch", "حاسبي", "استناي", "Risha?!", "", "x" * 5000, "stop",
             "Did you feed the cat?"]
    fails = []
    for i in range(120):
        kind = rng.choice(list(KINDS))
        delay = rng.uniform(0.0, 3.5)
        w = rng.choice(words)
        owner = rng.random() < 0.6
        _n, after, mm, limit = run_sim(_trial(tmp_path, kind, delay=delay, words=w, owner=owner), limit_s=200)
        if after is not None and (after or mm > limit):
            fails.append((kind, round(delay, 3), w[:20], after[:3], round(mm, 1), round(limit, 1)))
    assert fails == [], fails[:5]


@pytest.mark.parametrize("kind", ["model go_to from sitting", "offline come here from sitting"])
def test_g3_go_to_from_sitting_at_natural_timing_around_the_end_of_the_stand_up(kind, tmp_path):
    """No hook in the brain: the words come 780 to 879 ms after the stand-up command, in 1 ms steps (100 moments;
    the end of the stand-up and the start of the drive lie in this range). The drive never starts after them."""
    async def one(ms):
        pose, mode, how = KINDS[kind]
        s = await robot(tmp_path)
        loop = asyncio.get_running_loop()
        try:
            await sit(s)
            if mode:
                no_model(s, mode)
            fr = Frames(s)
            if how[0] == "model":
                ByText.by_text["please do it"] = list(how[1]) + [("text", "Done.")]
                task = s.app.submit("please do it")
            else:
                task = asyncio.ensure_future(s.app.hear(how[1]))
            while not any(n == "POSTURE" and f.get("pose") == 1 for _x, n, f in fr.log):
                await asyncio.sleep(0.001)
            t_stand = next(x for x, n, f in fr.log if n == "POSTURE" and f.get("pose") == 1)
            await asyncio.sleep(max(0.0, t_stand + ms / 1000 - loop.time()))
            t, p0 = loop.time(), fr.pose()
            asyncio.ensure_future(s.app.hear("what's that noise?"))
            await settle(task)
            p1 = fr.pose()
            drive = next((x - t_stand for x, n, f in fr.log if n == "WHEEL_VELOCITY"), None)
            return fr.movement_after(t), math.hypot(p1[0] - p0[0], p1[1] - p0[1]), drive
        finally:
            await s.close()
    fails, drives = [], []
    for ms in range(780, 880):
        after, mm, drive = run_sim(one(ms), limit_s=200)
        if drive is not None:
            drives.append(round(drive * 1000))
        if after or mm > 32.0:
            fails.append((ms, after[:3], round(mm, 1)))
    assert fails == [], fails[:5]
