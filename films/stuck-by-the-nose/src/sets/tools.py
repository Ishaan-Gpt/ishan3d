"""Hand props, one collection each, origin where the hand holds it. import tools; tools.build() makes all, or tools.pliers() etc.
  pliers, cutters (rescue cutters, 85 cm), ladder, axe, chainsaw, helmet, cap, pen, butter, belt"""
import sys,os,math,numpy as np,bpy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import wl,furn as fu
M=wl.mat; steel=lambda:M('tool_steel','#b9bbbe',.24,1,rvar=.06,mscale=60); blk=lambda:M('van_black','#17181a',.55,bump=.3,scale=700); red=lambda:M('eng_red','#b3201c',.28,coat=.9); yel=lambda:M('tool_yellow','#e8a21d',.38,bump=.15,scale=900); org=lambda:M('grip_orange','#d9571f',.5,bump=.3,scale=1500)
def start(n): C=wl.coll(n); return C,wl.empty(n,(0,0,0),C,None,.04)
def hose(name,P,r,m,C,R): return wl.tube(name,P,r,m,C,R)
def pliers(open_=.35):
    """Needle nose, 15 cm. Jaws point +Y, origin at the pivot. Each half is an empty: pliers_half_L / _R; turn them about Z (+/-), 0 = shut."""
    C,R=start('pliers'); s_=steel()
    for s in (-1,1):
        e=wl.empty('pliers_half_'+('L' if s<0 else 'R'),(0,0,0),C,R,.02); z=s*.0022
        J=[(0,-.010),(s*.0095,-.004),(s*.0098,.006),(s*.0068,.020),(s*.0032,.052),(s*.0024,.0535),(s*.0004,.0535),(s*.0004,.012),(-s*.004,.010),(-s*.009,.002),(-s*.0085,-.008)]
        if s<0: J=J[::-1]
        j=wl.prism(e.name+'_jaw',J,.0044,s_,C,e,'z',.0006,2,(0,0,z)); 
        t=wl.prism(e.name+'_tip',[(s*.0004,.012),(s*.0064,.020),(s*.0032,.052),(s*.0024,.0535),(s*.0004,.0535)][::s],.0088,s_,C,e,'z',.0008,2)
        for i in range(14): wl.box(f'{e.name}_g{i}',(.0008,.0007,.0082),(s*.0003,.024+i*.0020,0),blk(),C,e,0)
        # arm crosses to the other side, in a dipped grip
        A=[(-s*.006,-.006,z),(-s*.0125,-.022,z*.5),(-s*.0195,-.045,0),(-s*.0215,-.070,0),(-s*.0165,-.098,0)]
        wl.sweep(e.name+'_arm',wl.catmull(A[:3],8),wl.ell(.0036,.0034,16,3),(0,0,1),s_,C,e); B=wl.catmull(A[1:],10); u=np.linspace(0,1,len(B)); wl.sweep(e.name+'_grip',B,wl.ell(.0054,.0062,20,2.6),(0,0,1),org(),C,e,scale=np.stack([.80+.35*np.sin(u*np.pi*.9)+.0*u,.85+.25*np.sin(u*np.pi*.9)],1)); wl.pillow(e.name+'_end',(.0105,.0105,.0115),2.2,1,org(),C,e,tuple(B[-1]),n=16)
        e.rotation_euler.z=s*-1*math.radians(16)*open_
    wl.lathe('pliers_pin',[(0,-.0056),(.0052,-.0056),(.0058,-.005),(.0058,.005),(.0052,.0056),(.0030,.0056),(.0026,.0050),(0,.0050)],s_,C,R,36); return R
def cutters():
    """Hydraulic rescue cutters, 85 cm. Blades point +Y, origin at the rear handle. Halves cutters_blade_L/_R turn about Z."""
    C,R=start('cutters'); 
    wl.lathe('cut_body',[(0,-.02),(.052,-.02),(.060,-.01),(.062,.06),(.070,.075),(.070,.26),(.064,.28),(.058,.36),(.066,.375),(.066,.40),(0,.40)],yel(),C,R,48,axis='y'); wl.cyl('cut_ring',.073,.02,(0,.13,0),blk(),C,R,'y'); wl.cyl('cut_ring2',.073,.02,(0,.22,0),blk(),C,R,'y')
    wl.tube('cut_h1',[(-.04,-.02,0),(-.05,-.10,0),(.05,-.10,0),(.04,-.02,0)],.014,blk(),C,R); wl.tube('cut_h2',[(-.065,.18,.0),(-.10,.18,.09),(0,.18,.14),(.10,.18,.09),(.065,.18,.0)],.014,blk(),C,R); wl.lathe('cut_knob',[(0,-.045),(.036,-.045),(.040,-.04),(.040,-.022),(0,-.022)],red(),C,R,24,axis='y')
    wl.box('cut_fork',(.085,.10,.060),(0,.43,0),steel(),C,R,.012,4)
    for s in (-1,1):
        e=wl.empty('cutters_blade_'+('L' if s<0 else 'R'),(0,.47,0),C,R,.05); O=[(s*-.022,-.03),(s*.034,-.028),(s*.060,.02),(s*.074,.09),(s*.066,.165),(s*.036,.235),(s*.006,.268),(s*.004,.255),(s*.024,.205),(s*.030,.15),(s*.020,.09),(s*-.004,.045),(s*-.026,.02)]
        b=wl.prism(e.name+'_p',wl.catmull(np.array(O),5,True).tolist(),.020,steel(),C,e,'z',.004,3,(0,0,s*.0105)); e.rotation_euler.z=-s*math.radians(24)
    wl.cyl('cut_pin',.026,.062,(0,.47,0),blk(),C,R); wl.cyl('cut_pin2',.017,.070,(0,.47,0),steel(),C,R,n=6); hose('cut_hose',[(.03,-.03,-.03),(.05,-.12,-.08),(.03,-.22,-.16),(.06,-.30,-.30)],.010,blk(),C,R); return R
def ladder(L=4.):
    """4 m aluminium ladder along Y, origin at its middle, rungs along X."""
    C,R=start('ladder'); a=M('alu_dull','#c9ccd0',.34,1,rvar=.08,mscale=20)
    for s in (-1,1): wl.box(f'lad_r{s}',(.028,L,.075),(s*.21,0,0),a,C,R,.005); wl.box(f'lad_l{s}',(.006,L-.02,.045),(s*.2255,0,0),red(),C,R,.001); [wl.box(f'lad_f{s}{k}',(.045,.09,.095),(s*.21,k*(L/2-.03),0),blk(),C,R,.012) for k in (-1,1)]
    n=int(L/.29)
    for i in range(n): wl.cyl(f'lad_{i}',.016,.41,(0,-L/2+.2+i*(L-.4)/(n-1),0),a,C,R,'x',20,0)
    return R
def axe():
    """Fire axe, 90 cm, head at +Z, blade to -Y, origin at the grip."""
    C,R=start('axe'); P=[(0,0,-.18),(0,.012,-.08),(0,.0,.10),(0,-.012,.35),(0,0,.66)]; wl.sweep('axe_haft',wl.catmull(P,10),wl.ell(.012,.018,24,2.3),(0,1,0),M('ash','#d2a467',.5,mottle=.14,mscale=6,stretch=(14,14,1)),C,R); wl.pillow('axe_butt',(.030,.048,.05),3,1,M('ash','#d2a467',.5),C,R,(0,0,-.18),n=18)
    O=[(.045,.585),(.030,.668),(-.025,.672),(-.085,.690),(-.150,.730),(-.166,.66),(-.166,.60),(-.150,.525),(-.085,.570),(-.025,.588)]; h=wl.prism('axe_head',wl.catmull(np.array(O),6,True).tolist(),.032,red(),C,R,'x',.002,2)
    V=h.data.vertices
    for v in V: t=max(0,min(1,(-.03-v.co.y)/.135)); v.co.x*=1-.93*t
    e=[(-.124,.722),(-.153,.735),(-.1705,.66),(-.1705,.60),(-.153,.52),(-.124,.538),(-.132,.60),(-.132,.66)]; b=wl.prism('axe_edge',wl.catmull(np.array(e),6,True).tolist(),.0150,steel(),C,R,'x',0)
    for v in b.data.vertices: t=max(0,min(1,(-.120-v.co.y)/.050)); v.co.x*=1-.95*t
    wl.prism('axe_pick',[(.04,.590),(.155,.600),(.158,.606),(.04,.662)],.020,red(),C,R,'x',.004,2); return R
def chainsaw():
    """Bar along +Y, origin at the rear handle."""
    C,R=start('chainsaw'); wl.pillow('saw_body',(.22,.30,.19),3.6,1,yel(),C,R,(0,.20,.02)); wl.box('saw_top',(.13,.19,.05),(0,.19,.115),blk(),C,R,.02,4); wl.box('saw_side',(.03,.19,.13),(.108,.21,.01),blk(),C,R,.014,4)
    for i in range(6): wl.box(f'saw_v{i}',(.012,.012,.08),(-.110,.12+i*.028,.02),blk(),C,R,.003)
    wl.lathe('saw_pull',[(0,0),(.055,0),(.058,.008),(.03,.018),(0,.018)],blk(),C,R,32,(-.108,.19,.02),'x'); wl.tube('saw_h1',[(0,.08,.08),(0,.0,.07),(0,-.07,.04),(0,-.07,-.05),(0,.08,-.06)],.017,blk(),C,R); wl.tube('saw_h2',[(-.12,.28,-.05),(-.13,.27,.12),(0,.26,.18),(.12,.27,.12),(.12,.28,0)],.013,blk(),C,R); wl.prism('saw_guard',wl.roundrect(.19,.10,.03),.012,blk(),C,R,'y',.003,2,(0,.335,.16)); wl.cyl('saw_cap',.024,.012,(-.115,.32,-.03),org(),C,R,'x')
    O=[(.33,-.040),(.72,-.036),(.765,-.018),(.775,.004),(.765,.026),(.72,.044),(.33,.040)]; B=wl.catmull(np.array(O),6,True); wl.prism('saw_bar',B.tolist(),.0050,steel(),C,R,'x',.0008,2,(.075,0,0)); P=np.array([(.075,a,b) for a,b in B]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([P,P[:1]]),axis=0),axis=1))]; n=64
    for i in range(n):
        t=d[-1]*i/n; p=np.array([np.interp(t,d,np.r_[P[:,k],P[0,k]]) for k in range(3)]); q=np.array([np.interp((t+.004)%d[-1],d,np.r_[P[:,k],P[0,k]]) for k in range(3)]); a=math.atan2(q[2]-p[2],q[1]-p[1]); b=wl.box(f'saw_c{i}',(.008,.012,.010),tuple(p),steel() if i%3 else blk(),C,R,.002,1,rot=(a,0,0))
    return R
def helmet(col='#d8a02a',name='helmet'):
    """Firefighter helmet, origin at the middle of the head opening, front to -Y. Inside is about 19 x 23 cm."""
    C,R=start(name); m=M('helm'+col,col,.3,coat=.6); n,k=56,20; V=[];F=[]
    for i in range(k+1):
        u=i/k*math.pi/2
        for j in range(n):
            a=2*math.pi*j/n; V.append((.112*math.cos(u)**.75*math.cos(a),.137*math.cos(u)**.75*math.sin(a),.135*math.sin(u)**.95))
    F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k) for j in range(n)]; o=wl.meshobj(name+'_shell',V,F,m,C,R); q=o.modifiers.new('t','SOLIDIFY'); q.thickness=.004; q.offset=-1
    a=np.linspace(0,2*np.pi,72,endpoint=False); back=np.clip(np.sin(a),0,1); fr=np.clip(-np.sin(a),0,1); inn=np.stack([.111*np.cos(a),.136*np.sin(a),0*a+.004],1); ou=np.stack([(.140+.004*back)*np.cos(a),(.168+.050*back**2+.012*fr)*np.sin(a),-.010-.030*back**2+.004*fr],1); V=np.vstack([inn,(inn+ou)/2+[0,0,.002],ou]); F=[(r*72+j,r*72+(j+1)%72,(r+1)*72+(j+1)%72,(r+1)*72+j) for r in range(2) for j in range(72)]; b=wl.meshobj(name+'_brim',V,F,m,C,R); q=b.modifiers.new('t','SOLIDIFY'); q.thickness=.005; q.offset=0; wl.subsurf(b,1,1)
    for ang in (-50,0,50):
        t=np.linspace(-1.45,1.45,40); P=np.stack([0*t+math.sin(math.radians(ang))*.114*np.cos(np.abs(t))**.75,-.139*np.sin(t),.139*np.cos(t)**.95*math.cos(math.radians(ang))**.7],1) if ang==0 else None
        if P is not None: wl.sweep(name+'_ridge',P,wl.ell(.010,.006,14,2.4),None,m,C,R)
    wl.prism(name+'_badge',[(-.030,0),(.030,0),(.036,.035),(.030,.068),(0,.084),(-.030,.068),(-.036,.035)],.006,M('brass','#d6ad5b',.3,1),C,R,'y',.002,2,(0,-.139,.022)).rotation_euler.x=-.28; wl.text(name+'_7','7',.048,(0,-.1385,.062),(math.pi/2-.28,0,0),blk(),C,R,.0015)
    wl.sweep(name+'_band',np.stack([.1155*np.cos(a),.1405*np.sin(a),0*a+.020],1),wl.ell(.0018,.0075,10,3),None,M('reflect','#e9e6d8',.4),C,R,closed=True); return R
def cap(): 
    """Station cap, front to -Y, origin at the middle of the head opening."""
    C,R=start('cap'); m=M('cap_cloth','#2c3f38',.92,bump=.6,scale=900,sheen=.3); n,k=48,16; V=[(.098*math.cos(i/k*math.pi/2)**.6*math.cos(2*math.pi*j/n),.118*math.cos(i/k*math.pi/2)**.6*math.sin(2*math.pi*j/n),.115*math.sin(i/k*math.pi/2)**.9) for i in range(k+1) for j in range(n)]; o=wl.meshobj('cap_dome',V,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k) for j in range(n)],m,C,R); q=o.modifiers.new('t','SOLIDIFY'); q.thickness=.003; q.offset=-1
    V=[];w=24;d=8
    for i in range(d+1):
        for j in range(w+1): a=math.radians(200+140*j/w); u=i/d; r=1+u*.62*math.sin(math.pi*j/w)**.7; V.append((.097*math.cos(a)*(1+.05*u),.117*math.sin(a)*r,.008-.018*u*1-.030*u*abs(math.cos(a))**2))
    b=wl.meshobj('cap_peak',V,[(i*(w+1)+j,i*(w+1)+j+1,(i+1)*(w+1)+j+1,(i+1)*(w+1)+j) for i in range(d) for j in range(w)],m,C,R); q=b.modifiers.new('t','SOLIDIFY'); q.thickness=.004; q.offset=0
    wl.pillow('cap_btn',(.014,.014,.008),2,1,m,C,R,(0,0,.117),n=12); wl.text('cap_7','7',.045,(0,-.121,.055),(math.pi/2-.22,0,0),M('brass','#d6ad5b',.3,1),C,R,.001); return R
def pen():
    """Ballpoint, 14.5 cm along Y, tip at -Y, origin at the middle."""
    C,R=start('pen'); wl.lathe('pen_b',[(0,-.0725),(.0004,-.0725),(.0009,-.0695),(.0021,-.066),(.0046,-.052),(.0052,-.044),(.0052,.052),(.0048,.0535),(0,.0535)],M('pen_plum','#5a3f86',.22,coat=.7),C,R,40,axis='y'); wl.lathe('pen_t',[(.0003,-.0732),(.0010,-.0692),(.0024,-.0652),(.0047,-.0518)],steel(),C,R,40,axis='y'); wl.lathe('pen_r',[(.0053,-.012),(.0056,-.011),(.0056,-.007),(.0053,-.006)],steel(),C,R,40,axis='y'); wl.lathe('pen_g',[(.0052,-.047)]+[(.0052+.0007*(i%2),-.046+i*.0016) for i in range(18)]+[(.0052,-.016)],blk(),C,R,40,axis='y'); wl.lathe('pen_c',[(0,.0725),(.0024,.0725),(.0029,.0715),(.0029,.0535)],steel(),C,R,24,axis='y'); wl.prism('pen_clip',wl.roundrect(.0034,.040,.0015,cy=.030),.0010,steel(),C,R,'z',.0003,2,(0,0,.0074)); wl.box('pen_clb',(.0034,.004,.005),(0,.049,.0055),steel(),C,R,.0008); return R
def butter():
    """A stick of butter 11 x 3 x 3 cm along Y on its opened paper, origin underneath."""
    C,R=start('butter'); m=M('butter','#f3d778',.34,bump=.25,scale=140,subs=.35,coat=.25); b=wl.box('butter_stick',(.031,.108,.031),(0,0,.0170),m,C,R,.0028,4); b.data.materials[0]=m
    r=np.random.default_rng(2); n=34; X,Y=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,n)); cr=sum(r.normal()*np.sin(a*X+b_*Y+c) for a,b_,c in zip(r.uniform(-14,14,14),r.uniform(-14,14,14),r.uniform(0,6,14)))*.0007; e=np.maximum(np.abs(X)-.42,0)*.03+np.maximum(np.abs(Y)-.8,0)*.035; Z=.0012+(cr*(np.maximum(np.abs(X)-.36,0)*1.6+np.maximum(np.abs(Y)-.76,0)*3)+e); p=wl.meshobj('butter_paper',np.stack([X*.052,Y*.075,np.maximum(Z,.0006)],-1).reshape(-1,3),[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(n-1) for j in range(n-1)],M('wax_paper','#f4efe4',.35,coat=.3),C,R); q=p.modifiers.new('t','SOLIDIFY'); q.thickness=.0003; wl.subsurf(p,1,1); return R
def belt(P=None,name='belt'):
    """Seat belt webbing along a path (list of 3D points, metres) with a buckle in the middle. Default: across a lap 50 cm wide."""
    C,R=start(name); P=wl.catmull(np.array(P if P is not None else [(-.25,.10,0),(-.20,-.02,.02),(-.08,-.075,.03),(.08,-.075,.03),(.20,-.02,.02),(.25,.10,0)]),14); wl.sweep(name+'_web',P,wl.ell(.0009,.024,16,6),(0,0,1),M('webbing','#3a3740',.8,bump=.8,scale=500,stretch=(1,1,3)),C,R); i=len(P)//2; g=wl.empty(name+'_buckle',tuple(P[i]),C,R,.03); wl.box(name+'_bk',(.075,.020,.058),(0,-.006,0),blk(),C,g,.007,4); wl.box(name+'_bt',(.020,.006,.040),(.018,-.0165,0),red(),C,g,.002); wl.box(name+'_tg',(.045,.004,.046),(-.050,-.004,0),steel(),C,g,.0015); return R
ALL=dict(pliers=pliers,cutters=cutters,ladder=ladder,axe=axe,chainsaw=chainsaw,helmet=helmet,cap=cap,pen=pen,butter=butter,belt=belt)
def build(): return {k:f() for k,f in ALL.items()}
