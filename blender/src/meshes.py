"""The two meshes the pictures are laid out on, in one frame: Blender axes (person's left = +x, back = +y, up = +z), metres.
data/body_uv.npz: faces and picture coordinates of the MakeHuman body (CC0). data/ict_neutral.npz: the neutral head of ICT-FaceKit (MIT)."""
import numpy as np; from where import WORK
_c={}
def mh_uv():
    if 'b' not in _c: z=np.load(WORK+'/mh/body_uv.npz'); _c['b']=(z['vt'],z['fv'].astype(int),z['ft'].astype(int))
    return _c['b']
def ict():
    if 'i' not in _c: z=np.load(WORK+'/mh/ict_neutral.npz'); li=lambda a:[[x for x in r if x>=0] for r in a.tolist()]; _c['i']=(z['v'],li(z['f']),z['vt'],li(z['ft']))
    v,f,vt,ft=_c['i']; return np.stack([v[:,0],-v[:,2],v[:,1]],1)*.01,f,vt,ft   # cm -> m
