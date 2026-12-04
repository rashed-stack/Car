"""Spec proposals this package depends on and that are still open (review/mind/SPEC_CHANGES_PROPOSED.md).

Each is logged by name when the application or the owner-mode server starts, so nobody runs the
robot without seeing what is still a package decision rather than a spec decision. When a proposal is
answered, update the code it names and remove it here (tests/test_open_proposals.py keeps this list,
SPEC_ISSUES.md and the proposals file in step).
"""
from __future__ import annotations

import logging

log = logging.getLogger("risha.proposals")

OPEN = {
    "Q13": "retention: journal 365 days, forgotten notes 30 days, audit log 90 days are package choices",
    "Q14": "slow pace is fixed when a move starts (125 mm/s) and does not follow a lower cap mid-move",
    "Q15": "developer switch: developer tools run as the user whose environment holds the API key",
    "Q16": "the spine's knock pose holds H2 at 32 deg, outside the revision B head pitch range -20..22.5 deg",
    "Q17": "per-connector table: unknown outside tools are asked; where the owner edits the table is unspecified",
    "Q18": "owner mode has no body without bodyd, and no way for the owner to enable the camera remotely",
}


def warn_open(logger: logging.Logger | None = None) -> list[str]:
    """Log one warning per open proposal; return the lines."""
    lines = [f"open spec proposal {q}: {text}" for q, text in OPEN.items()]
    for line in lines:
        (logger or log).warning(line)
    return lines
