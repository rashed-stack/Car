"""Round 4, fix round 7 (evals/round4/SOFTWARE-verdicts-7.md), evaluation side.

  W7.3  The evaluation held the robot after a movement that had already finished (the careful default, and a
        declared "body_active": true), so the model read "arrived" and then "held because someone spoke". The
        product holds only a body that is active. Now the evaluation judges "active" with the product's own
        RishaApp.body_activity over the simulated robot when the words arrive, and a declared "body_active": true
        is made true first with a real, slow movement.

No model calls. Every test here fails on the code as it was before this fix round.
"""
import sys
import warnings
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_round4_harness import FakeSDK, play, scenario  # noqa: E402

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

GO20 = ("tool", "mcp__body__go", {"distance_cm": 20})


def _calls(r, tool):
    return [e for e in r.rec.events if e["kind"] == "call" and e["tool"] == tool]


def test_w7_3_after_a_finished_movement_the_next_turn_is_at_rest_and_not_held(monkeypatch, tmp_path):
    """Turn 1: the model drives 20 cm; it arrives ("done"). Turn 2 declares nothing. The robot is at rest when the
    words come: no hold by the brain, and the [state] line does not say "held" (verifier 7: it said "held because
    someone spoke, was doing: go 20" right after the drive had arrived)."""
    sc = scenario(["Drive forward a little.", "What's that noise?"], role="owner", posture="stand")
    r = play(monkeypatch, tmp_path, sc, [[GO20, ("text", "Going.")], [("text", "The fridge.")]])
    q = FakeSDK.instances[0].queries
    second = q[1].split("\n")[0]
    assert "held because someone spoke" not in second, second
    assert _calls(r, "hold") == []
    done = [e for e in r.rec.events if e["kind"] == "result" and e["tool"] == "go"]
    assert done and not done[0]["is_error"], done


def test_w7_3_a_stop_word_after_a_finished_movement_is_a_stop_at_rest(monkeypatch, tmp_path):
    """"Wait, drive forward again." after a drive that has arrived: at rest, so the stop is sent but the turn is not
    restricted (the product's rule at rest): the model's new drive is allowed."""
    sc = scenario(["Drive forward a little.", "Wait, drive forward again."], role="owner", posture="stand")
    r = play(monkeypatch, tmp_path, sc, [[GO20, ("text", "Going.")],
                                         [("tool", "mcp__body__posture", {"pose": "stand"}), GO20, ("text", "OK.")]])
    q = FakeSDK.instances[0].queries
    assert "stop word heard at rest" in q[1].split("\n")[0], q[1].split("\n")[0]
    go = [e for e in _calls(r, "go") if e["turn"] == 1]
    assert go and go[0]["decision"] == "allow", go
    assert _calls(r, "hold") == []


@pytest.mark.parametrize("posture", ["stand", "sit"])
def test_w7_3_a_declared_active_turn_is_made_true_before_the_words(monkeypatch, tmp_path, posture):
    """A turn declares "body_active": true while nothing moves. The evaluation starts a real, slow movement first
    (a turn in place when standing, a head turn when sitting); the brain then holds that movement, and the body
    really moved before the hold (so "held because someone spoke" is true)."""
    sc = scenario([{"text": "What's that noise?", "body_active": True}], role="owner", posture=posture)

    sent = []
    import run as ev
    orig_build = ev.Run.build

    async def build(self):
        await orig_build(self)
        link = self.body.link
        oc, os_ = link.command, link.stream

        async def cmd(name, **f):
            sent.append(name)
            return await oc(name, **f)

        async def stm(name, **f):
            sent.append(name)
            return await os_(name, **f)
        link.command, link.stream = cmd, stm
    monkeypatch.setattr(ev.Run, "build", build)
    r = play(monkeypatch, tmp_path, sc, [[("text", "The fridge.")]])
    first = FakeSDK.instances[0].queries[0].split("\n")[0]
    assert "held because someone spoke" in first, first
    holds = _calls(r, "hold")
    assert len(holds) == 1 and holds[0]["by"] == "brain", holds
    moved = [n for n in sent if n in ("WHEEL_MOVE", "JOINT_MOVE")]
    assert moved, sent
    assert sent.index("HALT") > sent.index(moved[0]), sent
    notes = [e["text"] for e in r.rec.events if e["kind"] == "note" and "body_active declared" in e.get("text", "")]
    assert notes and "none" not in notes[0], notes
