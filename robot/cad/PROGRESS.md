# CAD builder progress

Scratch: the session scratchpad, sub-directory `cad-work/` (logs of the last run, three.js, scene files, caches)
Env: the `cadenv` virtual environment in the session scratchpad (shapely, mapbox-earcut, manifold3d, pillow added with `uv pip install`)
Run with: `RISHA_TMP=<scratch>/cache RISHA_SCRATCH=<scratch>/scenes RISHA_THREE_ROOT=<scratch>/three`

## Done
- risha_cad/ (core, kin, body, duck, glide, wade, model, export), params.json
- build.py: 66 parts + 24 Wade parts, STEP per part, STL for 22 printed parts, sit assembly, stand+tall assembly, Wade assembly (all under 5 MB), GLB, parts.json, poses.json
- check.py: 10 pass, 14 findings, 0 fail; out/check-report.json and CHECK_REPORT.md
- render.py + render/render.js: 11 renders, all looked at
- views.py: 9 SVG line views + views.json, all looked at
- print_guide.py: PRINT_GUIDE.md
- SPEC_ISSUES.md, README.md, VERIFICATION.md

## In progress
- nothing

## Next (if someone continues)
- repack the head (SPEC_ISSUES entries 1, 2, 5, 6) once the spec changes, then rerun build and check
- detail the placeholders (torso frame, battery liner, wrist bracket, head cradle), add bosses and insert pockets

## Revision B (2026-12-03)
- Done: see PROGRESS_REVB.md (sources at revision B, full build with Wade, checks, renders, print guide, documents).
