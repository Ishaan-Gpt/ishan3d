"""Clothes that fall and swing: a cloth simulation laid over any movement.
python cloth.py PLAY.npz PERSON garment OUT.npz [quality]     PLAY.npz: what a Take saves. OUT.npz: every point of the garment in every picture."""
import sys,os,time; F2=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../films/the-last-pickle/src'); sys.path[:0]=[F2,F2+'/world']; t0=time.time()
import bpy,numpy as np,build as B,wl
from scipy.spatial.transform import Rotation as Ro
play,who,gar,out=sys.argv[1:5]; q_=int(sys.argv[5]) if len(sys.argv)>5 else 6
# how each kind of cloth behaves, and where it is held: (height of the hold as a share, mass, stiffness, bending)
KIND=dict(tshirt=dict(mass=.16,stiff=14,bend=.35,hold='neck'),shirt=dict(mass=.16,stiff=16,bend=.45,hold='neck'),jumper=dict(mass=.30,stiff=12,bend=.9,hold='neck'),trousers=dict(mass=.32,stiff=24,bend=2.2,hold='waist'),apron=dict(mass=.28,stiff=22,bend=1.2,hold='bib'))[gar]
wl.reset(); s=bpy.context.scene; p=B.person(who); Z=dict(np.load(play,allow_pickle=True)); Q,l,h=B.quats(p,Z,who); n=len(Q); arm=p['arm']; body=p['body']; o=bpy.data.objects[f'{who}_{gar}']; PRE=34; HOLD=10
Q0=np.zeros_like(Q[0]); Q0[:,0]=1
def key(f,q,loc):
    for pb,qq in zip(arm.pose.bones,q): pb.rotation_quaternion=qq; pb.keyframe_insert('rotation_quaternion',frame=f)
    b=arm.pose.bones[p['bn'][h]]; b.location=loc; b.keyframe_insert('location',frame=f)
sg=np.where((Q0*Q[0]).sum(1)<0,-1,1)[:,None]
for f in range(1,PRE+1): u=min(1,(f-1)/(PRE-HOLD-1)); u=u*u*(3-2*u); q=Q0*(1-u)+Q[0]*sg*u; key(f,q/np.linalg.norm(q,axis=1,keepdims=True),l[0]*u)
for i in range(n): key(PRE+i,Q[i]*sg,l[i])
for fc in (arm.animation_data.action.fcurves if hasattr(arm.animation_data.action,'fcurves') else []):
    for k in fc.keyframe_points: k.interpolation='LINEAR'
# what the cloth lies on: the body, and under an apron the clothes
def low(o): [setattr(m,'show_viewport',False) for m in o.modifiers if m.type in('SUBSURF','MASK','SOLIDIFY')]
low(body); cols=([] if gar=='apron' else [body])+([bpy.data.objects[f'{who}_{g}'] for g in('trousers',) if f'{who}_{g}' in bpy.data.objects] if gar=='apron' else [bpy.data.objects[f'{who}_trousers']] if gar in('tshirt','jumper') else [])
for c in cols: low(c); c.modifiers.new('c','COLLISION'); k=c.collision; k.thickness_outer=.002 if c is body else .0025; k.thickness_inner=.012; k.cloth_friction=8; k.damping=.5
for x in list(p['c'].all_objects):
    if x not in cols and x is not o and x is not arm: x.hide_viewport=True
for m in list(o.modifiers):
    if m.type in('SOLIDIFY','SUBSURF','SHRINKWRAP'): m.show_viewport=False; m.show_render=False
nv=len(o.data.vertices); v=np.empty(nv*3,'f'); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); hd=dict(zip(p['sh'],p['hd'])); z=v[:,2]
if KIND['hold']=='neck': zn=hd['Neck'][2]; d=np.linalg.norm(v-np.array([0,hd['Neck'][1],zn]),axis=1); ax=np.clip(np.abs(v[:,0])/abs(hd['LeftArm'][0]),0,1.3); w=np.clip((.135-d)/.05,0,1); top=np.clip(1-(hd['LeftArm'][2]+.045-z)/.05,0,1)*(ax<1.1); w=np.maximum(w,top*.55)
elif KIND['hold']=='waist': w=np.clip((z-(z.max()-.055))/.03,0,1)
else: w=np.clip((z-(hd['Spine'][2]-.035))/.03,0,1)      # an apron is tied at the waist: the bib goes with the chest, the skirt hangs free
if gar=='trousers':      # the hem keeps to its ankle, the knees give a little
    lo=np.clip((z.min()+.16-z)/.12,0,1); w=np.maximum(w,.42*lo); w=np.maximum(w,.03)
if gar=='tshirt':      # the edge of a sleeve stays on its arm, or bare gaps show
    for L in('Left','Right'): a=hd[L+'ForeArm']-hd[L+'Arm']; u=(v-hd[L+'Arm'])@a/(a@a); far=np.linalg.norm(v-hd[L+'Arm']-np.clip(u,0,1)[:,None]*a,axis=1)<.13; ue=u[far&(u>.2)].max(); w=np.maximum(w,np.where(far,np.clip((u-(ue-.22))/.15,0,1),0)*.6)
if gar in('shirt','jumper'):      # a cuff stays on its wrist
    for L in('Left','Right'): d=np.linalg.norm(v-hd[L+'Hand'],axis=1); w=np.maximum(w,np.clip((.075-d)/.03,0,1)*.9)
w=np.maximum(w,.004); g=o.vertex_groups.new(name='hold')
for x in np.unique(np.round(w,2 if 0 else 3)): g.add(np.where(np.round(w,3)==x)[0].tolist(),float(x),'REPLACE')
m=o.modifiers.new('cloth','CLOTH'); 
while o.modifiers.find('cloth')>max(i for i,x in enumerate(o.modifiers) if x.type in('ARMATURE','CORRECTIVE_SMOOTH'))+1: o.modifiers.move(o.modifiers.find('cloth'),o.modifiers.find('cloth')-1)
c=m.settings; c.quality=q_; c.mass=KIND['mass']; c.tension_stiffness=c.compression_stiffness=KIND['stiff']; c.shear_stiffness=KIND['stiff']*.3; c.bending_model='ANGULAR'; c.bending_stiffness=KIND['bend']; c.tension_damping=c.compression_damping=4; c.shear_damping=3; c.bending_damping=.5; c.air_damping=1.5; c.vertex_group_mass='hold'; c.pin_stiffness=1.
k=m.collision_settings; k.collision_quality=3; k.distance_min=.002; k.use_self_collision=False; k.friction=8; s.frame_start=1; s.frame_end=PRE+n; m.point_cache.frame_start=1; m.point_cache.frame_end=PRE+n; s.gravity=(0,0,-9.81)
print(who,gar,nv,'points, set up %.1f s'%(time.time()-t0),flush=True); t1=time.time(); O=np.zeros((n,nv,3),'f'); rd=lambda:(lambda e,r:(e.vertices.foreach_get('co',r),r.reshape(-1,3).copy())[1])(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(),np.empty(nv*3,'f'))
for f in range(1,PRE+n):
    s.frame_set(f)
    if f>=PRE: O[f-PRE]=rd()
    if f in(5,PRE): print('  at',f,'%.1f s'%(time.time()-t1),flush=True)
dt=time.time()-t1
e=np.empty(len(o.data.edges)*2,int); o.data.edges.foreach_get('vertices',e); e=e.reshape(-1,2); import scipy.sparse as sp; Ad=sp.coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(nv,nv)).tocsr(); Ad=sp.diags(1/np.maximum(np.asarray(Ad.sum(1)).ravel(),1))@Ad
for i in range(n):      # the finest grain of the simulation is taken out, the folds stay
    for lam in (.6,-.62)*5: O[i]+=lam*(Ad@O[i]-O[i])
# beside the plain bend: how far the cloth moved by itself
m.show_viewport=False; D=[]
for i in range(0,n,8): s.frame_set(PRE+i); r=rd(); D.append(np.linalg.norm(O[i]-r,axis=1))
D=np.array(D); print(f'{who} {gar}: {nv} points, {dt:.0f} s, {dt/(PRE+n):.2f} s a picture; differs from the plain bend by {1000*D.mean():.0f} mm on average, {1000*np.percentile(D,99):.0f} mm at most (99%)',flush=True); np.savez_compressed(out,co=O.astype('f2'),sec=dt,name=f'{who}_{gar}')
