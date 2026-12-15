import json, subprocess, sys, shutil
base = json.load(open("../b/spec.json"))
muts = {
 "n6_journal_365": "s['brain']['retention']['journal_days'] = 365",
 "n7_pairing_no_approval": "p = s['brain']['local_page']; p['pairing'] = p['pairing'].replace('Every later phone needs approval: on an already paired phone, during an owner unlock, tap \\'pair a new phone\\'; only then do the eyes show the set-up ring, for 120 s, and the new phone is paired after its code and a confirm on the approving phone; every paired phone is told.', 'Every later phone is paired the same way, by a crown hold at the robot.')",
 "n10_confirm_valid_300": "s['brain']['policy_defaults']['confirmation_valid_s'] = 300",
 "n15_spoken_yes_sends": "c = s['brain']['policy_defaults']['confirmation']; c['crown_or_phone'] = 'Installing a skill and the deep model'; c['spoken_yes'] = 'Counts for every action, including sends, shares and deletes in the owner\\'s accounts'",
 "f1_gap_15": "lt = s['realtime_controller']['loop_timing']; lt['max_single_gap_ms'] = 15; lt['late_rule'] = lt['late_rule'].replace('above 10 ms', 'above 15 ms')",
 "f1_e2b_45": "s['safety_limits']['cliff']['worst_case_edge_to_brake_ms'] = 45",
 "f5_button_brakes": "w = s['safety_limits']['wheels']; w['stop_kinds'] = w['stop_kinds'].replace('every fault, STOP and a lost brain link', 'every fault, STOP, the stop button and a lost brain link')",
 "f7_tick_text": "h = s['safety_limits']['brain_heartbeat']; h['deadline_basis'] = h['deadline_basis'].replace('which gives 1418 ms', 'which gives 1400 ms')",
}
for name, code in muts.items():
    s = json.loads(json.dumps(base)); exec(code)
    assert s != base, name
    json.dump(s, open("spec.json", "w"), indent=2, ensure_ascii=False)
    r = subprocess.run([sys.executable, "budgets.py"], capture_output=True, text=True)
    fails = [l.strip()[:150] for l in r.stdout.splitlines() if l.strip().startswith("[FAIL]")]
    print("%-24s budgets rc %d, %d FAIL: %s" % (name, r.returncode, len(fails), fails[:2]))
