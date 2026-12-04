#!/usr/bin/env python3
"""Writes the measured figures into VERIFICATION.md from the test programs' own output (review P-12).

The figures in VERIFICATION.md used to be copied by hand and went stale (test counts, turning rates,
acceleration times). This tool runs ctest and every test program of a build, takes the figure lines
they print (lines indented by two spaces) and each program's "N test(s), M failed" line, and replaces
the text between the two markers

    <!-- BEGIN GENERATED FIGURES (tools/make_figures.py) -->
    <!-- END GENERATED FIGURES -->

in VERIFICATION.md. Nothing else in the file is touched. Prose must quote the generated block, not
copy numbers into sentences.

usage: make_figures.py --build DIR [--doc PATH] [--check]
  --build  a configured and built host build directory (Release is fastest)
  --doc    the file to update (default: VERIFICATION.md next to this tools/ directory)
  --check  do not write; exit 1 if the figures in the file differ from a fresh run. Lines that are
           wall-clock measurements (they contain "wall time") are not compared, since they vary run to run.
Exit status 0 only if ctest passed and (with --check) the figures match.
"""
import argparse
import datetime
import os
import re
import subprocess
import sys

BEGIN = "<!-- BEGIN GENERATED FIGURES (tools/make_figures.py) -->"
END = "<!-- END GENERATED FIGURES -->"
ORDER = ["test_vectors", "test_link", "test_safety", "test_motion", "test_state_machine", "test_revb",
         "test_integration", "test_fixes", "test_fuzz", "test_soak"]


def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def generate(build):
    out = []
    rc, txt = run(["ctest", "-j3"], cwd=build)
    summ = [l.strip() for l in txt.splitlines() if "tests passed" in l]
    if not summ:
        sys.exit("make_figures: ctest gave no summary in " + build)
    m = re.search(r"(\d+)% tests passed, (\d+) tests failed out of (\d+)", summ[0])
    total, failed = int(m.group(3)), int(m.group(2))
    out.append(f"ctest: {total - failed} of {total} pass")
    tests_dir = os.path.join(build, "tests")
    found = sorted(f for f in os.listdir(tests_dir) if f.startswith("test_") and os.access(os.path.join(tests_dir, f), os.X_OK))
    names = [n for n in ORDER if n in found] + [n for n in found if n not in ORDER]
    for name in names:
        prc, ptxt = run([os.path.join(tests_dir, name)])
        lines = ptxt.splitlines()
        tally = [l for l in lines if re.match(r"^\d+ test\(s\), \d+ failed", l)]
        out.append(f"{name:20s}{tally[-1] if tally else 'NO SUMMARY (exit %d)' % prc}")
        out += [l.rstrip() for l in lines if l.startswith("  ")]
    return rc == 0 and failed == 0, out


def comparable(lines):
    return [l for l in lines if "wall time" not in l]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--doc", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "VERIFICATION.md"))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    ok, fig = generate(os.path.abspath(a.build))
    doc = open(a.doc).read()
    if BEGIN not in doc or END not in doc:
        sys.exit("make_figures: markers not found in " + a.doc)
    head, rest = doc.split(BEGIN, 1)
    old_block, tail = rest.split(END, 1)
    old_fig = [l for l in old_block.splitlines() if l and not l.startswith("```") and not l.startswith("Generated ")]
    if a.check:
        same = comparable(old_fig) == comparable(fig)
        if not same:
            import difflib
            for l in difflib.unified_diff(comparable(old_fig), comparable(fig), "in the file", "fresh run", lineterm="", n=0):
                print(l)
        print("make_figures: figures " + ("match" if same else "DIFFER") + "; ctest " + ("passed" if ok else "FAILED"))
        return 0 if (same and ok) else 1
    up = run(["uptime"])[1].strip()
    stamp = datetime.date.today().isoformat()
    block = "\n```\nGenerated " + stamp + " from " + os.path.basename(os.path.abspath(a.build)) + " (" + up + ")\n" + "\n".join(fig) + "\n```\n"
    open(a.doc, "w").write(head + BEGIN + block + END + tail)
    print("make_figures: wrote %d figure lines to %s; ctest %s" % (len(fig), a.doc, "passed" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
