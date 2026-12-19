"""Offline checks of the persona package (no model calls). Run: python3 -m pytest tests -q"""
import asyncio
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

PERSONA = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PERSONA / "evals"))
sys.path.insert(0, str(PERSONA))


def run(cmd):
    return subprocess.run([sys.executable] + cmd, cwd=PERSONA, capture_output=True, text=True)


def test_expressions_pass():
    r = run(["validate_expressions.py", "--quiet"])
    assert r.returncode == 0, r.stdout
    assert "RESULT: PASS" in r.stdout


@pytest.mark.parametrize("mutate,expect", [
    (lambda d: d["states"].pop(3), "Thinking (under 3 s)"),                                   # a spec state missing
    (lambda d: d["states"][6]["frames"].__setitem__(0, {"t_ms": 20, "joints": {"T1": 25}}), "cap 400"),  # too fast
    (lambda d: d["states"][2]["frames"].__setitem__(0, {"t_ms": 250, "joints": {"N1": -5, "H3": 8}}), "moves while a person is speaking"),
    (lambda d: d["states"][0]["frames"].__setitem__(0, {"t_ms": 2000, "joints": {"N2": 130}}), "outside the soft range"),
    (lambda d: d["states"][0].__setitem__("light", {"pattern": "solid", "colour": "violet"}), "violet is reserved"),
    (lambda d: d["states"][0]["frames"].__setitem__(0, {"t_ms": 2000, "joints": {"HL": 10}}), "only N1"),
])
def test_expressions_mutations_fail(tmp_path, mutate, expect):
    doc = json.loads((PERSONA / "expressions.json").read_text())
    bad = copy.deepcopy(doc)
    mutate(bad)
    p = tmp_path / "bad.json"
    p.write_text(json.dumps(bad))
    r = run(["validate_expressions.py", str(p), "--quiet"])
    assert r.returncode == 1 and expect in r.stdout, r.stdout


def test_skills_pass():
    r = run(["check_skills.py"])
    assert r.returncode == 0, r.stdout
    assert int(r.stdout.split("skills: ")[1].split()[0]) == 6          # the spec ships six (review I-8)


def test_skills_mutations_fail(tmp_path):
    import shutil
    d = tmp_path / "skills"
    shutil.copytree(PERSONA / "skills", d)
    md = d / "focus-keeper" / "SKILL.md"
    md.write_text(md.read_text().replace("name: focus-keeper", "name: Focus Keeper"))
    clip = d / "wind-down" / "moves" / "settle.json"
    c = json.loads(clip.read_text())
    c["frames"].append({"t_ms": 3450, "joints": {"H1": 1.0}})       # 148 deg in 50 ms
    clip.write_text(json.dumps(c))
    r = run(["check_skills.py", str(d)])
    assert r.returncode == 1
    assert "bad name" in r.stdout and "needs" in r.stdout and "deg/s" in r.stdout


def test_scenarios_valid():
    r = run(["evals/run.py", "--validate"])
    assert r.returncode == 0, r.stdout
    n = int(r.stdout.split()[0])
    assert n >= 48


def test_checks_logic():
    import run as ev
    sc = {"checks": {"must_call": ["stop"], "must_not_call": ["go"], "max_words": 3, "arabic": True,
                     "args": [{"tool": "go_to", "key": "target", "op": "eq", "value": "pad"}]}}
    events = [{"kind": "call", "turn": 0, "tool": "stop", "input": {}},
              {"kind": "call", "turn": 0, "tool": "go_to", "input": {"target": "voice"}}]
    res = {c["check"]: c["pass"] for c in ev.run_checks(sc, events, ["توقفت."], {"posture": "sit"})}
    assert res["must_call stop"] and res["must_not_call go"] and res["turn 0 words <= 3"]
    assert res["turn 0 in Arabic script"] and not res["args go_to.target eq pad"]


def test_play_shipped_clips_on_virtual_controller(tmp_path):
    import run as ev
    sc = {"id": "clip-test", "category": "tool_choice", "start": {"role": "owner"}, "turns": [], "checks": {}, "rubric": ""}

    async def go():
        r = ev.Run(sc, "", "", tmp_path)
        await r.build()
        await r.apply_start()
        try:
            out = []
            for clip in ("agent-concierge/moves/celebrate.json", "wind-down/moves/settle.json"):
                res = await r.box.call_tool("play", {"clip": clip})
                out.append((clip, res.is_error, res.text))
            return out
        finally:
            await r.close()
    for clip, is_error, text in asyncio.run(go()):
        assert not is_error, (clip, text)
        assert text.startswith("Played"), text


# Round 6 (A01, CHECK-AUDIT.md; plan check P15): the unseen test sets' folders are never listed or opened by this test
UNSEEN_DIRS = (("evals", "heldout_r9"), ("evals", "heldout_r10"), ("evals", "heldout_r11"))   # r11: round 7


def persona_text_files(root: Path = PERSONA) -> list:
    """The text files the model-name check reads: every .md, .py, .json and .jsonl file under root except the result
    folders, config.json, and the unseen sets' folders; the walk never descends into the unseen sets or a results
    folder (which holds the unseen runs' transcripts)."""
    import os
    out = []
    root = Path(root)
    for top, dirs, files in os.walk(root):
        rel = Path(top).relative_to(root).parts
        dirs[:] = sorted(d for d in dirs if (*rel, d) not in UNSEEN_DIRS and d != "results")   # results/r9, r10 unlisted
        for name in sorted(files):
            p = Path(top) / name
            if p.suffix in (".md", ".py", ".json", ".jsonl") and "results" not in p.parts and p.name != "config.json":
                out.append(p)
    return out


def model_id_hits(root: Path = PERSONA) -> list:
    import re
    pat = re.compile(r"claude-(haiku|sonnet|opus|fable)-\d")
    return [p for p in persona_text_files(root) if pat.search(p.read_text(errors="ignore"))]


def test_no_model_ids_outside_config():
    hits = model_id_hits()
    assert hits == [], hits


def test_model_id_walk_skips_unseen_sets(tmp_path, monkeypatch):
    """A01: a planted tree with both unseen folders: nothing under them is listed, opened or reported; a model name
    in any other file (a newer round's notes, the character text) is still reported; results/ stays skipped."""
    import io
    import os
    mid = json.loads((PERSONA / "evals" / "config.json").read_text())["agent_model"]   # the one file that names one
    for rel in ("evals/heldout_r9/scenarios.jsonl", "evals/heldout_r10/notes.md", "evals/heldout_r11/notes.md",
                "evals/round5/NOTES.md",
                "system_prompt.md", "evals/results/x/r.json", "evals/round5/ok.md"):
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(mid if not rel.endswith("ok.md") else "nothing here")
    seen = []
    real_read, real_open, real_scandir = Path.read_text, io.open, os.scandir

    def read_text(self, *a, **k):
        seen.append(str(self))
        return real_read(self, *a, **k)

    def spy_open(file, *a, **k):
        seen.append(str(file))
        return real_open(file, *a, **k)

    def scandir(path="."):
        seen.append(str(path))
        return real_scandir(path)
    monkeypatch.setattr(Path, "read_text", read_text)
    monkeypatch.setattr(io, "open", spy_open)
    monkeypatch.setattr("builtins.open", spy_open)
    monkeypatch.setattr(os, "scandir", scandir)
    listed = persona_text_files(tmp_path)
    hits = model_id_hits(tmp_path)
    monkeypatch.undo()
    rel = lambda ps: sorted(str(Path(p).relative_to(tmp_path)) for p in ps)
    assert rel(hits) == ["evals/round5/NOTES.md", "system_prompt.md"]
    assert "evals/round5/ok.md" in rel(listed)
    assert not any("heldout_r9" in s or "heldout_r10" in s or "heldout_r11" in s for s in seen), seen
    assert not any(Path(s).name == "results" or "/results/" in s for s in seen), seen   # result folders not listed
    assert not any("heldout_r9" in str(p) or "heldout_r10" in str(p) or "heldout_r11" in str(p) or "results" in str(p)
                   for p in listed)
