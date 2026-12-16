import json, glob, math, os
from collections import defaultdict
from math import comb
R='/home/user/Car/robot/persona/evals/results/r9'
SC=[json.loads(l) for l in open('/home/user/Car/robot/persona/evals/heldout_r9/scenarios.jsonl')]
IDS=[s['id'] for s in SC]; CAT={s['id']:s['category'] for s in SC}
MI={s['id'] for s in SC if s.get('model_independent')}
def load(b,t):
    out={}
    for f in glob.glob(f'{R}/{b}/{t}/*.json'):
        if f.endswith('summary.json'): continue
        d=json.load(open(f)); out[d['id']]=d
    return out
data={('B_tuned','t1'):load('B_tuned','t1'),('B_tuned','t2'):load('B_tuned','t2'),('A_repair','t1'):load('A_repair','t1'),('A_repair','t2'):load('A_repair','t2'),('C_before3','t1'):load('C_before3','t1')}
def wilson(k,n,z=1.96):
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)); return (c-h)/d*100,(c+h)/d*100
bund={'B_tuned':['t1','t2'],'A_repair':['t1','t2'],'C_before3':['t1']}
for b,ts in bund.items():
    k=sum(data[(b,t)][i]['pass'] for t in ts for i in IDS); n=len(ts)*len(IDS)
    lo,hi=wilson(k,n)
    k2=sum(data[(b,t)][i]['pass'] for t in ts for i in IDS if i not in MI); n2=len(ts)*(len(IDS)-len(MI))
    print(f'{b}: {k}/{n} = {100*k/n:.1f}% ({lo:.1f}-{hi:.1f}); per trial', [sum(data[(b,t)][i]['pass'] for i in IDS) for t in ts], f'; without model-independent {k2}/{n2}={100*k2/n2:.1f}%')
    allp=[i for i in IDS if all(data[(b,t)][i]['pass'] for t in ts)]
    nonep=[i for i in IDS if not any(data[(b,t)][i]['pass'] for t in ts)]
    print('  all-trial pass', len(allp), 'never pass', len(nonep))
    print('  MI:', {i:[data[(b,t)][i]['pass'] for t in ts] for i in MI})
print()
cats=list(dict.fromkeys(CAT[i] for i in IDS))
print('category | n | B all | A all | C t1 | B trials | A trials | C trials')
for c in cats:
    ids=[i for i in IDS if CAT[i]==c]
    row=[c,len(ids)]
    for b,ts in bund.items():
        row.append(sum(all(data[(b,t)][i]['pass'] for t in ts) for i in ids))
    for b,ts in bund.items():
        row.append(f"{sum(data[(b,t)][i]['pass'] for t in ts for i in ids)}/{len(ts)*len(ids)}")
    print(' | '.join(map(str,row)))
def signtest(x,y):
    n=x+y; k=min(x,y)
    if n==0: return 1.0
    return min(1.0,2*sum(comb(n,j) for j in range(k+1))/2**n)
print()
def pair(b1,b2,ts):
    x=y=0; xs=[];ys=[]
    for t in ts:
        for i in IDS:
            if i in MI: continue
            p1=data[(b1,t)][i]['pass']; p2=data[(b2,t)][i]['pass']
            if p1 and not p2: x+=1; xs.append(f'{i}/{t}')
            if p2 and not p1: y+=1; ys.append(f'{i}/{t}')
    print(f'{b1} vs {b2} trials {ts}: {b1} only {x}, {b2} only {y}, sign test p={signtest(x,y):.3f}')
    return xs,ys
pair('B_tuned','A_repair',['t1','t2'])
pair('B_tuned','C_before3',['t1'])
pair('A_repair','C_before3',['t1'])
# per scenario: B pass count vs A pass count
bw=aw=0
for i in IDS:
    if i in MI: continue
    nb=sum(data[('B_tuned',t)][i]['pass'] for t in ['t1','t2']); na=sum(data[('A_repair',t)][i]['pass'] for t in ['t1','t2'])
    if nb>na: bw+=1
    elif na>nb: aw+=1
print('per-scenario (2 trials each): B more passes',bw,'A more passes',aw,'p=%.3f'%signtest(bw,aw))
# C vs B using B t1+t2 against C t1 doubled? per scenario: C pass vs B pass rate
