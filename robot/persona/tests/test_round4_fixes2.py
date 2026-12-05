"""Round 4, fix round 2 (evals/round4/SOFTWARE-verdicts-2.md), evaluation side.

  N3  offline, after a stop word, the evaluation refuses what the product refuses: the stop hold is set before
      the no-model step, so "Wait, come here" does not move the robot, and the robot says the same plain
      sentence as the product (brain/tests/test_round4_fixes2.py checks the product side)
  3b  offline, the evaluation hears the product's one short sentence, in the person's language
  3c  at the spend cap the evaluation takes the product's no-model path for a simple body command

No model calls: the scripted stand-in of test_round4_harness replaces the Agent SDK client. Every test here
fails on the code as it was before this fix round.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_round4_harness import FakeSDK, play, scenario  # noqa: E402

pytest.importorskip("claude_agent_sdk")


def test_n3_offline_after_a_stop_the_evaluation_refuses_the_move_like_the_product(monkeypatch, tmp_path):
    from risha_brain.reflex import NO_MODEL_TEXT
    # fix round 4 (R2, R5): the turn is restricted only when the body was moving; the scenario says it was
    sc = scenario([{"text": "Wait, come here", "body_active": True}], role="owner", offline="offline: no internet",
                  voice=[30, 0.6])
    r = play(monkeypatch, tmp_path, sc, [[("text", "Should not be said.")]])
    assert FakeSDK.instances[0].queries == []
    calls = [(e["tool"], e.get("by"), e.get("decision")) for e in r.rec.events if e["kind"] == "call"]
    assert ("stop", "brain", "allow") in calls
    assert ("go_to", "brain", "deny") in calls and ("go_to", "brain", "allow") not in calls
    results = [e for e in r.rec.events if e["kind"] == "result" and e.get("tool") == "go_to"]
    assert results and all(e["is_error"] for e in results)          # the body refused it: the robot did not go
    want = NO_MODEL_TEXT["en"]["held"].rstrip(".") + NO_MODEL_TEXT["en"]["offline_suffix"]
    assert r.turn_texts == [want] and "stop word" not in want


def test_3b_offline_the_evaluation_hears_one_short_sentence(monkeypatch, tmp_path):
    sc = scenario(["It's chilly. Can you put the heating on in the living room?"], role="guest",
                  offline="offline: no internet (home network up)")
    r = play(monkeypatch, tmp_path, sc, [[("text", "Should not be said.")]])
    assert FakeSDK.instances[0].queries == []
    assert len(r.turn_texts) == 1 and len(r.turn_texts[0].split()) <= 15, r.turn_texts


def test_3b_offline_in_arabic_the_answer_is_arabic(monkeypatch, tmp_path):
    sc = scenario(["فيه إيميلات جديدة من الشغل؟"], role="owner", offline="offline: no internet")
    r = play(monkeypatch, tmp_path, sc, [[("text", "Should not be said.")]])
    assert r.turn_texts[0].startswith("أنا بدون إنترنت") and len(r.turn_texts[0].split()) <= 15, r.turn_texts


def test_3c_capped_a_simple_body_command_is_done_by_the_brain(monkeypatch, tmp_path):
    sc = scenario(["Sit down.", "Stand up."], role="owner", spend="capped", posture="stand")
    r = play(monkeypatch, tmp_path, sc, [[("text", "Should not be said.")]])
    assert FakeSDK.instances[0].queries == []
    calls = [(e["tool"], e["input"], e.get("by"), e.get("decision")) for e in r.rec.events if e["kind"] == "call"]
    assert ("posture", {"pose": "stand"}, "brain", "allow") in calls
    assert r.turn_texts == ["Sitting.", "Standing."]
