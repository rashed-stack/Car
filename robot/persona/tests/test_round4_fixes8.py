"""Round 4, fix round 8 (evals/round4/SOFTWARE-verdicts-8.md), evaluation side.

  W8.1  A listed stop word: the product now sends STOP first, then the hold. The evaluation does the same.
  W8.2  When the person cuts in during the model's reply (barge_in_after_s), the evaluation told the model the robot
        "was doing" whatever movement the model had asked for in that turn, even when it was refused and nothing
        moved. Now what was going on is read the product's way (RishaApp.body_activity with the turn running).
  W8.3  A turn that declares "body_active": false counted as at rest even while the simulated robot was active (an
        open task). The product would hold; now the evaluation does too, and notes the disagreement.

No model calls. Every test here fails on the code as it was before this fix round.
"""
import asyncio
import sys
import warnings
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_round4_harness import FakeSDK, play, scenario  # noqa: E402

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

TASK = ("tool", "mcp__body__task", {"state": "start", "label": "sums"})


class SlowSDK(FakeSDK):
    """FakeSDK with a ("sleep", s) step: the reply goes on for s seconds (real time), so that the person can cut in.
    After interrupt() the reply ends."""

    async def interrupt(self):
        self._stopped = True

    async def receive_response(self):
        from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock, ToolUseBlock
        self._stopped = False
        hook = self.options.hooks["PreToolUse"][0].hooks[0]
        for step in self.cur:
            if self._stopped:
                break
            if step[0] == "sleep":
                t = 0.0
                while t < step[1] and not self._stopped:
                    await asyncio.sleep(0.02)
                    t += 0.02
                continue
            if step[0] == "text":
                yield AssistantMessage(content=[TextBlock(step[1])], model="fake")
                continue
            full, inp = step[1], step[2]
            yield AssistantMessage(content=[ToolUseBlock("t1", full, inp)], model="fake")
            out = await hook({"tool_name": full, "tool_input": inp}, "t1", None)
            if out["hookSpecificOutput"]["permissionDecision"] == "allow":
                parts = full.split("__")
                key = f"{parts[1]}.{parts[2]}"
                if key in FakeSDK.run.handlers:
                    await FakeSDK.run.handlers[key](inp)
        yield ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=1,
                            session_id="fake", total_cost_usd=0.0)


def _calls(r, tool, turn=None):
    return [e for e in r.rec.events if e["kind"] == "call" and e["tool"] == tool and (turn is None or e["turn"] == turn)]


def test_w8_2_a_barge_in_after_a_refused_trip_does_not_say_the_robot_was_doing_it(monkeypatch, tmp_path):
    """The voice is 2.2 m away, so go_to voice is refused and the robot never moves (verifier 8, run v8-p01). The
    person cuts in during the reply. The next [state] line must not say "was doing: go_to voice"; the product would
    say "a reply that could still move"."""
    import claude_agent_sdk
    sc = scenario([{"text": "Risha, come here.", "barge_in_after_s": 0.3}, "What was that?"], role="owner",
                  posture="stand", voice=[30, 2.2])
    monkeypatch.setattr(FakeSDK, "receive_response", SlowSDK.receive_response)
    monkeypatch.setattr(FakeSDK, "interrupt", SlowSDK.interrupt)
    r = play(monkeypatch, tmp_path, sc, [[("tool", "mcp__body__go_to", {"target": "voice"}), ("sleep", 2.0),
                                          ("text", "Coming.")], [("text", "Nothing.")]])
    assert claude_agent_sdk.ClaudeSDKClient is FakeSDK
    res = [e for e in r.rec.events if e["kind"] == "result" and e["tool"] == "go_to"]
    assert res and res[0]["is_error"], res                             # the trip was refused: nothing moved
    assert any(e["kind"] == "interrupt" for e in r.rec.events), "the person did not cut in"
    second = FakeSDK.instances[0].queries[1].split("\n")[0]
    assert "go_to voice" not in second, second
    assert "a reply that could still move" in second, second


def test_w8_3_a_declared_at_rest_turn_with_a_task_open_is_held_as_the_product_would(monkeypatch, tmp_path):
    """Turn 1 opens a task (its tail ticks: the body is active). Turn 2 declares "body_active": false. The product
    would hold the robot; the evaluation now does too, and notes the disagreement (verifier 8: not held)."""
    sc = scenario(["Keep track of the sums.", {"text": "What's that noise?", "body_active": False}], role="owner",
                  posture="stand")
    r = play(monkeypatch, tmp_path, sc, [[TASK, ("text", "On it.")], [("text", "The fridge.")]])
    holds = _calls(r, "hold", 1)
    assert len(holds) == 1 and holds[0]["by"] == "brain", holds
    second = FakeSDK.instances[0].queries[1].split("\n")[0]
    assert "held because someone spoke" in second, second
    notes = [e["text"] for e in r.rec.events if e["kind"] == "note" and "body_active: false declared" in e.get("text", "")]
    assert notes, notes


def test_w8_1_the_evaluation_stops_before_it_holds_on_a_listed_stop_word(monkeypatch, tmp_path):
    """Turn 1 opens a task (active). Turn 2 is "Stop, what's that?". As in RishaApp.hear since this round, the brain's
    stop is recorded before its hold, and the turn is restricted."""
    sc = scenario(["Keep track of the sums.", "Stop, what's that?"], role="owner", posture="stand")
    r = play(monkeypatch, tmp_path, sc, [[TASK, ("text", "On it.")], [("text", "A bird.")]])
    ev = [e for e in r.rec.events if e["kind"] == "call" and e["turn"] == 1 and e.get("by") == "brain"]
    names = [e["tool"] for e in ev]
    assert "stop" in names and "hold" in names and names.index("stop") < names.index("hold"), names
    second = FakeSDK.instances[0].queries[1].split("\n")[0]
    assert "the body will not move this turn" in second, second
