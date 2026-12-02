"""Wake word with openWakeWord (Apache-2.0). UNTESTED. The spec trains its own model ('Hey Risha',
'Ya Risha') on synthetic speech plus this robot's servo noise; pretrained models are not used."""
from __future__ import annotations

import asyncio

from ..base import WakeEvent


class OpenWakeWord:
    """audio_frames: an async iterator of 16 kHz mono int16 numpy frames of 1280 samples (80 ms)."""

    def __init__(self, model_paths: list[str], audio_frames, threshold: float = 0.5, doa=None):
        from openwakeword.model import Model          # lazy; pip install openwakeword (unverified API)
        self.model = Model(wakeword_models=model_paths)
        self.frames = audio_frames
        self.threshold = threshold
        self.doa = doa                                 # callable -> bearing in degrees (XVF3800), optional

    async def wait(self) -> WakeEvent:
        async for frame in self.frames:
            scores = await asyncio.to_thread(self.model.predict, frame)
            name, score = max(scores.items(), key=lambda kv: kv[1])
            if score >= self.threshold:
                self.model.reset()
                return WakeEvent(name, self.doa() if self.doa else None)
        raise EOFError("audio ended")
