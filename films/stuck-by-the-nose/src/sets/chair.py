"""Office chair with an elastic net back.
  import chair; ch=chair.build()            # root empty chair, faces -Y, seat centre above origin
  bpy.data.objects['chair_hook']            # the caught point. Move / keyframe / constrain it to a nose ring.
        ['grip'] 1 = caught, 0 = let go      # keyframe to 0 and the net springs back by itself
  ch.pull(frame, direction, metres)          # simple way to key a pull
  ch.bake(f0,f1)                             # solve the net for those frames (run after animating)
  ch.pose()                                  # solve one still for the current hook position"""
import bpy, math, os, sys, numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import wl, chair_net
from mathutils import Vector
from scipy.spatial import cKDTree
ZB,ZT=.60,1.075; ZC=(ZB+ZT)/2; HB=(ZT-ZB)/2; FR=.0125   # frame centre line, frame half thickness
def halfw(z): t=(z-ZB)/(ZT-ZB); return .2+.034*np.sin(np.clip(t,0,1)*np.pi*.62)
def surf(P):
    P=np.asarray(P,float); x,z=P[...,0],P[...,1]; t=(z-ZB)/(ZT-ZB)
    y=.215+.10*t+.055*t*t-.035*np.exp(-((z-.74)/.11)**2)-.62*x*x
    return np.stack([x,y,z],-1)
def outline(n=360,off=0,p=4.6):
    a=np.linspace(0,2*np.pi,n,endpoint=False); C,S=np.cos(a),np.sin(a); f=lambda v:np.sign(v)*np.abs(v)**(2/p)
    z=ZC+HB*f(S); x=halfw(z)*f(C); P=np.stack([x,z],1)
    # even spacing
    Q=np.vstack([P,P[:1]]); d=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]; u=np.linspace(0,d[-1],n,endpoint=False)
    P=np.stack([np.interp(u,d,Q[:,i]) for i in (0,1)],1)
    if off:
        T=np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1,keepdims=True); P=P+off*np.stack([T[:,1],-T[:,0]],1)
    return P
_O=outline(1440); _T=cKDTree(_O)
def sd(Q):
    """signed distance to the frame centre line, negative inside"""
    Q=np.asarray(Q,float); d,i=_T.query(Q); t=np.roll(_O,-1,0)[i]-np.roll(_O,1,0)[i]; r=Q-_O[i]
    return np.where(t[:,0]*r[:,1]-t[:,1]*r[:,0]>0,-d,d)
def snorm(P,e=1e-4):
    P=np.asarray(P,float); a=surf(P+[e,0])-surf(P-[e,0]); b=surf(P+[0,e])-surf(P-[0,e]); n=np.cross(a,b); return n/np.linalg.norm(n,axis=1,keepdims=True)  # points to -Y (sitter)

def net_material(col='#cfeadd'):
    m=bpy.data.materials.new('chair_net'); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']; L=t.links.new; N=t.nodes.new
    c=wl.hexc(col); b.inputs['Roughness'].default_value=.42; b.inputs['Subsurface Weight'].default_value=.0; b.inputs['Sheen Weight'].default_value=.15; b.inputs['Specular IOR Level'].default_value=.45
    uv=N('ShaderNodeUVMap'); uv.uv_map='UV'; sep=N('ShaderNodeSeparateXYZ'); L(uv.outputs[0],sep.inputs[0])
    # twisted filaments: stripes that wind round the thread
    def math_(op,a,b_=0,c_=0):
        n=N('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b_,c_)):
            if hasattr(v,'is_output'): L(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    ph=math_('ADD',math_('MULTIPLY',sep.outputs[0],5.2),math_('MULTIPLY',sep.outputs[1],6.2832*3))
    st=math_('MULTIPLY_ADD',math_('SINE',ph),.5,.5); st=math_('POWER',st,.6)
    no=N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=900; tc=N('ShaderNodeTexCoord'); L(tc.outputs['Object'],no.inputs[0])
    h=math_('ADD',st,math_('MULTIPLY',no.outputs[0],.35)); bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.55; bp.inputs['Distance'].default_value=.00012
    L(h,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    mx=N('ShaderNodeMix'); mx.data_type='RGBA'; L(st,mx.inputs[0]); mx.inputs[6].default_value=(*[v*.62 for v in c],1); mx.inputs[7].default_value=(*c,1); L(mx.outputs[2],b.inputs['Base Color'])
    m.diffuse_color=(*c,1); return m

class Chair: pass
def build(name='chair',detail='std',hook=(0,1.024),net_color='#cfeadd'):
    ch=Chair(); C=ch.coll=wl.coll(name); R=ch.root=wl.empty(name,(0,0,0),C,size=.3); M=wl.mat; ch.name=name
    frame=M('chair_frame','#2b2e33',.52,bump=.5,scale=900,rvar=.06,mscale=30)
    soft=M('chair_rubber','#111214',.62); alu=M('chair_alu','#c4c7cb',.3,1); fab=M('chair_fabric','#3a4046',.9,bump=.8,scale=900,detail=3,mottle=.12,mscale=500,sheen=.35)
    accent=M('chair_accent','#a9dccb',.4)
    BK=wl.empty(name+'_back',(0,0,0),C,R); ST=wl.empty(name+'_seat',(0,0,0),C,R)
    # back frame
    O=outline(300); P3=surf(O); NN=snorm(O)
    sec=wl.ell(.0118,FR,28,2.7); ch.frame=wl.sweep(name+'_frame',P3,sec,NN,frame,C,BK,closed=True)
    # inner carrier strip that grips the net
    O2=outline(300,-.0128); wl.sweep(name+'_lip',surf(O2),wl.ell(.0032,.0042,14,2.6),snorm(O2),soft,C,BK,closed=True)
    # carrying arms: from the lower corners, round behind the seat, to the hub
    for sx in (-1,1):
        a=surf(np.array([[sx*.196,.72]]))[0]; pts=[a+[0,.004,.05],a+[0,.010,-.01],(sx*.192,.232,.60),(sx*.165,.225,.50),(sx*.105,.17,.425),(sx*.045,.09,.405),(sx*.02,.03,.405)]
        P=wl.catmull(pts,10); n=len(P); u=np.linspace(0,1,n); sc=np.stack([.55+.75*np.sin(np.clip(u*1.15,0,1)*np.pi*.5),.75+.35*u],1)
        wl.sweep(f'{name}_arm{"LR"[sx>0]}',P,wl.ell(.015,.011,24,2.8),(0,1,.3),alu,C,BK,scale=sc)
    # lumbar pad sits behind the net, low, clear of faces
    x=np.linspace(-.193,.193,41); q=surf(np.stack([x,0*x+.735],1))+np.stack([0*x,.020-.010*np.abs(x/.193)**3,0*x],1)
    w=np.interp(np.abs(x),[0,.12,.193],[1,1,.45]); wl.sweep(name+'_lumbar',q,wl.ell(.024,.0045,24,3.2),(0,1,0),frame,C,BK,scale=np.stack([w,0*w+1],1))
    # seat
    seat=wl.pillow(name+'_cushion',(.49,.47,.085),5,1,fab,C,ST,(0,-.02,.478),crown=.006)
    V=np.empty(len(seat.data.vertices)*3,'f'); seat.data.vertices.foreach_get('co',V); V=V.reshape(-1,3)
    f=np.clip((-V[:,1]-.10)/.14,0,1); V[:,2]-=.034*f*f; V[:,2]+=.012*(V[:,0]/.245)**2; V[:,0]*=1-.05*np.clip(V[:,1]/.23,0,1); seat.data.vertices.foreach_set('co',V.ravel())
    pan=wl.pillow(name+'_pan',(.455,.435,.03),5,1,frame,C,ST,(0,-.02,.442))
    # welt line round the cushion
    a=np.linspace(0,2*np.pi,120,endpoint=False); f2=lambda v:np.sign(v)*np.abs(v)**(2/5); px,py=.2455*f2(np.cos(a)),.2355*f2(np.sin(a))
    pz=-.034*np.clip((-py-.10)/.14,0,1)**2+.012*(px/.245)**2; px=px*(1-.05*np.clip(py/.23,0,1))
    wl.tube(name+'_welt',np.stack([px,py-.02,pz+.478],1),.0032,soft,C,ST,closed=True,n=10,smoothpath=False)
    # mechanism, lever, gas lift, base
    wl.box(name+'_mech',(.15,.20,.05),(0,.01,.402),frame,C,ST,.012); wl.tube(name+'_lever',[(.07,-.03,.40),(.15,-.04,.398),(.215,-.045,.404)],.005,frame,C,ST,n=12)
    wl.pillow(name+'_knob',(.05,.018,.012),3,1,frame,C,ST,(.23,-.046,.405),n=16)
    wl.cyl(name+'_lift1',.014,.15,(0,0,.315),alu,C,ST); wl.cyl(name+'_lift2',.025,.20,(0,0,.195),frame,C,ST)
    B=ch.base=wl.empty(name+'_base',(0,0,0),C,R)
    wl.lathe(name+'_hub',[(0,.150),(.034,.150),(.040,.142),(.043,.09),(.038,.078),(0,.078)],alu,C,B)
    for i in range(5):
        t=math.radians(72*i+18); d=np.array([math.cos(t),math.sin(t),0]); r=np.linspace(.03,.305,16); z=.122-.050*(r/.305)**1.6
        wl.sweep(f'{name}_leg{i}',d[None]*r[:,None]+np.stack([0*r,0*r,z],1),wl.ell(.021,.012,20,3),(0,0,1),alu,C,B,scale=np.stack([np.linspace(1.15,.72,16),np.linspace(1.25,.75,16)],1))
        cs=wl.empty(f'wheel_{i+1}' if name=='chair' else f'{name}_wheel_{i+1}',tuple(d*.300),C,B); cs.rotation_euler.z=t+1.1
        wl.cyl(f'{name}_stem{i}',.0055,.03,(0,0,.062),alu,C,cs,n=16)
        for s_ in (-1,1): wl.lathe(f'{name}_wheel{i}{s_}',[(0,-.009),(.020,-.009),(.0265,-.006),(.0275,0),(.0265,.006),(.020,.009),(.010,.0075),(0,.0075)] if s_>0 else [(0,-.0075),(.010,-.0075),(.020,-.009),(.0265,-.006),(.0275,0),(.0265,.006),(.020,.009),(0,.009)],soft,C,cs,28,(s_*.0135,.013,.0275),'x')
        wl.pillow(f'{name}_fork{i}',(.013,.046,.044),3,1,frame,C,cs,(0,.010,.037),n=16)
    # the net
    kw=dict(std=dict(ts=(.2,.5,.8),P=4),hero=dict(ts=(.08,.2,.36,.5,.64,.8,.92),P=8),lite=dict(ts=(.25,.75),P=3))[detail]
    net=ch.net=chair_net.Net(surf,sd,hook=hook,bounds=(-.26,.26,.57,1.1),**kw); net.setup()
    ch.X=net.rest.copy(); ch.netobj=wl.meshobj(name+'_mesh',net.expand(ch.X),net.F,net_material(net_color),C,BK,uv=net.UV)
    A=ch.anchor=wl.empty('anchor_nose' if name=='chair' else name+'_anchor',tuple(net.rest[net.M]+[0,.0012,0]),C,BK,.01)
    print('net',len(net.cells),'cells',net.nv,'verts')
    # frame collision (dense frame line, local space)
    D=surf(outline(1800)); kd=cKDTree(D); rad=FR+.0012; free=~net.pin; far=net.sd<-.012; idx=np.where(free[:-1]&far)[0]
    def collide(Z):
        q=Z[idx]; d,i=kd.query(q,distance_upper_bound=rad); h=np.isfinite(d)
        if h.any(): v=q[h]-D[i[h]]; Z=Z.copy(); Z[idx[h]]=D[i[h]]+v*(rad/np.maximum(d[h],1e-6))[:,None]
        return Z,idx[h]
    ch.collide=collide
    H=ch.hook=wl.empty(name+'_hook',tuple(net.rest[net.M]),C,R,.02,'SPHERE'); H['grip']=1.0; H.id_properties_ui('grip').update(min=0.,max=1.); ch.home=Vector(net.rest[net.M])
    ch.pull=lambda f,d,m:pull(ch,f,d,m); ch.bake=lambda *a,**k:bake(ch,*a,**k); ch.pose=lambda **k:pose(ch,**k); ch.grip=lambda f,v:grip(ch,f,v)
    return ch
def pull(ch,frame,direction,metres):
    """Key the hook 'metres' away from its home along direction (chair space: -Y towards the sitter, Z up)."""
    ch.hook.location=ch.home+Vector(direction).normalized()*metres; ch.hook.keyframe_insert('location',frame=frame)
def grip(ch,frame,v):
    ch.hook['grip']=float(v); ch.hook.keyframe_insert('["grip"]',frame=frame)
    for l in ch.hook.animation_data.action.layers if ch.hook.animation_data.action.layers else []:
        for st in l.strips:
            for b in st.channelbags:
                for fc in b.fcurves:
                    if 'grip' in fc.data_path:
                        for k in fc.keyframe_points: k.interpolation='CONSTANT'
def _state(ch):
    dg=bpy.context.evaluated_depsgraph_get(); h=ch.hook.evaluated_get(dg); r=ch.root.evaluated_get(dg)
    return np.array(r.matrix_world.inverted()@h.matrix_world.translation), float(h.get('grip',1))
def pose(ch,n=24):
    bpy.context.view_layer.update(); t,g=_state(ch); ch.X=ch.net.settle(t,ch.collide,n) if g>.5 else ch.net.rest.copy()
    ch.netobj.data.vertices.foreach_set('co',ch.net.expand(ch.X).astype('f').ravel()); ch.netobj.data.update(); return ch.X
def solve(ch,f0,f1,fps=None,sub=None,preroll=20):
    """Returns (frames, nodes, 3) net states."""
    s=bpy.context.scene; fps=fps or s.render.fps; net=ch.net; sub=sub or max(1,round(120/fps)); net.setup(h=1/(fps*sub)); T=[]
    for f in range(f0,f1+1): s.frame_set(f); T.append(_state(ch))
    X=net.settle(T[0][0],ch.collide) if T[0][1]>.5 else net.rest.copy(); V=np.zeros_like(X); out=[X]
    for i in range(1,len(T)):
        for k in range(sub):
            g=T[i][1]>.5; a=T[i-1][0] if T[i-1][1]>.5 else X[net.M]; tgt=a+(T[i][0]-a)*((k+1)/sub)
            X,V=net.step(X,V,tgt if g else None,ch.collide)
        out.append(X)
    return np.array(out)
def bake(ch,f0,f1,cache=None,nodes=None):
    """Solve and attach as a point cache, so any frame (and motion blur) renders straight away."""
    N=solve(ch,f0,f1) if nodes is None else nodes; cache=cache or f'{ch.name}_{f0}_{f1}.pc2'
    chair_net.write_pc2(cache,(ch.net.expand(x) for x in N),ch.net.nv,f0)
    m=ch.netobj.modifiers.get('cache') or ch.netobj.modifiers.new('cache','MESH_CACHE'); m.cache_format='PC2'; m.filepath=cache; m.frame_start=f0; m.play_mode='SCENE'; m.interpolation='LINEAR'
    m.forward_axis='POS_Y'; m.up_axis='POS_Z'; return N
