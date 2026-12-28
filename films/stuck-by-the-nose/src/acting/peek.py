"""Very fast grey look at acted people and props, from any sides: strips of frames and a small film. No Blender.
peek.show(out, people=[(npz proxy, Act or X_turns file)], props=[(proxy, M(n,4,4)[, {group: M local}])], cams=[(eye,target,lens)], every=1)"""
import numpy as np, numba as nb, subprocess, os
from PIL import Image, ImageDraw
@nb.njit(parallel=True,fastmath=True,cache=True)
def skin(v,wi,ww,G,P,p0):
    o=np.empty_like(v)
    for i in nb.prange(len(v)):
        x=y=z=0.
        for j in range(4):
            w=ww[i,j]
            if w<=0: continue
            b=wi[i,j]; a0=v[i,0]-p0[b,0]; a1=v[i,1]-p0[b,1]; a2=v[i,2]-p0[b,2]; g=G[b]; x+=w*(g[0,0]*a0+g[0,1]*a1+g[0,2]*a2+P[b,0]); y+=w*(g[1,0]*a0+g[1,1]*a1+g[1,2]*a2+P[b,1]); z+=w*(g[2,0]*a0+g[2,1]*a1+g[2,2]*a2+P[b,2])
        o[i,0]=x;o[i,1]=y;o[i,2]=z
    return o
@nb.njit(fastmath=True,cache=True)
def rast(V,T,C,R,e,f,W,H,zb,im,sh):
    n=len(V); S=np.empty((n,3)); 
    for i in range(n):
        a=V[i,0]-e[0]; b=V[i,1]-e[1]; c=V[i,2]-e[2]; x=R[0,0]*a+R[0,1]*b+R[0,2]*c; y=R[1,0]*a+R[1,1]*b+R[1,2]*c; z=R[2,0]*a+R[2,1]*b+R[2,2]*c; S[i,2]=z; z=max(z,1e-3); S[i,0]=W*.5+f*x/z; S[i,1]=H*.5-f*y/z
    for k in range(len(T)):
        i0,i1,i2=T[k,0],T[k,1],T[k,2]
        if S[i0,2]<.05 or S[i1,2]<.05 or S[i2,2]<.05: continue
        x0,y0,x1,y1,x2,y2=S[i0,0],S[i0,1],S[i1,0],S[i1,1],S[i2,0],S[i2,1]; ar=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if ar==0: continue
        a0=max(0,int(np.floor(min(x0,x1,x2)))); a1=min(W-1,int(np.ceil(max(x0,x1,x2)))); b0=max(0,int(np.floor(min(y0,y1,y2)))); b1=min(H-1,int(np.ceil(max(y0,y1,y2))))
        if a0>a1 or b0>b1: continue
        ux,uy,uz=V[i1,0]-V[i0,0],V[i1,1]-V[i0,1],V[i1,2]-V[i0,2]; vx,vy,vz=V[i2,0]-V[i0,0],V[i2,1]-V[i0,1],V[i2,2]-V[i0,2]; nx=uy*vz-uz*vy; ny=uz*vx-ux*vz; nz=ux*vy-uy*vx; l=np.sqrt(nx*nx+ny*ny+nz*nz)+1e-12; nx/=l;ny/=l;nz/=l
        if nx*(V[i0,0]-e[0])+ny*(V[i0,1]-e[1])+nz*(V[i0,2]-e[2])>0: nx,ny,nz=-nx,-ny,-nz
        s=.34+.16*(nz*.5+.5)+.55*max(0.,nx*-.45+ny*-.60+nz*.66)
        for py in range(b0,b1+1):
            for px in range(a0,a1+1):
                w0=((x1-px-.5)*(y2-py-.5)-(x2-px-.5)*(y1-py-.5))/ar; w1=((x2-px-.5)*(y0-py-.5)-(x0-px-.5)*(y2-py-.5))/ar; w2=1-w0-w1
                if w0<-1e-4 or w1<-1e-4 or w2<-1e-4: continue
                z=1/(w0/S[i0,2]+w1/S[i1,2]+w2/S[i2,2])
                if sh:
                    if z<zb[py,px]+.02: im[py,px]*=.80; zb[py,px]=-1.
                elif z<zb[py,px]:
                    zb[py,px]=z
                    for q in range(3): im[py,px,q]=C[i0,q]*s
def view(eye,tgt): z=np.array(tgt,float)-eye; z/=np.linalg.norm(z); x=np.cross(z,[0,0,1.]); x/=np.linalg.norm(x); return np.stack([x,np.cross(x,z),z])
def floor(R,e,f,W,H,sky=(.62,.66,.70)):
    y,x=np.mgrid[0:H,0:W]; d=np.stack([(x+.5-W/2)/f,-(y+.5-H/2)/f,np.ones((H,W))],-1)@R; t=np.where(d[...,2]<-1e-4,-e[2]/np.minimum(d[...,2],-1e-4),1e9); p=e+d*t[...,None]; ck=(np.floor(p[...,0]*2)+np.floor(p[...,1]*2))%2; im=np.where((t<40)[...,None],(.50+.05*ck)[...,None]*np.array([1,.97,.92]),np.array(sky)); z=t*(d@R[2]); return im.astype(float),np.where(t<40,z,1e9)
def show(out,people=(),props=(),cams=(((2.2,-1.6,1.3),(0,.3,.8),50),((-.4,-3.2,1.2),(0,.3,.8),50)),size=(300,420),every=1,strip=10,fps=30,rng=None,marks=None,follow=None):
    W,H=size; PE=[]
    for px,a in people:
        d=dict(np.load(px)) if isinstance(px,str) else px
        if isinstance(a,str): q=np.load(a,allow_pickle=True); w=q['world'].astype(float); bn=list(q['bones']); Gx,P=w[...,:3],w[...,3]
        else:
            Gx,P,bn=a.Gx.copy(),a.P,a.S.n; from stagehand_face import shapes; lk=a.look(); d['faces']=[shapes(e,l) for e,l in zip(a.faces(),lk)]
            for e in('LeftEye','RightEye'):
                if e in bn: y_,p_=np.radians(lk).T; o_=0*y_; from scipy.spatial.transform import Rotation as Ro; Gx[:,bn.index(e)]=np.einsum('fab,fbc->fac',a.fr['head'][:,:3,:3],(Ro.from_rotvec(np.stack([o_,o_,y_],1))*Ro.from_rotvec(np.stack([-p_,o_,o_],1))).as_matrix())
        ix=np.array([bn.index(b) if b in bn else -1 for b in d['bones']]); PE.append((d,ix,Gx,P))
    n=len(PE[0][2]) if PE else len(props[0][1]); PR=[(dict(np.load(p[0])) if isinstance(p[0],str) else p[0],p[1],p[2] if len(p)>2 else {}) for p in props]; fr=list(range(*(rng or (0,n)),every)); ims=[]
    for f in fr:
        geo=[]
        for d,ix,Gx,P in PE:
            m=len(ix); G=np.zeros((m,3,3)); Q=np.zeros((m,3)); 
            for i in range(m):
                j=ix[i]; k=i
                while j<0: k=d['par'][k]; j=ix[k]
                G[i]=Gx[f,j]; Q[i]=P[f,j]+Gx[f,j]@(d['head'][i]-d['head'][k])
            v0=d['v'].astype(float)
            if 'faces' in d:
                for k_,x_ in d['faces'][f].items():
                    if abs(x_)>.01 and 's_'+k_ in d: v0[d['s_'+k_]]+=min(1.4,max(-.3,x_))*d['d_'+k_]
            geo.append((skin(v0,d['wi'].astype(np.int64),d['ww'].astype(float),G,Q,d['head'].astype(float)),d['t'].astype(np.int64),d['c'].astype(float)))
        for d,M,g in PR:
            v=d['v'].astype(float)
            for nm,L in g.items():
                if nm=='pull': r=np.linalg.norm(v-g['at'],axis=1); k=(d['g']==0)&(v[:,2]<1.066)&(r<.16); v=v.copy(); v[k]+=(np.exp(-(r[k]/.050)**1.4))[:,None]*L[f]; continue
                if nm=='at': continue
                k=d['g']==list(d['groups']).index(nm); v=v.copy(); v[k]=v[k]@L[f][:3,:3].T+L[f][:3,3]
            geo.append((v@M[f][:3,:3].T+M[f][:3,3],d['t'].astype(np.int64),d['c'].astype(float)))
        row=[]
        for c_ in cams:
            e,t,ln=c_ if not isinstance(c_,dict) else (c_['eye'][f],None,c_['lens'][f])
            o=np.zeros(3) if follow is None else np.array([follow[f][0],follow[f][1],0]); e=np.array(e,float)+o; R=view(e,np.array(t,float)+o) if t is not None else np.stack([c_['R'][f][:,0],c_['R'][f][:,1],-c_['R'][f][:,2]]); fo=ln/36*H; im,zb=floor(R,e,fo,W,H); z0=zb.copy()
            for v,tr,c in geo: s=v.copy(); s[:,0]+=.35*s[:,2]*.6; s[:,1]+=.25*s[:,2]*.6; s[:,2]=.0; rast(s,tr,c,R,e,fo,W,H,zb,im,1)
            zb=z0
            for v,tr,c in geo: rast(v,tr,c,R,e,fo,W,H,zb,im,0)
            if marks is not None:
                for mk in marks:
                    q=R@(mk[0][f]-e); X,Y=int(W/2+fo*q[0]/q[2]),int(H/2-fo*q[1]/q[2])
                    if 1<X<W-2 and 1<Y<H-2: im[Y-1:Y+2,X-1:X+2]=mk[1]
            row.append(im)
        a=Image.fromarray((np.clip(np.concatenate(row,1),0,1)**(1/1.5)*255).astype(np.uint8)); ImageDraw.Draw(a).text((4,3),f'{f/fps:.2f}s  {f}',fill=(20,20,20)); ims.append(a)
    os.makedirs(os.path.dirname(os.path.abspath(out)),exist_ok=True); w,h=ims[0].size; p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps/every),'-i','-','-c:v','libx264','-crf','20','-pix_fmt','yuv420p',out+'.mp4'],stdin=subprocess.PIPE); [p.stdin.write(np.asarray(i).tobytes()) for i in ims]; p.stdin.close(); p.wait()
    pk=[ims[i] for i in np.linspace(0,len(ims)-1,strip).round().astype(int)]; c=min(5 if len(cams)>1 else int(os.environ.get('COLS',10)),strip); r=-(-strip//c); S=Image.new('RGB',(w*c,h*r)); [S.paste(x,(i%c*w,i//c*h)) for i,x in enumerate(pk)]; S.save(out+'.jpg',quality=88); return ims
