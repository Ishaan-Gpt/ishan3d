"""python steady.py [F ...] : hair and cloth grain differ a little between drawn and looked-up pictures. Every picture is averaged with its two neighbours along the exact motion where they agree,
then every small area is brought to the same crispness as the same area in the pictures round it.  raw/ -> steady/"""
import sys,os,numpy as np,cv2; from PIL import Image; from acts import SEG; from concurrent.futures import ThreadPoolExecutor
cv2.setNumThreads(1); H=os.path.dirname(os.path.abspath(__file__)); O=H+'/steady'; os.makedirs(O,exist_ok=True); W,Hh=720,1280; X,Y=np.meshgrid(np.arange(W,dtype='f'),np.arange(Hh,dtype='f'))
rd=lambda f:np.asarray(Image.open(f'{H}/raw/{f:04d}.jpg').convert('RGB')).astype('f'); mv=lambda f:cv2.resize(np.load(f'{H}/raw/mv/{f:04d}.npy').astype('f'),(W,Hh),interpolation=cv2.INTER_LINEAR)
def hf(a): g=a.mean(-1); d=np.abs(g-cv2.GaussianBlur(g,(0,0),1.)); return cv2.GaussianBlur(cv2.resize(d,(W//4,Hh//4),interpolation=cv2.INTER_AREA),(0,0),4.)
def one(f):
    a0,b0=next(v for v in SEG.values() if v[0]<=f<=v[1]); a=rd(f); m=mv(f); la=cv2.GaussianBlur(a,(0,0),1.6); S=a*1.; w0=np.ones((Hh,W,1),'f'); T=[hf(a)]
    for g,s in((f-1,-1),(f+1,1)):
        if not a0<=g<=b0: continue
        k=cv2.remap(rd(g),X+m[...,0]*s,Y+m[...,1]*s,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); d=np.abs(cv2.GaussianBlur(k,(0,0),1.6)-la).max(-1); w=np.exp(-(cv2.GaussianBlur(d,(0,0),1.)/7.)**2); w[(X+m[...,0]*s<0)|(X+m[...,0]*s>W-1)|(Y+m[...,1]*s<0)|(Y+m[...,1]*s>Hh-1)]=0; w=w[...,None]*.9; S+=k*w; w0+=w; T.append(hf(k))
    return S/w0,np.mean(T,0)
def crisp(f,r,t):
    d=r-cv2.GaussianBlur(r,(0,0),1.); k=np.clip(t/(hf(r)+.15),.8,1.9)-1; k=cv2.resize(k,(W,Hh),interpolation=cv2.INTER_LINEAR)[...,None]; return r+d*k
if __name__=='__main__':
    F=[int(x) for x in sys.argv[1:]] or [f for f in range(1008) if os.path.exists(f'{H}/raw/{f:04d}.jpg')]
    def go(f): r,t=one(f); Image.fromarray((crisp(f,r,t).clip(0,255)+.5).astype('u1')).save(f'{O}/{f:04d}.jpg','JPEG',quality=97,subsampling=0)
    with ThreadPoolExecutor(3) as ex: list(ex.map(go,F))
