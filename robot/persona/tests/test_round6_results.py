"""Round 6, N05 (design/rev-c/round6/DESIGN-MIND.md 7.2, plan check P16): new result files carry role names, the
routing file's hash and paths relative to the repository, never a model identifier or an absolute folder; the helper
result_roles reads both the old and the new form; regrade writes the new form and leaves the old file byte for byte.
No model calls (the model and the judge are stand-ins)."""
import asyncio
import hashlib
import json
import sys
import types
from pathlib import Path

import pytest

PERSONA = Path(__file__).resolve().parents[1]
ROBOT = PERSONA.parent
EVALS = PERSONA / "evals"
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(PERSONA))
sys.path.insert(0, str(ROBOT / "brain"))
sys.path.insert(0, str(PERSONA / "tests"))

pytest.importorskip("claude_agent_sdk")

import run as ev  # noqa: E402

ROUTING = json.loads((ROBOT / "brain" / "risha_brain" / "data" / "model_routing.json").read_text(encoding="utf-8"))
IDS = {k: v["model"] for k, v in ROUTING["roles"].items() if isinstance(v, dict) and v.get("model")}


def _no_id_no_abs(text: str):
    for m in IDS.values():
        assert m not in text, m
    assert str(ROBOT.parent.resolve()) not in text

    def walk(v):
        if isinstance(v, str):
            assert not v.startswith("/"), v
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(json.loads(text))


def test_result_file_new_shape(monkeypatch, tmp_path):
    import claude_agent_sdk
    from test_round4_harness import FakeSDK, scenario
    monkeypatch.setattr(claude_agent_sdk, "ClaudeSDKClient", FakeSDK)
    FakeSDK.scripts = [[("text", "Hi there.")]]
    FakeSDK.instances = []
    sc = scenario(["hi"], role="owner")
    args = types.SimpleNamespace(model=ev.CONFIG["agent_model"], judge_model=ev.CONFIG["judge_model"], prompt=None,
                                 no_judge=True, judge_votes=1)
    out = tmp_path / "out"
    out.mkdir()
    res = asyncio.run(ev.run_one(sc, "", args, out, tmp_path / "scratch"))
    text = (out / f"{sc['id']}.json").read_text(encoding="utf-8")
    saved = json.loads(text)
    assert "error" not in res, res.get("error")
    assert "model" not in saved and "judge_model" not in saved
    assert saved["model_role"] == "voice" and saved["judge_model_role"] == "agent"
    assert saved["routing_sha256"] == hashlib.sha256(ev.ROUTING_FILE.read_bytes()).hexdigest()
    assert saved["bundle"] == "robot/persona"
    _no_id_no_abs(text)
    s = ev.summarise([saved], out, "t")
    assert s["model_roles"] == ["voice (judge agent)"]


def test_repo_relative_paths():
    assert ev.repo_relative(ROBOT / "persona") == "robot/persona"
    assert ev.repo_relative("/opt/somewhere/bundle_x") == "outside the repository: bundle_x"


def test_result_roles_reads_both_forms():
    old = {"model": IDS["voice"], "judge_model": IDS["agent"]}
    new = {"model_role": "voice", "judge_model_role": "agent"}
    assert ev.result_roles(old) == ev.result_roles(new) == {"model_role": "voice", "judge_model_role": "agent"}
    assert ev.result_roles({"model": IDS["deep"]})["model_role"] == "deep"
    assert ev.result_roles({"model": "fake"}) == {"model_role": "unrecorded", "judge_model_role": "unrecorded"}
    assert ev.result_roles({}) == {"model_role": "unrecorded", "judge_model_role": "unrecorded"}


def test_regrade_writes_the_new_form_and_leaves_the_old_file(monkeypatch, tmp_path):
    """P16: regrade of an old-form file writes a new file with role names and a relative bundle, and no model
    field or absolute path; the old file is unchanged byte for byte."""
    from test_round4_harness import scenario
    sc = scenario(["hi"], role="owner")
    src = tmp_path / "results" / "old"
    src.mkdir(parents=True)
    old = {"id": sc["id"], "category": sc["category"], "model": IDS["voice"], "judge_model": IDS["agent"],
           "prompt_file": str(ROBOT / "persona" / "system_prompt.md"), "bundle": str(ROBOT / "persona"),
           "events": [], "turn_texts": ["Hi."], "final": {}, "checks": [], "pass": True,
           "judge": {"verdict": "pass", "reasons": [], "cost_usd": 0.0}}
    f = src / f"{sc['id']}.json"
    f.write_text(json.dumps(old, indent=1), encoding="utf-8")
    before = f.read_bytes()

    async def fake_judge(*a, **k):
        return {"verdict": "pass", "reasons": [], "cost_usd": 0.0}
    monkeypatch.setattr(ev, "HERE", tmp_path)
    monkeypatch.setattr(ev, "judge", fake_judge)
    args = types.SimpleNamespace(regrade="old", round="new", ids=None, concurrency=1, judge_model=IDS["agent"],
                                 judge_votes=1)
    assert asyncio.run(ev.regrade(args, [sc])) == 0
    assert f.read_bytes() == before
    text = (tmp_path / "results" / "new" / f"{sc['id']}.json").read_text(encoding="utf-8")
    new = json.loads(text)
    assert "model" not in new and "judge_model" not in new
    assert new["model_role"] == "voice" and new["judge_model_role"] == "agent" and new["regraded_from"] == "old"
    assert new["bundle"] == "robot/persona" and new["prompt_file"] == "robot/persona/system_prompt.md"
    _no_id_no_abs(text)


def test_regrade_from_an_absolute_folder_writes_no_absolute_path(monkeypatch, tmp_path):
    """Fix round (review M12, item 4): `--regrade` given an absolute folder records it relative to the repository
    (or "outside the repository: <name>"), never the absolute path."""
    from test_round4_harness import scenario
    sc = scenario(["hi"], role="owner")
    src = tmp_path / "results" / "old"
    src.mkdir(parents=True)
    old = {"id": sc["id"], "category": sc["category"], "model_role": "voice", "judge_model_role": "agent",
           "bundle": "robot/persona", "events": [], "turn_texts": ["Hi."], "final": {}, "checks": [], "pass": True,
           "judge": {"verdict": "pass", "reasons": [], "cost_usd": 0.0}}
    (src / f"{sc['id']}.json").write_text(json.dumps(old, indent=1), encoding="utf-8")

    async def fake_judge(*a, **k):
        return {"verdict": "pass", "reasons": [], "cost_usd": 0.0}
    monkeypatch.setattr(ev, "HERE", tmp_path)
    monkeypatch.setattr(ev, "judge", fake_judge)
    args = types.SimpleNamespace(regrade=str(src.resolve()), round="new", ids=None, concurrency=1,
                                 judge_model=IDS["agent"], judge_votes=1)
    assert asyncio.run(ev.regrade(args, [sc])) == 0
    text = (tmp_path / "results" / "new" / f"{sc['id']}.json").read_text(encoding="utf-8")
    new = json.loads(text)
    assert new["regraded_from"] == "outside the repository: old", new["regraded_from"]
    _no_id_no_abs(text)
