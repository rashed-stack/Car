"""Reads the output of budgets.py run on the patched spec (and cad/tip.py's out/tip.json for the cross-check) and writes
the derived-value operations that gen_patch.py --derived adds. Nothing is typed by hand: every 'new' value below is the
'recomputed' figure budgets.py printed, rounded to the precision the spec already uses for that field.

    python3 derive.py <budgets_output.txt> <spec.json patched> <derived.json>
"""
import json, math, re, sys
log = open(sys.argv[1]).read()
spec = json.load(open(sys.argv[2]))
def rec(label):
    m = re.search(r"\] %s: stated [-0-9.]+, recomputed ([-0-9.]+)" % re.escape(label), log)
    if not m:
        raise SystemExit("not found in budgets output: " + label)
    return float(m.group(1))
ops = []
def d(path, new, why):
    ops.append({"path": path, "new": new, "why": why + " (recomputed by budgets.py on the patched spec)", "source": "derived"})
glide = int(rec("mass roll-up: glide")); roll = int(rec("mass roll-up: rollup"))
d("mass_rollup_g.glide", glide, "Glide roll-up after the fender mass change")
d("mass_rollup_g.rollup", roll, "Total roll-up after the fender mass change")
cf = spec["mass_rollup_g"]["contingency_fraction"]
dm = int(math.ceil(roll * (1 + cf)))
d("mass_rollup_g.design_mass", dm, "Design mass = roll-up x (1 + contingency %.2f), rounded up" % cf)
d("mass_g_target", dm, "budgets.py requires the target to equal the design mass")
d("mass_rollup_g.head_share_of_design_mass", round(spec["mass_rollup_g"]["head"] / dm, 3), "Head share of the new design mass")
d("undercarriages.glide.mass_g", int(rec("undercarriages.glide.mass_g")), "Glide undercarriage mass")
d("links[5].mass_g", int(rec("link table: Glide chassis")), "Glide chassis link mass (fenders are on it)")
d("centre_of_mass_mm.sitting", [round(rec("centre of mass sitting, " + a), 1) for a in "xyz"], "Centre of mass sitting")
d("centre_of_mass_mm.standing", [round(rec("centre of mass standing, " + a), 1) for a in "xyz"], "Centre of mass standing")
d("stability.side_tip_standing_deg", round(rec("side tip angle standing"), 1), "Side tip standing on the worst roller row")
d("stability.side_tip_sitting_deg", round(rec("side tip angle sitting"), 1), "Side tip sitting on the worst roller row")
m = re.search(r"^\s+tall\s+\(.*?\)\s+([0-9.]+) deg", log, re.M)
d("stability.side_tip_tall_deg", round(float(m.group(1)), 1), "Side tip tall on the worst roller row")
d("stability.com_inboard_of_wheel_line_mm", round(rec("centre of mass inboard of the wheel line, standing"), 1), "Centre of mass inboard of the wheel line, standing")
d("stability.pad_load_share_sitting", round(rec("pad load share sitting"), 2), "Pad load share sitting")
d("stability.pitch_over_limit_m_s2", round(rec("deceleration that pitches it onto its bow"), 2), "Deceleration that pitches it onto its bow")
d("stability.brake_margin_quasi_static", round(rec("brake margin, quasi-static (closed form)"), 2), "Quasi-static brake margin")
json.dump({"generated_by": "derive.py from budgets.py output " + sys.argv[1], "ops": ops}, open(sys.argv[3], "w"), indent=1)
for o in ops:
    print(o["path"], o["new"])
