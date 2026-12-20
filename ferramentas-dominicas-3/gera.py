"""Monta paginas/NNNN.txt a partir das duas leituras do Tesseract (best.json, fast.json),
do texto que vem no PDF (t.txt) e da Vulgata (só para conferir o latim das leituras)."""
import json,re,sys,glob,unicodedata,math
from difflib import SequenceMatcher as SM
from collections import Counter,defaultdict
A,B=[json.load(open(f)) for f in('best.json','fast.json')]
BIB,AC='/home/claude/biblioteca','/home/claude/ano-cristiano'
def sa(t): return ''.join(c for c in unicodedata.normalize('NFD',t) if unicodedata.category(c)!='Mn')
def core(w): return re.sub(r'^[\W_]+|[\W_]+$','',w)
def ch(w): return core(w).lower()
F=Counter()
for f in glob.glob(BIB+'/livros/ejercicio-*/paginas/*.txt')+glob.glob(BIB+'/livros/ano-cristiano-*/paginas/*.txt'):
    F.update(ch(w) for w in open(f,encoding='utf8').read().split())
own=Counter()
for R in(A,B):
    for p in R.values():
        for k,ls in p['z']:
            for l in ls: own.update(ch(w[0]).translate(str.maketrans('àèìòù','áéíóú')) for w in l)
google=defaultdict(list)
for i,p in enumerate(open('t.txt',encoding='utf8').read().split('\f'),1):
    google[i]=[core(w) for w in p.split()]; own.update(w.lower() for w in google[i])
def fr(w): w=ch(w); return F[w]+4*max(0,own[w]-2)
GR=str.maketrans('àèìòùÀÈÌÒÙ','áéíóúÁÉÍÓÚ')
# ---------- Vulgata
V={}
for b in json.load(open('vg_VulgClementine.json'))['books']:
    for c in b['chapters']: V[(b['name'],c['chapter'])]=[w for v in c['verses'] for w in re.findall(r"[^\W\d_]+",v['text'])]
def nl(w): 
    w=sa(w.lower()).replace('æ','e').replace('œ','e').replace('ae','e').replace('oe','e').replace('j','i').replace('v','u').replace('y','i')
    return re.sub(r'[^a-z]','',w)
Vv=Counter(nl(w) for ws in V.values() for w in ws)
Vn={k:[nl(w) for w in ws] for k,ws in V.items()}
tri=defaultdict(Counter)
for a,b in((26,27),): 
    for x in(V,Vn): x[('Matthew',a)]=x[('Matthew',a)]+x[('Matthew',b)]; x.pop(('Matthew',b))
for q,a,b in(('Mark',14,15),('Luke',22,23),('John',18,19)):
    for x in(V,Vn): x[(q,a)]=x[(q,a)]+x[(q,b)]; x.pop((q,b))
minus={w for ws in V.values() for w in ws if w[0].islower()}
for k,ws in Vn.items():
    for a in zip(ws,ws[1:],ws[2:]): tri[a][k]+=1
ETC=re.compile(r"^[^\w&]*(&.{0,2}|[€ÉE£].?|6?[6&]9?|69|9|8|€.{0,2}|E[S39])[^\w]*$")
# ---------- escolha entre leituras
def nota(w,lat):
    c=core(w[0])
    if not c: return -2+w[1]/100
    f=Vv[nl(c)] if lat else fr(c)
    return min(math.log(1+f),7)+w[1]/30
def junta(a,b,lat):
    ta,tb=[w[0] for w in a],[w[0] for w in b]; out=[]
    for op,i,j,k,l in SM(None,ta,tb,autojunk=False).get_opcodes():
        x,y=a[i:j],b[k:l]
        if op=='equal': out+=[[*w,1] for w in x]
        elif j-i==l-k: out+=[[*(u if nota(u,lat)+.3>=nota(v,lat) else v),0] for u,v in zip(x,y)]
        elif not y: out+=[[*w,0] for w in x if core(w[0]) or (w[1]>70 and w[0] in ',.;:?!') or (lat and ETC.match(w[0]))]
        elif not x: out+=[[*w,0] for w in y if core(w[0]) and w[1]>60 and (Vv[nl(w[0])] if lat else fr(w[0]))>5]
        else:
            m=lambda q:sum(nota(w,lat) for w in q)/len(q)
            out+=[[*w,0] for w in (x if m(x)+.3>=m(y) else y)]
    return sorted(out,key=lambda w:w[2])
def yc(l): return sum(w[3]+w[5]/2 for w in l)/len(l)
def linhas(n):
    r=[]
    for zi,(k,la) in enumerate(A[n]['z']):
        lb=[l for kb,q in B[n]['z'] if kb==k for l in q]
        for l in la:
            c=[m for m in lb if abs(yc(m)-yc(l))<16]
            r.append([k,zi,junta(l,c[0],k=='l') if c else [[*w,0] for w in l]])
        if k!='r' or 1:
            ys=[yc(l) for l in la]
            for m in lb:
                z0,z1=(min(ys)-45,max(ys)+45) if ys else (0,0)
                if ys and z0<yc(m)<z1 and all(abs(y-yc(m))>=16 for y in ys) and sum(fr(w[0])>20 or (k=='l' and Vv[nl(w[0])]>3) for w in m)>=3:
                    r.append([k,zi,[[*w,0] for w in m]])
    r.sort(key=lambda t:(t[1],yc(t[2])))
    if int(n) in PAR: r=parte(r,A[n]['x'],*PAR[int(n)])
    return r
PAR={**{q:(190,420) for q in (33,47,50,67,79,104,105,156,191,193,194,217,224,225,226,227,228,229,284,312)},62:(2000,2400),103:(2040,2400)}
def parte(r,x,ya,yb):
    '''linhas de duas colunas lidas como uma só: separa no vão do meio'''
    m=(x[0]+x[1])/2; out=[]; i=0
    def vao(l):
        c=[(b[2]-a[2]-a[4],(a[2]+a[4]+b[2])/2) for a,b in zip(l,l[1:]) if m-160<a[2]+a[4]<m+70]
        v=max(c or [(0,0)]); return v[1] if v[0]>=32 and l[0][2]<x[0]+45 and l[-1][2]+l[-1][4]>x[1]-230 else None
    while i<len(r):
        g=vao(r[i][2]) if r[i][0]=='c' and ya<yc(r[i][2])<yb else None
        if not g or LEI.match(re.sub(r'^\W+','',texto(r[i][2]))): out.append(r[i]); i+=1; continue
        e,d=[],[]
        while i<len(r) and r[i][0]=='c':
            l=r[i][2]; h=vao(l)
            so=len(l)<7 and (all(w[2]+w[4]<g+15 for w in l) or all(w[2]>g-15 for w in l))
            if not h and not so: break
            a=[w for w in l if w[2]<(h or g)-8]; b=[w for w in l if w[2]>=(h or g)-8]
            if a: e.append(['l',r[i][1],a])
            if b: d.append(['r',r[i][1],b])
            i+=1
        out+=e+d; partidas.append((x,[texto(q[2]) for q in e][:2],[texto(q[2]) for q in d][:2]))
    return out
partidas=[]
CAB=re.compile(r'DOM|PAS|L[UÚÜ]N|M[AÁ]R|MI[EÉ]R|JU[EÉ]V|VI[EÉ]R|S[AÁ]B|SANT|SEM|RAMOS|TABLA')
TIT=[(r'^N ?O ?T ?A\b','Nota'),(r'^R ?E ?F ?L ?E ?X','Reflexiones'),(r'^MED','Meditacion'),(r'^PUNTO PRI','Punto primero'),(r'^PUNTO SEG','Punto segundo'),
 (r'^PUNTO TER','Punto tercero'),(r'^JACUL','Jaculatorias para entre el dia'),(r'^P ?R ?O ?P ?[OÓ] ?S ?I','Propósitos')]
LEI=re.compile(r'^(La|El)\s+(oraci|ep[ií]st|evang|primera ep|segunda ep|pasion de)|^(Primera|Segunda) ep',re.I)
log=[]
def limpa_w(w,lat):
    t=w[0]
    if lat:
        if ETC.match(t) and not re.fullmatch(r'\d+[.,]?',t) or t in('69','&','9.','&9'): return '&'
        t=re.sub(r'^.{0,3}[cC]\.$','&c.',t) if len(t)<=5 and re.fullmatch(r"[&€ÉE£Cú69í5]{1,4}c\.",t) else t
        return t.translate(GR)
    t=t.translate(GR).replace('"','”') if t.endswith('"') else t.translate(GR)
    if re.fullmatch(r'[úúüáíéó&6ée]{1,2}c\.',t): t='&c.'
    if re.fullmatch(r'(&.|€.{1,2}|69|E[S9])',t): t='&'
    return t
def corrige(n,w):
    """palavra desconhecida: procura no texto do PDF a mesma palavra bem lida"""
    c=core(w); 
    if len(c)<4 or fr(c)>2 or not c.isalpha(): return w
    best=max(((SM(None,c.lower(),g.lower()).ratio(),g) for g in google[n] if abs(len(g)-len(c))<2 and fr(g)>8 and g.isalpha()),default=(0,''))
    return w.replace(c,best[1]) if best[0]>=.78 and (best[1][0].isupper()==c[0].isupper()) else w
def texto(ws): return re.sub(r'\s+([,.;:?!])',r'\1',' '.join(w[0] for w in ws if w[0]))
P={}
for n in range(3,318):
    s=str(n); x0,x1=A[s]['x']; L=linhas(s)
    nc=[w for k,_,l in L if k=='c' for w in l]
    # cabeçalho
    y0=min(yc(l) for _,_,l in L); cabs=[t for t in L if yc(t[2])<215 and (CAB.search(texto(t[2])) or len(re.sub(r'\W','',texto(t[2])))<14)]
    if not cabs: log.append((n,'sem cabeçalho',texto(L[0][2])[:50]))
    L=[t for t in L if t not in cabs]
    # palavra-guia
    def guia(t):
        l=[w for w in t[2] if core(w[0])]
        if not l: return True
        if re.search(r'\bT[o0]m\b',texto(l)): return True
        m=1640 if 0 else (x0+x1)/2
        lo,hi={'c':(x0,x1),'l':(x0,m),'r':(m,x1)}[t[0]]
        return l[-1][2]>lo+.55*(hi-lo) and l[0][2]>lo+.4*(hi-lo) and len(''.join(w[0] for w in l))<16
    ym=max(yc(l) for _,_,l in L)
    fora=[t for t in L if yc(t[2])>ym-40 and yc(t[2])>1950 and guia(t)]
    L=[t for t in L if t not in fora]
    prox=[nl(w[0]) for k,_,l in linhas(str(n+1)) for w in l if len(nl(w[0]))>1][:400] if n<317 else []
    while L:
        u=max(L,key=lambda t:yc(t[2])); l=[core(w[0]) for w in u[2] if core(w[0])]
        j=''.join(l)
        if yc(u[2])>1950 and len(l)<=3 and len(j)<14 and (not l or all(len(x)<3 or x.isupper() for x in l) or len(l[-1])>1 and any(p.startswith(nl(l[-1])) for p in prox[:12])) and u[2][0][2]>x0+60: L.remove(u); log.append((n,'pé tirado',j))
        else: break
    # título que a coluna partiu ao meio
    for t in [t for t in L if t[0]=='l' and LEI.match(texto(t[2]))]:
        r=[u for u in L if u[0]=='r' and u[1]>=t[1] and u[1]<=t[1]+1 and abs(yc(u[2])-yc(t[2]))<18]
        for u in r: t[2]+=u[2]; L.remove(u)
        for u in L:
            if u[1]==t[1]+1 and u[0]=='r': u[1]=t[1]
        t[0]='T'
        y=yc(t[2]); Z=[u for u in L if u[1]==t[1]]; i=L.index(Z[0])
        for u in Z: L.remove(u)
        ant=[u for u in Z if u is not t and yc(u[2])<y]; dep=[u for u in Z if u is not t and yc(u[2])>=y]
        L[i:i]=ant+[t]+dep
    for t in L:
        for w in t[2]:
            w.append(w[0]); w[0]=limpa_w(w,t[0]=='l')
            if t[0]!='l': w[0]=corrige(n,w[0])
        t[2]=[w for w in t[2] if core(w[0]) or w[0] in ('&',',','.',';',':','?','!','¿','¡','—') and w[1]>55]
    P[n]=dict(x=(x0,x1),L=[t for t in L if t[2]])
# ---------- latim contra a Vulgata
def alinha(a,b):
    """DP global-local: a (OCR) inteiro dentro de b"""
    m=len(b); D=[[0]*(m+1)]; T=[]
    sim={}
    def s(x,y):
        k=(x,y)
        if k not in sim: sim[k]=2 if x==y else (lambda r:3*r-1.7)(SM(None,x,y,autojunk=False).ratio()) if x and y and abs(len(x)-len(y))<5 else -1.5
        return sim[k]
    for x in a:
        p=D[-1]; c=[p[0]-1]; t=[1]
        for j in range(1,m+1):
            o=(p[j-1]+s(x,b[j-1]),p[j]-.8,c[j-1]-.8); q=max(range(3),key=lambda i:o[i]); c.append(o[q]); t.append(q)
        D.append(c); T.append(t)
    j=max(range(m+1),key=lambda j:D[-1][j]); i=len(a); r={}
    while i>0 and j>0:
        q=T[i-1][j]
        if q==0: i-=1;j-=1; r[i]=j
        elif q==1: i-=1
        else: j-=1
    return r
runs=[];cur=[]
for n in P:
    for t in P[n]['L']:
        if t[0]=='l': cur.append((n,t))
        elif t[0] in 'cT' and cur: runs.append(cur);cur=[]
if cur: runs.append(cur)
acc=defaultdict(Counter)
for r in runs:
    for n,t in r:
        for w in t[2]: 
            c=core(w[0])
            if Vv[nl(c)]: acc[nl(c)][c.lower()]+=1
def acentua(v):
    if len(v)<3: return v
    k=nl(v); o=[(q,x) for x,q in acc[k].items() if any(ch in 'áéíóúǽ' for ch in x) and sa(x)==sa(v.lower()).replace('æ','æ')]
    r=max(o)[1] if o else v.lower()
    return r.capitalize() if v[0].isupper() else r
troc=0
for r in runs:
    toks=[]   # [ [pedaços de palavra], norm ]
    for n,t in r:
        for w in t[2]:
            if not core(w[0]) and w[0]!='&': continue
            if toks and toks[-1][0][-1][0].rstrip('.').endswith(('-','—')) and toks[-1][0][-1] is not w and len(toks[-1][0])==1: toks[-1][0].append(w)
            else: toks.append([[w]])
    for t in toks: t.append('et' if t[0][0][0]=='&' else nl(''.join(x[0] for x in t[0])))
    a=[t[1] for t in toks]; c=Counter()
    for g in zip(a,a[1:],a[2:]): c.update(tri.get(g,{}).keys())
    ach=[k for k,v in c.most_common(3) if v>=3 and v>=c.most_common(1)[0][1]*.3]
    if not ach: 
        log.append((r[0][0],'latim sem capítulo (oração)',' '.join(a[:6]))); continue
    for k in ach[:2]:
        m=alinha(a,Vn[k]); ok=sum(a[i]==Vn[k][j] for i,j in m.items())
        if k==ach[0]: log.append((r[0][0],'VULG',k,f'{ok}/{len(a)}'))
        for i,j in m.items():
            if a[i]==Vn[k][j]:
                v=V[k][j]; w=toks[i][0][0]; c=core(w[0])
                if len(toks[i][0])==1 and c and len(c)==len(v):
                    q=''.join(y if y in 'æœ' and x in 'eéèñ' else x for x,y in zip(c.lower(),v.lower()))
                    w[0]=w[0].replace(c,q.capitalize() if c[0].isupper() or v[0].isupper() and v.lower() not in minus else q)
                elif c and v[0].isupper() and v.lower() not in minus: w[0]=w[0].replace(c,c[0].upper()+c[1:])
                if i+1 in m and m[i+1]==j+2 and Vn[k][j+1]=='et' and a[i]!='et' and a[i+1]==Vn[k][j+2]: toks[i][0][-1][0]+=' &'; troc+=1
                continue
            # vizinhança bem alinhada
            viz=[q for q in range(i-4,i+5) if q!=i and q in m and abs((m[q]-j)-(q-i))<=1]
            if sum(SM(None,a[q],Vn[k][m[q]]).ratio()>.6 for q in viz)<4: continue
            rt=SM(None,a[i],Vn[k][j]).ratio(); ws=toks[i][0]
            if rt<.45 and not(Vn[k][j]=='et' and len(a[i])<=2): continue
            if Vv[a[i]]>20 and all(w[6] for w in ws): continue   # leitura segura, variante do missal
            v=V[k][j]; nova='&' if v.lower()=='et' and not a[i].startswith('e') else acentua(v); troc+=1
            if len(ws)==1:
                o=ws[0][0]; fim=re.search(r'[,;:.?!]*$',o)[0]; ws[0][0]=nova+fim if core(o) else nova
            else:
                u,w=ws; fim=re.search(r'[,;:.?!]*$',w[0])[0]; cut=max(2,min(len(nova)-2,len(core(u[0]))))
                if len(nova)<4: continue
                if nova=='&': continue
                u[0]=nova[:cut]+'-'; w[0]=nova[cut:]+fim
            for w in ws: w[1]=max(w[1],80)
            a[i]=Vn[k][j]
print('trocas no latim',troc); print(len(partidas),*[p[1:] for p in partidas],sep='\n')
# ---------- páginas
DIAS={}
def par(t):
    t=re.sub(r'\s+([,.;:?!])',r'\1',t)
    return t
def esp(t):
    t=re.sub(r'(?<=[a-záéíóúñ,;:]) 4 (?=[a-záéíóúñA-ZÁ])',' á ',t); t=re.sub(r'(?<=[a-záéíóúñ,;:]) 6 (?=[a-záéíóúñ])',' ó ',t)
    t=re.sub(r'(?<![\w.])à?a(?= )','á',t); t=re.sub(r'(?<=[a-záéíóúñ,;:]) [oO](?= [a-záéíóúñ])',' ó',t)
    t=re.sub(r'(?<![\d.])(?<!capítulo)(?<!salmo)(?<!dia)(?<!del)(?<=[a-záéíóúñ,;:]) 3 (?=(él|la|los|las|sus?|un|una)\b)',' á ',t)
    t=t.replace('gii','gü').replace('GII','GÜ')
    t=re.sub(r'”(?=\n[a-záéíóúñ])|(?<=-)”|(?<=\n)“(?=[a-záéíóúñ])',' ',t); t=re.sub(r'[—–](?=\n)','-',t)
    t=re.sub(r'(?<=[a-záéíóúñ])\+(?=\n)','-',t)
    t=re.sub(r',(?=\s+(Por|Este|Esta|El|La|Los|Las|En|Qui|Si|No|Se|Pero|Es|Como|Quando|Y|Todo|Ved|Desde|Así|Aquí|Con|Un|Una|Su|Sus)\b)','.',t)
    t=re.sub(r' [b-df-nopq-tv-xz]$','',t,flags=re.M)
    t=re.sub(r'(?<=[¿¡(]) ','',t)
    t=re.sub(r'(^|[.?!,:”] ?) ?; ?(?=[\wÁÉÍÓÚÑ])',lambda m:(m[1].rstrip()+' ' if m[1].strip() else '')+'\0',t)
    def ab(m):
        r=re.search(r'[?!]',t[m.end():]); return '¡' if r and r[0]=='!' else '¿'
    t=re.sub('\0',ab,t)
    return t
ABR={'cap','caps','v','vers','lib','ps','pag','sto','sta','tom','dr','san'}
def lat(t):
    t=re.sub(r' *&\.?(\s*),',r', &\1',t); t=re.sub(r'([,;:.?!])\.+(?=\s)',r'\1',t); t=re.sub(r' *[—–] +',' ',t)
    t=re.sub(r',(?= ?[&]?\s?(Dixérunt|Dixit|Et|Ait|Et|Porr|Sin|Qui)\b)','.',t); t=re.sub(r'\b[Jj]e-\nsu','Je-\nsu',t).replace('Yesus','Jesus')
    t=re.sub(r'\bCb(?=r)','Ch',t); t=re.sub(r' {2,}',' ',t)
    return re.sub(r'& &','&',t)
def ponto(t):
    return re.sub(r'(?<![\w])([^\W\d_]+)\.(-?) (?=[a-záéíóúñ&])',lambda m:m[0] if m[1].lower() in ABR or m[1][0].isupper() and len(m[1])<7 else m[1]+m[2]+' ',t)
OUT={};WS={};notap=''
DIA={3:'Domingo de Pasion',22:'Lúnes de la semana de Pasion',38:'Mártes de la semana de Pasion',54:'Miércoles de la semana de Pasion',71:'Juéves de la semana de Pasion',
 86:'Viérnes de la semana de Pasion',108:'Sábado de la semana de Pasion',126:'Semana santa',131:'Domingo de Ramos',160:'Lúnes santo',175:'Mártes santo',201:'Miércoles santo',
 234:'Juéves santo',256:'Viérnes santo',291:'Sábado santo'}
jac=False
for n in P:
    x0,x1=P[n]['x']; bl=[]; prev=None; L=P[n]['L']
    esqs=sorted(t[2][0][2] for t in L if t[0]=='c'); 
    if n in DIA:
        nom=sa(DIA[n].split()[0]).upper()[:5]
        i=next((i for i,t in enumerate(L) if t[0]=='c' and nom in re.sub('[^A-Z]','',sa(texto(t[2]))) and len(texto(t[2]))<45),None)
        if i is None: log.append((n,'SEM TITULO DE DIA'))
        else:
            y=yc(L[i][2]); Y=y+130 if n in(3,22,38,54,71,86,108) else y+40
            i0=min(j for j,t in enumerate(L) if yc(t[2])>y-160 and (yc(t[2])>y-20 or sum(fr(w[0])>20 and len(core(w[0]))>2 for w in t[2])<2) or j==i)
            i1=i+1
            while i1<len(L) and yc(L[i1][2])<Y and (sum(len(core(w[0])) for w in L[i1][2])<30): i1+=1
            log.append((n,'DIA',[texto(t[2]) for t in L[i0:i1]],'->',texto(L[i1][2])[:50]))
            L[i0:i1]=[['D',0,L[i][2]]]
    for k,z,l in L:
        if k=='D': bl.append('# '+DIA[n]); prev='h'; jac=False; continue
        tx=texto(l); xi,xf=l[0][2],l[-1][2]+l[-1][4]
        if k in 'lr':
            p={'l':'[latin] ','r':'[castellano] '}[k]
            tx=re.sub(r'^[^\w¿¡(&]+','',tx)
            if prev==k and bl: bl[-1]+='\n'+tx
            else: bl.append(p+tx)
            prev=k; continue
        cen=xi>x0+70 and xf<x1-60 and abs((xi-x0)-(x1-xf))<130
        tu=re.sub(r'^[\W\d_]+','',tx); h=None
        if k=='T' or (LEI.match(tu) and xi>x0+25 and len(tu)<110 and (cen or len(tu)<75 and not re.search(r'\w-$',tu) and xf<x1-30)): h=tu.rstrip(' .,-:')
        elif cen or len(tu)<45 and tu[:4].upper()==tu[:4]:
            for rx,nome in TIT:
                if re.match(rx,sa(tu).replace('Ó','O')): h=nome
        if not h and k=='c':
            q=re.sub(r'[^A-Z]','',sa(tx)); 
            if len(re.findall(r'[a-z]',tx))<=4 and len(tx)<40:
                for rx,nome in((r'PROPOS[IL]TO','Propósitos'),(r'REF?LEXI','Reflexiones'),(r'MEDITAC','Meditacion'),(r'PUNTOPRI','Punto primero'),(r'PUNTOSEG','Punto segundo'),(r'JACULATO','Jaculatorias para entre el dia'),(r'^.?NOTA.?$','Nota')):
                    if re.search(rx,q): h=nome
        if h: bl.append('## '+h if h[:2] in('La','El') or h in('Nota','Reflexiones','Meditacion','Propósitos','Jaculatorias para entre el dia') else '### '+h); jac=h.startswith('Jac') if h else jac; prev='h'; continue
        if cen and prev in('h','t') and bl[-1].startswith(('## Medit','#### ','## La','## El')) :
            if bl[-1].startswith('#### '): bl[-1]+=' '+tu
            elif bl[-1].startswith('## Medit'): bl.append('#### '+tu)
            else: bl[-1]+=' '+tu.rstrip('.,')
            prev='t'; continue
        if cen: log.append((n,'centrada?',tx))
        tx=re.sub(r'^[»>*\s.:\-_’‘\']+(?=[\w¿¡(“”"«])','',tx); tx=re.sub(r'^["”*“]+\s*(?=\w)','“',tx)
        # margem local (pela inclinação da página)
        viz=[t[2][0][2] for t in L if t[0]=='c' and t[2] is not l and abs(yc(t[2])-yc(l))<260 and len(t[2])>5]
        marg=sorted(viz)[len(viz)//2] if viz else x0
        rec=xi-marg
        nt=next((b for b in reversed(bl) if b[0]=='#'),notap)=='## Nota'
        novo=(jac and rec<12 or not jac and not nt and 14<rec<140) and bool(bl) or prev in('h','t','l','r') or not bl
        if bl and jac and not novo and prev!='c': novo=True
        if novo and prev=='c' and bl and bl[-1][0] not in '#[':
            f=bl[-1].rstrip()
            if f[-1:] in '-,;' or (not jac and f[-1:].isalnum()) or tx[:1].islower(): novo=False
        tx=re.sub(r'^i (?=[A-ZÁ])','¡',tx); tx=re.sub(r'^á (?=(Con|Qu|Por|En|Es|No)\w* )','¿',tx)
        if novo: bl.append(tx)
        else: bl[-1]+='\n'+tx
        prev='c'
    notap=next((b for b in reversed(bl) if b[0]=='#'),notap)
    # primeira linha da página recuada = parágrafo novo
    L1=next((t for t in L),None); ini=False
    if L1 and L1[0]=='c' and not bl[0].startswith('#'):
        xs=[t[2][0][2] for t in L[1:8] if t[0]=='c' and len(t[2])>4]
        if xs: ini=14<L1[2][0][2]-sorted(xs)[len(xs)//2]<140
    OUT[n]=['\n'.join(ponto((lat if b.startswith('[latin]') else esp)(b).replace('\n',' \n ')).replace(' \n ','\n').split('\n')) if not b.startswith('#') else b for b in bl]
    WS[n]=([[w[0],w[1],*w[2:6]] for t in L for w in t[2]],ini)
json.dump([OUT,WS],open('out.json','w'),ensure_ascii=False)
for l in log: print(*l,sep=' | ')
