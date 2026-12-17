#!/bin/bash
# close5-fix-body lane: mutations of the fixed budgets.py in a PRIVATE copy; spec unchanged throughout
C=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/close5-fix-body
D=$C/work/design/rev-c; NEW=$C/work/budgets.new.py; CUR=$C/work/budgets.cur.py
run() { (cd $D && python3 budgets.py > $C/work/mut.out 2>&1; echo "rc=$? $(grep -c '^  \[PASS\]' $C/work/mut.out) PASS $(grep -c '^  \[FAIL\]' $C/work/mut.out) FAIL"; grep '^  \[FAIL\]' $C/work/mut.out | cut -c1-220); }
echo "== M1 (B201 and B205 removed: the budgets.py of the repository before this lane) on the candidate"; cp $CUR $D/budgets.py; run
echo "   its X plants: see logs/before_plants_x.log (11 of 12 pass)"
echo "== M2 (B205 fix removed: decision 27 back in the exclusion line) on the candidate"
python3 - $NEW $D/budgets.py <<'PY'
import sys; s=open(sys.argv[1]).read(); o='"0|1|2|3|4|7|8|9|10|11|12|13|15|16|17|18|19|20|21|22|24|25|33|'
assert s.count(o)==1; open(sys.argv[2],"w").write(s.replace(o,'"0|1|2|3|4|7|8|9|10|11|12|13|15|16|17|18|19|20|21|22|24|25|26|33|'))
PY
run
echo "== M3 (B205 check removed, decision 27 back in the exclusion line: the overlap of the re-check) on the candidate"
python3 - $NEW $D/budgets.py <<'PY'
import sys,re; s=open(sys.argv[1]).read(); o='"0|1|2|3|4|7|8|9|10|11|12|13|15|16|17|18|19|20|21|22|24|25|33|'
s=s.replace(o,'"0|1|2|3|4|7|8|9|10|11|12|13|15|16|17|18|19|20|21|22|24|25|26|33|')
a=s.index("    # close5-fix-body lane (body re-check B205)"); b=s.index("none in both\" % (", a); b=s.index("\n", s.index("len(PRIVACY_PARTS)))", b))+1
open(sys.argv[2],"w").write(s[:a]+s[b:])
PY
run
echo "== M4 (a newly covered part also left in the exclusions: audio speaker) on the candidate"
python3 - $NEW $D/budgets.py <<'PY'
import sys; s=open(sys.argv[1]).read(); o='            "bill": "the bill does not move with speech (mechanics)",'
assert s.count(o)==1; open(sys.argv[2],"w").write(s.replace(o,'            "speaker": "the loudspeaker",\n'+o))
PY
run
echo "== M5 (B201 cover of the ten parts removed, the parts put back in the exclusions as before, B205 kept): X plants"
python3 - $NEW $CUR $D/budgets.py <<'PY'
import sys; s=open(sys.argv[1]).read(); old=open(sys.argv[2]).read()
a=s.index("        # close5-fix-body lane (body re-check B201)"); b=s.index('"realtime_controller.link_to_brain", "risks[2]",\n', a)+len('"realtime_controller.link_to_brain", "risks[2]",\n')
s=s[:a]+s[b:]
a=s.index("    PRIVACY_NOT_COVERED = {"); b=s.index("    _LISTKEY = {", a); oa=old.index("    PRIVACY_NOT_COVERED = {"); ob=old.index("    _LISTKEY = {", oa)
nc=old[oa:ob].replace('|24|25|26|33|','|24|25|33|')
s=s[:a]+nc+s[b:]
a=s.index("        # close5-fix-body lane (B201): the ten parts"); b=s.index("\n    }\n", a)+1
s=s[:a]+s[b:]
open(sys.argv[3],"w").write(s)
PY
run
nice -n 19 python3 $C/scripts/plant.py $D x 2>&1 | grep -E "^x|^X|unchanged"
cp $NEW $D/budgets.py; echo "== restored"; run; sha256sum $D/spec.json
