"""b05 runs into b06 without a jump: over b05's last frames the first version of the stand-up turns into take F. Run after T1b and F were written."""
import numpy as np,os; F=os.path.dirname(os.path.abspath(__file__))+'/../perf/'
for w in('maya','chair'):
    x=dict(np.load(F+f'b05_{w}.npz')); y=np.load(F+f'b06_{w}.npz'); fx,fy=x['frames'],y['frames']; u=np.clip((fx-246)/8.,0,1); u=u*u*(3-2*u)
    for k in x:
        if k not in y.files or np.ndim(x[k])<1 or len(x[k])!=len(fx) or k=='frames': continue
        for i,f in enumerate(fx):
            if u[i]<=0: continue
            b=y[k][int(np.where(fy==f)[0][0])]; a=x[k][i]
            if k=='quat': b=b*np.where((a*b).sum(1)<0,-1,1)[:,None]; c=a*(1-u[i])+b*u[i]; x[k][i]=c/np.linalg.norm(c,axis=1,keepdims=True)
            elif k=='root': c=a*(1-u[i])+b*u[i]; U,_,V=np.linalg.svd(c[:3,:3]); c[:3,:3]=U@V; x[k][i]=c
            else: x[k][i]=a*(1-u[i])+b*u[i]
    np.savez_compressed(F+f'b05_{w}.npz',**x)
