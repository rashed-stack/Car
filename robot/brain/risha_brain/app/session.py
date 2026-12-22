"""RishaApp: the product-mode application (mindd in spec brain.processes).

One long-lived ClaudeSDKClient session holds the conversation. Each utterance goes through:

  hold on speech    -> while the body is active, any utterance (and the start of speech) halts it at once,
                       cancels background work that can move it and drops pending movement calls; the model
                       is told what was interrupted (round 4, fix round 4, R1; app/hold.py)
  local stop words  -> Body.stop() at once, interrupt the model turn (never waits for the model); heard while
                       the body was active, no tool that moves the body runs in that turn (R2, R3)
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
import gc
import contextvars
import copy
import datetime as _dt
import json
import logging
import os
import re
import secrets
import time
from collections import deque
from pathlib import Path
from dataclasses import dataclass, field, replace
from typing import Any, Callable

from ..paths import load_spec
from ..policy import (AUDIT_RETENTION_DAYS, CROWN_HOLD_MIN_S, POLICY_TABLE_DIR, RETENTION_TIDY_PERIOD_S, Policy,
                      _atomic_write, open_append)
from ..owner_files import SNAPSHOT_FILE
from ..tools import ToolBox
from ..tools import SPECS
from ..voice.base import ConsoleTTS, SentenceChunker
from .config import AppConfig, RoleModel, load_config
from .memory import MEMORY_TOOLS, MemoryBook, memory_call
from .persona import DEFAULT_EXPRESSIONS, SKILL_TOOL, Persona, compose_system_prompt, load_persona, read_skill
from .state_line import build_state_line
from .house_line import HOUSE_DEVICES_TOOL, HouseLine, house_devices_result
from .house_snapshot import HouseFetcher
from .stop_words import has_stop_word, is_stop_only
from .hold import TurnPlan, plan_turn
from ..tool_motion import motion_label, moves_body
from ..body.gate import motion_request
from ..voice.numbers import speakable
from ..reflex import NO_MODEL_TEXT

log = logging.getLogger("risha.app")

try:   # imported here, not at first use: the first import takes about 0.5 s and would block the event
    import claude_agent_sdk  # noqa: F401  loop that also carries the controller heartbeat
except ImportError:  # pragma: no cover - the fake-client tests do not need it
    claude_agent_sdk = None

PHONE_ID_RE = re.compile(r"p_[0-9a-f]{8}")      # as the set-up core names a paired phone (risha_setup/pairing.py)
REFUSED_ANSWERS_LOGGED, REFUSED_ANSWERS_WINDOW_S = 10, 60.0

_END = object()
YIELD_EVERY_S = 0.005    # the stream loops give the event loop a turn at least this often (item b)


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
    cost_estimated_usd: float | None = None  # review I-4: a turn cut off before its result message
    stop_first: bool = False               # round 4: a stop word stopped the body before this model turn
    plan: dict | None = None               # fix round 4: the hold and stop decision of this utterance (hold.py)

    def as_dict(self) -> dict:
        d = dict(self.__dict__)
        d["tools"] = [t.__dict__ for t in self.tools]
        return d


def _skills_schema() -> dict:
    from .skills import INSTALL_SCHEMA
    return INSTALL_SCHEMA


INSTALL_SKILL_TOOL = ("install_skill", "Write a new skill (SKILL.md and optional move clips). The clips are dry-run and "
                      "the owner must say yes before anything is written.")
DELEGATE_TOOL = ("delegate", "Hand a multi-step task to the background agent. Say 'on it'; the tail ticks until it is done.",
                 {"type": "object", "properties": {"task": {"type": "string"},
                                                   "label": {"type": "string", "description": "up to 40 characters"}},
                  "required": ["task"]})


# What the robot says instead of asking the model once this month's spend cap is reached (shared with the
# persona evaluation, which follows the same path; round 4 fix V3)
# Round 4, fix round 2 (3c): the cap sentence names who can raise the cap (the owner, PRD section 8); the PRD
# names no place for it, so the sentence names none. Simple body commands still work at the cap (the same
# no-model path as offline: Reflexes.answer_without_model), which costs nothing.
SPEND_CAP_TEXT = NO_MODEL_TEXT["en"]["cap"]


# round 7 (decision 19): a background task the owner started ends with the owner's unlock
BG_UNLOCK_ENDED = "the owner's unlock ended"


def bg_unlock_notice(label: str) -> str:
    """The owner's notice when the unlock ended under a background task: it names the task, never its result."""
    return (f"I stopped the background task '{label}' because your unlock ended. Nothing of its result was said "
            "or kept; ask me again when you are back.")


def bg_cut_notice(label: str) -> str:
    """The same notice when the robot was already saying the result: it does not claim that nothing was said."""
    return (f"I stopped while telling you the result of the background task '{label}' because your unlock ended. "
            "Ask me again when you are back.")


BG_NOT_STARTED = "Not started: the owner's unlock has ended."
BOARD_UNLOCK_ENDED = "Not done: the owner's unlock has ended."      # a task-board call of a turn that began in it
BG_CANCEL_AGAIN_S = 1.0        # a background task that has not ended after its cancel is cancelled again this often
BG_BOARD_WAIT_S = 2.0          # how long a cancelled task waits for its own task-board update
# True inside the background worker: its run, its tool calls and the permission questions they raise
_FROM_BACKGROUND: contextvars.ContextVar = contextvars.ContextVar("risha_from_background", default=False)


class BoardLabel(str):
    """Round 7, fix round 2 (N12): "task <label>" of a task-board entry on its way to the [state] line, with the owner's
    unlock it was opened in (None: none)."""
    unlock: int | None = None


def unlock_over(policy, epoch: int) -> bool:
    return policy.role != "owner" or policy.unlock_epoch != epoch


def doing_now(policy, doing) -> list[str]:
    """What was going on, as it may be said now: these words reach the model's prompt, whoever speaks, so a board
    entry whose unlock is over is "a task" (the tail may still tick, so the body counts as active). A plain function of
    the policy: the character evaluation calls body_activity on a stand-in that holds little more than that."""
    return list(dict.fromkeys("a task" if isinstance(x, BoardLabel) and x.unlock is not None
                              and unlock_over(policy, x.unlock) else x for x in doing))


class OwnerSpeech(str):
    """Round 7, fix round 1 (N10): words out of a background task that ran in the owner's unlock, with that unlock.
    They are said only while it lasts: checked when they leave the speech queue, and every loop period until then.
    `event` is the delegate_done event that holds the result's text."""
    label: str = ""
    epoch: int = 0
    result: bool = False                    # the task's result (a notice is due when it is dropped), or a question
    event: dict | None = None


def delegate_accepted_text(label: str) -> str:
    """What the delegate tool returns when the task is handed over (shared with the persona evaluation)."""
    return (f"Handed over as '{label}'. The tail ticks until it is done; "
            "you will tell the person the result when it finishes.")


def delegate_refusal(task: str, spend, running: bool) -> str | None:
    """Why the delegate tool refuses this task, or None (shared with the persona evaluation)."""
    if not task:
        return "No task given."
    if not spend.may_spend():                         # review B05
        return "The monthly spend cap is reached; no background task."
    if running:
        return "A background task is already running."
    return None


def product_tool_defs(defaults: dict) -> dict:
    """The tools the product offers the voice model, per in-process server: [(name, description, schema)].
    RishaApp._servers() and the persona evaluation (persona/evals/run.py) both build their servers from this,
    so the evaluation offers exactly the product's tools (round 4, step 4; audit A1)."""
    hidden = set(defaults.get("product_hidden_tools", []))
    return {
        "body": [(sp.name, sp.description, sp.input_schema) for sp in SPECS if sp.name not in hidden],
        "memory": [(n, d, sch) for n, (d, sch) in MEMORY_TOOLS.items()],
        "mind": [SKILL_TOOL, (*INSTALL_SKILL_TOOL, _skills_schema()), DELEGATE_TOOL, HOUSE_DEVICES_TOOL],
    }


def build_sdk_servers(defs: dict, handler_for: Callable, *, always_load: bool = False) -> dict:
    """Agent SDK in-process servers from product_tool_defs(): handler_for(server, name) gives each handler."""
    from claude_agent_sdk import create_sdk_mcp_server, tool
    out = {}
    for server, items in defs.items():
        cfg = create_sdk_mcp_server(name=server, version="0.1.0",
                                    tools=[tool(n, d, sch)(handler_for(server, n)) for n, d, sch in items])
        if always_load:
            cfg = dict(cfg)
            cfg["alwaysLoad"] = True
        out[server] = cfg
    return out


def policy_folder(config) -> Path:
    """Where the owner's table and the house's device list are (revision C, Q17)."""
    return Path(os.environ.get("RISHA_POLICY_DIR") or config.defaults.get("policy_dir") or POLICY_TABLE_DIR)


def guest_open_skills(persona: Persona) -> set:
    """Names of the listed skills a guest may read (round 4, step 6): a shipped skill whose own header says
    `guest: open`. Everything else is closed to guests."""
    return {sk.name for sk in persona.skills if getattr(sk, "guest_open", False)}


from . import confirm_text as _ct                             # noqa: E402  round 6 (G1)
from .confirm_text import (CONTENT_KEYS, RECIPIENT_KEYS, HOW_TO_ANSWER_AR, SPOKEN_YES_REMINDER,  # noqa: E402,F401
                           confirm_phone_text, deep_question_text, speech_language)

HOW_TO_ANSWER = dict(_ct.HOW_TO_ANSWER_EN)   # revision C (Q26): how the person may answer (English; read live)


# The notice about a refused owner's file (round 7, fix round 3, HOUSE-R205): the owner's own rows are not in force. English
# and Arabic in one notice, because no language is known at a start (the Arabic is new: native review).
REFUSED_NOT_IN_FORCE = (
    "Your own rows, the tools you marked never and your shops and banks among them, are NOT in force until then: "
    "what the file says of them I can't know until it is repaired. ",
    "لا أستطيع استخدام ملف إعدادات منزلك وأدواتك، لذلك لا يسري أي من إعداداتك، ومنها الأدوات التي منعتها منعًا تامًا ومتاجرك "
    "وبنوكك، إلى أن يُصحَّح الملف.")
REFUSED_KEPT_AR = ("لا أستطيع استخدام ملف إعدادات منزلك وأدواتك، لذلك لا يسري شيء منه إلى أن يُصحَّح. بقيت من إعداداتك السابقة "
                   "أشدّها فقط، ومنها الأدوات التي منعتها منعًا تامًا.")


def how_to_answer_by_lang() -> dict:
    """Round 6 (G1): the answer lines by language; English is this module's HOW_TO_ANSWER, read at call time."""
    return {"en": HOW_TO_ANSWER, "ar": HOW_TO_ANSWER_AR}


def confirm_question_text(req, lang: str = "en", names: dict | None = None, undo_days: int | None = None) -> str:
    """The spoken question for a policy 'ask' (spec brain.policy_defaults confirmation_prompt, revision C Q26; round 6
    G1: short, in the person's language, built by confirm_text.py): what will happen and through which account, to
    whom (the first recipient and how many more), the first words or the item, whether it can be undone, and how to
    answer (a crown hold or the phone; a spoken yes only for a forget). Shared with the persona evaluation, which
    counts it as heard."""
    return _ct.confirm_question_text(req, lang, names=names, undo_days=undo_days, how=HOW_TO_ANSWER)


def spoken_yes_reminder_text(by: str, lang: str = "en") -> str:
    """Said once when a spoken yes answers a question that needs the crown or the phone (shared with the evaluation)."""
    return _ct.spoken_yes_reminder(by, lang, how=HOW_TO_ANSWER)


def skill_tool_result(persona: Persona, policy, name: str) -> tuple[str, bool]:
    """(text, is_error) of the `skill` tool: read_skill, closed to a guest unless the skill is guest-open
    (round 4, step 6). Shared by the application and the persona evaluation."""
    name = str(name or "")
    if policy.role == "guest" and name not in policy.guest_skills:
        return "That skill is for the owner; the owner has to unlock first.", True
    return read_skill(persona, name)


def guest_safe_policy_config(base: dict | None = None) -> dict:
    """Policy config with the read-only skill tool open to guests (the policy file is the core builder's)."""
    from ..paths import load_data  # noqa: PLC0415
    cfg = copy.deepcopy(base or load_data("policy_defaults.json"))
    pats = cfg["outside_tools"]["guest_patterns"]
    for name in ("mcp__mind__skill", "mcp__mind__house_devices"):     # round 6 (G3): the tool decides by role itself
        if name not in pats:
            pats.append(name)
    return {"outside_tools": cfg["outside_tools"]}


EVENTS_MAX = 2000      # revision C (Q13): the app keeps at most this many events (transcripts among them) in memory


class _BoundedEvents(list):
    """A list that keeps only its newest `maxlen` items (slicing and indexing still work)."""

    def __init__(self, maxlen: int):
        super().__init__()
        self.maxlen = int(maxlen)

    def append(self, item):
        super().append(item)
        if len(self) > self.maxlen:
            del self[: len(self) - self.maxlen]


class RishaApp:
    def __init__(self, body, *, policy: Policy | None = None, reflex=None, toolbox: ToolBox | None = None,
                 config: AppConfig | None = None, persona: Persona | None = None, memory: MemoryBook | None = None,
                 tts=None, client_factory: Callable | None = None,
                 stall_s: float | None = None, clock=time.monotonic, wall=_dt.datetime.now,
                 net_probe: Callable | None = None, notify_owner: Callable | None = None, house_port=None,
                 owner_files=None):
        self.body = body
        self.config = config or load_config()
        from . import skills as _skills
        self.persona = persona or load_persona(self.config.persona_dir, self.config.skills_dirs,
                                               trusted=self.config.trusted_skills_dirs,
                                               approved=_skills.load(self.config.state_dir)["skills"])
        # review I-7: the prompt lists at most 12 skills; the shipped ones (persona/skills) come first, so skills
        # the owner adds cannot push a shipped skill out of the list. Done here, not in persona.py, whose hash
        # the frozen held-out evaluation checks; with only the shipped skills the order is unchanged.
        shipped = [Path(t).resolve() for t in self.config.trusted_skills_dirs]
        self.persona.skills = sorted(self.persona.skills, key=lambda sk: Path(sk.path).resolve().parent not in shipped)
        self.memory = memory or MemoryBook(self.config.memory_dir, self.config.defaults["memory_files"])
        self.policy = policy or Policy(body=body, devices=getattr(body, "devices", None),
                                       config=guest_safe_policy_config())
        self.policy.guest_skills = guest_open_skills(self.persona)     # round 4, step 6
        if self.policy.confirm is None:
            self.policy.confirm = self._confirm
        self.policy.on_unlock_changed = self._unlock_changed        # round 7, house step fix round 1 (U7-08)
        self.state_dir = Path(self.config.state_dir)
        self._reload_lock = asyncio.Lock()
        self._owner_files = owner_files           # Policy.prepare_policy_folder's, of the start (HOUSE-R101)
        self._owner_file_notices: list = []       # round 7 (decision 5): kept until notify_owner is set, below
        self._table_owner_name: str | None = None
        self._list_not_stored_told = False
        self.house_fetcher = None                 # round 7 (decision 14): the house's device list, fetched beside the loop
        if self.policy.mode == "product":
            self._attach_state()
            if house_port is not None:
                self.house_fetcher = HouseFetcher(
                    house_port, self.policy_dir / SNAPSHOT_FILE, clock=self.policy.clock,
                    on_snapshot=self.policy.set_house_snapshot, on_event=self._house_list_event,
                    prepare=self.policy.prepare_house_snapshot, fits=self.policy.fits_house_snapshot)
        self.reflex = reflex
        if reflex is not None:
            reflex.voice = self.policy.speech_voice       # quiet hours lower reflex speech too (B10)
        skills_dir = str(self.config.skills_dirs[0]) if self.config.skills_dirs else None
        self.toolbox = toolbox or ToolBox(body, self.policy, reflex=reflex, skills_dir=skills_dir)
        # the play tool plays clips only from listed (trusted or owner-approved) skills (review B18)
        self.toolbox.clip_allowed = lambda folder: any(sk.path.resolve() == Path(folder).resolve()
                                                       for sk in self.persona.skills)
        # review I-7: a clip is looked up in its own listed skill's folder (persona/skills for the shipped
        # skills, ~/.claude/skills for approved ones), not only in the first skills folder
        self.toolbox.clip_root = lambda name: next((sk.path for sk in self.persona.skills if sk.path.name == name),
                                                   None)
        self.tts = tts or ConsoleTTS(self.config.defaults["speech_words_per_s"])
        self.client_factory = client_factory
        self.net_probe = net_probe or self._default_net_probe
        self.notify_owner = notify_owner or self._notice_file
        self._send_owner_file_notices()
        # CHECK-MIND M602: a memory line in another text format is kept in the undo copy and the owner is told
        self.memory.notify = lambda text: self.notify_owner("memory_not_utf8", text)
        # revision C (Q15): no developer switch; shell and file tools are never offered in product mode
        d = self.config.defaults
        self.turn_timeout_s = float(d.get("turn_timeout_s", 90))         # whole model turn (B20)
        self.reconnect_after_s = float(d.get("reconnect_after_s", 2.0))  # offline: probe period (B03)
        self._reconnect_task: asyncio.Task | None = None
        self._speaking = False
        self._confirm_question = ""
        # connection loss after design/spec.json brain.connection_loss_s (12 s in revision B) without progress
        self.stall_s = float(load_spec()["brain"]["connection_loss_s"]) if stall_s is None else stall_s
        self.clock = clock
        self.wall = wall
        self._tidied_at = clock()              # retention tidy: at start, then once a day (CHECK-MIND M104)
        self.voice = self.config.role("voice")
        self.client = None
        self.connected = False
        self.online = True
        self.t0 = clock()
        self.events: list[dict] = _BoundedEvents(EVENTS_MAX)     # revision C (Q13): bounded
        self._confirm_by = "crown_or_phone"
        self._speech_lang: str | None = None     # round 6 (G1): the language of the last words heard (confirm_text)
        self._confirm_lang = "en"                # the language the pending question was asked in
        self._confirm_asked_at = 0.0
        self._confirm_reminded = False
        self._confirm_qid: str | None = None      # round 7 (decision 3): the id of the pending question
        self._confirm_answered_by: str | None = None
        self._refused_answers: deque = deque()    # when the last refused phone answers came, and how many went unlogged
        self._refused_unlogged = 0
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
        # round 6 (G3, plan check P01): the role the model conversation was last used by; when the owner's unlock
        # ends, the recap is cleared and a new model session is started, so a guest cannot ask what was done for the
        # owner (the front door lock, a device's state)
        self._model_role: str | None = None
        self._house = HouseLine()                 # round 6 (G2, G3): the [house] line
        self.policy.known_rows = lambda: self._house.known(self.policy)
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
        self.offered_tools: dict = {}            # server -> [(name, description, schema)] last offered
        self._back_online_note = False           # the next state line says "net back online"
        # fix round 4 (R1): every hold starts a new generation; a model turn remembers the generation it began in,
        # and a movement call of an older turn is dropped and never runs
        self._hold_gen = 0
        self._turn_gen = 0
        self._moving_calls: dict[int, str] = {}   # movement tool calls running now -> a label for the state line
        self._early_hold: tuple | None = None     # what the hold at the start of speech interrupted (and when)
        self.early_hold_s = 30.0                  # how long that hold waits for its words
        # fix round 6 (G1): the value of the body's hold counter that the running turn (and its background worker)
        # carries; the gate refuses their movement commands once anyone has spoken or a stop was sent since
        self._turn_token: int | None = None
        self._bg_token: int | None = None
        # round 7 (decision 19): a background task started in the owner's unlock, and which unlock it was
        self._bg_owner = False
        self._bg_epoch = 0
        self._bg_running = False                  # the task's own code has begun (a cancel before that would skip its end)
        self._bg_cancel_t = 0.0
        self._bg_cancel_reason: str | None = None
        self._bg_label = ""
        self._bg_handlers: dict[str, Callable] = {}
        self._board_checked: tuple | None = None  # the role and unlock the task board was last checked for (N12)
        self._board_own: str | None = None        # the background task that ran at that moment
        self._turn_unlock: int | None = None      # the owner's unlock in which the last turn began (M7-2R01)
        try:
            body.devices.tasks.stamp = self._board_stamp
        except AttributeError:                    # a stand-in body without a task board
            pass
        self._saying: OwnerSpeech | None = None   # the owner's words of a background task being said now
        self._owner_speech_waiting = False        # some may be waiting in the speech queue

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

    # ------------------------------------------------------------------ state on disk

    def _attach_state(self):
        """Product mode keeps the spend total, the audit log and the owner's connector table under the
        state directory (reviews B04/S6, B19, B06). Files are created 0600 in a 0700 directory."""
        sd = self.state_dir
        sd.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(sd, 0o700)
        except OSError:
            pass
        sp = self.policy.spend
        if sp.path is None:
            sp.attach(sd / "spend.json")
        if sp.on_warning is None:
            sp.on_warning = self._spend_warning
        if sp.on_cap is None:
            sp.on_cap = self._spend_capped
        d = self.config.defaults
        # Q13: the audit log keeps the figure in force (app_defaults.json, or the owner's own), set before the
        # first tidy so that the tidy at start already uses it (CHECK-MIND M4: it used to run with the old figure)
        self.policy.audit.retention_days = float(d.get("audit_retention_days", AUDIT_RETENTION_DAYS))
        if self.policy.audit.path is None:
            self.policy.audit.path = sd / "audit.jsonl"
            try:
                self.policy.audit.tidy()
            except (OSError, ValueError):       # CHECK-MIND M201: a bad file never stops the app from starting
                log.exception("audit tidy failed")
        # revision C (Q17): the owner's table is setupd's file under /var/lib/risha/policy, readable but not
        # writable by the brain's own user; a file the brain could write is refused and the defaults stay
        self.policy_dir = policy_folder(self.config)
        ready, self._owner_files = self._owner_files, None        # read beside the loop by make_stack, or read here
        self._load_owner_files(self.policy.apply_policy_folder(ready) if ready is not None else None)

    def _load_owner_files(self, out: dict | None = None) -> dict:
        """Round 7 (decision 5): the policy folder as it is now takes the place of what was read before: read here, or, `out`,
        already in force (make_stack at the start, reload_owner_files)."""
        if out is None:
            out = self.policy.load_policy_folder(self.policy_dir, keep_snapshot=self.house_fetcher is not None)
        # fix round 1 (U7-05): what the notice says is true at a start (built-in rules alone) and at a reload (the stricter
        # rows of the last good file stay)
        rules = ("I use my built-in rules: I ask you about every house device and about every tool I have no rule of my "
                 "own for, and guests can't use the house controls.")
        for part, kind, text in (
                ("table", "owner_table_refused", "I can't use the file with your house and tool settings ({why}), so "
                 "none of it applies until the file is corrected. " + (
                     "The settings before it are gone too, except the strictest ones: the tools you marked never or ask, "
                     "your shops and banks, the plugs that may feed a camera and the blinds that your house does not "
                     "confirm stay as they were. For the rest "
                     if out.get("kept") else REFUSED_NOT_IN_FORCE[0]) + rules
                 + " " + (REFUSED_KEPT_AR if out.get("kept") else REFUSED_NOT_IN_FORCE[1])),
                ("snapshot", "house_devices_refused", "I can't use the stored list of your house's devices ({why}), so "
                 "I ask you about every device called by its name.")):
            if out[part] == "refused":
                log.warning("%s (%s)", kind, out[part + "_why"])
                self._owner_file_notices.append((kind, text.format(why=out[part + "_why"])))
        name = (self.policy.owner_name or "").lower()
        if name and name != self._table_owner_name:
            # the owner's name guards the owner's notes from a guest's "forget me": a refused or missing file keeps
            # the last name, a new one takes its place
            if self._table_owner_name:
                self.memory.owner_names.discard(self._table_owner_name)
            self._table_owner_name = None if name in self.memory.owner_names else name
            self.memory.owner_names.add(name)
        return out

    def _house_list_event(self, kind: str, **fields):
        """The fetcher's report: always in the audit log; one notice when the list cannot be stored (fix round 1, U7-10)."""
        self.policy.audit.record(kind, **fields)
        why = str(fields.get("why") or "")
        if kind != "house_devices_fetched" or not why:
            self._list_not_stored_told = self._list_not_stored_told and kind != "house_devices_fetched"
            return
        if not self._list_not_stored_told:
            self._list_not_stored_told = True
            self._owner_file_notices.append(("house_devices_not_stored", "I can't store the list of your house's devices "
                                             f"({why}). I use it now, but after my next start I ask you about every "
                                             "device called by its name until the house answers again."))
            self._send_owner_file_notices()

    def _send_owner_file_notices(self):
        while self._owner_file_notices:
            kind, text = self._owner_file_notices.pop(0)
            try:
                self.notify_owner(kind, text)
            except Exception:  # noqa: BLE001
                log.exception("owner notice failed")

    async def reload_owner_files(self) -> dict:
        """Round 7 (decision 5): read the owner's table and the house's device list again (the later link calls this after
        a save), and ask the house server for a new list. What was in force is replaced, never merged, and stays in force
        until the new one is ready. Returns Policy.load_policy_folder's report. Fix round 2 (HOUSE-R101): the files are
        read, checked and worked out in a thread; the event loop only puts the finished table in force."""
        async with self._reload_lock:
            out = None
            while out is None:                    # None: the house's list changed meanwhile, so it is prepared anew
                ready = await asyncio.to_thread(self.policy.prepare_policy_folder, self.policy_dir,
                                                keep_snapshot=self.house_fetcher is not None,
                                                pause=lambda: time.sleep(0.0005))
                out = self.policy.apply_policy_folder(ready)
            self._load_owner_files(out)
        self._send_owner_file_notices()
        self.emit("owner_files_reloaded", table=out["table"], snapshot=out["snapshot"])
        if self.house_fetcher is not None:
            self.house_fetcher.request("reload")
        return out

    def _notice_file(self, kind: str, text: str):
        """Default owner notification: a line in <state>/owner_notices.jsonl for the local page and the
        phone (the phone push itself is not built yet)."""
        p = self.state_dir / "owner_notices.jsonl"
        try:
            fd = open_append(p)                  # round 4: a torn last line is ended first
            with os.fdopen(fd, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": _dt.datetime.now().isoformat(timespec="seconds"), "kind": kind,
                                    "text": text}) + "\n")
        except OSError:
            log.exception("owner notice failed")

    def _spend_warning(self, meter):
        """The spoken warning at 80 % of the monthly cap (PRD). The dollar amount is said aloud only when the
        speaker is the owner; anyone else in the room hears the warning without it (round 4, fix round 2,
        N5). The owner's notice always has the amount."""
        pct = round(meter.fraction * 100)
        used = f"{pct} percent of" if meter.fraction < 1.0 else "all of"   # passed in one step: "all", not "103 percent" (W3.8)
        text = (f"Heads up: I've used {used} this month's model budget "
                f"(USD {meter.total_usd:.2f} of {meter.cap_usd:.0f}).")
        said = text if self.policy.role == "owner" else \
            f"Heads up: I've used {used} this month's model budget."
        self.emit("spend_warning", fraction=round(meter.fraction, 3))
        self.speak(said)
        try:
            self.notify_owner("spend_warning", text)
        except Exception:  # noqa: BLE001
            log.exception("owner notice failed")

    def _spend_capped(self, meter):
        text = (f"This month's model budget of USD {meter.cap_usd:.0f} is used up. Until next month I can only "
                "do the simple things.")
        self.emit("spend_capped", total_usd=round(meter.total_usd, 4))
        try:
            self.notify_owner("spend_capped", text)
        except Exception:  # noqa: BLE001
            log.exception("owner notice failed")

    # ------------------------------------------------------------------ prompt

    def system_prompt(self) -> str:
        mem = self.memory.excerpt(self.config.defaults["memory_prompt_chars"],
                                  files=self.config.defaults.get("memory_prompt_files"))
        return compose_system_prompt(self.persona, mem, self._recap)

    def state_block(self, *, stop_heard: bool = False, channel: str = "voice", plan: TurnPlan | None = None) -> str:
        """The [state] line (round 4, step 1): built by state_line.build_state_line from the brain's own
        state, the same function the persona evaluation calls."""
        try:
            bg = bool(self.body.devices.tasks.open())
        except AttributeError:
            bg = None
        online = self.online if (self.connected or not self.online) else None
        if plan is not None and plan.doing:       # fix round 2 (N12): checked again where the prompt is built
            plan = replace(plan, doing=tuple(doing_now(self.policy, plan.doing)))
        line = build_state_line(self.body, self.policy, now=self.wall(), online=online,
                                back_online=self._back_online_note, channel=channel, stop_heard=stop_heard,
                                background_open=bg, plan=plan)
        self._back_online_note = False
        return line

    # ------------------------------------------------------------------ tool servers

    def _wrap(self, name: str, fn):
        def held_since_turn_began() -> bool:
            return self._turn is not None and self._turn_gen != self._hold_gen

        def dropped(args):
            # fix round 4 (R1): someone spoke while this turn was running and the body was held; a movement
            # call still pending from it is dropped, never run
            self.emit("tool_dropped", name=name, input=dict(args or {}))
            call = ToolCall(name, dict(args or {}), self._ms(), self._ms(), "dropped: held", True)
            self._turn.tools.append(call)
            return {"content": [{"type": "text", "text": "Not done: someone spoke while this turn was running, so "
                                 "the body was held and this movement was dropped."}], "is_error": True}

        def over():
            return {"content": [{"type": "text", "text": BOARD_UNLOCK_ENDED}], "is_error": True}

        async def handler(args):
            if name in ("body.task", "bg.body.task") and _FROM_BACKGROUND.get():       # fix round 2 (N12)
                args = self._bg_board_args(args)
                if args is None:
                    return {"content": [{"type": "text", "text": "Not done: this task is no longer on the board."}],
                            "is_error": True}
            elif name == "body.task" and self._turn_unlock_over():      # M7-2R01: nothing of it is kept or shown
                return over()
            # fix round 6 (G1): the call carries the value of its turn (the model's tool calls arrive on the agent
            # library's own task, so it is passed here, not inherited)
            token = self._bg_token if name.startswith("bg.") else self._turn_token if self._turn is not None else None
            if token is None and not name.startswith("bg.") and moves_body(name, args or {}) \
                    and hasattr(self.body, "hold_count"):
                # fix round 8 (W8.4): a movement call from the model while no turn is open (a late call of a turn
                # that has ended) has no turn's value; it is refused, never given the counter's value of the moment
                self.emit("tool_dropped", name=name, input=dict(args or {}), why="no turn open")
                return {"content": [{"type": "text", "text": "Not done: no turn is open, so this movement was not "
                                     "sent."}], "is_error": True}
            with motion_request(self.body, name, token=token):
                return await gated(args)

        async def gated(args):
            moving = moves_body(name, args or {})
            if moving and held_since_turn_began():
                return dropped(args)
            pending = object()
            if moving:                                   # seen as active while the thinking pose ends (R1)
                self._moving_calls[id(pending)] = motion_label(name, args or {})
            try:
                await self._end_thinking(move_back=name not in ("body.look", "body.express", "body.play"))
            finally:
                self._moving_calls.pop(id(pending), None)
            if moving and held_since_turn_began():      # held while the thinking pose ended: still dropped
                return dropped(args)
            if name == "body.task" and not _FROM_BACKGROUND.get() and self._turn_unlock_over():
                return over()                            # the lock landed while the call waited (M7-2R01)
            self._tools_in_flight += 1
            call = ToolCall(name, dict(args or {}), self._ms())
            if self._turn is not None:
                self._turn.tools.append(call)
            key = id(call)
            if moving:
                self._moving_calls[key] = motion_label(name, args or {})
            self.emit("tool_start", name=name, input=call.input)
            try:
                result = await fn(args or {})
            finally:
                self._tools_in_flight -= 1
                self._moving_calls.pop(key, None)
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

    def _servers(self, background: bool = False) -> dict:
        from claude_agent_sdk import create_sdk_mcp_server, tool

        def body_fn(n):
            async def fn(args):
                return (await self.toolbox.call_tool(n, args)).as_mcp()
            return fn

        def mem_fn(n):
            async def fn(args):
                text, err = memory_call(self.memory, n, args)
                if n == "forget_me" and not err and text.startswith("Done"):     # revision C (Q31)
                    try:
                        self.notify_owner("forget_me", f"A guest asked me to forget them. {text}")
                    except Exception:  # noqa: BLE001
                        log.exception("owner notice failed")
                return {"content": [{"type": "text", "text": text}], "is_error": err}
            return fn

        mind = {"skill": self._skill_tool, "install_skill": self._install_skill_tool, "delegate": self._delegate_tool,
                "house_devices": self._house_devices_tool}

        def handler_for(server, n):
            fn = body_fn(n) if server == "body" else mem_fn(n) if server == "memory" else mind[n]
            wrapped = self._wrap(f"{server}.{n}", fn)
            self.handlers[f"{server}.{n}"] = wrapped
            return self._bg_guard(f"{server}.{n}", wrapped) if background else wrapped

        defs = product_tool_defs(self.config.defaults)
        self.offered_tools = defs
        return build_sdk_servers(defs, handler_for, always_load=self.config.always_load)

    async def _install_skill_tool(self, args):
        from . import skills as _skills
        target = next((d for d in self.config.skills_dirs if d not in self.config.trusted_skills_dirs), None)
        if target is None:
            return {"content": [{"type": "text", "text": "No skills folder is set up for new skills."}], "is_error": True}
        text, err = _skills.install(target, self.config.state_dir, self.toolbox.gestures, args or {})
        self.emit("skill_install", name=(args or {}).get("name"), ok=not err, text=text)
        return {"content": [{"type": "text", "text": text}], "is_error": err}

    async def _house_devices_tool(self, args):
        await self._warm_house()
        text, err = house_devices_result(self.policy, args or {}, self._house.known(self.policy))     # round 6 (G2, G3)
        return {"content": [{"type": "text", "text": text}], "is_error": err}

    async def _warm_house(self):
        """Fix round 1 (U7-02): the rows of a large table are worked out in small steps before they are listed."""
        try:
            await self._house.warm(self.policy)
        except Exception:  # noqa: BLE001 - a fault here never stops a turn
            log.exception("house line failed")

    def house_block(self) -> str:
        """Round 6 (G2, G3): the [house] line for this turn ("" when the owner's table is empty)."""
        try:
            return self._house.line(self.policy)
        except Exception:  # noqa: BLE001 - a fault here never stops a turn; the model then has no ids, as before
            log.exception("house line failed")
            return ""

    def _bg_unlock_ended(self) -> bool:
        """Round 7 (decision 19): the background task was started in the owner's unlock and that unlock has ended
        (the robot is locked now, or it was locked and unlocked again since)."""
        return self._bg_owner and self._unlock_over(self._bg_epoch)

    def _unlock_over(self, epoch: int) -> bool:
        return unlock_over(self.policy, epoch)

    # Round 7, fix round 2 (N12): the task board. The background worker's own words never get on it (_bg_board_args);
    # an entry the owner's own turn opened carries its unlock and leaves the board when that unlock ends.

    def _board_stamp(self) -> int | None:
        """The owner's unlock a task-board entry opened now belongs to (None: none). House step, fix round 1 (M7-2R01):
        inside a turn, the unlock in which the TURN BEGAN: a lock in its middle does not make its words a guest's."""
        if self._turn is not None:
            return self._turn_unlock
        return self.policy.unlock_epoch if self.policy.role == "owner" else None

    def _turn_unlock_over(self) -> bool:
        """The turn that runs (or the last one, for a call that comes late) began in an owner's unlock that has ended."""
        return self._turn_unlock is not None and self._unlock_over(self._turn_unlock)

    def _board_entry_over(self, t: dict) -> bool:
        return t.get("unlock") is not None and self._unlock_over(t["unlock"])

    def _bg_board_args(self, args, *, must_be_open: bool = True) -> dict | None:
        """What a `task` call of the background worker does: progress on its own task, under the name the owner's turn
        gave it. A label of the worker's own (it may quote what it read) is not written on the board, in the events or
        in the audit log; the start and the end of the task are the app's to say. None when the task is not open."""
        if must_be_open:
            try:
                if not any(t["label"] == self._bg_label for t in self.body.devices.tasks.open()):
                    return None
            except AttributeError:
                return None
        out = {"state": "progress", "label": self._bg_label}
        p = (args or {}).get("progress") if isinstance(args, dict) else None
        if isinstance(p, (int, float)) and not isinstance(p, bool):
            out["progress"] = p
        return out

    def _board_check(self):
        """When the owner's unlock has ended, take the entries opened in it off the board. The background task's own
        entry (its name and state only) stays until the task's end closes it as failed."""
        try:                                     # every time: an entry of an ended unlock can also arrive late (M7-2R01)
            board = self.body.devices.tasks
        except AttributeError:
            return
        now = (self.policy.role, self.policy.unlock_epoch)
        if now != self._board_checked:           # the task that ran when the unlock ended: its entry, closed later, stays
            self._board_checked = now
            self._board_own = self._bg_label if self._bg is not None and not self._bg.done() else None
        if board.drop(lambda t: self._board_entry_over(t) and t["label"] != self._board_own) and self.reflex:
            self.reflex.tasks_changed()

    def _drop_owner_speech(self, x: OwnerSpeech, *, cut: bool = False):
        """N10: words of a background task whose unlock has ended are not said (or not said to the end); the result's
        text leaves the event kept in memory, and the owner's notice names the task only."""
        self.emit("delegate_cancelled", reason=BG_UNLOCK_ENDED, label=x.label, result_dropped=x.result, cut=cut)
        if not x.result:
            return
        if x.event is not None and not cut:
            x.event["text"] = ""
        try:
            self.notify_owner("background_cancelled", bg_cut_notice(x.label) if cut else bg_unlock_notice(x.label))
        except Exception:  # noqa: BLE001
            log.exception("owner notice failed")

    def _owner_speech_check(self):
        """N10: when the unlock of a background task's words has ended, take them out of the speech queue, and stop
        them if they are being said."""
        x = self._saying
        if x is not None and self._unlock_over(x.epoch):
            self._saying = None
            try:
                self.tts.cancel()
            except Exception:  # noqa: BLE001
                log.exception("speech cancel failed")
            self._drop_owner_speech(x, cut=True)
        if not self._owner_speech_waiting:
            return
        waiting = []
        while not self._speech_q.empty():
            waiting.append(self._speech_q.get_nowait())
        self._owner_speech_waiting = False
        for x in waiting:                          # the others keep their order
            if isinstance(x, OwnerSpeech):
                if self._unlock_over(x.epoch):
                    self._drop_owner_speech(x)
                    continue
                self._owner_speech_waiting = True
            self._speech_q.put_nowait(x)

    def role_wall_check(self) -> bool:
        """Round 6 (P01): if the owner's unlock has ended since the model was last used by the owner, clear the recap
        and mark the model session for a new start (started at once in the background when no turn is running).
        True when it did so. Round 7 (decision 19): a background task the owner started is cancelled when the
        owner's unlock ends; nothing of its result is spoken or kept, and the owner gets a notice naming the task."""
        if self._bg is not None and not self._bg.done() and self._bg_running and self._bg_unlock_ended() and (
                self._bg_cancel_reason != BG_UNLOCK_ENDED or self.clock() - self._bg_cancel_t >= BG_CANCEL_AGAIN_S):
            self._cancel_background(BG_UNLOCK_ENDED)
        self._owner_speech_check()               # fix round 1 (N10): a result that ended before the lock, too
        self._board_check()                      # fix round 2 (N12)
        if self._model_role != "owner" or self.policy.role == "owner":
            return False
        self._model_role = "guest"
        self._recap.clear()
        self._recycle_reason = "role changed to guest"
        self.emit("role_wall", reason="the owner's unlock ended")
        if self.connected and not self._turn_active and (self._recycle_task is None or self._recycle_task.done()):
            try:
                self._recycle_task = asyncio.get_running_loop().create_task(self._recycle_soon())
            except RuntimeError:              # no running loop (a synchronous caller): the next turn recycles
                pass
        return True

    async def _skill_tool(self, args):
        text, err = skill_tool_result(self.persona, self.policy, (args or {}).get("name", ""))   # round 4, step 6
        return {"content": [{"type": "text", "text": text}], "is_error": err}

    # ------------------------------------------------------------------ options and connection

    def options(self, role: RoleModel | None = None, *, system_prompt: str | None = None, servers=None, hook=None,
                can_use=None):
        from claude_agent_sdk import ClaudeAgentOptions, HookMatcher
        role = role or self.voice
        builtin = []                     # revision C (Q15): no shell or file tools in product mode
        return ClaudeAgentOptions(
            system_prompt=system_prompt or self.system_prompt(),
            mcp_servers=servers if servers is not None else self._servers(),
            tools=builtin, allowed_tools=[], permission_mode="default",
            hooks={"PreToolUse": [HookMatcher(hooks=[hook or self._hook], timeout=2)]},
            can_use_tool=can_use or self._can_use_tool, include_partial_messages=True, setting_sources=[],
            env=self._sdk_env(), stderr=self._stderr_line, cwd=str(self.memory.root),
            extra_args={"no-session-persistence": None}, **role.sdk_kwargs())

    def _board_call_over(self, tool_name) -> bool:
        """M7-2R01: a task-board call of the owner's turn after its unlock ended is refused before the policy sees it, so
        that its words are in no audit line and no event."""
        if tool_name != "mcp__body__task" or not self._turn_unlock_over():
            return False
        self.policy.audit.record("decision", layer="hook", tool=tool_name, role=self.policy.role, decision="deny",
                                 reason=BOARD_UNLOCK_ENDED, rule="unlock_ended")
        self.emit("policy", tool=tool_name, decision="deny", reason=BOARD_UNLOCK_ENDED)
        return True

    async def _hook(self, input_data, tool_use_id=None, context=None, *, background: bool = False):
        """PreToolUse. Fails closed (revision B): a hook that throws falls through to the normal
        permission flow in the Agent SDK, so any error here, in the policy or in the event log, is a deny."""
        try:
            if not background and self._board_call_over((input_data or {}).get("tool_name")):
                return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                               "permissionDecisionReason": BOARD_UNLOCK_ENDED}}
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
            if not _FROM_BACKGROUND.get() and self._board_call_over(tool_name):
                from claude_agent_sdk import PermissionResultDeny  # noqa: PLC0415
                return PermissionResultDeny(message=BOARD_UNLOCK_ENDED)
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

    async def connect(self, timeout: float = 30.0, *, back_online: bool = False) -> bool:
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
        if not self.online and back_online:
            # only the background probe puts Risha back online (review B03); a CLI that merely starts
            # proves nothing about the network
            self.online = True
            self._back_online_note = True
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
            try:
                self.retention_tidy_if_due()
            except Exception:  # noqa: BLE001 - CHECK-MIND M201: the stall report outlives any tidy fault
                log.exception("retention tidy failed")
            try:
                self.role_wall_check()           # round 6 (P01): one comparison per loop period
            except Exception:  # noqa: BLE001
                log.exception("role wall check failed")

    def _memory_tidy(self):
        d = self.config.defaults                   # journal, undo and message retention (B19; revision C Q13)
        self.memory.tidy(journal_days=d.get("journal_retention_days", 90), undo_days=d.get("forget_undo_days", 7),
                         message_days=d.get("message_retention_days", 7))

    def retention_tidy_if_due(self, period_s: float = RETENTION_TIDY_PERIOD_S) -> bool:
        """CHECK-MIND M104 (founder decision 29): the retention figures are applied at start and then once a day
        while the app runs (the lag watch asks every loop period; the check is one subtraction). True when it ran."""
        if self.clock() - self._tidied_at < period_s:
            return False
        self._tidied_at = self.clock()
        try:
            self._memory_tidy()
        except (OSError, ValueError):           # CHECK-MIND M201: as at start
            log.exception("memory tidy failed")
        if self.policy.audit.path is not None:
            try:
                self.policy.audit.tidy()
            except (OSError, ValueError):       # CHECK-MIND M201: a torn line never ends the lag watch
                log.exception("audit tidy failed")
        return True

    async def start(self) -> bool:
        self._speech_task = asyncio.create_task(self._speech_worker())
        self._lag_task = asyncio.create_task(self._lag_watch())
        if self.house_fetcher is not None:
            self.house_fetcher.start()
        self.memory.write_persona_copy(self.persona.prompt)
        self._tidied_at = self.clock()
        try:
            self._memory_tidy()
        except (OSError, ValueError):           # CHECK-MIND M201
            log.exception("memory tidy failed")
        from ..open_proposals import warn_open
        self.emit("app_start", persona=self.persona.sources, mode=self.policy.mode,
                  open_proposals=[l.split(":")[0].split()[-1] for l in warn_open(log)])
        ok = await self.connect()
        if not ok:
            self.online = False
            if self.reflex:
                self.reflex.online = False
            self._ensure_reconnect()
        # Everything loaded so far (libraries, persona, memory) lives as long as the brain. Moving it out of the
        # garbage collector's reach keeps a full collection short: in scripts/hb_stress.py a full collection
        # held the event loop for up to 0.64 s before this, which stopped the heartbeat (item b).
        gc.collect()
        gc.freeze()
        return ok

    async def close(self):
        if self.house_fetcher is not None:
            self.house_fetcher.close()
        if self._bg and not self._bg.done():
            self._bg.cancel()
        await self._disconnect()
        for t in (self._speech_task, self._lag_task, self._reconnect_task):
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
            if isinstance(text, OwnerSpeech):
                if self._unlock_over(text.epoch):       # N10: checked again just before it is said
                    self._drop_owner_speech(text)
                    self._speaking = not self._speech_q.empty()
                    continue
                self._saying = text
            self._speaking = True
            try:
                style, volume = self.policy.speech_voice()       # soft and quiet in quiet hours (B10)
            except Exception:  # noqa: BLE001
                style, volume = "soft", 0.3
            voiced = speakable(text)        # round 4, step 3: numbers as words for the voice only
            self.emit("speech", text=text, style=style, volume=volume, **({"voiced": voiced} if voiced != text else {}))
            try:
                self.body.devices.speaker.say(voiced, style, volume)
            except Exception:  # noqa: BLE001
                pass
            try:
                await self.tts.speak(voiced)
            except Exception:  # noqa: BLE001
                log.exception("text to speech failed")
            finally:
                self._saying = None
                self._speaking = not self._speech_q.empty()

    def _owner_speech(self, text: str, label: str, *, result: bool = False, event: dict | None = None) -> str:
        """The words of the background task, tied to the owner's unlock it ran in (plain text for a task that needed
        none)."""
        if not self._bg_owner:
            return text
        x = OwnerSpeech(text)
        x.label, x.epoch, x.result, x.event = label, self._bg_epoch, result, event
        return x

    def speak(self, text: str):
        if not text:
            return
        if isinstance(text, OwnerSpeech):            # not the words of the turn that happens to run: its record
            self._owner_speech_waiting = True        # (kept after the lock) does not hold them
            self._speech_q.put_nowait(text)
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

    RECIPIENT_KEYS = RECIPIENT_KEYS
    CONTENT_KEYS = CONTENT_KEYS

    def confirm_question(self, req) -> str:
        """The spoken question for a policy 'ask' (see confirm_question_text), in the language of the last words
        heard (round 6, G1). Works on an object made without __init__ (integration/tools/cross_check.py, P03)."""
        policy = getattr(self, "policy", None)
        cfg = getattr(self, "config", None)
        days = (getattr(cfg, "defaults", None) or {}).get("forget_undo_days") if cfg is not None else None
        return confirm_question_text(req, getattr(self, "_speech_lang", None) or "en",
                                     names=getattr(policy, "house_table", None), undo_days=days)

    async def _confirm(self, req) -> bool:
        q = self.confirm_question(req)
        self._confirm_question = q
        self._confirm_lang = getattr(self, "_speech_lang", None) or "en"
        self._confirm_by = getattr(req, "confirm_by", "crown_or_phone") or "crown_or_phone"
        self._confirm_reminded = False
        self.speak(self._owner_speech(q, self._bg_label) if _FROM_BACKGROUND.get() else q)      # N10
        self._confirm_asked_at = self.clock()
        loop = asyncio.get_running_loop()
        self._confirm_future = loop.create_future()
        self._confirm_qid, self._confirm_answered_by = secrets.token_hex(8), None        # round 7 (decision 3)
        policy = getattr(self, "policy", None)
        timeout = (getattr(policy, "config", None) or {}).get("confirm_timeout_seconds")
        # round 6 (G1, design 2.4): what the paired phone shows; carried in the event only, never written to disk here
        self.emit("confirm_asked", tool=req.tool_name, reason=req.reason, question=q, confirm_by=self._confirm_by,
                  lang=self._confirm_lang, phone_text=confirm_phone_text(req, q, self._confirm_lang, timeout,
                                                                         names=getattr(policy, "house_table", None)),
                  question_id=self._confirm_qid)
        try:
            answer = await self._confirm_future
            try:
                req.answered_by = self._confirm_answered_by       # who, for the audit line of the approval
            except AttributeError:                                # a stand-in request that takes no new field
                pass
            return answer
        finally:
            self._confirm_future = None
            self._confirm_qid = None
            self._confirm_question = ""
            self._confirm_by = "crown_or_phone"

    def _question_still_spoken(self) -> bool:
        return self._speaking or not self._speech_q.empty()

    def crown_hold(self, held_s: float, *, started: float | None = None) -> str:
        """Revision C (Q26, Q18): the eyes firmware reports a crown hold (the touch held, not a stroke or a tap).
        A hold of at least CROWN_HOLD_MIN_S answers a pending question with yes, when the question has finished
        and does not need the phone. With no question pending, in a remote session, a hold that started after the
        announcement allows the camera for that session. Returns what it did."""
        held_s = float(held_s)
        if self._confirm_future is not None and not self._confirm_future.done():
            if held_s < CROWN_HOLD_MIN_S:
                self.emit("confirm_ignored", why="crown touch shorter than a hold", held_s=held_s)
                return "too_short"
            if self._question_still_spoken():
                self.emit("confirm_ignored", why="question still being spoken", held_s=held_s)
                return "too_early"
            if self._confirm_by == "phone":
                self.emit("confirm_ignored", why="this needs the owner's phone", held_s=held_s)
                if not self._confirm_reminded:
                    self._confirm_reminded = True
                    self.speak(how_to_answer_by_lang().get(getattr(self, "_confirm_lang", "en"), HOW_TO_ANSWER)["phone"])
                return "phone_only"
            self._confirm_answered_by = "crown"
            self._confirm_future.set_result(True)
            self.emit("confirm_answer", allow=True, by="crown", held_s=held_s)
            return "allowed"
        if self.policy.remote_active:
            pc = self.policy.clock()
            ok = self.policy.enable_remote_camera("crown hold", hold_started=pc - held_s if started is None else started,
                                                  hold_s=held_s)
            self.emit("remote_camera", allowed=ok, held_s=held_s)
            return "camera_allowed" if ok else "camera_refused"
        return "nothing_pending"

    _NAME_RE = re.compile(r"\b(?:i am|i'm|im|my name is|this is|it's|its)\s+([A-Za-z][\w'-]{1,30})", re.I)

    def deliver_messages_on_name(self, text: str) -> list[str]:
        """Revision C (Q31): someone says their name ("I'm Omar"): the messages left for that name are read
        word for word and deleted. Names are not checked."""
        m = self._NAME_RE.search(text or "")
        if not m:
            return []
        name = m.group(1)
        try:
            msgs = self.memory.take_messages(name)
        except (OSError, ValueError):   # CHECK-MIND M301: one bad file never takes the answer from heard words
            log.exception("message delivery failed")
            return []
        for msg in msgs:
            self.speak(f"There's a message for {name}: {msg}")
        if msgs:
            self.emit("messages_delivered", count=len(msgs))
        return msgs

    def phone_answer(self, allow: bool) -> bool:
        """Revision C (Q26): "Allow" or "Deny" on the paired phone answers any pending question."""
        if self._confirm_future is None or self._confirm_future.done():
            return False
        self._confirm_answered_by = "phone (in-process, no id)"      # fix round 1 (U7-09): the audit names the door
        self._confirm_future.set_result(bool(allow))
        self.emit("confirm_answer", allow=bool(allow), by="phone")
        return True

    # Round 7 (decision 3): the PRODUCT's door for an answer from a paired phone, for the later link. phone_answer()
    # above is the in-process door (the console, the tests, the evaluation): it has no id to check, and nothing that
    # listens to a network may call it.
    def answer_question(self, question: str, allow: bool, phone: str | None = None) -> str:
        """Answer the pending question with this id (`question_id` of its confirm_asked event). Returns "answered", or
        why nothing was approved: "bad_args", "no_question", "stale_question" (a late, wrong, missing or used id),
        "not_unlocked" or "not_holder" (an allow from another phone than the one that holds the unlock, or while no
        phone is known to hold it: then only a no is taken; fix round 1, U7-07)."""
        named = phone if isinstance(phone, str) and PHONE_ID_RE.fullmatch(phone) else None
        if type(allow) is not bool or (phone is not None and named is None):
            return self._answer_refused("bad_args", named)
        if self._confirm_future is None or self._confirm_future.done() or not self._confirm_qid:
            return self._answer_refused("no_question", named)
        if not isinstance(question, str) or not secrets.compare_digest(question.encode("utf-8", "replace"),
                                                                       self._confirm_qid.encode()):
            return self._answer_refused("stale_question", named)
        if allow and self.policy.unlock_remaining_s <= 0:
            return self._answer_refused("not_unlocked", named)
        if allow and (not self.policy.unlock_phone or named != self.policy.unlock_phone):
            return self._answer_refused("not_holder", named)
        self._confirm_answered_by = f"phone:{named}" if named else "phone (not named)"
        self._confirm_qid = None                  # used once
        self._confirm_future.set_result(allow)
        self.emit("confirm_answer", allow=allow, by="phone", phone=named)
        return "answered"

    def _unlock_changed(self, why: str):
        """Fix round 1 (U7-08): the unlock ended, a new one began or another phone holds it: a question asked before is
        answered no, whatever is said to it later."""
        if self._confirm_future is None or self._confirm_future.done():
            return
        self._confirm_answered_by = "the lock"
        self._confirm_qid = None
        self._confirm_future.set_result(False)
        self.policy.audit.record("question_closed", why=why)
        self.emit("confirm_answer", allow=False, by="lock", why=why)

    def _answer_refused(self, why: str, phone: str | None) -> str:
        """Audited without the id that came. A flood of them is counted, not written line by line: the audit file is on
        the loop that also carries the stop and the heartbeat."""
        now = time.monotonic()
        while self._refused_answers and now - self._refused_answers[0] > REFUSED_ANSWERS_WINDOW_S:
            self._refused_answers.popleft()
        if len(self._refused_answers) >= REFUSED_ANSWERS_LOGGED:
            self._refused_unlogged += 1
            return why
        self._refused_answers.append(now)
        self.policy.audit.record("phone_answer_refused", why=why, phone=phone,
                                 not_logged_before=self._refused_unlogged or None)
        self._refused_unlogged = 0
        return why

    @staticmethod
    def _norm_words(text: str) -> list[str]:
        return re.findall(r"[^\W_]+(?:'[^\W_]+)?", text.lower())

    def _answer(self, text: str) -> bool | None:
        """A spoken answer to a confirmation (review B09, S13e). Any no-word or negation anywhere means
        no ("that's not ok", "yes... no, wait", "I'm not sure"); yes needs a short answer (at most
        `confirm_yes_max_words` words) with a yes-word and no question mark ("Allow?" echoed back is
        not a yes). Arabic yes and no are understood. Anything else: None (ask again or time out)."""
        d = self.config.defaults
        toks = self._norm_words(text)
        if not toks:
            return None
        joined = " " + " ".join(toks) + " "
        no_words = set(d["confirm_no"])
        if any(t in no_words or t.endswith("n't") for t in toks) or \
                any(f" {w} " in joined for w in no_words if " " in w):
            return False
        if text.strip().endswith(("?", "؟")):
            return None
        if len(toks) > int(d.get("confirm_yes_max_words", 4)):
            return None
        if any(t in d["confirm_yes"] for t in toks) or any(f" {w} " in joined for w in d["confirm_yes"] if " " in w):
            return True
        return None

    def _is_echo(self, text: str) -> bool:
        """The robot's own question heard back through the microphones.

        Round 6 (design 2.5, plan check P04): words that are part of the question are an echo, except: a short answer
        (one or two words) with a negation ("No.", "no", "Say no", "لا") cancels at once even though the question
        ends "or say no" (spec confirmation.spoken_no: any no cancels at once); and a yes heard after the question has
        been spoken is an answer, not an echo (a yes heard while it is still spoken stays an echo). Whether a yes
        counts at all is decided by the caller from the policy's confirm_by, never here."""
        q = " ".join(self._norm_words(self._confirm_question))
        toks = self._norm_words(text)
        t = " ".join(toks)
        if not (t and q and t in q):
            return False
        ans = self._answer(text)
        if ans is False and len(toks) <= 2:
            return False
        if ans is True and not self._question_still_spoken():
            return False
        return True

    # ------------------------------------------------------------------ utterances

    async def person_started_speaking(self, bearing_deg: float | None = None) -> float | None:
        """For a real voice pipeline: call at voice-activity start, before the words are known. If the body is
        active it is held at once (fix round 4, R1), and the next hear() knows what was interrupted. Then, when
        no turn is running and nothing was held, the physical acknowledgement starts here so that it does not
        wait for the end of the turn; the next hear() reuses it. Safe to call at any time."""
        token = self._note_hold("speech began")          # fix round 6 (G1): every report that speech began
        doing = await self.hold_on_speech("speech began", bump=False)
        if doing:
            self._early_hold = (tuple(doing), self.clock())
        if self.reflex and not self._turn_active and not doing:
            with motion_request(self.body, "acknowledge", token=token, fresh=token is not None):
                self._acked_early = round(await self.reflex.voice_turn_started(bearing_deg), 1)
        return self._acked_early

    def _note_hold(self, why: str) -> int | None:
        """Raise the body's hold counter (fix round 6, G1); None for a stand-in body without a gate."""
        fn = getattr(self.body, "note_hold", None)
        return fn(why) if callable(fn) and hasattr(self.body, "hold_count") else None

    # ------------------------------------------------------------------ the hold on speech (fix round 4, R1)

    REFLEX_DRIVERS = ("idle", "reflex")       # the brain's own small gestures: idle life, nods, the tail tick

    def body_activity(self) -> list[str]:
        """What is going on now that can move the body, a few words each; empty when the body is at rest
        (R1). Active means: a movement tool call running; a body behaviour of the model or the owner (a drive,
        a posture change, a gesture, a clip); the wheels or hips moving by the controller's report; a
        background task that can move the body (the delegate worker, or an open task whose tail ticks); a
        model turn still running that could still call a movement. Synchronous and cheap: it runs first."""
        out = list(dict.fromkeys(self._moving_calls.values()))
        body = self.body
        try:
            now = body._now()
            for b in list(getattr(body, "_behaviours", ())):
                if b.active(now) and b.driver not in self.REFLEX_DRIVERS and not self._moving_calls \
                        and b.name not in out:
                    out.append(b.name)             # (a running tool call already names its own behaviour)
        except Exception:  # noqa: BLE001 - a body without behaviours (tests): skip
            pass
        try:
            s = body.state
            if s.link_up and (abs(s.speed_mm_s) > 5.0 or abs(s.yaw_rate_dps) > 2.0 or
                              {"WHEELS", "HIPS"} & set(s.active)) and not out:
                out.append("wheels or hips moving")
        except Exception:  # noqa: BLE001
            pass
        if self._bg is not None and not self._bg.done():
            out.append("background task")
        try:
            for t in body.devices.tasks.open():
                x = BoardLabel(f"task {t['label']}")
                x.unlock = t.get("unlock")
                out.append(x)
        except Exception:  # noqa: BLE001
            pass
        if self._turn_active and not self.policy.stop_hold and not out:
            out.append("a reply that could still move")
        return doing_now(self.policy, out)

    async def hold_on_speech(self, why: str = "speech", *, bump: bool = True, doing: list | None = None) -> list[str]:
        """R1: if the body is active, hold it now, whatever is being said: background work that can move it is
        cancelled, every resource is halted in place (protocol HALT; the robot does not sit), open tasks are
        ended so the tail stops, movement calls still pending from the running turn are dropped (a new
        generation), and the reflexes' idle life waits. Returns what was interrupted (empty: nothing was active,
        nothing was done). Before any model call; the model is never waited for.

        Fix round 8 (W8.1): the HALT is sent the way STOP is sent (urgent): it does not wait behind a light or a status
        read on the link. `doing`: what was going on, read by the caller before its own STOP (a listed stop word)."""
        if doing is None:
            doing = self.body_activity()
        if not doing:
            return []
        if bump:                                 # (hear() and person_started_speaking() raised it already)
            self._note_hold(why)
        t0 = self.clock()
        self._hold_gen += 1
        bg = self._cancel_background("held: someone spoke")    # first, so the worker cannot start a move after it
        ok = False
        try:
            ok = await self._urgent_halt()
        except Exception:  # noqa: BLE001
            log.exception("hold: halt failed")
        try:
            board = self.body.devices.tasks
            for t in list(board.open()):
                board.update("failed", t["label"])
        except Exception:  # noqa: BLE001
            pass
        if self.reflex:
            self.reflex.cancel_all()
            try:
                self.reflex.hush(10.0)
            except AttributeError:
                pass
        self.emit("hold", why=why, doing=doing, ok=ok, ms=round((self.clock() - t0) * 1000, 1))
        await self._await_background(bg)
        return doing

    async def _urgent_halt(self) -> bool:
        try:
            return await self.body.halt(0xFF, urgent=True)
        except TypeError:                        # a stand-in body without the urgent path (some unit tests)
            return await self.body.halt(0xFF)

    def _take_early_hold(self, source: str = "voice") -> tuple:
        """What the hold at the start of speech interrupted. Fix round 5 (W5.2): only the spoken words it was
        made for use it up; a typed or remote message in between sees it too (it arrived while the body was
        held) but leaves it for the words still coming, so that they are judged "active" as well."""
        early = self._early_hold
        if not early:
            return ()
        if self.clock() - early[1] > self.early_hold_s:
            self._early_hold = None
            return ()
        if source == "voice":
            self._early_hold = None
        return tuple(doing_now(self.policy, early[0]))      # its unlock may have ended before the words came (N12)

    def is_local_stop(self, text: str) -> bool:
        """True when the utterance holds a stop word anywhere ("please stop", "stop please", "wait",
        Arabic "قف"), in any supported language (review B02). A local stop never waits for the model;
        a stop said by mistake costs only a sit. The rule is stop_words.has_stop_word, unchanged."""
        return has_stop_word(text, self.config.defaults)

    def is_stop_only(self, text: str) -> bool:
        """Round 4, step 2: the utterance is nothing but a stop command, so the stop is the whole answer."""
        return is_stop_only(text, self.config.defaults)

    def submit(self, text: str, **kw) -> asyncio.Task:
        """Hand an utterance over without waiting (console and web use this, so 'stop' can barge in)."""
        return asyncio.create_task(self.hear(text, **kw))

    async def local_stop(self, text: str = "stop") -> TurnResult:
        t0 = self.clock()
        bg = self._cancel_background("stop")         # first, so the worker cannot start a move after it (B01)
        self.cancel_speech()
        r = await self.body.stop()
        if self._confirm_future is not None and not self._confirm_future.done():
            self._confirm_future.set_result(False)    # a stop answers a pending question with no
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
        await self._await_background(bg)
        return res

    async def hear(self, text: str, *, bearing_deg: float | None = None, source: str = "voice") -> TurnResult:
        # fix round 6 (G1): every utterance raises the hold counter first, synchronously, so that no movement
        # request older than these words sends another movement command (an older turn, a tool call, a
        # no-model move, a gesture, a background task); this utterance's own requests carry the new value
        token = self._note_hold("utterance")
        text = text.strip()
        stop_res = None
        if has_stop_word(text, self.config.defaults):
            # fix round 8 (W8.1): a listed stop word sends the full stop (protocol STOP) first, before the hold's
            # HALT, as before fix round 4 (review B02, R2). What was going on is read before the STOP ends it.
            pre = self.body_activity()
            before = getattr(self.body, "hold_count", None)
            stop_res = await self.local_stop(text)
            if token is not None and before == token and getattr(self.body, "last_stop_n", None) == token + 1:
                token += 1                           # its own stop: these words' requests may still move after it
            doing = await self.hold_on_speech("utterance", bump=False, doing=pre)
        else:
            # fix round 4 (R1): the hold comes first, before the words are read and before any model call
            doing = await self.hold_on_speech("utterance", bump=False)
        early = self._take_early_hold(source)
        doing = list(dict.fromkeys(list(early) + doing))
        self.emit("heard", text=text, source=source)
        plan = plan_turn(text, bool(doing), self.config.defaults, doing)       # the same in the evaluation (R5)
        self.emit("turn_plan", **plan.as_dict())
        if plan.stop:
            res = stop_res if stop_res is not None else await self.local_stop(text)
            if plan.pure:
                res.plan = plan.as_dict()
                return res
            # round 4, step 2: the stop stands; the rest of the sentence goes to the model with a note
            self.emit("stop_then_model", text=text, restricted=plan.restrict)
        pending = self._confirm_future is not None and not self._confirm_future.done()
        if pending and self._is_echo(text):
            self.emit("confirm_ignored", why="echo of the question", text=text)
            return TurnResult(local="confirm_ignored")
        self._speech_lang = speech_language(text, getattr(self, "_speech_lang", None))      # round 6 (G1)
        if pending:
            ans = self._answer(text)
            if ans is True and (self._speaking or not self._speech_q.empty()):
                # a yes that arrives while the question is still being spoken is not an answer (B09)
                self.emit("confirm_ignored", why="question still being spoken", text=text)
                return TurnResult(local="confirm_ignored")
            if ans is True and self._confirm_by != "voice_ok":
                # revision C (Q26): a spoken yes answers only a forget; anything that leaves the robot, costs
                # money or touches a security device needs a crown hold or the phone. Say how, once.
                self.emit("confirm_ignored", why="a spoken yes is not an answer here", text=text)
                if not self._confirm_reminded:
                    self._confirm_reminded = True
                    self.speak(spoken_yes_reminder_text(self._confirm_by, getattr(self, "_confirm_lang", "en")))
                return TurnResult(local="confirm_ignored")
            if ans is not None:
                self._confirm_answered_by = "voice"
                self._confirm_future.set_result(ans)
                self.emit("confirm_answer", allow=ans)
                return TurnResult(local="confirm", text="yes" if ans else "no")
        self.deliver_messages_on_name(text)               # revision C (Q31)
        if self._turn_active:
            self._superseded = True
            self.emit("barge_in", text=text)
            # a person talking over a running turn: the body was held above (R1; before fix round 4 only the
            # wheels were halted here), then the model is interrupted (review B02); the new turn decides
            self.cancel_speech()
            if self.client is not None:
                try:
                    await self.client.interrupt()
                except Exception:  # noqa: BLE001
                    pass
        async with self._turn_lock:
            return await self._turn_inner(text, bearing_deg, source, plan=plan, token=token)

    async def _turn_inner(self, text, bearing_deg, source, *, stop_heard: bool = False,
                          plan: TurnPlan | None = None, token: int | None = None) -> TurnResult:
        if token is None:                        # a caller of the old signature: the counter's value now
            token = getattr(self.body, "hold_count", None)
        with motion_request(self.body, "turn", token=token, fresh=token is not None):
            return await self._turn_body(text, bearing_deg, source, stop_heard=stop_heard, plan=plan, token=token)

    async def _turn_body(self, text, bearing_deg, source, *, stop_heard: bool, plan: TurnPlan | None,
                         token: int | None) -> TurnResult:
        if plan is None:                         # a caller of the old signature: a stop word while active
            plan = TurnPlan(active=stop_heard, hold=stop_heard, stop=stop_heard, pure=False, restrict=stop_heard)
        stop_heard = plan.stop
        self._turn_t0 = self.clock()
        self._superseded = False
        res = TurnResult(model=self.voice.model, stop_first=stop_heard, plan=plan.as_dict())
        self._turn = res
        self._turn_unlock = self.policy.unlock_epoch if self.policy.role == "owner" else None
        self._turn_token = token
        self._turn_gen = self._hold_gen
        self._turn_active = True
        # R2: after a stop word heard while the body was active, no tool that moves the body runs in this turn
        self.policy.stop_hold = plan.restrict
        quiet = plan.stop or plan.hold           # held or stopped: no nod and no thinking pose (the body stays still)
        try:
            if self.reflex and source == "voice" and not quiet:
                if self._acked_early is None:
                    res.ack_ms = round(await self.reflex.voice_turn_started(bearing_deg), 1)
                else:
                    res.ack_ms = self._acked_early
                self._acked_early = None
                self.emit("ack", ms=res.ack_ms)
                await self.reflex.voice_turn_ended()          # the person has finished: end of turn
            if not self.policy.spend.may_spend():
                # the model is not asked; simple body commands still work (fix round 2, 3c)
                res.local = "spend_cap"
                words = await self.reflex.answer_without_model(text, capped=True) if self.reflex else SPEND_CAP_TEXT
                self.speak(words)
                res.text = words
                return res
            if not self.online:
                # offline (review B03): answer at once with the offline intents; a background probe
                # brings the model back when the network answers
                self._ensure_reconnect()
                return await self._offline(text, res)
            self.role_wall_check()               # round 6 (P01): before the recap and the session are used
            if self._recycle_reason and self.connected:
                await self._recycle()
            if not self.connected:
                await self.connect()
            self._model_role = turn_role = self.policy.role
            if not self.connected:
                self._ensure_reconnect()
                return await self._offline(text, res)
            if self.reflex and not quiet:        # the thinking pose runs alongside the model call
                self._thinking_on = asyncio.create_task(self.reflex.thinking(True))
            await self._warm_house()
            deep = await self._maybe_deep(text, res)
            if self._superseded:                 # barged in before the model was even asked
                res.interrupted = True
                return res
            channel = "voice" if source == "voice" else "typed"
            house = self.house_block()            # round 6 (G2, G3): right after the [state] line
            prompt = (self.state_block(channel=channel, plan=plan) + "\n" + (house + "\n" if house else "")
                      if self.config.defaults.get("state_block", True) else "") + text
            self.emit("turn_start", prompt=prompt)
            lost = None
            try:
                await asyncio.wait_for(self._run_model_turn(prompt, res), self.turn_timeout_s)
            except asyncio.TimeoutError:
                # review B20: a whole turn (a hung tool included) is bounded by turn_timeout_s
                res.error = f"turn timeout: no end after {self.turn_timeout_s:g} s"
                await self._turn_timed_out()
            except ModelLost as e:
                res.error = f"model connection lost: {e}"
                lost = str(e)
                before = getattr(self.body, "hold_count", None)
                await self._model_lost(lost)
                if token is not None and before == token and getattr(self.body, "last_stop_n", None) == token + 1:
                    token += 1                   # the safe sit was this turn's own stop, nobody spoke since (G1)
            finally:
                if deep and self.connected:
                    try:
                        await self.client.set_model(self.voice.model)
                    except Exception:  # noqa: BLE001
                        self._recycle_reason = "could not switch back to the voice model"
            if lost is not None:
                # the lost utterance goes through the offline intents ("set a timer" still works), unless
                # the model had already started tools for it: then the safe sit stands (no replay)
                if not res.tools:
                    with motion_request(self.body, "offline replay", token=token, fresh=token is not None):
                        await self._offline(text, res)
                    res.error = f"model connection lost: {lost}"
                return res
            # fix round (M01): the owner's unlock may have ended while this turn ran (the loop's role wall then
            # cleared the recap and marked the session guest); the turn's words are kept only when the role is
            # still the one the turn started with, so an owner turn never reaches a guest's session
            self.role_wall_check()
            if turn_role != "owner" or (self._model_role == "owner" and self.policy.role == "owner"):
                self._recap.append(f"Person: {text}")
                if res.text:
                    self._recap.append(f"Risha: {res.text[:200]}")
            return res
        finally:
            self.policy.stop_hold = False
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
        if not self.policy.spend.may_spend():
            self.emit("deep_refused", reason="spend cap")
            return False
        if self.policy.role != "owner":
            self.emit("deep_refused", reason="owner only")
            return False
        if deep.needs_spoken_confirmation:
            asked_in, self._confirm_answered_by = self.policy.unlock_epoch, None
            lang = getattr(self, "_speech_lang", None) or "en"
            q = deep_question_text(lang, how=HOW_TO_ANSWER)          # round 6 (G1, P05)
            self.speak(q)
            loop = asyncio.get_running_loop()
            self._confirm_by = "crown_or_phone"           # revision C (Q26)
            self._confirm_lang = lang
            self._confirm_question = q
            self._confirm_reminded = False
            self._confirm_future = loop.create_future()
            self._confirm_qid = secrets.token_hex(8)      # round 7 (decision 3): every question has an id
            self.emit("confirm_asked", tool="deep model", reason="cost class", question=q, lang=lang,
                      question_id=self._confirm_qid)
            try:
                ok = await asyncio.wait_for(self._confirm_future, 20)
            except asyncio.TimeoutError:
                ok = False
            finally:
                self._confirm_future = None
                self._confirm_qid = None
                self._confirm_question = ""
            if ok and self._unlock_over(asked_in):       # fix round 1 (U7-08): no approval after a lock
                ok = False
            self.policy.audit.record("confirmation", tool="deep_model", answer=ok, by=self._confirm_answered_by)
            if not ok:
                return False
        await self.client.set_model(deep.model)
        res.model = deep.model
        self.emit("deep_model", model=deep.model)
        return True

    def _ensure_reconnect(self):
        if self._reconnect_task is None or self._reconnect_task.done():
            self._reconnect_task = asyncio.create_task(self._reconnect_loop())

    async def _default_net_probe(self) -> bool:
        """Cheap reachability check (no model call, no cost): a TCP connection to the API host, or to
        the HTTPS proxy when one is configured."""
        from urllib.parse import urlparse
        proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
        u = urlparse(proxy or os.environ.get("ANTHROPIC_BASE_URL") or "https://api.anthropic.com")
        host, port = u.hostname or "api.anthropic.com", u.port or (443 if u.scheme == "https" else 80)
        try:
            _r, w = await asyncio.wait_for(asyncio.open_connection(host, port), 3.0)
            w.close()
            return True
        except Exception:  # noqa: BLE001
            return False

    async def _reconnect_loop(self):
        """While offline: every reconnect_after_s probe the network in the background; when it answers,
        reconnect and go back online (the offline notice is then said again only after a new loss)."""
        try:
            while not self.online:
                await asyncio.sleep(self.reconnect_after_s)
                try:
                    ok = await self.net_probe()
                except Exception:  # noqa: BLE001
                    ok = False
                self.emit("net_probe", ok=ok)
                if not ok:
                    continue
                if self._turn_active:
                    continue
                if await self.connect(back_online=True):
                    return
        except asyncio.CancelledError:
            pass

    async def _offline(self, text, res):
        res.local = "offline"
        if self.reflex:
            # one sentence, at most 15 words on the first answer of an outage (round 4, fix round 2, 3b)
            reply = await self.reflex.answer_without_model(text)
        else:
            reply = "I'm offline right now."
        self.online = False
        self.speak(reply)
        res.text = reply
        return res

    # ------------------------------------------------------------------ the model turn

    async def _run_model_turn(self, prompt: str, res: TurnResult):
        q: asyncio.Queue = asyncio.Queue()
        from .spend_estimate import StreamTally
        tally = StreamTally()
        # review I-4: what this request sends is counted now, in case no result message ever comes (the
        # system prompt goes with every request; tool definitions and history are not counted)
        tally.sent(len(prompt) + len(self.persona_prompt_used or ""))
        try:
            await self.client.query(prompt)
        except Exception as e:  # noqa: BLE001
            raise ModelLost(f"query failed: {type(e).__name__}: {e}") from e
        try:
            await self._run_model_turn_stream(q, res, tally)
        finally:
            if not tally.result_seen:
                self._count_cut_off_turn(res, tally)

    def _count_cut_off_turn(self, res: TurnResult, tally):
        """Review I-4: a turn with no result message still costs money. Estimate it from the stream and add
        it to the monthly cap, marked as an estimate (method and error: spend_estimate.py)."""
        from .spend_estimate import role_price
        try:
            usd, details = tally.estimate(role_price(self.config.routing, res.model or self.voice.model))
        except Exception:  # noqa: BLE001 - never let the estimate hide the turn's own failure
            log.exception("spend estimate failed")
            return
        res.cost_estimated_usd = round(usd, 6)
        if usd > 0:
            state = self.policy.spend.add(usd, "voice turn (estimated: cut off before its result)")
            if state == "warn":
                self.emit("spend_warning", fraction=self.policy.spend.fraction)
        self.emit("spend_estimated", usd=round(usd, 6), **details)

    async def _run_model_turn_stream(self, q: asyncio.Queue, res: TurnResult, tally):
        from claude_agent_sdk import (AssistantMessage, ResultMessage, StreamEvent, TextBlock, ToolUseBlock,
                                      UserMessage)

        # A burst of buffered stream messages is handled without the event loop ever waiting (an unbounded
        # queue's put and get do not yield), which held the loop for up to 0.5 s in scripts/hb_stress.py and
        # starved the heartbeat check-in and the reflexes (FIXES-leftovers-brain.md item b). Both loops below
        # therefore give the loop a turn at least every YIELD_EVERY_S.
        def yielder():
            last = [time.monotonic()]

            async def maybe_yield():
                now = time.monotonic()
                if now - last[0] >= YIELD_EVERY_S:
                    await asyncio.sleep(0)
                    last[0] = time.monotonic()
            return maybe_yield

        reader_yield, consumer_yield = yielder(), yielder()

        async def reader():
            try:
                async for m in self.client.receive_response():
                    await q.put(m)
                    await reader_yield()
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
                await consumer_yield()
                if m is _END:
                    break
                if isinstance(m, Exception):
                    raise ModelLost(f"{type(m).__name__}: {m}")
                if isinstance(m, StreamEvent):
                    ev = m.event
                    et = ev.get("type")
                    tally.feed(ev)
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
                            over = b.name == "mcp__body__task" and self._turn_unlock_over()      # M7-2R01
                            self.emit("tool_use", name=b.name, input={} if over else b.input, ms=self._ms())
                            if res.first_tool_ms is None:
                                res.first_tool_ms = self._ms()
                elif isinstance(m, UserMessage):
                    for b in (m.content if isinstance(m.content, list) else []):
                        if type(b).__name__ == "ToolResultBlock" and getattr(b, "is_error", False):
                            txt = b.content if isinstance(b.content, str) else json.dumps(b.content)[:300]
                            self.emit("tool_refused", text=str(txt)[:300])
                elif isinstance(m, ResultMessage):
                    tally.result_seen = True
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
        if why == "role changed to guest":
            self._recap.clear()                  # fix round (M01): the guest's session never starts with an owner recap
        self.emit("session_recycle", reason=why)
        await self._disconnect()
        await self.connect()

    async def _turn_timed_out(self):
        self.emit("turn_timeout", s=self.turn_timeout_s)
        if self.client is not None:
            try:
                await asyncio.wait_for(self.client.interrupt(), 2.0)
            except Exception:  # noqa: BLE001
                pass
        r = await self.body.stop()
        self.emit("safe_state", result=r.reason, posture=self.body.state.posture)
        self._recycle_reason = "turn timeout"
        self.speak("That took too long, so I stopped.")

    async def _model_lost(self, why: str):
        self.emit("model_lost", reason=why)
        bg = self._cancel_background("model connection lost")
        r = await self.body.stop()
        t_end = self.clock() + 2.0
        while not self.body.state.seated and self.clock() < t_end:
            await asyncio.sleep(0.02)
        self.emit("safe_state", result=r.reason, posture=self.body.state.posture)
        self.online = False
        await self._disconnect()
        await self._await_background(bg)
        self._ensure_reconnect()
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

    BACKGROUND_BODY_TOOLS = ("task", "status")

    def _cancel_background(self, why: str) -> asyncio.Task | None:
        """Stop the background worker (review B01): a stop or a lost model connection ends the delegated
        task as failed. Returns the task to await (or None)."""
        bg = self._bg
        if bg is None or bg.done():
            return None
        self._bg_cancel_reason = why
        self._bg_cancel_t = self.clock()
        bg.cancel()
        self.emit("delegate_cancelled", reason=why)
        return bg

    async def _await_background(self, bg: asyncio.Task | None, timeout: float = 5.0):
        if bg is None:
            return
        try:
            await asyncio.wait_for(asyncio.shield(bg), timeout)
        except (asyncio.CancelledError, asyncio.TimeoutError):
            pass
        except Exception:  # noqa: BLE001
            log.exception("background task ended with an error")

    async def _bg_hook(self, input_data, tool_use_id=None, context=None):
        """PreToolUse for the background worker: no body tool except task and status, whatever its
        prompt or a model says (review B01); then the normal policy hook."""
        name = (input_data or {}).get("tool_name", "") or ""
        if name.startswith("mcp__body__") and name.removeprefix("mcp__body__") not in self.BACKGROUND_BODY_TOOLS:
            self.emit("policy", tool=name, decision="deny", reason="the background worker does not move the body")
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                           "permissionDecisionReason": "the background worker does not move the body"}}
        if name == "mcp__body__task":              # N12: the policy's audit line holds the task's own name only
            input_data = dict(input_data, tool_input=self._bg_board_args(input_data.get("tool_input"),
                                                                         must_be_open=False))
        return await self._hook(input_data, tool_use_id, context, background=True)

    async def _bg_can_use_tool(self, tool_name, input_data, context=None):
        """can_use_tool for the background worker: the same decision; its question carries the task's unlock (N10)."""
        token = _FROM_BACKGROUND.set(True)
        if tool_name == "mcp__body__task":         # N12, as in _bg_hook
            input_data = self._bg_board_args(input_data, must_be_open=False)
        try:
            return await self._can_use_tool(tool_name, input_data, context)
        finally:
            _FROM_BACKGROUND.reset(token)

    def _bg_guard(self, name: str, fn):
        """N10: a tool call of the background task that arrives after its unlock has ended (allowed a moment before)
        is not run: nothing is stored, shown or logged from it."""
        async def guarded(args):
            if self._bg_unlock_ended():
                return {"content": [{"type": "text", "text": "Not done: the owner's unlock has ended."}],
                        "is_error": True}
            token = _FROM_BACKGROUND.set(True)     # the agent library runs it on a task of its own
            try:
                return await fn(args)
            finally:
                _FROM_BACKGROUND.reset(token)
        self._bg_handlers[name] = guarded
        return guarded

    def _background_servers(self) -> dict:
        servers = self._servers(background=True)
        servers.pop("mind", None)
        from claude_agent_sdk import create_sdk_mcp_server, tool

        def body_fn(n):
            async def fn(args):
                return (await self.toolbox.call_tool(n, args)).as_mcp()
            return fn
        defs = [s for s in self.body_specs if s.name in self.BACKGROUND_BODY_TOOLS]
        cfg = create_sdk_mcp_server(name="body", version="0.1.0", tools=[
            tool(sp.name, sp.description, sp.input_schema)(
                self._bg_guard(f"bg.body.{sp.name}", self._wrap(f"bg.body.{sp.name}", body_fn(sp.name))))
            for sp in defs])
        if self.config.always_load:
            cfg = dict(cfg)
            cfg["alwaysLoad"] = True
        servers["body"] = cfg
        return servers

    async def _delegate_tool(self, args):
        task = str(args.get("task", "")).strip()
        label = (str(args.get("label") or task))[:40]
        why = delegate_refusal(task, self.policy.spend, bool(self._bg and not self._bg.done()))
        if why:
            return {"content": [{"type": "text", "text": why}], "is_error": True}
        owner, epoch = self.policy.role == "owner", self.policy.unlock_epoch      # round 7 (19); before any wait (N10)
        if not owner:                             # allowed in the unlock, which ended before the call got here
            return {"content": [{"type": "text", "text": BG_NOT_STARTED}], "is_error": True}
        await self.toolbox.call_tool("task", {"state": "start", "label": label})
        if self._unlock_over(epoch):
            self._board_failed(label)
            return {"content": [{"type": "text", "text": BG_NOT_STARTED}], "is_error": True}
        self._bg_token = self._turn_token if self._turn is not None else getattr(self.body, "hold_count", None)
        self._bg_cancel_reason = None
        self._bg_owner, self._bg_epoch, self._bg_label, self._bg_running = owner, epoch, label, False
        self._bg = asyncio.create_task(self._run_background(task, label))
        self.emit("delegate", task=task, label=label)
        return {"content": [{"type": "text", "text": delegate_accepted_text(label)}]}

    async def _run_background(self, task: str, label: str):
        self._bg_running = True
        _FROM_BACKGROUND.set(True)                 # for this task and what it starts (it has a context of its own)
        from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock
        role = self.config.role("agent")
        servers = self._background_servers()
        prompt = ("You are Risha's background worker. Do the task with the tools you have, then reply with "
                  "a result of at most two short spoken sentences: no lists, no Markdown. You cannot move the "
                  "body; use `task` for progress.")
        text, ok, cost, cancelled, spent = "", False, None, False, 0.0
        t = self.clock()
        from .spend_estimate import StreamTally, role_price
        tally = StreamTally()                     # review I-4: a task cut off before its result still costs money
        tally.sent(len(prompt) + len(task))
        try:
            client = self._make_client(self.options(role, system_prompt=prompt, servers=servers, hook=self._bg_hook,
                                                   can_use=self._bg_can_use_tool))
            async with client:
                await client.query(task)
                async for m in client.receive_response():
                    if isinstance(m, AssistantMessage):
                        text = " ".join(b.text for b in m.content if isinstance(b, TextBlock)) or text
                        usage = getattr(m, "usage", None)
                        tally.assistant(getattr(m, "message_id", None), usage if isinstance(usage, dict) else None,
                                        sum(len(getattr(b, "text", "") or "") for b in m.content))
                    elif isinstance(m, ResultMessage):
                        tally.result_seen = True
                        ok, cost = not m.is_error, m.total_cost_usd
                        if cost:                  # counted at once, so a later stop cannot lose it
                            spent += cost
                            self.policy.spend.add(cost, "background task")
                            cost = None
        except asyncio.CancelledError:
            cancelled, ok = True, False
            text = ""
        except Exception as e:  # noqa: BLE001
            text = f"The background task failed: {type(e).__name__}"
        finally:
            if not tally.result_seen:
                try:
                    est, details = tally.estimate(role_price(self.config.routing, role.model))
                except Exception:  # noqa: BLE001 - never let the estimate hide the task's own end
                    log.exception("spend estimate failed")
                    est, details = 0.0, {}
                if est > 0:
                    spent += est
                    self.policy.spend.add(est, "background task (estimated: cut off before its result)")
                self.emit("spend_estimated", usd=round(est, 6), background=True, **details)
        if not cancelled and self._bg_unlock_ended():
            # round 7 (decision 19): the owner's unlock ended while the task ran (and the periodic check has not
            # cancelled it yet): the result is dropped here, before it is spoken, shown or written anywhere
            cancelled, ok, text = True, False, ""
            self._bg_cancel_reason = BG_UNLOCK_ENDED
            self.emit("delegate_cancelled", reason=BG_UNLOCK_ENDED)
        if await self._board_end("done" if ok else "failed", label) and not cancelled:
            cancelled, text = True, ""             # cancelled (a lock, a stop) during the board's update (M7-105)
        # from here to the end nothing waits, so no lock and no cancel can come in between
        if not cancelled and self._bg_unlock_ended():       # the lock came during the update, no cancel yet
            cancelled, text = True, ""
            self._bg_cancel_reason = BG_UNLOCK_ENDED
            self.emit("delegate_cancelled", reason=BG_UNLOCK_ENDED)
        if cancelled:
            ok = False
            self._board_failed(label)
        done = self.emit("delegate_done", label=label, ok=ok, cancelled=cancelled, cost_usd=spent or None, text=text[:300],
                  s=round(self.clock() - t, 1), model=role.model,
                  reason=getattr(self, "_bg_cancel_reason", None) if cancelled else None)
        if cancelled and getattr(self, "_bg_cancel_reason", None) == BG_UNLOCK_ENDED:
            try:                                               # the owner's notice names the task only
                self.notify_owner("background_cancelled", bg_unlock_notice(label))
            except Exception:  # noqa: BLE001
                log.exception("owner notice failed")
        if cancelled:
            return                                             # stopped: nothing to report aloud
        self.speak(self._owner_speech(text[:300] if text else f"{label} is done.", label, result=True, event=done))

    async def _board_end(self, state: str, label: str) -> bool:
        """The task board's last update of a background task. A cancel that lands while it runs does not cut the
        task's end (its event, its notice, the closed board): True when one did."""
        t = asyncio.ensure_future(self.toolbox.call_tool("task", {"state": state, "label": label}))
        hit, until = False, None
        while not t.done():
            try:
                await asyncio.wait({t}, timeout=None if until is None else max(0.0, until - time.monotonic()))
            except asyncio.CancelledError:
                hit = True
                until = until or time.monotonic() + BG_BOARD_WAIT_S
            if until is not None and time.monotonic() >= until:
                t.cancel()                         # the board is closed directly (_board_failed)
                break
        if t.done() and not t.cancelled() and t.exception() is not None:
            log.error("task board update failed", exc_info=t.exception())
        return hit

    def _board_failed(self, label: str):
        """The board says "failed" for this task, whatever its last update said or did."""
        try:
            board = self.body.devices.tasks
            if any(x["label"] == label for x in board.open()):
                board.update("failed", label)
                if self.reflex:
                    self.reflex.tasks_changed()
            else:
                last = next((x for x in reversed(board.finished) if x["label"] == label), None)
                if last is not None:
                    last["state"] = "failed"
        except Exception:  # noqa: BLE001
            log.exception("task board update failed")

    async def background_done(self, timeout: float = 120.0) -> bool:
        if not self._bg:
            return True
        try:
            await asyncio.wait_for(asyncio.shield(self._bg), timeout)
            return True
        except asyncio.TimeoutError:
            return False
