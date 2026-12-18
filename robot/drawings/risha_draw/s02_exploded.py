"""Sheets 02 and 02b: exploded view with balloons and the parts list."""
import re
from .draft import Sheet, View, V, S, MIN_FONT, BL, BR, BT, BB, TB_H
from .partview import PARTS, EXPLODE, PV, draw_parts, centre


def qty(name):
    # revision C (prove-cad lane): the part keeps its name cliff_sensors_x4 (CHANGES.md R-18) but holds every cliff_*
    # sensor in the sensor table (six), so its quantity is counted from the table, not read from the name
    if name.startswith("cliff_sensors"):
        n = sum(1 for q in S["sensors"] if q["name"].startswith("cliff_"))
        if n:
            return n
    m = re.search(r"_x(\d+)$", name)
    return int(m.group(1)) if m else 1


def spaced(ys, lo, hi, gap):
    """Spread sorted target ys into slots at least gap apart within [lo, hi]."""
    n = len(ys)
    out = []
    for i, y in enumerate(ys):
        y = max(y, lo + i * gap)
        if out:
            y = max(y, out[-1] + gap)
        out.append(y)
    # push back from the bottom
    for i in range(n - 1, -1, -1):
        lim = hi - (n - 1 - i) * gap
        if out[i] > lim:
            out[i] = lim
        if i < n - 1 and out[i] > out[i + 1] - gap:
            out[i] = out[i + 1] - gap
    return out


def build():
    parts = S["parts"]
    item = {p["name"]: i + 1 for i, p in enumerate(parts)}
    cad = PARTS()
    ex = EXPLODE()
    sh = Sheet("02", "Exploded view and parts list (1 of 2)", "1:4")
    k = 0.25
    view = View("iso", 128.6, 128.0, k)
    names = [n for n in cad if n in PV()["parts"]]
    offs = {n: ex.get(cad[n]["explode_group"], [0, 0, 0]) for n in names}
    draw_parts(sh, view, names, offs)
    sh.view_label(view.ox - 10, 236, "EXPLODED ISOMETRIC, SITTING FRAME", "1:4. Internal parts shown; soft sleeve and gaiters included")
    # balloon targets: one CAD body per spec row (the largest)
    tgt = {}
    for n, r in cad.items():
        sp = r.get("spec_part")
        if sp in item and n in offs:
            vol = r.get("volume_mm3") or 0
            if sp not in tgt or vol > tgt[sp][1]:
                tgt[sp] = (n, vol)
    pts = []
    for sp, (n, _) in tgt.items():
        c = [a + b for a, b in zip(centre(n), offs[n])]
        x, y = view(c)
        pts.append((y, x, item[sp], sp))
    byx = sorted(pts, key=lambda p: p[1])
    h = (len(byx) + 1) // 2
    left, right = sorted(byx[:h]), sorted(byx[h:])
    for side, xb in ((left, 40.0), (right, 200.0)):
        ys = spaced([p[0] for p in side], 18, 226, 7.6)
        for (y, x, n, sp), yb in zip(side, ys):
            sh.balloon(x, y, xb, yb, n)
    sh.ballooned = sorted(tgt)
    # parts list
    rows = []
    shortened = []
    for asm, title in (("core", "CORE (head, neck, torso)"), ("glide", "GLIDE UNDERCARRIAGE")):
        rows.append([" ", title, " ", " ", " "])
        for p in parts:
            if p["assembly"] != asm:
                continue
            i = item[p["name"]]
            mat = p["material"]
            if len(mat) > 48:
                shortened.append((item[p["name"]], p["name"], mat))
                mat = mat[:46].rstrip(" ,(") + "..."
            rows.append([str(i) + ("" if p["name"] in tgt else "*"), p["name"], str(qty(p["name"])), mat,
                         V('P("%s")["mass_g"]' % p["name"])])
    rows.append([" ", "TOTAL (parts roll-up)", " ", " ", V('sum(p["mass_g"] for p in S["parts"])')])
    cols = [("Item", 11, "c"), ("Name (spec.json parts)", 62, "l"), ("Qty", 9, "c"), ("Material", 92, "l"), ("Mass g", 16, "r")]
    hdr = ["Item", "Name (spec.json parts)", "Qty", "Material", "Mass g"]
    x0 = BR - sum(c[1] for c in cols) - 2
    y = sh.table(x0, 16, cols, rows, header=hdr, max_y=BB - TB_H - 3, size=MIN_FONT)
    rest = sh.overflow
    sh.parts_list = [r[1] for r in rows if r[0].strip()][: len(rows) - len(rest)]
    sh2 = Sheet("02b", "Exploded view and parts list (2 of 2)", "n/a", mech=False)
    y2 = sh2.table(BL + 6, 16, cols, rest, header=hdr, title=None)
    sh2.parts_list = [r[1] for r in rest if r[0].strip()]
    notes = ["Notes",
             "1. Items are the rows of spec.json parts, in spec order; masses are spec estimates (g). Quantity is 1 unless the name ends in _xN, where the row mass covers the set.",
             "2. * : no balloon. The row is a distributed item (wiring, fasteners, light strips, electrodes, trunk cable) with no solid in the CAD model.",
             "3. Material texts longer than the column are shortened; the full texts are listed on the right of this sheet.",
             "4. The CAD splits some rows into several bodies (head shell upper and lower, bill core and tip, eye dome and module, sleeve halves and gaiters, battery hatch and liner); the balloon points at the largest body. The head cradle and wrist bracket are CAD additions with no spec row.",
             "5. Mass total is the spec parts roll-up before the 6%% contingency (design mass %d g)." % S["mass_rollup_g"]["design_mass"]]
    yy = y2 + 10
    sh2.text(BL + 6, yy, notes[0], 4.0, bold=True)
    yy += 6
    for n in notes[1:]:
        yy = sh2.mtext(BL + 6, yy, n, 190) + 1.5
    xr, yr = 232, 20
    sh2.text(xr, yr, "Full material texts of the shortened rows", 4.0, bold=True)
    yr += 6
    for i, n, mat in shortened:
        yr = sh2.mtext(xr, yr, "%d %s: %s" % (i, n, mat), 172) + 1.5
    return [sh, sh2]
