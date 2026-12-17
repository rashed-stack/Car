"""Close5-body lane: remove each B104 wording fix once from sim/report_text.py and run the new test; restore after.
usage: mut_b104.py <sim dir> <python>"""
import shutil, subprocess, sys
sim, py = sys.argv[1:3]
f = sim + "/report_text.py"
good = open(f, encoding="utf-8").read()
M = {
    "stern_lead": [('(" (the spec states an %s)" % lead.group(1))', '(" (%s)" % lead.group(1))')],
    "sit_slides_later": [('standing first slides at %s degrees, equal to the spec (the row before "\n                "this one), and sitting later, at %s degrees.',
                          'sitting and standing first slide at %s degrees, equal to the spec (the row before "\n                "this one).'),
                         ('_n(min(sit), "%.2f") if sit else "-", ', '')],
    "placed_start": [('the nearest wheel centre, placed %s mm from %s, moves %s mm towards it and ends %s mm from it, on the desk;',
                      'the nearest wheel centre moves %s mm towards %s and ends %s mm from it, on the desk, %s mm less than the starting 15 mm;'),
                     ('% (start, _n(g_["worst"]["start_mm"], "%.2f") if g_ and "start_mm" in g_.get("worst", {}) else "-", side.replace("an edge", "the edge"),\n                   _n(tw, "%.2f"), _n(sim, "%.2f"), rules))',
                      '% (start, _n(tw, "%.2f"), side.replace("an edge", "the edge"), _n(sim, "%.2f"), _n(short, "%.2f"), rules))')],
}
try:
    for name, subs in M.items():
        t = good
        for a, b in subs:
            assert t.count(a) == 1, (name, a[:50])
            t = t.replace(a, b)
        open(f, "w", encoding="utf-8").write(t)
        p = subprocess.run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_report_explanations.py"], cwd=sim, capture_output=True, text=True)
        last = p.stdout.strip().splitlines()[-1]
        failed = [l.split(" - ")[0] for l in p.stdout.splitlines() if l.startswith("FAILED")]
        print("mutant %-16s rc %d  %s  %s" % (name, p.returncode, last, failed))
finally:
    open(f, "w", encoding="utf-8").write(good)
p = subprocess.run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_report_explanations.py"], cwd=sim, capture_output=True, text=True)
print("restored: %s" % p.stdout.strip().splitlines()[-1])
