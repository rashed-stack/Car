#!/usr/bin/env python3
"""Generate BOM.csv and BOM.md from design/spec.json.

Every figure comes from spec.json at run time. The script asserts that
each line price equals quantity x unit price, that the lines add up to the
spec's group totals and prototype total, that the Wade lines add up to the
spec's Wade total, and that the production lines add up to the spec's
materials figure. The ordering plan (week to order, long lead, spare) is
this document's recommendation, derived from the spec's plan and risk
register; the rules are in ORDER_RULES below.

Usage:  python3 bom.py            (writes BOM.csv and BOM.md next to this file)
        python3 bom.py --check    (asserts only, writes nothing)
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = HERE.parent / "design" / "spec.json"

# (keyword in item name, order week, long lead?, reason). First match wins.
# Reasons quote the spec plan, the risk register or research brief 06.
ORDER_RULES = [
    ("Raspberry Pi 5", "Week 0", True,
     "Brief 06: buy early, memory prices rose three times in 2026; S needs it on day 1"),
    ("Direct-drive hub motor", "Week 0", True,
     "Bench gate G0 in week 1; every figure unverified (spec), so order the spare too"),
    ("STS3215", "Week 0", False, "Servo bench in week 1 (spec plan)"),
    ("XL330", "Week 0", True,
     "Brief 06: sold out at the maker's US store when checked"),
    ("set-up adapters", "Week 0", False, "Servo IDs and baud in week 1"),
    ("Pico 2", "Week 0", False, "Spine firmware v0 in week 2"),
    ("BNO085", "Week 0", False, "On the mule in week 2"),
    ("cliff", "Week 0", False, "On the mule in week 2"),
    ("Omni wheel", "Week 0", False, "On the mule in week 2"),
    ("Filament", "Week 0", False, "Head and test brackets printed from week 1"),
    ("Samsung 50S", "Week 0", False, "First run on battery in week 4; allow shipping of cells"),
    ("protection and balance", "Week 0", False, "Packs are assembled for week 4"),
    ("Cartridge hardware", "Week 0", False, "Packs are assembled for week 4"),
    ("XVF3800", "Week 0", True, "Microphones in the head in week 3; price unverified"),
    ("AMOLED", "Week 0", False, "Eye firmware in week 3"),
    ("VL53L8CX", "Week 1", False, "Depth sensor on the torso, week 4"),
    ("camera", "Week 0", True, "Two candidate split camera modules (section 4.3); check the flex length and the field of view before head v1 in week 3"),
    ("Speaker", "Week 1", False, "Head v1 in week 3"),
    ("USB 2.0 hub", "Week 1", False, "Head v1 in week 3"),
    ("Crest lever", "Week 1", False, "Head v1 in week 3"),
    ("Spine carrier", "Week 1", False, "Spine firmware v0 in week 2"),
    ("charge module", "Week 1", False, "Power board in week 4"),
    ("Buck converters", "Week 1", False, "Power board in week 4"),
    ("Battery monitor", "Week 1", False, "Power board in week 4"),
    ("18 V 4 A boost", "Week 1", False, "Bench gate may remove it (brief 06); still needed for week 6 unless G0 says otherwise"),
    ("Pad electronics", "Week 2", False, "Pad v1 in week 5"),
    ("45 W USB-C adapter", "Week 2", False, "Pad v1 in week 5"),
    ("keel plates", "Week 2", False, "Chassis tub in week 4"),
    ("Body-identity", "Week 2", False, "Identity chip in week 6"),
    ("exhaust fan", "Week 2", False, "Fan noise measured in week 4"),
    ("Active cooler", "Week 0", False, "With the computer"),
    ("RGBW LEDs", "Week 2", False, "Head and torso lights"),
    ("Bearings", "Week 1", False, "Neck rig in week 2"),
    ("Fasteners", "Week 0", False, "Needed from the first print"),
    ("Wire, USB cable", "Week 0", False, "Needed from the mule"),
    ("Pads, felt", "Week 6", False, "Looks-like shell in week 10"),
    ("Filler, primer", "Week 6", False, "Paint in week 10"),
]

SPARE_HINTS = ("spare", "two L packs")


def load():
    return json.loads(SPEC.read_text())


def money(x):
    return f"{x:,.2f}"


def order_for(item):
    for key, week, long_lead, reason in ORDER_RULES:
        if key.lower() in item.lower():
            return week, long_lead, reason
    return "Week 1", False, "No specific need date in the plan"


def check(spec):
    lines = spec["bom_prototype"]
    for r in lines:
        assert abs(r["qty"] * r["unit_usd"] - r["line_usd"]) < 0.005, r
    total = round(sum(r["line_usd"] for r in lines), 2)
    assert abs(total - spec["price"]["prototype_bom_usd"]) < 0.005, (total, spec["price"]["prototype_bom_usd"])
    groups = {}
    for r in lines:
        groups[r["group"]] = round(groups.get(r["group"], 0) + r["line_usd"], 2)
    for g, v in spec["bom_prototype_groups_usd"].items():
        assert abs(groups[g] - v) < 0.005, (g, groups[g], v)
    assert set(groups) == set(spec["bom_prototype_groups_usd"])
    wade = spec["undercarriages"]["wade"]
    for r in wade["bom_prototype"]:
        assert abs(r["qty"] * r["unit_usd"] - r["line_usd"]) < 0.005, r
    wsum = round(sum(r["line_usd"] for r in wade["bom_prototype"]), 2)
    assert abs(wsum - wade["bom_prototype_usd"]) < 0.005, (wsum, wade["bom_prototype_usd"])
    pe = spec["bom_production_estimate"]
    psum = sum(l["usd"] for l in pe["lines"])
    assert psum == pe["materials_usd"], (psum, pe["materials_usd"])
    assert pe["materials_usd"] + pe["assembly_and_test_usd"] == pe["subtotal_usd"]
    assert pe["subtotal_usd"] + pe["factory_margin_usd"] == pe["ex_works_usd"]
    # first-unit budget is the prototype total plus 15%, rounded to USD 10 (MASTER_SPEC section 12; revision C
    # merge patch, price.prototype_first_unit_budget_usd: "Total x 1.15, rounded to 10")
    budget = spec["price"]["prototype_first_unit_budget_usd"]
    assert round(total * 1.15, -1) == budget, (round(total * 1.15, 2), budget)
    # contribution at each landed cost
    per = sum(spec["price"]["per_unit_usd"].values())
    for k, landed in pe["landed_usd"].items():
        c = spec["price"]["retail_usd"] - landed - per
        assert c == spec["price"]["contribution_usd"][k], (k, c)
    unverified = sum(1 for r in lines if not r["verified"])
    return total, groups, wsum, psum, per, unverified


def write(spec, total, groups, wsum, psum, per, unverified):
    lines = spec["bom_prototype"]
    with open(HERE / "BOM.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "group", "quantity", "unit_usd", "line_usd", "verified",
                    "basis", "order_week", "long_lead", "order_reason"])
        for r in lines:
            wk, ll, why = order_for(r["item"])
            w.writerow([r["item"], r["group"], r["qty"], r["unit_usd"], f"{r['line_usd']:.2f}",
                        "yes" if r["verified"] else "no", r["basis"], wk, "yes" if ll else "no", why])
        w.writerow(["TOTAL", "", "", "", f"{total:.2f}", "", "spec price.prototype_bom_usd", "", "", ""])

    p = spec["price"]
    pe = spec["bom_production_estimate"]
    wade = spec["undercarriages"]["wade"]
    out = []
    a = out.append
    a("# Bill of materials\n")
    a("Generated by `bom.py` from [spec.json](../design/spec.json). Do not edit by hand; edit the spec and re-run `python3 bom.py`.\n")
    a("**What this means for you.**\n")
    a(f"- The first robot's parts cost **USD {money(total)}**. Budget **about USD {p['prototype_first_unit_budget_usd']:,}** with 15% for shipping, duty and mistakes (rounded to USD 10).")
    cliff = [r for r in lines if 'cliff' in r['item'].lower()]
    if cliff:
        a(f"- Revision {spec['revision']} has six edge (cliff) sensors, two of them on small side brackets that make the robot 204 mm wide. The edge-sensor lines here: " + "; ".join(f"{r['item']} x {r['qty']}" for r in cliff) + ". The two side sensors and brackets add about USD 16 to the parts (founder decision 21).")
    a(f"- **{unverified} of {len(lines)} lines are unverified** (prices from memory, search summaries or estimates). The week-1 purchasing basket replaces them with real prices.")
    a(f"- The Wade leg kit prototype is a separate **USD {money(wsum)}** (estimate). The STS3250 leg servo price is unverified.")
    a(f"- At 1,000 units the materials estimate is **USD {pe['materials_usd']}** a robot, ex-works USD {pe['ex_works_usd']}. All production lines are estimates.")
    a("- Order the computer, the hub motors, the small head servos and the leg-servo samples in week 0. They are either unmeasured, scarce, or rising in price.\n")
    a("## 1. Prototype parts list (one robot, Glide undercarriage)\n")
    a("| Item | Group | Qty | Unit USD | Line USD | Verified | Basis |")
    a("|---|---|---:|---:|---:|---|---|")
    for r in lines:
        a(f"| {r['item']} | {r['group']} | {r['qty']} | {money(r['unit_usd'])} | {money(r['line_usd'])} | {'yes' if r['verified'] else 'no'} | {r['basis']} |")
    a(f"| **Total** | | | | **{money(total)}** | | |\n")
    a("| Group | USD |")
    a("|---|---:|")
    for g, v in spec["bom_prototype_groups_usd"].items():
        a(f"| {g} | {money(v)} |")
    a(f"| **Total** | **{money(total)}** |\n")
    a(f"Checks run by `bom.py`: every line equals quantity times unit price; the lines add to each spec group total and to the spec total USD {money(p['prototype_bom_usd'])}; the spec's first-unit budget USD {p['prototype_first_unit_budget_usd']:,} is that total plus 15%, rounded to USD 10.\n")
    a("Not in this list (tools on hand): desktop 3D printer, soldering iron, crimper, multimeter, drill, bench supply. See [BUILD_GUIDE.md](BUILD_GUIDE.md).\n")
    a("## 2. Wade leg kit, prototype (designed, not yet built)\n")
    a("| Item | Qty | Unit USD | Line USD | Verified | Basis |")
    a("|---|---:|---:|---:|---|---|")
    for r in wade["bom_prototype"]:
        a(f"| {r['item']} | {r['qty']} | {money(r['unit_usd'])} | {money(r['line_usd'])} | {'yes' if r['verified'] else 'no'} | {r['basis']} |")
    a(f"| **Total** | | | **{money(wsum)}** | | |\n")
    a(f"Spec note on cost: {wade['cost']}\n")
    a("Leg-track computing is separate: about USD 150 of rented GPU time (estimate), or a workstation (not priced in the sources).\n")
    a("## 3. Production estimate at 1,000 units\n")
    a("| Line | USD | Basis |")
    a("|---|---:|---|")
    for l in pe["lines"]:
        a(f"| {l['line']} | {l['usd']} | {l['basis']} |")
    a(f"| **Materials, packaging included** | **{pe['materials_usd']}** | |")
    a(f"| Assembly and test | {pe['assembly_and_test_usd']} | Brief 05: 5-10 for a 15-servo robot (estimate) |")
    a(f"| Subtotal | {pe['subtotal_usd']} | |")
    a(f"| Factory margin | {pe['factory_margin_usd']} | Brief 05: 8-15% (estimate) |")
    a(f"| **Ex-works** | **{pe['ex_works_usd']}** | |")
    lu = pe["landed_usd"]
    a(f"| Landed at 10% / 20% / 35% freight, duty and tariff | {lu['low_10pct']} / {lu['mid_20pct']} / {lu['high_35pct']} | Brief 05 holds 10-35% uncertainty (unverified) |\n")
    a(f"Spec note: {pe['note']}. `bom.py` checks that the lines add to USD {pe['materials_usd']} and that subtotal and ex-works follow.\n")
    a(f"Per-unit costs beyond landed cost (spec `price.per_unit_usd`, total USD {per}): " +
      ", ".join(f"{k.replace('_', ' ').replace('pct', '%')} USD {v}" for k, v in p["per_unit_usd"].items()) + ".\n")
    a("## 4. Ordering plan\n")
    a("This plan is our recommendation, derived from the spec's week plan and risk register. It names no supplier; the parts-list basis column says where each price came from. Order by exact sub-code and record it: the STS3215 comes with different gear materials and the STS3250 as C001 and C002 (brief 06).\n")
    a("### 4.1 Week 0 (before week 1)\n")
    a("| Item | Qty | Long lead | Why now |")
    a("|---|---:|---|---|")
    for r in lines:
        wk, ll, why = order_for(r["item"])
        if wk == "Week 0":
            qty = r["qty"]
            if "camera" in r["item"].lower():
                qty = "2 (the parts list prices 1)"
            a(f"| {r['item']} | {qty} | {'yes' if ll else 'no'} | {why} |")
    a("| Feetech STS3250 samples (leg track) | 4 | yes | Spec plan: four samples ordered before week 1; resellers were out of stock (unverified) |")
    a("| Micro-Fit 3.0 housing and header, one of each (not in the spec parts list; not priced) | 1 | no | Decision 13: check the 3.0 mm pitch on a real housing before the keel plates are cut in week 4 |\n")
    a("### 4.2 Later orders\n")
    a("| Item | Qty | Order by | Why |")
    a("|---|---:|---|---|")
    for r in lines:
        wk, ll, why = order_for(r["item"])
        if wk != "Week 0":
            a(f"| {r['item']} | {r['qty']} | {wk} | {why} |")
    a("| Rest of the Wade kit (section 2) | | Week 4-5 | One leg and the rig are printed in week 6 |")
    a("| Drive for the neck-cable flex rig: a spare servo or small geared motor with a cycle counter (not in the spec parts list; not priced) | 1 | Week 2 | The flex rig starts in week 3 (20,000 cycles through +/-150 degrees) |\n")
    a("### 4.3 Long-lead items\n")
    a("- **Camera**: revision C, like revision B before it, needs a *split* camera module: a small sensor-and-lens head (about 10 x 10 x 10 mm) on a flex cable to a separate USB bridge board (about 32 x 32 mm), because a one-piece board does not fit inside the head. No listing has been chosen; the price line is the revision A estimate (unverified). Order two candidates in week 0 and check the flex length and the field of view (assumed 80 x 60 degrees).")
    a("- **Bill tip cap**: revision C, like revision B before it, has a soft silicone cap (Shore 30A, 4 mm) bonded to the bill tip so the knock stays under its impact limit. It is not a separate line in the parts list; buy a small kit of Shore 30A casting silicone with the paint (estimate, not priced in the spec).")
    a("- **Hub motors**: every figure is unverified and the whole Glide body depends on the week-1 bench. Listings (brief 06) look better than the spec on torque and worse on noise. The spec now carries the listed mass, 260 g each. No source gives its price: the USD 40 each is from memory (unverified) and brief 06 has none, so ask for a written quote with the week-0 order.")
    a("- **STS3250 leg servos**: resellers were out of stock (unverified). Without samples the leg rig (gate L1, week 8) cannot run.")
    a("- **Small head servos (XL330-M288-T)**: sold out at the maker's US store when checked (brief 06).")
    a("- **Robot computer**: brief 06 reports three memory-driven price rises in 2026. The spec lists USD 155; listings give USD 175 (most reports) or USD 130 (one table).")
    a("- **Microphone board (XVF3800)**: price unverified (brief 03); the whole voice path is tested from week 3.\n")
    a("### 4.4 Spares already in the list\n")
    for r in lines:
        if any(h in r["item"] for h in SPARE_HINTS):
            a(f"- {r['item']} (qty {r['qty']})")
    for r in wade["bom_prototype"]:
        if "spare" in r["item"]:
            a(f"- Wade: {r['item']} (qty {r['qty']})")
    a("\nThe hand-built prototype pack is never shipped or left charging unattended, and nothing is soldered or welded to a cell (spec `power`).\n")
    (HERE / "BOM.md").write_text("\n".join(out))


def main():
    spec = load()
    res = check(spec)
    total, groups, wsum, psum, per, unv = res
    print(f"prototype total USD {total:.2f} == spec {spec['price']['prototype_bom_usd']}: OK")
    for g, v in groups.items():
        print(f"  group {g}: {v:.2f} OK")
    print(f"wade total USD {wsum:.2f} == spec {spec['undercarriages']['wade']['bom_prototype_usd']}: OK")
    print(f"production materials USD {psum} == spec {spec['bom_production_estimate']['materials_usd']}: OK")
    print(f"contribution at three landed costs matches spec: OK; unverified lines {unv}/{len(spec['bom_prototype'])}")
    if "--check" not in sys.argv:
        write(spec, *res)
        print("wrote BOM.csv and BOM.md")


if __name__ == "__main__":
    main()
