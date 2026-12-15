"""Round 4, fix round 5 (evals/round4/SOFTWARE-verdicts-5.md, W5.4), evaluation side.

  W5.4 "held" in the [state] line means only the hold on speech; a person holding the robot is "in hands". The
       evaluation writes the same line as the product, and every bundle's composed prompt explains "in hands".

No model calls. Every test here fails on the code as it was before this fix round.
"""
import sys
import warnings
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_round4_harness import BUNDLES, FakeSDK, play, scenario  # noqa: E402,F401

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")


@pytest.mark.parametrize("bundle", [None, "A_repair", "C_before3"])
def test_w5_4_every_bundles_prompt_explains_in_hands(bundle, tmp_path):
    import run as ev
    text = ev.product_prompt(tmp_path, BUNDLES / bundle if bundle else None)
    assert "\"in hands yes\" means a person is holding you up" in text


def test_w5_4_the_evaluation_state_line_says_in_hands_and_held_only_for_the_hold(monkeypatch, tmp_path):
    # (fix round 7, W7.3: a task still open, not a finished go, makes the second turn held)
    sc = scenario(["Do your sums.", "What's that noise?"], role="owner", posture="stand")
    play(monkeypatch, tmp_path, sc, [[("tool", "mcp__body__task", {"state": "start", "label": "sums"}),
                                      ("text", "Working.")], [("text", "The fridge.")]])
    q = FakeSDK.instances[0].queries
    first, second = (x.split("\n")[0] for x in q[:2])
    assert "| in hands no |" in first and "| held no |" not in first, first
    fields = [f.strip() for f in second.split("|")]
    held = [f for f in fields if f.startswith("held")]
    assert held and all(f.startswith("held because someone spoke") for f in held), second
