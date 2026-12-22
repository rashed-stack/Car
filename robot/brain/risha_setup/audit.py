"""setupd's own audit log (design 2.12, CH-26), stamped with the wall clock of the injected Clock.

Two files, both written through the brain's AuditLog class (same line format, mode 0600, retention, tidy):
- `setup/audit_pairing.jsonl`, THE PAIRING RECORD the spec promises the owner (`attempts_logged`): every pairing
  attempt and failure, every unlock, presence action and phone change (PAIRING_KINDS). It is never rotated by the
  lines of other kinds, and an unpaired device cannot push its lines out within the retention days (review S1A-01,
  2026-12-22): it rotates only at 16 MB with 3 old copies kept, and the kinds an unpaired device can repeat
  (ATTEMPT_KINDS) stop being written line by line once the current file holds 4 MB (they are then counted, one
  summary line per kind per minute).
- `setup/audit.jsonl`: everything else (refused requests, link and store events, start and stop), rotated as the
  brain's own log (1,000,000 bytes, 3 old copies).
Kinds an unpaired device can send again and again (THROTTLED_KINDS: a refused request, a refused start, a code sent
with no live code, a used code sent again) are written in full at most THROTTLE_FULL times per address and kind per
minute, and for at most THROTTLE_PEERS addresses a minute; the rest are counted and written as one `audit_summary`
line per address and kind when the minute ends (a count, and for refused requests the count per check), so every
refusal is still accounted for.

Never written: a code, a credential, a token, a key, a Wi-Fi password, a memory text. Callers pass only ids,
counts, reasons and addresses; `record` refuses a field whose name says it is a secret (a guard, tested).
Lines that must come before a store write (pair_ok before the phone store, design 1.5) go through `record_sync`,
which fsyncs the file and has a fault point for the power-cut tests. Appends never follow a symbolic link
(O_NOFOLLOW) and write only to a regular file (review S1A-11)."""
from __future__ import annotations

import datetime as _dt
import json
import logging
import os
import stat
from pathlib import Path

from risha_brain.policy import AuditLog

log = logging.getLogger(__name__)

PAIRING_KINDS = frozenset((
    "pair_start", "pair_hold", "pair_code_shown", "pair_code_wrong", "pair_no_code", "pair_used_code",
    "pair_lockout", "pair_lockout_end", "pair_ok", "pair_approved", "pair_refused", "pair_pending_dropped",
    "pair_two_devices", "pair_tag_wrong", "pair_window", "pair_window_end", "pair_attempt_ended", "peer_limit",
    "phone_renamed", "phone_removed", "phones_signed_out", "session_lapsed", "lapse_at_start", "unlock", "lock",
    "lock_refused", "unlock_ended", "holder_change", "presence_asked", "presence_ok", "presence_dropped",
    "idle_fingerprint", "pair_finish_refused"))
GENERAL_KINDS = frozenset((
    "setup_start", "setup_stop", "clock_set_back", "request_refused", "answer_sent", "link_up", "link_down",
    "store_fallback", "store_damaged", "clock_jump", "name_conflict", "file_mode_fixed", "link_event_refused"))
KINDS = PAIRING_KINDS | GENERAL_KINDS | {"audit_summary"}
THROTTLED_KINDS = frozenset(("request_refused", "peer_limit", "pair_no_code", "pair_two_devices"))
ATTEMPT_KINDS = frozenset(("pair_start", "pair_attempt_ended", "peer_limit", "pair_no_code", "pair_two_devices"))
SECRET_FIELDS = frozenset(("code", "credential", "cred", "cookie", "token", "key", "password", "secret"))
AUDIT_DAYS_DEFAULT = 30
THROTTLE_WINDOW_S = 60.0
THROTTLE_FULL = 3              # full lines per address and kind per minute
THROTTLE_PEERS = 16            # addresses a minute that get full lines; the rest are counted as "others"
PAIRING_MAX_BYTES = 16_000_000
PAIRING_KEEP = 3
ATTEMPT_CAP_BYTES = 4_000_000  # past this, attempt kinds are only counted (one summary per kind per minute)


def open_append_nofollow(path, mode: int = 0o600) -> int:
    """Open a line file for appending without following a symbolic link; refuse anything but a regular file.
    A file that does not end with a line end gets one first (the brain's open_append rule, M301)."""
    fd = os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise OSError(f"not a regular file: {Path(path).name}")
        if st.st_size and os.pread(fd, 1, st.st_size - 1) != b"\n":
            os.write(fd, b"\n")
    except OSError:
        os.close(fd)
        raise
    return fd


class _LineLog(AuditLog):
    """The brain's AuditLog (line format, rotation, retention tidy), with appends that never follow a link."""

    write_failures = 0

    def record(self, kind: str, **fields) -> dict:
        entry = {"ts": _dt.datetime.fromtimestamp(self._clock(), _dt.timezone.utc).isoformat(timespec="milliseconds"),
                 "kind": kind}
        entry.update({k: self._trim(v) for k, v in fields.items() if v is not None})
        try:
            self._rotate_if_needed()
            fd = open_append_nofollow(self.path)
            with os.fdopen(fd, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        except OSError:
            self.write_failures += 1
            log.warning("set-up audit write failed (%s)", self.path.name)
        return entry

    def size(self) -> int:
        try:
            return os.lstat(self.path).st_size
        except OSError:
            return 0

    def files(self) -> list:
        return [self.path.with_name(f"{self.path.name}.{i}") for i in range(self.keep, 0, -1)] + [self.path]


class SetupAudit:
    def __init__(self, path, clock, *, retention_days: float = AUDIT_DAYS_DEFAULT, fault=None):
        self.path = Path(path)
        self.pairing_path = self.path.with_name(self.path.stem + "_pairing" + self.path.suffix)
        self.clock = clock
        self.fault = fault
        self.log = _LineLog(self.path, clock=clock.wall, retention_days=retention_days)
        self.pairing = _LineLog(self.pairing_path, clock=clock.wall, retention_days=retention_days,
                                max_bytes=PAIRING_MAX_BYTES, keep=PAIRING_KEEP)
        self._window_start = None
        self._full: dict = {}          # (peer, kind) -> full lines written this window
        self._peers: set = set()       # addresses that got full lines this window
        self._counted: dict = {}       # (peer, kind) -> {"count": n, "checks": {check: n}}

    # ---- writing
    def _log_for(self, kind: str, of_kind: str | None = None):
        k = of_kind or kind
        return self.pairing if k in PAIRING_KINDS else self.log

    def record(self, kind: str, **fields) -> dict:
        if kind not in KINDS:
            raise ValueError(f"unknown set-up audit kind {kind}")
        bad = SECRET_FIELDS.intersection(fields)
        if bad:
            raise ValueError(f"a secret field may not be audited: {sorted(bad)}")
        self.roll()
        target = self._log_for(kind)
        capped = kind in ATTEMPT_KINDS and target.size() >= ATTEMPT_CAP_BYTES
        if kind in THROTTLED_KINDS or capped:
            peer = str(fields.get("peer") or "-")[:64]
            if capped:
                peer = "capped"
            elif (peer, kind) not in self._full and peer not in self._peers and len(self._peers) >= THROTTLE_PEERS:
                peer = "others"
            n = self._full.get((peer, kind), 0)
            if peer not in ("capped", "others") and n < THROTTLE_FULL:
                self._full[(peer, kind)] = n + 1
                self._peers.add(peer)
            else:
                c = self._counted.setdefault((peer, kind), {"count": 0, "checks": {}})
                c["count"] += 1
                if "check" in fields:
                    ck = str(fields["check"])[:32]
                    if ck in c["checks"] or len(c["checks"]) < 16:
                        c["checks"][ck] = c["checks"].get(ck, 0) + 1
                return {"kind": kind, "counted": True, **fields}
        return target.record(kind, **fields)

    def roll(self, force: bool = False) -> int:
        """End the throttle minute when it is over (or now, with force): one summary line per address and kind
        that had lines not written in full. Called by every record and by setupd's 1 s tick."""
        now = self.clock.mono()
        if self._window_start is None:
            self._window_start = now
            return 0
        if not force and now - self._window_start < THROTTLE_WINDOW_S:
            return 0
        counted, self._counted = self._counted, {}
        start = self._window_start
        self._window_start, self._full, self._peers = now, {}, set()
        for (peer, kind), c in sorted(counted.items()):
            fields = {"of_kind": kind, "peer": peer, "count": c["count"], "window_s": round(now - start, 1)}
            if c["checks"]:
                fields["checks"] = dict(sorted(c["checks"].items()))
            self._log_for("audit_summary", kind).record("audit_summary", **fields)
        return len(counted)

    def record_sync(self, kind: str, **fields) -> dict:
        if self.fault is not None:
            self.fault("audit", kind)
        entry = self.record(kind, **fields)
        try:
            fd = os.open(self._log_for(kind).path, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        except OSError:
            pass
        return entry

    # ---- reading
    @staticmethod
    def _read(files) -> list:
        out = []
        for p in files:
            try:
                raw = p.read_bytes()
            except OSError:
                continue
            for line in raw.splitlines():
                try:
                    d = json.loads(line.decode("utf-8"))
                except ValueError:
                    continue
                if isinstance(d, dict):
                    out.append(d)
        return out

    def lines(self, group: str | None = None) -> list:
        """Every line of both files and their rotations, oldest first (stable by time). group "pairing" gives the
        pairing record only, "general" the other file only."""
        out = []
        if group in (None, "pairing"):
            out += self._read(self.pairing.files())
        if group in (None, "general"):
            out += self._read(self.log.files())
        out.sort(key=lambda d: str(d.get("ts", "")))
        return out

    def tidy(self) -> int:
        return self.log.tidy() + self.pairing.tidy()
