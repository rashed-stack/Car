"""Export a recorded timeline as one self-contained replay page (no model, no server).

    python3 -m risha_brain.demo.export demo/recordings/hello.json media/replay.html

State frames are thinned to `--hz` (default 10) and numbers rounded, to stay under 1 MB.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

STATIC = Path(__file__).resolve().parent / "static" / "index.html"


def export(recording: Path, out: Path, hz: float = 10.0, limit_bytes: int = 1_000_000) -> int:
    rec = json.loads(Path(recording).read_text())
    items, last = [], -1.0
    for it in rec["timeline"]:
        if it.get("k") == "s":
            if it["t"] - last < 1.0 / hz - 1e-6:
                continue
            last = it["t"]
        items.append(it)
    data = json.dumps({"meta": rec.get("meta", {}), "timeline": items}, separators=(",", ":"))
    data = data.replace("</", "<\\/")
    html = STATIC.read_text(encoding="utf-8")
    html = html.replace("<title>Risha Live Viewer</title>", "<title>Risha Replay</title>")
    html = html.replace("<script>\n\"use strict\";", f"<script>window.RISHA_TIMELINE = {data};</script>\n<script>\n\"use strict\";", 1)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    size = out.stat().st_size
    if size > limit_bytes:
        raise SystemExit(f"{out} is {size} bytes, over {limit_bytes}; export with a lower --hz")
    return size


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("recording")
    p.add_argument("out")
    p.add_argument("--hz", type=float, default=10.0)
    a = p.parse_args(argv)
    print(f"{a.out}: {export(Path(a.recording), Path(a.out), a.hz)} bytes")


if __name__ == "__main__":
    main()
