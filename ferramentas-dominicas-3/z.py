import sys,cv2,numpy as np,json
def zonas(im):
    """[(tipo, y0, y1, x0, x1)] tipo c=corpo, l=col. latina, r=col. castelhana"""
    H,W=im.shape
    ink=(im<128).astype(np.uint8)
    # tira ciscos
    n,lab,st,_=cv2.connectedComponentsWithStats(ink,connectivity=8)
    keep=np.ones(n,bool); keep[st[:,4]<12]=False; keep[0]=False
    ink=keep[lab].astype(np.uint8)
    y1=int(H*.925); ink[y1:]=0
    cols=np.flatnonzero(ink.sum(0)>150); x0,x1=cols[0],cols[-1]
    a,b=int(x0+(x1-x0)*.36),int(x0+(x1-x0)*.62)
    L,R=ink[:,x0:a].sum(1)>0, ink[:,b:x1].sum(1)>0
    zs=[]; w=14
    # para cada janela de w colunas: linhas brancas
    cs=np.concatenate([np.zeros((H,1),int),np.cumsum(ink[:,a:b+w],1)],1)
    white=(cs[:,w:]-cs[:,:-w])==0     # H x posições
    usado=np.zeros(H,bool)
    while True:
        best=(0,0,0,0)
        run=np.zeros(white.shape[1],int)
        for y in range(H):
            ok=white[y]&(not usado[y]); run=(run+1)*ok
            k=int(run.argmax())
            if run[k]>best[0]: best=(int(run[k]),y-int(run[k])+1,y+1,k)
        h,ya,yb,k=best
        if h<100: break
        usado[ya:yb]=True
        l=ink[ya:yb,x0:a+k].sum(1)>0; r=ink[ya:yb,a+k+w:x1+1].sum(1)>0
        if (l&r).sum()>.45*h: zs.append([ya,yb,a+k+w//2])
    zs.sort()
    g=[]
    for z in zs:
        if g and z[0]-g[-1][-1][1]<110 and abs(z[2]-g[-1][-1][2])<=22: g[-1].append(z)
        else: g.append([z])
    zs=[q for q in g if max(b-a for a,b,_ in q)>=230]
    return ink,x0,x1,y1,zs
if __name__=='__main__':
    for n in map(int,sys.argv[1:]):
        im=cv2.imread(f'img/p-{n:03d}.png',0); ink,x0,x1,y1,zs=zonas(im); print(n,im.shape,x0,x1,zs)

