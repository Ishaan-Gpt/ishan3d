"""The finished picture: light, lens, strands, blur, grade."""
import bpy,os,sys,math,time,numpy as np
import wl; sys.path.append(__import__('os').environ.get('NOSE','.')+'/tools/src')
def strip(x,y,z,l,rz=0,power=11):
    m=bpy.data.materials.get('strip_glow')
    if not m:
        m=bpy.data.materials.new('strip_glow'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); e=t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(1,.90,.78,1); e.inputs[1].default_value=power; o=t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0],o.inputs[0])
    b=wl.box('strip',(l,.055,.035),(x,y,z),m,wl.coll('fx_light'),bev=0); b.rotation_euler.z=rz; b.visible_shadow=False; return b
def setup(seg,spp,blur):
    s=bpy.context.scene; r=s.render; r.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='ACCURATE'
    c.max_bounces=8; c.diffuse_bounces=2; c.glossy_bounces=6; c.transmission_bounces=6; c.transparent_max_bounces=12; c.sample_clamp_indirect=3; c.sample_clamp_direct=6; c.caustics_reflective=c.caustics_refractive=False; r.use_persistent_data=True; r.threads_mode='AUTO'; c.use_light_tree=False; s.cycles_curves.shape='RIBBONS'
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - High Contrast'; s.view_settings.exposure=.06
    r.use_motion_blur=blur>0; r.motion_blur_shutter=blur
    cam=s.camera.data; cam.dof.use_dof=True
    if seg in('s1','s2','s6'):
        up=.30 if seg=='s6' else 0
        for n in ('ceil_soft','win_soft','office_sun'):
            o=bpy.data.objects.get(n)
            if o: o.data.energy*=dict(ceil_soft=.28,win_soft=.55,office_sun=.35)[n]
        for x,y in ((-1.5,2.7),(.55,2.7),(-.6,1.75),(1.5,1.75),(-2.4,1.2)): strip(x,y,2.42,1.25)
        k=wl.area((-1.15,-1.05,1.95+up*.6),(0,.42,1.15+up),.55,36 if seg=='s6' else 52,(1,.93,.86),'key',.75,wl.coll('fx_light')); f=wl.area((1.5,-.9,1.35+up),(0,.4,1.15+up),1.3,6.5,(.66,.76,1.),'fill',1.3,wl.coll('fx_light')); f.visible_glossy=False
        wl.area((.9,1.9,2.2+up*.5),(0,.5,1.2+up),.5,24,(1,.84,.70),'rim',.5,wl.coll('fx_light')); wl.area((-1.1,1.7,2.0+up*.5),(0,.5,1.2+up),.4,12,(.70,.70,1.),'rim2',.4,wl.coll('fx_light'))
        w=s.world
        if w and w.use_nodes and 'Background' in w.node_tree.nodes: w.node_tree.nodes['Background'].inputs[1].default_value*=.5
    sys.path.append(__import__('os').environ.get('NOSE','.')+'/asrc'); import mouth
    for n in ('maya','argyle','bald','pink'):
        c_=bpy.data.collections.get(n)
        if c_:
            try: mouth.fix(n,objs=[o for o in c_.all_objects if o])
            except Exception as e: print('mouth',n,e)
    for n,k in(('maya',.00004),('bald',.00003),('argyle',.00005)):   # lashes a touch thicker, or they vanish at film size
        o=bpy.data.objects.get(n+'_lashes')
        if o: q=o.modifiers.new('thick','DISPLACE'); q.strength=k; q.mid_level=0
    for m in bpy.data.materials:   # hands lose a little red and glow less, like the faces
        if m.name.startswith(('skin_argyle_hand','skin_bald_hand','skin_maya_hand')) and m.node_tree and 'handtone' not in m.node_tree.nodes:
            t=m.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); q=b.inputs['Base Color']; h=t.nodes.new('ShaderNodeHueSaturation'); h.name='handtone'; h.inputs['Saturation'].default_value=.95 if 'argyle' in m.name else .93; h.inputs['Value'].default_value=.80 if 'argyle' in m.name else .94
            if q.is_linked: t.links.new(q.links[0].from_socket,h.inputs['Color'])
            else: h.inputs['Color'].default_value=q.default_value
            t.links.new(h.outputs[0],q); w_=b.inputs['Subsurface Weight']; r_=b.inputs['Roughness']
            if not w_.is_linked: w_.default_value*=.7
    o=bpy.data.objects.get('cutters_blade_L_p')   # big blades close to the lens mirrored the whole blue sky
    if o:
        k=o.data.materials[0].copy(); k.name='cut_blade'
        for x in k.node_tree.nodes:
            if x.type=='BSDF_PRINCIPLED':
                for n_,v_ in(('Base Color',(.16,.16,.165,1)),('Roughness',.5),('Metallic',.55)):
                    for l_ in list(x.inputs[n_].links): k.node_tree.links.remove(l_)
                    x.inputs[n_].default_value=v_
        for n_ in 'LR': bpy.data.objects[f'cutters_blade_{n_}_p'].data.materials[0]=k
    TONE=dict(skin_pink=(.80,1.03),skin_chief=(.84,1.0))   # deep skin goes orange in this grade
    for m in bpy.data.materials:
        k=next((x for x in TONE if m.name.startswith(x)),None)
        if k and m.node_tree and 'tone' not in m.node_tree.nodes:
            t=m.node_tree
            for b in [x for x in t.nodes if x.type=='BSDF_PRINCIPLED']:
                q=b.inputs['Base Color']; h=t.nodes.new('ShaderNodeHueSaturation'); h.name='tone'; h.inputs['Saturation'].default_value,h.inputs['Value'].default_value=TONE[k]
                if q.is_linked: t.links.new(q.links[0].from_socket,h.inputs['Color'])
                else: h.inputs['Color'].default_value=q.default_value
                t.links.new(h.outputs[0],q); r_=b.inputs['Subsurface Radius'].default_value; b.inputs['Subsurface Radius'].default_value=(r_[0]*.75,r_[1],r_[2]*1.1)
    net_shadow(seg)
    for n,k in(('apron',.42),('asphalt',.6)):   # darker ground, so it doesn't read as a hole in the net
        m=bpy.data.materials.get(n)
        for x in (m.node_tree.nodes if m else []):
            if x.type=='BSDF_PRINCIPLED':
                q=x.inputs['Base Color']; h=m.node_tree.nodes.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value=k; h.inputs['Saturation'].default_value=.8
                if q.is_linked: m.node_tree.links.new(q.links[0].from_socket,h.inputs['Color'])
                else: h.inputs['Color'].default_value=q.default_value
                m.node_tree.links.new(h.outputs[0],q)
    import build,perf
    if 'maya_hair' in bpy.data.objects and os.path.isdir(f'{perf.D}/hair'):   # without the hair's own movement (59 MB, not packed) it keeps its shape and follows the head. The hair of the take that is playing; b05 runs into b06 with a short blend
        import hairfilm; fr=build.FRAMES; L=dict(s1=['T1'],s2=(['T1b'] if fr[0]<262 else [])+(['F'] if fr[-1]>=250 else []),s3=['T3'],s4=['T3'],s5=['T4'],s6=['T5'])[seg]
        HAIR[0]=Takes([Loose(hairfilm.Hair)(bpy.data.objects['maya_hair'],f'{perf.D}/hair/{k}_maya.npz') for k in L])
    for n in ('maya_sweater','maya_collar','maya_seam'):   # a warm yellow knit, so she stands out from the purple wall
        m=bpy.data.materials.get(n)
        for x in (m.node_tree.nodes if m else []):
            if x.type=='VECT_MATH' and x.operation=='SCALE' and tuple(x.inputs[0].default_value)[0]<1.5: x.inputs[0].default_value=(.74,.33,.018)
    for n_,c_,r_ in(('argyle_hair',(.0065,.0045,.0038),.42),('bald_beard',None,.4)):
        m=bpy.data.materials.get(n_)
        for x in (m.node_tree.nodes if m else []):
            if x.type=='VECT_MATH' and c_:
                for i in x.inputs:
                    if hasattr(i,'default_value') and hasattr(i.default_value,'__len__') and not i.is_linked and 0<max(i.default_value)<.05: i.default_value=c_
            if x.type=='BSDF_HAIR_PRINCIPLED': x.inputs['Roughness'].default_value=r_; x.inputs['Radial Roughness'].default_value=.45; x.inputs['IOR'].default_value=1.36
    m=bpy.data.materials.get('maya_hair')
    for x in (m.node_tree.nodes if m else []):
        if x.type=='VECT_MATH': x.inputs[0].default_value=(.0105,.0060,.0045)
        if x.type=='BSDF_HAIR_PRINCIPLED': x.inputs['Roughness'].default_value=.24
    m=bpy.data.materials.get('argyle_jumper')   # blue and cream, so he stands apart from her amber
    for x in (m.node_tree.nodes if m else []):
        for i in x.inputs:
            if hasattr(i,'default_value') and hasattr(i.default_value,'__len__') and not isinstance(i.default_value,str):
                v=list(i.default_value)
                if len(v)>2 and abs(v[0]-.3)<.01 and abs(v[1]-.165)<.01 and abs(v[2]-.03)<.01: i.default_value=[.030,.135,.235]+v[3:]
    for n,k in (('carpet',.62),('wall_plum',.50),('wall_cream',.24),('ceil',.20)):
        m=bpy.data.materials.get(n)
        for x in (m.node_tree.nodes if m else []):
            if x.type=='HUE_SAT': c=x.inputs['Color'].default_value; x.inputs['Color'].default_value=(c[0]*k*(1.0 if n!='wall_plum' else .85),c[1]*k*(1. if n!='wall_plum' else .80),c[2]*k*(1. if n!='wall_plum' else 1.25),1)
            if x.type=='BSDF_PRINCIPLED' and not x.inputs['Base Color'].is_linked: c=x.inputs['Base Color'].default_value; x.inputs['Base Color'].default_value=(c[0]*k,c[1]*k,c[2]*k*(1. if n!='wall_plum' else 1.3),1)
    for o in bpy.data.objects:
        if o.name.startswith(('maya_body','argyle_body','bald_body')):
            for m in o.modifiers:
                if m.type=='SUBSURF': m.render_levels=2
HAIR=[None]; NETSH=[None]
def plain_knit(name):
    """the front of her top hangs as a plain knit: small shapes under it are smoothed away"""
    o=bpy.data.objects.get(name)
    if not o: return
    me=o.data; n=len(me.vertices); c=np.empty(n*3); me.vertices.foreach_get('co',c); c=c.reshape(-1,3); e=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2)
    w=np.zeros(n)
    for sx in(-1,1):
        m=(c[:,2]>1.05)&(c[:,2]<1.30)&(c[:,1]<-.02)&(c[:,0]*sx>.03); i=np.where(m)[0]; a=c[i[c[i,1].argmin()]]; d=np.linalg.norm((c-a)*[1,1,1],axis=1); w=np.maximum(w,np.where(c[:,1]<0,np.clip((.10-d)/.055,0,1),0))
    w=w*w*(3-2*w); deg=np.bincount(e.ravel(),minlength=n)[:,None]; q=c.copy(); nr=np.empty(n*3); me.vertices.foreach_get('normal',nr); nr=nr.reshape(-1,3)
    for _ in range(140):
        s_=np.zeros_like(q); np.add.at(s_,e[:,0],q[e[:,1]]); np.add.at(s_,e[:,1],q[e[:,0]]); q+= (s_/np.maximum(deg,1)-q)*w[:,None]*.6
    q+=nr*(w*.0025)[:,None]; me.vertices.foreach_set('co',q.ravel()); me.update()
def net_shadow(seg):
    """right in front of her face the threads throw hard lines on the skin: no net shadow there"""
    NETSH[0]=bpy.data.objects.get('chair_mesh') if seg=='s2' else None
def per_frame(f):
    if NETSH[0] is not None: NETSH[0].visible_shadow=bool(os.environ.get('NETSHADOW')) or not 141<=f<255
    for o in bpy.data.objects:   # the cutters are out of the way while the camera looks past him
        if o.name.startswith('cut_') or o.name.startswith('cutters_blade'): o.hide_render=689<=f<=800
class Takes:
    """one or two hair files after each other"""
    def __init__(s,L): s.L=L; s.o=L[0].o
    def frame(s,f):
        if len(s.L)==1: return s.L[0].frame(f)
        k=min(max((f-250)/12,0),1); k=k*k*(3-2*k)
        def g(h): h.frame(f); P=np.empty(len(s.o.data.points)*3,'f'); s.o.data.position_data.foreach_get('vector',P); return P
        if k<=0: return s.L[0].frame(f)
        if k>=1: return s.L[1].frame(f)
        P=g(s.L[0])*(1-k)+g(s.L[1])*k; s.o.data.position_data.foreach_set('vector',P); s.o.data.update_tag()
def Loose(Base):
    """the same swinging hair, with a few hundred strands that stand off and trail on their own"""
    class H(Base):
        def __init__(s,o,f):
            super().__init__(o,f); n,k=s.X0.shape[:2]; r=np.random.default_rng(5); s.j=r.choice(n,min(1100,n//12),False); m=len(s.j); t=np.linspace(0,1,k)
            a=r.uniform(0,2*np.pi,m); up=r.normal(0,.5,m); c=s.X0[s.j].mean((0,1)); out=s.X0[s.j][:,k//2]-c; out[:,2]*=.2; out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-6; d=out*.8+np.stack([np.cos(a),np.sin(a),up],1)*.6; s.D=d[:,None]*(np.clip(t,.12,1)-.12)[None,:,None]**1.25*(r.gamma(2.,.0062,m)[:,None,None]); s.ph=r.uniform(0,6.28,(m,2)); s.fq=r.uniform(.9,2.4,(m,2)); s.t=t
        def frame(s,f):
            super().frame(f); P=np.empty(len(s.o.data.points)*3,'f'); s.o.data.position_data.foreach_get('vector',P); P=P.reshape(s.X0.shape); q=np.sin(s.ph[:,:1]+2*np.pi*s.fq[:,:1]*f/30-2.2*s.t[None]); w=1+.55*q; P[s.j]+=s.D*w[...,None]; s.o.data.position_data.foreach_set('vector',P.ravel()); s.o.data.update_tag()
    return H
def shot(path,w,h,f):
    bpy.context.scene.cycles.seed=f
    if HAIR[0]: HAIR[0].frame(f)
    per_frame(f)
    import lib; from PIL import Image; from scipy.ndimage import gaussian_filter as gf
    p=path[:-4]+f'_{os.getpid()}.png'; lib.render_strands(p,w,h,bpy.context.scene.cycles.samples,keep=.04,strand=float(os.environ.get('STRAND',.3))); a=np.asarray(Image.open(p).convert('RGB')).astype('f')/255; os.remove(p)
    b=np.stack([gf(np.clip(a[...,i]-.74,0,1),w/55) for i in range(3)],-1); a=a+b*.42; g=a.mean(-1,keepdims=True); a=g+(a-g)*1.09
    y,x=np.mgrid[-1:1:h*1j,-1:1:w*1j]; a*=(1-.13*np.clip(x*x*.5+y*y*.8,0,1))[...,None]; a+=np.random.default_rng(f).normal(0,.003,a.shape[:2])[...,None]
    q=path+'.part'; Image.fromarray((a.clip(0,1)*255).astype('u1')).save(q,'JPEG',quality=95,subsampling=0); os.replace(q,path)
