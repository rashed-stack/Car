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
- final joint positions (review B25): within the larger of 1 deg and two 5 ms ticks of travel at the
  joint's speed cap (H1 3 deg, hips 1 deg); NA (unpowered) exact; a joint still moving on either side
  when the script ended is not compared.

Rules checked on each side on its own (a fault common to both sides would otherwise look like
agreement): wheel brake 8.1, acceleration 8.5, wheel speed and yaw caps, every joint's speed cap R2
(peak speed between two STATE frames, limits.json speed_cap_dps + 5 % + 2 cdeg rounding; review I-5,
B25), STATE period state_period_ms and SENSORS period sensors_period_ms (S16), and each scenario's own
`checks`.

Common mode (review I-5): both controllers, and these per-side checks, take every figure from the same
protocol/limits.json, and the test client and the virtual controller share the brain's codec. A wrong
limit, or a codec fault shared by both, cannot show up as a difference here. The protocol's own tests
(pinned checksum, vectors) and the firmware's ctest guard those, and tools/cross_check.py compares the
figures the C++ build carries outside the checksum with limits.json (review P-09).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from harness.rig import CONSTANTS, WORK, RawClient, start_controller  # noqa: E402
from harness.scen import summarize  # noqa: E402
from scenarios import SCENARIOS  # noqa: E402

WHEEL_CMDS = (0x14, 0x15)
HB_PERIOD = CONSTANTS["heartbeat_period_ms"]
_LIM = json.load(open(os.path.join(HERE, "..", "..", "protocol", "limits.json")))["motion"]
BRAKE_MM_S2 = _LIM["wheel_brake_mm_s2"]                 # 2000
TOP_MM_S = _LIM["wheel_speed_fwd_confirmed_mm_s"]       # 180 (revision C)
YAW_DPS = _LIM["yaw_rate_dps"]                          # 50 (revision C)
ACCEL_MM_S2 = _LIM["wheel_accel_mm_s2"]                 # 600
_JOINTS = json.load(open(os.path.join(HERE, "..", "..", "protocol", "limits.json")))["joints"]
JOINT_CAP_DPS = dict(zip(("N1", "N2", "H1", "H2", "H3", "T1", "HL", "HR"), (j["speed_cap_dps"] for j in _JOINTS)))
# A joint stopped mid-move (by the envelope guard or a reflex) stops where it was when the stimulus
# landed; the stimulus lands on each side with up to two 5 ms ticks of real-time jitter, so the final
# positions may differ by two ticks of travel at the joint's cap (H1: 300 deg/s x 10 ms = 3 deg).
JOINT_TOL_CDEG = [int(j["speed_cap_dps"] * 100 * 2 * CONSTANTS["loop_period_ms"] / 1000) for j in _JOINTS]
STATE_PERIOD_MS = CONSTANTS["state_period_ms"]          # 10
SENSORS_PERIOD_MS = CONSTANTS["sensors_period_ms"]      # 100
LOOP_MS = CONSTANTS["loop_period_ms"]                   # 5: a period may be one loop tick off
NA = 32767
CLIENT_GAP_MAX_MS = 80                                  # protocol B2: the brain keeps gaps under 80 ms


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
    s["client_hb_gap_max_ms"] = round(getattr(c, "hb_gap_max_ms", 0.0))
    s["error"] = err
    s["wall_s"] = round(time.monotonic() - t0, 2)
    s["hello_tries"] = getattr(c, "hello_tries", None)
    return s


TICK_MS = STATE_PERIOD_MS          # "within one tick" (spec host_build_telemetry): the finest step either side reports


def _num_close(a, b, key=""):
    if key.endswith("_tick_ms"):
        return abs(a - b) <= TICK_MS   # both ends on the controller's own clock (scenarios_revc.py)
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
            elif x["event"] == "LINK_LOST" and x["reason"] == "BRAIN_ALIVE_LINE":
                # a = age of the last HEARTBEAT when the line went low: the phase of the client's own
                # 50 ms heartbeat, not controller behaviour. Each side must be inside one period.
                ok = all(0 <= z["a"] <= HB_PERIOD + 10 for z in (x, y))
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
        # I-3 is decided (PROTOCOL.md 8.1 and 19): the wheel motion of a posture change is not odometry.
        # The "drift" sum still picks up the last few mm of a brake that overlaps the start of a reflex
        # sit (STATE posture TRANSITION, wheels under 30 mm/s), so up to 5 mm is allowed on each side.
        for side, f in (("py", pf), ("cpp", cf)):
            if abs(f["posture_drift_x_mm"]) > 5:
                d.append(f"odometry moved during a posture change (breaks the I-3 ruling): {side}="
                         f"{f['posture_drift_x_mm']} mm")
        if abs(pf["x_mm"] - cf["x_mm"]) > 10:
            d.append(f"final.x_mm: py={pf['x_mm']} cpp={cf['x_mm']}")
        settled = list(zip(pf.get("joints_settled") or [], cf.get("joints_settled") or []))
        for i, (a, b) in enumerate(zip(pf.get("joints_cdeg") or [], cf.get("joints_cdeg") or [])):
            if i < len(settled) and not all(settled[i]):
                continue                    # still moving on a side when the script ended: timing, not behaviour
            tol = max(100, JOINT_TOL_CDEG[i]) if i < len(JOINT_TOL_CDEG) else 100
            if (a == NA) != (b == NA) or abs(a - b) > tol:
                d.append(f"final.joints_cdeg[{i}]: py={a} cpp={b}")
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
    # Rules from PROTOCOL.md checked on each side on its own (a rule broken on both sides would
    # otherwise look like agreement):
    for side, s in (("py", py), ("cpp", cpp)):
        w = s.get("wheel_rates") or {}
        if w.get("max_slowing_mm_s2", 0) > BRAKE_MM_S2:
            d.append(f"protocol 8.1 brake rule broken on {side}: a wheel slowed at {w['max_slowing_mm_s2']} mm/s2 "
                     f"(limit {BRAKE_MM_S2}) at t_ms {w.get('at_t_ms')}")
        if w.get("max_speedup_mm_s2", 0) > ACCEL_MM_S2:
            d.append(f"protocol 8.5 acceleration rule broken on {side}: a wheel sped up at "
                     f"{w['max_speedup_mm_s2']} mm/s2 (limit {ACCEL_MM_S2})")
        if w.get("peak_v_mm_s", 0) > TOP_MM_S or w.get("peak_yaw_dps", 0) > YAW_DPS + 0.005:
            d.append(f"protocol 9 speed caps broken on {side}: {w.get('peak_v_mm_s')} mm/s, {w.get('peak_yaw_dps')} deg/s")
        jr = (s.get("joint_rates") or {}).get("peak_dps") or {}
        for j, v in jr.items():
            cap = JOINT_CAP_DPS.get(j)
            if cap and v > cap * 1.05:
                d.append(f"protocol R2 joint speed cap broken on {side}: {j} at {v} deg/s (cap {cap}) at t_ms "
                         f"{s['joint_rates']['at_t_ms'][j]}")
        for key, want in (("state_period_ms", STATE_PERIOD_MS), ("sensors_period_ms", SENSORS_PERIOD_MS)):
            got = s.get(key)
            if got is not None and abs(got - want) > LOOP_MS:
                d.append(f"protocol S16 telemetry period broken on {side}: {key} {got} (wanted {want})")
        for name, ok in ((s.get("obs") or {}).get("checks") or {}).items():
            if not ok:
                d.append(f"protocol check failed on {side}: {name}")
    po = {k: v for k, v in (py.get("obs") or {}).items() if k != "checks"} if py.get("obs") else py.get("obs")
    co = {k: v for k, v in (cpp.get("obs") or {}).items() if k != "checks"} if cpp.get("obs") else cpp.get("obs")
    d += deep_diff(po, co, "obs")
    return d


# Differences that are explained and recorded (REPORT.md, PROTOCOL_ISSUES.md). Each entry is
# (scenario or None for any, start of the difference text, tag). A difference that matches none is
# unexplained and makes the scenario DIFFER.
KNOWN: list = [
    # Revision B: PROTOCOL.md section 19 decided I-1 to I-8; both controllers now follow the rulings
    # and the 44 revision A scenarios agree without any entry here. py-4 was fixed by the brain
    # builder. T-1 (turn end) and T-2 (tuck timing) no longer cross the tolerances. An entry is added
    # here only with a reason PROTOCOL.md allows, and is listed in REPORT.md.
    #
    # I-11 (PROTOCOL_ISSUES.md): section 18 does not say in which tick a SIM_INPUT takes effect. The
    # virtual controller applies it on receipt, the C++ host build in the tick after it is read, and
    # both sample cliff and depth readings only every 10 ms. So a sensor stimulus can be seen one
    # 10 ms sample later on one side, and a reaction time measured from STATE frames (10 ms apart)
    # can then differ by up to 25 + 10 = 35 ms. Only that window is accepted, and it is reported as
    # "known: I-11", never as agreement.
    #
    # Review I-6: the entry used to apply to any reaction in any scenario, and a link-loss timing
    # fault (+30 ms) was reported as "known: I-11". It now applies only to the reaction timed from a
    # mark taken just before a cliff or depth SIM_INPUT (rig.RawClient.sensor_marks, on both sides),
    # never to a LINK_LOST reaction.
    #
    # 2026-12-04 (review/mind/FIXES-leftovers-brain.md item c): the virtual controller now reads a SIM_INPUT's
    # cliff and depth values from the tick after the one that handled it, as the C++ host build does, so both
    # sample the same 10 ms instant. The I-11 entry is gone; a gap over 25 ms is now unexplained. (Measured
    # after the change: 33 of 33 sensor-scenario runs agree, largest reaction gap 20 ms.) _i11_applies and
    # _reaction_gap stay for the record and for test_review_fixes.
    # Q2 was listed here (servo_bus_silent, C++ motors off 300 ms later) until 2026-12-04, when the brain's
    # virtual controller took over the firmware's measured-hips rule (SIT_ARRIVE_MARGIN_MS = 300 ms,
    # review/mind/FIXES-leftovers-brain.md item c). The entry is gone: any difference there is now
    # unexplained.
]


def _signed_gap(text: str) -> float:
    m = re.search(r"py=(-?\d+) ms cpp=(-?\d+) ms", text)
    return int(m.group(2)) - int(m.group(1)) if m else float("nan")


def _i11_applies(text: str, ctx: dict) -> bool:
    m = re.match(r"reaction ([^/]+)/(\S+):", text)
    if not m:
        return False
    label, key = m.group(1), m.group(2)
    return label in ctx.get("sensor_marks", ()) and not key.startswith("LINK_LOST")


def _reaction_gap(text: str) -> float:
    m = re.search(r"py=(-?\d+) ms cpp=(-?\d+) ms", text)
    return abs(int(m.group(1)) - int(m.group(2))) if m else float("inf")


def classify(name: str, diffs: list[str], ctx: dict | None = None) -> tuple[str, list[str]]:
    """ctx: {"sensor_marks": labels marked before a sensor stimulus on BOTH sides}."""
    ctx = ctx or {}
    tags, unknown = [], []
    for x in diffs:
        t = next((k[2] for k in KNOWN if (k[0] is None or k[0] == name) and x.startswith(k[1])
                  and (len(k) < 4 or k[3](x, ctx))), None)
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
            retried = None
            gaps = []                       # round 7 (decision 20): each attempt's client gap, printed
            for attempt in range(2):
                py = await run_one("py", name)
                cpp = await run_one("cpp", name)
                diffs = compare(py, cpp)
                gap = max(py["client_hb_gap_max_ms"], cpp["client_hb_gap_max_ms"])
                gaps.append(gap)
                # The brain's own rule (protocol B2) keeps heartbeat gaps under 80 ms. If this test
                # client broke it (the test machine stalled), the run says nothing about the
                # controllers: run it once more and say so.
                if gap < CLIENT_GAP_MAX_MS or attempt == 1:
                    break
                retried = f"retried: test client heartbeat gap {gap} ms in the first run"
                print(f"{name}: {retried}", flush=True)
            key = name if args.repeat == 1 else f"{name}#{rep + 1}"
            results[key] = {"rows": SCENARIOS[name]["rows"], "py": py, "cpp": cpp, "diffs": diffs,
                            "retried": retried, "client_gaps_ms": gaps}
            ctx = {"sensor_marks": set(py.get("sensor_marks") or ()) & set(cpp.get("sensor_marks") or ())}
            verdict, tags = classify(name, diffs, ctx)
            if gaps[-1] >= CLIENT_GAP_MAX_MS:
                # round 7 (decision 20): every attempt broke the brain's 80 ms rule on the test client's side; the
                # run says nothing about the controllers, so it is neither an agreement nor a pass
                verdict = f"INCONCLUSIVE: test client heartbeat gaps {gaps} ms (limit {CLIENT_GAP_MAX_MS} ms)"
                n_bad += 1
            results[key]["verdict"] = verdict
            n_bad += verdict.startswith("DIFFER")
            n_exact += verdict == "agree"
            print(f"{key:40s} {verdict}  [py {py['wall_s']} s, cpp {cpp['wall_s']} s, client gaps {gaps} ms]",
                  flush=True)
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
    n_inc = sum(r["verdict"].startswith("INCONCLUSIVE") for r in results.values())
    print(f"\n{n_exact} of {len(results)} agree exactly, {len(results) - n_bad - n_exact} differ only in known, "
          f"recorded ways, {n_bad - n_inc} have unexplained differences, {n_inc} inconclusive (test client "
          f"heartbeat); results in {path}")
    return 0 if n_bad == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
