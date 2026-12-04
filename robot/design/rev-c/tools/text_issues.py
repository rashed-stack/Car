#!/usr/bin/env python3
"""Text lane: the table of every recorded specification issue, with a check against the official revision B spec.

    python3 text_issues.py <spec.json> <MASTER_SPEC.md> [<patched spec.json> <patched MASTER_SPEC.md>] [--md out.md] [--json out.json]

Each row: id, source file, statement, a check, the decision category and the decision.
"open at B" is computed: the check is a Python expression on the official spec (S, the MASTER_SPEC text MD) that is
True while the issue is still present. Rows whose check is None are not about spec text (protocol, firmware, brain,
persona or bench items); their status comes from the package file named, and the table says so.
With a patched spec and MASTER_SPEC the same check is run again: a row decided as a text-lane change must read False.
Categories: SPEC (text lane change in spec.json and/or MASTER_SPEC.md), FOUNDER (founder decision), DESIGNER (lead or
mechanical designer decision), PKG (package-only fix, package named), REF (belongs to proposals P1-P18 of the other
lanes), NONE (no action, reason given).
"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_patch as AP


def T(S, path):
    o = S
    try:
        for kind, v in AP.parse_path(path):
            if kind in ("key", "idx"):
                o = o[v]
            elif kind == "sel":
                o = [x for x in o if str(x.get(v[0])) == v[1]][0]
    except (KeyError, IndexError, TypeError):
        return None
    return o if isinstance(o, str) else json.dumps(o)


ROWS = [
# ------------------------------------------------------------------------- cad/SPEC_ISSUES.md
("cad-1", "cad/SPEC_ISSUES.md 1", "H2 head pitch has no free travel (servo boxes share a face); reopened by review M2",
 "T(S,'joints[name=H2_head_pitch].range_deg')=='[-30, 35]'", "REF", "P2 (mechanical lane). Rev B fixed the boxes (M1-M3); the review reopened the range. Not decided here."),
("cad-2", "cad/SPEC_ISSUES.md 2", "Head pitch limited by the rear speaker compartment and shell",
 "T(S,'audio.speaker.chamber_cc')!='60'", "NONE", "Resolved at B (M3-M5): chamber 60 cc stated, ranges set to what clears."),
("cad-3", "cad/SPEC_ISSUES.md 3", "N2 and H1 servo boxes collide over the whole N2 range",
 "T(S,'links[2].size_mm')!='57.4 pivot to pivot'", "NONE", "Resolved at B (M10): upper link 57.4 mm."),
("cad-4", "cad/SPEC_ISSUES.md 4", "N1 forward range stops at the chest",
 "T(S,'joints[name=N1_neck_base_pitch].range_deg')!='[-50, 75]'", "NONE", "Resolved at B (M10, M11): N1 -50..75."),
("cad-5", "cad/SPEC_ISSUES.md 5", "Camera and microphone board outside the 120 x 98 x 84 head; mic board reopened by review M3",
 "T(S,'parts[name=mic_array].bbox_mm')=='[65, 65, 8]'", "REF", "P3 (mechanical lane) for the mic board. Camera resolved at B (M6)."),
("cad-6", "cad/SPEC_ISSUES.md 6", "Crest geometry cannot meet its own numbers",
 "'crown line 31' not in T(S,'landmarks[13].note')", "NONE", "Resolved at B (M9)."),
("cad-7", "cad/SPEC_ISSUES.md 7", "Standing and tall heights overstated",
 "T(S,'envelope_mm.notes.height_standing_crest_up')!='316.0' and T(S,'envelope_mm.notes.height_standing_crest_up')!='316'", "NONE", "Resolved at B (M13): 316 / 318.2, turned about the tail-wheel axle."),
("cad-8", "cad/SPEC_ISSUES.md 8", "H2 axis sign contradicts 'positive looks up'",
 "T(S,'joints[name=H2_head_pitch].axis')!='[0, -1, 0]'", "NONE", "Resolved at B (M1, D4a)."),
("cad-9", "cad/SPEC_ISSUES.md 9", "Speaker chamber volume short of 60 cc", "False", "NONE", "Resolved at B (M4); CAD reports 61.4 cc net (cad CHECK_REPORT)."),
("cad-10", "cad/SPEC_ISSUES.md 10", "Tail servo, fan and power board share volume",
 "T(S,'parts[name=servo_T1_tail].position_mm')=='[-76, 0, 112]'", "NONE", "Resolved at B (M15); the fan/shell overlap is review M4 = P4."),
("cad-11", "cad/SPEC_ISSUES.md 11", "No depth for the stop button",
 "T(S,'controls_and_ports[3].position_mm')=='[-76, 0, 128]'", "NONE", "Resolved at B (M15): button at (-55, 0, 129)."),
("cad-12", "cad/SPEC_ISSUES.md 12", "Stern panel box past the stern",
 "T(S,'parts[name=stop_button_power_usbc].bbox_mm')=='[30, 40, 20]'", "NONE", "Resolved at B (M16)."),
("cad-13", "cad/SPEC_ISSUES.md 13", "N1 and T1 boxes outside the rounded torso", "False", "NONE", "Resolved at B (M10, M15); T1 reopened by review M4 = P4."),
("cad-14", "cad/SPEC_ISSUES.md 14", "Depth sensor box orientation",
 "T(S,'parts[name=depth_sensor].bbox_mm')=='[13, 18, 4]'", "NONE", "Resolved at B (M17); shell overlap is review M4 = P6."),
("cad-15", "cad/SPEC_ISSUES.md 15", "Boards in the hull corner", "False", "NONE", "Resolved at B (M18); glide board/tub overlap is P5."),
("cad-16", "cad/SPEC_ISSUES.md 16", "Bow bumper box runs into the wheels",
 "T(S,'parts[name=bow_skirt_bumper].bbox_mm')=='[10, 120, 24]'", "NONE", "Resolved at B (M19)."),
("cad-17", "cad/SPEC_ISSUES.md 17", "Hip lower limit lifts the tyre above the fender",
 "T(S,'joints[name=HL_hip_left].range_deg')!='[-14, 35]'", "NONE", "Resolved at B (M14): -14..35."),
("cad-18", "cad/SPEC_ISSUES.md 18", "Skeg '15 mm or more in every pose' is wrong",
 "'15 mm or more in every pose' in MD", "NONE", "Resolved at B (M20)."),
("cad-19", "cad/SPEC_ISSUES.md 19", "No room for a hull wall between hip servo and swing arm (CAD window); review adds M1, M4",
 "None", "REF", "CAD choice kept; screw access and hull overlap are P1 and P7 (mechanical lane)."),
("cad-20", "cad/SPEC_ISSUES.md 20", "Items the spec does not give (outline points, radii, cradle, horns...)",
 "None", "PKG", "cad: kept in params.json as CAD choices. No spec text contradicts them."),
("cad-21", "cad/SPEC_ISSUES.md 21", "Hub motor mass and wheel diameter", "T(S,'parts[name=hub_motor_left].mass_g')!='260'", "NONE", "Resolved at B (D6): 260 g; diameter waits for gate G0."),
("cad-22", "cad/SPEC_ISSUES.md 22", "Small servo shaft offset not modelled", "None", "PKG", "cad: CAD choice; revisit when real XL330 drawings are in hand."),
("cad-B1", "cad/SPEC_ISSUES.md B1", "Wade ready-stance heights agree", "False", "NONE", "No conflict reported."),
("cad-B2", "cad/SPEC_ISSUES.md B2", "Wade walking-carriage heights 406/392 cannot be checked: 'neck lowered' undefined",
 "'recompute at APPLY.md step 2' in T(S,'undercarriages.wade.envelope_with_duck_mm.basis')", "SPEC",
 "Basis text marks 406/392 as unconfirmed revision A estimates that nothing depends on; the walking neck pose is an open question for the mechanical designer (then cad measures it)."),
("cad-B3", "cad/SPEC_ISSUES.md B3", "Some named poses are taller than the sitting envelope (look_down)",
 "T(S,'envelope_mm.notes.height_in_named_poses') is None", "SPEC", "New envelope_mm.notes.height_in_named_poses: clearance uses the tallest named pose measured by cad/expressive.py (no number typed by hand)."),
("cad-B4", "cad/SPEC_ISSUES.md B4", "Wade kit mass: model agrees within 5 g", "False", "NONE", "No conflict; keel plate weighed when cut."),
("cad-B5", "cad/SPEC_ISSUES.md B5", "Revision A Wade mass (2.66 kg, 160 g over, 203 g) still in spec text",
 "'accept 2.66 kg' in T(S,'open_decisions[4]') or '160 g over' in T(S,'audit.still_open[3]') or '203 g' in T(S,'audit.still_open[5]') or 'the kit is 2.66 kg' in T(S,'risks[13].why')", "SPEC",
 "open_decisions[4], risks[13].why -> 2.64 kg; decision_log[13] bracket; still_open 140 g / 196 g; torque_checks keeps 2.66 kg with a stated basis (conservative)."),
("cad-B6", "cad/SPEC_ISSUES.md B6", "Wade hip crosses not drawn", "None", "NONE", "Not a spec issue."),
("cad-E1", "cad/SPEC_ISSUES.md E1", "Front keel screws unreachable (M1)", "T(S,'keel_interface.mechanical.bolt_pattern_mm.positions')=='[[40, 25], [40, -25], [-40, 25], [-40, -25]]'", "REF", "P1 (mechanical lane). Note: P1 changes keel_interface, a hard-limit interface: the lead must approve it."),
("cad-E2", "cad/SPEC_ISSUES.md E2", "H2 free only -20..+22.5 (M2)", "T(S,'joints[name=H2_head_pitch].origin_mm')=='[37, 0, 240]'", "REF", "P2."),
("cad-E3", "cad/SPEC_ISSUES.md E3", "Microphone board against the crown wall (M3)", "T(S,'parts[name=mic_array].bbox_mm')=='[65, 65, 8]'", "REF", "P3."),
("cad-E4", "cad/SPEC_ISSUES.md E4", "Same-link overlaps hidden by the 50 mm3 threshold (M4)", "T(S,'parts[name=fan_and_duct].position_mm')=='[-72, 0, 89]'", "REF", "P4-P7."),
("cad-E5", "cad/SPEC_ISSUES.md E5", "Sitting side tip 21.5, not 22.7 (M11)", "T(S,'stability.side_tip_sitting_deg')=='22.7'", "REF", "P8; make_master_c.py now quotes stability.side_tip_basis so the new basis reaches MASTER_SPEC."),
("cad-E6", "cad/SPEC_ISSUES.md E6", "Fender mass 14 g too low (M7)", "T(S,'parts[name=fender_left].mass_g')=='14'", "REF", "P9."),
("cad-E7", "cad/SPEC_ISSUES.md E7", "Head width across the eyes (M10)", "T(S,'envelope_mm.notes.head_width_across_eye_bezels')=='114'", "REF", "P10. Follow-on text for the mechanical lane: landmarks[10].note still says 'about 114 across the eyes'."),
# ------------------------------------------------------------------------- drawings/SPEC_ISSUES.md
("drw-1", "drawings/SPEC_ISSUES.md 1", "Standing/tall heights vs posed geometry", "T(S,'envelope_mm.notes.height_tall_pose_crest_up')=='332'", "NONE", "Resolved at B (M13)."),
("drw-2", "drawings/SPEC_ISSUES.md 2", "Standing stern clearance differs", "T(S,'parts[name=stern_skeg]') is None", "NONE", "Resolved at B (M20)."),
("drw-3", "drawings/SPEC_ISSUES.md 3", "Wheelbase 160 is the standing figure", "T(S,'stability.wheelbase_sitting_mm') is None", "NONE", "Resolved at B (M25)."),
("drw-4", "drawings/SPEC_ISSUES.md 4", "Camera and depth fields of view missing", "T(S,'sensors[0].fov_deg') is None", "NONE", "Resolved at B (M28); still assumed values."),
("drw-5", "drawings/SPEC_ISSUES.md 5", "Dock section under-defined", "T(S,'dock.profile') is None", "NONE", "Resolved at B (M26); see drw-B1 and docs-19 for leftover text."),
("drw-6", "drawings/SPEC_ISSUES.md 6", "Keel connector pin layout and pitch", "T(S,'keel_interface.connector_layout') is None", "FOUNDER", "Layout added at B (M27) as an addition awaiting approval: open decision 13 (new) gives the date."),
("drw-7", "drawings/SPEC_ISSUES.md 7", "Keel numbers only in prose", "T(S,'keel_interface.mechanical.numbers') is None", "NONE", "Resolved at B (M27)."),
("drw-8", "drawings/SPEC_ISSUES.md 8", "Crest geometry inconsistent", "False", "NONE", "Resolved at B (M9)."),
("drw-9", "drawings/SPEC_ISSUES.md 9", "Hub motor figures", "False", "NONE", "Resolved at B (D6)."),
("drw-10", "drawings/SPEC_ISSUES.md 10", "Input e-fuse scope", "'input e-fuse' in T(S,'parts[name=power_board].role') or 'input e-fuse' in MD", "SPEC", "Marked resolved at B, but the part row and MASTER_SPEC 7.2 still said 'input e-fuse': fixed with P19."),
("drw-11", "drawings/SPEC_ISSUES.md 11", "Six spec rows have no solid (distributed items)", "None", "NONE", "Bookkeeping of a few grams; distributed items have no shape by nature."),
("drw-12", "drawings/SPEC_ISSUES.md 12", "head_cradle and wrist_bracket have no spec row", "T(S,'parts[name=head_cradle]') is None", "NONE", "A few grams inside the 6% contingency; adding rows would move the roll-up (mechanical lane's derive step). Left for the mechanical lane if it wants them."),
("drw-13", "drawings/SPEC_ISSUES.md 13", "Speaker chamber volume", "False", "NONE", "Resolved at B (M4)."),
("drw-14", "drawings/SPEC_ISSUES.md 14", "Camera and mic board do not fit", "False", "REF", "Camera resolved (M6); mic board is P3."),
("drw-B1", "drawings/SPEC_ISSUES.md B1", "Dock contacts 'raised 3 mm on a boss' vs dock.profile 'no boss'", "'on a boss' in T(S,'dock.contacts.on_pad')", "SPEC", "dock.contacts.on_pad and MASTER_SPEC 6.10: contacts stand 3 mm proud of the flat top, no boss."),
("drw-B2", "drawings/SPEC_ISSUES.md B2", "Wade walking-carriage heights are revision A figures", "'recompute at APPLY.md step 2' in T(S,'undercarriages.wade.envelope_with_duck_mm.basis')", "SPEC", "As cad-B2."),
("drw-B3", "drawings/SPEC_ISSUES.md B3", "Wade torque checks use 2.66 kg", "T(S,'undercarriages.wade.torque_checks.design_mass_basis') is None", "SPEC", "Kept on purpose (20 g conservative); new design_mass_basis says so."),
("drw-B4", "drawings/SPEC_ISSUES.md B4", "Crest blade material: CAD TPU 95A vs spec 'Silicone blade'", "'Silicone blade' in T(S,'parts[name=crest_lever_assembly].material')", "DESIGNER",
 "Mechanical designer chooses the blade material (recommend TPU 95A as modelled: it holds its shape at the detents). Then one set op on parts[name=crest_lever_assembly].material."),
("drw-B5", "drawings/SPEC_ISSUES.md B5", "Camera view under the bill: 20 deg (dock text) vs 12 deg (budgets)", "'about 20 degrees' in T(S,'dock.finding')", "SPEC", "dock.finding quotes the budgets.py figure (12 deg), the safer one for docking."),
("drw-B6", "drawings/SPEC_ISSUES.md B6", "Cliff trigger text rounds 48.4/21.8 to 48/22", "None", "NONE", "Rounded expected readings in a sentence; the numeric fields (cliff.expected_floor_distance_mm) are the authority. Dyn lane (P12) may restate per-pose leads."),
("drw-B7", "drawings/SPEC_ISSUES.md B7", "Height looking down 330.6 mm", "T(S,'envelope_mm.notes.height_in_named_poses') is None", "SPEC", "As cad-B3."),
("drw-E1", "drawings/SPEC_ISSUES.md E1", "Head wider across the eyes", "T(S,'envelope_mm.notes.head_width_across_eye_bezels')=='114'", "REF", "P10."),
("drw-E2", "drawings/SPEC_ISSUES.md E2", "Keel dowel slot into window", "None", "PKG", "Fixed in cad and drawings."),
("drw-E3", "drawings/SPEC_ISSUES.md E3", "Sheets change when P1-P9 are decided", "None", "REF", "P1-P9; drawings regenerate with make_all.py."),
# ------------------------------------------------------------------------- sim/SPEC_ISSUES.md
("sim-1", "sim/SPEC_ISSUES.md 1", "H2 axis sign", "T(S,'joints[name=H2_head_pitch].axis')!='[0, -1, 0]'", "NONE", "Resolved at B."),
("sim-2", "sim/SPEC_ISSUES.md 2", "Tall pose at the end of the hip range (no margin at 33 deg)", "T(S,'joints[name=HL_hip_left].poses_deg')!=json.dumps({'seated_float': -10.1, 'stand': 13.5, 'tall': 33.0})", "DESIGNER",
 "Defined at B as hip 33 (resolved), but it sits on the clamp with no margin (also docs-22). Mechanical designer: widen the hip stop to 37 deg if the fender clears, or accept. Not a text change."),
("sim-3", "sim/SPEC_ISSUES.md 3", "Wade hip pitch sign", "False", "NONE", "Resolved at B (D4b)."),
("sim-4", "sim/SPEC_ISSUES.md 4", "Wade right yaw/roll not mirrored", "T(S,'undercarriages.wade.joints[name=hip_yaw_right].range_deg')!='[-40, 25]'", "NONE", "Resolved at B (D4c)."),
("sim-5", "sim/SPEC_ISSUES.md 5", "Wheel motor figures", "False", "NONE", "Resolved at B (D6) for mass; torque waits for gate G0."),
("sim-6", "sim/SPEC_ISSUES.md 6", "Hip static torque formula", "T(S,'torque_checks.hips.static_Nm')=='0.392'", "NONE", "Resolved at B (D3d)."),
("sim-7", "sim/SPEC_ISSUES.md 7", "Knock limit is a torque cap; impact unbounded", "T(S,'safety_limits.knock.impact_force_max_N') is None", "REF", "Resolved at B (D2a/b); reopened by D5 = P15."),
("sim-8", "sim/SPEC_ISSUES.md 8", "Brake rule has no jerk limit", "T(S,'safety_limits.wheels.planned_stop_ramp_s') is None", "REF", "Resolved at B (D3a/b); slope case is D8 = P17."),
("sim-9", "sim/SPEC_ISSUES.md 9", "Figures the simulation had to assume", "None", "NONE", "Stated as estimates in sim/gen_mjcf.py ASSUMED; bench gates replace them."),
("sim-B1", "sim/SPEC_ISSUES.md B1", "Low-friction slope figures come from the same model", "None", "REF", "Superseded by D3 = P13."),
("sim-B2", "sim/SPEC_ISSUES.md B2", "Spinning beside an edge at low friction", "None", "REF", "P18 restates edge figures (dyn lane)."),
("sim-B3", "sim/SPEC_ISSUES.md B3", "Reversing margin has no room", "None", "REF", "P12, P18."),
("sim-R1", "sim/SPEC_ISSUES.md R1 (D1)", "Worst-case edge search missed glancing approaches", "'every approach' in T(S,'safety_limits.cliff.worst_case_basis')", "REF", "P11."),
("sim-R2", "sim/SPEC_ISSUES.md R2 (D2, F1)", "Reversing in the tall pose", "None", "REF", "P12."),
("sim-R3", "sim/SPEC_ISSUES.md R3 (D3)", "Slope first-failure figures too high", "T(S,'safety_limits.slope.first_failure_simulated_deg')=='14.0'", "REF", "P13."),
("sim-R4", "sim/SPEC_ISSUES.md R4 (D4)", "Cliff sensor beam width", "None", "REF", "P14."),
("sim-R5", "sim/SPEC_ISSUES.md R5 (D5)", "Knock on a higher surface", "T(S,'safety_limits.knock.final_approach_mm')=='10'", "REF", "P15."),
("sim-R6", "sim/SPEC_ISSUES.md R6 (D6)", "Slippery desk sloping to an edge", "None", "REF", "P16."),
("sim-R7", "sim/SPEC_ISSUES.md R7 (D7)", "Report text written by hand", "None", "PKG", "sim: fixed in the package."),
("sim-R8", "sim/SPEC_ISSUES.md R8 (D8)", "Brake margin on a slope", "T(S,'stability.brake_margin')=='2.38'", "REF", "P17."),
("sim-R9", "sim/SPEC_ISSUES.md R9 (D9)", "Edge margins measured after settling", "None", "REF", "P18."),
("sim-R10", "sim/SPEC_ISSUES.md R10 (D10)", "Not-comparable rows", "None", "PKG", "sim: fixed in the package."),
# ------------------------------------------------------------------------- docs/SPEC_ISSUES.md
("docs-1", "docs/SPEC_ISSUES.md 1", "Open decisions have no dates or owners", "'Owner: founder' not in T(S,'open_decisions[0]')", "NONE", "Resolved at B (D7e) in spec.json; MASTER_SPEC 17 lacked the dates: rebuilt from spec by make_master_c.py."),
("docs-2", "docs/SPEC_ISSUES.md 2", "Legs in public: two rules conflicted", "'stricter rule holds' not in T(S,'open_decisions[0]') or 'Internal only until' not in MD", "SPEC", "Resolved at B (AF13) in spec; MASTER_SPEC 8.3 film list lacked the 'internal only' sentence: added."),
("docs-3", "docs/SPEC_ISSUES.md 3", "Wheel motor figures", "False", "NONE", "Resolved at B (D6)."),
("docs-4", "docs/SPEC_ISSUES.md 4", "Desk-edge margin at the old speed", "T(S,'safety_limits.wheels.speed_floor_confirmed_m_s')=='0.35'", "NONE", "Resolved at B (D1a-f, AF1)."),
("docs-5", "docs/SPEC_ISSUES.md 5", "Knock force", "T(S,'safety_limits.knock.held_force_max_N') is None", "REF", "Resolved at B; reopened as P15."),
("docs-6", "docs/SPEC_ISSUES.md 6", "Brake margin", "T(S,'stability.brake_margin_quasi_static') is None", "REF", "Resolved at B; slope case is P17."),
("docs-7", "docs/SPEC_ISSUES.md 7", "Gateway running cost missing", "None", "FOUNDER", "Open decision 7 (gateway at launch) already asks; the founder gets quotes before month 4."),
("docs-8", "docs/SPEC_ISSUES.md 8", "Trademark, counsel and workstation costs missing", "None", "FOUNDER", "Counsel/trademark: new open decision 18 (week 1); workstation: open decision 9. Quotes needed."),
("docs-9", "docs/SPEC_ISSUES.md 9", "Model identifiers in spec", "None", "NONE", "Resolved at B (D7f)."),
("docs-10", "docs/SPEC_ISSUES.md 10", "Gulf certification figure inconsistent in brief 05", "None", "NONE", "Inside a research brief, not the spec."),
("docs-11", "docs/SPEC_ISSUES.md 11", "Founders' batch inventory cash", "T(S,'price.founders_batch_inventory_cash_usd') is None", "NONE", "Resolved at B (D7e)."),
("docs-12", "docs/SPEC_ISSUES.md 12", "Contribution at USD 1,399", "T(S,'price.contribution_usd_at_1399') is None", "NONE", "Resolved at B (D7e)."),
("docs-13", "docs/SPEC_ISSUES.md 13", "Day-one list: 90 deg/s turns and waddle", "'90 deg/s' in T(S,'mobility.day_one[1]')", "SPEC", "mobility.day_one[1] now 65 deg/s and reverse 0.05 m/s; waddle moved to mobility.later[4] (deferred)."),
("docs-14", "docs/SPEC_ISSUES.md 14", "Wade 2.66 kg in three texts", "'accept 2.66 kg' in T(S,'open_decisions[4]')", "SPEC", "As cad-B5."),
("docs-15", "docs/SPEC_ISSUES.md 15", "18.7 J in risks[5]", "'18.7 J' in T(S,'risks[5].risk') or '18.7 J' in MD", "SPEC", "risks[5] and MASTER_SPEC 15: 18.4 J (P19)."),
("docs-16", "docs/SPEC_ISSUES.md 16", "Week 7 plans a waddle generator", "'waddle and bank generator' in T(S,'plan.weeks[6].body')", "SPEC", "plan.weeks[6].body: waddle and bank deferred (MASTER already said so)."),
("docs-17", "docs/SPEC_ISSUES.md 17", "Links table head 120 x 98 x 84", "'120 x 98 x 84' in T(S,'links[4].size_mm')", "SPEC", "links[4].size_mm 130 x 98 x 88, plus 40 bill (from the head_shell and bill rows); decision_log[5] bracket."),
("docs-18", "docs/SPEC_ISSUES.md 18", "Demo script and BOM say the blade closes over the camera", "'blade closes' in T(S,'demonstrations[2].script') or 'shutter blade' in T(S,'bom_prototype[13].item')", "SPEC", "Shutter slide wording (P19)."),
("docs-19", "docs/SPEC_ISSUES.md 19", "MASTER_SPEC says 12 degree pad ramp", "'12 degree ramp' in MD", "SPEC", "MASTER_SPEC 6.10: 16 degree ramp (prose only; spec.json already 16)."),
("docs-20", "docs/SPEC_ISSUES.md 20", "New revision B founder decisions have no decide-by dates", "len(json.loads(T(S,'open_decisions')))<13", "FOUNDER",
 "Open decisions 13-16 added with proposed dates (connector layout wk 3, neck/head moves wk 2, skills wk 10, identity memory wk 6). The founder decides each."),
("docs-21", "docs/SPEC_ISSUES.md 21", "Week-2 neck rig has no pass rule", "T(S,'safety_limits.neck_head_keepout.rig_pass_rule') is None", "SPEC", "New neck_head_keepout.rig_pass_rule (the documents' rule: no contact; shrink, never widen)."),
("docs-22", "docs/SPEC_ISSUES.md 22", "Tall pose has no margin", "None", "DESIGNER", "As sim-2."),
("docs-23", "docs/SPEC_ISSUES.md 23", "Wade walking-carriage heights", "'recompute at APPLY.md step 2' in T(S,'undercarriages.wade.envelope_with_duck_mm.basis')", "SPEC", "As cad-B2."),
("docs-24", "docs/SPEC_ISSUES.md 24", "Checker rule note", "None", "NONE", "Traceability note, not a spec issue."),
("docs-25", "docs/SPEC_ISSUES.md 25", "Brake margin and tall pose reopened", "None", "REF", "P12, P17."),
("docs-26", "docs/SPEC_ISSUES.md 26", "Edge, knock, slope, side-tip figures contradicted", "None", "REF", "P8, P11-P18."),
("docs-27", "docs/SPEC_ISSUES.md 27", "Head pitch, keel screws, mic board, part positions", "None", "REF", "P1-P7, P9, P10."),
("docs-28", "docs/SPEC_ISSUES.md 28", "Input e-fuse and camera blade wording (F10)", "'input e-fuse' in MD or 'shutter blade' in T(S,'controls_and_ports[1].item')", "SPEC", "P19 (this lane)."),
("docs-29", "docs/SPEC_ISSUES.md 29", "Running-cost reserve covers USD 1.50/month, not 1-3", "'brief 05: USD 1-3 a month)' in T(S,'brain.monthly_cost.our_costs')", "FOUNDER", "P20: the amount is open decision 17 (USD 90 or 180); the spec text now says what USD 90 covers."),
# ------------------------------------------------------------------------- protocol/SPEC_ISSUES.md
("pro-1", "protocol/SPEC_ISSUES.md 1", "Tall hip pose outside the soft range", "T(S,'stability.hip_arm_deg.tall')=='35.0'", "NONE", "Resolved at B (M13)."),
("pro-2", "protocol/SPEC_ISSUES.md 2", "Sit from tall misses the brain-lost deadline", "T(S,'safety_limits.brain_heartbeat.sit_budget_ms') is None", "NONE", "Resolved at B (D3f, D5b); see int-SI-B1 for the start of the 1.5 s."),
("pro-3", "protocol/SPEC_ISSUES.md 3", "H2 sign and axis disagree", "T(S,'joints[name=H2_head_pitch].axis')!='[0, -1, 0]'", "NONE", "Resolved at B."),
("pro-4", "protocol/SPEC_ISSUES.md 4", "Raw joint targets only in development builds vs tools", "T(S,'safety_limits.neck_head_keepout') is None", "FOUNDER", "Resolved at B (D5d, AF2) as a declared loosening; acceptance is new open decision 14."),
("pro-5", "protocol/SPEC_ISSUES.md 5", "Sit-to-stand time only in prose", "T(S,'safety_limits.posture') is None", "NONE", "Resolved at B (D3f)."),
("pro-6", "protocol/SPEC_ISSUES.md 6-8", "Brain-alive line, framing, slow telemetry", "'COBS' not in T(S,'realtime_controller.link_to_brain')", "NONE", "Resolved at B (D5a)."),
("pro-9", "protocol/SPEC_ISSUES.md 9", "Light patterns not named", "None", "NONE", "Resolved at B (D5e)."),
("pro-10", "protocol/SPEC_ISSUES.md 10", "go pace slow has no speed", "'half the cap' not in T(S,'body_tools[name=go].args.pace')", "NONE", "Resolved at B (D5e); rounding is brain R-B1."),
("pro-11", "protocol/SPEC_ISSUES.md 11-16, 19-21", "Thermal slow factor, pick-up figures, no reading, interpolation, idle, battery, stop sense, Wade, hub thermal", "T(S,'safety_limits.servo_temperature_C.slow_factor') is None", "NONE", "Resolved at B (D5c)."),
("pro-17", "protocol/SPEC_ISSUES.md 17", "Knock 'no surface in reach' figure", "T(S,'safety_limits.knock.surface_rule') is None", "REF", "Resolved at B (D2c); the wording is read two ways (brain R-B7 vs protocol C12): P15's owner should say 'floor confirmed for 150 mm ahead of the bow'."),
("pro-18", "protocol/SPEC_ISSUES.md 18", "Identity layout not given", "None", "FOUNDER", "See pro-B7."),
("pro-22", "protocol/SPEC_ISSUES.md 22", "Nuisance sits from heartbeat jitter", "T(S,'safety_limits.brain_heartbeat.jitter_rule') is None", "NONE", "Resolved at B (D5b); measured at gate M1."),
("pro-B1", "protocol/SPEC_ISSUES.md B-1", "Two different knock lifts (pose text N2 15 deg vs safety rule)", "'N2 lifts 15 degrees' in T(S,'expressive_poses_deg.knock.what')", "SPEC",
 "Pose text follows safety_limits.knock.profile (N1 lifts, N2 holds). Protocol 2.0 already does this: wire unchanged."),
("pro-B2", "protocol/SPEC_ISSUES.md B-2", "Which stops are emergency stops", "T(S,'safety_limits.wheels.stop_kinds') is None", "SPEC", "New safety_limits.wheels.stop_kinds copies protocol 2.0 section 8.1. Wire unchanged."),
("pro-B3", "protocol/SPEC_ISSUES.md B-3", "How knock contact is detected", "None", "REF", "P15 (press ends on measured contact)."),
("pro-B4", "protocol/SPEC_ISSUES.md B-4", "Final 10 mm given as tip distance", "None", "REF", "P15 (final approach 10 -> 25 mm); protocol recomputes its angle."),
("pro-B5", "protocol/SPEC_ISSUES.md B-5", "Slope rule has no clearing time", "T(S,'safety_limits.slope.measurement') is None", "SPEC", "New safety_limits.slope.measurement: clears after 0.5 s under 6 deg (as protocol R24)."),
("pro-B6", "protocol/SPEC_ISSUES.md B-6", "Slope measured from a torso that pitches with the pose", "T(S,'safety_limits.slope.measurement') is None", "SPEC", "Same key: attitude error from the commanded pose pitch (as protocol R24)."),
("pro-B7", "protocol/SPEC_ISSUES.md B-7", "Identity layout only a proposal; record format open", "'CRC-16 layout must change' in T(S,'realtime_controller.identity_chip_layout_proposed')", "FOUNDER",
 "New open decision 16 (approve layout, fix records; week 6). Stale 'firmware must change to CRC-32' sentence removed (firmware already reads CRC-32). HELLO_ACK fields unchanged: wire unchanged."),
("pro-B8", "protocol/SPEC_ISSUES.md B-8", "Floor confirmation zones not named", "None", "PKG", "firmware: zones follow the depth sensor's geometry and mounting (P6 moves the sensor)."),
("pro-B9", "protocol/SPEC_ISSUES.md B-9..B-11, B-13", "Return path, emergency-stop duration, mixed cliff readings, envelope integers", "None", "NONE", "Settled in protocol 2.0 text; spec rules are not contradicted."),
("pro-B12", "protocol/SPEC_ISSUES.md B-12", "Knock torque cap per mille", "None", "REF", "P15 changes the cap (0.48 -> 0.40 N-m); protocol recomputes per mille."),
("pro-rul", "protocol/CHANGES_REVB.md B26 (rulings I-1..I-8)", "Binding rulings on integration questions", "None", "NONE", "Protocol text; the spec sit budget already counts the 200 ms of I-2. No spec contradiction found."),
# ------------------------------------------------------------------------- firmware/SPEC_ISSUES.md
("fw-1", "firmware/SPEC_ISSUES.md 1, 2, 5, 6", "Pin map, charger power-good, wheel-load bit, stop sense", "T(S,'realtime_controller.pin_map_rp2350_proposed') is None or 'power-good' not in MD", "SPEC", "Resolved at B (D5a, D5f) in spec.json; MASTER_SPEC 7.2 block diagram lacked power-good and bit 3: rebuilt from spec."),
("fw-3", "firmware/SPEC_ISSUES.md 3", "VL6180X private register settings", "None", "PKG", "firmware: vendor init settings."),
("fw-4", "firmware/SPEC_ISSUES.md 4", "Identity memory byte layout (CRC)", "'CRC-16 layout must change' in T(S,'realtime_controller.identity_chip_layout_proposed')", "SPEC", "Stale sentence fixed (see pro-B7)."),
("fw-7", "firmware/SPEC_ISSUES.md 7", "Hub motor protocol unverified", "None", "PKG", "firmware: bench gate G0."),
("fw-8", "firmware/SPEC_ISSUES.md 8", "Hub motor torque", "None", "NONE", "Resolved at B (D6); braking needs the bench."),
("fw-9", "firmware/SPEC_ISSUES.md 9", "Depth sensor driver missing", "None", "PKG", "firmware: without it the floor is never confirmed and the cap stays 0.20 m/s (safe)."),
("fw-10", "firmware/SPEC_ISSUES.md 10", "Wheel compensation during sit and stand", "None", "PKG", "firmware + bench; protocol I-3 rules it is not odometry."),
("fw-11", "firmware/SPEC_ISSUES.md 11", "Steady gaze stage 1", "None", "PKG", "firmware: stage 1, marked for the bench."),
("fw-12", "firmware/SPEC_ISSUES.md 12", "Waddle and bank have no message", "'protocol 1.0 and are deferred' in T(S,'realtime_controller.protocol_decisions[12]')", "SPEC", "Text says 'protocol 1.0 or 2.0'; day-one list fixed (docs-13)."),
("fw-13", "firmware/SPEC_ISSUES.md 13", "PROTOCOL.md 12 transitions wording", "None", "PKG", "protocol: wording."),
("fw-14", "firmware/SPEC_ISSUES.md 14-15", "Reflex-sit timing; hips at thermal SLOW", "None", "NONE", "Resolved at B (D3f, D5b)."),
("fw-B1", "firmware/SPEC_ISSUES.md B-1", "Frame age measured from what", "None", "PKG", "protocol: say 'from capture time'."),
("fw-B2", "firmware/SPEC_ISSUES.md B-2", "Floor tolerance '10 mm or 3%' read as either-or", "'within 10 mm or 3%' in T(S,'safety_limits.wheels.floor_confirmation.rule')", "SPEC",
 "floor_confirmation.rule: 'the smaller of 10 mm and 3%'. limits.json fields unchanged: wire unchanged; PROTOCOL.md 8.5 wording should follow."),
("fw-B3", "firmware/SPEC_ISSUES.md B-3, B-4", "When a planned stop reports MOTION_END; which stops ramp", "T(S,'safety_limits.wheels.stop_kinds') is None", "SPEC", "As pro-B2."),
("fw-B5", "firmware/SPEC_ISSUES.md B-5", "DEV_HIP_MOVE on a slope", "T(S,'safety_limits.slope.measurement') is None", "SPEC",
 "slope.measurement: SLOPE blocks any hip raise including development hip moves. Protocol 2.0's inhibit table must add SLOPE to DEV_HIP_MOVE (behaviour, no frame change)."),
("fw-B6", "firmware/SPEC_ISSUES.md B-6..B-14", "DOCKED with preen, NO_FLOOR b, interrupted tuck, envelope end points, servo grace, host knock contact, reflex mask, settle stop", "None", "PKG", "firmware/protocol; B-11 (50 ms servo answer at power-up) must be confirmed on the bench."),
("fw-B15", "firmware/SPEC_ISSUES.md B-15", "Brain-lost margin 95-105 ms", "T(S,'safety_limits.brain_heartbeat.deadline_basis') is None", "SPEC", "As int-SI-B1."),
# ------------------------------------------------------------------------- brain
("br-A", "brain/SPEC_ISSUES.md A1-A13", "Protocol behaviour points (LEASE after HELLO, MOTION_END distances, travel cap, clamp bits, event order, counters, HALT on wheels, slowing on cap fall, host jumper, rails off, settle, thermal slow, heartbeat)", "None", "PKG",
 "protocol/brain: settled by protocol 2.0 or open in PROTOCOL.md; the spec's floor-loss rule (brake rate) is stated in stop_kinds."),
("br-B", "brain/SPEC_ISSUES.md B14-B23, B25-B26", "Tool defaults, go pace, go seated, light names, play format, express map, guests, spend cap, hooks", "T(S,'body_tools_defaults') is None", "NONE", "Resolved at B (D5e, D7d)."),
("br-B24", "brain/SPEC_ISSUES.md B24", "SDK schema checks ranges", "None", "PKG", "brain: ranges in descriptions (body_tools_defaults.schema_note exists)."),
("br-D", "brain/SPEC_ISSUES.md D1-D13", "Application layer points", "None", "PKG", "brain/persona (D12 output style is persona's); D1, D3, D4, D6-D9, D11 resolved at B."),
("br-RB1", "brain/SPEC_ISSUES.md R-B1", "Slow yaw 32 not 32.5 deg/s", "None", "NONE", "Wire carries whole deg/s; rounding down is the slower reading. No spec text needed."),
("br-RB2", "brain/SPEC_ISSUES.md R-B2", "Slow pace fixed at move start", "None", "PKG", "brain: the spine's caps still hold; product choice inside the brain."),
("br-RB3", "brain/SPEC_ISSUES.md R-B3", "WHEEL_MOVE ends DONE when wheels slip", "None", "PKG", "brain (STUCK thresholds)."),
("br-RB4", "brain/SPEC_ISSUES.md R-B4..R-B8", "TUCK mask, head speed per joint, look clip, knock surface, firmware deviations", "None", "NONE", "Consistent with the spec at B (look limits say the tool clamps; head speed 20% per joint)."),
("br-FF1", "brain/FIRMWARE_FINDINGS.md F-1", "Opposite turn flips wheel speed in one tick", "None", "PKG", "firmware: fixed (cpp-4)."),
# ------------------------------------------------------------------------- integration
("int-SI-B1", "integration/SPEC_ISSUES.md SI-B1", "Where the 1.5 s brain-lost deadline starts", "T(S,'safety_limits.brain_heartbeat.deadline_basis') is None", "SPEC",
 "New brain_heartbeat.deadline_basis: from the last heartbeat; 100 + 1283 = 1383 ms of 1500. Wire unchanged."),
("int-SI-B2", "integration/SPEC_ISSUES.md SI-B2", "look argument ranges wider than the envelope", "'clamps to the envelope' not in T(S,'body_tools[name=look].limits')", "NONE", "The look limits text already says the tool clamps to the envelope and says so; the arg ranges are what the tool accepts."),
("int-I1", "integration/PROTOCOL_ISSUES.md I-1..I-8", "Eight protocol readings", "None", "NONE", "Decided in protocol 2.0 section 19."),
("int-I9", "integration/PROTOCOL_ISSUES.md I-9..I-11", "Superseded wheel motion, STATE wheel speed tick, SIM_INPUT tick", "None", "PKG", "protocol: open, protocol wording; no spec rule involved."),
("int-T", "integration/PROTOCOL_ISSUES.md T-1, T-2", "Timing differences inside the protocol", "None", "NONE", "Not protocol issues."),
# ------------------------------------------------------------------------- persona
("per-A1", "persona/SPEC_ISSUES.md A1-A6, A9", "Spend cap, joy wag, express map, listening speed, joy bounce, Arabic gender, motor figures", "'3 Hz' not in T(S,'expression[6].posture')", "NONE", "Resolved at B (D7a-D7d, D6)."),
("per-A7", "persona/SPEC_ISSUES.md A7", "Six skills in spec, twelve shipped", "None", "FOUNDER", "brain.skills says the founder decides; new open decision 15 dates it."),
("per-A8", "persona/SPEC_ISSUES.md A8", "Tuck angles provisional", "None", "REF", "Mechanical lane changes tuck N1 (-40 -> -38); confirmed on the neck rig."),
("per-B", "persona/SPEC_ISSUES.md B1-B8", "Brain interface points", "None", "PKG", "brain/persona."),
# ------------------------------------------------------------------------- review
("P1-P10", "review/body/SPEC_CHANGES_PROPOSED.md P1-P10", "Mechanical proposals", "None", "REF", "Mechanical lane (proposals/mech.patch.json, 49 ops). The text patch composes after it."),
("P11-P18", "review/body/SPEC_CHANGES_PROPOSED.md P11-P18", "Motion-safety proposals", "None", "REF", "Dynamics lane."),
("P19", "review/body/SPEC_CHANGES_PROPOSED.md P19", "Revision A leftovers: e-fuse, camera blade, 18.7 J", "'input e-fuse' in MD", "SPEC", "Adopted in full (spec ops + MASTER edits)."),
("P20", "review/body/SPEC_CHANGES_PROPOSED.md P20", "Five-year reserve USD 90 vs USD 1-3 a month", "None", "FOUNDER", "Open decision 17; text states the USD 1.50 coverage meanwhile."),
("F10-1", "review/body/F-findings.md F10.1", "Input e-fuse in MASTER and parts", "'input e-fuse' in T(S,'parts[name=power_board].role')", "SPEC", "P19."),
("F10-2", "review/body/F-findings.md F10.2", "Camera 'blade' wording", "'shutter blade' in T(S,'controls_and_ports[1].item') or 'camera blade' in MD", "SPEC", "P19."),
("F10-3", "review/body/F-findings.md F10.3", "18.7 J in MASTER risk table", "'18.7 J' in MD", "SPEC", "P19 (verdict: duplicate of docs 15)."),
("F10-4", "review/body/F-findings.md F10.4", "Contingency 2,360 x 1.06 = 2,501.6 vs 2,505 g", "None", "NONE", "Refuted by the verifier: budgets.py allows rounding up by 10 g."),
("F11", "review/body/F-findings.md F11", "Counsel budget dated after the counsel work", "len(json.loads(T(S,'open_decisions')))<18", "FOUNDER", "New open decision 18: counsel and trademark budget by week 1."),
# ------------------------------------------------------------------------- audit
("AUD-MF1", "design/rev-b/AUDIT.md MF1", "Tail swing at 90 deg/s", "float(T(S,'safety_limits.wheels.yaw_rate_deg_s'))>65", "NONE", "Resolved at B (AF1)."),
("AUD-MF2", "design/rev-b/AUDIT.md MF2", "Joint targets in normal builds", "T(S,'safety_limits.neck_head_keepout') is None", "FOUNDER", "Resolved at B (AF2) as a declared loosening; open decision 14."),
("AUD-MF3", "design/rev-b/AUDIT.md MF3", "Keel interface CRC-16", "'CRC-32' not in T(S,'keel_interface.identity_chip.contents')", "NONE", "Resolved at B (AF3)."),
("AUD-s4", "design/rev-b/AUDIT.md section 4", "Stale values: stop distances, KE, risks[12], +/-45 pitch, Wade heights, privacy crest", "'+/-45 degrees of pitch' in MD", "NONE", "Resolved at B (AF1b, AF1c, AF6, AF7, AF9, AF8) except Wade walking heights (cad-B2)."),
("AUD-s4b", "design/rev-b/AUDIT.md section 4", "Sit budget leaves out the 100 ms detection", "T(S,'safety_limits.brain_heartbeat.deadline_basis') is None", "SPEC", "As int-SI-B1."),
("AUD-sf", "design/rev-b/AUDIT.md should-fix", "Slope basis, reverse margin, head minimums, APPLY, missed SPEC_ISSUES, glide_tub", "None", "REF", "Resolved at B (AF4-AF13); slope and reverse reopened as P13, P12, P18."),
("AUD-open", "design/rev-b/CHANGES.md 'Still not done after the audit'", "Hardware unmeasured, envelope sampled, neck map WARN, APPLY steps untried", "None", "NONE", "Not text issues; bench and package work."),
# ------------------------------------------------------------------------- found by this lane
("TXT-1", "this lane: stale.py (spec.revA -> spec diff)", "MASTER_SPEC side-view sketch shows revision A heights 300 / 286", "'300 |                    /  crest (up)' in MD", "SPEC", "Sketch labels 309 / 290 (from envelope_mm)."),
("TXT-2", "this lane: specmd.py (spec vs MASTER)", "MASTER_SPEC 17 open decisions lack decide-by dates and the legs precedence", "'[Decide by' not in MD", "SPEC", "Section 17 rebuilt from spec.open_decisions by make_master_c.py."),
("TXT-3", "this lane: specmd.py", "MASTER_SPEC 'Still open after the audit' list differs from spec.audit.still_open", "'At 0.35 m/s the bow cliff sensors alone cannot stop the robot at an edge (simulated' in MD", "SPEC", "List rebuilt from spec."),
("TXT-4", "this lane: specmd.py", "MASTER_SPEC lacks the revision B fail-closed hook sentence and the six-more-skills sentence", "'deny on any error themselves' not in MD", "SPEC", "Added to MASTER_SPEC 10.3 and 10.5."),
("TXT-5", "this lane: specmd.py", "Spec day-one/later lists and week 7 disagree with MASTER_SPEC 8.2 and 14", "'waddle and bank generator' in T(S,'plan.weeks[6].body') or '5 degree slopes (stops' not in T(S,'mobility.day_one[2]')", "SPEC", "Spec brought to MASTER's revision B wording."),
("TXT-6", "this lane: stale.py", "Decision log reason says head lengthened to 120 mm", "'120 mm (' not in T(S,'decision_log[5].why')", "SPEC", "Bracket '(130 mm since revision B)'; history kept."),
("TXT-7", "this lane: specmd.py", "MASTER side-tip basis is a paraphrase that would not follow P8", "'Support is taken at the contact centres with the tail wheel as a point' in MD", "SPEC", "make_master_c.py quotes stability.side_tip_basis."),
]

CATS = ["SPEC", "FOUNDER", "DESIGNER", "PKG", "REF", "NONE"]


def evaluate(S, MD):
    out = {}
    for r in ROWS:
        ex = r[3]
        out[r[0]] = None if ex == "None" else bool(eval(ex, {"T": T, "S": S, "MD": MD, "json": json}))
    return out


def main(a):
    mdout = a[a.index("--md") + 1] if "--md" in a else None
    jout = a[a.index("--json") + 1] if "--json" in a else None
    pos = [x for x in a if not x.startswith("--") and x not in (mdout, jout)]
    S = json.load(open(pos[0])); MD = open(pos[1], encoding="utf-8").read()
    before = evaluate(S, MD)
    after = None
    if len(pos) >= 4:
        after = evaluate(json.load(open(pos[2])), open(pos[3], encoding="utf-8").read())
    ids = [r[0] for r in ROWS]
    assert len(ids) == len(set(ids)), "duplicate ids"
    cnt = {c: sum(1 for r in ROWS if r[4] == c) for c in CATS}
    open_b = sum(1 for r in ROWS if before[r[0]] is True)
    spec_open = [r[0] for r in ROWS if r[4] == "SPEC" and before[r[0]] is not True]
    bad_after = [r[0] for r in ROWS if r[4] == "SPEC" and after is not None and after[r[0]] is not False]
    print("rows %d; checkable %d; open at B (check True) %d; not checkable %d" % (len(ROWS), sum(v is not None for v in before.values()), open_b, sum(v is None for v in before.values())))
    print("categories " + ", ".join("%s %d" % (c, cnt[c]) for c in CATS))
    print("SPEC rows whose check was not True at B: %s" % (spec_open or "none"))
    if after is not None:
        print("SPEC rows still True after the patch: %s" % (bad_after or "none"))
    if mdout:
        L = ["| Id | Source | Issue | Open at B (computed) | Decision | What |", "|---|---|---|---|---|---|"]
        for r in ROWS:
            b = before[r[0]]
            st = "n/a (not spec text)" if b is None else ("yes" if b else "no")
            if after is not None and r[4] == "SPEC":
                st += "; after patch: %s" % ("closed" if after[r[0]] is False else "STILL OPEN")
            L.append("| %s | %s | %s | %s | %s | %s |" % (r[0], r[1], r[2].replace("|", "/"), st, r[4], r[5].replace("|", "/")))
        open(mdout, "w", encoding="utf-8").write("\n".join(L) + "\n")
    if jout:
        json.dump({"rows": [dict(zip(("id", "source", "issue", "check", "category", "decision"), r), open_at_B=before[r[0]],
                                 after=(after or {}).get(r[0])) for r in ROWS], "counts": cnt, "open_at_B": open_b}, open(jout, "w"), indent=1)
    return 1 if bad_after else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
