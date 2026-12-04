"""Poses lane: build the list of poses and moves to check in the revision C model (posecheck.py input).
Reads the base spec, persona/expressions.json, brain/risha_brain/data/expressions.json and every skill clip."""
import glob, json, os, sys
ROBOT = os.environ.get("MC_ROBOT", "/home/user/Car/robot")
spec = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
KNOCK_H2 = [float(x) for x in os.environ.get("MC_KNOCK_H2", "32,28").split(",")]
J6 = ("N1", "N2", "H1", "H2", "H3", "T1")
EP = spec["expressive_poses_deg"]
REST = {"N1": EP["neutral"]["N1"], "N2": EP["neutral"]["N2"], "H1": 0.0, "H2": 0.0, "H3": 0.0, "T1": 0.0}
jr = {j["name"].split("_")[0]: j["range_deg"] for j in spec["joints"]}
SOFT = {k: (jr[k][0] + 2, jr[k][1] - 2) for k in J6}
E = spec["safety_limits"]["neck_head_keepout"]["envelope_deg"]
cases = []

def add(name, wps, body="sit", path=True, tip=(), source=""):
    cases.append(dict(name=name, body=body, path=path, waypoints=[{k: round(float(v), 3) for k, v in w.items()} for w in wps],
                      tip_ground_ok=list(tip), source=source))

# 1. body poses with the neck at rest, tail at both ends
for b in ("sit", "stand", "tall"):
    add("rest pose, tail -28..+28 [%s]" % b, [REST, dict(REST, T1=-28), dict(REST, T1=28)], b, path=False, source="spine posture")
# 2. named expressive poses (spec) from rest and back; static in stand and tall
SPINE_OWNED = ("tuck", "preen_left", "preen_right", "knock")
for n, P in EP.items():
    if n.startswith("_") or n in SPINE_OWNED:
        continue
    q = dict(REST, **{k: v for k, v in P.items() if k in J6})
    add("spec pose %s: rest -> pose -> rest" % n, [REST, q, REST], "sit", source="spec expressive_poses_deg")
    for b in ("stand", "tall"):
        add("spec pose %s [%s]" % (n, b), [q], b, path=False, source="spec expressive_poses_deg")
# 3. spine-owned postures (straight joint-space lines via rest; firmware path_start)
for n in ("tuck", "preen_left", "preen_right"):
    q = dict(REST, **{k: v for k, v in EP[n].items() if k in J6})
    add("spine %s: rest -> pose -> rest" % n, [REST, q, REST], source="spine POSTURE (limits.json poses)")
add("spine tuck at revision B N1 -40 (comparison)", [REST, dict(REST, N1=-40, N2=-20, H1=148, H2=-20), REST], source="revision B limits.json")
kp = EP["knock"]
for h2 in KNOCK_H2:
    for appr in (10.0, 11.0):
        a = dict(REST, N1=kp["N1"] - appr, N2=kp["N2"], H2=h2)
        press = dict(a, N1=E["N1"][1])          # the spine never commands N1 past env_n1_max (73)
        add("spine knock H2 %g, approach %g deg: rest -> approach -> N1 %g -> approach -> rest" % (h2, appr, E["N1"][1]),
            [REST, a, dict(a, N1=kp["N1"]), press, a, REST], tip=(2, 3), source="spine KNOCK (motion.cpp)")
# 4. persona expressions (persona semantics: each joint moves only in the segment ending at a frame naming it)
def persona_wps(frames, start, loop, k=1.0):
    seq = list(frames)
    if loop and seq:
        dur = seq[-1]["t_ms"]
        seq = seq + [dict(f, t_ms=f["t_ms"] + dur + 1) for f in frames]
    key = {j: [(0, start[j])] for j in J6}
    for f in seq:
        for j, v in f["joints"].items():
            key[j].append((f["t_ms"], start[j] + k * (v - start[j])))
    times = sorted({0} | {f["t_ms"] for f in seq})
    def val(j, t):
        ks = key[j]
        for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
            if t0 <= t <= t1:
                return v0 + (v1 - v0) * (t - t0) / max(t1 - t0, 1e-9)
        return ks[-1][1]
    wps = [{j: val(j, t) for j in J6} for t in times]
    return wps + [dict(start)]
pe = json.load(open(ROBOT + "/persona/expressions.json"))
for s in pe["states"]:
    if not s["frames"]:
        continue
    for k in (1.0, 0.5):
        add("persona %s x%g (from rest%s, back to rest)" % (s["id"], k, ", two loops" if s.get("loop") else ""),
            persona_wps(s["frames"], REST, s.get("loop"), k), source="persona/expressions.json")
    add("persona %s x1 [stand]" % s["id"], persona_wps(s["frames"], REST, s.get("loop")), "stand", path=False, source="persona/expressions.json")
    add("persona %s x1 [tall]" % s["id"], persona_wps(s["frames"], REST, s.get("loop")), "tall", path=False, source="persona/expressions.json")
for g, s in pe["gestures"].items():
    add("persona gesture %s (from rest, back)" % g, persona_wps(s["frames"], REST, False), source="persona/expressions.json")
# 5. the brain's own copy (sequential frames; rel = start + off*i, abs = deg*i, as gestures.py plays them), clamped like body.py
def h2max(h1, h3):
    return min(E["H2"][1], E["H2_max_base"] - E["H2_per_abs_H1"] * abs(h1) - E["H2_per_abs_H3"] * abs(h3))
def clampq(q):
    q = {j: min(SOFT[j][1], max(SOFT[j][0], v)) for j, v in q.items()}
    q["N1"] = min(E["N1"][1], max(E["N1"][0], q["N1"])); q["N2"] = min(E["N2"][1], max(E["N2"][0], q["N2"]))
    q["H1"] = max(-E["H1"][1], min(E["H1"][1], q["H1"])); q["H3"] = max(-E["H3"][1], min(E["H3"][1], q["H3"]))
    q["H2"] = max(E["H2"][0], min(h2max(q["H1"], q["H3"]), q["H2"]))
    return q
be = json.load(open(ROBOT + "/brain/risha_brain/data/expressions.json"))["expressions"]
starts = {"rest": REST, "look_up": dict(REST, H2=E["H2_max_base"]), "turned_-148_down": dict(REST, H1=-148, H2=E["H2"][0])}
for name, g in be.items():
    for sn, st in starts.items():
        for inten in ((0.6, 1.0) if sn == "rest" else (1.0,)):
            q, wps = dict(st), [dict(st)]
            for fr in g["frames"]:
                t = {}
                for j, off in fr.get("rel", {}).items():
                    t[j] = st[j] + off * inten
                for j, deg in fr.get("abs", {}).items():
                    t[j] = deg * inten
                if not t:
                    continue
                q = clampq(dict(q, **t))
                wps.append(dict(q))
            wps.append(dict(st))
            add("brain %s x%g from %s (and back)" % (name, inten, sn), wps, source="brain/risha_brain/data/expressions.json")
# the persona values the brain should play at revision C (expressions.diff): working at -25/-28
# 6. skill clips (normalised to the revision C soft range; sequential frames as gestures.play_clip sends them)
for f in sorted(glob.glob(ROBOT + "/persona/skills*/*/moves/*.json")):
    doc = json.load(open(f))
    q, wps = dict(REST), [dict(REST)]
    for fr in doc["frames"]:
        for j, v in fr["joints"].items():
            lo, hi = SOFT[j]
            q[j] = lo + (v + 1) / 2 * (hi - lo)
        wps.append(dict(q))
    wps.append(dict(REST))
    rel = f.split("/persona/")[1]
    add("clip %s (from rest, back)" % rel, wps, source=rel)
    for b in ("stand", "tall"):
        add("clip %s [%s]" % (rel, b), wps, b, path=False, source=rel)
json.dump(dict(cases=cases), open(OUT, "w"), indent=0)
n = sum(len(c["waypoints"]) for c in cases)
print(len(cases), "cases,", n, "waypoints")
