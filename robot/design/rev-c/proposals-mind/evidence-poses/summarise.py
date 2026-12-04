import json, glob, sys
rows = []
for f in sorted(glob.glob(sys.argv[1])):
    d = json.load(open(f))
    rows += [(f, c) for c in d["cases"]]
    print("#", f, "samples", d["samples"], "seconds", d["seconds"], file=sys.stderr)
print("| Case | Body | Result | Samples blocked | Smallest gap outside (mm) | Smallest gap inside the head (mm) |")
print("|---|---|---|---|---|---|")
for f, c in rows:
    print("| %s | %s | %s | %d | %.2f | %.2f |" % (c["name"], c["body"], "free" if c["free"] else "BLOCKED", c["n_blocked"],
                                               c["min_gap_outside_mm"], c["min_gap_inside_mm"]))
nb = [c for _, c in rows if not c["free"]]
print("\nCases: %d, free %d, blocked %d" % (len(rows), len(rows) - len(nb), len(nb)), file=sys.stderr)
for c in nb:
    print("BLOCKED", c["name"], json.dumps(c["blocked"][:3]), file=sys.stderr)
