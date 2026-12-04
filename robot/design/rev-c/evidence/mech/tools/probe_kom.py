"""Probe one keepout cell with the 2-degree margin envelope; prints each blocked head setting and what it hits."""
import os, sys, json
ARGS = sys.argv[1:]; sys.argv = [sys.argv[0], "check"]
cad = os.environ["CAD"]; sys.path.insert(0, cad); os.chdir(cad)
import keepout as K
from risha_cad import kin
import check as C
n1 = float(ARGS[0]); n2 = float(ARGS[1])
G = K.load()
E = dict(H1=150, H3=20, H2lo=-30, base=35)
def h2max(h1, h3): return min(35, 35 - 0.2*abs(h1) - 0.5*abs(h3))
for h1 in (-150, -90, -45, 0, 45, 90, 150):
    for h3 in (-20, 0, 20):
        for h2 in sorted({-30.0, 0.0, round(h2max(h1, h3), 2)}):
            q = dict(N1=n1, N2=n2, H1=h1, H2=h2, H3=h3)
            r = K.hits(G, q)
            for t1 in K.clamp_range("T1"):
                T = kin.link_transforms(dict(q, T1=t1))
                v = C.touching(C.union([C.moved(G["HEAD"], T["head"]), C.moved(G["CREST"], T["crest"])]), C.moved(G["TAIL"], T["tail"]))
                if v: r["head/tail T1 %+.0f" % t1] = round(v, 1)
            if r: print("BLOCKED", q, r, flush=True)
print("done")
