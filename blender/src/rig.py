"""One body, one skeleton: Mixamo bone names, natural bend = +X on every bone, the anatomical joint places and skin weights gathered onto them.
python3 rig.py maya OUTDIR   -> maya_rig.blend (skin + skeleton + face shapes), .glb and .fbx of the same"""
import sys; from where import WORK,SRC
from lib import *; from people import PEOPLE,shape,body,S,expr; from meshes import mh_uv; import numpy as np, json
D=WORK+'/mh/'; M='mixamorig:'; META=json.load(open(D+'meta.json')); JN=[j['name'] for j in META['rig']['joints']]; JI={n:i for i,n in enumerate(JN)}
SIDE={'l':'Left','r':'Right'}; FING=dict(thumb='Thumb',index='Index',middle='Middle',ring='Ring',little='Pinky')
def bones():
    """name -> (parent, head joint, tail joint or None)"""
    B={'Hips':(None,'pelvis','spine_03'),'Spine':('Hips','spine_03','spine_04'),'Spine1':('Spine','spine_04','spine_05'),'Spine2':('Spine1','spine_05','neck_01'),'Neck':('Spine2','neck_01','head'),'Head':('Neck','head',None)}
    for s,L in SIDE.items():
        B[L+'Eye']=('Head',None,None); B[L+'Shoulder']=('Spine2','clavicle_'+s,'upper_arm_'+s); B[L+'Arm']=(L+'Shoulder','upper_arm_'+s,'forearm_'+s); B[L+'ForeArm']=(L+'Arm','forearm_'+s,'hand_'+s); B[L+'Hand']=(L+'ForeArm','hand_'+s,'middle_01_'+s)
        for f,F in FING.items():
            for k in (1,2,3): B[f'{L}Hand{F}{k}']=(L+'Hand' if k==1 else f'{L}Hand{F}{k-1}',f'{f}_0{k}_{s}',f'{f}_0{k+1}_{s}' if k<3 else None)
        B[L+'UpLeg']=('Hips','thigh_'+s,'shin_'+s); B[L+'Leg']=(L+'UpLeg','shin_'+s,'foot_'+s); B[L+'Foot']=(L+'Leg','foot_'+s,'toes_'+s); B[L+'ToeBase']=(L+'Foot','toes_'+s,None)
        B[L+'ForeArmRoll']=(L+'ForeArm','forearm_'+s,'hand_'+s)   # helper: carries the hand's twist down the forearm
    return B
def gather():
    """141 anatomical joints -> shares of our bones"""
    R={'root':{'Hips':1},'pelvis':{'Hips':1},'spine_01':{'Hips':.7,'Spine':.3},'spine_02':{'Hips':.4,'Spine':.6},'spine_03':{'Spine':1},'spine_04':{'Spine1':1},'spine_05':{'Spine2':1},'neck_01':{'Neck':1},'neck_02':{'Neck':.5,'Head':.5},'head':{'Head':1},'jaw':{'Head':1}}
    for s,L in SIDE.items():
        a=lambda n,**k:R.__setitem__(n+'_'+s,{(x if x in('Hips','Spine2','Head') else L+x):w for x,w in k.items()})
        for n in ('girdle','shoulder','acromion','clavicle','scapula','deltoid_clavicle','deltoid_acromion','deltoid_corner','deltoid_spine','coracoid','triceps_blade','trapezius_outer','trapezius_clavicle','blade_top'): a(n,Shoulder=1)
        for n in ('blade_angle','blade_root','trapezius_middle','pectoral_inner','pectoral_outer'): a(n,Shoulder=.6,Spine2=.4)
        a('upper_arm',Arm=1); a('upper_arm_ease1',Arm=.33,Shoulder=.67); a('upper_arm_ease2',Arm=.67,Shoulder=.33); a('deltoid_arm',Arm=.75,Shoulder=.25)
        for n in ('pectoral_upper','pectoral_middle','pectoral_lower','latissimus_arm','teres_major_arm'): a(n,Arm=.45,Spine2=.55)
        for n in ('coracobrachialis_arm','biceps_arm','triceps_arm'): a(n,Arm=1)
        a('forearm',ForeArm=1); a('forearm_ease1',ForeArm=.5,Arm=.5); a('radius',ForeArmRoll=.92,ForeArm=.08); a('radius_ease2',ForeArmRoll=.66,ForeArm=.34); a('radius_ease1',ForeArmRoll=.33,ForeArm=.67); a('hand',Hand=1)
        for f,F in FING.items():
            for k in (1,2,3): a(f'{f}_0{k}',**{f'Hand{F}{k}':1})
        a('thigh',UpLeg=1); a('thigh_ease1',UpLeg=.33,Hips=.67); a('thigh_ease2',UpLeg=.67,Hips=.33); a('shin',Leg=1); a('shin_ease1',Leg=.5,UpLeg=.5); a('foot',Foot=1); a('toes',ToeBase=1)
        for k in range(1,6): a(f'toe_{k}',ToeBase=1)
    # the names put the side last ("upper_arm_ease1_r")
    return R
def weights(names):
    wI=np.fromfile(D+'arr_wI.Uint8Array',np.uint8).reshape(-1,6)[:13380]; wV=np.fromfile(D+'arr_wV.Float32Array',np.float32).reshape(-1,6)[:13380]; R=gather(); A=np.zeros((141,len(names)))
    for j,n in enumerate(JN):
        for b,w in R.get(n,{'Head':1}).items(): A[j,names.index(b)]=w
    W=np.zeros((13380,len(names)))
    for k in range(6): W+=A[wI[:,k]]*wV[:,k,None]
    W[W<.004]=0; return W/W.sum(1,keepdims=True)
def skeleton(n,b,J,eyes,root=None):
    B=bones(); P=lambda j:J[JI[j]]; ar=bpy.data.armatures.new(n+'_skeleton'); o=bpy.data.objects.new(n+'_rig',ar); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o; bpy.ops.object.mode_set(mode='EDIT'); E={}
    top=b[:,2].max(); mk=META['marks']
    for k,(pa,h,t) in B.items():
        e=ar.edit_bones.new(M+k); E[k]=e; e.use_deform=True
        if k.endswith('Eye'): c=eyes[0 if k[0]=='L' else 1]; H=np.array(c); T=H+[0,-.03,0]
        else:
            H=P(h); 
            if t: T=P(t)
            elif k=='Head': T=np.array([0,H[1],top])
            elif 'ToeBase' in k: T=b[mk['toe_tip_'+('l' if k[0]=='L' else 'r')]]; T=np.array([H[0]+(T[0]-H[0])*.9,T[1],T[2]])
            else: prev=P(h[:-3]+str(int(h[-3])-1)+h[-2:]); T=H+(H-prev)*.82
        e.head=H.tolist(); e.tail=T.tolist()
        if pa: e.parent=E[pa]
    v=lambda x:Vector(np.asarray(x,float).tolist())
    for k,e in E.items():
        L=k[0]=='L'; s='l' if L else 'r'; z=(0,-1,0)
        if 'Leg' in k and 'Up' not in k: z=(0,1,0)
        if k.endswith(('Foot','ToeBase')): z=(0,0,1)
        if k.endswith('Eye'): z=(0,0,1)
        if 'Arm' in k or 'Hand' in k:
            h,i5,i2,m=(P(x+'_'+s) for x in ('hand','little_01','index_01','middle_01')); nrm=np.cross(i2-h,i5-h); nrm/=np.linalg.norm(nrm); palm=nrm if nrm@(np.array([0,h[1],h[2]-.3])-h)>0 else -nrm
            u=P('forearm_'+s)-P('upper_arm_'+s); f=h-P('forearm_'+s); z=palm if 'Hand' in k else f-u*(f@u)/(u@u)   # elbow plane
            if 'ForeArm' in k: z=-(u-f*(u@f)/(f@f))
            if 'Thumb' in k: a=P('thumb_03_'+s)-P('thumb_02_'+s); c=m-h; z=np.cross(np.cross(a,palm*.75+(P('little_01_'+s)-P('index_01_'+s))/.07*.6),a)
        if 'Shoulder' in k: z=(0,-1,0)
        e.align_roll(v(z))
    bpy.ops.object.mode_set(mode='OBJECT')
    for L in ('Left','Right'):
        pb=o.pose.bones[M+L+'ForeArmRoll']; c=pb.constraints.new('COPY_ROTATION'); c.target=o; c.subtarget=M+L+'Hand'; c.use_x=c.use_z=False; c.target_space=c.owner_space='LOCAL_OWNER_ORIENT' if False else 'LOCAL'; c.influence=.95
    for pb in o.pose.bones: pb.rotation_mode='QUATERNION'
    ar.display_type='STICK'; return o,list(B)
def eyecentres(acc):
    out=[]
    for lo,hi in ((21451,22221),(23021,23791)): e=acc[lo-11248:hi-11248]; A=np.c_[2*e,np.ones(len(e))]; x=np.linalg.lstsq(A,(e**2).sum(1),rcond=None)[0]; out.append(x[:3])
    return sorted(out,key=lambda c:-c[0])   # her left eye (+x) first
def bind(o,arm,W,names,smooth=6):
    for i,b in enumerate(names):
        g=o.vertex_groups.new(name=M+b)
        for w in np.unique(np.round(W[:,i],3)):
            if w>0: g.add(np.where(np.round(W[:,i],3)==w)[0].tolist(),float(w),'REPLACE')
    o.parent=arm; m=o.modifiers.new('skeleton','ARMATURE'); m.object=arm
    if smooth: c=o.modifiers.new('soft bends','CORRECTIVE_SMOOTH'); c.iterations=smooth; c.factor=.5; c.smooth_type='LENGTH_WEIGHTED'; c.use_only_smooth=False; c.rest_source='ORCO'; c.use_pin_boundary=True; g=o.vertex_groups.new(name='soft'); hd=W[:,names.index('Head')]; [g.add(np.where((np.round(1-hd,1)==w))[0].tolist(),float(w),'REPLACE') for w in np.round(np.arange(.1,1.05,.1),1)]; c.vertex_group='soft'   # the face keeps its own points: only the body needs this
def make(n):
    p=PEOPLE[n]; v,a,_=shape(p); b,J,sc=body(n,p,v); fl=-b[:,2].min(); up=np.array([0,0,fl]); b=b+up; J=J+up; a=a+up; vt,fv,ft=mh_uv(); Q=np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4).astype(int)
    me=bpy.data.meshes.new(n+'_body'); me.from_pydata(b.tolist(),[],[list(dict.fromkeys(x)) for x in Q.tolist()]); o=bpy.data.objects.new(n+'_body',me); bpy.context.scene.collection.objects.link(o); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    assert (np.sort(fv,1)==np.sort(Q,1)).all(); u=me.uv_layers.new(name='body'); L=[]
    for x,fvx,ftx in zip(Q.tolist(),fv.tolist(),ft.tolist()): d=dict(zip(fvx,ftx)); L+= [vt[d[c]] for c in dict.fromkeys(x)]
    u.data.foreach_set('uv',np.array(L,np.float32).ravel()); eyes=eyecentres(a); arm,names=skeleton(n,b,J,eyes); W=weights(names); bind(o,arm,W,names)
    q=np.clip((S['mean'][:,2]+.175)/.09,0,1); q=q*q*(3-2*q); o.shape_key_add(name='Basis'); E_=expr(v,a-up)
    for i,k in enumerate(map(str,S['names'])):
        x=b.copy(); x[S['keep']]+=E_[i]*q[:,None]; sk=o.shape_key_add(name=k); sk.data.foreach_set('co',x.astype(np.float32).ravel()); sk.slider_max=1.5; sk.value=0.
    return arm,o,W,names,b,J,a,eyes,fl
if __name__=='__main__':
    n,out=sys.argv[1:3]; os.makedirs(out,exist_ok=True); reset(); arm,o,W,names,b,J,a,eyes,fl=make(n); o.data.materials.append(simple('skin',(.62,.40,.28),.5))
    print('height',round(np.ptp(b[:,2]),3),'heads',round(np.ptp(b[:,2])/(b[:,2].max()-S['v' if 'v' in S else 'mean'][S['li'][18],2]),2),'bones',len(names),'unweighted',int((W.sum(1)<.99).sum()))
    np.savez_compressed(f'{out}/{n}_rig.npz',verts=b.astype(np.float32),quads=np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4),weights=W.astype(np.float32),bones=np.array(names),eyes=np.array(eyes))
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/{n}_rig.blend',compress=True)
    try: bpy.ops.preferences.addon_enable(module='io_scene_gltf2'); bpy.ops.export_scene.gltf(filepath=f'{out}/{n}_rig.glb',export_morph=True,export_skins=True,export_animations=False)
    except Exception as e: print('glb',str(e)[-300:])
    try: bpy.ops.export_scene.fbx(filepath=f'{out}/{n}_rig.fbx',use_mesh_modifiers=False,add_leaf_bones=False,bake_anim=False,use_armature_deform_only=True)
    except Exception as e: print('fbx',str(e)[-300:])
