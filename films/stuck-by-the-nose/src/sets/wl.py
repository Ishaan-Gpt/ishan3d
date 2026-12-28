"""Shared helpers for every set piece. Metres, Z up. Import with: sys.path.insert(0, WORLD); import wl"""
import bpy, math, sys, time, os
import numpy as np
from mathutils import Vector, Matrix
WORLD=os.path.dirname(os.path.abspath(__file__))

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); return setup()
def setup(samples=48):
    s=bpy.context.scene
    try: bpy.ops.preferences.addon_enable(module='cycles')
    except Exception: pass
    s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'
    c.samples=samples; c.use_adaptive_sampling=True; c.adaptive_threshold=.04
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=5; c.diffuse_bounces=3; c.glossy_bounces=3; c.transmission_bounces=4; c.transparent_max_bounces=8
    c.sample_clamp_indirect=4; c.caustics_reflective=False; c.caustics_refractive=False
    s.render.use_persistent_data=True; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Base Contrast'
    return s
def coll(name,parent=None):
    c=bpy.data.collections.get(name)
    if not c:
        c=bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c
def link(o,c=None):
    (c or bpy.context.scene.collection).objects.link(o); return o
def empty(name,loc=(0,0,0),c=None,parent=None,size=.05,kind='PLAIN_AXES'):
    o=bpy.data.objects.new(name,None); o.location=loc; o.empty_display_size=size; o.empty_display_type=kind
    link(o,c); o.parent=parent; return o
def hexc(h):
    h=h.lstrip('#'); v=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v)

# ---------- materials
def mat(name,col='#808080',rough=.5,metal=0,bump=0,scale=400,detail=2,mottle=0,mscale=8,rvar=0,coat=0,spec=None,emit=0,trans=0,sheen=0,stretch=None,alpha=1,subs=0):
    """Principled material with optional grain (bump), colour mottling and roughness variation, object space."""
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; b=t.nodes.get('Principled BSDF')
    c=hexc(col) if isinstance(col,str) else col
    b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.08
    b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Transmission Weight'].default_value=trans; b.inputs['Alpha'].default_value=alpha
    if spec is not None: b.inputs['Specular IOR Level'].default_value=spec
    if subs:
        b.inputs['Subsurface Weight'].default_value=subs; b.inputs['Subsurface Scale'].default_value=.002
    if emit: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=emit
    m.diffuse_color=(*c,1)
    if bump or mottle or rvar:
        tc=t.nodes.new('ShaderNodeTexCoord'); mp=t.nodes.new('ShaderNodeMapping'); t.links.new(tc.outputs['Object'],mp.inputs[0])
        if stretch: mp.inputs['Scale'].default_value=stretch
        if bump:
            n=t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; t.links.new(mp.outputs[0],n.inputs['Vector'])
            bp=t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=min(1,bump); bp.inputs['Distance'].default_value=.6/scale
            t.links.new(n.outputs[0],bp.inputs['Height']); t.links.new(bp.outputs[0],b.inputs['Normal'])
        if mottle or rvar:
            n=t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=mscale; n.inputs['Detail'].default_value=5; t.links.new(mp.outputs[0],n.inputs['Vector'])
            if mottle:
                r=t.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.3; r.inputs['From Max'].default_value=.7
                r.inputs['To Min'].default_value=1-mottle; r.inputs['To Max'].default_value=1+mottle; t.links.new(n.outputs[0],r.inputs[0])
                h=t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Color'].default_value=(*c,1); t.links.new(r.outputs[0],h.inputs['Value']); t.links.new(h.outputs[0],b.inputs['Base Color'])
            if rvar:
                r=t.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.3; r.inputs['From Max'].default_value=.7
                r.inputs['To Min'].default_value=max(.02,rough-rvar); r.inputs['To Max'].default_value=min(1,rough+rvar); t.links.new(n.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],b.inputs['Roughness'])
    return m

# ---------- geometry
def meshobj(name,V,F,m=None,c=None,parent=None,smooth=True,uv=None):
    me=bpy.data.meshes.new(name); V=np.asarray(V,dtype=np.float32)
    if isinstance(F,np.ndarray):
        k=F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel())
        me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32))
        me.update(calc_edges=True)
    else: me.from_pydata(V.tolist(),[],[list(map(int,f)) for f in F]); me.update()
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    if uv is not None:
        u=me.uv_layers.new(name='UV'); u.data.foreach_set('uv',np.asarray(uv,dtype=np.float32).ravel())
    if m: me.materials.append(m)
    o=bpy.data.objects.new(name,me); link(o,c); o.parent=parent; return o
def fix_normals(o):
    import bmesh
    b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(o.data); b.free(); return o
def autosmooth(o,deg=35):
    o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),bool))
    o.data.set_sharp_from_angle(angle=math.radians(deg)); return o
def bevel(o,w=.004,seg=3,angle=30):
    b=o.modifiers.new('Bevel','BEVEL'); b.width=w; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=math.radians(angle); b.harden_normals=True
    o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),bool)); return o
def subsurf(o,v=1,r=2):
    b=o.modifiers.new('Subsurf','SUBSURF'); b.levels=v; b.render_levels=r; return o
def box(name,size,loc=(0,0,0),m=None,c=None,parent=None,bev=.004,seg=3,rot=None):
    if isinstance(parent,(int,float)): bev,parent=parent,None
    x,y,z=[a/2 for a in size]
    V=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    F=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    o=meshobj(name,V,F,m,c,parent,smooth=False); o.location=loc
    if rot: o.rotation_euler=rot
    if bev: bevel(o,min(bev,min(size)*.49),seg)
    return o
def prism(name,pts,depth,m=None,c=None,parent=None,axis='y',bev=.003,seg=2,loc=(0,0,0)):
    """Extrude a 2D outline [(a,b)..]. axis y: a->x b->z; axis x: a->y b->z; axis z: a->x b->y. Centred on depth."""
    n=len(pts); d=depth/2; f={'y':lambda a,b,e:(a,e,b),'x':lambda a,b,e:(e,a,b),'z':lambda a,b,e:(a,b,e)}[axis]
    V=[f(a,b,-d) for a,b in pts]+[f(a,b,d) for a,b in pts]
    F=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    o=meshobj(name,V,F,m,c,parent,smooth=False); fix_normals(o); o.location=loc
    if bev: bevel(o,bev,seg)
    return o
def roundrect(w,h,r,n=6,cx=0,cy=0):
    p=[]
    for sx,sy,a0 in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(n+1):
            a=math.radians(a0+90*i/n); p.append((cx+sx*(w/2-r)+r*math.cos(a),cy+sy*(h/2-r)+r*math.sin(a)))
    return p
def cyl(name,r,h,loc=(0,0,0),m=None,c=None,parent=None,axis='z',n=40,bev=.002,r2=None):
    r2=r if r2 is None else r2; a=np.linspace(0,2*np.pi,n,endpoint=False); C,S=np.cos(a),np.sin(a)
    V=np.concatenate([np.stack([C*r,S*r,-h/2+0*a],1),np.stack([C*r2,S*r2,h/2+0*a],1)])
    if axis=='x': V=V[:,[2,0,1]]
    if axis=='y': V=V[:,[1,2,0]]
    F=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    o=meshobj(name,V,F,m,c,parent); o.location=loc
    if bev: bevel(o,bev,2,40)
    return o
def lathe(name,prof,m=None,c=None,parent=None,n=48,loc=(0,0,0),axis='z',closed=False):
    """prof: [(radius, height)...]"""
    P=np.array(prof,float); a=np.linspace(0,2*np.pi,n,endpoint=False); k=len(P)
    V=np.stack([np.outer(P[:,0],np.cos(a)),np.outer(P[:,0],np.sin(a)),np.outer(P[:,1],np.ones(n))],-1).reshape(-1,3)
    if axis=='x': V=V[:,[2,0,1]]
    if axis=='y': V=V[:,[1,2,0]]
    F=[(i*n+j,i*n+(j+1)%n,((i+1)%k)*n+(j+1)%n,((i+1)%k)*n+j) for i in range(k if closed else k-1) for j in range(n)]
    o=meshobj(name,V,F,m,c,parent); o.location=loc
    import bmesh; b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-6); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(o.data); b.free()
    return autosmooth(o,40)
def catmull(P,k=8,closed=False):
    P=np.asarray(P,float); n=len(P); out=[]
    g=(lambda i:P[i%n]) if closed else (lambda i:P[min(max(i,0),n-1)])
    for i in range(n if closed else n-1):
        a,b,c_,d=g(i-1),g(i),g(i+1),g(i+2)
        for t in np.linspace(0,1,k,endpoint=False): out.append(.5*((2*b)+(-a+c_)*t+(2*a-5*b+4*c_-d)*t*t+(-a+3*b-3*c_+d)*t**3))
    if not closed: out.append(P[-1])
    return np.array(out)
def sweep(name,path,section,normals=None,m=None,c=None,parent=None,closed=False,scale=None,caps=True):
    """Sweep a closed 2D section [(side, normal)] along a path. normals: per point reference 'up'."""
    P=np.asarray(path,float); n=len(P); S=np.asarray(section,float); k=len(S)
    T=(np.roll(P,-1,0)-np.roll(P,1,0)) if closed else np.gradient(P,axis=0)
    T/=np.linalg.norm(T,axis=1,keepdims=True)
    if normals is None:
        u=np.array([0,0,1.]) if abs(T[0][2])<.9 else np.array([1.,0,0]); N=[]
        for t in T: u=u-t*(u@t); u=u/np.linalg.norm(u); N.append(u)
        N=np.array(N)
    else:
        N=np.broadcast_to(np.asarray(normals,float),P.shape).copy(); N-=T*(N*T).sum(1,keepdims=True); N/=np.linalg.norm(N,axis=1,keepdims=True)
    B=np.cross(T,N); sc=np.ones((n,2)) if scale is None else np.asarray(scale,float).reshape(n,-1)*np.ones((1,2))
    V=(P[:,None]+B[:,None]*(S[None,:,0:1]*sc[:,None,0:1])+N[:,None]*(S[None,:,1:2]*sc[:,None,1:2])).reshape(-1,3)
    F=[(i*k+j,i*k+(j+1)%k,((i+1)%n)*k+(j+1)%k,((i+1)%n)*k+j) for i in range(n if closed else n-1) for j in range(k)]
    if caps and not closed: F+= [tuple(range(k-1,-1,-1)),tuple(range((n-1)*k,n*k))]
    o=meshobj(name,V,F,m,c,parent); fix_normals(o); return autosmooth(o,45)
def ell(a,b,n=20,p=2.):
    t=np.linspace(0,2*np.pi,n,endpoint=False); C,S=np.cos(t),np.sin(t)
    return np.stack([a*np.sign(C)*np.abs(C)**(2/p),b*np.sign(S)*np.abs(S)**(2/p)],1)
def tube(name,path,r,m=None,c=None,parent=None,closed=False,n=16,k=8,smoothpath=True):
    P=catmull(path,k,closed) if smoothpath else np.asarray(path,float)
    return sweep(name,P,ell(r,r,n),None,m,c,parent,closed)
def text(name,s,size,loc,rot,m,c=None,parent=None,depth=.002,font=None,align='CENTER',bev=0):
    cu=bpy.data.curves.new(name,'FONT'); cu.body=s; cu.size=size; cu.extrude=depth; cu.align_x=align; cu.align_y='CENTER'; cu.bevel_depth=bev
    if font: cu.font=bpy.data.fonts.load(font,check_existing=True)
    cu.materials.append(m); o=bpy.data.objects.new(name,cu); link(o,c); o.location=loc; o.rotation_euler=rot; o.parent=parent; return o
def pillow(name,size,p=4,puff=1,m=None,c=None,parent=None,loc=(0,0,0),n=36,crown=0):
    """Soft superellipsoid cushion."""
    u=np.linspace(-np.pi/2,np.pi/2,n//2+1); v=np.linspace(-np.pi,np.pi,n*2,endpoint=False); e=2/p
    f=lambda x,e:np.sign(x)*np.abs(x)**e
    U,W=np.meshgrid(u,v,indexing='ij'); ez=.55
    X=size[0]/2*f(np.cos(U),ez)*f(np.cos(W),e); Y=size[1]/2*f(np.cos(U),ez)*f(np.sin(W),e); Z=size[2]/2*f(np.sin(U),ez)
    if crown: Z=Z+crown*(1-(2*X/size[0])**2)*(1-(2*Y/size[1])**2)*(Z>0)
    a,b=U.shape; V=np.stack([X,Y,Z],-1).reshape(-1,3)
    F=[(i*b+j,i*b+(j+1)%b,(i+1)*b+(j+1)%b,(i+1)*b+j) for i in range(a-1) for j in range(b)]
    o=meshobj(name,V,F,m,c,parent); o.location=loc
    import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return o
# ---------- camera, light, render
def look(o,tgt,roll=0):
    d=Vector(tgt)-Vector(o.location); o.rotation_euler=(d.to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler()
def camera(loc,tgt,lens=50,f=2.8,focus=None,roll=0,name='cam'):
    c=bpy.data.cameras.new(name); o=bpy.data.objects.new(name,c); link(o); o.location=loc; look(o,tgt,roll)
    c.lens=lens; c.sensor_width=c.sensor_height=36; c.sensor_fit='VERTICAL'; c.clip_start=.005; c.clip_end=500
    if f: c.dof.use_dof=True; c.dof.aperture_fstop=f; c.dof.focus_distance=(Vector(focus or tgt)-o.location).length
    bpy.context.scene.camera=o; return o
def area(loc,tgt,size,power,col=(1,1,1),name='area',sizey=None,c=None):
    l=bpy.data.lights.new(name,'AREA'); l.energy=power; l.color=col; l.size=size
    if sizey: l.shape='RECTANGLE'; l.size_y=sizey
    o=bpy.data.objects.new(name,l); link(o,c); o.location=loc; look(o,tgt); return o
def world(col,strength=1):
    w=bpy.data.worlds.get('W') or bpy.data.worlds.new('W'); bpy.context.scene.world=w; w.use_nodes=True
    b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(*(hexc(col) if isinstance(col,str) else col),1); b.inputs[1].default_value=strength; return w
def render(path,w=540,h=960,spp=None):
    s=bpy.context.scene; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100
    if spp: s.cycles.samples=spp
    s.render.image_settings.file_format='PNG'; s.render.filepath=path; t=time.time()
    bpy.ops.render.render(write_still=True); print('RENDER',os.path.basename(path),round(time.time()-t,1),'s',flush=True)
def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORLD,name),compress=True)
