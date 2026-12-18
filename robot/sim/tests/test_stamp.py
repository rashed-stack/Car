"""Audit-fix A6: the results the report reads were run with the current spec, and the figures the spec quotes from them
are the results.  Run after run_all.sh has written results/."""
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import exp_glide as E  # noqa: E402
import make_report as MR  # noqa: E402


def test_results_stamped_with_current_spec():
    R = MR.load_results()
    stale = MR.stale_results(R)
    assert not stale, "results run with other spec values: %s" % stale


@pytest.mark.skipif(not E.RETRACE_ONLY, reason="revision C rules only")
def test_spec_quotes_the_results():
    import revc_claims
    bad = [r for r in revc_claims.quoted_rows() if r["verdict"] != "agrees"]
    assert not bad, "\n".join("%s (%s)" % (r["claim"], r["reason"]) for r in bad)


def test_stamp_sees_a_safety_value():
    import copy
    from simlib import SPEC, spec_stamp
    s = copy.deepcopy(SPEC)
    base = spec_stamp(s)[0]
    s["safety_limits"]["knock"]["n1_cap_Nm"] = s["safety_limits"]["knock"]["n1_cap_Nm"] + 0.2
    assert spec_stamp(s)[0] != base
    s = copy.deepcopy(SPEC)
    s["stability"]["edge_stop_margin_mm"]["cliff_only_worst"] = 99.0       # a quoted figure is not an input
    assert spec_stamp(s)[0] == base


# Closeout (re-audit R2): spec values the simulation reads that the audit-fix stamp missed (re-audit mutations r10, r11
# and its stamp-hole list).  Each change must make every earlier result stale.
@pytest.mark.parametrize("path,new", [
    ("stability.brake_decel_m_s2", 1.5),                               # r10: the brake the brake runs use
    ("torque_checks.wheels.assumed_tyre_friction", 1.2),               # r11: the model tyre friction (gen_mjcf)
    ("safety_limits.battery.rails_off_V", 12.0),                       # read by exp_glide (battery sag runs)
    ("contact_forces_N[0].lever_mm", 234),                              # the bill-tip lever (exp_glide knock force)
])
def test_stamp_sees_closeout_inputs(path, new):
    import copy
    import re
    from simlib import SPEC, spec_stamp
    s = copy.deepcopy(SPEC)
    base = spec_stamp(s)[0]
    keys = re.findall(r"[^.\[\]]+|\[\d+\]", path)
    d = s
    for k in keys[:-1]:
        d = d[int(k[1:-1])] if k.startswith("[") else d[k]
    last = keys[-1]
    if last.startswith("["):
        d[int(last[1:-1])] = new
    else:
        assert last in d, path
        d[last] = new
    assert spec_stamp(s)[0] != base, "%s = %s does not change the spec stamp" % (path, new)


def test_stamp_ignores_quoted_closeout_figures():
    """Figures the spec quotes from the results (written back after a run) must not make the results stale."""
    import copy
    from simlib import SPEC, spec_stamp
    base = spec_stamp(SPEC)[0]
    s = copy.deepcopy(SPEC)
    s["contact_forces_N"][0]["simulated_N"]["held_N"] = 1.0
    s["stability"]["pose_change_edge_mm"]["toward_edge_with_hold_mm"]["tall->sit at 45 deg/s"] = 1.0
    s["safety_limits"]["cliff"]["bench_confirmation"] = "changed text"
    assert spec_stamp(s)[0] == base


def test_stamp_ignores_every_listed_non_input():
    """Closeout R2: each path in simlib.STAMP_NOT_READ_AS_INPUT is outside the stamp (changing it keeps the stamp)."""
    import copy
    from simlib import SPEC, STAMP_NOT_READ_AS_INPUT, spec_stamp
    base = spec_stamp(SPEC)[0]
    for path in STAMP_NOT_READ_AS_INPUT:
        s = copy.deepcopy(SPEC)
        keys = path.split(".")
        d = s
        for k in keys[:-1]:
            d = d[k]
        assert keys[-1] in d, path
        d[keys[-1]] = "changed"
        assert spec_stamp(s)[0] == base, path
