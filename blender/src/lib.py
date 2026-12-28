from where import WORK,SRC
import bpy, os, math, sys, time
from mathutils import Vector, Matrix, Euler, Quaternion
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module='cycles')
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles
    c.device='CPU'; c.samples=32; c.use_adaptive_sampling=True; c.adaptive_threshold=0.05
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    try: c.denoising_prefilter='ACCURATE'
    except: pass
    c.max_bounces=10; c.diffuse_bounces=3; c.glossy_bounces=8; c.transmission_bounces=8;   # light has to pass through many hairs, or hair in shade turns black
    c.transparent_max_bounces=12
    c.sample_clamp_indirect=3; c.sample_clamp_direct=6; c.caustics_reflective=False; c.caustics_refractive=False
    s.render.threads_mode='AUTO'; s.render.use_persistent_data=True
    s.view_settings.view_transform='AgX'
    s.render.film_transparent=False
    return s
def img(path,cs='sRGB'):
    im=bpy.data.images.load(path,check_existing=True); im.colorspace_settings.name=cs; return im
class NT:
    def __init__(s,mat):
        mat.use_nodes=True; s.t=mat.node_tree; s.t.nodes.clear(); s.m=mat
    def n(s,typ,ins=None,**kw):
        nd=s.t.nodes.new('ShaderNode'+typ)
        for k,v in kw.items(): setattr(nd,k,v)
        for k,v in (ins or {}).items():
            sock=nd.inputs[k]
            if hasattr(v,'is_output'): s.t.links.new(v,sock)
            else:
                try: sock.default_value=v
                except (TypeError,ValueError): sock.default_value=(*v,1)
        return nd
    def out(s,sh,disp=None):
        o=s.n('OutputMaterial'); s.t.links.new(sh,o.inputs['Surface'])
        if disp: s.t.links.new(disp,o.inputs['Displacement'])
        return o
def simple(name,col,rough=.5,metal=0,**kw):
    m=bpy.data.materials.new(name); t=NT(m); b=t.n('BsdfPrincipled',{'Base Color':col,'Roughness':rough,'Metallic':metal,**kw}); t.out(b.outputs[0]); return m
def find(o,sub):
    return [m for m in o.material_slots if sub in m.material.name]
def look(cam,tgt,roll=0):
    d=Vector(tgt)-cam.location; q=d.to_track_quat('-Z','Y'); cam.rotation_euler=(q.to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler()
def camera(loc,tgt,lens=50,f=2.8,focus=None,roll=0):
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); bpy.context.scene.collection.objects.link(o)
    o.location=loc; look(o,tgt,roll); c.lens=lens; c.sensor_width=36; c.sensor_fit='VERTICAL'; c.sensor_height=36
    c.clip_start=.005
    if f: c.dof.use_dof=True; c.dof.aperture_fstop=f; c.dof.focus_distance=(Vector(focus or tgt)-o.location).length
    bpy.context.scene.camera=o; return o
def area(loc,tgt,size,power,col=(1,1,1),name='area',sizey=None):
    l=bpy.data.lights.new(name,'AREA'); l.energy=power; l.color=col; l.size=size
    if sizey: l.shape='RECTANGLE'; l.size_y=sizey
    o=bpy.data.objects.new(name,l); bpy.context.scene.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def world(col,strength=1):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(*col,1); b.inputs[1].default_value=strength; return w
def render(path,w=540,h=960,spp=None):
    s=bpy.context.scene; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100
    if spp: s.cycles.samples=spp
    s.render.filepath=path; s.render.image_settings.file_format='PNG'
    t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER',path,round(time.time()-t,1),'s'); sys.stdout.flush()
def render_strands(path,w,h,spp,keep=.22,index=7,strand=.9):
    """like render(), but where the hair is, the picture cleaner may not smear the strands: the strands' own colours (they settle after a few samples) are
    put back with weight `strand`, and `keep` of the light and dark that was really sampled there. 24 samples are enough.
    Give hair objects pass_index 7."""
    import numpy as np, OpenEXR; from scipy.ndimage import gaussian_filter as gf
    s=bpy.context.scene; vl=bpy.context.view_layer; r=s.render; r.resolution_x=w; r.resolution_y=h; r.resolution_percentage=100; s.cycles.samples=spp; vl.cycles.denoising_store_passes=True; vl.use_pass_object_index=True
    i=r.image_settings; i.media_type='MULTI_LAYER_IMAGE'; i.file_format='OPEN_EXR_MULTILAYER'; i.color_depth='32'; exr=path.rsplit('.',1)[0]+'_p.exr'; r.filepath=exr; t=time.time(); bpy.ops.render.render(write_still=True); strands_mix(exr,path,keep,index,strand); os.environ.get('KEEPEXR') or os.remove(exr); vl.cycles.denoising_store_passes=False
    print('RENDER',path,round(time.time()-t,1),'s'); sys.stdout.flush()
def strands_mix(exr,path,keep=.22,index=7,strand=.9):
    import numpy as np, OpenEXR; from scipy.ndimage import gaussian_filter as gf; s=bpy.context.scene; i=s.render.image_settings
    ch={k:c for p_ in OpenEXR.File(exr,separate_channels=True).parts for k,c in p_.channels.items()}; g=lambda n:np.stack([ch[k].pixels for c in 'RGB' for k in ch if k.endswith(n+'.'+c)],-1).astype(np.float32); D_,N_=g('Combined'),g('Noisy Image'); ix=[ch[k].pixels for k in ch if 'Index' in k][0]; m=gf((np.abs(ix-index)<.5).astype(np.float32),.8)[...,None]
    L=lambda a:(a*[.2126,.7152,.0722]).sum(-1,keepdims=True); ln=np.clip(L(N_),0,None); ln=np.minimum(ln,4*gf(ln[...,0],2)[...,None]+1e-4); ln=.55*ln+.45*gf(ln[...,0],.6)[...,None]; ld=np.clip(L(D_),0,None); e=.0025; q=np.clip((ln+e)/(ld+e),.25,3.)**keep; al=L(g('Denoising Albedo'))[...,0]; mm=m[...,0]; ab=gf(al*mm,2.5)/(gf(mm,2.5)+1e-3); q=q*(np.clip(gf(np.clip((al+1e-3)/(ab+1e-3),.3,2.5),.35),.3,2.5)**strand)[...,None]; O=D_*(1-m+m*q)
    im=bpy.data.images.new('out',O.shape[1],O.shape[0],float_buffer=True,alpha=False); im.colorspace_settings.name='Linear Rec.709'; im.pixels.foreach_set(np.concatenate([O,np.ones_like(m)],-1)[::-1].astype(np.float32).ravel()); i.media_type='IMAGE'; i.file_format='PNG'; i.color_depth='8'; im.save_render(path,scene=s)
