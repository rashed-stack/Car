"""On-device speech to text with Moonshine (MIT). UNTESTED; the package name and call are (unverified).
Research brief 03: Moonshine Small needs about 527 ms on a Pi 5 (described there as pessimistic)."""
from __future__ import annotations

import asyncio
import time

from ..base import Transcript


class MoonshineSTT:
    def __init__(self, model: str = "moonshine/base"):
        import moonshine_onnx                          # lazy; pip install useful-moonshine-onnx (unverified)
        self._m = moonshine_onnx
        self.model = model

    async def transcribe(self, audio) -> Transcript:
        """audio: 16 kHz mono float32 numpy array of one utterance."""
        t = time.monotonic()
        text = await asyncio.to_thread(lambda: " ".join(self._m.transcribe(audio, self.model)))
        return Transcript(text.strip(), True, 1.0, (time.monotonic() - t) * 1000)
