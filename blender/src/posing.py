"""Puts a solved movement on a finished person: turns of every bone in the world -> each bone's own turn on this rig, with three extra bones that share the twist of the forearm."""
import bpy,numpy as np; from scipy.spatial.transform import Rotation as Ro
TW=(.36,.70,1.)
def twistbones(arm,O):
    """a forearm turns along its whole length, not all at the wrist: three more bones share the turn of the hand"""
    bpy.context.view_layer.objects.active=arm; hid=arm.hide_viewport,arm.hide_get(); arm.hide_viewport=False; arm.hide_set(False); bpy.ops.object.mode_set(mode='EDIT'); eb=arm.data.edit_bones; ax={}
    for sd in('Left','Right'):
        a=next(b for b in eb if b.name.split(':')[-1]==sd+'ForeArm'); h=next(b for b in eb if b.name.split(':')[-1]==sd+'Hand'); d=h.head-a.head; ax[sd]=(a.name,h.name,np.array(a.head),np.array(d))
        for i,u in enumerate(TW): b=eb.new(f'{sd}Twist{i}'); b.head=a.head; b.tail=a.head+d; b.roll=0; b.parent=a; b.use_deform=True
    bpy.ops.object.mode_set(mode='OBJECT'); arm.hide_viewport=hid[0]; arm.hide_set(hid[1]); K=(0.06,.38,.70,.96)
    for o in O:
        if o.type!='MESH' or not any(m.type=='ARMATURE' for m in o.modifiers): continue
        M=np.array(arm.matrix_world.inverted()@o.matrix_world); v=np.empty(len(o.data.vertices)*3,'f'); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
        for sd,(fa,ha,p,d) in ax.items():
            g=o.vertex_groups.get(fa)
            if not g: continue
            T=[o.vertex_groups.new(name=f'{sd}Twist{i}') for i in range(3)]; gi=g.index; u=(v-p)@d/(d@d)
            for q in o.data.vertices:
                w=next((e.weight for e in q.groups if e.group==gi),0.)
                if w<=0: continue
                x=float(np.interp(u[q.index],K,(0,1,2,3))); i=min(int(x),2); r=x-i
                for j,ww in((i,1-r),(i+1,r)):
                    if j==0: g.add([q.index],w*ww,'REPLACE')
                    elif ww>0: T[j-1].add([q.index],w*ww,'ADD')
                if i>0: g.remove([q.index])
nrm3=lambda v:np.asarray(v)/np.linalg.norm(v)
def quats(p,Z,w):
    """world turns of the acting skeleton -> each bone's local turn on this rig, every frame"""
    G=Z[w+'|G'].astype(float); ix={b:i for i,b in enumerate(Z[w+'|bones'])}; n=len(G); R0=p['R0']; Q=np.zeros((n,len(p['bn']),4)); Q[...,0]=1; Ws={}
    for i,b in enumerate(p['sh']):
        if b in ix: Ws[i]=G[:,ix[b]]@R0[i]
    for i,b in enumerate(p['sh']):
        if i not in Ws: continue
        q=p['par'][i]; L=np.einsum('ba,fbc->fac',R0[i],Ws[i]) if q<0 or q not in Ws else np.einsum('ba,fbc->fac',R0[q].T@R0[i],np.swapaxes(Ws[q],1,2)@Ws[i]); x=Ro.from_matrix(L).as_quat()[:,[3,0,1,2]]; g=np.sign((x[1:]*x[:-1]).sum(1)); g[g==0]=1; x[1:]*=np.cumprod(g)[:,None]; Q[:,i]=x
    for sd,(lo,hi) in dict(Right=(-100,260),Left=(-260,100)).items():      # how far the hand is turned about the forearm, in the way a real arm turns
        i,h_=p['sh'].index(sd+'ForeArm'),p['sh'].index(sd+'Hand'); a=nrm3(p['hd'][h_]-p['hd'][i]); r=Ro.from_matrix(np.einsum('ba,fbc->fac',G[:,ix[sd+'ForeArm']][0]*0+np.eye(3),np.swapaxes(G[:,ix[sd+'ForeArm']],1,2)@G[:,ix[sd+'Hand']])).as_quat(); t=np.unwrap(2*np.arctan2(r[:,:3]@a,r[:,3])); m=np.degrees(np.median(t)); t=t-2*np.pi*np.round((m-(lo+hi)/2)/360)
        for j,u in enumerate(TW): k=p['sh'].index(f'{sd}Twist{j}'); la=R0[k].T@a; Q[:,k]=np.concatenate([np.cos(t*u/2)[:,None],np.sin(t*u/2)[:,None]*la],1)
    lk=np.radians(Z[w+'|look'].astype(float))
    for e in('LeftEye','RightEye'): i=p['sh'].index(e); D=Ro.from_euler('Z',lk[:,:1])*Ro.from_euler('X',-lk[:,1:2]); Q[:,i]=(Ro.from_matrix(R0[i].T)*D*Ro.from_matrix(R0[i])).as_quat()[:,[3,0,1,2]]
    h=p['sh'].index('Hips'); return Q,(Z[w+'|root'].astype(float)-p['hd'][h])@R0[h],h
def load(path,n):
    """bring in one finished person: (rig, skin, everything)"""
    with bpy.data.libraries.load(path) as (a,b_): b_.collections=[n]
    c=b_.collections[0]; bpy.context.scene.collection.children.link(c); O=list(c.all_objects); arm=bpy.data.objects[n+'_rig']; body=bpy.data.objects[n+'_body']; bpy.context.view_layer.update(); twistbones(arm,O)
    bn=[b.name for b in arm.data.bones]
    for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'
    return dict(arm=arm,body=body,O=O,bn=bn,sh=[x.split(':')[-1] for x in bn],R0=np.array([np.array(b.matrix_local)[:3,:3] for b in arm.data.bones]),hd=np.array([list(b.head_local) for b in arm.data.bones]),par=[bn.index(b.parent.name) if b.parent else -1 for b in arm.data.bones])
def pose(p,Q,l,h,i):
    for pb,q in zip(p['arm'].pose.bones,Q[i]): pb.rotation_quaternion=q
    p['arm'].pose.bones[p['bn'][h]].location=l[i]
