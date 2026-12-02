"""Protocols and the text console implementation."""
from __future__ import annotations

import asyncio
import re
import sys
import time
from dataclasses import dataclass, field
from typing import Callable, Protocol, runtime_checkable


@dataclass
class WakeEvent:
    phrase: str
    bearing_deg: float | None = None
    t: float = field(default_factory=time.monotonic)


@dataclass
class Transcript:
    text: str
    final: bool = True
    confidence: float = 1.0
    latency_ms: float = 0.0


@runtime_checkable
class WakeWord(Protocol):
    async def wait(self) -> WakeEvent: ...


@runtime_checkable
class SpeechToText(Protocol):
    async def transcribe(self, audio) -> Transcript: ...


@runtime_checkable
class TurnDetector(Protocol):
    def end_of_turn(self, transcript: Transcript, silence_ms: float) -> float: ...


@runtime_checkable
class TextToSpeech(Protocol):
    async def speak(self, text: str, style: str = "plain") -> float: ...
    def cancel(self) -> None: ...


class ConsoleWake:
    """Every typed line is an utterance; 'hey risha' or 'ya risha' at the start is dropped."""
    PHRASES = ("hey risha", "ya risha")

    def __init__(self, lines: asyncio.Queue | None = None):
        self.lines = lines or asyncio.Queue()
        self.pending: str | None = None

    async def wait(self) -> WakeEvent:
        line = await self.lines.get()
        low = line.lower().strip()
        phrase = next((p for p in self.PHRASES if low.startswith(p)), "")
        self.pending = line.strip()[len(phrase):].lstrip(" ,") if phrase else line.strip()
        return WakeEvent(phrase or "(typed)")

    async def read_stdin(self):
        """Feed the queue from standard input (one line per utterance)."""
        loop = asyncio.get_running_loop()
        while True:
            line = await loop.run_in_executor(None, sys.stdin.readline)
            if not line:
                await self.lines.put(None)
                return
            if line.strip():
                await self.lines.put(line)


class ConsoleSTT:
    """The transcript is the typed text. `simulated_ms` is the final-transcript delay (spec budget 30 ms)."""

    def __init__(self, simulated_ms: float = 30.0, sleep=asyncio.sleep):
        self.simulated_ms = simulated_ms
        self.sleep = sleep

    async def transcribe(self, audio) -> Transcript:
        if self.simulated_ms:
            await self.sleep(self.simulated_ms / 1000.0)
        return Transcript(str(audio).strip(), True, 1.0, self.simulated_ms)


class ConsoleTurn:
    """Silence timer: end of turn once `silence_ms` reaches the threshold (spec budget 280 ms)."""

    def __init__(self, threshold_ms: float = 280.0):
        self.threshold_ms = threshold_ms

    def end_of_turn(self, transcript: Transcript, silence_ms: float) -> float:
        if not transcript.text:
            return 0.0
        trailing = transcript.text.rstrip()[-1:] in ".?!"
        base = min(1.0, silence_ms / self.threshold_ms)
        return min(1.0, base + (0.2 if trailing else 0.0))


class ConsoleTTS:
    """Prints speech and waits a simulated speaking time (words / words_per_s), cancellable."""

    def __init__(self, words_per_s: float = 2.6, out: Callable[[str], None] | None = None,
                 simulate_time: bool = True, prefix: str = "Risha: "):
        self.words_per_s = words_per_s
        self.out = out or (lambda s: print(s, flush=True))
        self.simulate_time = simulate_time
        self.prefix = prefix
        self._cancel = asyncio.Event()
        self.spoken: list[str] = []

    async def speak(self, text: str, style: str = "plain") -> float:
        self._cancel = asyncio.Event()
        self.spoken.append(text)
        self.out(f"{self.prefix}{text}")
        dur = max(0.3, len(text.split()) / self.words_per_s)
        if self.simulate_time:
            try:
                await asyncio.wait_for(self._cancel.wait(), dur)
            except asyncio.TimeoutError:
                pass
        return dur

    def cancel(self) -> None:
        self._cancel.set()


class SentenceChunker:
    """Splits streamed text into speakable clauses (sentence ends, or a soft limit at a comma)."""
    END = re.compile(r"([.!?])(\s+|$)")

    def __init__(self, max_chars: int = 160):
        self.buf = ""
        self.max_chars = max_chars

    def feed(self, delta: str) -> list[str]:
        self.buf += delta
        out = []
        while True:
            m = self.END.search(self.buf)
            if m and m.group(2):
                out.append(self.buf[:m.end()].strip())
                self.buf = self.buf[m.end():]
                continue
            if len(self.buf) > self.max_chars and "," in self.buf[:self.max_chars]:
                cut = self.buf[:self.max_chars].rfind(",") + 1
                out.append(self.buf[:cut].strip())
                self.buf = self.buf[cut:]
                continue
            break
        return [s for s in out if s]

    def flush(self) -> list[str]:
        rest, self.buf = self.buf.strip(), ""
        return [rest] if rest else []
