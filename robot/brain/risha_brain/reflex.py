"""The local behaviour layer: what Risha does without waiting for the model.

    reflex = Reflexes(body)
    await reflex.start()                       # idle life, tail ticking, offline pulse
    ms = await reflex.voice_turn_started()     # physical acknowledgement, budget 150 ms
    await reflex.voice_turn_ended()            # the person stopped speaking
    await reflex.thinking(True) / thinking(False)
    reply = await reflex.set_online(False)     # offline degraded mode; says once what still works
    reply = await reflex.offline_utterance("set a timer for 5 minutes")

Every motion goes through Body, so the controller's limits apply, and leases are renewed only while
one of these behaviours is active (Body's Behaviour). Timings use the event loop's clock, so the
whole layer runs in simulated time under risha_brain.simtime.
"""
from __future__ import annotations

import asyncio
import datetime as _dt
import logging
import random
import re
import time

from .body import Body
from .body.gestures import GestureEngine
from .paths import load_spec

log = logging.getLogger("risha.reflex")

ACK_BUDGET_MS = next(s["budget_ms"] for s in load_spec()["brain"]["latency_budget"]
                     if s["stage"].startswith("Physical acknowledgement"))
LARGE_MASK = 0b100011                        # N1, N2, T1: frozen while a person speaks
TAIL_TICK_HZ = 0.5                           # task tool spec: "Tail ticks at 0.5 Hz while a task is open"
OFFLINE_PULSE_S = 10.0                       # spec expression 'Offline': slow white pulse every 10 s
OFFLINE_NOTICE = ("I'm offline. I can still sit, stand, come to you, go to my pad, sleep and stop, "
                  "run timers and alarms, tell the time and my battery, and take a note for later.")

_UNITS = {"second": 1, "sec": 1, "minute": 60, "min": 60, "hour": 3600}
_SMALL = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen".split())}
_TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if i >= 2}
_NUMBER_WORDS = re.compile(r"\b(?:(?:%s)(?:[\s-]+(?:%s))?(?:\s+hundred(?:\s+(?:and\s+)?(?:%s)(?:[\s-]+(?:%s))?)?)?)\b" % (
    "|".join(list(_TENS) + list(_SMALL)), "|".join(_SMALL), "|".join(list(_TENS) + list(_SMALL)), "|".join(_SMALL)))


def _word_number(words: str) -> int | None:
    """'five' -> 5, 'twenty five' / 'twenty-five' -> 25, 'one hundred and ten' -> 110."""
    total, cur = 0, 0
    for w in re.split(r"[\s-]+", words.strip()):
        if w == "and":
            continue
        if w in _SMALL:
            cur += _SMALL[w]
        elif w in _TENS:
            cur += _TENS[w]
        elif w == "hundred":
            cur = (cur or 1) * 100
        else:
            return None
    return total + cur


def numbers_in_words_to_digits(t: str) -> str:
    """Spoken numbers to digits for the offline grammar (defect B2 of persona/SPEC_ISSUES.md: "set a
    timer for five minutes" failed while "5 minutes" worked). "a"/"an" before a unit is 1, and
    "half an hour" is 30 minutes. Only number words change; everything else is left as it was."""
    t = re.sub(r"\bhalf an? hour\b", "30 minutes", t)
    t = re.sub(r"\b(?:a|an|one)\s+(?:and a half|and half)\s+hours?\b", "90 minutes", t)
    t = re.sub(r"\ban?\s+(second|sec|minute|min|hour)\b", r"1 \1", t)

    def sub(m):
        n = _word_number(m.group(0))
        return m.group(0) if n is None else str(n)
    return _NUMBER_WORDS.sub(sub, t)


class Reflexes:
    def __init__(self, body: Body, *, toolbox=None, idle: bool = True, seed: int = 1, wall_clock=time.time):
        self.body = body
        self.dev = body.devices
        self.gestures = GestureEngine(body)
        self.toolbox = toolbox
        self.idle_enabled = idle
        self.online = True
        self.wall_clock = wall_clock
        self._rng = random.Random(seed)
        self._tasks: list[asyncio.Task] = []
        self._tail_wake = asyncio.Event()
        self._thinking = False
        self._before_thinking: dict | None = None
        self._offline_said = False
        self.last_ack_ms: float | None = None
        self.ack_log: list[dict] = []
        self.idle_moves = 0
        self.tail_ticks = 0
        self.timers: list[dict] = []
        self.alarms: list[dict] = []
        self.queued_notes: list[str] = []
        self.stuck_log: list[str] = []
        self.running = False
        # style and volume of what this layer says aloud; the application hands in Policy.speech_voice
        # so that quiet hours lower it (review B10). The remote-session announcement is not lowered.
        self.voice = lambda: ("plain", 1.0)
        body.on_stuck(lambda what: asyncio.ensure_future(self.stuck(what)))

    # ----------------------------------------------------------- life cycle

    async def start(self):
        if self.running:
            return
        self.running = True
        loop = asyncio.get_running_loop()
        self._tasks = [loop.create_task(self._idle_loop()), loop.create_task(self._tail_loop()),
                       loop.create_task(self._offline_loop())]

    async def stop(self):
        self.running = False
        for t in self._tasks + [x["task"] for x in self.timers + self.alarms if x.get("task")]:
            t.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks = []

    def cancel_all(self):
        """Called by the stop tool: drop the thinking pose and wake the loops so they notice."""
        self._thinking = False
        self._before_thinking = None
        self._tail_wake.set()

    def tasks_changed(self):
        self._tail_wake.set()

    def _now(self) -> float:
        return asyncio.get_running_loop().time()

    def _quiet_body(self) -> bool:
        """True when local motion should not start."""
        s = self.body.state
        return (not s.link_up or s.held or bool(s.faults) or s.stop_latched
                or s.controller_state in ("SAFE_SIT", "FAULT", "ESTOP", "HELD", "UNKNOWN"))

    # ------------------------------------------------------------- voice

    async def voice_turn_started(self, bearing_deg: float | None = None) -> float:
        """A person started speaking to Risha. Acknowledge physically at once (eyes, a small head
        tilt, a short sound), then go quiet to listen. Returns the time in ms from this call until
        the controller had accepted the acknowledging move (budget: 150 ms, spec latency_budget)."""
        t0 = self._now()
        eyes, speaker = self.dev.eyes, self.dev.speaker
        eyes.blink()
        eyes.express("attention")
        speaker.sound("mm")
        if bearing_deg is not None:
            self.dev.microphones.set_voice(bearing_deg) if self.dev.crest.microphones_available else None
        started = None
        if not self._quiet_body():
            h3 = self.body.state.joints_deg.get("H3") or 0.0
            tilt = 6.0 if h3 <= 0 else -6.0
            started = await self.body.start_move({"H3": h3 + tilt}, duration_ms=120, driver="reflex", name="acknowledge")
        ms = (self._now() - t0) * 1000.0
        self.last_ack_ms = ms
        self.ack_log.append({"t": t0, "ms": ms, "moved": bool(started and started.ok),
                             "why_not": None if started is None or started.ok else started.reason})
        # now the body goes quiet to listen
        self.body.set_person_speaking(True)
        if self.body.link.is_up:
            await self.body.halt(LARGE_MASK)
            await self.body.lights("LEVEL_BAR", "TEAL", brightness_pct=50)
        eyes.express("listening")
        return ms

    async def voice_turn_ended(self):
        self.body.set_person_speaking(False)
        self._tail_wake.set()

    async def thinking(self, on: bool):
        """The thinking pose while the model works (spec expression 'Thinking'): head tilt, gaze up
        and to one side, one teal segment travelling. Off puts the head back where it was."""
        if on and not self._thinking:
            self._thinking = True
            j = self.body.state.joints_deg
            self._before_thinking = {k: j.get(k) or 0.0 for k in ("H1", "H2", "H3")}
            if not self._quiet_body():
                await self.gestures.express("thinking", 1.0, driver="reflex")
        elif not on and self._thinking:
            self._thinking = False
            back, self._before_thinking = self._before_thinking, None
            self.dev.eyes.express("idle")
            if back and not self._quiet_body():
                await self.body.lights("OFF")
                await self.body.move_joints(back, duration_ms=300, driver="reflex", name="thinking done")

    # ---------------------------------------------------------- idle life

    def _idle_allowed(self) -> bool:
        return (self.idle_enabled and not self._thinking and not self.body.person_speaking
                and not self._quiet_body() and self.body.busy() is None)

    async def _idle_loop(self):
        """Slow breathing, an occasional tail flick, slow blinks. Lowest priority: it starts only
        when nothing else is moving and anything else takes the joints from it at once."""
        try:
            while self.running:
                await asyncio.sleep(self._rng.uniform(3.0, 6.0))
                if not self._idle_allowed():
                    continue
                self.dev.eyes.blink()
                j = self.body.state.joints_deg
                pick = self._rng.random()
                try:
                    if pick < 0.7 and j.get("N2") is not None:
                        base = j["N2"]
                        r = await self.body.move_joints({"N2": base + 1.5}, duration_ms=1200, driver="idle", name="breathe")
                        if r.ok and self._idle_allowed():
                            await self.body.move_joints({"N2": base}, duration_ms=1200, driver="idle", name="breathe")
                    elif not self.dev.tasks.open():
                        r = await self.body.move_joints({"T1": 10.0}, duration_ms=150, driver="idle", name="tail flick")
                        if r.ok:
                            await self.body.move_joints({"T1": 0.0}, duration_ms=250, driver="idle", name="tail flick")
                    self.idle_moves += 1
                except Exception:
                    log.exception("idle move failed")
        except asyncio.CancelledError:
            pass

    # ---------------------------------------------------------- tail tick

    async def _tail_loop(self):
        """Tick the tail at 0.5 Hz while a background task is open; pause while a person speaks."""
        half = 1.0 / TAIL_TICK_HZ / 2.0
        side = 1.0
        ticking = False
        try:
            while self.running:
                open_tasks = self.dev.tasks.open()
                if not open_tasks or self.body.person_speaking or self._quiet_body():
                    if ticking and not self.body.person_speaking and not self._quiet_body():
                        await self.body.move_joints({"T1": 0.0}, duration_ms=200, driver="reflex", name="tail rest")
                    ticking = False
                    self._tail_wake.clear()
                    try:
                        await asyncio.wait_for(self._tail_wake.wait(), 1.0)
                    except asyncio.TimeoutError:
                        pass
                    continue
                ticking = True
                t0 = self._now()
                r = await self.body.move_joints({"T1": 12.0 * side}, duration_ms=200, driver="reflex", name="tail tick")
                if r.ok:
                    self.tail_ticks += 1
                    side = -side
                await asyncio.sleep(max(0.0, half - (self._now() - t0)))
        except asyncio.CancelledError:
            pass

    # ------------------------------------------------------------- stuck

    async def stuck(self, what: str = "move") -> str:
        """A move made no progress: stop, and ask for help in words (once per event)."""
        self.stuck_log.append(what)
        await self.body.stop()
        text = "I'm stuck. Can you help me?"
        self.dev.eyes.express("ask")
        self.dev.speaker.say(text, *self.voice())
        if self.body.link.is_up:
            await self.body.lights("SOLID", "WHITE", brightness_pct=60, duration_ms=5000)
        return text

    # ----------------------------------------------------- remote session

    async def remote_session_started(self, policy, owner_label: str = "the owner") -> str:
        """Make the disclosure a remote session needs, locally and at once: say who it is from, put
        the violet ring in the eyes and violet on the speculum, then tell the policy it was done.
        There is no silent variant. Returns the words spoken."""
        info = policy.start_remote_session(owner_label)
        self.dev.eyes.set_remote_ring(True)
        try:
            self.dev.speaker.say(info["announce"], "plain")
            said = True
        except Exception:  # noqa: BLE001
            log.exception("remote announcement failed")
            said = False
        if not said or not await self._disclose_lights(policy):
            # review B11: not disclosed until the speaker and the lights have both confirmed; until then
            # the policy allows only stop and status. Keep trying while the session lasts.
            self._disclose_task = asyncio.ensure_future(self._disclose_retry(policy, info, said))
        return info["announce"]

    async def _disclose_lights(self, policy) -> bool:
        if not self.body.link.is_up:
            return False
        r = await self.body.lights("SOLID", "VIOLET", brightness_pct=60, remote=True)
        if r.ok and policy.remote_active:
            policy.mark_disclosed()
            return True
        return False

    async def _disclose_retry(self, policy, info, said: bool, period_s: float = 1.0):
        try:
            while policy.remote_active and not policy.remote_disclosed:
                await asyncio.sleep(period_s)
                if not said:
                    try:
                        self.dev.speaker.say(info["announce"], "plain")
                        said = True
                    except Exception:  # noqa: BLE001
                        continue
                if await self._disclose_lights(policy):
                    return
        except asyncio.CancelledError:
            pass

    async def remote_session_ended(self, policy):
        t = getattr(self, "_disclose_task", None)
        if t is not None and not t.done():
            t.cancel()
        policy.end_remote_session()
        self.dev.eyes.set_remote_ring(False)
        if self.body.link.is_up:
            await self.body.lights("OFF", remote=True)

    # ------------------------------------------------------------ offline

    async def set_online(self, online: bool) -> str | None:
        """Tell the layer whether Claude is reachable. Going offline says once what still works."""
        was, self.online = self.online, online
        if online:
            self._offline_said = False
            self.dev.eyes.set_glyph(None)
            return None
        if was or not self._offline_said:
            self._offline_said = True
            self.dev.eyes.set_glyph("cloud_slash")
            self.dev.speaker.say(OFFLINE_NOTICE, *self.voice())
            return OFFLINE_NOTICE
        return None

    async def _offline_loop(self):
        try:
            while self.running:
                await asyncio.sleep(OFFLINE_PULSE_S)
                if not self.online and self.body.link.is_up and not self.body.remote_session:
                    await self.body.lights("SLOW_PULSE", "WHITE", brightness_pct=30, duration_ms=2000)
        except asyncio.CancelledError:
            pass

    def _box(self):
        if self.toolbox is None:
            from .tools import ToolBox
            self.toolbox = ToolBox(self.body, None, reflex=self)
        return self.toolbox

    async def offline_utterance(self, text: str) -> str:
        """The fixed intent grammar of spec brain.offline. Returns the words to say (already spoken)."""
        reply = await self._offline_intent(text.strip().lower())
        self.dev.speaker.say(reply, *self.voice())
        return reply

    async def _offline_intent(self, t: str) -> str:
        body = self.body
        tool = self._box().call_tool
        if re.search(r"\b(stop|freeze|halt)\b", t):
            await tool("stop", {})
            return "Stopped."
        tn = numbers_in_words_to_digits(t)           # "five minutes" as well as "5 minutes" (B2); timers only
        m = re.search(r"\btimer\b.*?(\d+)\s*(second|sec|minute|min|hour)s?", tn)
        if m:
            n, unit = int(m.group(1)), m.group(2)
            self._add_timer(n * _UNITS[unit], f"{n} {unit}")
            return f"Timer set for {n} {unit}{'s' if n != 1 else ''}."
        m = re.search(r"\balarm\b.*?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", t)
        if m:
            hour, minute = int(m.group(1)) % 24, int(m.group(2) or 0)
            if m.group(3) == "pm" and hour < 12:
                hour += 12
            if m.group(3) == "am" and hour == 12:
                hour = 0
            when = self._add_alarm(hour, minute)
            return f"Alarm set for {when:%H:%M}."
        if re.search(r"what(?:'s| is) the time|what time is it|\bclock\b", t):
            return f"It's {_dt.datetime.fromtimestamp(self.wall_clock()):%H:%M}."
        if re.search(r"\bbattery\b|charge level", t):
            pct = body.state.battery_pct
            return "I can't read my battery right now." if pct is None else f"Battery is at {pct} percent."
        m = re.match(r"(?:please )?(?:remember|note)(?: this| that)?[:,]?\s*(.+)", t)
        if m:
            self.queued_notes.append(m.group(1))
            return "Noted. I'll pass that to Claude when I'm back online."
        if re.search(r"\b(go to )?(your |the |my )?pad\b|\bgo charge\b|\bdock\b", t):
            r = await tool("go_to", {"target": "pad"})
            return "On my pad." if not r.is_error else r.text
        if re.search(r"\bcome (over )?here\b|\bcome to me\b", t):
            r = await tool("go_to", {"target": "voice"})
            return "Here I am." if not r.is_error else r.text
        if re.search(r"\b(go to )?sleep\b|good ?night", t):
            r = await tool("posture", {"pose": "tuck"})
            self.dev.eyes.set_lids("closed")
            return "Good night." if not r.is_error else r.text
        if re.search(r"\bsit( down)?\b", t):
            r = await tool("posture", {"pose": "sit"})
            return "Sitting." if not r.is_error else r.text
        if re.search(r"\bstand( up)?\b|\bget up\b", t):
            r = await tool("posture", {"pose": "stand"})
            return "Standing." if not r.is_error else r.text
        return "I'm offline, so I can't help with that right now."

    def _add_timer(self, seconds: float, label: str):
        entry = {"label": label, "due": self._now() + seconds, "fired": False}
        entry["task"] = asyncio.ensure_future(self._ring(entry, seconds, "timer"))
        self.timers.append(entry)
        self.dev.eyes.show("timer", label, min(seconds, 600))

    def _add_alarm(self, hour: int, minute: int) -> _dt.datetime:
        now = _dt.datetime.fromtimestamp(self.wall_clock())
        when = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if when <= now:
            when += _dt.timedelta(days=1)
        entry = {"label": f"{when:%H:%M}", "when": when, "fired": False}
        entry["task"] = asyncio.ensure_future(self._ring(entry, (when - now).total_seconds(), "alarm"))
        self.alarms.append(entry)
        return when

    async def _ring(self, entry: dict, delay: float, kind: str):
        try:
            await asyncio.sleep(delay)
        except asyncio.CancelledError:
            return
        entry["fired"] = True
        self.dev.speaker.sound(f"chime_{kind}")           # chimes sound even with the crest flat (spec)
        self.dev.eyes.clear_show()
        if self.body.link.is_up and not self._quiet_body():
            await self.body.lights("PULSE", "WHITE", brightness_pct=60, duration_ms=3000)
