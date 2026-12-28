"""Her real face as a wall for the net: for every frame the front of the face as a height map in the head's own space, lips closed over so the net never falls into the mouth."""
import numpy as np, os
from scipy.ndimage import grey_closing, gaussian_filter
X0,Z0,D,NX,NZ=-.064,1.425,.001,129,150
F=__import__('os').environ.get('NOSE','.')+'/cache/face_basis2.npz'
def base():
    if not os.path.exists(F):
        import bpy
        with bpy.data.libraries.load(__import__('os').environ.get('NOSE','.')+'/data/cast2/maya.blend') as (a,b): b.objects=['maya_body']
        o=b.objects[0]; me=o.data; n=len(me.vertices); g=lambda k:np.array([x.co for x in k.data],'f'); K=me.shape_keys.key_blocks; B=g(K[0]); me.calc_loop_triangles(); T=np.array([t.vertices[:] for t in me.loop_triangles])
        near=lambda V:(np.abs(V[:,0])<.07)&(V[:,1]<-.02)&(V[:,2]>1.40)&(V[:,2]<1.60); k=near(B); T=T[k[T].all(1)]; u,ix=np.unique(T,return_inverse=True); T=ix.reshape(-1,3); names=[]; Ds=[]
        for q in list(K)[1:]:
            d=g(q)[u]-B[u]
            if np.abs(d).max()>2e-4: names.append(q.name); Ds.append(d)
        np.savez(F,B=B[u],T=T,names=np.array(names),D=np.array(Ds,'f')); bpy.data.objects.remove(o)
    return np.load(F)
def fields(V,n):
    """V: shape name -> value per frame. gives H (frames, NX, NZ) = the smallest y (front) at x,z"""
    d=base(); B,T,D_=d['B'],d['T'],d['D']; A=np.array([np.broadcast_to(np.asarray(V.get(str(k),0.),float),(n,)) for k in d['names']]).T
    w=np.array([(i/6,j/6,1-i/6-j/6) for i in range(7) for j in range(7-i)]); H=np.empty((n,NX,NZ),'f')
    for f in range(n):
        P=B+np.tensordot(A[f],D_,1); S=(P[T][:,None]*w[None,:,:,None]).sum(2).reshape(-1,3); i=np.rint((S[:,0]-X0)/D).astype(int); j=np.rint((S[:,2]-Z0)/D).astype(int); ok=(i>=0)&(i<NX)&(j>=0)&(j<NZ); h=np.full((NX,NZ),0.); np.minimum.at(h,(i[ok],j[ok]),S[ok,1]); g=grey_closing(-h,size=(13,27)); H[f]=-gaussian_filter(np.maximum(g,-h),1.6)
    return H
def push(P,h,gap=.0045,depth=.045):
    """P in the head's space -> how far each point must move to stand clear of the face"""
    x=(P[:,0]-X0)/D; z=(P[:,2]-Z0)/D; ok=(x>1)&(x<NX-3)&(z>1)&(z<NZ-3)&(P[:,1]>-.16)&(P[:,1]<-.03); out=np.zeros_like(P); k=np.where(ok)[0]
    if not len(k): return out,k
    i=x[k].astype(int); j=z[k].astype(int); u=x[k]-i; v=z[k]-j; q=lambda a,b:h[i+a,j+b]; y=q(0,0)*(1-u)*(1-v)+q(1,0)*u*(1-v)+q(0,1)*(1-u)*v+q(1,1)*u*v; gx=(q(2,0)-q(-1,0))/(3*D); gz=(q(0,2)-q(0,-1))/(3*D); m=np.sqrt(1+gx*gx+gz*gz); d=(P[k,1]-y)/m+gap; hit=(d>0)&(d<depth)&(y<-.045); s=k[hit]; m=m[hit]; d=np.minimum(d[hit],.02); out[s,0]=gx[hit]*d/m; out[s,1]=-d/m; out[s,2]=gz[hit]*d/m; return out,s
