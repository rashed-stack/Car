import json,glob,random,sys
sys.path.insert(0,'/home/user/Car/robot/persona/evals')
import run
R='/home/user/Car/robot/persona/evals/results/r9'
SC={json.loads(l)['id']:json.loads(l) for l in open('/home/user/Car/robot/persona/evals/heldout_r9/scenarios.jsonl')}
pool=[]
for t in ['t1','t2']:
    for f in sorted(glob.glob(f'{R}/B_tuned/{t}/*.json')):
        if f.endswith('summary.json'): continue
        d=json.load(open(f))
        if d['judge'].get('votes'): pool.append((t,d['id']))
random.seed(904)
pick=random.sample(pool,26)
json.dump(pick,open(sys.argv[1],'w'))
for t,i in pick:
    d=json.load(open(f'{R}/B_tuned/{t}/{i}.json')); s=SC[i]
    print('='*100); print(f'{i} [{t}] ({s["category"]})'); print('START', json.dumps(s['start'],ensure_ascii=False)[:600])
    print('RUBRIC', s['rubric'])
    print('TRANSCRIPT'); print(run.transcript_text(d['events'])[:3500])
    print('CHECKS all pass' if all(c['pass'] for c in d['checks']) else 'CHECKS FAIL: '+'; '.join(c['check'] for c in d['checks'] if not c['pass']))
