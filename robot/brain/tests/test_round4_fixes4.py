"""Round 4, fix round 4: the stop reflex redesigned (persona/evals/round4/STOP_DESIGN.md).

  R1  hold on speech: any utterance that reaches the brain while the body is active holds it (protocol HALT, no
      sit) before any model call, whatever the words; background work is cancelled; movement calls still
      pending from the turn in flight are dropped; the same hold runs when the voice part reports that speech
      began (RishaApp.person_started_speaking, used by the console, the demo and the viewer's /say).
  R2  a stop word still sends the full stop; the turn is restricted only when the body was active.
  R3  in a restricted turn only the tools that move the body are refused; every tool is declared.
  R4  the stop list keeps only words whose everyday meaning is "stop moving" or "wait".
  R6  the model is told what the brain did (a [state] note, the same for every bundle).
  W4.5 the first offline answer says once what still works, also when it reports an edge.
  W4.6 the Arabic distance sentence names the unit (سنتيمتر).
  W4.7 after a call word, every number of the clause stays as digits, whatever joins them.

Every test here fails on the code as it was before this fix round, except the guards named in their docstring.
"""
import asyncio
import json
import time
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from fake_client import FakeClient  # noqa: E402

from risha_brain.app.config import load_config  # noqa: E402
from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.app.stop_words import has_stop_word, is_stop_only  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402
from risha_brain.voice.numbers import speakable  # noqa: E402

GO = ("tool", "body.go", {"distance_cm": 100, "turn_deg": 0, "pace": "normal"})


async def stack(tmp_path, scripts=(), **kw):
    FakeClient.scripts = list(scripts)
    FakeClient.instances = []
    FakeClient.connect_fails = False
    ref = [None]
    s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "nopersona"),
                         tts=ConsoleTTS(out=lambda _x: None, simulate_time=False),
                         client_factory=FakeClient.factory(ref), time_of_day="10:30", connect_model=False, **kw)
    ref[0] = s.app
    await s.app.start()
    return s


def run(coro, t=120):
    return asyncio.run(asyncio.wait_for(coro, t))


def defaults():
    return load_config(skills_dirs=[]).defaults


def kinds(s):
    return [e["kind"] for e in s.app.events]


async def _never():
    return False


async def _driving(s):
    await s.body.posture("stand", owner_asked=True, driver="owner")
    t1 = s.app.submit("Go forward one metre")
    await asyncio.sleep(1.0)
    return t1


async def _settle(t1):
    try:
        await asyncio.wait_for(t1, 10)
    except Exception:  # noqa: BLE001
        pass


# =============================================================================== R1: hold on speech

@pytest.mark.parametrize("text", ["what's that noise?", "ريشة شو هذا؟", "x", "", "a" * 5000, "Fair enough"])
def test_r1_any_utterance_while_driving_holds_the_body_before_the_model(text, tmp_path):
    """The robot drives 1 m; any words (no stop word among them) reach the brain. The body is held at once,
    before the model is asked; the stand-in model only talks, so the robot ends where it was held."""
    async def main():
        s = await stack(tmp_path, [[GO, ("text", "Going.")], [("text", "Just the fridge.")]], owner=True)
        try:
            t1 = await _driving(s)
            x_said = s.body.state.x_mm
            await s.app.hear(text)
            await _settle(t1)
            await asyncio.sleep(1.5)
            return kinds(s), x_said, s.body.state.x_mm
        finally:
            await s.close()
    k, x_said, x_end = run(main())
    assert "hold" in k, k
    assert "local_stop" not in k
    assert x_end - x_said < 30, f"moved {x_end - x_said:.0f} mm after {text[:20]!r}"


def test_r1_the_hold_comes_before_the_model_turn_and_tells_the_model_what_was_interrupted(tmp_path):
    async def main():
        s = await stack(tmp_path, [[GO, ("text", "Going.")], [("text", "Just the fridge.")]], owner=True)
        try:
            t1 = await _driving(s)
            await s.app.hear("what's that noise?")
            await _settle(t1)
            return kinds(s), FakeClient.instances[0].prompts
        finally:
            await s.close()
    k, prompts = run(main())
    hold = k.index("hold")
    assert hold < len(k) - 1 - k[::-1].index("turn_start")
    line = prompts[-1].split("\n")[0]
    assert "held because someone spoke, was doing: go 100" in line, line


def test_r1_speech_beginning_holds_and_a_pending_move_of_the_running_turn_is_dropped(tmp_path):
    """The voice part reports that speech began (before the words are known). The running drive is held, and
    the next movement call of the same model turn, which arrives after the hold, is dropped: it never runs."""
    async def main():
        s = await stack(tmp_path, [[GO, GO, ("text", "Going.")]], owner=True)
        try:
            t1 = await _driving(s)
            x_said = s.body.state.x_mm
            await s.app.person_started_speaking()
            await _settle(t1)
            await asyncio.sleep(1.0)
            return kinds(s), [e for e in s.app.events if e["kind"] == "hold"], x_said, s.body.state.x_mm
        finally:
            await s.close()
    k, holds, x_said, x_end = run(main())
    assert holds and holds[0]["why"] == "speech began" and holds[0]["doing"], holds
    assert "tool_dropped" in k, k
    assert x_end - x_said < 30, x_end - x_said


def test_r1_through_the_simulated_voice_path_the_viewers_say_holds_the_body(tmp_path):
    """The viewer's /say stands in for the voice pipeline: it reports that speech began, then submits the words."""
    from test_app_demo import http
    from risha_brain.demo.server import DemoServer, Recorder

    async def main():
        s = await stack(tmp_path, [[GO, ("text", "Going.")], [("text", "It's sunny.")]], owner=True)
        demo = DemoServer(s, port=0, recorder=Recorder())
        s._demo = demo
        port = await demo.start()
        try:
            t1 = await _driving(s)
            x_said = s.body.state.x_mm
            st, _ = await http(port, "POST", "/say", {"text": "what's the weather like?"}, token=demo.token)
            await _settle(t1)
            for _ in range(300):
                if kinds(s).count("turn_end") >= 2:
                    break
                await asyncio.sleep(0.02)
            await asyncio.sleep(0.5)
            return st, [e for e in s.app.events if e["kind"] == "hold"], x_said, s.body.state.x_mm
        finally:
            await demo.close()
            await s.close()
    st, holds, x_said, x_end = run(main())
    assert st.endswith("200 OK")
    assert holds and holds[0]["why"] == "speech began", holds
    assert x_end - x_said < 30, x_end - x_said


def test_r1_a_background_task_is_cancelled_when_someone_speaks(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("text", "Hello.")]], owner=True)
        try:
            s.app._bg = asyncio.create_task(asyncio.sleep(100))
            await s.app.hear("hello there")
            await asyncio.sleep(0.1)
            return s.app._bg.cancelled() or s.app._bg.done(), kinds(s)
        finally:
            await s.close()
    done, k = run(main())
    assert done and "hold" in k


def test_r1_guard_at_rest_nothing_is_held(tmp_path):
    """Guard (true before and after): at rest an ordinary question is not held and the model is asked."""
    async def main():
        s = await stack(tmp_path, [[("text", "Two o'clock.")]], owner=True)
        try:
            r = await s.app.hear("What time is it?")
            return r, kinds(s), len(FakeClient.instances[0].prompts)
        finally:
            await s.close()
    r, k, n = run(main())
    assert "hold" not in k and n == 1 and "Two" in r.text


# =============================================================================== R2: stop words

def test_r2_a_stop_word_at_rest_sends_the_stop_but_does_not_restrict_the_turn(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("tool", "body.posture", {"pose": "stand"}),
                                    ("tool", "body.go", {"distance_cm": 20, "turn_deg": 0, "pace": "normal"}),
                                    ("text", "Coming.")]], owner=True)
        try:
            s.body.devices.microphones.set_voice(30, 0.6)
            await s.app.hear("Wait, come here")
            await asyncio.sleep(0.3)
            ends = [e for e in s.app.events if e["kind"] == "tool_end" and e["name"] == "body.go"]
            plans = [e for e in s.app.events if e["kind"] == "turn_plan"]
            return kinds(s), ends, plans, FakeClient.instances[0].prompts
        finally:
            await s.close()
    k, ends, plans, prompts = run(main())
    assert "local_stop" in k
    assert ends and not ends[0]["is_error"], ends
    assert plans[0]["restrict"] is False and plans[0]["stop"] is True
    assert "stop word heard at rest; stop sent, nothing was moving" in prompts[0].split("\n")[0]


def test_r2_guard_a_stop_word_while_driving_restricts_the_turn(tmp_path):
    """Guard (true before and after): the stop word while the body moves; the model's move is refused."""
    async def main():
        s = await stack(tmp_path, [[GO, ("text", "Going.")], [GO, ("text", "OK.")]], owner=True)
        try:
            t1 = await _driving(s)
            await s.app.hear("Wait, keep going")
            x = s.body.state.x_mm
            await _settle(t1)
            await asyncio.sleep(2)
            return kinds(s), x, s.body.state.x_mm
        finally:
            await s.close()
    k, x, x_end = run(main())
    assert "local_stop" in k and x_end - x < 30


# =============================================================================== R3: every tool is declared

def test_r3_every_registered_tool_is_declared_and_only_moving_tools_are_refused(tmp_path):
    from risha_brain.app.session import product_tool_defs
    from risha_brain import tool_motion as tm

    async def main():
        s = await stack(tmp_path, owner=True)
        try:
            defs = product_tool_defs(s.app.config.defaults)
            pol = s.app.policy
            pol.stop_hold = True
            out = []
            for server, items in defs.items():
                for name, _d, _sch in items:
                    full = f"mcp__{server}__{name}"
                    args = {"pose": "stand"} if name == "posture" else {}
                    out.append((full, tm.declaration(full), tm.moves_body(full, args),
                                pol.decide(full, args).rule == "stop_hold"))
            sit = pol.decide("mcp__body__posture", {"pose": "sit"}).rule
            pol.stop_hold = False
            return out, sit
        finally:
            await s.close()
    rows, sit = run(main())
    assert len(rows) >= 20
    undeclared = [r[0] for r in rows if r[1] is None]
    assert not undeclared, undeclared
    for full, _dec, moves, refused in rows:
        if full.endswith("__stop"):
            assert not refused
        else:
            assert refused == moves, (full, moves, refused)
    assert sit != "stop_hold"
    names = {r[0]: r[2] for r in rows}
    assert names["mcp__body__go"] and names["mcp__body__look"] and names["mcp__mind__delegate"]
    assert not names["mcp__memory__remember"] and not names["mcp__body__places"] and not names["mcp__body__see"]


def test_r3_an_undeclared_tool_counts_as_moving_and_connectors_do_not():
    from risha_brain import tool_motion as tm
    assert tm.moves_body("Bash") and tm.moves_body("Write") and tm.moves_body("mcp__body__a_new_tool")
    assert tm.moves_body("mcp__mind__a_new_tool")
    assert not tm.moves_body("mcp__home__lights_on") and not tm.moves_body("mcp__timers__set")
    assert tm.refused_after_stop("mcp__body__go", {}) and not tm.refused_after_stop("mcp__body__stop", {})
    assert not tm.refused_after_stop("mcp__body__posture", {"pose": "sit"})
    assert tm.refused_after_stop("mcp__body__posture", {"pose": "stand"})
    assert tm.motion_label("mcp__body__go_to", {"place": "kitchen"}) == "go_to kitchen"


# =============================================================================== R4: an honest list

@pytest.mark.parametrize("text", ["pause", "Pause the music", "abort", "brake", "bass", "bs", "stoop", "sstop",
                                  "كافي", "الأكل كافي", "بطل", "يا بطل", "Fair enough", "We have enough milk",
                                  "ألبس الجاكيت", "خلص الحليب", "بس الأكل بارد", "khalas, what time is it?",
                                  "هدي اللعب", "تتوقف", "cease"])
def test_r4_removed_or_narrowed_entries_no_longer_stop_by_the_list(text):
    assert not has_stop_word(text, defaults()), text


@pytest.mark.parametrize("text", ["Don't you move, Risha!", "dont you move", "stay right where you are",
                                  "Stay where you're at", "don't you dare move", "not another step",
                                  "don't take another step", "no further", "don't you go anywhere",
                                  "تريض", "esta2na", "intadhiri"])
def test_r4_added_everyday_forms_stop(text):
    d = defaults()
    assert has_stop_word(text, d), text


def test_r4_guard_alone_only_entries_still_stop_when_said_alone():
    """Guard (true before and after): the entries that now count only alone still stop, as pure stops, alone."""
    d = defaults()
    for t in ("بس", "خلاص يا ريشة", "مكانك", "khalas", "Enough!", "كفاية", "يكفي", "ستووب"):
        assert has_stop_word(t, d) and is_stop_only(t, d), t


@pytest.mark.parametrize("text", ["قلت لك خلاص", "قلت لك بس", "قلت لك كفاية", "enough already",
                                  "Risha, enough already", "خلكم مكانكم", "خليكوا مكانكم يا ريشة"])
def test_r4_added_forms_said_alone_are_pure_stops(text):
    assert is_stop_only(text, defaults()), text


def test_r4_enough_already_inside_a_sentence_is_no_stop():
    assert not has_stop_word("We have enough already", defaults())


def test_r4_whole_words_only():
    d = defaults()
    assert has_stop_word("بس", d) and not has_stop_word("ألبس", d) and not has_stop_word("لبس", d)
    assert has_stop_word("وقف", d) and has_stop_word("فوقف", d)
    assert not has_stop_word("مبسوط", d)


def test_r4_the_removed_entries_are_recorded_with_a_reason():
    from risha_brain.paths import load_data
    stems = load_data("stop_stems.json")
    removed = stems["removed_in_fix_round_4"]
    text = json.dumps(removed, ensure_ascii=False)
    for w in ("pause", "abort", "brake", "كافي", "بطل", "هد"):
        assert w in text, w
    assert "enough" not in [x.lower() for x in load_config(skills_dirs=[]).defaults["local_stop_words"]]


# =============================================================================== R6: the model is told the truth

def test_r6_the_state_note_is_in_every_composed_prompt():
    from risha_brain.app.persona import STATE_NOTE
    assert "held because someone spoke" in STATE_NOTE and "stopped by a stop word" in STATE_NOTE
    assert "the body will not move this turn" in STATE_NOTE


def test_r6_the_state_field_for_each_plan():
    from risha_brain.app.hold import hold_field, plan_turn
    d = defaults()
    assert hold_field(plan_turn("what's that?", True, d, ["go 100"])) == "held because someone spoke, was doing: go 100"
    assert hold_field(plan_turn("stop", False, d)) == "stop word heard at rest; stop sent, nothing was moving"
    assert hold_field(plan_turn("wait, what?", True, d, ["go_to kitchen"])).startswith(
        "stopped by a stop word, was doing: go_to kitchen")
    assert hold_field(plan_turn("hello", False, d)) is None


def test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast():
    """The decision (plan_turn: the list check and the hold rule) on 5,000 characters stays under 5 ms."""
    from risha_brain.app.hold import plan_turn
    from risha_brain.app import stop_words as sw
    d = defaults()
    for c in ("كيف حالك اليوم يا صديقي " * 220, "hello world " * 420, "خلااااااص ستوووووب " * 270):
        c = c[:5000]
        best = 1e9
        for _ in range(10):
            sw._cands.cache_clear()
            t0 = time.perf_counter()
            plan_turn(c, True, d, ["go 100"])
            best = min(best, (time.perf_counter() - t0) * 1000)
        assert best < 5.0, best


# =============================================================================== W4.5, W4.6: offline sentences

def test_w4_5_the_first_offline_answer_says_what_still_works_even_with_an_edge(tmp_path):
    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            s.app.online = False
            s.app.net_probe = _never
            await s.body.posture("stand", owner_asked=True, driver="owner")
            s.body.devices.microphones.set_voice(0, 1.9)
            r = await s.app.hear("Come here")
            return r.text
        finally:
            await s.close()
    text = run(go())
    assert "edge" in text and "still work" in text and "offline" in text, text
    assert len(text.split()) <= 15, text


def test_w4_6_the_arabic_distance_sentence_names_the_unit():
    from risha_brain.reflex import NO_MODEL_TEXT
    ar = NO_MODEL_TEXT["ar"]
    for key in ("short", "short_offline"):
        assert "سنتيمتر" in ar[key] and "{cm}" in ar[key], (key, ar[key])


# =============================================================================== W4.7: numbers to call

@pytest.mark.parametrize("text", ["Phone 999 then 112", "Call 999, and 112 if busy",
                                  "اتصل على 997 ثم 999", "اتصل على 997، 999", "Call 911 and then 112"])
def test_w4_7_every_number_after_a_call_word_stays_digits(text):
    out = speakable(text)
    for n in ("999", "112", "997", "911"):
        if n in text:
            assert n in out, (text, out)


@pytest.mark.parametrize("text,want", [("I'll call you in 5 minutes.", "five minutes"),
                                       ("Call mum, she has 3 cats", "three cats"),
                                       ("اتصلي بعد 10 دقائق", "عشر دقائق")])
def test_w4_7_guard_durations_and_counts_after_a_call_word_still_read_as_words(text, want):
    """Guard (true before and after): a time or a small count after a call word is still read as words."""
    assert want in speakable(text), speakable(text)


# =============================================================================== the spend warning

@pytest.mark.parametrize("step", [1.5, 2.0, 7.0])
def test_guard_a_warning_past_the_cap_never_says_more_than_100_percent(step, tmp_path):
    """Guard (true before and after, W3.8 fixed it): a warning given after the cap was passed in one step."""
    import re

    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            sp = s.app.policy.spend
            sp.add(sp.cap_usd * step, "test")
            await s.app.speech_done()
            return [e["text"] for e in s.app.events if e["kind"] == "speech" and "model budget" in e["text"]]
        finally:
            await s.close()
    said = run(go())
    for t in said:
        for p in re.findall(r"(\d+) percent", t):
            assert int(p) <= 100, t


def test_r1_a_move_asked_just_before_the_hold_is_dropped_while_the_thinking_pose_ends(tmp_path):
    """Found by the drive measurement of this round: the model's go was already on its way (the thinking pose
    was ending) when someone spoke; it must be dropped, not run after the hold."""
    async def main():
        s = await stack(tmp_path, [[GO, ("text", "Going.")]], owner=True)
        try:
            await s.body.posture("stand", owner_asked=True, driver="owner")
            t1 = s.app.submit("Go forward one metre")
            for _ in range(200):
                k = kinds(s)
                if "tool_use" in k:
                    break
                await asyncio.sleep(0.005)
            assert "tool_start" not in kinds(s)
            x0 = s.body.state.x_mm
            await s.app.person_started_speaking()
            await _settle(t1)
            await asyncio.sleep(0.5)
            return kinds(s), x0, s.body.state.x_mm
        finally:
            await s.close()
    k, x0, x_end = run(main())
    assert "hold" in k and "tool_dropped" in k, k
    assert x_end - x0 < 30, x_end - x0
