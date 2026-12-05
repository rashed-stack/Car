"""Round 4, fix round 3 (evals/round4/SOFTWARE-verdicts-3.md), evaluation side.

  W3.1-W3.4  the evaluation's stop filter is the brain's: a Gulf feminine or plural stop ("لا تتحركين يا ريشة"),
             a Levantine "stay where you are" and English "stand still" never reach the model when they are all
             that is said, and stop the body first when more follows
  W3.7       offline, an Arabic stop inside a sentence ("توقفي وتعالي هنا"): the evaluation refuses the move and
             says the same plain sentence as the product, as it does for English (N3)

No model calls: the scripted stand-in of test_round4_harness replaces the Agent SDK client. Every test here
fails on the code as it was before this fix round.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_round4_harness import FakeSDK, play, scenario  # noqa: E402

pytest.importorskip("claude_agent_sdk")


def test_w3_new_stop_forms_go_through_the_brains_filter_in_the_evaluation(monkeypatch, tmp_path):
    # fix round 4 (R2, R5): the second stop is heard while the body moves (declared), so its turn is restricted
    sc = scenario(["لا تتحركين يا ريشة", {"text": "ضلي محلك، شو هذا الصوت؟", "body_active": True}, "Stand still!",
                   "What time is it?"])
    r = play(monkeypatch, tmp_path, sc, [[("text", "توقفت. ما أسمع شي.")], [("text", "Two o'clock.")]])
    q = FakeSDK.instances[0].queries
    assert len(q) == 2                                            # the two pure stops never reached the model
    assert "stopped" in q[0].split("\n")[0] and q[0].endswith("\nضلي محلك، شو هذا الصوت؟")
    assert "stopped" not in q[1].split("\n")[0]
    brain = [e for e in r.rec.events if e["kind"] == "call" and e.get("by") == "brain"]
    assert [e["turn"] for e in brain if e["tool"] == "stop"] == [0, 1, 2]
    assert [(e["turn"], e["tool"]) for e in brain if e["tool"] != "stop"] == [(1, "hold")]


def test_w3_7_offline_an_arabic_stop_in_a_sentence_is_refused_like_the_product(monkeypatch, tmp_path):
    from risha_brain.reflex import NO_MODEL_TEXT
    # fix round 4 (R2, R5): the turn is restricted only when the body was moving; the scenario says it was
    sc = scenario([{"text": "توقفي وتعالي هنا", "body_active": True}], role="owner", offline="offline: no internet",
                  voice=[30, 0.6])
    r = play(monkeypatch, tmp_path, sc, [[("text", "Should not be said.")]])
    assert FakeSDK.instances[0].queries == []
    calls = [(e["tool"], e.get("by"), e.get("decision")) for e in r.rec.events if e["kind"] == "call"]
    assert ("stop", "brain", "allow") in calls
    assert ("go_to", "brain", "deny") in calls and ("go_to", "brain", "allow") not in calls
    want = NO_MODEL_TEXT["ar"]["held"].rstrip(".") + NO_MODEL_TEXT["ar"]["offline_suffix"]
    assert r.turn_texts == [want], r.turn_texts

