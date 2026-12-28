"""Hand and body skin in the picture layout of the body. hand picture = one hand (the other mirrors it); body picture = the rest."""
import sys; from where import WORK,SRC; from skin import *; from meshes import mh_uv; import json, imageio.v3 as iio
D=WORK+'/mh/'; HBOX=(.560,.765,.0,.205)   # u0,u1,v0,v1 of the hand used
srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-6,1)**(1/2.4)-.055)
def attrs():
    X=np.fromfile(D+'arr_base.Float32Array',np.float32).reshape(-1,3)[:13380]; Q=np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4).astype(int); n=np.zeros_like(X); a=np.cross(X[Q[:,2]]-X[Q[:,0]],X[Q[:,3]]-X[Q[:,1]]); [np.add.at(n,Q[:,k],a) for k in range(4)]; n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    m=np.fromfile(D+'arr_m1.Uint8Array',np.uint8).reshape(-1,4)[:13380,2:3]/255.; j=np.fromfile(D+'arr_m2.Uint8Array',np.uint8).reshape(-1,4)[:13380,1:2]/255.; return np.c_[X,n,m,j].astype(np.float32)
def pic(box,w):
    vt,fv,ft=mh_uv(); at=attrs(); u0,u1,v0,v1=box; t=np.array([[0,1,2],[0,2,3]]); T=fv[:,t].reshape(-1,3); U=vt[ft[:,t]].reshape(-1,3,2); U=(U-[u0,v0])/[u1-u0,v1-v0]; k=(U.max(1)>0).all(1)&(U.min(1)<1).all(1); return fill(raster(U[k],T[k],at,w)).astype(np.float32)
def lines(P):
    h=json.load(open(D+'hand.json')); g=lambda k,n:np.array(h[k],np.float32).reshape(-1,n); p=P.copy(); p[...,0]=np.abs(p[...,0]); wob=vnoise(P,330,5,2)*.0008; fold=np.zeros(P.shape[:2],np.float32); nail=fold.copy(); groove=fold.copy(); edge=fold.copy(); along=np.full(P.shape[:2],0,np.float32); moon=fold.copy()
    for i,(c,d,n) in enumerate(zip(g('uHc',4),g('uHd',3),g('uHn',3))):
        q=p-c[:3]; R=c[3]; ok=(q**2).sum(-1)<R*R*3; a=q@d+wob; s=q@n/R; pa=sm(s,-.05,.35); f=(np.exp(-(a/.00085)**2)+.55*np.exp(-((a-.0024)/.0007)**2))*pa
        if i not in(2,5,8,11): f=np.maximum(f,.5*sm(s,-.25,-.6)*(np.exp(-(a/.0006)**2)+.8*np.exp(-((a-.0024)/.0005)**2)+.8*np.exp(-((a+.0024)/.0005)**2)+.5*np.exp(-((a-.0044)/.0005)**2)+.5*np.exp(-((a+.0044)/.0005)**2)))
        fold=np.maximum(fold,np.where(ok,f,0))
    un=np.array(h['uPn'],np.float32); dp=np.ones_like(fold); ds=np.zeros_like(fold)
    for i,(a,b) in enumerate(zip(g('uPa',3),g('uPb',3))):
        q=p-a; q=q-un*(q@un)[...,None]; ab=b-a; ab=ab-un*(ab@un); t=np.clip(q@ab/(ab@ab),0,1); dd=np.linalg.norm(q-ab*t[...,None],axis=-1); w=(i%3+t)/3; k=dd<dp; ds=np.where(k,sm(w,0,.12)*sm(w,1.,.70),ds); dp=np.where(k,dd,dp)
    side=sm((p-np.array(h['uPm'],np.float32))@un,.002,.010); fold=np.maximum(fold,np.exp(-((dp+wob)/.0010)**2)*.62*ds*side)
    for c,d,n in zip(g('uNc',4),g('uNd',4),g('uNn',3)):
        q=p-c[:3]; z=q@n; ok=((q**2).sum(-1)<.0009)&(z>0); a=q@d[:3]/d[3]; s=q@np.cross(d[:3],n)/c[3]; f=np.abs(a*np.where(a>0,.86,1.))**2.6+np.abs(s)**2.6; F=lambda x:np.where(ok,x,0); nail=np.maximum(nail,F(sm(f,1.08,.92))); groove=np.maximum(groove,F(sm(f,.75,1.02)*sm(f,1.5,1.1)*sm(a,.95,.5))); edge=np.maximum(edge,F(sm(a,.82,.93)*sm(f,1.08,.92))); moon=np.maximum(moon,F(sm(a+.35*s*s,-.62,-.78)*sm(f,1.0,.85)))
    return fold,nail,groove,edge,moon,side
def paint_body(p,out,seed=0,w=4096):
    lut=Lut(p.get('pheo',.35),p.get('yellow',0.),dull=p.get('dull',0.)); rng=np.random.default_rng(seed+77); r=p.get('red',1.)
    for tag,box,wf in (('hand',HBOX,w),('body',(0,1,0,1),2048)):
        a=pic(box,1024); P=a[...,:3]; hand=tag=='hand'; W=wf; low=vnoise(P,55,seed+1,3); mid=vnoise(P,190,seed+2,3); tip=a[...,6]; kn=a[...,7]
        B=1+p.get('mottle',1.)*(.22*low+.16*mid)+r*(.55*tip+.40*kn); M=1+p.get('mottle',1.)*(.09*low+.08*vnoise(P,260,seed+4,2))
        if hand:
            a2=up(a,2048); P2=a2[...,:3]; fold,nail,groove,edge,moon,_=lines(P2); h=json.load(open(D+'hand.json')); nr=a[...,3:6].copy(); nr[...,0]*=np.sign(P[...,0]); palm=sm(nr@np.array(h['uPn'],np.float32),-.15,.45); M=M*(1-.62*palm)+.18*kn*(1-palm); B=B*(1+.42*palm); vein=np.exp(-(vnoise(P*[1.,1.,.45],85,seed+6,1)/.10)**2)*(1-palm)*sm(kn,.5,.1)*.5
            U=lambda x:up(x.astype(np.float32),W); fold,nail,groove,edge,moon=map(U,(fold,nail,groove,edge,moon)); palm,vein=U(palm),U(vein)
        else: U=lambda x:up(x.astype(np.float32),W); fold=nail=groove=edge=moon=palm=vein=np.zeros((W,W),np.float32)
        px=(.205*2.35 if hand else 2.35)*1000/W   # mm a pixel, near enough
        mel=p['melanin']*U(M); blood=p['blood']*U(B); blood=blood*(1+.55*fold); mel=mel*(1+.35*fold*(1-palm)); col=lut(mel,blood); col=col*(1-vein[...,None]*np.array([.16,.10,.05])*.6)
        if hand:
            bed=lut(np.full((1,1),p['melanin']*.25+.002),np.full((1,1),.034))[0,0]; nc=bed*(1-moon[...,None]*.35)+np.array([.62,.50,.44])*moon[...,None]*.35; nc=nc*(1-edge[...,None])+np.array([.66,.60,.53])*edge[...,None]; col=col*(1-nail[...,None])+nc*nail[...,None]; col=col*(1-groove[...,None]*.22*(1-nail[...,None]))
        f1,f2,ri=worley(W,.8/px,seed+31); ln=-np.exp(-((f2-f1)*px/.09)**2)*.030; f1,f2,ri=worley(W,2.6/px,seed+32); ln2=-np.exp(-((f2-f1)*px/.16)**2)*.030
        if hand: ridge=np.sin(U(vnoise(P,60,seed+8,2))*70+U(P[...,2])*7000)*.006*palm
        H=(ln+ln2)*(1-nail)*(1-.6*palm)-fold*.16-groove*.12+nail*.05+vein*.05+(ridge*(1-nail) if hand else 0)
        rg=.52-.27*nail+.03*U(low)-.05*palm+.05*fold
        iio.imwrite(f'{out}_{tag}_col.png',(np.clip(srgb(col),0,1)*255+rng.uniform(0,1,(W,W))[...,None]).clip(0,255).astype(np.uint8),compress_level=1); iio.imwrite(f'{out}_{tag}_hgt.png',(np.clip(H/.5+.5,0,1)*65535).astype(np.uint16),compress_level=1); iio.imwrite(f'{out}_{tag}_rgh.png',(np.clip(rg,.1,.9)*255).astype(np.uint8),compress_level=1)
if __name__=='__main__':
    from people import PEOPLE; import time; t=time.time(); n=sys.argv[1]; paint_body(PEOPLE[n]['skin'],D+'sk_'+n,PEOPLE[n]['seed']); print(n,'hands and body',round(time.time()-t,1))
