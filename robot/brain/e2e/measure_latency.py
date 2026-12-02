"""Latency of three typical voice turns through RishaApp with the real model (this container, not a Pi 5).

    cd robot/brain && python3 e2e/measure_latency.py [repeats]      # default 3; writes e2e/latency.json

Times are from the moment the utterance is handed to the application (the end-of-turn decision and
the final transcript are not included: there is no microphone here):
  ack         reflex acknowledgement accepted by the controller (head tilt, eyes, 'mm')
  first token first streamed text token from the model
  first tool  the model starts its first tool call (streamed tool_use block)
  first word  first sentence handed to text to speech
  end         the result message (the turn is over; speech may still be playing)
"""
from __future__ import annotations

import asyncio
import json
import statistics
import sys
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402

TURNS = [("chat", "What's your name, and what are you?"),
         ("look", "Look to your left, please."),
         ("move", "Stand up and roll forward 30 centimetres.")]


async def main(repeats: int):
    s = await make_stack(memory_dir=tempfile.mkdtemp(prefix="risha-lat-"), time_of_day="10:30",
                         tts=ConsoleTTS(out=lambda x: None, simulate_time=False))
    rows = []
    try:
        for i in range(repeats):
            for name, text in TURNS:
                r = await s.app.hear(text)
                rows.append({"turn": name, "rep": i, "ack_ms": r.ack_ms, "first_token_ms": r.first_token_ms,
                             "first_tool_ms": r.first_tool_ms, "first_speech_ms": r.first_speech_ms,
                             "end_ms": r.end_ms, "requests": r.requests, "cost_usd": r.cost_usd,
                             "tools": [t.name for t in r.tools], "error": r.error,
                             "prompt_tokens": sum(r.usage.get(k, 0) for k in ("input_tokens", "cache_read_input_tokens",
                                                                               "cache_creation_input_tokens"))})
                print(json.dumps(rows[-1]), flush=True)
                if name == "move":
                    await s.body.posture("sit")
                await asyncio.sleep(0.5)
    finally:
        await s.close()
    (HERE / "latency.json").write_text(json.dumps(rows, indent=1))
    print("\n| Turn | n | ack | first token | first tool | first word | end | requests | cost USD |")
    print("|---|---|---|---|---|---|---|---|---|")
    for name, _ in TURNS:
        rs = [r for r in rows if r["turn"] == name and not r["error"]]

        def med(k):
            v = [r[k] for r in rs if r[k] is not None]
            return f"{statistics.median(v):.0f}" if v else "–"
        print(f"| {name} | {len(rs)} | {med('ack_ms')} | {med('first_token_ms')} | {med('first_tool_ms')} | "
              f"{med('first_speech_ms')} | {med('end_ms')} | {med('requests')} | "
              f"{statistics.median([r['cost_usd'] or 0 for r in rs]):.4f} |")


if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 3))
