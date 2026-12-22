"""Round 7, stage S1: setupd uses only libraries the robot's lock already names (design 2.1). The versions on this
test machine are printed so a difference from the lock is visible in the run (`pytest -s`)."""
import ast
import importlib.metadata as md
import re
import sys
from pathlib import Path

BRAIN = Path(__file__).resolve().parents[2]
THIRD_PARTY = {"starlette": "starlette", "uvicorn": "uvicorn", "cryptography": "cryptography", "h11": "h11",
               "anyio": "anyio"}
OWN = {"risha_setup", "risha_brain"}


def lock_pins():
    pins = {}
    for line in (BRAIN / "requirements-robot.lock").read_text().splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==([^\s\\;]+)", line)
        if m:
            pins[m.group(1).lower().replace("_", "-")] = m.group(2)
    return pins


def imported_top_names():
    names = set()
    for f in (BRAIN / "risha_setup").rglob("*.py"):
        for node in ast.walk(ast.parse(f.read_text())):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names.add(node.module.split(".")[0])
    return names


def test_every_import_is_the_standard_library_or_a_locked_library():
    outside = imported_top_names() - set(sys.stdlib_module_names) - OWN - {"__future__"}
    assert outside <= set(THIRD_PARTY), outside


def test_each_library_is_pinned_in_the_lock_and_its_version_printed():
    pins = lock_pins()
    for mod, dist in THIRD_PARTY.items():
        assert dist in pins, dist
        here = md.version(dist)
        print(f"{dist}: here {here}, lock {pins[dist]}{'' if here == pins[dist] else '  (differs)'}")
