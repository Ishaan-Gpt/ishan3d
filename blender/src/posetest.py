import sys; from where import WORK,SRC
from rig import *
reset(); arm,o,W,names,b,J,a,eyes,fl=make(sys.argv[1] if len(sys.argv)>1 else 'maya'); o.data.materials.append(simple('clay',(.62,.50,.42),.6)); o.modifiers.new('s','SUBSURF').render_levels=1
def pose(d):
    for pb in arm.pose.bones: pb.rotation_quaternion=(1,0,0,0)
    for k,(x,y,z) in d.items():
        for L in (('Left','Right') if k[0]=='*' else ('',)):
            pb=arm.pose.bones[M+(L+k[1:] if L else k)]; sg=-1 if L=='Right' else 1; pb.rotation_quaternion=Euler([math.radians(x),math.radians(y*sg),math.radians(z*sg)],'XYZ').to_quaternion()
fist={f'*Hand{F}{k}':(a,0,0) for F in ('Index','Middle','Ring','Pinky') for k,a in ((1,75),(2,95),(3,60))}; fist.update({'*HandThumb1':(15,0,0),'*HandThumb2':(30,0,0),'*HandThumb3':(45,0,0)})
P=[('rest',{}),('fold',{'*ForeArm':(100,0,0),'*Arm':(30,0,0),'*Hand':(0,80,0)}),('armsz',{'*Arm':(0,0,-60),'*Shoulder':(0,0,-15)}),('armz+',{'*Arm':(0,0,60),'*Shoulder':(0,0,15)}),('sit',{'*UpLeg':(85,0,0),'*Leg':(90,0,0),'Spine':(20,0,0),'Head':(-20,0,0)}),('step',{'LeftUpLeg':(40,0,0),'LeftLeg':(35,0,0),'RightUpLeg':(-20,0,0),'RightLeg':(15,0,0),'RightFoot':(-20,0,0),'LeftArm':(-25,0,0),'RightArm':(30,0,0),'Head':(0,50,0)})]
world((.8,.8,.82),.5); area((-1.5,-3,2.5),(0,0,1),1.5,150); area((2,-1,1.5),(0,0,1),1.5,40)
ims=[]
for k,d in P: pose(d); camera((1.4,-4.2,1.3),(0,0,.85),75,0); render(fWORK+'/out/p_{k}.png',300,460,10); ims.append(fWORK+'/out/p_{k}.png')
pose(fist); bpy.context.view_layer.update(); h=arm.matrix_world@arm.pose.bones[M+'LeftHand'].tail; camera(h+Vector((.35,-.45,.05)),h,75,0); render(WORK+'/out/p_fist.png',400,460,16); pose({}); camera(h+Vector((.35,-.45,.05)),h,75,0); render(WORK+'/out/p_hand.png',400,460,16); ims+=[WORK+'/out/p_fist.png',WORK+'/out/p_hand.png']
from PIL import Image
im=[Image.open(i).convert('RGB') for i in ims]; W_=sum(i.width for i in im); s=Image.new('RGB',(W_,460)); x=0
for i in im: s.paste(i,(x,0)); x+=i.width
s.save(WORK+'/out/poses.png')
