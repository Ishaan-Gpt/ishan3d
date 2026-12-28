"""Acting from intentions: where the feet stand, how the hips drive, what the hands hold, where the nose is tied. The body is solved round that.
All in Blender's world: metres, Z up, a person faces -Y. Every person is solved on their own bones (skel.py), so hands and feet land right on any body.
    a=Act(skel,seconds); a.key('pel',[(0,(0,0,0)),(.5,(0,.1,-.05))]) ; a.step('L',.3,(.1,.2)) ; a.hold('L',0,2,M,p,n,f,'grip') ; a.solve() ; a.save(f)"""
import numpy as np, json, os, sys
from scipy.spatial.transform import Rotation as Ro
nrm=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
mm=lambda A,B:np.einsum('...ab,...bc->...ac',A,B); mv=lambda A,v:np.einsum('...ab,...b->...a',A,v)
ss=lambda t,a,b:(lambda x:x*x*(3-2*x))(np.clip((np.asarray(t,float)-a)/max(b-a,1e-6),0,1))
mj=lambda u:(lambda x:x**3*(10-15*x+6*x*x))(np.clip(u,0,1))
def E(a):
    """yaw (left +), pitch (forward +), roll (toward her left +) in degrees -> turn"""
    a=np.atleast_2d(np.asarray(a,float)); return Ro.from_euler('ZXY',np.stack([a[:,0],a[:,1],a[:,2]],1),degrees=True).as_matrix()
def slerp(A,B,u):
    r=Ro.from_matrix(mm(np.swapaxes(A,-1,-2),B)).as_rotvec(); return mm(A,Ro.from_rotvec(r*np.reshape(u,(-1,1))).as_matrix())
def frame(a,b):
    a=nrm(a); b=nrm(b-a*(a*b).sum(-1,keepdims=True)); return np.stack([a,b,np.cross(a,b)],-1)
def gs(x,k):
    from scipy.ndimage import gaussian_filter1d as g; return g(x,k,axis=0,mode='nearest') if k>0 else x
def spring(x,f,z,fps=30,sub=6):
    """weight: the value follows its goal like a mass on a spring (f swings a second, z damping), with the lag taken back out"""
    if not f: return x
    n=len(x); lag=2*z/(2*np.pi*f)*fps; g=np.arange(n); y=np.stack([np.interp(np.clip(np.arange((n+12)*sub)/sub+lag-6,0,n-1),g,x[:,i]) for i in range(x.shape[1])],1); w=2*np.pi*f; p=y[0].copy(); v=0*p; o=np.zeros_like(y); dt=1/fps/sub
    for i in range(len(y)): v=v+dt*(w*w*(y[i]-p)-2*z*w*v); p=p+dt*v; o[i]=p
    return o[6*sub::sub][:n]
def keys(K,n,fps=30,t0=0.):
    """[(t, value[, seconds the move takes])]: every value is reached at t; without the third part the move starts at the key before"""
    t=t0+np.arange(n)/fps; K=sorted(K,key=lambda k:k[0]); v=np.atleast_1d(np.asarray(K[0][1],float)); out=np.tile(v,(n,1)); pv=v
    for a,b in zip(K,K[1:]): q=np.atleast_1d(np.asarray(b[1],float)); d=b[2] if len(b)>2 else b[0]-a[0]; out=out+mj((t-(b[0]-d))/max(d,1e-3))[:,None]*(q-pv); pv=q
    return out
NB=[None]      # a take that is made longer later keeps its old first NB frames of noise exactly
def noise(n,amp,f,seed,fps=30):
    if NB[0] and n>NB[0]: m=NB[0]; k=NB[0]; NB[0]=None; a=noise(m,amp,f,seed,fps); b=noise(n,amp,f,seed+977,fps); NB[0]=k; w=np.clip((np.arange(n)-(m-8))/7.,0,1)[:,None]; w=w*w*(3-2*w); return np.vstack([a,np.repeat(a[-1:],n-m,0)])*(1-w)+b*w
    r=np.random.default_rng(seed).normal(size=(n+60,np.size(amp))); r=gs(r,fps/f/4.4); return (r/np.maximum(r.std(0),1e-9))[30:30+n]*np.asarray(amp)
def mats(R,p): M=np.zeros((len(R),4,4)); M[:,:3,:3]=R; M[:,:3,3]=p; M[:,3,3]=1; return M
pt=lambda M,p:mv(M[:,:3,:3],np.broadcast_to(np.asarray(p,float),(len(M),3)))+M[:,:3,3]
F5=('Index','Middle','Ring','Pinky','Thumb')
POSE=dict(pliers=((58,38,26),(62,40,28),(64,40,28),(62,40,28),(4,4,8),1.),rest=((12,20,12),(18,27,16),(24,33,18),(30,36,18),(10,16,16),3.),open=((4,9,6),(6,11,8),(9,14,10),(9,16,10),(-6,2,4),5.),spread=((-4,6,4),(-3,7,5),(-3,8,6),(-5,8,6),(-16,-4,0),11.),claw=((14,40,26),(16,42,26),(18,42,26),(16,42,26),(2,22,22),9.),
  crown=((20,24,14),(18,26,16),(18,26,16),(20,26,16),(-2,14,14),6.),grip=((52,62,34),(56,66,36),(58,66,36),(58,64,34),(22,30,28),1.),fist=((62,80,46),(66,84,48),(68,84,48),(70,80,46),(20,34,40),0.),cup=((22,30,18),(24,32,18),(26,34,20),(26,34,20),(12,14,12),4.),flat=((2,5,3),(3,6,4),(4,7,4),(4,8,5),(4,6,6),2.),pinch=((44,42,14),(50,52,24),(40,50,26),(34,46,24),(26,16,16),3.),touch=((44,42,14),(22,30,16),(14,24,14),(8,20,12),(26,16,16),6.),point=((2,5,3),(58,76,44),(64,80,44),(66,76,42),(24,34,32),1.),wrap=((56,76,46),(60,80,46),(62,82,46),(62,80,46),(26,34,26),2.),rake=((24,30,20),(20,32,22),(20,32,22),(24,32,22),(4,22,20),15.),reach=((3,8,6),(6,12,8),(10,16,10),(14,20,12),(4,10,8),6.),flop=((20,26,14),(26,32,18),(32,38,20),(38,40,20),(8,12,12),2.))
class Skel:
    def __init__(s,f):
        d=json.load(open(f)); B=d['bones']; s.d=d; s.n=[]; 
        def add(b):
            s.n.append(b); [add(c) for c in B if B[c]['par']==b]
        add(next(b for b in B if B[b]['par'] is None)); s.i={b:k for k,b in enumerate(s.n)}; s.par=[s.i[B[b]['par']] if B[b]['par'] else -1 for b in s.n]; s.p=np.array([B[b]['p'] for b in s.n]); s.m={k:np.array(v) for k,v in d['marks'].items()}; p=s.at=lambda b:s.p[s.i[b]]; s.H={}
        for S,g in(('Left',1),('Right',-1)):
            f=nrm(p(S+'HandMiddle1')-p(S+'Hand')); k=nrm(np.cross(f,p(S+'HandIndex1')-p(S+'HandPinky1'))); c=nrm(p(S+'HandMiddle2')-p(S+'HandMiddle1'))-f; k=k*np.sign(k@c); s.H[S]=(f,k,np.linalg.norm(p(S+'HandMiddle1')-p(S+'Hand')))     # fingers' direction, out of the palm
        s.leg=[np.linalg.norm(p('LeftLeg')-p('LeftUpLeg')),np.linalg.norm(p('LeftFoot')-p('LeftLeg'))]; s.arm=[np.linalg.norm(p('LeftForeArm')-p('LeftArm')),np.linalg.norm(p('LeftHand')-p('LeftForeArm'))]
    def tip(s,S,pose,F):
        """where the fingertips are, seen from the palm's aiming point, in the resting hand's own axes (same curl as Act.arm)"""
        p=s.at; fw,nr,_=s.H[S]; g=1 if S=='Left' else -1; P5=POSE[pose]; out=[]
        for F_ in F:
            j=F5.index(F_); b=[p(f'{S}Hand{F_}{i}') for i in(1,2,3)]; d0=nrm(b[1]-b[0]); ax=nrm(np.cross(d0,nr)) if F_!='Thumb' else nrm(np.cross(d0,nrm(p(S+'HandRing1')-p(S+'HandIndex1'))+nr*.6)); side=P5[5]*(1.5,.3,-1.,-2.2,0)[j]*g; G=np.eye(3); q=b[0].copy(); seg=[b[1]-b[0],b[2]-b[1],(b[2]-b[1])*.86]
            for i in(0,1,2): an=P5[j][i]-(12 if F_!='Thumb' and i<2 else 0); T=Ro.from_rotvec(np.radians(an)*ax).as_matrix(); T=Ro.from_rotvec(-np.radians(side)*nr).as_matrix()@T if i==0 else T; G=G@T; q=q+G@seg[i]
            out.append(q)
        return S=='Left',np.mean(out,0)-(s.m['palm'+S[0]]+nr*.022)
def fk(S,D,root):
    n=len(root); P=np.zeros((n,len(S.n),3)); G=np.zeros((n,len(S.n),3,3))
    for i,b in enumerate(S.n): q=S.par[i]; G[:,i]=D[b] if b in D else (G[:,q] if q>=0 else np.eye(3)); P[:,i]=root if q<0 else P[:,q]+mv(G[:,q],S.p[i]-S.p[q])
    return P,G
class Act:
    SPR=dict(pel=(2.6,.62),pelr=(2.6,.6),che=(2.9,.55),hed=(3.8,.55),nose=(0,1))
    def __init__(s,skel,sec,who='maya',fps=30,at=(0,0,0),stance=.105,t0=0.):
        s.S=skel if isinstance(skel,Skel) else Skel(skel); s.fps=fps; s.n=int(round(sec*fps)); s.t0=t0; s.t=t0+np.arange(s.n)/fps; s.who=who; s.C={k:np.zeros((s.n,3)) for k in('pel','pelr','che','hed')}; s.base=keys([(0,at)],s.n); s.nose=None; s.holds=dict(L=[],R=[]); s.st=dict(L=[(-99,(stance,s.S.at('LeftFoot')[1]),8,0,0)],R=[(-99,(-stance,s.S.at('LeftFoot')[1]),-8,0,0)]); s.F={}; s.gz=[]; s.bl=[]; s.give=(.10,.16,.40); s.pole=dict(L=(.75,.25,-.6),R=(-.75,.25,-.6)); s.head_free=0.; s.hl=dict(L=np.zeros(s.n),R=np.zeros(s.n)); s.gl=[]; s.alive=1.; s.roof=None; s.sz=s.S.at('LeftUpLeg')[2]/.8133; s.sa=sum(s.S.arm)/.4792; s.z0=np.zeros(s.n)       # z0: height of the ground she acts on
    def key(s,ch,K,f=None,z=None): a,b=s.SPR.get(ch,(3,.6)); s.C[ch]=s.C[ch]*0+spring(keys(K,s.n,s.fps,s.t0),a if f is None else f,b if z is None else z,s.fps); return s
    def add(s,ch,x): s.C[ch]=s.C[ch]+x; return s
    def move(s,K,f=0,z=1.): s.base=spring(keys(K,s.n,s.fps,s.t0),f,z,s.fps); return s            # (x,y,yaw) of the place she acts in
    def pin(s,xyz,w=None): s.nose=np.asarray(xyz,float); s.nw=np.ones(s.n) if w is None else np.asarray(w,float); return s
    def step(s,k,t,xy,yaw=None,dur=.27,h=.055): s.st[k].append((t,xy,yaw if yaw is not None else (8 if k=='L' else -8),dur,h)); return s
    def heel(s,k,K,f=0,z=1.):
        for q in k: s.hl[q]=spring(keys(K,s.n,s.fps,s.t0),f,z,s.fps)[:,0]     # heel up by so many degrees round the ball of the foot (72: kneeling on tucked toes)
        return s
    def glide(s,a,b): s.gl.append((a,b)); return s     # between a and b the feet travel with the place she acts in (sliding on knees, being carried)
    def hold(s,k,a,b,M,p,n,f,pose='grip',pole=None,blend=.16,reach=True,bar=None,tip=None,br=.030): s.holds[k].append(dict(br=br,bar=bar,off=None if tip is None else s.S.tip('Left' if k=='L' else 'Right',pose,tip),a=a,b=b,M=M,p=p,n=n,f=f,pose=pose,pole=pole,bl=blend,reach=reach and not isinstance(M,str))); return s
    def Gb(s): return mats(E(np.stack([s.base[:,2],0*s.base[:,0],0*s.base[:,0]],1)),np.stack([s.base[:,0],s.base[:,1],s.z0],1))
    def live(s):
        """nobody is ever still: breath, weight that wanders from foot to foot, a head that keeps adjusting"""
        a=np.asarray(s.alive,float)*np.ones(s.n); 
        if s.alive_done if hasattr(s,'alive_done') else False: return
        s.alive_done=True; s.C['pel']=s.C['pel']*s.sz; s.st={k:[(q[0],(q[1][0]*s.sz,q[1][1]*s.sz)+tuple(q[1][2:]),)+tuple(q[2:]) for q in v] for k,v in s.st.items()}; k=sum(map(ord,s.who)); a=a[:,None]; t=s.t; f=.42+.03*(k%5); br=np.sin(2*np.pi*f*t+k)[:,None]; w=np.sin(2*np.pi*(.31+.02*(k%4))*t+k*1.7)[:,None]
        s.C['pel']=s.C['pel']+a*(noise(s.n,[.014,.012,.006],.7,k+1)+w*[.013,0,-.004]+br*[0,0,.003]); s.C['pelr']=s.C['pelr']+a*(noise(s.n,[2.,1.,1.],.6,k+2)+w*[1.5,0,1.6]); s.C['che']=s.C['che']+a*(noise(s.n,[2.2,1.4,1.5],.8,k+3)-br*[0,1.6,0]-w*[1.,0,1.3]); s.C['hed']=s.C['hed']+a*(noise(s.n,[2.6,1.9,2.],1.05,k+4)+br*[0,.8,0])
    def feet(s):
        G=s.Gb(); out={}; s.air={}
        for k in 'LR':
            q=sorted(s.st[k],key=lambda x:x[0]); w=lambda i,f:np.array([q[i][1][0],q[i][1][1],0.])
            # each foothold is fixed in the world at the moment it lands
            land=[]
            for (t0,xy,yaw,d,h) in q:
                f=int(np.clip(round((t0+d-s.t0)*s.fps),0,s.n-1)); f=max([f]+[int(np.clip(round((b-s.t0)*s.fps),0,s.n-1)) for a,b in s.gl if a<=t0+d<=b or (a<=s.t[f]<=b)]); g_=G[f,:3,:3]@np.array([xy[0],xy[1],0])+G[f,:3,3]; g_[2]=xy[2] if len(xy)>2 else s.z0[f]; land.append((g_,yaw+s.base[f,2]))
            P=np.tile(land[0][0],(s.n,1)); Y=np.full(s.n,land[0][1],float); lift=np.zeros(s.n); pit=np.zeros(s.n); air=np.zeros(s.n)
            for i in range(1,len(q)):
                t0,_,_,d,h=q[i]; u=(s.t-t0)/max(d,1e-3); e=mj(u); P=P+(land[i][0]-land[i-1][0])*e[:,None]; Y=Y+(land[i][1]-land[i-1][1])*e; on=(u>0)&(u<1); b=np.where(on,np.sin(np.pi*np.clip(u,0,1))**1.15,0); lift+=h*b; air=np.maximum(air,on); dist=np.linalg.norm(land[i][0]-land[i-1][0]); fw=(land[i][0]-land[i-1][0])@np.array([np.sin(np.radians(land[i][1])),-np.cos(np.radians(land[i][1])),0]); r=np.clip(dist/.35,0,1)*np.sign(fw+1e-6); pit+=np.where(on,(34*np.sin(np.pi*np.clip(u*1.5,0,1))*(r>0)-14*r*np.sin(np.pi*np.clip(u*1.6-.6,0,1))),0)*abs(r)
            for a,b in s.gl: f=int(np.clip(round((b-s.t0)*s.fps),0,s.n-1)); i=np.clip(np.arange(s.n),int(np.clip(round((a-s.t0)*s.fps),0,s.n-1)),f); r=mm(G[i,:3,:3],np.broadcast_to(G[f,:3,:3].T,(s.n,3,3))); w=np.arange(s.n)<=f; P=np.where(w[:,None],mv(r,P-G[f,:3,3])+G[i,:3,3],P); Y=np.where(w,Y+s.base[i,2]-s.base[f,2],Y)
            out[k]=(P,Y,lift,pit+s.hl[k]); s.air[k]=air
        return out
    def torso(s,x,full=False):
        """x: change of (hips place 3, hips turn 3, chest turn 3) as rotation vectors -> nose, shoulders, hip joints"""
        S=s.S; p=S.at; Rp=mm(Ro.from_rotvec(x[:,3:6]).as_matrix(),s.Rp0); Rc=mm(Ro.from_rotvec(x[:,6:9]).as_matrix(),s.Rc0); Rh=mm(Ro.from_rotvec(x[:,9:12]).as_matrix(),s.Rh0); o=s.P0+x[:,:3]; A=slerp(Rp,Rc,.32); B=slerp(Rp,Rc,.68); Nk=slerp(Rc,Rh,.5)
        a=o+mv(Rp,p('Spine')-p('Hips')); b=a+mv(A,p('Spine1')-p('Spine')); c=b+mv(B,p('Spine2')-p('Spine1')); d=c+mv(Rc,p('Neck')-p('Spine2')); h=d+mv(Nk,p('Head')-p('Neck')); nose=h+mv(Rh,S.m['nose_ring']-p('Head'))
        sh={k:c+mv(Rc,p(q+'Arm')-p('Spine2')) for k,q in(('L','Left'),('R','Right'))}; hp={k:o+mv(Rp,p(q+'UpLeg')-p('Hips')) for k,q in(('L','Left'),('R','Right'))}
        s.top=(h+mv(Rh,S.m['crown']-p('Head')))[:,2]
        if full: return dict(Hips=Rp,Spine=A,Spine1=B,Spine2=Rc,Neck=Nk,Head=Rh),o
        return nose,sh,hp,Rc
    def target(s,h,fr):
        """palm place, palm direction, finger direction of a hold at every frame"""
        M=fr[h['M']] if isinstance(h['M'],str) else h['M']; g=lambda v:v if np.ndim(v)==2 else np.broadcast_to(np.asarray(v,float),(s.n,3)); q=mv(M[:,:3,:3],g(h['p'])*(s.sa if isinstance(h['M'],str) and h['M'] in('chest','hips','base') else 1))+M[:,:3,3]; nn=nrm(mv(M[:,:3,:3],g(h['n']))); f=nrm(mv(M[:,:3,:3],g(h['f']))); return (q if h.get('off') is None else q-mv(s.handR('L' if h['off'][0] else 'R',nn,f),h['off'][1])),nn,f
    def handR(s,k,n,f): S='Left' if k=='L' else 'Right'; f0,n0,_=s.S.H[S]; return mm(frame(f,n),np.broadcast_to(frame(f0[None],n0[None])[0].T,(len(f),3,3)))
    def solve(s,it=9,verbose=True):
        s.live(); S=s.S; p=S.at; n=s.n; G=s.Gb(); g=G[:,:3,:3]; s.Rp0,s.Rc0,s.Rh0=(mm(g,E(s.C[k])) for k in('pelr','che','hed')); s.P0=pt(G,p('Hips'))+mv(g,s.C['pel']); ft=s.feet(); L1,L2=S.leg; A1,A2=S.arm; x=np.zeros((n,12)); ank={}
        bl_=np.array([0,p('LeftToeBase')[1]-p('LeftFoot')[1],p('LeftToeBase')[2]-p('LeftFoot')[2]]); an2={}
        for k in 'LR': P,Y,li,pt_=ft[k]; ank[k]=P+np.stack([0*li,0*li,li+p('LeftFoot')[2]],1); Ry=E(np.stack([Y,0*Y,0*Y],1)); an2[k]=ank[k]+mv(Ry,np.broadcast_to(bl_,(n,3)))-mv(mm(Ry,E(np.stack([0*Y,np.maximum(pt_,0),0*Y],1))),np.broadcast_to(bl_,(n,3)))
        ext=[]
        for k in 'LR':
            for h in s.holds[k]:
                if h['reach']: q,nn,f=s.target(h,None); Rw=s.handR(k,nn,f); S_='Left' if k=='L' else 'Right'; wr=q-mv(Rw,S.m['palm'+k]+S.H[S_][1]*.022-p(S_+'Hand')); ext.append((k,wr,ss(s.t,h['a']-h['bl'],h['a'])*(1-ss(s.t,h['b'],h['b']+h['bl']))))
        sg=np.r_[[s.give[0]]*3,[s.give[1]]*3,[s.give[2]]*3,[.02+.35*s.head_free]*3]
        def res(x):
            no,sh,hp,_=s.torso(x); r=[x/sg]
            if s.nose is not None: r.append((no-s.nose)*(s.nw*160)[:,None])
            if s.roof is not None: r.append((np.maximum(0,s.top-s.roof)*60)[:,None])
            for k,wr,w in ext: d=np.linalg.norm(wr-sh[k],axis=1); r.append((np.maximum(0,d-.955*(A1+A2))*w*70)[:,None]); r.append((np.maximum(0,.56*(A1+A2)-d)*w*90)[:,None])       # nor may a held thing come so near that the arm has to fold up
            for k in 'LR':
                if s.hl[k].max()<40: continue
                v=an2[k]-hp[k]; l=np.linalg.norm(v,axis=1); rr=np.clip(l,.1,(L1+L2)*.992); u=v/l[:,None]; hx=mv(E(np.stack([ft[k][1],0*l,0*l],1)),np.array([1.,0,0])); fw=nrm(np.cross(u,hx)); X=(L1*L1-L2*L2+rr*rr)/(2*rr); kz=(hp[k]+u*X[:,None]+fw*np.sqrt(np.maximum(L1*L1-X*X,1e-8))[:,None])[:,2]; r.append(((kz-.058)*np.where(kz<.058,60,14*(s.hl[k]>55)))[:,None])      # knees rest on the floor, never in it
            for k in 'LR': d=np.linalg.norm(an2[k]-hp[k],axis=1); r.append((np.maximum(0,d-(.992*(L1+L2)+.035*(1-s.air[k])))*90)[:,None])
            return np.concatenate(r,1)
        for _ in range(it):
            r=res(x); J=np.stack([(res(x+np.eye(12)[j]*1e-4)-r)/1e-4 for j in range(12)],2); H=mm(np.swapaxes(J,1,2),J)+np.eye(12)*1e-3; dx=-np.linalg.solve(H,np.einsum('fij,fi->fj',J,r)[...,None])[...,0]; x=x+np.clip(dx,-.3,.3)
        x=gs(x,1.0)
        if s.nose is not None: no,*_=s.torso(x); x[:,:3]+=(s.nose-no)*s.nw[:,None]
        D,o=s.torso(x,True); s.x=x; s.root=o; s.D=D; P,Gx=fk(S,D,o); fr={}
        for b,nm in(('Hips','hips'),('Spine2','chest'),('Head','head')): fr[nm]=mats(Gx[:,S.i[b]],P[:,S.i[b]])
        fr['base']=G; s.fr=fr
        for k,S_ in(('L','Left'),('R','Right')):
            # legs: planted feet, heels that come up when the leg runs out
            Pf,Y,li,pit=ft[k]; Ry=E(np.stack([Y,0*Y,0*Y],1)); an,tb=p('LeftFoot'),p('LeftToeBase'); bl=np.array([0,tb[1]-an[1],tb[2]-an[2]]); A=ank[k]; ball=A+mv(Ry,np.broadcast_to(bl,(n,3))); H=P[:,S.i[S_+'UpLeg']]; Lm=(L1+L2)*.992; lo=np.zeros(n); hi=np.full(n,62.)
            an_=lambda ph:ball-mv(mm(Ry,E(np.stack([0*ph,ph,0*ph],1))),np.broadcast_to(bl,(n,3)))
            for _ in range(18): md=(lo+hi)/2; ok=np.linalg.norm(an_(md)-H,axis=1)<=Lm; hi=np.where(ok,md,hi); lo=np.where(ok,lo,md)
            need=np.where(np.linalg.norm(A-H,axis=1)<=Lm,0,hi); ph=np.maximum(need,gs(need,1.2))+pit; A=an_(np.maximum(ph,0)); A=np.where((ph<0)[:,None],ank[k],A); s.up=getattr(s,'up',{}); s.up[k]=ph-s.hl[k]
            d=A-H; l=np.linalg.norm(d,axis=1); r=np.minimum(l,Lm); u=d/l[:,None]; ky=Y+(6 if k=='L' else -6); hx=mv(E(np.stack([ky*.6+np.degrees(np.arctan2(D['Hips'][:,1,0],D['Hips'][:,0,0]))*.4,0*Y,0*Y],1)),np.array([1.,0,0])); fw=nrm(np.cross(u,hx)); X=(L1*L1-L2*L2+r*r)/(2*r); h=np.sqrt(np.maximum(L1*L1-X*X,1e-8)); K=H+u*X[:,None]+fw*h[:,None]; En=H+u*r[:,None]; hx=nrm(np.cross(fw,u)); x0=np.array([[1.,0,0]])
            D[S_+'UpLeg']=mm(frame(K-H,hx),np.broadcast_to(frame((p(S_+'Leg')-p(S_+'UpLeg'))[None],x0)[0].T,(n,3,3))); D[S_+'Leg']=mm(frame(En-K,hx),np.broadcast_to(frame((p(S_+'Foot')-p(S_+'Leg'))[None],x0)[0].T,(n,3,3)))
            s0=np.degrees(np.arctan2(p(S_+'ToeBase')[0]-p(S_+'Foot')[0],-(p(S_+'ToeBase')[1]-p(S_+'Foot')[1]))); Rf=mm(mm(Ry,E(np.stack([0*ph,ph,0*ph],1))),np.broadcast_to(E((-s0,0,0))[0],(n,3,3))); D[S_+'Foot']=Rf; D[S_+'ToeBase']=mm(mm(Ry,E(np.stack([0*ph,np.minimum(ph,0)+.0*ph,0*ph],1))),np.broadcast_to(E((-s0,0,0))[0],(n,3,3)))
            s.knee=getattr(s,'knee',{}); s.knee[k]=K[:,2]; s.leglen=getattr(s,'leglen',{}); s.leglen[k]=l/(L1+L2)
        for k,S_ in(('L','Left'),('R','Right')): s.arm(k,S_,P,fr)
        s.P,s.Gx=fk(S,D,o); s.report() if verbose else None; return s
    def arm(s,k,S_,P,fr):
        S=s.S; p=S.at; n=s.n; D=s.D; A1,A2=S.arm; g=1 if k=='L' else -1; Rc=fr['chest'][:,:3,:3]; HS=sorted(s.holds[k],key=lambda h:h['a'])
        dflt=dict(a=-99,b=-98.5,M='chest',p=np.array([g*.235,-.10,-.47]),n=(-g*.9,.25,0),f=(g*.05,-.22,-1),pose='rest',pole=None,bl=.25,reach=False)
        for h in HS:                                  # round a bar the hand may turn: it takes the angle that is kindest to the wrist
            if h.get('bar') is None or h.get('done'): continue
            q,nn,f=s.target(h,fr); ax=nrm(mv(h['M'][:,:3,:3],np.asarray(h['bar'],float))); r=h.get('br',.030); ce=q+nn*r; pl=nrm(mv(Rc,np.asarray(h['pole'] if h['pole'] is not None else s.pole[k],float))); an=np.radians(np.arange(-75,76,15.)); cost=[]
            for w in an:
                R=Ro.from_rotvec(ax*w).as_matrix(); n2,f2=mv(R,nn),mv(R,f); Rw=s.handR(k,n2,f2); wr=ce-n2*r-mv(Rw,S.m['palm'+k]+S.H[S_][1]*.022-p(S_+'Hand')); sh=P[:,S.i[S_+'Shoulder']]+mv(D['Spine2'],np.broadcast_to(p(S_+'Arm')-p(S_+'Shoulder'),(n,3))); v=wr-sh; l=np.linalg.norm(v,axis=1); rr=np.clip(l,.09,(A1+A2)*.985); u=v/l[:,None]; po=nrm(pl-u*(pl*u).sum(1,keepdims=True)); X=(A1*A1-A2*A2+rr*rr)/(2*rr); El=sh+u*X[:,None]+po*np.sqrt(np.maximum(A1*A1-X*X,1e-8))[:,None]; cost.append(np.degrees(np.arccos(np.clip((nrm(wr-El)*f2).sum(1),-1,1)))**2+(np.degrees(w)*.35)**2)
            c=np.array(cost).T; c=np.exp(-(c-c.min(1,keepdims=True))/250); w=gs((c*an).sum(1)/c.sum(1),2.); i0,i1=[int(np.clip(round((x-s.t0)*s.fps),0,n-1)) for x in(h['a'],h['b'])]; w[:i0]=w[i0]; w[i1:]=w[i1]; R=Ro.from_rotvec(ax*w[:,None]).as_matrix(); n2,f2=mv(R,nn),mv(R,f); I_=mats(np.tile(np.eye(3),(n,1,1)),np.zeros((n,3))); h.update(M=I_,p=ce-n2*r,n=n2,f=f2,done=True)
        # gaps between holds are filled by hanging arms
        seq=[dflt]; 
        for h in HS:
            if h['a']-seq[-1]['b']>.55: seq.append(dict(dflt,a=seq[-1]['b']+.30,b=h['a']-.30))
            seq.append(h)
        if seq[-1]['b']<s.t[-1]-.35: seq.append(dict(dflt,a=seq[-1]['b']+.38,b=99))
        q,nn,f=s.target(seq[0],fr); Rw=s.handR(k,nn,f); pole=np.tile(s.pole[k],(n,1)); con=np.zeros(n); pz=np.tile(np.r_[np.ravel(POSE[seq[0]['pose']][:5]),POSE[seq[0]['pose']][5]],(n,1))
        for a,b in zip(seq,seq[1:]):
            q2,n2,f2=s.target(b,fr); t1=b['a']; t0=min(a['b'],t1-min(b['bl'],.12)) if t1-a['b']<b['bl'] else max(a['b'],t1-max(b['bl'],.30)); u=mj((s.t-t0)/(t1-t0)); d=q2-q; arc=np.sin(np.pi*np.clip((s.t-t0)/(t1-t0),0,1))**2*.16*np.linalg.norm(d,axis=1); q=q+d*u[:,None]+arc[:,None]*nrm(mv(Rc,np.array([g*.6,-.6,.35]))); Rw=slerp(Rw,s.handR(k,n2,f2),mj((s.t-t0)/(t1-t0)*1.08)); pl=np.asarray(b['pole'] if b['pole'] is not None else s.pole[k],float); pole=pole+(pl-pole)*u[:,None]; P5=POSE[b['pose']]; pz=pz+(np.r_[np.ravel(P5[:5]),P5[5]]-pz)*mj((s.t-t0-.25*(t1-t0))/(.8*(t1-t0)))[:,None]
        for h in HS:
            if h['reach']: con=np.maximum(con,((s.t>=h['a']-1e-6)&(s.t<=h['b']+1e-6)).astype(float))
        s.con=getattr(s,'con',{}); s.con[k]=con; free=gs(1-con,2.0)*(con<.5); q=q+free[:,None]*(spring(q,3.4,.55)-q)         # free hands trail and swing past
        Rs=D['Spine2']; ax=p(S_+'Arm')-p(S_+'Shoulder'); o=P[:,S.i[S_+'Shoulder']]; sh=o+mv(Rs,np.broadcast_to(ax,(n,3))); wr=q-mv(Rw,S.m['palm'+k]+S.H[S_][1]*.022*0+S.H[S_][1]*.022-p(S_+'Hand')); v=wr-sh; l=np.linalg.norm(v,axis=1); dl=mv(np.swapaxes(Rs,1,2),nrm(v))
        up=np.clip((dl[:,2]+.15)/1.1,0,1)*26+ss(l/(A1+A2),.86,1.0)*8; fwd=np.clip(-dl[:,1],0,1)*ss(l/(A1+A2),.7,1.0)*20-np.clip(dl[:,1],0,1)*14; Rk=mm(Rs,Ro.from_euler('YZ',np.stack([-g*gs(up,1.),-g*gs(fwd,1.)],1),degrees=True).as_matrix()); D[S_+'Shoulder']=Rk; sh=o+mv(Rk,np.broadcast_to(ax,(n,3)))
        v=wr-sh; l=np.linalg.norm(v,axis=1); s.miss=getattr(s,'miss',{}); s.miss[k]=np.maximum(0,l-(A1+A2)*.985)*con; r=np.clip(l,.09,(A1+A2)*.985); u=v/l[:,None]; po=mv(Rs,nrm(pole)); po=gs(po-u*(po*u).sum(1,keepdims=True),2.2); po=nrm(po-u*(po*u).sum(1,keepdims=True)); X=(A1*A1-A2*A2+r*r)/(2*r); h=np.sqrt(np.maximum(A1*A1-X*X,1e-8)); El=sh+u*X[:,None]+po*h[:,None]; W=sh+u*r[:,None]; hg=nrm(np.cross(El-sh,W-El)); h0=nrm(np.cross(p(S_+'ForeArm')-p(S_+'Arm'),p(S_+'Hand')-p(S_+'ForeArm')))[None]
        D[S_+'Arm']=mm(frame(El-sh,hg),np.broadcast_to(frame((p(S_+'ForeArm')-p(S_+'Arm'))[None],h0)[0].T,(n,3,3))); D[S_+'ForeArm']=mm(frame(W-El,hg),np.broadcast_to(frame((p(S_+'Hand')-p(S_+'ForeArm'))[None],h0)[0].T,(n,3,3))); D[S_+'Hand']=Rw
        f0=S.H[S_][0]; bend=np.degrees(np.arccos(np.clip((nrm(W-El)*mv(Rw,np.broadcast_to(f0,(n,3)))).sum(1),-1,1))); s.wrist=getattr(s,'wrist',{}); s.wrist[k]=bend
        fw,nr,_=S.H[S_]; wob=noise(n,[4.]*5,1.3,7 if k=='L' else 8); vel=np.gradient(gs(q,1.),axis=0)*s.fps; push=-(vel*mv(Rw,np.broadcast_to(nr,(n,3)))).sum(1); wv=np.clip(spring(gs(push[:,None],1.2),4.5,.5)[:,0]*(1-con),-.7,.7)*22
        for j,F in enumerate(F5):
            b=[p(f'{S_}Hand{F}{i}') for i in(1,2,3)]; d0=nrm(b[1]-b[0]); axf=nrm(np.cross(d0,nr)) if F!='Thumb' else nrm(np.cross(d0,nrm(p(S_+'HandRing1')-p(S_+'HandIndex1'))+nr*.6)); have=np.degrees(np.arccos(np.clip(nrm(b[1]-b[0])@nrm(b[2]-b[1]),-1,1))); side=pz[:,15]*(1.5,.3,-1.,-2.2,0)[j]*g; acc=np.zeros(n); G_=Rw
            for i in(0,1,2):
                ang=pz[:,3*j+i]+(wob[:,j]+wv*(1,.7,.4)[i])*(F!='Thumb')-(12 if F!='Thumb' and i<2 else 0); T=Ro.from_rotvec(np.radians(ang)[:,None]*axf).as_matrix(); T=mm(Ro.from_rotvec(np.radians(side)[:,None]*nr*-1).as_matrix(),T) if i==0 else T; G_=mm(G_,T); D[f'{S_}Hand{F}{i+1}']=G_
    def report(s):
        r=[f'{s.who}: {s.n} frames']; 
        if s.nose is not None: no=s.P[:,s.S.i['Head']]+mv(s.D['Head'],s.S.m['nose_ring']-s.S.at('Head')); r.append('nose off %.1f mm'%(1000*np.max(np.linalg.norm(no-s.nose,axis=1)*s.nw)))
        for k in 'LR': r.append(f"hand {k}: held {s.con[k].mean():.2f}, short {1000*s.miss[k].max():.0f} mm at {s.miss[k].argmax()/s.fps+s.t0:.2f}s, wrist {np.percentile(s.wrist[k],95):.0f} deg; leg {s.leglen[k].max():.3f}, heel up {max(0,s.up[k].max()):.0f}, knee low {s.knee[k].min():.2f}")
        v=np.linalg.norm(np.diff(s.P,2,axis=0),axis=2)*s.fps**2; i=np.unravel_index(v.argmax(),v.shape); r.append(f'sharpest {s.S.n[i[1]]} {v.max():.0f} m/s2 at {i[0]/s.fps+s.t0:.2f}s'); print(' | '.join(r)); return s
    # face and eyes
    def face(s,k,K,f=6.,z=.75):
        for q in(k if isinstance(k,(list,tuple)) else [k]): s.F[q]=np.clip(spring(keys(K,s.n,s.fps,s.t0),f,z,s.fps)[:,0]+s.F.get(q,0),-.3,1.4)
        return s
    def gaze(s,K): s.gz=K; return s      # [(t, (x,y,z) world | array | (yaw,pitch) from the head)]: eyes jump there in two frames
    def blink(s,*T): s.bl+=list(T); return s
    def look(s,seed=1):
        n=s.n; H=s.fr['head']; eye=pt(H,(s.S.at('LeftEye')+s.S.at('RightEye'))/2-s.S.at('Head')); lk=np.zeros((n,2)); K=sorted(s.gz,key=lambda k:k[0]) or [(0,(0,0))]
        for i,(t0,g) in enumerate(K):
            a=int(round((t0-s.t0)*s.fps)); g=np.asarray(g,float)
            if g.shape==(2,): w=np.tile(g,(n,1))
            else: v=mv(np.swapaxes(H[:,:3,:3],1,2),nrm((g if g.ndim==2 else g[None])-eye)); w=np.degrees(np.stack([np.arctan2(v[:,0],-v[:,1]),np.arctan2(v[:,2],np.hypot(v[:,0],v[:,1]))],1))
            u=np.clip((np.arange(n)-a+1)/2.5,0,1)[:,None] if i else 1; lk=lk*(1-u)+w*u
        lk=lk+noise(n,[.5,.35],3.,seed+3); wd=np.clip(s.F.get('eyeWide_L',np.zeros(n)),0,1); return np.stack([25*np.tanh(lk[:,0]/25),np.where(lk[:,1]<0,11.5*np.tanh(lk[:,1]/11.5),14*np.tanh(lk[:,1]/14))],1)     # small glances: the iris stays in sight, the head does the rest
    def faces(s):
        bl=np.zeros(s.n)
        ev=sorted(s.bl+[s.t[i] for i in np.where(np.diff((s.F.get('blink',np.zeros(s.n))>.5).astype(int))>0)[0]]); pts=[s.t[0]-.6]+ev+[s.t[-1]+.6]; k_=sum(map(ord,s.who)); extra=[a+(b-a)*(j+1)/(m+1)+.17*np.sin(k_+j*2.3+a) for a,b in zip(pts,pts[1:]) for m in [int((b-a)//2.1)] for j in range(m)]
        for t0 in s.bl+extra: u=(s.t-t0)/.23; bl=np.maximum(bl,np.where((u>0)&(u<1),np.where(u<.35,mj(u/.35),1-mj((u-.35)/.65)),0))
        bl=np.maximum(bl,np.clip(s.F.get('blink',np.zeros(s.n)),0,1)); out=[]; Z={k:v for k,v in s.F.items() if k!='blink'}; W=('smile','squint','brow_up','brow_in','cheek'); k_=sum(map(ord,s.who)); mi=noise(s.n,[.07,.05,.05,.05,.03,.04],1.1,k_+9)*np.max(s.alive); z_=np.zeros(s.n)
        for i,(k,o) in enumerate((('brow_up',0),('squint',1),('brow_in',2),('mouthPress_L',3),('mouthPress_R',3),('jawOpen',4),('mouthLeft',5),('mouthRight',5))): Z[k]=np.maximum(0,Z.get(k,z_)+mi[:,o]*(-1 if k=='mouthRight' else 1))
        for f in range(s.n): e={k:round(float(Z[k][f]),4) for k in W if k in Z}; e['blink']=round(float(bl[f]),3); e['arkit']={k:round(float(v[f]),4) for k,v in Z.items() if k not in W}; out.append(e)
        return out
    def save(s,f,chair=None,**kw):
        """X_turns.npz for stagehand/bake: her turns, plus plain world matrices of every bone for anyone else, plus the chair if there is one"""
        from bake import names,B; N=names(); nm=[];A=[]
        for b,j in N.items(): nm.append(j); A.append(np.einsum('ba,fbc,cd->fad',B,s.D[b],B))
        h=s.S.at('Hips'); np.savez_compressed(f,fps=s.fps,root=(s.root@B).astype('f'),pelvis=np.array([0,h[2],0]),names=np.array(nm),D=np.stack(A,1).astype('f'),look=s.look().astype('f'),face=json.dumps(s.faces()),bones=np.array(s.S.n),world=np.concatenate([s.Gx,s.P[...,None]],-1).astype('f'),holdL=s.con['L'].astype('f'),holdR=s.con['R'].astype('f'),planted=np.stack([1-s.air['L'],1-s.air['R']],1).astype('f'),who=s.who,**({} if chair is None else dict(chair=chair.M.astype('f'),pull=chair.pull.astype('f'),grip=chair.grip.astype('f'))),**kw); return s
class Chair:
    """the chair's place, tilt and turn, and how far the net is pulled out. nose() is where the ring then is."""
    A=np.array([0,.3505,1.024])
    def __init__(s,n,fps=30): s.n=n; s.fps=fps; s.pos=np.zeros((n,2)); s.yaw=np.zeros(n); s.tilt=np.zeros(n); s.side=np.zeros(n); s.lift=np.zeros(n); s.pull=np.zeros((n,3)); s.grip=np.ones(n)
    def build(s):
        """tilt>0: the back comes over toward +Y on its rear wheels; <0: toward the seat. side: toward +X"""
        th,sd=np.radians(s.tilt),np.radians(s.side); pv=np.stack([np.sign(sd)*.27,np.sign(th)*.27,0*th],1); R=Ro.from_euler('XY',np.stack([-th,sd],1)).as_matrix(); Z=E(np.stack([s.yaw,0*th,0*th],1)); p=np.stack([s.pos[:,0],s.pos[:,1],s.lift],1)+mv(Z,pv-mv(R,pv)); s.M=mats(mm(Z,R),p); return s
    def nose(s): return pt(s.M,s.A)+s.pull
    def rail(s,x):
        """the very top of the rail at x, measured on the chair"""
        X=np.arange(0,.25,.02); return np.array([x,np.interp(abs(x),X,[.370,.3698,.369,.3677,.3657,.3636,.360,.3552,.3498,.3419,.3333,.3201,.3027]),np.interp(abs(x),X,[1.0877,1.0877,1.0877,1.0876,1.0874,1.0867,1.0856,1.083,1.0795,1.072,1.0616,1.0433,1.0083])])
