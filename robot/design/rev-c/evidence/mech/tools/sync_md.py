"""Brings the part-row and joint-origin cells and the headline mass / tip / centre-of-mass figures of a PRIVATE copy of
MASTER_SPEC.md in line with a patched spec.json, so budgets.py's agreement checks test the patch and not the prose.
Every new figure is read from the patched spec; old figures from revision B. Prose describing the changes is NOT
rewritten (that is the editor's job and is listed in MECH.md).

    python3 sync_md.py <spec revB> <spec patched> <MASTER_SPEC.md to edit in place>
"""
import json, re, sys
A = json.load(open(sys.argv[1])); B = json.load(open(sys.argv[2])); md = open(sys.argv[3]).read()
g = lambda v: "%g" % v
n = 0
pa = {p["name"]: p for p in A["parts"]}
for q in B["parts"]:
    o = pa.get(q["name"])
    if not o or (o["bbox_mm"], o["position_mm"], o["mass_g"]) == (q["bbox_mm"], q["position_mm"], q["mass_g"]):
        continue
    cell = lambda p: "| %s x %s x %s | (%s, %s, %s) | %s |" % tuple(g(v) for v in p["bbox_mm"] + p["position_mm"] + [p["mass_g"]])
    pat = re.compile(r"^(\| %s \|.*)%s(\s*)$" % (re.escape(q["name"]), re.escape(cell(o))), re.M)
    md, k = pat.subn(lambda m: m.group(1) + cell(q) + m.group(2), md); n += k
    print("part row %-28s %d" % (q["name"], k))
ja = {j["name"]: j for j in A["joints"]}
for j in B["joints"]:
    o = ja[j["name"]]["origin_mm"]
    if o == j["origin_mm"]:
        continue
    pat = re.compile(r"^(\| %s \|.*)\(%s, %s, %s\)" % ((re.escape(j["name"]),) + tuple(g(v) for v in o)), re.M)
    md, k = pat.subn(lambda m: m.group(1) + "(%s, %s, %s)" % tuple(g(v) for v in j["origin_mm"]), md); n += k
    print("joint %-28s %d" % (j["name"], k))
MA, MB = A["mass_rollup_g"], B["mass_rollup_g"]
SA, SB = A["stability"], B["stability"]
CA, CB = A["centre_of_mass_mm"], B["centre_of_mass_mm"]
rep = [("%d g design (%d g roll-up" % (MA["design_mass"], MA["rollup"]), "%d g design (%d g roll-up" % (MB["design_mass"], MB["rollup"])),
       ("Side tip %s degrees standing, %s sitting, %s tall" % (SA["side_tip_standing_deg"], SA["side_tip_sitting_deg"], SA["side_tip_tall_deg"]),
        "Side tip %s degrees standing, %s sitting, %s tall" % (SB["side_tip_standing_deg"], SB["side_tip_sitting_deg"], SB["side_tip_tall_deg"])),
       ("%s degrees standing, %s degrees sitting" % (SA["side_tip_standing_deg"], SA["side_tip_sitting_deg"]),
        "%s degrees standing, %s degrees sitting" % (SB["side_tip_standing_deg"], SB["side_tip_sitting_deg"])),
       ("%s degrees in the tall pose. Support is taken at the contact centres with the tail wheel as a point, the conservative reading" % SA["side_tip_tall_deg"],
        "%s degrees in the tall pose. Support is taken at the contact centres with the tail wheel on its roller row away from the tip (6.5 mm off the centreline), the worst case" % SB["side_tip_tall_deg"]),
       ("sitting (%s, %s, %s), standing (%s, %s, %s)" % tuple(g(v) for v in CA["sitting"] + CA["standing"]),
        "sitting (%s, %s, %s), standing (%s, %s, %s)" % tuple(g(v) for v in CB["sitting"] + CB["standing"])),
       ("(" + A["safety_limits"]["neck_head_keepout"]["summary"] + ")", "(" + B["safety_limits"]["neck_head_keepout"]["summary"] + ")"),
       ("The head is %.1f%% of de" % (100 * MA["head_share_of_design_mass"]), "The head is %.1f%% of de" % (100 * MB["head_share_of_design_mass"]))]
for a, b in rep:
    k = md.count(a)
    md = md.replace(a, b); n += k
    print("text %-70s %d" % (a[:70], k))
open(sys.argv[3], "w").write(md)
print("replacements:", n)
