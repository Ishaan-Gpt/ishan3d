"""Builds one finished head in Blender from settings: his mesh, painted skin, eyes, lashes, brows, tear line, teeth, hair."""
import sys; from where import WORK,SRC
from lib import *; from meshes import ict; from people import PEOPLE,shape,S,expr as faceexpr,_bad as HIDE
import numpy as np, json
from mathutils.bvhtree import BVHTree
D=WORK+'/mh/'; rs=lambda *a:np.random.default_rng(a)
def mesh(name,v,f,mat=None,smooth=True,parent=None):
    m=bpy.data.meshes.new(name); m.from_pydata([tuple(x) for x in np.asarray(v,float).tolist()],[],[list(dict.fromkeys(map(int,x))) for x in f]); o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o)
    if mat: m.materials.append(mat)
    if smooth: m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    if parent: o.parent=parent
    return o
def curves(name,strands,radius,mat,tip=.15,parent=None,tone=None):
    """strands: (n,k,3); radius: number or (n,)"""
    st=np.asarray(strands,np.float32); n,k,_=st.shape; c=bpy.data.hair_curves.new(name); c.add_curves([k]*n); c.position_data.foreach_set('vector',st.ravel())
    r=np.broadcast_to(np.asarray(radius,np.float32).reshape(-1,1),(n,1))*np.interp(np.linspace(0,1,k),[0,.35,1],[1,1,tip]).astype(np.float32)[None]; a=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.broadcast_to(r,(n,k)).astype(np.float32).ravel())
    a=c.attributes.new('surface','FLOAT','CURVE'); a.data.foreach_set('value',(rs(n).uniform(0,1,n) if tone is None else np.asarray(tone)).astype(np.float32)); c.materials.append(mat); o=bpy.data.objects.new(name,c); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def hairmat(name,col,rough=.28,rrough=.35,coat=0.,var=.25,ior=1.45):
    m=bpy.data.materials.new(name); t=NT(m); at=t.n('Attribute',attribute_name='surface'); at.attribute_type='GEOMETRY'; mr=t.n('MapRange',{'Value':at.outputs['Factor'],'To Min':1-var,'To Max':1+var}); c=t.n('VectorMath',{0:col,'Scale':mr.outputs[0]},operation='SCALE')
    h=t.n('BsdfHairPrincipled',{'Color':c.outputs[0],'Roughness':rough,'Radial Roughness':rrough,'Coat':coat}); h.model='CHIANG'; h.parametrization='COLOR'; h.inputs['IOR'].default_value=ior; h.inputs['Color'].default_value=(*col,1); t.t.links.new(c.outputs[0],h.inputs['Color']); t.out(h.outputs[0]); return m
def skinmat(n,tile,bump=1.):
    m=bpy.data.materials.new(f'skin_{n}_{tile}'); t=NT(m); uv=t.n('UVMap',uv_map='skin'); I=lambda k,cs:t.n('TexImage',{'Vector':uv.outputs[0]},image=img(f'{D}sk_{n}_{tile}_{k}.png',cs),extension='EXTEND')
    c=I('col','sRGB'); h=I('hgt','Non-Color'); r=I('rgh','Non-Color'); h.interpolation='Cubic'
    b=t.n('Bump',{'Height':h.outputs[0],'Strength':bump,'Distance':.0012})
    col=c.outputs[0]
    if tile==0:   # the lines of a working face, each kind faded in by the face shapes that cause it, and the blood that rises with effort
        fo=t.n('TexImage',{'Vector':uv.outputs[0]},image=img(f'{D}creases.exr','Non-Color'),extension='EXTEND'); fo.interpolation='Cubic'; se=t.n('SeparateXYZ',{0:fo.outputs[0]}); tot=None
        for k_,nm in enumerate(('frown','lift','smile')):
            am=t.n('Value'); am.name=am.label=nm; am.outputs[0].default_value=0.; mu=t.n('Math',{0:se.outputs[k_],1:am.outputs[0]},operation='MULTIPLY'); tot=mu if tot is None else t.n('Math',{0:tot.outputs[0],1:mu.outputs[0]},operation='ADD')
        b2=t.n('Bump',{'Height':tot.outputs[0],'Strength':1.,'Distance':.0042}); t.t.links.new(b2.outputs[0],b.inputs['Normal']); dk=t.n('MapRange',{'Value':tot.outputs[0],'From Min':-.30,'From Max':0.,'To Min':.72,'To Max':1.}); fl=t.n('Value'); fl.name=fl.label='flush'; fl.outputs[0].default_value=0.
        g_=t.n('Combine'+'XYZ'); ch=[(0,.02),(1,-.30),(2,-.26)]
        for a_,k_ in ch: m_=t.n('Math',{0:fl.outputs[0],1:k_,2:1.},operation='MULTIPLY_ADD'); m2=t.n('Math',{0:m_.outputs[0],1:dk.outputs[0]},operation='MULTIPLY'); t.t.links.new(m2.outputs[0],g_.inputs[a_])
        col=t.n('VectorMath',{0:c.outputs[0],1:g_.outputs[0]},operation='MULTIPLY').outputs[0]
    p=t.n('BsdfPrincipled',{'Base Color':col,'Roughness':r.outputs[0],'Normal':b.outputs[0],'Subsurface Weight':t.n('Math',{0:1.,1:t.n('Attribute',attribute_name='lid').outputs['Fac']},operation='SUBTRACT').outputs[0],'Subsurface Radius':(1.,.34,.17),'Subsurface Scale':.0016,'Subsurface Anisotropy':.8,'Specular IOR Level':.42,'Sheen Weight':.06,'Sheen Roughness':.4,'Coat Weight':.05,'Coat Roughness':.32}); p.subsurface_method='RANDOM_WALK_SKIN'; t.out(p.outputs[0]); return m
def skin_uv():
    """per corner picture coordinates; quads across the seam are kept whole on one chart"""
    from scipy.spatial import cKDTree
    q,uv=S['q'],S['uv']; tile=(uv[:,0]>1).astype(int); c=uv[q]; tq=(tile[q].mean(1)>.5).astype(int); iv,f,vt,ft=ict(); P=[[],[]];T=[[],[]]
    for F,U in zip(f[:11144],ft[:11144]):
        for a,b in zip(F,U): k=int(vt[b][0]>1); P[k].append(iv[a]); T[k].append(vt[b])
    kd=[cKDTree(np.array(p)) for p in P]
    for i in np.where(tile[q].min(1)!=tile[q].max(1))[0]:
        for k in range(4):
            if tile[q[i,k]]!=tq[i]: c[i,k]=T[tq[i]][kd[tq[i]].query(S['mean'][q[i,k]])[1]]
    c=c.copy(); c[...,0]-=tq[:,None]; return c,tq
def sample(v,q,w,n,rng):
    a,b,c,d=(v[q[:,k]] for k in range(4)); A=(np.linalg.norm(np.cross(b-a,c-a),axis=1)+np.linalg.norm(np.cross(c-a,d-a),axis=1))*w; i=rng.choice(len(q),n,p=A/A.sum()); s,t=rng.uniform(size=(2,n,1)); return (a[i]*(1-s)+b[i]*s)*(1-t)+(d[i]*(1-s)+c[i]*s)*t,i
def keyed(o,base,deltas,vals):
    """give a part the same named face shapes as the skin"""
    o.shape_key_add(name='Basis')
    for k,d in deltas.items():
        if np.abs(d).max()>2e-5: sk=o.shape_key_add(name=k); sk.data.foreach_set('co',(base+d).astype(np.float32).ravel()); sk.slider_max=1.5; sk.value=vals.get(k,0.)
def tubes(name,st,rad,mat,deltas,vals,parent=None,tip=.15,m=3):
    """short hairs as thin three-sided tubes, so they can carry face shapes. deltas: name -> (n,1 or k,3)"""
    n,k,_=st.shape; t=np.gradient(st,axis=1); t/=np.maximum(np.linalg.norm(t,axis=2,keepdims=True),1e-12); a=np.cross(t,[0.3,.2,.93]); a/=np.maximum(np.linalg.norm(a,axis=2,keepdims=True),1e-9); b=np.cross(t,a); r=np.broadcast_to(np.asarray(rad).reshape(-1,1),(n,1))*np.interp(np.linspace(0,1,k),[0,.35,1],[1,1,tip])[None]; th=np.arange(m)*2*np.pi/m
    V=(st[:,:,None]+r[:,:,None,None]*(np.cos(th)[None,None,:,None]*a[:,:,None]+np.sin(th)[None,None,:,None]*b[:,:,None])).reshape(-1,3); i=np.arange(n)[:,None,None]*k*m; j=np.arange(k-1)[None,:,None]*m; c=np.arange(m)[None,None]; c2=(c+1)%m; F=np.stack(np.broadcast_arrays(i+j+c,i+j+c2,i+j+m+c2,i+j+m+c),-1).reshape(-1,4); me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',[True]*len(F)); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    if parent: o.parent=parent
    D={q:np.repeat(np.broadcast_to(d,(n,k,3)).reshape(-1,3),m,0) for q,d in deltas.items() if np.abs(d).max()>2e-5}; rest=sum((D[q]*vals.get(q,0.) for q in D),np.zeros_like(V)); me.vertices.foreach_set('co',(V-rest).astype(np.float32).ravel()); keyed(o,V-rest,D,vals); return o
def darkhair(name,col,rough=.42):
    m=bpy.data.materials.new(name); t=NT(m); t.out(t.n('BsdfPrincipled',{'Base Color':col,'Roughness':rough,'Specular IOR Level':.35}).outputs[0]); return m
class Head:
    def __init__(s,n,bump=1.,hair=True,clay=None,expr=None,hairbody=None,light=False,fast=False):
        s.hairbody=hairbody; s.light=light; s.fast=fast
        s.n=n; p=s.p=PEOPLE[n]; v,a,_=shape(p); from people import body; s.body,s.joints,s.scale=body(n,p,v); v=s.body[S['keep']].copy(); s.v,s.acc=v,a; s.E=faceexpr(v,a); q=S['q']; names=[str(x) for x in S['names']]; s.root=bpy.data.objects.new(n,None); bpy.context.scene.collection.objects.link(s.root); s.names=names
        s.expr={}; 
        for k,x in (expr or {}).items():
            for m in names:
                if m==k or m in (k+'_L',k+'_R'): s.expr[m]=x
        for sd_ in 'LR':
            if s.expr: b_=s.expr.get('eyeBlink_'+sd_,0.); s.expr['lidcurve_'+sd_]=max(0.,4*b_*(1-b_))
        inside=(S['vis'][q]<=.2).all(1)&(np.abs(S['mean'][q].mean(1)[:,0])<.034)&(S['mean'][q].mean(1)[:,2]<-.012)&(S['mean'][q].mean(1)[:,2]>-.075)&(S['mean'][q].mean(1)[:,1]>-.105)
        c,tq=skin_uv(); fk=~(HIDE[q].any(1)); fk[np.load(D+'mouth_faces.npy')]=False; mats=[skinmat(n,0,bump),skinmat(n,1,bump)] if not clay else [clay,clay]; o=s.head=mesh(n+'_skin',v,q[fk],parent=s.root); me=o.data
        for m in mats: me.materials.append(m)
        me.materials.append(simple(n+'_inmouth',(.16,.03,.025),.35)); me.polygons.foreach_set('material_index',np.where(inside,2,tq)[fk].astype(np.int32)); u=me.uv_layers.new(name='skin'); u.data.foreach_set('uv',c[fk].astype(np.float32).ravel())
        o.shape_key_add(name='Basis')
        for i,m in enumerate(names):
            if s.expr is not None and expr is not None and m not in s.expr: continue
            k=o.shape_key_add(name=m); k.data.foreach_set('co',(v+s.E[i]).astype(np.float32).ravel()); k.slider_max=1.5; k.value=s.expr.get(m,0)
        md=o.modifiers.new('sub','SUBSURF'); md.levels=1; md.render_levels=3; s.now=v+sum((s.E[names.index(m)]*x for m,x in s.expr.items()),0); s.anow=a+sum((S['EA'][names.index(m)]*x for m,x in s.expr.items()),0)
        if not clay: mats[0].node_tree.nodes['smile'].outputs[0].default_value=min(1.,(s.expr.get('mouthSmile_L',0)-.20)*1.4+.3*s.expr.get('noseSneer_L',0))
        s.eyes(clay); s.lashes(); s.mouth()
        L=dict(zip(["eoR","eiR","eiL","eoL"],s.now[S['li'][:4]])); s.centre=[]
        for i,(a_,b_) in enumerate((('eoL','eiL'),('eoR','eiR'))): c_,R_=s.eye[i]; s.centre.append(float(np.arcsin(np.clip(((L[a_]+L[b_])[0]/2-c_[0])/R_,-.35,.35))*1.35)); bpy.data.objects[f'{n}_eye{i}'].rotation_euler=(.085,0,s.centre[i])
        print(n,'eyes turned out, degrees',np.degrees(s.centre).round(1),'down',[round(float(np.degrees(bpy.data.objects[f'{n}_eye{i}'].rotation_euler[0])),1) for i in(0,1)])
        if p.get('hoops'):
            gold=simple('gold',(.83,.56,.20),.18,1.); lb=s.now[S['li'][22]]
            for sg in (1,-1): r_=p['hoops']; bpy.ops.mesh.primitive_torus_add(major_radius=r_,minor_radius=.0010,major_segments=64,minor_segments=12,location=(sg*(abs(lb[0])+.0005),lb[1],lb[2]-r_+.0035),rotation=(0,np.pi/2,sg*.35)); e_=bpy.context.object; e_.parent=s.root; e_.data.materials.append(gold); bpy.ops.object.shade_smooth()
        if not clay: s.brows(); (None if light or fast else s.fuzz())
        if hair:
            if s.p.get('style','bun') in('curls','crew','afro','cropped','fringe','tied'): import hairstyles; hairstyles.style(s)
            else: (s.longhair if s.p.get('style','bun')=='long' else s.hair)()
        if not clay: s.sweater()
    def sweater(s,col=(.115,.010,.022)):
        """rolled-neck knit, cut cleanly from the body's own surface"""
        import bmesh; from people import body; b,J,sc=s.body,s.joints,s.scale; Q=np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4).astype(int); s.body,s.joints=b,J
        n=np.zeros_like(b); a=np.cross(b[Q[:,2]]-b[Q[:,0]],b[Q[:,3]]-b[Q[:,1]]); [np.add.at(n,Q[:,k],a) for k in range(4)]; n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12); chin=s.v[S['li'][18]]; neck=b[(b[:,2]<chin[2]-.045)&(b[:,2]>chin[2]-.055)&(np.abs(b[:,0])<.09)]; cy=neck[:,1].mean()
        mt=bpy.data.materials.new('knit'); t=NT(mt); g=t.n('TexCoord'); sx=t.n('SeparateXYZ',{0:g.outputs['Object']}); y_=t.n('Math',{0:sx.outputs[1],1:cy},operation='SUBTRACT'); an=t.n('Math',{0:sx.outputs[0],1:y_.outputs[0]},operation='ARCTAN2'); ribs=t.n('Math',{0:an.outputs[0],1:46.},operation='MULTIPLY'); sn=t.n('Math',{0:ribs.outputs[0]},operation='SINE'); zz=t.n('Math',{0:sx.outputs[2],1:1500.},operation='MULTIPLY'); s2=t.n('Math',{0:zz.outputs[0]},operation='SINE'); m2=t.n('Math',{0:s2.outputs[0],1:.22},operation='MULTIPLY'); ad=t.n('Math',{0:sn.outputs[0],1:m2.outputs[0]},operation='ADD'); no=t.n('TexNoise',{'Vector':g.outputs['Object'],'Scale':900.}); a3=t.n('Math',{0:ad.outputs[0],1:no.outputs[0]},operation='ADD'); bp=t.n('Bump',{'Height':a3.outputs[0],'Strength':.7,'Distance':.0009}); cr=t.n('MapRange',{'Value':sn.outputs[0],'From Min':-1.,'From Max':.6,'To Min':.45,'To Max':1.}); cv=t.n('VectorMath',{0:col,'Scale':cr.outputs[0]},operation='SCALE'); t.out(t.n('BsdfPrincipled',{'Base Color':cv.outputs[0],'Roughness':.85,'Normal':bp.outputs[0],'Sheen Weight':.35,'Sheen Roughness':.5,'Sheen Tint':(1.,.75,.75)}).outputs[0])
        mb=bpy.data.materials.new('knitbody'); t=NT(mb); g=t.n('TexCoord'); w1=t.n('TexWave',{'Vector':g.outputs['Object'],'Scale':95.,'Distortion':.4,'Detail':1.}); w1.bands_direction='X'; w2=t.n('TexWave',{'Vector':g.outputs['Object'],'Scale':150.,'Distortion':.8}); w2.bands_direction='Z'; mm=t.n('Math',{0:w2.outputs[1],1:.45},operation='MULTIPLY'); ad=t.n('Math',{0:w1.outputs[1],1:mm.outputs[0]},operation='ADD'); bp=t.n('Bump',{'Height':ad.outputs[0],'Strength':.55,'Distance':.0008}); cr=t.n('MapRange',{'Value':w1.outputs[1],'To Min':.62,'To Max':1.}); cv=t.n('VectorMath',{0:col,'Scale':cr.outputs[0]},operation='SCALE'); t.out(t.n('BsdfPrincipled',{'Base Color':cv.outputs[0],'Roughness':.85,'Normal':bp.outputs[0],'Sheen Weight':.35,'Sheen Roughness':.5,'Sheen Tint':(1.,.75,.75)}).outputs[0])
        def piece(name,off,hi,lo,thick,mt=mt):
            sel=b[Q].mean(1); F=Q[(sel[:,2]<chin[2]+.05)&(sel[:,2]>lo[1]-.06)]; ids=np.unique(F); mp=-np.ones(len(b),int); mp[ids]=np.arange(len(ids)); o=mesh(name,(b+n*off)[ids],mp[F],mt,parent=s.root); bm=bmesh.new(); bm.from_mesh(o.data)
            for (tilt,z0),up in ((hi,1),(lo,-1)):
                if z0 is None: continue
                no_=Vector((0,-tilt*up,1*up)).normalized(); geom=bm.verts[:]+bm.edges[:]+bm.faces[:]; bmesh.ops.bisect_plane(bm,geom=geom,plane_co=(0,cy,z0),plane_no=no_,clear_outer=True)
            # only the part round the neck, not the chin
            bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); so=o.modifiers.new('so','SOLIDIFY'); so.thickness=thick; so.offset=1; o.modifiers.new('su','SUBSURF').render_levels=2; return o
        z=chin[2]; piece(s.n+'_sweater',.0030,(.12,z-.027),(0,-.62*sc-.0),.0022,mb); piece(s.n+'_collar',.0072,(.10,z-.0195),(.22,z-.060),.0036)
    def part(s,lo,hi): return s.anow[lo-11248:hi-11248]
    def eyes(s,clay=None):
        n=s.n; s.eye=[]
        for i,(lo,hi) in enumerate(((21451,22221),(23021,23791))):
            e=s.acc[lo-11248:hi-11248]; A=np.c_[2*e,np.ones(len(e))]; x=np.linalg.lstsq(A,(e**2).sum(1),rcond=None)[0]; c=x[:3]; R=float(np.sqrt(x[3]+c@c)); s.eye.append((c,R))
            print(n,'eye',i,c.round(4),'R mm',round(R*1000,2)); piv=bpy.data.objects.new(f'{n}_eye{i}',None); bpy.context.scene.collection.objects.link(piv); piv.parent=s.root; piv.location=c
            k=R/.012; rl=s.p.get('iris_r',6.25); m=96; ys=lambda r:np.sqrt(np.maximum((12*k)**2-r**2,0)); yc=ys(rl)-np.sqrt(7.8**2-rl**2)
            def lathe(rs_,ys_): 
                th=np.linspace(0,2*np.pi,m,endpoint=False); V=np.array([[r*np.cos(t),-y,r*np.sin(t)] for r,y in zip(rs_,ys_) for t in th])*1e-3; F=[[j*m+a,j*m+(a+1)%m,(j+1)*m+(a+1)%m,(j+1)*m+a] for j in range(len(rs_)-1) for a in range(m)]; return V,F
            th=np.linspace(np.arcsin(rl/(12*k)),np.pi*.86,46); r1=12*k*np.sin(th); y1=12*k*np.cos(th)
            V,F=lathe(np.r_[rl*.99,r1],np.r_[y1[0]-.25,y1]); w=mesh(f'{n}_white{i}',V,F,parent=piv); uv=w.data.uv_layers.new(name='w'); lv=np.empty(len(w.data.loops),np.int32); w.data.loops.foreach_get('vertex_index',lv); a=(lv%m)/m; b=(lv//m)/46.; fa=np.arange(len(lv))//4; a=np.where((a<.02)&(np.isin(fa,fa[(a>.9)])),a+1,a); uv.data.foreach_set('uv',np.c_[a,1-np.clip(b*1.6,0,1)].astype(np.float32).ravel())
            mt=bpy.data.materials.new('white'); t=NT(mt); ti=t.n('TexImage',image=img(f'{D}white_{n}.png')); geo=t.n('TexCoord'); sx=t.n('VectorMath',{0:geo.outputs['Object'],1:(1,0,1)},operation='MULTIPLY'); ln=t.n('VectorMath',{0:sx.outputs[0]},operation='LENGTH'); mr=t.n('MapRange',{'Value':ln.outputs['Value'],'From Min':rl*1e-3*.98,'From Max':rl*1e-3*1.10,'To Min':.30,'To Max':1.}); mr.interpolation_type='SMOOTHSTEP'; hc=t.n('TexCoord',object=s.root); sz=t.n('SeparateXYZ',{0:hc.outputs['Object']}); lid=t.n('MapRange',{'Value':sz.outputs[2],'From Min':float(c[2])+.0005,'From Max':float(c[2])+.0058,'To Min':.80,'To Max':.34}); lid.interpolation_type='SMOOTHSTEP'; m3=t.n('Math',{0:mr.outputs[0],1:lid.outputs[0]},operation='MULTIPLY'); m4=t.n('Math',{0:m3.outputs[0],1:s.p.get('white',1.)},operation='MULTIPLY'); bk_=t.n('Value'); bk_.name='blinkshade'; bk_.outputs[0].default_value=0.; b2_=t.n('Math',{0:bk_.outputs[0],1:-.55,2:1.},operation='MULTIPLY_ADD'); m4=t.n('Math',{0:m4.outputs[0],1:b2_.outputs[0]},operation='MULTIPLY'); mu=t.n('VectorMath',{0:ti.outputs[0],'Scale':m4.outputs[0]},operation='SCALE'); bs=t.n('BsdfPrincipled',{'Base Color':mu.outputs[0],'Roughness':.35,'Subsurface Weight':.6,'Subsurface Radius':(1,.4,.3),'Subsurface Scale':.0012,'Specular IOR Level':.2}); t.out(bs.outputs[0]); w.data.materials.append(clay or mt)
            rr=np.linspace(0.001,rl*1.02,14); V,F=lathe(rr[::-1],(yc*.0+ys(rl)-.35-.55*np.maximum(1-(rr/rl)**2,0))[::-1]); ir=mesh(f'{n}_iris{i}',V,F,parent=piv); uv=ir.data.uv_layers.new(name='i'); lv=np.empty(len(ir.data.loops),np.int32); ir.data.loops.foreach_get('vertex_index',lv); uv.data.foreach_set('uv',(V[lv][:,[0,2]]/(rl*1e-3*2.04)+.5).astype(np.float32).ravel())
            mi=bpy.data.materials.new('iris'); t=NT(mi); ti=t.n('TexImage',image=img(f'{D}iris_{n}.png')); hc=t.n('TexCoord',object=s.root); sz=t.n('SeparateXYZ',{0:hc.outputs['Object']}); ld_=t.n('MapRange',{'Value':sz.outputs[2],'From Min':float(c[2])-.001,'From Max':float(c[2])+.0056,'To Min':1.,'To Max':.42}); ld_.interpolation_type='SMOOTHSTEP'; bk_=t.n('Value'); bk_.name='blinkshade'; bk_.outputs[0].default_value=0.; b2_=t.n('Math',{0:bk_.outputs[0],1:-.65,2:1.},operation='MULTIPLY_ADD'); b3_=t.n('Math',{0:b2_.outputs[0],1:ld_.outputs[0]},operation='MULTIPLY'); ti=t.n('VectorMath',{0:ti.outputs[0],'Scale':b3_.outputs[0]},operation='SCALE'); bs=t.n('BsdfPrincipled',{'Base Color':ti.outputs[0],'Roughness':.6,'Specular IOR Level':.1}); em=t.n('Emission',{'Color':ti.outputs[0],'Strength':.02}); ad=t.n('AddShader'); t.t.links.new(bs.outputs[0],ad.inputs[0]); t.t.links.new(em.outputs[0],ad.inputs[1]); t.out(ad.outputs[0]); ir.data.materials.append(mi if not clay else simple('dk',(.05,.05,.05)))
            r2=np.linspace(0,rl*1.02,18); cor=yc+np.sqrt(7.8**2-r2**2)+.05; fl_=s.p.get('flatlens'); cor=cor if fl_ is None else np.sqrt(np.maximum((12*k)**2-r2**2,0))+.05+fl_*(1-(r2/r2.max())**2); V,F=lathe(np.r_[r2,(r1+.0)[1:]*1.004],np.r_[cor,(y1*1.004)[1:]]); cr=mesh(f'{n}_wet{i}',V,F,parent=piv); mw=bpy.data.materials.new('wet'); t=NT(mw); f0=t.n('Fresnel',{'IOR':1.38}); fr=t.n('Math',{0:f0.outputs[0],1:.14},operation='MINIMUM'); gl=t.n('BsdfGlossy',{'Roughness':.025,'Color':(1,1,1)}); tr=t.n('BsdfTransparent'); mx=t.n('MixShader',{0:fr.outputs[0]}); t.t.links.new(tr.outputs[0],mx.inputs[1]); t.t.links.new(gl.outputs[0],mx.inputs[2]); lp=t.n('LightPath'); m2=t.n('MixShader',{0:lp.outputs['Is Shadow Ray']}); t.t.links.new(mx.outputs[0],m2.inputs[1]); t.t.links.new(tr.outputs[0],m2.inputs[2]); t.out(m2.outputs[0]); cr.data.materials.append(mw); s.wet=mw
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,radius=R*1.02,location=(c+np.array([0,.0042,0])).tolist()); fl=bpy.context.object; fl.name=f'{n}_flesh{i}'; fl.parent=s.root; fl.data.materials.append(simple('flesh',(.50,.17,.13),.25)); bpy.ops.object.shade_smooth()
        # pink corner of each eye
        pk=bpy.data.materials.new('pinkcorner'); t=NT(pk); t.out(t.n('BsdfPrincipled',{'Base Color':(.62,.235,.20),'Roughness':.16,'Subsurface Weight':.6,'Subsurface Radius':(1,.35,.25),'Subsurface Scale':.0012}).outputs[0]); L=dict(zip(["eoR","eiR","eiL","eoL"],s.now[S['li'][:4]]))
        for a_,sg in (('eiL',1),('eiR',-1)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=1,location=(L[a_]+np.array([sg*.0016,.0030,-.0002])).tolist()); o_=bpy.context.object; o_.scale=(.0024,.0019,.0017); o_.name=f'{n}_corner{a_[-1]}'; o_.parent=s.root; o_.data.materials.append(pk); bpy.ops.object.shade_smooth()
        # tear line and pink corner
        _,f,_,_=ict(); tm=bpy.data.materials.new('tearline'); t=NT(tm); fr=t.n('LayerWeight',{'Blend':.42}); g_=t.n('BsdfGlossy',{'Roughness':.06,'Color':(1,1,1)}); tr_=t.n('BsdfTransparent'); mr_=t.n('MapRange',{'Value':fr.outputs[1],'To Min':.06,'To Max':.26}); mx_=t.n('MixShader',{0:mr_.outputs[0]}); t.t.links.new(tr_.outputs[0],mx_.inputs[1]); t.t.links.new(g_.outputs[0],mx_.inputs[2]); t.out(mx_.outputs[0])
        for lo,hi,a,b in ((24591,24795,24692,24855),(24795,24999,24855,25018)): tr=mesh(n+'_tear',s.acc[lo-11248:hi-11248],(lambda P_,c_:[[x-lo for x in F] for F in f[a:b] if P_[[x-lo for x in F],2].mean()<c_[2]+.0005])(s.acc[lo-11248:hi-11248],min((e_[0] for e_ in s.eye),key=lambda c_:abs(c_[0]-s.acc[lo-11248:hi-11248,0].mean()))),tm,parent=s.root); keyed(tr,s.acc[lo-11248:hi-11248],(lambda fl_:{k_:np.broadcast_to(x_[:,0] if x_.ndim==3 else x_,(hi-lo,3))+(np.array([0,.0022,0]) if k_.startswith('eyeBlink') else 0) for k_,x_ in fl_.items()})(s.follow(s.acc[lo-11248:hi-11248]+sum((S['EA'][s.names.index(m_)][lo-11248:hi-11248]*x_ for m_,x_ in s.expr.items()),0),True)),s.expr); tr.modifiers.new('s','SUBSURF').render_levels=1
    def lashes(s):
        n=s.n; v0,f,vt,ft=ict(); mt=hairmat(n+'_lash',(.004,.003,.0025),.35,.4,var=.1); out=[]; rng=rs(s.p['seed'],1); dl={k_:[] for k_ in s.names}
        for e in range(2):
            for k in range(6):
                fs=25304+540*e+90*k; m={}
                for A,B in zip(f[fs:fs+90],ft[fs:fs+90]):
                    for i,j in zip(A,B): m[i]=vt[j]
                ids=np.array(sorted(m)); u=np.array([m[i] for i in ids]); up_=np.unique(u[:,0].round(3)); vp=np.unique(u[:,1].round(3)); g=np.zeros((len(up_),len(vp)),int)
                for i,(a,b) in zip(ids,u): g[np.argmin(np.abs(up_-a)),np.argmin(np.abs(vp-b))]=i
                P=s.anow[g-11248]; 
                if np.linalg.norm(np.diff(P[:,0],axis=0),axis=1).sum()<np.linalg.norm(np.diff(P[:,-1],axis=0),axis=1).sum()*.0: P=P[:,::-1]
                c=s.eye[e][0]; 
                if np.linalg.norm(P[:,0]-c,axis=1).mean()>np.linalg.norm(P[:,-1]-c,axis=1).mean(): P=P[:,::-1]
                upper=v0[g[:,-1]][:,2].mean()>.0345 if np.linalg.norm(v0[g[:,-1]]-[np.sign(v0[g[0,0],0])*.0318,-.079,.0353],axis=1).mean()<np.linalg.norm(v0[g[:,0]]-[np.sign(v0[g[0,0],0])*.0318,-.079,.0353],axis=1).mean() else v0[g[:,0]][:,2].mean()>.0345; N=48 if upper else 15; x=np.sort(rng.uniform(.02,.98,N))*(P.shape[0]-1); i=np.minimum(x.astype(int),P.shape[0]-2); w=(x-i)[:,None,None]; st=P[i]*(1-w)+P[i+1]*w; L=rng.uniform(.75,1.2,N)[:,None,None]*(s.p.get('lash',1.0) if upper else .7); L=L*(np.interp(np.abs(P[i,0,0]),[.017,.022,.030,.040,.045,.048],[.55,.85,1.05,1.0,.80,.60])[:,None,None] if upper else 1.); grp=rng.integers(0,max(N//4,1),N); st=st+(np.stack([st[grp==j].mean(0) if (grp==j).any() else st[0] for j in range(max(N//4,1))])[grp]-st)*(.35*np.linspace(0,1,st.shape[1])**1.5)[None,:,None]*(np.abs(np.arange(N)-0)*0+1)[:,None,None]*0+st*0; root=st[:,:1]; st=root+(st-root)*L; st[...,2]+=(np.linalg.norm(st-root,axis=2)**2*(35. if upper else 0.)); st+=np.cumsum(rng.normal(size=st.shape),1)*.00006*np.linspace(0,1,st.shape[1])[None,:,None]
                from scipy.spatial import cKDTree; bk_=np.linalg.norm(s.E[s.names.index('eyeBlink_L')]+s.E[s.names.index('eyeBlink_R')],axis=1); ok_=np.where(S['vis']>.3)[0]; dd_,lid_=cKDTree(s.v[ok_]).query(root[:,0],10); lid_=ok_[lid_]; mv_=bk_[lid_]; lw_=np.exp(-(dd_/.0012)**2)+1e-6; lw_=lw_*np.where(mv_>=.9*mv_.max(1,keepdims=True),1,0.) if upper else lw_; lw_=(lw_/lw_.sum(1,keepdims=True))[...,None]
                t=np.linspace(0,1,8)*(st.shape[1]-1); j=np.minimum(t.astype(int),st.shape[1]-2); w8=(t-j)[None,:,None]; out.append(st[:,j]*(1-w8)+st[:,j+1]*w8); flip=np.linalg.norm(s.anow[g-11248][:,0]-P[:,0]).sum()>1e-9
                for q_,k_ in enumerate(s.names):
                    Pd=S['EA'][q_][g-11248].astype(float); 
                    if np.abs(Pd).max()<2e-5 and not k_.startswith('lidcurve'): dl[k_].append(np.zeros((N,8,3))); continue
                    Pd=Pd[:,::-1] if flip else Pd; sd=Pd[i]*(1-w)+Pd[i+1]*w; sd=(s.E[q_][lid_]*lw_).sum(1)[:,None]+(sd-sd[:,:1])*L; dl[k_].append(sd[:,j]*(1-w8)+sd[:,j+1]*w8)
        tubes(n+'_lashes',np.concatenate(out),.000062,darkhair(n+'_lash',(.006,.004,.0035)),{k_:np.concatenate(x) for k_,x in dl.items()},s.expr,s.root,.12)
    def mouth(s):
        n=s.n; _,f,_,_=ict(); mk=lambda a,b,lo,hi:[[x-lo for x in F] for F in f[a:b]]; th=bpy.data.materials.new('teeth'); t=NT(th); b=t.n('BsdfPrincipled',{'Base Color':s.p.get('teeth',(.62,.53,.40)),'Roughness':.24,'Subsurface Weight':.5,'Subsurface Radius':(1,.8,.6),'Subsurface Scale':.0015}); t.out(b.outputs[0]); gm=simple('gum',(.42,.13,.11),.3,0,**{'Subsurface Weight':.6,'Subsurface Radius':(1,.3,.2),'Subsurface Scale':.002})
        sm_=simple(n+'_mouth',(.30,.075,.060),.28,0,**{'Subsurface Weight':.5,'Subsurface Radius':(1,.3,.2),'Subsurface Scale':.002}); sf=[F for F in f[11144:14034] if min(F)>=11248 and max(F)<13295]; so=mesh(n+'_mouthlining',s.acc[:2047],[[x-11248 for x in F] for F in sf],sm_,parent=s.root); keyed(so,s.acc[:2047],{k:S['EA'][i][:2047] for i,k in enumerate(s.names)},s.expr)
        for nm,a,b,lo,hi,m in (('teeth',17006,21496,17039,21451,th),('gums',14034,17006,14062,17039,gm)):
            o=mesh(f'{n}_{nm}',s.acc[lo-11248:hi-11248],mk(a,b,lo,hi),m,parent=s.root); o.shape_key_add(name='Basis')
            for i,k in enumerate(s.names):
                d=S['EA'][i][lo-11248:hi-11248]
                if np.abs(d).max()>1e-5: sk=o.shape_key_add(name=k); sk.data.foreach_set('co',(s.acc[lo-11248:hi-11248]+d).astype(np.float32).ravel()); sk.slider_max=1.5; sk.value=s.expr.get(k,0)
    def follow(s,pts,calm=False):
        """how small things sitting on the skin move with every face shape"""
        from scipy.spatial import cKDTree; ok=np.where((S['vis']>.3)&((np.abs(s.E[s.names.index('eyeBlink_L')][:,2])+np.abs(s.E[s.names.index('eyeBlink_R')][:,2])<.0009) if calm else True))[0]; d,i=cKDTree(s.now[ok]).query(pts,4); w=1/(d+3e-4)**2; w/=w.sum(1,keepdims=True); i=ok[i]; return {k:(s.E[q][i]*w[...,None]).sum(1)[:,None] for q,k in enumerate(s.names)}
    def surface(s): return BVHTree.FromPolygons(s.now.tolist(),S['q'].tolist())
    def brows(s):
        """hairs along the brow bone: rising at the nose, lying outward along the arch"""
        from skin import browline,HW; pts=browline(); d=((S['mean'][None]-pts[:,None])**2).sum(2); d[:,S['vis']<.3]=9; near=d.argmin(1); P=s.now[near]+(pts-S['mean'][near]); B=s.surface(); rng=rs(s.p['seed'],2); out=[]; rad=[]; br=s.p.get('brow',{}); N=int(br.get('count',760))//(4 if s.light else 1); thick=br.get('thick',1.)
        for sd in (0,1):
            L=P[:5][::-1] if sd==0 else P[5:]; dens=np.interp(np.linspace(0,1,50),[0,.10,.4,.80,.94,1],[.22,.8,1,.75,.25,.0]); x=rng.choice(50,N,p=dens/dens.sum())/50+rng.uniform(0,.02,N); x=np.clip(x,0,.999)*4; i=x.astype(int); w=(x-i)[:,None]
            def cat(i,w):
                p0,p1,p2,p3=L[np.maximum(i-1,0)],L[i],L[np.minimum(i+1,4)],L[np.minimum(i+2,4)]; return .5*(2*p1+(p2-p0)*w+(2*p0-5*p1+4*p2-p3)*w*w+(3*p1-p0-3*p2+p3)*w**3)
            c=cat(i,w); t=x/4; tan=cat(i,np.minimum(w+.02,1.02))-c; tan/=np.linalg.norm(tan,axis=1,keepdims=True); hw=np.interp(t,*HW)*1e-3*thick; o=np.clip(rng.normal(size=N)*.55,-1.15,1.15); upv=np.array([0,0,1.])
            root=c+upv*(o*hw)[:,None]; ang=np.interp(t,[0,.1,.3,.6,1],[1.25,.85,.45,.15,.0])-o*np.interp(t,[0,.3,1],[.1,.40,.25])+rng.normal(size=N)*.15; ln=np.interp(t,[0,.2,.7,1],[5.5,8.,7.,4.5])*1e-3*rng.uniform(.6,1.1,N)*br.get('len',1.); st=np.zeros((N,7,3))
            for k in range(N):
                h=B.find_nearest(root[k].tolist()); p=np.array(h[0]); nn=np.array(h[1]); a=ang[k]; lift=rng.uniform(.5,1.2)
                for j in range(7):
                    st[k,j]=p+nn*(.00004+.0005*np.sin(np.pi*min(j/6*.8,1))*lift); dr=tan[k]*np.cos(a)+upv*np.sin(a); dr-=nn*(dr@nn); dr/=np.linalg.norm(dr); a-=.05; h=B.find_nearest((p+dr*ln[k]/6).tolist()); p=np.array(h[0]); nn=np.array(h[1])
            out.append(st); rad.append(np.full(N,.000036*br.get('width',1.)*(2.4 if s.light else 1.))*rng.uniform(.6,1.15,N))
        st=np.concatenate(out); tubes(s.n+'_brows',st,np.concatenate(rad),darkhair(s.n+'_brow',tuple(np.array(s.p.get('browcol',s.p['hair']))*1.25),.5),s.follow(st[:,0]),s.expr,s.root,.2)
    def fuzz(s,N=26000):
        """the near-invisible down on cheeks, jaw, lip and forehead: this is what softens a real face's edge"""
        q=S['q']; c=S['mean'][q].mean(1); vis=S['vis'][q].min(1)>.3; from skin import lipmask; lp=lipmask(S['mean'][None])[0][q].max(1); w=(vis&(c[:,1]<-.005)&(c[:,2]>-.10)&(lp<.05)&(S['ear'][q].mean(1)<.2)).astype(float); e=np.minimum(np.linalg.norm((c-[.0315,-.08,.0345])*[1,1,1.3],axis=1),np.linalg.norm((c-[-.0315,-.08,.0345])*[1,1,1.3],axis=1)); w*=np.clip((e-.017)/.006,0,1); nose=np.exp(-(c[:,0]/.012)**2)*(c[:,2]<.03)*(c[:,2]>-.02); w*=1-.8*nose; w*=.45+.9*np.clip((np.abs(c[:,0])-.03)/.03,0,1); rng=rs(s.p['seed'],6)
        r,i=sample(s.now,q,w,N,rng); a,b,d=(s.now[q[i,j]] for j in(0,1,3)); n=np.cross(b-a,d-a); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12); g=np.c_[np.sign(r[:,0])*.35,np.full(N,.45),np.full(N,-.8)]+rng.normal(size=(N,3))*.25; g-=n*(g*n).sum(1,keepdims=True); g/=np.linalg.norm(g,axis=1,keepdims=True); L=rng.uniform(.0010,.0026,(N,1,1)); u=np.linspace(0,1,4)[None,:,None]
        st=r[:,None]+(g[:,None]*u+n[:,None]*(u*.55-.30*u*u))*L; h=np.array(s.p['hair']); s.fuzzdata=dict(fuzz=st.astype(np.float32),names=np.array(s.names),move=np.stack([x[:,0] for x in s.follow(r).values()]).astype(np.float16),vals=np.array([s.expr.get(k,0.) for k in s.names],np.float32)); curves(s.n+'_fuzz',st,.0000075,hairmat(s.n+'_fuzz',s.p.get('fuzzcol',(.42,.27,.16)),.45,.5,var=.1),.3,s.root)
    def scalp(s):
        from skin import scalpmask; m1=np.fromfile(D+'arr_m1.Uint8Array',np.uint8).reshape(-1,4)[S['keep']]/255.; m=scalpmask(S['mean'][None],m1[None,:,3])[0]; m[S['vis']<.2]=0; return m
    def longhair(s,N=48000,G=1500):
        """parted in the middle, falling over the ears: guides fall along skull, neck and shoulders, the rest follow them"""
        from scipy.spatial import cKDTree
        p=s.p; rng=rs(p['seed'],3); q=S['q']; m=s.scalp(); v=s.now; bb=(s.body if s.hairbody is None else s.hairbody).copy(); hk=S['keep'][S['mean'][:,2]>-.09]; bb[hk]=s.now[S['mean'][:,2]>-.09]; B=BVHTree.FromPolygons(bb.tolist(),np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4).astype(int).tolist()); H=dict(length=.40,volume=1.,wave=.006,front=.5); H.update(p.get('hairset',{})); mt=hairmat(s.n+'_hair',tuple(p['hair']),*p.get('gloss',(.20,.30)),var=.55,ior=p.get('ior',1.45))
        w=np.clip((m[q].mean(1)-.22)/.65,0,1)**1.35; w[(S['ear'][q].mean(1)>.35)]=0; w*=1+1.6*np.exp(-(np.abs(v[q].mean(1)[:,0])/.012)**2)*(v[q].mean(1)[:,2]>.09); w*=1+.8*np.clip((v[q].mean(1)[:,1]-.02)/.04,0,1); K=44; r,_=sample(v,q,w,N+G,rng); top=v[:,2].max(); eyez=s.eye[0][0][2]; chinz=s.now[S['li'][18],2]; mx=H.get('part',.0035)
        px=mx+.0012*np.sin(r[:,1]*260)+.0010*np.sin(r[:,1]*900); px=px+rng.normal(size=len(r))*.026*np.clip((r[:,1]+.050)/.045,0,1); sd=np.where(r[:,0]>px,1.,-1.); L=H['length']*(1.03-.20*rng.beta(1.3,2.6,N+G)); lay=rng.uniform(0,1,N+G)**.8; g=np.zeros((G,K,3)); gf=np.zeros(G,bool)   # gf: this part falls in front of the shoulder
        for k in range(G):
            x=r[k].copy(); h=B.find_nearest(x.tolist()); x=np.array(h[0]); nn=np.array(h[1]); sg=sd[k]; st=L[k]/(K-1); front=np.clip((.02-x[1])/.09,0,1); fb=float(np.clip((.040-x[1])/.05,0,1)); d=nn*.55+np.array([sg*.8*fb,.25,.2-.5*(1-fb)]); d/=np.linalg.norm(d); f_=(rng.uniform(),r[k,1]<H.get('fall',(.030,-.055))[0 if sg<0 else 1]+rng.normal()*.004)[1]; gf[k]=f_
            for j in range(K):
                g[k,j]=x; u=j/(K-1); z=x[2]; ab=np.clip((z-(eyez+.012))/.055,0,1); c=np.array([sg*(1.25*ab*fb+.10*(1-ab)*fb)-(1-fb)*x[0]*2.5*ab,.42*ab+(.10 if z>chinz else 0)*(1-ab),-.35-1.0*(1-ab)])
                if z<chinz+.03: c+=np.array([sg*(.02 if f_ else -.04),(-.55 if f_ else .80),0])*(1 if fb>.3 else np.array([.3,.6,1]))*np.clip((chinz+.03-z)/.05,0,1)*np.clip((z-(chinz-.16))/.05,0,1)
                c[1]+=1.1*np.clip((-.045-r[k,1])/.03,0,1)*np.clip(1-j/9,0,1)*ab; c[2]+=.5*np.clip((-.045-r[k,1])/.03,0,1)*np.clip(1-j/7,0,1)*ab; c/=np.linalg.norm(c); d=.62*d+.38*c; d/=np.linalg.norm(d); x=x+d*st; h=B.find_nearest(x.tolist()); 
                if h[0] is None: continue
                qn,nn=np.array(h[0]),np.array(h[1]); dist=(x-qn)@nn; hm=(.0025+.0035*lay[k]*np.clip((z-(eyez+.06))/.04,0,1)+(.004+.0115*lay[k])*H['volume']*np.clip(j/(5-3.5*np.clip((z-(eyez+.06))/.04,0,1)),0,1)+H.get('crown',0.)*np.clip(j/4,0,1)*np.clip((z-(eyez+.045))/.05,0,1)*(.55+.45*lay[k]))*(1. if z>chinz-.02 else .55); hm=min(hm,.0032+.045*abs(x[0])*(1 if x[1]>-.06 else .8)+.0055*np.clip((x[1]+.055)/.045,0,1)) if z>eyez+.05 else hm if z>chinz-.05 else hm+.0125+.004*lay[k]
                if np.linalg.norm(x-qn)<.04 and dist<hm: x=x+nn*(hm-dist)*(.7); 
                if h[0] is not None and dist>hm and z>eyez-.03: x=x-nn*(dist-hm)*(.75 if z>eyez+.01 else .35)      # hair lies on the skull until it leaves it
                lm_=H.get('side',.070)+.012*lay[k]+H.get('spread',.0)*(np.clip((r[k,1]+.085)/.115,0,1)-.55)
                if x[2]<chinz+.01 and abs(x[0])>lm_: x[0]=sg*(lm_+(abs(x[0])-lm_)*np.interp(x[2],[chinz-.03,chinz+.01],[.25,.9]))   # it falls in front or behind, not out over the shoulders
                # keep the face free
                fx=np.interp(x[2],[chinz-.03,chinz+.02,eyez-.03,eyez+.02,eyez+.05,top],[.040*H.get('face',1),.052*H.get('face',1),.066*H.get('face',1),.066*H.get('face',1),.050*H.get('face',1),0]); 
                if x[1]<-.028 and abs(x[0])<fx: x[0]=sg*(abs(x[0])*.45+fx*.55)
        g[:,2:-2]=(g[:,:-4]+2*g[:,1:-3]+3*g[:,2:-2]+2*g[:,3:-1]+g[:,4:])/9
        # children: carried by the three nearest guides on their side of the parting
        c=r[G:]; out=np.zeros((N,K,3),np.float32); link=np.zeros((N,3),np.uint16); share=np.zeros((N,3),np.float32); u=np.linspace(0,1,K)[None,:,None]
        for sg in (1.,-1.):
            gi=np.where(sd[:G]==sg)[0]; ci=np.where(sd[G:]==sg)[0]; F=np.c_[r[gi]*[1,1,1],lay[gi]*.010]; t=cKDTree(F); dd,ii=t.query(np.c_[c[ci],lay[G:][ci]*.010],3); ww=1/(dd+.0015)**2; ww*=gf[gi][ii]==gf[gi][ii[:,:1]]; ww/=ww.sum(1,keepdims=True); link[ci]=gi[ii]; share[ci]=ww; rel=g[gi]-r[gi][:,None]; mix=(rel[ii]*ww[...,None,None]).sum(1); own=g[gi][ii[:,0]]; k_=np.clip(u*1.6,0,1)*.55; pos=(c[ci][:,None]+mix)*(1-k_)+(own+(c[ci]-r[gi][ii[:,0]])[:,None]*(1-.55*u))*k_
            ph=rng.uniform(0,6.28,len(gi))[ii[:,0]]; wv=np.sin(u[...,0]*L[G:][ci][:,None]*42+ph[:,None])*np.clip(u[...,0]*1.8-.5,0,1)*H['wave']; pos[...,0]+=wv; pos[...,1]+=np.cos(u[...,0]*L[G:][ci][:,None]*37+ph[:,None])*np.clip(u[...,0]*1.8-.5,0,1)*H['wave']*.7; off=rng.normal(size=(len(ci),1,3))*.0022*np.clip(u*4,0,1); wob=np.cumsum(rng.normal(size=pos.shape),1)*.00022*np.clip(u*3,0,1); out[ci]=pos+off+wob
        # locks: wide ones that part from each other lower down, and fine ones inside them that taper to points
        ang=np.arctan2(c[:,0],-(c[:,1]-.0)); key=np.c_[c*[1,1,1],lay[G:]*.012]; uu=np.linspace(0,1,K)
        wan=np.zeros_like(out)
        for cnt,am,st_,ex in ((H.get('locks',420),H.get('lockpull',.62),.10,1.0),(H.get('fine',4200),.72,.02,.8)):
            ce=rng.choice(N,cnt,replace=False); own=cKDTree(key[ce]+(key[ce]-key[ce].mean(0))*0).query(key)[1]; other=sd[G:]!=sd[G:][ce[own]]; pull=np.clip((uu-st_)/(1-st_),0,1)**ex*am; amt=(rng.uniform(.55,1.,cnt)[own]*(~other)*rng.uniform(.75,1.,N))[:,None,None]*pull[None,:,None]; spine=out[ce][own]; far=np.linalg.norm(spine-out,axis=2,keepdims=True); amt=amt*np.clip(1.6-far/.030,0,1); out+=((spine-out)*amt).astype(np.float32)
        # every fine lock wanders a little on its own: this is what breaks a smooth sheet of shine into strands
            if cnt>1000: tone=.55*rng.uniform(0,1,cnt)[own]+.45*rng.uniform(0,1,N)
            A=H.get('wander',.0016)*(1. if cnt>1000 else 2.2); s_=uu[None,:]*L[G:][:,None]
            for ax in (0,1,2):
                for lam in (.055,.11): w_=rng.uniform(.75,1.3,cnt)[own][:,None]*2*np.pi/lam; ph_=rng.uniform(0,6.28,cnt)[own][:,None]; am_=(rng.gamma(2.,.5,cnt)[own]*A*(lam/.11)**1.7)[:,None]; dw_=(am_*np.sin(s_*w_+ph_)*np.clip(s_/.16,.0,1)*(.6 if ax==2 else 1.)).astype(np.float32); out[...,ax]+=dw_; wan[...,ax]+=dw_
        s.hairdata=dict(guides=g.astype(np.float32),rest=out,link=link,share=share)
        lowz=out[...,2]<chinz-.06; pts=out[lowz]; 
        from scipy.spatial import cKDTree as KT; Qb=np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4).astype(int); nb_=np.zeros_like(bb); ar_=np.cross(bb[Qb[:,2]]-bb[Qb[:,0]],bb[Qb[:,3]]-bb[Qb[:,1]]); [np.add.at(nb_,Qb[:,k_],ar_) for k_ in range(4)]; nb_/=np.maximum(np.linalg.norm(nb_,axis=1,keepdims=True),1e-12); tr_=KT(bb); fr_=np.clip((chinz-.02-out[:,1:-1,2:3])/.03,0,1); wave=wan
        def ease(o,n_):
            for _ in range(n_): o[:,1:-1]+=(.5*fr_*(.5*(o[:,:-2]+o[:,2:])-o[:,1:-1])).astype(np.float32)
        def lift(o,mm_):
            pts=o[lowz]; dd,ii=tr_.query(pts,workers=-1); h_=((pts-bb[ii])*nb_[ii]).sum(1); need=mm_-h_; o[lowz]=(pts+nb_[ii]*np.where((need>0)&(dd<.06),need,0)[:,None]).astype(np.float32)
        out-=wave   # lift it off the shoulders, let each strand ease into the lift so no kink stays where it lands, then give it its waves back
        for it in range(4): lift(out,.0215); ease(out,5 if it<3 else 0)
        out+=wave; lift(out,.0185); s.hairdata['rest']=out
        rd_=rng.uniform(.000050,.000080,N)*H.get('width',1.); st_=9 if s.light else 3 if s.fast else 1
        if st_>1: out=out[::st_]; rd_=rd_[::st_]*(3.4 if s.light else 1.9); tone=np.asarray(tone)[::st_]; s.hairdata.update(rest=out,link=link[::st_],share=share[::st_])   # fewer, thicker; same guides, so one bake serves all
        curves(s.n+'_hair',out,rd_,mt,.55,s.root,tone=tone)
        w2=np.clip(m[q].mean(1)/.35,0,1)*np.clip((.75-m[q].mean(1))/.3,0,1); w2[(S['ear'][q].mean(1)>.3)]=0; w2*=(S['mean'][q].mean(1)[:,1]<.0); w2*=(v[q].mean(1)[:,2]>eyez+.022)*(np.abs(v[q].mean(1)[:,0])<.062); F=1500; rr,_=sample(v,q,w2,F,rng); st=np.zeros((F,8,3)); ln=rng.uniform(.005,.026,F)
        for k in range(F):
            h=B.find_nearest(rr[k].tolist()); x=np.array(h[0]); nn=np.array(h[1]); d=np.array([np.sign(x[0])*.7,.9,.45])+rng.normal(size=3)*.22; d-=nn*(d@nn); d/=np.linalg.norm(d); lift=rng.uniform(.05,.3)
            for j in range(8): u_=j/7; st[k,j]=x+d*ln[k]*u_+nn*(ln[k]*lift*u_*(1-.4*u_)+.0001)+np.array([0,0,-1])*ln[k]*.5*u_*u_
        curves(s.n+'_baby',st,.000017,mt,.15,s.root)
        # loose strands that cross the edge of the face, so it doesn't sit in the hair like a mask
        F=H.get('loose',46)*2; st=np.zeros((F,20,3)); sg_=np.where(np.arange(F)%2==0,1.,-1.); rl=rng.uniform(0,1,F); tt=np.linspace(0,1,20)
        for k in range(F):
            z0=eyez+.018+.030*rl[k]+rng.normal()*.002; h=B.find_nearest((sg_[k]*(.062-.020*rl[k]),-.075-.018*rl[k],z0)); a_=np.array(h[0]); dr=rng.uniform(.25,1.)**1.2; inn=rng.normal()*.0045-.002; end=chinz+.030-.070*dr+rng.normal()*.01
            cp=np.array([a_,a_+[sg_[k]*(.006+.004*rl[k]),.002,.004],[sg_[k]*(.0665+inn*.4),-.066,eyez+.004],[sg_[k]*(.0670+inn),-.062+inn,eyez-.035],[sg_[k]*(.0610+inn*1.6),-.060,eyez-.070],[sg_[k]*(.0600+inn*2.2),-.055+rng.normal()*.004,end]]); u_=tt*(len(cp)-1); pt=np.zeros((20,3))
            from scipy.interpolate import CubicSpline; cu=np.r_[0,np.cumsum(np.linalg.norm(np.diff(cp,axis=0),axis=1))]; pt=CubicSpline(cu,cp)(tt*cu[-1]*rng.uniform(.55,1.)); pt+=np.stack([np.sin(tt*rng.uniform(4,9)+rng.uniform(0,6.3))*.0012*tt,np.sin(tt*rng.uniform(4,9)+rng.uniform(0,6.3))*.0012*tt,0*tt],1)
            for j in range(1,20):
                h=B.find_nearest(pt[j].tolist()); q_,n_=np.array(h[0]),np.array(h[1]); d_=(pt[j]-q_)@n_; pt[j]+=n_*max(.0012-d_,0) if np.linalg.norm(pt[j]-q_)<.03 else 0
            st[k]=pt
        curves(s.n+'_baby2',st,.000030,mt,.3,s.root)
    def hair(s,N=26000):
        p=s.p; rng=rs(p['seed'],3); q=S['q']; m=s.scalp(); v=s.now; bb=(s.body if s.hairbody is None else s.hairbody).copy(); hk=S['keep'][S['mean'][:,2]>-.09]; bb[hk]=s.now[S['mean'][:,2]>-.09]; B=BVHTree.FromPolygons(bb.tolist(),np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4).astype(int).tolist()); mt=hairmat(s.n+'_hair',tuple(p['hair']),.24,.32)
        w=np.clip((m[q].mean(1)-.30)/.5,0,1)**1.3; w[(S['ear'][q].mean(1)>.35)]=0; r,_=sample(v,q,w,N,rng); top=v[:,2].max(); back=np.array([0,v[:,1].max(),0]); T=np.array([0,back[1]-.012,top-.085]); Tn=np.array([0,.82,.57]); K=16; st=np.zeros((N,K,3)); lay=rng.uniform(0,1,N); jit=rng.normal(size=(N,3))*.006; 
        clump=rng.normal(size=(260,3))*.0045; cl=rng.integers(0,260,N)
        for k in range(N):
            x=r[k]; h=B.find_nearest(x.tolist()); x=np.array(h[0]); nn=np.array(h[1]); D0=np.linalg.norm(T-x); 
            for j in range(K):
                u=j/(K-1); st[k,j]=x+nn*(.0002+(.0018+.0045*lay[k])*np.sin(np.pi*min(u*1.15,1)*.5)); d=T+jit[k]+clump[cl[k]]-x; L=np.linalg.norm(d); d-=nn*(d@nn)*.96; d/=max(np.linalg.norm(d),1e-6); step=min(D0*1.18/(K-1),L); h=B.find_nearest((x+d*step).tolist()); x=np.array(h[0]); nn=np.array(h[1])
        st[:,1:]+=np.cumsum(rng.normal(size=(N,K-1,3)),1)*.00008
        curves(s.n+'_hair',st,rng.uniform(.000034,.000054,N),mt,.6,s.root)
        # bun: strands wound round each other
        M=5200; c=T+Tn*.020; e1=np.array([1,0,0.]); e2=np.cross(Tn,e1); th0=rng.uniform(0,2*np.pi,M); ph=rng.uniform(0,2*np.pi,M); rr=rng.uniform(0,1,M)**.4*.0125; tt=np.linspace(0,1,22); st=np.zeros((M,22,3)); fl=rng.uniform(1.1,2.2,M)
        for j,t in enumerate(tt): a=th0+t*fl; b=ph+t*1.6; R=.0205+rr*np.cos(b); st[:,j]=c+(np.cos(a)*R)[:,None]*e1+(np.sin(a)*R)[:,None]*e2+(rr*np.sin(b)+.001)[:,None]*Tn*1.15
        st+=np.cumsum(rng.normal(size=st.shape),1)*.00012; curves(s.n+'_bun',st,rng.uniform(.00004,.00006,M),mt,.6,s.root); cap=mesh('bunin',[],[],None) if False else None
        # short loose hairs along the hairline
        w2=np.clip(m[q].mean(1)/.35,0,1)*np.clip((.75-m[q].mean(1))/.3,0,1); w2[(S['ear'][q].mean(1)>.3)]=0; w2*=(S['mean'][q].mean(1)[:,1]<.045); F=1100; r,_=sample(v,q,w2,F,rng); st=np.zeros((F,8,3)); ln=rng.uniform(.006,.030,F)**1.0*rng.uniform(.4,1,F)
        for k in range(F):
            h=B.find_nearest(r[k].tolist()); x=np.array(h[0]); nn=np.array(h[1]); d=T-x+rng.normal(size=3)*.05; d-=nn*(d@nn); d/=np.linalg.norm(d); lift=rng.uniform(.05,.45); bend=rng.normal(size=3)*.35
            for j in range(8): u=j/7; st[k,j]=x+d*ln[k]*u+nn*(ln[k]*lift*u*(1-.5*u)+.0001)+bend*ln[k]*u*u*.5
        curves(s.n+'_baby',st,.000022,mt,.2,s.root)
