"""List every leaf (path, value) of every part the privacy guard leaves out, so each can be read and classified."""
import json, sys, re
S = json.load(open(sys.argv[1]))
def leaves(p, n):
    if isinstance(n, dict):
        for k, v in n.items(): yield from leaves(p + "." + k, v)
    elif isinstance(n, list):
        for i, v in enumerate(n): yield from leaves("%s[%d]" % (p, i), v)
    else: yield p, n
mode = sys.argv[2]
covered_top = {"privacy_crest", "expression_rules", "audience"}
if mode == "sizes":
    for k, v in S.items():
        lv = list(leaves(k, v)); nt = sum(isinstance(x, str) for _, x in lv)
        print("%-30s leaves %5d texts %5d chars %7d" % (k, len(lv), nt, sum(len(x) for _, x in lv if isinstance(x, str))))
else:
    sel = mode
    node = S
    for k in sel.split("."): node = node[k]
    for p, v in leaves(sel, node):
        print(p, "=", repr(v))
