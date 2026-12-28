"""Small furniture and dressing used by the sets."""
import numpy as np, math, random, bpy, os, sys
import wl
from mathutils import Vector, Matrix, Euler
M=wl.mat
def oak(): return M('oak','#b78a5a',.42,mottle=.16,mscale=5,rvar=.05,bump=.05,scale=60,stretch=(1,14,14))
def cream(): return M('cream_plastic','#e9e1d3',.45,bump=.2,scale=1200)
def dark(): return M('dark_metal','#2a2830',.42,.3,bump=.2,scale=1400)
def marigold(): return M('marigold','#e39a25',.4)
def plum(): return M('plum','#4a3a59',.55,bump=.1,scale=500)
def grp(name,loc=(0,0,0),rz=0,c=None,parent=None):
    e=wl.empty(name,loc,c,parent,.1); e.rotation_euler.z=rz; return e
def desk(name,loc,rz,c,w=1.5,d=.75,parent=None,seed=0,dress=True,screen='#9fb7c9'):
    g=grp(name,loc,rz,c,parent); wl.prism(name+'_top',wl.roundrect(w,d,.05),.03,oak(),c,g,'z',.006,3,(0,0,.725))
    for sx in (-1,1):
        P=[(sx*(w/2-.12),-d/2+.07,.71),(sx*(w/2-.07),-d/2+.05,.35),(sx*(w/2-.04),-d/2+.03,.0)]
        wl.tube(f'{name}_l{sx}',P,.017,dark(),c,g,n=14); P2=[(x,-y,z) for x,y,z in P]; wl.tube(f'{name}_k{sx}',P2,.017,dark(),c,g,n=14)
        wl.box(f'{name}_r{sx}',(.03,d-.2,.03),(sx*(w/2-.115),0,.695),dark(),c,g,.004)
    if dress:
        r=random.Random(seed); monitor(name+'_mon',(r.uniform(-.15,.15),.16,.74),0,c,g,screen,seed)
        keyboard(name+'_kb',(0,-.14,.741),c,g); mug(name+'_mug',(.44+r.uniform(-.05,.05),-.05,.74),c,g,r.choice(['#e39a25','#e9e1d3','#7c5a8c','#b9573a']))
        papers(name+'_pap',(-.48,-.08,.741),c,g,seed); 
        if seed%2==0: lamp(name+'_lamp',(-.6,.2,.74),c,g)
        else: snake(name+'_pl',(-.6,.2,.74),c,g,.32,.055,seed)
        wl.box(name+'_mouse',(.06,.105,.028),(.30,-.14,.755),cream(),c,g,.013,4)
    return g
def monitor(name,loc,rz,c,g,screen,seed=0):
    e=grp(name,loc,rz,c,g); wl.prism(name+'_body',wl.roundrect(.56,.335,.014),.022,dark(),c,e,'y',.004,3,(0,0,.32))
    m=M('screen_'+str(seed%4),'#1b2230',.25); s=wl.box(name+'_scr',(.54,.002,.31),(0,-.0115,.322),m,c,e,0)
    # a plain made-up spreadsheet: rows of soft bars
    r=random.Random(seed+5); V=[];F=[]; cols=[M('scr_a','#dfe6ee',.4,emit=.9),M('scr_b','#e39a25',.4,emit=.9),M('scr_c','#8d79a8',.4,emit=.9)]
    bg=wl.box(name+'_bg',(.534,.001,.302),(0,-.013,.322),M('scr_bg',screen,.4,emit=.55),c,e,0)
    for k in range(3):
        V=[];F=[]
        for i in range(9):
            for j in range(5):
                if r.random()<(.62 if k==0 else .12):
                    x=-.24+j*.1; z=.20+i*.027; w=r.uniform(.03,.085); n=len(V); V+=[(x,-.0142-k*.0002,z),(x+w,-.0142-k*.0002,z),(x+w,-.0142-k*.0002,z+.011),(x,-.0142-k*.0002,z+.011)]; F.append((n,n+1,n+2,n+3))
        if V: wl.meshobj(f'{name}_t{k}',V,F,cols[k],c,e,False)
    wl.sweep(name+'_neck',[(0,.035,.02),(0,.045,.15),(0,.018,.30)],wl.ell(.028,.008,16,3),(0,1,0),dark(),c,e); wl.pillow(name+'_foot',(.24,.17,.016),4,1,dark(),c,e,(0,.03,.008),n=20)
def keyboard(name,loc,c,g):
    e=grp(name,loc,0,c,g); wl.prism(name+'_b',wl.roundrect(.40,.135,.012),.012,cream(),c,e,'z',.003,2,(0,0,.006)); V=[];F=[]
    for r_ in range(5):
        for k in range(15):
            if r_==4 and 4<=k<=9:
                if k>4: continue
                w=.026*6-.004
            else: w=.021
            x=-.192+k*.0258; y=.048-r_*.0245; n=len(V); q=.002
            V+=[(x,y-.02,.012),(x+w,y-.02,.012),(x+w,y,.012),(x,y,.012),(x+q,y-.02+q,.0175),(x+w-q,y-.02+q,.0175),(x+w-q,y-q,.0175),(x+q,y-q,.0175)]
            F+=[(n+4,n+5,n+6,n+7),(n,n+1,n+5,n+4),(n+1,n+2,n+6,n+5),(n+2,n+3,n+7,n+6),(n+3,n,n+4,n+7)]
    wl.meshobj(name+'_k',V,F,M('keys','#cbbfae',.55),c,e,False)
def mug(name,loc,c,g,col):
    m=M('mug'+col,col,.18,coat=.5); e=grp(name,loc,random.Random(name).uniform(0,6),c,g)
    wl.lathe(name+'_b',[(0,.004),(.030,.0),(.036,.004),(.039,.03),(.040,.092),(.0385,.094),(.0365,.092),(.0355,.03),(.032,.010),(0,.009)],m,c,e,40)
    wl.tube(name+'_h',[(.037,0,.076),(.062,0,.078),(.068,0,.050),(.055,0,.024),(.036,0,.022)],.0048,m,c,e,n=12)
    wl.cyl(name+'_c',.0362,.002,(0,0,.076),M('coffee','#2b170d',.08),c,e,bev=0)
def papers(name,loc,c,g,seed=0):
    r=random.Random(seed); e=grp(name,loc,r.uniform(-.2,.2),c,g)
    for i in range(5):
        b=wl.box(f'{name}{i}',(.21,.297,.0012),(r.uniform(-.012,.012),r.uniform(-.012,.012),.0008+i*.0014),M('paper','#f2ede2',.8),c,e,0); b.rotation_euler.z=r.uniform(-.08,.08)
    V=[];F=[]
    for i in range(13):
        w=r.uniform(.08,.16); z=.0085; y=.115-i*.0175; n=len(V); V+=[(-.08,y,z),(-.08+w,y,z),(-.08+w,y+.004,z),(-.08,y+.004,z)]; F.append((n,n+1,n+2,n+3))
    wl.meshobj(name+'_ink',V,F,M('ink','#77716a',.8),c,e,False); wl.cyl(name+'_pen',.0042,.14,(.05,-.02,.0125),plum(),c,e,'y',12)
def lamp(name,loc,c,g):
    e=grp(name,loc,.5,c,g); m=marigold(); wl.lathe(name+'_b',[(0,0),(.075,0),(.078,.006),(.07,.014),(.012,.018),(0,.018)],m,c,e)
    wl.tube(name+'_a',[(0,0,.015),(0,.02,.2),(.0,-.02,.36),(0,-.10,.40)],.006,m,c,e,n=12); wl.lathe(name+'_s',[(.012,.06),(.03,.055),(.062,.0),(.0595,0),(.028,.05),(.010,.055)],m,c,e,loc=(0,-.115,.345))
    wl.pillow(name+'_bulb',(.045,.045,.05),2,1,M('bulb','#ffdca8',.5,emit=6),c,e,(0,-.115,.355),n=14)
def leafmesh(L,W,droop,curl,fold,n=9,k=6,lobes=0):
    u=np.linspace(0,1,n+1); v=np.linspace(-1,1,k+1); wd=W/2*np.sin(np.pi*np.clip(u,0,1)**.8)**.75*(1+lobes*.12*np.sin(u*18)); wd[0]=.003; wd[-1]=.0005
    ang=droop*u; dx=np.cos(np.cumsum(ang)/n*2)*L/n; dz=np.sin(-np.cumsum(ang)/n*2)*L/n; x=np.r_[0,np.cumsum(dx[1:])]; z=np.r_[0,np.cumsum(dz[1:])]
    V=[(x[i],wd[i]*v[j],z[i]+fold*wd[i]*abs(v[j])+curl*wd[i]*math.sin(u[i]*9+j)*.12) for i in range(n+1) for j in range(k+1)]
    F=[(i*(k+1)+j,(i+1)*(k+1)+j,(i+1)*(k+1)+j+1,i*(k+1)+j+1) for i in range(n) for j in range(k)]; return np.array(V),F
def leafmat(col='#5d8a48'):
    m=bpy.data.materials.get('leaf'+col)
    if m: return m
    m=M('leaf'+col,col,.38,mottle=.22,mscale=14); return m
def pot(name,r,h,c,e,col='#b9573a'):
    wl.lathe(name,[(0,0),(r*.72,0),(r*.76,.01),(r,h*.94),(r,h),(r*.9,h),(r*.88,h*.88),(0,h*.88)],M('pot'+col,col,.7,bump=.3,scale=300,mottle=.06),c,e); return h*.88
def ficus(name,loc,c,parent=None,h=1.5,seed=1,potc='#b9573a'):
    r=random.Random(seed); e=grp(name,loc,0,c,parent); z0=pot(name+'_pot',.17,.30,c,e,potc); V=[];F=[]
    wl.cyl(name+'_soil',.148,.01,(0,0,z0),M('soil','#2c1d13',.95),c,e,bev=0); n0=0
    for s in range(3):
        a=s*2.1+r.random(); P=np.array([(math.cos(a)*.03,math.sin(a)*.03,z0),(math.cos(a)*.07,math.sin(a)*.07,z0+(h-z0)*.4),(math.cos(a)*(.12+.05*s),math.sin(a)*(.12+.05*s),z0+(h-z0)*(.75+.12*s))]); Q=wl.catmull(P,12)
        wl.tube(f'{name}_st{s}',P,.010,M('bark','#6a4f37',.85),c,e,n=10)
        for i in range(17):
            t=.28+.72*i/16; p=Q[min(len(Q)-1,int(t*(len(Q)-1)))]; L=r.uniform(.20,.31)*(1.05-.35*t); v,f=leafmesh(L,L*.58,r.uniform(.35,.9),1,.18,lobes=1)
            R=(Matrix.Rotation(i*2.399+s,3,'Z')@Matrix.Rotation(-r.uniform(.25,.75)*(1 if t<.9 else 1.6),3,'Y')); v=np.array([R@Vector(q) for q in v])+p
            V.append(v); F+=[tuple(x+n0 for x in q) for q in f]; n0+=len(v)
    wl.meshobj(name+'_leaves',np.vstack(V),F,leafmat(),c,e); return e
def snake(name,loc,c,parent=None,h=.7,rad=.12,seed=1,potc='#e9e1d3'):
    r=random.Random(seed); e=grp(name,loc,0,c,parent); z0=pot(name+'_pot',rad,rad*1.7,c,e,potc); V=[];F=[];n0=0
    for i in range(13):
        a=r.uniform(0,6.28); rr=rad*.6*r.random()**.5; L=(h-z0)*r.uniform(.6,1); W=rad*.42; n=8; b=r.uniform(-.25,.25)
        for k in range(n+1):
            u=k/n; w=W*(1-u**3)*(.75+.5*u*(1-u))+.001
            for s in (-1,0,1): V.append((rr*math.cos(a)+s*w*math.cos(a*2.3)+b*u*u*L*math.cos(a),rr*math.sin(a)+s*w*math.sin(a*2.3)+b*u*u*L*math.sin(a)+(.12*w if s==0 else 0),z0+u*L))
        F+=[(n0+k*3+s,n0+k*3+s+1,n0+k*3+s+4,n0+k*3+s+3) for k in range(n) for s in range(2)]; n0+=3*(n+1)
    wl.meshobj(name+'_leaves',V,F,leafmat('#7d9c66'),c,e); return e
def shelf(name,loc,rz,c,w=1.6,h=1.9,d=.32,rows=5,parent=None,seed=3):
    r=random.Random(seed); g=grp(name,loc,rz,c,parent); t=.025
    for sx in (-1,0,1): wl.box(f'{name}_s{sx}',(t,d,h),(sx*(w/2-t/2),0,h/2),oak(),c,g,.003,2,None)
    for i in range(rows+1): wl.box(f'{name}_h{i}',(w,d,t),(0,0,.04+(h-.06)*i/rows),oak(),c,g,.003,2)
    wl.box(name+'_back',(w-.02,.008,h-.02),(0,d/2-.006,h/2),plum(),c,g,0); pal=['#e39a25','#b9573a','#7c5a8c','#e9e1d3','#3f4f63','#8a9a6b','#cbbfae','#2a2830']; Vd={k:([],[]) for k in pal}
    for i in range(rows):
        for side in (-1,1):
            x=-w/2+.04 if side<0 else .03; end=(-.03 if side<0 else w/2-.04); z=.04+(h-.06)*i/rows+t/2; mode=r.random()
            if mode<.62:
                stop=x+(end-x)*r.uniform(.55,1)
                while x<stop-.05:
                    bw=r.uniform(.018,.05); bh=r.uniform(.19,.285); bd=r.uniform(.17,.24); k=r.choice(pal); V,F=Vd[k]; n=len(V); y=-d/2+.03+r.uniform(0,.02)
                    V+=[(x+a*bw,y+b*bd,z+q*bh) for q in (0,1) for a,b in ((0,0),(1,0),(1,1),(0,1))]; F+=[(n,n+3,n+2,n+1),(n+4,n+5,n+6,n+7),(n,n+1,n+5,n+4),(n+1,n+2,n+6,n+5),(n+2,n+3,n+7,n+6),(n+3,n,n+4,n+7)]; x+=bw+.0015
            elif mode<.8: snake(f'{name}_p{i}{side}',((x+end)/2,0,z),c,g,.25,.055,seed+i)
            else: wl.box(f'{name}_bx{i}{side}',(.32,.24,.2),((x+end)/2,0,z+.1),M('boxfile','#cbbfae',.8),c,g,.006)
    for k,(V,F) in Vd.items():
        if V: b=wl.meshobj(f'{name}_bk{k}',V,F,M('book'+k,k,.6),c,g,False); wl.bevel(b,.0015,1)
    return g
def pendant(name,loc,c,parent=None,r=.24,drop=.75,col='#e39a25'):
    e=grp(name,loc,0,c,parent); wl.cyl(name+'_cord',.004,drop,(0,0,-drop/2),dark(),c,e,n=10,bev=0)
    P=[(.02,.0),(.05,-.004),(r*.7,-.055),(r*.95,-.13),(r,-.18),(r*.985,-.18),(r*.93,-.13),(r*.68,-.06),(.04,-.012),(.02,-.01)]
    wl.lathe(name+'_sh',[(a,b-drop) for a,b in P],M('pend'+col,col,.42),c,e,64); wl.pillow(name+'_bulb',(.11,.11,.11),2,1,M('bulb','#ffdca8',.5,emit=6),c,e,(0,0,-drop-.11),n=18); return e
def window(name,loc,rz,c,w=2.,h=1.7,parent=None,panes=2,frame=None):
    g=grp(name,loc,rz,c,parent); m=frame or dark(); t=.05
    for z in (0,h): wl.box(f'{name}_h{z}',(w+t,.08,t),(0,0,z),m,c,g,.006)
    for i in range(panes+1): wl.box(f'{name}_v{i}',(t if i in (0,panes) else .035,.08,h),(-w/2+w*i/panes,0,h/2),m,c,g,.006)
    wl.box(name+'_sill',(w+.16,.22,.03),(0,-.08,-.035),oak(),c,g,.005); return g
