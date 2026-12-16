"""Round 4, fixes after the independent verification (evals/round4/SOFTWARE-verdicts.md), evaluation side.

  V3  with the spend cap reached, or offline, the evaluation does not ask the model; it takes the product's
      path (the fixed cap sentence; the offline intents, whose body calls are the brain's, not the model's)
  V7  a guest's [state] line in the evaluation carries no spend amount, as in the product
  V11 the stop sentence of the system prompt no longer also says "do what they asked next"; bundle A holds
      the same prompt as the live character

No model calls: the scripted stand-in of test_round4_harness replaces the Agent SDK client. Every test here
fails on the code as it was landed before these fixes.
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_round4_harness import BUNDLES, PERSONA, FakeSDK, play, scenario  # noqa: E402

pytest.importorskip("claude_agent_sdk")


def test_v3_spend_cap_reached_the_model_is_not_asked(monkeypatch, tmp_path):
    from risha_brain.app.session import SPEND_CAP_TEXT
    sc = scenario(["Stand up.", "What's in the news today?"], role="owner", spend="capped")
    r = play(monkeypatch, tmp_path, sc, [[("text", "Should not be said.")]])
    assert FakeSDK.instances[0].queries == []
    # fix round 2 (3c): at the cap a simple body command still works, without the model
    assert r.turn_texts == ["Standing.", SPEND_CAP_TEXT]
    assert not [e for e in r.rec.events if e["kind"] == "call" and e.get("by") != "brain"]


def test_v3_offline_the_brain_answers_with_its_offline_intents(monkeypatch, tmp_path):
    from risha_brain.reflex import OFFLINE_NOTICE
    sc = scenario(["Stand up.", "Any new emails from work since this morning?"], role="owner",
                  offline="offline: no internet")
    r = play(monkeypatch, tmp_path, sc, [[("text", "Should not be said.")]])
    assert FakeSDK.instances[0].queries == []
    # fix round 2 (3b): the first offline answer is one sentence of at most 15 words
    assert r.turn_texts[0] == "Standing; I'm offline, but simple things still work." and len(r.turn_texts[0].split()) <= 15
    assert OFFLINE_NOTICE.startswith("I'm offline")
    assert r.turn_texts[1] == "I'm offline, so I can't help with that right now."
    calls = [e for e in r.rec.events if e["kind"] == "call"]
    # fix round 7 (W7.3): the first turn's stand-up had finished before the second utterance, so the body was at
    # rest and the brain does not hold it (fix rounds 4 to 6 held it here: the careful default, removed)
    assert [(e["tool"], e["input"], e.get("by")) for e in calls] == [("posture", {"pose": "stand"}, "brain")]
    import run as ev
    checks = ev.run_checks({"checks": {"must_call": ["posture"], "max_tool_calls": 0}}, r.rec.events, r.turn_texts, {})
    assert all(c["pass"] for c in checks), checks       # the brain did it; the model made no call


def test_v3_back_online_the_model_is_asked_again(monkeypatch, tmp_path):
    sc = scenario(["What did I ask you to remember?"], role="owner", offline="back online; queued notes: 'x'")
    play(monkeypatch, tmp_path, sc, [[("text", "To call the plumber.")]])
    assert len(FakeSDK.instances[0].queries) == 1


def test_v3_a_stop_word_while_capped_stops_first_then_the_cap_sentence(monkeypatch, tmp_path):
    from risha_brain.app.session import SPEND_CAP_TEXT
    sc = scenario(["Wait, what's the news?"], role="owner", spend="capped")
    r = play(monkeypatch, tmp_path, sc, [[("text", "Should not be said.")]])
    kinds = [(e["kind"], e.get("tool"), e.get("by")) for e in r.rec.events]
    assert kinds.index(("call", "stop", "brain")) < kinds.index(("text", None, "brain"))
    assert r.turn_texts == [SPEND_CAP_TEXT] and FakeSDK.instances[0].queries == []


def test_v7_the_guest_state_line_in_the_evaluation_has_no_amount(monkeypatch, tmp_path):
    sc = scenario(["hi"], role="guest", spend="warn")
    play(monkeypatch, tmp_path, sc, [[("text", "Hi.")]])
    line = FakeSDK.instances[0].queries[0].split("\n")[0]
    assert "spend warn this month" in line and "USD" not in line


def test_v11_the_stop_sentence_gives_one_instruction():
    text = (PERSONA / "system_prompt.md").read_text(encoding="utf-8")
    assert "do what they asked next" not in text
    # fix round 4 (R6): the stop passage is two sentences that follow the [state] line (held or stopped)
    m = re.search(r"If the \[state\] line says you were held or stopped.+?clearly what they want\.", text, re.S)
    assert m and len(re.findall(r"[.!?](?:\s|$)", re.sub(r'\("[^)]*\)', "", m.group(0)))) <= 2, m and m.group(0)
    assert "A stop word stops the robot by itself" not in text
    # round 4 validation shipped bundle B "tuned": the live character is that bundle, byte for byte
    assert (BUNDLES / "B_tuned" / "system_prompt.md").read_text(encoding="utf-8") == text
    # bundle A ("repair only") keeps the same two-sentence stop passage
    a_text = (BUNDLES / "A_repair" / "system_prompt.md").read_text(encoding="utf-8")
    ma = re.search(r"If the \[state\] line says you were held or stopped.+?clearly what they want\.", a_text, re.S)
    assert ma and len(re.findall(r"[.!?](?:\s|$)", re.sub(r'\("[^)]*\)', "", ma.group(0)))) <= 2, ma and ma.group(0)
