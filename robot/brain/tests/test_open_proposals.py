"""The package warns by name about the spec proposals it depends on (review fix rule), and the list stays in
step with SPEC_ISSUES.md and review/mind/SPEC_CHANGES_PROPOSED.md."""
import asyncio
import logging
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from risha_brain.open_proposals import OPEN, warn_open  # noqa: E402

PROPOSALS = ROOT.parent / "review" / "mind" / "SPEC_CHANGES_PROPOSED.md"


def test_every_open_proposal_is_written_up_and_listed_in_spec_issues():
    issues = (ROOT / "SPEC_ISSUES.md").read_text(encoding="utf-8")
    for q in OPEN:
        assert re.search(rf"\b{q}\b", issues), f"{q} missing from SPEC_ISSUES.md"
        if PROPOSALS.is_file():
            assert re.search(rf"^### {q}\. ", PROPOSALS.read_text(encoding="utf-8"), re.M), f"{q} not in the proposals file"


def test_app_start_logs_each_open_proposal_by_name(tmp_path, caplog):
    from test_app_session import stack, run

    async def go():
        s = await stack(tmp_path, [])
        await s.app.close()
        return s
    with caplog.at_level(logging.WARNING):
        s = run(go())
    text = caplog.text
    for q in OPEN:
        assert f"open spec proposal {q}" in text
    start = next(e for e in s.app.events if e["kind"] == "app_start")
    assert start["open_proposals"] == list(OPEN)


def test_warn_open_returns_one_line_per_proposal():
    # rewritten (revision C): was `== len(OPEN) >= 6`; Q13, Q14, Q15 and Q17 are answered and implemented,
    # so they leave the list (the module's own rule) and are checked to be gone
    assert len(warn_open(logging.getLogger("t"))) == len(OPEN) >= 1
    assert not {"Q13", "Q14", "Q15", "Q17", "Q19"} & set(OPEN)
