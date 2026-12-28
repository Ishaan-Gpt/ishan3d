"""python draw.py SEG|all OUTDIR [--mode wb|cy] [--size WxH] [--step N] [--from F] [--to F] [--part i/n] [--spp N]   Finished pictures are skipped."""
import sys,os,time
A=sys.argv; opt=lambda k,d:A[A.index('--'+k)+1] if '--'+k in A else d
seg,out=A[1],A[2]; mode=opt('mode','wb'); W,H=map(int,opt('size','216x384').split('x')); step=int(opt('step',1)); i,n=map(int,opt('part','0/1').split('/'))
sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),__import__('os').environ.get('NOSE','.')+'/world']; os.makedirs(out,exist_ok=True); os.makedirs(__import__('os').environ.get('NOSE','.')+'/cache',exist_ok=True)
import bpy,wl,act,build as BD
a,b=act.SEG[seg][1:3]; a=int(opt('from',a)); b=int(opt('to',b)); fs=[f for f in range(a,b+1) if f%step==0][i::n]; fs=[int(x) for x in opt('list','').split(',')] if '--list' in A else fs; fs=[f for f in fs if not os.path.exists(f'{out}/{f:04d}.jpg')]
if not fs: sys.exit()
wl.reset(); t=time.time(); BD.build(seg,opt('cast','rough'),save=opt('save',None)); s=bpy.context.scene; r=s.render; r.resolution_x,r.resolution_y=W,H; r.image_settings.file_format='JPEG'; r.image_settings.quality=92; print(seg,'built %.1f s'%(time.time()-t),flush=True)
if mode=='wb':
    r.engine='BLENDER_WORKBENCH'; d=s.display.shading; d.light='STUDIO'; d.color_type='MATERIAL'; d.show_cavity=True; d.cavity_type='WORLD'; d.show_shadows=False; s.display.render_aa='5'; s.view_settings.view_transform='Standard'; s.view_settings.look='None'; None
    r.use_motion_blur=False
if mode=='cy':
    import finish as FN; FN.setup(seg,int(opt('spp',24)),float(opt('blur',.5)))
    for f in fs:
        s.frame_set(f); t=time.time(); FN.shot(f'{out}/{f:04d}.jpg',W,H,f); print('FRAME',f,'%.1f s'%(time.time()-t),flush=True)
    sys.exit()
t=time.time()
for f in fs:
    s.frame_set(f); r.filepath=f'{out}/.{f:04d}_{os.getpid()}.jpg'; bpy.ops.render.render(write_still=True); os.replace(r.filepath,f'{out}/{f:04d}.jpg')
print(seg,len(fs),'frames %.2f s each'%((time.time()-t)/len(fs)),flush=True)
