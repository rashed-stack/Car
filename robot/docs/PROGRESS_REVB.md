# Revision B progress (docs, APPLY.md step 9)

Steps: 1 scripts + check_docs PASS; 2 read-through of every document; 3 FOUNDER_DECISIONS; 4 BUILD_GUIDE; 5 SAFETY_AND_COMPLIANCE; 6 STATUS.md; 7 SPEC_ISSUES, README, VERIFICATION.

- [ ] 1
- Read: APPLY step 9, CHANGES (all parts), AUDIT section 5 (docs 2, 7, 8, 10 missed), all docs.
- First run of check_docs.py on rev B spec: FAIL (2 key mismatches: PRD design mass, SAFETY brake-margin label; four figure fails, all the revision A design mass). The broad scan misses most stale speeds and heights; manual pass needed.
- Spec self-conflicts noted for SPEC_ISSUES: mobility.day_one "turn ... up to 90 deg/s" vs yaw cap 65; open_decisions[4] "accept 2.66 kg" vs Wade design 2640 g; plan week 7 "waddle and bank generator" vs D7g deferred; MASTER_SPEC head table "120 x 98 x 84" vs 130 x 98 x 88.
- [x] check_docs.py rules updated (brake-margin 2.5 -> spec fields; 20 g derived entry removed; 1,399 contribution from spec; 10 new rev B key checks). gen_risks.py notes and spec-text corrections; bom.py long-lead text (camera split module, silicone cap, 260 g). BUSINESS, COMPETITIVE, ANTHROPIC_QUESTIONS, GLOSSARY, WEEK_12_FILM edited.
- [x] Step 3 FOUNDER_DECISIONS.md rewritten (18 decisions, spec numbering 1-12, new 13-18).
- [x] PRD.md, SAFETY_AND_COMPLIANCE.md (step 5: limits table, evidence table, 10 assumptions) updated. Next: BUILD_GUIDE (step 4), WIRING, SPEC_ISSUES, STATUS, README, VERIFICATION.
- [x] Step 4 BUILD_GUIDE (head/neck assembly, first-motion checks, section 6.1 bench tests, tools); WIRING (e-fuse, power-good, link, cliff sensors, connector layout, CRC-32, stop sense) done.
- [x] SPEC_ISSUES.md: entries 1-12 marked with CHANGES rows; Revision B entries 13-24. check_docs PASS (550 figures, 79 key figures, 0 mismatches).
- [x] Step 2 read-through done (COMPETITIVE, ANTHROPIC_QUESTIONS heights; GLOSSARY terms added). Next: STATUS.md, README, VERIFICATION.
- [x] Step 6 STATUS.md written.
- [x] Step 7 README.md and VERIFICATION.md rewritten for revision B. Final: bom.py OK, gen_risks.py 19 risks, check_docs.py PASS (573 figures, 90 labelled, 0 mismatches); negative test 11 of 11 caught.
Done. If resumed: re-run the three scripts after any spec change; when protocol/firmware/brain/persona/integration finish revision B, refresh their rows in STATUS.md.
