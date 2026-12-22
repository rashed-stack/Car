"""Things the design gives to the Pi, not to the safety controller: privacy crest report, eyes,
speaker, camera, microphone direction, person and marker sightings, and named places.

These are simulated implementations: they record what they were asked to do and return generated
data. Real drivers will replace them behind the same small methods. None of this has run on hardware.
"""
from __future__ import annotations

import json
import math
import struct
import time
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from ..paths import load_spec


class ShutterClosed(Exception):
    """The crest covers the camera (and its USB power is off)."""


class MicrophonesOff(Exception):
    """The crest is flat: the microphones are unpowered."""


def _now() -> float:
    try:
        import asyncio
        return asyncio.get_running_loop().time()
    except RuntimeError:
        return time.monotonic()


class Crest:
    """Privacy crest position as the eye boards report it: 'up', 'half' or 'flat'."""
    POSITIONS = ("up", "half", "flat")

    def __init__(self, position: str = "up"):
        self.position = position
        self.table = {row["position"].split(" ")[0].lower(): row for row in load_spec()["privacy_crest"]}
        self._listeners = []

    def set(self, position: str):
        if position not in self.POSITIONS:
            raise ValueError(f"crest position must be one of {self.POSITIONS}")
        changed, self.position = position != self.position, position
        if changed:
            for fn in list(self._listeners):
                fn(position)

    def on_change(self, fn):
        self._listeners.append(fn)

    @property
    def camera_available(self) -> bool:
        return self.position == "up"

    @property
    def microphones_available(self) -> bool:
        return self.position != "flat"


class SimEyes:
    """Records what the two eye displays were asked to show."""

    def __init__(self):
        self.log: list[dict] = []
        self.expression = "idle"
        self.shown: dict | None = None          # the one-eye display (timer, code, qr, icon, progress)
        self.remote_ring = False
        self.glyph: str | None = None
        self.lids = "open"

    def _rec(self, what: str, **kw) -> dict:
        entry = dict(t=_now(), what=what, **kw)
        self.log.append(entry)
        return entry

    def express(self, state: str, intensity: float = 1.0):
        self.expression = state
        self._rec("express", state=state, intensity=intensity)

    def blink(self):
        self._rec("blink")

    def show(self, kind: str, payload: str, duration_s: float, eye: str = "right"):
        self.shown = {"kind": kind, "payload": payload, "eye": eye, "until": _now() + duration_s}
        self._rec("show", kind=kind, payload=payload, eye=eye, duration_s=duration_s)

    def clear_show(self):
        self.shown = None
        self._rec("clear_show")

    def set_remote_ring(self, on: bool):
        self.remote_ring = on
        self._rec("remote_ring", on=on)

    def set_glyph(self, name: str | None):
        self.glyph = name
        self._rec("glyph", name=name)

    def set_lids(self, lids: str):
        self.lids = lids
        self._rec("lids", lids=lids)

    def flash(self, colour: str = "white", duration_ms: int = 150):
        """Both eyes flash (revision C, Q18: each photo of a remote session)."""
        self._rec("flash", colour=colour, eyes="both", duration_ms=int(duration_ms))


class SimSpeaker:
    """Records speech and short sounds. Duration is an estimate (about 150 words a minute)."""
    WORDS_PER_S = {"plain": 2.5, "soft": 2.2, "bright": 2.7}

    def __init__(self, volume_cap: float = 0.8):
        self.volume_cap = volume_cap
        self.spoken: list[dict] = []
        self.sounds: list[dict] = []
        self.busy_until = 0.0

    def estimate_s(self, text: str, style: str = "plain") -> float:
        words = max(1, len(text.split()))
        pauses = sum(text.count(c) for c in ".!?;:") * 0.3 + text.count(",") * 0.15
        return round(max(0.4, words / self.WORDS_PER_S.get(style, 2.5) + pauses), 2)

    def say(self, text: str, style: str = "plain", volume: float = 1.0) -> float:
        duration = self.estimate_s(text, style)
        start = max(_now(), self.busy_until)
        self.busy_until = start + duration
        self.spoken.append({"t": _now(), "text": text, "style": style, "volume": min(volume, self.volume_cap),
                            "duration_s": duration})
        return duration

    def sound(self, name: str):
        self.sounds.append({"t": _now(), "name": name})

    @property
    def speaking(self) -> bool:
        return _now() < self.busy_until


@dataclass
class Image:
    data: bytes
    width: int
    height: int
    media_type: str = "image/png"


def _png(width: int, height: int, frame: int) -> bytes:
    """A generated test card: eight colour bars in eight bands, shifted by the frame number."""
    bars = [(255, 255, 255), (255, 255, 0), (0, 255, 255), (0, 255, 0), (255, 0, 255), (255, 0, 0),
            (0, 0, 255), (32, 32, 32)]
    bar_w = width // 8
    rows = []
    for band in range(8):
        row = bytearray()
        for i in range(8):
            row += bytes(bars[(i + band + frame) % 8]) * bar_w
        row += bytes(bars[0]) * (width - bar_w * 8)
        rows.append(b"\x00" + bytes(row))
    band_h = height // 8
    raw = b"".join(rows[min(7, y // band_h)] for y in range(height))

    def chunk(tag: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 1)) + chunk(b"IEND", b""))


class SimCamera:
    MODES = {"glance": (640, 480), "detail": (1024, 768)}

    def __init__(self, crest: Crest):
        self.crest = crest
        self.frames = 0

    def capture(self, mode: str = "glance") -> Image:
        if not self.crest.camera_available:
            raise ShutterClosed("shutter closed")
        w, h = self.MODES[mode]
        self.frames += 1
        return Image(_png(w, h, self.frames), w, h)


class SimMicrophones:
    """Direction of arrival of the last voice, in degrees, positive to the robot's left."""

    def __init__(self, crest: Crest):
        self.crest = crest
        self.last_voice: dict | None = None

    DEFAULT_DISTANCE_M = 1.0

    def set_voice(self, bearing_deg: float, distance_m: float | None = None):
        """A new bearing. Without a distance the last known one is kept (a voice turn gives only a
        bearing; it used to reset the distance to 1.0 m every turn), or 1.0 m if none is known."""
        if distance_m is None:
            distance_m = self.last_voice["distance_m"] if self.last_voice else self.DEFAULT_DISTANCE_M
        self.last_voice = {"bearing_deg": float(bearing_deg), "distance_m": float(distance_m), "t": _now()}

    def direction(self) -> dict | None:
        if not self.crest.microphones_available:
            raise MicrophonesOff("microphones off")
        return self.last_voice


class SimVision:
    """What visiond would report: a person box (bearing and distance, no identity) and the pad
    marker. Needs the camera, so it sees nothing unless the crest is up."""

    def __init__(self, crest: Crest):
        self.crest = crest
        self._person: dict | None = None
        self._pad_xy: tuple | None = None          # pad position in the odometry frame, mm

    def set_person(self, bearing_deg: float | None, distance_m: float = 1.0):
        self._person = None if bearing_deg is None else {"bearing_deg": float(bearing_deg),
                                                         "distance_m": float(distance_m)}

    def set_pad(self, x_mm: float | None, y_mm: float = 0.0):
        self._pad_xy = None if x_mm is None else (float(x_mm), float(y_mm))

    def person(self) -> dict | None:
        return self._person if self.crest.camera_available else None

    def pad(self) -> tuple | None:
        return self._pad_xy if self.crest.camera_available else None


class Places:
    """Named place markers: name -> pose on the floor. At most `limit` (from the places tool spec)."""

    def __init__(self, path: str | Path | None = None, limit: int = 8):
        self.path = Path(path) if path else None
        self.limit = limit
        self._places: dict[str, dict] = {}
        if self.path and self.path.exists():
            # CHECK-MIND round 4 (same fault class as M301): a file that does not read as a JSON object (cut by
            # a power cut under an older build) leaves no places; it never stops the body from starting
            try:
                doc = json.loads(self.path.read_bytes().decode("utf-8"))
                self._places = doc if isinstance(doc, dict) else {}
            except (OSError, ValueError):
                self._places = {}

    def _save(self):
        if self.path:
            from ..policy import _atomic_write             # round 4: written whole, then renamed
            _atomic_write(self.path, json.dumps(self._places, indent=1), mode=0o644)

    def list(self) -> dict[str, dict]:
        return dict(self._places)

    def get(self, name: str) -> dict | None:
        return self._places.get(name.strip().lower())

    def name_here(self, name: str, x_mm: float, y_mm: float, heading_deg: float) -> str | None:
        """Returns None on success or a plain reason."""
        key = name.strip().lower()
        if not key:
            return "a place needs a name"
        if key not in self._places and len(self._places) >= self.limit:
            return f"I can keep at most {self.limit} places; forget one first"
        self._places[key] = {"x_mm": round(x_mm, 1), "y_mm": round(y_mm, 1), "heading_deg": round(heading_deg, 1)}
        self._save()
        return None

    def forget(self, name: str) -> bool:
        ok = self._places.pop(name.strip().lower(), None) is not None
        if ok:
            self._save()
        return ok


class TaskBoard:
    """Background tasks reported with the `task` tool. A task expires when it has had no update for
    `expiry_s` (30 minutes in the tool spec).

    Round 7, fix round 2 (N12): an entry carries the owner's unlock it was opened in (`unlock`; None when the robot was
    locked). The app sets `stamp`, which gives the unlock of the moment, and takes the entries of an unlock that has
    ended off the board (drop)."""

    def __init__(self, expiry_s: float = 1800.0):
        self.expiry_s = expiry_s
        self.stamp = None
        self.tasks: dict[str, dict] = {}
        self.finished: list[dict] = []

    def update(self, state: str, label: str, progress: float | None = None) -> dict:
        now = _now()
        key = label or "task"
        if state in ("start", "progress"):
            t = self.tasks.get(key)
            if t is None:
                t = self.tasks[key] = {"label": key, "started": now, "progress": 0.0, "unlock": self._unlock()}
            t["updated"] = now
            if progress is not None:
                t["progress"] = progress
            return dict(t, state=state)
        t = self.tasks.pop(key, {"label": key, "started": now, "progress": progress or 0.0, "unlock": self._unlock()})
        t.update(updated=now, state=state)
        self.finished.append(t)
        return t

    def open(self) -> list[dict]:
        now = _now()
        for key in [k for k, t in self.tasks.items() if now - t["updated"] > self.expiry_s]:
            self.finished.append(dict(self.tasks.pop(key), state="expired"))
        return list(self.tasks.values())

    def _unlock(self):
        return self.stamp() if self.stamp is not None else None

    def drop(self, over) -> int:
        """Take off the board, open or finished, every entry for which `over(entry)` is true; how many were open."""
        keys = [k for k, t in self.tasks.items() if over(t)]
        for k in keys:
            del self.tasks[k]
        self.finished = [t for t in self.finished if not over(t)]
        return len(keys)


@dataclass
class Devices:
    crest: Crest = field(default_factory=Crest)
    eyes: SimEyes = field(default_factory=SimEyes)
    speaker: SimSpeaker = field(default_factory=SimSpeaker)
    camera: SimCamera = None
    microphones: SimMicrophones = None
    vision: SimVision = None
    places: Places = field(default_factory=Places)
    tasks: TaskBoard = field(default_factory=TaskBoard)

    def __post_init__(self):
        self.camera = self.camera or SimCamera(self.crest)
        self.microphones = self.microphones or SimMicrophones(self.crest)
        self.vision = self.vision or SimVision(self.crest)

    @classmethod
    def simulated(cls, places_path: str | Path | None = None, crest: str = "up") -> "Devices":
        return cls(crest=Crest(crest), places=Places(places_path))


def bearing_to(x_mm: float, y_mm: float, heading_deg: float, tx: float, ty: float) -> tuple[float, float]:
    """(bearing in degrees relative to the heading, positive left; distance in mm) to a point."""
    b = math.degrees(math.atan2(ty - y_mm, tx - x_mm)) - heading_deg
    return (b + 180.0) % 360.0 - 180.0, math.hypot(tx - x_mm, ty - y_mm)
