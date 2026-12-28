"""Effects and music for the new cut, all made from numbers. python sound3.py -> film/audio/mix3.wav, fx3.wav. The voice keeps its old timing."""
import os,sys,re,numpy as np
_s=open(os.path.dirname(os.path.abspath(__file__))+'/sound_old.py').read()
_s=re.sub(r"H=os\.path.*?r=np","H=os.path.dirname(os.path.abspath(__file__))+'/../audio/'; SR=48000; TOT=32.72; N=int(TOT*SR); r=np",_s,count=1)
a=_s.index("C=CUT"); b=_s.index("# ---- music"); c=_s.index("rest=["); d=_s.index("i=0\nwhile"); e=_s.index("# small room")
exec(_s[:a])
def pull(t0,t1,g=1,pan=0):
    """the net and the chair take the strain, then let go"""
    n=t1-t0; put(creak(n,230,2.),t0,.17*g,pan); put(squeak(n*.8,640),t0+.05,.05*g,pan); put(roll(n+.12,1.6),t0,.07*g,pan); put(boing(190,.45,10,.25),t1,.17*g,pan); put(tick(1100,.05,60),t1,.10*g,pan)
amb(0,17.95,90,420,.010); amb(17.9,20.9,120,1400,.014); amb(20.9,29.6,150,1500,.012); amb(29.6,TOT-.02,90,420,.010)
# b01 b02: she shuffles the chair along
put(roll(1.25,1.0)*np.linspace(1,.5,int(1.25*SR)),0,.10,.1); [put(step(98),.10+i*.30,.10,.15*(-1)**i) for i in range(4)]; put(squeak(.2,1350),.42,.035,.1); put(squeak(.18,1500),1.02,.035,.1); put(tick(1300,.05,70),1.25,.09); put(creak(.35,210,1.),1.22,.07)
put(whoosh(.36,260,1200,.7),1.24,.14); put(tink(3900,.6),1.56,.13); put(creak(.4,240,1.2),2.05,.045); put(tink(5200,.25),2.40,.05)
# b03 b04 b05: the pen, the hole, the turn
put(whoosh(.5,160,800,.4),2.74,.17,-.1); put(creak(.7,190,1.2),3.0,.06); put(whoosh(.55,200,900,.6),3.62,.09,-.2); put(tick(2600,.03,110),4.44,.12,-.2); put(bp(nz(.24),900,4200)*np.sin(np.pi*T(.24)/.24)**.6,4.56,.06,-.2); put(whoosh(.45,220,1100,.6),4.72,.13)
put(tink(4600,.4),5.45,.09); put(creak(.34,900,1.2),5.66,.05); put(tick(3600,.05,70),6.09,.26); put(tink(3500,.8),6.10,.22); put(boing(320,.3,17,.12),6.12,.06); put(thud(110,.2),6.09,.12)
put(creak(.62,300,2.),7.20,.12,-.1); put(boing(230,.4,12,.2),7.80,.09); put(tick(1400,.05,60),8.00,.24); put(thud(95,.2),8.00,.22); put(tink(3300,.5),8.02,.09)
# b06 to b09
put(creak(.5,200,1.8),8.52,.16); put(tink(3700,.5),8.62,.12); put(whoosh(.4,200,900,.7),8.60,.13); put(boing(240,.4,12,.2),9.02,.14); put(tick(2000,.05,60),9.02,.14)
put(creak(.16,300,2.),9.06,.09); put(boing(300,.25,14,.12),9.16,.06); put(creak(.16,320,2.),9.33,.09); put(boing(310,.25,14,.12),9.45,.06)
put(whoosh(.62,160,900,.6),9.50,.20,.2); put(creak(.42,190,2.2),9.62,.15); put(tick(1500,.04,90),9.80,.08); put(roll(.35,1.2),9.80,.06); put(thud(70,.2),10.20,.20); put(tick(1300,.05,70),10.21,.10); put(roll(.25,1.6),10.22,.05)
put(whoosh(.5,220,1500,.55),10.22,.24,-.3); [put(step(108),9.72+i*.21,.13,-.8+.15*i) for i in range(4)]; [put(step(92),10.5+i*.21,.10,.6-.08*i) for i in range(6)]
put(whoosh(.34,260,1300,.7),11.08,.14,-.2); put(slap(.09),11.39,.26,-.2); put(creak(.12,420,1.),11.44,.05); put(slap(.08),11.80,.12,-.3)
put(whoosh(.42,220,1100,.5),12.05,.22); put(slap(.09),12.41,.22,.05); put(slap(.08),12.45,.15,.15); put(creak(.5,210,2.),12.52,.13)
put(whoosh(.5,150,700,.6),13.02,.13,.3); put(creak(.66,230,2.3),13.10,.17); put(squeak(.5,620),13.22,.04); put(boing(200,.4,10,.2),13.78,.11); put(whoosh(.4,300,1200,.7),13.88,.16); put(tink(3700,.5),14.22,.10)
# b10 b11: butter, then toast
put(whoosh(.36,220,1100,.6),14.40,.14,.3); put(whoosh(.3,300,1300,.6),14.74,.07,.4); [put(squish(.10),14.98+i*.098,.24,.08*(-1)**i) for i in range(6)]; put(tink(2600,.4),15.56,.05); put(whoosh(.5,160,900,.5),15.60,.15); put(creak(.4,230,1.5),16.05,.09); put(boing(230,.3,12,.12),16.42,.05); put(whoosh(.4,240,1000,.6),16.50,.10,.2); [put(sniff(),16.98+i*.13,.15,.35) for i in range(3)]; put(creak(.3,210,1.4),17.50,.05)
# b12 to b14: into the van
put(whoosh(.42,180,1300,.6),17.72,.22,0,.05); put(roll(.85,1.4),17.90,.17,0,.05); put(step(80),18.12,.20,-.2,.05); put(clang(640,.18),18.12,.05); put(step(78),18.62,.20,.2,.05); put(clang(600,.18),18.62,.05); put(creak(.4,200,1.6),18.30,.08)
put(bp(nz(.42),1200,5200)*np.sin(np.pi*T(.42)/.42)**.5,18.52,.05,-.2); put(tick(2300,.05,80),18.98,.32,-.1); put(tick(3100,.05,80),19.02,.28,-.1)
put(whoosh(.3,150,700,.8),19.22,.14); put(thud(52,.35),19.49,.55); put(clang(420,.22),19.49,.16); put(thud(56,.3),19.58,.34)
t=T(.55); put((np.sin(2*np.pi*46*t)+.5*np.sin(2*np.pi*92*t+1)+lp(nz(.55),160)*.6)*np.minimum(np.minimum(t/.06,1),(.55-t)/.10).clip(0),19.55,.11,0,0)
put(clang(500,.25),20.05,.18); put(thud(60,.3),20.05,.28); put(squeak(.3,480),20.08,.06); [put(step(100),20.25+i*.22,.07,.3*(-1)**i) for i in range(4)]
# b15 to b20: the fire station
put(whoosh(.7,140,900,.5),21.24,.24); put(whoosh(.35,220,900,.6),21.98,.10,-.3); t=T(1.0); put(np.sign(np.sin(2*np.pi*np.cumsum(62+34*np.exp(-((t-.35)/.12)**2)+34*np.exp(-((t-.78)/.12)**2))/SR))*np.minimum(np.minimum(t/.08,1),(1-t)/.1).clip(0),22.22,.020,-.3); put(clang(1150,.5),22.72,.20,-.3); put(clang(1220,.6),23.05,.34,-.2)
put(whoosh(.4,240,1200,.6),22.86,.12); [put(step(94),22.74+i*.33,.08,.55-.05*i) for i in range(5)]; put(clang(820,.5),23.05,.05,.5); put(clang(760,.5),23.72,.06,.4); put(whoosh(.5,160,700,.5),23.40,.10,.3); put(tick(900,.05,60),24.36,.07,.4)
[put(step(84),23.76+i*.32,.09,.5-.05*i) for i in range(4)]; put(whoosh(.35,300,1100,.7),24.40,.10,.3); put(thud(80,.2),25.30,.08,-.4); put(whoosh(.3,320,1200,.6),25.36,.07); put(tink(3000,.5),25.52,.10)
put(whoosh(.34,280,1300,.7),25.88,.11); put(tick(3300,.05,60),26.20,.32); put(tick(3500,.05,60),26.50,.32); put(whoosh(.4,240,1500,.7),26.56,.13)
put(creak(.2,1100,1.),27.02,.06); put(tick(4200,.06,45),27.25,.5); put(tink(4700,1.),27.26,.32); put(boing(230,.8,10,.4),27.45,.30); put(whoosh(.45,300,2000,.4),27.46,.20); put(roll(.7,1.5),27.60,.11,-.2); put(creak(.5,210,1.3),28.05,.05)
[put(bp(nz(.05),700,2500)*env(.05,.01,30),28.62+i*.12,.09) for i in range(4)]; put(modes([1046,1318,1568,2093],1.1,[4,4.5,5,6],[1,.7,.6,.4]),29.12,.06)
# b21: standing now
put(whoosh(.4,260,1300,.6),29.46,.16); kt=[29.62+x for x in np.cumsum(r.uniform(.05,.12,21))]; [put(key_(),x,.24,.1) for x in kt if x<31.55]; put(roll(1.75,1.0)*np.linspace(.35,1,int(1.75*SR)),29.98,.17,.5); [put(squeak(.2,1250+50*i),30.35+i*.42,.045,.5) for i in range(3)]; put(tick(1300,.05,70),31.75,.10,.4); put(thud(120,.15),31.75,.08,.4); put(slap(.07),32.26,.10)
exec(_s[b:c]); rest=[(8.02,8.55),(9.66,10.18),(16.55,17.35),(26.68,27.40),(31.60,32.24)]; C=dict(s21=29.6)
exec(_s[d:e]); _t=_s[e:].replace("'fx.wav'","'fx3.wav'").replace("'mix.wav'","'mix3.wav'"); exec(_t)
