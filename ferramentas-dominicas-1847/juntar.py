"""Junta as leituras (Google + Tesseract), corrige o latim bíblico pela Vulgata -> palavras.json"""
import json,re,unicodedata,sys
from collections import Counter,defaultdict
from difflib import SequenceMatcher
from pathlib import Path
W=Path('/home/claude/w');N=Path('/home/claude/n')
src=(N/'velho_conf.py').read_text()
ns={}
exec("import re,unicodedata\nfrom difflib import SequenceMatcher\n"+src[src.index('def dobra'):src.index('# ---------- vocabulário')]+src[src.index('def alinhar'):src.index('def fase')],ns)
dobra,partes,alinhar=ns['dobra'],ns['partes'],ns['alinhar']
ES,LA,VUL=json.load(open(W/'vocab.json'))
R=json.load(open(N/'linhas.json'))
HOM=str.maketrans('аеосрхуімтнкАЕОСРТХМНКВŏōėňťżıỉİļłÝαορτν–','aeocpxyimtnkAEOCPTXMHKBooentziiIllYaoptv-')
def limpa(t):
    t=re.sub(r'[•⚫·☐▪■◄►*]+(?=\w)|(?<=\w)[•⚫·]','',t.translate(HOM)).replace('☑','✠').replace('ά',' á')
    t=re.sub(r'(?<=\w)[+}](?=$)','-',t);t=re.sub(r'(?<=\w)[“”"](?=\w)',' ',t)
    t=unicodedata.normalize('NFC',t).replace('<<','«').replace('>>>','»').replace('>>','»').replace('ſ','s').replace('--','-').replace('—','—')
    return re.sub(r'[—-]+$','-',t) if re.search(r'\w[—-]+$',t) else t
TIT=re.compile(r'\W*((La|El|Las|Una)\s*)?(segunda |primera )?([Oo]raci|Ep[ií]st|Evang)')
def titulo_dividido(ls):
    """títulos centrados que o corredor das colunas partiu em dois: voltam a ser uma linha só"""
    tx=lambda l:' '.join(w[0] for w in (l['g'] or l['t']))
    def une(y):
        v=sorted((l for l in ls if abs(l['y']-y)<15),key=lambda l:l['x'])
        a=v[0];a['col']=0
        for b in v[1:]:a['t']+=b['t'];a['g']+=b['g'];a['x2']=max(a['x2'],b['x2']);ls.remove(b)
        a['y']=y
    CX=lambda t:len(re.sub(r'\W','',t))>3 and re.sub(r'[\W\d]','',t).isupper()
    for l in list(ls):
        if l in ls and l['col'] and CX(tx(l)) and tx(l).split()[0].strip('.')!='TANTUM':
            par=[m for m in ls if m is not l and abs(m['y']-l['y'])<15]
            if all(CX(tx(m)) or len(tx(m))<4 for m in par):une(l['y'])
    for l in list(ls):
        if l not in ls or not TIT.match(tx(l)):continue
        y=l['y'];ant=max((m['y'] for m in ls if m['y']<y-15),default=-999)
        if y-ant<56 and not(l['col']==0):continue
        if l['col']==2:continue
        if l['col']==1 and not any(abs(m['y']-y)<15 and m['col']==2 for m in ls) and l['x2']-l['x']>700:l['col']=0;continue
        if l['col']==1:une(y)
        # segunda linha do título
        s=[m for m in ls if 22<m['y']-y<56]
        if s and any(m['col'] for m in s):
            y2=min(m['y'] for m in s);prox=min((m['y'] for m in ls if m['y']>y2+15),default=9999)
            if prox-y2>54:une(y2)
    ls.sort(key=lambda l:l['y'])
    return ls
FL=set('et in ut ad qui quod est non cum per quæ ejus eum autem ab ex sunt ergo sed hoc te tui tibi nobis deus domine'.split())
FE=set('de la que el los y en del las su por para con á al lo sus como una un es le mas nos'.split())
def lat1(t):
    c=partes(t)[1].lower()
    if c in FE:return 0
    if c in FL or len(c)>3 and re.search(r'(um|am|em|im|us|is|it|at|et|æ|ae|nt|ur|ibus|que)$',c) and ES.get(dobra(c),0)<40:return 1
    if len(c)>3 and LA.get(dobra(c),0)>ES.get(dobra(c),0)+1:return 1
    if len(c)>3 and ES.get(dobra(c),0)>=40 and LA.get(dobra(c),0)*3<ES.get(dobra(c),0):return 0
conta_falsa=[]
VG=[('b494',1500,1860,440),('b495',90,800,440),('b499',90,440,430),('b21',90,190,500),('b557',1040,1690,425),('b558',100,1690,420),('b498',530,1670,440)]
def faixas(k,ls):
    tx=lambda l:' '.join(w[0] for w in (l['g'] or l['t']))
    # páginas de hinos: corredor dado à mão
    for (p,y0,y1,g) in VG:
        if p!=k:continue
        for l in list(ls):
            if not y0<l['y']<y1 or tx(l).upper()==tx(l) and len(tx(l))>9:continue
            c=R[k]['a']+g;A={q:[w for w in l[q] if w[2]+min(w[4],60)/2<c] for q in 'tg'};B={q:[w for w in l[q] if w[2]+min(w[4],60)/2>=c] for q in 'tg'}
            ha,hb=A['t'] or A['g'],B['t'] or B['g']
            if ha and hb:
                nb=dict(l,col=2,**B);nb['x']=min(w[2] for w in hb);ls.append(nb);l.update(A,col=1);l['x2']=max(w[2]+w[4] for w in ha)
            else:l['col']=1 if ha else 2
    # a coluna da direita que continua sozinha no alto da página ou depois do latim
    ls.sort(key=lambda l:l['y']);at=R[k]['a'];lg=sorted(l['x'] for l in ls if l['col']==0 and l['x2']-l['x']>900);at=lg[len(lg)//4] if len(lg)>3 else at
    for _ in range(2):
        for l in ls:
            if l['col']==0 and l['x2']-l['x']<640:
                d=l['x']-at
                if 500<d<610 or 440<d<610 and any(m['col']==2 and abs(m['y']-l['y'])<52 and abs(m['x']-l['x'])<70 for m in ls) and not any(m['col']==0 and 0<l['y']-m['y']<52 for m in ls):l['col']=2
    if len(ls)>2 and ls[0]['col']==0 and ls[1]['col']==2 and not any(m['col']==1 for m in ls[:4]) and ls[0]['x2']-ls[0]['x']<640:ls[0]['col']=2
    # primeira ou última linha de um trecho em duas colunas, lida como uma só
    for _ in range(4):
        mudou=False
        for l in list(ls):
            if l['col'] or l['x2']-l['x']<600:continue
            v=[m for m in ls if m['col'] and abs(m['y']-l['y'])<84]
            d2=[m['x'] for m in v if m['col']==2]
            if not d2:continue
            c=min(d2)-8;g_=l['g'] or l['t']
            if any(w[2]<c-12 and w[2]+w[4]>c+25 and len(w[0])>1 for w in l['t']):continue
            A={q:[w for w in l[q] if w[2]+w[4]/2<c] for q in 'tg'};B={q:[w for w in l[q] if w[2]+w[4]/2>=c] for q in 'tg'}
            la=[z for w in (A['g'] or A['t']) for z in [lat1(w[0])] if z is not None];lb=[z for w in (B['g'] or B['t']) for z in [lat1(w[0])] if z is not None]
            A_,B_=A['g'] or A['t'],B['g'] or B['t']
            vao=A_ and B_ and min(w[2] for w in B_)-max(w[2]+w[4] for w in A_)
            if not la and vao and vao>150 and len(A_)<4:la=[1]
            if la and (sum(la)/len(la)>.5 or any(m['col']==1 for m in v) and sum(la)/len(la)>=.5) and (not lb or sum(lb)/len(lb)<.5):
                nb=dict(l,col=2,**B);nb['x']=min(w[2] for w in (B['t'] or B['g']));ls.append(nb);l.update(A,col=1);l['x2']=max(w[2]+w[4] for w in (A['t'] or A['g']));mudou=True
        if not mudou:break
    ls.sort(key=lambda l:l['y'])
    # linha de duas colunas lida como uma só
    for l in list(ls):
        if l['col']:continue
        v=[m for m in ls if m['col'] and abs(m['y']-l['y'])<62]
        if any(m['y']<l['y']-15 for m in v) and any(m['y']>l['y']+15 for m in v) and l['x2']-l['x']>500:
            c=min(m['x'] for m in v if m['col']==2) if any(m['col']==2 for m in v) else None
            if c is None:continue
            A={q:[w for w in l[q] if w[2]+w[4]/2<c-6] for q in 'tg'};B={q:[w for w in l[q] if w[2]+w[4]/2>=c-6] for q in 'tg'}
            if (A['t'] or A['g']) and (B['t'] or B['g']):
                nb=dict(l,col=2,**B);nb['x']=min(w[2] for w in (B['t'] or B['g']));ls.append(nb);l.update(A,col=1);l['x2']=max(w[2]+w[4] for w in (A['t'] or A['g']))
    ls.sort(key=lambda l:l['y'])
    # comentário entre aspas depois das duas colunas, partido pelo corredor
    for l in list(ls):
        if l in ls and l['col']==1 and re.match(r'\W*«',tx(l)):
            v=[m for m in ls if m['col']==2 and abs(m['y']-l['y'])<17]
            if v:b=min(v,key=lambda m:abs(m['y']-l['y']));l['t']=l['t']+b['t'];l['g']=l['g']+b['g'];l['x2']=max(l['x2'],b['x2']);ls.remove(b)
            l['col']=0
    # a mesma linha entrou duas vezes
    for a,b in zip(list(ls),list(ls)[1:]):
        x,y=dobra(re.sub(r'\W','',tx(a))),dobra(re.sub(r'\W','',tx(b)))
        if a['col']==b['col'] and min(len(x),len(y))>9 and (x.startswith(y[:14]) and b['y']-a['y']<50) and a in ls and b in ls:ls.remove(a if len(x)<len(y) else b)
    # faixa em que a esquerda não é latim: é texto corrido
    i=0
    while i<len(ls):
        if not ls[i]['col']:i+=1;continue
        e=i
        while e<len(ls) and ls[e]['col'] and (e==i or ls[e]['y']-ls[e-1]['y']<57):e+=1
        run=ls[i:e];v=[x for l in run if l['col']==1 for w in (l['g'] or l['t']) for x in [lat1(w[0])] if x is not None]
        esq=[l for l in run if l['col']==1];dr=[l for l in run if l['col']==2]
        if k!='b569' and esq and v and (sum(v)/len(v)<.5 if len(v)>1 else not sum(v)) and len(esq)<30 and not any(re.search(r'[Oo]raci|Ep[ií]st|Evang',tx(l)) for l in esq):
            conta_falsa.append((k,run[0]['y'],[tx(l)[:30] for l in esq[:3]]))
            for b in dr:
                a=min(esq,key=lambda a:abs(a['y']-b['y']))
                if abs(a['y']-b['y'])<17:a['t']=a['t']+b['t'];a['g']=a['g']+b['g'];a['x2']=max(a['x2'],b['x2']);ls.remove(b)
            for a in esq:a['col']=0
            for b in dr:
                if b in ls:b['col']=0
            i=ls.index(esq[0]);
        else:i=e
    return ls
pags={}
for k,p in R.items():
    ls=sorted(p['ls'],key=lambda l:l['y'])
    for l in ls:
        for q in'tg':
            for w in l[q]:w[0]=limpa(w[0])
    tx=lambda l:' '.join(w[0] for w in (l['g'] or l['t']))
    cab=[]
    while ls and ls[0]['y']<(135 if re.search(r'^\W*\d{1,3}\b|\d{1,3}\W*$',tx(ls[0])) else 112) and len(cab)<3 and (re.search(r'\d',tx(ls[0])) or tx(ls[0]).upper()==tx(ls[0])) and len(tx(ls[0]))<45:cab.append(tx(ls.pop(0)))
    for q in ls[:3]:
        z=re.sub(r'[\W\d]','',tx(q))
        if q['y']<150 and not re.search('REFLEX|MEDIT|PROP|HIMNO|SECUEN|JACUL|PUNTO',z) and (z.isupper() and len(z)>2 or len(z)<3):ls.remove(q)
    pe=[]
    while ls and ls[-1]['y']>1740 and (re.search(r'[DN][O0]M\s?[-.,]|^\W*\d{1,2}\s*\*?\W*$|oogle|igitized',tx(ls[-1])) or len(re.sub(r'\W','',tx(ls[-1])))<3 and ls[-1]['x2']-ls[-1]['x']<90):pe.append(tx(ls.pop()))
    ls=[l for l in ls if re.search(r'\w',tx(l)) and not(len(re.sub(r'\W','',tx(l)))<2 and not l['g'])]
    pags[k]=dict(p,ls=titulo_dividido(faixas(k,ls)),cab=' '.join(cab),pe=' '.join(pe))
def sem_eco(g,t):
    n=lambda w:dobra(partes(w[0])[1]);G,T_=[n(w) for w in g],[n(w) for w in t];o=[]
    for op,i1,i2,j1,j2 in SequenceMatcher(None,G,T_,autojunk=False).get_opcodes():
        s=g[i1:i2]
        if op=='replace' and j2-j1>i2-i1 and ''.join(G[i1:i2])==''.join(T_[j1:j2]) and all(T_[j1:j2]):s=[list(w) for w in t[j1:j2]]
        if op=='replace' and i2-i1>j2-j1:
            alvo=''.join(T_[j1:j2])
            if j2-j1==1 and len(alvo)>3 and all(x and x in alvo for x in G[i1:i2]) and ''.join(G[i1:i2])!=alvo:
                w=list(s[0]);w[0]=t[j1][0];w[4]=s[-1][2]+s[-1][4]-w[2];s=[w]
        elif op=='delete':
            viz=(G[i1-1] if i1 else '',G[i2] if i2<len(G) else '')
            s=[w for w,x in zip(s,G[i1:i2]) if not x or not any(v and (v.startswith(x) or v.endswith(x)) and len(v)>=len(x) for v in viz)]
        o+=s
    return o
melhorT=[];k_={id(l):k for k,p in pags.items() for l in p['ls']}
for p in pags.values():
    for l in p['ls']:
        if l['g'] and l['t']:
            l['g']=sem_eco(l['g'],l['t'])
            cn=lambda v:[ES.get(dobra(partes(w[0])[1]),0)>=4 or LA.get(dobra(partes(w[0])[1]),0)>=2 for w in v if re.search(r'\w',w[0]) and not re.search(r'\d',w[0])]
            a,b=cn(l['g']),cn(l['t'])
            if a and b and sum(b)/len(b)-sum(a)/len(a)>.13 and len(''.join(w[0] for w in l['t']))>.85*len(''.join(w[0] for w in l['g'])):l['g'],l['t']=[list(w) for w in l['t']],[[w[0],90]+list(w[2:]) for w in l['g']];melhorT.append((k_[id(l)],' '.join(w[0] for w in l['t'])[:60],' '.join(w[0] for w in l['g'])[:60]))
LIVRO,FORMA=Counter(),Counter();ali={}
for k,p in pags.items():
    for i,l in enumerate(p['ls']):
        g,t=[w[0] for w in l['g']],[w[0] for w in l['t']]
        if not g:continue
        inv=alinhar(t,g); ali[k,i]=alinhar(g,t)
        for a,b in zip(g,ali[k,i]):
            c=partes(a)[1]
            if len(b)==1 and dobra(partes(b[0])[1])==dobra(c) and not a.endswith('-'):LIVRO[dobra(c)]+=1
            if len(b)==1 and partes(b[0])[1]==c:FORMA[c.lower()]+=1
import cv2
from functools import lru_cache
@lru_cache(3)
def imagem(k):return cv2.imread(str(N/f'im/{k}.png'),0)
def virgula(k,l,w,nx):
    im=imagem(k);x0,x1=w[2]+w[4]-3,nx[2]+3
    if not 14<x1-x0<80:return False
    z=(im[l['y']-6:l['y']+32,x0:x1]<110).astype('uint8');n,_,s,_=cv2.connectedComponentsWithStats(z)
    return any(a[2]<=13 and 10<=a[3]<=24 and a[4]>=38 and a[0]>0 and a[0]+a[2]<x1-x0 for a in s[1:])
def conhece(w):
    d=dobra(w)
    if not d:return 0
    if d.isdigit():return .5
    if len(d)==1:return 1 if w in'aeoyuAEOYUáéóúÁÉÓ' else .1
    if LIVRO[d]>=3:return 1
    v=ES.get(d,0)+2*LA.get(d,0)
    return .9 if v>=4 else .7 if v>=1 else .35 if LIVRO[d] else 0
toks=[];st=Counter()
for k in sorted(pags,key=lambda k:(k[0],int(k[1:]))):
    for li,l in enumerate(pags[k]['ls']):
        g,t=l['g'],l['t'];ws=[]
        if not g: ws=[dict(f=w[0],bx=w[2:6],c=w[1],src='t') for w in t];st['linha só T']+=1
        else:
            A=ali[k,li];us=0;tt=[w[0] for w in t]
            # posição em t de cada palavra de g
            pos=0;ix=[]
            for b in A:
                if b:
                    while pos<len(tt) and tt[pos:pos+len(b)]!=b:pos+=1
                    ix.append((pos,pos+len(b)));pos+=len(b)
                else:ix.append(None)
            ult=-1
            for q,(w,b) in enumerate(zip(g,A)):
                r=ix[q]
                if r:
                    for z in range(ult+1,r[0]):       # palavra que o Google pulou
                        c=partes(tt[z])[1]
                        if l.get('corte') or t[z][1]>70 and conhece(c)>=.9 and len(c)>2 and not any(c in x[0] for x in g[max(0,q-2):q+2]):ws.append(dict(f=tt[z],bx=t[z][2:6],c=t[z][1],src='t'));st['inserida']+=1
                    ult=r[1]-1
                a,c,e=partes(w[0]);f=w[0];cf=90
                if not b:
                    nx=partes(g[q+1][0])[1] if q+1<len(g) else ''
                    if c and len(c)<len(nx) and nx.lower().startswith(c.lower()) and conhece(c)<1 or not c and not re.search('[—-]',w[0]):st['eco']+=1;continue
                    cf=60
                elif len(b)==1:
                    ta,tc,te=partes(b[0]);cf=t[r[0]][1]
                    if tc!=c:
                        if dobra(tc)==dobra(c):
                            cf=90
                            if FORMA[tc.lower()]>2*FORMA[c.lower()]+1:f=a+tc+e;st['acento']+=1
                        elif not(not tc) and not(e.startswith('-') or te.startswith('-')) :
                            kg,kt=conhece(c),conhece(tc)
                            if kt>kg+.3 and cf>35:f=a+tc+e;st['T vence']+=1
                            elif kg>=.9:cf=80
                            else:cf=min(cf,50)
                    else:cf=max(cf,90)
                    if c and c==tc and not e and te in(',',';',':','?','!') and q<len(g)-1 and cf>=90 and (te in'?!' or te==',' and virgula(k,l,w,g[q+1]) or te in':;' and 27<g[q+1][2]-w[2]-w[4]<90):f+=te;st['pont']+=1
                    if not a and ta in('¿','¡','«'):f=ta+f;st['abre']+=1
                else:
                    x=[partes(y)[1] for y in b]
                    if dobra(''.join(x))==dobra(c) and all(x) and min(conhece(y) for y in x)>=.9 and conhece(c)<1:f=' '.join(b);st['separa']+=1
                ws.append(dict(f=f,bx=w[2:6],c=cf,ig=bool(len(b)==1 and partes(b[0])[1]==c),pt=f.endswith(tuple(',.;:?!')) and not e))
            for z in range(ult+1,len(tt)):
                c=partes(tt[z])[1]
                if l.get('corte') and ult>=0 or ult>=0 and t[z][1]>70 and conhece(c)>=.9 and len(c)>2 and not any(c in x[0] for x in g[-2:]):ws.append(dict(f=tt[z],bx=t[z][2:6],c=t[z][1],src='t'));st['inserida']+=1
        if ws and re.fullmatch(r'[—-]',ws[-1]['f']) and len(ws)>1:ws.pop();ws[-1]['f']=re.sub(r'\W*$','',ws[-1]['f'])+'-'
        for i,w in enumerate(ws):toks.append(dict(w,k=k,li=li,col=l['col'],pri=i==0,ult=i==len(ws)-1))
toks.sort(key=lambda w:w['col'])     # corpo, latim e castelhano seguidos, cada um por si
# fim de linha: hífen perdido; palavras coladas
for i,w in enumerate(toks[:-1]):
    if w['ult'] and toks[i+1]['col']==w['col']:
        a,c,e=partes(w['f']);n=partes(toks[i+1]['f'])[1]
        if not e and c and conhece(c)<.7 and conhece(c+n)>=.9 and n[:1].islower():w['f']+='-';st['hífen']+=1
for i,w in enumerate(toks):
    w['hif']=bool(w['ult'] and w['f'].endswith('-'))
    a,c,e=partes(w['f'])
    if len(c)>4 and ' ' not in c and not w.get('ig') and not w['hif'] and not(i and toks[i-1]['hif']) and conhece(c)<.7 and c.isalpha():
        ops=[(min(conhece(c[:j]),conhece(c[j:])),min(LIVRO[dobra(c[:j])],LIVRO[dobra(c[j:])]),j) for j in range(1,len(c))]
        m=max(ops)
        if m[0]>=1 and m[1]>=8 and (min(m[2],len(c)-m[2])>1 or c[:1] in'yáó' or c[-1:] in'yáó'):w['f']=a+c[:m[2]]+' '+c[m[2]:]+e;st['descola']+=1
from functools import lru_cache
DOIS='de la el en se lo le no si su al un me mi tu te ni os ya es ha he va da yo tí fe vi dé sé tú él mí ó'.split()
@lru_cache(None)
def segm(c):
    if not c:return (0,())
    best=(-99,())
    for q in range(1,len(c)+1):
        p=c[:q];d=dobra(p)
        if len(p)==1 and p not in 'yáóéYÁÓÉ' or len(p)==2 and p.lower() not in DOIS:continue
        if LIVRO[d]<6 and not(len(p)>4 and conhece(p)>=.9) or len(p)==2 and LIVRO[d]<25:continue
        r=segm(c[q:]);s=r[0]-1
        if s>best[0]:best=(s,(p,)+r[1])
    return best
for i,w in enumerate(toks):
    f=w['f'].replace('_',' ')
    f=re.sub(r'(?<=[a-zá-ú])([?!;:,.])(?=[A-Za-zÁ-Úá-ú¿¡]{2})',r'\1 ',f) if not w['f'].isupper() else f
    ps=f.split(' ')
    for z,x in enumerate(ps):
        a,c,e=partes(x)
        if len(c)>5 and c.isalpha() and conhece(c)<.7 and w['col']!=1 and not w.get('ig') and not(w['hif'] and z==len(ps)-1) and not(i and z==0 and toks[i-1]['hif']):
            s=segm(c)
            if s[0]>-5 and len(s[1])>1:ps[z]=a+' '.join(s[1])+e;st['segm']+=1
    w['f']=' '.join(ps)
for w in toks:
    w['ok']=1 if re.fullmatch(r'\W*([A-Z]|\d+|SS|vers|cap|Psalm|Matth|Joan|Luc|Cor|Rom|Hebr|Eccli|Prov)\W*',w['f']) else min([conhece(partes(x)[1]) for x in w['f'].split()] or [0])
print(st)
print('T base',len(melhorT),*melhorT[:40],sep='\n  ')
print('faixas falsas',len(conta_falsa),conta_falsa)
v=(N/'velho_votar.py').read_text();v=v[v.index('# ---------- latim bíblico'):v.index('if __name__')]
v=v.replace('        if r < .4 and len(FD[f]) > 3: continue','        if r < .45 or not toks[fluxo[f][1][0]]["col"]==1 and r<.8: continue').replace('if " " in b[1]:','if " " in b[1] and b[0]<.9: continue\n            if " " in b[1]:')
v=v.replace("fluxo.append((q, [i], w.get(\"hif\", False)))","fluxo.append((q, [i], w.get(\"hif\", False)))")
exec(v)
for w in toks:
    if w.get('vul'):w['f']=re.sub(r'(?<!\w)&(?!\w)','et',w['f'])
print(len(toks),'palavras',len(trocas),'pela Vulgata')
# hífen: a palavra inteira conta para a dúvida
for i,w in enumerate(toks[:-1]):
    if w['hif']:
        j=next((j for j in range(i+1,min(i+30,len(toks))) if toks[j]['col']==w['col'] and toks[j]['pri']),None)
        if j:w['ok']=toks[j]['ok']=max(conhece(partes(w['f'])[1]+partes(toks[j]['f'].split(' ')[0])[1]),0)
toks.sort(key=lambda w:(w['k'][0],int(w['k'][1:]),w['li']))
json.dump([toks,{k:{q:p[q] for q in('a','b','H','W','cab','pe','sobra')}|{'ls':[{q:l[q] for q in('col','x','x2','y')} for l in p['ls']]} for k,p in pags.items()}],open(N/'palavras.json','w'),ensure_ascii=False)
if __name__=='__main__':
    import random;random.seed(2)
    print(' | '.join(f'{o}→{n}' for _,n,o in random.sample(trocas,min(90,len(trocas)))))
    d=[w for w in toks if w['ok']<.7];print(len(d));print(' | '.join(w['f'] for w in random.sample(d,min(150,len(d)))))
    print('sobras',[ (k,y,' '.join(w[0] for w in x)) for k,p in pags.items() for y,x in p['sobra']][:60])
    print('pés',Counter(p['pe'] for p in pags.values()).most_common(25))
