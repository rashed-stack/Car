"""A whole simulated robot for tests: virtual controller, link, body, tools, policy, reflexes,
all in one process and in simulated time (risha_brain.simtime)."""
import asyncio

from risha_brain.body import Body, Devices
from risha_brain.link import Link
from risha_brain.policy import Policy
from risha_brain.reflex import Reflexes
from risha_brain.tools import ToolBox
from risha_brain.virtual_mcu import VirtualMCUServer, World


class FakeClock:
    """Wall clock for the policy: starts at 2026-12-01 12:00 local time and follows the sim loop."""

    def __init__(self, hour=12):
        import datetime
        self.base = datetime.datetime(2026, 12, 1, hour, 0, 0).timestamp()
        self.offset = 0.0
        self._loop = None

    def __call__(self):
        try:
            loop = asyncio.get_running_loop()
            return self.base + self.offset + loop.time()
        except RuntimeError:
            return self.base + self.offset

    def advance(self, seconds):
        self.offset += seconds


class Stack:
    def __init__(self):
        self.server = self.mcu = self.link = self.body = self.box = self.policy = self.reflex = self.clock = None

    @classmethod
    async def make(cls, *, world=None, policy=False, reflex=False, idle=False, crest="up", skills_dir=None,
                   confirm=None, hour=12, **mcu_kw):
        s = cls()
        s.server = VirtualMCUServer(world=world or World(), **mcu_kw)
        s.mcu = s.server.mcu
        await s.server.start()
        s.link = Link(transport=s.server.connect_inproc())
        s.body = Body(s.link, Devices.simulated(crest=crest))
        await s.body.start()
        s.clock = FakeClock(hour)
        if policy:
            s.policy = Policy(body=s.body, clock=s.clock, confirm=confirm)
        if reflex:
            s.reflex = Reflexes(s.body, idle=idle, wall_clock=s.clock)
            await s.reflex.start()
        s.box = ToolBox(s.body, s.policy, reflex=s.reflex, skills_dir=skills_dir)
        if s.reflex:
            s.reflex.toolbox = s.box
        return s

    async def close(self):
        if self.reflex:
            await self.reflex.stop()
        await self.body.close()
        await self.server.close()

    def now(self):
        return asyncio.get_running_loop().time()

    def leases_sent(self, since=0.0):
        return [e for e in self.body.lease_log if e["t"] >= since]
