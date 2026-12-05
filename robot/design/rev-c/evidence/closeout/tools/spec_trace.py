"""Record every spec.json path a simulation script reads.

Usage (from robot/sim):  python spec_trace.py <out.json> <script.py> [args...]
The spec is recognised by its top-level keys when it is loaded with json.load / json.loads (any loader, any module),
and replaced by dict / list subclasses that log each key or index read.  Leaf reads (a number, string, bool or None
returned) are logged with their full path; reading a whole container (iteration, items(), values(), keys(), len, `in`)
is logged separately as a container read.  Reads made inside simlib.spec_stamp (the stamp itself hashes every stamped
path) are not logged.  Output: {"leaf": {path: count}, "container": {path: count}}.
"""
import atexit, collections, json, os, runpy, sys

LEAF = collections.Counter()
CONT = collections.Counter()
SUSPEND = [0]


def _join(base, k):
    if isinstance(k, int):
        return "%s[%d]" % (base, k)
    return k if not base else base + "." + str(k)


def _wrap(v, path):
    if isinstance(v, dict) and not isinstance(v, TDict):
        return TDict(v, path)
    if isinstance(v, list) and not isinstance(v, TList):
        return TList(v, path)
    return v


def _log(path, v):
    if SUSPEND[0]:
        return
    if isinstance(v, (dict, list)):
        return
    LEAF[path] += 1


def _logc(path):
    if not SUSPEND[0]:
        CONT[path or "<root>"] += 1


class TDict(dict):
    def __init__(self, d, path):
        super().__init__()
        self._p = path
        for k, v in d.items():
            dict.__setitem__(self, k, _wrap(v, _join(path, k)))

    def __getitem__(self, k):
        v = dict.__getitem__(self, k)
        _log(_join(self._p, k), v)
        return v

    def get(self, k, default=None):
        if dict.__contains__(self, k):
            return self[k]
        if not SUSPEND[0]:
            LEAF[_join(self._p, k) + " (absent)"] += 1
        return default

    def __iter__(self):
        _logc(self._p); return dict.__iter__(self)

    def items(self):
        _logc(self._p); return dict.items(self)

    def values(self):
        _logc(self._p); return dict.values(self)

    def keys(self):
        _logc(self._p); return dict.keys(self)

    def __reduce_ex__(self, proto):            # deepcopy / pickle: a plain dict copy, logged as a container read
        _logc(self._p)
        return (dict, (), None, None, iter(dict.items(self)))


class TList(list):
    def __init__(self, l, path):
        super().__init__(_wrap(v, "%s[%d]" % (path, i)) for i, v in enumerate(l))
        self._p = path

    def __getitem__(self, i):
        v = list.__getitem__(self, i)
        if isinstance(i, int):
            _log("%s[%d]" % (self._p, i if i >= 0 else len(self) + i), v)
        else:
            _logc(self._p)
        return v

    def __iter__(self):
        _logc(self._p)
        for i in range(len(self)):
            v = list.__getitem__(self, i)
            _log("%s[%d]" % (self._p, i), v)
            yield v

    def __reduce_ex__(self, proto):
        _logc(self._p)
        return (list, (), None, iter(list.__iter__(self)), None)


def _is_spec(o):
    return isinstance(o, dict) and "safety_limits" in o and "parts" in o and "joints" in o


_load, _loads = json.load, json.loads


def load(fp, *a, **k):
    o = _load(fp, *a, **k)
    return TDict(o, "") if _is_spec(o) else o


def loads(s, *a, **k):
    o = _loads(s, *a, **k)
    return TDict(o, "") if _is_spec(o) else o


json.load, json.loads = load, loads


def _dump(out):
    json.dump({"leaf": dict(sorted(LEAF.items())), "container": dict(sorted(CONT.items()))}, open(out, "w"), indent=0)


if __name__ == "__main__":
    out, script = sys.argv[1], sys.argv[2]
    sys.argv = [script] + sys.argv[3:]
    sys.path.insert(0, os.getcwd())
    atexit.register(_dump, out)
    # the stamp hashes every stamped path on purpose: do not count those reads
    import simlib
    _st = simlib.spec_stamp
    def spec_stamp(*a, **k):
        SUSPEND[0] += 1
        try:
            return _st(*a, **k)
        finally:
            SUSPEND[0] -= 1
    simlib.spec_stamp = spec_stamp
    runpy.run_path(script, run_name="__main__")
