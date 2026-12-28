"""Everybody's settings, and the face and body made from them.
Three kinds of people: maya (here), the films' cast (crew.py), and your own: HM_WORK/people/NAME.json, made with  python make.py new NAME --from SOMEBODY.
A face is 100 numbers in a space of human heads (data/space.npz). 'like' starts it near a kind of person, 'seed' and 'vary' make it somebody of its own, 'want' asks for measures in plain words."""
from where import WORK,SRC
import numpy as np, json
class _Space(dict):          # the shape file, each part read once; two small helper shapes bow the lids round the eyeball half way through a blink
    z=np.load(WORK+'/mh/space.npz',allow_pickle=True); extra=('lidcurve_L','lidcurve_R')
    def __missing__(s,k): x=s.z[k]; x=np.array([str(q) for q in x]+list(s.extra)) if k=='names' else np.concatenate([x,np.zeros((2,)+x.shape[1:],x.dtype)]) if k in('E','EA') else x; s[k]=x; return x
S=_Space(); C={k:np.array(v) for k,v in json.loads(str(S['coefs'])).items()}; mid=C['mid']; FEM=(C['female']-C['male'])*.36; FACES=dict(np.load(WORK+'/mh/faces.npz'))   # FEM: from MakeHuman's own woman and man. FACES: the finished faces of the films' people
PEOPLE={
 'maya':dict(want=dict(eye_width=1.45,eye_open=.40,eye_tilt=1.3,eye_spacing=-.3,eye_depth=.3,head_width=-1.4,head_height=.1,face_width=-1.5,jaw_width=-2.0,jaw_low=-2.2,chin_width=-1.3,chin_out=.9,lips_out=-.9,lip_gap=-.2,lower_face=-.3,face_length=.0,nose_width=-.1,nose_length=.5,nose_up=-.3,nose_out=.5,nose_bridge=-.3,lips=1.0,mouth_width=-1.4,smile=.4,cheekbones=1.4,brow_ridge=-.6),
  fill=[(28,-14,11,14,4.8),(39,-18,10,13,2.4),(55,-10,11,30,-5.0),(58,50,9,14,-2.5),(45,9,9,8,1.0)],wing=1.8,fold=1.,slim=.10,outline={42:128,50:124.5,58:120.5,66:114.5,72:109,78:102.5,84:95,90:87,95:79.5,100:70,105:58},even=.7,
  like=[('maya',.8)],fem=.8,seed=103,vary=.6,skin=dict(melanin=.030,blood=.0110,yellow=.055,freckles=.12,freckle_dark=1.3,mottle=.7,red=.9,blush=.62,socket=.20,under=.15,moles=0,pores=1.5,oil=1.22,life=1.12,uneven=1.0,lip_melanin=.34,lip_blood=.046,lip_lines=.6,lip_shine=1.2,brow=dict(thick=1.22,tint=.30),browtint=[.055,.034,.022],hair=[.010,.007,.0055]),
  iris=[.026,.012,.006],iris2=[.085,.040,.016],iris_r=6.45,white=.92,hair=[.0185,.0110,.0074],browcol=[.058,.035,.023],style='long',brow=dict(thick=1.22,count=950,len=1.0),lash=1.25,rest=dict(eyeBlink=.14,eyeSquint=-.22,mouthSmile=.24,browDown=.22,browOuterUp=.12),hairset=dict(length=.54,side=.072,spread=.052,volume=.46,wave=.007,front=.6,crown=.003,face=.90),hoops=.017,body_scale=1.02,body_at=[0,0.024316,-0.668671]),
}
from crew import CREW; PEOPLE.update(CREW)
# Maya as she is in the nose ring film: same face and body, hair to the collarbone and looser, ring in her left nostril, a clear red knit
PEOPLE['mayaf']=dict(PEOPLE['maya'],hairset=dict(PEOPLE['maya']['hairset'],length=.345,wave=.0165,volume=.95,crown=.0105,side=.079,spread=.066,loose=110,wander=.0030,lockpull=.70),gloss=(.36,.46),ior=1.38,flatlens=.50,ring=True,flush=.5,crease=.55,wear=dict(sweater=(.44,.024,.013),collar=(.44,.024,.013),seam=(.41,.022,.012)),skin=dict(PEOPLE['maya']['skin'],lidshade=.07,lashline=.72))
for _n in list(PEOPLE): PEOPLE[_n].setdefault('outfit',_n); PEOPLE[_n]['face_of']='maya' if _n=='mayaf' else _n
def own(j,n):
    """one person of your own: the file gives everything, or 'from' and what is different"""
    base=dict(PEOPLE[j['from']]) if j.get('from') else {}
    for k,x in j.items():
        if k in('from','note'): continue
        if k=='body': x=n                                       # sliders: made into a shape by make.py
        if k=='outline' and x: x={float(a):b for a,b in x.items()}
        if x is None: base.pop(k,None); continue
        base[k]=dict(base[k],**x) if isinstance(x,dict) and isinstance(base.get(k),dict) and k!='outline' else x
    return base
import glob as _g,os as _o
for _f in sorted(_g.glob(WORK+'/people/*.json')):
    _n=_o.path.basename(_f)[:-5]
    try: _j=json.load(open(_f,encoding='utf8'))
    except ValueError as _e: raise SystemExit(f'{_f}: {_e}\n(numbers need a digit before the point: 0.04, not .04; no comma after the last line)')
    PEOPLE[_n]=own(_j,_n)
def coefs(p):
    c=sum(w*(C[k]-mid) for k,w in p['like']); r=np.random.default_rng(p['seed']).normal(size=100); r[30:]*=.7; return c+p['vary']*r+p.get('fem',0)*FEM
def shape(p):
    c=coefs(p); v=S['mean']+np.tensordot(c,S['M'],1);
    for x_,z_,rx,rz,mm_ in p.get('fill',[]):   # a little volume where the face sinks in: at x,z (mm, both sides), over rx,rz mm, so many mm forward
        w_=np.exp(-((np.abs(v[:,0])*1e3-x_)/rx)**2-((v[:,2]*1e3-z_)/rz)**2)*(v[:,1]<-.03)*(S['vis']>.05); v=v+np.stack([np.sign(v[:,0])*.15*w_,-w_,0*w_],1)*mm_*1e-3
    if p.get('wing'):   # the wing of the nose stands out from the cheek, with a real groove behind it
        M_=S['mean']; W_=M_[S['li'][16]]; mm=1e-3; X_=np.c_[np.abs(M_[:,0]),M_[:,1:]]; ok_=(S['vis']>.05)&(M_[:,1]<-.06); pa=np.array([W_+np.array(q_)*mm for q_ in ([.5,.5,8.5],[3.2,2.6,5.],[4.2,3.8,0.],[3.0,3.2,-4.5])]); pa=np.concatenate([np.linspace(i_,j_,12) for i_,j_ in zip(pa[:-1],pa[1:])]); d_=np.linalg.norm(X_[:,None]-pa[None],axis=2).min(1)
        g_=np.exp(-(d_/.0019)**2)*ok_*1.1*mm; b_=np.exp(-(np.linalg.norm((X_-(W_+np.array([-1.,-.5,1.])*mm))/np.array([.0042,.006,.0052]),axis=1))**2)*ok_*.9*mm; v=v+np.stack([np.sign(v[:,0])*(b_-.35*g_),g_-.2*b_,0*g_],1)*p['wing']
    if p.get('fold'):   # the soft fold from the wing of the nose toward the mouth corner
        M_=S['mean']; W_,C_=M_[S['li'][16]],M_[S['li'][9]]; mm=1e-3; X_=np.c_[np.abs(M_[:,0]),M_[:,1:]]; ok_=(S['vis']>.05)&(M_[:,1]<-.05); pa=np.array([W_+np.array([4.,4.,3.])*mm,W_+np.array([7.5,7.,-4.])*mm,(W_+C_)/2+np.array([10.,7.,-2.])*mm,C_+np.array([9.,7.,2.])*mm]); pa=np.concatenate([np.linspace(i_,j_,14) for i_,j_ in zip(pa[:-1],pa[1:])]); dd_=np.linalg.norm(X_[:,None]-pa[None],axis=2); d_=dd_.min(1); u_=dd_.argmin(1)/(len(pa)-1); en=np.clip(u_/.12,0,1)*np.clip((1-u_)/.45,0,1); out_=(X_[:,0]>pa[dd_.argmin(1),0])
        g_=(np.exp(-(d_/.0022)**2)*-.75+np.exp(-((d_-.0050)/.0036)**2)*out_*.75)*en*ok_*mm*p['fold']; v=v+np.stack([0*g_,-g_,0*g_],1)
    v0_=v; a=S['accmean']+np.tensordot(c,S['accM'],1)
    e=np.clip(S['ear']*1.25-.1,0,1)**.8; sg=np.sign(v[:,0]); y0=v[S['ear']>.6,1].min()+.004; dx,dy=np.abs(v[:,0])-.0690,v[:,1]-y0; th=np.radians(p.get('ear_pin',13)); v=v.copy(); k=.93   # ears turn toward the head round their front edge
    nx=.0690+k*(dx*np.cos(th)-dy*np.sin(th)); ny=y0+k*(dx*np.sin(th)+dy*np.cos(th)); m=dx>0; v[m,0]=(sg*(np.abs(v[:,0])*(1-e)+nx*e))[m]; v[m,1]=(v[:,1]*(1-e)+ny*e)[m]
    return v,a,c
# ---- plain-word measures. 1.0 = one step of real human spread; everything you don't mention takes its most likely human value
_v=S['mean']; _M=S['M'].astype(float); _li=S['li']; _k=["eoR","eiR","eiL","eoL","euR","elR","euL","elL","mcR","mcL","ulTop","llBot","ulEdge","llEdge","tip","wingR","wingL","subn","chin","nas"]; _I=dict(zip(_k,_li)); _vis=S['vis']>.35
def _near(p): d=np.linalg.norm(_v-np.array(p),axis=1)+(~_vis)*9; return int(d.argmin())
_I.update(ckL=_near([.068,-.03,-.012]),ckR=_near([-.068,-.03,-.012]),jwL=_near([.052,-.045,-.055]),jwR=_near([-.052,-.045,-.055]),top=int(_v[:,2].argmax()),hwL=_near([.078,0,.05]),hwR=_near([-.078,0,.05]))
_d=lambda a,b,ax:(lambda V:V[...,_I[a],ax]-V[...,_I[b],ax])
MEAS=dict(eye_width=lambda V:_d('eoL','eiL',0)(V)-_d('eoR','eiR',0)(V),eye_open=lambda V:_d('euL','elL',2)(V)+_d('euR','elR',2)(V),eye_spacing=_d('eiL','eiR',0),eye_tilt=lambda V:_d('eoL','eiL',2)(V)+_d('eoR','eiR',2)(V),face_width=_d('ckL','ckR',0),jaw_width=_d('jwL','jwR',0),head_width=_d('hwL','hwR',0),head_height=_d('top','nas',2),chin_length=_d('llBot','chin',2),lower_face=_d('subn','chin',2),nose_length=_d('nas','subn',2),nose_width=_d('wingL','wingR',0),nose_out=_d('subn','tip',1),mouth_width=_d('mcL','mcR',0),lips=_d('ulTop','llBot',2),smile=lambda V:_d('mcL','ulEdge',2)(V)+_d('mcR','ulEdge',2)(V),chin_out=_d('subn','chin',1))
_I.update(jlL=_near([.043,-.062,-.070]),jlR=_near([-.043,-.062,-.070]),chL=_near([.017,-.095,-.074]),chR=_near([-.017,-.095,-.074]),cfL=_near([.042,-.080,-.002]),cfR=_near([-.042,-.080,-.002]),hoL=_near([.047,-.066,-.034]),hoR=_near([-.047,-.066,-.034]),brL=_near([.030,-.097,.052]),brR=_near([-.030,-.097,.052]),foreh=_near([0,-.10,.085]))
_b=lambda a,b,ax:(lambda V:V[...,_I[a+'L'],ax]+V[...,_I[a+'R'],ax]-V[...,_I[b+'L'],ax]-V[...,_I[b+'R'],ax])
MEAS.update(lip_gap=_d('ulEdge','llEdge',2),lips_out=lambda V:V[...,_I['subn'],1]+V[...,_I['chin'],1]-V[...,_I['ulTop'],1]-V[...,_I['llBot'],1],jaw_low=_d('jlL','jlR',0),chin_width=_d('chL','chR',0),cheekbones=_b('ho','cf',1),brow_ridge=lambda V:2*V[...,_I['nas'],1]-V[...,_I['brL'],1]-V[...,_I['brR'],1],eye_depth=lambda V:V[...,_I['euL'],1]+V[...,_I['euR'],1]-V[...,_I['brL'],1]-V[...,_I['brR'],1],nose_bridge=lambda V:V[...,_I['eiL'],1]+V[...,_I['eiR'],1]-2*V[...,_I['nas'],1],nose_up=_d('tip','subn',2),brow_height=lambda V:V[...,_I['brL'],2]+V[...,_I['brR'],2]-V[...,_I['euL'],2]-V[...,_I['euR'],2],face_length=_d('nas','chin',2))
_G={k:f(_M) for k,f in MEAS.items()}
def settle(c,want):
    """smallest change that gives the asked measures (each in spreads from the human average)"""
    if not want: return c
    G=np.stack([_G[k]/np.linalg.norm(_G[k]) for k in want]); t=np.array([want[k] for k in want],float)-G@c; return c+G.T@np.linalg.solve(G@G.T+.02*np.eye(len(want)),t)
def measures(c): return {k:round(float(g@c/np.linalg.norm(g)),1) for k,g in _G.items()}
_coefs0=coefs
_FO=np.where((S['ear']<.05)&(S['vis']>.25)&(_v[:,1]<-.02))[0]
def outline(c,want,mm,rounds=4):
    """draw the face's outline seen from the front: face width in mm at so many mm below the eyes, everything asked before stays asked"""
    skip=('jaw_low','chin_width'); W=[k for k in want if k not in skip]; G=np.stack([_G[k]/np.linalg.norm(_G[k]) for k in W]); t0=np.array([want[k] for k in W],float)
    for _ in range(rounds):
        V=_v+np.tensordot(c,_M,1); ez=V[_li[[0,1,2,3]]][:,2].mean(); R=[];T=[]
        for d,w in mm.items():
            k=_FO[np.abs(V[_FO,2]-(ez-d*1e-3))<.0035]
            if not len(k): continue
            i,j=k[V[k,0].argmax()],k[V[k,0].argmin()]; g=_M[:,i,0]-_M[:,j,0]; s=np.linalg.norm(g); R.append(g/s); T.append(((w*1e-3-(V[i,0]-V[j,0]))/s)+g@c/s)
        A=np.r_[G,np.array(R)]; t=np.r_[t0,T]-A@c; lam=np.r_[np.full(len(G),.05),np.full(len(R),.03)]; c=c+A.T@np.linalg.solve(A@A.T+np.diag(lam),t)
    return c
def coefs(p):
    k=p.get('face_of')
    if k:      # starts from a finished face: nothing asked differently = exactly that face, otherwise the smallest change that gives what is asked
        q=PEOPLE[k]; c=FACES[k].copy(); same=all(p.get(x)==q.get(x) for x in('want','outline')); n_=lambda s:(lambda r:np.r_[r[:30],r[30:]*.7])(np.random.default_rng(s).normal(size=100))
        if p['seed']!=q['seed']: c=c+p['vary']*.7*(n_(p['seed'])-n_(q['seed'])); same=False
        if same: return c
        return outline(settle(c,p['want']),p['want'],p['outline']) if p.get('outline') else settle(c,p['want'])
    c=_coefs0(p); y=p.get('even',0.); c=c if not y else c-y*.5*(c-np.load(WORK+'/mh/mirror_coef.npy')@c); c=settle(c,p.get('want',{})); return outline(c,p['want'],p['outline']) if p.get('outline') else c
# ---- the whole body: the body's sliders below the neck, the new head on top, one skin
def body(n,p,face):
    """returns all 13380 body vertices with the finished head blended in at the neck, and the rest-place of every joint of the skeleton"""
    f=WORK+'/mh/'; raw=np.fromfile(f+'sh_'+p.get('body','maya')+'.f32',np.float32).reshape(-1,3).astype(float); B=np.stack([raw[:,0],-raw[:,2],raw[:,1]],1); k=S['keep']; z=S['mean'][:,2]; u=np.where((S['vis']>.3)&(S['ear']<.05)&(z<-.02))[0]
    sc=p['height']/np.ptp(B[:13380,2]) if p.get('height') else p.get('body_scale',1.02); u=np.where((S['vis']>.3)&(S['ear']<.05)&(z<-.088)&(z>-.128))[0]; t=face[u].mean(0)-sc*B[k[u]].mean(0); t[0]=0; t=np.array(p.get('body_at',t)); B=sc*B+t   # body at real size (about 1.63 m), its neck centred under the head's
    q=np.clip((z+.175)/(.175-.085),0,1); q=q*q*(3-2*q); out=B[:13380].copy(); out[k]=out[k]*(1-q[:,None])+face*q[:,None]
    jo=np.fromfile(f+'arr_jOff.Uint32Array',np.uint32); ji=np.fromfile(f+'arr_jIdx.Uint16Array',np.uint16); jw=np.fromfile(f+'arr_jW.Float32Array',np.float32); J=np.array([(B[ji[jo[i]:jo[i+1]]]*jw[jo[i]:jo[i+1],None]).sum(0) for i in range(len(jo)-1)])
    JN=[j_['name'] for j_ in json.load(open(f+'meta.json'))['rig']['joints']]
    if p.get('slim'):   # finer upper arms and shoulder caps: skin drawn toward the arm's own axis, strongest over the deltoid
        for s_ in 'lr':
            a_,e_=J[JN.index('upper_arm_'+s_)],J[JN.index('forearm_'+s_)]; d_=e_-a_; L_=np.linalg.norm(d_); d_/=L_; r_=out-a_; t_=r_@d_/L_; ax_=a_+np.outer(np.clip(t_,-.2,1.2)*L_,d_); w_=np.interp(t_,[-.22,-.02,.25,.7,1.15],[0,1,1,.8,0])*(np.linalg.norm(out-ax_,axis=1)<.085)*(np.sign(out[:,0])==np.sign(a_[0])); out=out+(ax_-out)*(p['slim']*w_)[:,None]
    if p.get('slope'):   # a real shoulder line: it falls from the neck to a clear bony corner, and the arm hangs from there
        for s_ in 'lr':
            a_=J[JN.index('upper_arm_'+s_)]; hw=abs(a_[0]); xx=np.abs(out[:,0])/hw; sd_=np.sign(out[:,0])==np.sign(a_[0]); up_=np.clip((out[:,2]-a_[2]+.055)/.075,0,1); up_=up_*up_*(3-2*up_); w_=np.interp(xx,[.30,.62,.95,1.20,1.45],[0,.75,1.,.9,0.])*up_*sd_*(out[:,2]<a_[2]+.16); out[:,2]-=p['slope']*w_
            cap=np.clip((xx-.92)/.25,0,1)*np.clip((out[:,2]-a_[2]+.09)/.08,0,1)*np.clip(1.75-xx,0,.25)*4*sd_; out[:,0]-=np.sign(a_[0])*p['slope']*.9*cap
    if p.get('fat'):   # a real belly: soft and round, furthest out in front, some at the sides, little behind
        f_=p['fat']; hp=J[JN.index('thigh_l')][2]; y0=J[JN.index('pelvis')][1]-.01; zc=hp+f_.get('at',.115); dz=out[:,2]-zc; zf=np.where(dz>0,np.exp(-(dz/f_.get('up',.150))**2),np.exp(-(dz/f_.get('low',.095))**2)); sx=abs(J[JN.index('upper_arm_l')][0]); r_=out[:,:2]-[0,y0]; rr=np.linalg.norm(r_,axis=1); d_=r_/np.maximum(rr,1e-6)[:,None]; fr=np.clip(-d_[:,1],0,1)**1.3; sd=np.abs(d_[:,0])**2; bk=np.clip(d_[:,1],0,1)**2; amt=zf*(f_.get('front',.07)*fr+f_.get('side',.03)*sd+f_.get('back',.01)*bk)*np.clip(rr/.08,0,1)*np.clip((sx*1.25-np.abs(out[:,0]))/.03,0,1); out[:,:2]+=d_*amt[:,None]
    return out,J,sc

def eyeballs(a):
    out=[]
    for lo,hi in ((21451,22221),(23021,23791)): e=a[lo-11248:hi-11248]; A=np.c_[2*e,np.ones(len(e))]; x=np.linalg.lstsq(A,(e**2).sum(1),rcond=None)[0]; out.append((x[:3],float(np.sqrt(x[3]+x[:3]@x[:3]))))
    return out
def shutlid(v,d,sq,c,R):
    """the closing move of one upper lid: its edge lands exactly on the lower lid, and the lid above is drawn down evenly instead of being torn long just over the lashes"""
    import scipy.sparse as sp; from scipy.sparse.linalg import spsolve
    vis=S['vis']; q=S['q']; d=d.copy(); near=(np.abs(v[:,0]-c[0])<.0175)&(np.abs(v[:,2]-c[2])<.016)&(v[:,1]<c[1]-R*.35); X=np.linspace(-.0150,.0150,31); b=v+d+sq
    up=np.where(near&(d[:,2]<-.0015)&(vis>.30)&(v[:,2]>c[2]-.002))[0]; lo=np.where(near&(np.abs(d[:,2])<.0012)&(vis>.30)&(v[:,2]<c[2]+.003))[0]
    def line(k,val,pick):          # one smooth value for every place along the eye
        o=np.full(len(X),np.nan)
        for j,x_ in enumerate(X):
            m=k[np.abs(b[k,0]-c[0]-x_)<.0013]
            if len(m): o[j]=val[m[pick(m)]]
        g=~np.isnan(o); o=np.interp(X,X[g],o[g]); w=np.exp(-((X[:,None]-X[None])/.0013)**2/2); return (w@o)/w.sum(1)
    top=lambda m:np.argmax(b[m,2]); zl=line(lo,b[:,2],top); yl=line(lo,b[:,1],top); far=line(up,-d[:,2],lambda m:np.argmax(-d[m,2]))
    x=np.clip(b[:,0]-c[0],X[0],X[-1]); fx=np.interp(np.clip(v[:,0]-c[0],X[0],X[-1]),X,far)
    edge=np.where(near&(v[:,2]>c[2]-.002)&(-d[:,2]>.0012)&(-d[:,2]>.86*fx))[0]; vm=line(np.intersect1d(edge,up),v[:,2],lambda m:np.argmin(v[m,2]))
    tz=np.interp(x,X,zl)-.0009+.30*np.clip(v[:,2]-np.interp(np.clip(v[:,0]-c[0],X[0],X[-1]),X,vm),-.0015,.0015); ty=np.interp(x,X,yl)-.00045; D=d.copy()
    fin=vis[edge]>.30; D[edge,2]=(tz-v[:,2]-sq[:,2])[edge]; D[edge,1]=np.where(fin,(ty-v[:,1]-sq[:,1])[edge],D[edge,1]+.0006)
    reg=np.where((np.linalg.norm(d,axis=1)>2.5e-4)&(np.linalg.norm(v-c,axis=1)<.034)&(v[:,2]>c[2]-.006))[0]; fr=np.setdiff1d(reg,edge); fr=fr[d[fr,2]<-1e-4]; ix=-np.ones(len(v),int); ix[fr]=np.arange(len(fr))
    e=np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]); e=np.concatenate([e,e[:,::-1]]); e=np.unique(e[ix[e[:,0]]>=0],axis=0); w=1/(np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1)+2e-4); r_,c_=ix[e[:,0]],ix[e[:,1]]; k_=c_>=0; N=len(fr)
    A=sp.coo_matrix((-w[k_],(r_[k_],c_[k_])),(N,N)).tocsr()+sp.diags(np.bincount(r_,w,N)); rhs=np.stack([np.bincount(r_[~k_],(w*D[e[:,1],j])[~k_],N) for j in range(3)],1); D[fr]=spsolve(A.tocsc(),rhs)
    return D
def expr(v,a):
    """expression moves for this very face: closing lids slide over her own eyeballs instead of through them"""
    E=S['E'].astype(float).copy(); lp=np.load(WORK+'/mh/lip_pairs.npy'); E[:,lp[:,0]]=E[:,lp[:,1]]; n=[str(x) for x in S['names']]; mr=np.load(WORK+'/mh/mirror.npy'); E0=E.copy(); fl=np.array([-1,1,1])
    for i,k in enumerate(n): j=n.index(k[:-1]+'R') if k.endswith('_L') else n.index(k[:-1]+'L') if k.endswith('_R') else i if k not in('jawLeft','jawRight','mouthLeft','mouthRight') else None; E[i]=E0[i] if j is None else (E0[i]+E0[j][mr]*fl)/2   # both sides of the face move alike
    # a blink that really shuts: the upper lid is carried on until its edge meets the lower one, at every place along the eye
    vis=S['vis']
    for sd,(c,R) in zip('LR',eyeballs(a)):
        i=n.index('eyeBlink_'+sd); sq=E[n.index('eyeSquint_'+sd)]*-.22; E[i]=shutlid(v,E[i],sq,c,R)
    for k in ('eyeBlink_L','eyeBlink_R','eyeSquint_L','eyeSquint_R','eyeLookDown_L','eyeLookDown_R'):
        i=n.index(k); q=v+E[i]
        for c,R in eyeballs(a):
            d=q-c; r=np.linalg.norm(d,axis=1); ax=np.linalg.norm(d[:,[0,2]],axis=1); need=R+.0005+.0010*np.clip(1-(ax/.0085)**2,0,1); m=(np.linalg.norm(E[i],axis=1)>2e-4)&(r<need)&(r>R*.6)&(d[:,1]<0); q[m]=c+d[m]/r[m][:,None]*need[m][:,None]
        E[i]=q-v
    for sd,(c,R) in zip('LR',eyeballs(a)):
        push=np.zeros(len(v)); ds=np.zeros_like(v)
        for sq in (-.22,0,.35,.7):
            q=v+.5*E[n.index('eyeBlink_'+sd)]+sq*E[n.index('eyeSquint_'+sd)]; d=q-c; r=np.linalg.norm(d,axis=1); ax=np.linalg.norm(d[:,[0,2]],axis=1); need=R+.0006+.0010*np.clip(1-(ax/.0085)**2,0,1); m=(np.linalg.norm(E[n.index('eyeBlink_'+sd)],axis=1)>3e-4)&(r>R*.6)&(d[:,1]<0)&(r<need); g=np.where(m,np.minimum(need-r,.0022),0); k=g>push; ds[k]=(d/r[:,None]*g[:,None])[k]; push=np.maximum(push,g)
        db=E[n.index('eyeBlink_'+sd)]; ds*=(np.clip((-db[:,2]-.0010)/.0015,0,1)*(v[:,2]>c[2]-.0025))[:,None]; e=np.concatenate([S['q'][:,[0,1]],S['q'][:,[1,2]],S['q'][:,[2,3]],S['q'][:,[3,0]]]); e=np.concatenate([e,e[:,::-1]]); dg_=np.maximum(np.bincount(e[:,0],minlength=len(v)),1)[:,None]; ds*=(S['vis']>.25)[:,None]; d0=ds.copy()
        for _ in range(5): ds=np.stack([np.bincount(e[:,0],ds[e[:,1],j],len(v)) for j in range(3)],1)/dg_*.6+ds*.4; ds=np.where(np.linalg.norm(d0,axis=1)[:,None]>np.linalg.norm(ds,axis=1)[:,None]*1.25,(ds+d0)/2,ds)
        E[n.index('lidcurve_'+sd)]=ds*(np.linalg.norm(db,axis=1)>2.5e-4)[:,None]*np.clip((S['vis']-.20)/.12,0,1)[:,None]
    return E
_bad=np.load(WORK+'/mh/mouth_hide.npy') if __import__('os').path.exists(WORK+'/mh/mouth_hide.npy') else np.zeros(len(S['mean']),bool)
