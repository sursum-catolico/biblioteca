import sys,difflib,json
sys.path.insert(0,'scripts')
from testemunho import *
import aprender as A
from comum import livros
from paginas import ler
slug='ano-cristiano-01-enero'
todos={p.name:(p,m) for p,m in livros()}
freq=Counter(); 
for p,m in todos.values():
    if A.lingua(m)=='spa' and not m.get('traducao'):
        for n,t in ler(p): freq.update(w.lower() for w in PAL.findall(t))
txt=open('testemunhos/A069257100.txt',encoding='utf-8').read()
pag=dict(ler(todos[slug][0]))
# versão anterior às correções humanas
antes=dict(pag); rev=[]
com={}
for l in A.git("log","--no-merges","--format=%H %ae","--","livros/"+slug+"/paginas").splitlines():
    h,e=l.split(" ",1)
    if any(r in e for r in A.ROBOS): continue
    fs=[x for x in A.git("show","--name-only","--format=",h).split() if "/paginas/" in x]
    if len(fs)<=5:
        for f in fs: com.setdefault(f,[None,h])[0]=h
for f,(p,u) in com.items():
    n=int(Path(f).stem); rev.append(n); antes[n]=A.git("show",f"{p}^:{f}"); pag[n]=A.git("show",f"{u}:{f}")
ps=[(n,antes[n]) for n,_ in ler(todos[slug][0])]
ha=A.existem({w.lower() for _,t in ps for w in PAL.findall(t)}|set(freq),'spa') if True else set()
import subprocess
ws=sorted({w.lower() for _,t in ps for w in PAL.findall(t)}|set(freq))
r=subprocess.run(['hunspell','-i','utf-8','-l','-d','/tmp/la/package/index'],input='\n'.join(ws)+'\n',capture_output=True,text=True); print(r.stderr[:200])
la=set(ws)-set(r.stdout.split()); print('latim conhece',len(la),'de',len(ws),[w in la for w in ('poterat','cllos','jesils','sequuntur','el','cn')])
T=Testemunho(ps,txt,freq,lambda w:w in ha or w in la)
al=sum(i in T.mapa for i in range(len(T.a))); eq=sum(isinstance(T.mapa.get(i),list) and T.a[i]==T.b[T.mapa[i][0]] for i in range(len(T.a)))
print('palavras',len(T.a),'alinhadas',al,'iguais',eq)
cov=Counter(); tot=Counter()
for i,(n,_,_) in enumerate(T.nossas): tot[n]+=1; cov[n]+=i in T.mapa
ruim=[n for n in tot if cov[n]/tot[n]<.5]; print('páginas sem par',len(ruim),ruim)

def humano(n):
    wa=[(x.start(),x[0]) for x in PAL.finditer(antes[n])]; wd=PAL.findall(pag[n]); out=[]
    for t,i1,i2,j1,j2 in difflib.SequenceMatcher(None,[w for _,w in wa],wd,autojunk=False).get_opcodes():
        for i in range(i1,i2): out.append((*wa[i],wa[i][1] if t=='equal' else ' '.join(wd[j1:j2]) if i2-i1!=j2-j1 else wd[j1+i-i1]))
    return out
C=Counter()
for n in sorted(rev):
    for ini,w,h in humano(n):
        r=T.julgar(T.onde[n,ini]); k=r[0] if r else 'nada'; mud=h!=w
        x='revisor mudou' if mud else 'revisor deixou'
        if mud and r and r[1]==h: x+=' (igual)'
        C[k,x]+=1
        if k=='confirma' and mud or k=='sugere' and r[1]!=h: print(n,k,w,'| revisor',h,'| 1818',r[1:])
for k,v in sorted(C.items()): print(k,v)
# todas as dúvidas de janeiro
d=json.load(open('livros/'+slug+'/confianca.json')); D=Counter(); sug=[]; vistos=set()
for n,t in ps:
    toks=list(re.finditer(r'\S+',t)); k=0
    for x in d.get(str(n),{}).get('d',[]):
        for j in range(k,len(toks)):
            if toks[j][0]==x[0] and ((toks[j-1][0] if j else '')==x[1] or (toks[j+1][0] if j+1<len(toks) else '')==x[2]): break
        else: continue
        k=j+1
        ps_=[T.onde[n,toks[j].start()+q.start()] for q in PAL.finditer(toks[j][0])]
        rs=[T.julgar(i) for i in ps_]; vistos|=set(ps_)
        ks=[r[0] if r else 'nada' for r in rs]
        kk='sem letras' if not ks else 'sugere' if 'sugere' in ks else 'consulta' if 'consulta' in ks else 'nada' if 'nada' in ks else 'acento' if 'acento' in ks else 'confirma'
        D[kk]+=1
        if kk in('sugere','consulta','confirma'): sug.append((kk,n,x,[T.nossas[i][2] for i in ps_],rs))
print('dúvidas',sum(D.values()),D)
novos=[(T.nossas[i],T.julgar(i,False)) for i in range(len(T.a)) if i not in vistos]
novos=[x for x in novos if x[1] and x[1][0]=='sugere']; print('erros fora das dúvidas',len(novos))
import random; random.seed(3)
print([(x[0][0],x[0][2],x[1][1]) for x in random.sample(novos,50)])
pickle=__import__('pickle'); pickle.dump((sug,novos),open('/tmp/r.pkl','wb'))
