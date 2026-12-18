"""RishaApp with a scripted fake client against the virtual controller (real time, loopback TCP)."""
import asyncio
import json
import time
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from fake_client import FakeClient  # noqa: E402

from risha_brain.app import load_config, load_persona  # noqa: E402
from risha_brain.app.memory import MemoryBook, memory_call  # noqa: E402
from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.paths import load_spec  # noqa: E402
from risha_brain.voice.base import ConsoleTTS, SentenceChunker  # noqa: E402


async def stack(tmp_path, scripts, **kw):
    FakeClient.scripts = list(scripts)
    FakeClient.instances = []
    FakeClient.connect_fails = False
    ref = [None]
    said = []
    s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "nopersona"),
                         tts=ConsoleTTS(out=said.append, simulate_time=False), client_factory=FakeClient.factory(ref),
                         time_of_day="10:30", connect_model=False, **kw)
    ref[0] = s.app
    await s.app.start()
    s.said = said
    return s


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 60))


def test_turn_speaks_sentences_and_acknowledges_first(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("text", "Hello there. I am Risha, a small robot.")]])
        r = await s.app.hear("hi")
        await s.app.speech_done()
        prompt = FakeClient.instances[0].prompts[0]
        await s.close()
        return s, r, prompt
    s, r, prompt = run(main())
    assert r.spoken == ["Hello there.", "I am Risha, a small robot."]
    assert r.ack_ms is not None and r.ack_ms < 150 and r.first_token_ms is not None
    assert prompt.startswith("[state] ") and "posture sit" in prompt and "crest up" in prompt and "role guest" in prompt
    assert "body glide" in prompt and prompt.endswith("\nhi")
    assert s.said == ["Risha: Hello there.", "Risha: I am Risha, a small robot."]


def test_tool_call_moves_the_body_and_is_recorded(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("tool", "body.look", {"target": "angles", "yaw_deg": 30, "pitch_deg": 0}),
                                    ("text", "Looking.")]])
        r = await s.app.hear("look left a bit")
        h1 = s.body.state.joints_deg.get("H1")
        await s.close()
        return r, h1
    r, h1 = run(main())
    assert [t.name for t in r.tools] == ["body.look"] and not r.tools[0].is_error
    assert r.first_tool_ms is not None and h1 is not None and abs(h1) > 5


def test_guest_owner_only_op_is_denied_by_the_hook(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("tool", "body.places", {"op": "name_here", "name": "kitchen"}), ("text", "No.")]])
        await s.app.hear("name this place kitchen")
        ev = [e for e in s.app.events if e["kind"] == "policy"]
        places = s.body.devices.places.list()
        await s.close()
        return ev, places
    ev, places = run(main())
    assert ev and ev[0]["decision"] == "deny" and "owner" in ev[0]["reason"]
    assert "kitchen" not in places


def test_local_stop_during_go_stops_at_once_and_interrupts(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("tool", "body.posture", {"pose": "stand"}),
                                    ("tool", "body.go", {"distance_cm": 60}), ("text", "Done.")]])
        task = s.app.submit("go forward")
        while not any(e["kind"] == "tool_start" and e["name"] == "body.go" for e in s.app.events):
            await asyncio.sleep(0.02)
        await asyncio.sleep(0.8)
        t = time.monotonic()
        r = await s.app.hear("Stop!")
        ms = (time.monotonic() - t) * 1000
        await asyncio.wait_for(task, 20)
        await asyncio.sleep(1.0)
        st = s.body.state
        out = (r, ms, st.x_mm, st.posture, FakeClient.instances[0].interrupts)
        await s.close()
        return out
    r, ms, x, posture, interrupts = run(main())
    assert r.local == "stop" and ms < 200
    assert x < 400 and posture == "sit" and interrupts >= 1


def test_model_process_death_gives_safe_state_and_offline_fallback(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("tool", "body.posture", {"pose": "stand"}), ("die",)]])
        r = await s.app.hear("stand up")
        st = s.body.state.posture
        FakeClient.connect_fails = True
        r2 = await s.app.hear("what time is it")
        await s.app.speech_done()
        out = (r, st, r2, list(s.said), s.app.connected, [e["kind"] for e in s.app.events])
        await s.close()
        return out
    r, posture, r2, said, connected, kinds = run(main())
    assert r.error and "exited" in r.error
    assert "model_lost" in kinds and "safe_state" in kinds and posture == "sit" and not connected
    assert any("offline" in x.lower() for x in said)
    assert r2.local == "offline" and r2.text


def test_stall_timer_detects_a_hung_connection(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("text", "Let me see."), ("hang",)]], stall_s=0.5)
        t = time.monotonic()
        r = await s.app.hear("think about it")
        out = (r, time.monotonic() - t, [e["kind"] for e in s.app.events])
        await s.close()
        return out
    r, dt, kinds = run(main())
    assert "no answer" in (r.error or "") and dt < 3 and "safe_state" in kinds


def test_spend_meter_and_cap(tmp_path):
    async def main():
        cap = load_spec()["brain"]["policy_defaults"]["monthly_spend_cap_usd"]       # revision B: USD 30
        s = await stack(tmp_path, [[("text", "Hi."), ("result", {"total_cost_usd": cap + 1.0, "usage": {}})]])
        await s.app.hear("hi")
        r2 = await s.app.hear("hi again")
        out = (s.policy.spend.may_spend(), r2.local)
        await s.close()
        return out
    may, local = run(main())
    assert may is False and local == "spend_cap"


def test_context_guard_and_photo_recycle_the_session(tmp_path):
    async def main():
        big = {"input_tokens": 10, "cache_read_input_tokens": 50000, "output_tokens": 5}
        s = await stack(tmp_path, [[("text", "Hi."), ("result", {"total_cost_usd": 0.001, "usage": big})],
                                   [("tool", "body.see", {"mode": "glance"}), ("text", "A desk.")],
                                   [("text", "Still here.")]])
        await s.app.hear("hi")
        await asyncio.sleep(0.2)
        await s.app.hear("what do you see")
        await asyncio.sleep(0.2)
        await s.app.hear("and now")
        out = ([e["reason"] for e in s.app.events if e["kind"] == "session_recycle"], len(FakeClient.instances),
               FakeClient.instances[-1].options.system_prompt)
        await s.close()
        return out
    reasons, n, prompt = run(main())
    assert any("context guard" in r for r in reasons) and "photo in history" in reasons
    assert n == 3 and "Recent conversation" in prompt


def test_barge_in_interrupts_then_runs_the_new_turn(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("text", "One."), ("sleep", 5), ("text", "Two.")], [("text", "New answer.")]])
        first = s.app.submit("tell me a long story")
        await asyncio.sleep(0.3)
        r2 = await s.app.hear("actually, what is the time")
        r1 = await first
        out = (r1, r2, FakeClient.instances[0].interrupts)
        await s.close()
        return out
    r1, r2, interrupts = run(main())
    assert interrupts >= 1 and r1.interrupted and "Two." not in r1.spoken
    assert r2.spoken == ["New answer."]


def test_confirm_question_answered_by_a_crown_hold_not_a_spoken_yes(tmp_path):
    """Revision C (Q26, founder decision 27): a spoken yes does not send anything. The send is allowed by a crown
    hold of at least 1.0 s after the question (a tap does not count) or by the paired phone. Rewritten from the
    revision B test, in which "yes, go ahead" allowed the send."""
    async def main():
        s = await stack(tmp_path, [])
        s.policy.unlock_owner("local_page")
        decision = asyncio.create_task(s.policy.authorize("mcp__mail__send_email", {"to": "x"}))
        while not any(e["kind"] == "confirm_asked" for e in s.app.events):
            await asyncio.sleep(0.01)
        await s.app.speech_done()
        r = await s.app.hear("yes, go ahead")
        pending = not decision.done()
        await s.app.speech_done()                       # how to answer is said once; the hold comes after it
        tap = s.app.crown_hold(0.5)
        hold = s.app.crown_hold(1.2)
        d = await decision
        await s.app.speech_done()
        out = (r.local, pending, tap, hold, d.behavior, list(s.said))
        await s.close()
        return out
    local, pending, tap, hold, behavior, said = run(main())
    assert local == "confirm_ignored" and pending and tap == "too_short" and hold == "allowed"
    assert behavior == "allow" and any("Hold my crown to allow it" in x for x in said)
    # round 6, fix round 2 (Y05): the reminder as the second review worded it (was "doesn't send anything or allow it")
    assert "A spoken yes doesn't allow it." in " ".join(said).replace("\u2019", "'")


def test_confirm_by_phone_and_a_spoken_yes_only_for_forget(tmp_path):
    """Revision C (Q26): the paired phone answers any question; a spoken yes answers a forget (it stays on the
    robot and can be undone for 7 days); unlocking a door needs the phone, a crown hold is not enough."""
    async def main():
        s = await stack(tmp_path, [])
        s.policy.unlock_owner("local_page")
        out = []
        for tool, args, answer in (("mcp__mail__send_email", {"to": "y"}, "phone"),
                                   ("mcp__memory__forget", {"text": "the cake"}, "voice"),
                                   ("mcp__homeassistant__lock_unlock", {"entity_id": "lock.front"}, "crown")):
            n = sum(e["kind"] == "confirm_asked" for e in s.app.events)
            decision = asyncio.create_task(s.policy.authorize(tool, args))
            while sum(e["kind"] == "confirm_asked" for e in s.app.events) == n:
                await asyncio.sleep(0.01)
            await s.app.speech_done()
            if answer == "phone":
                s.app.phone_answer(True)
            elif answer == "voice":
                await s.app.hear("yes, forget it")          # a bare "yes" is in the question: taken as its echo
            else:
                out.append(s.app.crown_hold(1.5))
                s.app.phone_answer(False)
            out.append((await decision).behavior)
        await s.close()
        return out
    assert run(main()) == ["allow", "allow", "phone_only", "deny"]


def test_say_is_hidden_and_tools_load_up_front(tmp_path):
    async def main():
        s = await stack(tmp_path, [])
        opts = FakeClient.instances[0].options
        out = (sorted(s.app.handlers), opts.mcp_servers["body"].get("alwaysLoad"), opts.tools, opts.permission_mode,
               opts.allowed_tools)
        await s.close()
        return out
    handlers, always, tools, mode, allowed = run(main())
    assert "body.say" not in handlers and "body.look" in handlers and len([h for h in handlers if h.startswith("body.")]) == 15
    assert {"memory.remember", "memory.recall", "memory.forget", "mind.skill", "mind.delegate"} <= set(handlers)
    assert always is True and tools == [] and mode == "default" and allowed == []


def test_routing_file_matches_spec_and_is_the_only_model_source():
    cfg = load_config()
    rows = load_spec()["brain"]["model_routing"]
    # revision B: the spec names the roles by size only and leaves every identifier to this package's
    # configuration (data/model_routing.json), the one file here that names models
    assert [r["model"] for r in rows] == ["the small fast model", "the mid-size model", "the large model",
                                          "the largest model"]
    assert {r["id"] for r in rows} == {"set in the brain configuration"}
    used = [cfg.role(r).model for r in ("voice", "agent", "deep")]
    assert len(set(used)) == 3 and all(isinstance(m, str) and m for m in used)
    assert cfg.role("voice").sdk_kwargs()["thinking"] == {"type": "disabled"}
    assert cfg.role("voice").context_guard_tokens == 30000


def test_memory_book_and_persona_files(tmp_path):
    book = MemoryBook(tmp_path / "m")
    assert memory_call(book, "remember", {"kind": "people", "note": "Omar likes tea"})[0].startswith("Noted")
    assert "Omar likes tea" in memory_call(book, "recall", {"query": "omar"})[0]
    assert "people: Omar likes tea" in book.excerpt()
    assert memory_call(book, "forget", {"text": "omar"})[0] == "Forgot 1 note."
    assert memory_call(book, "remember", {"kind": "secrets", "note": "x"})[1] is True
    pdir = tmp_path / "persona"
    (pdir / "skills" / "wind-down").mkdir(parents=True)
    (pdir / "system_prompt.md").write_text("You are Risha (test persona).")
    (pdir / "expressions.json").write_text(json.dumps({"joy": {}, "sleepy": {}}))
    (pdir / "skills" / "wind-down" / "SKILL.md").write_text("---\nname: wind-down\ndescription: Evening routine\n---\nDim.")
    cfg = load_config(persona_dir=str(pdir), skills_dirs=[])
    p = load_persona(cfg.persona_dir, cfg.skills_dirs)
    assert p.prompt == "You are Risha (test persona)." and p.sources["prompt"].endswith("system_prompt.md")
    assert [s.name for s in p.skills] == ["wind-down"] and p.skills[0].description == "Evening routine"
    p2 = load_persona(tmp_path / "missing", [])
    assert p2.sources["prompt"] == "built-in default" and "Risha" in p2.prompt


def test_sentence_chunker():
    c = SentenceChunker(40)
    out = c.feed("Sure, standing up. Now ") + c.feed("rolling, slowly, carefully, all the way to the edge, then") + c.flush()
    assert out[0] == "Sure, standing up." and all(len(x) <= 60 for x in out) and out[-1].endswith("then")


def test_api_key_file_goes_only_to_the_child_environment(tmp_path, monkeypatch):
    keyfile = tmp_path / "anthropic.key"
    keyfile.write_text("dummy-value-for-test\n")
    keyfile.chmod(0o400)
    monkeypatch.setenv("RISHA_API_KEY_FILE", str(keyfile))

    async def main():
        s = await stack(tmp_path, [])
        env = FakeClient.instances[0].options.env
        logged = json.dumps(s.app.events, default=str)
        await s.close()
        return env, logged
    env, logged = run(main())
    assert env.get("ANTHROPIC_API_KEY") == "dummy-value-for-test"
    assert "dummy-value-for-test" not in logged


def test_think_hard_needs_owner_and_a_crown_hold(tmp_path):
    """Revision C (Q26): the deep model costs more; the owner allows it with a crown hold (B: a spoken yes)."""
    async def main():
        s = await stack(tmp_path, [[("text", "Guest answer.")], [("text", "Deep answer.")]])
        r1 = await s.app.hear("think hard about my week")              # guest: stays on the voice model
        s.policy.unlock_owner("local_page")
        t = s.app.submit("think hard about my week")
        while not any(e["kind"] == "confirm_asked" for e in s.app.events):
            await asyncio.sleep(0.01)
        await s.app.speech_done()
        assert s.app.crown_hold(1.2) == "allowed"
        r2 = await t
        out = (r1, r2, getattr(FakeClient.instances[0], "models", []), s.app.config)
        await s.close()
        return out
    r1, r2, models, cfg = run(main())
    assert r1.model == cfg.role("voice").model
    assert r2.model == cfg.role("deep").model and models == [cfg.role("deep").model, cfg.role("voice").model]


def test_hooks_fail_closed_and_connection_loss_follows_the_spec(tmp_path):
    """Revision B: the PreToolUse hook and can_use_tool deny when anything inside them fails (the Agent
    SDK lets a throwing hook fall through to the normal permission flow); connection loss after
    design/spec.json brain.connection_loss_s = 12 s without progress."""
    async def main():
        s = await stack(tmp_path, [])
        stall = s.app.stall_s

        async def broken(*a, **k):
            raise RuntimeError("policy blew up")
        s.app.policy.pre_tool_use_hook = broken
        s.app.policy.can_use_tool = broken
        hook = await s.app._hook({"tool_name": "mcp__body__look", "tool_input": {}}, "tu1", None)
        perm = await s.app._can_use_tool("mcp__body__look", {}, None)

        def bad_emit(*a, **k):
            raise RuntimeError("event log blew up")
        s.app.emit = bad_emit
        hook2 = await s.app._hook({"tool_name": "mcp__body__look", "tool_input": {}}, "tu2", None)
        await s.close()
        return stall, hook, perm, hook2
    stall, hook, perm, hook2 = run(main())
    assert stall == load_spec()["brain"]["connection_loss_s"] == 12
    assert hook["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert hook2["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert getattr(perm, "behavior", None) == "deny"


def test_m201_app_start_survives_a_tidy_that_raises_value_error(tmp_path, monkeypatch):
    """CHECK-MIND M201: a bad file that makes the retention tidy raise ValueError (UnicodeDecodeError is one) never
    stops start(): the app starts, the lag watch runs, and a turn is spoken."""
    def bad(*a, **k):
        raise ValueError("bad file")
    monkeypatch.setattr(MemoryBook, "tidy", bad)

    async def main():
        s = await stack(tmp_path, [[("text", "Still here.")]])
        alive = s.app._lag_task is not None and not s.app._lag_task.done()
        r = await s.app.hear("hi")
        await s.app.speech_done()
        await s.close()
        return alive, r
    alive, r = run(main())
    assert alive and r.spoken == ["Still here."]
