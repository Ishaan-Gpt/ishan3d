"""A mouth that never goes black: a tongue that rides with the jaw, and a little warm glow inside, as light through the cheeks would give.
import mouth; mouth.fix('maya')    # any person on this mesh; call once after loading, before drawing"""
import bpy,numpy as np
def fix(name='maya',glow=.055,objs=None):
    O=objs or list(bpy.context.scene.objects); T=next(o for o in O if o.type=='MESH' and o.name.split('.')[0].endswith('_teeth')); me=T.data; n=len(me.vertices); g=lambda kb:np.array([x.co for x in kb.data]) ; K=me.shape_keys.key_blocks; B=np.empty(n*3); me.vertices.foreach_get('co',B); B=B.reshape(-1,3)
    J=g(K['jawOpen'])-g(K[0]); low=np.linalg.norm(J,axis=1)>.5*np.linalg.norm(J,axis=1).max(); L=B[low]; d=J[low]; lo,hi=L.min(0),L.max(0); c=(lo+hi)/2; w=(hi[0]-lo[0])/2; ln=(hi[1]-lo[1]); f=lo[1]; top=hi[2]
    nu,nv=40,28; V=[];F=[]
    for i in range(nu):       # from the tip (just behind the lower teeth) to the root
        u=i/(nu-1); y=f+.0065+u*(ln*1.25); hw=(w-.0095)*np.sqrt(np.clip(1-(1-min(u/.42,1))**2.3,0,1))*(1-.12*u)+1e-5; h=.0085*np.sqrt(np.clip(1-(1-min(u/.30,1))**2,0,1))+1e-5; z=top-.0075+.0065*np.sin(min(u*1.05,1)*np.pi*.62)
        for j in range(nv): a=2*np.pi*j/nv; x=np.cos(a); s=np.sin(a); V.append((c[0]+hw*np.sign(x)*abs(x)**.8,y,z+h*(.62*s if s>0 else .9*s)-(.0016*np.exp(-(x/.22)**2) if s>0 else 0)))
    F=[(i*nv+j,i*nv+(j+1)%nv,(i+1)*nv+(j+1)%nv,(i+1)*nv+j) for i in range(nu-1) for j in range(nv)]+[tuple(range(nv))[::-1],tuple((nu-1)*nv+j for j in range(nv))]
    m=bpy.data.meshes.new(name+'_tongue'); m.from_pydata(V,[],F); m.polygons.foreach_set('use_smooth',[True]*len(F)); o=bpy.data.objects.new(name+'_tongue',m); [col.objects.link(o) for col in T.users_collection]; o.matrix_world=T.matrix_world; o.parent=T.parent; o.parent_type=T.parent_type; o.parent_bone=T.parent_bone; o.matrix_parent_inverse=T.matrix_parent_inverse.copy(); o.matrix_basis=T.matrix_basis.copy()
    V=np.array(V); X=np.c_[L-c,np.ones(len(L))]; A=np.linalg.lstsq(X,d,rcond=None)[0]; o.shape_key_add(name='Basis'); k=o.shape_key_add(name='jawOpen'); D=np.c_[V-c,np.ones(len(V))]@A; back=np.clip((V[:,1]-f)/(ln*1.25),0,1)[:,None]; k.data.foreach_set('co',(V+D*(1-.35*back)).ravel()); k.slider_max=2; k.slider_min=-1
    dr=k.driver_add('value').driver; dr.type='AVERAGE'; v=dr.variables.new(); v.type='SINGLE_PROP'; v.targets[0].id_type='KEY'; v.targets[0].id=me.shape_keys; v.targets[0].data_path='key_blocks["jawOpen"].value'
    for md in T.modifiers:
        if md.type=='ARMATURE': q=o.modifiers.new('rig','ARMATURE'); q.object=md.object
    hg=[x for x in T.vertex_groups]; 
    for vg in hg: 
        q=o.vertex_groups.new(name=vg.name); w_=[next((e.weight for e in me.vertices[i].groups if e.group==vg.index),0) for i in np.where(low)[0][::60]]; q.add(range(len(V)),float(np.mean(w_)),'REPLACE') if np.mean(w_)>0 else None
    mt=bpy.data.materials.get('tongue') or bpy.data.materials.new('tongue'); mt.use_nodes=True; b=mt.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(.52,.17,.15,1); b.inputs['Roughness'].default_value=.38; b.inputs['Subsurface Weight'].default_value=.5; b.inputs['Subsurface Radius'].default_value=(.006,.002,.0015); m.materials.append(mt)
    for mm_ in bpy.data.materials:
        r=mm_.name.split('.')[0]; e={'tongue':(.60,.17,.13),'gum':(.50,.13,.10),name+'_mouth':(.46,.10,.08),name+'_inmouth':(.42,.09,.07),'teeth':(.85,.70,.55)}.get(r)
        if e: 
            for nd in mm_.node_tree.nodes:
                if nd.type=='BSDF_PRINCIPLED': nd.inputs['Emission Color'].default_value=(*e,1); nd.inputs['Emission Strength'].default_value=glow*(1.4 if r=='teeth' else 1)
    # back teeth sink into the red dark, or they show as grey slabs in the corners of an open mouth
    y=B[:,1]; u=np.clip((y-(y.min()+.006))/.011,0,1); u=u*u*(3-2*u); at=me.attributes.get('deep') or me.attributes.new('deep','FLOAT','POINT'); at.data.foreach_set('value',u.astype('f'))
    for q in me.materials:
        N=q.node_tree; b=next(x for x in N.nodes if x.type=='BSDF_PRINCIPLED')
        if b.inputs['Base Color'].is_linked: continue
        c0=tuple(b.inputs['Base Color'].default_value); a=N.nodes.new('ShaderNodeAttribute'); a.attribute_name='deep'; ms=[]
        for x,y_,sk in((c0,(.20,.055,.045,1),'Base Color'),((.85,.70,.55,1),(.30,.055,.045,1),'Emission Color')):
            mx=N.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=x; mx.inputs[7].default_value=y_; N.links.new(a.outputs['Fac'],mx.inputs[0]); N.links.new(mx.outputs[2],b.inputs[sk])
        rg=N.nodes.new('ShaderNodeMapRange'); rg.inputs['To Min'].default_value=.22; rg.inputs['To Max'].default_value=.85; N.links.new(a.outputs['Fac'],rg.inputs['Value']); N.links.new(rg.outputs['Result'],b.inputs['Roughness'])
    return o
