"""Sheets 13 and 13b: printed parts."""
import itertools, json, os
from .draft import Sheet, View, V, S, CAD, MIN_FONT, wrap, BL, BR, BT
from .partview import PARTS, draw_parts

SCALES = [(1.0, "1:1"), (0.5, "1:2"), (0.4, "1:2.5"), (0.25, "1:4")]


def notes():
    return json.load(open(os.path.join(CAD, "params.json")))["print_notes"]


def build():
    cad = PARTS()
    pn = notes()
    printed = [n for n, r in cad.items() if r["kind"] == "printed"]
    sheets = []
    per = 12
    cw, ch = 97.0, 76.5
    for si in range(0, len(printed), per):
        key = "13" if si == 0 else "13b"
        sh = Sheet(key, "Printed parts (%d of %d)" % (si // per + 1, (len(printed) + per - 1) // per), "As noted")
        for ci, n in enumerate(printed[si:si + per]):
            r = cad[n]
            col, row = ci % 4, ci // 4
            x0, y0 = BL + 1 + col * cw, BT + 2 + row * ch
            sh.rect(x0, y0, cw - 2, ch - 2, "hair")
            # review fix M9: the printed body only (cad/out/parts.json print_bbox_mm); steel pins and inserts are not printed
            bb = r.get("print_bbox_mm") or r["bbox_mm"]
            lo, hi = bb["min"], bb["max"]
            best = None
            for d in ("side_left", "front", "top"):
                v = View(d, 0, 0, 1)
                us = [sum(a * b for a, b in zip(c, v.r)) for c in itertools.product(*zip(lo, hi))]
                vs = [sum(a * b for a, b in zip(c, v.u)) for c in itertools.product(*zip(lo, hi))]
                w_, h_ = max(us) - min(us), max(vs) - min(vs)
                if best is None or w_ * h_ > best[0] * 1.15:
                    best = (w_ * h_, d, min(us), max(us), min(vs), max(vs))
            _, d, u0, u1, v0, v1 = best
            bw, bh = 66.0, 35.0
            k, stxt = SCALES[-1]
            for kk, t in SCALES:
                if (u1 - u0) * kk <= bw and (v1 - v0) * kk <= bh:
                    k, stxt = kk, t
                    break
            cx, cy = x0 + 8 + bw / 2, y0 + 10 + bh / 2
            ox = cx - k * (u0 + u1) / 2
            oy = cy + k * (v0 + v1) / 2
            view = View(d, ox, oy, k)
            draw_parts(sh, view, [n], classes=("outline", "sharp", "smooth"))
            pl, pr = ox + k * u0, ox + k * u1
            pt, pb = oy - k * v1, oy - k * v0
            ax = {"side_left": (0, 2), "front": (1, 2), "top": (0, 1)}[d]
            sh.dim((pl, pt), (pr, pt), pt - 3.5, V('CADP("%s")["print_bbox_mm"]["size"][%d]' % (n, ax[0])), ext=True)
            sh.dim((pr, pt), (pr, pb), pr + 4, V('CADP("%s")["print_bbox_mm"]["size"][%d]' % (n, ax[1])), "v")
            sh.text(x0 + 2, y0 + 5, n, MIN_FONT, bold=True)
            third = {"side_left": "side", "front": "front", "top": "top"}[d]
            sh.text(x0 + cw - 4, y0 + 5, "%s, %s" % (third, stxt), MIN_FONT, "end", cls="tsm")
            yy = y0 + 7 + bh + 10.5
            note = pn.get(n, {})
            ori = note.get("orientation", "see PRINT_GUIDE.md")
            sz = bb["size"]
            yy = sh.mtext(x0 + 2, yy, "%s; %s; size %s x %s x %s" % (r["material"], ("wall %s mm" % r["wall_mm"]) if r.get("wall_mm") else "solid",
                                                                    *(("%g" % round(a, 1)) for a in sz)), cw - 6, lead=1.15)
            sp = [q for q in S["parts"] if q["name"] == r.get("spec_part")]
            if sp and "silicone cap" in sp[0]["material"] and n.endswith("_tip"):
                # revision B (CHANGES D2b): the bill tip gets a bonded silicone cap; not modelled in the CAD
                yy = sh.mtext(x0 + 2, yy, "After printing: " + sp[0]["material"].split("with a ")[-1] + " (spec; not modelled).", cw - 6, lead=1.15)
            lines = wrap("Print: " + ori, cw - 6, MIN_FONT)
            if len(lines) > 2:
                lines = lines[:2]
                lines[-1] = lines[-1].rstrip(".,;") + " ..."
            for ln in lines:
                sh.text(x0 + 2, yy, ln, MIN_FONT)
                yy += MIN_FONT * 1.15
        sh.mtext(BL + 2, BT + 3 * ch + 6.5, "Bounding dimensions are the printed body as modelled (cad/out/parts.json print_bbox_mm, steel pins and inserts left out) in the view shown; the battery-bay liner is cut from 0.5 mm UL94 V-0 sheet, not printed; orientation from cad/params.json (full text in cad/PRINT_GUIDE.md). Nothing has been printed.", 192)
        sheets.append(sh)
    return sheets
