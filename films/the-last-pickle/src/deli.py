"""The deli: one warm evening shop. Everything here stands still and is lit by lamps that never change, so its light can be stored (see store.py).
Metres, Z up. The man stands at (0,.30) facing -Y at a small round table (0,-.14), top z 1.02. Back wall y=3. Window on +X, drinks fridge on -X."""
import sys,os,math,random; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'world'))
import bpy,numpy as np,wl
from wl import mat as M,box,cyl,lathe,coll,empty,tube,text,meshobj
NODE='ShaderNode'
def tiles(name,a,b,scale,grout=(.5,.5,.46),rough=.22,brick=True,ax='XZ'):
    """glazed tiles in world space: colour differs a little from tile to tile"""
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; B=t.nodes['Principled BSDF']; g=t.nodes.new(NODE+'NewGeometry'); s=t.nodes.new(NODE+'SeparateXYZ'); t.links.new(g.outputs['Position'],s.inputs[0]); c=t.nodes.new(NODE+'CombineXYZ'); t.links.new(s.outputs[ax[0]],c.inputs[0]); t.links.new(s.outputs[ax[1]],c.inputs[1])
    k=t.nodes.new(NODE+'TexBrick'); k.offset=.5 if brick else 0; k.inputs['Scale'].default_value=1; k.inputs['Brick Width'].default_value=scale[0]; k.inputs['Row Height'].default_value=scale[1]; k.inputs['Mortar Size'].default_value=.0022; k.inputs['Mortar Smooth'].default_value=.2; k.inputs['Bias'].default_value=0
    k.inputs['Color1'].default_value=(*wl.hexc(a),1); k.inputs['Color2'].default_value=(*wl.hexc(b),1); k.inputs['Mortar'].default_value=(*grout,1); t.links.new(c.outputs[0],k.inputs['Vector']); t.links.new(k.outputs[0],B.inputs['Base Color']); B.inputs['Roughness'].default_value=rough
    r=t.nodes.new(NODE+'MapRange'); r.inputs['To Min'].default_value=rough; r.inputs['To Max'].default_value=.8; t.links.new(k.outputs['Fac'],r.inputs[0]); t.links.new(r.outputs[0],B.inputs['Roughness']); return m
def checker(name,a,b,s,rough=.3):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; B=t.nodes['Principled BSDF']; g=t.nodes.new(NODE+'NewGeometry'); k=t.nodes.new(NODE+'TexChecker'); k.inputs['Scale'].default_value=1/s; k.inputs[1].default_value=(*wl.hexc(a),1); k.inputs[2].default_value=(*wl.hexc(b),1)
    v=t.nodes.new(NODE+'VectorMath'); v.operation='MULTIPLY_ADD'; v.inputs[1].default_value=(1,1,0); v.inputs[2].default_value=(.01,.01,.013); t.links.new(g.outputs['Position'],v.inputs[0]); t.links.new(v.outputs[0],k.inputs[0]); t.links.new(k.outputs[0],B.inputs['Base Color']); B.inputs['Roughness'].default_value=rough; return m
JARP=[(0,0),(.040,0),(.046,.004),(.047,.012),(.047,.100),(.043,.112),(.036,.118),(.036,.124)]
def goods(C,x0,x1,y,z,seed,big=False):
    """a row of jars, tins and bottles on a shelf"""
    r=random.Random(seed); x=x0; pal=['#7d8f3a','#a3a042','#b5542d','#c98a2b','#8a2f2a','#d9c27a','#5f7a34','#b8b08a']; labs=['#efe6d0','#d8452e','#e8b63a','#2f6d5a','#e9e1d3']
    while x<x1:
        k=r.random(); s=r.uniform(.95,1.25)*(1.25 if big else 1); n=f'g{seed}_{int(x*1000)}'; col=r.choice(pal)
        if k<.62:
            R=.047*s; h=.124*s; e=empty(n,(x+R,y+r.uniform(-.015,.015),z),C); lathe(n+'_j',[(a*s,b*s) for a,b in JARP],M('jarfill'+col,col,.12,coat=.6,mottle=.35,mscale=38),C,e,20); cyl(n+'_l',.039*s,.020*s,(0,0,h+.006*s),M('lid'+(c:=r.choice(['#d8b04a','#c23b2a','#e8e2d2'])),c,.3,.6),C,e,n=20,bev=.002)
            lathe(n+'_p',[(.0476*s,.030*s),(.0476*s,.078*s)],M('lab'+(c:=r.choice(labs)),c,.7),C,e,20); x+=2*R+r.uniform(.004,.03)
        elif k<.82:
            R=.037*s; h=.11*s; cyl(n,R,h,(x+R,y,z+h/2),M('tin'+(c:=r.choice(labs)),c,.35,.2),C,n=20,bev=.002); cyl(n+'r',R*1.02,.006,(x+R,y,z+h),M('tinrim','#c9c7c0',.25,.9),C,n=20,bev=.001); x+=2*R+r.uniform(.004,.03)
        else:
            R=.034*s; c=r.choice(['#4c5a1c','#6b2a18','#8a6a1e']); lathe(n,[(0,0),(R,.002),(R,.15*s),(R*.8,.175*s),(R*.35,.205*s),(R*.35,.25*s),(R*.45,.252*s),(R*.45,.27*s),(0,.27*s)],M('bot'+c,c,.08,coat=.8),C,None,18,(x+R,y,z)); lathe(n+'b',[(R*1.012,.04*s),(R*1.012,.11*s)],M('lab'+(q:=r.choice(labs)),q,.7),C,None,18,(x+R,y,z)); x+=2*R+r.uniform(.006,.04)
def build(lights=True):
    C=coll('deli'); wood=M('deliwood','#8a5a34',.42,mottle=.18,mscale=4,rvar=.06,bump=.06,scale=50,stretch=(1,12,12)); dark=M('dark_metal','#2a2830',.42,.3); brass=M('brass','#c8963e',.24,1.); cream=M('wall_cream','#d9c9a4',.85,mottle=.05,mscale=2)
    # room 5.6 x 6.6 x 3
    X0,X1,Y0,Y1,Hh=-2.7,2.7,-3.4,3.0,3.05
    def wall(n,V,m): return meshobj(n,V,[(0,1,2,3)],m,C,smooth=False)
    wall('floor',[(X0,Y0,0),(X1,Y0,0),(X1,Y1,0),(X0,Y1,0)],checker('floorcheck','#d8cfb6','#2f5a4c',.33)); wall('ceil',[(X0,Y0,Hh),(X0,Y1,Hh),(X1,Y1,Hh),(X1,Y0,Hh)],M('ceilp','#b9a988',.9))
    gt=tiles('tile_back','#1f5a4a','#2b6b58',(.150,.075)); gx=tiles('tile_side','#1f5a4a','#2b6b58',(.150,.075),ax='YZ'); T=1.52
    wall('back_lo',[(X0,Y1,0),(X1,Y1,0),(X1,Y1,T),(X0,Y1,T)],gt); wall('back_hi',[(X0,Y1,T),(X1,Y1,T),(X1,Y1,Hh),(X0,Y1,Hh)],cream); wall('left_lo',[(X0,Y0,0),(X0,Y1,0),(X0,Y1,T),(X0,Y0,T)],gx); wall('left_hi',[(X0,Y0,T),(X0,Y1,T),(X0,Y1,Hh),(X0,Y0,Hh)],cream)
    wall('front',[(X1,Y0,0),(X0,Y0,0),(X0,Y0,Hh),(X1,Y0,Hh)],cream); box('rail_b',(5.4,.03,.05),(0,Y1-.015,T),wood,C); box('rail_l',(.03,6.4,.05),(X0+.015,-.2,T),wood,C)
    # right: window front over a low wall
    wall('right_lo',[(X1,Y1,0),(X1,Y0,0),(X1,Y0,.80),(X1,Y1,.80)],gx); wall('right_hi',[(X1,Y1,2.62),(X1,Y0,2.62),(X1,Y0,Hh),(X1,Y1,Hh)],cream); box('sill',(.26,6.4,.04),(X1-.08,-.2,.81),wood,C)
    for i,y in enumerate(np.linspace(Y0+.05,Y1-.05,5)): box(f'mull{i}',(.07,.07,1.82),(X1,y,1.71),dark,C)
    box('mullt',(.07,6.4,.07),(X1,-.2,2.62),dark,C)
    sky=bpy.data.materials.new('dusk'); sky.use_nodes=True; t=sky.node_tree; t.nodes.clear(); g=t.nodes.new(NODE+'NewGeometry'); s=t.nodes.new(NODE+'SeparateXYZ'); r=t.nodes.new(NODE+'ValToRGB'); e=t.nodes.new(NODE+'Emission'); o=t.nodes.new(NODE+'OutputMaterial'); mr=t.nodes.new(NODE+'MapRange'); mr.inputs['From Max'].default_value=6.
    t.links.new(g.outputs['Position'],s.inputs[0]); t.links.new(s.outputs[2],mr.inputs[0]); t.links.new(mr.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],o.inputs[0]); r.color_ramp.elements[0].color=(.030,.040,.085,1); r.color_ramp.elements[1].color=(.05,.12,.34,1); r.color_ramp.elements.new(.42).color=(.16,.13,.22,1); e.inputs[1].default_value=1.1
    meshobj('sky',[(9,-12,-1),(9,14,-1),(9,14,7),(9,-12,7)],[(0,1,2,3)],sky,C,smooth=False); rr=random.Random(4)
    for i in range(7): w=rr.uniform(1.6,3); h=rr.uniform(2.2,4.6); y=-9+i*3; box(f'house{i}',(1,w*1.6,h),(8.2,y,h/2-.4),M(f'house{i%3}',['#2a2733','#33303a','#26303a'][i%3],.9),C,bev=0); [box(f'hw{i}_{j}_{k}',(.05,.42,.55),(7.68,y-w*.45+j*w*.45,.6+k*1.05),M('lit','#ffc070',.5,emit=3.0),C,bev=0) for j in range(3) for k in range(int(h//1.15)) if rr.random()<.55]
    for i in range(9): wl.pillow(f'bok{i}',(.13,.13,.13),2,1,M('bok'+(c:=['#ffb45a','#ff5a3a','#ffe0a0','#6fd0b0'][i%4]),c,.5,emit=14),C,None,(6.5,-8+i*2.1+rr.uniform(-.4,.4),rr.uniform(.8,1.9)),n=10)
    # left: drinks fridge
    F=empty('fridge',(X0+.36,.75,0),C); box('fr_b',(.70,1.5,2.1),(-.02,0,1.05),dark,C,F,.01); fm=M('fr_in','#cfe6ee',.5,emit=1.5); box('fr_g',(.02,1.34,1.72),(.325,0,1.12),fm,C,F,0)
    for j in range(4): box(f'fr_s{j}',(.12,1.34,.012),(.40,0,.32+j*.42),M('fr_shelf','#c9d3d6',.3,.6),C,F,0); rr=random.Random(20+j); [lathe(f'fr_{j}_{i}',[(0,0),(.032,.002),(.032,.15),(.014,.20),(.014,.235),(0,.236)],M('dr'+(c:=rr.choice(['#d8452e','#2f8f5a','#e8b63a','#3a72b8','#e2dccb','#7a3a8a'])),c,.15,coat=.5),C,F,14,(.40,-.60+i*.080,.33+j*.42)) for i in range(16)]
    box('fr_t',(.12,1.5,.22),(.36,0,2.08),M('fr_top','#d8452e',.4,emit=.35),C,F,.01); [box(f'fr_f{i}',(.05,.05,1.80),(.46,y,1.10),dark,C,F,.004) for i,y in enumerate((-.70,0,.70))]
    # back: counter, till, shelves of jars, sign
    box('ct_b',(3.5,.55,.94),(-.85,2.02,.47),tiles('tile_ct','#e6dcc0','#efe6cf',(.10,.10),brick=False),C); box('ct_t',(3.6,.66,.05),(-.85,2.0,.965),wood,C,bev=.01)
    for j,z in enumerate((1.62,1.98,2.34)): box(f'sh{j}',(3.3,.26,.032),(-.95,2.86,z),wood,C); goods(C,-2.55,.66,2.86,z+.016,100+j); [box(f'br{j}{i}',(.02,.20,.12),(x,2.89,z-.07),brass,C) for i,x in enumerate((-2.4,-.95,.5))]
    goods(C,-2.35,-1.45,2.05,.99,140,True); goods(C,-.15,.75,2.12,.99,141,True)
    T_=empty('till',(-1.0,2.02,.99),C); box('ti_b',(.36,.34,.13),(0,0,.065),M('till','#8c2f24',.35,coat=.4),C,T_,.02); box('ti_k',(.32,.20,.14),(0,-.02,.18),M('till','#8c2f24',.35),C,T_,.03,rot=(math.radians(28),0,0)); box('ti_s',(.26,.05,.10),(0,.08,.31),M('fr_in2','#2a3a30',.2,emit=.2),C,T_,.01); [cyl(f'ti{i}{j}',.013,.02,(-.10+i*.05,-.10+j*.045,.215+j*.024),M('tkey','#efe6d0',.4),C,T_,n=10) for i in range(5) for j in range(3)]
    neon=M('neon','#ff3a3a',.4,emit=9); nb=box('neon_b',(1.12,.03,.46),(1.62,2.96,2.10),M('neonboard','#20262a',.5),C,bev=.01); 
    def st(pts,k=8,cl=False,sm=True): st.i+=1; return tube(f'ne{st.i}',[(1.62+x*.42,2.915,2.10+y*.30) for x,y in pts],.0105,neon,C,None,cl,10,k,sm)
    st.i=0; L=lambda x,P,**k:st([(x+a*.40,b) for a,b in P],**k)
    L(-1.12,[(0,-.5),(0,.5)],sm=False); L(-1.12,[(0,.5),(.55,.42),(.9,0),(.55,-.42),(0,-.5)]); L(-.56,[(.8,.5),(.05,.5),(.05,-.5),(.8,-.5)],sm=False); L(-.56,[(.05,0),(.65,0)],sm=False); L(.02,[(.05,.5),(.05,-.5),(.75,-.5)],sm=False); L(.62,[(.15,.5),(.15,-.5)],sm=False)
    st([(-1.24,-.72),(.80,-.72)],sm=False)
    # her corner: small table with a cloth, teapot, cup is a prop
    bx,by=1.42,1.50; cl=M('cloth','#c9d8d0',.85); r_=random.Random(3); n=96; a=np.linspace(0,2*np.pi,n,endpoint=False); P=[(0,.78),(.30,.78),(.335,.777),(.345,.765)]+[(.352+.03*k/6,.76-.40*k/6) for k in range(1,7)]; V=[(R*math.cos(q)*(1+(.055*math.sin(9*q+.6)*max(0,(.76-z)/.4))),R*math.sin(q)*(1+(.055*math.sin(9*q+.6)*max(0,(.76-z)/.4))),z) for R,z in P for q in a]; wl.fix_normals(meshobj('b_cloth',V,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(P)-1) for j in range(n)],cl,C)).location=(bx,by,0); cyl('b_leg',.03,.76,(bx,by,.38),dark,C)
    tp=M('teapot','#e8dcc0',.12,coat=.7); te=empty('teapot',(bx+.10,by+.10,.782),C); lathe('tp_b',[(0,0),(.045,0),(.070,.03),(.078,.06),(.066,.095),(.036,.112),(.034,.118),(.010,.128),(.012,.140),(0,.146)],tp,C,te,28); tube('tp_s',[(.066,0,.045),(.10,0,.065),(.125,0,.105)],.011,tp,C,te); tube('tp_h',[(-.062,0,.095),(-.105,0,.09),(-.105,0,.045),(-.068,0,.035)],.007,tp,C,te)
    box('b_bench',(1.0,.42,.46),(1.62,2.42,.23),wood,C,bev=.02); box('b_benchb',(1.0,.08,.62),(1.62,2.62,.75),M('seat','#8c2f24',.5,coat=.2),C,bev=.03); box('b_seat',(1.0,.42,.07),(1.62,2.40,.49),M('seat','#8c2f24',.5,coat=.2),C,bev=.03)
    # frames on the left of the sign and a menu board
    box('menu',(.9,.03,.62),(X0+.02,-1.35,2.1),M('board','#1c2422',.8),C,rot=(0,0,math.pi/2)); [box(f'ml{i}',(.5-.1*(i%3),.004,.012),(X0+.045,-1.35-.05*(i%2),2.30-i*.075),M('chalk','#d9d5c6',.9),C,bev=0,rot=(0,0,math.pi/2)) for i in range(6)]
    # lamps
    lampm=M('lampsh','#1d5a4c',.35,coat=.3); bulb=M('bulb','#ffd9a0',.5,emit=22); inner=M('lampin','#f4e6c8',.6)
    for i,(x,y,z) in enumerate(((-2.0,1.55,2.12),(-.85,1.55,2.12),(.30,1.55,2.12),(1.42,1.45,2.05))):
        e=empty(f'lamp{i}',(x,y,z),C); cyl(f'lc{i}',.005,Hh-z,(0,0,(Hh-z)/2),dark,C,e,n=8,bev=0); lathe(f'ls{i}',[(.02,.10),(.05,.095),(.13,.03),(.165,-.03)],lampm,C,e,40); lathe(f'li{i}',[(.0,.09),(.047,.088),(.126,.026),(.162,-.03)],inner,C,e,40); wl.pillow(f'lb{i}',(.075,.075,.075),2,1,bulb,C,e,(0,0,.0),n=14)
        if lights: q=wl.area((x,y,z-.05),(x,y,0),.24,26,(1,.80,.56),f'lamp_l{i}',c=C); q.data.shape='DISK'
    if lights:
        q=wl.area((2.55,.2,1.75),(0,.2,1.0),4.5,26,(.38,.55,1.),'dusk_in',1.6,C); q.visible_camera=False
        q=wl.area((-2.0,.75,1.15),(0,.6,1.0),1.3,9,(.72,.90,1.),'fridge_in',1.7,C); q=wl.area((1.62,2.8,2.1),(1.4,0,1.2),.9,7,(1,.16,.12),'neon_in',.3,C); q=wl.area((0,-1.2,2.95),(0,-1.2,0),3.2,34,(1,.86,.68),'ceil_in',3.2,C)
        for o in C.all_objects:
            if o.type=='LIGHT': o.visible_glossy=False; o.visible_camera=False
        wl.world((.012,.014,.022),1.)
    return C
TZ=.90
def table():
    """the round table he stands at. Things happen on it, so it keeps live light"""
    C=coll('table'); wood=M('tablewood','#9a6236',.32,mottle=.16,mscale=5,rvar=.05,bump=.05,scale=60,stretch=(1,12,12),coat=.25); cyl('tb_top',.42,.034,(0,-.14,TZ-.017),wood,C,n=96,bev=.008); cyl('tb_leg',.035,TZ-.02,(0,-.14,TZ/2-.01),M('dark_metal','#2a2830',.42,.3),C); cyl('tb_foot',.24,.03,(0,-.14,.015),M('dark_metal','#2a2830',.42,.3),C,n=48); return C
KEY=[]
def people_light():
    """the lamps that shape faces round the table; they stand still too"""
    C=coll('face_light'); K=[wl.area((-1.05,-1.35,2.15),(0,.15,1.45),.60,46,(1,.90,.78),'key',.75,C),wl.area((1.5,-1.5,1.7),(0,.2,1.4),1.3,8,(.62,.76,1.),'fill',1.3,C),wl.area((.95,1.55,2.25),(0,.25,1.5),.45,26,(1,.80,.58),'rim',.45,C),wl.area((-1.15,1.35,2.1),(0,.3,1.5),.40,13,(.60,.95,.85),'rim2',.4,C)]
    K[1].visible_glossy=False; [setattr(k,'visible_camera',False) for k in K]; return C
if __name__=='__main__':
    wl.reset(); build(); table(); people_light(); A=sys.argv; s=bpy.context.scene; s.view_settings.look='AgX - High Contrast'
    V=dict(a=((.1,-1.9,1.5),(0,.6,1.35),46),b=((-1.4,-1.5,1.6),(.6,1.2,1.3),40),c=((1.4,-1.4,1.6),(-.6,1.2,1.3),40))
    print(len(bpy.data.objects),sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
    for k in A[1]: l,tg,ln=V[k]; wl.camera(l,tg,ln,4); wl.render(f'deli_{k}.png',360,640,int(A[2]))
