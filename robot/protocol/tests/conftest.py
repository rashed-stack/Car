import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
SPEC = os.path.normpath(os.path.join(ROOT, "..", "design", "spec.json"))
PROSE = os.path.normpath(os.path.join(ROOT, "..", "design", "MASTER_SPEC.md"))


def _load(name):
    with open(os.path.join(ROOT, name)) as f:
        return json.load(f)


@pytest.fixture(scope="session")
def limits():
    return _load("limits.json")


@pytest.fixture(scope="session")
def catalogue():
    return _load("messages.json")


@pytest.fixture(scope="session")
def vectors():
    return _load("vectors.json")


@pytest.fixture(scope="session")
def spec():
    with open(SPEC) as f:
        return json.load(f)
