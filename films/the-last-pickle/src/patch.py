"""python patch.py RAW --seg S9 : after the old lady's clothes were mended: draws only the places that changed (collar, side of the jumper) into the finished pictures"""
import sys,os,time; H=os.path.dirname(os.path.abspath(__file__)); src=open(H+'/make.py').read(); exec(src[:src.index("if '--boxtest'")])
import bpy; from mathutils import Vector
o=bpy.data.objects['bell_jumper']; V=np.empty(len(o.data.vertices)*3,'f'); o.data.vertices.foreach_get('co',V); vi=int(np.linalg.norm(V.reshape(-1,3)-np.array([.085,-.078,1.055]),axis=1).argmin()); done=f'{out}/patched_{seg}.txt'; D_=set(open(done).read().split()) if os.path.exists(done) else set()
for f in range(a0,b0+1):
    if str(f) in D_: continue
    t=time.time(); B.frame(f); bpy.context.view_layer.update(); cam=bpy.context.scene.camera; dg=bpy.context.evaluated_depsgraph_get(); ev=o.evaluated_get(dg); me=ev.to_mesh(); p2=ev.matrix_world@me.vertices[vi].co; ev.to_mesh_clear(); p1=bpy.data.objects['bell_brooch'].matrix_world.translation.copy(); r=rd(f).copy(); fp=cam.data.lens/36*Hh; n=0
    for P,h,w_ in((p1,(.026,.050),.034),(p2,(.066,.066),.066)):
        q=cam.matrix_world.inverted()@P; z=-q.z; x=W/2+q.x/z*fp; y=Hh/2-q.y/z*fp; b=[int(max(x-w_/z*fp,0)),int(max(y-h[0]/z*fp,0)),int(min(x+w_/z*fp,W)),int(min(y+h[1]/z*fp,Hh))]
        if z<.05 or b[2]-b[0]<16 or b[3]-b[1]<16: continue
        k=draw(f,b); hh,ww=k.shape[:2]; yy,xx=np.mgrid[0:hh,0:ww]; m=np.minimum(np.minimum(xx+.5 if b[0]>0 else 99,ww-.5-xx if b[2]<W else 99),np.minimum(yy+.5 if b[1]>0 else 99,hh-.5-yy if b[3]<Hh else 99)); e=8. if P is p1 else .34*min(hh,ww); m=np.clip(m/e,0,1); m=(m*m*(3-2*m))[...,None]; r[b[1]:b[3],b[0]:b[2]]=r[b[1]:b[3],b[0]:b[2]]*(1-m)+k*m; n+=1
    wr(f,r); pic.clear(); open(done,'a').write(f'{f}\n'); say('PATCH',f,'%.1f'%(time.time()-t),n)
