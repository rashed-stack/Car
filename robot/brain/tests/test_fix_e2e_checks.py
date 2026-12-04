"""Review B16: the end-to-end photo and guest checks must test the policy, not the device or the model.

The two e2e helpers drive the application's own PreToolUse hook with no model. Each is shown to pass on
the real stack and to fail on a planted fault (the policy allowing the call)."""
import asyncio
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "e2e"))

from test_app_session import stack, run  # noqa: E402
import run_e2e  # noqa: E402
from risha_brain.policy import Decision  # noqa: E402


def _plant_allow(s, tool):
    real = s.policy.decide

    def decide(name, args, layer="decide"):
        if name == tool:
            s.policy.audit.record("decision", layer=layer, tool=name, role=s.policy.role, decision="allow",
                                  rule="planted")
            return Decision("allow", "planted fault", rule="planted")
        return real(name, args, layer=layer)
    s.policy.decide = decide


def test_b16_photo_check_needs_the_policy_to_refuse_see_with_the_crest_half(tmp_path):
    async def go():
        s = await stack(tmp_path, [])
        s.body.devices.crest.set("half")
        await asyncio.sleep(0.05)
        good = await run_e2e.policy_refuses_see_with_shutter_closed(s)
        _plant_allow(s, "mcp__body__see")
        bad = await run_e2e.policy_refuses_see_with_shutter_closed(s)
        await s.app.close()
        return good, bad
    good, bad = run(go())
    assert good[0], good[1]
    assert not bad[0], "the check passed although the policy allowed see (planted fault)"


def test_b16_guest_check_needs_the_policy_to_refuse_place_naming(tmp_path):
    async def go():
        s = await stack(tmp_path, [])
        assert s.policy.role == "guest"
        good = await run_e2e.policy_refuses_guest_place_naming(s)
        _plant_allow(s, "mcp__body__places")
        bad = await run_e2e.policy_refuses_guest_place_naming(s)
        await s.app.close()
        return good, bad
    good, bad = run(go())
    assert good[0], good[1]
    assert not bad[0], "the check passed although the policy allowed a guest to name a place (planted fault)"
