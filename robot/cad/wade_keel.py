"""Revision C (mech lane, P1, Wade side): can each keel screw be driven straight up from below with the Wade leg kit
fitted, battery removed? Same column test as check.py keel_screw_access (8 mm driver column, contact rule), applied to
the Wade envelope model (wade parts in parts.json) from below the feet up to the underside of the Wade keel plate.

    python wade_keel.py        (after build.py with Wade; writes out/wade-keel.json)

The Wade model is envelope level: the pelvis frame is drawn as its deck plate only, which has no screw holes, so any
column through it is reported separately as 'needs a clearance hole in the deck' (a drawing change, not a clash).
"""
from __future__ import annotations

import json
import os
import sys

sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as C  # noqa: E402
from risha_cad import export  # noqa: E402
from risha_cad.core import SPEC, PARAMS  # noqa: E402

REMOVED = ("battery_S",)


def main():
    table = json.load(open(os.path.join(C.OUT, "parts.json")))
    rows = table.get("wade_parts", [])
    if not rows:
        print("no Wade parts in parts.json (build without --no-wade)")
        return 1
    meshes = export.load_mesh_cache(os.path.join(C.TMP, "meshes.npz"))
    pm = {r["name"]: C.union([C.to_manifold(meshes[b["mesh_key"]]) for b in r["bodies"]]) for r in rows}
    by = {r["name"]: r for r in rows}
    dd = PARAMS.get("keel_access", {}).get("driver_column_d", 8.0)
    glo = by["keel_plate_wade"]["bbox_mm"]["min"][2]
    zmin = min(r["bbox_mm"]["min"][2] for r in rows) - 5.0
    out = {"generated_by": "cad/wade_keel.py", "driver_column_d_mm": dd, "removed": list(REMOVED), "keel_plate_underside_z": glo, "screws": []}
    bad = 0
    for x, y in SPEC["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"]:
        col = C._cyl(x, y, zmin, glo - 0.05, dd / 2)
        hits, deck = {}, None
        for r in rows:
            if r["name"] in REMOVED or r["name"].startswith("keel_plate") or r["kind"] in ("soft", "visual"):
                continue
            v = C.touching(col, pm[r["name"]])
            if v:
                if r["name"] == "pelvis_frame":
                    deck = round(v, 1)
                else:
                    hits[r["name"]] = round(v, 1)
        # side clearance: the gap from the column to the nearest hip yaw servo
        gaps = {}
        for r in rows:
            if r["name"].startswith("servo_hip_yaw"):
                lo, hi = r["bbox_mm"]["min"], r["bbox_mm"]["max"]
                dx = max(lo[0] - x, 0, x - hi[0])
                dy = max(lo[1] - y, 0, y - hi[1])
                gaps[r["name"]] = round(max((dx ** 2 + dy ** 2) ** 0.5 - dd / 2, -1.0), 1)
        bad += bool(hits)
        out["screws"].append({"xy": [x, y], "blocked_by": hits, "through_pelvis_deck_mm3": deck, "plan_gap_to_hip_yaw_servo_box_mm": gaps})
        print("screw (%+g, %+g): blocked by %s; through the pelvis deck: %s; plan gap from the 8 mm column to the hip yaw servo boxes: %s"
              % (x, y, hits or "nothing", deck, gaps))
    out["pass"] = bad == 0
    json.dump(out, open(os.path.join(C.OUT, "wade-keel.json"), "w"), indent=1)
    print("Wade keel screw access (battery removed): %s" % ("PASS" if bad == 0 else "FAIL (%d screws blocked)" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
