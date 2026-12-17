"""Mutation check for the last closing round's fixes of the docs bundle: each fix removed once, in a scratch copy of
docs/ beside symlinks to the landed tree; names the tests that fail. Usage: python3 close5_docs_mutations.py <landed robot dir> <work dir>"""
import shutil, subprocess, sys
from pathlib import Path
land, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
NEW_FW_RULE = 'lambda: _fw_suite(),'
OLD_FW_RULE = 'lambda: _src("firmware/VERIFICATION.md", r"\\n\\| Full suite \\(`ctest`\\) \\| (\\d+) of (\\d+) pass \\([^()|\\n]*?Release with ASan \\+ UBSan"),'
EQ = '    if newest.groups() != asan.groups():\n'
M = [
 ("M1 firmware reader put back to the C.1 rule (newest bracket must say ASan + UBSan)", "check_docs.py", [(NEW_FW_RULE, OLD_FW_RULE)]),
 ("M2 firmware reader without the newest-count = detector-count condition", "check_docs.py", [(EQ, "    if False:\n"),
   ("    return tuple(to_f(x) for x in newest.groups())\n\n\ndef _budgets", "    return tuple(to_f(x) for x in asan.groups())\n\n\ndef _budgets")]),
 ("M3 firmware reader without the ASan + UBSan condition (newest count only)", "check_docs.py", [(EQ, "    if False:\n"),
   ("    if not newest or not asan:\n", "    if not newest:\n")]),
 ("M4 budgets.py counts rule removed", "check_docs.py", [('    (r"`budgets\\.py`: PASS, (\\d+) checks passed, (\\d+) known warnings, (\\d+) failures", lambda: _budgets(),\n     "design budgets.py counts (design/budgets-report.txt)"),\n', "")]),
 ("M5 budgets.py counts also count the four-space warning list", "check_docs.py", [('r"^  \\[%s\\] "', 'r"^\\s+\\[%s\\] "')]),
 ("M6 STATUS.md brain line back to 1359", "STATUS.md", [("revision C, 1370 tests passed", "revision C, 1359 tests passed")]),
 ("M7 STATUS.md sim tests back to 53 (51 pass", "STATUS.md", [("Simulation tests: 54 (52 pass", "Simulation tests: 53 (51 pass")]),
 ("M8 STATUS.md budgets back to 505", "STATUS.md", [("PASS, 572 checks passed", "PASS, 505 checks passed")]),
 ("M9 STATUS.md checker counts back to 73 measured", "STATUS.md", [("74 figures against the 3D model", "73 figures against the 3D model")]),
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
                         "-k", "clean_copy or firmware_count or D6 or D7 or D9 or D10"], cwd=root / "docs", capture_output=True, text=True)
    failed = [l.split("::")[-1].split(" - ")[0] for l in py.stdout.splitlines() if l.startswith("FAILED")]
    print(f"{name}: check_docs rc {cd.returncode} {res}; pytest: {py.stdout.strip().splitlines()[-1]}; failing: {failed}")
    sys.stdout.flush()
shutil.rmtree(work)
