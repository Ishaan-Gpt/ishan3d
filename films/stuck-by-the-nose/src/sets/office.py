"""Office set, 9 x 7.2 m, chair spot at the origin (chair faces -Y). import office; office.build()
Collections: office (everything), office_wall_N/S/E/W (hide the one the camera stands behind), office_lights."""
import sys,os,math,random,numpy as np,bpy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import wl,furn as fu
M=wl.mat; W,D,H=9.,7.2,2.95
def carpet():
    m=bpy.data.materials.get('carpet')
    if m: return m
    m=M('carpet','#8f867f',.95,bump=.9,scale=420,detail=4,mottle=.10,mscale=260,sheen=.3); t=m.node_tree
    b=t.nodes['Principled BSDF']; tc=t.nodes.new('ShaderNodeTexCoord'); br=t.nodes.new('ShaderNodeTexChecker'); br.inputs['Scale'].default_value=2; br.inputs['Color1'].default_value=(1,1,1,1); br.inputs['Color2'].default_value=(.93,.925,.94,1)
    t.links.new(tc.outputs['Object'],br.inputs[0]); mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1
    l=b.inputs['Base Color'].links[0]; src=l.from_socket; t.links.new(src,mx.inputs[6]); t.links.new(br.outputs[0],mx.inputs[7]); t.links.new(mx.outputs[2],b.inputs['Base Color']); return m
def flutes(name,w,h,loc,m,c,pitch=.085):
    n=int(w/pitch); V=[];F=[]; k=9
    a=np.linspace(0,np.pi,k); xs=[];ys=[]
    for i in range(n):
        x=-w/2+(i+.5)*pitch; xs+=list(x-np.cos(a)*pitch*.46); ys+=list(np.sin(a)*pitch*.42)
    N=len(xs); V=[(x,y,0) for x,y in zip(xs,ys)]+[(x,y,h) for x,y in zip(xs,ys)]; F=[(i+1,i,i+N,i+1+N) for i in range(N-1)]
    o=wl.meshobj(name,V,F,m,c); o.location=loc; wl.autosmooth(o,50); return o
def build(chairs=True):
    C=wl.coll('office'); wa=lambda k:wl.coll('office_wall_'+k,C); cream=M('wall_cream','#eadfcd',.85,bump=.25,scale=220,mottle=.02,mscale=1.2); plum=M('wall_plum','#76609a',.6,bump=.12,scale=400); trim=M('trim','#f3ebdd',.5)
    wl.box('floor',(W,D,.1),(0,0,-.05),carpet(),C,bev=0); ce=wl.coll('office_ceiling',C); wl.box('ceiling',(W,D,.1),(0,0,H+.05),M('ceil','#efe7da',.9),ce,bev=0)
    for i in range(7): wl.box(f'beam{i}',(.09,D,.16),(-3.9+i*1.3,0,H-.08),fu.oak(),ce,.006)
    # S wall (y=-3.6), behind the woman when the camera is behind the chair: fluted plum panelling with a cream band above
    # (built on -Y, then the two end walls are turned round together: purple ends up at +Y, behind her)
    S=wa('N'); wl.box('S_wall',(W,.1,H),(0,-D/2-.05,H/2),cream,S,bev=0); flutes('S_flutes',W,2.05,(0,-D/2+.004,.09),plum,S); wl.box('S_rail',(W,.05,.045),(0,-D/2+.025,2.16),fu.oak(),S,.006); wl.box('S_skirt',(W,.035,.10),(0,-D/2+.02,.05),fu.oak(),S,.005)
    # clock, round, no numbers
    k=fu.grp('clock',(-.95,-D/2+.02,2.50),0,S); wl.lathe('clock_rim',[(0,0),(.16,0),(.172,.006),(.172,.034),(.160,.036),(.158,.022),(0,.022)],fu.dark(),S,k,72,axis='y'); wl.cyl('clock_face',.157,.004,(0,.023,0),trim,S,k,'y',64,0)
    for i in range(12):
        a=math.radians(30*i); b=wl.box(f'tick{i}',(.006,.003,.022),(.135*math.sin(a),.027,.135*math.cos(a)),fu.dark(),S,k,0,rot=(0,a,0))
    for L,w,a in ((.085,.010,-50),(.125,.007,72)): r=math.radians(a); wl.box(f'hand{a}',(w,.003,L),(L/2*math.sin(r),.030,L/2*math.cos(r)),fu.dark(),S,k,.001,rot=(0,r,0))
    fu.shelf('shelfS',(2.75,-D/2+.26,0),math.pi,S,1.7,1.95,seed=4); fu.ficus('ficusS',(1.45,-D/2+.42,0),S,h=1.75,seed=2)
    # framed prints: plain shapes
    for i,(x,cols) in enumerate(((-2.35,('#e39a25','#b9573a')),(-1.72,('#8d79a8','#3f4f63')))):
        g=fu.grp(f'print{i}',(x,-D/2+.055,1.55),0,S); wl.box(f'print{i}_f',(.5,.025,.68),(0,0,0),fu.oak(),S,g,.004); wl.box(f'print{i}_p',(.44,.004,.62),(0,.0135,0),trim,S,g,0)
        wl.cyl(f'print{i}_a',.13,.002,(-.03+.06*i,.0165,.08),M('ink'+cols[0],cols[0],.7),S,g,'y',48,0); wl.prism(f'print{i}_b',[(-.2,-.27),(.2,-.27),(.2,-.10+.08*i),(0,-.02),(-.2,-.16)],.002,M('ink'+cols[1],cols[1],.7),S,g,'y',0,loc=(0,.0175,0))
    # W wall (x=-4.5): long windows, low sun
    Wd=wa('W'); x=-W/2-.05; wz,wh=.85,1.6
    wl.box('W_low',(.1,D,wz),(x,0,wz/2),cream,Wd,bev=0); wl.box('W_top',(.1,D,H-wz-wh),(x,0,(H+wz+wh)/2),cream,Wd,bev=0)
    for i,(y0,y1) in enumerate(((-3.6,-2.9),(-.75,-.25),(1.9,3.6))): wl.box(f'W_p{i}',(.1,y1-y0,wh),(x,(y0+y1)/2,wz+wh/2),cream,Wd,bev=0)
    for i,(y0,y1) in enumerate(((-2.9,-.75),(-.25,1.9))): fu.window(f'win{i}',(x,(y0+y1)/2,wz),math.pi/2,Wd,y1-y0,wh,panes=3)
    wl.box('W_skirt',(.035,D,.10),(-W/2+.02,0,.05),trim,Wd,.005)
    # view outside: soft city blocks far away, out of focus
    out=wl.coll('office_outside',C); wl.box('sky',(.05,40,22),(-22,0,6),M('skycard','#f3e2cc',1,emit=2.0),out,bev=0); r=random.Random(3)
    for i in range(16): h=r.uniform(3,9); wl.box(f'blk{i}',(1,r.uniform(1.2,2.6),h),(-18+r.uniform(-2,2),-15+i*2+r.uniform(-.4,.4),h/2-4),M('blk'+str(i%3),['#c9a994','#a99bb0','#d8c3aa'][i%3],1,emit=.55),out,bev=0)
    for o in out.objects: o.visible_shadow=False; o.visible_diffuse=False
    # N wall (y=+3.6): cream, door, pinboard, printer
    N=wa('S'); wl.box('N_wall',(W,.1,H),(0,D/2+.05,H/2),cream,N,bev=0); wl.box('N_skirt',(W,.035,.10),(0,D/2-.02,.05),trim,N,.005)
    g=fu.grp('door',(2.9,D/2-.02,0),0,N); wl.box('door_l',(.9,.045,2.08),(0,0,1.04),fu.oak(),N,g,.004)
    for sx in (-1,1): wl.box(f'door_j{sx}',(.07,.09,2.15),(sx*.485,0,1.075),trim,N,g,.004)
    wl.box('door_h',(1.04,.09,.07),(0,0,2.155),trim,N,g,.004); wl.box('door_g',(.16,.05,1.3),(-.24,0,1.2),M('frost','#dfe4e2',.4,emit=.15),N,g,.003); wl.tube('door_han',[(.36,-.025,1.02),(.36,-.07,1.02),(.27,-.07,1.02)],.009,fu.dark(),N,g,n=12)
    g=fu.grp('pin',(-.2,D/2-.03,1.62),0,N); wl.box('pin_f',(1.7,.03,1.05),(0,0,0),fu.oak(),N,g,.004); wl.box('pin_c',(1.62,.006,.97),(0,-.016,0),M('cork','#b88a5c',.95,bump=.6,scale=260,mottle=.25,mscale=120),N,g,0); r=random.Random(8)
    for i in range(15):
        w,h=r.choice(((.12,.12),(.21,.28),(.15,.21),(.12,.12))); wl.box(f'note{i}',(w,.001,h),(-.68+(i%5)*.335+r.uniform(-.04,.04),-.021-i*.0004,.31-(i//5)*.31+r.uniform(-.03,.03)),M('note'+str(i%5),['#f2ede2','#e8b85a','#c9b6dc','#f2ede2','#e2a08a'][i%5],.85),N,g,0,rot=(0,r.uniform(-.09,.09),0))
    g=fu.grp('printer',(-2.4,D/2-.36,0),math.pi,N); wl.box('pr_cab',(.62,.55,.62),(0,0,.31),plum,N,g,.012); wl.box('pr_body',(.56,.48,.30),(0,0,.78),fu.cream(),N,g,.025,4); wl.box('pr_slot',(.40,.02,.05),(0,-.236,.80),fu.dark(),N,g,.004); wl.box('pr_top',(.50,.40,.03),(0,.02,.945),fu.dark(),N,g,.01); wl.box('pr_pap',(.21,.16,.006),(0,-.28,.785),M('paper','#f2ede2',.8),N,g,0)
    # E wall (x=+4.5): coffee corner
    E=wa('E'); wl.box('E_wall',(.1,D,H),(W/2+.05,0,H/2),cream,E,bev=0); wl.box('E_skirt',(.035,D,.10),(W/2-.02,0,.05),trim,E,.005); g=fu.grp('kit',(W/2-.32,-.4,0),math.pi/2*-1,E)
    for i in range(4): wl.box(f'kit_d{i}',(.59,.58,.80),(-.9+i*.6,0,.46),plum,E,g,.006); wl.box(f'kit_h{i}',(.14,.02,.012),(-.9+i*.6,-.30,.80),marig(),E,g,.004)
    wl.box('kit_top',(2.46,.64,.035),(0,-.01,.88),fu.oak(),E,g,.006); wl.box('kit_kick',(2.36,.5,.08),(0,.02,.04),fu.dark(),E,g,0)
    wl.box('cof_b',(.26,.36,.36),(-.55,.05,1.08),fu.dark(),E,g,.03,4); wl.box('cof_h',(.24,.14,.10),(-.55,-.18,1.20),fu.dark(),E,g,.02,4); wl.box('cof_t',(.22,.18,.025),(-.55,-.18,.912),M('steel','#b7b7b9',.25,1),E,g,.006); fu.mug('cof_m',(-.55,-.18,.925),E,g,'#e39a25')
    for i in range(4): fu.mug(f'kit_m{i}',(.15+i*.115,.08,.898),E,g,['#e9e1d3','#b9573a','#7c5a8c','#e39a25'][i])
    wl.box('kit_sh',(1.9,.24,.03),(0,.18,1.55),fu.oak(),E,g,.004); fu.snake('kit_pl',(.75,.16,1.565),E,g,.38,.075,5)
    for i in range(5): wl.lathe(f'jar{i}',[(0,0),(.05,0),(.052,.004),(.052,.13),(.044,.145),(.044,.165),(0,.165)],M('jar'+str(i%3),['#cdb48f','#6b3f27','#e3d6bd'][i%3],.25,coat=.6),E,g,32,(-.75+i*.14,.16,1.565))
    fu.ficus('ficusE',(W/2-.45,-2.3,0),E,h=1.5,seed=7,potc='#e9e1d3'); fu.snake('snakeN',(1.75,D/2-.4,0),N,None,1.0,.16,4,'#b9573a')
    T=wl.empty('office_turn',(0,0,0),C); T.rotation_euler.z=math.pi
    for k_ in (S,N):
        for ob in k_.objects:
            if ob.parent is None: ob.parent=T
    # desks
    Dk=wl.coll('office_desks',C); pos=[(-1.55,3.0,0,1),(1.0,3.05,0,0),(-3.35,-1.2,math.pi/2,3),(1.9,-2.75,math.pi,2)]
    for i,(x,y,rz,sd) in enumerate(pos): fu.desk(f'desk{i}',(x,y,0),rz,Dk,seed=sd,screen=['#40516b','#58446f','#40516b','#6b5340'][i])
    if chairs:
        import chair; k=chair.build('SPARE','lite',net_color='#e3b25e'); sp=k.coll; bpy.context.scene.collection.children.unlink(sp)
        for i,(x,y,rz,sd) in enumerate(pos):
            o=bpy.data.objects.new(f'deskchair{i}',None); o.instance_type='COLLECTION'; o.instance_collection=sp; Dk.objects.link(o); o.location=(x+math.sin(rz)*.70,y-math.cos(rz)*.70,0); o.rotation_euler.z=rz+math.pi+[.35,-.5,.25,-.3][i]
    # standing desk, its own collection: user stands at +Y side facing -Y
    SD=wl.coll('standing_desk',C); g=fu.desk('standdesk',(2.75,1.75,0),math.pi,SD,1.4,.7,seed=5,screen='#58446f'); 
    for ob in g.children:
        if '_l' in ob.name and 'lamp' not in ob.name or '_k' in ob.name and '_kb' not in ob.name or '_r' in ob.name: bpy.data.objects.remove(ob)
        else: ob.location.z+=.31
    for sx in (-1,1):
        wl.box(f'sd_c{sx}',(.075,.055,.62),(sx*.45,.02,.34),fu.dark(),SD,g,.004); wl.box(f'sd_i{sx}',(.055,.04,.45),(sx*.45,.02,.80),M('steel','#b7b7b9',.25,1),SD,g,.003); wl.box(f'sd_f{sx}',(.08,.62,.028),(sx*.45,.02,.016),fu.dark(),SD,g,.008)
    wl.box('sd_bar',(.95,.05,.04),(0,.02,1.0),fu.dark(),SD,g,.004)
    # pendants and light
    L=wl.coll('office_lights',C)
    for i,(x,y) in enumerate(((-1.55,2.75),(1.0,2.8),(-3.2,-1.2),(1.9,-2.6),(3.1,1.5))): fu.pendant(f'pend{i}',(x,y,H),L,drop=.72)
    sun=bpy.data.lights.new('office_sun','SUN'); sun.energy=7; sun.angle=.03; sun.color=(1,.80,.58); o=bpy.data.objects.new('office_sun',sun); L.objects.link(o); wl.look(o,(0,0,0)); o.location=(-6,1.6,4); wl.look(o,(0,-.9,0))
    wl.area((-W/2+.12,-.5,1.7),(0,-.5,1.2),4.4,230,(1,.90,.78),'win_soft',1.6,L); wl.area((.6,.6,H-.2),(.6,.6,0),4.5,190,(1,.94,.88),'ceil_soft',3.2,L); wl.world('#cdbfb2',.35); return C
def marig(): return fu.marigold()
if __name__=='__main__':
    s=wl.reset(); build(); wl.save('office.blend'); print('objects',len(bpy.data.objects),'verts',sum(len(m.vertices) for m in bpy.data.meshes))
