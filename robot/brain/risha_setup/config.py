"""SetupConfig and the spec's numbers in one place (design 2.2, 2.10).

The numbers are the sentences of `brain.local_page` in design/spec.json; test_setup_spec_numbers.py reads the spec
and finds each one in its sentence. None of them is a motion limit."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# The spec's numbers (brain.local_page; owner_unlock_minutes in risha_brain/data/policy_defaults.json)
CODE_DIGITS = 6            # "the 6-digit code"
CODE_VALID_S = 120         # "single-use, valid 120 s"
WINDOW_S = 120             # "the eyes show the set-up ring, for 120 s"
WRONG_MAX = 5              # "5 wrong codes end pairing"
LOCKOUT_S = 900            # "for 15 minutes"
MAX_PHONES = 4             # "At most 4 paired phones"
SESSION_IDLE_DAYS = 90     # "It lapses after 90 days without use"
UNLOCK_S = 1800            # "Owner unlock (30 minutes"
FRESH_S = 300              # "an unlock from that phone in the last 5 minutes"
HOLD_S = 3.0               # "hold the crown 3 s"

# The design's own numbers (stricter than the spec or silent in it; each named in the design)
PENDING_S = 60             # 2.6 DS12: a new pairing becomes real on its first request within 60 s
ATTEMPT_S = 600            # 2.7: an attempt ends after 600 s (its cookie's Max-Age)
ATTEMPTS_HELD_MAX = 16     # 2.7 DS08
ATTEMPTS_LIVE_PER_PEER = 2
TWO_DEVICES_FULL = 5       # S1A-R102: kept `pair_two_devices` lines for one used code (one per other attempt)
STARTS_PER_PEER_MIN = 3
STARTS_ROBOT_MIN = 10
PRESENCE_S = 60            # 2.8 DS02
SIGN_S = 10                # 2.8: a sign on the eyes
IDLE_FINGERPRINT_S = 30    # 3.6: an idle hold shows the fingerprint frame for 30 s
BODY_MAX = 65536           # 2.9 item 5
BODY_DEPTH_MAX = 8
POSTS_PER_SESSION_MIN = 60  # 2.9 item 6
INFLIGHT_PER_PEER = 4
SLOTS = 32
SLOTS_KEPT_FOR_SESSIONS = 8
BODY_S = 10.0              # S1A-R109: a body that has not arrived whole by then is refused (408)
ANSWER_S = 10.0            # S1A-R202: an answer the other side does not read for so long ends its connection
CONNECTIONS_MAX = 128      # S1A-R109 (gate.py): connections held at once, per port
CONN_PER_PEER = 12         # of them, from one address (a browser opens at most 6 to one server)
CONN_IDLE_S = 10.0         # a connection with no request in progress this long is closed
CONN_NEW_S = 2.0           # S1A-R205: when the gate is full, one held or used so lately goes after the older ones
CONN_BUFFER = 8192         # S1A-R301 (server.py): bytes read at a time, and held each way, for one connection
CONN_SNDBUF = 16384        # S1A-R501 (gate.py): the kernel's buffer for what is sent on one connection, asked for (it takes
CONN_RCVBUF = 8192         # twice that), and for what was received; fixed, or it grows to 4 MB and more
LISTEN_BACKLOG = 128       # connections that may wait in the system's queue, per port: the longest that keeps the unit
                           # within 100 MB when the queues are full too (design 1.7)
LINGER_MAX = 32            # closed connections, per port, whose last bytes the visitor has not confirmed yet
LINGER_S = 10.0            # and how long one of them may wait for that
TLS_SESSIONS_MAX = 256     # TLS 1.2 sessions OpenSSL may hold before its store is emptied
HANDSHAKES_MAX = 48        # S1A-R401 (gate.py): connections not yet through their handshake, per port
ENDING_MAX = 32            # of those hung up on, so many may wait for their end before no more are accepted
HANDSHAKE_S = 4.0          # an unfinished handshake is ended after so long (looked at once a second)
BROWSER_CONNECTIONS = 6    # a browser opens at most 6 to one server: who holds more is first to go
MEMORY_GIVE_BACK = 68 << 20  # S1A-R401: resident bytes from which memory is given back by the number of connections
GIVE_BACK_ACCEPTS = 500    # after so many accepted ones, whatever the clock says
MEMORY_RAISED = 78 << 20   # from here on newcomers are counted too (held connections alone reach 77 MB)
RAISED_ACCEPTS_S = 100     # and so many of them are taken a second, on all ports together
MEMORY_FULL = 84 << 20     # S1A-R301 (gate.MemoryGuard): resident bytes from which newcomers wait; the unit allows 128M
MEMORY_CONNECTIONS = 16    # connections the gate keeps while the memory is full (a paired phone's always)
MEMORY_CALM_S = 10.0       # and for so long after
LOG_LINES_MIN = 5          # lines of one text in the server's own log a minute
LAST_USED_WRITE_S = 3600   # 2.6: last_used written at most once an hour per phone
LOCKOUT_SAVE_S = 30        # 2.7 DS21
CLOCK_SAVE_S = 60          # 2.14
CLOCK_JUMP_S = 120         # 2.14
WAIT_S = 25                # 2.5 /api/wait
PAIR_CODE_FLOOR_S = 0.25   # review S1A-06: an answer to a code never leaves sooner (DS24)
MIND_PING_S = 15           # review S1A-12: a brain silent this long is asked for its status; no answer is "down"
COOKIE = "__Host-risha"
PAIR_COOKIE = "__Host-risha_pair"
COOKIE_MAX_AGE = SESSION_IDLE_DAYS * 86400   # 7776000
TAG_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ"     # 2.7: capital letters without I and O
SETUP_TEXTS = ("fingerprint", "presence", "pairing_closed", "phone_paired", "unlocked", "unlock_moved",
               "phone_removed", "phones_signed_out", "name_conflict", "everything_erased", "hold_to_confirm")


@dataclass
class SetupConfig:
    """Where setupd keeps its files and how it listens. Tests pass a temporary data_root and allow_loopback=True;
    allow_loopback is set only in code (never from the environment or a file: design 2.9, DS13)."""
    data_root: Path = Path("/var/lib/risha")
    run_dir: Path = Path("/run/risha")
    https_port: int = 443
    http_port: int = 80
    setup_uid: int | None = None
    own_names: tuple = ("risha.local",)
    mind_socket: Path | None = None
    mind_uid: int | None = None          # the user that must serve mind_socket (None: this process's own user)
    allow_loopback: bool = False
    wait_s: float = WAIT_S
    robot_name_default: str = "Risha"
    extra: dict = field(default_factory=dict)

    def __post_init__(self):
        self.data_root = Path(self.data_root)
        self.run_dir = Path(self.run_dir)
        if self.mind_socket is None:
            self.mind_socket = self.run_dir / "mind.sock"
        self.mind_socket = Path(self.mind_socket)

    # every file of design 2.3 that S1 writes
    @property
    def setup_dir(self) -> Path:
        return self.data_root / "setup"

    @property
    def policy_dir(self) -> Path:
        return self.data_root / "policy"

    @property
    def keys_dir(self) -> Path:
        return self.data_root / "keys"
