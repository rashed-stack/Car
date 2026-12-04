import sys, cadquery as cq
def vols(p):
    r = cq.importers.importStep(p).val()
    s = r.Solids()
    return r.isValid(), [round(x.Volume(), 3) for x in s], [tuple(round(v,3) for v in (x.Center().x, x.Center().y, x.Center().z)) for x in s]
a = vols(sys.argv[1]); b = vols(sys.argv[2])
print("valid", a[0], b[0], "solids", len(a[1]), len(b[1]))
d = max(abs(x - y) for x, y in zip(a[1], b[1])); dc = max(max(abs(p-q) for p,q in zip(u,v)) for u,v in zip(a[2],b[2]))
print("max volume diff mm3", d, "max centroid diff mm", dc, "total vol", round(sum(a[1]),1), round(sum(b[1]),1))
