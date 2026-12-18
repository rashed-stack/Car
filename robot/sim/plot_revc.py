#!/usr/bin/env python3
"""Plot revision B against revision C desk-edge margins (revision B: edge_sweep.json of a revision B run; revision C: results/revc_*.json).

    python plot_revc.py <out.png> [<spin.png>]

The revision B curves need a revision B edge sweep.  Once revision C is installed, results/edge_sweep.json is a revision C run
(0.15 m/s, six sensors), so the revision B sweep is read from results/edge_sweep_revB.json (or the path in RISHA_REVB_EDGE_SWEEP):
copy the revision B sim/results/edge_sweep.json there before the revision C run replaces it.  The script stops if the file it
would plot as revision B was made from another spec revision (its spec stamp says so).
"""
import json
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

R = Path(__file__).resolve().parent / "results"
_bp = os.environ.get("RISHA_REVB_EDGE_SWEEP") or (R / "edge_sweep_revB.json" if (R / "edge_sweep_revB.json").exists() else R / "edge_sweep.json")
_bj = json.loads(Path(_bp).read_text())
_brev = (_bj.get("spec_stamp") or {}).get("revision", "B (no stamp: made before the spec stamp existed)")
if not str(_brev).startswith("B"):
    sys.exit("plot_revc.py: %s was made from spec revision %s, not revision B; copy the revision B edge_sweep.json to "
             "results/edge_sweep_revB.json (see the docstring)" % (_bp, _brev))
B = _bj["sweeps"]
V_B = B["forward_stand"]["speed_m_s"]
st = json.loads((R / "revc_straight.json").read_text())["cases"]
rt = json.loads((R / "revc_retrace.json").read_text())
BLUE, ORANGE, INK, INK2 = "#257de0", "#f47230", "#191919", "#666666"
plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2})
f, ax = plt.subplots(1, 2, figsize=(9.0, 3.4))
clip = lambda v: max(-40.0, v)


def worst_over(p):
    return min(x["worst_mm"] for x in p["by"].values())


a = ax[0]
b = B["forward_stand"]["points"]
a.plot([p["angle_deg"] for p in b], [clip(p["by_delay"]["45"]["worst_mm"]) for p in b], "-", color=ORANGE, lw=2, label="rev B: %.2f m/s, thin ray, 45 ms" % V_B)
c = st["forward"]["points"]
a.plot([p["angle_deg"] for p in c], [worst_over(p) for p in c], "-", color=BLUE, lw=2, label="rev C: 0.15 m/s + side pair, worst of ray/cone, 45/60 ms")
a.plot([0], [9.4], "o", ms=7, mfc="white", mec=ORANGE, mew=2, label="rev B at 0.20 m/s with the 25 deg cone, 60 ms: 9.4 mm square-on (work/explore1.py)")
a.axhline(15, color=INK2, ls="--", lw=1)
a.text(62, 13.6, "rule 15 mm", color=INK2)
a.axhline(0, color=INK, lw=0.6)
a.set_ylim(0, None)
a.set_title("Forward, standing: closest wheel centre to the edge", loc="left", fontsize=9, color=INK)
a.set_xlabel("approach angle (deg; 0 = square-on, 90 = alongside)")
a.set_ylabel("closest approach (mm)")
a.legend(frameon=False, fontsize=7, loc="lower left")
a = ax[1]
b = B["reverse_stand"]["points"]
a.plot([p["angle_deg"] for p in b], [clip(p["by_delay"]["45"]["worst_mm"]) for p in b], "-", color=ORANGE, lw=2, label="rev B: any reverse, thin ray, 45 ms")
c = rt["points"]
a.plot([p["heading_deg"] for p in c], [worst_over(p) for p in c], "-", color=BLUE, lw=2, label="rev C: reverse only back along the path, cone, 45/60 ms")
a.axhline(10, color=INK2, ls="--", lw=1)
a.text(95, 7.5, "rule 10 mm", color=INK2)
a.axhline(0, color=INK, lw=0.6)
a.set_title("Reversing, standing", loc="left", fontsize=9, color=INK)
a.set_xlabel("angle of the path to the edge (deg; over 90 = path led away from it)")
a.legend(frameon=False, fontsize=7, loc="lower right")
for a in ax:
    a.grid(axis="y", color="#e6e6e6", lw=0.6)
    a.spines[["top", "right"]].set_visible(False)
f.suptitle("Desk-edge margins, revision B against the revision C proposal (simulation)", fontsize=9, color=INK)
f.tight_layout()
f.savefig(sys.argv[1], dpi=130)
print("wrote", sys.argv[1])

# second figure: turning on the spot, closest approach by approach angle (60 ms, cone)
if len(sys.argv) > 2:
    def curve(name):
        d = json.loads((R / name).read_text())
        p = [q for q in d["points"] if "60ms_cone" in q["by"]]
        return [q["approach_deg"] for q in p], [clip(q["by"]["60ms_cone"]["worst_mm"]) for q in p]
    f2, a = plt.subplots(figsize=(6.4, 3.4))
    for name, lab, col, ls in (("revc_spin_65_slope7_rejected.json", "65 deg/s, 7 deg slope towards the edge", ORANGE, "-"),
                               ("revc_spin.json", "rev C: 50 deg/s, level", BLUE, "--"),
                               ("revc_spin_slope_1.99_dir0.json", "rev C: 50 deg/s, 1.99 deg slope towards the edge", BLUE, ":"),
                               ("revc_spin_slope_7_dir0.json", "rev C: 30 deg/s (slope mode), 7 deg towards the edge", BLUE, "-")):
        x, y = curve(name)
        a.plot(x, y, ls, color=col, lw=2, label=lab)
    a.axhline(10, color=INK2, ls="--", lw=1)
    a.text(78, 11, "rule 10 mm", color=INK2)
    a.axhline(0, color=INK, lw=0.6)
    a.set_title("Turning on the spot beside an edge, friction 0.3-0.8, 60 ms, 25 deg cone (worst of mass, friction, phase)", loc="left", fontsize=8, color=INK)
    a.set_xlabel("approach angle of the tail path to the edge (deg)")
    a.set_ylabel("closest wheel contact to the edge (mm)")
    a.set_ylim(-35, 25)
    a.legend(frameon=False, fontsize=7, loc="center left", bbox_to_anchor=(0.0, 0.42))
    a.grid(axis="y", color="#e6e6e6", lw=0.6)
    a.spines[["top", "right"]].set_visible(False)
    f2.tight_layout()
    f2.savefig(sys.argv[2], dpi=130)
    print("wrote", sys.argv[2])
