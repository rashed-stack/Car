"""Round 7, stage S1: the planted-fault list stays applicable (design 3.8). The plants themselves are run, each in a
throw-away copy, by run_planted_faults.py; here every old text must occur exactly once and every catching test
must exist."""
import ast
from pathlib import Path

from planted_faults import PLANTS

BRAIN = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def test_every_plant_applies_exactly_once():
    seen = set()
    for name, test, edits in PLANTS:
        assert name not in seen, name
        seen.add(name)
        texts = {}
        for f, old, new in edits:
            text = texts.get(f) or (BRAIN / f).read_text()
            assert text.count(old) == 1, (name, f, old)
            assert old != new
            texts[f] = text.replace(old, new)
        for f, text in texts.items():
            if f.endswith(".py"):
                ast.parse(text)                                   # the planted copy still compiles


def test_every_catching_test_exists():
    for name, test, _ in PLANTS:
        file, func = test.split("::")
        tree = ast.parse((HERE / file).read_text())
        assert func in {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}, (name, test)


def test_the_design_list_is_covered():
    names = {p[0] for p in PLANTS}
    for must in ("cookie without Secure", "Origin check off", "Host check off", "token check off", "JSON check off",
                 "peer check off", "code reuse allowed", "lockout off", "a fifth phone allowed",
                 "a FRESH route declared SESSION", "the lockout written only after 30 s"):
        assert must in names
