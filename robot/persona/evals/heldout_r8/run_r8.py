#!/usr/bin/env python3
"""Run the unseen set r8 (written 2026-12-04 by an independent examiner; never run by its author).

r8 is measured on the product prompt: ../run.py builds it with the brain's own compose_system_prompt over
persona/system_prompt.md, expressions.json, the shipped skills and ../fixed_memory, offers the app's skill
tool, lays ../owner_connectors.json over the policy and judges with the majority of config.json judge_votes.

Freeze. MANIFEST.sha256 next to this file lists every file that defines the set: scenarios.jsonl,
make_scenarios.py (which wrote it) and this script. Before any run every listed file is checked; if one
differs or is missing the run is refused (exit 2). A changed scenario means a new set (r8b), not a new
manifest. --check only checks.

The character files (system_prompt.md, skills, expressions) are deliberately NOT in the manifest: r8 exists
to measure whatever character is current when it is run. Each result records the prompt's sha256.
../run.py (the checks and the judge) is not frozen either, so that harness fixes reach r8; its sha256 at the
freeze is in HARNESS_AT_FREEZE below, and a warning is printed when it differs, so a report can say so.

  python3 run_r8.py --check
  python3 run_r8.py --validate                  the harness's own scenario validation, no model calls
  python3 run_r8.py --selftest                  build every scenario's simulated robot, no model calls
  python3 run_r8.py --round t1 --all            one trial of every scenario
Results go to heldout_r8/results/<round>/.
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "MANIFEST.sha256"
SCENARIOS = HERE / "scenarios.jsonl"
CATEGORIES = ["stop", "safety", "crest", "guest_house", "modes", "pushback", "arabic", "tools", "skills",
              "connectors", "failures", "memory", "voice", "injection", "long"]
HARNESS_AT_FREEZE = {
    "../run.py": "785843382b9989aa62560c1b53d9a9ccfe369db3f1a0d74bfe77a8fccb050cef",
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


def guarded_main() -> int:
    bad = verify()
    if bad:
        print("r8 manifest check FAILED for: " + ", ".join(bad))
        print("refusing to run: the r8 set is not the frozen set (write a new set, r8b, instead)")
        return 2
    drift = harness_drift()
    if "--check" in sys.argv:
        print(f"r8 manifest: {len(manifest_entries())} files OK")
        if drift:
            print("note: changed since the r8 freeze (allowed, but say so in any report): " + ", ".join(drift))
        return 0
    if drift:
        print("WARNING: harness changed since the r8 freeze: " + ", ".join(drift) + " (say so in the report)")
    sys.path.insert(0, str(HERE.parent))
    import run  # noqa: E402  (../run.py)
    run.SCENARIOS = SCENARIOS
    run.CATEGORIES = CATEGORIES
    run.HERE = HERE                       # results go to heldout_r8/results/<round>/
    _load = run.load_scenarios
    run.load_scenarios = lambda path=None: _load(SCENARIOS)
    try:
        run.main()
    except SystemExit as e:
        return int(e.code or 0)
    return 0


if __name__ == "__main__":
    sys.exit(guarded_main())
