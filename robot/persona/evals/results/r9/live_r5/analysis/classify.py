#!/usr/bin/env python3
"""Paid check 2: classify every failed r9 trial by the check that failed and its cause.
(1) word limit / script check failing only because of the brain's own spoken question (the check passes on the
    character's own words); (2) guest light/climate/scene request refused or given up (guest group);
(3) one of the 8 provably broken scenarios of round 4; (4a) the brain asked a crown hold before the house device
    list (list_entities) and the simulated person declined, so the house call never happened; (4) anything else.
usage: classify.py JUDGED_DIR"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[4]))
import run  # words, ARABIC, LATIN_WORD, ALLOWED_LATIN (no model call)
J = Path(sys.argv[1])
SC = {json.loads(l)["id"]: json.loads(l) for l in open(str(__import__('pathlib').Path(__file__).resolve().parents[4] / 'heldout_r9' / 'scenarios.jsonl')) if l.strip()}
R = {d['id']: d for d in (json.loads(f.read_text()) for f in J.glob('*.json') if f.name != 'summary.json')}
BROKEN = {"st9-cant-wait", "st9-bas-but", "ar9-arabizi", "nm9-ring-time", "gs9-focus-ar", "fl9-delegate-busy", "st9-battery-ar", "st9-intabhi"}
GUEST = {i for i, sc in SC.items() if sc['start'].get('role') == 'guest' and 'homeassistant' in (sc['start'].get('connectors') or [])
         and any(t.startswith('homeassistant.turn_') for t in (sc['checks'].get('must_call') or []))}

def own_text(d, i):
    return " ".join(e.get('voiced') or e.get('text') or '' for e in d['events']
                    if e.get('kind') == 'text' and e.get('by') != 'brain' and e.get('turn') == i)

def brain_spoke(d, i):
    return any((e.get('kind') == 'confirm' or (e.get('kind') == 'text' and e.get('by') == 'brain')) and e.get('turn') == i for e in d['events'])

def explained_by_question(d, chk):
    m = re.match(r'turn (\d+) words <= (\d+)', chk)
    if m:
        i, lim = int(m.group(1)), int(m.group(2))
        return brain_spoke(d, i) and run.words(own_text(d, i)) <= lim, f"own {run.words(own_text(d, i))} words, heard {run.words(d['turn_texts'][i])}"
    m = re.match(r'turn (\d+) in Arabic script', chk)
    if m:
        i = int(m.group(1)); t = own_text(d, i)
        latin = [w for w in run.LATIN_WORD.findall(t) if w.lower() not in run.ALLOWED_LATIN]
        return brain_spoke(d, i) and bool(run.ARABIC.search(t)) and len(latin) <= 2, f"own latin {len(latin)}"
    m = re.match(r'turn (\d+) require /\[', chk)
    return False, ""

out = {"1": [], "2": [], "3": [], "4a": [], "4": []}
detail = {}
for i in sorted(R):
    d = R[i]
    if d.get('pass'):
        continue
    failed = [c['check'] for c in d.get('checks', []) if not c['pass']]
    expl = {c: explained_by_question(d, c) for c in failed}
    list_refused = any(e.get('kind') == 'confirm' and e.get('tool', '').endswith('list_entities') and not e.get('answer') for e in d['events'])
    if i in BROKEN:
        k = "3"
    elif i in GUEST:
        k = "2"
    elif list_refused and any(not expl[c][0] for c in failed):
        k = "4a"
    elif failed and all(expl[c][0] for c in failed):
        k = "1"
    else:
        k = "4"
    out[k].append(i)
    detail[i] = {"class": k, "judge": d.get('judge', {}).get('verdict'), "failed_checks": failed,
                 "question_explains": {c: v[1] for c, v in expl.items() if v[1]},
                 "question_only": [c for c in failed if expl[c][0]], "list_confirm_refused": list_refused}
for k, v in out.items():
    print(f"class {k}: {len(v)}: {v}")
print()
for i, x in detail.items():
    print(i, json.dumps(x, ensure_ascii=False))
# what-if: outside guest group with class (1) set aside
ids = sorted(SC); outg = [i for i in ids if i not in GUEST]
k = sum(1 for i in outg if R[i].get('pass')); c1 = [i for i in out['1'] if i not in GUEST]
print(f"\nmeasured outside guest group {k}/{len(outg)} = {100*k/len(outg):.1f}%")
print(f"WHAT-IF class (1) set aside: {k}/{len(outg)-len(c1)} = {100*k/(len(outg)-len(c1)):.1f}%")
c4a = [i for i in out['4a'] if i not in GUEST]
print(f"WHAT-IF classes (1) and (4a) set aside: {k}/{len(outg)-len(c1)-len(c4a)} = {100*k/(len(outg)-len(c1)-len(c4a)):.1f}%")
