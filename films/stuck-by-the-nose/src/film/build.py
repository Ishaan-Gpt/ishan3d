"""One Blender scene for one piece of the film (act.SEG). build(seg, cast='rough'|'full') -> camera. All movement comes from act.py, nothing is keyed by hand here."""
import sys,os,math,time,numpy as np,bpy
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.environ.get('WORLD',__import__('os').environ.get('NOSE','.')+'/world')]
from mathutils import Matrix
import wl,act,people,cam as CAM
from act import *
import perf,mathutils,stretch as ST
def cb(o,typ='OBJECT'):
    from bpy_extras import anim_utils
    if not o.animation_data: o.animation_data_create()
    ad=o.animation_data
    if not ad.action: ad.action=bpy.data.actions.new(o.name+'_a'); ad.action_slot=ad.action.slots.new(typ,o.name)
    return anim_utils.action_ensure_channelbag_for_slot(ad.action,ad.action_slot)
def key(o,path,fr,vals,typ='OBJECT'):
    c=cb(o,typ); v=np.asarray(vals,float); v=v[:,None] if v.ndim==1 else v; one=v.shape[1]==1 and path.split('.')[-1] not in('location',)
    for i in range(v.shape[1]):
        fc=c.fcurves.find(path,index=i)
        if fc: c.fcurves.remove(fc)
        fc=c.fcurves.new(path,index=i); fc.keyframe_points.add(len(fr)); fc.keyframe_points.foreach_set('co',np.stack([np.asarray(fr,float),v[:,i]],1).ravel()); fc.keyframe_points.foreach_set('interpolation',np.full(len(fr),1,int)); fc.update()
def m2q(M):
    q=np.array([Matrix(np.asarray(m).tolist()).to_quaternion()[:] for m in M])
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0: q[i]*=-1
    return q
def keym(o,fr,Ms):
    Ms=np.array(Ms); o.rotation_mode='QUATERNION'; key(o,'location',fr,Ms[:,:3,3]); key(o,'rotation_quaternion',fr,m2q(Ms[:,:3,:3]))
SHAPES={}; FRAMES=[]
act_names=lambda:dict(W='maya',A='argyle',B='bald',P='pink',C='cutters',L='ladder',H='chief')
def play(w,arm,face,fr,ts,poses=None,save=None):
    """put act's poses on an armature with mixamorig bones"""
    sk=SK[w]; Ws=[];Ps=[];F=[];raws=[]
    for t in ts: p=(poses or WHO[w])(t); a,b=p.fk(); Ws.append(a.copy()); Ps.append(b.copy()); F.append(dict(p.keys)); raws.append(getattr(p,'raw',None))
    Wm,P=np.array(Ws),np.array(Ps); R0,p0=sk.R0,sk.p0; inv={v:k for k,v in MX.items()}; Q={}
    for i,j in enumerate(J):
        b=arm.data.bones[MX[j]]; q=I[inv[b.parent.name]] if b.parent else -1; D=Wm[:,i] if q<0 else np.einsum('fba,fbc->fac',Wm[:,q],Wm[:,i]); quat=m2q(np.einsum('ba,fbc,cd->fad',R0[i],D,R0[i])); pb=arm.pose.bones[MX[j]]; pb.rotation_mode='QUATERNION'; key(arm,f'pose.bones["{MX[j]}"].rotation_quaternion',fr,quat); Q[MX[j]]=quat
        if q<0: loc=(P[:,i]-p0[i])@R0[i]/sk.k; key(arm,f'pose.bones["{MX[j]}"].location',fr,loc)
    V={}; n=len(fr); r=np.random.default_rng(ord(w)); bt=np.cumsum(r.uniform(1.4,3.2,40))-1.
    for i,(t,k) in enumerate(zip(ts,F)):
        lid=k.pop('lid',0); bl=max(0,min(1,1.5*max(1-abs((t-b)/.09) for b in bt)));
        for e in ('blinkL','blinkR'): k[e]=max(k.get(e,0),lid,bl)
        for a,v in k.items():
            for nm in FACE.get(a,[a]):
                x=V.setdefault(nm,np.full(n,REST.get(nm,0.))); x[i]=max(x[i],float(v)) if v>=0 else v
    for a,v in REST.items(): V.setdefault(a,np.full(n,v))
    if 'eyeWide_L' in V:
        for s in 'LR': V['eyeBlink_'+s]=np.maximum(V['eyeBlink_'+s]-.17*np.clip(V['eyeWide_'+s]*1.6,0,1)*(V['eyeBlink_'+s]<.4),0)
    if all(x is not None for x in raws): V={k:np.array([x.get(k,0.) for x in raws]) for k in sorted({k for x in raws for k in x})}
    kb=face.data.shape_keys
    for q in kb.key_blocks: q.slider_max=2; q.slider_min=-1
    for nm,v in V.items():
        if nm in kb.key_blocks: key(kb,f'key_blocks["{nm}"].value',fr,v,'KEY')
    SHAPES[w]=V
    if save: np.savez_compressed(save,frames=np.array(fr),bones=np.array(list(Q)),quat=np.stack(list(Q.values()),1).astype('f'),hips=loc.astype('f') if 0 else ((P[:,0]-p0[0])@R0[0]/sk.k).astype('f'),scale=sk.k,**{'face_'+a:v.astype('f') for a,v in V.items()})
    return Wm,P
def prop(mod,name,fr,Ms):
    o=bpy.data.objects[name]; keym(o,fr,Ms); return o
def build(seg,cast='rough',pad=2,step=1,detail='std',save=None,net=True):
    import office,chair2 as CH,ring as RG,tools
    st,f0,f1,who=SEG[seg]; f0=int(os.environ.get('F0',f0)); f1=int(os.environ.get('F1',f1)); who=os.environ.get('ONLY',who); fr=list(range(f0-pad,f1+pad+1)); 
    # poses are asked for inside the piece only: the same second can belong to two pieces at a join
    lim=lambda f:min(max(f,f0-.4),f1+.4)/FPS; ts=[lim(f) for f in fr]
    sc=bpy.context.scene; sc.render.fps=FPS; sc.frame_start=f0; sc.frame_end=f1
    if st in('office','desk'): office.build()
    else:
        import station; station.build()
    ch=CH.build(detail=detail,hook=(0,1.044)); HOME[:]=ch.home; HD0=None; rg=RG.build(R=.0076)
    keym(ch.root,fr,[chair(t)[0] for t in ts])
    C=[chair(t) for t in ts]; hk=np.array([HOME+c[0][:3,:3].T@c[1] for c in C]); hk=np.array([np.linalg.inv(c[0][:3,:3])@(ST.hook5(t)-c[0][:3,3]) if seg=='s5' and t>26.5 and wstate(t)['on']>.5 else h for h,c,t in zip(hk,C,ts)]); key(ch.hook,'location',fr,hk)
    for f,c in zip(fr,C): 
        if f==fr[0] or c[2]!=C[fr.index(f)-1][2]: ch.grip(f,c[2])
    cs=ch.hook.constraints.get('ring'); 
    # everything of van space hangs on an empty, so the station can turn round it
    if st=='street' or seg=='s4':
        import van; v=van.build(); dl=np.array([K(t,(17,1),(19.33,1),(19.50,-.02),(19.56,-.004),(19.6,0),(20.05,0),(20.12,.05),(20.36,1.04),(20.5,.98),(22,1)) for t in ts])
        for e,s_ in((v.dl,-1),(v.dr,1)): key(e,'rotation_euler',fr,np.stack([0*dl,0*dl,s_*np.radians(108)*np.clip(dl+(.0 if s_<0 else -.0),-.01,1.05)],1))
        jolt=np.array([[spring(t,18.72,.03,5,7)*0,0,spring(t,18.70,-.03,4,7)+spring(t,19.48,-.012,6,8)+K(t,(19.6,0),(19.78,.02),(19.95,-.012),(20.1,0))] for t in ts]); jolt=jolt+perf.prop('b13','van',19.)[:3,3]; key(v.root,'location',fr,jolt)
        S=wl.coll('station'); hold=wl.empty('world_turn',(0,0,0),S)
        for o in list(S.all_objects):
            if o.parent is None and o is not hold: o.parent=hold
        # street: rear doors look away from the building; station: they look at it
        if st=='street': hold.location=(1.5,4.0,0); hold.rotation_euler.z=0
        else: hold.location=(2.2,0,0); hold.rotation_euler.z=math.pi
        VM=mathutils.Matrix(perf.prop('b13','van',19.).tolist())   # the van stands where the acting has it, and the world hangs on the van
        v.root.rotation_euler=VM.to_euler(); bpy.context.view_layer.update(); hold.matrix_world=VM@hold.matrix_world
        for (x,yy) in ((0,1.2),): wl.area((x,-.35,1.75),(0,.4,1.0),.8,32,(1,.93,.82),'van_fill',.8,wl.coll('van'))
    # people
    acts={}; FRAMES[:]=list(fr); SHAPES.clear()
    for w in who:
        people.DETAIL=cast=='full'
        arm,me=people.rough(w) if cast=='rough' or (cast=='mix' and w=='W') else people.load(w,seg)
        if cast=='mix' and w!='W': people.flat(w)
        acts[w]=play(w,arm,me,fr,ts,save=f'{save}/{seg}_{w}.npz' if save else None)
    for w,nm in(('W','maya'),('A','argyle'),('B','bald')):   # closed lids lie over a slightly smaller eye, so nothing wet shows through them
        if w not in SHAPES or nm+'_eye0' not in bpy.data.objects: continue
        V=SHAPES[w]; b=[np.clip(np.broadcast_to(np.asarray(V.get('eyeBlink_'+a,0.),float),(len(fr),))+.45*np.broadcast_to(np.asarray(V.get('eyeSquint_'+a,0.),float),(len(fr),)),0,1.2) for a in 'LR']
        for i in(0,1):
            e=bpy.data.objects[nm+f'_eye{i}']; side=0 if e.matrix_world.translation.x>0 else 1; q=np.clip((b[side]-.55)/.4,0,1); s0=np.array(e.scale); key(e,'scale',fr,[list(s0*(1-.10*x)) for x in q])
        for o in bpy.data.objects:
            if o.name.startswith(nm+'_tear'):
                x=np.mean([v.co.x for v in o.data.vertices]); q=b[0 if x>0 else 1]; key(o,'hide_render',fr,[float(y>.7) for y in q])
    # her ring follows her nose and points where the net pulls
    W_,P_=acts['W']; hi=I['head']; sk=SK['W']; RM=[]
    for i,t in enumerate(ts):
        H=W_[i,hi]; q=P_[i,hi]+H@(sk.sept-sk.p0[hi]); o=wstate(t); d=o['dir'] if o['sept'] is not None else nrm(H@np.array([0,-.55,-.83]))
        if seg=='s2' and 5.4<t<183/30-.005:   # hanging free, then it swings up and into the hole of the net
            o1=wstate(183/30+.004); dh=o1['H'].T@o1['dir']; d0=np.array([.0,-.36,-.93]); u=K(t,(5.62,0),(6.04,1)); an=np.arccos(np.clip(d0@dh/np.linalg.norm(d0),-1,1)); d=nrm(H@(np.sin((1-u)*an)*d0/np.linalg.norm(d0)+np.sin(u*an)*dh))
        if seg=='s5' and t>26.5: RM.append(ST.ring5(t)); continue   # from here on the pliers have a say
        tw=K(t,(5.6,0),(6.3,8),(7.26,14),(7.74,96),(7.86,86),(8.0,90),(8.03,97),(8.1,90),(40,90)) if t<8.5 and seg!='s1' else 90
        if seg in('s6',): tw=0
        y=d; x=H@np.array([1,0,0]); x=nrm(x-y*(x@y)); x=rot(y,tw)@x; z=x; xx=np.cross(y,z); RM.append(M4(np.stack([xx,y,z],1),q+d*.0072))
    keym(rg.root,fr,RM)
    if seg=='s6': rg.root.scale=(.001,)*3   # it was cut off at the station
    rg.obj.data.shape_keys.key_blocks['open'].slider_max=1.5
    if seg=='s5': key(rg.obj.data.shape_keys,'key_blocks["open"].value',fr,[ST.ropen(t) for t in ts],'KEY')
    # props
    PR=lambda n:[ST.prop(n,t) for t in ts]
    def fill(L):
        """hold the first and last known place"""
        k=[i for i,x in enumerate(L) if x is not None]; return [L[min(k,key=lambda j:abs(j-i))] for i in range(len(L))] if k else None
    if seg=='s2':
        for n in('pen','butter'):
            q=PR(n); 
            if any(x is not None for x in q): getattr(tools,n)(); prop(tools,n,fr,fill(q)); key(bpy.data.objects[n],'scale',fr,[[1 if x is not None else .001]*3 for x in q])
    if seg=='s5':
        for n,o_ in(('cutters',1.),('pliers',1.)):
            r_=(tools.cutters() if n=='cutters' else tools.pliers(0)); prop(tools,r_.name if hasattr(r_,'name') else n,fr,fill(PR(n))); a_=np.array(fill([None if x is None else float(x) for x in PR(n+'_open')]))
            for h_,s_ in(('L',1),('R',-1)): key(bpy.data.objects[('cutters_blade_' if n=='cutters' else 'pliers_half_')+h_],'rotation_euler',fr,[[0,0,s_*math.radians(x)] for x in a_])
        r_=tools.ladder(); LD=[np.array(m,float) for m in fill(PR('ladder'))]
        for m in LD: m[2,3]+=.035   # over her shoulder, not through it
        prop(tools,r_.name if hasattr(r_,'name') else 'ladder',fr,LD)
    if seg in('s3','s4'):
        bk=np.array([x[:3,3] for x in fill(PR('belt_chair'))]); end=np.load(os.path.join(perf.D,'b14_chair.npz'))['prop_belt_chair'][0][:3,3]; An=np.array([-.93,.30,.95]); r3=lambda v:tuple(map(float,v))
        def at_end(nm,A_,E_,hide):   # the buckle sits at the end of its strap and points along it
            g=bpy.data.objects[nm+'_buckle']; g.location=r3(E_); d=mathutils.Vector(r3(E_-A_)); g.rotation_mode='QUATERNION'; g.rotation_quaternion=mathutils.Vector((1,0,0)).rotation_difference(d)
            for h in hide: o_=bpy.data.objects[nm+h]; o_.hide_render=o_.hide_viewport=True
            return g
        m1=An*.62+end*.38-[0,.05,.05]; m2=An*.25+end*.75-[0,.03,.03]; b=tools.belt([r3(An),r3(m1),r3(m2),r3(end)],'belt',(0,0,1)); g=at_end('belt',m2,end,('_bk','_bt')); bpy.data.objects['belt_tg'].location=(.012,0,0)
        m3=np.array([.205,-.163,.552]); up2=(0,-1.,0); g0=end+(m3-end)*.10; V3=mathutils.Vector; qd=lambda d:V3((1,0,0)).rotation_difference(V3(r3(d)))
        path=lambda M,k:(lambda S:[r3(S[0]),r3(S[0]*.45+S[2]*.55+[.055,.004,-.05]),r3(S[2]),r3(S[3]),r3(S[4]),r3(S[5]*(1-k)+(end+(m3-end)*.45)*k),r3(S[6]*(1-k)+(end+(m3-end)*.12)*k)])([np.array([.43,-.10,.02]),0]+[ap(M,q) for q in([.300,-.155,.44],[.250,-.161,.528])]+[ap(M,np.array([.205,-.163,.541]))*(1-k)+m3*k]+[ap(M,q) for q in([.155,-.160,.5405],[.085,-.150,.5405])])
        i7=min(range(len(fr)),key=lambda q:abs(fr[q]-570)); M7=np.linalg.inv(np.array(C[i7][0],float)); ks=[1. if seg!='s3' else float(perf.st(f,562.5,566.5)) for f in fr]; Mr=[np.array(c[0],float)@M7 if k<1 else np.eye(4) for c,k in zip(C,ks)]
        tools.belt(path(np.eye(4),1.),'belt2',up2); g2=at_end('belt2',end,m3,('_tg',)); g2.location=r3(g0)
        if seg=='s3':   # until his hand takes it, the buckle lies on the seat and rides along with the chair; the strap goes over the side down to its fixed point on the floor
            w2=bpy.data.objects['belt2_web']; w2.shape_key_add(name='Basis'); lq,ll,sk_=[],[],[]; Rr=mathutils.Quaternion((1,0,0),-math.pi/2); q1=qd(m3-end)
            for n_,(f,k,M) in enumerate(zip(fr,ks,Mr)):
                if k<1:
                    old=set(bpy.data.objects); tools.belt(path(M,k),'beltx',up2); nw=[o for o in bpy.data.objects if o not in old]; co=np.empty(len(w2.data.vertices)*3); next(o for o in nw if o.name.endswith('_web')).data.vertices.foreach_get('co',co)
                    for o in nw: bpy.data.objects.remove(o)
                    sk=w2.shape_key_add(name=f'f{f}'); sk.data.foreach_set('co',co)
                    sk_.append(f)
                a_,b_=ap(M,np.array([.085,-.150,.5405])),ap(M,np.array([.155,-.160,.5405])); q0=qd(b_-a_)@Rr; lq.append(list(q0.slerp(q1,k))); ll.append(list((a_+(b_-a_)*.12)*(1-k)+g0*k))
            for f0_ in sk_: key(w2.data.shape_keys,f'key_blocks["f{f0_}"].value',fr,[float(f==f0_) for f in fr],'KEY')
            g2.rotation_mode='QUATERNION'; key(g2,'location',fr,ll); key(g2,'rotation_quaternion',fr,lq)
        L_,Q_,S_=[],[],[]; v0=mathutils.Vector(r3(end-An))
        for e_ in(bk if seg=='s3' else [end]*len(fr)):   # the strap runs from the wall to the hand
            v=mathutils.Vector(r3(np.array(e_)-An)); k=v.length/v0.length; q=v0.rotation_difference(v); S_.append([k]*3); Q_.append(list(q)); L_.append(list(mathutils.Vector(r3(An))-k*(q@mathutils.Vector(r3(An)))))
        b.rotation_mode='QUATERNION'; key(b,'location',fr,L_); key(b,'rotation_quaternion',fr,Q_); key(b,'scale',fr,S_)
    if seg=='s6':
        g=bpy.data.objects['standdesk']; g.location=(0,-.10,0); g.rotation_euler.z=math.pi
        for o in list(g.children_recursive):
            if '_mon' in o.name: o.hide_render=True; o.hide_viewport=True
    if net:
        gr=[c[2] for c in C]; hn=np.array(hk)
        if seg=='s2':   # the net is caught over six frames, fast and with a little spring, not in one
            for f_,w_ in {178:.10,179:.36,180:.70,181:.96,182:1.05}.items():
                if f_ in fr and 183 in fr: i_=fr.index(f_); gr[i_]=1.; hn[i_]=HOME+(hk[fr.index(183)]-HOME)*w_
        netbake(ch,seg,detail,fr,hn,gr,[c[0] for c in C],W_,P_)
    # camera
    co=CAM.make(seg,fr,ts,acts); return co,ch,acts
BALLS=[((0,-.1195,1.5065),.0108),((.0105,-.1110,1.4990),.0082),((-.0105,-.1110,1.4990),.0082),((0,-.1065,1.5290),.0092),((0,-.1040,1.4740),.0118),((.012,-.1000,1.4720),.0105),((-.012,-.1000,1.4720),.0105),((0,-.0980,1.4540),.0150)]
def netbake(ch,seg,detail,fr,hk,grip,Ms,W_,P_,sub=4):
    """solve the net for the hook places, with her nose, lips and chin pushing it; kept on disk under a name made from the input"""
    import hashlib,chair_net; sk=SK['W']; hi=I['head']; import facefield as FF; FH=FF.fields(SHAPES.get('W',{}),len(fr)); RH=np.array([M[:3,:3].T@W_[i,hi] for i,M in enumerate(Ms)]); OH=np.array([(P_[i,hi]-M[:3,3])@M[:3,:3] for i,M in enumerate(Ms)]); c=np.array([a for a,_ in BALLS]); r=np.array([b for _,b in BALLS])+.0012; B=np.array([((W_[i,hi]@(c-sk.p0[hi]).T).T+P_[i,hi]-M[:3,3])@M[:3,:3] for i,M in enumerate(Ms)])
    h=hashlib.md5(np.round(np.r_[hk.ravel(),grip,B.ravel(),FH[:,::9,::9].ravel()],5).tobytes()+detail.encode()+str(__import__('chair2').NV).encode()+b'lay2').hexdigest()[:10]; f=__import__('os').environ.get('NOSE','.')+f'/cache/net_{seg}_{h}.pc2'
    if not os.path.exists(f):
        net=ch.net; net.setup(h=1/(FPS*sub)); fin=~net.pin; fin[net.M]=False
        def col(b,h=None,R=None,O=None):
            def g(Z):
                Z,ix=ch.collide(Z); D=Z[:,None]-b[None]; d=np.linalg.norm(D,axis=2); q=d-r; j=q.argmin(1); hit=np.where((q.min(1)<0)&fin)[0]
                if len(hit): Z=Z.copy(); v=D[hit,j[hit]]; Z[hit]=b[j[hit]]+v*(r[j[hit]]/np.maximum(d[hit,j[hit]],1e-6))[:,None]
                if h is not None:
                    dq,s_=FF.push((Z-O)@R+sk.p0[hi],h); s_=s_[fin[s_]]
                    if len(s_): Z=Z.copy(); Z[s_]+=dq[s_]@R.T; hit=np.r_[hit,s_]
                return Z,np.r_[ix,hit]
            return g
        def lay(i,Z):
            """threads between knots bend over the lips and chin too"""
            dq,_=FF.push((Z-OH[i])@RH[i]+sk.p0[hi],FH[i],gap=.0030,depth=.03); w=np.clip((np.linalg.norm(Z-hk[i],axis=1)-.004)/.008,0,1)[:,None]; return Z+(dq*w)@RH[i].T
        global _part
        def _part(ab):
            """one stretch of frames; it starts 14 frames early so the net is already moving"""
            i0,i1=ab; j0=max(0,i0-14); X=net.settle(hk[j0],col(B[j0],FH[j0],RH[j0],OH[j0])) if grip[j0]>.5 else net.rest.copy(); V=np.zeros_like(X); out=[X]
            for i in range(j0+1,i1):
                g=grip[i]>.5; a=hk[i-1] if grip[i-1]>.5 else X[net.M]
                for k in range(sub): u=(k+1)/sub; X,V=net.step(X,V,a+(hk[i]-a)*u if g else None,col(B[i-1]+(B[i]-B[i-1])*u,FH[i],RH[i-1]+(RH[i]-RH[i-1])*u,OH[i-1]+(OH[i]-OH[i-1])*u))
                out.append(X)
            return np.array(out[i0-j0:],'f')
        import multiprocessing as mp; n=len(fr); m=max(1,min(12,n//40)); e=np.linspace(0,n,m+1).astype(int)
        with mp.get_context('fork').Pool(4) as P: out=np.concatenate(P.map(_part,list(zip(e[:-1],e[1:])),1)).astype(float)
        chair_net.write_pc2(f+'.part',(lay(i,net.expand(x)) for i,x in enumerate(out)),net.nv,fr[0]); os.replace(f+'.part',f)
    m=ch.netobj.modifiers.new('cache','MESH_CACHE'); m.cache_format='PC2'; m.filepath=f; m.frame_start=fr[0]; m.play_mode='SCENE'; m.interpolation='LINEAR'; m.forward_axis='POS_Y'; m.up_axis='POS_Z'
