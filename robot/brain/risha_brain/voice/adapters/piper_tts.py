"""On-device text to speech with Piper. UNTESTED; the Python API is (unverified). Licence: the maintained
repository (OHF-Voice/piper1-gpl) is GPL-3.0 (research brief 03), so shipping it in a closed product
needs a licence review. Playback goes through the XVF3800 so its echo reference stays aligned (spec audio)."""
from __future__ import annotations

import asyncio


class PiperTTS:
    def __init__(self, voice_path: str, play=None):
        from piper import PiperVoice                   # lazy; pip install piper-tts (unverified API)
        self.voice = PiperVoice.load(voice_path)
        self.play = play                               # async callable(pcm_bytes, sample_rate) -> None
        self._task = None

    async def speak(self, text: str, style: str = "plain") -> float:
        pcm = await asyncio.to_thread(lambda: b"".join(c.audio_int16_bytes for c in self.voice.synthesize(text)))
        rate = self.voice.config.sample_rate
        seconds = len(pcm) / 2 / rate
        if self.play:
            self._task = asyncio.create_task(self.play(pcm, rate))
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        return seconds

    def cancel(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
