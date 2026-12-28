"""One Blender scene for the whole film; load(seg) puts a segment's acting on people and props. Nothing is keyed by hand here."""
import sys,os,math,time; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/world']
import bpy,numpy as np,wl,deli,props,cam as CAM
from acts import SEG,TZ,JH
from scipy.spatial.transform import Rotation as Ro
ALL=('dev','rosa','zuri','bell'); PE={}; PR={}; CUR={}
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
def person(n,kind='fast'):
    with bpy.data.libraries.load(f'{H}/people/{n}{"" if kind=="full" else "_"+kind}.blend') as (a,b): b.collections=[n]
    c=b.collections[0]; bpy.context.scene.collection.children.link(c); O=list(c.all_objects); arm=bpy.data.objects[n+'_rig']; body=bpy.data.objects[n+'_body']; bpy.context.view_layer.update(); twistbones(arm,O)
    bn=[b.name for b in arm.data.bones]; sh=[x.split(':')[-1] for x in bn]; R0=np.array([np.array(b.matrix_local)[:3,:3] for b in arm.data.bones]); hd=np.array([list(b.head_local) for b in arm.data.bones]); par=[bn.index(b.parent.name) if b.parent else -1 for b in arm.data.bones]
    for pb in arm.pose.bones: pb.rotation_mode='QUATERNION'
    tr=bpy.data.objects.get(n+'_trousers')
    for g in('apron','tshirt'):      # what hangs over the trousers is never pushed through by them
        o=bpy.data.objects.get(f'{n}_{g}')
        if o and tr and not o.modifiers.get('out'):
            vg=o.vertex_groups.new(name='low'); zt=max(v.co.z for v in tr.data.vertices)+(.0 if g!='apron' else -.02); vg.add([v.index for v in o.data.vertices if v.co.z<zt],1.,'REPLACE'); q=o.modifiers.new('out','SHRINKWRAP'); q.vertex_group='low'; q.target=tr; q.wrap_method='NEAREST_SURFACEPOINT'; q.wrap_mode='OUTSIDE'; q.offset=.005 if g=='apron' else .004; i=max((k for k,m in enumerate(o.modifiers) if m.type in('ARMATURE','CORRECTIVE_SMOOTH')),default=-1)+1; o.modifiers.move(len(o.modifiers)-1,i)
    o=bpy.data.objects.get(n+'_apron')
    if o:      # below the waist the apron goes with the thighs, evenly from one leg to the other
        from scipy.spatial import cKDTree; g=lambda q:(lambda a:(q.data.vertices.foreach_get('co',a),a.reshape(-1,3))[1])(np.empty(len(q.data.vertices)*3,'f')); va,vt=g(o),g(tr); names=[x.name for x in tr.vertex_groups]; Wt=np.zeros((len(vt),len(names)))
        for v in tr.data.vertices:
            for e in v.groups: Wt[v.index,e.group]=e.weight
        d,i=cKDTree(vt).query(va,160); k=np.exp(-(d/.055)**2)+1e-6; k/=k.sum(1,keepdims=True); W=np.einsum('ij,ijk->ik',k,Wt[i]); zt=vt[:,2].max(); u=np.clip((zt+.02-va[:,2])/.10,0,1)
        for j,nm in enumerate(names):
            if W[:,j].max()<.003: continue
            vg=o.vertex_groups.get(nm) or o.vertex_groups.new(name=nm)
            for q in np.where(u>0)[0]:
                try: w0=vg.weight(int(q))
                except RuntimeError: w0=0.
                vg.add([int(q)],float(w0*(1-u[q])+W[q,j]*u[q]),'REPLACE')
        keep=set(names)
        for vg in o.vertex_groups:
            if vg.name not in keep and vg.name!='low': 
                for q in np.where(u>0)[0]:
                    try: vg.add([int(q)],vg.weight(int(q))*(1-u[q]),'REPLACE')
                    except RuntimeError: pass
    o=bpy.data.objects.get(n+'_armhair'); o and setattr(o,'hide_render',True)
    o=bpy.data.objects.get(n+'_tshirt')
    if o:      # one straight hem
        me=o.data; v=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); e=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',e); F=np.array([list(p.vertices)+[-1]*(4-len(p.vertices)) for p in me.polygons]); q=np.sort(np.concatenate([np.stack([F[:,i],F[:,(i+1)%4]],1) for i in range(4)]),1); q=q[(q>=0).all(1)&(q[:,0]!=q[:,1])]; u,ct=np.unique(q,axis=0,return_counts=True); rim=np.unique(u[ct==1]); z0=v[:,2].min(); rim=rim[(v[rim,2]<z0+.05)&(np.abs(v[rim,0])<.25)]; from scipy.spatial import cKDTree; zt=np.median(v[rim,2])-.002; lo=np.where((v[:,2]<zt+.035)&(np.abs(v[:,0])<.27))[0]; d,i=cKDTree(v[rim][:,:2]).query(v[lo][:,:2]); k=np.clip(1-(v[lo,2]-v[rim,2][i])/.03,0,1); dz=(zt-v[rim,2])[i]*k; v[lo,2]+=dz; me.vertices.foreach_set('co',v.ravel()); me.update()
    if n=='bell':      # smooth a pinch in the jumper, and close the slit of the shirt under the collar
        o=bpy.data.objects['bell_jumper']; me=o.data; v=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); E=np.empty(len(me.edges)*2,int); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2); w=np.clip(1.6-np.linalg.norm(v-np.array([.085,-.080,1.057]),axis=1)/.025,0,1)[:,None]; ct=np.bincount(E.ravel(),minlength=len(v))[:,None]
        for _ in range(0 if os.environ.get('NOJ') else 120): S=np.zeros_like(v); np.add.at(S,E[:,0],v[E[:,1]]); np.add.at(S,E[:,1],v[E[:,0]]); v=v+(S/ct-v)*w*.6
        me.vertices.foreach_set('co',v.astype('f').ravel()); me.update()
    if n=='bell':      # a small brooch at her collar
        q=bpy.data.objects['bell_collar'].data; v=np.empty(len(q.vertices)*3,'f'); q.vertices.foreach_get('co',v); v=v.reshape(-1,3); m=v[(np.abs(v[:,0])<.020)&(v[:,1]<-.02)]; z=np.percentile(m[:,2],12); y=m[np.abs(m[:,2]-z)<.012][:,1].min(); br=wl.pillow('bell_brooch',(.022,.0095,.022),2,1,wl.mat("brooch",'#1f6b3a',.12,coat=.8),c,None,(0,0,0),n=20); ri=wl.lathe('bell_brooch_r',[(.0107,-.0015),(.0137,-.0015),(.0137,.0015),(.0107,.0015)],wl.mat('gold','#d8a545',.2,1.),c,None,28,axis='y')
        q=bpy.data.objects['bell_shirt']; v=np.empty(len(q.data.vertices)*3,'f'); q.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); near=v[(np.abs(v[:,0])<.022)&(v[:,1]<-.02)&(v[:,2]<z+.004)&(v[:,2]>z-.05)]; A_=np.c_[near[:,2],np.ones(len(near))]; ab=np.linalg.lstsq(A_,near[:,1],rcond=None)[0]; pk=wl.pillow('bell_placket',(.020,.004,.062),2,1,q.data.materials[0],c,None,(0,0,0),n=20); zc=float(z)-.020; pk.parent=arm; pk.parent_type='BONE'; pk.parent_bone='mixamorig:Spine2'; bpy.context.view_layer.update(); from mathutils import Matrix; pk.matrix_world=arm.matrix_world@Matrix.Translation((0,float(ab[0]*zc+ab[1])+.0035,zc))@Matrix.Rotation(-math.atan(float(ab[0])),4,'X')
        for k in(br,ri): k.parent=arm; k.parent_type='BONE'; k.parent_bone='mixamorig:Spine2'; bpy.context.view_layer.update(); from mathutils import Matrix; k.matrix_world=arm.matrix_world@Matrix.Translation((0,float(y)-.0036,float(z)-.0035))@Matrix.Rotation(math.radians(-14),4,'X')
    for m in bpy.data.materials:      # finer relief on the face than the picture sheet gives by itself
        if m.name.startswith(f'skin_{n}_') and m.name[-1] in '01' and m.node_tree and 'more' not in m:
            m['more']=1
            for x in m.node_tree.nodes:
                if x.type=='BUMP': x.inputs['Strength'].default_value*={'bell':1.7,'rosa':1.4}.get(n,1.3)
    PE[n]=dict(c=c,arm=arm,body=body,bn=bn,sh=sh,R0=R0,hd=hd,par=par,O=O); return PE[n]
def setup(who=ALL,kind='fast',light=True):
    wl.reset(); s=bpy.context.scene; s.render.fps=30; C=deli.build(light); deli.table(); props.table_things(); deli.people_light()
    for n in('jar','oil','pickle','bottle','stream','clipboard','pen','hammer','cup','saucer','fork'): PR[n]=getattr(props,n)()
    for w in who: person(w,kind.get(w,'fast') if isinstance(kind,dict) else kind)
    q=bpy.data.objects.get('neon_in')
    if q: q.data.energy*=.12; q.data.color=(1,.62,.52)
    rx=bpy.data.collections.new('faces_only'); [rx.objects.link(o) for w in who for o in PE[w]['O']]      # two soft lamps in her corner that fall on people alone, so the stored light of the room stays true
    for nm,at,to,sz,en,co in(('corner_key',(.55,1.05,1.95),(1.44,2.12,1.22),.55,15,(1,.90,.78)),('corner_rim',(2.25,2.45,1.85),(1.44,2.15,1.25),.35,6,(.80,.90,1.))):
        q=wl.area(at,to,sz,en,co,nm,sz,bpy.data.collections['face_light']); q.visible_glossy=False; q.visible_camera=False; q.light_linking.receiver_collection=rx
    c=bpy.data.cameras.new('cam'); o=bpy.data.objects.new('cam',c); s.collection.objects.link(o); s.camera=o; c.sensor_width=c.sensor_height=36; c.sensor_fit='VERTICAL'; c.clip_start=.01; c.clip_end=100; c.dof.use_dof=True; o.rotation_mode='QUATERNION'; return s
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
def load(seg):
    if CUR.get('seg')==seg: return
    f=f'{H}/play/{seg}.npz'; Z=dict(np.load(f,allow_pickle=True)); fr=Z['frames']; CUR.clear(); CUR.update(seg=seg,Z=Z,f0=int(fr[0]),n=len(fr),who={},cam=CAM.path(fr))
    for w,p in PE.items():
        on=w+'|G' in Z; p['c'].hide_render=not on; p['c'].hide_viewport=not on
        if on: Q,l,h=quats(p,Z,w); F={k.split('|face_')[1]:v for k,v in Z.items() if k.startswith(w+'|face_')}; CUR['who'][w]=(Q,l,h,F)
def hide(r,v):
    for o in [r,*r.children_recursive]: o.hide_render=v; o.hide_viewport=v
_v={}
def frame(f):
    """everything at film frame f (may be a fraction)"""
    s=bpy.context.scene; seg=next(k for k,(a,b) in SEG.items() if a-.5<=f<=b+.5); load(seg); Z=CUR['Z']; x=min(max(f-CUR['f0'],0),CUR['n']-1.001); i=int(x); u=x-i; mix=lambda A:A[i]*(1-u)+A[i+1]*u if u>1e-6 else A[i]
    from mathutils import Matrix
    for w,(Q,l,h,F) in CUR['who'].items():
        p=PE[w]; q=mix(Q); q=q/np.linalg.norm(q,axis=1,keepdims=True); L=mix(l)
        for pb,qq in zip(p['arm'].pose.bones,q): pb.rotation_quaternion=qq
        p['arm'].pose.bones[p['bn'][h]].location=L; kb=p['body'].data.shape_keys.key_blocks
        for k,v in F.items():
            if k in kb: 
                if kb[k].slider_max<2: kb[k].slider_max=2; kb[k].slider_min=-1
                kb[k].value=float(mix(v))
    for n,r in PR.items():
        k='M|'+n
        if n in('oil','stream'): continue
        vis=k in Z
        if _v.get(n)!=vis: hide(r,not vis); _v[n]=vis; _b[0]=None if n=='pickle' else _b[0]
        if vis: r.rotation_mode='QUATERNION'; A=mix(Z[k]); r.matrix_world=Matrix(A.tolist())
    b=float(mix(Z['X|bite'])) if 'X|bite' in Z else 0; o=bpy.data.objects['pickle_b']
    if 'X|bite' in Z: bite(b>.5)
    else: bite(False)
    ol=float(mix(Z['X|oil'])) if 'X|oil' in Z else 0; r=PR['oil']; v=ol>.002 and 'M|jar' in Z
    if _v.get('oil')!=v: hide(r,not v); _v['oil']=v
    if v: A=Matrix(mix(Z['M|jar']).tolist()); r.matrix_world=A@Matrix.Translation((0,0,.0085))@Matrix.Diagonal((1,1,ol,1))
    st=float(mix(Z['X|stream'])) if 'X|stream' in Z else 0; r=PR['stream']; v=st>.02
    if _v.get('st')!=v: hide(r,not v); _v['st']=v
    if v: a=mix(Z['X|stream_top']); c=mix(Z['X|stream_bot']); d=c-a; L=np.linalg.norm(d); r.rotation_mode='QUATERNION'; from mathutils import Vector; r.rotation_quaternion=Vector((0,0,-1)).rotation_difference(Vector(d.tolist())); r.location=a; r.scale=(st,st,L)
    if 'X|word' in Z: word(float(mix(Z['X|word'])))
    C=CUR['cam']; o=s.camera; e=mix(C['eye']); R=mix(C['R']); o.location=e; o.rotation_quaternion=Matrix(R.tolist()).to_quaternion(); d=o.data; d.lens=float(mix(C['lens'])); d.dof.focus_distance=float(mix(C['focus'])); d.dof.aperture_fstop=FST.get(seg,3.2)*max(.55,min(1.6,.85/d.dof.focus_distance)) ; return seg
FST={}
def word(u):
    o=bpy.data.objects['cb_w']; w='PICKLE'; k=int(np.clip(np.ceil(u*len(w)-.15),0,len(w))); t=w[:k]
    if o.data.body!=t or o.data.align_x!='LEFT': o.data.align_x='LEFT'; o.location.x=-.083; o.data.body=t
_b=[None]
def bite(on):
    if _b[0]==on: return
    _b[0]=on; bpy.data.objects['pickle_s'].hide_render=on; o=bpy.data.objects['pickle_b']; me=o.data
    if 'full' not in o: import json; v=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',v); o['full']=1; _b.append(v)
    v=_b[1].reshape(-1,3).copy()
    if on: x0=_b[1].reshape(-1,3)[:,0]; m=x0>.024; k=np.clip((x0[m]-.024)/.032,0,1); v[m,0]=.024-.0035*np.sin(k*np.pi); v[m,1]=.004+(v[m,1]-.004)*(1-k); v[m,2]*=(1-k)
    me.vertices.foreach_set('co',v.ravel()); me.update()
