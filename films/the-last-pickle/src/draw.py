"""python draw.py OUTDIR --list a,b,c | --from A --to B [--step N] [--size 720x1280] [--spp 6] [--mode old|new] [--who dev,rosa]  Finished pictures are skipped."""
import sys,os,time; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/world']
A=sys.argv; opt=lambda k,d:A[A.index('--'+k)+1] if '--'+k in A else d
import bpy,numpy as np,build as B,wl,mouth,lib
from acts import SEG
from draw_who import WHO
out=A[1]; W,Hh=map(int,opt('size','720x1280').split('x')); mode=opt('mode','new'); spp=int(opt('spp',10 if mode=='old' else 6)); os.makedirs(out,exist_ok=True)
fs=[int(x) for x in opt('list','').split(',')] if '--list' in A else list(range(int(opt('from',0)),int(opt('to',1007))+1,int(opt('step',1))))
fs=[f for f in fs if not os.path.exists(f'{out}/{f:04d}.jpg')]
if not fs: sys.exit()
who=sorted({w for f in fs for k,(a,b) in SEG.items() if a<=f<=b for w in WHO[k]}); t0=time.time(); s=B.setup(who,kind=dict(x.split(':') for x in opt('kind','').split(',') if x))
def finish():
    c=s.cycles; r=s.render; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.05 if mode=='old' else float(opt('thr',.05)); c.adaptive_min_samples=0 if mode=='old' else int(opt('min',3)); c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='ACCURATE' if mode=='old' else opt('pre','ACCURATE'); c.use_light_tree=False; s.cycles_curves.shape='RIBBONS'; r.use_persistent_data=True
    c.max_bounces,c.diffuse_bounces,c.glossy_bounces,c.transmission_bounces=(8,2,6,6) if mode=='old' else (4,1,2,2); c.transparent_max_bounces=16; c.sample_clamp_indirect=3; c.sample_clamp_direct=6; c.caustics_reflective=c.caustics_refractive=False
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - High Contrast'; s.view_settings.exposure=.06
    for n in who:
        try: mouth.fix(n,objs=list(bpy.data.collections[n].all_objects))
        except Exception as e: print('mouth',n,e)
        o=bpy.data.objects.get(n+'_lashes'); q=o.modifiers.new('thick','DISPLACE') if o else None
        if q: q.strength=.00004; q.mid_level=0
    for o in bpy.data.objects:
        if o.name.endswith('_body'):
            for m in o.modifiers:
                if m.type=='SUBSURF': m.render_levels=2 if mode=='old' else int(opt('sub',2))
finish()
if mode=='new' and '--nostore' not in A: import store; store.use(s)
print('built %.1f s'%(time.time()-t0),flush=True)
def grade(a,f,w,h):
    from scipy.ndimage import gaussian_filter as gf
    k=4; q=np.clip(a-.74,0,1)[::k,::k]; b=np.stack([gf(q[...,i],w/55/k) for i in range(3)],-1).repeat(k,0).repeat(k,1)[:h,:w]; b=np.stack([gf(b[...,i],2) for i in range(3)],-1); a=a+b*.42; g=a.mean(-1,keepdims=True); a=g+(a-g)*1.05
    y,x=np.mgrid[-1:1:h*1j,-1:1:w*1j]; a=a*(1-.13*np.clip(x*x*.5+y*y*.8,0,1))[...,None]; return a
def shot(f):
    from PIL import Image; s.cycles.seed=f; p=f'{out}/{f:04d}_{os.getpid()}.png'; lib.render_strands(p,W,Hh,s.cycles.samples,keep=.04,strand=float(opt('strand',.3))); a=np.asarray(Image.open(p).convert('RGB')).astype('f')/255; os.remove(p); a=grade(a,f,W,Hh); q=f'{out}/{f:04d}.part'; Image.fromarray((a.clip(0,1)*255).astype('u1')).save(q,'JPEG',quality=96,subsampling=0); os.replace(q,f'{out}/{f:04d}.jpg')
if __name__=='__main__':
    for f in fs: t=time.time(); B.frame(f); t1=time.time(); shot(f); print('FRAME',f,'%.1f s (pose %.1f)'%(time.time()-t,t1-t),flush=True)
