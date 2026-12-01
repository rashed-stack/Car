# Progress (drawing set)

## Done
- Read spec.json, CAD README, views.json, parts.json. Plan fixed (see below).

## In progress
- gen_views.py: per-part hidden-line views, silhouettes and section cuts from cad/out/step.

## Next
- risha_draw/draft.py (sheet frame, title block, dimensions, leaders, balloons, tables)
- sheets 01..13 in priority order, then rasterise, PDF, index.html, check.py
- README.md, VERIFICATION.md, SPEC_ISSUES.md

## Plan notes
- One command: python make_all.py (gen_views -> sheets -> png -> pdf -> index -> check).
- Every dimension text carries data-expr; check.py re-evaluates it against spec.json.
- Text: Liberation Sans, font-size >= 3.5 mm (cap height 2.5 mm).
