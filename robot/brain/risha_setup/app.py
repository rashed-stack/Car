"""build_app(core): a starlette app with exactly the routes of ROUTES, behind the request checks (design 2.5)."""
from __future__ import annotations

from starlette.applications import Starlette
from starlette.routing import Route as SRoute

from .checks import RequestChecks
from .routes import ROUTES


def _endpoint(core, handler):
    async def endpoint(request):
        return await handler(core, request)
    endpoint.__name__ = handler.__name__
    return endpoint


def build_router(core) -> Starlette:
    routes = [SRoute(r.path, _endpoint(core, r.handler), methods=[r.method]) for r in ROUTES]
    return Starlette(routes=routes)


def build_app(core, routes=ROUTES):
    inner = build_router(core)
    return RequestChecks(inner, core, routes)


def redirect_app(core):
    """The port-80 listener (2.5, TLS-06): every method and path gets 308 to https://<host>/ where <host> is the
    request's Host when it is one of the robot's own names, risha.local otherwise; no body, no cookie, nothing of
    the path reflected. It answers before any other check and reads no body."""
    from .checks import SECURITY_HEADERS, norm_host, peer_address

    def own(host):
        hosts = set(core.cfg.own_names)
        try:
            hosts |= {str(peer_address(a)) for a in core.ports.network.addresses() if peer_address(a)}
        except Exception:
            pass
        return host in hosts

    async def app(scope, receive, send):
        if scope["type"] != "http":
            return
        raw = ""
        for k, v in scope.get("headers", []):
            if k.lower() == b"host":
                raw = v.decode("latin-1")
                break
        host, _ = norm_host(raw)
        target = host if host and own(host) else core.cfg.own_names[0]
        if ":" in target:
            target = f"[{target}]"
        port = "" if core.cfg.https_port == 443 else f":{core.cfg.https_port}"
        hdrs = [(b"location", f"https://{target}{port}/".encode("ascii")), (b"content-length", b"0")]
        hdrs += list(SECURITY_HEADERS)
        await send({"type": "http.response.start", "status": 308, "headers": hdrs})
        await send({"type": "http.response.body", "body": b""})
    return app
