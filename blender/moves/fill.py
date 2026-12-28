"""recordings -> moves/NAME.npz. Add a line to list.json, then, in this folder: CMU=path/to/cmu-mocap/data python fill.py NAME"""
import json,os,sys,numpy as np; from bvhin import *; from act import nrm,frame,gs
SRC=os.environ.get('CMU','cmu-mocap/data')+'/'      # a copy of github.com/una-dinosauria/cmu-mocap; os.makedirs('moves',exist_ok=True)
CMU=dict(source='CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (BVH conversion by Bruce Hahne, cgspeed)',kind='recorded from a real person',licence='Free for all uses. May be put in products that are sold. The recordings themselves may not be resold, even converted.',credit='The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.')
def go(name,cid,a,b,what,floor=None):
    N,par,G,P,L,dt=read(f'{SRC}{int(cid.split("_")[0]):03d}/{cid}.bvh'); I={n:i for i,n in enumerate(N)}; G0=G[0]; P0=P[0]; G,P=G[1:],P[1:]; k=max(1,int(round(1/30/dt)))
    leg=np.linalg.norm(P0[I['LeftLeg']]-P0[I['LeftUpLeg']])+np.linalg.norm(P0[I['LeftFoot']]-P0[I['LeftLeg']])
    q=Ro.from_matrix(G.reshape(-1,3,3)).as_quat().reshape(len(G),-1,4); s=np.sign((q[1:]*q[:-1]).sum(-1)); s[s==0]=1; q[1:]*=np.cumprod(s,0)[...,None]; q=g1(q,k*.45,axis=0,mode='nearest')[::k]; q/=np.linalg.norm(q,axis=-1,keepdims=True); G=Ro.from_quat(q.reshape(-1,4)).as_matrix().reshape(len(q),-1,3,3); P=g1(P,k*.45,axis=0,mode='nearest')[::k]; a_,b_=int(a*30),(None if b is None else int(b*30)); G,P=G[a_:b_],P[a_:b_]; n=len(G); D=G@np.swapaxes(G0,1,2); F={}
    for t,s_ in dict(Hips='Hips',Spine='LowerBack',Spine1='Spine',Spine2='Spine1',Neck='Neck',Head='Head').items(): F[t]=D[:,I[s_]]
    for S,g in(('Left',1),('Right',-1)):
        h=np.array([-.12,-.5*g,-.86*g]); d=lambda x,y:P0[I[S+y]]-P0[I[S+x]]
        F[S+'Arm']=D[:,I[S+'Arm']]@frame(d('Arm','ForeArm')[None],h[None])[0]; F[S+'ForeArm']=D[:,I[S+'ForeArm']]@frame(d('ForeArm','Hand')[None],h[None])[0]; F[S+'Hand']=D[:,I[S+'Hand']]@frame(d('Hand','HandIndex1')[None],np.array([[0,0,-1.]]))[0]
        x=np.array([[1.,0,0]]); F[S+'UpLeg']=D[:,I[S+'UpLeg']]@frame(d('UpLeg','Leg')[None],x)[0]; F[S+'Leg']=D[:,I[S+'Leg']]@frame(d('Leg','Foot')[None],x)[0]; f=d('Foot','ToeBase')*[1,1,0]; F[S+'Foot']=D[:,I[S+'Foot']]@frame(f[None],np.array([[0,0,1.]]))[0]
    ah=P0[I['LeftFoot'],2]-P0[I['LeftToeBase'],2]; hip=(P[:,I['LeftUpLeg']]+P[:,I['RightUpLeg']])/2; ball={k_:P[:,I[S+'ToeBase']] for k_,S in(('L','Left'),('R','Right'))}; ank={k_:P[:,I[S+'Foot']] for k_,S in(('L','Left'),('R','Right'))}
    fl=np.percentile(np.minimum(ball['L'][:,2],ball['R'][:,2]),12) if floor is None else floor; cm=leg/82.   # his leg taken as 82 cm
    fa=np.percentile(np.minimum(ank['L'][:,2],ank['R'][:,2]),12); hip=hip-[0,0,fa]; on={}
    for k_ in 'LR': v=np.linalg.norm(np.gradient(gs(ball[k_],.7),axis=0),axis=1)*30/cm; z=(ball[k_][:,2]-fl)/cm; o=(v<28)&(z<5.5); o=np.convolve(o,np.ones(3),'same')>=2; e=np.flatnonzero(np.diff(np.r_[0,o.astype(int),0])).reshape(-1,2); [o.__setitem__(slice(i,j),False) for i,j in e if j-i<4]; on[k_]=o; ball[k_]=ball[k_]-[0,0,fl]
    B=list(F); np.savez_compressed(f'moves/{name}.npz',bones=np.array(B),quat=np.stack([Ro.from_matrix(F[b_]).as_quat() for b_ in B],1).astype('f'),hip=(hip/leg).astype('f'),ballL=(ball['L']/leg).astype('f'),ballR=(ball['R']/leg).astype('f'),onL=on['L'],onR=on['R'],wristL=(P[:,I['LeftHand']]/leg).astype('f'),wristR=(P[:,I['RightHand']]/leg).astype('f'),info=json.dumps(dict(name=name,what=what,seconds=round(n/30,2),leg=float(leg),recording=cid,**CMU)))
    print(name,cid,n/30,'planted',on['L'].mean().round(2),on['R'].mean().round(2)); return n
if __name__=='__main__':
    L=json.load(open('list.json'))
    for x in L:
        if len(sys.argv)<2 or x[0] in sys.argv[1:]: go(*x)
