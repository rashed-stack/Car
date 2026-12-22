"""uvicorn over TLS (minimum TLS 1.2) and the port-80 redirect listener (design 2.5).

proxy_headers=False: an X-Forwarded-For header never changes the peer address. server_header=False,
access_log=False: no request lines in any log; the lines uvicorn writes itself are limited (gate.LogLimit). One listener per address the NetworkPort gives (TLS-07)."""
from __future__ import annotations

import logging
import ssl
import sys

import uvicorn

from . import config as C
from .app import build_app, redirect_app
from .gate import ConnectionGate, limit_logs

log = logging.getLogger(__name__)
# uvicorn's own limit is only a last wall, far above what the gate lets in (review S1A-R109): it answers 503 before
# the program's checks, to the owner too
UVICORN_LIMIT = 2 * C.CONNECTIONS_MAX


class TlsConfig(uvicorn.Config):
    def load(self):
        super().load()
        if self.ssl is not None:
            self.ssl.minimum_version = ssl.TLSVersion.TLSv1_2


def https_config(core, host: str, port: int) -> uvicorn.Config:
    return TlsConfig(build_app(core), host=host, port=port, ssl_keyfile=str(core.key_path),
                     ssl_certfile=str(core.cert_path), proxy_headers=False, server_header=False, date_header=False,
                     access_log=False, log_config=None, ws="none", http="h11", lifespan="off",
                     limit_concurrency=UVICORN_LIMIT,
                     timeout_keep_alive=5, h11_max_incomplete_event_size=16384)


def http_config(core, host: str, port: int) -> uvicorn.Config:
    return uvicorn.Config(redirect_app(core), host=host, port=port, proxy_headers=False, server_header=False,
                          date_header=False, access_log=False, log_config=None, ws="none", http="h11",
                          lifespan="off", limit_concurrency=UVICORN_LIMIT, timeout_keep_alive=5)


class GatedServer(uvicorn.Server):
    """A uvicorn server whose listening socket goes through a ConnectionGate (review S1A-R109)."""

    def __init__(self, config, gate: ConnectionGate):
        super().__init__(config)
        self.gate = gate

    async def serve(self, sockets=None) -> None:
        if sockets is None:
            try:
                sockets = [self.gate.listen(self.config.host, self.config.port)]
            except OSError as e:
                log.error("cannot listen on port %s: %s", self.config.port, e.strerror)
                sys.exit(1)
        await super().serve(sockets)


def make_gates(core) -> tuple:
    """One gate for the page's port and one for port 80, so a flood of one never uses up the other's places."""
    def refused(peer):
        core.audit.record("request_refused", route="-", method="-", check="connections", peer=peer, status=0)
    core.gate = ConnectionGate(core.clock, on_refused=refused)
    plain = ConnectionGate(core.clock, on_refused=refused)
    core.gates = [core.gate, plain]
    limit_logs(core.clock)
    return core.gate, plain


def bind_addresses(core) -> list:
    """Only the addresses of the home-network and access-point interfaces (NetworkPort), never 0.0.0.0."""
    out = []
    for name, addrs in sorted(core.ports.network.interfaces().items()):
        for a in addrs:
            if a not in out:
                out.append(a)
    return out


def servers(core, https_port=None, http_port=None, hosts=None) -> list:
    hosts = hosts if hosts is not None else bind_addresses(core)
    hp = core.cfg.https_port if https_port is None else https_port
    pp = core.cfg.http_port if http_port is None else http_port
    gate, plain = make_gates(core)
    out = []
    for h in hosts:
        out.append(GatedServer(https_config(core, h, hp), gate))
        if pp:
            out.append(GatedServer(http_config(core, h, pp), plain))
    return out
