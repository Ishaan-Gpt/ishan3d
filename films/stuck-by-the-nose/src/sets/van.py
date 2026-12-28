"""Plain cargo van, own design. Origin on the ground under the rear bumper, nose towards +Y, load floor z .60.
  import van; v=van.build(); v.doors(1.0)  # 0 shut .. 1 open (each door is an empty: van_door_L / van_door_R)"""
import sys,os,math,numpy as np,bpy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import wl,furn as fu
M=wl.mat; LEN=4.95; ZB=.40; ZF=.60
def prof(y):
    """half section at y: roof height, half width, corner radius, bottom z"""
    k=[0,.05,3.35,3.75,4.15,4.35,4.75,4.90,4.95]
    h=np.interp(y,k,[2.33,2.36,2.36,2.24,1.74,1.32,1.14,1.02,.92]); w=np.interp(y,k,[.985,1.,1.,.99,.97,.96,.93,.87,.80]); r=np.interp(y,k,[.17,.17,.17,.18,.18,.16,.14,.12,.10]); return h,w,r
def section(y,n1=26,n2=9,n3=14):
    h,w,r=prof(y); top=lambda z:w-.075*max(0,(z-1.05))/1.2*(1 if h>1.5 else .6); P=[]
    for i in range(n1+1): z=ZB+(h-r-ZB)*i/n1; P.append((top(z)-.03*max(0,(.62-z)/.22)**2,z))
    x0=P[-1][0]
    for i in range(1,n2+1): a=math.pi/2*i/n2; P.append((x0-r+r*math.cos(a),h-r+r*math.sin(a)))
    for i in range(1,n3+1): u=i/n3; P.append(((x0-r)*(1-u),h+.022*math.sin(u*math.pi/2)))
    return P
def sidex(y,z):
    S=section(y); return np.interp(z,[p[1] for p in S[:27]],[p[0] for p in S[:27]])
class Van: pass
def build(name='van',col='#efe4cf',stripe='#c9552f'):
    v=Van(); C=v.coll=wl.coll(name); R=v.root=wl.empty(name,(0,0,0),C,size=.5)
    paint=M('van_paint',col,.32,coat=.8,bump=0); st=M('van_stripe',stripe,.32,coat=.8); blk=M('van_black','#17181a',.55,bump=.3,scale=700); rub=M('van_rubber','#0e0e0f',.75); trim=M('van_trim','#8f8a86',.8,bump=.3,scale=300); alu=M('chair_alu','#c4c7cb',.3,1)
    glass=bpy.data.materials.get('van_glass')
    if not glass:
        glass=M('van_glass','#20262a',.04,spec=.6,alpha=.42); 
    seatm=M('van_seat','#4b4550',.9,bump=.6,scale=700,sheen=.3)
    # ---- shell
    ys=sorted(set(np.round(np.r_[np.linspace(0,.1,4),np.linspace(.1,3.35,60),np.linspace(3.35,4.35,24),np.linspace(4.35,LEN,14)],4))); secs=[section(y) for y in ys]; n=len(secs[0]); full=2*n-1
    V=[]; 
    for y,S in zip(ys,secs): V+=[(-x,y,z) for x,z in S]+[(x,y,z) for x,z in S[-2::-1]]
    F=[];mi=[]
    side=lambda j:min(j,full-2-j)
    for i in range(len(ys)-1):
        for j in range(full-1):
            y=(ys[i]+ys[i+1])/2; k=side(j); z=(secs[i][k][1]+secs[min(i,len(secs)-1)][min(k+1,n-1)][1])/2; m=0
            if 1.27<z<1.93 and k<26:
                if 3.02<y<3.72 : m=1            # cab door glass
                if .55<y<1.55 or 1.68<y<2.72: m=1  # side glass
            if k>=22 and 3.78<y<4.33 and z>1.36: m=1   # windscreen
            if m==0 and .92<z<1.10 and y<3.36: m=2
            F.append((i*full+j,(i+1)*full+j,(i+1)*full+j+1,i*full+j+1)); mi.append(m)
    F.append(tuple((len(ys)-1)*full+j for j in range(full))); mi.append(0)
    body=v.body=wl.meshobj(name+'_body',V,F,paint,C,R); wl.fix_normals(body); body.data.materials.append(glass); body.data.materials.append(st); body.data.materials.append(trim)
    body.data.polygons.foreach_set('material_index',np.array(mi,'i')); wl.autosmooth(body,38)
    so=body.modifiers.new('skin','SOLIDIFY'); so.thickness=.035; so.offset=-1; so.use_rim=True
    # wheel arches cut through the skin
    wy=[.98,4.02]; cut=[]
    for y in wy:
        c=wl.cyl(name+'_cut',.385,3,(0,y,.36),None,C,R,'x',56,0); c.hide_render=True; c.hide_viewport=False; c.display_type='WIRE'; b=body.modifiers.new('arch','BOOLEAN'); b.object=c; b.operation='DIFFERENCE'; b.solver='EXACT'
        for s in (-1,1):
            a=np.radians(np.linspace(-8,188,40)); P=np.stack([0*a+s*(sidex(y,.6)+.004),y+.392*np.cos(a),.36+.392*np.sin(a)],1); wl.sweep(f'{name}_flare{y}{s}',P,wl.ell(.024,.030,14,3),np.tile([s,0,0],(40,1)),blk,C,R)
            a=np.radians(np.linspace(0,180,24)); wl.meshobj(f'{name}_well{y}{s}',[(s*q,y+.40*math.cos(t),.36+.40*math.sin(t)) for t in a for q in (.68,.99)],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(23)],rub,C,R)
            wheel(name+f'_wheel_{"R" if y<2 else "F"}{"L" if s<0 else "R"}',(s*.845,y,.345),s,C,R,rub,alu,blk)
    # lower sills, bumpers, floor
    for s in (-1,1): wl.box(f'{name}_sill{s}',(.05,2.2,.13),(s*.975,2.5,.42),blk,C,R,.02)
    wl.prism(name+'_bumpR',wl.roundrect(2.0,.20,.05),.16,blk,C,R,'y',.03,4,(0,-.055,.46)); wl.box(name+'_step',(1.2,.12,.02),(0,-.075,.572),M('steel','#b7b7b9',.25,1),C,R,.005)
    wl.prism(name+'_bumpF',wl.roundrect(1.82,.34,.09),.22,blk,C,R,'y',.05,4,(0,4.90,.52)); wl.box(name+'_grille',(.78,.05,.12),(0,4.955,.82),blk,C,R,.02)
    wl.box(name+'_under',(1.7,4.5,.10),(0,2.4,.36),rub,C,R,0)
    fl=wl.box(name+'_floor',(1.90,3.2,.05),(0,1.62,ZF-.03),blk,C,R,.004); 
    k=27; wl.meshobj(name+'_ribs',[(q,y,ZF-.004+h) for i in range(k) for (dx,h) in ((-.012,0),(-.007,.006),(.007,.006),(.012,0)) for q in [(-.80+i*1.6/(k-1))+dx] for y in (.06,3.1)],[(i*8+a*2,i*8+a*2+1,i*8+a*2+3,i*8+a*2+2) for i in range(k) for a in range(3)],rub,C,R,False)
    # rear opening: dark frame following the section
    S=section(.0); P=np.array([(-x+(.045 if x>.05 else 0),-.004,min(z,z-(.045 if z>2 else 0))) for x,z in S]+[(x-(.045 if x>.05 else 0),-.004,z-(.045 if z>2 else 0)) for x,z in S[-2::-1]]); P=P[(P[:,2]>.58)]
    wl.sweep(name+'_seal',P,wl.ell(.016,.013,12,2.5),np.tile([0,1.,0],(len(P),1)),rub,C,R)
    # ---- rear doors, each on its hinge
    red=M('tail_red','#c3121c',.18,coat=.6,emit=.35); amb=M('tail_amb','#e58a1a',.2,coat=.6,emit=.2); wht=M('lamp_white','#f4f1ea',.12,coat=.6,emit=.25)
    def door(s):
        e=wl.empty(name+'_door_'+('L' if s<0 else 'R'),(s*.955,-.012,0),C,R,.2); Q=[(x-.022,z) for x,z in S if .62<z<2.31]; zt=Q[-1][1]; out=[(s*a,b) for a,b in Q]; out+=[(s*.004,2.318),(s*.004,.625),(s*(Q[0][0]),.625)]
        pts=[(a-s*.955,b) for a,b in out]; d=wl.prism(e.name+'_p',pts,.055,paint,C,e,'y',.010,3); d.data.materials.append(trim); 
        for p in d.data.polygons:
            if p.normal.y>.9: p.material_index=1
        wn=wl.roundrect(.62,.62,.09,cx=s*.45-s*.955,cy=1.62); c=wl.prism(e.name+'_cut',wn,.3,None,C,e,'y',0); c.hide_render=True; c.display_type='WIRE'
        b=d.modifiers.new('win','BOOLEAN'); b.object=c; b.solver='EXACT'; d.modifiers.move(1,0)
        g=wl.prism(e.name+'_glass',wl.roundrect(.63,.63,.09,cx=s*.45-s*.955,cy=1.62),.008,glass,C,e,'y',0); ring=np.array([(a,0,b) for a,b in wl.roundrect(.625,.625,.09,cx=s*.45-s*.955,cy=1.62)]); wl.sweep(e.name+'_wseal',ring+[0,-.026,0],wl.ell(.012,.006,10,2.5),np.tile([0,1.,0],(len(ring),1)),rub,C,e,closed=True)
        wl.box(e.name+'_stripe',(.86,.004,.18),(s*.47-s*.955,-.0285,1.01),st,C,e,.001)
        wl.box(e.name+'_panel',(.66,.012,.34),(s*.45-s*.955,.032,1.02),trim,C,e,.005); wl.tube(e.name+'_pull',[(s*.14-s*.955,.03,1.18),(s*.14-s*.955,.075,1.16),(s*.14-s*.955,.075,.95),(s*.14-s*.955,.03,.93)],.010,blk,C,e,n=12)
        for z in (.85,1.45,2.02): wl.cyl(f'{e.name}_hg{z}',.016,.10,(0,-.028,z),blk,C,e)
        if s>0: wl.box(e.name+'_handle',(.17,.03,.045),(.14-.955,-.040,1.15),blk,C,e,.012,4)
        wl.box(e.name+'_line',(.86,.004,.008),(s*.47-s*.955,-.029,1.22),blk,C,e,0) if 0 else None
        return e
    v.dl,v.dr=door(-1),door(1)
    wl.box(name+'_plate',(.44,.012,.13),(-.955*-1-.48,-.034,.80),M('plate','#efe6c8',.4),C,v.dl,.004); wl.box(name+'_platef',(.47,.008,.16),(.475,-.030,.80),blk,C,v.dl,.006)
    def doors(o):
        v.dl.rotation_euler.z=-math.radians(108)*o*1.0; v.dr.rotation_euler.z=math.radians(108)*o
    v.doors=doors; doors(1)
    for s in (-1,1):
        for z0,h,m in ((1.32,.20,red),(1.51,.10,amb),(1.62,.08,wht)):
            x=sidex(0,z0); o=wl.prism(f'{name}_tail{s}{z0}',wl.roundrect(.055,h-.008,.015),.05,m,C,R,'y',.008,3,(s*(x-.006),-.008,z0))
        wl.prism(f'{name}_tailb{s}',wl.roundrect(.07,.42,.02),.03,blk,C,R,'y',.006,3,(s*(sidex(0,1.45)-.006),0,1.45))
        o=wl.pillow(f'{name}_head{s}',(.34,.12,.19),3,1,wht,C,R,(s*.60,4.935,.83)); 
        wl.pillow(f'{name}_mir{s}',(.13,.10,.26),3.5,1,blk,C,R,(s*1.13,3.72,1.36)); wl.box(f'{name}_mira{s}',(.14,.04,.05),(s*1.03,3.72,1.30),blk,C,R,.01)
        # panel gaps and handles
        for y in (1.62,2.88,3.70): wl.box(f'{name}_gap{s}{y}',(.004,.007,1.72),(s*(sidex(y,.9)+.0005),y,1.10),blk,C,R,0) if 0 else gap(name+f'_gap{s}{y}',s,y,.52,2.12,blk,C,R)
        for y in (2.98,2.72): wl.box(f'{name}_h{s}{y}',(.03,.17,.035),(s*(sidex(y,1.17)+.012),y,1.17),blk,C,R,.012,4)
        wl.box(f'{name}_rail{s}',(.025,1.4,.03),(s*(sidex(1,1.18)+.004),.80,1.19),blk,C,R,.008)
    wl.prism(name+'_brk',wl.roundrect(.34,.035,.012),.03,red,C,R,'y',.004,2,(0,-.006,2.352))
    # ---- inside: benchseat across the front of the load space facing the doors, trims, light, cab
    def seat(nm,x,y,w,face,h=.45,z=ZF):
        g=fu.grp(nm,(x,y,z),0 if face<0 else math.pi,C,R); wl.box(nm+'_b',(w-.08,.40,h-.14),(0,.02,(h-.14)/2),blk,C,g,.02); wl.pillow(nm+'_c',(w,.50,.16),4.5,1,seatm,C,g,(0,0,h-.06)); b=wl.pillow(nm+'_k',(w,.64,.15),4.5,1,seatm,C,g,(0,.27,h+.32)); b.rotation_euler.x=math.radians(80)
        for i in range(max(1,int(w/.5))): q=int(w/.5); wl.pillow(f'{nm}_h{i}',(.28,.11,.19),3,1,seatm,C,g,((i-(q-1)/2)*.52,.345,h+.74))
        return g
    seat(name+'_bench',0,2.55,1.56,-1)
    for s in (-1,1): seat(f'{name}_cab{s}',s*.45,3.55,.52,1,.40,.62)
    wl.box(name+'_dash',(1.8,.35,.30),(0,4.12,1.12),blk,C,R,.08,5); wl.tube(name+'_steer',[(-.45+.19*math.cos(a),3.90-.09*math.sin(a),1.22+.17*math.sin(a)) for a in np.linspace(0,2*np.pi,16,endpoint=False)],.014,blk,C,R,closed=True,k=4)
    for s in (-1,1):
        wl.box(f'{name}_wbox{s}',(.24,.82,.30),(s*.83,.98,ZF+.15),trim,C,R,.05,5); wl.box(f'{name}_lin{s}',(.012,2.6,.50),(s*.940,1.6,.95),trim,C,R,.004); wl.tube(f'{name}_grab{s}',[(s*.90,.10,1.25),(s*.84,.10,1.28),(s*.84,.10,1.72),(s*.88,.10,1.75)],.012,blk,C,R)
        for y in (.4,1.0,1.6,2.2): wl.cyl(f'{name}_tie{s}{y}',.022,.012,(s*.72,y,ZF+.004),alu,C,R)
    wl.box(name+'_lightbar',(.10,1.3,.02),(0,1.4,2.300),M('van_light','#fff1da',.5,emit=5),C,R,.005)
    return v
def gap(nm,s,y,z0,z1,m,C,R):
    z=np.linspace(z0,z1,30); P=np.stack([np.array([s*(sidex(y,q)+.0006) for q in z]),0*z+y,z],1); return wl.sweep(nm,P,[(-.003,-.0015),(.003,-.0015),(.003,.0015),(-.003,.0015)],np.tile([s*1.,0,0],(30,1)),m,C,R)
def wheel(nm,loc,s,C,R,rub,alu,blk):
    e=wl.empty(nm,loc,C,R,.1); p=[(.20,-.095),(.29,-.10),(.325,-.088),(.342,-.06),(.345,0),(.342,.06),(.325,.088),(.29,.10),(.20,.095)]; wl.lathe(nm+'_t',p,rub,C,e,64,axis='x')
    q=[(0,.045),(.05,.05),(.06,.035),(.15,.030),(.175,.06),(.205,.085),(.212,.080),(.205,-.08)]; w=wl.lathe(nm+'_r',[(a,b*s) for a,b in q],alu,C,e,48,axis='x')
    for i in range(6): a=i*math.pi/3; wl.cyl(f'{nm}_o{i}',.026,.012,(s*.034,.112*math.cos(a),.112*math.sin(a)),blk,C,e,'x',24,0)
    for i in range(5): a=i*math.pi*2/5; wl.cyl(f'{nm}_n{i}',.009,.012,(s*.052,.035*math.cos(a),.035*math.sin(a)),blk,C,e,'x',8,0)
