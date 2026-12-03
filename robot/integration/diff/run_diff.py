"""Differential test: run every scenario against the Python virtual controller and the C++ host build,
reduce each run to a summary, compare the two with stated tolerances.

    python3 diff/run_diff.py                 # all scenarios
    python3 diff/run_diff.py go_forward_600 tilt_while_standing
    python3 diff/run_diff.py --list
    python3 diff/run_diff.py --repeat 3 X    # run X three times per side (to see run-to-run spread)

Writes <work>/diff/results.json (both summaries per scenario) and <work>/diff/table.md.
Exit status 0 when no scenario has an unexplained difference (see KNOWN), 1 otherwise.

Tolerances (both sides run in real time; neither is driven tick by tick):
- acknowledgements (command, result, detail): exact.
- event sequence: exact in event, reason, mask and cmd_id; `a`/`b` for wheel motions within
  max(5 mm, 3 %) and 150 cdeg; REFLEX `b` (a reading in mm) within 5; others exact.
- state, posture, inhibit and fault sequences (consecutive repeats removed): exact.
- final state, posture, MOTOR_ENABLE: exact; odometry within 10 mm and 150 cdeg.
- reaction times (controller clock, from the stimulus): within 25 ms.
- scenario observations: numbers within max(5, 3 %); keys ending in _ms within 30.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from harness.rig import WORK, RawClient, start_controller  # noqa: E402
from harness.scen import summarize  # noqa: E402
from scenarios import SCENARIOS  # noqa: E402

WHEEL_CMDS = (0x14, 0x15)


async def run_one(kind: str, name: str) -> dict:
    sc = SCENARIOS[name]
    ctl = start_controller(kind, sc["body"], dev_jumper=sc["dev_jumper"])
    c = RawClient(ctl.port)
    t0 = time.monotonic()
    try:
        extra = await asyncio.wait_for(sc["fn"](c), 60)
        await asyncio.sleep(0.15)            # let the last telemetry arrive
        err = None
    except Exception as e:  # noqa: BLE001 - recorded, compared, reported
        extra, err = None, f"{type(e).__name__}: {e}"
    finally:
        try:
            await c.close()
        except Exception:  # noqa: BLE001
            pass
        ctl.stop()
    s = summarize(c, extra)
    s["error"] = err
    s["wall_s"] = round(time.monotonic() - t0, 2)
    s["hello_tries"] = getattr(c, "hello_tries", None)
    return s


def _num_close(a, b, key=""):
    if key.endswith("_ms"):
        return abs(a - b) <= 30
    return abs(a - b) <= max(5, 0.03 * max(abs(a), abs(b)))


def deep_diff(a, b, path="", key=""):
    out = []
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str):
        if a != b:
            out.append(f"{path}: py={a!r} cpp={b!r}")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if not _num_close(a, b, key):
            out.append(f"{path}: py={a} cpp={b}")
    elif isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append(f"{path}.{k}: py={a.get(k)!r} cpp={b.get(k)!r}")
            else:
                out += deep_diff(a[k], b[k], f"{path}.{k}", str(k))
    elif isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            out.append(f"{path}: py={list(a)!r} cpp={list(b)!r}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                out += deep_diff(x, y, f"{path}[{i}]", key)
    elif a != b:
        out.append(f"{path}: py={a!r} cpp={b!r}")
    return out


def _ev_key(e):
    return (e["event"], e["reason"], e["mask"], e["cmd_id"])


def compare(py: dict, cpp: dict) -> list[str]:
    d = []
    for side, s in (("py", py), ("cpp", cpp)):
        if s.get("error"):
            d.append(f"{side} raised {s['error']}")
    if py["acks"] != cpp["acks"]:
        n = max(len(py["acks"]), len(cpp["acks"]))
        for i in range(n):
            x = py["acks"][i] if i < len(py["acks"]) else None
            y = cpp["acks"][i] if i < len(cpp["acks"]) else None
            if x != y:
                d.append(f"ack[{i}]: py={x} cpp={y}")
    pe = [e for e in py["events"] if e["event"] != "STATE_CHANGE"]
    ce = [e for e in cpp["events"] if e["event"] != "STATE_CHANGE"]
    if [_ev_key(e) for e in pe] != [_ev_key(e) for e in ce]:
        d.append("events: py=" + " ".join(f"{e['event']}/{e['reason']}/{e['mask']:#x}" for e in pe)
                 + " | cpp=" + " ".join(f"{e['event']}/{e['reason']}/{e['mask']:#x}" for e in ce))
    else:
        for x, y in zip(pe, ce):
            if x["event"] == "MOTION_END" and x["cmd_id"] in WHEEL_CMDS:
                ok = (abs(x["a"] - y["a"]) <= max(5, 0.03 * max(abs(x["a"]), abs(y["a"])))
                      and abs(x["b"] - y["b"]) <= 150)
            elif x["event"] == "LINK_LOST":
                ok = abs(x["a"] - y["a"]) <= 30          # age of the last heartbeat: timing
            elif x["event"] == "REFLEX":
                ok = x["a"] == y["a"] and abs(x["b"] - y["b"]) <= 5
            else:
                ok = x["a"] == y["a"] and x["b"] == y["b"]
            if not ok:
                d.append(f"event {x['event']}/{x['reason']} a,b: py={x['a']},{x['b']} cpp={y['a']},{y['b']}")
    for k in ("state_seq", "state_change_reasons", "posture_seq", "inhibit_seq", "fault_seq"):
        if py[k] != cpp[k]:
            d.append(f"{k}: py={py[k]} cpp={cpp[k]}")
    pf, cf = py["final"], cpp["final"]
    if pf and cf:
        for k in ("state", "posture", "motor_enable"):
            if pf[k] != cf[k]:
                d.append(f"final.{k}: py={pf[k]} cpp={cf[k]}")
        for k, tol in (("y_mm", 10), ("heading_cdeg", 150)):
            if abs(pf[k] - cf[k]) > tol:
                d.append(f"final.{k}: py={pf[k]} cpp={cf[k]}")
        if pf["posture_drift_x_mm"] != cf["posture_drift_x_mm"]:
            d.append(f"odometry during posture changes (known, issue I-3): py={pf['posture_drift_x_mm']} "
                     f"cpp={cf['posture_drift_x_mm']} mm")
        px, cx = pf["x_mm"] - pf["posture_drift_x_mm"], cf["x_mm"] - cf["posture_drift_x_mm"]
        if abs(px - cx) > 10:
            d.append(f"final.x_mm without posture drift: py={px} cpp={cx}")
    elif pf != cf:
        d.append(f"final: py={pf} cpp={cf}")
    for label in sorted(set(py["reactions"]) | set(cpp["reactions"])):
        a, b = py["reactions"].get(label, {}), cpp["reactions"].get(label, {})
        for k in sorted(set(a) | set(b)):
            if k.startswith(("STATE_CHANGE", "MOTION_END:SUPERSEDED", "FAULT_CLEARED")):
                continue          # covered by the sequences above
            if k not in a or k not in b:
                d.append(f"reaction {label}/{k}: py={a.get(k)} cpp={b.get(k)}")
            elif abs(a[k] - b[k]) > 25:
                d.append(f"reaction {label}/{k}: py={a[k]} ms cpp={b[k]} ms")
    d += deep_diff(py.get("obs"), cpp.get("obs"), "obs")
    return d


# Differences that are explained and recorded (REPORT.md, PROTOCOL_ISSUES.md). Each entry is
# (scenario or None for any, start of the difference text, tag). A difference that matches none is
# unexplained and makes the scenario DIFFER.
KNOWN = [
    (None, "odometry during posture changes", "I-3"),
    ("tcp_close_mid_move", "obs.after_reconnect.x_mm", "I-3"),
    ("body_none", "state_", "py-4"), ("body_wade", "state_", "py-4"), ("body_unknown", "state_", "py-4"),
    ("refusals_by_state", "state_", "py-4"),
    ("halt_mid_move", "state_change_reasons", "I-1"),
    (None, "event MOTION_END/INTENT_EXPIRED a,b", "I-6"),
    ("cliff_while_seated", "events:", "I-5"), ("cliff_while_seated", "reaction cliff/REFLEX:CLIFF", "I-5"),
    ("both_rows_cliff", "events:", "I-5"),
    (None, "event FAULT_RAISED/FAULT a,b", "I-7"),
    ("velocity_travel_cap", "event MOTION_END/TRAVEL_CAP", "I-4"),
    ("velocity_travel_cap", "final.x_mm without posture drift", "I-4"),
    ("velocity_travel_cap", "reaction run/MOTION_END:", "I-4"),
    ("turn_then_go", "reaction go/MOTION_END:DONE", "T-1"),
    ("tall_then_tuck", "reaction tall/seated_motor_off", "T-2"),
]


def classify(name: str, diffs: list[str]) -> tuple[str, list[str]]:
    tags, unknown = [], []
    for x in diffs:
        t = next((tag for sc, pre, tag in KNOWN if (sc is None or sc == name) and x.startswith(pre)), None)
        if t is None:
            unknown.append(x)
        elif t not in tags:
            tags.append(t)
    if unknown:
        return f"DIFFER ({len(unknown)} unexplained)", tags
    return ("agree" if not tags else "known: " + ", ".join(tags)), tags


def fmt_reactions(s):
    parts = []
    for label, rx in s["reactions"].items():
        keep = {k: v for k, v in rx.items() if not k.startswith("STATE_CHANGE")}
        parts.append(f"{label}: " + ", ".join(f"{k} {v}" for k, v in keep.items()))
    return "; ".join(parts)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--out", default=os.path.join(WORK, "diff"))
    args = ap.parse_args()
    if args.list:
        for n, sc in SCENARIOS.items():
            print(f"{n:36s} {sc['body']:8s} {sc['rows']}")
        return 0
    names = args.names or list(SCENARIOS)
    os.makedirs(args.out, exist_ok=True)
    results, rows, n_bad, n_exact = {}, [], 0, 0
    for name in names:
        for rep in range(args.repeat):
            py = await run_one("py", name)
            cpp = await run_one("cpp", name)
            diffs = compare(py, cpp)
            key = name if args.repeat == 1 else f"{name}#{rep + 1}"
            results[key] = {"rows": SCENARIOS[name]["rows"], "py": py, "cpp": cpp, "diffs": diffs}
            verdict, tags = classify(name, diffs)
            results[key]["verdict"] = verdict
            n_bad += verdict.startswith("DIFFER")
            n_exact += verdict == "agree"
            print(f"{key:40s} {verdict}  [py {py['wall_s']} s, cpp {cpp['wall_s']} s]", flush=True)
            for x in diffs:
                print(f"    - {x}", flush=True)
            rows.append(f"| {key} | {SCENARIOS[name]['rows']} | {fmt_reactions(py)} | {fmt_reactions(cpp)} | "
                        f"{verdict} | {'; '.join(diffs)[:600]} |")
    path = os.path.join(args.out, "results.json" if not args.names else "results-partial.json")
    with open(path, "w") as f:
        json.dump(results, f, indent=1, default=str)
    with open(os.path.join(args.out, "table.md" if not args.names else "table-partial.md"), "w") as f:
        f.write("| Scenario | Rows | Virtual (py) reactions, ms | C++ reactions, ms | Verdict | Differences |\n")
        f.write("|---|---|---|---|---|---|\n")
        f.write("\n".join(rows) + "\n")
    print(f"\n{n_exact} of {len(results)} agree exactly, {len(results) - n_bad - n_exact} differ only in known, "
          f"recorded ways, {n_bad} have unexplained differences; results in {path}")
    return 0 if n_bad == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
