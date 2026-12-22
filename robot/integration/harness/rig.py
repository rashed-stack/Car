"""Shared test rig: start a controller (the C++ host build or the Python virtual controller) as a
separate process on a free TCP port, and talk to it with a small raw client that records every frame.

Both controllers run in their own process in real time, so neither shares an event loop with the
client that drives it.
"""
from __future__ import annotations

import asyncio
import os
import select
import signal
import socket
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
ROBOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BRAIN = os.path.join(ROBOT, "brain")
FIRMWARE = os.path.join(ROBOT, "firmware")
if BRAIN not in sys.path:
    sys.path.insert(0, BRAIN)

from risha_brain.link import codec  # noqa: E402
from risha_brain.link.codec import BITFIELDS, CONSTANTS, ENUMS  # noqa: E402

def private_dir(path: str) -> str:
    """Create `path` (mode 0700) if needed and refuse it unless it is a real directory owned by this user
    that no one else can write (review S22): the rig executes risha_mcu_host from here."""
    os.makedirs(path, mode=0o700, exist_ok=True)
    st = os.lstat(path)
    import stat as _stat
    if not _stat.S_ISDIR(st.st_mode):
        raise RuntimeError(f"{path} is not a directory")
    if st.st_uid != os.getuid():
        raise RuntimeError(f"{path} belongs to another user (uid {st.st_uid}); set RISHA_WORK to a directory of your own")
    if st.st_mode & 0o022:
        raise RuntimeError(f"{path} can be written by other users (mode {st.st_mode & 0o777:o}); "
                           f"chmod 700 it or set RISHA_WORK")
    return path


def default_work() -> str:
    """Build output and logs: RISHA_INTEGRATION_WORK, else RISHA_WORK, else a private folder in this user's
    cache (XDG_CACHE_HOME or ~/.cache), never a fixed path shared with other users or sessions (review S22)."""
    w = os.environ.get("RISHA_INTEGRATION_WORK") or os.environ.get("RISHA_WORK")
    if not w:
        cache = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
        w = os.path.join(cache, "risha-integration")
    return w


WORK = default_work()
HOST_BIN = os.environ.get("RISHA_MCU_HOST", os.path.join(WORK, "build", "risha_mcu_host"))

ENUM_NAMES = {t: {v: k for k, v in e.items()} for t, e in ENUMS.items()}
N_CLIFF = len(BITFIELDS["cliff_sensors"])      # revision C: six cliff sensors (bow, stern, side pairs)


def bits(table: str, value: int) -> list[str]:
    names = {v: k for k, v in BITFIELDS[table].items()}
    return [names.get(i, f"BIT{i}") for i in range(32) if (value >> i) & 1]   # inhibit is u32 in protocol 2.0


def mask(table: str, names) -> int:
    return sum(1 << BITFIELDS[table][n] for n in names)


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


@dataclass
class Controller:
    kind: str            # "cpp" or "py"
    port: int
    proc: subprocess.Popen
    log_path: str

    @property
    def url(self) -> str:
        return f"tcp://127.0.0.1:{self.port}"

    def alive(self) -> bool:
        return self.proc.poll() is None

    def stop(self):
        if self.proc.poll() is None:
            self.proc.send_signal(signal.SIGTERM)
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(5)

    def log(self) -> str:
        try:
            with open(self.log_path) as f:
                return f.read()
        except OSError:
            return ""


def start_controller(kind: str, body: str = "glide", *, speed: int = 1, dev_jumper: bool = False,
                     extra: list[str] | None = None, timeout: float = 10.0) -> Controller:
    """Start one controller process on a free port and wait until it listens."""
    private_dir(WORK)
    os.makedirs(os.path.join(WORK, "logs"), mode=0o700, exist_ok=True)
    port = free_port()
    if kind == "cpp":
        if HOST_BIN == os.path.join(WORK, "build", "risha_mcu_host"):
            private_dir(os.path.join(WORK, "build"))       # the binary we execute sits in a folder only we can write
        if not os.path.exists(HOST_BIN):
            raise RuntimeError(f"{HOST_BIN} not built; run integration/run_all.sh or set RISHA_MCU_HOST")
        cmd = [HOST_BIN, "--port", str(port), "--body", body]
        if speed != 1:
            cmd += ["--speed", str(speed)]
    elif kind == "py":
        if speed != 1:
            raise ValueError("the virtual controller runs in real time only")
        cmd = [sys.executable, "-m", "risha_brain.virtual_mcu", "--port", str(port), "--body", body]
    else:
        raise ValueError(kind)
    if dev_jumper:
        cmd.append("--dev-jumper")
    cmd += extra or []
    log_path = os.path.join(WORK, "logs", f"{kind}-{port}.log")
    logf = open(log_path, "w")
    env = dict(os.environ, PYTHONPATH=BRAIN + os.pathsep + os.environ.get("PYTHONPATH", ""),
               PYTHONUNBUFFERED="1")
    proc = subprocess.Popen(cmd, stdout=logf, stderr=subprocess.STDOUT, cwd=BRAIN, env=env)
    logf.close()
    c = Controller(kind, port, proc, log_path)
    t_end = time.monotonic() + timeout
    while time.monotonic() < t_end:
        if "listening" in c.log():
            return c
        if proc.poll() is not None:
            break
        time.sleep(0.02)
    c.stop()
    raise RuntimeError(f"{kind} controller did not start: {c.log()}")


# --------------------------------------------------------------------------- raw client

@dataclass
class Rec:
    t: float               # wall time since the client connected, s
    name: str
    f: dict


@dataclass
class RawClient:
    """A deliberately small brain: its own heartbeat, its own sequence counters, no retries, no
    reconnect. Everything received is kept in `frames` with its arrival time."""
    port: int
    frames: list = field(default_factory=list)
    marks: list = field(default_factory=list)       # (t, label, last STATE t_ms) set by mark()
    acks: list = field(default_factory=list)        # (t, command, result name, detail)
    rx_errors: int = 0
    sensor_marks: set = field(default_factory=set)  # labels of marks taken just before a cliff/depth SIM_INPUT

    async def open(self):
        self._r, self._w = await asyncio.open_connection("127.0.0.1", self.port)
        sock = self._w.get_extra_info("socket")
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.t0 = time.monotonic()
        self._reader = codec.FrameReader(codec.SPINE_TO_BRAIN)
        self._cmd_seq = 0
        self._stream_seq = 0
        self._waiters: list = []
        self._hb_task = None              # round 7 (decision 20): the heartbeat thread (was an asyncio task)
        self._hb_stop = None
        # the transport's socket object has no send(); a second descriptor of the same connection is written to
        self._sock = socket.socket(fileno=os.dup(sock.fileno()))
        self._wlock = threading.RLock()   # every write and the sequence counters, shared with the heartbeat thread
        self.closed = False
        self.last_state = None
        self._rx_task = asyncio.get_running_loop().create_task(self._rx())
        return self

    def now(self) -> float:
        return time.monotonic() - self.t0

    async def _rx(self):
        try:
            while True:
                data = await self._r.read(4096)
                if not data:
                    break
                t = self.now()
                for item in self._reader.feed(data):
                    if isinstance(item, codec.ProtocolError):
                        self.rx_errors += 1
                        continue
                    name, f = item
                    self.frames.append(Rec(t, name, f))
                    if name == "STATE":
                        self.last_state = f
                    for w in list(self._waiters):
                        pred, fut = w
                        if not fut.done() and pred(name, f):
                            fut.set_result((name, f))
                            self._waiters.remove(w)
        except (ConnectionError, asyncio.CancelledError):
            pass
        self.closed = True

    def write(self, data: bytes):
        """Round 7 (decision 20): every write goes straight to the socket under one lock, so the heartbeat thread
        and the event loop never interleave bytes of two frames; the asyncio writer is not used for writing."""
        view = memoryview(data)
        with self._wlock:
            while view:
                try:
                    n = self._sock.send(view)
                    view = view[n:]
                except BlockingIOError:
                    select.select([], [self._sock], [], 0.05)

    async def wait_for(self, pred, timeout: float):
        fut = asyncio.get_running_loop().create_future()
        w = (pred, fut)
        self._waiters.append(w)
        try:
            return await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            if w in self._waiters:
                self._waiters.remove(w)
            return None

    # ---- commands

    def next_seq(self, stream: bool = False) -> int:
        with self._wlock:
            if stream:
                self._stream_seq = (self._stream_seq + 1) & 0xFF
                return self._stream_seq
            self._cmd_seq = (self._cmd_seq + 1) & 0xFF
            return self._cmd_seq

    async def send(self, name: str, timeout: float = 0.2, seq: int | None = None, quiet: bool = False, **fields):
        """Send one command; return (response name, fields) or None. Records ACKs."""
        msg = codec.MESSAGES_BY_NAME[name]
        stream = not msg.get("retry", True)
        if seq is None:
            seq = self.next_seq(stream)
        fields["seq"] = seq
        want = msg.get("response")
        mid = msg["id"]

        def pred(n, f):
            if f.get("seq") != seq:
                return False
            if n == "ACK":
                return f["cmd_id"] == mid
            return n == want

        fut = asyncio.get_running_loop().create_task(self.wait_for(pred, timeout))
        await asyncio.sleep(0)
        self.write(codec.encode(name, fields, strict=False))
        r = await fut
        if quiet:
            return r
        if r is not None and r[0] == "ACK":
            self.acks.append((round(self.now(), 3), name, ENUM_NAMES["result"][r[1]["result"]], r[1]["detail"]))
        elif r is None and want is not None:
            self.acks.append((round(self.now(), 3), name, "NO_RESPONSE", 0))
        return r

    async def cmd(self, name: str, quiet: bool = False, **fields) -> tuple[str, int]:
        r = await self.send(name, quiet=quiet, **fields)
        if r is None:
            return ("NO_RESPONSE", 0)
        if r[0] == "ACK":
            return (ENUM_NAMES["result"][r[1]["result"]], r[1]["detail"])
        return (r[0], r[1].get("result", 0))

    async def hello(self, major: int = codec.PROTO_MAJOR, minor: int = codec.PROTO_MINOR, heartbeat: bool = True):
        """0x00, then HELLO every 250 ms until HELLO_ACK (an ACK ERR_STATE means BOOT: try again)."""
        self.write(b"\x00")
        self.hello_tries = 0
        r = None
        for _ in range(40):
            self.hello_tries += 1
            r = await self.send("HELLO", proto_major=major, proto_minor=minor, timeout=0.25, quiet=True)
            if r is not None and r[0] == "HELLO_ACK":
                break
            if r is not None:
                await asyncio.sleep(0.25)
        if r is None or r[0] != "HELLO_ACK":
            return None
        if r and r[1]["result"] == 0 and heartbeat:
            self.start_heartbeat()
        return r[1] if r else None

    def start_heartbeat(self):
        """Round 7 (decision 20): the heartbeat runs on its own thread with its own clock, so a stalled event loop
        (a busy test machine running the client's other work) no longer delays it. The period and the frame are the
        protocol's; nothing about the controller changes."""
        if self._hb_task is None or not self._hb_task.is_alive():
            self._hb_stop = threading.Event()
            self._hb_task = threading.Thread(target=self._hb, args=(self._hb_stop,), name="rig-heartbeat",
                                             daemon=True)
            self._hb_task.start()

    def stop_heartbeat(self):
        """Stops the heartbeat; when it returns, no further heartbeat is sent (the thread has ended)."""
        if self._hb_task is not None:
            self._hb_stop.set()
            self._hb_task.join(timeout=1.0)
            self._hb_task = None

    def _hb(self, stop: threading.Event):
        period = CONSTANTS["heartbeat_period_ms"] / 1000.0
        nxt = time.monotonic()
        last = None
        while not self.closed and not stop.is_set():
            now = time.monotonic()
            if last is not None:     # the client's own worst gap: a stalled test machine, not the controller
                self.hb_gap_max_ms = max(getattr(self, "hb_gap_max_ms", 0.0), (now - last) * 1000.0)
            last = now
            try:
                with self._wlock:
                    if stop.is_set():
                        break
                    self.write(codec.encode("HEARTBEAT", {"seq": self.next_seq(True)}))
                    self.last_hb = (self.now(), self.last_state["t_ms"] if self.last_state else None)
            except OSError:
                break
            nxt += period
            stop.wait(max(0.0, nxt - time.monotonic()))

    async def sim(self, bits_=(), **kw):
        f = {"inputs": mask("sim_inputs", bits_), "cliff_mm": [0] * N_CLIFF,
             "depth_floor_mm": CONSTANTS["sim_default_depth_floor_mm"],
             "battery_mV": CONSTANTS["sim_default_battery_mV"],
             "battery_pct": CONSTANTS["sim_default_battery_pct"],
             "servo_temp_C": CONSTANTS["sim_default_servo_temp_C"], "pitch_err_cdeg": 0, "roll_err_cdeg": 0,
             "stalled": 0, "cliff_stale": 0}          # revision C (Q24): stall and stale bits, all clear
        f.update(kw)
        if any(f["cliff_mm"]) or f["depth_floor_mm"] != CONSTANTS["sim_default_depth_floor_mm"]:
            # a cliff or depth stimulus: the mark just before it times a reaction to a sensor reading,
            # the only kind PROTOCOL_ISSUES I-11 can delay by one 10 ms sample (review I-6)
            if self.marks and self.now() - self.marks[-1][0] < 0.05:
                self.sensor_marks.add(self.marks[-1][1])
        return await self.cmd("SIM_INPUT", **f)

    def mark_last_heartbeat(self, label: str):
        """Note a heartbeat stop at the time the LAST heartbeat was sent (wall time and the controller's
        clock then). The link-loss timer runs from that heartbeat (11.1), so a mark taken when the
        heartbeat task is cancelled would add the client's own heartbeat phase (0 to 50 ms)."""
        wall, st = getattr(self, "last_hb", (self.now(), None))
        self.marks.append((wall, label, st))

    def mark(self, label: str):
        """Note a stimulus: wall time and the controller's clock (last STATE t_ms)."""
        st = self.last_state["t_ms"] if self.last_state else None
        self.marks.append((self.now(), label, st))

    async def close(self):
        self.stop_heartbeat()
        try:
            self._w.close()
            await self._w.wait_closed()
        except (ConnectionError, OSError):
            pass
        try:
            self._sock.close()            # round 7: the second descriptor of the connection
        except OSError:
            pass
        await asyncio.sleep(0.05)
        self._rx_task.cancel()

    # ---- views

    def states(self) -> list[dict]:
        return [r.f for r in self.frames if r.name == "STATE"]

    def events(self) -> list[Rec]:
        return [r for r in self.frames if r.name == "EVENT"]
