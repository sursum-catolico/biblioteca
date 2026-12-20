import json,re,sys
sys.argv=['x']; exec(open('gera.py').read().split('# ---------- escolha')[0])
O=json.load(open('out.json'))[0]
res=[]
for n,bl in O.items():
    bad=[];tot=0
    for b in bl:
        l=b.startswith('[latin]'); t=re.sub(r'^\[\w+\] ','',b); t=re.sub(r'-\s*\n\s*','',t)
        for w in re.findall(r'[^\W_]+',t):
            tot+=1
            if l: ok=Vv[nl(w)]>0
            else: ok=F[w.lower()]>0 or own[w.lower()]>3 or Vv[nl(w)]>0 
            if not ok: bad.append(w)
    res.append((len(bad)/max(tot,1),n,tot,bad))
res.sort(reverse=True)
print(sum(len(r[3]) for r in res),sum(r[2] for r in res))
for r in res[:60]: print(f'{r[0]:.3f}',r[1],len(r[3]),' '.join(r[3][:14]))
