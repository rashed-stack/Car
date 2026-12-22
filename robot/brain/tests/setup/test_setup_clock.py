"""Round 7, stage S1 (set-up side): the clock rules (design 1.6, 2.14; DS04, DC02; CH-05, CH-08)."""
import json
import re
from pathlib import Path

from risha_setup import config as C
from risha_setup.clock import FakeClock
from setup_rig import Phone, Rig, pair_first, run, unlock

DAY = 86400


def scenario(fn, **kw):
    async def go():
        rig = Rig(**kw)
        try:
            await rig.start_mind()
            return await fn(rig)
        finally:
            await rig.close()
            rig.cleanup()
    return run(go())


def test_set_back_clock_never_keeps_a_credential_alive():
    async def t(rig):
        ph = await pair_first(rig)
        await rig.tick(60 * DAY, step=6 * 3600)
        rig.clock.set_wall(rig.clock.wall() - 365 * DAY)          # someone sets the clock back a year
        await rig.tick(31 * DAY, step=6 * 3600)
        assert (await ph.get("/api/session")).status == 401
    scenario(t)


def test_forward_jump_while_running_lapses_nothing():
    async def t(rig):
        ph = await pair_first(rig)
        rig.clock.set_wall(rig.clock.wall() + 100 * DAY)          # a forged time answer
        await rig.tick(2 * 3600, step=600)
        assert (await ph.get("/api/session")).status == 200
        jumps = [l for l in rig.core.audit.lines() if l["kind"] == "clock_jump"]
        assert jumps and jumps[0]["direction"] == "forward" and jumps[0]["size_s"] >= 100 * DAY - 1
        rig.clock.set_wall(rig.clock.wall() - 100 * DAY)          # corrected again: still nothing lapsed
        await rig.tick(3600, step=600)
        assert (await ph.get("/api/session")).status == 200
    scenario(t)


def test_set_back_while_running_keeps_nothing_alive():
    async def t(rig):
        ph = await pair_first(rig)
        rig.clock.set_wall(rig.clock.wall() - 100 * DAY)
        await rig.tick(90 * DAY + 2 * 3600, step=6 * 3600)
        assert (await ph.get("/api/session")).status == 401
    scenario(t)


def test_off_time_counts_once_at_start():
    async def t(rig):
        ph = await pair_first(rig)
        await rig.tick(80 * DAY, step=6 * 3600)
        await ph.get("/api/session")                                # used on day 80
        rig.core.stop()
        # off for 89 days: on at start, 89 days have passed since that use
        rig.clock = FakeClock(wall=rig.clock.wall() + 89 * DAY, mono=50.0)
        rig.restart()
        rig.core.clock = rig.clock
        assert (await Phone(rig).get("/api/session", cookies=ph.cookies)).status == 200
        rig.core.stop()
        rig.clock = FakeClock(wall=rig.clock.wall() + 91 * DAY, mono=50.0)
        rig.restart()
        assert any(l["kind"] == "lapse_at_start" for l in rig.core.audit.lines())
        assert (await Phone(rig).get("/api/session", cookies=ph.cookies)).status == 401
    scenario(t)


def test_counted_time_survives_a_restart():
    async def t(rig):
        await pair_first(rig)
        await rig.tick(10 * DAY, step=6 * 3600)
        before = rig.core.lapse.counted()
        rig.core.stop()
        rig.restart()
        assert abs(rig.core.lapse.counted() - before) < 1
    scenario(t)


def test_clock_file_lost_falls_back_without_lapsing():
    async def t(rig):
        ph = await pair_first(rig)
        await rig.tick(30 * DAY, step=6 * 3600)
        await ph.get("/api/session")
        used = rig.core.phones.entries()[0]["last_used_counted"]
        rig.core.stop()
        for n in ("clock.json", "clock.json.prev"):
            (rig.core.dir / n).write_text("{bad")
        rig.restart()
        assert rig.core.lapse.counted() >= used
        assert (await Phone(rig).get("/api/session", cookies=ph.cookies)).status == 200
        assert any(l["kind"] == "store_fallback" and l.get("file") == "clock.json" for l in rig.core.audit.lines())
    scenario(t)


def test_windows_ignore_the_wall_clock():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        rig.clock.set_wall(rig.clock.wall() - DAY)               # a set-back lengthens nothing
        await rig.tick(C.WINDOW_S)
        assert rig.core.state() == "IDLE"
        await unlock(a)
        rig.clock.set_wall(rig.clock.wall() - DAY)
        await rig.tick(C.FRESH_S + 1, step=10)
        assert (await a.post("/api/phones/pair-new")).status == 403
        rig.clock.set_wall(rig.clock.wall() - DAY)
        await rig.tick(C.UNLOCK_S, step=60)
        assert (await a.get("/api/session")).json["unlock"]["mine"] is False
    scenario(t)


def test_no_direct_time_calls():
    pkg = Path(__file__).resolve().parents[2] / "risha_setup"
    for p in pkg.rglob("*.py"):
        if p.name == "clock.py":
            continue
        text = p.read_text()
        for pat in (r"time\.time\(", r"time\.monotonic\(", r"time\.clock_gettime\(", r"datetime\.now\(",
                    r"datetime\.utcnow\(", r"\bperf_counter\(", r"loop\.time\("):
            assert not re.search(pat, text), (p.name, pat)
