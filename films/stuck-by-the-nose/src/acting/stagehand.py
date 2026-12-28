"""Maya's finished look (data/maya/maya_full.blend) put through a performance (X_turns.npz from take.py), with hair that swings.
python stagehand.py prep TURNS.npz CACHE.npz                     hair and camera marks for every frame, once
python stagehand.py draw TURNS.npz CACHE.npz OUTDIR --cam face --size 432x768 --spp 12 --a 0 --b 90 --part 0/4 [--office --at '(0,0,0)'] [--step 1]"""
import sys,os,json,argparse,time; H_=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H_,os.path.join(H_,'../../film/src')]
from kit import *; import bake as BK
from scipy.spatial import cKDTree
FULL=os.environ.get('MAYA',os.path.join(H_,'../../data/maya/maya_full.blend')); MX='mixamorig:'
REST=dict(eyeBlink=.17,eyeSquint=.08,mouthSmile=.07,mouthPucker=.06)
def load():
    with bpy.data.libraries.load(FULL) as(a,b): b.collections=['maya']
    c=b.collections[0]; bpy.context.scene.collection.children.link(c); return {o.name:o for o in c.all_objects}
def locals_of(f,rig):
    """local bone turns and hip travel for every frame"""
    d=np.load(f,allow_pickle=True); D=d['D'].astype(float); id={n:i for i,n in enumerate(d['names'])}; root=d['root'].astype(float); n=len(root); N=BK.names(); bn=rig.data.bones; B=BK.B; k=bn[MX+'Hips'].head_local.z/d['pelvis'][1]; rest={b.name:np.array(b.matrix_local.to_3x3()) for b in bn}
    W={b:np.einsum('ab,fbc,dc->fad',B,D[:,id[j]],B)@rest[MX+b] for b,j in N.items()}; Q={}
    for b in N:
        pa=bn[MX+b].parent; R=rest[MX+b]; L=np.einsum('ba,fbc->fac',R,W[b]) if pa is None else np.einsum('ba,fbc->fac',rest[pa.name].T@R,np.einsum('fba,fbc->fac',W[pa.name[len(MX):]],W[b])); Q[MX+b]=np.array([np.array(Matrix(x).to_quaternion()) for x in L])
    h=np.array(bn[MX+'Hips'].head_local); loc=((root@B.T)*k-h)@rest[MX+'Hips']; return Q,loc,d['look'].astype(float),json.loads(str(d['face'])),n
def tidy(o):
    """the knit spans the chest softly instead of tracing it"""
    me=o.data; n=len(me.vertices); v=np.empty(n*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); w=np.zeros(n)
    for sg in(1,-1):
        c=np.where((v[:,0]*sg>.04)&(v[:,0]*sg<.13)&(v[:,2]>1.08)&(v[:,2]<1.27))[0]; q=v[c[v[c,1].argmin()]]; w=np.maximum(w,np.clip(1.6-np.linalg.norm((v-q)*[1,.5,1],axis=1)/.042,0,1)); print('chest',q.round(3))
    g=o.vertex_groups.new(name='span'); [g.add([int(i)],float(w[i]),'REPLACE') for i in np.where(w>0)[0]]; m=o.modifiers.new('span','SMOOTH'); m.factor=.6; m.iterations=60; m.vertex_group='span'; i=[x.name for x in o.modifiers].index('soft bends')+1; o.modifiers.move(len(o.modifiers)-1,i)
def shapes(e,lk,lid=.13):
    """one frame of her face (take.py's words plus ARKit extras) and her gaze in degrees -> values for the ARKit face shapes"""
    v={}; g=lambda k:e.get(k,0.)
    bl=g('blink'); 
    for S in 'LR': v['eyeBlink_'+S]=lid*(1-bl)+1.0*bl; v['eyeSquint_'+S]=REST['eyeSquint']*.5+.35*g('squint'); v['mouthSmile_'+S]=REST['mouthSmile']+.62*g('smile'); v['cheekSquint_'+S]=.30*g('smile')+.5*g('cheek'); v['eyeWide_'+S]=.16*g('brow_up')*(1-bl); v['mouthDimple_'+S]=.25*g('smile'); v['browOuterUp_'+S]=.7*g('brow_up'); v['eyeLookDown_'+S]=max(0,-lk[1])/30*(1-bl); v['eyeLookUp_'+S]=max(0,lk[1])/30*(1-bl)
    v['eyeLookOut_L']=v['eyeLookIn_R']=max(0,lk[0])/40*(1-bl); v['eyeLookIn_L']=v['eyeLookOut_R']=max(0,-lk[0])/40*(1-bl); v['browInnerUp']=.7*g('brow_up')+g('brow_in'); v['mouthPucker']=REST['mouthPucker']
    for k,x in e.get('arkit',{}).items(): v[k]=v.get(k,0)+x
    for S in 'LR':      # a broad smile rounds the cheek; past these the cheek turns into a ledge that throws its own shadow
        for k,c in CAP: q=v.get(k+S,0); v[k+S]=q if q<.6*c else c*(.6+.4*np.tanh((q-.6*c)/(.4*c)))
    return v
class Maya:
    lid=.13
    def __init__(s,f):
        s.O=load(); s.rig=s.O['maya_rig']; tidy(s.O['maya_sweater']); s.body=s.O['maya_body']; s.Q,s.loc,s.look,s.face,s.n=locals_of(f,s.rig)
        for pb in s.rig.pose.bones: pb.rotation_mode='QUATERNION'
        s.K=s.body.data.shape_keys.key_blocks; s.shift=np.zeros(3); h=s.O['maya_hair']; bpy.context.view_layer.update(); s.hair=h; P=np.empty(len(h.data.points)*3,'f'); h.data.position_data.foreach_get('vector',P); s.X0=P.reshape(len(h.data.curves),-1,3); s.HM=np.array(h.matrix_world); s.rigM=s.rig.matrix_world.copy()
    def pose(s,f):
        pb=s.rig.pose.bones
        for b,q in s.Q.items(): pb[b].rotation_quaternion=q[f]
        pb[MX+'Hips'].location=s.loc[f]; y,p=np.radians(s.look[f])
        for e in('LeftEye','RightEye'):
            b=pb.get(MX+e); R=np.array(b.bone.matrix_local.to_3x3()); 
            # gaze: sideways turn about up, then lift about her left-right line, given in head space
            G=np.array((Quaternion((0,0,1),y)@Quaternion((-1,0,0),p)).to_matrix()); b.rotation_quaternion=Matrix(R.T@G@R).to_quaternion()
        v=shapes(s.face[f],s.look[f],s.lid)
        for k,x in v.items():
            if k in s.K: s.K[k].value=float(min(1.4,max(0,x)))
        s.rig.matrix_world=Matrix.Translation(s.shift.tolist())@s.rigM
import os as _o
CAP=[(a,float(b)) for a,b in(q.split('=') for q in _o.environ.get('CAP','mouthSmile_=.85,cheekSquint_=.10,mouthDimple_=.12,mouthUpperUp_=.30').split(','))]
def ease(x,a,b): u=np.clip((x-a)/(b-a),0,1); return u*u*(3-2*u)
def prep(turns,out,G=420,k=20,sub=5,chair=None,locks=False,hands=None):
    sc=reset(); m=Maya(turns); dg=bpy.context.evaluated_depsgraph_get(); keep=['maya_sweater','maya_collar','maya_body','maya_rig','maya']
    for n,o in m.O.items():
        if n not in keep: o.hide_set(True); o.hide_viewport=True
        for md in o.modifiers:
            if md.type in('SUBSURF','SOLIDIFY'): md.show_viewport=False
    M0=m.HM; X0=(m.X0@M0[:3,:3].T+M0[:3,3]); N,KK,_=X0.shape; rng=np.random.default_rng(2); 
    # guides: spread over the scalp
    c=np.arange(N); F=np.c_[X0[:,0],X0[:,KK//2]*.6]; pick=[int(rng.integers(N))]; dmin=np.full(N,9.); sub_=rng.choice(N,6000,replace=False)
    dmin=np.full(len(sub_),9.)
    for _ in range(G-1): dmin=np.minimum(dmin,np.linalg.norm(F[sub_]-F[pick[-1]],axis=1)); pick.append(int(sub_[dmin.argmax()]))
    pick=np.array(pick); t=np.linspace(0,KK-1,k); i=np.minimum(t.astype(int),KK-2); w=(t-i)[None,:,None]; g0=X0[pick][:,i]*(1-w)+X0[pick][:,i+1]*w; L=np.linalg.norm(np.diff(g0,axis=1),axis=2)
    d,ii=cKDTree(F[pick]).query(F,4); ww=1/(d+.004)**(4 if locks else 2); ww/=ww.sum(1,keepdims=True); lv=rng.uniform(.55,1.6,(G,1)) if locks else 1.; dg_=.95-(rng.uniform(0,.035,(G,1,1)) if locks else 0)      # locks: each strand of hair swings at its own pace, and hairs follow their own strand
    m.pose(0); bpy.context.view_layer.update(); hb=m.rig.pose.bones[MX+'Head']; Rh0=np.array(hb.bone.matrix_local); eyez=float(m.rig.data.bones[MX+'LeftEye'].head_local.z); u=np.linspace(0,1,k)[None,:]
    sd=np.where(g0[:,k//3,0]>0,1.,-1.)[:,None]
    hold=ease(g0[...,2],eyez-.085,eyez+.015); hold=np.maximum(hold,1-ease(u,.0,.18)); al=.017*lv+.75*hold**2          # pull toward the combed shape, per small step
    S=np.zeros((m.n,G,k,3),'f'); T_=np.zeros((m.n,4,4)); hip=np.zeros((m.n,3)); hd=np.zeros((m.n,3)); surf=[]; t0=time.time()
    def state(f):
        m.pose(f); bpy.context.view_layer.update(); T=np.array(m.rig.matrix_world)@np.array(hb.matrix)@np.linalg.inv(Rh0); V=[];Nn=[]
        for nme in('maya_sweater','maya_collar','maya_body'):
            e=m.O[nme].evaluated_get(bpy.context.evaluated_depsgraph_get()); me=e.to_mesh(); a=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',a); b=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('normal',b); a=a.reshape(-1,3); b=b.reshape(-1,3); W=np.array(m.O[nme].matrix_world); a=a@W[:3,:3].T+W[:3,3]
            q=(a[:,2]>T[2,3]-1e9)
            if nme=='maya_collar': ax=np.array(m.rig.matrix_world@m.rig.pose.bones[MX+'Neck'].center); r=(a-ax)*[1,1,0]; out=(r*b).sum(1)/np.maximum(np.linalg.norm(r,axis=1),1e-6)>.35; a,b=a[out],b[out]     # the roll is two layers: only its outside counts
            j=np.linalg.norm(a-np.array(m.rig.matrix_world@hb.head),axis=1)<.52; V.append(a[j]); Nn.append(b[j]); e.to_mesh_clear()
        return T,np.concatenate(V),np.concatenate(Nn),np.array(m.rig.matrix_world@m.rig.pose.bones[MX+'Hips'].head),np.array(m.rig.matrix_world@hb.head)
    T,V,Nn,h_,q_=state(0); Tp=T; Vp=V; x=(g0@T[:3,:3].T+T[:3,3]); xp=x.copy(); lay=(.0035+.010*rng.uniform(0,1,G)**1.5)[:,None]
    Mc=None if chair is None else chair[0]; Hn=None
    # bent far forward, loose hair doesn't lie on her back: it slides off to both sides of the neck and hangs there
    if locks: q_t=np.load(turns); b_n=[str(z) for z in q_t['bones']]; bend=ease(1-q_t['world'][:,b_n.index('Spine2'),2,2],.08,.24)
    else: bend=np.zeros(m.n)
    pb=[0.]; ox=np.clip(np.abs(g0[...,0])/.09,0,1); g1=np.stack([sd*(.095*(1-ox)+.015)*ease(u,.15,.75),-(.070+.075*(g0[...,1]>g0[...,1].mean()))*ease(u,.20,.9),-.035*ease(u,.3,1.)*np.ones_like(sd*1.)],2)
    def step(x,xp,T,V,Nn,n_,hd_v=np.zeros(3)):
        tg=(g0+g1*pb[0])@T[:3,:3].T+T[:3,3]; hv=hd_v*.8; v=(x-xp)-hv; v*=dg_; sp=np.linalg.norm(v,axis=2,keepdims=True); v*=np.minimum(1,.013/np.maximum(sp,1e-9)); v=v+hv; xp=x; dt=1/30/n_; tilt=np.array([0,0,-1.])-T[:3,:3]@np.array([0,0,-1.]); x=x+v+9.8*dt*dt*tilt[None,None]*(1-hold[...,None]); x=x+(tg-x)*((.036*lv*(1+2.2*pb[0])*(1-.94*ease(np.linalg.norm(tilt),.12,.85))+.75*hold**2) if locks else al)[...,None]      # a head bent far over lets its hair hang
        for _ in range(2):
            x[:,0]=tg[:,0]
            for j in range(1,k): e=x[:,j]-x[:,j-1]; l=np.linalg.norm(e,axis=1,keepdims=True); x[:,j]=x[:,j-1]+e*(L[:,j-1:j]/np.maximum(l,1e-6))
            if Mc is not None:      # hair stays on her side of the chair's net, or hangs over the rail
                c=(x-Mc[:3,3])@Mc[:3,:3]; tt=np.clip((c[...,2]-.60)/.475,0,1.02); sy=.215+.10*tt+.055*tt*tt-.62*c[...,0]**2+.022; b_=(np.abs(c[...,0])<.25)&(c[...,2]<1.092)&(c[...,2]>.55)&(c[...,1]<sy)&(c[...,1]>sy-.16); c[...,1]=np.where(b_&(np.arange(k)>0),c[...,1]+(sy-c[...,1])*.7,c[...,1]); x=c@Mc[:3,:3].T+Mc[:3,3]
            q=(x-T[:3,3])@T[:3,:3]; fr=(q[...,1]<-.045)&(q[...,2]>eyez-.105)&(q[...,2]<eyez+.05)&(np.abs(q[...,0])<.062); q[...,0]=np.where(fr,np.abs(q[...,0])*sd+(.062*sd-np.abs(q[...,0])*sd)*.35,q[...,0]); x=np.where(fr[...,None],q@T[:3,:3].T+T[:3,3],x)      # locks slide off the face to their own side
            d,i=tree.query(x.reshape(-1,3),workers=2,distance_upper_bound=.06); ok=np.isfinite(d); y=x.reshape(-1,3); a=((y[ok]-V[i[ok]])*Nn[i[ok]]).sum(1); mg=np.broadcast_to(lay,(G,k)).ravel()[ok]; pen=np.clip(mg-a,0,.03); pen[a<-.03]=0; z=y.copy(); z[ok]+=Nn[i[ok]]*pen[:,None]*.6; hit=np.zeros(len(y)); hit[np.where(ok)[0][pen>0]]=1; x=z.reshape(x.shape)*(1-hold[...,None]**2)+x*hold[...,None]**2; z=x.reshape(-1,3); pr=xp.reshape(-1,3)+(z-y); xp=(pr+(z-pr)*hit[:,None]*.30).reshape(x.shape)   # being pushed out adds no speed, and cloth holds hair back
            if Hn is not None:      # somebody's fingers in it: hair parts round them, is pressed down and dragged along
                d,i=Hn[2].query(x.reshape(-1,3),distance_upper_bound=.03); ok=np.isfinite(d); y=x.reshape(-1,3)
                if ok.any(): hp,hr_=Hn[0][i[ok]],Hn[1][i[ok]]; e=y[ok]-hp; pn=np.clip(hr_-d[ok],0,.02); jj=np.broadcast_to(np.arange(k),(G,k)).ravel()[ok]; wt=np.clip(jj/2.,0,1); y=y.copy(); y[ok]+=e/np.maximum(d[ok],1e-6)[:,None]*(pn*.8*wt)[:,None]+Hn[3][i[ok]]*(.45*wt*(pn>0))[:,None]; x=y.reshape(x.shape)
        return x,xp
    tree=cKDTree(V)
    pb[0]=bend[0]; x=((g0+g1*pb[0])@T[:3,:3].T+T[:3,3]) if locks else x; xp=x.copy()
    for _ in range(600 if locks else 60): x,xp=step(x,xp,T,V,Nn,sub)      # let it hang before the first frame
    for f in range(m.n):
        Mc=None if chair is None else chair[f]; T1,V1,N1,h_,q_=state(f); tree=cKDTree(V1)
        pb[0]=bend[f]; Hn=None if hands is None else (hands[0][f],hands[1],cKDTree(hands[0][f]),(hands[0][f]-hands[0][max(f-1,0)])/sub/2)
        for j in range(sub): u_=(j+1)/sub; Tm=Tp*(1-u_)+T1*u_; Tm[:3,:3]=np.linalg.qr(Tm[:3,:3])[0]*np.sign(np.diag(np.linalg.qr(Tm[:3,:3])[1])); x,xp=step(x,xp,Tm,V1,N1,sub,(T1@np.array([0,0,1.55,1])-Tp@np.array([0,0,1.55,1]))[:3]/sub)
        Tp=T1; S[f]=((x-T1[:3,3])@T1[:3,:3]-g0); T_[f]=T1; hip[f]=h_; hd[f]=q_
        if f%60==0: print('hair',f,round(time.time()-t0,1),'s; farthest from combed cm',round(100*float(np.linalg.norm(S[f],axis=2).max()),1),flush=True)
    np.savez(out,S=S,i=ii.astype(np.int32),w=ww.astype('f'),hip=hip,head=hd,n=m.n,F=F[pick].astype('f'))
class Hair:
    def __init__(s,m,c):
        s.m=m; q=c['S']
        for _ in range(3): q=np.concatenate([q[:,:,:1],.25*q[:,:,:-2]+.5*q[:,:,1:-1]+.25*q[:,:,2:],q[:,:,-1:]],2)
        q[1:-1]=.25*q[:-2]+.5*q[1:-1]+.25*q[2:]; s.S=q
        s.i,s.w=c['i'],c['w']; KK=m.X0.shape[1]; k=s.S.shape[2]; t=np.linspace(0,k-1,KK); s.a=np.minimum(t.astype(int),k-2); s.f=(t-s.a)[None,:,None].astype('f'); s.R=np.linalg.inv(m.HM[:3,:3]).T.astype('f')
    def frame(s,f):
        g=s.S[f]@s.R; g=g[:,s.a]*(1-s.f)+g[:,s.a+1]*s.f; D=np.zeros_like(s.m.X0)
        for j in range(s.i.shape[1]): D+=g[s.i[:,j]]*s.w[:,j,None,None]
        s.m.hair.data.position_data.foreach_set('vector',(s.m.X0+D).ravel()); s.m.hair.data.update_tag()
def cams(A,hip,hd,c):
    from scipy.ndimage import gaussian_filter1d as gf
    gh=gf(hd,14,axis=0,mode='nearest'); hs,hh=gf(hip,8,axis=0,mode='nearest'),gf(hd,6,axis=0,mode='nearest'); a,b=A.a,A.b or len(hip); mid=hd[a:b].mean(0)
    def at(f):
        u=(f-a)/max(1,b-1-a); h,q=hs[f],hh[f]
        if A.cam=='chest': v=u*u*(3-2*u); D=1.42-.20*v; e=mid*.4+gh[f]*.6; c.location=(e[0]*.5+mid[0]*.5+.22*D,mid[1]-.975*D,mid[2]+.105); look(c,(e[0]+.01,mid[1],e[2]*.5+mid[2]*.5-.05+.02*v)); c.data.lens=66; c.data.dof.use_dof=True; c.data.dof.focus_distance=D-.08; c.data.dof.aperture_fstop=2.8
        elif A.cam=='face': c.location=(mid[0]+.03,mid[1]-1.25,mid[2]+.085); look(c,(mid[0],mid[1],mid[2]+.03)); c.data.lens=88
        elif A.cam=='orbit': an=np.radians(-28+118*(3*u*u-2*u**3)); c.location=(h[0]+4.*np.sin(an),h[1]-4.*np.cos(an),1.15); look(c,(h[0],h[1],.85)); c.data.lens=61
        elif A.cam=='full': c.location=(h[0]+1.15,h[1]-4.3,1.2); look(c,(h[0],h[1],.83)); c.data.lens=62
        elif A.cam=='talk': v=u*u*(3-2*u); D=2.2-.75*v; c.location=(mid[0]+.30*D,mid[1]-.95*D,mid[2]+.05); look(c,(mid[0]+.02,mid[1],mid[2]-.22+.12*v)); c.data.lens=62; c.data.dof.use_dof=True; c.data.dof.focus_distance=D; c.data.dof.aperture_fstop=2.8
        else: e,g,l=eval(A.cam); c.location=(np.array(e)+[h[0],h[1],0]).tolist(); look(c,(np.array(g)+[h[0],h[1],0]).tolist()); c.data.lens=l
        return h
    return at
def exr_reader():
    """lib.render_strands reads its picture layers with OpenEXR; Blender's own OpenImageIO gives the same"""
    import types,glob; sys.path+=glob.glob(os.path.join(os.path.dirname(bpy.__file__),'../../../python/lib/python3*/site-packages')); import OpenImageIO as oi
    class File:
        def __init__(s,f,**k):
            s.parts=[]; i=oi.ImageInput.open(f); n=0
            while i.seek_subimage(n,0): d=i.spec(); a=i.read_image(n,0,0,d.nchannels,'float'); s.parts.append(types.SimpleNamespace(channels={c:types.SimpleNamespace(pixels=a[...,j]) for j,c in enumerate(d.channelnames)})); n+=1
            i.close()
    m=types.ModuleType('OpenEXR'); m.File=File; sys.modules['OpenEXR']=m
def finish(p,grain=.004,glow=.07):
    """camera things, as in the portraits: a little bloom, fall-off at the edges, fine grain that changes from frame to frame"""
    from PIL import Image; from scipy.ndimage import gaussian_filter as gf
    a=np.asarray(Image.open(p).convert('RGB')).astype(np.float32)/255; h,w=a.shape[:2]; b=np.stack([gf(np.clip(a[...,i]-.72,0,1),w/60) for i in range(3)],-1); a=a+b*glow*4; y,x=np.mgrid[0:h,0:w]; r=np.hypot((x-w/2)/w,(y-h/2)/h); a*=(1-.22*np.clip(r-.25,0,1)**1.3*2)[...,None]
    n=gf(np.random.default_rng(int(''.join(c for c in os.path.basename(p) if c.isdigit()))).normal(size=(h,w)),.6)[...,None]; Image.fromarray((np.clip(a+n*grain*1.6*(1-.5*a),0,1)*255).astype(np.uint8)).save(p,quality=95)
def hall(stage):
    """the same room made long, for running: wood floor, a wall of evening windows on her right with round lamps between them"""
    fl=wl=None
    for o in list(bpy.data.objects):
        if o.type!='MESH': continue
        n=o.data.materials[0].name if o.data.materials else ''
        if n=='wood': o.scale=(1,3.2,1); o.location.y=-9; t=o.data.materials[0].node_tree; [setattr(q.inputs['Scale'],'default_value',(5.5,.7*3.2,1.)) for q in t.nodes if q.type=='MAPPING']
        else:
            if n=='wall': wl=o.data.materials[0]
            bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_plane_add(size=1,location=(-3.9,-9,2.5),rotation=(0,math.pi/2,0)); o=bpy.context.object; o.scale=(5,46,1); o.data.materials.append(wl); bpy.ops.mesh.primitive_plane_add(size=1,location=(0,12,2.5),rotation=(math.pi/2,0,0)); o=bpy.context.object; o.scale=(16,5,1); o.data.materials.append(wl)
    g=stage.glow('sky',(.62,.74,1.),.75); l=stage.glow('lamp',(1.,.56,.24),11.); sh=stage.simple('shelf',(.09,.055,.035),.5)
    for i in range(14):
        y=8-2.9*i; bpy.ops.mesh.primitive_plane_add(size=1,location=(-3.85,y,1.75),rotation=(0,math.pi/2,0)); o=bpy.context.object; o.scale=(1.9,1.15,1); o.data.materials.append(g)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.10,location=(-3.6,y-1.45,1.95-.25*(i%2))); bpy.context.object.data.materials.append(l); bpy.ops.mesh.primitive_cube_add(size=1,location=(-3.65,y-1.45,.35)); o=bpy.context.object; o.scale=(.45,1.2,.7); o.data.materials.append(sh)
def draw(A):
    sc=reset(); C=np.load(A.cache); W,H=map(int,A.size.split('x'))
    if A.office: from sets import office; office(); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type=='LIGHT' and abs(o.location.z-1.1)<.02 and abs(o.location.x)<.1]
    elif A.room: import importlib.util as iu; q_=iu.spec_from_file_location('maya_stage',os.path.join(H_,'../../src/stage.py')); stage=iu.module_from_spec(q_); sys.path.append(os.path.join(H_,'../../src')); q_.loader.exec_module(stage); stage.room((0,-.05,1.5),A.cam in('face','talk','chest')); A.hall and hall(stage)
    else: from play import studio; studio(); world((.72,.77,.84),.26)
    m=Maya(A.turns); hip,hd=C['hip'].copy(),C['head'].copy()
    if A.at: m.shift=np.array(eval(A.at),float)-[hip[A.a][0],hip[A.a][1],0]; m.shift[2]=0; hip+=m.shift; hd+=m.shift
    if A.chair:
        sys.path.insert(0,os.path.join(H_,'../../world')); import chair; chair.build(); r=bpy.data.objects['chair']; q=eval(A.chair); r.location=(hip[q[0]][0]+q[1],hip[q[0]][1]+q[2],0)
    hr=Hair(m,C); c=camera(50); at=cams(A,hip,hd,c); close=A.cam in('face','talk','chest')
    if A.office: K=[area((-1.15,-1.75,1.95),(0,0,1.4),1.25,44,(1,.95,.88)),area((1.5,-1.6,1.25),(0,0,1.4),1.5,15,(.92,.95,1)),area((1.0,1.6,2.3),(0,0,1.45),.7,24,(1,.92,.80))]
    elif A.room: K=sorted([o for o in bpy.data.objects if o.type=='LIGHT'],key=lambda o:['window','bounce','lamp behind'].index(o.name))
    else: K=[area((-1.9,-3.0,2.0),(0,0,1.15),2.3,170,(1,.95,.90)),area((1.9,-2.6,.9),(0,0,1.2),2.4,60,(.94,.96,1)),area((1.7,2.1,2.7),(0,0,1.2),.8,85,(1,.97,.92))]
    K[1].visible_glossy=False; K[0].data.specular_factor=1. if A.room else .45 if not A.office else .7; L0=[np.array(k.location) for k in K]
    for n,o in m.O.items():
        for md in o.modifiers:
            if md.type=='SUBSURF': md.levels=0; md.render_levels=(2 if n=='maya_body' and A.cam in('face','chest') else 1)
    if A.cam!='face' and 'maya_fuzz' in m.O: m.O['maya_fuzz'].hide_render=True
    far=not close or A.cam in('talk','chest')
    if far:      # seen from further off: fewer, thicker hairs, smaller skin pictures
        n0=len(m.X0); kp=np.arange(0,n0,2 if close else 3); h=m.hair; K_=m.X0.shape[1]; cv=bpy.data.hair_curves.new('far'); cv.add_curves([K_]*len(kp)); r=np.empty(n0*K_,'f'); h.data.attributes['radius'].data.foreach_get('value',r); r=r.reshape(n0,K_)[kp]*(1.42 if close else 1.75); [cv.materials.append(q) for q in h.data.materials]
        for q in h.data.attributes:
            if q.domain=='CURVE' and q.data_type=='FLOAT': v=np.empty(n0,'f'); q.data.foreach_get('value',v); z=cv.attributes.new(q.name,'FLOAT','CURVE'); z.data.foreach_set('value',v[kp])
        z=cv.attributes.get('radius') or cv.attributes.new('radius','FLOAT','POINT'); z.data.foreach_set('value',r.ravel()); cv.position_data.foreach_set('vector',m.X0[kp].ravel()); h.data=cv; m.X0=m.X0[kp]; hr.i,hr.w=hr.i[kp],hr.w[kp]; m.O['maya_trousers'].modifiers['sub'].render_levels=0
        for nm in(() if close else('maya_sweater','maya_collar')):      # fine knit turns to glitter when it is smaller than a dot of the picture
            for q in m.O[nm].material_slots[0].material.node_tree.nodes:
                if q.type=='BUMP' and not q.inputs['Strength'].is_linked: q.inputs['Strength'].default_value*=.45
                if q.type=='BSDF_PRINCIPLED': q.inputs['Sheen Weight'].default_value*=.3; q.inputs['Specular IOR Level'].default_value*=.4
        for q in bpy.data.images:
            if q.size[0]>=4096: q.scale(*((2048,2048) if close else (1024,1024)))
            elif q.size[0]>=2048 and q.size[1]>=2048: q.scale(1024,1024)
    if A.room:
        K[2].data.energy*=.22 if close else .5; K[2].data.size*=2.2
        if not close: K[0].data.size*=.42; K[0].data.size_y*=.42; K[1].data.energy*=.8; c.data.dof.use_dof=True; c.data.dof.aperture_fstop=.8
        for o in bpy.data.objects:
            if o.name.startswith('Sphere') and close: o.location.x-=1.15
    if far and not(A.room and os.environ.get('REALHAIR')) or os.environ.get('BLACK'):      # pale walls all round would turn black hair grey
        b=bpy.data.materials.new('blackhair'); t=NT(b); t.out(t.n('BsdfPrincipled',{'Base Color':(.0075,.0052,.0042) if not os.environ.get('BLACK') else (.013,.0082,.0058),'Roughness':float(os.environ.get('ROUGH','.46')) if not close else .40,'Specular IOR Level':float(os.environ.get('SPEC','.20')) if not close else .30,'Anisotropic':.5}).outputs[0]); m.hair.data.materials.clear(); m.hair.data.materials.append(b)
    y=sc.cycles; y.max_bounces=3; y.transmission_bounces=1; y.glossy_bounces=2; y.diffuse_bounces=1; y.transparent_max_bounces=6
    if A.room and os.environ.get('REALHAIR'): y.max_bounces=8; y.transmission_bounces=8; y.glossy_bounces=6; y.diffuse_bounces=2; y.transparent_max_bounces=10      # light has to pass through many hairs, or hair in shade turns black
    if A.threads: sc.render.threads_mode='FIXED'; sc.render.threads=A.threads
    os.makedirs(A.out,exist_ok=True); a,b=map(int,A.part.split('/')); fs=[int(x) for x in A.frames.split(',')] if A.frames else list(range(A.a,A.b or m.n,A.step))[a::b]; T=[]
    if A.room and os.environ.get('REALHAIR'): m.hair.pass_index=7; exr_reader(); import importlib.util as iu; q_=iu.spec_from_file_location('maya_lib',os.path.join(H_,'../../src/lib.py')); sl=iu.module_from_spec(q_); q_.loader.exec_module(sl)
    for f in fs:
        p=f'{A.out}/{f:04d}.jpg'
        if os.path.exists(p): continue
        t=time.time(); m.pose(f); hr.frame(f); h=at(f)
        for k,l in zip(K,L0): k.location=(l+[h[0],h[1],0]).tolist()
        if A.room and not close: v=np.array(c.matrix_basis.to_3x3())@np.array([0,0,-1.]); c.data.dof.focus_distance=float((np.array(hd[f])-np.array(c.location))@v)
        if A.room and os.environ.get('REALHAIR'): sl.render_strands(p,W,H,A.spp,keep=.12 if close else float(os.environ.get('KEEP','0')),strand=.7 if close else float(os.environ.get('STRAND','.12')))
        else: render(p,W,H,A.spp)
        A.room and finish(p); T.append(time.time()-t)
    print('drawn',len(T),round(float(np.mean(T)),2) if T else 0,[round(x,1) for x in T[:4]])
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('do'); ap.add_argument('turns'); ap.add_argument('cache'); ap.add_argument('out',nargs='?'); ap.add_argument('--cam',default='full'); ap.add_argument('--size',default='432x768'); ap.add_argument('--spp',type=int,default=10); ap.add_argument('--step',type=int,default=1); ap.add_argument('--frames'); ap.add_argument('--a',type=int,default=0); ap.add_argument('--b',type=int); ap.add_argument('--part',default='0/1'); ap.add_argument('--threads',type=int,default=0); ap.add_argument('--office',action='store_true'); ap.add_argument('--room',action='store_true'); ap.add_argument('--hall',action='store_true'); ap.add_argument('--chair'); ap.add_argument('--at'); A=ap.parse_args(); prep(A.turns,A.cache) if A.do=='prep' else draw(A)
