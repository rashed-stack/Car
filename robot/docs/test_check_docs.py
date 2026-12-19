"""Planted-error test for check_docs.py (findings F3 and F8, and the review's regressions list).

Each mutation changes one figure in a private copy of docs/ and asserts that check_docs.py then exits non-zero AND
names the mutated file in a FAIL line (so the error is caught for the right reason, not by accident). The unchanged
copy must pass.

The list has three parts:
- REVIEWER: the thirteen wrong figures the reviewer planted (review/body/F-findings.md, F3), copied verbatim from
  the reviewer's mutate.py; the old checker caught 5 of them.
- VERIFIER: the extra safety figures the verifier planted (F-verdicts.md, F3): stall limp, and the edge rule in RISKS.
- RESULTS: figures quoted from the 3D model, the drawings and the simulation (REVIEW_REPORT.md regressions list and
  the regenerated SIM_REPORT.md), including putting back the old figures the documents used to quote (0 collisions,
  all 15 poses free, head pitch -30 to +35, side tip 22.7, reversing 10.1 mm). These are checked against the result
  files in cad/out, drawings and sim/results.
- Revision C: the same mutations moved onto the revision C wording (the revision B texts are gone), plus N1-N13 for
  the revision C rules: edge-to-brake, brain lost to seated, deadline, first-unit budget, width, the superseded
  0.25 m/s, arcs, the retrace allowance, the 38 founder decisions and the revision B design mass. Run it in a tree
  where every package is at revision C (the checker reads their result files).

Run:  python3 -m pytest -q test_check_docs.py     (or: python3 test_check_docs.py)
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROBOT = HERE.parent

# (name, file, old text, new text): old text must occur in the file; only its first occurrence is changed.
REVIEWER = [
    ("R1 design mass (STATUS)", "STATUS.md", "Design mass 2,522 g (cap 2,750 g)", "Design mass 2,550 g (cap 2,750 g)"),
    ("R2 prototype budget (STATUS)", "STATUS.md", "with a budget of USD 1,580 for the first robot", "with a budget of USD 1,480 for the first robot"),
    ("R3 top speed (STATUS)", "STATUS.md", "top speed 0.18 m/s only where", "top speed 0.30 m/s only where"),
    ("R4 materials (BUSINESS)", "BUSINESS.md", "| Materials at 1,000 units | USD 575 (estimate) |", "| Materials at 1,000 units | USD 625 (estimate) |"),
    ("R5 payment fees (BUSINESS)", "BUSINESS.md", "| Payment fees (3%) | 45 | 45 | 45 |", "| Payment fees (3%) | 54 | 54 | 54 |"),
    ("R6 contribution (BUSINESS)", "BUSINESS.md", "| Contribution at USD 464 (middle) |", "| Contribution at USD 484 (middle) |"),
    ("R7 fall energy (BUILD_GUIDE)", "BUILD_GUIDE.md", "A fall from a 0.75 m desk is 18.6 J.", "A fall from a 0.75 m desk is 8.6 J."),
    ("R8 servo cut temperature (BUILD_GUIDE)", "BUILD_GUIDE.md", "cut at 68 C.", "cut at 78 C."),
    ("R9 neck clutch (BUILD_GUIDE)", "BUILD_GUIDE.md", "Neck clutch releases at 1.6 N-m", "Neck clutch releases at 2.6 N-m"),
    ("R10 heartbeat timeout (BUILD_GUIDE)", "BUILD_GUIDE.md", "Brain heartbeat lost for 100 ms", "Brain heartbeat lost for 300 ms"),
    ("R11 forward edge gap (BUILD_GUIDE)", "BUILD_GUIDE.md", "at least 15 mm forward, 10 mm reversing", "at least 5 mm forward, 10 mm reversing"),
    ("R12 pack protection (BUILD_GUIDE)", "BUILD_GUIDE.md", "pack protection at 9.0 V.", "pack protection at 8.0 V."),
    ("R13 knock held force (SAFETY A5)", "SAFETY_AND_COMPLIANCE.md", "| 8 N held, 12 N at impact |", "| 18 N held, 12 N at impact |"),
]

VERIFIER = [
    ("V1 stall limp (SAFETY A2)", "SAFETY_AND_COMPLIANCE.md", "Limp 100 ms after a stall", "Limp 900 ms after a stall"),
    ("V2 forward edge gap (RISKS)", "RISKS.md", "(rule: at least 15 mm)", "(rule: at least 5 mm)"),
    ("V3 forward edge gap (SAFETY A2)", "SAFETY_AND_COMPLIANCE.md", "at least 15 mm forward", "at least 5 mm forward"),
    ("V4 servo cut temperature (SAFETY A2)", "SAFETY_AND_COMPLIANCE.md", "cut at 68 C", "cut at 78 C"),
]

# Revision C: the revision B texts these mutations used to edit are gone (head pitch now free, the safe range and the
# named poses free, reversing only as a retrace, 0.20/0.25 m/s replaced). Each keeps its intent on the revision C text;
# C9, C10 and S12 had nothing left to plant (their stale rules are now dead because the figures became true), so they
# plant other superseded or measured figures instead (old and new listed in docs/VERIFICATION.md).
RESULTS = [
    # 3D model and drawings (cad/out, drawings/check-report.json)
    ("C1 CAD check counts back to the old run", "STATUS.md", "32 pass, 1 warning, 0 fail", "23 pass, 1 warning, 0 fail"),
    ("C2 head pitch range back to the revision B free range", "SAFETY_AND_COMPLIANCE.md",
     "head pitch is free over its whole range, -30 to 35 degrees", "head pitch is free over its whole range, -20 to 22.5 degrees"),
    ("C3 safe range back to blocked", "STATUS.md", "0 of 8,631 positions blocked", "3,770 of 8,631 positions blocked"),
    ("C4 named poses back to 9 of 15", "SAFETY_AND_COMPLIANCE.md", "15 of 15 named poses free", "9 of 15 named poses free"),
    ("C5 head sweep back to 210 of 350", "STATUS.md", "head sweep 350 of 350", "head sweep 210 of 350"),
    ("C6 side tip back to 22.7", "SAFETY_AND_COMPLIANCE.md", "the CAD gives 21.6-21.7 degrees", "the CAD gives 22.6-22.7 degrees"),
    ("C7 printed parts back to 22", "STATUS.md", "21 printed parts", "22 printed parts"),
    ("C8 drawings check counts", "STATUS.md", "drawings check: 156 passed", "drawings check: 141 passed"),
    ("C9 revision B top speed quoted without saying so", "STATUS.md", "the neck rig, which confirms the safe range.",
     "the neck rig, which confirms the safe range (top speed 0.25 m/s)."),
    ("C10 revision B brain-lost budget put back", "SAFETY_AND_COMPLIANCE.md",
     "brain lost to seated in at most 1,400 ms", "brain lost to seated in at most 1,283 ms"),
    # simulation (sim/results)
    ("S1 claim counts", "STATUS.md", "272 claims compared: 214 agree", "272 claims compared: 241 agree"),
    ("S2 safety rows", "STATUS.md", "1 of the 159 safety rows disagree", "0 of the 159 safety rows disagree"),
    ("S3 retrace closest approach", "SAFETY_AND_COMPLIANCE.md", "every heading: closest 17.5 mm", "every heading: closest 27.5 mm"),
    ("S4 unrestricted reverse (refused)", "SAFETY_AND_COMPLIANCE.md", "unrestricted reversing would leave 6.1 mm", "unrestricted reversing would leave 16.1 mm"),
    ("S5 forward at the cliff-only cap", "BUILD_GUIDE.md", "every approach angle, closest 15.53 mm", "every approach angle, closest 16.53 mm"),
    ("S6 depth-sensor single fault", "BUILD_GUIDE.md", "closest 12.16 mm (rule 10)", "closest 13.16 mm (rule 10)"),
    ("S7 knock on a surface 10 mm off", "SAFETY_AND_COMPLIANCE.md", "7.74 N on impact if the surface is up to 10 mm off",
     "17.74 N on impact if the surface is up to 10 mm off"),
    ("S8 brake margin on a 7 degree slope", "SAFETY_AND_COMPLIANCE.md", "the margin is 2.14 facing down a 7 degree slope",
     "the margin is 2.48 facing down a 7 degree slope"),
    ("S14 'nothing fell' without saying a rule is broken", "SAFETY_AND_COMPLIANCE.md", "(a bench-gated feature, off by default): 8.6 mm |",
     "(a bench-gated feature, off by default): 8.6 mm. Nothing fell in the model |"),
    ("S9 slope figures back to 14 / 12 / 10", "SAFETY_AND_COMPLIANCE.md", "slides at 14 / 12 / 9.25 degrees", "slides at 14 / 12 / 10 degrees"),
    ("S10 knock sensitivity back to 8.4 N", "SAFETY_AND_COMPLIANCE.md", "light damping) 8.13 N in the model", "light damping) 8.4 N in the model"),
    ("S11 turning back to 17.2 mm", "BUILD_GUIDE.md", "every approach angle of the tail: closest 15.2 mm", "every approach angle of the tail: closest 17.2 mm"),
    ("S12 shelf back-off (C-22)", "STATUS.md", "the shelf back-off with no room to retrace, 8.6 mm", "the shelf back-off with no room to retrace, 10.6 mm"),
    ("S13 slope rising under the robot", "SAFETY_AND_COMPLIANCE.md", "Slope rising under the robot: closest 16.66 mm", "Slope rising under the robot: closest 6.66 mm"),
    # documents quoting other packages, and this checker's own counts
    ("D1 firmware brain-lost time", "STATUS.md", "Brain lost to seated 1,270 ms in simulation", "Brain lost to seated 1,170 ms in simulation"),
    ("D2 check_docs counts in STATUS (finding F8)", "STATUS.md", "`check_docs.py`: PASS. ", "`check_docs.py`: PASS. 1"),
    ("D3 persona score", "STATUS.md", "145 of 216 scenario-trials passed", "154 of 216 scenario-trials passed"),
    ("D4 integration brain-lost times", "STATUS.md", "994.1 / 973.8 / 1,285.2 ms", "894.1 / 873.8 / 1,185.2 ms"),
    # closing stage 2 (2026-12-17): the package counts STATUS.md quotes, each planted back to the stale figure it had
    ("D5 protocol test count", "STATUS.md", "protocol 2.1 for revision C; 334 tests passed", "protocol 2.1 for revision C; 333 tests passed"),
    ("D6 firmware test count", "STATUS.md", "187 of 187 tests with memory-error detectors", "180 of 180 tests with memory-error detectors"),
    ("D7 brain test count", "STATUS.md", "revision C, 2229 tests passed", "revision C, 1963 tests passed"),
    ("D8 integration differential scenarios", "STATUS.md", "82 of 82 scenarios agree", "71 of 71 scenarios agree"),
    # closing stage 2, last round (2026-12-17): the sim test count and the design check counts, planted back
    ("D9 sim test counts", "STATUS.md", "Simulation tests: 54 (52 pass, 2 expected failures)", "Simulation tests: 53 (51 pass, 2 expected failures)"),
    ("D10 design budgets.py counts", "STATUS.md", "`budgets.py`: PASS, 583 checks passed", "`budgets.py`: PASS, 572 checks passed"),
    # revision C rules (new)
    ("N1 edge-to-brake time", "SAFETY_AND_COMPLIANCE.md", "edge to brake in at most 55 ms", "edge to brake in at most 35 ms"),
    ("N2 brain lost to seated budget", "STATUS.md", "brain lost to seated at most 1,400 ms", "brain lost to seated at most 1,300 ms"),
    ("N3 brain-lost deadline", "SAFETY_AND_COMPLIANCE.md", "against the deadline 1,500 ms", "against the deadline 2,500 ms"),
    ("N4 first-unit budget (BUILD_GUIDE)", "BUILD_GUIDE.md", "Budget about USD 1,580 for the first robot", "Budget about USD 1,680 for the first robot"),
    ("N5 width over the side sensors", "SAFETY_AND_COMPLIANCE.md", "204 mm wide over the side sensor pods", "194 mm wide over the side sensor pods"),
    ("N6 revision B cliff-only speed put back", "STATUS.md", "(0.15 m/s otherwise)", "(0.25 m/s otherwise)"),
    ("N7 arc yaw cap", "SAFETY_AND_COMPLIANCE.md", "Arcs at 30 deg/s, with the faster wheel", "Arcs at 45 deg/s, with the faster wheel"),
    ("N8 retrace allowance", "BUILD_GUIDE.md", "only by retracing the path just driven (at most 200 mm",
     "only by retracing the path just driven (at most 300 mm"),
    ("N9 decision decide-by week", "FOUNDER_DECISIONS.md", "| 26 | How far up may the head look? (M-3) | 29 degrees | week 2 |",
     "| 26 | How far up may the head look? (M-3) | 29 degrees | week 5 |"),
    ("N10 decision safe answer", "FOUNDER_DECISIONS.md", "| 26 | How far up may the head look? (M-3) | 29 degrees |",
     "| 26 | How far up may the head look? (M-3) | 35 degrees |"),
    ("N11 a decision dropped from the table", "FOUNDER_DECISIONS.md", "| 26 | How far up may the head look? (M-3) | 29 degrees | week 2 |\n", ""),
    ("N12 a decision section heading lost", "FOUNDER_DECISIONS.md", "### 26. How far up may the head look? (M-3)", "### How far up may the head look? (M-3)"),
    ("N13 revision B design mass put back", "COMPETITIVE.md", "2,522 g", "2,505 g"),
]

MUTATIONS = REVIEWER + VERIFIER + RESULTS


def _copy():
    """A private tree: docs copied, every sibling folder the checker reads linked."""
    tmp = Path(tempfile.mkdtemp(prefix="check_docs_"))
    root = tmp / "robot"
    root.mkdir()
    for p in ROBOT.iterdir():
        if p.name == "docs":
            continue
        (root / p.name).symlink_to(p.resolve())
    shutil.copytree(HERE, root / "docs", ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    return tmp, root / "docs"


def _run(docs):
    return subprocess.run([sys.executable, "check_docs.py"], cwd=docs, capture_output=True, text=True)


def test_enough_planted_errors():
    assert len(MUTATIONS) >= 15 and len(REVIEWER) == 13


def test_clean_copy_passes():
    tmp, docs = _copy()
    try:
        r = _run(docs)
        assert r.returncode == 0, r.stdout[-3000:]
        assert "RESULT: PASS" in r.stdout
    finally:
        shutil.rmtree(tmp)


def test_firmware_count_needs_the_memory_error_detectors():
    """The firmware count is read only from a full-suite row whose newest round run with ASan + UBSan has the newest
    count: the same row with that phrase taken out of its newest such round must fail on STATUS.md's "tests with
    memory-error detectors" (closing stage 2)."""
    tmp, docs = _copy()
    try:
        fw = docs.parent / "firmware"
        src = fw.resolve()
        fw.unlink()
        fw.mkdir()
        for p in src.iterdir():
            if p.name != "VERIFICATION.md":
                (fw / p.name).symlink_to(p)
        text = (src / "VERIFICATION.md").read_text()
        row = re.search(r"\n\| Full suite \(`ctest`\) \|[^\n]*", text)
        assert row and "Release with ASan + UBSan" in row.group(0), "firmware/VERIFICATION.md full-suite row changed: update this test"
        (fw / "VERIFICATION.md").write_text(text.replace(row.group(0), row.group(0).replace("Release with ASan + UBSan", "Release", 1), 1))
        r = _run(docs)
        assert r.returncode != 0, "check_docs.py read a firmware count that does not say it ran with the memory-error detectors"
        assert [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL") and "STATUS.md" in ln and "firmware test count" in ln], r.stdout[-1500:]
    finally:
        shutil.rmtree(tmp)


def test_firmware_count_must_be_the_newest_round_with_the_detectors():
    """A newer full-suite round that does not say it ran with ASan + UBSan (188 of 188, "Release") put in front of the
    row: STATUS.md's "187 of 187 tests with memory-error detectors" must fail, because 187 is no longer the newest count
    (closing stage 2, last round: the newest round no longer names its build, so the reader also requires that the
    newest count is the count of the newest round run with the detectors)."""
    tmp, docs = _copy()
    try:
        fw = docs.parent / "firmware"
        src = fw.resolve()
        fw.unlink()
        fw.mkdir()
        for p in src.iterdir():
            if p.name != "VERIFICATION.md":
                (fw / p.name).symlink_to(p)
        text = (src / "VERIFICATION.md").read_text()
        head = "\n| Full suite (`ctest`) | "
        assert text.count(head) == 1, "firmware/VERIFICATION.md full-suite row changed: update this test"
        (fw / "VERIFICATION.md").write_text(text.replace(head, head + "188 of 188 pass (planted round, 2026-12-18: Release; one test added). Earlier: ", 1))
        r = _run(docs)
        assert r.returncode != 0, "check_docs.py took a count without the memory-error detectors as the newest firmware count"
        assert [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL") and "STATUS.md" in ln and "firmware test count" in ln], r.stdout[-1500:]
    finally:
        shutil.rmtree(tmp)


@pytest.mark.parametrize("name,fname,old,new", MUTATIONS, ids=[m[0] for m in MUTATIONS])
def test_planted_error_fails(name, fname, old, new):
    tmp, docs = _copy()
    try:
        f = docs / fname
        text = f.read_text()
        assert old in text, f"{fname} no longer contains {old!r}: update the mutation"
        f.write_text(text.replace(old, new, 1))
        r = _run(docs)
        assert r.returncode != 0, f"check_docs.py missed the planted error '{name}' ({old!r} -> {new!r})"
        fails = [ln for ln in r.stdout.splitlines() if ln.startswith("FAIL") and fname in ln]
        assert fails, f"check_docs.py failed, but not on {fname}: {r.stdout[-1500:]}"
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(pytest.main(["-q", __file__]))
