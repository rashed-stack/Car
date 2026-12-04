#!/usr/bin/env python3
"""Write a revision C MASTER_SPEC.md from a (patched) spec.json.

    python3 make_master_c.py <spec.json> <out.md> [edits.json ...]
    python3 make_master_c.py --selftest

Step 1 runs revision B's generator (design/rev-b/tools/make_master.py) unchanged, but on the given spec.json:
it starts from revision A's prose (design/MASTER_SPEC.revA.md), rebuilds every table that mirrors spec.json and
formats every figure it replaces from the spec, so changed values flow into the tables and prose by themselves.
Step 2 rebuilds the sections revision B left as revision A text although spec.json has them (electronics block
diagram, the still-open list, the open decisions, the side-tip support basis) from spec.json.
Step 3 applies each edits file in order: a JSON list of {"old": text, "new": text, "count": n (default 1),
"source": issue id}. Every "old" must occur exactly `count` times or the script stops and writes nothing.

--selftest: on the revision B spec (design/rev-b/spec.json, identical to the official one at revision B), step 1 alone
must give revision B's MASTER_SPEC.md byte for byte.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DESIGN = os.path.normpath(os.path.join(HERE, "..", ".."))
REVB_TOOLS = os.path.join(DESIGN, "rev-b", "tools")


def step1(spec_path):
    src = open(os.path.join(REVB_TOOLS, "make_master.py"), encoding="utf-8").read()
    src = src.replace('SRC = os.path.join(REVB, "..", "MASTER_SPEC.md")', 'SRC = os.path.join(REVB, "..", "MASTER_SPEC.revA.md")')
    src = src.replace('S = json.load(open(os.path.join(REVB, "spec.json")))', 'S = json.load(open(__SPEC__))')
    src = src.replace('open(OUT, "w", encoding="utf-8").write(md)', '__RESULT__.append(md)')
    src = src.replace('print("wrote", OUT, len(md), "bytes")', '')
    assert src.count("__SPEC__") == 1 and src.count("__RESULT__") == 1 and "MASTER_SPEC.revA.md" in src, "rev-b make_master.py changed"
    res = []
    sys.path.insert(0, REVB_TOOLS)
    g = {"__name__": "make_master_c_step1", "__file__": os.path.join(REVB_TOOLS, "make_master.py"), "__SPEC__": spec_path, "__RESULT__": res}
    exec(compile(src, "rev-b/tools/make_master.py", "exec"), g)
    return res[0]


def _replace_block(md, start_marker, end_marker, new_body):
    i = md.index(start_marker) + len(start_marker)
    j = md.index(end_marker, i)
    return md[:i] + new_body + md[j:]


def step2(md, S):
    # 7.2 block diagram (code block after the heading)
    i = md.index("### 7.2 Block diagram")
    a = md.index("```\n", i) + 4
    b = md.index("```", a)
    md = md[:a] + "\n".join(S["electronics"]["block_diagram"]) + "\n" + md[b:]
    # "Still open after the audit" list, from audit.still_open
    k = md.index("Still open after the audit:\n\n") + len("Still open after the audit:\n\n")
    e = md.index("\n\n", k)
    md = md[:k] + "\n".join("- " + x for x in S["audit"]["still_open"]) + md[e:]
    # side-tip support basis: revision B paraphrased it; quote the spec so a changed basis (P8) flows through
    para = "Support is taken at the contact centres with the tail wheel as a point, the conservative reading"
    if para in md:
        md = md.replace(para, "Support: " + S["stability"]["side_tip_basis"], 1)
    # 17. Open decisions, numbered, with their decide-by dates
    k = md.index("## 17. Open decisions for the founder\n\n") + len("## 17. Open decisions for the founder\n\n")
    e = md.index("\n\n## 18.", k)
    md = md[:k] + "\n".join("%d. %s" % (n, x) for n, x in enumerate(S["open_decisions"], 1)) + md[e:]
    return md


def step3(md, edits_files):
    for f in edits_files:
        for ed in json.load(open(f, encoding="utf-8")):
            n = ed.get("count", 1)
            k = md.count(ed["old"])
            if k != n:
                raise SystemExit("%s: %r matched %d times (expected %d)" % (os.path.basename(f), ed["old"][:100], k, n))
            md = md.replace(ed["old"], ed["new"])
    return md


def main(argv):
    if argv[:1] == ["--selftest"]:
        md = step1(os.path.join(DESIGN, "rev-b", "spec.json"))
        off = open(os.path.join(DESIGN, "rev-b", "MASTER_SPEC.md"), encoding="utf-8").read()
        ok = md == off
        print("selftest step 1 on the official revision B spec: %s (%d bytes generated, %d official)" % ("IDENTICAL" if ok else "DIFFERENT", len(md), len(off)))
        return 0 if ok else 1
    spec_path, out = argv[0], argv[1]
    S = json.load(open(spec_path))
    md = step3(step2(step1(spec_path), S), argv[2:])
    open(out, "w", encoding="utf-8").write(md)
    print("wrote", out, len(md), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
