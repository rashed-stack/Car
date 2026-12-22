"""uvicorn over TLS (minimum TLS 1.2) and the port-80 redirect listener (design 2.5).

proxy_headers=False: an X-Forwarded-For header never changes the peer address. server_header=False,
access_log=False: no request lines in any log; the lines uvicorn writes itself are limited (gate.LogLimit). One listener per address the NetworkPort gives (TLS-07)."""
from __future__ import annotations

import asyncio.sslproto
import logging
import ssl
import sys

import uvicorn
from uvicorn.config import create_ssl_context
from uvicorn.protocols.http.h11_impl import H11Protocol

from . import config as C
from .app import build_app, redirect_app
from .gate import ConnectionGate, limit_logs

log = logging.getLogger(__name__)
# uvicorn's own limit is only a last wall, far above what the gate lets in (review S1A-R109): it answers 503 before
# the program's checks, to the owner too
UVICORN_LIMIT = 2 * C.CONNECTIONS_MAX


class PageProtocol(H11Protocol):
    """S1A-R301: a finished connection leaves nothing behind. When a connection ends with an error (the other side cut
    it), uvicorn 0.54 leaves its keep-alive timer running: the timer held the connection, with 256 kB of TLS buffer, for
    5 s more, and after that the two held each other until a garbage collection."""

    def connection_made(self, transport) -> None:
        super().connection_made(transport)
        if self.scheme == "https":                   # asyncio's own: 256 kB in and 512 kB out for each connection
            transport.set_read_buffer_limits(C.CONN_BUFFER)
            # the socket's own transport, below the TLS layer, would keep 64 kB more (S1A-R501)
            transport._ssl_protocol._transport.set_write_buffer_limits(C.CONN_BUFFER)
        else:
            transport.max_size = C.CONN_BUFFER       # read at most so much at a time
        transport.set_write_buffer_limits(C.CONN_BUFFER)
        gate = getattr(self.config, "gate", None)
        if gate is not None:
            gate.handshaken(self.client, self.server)

    def connection_lost(self, exc) -> None:
        super().connection_lost(exc)
        if self.timeout_keep_alive_task is not None:
            self.timeout_keep_alive_task.cancel()
            self.timeout_keep_alive_task = None


class PageTls(ssl.SSLContext):
    """OpenSSL keeps the session of every TLS 1.2 visitor without tickets for 2 hours, up to 20,480 of them (24 MB;
    S1A-R301), and Python cannot switch that off. So the real context is made anew when it holds TLS_SESSIONS_MAX."""

    def __new__(cls, make):
        self = super().__new__(cls, ssl.PROTOCOL_TLS_SERVER)
        self.make, self.real = make, make()
        return self

    def wrap_bio(self, *args, **kw):
        if self.real.session_stats()["number"] >= C.TLS_SESSIONS_MAX:
            try:
                self.real = self.make()
            except OSError:                          # the files cannot be read now (ssl.SSLError is one too)
                pass
        return self.real.wrap_bio(*args, **kw)


class TlsConfig(uvicorn.Config):
    def load(self):
        super().load()
        if self.ssl is not None:
            self.ssl = PageTls(self._real_tls)

    def _real_tls(self) -> ssl.SSLContext:
        ctx = create_ssl_context(self.ssl_certfile, self.ssl_keyfile, self.ssl_keyfile_password, self.ssl_version,
                                 self.ssl_cert_reqs, self.ssl_ca_certs, self.ssl_ciphers)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        return ctx


def https_config(core, host: str, port: int) -> uvicorn.Config:
    return TlsConfig(build_app(core), host=host, port=port, ssl_keyfile=str(core.key_path),
                     ssl_certfile=str(core.cert_path), proxy_headers=False, server_header=False, date_header=False,
                     access_log=False, log_config=None, ws="none", http=PageProtocol, lifespan="off",
                     limit_concurrency=UVICORN_LIMIT, backlog=C.LISTEN_BACKLOG,
                     timeout_keep_alive=5, h11_max_incomplete_event_size=16384)


def http_config(core, host: str, port: int) -> uvicorn.Config:
    return uvicorn.Config(redirect_app(core), host=host, port=port, proxy_headers=False, server_header=False,
                          date_header=False, access_log=False, log_config=None, ws="none", http=PageProtocol,
                          lifespan="off", limit_concurrency=UVICORN_LIMIT, backlog=C.LISTEN_BACKLOG, timeout_keep_alive=5)


class GatedServer(uvicorn.Server):
    """A uvicorn server whose listening socket goes through a ConnectionGate (review S1A-R109)."""

    def __init__(self, config, gate: ConnectionGate):
        super().__init__(config)
        self.gate = config.gate = gate               # PageProtocol tells it when a handshake is done (S1A-R401)

    async def serve(self, sockets=None) -> None:
        if sockets is None:
            try:
                sockets = [self.gate.listen(self.config.host, self.config.port)]
            except OSError as e:
                log.error("cannot listen on port %s: %s", self.config.port, e.strerror)
                sys.exit(1)
        try:
            await super().serve(sockets)
        finally:
            self.gate.stop()


def small_tls_buffers() -> None:
    """asyncio gives every TLS connection a receiving buffer of 256 kB, also one that says nothing (S1A-R301)."""
    asyncio.sslproto.SSLProtocol.max_size = C.CONN_BUFFER


def make_gates(core, memory=None) -> tuple:
    """One gate for the page's port and one for port 80, so a flood of one never uses up the other's places."""
    def refused(peer):
        core.audit.record("request_refused", route="-", method="-", check="connections", peer=peer, status=0)
    core.gate = ConnectionGate(core.clock, on_refused=refused, memory=memory)
    plain = ConnectionGate(core.clock, on_refused=refused, memory=memory)
    core.gates = [core.gate, plain]
    limit_logs(core.clock)
    small_tls_buffers()
    return core.gate, plain


def bind_addresses(core) -> list:
    """Only the addresses of the home-network and access-point interfaces (NetworkPort), never 0.0.0.0."""
    out = []
    for name, addrs in sorted(core.ports.network.interfaces().items()):
        for a in addrs:
            if a not in out:
                out.append(a)
    return out


def servers(core, https_port=None, http_port=None, hosts=None, memory=None) -> list:
    """`memory` is the program's MemoryGuard (none in the tests, whose own process is larger than setupd)."""
    hosts = hosts if hosts is not None else bind_addresses(core)
    hp = core.cfg.https_port if https_port is None else https_port
    pp = core.cfg.http_port if http_port is None else http_port
    gate, plain = make_gates(core, memory)
    out = []
    for h in hosts:
        out.append(GatedServer(https_config(core, h, hp), gate))
        if pp:
            out.append(GatedServer(http_config(core, h, pp), plain))
    return out
