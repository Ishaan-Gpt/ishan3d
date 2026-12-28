"""python even.py : looked-up pictures are a touch softer than drawn ones. Finds, for every picture, how much edge to add or take so that all are equally crisp -> raw/even.json"""
import json,os,sys,numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as gf,gaussian_filter1d as g1; from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); from acts import SEG
L=lambda f:np.asarray(Image.open(f'{H}/raw/{f:04d}.jpg').convert('L')).astype('f')
hf=lambda a:float(np.abs(4*a[1:-1,1:-1]-a[:-2,1:-1]-a[2:,1:-1]-a[1:-1,:-2]-a[1:-1,2:]).mean())
def m(f):
    if not os.path.exists(f'{H}/raw/{f:04d}.jpg'): return None
    a=L(f); d=a-gf(a,.8); return hf(a),hf(a+.4*d),hf(a-.4*d)
R={}
with ThreadPoolExecutor(3) as ex: M=list(ex.map(m,range(1008)))
for s,(a,b) in SEG.items():
    fs=[f for f in range(a,b+1) if M[f]]
    if len(fs)<9: continue
    v=np.array([M[f][0] for f in fs]); t=g1(v,3.)*1.05
    for f,x,y in zip(fs,v,t): u=(y-x)/(M[f][1]-x)*.4 if y>x else (x-y)/(x-M[f][2])*-.4; R[f]=round(float(np.clip(u,-.6,.8)),3)
json.dump(R,open(H+'/raw/even.json','w')); print(len(R),[R.get(f) for f in range(740,756)])
