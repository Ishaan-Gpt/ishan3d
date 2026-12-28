"""python odd.py : looks through all finished pictures for places that are rougher than in the pictures before and after (a slip of the look-up) and prints them"""
import numpy as np,os,sys; from PIL import Image; from acts import SEG
from concurrent.futures import ThreadPoolExecutor
def t(f):
    p=f'{os.path.dirname(os.path.abspath(__file__))}/{os.environ.get("RAW","raw")}/{f:04d}.jpg'
    if not os.path.exists(p): return None
    a=np.asarray(Image.open(p).convert('L')).astype('f'); h=np.zeros_like(a); h[1:-1,1:-1]=np.abs(4*a[1:-1,1:-1]-a[:-2,1:-1]-a[2:,1:-1]-a[1:-1,:-2]-a[1:-1,2:]); return h.reshape(32,40,18,40).mean((1,3))
with ThreadPoolExecutor(2) as ex: T=list(ex.map(t,range(1008)))
from scipy.ndimage import maximum_filter as mx; R=[]
for s,(a,b) in SEG.items():
    for f in range(a+1,b):
        if T[f] is None or T[f-1] is None or T[f+1] is None: continue
        m=np.maximum(mx(T[f-1],3),mx(T[f+1],3)); e=T[f]-m; k=np.unravel_index(e.argmax(),e.shape); R.append((round(float(e.max()),1),f,k[1]*40,k[0]*40,round(float(T[f][k]),1)))
R.sort(reverse=True); print(R[:40])
