"""The chief's left hand round the pliers. chief_grip.npz: his own skeleton, where the pliers sit in his hand and how his fingers close round the handles, at two openings."""
import os,numpy as np
from mrig import *
Z=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'chief_grip.npz')); sk=Skel(Z['R0'],Z['p0'],nose=np.zeros(3),sole=0.); NM=[str(n) for n in Z['names']]; HP=sk.p0[I['handL']]
def at(op):
    k=clamp((op-Z['ops'][0])/(Z['ops'][1]-Z['ops'][0]),0,1.3); R=Z['R'][0]@expv(logv(Z['R'][0].T@Z['R'][1])*k); o=Z['o'][0]*(1-k)+Z['o'][1]*k; F=[Z['F'][0][i]@expv(logv(Z['F'][0][i].T@Z['F'][1][i])*k) for i in range(len(NM))]; return R,o,F
def real(p):
    """the acted pose on his own skeleton, as the drawn figure replays it"""
    C=conv(p); q=Pose.__new__(Pose); q.sk=sk; q.D=C@p.D@np.transpose(C,(0,2,1)); q.root=sk.p0[0]+C[0]@(p.root-p.sk.p0[0])/p.sk.k; q.keys={}; q.fk(); return q
def conv(p): return sk.R0@np.transpose(p.sk.R0,(0,2,1))   # his bones rest at slightly other angles than those of the skeleton the acting is kept on
def carried(p,op):
    """pliers as the acted hand would carry them"""
    q=real(p); R,o,_=at(op); W=q.W[I['handL']]; M=np.eye(4); M[:3,:3]=W@R; M[:3,3]=q.P[I['handL']]+W@(o-HP); return M
def hold(p,M,op):
    """his arm, hand and fingers so that they hold pliers that stand at M"""
    q=real(p); R,o,F=at(op); W=M[:3,:3]@R.T; w=M[:3,3]-W@(o-HP); e=q.P[I['farmL']]; a=q.P[I['uarmL']]; q.limb('uarmL','farmL','handL',w,e-(a+w)/2,W); q.miss=float(np.linalg.norm(q.P[I['handL']]-w))
    for n,D in zip(NM,F): q.D[I[n]]=D
    r=p.copy(); C=conv(p)
    for n in['uarmL','farmL','handL']+NM: r.D[I[n]]=C[I[n]].T@q.D[I[n]]@C[I[n]]
    r.miss=q.miss; r.fk(); return r
