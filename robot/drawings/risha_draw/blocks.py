"""Block-diagram helpers (boxes and orthogonal wires)."""
from .draft import MIN_FONT, wrap, tw


def block(sh, x, y, w, h, title, sub=None, cls="blk", size=MIN_FONT):
    sh.rect(x, y, w, h, cls)
    lines = wrap(title, w - 2, size)
    sl = wrap(sub, w - 2, size) if sub else []
    n = len(lines) + len(sl)
    ty = y + h / 2 - (n * size * 1.15) / 2 + size * 0.85
    for ln in lines:
        sh.text(x + w / 2, ty, ln, size, "middle", bold=True)
        ty += size * 1.15
    for ln in sl:
        sh.text(x + w / 2, ty, ln, size, "middle", cls="tsm")
        ty += size * 1.15
    return (x, y, w, h)


def wire(sh, pts, cls="wire", label=None, at=0, dx=1.0, dy=-1.0, anchor="start", arrow=True, val=None, size=MIN_FONT):
    sh.pline(pts, cls)
    if arrow:
        import math
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        sh.arrow(x1, y1, math.atan2(y1 - y0, x1 - x0), cls="acc" if "wirea" in cls else "k", ln=2.2, wd=1.4)
    if label or val is not None:
        (x0, y0), (x1, y1) = pts[at], pts[at + 1]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if abs(x1 - x0) < 0.01:      # vertical segment: label to the right
            sh.text(mx + dx + 0.5, my + 1.2, label, size, anchor, cls="ta", val=val)
        else:
            sh.text(mx + dx, my + dy, label, size, anchor, cls="ta", val=val)


def region(sh, x, y, w, h, title, at=None):
    """Dashed region with its title at the top left, or at page point at=(x, y) (baseline) to keep it clear of wires."""
    sh.rect(x, y, w, h, "accd")
    tx, ty = at if at else (x + 2, y + 5)
    sh.text(tx, ty, title, 4.0, bold=True, fill="#0B5FA5")
