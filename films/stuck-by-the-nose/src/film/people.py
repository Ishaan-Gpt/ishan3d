"""The cast on stage. rough(w): Maya's body and clothes in flat colours with thin hair, quick to draw. load(w,seg): the finished people."""
import bpy,numpy as np,os,sys
import wl
from act import *
FULL=__import__('os').environ.get('NOSE','.')+'/data/maya_full.blend'
COL=dict(W=dict(skin='#c98d68',top='#d9a441',leg='#33405a',hair='#15100e'),A=dict(skin='#b97f58',top='#6f9a78',leg='#4a4038',hair='#2a1a12'),B=dict(skin='#e0ae8c',top='#dfe4ea',leg='#2f3542',hair=None),P=dict(skin='#8d5a3c',top='#e2799a',leg='#262a33',hair='#1b120f'),C=dict(skin='#d6a07c',top='#c8a83a',leg='#c8a83a',hair='#3a2418'),L=dict(skin='#9a6846',top='#c8a83a',leg='#c8a83a',hair='#120d0b'),H=dict(skin='#c48a66',top='#2c4f7c',leg='#26303f',hair='#8f8f92'))
KEEP=['maya_rig','maya','maya_body','maya_eye0','maya_eye1','maya_white0','maya_white1','maya_iris0','maya_iris1','maya_brows','maya_sweater','maya_collar','maya_trousers','maya_boots','maya_soles','maya_belt','maya_teeth']
def subset(o,n,rad):
    """fewer, thicker strands"""
    c=o.data; N=len(c.curves); step=max(1,N//n); off=np.empty(N+1,int); 
    ps=np.array([(x.first_point_index,x.points_length) for x in c.curves]) if N<3000 else None
    k=len(c.points)//N; co=np.empty(len(c.points)*3,'f'); c.points.foreach_get('position',co); co=co.reshape(N,k,3)[::step][:, ::3]; m,kk=co.shape[:2]
    d=bpy.data.hair_curves.new(o.name+'_few'); d.add_curves([kk]*m); d.points.foreach_set('position',co.ravel()); d.points.foreach_set('radius',np.full(m*kk,rad,'f')); return d
def rough(w,full_hair=False):
    k=SK[w].k; c=COL[w]; names=KEEP+(['maya_hair'] if w in 'WP' else [])
    with bpy.data.libraries.load(FULL) as (a,b): b.objects=list(names)
    O=dict(zip(names,b.objects)); C=wl.coll('cast_'+w)
    for o in O.values(): C.objects.link(o)
    arm,me=O['maya_rig'],O['maya_body']; arm.scale=(k,)*3; arm.name='rig_'+w; arm.hide_render=True; me.name='body_'+w; arm.animation_data_clear()
    m=lambda n,col,r=.6:wl.mat(f'{w}_{n}',col,r)
    def paint(o,mt): o.data.materials.clear(); o.data.materials.append(mt)
    for i in range(len(me.data.materials)): me.data.materials[i]=m('mouth','#6d2f2c') if i in(2,5) else m('skin',c['skin'])
    for n,mt in dict(maya_sweater=m('top',c['top']),maya_collar=m('top',c['top']),maya_trousers=m('leg',c['leg']),maya_boots=m('shoe','#5a3a2a'),maya_soles=m('sole','#1c1a19'),maya_belt=m('sole','#1c1a19'),maya_teeth=m('teeth','#f3efe6'),maya_brows=m('hair_b',c['hair'] or '#6a5140'),maya_white0=m('white','#f6f3ee'),maya_white1=m('white','#f6f3ee'),maya_iris0=m('iris','#1d120c'),maya_iris1=m('iris','#1d120c')).items(): paint(O[n],mt)
    if 'maya_hair' in O: h=O['maya_hair']; h.data=subset(h,2600,.0022); h.data.materials.append(m('hair',c['hair']))
    elif c['hair']:
        co=np.empty(len(me.data.vertices)*3); me.data.vertices.foreach_get('co',co); co=co.reshape(-1,3); hd=(co[:,2]>1.515)&((co[:,1]>-.045)|(co[:,2]>1.610))&(np.abs(co[:,0])<.12)&~((co[:,1]<.005)&(co[:,2]<1.57)); me.data.materials.append(m('hair',c['hair'])); j=len(me.data.materials)-1
        for p in me.data.polygons:
            if hd[list(p.vertices)].all(): p.material_index=j
    for o in O.values():
        for x in o.modifiers:
            if x.type in('SUBSURF','SOLIDIFY'): x.show_render=False; x.show_viewport=False
    return arm,me
CAST=__import__('os').environ.get('NOSE','.')+'/data/cast2/'
NAME=dict(A='argyle',B='bald',P='pink',C='cutters',L='ladder',H='chief')
DETAIL=True
def load(w,seg,full=False):
    """the finished person: collection with its own rig"""
    if w=='W': path,nm=(CAST+'maya.blend' if os.path.exists(CAST+'maya.blend') else FULL),'maya'
    else: nm=NAME[w]; path=next(f for f in ([f'{CAST}{nm}_fast.blend'] if DETAIL else [])+[f'{CAST}{nm}_light.blend'] if os.path.exists(f))
    with bpy.data.libraries.load(path) as (a,b): b.collections=[nm]
    c=b.collections[0]; bpy.context.scene.collection.children.link(c); O={o.name:o for o in c.all_objects}; arm=O[nm+'_rig']; me=O[nm+'_body']; arm.animation_data_clear(); arm.hide_render=True; arm.location=(0,0,0)
    if me.data.shape_keys.animation_data and me.data.shape_keys.animation_data.action: me.data.shape_keys.animation_data.action=None   # keep the drivers of the lid and grip helpers
    for o in O.values():
        if o.name.startswith('RING'): o.hide_render=o.hide_viewport=True
        if o.type=='CURVES': o.pass_index=7
        for x in o.modifiers:
            if x.type=='SUBSURF': x.levels=0; x.show_viewport=False
    return arm,me

def flat(w):
    """plain colours and no strands, for quick looks at the staging"""
    c=COL[w]; dark=('hair','iris','lash','brow','beard','mous'); top=('shirt','jumper','blazer','coat','tee'); leg=('trous',)
    for o in [x for x in bpy.data.collections[NAME[w]].all_objects if x]:
        if o.type=='CURVES': o.hide_render=True
        for m in getattr(o.data,'materials',None) or []:
            if not m: continue
            n=(m.name+o.name).lower(); has=lambda q:any(x in n for x in q)
            if 'wet' in n or 'tear' in n or 'lens' in n: o.hide_render=True
            col=(.93,.92,.90) if 'white' in n or 'teeth' in n else (.05,.04,.03) if has(dark) else wl.hexc(c['top']) if has(top) else wl.hexc(c['leg']) if has(leg) else (.05,.03,.03) if 'boot' in n or 'sole' in n else wl.hexc(c['skin'])
            m.diffuse_color=(*col,1.)
