"""Paid check 1 recorder (scratch only, not part of the repository).
Runs the system sitecustomize first, unchanged. Then, only in the end-to-end runner processes
(run_e2e_revb.py / run_e2e.py) and only when RISHA_FRAME_LOG_DIR is set, it wraps Link._notify of
risha_brain.link.link so that every STATE frame the brain receives is appended (line-buffered JSON)
to a file in that folder. It only records; it changes no frame, no command and no timing rule."""
import os as _os, sys as _sys
_ORIG = "/usr/local/lib/python3.13/sitecustomize.py"
if _os.path.exists(_ORIG):
    _g = {"__file__": _ORIG, "__name__": "sitecustomize_system"}
    exec(compile(open(_ORIG).read(), _ORIG, "exec"), _g)

def _install():
    d = _os.environ.get("RISHA_FRAME_LOG_DIR")
    if not d:
        return
    a0 = _os.path.basename(_sys.argv[0]) if _sys.argv else ""
    if a0 not in ("run_e2e_revb.py", "run_e2e.py"):
        return
    import importlib.abc, importlib.machinery, json, time
    tag = "_".join(x for x in _sys.argv[1:] if not x.startswith(("-", "tcp:", "/")))[:60] or "all"
    path = _os.path.join(d, f"{time.strftime('%H%M%S')}-{_os.getpid()}-{a0[:-3]}-{tag}.jsonl")
    keys = ("seq", "t_ms", "state", "posture", "joint_pos_cdeg", "wheel_v_mm_s", "wheel_yaw_cdps",
            "odom_x_mm", "odom_y_mm", "odom_heading_cdeg", "hb_age_ms")

    def patch(mod):
        L = mod.Link
        orig = L._notify
        fh = open(path, "a", buffering=1)
        fh.write(json.dumps({"meta": {"argv": [x for x in _sys.argv if not x.startswith("/")], "pid": _os.getpid()}}) + "\n")

        def _notify(self, name, fields):
            if name in ("STATE", "LINK_DOWN", "LINK_UP"):
                try:
                    rec = {"n": name, "m": round(time.monotonic(), 4)}
                    if name == "STATE":
                        rec.update({k: fields.get(k) for k in keys})
                    elif name == "LINK_DOWN":
                        rec["reason"] = str(fields.get("reason"))[:80]
                    fh.write(json.dumps(rec) + "\n")
                except Exception:
                    pass
            return orig(self, name, fields)
        L._notify = _notify

    class _F(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path=None, target=None):
            if name != "risha_brain.link.link":
                return None
            _sys.meta_path.remove(self)
            try:
                spec = importlib.util.find_spec(name)
            finally:
                pass
            if spec is None:
                return None
            ld = spec.loader
            ex = ld.exec_module
            def exec_module(m):
                ex(m)
                patch(m)
            ld.exec_module = exec_module
            return spec
    import importlib.util
    _sys.meta_path.insert(0, _F())

try:
    _install()
except Exception as _e:
    print(f"frame recorder not installed: {_e}", file=_sys.stderr)
