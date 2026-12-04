"""Lane sec probes on a private copy of robot/brain (revision B code as fixed by the review).
usage: cd <copy>/robot/brain && python3 <this> <tmpdir>"""
import asyncio, json, sys, os, time
sys.path.insert(0, "tests"); sys.path.insert(0, ".")
from test_app_session import run, stack
from risha_brain.policy import Policy, AuditLog
from risha_brain.app.memory import MemoryBook, memory_call
tmp = sys.argv[1]
os.makedirs(tmp, exist_ok=True)

print("== Q26: who answers a confirmation (owner unlocked; any voice says 'yes')")
async def q26(path, said):
    s = await stack(path, [])
    s.policy.unlock_owner("local_page")
    args = {"to": "someone@example.com", "body": "Here are the photos from the party last night, enjoy"}
    t = asyncio.create_task(s.policy.authorize("mcp__mail__send_email", args))
    while not any(e["kind"] == "confirm_asked" for e in s.app.events):
        await asyncio.sleep(0.01)
    await s.app.speech_done()
    q = next(e["question"] for e in s.app.events if e["kind"] == "confirm_asked")
    await s.app.hear(said)
    d = await t
    await s.close()
    return q, d
from pathlib import Path
for said in ("yeah sure", "ok"):
    q, d = run(q26(Path(tmp) / ("q26_" + said.replace(" ", "_")), said))
    print(f"  question: {q}")
    print(f"  heard {said!r} from an unknown voice -> {d.behavior} ({d.rule})")

print("== Q17: money and unknown tools (owner unlocked)")
p = Policy(); p.unlock_owner("local_page")
for tool, inp in [("mcp__shop__finalize", {"cart_id": "c1", "amount": 129.0, "currency": "USD"}),
                  ("mcp__shop__submit", {"payment_method": "card_on_file", "total": "49.90"}),
                  ("mcp__bank__move", {"from": "checking", "to": "IBAN...", "value": 500}),
                  ("mcp__shop__placeOrder", {}), ("mcp__stripe__createPaymentIntent", {}),
                  ("mcp__gmail__sendEmail", {}), ("mcp__notes__search", {"q": "x"})]:
    d = p.decide(tool, inp)
    print(f"  owner {tool:34} {json.dumps(inp)[:60]:60} -> {d.behavior:5} {d.rule}")
g = Policy()
for tool in ("mcp__notes__search", "WebSearch", "mcp__gmail__list_messages"):
    d = g.decide(tool, {})
    print(f"  guest {tool:34} -> {d.behavior:5} {d.rule}")

print("== Q15: developer switch (owner unlocked)")
for sw in (False, True):
    p = Policy(developer_switch=sw); p.unlock_owner("local_page")
    for tool, inp in [("Bash", {"command": "ls"}), ("Bash", {"command": "cat /etc/risha/anthropic.key"}),
                      ("Bash", {"command": "python3 -c 'import os;print(os.environ)'"}),
                      ("Bash", {"command": "xargs -0 -L1 -a /proc/self/env""iron"}),
                      ("Read", {"file_path": "/home/risha/.bashrc"})]:
        d = p.decide(tool, inp)
        print(f"  switch={sw!s:5} {tool:5} {inp.get('command', inp.get('file_path'))[:48]:48} -> {d.behavior:5} {d.rule}")

print("== Q31: memory calls by a guest")
g = Policy()
for t in ("mcp__memory__remember", "mcp__memory__recall", "mcp__memory__forget"):
    d = g.decide(t, {"kind": "people", "note": "x"})
    print(f"  guest {t:24} -> {d.behavior:5} {d.rule}")

print("== Q13: retention as implemented")
book = MemoryBook(Path(tmp) / "mem")
print("  remember:", memory_call(book, "remember", {"kind": "people", "note": "Omar likes mint tea"})[0] if isinstance(memory_call(book, "remember", {"kind": "people", "note": "Omar likes mint tea"}), tuple) else memory_call(book, "remember", {"kind": "people", "note": "Omar likes mint tea"}))
print("  remember code:", memory_call(book, "remember", {"kind": "people", "note": "the door code is 4471"}))
a = AuditLog(Path(tmp) / "audit.jsonl")
a.record("decision", tool="mcp__mail__send_email", input={"to": "someone@example.com", "body": "Here are the photos from the party last night, enjoy " * 3})
a.record("decision", tool="mcp__memory__remember", input={"kind": "people", "note": "Omar likes mint tea"})
for line in open(Path(tmp) / "audit.jsonl"):
    print("  audit:", line.strip()[:220])
from risha_brain.app.config import load_config
c = json.load(open("risha_brain/data/app_defaults.json"))
print("  app_defaults:", {k: c.get(k) for k in ("journal_retention_days", "forget_undo_days", "audit_retention_days")})
