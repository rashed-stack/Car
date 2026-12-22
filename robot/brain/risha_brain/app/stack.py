"""Build a whole simulated robot around the application: virtual controller, Body, devices, policy,
reflexes, toolbox and RishaApp. Used by the console app, the end-to-end runs and the demo.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

from ..body import Body, Devices
from ..body.devices import Image, SimCamera
from ..policy import AuditLog, Policy
from ..reflex import Reflexes
from ..tools import ToolBox
from ..virtual_mcu import VirtualMCUServer, World
from .config import load_config
from .session import RishaApp, guest_safe_policy_config, policy_folder

DESK = dict(table=(-300.0, 900.0, -400.0, 400.0), pad=(-150.0, 250.0))


class SceneCamera(SimCamera):
    """A drawn desk scene instead of the colour bars, so the model has something real to describe:
    a laptop, a red mug and a set of keys. covered=True gives the near-black frame of a lens under a hand."""

    def __init__(self, crest, covered: bool = False):
        super().__init__(crest)
        self.covered = covered

    def capture(self, mode: str = "glance") -> Image:
        img = super().capture(mode)                  # keeps the shutter rule and the frame count
        try:
            from PIL import Image as PImage, ImageDraw
        except ImportError:
            return img
        w, h = img.width, img.height
        if self.covered:
            im = PImage.new("RGB", (w, h), (12, 10, 9))
        else:
            im = PImage.new("RGB", (w, h), (214, 222, 230))
            d = ImageDraw.Draw(im)
            d.rectangle([0, int(h * 0.55), w, h], fill=(160, 118, 80))                 # desk top
            d.rectangle([int(w * .08), int(h * .22), int(w * .46), int(h * .52)], fill=(40, 44, 52))   # laptop screen
            d.rectangle([int(w * .10), int(h * .24), int(w * .44), int(h * .50)], fill=(70, 130, 180))
            d.polygon([(int(w * .05), int(h * .62)), (int(w * .49), int(h * .62)),
                       (int(w * .46), int(h * .52)), (int(w * .08), int(h * .52))], fill=(150, 150, 158))
            d.rectangle([int(w * .62), int(h * .40), int(w * .74), int(h * .60)], fill=(200, 30, 30))   # red mug
            d.arc([int(w * .71), int(h * .44), int(w * .80), int(h * .55)], 270, 90, fill=(200, 30, 30), width=6)
            kx, ky = int(w * .82), int(h * .72)                                             # keys on a ring
            d.ellipse([kx - 18, ky - 18, kx + 18, ky + 18], outline=(120, 120, 120), width=4)
            d.rectangle([kx + 10, ky - 4, kx + 60, ky + 6], fill=(212, 175, 55))
            d.rectangle([kx - 8, ky + 14, kx + 2, ky + 60], fill=(180, 180, 190))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=70)
        return Image(buf.getvalue(), w, h, "image/jpeg")


@dataclass
class Stack:
    server: VirtualMCUServer | None
    body: Body
    policy: Policy
    reflex: Reflexes
    toolbox: ToolBox
    app: RishaApp
    port: int | None = None

    @property
    def mcu(self):
        return self.server.mcu if self.server else None

    async def close(self):
        for step in (self.app.close, self.reflex.stop, self.body.close,
                     self.server.close if self.server else None):
            if step is None:
                continue
            try:
                await step()
            except Exception:  # noqa: BLE001
                pass


async def make_stack(*, world: World | None = None, crest: str = "up", tts=None, idle: bool = False,
                     tcp: bool = True, connect_model: bool = True, audit_path=None, client_factory=None,
                     stall_s: float | None = None, memory_dir=None, persona_dir=None, owner: bool = False,
                     time_of_day: str | None = None, controller_url: str | None = None,
                     skills_dirs: list | None = None, state_dir=None, house_port=None) -> Stack:
    """time_of_day='10:30' shifts the policy's and the prompt's clock so that house rules such as quiet
    hours behave as at that local time (the container runs on UTC at any hour)."""
    import datetime as _dt
    import time as _time
    offset = 0.0
    if time_of_day:
        now = _dt.datetime.now()
        h, m = (int(x) for x in time_of_day.split(":"))
        offset = (now.replace(hour=h, minute=m, second=0, microsecond=0) - now).total_seconds()
    clock = (lambda: _time.time() + offset)
    world = world or World(**DESK)
    server = None if controller_url else VirtualMCUServer(body="glide", world=world)
    port = None
    if controller_url:
        target = controller_url
    elif tcp:
        port = await server.start_tcp(host="127.0.0.1", port=0)
        target = f"tcp://127.0.0.1:{port}"
    else:
        from ..link import Link
        target = Link(transport=server.connect_inproc())
    devices = Devices.simulated(crest=crest)
    devices.camera = SceneCamera(devices.crest)
    devices.vision.set_person(0.0, 0.8)
    devices.microphones.set_voice(0.0, 0.8)
    body = Body(target, devices)
    await body.start()
    policy = Policy(body=body, devices=devices, audit=AuditLog(audit_path) if audit_path else None,
                    config=guest_safe_policy_config(), clock=clock)
    if owner:
        policy.unlock_owner("local_page")
    reflex = Reflexes(body, idle=idle)
    if skills_dirs is None and controller_url is None:
        skills_dirs = []       # a simulated robot does not read this machine's ~/.claude/skills (persona/skills still)
    if state_dir is None and memory_dir is not None:
        from pathlib import Path
        state_dir = Path(memory_dir).expanduser().parent / "state"     # beside a test's memory folder
    config = load_config(memory_dir=memory_dir, persona_dir=persona_dir, skills_dirs=skills_dirs,
                         state_dir=state_dir)
    toolbox = ToolBox(body, policy, reflex=reflex,
                      skills_dir=str(config.skills_dirs[0]) if config.skills_dirs else None)
    reflex.toolbox = toolbox
    # HOUSE-R101: a large owner's table is read and worked out beside the loop, which carries the heartbeat already
    import asyncio
    import time
    owner_files = await asyncio.to_thread(policy.prepare_policy_folder, policy_folder(config),
                                          pause=lambda: time.sleep(0.0005))
    app = RishaApp(body, policy=policy, owner_files=owner_files, reflex=reflex, toolbox=toolbox, config=config, tts=tts,
                   client_factory=client_factory, stall_s=stall_s, house_port=house_port,
                   wall=lambda: _dt.datetime.fromtimestamp(clock()))
    await reflex.start()
    if connect_model:
        await app.start()
    else:
        app._speech_task = None
        app._speech_task = asyncio.create_task(app._speech_worker())
    return Stack(server, body, policy, reflex, toolbox, app, port)
