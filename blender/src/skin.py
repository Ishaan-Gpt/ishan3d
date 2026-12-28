"""Skin painted from settings, no pictures. Colour comes from two pigments (melanin, blood) through the light absorption of real skin;
pores, fine lines, lip creases, oil and freckles are laid out by where a point lies on the average head, so any face gets them in the right place."""
from where import WORK,SRC
import numpy as np, json, sys
from scipy.ndimage import gaussian_filter, map_coordinates, zoom
W=4096; S=np.load(WORK+'/mh/space.npz',allow_pickle=True)
LAM=np.arange(400,701,10.)
HBO2=np.array([266232,466840,480360,246072,102580,62816,44480,33209,26629,23684,20932,20035,24202,39956.8,53236,43016,32613,44496,50104,14400.8,3200,1506,942,610,442,368,319.6,294,277.6,276,290.])
HB=np.array([223296,303956,407560,528600,413280,103292,23388.8,16156,14550,16684,20862,25773.6,31589.6,39036.4,46592,53412,53788,45072,37020,28324.4,14677.2,9443.6,6509.6,5148.8,4345.2,3750.1,3226.6,2795.1,2407.9,2052,1794.3])
def cmf():
    g=lambda x,a,m,s1,s2:a*np.exp(-.5*((x-m)/np.where(x<m,s1,s2))**2); l=LAM
    X=g(l,1.056,599.8,37.9,31)+g(l,.362,442,16,26.7)+g(l,-.065,501.1,20.4,26.2); Y=g(l,.821,568.8,46.9,40.5)+g(l,.286,530.9,16.3,31.1); Z=g(l,1.217,437,11.8,36)+g(l,.681,459,26,13.8)
    M=np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.2040,1.0570]]); return M@np.stack([X,Y,Z])
CM=cmf(); WHITE=CM.sum(1)
def reflect(mel,blood,oxy=.75,pheo=.35,bili=0.,depth=1.):
    """mel: share of melanosomes in the outer skin (0.01 pale .. 0.4 very dark). blood: share of blood below (0.002 .. 0.1)."""
    mel,blood,oxy=[np.asarray(a,float)[...,None] for a in np.broadcast_arrays(mel,blood,oxy)]; l=LAM
    base=.244+85.3*np.exp(-(l-154)/66.2); eu=6.6e11*l**-3.33; ph=2.9e15*l**-4.75
    ep=mel*((1-pheo)*eu+pheo*ph)+(1-mel)*base; T=np.exp(-ep*.0060*depth*1.9)
    hb=2.303*150/64500*(oxy*HBO2+(1-oxy)*HB); car=bili*60*np.exp(-.5*((l-460)/28)**2); de=blood*hb+(1-blood)*base*.35+car; sc=14.74*l**-.22+2.2e11*l**-4*1.; sc=sc*10*.28
    al=sc/(sc+de); k=np.sqrt(3*(1-al)); Rd=al/2*(1+np.exp(-4/3*3.0*k))*np.exp(-k); R=.03+T*Rd*1.02
    return np.clip((R@CM.T)/WHITE,0,1)
class Lut:
    def __init__(s,pheo=.35,bili=0.,oxy=.75,dull=0.):
        s.m=np.linspace(0,1,64)**2*.55; s.b=np.linspace(0,1,64)**2*.22; g=np.meshgrid(s.m,s.b,indexing='ij'); s.t=reflect(*g,oxy,pheo,bili); s.t=(s.t*(1-dull)+(s.t@np.array([.2126,.7152,.0722]))[...,None]*dull).astype(np.float32)
    def __call__(s,m,b):
        x=np.sqrt(np.clip(m,0,.549)/.55)*63; y=np.sqrt(np.clip(b,0,.219)/.22)*63; c=np.stack([x.ravel(),y.ravel()]); return np.stack([map_coordinates(s.t[...,k],c,order=1) for k in range(3)],-1).reshape(*x.shape,3)
def subdiv_attr(q,attrs,n=1): return q,attrs
def raster(uv,tri,at,w):
    """fill a picture of size w with per-vertex values, triangle by triangle"""
    out=np.full((w,w,at.shape[1]),np.nan,np.float32); P=np.stack([uv[...,0]*w-.5,(1-uv[...,1])*w-.5],-1)
    for t in range(len(tri)):
        p=P[t]; x0,y0=np.floor(p.min(0)).astype(int); x1,y1=np.ceil(p.max(0)).astype(int); x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,w-1),min(y1,w-1)
        if x1<x0 or y1<y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); d=(p[1,1]-p[2,1])*(p[0,0]-p[2,0])+(p[2,0]-p[1,0])*(p[0,1]-p[2,1])
        if abs(d)<1e-9: continue
        a=((p[1,1]-p[2,1])*(X-p[2,0])+(p[2,0]-p[1,0])*(Y-p[2,1]))/d; b=((p[2,1]-p[0,1])*(X-p[2,0])+(p[0,0]-p[2,0])*(Y-p[2,1]))/d; c=1-a-b; m=(a>=-.02)&(b>=-.02)&(c>=-.02)
        if m.any(): out[Y[m],X[m]]=(a[m][:,None]*at[tri[t,0]]+b[m][:,None]*at[tri[t,1]]+c[m][:,None]*at[tri[t,2]])
    return out
def fill(a):
    m=np.isnan(a[...,0]); b=np.where(m[...,None],0,a); w=(~m).astype(np.float32); o=b.copy()
    for s in (1,2,4,8,16,32,64):
        g=np.stack([gaussian_filter(b[...,k],s) for k in range(a.shape[2])],-1); gw=gaussian_filter(w,s); ok=m&(gw>1e-3); o[ok]=(g/np.maximum(gw,1e-6)[...,None])[ok]; m=m&~ok
    return o
def atlas():
    """per tile: average-head position (m), normal and the body's masks, as small pictures"""
    from meshes import ict; from scipy.spatial import cKDTree
    iv,f,vt,ft=ict(); f,ft=f[:11144],ft[:11144]; vis=S['vis']>.2; nbk=S['keep']; m1=np.fromfile(WORK+'/mh/arr_m1.Uint8Array',np.uint8).reshape(-1,4)[nbk]/255.; m2=np.fromfile(WORK+'/mh/arr_m2.Uint8Array',np.uint8).reshape(-1,4)[nbk]/255.
    mk=np.c_[m1,m2]; kt=cKDTree(S['mean'][vis]); d,i=kt.query(iv[:11248],5); w=1/(d+2e-4)**2; w/=w.sum(1,keepdims=True); M_=(mk[vis][i]*w[...,None]).sum(1)
    tr=[];tu=[];tl=[]
    for F,T in zip(f,ft):
        for k in ((0,1,2),(0,2,3))[:len(F)-2]: tr.append([F[x] for x in k]); u=vt[[T[x] for x in k]]; tl.append(int(u[:,0].mean()>1)); tu.append(u-[tl[-1],0])
    tr,tu,tl=np.array(tr),np.array(tu),np.array(tl); n=np.zeros_like(iv); a=np.cross(iv[tr[:,1]]-iv[tr[:,0]],iv[tr[:,2]]-iv[tr[:,0]]); [np.add.at(n,tr[:,k],a) for k in range(3)]; n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    at=np.zeros((len(iv),14),np.float32); at[:,:3]=iv; at[:,3:6]=n; at[:11248,6:]=M_; out=[]
    for t in (0,1): r=raster(tu[tl==t],tr[tl==t],at,1024); out.append(fill(r).astype(np.float32))
    np.savez_compressed(WORK+'/mh/atlas.npz',a0=out[0],a1=out[1]); return out
import numba as nb
@nb.njit(parallel=True,fastmath=True,cache=True)
def _vn(p,t,o0,o1,o2,f):
    n=p.shape[0]; out=np.empty(n,np.float32)
    for i in nb.prange(n):
        x=p[i,0]*f+o0; y=p[i,1]*f+o1; z=p[i,2]*f+o2; xi=int(np.floor(x)); yi=int(np.floor(y)); zi=int(np.floor(z)); u=x-xi; v=y-yi; w=z-zi
        u=u*u*u*(u*(u*6-15)+10); v=v*v*v*(v*(v*6-15)+10); w=w*w*w*(w*(w*6-15)+10); a=xi&63; b=yi&63; c=zi&63; a1=(a+1)&63; b1=(b+1)&63; c1=(c+1)&63
        k00=t[a,b,c]*(1-u)+t[a1,b,c]*u; k10=t[a,b1,c]*(1-u)+t[a1,b1,c]*u; k01=t[a,b,c1]*(1-u)+t[a1,b,c1]*u; k11=t[a,b1,c1]*(1-u)+t[a1,b1,c1]*u
        out[i]=(k00*(1-v)+k10*v)*(1-w)+(k01*(1-v)+k11*v)*w
    return out
def vnoise(p,f,seed,oct=1,gain=.5):
    """smooth 3D noise, about -1..1"""
    rng=np.random.default_rng(seed); q=np.ascontiguousarray(p,np.float32).reshape(-1,3); o=np.zeros(len(q),np.float32); amp=1.; tot=0
    for k in range(oct):
        t=rng.uniform(-1,1,(64,64,64)).astype(np.float32); s_=rng.uniform(0,64,3); o+=amp*_vn(q,t,s_[0],s_[1],s_[2],float(f*2**k)); tot+=amp; amp*=gain
    return (o/tot*1.4).reshape(p.shape[:-1])
@nb.njit(parallel=True,fastmath=True,cache=True)
def _wo(w,cell,J,R):
    n=J.shape[0]; f1=np.empty((w,w),np.float32); f2=np.empty((w,w),np.float32); idd=np.empty((w,w),np.float32)
    for y in nb.prange(w):
        for x in range(w):
            gx=x/cell; gy=y/cell; ix=int(gx); iy=int(gy); a=1e9; b=1e9; r=0.
            for dy in range(-1,2):
                for dx in range(-1,2):
                    cx=min(max(ix+dx,0),n-1); cy=min(max(iy+dy,0),n-1); d=(cx+J[cy,cx,0]-gx)**2+(cy+J[cy,cx,1]-gy)**2
                    if d<a: b=a; a=d; r=R[cy,cx]
                    elif d<b: b=d
            f1[y,x]=np.sqrt(a)*cell; f2[y,x]=np.sqrt(b)*cell; idd[y,x]=r
    return f1,f2,idd
def worley(w,cell,seed,jit=.9):
    rng=np.random.default_rng(seed); n=int(w/cell)+3; return _wo(w,float(cell),rng.uniform(.5-jit/2,.5+jit/2,(n,n,2)).astype(np.float32),rng.uniform(0,1,(n,n)).astype(np.float32))
def up(a,w): 
    k=w/a.shape[0]; return zoom(a,(k,k)+((1,) if a.ndim==3 else ()),order=1,grid_mode=True,mode='nearest') if k!=1 else a
sm=lambda x,a,b:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
def lipmask(P):
    """the red of the lips: a smooth outline through the lip points of the average head"""
    from meshes import ict; from scipy.interpolate import splprep,splev; from PIL import Image,ImageDraw; iv=ict()[0]; id_=[5708,5695,2081,0,4275,6200,6213,6346,6461,5518,5957,5841]; c=iv[id_][:,[0,2]].copy(); c[:,1]+=np.array([0,-.0004,.0006,-.0008,.0006,-.0004,0,0,0,0,0,0]) if len(c)==12 else 0
    cen=c.mean(0); a=c.copy(); cr=[0,6]; tck,_=splprep([np.r_[a[:7,0]],np.r_[a[:7,1]]],s=0,k=3); t1=np.array(splev(np.linspace(0,1,120),tck)).T; b=np.r_[a[6:],a[:1]]; tck,_=splprep([b[:,0],b[:,1]],s=0,k=3); t2=np.array(splev(np.linspace(0,1,120),tck)).T; poly=np.r_[t1,t2]; r=20000.; n=1300
    im=Image.new('L',(n,n),0); ImageDraw.Draw(im).polygon([((x-cen[0])*r+n/2,(z-cen[1])*r+n/2) for x,z in poly],fill=255); g=gaussian_filter(np.asarray(im,np.float32)/255,25)
    m=map_coordinates(g,[((P[...,2]-cen[1])*r+n/2).ravel(),((P[...,0]-cen[0])*r+n/2).ravel()],order=1,mode='constant').reshape(P.shape[:2]); m=m*(1-.5*sm(np.abs(P[...,0]),.0155,.0250)); return np.where(P[...,1]<-.06,m,0).astype(np.float32)
BROW=None
def browline():
    """centre line of each brow on the average head: 10 points, right outer to left outer"""
    from meshes import ict; iv=ict()[0]; pts=iv[[268,493,1914,2044,1401,3615,4240,4114,2734,2509]] if False else iv[PIE[17:27]]; dz=np.array([-.0044,-.0056,-.0071,-.0084,-.0092]); pts=pts.copy(); pts[:5,2]+=dz; pts[5:,2]+=dz[::-1]; return pts
PIE=[1225,1888,1052,367,1719,1722,2199,1447,966,3661,4390,3927,3924,2608,3272,4088,3443,268,493,1914,2044,1401,3615,4240,4114,2734,2509]
HW=([0,.10,.30,.60,.82,1],[2.9,3.8,3.8,3.2,2.3,1.5])
def polydist(P,L,n=200):
    """distance to a line and where along it, for a picture of points"""
    from scipy.spatial import cKDTree; from scipy.interpolate import CubicSpline; c=CubicSpline(np.linspace(0,1,len(L)),L)(np.linspace(0,1,n)); d,i=cKDTree(c).query(P.reshape(-1,3)); return d.reshape(P.shape[:2]).astype(np.float32),(i/(n-1)).reshape(P.shape[:2]).astype(np.float32)
def lashline(P):
    """distance to the upper and lower lash roots"""
    from meshes import ict; from scipy.spatial import cKDTree; iv,f,vt,ft=ict(); R=[[],[]]
    for e in range(2):
        c=np.array([0,-.079,.0345]) if False else (iv[21451:22221].min(0)+iv[21451:22221].max(0))/2 if e==0 else (iv[23021:23791].min(0)+iv[23021:23791].max(0))/2; c[2]=.0345
        for k in range(6):
            fs=25304+540*e+90*k; m={}
            for A,B in zip(f[fs:fs+90],ft[fs:fs+90]):
                for i,j in zip(A,B): m[i]=vt[j]
            ids=np.array(sorted(m)); v_=np.array([m[i][1] for i in ids]); a,b=iv[ids[v_<v_.min()+.001]],iv[ids[v_>v_.max()-.001]]; root,tipp=(a,b) if np.linalg.norm(a-c,axis=1).mean()<np.linalg.norm(b-c,axis=1).mean() else (b,a); root=root[np.argsort(root[:,0])]; t=np.linspace(0,len(root)-1,160); i=np.minimum(t.astype(int),len(root)-2); root=root[i]*(1-(t-i))[:,None]+root[i+1]*(t-i)[:,None]; R[0 if root[:,2].mean()>c[2] else 1].append(root)
    o=[]
    for r in R: r=np.concatenate(r); d,i=cKDTree(r).query(P.reshape(-1,3)); o+=[d.reshape(P.shape[:2]).astype(np.float32),(P[...,2]-r[i,2].reshape(P.shape[:2])).astype(np.float32)]
    return o
def scalpmask(P,his):
    ax=np.abs(P[...,0]); line=np.interp(ax,[0,.006,.014,.022,.030,.038,.046,.054,.061,.067,.073],[.0930,.0936,.0938,.0922,.0890,.0840,.0772,.0680,.0565,.043,.026]); f=np.clip((P[...,2]-line)/.014+.34,0,1); w=sm(P[...,1],-.015,.012); return (f*(1-w)+np.maximum(his,0)*w).astype(np.float32)
def foldmap(out,w=2048):
    """creases a smile cuts into the skin: nose to mouth, under the eye, outer eye corner. one picture for everybody, 0.5 = flat"""
    import imageio.v3 as iio; a=np.load(WORK+'/mh/atlas.npz')['a0']; P=up(a[...,:3],w); lm=S['mean'][S['li']]; L=dict(zip(["eoR","eiR","eiL","eoL","euR","elR","euL","elL","mcR","mcL","ulTop","llBot","ulEdge","llEdge","tip","wingR","wingL","subn","chin","nas"],lm)); H=np.zeros((w,w),np.float32); mir=np.array([-1,1,1]); mm=1e-3
    def crease(pts,depth,width,ends=(.12,.25),lip=.35):
        nonlocal H
        for f in (1,mir):
            d,t=polydist(P,np.array(pts)*f); e=sm(t,0,ends[0])*sm(1-t,0,ends[1]); H=H-depth*np.exp(-(d/(width*mm))**2)*e+depth*lip*np.exp(-((d-2.3*width*mm)/(1.5*width*mm))**2)*e
    A,B=L['wingL'],L['mcL']; crease([A+np.array([2.5,4,5])*mm,A+np.array([7,7,-3])*mm,(A+B)/2+np.array([9.5,6,-1])*mm,B+np.array([8.5,6,3])*mm,B+np.array([9,8,-6])*mm],.34,1.0)
    crease([B+np.array([2.5,1.5,2.5])*mm,B+np.array([4,2.5,0])*mm,B+np.array([4.2,3,-3])*mm],.20,.7)
    o,i=L['eoL'],L['eiL']; crease([i+np.array([1,-2,-6])*mm,(o+i)/2+np.array([-2,-3,-9.5])*mm,o+np.array([-2,0,-8])*mm],.16,.9)
    for dz,ln in ((3.,9),(0.,11),(-3.,9)): crease([o+np.array([4,3,dz*.5])*mm,o+np.array([4+ln*.5,6,dz])*mm,o+np.array([4+ln,11,dz*1.6])*mm],.13,.55,(.2,.5),.2)
    iio.imwrite(out,(np.clip(H/2+.5,0,1)*65535).astype(np.uint16)); return H
def paint(p,out,wf=W,seed=0):
    """p: skin settings. writes out_{0,1}_{col,hgt,rgh}.png"""
    import imageio.v3 as iio; A=np.load(WORK+'/mh/atlas.npz'); lm=S['mean'][S['li']]; L=dict(zip(["eoR","eiR","eiL","eoL","euR","elR","euL","elL","mcR","mcL","ulTop","llBot","ulEdge","llEdge","tip","wingR","wingL","subn","chin","nas"],lm)); g=lambda P,c,r:np.exp(-(np.linalg.norm((P-c)/np.asarray(r),axis=-1))**2).astype(np.float32)
    lut=Lut(p.get('pheo',.35),p.get('yellow',0.),dull=p.get('dull',0.)); mirror=np.array([-1,1,1])
    for t,w in ((0,wf),(1,wf//2)):
        a=A['a%d'%t]; P=a[...,:3]; X,Y,Z=P[...,0],P[...,1],P[...,2]; lip=lipmask(P); ears=a[...,8]; scalp=scalpmask(P,a[...,9]); rim=a[...,13]; mm=1e-3
        both=lambda c,r:g(P,c,r)+g(P,c*mirror,r)
        # where blood sits near the surface, and where it doesn't (low resolution)
        nose=g(P,L['tip'],(13*mm,16*mm,12*mm))+.8*both(L['wingL']+[2*mm,2*mm,0],(7*mm,9*mm,7*mm)); cheek=both(np.array([.043,-.078,-.010]),(.021,.03,.019)); chin=g(P,L['chin']+[0,-4*mm,8*mm],(12*mm,20*mm,9*mm)); fore=g(P,np.array([0,-.10,.075]),(.05,.05,.026)); under=both((L['eoL']*.45+L['eiL']*.55)+[0,0,-10*mm],(14*mm,14*mm,5*mm)); lidu=both((L['eoL']+L['eiL'])/2+[0,0,8*mm],(15*mm,14*mm,5.5*mm)); inner=both(L['eiL']+[-1*mm,0,-1*mm],(5*mm,9*mm,6*mm)); peri=g(P,(L['ulTop']+L['llBot'])/2,(26*mm,30*mm,17*mm)); fold=both((L['wingL']+L['mcL'])/2+[4*mm,0,2*mm],(5*mm,14*mm,14*mm)); neck=1-sm(Z,-.10,-.070); lidmar=rim
        r=p.get('red',1.); lown=vnoise(P,45,seed+1,3); mid=vnoise(P,170,seed+2,3); 
        B=1+r*(.36*nose+.55*p.get('blush',1.)*cheek+.28*chin+.55*ears+.12*lidu+.25*inner+.25*fold)-.22*fore-.06*peri*(1-lip)-.10*neck+p.get('mottle',1.)*(.24*lown+.17*mid)
        Mx=1+.10*fore+.03*peri*(1-lip)+p.get('under',.5)*.55*under+.18*lidu-.10*neck-.10*ears+p.get('mottle',1.)*(.11*vnoise(P,60,seed+3,3)+.09*vnoise(P,240,seed+4,2))
        B=np.clip(B,.25,4); Mx=np.clip(Mx,.4,3); oil=.55*nose+.45*fore+.35*chin+.18*cheek
        bl=browline(); bd=np.full(X.shape,9.,np.float32)
        for L_ in (bl[:5][::-1],bl[5:]):
            d_,t_=polydist(P,L_); bd=np.minimum(bd,(d_+.0016*sm(t_,.72,1.))/(np.interp(t_,*HW)*1e-3*p.get('brow',{}).get('thick',1.)))
        brow=np.exp(-np.clip(bd-.25,0,9)**2*1.6)*p.get('brow',{}).get('tint',.42); lu_,_,ll_,lz_=lashline(P); ledge=np.clip(np.exp(-((ll_-.0011)/.0011)**2)*sm(lz_,-.0002,.0005),0,1); lash=np.maximum((np.exp(-(lu_/.0013)**2)*.72+p.get('lidshade',.22)*np.exp(-(lu_/.0032)**2)),(np.exp(-(ll_/.0010)**2)*.50+.05*np.exp(-(ll_/.002)**2)))*p.get('lashline',1.); lash=np.clip(lash,0,.97)*(1-.85*ledge); sock=(both((L['eiL']*.8+L['eoL']*.2)+[0,2*mm,7*mm],(11*mm,14*mm,6.5*mm))+.55*both((L['eoL']+L['eiL'])/2+[0,0,7*mm],(17*mm,14*mm,5*mm))+.35*both(L['eiL']+[-3*mm,0,-4*mm],(6*mm,10*mm,8*mm)))*p.get('socket',.4)
        # shapes too fine for the mesh: the crease beside each nostril, the groove above the lip
        fine_=np.zeros(X.shape,np.float32); shade=fine_.copy()
        if t==0:
            for f_ in (1,mirror):
                wl=L['wingL']; d_,t_=polydist(P,np.array([wl+np.array([-.5,-1.,8.5])*mm,wl+np.array([2.6,1.5,4.5])*mm,wl+np.array([3.4,3.2,-.5])*mm,wl+np.array([1.2,2.5,-5.0])*mm])*f_); e_=sm(t_,0,.35)*sm(1-t_,0,.18); fine_-=.26*np.exp(-(d_/.0014)**2)*e_; shade+=.20*np.exp(-(d_/.0014)**2)*e_
                # the fold of the upper lid
                if p.get('lidfold',.8): d_,t_=polydist(P*[1,0,1],np.array([[19.2,0,36.6],[23.5,0,42.0],[30.5,0,44.4],[38.5,0,43.2],[44.5,0,39.6],[48.0,0,36.8]])*mm*np.abs(f_)*np.sign(f_)); e_=sm(t_,0,.22)*sm(1-t_,0,.30)*(Y<-.06)*p.get('lidfold',.8); fine_-=.55*np.exp(-(d_/.00075)**2)*e_; fine_+=.16*np.exp(-((d_-.0016)/.0011)**2)*e_; shade+=.55*np.exp(-(d_/.0007)**2)*e_
                d_,t_=polydist(P,np.array([L['subn']+np.array([3.1,-1.5,-1.])*mm,(L['subn']+L['ulTop'])/2+np.array([3.6,0,0])*mm,L['ulTop']+np.array([4.2,0,.8])*mm])*f_); fine_+=.24*np.exp(-(d_/.0016)**2)*sm(t_,0,.3)
            d_,t_=polydist(P,np.array([L['subn']+np.array([0,-1.5,-1.])*mm,(L['subn']+L['ulTop'])/2,L['ulTop']+np.array([0,0,.4])*mm])); fine_-=.26*np.exp(-(d_/.0020)**2)*sm(t_,0,.25)
        U=lambda z:up(z.astype(np.float32),w); fine_,shade=U(fine_),U(shade); B,Mx,lip,oil,nose,cheek,under,scalp,rim,ears,neck,brow,lash,sock,ledge=map(U,(B,Mx,lip,oil,nose,cheek,under,scalp,rim,ears,neck,brow,lash,sock,ledge)); PX=up(P,w); px=.0586*(4096/wf) if t==0 else .085*(4096/wf)*1.0   # mm per pixel
        rng=np.random.default_rng(seed+9)
        # small red specks and tiny vessels
        f1,f2,ri=worley(w,2.6/px,seed+5); spk=np.where(ri<.35,np.exp(-(f1*px/.55)**2),0)*.28; B=B+spk*r*(1-lip)*(.4+nose+cheek)
        cl=p.get('life',1.); s1=up(vnoise(P,520,seed+71,2),w); s2=vnoise(PX,1500,seed+72,2); s3=up(vnoise(P,95,seed+73,3),w); ves=np.exp(-(up(vnoise(P,380,seed+74,2),w)/.055)**2)*np.clip(.9*cheek+.8*nose-.15,0,1)*sm(up(vnoise(P,130,seed+75,2),w),0,.5)
        B=B+cl*(1-lip)*(.17*s1+.15*s2+.16*s3+.30*ves); Mx=Mx+cl*(1-lip)*(.10*up(vnoise(P,300,seed+76,2),w)+.10*vnoise(PX,1100,seed+77,2)+.08*up(vnoise(P,80,seed+78,2),w)); B=np.clip(B,.25,4); Mx=np.clip(Mx,.4,3)
        # freckles: a band over nose and cheeks, each its own size and strength
        fr=p.get('freckles',0.); band=np.clip(cheek*1.1+nose*.8+.25*U(fore)+.12,0,1.3); F=np.zeros_like(B)
        if fr>0:
            for c,sz,sd,pr in ((3.2,.62,11,.75),(5.2,.95,12,.6),(2.0,.36,13,.8)):
                f1,f2,ri=worley(w,c/px,seed+sd); wob=vnoise(PX,900,seed+sd,2)*.22; hit=(ri/pr)<np.clip(band*min(fr*1.5,1.4)*(.55+.45*up(vnoise(P,110,seed+sd+3,2),w)+.2),0,1); F+=np.where(hit,sm(f1*px/(sz*(.55+.9*ri/pr))+wob,1.25,.55),0)*(.35+.65*((ri*7919)%1))
        sp=p.get('moles',3); mole=np.zeros_like(B); hh=np.zeros_like(B); a_ok=np.argwhere((up(a[...,9],256 if False else 1024)[::4,::4]<.05)&(a[::4,::4,6]<.05)&(a[::4,::4,2]>-.09)) if t==0 else []
        for k in range(int(sp) if t==0 else 0):
            c=a_ok[rng.integers(len(a_ok))]*4*w/1024; s0=rng.uniform(.5,1.3)/px; y,x=np.ogrid[:w,:w]; d=np.sqrt((y-c[0])**2+(x-c[1])**2)/s0; mole=np.maximum(mole,sm(d,1.2,.7)*rng.uniform(.6,1)); hh+=np.exp(-d**2)*.05*rng.uniform(0,1)
        mel=p['melanin']*Mx*(1+F*fr*p.get('freckle_dark',2.2))+F*fr*.012+mole*.16; blood=p.get('blood',.018)*B
        blood=blood*(1+.0*rim)+.004*np.clip(rim*1.2,0,1)
        # lips: thin outer skin over a lot of blood
        ln=up(vnoise(P*[1,1,.35],700,seed+21,2),w); inn=sm(-np.abs(up((P[...,2]+.0352).astype(np.float32),w)),-.0032,-.0006)*lip; lk=sm(lip+.10*up(vnoise(P,900,seed+23,2),w),.18,.80); lm_=p.get('lip_melanin',.55)*p['melanin']+.004; lb=p.get('lip_blood',.046)*(1+.22*ln+.18*up(vnoise(P,120,seed+22,2),w)); lb=lb*(1+.9*inn); mel=mel*(1-lk)+lm_*lk; blood=blood*(1-lk)+lb*lk
        mel=mel*(1-.75*ledge); blood=blood*(1-ledge)+.040*ledge
        col=lut(mel,blood)
        # purple under the eyes: blood without oxygen seen through thin skin
        ue=np.clip(under*p.get('under',.5)*.5,0,.6)[...,None]; col=col*(1-ue)+col*np.array([.80,.80,.92])*ue
        if p.get('lipstick'): c,k=p['lipstick']; col=col*(1-lk[...,None]*k)+np.array(c)*(.75+.25*ln[...,None])*lk[...,None]*k
        if t==0 and p.get('beard'):   # the shade that hair roots give the skin
            from hairstyles import beardmask,moustachemask; sh_=P.shape; mk_=moustachemask(P.reshape(-1,3)); mk_=mk_ if p.get('moustache_only') else np.maximum(beardmask(P.reshape(-1,3),.016),mk_); mk_=mk_.reshape(sh_[:2]); nz_=vnoise(P,95,seed+71,3)+.6*vnoise(P,330,seed+72,2); mk_=sm(mk_+.34*nz_*(mk_>.01)*(1.15-mk_),.22,1.05)*(.80+.20*np.clip(.5+.8*nz_,0,1)); bd_=up(mk_.astype(np.float32),w); f1_,f2_,r_=worley(w,.62/px,seed+73); dot_=np.exp(-(f1_*px/.17)**2)*(r_>.18); bd_=np.clip(bd_*(p['beard']+.55*dot_),0,.92); col=col*(1-bd_[...,None])+np.array(p['beardcol'])*bd_[...,None]
        sc_=sm(scalp,.55,1.)[...,None]*p.get('scalp',.72); col=col*(1-sc_)+np.array(p.get('hair',[.03,.018,.012]))*1.1*sc_
        hc_=np.array(p.get('browtint',p.get('hair',[.03,.018,.012]))); k_=np.clip(brow*(1+.35*up(vnoise(P,1300,seed+61,2),w)),0,.9)[...,None]; col=col*(1-k_)+hc_*1.4*k_; col=col*(1-np.clip(sock,0,.8)[...,None]*np.array([.40,.43,.44])); col=col*(1-lash[...,None]*np.array([.93,.97,1.]))
        # relief in mm
        f1,f2,ri=worley(w,.62/px,seed+31); lines=-np.exp(-((f2-f1)*px/.055)**2)*.026
        f1,f2,ri=worley(w,1.15/px,seed+32,.85); pz=np.clip(.35+1.0*nose+.75*cheek+.4*U(fore)+.35*U(chin)-lip*3-under*.9-neck*.35,0,1.35)*p.get('pores',1.); pore=-np.where(ri<.86,np.exp(-(f1*px/(.10+.13*ri))**2),0)*.075*pz
        f1,f2,ri=worley(w,.52/px,seed+33,.9); pore2=-np.where(ri<.55,np.exp(-(f1*px/.075)**2),0)*.022*pz
        broad=(up(vnoise(P,420,seed+34,3),w)*.042+up(vnoise(P,1000,seed+38,2),w)*.030)*p.get('uneven',1.)*(1-lip)
        lpz=up(P,w); cre=vnoise(lpz*[1,.25,.18],1500,seed+35,2); lipc=p.get('lip_lines',1.)*(-np.abs(cre)*.13-np.abs(vnoise(lpz*[1,.25,.2],3300,seed+36,1))*.04)*sm(lip,.45,.85)
        fine=under*(-np.abs(vnoise(lpz*[.35,.35,1.],1100,seed+37,2)))*.030
        fl=0
        for k,z in enumerate(p.get('forehead_lines',[])): zz=lpz[...,2]-(z+.0022*np.sin(lpz[...,0]*70+k*2)+.0016*vnoise(lpz[...,0:1]*[1,0,0],60,seed+40+k,1) if False else lpz[...,2]*0+z+.0022*np.sin(lpz[...,0]*70+k*2)); fl=fl-np.exp(-(zz/.0007)**2)*.10*sm(np.abs(lpz[...,0]),.05,.02)
        H=lines*(1-lip*.9)+pore+pore2+broad+lipc+fine+fl+hh+fine_*.55; col=col*(1-np.clip(shade,0,.6)[...,None]*np.array([.62,.72,.74])); col=col*(1+np.clip(pore*2.0,-.13,0)+np.clip(lipc*1.1,-.12,0))[...,None]
        rg=.545+.055*up(vnoise(P,800,seed+51,2),w)*(1-lk)-.13*np.clip(oil,0,1)*p.get('oil',1.)+.05*up(vnoise(P,300,seed+50,3),w)+np.clip(-pore*1.2,0,.10)-.20*lk*p.get('lip_shine',1.)+.06*lk*ln-.07*rim-.25*ledge+.03*neck
        srgb=np.where(col<=.0031308,col*12.92,1.055*np.clip(col,1e-6,1)**(1/2.4)-.055); iio.imwrite(f'{out}_{t}_col.png',(np.clip(srgb,0,1)*255+rng.uniform(0,1,srgb.shape[:2])[...,None]).clip(0,255).astype(np.uint8),compress_level=1)
        iio.imwrite(f'{out}_{t}_hgt.png',(np.clip(H/.5+.5,0,1)*65535).astype(np.uint16),compress_level=1); iio.imwrite(f'{out}_{t}_rgh.png',(np.clip(rg,.12,.9)*255).astype(np.uint8),compress_level=1)
if __name__=='__main__':
    import sys; from where import WORK,SRC; import time; t=time.time(); atlas(); print('atlas',round(time.time()-t,1))
    # swatches: pale to dark across, little to much blood down
    from PIL import Image
    m=np.array([.005,.015,.03,.055,.09,.14,.2,.3,.42]); b=np.array([.004,.012,.025,.05,.1]); c=reflect(*np.meshgrid(m,b)); s=np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055); Image.fromarray((np.kron(s,np.ones((60,90,1)))*255).astype(np.uint8)).save(WORK+'/out/swatch.png')
