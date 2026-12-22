"""Round 7, stage S1: the spec's numbers in one place (design 2.10)."""
import json
import re
from pathlib import Path

from risha_setup import config as C

ROBOT = Path(__file__).resolve().parents[3]


def test_constants_equal_the_spec_sentences():
    lp = json.loads((ROBOT / "design" / "spec.json").read_text())["brain"]["local_page"]
    pairing, sessions, unlock = lp["pairing"], lp["sessions"], lp["unlock"]
    assert f"{C.CODE_DIGITS}-digit" in pairing
    assert f"valid {C.CODE_VALID_S} s" in pairing
    assert f"for {C.WINDOW_S} s" in pairing
    assert f"{C.WRONG_MAX} wrong codes" in pairing
    assert f"{C.LOCKOUT_S // 60} minutes" in pairing
    assert f"At most {C.MAX_PHONES}" in pairing
    assert f"{C.SESSION_IDLE_DAYS} days" in sessions
    assert f"{C.UNLOCK_S // 60} minutes" in unlock
    assert f"last {C.FRESH_S // 60} minutes" in unlock
    assert f"crown {C.HOLD_S:g} s" in pairing
    assert "256-bit" in sessions
    defaults = json.loads((ROBOT / "brain" / "risha_brain" / "data" / "policy_defaults.json").read_text())
    assert defaults["owner_unlock_minutes"] * 60 == C.UNLOCK_S
    assert C.COOKIE_MAX_AGE == 7776000
