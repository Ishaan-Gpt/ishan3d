"""The solved performances (perf/), turned back into act.py's poses, so camera, net and ring work on them unchanged."""
import os,glob,math,numpy as np
from mrig import *
D=os.environ.get('PERF',__import__('os').environ.get('NOSE','.')+'/perf'); NAME=dict(W='maya',A='argyle',B='bald',P='pink',C='ff_cutters',L='ff_ladder',H='chief'); _c={}
def load(beat,who):
    k=(beat,who)
    if k not in _c: f=f'{D}/{beat}_{NAME.get(who,who)}.npz'; _c[k]=dict(np.load(f,allow_pickle=True)) if os.path.exists(f) else None
    return _c[k]
KS=np.arange(-5,6)*.75
def at(z,key,t):
    """value at film second t, softened over about a tenth of a second, so quick turns read as weight and not as jitter; everybody and the chair alike, so contacts hold"""
    sg=.8; K=np.exp(-.5*(KS/sg)**2); K/=K.sum(); V=np.array([at0(z,key,t+k/30) for k in KS])
    if key=='quat': V=np.where((V*V[5:6]).sum(-1,keepdims=True)<0,-V,V); q=np.tensordot(K,V,1); return q/np.linalg.norm(q,axis=-1,keepdims=True)
    return np.tensordot(K,V,1)
def at0(z,key,t):
    f=z['frames']; x=min(max(t*30,f[0]),f[-1]); i=min(int(np.searchsorted(f,x,'right'))-1,len(f)-2); u=(x-f[i])/(f[i+1]-f[i]); a,b=np.asarray(z[key][i],float),np.asarray(z[key][i+1],float)
    if key=='quat': b=np.where((a*b).sum(-1,keepdims=True)<0,-b,b); q=a*(1-u)+b*u; return q/np.linalg.norm(q,axis=-1,keepdims=True)
    return a*(1-u)+b*u
def glance(who,t,q):
    """eyes never turn to their stops: at most a small glance down and a moderate one sideways. The finished six seconds keep theirs."""
    f=t*30; w=min(max((f-431)/10,0),1) if f>343 else min(max((262-f)/6,0),1) if who=='W' else 1.
    th=2*np.arccos(min(abs(q[0]),1)); s_=np.sin(th/2); v=np.degrees(th)*np.sign(q[0] or 1)*q[1:]/s_ if s_>1e-6 else np.zeros(3)
    lx,lz=(14.,20.) if f<84 else (17.,22.)
    if who=='W' and 424<f<444: w=max(w,min(max((f-424.5)/1.5,0),1)); lx-=11.*min(max((f-424.5)/1.5,0),1)*min(max((443-f)/6,0),1)   # after the blink she looks down only a little, so no white shows above the iris
    u=np.array([lx*np.tanh(v[0]/lx),v[1],lz*np.tanh(v[2]/lz)]); u=v*(1-w)+u*w; a=np.radians(np.linalg.norm(u)); k=np.array([np.linalg.norm(u[i])/max(abs(v[i]),1e-3) if abs(v[i])>1 else 1. for i in(0,2)])
    return (np.r_[np.cos(a/2),np.sin(a/2)*u/max(np.linalg.norm(u),1e-9)] if a>1e-6 else np.array([1.,0,0,0])),k
def pose(beat,who,t,sk):
    z=load(beat,who)
    if z is None: return None
    p=MPose(sk); bones=[str(b) for b in z['bones']]; q_=at(z,'quat',t); kk=np.ones(2)
    for i,b in enumerate(bones):
        if b.endswith('Eye'): q_[i],kk=glance(who,t,q_[i])
    Q=q2m(q_)
    for j in J: i=bones.index(MX[j]); R0=sk.R0[I[j]]; p.D[I[j]]=R0@Q[i]@R0.T
    p.root=sk.p0[0]+sk.R0[0]@at(z,'hips',t)*sk.k; p.keys={}; p.raw={k[5:]:float(at(z,k,t)) for k in z if k.startswith('face_')}; p.raw={k:v*(kk[0] if 'LookUp' in k or 'LookDown' in k else kk[1] if 'LookIn' in k or 'LookOut' in k else 1) for k,v in p.raw.items()}; p.raw=face(who,t,p.raw); p.fk(); return p
def chair(beat,t):
    z=load(beat,'chair')
    if z is None: return None
    M=at(z,'root',t); u,_,v=np.linalg.svd(M[:3,:3]); M[:3,:3]=u@v; g=z['grip'][int(np.argmin(np.abs(z['frames']-t*30)))]; return M,at(z,'hook',t),float(g>.5)
def prop(beat,name,t):
    z=load(beat,'chair'); return None if z is None or 'prop_'+name not in z else at(z,'prop_'+name,t)

st=lambda x,a,b:(lambda u:u*u*(3-2*u))(min(max((x-a)/(b-a),0),1))
HARD=lambda t:st(t,13.40,13.50)*(1-st(t,13.72,13.80))      # the one pull where everybody shuts their eyes
def both(d,**k):
    for n,v in k.items():
        for s in(('_L','_R') if n+'_L' in d else ('',)): yield n+s,v
def face(w,t,d):
    """the acted face, with the eyes kept more open while they strain"""
    d=dict(d); g=lambda n:max(d.get(n,0),d.get(n+'_L',0)); s=st(max(g('mouthStretch'),g('mouthLowerDown'),g('cheekPuff'),g('mouthPress')),.25,.5)
    for q in('eyeBlink_L','eyeBlink_R'):
        if q in d: b=d[q]*(1-.6*s); m=st(b,.50,.90); d[q]=m*max(b,1.04); o_=q.replace('Blink','Squint'); d[o_]=d.get(o_,0)+.32*st(b,.25,.5)*(1-m); o_=q.replace('Blink','Wide'); d[o_]=max(d.get(o_,0),.10*(1-m))   # a blink is quick; half shut lids look asleep
        if w=='A' and q in d: d[q]=max(d[q],math.exp(-((t-10.86)/.045)**2),math.exp(-((t-11.62)/.045)**2))
    return d
