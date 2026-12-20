"""OCR por zonas: corpo, coluna latina (esq.) e coluna castelhana (dir.)."""
import cv2,numpy as np,json,subprocess,os,sys
from multiprocessing import Pool
from z import zonas
def bandas(v):
    r=[];i=0
    for y,k in enumerate(list(v)+[False]):
        if k and not i: i=y+1
        if not k and i: r.append((i-1,y)); i=0
    return [b for b in r if b[1]-b[0]>6]
def segs(im,sem=False):
    H,W=im.shape
    ink,x0,x1,y1,zs=zonas(im)
    if sem: zs=[]
    # borda escura: componente muito alto
    n,lab,st,_=cv2.connectedComponentsWithStats(ink)
    for i in range(1,n):
        if st[i,3]>350: ink[lab==i]=0
    pb=[(a,b) for a,b in bandas(ink[:,max(0,x0):x1].sum(1)>2) if b-a>15 and ink[a:b,x0:x1].any(0).sum()>60]
    H1=pb[0][1] if pb and pb[0][1]<235 else 0
    out=[]  # (tipo,ya,yb,gx)
    for q in zs:
        ya,yb=q[0][0],q[-1][1]
        gx=lambda y:min(q,key=lambda t:0 if t[0]<=y<t[1] else min(abs(y-t[0]),abs(y-t[1])))[2]
        sub=ink[ya:yb,x0:x1+1]; ini=None; partes=[]; visto=ya>170
        for a,b in bandas(sub.sum(1)>2):
            xs=np.flatnonzero(sub[a:b].sum(0)); g=gx(ya+(a+b)//2)-x0
            central=b-a<75 and xs[0]>50 and xs[-1]<(x1-x0)-50 and xs[0]<g-20 and xs[-1]>g+20
            pri=ya+b<=H1+4
            if central or pri:
                if ini is not None: partes.append(ini); ini=None
            elif ini is None: ini=[ya+a,ya+b]
            else: ini[1]=ya+b
        if ini: partes.append(ini)
        for a,b in partes:
            # largura da calha
            w=max((lambda s:max([d-c for c,d in bandas(s)] or [0]))(np.array(ink[a:b,max(0,gx((a+b)//2)-60):gx((a+b)//2)+60].sum(0)==0)),0)
            if b-a>=300 or (w>=20 and b-a>=70): out.append(('c2',a-6,b+6,[(max(a-6,t[0]),min(b+6,t[1]),t[2]) for t in q]))
    out.sort(); r=[];y=0
    for s in out:
        if s[1]>y+20: r.append(('c',y,s[1],None))
        r.append(s); y=s[2]
    if y<y1-25: r.append(('c',y,y1,None))
    return ink,x0,x1,r
def tes(img,lang,td,psm):
    ok,buf=cv2.imencode('.png',cv2.copyMakeBorder(img,30,30,30,30,cv2.BORDER_CONSTANT,value=255))
    t=subprocess.run(['tesseract','-','-','-l',lang,'--psm',str(psm),'--tessdata-dir',td,'-c','tessedit_create_tsv=1','--dpi','300'],input=buf.tobytes(),capture_output=True,env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.decode()
    L={}
    for l in t.splitlines():
        c=l.split('\t')
        if len(c)<12 or c[0]!='5' or not c[11].strip(): continue
        L.setdefault(tuple(map(int,c[2:5])),[]).append([c[11],float(c[10]),int(c[6])-30,int(c[7])-30,int(c[8]),int(c[9])])
    return list(L.values())
def pagina(a):
    n,td=a
    im=cv2.imread(f'img/p-{n:03d}.png',0); ink,x0,x1,r=segs(im,n in(6,71,86,125,313))
    clean=im.copy(); clean[cv2.dilate(ink,np.ones((5,5),np.uint8))==0]=255
    z=[]
    xa,xb=max(0,x0-70),min(im.shape[1],x1+60)
    for t,a_,b,q in r:
        a_=max(0,a_)
        if t=='c':
            if not ink[a_:b].any(): continue
            ls=tes(clean[a_:b,xa:xb],'spa+lat',td,6)
            z.append(['c',[[[w[0],w[1],w[2]+xa,w[3]+a_,w[4],w[5]] for w in l] for l in ls]])
        else:
            e,d=clean[a_:b].copy(),clean[a_:b].copy()
            for y in range(a_,b):
                g=min(q,key=lambda t:0 if t[0]<=y<t[1] else min(abs(y-t[0]),abs(y-t[1])))[2]
                e[y-a_,g:]=255; d[y-a_,:g]=255
            for k,m,lang in(('l',e,'lat'),('r',d,'spa')):
                ls=tes(m[:,xa:xb],lang,td,6)
                z.append([k,[[[w[0],w[1],w[2]+xa,w[3]+a_,w[4],w[5]] for w in l] for l in ls]])
    return n,{'dim':im.shape[::-1],'x':[int(x0),int(x1)],'z':z}
if __name__=='__main__':
    td,out=sys.argv[1:3]
    ps=list(map(int,sys.argv[3:])) or range(1,322)
    with Pool(2) as p: R=dict(p.imap_unordered(pagina,[(n,td) for n in ps]))
    if ps and os.path.exists(out): R={**json.load(open(out)),**{str(k):v for k,v in R.items()}}
    json.dump(R,open(out,"w"),ensure_ascii=False,default=int)
