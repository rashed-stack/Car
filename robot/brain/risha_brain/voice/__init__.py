"""Voice interfaces for voiced (spec brain.processes, brain.voice_path).

Four small Protocol classes, a text console implementation that works now, and adapters for the
engines the spec names in risha_brain/voice/adapters/ (each untested and importing its engine lazily).

    WakeWord      wait() -> WakeEvent
    SpeechToText  transcribe(audio) -> Transcript
    TurnDetector  end_of_turn(transcript, silence_ms) -> probability 0..1
    TextToSpeech  speak(text, style) -> seconds; cancel()

The console versions treat a typed line as one utterance: the wake word is implied, the transcript
is the line, end of turn is decided after a simulated silence timer, and speech is printed with a
simulated speaking time.
"""
from .base import (WakeEvent, Transcript, WakeWord, SpeechToText, TurnDetector, TextToSpeech,
                   ConsoleWake, ConsoleSTT, ConsoleTurn, ConsoleTTS, SentenceChunker)

__all__ = ["WakeEvent", "Transcript", "WakeWord", "SpeechToText", "TurnDetector", "TextToSpeech",
           "ConsoleWake", "ConsoleSTT", "ConsoleTurn", "ConsoleTTS", "SentenceChunker"]
