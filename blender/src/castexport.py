"""python castexport.py who light|fast|full  -> HM_WORK/out/<who>{_light,_fast,}.blend: everything packed in, in a collection named after the person.
full: close shots. fast: the same person with a third of the strands, 2k pictures and plain skin below the neck, for whole takes. light: background and rough passes."""
import sys; from where import WORK,SRC; from person import *
def shrink(to,skip=()):
    for im in list(bpy.data.images):
        if im.size[0]>to and not any(k in im.name for k in skip): im.scale(to,to); im.pack()
def plain(which):
    for m in bpy.data.materials:
        if not m.node_tree or not which(m.name): continue
        for x in m.node_tree.nodes:
            if x.type=='BSDF_PRINCIPLED': x.inputs['Subsurface Weight'].default_value=0.; m.name.startswith('skin') and setattr(x.inputs['Coat Weight'],'default_value',0.)
def rename(a,b):
    for grp in (bpy.data.objects,bpy.data.meshes,bpy.data.materials,bpy.data.hair_curves,bpy.data.collections,bpy.data.armatures,bpy.data.shape_keys,bpy.data.images):
        for x in grp:
            if a in x.name: x.name=x.name.replace(a,b)
if __name__=='__main__':
    n,kind=sys.argv[1:3]; reset(); arm,o,H,b,J,names=person(n,sub=dict(light=0,fast=1,full=2)[kind],light=kind=='light',fast=kind=='fast'); arm.name=n+'_rig'; o.name=n+'_body'; sfx='' if kind=='full' else '_'+kind
    if kind=='light': shrink(1024); plain(lambda k:True)
    if kind=='fast': shrink(2048)
    for x in bpy.data.objects:
        if x.type=='CURVES' and any(k in x.name for k in('_hair','_baby','_loose','_tail','_bun')): x.pass_index=7
    w=n
    if n=='mayaf': rename('mayaf','maya'); w='maya'
    f=f'{WORK}/out/{w}{sfx}.blend'; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f,compress=True)
    pol=sum(len(x.data.polygons) for x in bpy.data.objects if x.type=='MESH'); st=sum(len(x.data.curves) for x in bpy.data.objects if x.type=='CURVES'); print(w,kind,round(os.path.getsize(f)/1e6,1),'MB',pol,'faces',st,'strands',len(o.data.shape_keys.key_blocks)-1,'face shapes',len(arm.data.bones),'bones')
