"""Pictures between two drawn ones, from exact motion: every pixel's place in 3D is known at every moment, so it is looked up in the picture before and the one after.
python fill.py DRAWN OUT --list a,b,c  (each needs a-g and a+g in DRAWN)   --test: write next to a truly drawn one and print the difference
Nothing is guessed from the pictures. A spot seen in neither neighbour is left as the blend of both and counted."""
import sys,os,time; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/world']
import numpy as np,numba as nb
from numba import njit,prange
@njit(cache=True,fastmath=True)
def raster(P,Z,T,W,H,zb,ib,ba):
    """P pixels (x,y), Z depth>0; keeps nearest triangle, its number and the weights of its corners"""
    for k in range(len(T)):
        a,b,c=T[k]; za,zb_,zc=Z[a],Z[b],Z[c]
        if za<.02 or zb_<.02 or zc<.02: continue
        ax,ay=P[a]; bx,by=P[b]; cx,cy=P[c]; x0=max(int(np.floor(min(ax,bx,cx))),0); x1=min(int(np.ceil(max(ax,bx,cx))),W-1); y0=max(int(np.floor(min(ay,by,cy))),0); y1=min(int(np.ceil(max(ay,by,cy))),H-1)
        if x1<x0 or y1<y0: continue
        d=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(d)<1e-9: continue
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                u=((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d; v=((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d; w=1-u-v
                if u<-1e-4 or v<-1e-4 or w<-1e-4: continue
                iz=u/za+v/zb_+w/zc
                if iz<=0: continue
                z=1/iz
                if z<zb[y,x]: zb[y,x]=z; ib[y,x]=k; ba[y,x,0]=u*z/za; ba[y,x,1]=v*z/zb_; ba[y,x,2]=w*z/zc
@njit(cache=True,fastmath=True)
def strands(P,Z,n,k,W,H,zb,ib,ba,base):
    """hair: short lines, one to two pixels wide"""
    for i in range(n):
        for j in range(k-1):
            a=i*k+j; b=a+1
            if Z[a]<.02: continue
            dx=P[b,0]-P[a,0]; dy=P[b,1]-P[a,1]; m=int(max(abs(dx),abs(dy)))+1
            if m>200: continue
            for q in range(m+1):
                u=q/m; x=int(P[a,0]+dx*u+.5); y=int(P[a,1]+dy*u+.5); z=Z[a]*(1-u)+Z[b]*u
                for ox in range(2):
                    xx=x+ox
                    if 0<=xx<W and 0<=y<H and z<zb[y,xx]: zb[y,xx]=z; ib[y,xx]=base+a; ba[y,xx,0]=1-u; ba[y,xx,1]=u; ba[y,xx,2]=0
@njit(cache=True,parallel=True,fastmath=True)
def near(zb,r,zm,idx):
    """the nearest surface within r pixels of each pixel, and where it is"""
    H,W=zb.shape
    for y in prange(H):
        for x in range(W):
            m=zb[y,x]; k=nb.int64(y)*nb.int64(W)+nb.int64(x)
            for yy in range(max(y-r,0),min(y+r+1,H)):
                for xx in range(max(x-r,0),min(x+r+1,W)):
                    if zb[yy,xx]<m: m=zb[yy,xx]; k=yy*W+xx
            zm[y,x]=m; idx[y,x]=k
@njit(cache=True,parallel=True,fastmath=True)
def look(ib,ba,zb,near0,T,nt,Pn,Zn,zn,znear,img,W,H,tol,out,ok,mv):
    """where each pixel's point lies in the other picture, whether it is seen there, and its colour.
    The soft rim just outside a nearer thing belongs to that thing: it moves with it. A far spot that had such a rim over it in the other picture counts for little"""
    for y in prange(H):
        for x in range(W):
            i=ib[y,x]; sx=nb.int64(x); sy=nb.int64(y); rim=False
            if i<0: ok[y,x]=0; mv[y,x,0]=0; mv[y,x,1]=0; continue
            k=near0[y,x]; ny=nb.int64(k//W); nx=nb.int64(k-ny*W); zz=zb[ny,nx]
            if zz<zb[y,x]*.96-.02: sx=nx; sy=ny; i=ib[ny,nx]; rim=True
            bb=ba[sy,sx]
            if i<nt: a,b,c=T[i]
            else: a=i-nt; b=a+1; c=a
            u=bb[0]; v=bb[1]; w=bb[2]
            z=u*Zn[a]+v*Zn[b]+w*Zn[c]; px=(u*Zn[a]*Pn[a,0]+v*Zn[b]*Pn[b,0]+w*Zn[c]*Pn[c,0])/z-sx+x; py=(u*Zn[a]*Pn[a,1]+v*Zn[b]*Pn[b,1]+w*Zn[c]*Pn[c,1])/z-sy+y; mv[y,x,0]=px-x; mv[y,x,1]=py-y
            inside=not(px<-.5 or py<-.5 or px>W-.5 or py>H-.5); px=min(max(px,0.),W-1.); py=min(max(py,0.),H-1.); x0=int(np.floor(px)); y0=int(np.floor(py)); fx=px-x0; fy=py-y0; s=0.; dirty=False
            for oy in range(2):
                for ox in range(2):
                    xx=min(x0+ox,W-1); yy=min(y0+oy,H-1)
                    if inside and (rim or zn[yy,xx]>z*(1-tol)-(.004 if i<nt else .02)): s=1.
                    if znear[yy,xx]<z*.96-.02: dirty=True
            if rim and dirty: s=.02
            elif dirty: s*=.02
            ok[y,x]=s
            wx=(-.5*fx+fx*fx-.5*fx**3,1-2.5*fx*fx+1.5*fx**3,.5*fx+2*fx*fx-1.5*fx**3,-.5*fx*fx+.5*fx**3); wy=(-.5*fy+fy*fy-.5*fy**3,1-2.5*fy*fy+1.5*fy**3,.5*fy+2*fy*fy-1.5*fy**3,-.5*fy*fy+.5*fy**3)
            for ch in range(3):
                t=0.
                for q in range(4):
                    yy=min(max(y0+q-1,0),H-1); r=0.
                    for p in range(4): r+=wx[p]*img[yy,min(max(x0+p-1,0),W-1),ch]
                    t+=wy[q]*r
                out[y,x,ch]=t
@njit(cache=True,parallel=True,fastmath=True)
def smear(img,mv,sh,out):
    """the lens is open for a moment: things that run across the picture blur along their way"""
    H,W=mv.shape[:2]
    for y in prange(H):
        for x in range(W):
            dx,dy=mv[y,x,0]*sh,mv[y,x,1]*sh; m=np.sqrt(dx*dx+dy*dy)
            if m<1.: 
                for c in range(3): out[y,x,c]=img[y,x,c]
                continue
            n=min(int(m)+2,24); r=np.zeros(3)
            for k in range(n):
                u=k/(n-1)-.5; xx=min(max(int(x+dx*u+.5),0),W-1); yy=min(max(int(y+dy*u+.5),0),H-1)
                for c in range(3): r[c]+=img[yy,xx,c]
            for c in range(3): out[y,x,c]=r[c]/n
SKIP=('jar_glass','oil_b','st_b','bt_g','bt_o','_wet','_tear','_corner','_fuzz','_armhair')
class Geo:
    """the scene's points at any film moment, always in the same order"""
    def __init__(s,W,H): s.W,s.H=W,H; s.c={}; s.top=None
    def get(s,f):
        if f in s.c: return s.c[f]
        import bpy,build as B; seg=B.frame(f); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); V=[];T=[];n=0; S=[]; new=s.top is None or s.top[0]!=seg
        if new: s.c.clear(); s.names=[o.name for o in bpy.context.scene.objects if o.type in('MESH','FONT') and not o.hide_render and not any(c.hide_render for c in o.users_collection) and not any(k in o.name for k in SKIP) and not o.name.startswith('cb_w')]; s.static={}
        for nm in s.names:
            if nm in s.static: v,t=s.static[nm]
            else:
                o=bpy.data.objects[nm]; ev=o.evaluated_get(dg); me=ev.to_mesh(); v=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',v); M=np.array(ev.matrix_world); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; t=None
                if new: me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3)
                ev.to_mesh_clear()
                if nm=='shop': s.static[nm]=(v,t)
            V.append(v); 
            if new: T.append(t+n)
            n+=len(v)
        if new:
            s.top=(seg,np.concatenate(T).astype(np.int64)); s.hair=[]
            for o in bpy.context.scene.objects:
                if o.type=='CURVES' and any(k in o.name for k in('_hair','_moustache','_brows','_beard','_bun','_tail')) and not any(c.hide_render for c in o.users_collection): q=len(o.data.curves); p=np.empty(len(o.data.points)*3,'f'); o.data.position_data.foreach_get('vector',p); k=len(o.data.points)//q; s.hair.append((o.name,q,k,p.reshape(-1,3)))
        hv=[p@np.array(bpy.data.objects[nm].matrix_world)[:3,:3].T+np.array(bpy.data.objects[nm].matrix_world)[:3,3] for nm,q,k,p in s.hair]
        cam=bpy.context.scene.camera; M=np.array(cam.matrix_world); eye,R=M[:3,3],M[:3,:3]; fpx=cam.data.lens/36*s.H
        def pr(X): q=(X-eye)@R; z=-q[:,2]; zz=np.where(np.abs(z)<1e-6,1e-6,z); return np.stack([s.W/2-.5+q[:,0]/zz*fpx,s.H/2-.5-q[:,1]/zz*fpx],1).astype(np.float64),z.astype(np.float64)
        mv=np.concatenate(V); P,Z=pr(mv); nt=len(s.top[1]); zb=np.full((s.H,s.W),1e9); ib=np.full((s.H,s.W),-1,np.int64); ba=np.zeros((s.H,s.W,3)); raster(P,Z,s.top[1],s.W,s.H,zb,ib,ba); off=len(mv); 
        for (nm,q,k,_),h in zip(s.hair,hv): p,z=pr(h); strands(p,z,q,k,s.W,s.H,zb,ib,ba,nt+off); P=np.concatenate([P,p]); Z=np.concatenate([Z,z]); off+=len(h)
        o=bpy.data.objects['jar_glass']; gl=None
        if not o.hide_render:
            ev=o.evaluated_get(dg); me=ev.to_mesh(); v=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',v); M=np.array(ev.matrix_world); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
            if new or not hasattr(s,'gt'): me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); s.gt=t.reshape(-1,3).astype(np.int64)
            ev.to_mesh_clear(); p,z=pr(v); z2=np.full((s.H,s.W),1e9); i2=np.full((s.H,s.W),-1,np.int64); b2=np.zeros((s.H,s.W,3)); raster(p,z,s.gt,s.W,s.H,z2,i2,b2); i2[z2>zb]=-1; gl=(p,z,z2,i2,b2)
        if len(s.c)>5: s.c.pop(next(iter(s.c)))
        m1=np.zeros_like(zb); i1=np.zeros_like(ib); near(zb,2,m1,i1); m2=np.zeros_like(zb); near(zb,4,m2,np.zeros_like(ib)); s.c[f]=(P,Z,zb,ib,ba,nt,gl,i1,m2); return s.c[f]
    def other(s,f,g,img):
        P,Z,zb,ib,ba,nt,g0,i1,_=s.get(f); Pn,Zn,zn,_,_,_,g1,_,m2=s.get(g); o=np.zeros((s.H,s.W,3)); ok=np.zeros((s.H,s.W)); mv=np.zeros((s.H,s.W,2)); look(ib,ba,zb,i1,s.top[1],nt,Pn,Zn,zn,m2,img,s.W,s.H,.012,o,ok,mv); q=None
        if g0 is not None and g1 is not None: o2=np.zeros((s.H,s.W,3)); k2=np.zeros((s.H,s.W)); m2=np.zeros((s.H,s.W,2)); look(g0[3],g0[4],g0[2],np.arange(s.W*s.H).reshape(s.H,s.W),s.gt,len(s.gt),g1[0],g1[1],g1[2],g1[2],img,s.W,s.H,.03,o2,k2,m2); q=(o2,g0[3]>=0)
        a=np.zeros((s.H,s.W),bool) if g0 is None else g0[3]>=0; b=np.zeros((s.H,s.W),bool) if g1 is None else g1[3]>=0
        if a.any() or b.any():     # through glass in one picture and not in the other: that look counts for little
            from scipy.ndimage import binary_dilation as bd,binary_erosion as be; Y,X=np.mgrid[0:s.H,0:s.W]; tx=np.clip(np.rint(X+mv[...,0]),0,s.W-1).astype(int); ty=np.clip(np.rint(Y+mv[...,1]),0,s.H-1).astype(int); st=np.ones((3,3),bool); ou=bd(b,st,2); inn=be(b,st,2); ok=np.where(a,np.where(inn[ty,tx],ok,ok*.02),np.where(ou[ty,tx],ok*.02,ok))
        return o,ok,mv,q
def between(G,f,a,b,A,Bi):
    """the picture at f, and how far the two neighbours disagree about it once their motion is taken out"""
    from scipy.ndimage import gaussian_filter as gf
    oa,ka,ma,ga=G.other(f,a,A); ob,kb,mb,gb=G.other(f,b,Bi); u=(f-a)/(b-a); wa=(1-u)*gf(ka,.7)*ka+1e-5; wb=u*gf(kb,.7)*kb+1e-5
    r=(oa*wa[...,None]+ob*wb[...,None])/(wa+wb)[...,None]; none=(ka+kb)<.01; r[none]=((1-u)*A+u*Bi)[none]; both=ka*kb; d=gf(np.abs(oa-ob).mean(-1)*(both>.5),1.6)
    if ga is not None and gb is not None:      # behind glass two things move: what is inside, and the shine on the glass. The one on which both neighbours agree wins
        d1=d+.6; d2=gf(np.abs(ga[0]-gb[0]).mean(-1),1.6)+.6; k=(d1/(d1+d2)); k=np.clip((k-.5)*5+.5,0,1)*gf(ga[1].astype(float),1.)*ga[1]*gb[1]; g=(1-u)*ga[0]+u*gb[0]; r=r*(1-k[...,None])+g*k[...,None]; d=np.where(ga[1],np.minimum(d,d2),d)
    if ga is not None and gb is not None: G.gl=(np.minimum(gf(np.abs(oa-ob).mean(-1),1.6),d2)>14)&ga[1]
    else: G.gl=None
    d=np.where(none,gf(np.abs(A-Bi).mean(-1),1.),d); G.lost=gf(np.abs(oa-ob).mean(-1),1.)*(np.maximum(ka,kb)<.5)>12; return r,none.mean(),(mb-ma)/(b-a),d
if __name__=='__main__':
    from PIL import Image; A=sys.argv; opt=lambda k,d:A[A.index('--'+k)+1] if '--'+k in A else d; src,out=A[1:3]; L=[int(x) for x in opt('list','').split(',')]; g=int(opt('gap',1)); os.makedirs(out,exist_ok=True); import build as B; from draw_who import WHO; from acts import SEG
    who=sorted({w for f in L for k,(a,b) in SEG.items() if a<=f<=b for w in WHO[k]}); s=B.setup(who); import store; store.use(s); rd=lambda f:np.asarray(Image.open(f'{src}/{f:04d}.jpg').convert('RGB')).astype(np.float64); W,Hh=Image.open(f'{src}/{L[0]-g:04d}.jpg').size; G=Geo(W,Hh)
    for f in L:
        t=time.time(); r,miss,mv,d=between(G,f,f-g,f+g,rd(f-g),rd(f+g)); Image.fromarray(r.clip(0,255).astype('u1')).save(f'{out}/{f:04d}.jpg',quality=95,subsampling=0); e=' off>8 %.2f%% >14 %.2f%% worst %.0f'%(100*(d>8).mean(),100*(d>14).mean(),np.percentile(d,99.9))
        if '--test' in A: x=rd(f); m=((x-r)**2).mean(); m2=((x-(rd(f-g)+rd(f+g))/2)**2).mean(); e+=' PSNR %.1f (plain blend %.1f)'%(10*np.log10(65025/m),10*np.log10(65025/m2))
        print('FILL',f,'%.1f s'%(time.time()-t),'unseen %.2f%%'%(100*miss),'motion max %.1f'%np.abs(mv).max(),e,flush=True)
