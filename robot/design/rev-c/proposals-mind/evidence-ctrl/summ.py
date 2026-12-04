import sys,re,collections
d=collections.defaultdict(list)
for f in sys.argv[1:]:
  for l in open(f):
    if l.startswith('CASE'):
      t=l.split(); k=dict(zip(t[1::2],t[2::2])) if False else None
      parts=t[1:]; name=parts[0]; kv=dict(zip(parts[1::2],parts[2::2]))
      d[(name,int(kv['P']))].append(kv)
    elif 'violation' in l or 'ERROR' in l: print(l.strip())
print("%-36s %2s %4s %4s %5s %6s %6s %6s %8s %6s %5s"%("case","P","v","rim","det","brakeE","hips0","worst","margin","hip","INT"))
for (n,P),L in d.items():
  w=max(int(x['seated_off']) for x in L); b=min(int(x['seated_off']) for x in L)
  x=L[0]
  print("%-36s %2d %4s %4s %5s %6s %6s %6d %8d %6s %5s  (min %d, n %d)"%(n,P,x['v'],x['rim'],max(int(y['detect']) for y in L),max(int(y['brake_end']) for y in L),max(int(y['hips_start']) for y in L),w,1500-w,x['hip'],max(y['internal'] for y in L),b,len(L)))
