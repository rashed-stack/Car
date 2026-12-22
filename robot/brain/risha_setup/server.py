"""uvicorn over TLS (minimum TLS 1.2) and the port-80 redirect listener (design 2.5).

proxy_headers=False: an X-Forwarded-For header never changes the peer address. server_header=False,
access_log=False: no request lines in any log. One listener per address the NetworkPort gives (TLS-07)."""
from __future__ import annotations

import ssl

import uvicorn

from .app import build_app, redirect_app


class TlsConfig(uvicorn.Config):
    def load(self):
        super().load()
        if self.ssl is not None:
            self.ssl.minimum_version = ssl.TLSVersion.TLSv1_2


def https_config(core, host: str, port: int) -> uvicorn.Config:
    return TlsConfig(build_app(core), host=host, port=port, ssl_keyfile=str(core.key_path),
                     ssl_certfile=str(core.cert_path), proxy_headers=False, server_header=False, date_header=False,
                     access_log=False, log_config=None, ws="none", http="h11", lifespan="off", limit_concurrency=32,
                     timeout_keep_alive=5, h11_max_incomplete_event_size=16384)


def http_config(core, host: str, port: int) -> uvicorn.Config:
    return uvicorn.Config(redirect_app(core), host=host, port=port, proxy_headers=False, server_header=False,
                          date_header=False, access_log=False, log_config=None, ws="none", http="h11",
                          lifespan="off", limit_concurrency=32, timeout_keep_alive=5)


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
    out = []
    for h in hosts:
        out.append(uvicorn.Server(https_config(core, h, hp)))
        if pp:
            out.append(uvicorn.Server(http_config(core, h, pp)))
    return out
