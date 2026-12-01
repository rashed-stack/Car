# CAD builder progress

Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cad-work/
Env: `. /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin/activate` (shapely, mapbox-earcut, manifold3d added with `uv pip install`)
Render env vars: `RISHA_SCRATCH=<scratch>/scenes RISHA_THREE_ROOT=<scratch>/three`

## Done
- risha_cad/ (core, kin, body, duck, glide, wade, model, export), params.json
- build.py: 66 parts, STEP per part, STL for printed parts, sit and stand+tall assemblies under 5 MB, GLB, parts.json, poses.json
- check.py: runs in about 30 s, writes out/check-report.json and CHECK_REPORT.md
- render.py + render/render.js (three.js in headless Chromium): hero and cutaway looked at and fixed once
- views.py: HLR SVG, side view looked at

## In progress
- Wade envelope model (risha_cad/wade.py written, not yet run)

## Next
- run build with Wade, all renders, all views, look at every image
- PRINT_GUIDE.md (print_guide.py), SPEC_ISSUES.md, README.md, VERIFICATION.md
