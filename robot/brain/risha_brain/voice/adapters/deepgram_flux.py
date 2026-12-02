"""Cloud speech to text with end of turn: Deepgram Flux over a WebSocket. UNTESTED; endpoint, query
parameters and event names are (unverified). The key is read from a file readable only by the risha
user (never from the repository); audio leaves the robot only with this adapter selected."""
from __future__ import annotations

import json
import time
from pathlib import Path

from ..base import Transcript


class DeepgramFlux:
    URL = "wss://api.deepgram.com/v2/listen?model=flux-general-en&encoding=linear16&sample_rate=16000"

    def __init__(self, key_file: str = "/etc/risha/deepgram.key"):
        import websockets                              # lazy; pip install websockets
        self.ws_lib = websockets
        self.key = Path(key_file).read_text().strip()

    async def transcribe(self, audio_chunks) -> Transcript:
        """audio_chunks: async iterator of 16 kHz int16 little-endian byte chunks of one utterance."""
        t = time.monotonic()
        async with self.ws_lib.connect(self.URL, additional_headers={"Authorization": f"Token {self.key}"}) as ws:
            async for chunk in audio_chunks:
                await ws.send(chunk)
            await ws.send(json.dumps({"type": "CloseStream"}))
            text = ""
            async for msg in ws:
                ev = json.loads(msg)
                if ev.get("event") == "EndOfTurn" or ev.get("type") == "TurnInfo" and ev.get("event") == "EndOfTurn":
                    text = ev.get("transcript", text)
                    break
        return Transcript(text, True, 1.0, (time.monotonic() - t) * 1000)
