#!/usr/bin/env python3
"""Build ledger.tsv (findings and open notes, with end states) and ids.tsv (every id-like token in the two
check reports, with its scheme and where it is accounted for).
Run: python3 -I OPEN-ITEMS-build_ledger.py <design/rev-c dir or its apply dir> <out dir>   (both forms work; K06 fix, 2026-12-18)
The ledger kept in the repository, OPEN-ITEMS-ledger.tsv, is the ledger.tsv this script writes.
Reads only CHECK-MIND.md and CHECK-BODY.md in <apply dir>; writes only into <out dir>."""
import re, sys, collections
from pathlib import Path

if len(sys.argv) != 3:
    sys.exit("usage: build_ledger.py <design/rev-c dir or design/rev-c/apply dir> <out dir>")
APPLY = Path(sys.argv[1]); OUT = Path(sys.argv[2])
if not (APPLY/"CHECK-MIND.md").is_file() and (APPLY/"apply"/"CHECK-MIND.md").is_file():
    APPLY = APPLY/"apply"          # given design/rev-c: the reports are in its apply/ folder
for _f in ("CHECK-MIND.md","CHECK-BODY.md"):
    if not (APPLY/_f).is_file():   # check before writing anything, so a wrong folder leaves no half-written output
        sys.exit(f"build_ledger.py: {_f} not found in {APPLY} (give design/rev-c or design/rev-c/apply)")
CM, CB = "apply/CHECK-MIND.md", "apply/CHECK-BODY.md"

# End states: fixed-confirmed | fixed-unconfirmed | accepted | deferred | none
# Columns: id, kind, severity (as first given), source, end_state, end_state_recorded_in, closing / note
R = []
def row(*a): R.append(a)

# ---- CHECK-MIND findings ----
m = [
 ("M1","minor",242,"fixed-confirmed",CM+":381 (Re-check, round 1)","ctest for WHEEL_MOVE settle"),
 ("M2","minor",247,"fixed-confirmed",CM+":382 (Re-check, round 1)","brain tests for V01/V11/V13 + diff scenario"),
 ("M3","minor",252,"fixed-confirmed",CM+":383 (Re-check, round 1)","follow-up M102"),
 ("M4","minor",255,"fixed-confirmed",CM+":384 (Re-check, round 1)","follow-up M104"),
 ("M5","minor",259,"fixed-confirmed",CM+":385 (Re-check, round 1)","SPEC_ISSUES C-13"),
 ("M6","minor",262,"fixed-confirmed",CM+":386 (Re-check, round 1)","later M407/M503"),
 ("M7","nit",266,"fixed-confirmed",CM+":387 (Re-check, round 1)","follow-up M101"),
 ("M8","nit",269,"fixed-confirmed",CM+":388 (Re-check, round 1)",""),
 ("M101","nit",431,"fixed-confirmed",CM+":586 (Re-check, round 2)",""),
 ("M102","minor",435,"fixed-confirmed",CM+":587 (Re-check, round 2)","variant M204; SPEC_ISSUES C-14"),
 ("M103","minor",440,"fixed-confirmed",CM+":588 (Re-check, round 2)","branch M202; no differential scenario added (see M103-NODIFF)"),
 ("M104","minor",445,"fixed-confirmed",CM+":589 (Re-check, round 2)","SPEC_ISSUES RC-11"),
 ("M201","minor",634,"fixed-confirmed",CM+":788 (Re-check, round 3)","same fault in memory files: M301; SPEC_ISSUES RC-13"),
 ("M202","minor",635,"fixed-confirmed",CM+":789 (Re-check, round 3)",""),
 ("M203","minor",636,"fixed-confirmed",CM+":790 (Re-check, round 3)","stdio side: M303"),
 ("M204","nit",637,"fixed-confirmed",CM+":791 (Re-check, round 3)","observer details: M304"),
 ("M301","minor",849,"fixed-confirmed",CM+":1008 (Re-check, round 4)",""),
 ("M302","nit",850,"fixed-confirmed",CM+":1245 (Re-check of the closing fixes, round 1, via M402)","half closed at 1010; rest M402"),
 ("M303","nit",851,"fixed-confirmed",CM+":1245 (Re-check of the closing fixes, round 1, via M402)","mostly closed at 1011; rest M402"),
 ("M304","nit",852,"fixed-confirmed",CM+":1248 (Re-check of the closing fixes, round 1, via M405)","S10/S13 branch accepted: see S10-S13"),
 ("M401","minor",1104,"fixed-confirmed",CM+":1244 (Re-check of the closing fixes, round 1)","follow-up M501"),
 ("M402","nit",1105,"fixed-confirmed",CM+":1245 (Re-check of the closing fixes, round 1)",""),
 ("M403","nit",1106,"fixed-confirmed",CM+":1246 (Re-check of the closing fixes, round 1)",""),
 ("M404","nit",1107,"fixed-confirmed",CM+":1247 (Re-check of the closing fixes, round 1)",""),
 ("M405","nit",1108,"fixed-confirmed",CM+":1248 (Re-check of the closing fixes, round 1)",""),
 ("M406","nit",1109,"fixed-confirmed",CM+":1249 (Re-check of the closing fixes, round 1)","test gap Z09 -> M502"),
 ("M407","nit (not new)",1110,"accepted",CM+":1160 (stated, nothing to change); 1250 (re-check: still true, wider -> M503)","owner question 5MS-OWNERS"),
 ("M501","nit",1313,"fixed-confirmed",CM+":1442 (Re-check, last round)","residual: RESIDUAL-OLD-PIECE"),
 ("M502","nit",1314,"fixed-confirmed",CM+":1446 (Re-check, last round)",""),
 ("M503","nit (not new)",1315,"fixed-confirmed",CM+":1447 (Re-check, last round)","guide text fixed; the measuring question stays: 5MS-OWNERS"),
 ("M504","nit (outside lane)",1316,"fixed-confirmed",CB+":451 (fix); "+CB+":586 (Re-check, last round, numbers matched)","count later moved again: M701"),
 ("M601","nit",1519,"deferred",CM+":1561 (deferred); 1646 (deferral accepted by Re-check of the last fix round)","code fix in policy._atomic_write + test; re-makes brain bundle and every text quoting its count/hash. Verified 2026-12-17: still present"),
 ("M602","minor (older than round 5)",1520,"fixed-confirmed",CM+":1643 (Re-check of the last fix round)","residual cases: M602-RESIDUAL"),
 ("M603","nit",1521,"fixed-confirmed",CM+":1645 (Re-check of the last fix round)",""),
 ("M701","minor (texts only)",1699,"fixed-confirmed",CM+":1711 (M701 after the seal); "+CB+":833, 885-892 (Re-check of the seal)","fixed by the seal (CHECK-BODY 790-791); confirmed by the independent seal re-check, verdict ready"),
]
for i,s,l,e,w,n in m: row(i,"finding",s,f"{CM}:{l}",e,w,n)

# ---- CHECK-MIND items without an M number ----
row("HB-HELPER","open note","not graded",CM+":310,328","fixed-confirmed",CM+":907 (fix, round 4); 1014 (Re-check, round 4)","heartbeat helper link drop; cause found; test gap M403")
row("T1b","open note","not graded",CM+":676,732","fixed-confirmed",CM+":903 (rule, round 4); 1009 (Re-check, round 4)","the rule later caused M602 (fixed)")
row("SMOKE-TIMING","open note","not graded",CM+":715,734","accepted",CM+":910 (unchanged, named in guide); apply/LANDING.md 'Known timing misses' table","host smoke test one tick 237.6 ms late under load")
row("SAME-CLASS","open note","not graded",CM+":875 (item b), 902","fixed-confirmed",CM+":1013 (Re-check, round 4)","files written while running; follow-up M401")
row("SAME-CLASS-REPORTED","open note","not graded",CM+":902","accepted",CM+":902; apply/brain/REPORT.md:444","persona prompt copy, spend, approvals, owner table: reported, not changed (safe side)")
row("HOME-CONTROL-TEXT","open note","not graded",CM+":908","fixed-confirmed",CM+":1015 (Re-check, round 4)","")
row("CROSSCHECK-TEXT","open note","not graded",CM+":909","fixed-confirmed",CM+":1016 (Re-check, round 4)","old phrase kept in integration/VERIFICATION.md 0.1 as a dated record")
row("S10-S13","mutation survivors","nit",CM+":811-814","accepted",CM+":953 (unreachable), 1012 (re-check agrees); apply/LANDING.md 'What stays open'","edge observer branch no input reaches; moves nothing")
row("N02-R1","mutation survivor","not graded",CM+":403","accepted",CM+":403 (harmless by construction)","")
row("M103-NODIFF","open note","not graded",CM+":533","accepted",CM+":533; apply/brain/REPORT.md:342","no new differential scenario; unit tests catch each layer")
row("SPEND-JSON","observation","not a finding",CM+":1038-1041","accepted",CM+":1041 ('Not a finding')","damaged spend file = cap reached (safe side)")
row("HELDOUT-R9-SEARCH","incident","not graded",CM+":955-957","accepted",CM+":955-957 (output filtered, nothing opened or used)","one early text search in round 4 passed through the unseen set's folder")
row("FORGET-PROBE","open note","not graded",CM+":1196","accepted",CM+":1244 (re-check: clean after tidy)","old probe prints leftovers by design")
row("PID-REUSE-60S","open note","not graded",CM+":1200","accepted",CM+":1200 ('Stated, not changed'); not re-checked","leftover waits up to a day if its process id is reused within 60 s")
row("OWNER-NOTICES","open note","not graded",CM+":1202, 1356","accepted",CM+":1356 (decision); 1444 (Re-check, last round: decision right)","torn notice line kept on purpose")
row("NOTADIR","observation","not a finding",CM+":1318","accepted",CM+":1318 ('Seen, not a finding')","stray plain file with a skill's name -> NotADirectoryError")
row("RESIDUAL-OLD-PIECE","open note","not graded",CM+":1395","accepted",CM+":1445 (Re-check, last round: decision right); apply/brain/REPORT.md:593","piece cut by an older brain kept, looks like an owner's line")
row("M602-RESIDUAL","open note","not graded",CM+":1600","accepted",CM+":1644 (Re-check of the last fix round: as stated); apply/brain/REPORT.md:631","Latin-1 last letter without line end deleted; UTF-16 lines kept but not findable")
row("5MS-OWNERS","owner decision","not graded",CM+":1315; apply/LANDING-MIND.md:269","deferred","apply/LANDING-MIND.md:269-274; apply/LANDING.md 'What stays open'","brain owners decide where the 5 ms is measured (Raspberry Pi 5 or any machine)")
row("RC-10","spec issue","-",CM+":292","fixed-confirmed",CM+":384 (with M4)","brain SPEC_ISSUES")
row("RC-11","spec issue","-",CM+":482","fixed-confirmed",CM+":589 (with M104)","brain SPEC_ISSUES")
row("RC-12","spec issue","-",CM+":481","fixed-confirmed",CM+":588 (with M103)","brain SPEC_ISSUES")
row("RC-13","spec issue","-",CM+":676","fixed-confirmed",CM+":788 (with M201)","brain SPEC_ISSUES")
row("C-13","spec issue","-",CM+":293","fixed-confirmed",CM+":385 (with M5)","firmware SPEC_ISSUES")
row("C-14","spec issue","-",CM+":480","fixed-confirmed",CM+":587, 791 (with M102, M204)","firmware SPEC_ISSUES")

# ---- CHECK-BODY findings ----
b = [
 ("G1","earlier leftover",22,"fixed-confirmed",CB+":134 (first body check, section 4)","from design/rev-c/AUDIT-FINAL.md re-check"),
 ("G2","earlier leftover",22,"fixed-confirmed",CB+":135-136 (first body check, section 4)","gaps found -> B1"),
 ("G3","earlier leftover",22,"fixed-confirmed",CB+":137 (first body check, section 4)",""),
 ("B1","minor",37,"fixed-confirmed",CB+":277 (Re-check, closing stage 2)","follow-up B101"),
 ("B2","nit",38,"fixed-confirmed",CB+":285 (Re-check, closing stage 2)",""),
 ("B3","minor",39,"fixed-confirmed",CB+":356 (Re-check, closing stage 2, step 11 PASS)","includes B3-NOTE; counts moved again: M504, M701"),
 ("B4","minor (carried over)",40,"fixed-confirmed",CB+":286 (Re-check, closing stage 2)","wording follow-up B104"),
 ("B5","nit",41,"deferred",CB+":196 (deferred); apply/design/REPORT.md 'Deferred'; apply/LANDING.md 'What stays open'","spec rename; forces 32 min model rebuild and 2 h 45 min sweep. Verified: name still in spec (2)"),
 ("B6","nit",42,"fixed-confirmed",CB+":335 (Re-check, closing stage 2)",""),
 ("B7","nit",43,"fixed-confirmed",CB+":335 (Re-check, closing stage 2)",""),
 ("B101","minor",295,"fixed-confirmed",CB+":510 (Re-check, last round)","follow-up B201"),
 ("B102","nit",296,"fixed-confirmed",CB+":512 (Re-check, last round)",""),
 ("B103","nit",297,"fixed-confirmed",CB+":514 (Re-check, last round; answer window only)","rest -> B206"),
 ("B104","nit",298,"fixed-confirmed",CB+":533-538 (Re-check, last round)","one slip left -> B203"),
 ("B105","nit",299,"fixed-confirmed",CB+":586 (Re-check, last round)",""),
 ("B106","nit",300,"fixed-confirmed",CB+":586-587 (Re-check, last round)","parts B106-CAD and step 12.2"),
 ("B107","nit",301,"fixed-confirmed",CB+":587 (Re-check, last round); "+CM+":1448","mind part fixed in CHECK-MIND round 5"),
 ("B108","nit",302,"fixed-confirmed",CB+":588 (Re-check, last round)",""),
 ("B201","minor",598,"fixed-confirmed",CB+":676-702 (Re-check of the last fix round)","2 of 12 sentences pass by design: B201-RESIDUAL"),
 ("B202","nit",599,"deferred",CB+":642 (deferred); 749 (deferral right)","text fix in design/rev-c/APPLY.md lines 92, 324, 349. Verified: still 505 / 45"),
 ("B203","nit",600,"deferred",CB+":643 (deferred); 752 (deferral right)","wording in sim/report_text.py; re-makes sim bundle, archive and hash lines. Verified: 'ends' still there"),
 ("B204","nit",601,"fixed-confirmed",CB+":723-745 (Re-check of the last fix round)",""),
 ("B205","nit",602,"fixed-confirmed",CB+":713-721 (Re-check of the last fix round)",""),
 ("B206","nit",603,"deferred",CB+":644 (deferred); 753 (deferral right)","type checks in budgets.py; re-makes design bundle. Verified: no type check at budgets.py:1763"),
 ("B301","nit",760,"fixed-confirmed",CB+":892 (Re-check of the seal: 'Closed')","fixed by the seal (CHECK-BODY 792); docs/REGENERATE.md section 3 names the nine current hashes"),
 ("B401","nit",927,"deferred",CB+":927 (fix: 'the next time that report is edited')","top of apply/docs/REPORT.md still names docs.diff 31e37215; no guide step reads it"),
]
for i,s,l,e,w,n in b: row(i,"finding",s,f"{CB}:{l}",e,w,n)

# ---- CHECK-BODY findings of the re-check of the kept outputs (K01-K07); fixed in the fix round of 2026-12-18,
#      confirmed by the second check ("Re-check of the kept outputs, fix round"); K21-K24: its four nits, closed by the lead ----
# (K labels in CHECK-MIND are probe labels of other rounds; scheme() only maps CHECK-BODY K0x to these rows)
_cb = (APPLY/"CHECK-BODY.md").read_text().splitlines()
RESP = next((str(n) for n,l in enumerate(_cb,1) if l.strip()=="## Response to the re-check of the kept outputs"), "(not yet written)")
RECHK = next((str(n) for n,l in enumerate(_cb,1) if l.strip()=="## Re-check of the kept outputs, fix round"), "(not yet written)")
LEAD = next((str(n) for n,l in enumerate(_cb,1) if l.strip().startswith("## Lead's closing edits")), "(not yet written)")
k = [
 ("K01","minor",1083,"fixed-confirmed","rebuild not byte-identical: 101 of 155 (texts corrected; checker right, plus colour-record order in 3 assembly STEP files)"),
 ("K02","minor",1084,"fixed-confirmed","pinned package list (60) and install lines in PREPARED-OUTPUTS.md; tested from the local cache; see PY-TOOLSET"),
 ("K03","minor",1085,"fixed-confirmed","LANDING.md step 10 pointer and PREPARED-OUTPUTS.md step 10 lead-in now name the block after the comparison"),
 ("K04","nit",1086,"fixed-confirmed","one sentence: simulation stamps cover spec values, not code"),
 ("K05","nit",1087,"fixed-confirmed","PLAYWRIGHT_BROWSERS_PATH named in LANDING.md step 8 and PREPARED-OUTPUTS.md"),
 ("K06","nit",1088,"fixed-confirmed","script takes design/rev-c or apply and checks before writing; kept in the repository as apply/OPEN-ITEMS-build_ledger.py (lead, 2026-12-18; K22)"),
 ("K07","nit",1089,"fixed-confirmed","OPEN-ITEMS.md lines and ledger row LANDING-SHORTCUT -> fixed-confirmed"),
]
for i,s,l,e,n in k: row(i,"finding",s,f"{CB}:{l}",e,f"{CB}:{RESP}- (Response to the re-check of the kept outputs); {CB}:{RECHK}- (Re-check of the kept outputs, fix round: closed and true)",n)
k2 = [
 ("K21","nit",1227,"fixed-unconfirmed","PREPARED-OUTPUTS.md: 'apart from the header's date (line 4)' added"),
 ("K22","nit",1228,"fixed-unconfirmed","the ledger script is kept beside the ledger; K06 has one end state: fixed"),
 ("K23","nit",1229,"fixed-unconfirmed","OPEN-ITEMS.md and the ledger record K01-K07 as fixed and confirmed; the script knows K21-K24"),
 ("K24","nit",1230,"fixed-unconfirmed","PREPARED-OUTPUTS.md says how the download size was summed (500,114,330 + 248,539 + 348,210 bytes)"),
]
for i,s,l,e,n in k2: row(i,"finding",s,f"{CB}:{l}",e,f"{CB}:{LEAD}- (Lead's closing edits, 2026-12-18: text only, not re-checked by anyone else)",n)
row("B3-NOTE","finding part","minor",CB+":194","fixed-confirmed",CB+":337 (Re-check, closing stage 2)","part of B3")
row("B106-CAD","finding part","nit",CB+":400","fixed-confirmed",CB+":586 (Re-check, last round)","part of B106")
row("B201-RESIDUAL","open note","not graded",CB+":624-626","accepted",CB+":702 (re-check accepts the reasons)","undercarriages and brain-lost timer stay unguarded by design")
row("DOCS-LOOSENED","open note","not graded",CB+":45; apply/docs/REPORT.md:49","accepted",CB+":45 (none hides a revision C failure)","5 checker rules loosened or readable as loosened")
row("DESIGN-DEFERRED-DOCS","open note","not graded",CB+":591; apply/design/REPORT.md:388","fixed-confirmed","apply/design/REPORT.md:471 (closed); "+CB+":740 (docs PASS)","stale 'Deferred' entry about the docs bundle")

# ---- notes from bundle REPORTs and guides (not in the two check reports) ----
row("HARDWARE","not run","-","apply/LANDING.md 'What stays open'; every REPORT 'Not done'","deferred","apply/LANDING.md:282","nothing built; every figure from simulation, the 3D model or tests on a computer")
row("PAID-CHECKS","not run","-","apply/LANDING-MIND.md:276","deferred","apply/LANDING.md:238 step 14; apply/LANDING-MIND.md:276","needs founder go-ahead, about USD 2 to 3")
row("SI-C6","report note","-","apply/integration/REPORT.md:271","deferred","apply/LANDING-MIND.md:283 (paid check 1 runs turn_edge)","turn_edge geometry not re-checked (paid)")
row("SI-C1","report note","-","apply/integration/REPORT.md:269","accepted","apply/integration/REPORT.md:269","knock on a 10 mm surface covered by firmware ctest")
row("SI-C3","report note","-","apply/integration/REPORT.md:270","accepted","apply/integration/REPORT.md:270","scenario asks for reverse after sit, left as is")
row("CHIP-IMAGE","report note","-","apply/firmware/REPORT.md:60","deferred","apply/firmware/REPORT.md:60","production chip image not built (chip toolkit not installed)")
row("C1","report note","-","apply/cad/REPORT.md:127","deferred","cad/SPEC_ISSUES.md via cad.diff","H2 end stops, mechanical owner")
row("C2","report note","-","apply/cad/REPORT.md:127","deferred","cad/SPEC_ISSUES.md via cad.diff","stop button hole for a normally closed switch (decision 25)")
row("CAD-REPRO","not run","-","apply/cad/REPORT.md:126","deferred","apply/cad/REPORT.md:126 (not tested; no reason given); apply/PREPARED-OUTPUTS.md 'The remaining risk' (measured 2026-12-18, K01)","byte-for-byte repro: measured on the first body checker's rebuild, it is not byte-identical (101 of 155 files differ: time stamps and run times, colour-record order in the 3 assembly STEP files; same figures); after a rebuild the hash list must be made again; a reproducible build not done (correction L06, was accepted; K01)")
row("CAD-KEEPOUT","not run","-","apply/cad/REPORT.md:125","deferred","apply/cad/REPORT.md:125","keepout.py map (denser map that set the spine safe head range) not re-run (correction L06)")
row("DRAW-SPOTCHECK","report note","-","apply/drawings/REPORT.md:78","none","-","67-value hand spot check and the negative test still revision B (marked so) (negative test added, correction L06)")
row("DRAW-REPRO","not run","-","apply/drawings/REPORT.md:79","deferred","apply/drawings/REPORT.md:79","PNG/PDF byte-for-byte repro not tested (added with correction L06)")
row("PROTO-OPEN","report note","-","apply/protocol/REPORT.md:138","deferred","apply/protocol/REPORT.md:138","open spec points B-5 slope clearing, B-7 identity record, B-8 floor zones")
row("DOCS-SETUPD","not run","-","apply/docs/REPORT.md:86","deferred","apply/docs/REPORT.md:86","phone-pairing set-up program (setupd, local page) not built (correction L06)")
row("DOCS-MCP-UNIT","not run","-","apply/docs/REPORT.md:81","deferred","apply/docs/REPORT.md:81 (spec: not yet built or tested)","systemd template unit and polkit rule for owner-added servers not built or tested (correction L06)")
row("DOCS-SEC6","report note","-","apply/docs/REPORT.md:92 (section 6)","none","-","robot set-up guide lines (users, encrypted folders, key file, unit, lost-robot list) and a pairing guide not written")
row("RECORDS-STALE","report note","-","apply/docs/REPORT.md:186, 258","none","-","integration/REPORT.md rev B; VERIFICATION C.0 fix-round-1; persona VERIFICATION 13 tests; firmware record round 4.1 no build named")
row("PERSONA-GUEST-LINE","report note","-","apply/persona/REPORT.md:135","none","-","tuned prompt line 40 guest line left for round 4")
row("PERSONA-Q25-EVAL","report note","-","apply/persona/REPORT.md:141","accepted","apply/LANDING-MIND.md:293 (paid check 2 expects the drop)","21 guest scenarios now refused")
row("PERSONA-HARNESS","report note","-","apply/persona/REPORT.md:144","none","-","harness still simulates a spoken yes, not a crown hold")
row("PERSONA-MESSENGER","report note","-","apply/persona/REPORT.md:147","accepted","apply/persona/REPORT.md:147 ('Left as is')","house-messenger not guest-open")
row("EXPR-MAP","report note","-","apply/brain/REPORT.md:220-221","none","-","expression mapping is a proposal the persona team should read; 3 expressions end away from rest")
row("SIM-INFO-ROWS","report note","-","apply/sim/REPORT.md:111-113","accepted","apply/sim/REPORT.md:111","older sweeps still run refused cases (info rows)")
row("SIM-EDGE-CLIP","not run","-","apply/sim/REPORT.md:113","deferred","apply/sim/REPORT.md:113","desk-edge clip does not show the back-off and sit after the stop (correction L06)")
row("FOUNDER-38","owner decision","-","design/rev-c/FOUNDER_DECISIONS.md","deferred","apply/LANDING.md:284","38 decisions with safe defaults; 5 budget warnings until decision 19")
row("SHELF-BACKOFF-GATE","owner decision","-","apply/sim/REPORT.md:8-10, 61 (C-22)","deferred","design/rev-c/FOUNDER_DECISIONS.md:159-165 (decision 23); spec reverse_rule bench gate","no-allowance back-off (set down over an edge) off until week-7 edge bench; only simulated safety rule that fails: ends 8.6 mm from the back edge vs 10 mm rule (correction L04)")
row("LANDING-SHORTCUT","open note","-","apply/LANDING.md:137, 175-176, 198-200, 441-442 (before 2026-12-17 keep-outputs: 135, 170-171, 190-193, 434-435)","fixed-confirmed","apply/PREPARED-OUTPUTS.md; "+CB+":932- (Prepared outputs kept in the repository); "+CB+":987- (Re-check of the kept outputs: verdict ready-after-fixes, fallback confirmed); apply/cad/logs/keep_outputs_proof.log","both output sets kept in apply/ (cad-outputs-revC.tar.gz 8a45a1ba 7,895,456 B; sim-outputs-revC-close5.tar.gz 28071542 3,253,730 B); fallback proved with IB/R/A absent and confirmed by the independent re-check (0 reads of the temporary output folders); its text fixes K01-K07 (correction L03; K07)")
row("PY-TOOLSET","not run","-","apply/PREPARED-OUTPUTS.md 'Tools a landing team must install'; "+CB+":1001 (K02)","deferred","apply/PREPARED-OUTPUTS.md 'Tools a landing team must install'","Py-cad/Py-sim exists only as scratchpad/cadenv (1.8 GB); pinned list (60 packages) and install lines now in PREPARED-OUTPUTS.md; tested only from this machine's package cache (rc 0, 60 packages) and in a full re-run of steps 7-10; the ~501 MB download from the internet, pip, another machine and a Playwright Chromium install not tested")
row("KNOCK-GATE","owner decision","-","apply/LANDING.md 'What stays open'","deferred","apply/LANDING.md:286","knock compiled off until week-7 tip bench (decision 35)")

OUT.mkdir(parents=True, exist_ok=True)
hdr = ["id","kind","severity","source","end_state","end_state_recorded_in","note"]
with open(OUT/"ledger.tsv","w") as f:
    f.write("\t".join(hdr)+"\n")
    for r in R: f.write("\t".join(str(x) for x in r)+"\n")
ids_in_ledger = {r[0] for r in R}

# ---- scan both reports for every id-like token ----
TOK = re.compile(r"\b(?:[A-Z]{1,3}-?[0-9]{1,4}[a-z]?(?:-(?:NOTE|CAD))?|L2[FR]|P2[FR]|N04py)\b")
SKIP = {"UTF-8","UTF-16"}
FIND_M = {r[0] for r in R if r[1]=="finding" and r[0].startswith("M")}
FIND_K = {r[0] for r in R if r[1]=="finding" and r[0].startswith("K")}
def scheme(tok, doc, line):
    if doc=="CHECK-BODY" and re.match(r"M[1-7]$",tok): return "documents/budgets mutation label (not a finding)", "outcome in its section"
    if tok in FIND_K and doc=="CHECK-MIND": tok_is_probe = True
    else: tok_is_probe = False
    if not tok_is_probe and tok in ids_in_ledger and (tok in FIND_M or not tok.startswith("M") or doc=="CHECK-MIND"):
        if tok in FIND_M and doc=="CHECK-MIND" and re.match(r"M(2[4-9]|[3-9]\d|1[01]\d|12\d)$",tok) and tok not in {"M101","M102","M103","M104"}:
            pass
        else:
            return "finding or note in ledger", tok
    if doc=="CHECK-BODY":
        if tok in {"M503","M504","M601","M602","M701"}: return "reference to a CHECK-MIND finding", tok
        if re.match(r"M[1-7]$",tok): return "documents/budgets mutation label (not a finding)", "outcome in its section"
        if re.match(r"D([3-9]|10)$",tok): return "test or planted-value label (sim D3 xfail; docs D4-D10)", "not a finding"
        if re.match(r"N(1|13)$",tok): return "documents checker mutation label", "not a finding"
        if re.match(r"P1[15]$",tok): return "simulation test id", "not a finding"
        if tok=="H2": return "joint name", "not a finding"
        if re.match(r"L(0[1-9]|1[0-3])$",tok): return "finding of the check of OPEN-ITEMS.md (L01-L13)", "corrected in OPEN-ITEMS.md (L01-L08 at 23:05 UTC, L09-L13 in the keep-outputs round; confirmed in "+CB+" 'Re-check of the kept outputs' section 5)"
    if doc=="CHECK-MIND":
        if tok=="B107": return "reference to a CHECK-BODY finding","B107"
        if tok=="B3": return "reference to a CHECK-BODY finding","B3"
        if re.match(r"M(2[4-9]|[3-9]\d|1[01]\d|12\d)$",tok): return "bundle mutation entry (mutate.py / mutations.py)", "not a finding; outcome in its section"
        if re.match(r"(F|V|B|N|R|S|T|K|A|H|P|Z|X|O|D)\d", tok) or tok in {"L2F","L2R","P2F","P2R","N04py","T1b"}:
            surv = {"F16":"M3","F17":"M3","F24":"M1","V01":"M2","V11":"M2","V13":"M2","V10":"M3","B17":"M4","N01":"M102","N03":"M103","N04":"M103","N07":"M103","N07b":"M103","N02":"N02-R1","R01":"M204","R04":"M202","R08":"M202","R09":"M203","S07":"M302","S08":"M303","S10":"S10-S13","S11":"M304","S12":"M304","S13":"S10-S13","T01":"M402","T03":"M402","H04":"M403","A02":"M404","Z07":"M502","Z09":"M502"}
            if tok in {"D1","D6","D7"} and tok=="D7": return "documents test plant label", "not a finding"
            if tok in {"Q13","Q31"}: return "spec question id","not a finding"
            if tok=="H2": return "joint name","not a finding"
            return "mutation or probe label (names reused across rounds)", ("survivor led to "+surv[tok]) if tok in surv else "caught or probe; outcome in its section"
        if tok in {"Q13","Q31"}: return "spec question id","not a finding"
        if tok in {"RC-10","RC-11","RC-12","RC-13","C-13","C-14"}: return "SPEC_ISSUES entry","in ledger"
    return "UNCLASSIFIED", ""

rows=[]; first={}
for doc, path in (("CHECK-MIND",APPLY/"CHECK-MIND.md"),("CHECK-BODY",APPLY/"CHECK-BODY.md")):
    for n,l in enumerate(path.read_text().splitlines(),1):
        for t in TOK.findall(l):
            if t in SKIP: continue
            k=(doc,t)
            if k not in first: first[k]=n
for (doc,t),n in sorted(first.items(), key=lambda x:(x[0][0],x[1])):
    sc, where = scheme(t, doc, n)
    rows.append((doc,t,n,sc,where))
with open(OUT/"ids.tsv","w") as f:
    f.write("report\tid\tfirst_line\tscheme\taccounted_for\n")
    for r in rows: f.write("\t".join(map(str,r))+"\n")

unc=[r for r in rows if r[3]=="UNCLASSIFIED"]
cnt=collections.Counter(r[4] for r in R)
print("ledger rows:",len(R)); print("end states:",dict(cnt))
fk=[r for r in R if r[1] in("finding",)]
print("findings (M,B,G,K ids):",len(fk), dict(collections.Counter(r[4] for r in fk)), dict(collections.Counter(r[0][0] for r in fk)))
print("tokens scanned:",len(rows),"by scheme:",dict(collections.Counter(r[3] for r in rows)))
print("UNCLASSIFIED:",[(r[0],r[1],r[2]) for r in unc])
missing=[r for r in rows if r[3]=="finding or note in ledger" and r[1] not in ids_in_ledger]
print("finding ids not in ledger:",missing)
