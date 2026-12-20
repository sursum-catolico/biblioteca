import json,re,statistics as st,sys,unicodedata
from collections import defaultdict
from pathlib import Path
N=Path('/home/claude/n')
toks,P=json.load(open(N/'palavras.json'))
PL=defaultdict(list)
for w in toks:PL[w['k'],w['li']].append(w)
def pag(k):
    p=P[k];ls=[]
    for i,l in enumerate(p['ls']):
        ws=PL.get((k,i))
        if not ws:continue
        if all(w.get('src')=='t' for w in ws) and (sum(w['ok']>=.7 and len(re.sub(r'\W','',w['f']))>1 for w in ws)<.5*len(ws) or sum(w['c'] for w in ws)/len(ws)<45) and len(' '.join(w['f'] for w in ws))<60:continue
        if re.fullmatch(r'[\W\d_]*',' '.join(w['f'] for w in ws)) and l['col']==0:continue
        x=min(l['x'],ws[0]['bx'][0]) if ws[0]['bx'][0]>l['x']-260 else l['x']
        ls.append(dict(l,ws=ws,x=x,tx=' '.join(w['f'] for w in ws)))
    larg=[l for l in ls if l['col']==0 and l['x2']-l['x']>900]
    for c in(0,1,2):
        g=[l for l in ls if l['col']==c]
        for l in g:
            if c==0:
                v=sorted(o['x'] for o in larg if abs(o['y']-l['y'])<500) or [p['a']]
                f=sorted(o['x2'] for o in larg if abs(o['y']-l['y'])<500) or [p['b']]
                l['ini']=v[len(v)*2//5];l['fim']=f[len(f)//2]
            else:
                v=sorted(o['x'] for o in g if abs(o['y']-l['y'])<330);l['ini']=v[len(v)//3];l['fim']=9999
    return ls
SEC=[(r'^\W*REFLE',"### Reflexiones"),(r'^\W*MEDITACI',"### Meditacion"),(r'^\W*PROP[OÓ]SITO',"### Propósitos")]
CORR=[(r'^\W*JACULATORIAS[\s.:,—-]*',"### Jaculatorias"),(r'^\W*P[uUvV][nN][tT][oO]\s+(?:Primero\.\s*)?PR[IE]\s?MERO[\s.:,—-]*',"### Punto primero"),(r'^\W*P[uUvV][nN][tT][oO]\s+SEG[UV]NDO[\s.:,—-]*',"### Punto segundo"),(r'^\W*P[uUvV][nN][tT][oO]\s+TERCERO[\s.:,—-]*',"### Punto tercero")]
maius=lambda t:len(re.sub(r'[^A-ZÁÉÍÓÚÑÜ]','',t))>=.75*max(1,len(re.sub(r'[\W\d]','',t))) and len(re.sub(r'\W','',t))>2
def blocos(k):
    """[(tipo,[linhas],novo)] tipo: p corpo, 1 latim, 2 castelhano, h3, h4, dia, sec"""
    ls=pag(k) if k in P else [];B=[];i=0;med=False
    pos={id(l):n for n,l in enumerate(ls)}
    while i<len(ls):
        l=ls[i]
        if l['col']:
            j=i
            while j<len(ls) and ls[j]['col']:j+=1
            for c in(1,2):
                atual=None
                for m in ls[i:j]:
                    if m['col']!=c:continue
                    if atual is None or 20<m['x']-m['ini']<75:
                        atual=[str(c),[m],m['x']-m['ini']>20];B.append(atual)
                    else:atual[1].append(m)
            i=j;continue
        ant=ls[i-1]['y'] if i else -999
        tx=l['tx'];d=l['x']-l['ini'];f=l['fim']-l['x2'];centr=d>55 and f>40 and abs(d-f)<90
        s=next((h for r,h in SEC if re.match(r,tx)),None)
        if s and (centr or len(tx)<16 and d>55):B.append(['sec',[l],True,s]);med=s=="### Meditacion";i+=1;continue
        c=next(((re.match(r,tx,re.I),h) for r,h in CORR if re.match(r,tx,re.I)),None)
        if c:
            med=False;B.append(['sec',[l],True,c[1]]);l=dict(l,tx=tx[c[0].end():].strip(),corta=True);B.append(['p',[l],True]);i+=1;continue
        if med:B.append(['h4',[l],True]) if B[-1][0]!='h4' else B[-1][1].append(l);i+=1;continue
        if maius(tx) and (centr or len(tx)>25 or re.match(r'\W*(HIMNO|SECUENCIA|LETRILLAS)',tx)) and not re.match(r'\W*TANTUM',tx):
            if B and B[-1][0]=='dia' and l['y']-B[-1][1][-1]['y']<110:B[-1][1].append(l)
            else:B.append(['dia',[l],True])
            i+=1;continue
        # título antes de um trecho em duas colunas
        j=i
        while j<len(ls) and not ls[j]['col'] and j-i<4 and (j==i or ls[j]['y']-ls[j-1]['y']<52):j+=1
        tit=re.match(r'\W*((La|El|Las|Los|Una|Esta)\s+)?(segunda |primera )?([Oo]raci|Ep[ií]st|Evang|Lecci)',tx)
        fimpag=j==len(ls) or ls[j]['y']-ls[j-1]['y']>52
        if l['y']-ant>50 and (tit or re.search(r'sigu(e|iente)\W*$',ls[j-1]['tx'])) and not re.match(r'«',tx) and ((j<len(ls) and ls[j]['col'] and j-i<4) or tit and fimpag and j-i<4 and (centr or d>-8 and ls[j-1]['fim']-ls[j-1]['x2']>60 or l['y']-ant>60)) and (i or tit):
            if not all(q['x']-q['ini']>250 for q in ls[i:j]) :
                B.append(['h3',ls[i:j],True]);i=j;continue
        novo=20<d<330 and not(d>75 and not centr) or B and B[-1][0]!='p'
        if B and B[-1][0]=='p' and not re.search(r'[.?!:»)…;*]\W*$',B[-1][1][-1]['tx']):novo=False
        if B and B[-1][0]=='p' and not novo:B[-1][1].append(l)
        else:B.append(['p',[l],bool(20<d<100)])
        i+=1
    return B,ls
def texto(ls):return '\n'.join(l['tx'] for l in ls)
if __name__=='__main__':
    for k in sys.argv[1:]:
        B,_=blocos(k);print('=====',k)
        for b in B:print(f"[{b[0]}{'+' if b[2] else ''}] {b[3]+' ' if len(b)>3 else ''}"+texto(b[1]).replace('\n',' / '))
