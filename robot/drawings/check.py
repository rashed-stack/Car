#!/usr/bin/env python3
"""Checks for the Risha drawing set. Exit code 0 only if every hard check passes.

1. Every text carrying data-expr equals the value re-computed now from spec.json
   (or, for printed-part bounding sizes, from cad/out/parts.json).
2. Every row of spec.json parts appears in the parts list (sheets 02 and 02b).
3. Every sheet is A3 landscape in mm, has the title-block note, the spec's revision letter, date and
   "n of N", and no text smaller than 3.5 mm (cap height 2.5 mm).
4. Spec dimensions against CAD geometry (views.json extents, parts.json boxes), 0.6 mm.
4b. Review fix M10: a dimension whose feature exists in the CAD carries data-cad, an expression measuring that
   feature on the model (parts.json boxes, keel-plate openings in cad/out/check-report.json). The value shown must
   be within CAD_TOL_MM of the CAD measurement. The dimensions listed in CAD_REQUIRED must carry data-cad, and every
   keel-plate hole and slot the drawings show must be cut in the CAD with its web intact.
4c. Round 6 leftover: a spec figure is printed with every digit spec.json gives. Each data-expr text that does not read
   the CAD model is made again with every number formatted to 9 decimals (inside the expression too) and must equal
   the text shown (sheet 03 once printed the spec's 0.175 as 0.2 and check 1 could not see it, as it rounds the same way).
   Texts that read the CAD model (CADP, CADF) are measurements shown to 0.1 mm, not spec figures: counted, not compared.
4d. Round 7 (T02b): the part views (views/partviews.json.gz) match cad/out/parts.json: the same part names, and every
   part's box within 0.5 mm, so a part added, removed, renamed or resized in the CAD is seen before the views are re-made.
5. Files: PDF page count equals the sheet count, PNGs about 3000 px wide, no file over 5 MB.
Warnings (not failures): estimated text boxes that overlap each other or leave the border.
"""
from __future__ import annotations
import html, json, os, re, sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from risha_draw.draft import ev, fnum, S, CADP, cad_views, NOTE, BL, BT, BR, BB, TB_W, TB_H, REV, LAYOUT  # noqa: E402
import risha_draw.draft as _draft  # noqa: E402

NS = "{http://www.w3.org/2000/svg}"
CAD_TOL_MM = 0.5
PART_BOX_TOL_MM = 0.5     # round 7 (T02b): part views against cad/out/parts.json boxes
# (sheet, text in the spec expression) for dimensions of features that exist in the CAD (review fix M10)
CAD_REQUIRED = [("01", 'CADP("eye_dome_left")'), ("01", 'CADP("head_shell_upper")["bbox_mm"]["size"][1]'), ("06", '["bolt_pattern_mm"]["x"]'), ("06", '["bolt_pattern_mm"]["y"]'),
                ("06", '["dowel_x_mm"][0]'), ("06", '["dowel_x_mm"][1]')]
fails, warns, passes = [], [], []


def ok(cond, msg):
    (passes if cond else fails).append(msg)
    return cond


def text_of(el):
    return "".join(el.itertext())


def full_precision_text(expr, fmt):
    """The text with every number at 9 decimals: fnum is replaced for the expression and for RG (round 6 leftover)."""
    orig = _draft.fnum
    full = lambda v, nd=1: orig(v, 9)  # noqa: E731
    g = dict(_draft.EV_GLOBALS)
    g["fnum"] = full
    _draft.fnum = full
    try:
        return fmt.replace("{}", full(eval(expr, g)))
    finally:
        _draft.fnum = orig


def main():
    man = json.load(open(os.path.join(HERE, "sheets.json")))["sheets"]
    n_expr = n_bad = 0
    n_spec = n_cad = 0
    rounded = []
    cad_rows, cad_seen = [], []
    all_text = {}
    for m in man:
        fn = os.path.join(HERE, m["svg"])
        root = ET.parse(fn).getroot()
        ok(root.get("viewBox") == "0 0 420 297" and root.get("width") == "420mm", "%s: A3 landscape viewBox in mm" % m["key"])
        texts = [text_of(t) for t in root.iter(NS + "text")]
        all_text[m["key"]] = texts
        joined = "\n".join(texts)
        ok(NOTE in joined, "%s: title-block note present" % m["key"])
        ok("(%d of %d)" % (m["n"], m["of"]) in joined, "%s: sheet %d of %d" % (m["key"], m["n"], m["of"]))
        ok(S["date"] in joined and "Risha" in joined, "%s: project and date" % m["key"])
        rev = [text_of(t) for t in root.iter(NS + "text") if t.get("data-role") == "rev"]
        ok(rev == [REV], "%s: title block revision %s matches the spec revision %s" % (m["key"], rev, REV))
        small = [t.get("font-size") for t in root.iter(NS + "text") if float(t.get("font-size", "0")) < 3.5 - 1e-6]
        ok(not small, "%s: no text under 3.5 mm (%d found)" % (m["key"], len(small)))
        for t in root.iter(NS + "text"):
            e = t.get("data-expr")
            if e is None:
                continue
            n_expr += 1
            got = text_of(t)
            try:
                want = t.get("data-fmt").replace("{}", fnum(ev(e), int(t.get("data-nd", "1"))))
            except Exception as ex:          # the spec no longer has this key or row
                n_bad += 1
                fails.append("%s: text %r: expression %s no longer evaluates (%s: %s)" % (m["key"], got, e, type(ex).__name__, ex))
                continue
            if got != want:
                n_bad += 1
                fails.append("%s: text %r != %r from %s" % (m["key"], got, want, e))
            if "CADP(" in e or "CADF(" in e:
                n_cad += 1
            else:
                n_spec += 1
                full = full_precision_text(e, t.get("data-fmt"))
                if got != full:
                    rounded.append("%s %r (spec: %r)" % (m["key"], got, full))
            c = t.get("data-cad")
            for k_, frag in CAD_REQUIRED:
                if k_ == m["key"] and frag in e:
                    cad_seen.append((k_, frag, c is not None))
            if c is not None:
                try:
                    shown, meas = float(ev(e)), float(ev(c))
                except Exception as ex:
                    fails.append("%s: text %r: CAD expression %s does not evaluate (%s: %s)" % (m["key"], got, c, type(ex).__name__, ex))
                    continue
                cad_rows.append((m["key"], got, shown, meas))
        # estimated text-box overlaps and border
        boxes = m["text_boxes"]
        over = 0
        for i in range(len(boxes)):
            a = boxes[i]
            if a[0] < BL - 0.3 or a[2] > BR + 0.3 or a[1] < BT - 0.3 or a[3] > BB + 0.3:
                warns.append("%s: text outside the border: %r" % (m["key"], a[4]))
            if a[2] > BR - TB_W + 0.3 and a[3] > BB - TB_H + 0.3:
                warns.append("%s: text inside the title-block area: %r" % (m["key"], a[4]))
            for b in boxes[i + 1:]:
                ix = min(a[2], b[2]) - max(a[0], b[0])
                iy = min(a[3], b[3]) - max(a[1], b[1])
                if ix > 0.6 and iy > 0.6:
                    over += 1
                    warns.append("%s: text boxes overlap: %r / %r" % (m["key"], a[4], b[4]))
    ok(LAYOUT.get("revision") == REV, "layout.json revision %s = spec revision %s" % (LAYOUT.get("revision"), REV))
    ok(n_bad == 0, "spec value texts: %d checked, %d differ" % (n_expr, n_bad))
    ok(n_spec > 0 and not rounded, "spec figures printed with every digit of spec.json: %d checked, %d shorter or different%s (%d CAD measurements shown to 0.1 mm, not compared)"
       % (n_spec, len(rounded), (": " + "; ".join(rounded)) if rounded else "", n_cad))
    # parts list
    pl = set()
    for k in ("02", "02b"):
        pl |= set(all_text.get(k, []))
    missing = [p["name"] for p in S["parts"] if p["name"] not in pl]
    ok(not missing, "parts list holds all %d spec parts (missing: %s)" % (len(S["parts"]), ", ".join(missing) or "none"))
    # spec against CAD geometry
    cv = cad_views()
    side = cv["risha_glide_sit_side_left.svg"]["drawn_extent_page_mm"]
    front = cv["risha_glide_sit_front.svg"]["drawn_extent_page_mm"]
    def box(n):
        return CADP(n)["bbox_mm"]
    def centre(n, i):
        b = box(n)
        return (b["min"][i] + b["max"][i]) / 2
    geo = [("overall height", S["envelope_mm"]["height"], side["max"][1]),
           ("overall depth", S["envelope_mm"]["depth"], side["max"][0] - side["min"][0]),
           ("overall width", S["envelope_mm"]["width"], front["max"][0] - front["min"][0]),
           ("keel plate core 96 long", S["keel_interface"]["mechanical"]["bolt_pattern_mm"]["x"] + 16, box("keel_plate_core")["size"][0]),
           ("keel plate core width", 64, box("keel_plate_core")["size"][1]),
           ("keel plane z", S["frame"]["keel_plane_z_mm"], box("keel_plate_core")["min"][2]),
           ("hub wheel centre x", [j for j in S["joints"] if j["name"] == "DL_wheel_left"][0]["origin_mm"][0], centre("hub_motor_left", 0)),
           ("hub wheel diameter", S["undercarriages"]["glide"]["geometry_mm"]["wheel_diameter"], box("hub_motor_left")["size"][2]),
           ("tail wheel centre x", [j for j in S["joints"] if j["name"] == "TW_tail_wheel"][0]["origin_mm"][0], centre("tail_wheel", 0)),
           ("tail wheel diameter", S["undercarriages"]["glide"]["geometry_mm"]["tail_wheel_diameter"], box("tail_wheel")["size"][2]),
           ("track (wheel centres)", S["stability"]["track_mm"], centre("hub_motor_left", 1) - centre("hub_motor_right", 1)),
           ("Wade height with duck", S["undercarriages"]["wade"]["envelope_with_duck_mm"]["height_ready_stance"], cv["risha_wade_ready_side_left.svg"]["drawn_extent_page_mm"]["max"][1]),
           ("standing height", S["envelope_mm"]["notes"]["height_standing_crest_up"], cv["risha_glide_stand_side_left.svg"]["drawn_extent_page_mm"]["max"][1]),
           ("tall height", S["envelope_mm"]["notes"]["height_tall_pose_crest_up"], cv["risha_glide_tall_side_left.svg"]["drawn_extent_page_mm"]["max"][1])]
    for name, sv, cvv in geo:
        good = abs(sv - cvv) <= 0.6
        ok(good, "geometry %s: spec %s, CAD %s" % (name, fnum(sv), fnum(cvv, 2)))
    # review fix M10: dimensions against the features measured on the CAD model
    for k_, got, shown, meas in cad_rows:
        ok(abs(shown - meas) <= CAD_TOL_MM, "CAD feature %s %r: shown %s, CAD %s (within %.1f mm)" % (k_, got, fnum(shown, 2), fnum(meas, 2), CAD_TOL_MM))
    for k_, frag in CAD_REQUIRED:
        hits = [h for kk, ff, h in cad_seen if kk == k_ and ff == frag]
        ok(bool(hits) and all(hits), "sheet %s: the dimension %s is checked against the CAD (%d found, %d with data-cad)" % (k_, frag, len(hits), sum(hits)))
    # the spec's "about 114 across the eye bezels" against the CAD head; a spec conflict until proposal P10 is decided
    hw, sw = CADP("head_shell_upper")["bbox_mm"]["size"][1], S["envelope_mm"]["notes"]["head_width_across_eye_bezels"]
    egg = [q for q in S["parts"] if q["name"] == "head_shell"][0]["bbox_mm"][1]
    if abs(hw - sw) > 0.6:
        warns.append("head width across the eye turrets: CAD %s against the spec's about %s (bezels %s mm proud of the %s mm egg, spec says up to 8); "
                     "spec conflict, proposal P10 in review/body/SPEC_CHANGES_PROPOSED.md" % (fnum(hw, 2), fnum(sw), fnum((hw - egg) / 2, 1), fnum(egg)))
    from risha_draw.draft import _cad_features
    bad = ["%s %s" % k for k, q in _cad_features().items() if not q["ok"]]
    ok(_cad_features() and not bad, "keel plates: every hole and slot drawn on sheet 06 is cut in the CAD with its web (%d features; problems: %s)"
       % (len(_cad_features()), ", ".join(bad) or "none"))
    # round 7 (T02b): the part views the drawings were made from belong to the CAD model of today. Every part of
    # cad/out/parts.json has a view and no view is left over (same names), and every part's box in the views
    # (views/partviews.json.gz "bbox", from the tessellated STEP) is within PART_BOX_TOL_MM of its parts.json bbox_mm
    # on all six faces. Catches a part added, removed, renamed or resized without the views being made again.
    import gzip
    with open(os.path.join(HERE, "..", "cad", "out", "parts.json")) as f:
        cad_parts = {q["name"]: q for q in json.load(f)["parts"]}
    with gzip.open(os.path.join(HERE, "views", "partviews.json.gz"), "rt") as f:
        view_parts = json.load(f)["parts"]
    no_view = sorted(set(cad_parts) - set(view_parts))
    no_part = sorted(set(view_parts) - set(cad_parts))
    box_err, worst_name, off = 0.0, "-", []
    for name in sorted(set(cad_parts) & set(view_parts)):
        bb, vb = cad_parts[name]["bbox_mm"], view_parts[name]["bbox"]
        e = max(max(abs(vb[0][i] - bb["min"][i]), abs(vb[1][i] - bb["max"][i])) for i in range(3))
        if e > box_err:
            box_err, worst_name = e, name
        if e > PART_BOX_TOL_MM:
            off.append("%s %.2f mm" % (name, e))
    ok(not no_view and not no_part and not off,
       "part views match cad/out/parts.json: %d parts, %d views (parts with no view: %s; views with no part: %s), every box within %.1f mm "
       "(worst %.2f mm, %s; over: %s)" % (len(cad_parts), len(view_parts), ", ".join(no_view) or "none", ", ".join(no_part) or "none",
                                          PART_BOX_TOL_MM, box_err, worst_name, ", ".join(off) or "none"))
    # files
    pdf = os.path.join(HERE, "risha-drawing-set.pdf")
    if ok(os.path.exists(pdf), "PDF exists"):
        data = open(pdf, "rb").read()
        pages = len(re.findall(rb"/Type\s*/Page[^s]", data))
        ok(pages == len(man), "PDF pages %d = sheets %d" % (pages, len(man)))
        ok(len(data) < 5e6, "PDF size %.2f MB under 5 MB" % (len(data) / 1e6))
    from PIL import Image
    for m in man:
        p = os.path.join(HERE, m["png"])
        if ok(os.path.exists(p), "%s: PNG exists" % m["key"]):
            w, h = Image.open(p).size
            ok(2900 <= w <= 3100, "%s: PNG %d x %d" % (m["key"], w, h))
    big = []
    for dp, dn, fs in os.walk(HERE):
        for f in fs:
            if os.path.getsize(os.path.join(dp, f)) > 5e6:
                big.append(f)
    ok(not big, "no file over 5 MB (%s)" % (", ".join(big) or "none"))
    # report
    print("check.py: %d passed, %d failed, %d warnings" % (len(passes), len(fails), len(warns)))
    for f in fails:
        print("  FAIL", f)
    for w in warns:
        print("  WARN", w)
    if "-v" in sys.argv:
        for p in passes:
            print("  PASS", p)
    json.dump({"passed": passes, "failed": fails, "warnings": warns}, open(os.path.join(HERE, "check-report.json"), "w"), indent=1)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
