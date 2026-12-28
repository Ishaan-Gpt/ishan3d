"""full.py who OUT.png W H spp view [face shapes as JSON]   a finished person in a room with soft window light. Views: port portq face side bust full full3 back hands2 hand.
LEVEL=light|fast|full. BORDER=x0,x1,y0,y1 draws a part. Called by make.py portrait."""
import sys; from where import WORK,SRC; from person import *
n,out,w,h,spp,vw=sys.argv[1:7]; LV=os.environ.get('LEVEL','full'); s=reset(); s.view_settings.look='AgX - Medium High Contrast'; arm,o,H,b,J,names=person(n,sub={'light':1,'fast':2}.get(LV,3 if vw in('face','side','port','portq') else 2),light=LV=='light',fast=LV=='fast'); V=Vector; HT=float(b[:,2].max()); K_=HT/1.627; ZE=float(np.mean([H.eye[0][0][2],H.eye[1][0][2]]))+H.root.matrix_world.translation.z; print('height',round(HT,3),'eyes',round(ZE,3))
if vw in('full3','back','bust','port','portq','hands2'):
    # standing easy: weight on her right leg, arms down, fingers relaxed, head a little to the side
    PO={'LeftArm':(5,-13,-43.5),'RightArm':(-3,15,42),'LeftForeArm':(-12,0,0),'RightForeArm':(-5,0,0),'LeftHand':(6,4,0),'RightHand':(3,-3,0),'Hips':(0,-6,-4),'RightUpLeg':(1,4,12),'RightFoot':(3,-6,-6),'LeftUpLeg':(10,14,0),'LeftLeg':(20,0,0),'LeftFoot':(12,10,4),'Spine':(0,2,2.5),'Spine1':(0,2,2.5),'Spine2':(0,1,2),'Neck':(2,4,-1),'Head':(1,7,-4)}
    HP=json.load(open(SRC+'/hands.json'))['relaxed']
    for L_ in ('Left','Right'):
        for k_,x_ in HP.items(): PO[f'{L_}Hand{k_}']=(x_[0]*(.75 if L_=='Left' else 1.12),x_[1]*(1 if L_=='Left' else -1),x_[2]*(1 if L_=='Left' else -1))
    if vw=='port': PO.update(Neck=(2,-4,1),Head=(1,-9,-2))
    if vw=='portq': PO.update(Neck=(2,9,1),Head=(1,17,2))
    PO.update(json.loads(os.environ.get('POSE') or '{}'))      # bones and degrees on top of the easy stance
    for k,(x,y,z) in PO.items(): arm.pose.bones[M+k].rotation_quaternion=Euler([math.radians(q) for q in(x,y,z)]).to_quaternion()
if vw=='back': arm.rotation_mode='XYZ'; arm.rotation_euler[2]+=math.radians(158); bpy.context.view_layer.update()
import stage; near=vw in('port','portq','face','side','bust'); e=V((0,-.03,ZE+(0 if n=='maya' else .0)-.0)); stage.room((0,-.05,ZE-.04),near)
hd=V(J[JI['middle_01_l']].tolist())
C=dict(full=((0,-5.2*K_,1.05*K_),(0,0,.83*K_),85),full3=((1.6*K_,-4.9*K_,1.15*K_),(0,0,.83*K_),85),back=((1.6*K_,-4.9*K_,1.15*K_),(0,0,.83*K_),85),bust=((.25,-2.2,ZE-.09),(0,0,ZE-.21),85),side=(e+V((1.25,-.05,0)),e,110),face=(e+V((0,-1.25,0)),e,120),port=(e+V((-.42,-1.3,.02)),e+V((0,0,-.06)),105),portq=(e+V((.75,-1.12,.03)),e+V((0,0,-.05)),105),hands2=((0,-2.2*K_,.80*K_),(0,0,.78*K_),85),hand=(hd+V((.35,-.62,.25)),hd+V((0,0,-.01)),130))[vw]; cam=camera(*C,dict(port=7,portq=7,face=4,side=4,bust=2.8,hand=5.6,hands2=4).get(vw,2.0),focus=tuple(e+V((0,-.08,0))) if near else None)
if vw in('port','portq','full3','bust'):   # a soft smile, eyes on the camera
    ex=json.loads(sys.argv[7]) if len(sys.argv)>7 else dict(mouthSmile=.50,cheekSquint=.06,eyeSquint=.04,eyeBlink=.17)
    for k,x in ex.items():
        for kb in o.data.shape_keys.key_blocks:
            if kb.name in(k,k+'_L',k+'_R'): kb.value=x
    for L_ in ('Left','Right'): e_=arm.pose.bones[M+L_+'Eye']; t_=e_.constraints.new('DAMPED_TRACK'); t_.target=cam; t_.track_axis='TRACK_Y'; t_.influence=.80
if os.environ.get('BORDER'): r_=s.render; r_.use_border=True; r_.use_crop_to_border=True; r_.border_min_x,r_.border_max_x,r_.border_min_y,r_.border_max_y=map(float,os.environ['BORDER'].split(','))
if os.environ.get('PRE'): s.cycles.denoising_prefilter=os.environ['PRE']
if os.environ.get('NOISE'): s.cycles.use_denoising=False
if os.environ.get('CLAY'):
    cl_=simple('clay',(.55,.55,.55),.6)
    for i_ in range(2): o.material_slots[i_].material=cl_
for x in bpy.data.objects:
    if x.type=='CURVES' and any(k in x.name for k in('_hair','_baby')): x.pass_index=7
render_strands(out,int(w),int(h),int(spp),.22 if near else .10,7,.9 if near else .6) if os.environ.get('STRANDS','1')=='1' else render(out,int(w),int(h),int(spp))
stage.finish(out)
