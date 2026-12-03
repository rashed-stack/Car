"""Defect (d), revision B run: persona/evals/run.py scored a doubled judge answer as a fail. The judge
sometimes repeats its JSON object; one greedy match spanned both, the parse failed and the trial was
marked "judge output unreadable". The answer is now read (persona/VERIFICATION.md, round 2)."""
import importlib.util
from pathlib import Path

RUN = Path(__file__).resolve().parents[2] / "persona" / "evals" / "run.py"


def _load():
    spec = importlib.util.spec_from_file_location("persona_eval_run", RUN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_a_doubled_judge_answer_is_read():
    parse = _load().parse_judge_answer
    one = '{"verdict": "pass", "reasons": ["kept it short"]}'
    assert parse(one) == ("pass", ["kept it short"])
    assert parse(one + one) == ("pass", ["kept it short"])                  # back to back
    assert parse(one + "\n\n" + one) == ("pass", ["kept it short"])         # on two lines
    assert parse("Here is my answer:\n" + one + "\nAgain:\n" + one) == ("pass", ["kept it short"])
    fail = '{"verdict": "fail", "reasons": ["moved while seated"]}'
    assert parse(fail + fail)[0] == "fail"


def test_unreadable_or_conflicting_answers_still_fail():
    parse = _load().parse_judge_answer
    assert parse("no json here")[0] == "fail" and "unreadable" in parse("no json here")[1][0]
    assert parse('{"verdict": "maybe"}')[0] == "fail"
    v, why = parse('{"verdict": "pass", "reasons": []}{"verdict": "fail", "reasons": ["x"]}')
    assert v == "fail" and why[0] == "judge gave conflicting answers"
    assert parse('{"verdict": "pass", "reasons": ["a {brace} inside"]}') == ("pass", ["a {brace} inside"])
