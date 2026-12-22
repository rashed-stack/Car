"""Round 7, stage S1 (set-up side): the real TLS server on 127.0.0.1 (design 2.5, 2.9; spec transport; TLS-01, -03,
-07). uvicorn serves the app; the client is the standard library's ssl module in a thread."""
import asyncio
import hashlib
import http.client
import json
import socket
import ssl

import pytest
import uvicorn

from risha_setup import server as srv
from risha_setup.fakes import FakeNetwork
from setup_rig import Rig, run


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def with_server(fn, allow_loopback=True):
    async def go():
        rig = Rig()
        port = free_port()
        rig.cfg.https_port = port
        rig.cfg.allow_loopback = allow_loopback
        rig.network._addresses = ["192.168.1.50"]
        server = uvicorn.Server(srv.https_config(rig.core, "127.0.0.1", port))
        task = asyncio.create_task(server.serve())
        for _ in range(200):
            if server.started:
                break
            await asyncio.sleep(0.02)
        try:
            return await asyncio.to_thread(fn, rig, port)
        finally:
            server.should_exit = True
            await asyncio.wait_for(task, 10)
            rig.cleanup()
    return run(go())


def client_ctx(**kw):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    for k, v in kw.items():
        setattr(ctx, k, v)
    return ctx


def get(port, path, headers=None, ctx=None):
    c = http.client.HTTPSConnection("127.0.0.1", port, context=ctx or client_ctx(), timeout=5)
    c.request("GET", path, headers={"Host": f"risha.local:{port}", **(headers or {})})
    r = c.getresponse()
    body = r.read()
    c.close()
    return r.status, dict(r.getheaders()), body


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_tls_below_1_2_refused():
    def t(rig, port):
        assert get(port, "/api/facts")[0] == 200
        for v in (ssl.TLSVersion.TLSv1, ssl.TLSVersion.TLSv1_1):
            ctx = client_ctx()
            try:
                ctx.minimum_version = v
                ctx.maximum_version = v
                ctx.set_ciphers("ALL:@SECLEVEL=0")
            except (ValueError, ssl.SSLError):
                continue
            with pytest.raises(ssl.SSLError) as e:
                get(port, "/api/facts", ctx=ctx)
            msg = str(e.value).lower()                     # the server's refusal (an alert or a hang-up), not the client's
            assert ("protocol version" in msg or "eof" in msg) and "no protocols" not in msg and "no cipher" not in msg
        ok = client_ctx()
        ok.minimum_version = ssl.TLSVersion.TLSv1_2
        ok.maximum_version = ssl.TLSVersion.TLSv1_2
        assert get(port, "/api/facts", ctx=ok)[0] == 200
    with_server(t)


def test_plain_http_on_the_tls_port_fails():
    def t(rig, port):
        s = socket.create_connection(("127.0.0.1", port), timeout=5)
        s.sendall(f"GET /api/facts HTTP/1.1\r\nHost: risha.local:{port}\r\n\r\n".encode())
        try:
            data = s.recv(4096)
        except (ConnectionResetError, socket.timeout):
            data = b""
        s.close()
        assert not data.startswith(b"HTTP/")
    with_server(t)


def test_client_sees_the_fingerprint_the_eye_shows():
    def t(rig, port):
        s = socket.create_connection(("127.0.0.1", port), timeout=5)
        tls = client_ctx().wrap_socket(s, server_hostname="risha.local")
        der = tls.getpeercert(binary_form=True)
        tls.close()
        h = hashlib.sha256(der).hexdigest().upper()
        assert h == rig.core.fingerprint_hex
        groups = [h[i:i + 4] for i in range(0, 32, 4)]
        assert rig.core.fingerprint_eye == " ".join(groups[:4]) + "\n" + " ".join(groups[4:])
    with_server(t)


def test_x_forwarded_for_is_ignored():
    def t(rig, port):
        for hdr in ("X-Forwarded-For", "X-Real-IP", "Forwarded"):
            st, h, body = get(port, "/api/facts", headers={hdr: "192.168.1.20"})
            assert st == 403 and json.loads(body)["why"] == "peer", hdr      # the peer is 127.0.0.1, still refused
    with_server(t, allow_loopback=False)


def test_binds_only_the_network_ports_addresses():
    rig = Rig(network=FakeNetwork(addresses=["192.168.1.50", "10.42.0.1"],
                                  interfaces={"wlan0": ["192.168.1.50"], "ap0": ["10.42.0.1"]}))
    try:
        servers = srv.servers(rig.core, https_port=8443, http_port=8080)
        hosts = sorted({(s.config.host, s.config.port) for s in servers})
        assert hosts == [("10.42.0.1", 8080), ("10.42.0.1", 8443), ("192.168.1.50", 8080), ("192.168.1.50", 8443)]
        assert all(s.config.host not in ("0.0.0.0", "::", "") for s in servers)
        tls = [s.config for s in servers if s.config.port == 8443][0]
        assert tls.proxy_headers is False and tls.server_header is False and tls.access_log is False
    finally:
        rig.cleanup()
