import json, sys
a = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2]))
def leaves(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from leaves(v, p + "." + k)
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from leaves(v, p + "[%d]" % i)
    else: yield p, o
A = dict(leaves(a)); B = dict(leaves(b))
diff = [k for k in set(A) | set(B) if A.get(k) != B.get(k)]
num = [k for k in diff if isinstance(A.get(k), (int, float)) or isinstance(B.get(k), (int, float))]
print("leaves", len(A), len(B), "differ", len(diff), "numeric differ", len(num))
for k in sorted(diff): print("  ", k, "|", str(A.get(k))[:90], "->", str(B.get(k))[:90])
