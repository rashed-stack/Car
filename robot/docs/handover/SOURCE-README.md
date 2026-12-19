# The CAD and drawings source (for the workshop's first job)

This folder holds the 3D model's source and the drawings' source, laid out as in the repository (`robot/cad`,
`robot/drawings`, `robot/design/spec.json`), so the scripts find each other here as they do there. It is here because
the workshop's first job is to add the mounting features the printed parts lack (`2-model/MOUNTING-FEATURES.md`), and
that is done in the CAD source, then checked.

What is left out, and why:

- The STEP, STL and `.glb` files of `cad/out/` are in `2-model/`; `build.py` makes them again here.
- The drawings' PNG pages and PDF; `make_all.py` makes them again (the PDF as it stands is `3-drawings/`).
- The development progress notes of each package.

## Order of work after a change to the model

Run from `robot/cad`, then `robot/drawings`, with a Python environment that has cadquery 2.8, trimesh, numpy, scipy,
shapely, networkx, manifold3d and pillow (`cad/README.md`, "Use"; `drawings/README.md`, "Use"):

1. Edit the part in `cad/risha_cad/` (or a figure in `cad/params.json`; never `design/spec.json`).
2. `python build.py` (about 1.5 minutes): makes `cad/out/` again (STEP, STL, `parts.json`).
3. `python views.py`, then `python check.py`: the CAD checks (`CHECK_REPORT.md`).
4. In `robot/drawings`: `python make_all.py` (needs Node with Playwright and its Chromium for the PNG and PDF pages),
   then `python check.py`.
5. Put the new STEP and STL files in place of the ones in `2-model/`, and tell the design team: the repository is the
   official copy, and a changed part is re-checked there.

`spec.json` here is the same file as `1-spec/spec.json` (the bundle's check compares both with the official sha256).
Pages that name other repository records (round records, the landing notes) refer to the repository at the commit
named in `SOURCES.txt`; ask the design team for it.
