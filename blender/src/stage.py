"""A real-feeling place to look at her in: one big soft window from the side, dim room behind, lamps out of focus.
import stage; stage.room(face=(0,-.05,1.5))"""
from lib import *
def glow(name,col,power):
    m=bpy.data.materials.new(name); t=NT(m); t.out(t.n('Emission',{'Color':col,'Strength':power}).outputs[0]); return m
def room(face=(0,-.05,1.5),near=True):
    c=Vector(face); world((.42,.50,.62),.16)
    fl=bpy.data.materials.new('wood'); t=NT(fl); g=t.n('TexCoord'); mp=t.n('Mapping',{'Vector':g.outputs['Object'],'Scale':(5.5,.7,1.)}); br=t.n('TexBrick',{'Vector':mp.outputs[0],'Color1':(.15,.085,.050),'Color2':(.21,.125,.075),'Mortar':(.05,.03,.02),'Scale':1.6,'Mortar Size':.004}); no=t.n('TexNoise',{'Vector':mp.outputs[0],'Scale':14.,'Detail':6.}); mu=t.n('MapRange',{'Value':no.outputs[0],'To Min':.7,'To Max':1.25}); cc=t.n('VectorMath',{0:br.outputs[0],'Scale':mu.outputs[0]},operation='SCALE'); t.out(t.n('BsdfPrincipled',{'Base Color':cc.outputs[0],'Roughness':.38}).outputs[0])
    bpy.ops.mesh.primitive_plane_add(size=14,location=(0,1,0)); bpy.context.object.data.materials.append(fl)
    wall=simple('wall',(.20,.205,.20),.9); bpy.ops.mesh.primitive_plane_add(size=14,location=(0,4.6,3),rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(wall); bpy.ops.mesh.primitive_plane_add(size=14,location=(5.0,0,3),rotation=(0,math.pi/2,0)); bpy.context.object.data.materials.append(wall)
    for x,z,w,h in ((-3.1,1.75,.95,1.9),(-1.95,1.75,.95,1.9)):   # far windows, evening light
        bpy.ops.mesh.primitive_plane_add(size=1,location=(x,4.55,z),rotation=(math.pi/2,0,0)); o=bpy.context.object; o.scale=(w,h,1); o.data.materials.append(glow('sky',(.62,.74,1.),.75))
    for x,y,z,r,p in ((1.7,4.1,1.55,.11,14),(2.5,3.9,1.15,.09,11),(.75,4.3,2.05,.06,16),(3.4,3.2,1.8,.10,9)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=(x,y,z)); bpy.context.object.data.materials.append(glow('lamp',(1.,.56,.24),p))
    for x,y,z,s in ((1.9,4.2,.45,(1.5,.5,.9)),(-.2,4.3,.35,(1.1,.5,.7))): bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z)); o=bpy.context.object; o.scale=s; o.data.materials.append(simple('shelf',(.09,.055,.035),.5))
    k=1. if near else 2.6
    key=area(c+Vector((-1.05,-1.35,.55))*k,c-Vector((0,0,.05 if near else .45)),1.25*k,78*k*k,(1.,.98,.955),'window',1.5*k)
    f=area(c+Vector((1.6,-1.3,-.1))*k,c,1.6*k,29*k*k,(.88,.94,1.),'bounce'); f.visible_glossy=False
    area(c+Vector((.95,1.35,.75))*k,c,.45*k,24*k*k,(1.,.80,.60),'lamp behind'); return key
def finish(path,grain=.007,glow_=.10):
    """camera things: a little bloom, fall-off and grain"""
    from PIL import Image; from scipy.ndimage import gaussian_filter; a=np.asarray(Image.open(path).convert('RGB')).astype(np.float32)/255; h,w=a.shape[:2]; b=np.stack([gaussian_filter(np.clip(a[...,i]-.72,0,1),w/60) for i in range(3)],-1); a=a+b*glow_*4; y,x=np.mgrid[0:h,0:w]; r=np.hypot((x-w/2)/w,(y-h/2)/h); a*=(1-.22*np.clip(r-.25,0,1)**1.3*2)[...,None]; n=gaussian_filter(np.random.default_rng(1).normal(size=(h,w)),.6)[...,None]; a=a+n*grain*1.6*(1-.5*a); Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(path)
import numpy as np
