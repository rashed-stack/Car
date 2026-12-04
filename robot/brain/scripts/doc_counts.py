"""Write the test-suite figures into README.md and VERIFICATION.md from a real pytest run (review B22).

The figures sit between markers, so nothing else in the documents is touched:
    <!-- suite-count -->512 passed in 56 s (2026-12-04)<!-- /suite-count -->

    python3 scripts/doc_counts.py                    # run the suite, keep its log, write the figures
    python3 scripts/doc_counts.py --log run.txt      # use the summary line of a saved pytest log
    python3 scripts/doc_counts.py --log run.txt --check   # exit 1 if a document disagrees with the log

--check also fails when a document has no marker at all, so a figure cannot drift by losing its marker.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ("README.md", "VERIFICATION.md")
MARK = re.compile(r"<!-- suite-count -->(.*?)<!-- /suite-count -->")
SUMMARY = re.compile(r"^=*\s*(?P<body>(?:\d+ (?:passed|failed|skipped|errors?|xfailed|xpassed)(?:, )?)+) in "
                     r"(?P<secs>[0-9.]+)s", re.M)


def figure_from_log(text: str, date: str | None = None) -> str:
    m = None
    for m in SUMMARY.finditer(text):
        pass
    if m is None:
        raise SystemExit("no pytest summary line in the log")
    date = date or _dt.date.today().isoformat()
    return f"{m.group('body').strip()} in {round(float(m.group('secs')))} s ({date})"


def check(root: Path, figure: str) -> list[str]:
    bad = []
    for name in DOCS:
        text = (root / name).read_text(encoding="utf-8")
        found = MARK.findall(text)
        if not found:
            bad.append(f"{name}: no suite-count marker")
        bad += [f"{name}: says '{f}', the run says '{figure}'" for f in found if _counts(f) != _counts(figure)]
    return bad


def _counts(fig: str) -> str:
    return fig.split(" in ")[0].strip()          # the counts must match; the time varies run to run


def write(root: Path, figure: str):
    for name in DOCS:
        p = root / name
        text = p.read_text(encoding="utf-8")
        p.write_text(MARK.sub(f"<!-- suite-count -->{figure}<!-- /suite-count -->", text), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--log", help="a saved pytest log; without it the suite is run now")
    ap.add_argument("--check", action="store_true", help="only compare, exit 1 on any difference")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--date")
    a = ap.parse_args(argv)
    root = Path(a.root)
    if a.log:
        text = Path(a.log).read_text(encoding="utf-8")
    else:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], cwd=root,
                           capture_output=True, text=True)
        text = r.stdout
        (root / "tests" / "last_run.txt").write_text(text[-4000:], encoding="utf-8")
    fig = figure_from_log(text, a.date)
    if a.check:
        bad = check(root, fig)
        for b in bad:
            print("STALE:", b)
        return 1 if bad else 0
    write(root, fig)
    print("wrote", fig)
    return 0


if __name__ == "__main__":
    sys.exit(main())
