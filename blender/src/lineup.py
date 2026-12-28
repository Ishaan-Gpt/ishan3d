"""everybody together, loaded from the finished files: python3 lineup.py OUT W H spp light|fast|full [who,who,...]   (make each one first: castexport.py who level)"""
import sys; from where import WORK,SRC; from lib import *; import stage,json,time; M='mixamorig:'
out,w,h,spp,kind=sys.argv[1:6]; who=(sys.argv[6] if len(sys.argv)>6 else 'dev,rosa,zuri,bell').split(','); vw=sys.argv[7] if len(sys.argv)>7 else 'all'; s=reset(); s.view_settings.look='AgX - Medium High Contrast'; t0=time.time(); R=WORK+'/out/'
def stand(arm,k):
    PO={'LeftArm':(5,-13,-43.5),'RightArm':(-3,15,42),'LeftForeArm':(-12,0,0),'RightForeArm':(-5,0,0),'LeftHand':(6,4,0),'RightHand':(3,-3,0),'Hips':(0,-6,-4),'RightUpLeg':(1,4,12),'RightFoot':(3,-6,-6),'LeftUpLeg':(10,14,0),'LeftLeg':(20,0,0),'LeftFoot':(12,10,4),'Spine':(0,2,2.5),'Spine1':(0,2,2.5),'Spine2':(0,1,2),'Neck':(2,4,-1),'Head':(1,7,-4)}
    HP=json.load(open(SRC+'/hands.json'))['relaxed']
    for L_ in ('Left','Right'):
        for k_,x_ in HP.items(): PO[f'{L_}Hand{k_}']=(x_[0]*(.75 if L_=='Left' else 1.12),x_[1]*(1 if L_=='Left' else -1),x_[2]*(1 if L_=='Left' else -1))
    if k%2:   # every other one mirrored, so they don't all stand the same way
        PO={(n.replace('Left','#').replace('Right','Left').replace('#','Right')):(x,-y,-z) for n,(x,y,z) in PO.items()}
    for n,(x,y,z) in PO.items(): b=arm.pose.bones[M+n]; b.rotation_mode='QUATERNION'; b.rotation_quaternion=Euler([math.radians(q) for q in(x,y,z)]).to_quaternion()
n=len(who); H={}
for i,k in enumerate(who):
    f=f'{R}{k}'+('' if kind=='full' else '_'+kind)+'.blend'
    with bpy.data.libraries.load(f,link=False) as (a,b): b.collections=[k]
    c=b.collections[0]; s.collection.children.link(c); arm=[x for x in c.objects if x.type=='ARMATURE'][0]; stand(arm,i); u=i-(n-1)/2; arm.rotation_mode='XYZ'; arm.location=(u*.66,.10*abs(u)**1.3+(.38 if i%2==0 else 0),0); arm.rotation_euler[2]+=math.radians(-u*5); print(k,os.path.basename(f),round(time.time()-t0,1))
    for x in c.objects:
        if x.type=='CURVES' and '_hair' in x.name: x.pass_index=7
stage.room((0,-.05,1.5),False); D_=8.6 if n>4 else 6.; camera((0,-D_,1.25),(0,0,.93),float(os.environ.get('LENS',70 if n>4 else 75)),5.6)
print('faces',sum(len(x.data.polygons) for x in bpy.data.objects if x.type=='MESH')); render(out,int(w),int(h),int(spp)); stage.finish(out)
