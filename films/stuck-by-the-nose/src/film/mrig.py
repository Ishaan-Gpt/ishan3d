"""Maya's skeleton for body.py's number poses, and the player that puts them on any armature with the same bone names."""
import sys,os,json,numpy as np
import body as B
from body import *
MX={'hips':'Hips','spine':'Spine','spine1':'Spine1','spine2':'Spine2','neck':'Neck','head':'Head','eyeL':'LeftEye','eyeR':'RightEye'}
for s,S_ in (('L','Left'),('R','Right')):
    for a,b in (('clav','Shoulder'),('uarm','Arm'),('farm','ForeArm'),('hand','Hand'),('thigh','UpLeg'),('calf','Leg'),('foot','Foot'),('toe','ToeBase')): MX[a+s]=S_+b
    for f in ('thumb','index','middle','ring','pinky'):
        for k in (0,1,2): MX[f'{f}{k}{s}']=f'{S_}Hand{f.capitalize()}{k+1}'
MX={k:'mixamorig:'+v for k,v in MX.items()}
LR=lambda n:[n+'_L',n+'_R']
FACE=dict(blinkL=['eyeBlink_L'],blinkR=['eyeBlink_R'],wide=LR('eyeWide'),smile=LR('mouthSmile'),frown=LR('mouthFrown'),browup=LR('browInnerUp')+LR('browOuterUp'),browin=LR('browInnerUp'),browdown=LR('browDown'),squint=LR('eyeSquint'),jaw=['jawOpen'],sneer=LR('noseSneer'),pucker=['mouthPucker'],press=LR('mouthPress'),stretch=LR('mouthStretch'),upper=LR('mouthUpperUp'),lower=LR('mouthLowerDown'),puff=LR('cheekPuff'),cheek=LR('cheekSquint'),funnel=['mouthFunnel'],roll=['mouthRollLower','mouthRollUpper'],mouthL=['mouthLeft'],mouthR=['mouthRight'],dimple=LR('mouthDimple'),shrug=['mouthShrugUpper','mouthShrugLower'],jawL=['jawLeft'],jawR=['jawRight'])
REST=dict(eyeBlink_L=.17,eyeBlink_R=.17,eyeSquint_L=.08,eyeSquint_R=.08,mouthSmile_L=.07,mouthSmile_R=.07,mouthPucker=.06)
_sk={}
def skel(npz=__import__('os').environ.get('NOSE','.')+'/data/maya_skel.npz',k=1.0):
    """k scales the person (men are about 1.08)"""
    if (npz,k) in _sk: return _sk[npz,k]
    z=np.load(npz); s=Skel(z['R0'],z['p0']*k,nose=z['nose']*k,sole=0.); s.sept=z['sept']*k; s.k=k; _sk[npz,k]=s; return s
class MPose(Pose):
    def relax(s):
        for k,g in (('L',1),('R',-1)): s.D[I['uarm'+k]]=ry(g*24)@s.D[I['uarm'+k]]
        for k in S: s.fingers(k,14)
        return s
    def copy(s):
        p=MPose.__new__(MPose); p.sk=s.sk; p.D=s.D.copy(); p.root=s.root.copy(); p.keys=dict(s.keys)
        if hasattr(s,'raw'): p.raw=s.raw
        return p
def pch(ts,vs):
    """monotone cubic through keys: never overshoots by itself, speed goes to zero only at turning points"""
    ts=np.asarray(ts,float); vs=np.asarray(vs,float); vs=vs[:,None] if vs.ndim==1 else vs; h=np.diff(ts)[:,None]; d=np.diff(vs,axis=0)/h; m=np.zeros_like(vs); n=len(ts)
    if n>2:
        w1=2*h[1:]+h[:-1]; w2=h[1:]+2*h[:-1]; ok=d[:-1]*d[1:]>0; dd0=np.where(ok,d[:-1],1); dd1=np.where(ok,d[1:],1); m[1:-1]=np.where(ok,(w1+w2)/(w1/dd0+w2/dd1),0)
    m[0]=d[0]*.0; m[-1]=d[-1]*.0
    def f(t):
        t=min(max(t,ts[0]),ts[-1]); i=min(max(int(np.searchsorted(ts,t,'right'))-1,0),n-2); H=h[i,0]; u=(t-ts[i])/H; a=(1+2*u)*(1-u)**2; b=u*(1-u)**2; c=u*u*(3-2*u); e=u*u*(u-1)
        return a*vs[i]+b*H*m[i]+c*vs[i+1]+e*H*m[i+1]
    return f
_K={}
def K(t,*keys):
    """value at t of a track given as (time,value) pairs"""
    k=id(keys[0][1]) if 0 else tuple((a,tuple(np.ravel(b))) for a,b in keys)
    if k not in _K: _K[k]=pch([a for a,_ in keys],[np.ravel(b) for _,b in keys])
    v=_K[k](t); return float(v[0]) if len(v)==1 else v
def spring(t,t0,amp,freq=6,decay=7):
    """settling shake after a hit at t0"""
    return 0. if t<t0 else amp*np.exp(-(t-t0)*decay)*np.sin(2*np.pi*freq*(t-t0))
def steps(t,path,yaw,rate,phase=0,width=.09,lift=.07,duty=.6,t0=0,t1=99):
    """planted feet along a moving path. path(t)->xy of the hips on the floor; returns {k:(pos,yaw,pitch)}; rate = steps a second of one foot"""
    out={}
    for k,ph in (('L',phase),('R',phase+.5)):
        c=(t*rate+ph); n=np.floor(c); u=c-n; T=lambda q:(q-ph)/rate
        def plant(m): tm=min(max(T(m+duty/2),t0),t1); p=np.asarray(path(tm),float); y=yaw(tm) if callable(yaw) else yaw; return p[:2]+(rz(y)@[width if k=='L' else -width,0,0])[:2],y
        a,ya=plant(n); b,yb=plant(n+1)
        if u<duty: out[k]=(np.r_[a,0],ya,0)
        else: w=(u-duty)/(1-duty); e=w*w*(3-2*w); still=np.linalg.norm(b-a)<.004; out[k]=(np.r_[a+(b-a)*e,0 if still else lift*np.sin(np.pi*w)],ya+(yb-ya)*e,0 if still else 22*np.sin(np.pi*w)*(1-w))
    return out
