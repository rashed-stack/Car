#!/bin/sh
# Regenerate models, run every experiment, the learning smoke test, the tests and the report.
set -e
cd "$(dirname "$0")"
python gen_mjcf.py --all --check
python exp_glide.py
python exp_wade.py
python wade_rl/smoke_test.py 1500
python -m pytest -q tests
python make_report.py
