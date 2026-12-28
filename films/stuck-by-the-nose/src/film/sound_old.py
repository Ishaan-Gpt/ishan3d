"""All effects and music made from numbers (nothing sampled). python sound.py -> audio/mix.wav (48 kHz stereo) and audio/fx.wav (no voice)"""
import numpy as np, json, os, soundfile as sf, re
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
H=os.path.dirname(os.path.abspath(__file__))+'/../audio/'; SR=48000; CUT=eval(re.search(r'CUT=(dict\(.*?\))',open(H+'../src/shots.py').read()).group(1)); TOT=CUT['end']+.02; N=int(TOT*SR); r=np.random.default_rng(5)
def T(d): return np.arange(int(d*SR))/SR
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def nz(d): return r.normal(size=int(d*SR))
def env(d,a=.002,k=8.): t=T(d); return np.minimum(t/a,1)*np.exp(-t*k)
def modes(fs,d,ks,amps): t=T(d); return sum(a*np.sin(2*np.pi*f*t+r.uniform(0,6))*np.exp(-t*k) for f,k,a in zip(fs,ks,amps))
fx=np.zeros((N+SR*2,2)); mus=np.zeros((N+SR*2,2)); wet=np.zeros((N+SR*2,2))
def put(x,t,g=1,pan=0,rev=.12,bus=None):
    x=np.asarray(x,float); i=int(t*SR); 
    if i<0 or i>=N: return
    x=x[:N+SR-i]*g; a=(pan+1)*np.pi/4; s=np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2; (fx if bus is None else bus)[i:i+len(x)]+=s; wet[i:i+len(x)]+=s*rev
tick=lambda f=3200,d=.05,k=90: bp(nz(d),f*.6,min(f*1.6,22000))*env(d,.0005,k)
def tink(f=4100,d=.7): return modes([f,f*1.51,f*2.32,f*2.9],d,[9,14,20,30],[1,.6,.35,.2])*.25
def clang(f=620,d=.6): return add(modes([f,f*1.47,f*2.09,f*2.76,f*4.1,f*5.3],d,[7,9,12,15,22,30],[1,.8,.7,.5,.4,.3])*.2,tick(2600,.05,60)*.5)
def add(*xs): L=max(map(len,xs)); return sum(np.r_[x,np.zeros(L-len(x))] for x in xs)
def thud(f=70,d=.3): t=T(d); return np.sin(2*np.pi*(f*t+f*.5*(1-np.exp(-t*30))/30*6))*np.exp(-t*13)+lp(nz(d),500)*np.exp(-t*40)*.7
def slap(d=.12): return bp(nz(d),500,3200)*env(d,.0008,45)+lp(nz(d),300)*env(d,.001,30)
def whoosh(d,f0=300,f1=1800,peak=.55): t=T(d); n=nz(d); e=np.where(t<d*peak,(t/(d*peak))**2,((d-t)/(d*(1-peak)))**1.6); c=10; o=np.zeros_like(n); m=np.linspace(0,1,c)
def whoosh(d,f0=300,f1=1800,peak=.55):
    t=T(d); n=nz(d); u=t/d; e=np.where(u<peak,(u/peak)**2,((1-u)/(1-peak))**1.6); w=np.exp(-((u-peak)/.35)**2); return (bp(n,f0*.6,f0*1.8)*(1-w)+bp(n,f1*.5,f1*1.7)*w)*e
def boing(f=170,d=.6,wob=11,dep=.35): t=T(d); p=2*np.pi*np.cumsum(f*(1+dep*np.exp(-t*4)*np.sin(2*np.pi*wob*t)+.5*np.exp(-t*9)))/SR; return (np.sin(p)+.4*np.sin(2*p)+.2*np.sin(3.01*p))*np.exp(-t*6)*np.minimum(t/.003,1)*.5
def creak(d,f=260,up=1.6): t=T(d); ph=np.cumsum((18+30*t/d*up+6*np.sin(t*21)))/SR; pul=(np.diff(np.floor(ph),prepend=0)>0).astype(float)*r.uniform(.6,1,len(t)); return fftconvolve(pul,modes([f,f*1.7,f*2.6,f*4.3],.05,[60,70,90,120],[1,.8,.6,.4]))[:len(t)]*np.sin(np.pi*np.clip(t/d,0,1))**.5
def roll(d,sp=1.): t=T(d); n=nz(d); bump=np.sin(2*np.pi*np.cumsum(9*sp*(1+.1*np.sin(t*3)))/SR)**8; return (bp(n,120,900)*.6+bp(n,1500,4200)*.25*(.3+bump))*np.minimum(np.minimum(t/.06,1),(d-t)/.09).clip(0)
def squeak(d=.25,f=1500): t=T(d); return np.sin(2*np.pi*np.cumsum(f*(1+.12*np.sin(np.pi*t/d)))/SR)*np.sin(np.pi*t/d)**2*(1+.3*np.sin(2*np.pi*70*t))*.3
def squish(d=.16): t=T(d); return bp(nz(d),350,2600)*np.sin(np.pi*t/d)**1.5*(.5+.5*np.sin(2*np.pi*(28+60*t/d)*t))
def sniff(d=.13): t=T(d); return bp(nz(d),1600,6500)*np.sin(np.pi*(t/d)**.7)**1.5
def step(f=110): return add(thud(f,.12)*.6,tick(1500,.04,80)*.5)
def key_(): return add(tick(r.uniform(1800,3000),.03,140)*.7,thud(180,.04)*.25)
def amb(a,b,lo,hi,g): d=b-a; x=bp(nz(d),lo,hi); t=T(d); put(x*np.minimum(np.minimum(t/.05,1),(d-t)/.05).clip(0),a,g,-.4,0); put(bp(nz(d),lo,hi)*np.minimum(np.minimum(t/.05,1),(d-t)/.05).clip(0),a,g,.4,0)
C=CUT
# places
amb(0,C['s12'],90,420,.010); amb(C['s12'],C['s13'],120,1400,.018); amb(C['s14'],C['s21'],150,1500,.012); amb(C['s21'],C['end'],90,420,.010)
# s01..s03
put(roll(1.9,1.2),0,.10,.1); [put(step(95),.12+i*.22,.10,.2) for i in range(8)]; put(squeak(.2,1350),.55,.05,.1); put(squeak(.2,1500),1.25,.05,.1); put(tink(3900),C['s02']+.28,.16); put(whoosh(.35,300,1400),C['s03']-.18,.14,.0); put(creak(.7,210,1.),C['s03']+.35,.10,.1); put(tink(5200,.25),C['s03']+1.42,.10)
# s04 s05
put(whoosh(.9,200,700,.8),C['s04']+.1,.07); put(tink(4600,.5),C['s04']+1.36,.16,.1); put(creak(.75,900,1.2),C['s05']+.08,.05,.1); k=C['s05']+1.10; put(tick(3600,.05,70),k,.34); put(tink(3500,.9),k,.30); put(thud(120,.2),k,.25); put(boing(320,.35,17,.12),k+.02,.10)
# s06
put(creak(1.2,300,2.2),C['s06']+.15,.16,-.1); put(boing(150,.7,8,.3),C['s06']+1.28,.24); put(tick(1400,.06,50),C['s06']+.55,.14); put(roll(.4,2.2),C['s06']+1.35,.07)
# s07-s09
k=C['s07']; put(whoosh(.28,300,1500,.8),k,.16,-.4); put(slap(),k+.29,.42,-.3); put(creak(.95,240,1.8),k+.45,.16,-.2); put(roll(.9,1.),k+.4,.07,-.3)
k=C['s08']; put(slap(),k+.20,.42); put(slap(.1),k+.225,.30,.2); put(squeak(.3,700),k+.4,.09)
k=C['s09']; put(creak(.6,260,1.6),k,.17); put(boing(210,.4,9,.2),k+.63,.13); put(tick(900,.05,60),k+.95,.10)
# s10 s11
k=C['s10']; put(squish(.10),k+.20,.45,.2); [put(squish(.13),k+.30+i*.156,.34,.15*(-1)**i) for i in range(5)]
k=C['s11']; put(tink(2600,.5),k+.02,.07); [put(sniff(),k+1.0+i*.119,.20,.35) for i in range(4)]; put(tick(1200,.04,70),k+1.78,.09,.3)
# s12 s13
k=C['s12']; put(roll(1.03,2.3),k,.28,0,.05); [put(step(105),k+.02+i*.155,.20,(-1)**i*.2,.05) for i in range(7)]; [put(clang(900,.12),k+.1+i*.29,.05) for i in range(3)]
k=C['s13']; t=T(1.1); put((np.sin(2*np.pi*46*t)+.5*np.sin(2*np.pi*92*t+1)+lp(nz(1.1),160)*.6)*np.minimum(np.minimum(t/.03,1),(1.1-t)/.05).clip(0),k,.12,0,0); put(clang(520,.25),k-.02,.28); put(thud(60,.3),k-.02,.4); put(tick(2300,.05,80),k+.18,.34,.1); put(tick(3100,.05,80),k+.22,.30,.1); put(thud(52,.35),k+.53,.65); put(clang(760,.3),k+.56,.14); put(creak(.3,340,1),k+.62,.12)
# station
k=C['s14']; put(squeak(.35,480),k-.1,.10); put(roll(1.3,1.),k,.10,.3); 
k=C['s15']; put(whoosh(.5,150,800,.8),k+.12,.20,.4); t=T(.5); put(np.sign(np.sin(2*np.pi*np.cumsum(70+60*t)/SR))*np.minimum(t/.05,1)*(t<.42),k+.45,.030,.3); put(clang(1150,.6),k+.99,.42,.2); put(clang(1220,.6),k+1.29,.42,.2)
k=C['s16']; put(whoosh(.85,160,700,.5),k+.2,.42,0); put(clang(820,.8),k+.05,.14,.4); put(clang(760,.5),k+.97,.14,.4); put(slap(.1),k+.48,.22,-.5)
k=C['s17']; put(whoosh(.35,300,1100,.7),k+.38,.10); put(tink(3000,.6),k+.80,.13); put(tick(3300,.05,60),k+1.01,.40); put(tick(3500,.05,60),k+1.23,.40)
k=C['s18']; put(creak(.22,1100,1.),k+.33,.07); put(tick(4200,.06,45),k+.54,.5); put(tink(4700,1.),k+.55,.34); 
k=C['s19']; put(boing(230,.8,10,.4),k+.08,.34); put(whoosh(.4,300,2000,.4),k+.08,.22); put(roll(.85,1.7),k+.1,.16,-.2)
k=C['s20']; [put(bp(nz(.05),700,2500)*env(.05,.01,30),k+.05+i*.10,.12) for i in range(6)]; put(modes([1046,1318,1568,2093],1.1,[4,4.5,5,6],[1,.7,.6,.4]),k+.62,.07)
# last joke
k=C['s21']; kt=[k+.04+x for x in np.cumsum(r.uniform(.05,.115,18))]; [put(key_(),x,.26,.1) for x in kt if x<k+1.52]; put(roll(1.45,1.1)*np.linspace(1,.35,int(1.45*SR)),k+.05,.24,-.6); [put(squeak(.22,1250+60*i),k+.25+i*.36,.075,-.5) for i in range(4)]; put(squeak(.3,1050),k+1.42,.09,-.35)
# ---- music: plucked bass and muted marimba, sneaking about in C minor, stepping aside for the jokes
def pluck(f,d=.5,b=.5):
    n=int(SR/f); x=lp(r.uniform(-1,1,n),3500*b+800); L=int(d*SR); y=np.zeros(L); y[:n]=x
    from scipy.signal import lfilter
    a=np.zeros(n+2); a[0]=1; a[n]=-.496; a[n+1]=-.496; return lfilter([1],a,np.r_[x,np.zeros(L-n)])*np.minimum(np.arange(L)[::-1]/800,1)*.5
def mar(f,d=.35): t=T(d); return (np.sin(2*np.pi*f*t)*np.exp(-t*11)+.35*np.sin(2*np.pi*3.93*f*t)*np.exp(-t*32)+.12*np.sin(2*np.pi*9.2*f*t)*np.exp(-t*60))*np.minimum(t/.002,1)
m=lambda n:440*2**((n-69)/12); BPM=126; q=60/BPM; e8=q/2; bass=[36,None,43,None,36,None,42,43,34,None,41,None,34,None,40,41]; mel=[None,60,None,63,None,60,66,67,None,58,None,62,None,58,64,65]
rest=[(C['s09']+.62,C['s10']),(C['s11']+.95,C['s11']+1.6),(C['s17'],C['s17']+.95),(C['s18'],C['s19']+.05),(C['s21']+1.5,C['s21']+2.45)]
i=0
while i*e8<TOT-.7:
    t=i*e8; k=i%16
    if not any(a-.02<=t<b for a,b in rest) and t<C['s21']+1.5:
        if bass[k]: put(pluck(m(bass[k]),.45),t,.20,-.1,.05,mus)
        if mel[k]: put(mar(m(mel[k]+(12 if (i//32)%2 and k in(6,7,14,15) else 0))),t,.055,.3,.15,mus)
        if k%2: put(hp(nz(.03),6000)*env(.03,.001,120),t,.018,.35,.02,mus)
    i+=1
for a,n in((C['s21']+2.50,48),(C['s21']+2.50+e8*.9,43),(C['s21']+2.50+e8*1.9,36)): put(pluck(m(n),.7),a,.26,0,.1,mus)
put(mar(m(72),.6),C['s21']+2.50+e8*1.9,.06,0,.2,mus)
# small room
L=int(.5*SR); ir=np.stack([bp(r.normal(size=L),250,5000)*np.exp(-np.arange(L)/SR*11) for _ in range(2)],1); ir/=np.sqrt((ir**2).sum(0)); wetr=np.stack([fftconvolve(wet[:,c],ir[:,c])[:len(wet)] for c in(0,1)],1)*.5
v,s0=sf.read(H+'narration.wav'); v=resample_poly(v,2,1)[:N]; v=np.r_[v,np.zeros(N-len(v))]; v=hp(v,75); 
e=np.sqrt(lp(v**2,8,1).clip(0)); g=(np.maximum(e,1e-4)/.12)**-.35; v=v*np.clip(g,.6,1.7); v=v/np.abs(v).max()*.80
duck=1-.45*np.clip(lp((e>.02).astype(float),4,1),0,1); back=(fx[:N]*np.clip(duck+.18,0,1)[:,None]+mus[:N]*.9*duck[:,None]+wetr[:N]*duck[:,None])
sf.write(H+'fx.wav',back.astype('f'),SR); mix=back+v[:,None]; mix=np.tanh(mix*1.15)/np.tanh(1.15); mix*=.93/np.abs(mix).max(); mix[-2400:]*=np.linspace(1,0,2400)[:,None]; sf.write(H+'mix.wav',mix,SR,subtype='PCM_16')
rm=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9); print('voice rms',rm(v),'fx',rm(fx[:N]),'music',rm(mus[:N]*.9),'back under voice',rm(back))
