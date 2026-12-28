"""Reads a CMU recording (BVH, 120 a second) into turns and places in Blender's axes, at 30 a second. Only used once, to fill moves/."""
import numpy as np
from scipy.spatial.transform import Rotation as Ro
from scipy.ndimage import gaussian_filter1d as g1
C=np.array([[1.,0,0],[0,0,-1],[0,1,0]])
def read(f):
    T=open(f).read().split(); i=0; J=[]; st=[]
    while T[i]!='MOTION':
        w=T[i]
        if w in('ROOT','JOINT'): J.append(dict(n=T[i+1],p=st[-1] if st else -1,c=[])); cur=len(J)-1; i+=2; continue
        if w=='End': J.append(dict(n=J[st[-1]]['n']+'_end',p=st[-1],c=[])); cur=len(J)-1; i+=2; continue
        if w=='{': st.append(cur); i+=1; continue
        if w=='}': st.pop(); i+=1; continue
        if w=='OFFSET': J[cur]['o']=np.array([float(x) for x in T[i+1:i+4]]); i+=4; continue
        if w=='CHANNELS': k=int(T[i+1]); J[cur]['c']=T[i+2:i+2+k]; i+=2+k; continue
        i+=1
    n=int(T[i+2]); dt=float(T[i+5]); D=np.array(T[i+6:],float).reshape(n,-1); k=0; G=np.zeros((n,len(J),3,3)); P=np.zeros((n,len(J),3)); L=G.copy()
    for a,j in enumerate(J):
        ch=j['c']; d=D[:,k:k+len(ch)]; k+=len(ch); r=[q for q in ch if 'rot' in q]; R=np.broadcast_to(np.eye(3),(n,3,3)); o=np.broadcast_to(j['o'],(n,3))
        if r: R=Ro.from_euler(''.join(q[0] for q in r).upper(),d[:,[ch.index(q) for q in r]],degrees=True).as_matrix()
        if len(ch)==6: o=o+d[:,[ch.index(q+'position') for q in 'XYZ']]
        L[:,a]=R
        if j['p']<0: G[:,a]=R; P[:,a]=o
        else: p=j['p']; G[:,a]=G[:,p]@R; P[:,a]=P[:,p]+np.einsum('nab,nb->na',G[:,p],o)
    return [j['n'] for j in J],[j['p'] for j in J],np.einsum('ab,njbc,dc->njad',C,G,C),P@C.T,np.einsum('ab,njbc,dc->njad',C,L,C),dt
