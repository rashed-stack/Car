"""The heartbeat helper process (review re-check: a 101 ms heartbeat gap and a spine link-lost report).

The spec's jitter rule (safety_limits.brain_heartbeat) keeps heartbeat gaps under 80 ms and names the remedy
when the brain pauses: "the heartbeat moves to a real-time helper thread or native process". A thread in the
brain's own interpreter still waits for the interpreter lock, which a garbage collection or one long C call
holds for as long as it runs; a separate process does not. This is that process: small, with its own
interpreter, it only sends HEARTBEAT frames on the link's device while the brain's event loop keeps checking
in. Link (link.py) starts it when the transport opens and stops it when the transport closes.

Shared state is a 256-byte memory file (memfd) both processes map. Every write to the device, from either
process, holds one lock, so frames never interleave, and the stream counter that numbers HEARTBEAT, RENEW and
WHEEL_VELOCITY (PROTOCOL.md 6.1) lives in the shared file and is only changed under the lock.

The lock is a process-shared POSIX mutex with priority inheritance, kept in the shared file (`DevLock`). The
helper runs in the real-time class and the brain does not, so with an ordinary lock a brain process that is
put aside by the scheduler while it holds the lock (for the microseconds of one write) would keep the helper
waiting until the brain runs again: in the 10-minute stress run at load average 32 that gave 7 gaps of 80 to
232 ms. With priority inheritance the brain is raised to the helper's priority while the helper waits, so it
finishes its write at once. It is also "robust": if the brain dies holding it, the helper gets it. Where the
C library cannot provide it, a record lock (fcntl.lockf) is used instead (offset 80 says which).

Layout (little-endian):
  0  d  loop_beat      time.monotonic() of the brain loop's last check-in (brain writes; written and read
                       only under the lock, CHECK-MIND round 4)
  8  B  stream_seq     the stream counter (under the lock)
  9  B  enabled        1: send heartbeats. The brain sets it at link up and clears it at link down; the
                       helper clears it itself when the check-in is older than stall_limit_s or a write fails
  10 B  quit           the brain asks the helper to end
  11 B  ready          the helper is running
  12 I  watchdog_stops times the helper stopped because the loop did not check in
  16 d  last_hb        time.monotonic() of the last heartbeat sent
  24 d  max_gap_ms     largest gap between two heartbeats of one series
  32 I  late           gaps of heartbeat_gap_max_ms or more
  36 I  sent           heartbeats sent
  40 I  write_errors   writes that failed (the helper then clears enabled)
  44 I  gen            the brain adds one for each new link: a new heartbeat series
  48 d  stall_limit_s
  56 d  period_s
  64 B  sched          how the helper runs: 2 real-time (SCHED_FIFO), 1 raised priority (nice -10), 0 ordinary
  72 d  lock_wait_ms   the longest the helper waited for the lock
  80 B  lock_kind      1 priority-inheritance mutex, 0 record lock
  81 B  mem_locked     1 when the helper's memory is locked in RAM (mlockall), so a page fault cannot stall it
  84 I  late_n         how many entries of the late-gap ring were written (diagnosis)
  88 d  stop_age_s     at the last watchdog stop: how old the loop's check-in was (diagnosis)
  96 d  stop_at        at the last watchdog stop or write error: time.monotonic() (diagnosis)
  104 I stop_errno     at the last write error: the error number, 0 for a write blocked for 20 ms (diagnosis)
  128    the mutex (pthread_mutex_t, at most 64 bytes)
  192 4 x (d, d)       ring of the last four gaps of period + 15 ms or more: time.monotonic() when the
                       heartbeat was sent, gap in ms (diagnosis)

Priority: the helper asks for the real-time scheduling class (SCHED_FIFO, priority 10), as the spec's rule says
("real-time helper"), so that a busy computer does not delay it either. It sleeps between heartbeats and every
write gives up after 20 ms, so it cannot hold a processor. Without the right to do that it tries a raised
priority, then runs as an ordinary process.
"""
from __future__ import annotations

import fcntl
import mmap
import os
import select
import struct
import sys
import time

SIZE = 256
OFF_SCHED, OFF_LOCKWAIT, OFF_LOCKKIND, OFF_MUTEX = 64, 72, 80, 128
OFF_MLOCK, OFF_LATE_N, OFF_LATE_RING, LATE_RING_N = 81, 84, 192, 4
OFF_STOP_AGE, OFF_STOP_AT, OFF_STOP_ERRNO = 88, 96, 104


class DevLock:
    """The lock around every device write, shared by the brain and the helper (see the module text)."""

    _libc = None

    def __init__(self, mm, shm_fd: int, create: bool):
        import ctypes
        self.mm, self.fd, self.pi, self._ref = mm, shm_fd, False, None
        try:
            if DevLock._libc is None:
                DevLock._libc = ctypes.CDLL("libc.so.6", use_errno=True)
            libc = DevLock._libc
            ref = ctypes.c_char.from_buffer(mm, OFF_MUTEX)
            addr = ctypes.addressof(ref)
            if create:
                attr = ctypes.create_string_buffer(64)
                ok = (libc.pthread_mutexattr_init(attr) == 0
                      and libc.pthread_mutexattr_setpshared(attr, 1) == 0          # PTHREAD_PROCESS_SHARED
                      and libc.pthread_mutexattr_setprotocol(attr, 1) == 0         # PTHREAD_PRIO_INHERIT
                      and libc.pthread_mutexattr_setrobust(attr, 1) == 0           # PTHREAD_MUTEX_ROBUST
                      and libc.pthread_mutex_init(ctypes.c_void_p(addr), attr) == 0)
                mm[OFF_LOCKKIND] = 1 if ok else 0
            if mm[OFF_LOCKKIND] == 1:
                self.pi, self._ref, self._addr = True, ref, ctypes.c_void_p(addr)
            else:
                del ref
        except (OSError, AttributeError, TypeError):
            if create:
                mm[OFF_LOCKKIND] = 0

    def __enter__(self):
        if self.pi:
            r = DevLock._libc.pthread_mutex_lock(self._addr)
            if r == 130:                                   # EOWNERDEAD: the other process died holding it
                DevLock._libc.pthread_mutex_consistent(self._addr)
            elif r != 0:
                raise OSError(r, "device lock")
        else:
            fcntl.lockf(self.fd, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        if self.pi:
            DevLock._libc.pthread_mutex_unlock(self._addr)
        else:
            fcntl.lockf(self.fd, fcntl.LOCK_UN)

    def release_buffer(self):
        """Drop the reference into the mapping (mmap.close refuses while one is held)."""
        self._ref = None
        self.pi = False
OFF_BEAT, OFF_SEQ, OFF_EN, OFF_QUIT, OFF_READY, OFF_WD = 0, 8, 9, 10, 11, 12
OFF_LAST, OFF_MAXGAP, OFF_LATE, OFF_SENT, OFF_WERR, OFF_GEN, OFF_STALL, OFF_PERIOD = 16, 24, 32, 36, 40, 44, 48, 56


def fd_write(fd: int, data, timeout_s: float = 0.02):
    mv = memoryview(data)
    end = time.monotonic() + timeout_s
    while mv:
        try:
            n = os.write(fd, mv)
            mv = mv[n:]
        except BlockingIOError:
            left = end - time.monotonic()
            if left <= 0:
                raise ConnectionError("write blocked for %.0f ms" % (timeout_s * 1000)) from None
            select.select([], [fd], [], left)


def raise_priority() -> int:
    try:
        os.sched_setscheduler(0, os.SCHED_FIFO, os.sched_param(10))
        return 2
    except (OSError, AttributeError):
        pass
    try:
        os.setpriority(os.PRIO_PROCESS, 0, -10)
        return 1
    except OSError:
        return 0


def lock_memory() -> int:
    """mlockall(MCL_CURRENT | MCL_FUTURE): 1 if the helper's pages are now kept in RAM, 0 if not allowed."""
    try:
        import ctypes
        return 1 if ctypes.CDLL("libc.so.6", use_errno=True).mlockall(1 | 2) == 0 else 0
    except (OSError, AttributeError):
        return 0


def late_gaps(mm) -> list:
    """The late-gap ring, oldest first: [(monotonic time, gap ms), ...]."""
    n = struct.unpack_from("<I", mm, OFF_LATE_N)[0]
    out = []
    for i in range(max(0, n - LATE_RING_N), n):
        out.append(struct.unpack_from("<dd", mm, OFF_LATE_RING + 16 * (i % LATE_RING_N)))
    return out


def main(argv) -> int:
    dev_fd, shm_fd, brain_root, gap_max_ms = int(argv[0]), int(argv[1]), argv[2], float(argv[3])
    sys.path.insert(0, brain_root)
    from risha_brain.link import codec                         # noqa: PLC0415 - only the frame encoder
    frames = [codec.encode("HEARTBEAT", {"seq": s}) for s in range(256)]
    mm = mmap.mmap(shm_fd, SIZE)
    mm[OFF_SCHED] = raise_priority()
    mm[OFF_MLOCK] = lock_memory()
    lock = DevLock(mm, shm_fd, create=False)
    ppid = os.getppid()
    period = struct.unpack_from("<d", mm, OFF_PERIOD)[0]
    mm[OFF_READY] = 1
    gen_seen = -1
    last = None
    nxt = time.monotonic() + period
    while True:
        delay = nxt - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        now = time.monotonic()
        nxt = max(nxt + period, now)                            # never burst to catch up
        if mm[OFF_QUIT] or os.getppid() != ppid:                 # asked to end, or the brain process is gone
            break
        gen = struct.unpack_from("<I", mm, OFF_GEN)[0]
        if gen != gen_seen:
            gen_seen, last = gen, None
        if not mm[OFF_EN]:
            last = None
            continue
        stall = struct.unpack_from("<d", mm, OFF_STALL)[0]
        w0 = time.monotonic()
        with lock:
            waited = (time.monotonic() - w0) * 1000.0
            if waited > struct.unpack_from("<d", mm, OFF_LOCKWAIT)[0]:
                struct.pack_into("<d", mm, OFF_LOCKWAIT, waited)
            if not mm[OFF_EN] or struct.unpack_from("<I", mm, OFF_GEN)[0] != gen_seen:
                continue                                         # stopped while waiting for the lock
            # CHECK-MIND round 4: the check-in time is read under the lock the brain writes it under (Link._check_in);
            # read without it, a write half done (struct.pack_into zero-fills first) read as 0.0 and stopped the
            # heartbeat with "had not checked in for <uptime> ms". The age is taken now, after any wait for the lock.
            beat = struct.unpack_from("<d", mm, OFF_BEAT)[0]
            now = time.monotonic()
            if now - beat > stall:                               # the brain's loop is stuck or dead
                mm[OFF_EN] = 0
                struct.pack_into("<I", mm, OFF_WD, struct.unpack_from("<I", mm, OFF_WD)[0] + 1)
                struct.pack_into("<dd", mm, OFF_STOP_AGE, now - beat, now)
                continue
            seq = (mm[OFF_SEQ] + 1) & 0xFF
            mm[OFF_SEQ] = seq
            try:
                fd_write(dev_fd, frames[seq])
            except (ConnectionError, OSError) as e:
                mm[OFF_EN] = 0
                struct.pack_into("<d", mm, OFF_STOP_AT, time.monotonic())
                struct.pack_into("<I", mm, OFF_STOP_ERRNO, getattr(e, "errno", None) or 0)
                struct.pack_into("<I", mm, OFF_WERR, struct.unpack_from("<I", mm, OFF_WERR)[0] + 1)
                continue
            t = time.monotonic()
        if last is not None:
            gap = (t - last) * 1000.0
            if gap > struct.unpack_from("<d", mm, OFF_MAXGAP)[0]:
                struct.pack_into("<d", mm, OFF_MAXGAP, gap)
            if gap >= gap_max_ms:
                struct.pack_into("<I", mm, OFF_LATE, struct.unpack_from("<I", mm, OFF_LATE)[0] + 1)
            if gap >= period * 1000.0 + 15.0:                    # 65 ms at the 50 ms period: worth a record
                n = struct.unpack_from("<I", mm, OFF_LATE_N)[0]
                struct.pack_into("<dd", mm, OFF_LATE_RING + 16 * (n % LATE_RING_N), t, gap)
                struct.pack_into("<I", mm, OFF_LATE_N, n + 1)
        last = t
        struct.pack_into("<d", mm, OFF_LAST, t)
        struct.pack_into("<I", mm, OFF_SENT, struct.unpack_from("<I", mm, OFF_SENT)[0] + 1)
    mm[OFF_READY] = 0
    lock.release_buffer()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
