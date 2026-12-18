#!/usr/bin/env python3
"""End-to-end smoke test of risha_mcu_host over TCP, using the protocol package's reference codec.

Plays a minimal brain: HELLO, heartbeats every 50 ms, LEASE, POSTURE STAND, WHEEL_MOVE 200 mm with
RENEW every 100 ms (speed and turn rate read from the protocol package's limits.json, never typed here), waits for MOTION_END, then stops the heartbeat and checks that the spine sat the
robot by itself (reconnect, HELLO, GET_STATUS). Exits 0 on success.

usage: host_smoke.py [--port N] [--protocol DIR]
"""
import argparse
import os
import socket
import sys
import threading
import time

ap = argparse.ArgumentParser()
ap.add_argument("--port", type=int, default=27182)
ap.add_argument("--protocol", default=os.path.join(os.path.dirname(__file__), "..", "..", "protocol"))
args = ap.parse_args()
sys.path.insert(0, os.path.abspath(args.protocol))
import ref_codec as rc  # noqa: E402
import json  # noqa: E402

with open(os.path.join(args.protocol, "limits.json")) as _f:
    LIM = json.load(_f)
with open(os.path.join(args.protocol, "messages.json")) as _f:
    PROTO = json.load(_f)["protocol"]
SPEED = LIM["motion"]["wheel_speed_fwd_mm_s"]   # the cap without floor confirmation (spec wheels.speed_m_s)
YAW = LIM["motion"]["yaw_rate_dps"]             # the spin cap (spec wheels.yaw_rate_deg_s)


class Link:
    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=2)
        self.reader = rc.FrameReader(direction="spine_to_brain")
        self.seq = 0
        self.lock = threading.Lock()
        self.rx = []
        self.mark = 0  # wait() without start= looks only at frames received after the last set_mark()
        self.hb = False
        self.alive = True
        threading.Thread(target=self._rx_loop, daemon=True).start()
        threading.Thread(target=self._hb_loop, daemon=True).start()

    def send(self, name, fields=None):
        with self.lock:
            self.seq = (self.seq + 1) & 0xFF
            f = dict(fields or {})
            f["seq"] = self.seq
            self.s.sendall(rc.encode(name, f))
            return self.seq

    def _rx_loop(self):
        while self.alive:
            try:
                data = self.s.recv(4096)
            except OSError:
                return
            if not data:
                return
            for item in self.reader.feed(data):
                if not isinstance(item, Exception):
                    self.rx.append((time.monotonic(), item))

    def _hb_loop(self):
        while self.alive:
            if self.hb:
                try:
                    self.send("HEARTBEAT")
                except OSError:
                    return
            time.sleep(0.05)

    def wait(self, pred, timeout=2.0, start=None):
        end = time.monotonic() + timeout
        i = self.mark if start is None else start
        while time.monotonic() < end:
            while i < len(self.rx):
                _, (name, f) = self.rx[i]
                i += 1
                if pred(name, f):
                    return name, f
            time.sleep(0.005)
        return None

    def cmd(self, name, fields=None, timeout=0.5):
        start = len(self.rx)
        s = self.send(name, fields)
        return self.wait(lambda n, f: f.get("seq") == s and n in ("ACK", "HELLO_ACK", "STATUS", "SAFETY_LIMITS"), timeout, start)

    def set_mark(self):
        self.mark = len(self.rx)

    def close(self):
        self.alive = False
        self.s.shutdown(socket.SHUT_RDWR)  # wakes the receive thread so the host sees the close
        self.s.close()
        time.sleep(0.05)


def check(cond, what):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        sys.exit(1)


L = Link(args.port)
t0 = time.monotonic()
while True:  # I-8: the host build boots for 300 ms; HELLO is answered ERR_STATE until then
    r = L.cmd("HELLO", {"proto_major": PROTO["major"], "proto_minor": PROTO["minor"]})
    if (r is not None and r[1]["result"] == 0) or time.monotonic() - t0 > 3:
        break
    time.sleep(0.25)
check(r is not None and r[1]["result"] == 0, "HELLO %d.%d answered OK" % (PROTO["major"], PROTO["minor"]))
print("     limits_crc32 0x%08X, body_type %d" % (r[1]["limits_crc32"], r[1]["body_type"]))
L.hb = True
r = L.cmd("GET_SAFETY_LIMITS")
check(r is not None and r[0] == "SAFETY_LIMITS", "GET_SAFETY_LIMITS answered")
r = L.cmd("LEASE", {"mask": 0xC0, "lease_ms": 2000})
check(r and r[1]["result"] == 0, "LEASE OK")
L.set_mark()
r = L.cmd("POSTURE", {"pose": 1, "flags": 0, "ttl_ms": 250})
check(r and r[1]["result"] == 0, "POSTURE STAND accepted")
t0 = time.monotonic()
stand = None
while time.monotonic() - t0 < 3 and not stand:
    L.send("RENEW", {"mask": 0xC0, "ttl_ms": 250})
    stand = L.wait(lambda n, f: n == "EVENT" and f["event"] == 1 and f["a"] == 1, 0.1)
check(stand is not None, "MOTION_END after stand (%.2f s)" % (time.monotonic() - t0))
r = L.cmd("LEASE", {"mask": 0xC0, "lease_ms": 2000})  # the first lease would run out mid-move
L.set_mark()
r = L.cmd("WHEEL_MOVE", {"distance_mm": 200, "turn_cdeg": 0, "speed_mm_s": SPEED, "yaw_rate_dps": YAW, "flags": 0, "ttl_ms": 250})
check(r and r[1]["result"] == 0, "WHEEL_MOVE 200 mm at %d mm/s accepted" % SPEED)
t0 = time.monotonic()
done = None
while time.monotonic() - t0 < 5 and not done:
    L.send("RENEW", {"mask": 0xC0, "ttl_ms": 250})
    done = L.wait(lambda n, f: n == "EVENT" and f["event"] == 1 and f["mask"] & 0x80, 0.1)
check(done is not None and done[1]["reason"] == 1 and abs(done[1]["a"] - 200) <= 2,
      "WHEEL_MOVE ended DONE, a = %s mm (%s)" % (done[1]["a"] if done else None, done))
states = [f for _, (n, f) in L.rx if n == "STATE"]
check(len(states) > 50, "STATE telemetry streaming (%d frames)" % len(states))
# the brain goes silent: no heartbeats
L.set_mark()
L.hb = False
lost = L.wait(lambda n, f: n == "EVENT" and f["event"] == 8, 1.0)
check(lost is not None, "EVENT LINK_LOST after heartbeats stopped")
time.sleep(1.6)
L.close()
L2 = Link(args.port)
r = L2.cmd("HELLO", {"proto_major": PROTO["major"], "proto_minor": PROTO["minor"]})
check(r and r[1]["result"] == 0, "reconnect and HELLO")
L2.hb = True
r = L2.cmd("GET_STATUS")
check(r and r[0] == "STATUS" and r[1]["posture"] == 0, "spine sat the robot by itself (posture %s)" % (r[1]["posture"] if r else None))
L2.close()
print("host smoke test passed")
