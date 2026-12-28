"""face words -> ARKit shapes, without Blender (copied from stagehand)"""
import numpy as np
REST=dict(eyeBlink=.17,eyeSquint=.08,mouthSmile=.07,mouthPucker=.06)
import os as _o
CAP=[(a,float(b)) for a,b in(q.split('=') for q in _o.environ.get('CAP','mouthSmile_=.85,cheekSquint_=.45,mouthDimple_=.12,mouthUpperUp_=.85').split(','))]
def shapes(e,lk,lid=.13):
    """one frame of her face (take.py's words plus ARKit extras) and her gaze in degrees -> values for the ARKit face shapes"""
    v={}; g=lambda k:e.get(k,0.)
    bl=g('blink'); 
    for S in 'LR': v['eyeBlink_'+S]=lid*(1-bl)+1.0*bl; v['eyeSquint_'+S]=REST['eyeSquint']*.5+.35*g('squint'); v['mouthSmile_'+S]=REST['mouthSmile']+.62*g('smile'); v['cheekSquint_'+S]=.30*g('smile')+.5*g('cheek'); v['eyeWide_'+S]=.16*g('brow_up')*(1-bl); v['mouthDimple_'+S]=.25*g('smile'); v['browOuterUp_'+S]=.7*g('brow_up'); v['eyeLookDown_'+S]=max(0,-lk[1])/30*(1-bl); v['eyeLookUp_'+S]=max(0,lk[1])/30*(1-bl)
    v['eyeLookOut_L']=v['eyeLookIn_R']=max(0,lk[0])/40*(1-bl); v['eyeLookIn_L']=v['eyeLookOut_R']=max(0,-lk[0])/40*(1-bl); v['browInnerUp']=.7*g('brow_up')+g('brow_in'); v['mouthPucker']=REST['mouthPucker']
    for k,x in e.get('arkit',{}).items(): v[k]=v.get(k,0)+x
    for S in 'LR':      # a broad smile rounds the cheek; past these the cheek turns into a ledge that throws its own shadow
        for k,c in CAP: q=v.get(k+S,0); v[k+S]=q if q<.6*c else c*(.6+.4*np.tanh((q-.6*c)/(.4*c)))
    b=v.pop('browInnerUp',0)      # the mesh has these left and right only
    for S in 'LR': v['browInnerUp_'+S]=v.get('browInnerUp_'+S,0)+b
    if 'cheekPuff' in v: c_=v.pop('cheekPuff'); v['cheekPuff_L']=v.get('cheekPuff_L',0)+c_; v['cheekPuff_R']=v.get('cheekPuff_R',0)+c_
    return v
