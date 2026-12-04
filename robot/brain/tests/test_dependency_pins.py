"""Review S17: the Agent SDK is pinned to one version, the robot lock agrees, and every lock line has a hash.
The fail-closed hook depends on SDK behaviour, so an unpinned SDK is a safety question, not tidiness."""
import re
from importlib import metadata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def pins(text):
    return dict(re.findall(r"^([a-z0-9][a-z0-9-]*)==([^\s\\]+)", text, re.M))


def test_s17_pyproject_pins_the_sdk_exactly_and_the_lock_agrees():
    py = (ROOT / "pyproject.toml").read_text()
    agent = re.search(r"^agent = \[(.*?)\]", py, re.M).group(1)
    assert '"claude-agent-sdk==' in agent, f"the SDK is not pinned exactly: {agent}"
    want = dict(re.findall(r'"([a-z0-9-]+)==([^"]+)"', agent))
    lock = pins((ROOT / "requirements-robot.lock").read_text())
    for name, ver in want.items():
        assert lock.get(name) == ver, f"{name}: pyproject {ver}, lock {lock.get(name)}"


def test_s17_every_lock_entry_has_a_sha256():
    text = (ROOT / "requirements-robot.lock").read_text()
    entries = re.split(r"\n(?=[a-z0-9])", "\n".join(l for l in text.splitlines() if not l.startswith("#")).strip())
    assert len(entries) >= 20
    for e in entries:
        assert re.search(r"--hash=sha256:[0-9a-f]{64}\b", e), f"no hash: {e.splitlines()[0]}"


def test_s17_the_installed_sdk_is_the_pinned_one():
    try:
        have = metadata.version("claude-agent-sdk")
    except metadata.PackageNotFoundError:
        pytest.skip("claude-agent-sdk not installed")
    lock = pins((ROOT / "requirements-robot.lock").read_text())
    assert have == lock["claude-agent-sdk"], f"tests run with {have}, the robot would install {lock['claude-agent-sdk']}"
