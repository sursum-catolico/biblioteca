"""Uma página: palavras do Tesseract em linhas, com as duas colunas separadas."""
import csv,html,re,statistics as st,sys
from pathlib import Path
import cv2,numpy as np
N=Path('/home/claude/n')
def tess(k):
    o=[]
    for r in (N/f'tess/{k}.tsv').read_text().splitlines()[1:]:
        c=r.split('\t')
        if c[0]=='5' and c[11].strip(): o.append(dict(t=c[11],x=int(c[6]),y=int(c[7]),w=int(c[8]),h=int(c[9]),c=float(c[10]),l=tuple(map(int,c[2:5]))))
    return o
def zonas(ink):
    """[(y0,y1,x do corredor)] das faixas impressas em duas colunas"""
    H,W=ink.shape; xs=np.where(ink.sum(0)>25)[0]
    if len(xs)<50: return [],(0,W)
    # limites do corpo: colunas de pixels com tinta em muitas linhas
    den=ink.sum(0); q=np.where(den>den.max()*.25)[0]; a,b=q[0],q[-1]; m=(a+b)//2
    R=75; f=ink[:,m-R:m+R]
    rows=ink[:,a:b].sum(1)>2
    # linhas de texto: faixas de y com tinta
    lin=[];y=0
    while y<H:
        if rows[y]:
            z=y
            while z<H and rows[z]: z+=1
            if z-y>=8: lin.append((y,z))
            y=z
        else: y+=1
    # faixas coladas de várias linhas: janela fixa
    win=190; step=10; ok=np.zeros(H,bool); cx={}
    def corr(y0,y1):
        s=f[y0:y1].sum(0)<=1; best=(0,0);at=0
        for k,v in enumerate(list(s)+[False]):
            if v: at+=1
            else:
                if at>best[0]: best=(at,k-at/2)
                at=0
        return best
    for y in range(0,H-win,step):
        bl=ink[y:y+win,a:b]; h=(b-a)//2
        e=(bl[:,:h-R].sum(1)>2).mean(); d=(bl[:,h+R:].sum(1)>2).mean()
        if e<.45 or d<.45: continue
        g,c=corr(y,y+win)
        if g>=13: ok[y:y+win]=True; cx[y]=m-R+c
    z=[];y=0
    while y<H:
        if ok[y]:
            e=y
            while e<H and ok[e]: e+=1
            z.append([y,e]); y=e
        else: y+=1
    return [(p,q,cx) for p,q in z],(a,b)
def corredor(cx,y):
    k=min(cx,key=lambda v:abs(v+95-y)); return cx[k]
def pagina(k):
    im=cv2.imread(str(N/f'im/{k}.png'),0); ink=(im<90).astype(np.uint8)
    zs,(a,b)=zonas(ink); ws=tess(k)
    return im,ws,zs,(a,b)
if __name__=='__main__':
    for k in sys.argv[1:]:
        im,ws,zs,lim=pagina(k); print(k,im.shape,lim,[(p,q,sorted(set(int(v) for kk,v in c.items() if p<=kk<q))[:1]+sorted(set(int(v) for kk,v in c.items() if p<=kk<q))[-1:]) for p,q,c in zs], 'n',len(ws))
