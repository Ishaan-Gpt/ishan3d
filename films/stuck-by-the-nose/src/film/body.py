"""A body as plain numbers: joint turns measured from the standing rest pose, in body axes (x = own left, -y = forward, z = up).
Works on any armature with a name map, so the same movement plays on any of the characters. No Blender needed for the maths."""
import numpy as np, os
S='LR'
J=['hips','spine','spine1','spine2','neck','head','eyeL','eyeR']+[f'{b}{s}' for s in S for b in('clav','uarm','farm','hand')]+[f'{f}{k}{s}' for s in S for f in('thumb','index','middle','ring','pinky') for k in(0,1,2)]+[f'{b}{s}' for s in S for b in('thigh','calf','foot','toe')]
I={j:i for i,j in enumerate(J)}
_f=dict(thumb='0',index='1',middle='2',ring='3',pinky='4')
BIP={'hips':'Bip01 Pelvis','spine':'Bip01 Spine','spine1':'Bip01 Spine1','spine2':'Bip01 Spine2','neck':'Bip01 Neck','head':'Bip01 Head','eyeL':'Bip01 LEye','eyeR':'Bip01 REye'}
for s in S:
    for a,b in(('clav','Clavicle'),('uarm','UpperArm'),('farm','Forearm'),('hand','Hand'),('thigh','Thigh'),('calf','Calf'),('foot','Foot'),('toe','Toe0')): BIP[a+s]=f'Bip01 {s} {b}'
    for f,n in _f.items():
        for k in(0,1,2): BIP[f'{f}{k}{s}']=f'Bip01 {s} Finger{n}'+(str(k) if k else '')
PAR={'hips':None,'spine':'hips','spine1':'spine','spine2':'spine1','neck':'spine2','head':'neck','eyeL':'head','eyeR':'head'}
for s in S:
    PAR.update({f'clav{s}':'spine2',f'uarm{s}':f'clav{s}',f'farm{s}':f'uarm{s}',f'hand{s}':f'farm{s}',f'thigh{s}':'hips',f'calf{s}':f'thigh{s}',f'foot{s}':f'calf{s}',f'toe{s}':f'foot{s}'})
    for f in _f:
        PAR[f'{f}0{s}']=f'hand{s}'
        for k in(1,2): PAR[f'{f}{k}{s}']=f'{f}{k-1}{s}'
par=np.array([-1 if PAR[j] is None else I[PAR[j]] for j in J]); N=len(J)
order=sorted(range(N),key=lambda i:(lambda d:d)(sum(1 for _ in iter(lambda c=[i]:(c.__setitem__(0,par[c[0]]),c[0])[1],-1))))
# ---- maths
def nrm(v): v=np.asarray(v,float); return v/max(np.linalg.norm(v),1e-12)
def rot(ax,deg):
    a=nrm(ax); t=np.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def rx(d): return rot((1,0,0),d)
def ry(d): return rot((0,1,0),d)
def rz(d): return rot((0,0,1),d)
def q2m(q):
    w,x,y,z=np.moveaxis(np.asarray(q,float),-1,0); return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
def fromto(a,b):
    a,b=nrm(a),nrm(b); v=np.cross(a,b); c=a@b
    if c>1-1e-9: return np.eye(3)
    if c<-1+1e-9: return rot(np.cross(a,[1,0,0] if abs(a[0])<.9 else [0,1,0]),180)
    return rot(v,np.degrees(np.arctan2(np.linalg.norm(v),c)))
def logv(R):
    c=np.clip((np.trace(R)-1)/2,-1,1); t=np.arccos(c)
    if t<1e-6: return np.zeros(3)
    if t>np.pi-1e-3:
        w,v=np.linalg.eigh((R+R.T)/2); return v[:,-1]*t
    return np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])*t/(2*np.sin(t))
def expv(v): t=np.linalg.norm(v); return np.eye(3) if t<1e-9 else rot(v,np.degrees(t))
def mix(A,B,k): return A if k<=0 else B if k>=1 else A@expv(logv(A.T@B)*k)
def frame(a,b):
    """orthonormal frame: first axis a, second as near b as possible"""
    a=nrm(a); b=nrm(np.asarray(b,float)-a*(a@np.asarray(b,float))); return np.stack([a,b,np.cross(a,b)],1)
def aim(d,up=(0,0,1)):
    """turn of a head (or body) that makes -Y look along d"""
    d=nrm(d); return frame(d,up)@frame((0,-1,0),(0,0,1)).T
# ---- easing
def clamp(x,a=0,b=1): return max(a,min(b,x))
def ss(t,a,b): x=clamp((t-a)/(b-a)) if b!=a else float(t>=a); return x*x*(3-2*x)
def ease(t,a,b): x=clamp((t-a)/(b-a)); return x*x*x*(x*(6*x-15)+10)
def snap(t,a,b,over=1.6):
    """fast start, small overshoot"""
    x=clamp((t-a)/(b-a))-1; return 1+x*x*((over+1)*x+over)
def bump(t,a,b,c,d): return ss(t,a,b)*(1-ss(t,c,d))
def path(t,keys):
    """smooth path through [(time, value)...]"""
    ks=[k[0] for k in keys]; vs=[np.asarray(k[1],float) for k in keys]
    if t<=ks[0]: return vs[0]
    for i in range(len(ks)-1):
        if t<=ks[i+1]: return vs[i]+(vs[i+1]-vs[i])*ss(t,ks[i],ks[i+1])
    return vs[-1]
def noise(t,seed=0,f=1.):
    r=np.random.default_rng(seed); p=r.uniform(0,6.28,4); w=np.array([.7,1.13,1.9,2.77])*f*2; return float((np.sin(w*t+p)*[1,.7,.4,.25]).sum()/1.6)
# ---- skeleton
class Skel:
    def __init__(s,R0,p0,**marks):
        s.R0,s.p0=np.asarray(R0,float),np.asarray(p0,float); s.nose=marks.get('nose'); s.eye=(s.p0[I['eyeL']]+s.p0[I['eyeR']])/2; s.sole=marks.get('sole',0.)
        s.hand={}
        for k in S:
            h=s.p0[I['hand'+k]]; kn=s.p0[I['middle0'+k]]; f=nrm(kn-h); side=s.p0[I['index0'+k]]-s.p0[I['pinky0'+k]]; n=nrm(np.cross(f,side))*(-1 if k=='R' else 1)  # palm normal
            s.hand[k]=dict(f=f,n=n,c=h+(kn-h)*.92+n*.018,tip=s.p0[I['index2'+k]]+(s.p0[I['index2'+k]]-s.p0[I['index1'+k]])*.8,curl=np.cross(f,n))
        s.len=lambda a,b:np.linalg.norm(s.p0[I[a]]-s.p0[I[b]])
_clips={}
def clip(name,d=os.environ.get('CLIPS',__import__('os').environ.get('NOSE','.')+'/clips/')):
    if name not in _clips: z=np.load(f'{d}{name}.npz'); _clips[name]=(z['q'],z['p'])
    return _clips[name]
class Pose:
    """D: turn of each joint relative to its parent; root: place of the hips; face: where the whole body looks"""
    def __init__(s,sk): s.sk=sk; s.D=np.tile(np.eye(3),(N,1,1)); s.root=sk.p0[0].copy(); s.keys={}; s.relax()
    def copy(s): p=Pose.__new__(Pose); p.sk=s.sk; p.D=s.D.copy(); p.root=s.root.copy(); p.keys=dict(s.keys); return p
    def relax(s):
        for k,g in(('L',1),('R',-1)): s.D[I['uarm'+k]]=ry(g*38)@s.D[I['uarm'+k]]
        for k in S: s.fingers(k,18)
        return s
    def clip(s,name,t,w=1,loop=True,arms=True,keep_xy=False):
        """take the body pose of a mocap clip at t seconds"""
        q,p=clip(name); n=len(q); x=t*30; x=x%(n-1) if loop else clamp(x,0,n-1.001); i=int(x); u=x-i; qa,qb=q[i],q[min(i+1,n-1)]; qb=np.where((qa*qb).sum(1)[:,None]<0,-qb,qb); Q=qa*(1-u)+qb*u; Q/=np.linalg.norm(Q,axis=1)[:,None]
        W=q2m(Q)@np.transpose(s.sk.R0,(0,2,1)); r=p[i,0]*(1-u)+p[min(i+1,n-1),0]*u; r=r-(p[-1,0]-p[0,0])*[1,1,0]*(x/(n-1))-[*p[0,0,:2],0]   # travel taken out, the clip stays in place
        for j in range(N):
            if J[j][:3]=='eye' or(not arms and J[j][:4] in('clav','uarm','farm','hand')): continue
            d=W[j] if par[j]<0 else W[par[j]].T@W[j]; s.D[j]=mix(s.D[j],d,w)
        L=s.sk.p0[0][2]; hip=np.array([r[0],r[1],L+(r[2]-_hip(name))*L/_hip(name)]); s.root=s.root+(hip-s.root)*w; return s
    def add(s,j,x=0,y=0,z=0):
        """turn a joint by degrees about body axes: x nods forward(+), y leans to own right(+)?, z turns left(+)"""
        s.D[I[j]]=rz(z)@ry(y)@rx(x)@s.D[I[j]]; return s
    def bend(s,x=0,y=0,z=0,share=(.35,.35,.3)):
        for j,k in zip(('spine','spine1','spine2'),share): s.add(j,x*k,y*k,z*k)
        return s
    def fk(s):
        W=np.empty((N,3,3)); P=np.empty((N,3)); p0=s.sk.p0
        for i in order:
            q=par[i]
            if q<0: W[i]=s.D[i]; P[i]=s.root
            else: W[i]=W[q]@s.D[i]; P[i]=P[q]+W[q]@(p0[i]-p0[q])
        s.W,s.P=W,P; return W,P
    def place(s,x=0,y=0,yaw=0,z=0):
        R=rz(yaw); s.D[0]=R@s.D[0]; s.root=R@s.root+[x,y,z]; return s
    def at(s,j,off=(0,0,0)): return s.P[I[j]]+s.W[I[j]]@np.asarray(off,float)
    def point(s,j,rest): return s.P[I[j]]+s.W[I[j]]@(np.asarray(rest,float)-s.sk.p0[I[j]])
    def nosepos(s): return s.point('head',s.sk.nose)
    def setW(s,j,W): i=I[j]; s.D[i]=s.W[par[i]].T@W
    def head(s,W,neck=.5):
        """give the head a world turn; the neck takes its share"""
        s.fk(); B=s.W[I['spine2']]; s.D[I['neck']]=mix(np.eye(3),B.T@W,neck); s.fk(); s.setW('head',W); s.fk(); return s
    def lookat(s,p,k=1,neck=.45,up=(0,0,1),eyes=True):
        s.fk(); e=s.point('head',s.sk.eye); H=mix(s.W[I['head']],aim(np.asarray(p,float)-e,up),k); s.head(H,neck)
        if eyes: s.gaze(p)
        return s
    def gaze(s,p,lim=28):
        s.fk(); H=s.W[I['head']]
        for k in S:
            d=H.T@nrm(np.asarray(p,float)-s.P[I['eye'+k]]); yaw=np.degrees(np.arctan2(d[0],-d[1])); pit=np.degrees(np.arcsin(clamp(d[2],-1,1))); yaw=clamp(yaw,-lim,lim); pit=clamp(pit,-22,16); s.D[I['eye'+k]]=rz(yaw)@rx(-pit)
        s.pit=pit; lid=clamp(-pit/22)*.42; s.keys['lid']=max(s.keys.get('lid',0),lid); return s
    def nose_at(s,tgt,H=None,neck=.4):
        """move the hips so the nose tip sits exactly on tgt; H = world turn of the head"""
        if H is not None: s.head(H,neck)
        s.fk(); s.root=s.root+np.asarray(tgt,float)-s.nosepos(); s.fk(); return s
    def limb(s,a,b,c,tgt,pole,W=None,soft=.985):
        """two-bone reach: c lands on tgt, the middle joint points to pole"""
        s.fk(); A=s.P[I[a]]; L1=s.sk.len(a,b); L2=s.sk.len(b,c); d=np.asarray(tgt,float)-A; l=np.linalg.norm(d); r=clamp(l,.05*L1+abs(L1-L2),(L1+L2)*soft); u=d/max(l,1e-9); x=(L1*L1-L2*L2+r*r)/(2*r); h=np.sqrt(max(L1*L1-x*x,0)); p=np.asarray(pole,float); p=nrm(p-u*(p@u)); B=A+u*x+p*h; C=A+u*r
        ra=nrm(s.sk.p0[I[b]]-s.sk.p0[I[a]]); rb=nrm(s.sk.p0[I[c]]-s.sk.p0[I[b]]); ax=nrm(np.cross(B-A,C-B)) if h>1e-4 else None; r0=nrm(np.cross(ra,rb)) if np.linalg.norm(np.cross(ra,rb))>.02 else np.array([1,0,0.])
        if a[:5]=='thigh': r0=np.array([1.,0,0]); 
        if ax is None: ax=s.W[I[a]]@r0
        s.setW(a,frame(B-A,ax)@frame(ra,r0).T); s.fk(); s.setW(b,frame(C-B,ax)@frame(rb,r0).T); s.fk()
        if W is not None: s.setW(c,W)
        s.fk(); return s
    def hand(s,k,tgt,f,n,pole=None,k_=1,curl=None,where='palm',twist=.5):
        """palm centre (or index tip) of hand k on tgt; f: where the fingers point, n: where the palm faces"""
        h=s.sk.hand[k]; W=frame(f,n)@frame(h['f'],h['n']).T; 
        if curl is not None: s.fingers(k,curl)
        s.fk(); A0=s.at('hand'+k); c=h['c' if where=='palm' else 'tip']; w=np.asarray(tgt,float)-W@(c-s.sk.p0[I['hand'+k]])
        if k_<1: w=A0+(w-A0)*k_; W=mix(s.W[I['hand'+k]],W,k_)
        if pole is None: pole=s.W[I['spine2']]@np.array([.5 if k=='L' else -.5,.35,-.8])
        s.limb('uarm'+k,'farm'+k,'hand'+k,w,pole,W)
        # share the wrist's twist with the forearm
        F=s.W[I['farm'+k]]; ax=nrm(s.P[I['hand'+k]]-s.P[I['farm'+k]]); v=logv(W@F.T)@ax; s.setW('farm'+k,expv(ax*v*twist)@F); s.fk(); s.setW('hand'+k,W); s.fk(); return s
    def fingers(s,k,curl=20,thumb=None,spread=0):
        """curl: degrees per joint, number or dict per finger"""
        h=s.sk.hand[k]
        for q,f in enumerate(('index','middle','ring','pinky')):
            c=curl[f] if isinstance(curl,dict) else curl
            for i in(0,1,2): s.D[I[f'{f}{i}{k}']]=rot(h['curl'],c*(1,1,.7)[i])@(rot(h['n'],(1.5-q)*spread*(1 if k=='L' else -1)) if i==0 else np.eye(3))
        t=(curl if not isinstance(curl,dict) else curl.get('thumb',20))*.45 if thumb is None else thumb; tx=nrm(s.sk.p0[I['thumb1'+k]]-s.sk.p0[I['thumb0'+k]]); a=nrm(np.cross(tx,h['n']))
        for i in(0,1,2): s.D[I[f'thumb{i}{k}']]=rot(a,t*(.6,1,1)[i])
        return s
    def foot(s,k,pos,yaw=0,pitch=0,pole=None):
        """sole of foot k at pos (heel-ankle column), pitch>0 lifts the heel"""
        a0=s.sk.p0[I['foot'+k]]; W=rz(yaw)@rx(pitch); t0=s.sk.p0[I['toe'+k]]; tgt=np.asarray(pos,float)
        if pitch>0: piv=W@np.array([0,0,0]); tgt=tgt+rz(yaw)@(t0-a0)*[1,1,0]-W@((t0-a0)*[1,1,1])+[0,0,t0[2]]-[0,0,0]
        else: tgt=tgt+[0,0,a0[2]]
        s.limb('thigh'+k,'calf'+k,'foot'+k,tgt,rz(yaw)@np.array([.12 if k=='L' else -.12,-1,.0]) if pole is None else pole,W,.999)
        if pitch>0: s.D[I['toe'+k]]=rx(-pitch)
        else: s.D[I['toe'+k]]=np.eye(3)
        s.fk(); return s
    def plant(s,spread=.10,x=0,y=0,yaw=0,back=0):
        """both feet flat on the floor beside (x,y)"""
        R=rz(yaw)
        for k,g in(('L',1),('R',-1)): s.foot(k,np.array([x,y,0])+R@np.array([g*spread,back*g,0]),yaw+g*8)
        return s
    def face(s,**k): s.keys.update(k); return s
_h={}
def _hip(name):
    if name not in _h: _h[name]=float(np.median(clip(name)[1][:,0,2])) if 'crouch' not in name and 'sit' not in name else (.92 if name[0]=='f' else 1.0)
    return _h[name]
