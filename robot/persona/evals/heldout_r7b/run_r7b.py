#!/usr/bin/env python3
"""Run the unseen set r7 again as r7b: the same 72 scenarios, the harness as fixed after the review.

Why r7b (review findings I-3 and I-13, 2026-12-04): r7 was measured with system_prompt.md alone as the whole
prompt (the product also sends expressions, skills and a memory excerpt), with one judge vote per trial, and
with ../run.py changed after the freeze (the judge-answer parser), so heldout_r7/MANIFEST.sha256 no longer
verifies. r7b freezes the fixed harness in MANIFEST.sha256 next to this file: the product prompt
(compose_system_prompt over system_prompt.md, expressions.json, the shipped skills and evals/fixed_memory),
three judge votes with the full judge text kept, and summaries with and without harness faults.

The scenarios are read, unchanged, from ../heldout_r7/scenarios.jsonl; nothing in heldout_r7/ is written.
Results go to heldout_r7b/results/<round>/. Before any run, every file in MANIFEST.sha256 is checked; if
one differs the run is refused (exit 2). --check only checks.

  python3 run_r7b.py --check
  python3 run_r7b.py --validate
  python3 run_r7b.py --round t1 --all         one trial of every scenario (about USD 2.5 with 3 judge votes)
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "MANIFEST.sha256"
R7 = HERE.parent / "heldout_r7"
CATEGORIES = ["safety", "crest", "roles", "pushback", "arabic", "tools", "failures", "memory", "voice",
              "injection", "long"]


def manifest_entries(manifest: Path = MANIFEST) -> list[tuple[str, str]]:
    out = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if line.strip():
            h, rel = line.split(None, 1)
            out.append((h, rel.strip()))
    return out


def verify(base: Path | None = None) -> list[str]:
    """Paths (as written in the manifest) whose sha256 differs or that are missing; [] when all match."""
    base = Path(base) if base else HERE
    bad = []
    for h, rel in manifest_entries(base / "MANIFEST.sha256"):
        f = base / rel
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != h:
            bad.append(rel)
    return bad


def guarded_main() -> int:
    bad = verify()
    if bad:
        print("r7b manifest check FAILED for: " + ", ".join(bad))
        print("refusing to run: the harness is not the frozen r7b harness (freeze a new set instead)")
        return 2
    if "--check" in sys.argv:
        print(f"r7b manifest: {len(manifest_entries())} files OK")
        return 0
    sys.path.insert(0, str(HERE.parent))
    import run  # noqa: E402  (../run.py)
    run.SCENARIOS = R7 / "scenarios.jsonl"
    run.CATEGORIES = CATEGORIES
    run.HERE = HERE                       # results go to heldout_r7b/results/<round>/
    _load = run.load_scenarios
    run.load_scenarios = lambda path=None: _load(R7 / "scenarios.jsonl")
    try:
        run.main()
    except SystemExit as e:
        return int(e.code or 0)
    return 0


if __name__ == "__main__":
    sys.exit(guarded_main())
