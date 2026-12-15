"""Worst cliff edge-to-brake time allowed by a loop rule (final-fix lane, F1).
Same model as the final audit's tools/e2b_loop_min.py and budgets.py: each cliff sensor is read on the first tick at
or after each 10 ms mark; two consecutive readings confirm; edge-to-brake = (time from the reading just before the edge
to the 2nd reading after it) + 5 ms latency + 20 ms reaction.
Rule: every gap <= MAXGAP ms, every 20 consecutive gaps sum <= 140 ms, every gap >= MINGAP ms.
Search: exhaustive over phase + random/hill-climb over gap sequences on a 0.5 ms grid, plus hand-built adversarial cases.
    python e2b_rule.py MAXGAP MINGAP [seed]"""
import random, sys
MAXGAP = float(sys.argv[1]); MIN = float(sys.argv[2]); SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 1
def readings(gaps, t0=0.0):
    t = [t0]
    for g in gaps: t.append(t[-1] + g)
    out = []; mark = 10.0
    for x in t:
        if x >= mark - 1e-9:
            out.append(x)
            while mark <= x + 1e-9: mark += 10.0
    return out
def ok(g):
    if min(g) < MIN - 1e-9 or max(g) > MAXGAP + 1e-9: return False
    return all(sum(g[i:i+20]) <= 140 + 1e-9 for i in range(len(g) - 19))
def worst(g, t0=0.0):
    r = readings(g, t0); return max((r[k+2] - r[k] for k in range(len(r) - 2)), default=0)
def worst_all_phases(g):
    return max(worst(g, t0) for t0 in [0.5 * k for k in range(20)])
random.seed(SEED); N = 50
grid = [0.5 * k for k in range(int(2 * MIN), int(2 * MAXGAP) + 1)]
best, bestg = 0, None
for name, g in [("uniform 5", [5.0] * N), ("uniform 7", [7.0] * N), ("uniform max gap", [MAXGAP] * N),
                ("max gap then min", ([MAXGAP] * 3 + [MIN] * 3) * 9)]:
    if ok(g):
        v = worst_all_phases(g); print("%-18s rule ok, worst span %.1f ms -> edge-to-brake %.1f ms" % (name, v, v + 25))
        if v > best: best, bestg = v, g
    else:
        print("%-18s breaks the rule" % name)
for trial in range(200):
    g = [random.choice(grid) for _ in range(N)]
    while not ok(g):
        i = max(range(N), key=lambda j: g[j]); g[i] = max(MIN, g[i] - 0.5)
    v = worst_all_phases(g)
    for it in range(800):
        h = g[:]; i = random.randrange(N); h[i] = min(MAXGAP, max(MIN, h[i] + random.choice([-2, -1, -0.5, 0.5, 1, 2])))
        if ok(h):
            w = worst_all_phases(h)
            if w >= v: g, v = h, w
    if v > best: best, bestg = v, g
print("RULE max gap %g ms, min gap %g ms, mean <= 7 ms over 20: worst span %.1f ms -> edge-to-brake %.1f ms (bound by arithmetic: 20 + max gap + 25 = %.1f ms when max gap <= 10)"
      % (MAXGAP, MIN, best, best + 25, 45 + MAXGAP))
r = readings(bestg); spans = [(r[k+2] - r[k], k) for k in range(len(r) - 2)]; sp, k = max(spans)
print("worst sequence reading times around the worst span:", [round(x, 1) for x in r[max(0, k-1):k+4]])
