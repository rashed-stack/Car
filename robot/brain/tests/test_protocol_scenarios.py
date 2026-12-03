"""The 21 behaviour scenarios of protocol/vectors.json (PROTOCOL.md 16.1, rulings I-1 to I-8 and the
revision B rules) against the VirtualMCU, run in process on a simulated clock.

The rules are those of vectors.json 'scenario_rules': the client sends HEARTBEAT every 50 ms from
HELLO_ACK OK, sends each step at its at_ms, and judges the frames by the time they come out. Here the
clock is the controller's own (5 ms ticks), so the run is exact and repeatable; the same scenarios
also run against the TCP server with firmware/tools/run_scenarios.py (see VERIFICATION.md).
"""
import pytest

from risha_brain.link import codec
from risha_brain.paths import load_limits, load_vectors
from risha_brain.virtual_mcu import VirtualMCU

VEC = load_vectors()
SCENARIOS = [v for v in VEC["vectors"] if v["kind"] == "scenario"]
DEFAULTS = next(v for v in VEC["vectors"] if v["name"] == "sim_input_defaults")["fields"]
HOST_BOOT_MS = load_limits()["link"]["host_boot_ms"]


class Client:
    def __init__(self, setup: str):
        self.m = VirtualMCU("glide", boot_ms=HOST_BOOT_MS, thermal_time_scale=0.0)
        self.r = codec.FrameReader(codec.SPINE_TO_BRAIN)
        self.seq = 0
        self.hb_from = None
        self.base = 0
        self.frames = []               # (client ms, name, fields)
        self.m.feed(b"\x00")
        if setup == "host_start":
            return
        while not self.m.boot_done:
            self.tick()
        got = self.send("HELLO", proto_major=codec.PROTO_MAJOR, proto_minor=codec.PROTO_MINOR)
        assert got[0] == "HELLO_ACK" and got[1]["result"] == 0, got
        self.hb_from = self.m.now
        assert self.send("SIM_INPUT", **DEFAULTS)[1]["result"] == 0
        if setup == "standing":
            assert self.send("LEASE", mask=0xC0, lease_ms=2000)[1]["result"] == 0
            assert self.send("POSTURE", pose=1, flags=0, ttl_ms=250)[1]["result"] == 0
            n = len(self.frames)
            t0 = self.m.now
            while not any(f[1] == "EVENT" and f[2]["event"] == 1 and f[2]["cmd_id"] == 0x13
                          for f in self.frames[n:]):
                if (self.m.now - t0) % 100 == 0 and self.m.now > t0:
                    self.send("RENEW", mask=0xC0, ttl_ms=250)
                self.tick()
            end = [f for f in self.frames[n:] if f[1] == "EVENT" and f[2]["event"] == 1][-1][2]
            assert (end["reason"], end["a"]) == (1, 1), end
            assert self.send("HALT", mask=0xFF)[1]["result"] == 0
        else:
            assert setup == "seated", setup
        self.base = self.m.now
        self.frames = []

    @property
    def at(self) -> int:
        return self.m.now - self.base

    def _pump(self):
        for item in self.r.feed(self.m.take_output()):
            assert not isinstance(item, codec.ProtocolError), item
            self.frames.append((self.at, item[0], item[1]))

    def send(self, name, **fields):
        if codec.MESSAGES_BY_NAME[name]["retry"]:
            self.seq = (self.seq + 1) & 0xFF
        n = len(self.frames)
        self.m.feed(codec.encode(name, dict(fields, seq=self.seq)))
        self._pump()
        resp = [f for f in self.frames[n:] if f[1] in ("ACK", "HELLO_ACK", "STATUS", "SAFETY_LIMITS")]
        return (resp[0][1], resp[0][2]) if resp else None

    def tick(self):
        if self.hb_from is not None and self.m.link_up and (self.m.now - self.hb_from) % 50 == 0:
            self.m.feed(codec.encode("HEARTBEAT", {"seq": 0}))
        self.m.tick()
        self._pump()


def _steps(v):
    out = []
    for s in v["steps"]:
        if "every_ms" in s:
            t = s["from_ms"]
            while t <= s["until_ms"]:
                out.append((t, s["send"], s["fields"]))
                t += s["every_ms"]
        else:
            out.append((s["at_ms"], s["send"], s["fields"]))
    return sorted(out, key=lambda x: x[0])          # stable: same-time steps keep their order


def _value(fields, key):
    if "[" in key:
        name, i = key[:-1].split("[")
        return fields[name][int(i)]
    return fields[key]


def _matches(fields, match) -> bool:
    for k, want in match.items():
        got = _value(fields, k)
        if isinstance(want, dict):
            if "bits_set" in want:
                if got & want["bits_set"] != want["bits_set"]:
                    return False
            elif not want["min"] <= got <= want["max"]:
                return False
        elif got != want:
            return False
    return True


def run_scenario(v) -> list[str]:
    """Runs one scenario; returns the problems found (empty = passed)."""
    c = Client(v["setup"])
    if v["setup"] == "host_start":
        c.hb_from = None
    steps = _steps(v)
    end = max([e["window_ms"][1] for e in v["expect"]] + [e["window_ms"][1] for e in v["counts"]]
              + [s[0] for s in steps]) + 20
    i = 0
    while c.at <= end:
        while i < len(steps) and steps[i][0] <= c.at:
            _, name, fields = steps[i]
            got = c.send(name, **fields)
            if name == "HELLO" and got and got[0] == "HELLO_ACK" and got[1]["result"] == 0:
                c.hb_from = c.m.now
            i += 1
        c.tick()
    problems = []
    pos = 0
    for k, e in enumerate(v["expect"]):
        lo, hi = e["window_ms"]
        inside = [(n, f) for n, f in enumerate(c.frames) if f[1] == e["message"] and lo <= f[0] <= hi]
        if e.get("all"):
            bad = [f for _, f in inside if not _matches(f[2], e["match"])]
            if not inside or bad:
                problems.append("expect %d (%s all in %s): %s" % (k, e["message"], e["window_ms"],
                                                                   bad[:1] or "no frame"))
            continue
        hit = next(((n, f) for n, f in inside if n >= pos and _matches(f[2], e["match"])), None)
        if hit is None:
            near = [(f[0], {x: f[2].get(x) for x in ("event", "reason", "mask", "cmd_id", "a", "b", "result",
                                                       "detail") if x in f[2]}) for _, f in inside][:6]
            problems.append("expect %d %s %s in %s not met; saw %s" % (k, e["message"], e["match"],
                                                                       e["window_ms"], near))
        else:
            pos = hit[0] + 1
    for k, e in enumerate(v["counts"]):
        lo, hi = e["window_ms"]
        n = sum(1 for f in c.frames if f[1] == e["message"] and lo <= f[0] <= hi and _matches(f[2], e["match"]))
        if n != e["count"]:
            problems.append("count %d %s %s in %s: %d, want %d" % (k, e["message"], e["match"], e["window_ms"],
                                                                   n, e["count"]))
    return problems


def test_there_are_21_scenarios():
    assert len(SCENARIOS) == VEC["counts"]["scenario"] == 21


@pytest.mark.parametrize("v", [pytest.param(v, id=v["name"]) for v in SCENARIOS])
def test_scenario(v):
    assert run_scenario(v) == []
