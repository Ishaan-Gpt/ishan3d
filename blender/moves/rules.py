"""How far every joint may turn: a normal range it stays in by itself and a full range it can never leave, with the rules that tie joints together.
Ranges and rules come with the mesh (joints_source.json: [full low, full high, normal low, normal high]); changes to them, with sources, are in CHANGES below.
Angles are anatomical, in degrees. Inside the normal range nothing is touched. Beyond it a turn is squeezed, so that it nears the full range but never passes it."""
import numpy as np, json, os
from scipy.spatial.transform import Rotation as Ro
H=os.path.dirname(os.path.abspath(__file__)); B=np.array([[1.,0,0],[0,0,1],[0,-1,0]])      # Blender -> the mesh's own axes (Y up, Z to the front)
nrm=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9); mm=lambda a,b:np.einsum('...ab,...bc->...ac',a,b); T_=lambda A:np.swapaxes(A,-1,-2); mv=lambda A,v:np.einsum('...ab,...b->...a',A,v)
CHANGES={      # joint.angle: full low, full high, normal low, normal high
 'foot.dorsiflexion':[-70,40,-50,20],'hand.flexion':[-85,90,-65,75],'hand.deviation':[-25,40,-20,30],'shin.flexion':[-5,155,0,140],'forearm.flexion':[-8,150,0,145]}
SPINE=('spine_01','spine_02','spine_03','spine_04','spine_05'); NECK=('neck_01','neck_02','head')
def rot(ax,deg): return Ro.from_rotvec(np.radians(np.asarray(deg,float))[...,None]*ax).as_matrix()
def squeeze(x,lo,hi,nlo,nhi):
    """unchanged between nlo and nhi; beyond, bent softly towards lo or hi"""
    up=np.maximum(hi-nhi,1e-3); dn=np.maximum(nlo-lo,1e-3); return np.where(x>nhi,nhi+up*np.tanh((x-nhi)/up),np.where(x<nlo,nlo-dn*np.tanh((nlo-x)/dn),x))
class Joints:
    def __init__(s,S,age=35,sex='m'):
        d=json.load(open(H+'/joints_source.json')); s.d=d; s.J={j['name']:j for j in d['joints']}; s.S=S; s.age,s.sex=age,sex; s.lim={}
        for n,j in s.J.items():
            for k,v in (j['limits'] or {}).items(): s.lim[n+'.'+k]=np.array(CHANGES.get(n[:-2]+'.'+k,v) if n[-2:] in('_l','_r') else v,float)
        for j,a in d['rest'].items():      # the mesh's own resting hand counts as normal
            for k,v in a.items(): L=s.lim.get(f'{j}.{k}'); L is None or L.__setitem__(slice(None),[min(L[0],v-4),max(L[1],v+4),min(L[2],v-2),max(L[3],v+2)])
        s.rule={r['name']:r for r in d['rules']}; s.aged()
        # the turn of every joint in the resting body, found from its own bones
        s.R0={}; s.ax={}; Y=lambda b:B@S.at(b)
        for sd,L in(('_l','Left'),('_r','Right')):
            ch=[('upper_arm','ForeArm','Arm',None),('forearm','Hand','ForeArm','upper_arm'),('radius','Hand','ForeArm','forearm'),('hand','HandMiddle1','Hand','radius'),('thigh','Leg','UpLeg',None),('shin','Foot','Leg','thigh'),('foot','ToeBase','Foot','shin')]
            for f,F in dict(index='Index',middle='Middle',ring='Ring',little='Pinky',thumb='Thumb').items(): ch+=[(f'{f}_01',f'Hand{F}2',f'Hand{F}1','hand'),(f'{f}_02',f'Hand{F}3',f'Hand{F}2',f'{f}_01'),(f'{f}_03',None,f'Hand{F}3',f'{f}_02')]
            for j,c,h,pa in ch:
                n=j+sd; J=s.J[n]; W=s.R0[pa+sd] if pa else np.eye(3); rest=d['rest'].get(n,{}); A=[nrm(np.array(a,float)) if a!='bone' else np.array([0,1.,0]) for _,a in J['dof']]
                for _ in range(6):
                    q=np.eye(3)
                    for (k,_),a in zip(J['dof'],A): q=q@rot(a,rest.get(k,0.))
                    if c is None or not any(a=='bone' for _,a in J['dof']): break
                    b=nrm((W@q).T@(Y(L+c)-Y(L+h))); i=[a for _,a in J['dof']].index('bone'); b=rot(A[i],rest.get(J['dof'][i][0],0.))@b; A=[b*(J['flip'] or 1) if a0=='bone' else a for (_,a0),a in zip(J['dof'],A)]
                s.R0[n]=W@q; s.ax[n]=A
                if j=='upper_arm': s.armb=getattr(s,'armb',{}); s.armb[sd]=nrm((W@q).T@(Y(L+c)-Y(L+h)))
    def aged(s):
        """older joints turn less. Up to 69: means of 674 people (Soucie 2011, CDC). Beyond 55, hip flexion and arm lift lose 6 or 7 and 5 or 6 degrees every ten years (Stathokostas 2013)"""
        dec=max(0,(s.age-55)/10); f=s.sex=='f'; mid=np.clip((s.age-32)/25,0,1.6); s.lost=dict(lift=(6 if f else 5)*dec); cut={'thigh.flexion':(1,(7 if f else 6)*dec),'thigh.flexion-':(0,(1.4 if f else 3.9)*mid),'shin.flexion':(1,(4.1 if f else 4.8)*mid),'foot.dorsiflexion':(1,(2.2 if f else .8)*mid),'foot.dorsiflexion-':(0,(5.6 if f else 5.2)*mid),'radius.supination':(1,(3.4 if f else 2.6)*mid),'forearm.flexion':(1,(1.7 if f else 1.1)*mid)}
        for k,(hi,x) in cut.items():
            for sd in('_l','_r'): j,a=k.rstrip('-').split('.'); L=s.lim[f'{j}{sd}.{a}']; i=(1,3) if hi else (0,2); [L.__setitem__(q,L[q]+(-x if hi else x)) for q in i]
        z=max(0,(s.age-45)/40)
        for j in SPINE+NECK:      # neck and back: no measured table at hand, a quarter less at 85 is my own setting
            for a in s.J[j]['limits']: s.lim[f'{j}.{a}']*=1-.25*z
    # ---- turns -> angles -> turns
    def key(s,n): 
        if n[:5]=='wrist': return ['radius'+n[5:]+'.supination','hand'+n[5:]+'.flexion','hand'+n[5:]+'.deviation']
        return [f'{n}.{k}' for k,_ in s.J[n]['dof']] if n in s.J else ['']*len(s.ax[n])
    def dec(s,n,R):
        """the angles whose turns, one after the other, make R; and what is left over that this joint cannot do"""
        A=s.ax[n]; m=len(A); N=len(R); x=np.zeros((N,m)); 
        def f(x): 
            q=np.broadcast_to(np.eye(3),(N,3,3))
            for i,a in enumerate(A): q=mm(q,rot(a,x[:,i]))
            return q
        v=Ro.from_matrix(R).as_rotvec(degrees=True); G=np.stack(A,1); qt=Ro.from_matrix(R).as_quat(); c0=np.array([np.mean(s.lim[k][2:]) if k in s.lim else 0. for k in s.key(n)]); best=None
        starts=[v@np.linalg.pinv(G).T,np.tile(c0,(N,1))]
        for i,a in enumerate(A): z=np.tile(c0,(N,1))*0; z[:,i]=(np.degrees(2*np.arctan2(qt[:,:3]@a,qt[:,3]))+180)%360-180; starts.append(z)
        for x in starts:      # from several beginnings; the smallest honest answer counts
            if best is not None and (m==1 or n not in s.J and n[:5]!='wrist' or good): break
            for _ in range(9):
                q=f(x); e=Ro.from_matrix(mm(T_(q),R)).as_rotvec(degrees=True); Jm=np.zeros((N,3,m)); p=np.broadcast_to(np.eye(3),(N,3,3))
                for i in range(m-1,-1,-1): Jm[:,:,i]=mv(T_(p),np.broadcast_to(A[i],(N,3))); p=mm(rot(A[i],x[:,i]),p)
                H_=np.einsum('nki,nkj->nij',Jm,Jm)+np.eye(m)*1e-3; x=x+np.clip(np.linalg.solve(H_,np.einsum('nki,nk->ni',Jm,e)[...,None])[...,0],-50,50)
            x=(x+180)%360-180; e=np.linalg.norm(Ro.from_matrix(mm(T_(f(x)),R)).as_rotvec(degrees=True),axis=1); co=e*20+np.abs(x-c0).sum(1)
            if best is None: best=[x,e,co]
            else: w=co<best[2]; best=[np.where(w[:,None],x,best[0]),np.where(w,e,best[1]),np.where(w,co,best[2])]
            K=s.key(n); good=best[1].max()<.3 and all((best[0][:,i]>s.lim[k][0]-3).all() and (best[0][:,i]<s.lim[k][1]+3).all() for i,k in enumerate(K) if k in s.lim)
        return best[0],best[1],f
    def W(s,D,L,j): return mm(B@D@B.T,np.broadcast_to(s.R0[j+('_l' if L=='Left' else '_r')],D.shape))
    @staticmethod
    def unw(W): return B.T@W@B
    def arm(s,sd,q):
        """lift from hanging, the plane it is lifted in (0 sideways, 90 to the front), and the arm's turn about itself"""
        b=s.armb[sd]; u=mv(q,np.broadcast_to(b,(len(q),3))); fr=np.array([0,-.17,.985]); f0=nrm(np.cross(np.cross(b,fr),b)); f=mv(q,np.broadcast_to(f0,(len(q),3))); 
        if sd=='_l': u=u*[-1,1,1]; f=f*[-1,1,1]
        l=np.hypot(u[:,0],u[:,2]); lv=np.where((l<1e-6)[:,None],np.array([0,0,1.]),np.stack([u[:,2],0*l,-u[:,0]],1)/np.maximum(l,1e-6)[:,None]); return np.degrees(np.arccos(np.clip(-u[:,1],-1,1))),np.degrees(np.arctan2(u[:,2],-u[:,0])),np.degrees(np.arctan2((f*np.cross(u,lv)).sum(1),(f*lv).sum(1))),f0
    def unarm(s,sd,lift,plane,turn):
        a,p,t=np.radians(lift),np.radians(plane),np.radians(turn); u=np.stack([-np.sin(a)*np.cos(p),-np.cos(a),np.sin(a)*np.sin(p)],1); lv=np.stack([np.sin(p),0*p,np.cos(p)],1); f=lv*np.cos(t)[:,None]+np.cross(u,lv)*np.sin(t)[:,None]
        if sd=='_l': u=u*[-1,1,1]; f=f*[-1,1,1]
        b=s.armb[sd]; fr=np.array([0,-.17,.985]); f0=nrm(np.cross(np.cross(b,fr),b)); fr_=lambda a,b_:np.stack([a,b_,np.cross(a,b_)],-1); return mm(fr_(u,f),np.broadcast_to(fr_(b[None],f0[None])[0].T,(len(u),3,3)))
    def armrange(s,lift,plane):
        r=s.rule['arm_lift']; at=r['at']; ez,li=[np.interp(plane,at,r['max'][k])-s.lost['lift'] for k in('easy','limit')]; t=s.rule['arm_turn']; from scipy.interpolate import RegularGridInterpolator as G; q=np.stack([np.clip(lift,30,165),plane],1); g=lambda e,k:G(t['at'],np.array(t[e][k],float))(q); return ez,li,g('min','limit'),g('max','limit'),g('min','easy'),g('max','easy')
    def table(s,D):
        """every joint's angles, frame by frame, with the ranges that hold at that moment"""
        n=len(D['Hips']); o={}; I=np.eye(3)
        for ch,a,b in(('spine','Hips','Spine2'),('neck','Spine2','Head')):
            R=mm(T_(B@D[a]@B.T),B@D[b]@B.T); A=[np.array([1.,0,0]),np.array([0,0,-1.]),np.array([0,1.,0])]; s.ax[ch]=A; x,e,f=s.dec(ch,R); 
            for i,k in enumerate(('flexion','side_bend','rotation')): o[f'{ch}.{k}']=[x[:,i],*[np.full(n,sum(s.lim[f'{j}.{k}'][q] for j in(SPINE if ch=='spine' else NECK))) for q in range(4)]]
        for L,sd in(('Left','_l'),('Right','_r')):
            tr=B@D['Spine2']@B.T; W=lambda b,j:s.W(D[L+b],L,j); Wa=W('Arm','upper_arm'); q=mm(T_(tr),Wa); li,pl,tu,_=s.arm(sd,q); ez,hd,t0,t1,e0,e1=s.armrange(li,pl); c=(t0+t1)/2; tu=c+(tu-c+180)%360-180; o['arm_lift'+sd]=[li,0*li-1,hd,0*li-1,ez]; o['arm_plane'+sd]=[pl]; w_=np.clip((li-10)/20,0,1); o['arm_turn'+sd]=[tu,t0-60*(1-w_),t1+60*(1-w_),e0-60*(1-w_),e1+60*(1-w_)]
            def put(j,x):
                for i,(k,_) in enumerate(s.J[j+sd]['dof']): L_=s.lim[f'{j}{sd}.{k}']; o[f'{j}{sd}.{k}']=[x[:,i],*[np.full(n,L_[q]) for q in range(4)]]
            Wf=W('ForeArm','forearm'); x,e,_=s.dec('forearm'+sd,mm(T_(Wa),Wf)); put('forearm',x); o['elbow_sideways'+sd]=[e]
            # the hand's turn about the forearm belongs to the forearm; the rest is the wrist
            s.ax['wrist'+sd]=[s.ax['radius'+sd][0],*s.ax['hand'+sd]]; Rh=mm(T_(Wf),W('Hand','hand')); x,e,_=s.dec('wrist'+sd,Rh); x[:,0]=-85+(x[:,0]+85+180)%360-180; put('radius',x[:,:1]); put('hand',x[:,1:])
            p=B@D['Hips']@B.T; Wt=W('UpLeg','thigh'); x,e,_=s.dec('thigh'+sd,mm(T_(p),Wt)); put('thigh',x); Ws=W('Leg','shin'); x,e,_=s.dec('shin'+sd,mm(T_(Wt),Ws)); put('shin',x); Wo=W('Foot','foot'); x,e,_=s.dec('foot'+sd,mm(T_(Ws),Wo)); put('foot',x)
            if L+'HandIndex1' in D:
                for f,F in dict(index='Index',middle='Middle',ring='Ring',little='Pinky',thumb='Thumb').items():
                    pw=W('Hand','hand')
                    for i in(1,2,3): w=W(f'Hand{F}{i}',f'{f}_0{i}'); x,e,_=s.dec(f'{f}_0{i}{sd}',mm(T_(pw),w)); put(f'{f}_0{i}',x); pw=w
            # ---- joints that depend on each other
            g=lambda k:o[k.replace('.',sd+'.',1)] if k.replace('.',sd+'.',1) in o else o[k]; v=lambda k:-g(k[1:])[0] if k[0]=='-' else g(k)[0]
            for nm in('hamstrings','rectus_femoris','hip_extension','hip_abduction','hip_adduction','hip_rotation','calf'):
                r=s.rule[nm]; T=g(r['of'])
                for side in('min','max'):
                    if side not in r: continue
                    for lv,i in(('limit',(1,2)),('easy',(3,4))):
                        e=r[side].get(lv,r[side].get('limit')); e=np.interp(v(r['by']),r['at'],e) if isinstance(e,list) else np.full(n,float(e))
                        for k,c in r[side].get('per',{}).items(): e=e+np.maximum(0,v(k))*(c.get(lv,c.get('limit')) if isinstance(c,dict) else c)
                        if nm=='hamstrings': e=e+(-7*max(0,(s.age-55)/10))
                        q=i[1] if side=='max' else i[0]; T[q]=np.minimum(T[q],e) if side=='max' else np.maximum(T[q],e)
            r=s.rule['triceps']; T=g('forearm.flexion'); T[2]=np.minimum(T[2],np.interp(li,r['at'],r['max']['limit'])); T[4]=np.minimum(T[4],np.interp(li,r['at'],r['max']['easy']))
            if L+'HandIndex1' in D: r=s.rule['fist']; c=sum(v(f'{f}_0{i}.flexion') for f in('index','middle','ring','little') for i in(1,2,3)); T=g('hand.flexion'); T[2]=np.minimum(T[2],np.interp(c,r['at'],r['max']['limit'])); T[4]=np.minimum(T[4],np.interp(c,r['at'],r['max']['easy']))
        return o
    def fit(s,T,mode):
        x,lo,hi,nlo,nhi=T; nlo=np.minimum(np.maximum(nlo,lo),hi); nhi=np.maximum(np.minimum(nhi,hi),nlo); return squeeze(x,lo,hi,nlo,nhi) if mode=='normal' else np.clip(x,lo,hi)
    def apply(s,D,mode='normal',only=None):
        """every bone's turn brought into range. mode: 'normal' (stays near the normal range, never past the full one), 'full' (only the full range counts), 'off'"""
        if mode=='off': return D
        D=dict(D); o=s.table(D); fx=lambda k:s.fit(o[k],mode); chg=lambda k:np.abs(fx(k)-o[k][0]).max()>.05; want=lambda b:only is None or b in only
        if only is None:
            for ch,a,bs in(('spine','Hips',(('Spine',.33),('Spine1',.67),('Spine2',1.))),('neck','Spine2',(('Neck',.45),('Head',1.)))):
                k3=[f'{ch}.{k}' for k in('flexion','side_bend','rotation')]
                y=np.stack([fx(k) for k in k3],1); l=np.hypot(y[:,1]/o[k3[1]][2],y[:,2]/o[k3[2]][2]); y[:,1:]/=np.maximum(l,1)[:,None]; x=np.stack([o[k][0] for k in k3],1); d=y-x
                if np.abs(d).max()<.05: continue
                A=s.ax[ch]; f=lambda x:mm(mm(rot(A[0],x[:,0]),rot(A[1],x[:,1])),rot(A[2],x[:,2])); top=bs[-1][0]; pa=B@D[a]@B.T; new=mm(pa,f(y)); old=B@D[top]@B.T; C=Ro.from_matrix(mm(new,T_(old))).as_rotvec(); down=[b for b in D if ch=='spine' and b in('Neck','Head')]
                for b,w in bs: D[b]=B.T@mm(Ro.from_rotvec(C*w).as_matrix(),B@D[b]@B.T)@B
                for b in down: D[b]=B.T@mm(Ro.from_rotvec(C).as_matrix(),B@D[b]@B.T)@B
            o=s.table(D)
        D0=dict(D)
        for L,sd in(('Left','_l'),('Right','_r')):
            P0={L+b:mm(B@D0[L+b]@B.T,np.broadcast_to(s.R0[j+sd],D0[L+b].shape)) for b,j in(('Arm','upper_arm'),('ForeArm','forearm'),('UpLeg','thigh'),('Leg','shin'))}; P0['Hips']=B@D0['Hips']@B.T
            R=lambda j:s.R0[j+sd].T
            if want(L+'Arm'):
                li,pl,tu=fx('arm_lift'+sd),o['arm_plane'+sd][0],fx('arm_turn'+sd)
                if chg('arm_lift'+sd) or chg('arm_turn'+sd): D[L+'Arm']=B.T@mm(mm(B@D['Spine2']@B.T,s.unarm(sd,li,pl,tu)),np.broadcast_to(R('upper_arm'),(len(li),3,3)))@B
            def limb(b,pb,j,pj,names,ax):
                if not want(L+b): return
                A=s.ax[ax+sd]; x=np.stack([fx(k) for k in names],1); 
                if ax=='wrist': l=np.hypot(x[:,1]/np.where(x[:,1]<0,-o[names[1]][1],o[names[1]][2]),x[:,2]/np.where(x[:,2]<0,-o[names[2]][1],o[names[2]][2])); x[:,1:]/=np.maximum(l,1)[:,None]
                x0=np.stack([o[k][0] for k in names],1)
                if np.abs(x-x0).max()<.05: return
                q=q0=np.broadcast_to(np.eye(3),(len(x),3,3))
                for i,a in enumerate(A): q=mm(q,rot(a,x[:,i])); q0=mm(q0,rot(a,x0[:,i]))
                P_=mm(B@D[pb]@B.T,np.broadcast_to(s.R0[pj+sd],(len(x),3,3))) if pj else B@D[pb]@B.T; was=mm(T_(P0[pb] if pb in P0 else P_),s.W(D0[L+b],L,j)); D[L+b]=B.T@mm(mm(P_,mm(q,mm(T_(q0),was))),np.broadcast_to(R(j),(len(x),3,3)))@B      # only what is out of range changes; what the joint's own axes cannot say is kept
            limb('ForeArm',L+'Arm','forearm','upper_arm',['forearm'+sd+'.flexion'],'forearm'); limb('Hand',L+'ForeArm','hand','forearm',['radius'+sd+'.supination','hand'+sd+'.flexion','hand'+sd+'.deviation'],'wrist')
            t=lambda j:[f'{j}{sd}.{k}' for k,_ in s.J[j+sd]['dof']]; limb('UpLeg','Hips','thigh',None,t('thigh'),'thigh'); limb('Leg',L+'UpLeg','shin','thigh',t('shin'),'shin'); limb('Foot',L+'Leg','foot','shin',t('foot'),'foot')
        return D
    SKIP=('arm_plane','elbow_sideways')
    def outside(s,D,tol=2.):
        """how often a joint is past its normal range, how far past the full one, and which"""
        o=s.table(D); n=len(D['Hips']); any_=np.zeros(n,bool); f=0; w='none'; det={}
        for k,T in o.items():
            if k.startswith(s.SKIP): continue
            x,lo,hi,a,b=T; e=np.maximum(lo-x,x-hi).max(); m=(x>b+tol)|(x<a-tol); 
            if '_0' not in k: any_|=m
            if m.mean()>0: det[k]=(round(100*float(m.mean())),round(float(x.min())),round(float(x.max())))
            if e>f: f=e; w=f'{k} {x[np.maximum(lo-x,x-hi).argmax()]:.0f}'
        s.det=det; return dict(normal=round(100*float(any_.mean()),1),full=round(float(f),1),worst=w)
