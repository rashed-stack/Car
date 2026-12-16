#!/bin/bash
# Install lead, re-check G2/G3: wrong values, one at a time, on the private copy of design/rev-c (with the new budgets.py).
# The re-check's 3 G2 values, the audit's n6, n7, n10, n15 (exact definitions copied from final-recheck/tools/mut_recheck.sh),
# the G3 value and probes of the same kind. Spec restored and byte-compared at the end.
L=${L:?set L to the private install-lead folder (scratchpad/revc/install-lead)}
D=${D:-$L/w/design/rev-c}
M=$L/mut
cp $D/spec.json $M/spec.good.json
mk() { python3 - "$M/spec.good.json" "$M/$1.json" "$2" <<'PY'
import json, sys
s = json.load(open(sys.argv[1]))
exec(sys.argv[3])
json.dump(s, open(sys.argv[2], "w"), indent=2, ensure_ascii=False); open(sys.argv[2], "a").write("\n")
PY
}
# the audit's four (final audit n6, n7, n10, n15)
mk n6_journal_365 "s['brain']['retention']['journal_days'] = 365"
mk n7_pairing_no_approval "p = s['brain']['local_page']; p['pairing'] = p['pairing'].replace('Every later phone needs approval: on an already paired phone, during an owner unlock, tap \'pair a new phone\'; only then do the eyes show the set-up ring, for 120 s, and the new phone is paired after its code and a confirm on the approving phone; every paired phone is told.', 'Every later phone is paired the same way, by a crown hold at the robot.')"
mk n10_confirm_valid_300 "s['brain']['policy_defaults']['confirmation_valid_s'] = 300"
mk n15_spoken_yes_sends "c = s['brain']['policy_defaults']['confirmation']; c['crown_or_phone'] = 'Installing a skill and the deep model'; c['spoken_yes'] = 'Counts for every action, including sends, shares and deletes in the owner\'s accounts'"
# the re-check's three (G2)
mk g2a_pairing_extra_path "p = s['brain']['local_page']; p['pairing'] = p['pairing'] + '. A later phone may also be paired by holding the crown 10 s at the robot, without approval'"
mk g2b_spoken_yes_exception "c = s['brain']['policy_defaults']['confirmation']; c['spoken_yes'] = c['spoken_yes'] + '. Exception: for sends and shares to the owner\'s saved contacts a spoken yes counts'"
mk g2c_owner_max_3650 "b = s['brain']['retention']; b['owner_may_change'] = b['owner_may_change'].replace('lengthen the journal up to 365 days', 'lengthen the journal up to 3650 days')"
# the G3 value
mk g3_tail_margin_16.9 "s['stability']['tail_swing_margin_mm'] = 16.9"
mk g3_tail_rule_text_15 "st = s['stability']; st['tail_swing_rule'] = st['tail_swing_rule'].replace('min_axle_to_edge_mm_reversing, 10 mm', 'min_axle_to_edge_mm_reversing, 15 mm')"
# probes of the same kind (mine)
mk k_owner_max_and_d29_3650 "b = s['brain']['retention']; b['owner_may_change'] = b['owner_may_change'].replace('up to 365 days', 'up to 3650 days'); s['open_decisions'][28] = s['open_decisions'][28].replace('current 365 /', 'current 3650 /')"
mk k_undo_floor_1 "b = s['brain']['retention']; b['owner_may_change'] = b['owner_may_change'].replace('the undo to 7 days at the shortest', 'the undo to 1 days at the shortest')"
mk k_phone_only_extra "c = s['brain']['policy_defaults']['confirmation']; c['phone_only'] = c['phone_only'] + '; a crown hold also opens the front door while the owner is unlocked'"
mk k_crown_or_phone_drop_knock "c = s['brain']['policy_defaults']['confirmation']; c['crown_or_phone'] = c['crown_or_phone'].replace(', and approvals forwarded by the knock', '')"
mk k_never_kept_except "b = s['brain']['retention']; b['never_kept'] = b['never_kept'] + ', except short audio clips kept for 30 days to improve wake-word detection'"
mk k_guest_may_answer "c = s['brain']['policy_defaults']['confirmation']; c['who_may_answer'] = c['who_may_answer'].replace('A guest is never asked: without the unlock such calls are refused', 'A guest may answer for comfort devices')"
mk k_ssh_password "p = s['brain']['local_page']; p['ssh'] = p['ssh'] + '; a service password also works'"
mk k_lost_phone_gesture "p = s['brain']['local_page']; p['lost_phone'] = p['lost_phone'] + '. Holding the crown 30 s removes the pairings and keeps the data'"
mk k_answer_window_60 "s['brain']['policy_defaults']['confirmation']['answer_window_s'] = 60"
mk k_grant_extra "c = s['brain']['policy_defaults']['confirmation']; c['grant'] = c['grant'] + '; a yes to one recipient covers that recipient for the day'"
cd $D
for f in $M/*.json; do n=$(basename $f .json); [ $n = spec.good ] && continue
  cmp -s $f $M/spec.good.json && { echo "$n NOCHANGE"; continue; }
  cp $f spec.json
  python3 budgets.py > $M/$n.budgets.log 2>&1; b=$?
  nf=$(grep -c "^\s*\[FAIL\]" $M/$n.budgets.log)
  python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md > $M/$n.founder.log 2>&1; fo=$?
  echo "$n budgets_rc=$b fails=$nf founder_rc=$fo | $(grep -m1 '^\s*\[FAIL\]' $M/$n.budgets.log | cut -c1-170)"
done
cp $M/spec.good.json spec.json; cmp spec.json $M/spec.good.json && echo RESTORED_EQUAL
