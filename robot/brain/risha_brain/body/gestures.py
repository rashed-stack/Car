"""The gesture engine: built-in expression states and motion clips from skills.

A gesture is a short list of keyframes for the neck, head and tail. It never commands the hips or
the wheels. Every frame goes to the controller as one JOINT_MOVE, so the controller's soft ranges
and speed caps apply whatever a gesture or clip asks for.
"""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from pathlib import Path

from ..paths import load_data, load_limits
from ..link.codec import ENVELOPE_JOINTS, envelope_violation, mask_of
from .body import CORE_JOINTS, H2_SAFE, JOINTS, Body, MotionResult
from .gate import motion_request

EXPRESSIONS: dict = load_data("expressions.json")["expressions"]
_CFG = load_data("tool_defaults.json")
EXPRESS_MAX_S = _CFG["express_tool"]["max_seconds"]
CLIP_MAX_S = _CFG["play_tool"]["max_seconds"]


# fix round 5 (W5.1): a gesture or clip of several steps that was stopped or halted between two steps ends there
HELD = MotionResult(False, "held: someone spoke, so the rest of the movement was cancelled", "HALTED")
_PAUSE_SLICE_S = 0.02          # a pause step is slept in slices this long, so a hold ends it at once


def _held() -> MotionResult:
    return MotionResult(HELD.ok, HELD.reason, HELD.code)


async def _pause(body: Body, seconds: float, mark: int, mask: int) -> bool:
    """Sleep a pause step; False as soon as the body is stopped or halted on these resources (W5.1)."""
    loop = asyncio.get_running_loop()
    end = loop.time() + seconds
    while True:
        if body.halted_since(mark, mask):
            return False
        left = end - loop.time()
        if left <= 0:
            return True
        await asyncio.sleep(min(_PAUSE_SLICE_S, left))


class ClipError(Exception):
    """A clip that fails the schema check or the kinematic dry run; the message says why."""


@dataclass
class Clip:
    name: str
    frames: list            # [(t_ms, {joint: degrees})]
    duration_s: float


def _gesture_mask(frames) -> int:
    joints = {j for f in frames for part in ("rel", "abs") for j in f.get(part, {})}
    return (mask_of("joint_mask", {j: 0 for j in joints}) if joints else 0) or 0xFF


def _rest_pose() -> dict:
    """The rest pose (protocol/limits.json poses.neck_rest_cdeg, read, not edited), in degrees per joint."""
    lim = load_limits()
    return {j: c / 100.0 for j, c in zip(lim["joint_order"], lim["poses"]["neck_rest_cdeg"])}


_REST = _rest_pose()


def _back_ms(g: dict, driver: str) -> int:
    """The move back to where the gesture began, in ms (0: none). end_at_start on every path; round 7 (decision 18):
    end_at_start_tool only when the express tool plays it (any driver but the reflex, which restores the pose
    itself)."""
    return int(g.get("end_at_start_ms") or (g.get("end_at_start_tool_ms") if driver != "reflex" else 0) or 0)


def expression_duration_s(name: str, driver: str = "agent") -> float:
    """The whole gesture: its frames, plus the move back to where it began for an end_at_start expression."""
    g = EXPRESSIONS[name]
    return (sum(f["ms"] for f in g["frames"]) + _back_ms(g, driver)) / 1000.0


class GestureEngine:
    def __init__(self, body: Body):
        self.body = body

    # ------------------------------------------------------ expressions

    async def express(self, name: str, intensity: float = 0.7, *, driver: str = "agent") -> tuple[MotionResult, dict]:
        """Play a built-in expression: eyes, light, sound and motion. Returns (result, what was shown).

        Large joints stay still while a person is speaking (the body enforces it). The whole gesture is one
        movement request (fix round 6, G1): after a hold or a stop the gate sends none of its later steps."""
        with motion_request(self.body, f"express {name}"):
            return await self._express(name, intensity, driver)

    async def _express(self, name: str, intensity: float, driver: str) -> tuple[MotionResult, dict]:
        g = EXPRESSIONS[name]
        body, dev = self.body, self.body.devices
        mark = body.halt_mark()          # fix round 5 (W5.1): a stop or halt after this ends the whole gesture
        mask = _gesture_mask(g["frames"])
        shown = {"eyes": g["eyes"], "light": None, "sound": g["sound"], "frozen": []}
        dev.eyes.express(g["eyes"], intensity)
        if g["sound"] and not body.person_speaking:
            dev.speaker.sound(g["sound"])
        else:
            shown["sound"] = None
        if g["light"]:
            pattern, colour, brightness, ms = g["light"]
            r = await body.lights(pattern, colour, brightness_pct=int(brightness * max(0.3, intensity) / 0.7),
                                  duration_ms=ms)
            shown["light"] = f"{pattern.lower()} {colour.lower()}" if r.ok else None
        start = dict(body.state.joints_deg)
        # round 6 (G4): the joints an expression lists under start_from_rest play their offsets from the rest pose,
        # not from where the head is, so the end pose is the same every time and repeats do not add up
        base = {j: (start.get(j) or 0.0) for j in start}
        for j in g.get("start_from_rest") or ():
            base[j] = _REST[j]
        result = MotionResult(True, "done", "DONE")
        played_rel: set = set()
        for frame in g["frames"]:
            targets = {}
            for j, off in frame.get("rel", {}).items():
                targets[j] = base.get(j, 0.0) + off * intensity
                played_rel.add(j)
            for j, deg in frame.get("abs", {}).items():
                targets[j] = deg * intensity
            if not targets:
                if not await _pause(body, frame["ms"] / 1000.0, mark, mask):
                    result = _held()
                    break
                continue
            if body.halted_since(mark, mask):     # held between two steps: the next step is never sent (W5.1)
                result = _held()
                break
            if body.person_speaking:
                shown["frozen"] = sorted(set(shown["frozen"]) | {j for j in targets if j in ("N1", "N2", "T1")})
            r = await body.move_joints(targets, duration_ms=frame["ms"], driver=driver, name=f"express {name}")
            if not r.ok and r.code != "SPEAKING":
                result = r
                break
        else:
            # round 6 (G4): an end_at_start expression (sorry) moves the joints it played back to where they were
            # when it began, as yes and no do; never after a stop or a hold during the gesture
            back_ms = _back_ms(g, driver)
            if back_ms and played_rel:
                if body.halted_since(mark, mask):
                    result = _held()
                else:
                    back = {j: (start.get(j) or 0.0) for j in sorted(played_rel)}
                    r = await body.move_joints(back, duration_ms=back_ms, driver=driver, name=f"express {name}")
                    if not r.ok and r.code != "SPEAKING":
                        result = r
        return result, shown

    # ------------------------------------------------------------ clips

    def load_clip(self, clip: str, skills_dir: str | Path) -> Clip:
        """Schema check and kinematic dry run of a clip file inside a skill folder.

        The file is JSON: {"version": 1, "name": "...", "frames": [{"t_ms": 0, "joints": {"H1": 0.2}}, ...]}
        with joint values in normalised units: -1 is the joint's soft minimum, +1 its soft maximum.
        Raises ClipError with a plain reason."""
        root = Path(skills_dir).expanduser().resolve()
        rel = Path(clip)
        if rel.is_absolute() or ".." in rel.parts:
            raise ClipError("the clip path must be relative and inside a skill folder")
        path = (root / rel).resolve()
        if root not in path.parents:
            raise ClipError("the clip path must be inside a skill folder")
        parts = path.relative_to(root).parts
        if len(parts) != 3 or parts[1] != "moves" or not parts[2].endswith(".json"):
            raise ClipError("a clip lives at <skill>/moves/<name>.json")
        if not path.is_file():
            raise ClipError(f"no such clip: {clip}")
        if path.stat().st_size > 256 * 1024:
            raise ClipError("the clip file is larger than 256 kB")
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            raise ClipError(f"the clip is not valid JSON ({e})") from None
        return self.check_clip(doc, path.stem)

    def check_clip(self, doc, name: str = "clip") -> Clip:
        if not isinstance(doc, dict) or doc.get("version") != 1 or not isinstance(doc.get("frames"), list):
            raise ClipError('a clip needs "version": 1 and a "frames" list')
        extra = set(doc) - {"version", "name", "frames", "description"}
        if extra:
            raise ClipError(f"unknown clip key {sorted(extra)[0]!r}; clips carry joint keyframes only")
        if not 1 <= len(doc["frames"]) <= 400:
            raise ClipError("a clip has 1 to 400 frames")
        limits = self.body.limits["joints"]
        safety = self.body.limits.get("safety") or self.body._own_limits["safety"]
        frames, last_t = [], -1
        pos = {j: self.body.state.joints_deg.get(j) or 0.0 for j in CORE_JOINTS}
        for i, fr in enumerate(doc["frames"]):
            if not isinstance(fr, dict) or set(fr) - {"t_ms", "joints"} or not isinstance(fr.get("joints"), dict):
                raise ClipError(f'frame {i} must be {{"t_ms": ..., "joints": {{...}}}}')
            t = fr.get("t_ms")
            if isinstance(t, bool) or not isinstance(t, (int, float)) or t < 0 or t <= last_t:
                raise ClipError(f"frame {i}: t_ms must increase")
            if t > CLIP_MAX_S * 1000:
                raise ClipError(f"clips last at most {CLIP_MAX_S} s")
            targets = {}
            for j, v in fr["joints"].items():
                if j not in CORE_JOINTS:
                    raise ClipError(f"frame {i}: {j!r} is not allowed; clips move only {', '.join(CORE_JOINTS)} "
                                    "(never the hips or the wheels)")
                if isinstance(v, bool) or not isinstance(v, (int, float)) or not -1.0 <= v <= 1.0:
                    raise ClipError(f"frame {i}: {j} must be between -1 and 1")
                lim = limits[JOINTS.index(j)]
                lo, hi = lim["min_cdeg"] / 100.0, lim["max_cdeg"] / 100.0
                if j == "H2" and H2_SAFE is not None:      # review B14: -1..1 spans the safe head pitch
                    lo, hi = max(lo, H2_SAFE[0]), min(hi, H2_SAFE[1])
                targets[j] = lo + (v + 1.0) / 2.0 * (hi - lo)
            # dry run part 1 (review B15, spec brain.skills): the pose must stay inside the neck and head
            # envelope; a clip that leaves it is refused, never clamped and reported as played
            pose = {**pos, **targets}
            bad = envelope_violation(safety, [int(round(pose[jn] * 100)) for jn in ENVELOPE_JOINTS])
            if bad:
                from ..link.codec import bit_names
                raise ClipError(f"frame {i} leaves the neck and head envelope "
                                f"({', '.join(bit_names('envelope_violation', bad)).lower()})")
            # kinematic dry run: the speed each joint needs between keyframes must be under its cap
            dt = (t - max(last_t, 0)) / 1000.0
            for j, deg in targets.items():
                cap = limits[JOINTS.index(j)]["speed_cap_dps"]
                dist = abs(deg - pos[j])
                if i > 0 and dist / dt > cap + 1e-6:
                    raise ClipError(f"frame {i}: {j} would need {dist / dt:.0f} deg/s; its cap is {cap} deg/s")
                pos[j] = deg
            frames.append((int(t), targets))
            last_t = t
        return Clip(str(doc.get("name") or name), frames, last_t / 1000.0)

    async def play_clip(self, clip: Clip, *, driver: str = "agent") -> MotionResult:
        """Play a skill's clip; the whole clip is one movement request (fix round 6, G1)."""
        with motion_request(self.body, f"play {clip.name}"):
            return await self._play_clip(clip, driver)

    async def _play_clip(self, clip: Clip, driver: str) -> MotionResult:
        prev = 0
        mark = self.body.halt_mark()     # fix round 5 (W5.1): a stop or halt after this ends the whole clip
        mask = mask_of("joint_mask", {j: 0 for _t, fr in clip.frames for j in fr}) or 0xFF
        for i, (t, targets) in enumerate(clip.frames):
            if self.body.halted_since(mark, mask):
                return _held()
            caps_ms = 0 if i == 0 else t - prev             # the first frame: get there as the caps allow
            r = await self.body.move_joints(targets, duration_ms=caps_ms, driver=driver, name=f"play {clip.name}")
            if not r.ok:
                return r
            prev = t
        return MotionResult(True, "done", "DONE")
