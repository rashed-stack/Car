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
