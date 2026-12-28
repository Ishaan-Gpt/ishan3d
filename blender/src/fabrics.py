"""Cloth, leather, rubber, metal for the wardrobe. fabric(name, colour, kind, info, light) -> material
Every piece carries: UVMap (u = part of the way round, v = metres up), 'rest' (where the point is at rest), 'tailoring' (tops: height, way down the arm, is it arm; trousers: distance to seam, height, distance to fly)."""
import sys; from where import WORK,SRC; from lib import *; import numpy as np
class F_:
    def __init__(s,name,info):
        s.m=bpy.data.materials.new(name); s.t=NT(s.m); s.uv=s.t.n('UVMap',uv_map='UVMap'); sx=s.t.n('SeparateXYZ',{0:s.uv.outputs[0]}); per=info.get('per',1.); s.u=s.M('MULTIPLY',sx.outputs[0],per); s.v=sx.outputs[1]; at=s.t.n('Attribute',attribute_name='rest'); s.rest=at.outputs['Vector']; r=s.t.n('SeparateXYZ',{0:s.rest}); s.x,s.y,s.z=r.outputs[0],r.outputs[1],r.outputs[2]; ta=s.t.n('Attribute',attribute_name='tailoring'); q=s.t.n('SeparateXYZ',{0:ta.outputs['Vector']}); s.k=(q.outputs[0],q.outputs[1],q.outputs[2])
        if info.get('sleeveuv'):   # sleeves have their own picture coordinates; the seam between the two is a clean line
            s2=s.t.n('SeparateXYZ',{0:s.t.n('UVMap',uv_map='UVsleeve').outputs[0]}); on=s.step(s.k[2],.495,.505); s.u=s.M('ADD',s.M('MULTIPLY',s.u,s.M('SUBTRACT',1.,on)),s.M('MULTIPLY',s2.outputs[0],on)); s.v=s.M('ADD',s.M('MULTIPLY',s.v,s.M('SUBTRACT',1.,on)),s.M('MULTIPLY',s2.outputs[1],on)); s.seam=s.near(s.k[2],.5,.012,.012)
        else: s.seam=None
    def M(s,op,a,b=0.,c=None): 
        d={0:a,1:b}; c is not None and d.update({2:c}); return s.t.n('Math',d,operation=op).outputs[0]
    def step(s,x,lo,hi,a=0.,b=1.): return s.t.n('MapRange',{'Value':x,'From Min':lo,'From Max':hi,'To Min':a,'To Max':b}).outputs[0]
    def near(s,x,at,w,soft=.0004): return s.step(s.M('ABSOLUTE',s.M('SUBTRACT',x,at)),w+soft,w-soft)
    def noise(s,sc,det=2.,vec=None): return s.t.n('TexNoise',{'Vector':s.rest if vec is None else vec,'Scale':sc,'Detail':det}).outputs[0]
    def sin(s,x,f): return s.M('SINE',s.M('MULTIPLY',x,f*2*math.pi))
    def mix(s,f,a,b): 
        n=s.t.n('Mix',data_type='RGBA'); [s.t.t.links.new(x,n.inputs[i]) if hasattr(x,'is_output') else setattr(n.inputs[i],'default_value',(*x,1) if i>0 else x) for i,x in ((0,f),(6,a),(7,b))]; return n.outputs[2]
    def scale(s,c,k): return s.t.n('VectorMath',{0:c,'Scale':k},operation='SCALE').outputs[0]
    def done(s,col,h,rough=.85,sheen=.2,tint=(1,1,1),strength=.5,dist=.0006,spec=.3,**kw):
        ins={'Base Color':col,'Roughness':rough,'Sheen Weight':sheen,'Sheen Roughness':.45,'Sheen Tint':tint,'Specular IOR Level':spec,**kw}
        if h is not None and s.seam is not None: h=s.M('SUBTRACT',h,s.M('MULTIPLY',s.seam,2.5))
        if h is not None: ins['Normal']=s.t.n('Bump',{'Height':h,'Strength':strength,'Distance':dist}).outputs[0]
        s.t.out(s.t.n('BsdfPrincipled',ins).outputs[0]); return s.m
def fabric(name,col,kind,info=None,light=False):
    info=info or {}; f=F_(name,info); M=f.M; add=lambda *a:a[0] if len(a)==1 else M('ADD',a[0],add(*a[1:])); mul=lambda a,b:M('MULTIPLY',a,b); lo_=f.noise(9.,3.); wear=f.step(lo_,.3,.7,.86,1.12); tint=tuple(np.clip(np.array(col)*3+.2,0,1)); c0=f.scale(col,wear)
    if kind in('gold','metal'): f.t.out(f.t.n('BsdfPrincipled',{'Base Color':col,'Roughness':.24,'Metallic':1.}).outputs[0]); return f.m
    if kind=='plastic': f.t.out(f.t.n('BsdfPrincipled',{'Base Color':col,'Roughness':.30,'Coat Weight':.3}).outputs[0]); return f.m
    if kind=='leather': no=f.noise(70.,4.); vo=f.t.n('TexVoronoi',{'Vector':f.rest,'Scale':750.}).outputs[0]; return f.done(f.scale(col,f.step(no,.3,.7,.75,1.25)),None if light else add(mul(vo,.5),mul(no,1.6)),.34,0.,strength=.25,dist=.0008,spec=.5)
    if kind=='rubber': no=f.noise(60.,3.); return f.done(f.scale(col,f.step(no,.3,.7,.85,1.2)),None if light else no,.55,0.,strength=.12,dist=.0008,spec=.45)
    if kind=='argyle':
        W_,H_=.094,.140; a=M('ADD',mul(f.u,1/W_),mul(f.v,1/H_)); b=M('SUBTRACT',mul(f.u,1/W_),mul(f.v,1/H_)); par=lambda x:M('FLOORED_MODULO',M('FLOOR',x),2.); pa,pb=par(a),par(b); one=mul(pa,pb); two=mul(M('SUBTRACT',1.,pa),M('SUBTRACT',1.,pb)); c=f.mix(one,col,info.get('c1',(.024,.040,.085))); c=f.mix(two,c,info.get('c2',(.50,.42,.29))); ln=lambda x:f.near(M('FRACT',x),.5,.020,.004); c=f.mix(M('MAXIMUM',ln(a),ln(b)),c,info.get('c3',(.32,.040,.030)))
        band=f.step(f.k[0],info['hem']+.0565,info['hem']+.0555); band=mul(band,f.step(f.k[2],.6,.5)); cf=mul(f.step(f.k[1],info['arm']-.0565,info['arm']-.0555),f.step(f.k[2],.4,.5)); band=M('MAXIMUM',band,cf); c=f.mix(band,c,tuple(np.array(info.get('c1',(.024,.040,.085)))*1.)); s1=f.sin(f.u,190.); st=f.sin(M('ADD',f.v,mul(M('ABSOLUTE',s1),.0011)),230.); rib=f.sin(f.u,150.); h=add(mul(M('ADD',s1,mul(st,.6)),M('SUBTRACT',1.,band)),mul(rib,mul(band,2.4)),mul(f.noise(700.,2.),.8)); sh=f.step(M('ADD',mul(s1,M('SUBTRACT',1.,band)),mul(rib,mul(band,1.6))),-1.6,.8,.62,1.05); c=f.scale(f.scale(c,sh),wear); return f.done(c,None if light else h,.9,.30,(.9,.85,.75),strength=.7,dist=.0009)
    if kind in('cotton','jersey'):
        k=520. if kind=='cotton' else 420.; h=add(f.sin(f.u,k),f.sin(f.v,k),mul(f.noise(500.,2.),1.2)); return f.done(c0,None if light else h,.82,.12 if kind=='cotton' else .22,tint,strength=.22,dist=.0004)
    if kind=='suiting':
        n1=f.noise(1500.,2.); h=add(mul(f.sin(f.u,480.),.5),mul(f.sin(f.v,480.),.5),n1); return f.done(f.scale(c0,f.step(n1,.3,.7,.86,1.14)),None if light else h,.84,.35,tint,strength=.35,dist=.0005)
    if kind=='silk':
        d=M('ADD',mul(f.u,.080),f.v); st=f.near(M('FRACT',mul(d,1/.034)),.5,.16,.02); st2=f.near(M('FRACT',mul(d,1/.034)),.5,.05,.02); c=f.mix(st,col,info.get('c1',(.030,.035,.085))); c=f.mix(st2,c,info.get('c2',(.55,.50,.40))); h=f.sin(d,1400.); return f.done(c,None if light else h,.42,.25,(.9,.8,.8),strength=.2,dist=.0003,spec=.5)
    if kind=='webbing': h=add(mul(f.sin(f.v,420.),1.),mul(f.sin(f.uv.outputs[0] if False else f.u,14.),.6)); return f.done(c0,None if light else h,.7,.15,tint,strength=.4,dist=.0006)
    if kind=='breton':      # a knitted tee with stripes: fine ribs, small stitches, a plain hem
        P_=info.get('pitch',.034); on_=f.step(f.k[2],.495,.505); y_=M('ADD',mul(f.z,M('SUBTRACT',1.,on_)),mul(f.k[1],on_)) if 'hem' in info else f.v; q=M('FRACT',mul(M('SUBTRACT',y_,info.get('phase',0.)),1/P_)); st=f.near(q,.5,info.get('wide',.17),.02); wb=mul(M('SUBTRACT',f.noise(140.,2.),.5),.0); nk_=info.get('neck'); st=st if not nk_ else mul(st,f.step(M('ADD',M('POWER',M('ABSOLUTE',M('DIVIDE',f.x,nk_[0])),2.),M('POWER',M('ABSOLUTE',M('DIVIDE',M('SUBTRACT',f.y,nk_[1]),nk_[2])),2.)),1.0,1.03)); st=st if not nk_ else mul(st,f.step(f.z,1.470,1.468)); c=f.mix(st,col,info.get('c1',(.62,.56,.44))); s1=f.sin(f.u,165.); st_=f.sin(M('ADD',f.v,mul(M('ABSOLUTE',s1),.0012)),240.); h=add(s1,mul(st_,.7),mul(f.noise(700.,2.),.9)); sh=mul(f.step(s1,-1.,.6,.66,1.06),f.step(st_,-1.,1.,.90,1.05)); c=f.scale(f.scale(c,sh),wear); return f.done(c,None if light else h,.9,.30,(.95,.85,.75),strength=.75,dist=.0009)
    if kind=='gingham':     # woven check
        P_=info.get('pitch',.016); a=f.near(M('FRACT',mul(f.u,1/P_)),.5,.25,.03); b=f.near(M('FRACT',mul(f.v,1/P_)),.5,.25,.03); c=f.mix(mul(M('ADD',a,b),.5),info.get('c1',(.74,.73,.69)),col); wv=mul(f.sin(f.u,420.),f.sin(f.v,420.)); sl=f.noise(260.,3.); h=add(wv,mul(sl,1.4)); return f.done(f.scale(f.scale(c,f.step(sl,.3,.7,.90,1.08)),wear),None if light else h,.85,.18,(.9,.9,.95),strength=.45,dist=.0006)
    if kind=='canvas':      # heavy apron cloth: thick and thin threads both ways
        v3=lambda a,b:f.t.n('CombineXYZ',{0:mul(f.u,a),1:mul(f.v,b),2:0.}).outputs[0]; n1=f.noise(1.,2.,v3(420.,14.)); n2=f.noise(1.,2.,v3(14.,420.)); wv=mul(f.sin(f.u,300.),f.sin(f.v,300.)); t_=M('ADD',n1,n2); h=add(mul(t_,2.2),mul(wv,.8)); return f.done(f.scale(f.scale(col,f.step(t_,.75,1.25,.66,1.22)),wear),None if light else h,.88,.2,tint,strength=.65,dist=.0008)
    if kind=='cable':       # hand knitted jumper: twisted cables between columns of small stitches, ribbed ends
        W_=info.get('pitch',.056); x=M('SUBTRACT',mul(M('FRACT',mul(f.u,1/W_)),W_),W_/2); ph=mul(f.v,2*math.pi/.050); sw=mul(M('SINE',ph),.0060); co=M('COSINE',ph); bump=lambda c_,w_:M('SQRT',M('MAXIMUM',M('SUBTRACT',1.,M('POWER',M('DIVIDE',M('ABSOLUTE',M('SUBTRACT',x,c_)),w_),2.)),0.)); A_=mul(bump(sw,.0062),M('ADD',1.,mul(co,.35))); B_=mul(bump(M('MULTIPLY',sw,-1.),.0062),M('SUBTRACT',1.,mul(co,.35))); cb=M('MAXIMUM',A_,B_); side=M('MAXIMUM',bump(.0185,.0030),bump(-.0185,.0030)); cb=M('MAXIMUM',cb,mul(side,.75)); s1=f.sin(f.u,210.); moss=mul(s1,f.sin(f.v,170.)); inn=f.step(M('ABSOLUTE',x),.0125,.0145,0.,1.); st=f.sin(M('ADD',f.v,mul(M('ABSOLUTE',x),.6)),235.)
        band=M('MAXIMUM',mul(f.step(f.k[0],info['hem']+.0565,info['hem']+.0555),f.step(f.k[2],.6,.5)),mul(f.step(f.k[1],info['arm']-.0565,info['arm']-.0555),f.step(f.k[2],.4,.5))); no_=M('SUBTRACT',1.,band); rib=f.sin(f.u,130.); body=add(mul(cb,3.4),mul(st,mul(cb,.30)),mul(moss,mul(inn,.8))); h=add(mul(body,no_),mul(rib,mul(band,1.5)),mul(f.noise(650.,2.),.9)); ao=add(mul(M('ADD',mul(f.step(cb,0.,.75,0.,1.),1.),mul(inn,.55)),no_),mul(f.step(rib,-1.,.5,0.,1.),band)); c=f.scale(f.scale(f.scale(col,f.step(ao,0.,.9,.50,1.05)),f.step(f.noise(900.,2.),.3,.7,.88,1.1)),wear); return f.done(c,None if light else h,.92,.40,(.95,.88,1.),strength=.85,dist=.0014)
    if kind in('wool','twill','turnout'):
        n1,n2=f.noise(900.,2.),f.noise(2600.,1.); fr={'wool':620.,'twill':520.,'turnout':330.}[kind]; tw=f.sin(M('ADD',mul(f.u,1.),f.v),fr); h=add(mul(tw,.5 if kind=='wool' else .9),n1,n2); mottled={'wool':(.62,1.55),'twill':(.80,1.22),'turnout':(.84,1.16)}[kind]; c=f.scale(f.scale(col,f.step(M('ADD',mul(n2,.6),mul(n1,.4)),.35,.65,*mottled)),wear)
        tr='bands' not in info or name.endswith('trousers'); hgt=f.k[1] if name.endswith('trousers') else f.k[0]
        if name.endswith('trousers'):
            g1=f.step(f.k[0],0.,.0016,1.,0.); g2=f.near(f.k[0],.0062,.0007); g3=f.step(f.k[2],0.,.0009,1.,0.); dash=f.step(f.sin(f.z,366.),-.3,.1); h=M('SUBTRACT',h,add(mul(g1,5.),mul(add(g2,g3),M('ADD',mul(dash,1.6),.4)))); c=f.scale(c,f.step(g1,0.,1.,1.,.45))
        ro=.9
        if info.get('diag'): dg=f.sin(M('ADD',f.z,mul(M('ADD',f.x,mul(f.y,.7)),.8)),info['diag']); sl=f.noise(1.,3.,f.t.n('VectorMath',{0:f.rest,1:(260.,260.,30.)},operation='MULTIPLY').outputs[0]); h=M('ADD',h,add(mul(dg,1.5),mul(sl,2.0))); c=f.scale(f.scale(c,f.step(dg,-1.,.7,.72,1.08)),f.step(sl,.3,.7,.80,1.20))
        if info.get('grid'): g_=info['grid']; gr=M('MAXIMUM',f.near(M('FRACT',mul(f.u,1/g_)),.5,.055,.03),f.near(M('FRACT',mul(f.v,1/g_)),.5,.055,.03)); h=M('ADD',h,mul(gr,2.6)); c=f.scale(c,f.step(gr,0.,1.,.90,1.55))
        if info.get('bands'):
            silver=lime=None
            def B(x,at,on=None):
                nonlocal silver,lime
                a_=f.near(x,at,.0125); b_=f.near(x,at,.026); 
                if on is not None: a_,b_=mul(a_,on),mul(b_,on)
                silver=a_ if silver is None else M('MAXIMUM',silver,a_); lime=b_ if lime is None else M('MAXIMUM',lime,b_)
            body=f.step(f.k[2],.55,.45) if not name.endswith('trousers') else None
            for z in info['bands']: B(hgt,z,body)
            if info.get('sleevebands'): B(f.k[1],info['arm']-.105,f.step(f.k[2],.45,.55))
            tape=M('ADD',f.sin(f.u,150.),f.sin(f.v,150.)); c=f.mix(lime,c,(.50,.56,.035)); c=f.mix(silver,c,(.60,.61,.60)); h=M('ADD',mul(h,M('SUBTRACT',1.,lime)),mul(lime,M('ADD',3.5,mul(tape,.25)))); ro=f.step(silver,0.,1.,.86,.36)
        return f.done(c,None if light else h,ro,.30 if kind!='turnout' else .12,tint,strength=.5,dist=.0006 if kind!='turnout' else .0008)
    return f.done(c0,None,.8)
