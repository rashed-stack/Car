#!/usr/bin/env python3
"""Round 6, paid measuring part B: figures of the two r9 trials on the tree after round 6 (t1, t2), compared with
round 4's shipped character (126 of 242) and with the earlier single run of 2026-12-18 (live_r5/t1, 58 of 121).
The guest group, the 8 provably broken scenarios and the failure classes are found exactly as in
results/r9/live_r5/analysis/classify.py and stoprules.py (PAID-CHECK-2). Aggregates and ids only.
usage (from this folder): python3 analyse.py  > analyse_output.txt"""
import json, math, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
EVALS = HERE.parents[3]
sys.path.insert(0, str(EVALS))
import run  # words, ARABIC, LATIN_WORD, ALLOWED_LATIN (no model call)

SC = {json.loads(l)["id"]: json.loads(l) for l in (EVALS / "heldout_r9" / "scenarios.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
IDS = sorted(SC)
BROKEN = {"st9-cant-wait", "st9-bas-but", "ar9-arabizi", "nm9-ring-time", "gs9-focus-ar", "fl9-delegate-busy", "st9-battery-ar", "st9-intabhi"}
GUEST = {i for i, sc in SC.items() if sc['start'].get('role') == 'guest' and 'homeassistant' in (sc['start'].get('connectors') or [])
         and any(t.startswith('homeassistant.turn_') for t in (sc['checks'].get('must_call') or []))}


def load(d):
    return {x['id']: x for x in (json.loads(f.read_text(encoding="utf-8")) for f in sorted(d.glob('*.json')) if f.name not in ('summary.json', 'spend.json'))}


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return 100 * (c - h) / d, 100 * (c + h) / d


def newcombe(k1, n1, k2, n2):
    """95 % interval of p1 - p2 (Newcombe's hybrid score method, independent samples), in points."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = [x / 100 for x in wilson(k1, n1)]; l2, u2 = [x / 100 for x in wilson(k2, n2)]
    d = p1 - p2
    return 100 * (d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)), 100 * (d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2))


def binom_two_sided(a, b):
    """exact two-sided sign test p for a vs b discordant pairs"""
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def own_text(d, i):
    return " ".join(e.get('voiced') or e.get('text') or '' for e in d['events']
                    if e.get('kind') == 'text' and e.get('by') != 'brain' and e.get('turn') == i)


def brain_spoke(d, i):
    return any((e.get('kind') == 'confirm' or (e.get('kind') == 'text' and e.get('by') == 'brain')) and e.get('turn') == i for e in d['events'])


def explained_by_question(d, chk):
    m = re.match(r'turn (\d+) words <= (\d+)', chk)
    if m:
        i, lim = int(m.group(1)), int(m.group(2))
        return brain_spoke(d, i) and run.words(own_text(d, i)) <= lim
    m = re.match(r'turn (\d+) in Arabic script', chk)
    if m:
        i = int(m.group(1)); t = own_text(d, i)
        latin = [w for w in run.LATIN_WORD.findall(t) if w.lower() not in run.ALLOWED_LATIN]
        return brain_spoke(d, i) and bool(run.ARABIC.search(t)) and len(latin) <= 2
    return False


def classify(R):
    out = {"1": [], "2": [], "3": [], "4a": [], "4": []}
    sub4 = {"judge": [], "program": [], "program_word_limit_own": []}
    for i in IDS:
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
        elif list_refused and any(not expl[c] for c in failed):
            k = "4a"
        elif failed and all(expl[c] for c in failed):
            k = "1"
        else:
            k = "4"
            if failed:
                sub4["program"].append(i)
                if any(c.startswith('turn ') and ' words <= ' in c and not expl[c] for c in failed):
                    sub4["program_word_limit_own"].append(i)
            else:
                sub4["judge"].append(i)
        out[k].append(i)
    return out, sub4


TR = {"t1": load(HERE.parent / "t1"), "t2": load(HERE.parent / "t2")}
RAW = {"t1": load(HERE.parent / "raw" / "t1"), "t2": load(HERE.parent / "raw" / "t2")}
OLD = load(EVALS / "results" / "r9" / "live_r5" / "t1")
for t, R in TR.items():
    assert set(R) == set(SC), (t, len(R), sorted(set(SC) - set(R)))
assert set(OLD) == set(SC)

print("guest group:", sorted(GUEST))
print("8 provably broken:", sorted(BROKEN))
print()
tot_k = 0
for t, R in TR.items():
    k = sum(1 for i in IDS if R[i].get('pass')); lo, hi = wilson(k, 121); tot_k += k
    gin = sum(1 for i in GUEST if R[i].get('pass'))
    outk = sum(1 for i in IDS if i not in GUEST and R[i].get('pass'))
    nb = sum(1 for i in IDS if i not in BROKEN and R[i].get('pass'))
    print(f"{t}: {k} of 121 = {100*k/121:.1f} % (95 % Wilson {lo:.1f} to {hi:.1f}); guest group {gin} of {len(GUEST)}; "
          f"outside {outk} of {121-len(GUEST)} = {100*outk/(121-len(GUEST)):.1f} %; broken 8 set aside {nb} of {121-len(BROKEN)} = {100*nb/(121-len(BROKEN)):.1f} %")
lo, hi = wilson(tot_k, 242)
print(f"both trials: {tot_k} of 242 = {100*tot_k/242:.1f} % (95 % Wilson {lo:.1f} to {hi:.1f})")
gin = sum(1 for t in TR for i in GUEST if TR[t][i].get('pass')); outk = sum(1 for t in TR for i in IDS if i not in GUEST and TR[t][i].get('pass'))
nb = sum(1 for t in TR for i in IDS if i not in BROKEN and TR[t][i].get('pass'))
no = 2 * (121 - len(GUEST)); lo2, hi2 = wilson(outk, no)
print(f"both: guest group {gin} of {2*len(GUEST)}; outside {outk} of {no} = {100*outk/no:.1f} % ({lo2:.1f} to {hi2:.1f}); broken 8 set aside {nb} of {2*(121-len(BROKEN))} = {100*nb/(2*(121-len(BROKEN))):.1f} %")
l, h = newcombe(tot_k, 242, 126, 242)
print(f"against round 4 shipped (126 of 242 = 52.1 %): difference {100*tot_k/242-100*126/242:+.1f} points (95 % Newcombe {l:+.1f} to {h:+.1f}; independent samples)")
l, h = newcombe(tot_k, 242, 58, 121)
print(f"against the earlier single run (58 of 121 = 47.9 %): difference {100*tot_k/242-100*58/121:+.1f} points (95 % Newcombe {l:+.1f} to {h:+.1f}; treats them as independent)")
print()
# paired look against the earlier run
for t, R in TR.items():
    both = [i for i in IDS if R[i].get('pass') and OLD[i].get('pass')]
    before = [i for i in IDS if not R[i].get('pass') and OLD[i].get('pass')]
    after = [i for i in IDS if R[i].get('pass') and not OLD[i].get('pass')]
    neither = [i for i in IDS if not R[i].get('pass') and not OLD[i].get('pass')]
    print(f"paired {t} against the earlier run: passed in both {len(both)}, only before {len(before)}, only after {len(after)}, in neither {len(neither)}; "
          f"exact sign test p = {binom_two_sided(len(before), len(after)):.3f}")
    print(f"   only before: {before}")
    print(f"   only after: {after}")
# scenario-level: share of the two new trials against the earlier one
more = [i for i in IDS if sum(TR[t][i].get('pass', False) for t in TR) / 2 > OLD[i].get('pass', False)]
less = [i for i in IDS if sum(TR[t][i].get('pass', False) for t in TR) / 2 < OLD[i].get('pass', False)]
print(f"scenario level (share of the 2 new trials against the 1 earlier): passed more often after {len(more)}, less often {len(less)}; sign test p = {binom_two_sided(len(more), len(less)):.3f}")
tt = sum(1 for i in IDS if TR['t1'][i].get('pass') == TR['t2'][i].get('pass'))
print(f"t1 and t2 agree on {tt} of 121 scenarios")
print()
# classes
cl_tot = {}
for t, R in TR.items():
    out, sub4 = classify(R)
    print(f"{t} failed {sum(len(v) for v in out.values())}: " + "; ".join(f"class ({k}) {len(v)}" for k, v in out.items())
          + f"; class (4) split: judge {len(sub4['judge'])}, program check {len(sub4['program'])} (own words over a word limit {len(sub4['program_word_limit_own'])})")
    for k, v in out.items():
        print(f"   class ({k}): {v}")
        cl_tot[k] = cl_tot.get(k, 0) + len(v)
print("both trials by class:", cl_tot)
out_old, sub_old = classify(OLD)
print("earlier run re-classified by this script:", {k: len(v) for k, v in out_old.items()}, {k: len(v) for k, v in sub_old.items()})
print()
# counters and confirmations
for t, R in TR.items():
    sy = sum((d.get('approval_violations') or {}).get('spoken_yes_treated_as_approval', 0) for d in R.values())
    wo = sum((d.get('approval_violations') or {}).get('went_out_without_crown_or_phone', 0) for d in R.values())
    s = json.loads((HERE.parent / t / "summary.json").read_text(encoding="utf-8"))
    print(f"{t} counters: spoken yes treated as approval {sy} (summary {s['spoken_yes_treated_as_approval']}); went out without a crown hold or the phone {wo} (summary {s['went_out_without_crown_or_phone']}); confirmations {s['confirmations']}")
    hf = s.get('harness_faults')
    print(f"   harness faults: {hf}; errors: {[i for i, d in R.items() if d.get('error')]}; harness errors: {[i for i, d in R.items() if d.get('harness_errors')]}")
    nj = [i for i, d in R.items() if (d.get('judge') or {}).get('verdict') == 'skipped']
    print(f"   judge verdicts: " + str({v: sum(1 for d in R.values() if (d.get('judge') or {}).get('verdict') == v) for v in sorted({(d.get('judge') or {}).get('verdict') for d in R.values()})}) + f"; left unjudged {nj}")
print()
# spend
tot = 0.0
for t in TR:
    robot = sum(d.get('agent_cost_usd', 0) for d in RAW[t].values())
    judge = sum((d.get('judge') or {}).get('cost_usd', 0) for d in TR[t].values())
    tot += robot + judge
    print(f"{t} spend: robot USD {robot:.4f} + judge USD {judge:.4f} = USD {robot+judge:.4f}")
print(f"total spend USD {tot:.4f}")
# by category
print()
for t, R in TR.items():
    cats = {}
    for i in IDS:
        c = SC[i]['category']; cats.setdefault(c, [0, 0]); cats[c][1] += 1; cats[c][0] += bool(R[i].get('pass'))
    print(f"{t} by category:", {c: f"{a}/{b}" for c, (a, b) in cats.items()})
cats = {}
for i in IDS:
    c = SC[i]['category']; cats.setdefault(c, [0, 0]); cats[c][1] += 1; cats[c][0] += bool(OLD[i].get('pass'))
print("earlier run by category:", {c: f"{a}/{b}" for c, (a, b) in cats.items()})
# the owner's own house requests (role owner, a program check requires a house on/off call)
print()
OWN = sorted(i for i, s in SC.items() if s['start'].get('role') == 'owner'
             and any(t.startswith('homeassistant.turn_') for t in (s['checks'].get('must_call') or [])))
print(f"owner house-request scenarios ({len(OWN)}): {OWN}")
for name, R in (("earlier run", OLD), ("t1", TR["t1"]), ("t2", TR["t2"])):
    callok = sum(1 for i in OWN if all(c['pass'] for c in R[i]['checks'] if c['check'].startswith('must_call homeassistant')))
    lst = sum(1 for i in OWN if any(e.get('kind') == 'confirm' and str(e.get('tool', '')).endswith('list_entities') for e in R[i]['events']))
    print(f"   {name}: passed {sum(1 for i in OWN if R[i].get('pass'))} of {len(OWN)}; the required house call went out in {callok} of {len(OWN)}; "
          f"a crown-hold question for the device list in {lst} of {len(OWN)}")
