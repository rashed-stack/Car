"""Round 4, fix round 4 (evals/round4/STOP_DESIGN.md), evaluation side.

  R5  the evaluation follows the brain's path: a turn may declare "body_active"; with no declaration it counts
      as active when the turn before started a movement and no stop came after it; the hold is recorded as the
      brain's (a "hold" call by the brain, "BRAIN HOLD" in the transcript); the evaluation and the product take
      the same decision and write the same [state] line for the same state.
  R3  the evaluation's connectors are declared as not moving the body.
  R6  every bundle's composed prompt carries the same [state] note.

No model calls: the scripted stand-in of test_round4_harness replaces the Agent SDK client. Every test here
fails on the code as it was before this fix round.
"""
import asyncio
import json
import sys
import warnings
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_round4_harness import BUNDLES, FakeSDK, play, run_async, scenario  # noqa: E402

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

BRAIN_TESTS = Path(__file__).resolve().parents[2] / "brain" / "tests"
GO20 = ("tool", "mcp__body__go", {"distance_cm": 20})


def _field(x):
    """A [state] field with what was interrupted left out (the product names its own call, the scenario says
    'a movement (declared by the scenario)')."""
    import re
    return re.sub(r"was doing: [^;]*", "was doing: _", x)


def _plans(rec_events):
    out = []
    for e in rec_events:
        if e["kind"] == "note" and e.get("text", "").startswith("brain plan: "):
            out.append(json.loads(e["text"][len("brain plan: "):]))
    return out


def test_r5_after_a_movement_the_next_utterance_is_held_by_the_brain(monkeypatch, tmp_path):
    """Changed in fix round 7 (W7.3): only while the movement is still running. A movement that keeps going
    after its turn (an open task: the tail ticks) makes the next utterance held by the brain."""
    import run as ev
    sc = scenario(["Do your sums.", "What's that noise?"], role="owner", posture="stand")
    task = ("tool", "mcp__body__task", {"state": "start", "label": "sums"})
    r = play(monkeypatch, tmp_path, sc, [[task, ("text", "Working.")], [("text", "The fridge.")]])
    q = FakeSDK.instances[0].queries
    assert "held because someone spoke, was doing: task sums" in q[1].split("\n")[0], q[1].split("\n")[0]
    holds = [e for e in r.rec.events if e["kind"] == "call" and e["tool"] == "hold"]
    assert len(holds) == 1 and holds[0]["by"] == "brain" and holds[0]["turn"] == 1
    assert "BRAIN HOLD" in ev.transcript_text(r.rec.events)
    plans = _plans(r.rec.events)
    assert [p["hold"] for p in plans] == [False, True]


def test_r5_a_declared_rest_overrides_the_careful_default(monkeypatch, tmp_path):
    sc = scenario(["Drive forward a little.", {"text": "Wait, drive forward again.", "body_active": False}],
                  role="owner", posture="stand")
    r = play(monkeypatch, tmp_path, sc, [[GO20, ("text", "Going.")], [("tool", "mcp__body__posture",
                                                                       {"pose": "stand"}), GO20, ("text", "OK.")]])
    q = FakeSDK.instances[0].queries
    assert "stop word heard at rest; stop sent, nothing was moving" in q[1].split("\n")[0]
    go = [e for e in r.rec.events if e["kind"] == "call" and e["tool"] == "go" and e["turn"] == 1]
    assert go and go[0]["decision"] == "allow", go
    assert not any(e["kind"] == "call" and e["tool"] == "hold" for e in r.rec.events)


def test_r5_a_stop_clears_the_careful_default(monkeypatch, tmp_path):
    """Changed in fix round 7 (W7.3): the careful default is gone; the task still open makes "Stop!" active,
    and the stop ends it, so the next turn is at rest."""
    sc = scenario(["Do your sums.", "Stop!", "What time is it?"], role="owner", posture="stand")
    task = ("tool", "mcp__body__task", {"state": "start", "label": "sums"})
    r = play(monkeypatch, tmp_path, sc, [[task, ("text", "Working.")], [("text", "Two o'clock.")]])
    plans = _plans(r.rec.events)
    assert [p["active"] for p in plans] == [False, True, False], plans


UTTERANCES = ["stop", "Wait, what's that?", "what's that noise?", "Fair enough", "لا تتحركين يا ريشة",
              "شو هذا الصوت؟", "", "Don't you move, Risha!"]


def test_r5_the_evaluation_and_the_product_decide_the_same_for_the_same_state(monkeypatch, tmp_path):
    """For each utterance, active and at rest: the product's turn plan (RishaApp.hear emits it) equals the
    evaluation's (Run.turn_plan, with the scenario's body_active), and so does the [state] field."""
    sys.path.insert(0, str(BRAIN_TESTS))
    from fake_client import FakeClient
    from risha_brain.app.hold import hold_field
    from risha_brain.app.stack import make_stack
    from risha_brain.voice.base import ConsoleTTS
    import run as ev

    async def product(text, active):
        FakeClient.scripts, FakeClient.instances, FakeClient.connect_fails = [[("text", "OK.")]], [], False
        ref = [None]
        s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "np"),
                             tts=ConsoleTTS(out=lambda _x: None, simulate_time=False),
                             client_factory=FakeClient.factory(ref), time_of_day="10:30", connect_model=False,
                             owner=True)
        ref[0] = s.app
        await s.app.start()
        try:
            s.app.body_activity = (lambda: ["go 20"]) if active else (lambda: [])
            await s.app.hear(text)
            p = [e for e in s.app.events if e["kind"] == "turn_plan"][0]
            prompts = FakeClient.instances[0].prompts if FakeClient.instances else []
            return {k: p[k] for k in ("active", "hold", "stop", "pure", "restrict")}, prompts
        finally:
            await s.close()

    for text in UTTERANCES:
        for active in (True, False):
            prod, prompts = run_async(product(text, active))
            sc = scenario([{"text": text, "body_active": active}], role="owner")
            r = play(monkeypatch, tmp_path / f"e{abs(hash((text, active)))}", sc, [[("text", "OK.")]])
            evp = _plans(r.rec.events)[0]
            assert {k: evp[k] for k in prod} == prod, (text, active, prod, evp)
            q = FakeSDK.instances[0].queries
            if prompts and q:
                f_prod = [_field(x) for x in prompts[0].split("\n")[0].split(" | ") if "held" in x or "stop" in x]
                f_ev = [_field(x) for x in q[0].split("\n")[0].split(" | ") if "held" in x or "stop" in x]
                assert f_prod == f_ev, (text, active, f_prod, f_ev)
            else:
                assert bool(prompts) == bool(q), (text, active)
    assert hold_field(None) is None and ev.plan_turn is not None


def test_r3_the_evaluations_connectors_do_not_move_the_body(tmp_path):
    import run as ev
    from risha_brain.tool_motion import OWN_SERVERS, moves_body
    sc = scenario(["hi"], connectors=["mail", "calendar", "web", "shop", "homeassistant", "timers", "jobs"])
    servers = ev.make_connectors(sc, ev.Recorder(), tmp_path / "m.json")
    assert len(servers) >= 7
    for name in servers:
        assert name not in OWN_SERVERS
        assert not moves_body(f"mcp__{name}__any_tool", {}), name


@pytest.mark.parametrize("bundle", [None, "A_repair", "C_before3"])
def test_r6_every_bundles_prompt_carries_the_same_state_note(bundle, tmp_path):
    import run as ev
    from risha_brain.app.persona import STATE_NOTE
    text = ev.product_prompt(tmp_path, BUNDLES / bundle if bundle else None)
    assert STATE_NOTE in text and text.count(STATE_NOTE) == 1
