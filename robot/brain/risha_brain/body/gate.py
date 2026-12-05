"""One gate for every movement command (round 4, fix round 6).

Every command that can move the body leaves the brain through one function, `Body._send`. The body keeps a
hold counter that goes up on every utterance that reaches the brain (which covers the hold on speech, R1),
every report that speech began, and every stop (R2). Every request that may move the body (a model turn, a
single tool call, a no-model intent, a background task, a gesture or clip, a remote command, an idle move)
takes the counter's value when it starts, after the hold caused by its own utterance. The gate refuses a
movement command whose request carries a value older than the counter, whichever tool sent it, and the tool
ends with "held". STOP, HALT and the safety sit (POSTURE sit, with its own renewals) always pass.

The request travels with the code that runs for it: a context variable, copied into every task started
from inside the request. Where a call arrives from outside (the model's tool calls come in on the agent
library's own task), the application passes the request's value explicitly (`Body.request(token=...)`).
"""
from __future__ import annotations

import contextlib
import contextvars
from dataclasses import dataclass

# commands that can make a motor move (PROTOCOL.md 8): leases and renewals keep a motion alive
MOTION_COMMANDS = frozenset({"LEASE", "RENEW", "JOINT_MOVE", "POSTURE", "WHEEL_MOVE", "WHEEL_VELOCITY", "KNOCK",
                             "DEV_HIP_MOVE"})
ALWAYS_PASS = frozenset({"STOP", "HALT"})          # and the safety sit: POSTURE sit, marked by the caller
GATE_HELD = "GATE_HELD"                            # the result of a refused command (no frame was sent)
HELD_TEXT = "held: someone spoke, so this movement was not sent"


@dataclass(frozen=True)
class MotionRequest:
    body_id: int
    token: int          # the hold counter's value when the request started
    label: str


_REQUEST: contextvars.ContextVar = contextvars.ContextVar("risha_motion_request", default=None)
_IN_GATE: contextvars.ContextVar = contextvars.ContextVar("risha_in_motion_gate", default=False)


def current_request() -> MotionRequest | None:
    return _REQUEST.get()


@contextlib.contextmanager
def open_request(body, label: str, *, token: int | None = None, fresh: bool = False):
    """Run the block as one movement request of `body`.

    No token: a request already open for this body is kept (the older value wins), else the counter's value
    now. A token: that value, or the open request's when it is older (unless fresh). fresh with no token: the
    counter's value now, whatever is open (the reflexes' own loops)."""
    cur = _REQUEST.get()
    mine = cur is not None and cur.body_id == id(body)
    count = body.hold_count
    if token is None:
        value = count if (fresh or not mine) else cur.token
    else:
        value = token if (fresh or not mine) else min(token, cur.token)
    reset = _REQUEST.set(MotionRequest(id(body), int(value), label))
    try:
        yield value
    finally:
        _REQUEST.reset(reset)


def motion_request(body, label: str, *, token: int | None = None, fresh: bool = False):
    """open_request for a real Body; nothing for a stand-in body without a gate (some unit tests)."""
    if body is None or not hasattr(body, "hold_count") or not hasattr(body, "request"):
        return contextlib.nullcontext(None)
    return body.request(label, token=token, fresh=fresh)
