"""Search the candidate's text files (not evidence logs) for statements of rules the audit fixes changed.
Usage: python3 stale_rules_search.py <rev-c dir>   -> prints file:line: [pattern] text"""
import os, re, sys
root = sys.argv[1]
PAT = {
 'slope_200ms': r'(slope[^.\n|]{0,80}200 ?ms|200 ?ms[^.\n|]{0,60}slope|2\.0 deg ?/ ?200|200 / 500|persistence_ms.{0,10}200|\(200 ms\))',
 'slope_persist': r'slope[^.\n|]{0,60}(for|after) 0?\.?2 ?s',
 'cliff_action_old': r'back off up to 20 mm, sit(?! with)',
 'pose_no_hold': r'(sit(s|ting)? (itself )?over (the|an) edge|11(\.0\d)? mm[^.\n|]{0,40}(sit|pose)|pose change[^.\n|]{0,80}(11|26)(\.\d+)? mm)',
 'stationary': r'(parked|stationary|standing still|not moving)[^.\n|]{0,100}(cliff|edge|trip)|(cliff|edge|trip)[^.\n|]{0,100}(parked|stationary)',
 'knock_gate': r'knock[^.\n|]{0,120}(enabled|ready|on by default|ships|allowed)|(bench[- ]gate|bench_gate)[^.\n|]{0,40}knock',
 'desk_rating': r'(any desk|all desks|every desk|any table|rated for[^.\n|]{0,60}desk|desk[^.\n|]{0,60}(rated|rating))',
 'old_margin_15.5': r'(?<![\d.])15\.5(?![\d])',
 'old_margin_12.7': r'(?<![\d.])12\.7(?![\d])',
 'old_margins_other': r'(?<![\d.])(14\.8|12\.9|17\.3|18\.0)(?![\d]) ?mm',
}
SKIP_DIRS = {'logs', '__pycache__', 'runs', 'lanes-before'}
EXT = ('.md', '.txt', '.py', '.json', '.sh')
for dp, dns, fns in os.walk(root):
    dns[:] = [d for d in dns if d not in SKIP_DIRS]
    for fn in sorted(fns):
        if not fn.endswith(EXT): continue
        p = os.path.join(dp, fn); rel = os.path.relpath(p, root)
        if rel.startswith('evidence/') and fn.endswith('.json'): continue   # result files
        if rel.startswith('proposals-mind/evidence') and fn.endswith('.json'): continue
        if fn.startswith('PROGRESS'): continue  # dated logs of earlier lanes
        try: lines = open(p, encoding='utf-8').read().split('\n')
        except Exception: continue
        for i, l in enumerate(lines, 1):
            for k, pat in PAT.items():
                for m in re.finditer(pat, l, re.I):
                    a = max(0, m.start()-90); b = min(len(l), m.end()+90)
                    print(f'{rel}:{i}: [{k}] ...{l[a:b]}...')
