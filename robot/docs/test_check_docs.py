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

Run:  python3 -m pytest -q test_check_docs.py     (or: python3 test_check_docs.py)
"""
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
    ("R1 design mass (STATUS)", "STATUS.md", "Design mass 2,505 g (cap 2,750 g)", "Design mass 2,550 g (cap 2,750 g)"),
    ("R2 prototype budget (STATUS)", "STATUS.md", "about USD 1,565 with 15% contingency", "about USD 1,465 with 15% contingency"),
    ("R3 top speed (STATUS)", "STATUS.md", "(0.25 m/s at most,", "(0.30 m/s at most,"),
    ("R4 materials (BUSINESS)", "BUSINESS.md", "| Materials at 1,000 units | USD 575 (estimate) |", "| Materials at 1,000 units | USD 625 (estimate) |"),
    ("R5 payment fees (BUSINESS)", "BUSINESS.md", "| Payment fees (3%) | 45 | 45 | 45 |", "| Payment fees (3%) | 54 | 54 | 54 |"),
    ("R6 contribution (BUSINESS)", "BUSINESS.md", "| Contribution at USD 464 (middle) |", "| Contribution at USD 484 (middle) |"),
    ("R7 fall energy (BUILD_GUIDE)", "BUILD_GUIDE.md", "A fall from a 0.75 m desk is 18.4 J.", "A fall from a 0.75 m desk is 8.4 J."),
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

RESULTS = [
    # 3D model and drawings (cad/out, drawings/check-report.json)
    ("C1 CAD check counts back to the old run", "STATUS.md", "24 pass, 9 warnings, 0 fail", "23 pass, 1 warnings, 0 fail"),
    ("C2 head pitch range back to -30 to +35", "SAFETY_AND_COMPLIANCE.md", "head pitch is free only from -20 to +22.5 degrees", "head pitch is free only from -30 to +35 degrees"),
    ("C3 safe range back to 0 blocked", "STATUS.md", "3,770 of 9,135 positions blocked", "0 of 9,135 positions blocked"),
    ("C4 named poses back to 15 of 15", "SAFETY_AND_COMPLIANCE.md", "only 9 of 15 named poses are free", "only 15 of 15 named poses are free"),
    ("C5 head sweep back to 350 of 350", "STATUS.md", "head sweep 210 of 350", "head sweep 350 of 350"),
    ("C6 side tip back to 22.7", "SAFETY_AND_COMPLIANCE.md", "the CAD gives 21.4-21.5 degrees", "the CAD gives 22.6-22.7 degrees"),
    ("C7 printed parts back to 22", "STATUS.md", "21 printed parts", "22 printed parts"),
    ("C8 drawings check counts", "STATUS.md", "drawings check: 154 passed", "drawings check: 141 passed"),
    ("C9 old '0 collisions' sentence put back", "STATUS.md", "the neck rig, which confirms the safe range.",
     "the neck rig, which confirms the safe range (the CAD found 0 collisions)."),
    ("C10 old head pitch range quoted without a reason", "BUILD_GUIDE.md", "head pitch -30 to +35 (the spec's range, which P2 narrows),",
     "head pitch -30 to +35,"),
    # simulation (sim/results)
    ("S1 claim counts back to the old run", "STATUS.md", "121 claims compared: 67 agree", "89 claims compared: 60 agree"),
    ("S2 safety rows", "STATUS.md", "21 of the 43 safety rows disagree", "0 of the 43 safety rows disagree"),
    ("S3 tall reversing square-on", "SAFETY_AND_COMPLIANCE.md", "Reversing square-on in the tall pose: closest 5.3 mm", "Reversing square-on in the tall pose: closest 10.3 mm"),
    ("S4 glancing reverse", "SAFETY_AND_COMPLIANCE.md", "closest -0.3 mm standing and -3.3 mm tall", "closest 10.3 mm standing and 13.3 mm tall"),
    ("S5 sign of the glancing reverse dropped", "BUILD_GUIDE.md", "closest -0.3 mm standing and -3.3 mm tall", "closest 0.3 mm standing and 3.3 mm tall"),
    ("S6 forward almost parallel", "BUILD_GUIDE.md", "forward almost parallel to the edge 12.5 mm", "forward almost parallel to the edge 15.5 mm"),
    ("S7 knock on a higher surface", "STATUS.md", "26.3 N on impact if the surface is 10 mm higher", "6.3 N on impact if the surface is 10 mm higher"),
    ("S8 brake margin on a 7 degree slope", "SAFETY_AND_COMPLIANCE.md", "it falls to 1.88 facing down a 7 degree slope", "it falls to 2.38 facing down a 7 degree slope"),
    ("S14 'nothing fell' without saying the rules are broken", "SAFETY_AND_COMPLIANCE.md", "(P11, P12, P18), although nothing fell in the model |",
     "(P11, P12, P18). Nothing fell in the model |"),
    ("S9 slope figures back to 14 / 12 / 10", "SAFETY_AND_COMPLIANCE.md", "slides at 13.0 / 11.25 / 9.0 degrees", "slides at 14.0 / 12.0 / 10.0 degrees"),
    ("S10 knock sensitivity back to 8.4 N", "SAFETY_AND_COMPLIANCE.md", "light damping) 8.2 N in the model", "light damping) 8.4 N in the model"),
    ("S11 turning back to 17.2 mm", "BUILD_GUIDE.md", "closest 15.9 mm standing and 13.1 mm tall", "closest 17.2 mm standing and 13.1 mm tall"),
    ("S12 old reversing 10.1 mm put back on a line that does not say why", "STATUS.md", "the edge programme (400 approaches,",
     "the edge programme (the model leaves 10.1 mm reversing; 400 approaches,"),
    ("S13 slope plus edge", "SAFETY_AND_COMPLIANCE.md", "A depth-sensor fault on a 7 degree down-slope leaves 4.7 mm", "A depth-sensor fault on a 7 degree down-slope leaves 14.7 mm"),
    # documents quoting other packages, and this checker's own counts
    ("D1 firmware brain-lost time", "STATUS.md", "brain lost to seated 1,395 ms", "brain lost to seated 1,295 ms"),
    ("D2 check_docs counts in STATUS (finding F8)", "STATUS.md", "`check_docs.py`: PASS. ", "`check_docs.py`: PASS. 1"),
    ("D3 persona score", "STATUS.md", "145 of 216 scenario-trials passed", "154 of 216 scenario-trials passed"),
    ("D4 integration brain-lost times", "STATUS.md", "1,403.8 / 1,408.7 / 1,412.1 ms", "1,303.8 / 1,308.7 / 1,312.1 ms"),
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
