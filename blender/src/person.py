"""The whole person, ready to load and move: skin, eyes, brows, lashes, hair, clothes, all on one skeleton.
python3 person.py maya OUT.blend      -> packed .blend, collection 'maya'"""
import sys; from where import WORK,SRC
import rig, figure; from rig import *; from figure import Head,mesh,skinmat,skin_uv,D as D_; from paint_body import HBOX; from fabrics import fabric; import json; from mathutils.bvhtree import BVHTree
def bodymat(n,tag,mirror=False):
    m=bpy.data.materials.new(f'skin_{n}_{tag}'); t=NT(m); uv=t.n('UVMap',uv_map='skin'); I=lambda k,cs:t.n('TexImage',{'Vector':uv.outputs[0]},image=img(f'{D}sk_{n}_{tag}_{k}.png',cs),extension='EXTEND')
    c=I('col','sRGB'); h=I('hgt','Non-Color'); r=I('rgh','Non-Color'); h.interpolation='Cubic'; b=t.n('Bump',{'Height':h.outputs[0],'Strength':1.,'Distance':.0010})
    if tag=='body':
        vo=t.n('TexVoronoi',{'Vector':uv.outputs[0],'Scale':1500.},feature='DISTANCE_TO_EDGE'); no=t.n('TexNoise',{'Vector':uv.outputs[0],'Scale':900.,'Detail':3.}); ad=t.n('Math',{0:vo.outputs[0],1:no.outputs[0]},operation='ADD'); b=t.n('Bump',{'Height':ad.outputs[0],'Strength':.45,'Distance':.00045,'Normal':b.outputs[0]}); n1=t.n('TexNoise',{'Vector':uv.outputs[0],'Scale':55.,'Detail':4.}); n2=t.n('TexNoise',{'Vector':uv.outputs[0],'Scale':420.,'Detail':2.}); ch=t.n('CombineXYZ')
        for k_,(a1,a2) in enumerate(((.10,.10),(.30,.20),(.26,.18))): m1=t.n('Math',{0:n1.outputs[0],1:-a1*1.6,2:1+a1*.8},operation='MULTIPLY_ADD'); m2=t.n('Math',{0:n2.outputs[0],1:a2*1.2,2:1-a2*.6},operation='MULTIPLY_ADD'); m3=t.n('Math',{0:m1.outputs[0],1:m2.outputs[0]},operation='MULTIPLY'); t.t.links.new(m3.outputs[0],ch.inputs[k_])
        c=t.n('VectorMath',{0:c.outputs[0],1:ch.outputs[0]},operation='MULTIPLY')
    p=t.n('BsdfPrincipled',{'Base Color':c.outputs[0],'Roughness':r.outputs[0],'Normal':b.outputs[0],'Subsurface Weight':1.,'Subsurface Radius':(1.,.34,.17),'Subsurface Scale':.0016,'Subsurface Anisotropy':.8,'Specular IOR Level':.42,'Coat Weight':.04,'Coat Roughness':.32}); p.subsurface_method='RANDOM_WALK_SKIN'; t.out(p.outputs[0]); return m
def cloth(name,col,kind):
    m=bpy.data.materials.new(name); t=NT(m); uv=t.n('UVMap',uv_map='UVMap'); sx=t.n('SeparateXYZ',{0:uv.outputs[0]}); M=lambda op,a,b=0.:t.n('Math',{0:a,1:b},operation=op).outputs[0]
    if kind=='gold': pass
    elif kind=='rib':    # knitted ribs with small V stitches along each
        rb=M('MULTIPLY',sx.outputs[0],2*math.pi*118); s1=M('SINE',rb); ab=M('ABSOLUTE',s1); st=M('SINE',M('ADD',M('MULTIPLY',sx.outputs[1],2100.),M('MULTIPLY',ab,2.2))); no=t.n('TexNoise',{'Vector':t.n('VectorMath',{0:uv.outputs[0],1:(60,60,60)},operation='MULTIPLY').outputs[0],'Scale':18.,'Detail':3.}); h=M('ADD',M('ADD',s1,M('MULTIPLY',st,.28)),M('MULTIPLY',no.outputs[0],.5)); bp=t.n('Bump',{'Height':h,'Strength':.75,'Distance':.0008}); sh=t.n('MapRange',{'Value':s1,'From Min':-1.,'From Max':.5,'To Min':.50,'To Max':1.05}); rough,sheen=.85,.30
    elif kind=='wool': # brushed twill with a little salt and pepper
        at=t.n('Attribute',attribute_name='rest'); v=at.outputs['Vector']; n1=t.n('TexNoise',{'Vector':v,'Scale':900.,'Detail':2.}); n2=t.n('TexNoise',{'Vector':v,'Scale':2600.,'Detail':1.}); sp=t.n('SeparateXYZ',{0:v}); tw=M('SINE',M('ADD',M('MULTIPLY',sx.outputs[0],2*math.pi*620),M('MULTIPLY',sx.outputs[1],3300.))); h=M('ADD',M('MULTIPLY',tw,.35),M('ADD',n1.outputs[0],n2.outputs[0])); bp=t.n('Bump',{'Height':h,'Strength':.5,'Distance':.0006}); sh=t.n('MapRange',{'Value':M('ADD',M('MULTIPLY',n2.outputs[0],.6),M('MULTIPLY',n1.outputs[0],.4)),'From Min':.35,'From Max':.65,'To Min':.62,'To Max':1.55}); rough,sheen=.9,.35
        if name.endswith('trousers'):   # seams sunk with a row of stitches beside, fly stitching, waistband edge
            ta=t.n('Attribute',attribute_name='tailoring'); ts=t.n('SeparateXYZ',{0:ta.outputs['Vector']}); groove=lambda s_,w_:M('MULTIPLY',t.n('MapRange',{'Value':s_,'From Min':0.,'From Max':w_,'To Min':1.,'To Max':0.}).outputs[0],1.); g1_=groove(ts.outputs[0],.0016); g2_=groove(M('ABSOLUTE',M('SUBTRACT',ts.outputs[0],.0062)),.0007); g3_=groove(ts.outputs[2],.0009); dash=t.n('MapRange',{'Value':M('SINE',M('MULTIPLY',sp.outputs[2],2300.)),'From Min':-.3,'From Max':.1}).outputs[0]
            h=M('SUBTRACT',h,M('ADD',M('MULTIPLY',g1_,5.),M('MULTIPLY',M('ADD',g2_,g3_),M('ADD',M('MULTIPLY',dash,1.6),.4)))); bp=t.n('Bump',{'Height':h,'Strength':.6,'Distance':.0006}); dk=t.n('MapRange',{'Value':g1_,'To Min':1.,'To Max':.45}); sh=t.n('Math',{0:sh.outputs[0],1:dk.outputs[0]},operation='MULTIPLY')
    else:              # leather
        at=t.n('Attribute',attribute_name='rest'); vo=t.n('TexVoronoi',{'Vector':at.outputs['Vector'],'Scale':750.}); no=t.n('TexNoise',{'Vector':at.outputs['Vector'],'Scale':70.,'Detail':4.}); h=M('ADD',M('MULTIPLY',vo.outputs[0],.5),M('MULTIPLY',no.outputs[0],1.6)); bp=t.n('Bump',{'Height':h,'Strength':.25,'Distance':.0008}); sh=t.n('MapRange',{'Value':no.outputs[0],'From Min':.3,'From Max':.7,'To Min':.75,'To Max':1.25}); rough,sheen=(.34 if kind=='leather' else .7),0.
    if kind=='gold': t.out(t.n('BsdfPrincipled',{'Base Color':col,'Roughness':.22,'Metallic':1.}).outputs[0]); return m
    c=t.n('VectorMath',{0:col,'Scale':sh.outputs[0]},operation='SCALE'); t.out(t.n('BsdfPrincipled',{'Base Color':c.outputs[0],'Roughness':rough,'Normal':bp.outputs[0],'Sheen Weight':sheen,'Sheen Roughness':.45,'Sheen Tint':tuple(np.clip(np.array(col)*3+.25,0,1)),'Specular IOR Level':.5 if kind=='leather' else .25}).outputs[0]); return m
def nosering(n,arm,o,b,fl,R=.0050,wire=.00062,ball=.00135):
    """an open gold hoop through her left nostril (+X), worn hanging. Same names as world/ring.py: RING (centre, hoop in its local YZ plane), RING_hoop (shape key 'open'), RING_catch, RING_nose.
    RING_pivot sits where it goes through the skin and follows sneers and smiles: turn that to swing or spin the hoop, or parent RING to anything else."""
    k=S['keep']; me=o.data; vis=S['vis']>.3; L=dict(zip(["wingR","wingL","subn","tip"],[S['li'][i] for i in(15,16,17,14)])); W0=b[k[L['wingL']]]; M0=S['mean']; P=W0+np.array([-.0017,-.0045,.0073]); i=np.argsort(np.where(vis,np.linalg.norm(b[k]-P,axis=1),9))[:6]; kb=me.shape_keys.key_blocks; base=np.empty(len(b)*3,np.float32); kb[0].data.foreach_get('co',base); base=base.reshape(-1,3)
    g=lambda nm,loc,sz,par=None:(lambda e:(setattr(e,'empty_display_size',sz),bpy.context.scene.collection.objects.link(e),setattr(e,'parent',par) if par else None,setattr(e,'location',loc),e)[-1])(bpy.data.objects.new(nm,None))
    pv=g('RING_pivot',P.tolist(),.004); bpy.context.view_layer.update(); mw=pv.matrix_world.copy(); pv.parent=arm; pv.parent_type='BONE'; pv.parent_bone=M+'Head'; bpy.context.view_layer.update(); pv.matrix_world=mw; bpy.context.view_layer.update(); inv=(arm.matrix_world@arm.pose.bones[M+'Head'].matrix@Matrix.Translation((0,arm.pose.bones[M+'Head'].length,0))).inverted().to_3x3(); l0=pv.location.copy()
    ks=[]
    for kn in ('noseSneer_L','mouthSmile_L','mouthUpperUp_L','cheekSquint_L','mouthStretch_L','mouthFunnel','mouthPucker','jawOpen'):
        co=np.empty(len(b)*3,np.float32); kb[kn].data.foreach_get('co',co); d=(co.reshape(-1,3)-base)[k[i]].mean(0); ks.append((kn,inv@Vector((o.matrix_world.to_3x3()@Vector(d.tolist())))))
    for ax in range(3):
        d=pv.driver_add('location',ax).driver; d.type='SCRIPTED'; ex=f'{l0[ax]:.6f}'
        for j,(kn,v_) in enumerate(ks):
            if abs(v_[ax])<2e-5: continue
            vr=d.variables.new(); vr.name='abcdefgh'[j]; vr.type='SINGLE_PROP'; vr.targets[0].id_type='KEY'; vr.targets[0].id=me.shape_keys; vr.targets[0].data_path=f'key_blocks["{kn}"].value'; ex+=f'+{"abcdefgh"[j]}*({v_[ax]:.6f})'
        d.expression=ex
    c=g('RING',(0,0,0),.006,pv); c.rotation_euler=(0,0,math.radians(-66)); c.location=(.0002,-.0001,-(R-.0002))   # through the flesh of the nostril's edge, hanging, nearly face on from the front
    def hoop(r,g0,g1,tw=0.,m=96,q=16):
        a=np.radians(np.linspace(g0,360-g1,m)); t_=tw*np.linspace(-1,1,m)**3; Pp=np.stack([t_,r*np.cos(a),r*np.sin(a)],1); T=np.gradient(Pp,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N=np.cross(T,[1,0,0]); N/=np.linalg.norm(N,axis=1,keepdims=True); B=np.cross(T,N); th=np.arange(q)*2*np.pi/q; sc=np.ones(m); sc[:4]=[.55,.8,.94,1]; return (Pp[:,None]+(sc[:,None]*wire)[...,None]*(N[:,None]*np.cos(th)[None,:,None]+B[:,None]*np.sin(th)[None,:,None])).reshape(-1,3),Pp[-1]
    A,e0=hoop(R,9,9); A2,e1=hoop(R*1.04,34,26,.0011); u,w=np.meshgrid(np.linspace(0,np.pi,13),np.arange(20)*2*np.pi/20,indexing='ij'); bl=np.stack([ball*np.sin(u)*np.cos(w),ball*np.sin(u)*np.sin(w),ball*np.cos(u)],-1).reshape(-1,3); F=[[i_*16+j,i_*16+(j+1)%16,(i_+1)*16+(j+1)%16,(i_+1)*16+j] for i_ in range(95) for j in range(16)]; o0=len(A); F+=[[o0+i_*20+j,o0+i_*20+(j+1)%20,o0+(i_+1)*20+(j+1)%20,o0+(i_+1)*20+j] for i_ in range(12) for j in range(20)]; z_=math.radians(-118); ro=np.array([[1,0,0],[0,math.cos(z_),-math.sin(z_)],[0,math.sin(z_),math.cos(z_)]])   # the gap and the small ball sit low and outside
    X=np.r_[A,bl+e0]@ro.T; X2=np.r_[A2,bl+e1]@ro.T; h=mesh('RING_hoop',X,F,simple('ring_gold',(.86,.60,.25),.15,1.),parent=c); h.shape_key_add(name='Basis'); sk=h.shape_key_add(name='open'); sk.data.foreach_set('co',X2.astype(np.float32).ravel()); sk.value=0.; g('RING_catch',(0,R-wire-.0008,0),.002,c); g('RING_nose',(0,-R,0),.002,c)
WEAR=dict(belt=('leather',(.012,.0075,.0055)),buckle=('gold',(.80,.56,.24)),sweater=('rib',(.062,.0085,.0135)),collar=('rib0',(.062,.0085,.0135)),seam=('rib0',(.058,.008,.0125)),trousers=('wool',(.026,.025,.030)),boots=('leather',(.014,.0085,.006)),soles=('rubber',(.009,.0075,.0065)))
def smoothuv(F,U,it=14):
    """the knit's own lines run on calmly over small creases instead of zigzagging with them (seams stay where they are)"""
    U=U.astype(np.float64); key=np.c_[F.reshape(-1),np.round(U.reshape(-1,2)*2e4).astype(np.int64)]; _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); G=inv.reshape(F.shape); X=U.reshape(-1,2)[ix].copy(); n=len(X)
    e=np.concatenate([G[:,[j,(j+1)%F.shape[1]]] for j in range(F.shape[1])]); s=np.sort(e,1); _,c1,cn=np.unique(s,axis=0,return_inverse=True,return_counts=True); rim=np.zeros(n,bool); rim[e[cn[c1.ravel()]==1].ravel()]=True; e=np.concatenate([e,e[:,::-1]]); dg=np.bincount(e[:,0],minlength=n)[:,None]
    er=e[rim[e[:,0]]&rim[e[:,1]]]; dr=np.maximum(np.bincount(er[:,0],minlength=n),1)[:,None]
    for k in range(it):
        for lam in (.5,-.53):
            A=np.stack([np.bincount(e[:,0],X[e[:,1],j],n) for j in range(2)],1)/dg; R=np.stack([np.bincount(er[:,0],X[er[:,1],j],n) for j in range(2)],1)/dr; X=X+lam*np.where(rim[:,None],np.where(dr>1,R-X,0),A-X)
    return X[inv].reshape(U.shape)
def settle(Z,g,over='trousers'):
    """the tucked-in end of a top moves with the waistband it is tucked into, so no gap opens when the body bends"""
    from scipy.spatial import cKDTree; v,w=Z[g+'_v'],Z[g+'_w']; tv,tw=Z[over+'_v'],Z[over+'_w']; zt=tv[:,2].max(); band=tv[:,2]>=min(zt-.012,np.sort(tv[:,2])[-min(60,len(tv))]); d,i=cKDTree(tv[band]).query(v,8); k=1/(d+.004)**2; k/=k.sum(1,keepdims=True); wb=(tw[band][i]*k[...,None]).sum(1); s=np.clip((zt+.075-v[:,2])/.070,0,1); s=s*s*(3-2*s); core=np.clip((.09-d[:,0])/.03,0,1); s=(s*core)[:,None]; return (w*(1-s)+wb*s).astype(np.float32)
def knuckles(o,arm,b,J,Q):
    """when the fingers close, the knuckles stand out, dips open between them and the cords run back to the wrist"""
    nb=np.zeros_like(b); a_=np.cross(b[Q[:,2]]-b[Q[:,0]],b[Q[:,3]]-b[Q[:,1]]); [np.add.at(nb,Q[:,i],a_) for i in range(4)]; nb/=np.maximum(np.linalg.norm(nb,axis=1,keepdims=True),1e-12); me=o.data; base=np.empty(len(b)*3,np.float32); me.shape_keys.key_blocks[0].data.foreach_get('co',base); base=base.reshape(-1,3)
    for x,sd in (('l','Left'),('r','Right')):
        g=lambda k:J[JI[k+'_'+x]]; w=g('hand'); F=['index','middle','ring','little']; K=np.array([g(f+'_01') for f in F]); P2=np.array([g(f+'_02') for f in F]); mid=(K[1]+K[2])/2; ax=mid-w; ax/=np.linalg.norm(ax); ac=K[0]-K[3]; n=np.cross(ax,ac); n/=np.linalg.norm(n); near=np.linalg.norm(b-mid,axis=1)<.10; n=n if (nb[near]@n*(b[near,2]>mid[2])).sum()>0 else -n
        up=np.clip((nb@n-.15)/.5,0,1)*near; flat=lambda q:q-np.outer(q@n,n); D=np.zeros(len(b)); hs=np.linalg.norm(ax*0+K[1]-w)/.09
        for i in range(4):
            r=np.linalg.norm(flat(b-K[i]-ax*.002),axis=1); D+=.0044*hs*np.exp(-(r/(.0068*hs))**2); r2=np.linalg.norm(flat(b-P2[i]),axis=1); D+=.0022*hs*np.exp(-(r2/(.0060*hs))**2)
            s=K[i]*.72+(w+ax*.012+(K[i]-mid)*.35)*.28; q=flat(b-K[i]); e=flat((s-K[i])[None])[0]; t=np.clip(q@e/(e@e),0,1); dl=np.linalg.norm(q-t[:,None]*e,axis=1); D+=.0013*hs*np.exp(-(dl/(.0030*hs))**2)*np.clip((t-.05)/.2,0,1)*np.clip((1-t)/.4,0,1)
            if i<3: m=(K[i]+K[i+1])/2+ax*.001; r=np.linalg.norm(flat(b-m),axis=1); D-=.0030*hs*np.exp(-(r/(.0052*hs))**2)
        sk=o.shape_key_add(name='grip_'+x.upper(),from_mix=False); sk.data.foreach_set('co',(base+n*(D*up)[:,None]).astype(np.float32).ravel()); d=sk.driver_add('value').driver; d.type='SCRIPTED'; A=arm.data.bones[M+sd+'Hand'].matrix_local.to_quaternion(); B=arm.data.bones[M+sd+'HandMiddle1'].matrix_local.to_quaternion(); a0=A.rotation_difference(B).angle; a0=min(a0,2*math.pi-a0)
        v=d.variables.new(); v.name='c'; v.type='ROTATION_DIFF'
        for tg,bn in zip(v.targets,('Hand','HandMiddle1')): tg.id=arm; tg.bone_target=M+sd+bn
        d.expression=f'max(0,min(1,(c-{a0+.20:.3f})/0.6))'
def person(n,hair=True,clothes=True,look=True,sub=2,light=False,fast=False):
    p=PEOPLE[n]; arm,o,W,names,b,J,a,eyes,fl=make(n); sc=bpy.context.scene; bpy.context.view_layer.update()
    # her head's own parts: built where the head was modelled, then hung on the Head bone
    import hairswing   # comb the hair over her shoulders as they are when her arms hang, not in the arms-out rest pose
    for k_,(x_,y_,z_) in dict(LeftArm=(5,-13,-43),RightArm=(-3,15,42)).items(): arm.pose.bones[M+k_].rotation_quaternion=Euler([math.radians(a_) for a_ in(x_,y_,z_)]).to_quaternion()
    bpy.context.view_layer.update(); hb=hairswing.posed(arm,b,W,names)[0]-[0,0,fl]
    for k_ in('LeftArm','RightArm'): arm.pose.bones[M+k_].rotation_quaternion=(1,0,0,0)
    bpy.context.view_layer.update()
    sw=Head.sweater; Head.sweater=lambda s,*k:None; H=Head(n,hair=hair,expr=p.get('rest',{}),hairbody=hb,light=light,fast=fast); Head.sweater=sw; H.root.location=(0,0,fl); hasattr(H,'hairdata') and np.savez(f'{WORK}/rig/{n}{"_light" if light else "_fast" if fast else ""}_hair.npz',up=fl,**H.hairdata,**getattr(H,'fuzzdata',{})); bpy.data.objects.remove(H.head); bpy.context.view_layer.update()
    def hang(ob,bone):
        mw=ob.matrix_world.copy(); ob.parent=arm; ob.parent_type='BONE'; ob.parent_bone=M+bone; bpy.context.view_layer.update(); ob.matrix_world=mw
    hang(H.root,'Head')
    for i in (0,1): e=bpy.data.objects[f'{n}_eye{i}']; bpy.context.view_layer.update(); hang(e,'LeftEye' if e.matrix_world.translation.x>0 else 'RightEye')
    # skin pictures on the one body: face and head tiles, hands, the rest
    Q=np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4).astype(int); k=S['keep']; inv=-np.ones(13380,int); inv[k]=np.arange(len(k)); isH=(inv[Q]>=0).all(1); c,tq=skin_uv(); vis,mn=S['vis'],S['mean']; q=S['q']; inside=(vis[q]<=.2).all(1)&(np.abs(mn[q].mean(1)[:,0])<.034)&(mn[q].mean(1)[:,2]<-.012)&(mn[q].mean(1)[:,2]>-.075)&(mn[q].mean(1)[:,1]>-.105)
    neck=mn[q].mean(1)[:,2]<-.150; vt,fv,ft=mh_uv(); uv=np.zeros((len(Q),4,2)); order=np.argsort(np.argsort(0*Q,1),1)
    for i in range(len(Q)): d=dict(zip(fv[i].tolist(),ft[i].tolist())); uv[i]=vt[[d[x] for x in Q[i].tolist()]]
    uh=uv.copy(); cx=uv[:,:,0].mean(1); hw=W[:,[i for i,x in enumerate(names) if 'Hand' in x]].sum(1)[Q].mean(1); hand=(uv[:,:,1].max(1)<HBOX[3]+.002)&(cx>.36)&(cx<.765); left=hand&(cx<HBOX[0]); right=hand&~left
    mir=1.1244   # the two hands lie mirrored on the sheet
    uh[left,:,0]=mir-uh[left,:,0]; uh[left,:,1]-=.0005; uh[hand]=(uh[hand]-[HBOX[0],HBOX[2]])/[HBOX[1]-HBOX[0],HBOX[3]-HBOX[2]]
    U=np.where(hand[:,None,None],uh,uv); mi=np.where(hand,3,4); wide_=np.ptp(c[...,0],axis=1)>.4; isB=np.where(isH)[0][wide_]; U[isH]=c; mi[isH]=np.where(inside,2,tq); U[isB]=uv[isB]; mi[isB]=4; hf=np.where(isH)[0]; mi[hf[np.load(D+'mouth_faces.npy')]]=5; me=o.data; me.materials.clear(); gone=bpy.data.materials.new('lip gap'); t_=NT(gone); t_.out(t_.n('BsdfTransparent').outputs[0])
    for m in (skinmat(n,0),skinmat(n,1),simple(n+'_inmouth',(.16,.03,.025),.35),bodymat(n,'hand'),bodymat(n,'body'),gone): me.materials.append(m)
    me.polygons.foreach_set('material_index',mi.astype(np.int32)); u=me.uv_layers.new(name='skin'); L=[]
    for x,y in zip(Q.tolist(),U): s_=dict(zip(x,y)); L+=[s_[z] for z in dict.fromkeys(x)]
    u.data.foreach_set('uv',np.array(L,np.float32).ravel()); me.uv_layers.active=u; u.active_render=True
    for kk,x in p.get('rest',{}).items():
        for m in H.names:
            if m==kk or m in (kk+'_L',kk+'_R'): me.shape_keys.key_blocks[m].value=x
    # one set of sliders: every part of the face follows the skin's face shapes
    for ob in [x for x in H.root.children_recursive if x.type=='MESH' and x.data.shape_keys]:
        for kb in ob.data.shape_keys.key_blocks[1:]:
            d=kb.driver_add('value').driver; d.type='SUM'; vr=d.variables.new(); vr.type='SINGLE_PROP'; vr.targets[0].id_type='KEY'; vr.targets[0].id=me.shape_keys; vr.targets[0].data_path=f'key_blocks["{kb.name}"].value'
    for sd in 'LR':
        d=me.shape_keys.key_blocks['lidcurve_'+sd].driver_add('value').driver; d.type='SCRIPTED'; vr=d.variables.new(); vr.name='b'; vr.type='SINGLE_PROP'; vr.targets[0].id_type='KEY'; vr.targets[0].id=me.shape_keys; vr.targets[0].data_path=f'key_blocks["eyeBlink_{sd}"].value'; d.expression='max(0,min(1,4*b*(1-b)))'
    calm=.5; cf=p.get('crease',1.)*calm*1.1; ag=p.get('lines',(0.,0.,0.))   # lines that stay even when the face is at rest (frown, forehead, smile)
    for nd,ks,ex in (('smile',('mouthSmile_L','mouthSmile_R','noseSneer_L','cheekSquint_L','eyeSquint_L','mouthStretch_L'),f'max({ag[2]},min(1,{ag[2]}+{cf}*max(0,((a+b)/2-.20)*1.4)+{cf}*(.3*c+.35*d+.25*max(0,e)+.3*f)+{.3*calm}*max(0,c-.35)))'),
                     ('frown',('browDown_L','browDown_R','noseSneer_L','noseSneer_R'),f'max(0,min(1.1,{ag[0]}+{calm}*(max(0,(a+b)/2-.25)*.95+.35*(c+d)/2)))'),
                     ('lift',('browInnerUp_L','browOuterUp_L','browOuterUp_R'),f'max(0,min(1.1,{ag[1]}+{calm}*max(0,.5*a+.25*(b+c)-.12)*1.1))'),
                     ('flush',('browDown_L','eyeSquint_L','noseSneer_L','cheekPuff_L','mouthPress_L'),f'{p.get("flush",.5)*.35}*max(0,min(1,.35*max(0,a-.3)+.2*max(0,b)+.3*c+.45*d+.2*e))')):
        d=me.materials[0].node_tree.nodes[nd].outputs[0].driver_add('default_value').driver; d.type='SCRIPTED'
        for nm_,ky in zip('abcdef',ks): vr=d.variables.new(); vr.name=nm_; vr.type='SINGLE_PROP'; vr.targets[0].id_type='KEY'; vr.targets[0].id=me.shape_keys; vr.targets[0].data_path=f'key_blocks["{ky}"].value'
        d.expression=ex
    lm=np.zeros(len(b)); kb_=me.shape_keys.key_blocks; b0_=np.empty(len(b)*3,np.float32); kb_[0].data.foreach_get('co',b0_)
    for sd in 'LR': b1_=np.empty(len(b)*3,np.float32); kb_['eyeBlink_'+sd].data.foreach_get('co',b1_); lm=np.maximum(lm,np.clip((np.linalg.norm((b1_-b0_).reshape(-1,3),axis=1)-.0004)/.0020,0,1))
    k_=S['keep']; eL,eR=H.eye[0][0],H.eye[1][0]; hv_=b[k_]-[0,0,fl]; edge=np.minimum(np.linalg.norm((hv_-eL)[:,[0,2]]*[1,1.7],axis=1),np.linalg.norm((hv_-eR)[:,[0,2]]*[1,1.7],axis=1)); q_=np.zeros(len(b)); q_[k_]=np.clip((.0185-edge)/.004,0,1)*(hv_[:,1]<eL[1]); lm=np.maximum(lm,q_*.9); me.attributes.new('lid','FLOAT','POINT').data.foreach_set('value',(lm*.96).astype(np.float32))
    for i in (0,1):
        for w_ in ('white','iris'):
            nd=bpy.data.objects[f'{n}_{w_}{i}'].data.materials[0].node_tree.nodes.get('blinkshade')
            if nd: sd='L' if H.eye[i][0][0]>0 else 'R'; d=nd.outputs[0].driver_add('default_value').driver; d.type='SCRIPTED'; vr=d.variables.new(); vr.name='b'; vr.type='SINGLE_PROP'; vr.targets[0].id_type='KEY'; vr.targets[0].id=me.shape_keys; vr.targets[0].data_path=f'key_blocks["eyeBlink_{sd}"].value'; d.expression='max(0,min(1,(b-.12)*1.5))'
    # behind a closed lid the eyeball sinks a little, as a real one does, so the lid never tears
    for i in (0,1):
        e=bpy.data.objects[f'{n}_eye{i}']; sd='L' if (arm.matrix_world.inverted()@e.matrix_world).translation.x>0 else 'R'; s0=e.scale[0]
        for a_ in range(3): d=e.driver_add('scale',a_).driver; d.type='SCRIPTED'; vr=d.variables.new(); vr.name='b'; vr.type='SINGLE_PROP'; vr.targets[0].id_type='KEY'; vr.targets[0].id=me.shape_keys; vr.targets[0].data_path=f'key_blocks["eyeBlink_{sd}"].value'; d.expression=f'{s0:.6f}*(1-0.025*min(1,max(0,(b-0.15)*4))-0.08*min(1,max(0,(b-0.5)*2.2)))'
    if p.get('ring'): nosering(n,arm,o,b,fl)
    if clothes:
        Z=np.load(f'{WORK}/rig/{n}_clothes.npz'); info=json.loads(str(Z['info'])) if 'info' in Z else None; wear={k:(a_,p.get('wear',{}).get(k,c_)) for k,(a_,c_) in WEAR.items()} if info is None else {k:(i_['kind'],tuple(i_['col'])) for k,i_ in info['pieces'].items()}
        if info:
            from clothes import edges; from scipy.spatial import cKDTree; Z={k_:Z[k_] for k_ in Z.files}; cut0=lambda g:Z[g+'_v0'] if g+'_v0' in Z else Z[g+'_v']; full_={g:(cut0(g),Z[g+'_F']) for g in info['order']}
            for un,ov_,ed_,rc in info.get('trims',[]):
                for x in 'lr':     # a shirt sleeve lies closer to the arm where the jumper covers it
                    e0,e1=J[JI['forearm_'+x]],J[JI['hand_'+x]]; L_=np.linalg.norm(e1-e0); d_=(e1-e0)/L_; far=lambda q_:np.linalg.norm(np.cross(q_-e0,d_),axis=1); vo=full_[ov_][0]; vo=vo[(far(vo)<.075)&(np.sign(vo[:,0])==np.sign(e1[0]))]; uo=(vo-e0)@d_
                    if not len(uo) or np.percentile(uo,99.7)<L_*.3: continue
                    v1=Z[un+'_v']; u_=(v1-e0)@d_; f1=far(v1); s_=np.clip((np.percentile(uo,99.7)-.005-u_)/.010,0,1)*(f1<.07)*(u_>0)*(np.sign(v1[:,0])==np.sign(e1[0])); rd=v1-e0-u_[:,None]*d_; Z[un+'_v']=(v1-rd/np.maximum(f1,1e-6)[:,None]*(s_*np.minimum(.0030,.15*f1))[:,None]).astype(np.float32)
                v0,F0=full_[ov_]; v=cut0(un); hid=(cKDTree(v0).query(v)[0]<rc)&(cKDTree(v0[edges(F0)]).query(v)[0]>ed_); F=Z[un+'_F']; k_=~hid[F].all(1); ids=np.unique(F[k_]); inv_=-np.ones(len(v),int); inv_[ids]=np.arange(len(ids)); Z[un+'_F']=inv_[F[k_]]; Z[un+'_U']=Z[un+'_U'][k_]; Z.update({un+'_S':Z[un+'_S'][k_]} if un+'_S' in Z else {})
                for x_ in ('v','w','m','v0'): Z.update({f'{un}_{x_}':Z[f'{un}_{x_}'][ids]} if f'{un}_{x_}' in Z else {})
        if not info: Z={k_:Z[k_] for k_ in Z.files}
        hung=bool(info and info.get('hung'))      # already hung in the acting pose (drapepose.py): its weights are final
        for g in ('brace_l','brace_r'):
            if g+'_v' in Z and not hung: Z[g+'_w']=settle(Z,g)
        for g in ('sweater','shirt','tshirt','blouse') if p.get('settle',True) else ():
            if g+'_v' in Z and 'trousers_v' in Z and Z[g+'_v'][:,2].min()<Z['trousers_v'][:,2].max():
                Z[g+'_w']=Z[g+'_w'] if hung else settle(Z,g); lowest=Z['trousers_v'][:,2].max()-.026; F=Z[g+'_F']; k_=Z[g+'_v'][F][...,2].max(1)>lowest; ids=np.unique(F[k_]); inv_=-np.ones(len(Z[g+'_v']),int); inv_[ids]=np.arange(len(ids)); Z[g+'_F']=inv_[F[k_]]
                for x_ in 'US': Z.update({f'{g}_{x_}':Z[f'{g}_{x_}'][k_]} if f'{g}_{x_}' in Z else {})
                for x_ in ('v','w','m','v0'): Z.update({f'{g}_{x_}':Z[f'{g}_{x_}'][ids]} if f'{g}_{x_}' in Z else {})
        if 'tie_v' in Z and 'shirt_v' in Z:      # what lies on the shirt moves exactly as the shirt does
            for g in ('tie','placket','buttons'):
                if g+'_v' in Z: dd_,i_=cKDTree(Z['shirt_v']).query(Z[g+'_v'],6); q_=1/(dd_+.002)**2; q_/=q_.sum(1,keepdims=True); Z[g+'_w']=(Z['shirt_w'][i_]*q_[...,None]).sum(1).astype(np.float32)
        for g,(kind,col) in wear.items():
            knit=kind in('rib','argyle','jersey','knit','rib0')
            v,F,w,uvc=(Z[f'{g}_{t}'] for t in 'vFwU'); ex_=info['pieces'][g] if info else {}; ob=mesh(f'{n}_{g}',v,F); ob.data.uv_layers.new(name='UVMap').data.foreach_set('uv',(smoothuv(F,uvc) if knit else uvc).astype(np.float32).ravel()); 
            tail_=Z['trousers_tail'] if g=='trousers' and 'trousers_tail' in Z else Z[g+'_m'] if g+'_m' in Z else None
            if tail_ is not None: ob.data.attributes.new('tailoring','FLOAT_VECTOR','POINT').data.foreach_set('vector',tail_.astype(np.float32).ravel())
            if g+'_S' in Z: ob.data.uv_layers.new(name='UVsleeve').data.foreach_set('uv',(smoothuv(F,Z[g+'_S']) if knit else Z[g+'_S']).astype(np.float32).ravel()); ob.data.uv_layers.active_index=0; ex_=dict(ex_,sleeveuv=True)
            r_=ob.data.attributes.new('rest','FLOAT_VECTOR','POINT'); r_.data.foreach_set('vector',(Z[g+'_v0'] if g+'_v0' in Z else v).astype(np.float32).ravel()); w=w*(w>.01); w/=w.sum(1,keepdims=True); big=g in('sweater','trousers') or (info and len(v)>8000 and g not in('boots','soles')); bind(ob,arm,w,names,(26 if info and 'UpLeg' not in g and g not in('trousers',) else 8) if big and not light and g+'_v0' not in Z else 0)
            th=ex_.get('thick',.0016 if big else 0.)
            if light:
                goal=dict(boots=1500,soles=500,trousers=5000,coat=5000).get(g,3500 if big else 1000)
                if len(v)>goal*1.15: ob.modifiers.new('few','DECIMATE').ratio=goal/len(v); bpy.context.view_layer.objects.active=ob; bpy.ops.object.modifier_move_to_index(modifier='few',index=0); bpy.ops.object.modifier_apply(modifier='few')
            else:
                if th: so=ob.modifiers.new('thick','SOLIDIFY'); so.thickness=th; so.offset=1
                if not (fast and len(v)>5000): s2=ob.modifiers.new('sub','SUBSURF'); s2.levels=0; s2.render_levels=1
            ob.data.materials.append(cloth(f'{n}_{g}',col,kind if kind!='rib0' else 'wool') if info is None else fabric(f'{n}_{g}',col,kind,ex_,light))
        # hide skin that clothes cover, so it can never poke through
        z=b[:,2]; aw=W[:,[i for i,x in enumerate(names) if 'Arm' in x]].sum(1); hd=W[:,[i for i,x in enumerate(names) if 'Hand' in x]].sum(1); show=np.zeros(len(b)); show[hd>.35]=1
        if info and info.get('sleeve'):   # bare below the sleeve's end
            for x in 'lr':
                e0,e1=(J[JI['forearm_'+x]],J[JI['hand_'+x]]) if info['sleeve']['seg']=='fore' else (J[JI['upper_arm_'+x]],J[JI['forearm_'+x]]); d_=(e1-e0)/np.linalg.norm(e1-e0); side=np.sign(b[:,0])==np.sign(e1[0]); show[side&(aw+hd>.5)&((b-e0)@d_>np.linalg.norm(e1-e0)*info['sleeve']['fr']-.035)]=1
        for x in 'lr': show[np.linalg.norm(b-J[JI['hand_'+x]],axis=1)<.055]=1
        nk=J[JI['neck_01']]; show[(z>nk[2]+p.get('bare',.030)-(.10 if p.get('bare') is not None else 0)*np.clip((nk[1]-.02-b[:,1])/.06,0,1))&(np.abs(b[:,0])<.12)]=1; 
        if info:   # skin shows wherever nothing lies over it, plus one ring that tucks in under the edge
            V_=[];F__=[];o_=0; near=np.zeros(len(b),bool)
            for g in info['order']:
                if g in('boots','soles','buttons','buckle','clasps'): continue
                v_,f_=cut0(g),Z[g+'_F']; V_.append(v_); F__.append(f_+o_); o_+=len(v_)
                if len(v_)>3000: near|=(cKDTree(v_).query(b)[0]<.035)&(cKDTree(v_[edges(f_)]).query(b)[0]>.022)
            T_=BVHTree.FromPolygons(np.concatenate(V_).tolist(),np.concatenate(F__).tolist()); nb=np.zeros_like(b); a_=np.cross(b[Q[:,2]]-b[Q[:,0]],b[Q[:,3]]-b[Q[:,1]]); [np.add.at(nb,Q[:,i_],a_) for i_ in range(4)]; nb/=np.maximum(np.linalg.norm(nb,axis=1,keepdims=True),1e-12); show=np.zeros(len(b))
            for i_ in np.where((z>J[JI['thigh_l']][2])&~near)[0]:
                q_=b[i_]-nb[i_]*.004; h_=T_.ray_cast(Vector(q_.tolist()),Vector(nb[i_].tolist()),.055); show[i_]=h_[0] is None
            show[(z<J[JI['spine_03']][2]+.05)&(aw+hd<.4)]=0; e_=show[Q].min(1); show=np.zeros(len(b)); [np.maximum.at(show,Q[:,i_],e_) for i_ in range(4)]   # stray single points don't count
            show[(z>nk[2]+p.get('throat',-.012))&(np.abs(b[:,0])<.050)&(b[:,1]<nk[1]-.01)&(z<nk[2]+.12)]=1; show[(z>nk[2]+.030)&(np.abs(b[:,0])<.11)]=1
            if info.get('sleeve'):
                for x in 'lr':
                    e0,e1=(J[JI['forearm_'+x]],J[JI['hand_'+x]]) if info['sleeve']['seg']=='fore' else (J[JI['upper_arm_'+x]],J[JI['forearm_'+x]]); d_=(e1-e0)/np.linalg.norm(e1-e0); show[(np.sign(b[:,0])==np.sign(e1[0]))&(aw+hd>.6)&((b-e0)@d_>np.linalg.norm(e1-e0)*info['sleeve']['fr']-p.get('tuck',.034))]=1
            for r_ in range(2): f_=show[Q].max(1)*(1 if r_==0 else (z[Q].mean(1)>nk[2]-.10)&(np.abs(b[Q][...,0].mean(1))<.18)); [np.maximum.at(show,Q[:,i_],f_) for i_ in range(4)]
        off=np.zeros_like(b)      # inside a sleeve the arm is a little thinner, so no skin can come through when the wrist turns
        for x in 'lr':
            seg=info['sleeve']['seg'] if info and info.get('sleeve') else 'fore' if not info else None
            if not seg: continue
            e0,e1=(J[JI['forearm_'+x]],J[JI['hand_'+x]]) if seg=='fore' else (J[JI['upper_arm_'+x]],J[JI['forearm_'+x]]); L_=np.linalg.norm(e1-e0); d_=(e1-e0)/L_; u_=(b-e0)@d_; mine=(np.sign(b[:,0])==np.sign(e1[0]))&(aw+hd>.6)
            if info: uc=L_*info['sleeve']['fr']
            else: vs_=Z['sweater_v']; vs_=vs_[np.sign(vs_[:,0])==np.sign(e1[0])]; uc=np.percentile(((vs_-e0)@d_)[np.linalg.norm(np.cross(vs_-e0,d_),axis=1)<.07],99.7)-.003; show[mine&(u_<uc-.030)]=0
            s_=np.clip((uc-.004-u_)/.016,0,1); s_=s_*s_*(3-2*s_)*mine; rd=b-e0-u_[:,None]*d_; rl=np.linalg.norm(rd,axis=1); off-=rd/np.maximum(rl,1e-6)[:,None]*(s_*np.minimum(.0055,.25*rl))[:,None]
        if info and p.get('sink'):   # under a buttoned shirt the throat and collarbones lie a little deeper
            sm3=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); nb_=np.zeros_like(b); a_=np.cross(b[Q[:,2]]-b[Q[:,0]],b[Q[:,3]]-b[Q[:,1]]); [np.add.at(nb_,Q[:,i_],a_) for i_ in range(4)]; nb_/=np.maximum(np.linalg.norm(nb_,axis=1,keepdims=True),1e-12); off-=nb_*(p['sink']*sm3((nk[2]+.010-z)/.014)*sm3((z-nk[2]+.16)/.05)*(aw+hd<.4))[:,None]
        if info and 'skin_off' in Z: off=off+Z['skin_off']      # drawn in under the hung cloth (drapepose.py)
        for kb_ in me.shape_keys.key_blocks: co_=np.empty(len(b)*3,np.float32); kb_.data.foreach_get('co',co_); kb_.data.foreach_set('co',co_+off.astype(np.float32).ravel())
        co_=np.empty(len(b)*3,np.float32); me.vertices.foreach_get('co',co_); me.vertices.foreach_set('co',co_+off.astype(np.float32).ravel())
        knuckles(o,arm,b,J,Q)
        if info and 'skin_hide' in Z: show[Z['skin_hide']]=0
        show[S['keep'][figure.HIDE]]=0; g=o.vertex_groups.new(name='shown'); g.add(np.where(show>0)[0].tolist(),1.,'REPLACE'); mk=o.modifiers.new('under clothes','MASK'); mk.vertex_group='shown'
    if p.get('armhair') and not light:   # hair on the forearms and the backs of the hands
        from scipy.spatial import cKDTree; ah=dict(p['armhair']); rg=np.random.default_rng(p['seed']+9); N=int(ah.get('N',3000)/(2 if fast else 1)); nb_=np.zeros_like(b); a_=np.cross(b[Q[:,2]]-b[Q[:,0]],b[Q[:,3]]-b[Q[:,1]]); [np.add.at(nb_,Q[:,i_],a_) for i_ in range(4)]; nb_/=np.maximum(np.linalg.norm(nb_,axis=1,keepdims=True),1e-12); R_=[];D__=[];NN=[]
        for x in 'lr':
            e0,e1,md=J[JI['forearm_'+x]],J[JI['hand_'+x]],J[JI['middle_01_'+x]]; d_=(e1-e0)/np.linalg.norm(e1-e0); i5,i2=J[JI['little_01_'+x]],J[JI['index_01_'+x]]; bk=np.cross(i2-e1,i5-e1); bk/=np.linalg.norm(bk); bk=bk if bk[2]>0 else -bk; cen=b[Q].mean(1); u_=(cen-e0)@d_/np.linalg.norm(e1-e0); sd=(np.sign(cen[:,0])==np.sign(e1[0]))&((aw+hd)[Q].min(1)>.7); up_=np.clip((nb_[Q].mean(1)@bk+.35)/.9,0,1); wq=sd*up_*np.interp(u_,[.02,.2,.85,1.05,1.30,1.36],[.5,1.,.9,.35,.18,0.]); r0,q0=figure.sample(b,Q,wq,N,rg); n0=nb_[Q[q0]].mean(1); n0/=np.linalg.norm(n0,axis=1,keepdims=True); g0=d_*.9+(i5-i2)/np.linalg.norm(i5-i2)*.55+rg.normal(size=(N,3))*.28; g0-=n0*(g0*n0).sum(1,keepdims=True); g0/=np.linalg.norm(g0,axis=1,keepdims=True); R_.append(r0); D__.append(g0); NN.append(n0)
        r0,g0,n0=map(np.concatenate,(R_,D__,NN)); L0=ah.get('L',.012)*rg.uniform(.5,1.15,(len(r0),1,1)); uu=np.linspace(0,1,5)[None,:,None]; st=r0[:,None]+(g0[:,None]*uu+n0[:,None]*(uu*.42-.28*uu*uu))*L0+rg.normal(size=(len(r0),1,3))*.0016*uu**2; h_=figure.tubes(n+'_armhair',st,ah.get('rad',.000032)*(1.35 if fast else 1.),figure.darkhair(n+'_armhair',tuple(ah.get('col',(.10,.062,.038))),.45),{},{},None,.2); dd,ii=cKDTree(b).query(r0,3); w0=1/(dd+1e-4); w0/=w0.sum(1,keepdims=True); wt=(W[ii]*w0[...,None]).sum(1); wt=np.repeat(wt,15,0); h_.shape_key_clear() if h_.data.shape_keys else None; bind(h_,arm,wt,names,0)
    if p.get('dq'):
        for m_ in [q_ for ob in bpy.data.objects if ob.type=='MESH' for q_ in ob.modifiers]:
            if m_.type=='ARMATURE': m_.use_deform_preserve_volume=True   # a turned forearm keeps its thickness
    s2=o.modifiers.new('sub','SUBSURF'); s2.levels=0; s2.render_levels=sub; co=bpy.data.collections.new(n); sc.collection.children.link(co)
    for ob in list(sc.collection.objects): sc.collection.objects.unlink(ob); co.objects.link(ob)
    return arm,o,H,b,J,names
if __name__=='__main__':
    n,out=sys.argv[1:3]; reset(); person(n); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out,compress=True); print('saved',out,round(os.path.getsize(out)/1e6,1),'MB')
