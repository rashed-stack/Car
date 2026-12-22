"""Round 7, decision 19 (U3-10 of the round 7 map; ROUND-6-MIND.md section 8 item 7): a background task the owner
started that is still running when the owner's unlock ends is cancelled. Nothing of its result is spoken, shown or
kept (not in the event log, the memory, the notices or any file of the robot's state); the owner gets a notice that
names the task only. A task that ends before the lock is spoken as before. Before round 7 the robot said the owner's
mail aloud to whoever was in the room 1.2 s after the lock (reproduced by the round 7 map's script)."""
import asyncio
import json

from fake_client import FakeClient  # noqa: F401
from test_app_session import run, stack

from risha_brain.app import session as S

SECRET = "Your newest mail is from the bank: the 4,000 transfer to the landlord cleared."
SECRET_WORDS = ("bank", "transfer", "landlord", "4,000", "four thousand")


def _scripts(wait=1.5):
    return [
        [("tool", "mind.delegate", {"task": "read my newest mail and tell me what it says", "label": "mail"}),
         ("text", "On it.")],
        [("sleep", wait), ("text", SECRET)],
        [("text", "Hello.")],
    ]


def _files_text(root):
    out = []
    for p in root.rglob("*"):
        if p.is_file():
            try:
                out.append(p.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                pass
    return "\n".join(out)


def _notices(s):
    p = s.app.state_dir / "owner_notices.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def _check_nothing_kept(s, said, tmp_path):
    assert said == ["Risha: On it."], said
    for e in s.app.events:
        blob = json.dumps(e, ensure_ascii=False)
        assert not any(w in blob for w in SECRET_WORDS), e
    files = _files_text(tmp_path)
    assert not any(w in files for w in SECRET_WORDS)
    dd = [e for e in s.app.events if e["kind"] == "delegate_done"]
    assert dd and dd[-1]["cancelled"] and not dd[-1]["ok"] and dd[-1]["text"] == ""
    assert dd[-1]["reason"] == S.BG_UNLOCK_ENDED
    assert any(e["kind"] == "delegate_cancelled" and e["reason"] == S.BG_UNLOCK_ENDED for e in s.app.events)
    notes = [n for n in _notices(s) if n["kind"] == "background_cancelled"]
    assert len(notes) == 1 and notes[0]["text"] == S.bg_unlock_notice("mail"), notes
    assert "'mail'" in notes[0]["text"] and not any(w in notes[0]["text"] for w in SECRET_WORDS)
    assert not s.body.devices.tasks.open()


def test_lock_during_the_task_cancels_it_and_nothing_is_said_or_kept(tmp_path):
    async def main():
        s = await stack(tmp_path, _scripts(), owner=True)
        await s.app.hear("read my newest mail in the background")
        await asyncio.sleep(0.3)
        s.app.policy.lock()
        await s.app.background_done(20)
        await s.app.speech_done()
        await asyncio.sleep(0.3)
        said = list(s.said)
        _check_nothing_kept(s, said, tmp_path)
        await s.close()
        return said
    run(main())


def test_the_unlock_running_out_also_cancels_it(tmp_path):
    async def main():
        s = await stack(tmp_path, _scripts(), owner=True)
        await s.app.hear("read my newest mail in the background")
        await asyncio.sleep(0.3)
        s.app.policy._unlock_until = s.app.policy.clock() - 1.0      # the 30 minutes have run out
        await s.app.background_done(20)
        await s.app.speech_done()
        await asyncio.sleep(0.3)
        _check_nothing_kept(s, list(s.said), tmp_path)
        await s.close()
    run(main())


def test_lock_and_a_new_unlock_before_the_task_ends_still_cancels_it(tmp_path):
    """The unlock the task began in has ended, even if the owner unlocked again before the task finished (the
    periodic check may not have seen the locked moment: the task's own end checks too)."""
    async def main():
        s = await stack(tmp_path, _scripts(), owner=True)
        await s.app.hear("read my newest mail in the background")
        await asyncio.sleep(0.3)
        s.app.policy.lock()
        s.app.policy.unlock_owner("local_page")
        await s.app.background_done(20)
        await s.app.speech_done()
        await asyncio.sleep(0.3)
        _check_nothing_kept(s, list(s.said), tmp_path)
        await s.close()
    run(main())


def test_a_task_that_ends_before_the_lock_is_spoken_as_before(tmp_path):
    async def main():
        s = await stack(tmp_path, _scripts(wait=0.2), owner=True)
        await s.app.hear("read my newest mail in the background")
        await s.app.background_done(20)
        await s.app.speech_done()
        s.app.policy.lock()                                           # the lock comes after the task ended
        await asyncio.sleep(0.5)
        dd = [e for e in s.app.events if e["kind"] == "delegate_done"]
        out = (list(s.said), dd, _notices(s))
        await s.close()
        return out
    said, dd, notes = run(main())
    assert said[-1] == "Risha: Your newest mail is from the bank: the four thousand transfer to the landlord cleared.", said
    assert dd and dd[-1]["ok"] and not dd[-1]["cancelled"] and dd[-1]["text"] == SECRET
    assert not [n for n in notes if n["kind"] == "background_cancelled"]


def test_an_unlock_renewed_while_unlocked_does_not_cancel_it(tmp_path):
    """The owner unlocks again while still unlocked (the time is extended, the unlock never ended): spoken as
    before."""
    async def main():
        s = await stack(tmp_path, _scripts(wait=0.8), owner=True)
        await s.app.hear("read my newest mail in the background")
        await asyncio.sleep(0.3)
        s.app.policy.unlock_owner("local_page")
        await s.app.background_done(20)
        await s.app.speech_done()
        dd = [e for e in s.app.events if e["kind"] == "delegate_done"]
        out = (list(s.said), dd)
        await s.close()
        return out
    said, dd = run(main())
    assert said[-1].endswith("transfer to the landlord cleared."), said
    assert dd and dd[-1]["ok"] and not dd[-1]["cancelled"]


def test_a_guest_starts_no_background_task_so_the_rule_has_nothing_of_theirs_to_cancel(tmp_path):
    """While the robot is locked the delegate tool is not run for a guest (the policy refuses it), so no guest
    task exists for the owner's lock to cut; this pins that, so a change that lets guests delegate meets this
    rule again."""
    async def main():
        s = await stack(tmp_path, [
            [("tool", "mind.delegate", {"task": "find a song about rain", "label": "song"}), ("text", "On it.")],
            [("sleep", 0.8), ("text", "Found one: Rain.")],
        ])
        await s.app.hear("find a song about rain in the background")
        await s.app.background_done(5)
        await s.app.speech_done()
        out = (s.app.policy.role, [e["kind"] for e in s.app.events if e["kind"].startswith("delegate")],
               s.app._bg_owner)
        await s.close()
        return out
    role, kinds, bg_owner = run(main())
    assert role == "guest" and kinds == [] and bg_owner is False


def test_the_tasks_own_end_drops_the_result_even_if_the_periodic_check_never_ran(tmp_path):
    """Two guards: the periodic check (every 10 ms) cancels the task, and the task's own end checks the unlock again
    before anything is said or written (the lock may land between two periodic checks). Here the periodic cancel is
    switched off, so only the second guard acts."""
    async def main():
        s = await stack(tmp_path, _scripts(), owner=True)
        s.app._cancel_background = lambda why: None
        await s.app.hear("read my newest mail in the background")
        await asyncio.sleep(0.3)
        s.app.policy.lock()
        await s.app.background_done(20)
        await s.app.speech_done()
        await asyncio.sleep(0.3)
        _check_nothing_kept(s, list(s.said), tmp_path)
        await s.close()
    run(main())


# ------------------------------------------------------------------ fix round 1 (the lead's N10; M7-103, M7-105, M7-106)

LONG = "Here is a longer sentence that the robot is still saying while the other work ends."


async def _until(cond, timeout=8.0):
    t = asyncio.get_running_loop().time() + timeout
    while not cond():
        assert asyncio.get_running_loop().time() < t, "waited too long"
        await asyncio.sleep(0.005)


def _bg_notices(s):
    return [n["text"] for n in _notices(s) if n["kind"] == "background_cancelled"]


def _no_secret(s, tmp_path):
    for e in s.app.events:
        assert not any(w in json.dumps(e, ensure_ascii=False) for w in SECRET_WORDS), e
    assert not any(w in " ".join(s.said) for w in SECRET_WORDS), s.said
    assert not any(w in _files_text(tmp_path) for w in SECRET_WORDS)
    assert not any(w in " ".join(x for t in s.app.turns for x in t.spoken) for w in SECRET_WORDS)


def _queued(tmp_path, end_unlock, periodic=True, wait=0.2):
    """The task has ended and its result waits behind a long sentence; then the unlock ends."""
    async def main():
        s = await stack(tmp_path, _scripts(wait=wait), owner=True)
        s.app.tts.simulate_time = True
        if not periodic:
            s.app.role_wall_check = lambda: False                  # only the check just before the words are said
        await s.app.hear("read my newest mail in the background")
        s.app.speak(LONG)
        s.app.speak("And this comes after it.")
        await s.app.background_done(20)
        dd = [e for e in s.app.events if e["kind"] == "delegate_done"]
        assert dd and dd[-1]["ok"] and s.app._speech_q.qsize() >= 1  # it did wait in the queue
        s.app.speak("This one is not the task's.")
        end_unlock(s)
        if periodic:
            await asyncio.sleep(0.1)
            assert not any("bank" in x for x in list(s.app._speech_q._queue))      # gone from the queue at once
        s.app.tts.simulate_time = False
        s.app.tts.cancel()
        await _until(lambda: any("not the task's" in x for x in s.said))
        await asyncio.sleep(0.1)
        _no_secret(s, tmp_path)
        assert _bg_notices(s) == [S.bg_unlock_notice("mail")]
        assert any(e["kind"] == "delegate_cancelled" and e["reason"] == S.BG_UNLOCK_ENDED for e in s.app.events)
        order = [x for x in s.said if "after it" in x or "not the task's" in x or "longer sentence" in x]
        assert len(order) == 3 and "longer" in order[0] and "after it" in order[1], s.said    # the rest is said, in order
        assert not s.body.devices.tasks.open()
        await s.close()
    run(main())


def _expire(s):
    s.app.policy._unlock_until = s.app.policy.clock() - 1.0


def _relock(s):
    s.app.policy.lock()
    s.app.policy.unlock_owner("local_page")


def test_a_result_waiting_in_the_speech_queue_is_dropped_at_the_lock(tmp_path):
    _queued(tmp_path, lambda s: s.app.policy.lock())


def test_a_waiting_result_is_dropped_when_the_unlock_runs_out(tmp_path):
    _queued(tmp_path, _expire)


def test_a_waiting_result_is_dropped_after_a_lock_and_a_new_unlock(tmp_path):
    _queued(tmp_path, _relock)


def test_a_waiting_result_is_checked_again_just_before_it_is_said(tmp_path):
    _queued(tmp_path, lambda s: s.app.policy.lock(), periodic=False)


def test_a_waiting_result_is_said_while_the_same_unlock_lasts(tmp_path):
    async def main():
        s = await stack(tmp_path, _scripts(wait=0.2), owner=True)
        s.app.tts.simulate_time = True
        await s.app.hear("read my newest mail in the background")
        s.app.speak(LONG)
        await s.app.background_done(20)
        s.app.policy.unlock_owner("local_page")                      # the same unlock, extended
        await asyncio.sleep(0.05)
        s.app.tts.simulate_time = False
        s.app.tts.cancel()
        await _until(lambda: any("landlord" in x for x in s.said))
        assert _bg_notices(s) == []
        await s.close()
    run(main())


def test_a_result_being_said_at_the_lock_is_cut(tmp_path):
    """The words already said cannot be taken back: the notice says that the robot stopped, not that nothing was said."""
    async def main():
        s = await stack(tmp_path, _scripts(wait=0.1), owner=True)
        cuts = []
        s.app.tts.simulate_time = True
        real = s.app.tts.cancel
        s.app.tts.cancel = lambda: (cuts.append(1), real())
        await s.app.hear("read my newest mail in the background")
        await s.app.background_done(20)
        await _until(lambda: any("landlord" in x for x in s.said))
        s.app.policy.lock()
        await _until(lambda: cuts, 1.0)
        await asyncio.sleep(0.05)
        assert len(cuts) == 1 and not s.app._speaking and _bg_notices(s) == [S.bg_cut_notice("mail")]
        assert not any(w in _bg_notices(s)[0] for w in SECRET_WORDS + ("Nothing",))
        await s.close()
    run(main())


def test_a_result_that_ends_during_a_turn_is_not_kept_in_the_turns_record(tmp_path):
    """The turn that handed the task over still runs when the task ends: its record, written after the lock, does not
    hold the result."""
    async def main():
        scripts = _scripts(wait=0.1)
        scripts[0] += [("sleep", 1.5), ("text", "Anything else?")]
        s = await stack(tmp_path, scripts, owner=True)
        s.app.tts.simulate_time = True
        s.app.speak(LONG)
        turn = asyncio.create_task(s.app.hear("read my newest mail in the background"))
        await _until(lambda: any(e["kind"] == "delegate_done" and e["ok"] for e in s.app.events))
        assert s.app._turn_active and s.app._speech_q.qsize() >= 1
        s.app.policy.lock()
        res = await turn
        assert res.spoken and not any("bank" in x for x in res.spoken), res.spoken
        s.app.tts.simulate_time = False
        s.app.tts.cancel()
        await asyncio.sleep(0.2)
        _no_secret(s, tmp_path)
        await s.close()
    run(main())


def _lock_in_board_update(tmp_path, periodic, state="done", delay=0.3):
    async def main():
        s = await stack(tmp_path, _scripts(wait=0.2), owner=True)
        real, hits = s.app.toolbox.call_tool, []
        if not periodic:
            s.app._cancel_background = lambda why: None

        async def slow(name, args):
            if name == "task" and args.get("state") == state:
                hits.append(1)
                await asyncio.sleep(0.05)
                s.app.policy.lock()                                 # the lock lands while the board is updated
                await asyncio.sleep(delay)
            return await real(name, args)
        s.app.toolbox.call_tool = slow
        await s.app.hear("read my newest mail in the background")
        await s.app.background_done(20)
        await s.app.speech_done()
        await asyncio.sleep(0.2)
        assert hits == [1]
        _check_nothing_kept(s, list(s.said), tmp_path)
        assert s.body.devices.tasks.finished[-1]["state"] == "failed"
        n = [e for e in s.app.events if e["kind"] == "delegate_done"]
        assert len(n) == 1
        assert sum(e["kind"] == "delegate_cancelled" for e in s.app.events) == 1
        await s.close()
    run(main())


def test_a_lock_during_the_board_update_leaves_the_notice_the_event_and_a_closed_task(tmp_path):
    _lock_in_board_update(tmp_path, periodic=True)


def test_a_lock_during_the_board_update_is_seen_without_the_periodic_check(tmp_path):
    _lock_in_board_update(tmp_path, periodic=False)


def test_a_board_update_that_hangs_is_given_up_after_the_lock(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "BG_BOARD_WAIT_S", 0.2)
    _lock_in_board_update(tmp_path, periodic=True, delay=60)


def test_a_lock_while_the_task_is_being_handed_over_starts_nothing(tmp_path):
    async def main():
        s = await stack(tmp_path, _scripts(wait=0.2), owner=True)
        real = s.app.toolbox.call_tool

        async def slow(name, args):
            r = await real(name, args)
            if name == "task" and args.get("state") == "start":
                s.app.policy.lock()
                await asyncio.sleep(0.05)
            return r
        s.app.toolbox.call_tool = slow
        await s.app.hear("read my newest mail in the background")
        await asyncio.sleep(0.5)
        assert s.app._bg is None and not s.body.devices.tasks.open()
        assert not any(e["kind"] == "delegate" for e in s.app.events)
        _no_secret(s, tmp_path)
        r = await s.app._delegate_tool({"task": "read my newest mail", "label": "mail"})     # locked before it got here
        assert r["is_error"] and s.app._bg is None
        await s.close()
    run(main())


def test_the_task_itself_is_cancelled_at_the_lock_not_only_its_result(tmp_path):
    """M7-106: decision 19 says cancelled: the worker, which would run for 6 more seconds, has ended (its model
    connection is closed) within a moment of the lock, and none of its later steps runs."""
    async def main():
        scripts = _scripts()
        scripts[1] = [("sleep", 0.2), ("sleep", 6.0), ("tool", "body.task", {"state": "progress", "label": "late"}),
                      ("text", SECRET)]
        s = await stack(tmp_path, scripts, owner=True)
        await s.app.hear("read my newest mail in the background")
        await asyncio.sleep(0.3)
        assert not s.app._bg.done()
        s.app.policy.lock()
        await _until(s.app._bg.done, 1.0)
        assert not any(e["kind"] == "tool_start" and "late" in json.dumps(e) for e in s.app.events)
        _check_nothing_kept(s, list(s.said), tmp_path)
        await s.close()
    run(main())


def test_a_question_of_the_background_task_is_not_asked_after_the_lock(tmp_path):
    """The worker's own permission question holds the first words of what it would send: waiting in the queue at the
    lock, it is dropped like the result."""
    async def main():
        s = await stack(tmp_path, _scripts(wait=3.0), owner=True)
        s.app.tts.simulate_time = True
        await s.app.hear("read my newest mail in the background")
        s.app.speak(LONG)
        ask = asyncio.create_task(s.app._bg_can_use_tool("mcp__mail__send_email", {"to": "Sam", "body": "zebra42"}))
        await _until(lambda: any(e["kind"] == "confirm_asked" for e in s.app.events))
        s.app.policy.lock()
        await asyncio.sleep(0.1)
        s.app.tts.simulate_time = False
        s.app.tts.cancel()
        await asyncio.sleep(0.2)
        assert not any("zebra42" in x for x in s.said), s.said
        # house step, fix round 1 (U7-08): the lock itself answered it with no; a later yes finds no question
        assert s.app.phone_answer(True) is False
        assert (await ask).behavior == "deny"
        # the same question from the person's own turn is an ordinary one
        assert type(s.app._owner_speech("x", "mail")) is S.OwnerSpeech
        await s.close()
    run(main())


def test_a_tool_call_of_the_task_that_arrives_after_the_lock_is_not_run(tmp_path):
    """Allowed a moment before the lock, run a moment after it: nothing is stored or logged."""
    async def main():
        s = await stack(tmp_path, _scripts(wait=3.0), owner=True)
        s.app._cancel_background = lambda why: None                   # before the periodic check gets to it
        await s.app.hear("read my newest mail in the background")
        await asyncio.sleep(0.1)
        tools = s.app._bg_handlers
        assert "bg.body.task" in tools and any(k.startswith("memory.") for k in tools), sorted(tools)
        assert not (await tools["bg.body.task"]({"state": "progress", "label": "mail", "progress": 0.5})).get("is_error")
        s.app.policy.lock()
        n = len(s.app.events)
        for name in tools:
            r = await tools[name]({"text": SECRET, "label": SECRET, "state": "progress", "file": "people"})
            assert r["is_error"] and "unlock has ended" in r["content"][0]["text"], name
        assert not any(e["kind"] in ("tool_start", "tool_end") for e in s.app.events[n:])
        _no_secret(s, tmp_path)
        s.app._bg.cancel()
        await s.close()
    run(main())


# ------------------------------------------------------------------ fix round 2 (the lead's N12; M7-1R01): the task board

NOTE = "mail from the bank: zebra42"


def _worker_notes(state="progress", wait=0.1, extra=()):
    return [[("tool", "mind.delegate", {"task": "read my newest mail and tell me what it says", "label": "mail"}),
             ("text", "On it.")],
            [("tool", "body.task", {"state": state, "label": NOTE, "progress": 0.5}), *extra, ("sleep", wait),
             ("text", "All read.")]]


def _prompts():
    return [p for c in FakeClient.instances for p in c.prompts]


def _nowhere(s, tmp_path, word="zebra42"):
    assert not [t for t in s.body.devices.tasks.open() + s.body.devices.tasks.finished if word in json.dumps(t, default=str)]
    assert not any(word in p for p in _prompts()), _prompts()
    assert not [e for e in s.app.events if word in json.dumps(e, default=str)]
    assert not [e for e in s.app.policy.audit.entries if word in json.dumps(e, default=str)]
    assert not any(word in str(t.as_dict()) for t in s.app.turns)
    assert word not in _files_text(tmp_path)


def _guest_turn(tmp_path, end_unlock, state="progress", running=True, speech_before=False):
    """The re-check's case, all the way to the prompt that the guest's turn sends to the model."""
    async def main():
        s = await stack(tmp_path, _worker_notes(state, wait=3.0 if running else 0.05), owner=True)
        await s.app.hear("read my newest mail in the background")
        await _until(lambda: any(e["kind"] == "tool_end" and e["name"] == "body.task" for e in s.app.events))
        assert running == (not s.app._bg.done()) or not running
        if running:
            assert [t["label"] for t in s.body.devices.tasks.open()] == ["mail"]      # its own name, its progress
            assert s.body.devices.tasks.open()[0]["progress"] == 0.5
        else:
            await s.app.background_done(5)
            assert not s.body.devices.tasks.open()
        end_unlock(s)
        if speech_before:                                             # no loop period in between
            FakeClient.scripts = [[("text", "Hi.")]]
            await s.app.hear("hello, what were you doing?")
        await asyncio.sleep(0.3)
        FakeClient.scripts = [[("text", "Hi.")]]
        n = len(_prompts())
        await s.app.hear("hello, what were you doing?")
        assert len(_prompts()) == n + 1 and "role guest" in _prompts()[-1], _prompts()[-1]
        _nowhere(s, tmp_path)
        await s.close()
    run(main())


def test_n12_a_note_of_a_running_task_never_reaches_the_guests_prompt(tmp_path):
    _guest_turn(tmp_path, lambda s: s.app.policy.lock())


def test_n12_a_note_of_a_task_that_ended_before_the_lock_never_reaches_it(tmp_path):
    _guest_turn(tmp_path, lambda s: s.app.policy.lock(), running=False)


def test_n12_a_note_when_the_unlock_runs_out(tmp_path):
    _guest_turn(tmp_path, _expire)


def test_n12_a_guest_who_speaks_at_the_very_moment_of_the_lock(tmp_path):
    _guest_turn(tmp_path, lambda s: s.app.policy.lock(), speech_before=True)


def test_n12_a_note_marked_done_is_not_kept_either(tmp_path):
    for i, state in enumerate(("start", "done", "failed")):
        (tmp_path / str(i)).mkdir()
        _guest_turn(tmp_path / str(i), lambda s: s.app.policy.lock(), state=state)


def test_n12_the_real_path_of_the_workers_task_tool(tmp_path):
    """The agent library runs the worker's tools on a task of its own (the fake client does not): the worker's own
    handler, the hook and the permission callback, called from outside the worker's task."""
    async def main():
        s = await stack(tmp_path, _scripts(wait=3.0), owner=True)
        await s.app.hear("read my newest mail in the background")
        await _until(lambda: "bg.body.task" in s.app._bg_handlers)
        call = {"state": "done", "label": NOTE, "progress": 0.7}
        out = await s.app._bg_hook({"tool_name": "mcp__body__task", "tool_input": dict(call)})
        assert out["hookSpecificOutput"]["permissionDecision"] == "allow"
        assert (await s.app._bg_can_use_tool("mcp__body__task", dict(call))).behavior == "allow"
        r = await s.app._bg_handlers["bg.body.task"](dict(call))
        assert not r.get("is_error") and "zebra42" not in json.dumps(r)
        t, = s.body.devices.tasks.open()                              # still open: the task's end is not the worker's to say
        assert (t["label"], t["progress"]) == ("mail", 0.7)
        assert not S._FROM_BACKGROUND.get()
        _nowhere(s, tmp_path)
        s.app._board_failed("mail")                                   # closed by a hold: a late call does not open it again
        r = await s.app._bg_handlers["bg.body.task"](dict(call))
        assert r["is_error"] and not s.body.devices.tasks.open()
        s.app._bg.cancel()
        await s.close()
    run(main())


def test_n12_an_entry_of_the_owners_own_turn_leaves_the_board_with_the_unlock(tmp_path):
    """The model of the owner's turn may open an entry itself: it carries its unlock too."""
    async def main():
        s = await stack(tmp_path, [[("tool", "body.task", {"state": "start", "label": NOTE}), ("text", "On it.")]],
                        owner=True)
        await s.app.hear("keep an eye on my mail")
        assert [t["label"] for t in s.body.devices.tasks.open()] == [NOTE]
        assert s.app.body_activity() == [f"task {NOTE}"]              # the owner may hear it
        s.app.policy.lock()
        assert s.app.body_activity() == ["a task"]                    # before the periodic check: still active, no words
        await asyncio.sleep(0.1)
        assert not s.body.devices.tasks.open() and not s.body.devices.tasks.finished
        FakeClient.scripts = [[("text", "Hi.")]]
        await s.app.hear("hello, what were you doing?")
        assert "role guest" in _prompts()[-1] and "zebra42" not in _prompts()[-1], _prompts()[-1]
        # an entry a guest's turn opened is not the owner's: the next lock leaves it
        s.body.devices.tasks.update("start", "song")
        s.app.policy.unlock_owner("local_page")
        s.app.policy.lock()
        await asyncio.sleep(0.1)
        assert [t["label"] for t in s.body.devices.tasks.open()] == ["song"]
        await s.close()
    run(main())


def test_n12_speech_that_began_in_the_unlock_and_words_that_came_after_it(tmp_path):
    async def main():
        s = await stack(tmp_path, [[("tool", "body.task", {"state": "start", "label": NOTE}), ("text", "On it.")]],
                        owner=True)
        await s.app.hear("keep an eye on my mail")
        await s.app.person_started_speaking()                         # what it held is kept for the words
        assert any("zebra42" in x for x in s.app._early_hold[0])
        s.app.policy.lock()
        await asyncio.sleep(0.05)
        n = len(s.app.events)
        FakeClient.scripts = [[("text", "Hi.")]]
        await s.app.hear("hello, what were you doing?")
        assert "was doing: a task" in _prompts()[-1] and "zebra42" not in _prompts()[-1], _prompts()[-1]
        assert not [e for e in s.app.events[n:] if "zebra42" in json.dumps(e, default=str)]      # nor in its records
        await s.close()
    run(main())


def test_n12_the_prompt_is_checked_again_where_it_is_built(tmp_path):
    """The owner's words were taken in the unlock and wait for their turn; the unlock ends before the prompt is built."""
    async def main():
        s = await stack(tmp_path, [], owner=True)
        s.body.devices.tasks.update("start", NOTE)
        plan = S.plan_turn("hello", True, s.app.config.defaults, s.app.body_activity())
        assert "zebra42" in s.app.state_block(plan=plan)
        s.app.policy.lock()
        line = s.app.state_block(plan=plan)
        assert "was doing: a task" in line and "zebra42" not in line, line
        await s.close()
    run(main())
