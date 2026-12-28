"""Fire station, own design. Clear apron round the origin, building front at y=+6 looking at -Y, street behind at y<-7.
  import station; station.build()  collections: station (all), station_engine, station_back (houses, trees, hills), station_lights"""
import sys,os,math,random,numpy as np,bpy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import wl,furn as fu,van
M=wl.mat; Y0=6.
def brick(axis):
    n='brick_'+axis; m=bpy.data.materials.get(n)
    if m: return m
    m=M(n,'#c79a72',.88); t=m.node_tree; b=t.nodes['Principled BSDF']; N=t.nodes.new; L=t.links.new; tc=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Position'],sp.inputs[0]); cb=N('ShaderNodeCombineXYZ'); L(sp.outputs['X' if axis=='x' else 'Y'],cb.inputs[0]); L(sp.outputs['Z'],cb.inputs[1])
    k=N('ShaderNodeTexBrick'); L(cb.outputs[0],k.inputs['Vector']); k.inputs['Scale'].default_value=1; k.inputs['Brick Width'].default_value=.24; k.inputs['Row Height'].default_value=.078; k.inputs['Mortar Size'].default_value=.006; k.inputs['Mortar Smooth'].default_value=.3; k.inputs['Bias'].default_value=-.1
    k.inputs['Color1'].default_value=(*wl.hexc('#cfa27a'),1); k.inputs['Color2'].default_value=(*wl.hexc('#b07e58'),1); k.inputs['Mortar'].default_value=(*wl.hexc('#ddd0bd'),1)
    no=N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=1.2; no.inputs['Detail'].default_value=6; L(tc.outputs['Position'],no.inputs[0]); r=N('ShaderNodeMapRange'); r.inputs[1].default_value=.3; r.inputs[2].default_value=.7; r.inputs[3].default_value=.88; r.inputs[4].default_value=1.08; L(no.outputs[0],r.inputs[0])
    h=N('ShaderNodeHueSaturation'); L(k.outputs[0],h.inputs['Color']); L(r.outputs[0],h.inputs['Value']); L(h.outputs[0],b.inputs['Base Color']); bp=N('ShaderNodeBump'); bp.invert=True; bp.inputs['Distance'].default_value=.006; bp.inputs['Strength'].default_value=.7; L(k.outputs['Fac'],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); return m
def sky():
    w=bpy.data.worlds.get('W') or bpy.data.worlds.new('W'); bpy.context.scene.world=w; w.use_nodes=True; t=w.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new; o=N('ShaderNodeOutputWorld'); b=N('ShaderNodeBackground'); L(b.outputs[0],o.inputs[0]); b.inputs[1].default_value=.95
    g=N('ShaderNodeTexCoord'); s=N('ShaderNodeSeparateXYZ'); L(g.outputs['Generated'],s.inputs[0]); r=N('ShaderNodeValToRGB'); L(s.outputs[2],r.inputs[0]); e=r.color_ramp; e.elements[0].position=.0; e.elements[0].color=(*wl.hexc('#f6dcc0'),1); e.elements[1].position=.62; e.elements[1].color=(*wl.hexc('#7f9fd0'),1); q=e.elements.new(.16); q.color=(*wl.hexc('#d9d3dc'),1)
    m=N('ShaderNodeMapping'); m.inputs['Scale'].default_value=(1.3,1.3,5); L(g.outputs['Generated'],m.inputs[0]); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=2.2; n.inputs['Detail'].default_value=7; L(m.outputs[0],n.inputs[0]); c=N('ShaderNodeMapRange'); c.inputs[1].default_value=.52; c.inputs[2].default_value=.72; c.inputs[4].default_value=.75; L(n.outputs[0],c.inputs[0])
    x=N('ShaderNodeMix'); x.data_type='RGBA'; L(c.outputs[0],x.inputs[0]); L(r.outputs[0],x.inputs[6]); x.inputs[7].default_value=(1,.95,.9,1); L(x.outputs[2],b.inputs[0]); return w
def engine(C,x,y):
    """Fire engine, front at local y=0 facing -Y"""
    E=wl.coll('station_engine',C); g=fu.grp('engine',(x,y,0),0,E); red=M('eng_red','#b3201c',.28,coat=.9); cr=M('van_paint','#efe4cf',.32,coat=.8); blk=M('van_black','#17181a',.55,bump=.3,scale=700); gl=M('eng_glass','#141a1e',.05,spec=.7,coat=.5); st=M('steel','#b7b7b9',.25,1); rub=M('van_rubber','#0e0e0f',.75); lamp=M('lamp_white','#f4f1ea',.12,coat=.6,emit=.25); blue=M('eng_blue','#2f62d8',.15,coat=.5,emit=1.4)
    W=2.42; cab=[(0,.62),(0,1.55),(.13,2.86),(.22,2.98),(2.25,2.98),(2.25,.62)]; wl.prism('eng_cab',cab,W,red,E,g,'x',.07,5)
    wl.prism('eng_band',[(-.006,1.20),(-.006,1.44),(2.256,1.44),(2.256,1.20)],W+.012,cr,E,g,'x',.07,5)
    a=math.atan2(.13,1.31); ws=wl.prism('eng_ws',wl.roundrect(2.12,1.05,.10),.02,gl,E,g,'y',.006,2,(0,.052,2.16)); ws.rotation_euler.x=-a
    for s in (-1,1):
        w=wl.tube(f'eng_wip{s}',[(s*.25-.2,-.01,1.64),(s*.25+.25,.06,2.15)],.010,blk,E,g,n=8)
        for y0,wd in ((.72,.74),(1.72,.70)): wl.prism(f'eng_sw{s}{y0}',wl.roundrect(wd,.92,.07,cx=y0,cy=2.24),.02,gl,E,g,'x',.004,2,(s*(W/2+.001),0,0)); wl.box(f'eng_dl{s}{y0}',(.006,.012,1.95),(s*(W/2+.007),y0+wd/2+.09,1.80),blk,E,g,0); wl.box(f'eng_dh{s}{y0}',(.04,.20,.045),(s*(W/2+.02),y0+.2,1.62),st,E,g,.012)
        wl.prism(f'eng_hl{s}',wl.roundrect(.44,.24,.05),.06,blk,E,g,'y',.01,3,(s*.88,-.02,.93)); 
        for k in (-1,1): wl.cyl(f'eng_hb{s}{k}',.088,.05,(s*.88+k*.10,-.045,.93),lamp,E,g,'y',36,.008)
        wl.tube(f'eng_ma{s}',[(s*1.16,.16,2.75),(s*1.42,-.12,2.72),(s*1.44,-.12,2.55)],.016,blk,E,g,n=10); wl.pillow(f'eng_mi{s}',(.20,.10,.44),4,1,blk,E,g,(s*1.44,-.10,2.32))
        for yw in (1.18,5.5):
            van.wheel(f'eng_w{s}{yw}',(0,0,0),s,E,g,rub,st,blk); e=bpy.data.objects[f'eng_w{s}{yw}']; e.location=(s*1.03,yw,.52); e.scale=(1.5,)*3
            t=np.radians(np.linspace(-5,185,36)); wl.sweep(f'eng_fl{s}{yw}',np.stack([0*t+s*(W/2+.005),yw+.62*np.cos(t),.52+.62*np.sin(t)],1),wl.ell(.035,.05,14,3),np.tile([s*1.,0,0],(36,1)),blk,E,g)
            wl.meshobj(f'eng_wl{s}{yw}',[(s*(W/2+.010),yw+.60*math.cos(a),.50+.60*math.sin(a)) for a in np.linspace(0,math.pi,24)],[tuple(range(24))],rub,E,g,False)
        for i in range(3):
            y0=2.95+i*1.42+(.0 if i<1 else .0); wl.box(f'eng_sh{s}{i}',(.03,1.24,1.55 if i!=2 else 1.1),(s*(W/2-.01),y0+.1,1.98 if i!=2 else 2.2),st,E,g,.01)
            for k in range(12 if i!=2 else 8): wl.box(f'eng_sl{s}{i}{k}',(.012,1.20,.012),(s*(W/2+.006),y0+.1,1.30+k*.125+(0 if i!=2 else .45)),blk,E,g,0)
    wl.prism('eng_body',[(2.32,.62),(2.32,2.95),(7.1,2.95),(7.1,.62)],W-.02,red,E,g,'x',.04,3); wl.box('eng_ch',(1.9,7,.3),(0,3.5,.55),blk,E,g,.01)
    wl.prism('eng_bump',wl.roundrect(2.46,.36,.06),.34,cr,E,g,'y',.05,4,(0,-.10,.58)); wl.box('eng_bs',(1.9,.02,.10),(0,-.275,.60),blk,E,g,.008); wl.prism('eng_gr',wl.roundrect(1.15,.42,.06),.04,blk,E,g,'y',.01,3,(0,-.012,.99))
    for i in range(5): wl.box(f'eng_gs{i}',(1.05,.03,.022),(0,-.035,.85+i*.07),st,E,g,.006)
    wl.prism('eng_lb',wl.roundrect(1.9,.17,.06),.34,blue,E,g,'y',.03,4,(0,.62,3.09)); wl.box('eng_lbm',(.40,.36,.19),(0,.62,3.09),cr,E,g,.02)
    for s in (-1,1): wl.tube(f'eng_la{s}',[(s*.28,1.2,3.13),(s*.28,7.0,3.13)],.035,st,E,g,n=10)
    for i in range(18): wl.cyl(f'eng_lr{i}',.016,.56,(0,1.4+i*.32,3.13),st,E,g,'x',10,0)
    wl.text('eng_no','7',.42,(0,-.012+.028,1.30-.0),(math.pi/2,0,0),M('van_stripe','#c9552f',.32,coat=.8),E,g,.004).location=(0,-.022,1.325); bpy.data.objects['eng_no'].scale=(.55,.55,.55); return g
def tree(name,C,h=5,seed=0,col='#6f8a4c'):
    r=np.random.default_rng(seed); T=wl.coll(name); wl.tube(name+'_tr',[(0,0,0),(.05,.03,h*.3),(-.05,.05,h*.6)],.11,M('bark','#6a4f37',.85),T,n=10); V=[];n=5200
    cs=np.stack([r.normal(0,h*.15,16),r.normal(0,h*.15,16),h*.62+r.normal(0,h*.12,16)],1); c=cs[r.integers(0,16,n)]; d=r.normal(size=(n,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); p=c+d*(h*.135*r.uniform(.55,1,(n,1))**.5); u=r.normal(size=(n,3)); u/=np.linalg.norm(u,axis=1,keepdims=True); w=np.cross(u,d+r.normal(0,.4,(n,3))); w/=np.linalg.norm(w,axis=1,keepdims=True); s=r.uniform(.05,.095,(n,1))*h/5
    V=np.stack([p-u*s*1.5,p-w*s*.7,p+u*s*1.5,p+w*s*.7],1).reshape(-1,3); m=M('tleaf'+col,col,.55,mottle=.25,mscale=3); wl.meshobj(name+'_lv',V,np.arange(4*n).reshape(-1,4),m,T,None,False); bpy.context.scene.collection.children.unlink(T); return T
def inst(name,T,loc,C,s=1,rz=0): o=bpy.data.objects.new(name,None); o.instance_type='COLLECTION'; o.instance_collection=T; C.objects.link(o); o.location=loc; o.scale=(s,)*3; o.rotation_euler.z=rz; return o
def build(name='station'):
    C=wl.coll(name); bx=brick('x'); by=brick('y'); con=M('concrete','#cfc6b8',.85,bump=.3,scale=90,mottle=.08,mscale=2); grn=M('st_green','#2f5a48',.45,bump=.1,scale=500); cr=M('trim','#f3ebdd',.5); dk=fu.dark(); gl=M('st_glass','#2a3440',.06,spec=.7,coat=.4)
    # ground
    wl.box('st_street',(120,14,.1),(0,-15,-.09),M('asphalt','#6d6a6b',.92,bump=.7,scale=160,mottle=.10,mscale=1.5),C,bev=0); wl.box('st_apron',(34,16,.12),(0,1.,-.06),M('apron','#b5ada1',.86,bump=.5,scale=130,mottle=.09,mscale=.9),C,bev=0); wl.box('st_field',(160,160,.1),(0,0,-.16),M('grass','#8d9465',.95,bump=.6,scale=20,mottle=.15,mscale=.6),C,bev=0)
    for i in range(-3,4): wl.box(f'st_jx{i}',(.014,16,.004),(i*4.,1,.0),M('joint','#7d766d',.95),C,bev=0)
    for i in range(3): wl.box(f'st_jy{i}',(34,.014,.004),(0,-4.5+i*4,.0),M('joint','#7d766d',.95),C,bev=0)
    yel=M('paint_y','#e2a52c',.7,mottle=.12,mscale=12); wh=M('paint_w','#ece6da',.7,mottle=.1,mscale=12)
    for bxx in (-2.5,2.5):
        for s in (-1,1): wl.box(f'st_ln{bxx}{s}',(.12,5.2,.003),(bxx+s*1.9,3.35,.0015),yel,C,bev=0)
    for i in range(-10,11): wl.box(f'st_rd{i}',(2.2,.14,.003),(i*5.,-15,-.038),wh,C,bev=0)
    wl.box('st_kerb',(120,.22,.14),(0,-7.6,-.05),con,C,bev=.02)
    # front wall in pieces round two bays and a side door
    H1=4.7; HT=7.6; bays=[(-2.5,4.1),(2.5,4.1)]; xs=[-6.2,-4.55,-.45,.45,4.55,8.2]
    for i in (0,2,4): wl.box(f'st_p{i}',(xs[i+1]-xs[i],.35,H1-.55),((xs[i]+xs[i+1])/2,Y0+.175,(H1-.55)/2),bx,C,bev=0)
    wl.box('st_lin',(14.4,.35,.55),(1.,Y0+.175,H1-.275),bx,C,bev=0); wl.box('st_band',(14.5,.50,.78),(1.,Y0+.12,H1+.39),grn,C,bev=.012); wl.box('st_bandt',(14.6,.60,.07),(1.,Y0+.12,H1+.815),cr,C,bev=.01); wl.box('st_bandb',(14.6,.56,.06),(1.,Y0+.12,H1-.03),cr,C,bev=.01)
    wl.box('st_up',(14.4,.35,HT-H1-.8),(1.,Y0+.175,(HT+H1+.8)/2),bx,C,bev=0); wl.box('st_cop',(14.7,.55,.12),(1.,Y0+.15,HT+.06),con,C,bev=.015); wl.box('st_side',(.35,8.64,HT),(8.025,Y0+4.68,HT/2),by,C,bev=0); wl.box('st_roof',(14.0,8.6,.1),(.9,Y0+4.68,HT-.3),con,C,bev=0)
    wl.text('st_sign','FIRE STATION',.50,(1.,Y0-.145,H1+.385),(math.pi/2,0,0),cr,C,None,.02,bev=.003)
    for i in range(6):
        x=-4.6+i*2.25; wl.box(f'st_wf{i}',(1.42,.10,1.32),(x,Y0-.02,6.55),cr,C,bev=.01); wl.box(f'st_wg{i}',(1.26,.05,1.16),(x,Y0-.055,6.55),gl,C,bev=0); wl.box(f'st_wm{i}',(.05,.06,1.16),(x,Y0-.065,6.55),cr,C,bev=.004); wl.box(f'st_ws{i}',(1.6,.22,.07),(x,Y0-.06,5.86),con,C,bev=.01)
    # bays: frames, rolled up doors, inside
    inn=M('st_in','#d8cfc0',.9); wl.box('st_ib',(10.2,.1,H1),(0,Y0+9,H1/2),inn,C,bev=0); wl.box('st_ic',(14,8.6,.1),(1,Y0+4.68,H1-.1),inn,C,bev=0); wl.box('st_il',(.1,8.6,H1),(-5.1,Y0+4.68,H1/2),inn,C,bev=0); wl.box('st_ir',(.1,8.6,H1),(5.1,Y0+4.68,H1/2),inn,C,bev=0); wl.box('st_if',(10.2,9,.04),(0,Y0+4.5,-.012),M('st_floor','#8c8a88',.35,mottle=.06,mscale=2),C,bev=0)
    for b,(x,w) in enumerate(bays):
        for s in (-1,1): wl.box(f'st_bf{b}{s}',(.14,.42,H1-.55),(x+s*(w/2-.03),Y0+.17,(H1-.55)/2),grn,C,bev=.01); wl.box(f'st_bg{b}{s}',(.16,.03,1.0),(x+s*(w/2-.03),Y0-.045,.5),yel,C,bev=.004)
        wl.box(f'st_bt{b}',(w,.42,.14),(x,Y0+.17,H1-.62),grn,C,bev=.01)
        for i in range(4): wl.box(f'st_rd{b}{i}',(w-.2,.05,.17),(x,Y0+.12,H1-.76-i*.175),grn,C,bev=.012)
        wl.area((x,Y0+4,H1-.3),(x,Y0+4,0),3,150,(1,.95,.88),f'st_bay{b}',6,wl.coll('station_lights',C)); wl.lathe(f'st_wl{b}',[(.0,.0),(.10,0),(.17,-.16),(.16,-.16),(.09,-.02),(0,-.02)],dk,C,None,32,(x,Y0-.38,H1+1.02)); wl.tube(f'st_wla{b}',[(x,Y0-.1,H1+1.15),(x,Y0-.3,H1+1.16),(x,Y0-.38,H1+1.0)],.018,dk,C,n=8)
    for i in range(9):   # gear on hooks inside the free bay
        x=.9+i*.42; wl.box(f'st_lk{i}',(.40,.45,1.9),(x,Y0+8.6,.95),grn,C,bev=.01); wl.pillow(f'st_jk{i}',(.36,.16,.78),3.4,1,M('jacket','#c98a2b',.9,bump=.5,scale=200),C,None,(x,Y0+8.28,1.28),n=18); wl.box(f'st_js{i}',(.35,.165,.05),(x,Y0+8.28,1.15),M('reflect','#e9e6d8',.4),C,bev=.01)
        wl.lathe(f'st_hm{i}',[(0,.13),(.07,.12),(.115,.06),(.125,0),(.16,-.015),(.12,-.02),(0,-.01)],M('eng_red','#b3201c',.28,coat=.9),C,None,28,(x,Y0+8.5,1.93))
    # side door
    x=6.4; wl.box('st_dr',(1.0,.06,2.15),(x,Y0-.02,1.075),grn,C,bev=.01); wl.box('st_df',(1.2,.05,2.3),(x,Y0-.005,1.15),cr,C,bev=.01); wl.box('st_dg',(.55,.03,.8),(x,Y0-.06,1.55),gl,C,bev=0); wl.box('st_da',(1.7,.8,.07),(x,Y0-.4,2.6),grn,C,bev=.015); wl.tube('st_dh',[(x-.38,Y0-.05,1.0),(x-.38,Y0-.11,1.0),(x-.28,Y0-.11,1.0)],.012,dk,C,n=8)
    # hose tower
    T=11.2; wl.box('st_tw',(2.9,2.9,T),(-7.6,Y0+1.45,T/2),bx,C,bev=0); wl.box('st_tws',(.02,2.88,T),(-6.145,Y0+1.45,T/2),by,C,bev=0); wl.box('st_tws2',(.02,2.88,T),(-9.055,Y0+1.45,T/2),by,C,bev=0); wl.box('st_tc',(3.3,3.3,.25),(-7.6,Y0+1.45,T+.12),con,C,bev=.02)
    for i in range(3): wl.box(f'st_ts{i}',(.55,.08,1.5),(-7.6,Y0-.01,4.0+i*2.05),gl,C,bev=0); wl.box(f'st_tf{i}',(.71,.06,1.66),(-7.6,Y0-.002,4.0+i*2.05),cr,C,bev=.01)
    wl.cyl('st_7b',.72,.08,(-7.6,Y0-.04,2.05),grn,C,None,'y',64,.01); wl.text('st_7','7',1.0,(-7.6,Y0-.09,2.05),(math.pi/2,0,0),cr,C,None,.015,bev=.003)
    # yard dressing
    for i,x in enumerate((-4.75,-.0,4.75)): wl.cyl(f'st_bol{i}',.085,.95,(x,Y0-.42,.475),yel,C,n=28,bev=.02)
    hy=[(0,.0),(.15,0),(.15,.05),(.10,.06),(.10,.52),(.125,.54),(.125,.58),(.09,.66),(.04,.71),(.03,.76),(0,.76)]; wl.lathe('st_hyd',hy,M('eng_red','#b3201c',.28,coat=.9),C,None,32,(9.6,-6.4,0)); wl.cyl('st_hyc',.055,.34,(9.6,-6.4,.42),M('eng_red','#b3201c',.28),C,None,'x',24)
    wl.box('st_bench',(1.8,.42,.06),(6.4+1.9-1.9,Y0-1.1,.45),fu.oak(),C,bev=.012) if 0 else None
    for x in (-10.6,9.6): fu.ficus(f'st_fic{x}',(x,Y0-.6,0),C,h=2.1,seed=int(x*3)%9)
    engine(C,-2.5,Y0-.55)
    # far things: houses, trees, hills on every side
    B=wl.coll('station_back',C); r=random.Random(5); ts=[tree(f'st_tree{i}',C,5.5,i,c) for i,c in enumerate(('#6f8a4c','#8a9450','#5f8052'))]
    for i in range(12): inst(f'st_t{i}',ts[i%3],(-34+i*6+r.uniform(-1.5,1.5),-25-r.uniform(0,3),-.1),B,r.uniform(.8,1.3),r.uniform(0,6))
    for i,(x,y) in enumerate(((-13,9),(-16.5,5),(-21,10),(12.5,10),(16,6),(21,11),(27,8),(-28,7),(5,20),(-3,21),(12,20))): inst(f'st_u{i}',ts[i%3],(x,y,-.1),B,r.uniform(.9,1.6),i)
    for i in range(11):
        w,d,h=r.uniform(5,8),6,r.uniform(3,5.6); x=-42+i*8.2; col=['#d9b79a','#e6d6bd','#b98e8a','#c7b3c9','#d3a67f'][i%5]; g=fu.grp(f'st_h{i}',(x,-34,0),0,B); wl.box(f'st_hb{i}',(w,d,h),(0,0,h/2),M('hs'+col,col,.9),B,g,0); wl.prism(f'st_hr{i}',[(-d/2-.4,h),(d/2+.4,h),(0,h+1.7)],w+.6,M('hsroof'+str(i%2),['#8d5a46','#6c5b63'][i%2],.9),B,g,'x',0)
        for k in range(3):
            for q in range(1+(h>4.2)): wl.box(f'st_hw{i}{k}{q}',(.9,.05,1.1),((k-1)*w*.3,d/2+.01,1.4+q*2.3),gl,B,g,0)
    for i,(y,z,c) in enumerate(((-95,13,'#a9a7b8'),(-120,21,'#bdb8c6'),(95,16,'#a9a7b8'),(120,24,'#bdb8c6'))):
        x=np.linspace(-170,170,90); hh=z*(.55+.25*np.sin(x*.035+i*2)+.13*np.sin(x*.09+i)+.05*np.sin(x*.21)); wl.meshobj(f'st_hill{i}',[(a,y,-1) for a in x]+[(a,y,b) for a,b in zip(x,hh)],[(k,k+1,k+91,k+90) for k in range(89)],M('hill'+c,c,1,emit=.35),B,None,False)
    Lc=wl.coll('station_lights',C); s=bpy.data.lights.new('station_sun','SUN'); s.energy=3.6; s.angle=.035; s.color=(1,.86,.68); o=bpy.data.objects.new('station_sun',s); Lc.objects.link(o); o.location=(-7,-9,8); wl.look(o,(0,0,0)); sky(); return C
