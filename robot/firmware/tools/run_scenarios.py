#!/usr/bin/env python3
"""Runs the protocol's behaviour scenarios (vectors.json kind "scenario", PROTOCOL.md 16.1) against the
host build of the spine over TCP, exactly as vectors.json scenario_rules and scenario_setups say.

Each scenario gets a fresh risha_mcu_host process (so that one cannot disturb the next), a client
that sends HEARTBEAT every 50 ms once HELLO is answered OK, the setup steps, then the scenario steps
at their times. Every frame from the spine is time-stamped on arrival, relative to the scenario's
at_ms 0. Then the 'expect' items are checked in order and the 'counts' items are counted.

usage: run_scenarios.py --host PATH/risha_mcu_host [--protocol DIR] [--only NAME] [--repeat N] [--json OUT]
Exit status 0 only if every scenario passed.
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import threading
import time

ap = argparse.ArgumentParser()
ap.add_argument("--host", required=True, help="path of the risha_mcu_host binary")
ap.add_argument("--protocol", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "protocol"))
ap.add_argument("--only", default=None, help="run only scenarios whose name contains this")
ap.add_argument("--repeat", type=int, default=1)
ap.add_argument("--port", type=int, default=27300)
ap.add_argument("--json", default=None, help="write the results here")
ap.add_argument("--verbose", action="store_true")
args = ap.parse_args()
sys.path.insert(0, os.path.abspath(args.protocol))
import ref_codec as rc  # noqa: E402

V = json.load(open(os.path.join(args.protocol, "vectors.json")))
SCENARIOS = [v for v in V["vectors"] if v["kind"] == "scenario"]
DEFAULTS = [v for v in V["vectors"] if v["name"] == "sim_input_defaults"][0]["fields"]
DEFAULTS = {k: v for k, v in DEFAULTS.items() if k != "seq"}
PROTO = json.load(open(os.path.join(args.protocol, "messages.json")))["protocol"]  # HELLO with the catalogue's version
TICK_S = 0.005   # the host build's tick (PROTOCOL.md section 18: one tick every 5 ms of wall-clock time)


class Client:
    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=2)
        self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.reader = rc.FrameReader(direction="spine_to_brain")
        self.lock = threading.Lock()
        self.cmd_seq = 0
        self.stream_seq = 0
        self.rx = []  # (t_monotonic, name, fields)
        self.alive = True
        self.hb = False
        self.t0 = None
        threading.Thread(target=self._rx_loop, daemon=True).start()
        threading.Thread(target=self._hb_loop, daemon=True).start()

    def raw(self, b):
        with self.lock:
            self.s.sendall(b)

    def send(self, name, fields=None):
        retry = rc.MESSAGES_BY_NAME[name].get("retry", True)
        with self.lock:
            if retry:
                self.cmd_seq = (self.cmd_seq + 1) & 0xFF
                seq = self.cmd_seq
            else:
                seq = self.stream_seq
                self.stream_seq = (self.stream_seq + 1) & 0xFF
            f = dict(fields or {})
            f["seq"] = seq
            self.s.sendall(rc.encode(name, f))
            return seq

    def _rx_loop(self):
        while self.alive:
            try:
                data = self.s.recv(65536)
            except OSError:
                return
            if not data:
                return
            now = time.monotonic()
            for item in self.reader.feed(data):
                if not isinstance(item, Exception):
                    self.rx.append((now, item[0], item[1]))

    def _hb_loop(self):
        nxt = time.monotonic()
        while self.alive:
            if self.hb:
                try:
                    self.send("HEARTBEAT")
                except OSError:
                    return
            nxt += 0.05
            d = nxt - time.monotonic()
            if d > 0:
                time.sleep(d)
            else:
                nxt = time.monotonic()

    def wait(self, pred, timeout, start):
        end = time.monotonic() + timeout
        i = start
        while time.monotonic() < end:
            while i < len(self.rx):
                t, n, f = self.rx[i]
                i += 1
                if pred(n, f):
                    return t, n, f
            time.sleep(0.001)
        return None

    def cmd(self, name, fields=None, timeout=0.5):
        start = len(self.rx)
        s = self.send(name, fields)
        return self.wait(lambda n, f: f.get("seq") == s and n in ("ACK", "HELLO_ACK", "STATUS", "SAFETY_LIMITS",
                                                                 "MOTION_LIMITS", "JOINT_LIMITS"), timeout, start)

    def close(self):
        self.alive = False
        try:
            self.s.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.s.close()


def start_host(port):
    p = subprocess.Popen([args.host, "--port", str(port), "--body", "glide", "--quiet"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(400):
        try:
            c = Client(port)
            return p, c
        except OSError:
            time.sleep(0.005)
    p.kill()
    raise RuntimeError("host did not open its port")


def setup(c, kind):
    """Returns the monotonic time of at_ms 0, or None if the setup could not be reached (c.setup_why says why)."""
    c.t_setup = time.monotonic()

    def why(step, r=False):
        c.setup_why = step if r is False else "%s: %s" % (step, "no answer in 0.5 s" if not r else r[2])
        return None
    c.raw(b"\x00")
    if kind == "host_start":
        return time.monotonic()
    t_end = time.monotonic() + 3.0
    ok = False
    while time.monotonic() < t_end:  # I-8: repeat HELLO every hello_retry_ms while ERR_STATE
        r = c.cmd("HELLO", {"proto_major": PROTO["major"], "proto_minor": PROTO["minor"]}, 0.25)
        if r and r[1] == "HELLO_ACK" and r[2]["result"] == 0:
            ok = True
            break
        time.sleep(0.25 if r is None else max(0.0, 0.25 - 0.0))
    if not ok:
        return why("HELLO not answered OK in 3 s")
    c.hb = True
    r = c.cmd("SIM_INPUT", DEFAULTS)
    if not r or r[2]["result"] != 0:
        return why("SIM_INPUT", r)
    if kind == "seated":
        return r[0]
    # standing
    r = c.cmd("LEASE", {"mask": 0xC0, "lease_ms": 2000})
    if not r or r[2]["result"] != 0:
        return why("LEASE", r)
    start = len(c.rx)
    r = c.cmd("POSTURE", {"pose": 1, "flags": 0, "ttl_ms": 250})
    if not r or r[2]["result"] != 0:
        return why("POSTURE STAND", r)
    done = None
    t_end = time.monotonic() + 3.0
    while time.monotonic() < t_end and not done:
        done = c.wait(lambda n, f: n == "EVENT" and f["event"] == 1 and f["reason"] == 1 and f["a"] == 1, 0.1, start)
        if not done:
            c.send("RENEW", {"mask": 0xC0, "ttl_ms": 250})
    if not done:
        ends = [(round((t - c.t_setup) * 1000), f["reason"]) for (t, n, f) in c.rx[start:] if n == "EVENT" and f["event"] == 1]
        return why("stand not finished in 3 s (MOTION_END ms after setup start, reason: %s; last posture %s)" % (
            ends, next((f["posture"] for (t, n, f) in reversed(c.rx) if n == "STATE"), None)))
    r = c.cmd("HALT", {"mask": 0xFF})
    if not r or r[2]["result"] != 0:
        return why("HALT", r)
    # protocol 2.1 scenario_setups "standing": then wait 250 ms (longer than wheel_start_settle_ms); at_ms 0 is
    # the end of that wait
    t0 = r[0] + 0.25
    while time.monotonic() < t0:
        time.sleep(min(0.01, max(0.0, t0 - time.monotonic())))
    return t0


def expand_steps(steps):
    out = []
    for s in steps:
        if "every_ms" in s:
            t = s["from_ms"]
            while t <= s["until_ms"]:
                out.append((t, s["send"], s.get("fields", {})))
                t += s["every_ms"]
        else:
            out.append((s["at_ms"], s["send"], s.get("fields", {})))
    out.sort(key=lambda x: x[0])
    return out


def field(f, key):
    if "[" in key:
        name, idx = key[:-1].split("[")
        return f[name][int(idx)]
    return f[key]


def matches(f, m):
    for k, want in m.items():
        got = field(f, k)
        if isinstance(want, dict):
            if "bits_set" in want:
                if (got & want["bits_set"]) != want["bits_set"]:
                    return False
            else:
                if not (want["min"] <= got <= want["max"]):
                    return False
        elif got != want:
            return False
    return True


def run_one(sc, port):
    p, c = start_host(port)
    try:
        t0 = setup(c, sc["setup"])
        if t0 is None:
            return {"name": sc["name"], "result": "not run", "why": "setup not reached: " + getattr(c, "setup_why", "?")}
        if sc["setup"] != "host_start":
            # at_ms 0 is half a tick after the setup's last answer (review I-14 hunt). That answer left the spine
            # at one of its 5 ms ticks, so steps sent at whole multiples of 5 ms after it arrive just as a tick
            # is due: a tick a few tenths of a millisecond late then takes a command that a tick on time misses,
            # and every later time of that scenario moves by one tick (scn_b_planned_stop_ramp failed 13 of 20
            # loaded runs: HALT taken at 1000.1 instead of 1004.9, MOTION_END 195 ms later at 1194.9-1195.0,
            # window from 1195). Starting half a tick later puts every step mid-tick, 2.5 ms from either edge.
            t0 += TICK_S / 2
        mark = len(c.rx)
        # frames that arrived in the setup's last instants but after t0 belong to the scenario
        while mark > 0 and c.rx[mark - 1][0] >= t0:
            mark -= 1
        steps = expand_steps(sc["steps"])
        horizon = 0
        for e in sc["expect"] + sc.get("counts", []):
            horizon = max(horizon, e["window_ms"][1])
        horizon = max(horizon, steps[-1][0] if steps else 0) + 150
        for at, name, fields in steps:
            d = t0 + at / 1000.0 - time.monotonic()
            if d > 0.002:
                time.sleep(d - 0.0015)
            while time.monotonic() < t0 + at / 1000.0:
                pass
            c.send(name, fields)
        d = t0 + horizon / 1000.0 - time.monotonic()
        if d > 0:
            time.sleep(d)
        frames = [((t - t0) * 1000.0, n, f) for (t, n, f) in c.rx[mark:]]
    finally:
        c.close()
        p.terminate()
        try:
            p.wait(2)
        except subprocess.TimeoutExpired:
            p.kill()
    fails = []
    pos = 0
    for i, e in enumerate(sc["expect"]):
        lo, hi = e["window_ms"]
        if e.get("all"):
            inwin = [(t, n, f) for (t, n, f) in frames if n == e["message"] and lo <= t <= hi]
            bad = [x for x in inwin if not matches(x[2], e["match"])]
            if not inwin or bad:
                fails.append("expect %d (%s all in %s): %d frames, %d not matching%s" % (
                    i, e["message"], e["window_ms"], len(inwin), len(bad),
                    (", first bad at %.1f ms: %s" % (bad[0][0], {k: field(bad[0][2], k) for k in e["match"]})) if bad else ""))
            continue
        hit = None
        for j in range(pos, len(frames)):
            t, n, f = frames[j]
            if n == e["message"] and lo <= t <= hi and matches(f, e["match"]):
                hit = j
                break
        if hit is None:
            near = [(round(t, 1), {k: field(f, k) for k in e["match"] if k in f or "[" in k})
                    for (t, n, f) in frames if n == e["message"] and lo - 50 <= t <= hi + 50][:6]
            fails.append("expect %d %s %s in %s not met; nearby: %s" % (i, e["message"], e["match"], e["window_ms"], near))
        else:
            pos = hit + 1
    for i, cnt in enumerate(sc.get("counts", [])):
        lo, hi = cnt["window_ms"]
        k = sum(1 for (t, n, f) in frames if n == cnt["message"] and lo <= t <= hi and matches(f, cnt["match"]))
        if k != cnt["count"]:
            fails.append("count %d %s %s in %s: %d, want %d" % (i, cnt["message"], cnt["match"], cnt["window_ms"], k, cnt["count"]))
    res = {"name": sc["name"], "result": "passed" if not fails else "failed", "fails": fails}
    if args.verbose and fails:
        # client arrival time (ms from at_ms 0) and, for EVENT, the spine's own clock t_ms; for ACK, t_ms of the
        # last STATE that arrived with or before it (the spine sends frames only at its 5 ms ticks), so a failure
        # can be read on the spine's clock as well as on the client's (review I-14 hunt)
        def st_before(i):
            for k in range(i, -1, -1):
                if frames[k][1] == "STATE":
                    return frames[k][2]["t_ms"]
            return None
        evs = [(round(t, 1), f["event"], f["reason"], f["mask"], f["a"], f["b"], "t_ms", f["t_ms"])
               for (t, n, f) in frames if n == "EVENT"]
        acks = [(round(t, 1), f["cmd_id"], f["result"], f["detail"], "state_t_ms", st_before(i))
                for i, (t, n, f) in enumerate(frames) if n == "ACK"]
        res["t0_state_t_ms"] = st_before(0) if frames else None
        res["events"] = evs[:40]
        res["acks"] = acks[:40]
    return res


results = []
port = args.port
for rep in range(args.repeat):
    for sc in SCENARIOS:
        if args.only and args.only not in sc["name"]:
            continue
        port += 1
        r = run_one(sc, port)
        r["repeat"] = rep
        results.append(r)
        print("%-48s %s" % (sc["name"], r["result"]))
        if r["result"] == "not run":
            print("    " + r["why"])
        for f in r.get("fails", []):
            print("    " + f)
        if args.verbose and r["result"] == "failed":
            print("    events:", r.get("events"))
            print("    acks:", r.get("acks"))
        sys.stdout.flush()
passed = sum(1 for r in results if r["result"] == "passed")
print("%d of %d scenario runs passed" % (passed, len(results)))
if args.json:
    json.dump(results, open(args.json, "w"), indent=1)
sys.exit(0 if passed == len(results) else 1)
