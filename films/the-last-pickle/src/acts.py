"""Everybody's acting and every prop's path for "The last pickle", second by second. python acts.py [S1 S2 ..] -> play/<seg>.npz
Calm people: weight, breath, eyes first, then head, then hands. Metres, Z up, people face -Y; the man's right hand is picture left."""
import sys,os,json,numpy as np; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
import act; from act import *; from stagehand_face import shapes
FPS=30; NF=1008; W0=json.load(open(H+'/audio/words.json')) if os.path.exists(H+'/audio/words.json') else []
SEG=dict(S1=(0,128),S2=(129,242),S3=(243,323),S4=(324,444),S5=(445,553),S6=(554,620),S7=(621,773),S8=(774,912),S9=(913,1007)); PAD=3
TZ=.90; JH=.205; JB=.069
POSE['cap']=((22,38,24),(24,40,26),(26,42,26),(28,42,26),(2,30,24),11.); POSE['clipL']=((13,4,2),(13,4,2),(13,4,2),(13,4,2),(34,40,30),6.); POSE['slip']=((5,8,5),(3,7,5),(3,7,5),(5,9,6),(26,34,24),-2.5); POSE['slipC']=((5,9,6),(4,9,6),(6,12,8),(12,16,10),(26,34,24),8.0); POSE['slipB']=((5,9,6),(4,9,6),(6,12,8),(30,28,18),(26,34,24),8.0); POSE['hold']=((62,74,40),(64,78,42),(64,80,42),(62,78,40),(20,34,44),0.); POSE['wrap2']=((18,30,18),(20,32,18),(22,34,18),(24,34,20),(2,16,12),4.); POSE['stick']=((52,66,40),(60,74,42),(62,76,42),(64,74,40),(24,30,40),0.); POSE['pen']=((40,46,20),(46,56,30),(56,64,36),(60,66,36),(26,20,22),0.); POSE['cuph']=((40,52,30),(50,60,34),(58,66,36),(60,66,36),(22,20,18),0.)
def Mz(z,x): 
    z=nrm(np.asarray(z,float)); x=np.asarray(x,float); x=nrm(x-z*(x*z).sum(-1,keepdims=True)); return np.stack([x,np.cross(z,x),z],-1)
def ev(t,K,k=1.6): return gs(np.array(keysat(t,K)),k)
def keysat(t,K):
    K=sorted(K,key=lambda q:q[0]); v=np.atleast_1d(np.asarray(K[0][1],float)); out=np.tile(v,(len(t),1)); pv=v
    for a,b in zip(K,K[1:]): q=np.atleast_1d(np.asarray(b[1],float)); d=b[2] if len(b)>2 else b[0]-a[0]; out=out+mj((t-(b[0]-d))/max(d,1e-3))[:,None]*(q-pv); pv=q
    return out
class Seg:
    def __init__(s,n): s.name=n; a,b=SEG[n]; s.f=np.arange(a-PAD,b+PAD+1); s.t=s.f/FPS; s.n=len(s.f); s.P={}; s.M={}; s.X={}
    def who(s,w,x,y,yaw,**k): 
        a=Act(SK(w),s.n/FPS,who=w,at=(x,y,yaw),t0=s.t[0]); a.n==s.n or sys.exit('n'); a.alive=.55; a.give=(.05,.10,.30); s.P[w]=a; return a
    def ev(s,K,k=1.6): return ev(s.t,K,k)
    def jar(s,mouth,d,n):
        """mouth place, direction from mouth to base, where the palm looks"""
        z=-nrm(np.broadcast_to(np.asarray(d,float),(s.n,3))); y=-np.broadcast_to(np.asarray(n,float),(s.n,3)); x=np.cross(y,z); R=Mz(z,x); M=mats(R,np.broadcast_to(np.asarray(mouth,float),(s.n,3))-z*JH); s.M['jar']=M; return M
_S={}
def SK(w):
    if w not in _S: _S[w]=Skel(f'{H}/people/{w}_skel.json')
    return _S[w]
LR=lambda k:(k+'_L',k+'_R')
def stuck(s,D,Mj,h=.085,a=-99,b=99,pose='hold',pole=(-.7,.15,-.7),off=-.010): D.hold('R',a,b,Mj,np.stack([0*s.t,0*s.t+off,h+0*s.t],1),(0,-1,0),(0,0,-1),pose,pole=pole)
def inhand(s,Mj,h=.085,off=-.010): 
    M=Mj.copy(); M[:,:3,3]=pt(Mj,np.stack([0*s.t,0*s.t+off,h+0*s.t-.020],1)); return M
def rest(a,k,M,p=(0,0,0),pose='flat',a0=-99,b0=99,f=None,pole=None,blend=.4): g=1 if k=='L' else -1; a.hold(k,a0,b0,np.tile(np.eye(4),(a.n,1,1)) if M is None else M,p,(0,0,-1),(-g*.25,-1,-.03) if f is None else f,pose,pole=pole or (g*.75,.25,-.6),blend=blend)
def dead(a,k=1.): a.face(LR('browDown'),[(0,.10*k)]); a.face(LR('mouthPress'),[(0,.22*k)]); a.face(LR('mouthFrown'),[(0,.12*k)])
LENS={}      # filled from the camera: where the lens is, so that eyes can meet it
def lens(s): 
    import cam; return cam.path(s.f)['eye']
DEV=(0,.44,0); ONT=np.array([-.13,-.02,TZ])
def S1():
    """he looks at it, then at us; tries once more with the other hand"""
    s=Seg('S1'); D=s.who('dev',*DEV); t=s.t; wob=noise(s.n,[1,1,1],1.1,5)*.0025; tw=s.ev([(1.35,0),(1.55,1),(1.75,-.8),(1.95,0)],1.); pull=s.ev([(2.95,0),(3.20,1),(3.42,.2),(3.62,1.1),(3.85,0)],1.2)
    m=s.ev([(0,(-.265,.150,1.330)),(1.1,(-.262,.145,1.338)),(2.3,(-.250,.140,1.340)),(2.9,(-.215,.130,1.350)),(4.2,(-.220,.130,1.340))])+wob+pull*np.array([0,0,.012]); d=s.ev([(0,(-.16,-.10,1)),(2.3,(-.12,-.10,1)),(2.9,(-.02,-.12,1)),(4.3,(-.05,-.12,1))])+tw*np.array([.10,0,0]); n=s.ev([(0,(.28,-1,0)),(4.3,(.22,-1,0))])+tw*np.array([.35,0,0]); J=s.jar(m,d,n); stuck(s,D,J); s.M['pickle']=inhand(s,J)
    rest(D,'L',None,(.20,.04,TZ+.024),b0=2.35); D.hold('L',2.88,3.92,J,(-.012,-.004,.016),(0,0,1),(.92,-.38,0),'cap',pole=(.85,.0,-.35),blend=.50); rest(D,'L',None,(.20,.04,TZ+.024),a0=4.45,blend=.4)
    D.key('che',[(0,(2,5,0)),(1.1,(0,4,0)),(2.4,(2,5,0)),(3.2,(3,7,1)),(4.3,(1,5,0))],0); D.key('hed',[(0,(-20,8,-5)),(.62,(-18,7,-5)),(1.15,(-2,5,-3)),(2.3,(-4,6,-3)),(2.75,(-16,6,-4)),(3.8,(-14,6,-4)),(4.3,(-5,5,-3))],0); L=lens(s)
    D.gaze([(-1,s.M['pickle'][:,:3,3]),(.78,L),(2.42,s.M['pickle'][:,:3,3]),(3.86,L)]); D.blink(.74,2.38,3.84); D.face('brow_in',[(0,.25),(1.1,.55),(2.4,.3),(3.9,.6)]); dead(D,.8); D.face('squint',[(2.9,0),(3.2,.5),(3.7,.55),(3.95,0)]); D.face(LR('mouthStretch'),[(2.95,0),(3.2,.25),(3.65,.3),(3.95,0)]); return s
def S2():
    """three hours ago: the hand goes in open, closes round the pickle, and is a fist too wide for the neck"""
    s=Seg('S2'); D=s.who('dev',*DEV); t=s.t; h=s.ev([(4.2,.400),(4.75,.385),(5.72,.150),(5.94,.146),(6.28,.106),(6.55,.104),(6.86,.121),(8.2,.121)],1.2)[:,0]; up=s.ev([(6.80,0),(7.12,.070),(7.32,.058),(7.50,.078),(7.66,.060),(7.95,.085),(8.2,.085)],1.2)[:,0]; sh=s.ev([(6.95,0),(7.15,5),(7.35,-5),(7.55,5),(7.75,-3),(8.0,0)],1.)[:,0]
    J=s.jar(ONT+[0,0,JH]+np.stack([.0012*sh,0*t,up],1),np.stack([np.sin(np.radians(sh)),0*t,-np.cos(np.radians(sh))],1),(.80,-.60,0)); s.X['h']=h
    a,b=5.92,6.26; D.hold('R',-99,5.90,J,np.stack([0*t,0*t+.012,h],1),(0,-1,0),(0,0,-1),'slipB',pole=(-.8,.25,.1),blend=.2); D.hold('R',a+.34,99,J,np.stack([0*t,-.010+.020*(1-mj((t-6.10)/.25)),h],1),(0,-1,0),(0,0,-1),'hold',pole=(-.8,.25,.1),blend=.34)
    P=inhand(s,J,h); lie=J.copy(); ta=np.radians(33); lie[:,:3,3]=pt(J,np.array([.004,-.014,.050])); Rl=np.array([[np.cos(ta),0,-np.sin(ta)],[0,1,0],[np.sin(ta),0,np.cos(ta)]]); lie[:,:3,:3]=J[:,:3,:3]@Rl; k=mj((t-6.02)/.30); P[:,:3,3]=lie[:,:3,3]*(1-k)[:,None]+P[:,:3,3]*k[:,None]; P[:,:3,:3]=slerp(lie[:,:3,:3],P[:,:3,:3],k); s.M['pickle']=P
    rest(D,'L',None,(.20,.02,TZ+.024)); D.key('che',[(4.2,(-3,9,-1)),(5.8,(-4,15,-2)),(6.6,(-4,15,-2)),(7.2,(-2,11,0)),(8.2,(-2,10,0))],0); D.key('hed',[(4.2,(-8,22,-3)),(6.3,(-8,26,-4)),(7.1,(-8,22,-2)),(8.2,(-6,20,-1))],0); D.gaze([(-1,J[:,:3,3]+[0,0,.10])]); D.blink(4.9,6.75); D.face('smile',[(4.2,.35),(5.8,.45),(6.8,.35),(7.1,0)]); D.face('brow_in',[(6.8,0),(7.2,.5)]); D.face('brow_up',[(4.2,.2),(7.0,.1),(7.4,.35)]); return s
def S3():
    """the shop owner pulls; nothing"""
    s=Seg('S3'); D=s.who('dev',*DEV); R=s.who('rosa',-.93,.18,74); t=s.t; p=s.ev([(8.62,0),(9.02,.75),(9.25,.62),(9.62,1.),(9.86,1.),(10.02,-.06),(10.2,0)],1.2); sk=np.interp(t,[8.8,9.1,9.8,9.95],[0,1,1,0])[:,None]*noise(s.n,[1,1,1],6.,11)*.0022
    J=s.jar(np.array([-.335,.12,1.255])+p*np.array([-.060,.0,.012])+sk,s.ev([(8,(-1,-.16,.04)),(10.8,(-1,-.16,.0))]),(-.14,-1,.18)); stuck(s,D,J,h=.092+.022*p[:,0],pole=(-.45,.25,-.85)); s.M['pickle']=inhand(s,J,.092+.022*p[:,0])
    rest(D,'L',None,(.27,.10,TZ+.024)); 
    R.hold('L',-99,99,J,(0,JB-.018,.040),(0,-1,.0),(.35,0,.93),'wrap2',pole=(.8,.1,-.6)); R.hold('R',-99,99,J,(0,-JB+.018,.036),(0,1,0),(.35,.0,.93),'wrap2',pole=(-.8,.1,-.6))
    R.key('pel',[(8,(0,0,0)),(8.6,(0,-.01,-.01)),(9.05,(0,.050,-.025)),(9.65,(0,.070,-.035)),(9.88,(0,.070,-.035)),(10.06,(0,.012,-.006)),(10.8,(0,0,0))],0); R.key('che',[(8,(0,9,0)),(8.6,(0,12,0)),(9.05,(0,-3,1)),(9.7,(0,-7,2)),(9.9,(0,-7,2)),(10.08,(0,6,0)),(10.8,(0,4,0))],0); R.key('hed',[(8,(0,14,0)),(9.05,(0,2,3)),(9.75,(3,-2,5)),(10.1,(0,10,0)),(10.36,(3,3,0)),(10.8,(4,2,-1))],0); R.face('squint',[(8.6,0),(9.05,.7),(9.85,.9),(10.05,0)]); R.face(LR('browDown'),[(8.6,.1),(9.05,.45),(9.85,.55),(10.1,.1)]); R.face(LR('mouthPress'),[(8.6,.2),(9.05,.6),(9.85,.7),(10.1,.25)]); R.face('cheekPuff',[(8.9,0),(9.3,.30),(9.85,.35),(10.0,0)]); R.face('brow_up',[(10.1,0),(10.45,.35)])
    D.key('pel',[(8,(0,0,0)),(9.05,(-.030,0,0)),(9.7,(-.042,0,0)),(9.9,(-.042,0,0)),(10.08,(.012,0,0)),(10.8,(0,0,0))],0); D.key('che',[(8,(-10,4,0)),(8.6,(-10,4,0)),(9.05,(-12,3,-3)),(9.7,(-13,2,-5)),(9.9,(-13,2,-5)),(10.1,(-9,4,1)),(10.8,(-9,4,0))],0); D.key('hed',[(8,(-24,8,0)),(9.05,(-16,3,5)),(9.7,(-12,1,7)),(10.05,(-20,6,0)),(10.4,(-30,4,-1)),(10.8,(-30,4,-1))],0); D.face('squint',[(8.7,0),(9.05,.6),(9.85,.9),(10.04,0)]); D.face('brow_in',[(8.6,.3),(9.2,.6),(10.3,.6)]); D.face(LR('mouthStretch'),[(8.7,0),(9.1,.35),(9.85,.45),(10.05,0)]); D.face(LR('mouthLowerDown'),[(8.7,0),(9.1,.25),(9.85,.35),(10.05,0)])
    e=lambda a:pt(a.Gb(),[0,-.02,a.S.at('LeftEye')[2]]); j=J[:,:3,3]; D.gaze([(-1,j),(10.22,e(R))]); R.gaze([(-1,j),(10.30,e(D))]); D.blink(8.45,10.18); R.blink(8.3,10.25); return s
def S4():
    """olive oil; a salad"""
    s=Seg('S4'); D=s.who('dev',*DEV); R=s.who('rosa',-.70,.16,48); t=s.t; J=s.jar(ONT+[0,0,JH],(0,0,-1),(.80,-.60,0)); stuck(s,D,J,h=.112,pole=(-.8,.25,.1)); s.M['pickle']=inhand(s,J,.112)
    k=s.ev([(10.7,0),(11.22,1),(12.52,1),(12.95,0)]); tip=ONT+np.array([-.026,-.016,JH+.030]); tilt=np.radians(s.ev([(10.7,35),(11.22,112),(11.6,118),(12.40,122),(12.62,70),(12.95,25)])[:,0]); ax=nrm(np.array([.86,-.50,0])); z=np.stack([ax[0]*np.sin(tilt),ax[1]*np.sin(tilt),np.cos(tilt)],1); Rb=Mz(z,np.cross([0,0,1.],ax)); spout=tip+np.stack([0*t,0*t,.050*(1-k[:,0])],1)+(1-k)*np.array([-.10,.02,.05]); down=s.ev([(12.9,0),(13.5,1)])*np.array([-.10,.10,-.33]); B=mats(Rb,spout-Rb@np.array([0,0,.186])+down); s.M['bottle']=B
    s.X['stream']=np.clip(np.minimum((t-11.34)/.06,(12.50-t)/.10),0,1); s.X['stream_top']=pt(B,[0,0,.186]); s.X['stream_bot']=np.tile(tip+[.004,0,-.012],(s.n,1)); s.X['oil']=s.ev([(11.42,0),(12.62,.128)],1.)[:,0]
    R.hold('R',-99,99,B,np.stack([0*t,0*t,-.035+0*t],1),nrm(np.cross(z,np.array([.5,.86,0]))) if 0 else (0,0,0),(0,0,0),'grip') if 0 else None
    RB=B[:,:3,:3]; nn=nrm(mv(RB,np.array([1.,0,0]))); nn=nn*np.sign((nn@np.array([.30,.95,0]))[:,None]); ff=nrm(np.cross(z,nn)); ff=ff*np.sign((ff@np.array([.6,-.6,.2]))[:,None]); I=np.tile(np.eye(4),(s.n,1,1)); R.hold('R',-99,99,I,pt(B,[0,0,-.030]),nn,ff,'grip',pole=(-.75,.3,-.5)); R.hold('L',11.10,12.95,I,ONT+np.array([-.8*(JB-.018),.6*(JB-.018),.105]),(.8,-.6,0),(-.3,-.4,-.86),'wrap2',pole=(.8,.1,-.6),blend=.4); rest(R,'L',None,(-.40,.02,TZ+.024),a0=-99,b0=10.75); rest(R,'L',None,(-.42,.0,TZ+.024),a0=13.45)
    rest(D,'L',None,(.22,.04,TZ+.024)); D.key('che',[(10.7,(-4,9,-1)),(12.6,(-4,8,-1)),(13.6,(-1,5,0)),(14.9,(-1,5,0))],0); D.key('hed',[(10.7,(-14,20,-3)),(12.55,(-12,18,-4)),(13.35,(-10,12,-3)),(13.95,(0,5,-2)),(14.9,(0,5,-2))],0); L=lens(s); D.gaze([(-1,J[:,:3,3]+[0,0,.14]),(12.95,pt(R.Gb(),[0,-.02,1.5])),(13.62,L)]); D.blink(11.2,12.9,13.58,14.6); D.face('brow_in',[(10.7,.35),(13.6,.35),(14.2,.15)]); D.face('brow_up',[(11.3,0),(11.6,.35),(12.6,.2),(13.6,0)]); dead(D,1.)
    R.key('che',[(10.7,(4,8,0)),(11.3,(4,14,0)),(12.5,(4,14,0)),(13.4,(6,6,0)),(14.9,(6,6,0))],0); R.key('hed',[(10.7,(4,16,0)),(12.5,(4,20,2)),(13.2,(2,16,2)),(13.75,(8,5,2)),(14.1,(8,9,2)),(14.35,(8,5,2)),(14.9,(8,5,2))],0); R.gaze([(-1,J[:,:3,3]+[0,0,.18]),(13.55,pt(D.Gb(),[0,-.02,1.62]))]); R.blink(11.1,12.7,13.5); R.face('smile',[(11.3,.1),(13.2,.1),(13.9,.55)]); R.face('brow_up',[(13.2,0),(13.8,.45)]); return s
def S5():
    """the paramedic writes one word and shows it to us"""
    s=Seg('S5'); D=s.who('dev',*DEV); Z=s.who('zuri',.70,.20,-46); t=s.t; J=s.jar(ONT+[0,0,JH],(0,0,-1),(.80,-.60,0)); stuck(s,D,J,h=.112,pole=(-.8,.25,.1)); s.M['pickle']=inhand(s,J,.112); s.X['oil']=.128+0*t; rest(D,'L',None,(.20,.04,TZ+.024))
    G=Z.Gb(); k=s.ev([(17.10,0),(17.62,1),(18.7,1)]); k=k[:,0]; A=mm(G[:,:3,:3],np.broadcast_to(Mz(np.array([.05,-.62,.78]),np.array([-1.,-.10,0])),(s.n,3,3))); C0=pt(G,[.03,-.325,1.205]); L=lens(s); fl=np.array([.47,-.10,1.300])+0*C0; look_=nrm(L-fl); look_[:,2]*=.5; up=np.tile([-.03,0,1.],(s.n,1)); B=np.stack([np.cross(-look_,up),-look_,up],-1); B[:,:,0]=nrm(B[:,:,0]); B[:,:,1]=nrm(B[:,:,1]); B[:,:,2]=np.cross(B[:,:,0],B[:,:,1])
    Mc=mats(slerp(A,B,k),C0*(1-k[:,None])+fl*k[:,None]+np.stack([0*t,0*t,.03*np.sin(np.pi*k)],1)); s.M['clipboard']=Mc
    Z.hold('L',-99,99,Mc,(.0,.0235,-.146),(0,-1,0),(0,0,1),'clipL',pole=(.8,.1,-.6))
    wr=np.clip(np.minimum((t-15.95)/.15,(17.05-t)/.1),0,1); u=np.clip((t-15.95)/1.08,0,1); nib=np.stack([-.070+.140*u+.005*np.sin(2*np.pi*5.2*t)*wr,-.0045+0*t,-.010+.017*np.sin(2*np.pi*4.1*t+.6)*wr],1); lift=1-mj((t-15.45)/.45)+mj((t-17.02)/.35); nw=pt(mats(A,C0),nib)+mv(G[:,:3,:3],np.array([-.13,.02,-.02]))*lift[:,None]+mv(G[:,:3,:3],np.array([-.10,.02,-.20]))*mj((t-17.05)/.40)[:,None]; pd=nrm(mv(G[:,:3,:3],np.array([-.42,-.05,.62]))+mv(A,np.array([0,-.9,.1]))*.35); Rp=Mz(pd,mv(G[:,:3,:3],np.array([1.,0,0]))); s.M['pen']=mats(Rp,nw+pd*.019); s.X['word']=u*(t>15.9)
    I=np.tile(np.eye(4),(s.n,1,1)); Z.hold('R',-99,99,I,s.M['pen'][:,:3,3]+pd*.030,nrm(mv(G[:,:3,:3],np.array([.25,-.45,-.85]))),nrm(mv(G[:,:3,:3],np.array([.45,-.85,.15]))),'pen',pole=(-.75,.2,-.6))
    Z.key('che',[(14.8,(0,6,0)),(17.1,(0,7,0)),(17.7,(10,2,0))],0); Z.key('hed',[(14.8,(-6,8,0)),(15.3,(-6,8,0)),(15.75,(0,24,0)),(17.05,(0,24,0)),(17.55,(14,4,-2)),(18.7,(14,4,-2))],0); Z.gaze([(-1,pt(D.Gb(),[-.1,-.3,1.2])),(15.55,Mc[:,:3,3]),(17.32,L)]); Z.blink(15.5,16.6,17.28); dead(Z,.8); Z.face('brow_up',[(17.4,0),(17.9,.20)])
    D.key('che',[(14.8,(0,5,0)),(18.7,(3,5,0))],0); D.key('hed',[(14.8,(16,6,-2)),(16.9,(18,8,-2)),(17.45,(20,10,-2)),(18.05,(20,10,-2)),(18.45,(3,6,-2)),(18.8,(3,6,-2))],0); D.gaze([(-1,pt(G,[0,-.02,1.62])),(15.9,Mc[:,:3,3]),(17.95,L) if 0 else (18.12,L)]); D.blink(15.2,16.4,18.08); D.face('brow_in',[(14.8,.45),(17.6,.3),(18.2,.6)]); dead(D,.7); return s
def S6():
    """the hammer goes up"""
    s=Seg('S6'); D=s.who('dev',*DEV); R=s.who('rosa',-.66,.20,50); Z=s.who('zuri',.76,.34,-46); t=s.t; J=s.jar(ONT+[0,0,JH],(0,0,-1),(.80,-.60,0)); stuck(s,D,J,h=.112,pole=(-.8,.25,.1)); s.M['pickle']=inhand(s,J,.112); s.X['oil']=.128+0*t; rest(D,'L',None,(.24,.08,TZ+.024))
    g=s.ev([(18.3,(-.50,-.12,1.22)),(18.75,(-.49,-.13,1.24)),(19.55,(-.56,.0,1.66)),(20.0,(-.57,.01,1.68)),(20.35,(-.57,.015,1.69)),(20.8,(-.57,.015,1.69))]); z=s.ev([(18.3,(.30,-.22,.95)),(18.75,(.30,-.22,.95)),(19.55,(-.42,.40,.90)),(20.8,(-.45,.42,.86))]); f=nrm(np.array([.80,-.60,0])); y=-np.tile(f,(s.n,1)); y=y-nrm(z)*(y*nrm(z)).sum(1,keepdims=True); Rh=np.stack([np.cross(nrm(y),nrm(z)),nrm(y),nrm(z)],-1); Mh=mats(Rh,g); s.M['hammer']=Mh
    R.hold('R',-99,99,Mh,(0,0,-.035),(.92,-.38,0) if 0 else (1,0,0),(0,-1,.12),'stick',pole=(-.9,.0,-.35)); rest(R,'L',None,(-.38,-.04,TZ+.024)); R.key('che',[(18.3,(4,8,0)),(19.6,(-8,2,4)),(20.8,(-8,2,4))],0); R.key('hed',[(18.3,(2,10,0)),(19.6,(6,16,2)),(20.3,(6,17,2)),(20.8,(4,14,2))],0); R.gaze([(-1,J[:,:3,3]+[0,0,.1])]); R.blink(18.7); R.face(LR('browDown'),[(18.5,.2),(19.5,.5)]); R.face('squint',[(18.5,.1),(19.6,.45)]); R.face(LR('mouthPress'),[(18.5,.3),(19.6,.55)])
    D.key('pel',[(18.3,(0,0,0)),(19.3,(0,0,0)),(19.75,(.03,.035,-.01)),(20.8,(.035,.04,-.012))],0); D.key('che',[(18.3,(-2,5,0)),(19.2,(-2,5,0)),(19.8,(2,-1,3)),(20.8,(2,-1,3))],0); D.key('hed',[(18.3,(-18,6,0)),(18.9,(-24,4,0)),(19.6,(-26,-2,4)),(20.8,(-24,-1,5))],0); D.gaze([(-1,pt(Mh,[0,0,.23]))]); D.blink(18.6,19.35); D.face('brow_in',[(18.4,.4),(19.5,.75)]); D.face('brow_up',[(18.9,.1),(19.5,.55)]); D.face(LR('eyeWide'),[(19.0,0),(19.5,.55)]); D.face('jawOpen',[(19.1,.02),(19.6,.14)]); D.face(LR('mouthStretch'),[(19.1,0),(19.6,.30)])
    Z.hold('L',-99,99,'chest',(.12,-.20,-.22),(-.4,.6,-.3),(-.9,-.3,.2),'rest'); Z.hold('R',-99,99,'chest',(-.12,-.20,-.24),(.4,.6,-.3),(.9,-.3,.2),'rest'); Z.key('hed',[(18.3,(-8,4,0)),(19.6,(-10,-3,0)),(20.8,(-10,-3,0))],0); Z.gaze([(-1,pt(Mh,[0,0,.23]))]); Z.blink(19.0,20.2); dead(Z,.8); Z.face('brow_up',[(19.2,0),(19.7,.35)]); return s
def mouth(w,x,y,yaw,s,keys_,low=0.):
    """where the lips are, once the head has moved: the same acting solved without the hands"""
    a=Act(SK(w),s.n/FPS,who=w,at=(x,y,yaw),t0=s.t[0]); a.alive=.55; a.give=(.05,.10,.30)
    if low: a.key('pel',[(0,(0,0,low))]); a.st=dict(L=[(-99,(.10,-.36),6,0,0)],R=[(-99,(-.10,-.36),-6,0,0)])
    for c,K in keys_.items(): a.key(c,K,0)
    a.solve(verbose=False); H_=a.fr['head']; return pt(H_,a.S.m['nose_tip']+np.array([0,.010,-.040])-a.S.at('Head')),H_[:,:3,:3]
def words(i): return next(w for w in W0 if w['id']==i)
VIS=dict(p=('mouthClose',),)
def speak(a,line,g=1.):
    """lips from the sounds of the line"""
    n=a.n; t=a.t; J=np.zeros(n); P=np.zeros(n); C=np.zeros(n); S_=np.zeros(n); F_=np.zeros(n)
    for c,x,y in line['phones']:
        if c in ' .,?!ˈˌː': continue
        m=(x+y)/2-.03; w=max((y-x)/2,.035); e=np.exp(-((t-m)/w)**2)
        o,p,cl,st,fn=dict({k:(.30,0,0,.10,0) for k in 'aæɑɐʌ'},**{k:(.24,.35,0,0,.12) for k in 'ɔɒoɹʊuQ'},**{k:(.17,0,0,.25,0) for k in 'eɛəɜɚɪI'},**{k:(.10,0,0,.38,0) for k in 'iᵻ'},**{k:(0,.05,1,0,0) for k in 'pbm'},**{k:(.06,0,.15,.06,.1) for k in 'fv'}).get(c,(.10,.04,0,.08,0)); J=np.maximum(J,o*e); P=np.maximum(P,p*e); C=np.maximum(C,cl*e); S_=np.maximum(S_,st*e); F_=np.maximum(F_,fn*e)
    J=gs(J,.7)*(1-.95*gs(C,.5)); add=lambda k,v:a.F.__setitem__(k,a.F.get(k,np.zeros(n))+v*g); add('jawOpen',J); add('mouthPucker',gs(P,.8)); add('mouthFunnel',gs(F_,.8)); [add('mouthPress_'+q,.5*gs(C,.5)) for q in 'LR']; [add('mouthStretch_'+q,.55*gs(S_,.8)) for q in 'LR']; [add('mouthLowerDown_'+q,.55*J) for q in 'LR']; [add('mouthUpperUp_'+q,.30*J) for q in 'LR']; return a
BELL=(1.44,2.32,0)
def S7():
    """the old lady in the corner puts her cup down and asks"""
    s=Seg('S7'); t=s.t; B=s.who('bell',1.44,2.20,-10); D=s.who('dev',*DEV); R=s.who('rosa',-.66,.20,50)
    B.key('pel',[(0,(0,.0,-.335))]); B.st=dict(L=[(-99,(.10,-.36),6,0,0)],R=[(-99,(-.10,-.36),-6,0,0)]); G=B.Gb(); BK=dict(che=[(20.6,(0,6,0)),(22.8,(0,9,0)),(24,(-2,7,0))],hed=[(20.6,(-6,2,0)),(21.7,(-6,4,0)),(22.6,(-5,12,0)),(23.3,(-14,3,-4)),(24.4,(-14,2,-5)),(25.4,(-15,5,-6)),(26,(-15,5,-6))]); mo,_=mouth('bell',1.44,2.20,-10,s,BK,-.335); I=np.tile(np.eye(4),(s.n,1,1))
    dn=np.array([1.30,1.56,.784+.012]); k=s.ev([(20.6,0),(21.75,0),(22.75,1),(26,1)])[:,0]; sip=s.ev([(20.6,1),(21.35,1),(21.75,.55),(26,0)])[:,0]; c=(mo+np.array([-.008,-.040,-.050]))*(1-k)[:,None]+(dn+[0,0,.003])*k[:,None]+np.stack([0*t,-.05*np.sin(np.pi*k),.02*np.sin(np.pi*k)],1); an=np.radians(26*sip); Rc=mm(G[:,:3,:3],Ro.from_euler('X',an[:,None]).as_matrix()); Rc=mm(Rc,np.broadcast_to(Ro.from_euler('Z',200,degrees=True).as_matrix(),(s.n,3,3))); Mc=mats(Rc,c); s.M['cup']=Mc; s.M['saucer']=mats(np.tile(np.eye(3),(s.n,1,1)),np.tile(dn-[0,0,.012],(s.n,1)))
    B.hold('R',-99,23.3,Mc,(.052,.010,.036),(-.35,-1,0),(-.62,.3,.72) if 0 else (-.55,.35,.55),'cuph',pole=(-.7,.1,-.7)); rest(B,'R',None,(1.32,1.70,.784+.02),a0=23.85,blend=.4); rest(B,'L',None,(1.62,1.74,.784+.02))
    L=lens(s); B.key('che',[(20.6,(0,6,0)),(22.8,(0,9,0)),(24,(-2,7,0))],0); B.key('hed',[(20.6,(-6,2,0)),(21.7,(-6,4,0)),(22.6,(-5,12,0)),(23.3,(-14,3,-4)),(24.4,(-14,2,-5)),(25.4,(-15,5,-6)),(26,(-15,5,-6))],0); B.gaze([(-1,Mc[:,:3,3]),(21.25,L),(22.05,Mc[:,:3,3]),(23.12,L)]); B.blink(21.2,22.9,24.75); B.face('smile',[(21,.15),(23.4,.25),(25.3,.40),(25.8,.55)]); B.face('brow_up',[(23.2,0),(23.7,.45),(24.9,.55),(25.6,.75)]); speak(B,words('b13'))
    J=s.jar(ONT+[0,0,JH],(0,0,-1),(.80,-.60,0)); stuck(s,D,J,h=.112,pole=(-.8,.25,.1)); s.M['pickle']=inhand(s,J,.112); s.X['oil']=.128+0*t; rest(D,'L',None,(.24,.08,TZ+.024)); D.key('che',[(20.6,(2,-1,3)),(21.4,(16,1,0)),(26,(18,1,0))],0); D.key('hed',[(20.6,(-24,-1,5)),(21.5,(62,2,0)),(26,(66,2,0))],0); D.gaze([(-1,(-.6,0,1.9)),(20.95,(1.44,2.1,1.2))]); D.face('brow_in',[(20.6,.6)]); D.face('jawOpen',[(20.6,.12),(21.4,.05)])
    g=np.tile([-.57,.015,1.69],(s.n,1)); z=np.tile([-.45,.42,.86],(s.n,1)); y=-np.tile(nrm(np.array([.80,-.60,0])),(s.n,1)); y=y-nrm(z)*(y*nrm(z)).sum(1,keepdims=True); Mh=mats(np.stack([np.cross(nrm(y),nrm(z)),nrm(y),nrm(z)],-1),g); s.M['hammer']=Mh; R.hold('R',-99,99,Mh,(0,0,-.035),(1,0,0),(0,-1,.12),'stick',pole=(-.9,.0,-.35)); rest(R,'L',None,(-.38,-.04,TZ+.024)); R.key('che',[(20.6,(-8,2,4)),(21.6,(4,2,4))],0); R.key('hed',[(20.6,(4,14,2)),(21.5,(52,2,0)),(26,(52,2,0))],0); R.gaze([(-1,(-.1,0,1.0)),(20.98,(1.44,2.1,1.2))]); return s
def S8():
    """he was. so he lets go"""
    s=Seg('S8'); D=s.who('dev',*DEV); R=s.who('rosa',-.76,.30,46); Z=s.who('zuri',.84,.42,-48); t=s.t; J=s.jar(ONT+[0,0,JH],(0,0,-1),(.80,-.60,0)); s.X['oil']=s.ev([(28.7,.128),(29.5,.112)])[:,0]
    h=s.ev([(25.7,.112),(27.55,.112),(28.08,.154),(28.60,.154),(28.80,.162),(29.62,.385),(29.80,.400),(30.6,.400)],1.3)[:,0]; I=np.tile(np.eye(4),(s.n,1,1)); D.hold('R',-99,27.62,J,np.stack([0*t,0*t-.010,h],1),(0,-1,0),(0,0,-1),'hold',pole=(-.8,.25,.1)); D.hold('R',28.12,29.62,J,np.stack([0*t,0*t+.010,h],1),(0,-1,0),(0,0,-1),'slipC',pole=(-.8,.25,.1),blend=.42)
    D.hold('R',30.10,99,I,np.array([-.190,.075,1.415])+noise(s.n,[1,1,1],1.2,9)*.002,(.35,.92,.10),(-.12,-.10,1),'open',pole=(-.7,.1,-.7),blend=.42)
    P=inhand(s,J,h); lie=J.copy(); ta=np.radians(24); lie[:,:3,3]=pt(J,np.array([.006,-.022,.046])); Rl=np.array([[np.cos(ta),0,-np.sin(ta)],[0,1,0],[np.sin(ta),0,np.cos(ta)]]); lie[:,:3,:3]=J[:,:3,:3]@Rl; k=mj((t-27.92)/.75); i0=int(np.argmin(abs(t-27.92))); P0=np.where((t<27.92)[:,None,None],P,P[i0]); P=P0.copy(); P[:,:3,3]=P0[:,:3,3]*(1-k)[:,None]+lie[:,:3,3]*k[:,None]; P[:,:3,:3]=slerp(P0[:,:3,:3],lie[:,:3,:3],k); s.M['pickle']=P
    rest(D,'L',None,(.20,.04,TZ+.024)); L=lens(s); D.key('che',[(25.7,(4,3,0)),(26.6,(-2,8,-1)),(29.0,(-2,8,-1)),(30.0,(0,3,0)),(30.6,(0,3,0))],0); D.key('hed',[(25.7,(20,3,0)),(26.35,(-6,20,-3)),(26.75,(-6,20,-3)),(29.2,(-8,18,-3)),(30.0,(-12,4,-3)),(30.6,(-12,4,-3))],0); D.gaze([(-1,(1.44,2.0,1.3)) if 0 else (-1,L),(25.98,J[:,:3,3]+[0,0,.11]),(29.6,np.array([-.18,.07,1.46])),(30.3,L)]); D.blink(25.95,27.2,29.55,30.28); D.face('brow_in',[(25.7,.3),(26.6,.6),(28,.3),(30.6,.2)]); D.face('brow_up',[(25.7,.2),(29.4,.1),(30.1,.6)]); D.face(LR('mouthPress'),[(25.8,.1),(26.5,.5),(28,.2),(29.8,0)]); D.face('smile',[(29.4,0),(30.3,.35)]); D.face('jawOpen',[(29.5,0),(30.0,.07)])
    for a,(hx,hy) in((R,(4,14)),(Z,(-6,12))): a.hold('L',-99,99,'chest',(.12,-.20,-.26),(-.4,.6,-.3),(-.9,-.3,.2),'rest'); a.hold('R',-99,99,'chest',(-.12,-.20,-.28),(.4,.6,-.3),(.9,-.3,.2),'rest'); a.key('hed',[(25,(hx,hy,0)),(29.2,(hx,hy,0)),(30.0,(hx,3,0))],0); a.gaze([(-1,J[:,:3,3]+[0,0,.12]),(29.7,(-.18,.07,1.46))]); a.blink(26.3,28.3,30.2); a.face('brow_up',[(28.6,0),(29.6,.55)]); a.face('smile',[(29.4,0),(30.2,.3)])
    return s
def S9():
    """she kept the pickle"""
    s=Seg('S9'); D=s.who('dev',-.16,.44,0); B=s.who('bell',.36,.16,-16); t=s.t; G=B.Gb(); L=lens(s); BK=dict(che=[(30.3,(0,6,0)),(31.9,(0,8,0)),(33.6,(0,5,0))],hed=[(30.3,(4,6,0)),(31.4,(2,12,0)),(31.95,(0,8,0)),(32.6,(4,4,-3)),(33.7,(4,4,-4))]); mo,hR=mouth('bell',.36,.16,-16,s,BK)
    k=s.ev([(30.3,0),(31.35,0),(31.92,1),(32.20,1),(32.62,.12),(34,.10)])[:,0]; far=np.array([-.075,-.165,1.235]); bd=nrm(np.array([.50,.86,.02])); near=mo-mv(G[:,:3,:3],bd)*.044; pc=pt(G,far)*(1-k)[:,None]+near*k[:,None]; px=nrm(mv(G[:,:3,:3],s.ev([(30.3,(.80,-.35,.42)),(31.35,(.80,-.35,.42)),(31.92,(.50,.86,.02)),(32.2,(.50,.86,.02)),(32.62,(.80,-.35,.42))]))); s.M['pickle']=mats(np.stack([px,nrm(np.cross(np.tile([0,0,1.],(s.n,1)),px)),np.cross(px,nrm(np.cross(np.tile([0,0,1.],(s.n,1)),px)))],-1),pc); s.X['bite']=(t>32.03).astype(float); s.X['oil']=.100+0*t
    z=nrm(mv(G[:,:3,:3],np.array([.35,-.25,.95]))); Mf=mats(Mz(z,mv(G[:,:3,:3],np.array([1.,.4,0]))),pc-px*.022-z*.112); s.M['fork']=Mf; I=np.tile(np.eye(4),(s.n,1,1)); B.hold('R',-99,99,Mf,(0,0,-.030),(.0,-1,0),(.97,.0,.20),'stick',pole=(-.75,.1,-.6)); rest(B,'L',None,(.36,-.06,TZ+.022))
    B.key('che',[(30.3,(0,6,0)),(31.9,(0,8,0)),(33.6,(0,5,0))],0); B.key('hed',[(30.3,(4,6,0)),(31.4,(2,12,0)),(31.95,(0,8,0)),(32.6,(4,4,-3)),(33.7,(4,4,-4))],0); B.gaze([(-1,L),(31.2,pc),(32.45,L)]); B.blink(31.15,32.4,33.3); op=s.ev([(31.60,0),(31.86,.42),(31.98,.42),(32.06,.06),(32.2,.03)],.8)[:,0]; ch=.10*np.clip(np.sin(2*np.pi*2.1*(t-32.2)),0,1)*(t>32.25); B.F['jawOpen']=op+ch; [B.F.__setitem__('mouthPress_'+q,.45*(1-ch/.1)*(t>32.15)) for q in 'LR']; [B.F.__setitem__('cheekPuff_'+q,(.32 if q=='R' else .12)*np.clip((t-32.1)/.2,0,1)) for q in 'LR']; B.face('smile',[(30.3,.45),(31.5,.3),(32.0,0),(32.7,.35)]); B.face('brow_up',[(32.3,0),(32.8,.45)])
    J=s.jar(np.array([-.33,-.20,TZ+JH]),(0,0,-1),(.80,-.60,0)); rest(D,'R',None,(-.30,.10,TZ+.024)); rest(D,'L',None,(.06,.10,TZ+.024)); D.key('che',[(30.3,(8,5,0)),(33.6,(8,5,0))],0); D.key('hed',[(30.3,(26,8,-2)),(32.35,(27,9,-2)),(32.9,(4,6,-3)),(33.7,(4,6,-3))],0); D.gaze([(-1,pc),(32.62,L)]); D.blink(30.9,32.58); D.face('brow_in',[(30.3,.3),(32.0,.6)]); dead(D,1.); D.face('brow_up',[(31.8,0),(32.1,.35),(32.7,.0)]); return s
def solve(n):
    s=globals()[n](); out=dict(frames=s.f)
    for w,a in s.P.items():
        a.solve(); lk=a.look(); V=[shapes(e,l) for e,l in zip(a.faces(),lk)]; fo=.017*np.clip(-lk[:,1]-3.5,0,9); [v.update({k:float(v.get(k,0.)+f*(1-v.get(k,0.))) for k in ('eyeBlink_L','eyeBlink_R')}) for v,f in zip(V,fo)]; ks=sorted({k for v in V for k in v})
        out.update({f'{w}|G':a.Gx.astype('f'),f'{w}|bones':np.array(a.S.n),f'{w}|root':a.root.astype('f'),f'{w}|look':lk.astype('f'),f'{w}|P':a.P.astype('f'),**{f'{w}|face_{k}':np.array([v.get(k,0.) for v in V],'f') for k in ks}})
    out.update({f'M|{k}':v.astype('f') for k,v in s.M.items()}); out.update({f'X|{k}':np.asarray(v,'f') for k,v in s.X.items()}); os.makedirs(H+'/play',exist_ok=True); np.savez_compressed(f'{H}/play/{n}.npz',**out)
if __name__=='__main__':
    for n in(sys.argv[1:] or SEG): solve(n)
