from gerar import *
from mapa import seq
for t in(1,2,3,4):
    print('\n######## TOMO',t)
    for f,n in seq(t):
        B,ls=blocos(f'{f}{n}')
        for i,b in enumerate(B):
            if b[0] in('dia','h3','h4','sec'):
                s=b[3][4:] if b[0]=='sec' else texto(b[1]).replace('\n',' / ')
                nx=texto(B[i+1][1])[:60].replace('\n','/') if b[0]=='dia' and i+1<len(B) else ''
                if b[0]=='sec':print(f'{s[:14]}',end=' · ')
                else:print(f'\n{f}{n} [{b[0]}] {s[:230]}',f'>> {nx}' if nx else '',end=' ')
