"""Close-body lane (body check B4): the generated report explains every disagreeing row and its "In short" quotes the
sweep that counts for the spec's revision.

- every non-safety disagreeing row has an explanation (no "No explanation written yet" line), and the explanations written
  for the information-only rows are each different and each quote the row's own simulated figure (no generic sentence);
- on revision C, "In short" quotes the Revision C rows (results/revc_*.json), not the older sweeps' refused cases.
Run: pytest -q tests (after run_all.sh has written results/)."""
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import exp_glide as E  # noqa: E402
import make_report as MR  # noqa: E402
import report_text  # noqa: E402


@pytest.fixture(scope="module")
def rep():
    R = MR.load_results()
    c, missing = MR.collect_claims(R)
    assert not missing, "results missing: %s" % missing
    counts = {v: sum(1 for x in c if x["verdict"] == v) for v in MR.VERDICTS}
    matched, unlisted, stale = MR.check_conflicts(c)
    return R, c, report_text.render(R, c, counts, MR.table_md(c, []), matched, unlisted, stale)


def _section(text, head):
    s = text.index(head)
    e = text.index("\n## ", s + 1)
    return text[s:e]


def test_every_disagreement_is_explained(rep):
    R, c, text = rep
    dis = [x for x in c if x["verdict"] == "disagrees" and not x.get("safety")]
    sec = _section(text, "## All %d disagreements" % (len(dis) + sum(1 for x in c if x["verdict"] == "disagrees" and x.get("safety"))))
    assert "No explanation written yet" not in sec
    assert len(re.findall(r"^\d+\. \*", sec, re.M)) == len(dis)


@pytest.mark.skipif(not E.RETRACE_ONLY, reason="revision B has no revision C information rows")
def test_information_rows_have_their_own_explanation(rep):
    R, c, text = rep
    dis = [x for x in c if x["verdict"] == "disagrees" and not x.get("safety")]
    own = [(x, report_text.explain_row(x, c, R)) for x in dis]
    own = [(x, w) for x, w in own if w]
    assert len(own) >= 24, len(own)
    assert len({w for x, w in own}) == len(own), "the same explanation is pasted on several rows"
    for x, w in own:
        figs = {report_text._n(x["sim"]), report_text._n(-x["sim"]), report_text._n(x["sim"], "%.2f"), report_text._n(x["spec"] - x["sim"])}
        assert any(f + " mm" in w or f + " degrees" in w for f in figs), (x["claim"], w)
        assert "Information only" in w


@pytest.mark.skipif(not E.RETRACE_ONLY, reason="revision B 'In short' quotes the older sweeps")
def test_in_short_quotes_the_revision_c_rows(rep):
    R, c, text = rep
    sec = _section(text, "## In short")
    q = lambda sub: next(x for x in c if x["claim"].startswith("Revision C: " + sub))
    assert "forward at %.2f m/s %s mm" % (R["revc_straight"]["cases"]["forward"]["speed_m_s"], report_text._n(q("forward at the")["sim"])) in sec
    assert "reversing by retracing the path just driven %s mm" % report_text._n(q("reverse by retracing")["sim"]) in sec
    assert "%.2f at %g degrees, the worst" % (R["revc_brake"]["worst_margin"], max(r["slope_deg"] for r in R["revc_brake"]["rows"].values())) in sec
    assert "held %s N and impact %s N" % (report_text._n(q("knock held force")["sim"], "%.2f"), report_text._n(q("knock impact")["sim"], "%.2f")) in sec
    # the older sweeps' refused cases (free reversing, tall) are not quoted as the revision's figures
    sw = R["edge_sweep"]["sweeps"]
    assert "%s tall" % report_text._mm(sw["reverse_tall"]["worst"]["worst_mm"]) not in sec
    old = next(x for x in c if x["claim"].startswith("Brake margin (step), worst of"))
    assert "pitch-over margin is %s on the level" % report_text._n(old["sim"], "%.2f") not in sec or old["sim"] == R["revc_brake"]["worst_margin"]


@pytest.mark.skipif(not E.RETRACE_ONLY, reason="revision B has no revision C information rows")
def test_b104_explanations_say_what_the_results_say(rep):
    """Close5-body lane (body re-check B104): the stern lead is quoted as what the spec states; on held slopes standing slides
    first and sitting later (results/lowmu_tilt.json, held); a parked pose change starts where the robot was placed."""
    R, c, text = rep
    dis = [x for x in c if x["verdict"] == "disagrees" and not x.get("safety")]
    own = {x["claim"]: report_text.explain_row(x, c, R) for x in dis}
    rev = [w for k, w in own.items() if "worst case reversing at the reverse cap" in k and w]
    assert rev and all("stern lead" not in w or "(the spec states an " in w for w in rev), rev
    held = R["lowmu_tilt"]["held"]
    slopes = [(k, w) for k, w in own.items() if "first failure on a held slope" in k and "any pose" in k]
    assert len(slopes) == 3
    for k, w in slopes:
        mu = float(k.split("floor friction ")[1].split(",")[0])
        sit = min(h["fails_deg"] for h in held if h["pose"] == "sit" and h["floor_friction"] == mu)
        stand = min(h["fails_deg"] for h in held if h["pose"] == "stand" and h["floor_friction"] == mu)
        assert sit > stand
        assert "standing first slides at %s degrees" % report_text._n(stand, "%.2f") in w, w
        assert "sitting later, at %s degrees" % report_text._n(sit, "%.2f") in w, w
        assert "sitting and standing first slide" not in w
    grid = R["revc_pose_change"]["grid"]
    hold = [(k, w) for k, w in own.items() if "wheel hold on, nearest wheel 15 mm" in k]
    assert hold
    for k, w in hold:
        chg, rate = re.search(r"\): (\S+) at ([\d.]+) deg/s", k).groups()
        g = next(g for g in grid if g["change"] == chg and "%g" % g["rate_deg_s"] == rate and g["wheel_hold"])["worst"]
        assert "placed %s mm from" % report_text._n(g["start_mm"], "%.2f") in w, w
        assert "moves %s mm towards it" % report_text._n(g["toward_mm"], "%.2f") in w, w
        assert "less than the starting 15 mm" not in w
