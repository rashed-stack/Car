#!/bin/sh
# Regenerate models, run every experiment, the learning smoke test, the tests and the report.
# make_report.py exits non-zero when a safety row disagrees with the spec and is not listed (with a spec-change
# proposal) in known_conflicts.py, or when a listed entry no longer disagrees.
set -e
cd "$(dirname "$0")"
python gen_mjcf.py --all --check
python exp_glide.py
python exp_wade.py
python wade_rl/smoke_test.py 1500
# revision C motion rules (retrace, stand-only travel, arcs, slope mode, cone beam): exp_revc.py runs only when the spec has them
if python -c "import json,sys; w=json.load(open('../design/spec.json'))['safety_limits']['wheels']; sys.exit(0 if (w.get('reverse_rule') or {}).get('mode')=='retrace' else 1)"; then
    python exp_revc.py
    python revc_claims.py
fi
python make_report.py
python -m pytest -q tests
