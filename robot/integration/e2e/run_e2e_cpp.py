"""The brain application's end-to-end scenarios that involve motion and failure, with the real model,
against the C++ host build instead of the virtual controller. PAID: each run calls the model.

    python3 e2e/run_e2e_cpp.py                     # stop model_lost edge pull_plug go_knock
                                                   # turn_edge look_outside (revision B)
    python3 e2e/run_e2e_cpp.py edge                # some of them

For every scenario a fresh risha_mcu_host is started on a free port, then
e2e/run_e2e_revb.py <id> --controller-url tcp://127.0.0.1:<port> --out integration/e2e runs it
(brain/e2e/run_e2e.py with the two revision B scenarios added).
Transcripts go to integration/e2e/transcripts/, the table to integration/e2e/REPORT.md. The desk
(table edges) that the virtual controller simulates itself is played into the C++ host through
SIM_INPUT by run_e2e.py's SimInputWorld.
"""
from __future__ import annotations

import glob
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from harness.rig import BRAIN, start_controller  # noqa: E402

DEFAULT = ["stop", "model_lost", "edge", "pull_plug", "go_knock", "turn_edge", "look_outside"]
RUNNER = os.path.join(HERE, "run_e2e_revb.py")


def main(ids):
    ids = ids or DEFAULT
    rc = 0
    for sid in ids:
        ctl = start_controller("cpp")
        t0 = time.monotonic()
        try:
            p = subprocess.run([sys.executable, RUNNER, sid,
                                "--controller-url", ctl.url, "--out", HERE], cwd=BRAIN, timeout=600)
            rc |= p.returncode
        finally:
            ctl.stop()
        print(f"   [{sid}: {time.monotonic() - t0:.1f} s wall, controller log {ctl.log_path}]", flush=True)
    # no model identifiers in files kept in the repository
    for f in glob.glob(os.path.join(HERE, "transcripts", "*.json")):
        t = open(f, encoding="utf-8").read()
        r = re.sub(r"claude-(haiku|sonnet|opus)[a-z0-9.-]*", "voice-role model from model_routing.json", t)
        if r != t:
            open(f, "w", encoding="utf-8").write(r)
    # rebuild the table from every transcript in integration/e2e/transcripts
    subprocess.run([sys.executable, RUNNER, "--report", "--out", HERE,
                    "--controller-url", "tcp://127.0.0.1 (a fresh risha_mcu_host per scenario)"], cwd=BRAIN)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
