"""Hair that swings. Works on any animated character made by person.py.
  import hairswing; hairswing.bake(arm, first, last, hairfile, out)   # simulates the guide strands, about 0.1 s a frame
  hairswing.play(hair_object, hairfile, out)                          # sets every strand at each frame, also while rendering
Position-based: every guide keeps its lengths, is pulled toward its combed shape (firm at the root, loose at the tip), falls, drags in the air and rests on head, neck, shoulders and chest."""
from where import WORK,SRC
import numpy as np, bpy, numba as nb, time
from scipy.spatial import cKDTree
M='mixamorig:'
@nb.njit(parallel=True,fastmath=True,cache=True)
def step(x,xp,tg,k,L,cn,cp,cr,g,damp,it):
    n,K,_=x.shape
    for i in nb.prange(n):
        for j in range(K):
            if k[j]>=1.:
                for c in range(3): x[i,j,c]=tg[i,j,c]; xp[i,j,c]=tg[i,j,c]
                continue
            for c in range(3):
                v=(x[i,j,c]-xp[i,j,c])*damp; xp[i,j,c]=x[i,j,c]; x[i,j,c]+=v+g[c]; x[i,j,c]+=(tg[i,j,c]-x[i,j,c])*k[j]
        for _ in range(it):
            for j in range(1,K):
                if k[j]>=1.: continue
                d0=x[i,j,0]-x[i,j-1,0]; d1=x[i,j,1]-x[i,j-1,1]; d2=x[i,j,2]-x[i,j-1,2]; l=(d0*d0+d1*d1+d2*d2)**.5+1e-9; e=(l-L[i,j])/l; wa=.0 if k[j-1]>=1. else .12
                x[i,j,0]-=d0*e*(1-wa); x[i,j,1]-=d1*e*(1-wa); x[i,j,2]-=d2*e*(1-wa)
                if wa>0: x[i,j-1,0]+=d0*e*wa; x[i,j-1,1]+=d1*e*wa; x[i,j-1,2]+=d2*e*wa
            for j in range(2,K):   # hair resists sharp folds
                if k[j]>=1.: continue
                b0=x[i,j,0]-x[i,j-2,0]; b1=x[i,j,1]-x[i,j-2,1]; b2=x[i,j,2]-x[i,j-2,2]; l=(b0*b0+b1*b1+b2*b2)**.5+1e-9; m=.965*(L[i,j]+L[i,j-1])
                if l<m: e=.6*(m-l)/l; x[i,j,0]+=b0*e; x[i,j,1]+=b1*e; x[i,j,2]+=b2*e
        for j in range(K):   # stay outside the body: nearest skin point and its outward direction
            if k[j]>=1.: continue
            h=(x[i,j,0]-cp[i,j,0])*cn[i,j,0]+(x[i,j,1]-cp[i,j,1])*cn[i,j,1]+(x[i,j,2]-cp[i,j,2])*cn[i,j,2]
            if h<cr[i,j] and h>-.05:
                for c in range(3): x[i,j,c]+=cn[i,j,c]*(cr[i,j]-h); xp[i,j,c]+=(x[i,j,c]-xp[i,j,c])*.18   # cloth and skin hold hair a little
@nb.njit(parallel=True,fastmath=True,cache=True)
def together(x,tg,nbh,k,amt):
    """hair moves in locks: each guide shares its neighbours' swing"""
    n,K,_=x.shape; d=x-tg; o=np.empty_like(d)
    for i in nb.prange(n):
        for j in range(K):
            for c in range(3):
                s=0.
                for q in range(nbh.shape[1]): s+=d[nbh[i,q],j,c]
                o[i,j,c]=s/nbh.shape[1]
    for i in nb.prange(n):
        for j in range(K):
            if k[j]>=1.: continue
            for c in range(3): x[i,j,c]+=amt*(o[i,j,c]-d[i,j,c])
def posed(arm,v,W,names):
    """body points moved by the skeleton, and the Head bone's own move"""
    m=np.zeros((len(names),4,4)); aw=np.array(arm.matrix_world)
    for i,n in enumerate(names): pb=arm.pose.bones[M+n]; m[i]=aw@np.array(pb.matrix)@np.linalg.inv(np.array(pb.bone.matrix_local))
    T=np.tensordot(W,m,1); return (T[:,:3,:3]@v[...,None])[...,0]+T[:,:3,3],m[names.index('Head')]
def bake(arm,f0,f1,hairfile,out,rigfile=WORK+'/rig/maya_rig.npz',sub=6,pre=20,fps=None):
    H=np.load(hairfile); R=np.load(rigfile); names=[str(x) for x in R['bones']]; v,W,Q=R['verts'].astype(float),R['weights'].astype(float),R['quads'].astype(int); s=bpy.context.scene; fps=fps or s.render.fps; up=np.array([0,0,float(H['up'])]); g=H['guides'].astype(float)+up; n,K,_=g.shape
    use=np.where((v[:,2]>1.0)&(W[:,[i for i,x in enumerate(names) if 'Hand' in x or 'ForeArm' in x]].sum(1)<.2))[0]; F=Q[np.isin(Q,use).all(1)]; hd=W[:,names.index('Head')]; thick=np.where(hd>.7,.0025,np.where(v[:,2]>1.40,.013,.0085))
    L=np.zeros((n,K)); L[:,1:]=np.linalg.norm(np.diff(g,axis=1),axis=2); u=np.linspace(0,1,K); k=np.interp(u,[0,.10,.16,.30,.60,1.],[1.,1.,.45,.10,.020,.008]); sidew=np.sign(g[:,12,0])*.05; nbh=cKDTree(np.c_[g[:,0],g[:,-1]*.6,sidew]).query(np.c_[g[:,0],g[:,-1]*.6,sidew],9)[1]; dt=1/fps/sub; G=np.array([0,0,-9.8*dt*dt*1.0]); damp=.90; D=np.zeros((f1-f0+1,n,K,3),np.float16); x=xp=None; t0=time.time(); prev=None
    def look(f): s.frame_set(f); bv,hm=posed(arm,v,W,names); nn=np.zeros_like(bv); a=np.cross(bv[F[:,2]]-bv[F[:,0]],bv[F[:,3]]-bv[F[:,1]]); [np.add.at(nn,F[:,j],a) for j in range(4)]; nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12); return bv[use],nn[use],hm
    for f in [f0]*pre+list(range(f0,f1+1)):
        cur=look(f) if prev is None or f!=f0 or x is None else prev; prev=prev or cur
        for q in range(sub):
            a=(q+1)/sub; hm=prev[2]*(1-a)+cur[2]*a; bv=prev[0]*(1-a)+cur[0]*a; tg=g@hm[:3,:3].T+hm[:3,3]
            if x is None: x=tg.copy(); xp=tg.copy()
            if q%3==0: tree=cKDTree(bv); d,i=tree.query(x.reshape(-1,3),workers=-1); cn=cur[1][i].reshape(n,K,3); cr=thick[use][i].reshape(n,K)*np.interp(np.linspace(0,1,n),[0,1],[.8,1.6])[:,None]; ix=i
            cp=bv[ix].reshape(n,K,3); step(x,xp,tg,k,L,cn,cp,cr,G,damp,4); together(x,tg,nbh,k,.16)
        prev=cur
        if f>f0 or x is not None: D[f-f0]=((x-tg)@cur[2][:3,:3]).astype(np.float16)   # as an offset in the head's own space
    np.savez_compressed(out,delta=D,first=f0); print('hair baked',f1-f0+1,'frames',round(time.time()-t0,1),'s, largest swing cm',round(float(np.abs(D).max()*100),1),flush=True)
def play(ob,hairfile,baked=None,body=None,fuzz=None):
    """ob: hair object; body: maya_body, fuzz: maya_fuzz (so the down moves with the face)"""
    H=np.load(hairfile); D,f0=(None,0)
    if baked: B=np.load(baked); D,f0=B['delta'],int(B['first'])
    rest,lk,sh=H['rest'],H['link'].astype(int),H['share'][...,None,None]; pos=ob.data.position_data
    if fuzz: fz,mv,nm,v0=H['fuzz'],H['move'].astype(np.float32),[str(x) for x in H['names']],H['vals']
    def put(scene,dg=None):
        if D is not None: d=D[min(max(scene.frame_current-f0,0),len(D)-1)].astype(np.float32); p=rest+(d[lk[:,0]]*sh[:,0]+d[lk[:,1]]*sh[:,1]+d[lk[:,2]]*sh[:,2]); pos.foreach_set('vector',p.ravel()); ob.data.update_tag()
        if fuzz: kb=(body.evaluated_get(dg) if dg else body).data.shape_keys.key_blocks; a=np.array([kb[k].value for k in nm],np.float32)-v0; fuzz.data.position_data.foreach_set('vector',(fz+np.tensordot(a,mv,1)[:,None]).astype(np.float32).ravel()); fuzz.data.update_tag()
    bpy.app.handlers.frame_change_post.append(put); put(bpy.context.scene); return put
