"""Plan view of cad/cliff.py results (left side): candidates clear in standing and tall, by category and mount, with the
wheel contact points and the trial pod. Usage: python cliffpic.py <cliff-study.json> <out.png>"""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
d = json.load(open(sys.argv[1]))
fig, ax = plt.subplots(figsize=(9, 6.4))
mk = {"behind": "s", "outboard": "^", "ahead-outboard": "o", None: "."}
for c in d["candidates"]:
    ok = c["stand"]["clear"] and c["tall"]["clear"] and c["body_hits_wheel_or_arm_over_hip_range_mm3"] <= d["block_mm3"]
    x, y, _ = c["chassis_xyz_mm"]
    if not ok:
        ax.plot(x, y, "x", color="#bbbbbb", ms=4)
        continue
    col = "#1a7f37" if c["mount"].startswith("flush") else "#0969da"
    ax.plot(x, y, mk[c["category"]], color=col, ms=6 if c["category"] else 3, mfc=col if c["category"] else "none")
for p, s in (("stand", "standing"), ("tall", "tall")):
    w = d["poses"][p]["wheel_contact_left_mm"]
    ax.plot(w[0], w[1], "k*", ms=12)
    ax.annotate("wheel contact, %s" % s, (w[0], w[1]), xytext=(-30, -22 if p == "stand" else 14), textcoords="offset points", fontsize=8)
ax.add_patch(plt.Rectangle((96.0, 74.5), 11.5, 11.0, fill=False, lw=1.5, ec="#cf222e"))
ax.annotate("trial pod, face (102.5, 80, 12)", (107.5, 85.5), xytext=(5, 12), textcoords="offset points", fontsize=8, color="#cf222e")
ax.plot(100, 84, "D", mfc="none", mec="#cf222e", ms=7)
ax.annotate("spec bow sensor (100, 84, 24)", (100, 84), xytext=(-150, 16), textcoords="offset points", fontsize=8, color="#cf222e")
ax.axhline(88, color="k", lw=0.6, ls=":"); ax.text(-15, 89, "body side y 88 (spec width 176)", fontsize=7)
from matplotlib.lines import Line2D
h = [Line2D([], [], ls="", marker="s", color="#0969da", label="behind"), Line2D([], [], ls="", marker="^", color="#0969da", label="outboard"),
     Line2D([], [], ls="", marker="o", color="#0969da", label="ahead-outboard (needs a pod or bracket)"),
     Line2D([], [], ls="", marker="o", color="#1a7f37", label="ahead-outboard, flush in the trial pod"),
     Line2D([], [], ls="", marker=".", color="#0969da", label="clear, outside the three categories"),
     Line2D([], [], ls="", marker="x", color="#bbbbbb", label="view blocked or body hits the wheel sweep")]
ax.legend(handles=h, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)
ax.set_aspect("equal"); ax.grid(True, lw=0.3); ax.set_xlabel("x mm (forward), chassis frame"); ax.set_ylabel("y mm (left)")
ax.set_title("Downward cliff sensor faces near the left drive wheel with a clear %.1f deg half-angle view of the floor\n"
             "standing and tall (cad/cliff.py); right side mirrors" % d["cone_half_angle_deg"], fontsize=9)
fig.tight_layout(); fig.savefig(sys.argv[2], dpi=100); print(sys.argv[2])
