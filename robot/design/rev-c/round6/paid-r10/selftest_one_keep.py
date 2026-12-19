"""Run r10's selftest for given ids on a tree and keep the ideal/wrong transcripts (debug aid, no model).
usage: python3 selftest_one_keep.py HELDOUT_R10_DIR ID[,ID] KEEP_DIR"""
import asyncio, importlib.util, sys, tempfile, shutil
from pathlib import Path
r10dir, ids, keep = Path(sys.argv[1]).resolve(), sys.argv[2].split(","), Path(sys.argv[3])
keep.mkdir(parents=True, exist_ok=True)
tempfile.tempdir = str(keep)
spec = importlib.util.spec_from_file_location("run_r10", r10dir / "run_r10.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.shutil = type("S", (), {"rmtree": staticmethod(lambda *a, **k: None)})
run = m.import_run()
sys.exit(asyncio.run(m.selftest(run, ids)))
