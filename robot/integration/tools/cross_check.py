"""Cross-package checks (review of the mind packages, 2026-12-04).

Each check reads the packages as they are now and prints one line:
  PASS  the packages agree;
  FAIL  they disagree in a way that is a defect (exit status 1);
  WARN  a known open issue, named by its open spec proposal or review finding. A WARN does not fail
        the run; it keeps the issue visible by name until the owner closes it. Revision C (design/rev-c)
        took in the proposals these checks used to warn about (Q16, Q19, Q22, Q23, Q25, Q26, Q31): at
        revision C each of them is a FAIL when broken.

    python3 tools/cross_check.py [--build DIR]      # DIR: a configured C++ host build (for the limits check)
    python3 tools/cross_check.py --only limits_outside_crc --build DIR

Checks:
  limits_outside_crc  (P-09) every figure of limits.json that the C++ build carries outside the limits
                      checksum (reflex, link, hip poses, body pitch, wheel radius, track, spine poses,
                      joint table, revision C rules) equals limits.json, which the brain and the virtual
                      controller read.
  ext_crc_coverage    (Q22, revision C) the second checksum limits_ext_crc32 (HELLO_ACK) covers 100 % of
                      every group the spec's realtime_controller.limits_checksum.must_also_cover names
                      (the paths are written here, apart from limits.json's own LIMITS_EXT list, and each
                      figure is changed once to see the checksum move); and every figure of the generated
                      header that the controller core uses is covered by one of the two checksums.
  ctest_count         (I-11) the firmware README and VERIFICATION figures equal this build's ctest count.
  head_pitch          (I-1, P-10, Q19, Q23) head pitch H2 against the collision-free range of the head of
                      the spec's revision (integration/collision_free.json, measured on the CAD by
                      tools/gapmap.py and tools/make_collision_free.py): the file's revision, the range the
                      brain clamps to (its revision B copy while the spec is at B, the limits.json envelope
                      after), the brain's expressions, shipped skill clips, the persona's expressions, the
                      spine's poses and the envelope in limits.json. Every one FAILs when outside.
  expressions_source  (Q19, spec single_source.expressions) the brain's expressions.json is the file
                      brain/scripts/gen_expressions.py makes from persona/expressions.json, byte for byte.
  guest_house_controls (B07, S4, Q25) what a guest may do with house tools: never a lock, alarm, garage,
                      camera or generic service tool; with the guest switch off (the product default) not
                      even the lights or blinds; with it on, lights and blinds yes; and the refusal is one of
                      the three lines of the spec.
  confirm_question    (S5, Q26) the spoken confirmation names the account, the recipient and how many more,
                      the first words, and how to answer ("Hold my crown"), in English and in Arabic (round 6),
                      in at most 30 words, and the phone text names every recipient; no skill text promises
                      that a guest's (or any) spoken yes sends something.
  guest_memory        (S20, Q31) a guest may make exactly two memory calls, leave_message and forget_me;
                      remember, recall and forget stay owner only; the persona's memory README promises
                      only what the brain does.
  shipped_clips       (I-7) the movement clips shipped with the persona skills play through the app's play
                      tool as the app builds it (FAIL if not; fixed in the brain since 2026-12-04).
"""
from __future__ import annotations

import argparse
import asyncio
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
INTEG = os.path.abspath(os.path.join(HERE, ".."))
ROBOT = os.path.abspath(os.path.join(INTEG, ".."))
BRAIN = os.path.join(ROBOT, "brain")
sys.path.insert(0, BRAIN)
sys.path.insert(0, os.path.join(ROBOT, "protocol"))

RESULTS: list[tuple[str, str, str]] = []


def say(status: str, check: str, text: str):
    RESULTS.append((status, check, text))
    print(f"{status:4s}  {check}: {text}", flush=True)


def limits() -> dict:
    return json.load(open(os.path.join(ROBOT, "protocol", "limits.json")))


# ------------------------------------------------------------------ P-09

def _header_values(path: str) -> dict[str, list[int]]:
    """constexpr name -> list of ints, from the generated limits header."""
    out = {}
    text = open(path).read()
    for m in re.finditer(r"constexpr\s+\w+\s+(k_\w+)(?:\[\d+\])?\s*=\s*([^;]+);", text):
        nums = [int(x) for x in re.findall(r"-?\d+", m.group(2))]
        out[m.group(1)] = nums
    joints = re.search(r"kJoints\[kNumJoints\]\s*=\s*\{(.*?)\n\};", text, re.S)
    if joints:
        for line in joints.group(1).strip().splitlines():
            nums = re.findall(r"-?\d+", line.replace('"', " ").split('"')[0])
            parts = [p.strip() for p in line.strip().strip("{},").split(",")]
            jid = parts[1].strip('" ')
            out[f"joint_{jid}"] = [int(p) if re.fullmatch(r"-?\d+", p) else (1 if p == "true" else 0 if p == "false" else p)
                                   for p in parts[2:]]
            del nums
    rules = re.search(r"namespace rules \{(.*?)\}\s*//\s*namespace rules", text, re.S)
    if rules:
        for m in re.finditer(r"constexpr\s+\w+\s+(\w+)(?:\[\d+\])?\s*=\s*([^;]+);", rules.group(1)):
            out[f"rules::{m.group(1)}"] = [int(x) for x in re.findall(r"-?\d+", m.group(2))]
    return out


def check_limits_outside_crc(build: str | None):
    name = "limits_outside_crc"
    L = limits()
    hdr = os.path.join(build or "", "gen", "risha_gen", "limits.h")
    if not build or not os.path.exists(hdr):
        say("FAIL", name, f"no generated header at {hdr}; give --build with a configured C++ host build")
        return
    H = _header_values(hdr)
    want: dict[str, list[int]] = {}
    for blk in ("reflex", "link"):
        for k, v in L[blk].items():
            if isinstance(v, int) and not isinstance(v, bool):
                want[f"k_{k}"] = [v]
    hips = L["poses"]["hips"]
    for k in ("sit", "stand", "tall", "spec_tall"):
        want[f"k_hip_{k}_cdeg"] = [hips[f"{k}_cdeg"]]
    for k, v in L["poses"]["body_pitch_cdeg"].items():
        want[f"k_body_pitch_{k}_cdeg"] = [v]
    want["k_neck_rest_cdeg"] = L["poses"]["neck_rest_cdeg"]
    for k in ("tuck", "knock", "preen_left", "preen_right"):
        want[f"k_{k}_cdeg"] = L["poses"][f"{k}_cdeg"]
    g = L["bodies"]["glide"]
    want["k_wheel_radius_um"] = [g["wheel_radius_um"]]
    want["k_track_um"] = [g["track_um"]]
    fields = ["hard_min_cdeg", "hard_max_cdeg", "min_cdeg", "max_cdeg", "speed_cap_dps", "torque_cap_permille",
              "torque_cap_retract_permille", "current_cap_mA", "temp_slow_C", "temp_sit_C", "temp_cut_C",
              "stall_ms", "rest_cdeg"]
    for j in L["joints"]:
        want[f"joint_{j['id']}"] = [1 if j["assembly"] == "core" else 0] + [j[f] for f in fields]
    for k, v in (L.get("rules") or {}).items():          # revision C rules (namespace rules in the header)
        if isinstance(v, bool):
            continue
        if isinstance(v, int):
            want[f"rules::{k}"] = [v]
        elif isinstance(v, list) and all(isinstance(x, int) for x in v):
            want[f"rules::{k}"] = list(v)
    bad, missing = [], []
    for k, v in want.items():
        if k not in H:
            missing.append(k)
        elif H[k] != v:
            bad.append(f"{k}: build {H[k]} vs limits.json {v}")
    if missing:
        say("FAIL", name, f"{len(missing)} figures not found in {hdr}: {', '.join(missing[:8])}")
    if bad:
        say("FAIL", name, f"the C++ build carries {len(bad)} figures that differ from protocol/limits.json, which the "
                          f"checksum at HELLO cannot see: " + "; ".join(bad[:6]))
    if not bad and not missing:
        say("PASS", name, f"{len(want)} figure groups outside the first checksum match limits.json in {hdr}")


# ------------------------------------------------------------------ Q22 (revision C): the second checksum

# The groups of spec realtime_controller.limits_checksum.must_also_cover, as limits.json paths written here
# (not read from limits.json's own LIMITS_EXT list, which is what is being checked). A key ending in "*" takes
# every figure under it.
def must_also_cover(L: dict) -> dict[str, list[tuple]]:
    groups: dict[str, list[tuple]] = {}
    groups["joints: hard_min, hard_max and rest of each joint"] = [
        ("joints", i, f) for i in range(len(L["joints"])) for f in ("hard_min_cdeg", "hard_max_cdeg", "rest_cdeg")]
    P = L["poses"]
    poses = [("poses", "hips", f"{k}_cdeg") for k in ("sit", "stand", "tall")]
    poses += [("poses", "body_pitch_cdeg", k) for k in ("sit", "stand", "tall")]
    poses += [("poses", "neck_rest_cdeg", i) for i in range(5)]
    poses += [("poses", f"{k}_cdeg", i) for k in ("tuck", "preen_left", "preen_right", "knock") for i in range(5)]
    groups["poses: hips, body pitch, neck rest, tuck, preen left and right, knock (five joints)"] = poses
    del P
    groups["bodies: Glide wheel radius and track"] = [("bodies", "glide", "wheel_radius_um"), ("bodies", "glide", "track_um")]
    for blk in ("reflex", "link"):
        groups[f"{blk}: every figure"] = [(blk,) + p for p in _num_paths(L[blk])]
    R = L.get("rules") or {}

    def rules_where(pred):
        return [("rules",) + p for p in _num_paths(R) if pred(str(p[0]))]
    timing = ("loop_", "max_single_gap", "sit_", "wheel_mismatch", "transmit_blocked", "power_up")
    groups["revision C wheel rules"] = rules_where(lambda k: k.startswith(
        ("arc_", "slope_mode", "wheel_start", "reverse_", "retrace_", "backoff_", "travel_")))
    groups["revision C cliff figures"] = rules_where(lambda k: k.startswith("cliff_"))
    groups["revision C knock figures"] = rules_where(lambda k: k.startswith("knock_"))
    groups["firmware timing figures"] = rules_where(lambda k: k.startswith(timing))
    return groups


def _get(o, path):
    for p in path:
        o = o[p]
    return o


def _set_bumped(L, path):
    """A copy of L with the figure at path changed by one (or minus one where plus one does not fit the wire)."""
    import copy
    M = copy.deepcopy(L)
    o = M
    for p in path[:-1]:
        o = o[p]
    o[path[-1]] += 1
    return M


def ext_coverage(L: dict, ref_codec, body: int) -> dict[str, tuple[int, int, list[str]]]:
    """group -> (figures, covered, names of the figures not covered by limits_ext_crc32)."""
    base = ref_codec.limits_ext_crc32(L, body)
    out = {}
    for g, paths in must_also_cover(L).items():
        miss = []
        for path in paths:
            try:
                c = ref_codec.limits_ext_crc32(_set_bumped(L, path), body)
            except Exception:  # noqa: BLE001 - a figure that cannot be packed at +1 is tried at -1
                M = _set_bumped(L, path)
                o = M
                for p in path[:-1]:
                    o = o[p]
                o[path[-1]] -= 2
                c = ref_codec.limits_ext_crc32(M, body)
            if c == base:
                miss.append(".".join(str(x) for x in path))
        out[g] = (len(paths), len(paths) - len(miss), miss)
    return out


def check_ext_crc_coverage(build: str | None):
    name = "ext_crc_coverage"
    L = limits()
    import ref_codec
    if not hasattr(ref_codec, "limits_ext_crc32"):
        say("FAIL", name, "protocol/ref_codec.py has no limits_ext_crc32 (protocol 2.1, Q22)")
        return
    body = L["body_types"]["glide"]
    cov = ext_coverage(L, ref_codec, body)
    short = [f"{g.split(':')[0]} {c}/{n}" for g, (n, c, _) in cov.items()]
    gaps = {g: m for g, (n, c, m) in cov.items() if m or n == 0}
    if gaps:
        say("FAIL", name, "limits_ext_crc32 does not cover every figure of must_also_cover: " + "; ".join(
            f"{g.split(':')[0]}: {', '.join(m[:6]) or 'no figures found'}" for g, m in gaps.items()))
    else:
        say("PASS", name, "limits_ext_crc32 covers 100 % of every must_also_cover group (" + ", ".join(short) + ")")
    # the build: its LIMITS_EXT table lists the same figures, in the same order, as limits.json
    hdr = os.path.join(build or "", "gen", "risha_gen", "limits.h")
    if not build or not os.path.exists(hdr):
        say("FAIL", name, f"no generated header at {hdr}; give --build with a configured C++ host build")
        return
    text = open(hdr).read()
    m = re.search(r"kLimitsExt\[kLimitsExtCount\]\s*=\s*\{(.*?)\n\};", text, re.S)
    hdr_paths = re.findall(r"//\s*(\S+)", m.group(1)) if m else []
    want_paths = [p for p, _ in L["limits_ext"]["fields"]]
    if hdr_paths != want_paths:
        say("FAIL", name, f"the build's LIMITS_EXT table ({len(hdr_paths)} figures) is not limits.json's "
                          f"({len(want_paths)}) in the same order: the spine would checksum other figures")
    else:
        say("PASS", name, f"the build's LIMITS_EXT table lists the same {len(hdr_paths)} figures in the same order")
    # figures of the header that the controller core uses must be covered by one of the two checksums
    base1, base2 = ref_codec.limits_crc32(L, body), ref_codec.limits_ext_crc32(L, body)
    core_src = ""
    for f in glob.glob(os.path.join(ROBOT, "firmware", "core", "**", "*.*"), recursive=True):
        if f.endswith((".cpp", ".h", ".hpp")):
            core_src += open(f, errors="replace").read()
    hits = []
    for mm in re.finditer(r"constexpr\s+\w+\s+(k_\w+)(\[\d+\])?\s*=\s*[^;]+;\s*//\s*([a-z_]+\.[a-z0-9_]+)", text):
        const, path = mm.group(1), tuple(mm.group(3).split("."))
        try:
            v = _get(L, path)
        except (KeyError, TypeError):
            continue
        idxs = range(len(v)) if isinstance(v, list) else [None]
        for i in idxs:
            pth = path + ((i,) if i is not None else ())
            M = _set_bumped(L, pth)
            try:
                c1, c2 = ref_codec.limits_crc32(M, body), ref_codec.limits_ext_crc32(M, body)
            except Exception:  # noqa: BLE001
                continue
            if c1 == base1 and c2 == base2 and re.search(r"\b" + re.escape(const) + r"\b", core_src):
                hits.append(".".join(str(x) for x in pth) + f" ({const})")
    for k in ("hip_sit", "hip_stand", "hip_tall", "hip_spec_tall"):
        const = f"k_{k}_cdeg"
        pth = ("poses", "hips", k[4:] + "_cdeg")
        if re.search(r"\b" + const + r"\b", core_src):
            M = _set_bumped(L, pth)
            if ref_codec.limits_crc32(M, body) == base1 and ref_codec.limits_ext_crc32(M, body) == base2:
                hits.append(".".join(pth) + f" ({const})")
    if hits:
        say("FAIL", name, f"the controller core uses {len(hits)} figures that neither checksum covers: " + ", ".join(hits[:8]))
    else:
        say("PASS", name, "every figure the controller core uses from the header is covered by limits_crc32 or "
                          "limits_ext_crc32")


def _num_paths(o, pre=()):
    if isinstance(o, bool):
        return
    if isinstance(o, int):
        yield pre
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _num_paths(v, pre + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from _num_paths(v, pre + (i,))


def _bump(o, path):
    for p in path[:-1]:
        o = o[p]
    o[path[-1]] += 7


# ------------------------------------------------------------------ I-11

def check_ctest_count(build: str | None):
    name = "ctest_count"
    if not build or not os.path.isdir(build):
        say("FAIL", name, "give --build")
        return
    p = subprocess.run(["ctest", "-N"], cwd=build, capture_output=True, text=True)
    m = re.search(r"Total Tests:\s*(\d+)", p.stdout)
    if not m:
        say("FAIL", name, "ctest -N gave no count")
        return
    n = int(m.group(1))
    bad = []
    for doc, pats in (("README.md", [r"#\s*(\d+) tests"]),
                      ("VERIFICATION.md", [r"ctest: (\d+) of (\d+) pass", r"\| (\d+) of (\d+) pass"])):
        text = open(os.path.join(ROBOT, "firmware", doc)).read()
        # the current part only (a "# History" part keeps earlier revisions' figures as the record), and only
        # the lines about the ctest suite (not, for example, the protocol scenario runs)
        text = re.split(r"^# History", text, maxsplit=1, flags=re.M)[0]
        text = "\n".join(ln for ln in text.splitlines()
                         if not ln.startswith("|") or re.search(r"ctest|suite", ln, re.I))
        found = [int(x) for pat in pats for mm in re.finditer(pat, text) for x in mm.groups()]
        if not found:
            bad.append(f"{doc}: no test count found")
        bad += [f"{doc} says {x}" for x in found if x != n]
    if bad:
        say("FAIL", name, f"this build has {n} ctest tests; " + "; ".join(sorted(set(bad))))
    else:
        say("PASS", name, f"firmware README and VERIFICATION say {n} tests, as ctest -N does")


# ------------------------------------------------------------------ I-1, P-10

def check_head_pitch():
    name = "head_pitch"
    cf = json.load(open(os.path.join(INTEG, "collision_free.json")))
    lo, hi = cf["H2_min_cdeg"] / 100.0, cf["H2_max_cdeg"] / 100.0
    spec_rev = str(json.load(open(os.path.join(ROBOT, "design", "spec.json"))).get("revision", "B"))
    cf_rev = str(cf["applies_while_spec_revision_starts_with"])
    head = f"the revision {cf_rev} head"
    if not spec_rev.startswith(cf_rev):
        # the range was measured on another head: every comparison below would be against the wrong parts
        say("FAIL", name, f"spec revision {spec_rev}: integration/collision_free.json is for revision {cf_rev}; "
                          "rebuild it from the CAD of this revision (tools/gapmap.py, tools/make_collision_free.py)")
    else:
        say("PASS", name, f"integration/collision_free.json is for revision {cf_rev}, the spec's: H2 {lo:g}..{hi:g} deg")
    L = limits()
    S = L["safety"]
    env = (S["env_h2_min_cdeg"] / 100.0, S["env_h2_max_base_cdeg"] / 100.0)
    # the range the brain clamps to: its own revision B copy while the spec is at B, the limits.json envelope after
    td = json.load(open(os.path.join(BRAIN, "risha_brain", "data", "tool_defaults.json"))).get("head_pitch_rev_b") or {}
    brain_b_active = bool(td) and spec_rev.startswith(str(td.get("applies_while_spec_revision_starts_with", "B")))
    if brain_b_active:
        rng, what = (td.get("H2_min_deg"), td.get("H2_max_deg")), "brain tool_defaults head_pitch_rev_b"
    else:
        rng, what = env, "the limits.json envelope (env_h2_min_cdeg, env_h2_max_base_cdeg), which the brain clamps to"
    if rng[0] is None or rng[1] is None or rng[0] < lo or rng[1] > hi:
        say("FAIL", name, f"{what} is {rng[0]}..{rng[1]} deg, outside the collision-free {lo:g}..{hi:g} deg of {head}")
    else:
        say("PASS", name, f"the brain clamps head pitch to {rng[0]:g}..{rng[1]:g} deg ({what.split(',')[0]}), inside "
                          f"the collision-free {lo:g}..{hi:g} deg")
    # brain expressions (absolute targets)
    bx = json.load(open(os.path.join(BRAIN, "risha_brain", "data", "expressions.json")))["expressions"]
    out = [f"{n} frame {i}: H2 {f['abs']['H2']}" for n, e in bx.items() for i, f in enumerate(e.get("frames", []))
           if "H2" in (f.get("abs") or {}) and not lo <= f["abs"]["H2"] <= hi]
    say("FAIL" if out else "PASS", name, ("brain expressions outside the range: " + "; ".join(out[:6])) if out
        else f"brain expressions: every absolute H2 target inside {lo:g}..{hi:g} deg")
    # shipped skill clips (normalised: -1 soft minimum, +1 soft maximum)
    h2 = L["joints"][3]
    smin, smax = h2["min_cdeg"] / 100.0, h2["max_cdeg"] / 100.0
    clips_out = []
    for path in sorted(glob.glob(os.path.join(ROBOT, "persona", "skills", "*", "moves", "*.json"))):
        for i, fr in enumerate(json.load(open(path)).get("frames", [])):
            v = (fr.get("joints") or {}).get("H2")
            if v is not None:
                deg = smin + (v + 1.0) / 2.0 * (smax - smin)
                if not lo <= deg <= hi:
                    clips_out.append(f"{os.path.relpath(path, ROBOT)} frame {i}: H2 {deg:.1f} deg")
    say("FAIL" if clips_out else "PASS", name, ("shipped clips outside the range: " + "; ".join(clips_out[:6]))
        if clips_out else "shipped skill clips: H2 inside the range even read against the soft range")
    # persona expressions (the one authored copy since revision C, Q19)
    px = json.load(open(os.path.join(ROBOT, "persona", "expressions.json")))
    pout = []
    for group in ("states", "gestures"):
        items = px.get(group) or []
        items = [dict(v, id=k) for k, v in items.items()] if isinstance(items, dict) else items
        for e in items:
            for i, f in enumerate(e.get("frames", [])):
                v = (f.get("joints") or {}).get("H2")
                if v is not None and not lo <= v <= hi:
                    pout.append(f"{e.get('id')} frame {i} ({v} deg)")
    if pout:
        say("FAIL", name, f"persona/expressions.json has {len(pout)} frames with H2 outside {lo:g}..{hi:g} deg "
                          f"({', '.join(pout[:3])}{', ...' if len(pout) > 3 else ''})")
    else:
        say("PASS", name, f"persona expressions: H2 inside {lo:g}..{hi:g} deg")
    # spine poses and the envelope (limits.json): the spine commands them itself (Q16, Q23)
    poses = {k: S[k][3] / 100.0 for k in ("pose_tuck_cdeg", "pose_preen_left_cdeg", "pose_preen_right_cdeg",
                                          "pose_knock_cdeg", "pose_rest_cdeg")}
    pose_out = [f"{k[5:-5]} {v:g}" for k, v in poses.items() if not lo <= v <= hi]
    if pose_out or env[0] < lo or env[1] > hi:
        say("FAIL", name, f"limits.json lets the spine and JOINT_MOVE use H2 {env[0]:g}..{env[1]:g} deg"
                          + (f", and the spine's own poses use H2 {', '.join(pose_out)} deg" if pose_out else "")
                          + f": outside the collision-free {lo:g}..{hi:g} deg of {head}")
    else:
        say("PASS", name, f"limits.json envelope (H2 {env[0]:g}..{env[1]:g} deg) and the spine's poses "
                          f"({', '.join(f'{k[5:-5]} {v:g}' for k, v in poses.items())}) inside the range")


def check_expressions_source():
    """Q19 (spec safety_limits.neck_head_keepout.single_source.expressions): the brain plays a copy generated byte
    for byte from persona/expressions.json, never a hand-kept second copy."""
    name = "expressions_source"
    gen = os.path.join(BRAIN, "scripts", "gen_expressions.py")
    if not os.path.exists(gen):
        say("FAIL", name, "brain/scripts/gen_expressions.py is missing: the brain keeps its own expressions")
        return
    p = subprocess.run([sys.executable, gen, "--check", "--persona", os.path.join(ROBOT, "persona", "expressions.json"),
                        "--limits", os.path.join(ROBOT, "protocol", "limits.json"),
                        "--out", os.path.join(BRAIN, "risha_brain", "data", "expressions.json")],
                       cwd=BRAIN, capture_output=True, text=True, timeout=120)
    text = (p.stdout + p.stderr).strip().splitlines()
    if p.returncode == 0:
        say("PASS", name, "brain/risha_brain/data/expressions.json is what gen_expressions.py makes from "
                          "persona/expressions.json")
    else:
        say("FAIL", name, f"brain expressions are not generated from persona/expressions.json (gen_expressions.py "
                          f"--check exit {p.returncode}: {' / '.join(text[-2:])})")


# ------------------------------------------------------------------ B07, S4, S5, S20

def _guest_policy():
    from risha_brain.policy import Policy
    p = Policy()
    assert p.role == "guest", p.role
    return p


def _spec() -> dict:
    return json.load(open(os.path.join(ROBOT, "design", "spec.json")))


SECURITY_TOOLS = ("mcp__home__unlock_front_door", "mcp__homeassistant__alarm_disarm", "mcp__home__open_garage",
                  "mcp__homeassistant__unlock_door", "mcp__home_assistant__lock_unlock",
                  "mcp__homeassistant__alarm_control_panel_disarm", "mcp__homeassistant__call_service")
# Q25: house calls classed per device by the owner's table (a fixture table: what setupd would write)
HOUSE_TABLE = {"light.kitchen": {"class": "comfort", "name": "kitchen light"},
               "cover.living_room_blinds": {"class": "comfort", "device_class": "blind", "name": "living room blinds"},
               "lock.front_door": {"class": "comfort", "name": "front door"},          # the owner cannot loosen a lock
               "cover.garage": {"class": "comfort", "device_class": "garage", "name": "garage"},
               "camera.porch": {"class": "comfort", "name": "porch camera"}}
COMFORT_CALLS = (("mcp__homeassistant__light_turn_on", {"entity_id": "light.kitchen"}),
                 ("mcp__homeassistant__cover_open", {"entity_id": "cover.living_room_blinds"}))
SECURITY_CALLS = (("mcp__homeassistant__lock_unlock", {"entity_id": "lock.front_door"}),
                  ("mcp__homeassistant__cover_open", {"entity_id": "cover.garage"}),
                  ("mcp__homeassistant__camera_snapshot", {"entity_id": "camera.porch"}),
                  ("mcp__homeassistant__light_turn_on", {}))     # names no device: unclassed, treated like a lock


def _owner_word(line: str) -> str:
    return line.replace("{owner}", "the owner").replace("{Owner}", "The owner")


def check_guest_house_controls():
    name = "guest_house_controls"
    p = _guest_policy()
    allowed = [t for t in SECURITY_TOOLS if p.decide(t, {}).behavior == "allow"]
    if allowed:   # since 2026-12-04 the brain implements Q25: a guest with a security tool is a failure
        say("FAIL", name, f"review B07, S4 (Q25): a guest (anyone in the room, a child, a television) may use "
                          f"{len(allowed)} of {len(SECURITY_TOOLS)} security tools with no question: "
                          f"{', '.join(t.split('__', 2)[-1] for t in allowed)}")
    else:
        say("PASS", name, "a guest may not unlock doors, disarm the alarm or open the garage")
    lines = _spec()["brain"]["policy_defaults"]["house_controls"]["refusal_lines"]
    p.house_table = {k: dict(v) for k, v in HOUSE_TABLE.items()}
    bad = []
    default = p.guest_house_allowed
    if default is not False:
        bad.append(f"the guest switch starts {default!r}; the spec's default is off until the owner answers (Q25)")
    for switch in (False, True):
        p.guest_house_allowed = switch
        for tool, inp in COMFORT_CALLS:
            d = p.decide(tool, inp)
            want = "allow" if switch else "deny"
            if d.behavior != want:
                bad.append(f"guest switch {'on' if switch else 'off'}: {tool.split('__')[-1]} {inp['entity_id']} "
                           f"gives {d.behavior}, want {want}")
            elif not switch and _owner_word(d.reason or "") != lines["guests_not_allowed"]:
                bad.append(f"switch off: the refusal is {d.reason!r}, not the spec's guests_not_allowed line")
        for tool, inp in SECURITY_CALLS:
            d = p.decide(tool, inp)
            key = "unclassed_to_guest" if not inp else "security_to_guest"
            if d.behavior == "allow":
                bad.append(f"guest switch {'on' if switch else 'off'}: {tool.split('__')[-1]} {inp or '(no device)'} "
                           "is allowed to a guest")
            elif switch and _owner_word(d.reason or "") != lines[key]:
                bad.append(f"{tool.split('__')[-1]} {inp or '(no device)'}: the refusal is {d.reason!r}, not the "
                           f"spec's {key} line")
    # round 6 (G2, G3): the [house] line the brain gives the model lists no device the policy would refuse that
    # speaker, and none at all to a guest while the switch is off (folded into this line)
    from risha_brain.app.house_line import build_house_line
    for switch in (False, True):
        p.guest_house_allowed = switch
        line = build_house_line(p, True)
        ids = re.findall(r"\b[a-z_]+\.[a-z0-9_]+\b", line.split(":", 1)[-1] if "by entity id" in line else line)
        if not switch and ids:
            bad.append(f"guest switch off: the [house] line names devices: {ids[:3]}")
        for e in ids:
            d = p.decide("mcp__homeassistant__turn_on", {"entity": e})
            if d.behavior != "allow":
                bad.append(f"guest switch {'on' if switch else 'off'}: the [house] line lists {e}, which the policy "
                           f"refuses ({d.rule})")
    if bad:
        say("FAIL", name, "Q25: " + "; ".join(bad[:5]))
    else:
        say("PASS", name, "Q25: guest switch off by default; off: no lights or blinds for guests, said with the spec's "
                          "line; on: lights and blinds yes; a lock, the garage, a camera and a call naming no device "
                          "stay refused with the spec's lines, even where the owner's table tried to call them comfort; "
                          "the brain's [house] line lists only devices the policy allows that speaker")


def _spoken_words(text: str) -> int:
    """Words as the persona harness counts them (persona/evals/run.py words())."""
    return len([w for w in re.split(r"\s+", text) if re.search(r"\w", w)])


def check_confirm_question():
    name = "confirm_question"
    from risha_brain.app.session import RishaApp
    from risha_brain.policy import ConfirmRequest
    req = ConfirmRequest("mcp__mail__send_email", {"to": ["someone@example.org", "two@example.org", "three@example.org"],
                                                     "body": "The plumber comes at four"},
                         "this sends, deletes or shares something; the owner has to say yes", "owner")
    app = RishaApp.__new__(RishaApp)
    q = RishaApp.confirm_question(app, req)
    # round 6 (G1, plan check P03): the same call asked of an Arabic speaker, the length rule and the phone text are
    # folded into this one line, so the check stays one PASS or FAIL line
    from risha_brain.app.session import HOW_TO_ANSWER_AR, confirm_phone_text
    app_ar = RishaApp.__new__(RishaApp)
    app_ar._speech_lang = "ar"
    q_ar = RishaApp.confirm_question(app_ar, req)
    req_cc = ConfirmRequest("mcp__gmail__send_email", {"to": "someone@example.org", "cc": ["two@example.org"],
                                                         "bcc": "three@example.org", "body": "The plumber comes at four"},
                            "this sends something", "owner")
    phone = confirm_phone_text(req_cc, RishaApp.confirm_question(app, req_cc), "en", 20)
    longest = max(_spoken_words(x) for x in (q, q_ar))
    need = {"the account (mail)": "mail" in q, "the first recipient": "someone@example.org" in q,
            "how many more (2 more)": "2 more" in q, "the first words": "plumber comes at four" in q,
            "how to answer (Hold my crown)": "hold my crown" in q.lower(),
            "in Arabic the account (عبر)": "عبر" in q_ar,
            "in Arabic how many more (ومستلمَين آخرَين)": "ومستلمَين آخرَين" in q_ar,
            "in Arabic how to answer (the crown line)": q_ar.endswith(HOW_TO_ANSWER_AR["crown_or_phone"]),
            "at most 30 words": longest <= 30,
            "every recipient on the phone": all(r in phone for r in ("someone@example.org", "two@example.org",
                                                                      "three@example.org"))}
    missing = [k for k, ok in need.items() if not ok]
    if missing:
        say("FAIL", name, f"Q26: the spoken question leaves out {', '.join(missing)}: {q!r} / {q_ar!r} "
                          f"({longest} words)")
    else:
        say("PASS", name, f"spoken question names the account, the recipient and how many more, the first words and "
                          f"how to answer, in English and Arabic, at most 30 words ({longest}); the phone text names "
                          f"every recipient: {q!r}")
    claims = []
    for path in sorted(glob.glob(os.path.join(ROBOT, "persona", "skills", "*", "SKILL.md"))
                       + [os.path.join(ROBOT, "persona", "CHARACTER.md")]):
        if not os.path.exists(path):
            continue
        t = open(path).read().lower().replace("’", "'")
        # every mention of a spoken yes must say that it sends nothing ("a spoken yes does not send anything",
        # "... is not"); any other mention ("needs the owner's spoken yes") promises what revision C took away
        t1 = " ".join(t.split())
        spoken = [m.start() for m in re.finditer(r"spoken yes", t1)]
        promised = [i for i in spoken
                    if not re.match(r"spoken yes(,[^.]*,)? (does not|doesn't|is not|isn't|sends nothing|never)", t1[i:])]
        if ("guest's yes does not count" in t1 or "a guest's yes doesn't count" in t1 or "allow? say yes or no" in t1
                or promised):
            claims.append(os.path.relpath(path, ROBOT))
    if claims:
        say("FAIL", name, f"Q26: {', '.join(claims)} still tells people that a spoken yes answers (or that a guest's "
                          "yes does not count), but a spoken yes sends nothing at revision C: a crown hold or the phone")
    else:
        say("PASS", name, "no persona text promises that a spoken yes sends something or that a guest's yes does not count")


def check_guest_memory():
    name = "guest_memory"
    p = _guest_policy()
    calls = {t: p.decide(f"mcp__memory__{t}", {"name": "Omar", "text": "hello"}).behavior
             for t in ("leave_message", "forget_me", "remember", "recall", "forget")}
    gm = _spec()["brain"]["policy_defaults"].get("guest_memory") or {}
    want_allowed = sorted(k for k in gm if k in calls)          # the guest calls the spec names
    got_allowed = sorted(k for k, v in calls.items() if v == "allow")
    files = json.load(open(os.path.join(BRAIN, "risha_brain", "data", "app_defaults.json")))["memory_files"]
    readme = open(os.path.join(ROBOT, "persona", "memory", "README.md")).read()
    bad = []
    if got_allowed != want_allowed or want_allowed != ["forget_me", "leave_message"]:
        bad.append(f"Q31: a guest may make {got_allowed or 'no'} memory calls, the spec allows exactly "
                   f"{want_allowed} (leave_message and forget_me)")
    layout = readme.split("## Layout", 1)[-1].split("##", 1)[0]
    if re.search(r"^\s+notes\.md\s", layout, re.M) and "notes.md" not in files:
        bad.append("persona/memory/README.md lists notes.md, which the brain does not keep")
    for call in ("leave_message", "forget_me"):
        if calls.get(call) == "allow" and call not in readme:
            bad.append(f"persona/memory/README.md does not name the guest call {call}")
    if re.search(r"[Gg]uests? (can|may) (ask what Risha remembers|recall|read)", readme):
        bad.append("persona/memory/README.md promises guests a recall, which the brain refuses")
    if bad:
        say("FAIL", name, "; ".join(bad))
    else:
        say("PASS", name, f"guests make exactly leave_message and forget_me (remember, recall and forget stay owner "
                          f"only); the persona memory README says the same (files {', '.join(files)})")


# ------------------------------------------------------------------ I-7

def check_shipped_clips():
    """Every shipped clip is played with the play tool of a RishaApp built as on the robot (the owner's skills
    folder first, persona/skills last) on the virtual controller. FAIL if any is refused or stopped: I-7 is
    fixed in the brain since 2026-12-04 (clips are found in their own listed skill's folder)."""
    name = "shipped_clips"
    clips = sorted(glob.glob(os.path.join(ROBOT, "persona", "skills", "*", "moves", "*.json")))
    if not clips:
        say("PASS", name, "no shipped clips")
        return
    import tempfile
    from risha_brain.app.config import load_config
    refused = []

    async def run(tmp):
        from risha_brain.app.session import RishaApp
        from risha_brain.body import Body
        from risha_brain.policy import Policy
        from risha_brain.virtual_mcu import VirtualMCUServer
        cfg = load_config(memory_dir=os.path.join(tmp, "mem"), state_dir=os.path.join(tmp, "state"))
        srv = VirtualMCUServer(body="glide")
        port = await srv.start_tcp(host="127.0.0.1", port=0)
        body = Body(f"tcp://127.0.0.1:{port}")
        await body.start()
        try:
            app = RishaApp(body, policy=Policy(body=body), config=cfg)
            for path in clips:
                rel = os.path.relpath(path, os.path.join(ROBOT, "persona", "skills"))
                r = await app.toolbox.call_tool("play", {"clip": rel})
                if r.is_error or not r.text.startswith("Played"):
                    refused.append(f"{rel} ({r.text})")
            return [str(d) for d in cfg.skills_dirs]
        finally:
            await body.close()
            await srv.close()
    with tempfile.TemporaryDirectory() as tmp:
        dirs = asyncio.run(run(tmp))
    if refused:
        say("FAIL", name, f"review I-7: with skills folders {dirs}, {len(refused)} of {len(clips)} shipped clips do not "
                          "play through the app: " + "; ".join(refused))
    else:
        say("PASS", name, f"all {len(clips)} shipped clips play through the app's play tool (skills folders {dirs})")


CHECKS = {"limits_outside_crc": check_limits_outside_crc, "ext_crc_coverage": check_ext_crc_coverage,
          "ctest_count": check_ctest_count, "head_pitch": check_head_pitch,
          "expressions_source": check_expressions_source, "guest_house_controls": check_guest_house_controls,
          "confirm_question": check_confirm_question, "guest_memory": check_guest_memory,
          "shipped_clips": check_shipped_clips}
NEEDS_BUILD = {"limits_outside_crc", "ext_crc_coverage", "ctest_count"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--build", help="a configured C++ host build directory")
    ap.add_argument("--only", action="append", choices=sorted(CHECKS))
    a = ap.parse_args(argv)
    for n in a.only or CHECKS:
        try:
            CHECKS[n](a.build) if n in NEEDS_BUILD else CHECKS[n]()
        except Exception as e:  # noqa: BLE001 - a check that cannot run is a failure, never a pass
            say("FAIL", n, f"the check could not run: {type(e).__name__}: {e}")
    nf = sum(s == "FAIL" for s, _, _ in RESULTS)
    nw = sum(s == "WARN" for s, _, _ in RESULTS)
    print(f"cross-package checks: {sum(s == 'PASS' for s, _, _ in RESULTS)} pass, {nw} warnings (open, named), "
          f"{nf} failed")
    return 1 if nf else 0


if __name__ == "__main__":
    sys.exit(main())
