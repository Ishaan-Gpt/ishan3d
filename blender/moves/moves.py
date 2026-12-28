"""Recorded movement by name, on any character of this family.
    from moves import *
    dev=Body('dev')
    m=dev.do('walk')                      # turns of every bone, 30 a second, inside the joint ranges, feet planted
    m=dev.do('pick_up',at=(1,0,90),mirror=False,speed=1.,start=0,end=None)
    m.hold('R',t0,t1,matrix,palm,palm_direction,finger_direction,'grip')   # a hand that must meet a real thing
    m.save('dev','S1.npz')                # what the film's scene file reads
Every person faces -Y, Z is up, metres."""
import numpy as np, json, os, sys
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from act import nrm,mm,mv,frame,gs,E,slerp,Skel,fk,POSE,F5,noise,mj
from scipy.spatial.transform import Rotation as Ro
import rules
SD=('Left','Right'); up=np.array([0,0,1.]); T_=lambda A:np.swapaxes(A,-1,-2)
MASS=dict(Hips=(.142,'Hips','Spine1',.4),Spine1=(.139,'Spine1','Spine2',.5),Spine2=(.216,'Spine2','Neck',.35),Head=(.081,'Head','crown',.45),Arm=(.028,'Arm','ForeArm',.436),ForeArm=(.016,'ForeArm','Hand',.43),Hand=(.006,'Hand','HandMiddle1',.8),UpLeg=(.100,'UpLeg','Leg',.433),Leg=(.0465,'Leg','Foot',.433),Foot=(.0145,'Foot','ToeBase',.5))   # share of the body's weight, Winter, Biomechanics and Motor Control of Human Movement
def smooth_u(u): u=np.clip(u,0,1); return u*u*(3-2*u)
class Clip:
    """one recorded move, free of any body: frames of every bone in the world, hips path in leg lengths"""
    def __init__(s,name):
        Z=np.load(f'{H}/moves/{name}.npz',allow_pickle=True); s.name=name; s.info=json.loads(str(Z['info'])); s.b=[str(x) for x in Z['bones']]; q=Z['quat'].astype(float); s.F={b:Ro.from_quat(q[:,i]).as_matrix() for i,b in enumerate(s.b)}; s.hip=Z['hip'].astype(float); s.ball={k:Z['ball'+k].astype(float) for k in 'LR'}; s.on={k:Z['on'+k].astype(bool) for k in 'LR'}; s.wr={k:Z['wrist'+k].astype(float) for k in 'LR'}; s.n=len(s.hip)
    def cut(s,a,b):
        for d in(s.F,s.ball,s.on,s.wr): 
            for k in d: d[k]=d[k][a:b]
        s.hip=s.hip[a:b]; s.n=len(s.hip); return s
    def retime(s,speed):
        """speed: a number, or a list of which recorded picture (30 a second, may be a fraction) to show at each new one"""
        if np.ndim(speed)==0 and speed==1: return s
        from scipy.spatial.transform import Slerp; t=np.arange(0,s.n-1+1e-6,speed) if np.ndim(speed)==0 else np.clip(np.asarray(speed,float),0,s.n-1); g=np.arange(s.n); L=lambda x:np.stack([np.interp(t,g,x[:,i]) for i in range(x.shape[1])],1)
        s.F={k:Slerp(g,Ro.from_matrix(v))(t).as_matrix() for k,v in s.F.items()}; s.hip=L(s.hip); s.ball={k:L(v) for k,v in s.ball.items()}; s.wr={k:L(v) for k,v in s.wr.items()}; s.on={k:v[np.round(t).astype(int)] for k,v in s.on.items()}; s.n=len(t); return s
    def join(s,o,blend=.5):
        """goes over into another move: it starts where this one ends, turned the same way; feet that have to move are lifted"""
        m=int(round(blend*30)); yaw=lambda F:np.arctan2(F[1,0],F[0,0]); R=Ro.from_euler('Z',yaw(s.F['Hips'][-m])-yaw(o.F['Hips'][0])).as_matrix(); h0=o.hip[0]*[1,1,0]; h1=s.hip[-1]*[1,1,0]; f=lambda x:(x-h0)@R.T+h1; w=smooth_u((np.arange(m)+1)/(m+1)); mix=lambda a,b:np.concatenate([a[:-m],a[-m:]*(1-w)[:,None]+b[:m]*w[:,None],b[m:]])
        for k in s.F: s.F[k]=np.concatenate([s.F[k][:-m],slerp(s.F[k][-m:],R@o.F[k][:m],w),R@o.F[k][m:]])
        s.hip=mix(s.hip,f(o.hip)); s.wr={k:mix(s.wr[k],f(o.wr[k])) for k in 'LR'}
        for i,k in enumerate('LR'):
            a,b=s.ball[k],f(o.ball[k]); d=np.linalg.norm((b[0]-a[-1])[:2]); u=np.clip((np.arange(m)-i*m*.42)/(m*.55),0,1); v=smooth_u(u)[:,None]; q=a[-1:]*(1-v)+b[m-1:m]*v; q[:,2]+=np.sin(np.pi*u)*min(.09,d*.5); s.ball[k]=np.concatenate([a[:-m],q,b[m:]]); mv_=(u>0)&(u<1)&(d>.02); s.on[k]=np.concatenate([s.on[k][:-m],~mv_,o.on[k][m:]])
        s.n=len(s.hip); return s
    def mirrored(s):
        M=np.diag([-1.,1,1]); sw=lambda b:b.replace('Left','#').replace('Right','Left').replace('#','Right'); f2=lambda b,A:M@A@(np.diag([1,-1,1]) if b.endswith(('Arm','Leg')) else np.diag([1,1,-1]) if b.endswith(('Hand','Foot')) else M)
        s.F={sw(b):f2(b,A) for b,A in s.F.items()}; m=lambda x:x*np.array([-1.,1,1]); s.hip=m(s.hip); s.ball=dict(L=m(s.ball['R']),R=m(s.ball['L'])); s.wr=dict(L=m(s.wr['R']),R=m(s.wr['L'])); s.on=dict(L=s.on['R'],R=s.on['L']); return s
def limb_frames(S):
    """the same frames on the character's own resting body, so that a recorded frame says where its bone goes"""
    p=S.at; o={}
    for L in SD:
        u,f=p(L+'ForeArm')-p(L+'Arm'),p(L+'Hand')-p(L+'ForeArm'); h=nrm(np.cross(u,f)); o[L+'Arm']=frame(u[None],h[None])[0]; o[L+'ForeArm']=frame(f[None],h[None])[0]; fd,nr,_=S.H[L]; o[L+'Hand']=frame(fd[None],nr[None])[0]; x=np.array([[1.,0,0]])
        o[L+'UpLeg']=frame((p(L+'Leg')-p(L+'UpLeg'))[None],x)[0]; o[L+'Leg']=frame((p(L+'Foot')-p(L+'Leg'))[None],x)[0]; d=p(L+'ToeBase')-p(L+'Foot'); o[L+'Foot']=o[L+'ToeBase']=frame((d*[1,1,0])[None],up[None])[0]
    return o
class Body:
    def __init__(s,skel,age=35,sex='m',kg=None,ranges='normal'):
        """skel: a name from people.json (dev, rosa, zuri, bell) or the bone file of any other person of this mesh, then with age and sex"""
        P=json.load(open(H+'/people.json'))
        if isinstance(skel,str) and skel in P: age,sex,kg=P[skel]['age'],P[skel]['sex'],P[skel]['kg']; skel=f'{H}/people/{skel}_skel.json'
        s.S=skel if isinstance(skel,Skel) else Skel(skel if os.path.exists(skel) else f'{H}/{skel}'); s.fr=limb_frames(s.S); s.age,s.sex=age,sex; s.J=rules.Joints(s.S,age,sex); s.ranges=ranges; s.knees(); s.tall=s.S.m['crown'][2]; s.kg=kg or 23.*s.tall**2
    def knees(s):
        # the knee bends about the mesh's own knee axis, so the shin never twists as it bends
        p=s.S.at
        for L,sd in zip(SD,('_l','_r')): x=(rules.B.T@s.J.R0['thigh'+sd]@s.J.ax['shin'+sd][0])[None]; s.fr[L+'UpLeg']=frame((p(L+'Leg')-p(L+'UpLeg'))[None],x)[0]; s.fr[L+'Leg']=frame((p(L+'Foot')-p(L+'Leg'))[None],x)[0]
    def do(s,name,at=(0,0,0),mirror=False,speed=1.,start=0,end=None,ranges=None,fingers='rest',**k):
        if isinstance(name,Clip): return Take(s,name,at,ranges or s.ranges,fingers,**k)
        c=Clip(name); fps=30; c.cut(int(start*fps),None if end is None else int(end*fps)); 
        if mirror: c.mirrored()
        return Take(s,c.retime(speed),at,ranges or s.ranges,fingers,**k)
class Take:
    def __init__(s,B,c,at,ranges,fingers='rest',solve=True):
        s.B=B; S=s.S=B.S; s.c=c; s.n=c.n; s.ranges=ranges; s.pose={k:[(0.,fingers)] for k in 'LR'}; s.t=np.arange(s.n)/30; p=S.at; s.L=sum(S.leg); n=s.n; Rz=E((at[2],0,0))[0]; s.Rz=Rz
        D={}
        for b,A in c.F.items(): D[b]=Rz@(mm(A,np.broadcast_to(B.fr[b].T,A.shape)) if b in B.fr else A)
        s.D=D; o0=np.array([c.hip[0,0],c.hip[0,1],0]); s.at=np.array([at[0],at[1],0.]); W=lambda x:(x-o0)*s.L@Rz.T+s.at
        hm=(p('LeftUpLeg')+p('RightUpLeg'))/2; s.root=W(c.hip)-mv(D['Hips'],np.broadcast_to(hm-p('Hips'),(n,3))); s.root[:,2]+=p('LeftFoot')[2]; s.goal={}
        s.balls={k:W(c.ball[k]) for k in 'LR'}; s.holds=[]
        if solve: s.solve()
    def shift(s,x):
        s.root=s.root+x; s.balls={k:v+x*np.array([1,1,0]) for k,v in s.balls.items()}; return s
    def hold(s,k,t0,t1,M,p,n,f,pose='grip',blend=.35,pole=None,bar=None,r=0.,apart=None): s.holds.append(dict(bar=bar,r=r,apart=apart,k=k,a=t0,b=t1,M=M,p=p,n=n,f=f,bl=blend,pole=pole)); s.pose[k]+=[(t0-blend*.6,pose),(t1+blend*.8,'rest')] if t1<s.t[-1] else [(max(0,t0-blend*.6),pose)]; return s
    # ---- feet: planted where they land, never through the floor
    def feet(s):
        S=s.S; p=S.at; D=s.D; n=s.n; ft={}
        for k,L in zip('LR',SD):
            on=s.c.on[k]; b=s.balls[k].copy(); bh=p(L+'ToeBase')[2]; b[:,2]=np.maximum(b[:,2],0)+bh; g=np.arange(n); seg=np.flatnonzero(np.diff(np.r_[0,on.astype(int),0])).reshape(-1,2); K=[];V=[]
            for a,e in seg: q=np.median(b[a:e],0); q[2]=bh; K+=list(range(a,e)); V+=[q-b[i] for i in range(a,e)]
            if K:
                K=np.array(K);V=np.array(V); d=np.zeros((n,3)); j=np.searchsorted(K,g,'right')-1; i0=np.clip(j,0,len(K)-1); i1=np.clip(j+1,0,len(K)-1); u=np.where(K[i1]>K[i0],(g-K[i0])/np.maximum(K[i1]-K[i0],1),0); u=np.where(g<K[0],0,smooth_u(u))[:,None]; d=V[i0]*(1-u)+V[i1]*u; b=b+d
            F=D[L+'Foot']; tb=p(L+'ToeBase')-p(L+'Foot'); hl=S.m['heel'+k]-p(L+'ToeBase'); hl=np.array([hl[0],hl[1],-bh]); tp=S.m['toe'+k]-p(L+'ToeBase'); tp=np.array([tp[0],tp[1],-bh])
            # a planted ball: the heel may rise from it but not sink; whatever point is lowest rests on the floor
            fw=nrm(mv(F,np.broadcast_to(np.array([p(L+'ToeBase')[0]-p(L+'Foot')[0],p(L+'ToeBase')[1]-p(L+'Foot')[1],0]),(n,3)))); pit=np.arcsin(np.clip(fw[:,2],-1,1)); fix=np.where(on,np.maximum(pit,0),0); fix=gs(fix[:,None],1.)[:,0]; side=nrm(np.cross(fw,up)); F=mm(Ro.from_rotvec(-side*fix[:,None]).as_matrix(),F); roll=np.arcsin(np.clip(mv(F,np.broadcast_to(np.array([1.,0,0]),(n,3)))[:,2],-1,1)); w=gs(on.astype(float)[:,None],1.5)[:,0]; F=mm(Ro.from_rotvec(nrm(fw*[1,1,0])*(-roll*w)[:,None]).as_matrix(),F)
            low=np.minimum(mv(F,np.broadcast_to(hl,(n,3)))[:,2],0)+b[:,2]; tz=mv(F,np.broadcast_to(tp,(n,3)))[:,2]; toeup=np.where(tz+b[:,2]<.0,1,0); b[:,2]+=np.maximum(0,-low); D[L+'Foot']=F
            yaw=np.degrees(np.arctan2(fw[:,0],-fw[:,1])); ry=E(np.stack([yaw,0*yaw,0*yaw],1)); s0=p(L+'ToeBase')-p(L+'Foot'); y0=np.degrees(np.arctan2(s0[0],-s0[1])); flat=mm(ry,np.broadcast_to(E((-y0,0,0))[0],(n,3,3))); down=np.clip(-np.degrees(np.arcsin(np.clip(fw[:,2],-1,1)))/8,0,1)*np.clip(1-(b[:,2]-bh)/.04,0,1); Q=slerp(F,flat,gs(np.maximum(down,w)[:,None],.8)[:,0]); tz=mv(Q,np.broadcast_to(tp,(n,3))); up_=np.maximum(0,-(tz[:,2]+b[:,2])); D[L+'ToeBase']=mm(Ro.from_rotvec(side*np.arcsin(np.clip(up_/np.linalg.norm(tp),0,.9))[:,None]*1.1).as_matrix(),Q)
            ft[k]=(b,b-mv(F,np.broadcast_to(tb,(n,3))))
        s.ft=ft; return ft
    def legs(s,drop=True):
        S=s.S; p=S.at; D=s.D; n=s.n; L1,L2=S.leg; ft=s.ft; Lm=(L1+L2)*.994
        hip=lambda k:s.root+mv(D['Hips'],np.broadcast_to(p(k+'UpLeg')-p('Hips'),(n,3)))
        if drop:      # a leg that would be too short brings the hips down, gently
            need=np.zeros(n)
            for k,L in zip('LR',SD): d=ft[k][1]-hip(L); h=np.linalg.norm(d[:,:2],axis=1); z=np.sqrt(np.maximum(Lm**2-h**2,.01)); need=np.maximum(need,(-d[:,2]-z)*(s.c.on[k]|(s.c.on['L']|s.c.on['R']==0)))
            from scipy.ndimage import maximum_filter1d; s.root=s.root-up*gs(np.maximum(0,maximum_filter1d(need,5))[:,None],2.)
        s.kn={}
        for k,L in zip('LR',SD):
            A=ft[k][1]; Hj=hip(L); d=A-Hj; l=np.linalg.norm(d,axis=1); r=np.clip(l,abs(L1-L2)+.05,Lm); u=d/l[:,None]; hx=nrm(mm(D[L+'UpLeg'],np.broadcast_to(s.B.fr[L+'UpLeg'],(n,3,3)))[:,:,1]); fw=nrm(np.cross(u,hx)); X=(L1*L1-L2*L2+r*r)/(2*r); h=np.sqrt(np.maximum(L1*L1-X*X,1e-9)); K=Hj+u*X[:,None]+fw*h[:,None]; An=Hj+u*r[:,None]; hx=nrm(np.cross(fw,u))
            D[L+'UpLeg']=mm(frame(K-Hj,hx),np.broadcast_to(s.B.fr[L+'UpLeg'].T,(n,3,3))); D[L+'Leg']=mm(frame(An-K,hx),np.broadcast_to(s.B.fr[L+'Leg'].T,(n,3,3))); s.kn[k]=l-r
    # ---- shoulders follow the lifted arm; arms keep the recorded directions, or meet a held thing
    def shoulders(s):
        for k,L in zip('LR',SD):
            g=1 if k=='L' else -1; d=mv(T_(s.D['Spine2']),mv(s.D[L+'Arm'],np.broadcast_to(nrm(s.S.at(L+'ForeArm')-s.S.at(L+'Arm')),(s.n,3)))); lift=np.degrees(np.arccos(np.clip(-d[:,2],-1,1))); fw=np.degrees(np.arcsin(np.clip(-d[:,1],-1,1))); a=np.clip((lift-30)*.36*.7184,0,28); f=np.clip(fw,-60,90)*.16; s.D[L+'Shoulder']=mm(s.D['Spine2'],Ro.from_euler('YZ',np.stack([-g*a,-g*f],1),degrees=True).as_matrix())
    def sh(s,L): p=s.S.at; o=s.P[:,s.S.i[L+'Shoulder']]; return o+mv(s.D[L+'Shoulder'],np.broadcast_to(p(L+'Arm')-p(L+'Shoulder'),(s.n,3)))
    def handR(s,L,n,f): f0,n0,_=s.S.H[L]; return mm(frame(f,n),np.broadcast_to(frame(f0[None],n0[None])[0].T,(len(f),3,3)))
    def reach(s,L,wr,w,pole=None):
        """two bones to the wrist place wr, by weight w, elbow kept on the side it was"""
        S=s.S; p=S.at; A1,A2=S.arm; D=s.D; n=s.n; sh=s.sh(L); El=sh+mv(D[L+'Arm'],np.broadcast_to(p(L+'ForeArm')-p(L+'Arm'),(n,3))); W0=El+mv(D[L+'ForeArm'],np.broadcast_to(p(L+'Hand')-p(L+'ForeArm'),(n,3))); W=W0+(wr-W0)*w[:,None]; v=W-sh; l=np.linalg.norm(v,axis=1); r=np.clip(l,.12,(A1+A2)*.995); u=v/l[:,None]; e=El-sh if pole is None else (El-sh)*(1-w)[:,None]+mv(D['Spine2'],np.broadcast_to(nrm(np.asarray(pole,float)),(n,3)))*w[:,None]*.3; po=e-u*(e*u).sum(1,keepdims=True); m=np.linalg.norm(po,axis=1,keepdims=True); po=nrm(np.where(m>.02,po,po+mv(D['Spine2'],np.broadcast_to(np.array([0,.02,-.03]),(n,3))))); po=nrm(gs(po,.8)-u*(gs(po,.8)*u).sum(1,keepdims=True)); X=(A1*A1-A2*A2+r*r)/(2*r); h=np.sqrt(np.maximum(A1*A1-X*X,1e-9)); E2=sh+u*X[:,None]+po*h[:,None]; W2=sh+u*r[:,None]; hg=nrm(np.cross(E2-sh,W2-E2)); fr=s.B.fr
        D[L+'Arm']=mm(frame(E2-sh,hg),np.broadcast_to(fr[L+'Arm'].T,(n,3,3))); D[L+'ForeArm']=mm(frame(W2-E2,hg),np.broadcast_to(fr[L+'ForeArm'].T,(n,3,3))); return l-r
    def fkin(s): s.P,s.G=fk(s.S,s.D,s.root); return s
    def capsules(s):
        """trunk, head and thighs as rounded tubes, measured from the body's own bones"""
        P=s.P; i=s.S.i; z=s.S.at('LeftUpLeg')[2]; w=abs(s.S.at('LeftArm')[0]-s.S.at('RightArm')[0]); f=mv(s.D['Spine2'],np.broadcast_to(np.array([0,-1.,0]),(s.n,3))); fh=mv(s.D['Hips'],np.broadcast_to(np.array([0,-1.,0]),(s.n,3))); a=P[:,i['Spine2']]; 
        return [(P[:,i['Hips']]+fh*.02,P[:,i['Spine2']]+f*.05,w*.42),(a+f*.05,P[:,i['Neck']]-up*.03+f*.02,w*.34),(P[:,i['Head']]+f*.02,P[:,i['Head']]+mv(s.D['Head'],np.broadcast_to(np.array([0,-.02,.11]),(s.n,3))),.095),*[(P[:,i[L+'UpLeg']]+(P[:,i[L+'Leg']]-P[:,i[L+'UpLeg']])*.15,P[:,i[L+'Leg']],z*.082) for L in SD]]
    @staticmethod
    def segd(x,a,b): v=b-a; u=np.clip(((x-a)*v).sum(1)/np.maximum((v*v).sum(1),1e-9),0,1); c=a+v*u[:,None]; d=x-c; return np.linalg.norm(d,axis=1),d,u
    def clear(s,it=6):
        """hands and forearms are pushed out of the trunk, head and thighs"""
        for _ in range(it):
            s.fkin(); C=s.capsules()
            for k,L in zip('LR',SD):
                W=s.P[:,s.S.i[L+'Hand']]; K=s.P[:,s.S.i[L+'HandMiddle1']]; El=s.P[:,s.S.i[L+'ForeArm']]; mv_=np.zeros((s.n,3))
                for a,b,r in C:
                    for x,q in((W,.032),(K+(K-W)*.35,.026),(W*.5+El*.5,.036)): d,dv,u=s.segd(x,a,b); g=np.maximum(0,r+q-d); ax=nrm(b-a); fr=mv(s.D['Hips'],np.broadcast_to(np.array([0,-1.,0]),(s.n,3))); fr=nrm(fr-ax*(fr*ax).sum(1,keepdims=True)); m=nrm(dv+fr*(.5*g)[:,None])*g[:,None]; mv_=np.where((np.linalg.norm(m,axis=1)>np.linalg.norm(mv_,axis=1))[:,None],m,mv_)
                w=1-s.heldw(k); mv_=gs(mv_*w[:,None],1.2)
                if np.abs(mv_).max()>1e-3: s.reach(L,W+mv_,np.ones(s.n))
        s.fkin()
    def heldw(s,k):
        w=np.zeros(s.n)
        for h in s.holds:
            if h['k']==k: w=np.maximum(w,smooth_u((s.t-h['a']+h['bl'])/h['bl'])*(1-smooth_u((s.t-h['b'])/h['bl'])))
        return w
    def swing(s,L,wr,a):
        """upper arm and forearm for a wrist place, with the elbow swung by a degrees round the line from shoulder to wrist"""
        p=s.S.at; A1,A2=s.S.arm; sh=s.sh(L); v=wr-sh; l=np.linalg.norm(v,axis=1); r=np.clip(l,.14,(A1+A2)*.99); u=v/l[:,None]; g=1 if L=='Left' else -1; e=mv(s.D['Spine2'],np.broadcast_to(nrm(np.array([g*.55,.25,-.8])),(s.n,3))); po=nrm(e-u*(e*u).sum(1,keepdims=True)); po=mv(Ro.from_rotvec(u*np.radians(a)[:,None]).as_matrix(),po); X=(A1*A1-A2*A2+r*r)/(2*r); h=np.sqrt(np.maximum(A1*A1-X*X,1e-9)); El=sh+u*X[:,None]+po*h[:,None]; W=sh+u*r[:,None]; hg=nrm(np.cross(El-sh,W-El)); fr=s.B.fr; bt=lambda b:np.broadcast_to(fr[L+b].T,(s.n,3,3)); return mm(frame(El-sh,hg),bt('Arm')),mm(frame(W-El,hg),bt('ForeArm')),l-r,El
    def face(s,most=42.):
        """when both hands hold something, the chest turns to it as far as a back can; the head keeps looking where it looked"""
        w=np.minimum(s.heldw('L'),s.heldw('R')); 
        if w.max()<.01: return
        c=0
        for k in 'LR': h=next(h for h in s.holds if h['k']==k); M=np.broadcast_to(h['M'],(s.n,4,4)); c=c+(mv(M[:,:3,:3],np.broadcast_to(np.asarray(h['p'],float),(s.n,3)))+M[:,:3,3])/2
        s.fkin(); f=mv(s.D['Spine2'],np.broadcast_to(np.array([0,-1.,0]),(s.n,3))); d=c-s.P[:,s.S.i['Spine2']]; a=np.degrees(np.unwrap(np.arctan2(f[:,0]*d[:,1]-f[:,1]*d[:,0],f[:,0]*d[:,0]+f[:,1]*d[:,1]))); a=gs((most*np.tanh(a/most)*w)[:,None],2.)[:,0]; ax=nrm(s.P[:,s.S.i['Neck']]-s.P[:,s.S.i['Spine']])
        for b,u in(('Spine',.3),('Spine1',.65),('Spine2',1.),('Neck',.5)): s.D[b]=mm(Ro.from_rotvec(ax*np.radians(a*u)[:,None]).as_matrix(),s.D[b])
        s.D=s.B.J.apply(s.D,'full',only=[]) if 0 else s.D; s.turned=a; s.shoulders()
    def grips(s):
        """a held thing decides where the palm is. What is left free (the elbow, and the hand round a round thing) goes where wrist, forearm and shoulder are nearest to normal"""
        s.miss={}; J=s.B.J
        for h in s.holds:
            k=h['k']; L='Left' if k=='L' else 'Right'; sd='_l' if k=='L' else '_r'; g=1 if k=='L' else -1; M=np.broadcast_to(h['M'],(s.n,4,4)); bc=lambda v:np.broadcast_to(np.asarray(v,float),(s.n,3)); q=mv(M[:,:3,:3],bc(h['p']))+M[:,:3,3]; nn=nrm(mv(M[:,:3,:3],bc(h['n']))); f=nrm(mv(M[:,:3,:3],bc(h['f']))); w=smooth_u((s.t-h['a']+h['bl'])/h['bl'])*(1-smooth_u((s.t-h['b'])/h['bl'])); p=s.S.at; off=s.S.m['palm'+k]+s.S.H[L][1]*.022-p(L+'Hand'); s.fkin(); J.table({b:v[:1] for b,v in s.D.items()}); sub=np.arange(0,s.n,3); best=[]; C=s.capsules(); ax=None if h['bar'] is None else nrm(mv(M[:,:3,:3],bc(h['bar']))); ce=q+nn*h['r']
            v=q-s.sh(L); far=np.linalg.norm(v,axis=1); cl=s.sh(L)-s.P[:,s.S.i[L+'Shoulder']]; need=np.clip((far-.93*sum(s.S.arm)-.02)/np.linalg.norm(cl,axis=1),0,np.radians(26))*w; s.D[L+'Shoulder']=mm(Ro.from_rotvec(nrm(np.cross(cl,v))*gs(need[:,None],2.)).as_matrix(),s.D[L+'Shoulder']); s.fkin()      # the shoulder comes forward for a far thing
            tr=rules.B@s.D['Spine2']@rules.B.T
            def pose(ba,sw):
                if ax is None: n2,f2,q2=nn,f,q
                else: T=Ro.from_rotvec(ax*np.radians(ba)[:,None]).as_matrix(); n2,f2=mv(T,nn),mv(T,f); q2=ce-n2*h['r']
                R=s.handR(L,n2,f2); A,F,sh_,El=s.swing(L,q2-mv(R,np.broadcast_to(off,(s.n,3))),sw); return A,F,R,q2,sh_,El
            BA=[0.] if ax is None else list(np.arange(-180,180,20.)); SW=np.arange(-75,76,15.); cost=[];
            for ba in BA:
                for sw in SW:
                    A,F,R,q2,sh_,El=pose(np.full(s.n,ba),np.full(s.n,sw)); Wf=J.W(F[sub],L,'forearm'); x,e,_=J.dec('wrist'+sd,mm(T_(Wf),J.W(R[sub],L,'hand'))); c=0
                    for i,key in enumerate(('radius'+sd+'.supination','hand'+sd+'.flexion','hand'+sd+'.deviation')): lm=J.lim[key]; mid=(lm[2]+lm[3])/2; half=(lm[3]-lm[2])/2; c=c+.15*((x[:,i]-mid)/half)**2+(np.maximum(0,np.abs(x[:,i]-mid)-half)/9.)**2
                    li,pl,tu,_=J.arm(sd,mm(T_(tr[sub]),J.W(A[sub],L,'upper_arm'))); ez,hd,t0,t1,e0,e1=J.armrange(li,pl); cc=(t0+t1)/2; tu=cc+(tu-cc+180)%360-180; c=c+(np.maximum(0,np.maximum(e0-tu,tu-e1))/12.)**2+(np.maximum(0,li-ez)/12.)**2+(sw/60.)**2*.5+(np.maximum(0,sh_[sub])/.012)**2
                    for a_,b_,r_ in C[:2]: c=c+(np.maximum(0,r_+.045-s.segd(El,a_,b_)[0][sub])/.03)**2
                    if h['apart'] is not None and ax is not None: v1=nrm(q2-ce)[sub]; v2=nrm((h['apart']-ce)-ax*((h['apart']-ce)*ax).sum(1,keepdims=True))[sub]; c=c+(np.maximum(0,(v1*v2).sum(1)-.35)*6)**2
                    cost.append(c)
            cost=np.array(cost).reshape(len(BA),len(SW),len(sub)); 
            # the best path through time: neighbours in time may differ by little
            V=np.stack(np.meshgrid(BA,SW,indexing='ij'),-1).reshape(-1,2); cost=cost.reshape(len(V),-1); dB=np.abs((V[:,None,0]-V[None,:,0]+180)%360-180); dS=np.abs(V[:,None,1]-V[None,:,1]); tr_=(dB/25.)**2*1.5+(dS/20.)**2; act=w[sub]>.02; tot=cost[:,0]*act[0]; bk=[]
            for i in range(1,len(sub)): z=tot[None]+tr_; j=z.argmin(1); bk.append(j); tot=z[np.arange(len(V)),j]+cost[:,i]*act[i]
            j=[int(tot.argmin())]; [j.insert(0,int(b_[j[0]])) for b_ in reversed(bk)]; way=V[j]; ba=np.degrees(np.unwrap(np.radians(way[:,0]))); it=lambda v:gs(np.interp(np.arange(s.n),sub,v)[:,None],3.)[:,0]; A,F,R,q2,sh_,El=pose(it(ba),it(way[:,1]))
            s.D[L+'Arm']=slerp(s.D[L+'Arm'],A,w); s.D[L+'ForeArm']=slerp(s.D[L+'ForeArm'],F,w); s.D[L+'Hand']=slerp(s.D[L+'Hand'],R,w)
            if s.ranges!='off': s.D=J.apply(s.D,'full',only=[L+'Hand']); s.fkin(); o2=mv(s.D[L+'Hand'],np.broadcast_to(off,(s.n,3))); s.reach(L,q2-o2,w)      # the palm stays on the thing; a wrist at its limit lets the hand tilt
            s.fkin(); pal=s.P[:,s.S.i[L+'Hand']]+mv(s.D[L+'Hand'],np.broadcast_to(off,(s.n,3))); on=(s.t>=h['a'])&(s.t<=h['b']); s.miss.setdefault(k,[]).append(float(1000*np.linalg.norm(pal-q2,axis=1)[on].max()) if on.any() else 0.); h['at']=q2; h['off']=1000*np.linalg.norm(pal-q2,axis=1); h['res']=(q2-pal)*w[:,None]
    def wrist(s,L,w):
        if s.ranges!='off': s.D=s.B.J.apply(s.D,s.ranges,only=[L+'Hand'])
    def fingers(s):
        S=s.S; p=S.at; n=s.n
        for k,L in zip('LR',SD):
            fw,nr,_=S.H[L]; K=sorted(s.pose[k],key=lambda q:q[0]); v=lambda q:np.r_[np.ravel(POSE[q][:5]),POSE[q][5]]; pz=np.tile(v(K[0][1]),(n,1)).astype(float)
            for (t0,q) in K[1:]: pz=pz+(v(q)-pz)*mj((s.t-t0)/.35)[:,None]
            wob=noise(n,[3.]*5,1.1,7 if k=='L' else 8) if n>1 else np.zeros((n,5)); g=1 if k=='L' else -1
            for j,F in enumerate(F5):
                b=[p(f'{L}Hand{F}{i}') for i in(1,2,3)]; d0=nrm(b[1]-b[0]); ax=nrm(np.cross(d0,nr)) if F!='Thumb' else nrm(np.cross(d0,nrm(p(L+'HandRing1')-p(L+'HandIndex1'))+nr*.6)); side=pz[:,15]*(1.5,.3,-1.,-2.2,0)[j]*g; G=s.D[L+'Hand']
                for i in(0,1,2):
                    an=pz[:,3*j+i]+wob[:,j]*(F!='Thumb')-(12 if F!='Thumb' and i<2 else 0); T=Ro.from_rotvec(np.radians(an)[:,None]*ax).as_matrix(); T=mm(Ro.from_rotvec(np.radians(side)[:,None]*nr*-1).as_matrix(),T) if i==0 else T; G=mm(G,T); s.D[f'{L}Hand{F}{i+1}']=G
    def solve(s):
        S_=s.S; J=s.B.J; s.raw={k:v.copy() for k,v in s.D.items()}
        if s.ranges!='off': s.D=J.apply(s.D,s.ranges)
        s.feet(); s.legs()
        if s.ranges!='off':      # an ankle that cannot tilt that far lets the foot roll onto its edge; the ball stays where it is
            for _ in range(2):
                D=J.apply(s.D,'full',only=['LeftFoot','RightFoot'])
                for k,L in zip('LR',SD): C=Ro.from_matrix(mm(D[L+'Foot'],T_(s.D[L+'Foot']))).as_rotvec(); C=Ro.from_rotvec(gs(C,1.)).as_matrix(); s.D[L+'Foot']=mm(C,s.D[L+'Foot']); s.D[L+'ToeBase']=mm(C,s.D[L+'ToeBase']); b,_a=s.ft[k]; s.ft[k]=(b,b-mv(s.D[L+'Foot'],np.broadcast_to(S_.at(L+'ToeBase')-S_.at(L+'Foot'),(s.n,3))))
                s.legs(True)
        s.fkin()
        for k,L in zip('LR',SD):      # toes bend up rather than go through the floor
            q=S_.at(L+'ToeBase'); tp=S_.m['toe'+k]-q; tp=np.array([tp[0],tp[1],-q[2]]); v=mv(s.D[L+'ToeBase'],np.broadcast_to(tp,(s.n,3))); g=np.maximum(0,-(v[:,2]+s.P[:,S_.i[L+'ToeBase'],2])); si=nrm(np.cross(v*[1,1,0],up)); s.D[L+'ToeBase']=mm(Ro.from_rotvec(si*np.arcsin(np.clip(g/np.linalg.norm(tp)*1.15,0,.9))[:,None]).as_matrix(),s.D[L+'ToeBase'])
        s.shoulders(); s.fkin(); s.clear()
        if s.holds:
            s.face(); s.grips()
            for _ in range(3):      # what the arms alone cannot reach, the hips give: they move over the planted feet
                res=[h['res'] for h in s.holds]; m=np.stack([np.linalg.norm(x,axis=1) for x in res]); 
                if m.max()<.008: break
                j=m.argmax(0); v=np.stack(res)[j,np.arange(s.n)]; v=gs(v,2.5)*1.15; l=np.linalg.norm(v,axis=1,keepdims=True); v=v*np.minimum(1,.07/np.maximum(l,1e-6)); s.root=s.root+v*[1,1,.6]; s.legs(True); s.shoulders(); s.fkin(); s.grips()
        if s.ranges!='off': s.D=J.apply(s.D,s.ranges,only=[L+q for L in SD for q in('Hand','Foot')]) if 0 else s.D
        s.fingers(); s.fkin(); return s
    # ---- weight
    def com(s):
        P=s.P; i=s.S.i; tot=0; c=0; cr=P[:,i['Head']]+mv(s.D['Head'],np.broadcast_to(s.S.m['crown']-s.S.at('Head'),(s.n,3))); g=lambda b:cr if b=='crown' else P[:,i[b]]
        for b,(m,a,e,f) in MASS.items():
            for L in(SD if b in('Arm','ForeArm','Hand','UpLeg','Leg','Foot') else ('',)): x=g(L+a) if a!='crown' else cr; y=g(L+e) if e!='crown' else cr; c=c+m*(x+(y-x)*f); tot+=m
        return c/tot
    def soles(s):
        """four floor points of each foot"""
        o={}
        for k,L in zip('LR',SD): b=s.P[:,s.S.i[L+'ToeBase']]; bh=s.S.at(L+'ToeBase'); hl=s.S.m['heel'+k]-bh; tp=s.S.m['toe'+k]-bh; o[k]=(b+mv(s.D[L+'Foot'],np.broadcast_to(np.array([hl[0],hl[1],-bh[2]]),(s.n,3))),b+mv(s.D[L+'ToeBase'],np.broadcast_to(np.array([tp[0],tp[1],-bh[2]]),(s.n,3))))
        return o
    def measure(s):
        """what a viewer would call wrong, in numbers"""
        r={}; so=s.soles(); sl=0; 
        for k in 'LR':
            on=s.c.on[k]; b=s.P[:,s.S.i[('Left' if k=='L' else 'Right')+'ToeBase']]; d=np.linalg.norm(np.diff(b[:,:2],axis=0),axis=1)*1000; j=on[1:]&on[:-1]; sl=max(sl,d[j].max() if j.any() else 0)
        r['foot_slide_mm_per_frame']=round(float(sl),2); r['foot_below_floor_mm']=round(float(1000*max(0,-min(x[:,2].min() for v in so.values() for x in v))),1)
        o=s.B.J.outside(s.D); r['frames_past_normal_pct']=o['normal']; r['past_full_deg']=o['full']; r['worst']=o['worst']
        C=s.capsules(); pen=0; 
        for k,L in zip('LR',SD):
            W=s.P[:,s.S.i[L+'Hand']]; El=s.P[:,s.S.i[L+'ForeArm']]
            for a,b,q in C: 
                for x,e in((W,.03),(W*.5+El*.5,.034)): pen=max(pen,float((q+e-s.segd(x,a,b)[0]).max()))
        r['arm_in_body_mm']=round(1000*max(0,pen),1); v=np.linalg.norm(np.diff(s.P[:,:],2,axis=0),axis=2)*900 if s.n>2 else np.zeros((1,1)); r['sharpest_m_s2']=int(v[:,[s.S.i[b] for b in('Hips','Head','LeftHand','RightHand')]].max()); r['leg_short_mm']=round(1000*max(float(x.max()) for x in s.kn.values()),1)
        if s.holds: r['hand_off_target_mm']={k:round(max(v),1) for k,v in s.miss.items()}
        r['balance_pct']=s.balance(); return r
    def balance(s,tol=.03):
        """share of moments with a planted foot in which the weight, moving as it does, is carried by the feet (centre of pressure within 3 cm of the soles)"""
        c=gs(s.com(),2.); a=np.gradient(np.gradient(c,axis=0),axis=0)*900; z=c[:,:2]-c[:,2:3]*a[:,:2]/np.maximum(9.81+a[:,2:3],2.); so=s.soles(); ok=[];
        for f in range(2,s.n-2):
            pts=[x[f,:2] for k in 'LR' for x in so[k] if x[f,2]<.03]; 
            if not pts: continue
            pts=np.array(pts); d=min(float(np.linalg.norm(z[f]-(p0+(p1-p0)*np.clip((z[f]-p0)@(p1-p0)/max((p1-p0)@(p1-p0),1e-9),0,1)))) for p0 in pts for p1 in pts); q=inside(pts,z[f]); ok.append(q or d<tol+.045)
        return round(100*float(np.mean(ok)),0) if ok else None
    def save(s,who,f,**more): np.savez_compressed(f,**s.film(who),**more)
    def film(s,who): return {who+'|G':np.stack([s.D[b] if b in s.D else np.broadcast_to(np.eye(3),(s.n,3,3)) for b in s.S.n],1).astype('f') if 0 else s.G.astype('f'),who+'|bones':np.array(s.S.n),who+'|root':s.root.astype('f'),who+'|look':np.zeros((s.n,2),'f'),who+'|P':s.P.astype('f')}
def inside(P,q):
    if len(P)<3: return False
    from scipy.spatial import ConvexHull
    try: h=ConvexHull(P)
    except Exception: return False
    return bool((h.equations[:,:2]@q+h.equations[:,2]<=0).all())

if __name__=='__main__':      # python moves.py                       the list
    names=sorted(f[:-4] for f in os.listdir(H+'/moves') if f.endswith('.npz'))      # python moves.py walk dev OUT.npz     one move on one person
    if len(sys.argv)<3: [print(f"{n:20s}{i['seconds']:5.1f} s  {i['what']}") for n in names for i in [Clip(n).info]]
    else: k=Body(sys.argv[2]).do(sys.argv[1]); print(k.measure()); k.save(sys.argv[2],sys.argv[3],frames=np.arange(k.n)) if len(sys.argv)>3 else None
