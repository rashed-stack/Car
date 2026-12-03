"""Fixtures: a C++ host build (risha_mcu_host) on a free port, and the brain's Body and ToolBox
connected to it over tcp://. Everything runs in real time."""
from __future__ import annotations

import asyncio
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from harness.rig import start_controller  # noqa: E402

from risha_brain.body import Body  # noqa: E402
from risha_brain.policy import Policy  # noqa: E402
from risha_brain.tools import ToolBox  # noqa: E402

KIND = os.environ.get("RISHA_INTEGRATION_CONTROLLER", "cpp")   # "py" runs the same tests on the virtual controller


@pytest.fixture
def host():
    started = []

    def start(body="glide", **kw):
        c = start_controller(KIND, body, **kw)
        started.append(c)
        return c

    yield start
    for c in started:
        c.stop()


class Rig:
    def __init__(self, ctl, body, tools):
        self.ctl, self.body, self.tools = ctl, body, tools

    async def wait(self, pred, timeout=3.0, step=0.01):
        t_end = asyncio.get_running_loop().time() + timeout
        while asyncio.get_running_loop().time() < t_end:
            if pred(self.body.state):
                return True
            await asyncio.sleep(step)
        return pred(self.body.state)


@pytest.fixture
def rig(host):
    """async factory: rig = await rig(body="glide")"""
    made = []

    async def make(body="glide", **kw):
        ctl = host(body, **kw)
        b = Body(ctl.url)
        await b.start(timeout=10)
        r = Rig(ctl, b, ToolBox(b, Policy(body=b)))
        made.append(r)
        return r

    yield make
    # closing happens in each test (same event loop); this is a safety net for the processes
