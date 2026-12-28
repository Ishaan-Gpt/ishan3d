"""The shop's light, worked out once and kept: every point of the still set remembers how much light falls on it (all bounces), so in the film the set only has to be looked up.
python store.py bake [samples]  -> shop.blend (one mesh, light in a colour layer).   use(scene) puts it on stage in place of the live set.
What still lives: lamps on the people, the people's shadows on the table, reflections on glazed things."""
import sys,os,time; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/world']
import bpy,numpy as np
F=H+'/shop.blend'; N='ShaderNode'
def bake(spp=256):
    import wl,deli,bmesh; wl.reset(); s=bpy.context.scene; C=deli.build(); T=deli.table(); deli.people_light(); t0=time.time(); keep=[]
    for o in list(C.all_objects):
        if o.type in('CURVE','FONT','MESH'): keep.append(o)
    dg=bpy.context.evaluated_depsgraph_get(); new=[]
    for o in keep:
        ev=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=False,depsgraph=dg); me.transform(o.matrix_world); mats=[m for m in me.materials]
        big=max(o.dimensions)>.45; bm=bmesh.new(); bm.from_mesh(me)
        if big:
            for _ in range(9):
                L=[e for e in bm.edges if e.calc_length()>(.11 if o.name not in('sky',) and not o.name.startswith('house') else 1.5)]
                if not L: break
                bmesh.ops.subdivide_edges(bm,edges=L,cuts=1,use_grid_fill=True)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]); bm.to_mesh(me); bm.free(); q=bpy.data.objects.new('s_'+o.name,me); C.objects.link(q); new.append(q)
    for o in keep: bpy.data.objects.remove(o)
    bpy.context.view_layer.update(); [v.select_set(False) for v in list(bpy.context.view_layer.objects) if v]
    for q in new: q.select_set(True)
    bpy.context.view_layer.objects.active=new[0]; bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; o.name='shop'; me=o.data; print('one mesh',len(me.vertices),'points',len(me.materials),'materials')
    for m in me.materials:
        for x in (m.node_tree.nodes if m and m.use_nodes else []):
            if x.type=='BSDF_PRINCIPLED': x.inputs['Metallic'].default_value=0; x.inputs['Coat Weight'].default_value=0
    a=me.color_attributes.new('light','FLOAT_COLOR','CORNER'); me.color_attributes.active_color=a; c=s.cycles; c.samples=spp; c.use_adaptive_sampling=False; c.max_bounces=8; c.diffuse_bounces=6; c.sample_clamp_indirect=6; b=s.render.bake; b.target='VERTEX_COLORS'; b.use_pass_direct=b.use_pass_indirect=True; b.use_pass_color=False; bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='VERTEX_COLORS')
    # one calm value for corners that meet smoothly: the average round each point of the same face direction
    n=len(me.loops); v=np.empty(n*4,'f'); a.data.foreach_get('color',v); v=v.reshape(-1,4)[:,:3]; vi=np.empty(n,int); me.loops.foreach_get('vertex_index',vi); fn=np.empty(len(me.polygons)*3,'f'); me.polygons.foreach_get('normal',fn); fn=fn.reshape(-1,3); lt=np.empty(len(me.polygons),int); me.polygons.foreach_get('loop_total',lt); nr=np.repeat(fn,lt,0); key=np.c_[vi,np.round(nr*1.6).astype(int)]; _,iv=np.unique(key,axis=0,return_inverse=True); iv=iv.ravel(); w=np.bincount(iv); m=np.stack([np.bincount(iv,v[:,k])/w for k in range(3)],1)
    # and two rounds of smoothing along the faces take the last grain out
    fi=np.repeat(np.arange(len(lt)),lt); 
    ce=np.zeros(len(w),bool); mi=np.empty(len(me.polygons),int); me.polygons.foreach_get('material_index',mi); ci=[i for i,q in enumerate(me.materials) if q and q.name.startswith('ceilp')]; ce[iv[np.isin(mi,ci)[fi]]]=True
    for it in range(40): x=m[iv]; fm=np.stack([np.bincount(fi,x[:,k])/lt for k in range(3)],1); g=np.stack([np.bincount(iv,fm[fi][:,k])/w for k in range(3)],1); m=np.where((ce|(it<3))[:,None],.5*m+.5*g,m)
    a.data.foreach_set('color',np.c_[m[iv],np.ones(n)].astype('f').ravel()); print('light',m.min(0).round(3),m.max(0).round(2),'%.0f s'%(time.time()-t0)); S=bpy.data.collections.new('shop'); s.collection.children.link(S); [k.objects.unlink(o) for k in list(o.users_collection)]; S.objects.link(o)
    for q in [x for x in C.all_objects if x.type=='LIGHT']: C.objects.unlink(q); S.objects.link(q)
    [m.__setitem__('metal',1) for m in me.materials if m and m.name.startswith(('brass','steel','tinrim','lid'))]; bpy.data.libraries.write(F,{S},compress=True)
GLOSS=('tile_','jarfill','bot','dr#','lid','till','teapot','lampsh','tinrim','steel','seat','brass')
def cheap(m):
    """colour times stored light, shown as it is; glazed things keep a real reflection"""
    if not m or not m.use_nodes: return
    t=m.node_tree; b=next((x for x in t.nodes if x.type=='BSDF_PRINCIPLED'),None)
    if not b: return
    n=lambda k,**kw:(lambda x:([setattr(x,a,c) for a,c in kw.items()],x)[1])(t.nodes.new(N+k)); L=t.links.new; at=n('Attribute',attribute_name='light'); mu=n('VectorMath',operation='MULTIPLY'); q=b.inputs['Base Color']; metal=b.inputs['Metallic'].default_value
    if q.is_linked: L(q.links[0].from_socket,mu.inputs[0])
    else: mu.inputs[0].default_value=tuple(q.default_value)[:3]
    L(at.outputs['Vector'] if 'Vector' in at.outputs else at.outputs['Color'],mu.inputs[1]); ad=n('VectorMath',operation='ADD'); L(mu.outputs[0],ad.inputs[0]); es=b.inputs['Emission Strength'].default_value; ec=b.inputs['Emission Color'].default_value; ad.inputs[1].default_value=tuple(ec[k]*es for k in range(3)); e=n('Emission'); L(ad.outputs[0],e.inputs[0]); m.name.startswith('neon') and es>2 and (lambda lp_,mr_:(L(lp_.outputs['Is Camera Ray'],mr_.inputs[0]),L(mr_.outputs[0],e.inputs[1])))(n('LightPath'),(lambda x:(setattr(x.inputs['To Min'],'default_value',.10),x)[1])(n('MapRange'))); o=next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL'); sh=e
    if m.name.startswith(GLOSS):
        gl=n('BsdfAnisotropic') if not hasattr(bpy.types,'ShaderNodeBsdfGlossy') else n('BsdfGlossy'); gl.inputs['Roughness'].default_value=max(.10,min(.35,b.inputs['Roughness'].default_value)); fr=n('Fresnel'); fr.inputs[0].default_value=1.5; mx=n('MixShader'); lp=n('LightPath'); k=n('Math',operation='MULTIPLY'); L(fr.outputs[0],k.inputs[0]); L(lp.outputs['Is Camera Ray'],k.inputs[1]); L(k.outputs[0],mx.inputs[0]); L(e.outputs[0],mx.inputs[1]); L(gl.outputs[0],mx.inputs[2]); sh=mx
    for l in list(o.inputs[0].links): t.links.remove(l)
    L(sh.outputs[0],o.inputs[0]); t.nodes.remove(b)
    try: m.cycles.emission_sampling='NONE'
    except Exception: m.emission_sampling='NONE' if hasattr(m,'emission_sampling') else None
def use(s):
    C=bpy.data.collections['deli']
    for o in list(C.all_objects): bpy.data.objects.remove(o)
    with bpy.data.libraries.load(F) as (a,b): b.collections=['shop']
    S=b.collections[0]; s.collection.children.link(S); o=next(x for x in S.objects if x.type=='MESH')
    for m in o.data.materials: cheap(m)
    return o
if __name__=='__main__' and sys.argv[1:2]==['bake']: bake(int(sys.argv[2]) if len(sys.argv)>2 else 128)
