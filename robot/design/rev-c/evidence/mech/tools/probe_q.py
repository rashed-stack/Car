"""Collision test (keepout.py hits, contact rule) of single poses: args are N1,N2,H1,H2,H3 groups."""
import os, sys
ARGS = sys.argv[1:]; sys.argv = [sys.argv[0], "check"]
cad = os.environ["CAD"]; sys.path.insert(0, cad); os.chdir(cad)
import keepout as K
G = K.load()
for a in ARGS:
    n1, n2, h1, h2, h3 = (float(x) for x in a.split(","))
    q = dict(N1=n1, N2=n2, H1=h1, H2=h2, H3=h3)
    print(a, K.hits(G, q) or "free", flush=True)
