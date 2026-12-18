"""Write integration/collision_free.json from a CAD gap map (tools/gapmap.py output).

The collision-free head pitch is measured on the CAD, not copied from limits.json or the spec's
envelope, so that the integration checks do not share the figure with the code they check (review I-1,
P-10). Rule, for each whole degree of H2 from 0 outwards in both directions:
  - the smallest gap over every head yaw H1 and head roll H3 of the map is at least the clearance the
    spec asks for between the neck-top parts and the head parts (spec.json
    safety_limits.neck_head_keepout.head_clearance.rule, "at least X mm apart"), and
  - H2 lies inside the joint's soft range (the spec joint table's H2 range less the joint margin of
    safety_limits.joint_range: a pitch the spine can never command is not part of the range).
The band stops at the first degree that fails. The file also keeps the worst gap at each degree.

    python3 integration/tools/make_collision_free.py GAPMAP.json [--spec design/spec.json] [--out FILE] [--check]

--check rebuilds the file in memory and exits 1 when it differs from the file on disk.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
INTEG = os.path.abspath(os.path.join(HERE, ".."))
ROBOT = os.path.abspath(os.path.join(INTEG, ".."))


def spec_figures(spec: dict) -> dict:
    sl = spec["safety_limits"]
    rule = sl["neck_head_keepout"]["head_clearance"]["rule"]
    m = re.search(r"at least (\d+(?:\.\d+)?) mm apart", rule)
    if not m:
        raise SystemExit("head_clearance.rule gives no 'at least X mm apart' figure")
    m2 = re.search(r"less (\d+(?:\.\d+)?) degrees", sl["joint_range"])
    if not m2:
        raise SystemExit("safety_limits.joint_range gives no 'less X degrees' margin")
    j = next(x for x in spec["joints"] if x["name"].startswith("H2"))
    margin = float(m2.group(1))
    return {"min_gap_mm": float(m.group(1)), "soft_min_deg": j["range_deg"][0] + margin,
            "soft_max_deg": j["range_deg"][1] - margin}


def build(gapmap: dict, spec: dict, gapmap_bytes: bytes) -> dict:
    f = spec_figures(spec)
    worst: dict[float, tuple[float, str]] = {}
    for r in gapmap["rows"]:
        h2 = float(r["H2"])
        if h2 not in worst or r["gap_mm"] < worst[h2][0]:
            worst[h2] = (r["gap_mm"], r["pair"])
    if 0.0 not in worst:
        raise SystemExit("the gap map has no H2 = 0 row")

    def ok(h2):
        return h2 in worst and worst[h2][0] >= f["min_gap_mm"] and f["soft_min_deg"] <= h2 <= f["soft_max_deg"]
    if not ok(0.0):
        raise SystemExit("H2 = 0 is not collision-free in this gap map")
    hi = 0.0
    while ok(hi + 1.0):
        hi += 1.0
    lo = 0.0
    while ok(lo - 1.0):
        lo -= 1.0
    rev = str(spec.get("revision"))
    if gapmap.get("spec_revision") not in (None, rev):
        raise SystemExit(f"the gap map was made on revision {gapmap.get('spec_revision')} CAD, the spec is {rev}")
    h1s = sorted({float(r["H1"]) for r in gapmap["rows"]})
    h3s = sorted({float(r["H3"]) for r in gapmap["rows"]})
    return {
        "about": ("Head pitch H2 range free of collisions on the revision " + rev + " head, measured on the CAD "
                  "(integration/tools/gapmap.py, the poses lane's gap map) and written by "
                  "integration/tools/make_collision_free.py. Kept apart from limits.json and the brain so that the "
                  "integration checks do not share the figure with the code they check (review I-1, P-10). Rebuild "
                  "it at every spec revision (integration/README.md)."),
        "applies_while_spec_revision_starts_with": rev,
        "H2_min_cdeg": int(round(lo * 100)),
        "H2_max_cdeg": int(round(hi * 100)),
        "rule": {"min_gap_mm": f["min_gap_mm"], "soft_range_deg": [f["soft_min_deg"], f["soft_max_deg"]],
                 "basis": "each whole degree from 0 outwards: worst gap over the map's H1 and H3 at least min_gap_mm "
                          "(spec head_clearance.rule) and inside the joint's soft range (spec joint table less the "
                          "joint_range margin); the band stops at the first degree that fails"},
        "source": {"gapmap_sha256": hashlib.sha256(gapmap_bytes).hexdigest(), "H1_deg": h1s, "H3_deg": h3s,
                   "closest_pair": sorted({p for _, p in worst.values()})},
        "worst_gap_mm_by_H2_deg": {f"{k:g}": worst[k][0] for k in sorted(worst)},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("gapmap")
    ap.add_argument("--spec", default=os.path.join(ROBOT, "design", "spec.json"))
    ap.add_argument("--out", default=os.path.join(INTEG, "collision_free.json"))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    raw = open(a.gapmap, "rb").read()
    d = build(json.loads(raw), json.load(open(a.spec)), raw)
    text = json.dumps(d, indent=1) + "\n"
    if a.check:
        same = os.path.exists(a.out) and open(a.out).read() == text
        print(f"{a.out}: {'matches' if same else 'DIFFERS from'} the gap map")
        return 0 if same else 1
    open(a.out, "w").write(text)
    print(f"wrote {a.out}: revision {d['applies_while_spec_revision_starts_with']}, H2 {d['H2_min_cdeg']} to "
          f"{d['H2_max_cdeg']} cdeg (gap at least {d['rule']['min_gap_mm']} mm, soft range "
          f"{d['rule']['soft_range_deg']} deg)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
