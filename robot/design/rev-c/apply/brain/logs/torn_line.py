"""A power cut while the audit log appends a line with a non-ASCII character can leave a torn UTF-8 sequence at the
end of audit.jsonl. What does the brain do with it: at start, and in the daily tidy while running?"""
import asyncio, json, sys, tempfile, time, datetime as dt, traceback
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from risha_brain.policy import AuditLog
from risha_brain.app.config import load_config
from risha_brain.app.session import RishaApp
tmp = Path(tempfile.mkdtemp(dir=sys.argv[2]))
state, mem = tmp / "state", tmp / "mem"
state.mkdir(); (mem / "journal").mkdir(parents=True)
ts = dt.datetime.fromtimestamp(time.time(), dt.timezone.utc).isoformat(timespec="milliseconds")
line = json.dumps({"ts": ts, "kind": "said", "text": "Grüß dich, Zoë"}, ensure_ascii=False).encode()
torn = line[: line.index("ü".encode()) + 1]          # cut inside the two-byte ü
(state / "audit.jsonl").write_bytes(line + b"\n" + torn)
# 1. AuditLog.tidy alone
a = AuditLog(state / "audit.jsonl")
try:
    print("AuditLog.tidy:", a.tidy())
except Exception as e:
    print("AuditLog.tidy raised", type(e).__name__, str(e)[:80])
# 2. the app at start
cfg = load_config(persona_dir=tmp / "nopersona", memory_dir=mem, skills_dirs=[], state_dir=state)
now = [1000.0]
try:
    app = RishaApp(None, config=cfg, clock=lambda: now[0])
    print("RishaApp start: ok")
except Exception as e:
    print("RishaApp start raised", type(e).__name__, str(e)[:80]); app = None
# 3. the app running: a clean start, then the torn line appears, a day passes
if app is None:
    (state / "audit.jsonl").write_bytes(line + b"\n")
    app = RishaApp(None, config=cfg, clock=lambda: now[0])
(state / "audit.jsonl").write_bytes(line + b"\n" + torn)
now[0] += 1.1 * 86400
async def run():
    task = asyncio.create_task(app._lag_watch())
    await asyncio.sleep(0.1)
    done = task.done()
    exc = task.exception() if done else None
    now[0] += 1.1 * 86400                  # another day: is anything still tidying?
    task.cancel() if not done else None
    return done, exc
done, exc = asyncio.run(run())
print("lag watch ended by itself:", done, "with", type(exc).__name__ if exc else None)
