import os, sys, itertools, json
CAD = sys.argv[1]; sys.path.insert(0, CAD); os.chdir(CAD); sys.argv = sys.argv[:1]
import keepout as K
G = K.load()
base = dict(N1=-40.0, N2=-20.0, H1=148.0, H2=-20.0, H3=0.0)
def ok(q, m=2.0):
    bad = []
    if K.hits(G, dict(q), allow_tip_ground=True):
        bad.append(("pose", 0))
    for j in ("N1", "N2", "H1", "H2"):
        for d in (-m, m):
            qq = dict(q); qq[j] += d
            h = K.hits(G, qq, allow_tip_ground=True); h.pop("ground", None)
            if h: bad.append((j, d))
    return bad
res = []
for n1, n2, h1, h2 in itertools.product((-40, -38, -36, -34), (-20, -18, -16), (148, 146, 144), (-20, -18, -16)):
    q = dict(base, N1=float(n1), N2=float(n2), H1=float(h1), H2=float(h2))
    b = ok(q)
    dist = abs(n1 + 40) + abs(n2 + 20) + abs(h1 - 148) + abs(h2 + 20)
    res.append((dist, q, b))
    if not b:
        print("FREE with margin:", q, "change", dist, flush=True)
res.sort(key=lambda r: (len(r[2]) > 0, r[0]))
print("best:", res[0][:2], res[0][2])
