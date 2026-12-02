"""Adapters for the speech engines the spec names. UNTESTED: none of the engines is installed in the
build container and no speech model was downloaded. Each module imports its engine only when an
adapter is constructed, so importing this package costs nothing. The engine API calls follow each
project's public documentation as remembered at build time and are marked (unverified) where unsure.

    openwakeword_wake.OpenWakeWord   wake word ("Hey Risha" / "Ya Risha", our own model; spec 7.5)
    moonshine_stt.MoonshineSTT        on-device speech to text (Moonshine v2 streaming, MIT; spec brain.offline)
    smart_turn.SmartTurn              end of turn (Smart Turn v3.2; spec brain.voice_path)
    deepgram_flux.DeepgramFlux        cloud speech to text with end of turn (Deepgram Flux; latency budget row)
    piper_tts.PiperTTS                on-device text to speech (Piper; GPL-3.0 note in research brief 03)
"""
