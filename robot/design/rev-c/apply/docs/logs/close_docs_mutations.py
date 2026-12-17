"""Mutation check for the closing-stage-2 fixes of the docs bundle: each fix removed once, in a scratch copy of
docs/ beside symlinks to the landed tree; names the tests that fail. Usage: python3 mutations.py <landed robot dir> <work dir>"""
import shutil, subprocess, sys
from pathlib import Path
land, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
OLD_FW = r'r"Full suite, Release with ASan \+ UBSan[^|\n]*\| (\d+) of (\d+) pass"'
NEW_FW = r'r"\n\| Full suite \(`ctest`\) \| (\d+) of (\d+) pass \([^()|\n]*?Release with ASan \+ UBSan"'
LOOSE_FW = r'r"\n\| Full suite \(`ctest`\) \| (\d+) of (\d+) pass"'
M = [
 ("M1 firmware reader put back to the old row label", "check_docs.py", [(NEW_FW, OLD_FW)]),
 ("M2 firmware reader loosened (ASan + UBSan no longer required)", "check_docs.py", [(NEW_FW, LOOSE_FW)]),
 ("M3 integration readers put back to the revision B REPORT.md", "check_docs.py", [
   (r'_src("integration/VERIFICATION.md", r"\n\| differential test \| (\d+) of (\d+) agree \|")',
    r'_src("integration/REPORT.md", r"(\d+) scenarios on both controllers\. \*\*(\d+) agree")[::-1]'),
   (r'_src("integration/VERIFICATION.md", r"\n\| brain lost \(max standing / arcs and spins / tall\) \| passed: ([\d.]+) / ([\d.]+) / ([\d.]+) ms")',
    r'_src("integration/REPORT.md", r"took ([\d.]+) / ([\d.]+) / ([\d.]+) ms")')]),
 ("M4 STATUS.md protocol line back to 333", "STATUS.md", [("revision C; 334 tests passed", "revision C; 333 tests passed")]),
 ("M5 STATUS.md firmware line back to 180 of 180", "STATUS.md", [("187 of 187 tests with memory", "180 of 180 tests with memory")]),
 ("M6 STATUS.md brain line back to 1320", "STATUS.md", [("revision C, 1359 tests passed", "revision C, 1320 tests passed")]),
 ("M7 STATUS.md checker counts back to 1,024 and 58", "STATUS.md", [("PASS. 1,026 figures", "PASS. 1,024 figures")]),
]
for name, fname, reps in M:
    root = work / "robot"
    if work.exists():
        shutil.rmtree(work)
    root.mkdir(parents=True)
    for p in land.iterdir():
        if p.name != "docs":
            (root / p.name).symlink_to(p)
    shutil.copytree(land / "docs", root / "docs", ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    f = root / "docs" / fname
    t = f.read_text()
    for a, b in reps:
        assert t.count(a) == 1, (name, a)
        t = t.replace(a, b)
    f.write_text(t)
    cd = subprocess.run([sys.executable, "check_docs.py"], cwd=root / "docs", capture_output=True, text=True)
    res = [l for l in cd.stdout.splitlines() if l.startswith("RESULT")]
    py = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_check_docs.py",
                         "-k", "clean_copy or firmware_count or D4 or D5 or D6 or D7 or D8"], cwd=root / "docs", capture_output=True, text=True)
    failed = [l.split("::")[-1].split(" - ")[0] for l in py.stdout.splitlines() if l.startswith("FAILED")]
    print(f"{name}: check_docs rc {cd.returncode} {res}; pytest: {py.stdout.strip().splitlines()[-1]}; failing: {failed}")
    sys.stdout.flush()
shutil.rmtree(work)
