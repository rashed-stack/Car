"""Drives a VirtualMCU directly, tick by tick, with no event loop (fast, deterministic)."""
from risha_brain.link import codec
from risha_brain.virtual_mcu import VirtualMCU
from risha_brain.virtual_mcu.core import EV, HW, PO, POSE, RE, RES, ST

RESN = {v: k for k, v in RES.items()}
N1, N2, H1, H2, H3, T1, HIPS, WHEELS = (1 << i for i in range(8))
NECK_HEAD = 0x1F


class H:
    def __init__(self, hello=True, **kw):
        self.m = VirtualMCU(**kw)
        self.r = codec.FrameReader(codec.SPINE_TO_BRAIN)
        self.seq = 0
        self.sseq = 0
        self.frames = []
        self.hb = True
        self._hb_at = 0
        self.m.run(self.m.boot_ms + 10)
        if hello:
            assert self.hello()[1]["result"] == 0

    # ---- plumbing
    def pump(self):
        new = [x for x in self.r.feed(self.m.take_output())]
        self.frames += new
        return new

    def raw(self, data: bytes):
        self.m.feed(data)
        return self.pump()

    def cmd(self, name, seq=None, strict=True, **f):
        """Send one command and return (response name, fields)."""
        msg = codec.MESSAGES_BY_NAME[name]
        if seq is None:
            if msg["retry"]:
                self.seq = (self.seq + 1) & 0xFF
                seq = self.seq
            else:
                self.sseq = (self.sseq + 1) & 0xFF
                seq = self.sseq
        new = self.raw(codec.encode(name, dict(f, seq=seq), strict=strict))
        resp = [x for x in new if not isinstance(x, codec.ProtocolError)
                and x[0] in ("ACK", "HELLO_ACK", "STATUS", "JOINT_LIMITS", "MOTION_LIMITS", "SAFETY_LIMITS",
                             "LIMITS_EXT")]
        return resp[-1] if resp else None

    def ack(self, name, **f):
        """Send a command and return (result name, detail)."""
        r = self.cmd(name, **f)
        assert r is not None and r[0] == "ACK", r
        return RESN[r[1]["result"]], r[1]["detail"]

    def ok(self, name, **f):
        res = self.ack(name, **f)
        assert res[0] in ("OK", "OK_CLAMPED"), (name, res)
        return res

    def hello(self, major=codec.PROTO_MAJOR, minor=codec.PROTO_MINOR):
        # revision C: the spine refuses a minor below limits.json link.proto_minor_min (protocol 2.1)
        return self.cmd("HELLO", proto_major=major, proto_minor=minor)

    def status(self):
        return self.cmd("GET_STATUS")[1]

    def run(self, ms, renew=0, lease=0):
        """Advance ms. Heartbeats every 50 ms while self.hb; RENEW every 100 ms for `renew` and
        LEASE every 1000 ms for `lease` (what bodyd's local behaviour does)."""
        steps = int(round(ms / self.m.tick_ms))
        for _ in range(steps):
            now = self.m.now
            if self.hb and self.m.link_up and now >= self._hb_at:
                self.m.feed(codec.encode("HEARTBEAT", {"seq": 0}))
                self._hb_at = now + 50
            if renew and now % 100 == 0:
                self.m.feed(codec.encode("RENEW", {"seq": 0, "mask": renew, "ttl_ms": 250}))
            if lease and now % 1000 == 0:
                self.m.feed(codec.encode("LEASE", {"seq": 200 + (now // 1000) % 50, "mask": lease, "lease_ms": 2000}))
            self.m.tick()
        return self.pump()

    def run_until(self, cond, limit_ms=30000, **kw):
        t0 = self.m.now
        while not cond():
            assert self.m.now - t0 < limit_ms, "condition not reached"
            self.run(self.m.tick_ms, **kw)
        return self.m.now - t0

    # ---- shortcuts
    def lease(self, mask, ms=2000):
        return self.ok("LEASE", mask=mask, lease_ms=ms)

    def posture(self, pose, flags=0):
        mask = HW if pose in ("STAND", "TALL") else NECK_HEAD if pose == "TUCK" else 0
        if mask:
            self.lease(mask)
        n = len(self.m.event_log)               # before the command: a change that is already done ends in it
        self.ok("POSTURE", pose=POSE[pose], flags=flags, ttl_ms=250)
        self.run_until(lambda: any(e["name"] == "MOTION_END" and e["cmd_id"] == 0x13
                                   for e in self.m.event_log[n:]), renew=HW | NECK_HEAD, lease=mask)
        return self.m.event_log[-1] if self.m.event_log[-1]["name"] == "MOTION_END" else self.ends()[-1]

    def stand(self, pose="STAND"):
        self.posture(pose)
        assert self.m.posture == PO[pose], self.m.posture
        self.lease(HW)

    def joint_move(self, targets: dict, duration_ms=0, ttl=250, flags=0, lease=True):
        mask = sum(1 << j for j in targets)
        if lease:
            self.lease(mask)
        t = [0] * 6
        for j, v in targets.items():
            t[j] = v
        return self.ack("JOINT_MOVE", mask=mask, flags=flags, duration_ms=duration_ms, ttl_ms=ttl, target_cdeg=t)

    def wheel_move(self, distance=0, turn=0, speed=None, yaw=None, flags=0, ttl=250):
        # revision C: the level forward cap is read from limits.json (150 mm/s; revision B quoted 200)
        speed = self.m.M["wheel_speed_fwd_mm_s"] if speed is None else speed
        yaw = self.m.M["yaw_rate_dps"] if yaw is None else yaw
        return self.ack("WHEEL_MOVE", distance_mm=distance, turn_cdeg=turn, speed_mm_s=speed,
                        yaw_rate_dps=yaw, flags=flags, ttl_ms=ttl)

    def sim(self, **kw):
        """SIM_INPUT over the wire: only the named inputs change."""
        f = self.m.sim.as_fields()
        for k, v in kw.items():
            if k == "bits":
                k, v = "inputs", sum(1 << codec.BITFIELDS["sim_inputs"][n] for n in v)
            f[k] = v
        r = self.cmd("SIM_INPUT", **f)
        assert r[1]["result"] == 0, r
        return r

    def events(self, name=None, since=0):
        return [e for e in self.m.event_log[since:] if name is None or e["name"] == name]

    def ends(self, since=0):
        return self.events("MOTION_END", since)

    def reason(self, e):
        return {v: k for k, v in RE.items()}[e["reason"]]

    def state(self):
        return {v: k for k, v in ST.items()}[self.m.state]

    def posture_name(self):
        return {v: k for k, v in PO.items()}[self.m.posture]
