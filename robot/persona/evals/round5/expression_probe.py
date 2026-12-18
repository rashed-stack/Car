"""Round 5: play sorry, attention and sleepy three times each on the brain's virtual controller (make_stack) and
print the neck and head angles after each play (0.8 s after each call). Offline, no model.
  python3 persona/evals/round5/expression_probe.py"""
import asyncio, sys, tempfile
from pathlib import Path
ROBOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROBOT / "brain"))
from risha_brain.app.stack import make_stack

async def main():
    for state in ("sorry", "attention", "sleepy", "yes"):
        t = tempfile.mkdtemp()
        s = await make_stack(memory_dir=t + "/mem", persona_dir=str(ROBOT / "persona"), skills_dirs=[],
                             state_dir=t + "/state", connect_model=False, owner=True)
        try:
            await asyncio.sleep(0.5)
            j = s.body.state.joints_deg
            row = [f"start N1 {j.get('N1', 0):.1f} N2 {j.get('N2', 0):.1f} H2 {j.get('H2', 0):.1f}"]
            for i in range(3):
                r = await s.toolbox.call_tool("express", {"name": state})
                await asyncio.sleep(0.8)
                j = s.body.state.joints_deg
                row.append(f"after {i+1}: N1 {j.get('N1', 0):.1f} N2 {j.get('N2', 0):.1f} H2 {j.get('H2', 0):.1f}"
                           + ("" if not r.is_error else f" ERROR {r.text[:80]}"))
            print(state, "|", " | ".join(row), flush=True)
        finally:
            await s.close()
asyncio.run(main())
