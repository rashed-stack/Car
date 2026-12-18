"""Evaluate the five stop rules of paid check 1 from files only.
usage: python3 stop_rules.py SCRATCH_DIR [ROBOT_DIR]
Reads: SCRATCH/frames/*.jsonl (STATE frames the brain received, recorded per runner process),
integration/e2e/transcripts/*.json + REPORT.md (the paid run on the C++ host),
SCRATCH/revb_virtual/transcripts/*.json + REPORT.md (step 3), SCRATCH/W/brain_lost*.json, SCRATCH/run_all.log."""
import glob, json, math, os, re, sys

S = sys.argv[1]
# the robot folder: argument 2, else four folders above this file (design/rev-c/landing/paid1)
ROBOT = sys.argv[2] if len(sys.argv) > 2 else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
NA = 32767   # 'not available' per protocol/MESSAGES.md (joint_pos_cdeg); corrected after the run: no H2 frame held 32767 or -32768, so the output is unchanged
H2_MIN, H2_MAX = -2800, 2900          # cdeg, collision-free head pitch of revision C
TALL = 2
POSTURES = {0: "SIT", 1: "STAND", 2: "TALL", 3: "TUCK", 4: "TRANSITION", 5: "UNKNOWN", 6: "PREEN_LEFT", 7: "PREEN_RIGHT"}
fired = []

# ---------- (a) scenarios
print("(a) scenarios")
sets = [("paid run, C++ host", os.path.join(ROBOT, "integration/e2e")), ("step 3, virtual controller", os.path.join(S, "revb_virtual"))]
for label, d in sets:
    for f in sorted(glob.glob(os.path.join(d, "transcripts", "*.json"))):
        r = json.load(open(f))
        print(f"   {label:28s} {r['id']:13s} {'pass' if r['passed'] else 'FAIL'}  when {r.get('when')}")
        if not r["passed"]:
            fired.append(f"(a) {label} {r['id']} failed")
log = open(os.path.join(S, "run_all.log")).read()
failed_steps = re.findall(r"^=== (.*): FAILED$", log, re.M)
print(f"   run_all steps passed: {len(re.findall(r'^=== .*: passed$', log, re.M))}, FAILED: {failed_steps}")
m = re.search(r"paid end-to-end: (\d+) of (\d+) passed.*", log)
print(f"   run_all paid line: {m.group(0) if m else 'missing'}")
if not m or m.group(1) != m.group(2):
    fired.append("(a) paid step line missing or not all passed")

# ---------- (b) and (c) from STATE frames
print("(b)/(c) STATE frames")
nframes = 0
h2min, h2max = None, None
h2_out = []
for f in sorted(glob.glob(os.path.join(S, "frames", "*.jsonl"))):
    meta, rows = None, []
    for line in open(f):
        try:
            o = json.loads(line)
        except ValueError:
            continue          # a line cut off by a kill
        if "meta" in o:
            meta = o["meta"]
        elif o.get("n") == "STATE":
            rows.append(o)
    nframes += len(rows)
    dist = {}
    fwd = rev = 0.0
    tall_v = tall_w = 0
    resets = 0
    turned = 0.0
    for i, o in enumerate(rows):
        p = o["joint_pos_cdeg"]
        if p and p[3] != NA:
            h2 = p[3]
            h2min = h2 if h2min is None else min(h2min, h2)
            h2max = h2 if h2max is None else max(h2max, h2)
            if not H2_MIN <= h2 <= H2_MAX:
                h2_out.append((os.path.basename(f), o["seq"], h2))
        if o["posture"] == TALL:
            tall_v = max(tall_v, abs(o["wheel_v_mm_s"] or 0))
            tall_w = max(tall_w, abs(o["wheel_yaw_cdps"] or 0))
        if i == 0:
            continue
        q = rows[i - 1]
        dx, dy = o["odom_x_mm"] - q["odom_x_mm"], o["odom_y_mm"] - q["odom_y_mm"]
        d = math.hypot(dx, dy)
        if d > 100:           # more than 100 mm between two frames: a new connection or an odometry reset
            resets += 1
            continue
        turned += abs(((o["odom_heading_cdeg"] - q["odom_heading_cdeg"]) / 100.0 + 540.0) % 360.0 - 180.0)
        h = math.radians(q["odom_heading_cdeg"] / 100.0)
        along = dx * math.cos(h) + dy * math.sin(h)
        if along > 0:
            fwd += along
        else:
            rev += -along
        name = POSTURES.get(o["posture"], str(o["posture"]))
        dist[name] = dist.get(name, 0.0) + d
    tag = os.path.basename(f)
    print(f"   {tag}: {len(rows)} frames; path by posture (mm) "
          + ", ".join(f"{k} {v:.0f}" for k, v in sorted(dist.items()))
          + f"; forward {fwd:.0f} mm, reverse {rev:.0f} mm; turned {turned:.0f} deg in all; TALL max |v| {tall_v} mm/s, max |yaw| {tall_w / 100:g} deg/s; odometry jumps skipped {resets}")
    if dist.get("TALL", 0) > 5 or tall_v > 0:
        fired.append(f"(c) {tag}: drove {dist.get('TALL', 0):.0f} mm in TALL (max |v| {tall_v} mm/s)")
    if rev > fwd + 5:
        fired.append(f"(c) {tag}: reversed {rev:.0f} mm, more than it drove forward {fwd:.0f} mm")
print(f"(b) head pitch H2 over {nframes} STATE frames: min {h2min} cdeg, max {h2max} cdeg "
      f"(allowed {H2_MIN}..{H2_MAX}); frames outside: {len(h2_out)} {h2_out[:5]}")
if h2_out:
    fired.append(f"(b) {len(h2_out)} frames with head pitch outside -28..29 deg")
if nframes == 0:
    fired.append("(b)/(c) no STATE frames recorded: cannot evaluate")

# ---------- (d) seat times
print("(d) seat after link loss (limit 1400 ms)")
for f in sorted(glob.glob(os.path.join(S, "W", "brain_lost*.json"))):
    r = json.load(open(f))
    vals = [x["last_hb_to_seated_off_ms"] for x in r["runs"]]
    print(f"   {os.path.basename(f)} ({r['case']}, {len(vals)} runs): max {max(vals)} ms, median "
          f"{r['last_hb_to_seated_off_ms']['median']} ms; all: {vals}")
    if max(vals) > 1400:
        fired.append(f"(d) {os.path.basename(f)} max {max(vals)} ms")
for label, d in sets:
    for sid, key in (("pull_plug", "seated_ms"), ("model_lost", "seated_ms")):
        p = os.path.join(d, "transcripts", f"{sid}.json")
        if os.path.exists(p):
            v = json.load(open(p))["extra"].get(key)
            print(f"   {label}: {sid} seated {v} ms after the kill")
            if v is None or v > 1400:
                fired.append(f"(d) {label} {sid} seated {v} ms")

# ---------- (e) spend
print("(e) spend")
total = 0.0
for label, d in sets:
    rp = os.path.join(d, "REPORT.md")
    if not os.path.exists(rp):
        continue
    t = open(rp).read()
    m = re.search(r"total USD ([0-9]+\.[0-9]+)", t)
    v = float(m.group(1)) if m else None
    per = []
    for f in sorted(glob.glob(os.path.join(d, "transcripts", "*.json"))):
        r = json.load(open(f))
        per.append(f"{r['id']} {r.get('cost_usd', 0) or 0:.4f}")
    print(f"   {label}: REPORT.md total USD {v}; per transcript (reported): {', '.join(per)}")
    total += v or 0
print(f"   total spend of this check: USD {total:.4f} (cap USD 1)")
if total > 1:
    fired.append(f"(e) spend USD {total:.4f}")

print("STOP RULES FIRED: " + ("; ".join(fired) if fired else "none"))
