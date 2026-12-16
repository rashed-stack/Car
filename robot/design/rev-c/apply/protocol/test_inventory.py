"""Classify tests as unchanged, rewritten or new by comparing function source between two test folders, and list
parametrized cases whose ids changed. usage: test_inventory.py <base tests dir> <new tests dir> <before ids> <after ids>"""
import ast
import os
import sys

base, new, before_ids, after_ids = sys.argv[1:5]


def funcs(d):
    out = {}
    for f in sorted(os.listdir(d)):
        if f.startswith("test_") and f.endswith(".py"):
            src = open(os.path.join(d, f)).read()
            tree = ast.parse(src)
            for n in tree.body:
                if isinstance(n, ast.FunctionDef) and n.name.startswith("test_"):
                    out["%s::%s" % (f, n.name)] = ast.get_source_segment(src, n) + "".join(
                        ast.get_source_segment(src, x) for x in n.decorator_list)
    return out


a, b = funcs(base), funcs(new)
renamed = {"test_revb.py::test_version_is_2_0_and_old_brains_are_refused": "test_revb.py::test_version_is_2_1_and_old_brains_are_refused"}
unchanged = sorted(k for k in a if k in b and a[k] == b[k])
rewritten = sorted(k for k in a if k in b and a[k] != b[k])
gone = sorted(k for k in a if k not in b)
new_ = sorted(k for k in b if k not in a)
print("functions before %d, after %d" % (len(a), len(b)))
print("UNCHANGED %d" % len(unchanged))
for k in unchanged:
    print("  " + k)
print("REWRITTEN %d" % (len(rewritten) + len(renamed)))
for k in rewritten:
    print("  " + k)
for k, v in renamed.items():
    assert k in gone and v in new_, (k, v)
    print("  %s -> renamed %s" % (k, v.split("::")[1]))
gone = [g for g in gone if g not in renamed]
new_ = [n for n in new_ if n not in renamed.values()]
print("REMOVED %d" % len(gone))
for k in gone:
    print("  " + k)
print("NEW %d" % len(new_))
for k in new_:
    print("  " + k)
bi = set(x.strip().replace("tests/", "") for x in open(before_ids))
ai = set(x.strip().replace("tests/", "") for x in open(after_ids))
print("collected cases before %d, after %d" % (len(bi), len(ai)))
print("PARAMETRIZED CASES ONLY BEFORE (vector renamed or replaced by design) %d" % len([x for x in bi - ai if "[" in x]))
for x in sorted(bi - ai):
    if "[" in x:
        print("  " + x)
print("NON-PARAMETRIZED IDS ONLY BEFORE: %r" % sorted(x for x in bi - ai if "[" not in x))
