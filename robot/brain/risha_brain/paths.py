"""Where the design and protocol files live.

Nothing in this package keeps its own copy of a limit or a message layout: they are read at run time
from the repository (or from the paths in the environment variables below).

    RISHA_SPEC          path of design/spec.json
    RISHA_PROTOCOL_DIR  directory holding messages.json, limits.json, vectors.json
"""
from __future__ import annotations

import functools
import json
import os
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_ROBOT = _HERE.parent.parent          # .../robot


def protocol_dir() -> Path:
    env = os.environ.get("RISHA_PROTOCOL_DIR")
    return Path(env) if env else _ROBOT / "protocol"


def spec_path() -> Path:
    env = os.environ.get("RISHA_SPEC")
    return Path(env) if env else _ROBOT / "design" / "spec.json"


def data_dir() -> Path:
    return _HERE / "data"


@functools.lru_cache(maxsize=None)
def _load(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_messages() -> dict:
    return _load(str(protocol_dir() / "messages.json"))


def load_limits() -> dict:
    return _load(str(protocol_dir() / "limits.json"))


def load_vectors() -> dict:
    return _load(str(protocol_dir() / "vectors.json"))


def load_spec() -> dict:
    return _load(str(spec_path()))


def load_data(name: str) -> dict:
    return _load(str(data_dir() / name))
