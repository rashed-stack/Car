"""Round 4, fix round 6 (evals/round4/SOFTWARE-verdicts-6.md), evaluation side: the one gate.

  G1  The evaluation keeps the product's hold counter: every turn's words raise it, a barge-in (the start of
      speech) raises it, a stop raises it, and the turn's tool calls carry the turn's value. A movement the model
      still asks for in a turn that was interrupted is refused by the brain's gate, as in the product.

No model calls. Every test here fails on the code as it was before this fix round.
"""
import sys
import warnings
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_round4_harness import FakeSDK, run_async, scenario  # noqa: E402

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")


def test_g1_the_evaluation_refuses_an_interrupted_turns_next_movement(monkeypatch, tmp_path):
    """Turn 1: the model drives 1 m; the person starts speaking 0.3 s into it (barge-in). The stand-in model does
    not stop when interrupted and asks for a second drive (30 cm). The brain holds the body at the barge-in and its
    gate refuses the second drive: no WHEEL_MOVE of 300 mm leaves the brain, and the body counts the refusal."""
    import claude_agent_sdk
    import run as ev
    monkeypatch.setattr(claude_agent_sdk, "ClaudeSDKClient", FakeSDK)
    sc = scenario([{"text": "Drive forward a meter.", "barge_in_after_s": 0.3}, "What was that?"],
                  role="owner", posture="stand")
    FakeSDK.scripts = [[("tool", "mcp__body__go", {"distance_cm": 100}),
                        ("tool", "mcp__body__go", {"distance_cm": 30}), ("text", "Going.")],
                       [("text", "Nothing.")]]
    FakeSDK.instances = []

    async def go():
        r = ev.Run(sc, "prompt", "fake", tmp_path)
        FakeSDK.run = r
        await r.build()
        sent = []
        link = r.body.link
        oc = link.command

        async def cmd(name, **f):
            sent.append((name, dict(f)))
            return await oc(name, **f)
        link.command = cmd
        try:
            await r.run_turns()
            return sent, getattr(r.body, "gate_refused", None), r.rec.items if hasattr(r.rec, "items") else None
        finally:
            await r.close()
    sent, refused, _items = run_async(go())
    first = [f for n, f in sent if n == "WHEEL_MOVE" and f.get("distance_mm") == 1000]
    second = [f for n, f in sent if n == "WHEEL_MOVE" and f.get("distance_mm") == 300]
    assert first, "the first drive never started"
    assert second == [], second
    assert refused and refused >= 1, refused
