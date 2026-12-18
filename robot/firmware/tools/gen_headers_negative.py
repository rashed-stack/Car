#!/usr/bin/env python3
"""Negative tests for gen_headers.py (revision C re-check G4, final audit F12).

Copies the protocol package and design/spec.json into a scratch folder, changes ONE figure in the copy of
limits.json, runs gen_headers.py on the copy and passes only if the build step stops (non-zero exit) with the
message naming that figure. Case "unchanged" is the control: the untouched copy must generate (exit 0).
The real protocol package is only read, never written.

usage: gen_headers_negative.py --protocol DIR --work DIR --case {unchanged,h2_3300,edge_to_brake_70,single_gap_15}
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# case: (section, key, new value, text the failure must contain)
CASES = {
    "unchanged": None,
    "h2_3300": ("safety", "env_h2_max_base_cdeg", 3300, "limits.json env_h2_max_base_cdeg = 3300 but design/spec.json says"),
    "edge_to_brake_70": ("safety", "cliff_edge_to_brake_ms", 70, "limits.json cliff_edge_to_brake_ms = 70 but design/spec.json says"),
    "single_gap_15": ("rules", "max_single_gap_ms", 15, "limits.json rules_max_single_gap_ms = 15 but design/spec.json says"),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--protocol", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--case", required=True, choices=sorted(CASES))
    a = ap.parse_args()
    root = os.path.join(os.path.abspath(a.work), "neg_" + a.case)
    if os.path.isdir(root):
        shutil.rmtree(root)
    proto = os.path.join(root, "protocol")
    os.makedirs(proto)
    os.makedirs(os.path.join(root, "design"))
    for name in ("messages.json", "limits.json", "vectors.json"):
        shutil.copy(os.path.join(a.protocol, name), proto)
    shutil.copy(os.path.join(a.protocol, "..", "design", "spec.json"), os.path.join(root, "design", "spec.json"))
    case = CASES[a.case]
    if case:
        section, key, value, _ = case
        path = os.path.join(proto, "limits.json")
        with open(path) as f:
            lim = json.load(f)
        old = lim[section][key]
        assert old != value, "the copy already has %s = %r" % (key, value)
        lim[section][key] = value
        # keep the copy self-consistent (the LIMITS_EXT stored copy of the same figure changes with it), so the
        # only thing that can stop the build is the comparison with design/spec.json
        for fld in lim.get("limits_ext", {}).get("fields", []):
            if fld[0] == "%s.%s" % (section, key):
                fld[1] = value
        with open(path, "w") as f:
            json.dump(lim, f, indent=2)
        print("limits.json %s.%s: %r -> %r (copy in %s)" % (section, key, old, value, root))
    r = subprocess.run([sys.executable, os.path.join(HERE, "gen_headers.py"), "--protocol", proto,
                        "--out", os.path.join(root, "gen")], capture_output=True, text=True)
    tail = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
    print("gen_headers.py exit %d: %s" % (r.returncode, tail[0]))
    if case is None:
        ok = r.returncode == 0
    else:
        ok = r.returncode != 0 and case[3] in (r.stdout + r.stderr)
    shutil.rmtree(root)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
