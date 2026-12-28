"""python make.py OUT --seg S5[,S6]  [--from A --to B]     Draws a shot: every fourth picture is drawn whole. The ones between are looked up from their neighbours along the exact
motion; where the two neighbours disagree or neither saw a spot, that part (or the whole picture) is drawn after all. Colours are left ungraded (final.py grades)."""
import sys,os,time,json; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/world']
A=list(sys.argv); opt=lambda k,d:A[A.index('--'+k)+1] if '--'+k in A else d; out=A[1]; os.makedirs(out,exist_ok=True); os.makedirs(out+'/mv',exist_ok=True)
from acts import SEG
seg=opt('seg','S1'); a0,b0=SEG[seg]; a0=int(opt('from',a0)); b0=int(opt('to',b0)); T=float(opt('T',45)); W,Hh=720,1280
sys.argv=['draw',f'{out}/none_{seg}','--from',str(a0),'--to',str(b0)]; import draw as D; import numpy as np,lib,build as B,fill; from PIL import Image; from scipy.ndimage import gaussian_filter as gf,label,find_objects
s=D.s; G=fill.Geo(W,Hh); log=open(f'{out}/log_{seg}.txt','a'); pic={}
def rd(f):
    if f not in pic: pic[f]=np.asarray(Image.open(f'{out}/{f:04d}.jpg').convert('RGB')).astype(np.float64)
    return pic[f]
def wr(f,a): q=f'{out}/{f:04d}.part'; Image.fromarray((a.clip(0,255)+.5).astype('u1')).save(q,'JPEG',quality=97,subsampling=0); os.replace(q,f'{out}/{f:04d}.jpg'); pic[f]=a.astype(np.float64)
def draw(f,box=None):
    r=s.render; B.frame(f); s.cycles.seed=f; r.use_border=box is not None; r.use_crop_to_border=True
    if box: x0,y0,x1,y1=box; r.border_min_x=(x0+.3)/W; r.border_max_x=min((x1+.3)/W,1); r.border_min_y=(Hh-y1+.3)/Hh; r.border_max_y=min((Hh-y0+.3)/Hh,1)
    p=f'{out}/part_{f:04d}_{os.getpid()}.png'; o=sys.stdout; lib.render_strands(p,W,Hh,s.cycles.samples,keep=.04,strand=.3); a=np.asarray(Image.open(p).convert('RGB')).astype(np.float64); os.remove(p); return a
def boxes(bad):
    m=gf(bad.astype(float),2.5)>.45
    if not m.any(): return []
    g=gf(m.astype(float),6)>.03; L,n=label(g); R=[]
    for k,sl in enumerate(find_objects(L)):
        q=m[sl]&(L[sl]==k+1)
        if q.sum()<30: continue
        y,x=np.nonzero(q); R.append([max(x.min()+sl[1].start-20,0),max(y.min()+sl[0].start-20,0),min(x.max()+sl[1].start+21,W),min(y.max()+sl[0].start+21,Hh)])
    go=True
    while go:       # join boxes when one drawing is cheaper than two
        go=False
        for i in range(len(R)):
            for j in range(i+1,len(R)):
                u=[min(R[i][0],R[j][0]),min(R[i][1],R[j][1]),max(R[i][2],R[j][2]),max(R[i][3],R[j][3])]; ar=lambda b:(b[2]-b[0])*(b[3]-b[1])/W/Hh
                if ar(u)<ar(R[i])+ar(R[j])+.05: R[i]=u; R.pop(j); go=True; break
            if go: break
    return R
def say(*k): x=' '.join(map(str,k)); print(x,flush=True); log.write(x+'\n'); log.flush()
WT=[9.5]
def whole(f,why='key'):
    if os.path.exists(f'{out}/{f:04d}.jpg'): return
    t=time.time(); wr(f,draw(f)); WT[0]=.6*WT[0]+.4*(time.time()-t); say('WHOLE',f,'%.1f'%(time.time()-t),why)
def mid(f,a,b):
    if os.path.exists(f'{out}/{f:04d}.jpg'): return
    if str(f) in os.environ.get('FORCE','').split(',') or 177<=f<=193 or 836<=f<=852 or 386<=f<=399 or 676<=f<=720 or 100<=f<=128 or 860<=f<=884: return whole(f,'fingers')
    t=time.time(); r,miss,mv,d=fill.between(G,f,a,b,rd(a),rd(b)); R=boxes((d>(T if b-a<=2 else T*.6))|G.lost|(G.gl if G.gl is not None else False)); ar=sum((q[2]-q[0])*(q[3]-q[1]) for q in R)/W/Hh; t1=time.time()-t
    if ar*WT[0]+1.0*len(R)+.9>.85*WT[0]: return whole(f,'area %.2f'%ar)
    for q in R:
        x0,y0,x1,y1=q; p=draw(f,q); w=np.ones((y1-y0,x1-x0)); n=12
        for i in range(n):
            v=(i+.5)/n
            if y0>0: w[i]=np.minimum(w[i],v)
            if y1<Hh: w[-1-i]=np.minimum(w[-1-i],v)
            if x0>0: w[:,i]=np.minimum(w[:,i],v)
            if x1<W: w[:,-1-i]=np.minimum(w[:,-1-i],v)
        w=w[...,None]; assert p.shape[:2]==w.shape[:2],(p.shape,q); r[y0:y1,x0:x1]=r[y0:y1,x0:x1]*(1-w)+p*w
    wr(f,r); say('FILL',f,'%.1f'%(time.time()-t),'lookup %.1f parts %d area %.2f'%(t1,len(R),ar))
def motion(f,g):
    p=f'{out}/mv/{f:04d}.npy'
    if not os.path.exists(p): _,_,m,_=G.other(f,g,rd(f)); np.save(p,(m*(1 if g>f else -1))[::2,::2].astype(np.float16))
if '--boxtest' in A:
    F=draw(a0)
    for q in ([100,200,199,270],[333,411,560,702],[0,0,97,133],[611,1101,720,1280],[7,9,212,1279]): p=draw(a0,q); x0,y0,x1,y1=q; e={(dx,dy):np.abs(p[4:-4,4:-4]-F[y0+4+dy:y1-4+dy,x0+4+dx:x1-4+dx]).mean().round(2) for dx in(-1,0,1) for dy in(-1,0,1)} if p.shape[:2]==(y1-y0,x1-x0) else p.shape; print('BOX',q,e)
    sys.exit()
t0=time.time(); f=a0
while f<b0:
    g=min(f+4,b0); whole(f); whole(g); m=(f+g)//2
    if g-f>1:
        mid(m,f,g)
        if m-f>1: mid((f+m)//2,f,m)
        if g-m>1: mid((g+m)//2,m,g)
    for k in range(f,g+(g==b0)): motion(k,k+1 if k<b0 else k-1)
    pic={k:v for k,v in pic.items() if k==g}; f=g
say('SEG',seg,b0-a0+1,'pictures %.0f s'%(time.time()-t0))
