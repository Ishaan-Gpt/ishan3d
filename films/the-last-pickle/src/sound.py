"""Effects and music for "The last pickle", all made from numbers. python sound.py -> audio/mix.wav, audio/fx.wav"""
import os,re,numpy as np
B=os.path.dirname(os.path.abspath(__file__))+'/'; _s=open(B+'sound_old.py').read(); _s=re.sub(r"H=os\.path.*?r=np","H=B+'audio/'; SR=48000; TOT=33.6; N=int(TOT*SR); r=np",_s,count=1)
a=_s.index("C=CUT"); b=_s.index("# ---- music"); c=_s.index("rest=["); d=_s.index("i=0\nwhile"); e=_s.index("# small room"); exec(_s[:a])
glass=lambda f=2350,d=.5:modes([f,f*1.63,f*2.41,f*3.3],d,[11,15,24,34],[1,.55,.35,.2])*.3
def knock(f=1900): return add(glass(f,.35),thud(170,.08)*.35,tick(2600,.03,120)*.5)           # a full jar set on wood or touched
def rub(d,f=820): t=T(d); return (np.sin(2*np.pi*np.cumsum(f*(1+.10*np.sin(2*np.pi*3.1*t)+.25*t/d))/SR)*.25+bp(nz(d),900,3600)*.35)*np.sin(np.pi*t/d)**1.2*(.6+.4*np.sin(2*np.pi*37*t))
def plop(f=420): t=T(.16); return np.sin(2*np.pi*np.cumsum(f*(1+1.6*t/.16))/SR)*np.exp(-t*22)*np.minimum(t/.002,1)*.7
def pop(): t=T(.14); return add(np.sin(2*np.pi*np.cumsum(260+900*np.exp(-t*60))/SR)*np.exp(-t*34)*.9,bp(nz(.05),700,4000)*env(.05,.0006,70)*.7,glass(1500,.5)*.35)
def slosh(d=.4): t=T(d); return bp(nz(d),300,1500)*np.sin(np.pi*t/d)**1.4*(.55+.45*np.sin(2*np.pi*7*t))
def pour(d): t=T(d); return (bp(nz(d),500,2100)*(.5+.5*np.sin(2*np.pi*13*t+2*np.sin(9*t)))*.5+sum(np.sin(2*np.pi*(330+60*k+90*t/d)*t+k)*.05*(.5+.5*np.sin(2*np.pi*(5+k)*t)) for k in range(3)))*np.minimum(np.minimum(t/.08,1),(d-t)/.12).clip(0)
def scratch(d): t=T(d); return bp(nz(d),2200,7000)*np.abs(np.sin(2*np.pi*5.2*t+.6*np.sin(2*np.pi*4.1*t)))**1.4*np.minimum(np.minimum(t/.03,1),(d-t)/.04).clip(0)
def crunch(d=.22): t=T(d); g=sum(np.exp(-((t-x)/.006)**2)*q for x,q in((.01,1),(.035,.8),(.06,.9),(.10,.6),(.15,.4))); return bp(nz(d),900,6500)*g+lp(nz(d),500)*g*.5
def chew(): return bp(nz(.12),500,2600)*env(.12,.02,24)
def cloth(d=.35): return bp(nz(d),400,2400)*np.sin(np.pi*T(d)/d)**1.6*.6
def fridge(a,b,g): t=T(b-a); put((np.sin(2*np.pi*98*t)+.4*np.sin(2*np.pi*196*t+1))*np.minimum(np.minimum(t/.05,1),(b-a-t)/.05).clip(0),a,g,-.3,0)
amb(0,TOT-.02,90,520,.012); fridge(0,TOT-.02,.004)
# S1: him and the jar
put(cloth(.4),.55,.05); put(slosh(.35),.75,.10,-.1); put(rub(.20,900),1.36,.10,-.1); put(rub(.20,820),1.60,.10,-.1); put(slosh(.3),1.70,.09,-.1); put(cloth(.4),2.45,.06); put(slap(.05),2.92,.10,-.1); put(knock(2300),2.93,.08,-.1); put(rub(.28,760),3.02,.13,-.1); put(rub(.26,860),3.46,.14,-.1); put(slosh(.5),3.60,.10,-.1); put(thud(120,.12),4.02,.10,.2)
# S2: three hours ago
put(whoosh(.45,240,1200,.6),4.12,.18); put(plop(360),5.02,.16,-.1); put(slosh(.5),5.05,.14,-.1); put(squish(.12),5.98,.16,-.1); put(squish(.10),6.12,.13,-.1); put(slosh(.35),6.75,.12,-.1)
for k,(x,f) in enumerate(((6.92,520),(7.38,570),(7.72,620))): put(rub(.22,f),x,.15,-.1); put(knock(1700+140*k),x+.20,.15,-.1)
# S3: the pull
put(whoosh(.4,260,1300,.6),7.92,.16); put(cloth(.3),8.55,.08,-.2); put(creak(.95,240,2.2),8.80,.13,-.2); put(rub(.9,480),8.92,.13,-.2); put(squeak(.6,640),9.22,.035,-.2); put(boing(200,.45,10,.22),9.90,.13); put(slap(.06),9.92,.14,-.1); put(slosh(.45),9.96,.13,-.1); put(tick(1200,.04,70),10.06,.07)
# S4: oil
put(whoosh(.42,230,1200,.6),10.62,.17); put(tink(2700,.35),11.02,.05,-.2); put(knock(2500),11.26,.08,-.1); put(pour(1.2),11.33,.30,-.1); put(plop(520),12.52,.10,-.1); put(tink(2500,.35),12.70,.05,-.2); put(thud(110,.16),13.45,.16,-.2); put(knock(1500),13.46,.07,-.2)
# S5: the note
put(whoosh(.42,220,1100,.6),14.62,.17); [put(step(98),14.72+i*.26,.10,.5-.1*i) for i in range(3)]; put(cloth(.3),15.35,.06,.2); put(scratch(1.08),15.95,.16,.1); put(tick(3000,.03,120),17.05,.10,.1); put(whoosh(.42,240,1100,.6),17.10,.13,.1); put(slap(.05),17.58,.07,.2)
# S6: the hammer
put(whoosh(.36,240,1200,.6),18.26,.14); put(thud(76,.25),18.72,.12,-.2); put(clang(700,.35),18.74,.05,-.2); put(whoosh(.75,150,900,.75),18.86,.24,-.2); put(clang(1150,.6),19.60,.05,-.2); put(cloth(.4),19.40,.07); put(creak(.5,210,1.4),19.62,.05,.1)
# S7: the corner
put(whoosh(.5,200,1000,.6),20.42,.10,.2); put(tink(3300,.5),22.72,.20,.05); put(knock(2900),22.72,.08,.05); put(cloth(.3),23.40,.05); put(squeak(.12,2100),25.60,.012)
# S8: he lets go
put(whoosh(.42,240,1200,.6),25.64,.15); put(plop(330),27.96,.12,-.1); put(plop(300),28.42,.20,-.1); put(knock(1300),28.62,.13,-.1); put(slosh(.4),28.45,.10,-.1); put(squish(.35),28.95,.10,-.1); put(pop(),29.60,.42,-.1); put(boing(260,.4,12,.2),29.64,.08); put(plop(700),30.02,.06,-.1); put(modes([1046,1318,1568,2093],1.1,[4,4.5,5,6],[1,.7,.6,.4]),29.78,.055)
# S9: the pickle
put(whoosh(.40,240,1200,.6),30.28,.14); put(tink(3600,.4),30.75,.06,.2); put(cloth(.3),31.4,.05,.2); put(crunch(),32.02,.36,.1); [put(chew(),32.40+i*.24,.12-.02*i,.1) for i in range(4)]
exec(_s[b:c]); rest=[(9.72,10.62),(17.05,18.40),(20.6,20.75),(23.55,26.05),(26.75,27.30),(31.75,40)]; C=dict(s21=30.4)
exec(_s[d:e].replace("C['s21']+1.5:","31.7:").replace("C['s21']+2.50","32.42")); exec(_s[e:].replace("back=(","back=1.45*("))
import soundfile as sf
try:
    import pyloudnorm as pl; x,_=sf.read(H+'mix.wav'); print('LUFS',pl.Meter(SR).integrated_loudness(x))
except ImportError: pass
