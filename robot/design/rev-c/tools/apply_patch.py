#!/usr/bin/env python3
"""Apply a revision C spec patch to a copy of spec.json.

    python3 apply_patch.py <spec_in> <patch.json> <spec_out>      apply; write spec_out
    python3 apply_patch.py --check <spec_in> <patch.json>          validate only; write nothing
    python3 apply_patch.py --selftest                               run the built-in self-test

Patch format (shared by all design lanes): a JSON list of operations
    {"op": "set" | "add" | "delete", "path": "a.b[2].c", "old": <current value, omitted for add>,
     "new": <new value, omitted for delete>, "why": "one sentence", "source": "P2 or D1 or the issue id"}

Path syntax: dot-separated keys; list items by index "[2]" or by selector "[name=mic_array]" (the single list item
whose field equals the text; numbers are compared as text too). A key that contains a dot is written quoted in
brackets: stability["fall_energy_from_0.75m_desk_J"] (added by the merge lane). A key containing a bracket is not supported. Operations are applied in order, each to the result of the previous one.

Rules (the tool refuses, exit code 1, and writes nothing, when any rule is broken):
- set: the path must exist and its current value must equal "old" exactly (JSON equality; 1 and 1.0 are equal).
- delete: the path must exist and its current value must equal "old".
- add: the path must not exist. For a list, the last step may be "[+]" (append) or an index up to the length (insert).
- every operation needs "why" and "source"; "set" and "add" need "new".
The input file is never modified. Derived values (mass roll-up, centre of mass, tip angles, heights, runtime) are not
typed by hand: they are recomputed by the tools named in the lane's proposal.
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
import tempfile

_TOK = re.compile(r"\.?([^.\[\]]+)|\[([^\]]*)\]")


class PatchError(Exception):
    pass


def parse_path(path: str):
    toks, pos = [], 0
    while pos < len(path):
        m = _TOK.match(path, pos)
        if not m or m.end() == pos:
            raise PatchError("bad path syntax at %r in %r" % (path[pos:], path))
        if m.group(1) is not None:
            toks.append(("key", m.group(1)))
        else:
            inner = m.group(2)
            if len(inner) >= 2 and inner[0] == inner[-1] and inner[0] in "\"'":
                toks.append(("key", inner[1:-1]))   # quoted key, for keys that contain a dot: ["a.b"]
            elif inner == "+":
                toks.append(("append", None))
            elif re.fullmatch(r"-?\d+", inner):
                toks.append(("idx", int(inner)))
            elif "=" in inner:
                k, v = inner.split("=", 1)
                toks.append(("sel", (k.strip(), v.strip())))
            else:
                raise PatchError("bad list step [%s] in %r" % (inner, path))
        pos = m.end()
    if not toks:
        raise PatchError("empty path")
    return toks


def _step(node, tok, path):
    kind, arg = tok
    if kind == "key":
        if not isinstance(node, dict) or arg not in node:
            raise KeyError
        return node[arg]
    if kind == "idx":
        if not isinstance(node, list) or not (-len(node) <= arg < len(node)):
            raise KeyError
        return node[arg]
    if kind == "sel":
        if not isinstance(node, list):
            raise KeyError
        k, v = arg
        hits = [x for x in node if isinstance(x, dict) and k in x and str(x[k]) == v]
        if len(hits) != 1:
            if len(hits) > 1:
                raise PatchError("selector [%s=%s] matches %d items in %r" % (k, v, len(hits), path))
            raise KeyError
        return hits[0]
    raise PatchError("[+] is only allowed as the last step of an add (%r)" % path)


def resolve_parent(doc, toks, path):
    node = doc
    for t in toks[:-1]:
        try:
            node = _step(node, t, path)
        except KeyError:
            raise PatchError("path does not exist: %r (at %s)" % (path, t))
    return node


def get(doc, path):
    toks = parse_path(path)
    node = resolve_parent(doc, toks, path)
    return _step(node, toks[-1], path)


def exists(doc, path):
    try:
        get(doc, path)
        return True
    except (KeyError, PatchError):
        return False


def _eq(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True) or _num_eq(a, b)


def _num_eq(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) == float(b)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_num_eq(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_num_eq(a[k], b[k]) for k in a)
    return a == b


def apply_ops(doc, ops):
    doc = copy.deepcopy(doc)
    if not isinstance(ops, list):
        raise PatchError("a patch is a JSON list of operations")
    for i, op in enumerate(ops):
        where = "operation %d (%s %s)" % (i, op.get("op"), op.get("path"))
        for f in ("op", "path", "why", "source"):
            if not op.get(f):
                raise PatchError("%s: missing %r" % (where, f))
        kind, path = op["op"], op["path"]
        toks = parse_path(path)
        parent = resolve_parent(doc, toks, path)
        last = toks[-1]
        if kind in ("set", "delete"):
            if "old" not in op:
                raise PatchError("%s: 'old' is required" % where)
            try:
                cur = _step(parent, last, path)
            except KeyError:
                raise PatchError("%s: path does not exist" % where)
            if not _eq(cur, op["old"]):
                raise PatchError("%s: old value does not match; spec has %s, patch says %s"
                                 % (where, json.dumps(cur)[:300], json.dumps(op["old"])[:300]))
            if kind == "set":
                if "new" not in op:
                    raise PatchError("%s: 'new' is required" % where)
                _assign(parent, last, copy.deepcopy(op["new"]), path)
            else:
                _remove(parent, last, path)
        elif kind == "add":
            if "new" not in op:
                raise PatchError("%s: 'new' is required" % where)
            if "old" in op:
                raise PatchError("%s: 'old' must be omitted for add" % where)
            if last[0] == "append":
                if not isinstance(parent, list):
                    raise PatchError("%s: [+] needs a list" % where)
                parent.append(copy.deepcopy(op["new"]))
            elif last[0] == "idx":
                if not isinstance(parent, list) or not (0 <= last[1] <= len(parent)):
                    raise PatchError("%s: insert index out of range" % where)
                parent.insert(last[1], copy.deepcopy(op["new"]))
            elif last[0] == "key":
                if not isinstance(parent, dict):
                    raise PatchError("%s: parent is not an object" % where)
                if last[1] in parent:
                    raise PatchError("%s: path already exists (use set)" % where)
                parent[last[1]] = copy.deepcopy(op["new"])
            else:
                raise PatchError("%s: add cannot end in a selector" % where)
        else:
            raise PatchError("%s: unknown op %r" % (where, kind))
    return doc


def _assign(parent, tok, value, path):
    kind, arg = tok
    if kind == "key":
        parent[arg] = value
    elif kind == "idx":
        parent[arg] = value
    elif kind == "sel":
        k, v = arg
        i = next(n for n, x in enumerate(parent) if isinstance(x, dict) and str(x.get(k)) == v)
        parent[i] = value
    else:
        raise PatchError("cannot set %r" % path)


def _remove(parent, tok, path):
    kind, arg = tok
    if kind == "key":
        del parent[arg]
    elif kind == "idx":
        del parent[arg]
    elif kind == "sel":
        k, v = arg
        i = next(n for n, x in enumerate(parent) if isinstance(x, dict) and str(x.get(k)) == v)
        del parent[i]
    else:
        raise PatchError("cannot delete %r" % path)


def selftest():
    spec = {"a": {"b": [1, {"name": "x", "v": 2.0}, 3]}, "parts": [{"name": "mic", "pos": [36, 0, 271]}], "k": {"x.y": 1}}
    ok = apply_ops(spec, [
        {"op": "set", "path": "a.b[1].v", "old": 2, "new": 5, "why": "t", "source": "T1"},
        {"op": "set", "path": "parts[name=mic].pos", "old": [36, 0, 271], "new": [38.5, 0, 271], "why": "t", "source": "P3"},
        {"op": "add", "path": "a.c", "new": {"k": 1}, "why": "t", "source": "T2"},
        {"op": "add", "path": "a.b[+]", "new": 4, "why": "t", "source": "T3"},
        {"op": "delete", "path": "a.b[0]", "old": 1, "why": "t", "source": "T4"},
        {"op": "set", "path": 'k["x.y"]', "old": 1, "new": 2, "why": "t", "source": "T5"}])
    assert ok["k"] == {"x.y": 2}, ok
    assert ok["a"]["b"] == [{"name": "x", "v": 5}, 3, 4], ok
    assert ok["parts"][0]["pos"] == [38.5, 0, 271]
    assert ok["a"]["c"] == {"k": 1}
    assert spec["a"]["b"][1]["v"] == 2.0, "input must not change"
    bad = [
        [{"op": "set", "path": "a.b[1].v", "old": 3, "new": 5, "why": "t", "source": "x"}],         # old mismatch
        [{"op": "set", "path": "a.zz", "old": 3, "new": 5, "why": "t", "source": "x"}],              # missing path
        [{"op": "add", "path": "a.b[1].v", "new": 5, "why": "t", "source": "x"}],                    # exists
        [{"op": "set", "path": "a.b[1].v", "old": 2, "new": 5, "source": "x"}],                      # no why
        [{"op": "delete", "path": "parts[name=nope]", "old": {}, "why": "t", "source": "x"}],        # no match
        [{"op": "move", "path": "a", "old": 1, "why": "t", "source": "x"}],                          # unknown op
        [{"op": "set", "path": "k.x.y", "old": 1, "new": 2, "why": "t", "source": "x"}],             # dotted key unquoted
    ]
    for b in bad:
        try:
            apply_ops(spec, b)
        except PatchError:
            continue
        raise AssertionError("not refused: %r" % b)
    print("apply_patch self-test: PASS (%d good operations, %d refusals)" % (6, len(bad)))
    return 0


def main(argv):
    if argv[1:2] == ["--selftest"]:
        return selftest()
    check = argv[1:2] == ["--check"]
    args = argv[2:] if check else argv[1:]
    if (check and len(args) != 2) or (not check and len(args) != 3):
        print(__doc__)
        return 2
    spec = json.load(open(args[0]))
    ops = json.load(open(args[1]))
    try:
        out = apply_ops(spec, ops)
    except PatchError as e:
        print("REFUSED: %s" % e)
        return 1
    n = {k: sum(1 for o in ops if o["op"] == k) for k in ("set", "add", "delete")}
    if check:
        print("CHECK OK: %d operations (%d set, %d add, %d delete) apply cleanly to %s" % (len(ops), n["set"], n["add"], n["delete"], args[0]))
        return 0
    d = os.path.dirname(os.path.abspath(args[2]))
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    os.replace(tmp, args[2])
    print("APPLIED: %d operations (%d set, %d add, %d delete) -> %s" % (len(ops), n["set"], n["add"], n["delete"], args[2]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
