"""The things people hold. Glass and oil are drawn without bending light, so they cost next to nothing and never sparkle."""
import sys,os,math,random; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'world'))
import bpy,numpy as np,wl
from wl import mat as M,box,cyl,lathe,coll,empty,tube,text,meshobj
N='ShaderNode'
def clear(name,face,edge,gloss=1.,rough=.03,power=2.2):
    """see-through: tinted `face` where you look straight at it, `edge` where you look along it, with real reflections on top"""
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); n=lambda k,**kw:(lambda x:([setattr(x,a,b) for a,b in kw.items()],x)[1])(t.nodes.new(N+k)); L=t.links.new
    lw=n('LayerWeight'); lw.inputs[0].default_value=.5; pw=n('Math',operation='POWER'); pw.inputs[1].default_value=power; L(lw.outputs['Facing'],pw.inputs[0]); mx=n('MixRGB') if hasattr(bpy.types,'ShaderNodeMixRGB') else n('MixRGB'); mx.inputs[1].default_value=(*face,1); mx.inputs[2].default_value=(*edge,1); L(pw.outputs[0],mx.inputs[0])
    tr=n('BsdfTransparent'); L(mx.outputs[0],tr.inputs[0]); gl=n('BsdfGlossy') if hasattr(bpy.types,'ShaderNodeBsdfGlossy') else n('BsdfAnisotropic'); gl.inputs['Roughness'].default_value=rough; fr=n('Fresnel'); fr.inputs[0].default_value=1.45; ge=n('NewGeometry'); bf=n('Math',operation='MULTIPLY'); bf.inputs[1].default_value=gloss; L(fr.outputs[0],bf.inputs[0]); inv=n('Math',operation='SUBTRACT'); inv.inputs[0].default_value=1; L(ge.outputs['Backfacing'],inv.inputs[1]); b2=n('Math',operation='MULTIPLY'); L(bf.outputs[0],b2.inputs[0]); L(inv.outputs[0],b2.inputs[1])
    ms=n('MixShader'); L(b2.outputs[0],ms.inputs[0]); L(tr.outputs[0],ms.inputs[1]); L(gl.outputs[0],ms.inputs[2]); o=n('OutputMaterial'); L(ms.outputs[0],o.inputs[0]); return m
# the jar: base at z 0, mouth at z JH; inside radius of the neck JN, of the body JB
JH,JN,JB=.205,.0440,.0690
def jar():
    C=coll('jar'); R=empty('jar',(0,0,0),C); g=clear('jarglass',(.955,.975,.965),(.30,.50,.42),1.2,.03,1.9)
    pr=[(0,.006),(.050,.005),(.056,.001),(.064,.004),(.0695,.012),(JB+.002,.022),(JB+.002,.138),(JB-.001,.150),(.060,.162),(.0500,.170),(JN+.0028,.175),(JN+.0028,.186),(JN+.0046,.188),(JN+.0046,.191),(JN+.0028,.193),(JN+.0030,.202),(JN+.0018,JH),(JN+.0002,.2035)]
    o=lathe('jar_glass',pr,g,C,R,96); s=o.modifiers.new('sm','SUBSURF'); s.levels=1; s.render_levels=1
    lab=M('jarlabel','#e9dfc2',.62); a=np.linspace(-1.05,1.05,40); r=JB+.0026; V=[(r*math.sin(q),-r*math.cos(q),z) for z in (.040,.112) for q in a]; k=len(a); lb=meshobj('jar_label',V,[(i,i+1,i+1+k,i+k) for i in range(k-1)],lab,C,R); lb.rotation_euler.z=math.pi     # the paper label looks away from the lens in the close shots
    red=M('labelred','#b5341f',.6); lb2=meshobj('jar_label2',[(r*1.002*math.sin(q),-r*1.002*math.cos(q),z) for z in (.094,.106) for q in a],[(i,i+1,i+1+k,i+k) for i in range(k-1)],red,C,R); lb2.rotation_euler.z=math.pi; lb3=meshobj('jar_label3',[(r*1.002*math.sin(q),-r*1.002*math.cos(q),z) for z in (.046,.054) for q in a],[(i,i+1,i+1+k,i+k) for i in range(k-1)],red,C,R); lb3.rotation_euler.z=math.pi
    return R
def oil(): 
    """a unit column of oil with the jar's inner shape; scale z = height"""
    C=coll('oil'); R=empty('oil',(0,0,0),C); m=clear('oilm',(.93,.80,.34),(.62,.40,.05),.8,.02,1.6); r=JB-.0015
    o=lathe('oil_b',[(0,.0),(.050,.0),(.062,.05),(r,.16),(r,.97),(r-.0015,1.0),(0,1.0)],m,C,R,64); return R
def pickle(L=.112,r=.0158):
    """bumpy, slightly bent, lies along its own X"""
    C=coll('pickle'); R=empty('pickle',(0,0,0),C); n,k=120,56; u=np.linspace(-1,1,n); q=np.linspace(0,2*np.pi,k,endpoint=False); rng=np.random.default_rng(7); prof=r*np.clip(1-np.abs(u)**3.4,0,1)**.5*(1+.07*np.sin(u*3+.6)); U,Q=np.meshgrid(u,q,indexing='ij')
    B=np.zeros_like(U)
    for _ in range(150): a,b=rng.uniform(-.93,.93),rng.uniform(0,2*np.pi); d=np.hypot((U-a)*L/2,((Q-b+np.pi)%(2*np.pi)-np.pi)*r); B+=rng.uniform(.0006,.0015)*np.exp(-(d/rng.uniform(.0016,.0030))**2)
    B+=.0006*np.cos(Q*7+U*2); Rr=prof[:,None]+B*np.clip(prof[:,None]/r*1.6,0,1); X=U*L/2; Y=Rr*np.cos(Q)+.007*(1-U**2); Z=Rr*np.sin(Q); V=np.stack([X,Y,Z],-1).reshape(-1,3); F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(n-1) for j in range(k)]
    m=M('pickleskin','#465a12',.24,mottle=.45,mscale=60,coat=.7,subs=.25); wl.fix_normals(meshobj('pickle_b',V,F,m,C,R)); cyl('pickle_s',.0026,.006,(L/2+.001,.001,0),M('stem','#6a6a2c',.7),C,R,'x',12,.001); return R
def bottle():
    """olive oil: origin at the grip, spout along +Z"""
    C=coll('bottle'); R=empty('bottle',(0,0,0),C); g=clear('botglass',(.62,.70,.30),(.16,.22,.05),1.); lathe('bt_g',[(0,-.12),(.034,-.12),(.037,-.114),(.037,.03),(.033,.055),(.016,.085),(.0125,.10),(.0125,.140),(.0145,.142),(.0145,.150)],g,C,R,48); lathe('bt_o',[(0,-.115),(.0345,-.115),(.0345,.028),(.030,.052),(0,.052)],clear('oilm',(.93,.80,.34),(.62,.40,.05),.8,.02,1.6),C,R,40); lathe('bt_l',[(.0376,-.085),(.0376,.005)],M('botlab','#efe6d0',.6),C,R,40); lathe('bt_l2',[(.0379,-.040),(.0379,-.018)],M('botlab2','#4d6b2a',.6),C,R,40); lathe('bt_s',[(.013,.148),(.0105,.156),(.0050,.172),(.0036,.186),(.0028,.186)],M('spout','#b9bcc0',.22,1.),C,R,24); return R
def stream():
    """the thread of oil: a unit tube down -Z"""
    C=coll('stream'); R=empty('stream',(0,0,0),C); P=[(0,0,0),(.0,0,-.2),(0,0,-.5),(0,0,-1)]; m=M('oilrun','#c89a16',.08,coat=1.); lathe('st_b',[(.0030,0),(.0024,-.25),(.0019,-.6),(.0017,-1)],m,C,R,14); return R
def clipboard(word='PICKLE'):
    """origin at the middle; the paper looks along -Y; up is +Z"""
    C=coll('clipboard'); R=empty('clipboard',(0,0,0),C); box('cb_b',(.225,.004,.310),(0,0,0),M('cbwood','#7a4c28',.45,mottle=.15),C,R,.002); box('cb_p',(.200,.0012,.270),(0,-.0030,-.010),M('paper','#f1ece0',.85),C,R,0); box('cb_c',(.085,.012,.030),(0,-.006,.142),M('clipm','#b9bcc0',.25,1.),C,R,.004); ink=M('ink','#1a2030',.7); red=M('labelred','#b5341f',.6); box('cb_h',(.200,.0004,.030),(0,-.0038,.098),red,C,R,0)
    for i,z in enumerate((.060,.044,-.075,-.091,-.107,-.123)): box(f'cb_l{i}',(.165 if i%3 else .12,.0004,.0022),(-.0 if i%3 else -.022,-.0038,z),M('rule','#a8a294',.9),C,R,0)
    fo=os.path.join(os.path.dirname(os.path.abspath(__file__)),'PatrickHand.ttf'); t=text('cb_w',word,.060,(0,-.0040,-.010),(math.pi/2,0,0),ink,C,R,.0002,fo if os.path.exists(fo) else None); t.data.offset=.0009; return R
def pen():
    C=coll('pen'); R=empty('pen',(0,0,0),C); cyl('pn_b',.0042,.125,(0,0,.055),M('penb','#22324e',.3,coat=.4),C,R,n=16,bev=.001); cyl('pn_t',.0010,.012,(0,0,-.013),M('clipm','#b9bcc0',.25,1.),C,R,n=10,bev=0,r2=.0040); return R
def hammer():
    """origin in the grip, handle along Z, head at the top, face to -Y"""
    C=coll('hammer'); R=empty('hammer',(0,0,0),C); w=M('hhandle','#b5793f',.45,mottle=.15,stretch=(10,10,1),mscale=9); wl.sweep('hm_h',[(0,0,-.11),(0,0,-.05),(0,0,.05),(0,0,.16),(0,0,.235)],wl.ell(.0125,.0165,24),(0,1,0),w,C,R,False,[1.12,1.0,1.08,.80,.72]); s=M('steel','#8d9196',.28,1.); cyl('hm_n',.0165,.050,(0,-.030,.235),s,C,R,'y',28,.003); cyl('hm_f',.0195,.024,(0,-.064,.235),s,C,R,'y',28,.003); box('hm_e',(.028,.034,.034),(0,.004,.235),s,C,R,.005)
    for g in(-1,1): wl.sweep(f'hm_c{g}',[(g*.004,.016,.236),(g*.007,.045,.238),(g*.011,.072,.228),(g*.014,.092,.208)],wl.ell(.0065,.0070,14),(0,0,1),s,C,R,False,[1.3,1.1,.9,.35])
    return R
def cup():
    C=coll('cup'); R=empty('cup',(0,0,0),C); p=M('teapot','#e8dcc0',.12,coat=.7); lathe('cu_b',[(0,.004),(.020,.003),(.022,0),(.025,.002),(.034,.022),(.040,.052),(.0405,.054),(.0385,.053),(.032,.022),(.022,.008),(0,.007)],p,C,R,40); lathe('cu_t',[(0,.043),(.0372,.043)],M('tea','#6b2c0c',.05,coat=.6),C,R,40); tube('cu_h',[(.037,0,.045),(.058,0,.043),(.060,0,.024),(.034,0,.016)],.0036,p,C,R); return R
def saucer():
    C=coll('saucer'); R=empty('saucer',(0,0,0),C); lathe('sa_b',[(0,.004),(.030,.003),(.034,0),(.040,.002),(.068,.012),(.069,.014),(.040,.006),(0,.007)],M('teapot','#e8dcc0',.12,coat=.7),C,R,48); return R
def fork():
    """origin in the grip, tines to +Z"""
    C=coll('fork'); R=empty('fork',(0,0,0),C); s=M('silver','#c9ccd0',.18,1.); wl.sweep('fk_h',[(0,0,-.10),(0,0,-.02),(0,0,.05),(0,.004,.075)],wl.ell(.0060,.0016,14,3),(0,1,0),s,C,R,False,[1.2,.9,.5,.9]); [wl.sweep(f'fk_{i}',[(0,.004,.074),((i-1)*.0062,.005,.086),((i-1)*.0066,.002,.128)],wl.ell(.0013,.0011,8),(0,1,0),s,C,R) for i in range(3)]; return R
def table_things():
    """small things that stay on the table"""
    C=coll('table_things'); e=empty('napkins',(.27,-.02,.901),C); box('nk_b',(.11,.075,.10),(0,0,.05),M('steel','#8d9196',.28,1.),C,e,.008); box('nk_p',(.095,.02,.10),(0,0,.058),M('paper','#f1ece0',.85),C,e,.004)
    R=empty('lidrest',(-.22,-.33,.901),C); lathe('lr_b',[(0,.0),(.046,.0),(.048,.002),(.048,.014),(.046,.016),(.046,.003),(0,.0025)],M('lid#d8b04a','#d8b04a',.3,.6),C,R,48); return C
