"""Elastic net for the chair back: builds a hexagonal net inside an outline, solves it as threads under tension
(implicit, projective dynamics) and turns it into a watertight thread mesh. No Blender needed here except write_pc2 users."""
import numpy as np, struct
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

class Net:
    def __init__(s,surf,outline_sd,cell=.011,hook=(0,1.02),rw=.00095,rn=.0007,fillet=.0026,ts=(.2,.5,.8),P=4,bounds=(-.3,.3,.5,1.2)):
        s.rw,s.rn,s.fil,s.ts,s.P=rw,rn,fillet,np.array(ts),P
        a=cell/np.sqrt(3); s.a=a; ids={}; nodes=[]; cells=[]
        def nid(x,z):
            k=(round(x/(a/2)),round(z/(cell/2)))
            if k not in ids: ids[k]=len(nodes); nodes.append((x,z))
            return ids[k]
        # line the grid up so the hook point is the middle of the TOP thread of a cell
        x0,z0=hook[0],hook[1]-cell/2
        for i in range(int((bounds[0]-x0)/(1.5*a))-1,int((bounds[1]-x0)/(1.5*a))+2):
            for j in range(int((bounds[2]-z0)/cell)-1,int((bounds[3]-z0)/cell)+2):
                cx=x0+1.5*a*i; cz=z0+cell*(j+.5*(i%2)); q=[(cx+a*np.cos(t),cz+a*np.sin(t)) for t in np.radians([0,60,120,180,240,300])]
                if min(outline_sd(np.array(q)))<-.0095: cells.append([nid(*p) for p in q])
        s.X2=np.array(nodes); s.cells=np.array(cells); s.X0=surf(s.X2); N=len(nodes)
        # seen from +Y (outer side), x runs right-to-left; cells are ccw seen from -Y
        A=s.cells; B=np.roll(A,-1,1); lo=np.minimum(A,B); hi=np.maximum(A,B)
        uq,inv=np.unique(np.stack([lo.ravel(),hi.ravel()],1),axis=0,return_inverse=True)
        s.E=uq; s.ce=inv.reshape(A.shape); s.cflip=A>B
        s.L=np.linalg.norm(s.X0[uq[:,1]]-s.X0[uq[:,0]],axis=1)
        sd=outline_sd(s.X2); s.pin=sd>-.0045; s.sd=sd
        mid=(s.X2[uq[:,0]]+s.X2[uq[:,1]])/2; s.he=int(np.argmin(np.hypot(mid[:,0]-hook[0],mid[:,1]-hook[1])))
        # split the hooked thread so it can bend round the ring
        s.N=N; s.M=N; i,j=uq[s.he]; s.rest=np.vstack([s.X0,(s.X0[i]+s.X0[j])/2]); s.pin=np.append(s.pin,False)
        keep=np.arange(len(uq))!=s.he; s.S=np.vstack([uq[keep],[[i,N],[N,j]]]); s.SL=np.linalg.norm(s.rest[s.S[:,1]]-s.rest[s.S[:,0]],axis=1)
        s._topo()
    # ---- solver: threads that slacken in compression, stretch, then lock up (so a pull drags the cells around it)
    def setup(s,h=1/120,k=1.,bend=.7,lock=1.30,stiff=9.,mass=6e-6,damp=1e-5):
        s.h,s.lock,s.stiff=h,lock,stiff; S=s.S; n=len(s.rest); s.w=s.a/s.SL; s.m_=mass/(h*h); s.c_=damp/h
        L=s._lap(s.w); s.K0=(k*L+bend*(L@L)/3).tocsc(); s.f0=s.K0@s.rest; s.q=np.zeros(len(S))
    def _q(s,X):
        l=np.linalg.norm(X[s.S[:,1]]-X[s.S[:,0]],axis=1)/s.SL; return s.w*s.stiff*np.maximum(l-s.lock,0)/np.maximum(l,.2)
    def _lap(s,q):
        S=s.S; n=len(s.rest); return coo_matrix((np.r_[q,q,-q,-q],(np.r_[S[:,0],S[:,1],S[:,0],S[:,1]],np.r_[S[:,0],S[:,1],S[:,1],S[:,0]])),shape=(n,n)).tocsc()
    def step(s,X,V,hook,collide=None,iters=4,static=False,contact=None):
        m,c=(1e-5,0) if static else (s.m_,s.c_); Y=X if static else X+s.h*V; b0=m*Y+c*X+s.f0; Z=X.copy(); q=s.q
        fx=s.pin.copy()
        if hook is not None: Z[s.M]=hook; fx[s.M]=True
        held=set()
        for k in range(iters):
            q=(q+s._q(Z))*.5
            f2=fx.copy(); 
            if held: f2[list(held)]=True
            fr=np.where(~f2)[0]; fi=np.where(f2)[0]; A=s.K0+s._lap(q)+diags(np.full(len(X),m+c)); A=A.tocsr()[fr]
            Z[fr]=splu(A[:,fr].tocsc(),permc_spec='MMD_AT_PLUS_A',options=dict(SymmetricMode=True)).solve(b0[fr]-A[:,fi]@Z[fi])
            if collide is not None:
                Z,h=collide(Z); held={int(i) for i in h}|(held if k<iters-1 else set())
        s.q=q; return Z,(Z-X)/s.h
    def settle(s,hook,collide=None,n=24,X=None):
        X=s.rest.copy() if X is None else X; V=np.zeros_like(X); s0=X[s.M].copy(); s.q=s._q(X)
        for i in range(n): X,V=s.step(X,V,s0+(hook-s0)*min(1,(i+1)/(n*.6)),collide,2,True)
        return X
    # ---- thread mesh
    def _topo(s):
        nc=len(s.cells); K=len(s.ts); R=6*(K+1); P=s.P; N=s.N; ne=len(s.E); s.K=K; s.R=R
        # ridge ids: nodes front/back, edges front/back ; hole ids
        nf=np.arange(N); nb=nf+N; ef=2*N+np.arange(ne*K).reshape(ne,K); eb=ef+ne*K; s.nr=2*N+2*ne*K
        s.nv=s.nr+nc*R*(P-1)
        T=np.zeros((nc,R,P+1),int); 
        for q in range(6):
            r=q*(K+1); T[:,r,0]=nf[s.cells[:,q]]; T[:,r,P]=nb[s.cells[:,q]]
            fl=s.cflip[:,q]; e=s.ce[:,q]
            for k in range(K):
                kk=np.where(fl,K-1-k,k); T[:,r+1+k,0]=ef[e,kk]; T[:,r+1+k,P]=eb[e,kk]
        T[:,:,1:P]=s.nr+np.arange(nc*R*(P-1)).reshape(nc,R,P-1)
        A=T; B=np.roll(T,-1,1); s.F=np.stack([A[:,:,:-1],A[:,:,1:],B[:,:,1:],B[:,:,:-1]],-1).reshape(-1,4)
        # uv: along the thread in mm, around the thread 0..1
        u=np.zeros((nc,R+1)); tt=np.r_[0,s.ts]; 
        for q in range(6):
            fl=s.cflip[:,q]; l=s.a*1000; j=s.ce[:,q]*3.7
            for k,t in enumerate(tt): u[:,q*(K+1)+k]=j+np.where(fl,(1-t),t)*l
        ua=u[:,:R]; ub=np.empty_like(ua)
        for q in range(6):
            fl=s.cflip[:,q]; j=s.ce[:,q]*3.7
            for k in range(K+1):
                t=1. if k==K else s.ts[k]; ub[:,q*(K+1)+k]=j+np.where(fl,1-t,t)*s.a*1000
        side=np.repeat(s.cflip,K+1,1); v=np.linspace(0,.5,P+1); va=np.where(side[:,:,None],-v,v)
        UV=np.empty((nc,R,P,4,2)); UV[...,0,0]=UV[...,1,0]=ua[:,:,None]; UV[...,2,0]=UV[...,3,0]=ub[:,:,None]
        UV[...,0,1]=UV[...,3,1]=va[:,:,:-1]; UV[...,1,1]=UV[...,2,1]=va[:,:,1:]; s.UV=UV.reshape(-1,2)
    def expand(s,X):
        N=s.N; K=s.K; C=s.cells; nc=len(C); Q=X[:N]; M=X[s.M]
        # node normals from cell normals
        cn=np.zeros((nc,3)); p=Q[C]; 
        for q in range(6): cn+=np.cross(p[:,q],p[:,(q+1)%6])
        nn=np.zeros((N,3)); 
        for q in range(6): np.add.at(nn,C[:,q],cn)
        nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
        a,b=s.E[:,0],s.E[:,1]; ts=s.ts[None,:,None]; ec=Q[a][:,None]*(1-ts)+Q[b][:,None]*ts
        en=nn[a][:,None]*(1-ts)+nn[b][:,None]*ts; en/=np.linalg.norm(en,axis=2,keepdims=True)
        l=np.linalg.norm(Q[b]-Q[a],axis=1); 
        # the hooked thread bends through the ring; soft corner
        t=s.ts; q0,q1=Q[a[s.he]],Q[b[s.he]]; g=np.where(t[:,None]<.5,q0+(M-q0)*np.minimum(1,t[:,None]*2),q1+(M-q1)*np.minimum(1,(1-t[:,None])*2)); ec[s.he]=g
        l[s.he]=np.linalg.norm(M-q0)+np.linalg.norm(M-q1)
        thin=np.clip((l/s.L)**-.5,.6,1.05); nt=np.zeros(N); cnt=np.zeros(N)
        for v in (a,b): np.add.at(nt,v,thin); np.add.at(cnt,v,1)
        nt/=np.maximum(cnt,1); V=np.empty((s.nv,3)); 
        V[:N]=Q+nn*(s.rn*nt)[:,None]; V[N:2*N]=Q-nn*(s.rn*nt)[:,None]
        ne=len(s.E); V[2*N:2*N+ne*K]=(ec+en*(s.rn*thin)[:,None,None]).reshape(-1,3); V[2*N+ne*K:s.nr]=(ec-en*(s.rn*thin)[:,None,None]).reshape(-1,3)
        # hole walls
        cc=np.empty((nc,s.R,3)); cN=np.empty_like(cc); th=np.empty((nc,s.R))
        for q in range(6):
            r=q*(K+1); cc[:,r]=Q[C[:,q]]; cN[:,r]=nn[C[:,q]]; th[:,r]=nt[C[:,q]]; e=s.ce[:,q]; fl=s.cflip[:,q]
            for k in range(K): kk=np.where(fl,K-1-k,k); cc[:,r+1+k]=ec[e,kk]; cN[:,r+1+k]=en[e,kk]; th[:,r+1+k]=thin[e]
        d1=np.roll(cc,-1,1)-cc; d1/=np.maximum(np.linalg.norm(d1,axis=2,keepdims=True),1e-12); d0=np.roll(d1,1,1)
        i0=np.cross(cN,d0); i1=np.cross(cN,d1); m=i0+i1; m/=np.maximum(np.linalg.norm(m,axis=2,keepdims=True),1e-9)
        cosh=np.clip((m*i1).sum(2),.62,1); tl=.577*s.fil; dist=np.minimum(np.r_[0,s.ts],1-np.r_[0,s.ts])*s.a; dist[0]=0
        ex=np.where(dist<tl,s.fil-np.sqrt(np.maximum(s.fil**2-(tl-dist)**2,0)),0); ex=np.tile(ex,6)[None,:]
        w=(s.rw*th+ex*np.minimum(th,1))/cosh
        out=[]
        for j in range(1,s.P):
            an=np.pi*j/s.P; out.append(cc+cN*(s.rn*th*np.cos(an))[...,None]+m*(w*np.sin(an)**.8)[...,None])
        V[s.nr:]=np.stack(out,2).reshape(-1,3); return V

def write_pc2(path,frames,n,start):
    """frames: iterable of (n,3) float arrays"""
    with open(path,'wb') as f:
        f.write(struct.pack('<12siiffi',b'POINTCACHE2\0',1,n,start,1.,0)); c=0
        for V in frames: f.write(np.asarray(V,'<f4').tobytes()); c+=1
        f.seek(28); f.write(struct.pack('<i',c))
    return c
