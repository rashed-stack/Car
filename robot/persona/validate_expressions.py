#!/usr/bin/env python3
"""Check persona/expressions.json against the spec and the controller's limit table.

Reads at run time:
  design/spec.json            'expression' (the 18 states that must be present) and 'body_tools'
  protocol/limits.json        joint soft ranges, speed caps, rest pose
  protocol/messages.json      light pattern names

Checks, for every state and gesture:
  - every spec state is present exactly once, and no unknown spec_state is listed
  - joints are N1, N2, H1, H2, H3 or T1 (no hips, no wheels)
  - every target lies inside the soft range (min_cdeg..max_cdeg)
  - frame times strictly increase and are within duration_ms
  - the five-joint pose (N1, N2, H1, H2, H3) after every frame, and at the loop wrap, lies inside the
    neck and head envelope of PROTOCOL.md 8.12 (protocol/ref_codec.envelope_violation, the same integer
    test the spine runs). Joints a frame does not name keep their previous value (rest pose at the start).
    The envelope is convex (ranges, a sum bound, and H2 + a|H1| + b|H3| <= c), so a straight segment
    whose two ends are inside stays inside; checking every segment end covers the whole motion (review I-9)
    States whose pose_ref names a spine-owned posture (tuck, preen, knock; outside the envelope by design and
    run by the spine along its own path) are exempt, but their last frame must equal that pose
  - the speed of every segment (from the rest pose, between frames, and the loop wrap) is at
    most the joint's speed cap; states marked while_person_speaking keep N1, N2 and T1 still and
    move head joints at most 20 % of their cap
  - states the express tool plays (express_tool_map) last at most 6 s unless they loop
  - light pattern names exist, colours are allowed, violet only in the remote-session state
  - 'sequence' steps name real body tools
  - every name of the express tool in spec.json maps to a state or a gesture
  - motion in 'sequence' steps and posture requests follows the wheel rules of design/spec.json
    safety_limits.wheels (revision C, motion_rule_errors): wheels move only in a travel pose (a `go` step
    needs `posture stand` before it, never after `posture tall`); a negative go distance only as the
    spine's retrace (no authored expression backs away); turn rates within limits.json motion.yaw_rate_dps;
    a request for TALL names slope mode as a condition where the spine refuses TALL in slope mode
  - a state whose sequence knocks lasts at least the knock itself, computed from limits.json the way the
    brain's Body.knock_time_s does, plus KNOCK_PULSE_AFTER_MS, and its note quotes the knock figures of
    limits.json (approach, torque cap, pose H2) (knock_errors)
Exit status 0 when there are no errors. Warnings (speed above 95 % of a cap) do not fail.

Warning by name, not an error (review rule: the character waits for revision C): while design/spec.json is at
revision B, every H2 target outside the collision-free head pitch range of the revision B head (body review;
-20..+22.5 deg, read from robot/brain's tool_defaults.json head_pitch_rev_b) is listed as
"open spec proposal Q19". The brain clamps those frames, so such an expression plays flatter than designed.

Usage: python3 validate_expressions.py [path/to/expressions.json] [--quiet]
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROBOT = HERE.parent
SPEC = Path(os.environ.get("RISHA_SPEC", ROBOT / "design" / "spec.json"))
PROTO = Path(os.environ.get("RISHA_PROTOCOL_DIR", ROBOT / "protocol"))
NECK_JOINTS = ["N1", "N2", "H1", "H2", "H3", "T1"]
FROZEN_WHILE_SPEAKING = {"N1", "N2", "T1"}
HEAD = {"H1", "H2", "H3"}
ENVELOPE_JOINTS = ["N1", "N2", "H1", "H2", "H3"]
LISTEN_HEAD_FRACTION = 0.20        # spec expression_rules: head speed capped at 20 % while listening
EXPRESS_MAX_MS = 6000              # spec body_tools express: at most 6 s
CLIP_MAX_MS = 20000                # spec body_tools play: at most 20 s
# The knock state's light pulse runs this long past the end of the knock motion. Revision B's state lasted
# 4000 ms against a two-tap knock of 2.58 s (2.6 s rounded up): 1.4 s. Revision C keeps the same 1.4 s; the
# knock itself is longer (11 deg final approach at 10 deg/s), so the state lasts 5400 ms.
KNOCK_PULSE_AFTER_MS = 1400


def _codec():
    sys.path.insert(0, str(PROTO))
    import ref_codec                              # protocol/ref_codec.py: the reference envelope test
    return ref_codec


def head_pitch_rev_b():
    """(min, max) deg of the collision-free H2 range while the spec is at revision B, else None."""
    cfg_file = ROBOT / "brain" / "risha_brain" / "data" / "tool_defaults.json"
    try:
        cfg = json.loads(cfg_file.read_text()).get("head_pitch_rev_b")
        rev = str(json.loads(SPEC.read_text()).get("revision", ""))
    except (OSError, ValueError):
        return None
    if not cfg or not rev.startswith(cfg.get("applies_while_spec_revision_starts_with", "B")):
        return None
    return float(cfg["H2_min_deg"]), float(cfg["H2_max_deg"])


def envelope_errors(label, where, pose, safety, codec, errors):
    point = [int(round(pose[j] * 100)) for j in ENVELOPE_JOINTS]
    bits = codec.envelope_violation(safety, point)
    if bits:
        names = [n for n, b in codec.BITFIELDS["envelope_violation"].items() if bits >> b & 1]
        errors.append(f"{label}: {where} pose " + ", ".join(f"{j}={pose[j]:g}" for j in ENVELOPE_JOINTS)
                      + f" deg is outside the neck and head envelope (8.12): {'+'.join(names)} (bits {bits})")


def load_limits():
    lim = json.loads((PROTO / "limits.json").read_text())
    joints = {j["id"]: j for j in lim["joints"]}
    rest = dict(zip(lim["joint_order"], [c / 100.0 for c in lim["poses"]["neck_rest_cdeg"]]))
    msgs = json.loads((PROTO / "messages.json").read_text())
    patterns = {k.lower() for k in msgs["enums"]["light_pattern"]}
    return joints, rest, patterns


def spine_pose(state, safety):
    """For a state whose pose_ref names a spine-owned posture (tuck, preen_left, preen_right, knock: outside the
    envelope by design, PROTOCOL.md 8.12), the pose in deg as {joint: value}; else None."""
    m = re.search(r"pose(?:s\.|_)(tuck|preen_left|preen_right|knock)_cdeg", str(state.get("pose_ref") or ""))
    if not m:
        return None
    return dict(zip(ENVELOPE_JOINTS, [c / 100.0 for c in safety[f"pose_{m.group(1)}_cdeg"]]))


def check_frames(label, frames, duration, joints, rest, *, loop=False, quiet_listen=False, errors, warnings, stats,
                 safety=None, codec=None, h2_safe=None, spine_owned=None):
    """spine_owned: the named spine posture the frames describe. The spine runs it along its own checked path,
    so the envelope test does not apply; instead the last frame must reach exactly that pose (within 0.5 deg)."""
    pose = {j: rest[j] for j in NECK_JOINTS}
    prev_t = 0
    segs = []
    for i, f in enumerate(frames):
        t = f.get("t_ms")
        if not isinstance(t, (int, float)) or t <= prev_t:
            errors.append(f"{label}: frame {i} t_ms {t} does not increase (previous {prev_t})")
            continue
        for j, v in (f.get("joints") or {}).items():
            if j not in NECK_JOINTS:
                errors.append(f"{label}: frame {i} names joint {j}; only {', '.join(NECK_JOINTS)} may be keyframed")
                continue
            lo, hi = joints[j]["min_cdeg"] / 100.0, joints[j]["max_cdeg"] / 100.0
            if not (lo <= v <= hi):
                errors.append(f"{label}: frame {i} {j}={v} deg outside the soft range {lo}..{hi}")
            segs.append((i, j, pose[j], v, t - prev_t))
            pose[j] = v
            if j == "H2" and h2_safe and isinstance(v, (int, float)) and not h2_safe[0] <= v <= h2_safe[1]:
                warnings.append(f"{label}: frame {i} H2={v:g} deg is outside the revision B collision-free head pitch "
                                f"range {h2_safe[0]:g}..{h2_safe[1]:g} deg; the brain clamps it until revision C "
                                f"(open spec proposal Q19)")
        if safety is not None and spine_owned is None:
            envelope_errors(label, f"frame {i}", pose, safety, codec, errors)
        prev_t = t
    if spine_owned is not None and frames:
        off = {j: (pose[j], v) for j, v in spine_owned.items() if abs(pose[j] - v) > 0.5}
        if off:
            errors.append(f"{label}: ends at " + ", ".join(f"{j}={a:g}" for j, (a, _) in off.items())
                          + " deg but its pose_ref is the spine-owned pose " + ", ".join(
                              f"{j}={b:g}" for j, (_, b) in off.items()) + " deg that the spine actually runs")
    if frames and duration is not None and frames[-1].get("t_ms", 0) > duration:
        errors.append(f"{label}: last frame at {frames[-1]['t_ms']} ms is after duration_ms {duration}")
    if loop and frames:                     # wrap: from the end pose to the first frame's targets
        first = frames[0]
        wrapped = dict(pose)
        for j, v in (first.get("joints") or {}).items():
            if j in pose:
                segs.append(("wrap", j, pose[j], v, first["t_ms"]))
                wrapped[j] = v
        if safety is not None and spine_owned is None:
            envelope_errors(label, "loop wrap", wrapped, safety, codec, errors)
    for i, j, a, b, dt in segs:
        if j not in joints:
            continue
        cap = joints[j]["speed_cap_dps"]
        speed = abs(b - a) / (dt / 1000.0) if dt > 0 else (0.0 if a == b else float("inf"))
        stats["segments"] += 1
        stats["max_fraction"] = max(stats["max_fraction"], speed / cap)
        if quiet_listen and j in FROZEN_WHILE_SPEAKING and a != b:
            errors.append(f"{label}: {j} moves while a person is speaking (frame {i})")
        limit = cap * (LISTEN_HEAD_FRACTION if (quiet_listen and j in HEAD) else 1.0)
        if speed > limit + 1e-9:
            errors.append(f"{label}: frame {i} {j} {a}->{b} deg in {dt} ms = {speed:.0f} deg/s, cap {limit:.0f}")
        elif speed > 0.95 * limit:
            warnings.append(f"{label}: frame {i} {j} at {speed:.0f} deg/s is within 5% of its cap {limit:.0f}")


def knock_time_ms(limits: dict, taps: int) -> float:
    """How long a knock of `taps` takes at most (PROTOCOL.md 8.7, spec safety_limits.knock): rest to the
    approach point (the knock pose with N1 knock_approach_cdeg short of it) at the joint caps and back at the
    end; per tap the final approach and the press at knock_approach_dps and the lift at the N1 cap. The same
    arithmetic as robot/brain Body.knock_time_s; every figure is read from limits.json."""
    S = limits["safety"]
    caps = {j["id"]: j["speed_cap_dps"] for j in limits["joints"]}
    rest, approach = S["pose_rest_cdeg"], list(S["pose_knock_cdeg"])
    approach[0] -= S["knock_approach_cdeg"]
    line = max(abs(approach[i] - rest[i]) / 100.0 / caps[j] for i, j in enumerate(ENVELOPE_JOINTS))
    slow = (S["knock_approach_cdeg"] + S["knock_press_cdeg"]) / 100.0 / S["knock_approach_dps"]
    lift = (S["knock_approach_cdeg"] + S["knock_press_cdeg"]) / 100.0 / caps["N1"]
    return 1000.0 * (2 * line + taps * (slow + lift))


def knock_errors(label: str, state: dict, limits: dict) -> list[str]:
    """The knock state lasts at least its knock plus KNOCK_PULSE_AFTER_MS, and its note quotes limits.json."""
    errs = []
    taps = [int((st.get("args") or {}).get("taps", 1)) for st in state.get("sequence") or [] if st.get("tool") == "knock"]
    if not taps:
        return errs
    need = 100 * -(-knock_time_ms(limits, sum(taps)) // 100) + KNOCK_PULSE_AFTER_MS
    dur = state.get("duration_ms")
    if not isinstance(dur, (int, float)) or dur < need:
        errs.append(f"{label}: lasts {dur} ms, shorter than its {sum(taps)}-tap knock "
                    f"({knock_time_ms(limits, sum(taps)):.0f} ms from limits.json) plus {KNOCK_PULSE_AFTER_MS} ms "
                    f"(needs at least {need:.0f})")
    S = limits["safety"]
    want = {"approach": f"{S['knock_approach_cdeg'] / 100:g} deg short",
            "torque cap": f"{S['knock_n1_torque_permille'] / 10:g} %",
            "pose H2": f"H2 {S['pose_knock_cdeg'][3] / 100:g} deg"}
    note = str(state.get("note") or "")
    for what, text in want.items():
        if text not in note:
            errs.append(f"{label}: note does not quote the {what} of limits.json ({text!r})")
    return errs


def motion_rule_errors(label: str, state: dict, spec: dict, limits: dict) -> list[str]:
    """Revision C wheel rules (spec safety_limits.wheels) for an authored sequence or posture request:
    travel_poses (wheels only standing), reverse_rule (retrace only), the turn caps, slope_mode.poses_allowed.
    Under revision B the rules read from the spec are wider and the same code checks those."""
    wheels = (spec.get("safety_limits") or {}).get("wheels") or {}
    travel = set((wheels.get("travel_poses") or {}).get("poses") or ["stand", "tall"])
    retrace_only = (wheels.get("reverse_rule") or {}).get("mode") == "retrace"
    slope_poses = set((wheels.get("slope_mode") or {}).get("poses_allowed") or ["sit", "stand", "tall"])
    yaw_cap = limits["motion"]["yaw_rate_dps"]
    errs = []
    pose = None                                     # unknown at the start of the state
    for k, st in enumerate(state.get("sequence") or []):
        tool, args = st.get("tool"), st.get("args") or {}
        if tool == "posture":
            pose = args.get("pose")
        elif tool == "go":
            if pose not in travel:
                errs.append(f"{label}: sequence step {k} drives (go) in pose {pose or 'not set'}; wheels move only "
                            f"in {sorted(travel)} (spec wheels.travel_poses): put `posture stand` before it")
            d = args.get("distance_cm", 0)
            if retrace_only and isinstance(d, (int, float)) and d < 0:
                errs.append(f"{label}: sequence step {k} backs away (distance_cm {d}); the wheels reverse only "
                            f"along the path just driven (spec wheels.reverse_rule), never as an authored move")
        elif tool == "go_to":
            pose = "stand"                              # go_to stands by itself first (spec body_tools go_to)
        for key in ("yaw_rate_dps", "turn_rate_dps", "turn_dps"):
            v = args.get(key)
            if isinstance(v, (int, float)) and abs(v) > yaw_cap:
                errs.append(f"{label}: sequence step {k} turns at {v} deg/s, above the cap {yaw_cap} deg/s")
    req = state.get("posture_request") or {}
    if req.get("pose") == "tall" and "tall" not in slope_poses and "slope mode" not in str(req.get("only_if", "")):
        errs.append(f"{label}: asks for TALL without excluding slope mode; the spine refuses TALL in slope mode "
                    f"(spec wheels.slope_mode.poses_allowed {sorted(slope_poses)})")
    if req.get("pose") == "tall" and "tall" not in travel and any(
            st.get("tool") in ("go", "go_to") for st in state.get("sequence") or []):
        errs.append(f"{label}: asks for TALL and drives in the same state; wheels move only in {sorted(travel)}")
    return errs


def check_light(label, light, patterns, colours, violet_ok, errors):
    if not isinstance(light, dict):
        errors.append(f"{label}: light missing")
        return
    p = light.get("pattern")
    if p != "unchanged" and p not in patterns:
        errors.append(f"{label}: unknown light pattern {p!r}")
    c = light.get("colour")
    for col in (c, light.get("alt_colour")):
        if col is not None and col not in colours:
            errors.append(f"{label}: unknown colour {col!r}")
    if "violet" in (c, light.get("alt_colour")) and not violet_ok:
        errors.append(f"{label}: violet is reserved for the remote-session state")
    if p not in ("off", "unchanged") and c is None:
        errors.append(f"{label}: pattern {p} needs a colour")


def validate(path: Path, quiet=False) -> int:
    spec = json.loads(SPEC.read_text())
    spec_states = [e["state"] for e in spec["expression"]]
    tools = {t["name"]: t for t in spec["body_tools"]}
    express_names = re.findall(r"[a-z]+", tools["express"]["args"]["name"])
    joints, rest, patterns = load_limits()
    limits = json.loads((PROTO / "limits.json").read_text())
    env = {"safety": limits["safety"], "codec": _codec(),
           "h2_safe": head_pitch_rev_b()}
    doc = json.loads(path.read_text())
    errors, warnings = [], []
    stats = {"segments": 0, "max_fraction": 0.0, "frames": 0}
    colours = set(doc.get("colours", ["teal", "white", "amber", "violet"]))
    violet_state = doc.get("violet_only_in")

    states = doc.get("states", [])
    ids = [s.get("id") for s in states]
    if len(set(ids)) != len(ids):
        errors.append("duplicate state ids")
    listed = [s.get("spec_state") for s in states]
    for name in spec_states:
        n = listed.count(name)
        if n != 1:
            errors.append(f"spec state {name!r} appears {n} times (expected once)")
    for name in listed:
        if name not in spec_states:
            errors.append(f"spec_state {name!r} is not a state in design/spec.json")

    express_map = doc.get("express_tool_map", {})
    by_id = {s.get("id"): s for s in states}
    gestures = doc.get("gestures", {})
    for n in express_names:
        target = express_map.get(n)
        if target is None:
            errors.append(f"express tool name {n!r} has no entry in express_tool_map")
        elif target.startswith("gesture:"):
            if target[8:] not in gestures:
                errors.append(f"express {n!r} maps to missing gesture {target}")
        elif target not in by_id:
            errors.append(f"express {n!r} maps to missing state {target}")
    played_by_express = {v for v in express_map.values() if not v.startswith("gesture:")}

    rows = []
    for s in states:
        sid = s.get("id")
        label = f"state {sid}"
        for key in ("eyes", "light", "duration_ms", "loop", "frames"):
            if key not in s:
                errors.append(f"{label}: missing {key}")
        eyes = s.get("eyes") or {}
        lids = eyes.get("lids")
        if not isinstance(lids, (int, float)) or not 0 <= lids <= 1:
            errors.append(f"{label}: eyes.lids must be 0..1")
        if eyes.get("ring") and "violet" in str(eyes.get("ring")) and sid != violet_state:
            errors.append(f"{label}: violet eye ring outside the remote-session state")
        frames = s.get("frames") or []
        stats["frames"] += len(frames)
        dur = s.get("duration_ms")
        check_frames(label, frames, dur, joints, rest, loop=bool(s.get("loop")),
                     quiet_listen=bool(s.get("while_person_speaking")), errors=errors, warnings=warnings, stats=stats,
                     spine_owned=spine_pose(s, env["safety"]), **env)
        for vname, v in (s.get("variants") or {}).items():
            check_frames(f"{label} variant {vname}", v.get("frames", []), dur, joints, rest,
                         errors=errors, warnings=warnings, stats=stats, **env)
        if sid in played_by_express and not s.get("loop") and isinstance(dur, (int, float)) and dur > EXPRESS_MAX_MS:
            errors.append(f"{label}: played by express but lasts {dur} ms (> {EXPRESS_MAX_MS})")
        if isinstance(dur, (int, float)) and not s.get("loop") and dur > CLIP_MAX_MS:
            errors.append(f"{label}: lasts {dur} ms (> {CLIP_MAX_MS})")
        check_light(label, s.get("light"), patterns, colours, sid == violet_state, errors)
        for k, step in enumerate(s.get("sequence") or []):
            if step.get("tool") not in tools:
                errors.append(f"{label}: sequence step {k} uses unknown tool {step.get('tool')!r}")
        errors += motion_rule_errors(label, s, spec, limits)
        errors += knock_errors(label, s, limits)
        if not frames and not s.get("sequence") and not s.get("torque_after") and s.get("light", {}).get("pattern") is None:
            errors.append(f"{label}: does nothing (no frames, sequence, torque or light)")
        rows.append((sid, s.get("spec_state"), len(frames), dur, bool(s.get("loop"))))
    for gname, g in gestures.items():
        label = f"gesture {gname}"
        check_frames(label, g.get("frames", []), g.get("duration_ms"), joints, rest,
                     errors=errors, warnings=warnings, stats=stats, **env)
        stats["frames"] += len(g.get("frames", []))
        if g.get("duration_ms", 0) > EXPRESS_MAX_MS:
            errors.append(f"{label}: lasts more than {EXPRESS_MAX_MS} ms")
        check_light(label, g.get("light"), patterns, colours, False, errors)

    if not quiet:
        print(f"spec states: {len(spec_states)}; states in file: {len(states)}; gestures: {len(gestures)}; "
              f"frames: {stats['frames']}; speed segments checked: {stats['segments']}; "
              f"highest speed as a fraction of its cap: {stats['max_fraction']:.2f}")
        for r in rows:
            print(f"  {r[0]:<18} {r[1]:<28} frames={r[2]:<3} duration_ms={r[3]:<6} loop={r[4]}")
    for w in warnings:
        print("WARNING:", w)
    for e in errors:
        print("ERROR:", e)
    print("RESULT:", "PASS" if not errors else f"FAIL ({len(errors)} errors)")
    return 0 if not errors else 1


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(validate(Path(args[0]) if args else HERE / "expressions.json", quiet="--quiet" in sys.argv))
