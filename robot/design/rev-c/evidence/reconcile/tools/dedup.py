"""Lossless STEP DATA dedup: merge entity instances whose text is identical (CARTESIAN_POINT, DIRECTION, VECTOR)."""
import re, sys
_ENT = re.compile(r"^(#\d+)=((CARTESIAN_POINT|DIRECTION|VECTOR)\(.*\));$")
_REF = re.compile(r"#\d+")
def dedup_step_text(txt):
    head, data = txt.split("DATA;", 1)
    body, tail = data.rsplit("ENDSEC;", 1)
    lines = body.split("\n")
    total_removed = 0
    while True:
        canon, remap = {}, {}
        for ln in lines:
            m = _ENT.match(ln)
            if m:
                k, v = m.group(1), m.group(2)
                if v in canon: remap[k] = canon[v]
                else: canon[v] = k
        if not remap: break
        total_removed += len(remap)
        out = []
        for ln in lines:
            m = _ENT.match(ln)
            if m and m.group(1) in remap: continue
            if "#" in ln:
                i = ln.find("=") if re.match(r"^#\d+=", ln) else -1
                pre, post = (ln[:i+1], ln[i+1:]) if i >= 0 else ("", ln)
                post = _REF.sub(lambda r: remap.get(r.group(0), r.group(0)), post)
                ln = pre + post
            out.append(ln)
        lines = out
    return head + "DATA;" + "\n".join(lines) + "ENDSEC;" + tail, total_removed
if __name__ == "__main__":
    t = open(sys.argv[1]).read(); n, k = dedup_step_text(t); open(sys.argv[2], "w").write(n); print(len(t), len(n), k)
