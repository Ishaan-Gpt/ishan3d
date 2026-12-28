"""python repair.py RAW --seg S3 --from A --to B : takes the thin line off the rim of the glass in looked-up pictures (made before fill.py was mended), and calms the grain in the oil of drawn ones"""
import sys,os,time; H=os.path.dirname(os.path.abspath(__file__)); A=sys.argv; opt=lambda k,d:A[A.index('--'+k)+1] if '--'+k in A else d; out=A[1]; seg=opt('seg','S3'); sys.path[:0]=[H,H+'/world']
import numpy as np,build as B,fill; from acts import SEG; from draw_who import WHO; from PIL import Image; from scipy.ndimage import gaussian_filter as gf,binary_dilation as bd,binary_erosion as be
a0,b0=SEG[seg]; lo,hi=int(opt('from',a0)),int(opt('to',b0)); s=B.setup(WHO[seg]); G=fill.Geo(720,1280); K={}
for l in open(f'{out}/log_{seg}.txt'):
    q=l.split()
    if q[0] in('WHOLE','FILL'): K[int(q[1])]=q[0]
rd=lambda f:np.asarray(Image.open(f'{out}/{f:04d}.jpg').convert('RGB')).astype(np.float64); st=np.ones((3,3),bool); dn=f'{out}/repaired_{seg}.txt'; D=set(open(dn).read().split()) if os.path.exists(dn) else set()
def nb_(f):
    c=a0+4*((f-a0)//4); g=min(c+4,b0); m=(c+g)//2; return (c,g) if f==m else ((c,m) if f<m else (m,g))
def wr(f,a): q=f'{out}/{f:04d}.part'; Image.fromarray((a.clip(0,255)+.5).astype('u1')).save(q,'JPEG',quality=97,subsampling=0); os.replace(q,f'{out}/{f:04d}.jpg'); open(dn,'a').write(f'{f}\n')
F=[f for f in range(lo,hi+1) if K.get(f)=='FILL' and os.path.exists(f'{out}/{f:04d}.jpg') and str(f) not in D]; F.sort(key=lambda f:(f-a0)//4*10+(0 if sum(nb_(f))/2==f and nb_(f)[1]-nb_(f)[0]>2 else 1)); n=0; t=time.time()
for f in F:
    a,b=nb_(f)
    if not(os.path.exists(f'{out}/{a:04d}.jpg') and os.path.exists(f'{out}/{b:04d}.jpg')) or f in(a,b): continue
    r,_,_,d=fill.between(G,f,a,b,rd(a),rd(b)); gl=G.get(f)[6]
    if gl is None: continue
    m=gl[3]>=0; band=bd(m,st,4)&~be(m,st,4); band&=(d<40)&~G.lost; w=np.minimum(gf(band.astype(float),1.),1)*band; w=np.clip(w*1.6,0,1)[...,None]; p=rd(f); wr(f,p*(1-w)+r*w); n+=1
if '--oil' in A:
    for f in range(lo,hi+1):
        if K.get(f)!='WHOLE' or not os.path.exists(f'{out}/{f:04d}.jpg') or str(f) in D: continue
        gl=G.get(f)[6]
        if gl is None: continue
        m=gl[3]>=0; p=rd(f); lowp=np.stack([gf(p[...,i],2.) for i in range(3)],-1); oil=m&(lowp[...,2]<.55*lowp[...,0])&(lowp[...,1]>.35*lowp[...,0]); dd=p-lowp; e=np.sqrt(gf((dd.mean(-1))**2,3.)); w=gf((oil*np.clip(1-(e-7)/5.,0,1)*np.clip(1-(np.abs(dd).max(-1)-28)/10.,0,1)),.7)[...,None]*.8; wr(f,p-dd*w); n+=1
print('REPAIRED',seg,n,'%.0f s'%(time.time()-t))
