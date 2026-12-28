"""Real measurements of a person, taken from their finished .blend: bone places, nose, eyes, palms, soles. Blender axes, metres, facing -Y.
python skel.py PERSON.blend OUT.json [collection name, default maya]"""
import sys,json,bpy,numpy as np
def main(f,out,nm='maya'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(f) as(a,b): b.collections=[nm] if nm in a.collections else a.collections[:1]
    c=b.collections[0]; bpy.context.scene.collection.children.link(c); O=list(c.all_objects); bpy.context.view_layer.update()
    rig=next(o for o in O if o.type=='ARMATURE'); body=next(o for o in O if o.type=='MESH' and o.name.endswith('_body')); M=rig.matrix_world
    B={b.name.split(':')[-1]:dict(p=list(M@b.head_local),t=list(M@b.tail_local),par=b.parent.name.split(':')[-1] if b.parent else None) for b in rig.data.bones}
    me=body.data; n=len(me.vertices); v=np.empty(n*3); me.vertices.foreach_get('co',v); W=np.array(body.matrix_world); v=v.reshape(-1,3)@W[:3,:3].T+W[:3,3]
    g={q.index:q.name.split(':')[-1] for q in body.vertex_groups}; own=np.array([g.get(max(x.groups,key=lambda q:q.weight).group,'') if len(x.groups) else '' for x in me.vertices])
    H=np.array(B['Head']['p']); hd=v[own=='Head']; tip=hd[hd[:,1].argmin()] if len(hd) else v[v[:,1].argmin()]
    near=hd[(np.abs(hd[:,2]-tip[2])<.012)&(hd[:,1]<tip[1]+.022)]; K={}
    K['nose_tip']=tip; w=near[near[:,0]>tip[0]]; K['nose_ring']=np.array([tip[0]+.0125,tip[1]+.010,tip[2]-.007]); K['crown']=hd[hd[:,2].argmax()]; K['back']=hd[hd[:,1].argmax()]; K['chin']=hd[(np.abs(hd[:,0])<.01)&(hd[:,1]<H[1]-.03)][:,:][hd[(np.abs(hd[:,0])<.01)&(hd[:,1]<H[1]-.03)][:,2].argmin()]
    K['earL']=hd[hd[:,0].argmax()]; K['earR']=hd[hd[:,0].argmin()]
    for S in('Left','Right'):
        h=np.array(B[S+'Hand']['p']); m=np.array(B[S+'HandMiddle1']['p']); K['palm'+S[0]]=(h+m)/2; f=v[np.isin(own,[S+'Foot',S+'ToeBase'])]; a=np.array(B[S+'Foot']['p']); K['heel'+S[0]]=f[f[:,1].argmax()]; K['toe'+S[0]]=f[f[:,1].argmin()]
    print({k:np.round(x,3).tolist() for k,x in K.items()}); print('sole',v[:,2].min().round(4),'tall',v[:,2].max().round(3)); [print(k,np.round(B[k]['p'],3),B[k]['par']) for k in B if not any(q in k for q in('Index','Ring','Pinky'))]
    objs={o.name:[np.round(np.array([list(o.matrix_world@__import__('mathutils').Vector(q)) for q in o.bound_box]).min(0),3).tolist(),np.round(np.array([list(o.matrix_world@__import__('mathutils').Vector(q)) for q in o.bound_box]).max(0),3).tolist()] for o in O if o.type=='MESH'}; print(objs)
    json.dump(dict(name=nm,bones=B,marks={k:np.round(x,5).tolist() for k,x in K.items()},sole=float(v[:,2].min())),open(out,'w'))
if __name__=='__main__': main(*sys.argv[1:])
