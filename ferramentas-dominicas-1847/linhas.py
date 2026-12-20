"""Linhas de cada página, com coluna (0 corpo, 1 latim, 2 castelhano), leituras do Tesseract e do Google."""
import json,re,html,statistics as st,sys
from multiprocessing import Pool
from collections import defaultdict
sys.path[:0]=['/home/claude/w/ferr']
import pag; from pag import N,pagina,corredor
from pathlib import Path
def google(f):
    P,at={},0
    for l in (N/f'{f}.html').read_text().splitlines():
        if '<page' in l: at+=1;P[at]=[]
        m=re.search(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>',l)
        if m:
            x,y,X,Y=[float(v)*300/72 for v in m.groups()[:4]];P[at].append((html.unescape(m[5]),x,y,X,Y))
    return P
def seg(ws,col):
    ws=sorted(ws,key=lambda w:w['x']); return dict(ws=ws,col=col,x=ws[0]['x'],x2=max(w['x']+w['w'] for w in ws),y=st.median(w['y']+w['h']/2 for w in ws))
def fase(k):
    im,ws,zs,(a,b)=pagina(k); H=im.shape[0]
    ws=[w for w in ws if w['y']<H-85 or w['y']+w['h']<H-75]
    ws=[w for w in ws if w['h']<75 and w['x']+w['w']>a-12 and w['x']<b+14]
    L=defaultdict(list)
    for w in ws:L[w['l']].append(w)
    S=[]
    for p in L.values():
        y=st.median(w['y']+w['h']/2 for w in p)
        z=next((z for z in zs if z[0]-6<=y<=z[1]+6),None)
        if z:
            c=corredor(z[2],y); A=[w for w in p if w['x']+w['w']/2<c];B=[w for w in p if w['x']+w['w']/2>=c]
            # palavra que atravessa o corredor: não é linha de duas colunas
            if any(w['x']<c-25 and w['x']+w['w']>c+25 for w in p) and not(z[0]+60<y<z[1]-60): S.append(seg(p,0));continue
            for q,cc in((A,1),(B,2)):
                if q:S.append(seg(q,cc))
        else:S.append(seg(p,0))
    # junta pedaços da mesma linha e coluna
    S.sort(key=lambda s:s['y']);M=[]
    for s in S:
        for m in M[-4:]:
            if m['col']==s['col'] and abs(m['y']-s['y'])<15 and (m['x2']<=s['x']+12 or s['x2']<=m['x']+12):
                m.update(seg(m['ws']+s['ws'],m['col']));break
        else:M.append(s)
    # coluna da direita que continua sozinha (o latim acaba antes), ou a da esquerda
    for z in zs:
        c=corredor(z[2],z[1]);lim=z[1]
        for s in M:
            if s['col']==0 and s['y']>z[0] and s['y']-lim<70:
                if s['x']>c-12: s['col']=2;lim=s['y']
                elif s['x2']<c+6 and s['x']<a+70 : s['col']=1;lim=s['y']
                else: break
        c=corredor(z[2],z[0]);lim=z[0]
        for s in reversed(M):
            if s['col']==0 and s['y']<z[1] and lim-s['y']<70:
                if s['x']>c-12: s['col']=2;lim=s['y']
                elif s['x2']<c+6 and s['x']<a+70: s['col']=1;lim=s['y']
                else: break
    if not zs:   # página que começa só com o fim da coluna direita
        mid=(a+b)/2
        for s in M[1:]:
            if s['x']>mid-15 and s['x2']-s['x']>300: s['col']=2
            elif s['col']==0 and M.index(s)>1 and M[M.index(s)-1]['col']==2 and s['x']>mid-15: s['col']=2
            else:break
    G=sorted(GG[k[0]][int(k[1:])],key=lambda w:(w[2]+w[4])/2)
    GL=[]
    for w in G:
        y=(w[2]+w[4])/2
        if GL and abs(GL[-1][0]-y)<9:GL[-1][1].append(w)
        else:GL.append([y,[w]])
    def meio(y):
        for z in zs:
            if z[0]-80<y<z[1]+500:return corredor(z[2],y)
        return (a+b)/2
    livres=[]
    for y,ws_ in GL:
        ws_.sort(key=lambda w:w[1]);livres.append([y,ws_,set()])
    def texto(ws_):return re.sub(r'\W','',''.join(w[0] for w in ws_)).lower()
    from difflib import SequenceMatcher
    cand=[];corte=set();T=[re.sub(r'\W','',''.join(w['t'] for w in s['ws'])).lower() for s in M]
    R_=lambda t,p:SequenceMatcher(None,t,texto(p),autojunk=False).ratio()
    feitos=[]
    for i,s in enumerate(M):
        for j,(y,ws_,_) in enumerate(livres):
            if abs(y-s['y'])>62:continue
            if s['col']==0:
                r=R_(T[i],ws_)
                if r>.45:cand.append((r-abs(y-s['y'])/400,i,j,list(range(len(ws_))),0))
                continue
            c=meio(s['y']);n=len(ws_);esq=s['col']==1
            j0=sum((w[1]+w[3])/2<c for w in ws_);best=None
            for q in range(max(0,j0-2),min(n,j0+2)+1):
                for fora in(0,1):          # fora: a palavra q junta as duas colunas e é descartada
                    if fora and not(q<n and ws_[q][1]<c-8 and ws_[q][3]>c+8):continue
                    p=list(range(0,q)) if esq else list(range(q+fora,n))
                    if not p:continue
                    r=R_(T[i],[ws_[v] for v in p])-.03*abs(q-j0)
                    if best is None or r>best[0]:best=(r,p,fora)
            if best and best[0]>.45:cand.append((best[0]-abs(y-s['y'])/400,i,j,best[1],best[2]))
    cand.sort(key=lambda v:-v[0]);dono={}
    for r,i,j,p,fo in cand:
        if i in dono or any(q in livres[j][2] for q in p):continue
        dono[i]=[livres[j][1][q] for q in p];livres[j][2].update(p)
        if fo:corte.add(i);livres[j][2].add(p[-1]+1 if M[i]['col']==1 else p[0]-1)
    # sobras: ponta de uma linha já casada, ou linha que o Tesseract não leu
    novas=[]
    for L_ in livres:
        y,ws_,u=L_;v=[q for q in range(len(ws_)) if q not in u]
        if not v or not y<H-90 or y<95:continue
        p=[ws_[q] for q in v];x0,x1=p[0][1],p[-1][3]
        alvo=None
        for i,s in enumerate(M):
            if i in dono and abs((dono[i][0][2]+dono[i][0][4])/2-y)<22 and all(x1<=w[1]+6 or x0>=w[3]-6 for w in dono[i]):
                c=meio(y)
                if s['col']==0 or (x1<c+10)==(s['col']==1):alvo=i;break
        if alvo is not None:dono[alvo]=sorted(dono[alvo]+p,key=lambda w:w[1]);u.update(v);continue
        if len(texto(p))>=8 and y>120:
            c=meio(y);perto=[s for s in M if abs(s['y']-y)<80 and s['col']]
            for col,pp in ((1,[w for w in p if (w[1]+w[3])/2<c]),(2,[w for w in p if (w[1]+w[3])/2>=c])) if perto and not(x0<c-60<c+60<x1 and len(v)==len(ws_) and not any(s['col']==1 and abs(s['y']-y)<45 for s in M)) else ((0,p),):
                if len(texto(pp))<3:continue
                yy=y
                if any(s['col']==col and abs(s['y']-yy)<14 for s in M):continue
                novas.append((col,pp,yy));u.update(q for q in v if ws_[q] in pp)
    for col,pp,yy in novas:
        M.append(dict(ws=[],col=col,x=round(pp[0][1]),x2=round(pp[-1][3]),y=yy));dono[len(M)-1]=pp
    def cola(v):
        o=[]
        for w in v:
            w=list(w)
            if o and not re.search(r'[\w&—]',w[0]) and not re.match(r'[¿¡(„"«-]',w[0]):o[-1][0]+=w[0]
            elif o and re.fullmatch(r'[¿¡(«]+',o[-1][0]):o[-1][0]+=w[0];o[-1][4]=w[2]+w[4]-o[-1][2]
            else:o.append(w)
        return o
    GW=lambda v:cola([[w[0],None,round(w[1]),round(w[2]),round(w[3]-w[1]),round(w[4]-w[2])] for w in v])
    out=[]
    for i,s in enumerate(M):
        out.append(dict(col=s['col'],x=s['x'],x2=s['x2'],y=round(s['y']),t=cola([[w['t'],round(w['c']),w['x'],w['y'],w['w'],w['h']] for w in s['ws']]),g=GW(dono.get(i,[])),corte=i in corte))
    sobra=[]
    for y,ws_,u in livres:
        v=[w for q,w in enumerate(ws_) if q not in u]
        if len(texto(v))>2 and y<H-85:sobra.append([round(y),GW(v)])
    return k,dict(a=int(a),b=int(b),H=H,W=im.shape[1],ls=out,sobra=sobra)
GG={f:google(f) for f in'ab'}
if __name__=='__main__':
    ks=sys.argv[1:] or [p.stem for p in (N/'tess').glob('*.tsv')]
    with Pool(2) as p:R=dict(p.map(fase,ks,chunksize=8))
    if sys.argv[1:]:
        for k in ks:
            print('=====',k,R[k]['a'],R[k]['b'])
            for l in R[k]['ls']:print(l['col'],l['x']-R[k]['a'],l['x2']-R[k]['b'],l['y'],' '.join(w[0] for w in l['t']),'   ||| ',' '.join(w[0] for w in l['g']))
            print('SOBRA',[(y,' '.join(w[0] for w in v)) for y,v in R[k]['sobra']])
    else:json.dump(R,open(N/'linhas.json','w'),ensure_ascii=False);print(len(R))
