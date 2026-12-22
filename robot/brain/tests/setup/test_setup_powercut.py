"""Round 7, stage S1 (set-up side): the power-cut walk. A scripted session (first phone, unlock, a second phone
approved, a rename, a removal, 'sign out every phone' with its crown hold) is run once to count every point where
setupd writes (each step of every atomic write and every synced audit line); then it is run again once per point
with the power cut there, and setupd is restarted on what is on disk. After every cut: the store loads (never
DAMAGED, never empty once a phone was paired), no phone is half paired (every entry whole), no credential exists
without its `pair_ok` audit line, and no revoked credential signs in."""
import hashlib
import json

import pytest

from risha_setup.store import PowerCut
from setup_rig import Phone, Rig, pair_first, pair_later, run, unlock


class Cutter:
    def __init__(self, at=None):
        self.at, self.n, self.points = at, 0, []

    def __call__(self, step, what):
        self.n += 1
        self.points.append((step, what.rsplit("/", 1)[-1]))
        if self.at is not None and self.n >= self.at:          # once the power is gone, nothing more is written
            raise PowerCut(f"{step} {what}")


async def script(rig, phones):
    a = await pair_first(rig, "A")
    phones["A"] = a
    await unlock(a)
    b = await pair_later(rig, a, "B", "192.168.1.21")
    phones["B"] = b
    bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
    await b.post("/api/phones/rename", {"phone": bid, "name": "B2"})
    await unlock(a)
    c = await pair_later(rig, a, "C", "192.168.1.22")
    phones["C"] = c
    await unlock(a)
    await a.post("/api/phones/remove", {"phone": bid})
    await rig.tick(11)
    await unlock(a)
    await a.post("/api/phones/sign-out-all", {"confirm": True})
    await rig.hold(3.0)
    await a.get("/api/session")


def check_after(rig):
    core = rig.core
    assert not core.phones.damaged
    oks = {l.get("phone") for l in core.audit.lines() if l["kind"] == "pair_ok"}
    for p in core.phones.entries():
        assert p["id"].startswith("p_") and p["name"] and p.get("paired_at") and "paired_seq" in p
        assert p.get("cred_sha256") or p.get("lapsed") or p.get("revoked")
        assert p["id"] in oks, "a credential without its audit line"


def run_once(at):
    async def go():
        import shutil
        import tempfile
        from pathlib import Path
        cut = Cutter(at)
        root = Path(tempfile.mkdtemp(prefix="rscut"))
        phones = {}
        cut_happened = False
        rig = None
        try:
            try:
                rig = Rig(data_root=root / "data", fault=cut)
            except PowerCut:
                cut_happened = True
            if rig is not None:
                await rig.start_mind()
                try:
                    await script(rig, phones)
                except PowerCut:
                    cut_happened = True
                except AssertionError:
                    if cut.at is None or cut.n < cut.at:
                        raise
                    cut_happened = True                     # the script noticed the dead process first
                try:
                    await rig.close()
                except PowerCut:
                    cut_happened = True
                rig.cleanup()
            # the robot restarts on what is on disk
            rig = Rig(data_root=root / "data")
            check_after(rig)
            stored = any(l["kind"] == "pair_ok" for l in rig.core.audit.lines()) and (
                rig.core.dir / "phones.json").exists()
            if stored:
                assert rig.core.phones.count() >= 1, "a store that held phones came back empty"
            # every credential the phones hold either signs in to a phone in the store or is refused
            entries = {p.get("cred_sha256"): p for p in rig.core.phones.entries()}
            for name, ph in phones.items():
                cred = ph.cookies.get("__Host-risha")
                if not cred:
                    continue
                r = await Phone(rig).get("/api/session", cookies={"__Host-risha": cred})
                h = hashlib.sha256(cred.encode()).hexdigest()
                if h in rig.core.phones.revoked:
                    assert r.status == 401, (name, "a revoked credential signed in")
                if r.status == 200:
                    assert h in entries
            return cut.n, cut.points, cut_happened
        finally:
            if rig is not None:
                rig.cleanup()
            shutil.rmtree(root, ignore_errors=True)
    return run(go())


def test_power_cut_at_every_write_point():
    total, points, cut = run_once(None)
    assert not cut and total > 40
    print(f"write points: {total}")
    failures = []
    for at in range(1, total + 1):
        try:
            n, _, happened = run_once(at)
            assert happened
        except AssertionError as e:
            failures.append((at, points[at - 1], str(e)[:200]))
    assert not failures, failures
