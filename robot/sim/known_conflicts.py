"""Safety rows that are known to disagree with design/spec.json (revision B), each tied to a spec-change proposal in
review/body/SPEC_CHANGES_PROPOSED.md.  make_report.py and tests/test_claims.py use this list:

- a safety row (claim with safety=True) that disagrees and is NOT listed here makes make_report.py exit non-zero and
  fails the tests;
- a row listed here that no longer disagrees (or no longer exists) also fails, so that the list stays honest.

Nothing here changes a rule, a case or a tolerance.  Each entry says what is wrong in plain words (the figures are filled in
from the row: sim, spec, and neg = -sim for the 'margin less its rule' rows); SIM_REPORT.md prints them at the top.  `match` is a substring of the claim text in results/*.json.
Proposals: P11 glancing edge (D1), P12 tall reversing (D2, F1), P13 slope figures (D3), P14 beam width (D4), P15 knock on a
higher surface (D5), P16 slope plus edge (D6), P17 brake margin on a slope (D8), P18 closest approach (D9).
"""

KNOWN_CONFLICTS = [
    # ---- the spec's own edge cases (cliff)
    dict(match="Edge margin, worst case reversing at the reverse cap, stand pose", proposal="P18", findings="D9, F1",
         plain="Reversing square-on in the standing pose, the wheel comes to within %(sim).1f mm of the edge during the stop (rule %(spec)g mm). "
               "The spec's 10.1 mm is where the wheel comes to rest after rolling back."),
    dict(match="Edge margin, worst case reversing at the reverse cap, tall pose", proposal="P12", findings="D2, F1",
         plain="Reversing square-on in the tall pose leaves only %(sim).1f mm (rule %(spec)g mm): the stern sensors see less far behind the tail wheel when the hips are raised."),
    # ---- every approach angle (edge_sweep)
    dict(match="Edge margin, every approach angle, stand pose, forward at the", proposal="P11", findings="D1",
         plain="Driving forward almost parallel to an edge in the standing pose leaves %(sim).1f mm (rule %(spec)g mm)."),
    dict(match="Edge margin, every approach angle, tall pose, forward at the", proposal="P11", findings="D1",
         plain="The same in the tall pose leaves %(sim).1f mm (rule %(spec)g mm)."),
    dict(match="Edge margin, every approach angle, stand pose, reversing at the 0.05 m/s cap, 45 ms", proposal="P11", findings="D1",
         plain="Reversing at a glancing angle in the standing pose, the drive wheel reaches the edge before any sensor sees it: closest %(sim).1f mm "
               "(rule %(spec)g mm; below zero the wheel centre is past the edge)."),
    dict(match="Edge margin, every approach angle, tall pose, reversing at the 0.05 m/s cap, 45 ms", proposal="P11, P12", findings="D1, D2",
         plain="The same in the tall pose: closest %(sim).1f mm (rule %(spec)g mm; the wheel centre goes past the edge)."),
    # ---- arcs (edge_turn)
    dict(match="Arc at the speed cap and the 65 deg/s yaw cap, forward, stand pose", proposal="P11", findings="D1 (arcs, new in this run)",
         plain="Driving forward in an arc at the speed and turn caps, standing, the wheel comes to %(sim).1f mm of the edge (rule %(spec)g mm)."),
    dict(match="Arc at the speed cap and the 65 deg/s yaw cap, reversing, stand pose", proposal="P11, P18", findings="D1, D9 (arcs, new in this run)",
         plain="Reversing in an arc, standing: %(sim).1f mm (rule %(spec)g mm)."),
    dict(match="Arc at the speed cap and the 65 deg/s yaw cap, reversing, tall pose", proposal="P11, P12", findings="D1, D2 (arcs, new in this run)",
         plain="Reversing in an arc, tall: %(sim).1f mm (rule %(spec)g mm)."),
    # ---- beam width (edge_cone)
    dict(match="Edge margins with a 7.5 deg half-angle sensor cone", proposal="P14", findings="D4",
         plain="If each cliff sensor sees a 15 degree cone and reports the desk while any of its spot is on it, the worst case is %(neg).1f mm under its rule."),
    dict(match="Edge margins with a 12.5 deg half-angle sensor cone", proposal="P14", findings="D4",
         plain="With a 25 degree cone the worst case is %(neg).1f mm under its rule."),
    # ---- slopes towards an edge (edge_slope), slippery floors (lowmu_cliff)
    dict(match="Edge margins at floor friction 0.3 on a desk sloping down towards the edge at the 5 deg", proposal="P16, P12", findings="D6, D2",
         plain="On a slippery desk sloping down towards the edge by 5 degrees, the worst case is %(neg).1f mm under its rule."),
    dict(match="Edge margins at floor friction 0.3 on a desk sloping down towards the edge at the 7 deg", proposal="P16", findings="D6",
         plain="At 7 degrees (the slope where the robot is told to stop and sit) the worst case is %(neg).1f mm under its rule."),
    dict(match="Edge margin at floor friction 0.3-0.4, worst reversing at the reverse cap", proposal="P12, P18", findings="F1, D2, D9",
         plain="On slippery floors, reversing leaves %(sim).1f mm (rule %(spec)g mm)."),
    # ---- held slope (lowmu_tilt)
    dict(match="Slope: first failure on a held slope at floor friction 0.3", proposal="P13", findings="D3",
         plain="At floor friction 0.3 a held slope makes the robot slide at %(sim).2f degrees, not %(spec)g."),
    dict(match="Slope: first failure on a held slope at floor friction 0.4", proposal="P13", findings="D3",
         plain="At floor friction 0.4 it slides at %(sim).2f degrees, not %(spec)g."),
    dict(match="Slope: first failure on a held slope at floor friction 0.5", proposal="P13", findings="D3",
         plain="At floor friction 0.5 it slides at %(sim).2f degrees, not %(spec)g."),
    dict(match="Slope: first failure at floor friction 0.5 over the 7 deg rule", proposal="P13", findings="D3",
         plain="The 'factor of 2' between the 7 degree rule and the first slide at friction 0.5 is %(sim).2f."),
    # ---- knock
    dict(match="Knock (rev B profile as written): impact peak in any phase", proposal="P15", findings="D5",
         plain="If the surface is up to 10 mm higher than the depth sensor estimated (the spec allows 10 mm), the bill hits it at %(sim).1f N during the fast move (limit %(spec)g N)."),
    dict(match="Knock (rev B profile as written): held force with the surface", proposal="P15", findings="D5",
         plain="With a higher surface the held force is %(sim).2f N (limit %(spec)g N)."),
    # ---- brake
    dict(match="Brake margin (step) facing down the 7 deg stop-and-sit slope", proposal="P17", findings="D8",
         plain="Braking hard while facing down a 7 degree slope, the pitch-over margin is %(sim).2f (rule at least %(spec)g)."),
]
