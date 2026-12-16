"""Test functions in base and new trees: unchanged, rewritten (same name, other body), renamed/new, removed.
Usage: python3 test_inventory.py <base tests dir> <new tests dir>"""
import ast
import sys
from pathlib import Path


def funcs(d):
    out = {}
    for p in sorted(Path(d).glob("test_*.py")):
        src = p.read_text(encoding="utf-8")
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_") and n.col_offset == 0:
                out[f"{p.name}::{n.name}"] = ast.dump(n, include_attributes=False)
    return out


b, n = funcs(sys.argv[1]), funcs(sys.argv[2])
same = [k for k in n if k in b and b[k] == n[k]]
rew = [k for k in n if k in b and b[k] != n[k]]
new = [k for k in n if k not in b]
gone = [k for k in b if k not in n]
print(f"functions: base {len(b)}, new {len(n)}; unchanged {len(same)}, rewritten {len(rew)}, new or renamed {len(new)}, "
      f"base names gone (renamed) {len(gone)}")
for title, xs in (("REWRITTEN", rew), ("NEW OR RENAMED", new), ("BASE NAMES GONE (renamed; see REPORT)", gone),
                  ("UNCHANGED", same)):
    print(f"\n## {title} ({len(xs)})")
    for x in xs:
        print(x)
