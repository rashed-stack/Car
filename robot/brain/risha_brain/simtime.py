"""Simulated time for asyncio.

`SimLoop` is an event loop whose clock is virtual: when nothing is ready to run it jumps straight to
the next timer instead of sleeping. Everything built on asyncio timers (the link's heartbeat, the
virtual controller's 5 ms tick, the reflex layer) then runs deterministically and as fast as the CPU
allows. Use it only with in-process transports: real sockets need real time.

    from risha_brain.simtime import run_sim
    run_sim(main())            # like asyncio.run, in simulated time
"""
from __future__ import annotations

import asyncio
import functools


class SimDeadlock(RuntimeError):
    """Nothing is ready and no timer is pending: the simulated program would wait for ever."""


class SimLoop(asyncio.SelectorEventLoop):
    def __init__(self) -> None:
        super().__init__()
        self._sim_now = 0.0

    def time(self) -> float:
        return self._sim_now

    def _run_once(self) -> None:  # noqa: D401 - asyncio internal hook
        if not self._ready:
            # drop cancelled timers at the head, then jump to the next live one
            while self._scheduled and self._scheduled[0]._cancelled:
                import heapq
                h = heapq.heappop(self._scheduled)
                h._scheduled = False
                self._timer_cancelled_count = max(0, self._timer_cancelled_count - 1)
            if self._scheduled:
                when = self._scheduled[0]._when
                if when > self._sim_now:
                    self._sim_now = when
            elif not self._stopping:
                raise SimDeadlock("simulated loop has nothing to run and no timer pending")
        super()._run_once()


def run_sim(coro, *, limit_s: float | None = None):
    """Run a coroutine to completion in simulated time. limit_s bounds the simulated duration."""
    loop = SimLoop()
    try:
        asyncio.set_event_loop(loop)
        if limit_s is not None:
            coro = asyncio.wait_for(coro, limit_s)
        return loop.run_until_complete(coro)
    finally:
        try:
            pending = [t for t in asyncio.all_tasks(loop) if not t.done()]
            for t in pending:
                t.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        finally:
            asyncio.set_event_loop(None)
            loop.close()


def sim_test(fn=None, *, limit_s: float = 600.0):
    """Decorator: run an async test function in simulated time (no pytest-asyncio needed)."""
    def wrap(f):
        @functools.wraps(f)
        def runner(*args, **kwargs):
            return run_sim(f(*args, **kwargs), limit_s=limit_s)
        return runner
    return wrap(fn) if fn is not None else wrap
