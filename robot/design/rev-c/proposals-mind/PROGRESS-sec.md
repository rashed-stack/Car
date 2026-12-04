# PROGRESS - lane sec (permissions, privacy, security)

Private folder: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc-mind/sec
Base: /home/user/Car/robot/design/rev-c/spec.json copied as base.spec.json,
sha256 3369e292f3bd02ebb4fcb75a377e745d8fb6d0562f3d909301f8238f9d98a989

## Steps (all done)
- [x] 1. Read S-findings, S-verdicts, SPEC_CHANGES_PROPOSED; copied the base spec.
- [x] 2. Read rev-c CHANGES, FOUNDER_DECISIONS_REVC, MECH/DYN/TEXT (headings plus lane-relevant greps), FIXES-*, SPEC_ISSUES; spec paths located. Private copy of brain/persona/protocol in <private>/robot; the leftover-fix brain (Q25 house_class, the other team's private copy) copied read-only to <private>/leftbrain.
- [x] 3. Evidence probes run on the private copy. Outputs in proposals-mind/evidence-sec/:
  - house_official.txt, house_leftfix.txt (Q25)
  - lane_probe.txt (Q26, Q17, Q15, Q31, Q13)
  - pytest_lane.txt (64 passed)
  - q14_pace.txt, q25_rule.txt, q27_pairing.txt, q28_inventory.txt, q20_banned.txt
- [x] 4. sec.patch.json: 41 ops (22 set, 19 add), built by evidence-sec/build_patch.py. apply_patch --check OK. budgets.py on the patched spec: PASS, 4 warnings, unchanged from the base.
- [x] 5. SEC.md, sec_master_spec_edits.md and sec_founder.md written.

Spend: USD 0.00. No background processes left.
NOTE: the controls_and_ports item name "USB-C port (charge and service)" is read by cad/risha_cad/body.py: do not rename it.
