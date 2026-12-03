"""RishaApp: the product-mode application (mindd in spec brain.processes).

One long-lived ClaudeSDKClient session holds the conversation. Each utterance goes through:

  local stop words  -> Body.stop() at once, interrupt the model turn (never waits for the model)
  pending confirm   -> a spoken yes or no answers the policy's question
  barge-in          -> a turn in progress is interrupted, then the new utterance runs
  reflex ack        -> Reflexes.voice_turn_started() moves the head before the model is asked
  model turn        -> small live-state block + the words; streamed text is chunked into sentences
                       and spoken; body tools run through ToolBox and the policy hook
  after the turn    -> spend meter fed from the result's cost; context guard; photo frames dropped
                       by recycling the session with a short text recap

If the model connection is lost (the Claude Code process dies, or no answer for `stall_s` while no
tool is running) the body is stopped and sits, the reflex layer says once that Risha is offline, and
the next utterance first tries to reconnect, falling back to the offline intents.
"""
from __future__ import annotations

import asyncio
import copy
import datetime as _dt
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from ..paths import load_spec
from ..policy import Policy
from ..tools import ToolBox
from ..tools import SPECS
from ..voice.base import ConsoleTTS, SentenceChunker
from .config import AppConfig, RoleModel, load_config
from .memory import MEMORY_TOOLS, MemoryBook, memory_call
from .persona import DEFAULT_EXPRESSIONS, Persona, load_persona

log = logging.getLogger("risha.app")

try:   # imported here, not at first use: the first import takes about 0.5 s and would block the event
    import claude_agent_sdk  # noqa: F401  loop that also carries the controller heartbeat
except ImportError:  # pragma: no cover - the fake-client tests do not need it
    claude_agent_sdk = None

_END = object()


class ModelLost(Exception):
    pass


@dataclass
class ToolCall:
    name: str
    input: dict
    t_start_ms: float
    t_end_ms: float | None = None
    text: str = ""
    is_error: bool = False
    image: bool = False


@dataclass
class TurnResult:
    text: str = ""
    spoken: list[str] = field(default_factory=list)
    tools: list[ToolCall] = field(default_factory=list)
    ack_ms: float | None = None            # utterance -> controller accepted the acknowledgement move
    first_token_ms: float | None = None    # utterance -> first streamed text token
    first_tool_ms: float | None = None     # utterance -> model started a tool call
    first_speech_ms: float | None = None   # utterance -> first sentence handed to text to speech
    end_ms: float | None = None            # utterance -> result message
    usage: dict = field(default_factory=dict)
    cost_usd: float | None = None
    num_turns: int | None = None
    requests: int = 0
    interrupted: bool = False
    local: str | None = None               # "stop", "confirm", "offline", "spend_cap" when no model turn ran
    error: str | None = None
    model: str | None = None

    def as_dict(self) -> dict:
        d = dict(self.__dict__)
        d["tools"] = [t.__dict__ for t in self.tools]
        return d


def guest_safe_policy_config(base: dict | None = None) -> dict:
    """Policy config with the read-only skill tool open to guests (the policy file is the core builder's)."""
    from ..paths import load_data  # noqa: PLC0415
    cfg = copy.deepcopy(base or load_data("policy_defaults.json"))
    pats = cfg["outside_tools"]["guest_patterns"]
    if "mcp__mind__skill" not in pats:
        pats.append("mcp__mind__skill")
    return {"outside_tools": cfg["outside_tools"]}


class RishaApp:
    def __init__(self, body, *, policy: Policy | None = None, reflex=None, toolbox: ToolBox | None = None,
                 config: AppConfig | None = None, persona: Persona | None = None, memory: MemoryBook | None = None,
                 tts=None, client_factory: Callable | None = None, developer_switch: bool = False,
                 stall_s: float | None = None, clock=time.monotonic, wall=_dt.datetime.now):
        self.body = body
        self.config = config or load_config()
        self.persona = persona or load_persona(self.config.persona_dir, self.config.skills_dirs)
        self.memory = memory or MemoryBook(self.config.memory_dir, self.config.defaults["memory_files"])
        self.policy = policy or Policy(body=body, devices=getattr(body, "devices", None),
                                       config=guest_safe_policy_config())
        if self.policy.confirm is None:
            self.policy.confirm = self._confirm
        self.reflex = reflex
        skills_dir = str(self.config.skills_dirs[0]) if self.config.skills_dirs else None
        self.toolbox = toolbox or ToolBox(body, self.policy, reflex=reflex, skills_dir=skills_dir)
        self.tts = tts or ConsoleTTS(self.config.defaults["speech_words_per_s"])
        self.client_factory = client_factory
        self.developer_switch = developer_switch
        # connection loss after design/spec.json brain.connection_loss_s (12 s in revision B) without progress
        self.stall_s = float(load_spec()["brain"]["connection_loss_s"]) if stall_s is None else stall_s
        self.clock = clock
        self.wall = wall
        self.voice = self.config.role("voice")
        self.client = None
        self.connected = False
        self.online = True
        self.t0 = clock()
        self.events: list[dict] = []
        self._listeners: list[Callable[[dict], Any]] = []
        self._turn_lock = asyncio.Lock()
        self._turn_active = False
        self._tools_in_flight = 0
        self._last_progress = clock()
        self._confirm_future: asyncio.Future | None = None
        self._speech_q: asyncio.Queue = asyncio.Queue()
        self._speech_task: asyncio.Task | None = None
        self._recycle_reason: str | None = None
        self._recap: list[str] = []
        self._turn: TurnResult | None = None
        self._turn_t0 = 0.0
        self._stderr: list[str] = []
        self._bg: asyncio.Task | None = None
        self.turns: list[TurnResult] = []
        self.persona_prompt_used = None
        self._acked_early: float | None = None
        self.loop_lags: list[int] = []
        self.handlers: dict[str, Callable] = {}      # "body.look" -> the wrapped handler (tests, demo)
        self._recycle_task: asyncio.Task | None = None
        self._thinking_off: asyncio.Task | None = None
        self._superseded = False
        self._thinking_on: asyncio.Task | None = None
        self._lag_task: asyncio.Task | None = None
        hidden = set(self.config.defaults.get("product_hidden_tools", []))
        self.body_specs = [sp for sp in SPECS if sp.name not in hidden]

    # ------------------------------------------------------------------ events

    def on_event(self, fn: Callable[[dict], Any]):
        self._listeners.append(fn)
        return lambda: self._listeners.remove(fn)

    def emit(self, kind: str, **kw) -> dict:
        ev = {"t": round(self.clock() - self.t0, 3), "kind": kind, **kw}
        self.events.append(ev)
        for fn in list(self._listeners):
            try:
                fn(ev)
            except Exception:
                log.exception("event listener failed")
        return ev

    def _ms(self) -> float:
        return round((self.clock() - self._turn_t0) * 1000.0, 1)

    # ------------------------------------------------------------------ prompt

    def system_prompt(self) -> str:
        parts = [self.persona.prompt]
        names = DEFAULT_EXPRESSIONS
        if isinstance(self.persona.expressions, dict):
            keys = [k for k in self.persona.expressions if not k.startswith(("about", "_"))]
            names = [k for k in keys if k in DEFAULT_EXPRESSIONS] or names
        parts.append("Expressions for `express`: " + ", ".join(names) + ".")
        parts.append("Each user message starts with a [state] line from your sensors; it is not spoken by the person.")
        if self.persona.skills:
            parts.append("Skills you can read with the `skill` tool: " +
                         "; ".join(f"{s.name} ({s.description[:80]})" for s in self.persona.skills[:12]) + ".")
        mem = self.memory.excerpt(self.config.defaults["memory_prompt_chars"])
        if mem:
            parts.append("From your memory book:\n" + mem)
        if self._recap:
            parts.append("Recent conversation (earlier session):\n" + "\n".join(self._recap[-8:]))
        return "\n\n".join(parts)

    def state_block(self) -> str:
        s = self.body.state
        now = self.wall()
        bits = [f"{now:%a %H:%M}", f"posture {s.posture}", f"battery {s.battery_pct}%",
                f"crest {s.crest}", f"role {self.policy.role}", f"body {s.body_type}"]
        if s.on_pad:
            bits.append("on pad")
        if s.faults:
            bits.append("faults " + ",".join(s.faults))
        if not s.link_up:
            bits.append("body link down")
        try:
            if self.body.devices.tasks.open():
                bits.append("background task open")
        except AttributeError:
            pass
        return "[state] " + " | ".join(bits)

    # ------------------------------------------------------------------ tool servers

    def _wrap(self, name: str, fn):
        async def handler(args):
            await self._end_thinking(move_back=name not in ("body.look", "body.express", "body.play"))
            self._tools_in_flight += 1
            call = ToolCall(name, dict(args or {}), self._ms())
            if self._turn is not None:
                self._turn.tools.append(call)
            self.emit("tool_start", name=name, input=call.input)
            try:
                result = await fn(args or {})
            finally:
                self._tools_in_flight -= 1
                self._last_progress = self.clock()
            content = result.get("content", [])
            call.text = " ".join(c.get("text", "") for c in content if c.get("type") == "text")[:500]
            call.image = any(c.get("type") == "image" for c in content)
            call.is_error = bool(result.get("isError") or result.get("is_error"))
            call.t_end_ms = self._ms()
            if call.image:
                self._recycle_reason = "photo in history"
            self.emit("tool_end", name=name, text=call.text, is_error=call.is_error, image=call.image,
                      ms=round(call.t_end_ms - call.t_start_ms, 1))
            return result
        return handler

    async def _end_thinking(self, move_back: bool = True):
        """End the reflex thinking pose as soon as the model answers. Reflexes.thinking(False) puts the head
        back where it was, which would undo a head move the model makes; for head tools the pose is
        dropped without moving back (the tool moves the head anyway)."""
        r = self.reflex
        if r is None:
            return
        for attr in ("_thinking_on", "_thinking_off"):
            pending = getattr(self, attr)
            setattr(self, attr, None)
            if pending is not None and pending is not asyncio.current_task():
                await pending
        if not getattr(r, "_thinking", False):
            return
        if move_back:
            await r.thinking(False)
        else:
            r._thinking = False
            r._before_thinking = None
            try:
                self.body.devices.eyes.express("idle")
            except Exception:  # noqa: BLE001
                pass

    def _servers(self) -> dict:
        from claude_agent_sdk import create_sdk_mcp_server, tool

        def server(name, defs):
            for n, _d, _s, fn in defs:
                self.handlers[f"{name}.{n}"] = self._wrap(f"{name}.{n}", fn)
            cfg = create_sdk_mcp_server(name=name, version="0.1.0",
                                        tools=[tool(n, d, s)(self._wrap(f"{name}.{n}", fn)) for n, d, s, fn in defs])
            if self.config.always_load:
                cfg = dict(cfg)
                cfg["alwaysLoad"] = True
            return cfg

        def body_fn(n):
            async def fn(args):
                return (await self.toolbox.call_tool(n, args)).as_mcp()
            return fn

        def mem_fn(n):
            async def fn(args):
                text, err = memory_call(self.memory, n, args)
                return {"content": [{"type": "text", "text": text}], "is_error": err}
            return fn

        body_defs = [(s.name, s.description, s.input_schema, body_fn(s.name)) for s in self.body_specs]
        mem_defs = [(n, d, s, mem_fn(n)) for n, (d, s) in MEMORY_TOOLS.items()]
        mind_defs = [
            ("skill", "Read a skill's SKILL.md by name.",
             {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}, self._skill_tool),
            ("delegate", "Hand a multi-step task to the background agent. Say 'on it'; the tail ticks until it is done.",
             {"type": "object", "properties": {"task": {"type": "string"},
                                               "label": {"type": "string", "description": "up to 40 characters"}},
              "required": ["task"]}, self._delegate_tool),
        ]
        return {"body": server("body", body_defs), "memory": server("memory", mem_defs),
                "mind": server("mind", mind_defs)}

    async def _skill_tool(self, args):
        s = self.persona.skill(str(args.get("name", "")))
        if not s:
            return {"content": [{"type": "text", "text": "No skill by that name."}], "is_error": True}
        text = (s.path / "SKILL.md").read_text(encoding="utf-8")[:6000]
        return {"content": [{"type": "text", "text": text}]}

    # ------------------------------------------------------------------ options and connection

    def options(self, role: RoleModel | None = None, *, system_prompt: str | None = None, servers=None):
        from claude_agent_sdk import ClaudeAgentOptions, HookMatcher
        role = role or self.voice
        builtin = []
        if self.developer_switch and self.policy.role == "owner":
            builtin = ["Read", "Write", "Edit", "Glob", "Grep", "Bash"]
        return ClaudeAgentOptions(
            system_prompt=system_prompt or self.system_prompt(),
            mcp_servers=servers if servers is not None else self._servers(),
            tools=builtin, allowed_tools=[], permission_mode="default",
            hooks={"PreToolUse": [HookMatcher(hooks=[self._hook], timeout=2)]},
            can_use_tool=self._can_use_tool, include_partial_messages=True, setting_sources=[],
            env=self._sdk_env(), stderr=self._stderr_line, cwd=str(self.memory.root),
            extra_args={"no-session-persistence": None}, **role.sdk_kwargs())

    async def _hook(self, input_data, tool_use_id=None, context=None):
        """PreToolUse. Fails closed (revision B): a hook that throws falls through to the normal
        permission flow in the Agent SDK, so any error here, in the policy or in the event log, is a deny."""
        try:
            out = await self.policy.pre_tool_use_hook(input_data, tool_use_id, context)
            hso = out.get("hookSpecificOutput", {})
            if hso.get("permissionDecision") not in ("allow", "deny", "ask"):
                raise ValueError("no decision")
        except Exception:  # noqa: BLE001 - never fail open
            log.exception("PreToolUse hook failed")
            out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                          "permissionDecisionReason": "the policy check failed, so the call is refused"}}
            hso = out["hookSpecificOutput"]
        if hso.get("permissionDecision") != "allow":
            try:
                self.emit("policy", tool=(input_data or {}).get("tool_name"), decision=hso.get("permissionDecision"),
                          reason=hso.get("permissionDecisionReason"))
            except Exception:  # noqa: BLE001
                log.exception("policy event failed")
        return out

    async def _can_use_tool(self, tool_name, input_data, context=None):
        """can_use_tool. Fails closed like the hook: an error is a deny."""
        try:
            r = await self.policy.can_use_tool(tool_name, input_data, context)
        except Exception:  # noqa: BLE001 - never fail open
            log.exception("can_use_tool failed")
            from claude_agent_sdk import PermissionResultDeny  # noqa: PLC0415
            r = PermissionResultDeny(message="the policy check failed, so the call is refused")
        try:
            self.emit("permission", tool=tool_name, behavior=getattr(r, "behavior", None),
                      message=getattr(r, "message", None))
        except Exception:  # noqa: BLE001
            log.exception("permission event failed")
        return r

    def _sdk_env(self) -> dict:
        """Environment for the Claude Code child process. In product mode on the robot the API key is read
        from a file readable only by the risha user (RISHA_API_KEY_FILE, default in app_defaults.json) and
        passed to the child only; it is never logged, stored elsewhere or put in this repository. Without the
        file the child uses whatever sign-in its environment already has (as in the build container)."""
        env = dict(self.config.sdk_env)
        import os
        path = os.environ.get("RISHA_API_KEY_FILE") or self.config.defaults.get("api_key_file")
        if path and os.path.isfile(os.path.expanduser(path)):
            with open(os.path.expanduser(path), encoding="utf-8") as f:
                key = f.read().strip()
            if key:
                env["ANTHROPIC_API_KEY"] = key
        return env

    def _stderr_line(self, line: str):
        self._stderr.append(line)
        del self._stderr[:-50]

    def _make_client(self, options):
        if self.client_factory:
            return self.client_factory(options)
        from claude_agent_sdk import ClaudeSDKClient
        return ClaudeSDKClient(options)

    async def connect(self, timeout: float = 30.0) -> bool:
        t = self.clock()
        self.persona_prompt_used = self.system_prompt()
        try:
            client = self._make_client(self.options(system_prompt=self.persona_prompt_used))
            await asyncio.wait_for(client.connect(), timeout)
        except Exception as e:  # noqa: BLE001 - any failure means offline
            self.connected = False
            self.emit("model_connect_failed", error=f"{type(e).__name__}: {e}"[:300])
            return False
        self.client, self.connected = client, True
        self.emit("model_connected", ms=round((self.clock() - t) * 1000), model=self.voice.model)
        if not self.online:
            self.online = True
            if self.reflex:
                await self.reflex.set_online(True)
        return True

    async def _lag_watch(self, period: float = 0.01, report_ms: float = 50.0):
        """The controller heartbeat shares this event loop in the prototype: report any stall."""
        while True:
            t = self.clock()
            await asyncio.sleep(period)
            lag = (self.clock() - t - period) * 1000.0
            if lag > report_ms:
                self.loop_lags.append(round(lag))
                self.emit("loop_lag", ms=round(lag))

    async def start(self) -> bool:
        self._speech_task = asyncio.create_task(self._speech_worker())
        self._lag_task = asyncio.create_task(self._lag_watch())
        self.memory.write_persona_copy(self.persona.prompt)
        self.emit("app_start", persona=self.persona.sources, mode=self.policy.mode)
        return await self.connect()

    async def close(self):
        if self._bg and not self._bg.done():
            self._bg.cancel()
        await self._disconnect()
        for t in (self._speech_task, self._lag_task):
            if t:
                t.cancel()

    async def _disconnect(self):
        c, self.client, self.connected = self.client, None, False
        if c is not None:
            try:
                await asyncio.wait_for(c.disconnect(), 5)
            except Exception:  # noqa: BLE001
                pass

    def cli_process(self):
        tr = getattr(self.client, "_transport", None)
        return getattr(tr, "_process", None)

    # ------------------------------------------------------------------ speech output

    async def _speech_worker(self):
        while True:
            text = await self._speech_q.get()
            self.emit("speech", text=text)
            try:
                self.body.devices.speaker.say(text, "plain", 0.6)
            except Exception:  # noqa: BLE001
                pass
            try:
                await self.tts.speak(text)
            except Exception:  # noqa: BLE001
                log.exception("text to speech failed")

    def speak(self, text: str):
        if not text:
            return
        if self._turn is not None:
            self._turn.spoken.append(text)
            if self._turn.first_speech_ms is None:
                self._turn.first_speech_ms = self._ms()
        self._speech_q.put_nowait(text)

    def cancel_speech(self):
        while not self._speech_q.empty():
            self._speech_q.get_nowait()
        try:
            self.tts.cancel()
        except Exception:  # noqa: BLE001
            pass

    async def speech_done(self, timeout: float = 30.0):
        t_end = self.clock() + timeout
        while (not self._speech_q.empty()) and self.clock() < t_end:
            await asyncio.sleep(0.05)

    # ------------------------------------------------------------------ confirmation (policy "ask")

    async def _confirm(self, req) -> bool:
        what = req.tool_name.split("__")[-1].replace("_", " ")
        self.speak(f"Before I {what}: {req.reason}. Allow?")
        loop = asyncio.get_running_loop()
        self._confirm_future = loop.create_future()
        self.emit("confirm_asked", tool=req.tool_name, reason=req.reason)
        try:
            return await self._confirm_future
        finally:
            self._confirm_future = None

    def _answer(self, text: str) -> bool | None:
        low = " " + text.lower().strip(" .!?") + " "
        d = self.config.defaults
        if any(f" {w} " in low for w in d["confirm_no"]):
            return False
        if any(f" {w} " in low for w in d["confirm_yes"]):
            return True
        return None

    # ------------------------------------------------------------------ utterances

    async def person_started_speaking(self, bearing_deg: float | None = None) -> float | None:
        """For a real voice pipeline: call at voice-activity start so the acknowledgement does not wait
        for the end of the turn. The next hear() reuses this acknowledgement."""
        if self.reflex:
            self._acked_early = round(await self.reflex.voice_turn_started(bearing_deg), 1)
        return self._acked_early

    def is_local_stop(self, text: str) -> bool:
        t = " ".join(text.lower().replace(",", " ").replace("!", " ").replace(".", " ").split())
        return t in self.config.defaults["local_stop_words"]

    def submit(self, text: str, **kw) -> asyncio.Task:
        """Hand an utterance over without waiting (console and web use this, so 'stop' can barge in)."""
        return asyncio.create_task(self.hear(text, **kw))

    async def local_stop(self, text: str = "stop") -> TurnResult:
        t0 = self.clock()
        self.cancel_speech()
        r = await self.body.stop()
        if self.reflex:
            self.reflex.cancel_all()
        ms = round((self.clock() - t0) * 1000, 1)
        self.emit("local_stop", text=text, ms=ms, result=r.reason)
        if self._turn_active and self.client is not None:
            try:
                await self.client.interrupt()
            except Exception:  # noqa: BLE001
                pass
        res = TurnResult(local="stop", end_ms=ms, text=r.reason)
        self.turns.append(res)
        return res

    async def hear(self, text: str, *, bearing_deg: float | None = None, source: str = "voice") -> TurnResult:
        text = text.strip()
        self.emit("heard", text=text, source=source)
        if self.is_local_stop(text):
            return await self.local_stop(text)
        if self._confirm_future is not None and not self._confirm_future.done():
            ans = self._answer(text)
            if ans is not None:
                self._confirm_future.set_result(ans)
                self.emit("confirm_answer", allow=ans)
                return TurnResult(local="confirm", text="yes" if ans else "no")
        if self._turn_active:
            self._superseded = True
            self.emit("barge_in", text=text)
            self.cancel_speech()
            if self.client is not None:
                try:
                    await self.client.interrupt()
                except Exception:  # noqa: BLE001
                    pass
        async with self._turn_lock:
            return await self._turn_inner(text, bearing_deg, source)

    async def _turn_inner(self, text, bearing_deg, source) -> TurnResult:
        self._turn_t0 = self.clock()
        self._superseded = False
        res = TurnResult(model=self.voice.model)
        self._turn = res
        self._turn_active = True
        try:
            if self.reflex and source == "voice":
                if self._acked_early is None:
                    res.ack_ms = round(await self.reflex.voice_turn_started(bearing_deg), 1)
                else:
                    res.ack_ms = self._acked_early
                self._acked_early = None
                self.emit("ack", ms=res.ack_ms)
                await self.reflex.voice_turn_ended()          # the person has finished: end of turn
            if not self.policy.spend.may_spend():
                res.local = "spend_cap"
                self.speak("I've reached this month's spending cap, so I can only do the simple things for now.")
                return res
            if self._recycle_reason and self.connected:
                await self._recycle()
            if not self.connected:
                await self.connect()
            if not self.connected:
                return await self._offline(text, res)
            if self.reflex:     # the thinking pose runs alongside the model call, never in front of it
                self._thinking_on = asyncio.create_task(self.reflex.thinking(True))
            deep = await self._maybe_deep(text, res)
            if self._superseded:                 # barged in before the model was even asked
                res.interrupted = True
                return res
            prompt = (self.state_block() + "\n" if self.config.defaults.get("state_block", True) else "") + text
            self.emit("turn_start", prompt=prompt)
            try:
                await self._run_model_turn(prompt, res)
            except ModelLost as e:
                res.error = f"model connection lost: {e}"
                await self._model_lost(str(e))
            finally:
                if deep and self.connected:
                    try:
                        await self.client.set_model(self.voice.model)
                    except Exception:  # noqa: BLE001
                        self._recycle_reason = "could not switch back to the voice model"
            self._recap.append(f"Person: {text}")
            if res.text:
                self._recap.append(f"Risha: {res.text[:200]}")
            return res
        finally:
            if self.reflex:
                try:
                    await self._end_thinking(True)
                except Exception:  # noqa: BLE001
                    pass
            res.end_ms = res.end_ms or self._ms()
            self._turn_active = False
            self._turn = None
            self.turns.append(res)
            if self._recycle_reason and self.connected:
                self._recycle_task = asyncio.create_task(self._recycle_soon())
            self.emit("turn_end", result={k: v for k, v in res.as_dict().items() if k != "tools"},
                      tools=[t.name for t in res.tools])

    async def _maybe_deep(self, text: str, res: TurnResult) -> bool:
        """'Think hard about this': the deep role, for the owner only, after a spoken yes to its cost class
        (spec model_routing guard). Switches the session's model for this one turn."""
        low = text.lower()
        if not any(p in low for p in self.config.defaults.get("deep_phrases", [])):
            return False
        deep = self.config.role("deep")
        if self.policy.role != "owner":
            self.emit("deep_refused", reason="owner only")
            return False
        if deep.needs_spoken_confirmation:
            self.speak("That needs my bigger model, which costs more. Shall I?")
            loop = asyncio.get_running_loop()
            self._confirm_future = loop.create_future()
            self.emit("confirm_asked", tool="deep model", reason="cost class")
            try:
                ok = await asyncio.wait_for(self._confirm_future, 20)
            except asyncio.TimeoutError:
                ok = False
            finally:
                self._confirm_future = None
            if not ok:
                return False
        await self.client.set_model(deep.model)
        res.model = deep.model
        self.emit("deep_model", model=deep.model)
        return True

    async def _offline(self, text, res):
        res.local = "offline"
        if self.reflex:
            notice = await self.reflex.set_online(False)
            if notice:
                self.speak(notice)
            reply = await self.reflex.offline_utterance(text)
        else:
            reply = "I'm offline right now."
        self.online = False
        self.speak(reply)
        res.text = reply
        return res

    # ------------------------------------------------------------------ the model turn

    async def _run_model_turn(self, prompt: str, res: TurnResult):
        from claude_agent_sdk import (AssistantMessage, ResultMessage, StreamEvent, TextBlock, ToolUseBlock,
                                      UserMessage)
        q: asyncio.Queue = asyncio.Queue()
        try:
            await self.client.query(prompt)
        except Exception as e:  # noqa: BLE001
            raise ModelLost(f"query failed: {type(e).__name__}: {e}") from e

        async def reader():
            try:
                async for m in self.client.receive_response():
                    await q.put(m)
                await q.put(_END)
            except Exception as e:  # noqa: BLE001
                await q.put(e)

        rt = asyncio.create_task(reader())
        chunker = SentenceChunker(self.config.defaults["speech_chunk_chars"])
        streamed = False
        self._last_progress = self.clock()
        try:
            while True:
                try:
                    m = await asyncio.wait_for(q.get(), 0.05)
                except asyncio.TimeoutError:
                    proc = self.cli_process()
                    if proc is not None and proc.returncode is not None:
                        raise ModelLost(f"the Claude Code process exited ({proc.returncode})")
                    if self._tools_in_flight == 0 and self._confirm_future is None and \
                            self.clock() - self._last_progress > self.stall_s:
                        raise ModelLost(f"no answer for {self.stall_s:.0f} s")
                    continue
                self._last_progress = self.clock()
                if m is _END:
                    break
                if isinstance(m, Exception):
                    raise ModelLost(f"{type(m).__name__}: {m}")
                if isinstance(m, StreamEvent):
                    ev = m.event
                    et = ev.get("type")
                    if et == "message_start":
                        res.requests += 1
                    elif et == "content_block_delta" and ev.get("delta", {}).get("type") == "text_delta":
                        if res.first_token_ms is None:
                            res.first_token_ms = self._ms()
                            self.emit("first_token", ms=res.first_token_ms)
                            if self.reflex and self._thinking_off is None:
                                self._thinking_off = asyncio.create_task(self._end_thinking(True))
                        streamed = True
                        for s in chunker.feed(ev["delta"]["text"]):
                            self.speak(s)
                    elif et == "content_block_start" and ev.get("content_block", {}).get("type") == "tool_use":
                        if res.first_tool_ms is None:
                            res.first_tool_ms = self._ms()
                        self.emit("tool_intent", name=ev["content_block"].get("name"), ms=self._ms())
                    elif et == "content_block_stop":
                        for s in chunker.flush():
                            self.speak(s)
                elif isinstance(m, AssistantMessage):
                    for b in m.content:
                        if isinstance(b, TextBlock):
                            res.text = (res.text + " " + b.text).strip()
                            if not streamed:
                                if res.first_token_ms is None:
                                    res.first_token_ms = self._ms()
                                for s in chunker.feed(b.text + " ") + chunker.flush():
                                    self.speak(s)
                        elif isinstance(b, ToolUseBlock):
                            self.emit("tool_use", name=b.name, input=b.input, ms=self._ms())
                            if res.first_tool_ms is None:
                                res.first_tool_ms = self._ms()
                elif isinstance(m, UserMessage):
                    for b in (m.content if isinstance(m.content, list) else []):
                        if type(b).__name__ == "ToolResultBlock" and getattr(b, "is_error", False):
                            txt = b.content if isinstance(b.content, str) else json.dumps(b.content)[:300]
                            self.emit("tool_refused", text=str(txt)[:300])
                elif isinstance(m, ResultMessage):
                    for s in chunker.flush():
                        self.speak(s)
                    res.end_ms = self._ms()
                    res.cost_usd = m.total_cost_usd
                    res.num_turns = m.num_turns
                    res.usage = {k: v for k, v in (m.usage or {}).items() if isinstance(v, (int, float))}
                    res.interrupted = m.terminal_reason in ("aborted_streaming", "aborted_tools")
                    if m.is_error and not res.interrupted:
                        res.error = f"{m.subtype}: {(m.errors or [m.result or ''])[:2]}"
                    if m.total_cost_usd:
                        state = self.policy.spend.add(m.total_cost_usd, "voice turn")
                        if state == "warn":
                            self.emit("spend_warning", fraction=self.policy.spend.fraction)
                    self._context_guard(res)
                    self.emit("result", cost_usd=m.total_cost_usd, usage=res.usage, num_turns=m.num_turns,
                              interrupted=res.interrupted, terminal_reason=m.terminal_reason)
        finally:
            if not rt.done():
                rt.cancel()

    def _context_guard(self, res: TurnResult):
        guard = self.voice.context_guard_tokens
        if not guard or not res.usage:
            return
        prompt_tokens = sum(res.usage.get(k, 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                          "cache_read_input_tokens"))
        per_request = prompt_tokens / max(1, res.requests or res.num_turns or 1)
        if per_request > guard:
            self._recycle_reason = f"context guard ({per_request:.0f} > {guard} prompt tokens per request)"

    async def _recycle_soon(self):
        """Recycle between turns (after speech has been handed over), so the next turn does not wait."""
        async with self._turn_lock:
            if self._recycle_reason and self.connected:
                await self._recycle()

    async def _recycle(self):
        why, self._recycle_reason = self._recycle_reason, None
        self.emit("session_recycle", reason=why)
        await self._disconnect()
        await self.connect()

    async def _model_lost(self, why: str):
        self.emit("model_lost", reason=why)
        r = await self.body.stop()
        t_end = self.clock() + 2.0
        while not self.body.state.seated and self.clock() < t_end:
            await asyncio.sleep(0.02)
        self.emit("safe_state", result=r.reason, posture=self.body.state.posture)
        self.online = False
        await self._disconnect()
        if self.reflex:
            notice = await self.reflex.set_online(False)
            if notice:
                self.speak(notice)
        else:
            self.speak("I've lost my connection, so I've sat down. Simple things still work.")

    async def interrupt(self):
        """Barge-in without a new utterance (crown touch): stop speaking and stop the model turn."""
        self.cancel_speech()
        if self._turn_active and self.client is not None:
            await self.client.interrupt()
            self.emit("interrupted")

    # ------------------------------------------------------------------ delegate (background agent)

    async def _delegate_tool(self, args):
        task = str(args.get("task", "")).strip()
        label = (str(args.get("label") or task))[:40]
        if not task:
            return {"content": [{"type": "text", "text": "No task given."}], "is_error": True}
        if self._bg and not self._bg.done():
            return {"content": [{"type": "text", "text": "A background task is already running."}], "is_error": True}
        await self.toolbox.call_tool("task", {"state": "start", "label": label})
        self._bg = asyncio.create_task(self._run_background(task, label))
        self.emit("delegate", task=task, label=label)
        return {"content": [{"type": "text", "text": f"Handed over as '{label}'. The tail ticks until it is done; "
                                                     "you will tell the person the result when it finishes."}]}

    async def _run_background(self, task: str, label: str):
        from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock
        role = self.config.role("agent")
        servers = self._servers()
        servers.pop("mind", None)
        prompt = ("You are Risha's background worker. Do the task with the tools you have, then reply with "
                  "a result of at most two short spoken sentences: no lists, no Markdown. Do not move the body except `task` progress.")
        text, ok, cost = "", False, None
        t = self.clock()
        try:
            client = self._make_client(self.options(role, system_prompt=prompt, servers=servers))
            async with client:
                await client.query(task)
                async for m in client.receive_response():
                    if isinstance(m, AssistantMessage):
                        text = " ".join(b.text for b in m.content if isinstance(b, TextBlock)) or text
                    elif isinstance(m, ResultMessage):
                        ok, cost = not m.is_error, m.total_cost_usd
            if cost:
                self.policy.spend.add(cost, "background task")
        except Exception as e:  # noqa: BLE001
            text = f"The background task failed: {type(e).__name__}"
        await self.toolbox.call_tool("task", {"state": "done" if ok else "failed", "label": label})
        self.emit("delegate_done", label=label, ok=ok, cost_usd=cost, text=text[:300],
                  s=round(self.clock() - t, 1), model=role.model)
        self.speak(text[:300] if text else f"{label} is done.")

    async def background_done(self, timeout: float = 120.0) -> bool:
        if not self._bg:
            return True
        try:
            await asyncio.wait_for(asyncio.shield(self._bg), timeout)
            return True
        except asyncio.TimeoutError:
            return False
