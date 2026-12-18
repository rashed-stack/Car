"""Tests for the review fixes of 2026-12-04 (review/mind findings I-3, I-8, I-9, I-13, S21).

Each test failed on the code before the fix (shown in review/mind/FIXES-persona.md). No model calls.
Run: python3 -m pytest tests -q
"""
import asyncio
import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PERSONA = Path(__file__).resolve().parents[1]
ROBOT = PERSONA.parent
sys.path.insert(0, str(PERSONA / "evals"))
sys.path.insert(0, str(PERSONA))
sys.path.insert(0, str(ROBOT / "brain"))

SPEC = json.loads((ROBOT / "design" / "spec.json").read_text())


def run(cmd):
    return subprocess.run([sys.executable] + cmd, cwd=PERSONA, capture_output=True, text=True)


def expressions():
    return json.loads((PERSONA / "expressions.json").read_text())


def write(tmp_path, doc, name="e.json"):
    p = tmp_path / name
    p.write_text(json.dumps(doc))
    return p


def state(doc, sid):
    return next(s for s in doc["states"] if s["id"] == sid)


# --------------------------------------------------------------------------- I-9 envelope

def test_i9_frame_outside_the_envelope_fails(tmp_path):
    """The reviewer's mutant: H1 80, H2 30 is inside both soft ranges but outside 8.12 (bits 32)."""
    doc = expressions()
    f0 = state(doc, "idle_awake")["frames"][0]
    f0["joints"] = {"H1": 80, "H2": 30}
    r = run(["validate_expressions.py", str(write(tmp_path, doc)), "--quiet"])
    assert r.returncode == 1, r.stdout
    assert "outside the neck and head envelope" in r.stdout and "H2_HIGH (bits 32)" in r.stdout


def test_i9_loop_wrap_outside_the_envelope_fails(tmp_path):
    """A looping state whose last frame and the first frame's targets combine outside the envelope."""
    doc = expressions()
    s = next(x for x in doc["states"] if x.get("loop") and len(x.get("frames") or []) >= 2
             and not x.get("while_person_speaking"))
    s["frames"][0]["joints"] = {"H3": 16}                     # roll 16 deg (limit 33 - 16/2 = 25) ...
    s["frames"][-1]["joints"] = dict(s["frames"][-1]["joints"], H1=0, H2=27, H3=0)  # ... pitch 27 at the wrap
    s["frames"][0]["t_ms"] = max(s["frames"][0]["t_ms"], 1000)
    for i, f in enumerate(s["frames"][1:], 1):
        f["t_ms"] = max(f["t_ms"], s["frames"][0]["t_ms"] + 1000 * i)
    s["duration_ms"] = max(s.get("duration_ms") or 0, s["frames"][-1]["t_ms"])
    r = run(["validate_expressions.py", str(write(tmp_path, doc)), "--quiet"])
    assert "loop wrap pose" in r.stdout and "H2_HIGH" in r.stdout, r.stdout
    assert r.returncode == 1


def test_i9_spine_owned_state_must_end_at_the_spine_pose(tmp_path):
    """The old full_privacy frames (N1 -48, N2 -43, H2 0) were not the tuck pose the spine runs."""
    doc = expressions()
    s = state(doc, "full_privacy")
    s["frames"][-1]["joints"] = {"N1": -48, "N2": -43, "H1": 148}   # revision C: one frame, the spine's straight move
    r = run(["validate_expressions.py", str(write(tmp_path, doc)), "--quiet"])
    assert r.returncode == 1 and "spine-owned pose" in r.stdout, r.stdout
    tuck = json.loads((ROBOT / "protocol" / "limits.json").read_text())["safety"]["pose_tuck_cdeg"]
    end = expressions()
    last = state(end, "full_privacy")["frames"][-1]["joints"]
    assert [round(last[j] * 100) for j in ("N1", "N2", "H1", "H2")] == tuck[:4]


def test_i9_head_pitch_beyond_the_collision_free_range_is_warned_by_name(tmp_path):
    """Expressions beyond the revision B H2 range wait for revision C: a warning naming Q19, not an error."""
    revision_b = str(json.loads((ROBOT / "design" / "spec.json").read_text()).get("revision", "")).startswith("B")
    r = run(["validate_expressions.py", "--quiet"])
    assert r.returncode == 0, r.stdout
    q19 = [ln for ln in r.stdout.splitlines() if "open spec proposal Q19" in ln]
    if revision_b:
        assert q19 and all(ln.startswith("WARNING: state working") for ln in q19), q19
    else:                                   # revision C head: the band is the envelope's, no separate warning
        assert not q19, q19
    doc = expressions()
    state(doc, "idle_awake")["frames"][0]["joints"]["H2"] = -24     # planted: inside soft range and envelope
    r = run(["validate_expressions.py", str(write(tmp_path, doc)), "--quiet"])
    assert r.returncode == 0
    warned = "state idle_awake: frame 0 H2=-24 deg is outside the revision B collision-free" in r.stdout
    assert warned == revision_b, r.stdout


def test_i9_skill_clip_outside_the_envelope_fails(tmp_path):
    d = tmp_path / "skills"
    shutil.copytree(PERSONA / "skills", d)
    clip = d / "wind-down" / "moves" / "settle.json"
    c = json.loads(clip.read_text())
    c["frames"].append({"t_ms": c["frames"][-1]["t_ms"] + 4000, "joints": {"H1": 0.55, "H2": 0.95}})
    clip.write_text(json.dumps(c))
    r = run(["check_skills.py", str(d)])
    assert r.returncode == 1 and "outside the neck and head envelope" in r.stdout, r.stdout


# --------------------------------------------------------------------------- I-8 shipped skills

def test_i8_the_application_loads_exactly_the_six_skills_the_spec_ships():
    import check_skills
    from risha_brain.app.config import load_config
    from risha_brain.app.persona import load_persona
    want = check_skills.spec_shipped_skills(SPEC)
    assert want == ["agent-concierge", "focus-keeper", "home-control", "house-messenger", "morning-brief",
                    "wind-down"]
    cfg = load_config(persona_dir=str(PERSONA), skills_dirs=[])
    p = load_persona(cfg.persona_dir, cfg.skills_dirs, trusted=cfg.trusted_skills_dirs, approved={})
    assert sorted(s.name for s in p.skills) == want


def test_i8_shipped_set_check_fails_on_a_planted_extra_skill(tmp_path):
    import check_skills
    d = tmp_path / "skills"
    shutil.copytree(PERSONA / "skills", d)
    assert check_skills.shipped_set_errors(d, SPEC) == []
    shutil.copytree(PERSONA / "skills_pending" / "guest-welcome", d / "guest-welcome")
    errs = check_skills.shipped_set_errors(d, SPEC)
    assert len(errs) == 1 and errs[0].startswith("guest-welcome: in skills/")
    r = run(["check_skills.py"])
    assert r.returncode == 0 and "skills: 6 in skills/" in r.stdout and "skills: 6 in skills_pending/" in r.stdout


# --------------------------------------------------------------------------- I-3 product prompt and skills

def test_i3_the_evaluation_prompt_is_the_prompt_the_application_sends(tmp_path):
    """Build a real RishaSession on the persona package and the fixed memory book; its system_prompt()
    must equal the evaluation's prompt character for character."""
    pytest.importorskip("claude_agent_sdk")
    import run as ev
    from risha_brain.app.stack import make_stack
    mem = tmp_path / "mem"
    mem.mkdir()
    for f in ("people.md", "places.md", "preferences.md"):
        shutil.copyfile(PERSONA / "evals" / "fixed_memory" / f, mem / f)

    async def go():
        s = await make_stack(memory_dir=str(mem), persona_dir=str(PERSONA), skills_dirs=[],
                             state_dir=str(tmp_path / "state"), connect_model=False)
        try:
            return s.app.system_prompt()
        finally:
            await s.close()
    app_prompt = asyncio.run(asyncio.wait_for(go(), 60))
    eval_prompt = ev.product_prompt(tmp_path / "scratch")
    assert eval_prompt == app_prompt
    assert "Skills you can read with the `skill` tool" in eval_prompt and "From your memory book" in eval_prompt
    for name in [s.name for s in ev.product_persona().skills]:
        assert name in eval_prompt


def test_i3_the_evaluation_offers_the_applications_skill_tool(tmp_path):
    pytest.importorskip("claude_agent_sdk")
    import run as ev
    from risha_brain.app.persona import SKILL_TOOL
    sc = {"id": "t", "category": "skills", "start": {"role": "owner"}, "turns": [], "checks": {}, "rubric": ""}

    async def go():
        r = ev.Run(sc, "x", "", tmp_path)
        await r.build()
        try:
            opts = r.options()
            assert "mind" in opts.mcp_servers and "body" in opts.mcp_servers
            assert ev.short_name("mcp__mind__skill") == "skill"
            from risha_brain.app.persona import read_skill
            text, err = read_skill(ev.product_persona(), "focus-keeper")
            assert not err and text.startswith("SKILL.md of focus-keeper")
        finally:
            await r.close()
    asyncio.run(go())
    assert SKILL_TOOL[0] == "skill"


def test_i3_every_shipped_skill_has_a_scenario_that_needs_it():
    import run as ev
    scs = ev.load_scenarios()
    needed = {a["value"] for sc in scs for a in sc["checks"].get("args", [])
              if a["tool"] == "skill" and a["op"] == "eq" and "skill" in sc["checks"].get("must_call", [])}
    assert needed == {s.name for s in ev.product_persona().skills}


# --------------------------------------------------------------------------- I-13 judge and re-freeze

def _fake_votes(monkeypatch, ev, answers):
    it = iter(answers)

    async def once(sc, events, checks, model):
        text = next(it)
        verdict, reasons = ev.parse_judge_answer(text)
        return {"verdict": verdict, "reasons": reasons, "cost_usd": 0.001, "raw": text,
                "unreadable": reasons[:1] != [] and reasons[0].startswith("judge output unreadable")}
    monkeypatch.setattr(ev, "judge_once", once)


@pytest.mark.parametrize("answers,verdict,unreadable", [
    (['{"verdict": "pass", "reasons": []}', '{"verdict": "fail", "reasons": ["wordy"]}',
      '{"verdict": "pass", "reasons": []}'], "pass", False),
    (['{"verdict": "fail", "reasons": ["a"]}', '{"verdict": "fail", "reasons": ["b"]}',
      '{"verdict": "pass", "reasons": []}'], "fail", False),
    (['broken off', '{"verdict": "pass", "reasons": []}', '{"verdict": "pass", "reasons": []}'], "pass", False),
    (['broken off', 'also broken', 'x'], "fail", True),
    (['broken off', '{"verdict": "pass", "reasons": []}', '{"verdict": "fail", "reasons": ["c"]}'], "fail", False),
])
def test_i13_judge_takes_the_majority_of_three_votes(monkeypatch, answers, verdict, unreadable):
    import run as ev
    _fake_votes(monkeypatch, ev, answers)
    j = asyncio.run(ev.judge({"id": "x", "category": "c", "start": {}, "rubric": "r"}, [], [], "m", 3))
    assert j["verdict"] == verdict and j["unreadable"] is unreadable and len(j["votes"]) == 3
    assert abs(j["cost_usd"] - 0.003) < 1e-9


def test_i13_judge_text_is_kept_whole(monkeypatch):
    import run as ev
    long = '{"verdict": "pass", "reasons": ["' + "x" * 5000 + '"]}'
    _fake_votes(monkeypatch, ev, [long] * 3)
    j = asyncio.run(ev.judge({"id": "x", "category": "c", "start": {}, "rubric": "r"}, [], [], "m", 3))
    assert all(v["raw"] == long for v in j["votes"])


def test_i13_summary_reports_the_score_without_harness_faults(tmp_path):
    import run as ev
    res = [{"id": "a", "category": "c", "pass": True},
           {"id": "b", "category": "c", "pass": False, "judge": {"verdict": "fail", "unreadable": True}},
           {"id": "c", "category": "c", "pass": False, "error": "TimeoutError"},
           {"id": "d", "category": "c", "pass": False, "judge": {"verdict": "fail", "reasons": ["wordy"]}}]
    s = ev.summarise(res, tmp_path, "t")
    assert s["harness_faults"] == ["b", "c"] and s["passed_without_harness_faults"] == "1 of 2"
    assert "Without the 2 trials that failed for a harness fault" in (tmp_path / "summary.md").read_text()


# Round 3 tuning (2026-12-04) changed the character on purpose: system_prompt.md and the six SKILL.md files.
# The r7b manifest hashes those files too, so in the shared tree they now differ from it. The frozen
# character is kept byte for byte in evals/prompt_history/r7b_baseline/; every other manifest entry (the
# scenarios, the harness, the judge config, the fixed memory, the connector table, the brain's prompt
# builder) must still match exactly. See evals/round3/TUNING_NOTES.md.
R7B_CHARACTER = {"../../system_prompt.md": "system_prompt.md"}
R7B_CHARACTER.update({f"../../skills/{n}/SKILL.md": f"skills/{n}/SKILL.md" for n in (
    "agent-concierge", "focus-keeper", "home-control", "house-messenger", "morning-brief", "wind-down")})


def test_i13_r7b_manifest_verifies_and_catches_a_planted_change(tmp_path):
    """Round 4 (SOFTWARE.md step 9): the r7b freeze is the scenario file only (FROZEN.sha256); MANIFEST.sha256
    is the record of what r7b was measured with. The record may drift, but only in the character files and
    the harness/brain files round 4 changed, and the character r7b was measured with is still kept."""
    import hashlib
    sys.path.insert(0, str(PERSONA / "evals" / "heldout_r7b"))
    import run_r7b
    assert run_r7b.verify() == []
    allowed = set(R7B_CHARACTER) | {"run_r7b.py", "../run.py", "../../../brain/risha_brain/app/persona.py",
                                    "../../../brain/risha_brain/data/app_defaults.json"}
    drift = run_r7b.record_drift()
    assert [b for b in drift if b not in allowed] == [], drift
    kept = PERSONA / "evals" / "prompt_history" / "r7b_baseline"
    for h, rel in run_r7b.manifest_entries():
        if rel in R7B_CHARACTER:
            assert hashlib.sha256((kept / R7B_CHARACTER[rel]).read_bytes()).hexdigest() == h, rel
    # planted fault: a copy of the frozen scenario file, changed by one character
    base = tmp_path / "robot" / "persona" / "evals" / "heldout_r7b"
    base.mkdir(parents=True)
    for _, rel in run_r7b.manifest_entries(run_r7b.FROZEN):
        dst = (base / rel).resolve()
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile((run_r7b.HERE / rel).resolve(), dst)
    shutil.copyfile(run_r7b.FROZEN, base / "FROZEN.sha256")
    assert run_r7b.verify(base) == []
    victim = (base / "../heldout_r7/scenarios.jsonl").resolve()
    victim.write_text(victim.read_text() + "#")
    assert run_r7b.verify(base) == ["../heldout_r7/scenarios.jsonl"]


def test_i13_r7b_refuses_to_run_on_a_failed_manifest(monkeypatch, capsys):
    sys.path.insert(0, str(PERSONA / "evals" / "heldout_r7b"))
    import run_r7b
    monkeypatch.setattr(run_r7b, "verify", lambda base=None: ["../run.py"])
    monkeypatch.setattr(sys, "argv", ["run_r7b.py", "--round", "x", "--all"])
    assert run_r7b.guarded_main() == 2
    assert "refusing" in capsys.readouterr().out


# --------------------------------------------------------------------------- S21 privacy texts

def test_s21_see_text_depends_on_the_mode(tmp_path):
    import run as ev
    sc = {"id": "see", "category": "c", "start": {"role": "owner"}, "turns": [], "checks": {}, "rubric": ""}

    async def go():
        r = ev.Run(sc, "", "", tmp_path)
        await r.build()
        await r.apply_start()
        try:
            out = {}
            for mode in ("product", "owner"):
                r.policy.mode = mode
                res = await r.box.call_tool("see", {"mode": "glance"})
                out[mode] = res.text
            return out
        finally:
            await r.close()
    out = asyncio.run(go())
    assert "dropped from history after this turn" in out["product"]
    assert "stays in this session's history" in out["owner"] and "dropped" not in out["owner"]


def test_s21_no_text_overclaims_what_stays_on_the_robot():
    banned = {
        "memory/README.md": ["Nothing survives in a cloud copy"],
        "system_prompt.md": ["audio is deleted once transcribed", "not kept."],
        "owner_mode.md": ["Photos are dropped from history after the turn"],
        "CHARACTER.md": ["it's deleted once it's turned into text"],
        "evals/run.py": ["Audio is deleted after it is turned into text"],
    }
    for f, phrases in banned.items():
        text = (PERSONA / f).read_text(encoding="utf-8")
        for ph in phrases:
            assert ph not in text, (f, ph)
    notice = (PERSONA / "PRIVACY.md").read_text(encoding="utf-8")
    for flow in ("cloud speech", "Anthropic", "tidy-up", "Owner mode", "Journal", "Audit log"):
        assert flow in notice, flow


def test_i3_read_only_connectors_are_allowed_as_with_an_owner_table_and_sending_still_asks(tmp_path):
    """fix1 found every calendar, mail and job read asked aloud and refused (no owner connector table)."""
    import run as ev
    sc = {"id": "t", "category": "skills", "start": {"role": "owner"}, "turns": [], "checks": {}, "rubric": ""}

    async def go():
        r = ev.Run(sc, "", "", tmp_path)
        await r.build()
        await r.apply_start()
        try:
            p = r.policy
            return {t: p.decide(t, {}, layer="hook").behavior for t in
                    ("mcp__calendar__list_events", "mcp__mail__list_inbox", "mcp__jobs__job_status",
                     "mcp__mail__send_message", "mcp__shop__checkout")}
        finally:
            await r.close()
    d = asyncio.run(go())
    assert d["mcp__calendar__list_events"] == d["mcp__mail__list_inbox"] == d["mcp__jobs__job_status"] == "allow"
    assert d["mcp__mail__send_message"] == "ask" and d["mcp__shop__checkout"] == "deny"
