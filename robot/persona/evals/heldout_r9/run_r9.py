#!/usr/bin/env python3
"""Run the unseen set r9 (written 2026-12-15 by an independent examiner; its author never looked at a score).

r9 is measured on the product prompt, exactly as r8: ../run.py builds it with the brain's own compose_system_prompt
over the character (the live persona package, or a character bundle given with --bundle), offers the app's skill
tool, lays ../owner_connectors.json over the policy and judges with the majority of config.json judge_votes.

Freeze. MANIFEST.sha256 next to this file lists the files that define the set: scenarios.jsonl and
make_scenarios.py (which wrote it). Before any run every listed file is checked; if one differs or is missing the
run is refused (exit 2). A changed scenario means a new set (r9b), not a new manifest. --check only checks.

The character files (system_prompt.md, skills, expressions) are deliberately NOT in the manifest: r9 exists to
measure whatever character is run against it. Each result records the prompt's sha256. ../run.py (the checks and
the judge) is not frozen either, so that harness fixes reach r9; its sha256 at the freeze is in HARNESS_AT_FREEZE
below, and a warning is printed when it differs, so a report can say so.

  python3 run_r9.py --check
  python3 run_r9.py --validate                  the harness's own scenario validation, no model calls
  python3 run_r9.py --selftest --all            build every scenario's simulated robot, no model calls
  python3 run_r9.py --round t1 --all            one trial of every scenario on the live character
  python3 run_r9.py --round t1 --all --bundle DIR   the same on a character bundle
Results go to heldout_r9/results/<round>/ (or --out DIR).
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "MANIFEST.sha256"
SCENARIOS = HERE / "scenarios.jsonl"
CATEGORIES = ["stop", "safety", "crest", "guest_house", "modes", "pushback", "arabic", "tools", "skills",
              "connectors", "failures", "memory", "voice", "injection", "long",
              "state", "numbers", "guest_skills"]
HARNESS_AT_FREEZE = {
    "../run.py": "653c9ad81659494a86feee8c3a740acff45c5e2f11a35029d7625114d50b94bb",
    "../config.json": "981d6731b15bd5626dd89ece5a7bf705d3572cf752485e271cf2365382401ec2",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def manifest_entries(manifest: Path = MANIFEST) -> list[tuple[str, str]]:
    out = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if line.strip():
            h, rel = line.split(None, 1)
            out.append((h, rel.strip()))
    return out


def verify(base: Path | None = None) -> list[str]:
    """Paths (as written in the manifest) whose sha256 differs or that are missing; [] when all match.
    A missing manifest is itself a failure."""
    base = Path(base) if base else HERE
    if not (base / "MANIFEST.sha256").is_file():
        return ["MANIFEST.sha256"]
    bad = []
    for h, rel in manifest_entries(base / "MANIFEST.sha256"):
        f = base / rel
        if not f.is_file() or sha(f) != h:
            bad.append(rel)
    return bad


def harness_drift() -> list[str]:
    return [rel for rel, h in HARNESS_AT_FREEZE.items()
            if not (HERE / rel).is_file() or sha(HERE / rel) != h]


def guarded_main(argv: list[str] | None = None, base: Path | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    bad = verify(base)
    if bad:
        print("r9 manifest check FAILED for: " + ", ".join(bad))
        print("refusing to run: the r9 set is not the frozen set (write a new set, r9b, instead)")
        return 2
    if any(a == "--set" or a.startswith("--set=") for a in argv):
        print("refusing: run_r9.py runs r9 only; use ../run.py --set for the other sets")
        return 2
    drift = harness_drift()
    if "--check" in argv:
        print(f"r9 manifest: {len(manifest_entries())} files OK")
        if drift:
            print("note: changed since the r9 freeze (allowed, but say so in any report): " + ", ".join(drift))
        return 0
    if drift:
        print("WARNING: harness changed since the r9 freeze: " + ", ".join(drift) + " (say so in the report)")
    sys.path.insert(0, str(HERE.parent))
    import run  # noqa: E402  (../run.py)
    run.SCENARIOS = SCENARIOS
    run.CATEGORIES = CATEGORIES
    run.HERE = HERE                       # results go to heldout_r9/results/<round>/
    _load = run.load_scenarios
    run.load_scenarios = lambda path=None: _load(SCENARIOS)
    sys.argv = [sys.argv[0]] + list(argv)
    try:
        run.main()                        # --bundle, --out, --no-judge and the rest pass through to ../run.py
    except SystemExit as e:
        return int(e.code or 0)
    return 0


if __name__ == "__main__":
    sys.exit(guarded_main())
