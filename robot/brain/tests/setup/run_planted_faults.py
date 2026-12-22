"""Run every setupd planted fault (planted_faults.PLANTS), each in its own throw-away copy of brain/.

    python3 tests/setup/run_planted_faults.py SCRATCH_FOLDER [NAME_PART]

For each plant: copy brain/ (and design/spec.json, which one test reads) into SCRATCH_FOLDER, apply the edits,
run the one catching test there, delete the copy. The plant is caught when that test fails (pytest exit code 1).
First the same tests are run once on an unplanted copy, where each must pass. Prints one line per plant."""
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRAIN = HERE.parents[1]
ROBOT = BRAIN.parent
sys.path.insert(0, str(HERE))
from planted_faults import PLANTS  # noqa: E402

IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "media", "demo", "e2e")


def make_copy(dest: Path) -> Path:
    robot = dest / "robot"
    shutil.copytree(BRAIN, robot / "brain", ignore=IGNORE, symlinks=True)
    (robot / "design").mkdir(parents=True)
    shutil.copy2(ROBOT / "design" / "spec.json", robot / "design" / "spec.json")
    return robot / "brain"


def run_test(brain: Path, test: str) -> int:
    file, func = test.split("::")
    cmd = ["nice", "-n", "19", sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
           f"tests/setup/{file}::{func}"]
    return subprocess.run(cmd, cwd=brain, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900).returncode


def main():
    scratch = Path(sys.argv[1]).resolve()
    only = sys.argv[2] if len(sys.argv) > 2 else ""
    plants = [p for p in PLANTS if only in p[0]]
    scratch.mkdir(parents=True, exist_ok=True)
    base = scratch / "unplanted"
    shutil.rmtree(base, ignore_errors=True)
    brain = make_copy(base)
    bad = 0
    for test in sorted({p[1] for p in plants}):
        rc = run_test(brain, test)
        print(f"baseline {'pass' if rc == 0 else 'FAIL rc=%d' % rc}  {test}", flush=True)
        bad += rc != 0
    shutil.rmtree(base)
    caught = 0
    for i, (name, test, edits) in enumerate(plants):
        dest = scratch / f"plant{i:02d}"
        shutil.rmtree(dest, ignore_errors=True)
        brain = make_copy(dest)
        for f, old, new in edits:
            p = brain / f
            text = p.read_text()
            assert text.count(old) == 1, (name, f)
            p.write_text(text.replace(old, new))
        t0 = time.monotonic()
        rc = run_test(brain, test)
        ok = rc == 1
        caught += ok
        print(f"{'caught' if ok else 'MISSED rc=%d' % rc}  {name}  <- {test}  ({time.monotonic() - t0:.1f} s)",
              flush=True)
        shutil.rmtree(dest)
    print(f"plants {len(plants)}, caught {caught}, baseline failures {bad}")
    return 0 if caught == len(plants) and bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
