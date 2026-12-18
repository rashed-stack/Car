"""The 16 body tools, one implementation behind two front ends.

    box = ToolBox(body, policy)                    # policy is optional
    result = await box.call_tool("go", {"distance_cm": 60})
    print(result.text, result.is_error)

    server = build_body_server(body, policy)       # in-process Agent SDK MCP server named "body"

Every result is a short text written for a model to read. Arguments are validated against rules
generated from the spec: numbers out of range are clamped and the result says so; anything else
wrong is refused with a short reason.
"""
from __future__ import annotations

import asyncio
import base64
import logging
import math
from dataclasses import dataclass, field
from pathlib import Path

from ..body import Body, MicrophonesOff, MotionResult, ShutterClosed
from ..body.devices import bearing_to
from ..body.gate import motion_request
from ..body.gestures import ClipError, GestureEngine
from ..paths import load_data, load_spec
from .schema import SERVER_NAME, SPEC_BY_NAME, SPECS, TOOL_NAMES, ToolRefusal, validate_args

log = logging.getLogger("risha.tools")

_CFG = load_data("tool_defaults.json")
# spec body_tools express.state_map (revision B): tool name -> expression state of spec 'expression'
EXPRESS_STATE_MAP = {k: v for k, v in next(t for t in load_spec()["body_tools"] if t["name"] == "express")
                     .get("state_map", {}).items() if k != "note"}


@dataclass
class ToolResult:
    text: str
    is_error: bool = False
    image: object | None = None            # body.devices.Image for the see tool
    data: dict = field(default_factory=dict)

    def as_mcp(self) -> dict:
        """The dict an Agent SDK tool handler returns (also the MCP CallToolResult content)."""
        content = [{"type": "text", "text": self.text}]
        if self.image is not None:
            content.append({"type": "image", "data": base64.b64encode(self.image.data).decode("ascii"),
                            "mimeType": self.image.media_type})
        return {"content": content, "is_error": self.is_error}


def _side(deg: float) -> str:
    if abs(deg) < 0.5:
        return "straight ahead"
    return f"{abs(deg):.0f} deg to my {'left' if deg > 0 else 'right'}"


def _cm(mm: float) -> str:
    return f"{mm / 10.0:.0f} cm"


class ToolBox:
    def __init__(self, body: Body, policy=None, *, reflex=None, skills_dir: str | Path | None = None):
        self.body = body
        self.policy = policy
        self.reflex = reflex
        self.gestures = GestureEngine(body)
        self.skills_dir = Path(skills_dir or _CFG["play_tool"]["skills_dir"]).expanduser()
        self.specs = SPECS
        self.names = TOOL_NAMES
        self.calls = 0
        self.clip_allowed = None        # optional: callable(skill folder) -> bool (product mode, review B18)
        # optional: callable(skill folder name) -> that listed skill's own folder, or None (review I-7: the app
        # has several skills folders, and a clip is found in its own skill's folder, not only under skills_dir)
        self.clip_root = None

    # --------------------------------------------------------------- entry

    async def call_tool(self, name: str, args: dict | None = None) -> ToolResult:
        """Run one body tool. Never raises: problems come back as a ToolResult with is_error set."""
        self.calls += 1
        audit = getattr(self.policy, "audit", None)
        try:
            # fix round 6 (G1): one movement request per tool call, or the caller's (a model turn, an utterance)
            with motion_request(self.body, f"tool {name}"):
                result = await self._call(name, args)
        except Exception as e:                      # a bug here must not take the agent loop down
            result = ToolResult(f"The {name} tool failed inside the robot ({type(e).__name__}: {e}).", True)
        if audit is not None:
            audit.record("tool_call", tool=name, input=args or {}, ok=not result.is_error, result=result.text)
        return result

    async def _call(self, name: str, args) -> ToolResult:
        if name == "stop":                          # always allowed, whatever the arguments or the policy
            return await self._stop({}, [])
        try:
            clean, notes = validate_args(name, args)
        except ToolRefusal as e:
            return ToolResult(f"Refused: {e}.", True)
        if self.policy is not None:
            d = await self.policy.authorize(f"mcp__{SERVER_NAME}__{name}", clean, layer="bodyd")
            if not d.allowed:
                return ToolResult(d.reason[:1].upper() + d.reason[1:] + ("" if d.reason.endswith(".") else "."), True)
            if d.updated_input is not None:
                notes.append(d.reason)
                clean = {**clean, **d.updated_input}
        result = await getattr(self, "_" + name)(clean, notes)
        if notes:
            result.text += " Note: " + "; ".join(notes) + "."
        return result

    def _motion_text(self, r: MotionResult, done: str, cannot: str) -> ToolResult:
        if r.ok:
            return ToolResult(done)
        return ToolResult(f"{cannot}: {r.reason}.", True, data={"code": r.code})

    # --------------------------------------------------------------- tools

    async def _look(self, a, notes) -> ToolResult:
        body, dev = self.body, self.body.devices
        target = a["target"]
        yaw, pitch = a["yaw_deg"], a["pitch_deg"]
        what = f"yaw {yaw:g}, pitch {pitch:g}"
        if target == "sound":
            try:
                v = dev.microphones.direction()
            except MicrophonesOff:
                return ToolResult("Microphones off.", True)
            if v is None:
                return ToolResult("I have not heard a voice to look toward.", True)
            yaw, pitch, what = v["bearing_deg"], 5.0, "the last voice, " + _side(v["bearing_deg"])
        elif target == "person":
            p = dev.vision.person()
            if p is None:
                why = "shutter closed, so I cannot see people" if not dev.crest.camera_available else "no person in view"
                return ToolResult(why[:1].upper() + why[1:] + ".", True)
            yaw, pitch, what = p["bearing_deg"], 10.0, "the person, " + _side(p["bearing_deg"])
        elif target.startswith("place:"):
            place = dev.places.get(target[6:])
            if place is None:
                return ToolResult(f"I do not know a place called {target[6:]!r}.", True)
            s = body.state
            yaw, _ = bearing_to(s.x_mm, s.y_mm, s.heading_deg, place["x_mm"], place["y_mm"])
            pitch, what = 0.0, f"{target[6:]}, " + _side(yaw)
        lim = SPEC_BY_NAME["look"].rules
        if not lim["yaw_deg"]["min"] <= yaw <= lim["yaw_deg"]["max"]:
            notes.append("that is behind me; the head turned as far as it goes")
        yaw = max(lim["yaw_deg"]["min"], min(lim["yaw_deg"]["max"], yaw))
        pitch = max(lim["pitch_deg"]["min"], min(lim["pitch_deg"]["max"], pitch))
        r = await body.look(yaw, pitch)
        if r.clamped:
            notes.append("the head stopped at its limit on " + ", ".join(r.clamped))
        if r.envelope:                              # spec: the tool clamps to the envelope first and says so
            got = body.state.joints_deg
            notes.append("kept inside the neck and head envelope: " + ", ".join(
                f"{j} {got[j]:.0f} deg" if got.get(j) is not None else j for j in r.envelope))
        if body.person_speaking and r.ok:
            notes.append("moved slowly because a person is speaking")
        if r.ok and target == "angles":                 # review B23: report the angles reached
            got = body.state.joints_deg
            gy, gp = got.get("H1"), got.get("H2")
            if gy is not None and gp is not None:
                if abs(gy - a["yaw_deg"]) > 0.5 or abs(gp - a["pitch_deg"]) > 0.5:
                    notes.append(f"asked yaw {a['yaw_deg']:g}, pitch {a['pitch_deg']:g}")
                what = f"yaw {gy:.0f}, pitch {gp:.0f}"
        return self._motion_text(r, f"Looking at {what}.", "Could not look there")

    async def _express(self, a, notes) -> ToolResult:
        r, shown = await self.gestures.express(a["name"], a["intensity"])
        parts = [p for p in (f"eyes {shown['eyes']}", shown["light"] and f"light {shown['light']}",
                             shown["sound"] and f"sound {shown['sound']}") if p]
        if shown["frozen"]:
            notes.append("neck and tail stayed still because a person is speaking")
        out = self._motion_text(r, f"Showed {a['name']} ({', '.join(parts)}).", f"Could not finish {a['name']}")
        out.data["state"] = EXPRESS_STATE_MAP.get(a["name"], a["name"])    # spec body_tools express state_map
        return out

    async def _posture(self, a, notes) -> ToolResult:
        owner = self.policy is not None and self.policy.role == "owner"
        r = await self.body.posture(a["pose"], owner_asked=owner)
        now = self.body.state.posture
        if r.ok:
            return ToolResult(f"Now in posture {r.posture or now}." if r.reason != "already there"
                              else f"Already in posture {now}.")
        return ToolResult(f"Could not change to {a['pose']}: {r.reason}. Posture is {now}.", True, data={"code": r.code})

    async def _go(self, a, notes) -> ToolResult:
        dist_mm, turn = a["distance_cm"] * 10.0, a["turn_deg"]
        if round(dist_mm) == 0 and round(turn * 100) == 0:
            return ToolResult("Nothing to do: distance and turn are both zero.", True)
        r = await self.body.go(dist_mm, turn, pace=a["pace"])
        if r.distance_mm is None:
            hint = {"ERR_POSTURE": " Use posture stand first.",
                    "ERR_REVERSE_NOT_RETRACE": " To go further back, turn around and drive forward.",
                    "LIMITS_MISMATCH": ""}.get(r.code, "")
            return ToolResult(f"Did not move: {r.reason}.{hint}", True, data={"code": r.code})
        moved = []
        if turn:
            moved.append(f"turned {abs(r.turn_deg):.0f} deg {'left' if r.turn_deg >= 0 else 'right'}")
        if dist_mm:
            moved.append(f"moved {_cm(abs(r.distance_mm))} {'forward' if dist_mm > 0 else 'back'}"
                         + ("" if r.ok else f" of {_cm(abs(dist_mm))}"))
        text = (", ".join(moved) or "did not move").capitalize() + f". Stopped: {r.reason}."
        after = self.body.state.posture
        if not r.ok and after != "stand":
            text += f" Posture is now {after}."
        return ToolResult(text, not r.ok, data={"code": r.code, "distance_mm": r.distance_mm, "turn_deg": r.turn_deg})

    async def _go_to(self, a, notes) -> ToolResult:
        body, dev, cfg = self.body, self.body.devices, _CFG["go_to_tool"]
        target, s = a["target"], self.body.state
        stop_short, dock = 0.0, False
        if target == "pad":
            if s.on_pad:
                return ToolResult("Already on the pad.")
            pad = dev.vision.pad()
            if pad is None:
                return ToolResult("I cannot see the pad from here." if dev.crest.camera_available
                                  else "Shutter closed, so I cannot see the pad.", True)
            bearing, dist = bearing_to(s.x_mm, s.y_mm, s.heading_deg, *pad)
            if dist > cfg["pad_max_m"] * 1000:
                return ToolResult(f"The pad is {dist / 1000:.1f} m away; I dock from {cfg['pad_max_m']} m or less.", True)
            # drive through the pad centre until the dock point (behind the axle) is over it
            ang = math.radians(s.heading_deg + bearing)
            back = -body.dock_offset_mm
            goal, dock, label = (pad[0] + back * math.cos(ang), pad[1] + back * math.sin(ang)), True, "the pad"
        elif target == "voice":
            try:
                v = dev.microphones.direction()
            except MicrophonesOff:
                return ToolResult("Microphones off.", True)
            if v is None:
                return ToolResult("I have not heard a voice to go to.", True)
            if v["distance_m"] > cfg["voice_max_m"]:
                return ToolResult(f"The voice is about {v['distance_m']:.1f} m away; I go to voices within "
                                  f"{cfg['voice_max_m']:g} m.", True)
            ang = math.radians(s.heading_deg + v["bearing_deg"])
            goal = (s.x_mm + v["distance_m"] * 1000 * math.cos(ang), s.y_mm + v["distance_m"] * 1000 * math.sin(ang))
            stop_short, label = cfg["stop_from_person_m"] * 1000, "the voice"
        else:
            place = dev.places.get(target[6:])
            if place is None:
                return ToolResult(f"I do not know a place called {target[6:]!r}.", True)
            goal, label = (place["x_mm"], place["y_mm"]), target[6:]
            if math.hypot(goal[0] - s.x_mm, goal[1] - s.y_mm) > cfg["max_path_m"] * 1000:
                return ToolResult(f"{label} is more than {cfg['max_path_m']:g} m away; that is too far for one trip.", True)
        if body.state.posture != "stand":          # revision C: the wheels move only standing (tall too: lower first)
            owner = self.policy is not None and self.policy.role == "owner"
            up = await body.posture("stand", owner_asked=owner, dock_approach=dock)
            if not up.ok:
                return ToolResult(f"Could not stand up to go: {up.reason}.", True, data={"code": up.code})
        r = await body.drive_to(goal[0], goal[1], stop_short_mm=stop_short, max_path_mm=cfg["max_path_m"] * 1000,
                                dock_approach=dock, stuck_s=cfg["stuck_s"])
        went = f"moved {_cm(r.distance_mm or 0)}"
        if not r.ok:
            if r.code == "STUCK" and self.reflex is not None:
                await self.reflex.stuck("go_to")
            return ToolResult(f"Did not reach {label}: {r.reason}; {went}. Posture is {body.state.posture}.", True,
                              data={"code": r.code, "distance_mm": r.distance_mm})
        if not dock:
            return ToolResult(f"Reached {label}; {went}." if not stop_short
                              else f"Stopped {_cm(stop_short)} from {label}; {went}.", data={"distance_mm": r.distance_mm})
        sat = await body.posture("sit", dock_approach=True)
        await asyncio.sleep(0.25)
        s = body.state
        if sat.ok and s.on_pad:
            return ToolResult(f"On the pad and {'charging' if s.charging else 'seated'}; {went}.")
        return ToolResult(f"Reached the pad and sat, but there is no charge contact; {went}.", True)

    async def _knock(self, a, notes) -> ToolResult:
        from ..body.body import H2_SAFE
        if H2_SAFE is not None:
            import logging
            logging.getLogger("risha.tools").warning(
                "knock on a revision B head: the spine's knock pose leaves H2 range %s (open spec proposal Q16)", H2_SAFE)
        r = await self.body.knock(a["taps"])
        if r.ok:
            return ToolResult(f"Knocked {r.taps} time{'s' if r.taps != 1 else ''}.")
        done = f" after {r.taps} tap{'s' if r.taps != 1 else ''}" if r.taps else ""
        return ToolResult(f"Could not knock{done}: {r.reason}.", True, data={"code": r.code})

    async def _play(self, a, notes) -> ToolResult:
        root = self.skills_dir
        rel = Path(str(a["clip"]))
        if self.clip_root is not None and rel.parts and not rel.is_absolute() and ".." not in rel.parts:
            own = self.clip_root(rel.parts[0])
            if own is None:
                return ToolResult(f"Refused: no listed skill has the folder {rel.parts[0]!r}.", True)
            root = Path(own).parent
        try:
            clip = self.gestures.load_clip(a["clip"], root)
        except ClipError as e:
            return ToolResult(f"Refused: {e}.", True)
        folder = root / rel.parts[0]
        if self.clip_allowed is not None and not self.clip_allowed(folder):
            return ToolResult("Refused: that skill is not approved by the owner.", True)
        r = await self.gestures.play_clip(clip)
        return self._motion_text(r, f"Played {clip.name} ({clip.duration_s:.1f} s, {len(clip.frames)} keyframes).",
                                 f"Stopped playing {clip.name}")

    async def _stop(self, a, notes) -> ToolResult:
        r = await self.body.stop()
        if self.reflex is not None:
            self.reflex.cancel_all()
        return ToolResult("Stopped. Sitting down." if r.ok else f"Stop sent; {r.reason}.", not r.ok)

    async def _see(self, a, notes) -> ToolResult:
        try:
            img = self.body.devices.camera.capture(a["mode"])
        except ShutterClosed:
            return ToolResult("Shutter closed.", True)
        if getattr(self.policy, "remote_active", False):
            # revision C (Q18): each photo of a remote session is marked in the room: a shutter chime and a white
            # flash of both eyes (the white camera light only shows that the camera has power)
            dev = self.body.devices
            try:
                dev.speaker.sound("shutter")
            except Exception:  # noqa: BLE001
                log.exception("shutter chime failed")
            try:
                dev.eyes.flash("white")
            except Exception:  # noqa: BLE001
                log.exception("eye flash failed")
        # review S21: product mode drops photo frames from history after the turn; owner mode (Claude Code)
        # keeps them in the session's history, so the text must not promise otherwise
        if getattr(self.policy, "mode", "product") == "owner":
            return ToolResult(f"Photo taken ({a['mode']}, {img.width}x{img.height}). It stays in this session's history "
                              "(owner mode); it is not saved to disk.", image=img, data={"ephemeral": False})
        return ToolResult(f"Photo taken ({a['mode']}, {img.width}x{img.height}). It is dropped from history after this turn.",
                          image=img, data={"ephemeral": True})

    async def _hear_direction(self, a, notes) -> ToolResult:
        try:
            v = self.body.devices.microphones.direction()
        except MicrophonesOff:
            return ToolResult("Microphones off.", True)
        if v is None:
            return ToolResult("No voice heard yet.")
        age = max(0.0, asyncio.get_running_loop().time() - v["t"])
        return ToolResult(f"Last voice: {_side(v['bearing_deg'])}, about {v['distance_m']:.1f} m away, {age:.0f} s ago.",
                          data=dict(v))

    async def _say(self, a, notes) -> ToolResult:
        text = a["text"].strip()
        if not text:
            return ToolResult("Refused: there is nothing to say.", True)
        quiet = self.policy is not None and self.policy.quiet_hours_now()
        volume = self.policy.config["quiet_hours"]["say_volume"] if quiet else 1.0
        from ..voice.numbers import speakable           # round 4, step 3: numbers as words for the voice
        duration = self.body.devices.speaker.say(speakable(text), a["style"], volume)
        return ToolResult(f"Speaking now, about {duration:.1f} s ({a['style']}).", data={"duration_s": duration})

    async def _light(self, a, notes) -> ToolResult:
        cfg = _CFG["light_tool"]
        r = await self.body.lights(a["pattern"], a["colour"], brightness_pct=cfg["brightness_pct"],
                                   duration_ms=cfg["duration_ms"])
        shown = self.body.lights_log[-1]["colour"].lower() if r.ok and self.body.lights_log else a["colour"]
        if r.ok and shown != a["colour"] and a["pattern"] != "off":
            notes.append("shown in violet because this is a remote session")
        done = "Lights off." if a["pattern"] == "off" else f"Showing {a['pattern']} in {shown}."
        return self._motion_text(r, done, "Could not change the lights")

    async def _show(self, a, notes) -> ToolResult:
        cfg = _CFG["show_tool"]
        self.body.devices.eyes.show(a["kind"], a["payload"], cfg["max_seconds"], cfg["eye"])
        return ToolResult(f"Showing {a['kind']} in the {cfg['eye']} eye for up to {cfg['max_seconds'] // 60} minutes.")

    async def _task(self, a, notes) -> ToolResult:
        board = self.body.devices.tasks
        label = a["label"] or "task"
        t = board.update(a["state"], label, a["progress"])
        n = len(board.open())
        if self.reflex is not None:
            self.reflex.tasks_changed()
        if a["state"] == "start":
            return ToolResult(f"Task '{label}' started; the tail ticks while it runs ({n} open).")
        if a["state"] == "progress":
            return ToolResult(f"Task '{label}' at {t['progress'] * 100:.0f} %.")
        return ToolResult(f"Task '{label}' {a['state']}; {n} still open.")

    async def _status(self, a, notes) -> ToolResult:
        body = self.body
        s = body.state
        lines = []
        try:
            st = await body.status()
        except Exception:
            st = None
        batt = "unknown" if s.battery_pct is None else f"{s.battery_pct} % ({s.battery_mV / 1000:.1f} V)"
        lines.append(f"Battery {batt}{', charging' if s.charging else ''}; {'on the pad' if s.on_pad else 'not on the pad'}.")
        lines.append(f"Posture {s.posture}; controller {s.controller_state.lower().replace('_', ' ')}"
                     + (f"; blocked by: {', '.join(n.lower() for n in s.inhibits)}" if s.inhibits else "") + ".")
        cam = "camera on" if s.crest == "up" else "camera covered"
        mic = "microphones off" if s.crest == "flat" else "microphones on"
        lines.append(f"Crest {s.crest}: {cam}, {mic}.")
        lines.append(f"Body: {s.body_type} (identity {s.identity_status.lower()}).")
        temps = [t for t in s.servo_temp_C.values() if t is not None]
        if temps:
            hot = max(s.servo_temp_C, key=lambda j: s.servo_temp_C[j] if s.servo_temp_C[j] is not None else -999)
            lines.append(f"Servos up to {max(temps)} C ({hot}); thermal step {s.thermal_step.lower()}.")
        if st is not None:
            fault = st["last_fault"].lower() if st["last_fault"] else "none"
            latched = ", ".join(f.lower() for f in st["faults"]) or "none"
            lines.append(f"Faults latched: {latched}; last fault: {fault}; last reflex: "
                         f"{(st['last_reflex'] or 'none').lower()}.")
        else:
            lines.append("No link to the body controller right now.")
        if self.policy is not None:
            p = self.policy.summary()
            unlock = f"owner unlocked for {p['unlock_minutes_left']:.0f} more min" if p["role"] == "owner" \
                and p["mode"] == "product" else ("owner session" if p["mode"] == "owner" else "guest (locked)")
            lines.append(f"Mode: {p['mode']}; {unlock}" + ("; remote session" if p["remote_session"] else "") + ".")
        else:
            lines.append("Mode: not set (no policy attached).")
        data = {"battery_pct": s.battery_pct, "posture": s.posture, "on_pad": s.on_pad, "crest": s.crest,
                "body_type": s.body_type, "faults": list(s.faults), "x_mm": s.x_mm, "y_mm": s.y_mm,
                "heading_deg": s.heading_deg}
        return ToolResult(" ".join(lines), data=data)

    async def _places(self, a, notes) -> ToolResult:
        places, s = self.body.devices.places, self.body.state
        op, name = a["op"], (a["name"] or "").strip()
        if op == "list":
            known = places.list()
            if not known:
                return ToolResult(f"No places named yet (room for {places.limit}).")
            parts = []
            for n, p in known.items():
                b, d = bearing_to(s.x_mm, s.y_mm, s.heading_deg, p["x_mm"], p["y_mm"])
                parts.append(f"{n} ({d / 1000:.1f} m, {_side(b)})")
            return ToolResult(f"{len(known)} of {places.limit} places: " + "; ".join(parts) + ".")
        if not name:
            return ToolResult(f"Refused: {op} needs a name.", True)
        if op == "name_here":
            why = places.name_here(name, s.x_mm, s.y_mm, s.heading_deg)
            return ToolResult(f"Refused: {why}.", True) if why else ToolResult(f"This spot is now '{name.lower()}'.")
        return ToolResult(f"Forgot '{name.lower()}'.") if places.forget(name) \
            else ToolResult(f"I do not know a place called {name!r}.", True)


def build_body_server(body: Body, policy=None, *, reflex=None, skills_dir=None, toolbox: ToolBox | None = None):
    """An in-process Agent SDK MCP server named "body": tool names are mcp__body__<name>.

    Pass the returned config in ClaudeAgentOptions(mcp_servers={"body": server}). To call the same
    tools directly as well, build a ToolBox yourself and pass it as `toolbox`."""
    from claude_agent_sdk import create_sdk_mcp_server, tool

    box = toolbox or ToolBox(body, policy, reflex=reflex, skills_dir=skills_dir)

    def make(spec):
        @tool(spec.name, spec.description, spec.input_schema)
        async def handler(args):
            return (await box.call_tool(spec.name, args)).as_mcp()
        return handler

    return create_sdk_mcp_server(name=SERVER_NAME, version="0.1.0", tools=[make(s) for s in box.specs])
