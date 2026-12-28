"""Light stand-ins for fast looking: a person's meshes with bone weights, or any prop, as one npz of triangles.
python proxy.py person PERSON.blend OUT.npz [collection]     python proxy.py prop NAME OUT.npz   (chair, van, tools: from world/)"""
import sys,os,bpy,numpy as np
H=os.path.dirname(os.path.abspath(__file__))
def tris(o,M):
    me=o.data; me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); return v.reshape(-1,3)@M[:3,:3].T+M[:3,3],t.reshape(-1,3)
COL=dict(body=(.80,.60,.47),sweater=(.42,.06,.11),collar=(.42,.06,.11),trousers=(.17,.18,.21),boots=(.06,.06,.07),soles=(.05,.05,.05),belt=(.05,.05,.05),white=(.95,.95,.95),iris=(.10,.05,.03),brows=(.10,.06,.04))
GUESS=dict(shirt=(.82,.84,.88),jumper=(.30,.36,.52),blazer=(.86,.50,.60),jacket=(.16,.18,.24),tie=(.55,.12,.12),collar=(.8,.82,.86),frame=(.03,.03,.04),temple=(.03,.03,.04),bridge=(.03,.03,.04),helmet=(.75,.12,.08),cap=(.10,.12,.2),teeth=(.95,.92,.86),gums=(.6,.25,.22),brows=(.06,.04,.03),lashes=(.03,.02,.02),white=(.95,.95,.95),iris=(.10,.05,.03),boots=(.08,.06,.05),soles=(.05,.05,.05),trousers=(.22,.23,.27),top=(.9,.9,.9))
def person(f,out,nm='maya'):
    SK={}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(f) as(a,b): b.collections=[nm] if nm in a.collections else a.collections[:1]
    c=b.collections[0]; bpy.context.scene.collection.children.link(c); bpy.context.view_layer.update(); O=list(c.all_objects); rig=next(o for o in O if o.type=='ARMATURE'); bn=[b.name for b in rig.data.bones]; ix={b:i for i,b in enumerate(bn)}
    V=[];T=[];C=[];WI=[];WW=[];n=0; crown=None
    for o in O:
        k=o.name.split('.')[0]; k=k[len(nm)+1:] if k.startswith(nm) else k; k=k.rstrip('01LR')
        if o.type!='MESH' or any(q in k for q in('wet','tear','lens','flesh','corner','fuzz','lining','seam','tongue')): continue
        COL.setdefault(k,GUESS.get(k,(.42,.42,.47)))
        v,t=tris(o,np.array(o.matrix_world)); m=len(v); wi=np.zeros((m,4),int); ww=np.zeros((m,4)); g={q.index:ix.get(q.name,-1) for q in o.vertex_groups}; pb=o.parent_bone if o.parent_type=='BONE' else None
        for i,x in enumerate(o.data.vertices):
            q=sorted(((e.weight,g.get(e.group,-1)) for e in x.groups if g.get(e.group,-1)>=0),reverse=True)[:4]
            for j,(w,b_) in enumerate(q): wi[i,j]=b_; ww[i,j]=w
        s=ww.sum(1); bad=s<1e-6; ww[bad,0]=1; wi[bad]=ix.get(pb or 'mixamorig:Head',0); ww/=ww.sum(1,keepdims=True)
        col=np.tile(COL[k],(m,1)); 
        if k=='body':   # hair, as a painted cap
            keep=np.isin(wi[:,0],[i for b,i in ix.items() if 'Head' in b or 'Neck' in b or 'Hand' in b or 'Eye' in b]); t=t[keep[t].all(1)]      # what the clothes cover stays out
            h=v[:,2]; top=h.max(); y=v[:,1]; hair=(wi[:,0]==ix['mixamorig:Head'])&(h>top-.20)&((y>-.012)&(h>top-.15)|(h>top-.050)); col[hair]=(.05,.035,.03)
        if k in('sweater','trousers') and len(t)>60000: t=t[:]  
        if o.data.shape_keys and k in('body','teeth','gums','brows','lashes'):      # the face can act in the grey look too
            kb=o.data.shape_keys.key_blocks; g_=lambda x:(lambda a:(x.data.foreach_get('co',a),a.reshape(-1,3))[1])(np.empty(len(o.data.vertices)*3)); b0=g_(kb[0]); W3=np.array(o.matrix_world)[:3,:3]
            for x in kb[1:]:
                d=(g_(x)-b0)@W3.T; j=np.where(np.abs(d).max(1)>1e-4)[0]
                if len(j) and len(d)==m: SK.setdefault(x.name,[]).append((j+n,d[j]))
        V.append(v);T.append(t+n);C.append(col);WI.append(wi);WW.append(ww);n+=m; print(o.name,m,len(t),'loose',int(bad.sum()))
    sk={'s_'+a:np.concatenate([q[0] for q in b]).astype('i4') for a,b in SK.items()}; sk.update({'d_'+a:np.concatenate([q[1] for q in b]).astype('f') for a,b in SK.items()})
    np.savez_compressed(out,**sk,v=np.concatenate(V).astype('f'),t=np.concatenate(T).astype('i4'),c=np.concatenate(C).astype('f'),wi=np.concatenate(WI).astype('i2'),ww=np.concatenate(WW).astype('f'),bones=np.array([b.split(':')[-1] for b in bn]),head=np.array([list(rig.matrix_world@b.head_local) for b in rig.data.bones]),par=np.array([ix[b.parent.name] if b.parent else -1 for b in rig.data.bones]))
def prop(nm,out):
    """groups: every top-level child empty keeps its own index, so wheels, doors and jaws can turn"""
    sys.path.insert(0,os.path.join(H,'../../world')); import wl,importlib; wl.reset()
    if nm=='chair': import chair; chair.build(detail='lite')
    elif nm=='van': import van; van.build()
    else: import tools; getattr(tools,nm)()
    bpy.context.view_layer.update(); V=[];T=[];C=[];G=[];n=0; gn=[]
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        e=bpy.context.evaluated_depsgraph_get(); q=o.evaluated_get(e); me=q.to_mesh(); me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',t); v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); M=np.array(o.matrix_world); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; t=t.reshape(-1,3)
        p=o; 
        while p.parent and p.parent.parent: p=p.parent
        if p.name not in gn: gn.append(p.name)
        m=o.material_slots[0].material if o.material_slots else None; col=tuple(m.diffuse_color[:3]) if m else (.5,.5,.5); V.append(v);T.append(t+n);C.append(np.tile(col,(len(v),1)));G.append(np.full(len(v),gn.index(p.name)));n+=len(v); q.to_mesh_clear()
    np.savez_compressed(out,v=np.concatenate(V).astype('f'),t=np.concatenate(T).astype('i4'),c=np.concatenate(C).astype('f'),g=np.concatenate(G).astype('i2'),groups=np.array(gn)); print(nm,n,sum(map(len,T)),gn[:20],np.concatenate(V).min(0).round(3),np.concatenate(V).max(0).round(3))
if __name__=='__main__': dict(person=person,prop=prop)[sys.argv[1]](*sys.argv[2:])
