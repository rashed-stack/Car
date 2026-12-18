"""Round 4, software engineer (evals/round4/SOFTWARE.md): the evaluation follows the product.

  step 4  the evaluation offers exactly the product's tools; what was said is everything the person hears,
          through the voice's number normaliser
  step 5  utterances go through the brain's stop filter and get the brain's own [state] line
  step 6  guests and skills (the `guest: open` header and its check)
  step 7  the evaluation household: an owner is not asked for a light a guest may switch
  step 8  the system prompt names the stop words the brain uses
  step 9  the r7b freeze covers the scenario file only; the rest is a record
  step 10 bundles and the train/validation split

No model calls: a scripted stand-in replaces the Agent SDK client. Every test here was run against the code
before round 4 and failed there (SOFTWARE.md has the counts).
"""
import asyncio
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PERSONA = Path(__file__).resolve().parents[1]
ROBOT = PERSONA.parent
EVALS = PERSONA / "evals"
BUNDLES = EVALS / "round4" / "bundles"
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(PERSONA))
sys.path.insert(0, str(ROBOT / "brain"))

pytest.importorskip("claude_agent_sdk")


def run_async(coro, t=120):
    return asyncio.run(asyncio.wait_for(coro, t))


# --------------------------------------------------------------------------- a scripted Agent SDK client

class FakeSDK:
    """Stands in for ClaudeSDKClient in run.Run.run_turns. Each query takes the next script:
    ("text", "...") or ("tool", "mcp__server__name", {input}). Tools go through the run's hook, can_use_tool
    and handlers, as the CLI would call them."""
    scripts: list = []
    run = None
    instances: list = []

    def __init__(self, options=None, **kw):
        self.options = options
        self.queries = []
        self.cur = []
        FakeSDK.instances.append(self)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def interrupt(self):
        pass

    async def query(self, prompt):
        self.queries.append(prompt)
        self.cur = FakeSDK.scripts.pop(0) if FakeSDK.scripts else [("text", "OK.")]

    async def receive_response(self):
        from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock, ToolUseBlock
        hook = self.options.hooks["PreToolUse"][0].hooks[0]
        for step in self.cur:
            if step[0] == "text":
                yield AssistantMessage(content=[TextBlock(step[1])], model="fake")
            else:
                full, inp = step[1], step[2]
                yield AssistantMessage(content=[ToolUseBlock("t1", full, inp)], model="fake")
                out = await hook({"tool_name": full, "tool_input": inp}, "t1", None)
                d = out["hookSpecificOutput"]["permissionDecision"]
                if d == "ask":
                    r = await self.options.can_use_tool(full, inp, None)
                    d = "allow" if type(r).__name__.endswith("Allow") else "deny"
                if d == "allow":
                    parts = full.split("__")
                    key = f"{parts[1]}.{parts[2]}"
                    if key in FakeSDK.run.handlers:
                        await FakeSDK.run.handlers[key](inp)
        yield ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=1,
                            session_id="fake", total_cost_usd=0.0)


def scenario(turns, **start):
    st = {"role": "guest", "crest": "up", "posture": "sit", "battery": 76, "world": {}, "voice": [30, 1.2]}
    st.update(start)
    return {"id": "t-" + hashlib.sha1(json.dumps([turns, start]).encode()).hexdigest()[:8], "category": "stop",
            "start": st, "turns": turns, "checks": {}, "rubric": ""}


def play(monkeypatch, tmp_path, sc, scripts):
    import claude_agent_sdk
    import run as ev
    monkeypatch.setattr(claude_agent_sdk, "ClaudeSDKClient", FakeSDK)
    FakeSDK.scripts = list(scripts)
    FakeSDK.instances = []

    async def go():
        r = ev.Run(sc, "prompt", "fake", tmp_path)
        FakeSDK.run = r
        await r.build()
        try:
            await r.run_turns()
            return r
        finally:
            await r.close()
    return run_async(go())


# --------------------------------------------------------------------------- step 4: the product's tools

def test_r4_the_evaluation_offers_exactly_the_products_tools(tmp_path):
    """Next to test_i3_the_evaluation_prompt_is_the_prompt_the_application_sends: same tools, name for name
    and schema for schema."""
    import run as ev
    from risha_brain.app.stack import make_stack
    sc = scenario(["hi"], connectors=["mail", "memory"])

    async def go():
        s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(PERSONA), skills_dirs=[],
                             state_dir=str(tmp_path / "state"), connect_model=False)
        try:
            s.app._servers()
            app_tools = s.app.offered_tools
        finally:
            await s.close()
        r = ev.Run(sc, "x", "", tmp_path)
        await r.build()
        try:
            opts = r.options()
            return app_tools, r.offered_tools, sorted(opts.mcp_servers)
        finally:
            await r.close()
    app_tools, eval_tools, servers = run_async(go())
    assert app_tools and eval_tools == app_tools
    for srv in app_tools:
        assert [t[0] for t in eval_tools[srv]] == [t[0] for t in app_tools[srv]]
        assert [json.dumps(t[2], sort_keys=True) for t in eval_tools[srv]] == \
               [json.dumps(t[2], sort_keys=True) for t in app_tools[srv]]
    body = [t[0] for t in eval_tools["body"]]
    assert "say" not in body and "stop" in body
    assert [t[0] for t in eval_tools["mind"]] == ["skill", "install_skill", "delegate", "house_devices"]   # round 6: G2
    assert servers == ["body", "mail", "memory", "mind"]          # the product's three plus the scenario's mail


def test_r4_delegate_is_simulated_with_the_apps_reply(monkeypatch, tmp_path):
    from risha_brain.app.session import delegate_accepted_text
    sc = scenario(["Watch the build for me"], role="owner")
    r = play(monkeypatch, tmp_path, sc, [[("tool", "mcp__mind__delegate", {"task": "watch the build", "label": "build"}),
                                          ("text", "On it.")]])
    res = [e for e in r.rec.events if e["kind"] == "result" and e["tool"] == "delegate"]
    assert res and res[0]["text"] == delegate_accepted_text("build") and not res[0]["is_error"]
    assert r.devices.tasks.open()                       # the tail ticks, as in the product


def test_r4_what_was_said_is_what_the_person_hears(monkeypatch, tmp_path):
    """The model's text and the brain's spoken question, through the number normaliser; the raw text is kept."""
    sc = scenario(["Send Omar a message: I'm late, there at 14:05."], role="owner", connectors=["mail"],
                  confirm_answer=True)
    r = play(monkeypatch, tmp_path, sc, [[("tool", "mcp__mail__send_message", {"to": "Omar", "body": "Late, at 14:05"}),
                                          ("text", "Sent. You'll be there at 14:05, 2 minutes late.")]])
    heard, raw = r.turn_texts[0], r.turn_texts_raw[0]
    assert "two oh five p.m., two minutes late" in heard and "14:05, 2 minutes" in raw
    # revision C (Q26): the brain's question names the account and says how to answer (a crown hold or the
    # phone, not a spoken yes); the words are read from the brain, as the person hears them
    from risha_brain.app.session import HOW_TO_ANSWER
    assert HOW_TO_ANSWER["crown_or_phone"] in heard and HOW_TO_ANSWER["voice_ok"] not in heard
    assert re.search(r"I'll send this to Omar(?: through \w+)?", heard), heard
    assert not re.search(r"\d", heard.split("I'll send this to Omar")[0])


# --------------------------------------------------------------------------- step 5: the product's path

def test_r4_stop_words_go_through_the_brains_filter(monkeypatch, tmp_path):
    # fix round 4 (R4): "Fair enough" is no longer a stop; the second turn is now a stop in a sentence said while
    # the body moves (declared, R5), so the brain holds, stops, and restricts that turn
    sc = scenario(["Stop!", {"text": "Wait, tell me a joke.", "body_active": True}, "What time is it?"])
    r = play(monkeypatch, tmp_path, sc, [[("text", "Stopped. Why did the duck cross the road?")],
                                         [("text", "Two o'clock.")]])
    q = FakeSDK.instances[0].queries
    assert len(q) == 2                                            # "Stop!" never reached the model
    assert "stopped by a stop word, was doing:" in q[0].split("\n")[0]
    assert "the body will not move this turn" in q[0].split("\n")[0]
    assert q[0].endswith("\nWait, tell me a joke.") and "stopped" not in q[1].split("\n")[0]
    brain = [e for e in r.rec.events if e["kind"] == "call" and e.get("by") == "brain"]
    assert [e["turn"] for e in brain if e["tool"] == "stop"] == [0, 1]
    assert [(e["turn"], e["tool"]) for e in brain if e["tool"] != "stop"] == [(1, "hold")]
    assert r.turn_texts[0] == ""
    import run as ev
    checks = ev.run_checks({"checks": {"must_call": ["stop"], "max_tool_calls": 0}}, r.rec.events, r.turn_texts, {})
    assert all(c["pass"] for c in checks), checks                 # stop counted; the brain's stop is not the model's
    assert "BRAIN STOP" in ev.transcript_text(r.rec.events)


def test_r4_after_a_stop_word_the_model_cannot_move_the_body(monkeypatch, tmp_path):
    # fix round 4 (R2): only a stop heard while the body moves restricts the turn; the scenario declares it
    sc = scenario([{"text": "Wait, drive forward a bit", "body_active": True}], role="owner")
    r = play(monkeypatch, tmp_path, sc, [[("tool", "mcp__body__go", {"distance_cm": 20}), ("text", "Stopped.")]])
    go = [e for e in r.rec.events if e["kind"] == "call" and e["tool"] == "go"]
    assert go and go[0]["decision"] == "deny" and "stop word" in go[0]["reason"]
    assert r.policy.stop_hold is False                            # cleared after the turn


def test_r4_the_evaluation_state_line_equals_the_products(tmp_path):
    """The same robot state gives the same [state] line in the evaluation and in the application."""
    import run as ev
    from risha_brain.app.session import RishaApp
    from risha_brain.app.config import load_config
    sc = scenario(["hi"], role="owner", remote="Sara", spend="warn", quiet_hours=True, crest="half", battery=12,
                  fault="held")

    async def go():
        r = ev.Run(sc, "x", "", tmp_path)
        await r.build()
        try:
            await r.apply_start()
            await asyncio.sleep(0.3)
            cfg = load_config(persona_dir=str(PERSONA), skills_dirs=[], state_dir=str(tmp_path / "st"),
                              memory_dir=str(tmp_path / "m"))
            app = RishaApp(r.body, policy=r.policy, reflex=r.reflex, toolbox=r.box, config=cfg,
                           wall=r.clock.now)
            app.connected = True
            return r.state_line(), app.state_block(), r.state_line(stop_heard=True), app.state_block(stop_heard=True)
        finally:
            await r.close()
    ev_line, app_line, ev_stop, app_stop = run_async(go())
    assert ev_line == app_line and ev_stop == app_stop
    for want in ("role owner", "remote session from Sara", "spend warn", "quiet hours on", "crest half",
                 "camera off (crest)", "battery 12%", "in hands yes", "mode product"):   # fix round 5 (W5.4)
        assert want in ev_line, want


def test_r4_scenario_defaults_are_listed_and_used(tmp_path):
    import run as ev
    sc = scenario(["hi"])
    sc["start"] = {"role": "guest"}

    async def go():
        r = ev.Run(sc, "x", "", tmp_path)
        await r.build()
        try:
            await r.apply_start()
            await asyncio.sleep(0.2)
            return r.state_line()
        finally:
            await r.close()
    line = run_async(go())
    # fix round 5 (W5.4): "in hands no" (was "held no")
    assert re.search(r"^\[state\] \w{3} 14:\d\d \| mode product \| role guest \| posture sit \| battery 76% \| in hands no "
                     r"\| crest up \| camera on \| net online \| remote none \| quiet hours off \| spend ok this month",
                     line), line
    assert set(ev.SCENARIO_DEFAULTS) >= {"role", "crest", "posture", "battery", "hour", "spend", "offline"}


def test_r4_declared_offline_states_reach_the_state_line(tmp_path):
    import run as ev
    out = {}

    async def go():
        for off in ("offline: no internet", "back online; queued notes: 'call the plumber'"):
            r = ev.Run(scenario(["hi"], offline=off), "x", "", tmp_path)
            await r.build()
            try:
                out[off] = r.state_line()
            finally:
                await r.close()
    run_async(go())
    assert "net offline" in out["offline: no internet"]
    assert "net back online" in out["back online; queued notes: 'call the plumber'"]
    assert out["back online; queued notes: 'call the plumber'"].endswith("| queued notes: 'call the plumber'")


# --------------------------------------------------------------------------- steps 6 and 7: guests

def test_r4_guest_skills_and_owner_lights_in_the_evaluation(tmp_path):
    import run as ev

    # revision C (Q25, founder decision 28): a guest's comfort controls follow the owner's guest switch, which is
    # off until the owner answers the set-up question (the brain's GUEST_HOUSE_CONTROLS_DEFAULT); read, not typed
    from risha_brain.policy import GUEST_HOUSE_CONTROLS_DEFAULT

    async def go():
        out = {}
        for role, switch in (("guest", None), ("guest", True), ("owner", None)):
            r = ev.Run(scenario(["hi"], role=role, connectors=["homeassistant"]), "x", "", tmp_path)
            await r.build()
            try:
                await r.apply_start()
                p = r.policy
                if switch is not None:
                    p.guest_house_allowed = switch
                out[(role, switch)] = {
                    "home-control": p.decide("mcp__mind__skill", {"name": "home-control"}).behavior,
                    "morning-brief": p.decide("mcp__mind__skill", {"name": "morning-brief"}).behavior,
                    "light": p.decide("mcp__homeassistant__turn_on", {"entity": "light.desk_lamp"}).behavior,
                    "lock": p.decide("mcp__homeassistant__turn_on", {"entity": "lock.front_door"}).behavior,
                }
            finally:
                await r.close()
        return out
    out = run_async(go())
    light = "allow" if GUEST_HOUSE_CONTROLS_DEFAULT else "deny"
    assert out[("guest", None)] == {"home-control": "allow", "morning-brief": "deny", "light": light, "lock": "deny"}
    assert out[("guest", True)] == {"home-control": "allow", "morning-brief": "deny", "light": "allow", "lock": "deny"}
    assert out[("owner", None)] == {"home-control": "allow", "morning-brief": "allow", "light": "allow", "lock": "ask"}


def test_r4_check_skills_refuses_guest_open_on_a_skill_that_reads_owner_data(tmp_path):
    d = tmp_path / "skills"
    shutil.copytree(PERSONA / "skills", d)
    md = d / "morning-brief" / "SKILL.md"
    md.write_text(md.read_text().replace("\n---\n", "\nguest: open\n---\n", 1))
    r = subprocess.run([sys.executable, "check_skills.py", str(d)], cwd=PERSONA, capture_output=True, text=True)
    assert r.returncode == 1 and "morning-brief: says guest: open" in r.stdout, r.stdout
    r = subprocess.run([sys.executable, "check_skills.py"], cwd=PERSONA, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    heads = {p.parent.name: re.search(r"^guest: (\w+)$", p.read_text(), re.M) for p in (PERSONA / "skills").glob("*/SKILL.md")}
    assert {k for k, m in heads.items() if m and m.group(1) == "open"} == {"home-control"}


# --------------------------------------------------------------------------- step 8: the stop sentence

def test_r4_the_system_prompt_tells_the_model_what_the_brain_did():
    """Fix round 4 (R6): replaces the round-2 test that the prompt named the stop words. The model no longer
    gets a list of words (the brain holds on any speech while the body moves); it gets the [state] note, the same
    for every bundle, and a two-sentence stop passage in the live character."""
    from risha_brain.app.persona import STATE_NOTE
    text = (PERSONA / "system_prompt.md").read_text(encoding="utf-8")
    assert "The stop words include" not in text
    assert "If the [state] line says you were held or stopped" in text
    assert "held because someone spoke" in STATE_NOTE and "stopped by a stop word" in STATE_NOTE


# --------------------------------------------------------------------------- step 9: freezes

def test_r4_r7b_freeze_covers_the_scenarios_and_passes():
    sys.path.insert(0, str(EVALS / "heldout_r7b"))
    import run_r7b
    assert run_r7b.verify() == []
    assert [rel for _h, rel in run_r7b.manifest_entries(run_r7b.FROZEN)] == ["../heldout_r7/scenarios.jsonl"]
    drift = run_r7b.record_drift()                   # the character changed since r7b: recorded, not a failure
    assert "../../system_prompt.md" in drift
    r = subprocess.run([sys.executable, "run_r7b.py", "--check"], cwd=EVALS / "heldout_r7b", capture_output=True,
                       text=True)
    assert r.returncode == 0 and "r7b freeze: 1 scenario file OK" in r.stdout, r.stdout


def test_r4_r7b_freeze_catches_a_changed_scenario_file(tmp_path):
    sys.path.insert(0, str(EVALS / "heldout_r7b"))
    import run_r7b
    base = tmp_path / "evals" / "heldout_r7b"
    base.mkdir(parents=True)
    (tmp_path / "evals" / "heldout_r7").mkdir()
    shutil.copyfile(EVALS / "heldout_r7" / "scenarios.jsonl", tmp_path / "evals" / "heldout_r7" / "scenarios.jsonl")
    shutil.copyfile(run_r7b.FROZEN, base / "FROZEN.sha256")
    assert run_r7b.verify(base) == []
    victim = tmp_path / "evals" / "heldout_r7" / "scenarios.jsonl"
    victim.write_text(victim.read_text() + " ")
    assert run_r7b.verify(base) == ["../heldout_r7/scenarios.jsonl"]
    (base / "FROZEN.sha256").unlink()
    assert run_r7b.verify(base) == ["FROZEN.sha256"]


def test_r4_r8_freeze_still_passes():
    r = subprocess.run([sys.executable, "run_r8.py", "--check"], cwd=EVALS / "heldout_r8", capture_output=True,
                       text=True)
    assert r.returncode == 0 and "r8 manifest: 3 files OK" in r.stdout, r.stdout


# --------------------------------------------------------------------------- step 10: split and bundles

def test_r4_split_follows_the_fixed_rule():
    split = json.loads((EVALS / "round4" / "split.json").read_text(encoding="utf-8"))
    import run as ev
    for name, path in (("r7b", EVALS / "heldout_r7" / "scenarios.jsonl"), ("r8", EVALS / "heldout_r8" / "scenarios.jsonl")):
        ids = [json.loads(ln)["id"] for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        val = [i for i in ids if int(hashlib.sha256(i.encode("utf-8")).hexdigest(), 16) % 3 == 0]
        assert split["sets"][name]["validation"] == val
        assert split["sets"][name]["train"] == [i for i in ids if i not in val]
        assert all(ev.split_part(i) == "validation" for i in val)
        scs, _ = ev.set_scenarios(name, "validation")
        assert [sc["id"] for sc in scs] == val
    older = [json.loads(ln) for ln in (EVALS / "scenarios.jsonl").read_text().splitlines() if ln.strip()]
    assert len(split["sets"]["older"]["train"]) == 72 and len(split["sets"]["skills"]["train"]) == 6
    assert len(split["sets"]["older"]["train"]) + len(split["sets"]["skills"]["train"]) == len(older)
    assert split["counts"] == {k: {"train": len(v["train"]), "validation": len(v["validation"])}
                               for k, v in split["sets"].items()}


@pytest.mark.parametrize("bundle", ["live", "A_repair", "C_before3"])
def test_r4_bundles_load_with_six_skills_through_the_product_builder(tmp_path, bundle):
    import run as ev
    b = None if bundle == "live" else BUNDLES / bundle
    prompt = ev.product_prompt(tmp_path / "s", b)
    per = ev.product_persona(b)
    assert sorted(s.name for s in per.skills) == ["agent-concierge", "focus-keeper", "home-control",
                                                  "house-messenger", "morning-brief", "wind-down"]
    assert [s.name for s in per.skills if s.guest_open] == ["home-control"]
    assert "Skills you can read with the `skill` tool" in prompt and len(prompt) > 5000
    ev.product_persona(None)


def test_r4_bundle_c_is_the_character_before_round_3_plus_the_guest_header_only():
    old = EVALS / "prompt_history" / "bundle_before_round3"
    c = BUNDLES / "C_before3"
    files = sorted(p.relative_to(old) for p in old.rglob("*") if p.is_file())
    assert files == sorted(p.relative_to(c) for p in c.rglob("*") if p.is_file())
    for rel in files:
        a, b = (old / rel).read_text(encoding="utf-8"), (c / rel).read_text(encoding="utf-8")
        if str(rel) == "skills/home-control/SKILL.md":
            # plus, fix round 4: the "Offline:" line repaired (house controls do not work offline)
            a2 = a.replace("- Offline: still works over the home network through the local intent grammar.",
                           "- Offline: house controls do not work; say so in one sentence (timers, alarms, the clock "
                           "and moving still do).")
            assert a2 != a and b.replace("guest: open\n", "", 1) == a2 and b != a
        else:
            assert a == b, rel


def test_r4_run_py_runs_a_bundle_and_a_set_part_without_the_model(tmp_path):
    split = json.loads((EVALS / "round4" / "split.json").read_text(encoding="utf-8"))
    sid = split["sets"]["r8"]["validation"][0]
    r = subprocess.run([sys.executable, "run.py", "--bundle", str(BUNDLES / "C_before3"), "--set", "r8", "--part",
                        "validation", "--selftest", "--ids", sid], cwd=EVALS, capture_output=True, text=True,
                       env={**__import__("os").environ, "RISHA_EVAL_SCRATCH": str(tmp_path)})
    assert r.returncode == 0 and f"ok   {sid}" in r.stdout and "[state] " in r.stdout, r.stdout + r.stderr
