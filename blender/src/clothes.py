"""Clothes cut from the body's own surface, draped by cloth simulation, bound with the body's own weights.
python3 clothes.py maya  -> ../rig/maya_clothes.npz  (sweater, collar, trousers, boots, soles: points, faces, weights, picture coordinates)"""
import sys; from where import WORK,SRC; from rig import *; import time
from scipy.spatial import cKDTree
def split(v,F,W,uv=None):
    """one smooth halving of every quad (points, weights together)"""
    n=len(v); E={}; e=[]
    def mid(a,b):
        k=(a,b) if a<b else (b,a)
        if k not in E: E[k]=n+len(e); e.append(k)
        return E[k]
    m=np.array([[mid(f[i],f[(i+1)%4]) for i in range(4)] for f in F.tolist()]); e=np.array(e); fc=n+len(e)+np.arange(len(F)); V=np.r_[v,(v[e[:,0]]+v[e[:,1]])/2,v[F].mean(1)]; w=np.r_[W,(W[e[:,0]]+W[e[:,1]])/2,W[F].mean(1)]
    G=np.concatenate([np.c_[F[:,i],m[:,i],fc,m[:,i-1]] for i in range(4)]); return V,G,w
def nbr(F,n):
    import scipy.sparse as sp; i=np.r_[F[:,0],F[:,1],F[:,2],F[:,3]]; j=np.r_[F[:,1],F[:,2],F[:,3],F[:,0]]; A=sp.coo_matrix((np.ones(len(i)*2),(np.r_[i,j],np.r_[j,i])),(n,n)).tocsr(); A.data[:]=1; d=np.asarray(A.sum(1)).ravel(); return sp.diags(1/np.maximum(d,1))@A
def edges(F):
    from collections import Counter; c=Counter(tuple(sorted((f[i],f[(i+1)%4]))) for f in F.tolist() for i in range(4)); return np.unique([x for k,v in c.items() if v==1 for x in k])
def normals(v,F):
    n=np.zeros_like(v); a=np.cross(v[F[:,2]]-v[F[:,0]],v[F[:,3]]-v[F[:,1]]); [np.add.at(n,F[:,k],a) for k in range(4)]; return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def cut(b,Q,W,keep): 
    f=keep[Q].all(1); F=Q[f]; ids=np.unique(F); mp=-np.ones(len(b),int); mp[ids]=np.arange(len(ids)); return b[ids].copy(),mp[F],W[ids],ids
def drape(name,v,F,body,pin,grow=.03,frames=35,stiff=8.,bend=.4,mass=.25,thick=.0025,shape=None,press=0.):
    s=bpy.context.scene; o=meshobj(name,v,F); g=o.vertex_groups.new(name='pin')
    for x in np.unique(np.round(pin,2)):
        if x>0: g.add(np.where(np.round(pin,2)==x)[0].tolist(),float(x),'REPLACE')
    m=o.modifiers.new('cloth','CLOTH'); c=m.settings; c.quality=6; c.mass=mass; c.tension_stiffness=c.compression_stiffness=stiff; c.shear_stiffness=stiff*.4; c.bending_stiffness=bend; c.tension_damping=c.compression_damping=8; c.air_damping=3; c.vertex_group_mass='pin'; c.pin_stiffness=1.; c.shrink_min=-grow; c.time_scale=1.
    if press: c.use_pressure=True; c.uniform_pressure_force=press
    k=m.collision_settings; k.collision_quality=3; k.distance_min=thick; k.use_self_collision=False; k.friction=12
    s.frame_start=1; s.frame_end=frames; m.point_cache.frame_start=1; m.point_cache.frame_end=frames; t=time.time()
    for f in range(1,frames+1): s.frame_set(f)
    d=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(d).to_mesh(); r=np.empty(len(v)*3,np.float32); e.vertices.foreach_get('co',r); r=r.reshape(-1,3).astype(float); print(name,len(v),'points draped',round(time.time()-t,1),'s, moved mm',round(np.linalg.norm(r-v,axis=1).mean()*1000,1),flush=True); bpy.data.objects.remove(o); return r
def meshobj(name,v,F):
    m=bpy.data.meshes.new(name); m.from_pydata(np.asarray(v,float).tolist(),[],[list(dict.fromkeys(x)) for x in np.asarray(F).tolist()]); o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o); return o
def around(v,axis):
    """for sleeves and legs: distance along a chain of points and angle round it"""
    best=np.full(len(v),9.); L=np.zeros(len(v)); A=np.zeros(len(v)); R=np.zeros(len(v)); C=np.zeros_like(v); s0=0.
    for a,b in zip(axis[:-1],axis[1:]):
        d=b-a; l=np.linalg.norm(d); d=d/l; t=np.clip((v-a)@d,0,l); c=a+t[:,None]*d; r=v-c; dist=np.linalg.norm(r,axis=1); k=dist<best; x=np.cross(d,[0,1,0]); x/=np.linalg.norm(x); y=np.cross(d,x); best[k]=dist[k]; L[k]=(s0+t)[k]; A[k]=np.arctan2(r@y,r@x)[k]; R[k]=dist[k]; C[k]=c[k]; s0+=l
    return L,A,R,C
def faceuv(u,vv,F,per):
    """per corner coordinates with the wrap-round fixed"""
    a=u[F]; a=np.where(a-a[:,:1]>per/2,a-per,np.where(a-a[:,:1]<-per/2,a+per,a)); return np.stack([a,vv[F]],-1)
aw_=lambda w,names:w[:,[i for i,x in enumerate(names) if x.endswith(('LeftArm','RightArm','ForeArm','ForeArmRoll'))]].sum(1)
def level(v,N,ed,near,proj,k=14):
    """put a cut edge on a clean line and let the cloth above it even out"""
    m=np.zeros(len(v),bool); m[ed]=True; m&=near; v=v.copy(); v[m]=proj(v[m]); d0=cKDTree(v[m]).query(v)[0]; w=np.clip(1-d0/.05,0,1)[:,None]*.6
    for _ in range(k): d=((N@v)-v)*w; q=v+d; q[m]=proj(q[m]); v=q
    return v
def snug(v,F,b,nb_,z0,z1,off):
    """between two heights, bring the cloth to an even distance from the body"""
    k=(v[:,2]>z0)&(v[:,2]<z1)&(np.abs(v[:,0])<.21); k&=cKDTree(b[(np.abs(b[:,0])<.2)&(b[:,2]>z0-.05)&(b[:,2]<z1+.05)]).query(v)[0]<.04; ok=np.where((b[:,2]>z0-.05)&(b[:,2]<z1+.05)&(np.abs(b[:,0])<.2))[0]; d,i=cKDTree(b[ok]).query(v[k],6); wt=1/(d+.004)**2; wt/=wt.sum(1,keepdims=True); c=(b[ok][i]*wt[...,None]).sum(1); n=(nb_[ok][i]*wt[...,None]).sum(1); n/=np.linalg.norm(n,axis=1,keepdims=True); h=((v[k]-c)*n).sum(1); f=np.clip((v[k,2]-z0)/.035,0,1); f=f*f*(3-2*f); f=np.minimum(f,np.clip((z1-v[k,2])/.02,0,1) if off<.005 else 1); v[k]+=n*((off-h)*f)[:,None]
def ringmesh(R):
    """rows of rings -> points and quads"""
    a,m,_=R.shape; F=[[j*m+i,j*m+(i+1)%m,(j+1)*m+(i+1)%m,(j+1)*m+i] for j in range(a-1) for i in range(m)]; return R.reshape(-1,3),np.array(F)
def near_w(v,b,W,ids,k=10):
    d,i=cKDTree(b[ids]).query(v,k); w=1/(d+.004)**2; w/=w.sum(1,keepdims=True); return (W[ids][i]*w[...,None]).sum(1)
def collar(b,Q,W,names,nk,chinz,ribs=54):
    from mathutils.bvhtree import BVHTree; T=BVHTree.FromPolygons(b.tolist(),Q.tolist()); m=ribs*4; th=np.arange(m)*2*np.pi/m; zs=np.linspace(nk[2]-.040,chinz-.004,18); sl=lambda z:b[(np.abs(b[:,2]-z)<.012)&(np.abs(b[:,0])<.05)&(W[:,names.index('Head')]<.9)]
    cy=np.array([(sl(z)[:,1].min()+sl(z)[:,1].max())/2 if len(sl(z)) else np.nan for z in zs]); cy=np.interp(zs,zs[~np.isnan(cy)],cy[~np.isnan(cy)]); cy=np.polyval(np.polyfit(zs,cy,1),zs); R=np.zeros((18,m))
    for j,z in enumerate(zs):
        for i,t in enumerate(th): h=T.ray_cast(Vector((0,cy[j],z)),Vector((math.sin(t),-math.cos(t),0))); R[j,i]=h[3] if h[0] is not None else np.nan
    R=np.where(np.isnan(R)|(R>.085),np.nanmedian(R),R); from scipy.ndimage import gaussian_filter; R=gaussian_filter(np.minimum(R,np.median(R,0)*1.25),(2,8),mode=('nearest','wrap')); rad=lambda z:np.array([np.interp(z,zs,R[:,i]) for i in range(m)]); cyz=lambda z:np.interp(z,zs,cy)
    # height above the base (0..1), distance off the neck in mm: up inside, over, down outside, tucked back
    H=chinz-.012-(nk[2]-.004); pr=[(-.16,9),(-.06,5),(.1,3),(.35,3),(.6,3.2),(.8,3.6),(.93,4.6),(1.,6.5),(1.03,9.),(1.0,11.5),(.93,13.),(.8,13.6),(.6,13.8),(.4,14.2),(.22,14.8),(.10,15.),(.055,14.2),(.05,12.5),(.08,11.)]; rows=[]
    for t,off in pr:
        z=nk[2]-.004+H*t; r=np.array([np.interp(z-np.cos(q)*(.034*(1-np.clip(t,0,1))),zs,R[:,i_]) for i_,q in enumerate(th)])+off*1e-3; rb=np.cos(np.arange(m)*2*np.pi/4)*.0007*(1 if off>4 else .4); tilt=-.10*np.cos(th)*(t*.055)   # sits a little lower under the chin
        rows.append(np.c_[np.sin(th)*(r+rb),cyz(z)-np.cos(th)*(r+rb),z-np.cos(th)*(.034*(1-np.clip(t,0,1))+.013*np.clip(t,0,1))+.004*np.sin(th*2+.6)*np.clip(t,0,1)*0])
    v,F=ringmesh(np.array(rows)); w=near_w(v,b,W,np.where((np.abs(b[:,2]-nk[2]-.03)<.09)&(np.abs(b[:,0])<.09))[0],24); u=np.tile(th/(2*np.pi),len(pr)); vv=np.repeat(np.cumsum([0]+[np.hypot((a[0]-c[0])*H,(a[1]-c[1])*1e-3) for a,c in zip(pr[1:],pr[:-1])]),m); return v,F,w,faceuv(u,vv,F,1.)
def seamcord(R,v,F,b,W):
    """the cast-on edge where the rolled neck joins the body of the knit: a thin cord that follows the join"""
    from mathutils.bvhtree import BVHTree; from scipy.ndimage import gaussian_filter1d as g1; T=BVHTree.FromPolygons(v.tolist(),F.tolist()); m=R.shape[1]; P=np.zeros((m,3))
    def side(p): h=T.find_nearest(Vector(p.tolist())); q,n=np.array(h[0]),np.array(h[1]); n=n if n@(q-np.array([0,0,q[2]-.12]))>0 else -n; return (p-q)@n,q,n
    for i in range(m):
        L_=R[9:17,i]; t=np.linspace(0,7,57); k=np.minimum(t.astype(int),6); f=(t-k)[:,None]; q=L_[k]*(1-f)+L_[k+1]*f; hit=[j for j in range(57) if side(q[j])[0]<.0005]; P[i]=q[hit[0] if hit else 54]
    P=np.stack([g1(P[:,a_],5,mode='wrap') for a_ in range(3)],1); c_=P.mean(0); e=np.roll(P,-1,0)-np.roll(P,1,0); e/=np.linalg.norm(e,axis=1,keepdims=True); o=P-c_; o[:,2]=0; o/=np.linalg.norm(o,axis=1,keepdims=True); o-=e*(o*e).sum(1,keepdims=True); o/=np.linalg.norm(o,axis=1,keepdims=True); u_=np.cross(e,o)
    M_=864; ii=np.arange(M_)/M_*m; k=ii.astype(int); f=(ii-k)[:,None]; mix=lambda a_:a_[k]*(1-f)+a_[(k+1)%m]*f; P,o,u_=mix(P),mix(o),mix(u_); q=np.arange(10)*2*np.pi/10; tw=np.arange(M_)*2*np.pi*108/M_
    rows=np.array([P+o*((np.cos(a_)*.0021*(1+.20*np.cos(tw+a_)))[:,None]+.0006)+u_*(np.sin(a_)*.0024*(1+.20*np.cos(tw+a_)))[:,None] for a_ in q]); V_,Fq=ringmesh(rows); Fq=np.r_[Fq,[[9*M_+i,9*M_+(i+1)%M_,(i+1)%M_,i] for i in range(M_)]]
    return V_,Fq,near_w(V_,b,W,np.where((np.abs(b[:,2]-c_[2])<.09)&(np.abs(b[:,0])<.10))[0],24),np.zeros((len(Fq),4,2))
P_toe=lambda J,x:J[JI['toes_'+x]][1]
def boots(b,Q,W,names,J):
    out=[]; feet=W[:,[i for i,x in enumerate(names) if 'Foot' in x or 'Toe' in x]].sum(1)
    parts=[[],[]]
    for sg,x in ((1,'l'),(-1,'r')):
        keep=(b[:,0]*sg>0)&(b[:,2]<.185); v,F,w,ids=cut(b,Q,W,keep); v=v.copy(); v[:,2]=np.maximum(v[:,2],.020)
        o=meshobj('foot',v,F); bpy.context.view_layer.objects.active=o; e=edges(F); 
        import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.holes_fill(bm,edges=[q for q in bm.edges if q.is_boundary],sides=0); bm.to_mesh(o.data); bm.free()
        for t,kw in (('REMESH',dict(mode='VOXEL',voxel_size=.005)),('DISPLACE',dict(strength=.013,mid_level=0)),('REMESH',dict(mode='VOXEL',voxel_size=.005)),('DISPLACE',dict(strength=-.0085,mid_level=0)),('SMOOTH',dict(factor=.5,iterations=14)),('REMESH',dict(mode='VOXEL',voxel_size=.0055)),('SMOOTH',dict(factor=.5,iterations=8))):
            m=o.modifiers.new(t,t); [setattr(m,k,q) for k,q in kw.items()]
        d=bpy.context.evaluated_depsgraph_get(); me=o.evaluated_get(d).to_mesh(); V=np.array([p.co[:] for p in me.vertices]); G=np.array([list(p.vertices) for p in me.polygons if len(p.vertices)==4]); bpy.data.objects.remove(o); V[:,2]=np.where(V[:,2]<.024,.018,V[:,2]); ty=P_toe(J,x); fw=np.clip((ty+.035-V[:,1])/.075,0,1); V[:,1]-=.016*fw**1.4; V[:,0]+=(np.median(V[V[:,1]<ty+.01][:,0])-V[:,0])*.16*fw**2; V[:,2]=np.where(V[:,2]>.024,.018+(V[:,2]-.018)*(1-.10*fw),V[:,2]); V[:,:2]=np.where((V[:,2]>.075)[:,None],(V[:,:2]-V[V[:,2]>.09][:,:2].mean(0))*np.interp(V[:,2],[.075,.10],[1,.80])[:,None]+V[V[:,2]>.09][:,:2].mean(0),V[:,:2]); k=(V[G][:,:,2]<.150).all(1); G=G[k]; u=np.unique(G); mp=-np.ones(len(V),int); mp[u]=np.arange(len(u)); V=V[u]; G=mp[G]
        # leather is pulled in over the instep, round at the toe
        wv=near_w(V,b,W,ids,16); parts[0].append((V,G,wv))
        from scipy.spatial import ConvexHull; pt=V[V[:,2]<.05][:,:2]; H=pt[ConvexHull(pt).vertices]; c=H.mean(0); L=np.r_[H,H[:1]]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))]; t=np.linspace(0,s[-1],97)[:-1]; ring=np.c_[np.interp(t,s,L[:,0]),np.interp(t,s,L[:,1])]
        from scipy.ndimage import gaussian_filter1d; ring=gaussian_filter1d(ring,2.5,axis=0,mode='wrap'); 
        if (ring[:,0]*np.roll(ring[:,1],-1)-ring[:,1]*np.roll(ring[:,0],-1)).sum()<0: ring=ring[::-1]
        ax=ring-c; ln=np.linalg.norm(ax,axis=1,keepdims=True); rows=[]
        for off,z in ((-.03,.0),(-.004,.0),(.0005,.0015),(.0025,.004),(.003,.012),(.003,.020),(.0015,.0235),(-.002,.0245),(-.008,.0245)): rows.append(np.c_[c+ax/ln*(ln+off),np.full(96,z)])
        V2,G2=ringmesh(np.array(rows)); parts[1].append((V2,G2,near_w(V2+[0,0,.02],b,W,ids,16)))
    r={}
    for nm,ps in zip(('boots','soles'),parts):
        n=0; v=[];F=[];w=[]
        for a in ps: v.append(a[0]); F.append(a[1]+n); w.append(a[2]); n+=len(a[0])
        v,F,w=map(np.concatenate,(v,F,w)); r[nm]=(v,F,w,np.stack([v[F][...,0]*8,v[F][...,1]*8],-1))
    return r
def go(n,to=None,only=False):
    s=reset(); s.gravity=(0,0,-9.8); arm,o,W,names,b,J,a,eyes,fl=make(n); Q=np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4).astype(int); I={x:i for i,x in enumerate(names)}; P=lambda x:J[JI[x]]; out={}
    hw=W[:,[i for x,i in I.items() if 'Hand' in x]].sum(1); aw=W[:,[i for x,i in I.items() if x[4:]in('Arm','ForeArm','ForeArmRoll') or x[5:]in('Arm','ForeArm','ForeArmRoll')]].sum(1); head=W[:,I['Head']]; feet=W[:,[i for x,i in I.items() if 'Foot' in x or 'Toe' in x]].sum(1); z=b[:,2]; nb_=normals(b,Q)
    # a smooth copy of the body to drape on: no navel, no toes, no small bumps
    A_=nbr(Q,len(b)); sb=b.copy()
    for _ in range(24): sb=sb+.6*((A_@sb)-sb)
    sb+= nb_*np.clip(((b-sb)*nb_).sum(1),0,.0022)[:,None]; tor=np.clip((.45-aw-hw)/.3,0,1)*np.clip((P('neck_01')[2]-.02-sb[:,2])/.05,0,1)*np.clip((sb[:,2]-P('thigh_l')[2]-.10)/.05,0,1)      # the trunk under a top is one calm form, nothing small shows through
    for _ in range(45):
        for lam in (.6,-.62): sb=sb+lam*((A_@sb)-sb)*tor[:,None]
    col=meshobj('body_c',sb,Q); cm=col.modifiers.new('c','COLLISION'); col.collision.thickness_outer=.002; col.collision.cloth_friction=8
    wr={x:P('hand_'+x) for x in 'lr'}; nk=P('neck_01'); hip=P('thigh_l')[2]; waist=hip+.13; print('hip',hip.round(3),'neck',nk.round(3),'waist',waist.round(3))
    # ---- sweater
    lim=np.ones(len(b),bool)
    for x in 'lr': d=P('hand_'+x)-P('forearm_'+x); l=np.linalg.norm(d); lim&=~(((b-P('forearm_'+x))@d/l>l*1.0)&(np.sign(b[:,0])==np.sign(P('hand_'+x)[0]))&(aw+hw>.5))
    legs=W[:,[i for x,i in I.items() if 'Leg' in x]].sum(1); keep=lim&(hw<.6)&(head<.35)&(z>waist-.075)&(z<nk[2]+.034-.034*np.clip((nk[1]+.0-b[:,1])/.05,-.3,1.)); v,F,w,ids=cut(b,Q,W,keep); import wardrobe; wardrobe.aw_v0=lambda w_:aw_(w_,names); v,F,w=wardrobe.evenout(v,F,w,aw_(w,names),nk[2]); v=v+normals(v,F)*.004; v,F,w=split(v,F,w); v,F,w=split(v,F,w) if len(v)<9000 else (v,F,w); N=nbr(F,len(v))
    ed=edges(F); arm_=np.clip(aw_(w,names)*1.3-.2,0,1); v-=normals(v,F)*(.0030*arm_)[:,None]; hemz=waist-.045; v=level(v,N,ed,(v[:,2]<waist-.03)&(aw_(w,names)<.3),lambda p:np.c_[p[:,:2],np.full(len(p),hemz)]); 
    for x in 'lr': h_=P('hand_'+x); d_=h_-P('forearm_'+x); d_/=np.linalg.norm(d_); v=level(v,N,ed,(np.linalg.norm(v-h_,axis=1)<.09),lambda p:p-((p-h_-d_*.004)@d_)[:,None]*d_)
    for _ in range(3): d=(N@v)-v; d[ed]=0; v=v+.5*d
    v+=normals(v,F)*.003; pin=np.zeros(len(v)); pin[ed]=1.; dk=cKDTree(v[ed]).query(v)[0]; pin=np.maximum(pin,np.clip(1-dk/.02,0,1)); up_=np.clip((v[:,2]-nk[2]+.03)/.05,0,1); pin=np.maximum(pin,up_)
    v=drape('sweater',v,F,col,pin,grow=.028,frames=26,stiff=12,bend=.35,mass=.3); from calmchest import calmfront; v=calmfront(v,aw_(w,names),waist-.022,nk[2]-.055); aw2=w[:,[i for x,i in I.items() if x.endswith(('LeftArm','RightArm','ForeArm','ForeArmRoll'))]].sum(1); u=np.zeros(len(v)); vv=v[:,2].copy(); cy=np.interp(v[:,2],[waist-.1,waist,1.2,nk[2]],[P('pelvis')[1]-.0,P('spine_03')[1]-.02,P('spine_05')[1]-.03,nk[1]]); x0,r0=.105,.062; ax_=np.abs(v[:,0]); fr=-(v[:,1]-cy); ph=np.arctan2(np.maximum(ax_-x0,0),fr); per=4*x0+2*np.pi*r0; u=np.where(ax_<x0,np.where(fr>0,ax_,2*x0+np.pi*r0-ax_),x0+r0*ph)*np.sign(v[:,0])/per; U=faceuv(u,vv,F,1.); fa=aw2[F].mean(1)
    for x,sg in (('l',1),('r',-1)): L,A,R,_=around(v,[P('upper_arm_'+x),P('forearm_'+x),P('hand_'+x)+(P('hand_'+x)-P('forearm_'+x))*.2]); k=(fa>.5)&(v[F].mean(1)[:,0]*sg>0); U2=faceuv(A/(2*np.pi),L,F,1.); U2[...,0]=U2[...,0]*.42; U[k]=U2[k]
    out['sweater']=(v,F,w,U)
    N=nbr(F,len(v)); snug(v,F,b,nb_,waist-.09,waist+.03,.0025); out['sweater']=(v,F,w,U)
    if only: return out
    bt=boots(b,Q,W,names,J); out.update(bt)
    for nm_ in ('boots','soles'): bo=meshobj('col_'+nm_,bt[nm_][0],bt[nm_][1]); bo.modifiers.new('c','COLLISION'); bo.collision.thickness_outer=.003; bo.collision.cloth_friction=14
    # ---- trousers: straight wool legs, high waist
    keep=(feet<.97)&(hw+aw<.05)&(z<waist+.012)&(z>.056); v,F,w,ids=cut(b,Q,W,keep); v=v+normals(v,F)*.005; v,F,w=split(v,F,w)
    for x,sg in (('l',1),('r',-1)):
        ax=[P('thigh_'+x),P('shin_'+x),P('foot_'+x)+[0,0,-.06]]; L,A,R,C=around(v,ax); k=(v[:,0]*sg>0)&(v[:,2]<hip-.06); zz=v[:,2]; kz=P('shin_'+x)[2]; want=np.interp(zz,[.03,kz-.16,kz,hip-.16,hip-.02],[.0605,.0615,.0665,.0,.0]); r=v-C; rr=np.linalg.norm(r,axis=1); hz=r*[1,1,0]; hr=np.linalg.norm(hz,axis=1); t=np.maximum(hr+.006,want*(1+.10*np.cos(2*np.arctan2(hz[:,1],hz[:,0]))*-1)); bl=np.clip((hip-.06-zz)/.12,0,1); v[k]=(C+hz/np.maximum(hr,1e-6)[:,None]*(hr*(1-bl)+t*bl)[:,None]+(v-C)*[0,0,1])[k]
    v,F,w=split(v,F,w); N=nbr(F,len(v)); ed=edges(F); fixed=np.zeros(len(v),bool); fixed[ed]=True
    v=level(v,N,ed,v[:,2]<.2,lambda p:np.c_[p[:,:2],np.full(len(p),.052)]); v=level(v,N,ed,v[:,2]>waist-.05,lambda p:np.c_[p[:,:2],np.full(len(p),waist+.012)]); cr=np.exp(-(v[:,0]/.05)**2)*np.clip(1-np.abs(v[:,2]-hip+.05)/.09,0,1)
    for i_ in range(70): d=(N@v)-v; d[fixed]=0; v=v+.5*d*(1. if i_<22 else cr[:,None])
    wn=np.clip(1-(waist+.012-v[:,2])/.02,0,1); hem=v[:,2]<v[:,2].min()+.006; kd=cKDTree(b); d,i=kd.query(v); ins=((v-b[i])*nb_[i]).sum(1); v+=nb_[i]*np.clip(.006-ins,0,.02)[:,None]*(d<.03)[:,None]
    v=drape('trousers',v,F,col,wn,grow=.024,frames=40,stiff=14,bend=.7,mass=.40)
    cr2=np.exp(-(v[:,0]/.045)**2)*np.clip(1-np.abs(v[:,2]-hip+.055)/.075,0,1)   # no lump where the legs meet
    for _ in range(60): d=(N@v)-v; v=v+.5*d*cr2[:,None]
    L=v[:,2]; u=np.zeros(len(v)); U=np.zeros((len(F),4,2))
    for x,sg in (('l',1),('r',-1)): _,A,R,_=around(v,[P('thigh_'+x)+[0,0,.3],P('shin_'+x),P('foot_'+x)]); k=v[F].mean(1)[:,0]*sg>0; U2=faceuv(A/(2*np.pi)*.5,L,F,.5); U[k]=U2[k]
    snug(v,F,b,nb_,waist-.10,waist+.02,.0058)
    # tailoring: where the seams, the pressed front crease, the fly and the pockets run (distance in mm at every point)
    from scipy.interpolate import interp1d; from scipy.ndimage import gaussian_filter1d as gg
    def line(sel,score,zs):
        P_=[]
        for zz_ in zs:
            k_=np.where(sel&(np.abs(v[:,2]-zz_)<.007))[0]
            if len(k_): t_=k_[np.argsort(-score[k_])[:5]]; P_.append(v[t_].mean(0))
        P_=np.array(P_); return np.c_[gg(P_[:,0],2.5),gg(P_[:,1],2.5),P_[:,2]]
    def dist(L_): L_=np.concatenate([np.linspace(a_,b_,14,endpoint=False) for a_,b_ in zip(L_[:-1],L_[1:])]); return cKDTree(L_).query(v)[0]
    seam=np.full(len(v),9.); cre=np.full(len(v),9.); hz_=v[:,2].min()+.006; Zs=np.arange(hz_,waist-.004,.012)
    for sg in (1,-1):
        me_=v[:,0]*sg>0; so_=line(me_,v[:,0]*sg,Zs); seam=np.minimum(seam,dist(so_)); ins=line(me_&(v[:,2]<hip-.09),-v[:,0]*sg,Zs[Zs<hip-.10]); seam=np.minimum(seam,dist(ins)); cr_=line(me_&(v[:,2]<hip-.03),-v[:,1]-1.2*np.abs(np.abs(v[:,0])-np.abs(np.interp(v[:,2],[P('foot_l')[2],P('shin_l')[2],hip],[abs(P('foot_l')[0]),abs(P('shin_l')[0]),abs(P('thigh_l')[0])]))),Zs[Zs<hip-.04]); cre=np.minimum(cre,dist(cr_))
        top=v[np.argmin(np.abs(v[:,2]-(waist-.036))+np.abs(np.arctan2(v[:,0]*sg,-(v[:,1]-P('pelvis')[1]))-.80)*.12+(~me_)*9)]; bot=so_[np.argmin(np.abs(so_[:,2]-(waist-.185)))]; mid_=[]
        for t_ in np.linspace(0,1,14): q_=top*(1-t_)+bot*t_; mid_.append(v[np.where(me_)[0][np.argmin(((v[me_]-q_)**2).sum(1))]])
        mid_=np.array(mid_); mid_=np.c_[gg(mid_[:,0],1.5),gg(mid_[:,1],1.5),gg(mid_[:,2],1.5)]; seam=np.minimum(seam,dist(mid_))
    ff=line((np.abs(v[:,0])<.012)&(v[:,1]<P('pelvis')[1]),-v[:,1],np.arange(hip-.055,waist-.004,.012)); seam=np.minimum(seam,dist(np.c_[ff[:,0]*0,ff[:,1:]])); j_=np.array([[.032*np.sin(t_*np.pi/2)**.8,0,hip-.045+.055*(1-np.cos(t_*np.pi/2))] for t_ in np.linspace(0,1,8)]+[[.032,0,z_] for z_ in np.arange(hip+.02,waist-.03,.012)]); j_=np.array([[q_[0],v[np.argmin(np.abs(v[:,0]-q_[0])+np.abs(v[:,2]-q_[2])+(v[:,1]>P('pelvis')[1])*9)][1],q_[2]] for q_ in j_]); fly=dist(j_)
    wb=np.abs(v[:,2]-(waist-.036)); N2=normals(v,F); v+=N2*(.0035*np.exp(-(cre/.006)**2)*np.clip((hip-.03-v[:,2])/.06,0,1)*np.clip((v[:,2]-hz_)/.05,.4,1))[:,None]; v-=N2*(.0012*np.exp(-(seam/.004)**2))[:,None]
    out['trousers']=(v,F,w,U); tail=np.stack([seam,cre,np.minimum(fly,wb)],1).astype(np.float32)
    th=np.arange(120)*2*np.pi/120; tz=waist-.016; T=v[np.abs(v[:,2]-tz)<.02]; cb=T.mean(0)*[0,1,0]; a_=np.arctan2(T[:,0]-cb[0],-(T[:,1]-cb[1])); r_=np.hypot(T[:,0]-cb[0],T[:,1]-cb[1]); rb=np.array([np.percentile(r_[np.abs((a_-t+np.pi)%(2*np.pi)-np.pi)<.12],72) for t in th]); from scipy.ndimage import gaussian_filter1d as g1; rb=g1(rb,3,mode='wrap')
    rows=[np.c_[np.sin(th)*(rb+o_),cb[1]-np.cos(th)*(rb+o_),np.full(120,tz+h_)] for h_,o_ in ((-.0135,.000),(-.0140,.0028),(-.0125,.0040),(0,.0043),(.0125,.0040),(.0140,.0028),(.0135,.000))]; bv,bF=ringmesh(np.array(rows)); bw=near_w(bv,b,W,np.where((np.abs(b[:,2]-waist)<.06)&(np.abs(b[:,0])<.2))[0],24); uu=np.tile(th/(2*np.pi),7); out['belt']=(bv,bF,bw,faceuv(uu,bv[:,2],bF,1.))
    fx,fy=np.sin(0)*rb[0],cb[1]-rb[0]-.0052; ring=[]   # a plain rectangular buckle
    for i in range(48): t=i/48*2*np.pi; k=.30; ring.append([.0175*np.sign(np.cos(t))*abs(np.cos(t))**k,0,.0185*np.sign(np.sin(t))*abs(np.sin(t))**k])
    ring=np.array(ring); q=np.arange(8)*2*np.pi/8; out_=ring/np.linalg.norm(ring,axis=1,keepdims=True); R_=np.array([ring+out_*np.cos(p)*.0017+np.array([0,-1,0])*np.sin(p)*.0015 for p in q]+[ring+out_*.0017])+[0,fy,tz]; kv,kF=ringmesh(R_[:8]); kF=np.r_[kF,[[7*48+i,7*48+(i+1)%48,(i+1)%48,i] for i in range(48)]]; pin=np.array([[x_,0,z_] for x_ in (-.0165,.0165) for z_ in (-.0011,.0011)])+[0,fy-.0015,tz]; kF=np.r_[kF,[[len(kv),len(kv)+1,len(kv)+3,len(kv)+2]]]; kv=np.r_[kv,pin]; out['buckle']=(kv,kF,near_w(kv,b,W,np.where((np.abs(b[:,2]-waist)<.05)&(np.abs(b[:,0])<.05)&(b[:,1]<0))[0],24),np.zeros((len(kF),4,2)))
    out['collar']=collar(b,Q,W,names,nk,b[S['keep'][S['li'][18]]][2])
    out['seam']=seamcord(out['collar'][0].reshape(-1,216,3),*out['sweater'][:2],b,W)
    np.savez_compressed(f'{WORK}/rig/{n}_clothes.npz',trousers_tail=tail,**{f'{k}_{t}':x.astype(np.float32) if t!='F' else x.astype(np.int32) for k,g in out.items() for t,x in zip('vFwU',g)}); return out
if __name__=='__main__': go(sys.argv[1])
