"""python move.py NAME MOVE OUT.mp4 W H samples step [start end] [level]   a finished person does a recorded move (blender/moves), feet planted, joints inside human ranges.
The person's .blend must exist (make.py build). Pictures go to HM_WORK/out/move_NAME_MOVE/, finished ones are kept, so it can be stopped and taken up again."""
import sys,os,json,subprocess,shutil; from where import WORK,SRC; from lib import *; import numpy as np, stage, posing, skel; from people import PEOPLE
n,mv,out,w,h,spp,step=sys.argv[1:8]; a,b=(float(sys.argv[8]),float(sys.argv[9])) if len(sys.argv)>9 else (0,None); lv=sys.argv[10] if len(sys.argv)>10 else 'fast'; step=int(step)
sys.path.insert(0,os.path.join(os.path.dirname(SRC),'moves')); f=f'{WORK}/out/{n}{"" if lv=="full" else "_"+lv}.blend'; sk=f'{WORK}/rig/{n}_skel.json'; skel.main(f,sk,n)
import moves; j=json.load(open(WORK+'/mh/bodies.json')).get(PEOPLE[n].get('body','maya'),{}); B=moves.Body(sk,age=j.get('age',30),sex='m' if j.get('sex',0)>.5 else 'f'); T=B.do(mv,start=a,end=b); Z=T.film(n)
fw=(Z[n+'|G'][:,list(Z[n+'|bones']).index('Hips')]@np.array([0,-1.,0])).mean(0); th=np.arctan2(fw[0],-fw[1]); th=0. if abs(th)<.9 or np.hypot(fw[0],fw[1])<.3 else th; c_,s_=np.cos(-th),np.sin(-th); R_=np.array([[c_,-s_,0],[s_,c_,0],[0,0,1.]])      # recorded facing away: turned to the camera, the move itself unchanged
Z[n+'|G']=R_@Z[n+'|G']; Z[n+'|P']=Z[n+'|P']@R_.T; T.root=T.root@R_.T; Z[n+'|root']=T.root.astype('f')
s=reset(); s.view_settings.look='AgX - Medium High Contrast'; p=posing.load(f,n); Q,l,hp=posing.quats(p,Z,n); d=f'{WORK}/out/move_{n}_{mv}'; os.makedirs(d,exist_ok=True)
for o in p['O']:
    if o.type=='CURVES': o.pass_index=7
mid=T.root.mean(0); H_=float(max(v.co.z for v in p['body'].data.vertices)); wide=float(np.ptp(T.root[:,:2],axis=0).max()); stage.room((float(mid[0]),float(mid[1])-.05,H_*.92),False); D=3.7*H_/1.65+wide*.8; camera((float(mid[0])+.32*D,float(mid[1])-.95*D,1.15),(float(mid[0]),float(mid[1]),H_*.50),62,0)
F=list(range(0,T.n,step)); print(mv,T.n,'pictures at 30 a second, drawing',len(F))
for k,i in enumerate(F):
    q=f'{d}/{k:04d}.png'
    if os.path.exists(q): continue
    posing.pose(p,Q,l,hp,i); render(q,int(w),int(h),int(spp))
if shutil.which('ffmpeg'): subprocess.run(['ffmpeg','-v','error','-y','-r',str(30/step),'-i',d+'/%04d.png','-pix_fmt','yuv420p','-crf','18',out],check=True); print('film',out)
