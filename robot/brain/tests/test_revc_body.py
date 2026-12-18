"""Revision C rules as the body and its tools carry them (APPLY.md step 8): the Q22 settings check, travel
only when standing, reverse only as a retrace, the arc rule and the side row of cliff sensors in words.
Figures are read from limits.json."""
import asyncio
import copy

from risha_brain.paths import load_limits
from risha_brain.simtime import sim_test
from simstack import Stack

L = load_limits()
M, R = L["motion"], L["rules"]


def _other_limits():
    """A spine built from different rules: one revision C figure that only limits_ext_crc32 covers."""
    other = copy.deepcopy(L)
    other["rules"]["arc_yaw_dps"] = R["arc_yaw_dps"] + 1
    return other


@sim_test
async def test_q22_a_spine_with_other_settings_gets_no_lease_and_no_motion():
    s = await Stack.make(limits=_other_limits())
    assert s.link.limits_ok                                    # the first checksum still agrees
    assert s.link.limits_ext_ok is False and s.body.limits_mismatch
    for r in (await s.body.posture("stand"), await s.body.go(100), await s.body.look(10, 0)):
        assert not r.ok and r.code == "LIMITS_MISMATCH" and "safety settings" in r.reason
    assert not s.body.lease_log and s.mcu.lease_mask == 0 and s.body.state.posture == "sit"
    assert (await s.body.lights("solid", "teal")).ok          # lights, eyes and voice keep working
    out = await s.box.call_tool("go", {"distance_cm": 10})
    assert out.is_error and "safety settings" in out.text
    await s.close()


@sim_test
async def test_go_is_refused_tall_in_plain_words_and_go_to_stands_first():
    s = await Stack.make()
    assert (await s.body.posture("tall")).posture == "tall"
    n = len(s.body.lease_log)
    r = await s.body.go(100)
    assert not r.ok and r.code == "ERR_POSTURE" and "not tall" in r.reason
    assert not [e for e in s.body.lease_log[n:] if "go" in e["why"]]   # the refused go took no lease
    s.body.devices.places.name_here("lamp", 300, 0, 0)
    out = await s.box.call_tool("go_to", {"target": "place:lamp"})
    assert not out.is_error, out.text
    assert s.body.state.posture == "stand" and abs(s.body.state.x_mm - 300) <= 60
    await s.close()


@sim_test
async def test_go_back_only_as_a_retrace_of_what_was_driven():
    s = await Stack.make()
    await s.body.posture("stand")
    r = await s.body.go(-50)
    assert not r.ok and r.code == "ERR_REVERSE_NOT_RETRACE" and r.distance_mm is None
    turning = await s.body.go(-10, 30)
    assert not turning.ok and turning.code == "ERR_REVERSE_NOT_RETRACE" and "cannot turn while reversing" in turning.reason
    assert (await s.body.go(100)).ok
    back = (await s.body.go(-50))
    assert back.ok and abs(back.distance_mm + 50) <= 2
    too_far = await s.body.go(-(R["retrace_allowance_max_mm"] + 10))
    assert not too_far.ok and too_far.code == "ERR_REVERSE_NOT_RETRACE"
    await s.close()


@sim_test
async def test_the_side_row_has_a_spoken_name():
    s = await Stack.make()
    await s.body.posture("stand")
    move = asyncio.ensure_future(s.body.go(800))
    await asyncio.sleep(1.0)
    trig = s.mcu.cliff_trigger_dmm(4) / 10.0
    await s.body.sim_input(cliff_mm=[0, 0, 0, 0, int(trig) + 2, 0])
    r = await move
    assert not r.ok and r.code == "CLIFF_SIDE" and "beside me" in r.reason
    await s.close()


def test_tool_descriptions_state_the_true_ranges():
    """The model reads the ranges and speeds in the tool descriptions; each one equals limits.json."""
    from risha_brain.tools.schema import SPEC_BY_NAME
    S = L["safety"]
    go = SPEC_BY_NAME["go"]
    assert go.rules["distance_cm"] == {"kind": "number", "min": -R["retrace_allowance_max_mm"] / 10,
                                       "max": M["travel_per_command_mm"] / 10}
    d = go.description
    for figure in (M["wheel_speed_fwd_mm_s"], M["wheel_speed_fwd_confirmed_mm_s"], R["slope_mode_speed_mm_s"],
                   M["wheel_speed_rev_mm_s"]):
        assert f"{figure / 1000:.2f} m/s" in d, figure
    assert f"{R['arc_yaw_dps']} deg/s" in d and f"{M['yaw_rate_dps']} deg/s" in d
    assert "seated or tall" in d and "REVERSE_NOT_RETRACE" in d
    pace = go.input_schema["properties"]["pace"]["description"]
    assert f"{M['wheel_speed_fwd_mm_s'] / 2000:.3f} m/s" in pace
    look = SPEC_BY_NAME["look"].rules
    assert (look["yaw_deg"]["min"], look["yaw_deg"]["max"]) == (S["env_h1_min_cdeg"] / 100, S["env_h1_max_cdeg"] / 100)
    assert (look["pitch_deg"]["min"], look["pitch_deg"]["max"]) == (S["env_h2_min_cdeg"] / 100,
                                                                    S["env_h2_max_base_cdeg"] / 100)
