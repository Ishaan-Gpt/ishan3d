"""lids follow the eyes (Maya): the upper lid rests a touch lower and comes down with a lowered eye (shape eyeLookDown), as on a real face.
python lids.py DIR beats...   run once after the takes are saved (a beat that has it is skipped). b06-b09 keep theirs (already drawn), so b05 runs out of it and b10 runs into it."""
import sys,numpy as np
D=sys.argv[1]
for b in sys.argv[2:]:
    f=f'{D}/{b}_maya.npz'; d=dict(np.load(f,allow_pickle=True))
    if 'lids' in d: print(b,'already'); continue
    fr=d['frames'].astype(float); w=np.clip((252-fr)/12,0,1) if b=='b05' else np.clip((fr-432)/12,0,1) if b=='b10' else 1.
    for s in 'LR': n='face_eyeLookDown_'+s; k=(.08+.032*np.clip(-d['look'][:,1],0,12))*(1-np.clip(d.get('face_eyeBlink_'+s,0*fr)*1.3-.25,0,1))*w; d[n]=np.minimum(d.get(n,0*fr)+k,.95).astype('f')
    d['lids']=1; np.savez_compressed(f,**d); print(b,'down',round(float(-d['look'][:,1].min()),1),'lid shape',round(float(d[n].min()),2),round(float(d[n].max()),2))
