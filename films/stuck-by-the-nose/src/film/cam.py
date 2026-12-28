"""The camera, as keys round a target. Each key: time, aim (point), az, el, dist, roll, lens, focus.
az 0 = in front of the chair (-Y side), +90 = picture-right side (+X). dist in metres, eased in log so dives feel even. All tracks are monotone cubics: the camera never stops at a key unless told to."""
import numpy as np, bpy
from act import *
from mathutils import Matrix
NOSE='N'
# (time, base, offset, az, el, dist, roll, lens)   base: 'N' = her nose (smoothed), 'C' = the chair, 'O' = the world
KEYS=dict(
 s1=[(-.1,'N',[.02,-.06,-.13],38,27,1.28,6,29),(.5,'N',[.01,-.05,-.11],27,24,1.14,3,29),(.92,'N',[.0,-.04,-.06],16,16,.88,-3,31),(1.26,'N',[0,-.02,-.02],5,8,.52,-11,34),(1.52,'N',[0,0,.004],-8,3,.19,-6,40),(1.95,'N',[.004,0,.004],-20,1,.128,8,42),(2.35,'N',[.002,0,.004],10,2,.118,14,42),(2.64,'N',[0,0,-.004],20,5,.145,2,42),(2.84,'N',[0,-.01,-.02],24,8,.22,-8,38)],
 s2=[(2.72,'O',[.02,.30,1.12],46,20,1.30,-8,28),(3.15,'O',[.0,.26,.98],66,11,1.18,-3,28),(3.62,'O',[.0,.26,.90],44,12,.98,3,29),(4.10,'O',[-.10,.10,.64],16,26,.62,6,31),(4.55,'O',[-.17,.07,.56],-10,28,.38,3,34),(4.86,'O',[-.10,.20,.80],2,10,.44,-3,33),(5.12,'N',[.004,-.01,-.012],26,4,.26,-4,37),(5.45,'N',[.006,-.004,-.006],16,3,.17,-5,41),(5.85,'N',[.006,-.004,-.006],8,1,.128,-2,42),(6.35,'N',[.004,-.004,-.006],2,-2,.118,3,42),(6.8,'N',[.002,-.004,-.006],10,-5,.128,5,42),(7.25,'N',[0,-.002,-.006],6,-2,.138,7,42),(7.8,'N',[0,0,-.004],-10,3,.130,-4,42),(8.15,'N',[0,0,.006],-12,4,.14,-3,41),(8.45,'N',[0,0,.012],-6,2,.165,2,40),(8.58,'N',[0,0,.010],-3,3,.18,3,40),(8.96,'N',[0,.02,-.012],8,5,.54,-3,34),(9.40,'N',[0,.02,-.006],26,1,.45,2,36),(9.62,'N',[.0,.05,-.10],46,-3,.72,4,32),
  (9.92,'O',[.0,.26,.66],76,-1,1.32,2,27),(10.14,'O',[.0,.24,.74],66,1,1.34,0,27),(10.44,'O',[-.22,.12,.98],26,7,1.55,-5,27),(10.80,'A',[.03,.0,-.02],40,3,.66,-2,33),(11.10,'A',[.02,.0,.0],54,1,.56,3,35),
  (11.40,'A:R',[0.03,0,.03],22,12,.44,8,35),(11.54,'A:R',[.05,0,.05],2,13,.43,5,35),(11.84,'N',[-.02,.0,.0],-24,10,.62,-2,33),(12.06,'N',[0,.0,.0],-14,5,.36,2,36),(12.16,'N',[0,.0,.002],-8,4,.35,2,36),
  (12.46,'N',[.0,.05,.075],4,2,.96,-4,31),(12.78,'N',[.04,.05,.080],14,-7,.80,6,32),(13.06,'N',[.065,.06,.080],20,-8,.76,8,33),(13.42,'N',[.0,.06,.045],46,12,1.08,1,29),(13.72,'N',[-.09,.08,.03],60,20,1.33,-4,28),
  (13.98,'N',[-.01,.01,-.01],28,15,.74,-3,33),(14.22,'N',[0,.0,.0],2,5,.32,3,37),(14.42,'N',[.0,.0,.004],-10,3,.235,7,38),
  (14.49,'N',[.004,.0,.004],-14,3,.30,6,37),(14.80,'P',[-.02,.0,-.03],-50,3,.68,3,33),(14.97,'P',[-.04,.02,-.05],-44,3,.62,1,33),(15.44,'N',[.006,.0,.004],-10,3,.21,-5,40),(15.70,'N',[.002,0,.0],6,2,.175,-2,41),
  (15.98,'N',[.02,.05,.05],26,-3,.86,3,31),(16.14,'N',[.01,.05,.03],42,6,1.12,-3,29),(16.42,'N',[.05,.05,.03],34,12,.98,0,29),(16.74,'N',[.105,-.02,.06],4,5,.60,4,32),(17.08,'N',[.105,-.02,.06],-14,2,.50,3,33),(17.42,'N',[.03,.0,.02],-20,5,.40,-3,35),(17.72,'N',[.0,.0,.01],2,3,.34,0,36),(17.94,'N',[.0,.0,.01],10,2,.31,3,36)],
 # inside the van, looking at the open doors: az 0 looks straight out
 s3=[(17.86,'O',[0,1.35,1.02],10,6,1.55,-6,25),(18.18,'O',[0,1.15,1.00],14,8,2.10,3,24),(18.48,'O',[0,.80,.98],10,9,2.05,-2,24),(18.74,'O',[0,.20,.86],20,12,1.10,4,27),(18.98,'O',[.05,-.10,.70],16,22,.62,-7,31),(19.24,'N',[-.02,.02,.01],-16,6,.66,5,31),(19.55,'N',[0,.02,.03],-28,4,.62,2,31),(19.85,'N',[0,.03,.05],-10,3,.60,-5,30),(20.09,'N',[0,.03,.05],-4,3,.62,0,29)],
 s4=[(20.05,'N',[0,.03,.05],-4,3,.62,0,29),(20.36,'N',[0,.25,.08],6,4,.88,-3,28),(20.75,'N',[.02,.35,.10],16,7,1.10,2,27),(21.10,'N',[.02,.30,.10],20,8,1.02,-3,27),(21.28,'N',[.0,.25,.04],26,13,1.30,2,26),(21.40,'N',[.0,.2,.0],30,18,1.70,5,26)],
 s5=[(21.32,'O',[-.25,.9,1.60],58,22,4.4,8,25),(21.50,'O',[-.32,.75,1.45],54,16,3.2,3,25),(21.82,'O',[-.55,.30,1.22],44,8,1.85,-4,28),(22.20,'C',[.07,-.02,-.20],42,6,1.16,-1,31),(22.62,'C',[.12,.02,-.13],30,3,1.10,3,31),(22.90,'O',[-.24,.28,1.20],6,1,.84,5,31),(23.12,'N',[-.02,.02,.01],-20,3,.50,-2,34),
  (23.58,'N',[.08,.10,.06],-30,2,.62,2,32),(23.92,'O',[.45,1.15,1.34],-34,3,1.85,-4,27),(24.34,'O',[.40,1.05,1.34],-18,0,1.70,2,28),(24.74,'H',[-.02,.0,-.02],-46,2,.86,-2,31),(25.08,'H',[-.02,.0,-.02],-38,1,.66,2,33),(25.42,'O',[-.22,.35,1.24],-8,4,1.25,3,29),(25.80,'H',[-.02,.0,-.06],-34,-5,.62,-3,33),(26.05,'T',[-.012,.0,.012],-30,-12,.36,3,36),(26.44,'T',[-.012,.0,.012],-16,-10,.30,6,37),
  (26.78,'N',[.0,-.008,.0],14,9,.23,16,38),(27.00,'N',[.002,-.003,-.004],20,10,.140,10,42),(27.25,'N',[.0,-.003,-.005],14,8,.115,2,42),(27.46,'N',[0,-.003,-.004],6,6,.125,-3,42),(27.70,'N',[0,.0,-.05],4,3,.50,-3,34),(27.98,'N',[.0,.03,-.16],16,-5,1.25,4,28),(28.30,'N',[.02,.04,-.10],30,2,1.32,-1,28),(28.62,'N',[.01,.02,-.01],20,0,.70,-2,33),(29.02,'N',[0,.01,.0],0,0,.48,3,36),(29.36,'N',[0,.01,.0],-12,1,.52,-2,36),(29.64,'N',[.08,.01,.01],-18,1,.56,-6,36)],
 # the standing desk
 s6=[(29.55,'O',[-.10,.03,1.10],-38,18,.42,8,31),(29.85,'O',[.0,.03,1.10],-8,16,.34,2,33),(30.18,'N',[.0,-.10,-.14],16,8,.52,-4,33),(30.55,'N',[0,.0,-.02],22,3,.56,2,34),(30.95,'N',[.02,.0,-.05],4,4,.74,-1,32),(31.30,'O',[.38,.25,1.05],-16,7,1.75,3,28),(31.72,'O',[.36,.28,1.05],-24,8,1.62,-2,28),(32.05,'N',[.06,.0,-.05],-4,5,.98,2,31),(32.32,'N',[.0,.0,.0],10,6,.72,0,33),(32.74,'N',[.0,-.03,-.06],26,20,1.10,4,30)],
)
SHAKE=[(1.25,.5),(8.02,.3),(10.24,.4),(12.42,.3),(18.98,.3),(19.52,1.2),(20.36,.4),(23.06,.3),(27.44,.4),(31.75,.3)]
def smooth(P,ts,s=.10):
    w=np.exp(-.5*((ts[:,None]-ts[None])/s)**2); w/=w.sum(1,keepdims=True); return w@P
_pc=pch
_K=[(d,np.exp(-.5*(d/.045)**2)) for d in np.linspace(-.1,.1,7)]
def pch(T,V):
    """the path through the keys, with its corners rounded over a tenth of a second"""
    g=_pc(T,V); n=sum(w for _,w in _K); return lambda t:sum(w*np.asarray(g(min(max(t+d,T[0]),T[-1]))) for d,w in _K)/n
def track(seg,ts,acts=None):
    """camera places for times ts: arrays pos, R (3x3, camera axes), lens, focus distance"""
    ts=np.asarray(ts,float); tt=np.arange(ts.min()-.9,ts.max()+.9,1/60); 
    def raw(t):
        t=min(max(t,SEG[seg][1]/FPS),SEG[seg][2]/FPS); o=wstate(t)
        if o['sept'] is not None: return o['sept']
        p=WHO['W'](t); p.fk(); return p.point('head',p.sk.sept)
    R_=np.array([raw(t) for t in tt]); N=smooth(R_,tt); N2=smooth(R_,tt,.17)   # close by the camera stays with her nose; further off it glides and lets her swing in the picture
    def nose(t,d=0.): k=clamp((d-.30)/.35); k=k*k*(3-2*k); return np.array([np.interp(t,tt,N[:,i])*(1-k)+np.interp(t,tt,N2[:,i])*k for i in range(3)])
    ks=KEYS[seg]; T=[k[0] for k in ks]; f=pch(T,[1. if k[1]=='N' else 0. for k in ks]); PT={}
    for w_ in sorted({k[1] for k in ks}-{'N','O'}):   # aim at somebody's face ('A','B',..) or hand ('A:L')
        who,_,hd=w_.partition(':'); a0=min(k[0] for k in ks if k[1]==w_)-.5; a1=max(k[0] for k in ks if k[1]==w_)+.5; u=tt[(tt>=a0)&(tt<=a1)]
        if not len(u): continue
        def pt(t):
            if who=='T': M_=__import__('stretch').prop('pliers',t); return M_[:3,3]+M_[:3,1]*.012   # the pliers' joint
            q=WHO[who](t); q.fk(); return (q.P[I['middle0'+hd]]+q.P[I['hand'+hd]])/2 if hd else q.point('head',q.sk.sept)
        V=smooth(np.array([pt(t) for t in u]),u,.12); PT[w_]=(u,V,pch(T,[1. if k[1]==w_ else 0. for k in ks]))
    off=[np.array(k[2],float)+(0 if k[1]=='N' else 0) for k in ks]
    # offsets are stored relative to f*nose so that a key in the world and a key on the nose blend without a jump
    O=pch(T,off); sph=pch(T,[[k[3],k[4],np.log(k[5]),k[6],k[7]] for k in ks]); pos=[];R=[];lens=[];foc=[]
    for t in ts:
        w=float(f(t)[0]); az,el,ld,ro,le=sph(t); d=np.exp(ld); aim=O(t)+w*nose(t,d)+sum((float(g(t)[0])*np.array([np.interp(t,u,V[:,i]) for i in range(3)]) for u,V,g in PT.values()),np.zeros(3)); a,e=np.radians(az),np.radians(el); c=aim+d*np.array([np.sin(a)*np.cos(e),-np.cos(a)*np.cos(e),np.sin(e)])
        hand=np.array([noise(t,71,.9),noise(t,72,.8),noise(t,73,.7)])*[.22,.25,.35]; sh=np.zeros(3)
        for t0,g in SHAKE:
            if SEG[seg][1]/FPS-.1<=t0<=SEG[seg][2]/FPS+.1: sh+=np.array([spring(t,t0,1.1*g,9,9),spring(t,t0,.8*g,7.3,9),spring(t,t0,.9*g,6,9)])
        z=nrm(c-aim); x=nrm(np.cross([0,0,1],z)); y=np.cross(z,x); B=np.stack([x,y,z],1)@rx(hand[0]+sh[0])@ry(hand[1]+sh[1])@rz(ro+hand[2]+sh[2]); pos.append(c); R.append(B); lens.append(le); nd=max(.05,float(np.linalg.norm(nose(t)-c))); foc.append(nd if w>.999 else d if w<.001 else float(np.exp(w*np.log(nd)+(1-w)*np.log(d))))
    pos,R,lens,foc=np.array(pos),np.array(R),np.array(lens),np.array(foc)
    return fixed(ts,pos,R,lens,foc) if seg=='s2' and FIX is not None else (pos,R,lens,foc)
FIX=np.load(__import__('os').environ.get('NOSE','.')+'/data/cam_fixed.npz') if __import__('os').path.exists(__import__('os').environ.get('NOSE','.')+'/data/cam_fixed.npz') else None
def fixed(ts,P,R,L,F,_e={}):
    """8.5 to 14.37 s are finished pictures: there the camera is the one they were drawn with, and the frames beside them lean into it"""
    f=ts*FPS; a,b=FIX['f'][0],FIX['f'][-1]
    if not _e: _e.update(x=None); _e.update({k:track('s2',[(k-1)/FPS,k/FPS,(k+1)/FPS]) for k in(a,b)})
    if _e.get('x',0) is None and len(_e)<3: return P,R,L,F
    P,R,L,F=P.copy(),R.copy(),L.copy(),F.copy()
    for i,x in enumerate(f):
        if a<=x<=b:
            j=min(int(np.floor(x-a+1e-6)),len(FIX['f'])-2); u=x-a-j; u=0 if u<1e-4 else u; P[i],L[i],F[i]=[FIX[k][j]*(1-u)+FIX[k][j+1]*u for k in'PLF']; M=FIX['R'][j]*(1-u)+FIX['R'][j+1]*u; U,_,V=np.linalg.svd(M); R[i]=U@V; continue
        k,n,j=(a,12,0) if x<a else (b,14,-1); w=clamp(1-abs(x-k)/n); w=w*w*(3-2*w)
        if w<=0: continue
        q=_e[k]; m=(0,1) if x<a else (-2,-1); dv=lambda K,z:(FIX[K][m[1]]-FIX[K][m[0]])-(z[2]-z[1] if x<a else z[1]-z[0]); P[i]+=w*(FIX['P'][j]-q[0][1]+(x-k)*dv('P',q[0])); L[i]+=w*(FIX['L'][j]-q[2][1]+(x-k)*dv('L',q[2])); F[i]*=(FIX['F'][j]/q[3][1])**w; D=FIX['R'][j]@q[1][1].T; M=np.eye(3)*(1-w)+D*w; U,_,V=np.linalg.svd(M); R[i]=(U@V)@R[i]
    return P,R,L,F
def make(seg,fr,ts,acts):
    from build import keym,key
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); bpy.context.scene.collection.objects.link(o); c.sensor_fit='VERTICAL'; c.sensor_height=36; c.clip_start=.01; c.clip_end=300
    p,R,l,f=track(seg,[x/FPS for x in fr],acts); Ms=np.tile(np.eye(4),(len(fr),1,1)); Ms[:,:3,:3]=R; Ms[:,:3,3]=p; keym(o,fr,Ms); key(c,'lens',fr,l,'CAMERA'); fo=np.where(f<1.6,f+.022,f); key(c,'dof.focus_distance',fr,fo,'CAMERA'); key(c,'dof.aperture_fstop',fr,np.clip(2.5*(.85/fo)**1.25,2.0,13),'CAMERA'); bpy.context.scene.camera=o; return o
