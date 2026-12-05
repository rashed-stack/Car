"""Round 4, fix round 5: the findings of the fifth independent check (persona/evals/round4/SOFTWARE-verdicts-5.md).

  W5.1 a gesture (express) or a clip (play) of several steps ends at the hold: no step is sent after a stop or a
       halt, also when the hold comes during a pause step or between two steps, and the tool no longer reports
       the gesture as shown.
  W5.2 the hold at the start of speech belongs to the spoken words: a typed message that arrives first sees it
       but does not use it up, so the spoken "Wait, ..." that follows is still judged "active".
  W5.4 the [state] line says "in hands yes/no" for a person holding the robot, so "held" means only the hold on
       speech; the note in every prompt says what "in hands" means.
  W5.5 a few everyday stop forms added (don't budge, that's far enough, hang about alone, o2fi, خلاص يا بنت خلاص);
       a hyphen joins two words into one (wait-list is not wait).
  W5.6 after a call word a semicolon does not end the clause ("Ring 999; then try 112").
  W5.7 the stop table no longer says that a doubled letter is read as one.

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

MOVES = {"WHEEL_MOVE", "WHEEL_VELOCITY", "JOINT_MOVE", "POSTURE", "KNOCK", "TAP"}
DOUBT = ("tool", "body.express", {"name": "doubt", "intensity": 1.0})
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


def log_commands(s):
    """Every command the brain sends to the controller, with the time it was sent."""
    log = []
    link = s.body.link
    oc, ost = link.command, link.stop

    async def cmd(name, **f):
        log.append((time.perf_counter(), name))
        return await oc(name, **f)

    async def stp(*a, **k):
        log.append((time.perf_counter(), "STOP"))
        return await ost(*a, **k)
    link.command, link.stop = cmd, stp
    return log


async def _settle(t1, t=10):
    try:
        await asyncio.wait_for(t1, t)
    except Exception:  # noqa: BLE001
        pass


# =============================================================================== W5.1: a gesture ends at the hold

@pytest.mark.parametrize("delay_s", [1.0, 1.1, 1.25])
def test_w5_1_a_gesture_sends_no_step_after_the_hold(delay_s, tmp_path):
    """The model plays 'doubt' (a move of 500 ms, an 800 ms pause, a move back). Someone speaks in the pause
    (1.0, 1.1 or 1.25 s after the first step was sent). No step of the gesture is sent after the hold,
    and the tool does not say the gesture was shown. (Verifier 5: in 8 of 14 moments a step was sent after.)"""
    async def main():
        s = await stack(tmp_path, [[DOUBT, ("text", "Hm.")], [("text", "Nothing.")]], owner=True)
        try:
            await s.body.posture("stand", owner_asked=True, driver="owner")
            await asyncio.sleep(0.3)
            log = log_commands(s)
            t1 = s.app.submit("show me doubt")
            for _ in range(200):                  # wait until the gesture's first step was sent
                if any(n == "JOINT_MOVE" for _t, n in log):
                    break
                await asyncio.sleep(0.01)
            await asyncio.sleep(delay_s)
            t_hold = time.perf_counter()
            await s.app.hear("what's that?")
            await _settle(t1)
            await asyncio.sleep(1.5)
            ends = [e["text"] for e in s.app.events if e["kind"] == "tool_end" and e["name"] == "body.express"]
            holds = [e for e in s.app.events if e["kind"] == "hold"]
            return [n for t, n in log if t > t_hold and n in MOVES], ends, holds
        finally:
            await s.close()
    after, ends, holds = run(main())
    assert holds, "the gesture was not seen as active"
    assert after == [], f"sent after the hold: {after}"
    assert not any(e.startswith("Showed doubt") for e in ends), ends     # (an interrupted turn may end no tool)


def test_w5_1_a_halt_during_the_pause_ends_the_gesture_at_once(tmp_path):
    """Straight on the gesture engine: a HALT in the pause step ends the gesture there (code HALTED), within a
    short time and without the move back."""
    async def main():
        s = await stack(tmp_path, owner=True)
        try:
            log = log_commands(s)
            task = asyncio.ensure_future(s.toolbox.gestures.express("doubt", 1.0))
            await asyncio.sleep(0.8)                         # the first move (500 ms) is over; in the pause
            t_halt = time.perf_counter()
            await s.body.halt(0xFF)
            r, _shown = await asyncio.wait_for(task, 5)
            return r, time.perf_counter() - t_halt, [n for t, n in log if t > t_halt and n in MOVES]
        finally:
            await s.close()
    r, took, after = run(main())
    assert not r.ok and r.code == "HALTED", (r.ok, r.code, r.reason)
    assert after == []
    assert took < 0.3, took


def test_w5_1_a_stop_word_during_a_gesture_ends_it(tmp_path):
    """A stop word while the model's gesture plays: the full stop is sent and no step of the gesture after it
    (verifier 5: two of the twenty were after a listed stop word)."""
    async def main():
        s = await stack(tmp_path, [[DOUBT, ("text", "Hm.")]], owner=True)
        try:
            await s.body.posture("stand", owner_asked=True, driver="owner")
            await asyncio.sleep(0.3)
            log = log_commands(s)
            t1 = s.app.submit("show me doubt")
            for _ in range(200):                  # wait until the gesture's first step was sent
                if any(n == "JOINT_MOVE" for _t, n in log):
                    break
                await asyncio.sleep(0.01)
            await asyncio.sleep(1.1)              # in the pause step
            t_stop = time.perf_counter()
            await s.app.hear("استني شوي")
            await _settle(t1)
            await asyncio.sleep(1.5)
            return [n for t, n in log if t > t_stop and n in MOVES - {"POSTURE"}], [n for t, n in log if t > t_stop]
        finally:
            await s.close()
    after, all_after = run(main())
    assert "STOP" in all_after
    assert after == [], after


def _halt_after_first_step(s):
    """The hold lands exactly between two steps: right after the first step of a gesture or clip has ended,
    before the next one starts (the gap verifier 5 found; its timing on a real machine is a matter of chance,
    so it is made certain here)."""
    body = s.body
    orig = body.move_joints
    state = {"n": 0}

    async def move_joints(*a, **k):
        r = await orig(*a, **k)
        state["n"] += 1
        if state["n"] == 1:
            await body.halt(0xFF)
            state["t"] = time.perf_counter()
        return r
    body.move_joints = move_joints
    return state


@pytest.mark.parametrize("what", ["express", "clip"])
def test_w5_1_a_halt_between_two_steps_ends_the_gesture_or_clip(what, tmp_path):
    """play_clip has the same shape as express. A halt that comes after one step has ended and before the next
    has begun ends the whole gesture or clip: no later step is sent, and the result is not 'done'."""
    async def main():
        s = await stack(tmp_path, owner=True)
        try:
            g = s.toolbox.gestures
            clip = g.check_clip({"version": 1, "frames": [{"t_ms": 0, "joints": {"H1": 5 / 90}},
                                                          {"t_ms": 600, "joints": {"H1": 10 / 90}},
                                                          {"t_ms": 1200, "joints": {"H1": 0.0}}]})
            log = log_commands(s)
            state = _halt_after_first_step(s)
            if what == "express":
                r, _shown = await asyncio.wait_for(g.express("sorry", 1.0), 5)
            else:
                r = await asyncio.wait_for(g.play_clip(clip), 5)
            return r, [n for t, n in log if t > state["t"] and n in MOVES]
        finally:
            await s.close()
    r, after = run(main())
    assert after == [], after
    assert not r.ok and r.code == "HALTED", (r.ok, r.code, r.reason)


def test_w5_1_the_halt_mark_counts_stops_and_halts_by_resource(tmp_path):
    """Body.halted_since: a stop counts for every resource; a halt counts only for the resources it covered."""
    async def main():
        s = await stack(tmp_path, owner=True)
        try:
            b = s.body
            m0 = b.halt_mark()
            none = b.halted_since(m0, 0xFF)
            await b.halt(0b100011)                       # N1, N2, T1
            head_only = b.halted_since(m0, 0b011100)     # H1, H2, H3: not covered
            neck = b.halted_since(m0, 0b000001)
            m1 = b.halt_mark()
            await b.stop()
            return none, head_only, neck, b.halted_since(m1, 0b011100)
        finally:
            await s.close()
    assert run(main()) == (False, False, True, True)


def test_w5_1_guard_a_gesture_with_no_hold_is_shown_whole(tmp_path):
    """Guard (passes before and after): with nobody speaking, 'doubt' plays all its steps and is reported shown."""
    async def main():
        s = await stack(tmp_path, owner=True)
        try:
            log = log_commands(s)
            r, _shown = await s.toolbox.gestures.express("doubt", 1.0)
            return r, sum(1 for _t, n in log if n == "JOINT_MOVE")
        finally:
            await s.close()
    r, moves = run(main())
    assert r.ok and moves == 2, (r.reason, moves)


# =============================================================================== W5.2: the early hold is not used up

def test_w5_2_a_typed_message_does_not_use_up_the_hold_at_the_start_of_speech(tmp_path):
    """Speech begins while the robot drives (held); a typed message arrives before the spoken words. The spoken
    'Wait, what is that on the floor?' is still judged active: the stop restricts its turn, and the stand-in
    model's posture and drive are refused (verifier 5: the robot stood up and drove 30 cm)."""
    async def main():
        s = await stack(tmp_path, [[GO, ("text", "Going.")], [("text", "Pasta.")],
                                   [("tool", "body.posture", {"pose": "stand"}),
                                    ("tool", "body.go", {"distance_cm": 30, "turn_deg": 0, "pace": "normal"}),
                                    ("text", "ok")]], owner=True)
        try:
            await s.body.posture("stand", owner_asked=True, driver="owner")
            t1 = s.app.submit("Go forward one metre")
            await asyncio.sleep(1.0)
            await s.app.person_started_speaking()
            await s.app.hear("what's for dinner", source="typed")
            x_said = s.body.state.x_mm
            await s.app.hear("Wait, what is that on the floor?")
            await _settle(t1)
            await asyncio.sleep(1.5)
            plans = [e for e in s.app.events if e["kind"] == "turn_plan"]
            return plans, x_said, s.body.state.x_mm, s.body.state.posture
        finally:
            await s.close()
    plans, x_said, x_end, posture = run(main())
    typed, spoken = plans[-2], plans[-1]
    assert typed["active"] and not typed["stop"], typed
    assert spoken["active"] and spoken["stop"] and spoken["restrict"], spoken
    assert abs(x_end - x_said) < 20, x_end - x_said
    assert posture == "sit", posture


def test_w5_2_guard_spoken_words_use_up_the_early_hold(tmp_path):
    """Guard (passes before and after): the spoken words after the start of speech use the hold up; the next
    utterance, with the body at rest, is not held."""
    async def main():
        s = await stack(tmp_path, [[GO, ("text", "Going.")], [("text", "The fridge.")], [("text", "Yes.")]],
                        owner=True)
        try:
            await s.body.posture("stand", owner_asked=True, driver="owner")
            t1 = s.app.submit("Go forward one metre")
            await asyncio.sleep(1.0)
            await s.app.person_started_speaking()
            await s.app.hear("what's that noise?")
            await _settle(t1)
            await asyncio.sleep(1.0)
            await s.app.hear("is it lunch time?")
            return [e["active"] for e in s.app.events if e["kind"] == "turn_plan"]
        finally:
            await s.close()
    assert run(main())[-2:] == [True, False]


# =============================================================================== W5.4: "in hands", not "held"

def test_w5_4_the_state_line_says_in_hands_and_held_means_only_the_hold(tmp_path):
    async def main():
        s = await stack(tmp_path, owner=True)
        try:
            await asyncio.sleep(0.3)
            return s.app.state_block()
        finally:
            await s.close()
    line = run(main())
    fields = [f.strip() for f in line.split("|")]
    assert "in hands no" in fields, line
    assert not any(f.startswith("held") for f in fields), line


def test_w5_4_the_prompt_note_explains_in_hands():
    from risha_brain.app.persona import STATE_NOTE
    assert "\"in hands yes\"" in STATE_NOTE and "held because someone spoke" in STATE_NOTE


# =============================================================================== W5.5: the list

@pytest.mark.parametrize("text", ["Don't budge!", "dont budge risha", "That's far enough!", "Hang about!",
                                  "Risha, hang about", "o2fi", "o2fu ya risha", "خلاص يا بنت خلاص"])
def test_w5_5_added_everyday_forms_are_pure_stops(text):
    d = defaults()
    assert has_stop_word(text, d) and is_stop_only(text, d), text


@pytest.mark.parametrize("text", ["Put me on the wait-list", "wait-list", "Where is the stop-watch?"])
def test_w5_5_a_hyphen_joins_two_words_into_one(text):
    assert not has_stop_word(text, defaults()), text


@pytest.mark.parametrize("text", ["I'll hang about at the shops", "Is that far enough?", "يا بنت لا تنسين الشنطة؟"])
def test_w5_5_guard_the_new_forms_do_not_stop_ordinary_sentences(text):
    """Guard (passes before and after): the added forms stop only as listed (hang about only alone)."""
    assert not has_stop_word(text, defaults()), text


@pytest.mark.parametrize("text", ["s-t-o-p", "Stop - stop", "wait!", "Hang on"])
def test_w5_5_guard_spelled_and_spaced_stops_still_stop(text):
    """Guard (passes before and after): letters spelled with hyphens, and stop words around a free-standing dash."""
    assert has_stop_word(text, defaults()), text


def test_w5_5_the_table_lists_what_was_added_and_not_added():
    from risha_brain.app import stop_words
    data = json.loads(stop_words._STEMS_FILE.read_text(encoding="utf-8"))
    assert data["added_in_fix_round_5"] and data["not_added_in_fix_round_5"] and data["changed_in_fix_round_5"]


# =============================================================================== W5.6, W5.7

@pytest.mark.parametrize("text,keep", [("Ring 999; then try 112", "112"), ("اتصل على 997؛ ثم 999", "999"),
                                       ("Call 999; or 112.", "112")])
def test_w5_6_a_semicolon_does_not_end_the_call_clause(text, keep):
    out = speakable(text)
    assert out.count(keep) >= 1 and "hundred" not in out and "مئة" not in out and "مائة" not in out, out


def test_w5_6_guard_a_full_stop_still_ends_the_clause_and_counts_stay_words():
    """Guard (passes before and after)."""
    assert "twenty" in speakable("Call 999. I have 20 apples.")
    assert "five minutes" in speakable("I'll call you in 5 minutes")


def test_w5_7_the_stop_table_does_not_say_doubled_letters_are_folded():
    from risha_brain.app import stop_words
    data = json.loads(stop_words._STEMS_FILE.read_text(encoding="utf-8"))
    about = data["english_misspellings_about"]
    assert "every repeated letter is also tried as one" not in about and "read as written" in about
