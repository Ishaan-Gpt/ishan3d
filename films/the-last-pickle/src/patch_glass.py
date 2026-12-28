"""python patch_glass.py RAW --seg S3 [--from --to] : draws the jar again in looked-up pictures where its rim came out rough"""
import sys,os,time; H=os.path.dirname(os.path.abspath(__file__)); src=open(H+'/make.py').read(); exec(src[:src.index("if '--boxtest'")])
K={}
for l in open(f'{out}/log_{seg}.txt'):
    q=l.split()
    if q[0] in('WHOLE','FILL'): K[int(q[1])]=q[0]
dn=f'{out}/glass_{seg}.txt'; D_=set(open(dn).read().split()) if os.path.exists(dn) else set(); calm=open(H+'/repair.py').read(); calm=calm[calm.index("m=gl[3]>=0; p=rd(f); lowp"):calm.index("; wr(f,p-dd*w)")]
lo,hi=int(opt('lo',a0)),int(opt('hi',b0))
for f in range(lo,hi+1):
    if K.get(f)!='FILL' or str(f) in D_: continue
    t=time.time(); gl=G.get(f)[6]
    if gl is None or not (gl[3]>=0).any(): continue
    y,x=np.nonzero(gl[3]>=0); b=[int(max(x.min()-14,0)),int(max(y.min()-14,0)),int(min(x.max()+15,W)),int(min(y.max()+15,Hh))]
    if b[2]-b[0]<20 or b[3]-b[1]<20: continue
    k=draw(f,b); r=rd(f).copy(); hh,ww=k.shape[:2]; yy,xx=np.mgrid[0:hh,0:ww]; w=np.minimum(np.minimum(xx+.5 if b[0]>0 else 99,ww-.5-xx if b[2]<W else 99),np.minimum(yy+.5 if b[1]>0 else 99,hh-.5-yy if b[3]<Hh else 99)); w=np.clip(w/9.,0,1)[...,None]; r[b[1]:b[3],b[0]:b[2]]=r[b[1]:b[3],b[0]:b[2]]*(1-w)+k*w
    if '--oil' in A: rd_,rd=rd,(lambda f:r); exec(calm); rd=rd_; r=p-dd*w
    wr(f,r); pic.clear(); open(dn,'a').write(f'{f}\n'); say('PATCH',f,'%.1f'%(time.time()-t),b)
