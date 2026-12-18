"""The local behaviour layer: what Risha does without waiting for the model.

    reflex = Reflexes(body)
    await reflex.start()                       # idle life, tail ticking, offline pulse
    ms = await reflex.voice_turn_started()     # physical acknowledgement, budget 150 ms
    await reflex.voice_turn_ended()            # the person stopped speaking
    await reflex.thinking(True) / thinking(False)
    reply = await reflex.set_online(False)     # offline degraded mode; says once what still works
    reply = await reflex.offline_utterance("set a timer for 5 minutes")
    words = await reflex.answer_without_model(text, capped=False)   # offline or at the spend cap: one sentence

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
from .body.gate import motion_request
from .body.gestures import GestureEngine
from .paths import load_spec

log = logging.getLogger("risha.reflex")

ACK_BUDGET_MS = next(s["budget_ms"] for s in load_spec()["brain"]["latency_budget"]
                     if s["stage"].startswith("Physical acknowledgement"))
LARGE_MASK = 0b100011                        # N1, N2, T1: frozen while a person speaks
TAIL_TICK_HZ = 0.5                           # task tool spec: "Tail ticks at 0.5 Hz while a task is open"
OFFLINE_PULSE_S = 10.0                       # spec expression 'Offline': slow white pulse every 10 s
# Round 4, fix round 2 (3b): the notice was 27 words, and the first offline answer was the notice plus the reply
# (43 words in fl8-offline-heat). Now the notice is one short sentence, and the first offline answer is a single
# sentence of at most 15 words that joins the reply and the notice (answer_without_model).
OFFLINE_NOTICE = "I'm offline, but I can still move, stop, set timers and take notes."
NO_MODEL_TEXT = {
    "en": {
        "offline_first": "I'm offline and can't do that; I can still move, set timers, take notes.",
        "offline_suffix": "; I'm offline, but simple things still work.",
        "offline_later": "I'm offline, so I can't help with that right now.",
        "cap": "I've hit this month's spending cap; the owner can raise it. Simple things still work.",
        "held": "I've stopped; ask me again to move.",
        "cant": "I can't do that right now.",
        "offline_suffix_short": "; I'm offline.",
        "short": "I stopped short: {why}; I moved {cm} cm.",
        "short_nomove": "I couldn't do that: {why}.",
        # fix round 4 (W4.5): the first offline answer that reports a short move still says what works, in
        # one sentence of at most 15 words
        "short_offline": "Stopped: {why}, after {cm} cm; I'm offline, simple things still work.",
        "short_offline_bare": "Stopped after {cm} cm; I'm offline, simple things still work.",
        "short_nomove_offline": "Couldn't: {why}; I'm offline, simple things still work.",
    },
    "ar": {
        "offline_first": "أنا بدون إنترنت ولا أقدر على هذا؛ أقدر أتحرك وأضبط مؤقت وأسجل ملاحظة.",
        "offline_suffix": "؛ أنا بدون إنترنت، لكن الأشياء البسيطة تشتغل.",
        "offline_later": "أنا بدون إنترنت، فما أقدر على هذا الحين.",
        "cap": "وصلت لحد الصرف هذا الشهر، والمالك يقدر يرفعه؛ الأشياء البسيطة ما زالت تشتغل.",
        "held": "توقفت؛ اطلب مني مرة ثانية وأتحرك.",
        "cant": "ما أقدر أسوي هذا الحين.",
        "offline_suffix_short": "؛ أنا بدون إنترنت.",
        "short": "وقفت قبل ما أوصل{why}؛ تحركت {cm} سنتيمتر.",          # the unit as a word (W4.6)
        "short_nomove": "ما قدرت{why}.",
        "short_offline": "وقفت{why} بعد {cm} سنتيمتر؛ أنا بدون إنترنت، والأشياء البسيطة تشتغل.",
        "short_offline_bare": "وقفت بعد {cm} سنتيمتر؛ أنا بدون إنترنت، والأشياء البسيطة تشتغل.",
        "short_nomove_offline": "ما قدرت{why}؛ أنا بدون إنترنت، والأشياء البسيطة تشتغل.",
    },
}
# Round 4, fix round 3 (W3.6): a move the body began and could not finish is said truthfully in plain words
# (the body's reason, and how far it went), not as "I can't do that right now". Arabic words for the reasons
# the body gives most often; any other reason is left out of the Arabic sentence.
_AR_REASONS = {
    "CLIFF": "عند حافة السطح", "NO_FLOOR": "لأني ما أشوف أرضية", "BUMPER": "لأني صدمت بشي", "TILT": "لأني مائلة",
    "HELD": "لأن أحد رفعني", "BACK_TOUCH": "لأن فيه يد على ظهري", "STUCK": "لأني علقت", "BATTERY": "لأن البطارية ضعيفة",
    "THERMAL": "لأن المحركات حارة", "ESTOP": "لأن زر الإيقاف مضغوط", "SLOPE": "لأن الأرض مائلة",
    "PATH_LIMIT": "لأن الطريق طويل", "TRAVEL_CAP": "لأني وصلت حد المسافة",
}
_BODY_REASON = re.compile(r"^(?:Did not reach [^:]+|Could not stand up to go|[^:]+): ([^;.]+)")
_ARABIC = re.compile("[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]")
_AR_FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"})
_AR_MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u0640]")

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
        self._hush_until = 0.0                # fix round 4 (R1): no idle life for a while after a hold
        self._last_short = None               # fix round 4 (W4.5): (reason, cm) of a move that ended early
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

    def hush(self, seconds: float):
        """After the body was held because someone spoke (fix round 4, R1): no idle life for `seconds`."""
        self._hush_until = max(self._hush_until, self._now() + seconds)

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
                and not self._quiet_body() and self.body.busy() is None and self._now() >= self._hush_until)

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
                    with motion_request(self.body, "idle", fresh=True):    # fix round 6 (G1): one request per move
                        await self._idle_move(pick, j)
                    self.idle_moves += 1
                except Exception:
                    log.exception("idle move failed")
        except asyncio.CancelledError:
            pass

    async def _idle_move(self, pick: float, j: dict):
        if pick < 0.7 and j.get("N2") is not None:
            base = j["N2"]
            r = await self.body.move_joints({"N2": base + 1.5}, duration_ms=1200, driver="idle", name="breathe")
            if r.ok and self._idle_allowed():
                await self.body.move_joints({"N2": base}, duration_ms=1200, driver="idle", name="breathe")
        elif not self.dev.tasks.open():
            r = await self.body.move_joints({"T1": 10.0}, duration_ms=150, driver="idle", name="tail flick")
            if r.ok:
                await self.body.move_joints({"T1": 0.0}, duration_ms=250, driver="idle", name="tail flick")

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
                        with motion_request(self.body, "tail rest", fresh=True):          # fix round 6 (G1)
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
                with motion_request(self.body, "tail tick", fresh=True):                  # fix round 6 (G1)
                    r = await self.body.move_joints({"T1": 12.0 * side}, duration_ms=200, driver="reflex",
                                                    name="tail tick")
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

    async def answer_without_model(self, text: str, *, capped: bool = False) -> str:
        """What the robot says and does when the model is not asked: offline (spec brain.offline) or with the
        monthly spend cap reached (round 4, fix round 2: the same no-model path; it costs nothing). One
        sentence in the person's language (Arabic when the utterance has Arabic letters, else English):
          offline, first answer of an outage: the intent's reply joined with the offline notice, or the
            notice alone when no intent fits (at most 15 words, one sentence);
          offline later: the intent's reply, or "I'm offline, so I can't help with that right now.";
          capped: the intent's reply (simple body commands, timers, alarms, clock, battery), or the fixed
            cap sentence. Notes are not taken at the cap (they wait for the model, which is capped too).
        A refused move is said in plain words, never the policy's reason. The words are spoken here and
        returned (shared by the application and the persona evaluation)."""
        lang = "ar" if _ARABIC.search(text) else "en"
        tx = NO_MODEL_TEXT[lang]
        notice_due = False
        if not capped:
            was, self.online = self.online, False
            if was or not self._offline_said:
                self._offline_said = True
                self.dev.eyes.set_glyph("cloud_slash")
                notice_due = True
        self._last_short = None
        reply, matched = await self._intent(text, lang, capped=capped)
        if capped:
            words = reply if matched else tx["cap"]
        elif notice_due:
            if not matched:
                words = tx["offline_first"]
            else:
                words = reply.rstrip(".") + tx["offline_suffix"]
                if len(words.split()) > 15:             # one sentence of at most 15 words (fix round 2, 3b)
                    words = self._short_offline(tx) or reply.rstrip(".") + tx["offline_suffix_short"]
        else:
            words = reply if matched else tx["offline_later"]
        self.dev.speaker.say(words, *self.voice())
        return words

    def _short_offline(self, tx: dict) -> str | None:
        """Fix round 4 (W4.5): a short move reported in the first offline answer, in the compact form that still
        says what works offline (PRD section 7), within 15 words; without the reason if that is too long."""
        if not self._last_short:
            return None
        why, cm = self._last_short
        for key, kw in (("short_offline", {"why": why, "cm": cm}), ("short_offline_bare", {"cm": cm})):
            if cm is None:
                key, kw = "short_nomove_offline", {"why": why}
            words = tx[key].format(**kw)
            if len(words.split()) <= 15:
                return words
        return None

    async def _offline_intent(self, t: str) -> str:
        reply, matched = await self._intent(t, "en")
        return reply if matched else NO_MODEL_TEXT["en"]["offline_later"]

    def _owner(self) -> bool:
        """Revision C (Q31): the offline grammar follows the roles; with no policy attached, nobody is the owner."""
        pol = getattr(self.toolbox, "policy", None)
        return getattr(pol, "role", "guest") == "owner"

    def _refused(self, lang: str) -> str:
        """A refused move in plain words (round 4, fix round 2, N6): never the policy's internal reason."""
        pol = getattr(self.toolbox, "policy", None)
        return NO_MODEL_TEXT[lang]["held" if getattr(pol, "stop_hold", False) else "cant"]

    async def _intent(self, text: str, lang: str, *, capped: bool = False) -> tuple[str, bool]:
        """(reply, matched) for the fixed intent grammar."""
        if lang == "ar":
            return await self._intent_ar(text, capped=capped)
        t = text.strip().lower()
        body = self.body
        tool = self._box().call_tool
        if re.search(r"\b(stop|freeze|halt)\b", t):
            await tool("stop", {})
            return "Stopped.", True
        tn = numbers_in_words_to_digits(t)           # "five minutes" as well as "5 minutes" (B2); timers only
        m = re.search(r"\btimer\b.*?(\d+)\s*(second|sec|minute|min|hour)s?", tn)
        if m:
            n, unit = int(m.group(1)), m.group(2)
            self._add_timer(n * _UNITS[unit], f"{n} {unit}")
            return f"Timer set for {n} {unit}{'s' if n != 1 else ''}.", True
        m = re.search(r"\balarm\b.*?(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", t)
        if m:
            hour, minute = int(m.group(1)) % 24, int(m.group(2) or 0)
            if m.group(3) == "pm" and hour < 12:
                hour += 12
            if m.group(3) == "am" and hour == 12:
                hour = 0
            when = self._add_alarm(hour, minute)
            return f"Alarm set for {when:%H:%M}.", True
        if re.search(r"what(?:'s| is) the time|what time is it|\bclock\b", t):
            return f"It's {_dt.datetime.fromtimestamp(self.wall_clock()):%H:%M}.", True
        if re.search(r"\bbattery\b|charge level", t):
            pct = body.state.battery_pct
            return ("I can't read my battery right now." if pct is None else f"Battery is at {pct} percent."), True
        m = re.match(r"(?:please )?(?:remember|note)(?: this| that)?[:,]?\s*(.+)", t)
        if m and not capped and not self._owner():                 # revision C, Q31: guests keep no notes
            return "Only the owner can have me remember things.", True
        if m and not capped:
            self.queued_notes.append(m.group(1))
            return "Noted. I'll pass that to Claude when I'm back online.", True
        moves = [(r"\b(go to )?(your |the |my )?pad\b|\bgo charge\b|\bdock\b", "go_to", {"target": "pad"}, "On my pad."),
                 (r"\bcome (over )?here\b|\bcome to me\b", "go_to", {"target": "voice"}, "Here I am."),
                 (r"\b(go to )?sleep\b|good ?night", "posture", {"pose": "tuck"}, "Good night."),
                 (r"\bsit( down)?\b", "posture", {"pose": "sit"}, "Sitting."),
                 (r"\bstand( up)?\b|\bget up\b", "posture", {"pose": "stand"}, "Standing.")]
        return await self._move_intent(t, moves, "en")

    async def _move_intent(self, t: str, moves, lang: str) -> tuple[str, bool]:
        tool = self._box().call_tool
        for rx, name, args, done in moves:
            if re.search(rx, t):
                r = await tool(name, args)
                if not r.is_error and args.get("pose") == "tuck":
                    self.dev.eyes.set_lids("closed")
                if not r.is_error:
                    return done, True
                return (self._fell_short(r, lang) or self._refused(lang)), True
        return "", False

    def _fell_short(self, r, lang: str) -> str | None:
        """A move the body tried and could not finish (fix round 3, W3.6): the body's own reason and the distance,
        in plain words ("I stopped before getting there: edge of the surface ahead; I moved 41 cm."). None for a
        move that was refused before it began (the policy), which _refused says."""
        data = r.data or {}
        code = data.get("code")
        if not code:
            return None
        tx = NO_MODEL_TEXT[lang]
        if code in ("STOPPED", "HALTED", "SUPERSEDED"):
            return tx["held"]                       # a person stopped it
        mm = data.get("distance_mm")
        if lang == "ar":
            why = _AR_REASONS.get(code, "")
            why = " " + why if why else ""
        else:
            why = _BODY_REASON.search(r.text)
            why = why.group(1) if why else code.lower().replace("_", " ")
        if mm is None or mm < 5:
            self._last_short = (why, None)
            return tx["short_nomove"].format(why=why)
        self._last_short = (why, round(mm / 10))
        return tx["short"].format(why=why, cm=round(mm / 10))

    async def _intent_ar(self, text: str, *, capped: bool = False) -> tuple[str, bool]:
        """A small Arabic intent grammar (round 4, fix round 2): sit, stand, come here, go to the pad, sleep,
        the clock, the battery and a note (Gulf, Levantine, Egyptian and standard forms). Timers and alarms
        in Arabic are not understood yet."""
        t = " " + _AR_MARKS.sub("", text).translate(_AR_FOLD) + " "
        body = self.body
        if re.search(r"كم الساعه|الساعه كم|كم صارت الساعه", t):
            return f"الساعة {_dt.datetime.fromtimestamp(self.wall_clock()):%H:%M}.", True
        if re.search(r"بطاري", t):
            pct = body.state.battery_pct
            return ("ما أقدر أقرأ البطارية الحين." if pct is None else f"البطارية {pct} بالمئة."), True
        m = re.search(r"(?:سجلي|سجل|دوني|دون|تذكري|تذكر|اكتبي|اكتب)(?: ملاحظه)?[:،,]?\s+(.+)", t.strip())
        if m and not capped and not self._owner():                 # revision C, Q31
            return "المالك وحده يقدر يخليني أتذكر أشياء.", True
        if m and not capped:
            self.queued_notes.append(m.group(1).strip())
            return "سجلتها، وأوصلها لما يرجع الإنترنت.", True
        w = r"(?:^|[\s،,.!؟?])[وف]?"            # و or ف joined in front: "توقفي وتعالي هنا" (fix round 3, W3.7)
        moves = [(w + r"(?:روحي|روح|ارجعي|ارجع)\s+(?:على\s+|ل|الى\s+)?(?:قاعدت|الشاحن|شاحن)|" + w + r"(?:اشحني|اشحن)(?:$|[\s،,.!؟?])",
                  "go_to", {"target": "pad"}, "أنا على قاعدتي."),
                 (w + r"(?:تعالي|تعال|تعالوا|تعالو)(?:$|[\s،,.!؟?])", "go_to", {"target": "voice"}, "ها أنا هنا."),
                 (w + r"(?:نامي|نام|ناموا)(?:$|[\s،,.!؟?])|تصبح(?:ين)? علي خير", "posture", {"pose": "tuck"}, "تصبح على خير."),
                 (w + r"(?:اقعدي|اقعد|اجلسي|اجلس|اقعدوا|اجلسوا)(?:$|[\s،,.!؟?])", "posture", {"pose": "sit"}, "جلست."),
                 (w + r"(?:قومي|قوم|قوموا)(?:$|[\s،,.!؟?])", "posture", {"pose": "stand"}, "قمت.")]
        return await self._move_intent(t, moves, "ar")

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
