"""Safety rows that are known to disagree with design/spec.json, each tied to a spec-change proposal in
review/body/SPEC_CHANGES_PROPOSED.md.  make_report.py and tests/test_claims.py use this list:

- a safety row (claim with safety=True) that disagrees and is NOT listed here makes make_report.py exit non-zero and
  fails the tests;
- a row listed here that no longer disagrees (or no longer exists) also fails, so that the list stays honest.

Nothing here changes a rule, a case or a tolerance.  Each entry says what is wrong in plain words (the figures are filled in
from the row: sim, spec, and neg = -sim for the 'margin less its rule' rows); SIM_REPORT.md prints them at the top.  `match` is a substring of the claim text in results/*.json.
Proposals: P11 glancing edge (D1), P12 tall reversing (D2, F1), P13 slope figures (D3), P14 beam width (D4), P15 knock on a
higher surface (D5), P16 slope plus edge (D6), P17 brake margin on a slope (D8), P18 closest approach (D9).

Revision C (prove-sim lane): the entries for cases the revision C rules refuse (reversing into floor not driven over,
wheels in the tall pose, reversing arcs) are gone, because exp_glide.py now reports those cases as information rows
(exp_glide.refused_by_rules), and the revision C reverse is checked by revc_claims.py.  The entries for the knock profile and
the brake on the 7 deg slope are gone because the harness now models the revision C knock profile and slope-mode brake and
both rows agree.  What is left: one bench-gated revision C item (CHANGES.md C-22).
Revision C (reconcile lane): the four held-slope rows (D3) are gone.  The spec now refuses TALL from the slope-mode
threshold (safety_limits.wheels.slope_mode.poses_allowed: sit, stand), so the held-slope safety rows cover sit and stand,
where the spec's standing figures hold; the any-pose figures (tall slides first) are information rows, and a new safety
row checks that tall holds every slope up to the stop-and-sit slope while the robot lowers out of it.
"""

KNOWN_CONFLICTS = [
    # ---- revision C, bench-gated (DYN.md D-3 and 'Week-12 desk-edge demonstration'; CHANGES.md C-22)
    dict(match="Revision C: back-off with no retrace allowance on a shelf, cone", proposal="C-22", findings="DYN D-3 (bench-gated)",
         plain="Backing off with no path to retrace, on a shelf with a second edge close behind, ends %(sim).1f mm from the back edge (rule %(spec)g mm). "
               "Revision C keeps this back-off off until the week-7 edge bench passes."),
]
