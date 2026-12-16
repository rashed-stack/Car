"""Remove each revision C safety rule once from a scratch copy of the protocol folder, regenerate, run the tests.

usage: mutate.py <robot dir with design/ and protocol/> <scratch dir> <out log>"""
import os
import re
import shutil
import subprocess
import sys

SRC, WORK, OUT = sys.argv[1:4]

M = [
    ("M01", "Wheels only in STAND (C9)", "ref_codec.py",
     'if not (r["travel_posture_mask"] >> posture) & 1 or posture > 2:', "if False:"),
    ("M02", "Reverse WHEEL_MOVE only as a straight retrace within the allowance (C9a)", "ref_codec.py",
     "if rev and (turn != 0 or -v > allowance):", "if False:"),
    ("M03", "Reverse WHEEL_VELOCITY only straight with an allowance (C9a)", "ref_codec.py",
     "if rev and (yaw_c != 0 or allowance <= 0):", "if False:"),
    ("M04", "Arc rule: 30 deg/s, level speed cap, no boost", "ref_codec.py",
     "arc = v > 0 and yaw_c != 0", "arc = False"),
    ("M05", "Slope-mode speed cap and no boost", "ref_codec.py",
     "    elif slope:\n        speed_cap, boost", "    elif False:\n        speed_cap, boost"),
    ("M06", "Slope-mode spin cap", "ref_codec.py",
     'yaw_cap = r["slope_mode_spin_dps"] if slope else m["yaw_rate_dps"]\n    elif rev',
     'yaw_cap = m["yaw_rate_dps"]\n    elif rev'),
    ("M07", "TALL refused in slope mode", "ref_codec.py",
     "if slope_mode and pose <= 2 and", "if False and"),
    ("M08", "Slope mode starts on the first reading", "ref_codec.py",
     "if s2 >= self.on2 and self._over >= self.on_ms:", "if s2 >= self.on2 and self._over >= self.on_ms + 1000:"),
    ("M09", "Slope mode ends only after the release hold", "ref_codec.py",
     "if self._under >= self.off_ms:", "if self._under >= 0:"),
    ("M10", "Retrace allowance capped and cleared by a turn", "ref_codec.py",
     "if abs(heading_change_cdeg) > self.tol:\n            self.allowance = 0\n        else:\n            self.allowance = min(self.max, self.allowance + mm)",
     "if False:\n            pass\n        else:\n            self.allowance = self.allowance + mm"),
    ("M11", "Retrace allowance cleared by wheel slip", "ref_codec.py",
     "            self.allowance = 0\n        return self.allowance\n\n    def clear",
     "            pass\n        return self.allowance\n\n    def clear"),
    ("M12", "Side cliff row sets CLIFF_BOW and CLIFF_STERN", "ref_codec.py",
     'if tripped & 0b110000:\n        inh |= _inhibit("CLIFF_BOW", "CLIFF_STERN")', "if False:\n        pass"),
    ("M13", "Stale cliff reading counts as no reading", "ref_codec.py",
     'stale = stale_ms[i] >= r["cliff_stale_ms"]', "stale = False"),
    ("M14", "Stale cliff sensor raises CLIFF_SENSOR", "ref_codec.py",
     "            fault = True", "            fault = False"),
    ("M15", "Edge reflex trigger distance (cliff beyond trigger)", "ref_codec.py",
     "elif mm * 10 > cliff_trigger_dmm(limits, CLIFF_ROWS[i], posture):",
     "elif mm * 10 > cliff_trigger_dmm(limits, CLIFF_ROWS[i], posture) + 100:"),
    ("M16", "No back-off without a retrace allowance (bench gate)", "ref_codec.py",
     'return by_pose if r["backoff_no_allowance_enabled"] else 0', "return by_pose"),
    ("M17", "Back-off by pose (sit and tall 0)", "gen_limits.py",
     'r["backoff_sit_mm"], r["backoff_stand_mm"], r["backoff_tall_mm"] = bp["seated"], bp["standing"], bp["tall"]',
     'r["backoff_sit_mm"], r["backoff_stand_mm"], r["backoff_tall_mm"] = bp["standing"], bp["standing"], bp["standing"]'),
    ("M18", "Knock bench gate in the reference (ERR_DEV_ONLY)", "ref_codec.py",
     'if limits["rules"]["knock_enabled"]:\n        return None', "return None"),
    ("M19", "Knock gate value from the spec bench gate", "gen_limits.py",
     'r["knock_enabled"] = 0', 'r["knock_enabled"] = 1'),
    ("M20", "Version floor: 2.0 brains refused (proto_minor_min)", "gen_messages.py",
     "PROTO_MINOR_MIN = 1", "PROTO_MINOR_MIN = 0"),
    ("M21", "Brain recognises a 2.0 spine (27-byte HELLO_ACK)", "ref_codec.py",
     'if len(payload) == HELLO_ACK_V20_SIZE:\n        return "OLD_SPINE"', 'if False:\n        return "OLD_SPINE"'),
    ("M22", "limits_ext_crc32 covers the extended figures", "ref_codec.py",
     'return zlib.crc32(limits_blob(limits, body_type) + struct.pack("<%di" % len(vals), *vals)) & 0xFFFFFFFF',
     "return zlib.crc32(limits_blob(limits, body_type)) & 0xFFFFFFFF"),
    ("M23", "Brain checks limits_ext_crc32 before any lease", "ref_codec.py",
     '    if f["limits_ext_crc32"] != limits_ext_crc32(limits, body_type):\n        return "LIMITS_EXT_MISMATCH"\n', ""),
    ("M24", "gen_limits refuses a spine-owned pose outside the head band (knock at H2 30)", "gen_limits.py",
     '        if not safety["env_h2_min_cdeg"] <= h2 <= safety["env_h2_max_base_cdeg"]:\n            raise',
     '        if False:\n            raise'),
    ("M25", "gen_limits: edge-to-brake time includes one late tick (G4)", "gen_limits.py",
     '    _same(e2b, c["worst_case_edge_to_brake_ms"],', '    _same(c["worst_case_edge_to_brake_ms"], c["worst_case_edge_to_brake_ms"],'),
    ("M26", "gen_limits: every must_also_cover group is mapped", "gen_limits.py",
     "        if not line.startswith(label + \":\"):\n            raise", "        if False:\n            raise"),
    ("M27", "Brain-lost sit budget uses the slope-mode brake", "gen_limits.py",
     'brake_ms = motion["wheel_speed_fwd_confirmed_mm_s"] * 1000.0 / low_brake',
     'brake_ms = motion["wheel_speed_fwd_confirmed_mm_s"] * 1000.0 / motion["wheel_brake_mm_s2"]'),
    ("M28", "SIM_STATUS alone in the host-only id range", "gen_messages.py",
     'HOST_ID_FIRST = 0xF0', 'HOST_ID_FIRST = 0xE0'),
    ("M29", "Slope-mode brake cap in limits", "gen_limits.py",
     'r["slope_mode_brake_mm_s2"] = _int(sm["brake_m_s2"] * 1000, "slope mode brake")',
     'r["slope_mode_brake_mm_s2"] = motion["wheel_brake_mm_s2"]'),
    ("M30", "Six cliff readings on the wire", "gen_messages.py", None, None),
]


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)


lines = []
for mid, rule, fname, old, new in M:
    if old is None:
        continue
    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    for d in ("design", "protocol"):
        shutil.copytree(os.path.join(SRC, d), os.path.join(WORK, d))
    p = os.path.join(WORK, "protocol", fname)
    text = open(p).read()
    if text.count(old) != 1:
        lines.append("%s | %s | %s | MUTATION NOT APPLIED (found %d)" % (mid, rule, fname, text.count(old)))
        continue
    open(p, "w").write(text.replace(old, new))
    gens = []
    for g in ("gen_limits.py", "gen_messages.py", "gen_vectors.py"):
        r = run([sys.executable, g], os.path.join(WORK, "protocol"))
        if r.returncode != 0:
            last = [x for x in r.stdout.strip().splitlines() if x.strip()][-1:]
            gens.append("%s stops: %s" % (g, last[0][:160] if last else ""))
            break
    r = run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], os.path.join(WORK, "protocol"))
    failed = sorted(set(re.findall(r"^FAILED (.+?)(?: - .*)?$", r.stdout, re.M)))
    summary = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    lines.append("%s | %s | %s | %s | %s | %s" % (mid, rule, fname, "; ".join(gens) or "generators run", summary,
                                                   ", ".join(f.replace("tests/", "") for f in failed)))
    print(lines[-1][:300], flush=True)
shutil.rmtree(WORK, ignore_errors=True)
open(OUT, "w").write("\n".join(lines) + "\n")
