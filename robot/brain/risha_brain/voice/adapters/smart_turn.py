"""End-of-turn detection with Smart Turn v3.2 (an ONNX audio model). UNTESTED; input features and output
shape are (unverified). The spec pairs it with a silence timer: Smart Turn runs once the voice activity
detector reports a short silence, and the turn ends when its probability passes the threshold."""
from __future__ import annotations

from ..base import Transcript


class SmartTurn:
    def __init__(self, onnx_path: str, min_silence_ms: float = 150.0):
        import numpy as np                             # lazy
        import onnxruntime as ort                      # lazy; pip install onnxruntime
        from transformers import WhisperFeatureExtractor   # lazy (unverified: the model takes Whisper features)
        self.np = np
        self.session = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
        self.features = WhisperFeatureExtractor(chunk_length=8)
        self.min_silence_ms = min_silence_ms
        self.last_audio = None

    def feed_audio(self, audio_16k_float32):
        self.last_audio = audio_16k_float32[-16000 * 8:]

    def end_of_turn(self, transcript: Transcript, silence_ms: float) -> float:
        if silence_ms < self.min_silence_ms or self.last_audio is None:
            return 0.0
        f = self.features(self.last_audio, sampling_rate=16000, return_tensors="np")["input_features"]
        out = self.session.run(None, {self.session.get_inputs()[0].name: f.astype(self.np.float32)})
        return float(self.np.ravel(out[0])[0])
