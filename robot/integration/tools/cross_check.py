"""Cross-package checks (review of the mind packages, 2026-12-04).

Each check reads the packages as they are now and prints one line:
  PASS  the packages agree;
  FAIL  they disagree in a way that is a defect (exit status 1);
  WARN  a known open issue, named by its open spec proposal (Qnn in review/mind/SPEC_CHANGES_PROPOSED.md)
        or by its review finding when the fix belongs to another package. A WARN does not fail the run;
        it keeps the issue visible by name until the owner closes it. When the issue is fixed the line
        turns into PASS by itself (the checks look at the behaviour, not at a list).

    python3 tools/cross_check.py [--build DIR]      # DIR: a configured C++ host build (for the limits check)
    python3 tools/cross_check.py --only limits_outside_crc --build DIR

Checks:
  limits_outside_crc  (P-09) every figure of limits.json that the C++ build carries outside the limits
                      checksum (reflex, link, hip poses, body pitch, wheel radius, track, spine poses,
                      joint table) equals limits.json, which the brain and the virtual controller read.
                      The checksum the brain compares at HELLO covers only 308 bytes, so a build made
                      from other figures would pass HELLO. Also reports how many figures the checksum
                      covers (open proposal Q22).
  ctest_count         (I-11) the firmware README and VERIFICATION figures equal this build's ctest count.
  head_pitch          (I-1, P-10) head pitch H2 against the collision-free range of the revision B head
                      (integration/collision_free.json): the brain's own copy of the range, the brain's
                      expressions (FAIL if outside), shipped skill clips (FAIL), the persona's expressions
                      (WARN Q19), the spine's poses and the envelope in limits.json (WARN Q16, Q23).
  guest_house_controls (B07, S4) what a guest may do with house tools (FAIL if a guest may use any lock,
                      alarm, garage or generic service tool: Q25 is implemented in the brain since
                      2026-12-04).
  confirm_question    (S5) the spoken confirmation names the recipient and the first words (FAIL if not);
                      skill texts that promise "a guest's yes does not count" (WARN Q26).
  guest_memory        (S20) the persona's memory README promises only what the brain does (FAIL if it
                      promises notes.md or a guest "forget me" while the brain refuses them).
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
    return out


def check_limits_outside_crc(build: str | None):
    name = "limits_outside_crc"
    L = limits()
    try:
        import ref_codec
        crc_note = _crc_coverage(L, ref_codec)
    except Exception as e:  # noqa: BLE001
        crc_note = f"(coverage not computed: {e})"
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
        say("PASS", name, f"{len(want)} figure groups outside the checksum match limits.json in {hdr}")
    say("WARN", name, f"open proposal Q22 (review P-09): the limits checksum covers {crc_note}; on the robot "
                      "the brain cannot see a spine built from other figures for the rest")


def _crc_coverage(L, ref_codec) -> str:
    import copy
    base = ref_codec.limits_crc32(L, "glide") if _takes_body(ref_codec) else ref_codec.limits_crc32(L)
    cov = {}
    for blk in ("motion", "safety", "reflex", "link", "poses", "bodies"):
        n = hit = 0
        for path in _num_paths(L[blk]):
            n += 1
            M = copy.deepcopy(L)
            _bump(M[blk], path)
            try:
                c = ref_codec.limits_crc32(M, "glide") if _takes_body(ref_codec) else ref_codec.limits_crc32(M)
            except Exception:  # noqa: BLE001
                c = None
            hit += c != base
        cov[blk] = f"{hit}/{n}"
    return ", ".join(f"{k} {v}" for k, v in cov.items())


def _takes_body(ref_codec) -> bool:
    import inspect
    try:
        return len(inspect.signature(ref_codec.limits_crc32).parameters) >= 2
    except (TypeError, ValueError):
        return False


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
    if not spec_rev.startswith(cf["applies_while_spec_revision_starts_with"]):
        say("WARN", name, f"spec revision {spec_rev}: integration/collision_free.json is for revision "
                          f"{cf['applies_while_spec_revision_starts_with']}; update or remove it")
    # the brain's own copy of the range
    td = json.load(open(os.path.join(BRAIN, "risha_brain", "data", "tool_defaults.json"))).get("head_pitch_rev_b") or {}
    if (td.get("H2_min_deg"), td.get("H2_max_deg")) != (lo, hi):
        say("FAIL", name, f"brain tool_defaults head_pitch_rev_b is {td.get('H2_min_deg')}..{td.get('H2_max_deg')} deg, "
                          f"the body review's range is {lo}..{hi} deg")
    else:
        say("PASS", name, f"the brain clamps head pitch to {lo}..{hi} deg, the collision-free range")
    # brain expressions (absolute targets)
    bx = json.load(open(os.path.join(BRAIN, "risha_brain", "data", "expressions.json")))["expressions"]
    out = [f"{n} frame {i}: H2 {f['abs']['H2']}" for n, e in bx.items() for i, f in enumerate(e.get("frames", []))
           if "H2" in (f.get("abs") or {}) and not lo <= f["abs"]["H2"] <= hi]
    say("FAIL" if out else "PASS", name, ("brain expressions outside the range: " + "; ".join(out[:6])) if out
        else f"brain expressions: every absolute H2 target inside {lo}..{hi} deg")
    # shipped skill clips (normalised: -1 soft minimum, +1 soft maximum)
    L = limits()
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
    # persona expressions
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
        say("WARN", name, f"open proposal Q19 (review I-1): persona/expressions.json has {len(pout)} frames with H2 outside "
                          f"{lo}..{hi} deg ({', '.join(pout[:3])}{', ...' if len(pout) > 3 else ''}); the brain plays its own "
                          "copy, clamped, so on a robot the head stops at -20 deg")
    else:
        say("PASS", name, "persona expressions: H2 inside the range")
    # spine poses and the envelope (limits.json)
    S = L["safety"]
    poses = {k: S[k][3] / 100.0 for k in ("pose_tuck_cdeg", "pose_preen_left_cdeg", "pose_preen_right_cdeg",
                                          "pose_knock_cdeg", "pose_rest_cdeg")}
    pose_out = [f"{k[5:-5]} {v:g}" for k, v in poses.items() if not lo <= v <= hi]
    env = (S["env_h2_min_cdeg"] / 100.0, S["env_h2_max_base_cdeg"] / 100.0)
    if pose_out or env[0] < lo or env[1] > hi:
        say("WARN", name, f"open proposals Q16 and Q23 (review P-10, I-1): limits.json lets the spine and JOINT_MOVE use "
                          f"H2 {env[0]:g}..{env[1]:g} deg, and the spine's own poses use H2 {', '.join(pose_out)} deg, "
                          f"outside the collision-free {lo}..{hi} deg of the revision B head")
    else:
        say("PASS", name, "limits.json envelope and spine poses: H2 inside the range")


# ------------------------------------------------------------------ B07, S4, S5, S20

def _guest_policy():
    from risha_brain.policy import Policy
    p = Policy()
    assert p.role == "guest", p.role
    return p


SECURITY_TOOLS = ("mcp__home__unlock_front_door", "mcp__homeassistant__alarm_disarm", "mcp__home__open_garage",
                  "mcp__homeassistant__unlock_door", "mcp__home_assistant__lock_unlock",
                  "mcp__homeassistant__alarm_control_panel_disarm", "mcp__homeassistant__call_service")
COMFORT_TOOLS = ("mcp__homeassistant__light_turn_on",)


def check_guest_house_controls():
    name = "guest_house_controls"
    p = _guest_policy()
    allowed = [t for t in SECURITY_TOOLS if p.decide(t, {}).behavior == "allow"]
    comfort = [t for t in COMFORT_TOOLS if p.decide(t, {}).behavior == "allow"]
    if allowed:   # since 2026-12-04 the brain implements Q25: a guest with a security tool is a failure
        say("FAIL", name, f"review B07, S4 (proposal Q25, implemented in the brain): a guest (anyone in the room, "
                          f"a child, a television) may use {len(allowed)} of {len(SECURITY_TOOLS)} security tools "
                          f"with no question: {', '.join(t.split('__', 2)[-1] for t in allowed)}")
    else:
        say("PASS", name, "a guest may not unlock doors, disarm the alarm or open the garage")
    say("PASS" if comfort else "WARN", name, "guests keep comfort controls (lights)" if comfort
        else "guests lost even the lights: check the house-controls split")


def check_confirm_question():
    name = "confirm_question"
    from risha_brain.app.session import RishaApp
    from risha_brain.policy import ConfirmRequest
    req = ConfirmRequest("mcp__mail__send_email", {"to": "someone@example.org", "body": "The plumber comes at four"},
                         "this sends, deletes or shares something; the owner has to say yes", "owner")
    q = RishaApp.confirm_question(RishaApp.__new__(RishaApp), req)
    ok = "someone@example.org" in q and "plumber comes at four" in q
    say("PASS" if ok else "FAIL", name, f"spoken question: {q!r}")
    claims = []
    for path in sorted(glob.glob(os.path.join(ROBOT, "persona", "skills", "*", "SKILL.md"))):
        t = open(path).read().lower().replace("’", "'")
        if "guest's yes does not count" in t or "a guest's yes doesn't count" in t:
            claims.append(os.path.relpath(path, ROBOT))
    if claims:
        say("WARN", name, f"open proposal Q26 (review S5): {', '.join(claims)} promises that a guest's yes does not count, "
                          "but any voice in the room can answer the question (no voice identification)")
    else:
        say("PASS", name, "no skill promises that a guest's yes does not count")


def check_guest_memory():
    name = "guest_memory"
    p = _guest_policy()
    mem_denied = p.decide("mcp__memory__forget", {"name": "me"}).behavior == "deny"
    files = json.load(open(os.path.join(BRAIN, "risha_brain", "data", "app_defaults.json")))["memory_files"]
    readme = open(os.path.join(ROBOT, "persona", "memory", "README.md")).read()
    bad = []
    layout = readme.split("## Layout", 1)[-1].split("##", 1)[0]
    if re.search(r"^\s+notes\.md\s", layout, re.M) and "notes.md" not in files:
        bad.append("persona/memory/README.md lists notes.md, which the brain does not keep")
    if mem_denied and re.search(r"Guests can ask what Risha remembers about \*them\*.*can say \"forget me\"", readme, re.S):
        bad.append("persona/memory/README.md promises guests 'forget me'; the brain refuses guests every memory call")
    if bad:
        say("FAIL", name, "; ".join(bad))
    else:
        say("PASS", name, f"persona memory README matches the brain (files {', '.join(files)}; guest memory calls "
                          f"{'refused' if mem_denied else 'allowed'})")
    if mem_denied:
        say("WARN", name, "open proposal Q31 (review S20): guests have no memory calls at all, so house-messenger "
                          "notes from household members who are not the unlocked owner are not kept")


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


CHECKS = {"limits_outside_crc": check_limits_outside_crc, "ctest_count": check_ctest_count,
          "head_pitch": check_head_pitch, "guest_house_controls": check_guest_house_controls,
          "confirm_question": check_confirm_question, "guest_memory": check_guest_memory,
          "shipped_clips": check_shipped_clips}
NEEDS_BUILD = {"limits_outside_crc", "ctest_count"}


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
