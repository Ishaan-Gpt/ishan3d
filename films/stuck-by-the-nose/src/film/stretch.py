"""b06 to b09 (8.5 to 14.4 s), played by the solved bodies in perf/."""
import os,math,numpy as np, perf
import act as X
from mrig import *
BE=[('b01',-8,44),('b02',45,82),('b03',83,142),('b04',143,200),('b05',201,254),('b06',255,313),('b07',314,358),('b08',359,389),('b09',390,431),('b10',432,464),('b11',465,536),('b12',537,560),('b13',561,601),('b14',602,640),('b15',641,698),('b16',699,746),('b17',747,797),('b18',798,823),('b19',824,854),('b20',855,887),('b21',888,990)]
on=lambda t: True
def beat(t):
    f=t*30
    for b,a,z in BE:
        if f<z+.5: return b
    return 'b21'
_m={}
def mem(k,f):
    if k not in _m:
        if len(_m)>6000: _m.clear()
        _m[k]=f()
    return _m[k]
def chair(t):
    def f():
        M,h,on_=perf.chair(beat(t),t); return M,h-X.ap(M,X.HOME),on_
    M,S,o=mem(('c',round(t,5)),f); return M,S,o
HAS6=perf.load('b06','A') is not None
def bw(w,t): b=beat(t); return 'b07' if w in 'AB' and b=='b06' and not HAS6 else b
def body(w,t): return mem((w,round(t,5)),lambda:perf.pose(bw(w,t),w,t,X.SK[w]))
DY=lambda z:(.022*clamp((z-.6)/.475)+.010*clamp((z-.6)/.475)**2)*1.0   # how far the new back sits in front of the one they were played on
import chair2 as _C
_ZT=np.linspace(.60,1.075,400)
def _snap(l,w):
    """nearest place on the new rail for a fist that is at l in the chair's own space"""
    sg=1 if l[0]>0 else -1
    if w=='W': q=_C.outline(720); q=q[(q[:,1]>1.02)&(np.abs(q[:,0]-sg*.166)<.002)]; q=q[[q[:,1].argmax()]]
    else: q=_C.outline(720)
    P=_C.surf(q); d=np.linalg.norm(P-l,axis=1); return P[d.argmin()]
def fist(p,k):
    j=lambda n:p.P[I[n+k]]; return (j('middle1')+j('middle2')+j('ring1')+j('ring2')+2*j('middle0'))/6
OFF=dict(W=.004,A=.004)
def onto(w,t):
    """hands that hold the chair close round its new, thinner rail"""
    p=body(w,t).copy()
    if w=='B' and 540.5<t*30<580: f_=t*30; p.root=p.root+np.array([.22,.13,0])*(perf.st(f_,540.5,549)-perf.st(f_,553,580))   # clear air between her elbow and his nose at the van
    p.fk(); M=chair(t)[0]
    if w=='H' and prop('pliers',t) is not None: return GH.hold(p,prop('pliers',t),prop('pliers_open',t))
    if w not in 'WA' or beat(t) in('b19','b20','b21'): return p
    inv=np.linalg.inv(M); z=perf.load(bw(w,t),w)
    for k in 'LR':
        h=float(np.asarray(perf.at(z,'hold'+k,t)))
        if h<.02: continue
        q=fist(p,k); l=X.ap(inv,q); r=_snap(l,w); f=clamp((.105-np.linalg.norm(r-l))/.03); s=X.ap(M,r); d=(s-q)*min(1,h)*f*f*(3-2*f);
        if f<.01: continue
        Wh=p.W[I['hand'+k]].copy(); wr=p.P[I['hand'+k]]+d; e=p.P[I['farm'+k]]; a=p.P[I['uarm'+k]]; pole=e-(a+wr)/2; p.limb('uarm'+k,'farm'+k,'hand'+k,wr,pole,Wh)
    p.fk(); return p
def look(p):
    """head tipped back: the eyes come down a little toward the lens, and never sit in their far corners"""
    H=p.W[I['head']]; up=(H@np.array([0,-1,0]))[2]; a=0.
    for k in 'LR':
        g=H.T@(p.W[I['eye'+k]]@np.array([0,-1,0])); az=np.degrees(np.arctan2(g[0],-g[1])); b=az-np.sign(az)*(min(abs(az),14)+max(abs(az)-14,0)*.3); D=p.D[I['eye'+k]]; p.D[I['eye'+k]]=rx(a)@rz(-b)@D
    if a>.1:
        p.raw=dict(p.raw)
        for k in('eyeLookDown_L','eyeLookDown_R'): p.raw[k]=p.raw.get(k,0)+a*.022
    p.fk(); return p
CALM=False
W0=lambda t: mem(('w2',round(t,5)),lambda:look(onto('W',t)))
def enter(w,t,f,off,t0,t1):
    """before the take's first frame: the same person still on the way in"""
    if t>=t1: return f(w,t)
    p=f(w,t1).copy(); u=1-(1-ss(t,t0-(t1-t0),t1))*2 if False else ss(t,t0-(t1-t0)*.6,t1+(t1-t0)*.9)/max(ss(t1,t0-(t1-t0)*.6,t1+(t1-t0)*.9),1e-6); p.root=p.root+np.array(off)*(1-u)+[0,0,.012*abs(math.sin(t*9))*(1-u)]; p.fk(); return p
A0=(lambda t: mem(('a2',round(t,5)),lambda:onto('A',t))) if HAS6 else lambda t: mem(('a2',round(t,5)),lambda:enter('A',t,onto,(-1.5,.1,0),9.55,10.24)) if t>9.55 else away(onto('A',10.24),'A')
B0=(lambda t: mem(('b2',round(t,5)),lambda:body('B',t))) if HAS6 else lambda t: mem(('b2',round(t,5)),lambda:enter('B',t,body,(.15,.7,0),9.55,10.24)) if t>9.0 else away(body('B',10.24),'B')
# ---- a damped stand-in for the calm acting: everybody keeps one pose of the take and only breathes, tilts and leans a little
T0_=12.5; SH=np.array([.045,-.02,0])
def keys(t,*k): return float(K(t,*k))
def rise(t): return keys(t,(8.45,-.150),(8.62,-.120),(8.95,.0),(9.05,.012),(9.16,-.012),(9.32,.010),(9.44,-.008),(9.62,.0),(10.0,.062),(10.12,.060),(10.26,.004),(10.5,-.004),(11.3,.0),(12.3,-.004),(12.45,-.012),(12.95,.014),(13.1,.010),(13.7,.030),(13.86,.006),(14.1,-.003),(14.5,0))
def back(t): return keys(t,(8.45,0),(8.95,.0),(9.06,.022),(9.16,.004),(9.34,.026),(9.44,.006),(10.0,.03),(10.26,0),(12.4,0),(12.95,.012),(13.1,.006),(13.7,.045),(13.88,.01),(14.5,0))
def tip(t): return keys(t,(9.60,0),(10.0,7.5),(10.10,7.2),(10.24,0),(10.30,1.0),(10.38,0),(13.1,0),(13.7,1.6),(13.86,0),(20,0))
def mixp(p,q,k):
    if k<=0: return p
    if k>=1: return q
    r=p.copy(); r.D=np.array([mix(p.D[i],q.D[i],k) for i in range(len(p.D))]); r.root=p.root*(1-k)+q.root*k
    if getattr(p,'raw',None) and getattr(q,'raw',None): r.raw={n:p.raw.get(n,0)*(1-k)+q.raw.get(n,0)*k for n in {*p.raw,*q.raw}}
    r.fk(); return r
def Wc(t):
    p=W0(T0_).copy(); p.root=p.root+SH+[0,back(t),rise(t)]; k=1-ss(t,8.5,8.95)
    p.D[I['neck']]=rx(-3*back(t)/.02+k*10+1.5*noise(t,3,.7))@rz(3*noise(t,4,.5))@p.D[I['neck']]
    g=lambda a,b,c,d: ss(t,a,b)*(1-ss(t,c,d)); st_=max(g(8.98,9.05,9.10,9.18),g(9.28,9.34,9.38,9.46),g(12.5,12.7,13.0,13.1),g(13.2,13.45,13.72,13.8)); sh=max(g(8.52,8.58,8.72,8.82),g(13.60,13.64,13.70,13.76)); sc=g(9.75,9.95,10.2,10.35)
    r={k_:0. for k_ in p.raw}; 
    def u(**kw):
        for n,v in kw.items():
            for q in((n+'_L',n+'_R') if n+'_L' in r else (n,)): r[q]=r.get(q,0)+v
    u(browInnerUp=.45+.35*sc,eyeWide=.18+.35*sc-.1*st_,eyeBlink=.92*sh,mouthPress=.15,mouthFrown=.15); u(browDown=.35*st_,noseSneer=.45*st_,mouthStretch=.35*st_,mouthLowerDown=.25*st_,cheekSquint=.3*st_,eyeSquint=.3*st_,jawOpen=.12*sc+.06*st_)
    p.raw=r; lx=keys(t,(8.4,0),(9.5,4),(9.8,-6),(10.2,-16),(11.2,-18),(11.7,-10),(12.0,0),(12.4,8),(13.1,-4),(14.0,3),(14.4,0)); ly=keys(t,(8.4,0),(9.6,0),(9.8,16),(10.1,8),(10.4,0),(14.0,2),(14.3,18),(14.5,18))
    for s_ in 'LR': p.D[I['eye'+s_]]=rx(ly)@rz(lx)
    p.fk(); return p
def chairc(t):
    M=chair(T0_)[0].copy(); M[:3,3]=[0,0,0]; M[:3,:3]=np.eye(3); a=tip(t); piv=np.array([0,-.30,0]); R=np.eye(4); R[:3,:3]=rx(a); R[:3,3]=piv-R[:3,:3]@piv; return R@M
def W1(t):
    p=Wc(t); M=chairc(t)
    for k in 'LR':
        q=fist(p,k); s=X.ap(M,_snap(X.ap(np.linalg.inv(M),q),'W')); Wh=p.W[I['hand'+k]].copy(); wr=p.P[I['hand'+k]]+s-q; e=p.P[I['farm'+k]]; a=p.P[I['uarm'+k]]; p.limb('uarm'+k,'farm'+k,'hand'+k,wr,e-(a+wr)/2,Wh)
    p.fk(); return p
def sway(p,t,i,a=.006): p=p.copy(); p.root=p.root+a*np.array([noise(t,i,.5),noise(t,i+1,.4),.5*noise(t,i+2,.6)]); p.fk(); return p
def A1(t):
    if t<9.9: return A0(t)
    q=A0(T0_).copy(); q.root=q.root+SH+[0,-.03*ss(t,13.1,13.7)*(1-ss(t,13.72,13.95)),0]; q.fk(); p=mixp(A0(min(t+.35,11.35)),q,ss(t,10.70,11.25)); return sway(p,t,31)
def B1(t):
    if t<313.5/30: return B0(t)
    q=B0(T0_).copy(); q.root=q.root+SH+[0,back(t)*.8+.02*ss(t,12.5,13.0),rise(t)*.8]; q.fk(); p=mixp(B0(max(t-.06,10.5)),q,ss(t,12.28,12.46)); return sway(p,t,41,.004)
W=(lambda t: mem(('w3',round(t,5)),lambda:W1(t))) if CALM else W0
A=(lambda t: mem(('a3',round(t,5)),lambda:A1(t))) if CALM else A0
B=(lambda t: mem(('b3',round(t,5)),lambda:B1(t))) if CALM else B0
def wstate(t):
    p=W(t); H=p.W[I['head']]; s=p.point('head',p.sk.sept)
    if CALM: M=chairc(t); h=s+nrm(X.ap(M,X.HOME+[0,0,.03])-s)*.0128; S=h-X.ap(M,X.HOME)
    else: M,S,o=chair(t)
    d=X.ap(M,X.HOME)+S-s; return dict(M=M,S=S,on=1.,H=H,hz=0,yaw0=0,hp=(0,0,0),dir=nrm(d),gap=float(np.linalg.norm(d)),sept=s)
def away(p,w): p=p.copy(); p.root=p.root+[0,30,0]; p.fk(); return p
def chairpub(t):
    if not CALM: return chair(t)
    o=wstate(t); return o['M'],o['S'],1.

def anyone(w,t):
    """a person in the film at t; where they have no part, their nearest beat's pose far off stage"""
    b=beat(t)
    if perf.load(b,w) is not None: return mem((w,'any',round(t,5)),lambda:onto(w,t))
    f=t*30; n=min((x for x in BE if perf.load(x[0],w) is not None),key=lambda x:min(abs(f-x[1]),abs(f-x[2]))); p=perf.pose(n[0],w,min(max(t,n[1]/30),n[2]/30),X.SK[w]); return away(p,w)
A=lambda t:anyone('A',t)
B=lambda t:anyone('B',t)
def grip(t): return chair(t)[2]
def wstate(t):
    M,S,o=chair(t); p=W(t); H=p.W[I['head']]; s=p.point('head',p.sk.sept); d=X.ap(M,X.HOME)+S-s; g=float(o>.5)
    if g<.5: S=np.zeros(3); d=H@np.array([0,-.55,-.83])
    return dict(M=M,S=S,on=g,H=H,hz=0,yaw0=0,hp=(0,0,0),dir=nrm(d),gap=float(np.linalg.norm(d)) if g>.5 else .0128,sept=s)
def chairpub(t): o=wstate(t); return o['M'],o['S'],o['on']
import griphand as GH
# ---- the pliers take the ring: close on it, bend it open, draw it out. From T1 on the ring sits in the jaws and never leaves them.
RR=.0076; T1=27.12; GP=np.array([0,.050,0]); PH=25.; Hf=lambda o: M4_(o['H'],o['sept'])
def M4_(R,p): M=np.eye(4); M[:3,:3]=R; M[:3,3]=p; return M
def ropen(t): return K(t,(27.13,0),(27.20,.18),(27.34,1.35),(40,1.35))
hk5=lambda t: ss(t,25.35,25.65)*(1-ss(t,28.05,28.42))   # 1: the hand goes where the pliers must be; 0: the pliers ride in the hand as it was acted
def plrot(t):
    """how the pliers stand: turned a little in his grip so that his wrist stays easy, then level with the ring, then the twist that opens it"""
    k=hk5(t); near=ss(t,26.45,26.95); return np.array(perf.prop(beat(t),'pliers',t))[:3,:3]@rz(-20*near)@ry(25*k-10*near+10*ss(t,27.14,27.34))
def ring_free(t):
    """the ring in her nose: pulled by the net, then turned flat to the jaws while they come in"""
    o=wstate(t); H,y=o['H'],o['dir']; x=H@np.array([1,0,0]); x=nrm(x-y*(x@y)); z=rot(y,90)@x; R=np.stack([np.cross(y,z),y,z],1); u=ss(t,26.55,26.95)
    if u>0:
        P=plrot(T1); n=P[:,0]; d=-P[:,1]*np.cos(np.radians(PH))+P[:,2]*np.sin(np.radians(PH)); R1=np.stack([n,d,np.cross(n,d)],1); R=mix(R,H@wstate(T1)['H'].T@R1,u)
    return M4_(R,o['sept']+R[:,1]*.0072),u
GAP=M4_(rx(118),[0,0,0])   # its gap slides round to the nose
def ring0(t): M,u=ring_free(t); return M@M4_(rx(118*u),[0,0,0])
def pliers(t):
    def f():
        M=perf.prop(beat(t),'pliers',t)
        if M is None: return None
        M=np.array(M,float).copy(); M[:3,:3]=plrot(t); k=hk5(t)
        if k<1: C=GH.carried(body('H',t),prop('pliers_open',t)); M=M4_(mix(C[:3,:3],M[:3,:3],k),C[:3,3]*(1-k)+M[:3,3]*k)
        w=ss(t,26.62,26.98)*(1-ease(t,27.30,27.98))
        if w>0:
            g=ring_free(min(t,T1))[0]; g=g[:3,:3]@(RR*np.array([0,np.cos(np.radians(PH)),np.sin(np.radians(PH))]))+g[:3,3]
            if t>T1: g=X.ap(Hf(wstate(t))@np.linalg.inv(Hf(wstate(T1))),g)
            M[:3,3]=M[:3,3]*(1-w)+(g-M[:3,:3]@GP)*w
        return M
    return mem(('pl',round(t,5)),f)
def ring5(t):
    if t<=T1: return ring0(t)
    R=pliers(t)@np.linalg.inv(pliers(T1))@ring0(T1); a=np.radians(PH-118); R[:3,3]-=R[:3,:3]@np.array([0,np.cos(a),np.sin(a)])*.04*RR*ropen(t); return R
def hook5(t):
    """where the net's thread lies in the ring: it slides to the low side as the ring turns"""
    M,u=ring_free(t); a=np.radians(-65*u); return M[:3,:3]@(np.array([0,np.cos(a),np.sin(a)])*(RR-.0020))+M[:3,3]
def prop(n,t):
    if n=='pliers': return pliers(t)
    x=perf.prop(beat(t),n,t)
    if n=='pliers_open' and x is not None: return min(float(x)*.42,2.5) if t<26.9 else K(t,(26.9,min(float(perf.prop(beat(26.9),n,26.9))*.42,2.5)),(27.10,.3),(60,.3))
    return x
