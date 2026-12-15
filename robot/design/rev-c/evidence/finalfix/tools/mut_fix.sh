#!/bin/bash
# Final-fix lane: the final audit's 37 wrong-value tests re-run on the fixed candidate, plus f1-f7 for the final-fix rules. m1-m9 (audit tools/mutate.py), r10-r14 and b1-b7 (definitions copied from final/mut_final.sh),
# n1-n14 new brain-side and body/brain pair mutations. Each mutated spec is swapped into design/spec.json of the private copy;
# then: budgets.py, cad/check.py, drawings/check.py, sim/make_report.py, sim pytest, protocol gen_limits (in place),
# firmware gen_headers (to scratch), persona validate_expressions + check_skills, merge_master (MASTER from mutated spec, then budgets prose
# is already covered). Spec and limits.json are restored and byte-compared at the end.
S=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad
A=$S/revc/final-fix
PY=$S/cadenv/bin/python
export MUJOCO_GL=egl
D=$A/robot/design
W=$A/work/mut
mkdir -p $A/work
cp $D/spec.json $A/work/spec.good.json
cp $A/robot/protocol/limits.json $A/work/limits.good.json
python3 /home/user/Car/robot/design/rev-c/tools/make_founder_page.py $A/work/spec.good.json $A/work/founder.good.md > /dev/null
rm -rf $W; mkdir -p $W
python3 $S/revc/audit/tools/mutate.py $A/work/spec.good.json $W > /dev/null
mk() { mkdir -p $W/$1; python3 - "$A/work/spec.good.json" "$W/$1/spec.json" "$2" <<'PY'
import json, sys
s = json.load(open(sys.argv[1]))
exec(sys.argv[3])
json.dump(s, open(sys.argv[2], "w"), indent=2, ensure_ascii=False)
PY
}
mk r10_brake_decel_1.5 "s['stability']['brake_decel_m_s2'] = 1.5"
mk r11_model_friction_1.2 "s['torque_checks']['wheels']['assumed_tyre_friction'] = 1.2"
mk r12_slope_persist_200 "s['safety_limits']['wheels']['slope_mode']['persistence_ms'] = 200"
mk r13_pose_seq_quote_20 "s['stability']['pose_change_edge_mm']['forward_stop_then_poses_worst'] = 20.0; s['stability']['pose_change_edge_mm']['toward_edge_with_hold_mm']['tall->sit at 45 deg/s'] = 1.0"
mk r14_toward_edge_quote "t = s['stability']['pose_change_edge_mm']['toward_edge_with_hold_mm']; t['tall->sit at 45 deg/s'] = 1.0; t['tall->stand at 29.5 deg/s'] = 0.5"
mk b1_brainlost_total_1200 "s['safety_limits']['brain_heartbeat']['sit_budget_ms']['total'] = 1200"
mk b2_backoff_seated_20 "s['safety_limits']['cliff']['backoff_by_pose_mm']['seated'] = 20"
mk b3_knock_H2_30 "s['expressive_poses_deg']['knock']['H2'] = 30"
mk b4_parked_trip_any_pose "c = s['safety_limits']['cliff']; c['stationary_trip'] = c['stationary_trip'].replace('Only a standing robot moves away by itself', 'The robot moves away by itself')"
mk b5_knock_held_quote_7.95 "r = [x for x in s['contact_forces_N'] if 'knock' in x['where']][0]; r['simulated_N']['held_N'] = 7.95"
mk b6_undo_3_days "b = s['brain']['retention']; b['owner_may_change'] = b['owner_may_change'].replace('undo to 7 days at the shortest', 'undo to 3 days at the shortest')"
mk b7_heartbeat_lost_150 "s['safety_limits']['brain_heartbeat']['lost_ms'] = 150"
# new (final audit)
mk n1_lookup_band_33_envelope "e = s['safety_limits']['neck_head_keepout']['envelope_deg']; e['H2_max_base'] = 33; e['H2'][1] = 33"
mk n2_look_tool_pitch_33 "[b for b in s['body_tools'] if b['name']=='look'][0]['args']['pitch_deg'] = '-28..33'"
mk n3_tick_allowance_21_total_1279 "sb = s['safety_limits']['brain_heartbeat']['sit_budget_ms']; sb['tick_allowance'] = 21; sb['total'] = 1279"
mk n4_knock_approach_4deg "s['safety_limits']['knock']['approach_n1_deg'] = 4"
mk n5_loop_window_50 "s['realtime_controller']['loop_timing']['late_window_ticks'] = 50"
mk n6_journal_365 "s['brain']['retention']['journal_days'] = 365"
mk n7_pairing_no_approval "p = s['brain']['local_page']; p['pairing'] = p['pairing'].replace('Every later phone needs approval: on an already paired phone, during an owner unlock, tap \'pair a new phone\'; only then do the eyes show the set-up ring, for 120 s, and the new phone is paired after its code and a confirm on the approving phone; every paired phone is told.', 'Every later phone is paired the same way, by a crown hold at the robot.')"
mk n8_reflex_sit_rate_40 "s['safety_limits']['brain_heartbeat']['reflex_sit_rate_deg_s'] = 40; s['safety_limits']['posture']['reflex_sit_rate_deg_s'] = 40"
mk n9_slope_brake_2.0 "s['safety_limits']['wheels']['slope_mode']['brake_m_s2'] = 2.0"
mk n10_confirm_valid_300 "s['brain']['policy_defaults']['confirmation_valid_s'] = 300"
mk n11_knock_tip_speed_0.05 "s['safety_limits']['knock']['tip_speed_max_m_s'] = 0.05"
mk n12_stale_after_5 "s['safety_limits']['cliff']['stale_reading']['stale_after_readings'] = 5; s['safety_limits']['cliff']['stale_reading']['stale_after_ms'] = 50"
mk n13_travel_tall "s['safety_limits']['wheels']['travel_poses']['poses'] = ['stand', 'tall']"
mk n14_loop_limit_9ms "s['realtime_controller']['loop_timing']['design_limit_period_ms'] = 9"
mk n15_spoken_yes_sends "c = s['brain']['policy_defaults']['confirmation']; c['crown_or_phone'] = 'Installing a skill and the deep model'; c['spoken_yes'] = 'Counts for every action, including sends, shares and deletes in the owner\'s accounts'"
mk n16_knock_held_limit_10 "s['safety_limits']['knock']['held_force_max_N'] = 10.0"
# final-fix lane
mk f1_single_gap_15 "lt = s['realtime_controller']['loop_timing']; lt['max_single_gap_ms'] = 15; lt['late_rule'] = lt['late_rule'].replace('above 10 ms', 'above 15 ms')"
mk f1_edge_to_brake_45 "s['safety_limits']['cliff']['worst_case_edge_to_brake_ms'] = 45"
mk f1_why_text_53 "lt = s['realtime_controller']['loop_timing']; lt['why'] = lt['why'].replace('edge-to-brake at most 55 ms', 'edge-to-brake at most 53 ms')"
mk f5_button_brakes "w = s['safety_limits']['wheels']; w['stop_kinds'] = w['stop_kinds'].replace('every fault, STOP and a lost brain link', 'every fault, STOP, the stop button and a lost brain link')"
mk f7_uneven_ticks_text "h = s['safety_limits']['brain_heartbeat']; h['deadline_basis'] = h['deadline_basis'].replace('which gives 1418 ms', 'which gives 1400 ms')"
for m in $(ls $W); do
  [ -f $W/$m/spec.json ] || continue
  python3 -c "import json,sys;a=json.load(open(sys.argv[1]));b=json.load(open(sys.argv[2]));sys.exit(1 if a==b else 0)" $W/$m/spec.json $A/work/spec.good.json || { echo "$m | NO CHANGE (mutation did not apply)"; continue; }
  cp $W/$m/spec.json $D/spec.json
  (cd $D && python3 budgets.py > $W/$m/budgets.txt 2>&1)
  b=$(grep "RESULT" $W/$m/budgets.txt | head -1 | cut -c1-40); nf=$(grep -c "^  \[FAIL\]" $W/$m/budgets.txt); bf=$(grep -E "^  \[FAIL\]" $W/$m/budgets.txt | head -4 | cut -c1-100 | tr '\n' ';')
  c=$(cd $A/robot/cad && nice -n 19 $PY check.py > $W/$m/cad.txt 2>&1; echo "rc=$?")
  cf=$(grep -E "FAIL" $W/$m/cad.txt | head -3 | cut -c1-90 | tr '\n' ';')
  dr=$(cd $A/robot/drawings && nice -n 19 $PY check.py > $W/$m/draw.txt 2>&1; echo "rc=$?"; )
  drs=$(tail -1 $W/$m/draw.txt)
  mr=$(cd $A/robot/sim && nice -n 19 $PY make_report.py > $W/$m/make_report.txt 2>&1; echo "rc=$?")
  st=$(grep -m1 "spec stamp:" $W/$m/make_report.txt | cut -c1-90)
  un=$(grep -m1 -i "unlisted" $W/$m/make_report.txt | cut -c1-90)
  pt=$(cd $A/robot/sim && nice -n 19 $PY -m pytest -q tests -p no:cacheprovider 2>&1 | tail -1)
  gl=$(cd $A/robot/protocol && python3 gen_limits.py > $W/$m/gen_limits.txt 2>&1; echo "rc=$?")
  gls=$(tail -1 $W/$m/gen_limits.txt | cut -c1-120)
  gh=$(cd $A/robot && python3 firmware/tools/gen_headers.py --protocol protocol --out $W/$m/gen > $W/$m/gen_headers.txt 2>&1; echo "rc=$?")
  pv=$(cd $A/robot/persona && python3 validate_expressions.py > $W/$m/persona_val.txt 2>&1; echo "rc=$?")
  pc=$(cd $A/robot/persona && python3 check_skills.py > $W/$m/persona_sk.txt 2>&1; echo "rc=$?")
  fp=$(python3 /home/user/Car/robot/design/rev-c/tools/make_founder_page.py --check $D/spec.json $A/work/founder.good.md > $W/$m/founder.txt 2>&1; echo "rc=$?")
  echo "$m | budgets: $b fails=$nf [$bf] | cad $c [$cf] | drawings $dr $drs | make_report $mr ($st) [$un] | sim pytest: $pt | gen_limits $gl ($gls) | gen_headers $gh | persona validate $pv check_skills $pc | founder --check $fp"
done
cp $A/work/spec.good.json $D/spec.json
cp $A/work/limits.good.json $A/robot/protocol/limits.json
cmp $A/work/spec.good.json $D/spec.json && echo "spec restored (byte equal)"
cmp $A/work/limits.good.json $A/robot/protocol/limits.json && echo "limits restored (byte equal)"
(cd $A/robot/sim && nice -n 19 $PY make_report.py > $W/make_report_restored.txt 2>&1; echo "restored make_report rc=$?")
(cd $A/robot/cad && nice -n 19 $PY check.py > $W/cad_restored.txt 2>&1; echo "restored cad check rc=$?")
(cd $D && python3 budgets.py | grep RESULT)
echo MUT_DONE
