"""Demo: the hoop catches one thread, pulls, tugs, lets go. usage: python3 demo_pull.py OUTDIR [start end step] """
import sys,os,time,math; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import wl,chair,ring,bpy,numpy as np
out=sys.argv[1]; a=[int(x) for x in sys.argv[2:]]; os.makedirs(out,exist_ok=True)
s=wl.reset(); s.render.fps=24; ch=chair.build(detail='std'); r=ring.build(); r.catch(ch)
wl.world('#e9ddcf',.35); wl.area((1.3,1.0,1.9),(0,.2,1),.9,42,(1,.92,.82)); wl.area((-1.4,.9,1.3),(0,.2,1),1,14,(.75,.86,1)); wl.area((.2,-1.6,1.9),(0,.2,1),.8,40,(1,.95,.9))
wl.box('floor',(8,8,.02),(0,0,-.01),wl.mat('fl','#9a7f66',.6),bev=0); wl.box('wall',(8,.05,3),(0,-2.6,1.5),wl.mat('wa','#b9a28c',.8),bev=0); wl.box('wall2',(.05,8,3),(-2.4,0,1.5),wl.mat('wb','#a9b3a0',.8),bev=0)
key={1:0,8:0,24:.085,30:.075,34:.115,38:.095,43:.135,48:.135}; d=np.array([0,-.80,.60])
for f in range(1,73):
    m=np.interp(f,list(key),list(key.values())); 
    if f<=24 and f>8: u=(f-8)/16; m=.085*(u*u*(3-2*u))
    p=d*m
    if f>49: p=d*(.135+.02*min(4,(f-49))+0*f)
    r.root.location=r.center_for(ch,p); r.root.keyframe_insert('location',frame=f)
ch.grip(1,1); ch.grip(50,0); t=time.time(); 
if len(a)>1:
    ch.bake(1,72,cache=f'demo_{a[0]}.pc2'); print('bake',time.time()-t)
wl.camera((.30,.70,1.17),(.015,.22,1.045),46,4,(0,.25,1.05)); s.render.use_motion_blur=True; s.render.motion_blur_shutter=.4
for f in (range(a[0],a[1]+1,a[2]) if len(a)>1 else []):
    s.frame_set(f); wl.render(f'{out}/f{f:04d}.png',360,640,20)
