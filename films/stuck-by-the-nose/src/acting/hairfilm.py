"""Her hair in the film. make: python hairfilm.py make T1b      (acts/<take>_maya_turns.npz + chair -> film/hair/<take>_maya.npz, a few minutes)
use:  import hairfilm; h=hairfilm.Hair(bpy.data.objects['maya_hair'],'motion_maya/film/hair/T1b_maya.npz'); h.frame(film_frame)     # call after posing her, before drawing each frame
Works for any number of hairs combed like hers, so a light version with every third hair moves the same way."""
import sys,os,numpy as np; H_=os.path.dirname(os.path.abspath(__file__)); F0=dict(F=247,T1=-8,T1b=75,T2=306,T3=529,T4=633,T5=880)
class Hair:
    def __init__(s,obj,f):
        from scipy.spatial import cKDTree
        c=np.load(f); s.o=obj; q=c['S'].astype('f'); s.fr=c['frames']; P=np.empty(len(obj.data.points)*3,'f'); obj.data.position_data.foreach_get('vector',P); s.X0=P.reshape(len(obj.data.curves),-1,3); M=np.array(obj.matrix_world); KK=s.X0.shape[1]; R,A=np.eye(3),np.zeros(3)
        X=s.X0 if not np.allclose(M[:3,:3],np.eye(3)*0+M[:3,:3]) else s.X0; X=X@c['HM'][:3,:3].T+c['HM'][:3,3]; F=np.c_[X[:,0],X[:,KK//2]*.6]; d,s.i=cKDTree(c['F']).query(F,4); w=1/(d+.004)**4; s.w=(w/w.sum(1,keepdims=True)).astype('f')
        for _ in range(3): q=np.concatenate([q[:,:,:1],.25*q[:,:,:-2]+.5*q[:,:,1:-1]+.25*q[:,:,2:],q[:,:,-1:]],2)
        q[1:-1]=.25*q[:-2]+.5*q[1:-1]+.25*q[2:]; s.S=q; k=q.shape[2]; t=np.linspace(0,k-1,KK); s.a=np.minimum(t.astype(int),k-2); s.f=(t-s.a)[None,:,None].astype('f'); s.R=np.linalg.inv(c['HM'][:3,:3]).T.astype('f')
    def frame(s,f):
        g=s.S[int(np.clip(f-s.fr[0],0,len(s.S)-1))]@s.R; g=g[:,s.a]*(1-s.f)+g[:,s.a+1]*s.f; D=np.zeros_like(s.X0)
        for j in range(4): D+=g[s.i[:,j]]*s.w[:,j,None,None]
        s.o.data.position_data.foreach_set('vector',(s.X0+D).ravel()); s.o.data.update_tag()
if __name__=='__main__' and sys.argv[1]=='make':
    sys.path.insert(0,H_); import stagehand,glob; tk=sys.argv[2]; W=os.environ.get('WORK',__import__('os').environ.get('NOSE','.')); t=f'{W}/acts/{tk}_maya_turns.npz'; n=len(np.load(t)['root']); M=np.zeros((n,4,4)); 
    for f in glob.glob(H_+'/../film/b*_chair.npz'):
        d=np.load(f); i=d['frames']-F0[tk]; k=(i>=0)&(i<n)
        if k.all(): M[i]=d['root']
    hands=None; hf=dict(F='bald',T2='bald').get(tk)
    if hf and os.path.exists(f'{W}/acts/{tk}_{hf}_turns.npz'):
        q=np.load(f'{W}/acts/{tk}_{hf}_turns.npz'); bn=[str(x) for x in q['bones']]; P=q['world'][...,3]; H=[];R=[]
        for S in('Left','Right'):
            for F_ in('Index','Middle','Ring','Pinky','Thumb'):
                a,b,c_=(P[:,bn.index(f'{S}Hand{F_}{i}')] for i in(1,2,3)); H+=[a,(a+b)/2,b,(b+c_)/2,c_,c_+(c_-b)*.8]; R+=[.013,.012,.011,.011,.010,.009]
            H.append((P[:,bn.index(S+'Hand')]+P[:,bn.index(S+'HandMiddle1')])/2); R.append(.024)
        hands=(np.stack(H,1),np.array(R))
    out=f'{W}/hair_{tk}.npz'; stagehand.prep(t,out,hands=hands,chair=None if tk=='T5' else M,locks=True); c=np.load(out); import bpy; os.makedirs(H_+'/../film/hair',exist_ok=True)
    np.savez_compressed(H_+f'/../film/hair/{tk}_maya.npz',S=c['S'].astype(np.float16),F=c['F'],frames=np.arange(n)+F0[tk],HM=np.array(bpy.data.objects['maya_hair'].matrix_world)); print('ok',tk)
