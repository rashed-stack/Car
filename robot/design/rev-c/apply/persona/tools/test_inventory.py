import ast, sys
from pathlib import Path
def funcs(d):
    out={}
    for f in sorted(Path(d).glob("test_*.py")):
        tree=ast.parse(f.read_text())
        for n in tree.body:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith("test"):
                out[f"{f.name}::{n.name}"]=ast.dump(n)
    return out
a,b=funcs(sys.argv[1]),funcs(sys.argv[2])
print("before",len(a),"after",len(b))
print("unchanged",sum(1 for k in a if k in b and a[k]==b[k]))
print("rewritten",[k for k in a if k in b and a[k]!=b[k]])
print("deleted",[k for k in a if k not in b])
print("new",[k for k in b if k not in a])
