# Prepared outputs kept in the repository (2026-12-17; fix round 2026-12-18)

**In short.** The landing of revision C saves about 3 h 15 min of computer time by copying in two sets of finished outputs
instead of making them again: the 3D model files (a 32-minute rebuild) and the simulation results (a 2 h 45 min sweep).
Until today both sets were kept only in temporary folders on the test machine, which may be cleared. They are now also kept
here, in `design/rev-c/apply/`, as two archives. A landing no longer needs any temporary folder for them. Nothing in an
official package changed; no limit, speed, time budget or movement changed. Nothing ran on hardware. One thing a landing
team must still bring itself: the Python tools for steps 8 and 10 (section "Tools a landing team must install").

## The two archives

| Archive | What it holds | sha256 | Size | Checked with |
|---|---|---|---|---|
| `cad/cad-outputs-revC.tar.gz` | the 155 files that step 7's shortcut copies: `cad/CHECK_REPORT.md`, `cad/PRINT_GUIDE.md` and 153 files under `cad/out/` (24,375,193 bytes unpacked), paths relative to `robot/` | `8a45a1ba2b3ead4d52e0803496c251fc6939ebc65b0b178cc42192a7613fe183` | 7,895,456 bytes | `cad/logs/cad_generated.sha256` (155 files) |
| `sim/sim-outputs-revC-close5.tar.gz` | the 97 files that step 10 unpacks inside `sim/`: `results/`, `models/`, `media/`, `SIM_REPORT.md`, `wade_rl/smoke_test_result.json` | `2807154223509a8f87d3d32ef74887e4543742b4c211869ff31a8552b7c9effc` | 3,253,730 bytes | `sim/logs/sim_generated.sha256` (97 files) |

**Where they come from.** The 3D model outputs were made by the body lane on 2026-12-16 (files dated 00:22 to 00:55 UTC in
its tree `scratchpad/revc/install-body/robot`) from the labelled spec `7c9fa276...` and `cad.diff` `6d6cf242...`; the first
body checker rebuilt them from clean the same day (32 minutes, ended 07:47 UTC) and got every figure the same
(`../PROGRESS-install-body-check.md`, line 9; `CHECK-BODY.md` section 2). The archive was built from that tree on
2026-12-17 holding exactly the 155 files of the hash list, reproducibly (sorted names, fixed date 2026-12-16 00:00 UTC, owner
and group 0, gzip without a time stamp): two builds were byte-identical, and unpacked into an empty folder it gave 155 of 155
OK. The simulation sweep ran on 2026-12-16 from 03:41 to 06:22 UTC (`sim/logs/sim_chain.txt`, lines 1 and 7) on the same
spec `7c9fa276...`; every result carries that spec stamp. The archive is the close5-body lane's file of 2026-12-17 (report
regenerated, 96 of 97 files the same bytes as the sweep's), copied byte for byte.

## The fallback: what a landing team runs when the temporary folders are gone

Run from `robot/` in `bash` (the `comm` lines use `<( )`), at the same point as the guide's own commands. The temporary
folders are not named anywhere below.

**Step 7** (after `cad/REGENERATE.md` sections 0 and 1; in place of the comparison block of `LANDING.md` step 7 and the
commands of `cad/REGENERATE.md` section 4):

```sh
CA=design/rev-c/apply/cad/cad-outputs-revC.tar.gz
sha256sum $CA                                   # 8a45a1ba2b3ead4d52e0803496c251fc6939ebc65b0b178cc42192a7613fe183
tar -tzf $CA | wc -l                            # 155
comm -23 <(find cad -type f ! -path 'cad/out/*' ! -path '*/__pycache__/*' ! -path '*/.pytest_cache/*' | LC_ALL=C sort) <( (sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/cad/base.sha256; sed -n 's/^+++ b\/\([^\t]*\).*/\1/p' design/rev-c/apply/cad/cad.diff) | LC_ALL=C sort -u)   # prints nothing
tar -xzmf $CA                                   # exit 0
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -v ': OK$'         # prints nothing
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -c ': OK$'         # 155
grep -m1 -o '32 pass, 1 findings (WARN), 0 fail' cad/CHECK_REPORT.md                     # 32 pass, 1 findings (WARN), 0 fail
```

The `comm` line prints any file in the patched `cad/` (outside `cad/out/`) that is neither in the bundle's base list nor
made by `cad.diff`; it must print nothing. `-m` gives the unpacked files the time of unpacking, so that step 8's
`make_all.py` sees `cad/out/parts.json` as newer than `drawings/views/partviews.json.gz` and remakes the part views (its
line "gen_views: 67 parts" must print; `drawings/REGENERATE.md` section 2).

**Step 10** (after step 9; in place of the `R=`, `A=`, `diff -rq` and `cmp` lines of `LANDING.md` step 10 **and of the
block after them**, which uses `$A`: this fallback holds that block with `$SA`, so run the block below instead of both):

```sh
SA=$PWD/design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz
comm -23 <(find sim -type f ! -path 'sim/results/*' ! -path 'sim/models/*' ! -path 'sim/media/*' ! -name SIM_REPORT.md ! -name smoke_test_result.json ! -name MUJOCO_LOG.TXT ! -path '*/__pycache__/*' ! -path '*/.pytest_cache/*' | LC_ALL=C sort) <( (sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/sim/base.sha256; sed -n 's/^+++ b\/\([^\t]*\).*/\1/p' design/rev-c/apply/sim/sim.diff) | LC_ALL=C sort -u)   # prints nothing
sha256sum $SA                                   # 2807154223509a8f87d3d32ef74887e4543742b4c211869ff31a8552b7c9effc
rm -rf sim/results && mkdir sim/results
(cd sim && tar xzf $SA)                                                                           # exit 0
(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 | grep -v ': OK$')    # prints nothing (97 files OK)
export MUJOCO_GL=egl
cd sim
nice -n 19 python make_report.py | tail -1       # spec stamp: 0 of 52 results run with other spec values or unstamped
nice -n 19 python -m pytest -q -p no:cacheprovider tests | tail -1                                # 52 passed, 2 xfailed
cd ..
```

From `sha256sum $SA` on, these are the guide's own lines with `$SA` for `$A`.

**Proved on 2026-12-17 (23:52 to 23:54 UTC)** on a fresh copy of the official tree (no caches, no
`persona/evals/heldout_r9`), design step first, then cad, drawings and sim, with the guide's `IB`, `R` and `A` set to paths
that do not exist: 155 of 155 OK; "32 pass, 1 findings (WARN), 0 fail"; drawings `make_all.py` exit 0 with "gen_views: 67
parts", `check.py` **155 passed, 0 failed, 0 warnings** (width "spec 204, CAD 204.4"); 97 of 97 OK; "spec stamp: 0 of 52";
**52 passed, 2 xfailed**; `SIM_REPORT.md` rewritten byte for byte (`214767d5...`); both `comm` lines printed nothing, and the
cad one printed a planted extra file. Script and log: `cad/logs/keep_outputs_proof.sh` and `cad/logs/keep_outputs_proof.log`.

## What the fallback cannot do

The guide's comparisons (`diff -rq` and `cmp` in steps 7 and 10) compare the patched `cad/` and `sim/` text trees and
`design/spec.json` with the private trees the outputs were made in. Without those trees they cannot run. What they added:

- **The patched code equals the code the outputs were made from.** Without the private trees this rests on: the base check
  of step 0 (every listed file of the official `cad/` and `sim/` unchanged since the bundles were made), `patch` exit 0
  with no `.rej`, the sha256 that `cad/REGENERATE.md` section 1 gives for three patched files, and the new `comm` lines
  (no extra file). Together these give the same patched text the comparison saw. Covered.
- **The spec equals the private trees' spec.** Covered by `sha256sum design/spec.json` = `7c9fa276...` (section 0 of both
  guides; the private trees hold that same file). For the simulation the stamp check also proves it result by result.
- **The private tree's outputs belong to that code.** The comparisons never checked this either: they compared text, not
  outputs. The tie between the archives and the code is the hash lists, made from those trees when the bundles were made, and
  the record run on 2026-12-17 while the trees still existed (part 2 of `cad/logs/keep_outputs_proof.log`): the guide's own
  comparisons exit 0 against `install-body`, `install-body-check` and `close5-body`, the landed `cad/out/` equals the body
  lane's, and the landed `sim/` equals the close5-body tree, outputs included.

**The remaining risk.** For the simulation, a landing re-checks the outputs against the spec (the stamps) and the tests. For
the 3D model, no landing command remakes the outputs from the code: the drawings check (155 checks, width 204.4 against 204)
and `CHECK_REPORT.md` are the only checks of the model's content, and that report is itself one of the copied files. If the
code were ever to change, only a rebuild (32 minutes) would show its effect. **A rebuild does not give byte-identical
files**: the first body checker's clean rebuild of 2026-12-16 (`scratchpad/revc/install-body-check/robot`), checked
against `cad/logs/cad_generated.sha256` on 2026-12-18, fails 101 of the 155 files (all 91 files of `out/step/`, the three
assembly STEP files, 6 other files of `out/` and `CHECK_REPORT.md`). In 98 of them only time-stamp or run-time lines
differ (the STEP header's date, "Run time 42 s" against "60 s", "file written" times, `"seconds"`); in the three assembly
STEP files the colour records at the end of the file (the last 1.0 to 1.3 % of its lines) are also written in another order, with the same
130 coloured items and the same colours, and every line before them is the same apart from the header's date (line 4). The figures are the same (`CHECK-BODY.md`
section 2). So after any rebuild the hash list will not pass: make it again from the rebuilt files and compare the
figures (`CHECK_REPORT.md`, the drawings check), not the bytes. **The simulation results rest on records in the same
way for the code:** each result's stamp covers the spec values the simulation reads (`sim/simlib.py`, `STAMP_PATHS`),
not the simulation code, so the stamp check proves that the results fit the spec, while their tie to the code they were
run with rests on the hash list and the record run above.

## Tools a landing team must install (added 2026-12-18)

The outputs are in the repository; the tools that run steps 8 and 10 are not. On the test machine they are:

| Tool | Used by | Where it is on the test machine | Temporary folder? |
|---|---|---|---|
| plain `python3` with pytest and numpy | steps 0 to 6, step 1's design check | system Python | no |
| "Py-cad" / "Py-sim": Python 3.13 with CadQuery, MuJoCo, trimesh and 57 other packages | step 8 (drawings), step 10 (`make_report.py`, sim tests); a 3D model rebuild | `scratchpad/cadenv`, 1.8 GB, made with `uv` on `/usr/local/bin/python3.13` (CPython 3.13.18) | **yes** |
| an EGL graphics library (`libEGL.so.1`, for `MUJOCO_GL=egl`) | step 10 | `/lib/x86_64-linux-gnu` (system) | no |
| Node 22 with Playwright 1.63.0 | step 8 (PNG and PDF of the drawings) | Node `/opt/node22`; Playwright `/opt/node-tools/node_modules` (`NODE_PATH`) | no |
| Playwright's Chromium | step 8 | `/opt/pw-browsers`, found through the machine setting `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers` (no guide named it before) | no |

**If `scratchpad/cadenv` is gone, or on another machine,** install Py-cad / Py-sim before step 8, outside `robot/`
(here `$HOME/py-revc`). The list below is the complete package list of the environment every proof used (`uv pip freeze`
of `scratchpad/cadenv`, 60 packages, 2026-12-18). It is the whole environment, not a minimum: some packages (for example
`vtk`, `trame`, `casadi`) may not be needed, but no run without them was made. Needs Python 3.13 and `uv` (0.11.32 here).

```sh
cat > $HOME/py-revc-requirements.txt <<'REQ'
aiohappyeyeballs==2.7.1
aiohttp==3.14.5
aiosignal==1.4.0
attrs==26.1.0
cadquery==2.8.0
cadquery-ocp==7.9.3.1.1
cadquery-ocp-proxy==7.9.3.1.1
casadi==3.8.2
contourpy==1.4.0
cycler==0.12.1
ezdxf==1.4.5
fonttools==4.69.1
frozenlist==1.8.0
glfw==2.11.0
idna==3.20
iniconfig==2.3.1
kiwisolver==1.5.1
llvmlite==0.50.0
manifold3d==3.5.5
mapbox-earcut==2.1.0
matplotlib==3.11.2
more-itertools==11.2.1
msgpack==1.2.4
mujoco==4.0.1
mujoco-core==4.0.1
mujoco-studio==4.0.1
mujoco-studio-wasm==4.0.1
multidict==7.2.1
multimethod==1.12
networkx==3.7
nlopt==2.11.0
numba==0.68.1
numpy==2.5.5
packaging==26.4
pillow==13.0.0
pluggy==1.7.0
propcache==0.5.4
pygments==2.21.0
pyopengl==3.1.10
pyparsing==3.3.3
pytest==9.2.0
python-dateutil==4.0.0
pyyaml==6.0.4
runtype==0.5.3
scipy==1.18.1
shapely==2.2.0
trame==4.0.0
trame-client==4.1.4
trame-common==1.3.0
trame-components==2.5.0
trame-server==4.1.3
trame-vtk==2.11.17
trame-vuetify==3.3.0
trimesh==5.2.2
typing-extensions==4.16.0
tzdata==2026.6
vtk==9.6.2
websockets==17.4
wslink==2.6.0
yarl==1.25.1
REQ
uv venv --python 3.13 $HOME/py-revc
uv pip install --python $HOME/py-revc/bin/python -r $HOME/py-revc-requirements.txt      # "Installed 60 packages"
export PATH=$HOME/py-revc/bin:$PATH                                                      # then `python` is Py-cad / Py-sim
python -c 'import cadquery, mujoco, trimesh; print(cadquery.__version__, mujoco.__version__, trimesh.__version__)'   # 2.8.0 4.0.1 5.2.2
```

For the drawings, also set (beside `NODE_PATH` of `LANDING.md` step 8) `export PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`
on the test machine; on another machine, point it at an installed Playwright Chromium (`npx playwright install chromium`
with Playwright 1.63.0; not tried here).

**What it costs, and what was tested.** The download is about 501 MB (500,711,079 bytes: the size log's total of 500,114,330 bytes for 58 packages plus its two
extra lines, 248,539 and 348,210 bytes; these are the sizes the package index
gives for the 60 wheels for Python 3.13 on 64-bit Linux, read on 2026-12-18; `vtk` 146 MB, `casadi` 93 MB, the CadQuery
kernel 68 MB, `llvmlite` 60 MB, `scipy` 35 MB); installed it takes 1.8 GB of disk. The download time is that size
divided by the line speed: about 40 seconds at 100 Mbit/s, about 7 minutes at 10 Mbit/s (arithmetic, not measured);
unpacking 1.8 GB after a fresh download adds time that was not measured.

**Tested:** on 2026-12-18 the block above was run as written (with an empty test `HOME` and this machine's package cache, so nothing large was downloaded): exit 0, "Installed 60 packages", the import line printed
"2.8.0 4.0.1 5.2.2", 6 s in all, and `uv pip freeze` of the new environment equals the list
(`scratchpad/revc/keep-outputs/fix/logs/k02_install_block.log`). An install of the same list with `--offline` made the
environment used below, and the whole proof of steps 7 to 10 was run again with that new environment first on `PATH` and
`PLAYWRIGHT_BROWSERS_PATH` set: every result came out as before (next paragraph). **Not tested:** the download from the
internet, `pip` instead of `uv`, a machine other than this one, and the Playwright Chromium install.

**Proved again on 2026-12-18 (00:10:54 to 00:11:46 UTC)**, fresh copy of the official tree, `IB`, `R` and `A` pointed at
paths that do not exist, the new environment in place of `scratchpad/cadenv`: 155 of 155 OK; "32 pass, 1 findings
(WARN), 0 fail"; drawings `make_all.py` exit 0, "gen_views: 67 parts", `check.py` **155 passed, 0 failed, 0 warnings**
("spec 204, CAD 204.4"); 97 of 97 OK; "spec stamp: 0 of 52"; **52 passed, 2 xfailed**; `SIM_REPORT.md` rewritten byte
for byte. A trace of every file the run opened shows 0 opens under `scratchpad/cadenv` and 0 under the three temporary
output folders. Script and log: `scratchpad/revc/keep-outputs/fix/scripts/fix_proof.sh`, `.../fix/logs/fix_proof.log`.

No other file of steps 7 to 10 was read from a temporary folder (the cad, drawings and sim code holds no such path).

**Update 2026-12-18 (round 6, B203).** From round 6 on, two files of the official `sim/` differ from the kept archive
`sim/sim-outputs-revC-close5.tar.gz` and its hash list `sim/logs/sim_generated.sha256`, which stay as the record of what
was landed: `sim/SIM_REPORT.md` (sha256 `ae4fdef70898ea8e...`) and `sim/results/revc_claims.json` (`db429b24e0bcfe22...`);
only their wording changed (`sim/VERIFICATION.md`, update of 2026-12-18). Step 10 above still works as written: the hash
check runs right after unpacking, and its `make_report.py` line then writes both files again from the stored results
with the round 6 code. The desk-edge clip (`sim/media/desk_edge_stop.mp4` and `.jpg`) was not changed in round 6.
