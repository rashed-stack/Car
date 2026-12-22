"""Round 7, stage S1 (set-up side): setupd needs no internet (spec processes[7]; KEY-08, HSE-11, OTH-02)."""
import re
import socket
from pathlib import Path

from setup_rig import Phone, Rig, pair_first, pair_later, run, unlock


def test_no_outbound_connection(monkeypatch):
    seen = []
    real_connect, real_connect_ex = socket.socket.connect, socket.socket.connect_ex

    def guard(self, addr):
        if self.family == socket.AF_UNIX or (isinstance(addr, tuple) and addr[0] in ("127.0.0.1", "::1")):
            return
        seen.append(addr)
        raise OSError("outbound connection refused by the test")

    def connect(self, addr):
        guard(self, addr)
        return real_connect(self, addr)

    def connect_ex(self, addr):
        guard(self, addr)
        return real_connect_ex(self, addr)
    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)

    async def go():
        rig = Rig()
        try:
            await rig.start_mind()
            a = await pair_first(rig, "A")
            await unlock(a)
            await pair_later(rig, a, "B", "192.168.1.21")
            await a.get("/api/activity")
            await rig.tick(3700, step=600)
        finally:
            await rig.close()
            rig.cleanup()
    run(go())
    assert seen == []


def test_no_network_client_in_the_package():
    pkg = Path(__file__).resolve().parents[2] / "risha_setup"
    for p in pkg.rglob("*.py"):
        text = p.read_text()
        for mod in ("urllib.request", "http.client", "httpx", "requests", "aiohttp", "smtplib", "ftplib"):
            assert not re.search(rf"^\s*(import|from)\s+{re.escape(mod)}\b", text, re.M), (p.name, mod)
        assert "create_connection(" not in text, p.name
        assert "open_connection(" not in text.replace("open_unix_connection(", ""), p.name      # only the Unix socket
    for p in list(pkg.rglob("*.js")) + list(pkg.rglob("*.css")) + list(pkg.rglob("*.json")):
        text = p.read_text()
        assert not re.search(r"(https?:)?//[a-z0-9.-]+\.[a-z]{2,}", text.replace("https://risha.local", "")), p.name
