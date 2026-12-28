"""Nose hoop: an open gold hoop with a small ball end; the gap is what a thread slips through.
  import ring; r=ring.build()    # empties: RING (centre, hoop lies in its local YZ plane), RING_catch (where a thread rests), RING_nose (where the nostril rim sits)
  r.catch(chair)                 # the chair's hook follows the hoop from now on (key chair hook 'grip' for when)
  r.obj.data.shape_keys.key_blocks['open'].value=1   # bent open by the pliers"""
import os,sys,math,numpy as np,bpy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import wl
class Ring: pass
def _hoop(R,w,gap0,gap1,twist=0,n=96,k=20):
    a=np.radians(np.linspace(gap0,360-gap1,n)); C,S=np.cos(a),np.sin(a); tw=twist*np.linspace(-1,1,n)**3
    P=np.stack([tw,R*C,R*S],1); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)
    N=np.cross(T,[1,0,0]); N/=np.linalg.norm(N,axis=1,keepdims=True); B=np.cross(T,N); t=np.linspace(0,2*np.pi,k,endpoint=False)
    s=np.ones(n); s[:4]=[.55,.8,.94,1]
    return (P[:,None]+(s[:,None]*w)[...,None]*(N[:,None]*np.cos(t)[None,:,None]+B[:,None]*np.sin(t)[None,:,None])).reshape(-1,3),P[-1]
def build(name='RING',R=.0050,w=.00062,ball=.00135,metal='#f0c987'):
    r=Ring(); C=r.coll=wl.coll(name); e=r.root=wl.empty(name,(0,0,0),C,size=.006); r.R=R; r.w=w; n,k=96,20
    m=wl.mat('ring_gold',metal,.14,1,rvar=.05,mscale=600)
    # gap faces up and forward at 52 degrees, clear of the thread and of the nose
    rot=lambda V,d:np.stack([V[:,0],V[:,1]*math.cos(d)-V[:,2]*math.sin(d),V[:,1]*math.sin(d)+V[:,2]*math.cos(d)],1); d=math.radians(62)
    V,end=_hoop(R,w,9,9,0,n,k); V2,end2=_hoop(R*1.04,w,34,26,.0011,n,k)
    F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(n-1) for j in range(k)]+[tuple(range(k)),tuple(range((n-1)*k,n*k))]
    b=[]; bf=[]; U=14; W=24
    for i in range(U+1):
        for j in range(W): p,q=math.pi*i/U,2*math.pi*j/W; b.append((ball*math.sin(p)*math.cos(q),ball*math.sin(p)*math.sin(q),ball*math.cos(p)))
    o0=len(V); bf=[(o0+i*W+j,o0+i*W+(j+1)%W,o0+(i+1)*W+(j+1)%W,o0+(i+1)*W+j) for i in range(U) for j in range(W)]; b=np.array(b)
    A=np.vstack([rot(V,d),rot((b+end),d)]); B=np.vstack([rot(V2,d),rot(b+end2,d)])
    o=r.obj=wl.meshobj(name+'_hoop',A,F+bf,m,C,e); wl.fix_normals(o); o.shape_key_add(name='Basis'); s=o.shape_key_add(name='open'); s.data.foreach_set('co',B.astype('f').ravel()); s.value=0
    r.pt=wl.empty(name+'_catch',(0,R-w-.0008,0),C,e,.002); r.nose=wl.empty(name+'_nose',(0,-R,0),C,e,.002)
    def catch(ch):
        c=ch.hook.constraints.get('ring') or ch.hook.constraints.new('COPY_LOCATION'); c.name='ring'; c.target=r.pt; return c
    r.catch=catch
    def center_for(ch,off=(0,0,0)):
        """where to put RING so its catch point sits on the chair's hook home, plus an offset (chair space)"""
        bpy.context.view_layer.update(); return ch.root.matrix_world@(ch.home+wl.Vector(off))-wl.Vector((0,R-w-.0008,0))
    r.center_for=center_for; return r
