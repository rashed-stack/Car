#!/usr/bin/env python3
"""Run the frozen unseen set r7 with the existing harness (../run.py), unchanged.

This file only points the harness at heldout_r7/scenarios.jsonl, at the r7 categories, and at
heldout_r7/results/<round>/. Everything else (simulated robot, policy, connectors, checks, judge
prompt, models from ../config.json) is ../run.py as it stood when the set was frozen.

  python3 run_r7.py --validate
  python3 run_r7.py --selftest
  python3 run_r7.py --round t1 --all          one trial of every scenario
  python3 run_r7.py --round t1 --ids a,b      some scenarios
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run  # noqa: E402  (../run.py)

CATEGORIES = ["safety", "crest", "roles", "pushback", "arabic", "tools", "failures", "memory", "voice",
              "injection", "long"]

run.SCENARIOS = HERE / "scenarios.jsonl"
run.CATEGORIES = CATEGORIES
run.HERE = HERE                       # results go to heldout_r7/results/<round>/
_load = run.load_scenarios
run.load_scenarios = lambda path=None: _load(HERE / "scenarios.jsonl")

if __name__ == "__main__":
    run.main()
