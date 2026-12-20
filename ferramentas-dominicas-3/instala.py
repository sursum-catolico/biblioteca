import json,re,shutil,sys
from pathlib import Path
B=Path('/home/claude/biblioteca'); sys.path.insert(0,str(B/'scripts')); import confianca
W=Path('/home/claude/w'); P,novos=json.load(open(W/'final.json')); _,WS=json.load(open(W/'out.json'))
A=json.load(open(W/'best.json')); d=B/'livros/dominicas-3-semana-santa'; (d/'paginas').mkdir(parents=True,exist_ok=True)
shutil.copy(W/'f.pdf',d/'fonte.pdf'); g=open(W/'t.txt',encoding='utf8').read().split('\f')
P={k:v.replace('[latin]','[latín]') for k,v in P.items()}
def une(t):
    b=t.strip().split('\n\n'); i=0
    while i+3<len(b):
        k=[re.match(r'\[\w+\] ',x) for x in b[i:i+4]]
        if all(k) and k[0][0]==k[2][0] and k[1][0]==k[3][0]:
            b[i]+='\n'+b[i+2][k[2].end():]; b[i+1]+='\n'+b[i+3][k[3].end():]; del b[i+2:i+4]
        else: i+=1
    return '\n\n'.join(b)+'\n'
P={k:une(v) for k,v in P.items()}
textos={n:P.get(str(n)) or re.sub(r' {2,}',' ',re.sub(r'^ +','',g[n-1],flags=re.M)).strip()+'\n' for n in range(1,322)}
res={}
for n,t in textos.items():
    (d/'paginas'/f'{n:04d}.txt').write_text(t,encoding='utf-8')
    w,h=A[str(n)]['dim']; ws=[]; tem=set(t.split())
    if str(n) in WS:
        for p,c,x,y,a,b in WS[str(n)][0]:
            if p in tem: ws.append((p,c,round(1000*x/w),round(1000*y/h),round(1000*a/w),round(1000*b/h)))
    res[n]=(sum(q[1] for q in ws)/max(1,len(ws)),ws)
confianca.gravar(d,res,textos)
(d/'meta.yml').write_text(f'''titulo: Año Cristiano — Domínicas, tomo III. De Pasion á Sábado santo
autor: P. Juan Croisset, S.J.
autor_falecimento: 1738
tradutor: Dr. D. Joaquín Castellot; epístolas y evangelios, P. Juan Fernández de Roxas, O.S.A.   # † 1819 (Roxas); Castellot, séc. XVIII
edicao_origem: Madrid, Imprenta de la Real Compañía, 1804, tomo III — exemplar digitalizado por Google Books
idioma: spa+lat
status: automatico    # automatico | corrigido | revisado
descricao: Exercicios devotos para todos los domingos, dias de quaresma y fiestas movibles. Este tomo va del domingo de Pasion al Sábado santo — historia y misterio de cada dia, epístola con reflexiones, evangelio, meditacion, jaculatorias y propósitos.
paginas_ignorar: 1-2, 318-321   # rosto e índice
# As páginas foram montadas à parte (OCR por colunas; ver o ramo dominicas-ferramentas): sem cabeçalhos; os trechos em duas colunas
# levam "[latín]" e "[castellano]" no começo. A página continua o parágrafo da anterior, a não ser que esteja na lista.
paginas_prontas: true
paginas_novo_paragrafo: {', '.join(map(str,novos))}
''',encoding='utf-8')
