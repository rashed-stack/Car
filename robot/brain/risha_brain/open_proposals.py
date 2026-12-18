"""Spec proposals this package depends on and that are still open (review/mind/SPEC_CHANGES_PROPOSED.md).

Each is logged by name when the application or the owner-mode server starts, so nobody runs the
robot without seeing what is still a package decision rather than a spec decision. When a proposal is
answered, update the code it names and remove it here (tests/test_open_proposals.py keeps this list,
SPEC_ISSUES.md and the proposals file in step).
"""
from __future__ import annotations

import logging

log = logging.getLogger("risha.proposals")

# Revision C (APPLY.md step 8) answered Q13 (retention 90/7/30 days, messages 7, undo at least 7), Q14 (slow
# pace fixed at 75 mm/s), Q15 (no developer switch), Q17 (owner table read-only in /var/lib/risha/policy) and
# the camera half of Q18 (crown hold after the announcement) and Q19/Q23 (the brain plays a generated copy of
# persona/expressions.json, scripts/gen_expressions.py); they are implemented and no longer listed.
OPEN = {
    "Q16": "the knock pose against the revision C head pitch range is not checked on a bench; the knock stays "
           "off on the robot (rules.knock_enabled 0)",
    "Q18": "owner mode has no body without bodyd on the robot",
}


def warn_open(logger: logging.Logger | None = None) -> list[str]:
    """Log one warning per open proposal; return the lines."""
    lines = [f"open spec proposal {q}: {text}" for q, text in OPEN.items()]
    for line in lines:
        (logger or log).warning(line)
    return lines
