"""Stern and bow sensor floor spots relative to the wheel centres, per pose (design mass, settled)."""
import sys; sys.path.insert(0, sys.argv[1])
import exp_glide as E
for pose in ("sit", "stand", "tall"):
    p = E._edge_points(pose, "design")
    t = p["tail_roller"]; tl = p["tyre_left"]
    out = []
    for n, q in p.items():
        if n.startswith("cliff_stern"):
            out.append("%s behind tail %.1f mm, outboard %.1f mm" % (n, (t[0] - q[0]) * 1000, (abs(q[1]) - abs(t[1])) * 1000))
        if n.startswith("cliff_bow_left"):
            out.append("%s ahead of wheel centre %.1f mm, outboard %.1f mm" % (n, (q[0] - tl[0]) * 1000, (abs(q[1]) - abs(tl[1])) * 1000))
    print(pose, "; ".join(out))
