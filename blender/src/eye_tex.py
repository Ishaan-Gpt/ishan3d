"""iris and white of the eye, painted from settings"""
import numpy as np, sys; from where import WORK,SRC; from skin import vnoise,sm; from people import PEOPLE; import imageio.v3 as iio
w=1024
def go(n):
    p=PEOPLE[n]; y,x=np.mgrid[0:w,0:w]/(w-1)*2-1; r=np.hypot(x,y).astype(np.float32); a=np.arctan2(y,x).astype(np.float32); sd=p['seed']
    c,s=np.cos(a),np.sin(a); wob=vnoise(np.stack([c*1.2,s*1.2,r*2.5],-1),2.,sd,2)*.10; A=lambda f,k,rr:vnoise(np.stack([np.cos(a+wob)*f,np.sin(a+wob)*f,r*rr],-1),1.,sd+k,3,.6)
    fib=.5+.5*A(26,1,2.2); fib2=.5+.5*A(60,2,3.); pup=.36+.012*vnoise(np.stack([c,s,0*r],-1),3,sd+5,2); col_r=.56+.035*vnoise(np.stack([c*2,s*2,0*r],-1),2.5,sd+6,2)   # pupil, collarette
    c1,c2=np.array(p['iris']),np.array(p['iris2']); inner=np.exp(-((r-col_r+.06)/.12)**2); t=np.clip(.15+.9*inner+.35*(fib-.5)*2,0,1)[...,None]; col=c1*(1-t)+c2*t
    col=col*(.45+.85*fib+.45*(fib2-.3))[...,None]; cry=np.clip(vnoise(np.stack([c*5,s*5,r*4],-1),1.6,sd+7,2)-.25,0,1)*sm(r,.5,.6)*sm(r,.95,.8); col*=(1-.75*cry)[...,None]
    col*=(1-.80*sm(r,.80,1.0))[...,None]; col*=(1-.35*np.exp(-((r-pup)/.045)**2))[...,None]; col*=sm(r,pup-.012,pup+.018)[...,None]*1.0
    white=np.array([.80,.70,.635])*(1+.03*vnoise(np.stack([x,y,0*x],-1),6,sd+8,2))[...,None]
    sg=lambda c:(np.clip(np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-6,1)**(1/2.4)-.055),0,1)*255).astype(np.uint8)
    iio.imwrite(f'{WORK}/mh/iris_{n}.png',sg(col))
    # white, in angle/height around the eye axis: u angle, v distance from iris; thin vessels thinning toward the iris
    V,U=np.mgrid[0:512,0:2048].astype(np.float32); th=U/2048*2*np.pi; d=V/511; P=np.stack([np.cos(th)*2.2,np.sin(th)*2.2,d*1.1],-1); q=P+.12*np.stack([vnoise(P,3,sd+k,3) for k in(20,21,22)],-1)
    ves=np.zeros_like(d)
    for k,(f,wd,am) in enumerate(((3.2,.030,.75),(6.5,.040,.40))): nz=vnoise(q,f,sd+30+k,2); ves+=am*np.exp(-(nz/wd)**2)*sm(vnoise(P,2.,sd+40+k,2),-.1,.5)
    side=.35+.65*np.abs(np.cos(th))**2; ves*=sm(d,.12,.75)*side; col=np.array([.72,.615,.56])*(1-.18*sm(d,.25,1.)*side)[...,None]; col=col*(1-np.clip(ves,0,.85)[...,None]*np.array([.18,.62,.62])); col[...,1:]*=(1-.10*sm(d,.35,1)*side)[...,None]
    iio.imwrite(f'{WORK}/mh/white_{n}.png',sg(col))
for n in (sys.argv[1:] or PEOPLE): go(n)
