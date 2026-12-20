from gerar import *
from mapa import seq
c=0
for t in(1,2,3,4):
    for f,n in seq(t):
        B,ls=blocos(f'{f}{n}');ok={id(l) for b in B if b[0]!='p' for l in b[1]}
        hs={l['y'] for b in B if b[0]=='h3' for l in b[1]}
        for i,l in enumerate(ls):
            if l['y'] in hs:continue
            g=l['y']-ls[i-1]['y'] if i else 99
            if re.match(r'\W*(La|El|Las)?\s*(segunda |primera )?([Oo]raci|Ep[ií]st|Evang)\w*.*(misa|sigu|cap|carta|tomad|sacad|segun)',l['tx']) and (g>45 or l['col']) and not(l['col']==0 and g<47):
                c+=1;nx=ls[i+1] if i+1<len(ls) else None
                print(f,n,'col',l['col'],'gap',g,'x',l['x']-l['ini'],'fim',l['fim']-l['x2'],l['tx'][:90],'|| prox',nx and (nx['col'],nx['y']-l['y'],nx['tx'][:50]))
print(c)
