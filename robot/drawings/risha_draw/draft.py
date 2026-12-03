"""Drafting primitives for the Risha drawing set.

Page coordinates are millimetres on an A3 landscape sheet (420 x 297), x to the
right, y down. Every dimension or value text that comes from spec.json is written
with data-expr (a Python expression over S, the spec dict) and data-fmt (the
format pattern), so check.py can re-evaluate it.
"""
from __future__ import annotations
import html, json, math, os, re
from functools import lru_cache

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
ROBOT = os.path.normpath(os.path.join(ROOT, ".."))
SPEC_PATH = os.environ.get("RISHA_SPEC", os.path.join(ROBOT, "design", "spec.json"))
CAD = os.path.join(ROBOT, "cad")
LAYOUT = json.load(open(os.path.join(ROOT, "layout.json")))
S = json.load(open(SPEC_PATH))

W, H = 420.0, 297.0
BL, BT, BR, BB = 20.0, 10.0, 410.0, 287.0          # border (left margin 20 mm for filing)
ACC = LAYOUT.get("accent", "#0B5FA5")
FONT = "Liberation Sans, Arial, Helvetica, sans-serif"
MIN_FONT = 3.5                                        # mm; cap height 0.73 em = 2.55 mm
TB_W, TB_H = 190.0, 40.0                              # title block
REV = str(S.get("revision", "A")).strip()[:1]            # spec revision letter ("B (part 1 ...)" -> "B")
NOTE = "Prototype design intent. Not for manufacture. Dimensions from spec.json"


# ---------------------------------------------------------------- values
def fnum(v, nd=1):
    """Format a number the same way everywhere: integers bare, else up to nd decimals."""
    if isinstance(v, str):
        return v
    if isinstance(v, (list, tuple)):
        return "(" + ", ".join(fnum(a, nd) for a in v) + ")"
    v = float(v)
    r = round(v, nd)
    if abs(r - round(r)) < 1e-9:
        return str(int(round(r)))
    return ("%%.%df" % nd % r).rstrip("0").rstrip(".")


def _by(key, field="name"):
    def f(name):
        for r in S[key] if not isinstance(key, tuple) else S[key[0]][key[1]]:
            if r.get(field) == name:
                return r
        raise KeyError("%s %s" % (key, name))
    return f


J = _by("joints")                       # J("N1_neck_base_pitch")["range_deg"]
P = _by("parts")                        # P("torso_shell")["bbox_mm"]
SN = _by("sensors")
DS = _by("displays")
def WJ(name):
    for r in S["undercarriages"]["wade"]["joints"]:
        if r["name"] == name:
            return r
    raise KeyError(name)


def WP(name):
    for r in S["undercarriages"]["wade"]["parts"]:
        if r["name"] == name:
            return r
    raise KeyError(name)


def RG(r):
    """Range as text: [-50, 85] -> '-50 to +85'."""
    def sg(v):
        t = fnum(v)
        return ("+" + t) if float(v) > 0 else t
    return "%s to %s" % (sg(r[0]), sg(r[1]))


@lru_cache(maxsize=1)
def _cad_parts():
    return {r["name"]: r for r in json.load(open(os.path.join(CAD, "out", "parts.json")))["parts"]}


def CADP(name):
    """A CAD part record (cad/out/parts.json); used for printed-part bounding sizes."""
    return _cad_parts()[name]


@lru_cache(maxsize=1)
def _cad_features():
    rep = json.load(open(os.path.join(CAD, "out", "check-report.json")))
    return {(q["plate"], q["feature"]): q for c in rep["checks"] if c["id"] == "keel_plate_features" for q in c["data"]}


def CADF(plate, feature):
    """A keel-plate hole or slot as cut in the CAD (cad/out/check-report.json, keel_plate_features): the record has
    'cad_opening' {'centre_xy', 'size_xy'} measured from the solid, and 'ok' (the feature is cut and keeps its web)."""
    return _cad_features()[(plate, feature)]


EV_GLOBALS = {"RG": RG, "CADP": CADP, "CADF": CADF, "S": S, "math": math, "fnum": fnum, "sum": sum, "abs": abs, "max": max, "min": min, "round": round,
              "J": J, "P": P, "SN": SN, "DS": DS, "WJ": WJ, "WP": WP, "len": len}


def ev(expr):
    return eval(expr, dict(EV_GLOBALS))


class Val:
    """A spec value: expression, evaluated number and display pattern ('{}' is replaced).
    cad: optional expression for the same feature measured on the CAD model (review fix M10); check.py fails the
    sheet if the value shown and the CAD measurement differ by more than CAD_TOL_MM."""
    def __init__(self, expr, fmt="{}", nd=1, cad=None):
        self.expr, self.fmt, self.nd, self.cad = expr, fmt, nd, cad
        self.v = ev(expr)

    @property
    def text(self):
        return self.fmt.replace("{}", fnum(self.v, self.nd))

    def attrs(self):
        a = ' data-expr="%s" data-fmt="%s" data-nd="%d"' % (html.escape(self.expr, True), html.escape(self.fmt, True), self.nd)
        if self.cad:
            a += ' data-cad="%s"' % html.escape(self.cad, True)
        return a


def V(expr, fmt="{}", nd=1, cad=None):
    return Val(expr, fmt, nd, cad)


# ---------------------------------------------------------------- text metrics
@lru_cache(maxsize=1)
def _font():
    from PIL import ImageFont
    for p in ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, 100)
    return None


def tw(s, size):
    f = _font()
    if f is None:
        return 0.55 * size * len(s)
    return f.getlength(s) * size / 100.0


def wrap(s, width, size):
    words, lines, cur = str(s).split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if tw(t, size) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines or [""]


def esc(s):
    return html.escape(str(s), quote=False)


# ---------------------------------------------------------------- sheet
class Sheet:
    def __init__(self, key, title, scale="As shown", mech=True):
        self.key, self.title, self.scale, self.mech = key, title, scale, mech
        self.body = []
        self.defs = []
        self.boxes = []           # text boxes (x0, y0, x1, y1, label) for the overlap check
        self.n, self.of = 0, 0

    # -- raw
    def add(self, s):
        self.body.append(s)

    def _box(self, x0, y0, x1, y1, label):
        self.boxes.append((round(min(x0, x1), 2), round(min(y0, y1), 2), round(max(x0, x1), 2), round(max(y0, y1), 2), label))

    # -- primitives
    def line(self, x1, y1, x2, y2, cls="thin", extra=""):
        self.add('<line class="%s" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"%s/>' % (cls, x1, y1, x2, y2, extra))

    def pline(self, pts, cls="thin", close=False):
        d = " ".join("%.2f,%.2f" % p for p in pts)
        self.add('<%s class="%s" points="%s"/>' % ("polygon" if close else "polyline", cls, d))

    def rect(self, x, y, w, h, cls="thin", extra=""):
        self.add('<rect class="%s" x="%.2f" y="%.2f" width="%.2f" height="%.2f"%s/>' % (cls, x, y, w, h, extra))

    def circle(self, cx, cy, r, cls="thin", extra=""):
        self.add('<circle class="%s" cx="%.2f" cy="%.2f" r="%.2f"%s/>' % (cls, cx, cy, r, extra))

    def path(self, d, cls="thin", extra=""):
        self.add('<path class="%s" d="%s"%s/>' % (cls, d, extra))

    def text(self, x, y, s, size=MIN_FONT, anchor="start", cls="t", rot=0, val=None, bold=False, box=True, fill=None):
        """y is the baseline. val: a Val whose text is s (adds data-expr)."""
        size = max(size, MIN_FONT)
        if val is not None:
            s = val.text if s is None else s
        a = val.attrs() if val is not None else ""
        tr = ' transform="rotate(%.1f %.2f %.2f)"' % (rot, x, y) if rot else ""
        st = ""
        if bold:
            st += "font-weight:bold;"
        if fill:
            st += "fill:%s;" % fill
        st = ' style="%s"' % st if st else ""
        self.add('<text class="%s" x="%.2f" y="%.2f" font-size="%.2f" text-anchor="%s"%s%s%s>%s</text>'
                 % (cls, x, y, size, anchor, tr, a, st, esc(s)))
        if box:
            w_ = tw(s, size) * (1.08 if bold else 1.0)
            x0 = {"start": x, "middle": x - w_ / 2, "end": x - w_}[anchor]
            if abs(rot) in (90, 270):
                # rotated -90: text runs upward from (x, y)
                if rot == -90:
                    y0 = {"start": y, "middle": y + w_ / 2, "end": y + w_}[anchor]
                    self._box(x - 0.75 * size, y0 - w_, x + 0.22 * size, y0, s)
                else:
                    y0 = {"start": y, "middle": y - w_ / 2, "end": y - w_}[anchor]
                    self._box(x - 0.22 * size, y0, x + 0.75 * size, y0 + w_, s)
            elif rot == 0:
                self._box(x0, y - 0.75 * size, x0 + w_, y + 0.22 * size, s)
        return s

    def mtext(self, x, y, s, width, size=MIN_FONT, lead=1.3, **kw):
        """Wrapped text block starting at baseline y. Returns the y after the block."""
        for ln in wrap(s, width, size):
            self.text(x, y, ln, size, **kw)
            y += size * lead
        return y

    # -- arrows and dimensions
    def arrow(self, x, y, ang, cls="acc", ln=3.0, wd=1.0):
        """Filled arrowhead with its tip at (x, y) pointing in direction ang (rad, page coords)."""
        c, s_ = math.cos(ang), math.sin(ang)
        bx, by = x - ln * c, y - ln * s_
        px, py = -s_ * wd / 2, c * wd / 2
        self.add('<polygon class="%s" points="%.2f,%.2f %.2f,%.2f %.2f,%.2f"/>' % ("ah" if cls == "acc" else "ahk", x, y, bx + px, by + py, bx - px, by - py))

    def dim(self, p1, p2, at, val, orient="h", text_pos=None, side_text=None, ext=True, size=MIN_FONT, label_extra=""):
        """Linear dimension between page points p1, p2. orient 'h': measures x, the dimension line
        is at y = at; 'v': measures y, line at x = at. val: Val (or str). text_pos: 'out1'/'out2' to put
        text outside beyond p1/p2 end."""
        if orient == "h":
            xa, xb = sorted((p1[0], p2[0]))
            for p in (p1, p2):
                if ext:
                    sgn = 1 if at > p[1] else -1
                    self.line(p[0], p[1] + sgn * 1.0, p[0], at + sgn * 2.0, "dimx")
            self.line(xa, at, xb, at, "dimx")
            span = xb - xa
            txt = (val.text if isinstance(val, Val) else str(val)) + label_extra
            w_ = tw(txt, size)
            if span >= 7:
                self.arrow(xa, at, math.pi); self.arrow(xb, at, 0)
            else:
                self.arrow(xa, at, 0); self.arrow(xb, at, math.pi)
                self.line(xa - 6, at, xa, at, "dimx"); self.line(xb, at, xb + 6, at, "dimx")
            if text_pos == "out2" or (text_pos is None and span < w_ + 8 and span < 7):
                tx, anc = xb + 7, "start"
            elif text_pos == "out1":
                tx, anc = xa - 7, "end"
            else:
                tx, anc = (xa + xb) / 2, "middle"
            self.text(tx, at - 1.0, txt, size, anc, cls="td", val=val if isinstance(val, Val) and not label_extra else None)
        else:
            ya, yb = sorted((p1[1], p2[1]))
            for p in (p1, p2):
                if ext:
                    sgn = 1 if at > p[0] else -1
                    self.line(p[0] + sgn * 1.0, p[1], at + sgn * 2.0, p[1], "dimx")
            self.line(at, ya, at, yb, "dimx")
            span = yb - ya
            txt = (val.text if isinstance(val, Val) else str(val)) + label_extra
            w_ = tw(txt, size)
            if span >= 7:
                self.arrow(at, ya, -math.pi / 2); self.arrow(at, yb, math.pi / 2)
            else:
                self.arrow(at, ya, math.pi / 2); self.arrow(at, yb, -math.pi / 2)
                self.line(at, ya - 6, at, ya, "dimx"); self.line(at, yb, at, yb + 6, "dimx")
            vv = val if isinstance(val, Val) and not label_extra else None
            if text_pos == "right":
                self.text(at + 2.0, (ya + yb) / 2 + 1.2, txt, size, "start", cls="td", val=vv)
            elif text_pos == "out1":
                self.text(at - 1.0, ya - 7, txt, size, "start", cls="td", rot=-90, val=val if isinstance(val, Val) and not label_extra else None)
            elif text_pos == "out2" or (text_pos is None and span < 7):
                self.text(at - 1.0, yb + 7, txt, size, "end", cls="td", rot=-90, val=val if isinstance(val, Val) and not label_extra else None)
            else:
                self.text(at - 1.0, (ya + yb) / 2, txt, size, "middle", cls="td", rot=-90, val=val if isinstance(val, Val) and not label_extra else None)

    def dim_aligned(self, p1, p2, off, val, size=MIN_FONT):
        """Aligned dimension offset off mm to the left of p1->p2."""
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        nx, ny = uy, -ux
        a = (p1[0] + nx * off, p1[1] + ny * off)
        b = (p2[0] + nx * off, p2[1] + ny * off)
        sg = 1 if off > 0 else -1
        for p, q in ((p1, a), (p2, b)):
            self.line(p[0] + nx * sg, p[1] + ny * sg, q[0] + nx * 2 * sg, q[1] + ny * 2 * sg, "dimx")
        self.line(a[0], a[1], b[0], b[1], "dimx")
        ang = math.atan2(uy, ux)
        self.arrow(a[0], a[1], ang + math.pi); self.arrow(b[0], b[1], ang)
        deg = math.degrees(ang)
        if deg > 90 or deg < -90:
            deg += 180
        mx, my = (a[0] + b[0]) / 2 + nx * 1.2 * sg, (a[1] + b[1]) / 2 + ny * 1.2 * sg
        self.text(mx, my, None if isinstance(val, Val) else val, size, "middle", cls="td", rot=round(deg, 1), val=val if isinstance(val, Val) else None, box=False)

    def arc_range(self, cx, cy, r, a0, a1, label=None, val=None, size=MIN_FONT, cls="dimx", arrows=True, lab_ang=None, lab_r=None):
        """Arc from page angle a0 to a1 (deg, page coords: 0 = +x right, 90 = down)."""
        if a1 < a0:
            a0, a1 = a1, a0
        pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in
               [a0 + (a1 - a0) * i / 48 for i in range(49)]]
        self.pline(pts, cls)
        if arrows:
            t0 = math.radians(a0) - math.pi / 2
            t1 = math.radians(a1) + math.pi / 2
            self.arrow(pts[0][0], pts[0][1], t0, ln=2.5, wd=0.9)
            self.arrow(pts[-1][0], pts[-1][1], t1, ln=2.5, wd=0.9)
        if label is not None or val is not None:
            la = math.radians(lab_ang if lab_ang is not None else (a0 + a1) / 2)
            lr = lab_r if lab_r is not None else r + 3
            tx, ty = cx + lr * math.cos(la), cy + lr * math.sin(la)
            anc = "start" if math.cos(la) > 0.3 else ("end" if math.cos(la) < -0.3 else "middle")
            self.text(tx, ty + 1.2, label, size, anc, cls="td", val=val)

    def cline(self, x1, y1, x2, y2):
        self.line(x1, y1, x2, y2, "ctr")

    def cross(self, x, y, r=4):
        self.cline(x - r, y, x + r, y); self.cline(x, y - r, x, y + r)

    def leader(self, x0, y0, x1, y1, txt, size=MIN_FONT, dot=True, val=None, width=None, anchor=None):
        """Leader from feature point (x0, y0) to text at (x1, y1) with a 3 mm shoulder."""
        right = x1 >= x0 if anchor is None else anchor == "start"
        sx = x1 + (3 if right else -3)
        self.line(x0, y0, x1, y1, "lead"); self.line(x1, y1, sx, y1, "lead")
        if dot:
            self.circle(x0, y0, 0.6, "dot")
        else:
            self.arrow(x0, y0, math.atan2(y0 - y1, x0 - x1), ln=2.5, wd=0.9)
        tx = sx + (1 if right else -1)
        if width:
            lines = wrap(txt if val is None else val.text, width, size)
            yy = y1 + 1.2
            for i, ln in enumerate(lines):
                self.text(tx, yy, ln, size, "start" if right else "end", cls="tl")
                yy += size * 1.25
        else:
            self.text(tx, y1 + 1.2, txt, size, "start" if right else "end", cls="tl", val=val)

    def balloon(self, x0, y0, bx, by, n, r=3.6):
        dx, dy = x0 - bx, y0 - by
        L = math.hypot(dx, dy) or 1
        self.line(bx + dx / L * r, by + dy / L * r, x0, y0, "lead")
        self.circle(x0, y0, 0.6, "dot")
        self.circle(bx, by, r, "bal")
        self.text(bx, by + 1.25, str(n), MIN_FONT, "middle", cls="tb", box=False)
        self._box(bx - r, by - r, bx + r, by + r, "balloon %s" % n)

    # -- tables
    def table(self, x, y, cols, rows, header=None, size=MIN_FONT, pad=1.2, lead=1.22, max_y=None, title=None, vals=None):
        """cols: list of (title, width, align). rows: list of lists of str or Val. Wraps text.
        Returns the y of the bottom edge. Rows that would pass max_y are returned unrendered via self.overflow."""
        self.overflow = []
        wtot = sum(c[1] for c in cols)
        if title:
            self.text(x, y - 1.5, title, size + 0.5, bold=True)
        top = y
        def row_h(cells):
            n = 1
            for c, (t, w_, a) in zip(cells, cols):
                s = c.text if isinstance(c, Val) else str(c)
                n = max(n, len(wrap(s, w_ - 2 * pad, size)))
            return n * size * lead + 2 * pad - 0.2 * size
        def draw_row(cells, yy, hdr=False):
            h_ = row_h(cells)
            if hdr:
                self.rect(x, yy, wtot, h_, "thead")
            xx = x
            for c, (t, w_, a) in zip(cells, cols):
                v = c if isinstance(c, Val) else None
                s = c.text if v else str(c)
                lines = wrap(s, w_ - 2 * pad, size)
                ty = yy + pad + size * 0.78
                for i, ln in enumerate(lines):
                    tx = {"l": xx + pad, "r": xx + w_ - pad, "c": xx + w_ / 2}[a]
                    self.text(tx, ty, ln, size, {"l": "start", "r": "end", "c": "middle"}[a],
                              cls="th" if hdr else "t", val=v if (v and len(lines) == 1) else None, bold=hdr)
                    ty += size * lead
                xx += w_
            return h_
        yy = y
        hlines = [yy]
        if header:
            yy += draw_row(header, yy, True)
            hlines.append(yy)
        for i, r in enumerate(rows):
            h_ = row_h(r)
            if max_y is not None and yy + h_ > max_y:
                self.overflow = rows[i:]
                break
            draw_row(r, yy)
            yy += h_
            hlines.append(yy)
        for hy in hlines[1:-1]:
            self.line(x, hy, x + wtot, hy, "tgrid")
        self.rect(x, top, wtot, yy - top, "tframe")
        xx = x
        for t, w_, a in cols[:-1]:
            xx += w_
            self.line(xx, top, xx, yy, "tgrid")
        return yy

    # -- views
    def cad_view(self, fname, ox, oy, k, classes=("outline", "sharp"), extra_cls="", style=None):
        """Embed a cad/out/views SVG at scale k (page mm per model mm); (ox, oy) is the page position
        of the model origin. Returns the view record from views.json."""
        rec = cad_views()[fname]
        s = k / rec["scale_px_per_mm"]
        ox_px, oy_px = rec["origin_px"]
        paths = _cad_paths(fname)
        g = ['<g transform="translate(%.3f %.3f) scale(%.5f) translate(%.3f %.3f)" data-cadview="%s">' % (ox, oy, s, -ox_px, -oy_px, fname)]
        widths = {"outline": 0.5, "sharp": 0.25, "smooth": 0.13}
        for c in classes:
            if c in paths:
                st = style or ""
                g.append('<path class="cv-%s%s" d="%s" style="stroke-width:%.3f;%s"/>' % (c, (" " + extra_cls) if extra_cls else "", paths[c], widths[c] / s, st))
        g.append("</g>")
        self.add("\n".join(g))
        return rec

    def view_label(self, x, y, txt, scale_txt=None):
        self.text(x, y, txt, 4.0, "middle", bold=True)
        if scale_txt:
            self.text(x, y + 5, scale_txt, MIN_FONT, "middle")

    # -- frame
    def frame(self):
        a = []
        self.rect(BL, BT, BR - BL, BB - BT, "border")
        # zone marks: 8 columns, 6 rows
        nc, nr = 8, 6
        for i in range(nc + 1):
            x = BL + (BR - BL) * i / nc
            if 0 < i < nc:
                self.line(x, 4, x, BT, "thin"); self.line(x, BB, x, H - 4, "thin")
        for i in range(nc):
            x = BL + (BR - BL) * (i + 0.5) / nc
            self.text(x, 8.3, str(i + 1), MIN_FONT, "middle", box=False)
            self.text(x, BB + 6.3, str(i + 1), MIN_FONT, "middle", box=False)
        for j in range(nr + 1):
            y = BT + (BB - BT) * j / nr
            if 0 < j < nr:
                self.line(BL - 6, y, BL, y, "thin"); self.line(BR, y, W - 4, y, "thin")
        for j in range(nr):
            y = BT + (BB - BT) * (j + 0.5) / nr + 1.3
            self.text(BL - 3.5, y, "ABCDEF"[j], MIN_FONT, "middle", box=False)
            self.text(BR + 5, y, "ABCDEF"[j], MIN_FONT, "middle", box=False)
        self.rect(4, 4, W - 8, H - 8, "trim")
        # centring marks
        self.line(W / 2, 4, W / 2, BT, "thick"); self.line(W / 2, BB, W / 2, H - 4, "thick")
        self.line(4, H / 2, BL, H / 2, "thick"); self.line(BR, H / 2, W - 4, H / 2, "thick")
        self.title_block()

    def title_block(self):
        x0, y0 = BR - TB_W, BB - TB_H
        self.rect(x0, y0, TB_W, TB_H, "tbf", ' style="fill:#fff"')
        # rows: 0-9 project / title; 9-18 title; 18-27 fields; 27-40 note
        self.line(x0, y0 + 10, BR, y0 + 10, "thin")
        self.line(x0, y0 + 20, BR, y0 + 20, "thin")
        self.line(x0, y0 + 30, BR, y0 + 30, "thin")
        self.text(x0 + 2, y0 + 3.9, "PROJECT", MIN_FONT, cls="tsm", box=False)
        self.text(x0 + 2, y0 + 8.6, "Risha", 4.5, bold=True, box=False)
        self.line(x0 + 30, y0, x0 + 30, y0 + 10, "thin")
        self.text(x0 + 32, y0 + 3.9, "SHEET TITLE", MIN_FONT, cls="tsm", box=False)
        t = self.title
        sz = 4.5 if tw(t, 4.5) < TB_W - 36 else 3.8
        self.text(x0 + 32, y0 + 8.6, t, sz, bold=True, box=False)
        # field row
        fields = [("SHEET", "%s  (%d of %d)" % (self.key, self.n, self.of), 36), ("SCALE", self.scale, 34),
                  ("UNITS", "mm", 15), ("REV", REV, 12), ("DATE", S.get("date", "2026-12-01"), 25),
                  ("SPEC", "spec.json " + S.get("schema_version", ""), 30)]
        xx = x0
        for name, v, wd in fields:
            self.text(xx + 1.5, y0 + 14, name, MIN_FONT, cls="tsm", box=False)
            if name == "REV":
                self.add('<text class="t" x="%.2f" y="%.2f" font-size="%.2f" text-anchor="start" data-role="rev">%s</text>' % (xx + 1.5, y0 + 18.6, MIN_FONT, esc(v)))
            else:
                self.text(xx + 1.5, y0 + 18.6, v, MIN_FONT, box=False)
            xx += wd
            self.line(xx, y0 + 10, xx, y0 + 20, "thin")
        # projection symbol box
        self.text(xx + 1.5, y0 + 14, "PROJ.", MIN_FONT, cls="tsm", box=False)
        if self.mech:
            self.proj_symbol(xx + 21, y0 + 16.5)
        else:
            self.text(xx + 1.5, y0 + 18.6, "n/a", MIN_FONT, box=False)
        self.text(x0 + 2, y0 + 25.6, "Units mm, g, N-m, degrees. Frame: x forward, y left, z up; origin on the ground under the keel centre.", MIN_FONT, box=False)
        self.text(x0 + 2, y0 + 35.8, NOTE, MIN_FONT, bold=True, box=False)

    def proj_symbol(self, cx, cy):
        # third-angle: truncated cone side view on the left, circles on the right
        h = 6.0
        self.pline([(cx - 11, cy - h / 4), (cx - 3, cy - h / 2), (cx - 3, cy + h / 2), (cx - 11, cy + h / 4)], "thin", close=True)
        self.circle(cx + 4, cy, h / 2, "thin"); self.circle(cx + 4, cy, h / 4, "thin")
        self.line(cx - 13, cy, cx + 9, cy, "ctr")

    # -- output
    def svg(self):
        css = """
.border{stroke:#000;stroke-width:.7;fill:none}.trim{stroke:#999;stroke-width:.1;fill:none}
.thin{stroke:#000;stroke-width:.25;fill:none}.thick{stroke:#000;stroke-width:.5;fill:none}
.tbf{stroke:#000;stroke-width:.5}.hair{stroke:#555;stroke-width:.13;fill:none}
.hid{stroke:#000;stroke-width:.18;fill:none;stroke-dasharray:2 1}
.ctr{stroke:#000;stroke-width:.18;fill:none;stroke-dasharray:8 1.5 1 1.5}
.dimx{stroke:%(a)s;stroke-width:.2;fill:none}.lead{stroke:%(a)s;stroke-width:.2;fill:none}
.ah{fill:%(a)s;stroke:none}.ahk{fill:#000;stroke:none}.dot{fill:%(a)s;stroke:none}
.bal{stroke:%(a)s;stroke-width:.25;fill:#fff}.acc{stroke:%(a)s;stroke-width:.3;fill:none}
.accd{stroke:%(a)s;stroke-width:.3;fill:none;stroke-dasharray:2.5 1.2}
.accf{fill:%(a)s;fill-opacity:.12;stroke:%(a)s;stroke-width:.25}
.fov{fill:%(a)s;fill-opacity:.08;stroke:%(a)s;stroke-width:.2;stroke-dasharray:2 1}
.box{stroke:#000;stroke-width:.25;fill:#fff}.boxg{stroke:#000;stroke-width:.25;fill:#eee}
.blk{stroke:#000;stroke-width:.35;fill:#fff}.blkg{stroke:#000;stroke-width:.35;fill:#f1f1f1}
.wire{stroke:#000;stroke-width:.35;fill:none}.wirea{stroke:%(a)s;stroke-width:.45;fill:none}
.wired{stroke:#000;stroke-width:.35;fill:none;stroke-dasharray:2 1}
.cut{stroke:#000;stroke-width:.35;fill:url(#hatch)}.cutg{stroke:#000;stroke-width:.3;fill:#ddd}
.silw{fill:#fff;stroke:none}.pv-outline{stroke:#000;stroke-width:.4;fill:none;stroke-linejoin:round}
.pv-sharp{stroke:#000;stroke-width:.2;fill:none;stroke-linejoin:round}.pv-smooth{stroke:#888;stroke-width:.12;fill:none}
.cv-outline{stroke:#000;fill:none;stroke-linejoin:round;stroke-linecap:round}.cv-sharp{stroke:#000;fill:none;stroke-linejoin:round;stroke-linecap:round}
.cv-smooth{stroke:#999;fill:none}.ghost{stroke:#9a9a9a !important}.ghostacc{stroke:%(a)s !important}
.thead{fill:#ececec;stroke:none}.tframe{stroke:#000;stroke-width:.35;fill:none}.tgrid{stroke:#000;stroke-width:.15;fill:none}
text{font-family:%(f)s;fill:#000}.td{fill:%(a)s}.tl{fill:%(a)s}.tb{fill:%(a)s;font-weight:bold}.tsm{fill:#444}.ta{fill:%(a)s}
""" % {"a": ACC, "f": FONT}
        defs = ('<pattern id="hatch" patternUnits="userSpaceOnUse" width="2" height="2" patternTransform="rotate(45)">'
                '<rect width="2" height="2" fill="#fff"/><line x1="0" y1="0" x2="0" y2="2" stroke="#000" stroke-width=".18"/></pattern>'
                + "".join(self.defs))
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297" '
                'data-sheet="%s" data-title="%s">\n<title>Risha drawing %s: %s</title>\n<style>%s</style>\n<defs>%s</defs>\n'
                '<rect width="420" height="297" fill="#fff"/>\n%s\n</svg>\n'
                % (self.key, esc(self.title), self.key, esc(self.title), css, defs, "\n".join(self.body)))


# ---------------------------------------------------------------- CAD line views
@lru_cache(maxsize=1)
def cad_views():
    v = json.load(open(os.path.join(CAD, "out", "views", "views.json")))
    return {r["file"]: r for r in v["views"]}


@lru_cache(maxsize=None)
def _cad_paths(fname):
    txt = open(os.path.join(CAD, "out", "views", fname)).read()
    return {m.group(1): m.group(2) for m in re.finditer(r'<path class="(\w+)" d="([^"]*)"', txt)}


class View:
    """Orthographic view placement: page = (ox + k * p.right, oy - k * p.up)."""
    DIRS = {
        "side_left": ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
        "front": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
        "top": ((0, 0, 1), (-1, 0, 0), (0, -1, 0)),
        "iso": ((1 / math.sqrt(3),) * 3, (-1 / math.sqrt(2), 1 / math.sqrt(2), 0), (-1 / math.sqrt(6), -1 / math.sqrt(6), 2 / math.sqrt(6))),
    }

    def __init__(self, direction, ox, oy, k):
        self.d, self.ox, self.oy, self.k = direction, ox, oy, k
        self.n, self.r, self.u = self.DIRS[direction]

    def __call__(self, p):
        p = list(p) + [0] * (3 - len(p))
        u = sum(a * b for a, b in zip(p, self.r))
        v = sum(a * b for a, b in zip(p, self.u))
        return (self.ox + self.k * u, self.oy - self.k * v)

    def depth(self, p):
        return sum(a * b for a, b in zip(p, self.n))
