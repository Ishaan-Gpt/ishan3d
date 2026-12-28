"""Clothes for anyone: every piece is cut from that person's own body, eased out, draped, and bound with the body's weights.
python3 wardrobe.py argyle   -> ../rig/argyle_clothes.npz (pieces: points, faces, weights, picture coordinates, marks) + a list of what each piece is made of
Recipes at the end: OUTFIT. Pieces: top (jumper, shirt, T-shirt, blazer, coat), trousers, shoes, belt, shirt collar, stand collar, lapels, tie, ribbon (braces), front panel."""
import sys; from where import WORK,SRC; from clothes import *; from mathutils.bvhtree import BVHTree; from scipy.ndimage import gaussian_filter1d as g1
def evenout(v,F,w,aw,top):
    """where the body's own net has a tight knot of tiny faces on the front, that patch is laid again as an even grid, so the cloth has nothing to gather at"""
    T=BVHTree.FromPolygons(v.tolist(),[list(dict.fromkeys(f)) for f in F.tolist()]); 
    for sg in (1,-1):
        a=.5*np.linalg.norm(np.cross(v[F[:,2]]-v[F[:,0]],v[F[:,3]]-v[F[:,1]]),axis=1); med=np.median(a); c=v[F].mean(1); af=aw[F].max(1); k=np.where((c[:,0]*sg>.03)&(np.abs(c[:,0])<.19)&(c[:,1]<0)&(af<.3)&(c[:,2]<top-.06)&(c[:,2]>top-.40))[0]
        if not len(k) or a[k].min()>.10*med: continue
        small=k[a[k]<.10*med]; mid=np.median(c[small],0); inn=set(np.unique(F[small[np.linalg.norm(c[small]-mid,axis=1)<.03]]).tolist()); 
        for grow in range(9):
            fs=np.isin(F,list(inn)).any(1); e=np.stack([F[fs],np.roll(F[fs],-1,1)],-1).reshape(-1,2); q=np.sort(e,1); _,iv,ct=np.unique(q,axis=0,return_inverse=True,return_counts=True); bd=e[ct[iv.ravel()]==1]; bd=bd[bd[:,0]!=bd[:,1]]; L=np.linalg.norm(v[bd[:,0]]-v[bd[:,1]],axis=1)
            if np.median(L)>.85*np.sqrt(med) and len(bd)%2==0 and len(np.unique(bd[:,0]))==len(bd): break
            inn=set(np.unique(F[fs]).tolist())
        nx=dict(bd.tolist()); loop=[bd[0,0]]
        while nx[loop[-1]]!=loop[0] and len(loop)<=len(bd): loop.append(nx[loop[-1]])
        n=len(loop)
        if n!=len(bd) or n%2: print('knot left',n,len(bd)); continue
        A_=n//4; B_=(n-2*A_)//2; P=v[loop]; g=np.zeros((A_+1,B_+1),int)-1; bt=np.arange(B_+1); g[0,:]=np.array(loop)[bt]; g[:,B_]=np.array(loop)[B_+np.arange(A_+1)]; g[A_,::-1]=np.array(loop)[(B_+A_+bt)%n]; g[::-1,0]=np.array(loop)[(2*B_+A_+np.arange(A_+1))%n]
        X=np.zeros((A_+1,B_+1,3)); m=g>=0; X[m]=v[g[m]]; s_=np.linspace(0,1,A_+1)[:,None,None]; t_=np.linspace(0,1,B_+1)[None,:,None]; C=(1-s_)*X[:1]+s_*X[-1:]+(1-t_)*X[:,:1]+t_*X[:,-1:]-((1-s_)*(1-t_)*X[0,0]+s_*(1-t_)*X[-1,0]+(1-s_)*t_*X[0,-1]+s_*t_*X[-1,-1]); X=np.where(m[...,None],X,C)
        for _ in range(30): Y=X.copy(); Y[1:-1,1:-1]=(X[2:,1:-1]+X[:-2,1:-1]+X[1:-1,2:]+X[1:-1,:-2])/4; X=Y
        new=np.argwhere(~m); wv=np.zeros((len(new),w.shape[1])); kt=cKDTree(v); wo=[]
        for r_,(y_,x_) in enumerate(new): h=T.find_nearest(Vector(X[y_,x_].tolist())); X[y_,x_]=np.array(h[0]); d,i=kt.query(X[y_,x_],6); q=1/(d+.003); wv[r_]=(w[i]*q[:,None]).sum(0)/q.sum(); g[y_,x_]=len(v)+r_
        G=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4); v=np.r_[v,X[new[:,0],new[:,1]]]; w=np.r_[w,wv]; n0=normals(v,F[fs])[loop].sum(0); G=G if normals(v,G)[loop].sum(0)@n0>0 else G[:,::-1]; F=np.r_[F[~fs],G]; ids=np.unique(F); inv=-np.ones(len(v),int); inv[ids]=np.arange(len(ids)); print('knot of',fs.sum(),'faces laid again as',A_,'x',B_); v,w,F=v[ids],w[ids],inv[F]; aw=aw_v0(w)
    return v,F,w
class Dress:
    def __init__(D_,n):
        s=D_.s=reset(); s.gravity=(0,0,-9.8); D_.n=n; D_.arm,D_.o,D_.W,D_.names,D_.b,D_.J,D_.a,D_.eyes,D_.fl=make(n); b,W,names=D_.b,D_.W,D_.names; Q=D_.Q=np.fromfile(D+'arr_f_body.Uint16Array',np.uint16).reshape(-1,4).astype(int); I=D_.I={x:i for i,x in enumerate(names)}; D_.P=P=lambda x:D_.J[JI[x]]
        D_.hw=W[:,[i for x,i in I.items() if 'Hand' in x]].sum(1); D_.aw=W[:,[i for x,i in I.items() if x.endswith(('LeftArm','RightArm','ForeArm','ForeArmRoll'))]].sum(1); D_.fw=W[:,[i for x,i in I.items() if 'ForeArm' in x]].sum(1); D_.head=W[:,I['Head']]; D_.feet=W[:,[i for x,i in I.items() if 'Foot' in x or 'Toe' in x]].sum(1); D_.nb=normals(b,Q)
        A_=nbr(Q,len(b)); sb=b.copy()
        for _ in range(24): sb=sb+.6*((A_@sb)-sb)
        sb+=D_.nb*np.clip(((b-sb)*D_.nb).sum(1),0,.0022)[:,None]; D_.col=meshobj('body_c',sb,Q); D_.col.modifiers.new('c','COLLISION'); D_.col.collision.thickness_outer=.002; D_.col.collision.cloth_friction=8
        D_.nk=P('neck_01'); D_.hip=P('thigh_l')[2]; D_.waist=D_.hip+PEOPLE[n].get('waist',.13); D_.out={}; D_.info={}; D_.size=np.ptp(b[:,2])/1.65; D_.chin=b[S['keep'][S['li'][18]]]; D_.sleeve=None
        tb=b[(np.abs(b[:,2]-P('spine_05')[2])<.02)&(D_.aw<.3)]; D_.x0=np.abs(tb[:,0]).max()*.62; D_.r0=np.abs(tb[:,0]).max()-D_.x0
        print(n,'hip',D_.hip.round(3),'neck',D_.nk.round(3),'waist',D_.waist.round(3),'half chest',np.abs(tb[:,0]).max().round(3))
    def put(D_,name,v,F,w,U=None,marks=None,**info):
        D_.out[name]=(v,F,w,np.zeros((len(F),4,2)) if U is None else U,np.zeros((len(v),3)) if marks is None else marks); D_.info[name]=info
    def neck(D_,kind,p):
        nk=D_.nk; crew=nk[2]+.034-.034*np.clip((nk[1]-p[:,1])/.05,-.3,1.)
        if kind=='crew': return crew+getattr(D_,'up',0.)
        if kind=='low': return crew-.018-.030*np.clip((nk[1]-p[:,1])/.05,0,1)
        zv,hw=D_.vee; return np.where(p[:,1]<nk[1],np.minimum(crew,zv+np.maximum(np.abs(p[:,0])-D_.gap,0)*(nk[2]-.004-zv)/hw),crew)
    def top(D_,name,ease=.004,sleeve=('fore',1.),neck='crew',hem=None,tuck=True,arm=0.,collide=(),frames=26,drape_=None,pts=9000,hold=True,flare=0.,sag=0.,open_=None,tailored=False,fall=.10,**info):
        b,W,Q,P,nk=D_.b,D_.W,D_.Q,D_.P,D_.nk; names=D_.names; lim=np.ones(len(b),bool); hemz=D_.waist-.045 if hem is None else hem; skirt=not tuck and hemz<D_.hip-.02; hb=D_.hip-.004 if skirt else hemz; seg,fr=sleeve; ends={}
        for x in 'lr':
            a_,e_=(P('forearm_'+x),P('hand_'+x)) if seg=='fore' else (P('upper_arm_'+x),P('forearm_'+x)); d=e_-a_; l=np.linalg.norm(d); d/=l; side=np.sign(b[:,0])==np.sign(P('hand_'+x)[0]); cutw=(D_.fw+D_.hw>.5) if seg=='fore' else (D_.aw+D_.hw>.5); lim&=~(((b-a_)@d>l*fr)&side&cutw)
            if seg!='fore': lim&=~(side&(D_.fw+D_.hw>.55))
            ends[x]=(a_+d*l*fr,d)
        legs=W[:,[i for x,i in D_.I.items() if 'Leg' in x]].sum(1); keep=lim&(D_.hw<.6)&(D_.head<.35)&(b[:,2]>hb-.030)&(b[:,2]<D_.neck(neck,b)+(.012 if neck not in('crew','low') else 0)); 
        v,F,w,ids=cut(b,Q,W,keep); globals().__setitem__('aw_v0',lambda w:aw_(w,names)); v,F,w=evenout(v,F,w,aw_(w,names),nk[2]); v=v+normals(v,F)*.004; v,F,w=split(v,F,w); v,F,w=split(v,F,w) if len(v)<pts else (v,F,w); N=nbr(F,len(v)); ed=edges(F); am=np.clip(aw_(w,names)*1.3-.2,0,1)
        if hemz<D_.hip+.05:   # hangs over the hips: one skirt round both legs
            lo=np.clip((D_.hip+.09-v[:,2])/.10,0,1); lo=lo*lo*(3-2*lo)*(aw_(w,names)<.3); c0=np.array([0,P('pelvis')[1]+.004]); ang=np.arctan2(v[:,0],-(v[:,1]-c0[1])); r_=np.hypot(v[:,0],v[:,1]-c0[1]); ring=v[(np.abs(v[:,2]-D_.hip-.05)<.02)&(aw_(w,names)<.3)]; ra=np.arctan2(ring[:,0],-(ring[:,1]-c0[1])); rr=np.hypot(ring[:,0],ring[:,1]-c0[1]); tg=np.array([np.percentile(rr[np.abs((ra-t+np.pi)%(2*np.pi)-np.pi)<.18],85) for t in np.linspace(-np.pi,np.pi,73)]); tg=g1(tg,2,mode='wrap'); R_=np.maximum(np.interp(ang,np.linspace(-np.pi,np.pi,73),tg)*(1+flare*lo),0); v[:,0]=v[:,0]*(1-lo)+np.sin(ang)*R_*lo; v[:,1]=v[:,1]*(1-lo)+(c0[1]-np.cos(ang)*R_)*lo
        if tailored: v=D_.cutshape(v,w,hb,fall,[D_.out[k_][0] for k_ in collide if k_ in D_.out])
        v=level(v,N,ed,(v[:,2]<hb+.035)&(aw_(w,names)<.3),lambda p:np.c_[p[:,:2],np.full(len(p),hb)])
        if skirt: v,F,w=D_.skirt(v,F,w,hb,hemz,flare,open_); N=nbr(F,len(v)); ed=edges(F); am=np.clip(aw_(w,names)*1.3-.2,0,1)
        for x in 'lr': h_,d_=ends[x]; v=level(v,N,ed,(np.linalg.norm(v-h_,axis=1)<.115*D_.size),lambda p:p-((p-h_)@d_)[:,None]*d_)
        if neck in('crew','low'):   # the neck edge slides along the skin onto one clean curve
            kb=cKDTree(b)
            def onneck(p):
                p=p.copy(); 
                for _ in range(6):
                    n_=D_.nb[kb.query(p)[1]]; g_=p[:,2]-D_.neck(neck,p); gy=(D_.neck(neck,p+[0,.004,0])-D_.neck(neck,p-[0,.004,0]))/.008; gr=np.c_[0*g_,-gy,1+0*g_]; gt=gr-n_*(gr*n_).sum(1,keepdims=True); st=-gt*(g_/((gt*gt).sum(1)+.06))[:,None]; sl_=np.linalg.norm(st,axis=1,keepdims=True); p+=st*np.minimum(1,.010/np.maximum(sl_,1e-9))
                o_=np.argsort(np.arctan2(p[:,0],-(p[:,1]-nk[1]))); q=p[o_]; q=np.stack([g1(q[:,k_],2.2,mode='wrap') for k_ in range(3)],1); d_,i_=kb.query(q); s_=((q-b[i_])*D_.nb[i_]).sum(1); q+=D_.nb[i_]*np.maximum(.0035-s_,0)[:,None]; p[o_]=q; return p
            v=level(v,N,ed,(v[:,2]>nk[2]-.135)&(np.abs(v[:,0])<.19)&(aw_(w,names)<.45),onneck,18)
        if neck not in('crew','low'):
            zv,hw=D_.vee; sl=(nk[2]-.004-zv)/hw; fr_=lambda p:(p[:,1]<nk[1]-.01)&(p[:,2]<nk[2]-.02)&(p[:,2]>zv-.03)&(np.abs(p[:,0])<hw+D_.gap+.03)
            def pj(p): q=p.copy(); x_=D_.gap+np.maximum(p[:,2]-zv,0)/sl; q[:,0]=np.where(p[:,0]>=0,x_,-x_)*np.where(p[:,2]<zv+.002,np.minimum(np.abs(p[:,0])/D_.gap,1) if D_.gap>.004 else 1,1); q[:,2]=np.maximum(p[:,2],zv); return q
            v=level(v,N,ed,fr_(v),pj,10)
        for _ in range(3): d=(N@v)-v; d[ed]=0; v=v+.5*d
        nm=normals(v,F); tp_=1-.68*np.clip(1-np.min([np.linalg.norm(v-ends[x][0],axis=1) for x in 'lr'],0)/(.26*D_.size),0,1)**.7 if tailored else 1.; v=v+nm*((ease*(1-am)+(ease+arm)*am)*tp_)[:,None]; pin=np.zeros(len(v)); dk=np.full(len(v),9.)
        top_=v[:,2]>nk[2]-.055 if neck in('crew','low') else (v[:,2]>nk[2]-.075); pe=np.zeros(len(v),bool); pe[ed]=True; hemE=pe&(v[:,2]<hemz+.02)&(aw_(w,names)<.3); cuff=np.zeros(len(v),bool)
        for x in 'lr': cuff|=pe&(np.linalg.norm(v-ends[x][0],axis=1)<.12*D_.size)
        pinned=pe&~hemE if not tuck else pe; pin[pinned]=1.; dk=cKDTree(v[pinned]).query(v)[0]; pin=np.maximum(pin,np.clip(1-dk/.02,0,1)); up_=np.clip((v[:,2]-nk[2]+.03)/.05,0,1)*(aw_(w,names)<.5); pin=np.maximum(pin,up_) 
        if neck not in('crew','low'): pin=np.maximum(pin,np.clip(1-cKDTree(v[pe&fr_(v)]).query(v)[0]/.05,0,1)*.9)
        if tailored:   # a jacket or a coat holds its cut: shoulders, hips and skirt keep their shape, the rest only creases a little
            sm_=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); sj=np.minimum(np.linalg.norm(v-P('upper_arm_l'),axis=1),np.linalg.norm(v-P('upper_arm_r'),axis=1)); pin=np.maximum(pin,.94*sm_((D_.hip+.16-v[:,2])/.09)*(aw_(w,names)<.4)); pin=np.maximum(pin,.94*sm_((.21-sj)/.13)); pin=np.maximum(pin,.55*(1-am)+.25*am)
        for k in collide:
            if k in D_.out: q=meshobj('col_'+name+k,D_.out[k][0],D_.out[k][1]); q.modifiers.new('c','COLLISION'); q.collision.thickness_outer=.003; q.collision.cloth_friction=10
        v=drape(name,v,F,D_.col,pin,**dict(dict(grow=.028,frames=frames,stiff=12,bend=.35,mass=.3),**(drape_ or {}))); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('col_'+name)]
        if not tailored and PEOPLE[D_.n].get('fem',0)>0: from calmchest import calmfront; v=calmfront(v,aw_(w,names),max(hemz+.01,D_.waist-.03),nk[2]-.05)      # over the chest it falls in one even curve
        if tailored:   # no small facets left by the cloth
            N=nbr(F,len(v)); ed=edges(F); eb=np.stack([F,np.roll(F,-1,1)],-1).reshape(-1,2); s_=np.sort(eb,1); _,iv_,ct_=np.unique(s_,axis=0,return_inverse=True,return_counts=True); er=eb[ct_[iv_.ravel()]==1]; er=np.concatenate([er,er[:,::-1]]); dr=np.maximum(np.bincount(er[:,0],minlength=len(v)),1)[:,None]
            for _ in range(int(tailored)):
                for lam in (.55,-.57): d=(N@v)-v; d[ed]=(np.stack([np.bincount(er[:,0],v[er[:,1],j],len(v)) for j in range(3)],1)/dr-v)[ed]; v=v+lam*d
        if not tuck and not skirt:   # a coat's skirt follows the hips more than the legs
            lg=[i for x_,i in D_.I.items() if 'UpLeg' in x_ or x_.endswith('Leg')]; mv=w[:,lg]*.65; w=w.copy(); w[:,lg]-=mv; w[:,[i for x_,i in D_.I.items() if x_.endswith('Hips')][0]]+=mv.sum(1)
        if tuck: snug(v,F,b,D_.nb,D_.waist-.09,D_.waist+.03,.0025+ease*.3)
        D_.sleeve=(ends,seg,fr) if D_.sleeve is None or True else D_.sleeve
        # picture coordinates in metres. Body: round the chest by distance below the arms, flat front and back above them, running over the shoulder without a pinch. Sleeves: along and round the arm, kept apart
        cy=np.interp(v[:,2],[D_.waist-.1,D_.waist,nk[2]-.25,nk[2]],[P('pelvis')[1],P('spine_03')[1]-.02,P('spine_05')[1]-.02,nk[1]]); x0,r0=D_.x0,D_.r0; ax_=np.abs(v[:,0]); sgx=np.where(v[:,0]>=0,1.,-1.); f_=-(v[:,1]-cy); ph=np.arctan2(np.maximum(ax_-x0,0),f_); per=4*x0+2*np.pi*r0; aw2=aw_(w,names); L_=np.zeros(len(v)); mid_=2*x0+np.pi*r0
        st=np.where(ax_<x0,np.where(f_>0,ax_,mid_-ax_),x0+r0*ph)   # 0 at the front middle .. mid_ at the back middle
        tor=aw2<.75; bx=np.arange(0,ax_[tor].max()+.02,.012); zr=np.full(len(bx),np.nan); yr=zr.copy()
        for i_,x_ in enumerate(bx):
            k=np.where(tor&(np.abs(ax_-x_)<.012))[0]
            if len(k)>3: m_=k[np.argsort(-v[k,2])[:6]]; zr[i_]=v[m_,2].mean(); yr[i_]=v[m_,1].mean()
        ok_=~np.isnan(zr); zr,yr=(g1(np.interp(bx,bx[ok_],q_[ok_]),2.5,mode='nearest') for q_ in (zr,yr)); ZR=np.interp(ax_,bx,zr); YR=np.interp(ax_,bx,yr); arc=ZR.max()-np.hypot(np.maximum(ZR-v[:,2],0),v[:,1]-YR)-(ZR.max()-ZR)*.35; pit=P('upper_arm_l')[2]-.10*D_.size; tt=np.clip((v[:,2]-pit)/(.09*D_.size),0,1); tt=tt*tt*(3-2*tt); vv=v[:,2]*(1-tt)+arc*tt
        fc=v[F].mean(1); fax=np.abs(fc[:,0]); front=fc[:,1]<np.interp(fax,bx,yr); sg=np.where(fc[:,0]>=0,1.,-1.)[:,None]; pl=np.where(front[:,None],ax_[F],mid_-ax_[F]); cs=v[F][...,0]*sg; pl=np.where(front[:,None],cs,mid_-cs); stf=np.where(np.abs(cs)<x0,np.where((f_[F]>0),cs,mid_-cs),st[F]); uf=stf*(1-tt[F])+pl*tt[F]; U=np.stack([uf*sg/per,vv[F]],-1); SL=np.zeros((len(F),4,2))
        for x,sg_ in (('l',1),('r',-1)): L,A,R,_=around(v,[P('upper_arm_'+x),P('forearm_'+x),P('hand_'+x)+(P('hand_'+x)-P('forearm_'+x))*.2]); k=fc[:,0]*sg_>0; U2=faceuv(A/(2*np.pi),L,F,1.); U2[...,0]*=.36*D_.size; SL[k]=U2[k]; kv=(aw2>.25)&(v[:,0]*sg_>0); L_[kv]=L[kv]
        D_.sl=getattr(D_,'sl',{}); D_.sl[name]=SL
        marks=np.stack([v[:,2],L_,np.clip(aw2*2-.5,0,1)],1); D_.put(name,v,F,w,U,marks,per=float(per),hem=float(hemz),arm=float(L_.max()) if L_.max()>.1 else 9.,**info); return v,F,w
    def cutshape(D_,v,w,hb,fall,over=()):
        """a jacket or coat is cut to hang from the chest and the shoulder blades, not to follow the body: every level is a smooth oval that may only narrow slowly downwards"""
        from scipy.ndimage import gaussian_filter,maximum_filter; from scipy.spatial import ConvexHull
        P,names=D_.P,D_.names; aw=aw_(w,names)+w[:,[i for i,x in enumerate(names) if 'Hand' in x]].sum(1); pit=P('upper_arm_l')[2]-.075*D_.size; zs=np.arange(pit+.10,hb-.05,-.006); th=np.linspace(-np.pi,np.pi,145); tor=aw<.16; vo=np.concatenate([v[tor]]+[x[(x[:,2]>D_.hip-.03)&(np.abs(x[:,0])<.30)] for x in over]); c=P('spine_03')[1]*.5+P('pelvis')[1]*.5-.01; R=np.zeros((len(zs),145))
        for i,z in enumerate(zs):
            q=vo[np.abs(vo[:,2]-z)<.012][:,:2]-[0,c]
            if len(q)<12: R[i]=R[i-1] if i else .12; continue
            q=np.r_[q,q*[-1,1]]; h=q[ConvexHull(q).vertices]; a_=np.stack([np.sin(th),-np.cos(th)],1); e0,e1=h,np.roll(h,-1,0); d=e1-e0; den=a_[:,None,0]*d[None,:,1]-a_[:,None,1]*d[None,:,0]; t_=(e0[None,:,0]*d[None,:,1]-e0[None,:,1]*d[None,:,0])/np.where(np.abs(den)<1e-9,1e-9,den); u_=(e0[None,:,0]*a_[:,None,1]-e0[None,:,1]*a_[:,None,0])/np.where(np.abs(den)<1e-9,1e-9,den); R[i]=np.where((u_>=-1e-6)&(u_<=1+1e-6)&(t_>0),t_,0).max(1)
        for i in range(1,len(zs)): R[i]=np.maximum(R[i],R[i-1]-fall*.006*np.where(zs[i]>pit-.02,0,1)-(.0 if zs[i]<pit-.02 else .0))
        R=np.concatenate([R[:,:-1]]*3,1); R=gaussian_filter(maximum_filter(R,(7,5))+.002,(5,6),mode='nearest')[:,144:288]; R=np.c_[R,R[:,:1]]
        from scipy.interpolate import RegularGridInterpolator; f=RegularGridInterpolator((-zs,th),R,bounds_error=False,fill_value=None); an=np.arctan2(v[:,0],-(v[:,1]-c)); r=np.hypot(v[:,0],v[:,1]-c); r1=f(np.c_[np.clip(-v[:,2],-zs[0],-zs[-1]),an]); s=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1)); k=s((pit+.085-v[:,2])/.075)*s((.62-aw)/.35); r2=r1*k+r*(1-k); v=v.copy(); v[:,0]*=r2/np.maximum(r,1e-6); v[:,1]=c+(v[:,1]-c)*r2/np.maximum(r,1e-6); return v
    def skirt(D_,v,F,w,hb,hemz,flare,open_):
        """the part of a coat below the hips: one clean tube grown down from the hip line, cut open at the front if it should be"""
        names=D_.names; aw=aw_(w,names); e=np.stack([F,np.roll(F,-1,1)],-1).reshape(-1,2); s=np.sort(e,1); _,ix,inv,ct=np.unique(s,axis=0,return_index=True,return_inverse=True,return_counts=True); bd=e[ct[inv.ravel()]==1]; bd=bd[(np.abs(v[bd][...,2]-hb).max(1)<.045)&(aw[bd].max(1)<.35)]; nx=dict(bd.tolist()); st=bd[np.argmin(v[bd[:,0],1]),0]; loop=[st]
        while nx.get(loop[-1],st)!=st and len(loop)<len(bd)+2: loop.append(nx[loop[-1]])
        if len(loop)<len(bd): print('hip loop',len(loop),'of',len(bd))
        loop=np.array(loop); m=len(loop); L=v[loop]; sp_=np.linalg.norm(L-np.roll(L,-1,0),axis=1).mean(); K=max(int(np.ceil((hb-hemz)/sp_)),3); c=np.array([0,(L[:,1].min()+L[:,1].max())/2]); sm=np.stack([g1(L[:,j],4,mode='wrap') for j in range(2)],1); V=[v]; W=[w]; FF=[F]; o=len(v); up=[[i for x,i in D_.I.items() if x.endswith(sd+'UpLeg')][0] for sd in('Left','Right')]; hp=[i for x,i in D_.I.items() if x.endswith('Hips')][0]; prev=loop
        tv,_,tw=D_.out['trousers'][:3]; tk=cKDTree(tv)
        for r in range(1,K+1):
            u=r/K; k_=min(1,u*2.5); q=L[:,:2]*(1-k_)+sm*k_; q=c+(q-c)*(1+flare*u*.6); V.append(np.c_[q,np.full(m,hb-(hb-hemz)*u)]); dt,it=tk.query(V[-1],16); kt=1/(dt+.01)**2; kt/=kt.sum(1,keepdims=True); wt=(tw[it]*kt[...,None]).sum(1); wt=np.stack([g1(wt[:,j],5,mode='wrap') for j in range(wt.shape[1])],1); s_=min(1,u*1.3)*.92; wr=w[loop]*(1-s_)+wt*s_; W.append(wr/wr.sum(1,keepdims=True)); new=o+np.arange(m); FF.append(np.stack([np.roll(prev,-1),prev,new,np.roll(new,-1)],1)); prev=new; o+=m
        v=np.concatenate(V); w=np.concatenate(W); F=np.concatenate(FF)
        if open_:      # cut away below the button
            zt,sl=open_; g=lambda z:np.maximum(zt-z,0)*sl+.002*(z<zt); front=v[:,1]<D_.P('pelvis')[1]; cutv=front&(np.abs(v[:,0])<g(v[:,2])); F=F[~cutv[F].any(1)]; ids=np.unique(F); inv=-np.ones(len(v),int); inv[ids]=np.arange(len(ids)); v,w,F=v[ids],w[ids],inv[F]
            N=nbr(F,len(v)); ed=edges(F); sel=(v[:,1]<D_.P('pelvis')[1])&(v[:,2]<zt+.02)&(np.abs(v[:,0])<g(v[:,2])+.035)&(v[:,2]>hemz+.001)
            def pj(p): q=p.copy(); q[:,0]=np.where(p[:,0]>=0,1,-1)*g(p[:,2]); return q
            v=level(v,N,ed,sel,pj,14)
        return v,F,w
    def trousers(D_,name='trousers',leg=(.0605,.0615,.0665),ease=.005,hemz=.052,shoes=('boots','soles'),drape_=None,snugoff=.0058,tail=True,**info):
        b,W,Q,P=D_.b,D_.W,D_.Q,D_.P; hip,waist=D_.hip,D_.waist; k_=D_.size; z=b[:,2]
        for nm_ in shoes: bo=meshobj('col_'+nm_,*D_.out[nm_][:2]); bo.modifiers.new('c','COLLISION'); bo.collision.thickness_outer=.003; bo.collision.cloth_friction=14
        keep=(D_.feet<.97)&(D_.hw+D_.aw<.05)&(z<waist+.012)&(z>.056); v,F,w,ids=cut(b,Q,W,keep); v=v+normals(v,F)*ease; v,F,w=split(v,F,w)
        for x,sg in (('l',1),('r',-1)):
            ax=[P('thigh_'+x),P('shin_'+x),P('foot_'+x)+[0,0,-.06]]; L,A,R,C=around(v,ax); k=(v[:,0]*sg>0)&(v[:,2]<hip-.06); zz=v[:,2]; kz=P('shin_'+x)[2]; want=np.interp(zz,[.03,kz-.16,kz,hip-.16,hip-.02],[leg[0]*k_,leg[1]*k_,leg[2]*k_,.0,.0]); r=v-C; hz=r*[1,1,0]; hr=np.linalg.norm(hz,axis=1); t=np.maximum(hr+.006+ease*.6,want*(1-.10*np.cos(2*np.arctan2(hz[:,1],hz[:,0])))); bl=np.clip((hip-.06-zz)/.12,0,1); v[k]=(C+hz/np.maximum(hr,1e-6)[:,None]*(hr*(1-bl)+t*bl)[:,None]+(v-C)*[0,0,1])[k]
        v,F,w=split(v,F,w); N=nbr(F,len(v)); ed=edges(F); fixed=np.zeros(len(v),bool); fixed[ed]=True
        v=level(v,N,ed,v[:,2]<.2,lambda p:np.c_[p[:,:2],np.full(len(p),hemz)]); v=level(v,N,ed,v[:,2]>waist-.05,lambda p:np.c_[p[:,:2],np.full(len(p),waist+.012)]); cr=np.exp(-(v[:,0]/.05)**2)*np.clip(1-np.abs(v[:,2]-hip+.05)/.09,0,1)
        for i_ in range(70): d=(N@v)-v; d[fixed]=0; v=v+.5*d*(1. if i_<22 else cr[:,None])
        wn=np.clip(1-(waist+.012-v[:,2])/.02,0,1); d,i=cKDTree(b).query(v); ins=((v-b[i])*D_.nb[i]).sum(1); v+=D_.nb[i]*np.clip(.006-ins,0,.02)[:,None]*(d<.03)[:,None]
        v=drape(name,v,F,D_.col,wn,**dict(dict(grow=.024,frames=40,stiff=14,bend=.7,mass=.40),**(drape_ or {}))); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('col_')]
        cr2=np.exp(-(v[:,0]/.045)**2)*np.clip(1-np.abs(v[:,2]-hip+.055)/.075,0,1)
        for _ in range(60): d=(N@v)-v; v=v+.5*d*cr2[:,None]
        U=np.zeros((len(F),4,2)); L_=np.zeros(len(v))
        for x,sg in (('l',1),('r',-1)): L0,A,R,_=around(v,[P('thigh_'+x)+[0,0,.3],P('shin_'+x),P('foot_'+x)]); k=v[F].mean(1)[:,0]*sg>0; U2=faceuv(A/(2*np.pi)*.5,v[:,2],F,.5); U[k]=U2[k]
        snug(v,F,b,D_.nb,waist-.10,waist+.02,snugoff); marks=np.stack([v[:,2],np.abs(v[:,0]),v[:,1]],1); D_.put(name,v,F,w,U,marks,**info); 
        if tail: D_.tailor(name)
        [D_.trim(k_,name,getattr(D_,'bootedge',.050),.06) for k_ in shoes[:1]]
        return v,F,w
    def tailor(D_,name):
        """where the seams, the pressed front crease, the fly and the pockets run (distance at every point)"""
        v,F,w,U,_=D_.out[name]; P,hip,waist=D_.P,D_.hip,D_.waist; N2=normals(v,F)
        def line(sel,score,zs):
            P_=[]
            for zz_ in zs:
                k_=np.where(sel&(np.abs(v[:,2]-zz_)<.007))[0]
                if len(k_): t_=k_[np.argsort(-score[k_])[:5]]; P_.append(v[t_].mean(0))
            P_=np.array(P_); return np.c_[g1(P_[:,0],2.5),g1(P_[:,1],2.5),P_[:,2]]
        def dist(L_): L_=np.concatenate([np.linspace(a_,b_,14,endpoint=False) for a_,b_ in zip(L_[:-1],L_[1:])]); return cKDTree(L_).query(v)[0]
        seam=np.full(len(v),9.); cre=np.full(len(v),9.); hz_=v[:,2].min()+.006; Zs=np.arange(hz_,waist-.004,.012); fx=lambda z_:np.interp(z_,[P('foot_l')[2],P('shin_l')[2],hip],[abs(P('foot_l')[0]),abs(P('shin_l')[0]),abs(P('thigh_l')[0])])
        for sg in (1,-1):
            me_=v[:,0]*sg>0; so_=line(me_,v[:,0]*sg,Zs); seam=np.minimum(seam,dist(so_)); seam=np.minimum(seam,dist(line(me_&(v[:,2]<hip-.09),-v[:,0]*sg,Zs[Zs<hip-.10]))); cre=np.minimum(cre,dist(line(me_&(v[:,2]<hip-.03),-v[:,1]-1.2*np.abs(np.abs(v[:,0])-np.abs(fx(v[:,2]))),Zs[Zs<hip-.04])))
            top=v[np.argmin(np.abs(v[:,2]-(waist-.036))+np.abs(np.arctan2(v[:,0]*sg,-(v[:,1]-P('pelvis')[1]))-.80)*.12+(~me_)*9)]; bot=so_[np.argmin(np.abs(so_[:,2]-(waist-.185)))]; mid_=[]
            for t_ in np.linspace(0,1,14): q_=top*(1-t_)+bot*t_; mid_.append(v[np.where(me_)[0][np.argmin(((v[me_]-q_)**2).sum(1))]])
            mid_=np.array(mid_); seam=np.minimum(seam,dist(np.c_[g1(mid_[:,0],1.5),g1(mid_[:,1],1.5),g1(mid_[:,2],1.5)]))
        ff=line((np.abs(v[:,0])<.012)&(v[:,1]<P('pelvis')[1]),-v[:,1],np.arange(hip-.055,waist-.004,.012)); seam=np.minimum(seam,dist(np.c_[ff[:,0]*0,ff[:,1:]])); j_=np.array([[.032*np.sin(t_*np.pi/2)**.8,0,hip-.045+.055*(1-np.cos(t_*np.pi/2))] for t_ in np.linspace(0,1,8)]+[[.032,0,z_] for z_ in np.arange(hip+.02,waist-.03,.012)]); j_=np.array([[q_[0],v[np.argmin(np.abs(v[:,0]-q_[0])+np.abs(v[:,2]-q_[2])+(v[:,1]>P('pelvis')[1])*9)][1],q_[2]] for q_ in j_]); fly=dist(j_)
        wb=np.abs(v[:,2]-(waist-.036)); 
        if D_.info[name].get('crease',True): v+=N2*(.0035*np.exp(-(cre/.006)**2)*np.clip((hip-.03-v[:,2])/.06,0,1)*np.clip((v[:,2]-hz_)/.05,.4,1))[:,None]
        v-=N2*(.0012*np.exp(-(seam/.004)**2))[:,None]; D_.out[name]=(v,F,w,U,np.stack([seam,v[:,2],np.minimum(fly,wb)],1))
    def shoes(D_,kind='leather',col=(.014,.0085,.006),sole=(.009,.0075,.0065)):
        bt=boots(D_.b,D_.Q,D_.W,D_.names,D_.J); D_.put('boots',*bt['boots'],kind=kind,col=col); D_.put('soles',*bt['soles'],kind='rubber',col=sole)
    def belt(D_,col=(.012,.0075,.0055),metal=(.80,.56,.24),h=.0135,on='trousers',lift=.0005):
        b,W,P=D_.b,D_.W,D_.P; v=D_.out[on][0]; th=np.arange(120)*2*np.pi/120; tz=D_.waist-.016; T=v[np.abs(v[:,2]-tz)<.02]; cy=(T[:,1].min()+T[:,1].max())/2; a_=np.arctan2(T[:,0],-(T[:,1]-cy)); r_=np.hypot(T[:,0],T[:,1]-cy); rb=np.array([np.percentile(r_[np.abs((a_-t+np.pi)%(2*np.pi)-np.pi)<.12],80) for t in th]); rb=g1(rb,3,mode='wrap')+lift; q=h/.0135
        rows=[np.c_[np.sin(th)*(rb+o_),cy-np.cos(th)*(rb+o_),np.full(120,tz+h_*q)] for h_,o_ in ((-.0135,.000),(-.0140,.0028),(-.0125,.0040),(0,.0043),(.0125,.0040),(.0140,.0028),(.0135,.000))]; bv,bF=ringmesh(np.array(rows)); near=np.where((np.abs(b[:,2]-D_.waist)<.06)&(np.abs(b[:,0])<.26)&(D_.aw<.2))[0]; bw=near_w(bv,b,W,near,24); D_.put('belt',bv,bF,bw,faceuv(np.tile(th/(2*np.pi),7),bv[:,2],bF,1.),kind='leather',col=col)
        fy=cy-rb[0]-.0052; ring=[]
        for i in range(48): t=i/48*2*np.pi; k=.30; ring.append([.0175*np.sign(np.cos(t))*abs(np.cos(t))**k*q,0,.0185*np.sign(np.sin(t))*abs(np.sin(t))**k*q])
        ring=np.array(ring); qa=np.arange(8)*2*np.pi/8; out_=ring/np.linalg.norm(ring,axis=1,keepdims=True); R_=np.array([ring+out_*np.cos(p)*.0017+np.array([0,-1,0])*np.sin(p)*.0015 for p in qa])+[0,fy,tz]; kv,kF=ringmesh(R_); kF=np.r_[kF,[[7*48+i,7*48+(i+1)%48,(i+1)%48,i] for i in range(48)]]; pin=np.array([[x_,0,z_] for x_ in (-.0165*q,.0165*q) for z_ in (-.0011,.0011)])+[0,fy-.0015,tz]; kF=np.r_[kF,[[len(kv),len(kv)+1,len(kv)+3,len(kv)+2]]]; kv=np.r_[kv,pin]; D_.put('buckle',kv,kF,near_w(kv,b,W,np.where((np.abs(b[:,2]-D_.waist)<.09)&(np.abs(b[:,0])<.10)&(b[:,1]<P('pelvis')[1]))[0],24),kind='gold',col=metal)
    # ---- pieces that lie on others
    def tree(D_,names): 
        V=[];F=[];o=0
        for k in names: v,f=D_.out[k][:2]; V.append(v); F.append(f+o); o+=len(v)
        V=np.concatenate(V); F=np.concatenate(F); D_._tv=V; return BVHTree.FromPolygons(V.tolist(),F.tolist())
    def neckring(D_,m=216):
        """distance from the neck's middle to its skin, at every height and direction"""
        b,Q,W=D_.b,D_.Q,D_.W; nk=D_.nk; T=BVHTree.FromPolygons(b.tolist(),Q.tolist()); th=np.arange(m)*2*np.pi/m; zs=np.linspace(nk[2]-.055,D_.chin[2]+.03,22); cy=[]
        for z in zs: q=b[(np.abs(b[:,2]-z)<.012)&(np.abs(b[:,0])<.03)&(b[:,1]>nk[1]-.09)&(b[:,1]<nk[1]+.12)]; cy.append((q[:,1].min()+q[:,1].max())/2 if len(q) else nk[1])
        cy=np.polyval(np.polyfit(zs[:14],cy[:14],1),zs); R=np.full((len(zs),m),np.nan)
        for j,z in enumerate(zs):
            for i,t in enumerate(th): h=T.ray_cast(Vector((0,cy[j],z)),Vector((math.sin(t),-math.cos(t),0))); R[j,i]=h[3] if h[0] is not None and h[3]<.12 else np.nan
        md=np.nanmedian(R[3:14],0); k_=np.isnan(md); md[k_]=np.interp(th[k_],np.r_[th[~k_]-2*np.pi,th[~k_],th[~k_]+2*np.pi],np.tile(md[~k_],3)); R=np.where(np.isnan(R),md,R); R=np.minimum(R,md*1.25); from scipy.ndimage import gaussian_filter; return zs,th,cy,gaussian_filter(R,(1.5,5),mode=('nearest','wrap'))
    def shirtcollar(D_,on,col,kind='cotton',stand=.030,leaf=(.036,.066),gap=.03,spread=.5,off=.006,name='collar',lean=.16,point=.85,rise=.030,drop=.034,closed=True):
        """a folded collar: a stand round the neck, leaves that fall close to it and end in points at the front.
        leaf: depth at the back and at the points; point: how much of the front the points take (radians); gap: half opening at the front"""
        zs,th0,cy,R=D_.neckring(); nk=D_.nk; m=129; s_=np.linspace(-1,1,m); a=np.pi+s_*(np.pi-gap); da=np.minimum(a,2*np.pi-a); sg=np.where(a<np.pi,1.,-1.)   # da: angle from the front middle
        base=nk[2]+rise-drop*(1+np.cos(a))/2*1.05; rad=lambda z,t:np.array([np.interp(z_,zs,R[:,int(round(t_/(2*np.pi)*len(th0)))%len(th0)]) for z_,t_ in zip(z,t)]); yc=lambda z:np.interp(z,zs,cy); T=D_.tree(on); pt=lambda z,r,t:np.c_[np.sin(t)*r,yc(z)-np.cos(t)*r,z]; rows=[]
        r_=g1(rad(base+stand*.5,a),2.5,mode='nearest'); r_=np.maximum(r_,g1(rad(base+stand,a),2.5,mode='nearest'))   # one smooth ring for the whole stand
        for h,o in ((-.35,off-.001),(.1,off),(.55,off),(.92,off+.0006),(1.05,off+.0022),(1.05,off+.0042),(.96,off+.0056)): rows.append(pt(base+stand*h,r_+o,a))
        w_=np.clip(1-(da-gap)/point,0,1); ln=leaf[0]+(leaf[1]-leaf[0])*w_; q0=rows[-1]; out_=np.c_[np.sin(a),-np.cos(a),0*a]; side=np.c_[np.cos(a)*sg,np.sin(a)*sg,0*a]; dirn=np.array([0,0,-1.])*np.cos(lean)+out_*np.sin(lean)+side*(spread*w_**.7)[:,None]; dirn/=np.linalg.norm(dirn,axis=1,keepdims=True); mid=np.array([0,nk[1],nk[2]-.10]); hf=m//2
        for u in np.linspace(.10,1.,10):
            q=q0+dirn*(ln*u)[:,None]; sh=np.zeros((m,3))
            for i in range(m):
                h=T.find_nearest(Vector(q[i].tolist())); 
                if h[0] is None: continue
                c,n_=np.array(h[0]),np.array(h[1]); n_=n_ if n_@(c-mid)>0 else -n_; d=(q[i]-c)@n_; lim=.0032+.0012*u
                if d<lim: sh[i]=n_*(lim-d)
                elif w_[i]>.25 and .014>d>lim+.003: sh[i]=-n_*min((d-lim-.003)*.6,.004)*min(u*1.6,1.)*min(1.,w_[i]*2)
            for lo,hi in ((0,hf),(hf,m)): sh[lo:hi]=np.stack([g1(sh[lo:hi,x_],3.5,mode='nearest') for x_ in range(3)],1)
            q=q+sh
            for _ in range(2):   # never inside what it lies on, and eased along the edge so no dent stays
                need=np.zeros(m); dn=out_*.75+np.array([0,0,.66])
                for i in range(m):
                    h=T.find_nearest(Vector(q[i].tolist())); 
                    if h[0] is None: continue
                    c,n_=np.array(h[0]),np.array(h[1]); n_=n_ if n_@(c-mid)>0 else -n_; need[i]=min(max(.0024-(q[i]-c)@n_,0),.006)
                for lo,hi in ((0,hf),(hf,m)): need[lo:hi]=np.maximum(need[lo:hi]*.8,g1(need[lo:hi],3.,mode='nearest')*1.5)
                q=q+dn*need[:,None]
            rows.append(q)
        R_=np.array(rows); lf=R_[6:].copy(); lf[1:-1]=np.stack([g1(R_[6:][...,x_],1.1,axis=0,mode='nearest') for x_ in range(3)],-1)[1:-1]; R_[6:]=lf; k=len(rows); F=np.array([[j*m+i,j*m+i+1,(j+1)*m+i+1,(j+1)*m+i] for j in range(k-1) for i in range(m-1)]); v=R_.reshape(-1,3); near=np.where((np.abs(D_.b[:,2]-nk[2]-.01)<.10)&(np.abs(D_.b[:,0])<.12)&(D_.head<.5))[0]; w=near_w(v,D_.b,D_.W,near,24); wo=near_w(v,D_.out[on[0]][0],D_.out[on[0]][2],np.arange(len(D_.out[on[0]][0])),8); f_=np.repeat(np.r_[np.zeros(7),np.linspace(.2,1.,10)],m)[:,None]*np.tile(w_,k)[:,None]; w=w*(1-f_)+wo*f_; hd=[i for x_,i in D_.I.items() if x_.endswith(('Head','Neck','Neck1'))]; mv=w[:,hd]*.55; w[:,hd]-=mv; w[:,[i for x_,i in D_.I.items() if x_.endswith('Spine2')][0]]+=mv.sum(1); uu=np.tile(a*.07,k); vv=np.repeat(np.arange(k)*.007,m); D_.put(name,v,F,w,np.stack([uu[F],vv[F]],-1),kind=kind,col=col,thick=.0012)
        g_=D_.out[on[0]]; vs=g_[0].copy(); ta=np.arctan2(vs[:,0],-(vs[:,1]-yc(vs[:,2])))%(2*np.pi); rr=np.hypot(vs[:,0],vs[:,1]-yc(vs[:,2])); rs_=np.interp(ta,a,r_); lv=nk[2]+rise-drop*(1+np.cos(ta))/2*1.05+stand*.30; fr_=np.clip((np.minimum(ta,2*np.pi-ta)-.45)/.35,0,1)
        k_=(vs[:,2]>lv)&(rr<rs_+.022)&(vs[:,2]<lv+.06)&(fr_>0); vs[k_,2]=(vs[:,2]*(1-fr_)+(lv+(vs[:,2]-lv)*.05)*fr_)[k_]; sc=((rs_+off*.45)/np.maximum(rr,1e-6))*fr_+1-fr_; vs[k_,0]*=sc[k_]; y0=yc(vs[:,2]); vs[k_,1]=(y0+(vs[:,1]-y0)*sc)[k_]; D_.out[on[0]]=(vs,)+tuple(g_[1:])      # the shirt's own neck edge ends inside the stand
    def strip(D_,name,path,width,on,off=.0030,cross=7,samples=None,bow=.0,project=True,endpoint=False,**info):
        """a band laid along a path over other pieces: path (k,3), width number or list along it"""
        P_=np.asarray(path,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P_,axis=0),axis=1))]; n=samples or max(8,int(d[-1]/.008)); t=np.linspace(0,d[-1],n); C_=np.stack([np.interp(t,d,P_[:,i]) for i in range(3)],1); C_=np.stack([g1(C_[:,i],1.5,mode='nearest') for i in range(3)],1); wd=np.interp(t/d[-1],np.linspace(0,1,len(np.atleast_1d(width))),np.atleast_1d(width)); T=D_.tree(on); mid=np.array([0,D_.nk[1],D_.nk[2]-.25]); V=[]
        def near(p): h=T.find_nearest(Vector(p.tolist())); c,n_=np.array(h[0]),np.array(h[1]); o=p-np.array([mid[0]*0,mid[1],p[2]]); return c,(n_ if n_@o>0 or abs(n_@o)<1e-4 else -n_)
        N_=np.zeros((n,3)); 
        for i in range(n): c,N_[i]=near(C_[i]); C_[i]=c if project else C_[i]
        N_=np.stack([g1(N_[:,i],2.5,mode='nearest') for i in range(3)],1); N_/=np.linalg.norm(N_,axis=1,keepdims=True); tn=np.gradient(C_,axis=0); tn/=np.linalg.norm(tn,axis=1,keepdims=True); sd=np.cross(tn,N_); sd/=np.linalg.norm(sd,axis=1,keepdims=True)
        for i in range(n):
            for j in range(cross):
                x=(j/(cross-1)-.5)*wd[i]; p=C_[i]+sd[i]*x; c,nn=near(p); 
                h=(p-c)@N_[i]; V.append(p+N_[i]*(off-min(h,off) if project else off)+N_[i]*bow*(1-(2*x/max(wd[i],1e-6))**2))
        V=np.array(V).reshape(n,cross,3); V=np.stack([np.stack([g1(V[:,j,k],1.2,mode='nearest') for k in range(3)],1) for j in range(cross)],1).reshape(-1,3); F=np.array([[i*cross+j,i*cross+j+1,(i+1)*cross+j+1,(i+1)*cross+j] for i in range(n-1) for j in range(cross-1)]); src=on[0]; sv,sw=D_.out[src][0],D_.out[src][2]; dd,ii=cKDTree(sv).query(V,8); ww=1/(dd+.004)**2; ww/=ww.sum(1,keepdims=True); w=(sw[ii]*ww[...,None]).sum(1); uu=np.tile(np.linspace(0,1,cross),n); vv=np.repeat(t,cross); D_.put(name,V,F,w,np.stack([uu[F],vv[F]],-1),kind=info.pop('kind','cotton'),col=info.pop('col',(.5,.5,.5)),**info); return V
    def front(D_,on,x,zs,side=1):
        """points on the front of a piece at sideways place x and heights zs"""
        T=D_.tree([on] if isinstance(on,str) else on); out=[]
        for z,x_ in zip(zs,np.broadcast_to(x,np.shape(zs))): h=T.ray_cast(Vector((float(x_),D_.nk[1]-side*.6,float(z))),Vector((0,side,0))); h[0] is not None and out.append(np.array(h[0]))
        return np.array(out)
    def frontband(D_,name,on,zs,width,off,cross=7,x=0.,bow=0.,sz=2.,sx=.0,hang=False,tip=None,**info):
        """a flat band down the front of other pieces: every row is level and lies straight on what is behind it"""
        T=D_.tree(on); n=len(zs); wd=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(np.atleast_1d(width))),np.atleast_1d(width)); Y=np.full((n,cross),np.nan); X=np.zeros((n,cross)); t_=np.linspace(-1,1,cross)
        for i,z in enumerate(zs):
            for j in range(cross):
                X[i,j]=x+t_[j]*wd[i]/2; h=T.ray_cast(Vector((float(X[i,j]),D_.nk[1]-.6,float(z))),Vector((0,1,0))); 
                if h[0] is not None and h[0][1]<D_.nk[1]-.02: Y[i,j]=h[0][1]
        for j in range(cross):
            k=~np.isnan(Y[:,j]); Y[:,j]=np.interp(np.arange(n),np.where(k)[0],Y[k,j]) if k.sum()>3 else np.nan
        Y=np.where(np.isnan(Y),np.nanmean(Y,1,keepdims=True),Y)
        if hang:   # a tie falls straight from its furthest point, it doesn't go back in under the chest
            f=Y.min(1); 
            for i in range(1,n): f[i]=min(f[i],f[i-1]+.004)
            Y=np.minimum(Y,f[:,None]+.010)*0+f[:,None]+(Y-Y.min(1,keepdims=True))*.6
        Y=np.stack([g1(Y[:,j],sz,mode='nearest') for j in range(cross)],1); Y=np.minimum(Y,Y.min(1,keepdims=True)+.012); V=np.stack([X,Y-off-bow*(1-t_[None]**2),np.repeat(np.asarray(zs)[:,None],cross,1)],-1)
        if tip: k=np.arange(n)>=n-1; V[-1,:,2]-=tip*(1-np.abs(t_)); V[0]+=0
        V=V.reshape(-1,3); F=np.array([[i*cross+j,(i+1)*cross+j,(i+1)*cross+j+1,i*cross+j+1] for i in range(n-1) for j in range(cross-1)]); sv,sw=D_.out[on[0]][0],D_.out[on[0]][2]; w=near_w(V,sv,sw,np.arange(len(sv)),12); uu=V[:,0]-x; vv=V[:,2]; D_.put(name,V,F,w,np.stack([uu[F],vv[F]],-1),np.stack([V[:,2],0*V[:,0],0*V[:,0]],1),**info); return V.reshape(n,cross,3)[:,cross//2]
    def placket(D_,on,x=0.,w=.032,top=-.020):
        i=D_.info[on]; C=D_.frontband('placket',[on],np.linspace(D_.nk[2]+top,D_.waist-.02,46),w,.0014,5,kind=i['kind'],col=i['col'],thick=.0010); D_.buttons(C[5::8]+[0,-.0008,0],.0052,(.75,.74,.70),on)
    def buttons(D_,pts,r,col,on,name='buttons'):
        V=[];F=[];o=0; m=20; sv,sw=D_.out[on][0],D_.out[on][2]
        for p in pts:
            rows=[np.c_[np.sin(t_)*q,0*t_-y,np.cos(t_)*q] for q,y in ((r*.98,.0012),(r,.0022),(r*.92,.0032),(r*.70,.0028),(r*.05,.0026)) for t_ in [np.arange(m)*2*np.pi/m]]; v,f=ringmesh(np.array(rows)); V.append(v+p); F.append(f+o); o+=len(v)
        V=np.concatenate(V); F=np.concatenate(F); D_.put(name,V,F,sw[cKDTree(sv).query(V)[1]],kind='plastic',col=col)
    def button(D_,on,col): D_.buttons(D_.front(on,0.004,[D_.vee[0]-.022]),.0095,col,on)
    def tie(D_,on,col,w=(.030,.046,.066,.080,.083),name='tie'):
        P_=D_.frontband(name,on+(['placket'] if 'placket' in D_.out else []),np.linspace(D_.nk[2]-.030,D_.waist-.010,50),w,.0040,9,bow=.0022,hang=True,tip=.040,sz=3.,kind='silk',col=col,thick=.0016)
        v,F,wt,U,mk=D_.out[name]; k=(P_[1,2]-P_[0,2]); V=[]; c=P_[0]+[0,-.0075,.012]; n=16   # the knot: a small tapered roll
        rows=[]
        for h,rx,ry in ((.019,.008,.004),(.0185,.0200,.0085),(.010,.0205,.0110),(-.004,.0175,.0115),(-.018,.0138,.010),(-.0215,.006,.004)): t_=np.arange(n)*2*np.pi/n; rows.append(np.c_[c[0]+np.sin(t_)*rx,c[1]-np.cos(t_)*ry,np.full(n,c[2]+h)])
        kv,kF=ringmesh(np.array(rows)); sv,sw=D_.out[on[0]][0],D_.out[on[0]][2]; U2=np.zeros((len(kF),4,2)); U2[...,0]=kv[kF][...,0]/.08+.5; U2[...,1]=kv[kF][...,2]; D_.put('knot',kv,kF,sw[cKDTree(sv).query(kv)[1]],U2,kind='silk',col=col)
    def ringstrip(D_,name,on,c,d,r,width,off,**info):
        """a band round an arm or a leg"""
        x=np.cross(d,[0,1,0]); x/=np.linalg.norm(x); y=np.cross(d,x); T=D_.tree([on]); m=64; rows=[]
        for h in np.linspace(-width/2,width/2,6):
            q=[]
            for t in np.arange(m)*2*np.pi/m: di=x*np.cos(t)+y*np.sin(t); h_=T.ray_cast(Vector((c+d*h+di*r).tolist()),Vector((-di).tolist()),r); p=np.array(h_[0]) if h_[0] is not None else c+d*h+di*r*.5; q.append(p+di*off)
            q=np.array(q); q=np.stack([g1(q[:,i],1.5,mode='wrap') for i in range(3)],1); rows.append(q)
        v,F=ringmesh(np.array(rows)); sv,sw=D_.out[on][0],D_.out[on][2]; D_.put(name,v,F,near_w(v,sv,sw,np.arange(len(sv)),8),faceuv(np.tile(np.arange(m)/m,6),np.repeat(np.arange(6)*width/5,m),F,1.),**info)
    def cuffs(D_,on,col,width=.040):
        ends,_,_=D_.sleeve; 
        for x in 'lr': c,d=ends[x]; D_.ringstrip('cuff_'+x,on,c-d*width*.52,d,.12,width,.0030,kind='cotton',col=col,thick=.0025)
    def lapels(D_,on,col,lap=.074,back=.046,notch=(.60,.655)):
        """collar and lapels as one band turned back along the jacket's own neck edge, with a cut notch on each side"""
        v,F,w=D_.out[on][:3]; nk=D_.nk; zv=D_.vee[0]; e=np.sort(np.stack([F,np.roll(F,-1,1)],-1).reshape(-1,2),1); q_,ct=np.unique(e,axis=0,return_counts=True); bd=q_[ct==1]; ok=(v[bd][...,2].min(1)>zv-.012)&(np.abs(v[bd][...,0]).max(1)<.20)&(D_.aw_v(w)[bd].max(1)<.3); bd=bd[ok]; nx={}
        for a_,b_ in bd: nx.setdefault(a_,[]).append(b_); nx.setdefault(b_,[]).append(a_)
        ids=np.array(list(nx)); st=[i_ for i_ in ids if len(nx[i_])==1]; low=lambda s_:ids[np.argmin(v[ids,2]+np.where(v[ids,0]*s_>=0,0,1.))]; cur=st[0] if len(st)==2 else low(1); path=[cur]; seen={cur}
        while True:
            c_=[x_ for x_ in nx[path[-1]] if x_ not in seen]
            if not c_: break
            path.append(c_[0]); seen.add(c_[0])
        P_=v[path]; P_=P_ if P_[0,0]>0 else P_[::-1]; k0=np.argmin(P_[:len(P_)//2,2]); k1=len(P_)//2+np.argmin(P_[len(P_)//2:,2]); P_=P_[k0:k1+1]; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P_,axis=0),axis=1))]; n=161; s_=np.linspace(0,d[-1],n); C=np.stack([g1(np.interp(s_,d,P_[:,i_]),2.,mode='nearest') for i_ in range(3)],1); u_=np.abs(np.linspace(-1,1,n)); h_=1-u_   # h_: 0 at the button .. 1 at the back of the neck
        wd=np.interp(h_,[0,.05,.30,notch[0]-.015,notch[0],(notch[0]+notch[1])/2,notch[1],notch[1]+.012,.80,1.],[.003,.016,.052,lap,lap*.98,lap*.44,back*1.25,back*1.32,back*1.02,back]); T=D_.tree([on]); nv=normals(v,F); kt=cKDTree(v); tn=np.gradient(C,axis=0); tn/=np.linalg.norm(tn,axis=1,keepdims=True)
        N0=nv[kt.query(C,6)[1]].mean(1); N0=np.stack([g1(N0[:,i_],3.,mode='nearest') for i_ in range(3)],1); N0/=np.linalg.norm(N0,axis=1,keepdims=True); dr=np.cross(tn,N0); dr/=np.linalg.norm(dr,axis=1,keepdims=True); cen=np.array([0,nk[1],0]); sgn=np.sign((dr*np.c_[C[:,0],C[:,1]-nk[1]+.05,-.6+0*C[:,0]]).sum(1).sum()); dr*=sgn; bk=np.clip((h_-.66)/.2,0,1); dr=dr+np.array([0,0,.10])*np.clip(1-h_/.55,0,1)[:,None]; dr/=np.linalg.norm(dr,axis=1,keepdims=True); rows=[C-N0*.0015]; stand=.020*bk+.003
        rows.append(C+N0*.0035+np.array([0,0,1.])*(stand*.7)[:,None]); 
        for u in (.06,.16,.30,.46,.62,.78,.90,1.):
            q=C+dr*(wd*u)[:,None]+np.array([0,0,1.])*(stand*(1-u)**1.5)[:,None]; out_=np.zeros(n)
            nn=nv[kt.query(q,4)[1]].mean(1); nn/=np.linalg.norm(nn,axis=1,keepdims=True)
            for i_ in range(n):
                h=T.find_nearest(Vector(q[i_].tolist())); c=np.array(h[0]); out_[i_]=(q[i_]-c)@nn[i_]
            want=.0032+.0042*np.sin(np.pi*min(u*1.25,1.))*(1-.5*u); need=want-out_; need=np.where(need>0,need,np.where(u>.4,need*.8,0)); need=g1(need,1.6,mode='nearest'); rows.append(q+nn*need[:,None])
        R_=np.array(rows); k=len(rows); G=np.array([[a_*n+b_,a_*n+b_+1,(a_+1)*n+b_+1,(a_+1)*n+b_] for a_ in range(k-1) for b_ in range(n-1)]); V=R_.reshape(-1,3); uu=np.tile(s_,k); vv=np.r_[np.zeros(2*n),(wd[None]*np.array([.06,.16,.30,.46,.62,.78,.90,1.])[:,None]).ravel()]; D_.put('lapels',V,G,near_w(V,v,w,np.arange(len(v)),8),np.stack([uu[G],vv[G]],-1),kind=D_.info[on]['kind'],col=col,thick=.0022)
    def aw_v(D_,w): return aw_(w,D_.names)
    def neckband(D_,on,width=.015,off=.0016,name='neckband',kind=None,col=None):
        """a band along the neck edge of a top, lying on the cloth, its upper edge turned in"""
        i=D_.info[on]; nk=D_.nk; T=D_.tree([on]); m=144; a=np.arange(m)*2*np.pi/m; dr=np.c_[np.sin(a),-np.cos(a),0*a]; zs=np.arange(nk[2]+.060,nk[2]-.090,-.0008); zE=np.full(m,np.nan); rad=np.full((len(zs),m),np.nan)
        for j in range(m):
            for k,z in enumerate(zs):
                h=T.ray_cast(Vector((0,float(nk[1]),float(z))),Vector(dr[j].tolist()),.16)
                if h[0] is not None: rad[k,j]=h[3]; zE[j]=z if np.isnan(zE[j]) else zE[j]
        bad=np.isnan(zE); zE[bad]=np.interp(a[bad],a[~bad],zE[~bad],period=2*np.pi); from scipy.ndimage import median_filter; zE=g1(median_filter(zE,9,mode='wrap'),4.,mode='wrap')
        rows=[]
        for u,o in ((.10,-.0022),(-.02,-.0010),(-.05,.0002),(0.,off),(.25,off),(.5,off),(.75,off),(1.,off),(1.03,off*.2)):
            z=zE-u*width; r=np.array([np.interp(-z[j],-zs[~np.isnan(rad[:,j])],rad[~np.isnan(rad[:,j]),j]) if (~np.isnan(rad[:,j])).any() else np.nan for j in range(m)]); r=np.interp(a,a[~np.isnan(r)],r[~np.isnan(r)],period=2*np.pi); r=np.maximum(g1(r,2.,mode='wrap'),r if u>.05 else 0)
            rows.append(np.c_[dr[:,0]*(r+o),nk[1]+dr[:,1]*(r+o),z])
        v,f=ringmesh(np.array(rows)); sv,sw=D_.out[on][0],D_.out[on][2]; D_.put(name,v,f,sw[cKDTree(sv).query(v)[1]],kind=kind or i['kind'],col=col or i['col'])
    def standcollar(D_,on,col): D_.shirtcollar(on,col,kind='turnout',stand=.050,leaf=(.050,.056),gap=.13,spread=.10,off=.013,lean=.20)
    def flap(D_,on,col,w=.075):
        """the closing down the front of a coat, with metal clasps"""
        i=D_.info[on]; C=D_.frontband('flap',[on],np.linspace(D_.nk[2]-.030,i['hem']+.004,52),w,.0036,9,sz=2.5,kind=i['kind'],col=col,thick=.0040,bands=i['bands'],arm=9.)[5::10]
        V=[];F=[];o=0
        for c in C:   # a clasp: a flat rounded bar standing a little off the flap
            for (cx,sx,sz,dy) in ((-.012,.026,.0050,.0085),(.020,.007,.0100,.0095)):
                t_=np.arange(20)*2*np.pi/20; sq=lambda a,k:np.sign(a)*np.abs(a)**k; rows=[np.c_[cx+sq(np.sin(t_),.5)*sx*q,0*t_-y,sq(np.cos(t_),.5)*sz*q] for q,y in ((1.,dy-.006),(1.,dy-.001),(.86,dy),(.02,dy))]; v,f=ringmesh(np.array(rows)); V.append(v+c); F.append(f+o); o+=len(v)
        V=np.concatenate(V); F=np.concatenate(F); sv,sw=D_.out[on][0],D_.out[on][2]; D_.put('clasps',V,F,sw[cKDTree(sv).query(V)[1]],kind='metal',col=(.55,.55,.56))
    def beneath(D_,un,ov,gap=.0022,reach=.030,passes=2):
        """push a piece under another so it can never show through"""
        v,F,w,U,mk=D_.out[un]; ov_,oF=D_.out[ov][:2]; T=BVHTree.FromPolygons(ov_.tolist(),oF.tolist()); on=normals(ov_,oF); kt=cKDTree(ov_); et=cKDTree(ov_[edges(oF)]); N=nbr(F,len(v)); v=v.copy(); tot=0
        for ps in range(passes):
            d,i=kt.query(v); e=et.query(v)[0]; mv=np.zeros_like(v); hit=np.zeros(len(v),bool)
            for k in np.where((d<reach)&(e>.0015))[0]:
                h=T.find_nearest(Vector(v[k].tolist()),reach); 
                if h[0] is None: continue
                c=np.array(h[0]); n_=on[i[k]]; s=(v[k]-c)@n_
                if s>-gap: mv[k]=-n_*(s+gap); hit[k]=True
            tot+=hit.sum(); sm_=N@mv; v+=np.where(hit[:,None],mv,sm_*.6)
        print(un,'pushed under',ov,tot); D_.out[un]=(v,F,w,U,mk)
    def trim(D_,under,over,edge=.055,reach=.045):
        """what lies hidden under another piece is taken away when the person is put together (it could only poke through)"""
        D_.trims=getattr(D_,'trims',[])+[(under,over,edge,reach)]
    def braces(D_,on,col,w=.036):
        P,nk=D_.P,D_.nk; wz=D_.waist-.012
        for sg,x in ((1,'l'),(-1,'r')):
            zf=np.linspace(wz,nk[2]-.055,26); sh_=P('upper_arm_l')[0]; xf=sg*np.interp(zf,[wz,nk[2]-.20,nk[2]-.055],[.52*sh_,.55*sh_,.60*sh_]); F_=D_.front(on+['trousers'],xf,zf); zb=np.linspace(nk[2]-.055,wz,26); xb=sg*np.interp(zb,[wz,nk[2]-.22,nk[2]-.055],[.25*sh_,.28*sh_,.56*sh_]); B_=D_.front(on+['trousers'],xb,zb,side=-1); T=D_.tree(on); top=[]
            for t in np.linspace(.15,.85,7): p=F_[-1]*(1-t)+B_[0]*t+[0,0,.06*np.sin(np.pi*t)]; h=T.find_nearest(Vector(p.tolist())); top.append(np.array(h[0]))
            D_.strip('brace_'+x,np.r_[F_,np.array(top),B_],w,on+['trousers'],off=.0035,cross=5,kind='webbing',col=col,thick=.0012)
    def save(D_):
        np.savez_compressed(f'{WORK}/rig/{D_.n}_clothes.npz',info=json.dumps(default=float,obj=dict(pieces=D_.info,sleeve=None if D_.sleeve is None else dict(seg=D_.sleeve[1],fr=D_.sleeve[2]),order=list(D_.out),trims=getattr(D_,'trims',[]))),**{f'{k}_{t}':(x.astype(np.float32) if t!='F' else x.astype(np.int32)) for k,g in D_.out.items() for t,x in zip('vFwUm',g)},**{k+'_S':x.astype(np.float32) for k,x in getattr(D_,'sl',{}).items()})
# ---- who wears what
def argyle(d):
    d.shoes(col=(.075,.034,.016),sole=(.02,.014,.01)); d.trousers(kind='twill',col=(.022,.030,.060))
    d.gap=.0; d.up=.016
    d.top('shirt',ease=.0015,sleeve=('fore',1.02),neck='crew',arm=.0005,kind='cotton',col=(.62,.64,.66),thick=.0010)
    d.up=0.; d.vee=(d.nk[2]-.100,.066)
    d.top('jumper',ease=.0050,sleeve=('fore',.97),neck='vee',hem=d.waist-.075,tuck=False,flare=.0,arm=.002,collide=('trousers',),kind='argyle',col=(.30,.165,.030),drape_=dict(stiff=12,bend=.6),thick=.0026)
    d.beneath('shirt','jumper'); d.beneath('trousers','jumper',.003)
    d.shirtcollar(['shirt','jumper'],(.62,.64,.66),leaf=(.034,.060),gap=.040,spread=.60); d.placket('shirt',top=.012); d.trim('shirt','jumper',.030); d.trim('trousers','jumper')
def bald(d):
    d.shoes(col=(.012,.010,.009)); d.trousers(kind='wool',col=(.055,.055,.058)); d.belt(col=(.010,.008,.007),metal=(.6,.6,.62))
    d.top('shirt',ease=.0055,sleeve=('fore',.38),neck='crew',arm=.006,kind='cotton',col=(.30,.44,.62)); d.shirtcollar(['shirt'],(.30,.44,.62),off=.007,gap=.035,spread=.55); d.placket('shirt'); d.tie(['shirt'],(.22,.018,.022)); d.beneath('trousers','shirt',.004) if False else None; d.cuffs('shirt',(.30,.44,.62)); tuckin(d); g=d.out['tie']; g[0][:,1]-=.0105*np.clip((d.waist+.16-g[0][:,2])/.08,0,1)
def pink(d):
    d.shoes(col=(.010,.009,.010)); d.trousers(kind='wool',col=(.018,.017,.020)); d.vee=(d.waist+.075,.078); d.gap=.004
    d.up=-.014; d.top('blouse',ease=.002,sleeve=('upper',.35),neck='crew',kind='jersey',col=(.70,.67,.62)); d.up=0.; d.neckband('blouse',.007,.0012)
    d.top('blazer',ease=.0085,sleeve=('fore',.99),neck='vee',hem=d.hip-.060,open_=(d.waist+.045,.16),tailored=22,fall=.34,tuck=False,flare=.13,arm=.004,collide=('trousers','blouse'),kind='suiting',col=(.66,.145,.26),drape_=dict(stiff=18,bend=1.4,mass=.35)); d.lapels('blazer',(.66,.145,.26)); d.button('blazer',(.05,.02,.02)); d.trim('blouse','blazer',.045); d.trim('trousers','blazer')
FIRE=(.30,.185,.075)
def gear(d,coat=True):
    d.shoes(kind='rubber',col=(.012,.012,.012)); d.trousers(leg=(.081,.081,.086),hemz=.060,ease=.012,kind='turnout',col=FIRE,crease=False,snugoff=.010,drape_=dict(stiff=20,bend=6.,mass=.3,grow=.0,frames=24),bands=[.30*d.size]); 
def tuckin(d,on='shirt'):
    """a shirt over a belly goes in behind the belt: it folds in just above the belt and ends, unseen, behind it"""
    v,F,w,U,mk=d.out[on]; v=v.copy(); bv=d.out['trousers'][0]; bv=bv[bv[:,2]>d.waist-.05]; cy=(bv[:,1].min()+bv[:,1].max())/2; an=np.arctan2(bv[:,0],-(bv[:,1]-cy)); rb=np.hypot(bv[:,0],bv[:,1]-cy); th=np.linspace(-np.pi,np.pi,73); Bt=[];R=[]
    for t_ in th: k=np.abs((an-t_+np.pi)%(2*np.pi)-np.pi)<.10; z_=bv[k,2].max(); Bt.append(z_); R.append(np.percentile(rb[k&(bv[:,2]>z_-.012)],25))
    Bt=np.array(Bt); Bt=g1(np.r_[Bt[:-1],Bt[:-1],Bt[:-1]],1.5)[72:145]; R=np.array(R); R=g1(np.r_[R[:-1],R[:-1],R[:-1]],1.5)[72:145]-.013; print('band height',Bt.min().round(3),Bt.max().round(3),'radius',R.min().round(3),R.max().round(3))
    aw=d.aw_v(w); a=np.arctan2(v[:,0],-(v[:,1]-cy)); r=np.hypot(v[:,0],v[:,1]-cy); bt=np.interp(a,th,Bt); h=np.maximum(v[:,2]-bt-.002,0); lim=np.interp(a,th,R)+.070*(1-np.exp(-h/.018)); k=(aw<.3)&(v[:,2]<bt+.09); q=np.where(k,np.minimum(r,lim),r); q=np.where(k&(v[:,2]<bt+.004),np.maximum(q,np.interp(a,th,R)-.004),q); v[:,0]*=q/np.maximum(r,1e-6); v[:,1]=cy+(v[:,1]-cy)*q/np.maximum(r,1e-6)
    f=((v[:,2]-bt)[F].max(1)>-.014)&((v[:,2]-bt)[F].min(1)>-.030); ids=np.unique(F[f]); inv=-np.ones(len(v),int); inv[ids]=np.arange(len(ids)); d.out[on]=(v[ids],inv[F[f]],w[ids],U[f],mk[ids]); d.sl[on]=d.sl[on][f]; bt=float(np.interp(0,th,Bt))
    T=d.tree([on]);
    for nm in ('placket','buttons'):
        if nm in d.out: g=d.out[nm]; q=g[0].copy(); c=q[:,2]<bt+.09; q[c,1]=[max(y,(lambda h_:h_[0].y-.0012 if h_[0] is not None else y)(T.ray_cast(Vector((x,-1.,z)),Vector((0,1,0))))) for x,y,z in q[c]]; m_=q[g[1]][...,2].min(1)>bt-.012; d.out[nm]=(q,g[1][m_],g[2],g[3][m_],g[4])
def slimboots(d):
    """the boots' shafts are narrower inside the trouser legs, so they never come through the hem; the toes stay as they are"""
    v,*r=d.out['boots']; v=v.copy(); sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
    for x in 'lr':
        a=d.P('foot_'+x); k=np.where(np.sign(v[:,0])==np.sign(a[0]))[0]; hi=k[v[k,2]>v[k,2].max()-.03]; c=v[hi].mean(0)[:2]; q=v[k,:2]-c; ds=np.linalg.norm(q,axis=1); s=sm((v[k,2]-.044)/.024)*sm((.135*d.size-ds)/.045); v[k,:2]=c+q*(1-.52*s)[:,None]
    sv,*sr=d.out['soles']; sv=sv.copy()      # a thick rubber sole with a rim that the toe sits in
    for x in 'lr':
        a=d.P('foot_'+x); k=np.sign(sv[:,0])==np.sign(a[0]); c=(sv[k].min(0)+sv[k].max(0))[:2]/2; sv[k,:2]=c+(sv[k,:2]-c)*[1.045,1.035]; sv[k,2]*=1.5
        kb=np.where((np.sign(v[:,0])==np.sign(a[0]))&(v[:,2]<.060))[0]; ring=sv[k][:,:2]-c; th=np.linspace(-np.pi,np.pi,73); an=np.arctan2(ring[:,0],ring[:,1]); rr=np.hypot(*ring.T); R=np.array([rr[np.abs((an-t_+np.pi)%(2*np.pi)-np.pi)<.12].max() for t_ in th]); q=v[kb,:2]-c; r0=np.hypot(*q.T); lim=np.interp(np.arctan2(q[:,0],q[:,1]),th,R)-.004-.10*np.maximum(v[kb,2]-.036,0); v[kb,:2]=c+q*np.minimum(1,lim/np.maximum(r0,1e-6))[:,None]
    d.out['soles']=(sv,*sr)
    d.out['boots']=(v,*r)
def cutters(d):
    gear(d); slimboots(d); d.up=-.004; d.top('tshirt',ease=.0025,sleeve=('upper',.52),neck='crew',arm=.004,kind='jersey',col=(.016,.024,.050)); d.up=0.; d.neckband('tshirt',.017); d.belt(col=(.010,.010,.011),metal=(.55,.55,.57),h=.021); d.braces(['tshirt'],(.30,.02,.02));
def coat(d,col,**k):
    d.top('coat',ease=k.pop('ease',.017),sleeve=('fore',.93),neck='crew',hem=d.hip-.150,tuck=False,flare=.20,tailored=14,fall=.04,arm=.007,collide=('trousers',),kind='turnout',col=col,drape_=dict(stiff=22,bend=2.6,mass=.5),bands=[float(d.P('spine_05')[2]-.115),float(d.hip-.095)],sleevebands=True,**k); d.flap('coat',col); d.standcollar(['coat'],col); d.trim('trousers','coat')
def ladder(d): gear(d); slimboots(d); coat(d,FIRE,ease=.012)
def chief(d): gear(d); slimboots(d); d.info['trousers']['col']=(.030,.028,.026); coat(d,(.030,.028,.026))
# ---- short 2: The last pickle
def d_apron(D_,zs,width,col,cross=41,off=.0115):
    """an apron: a wide band that hangs from the chest, goes a little round the sides and falls straight from the belly"""
    T=D_.tree(['shirt','trousers']); n=len(zs); wd=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(width)),width); wd=g1(wd,2.5,mode='nearest'); t_=np.linspace(-1,1,cross); X=t_[None]*wd[:,None]/2; Y=np.full((n,cross),np.nan)
    for i,z in enumerate(zs):
        for j in range(cross):
            h=T.ray_cast(Vector((float(X[i,j]),D_.nk[1]-.6,float(z))),Vector((0,1,0)))
            if h[0] is not None: Y[i,j]=h[0][1]
    f=np.nanmin(Y,1)
    for i in range(n): Y[i]=np.where(np.isnan(Y[i])|(Y[i]>f[i]+.10),f[i]+.10*np.abs(t_)**2.2,Y[i])
    for i in range(1,n):
        if zs[i]<D_.waist+.02: Y[i]=np.minimum(Y[i],Y[i-1]+.0015)      # below the belly it falls straight
    from scipy.ndimage import gaussian_filter as gf_; Y0=Y.copy(); Y=gf_(Y,(3.,2.2),mode='nearest'); Y=np.minimum(Y,Y0+.001); Y=gf_(Y,(1.2,1.2),mode='nearest')-off
    lo=np.clip((D_.waist-.02-np.asarray(zs))/.25,0,1)[:,None]; Y=Y-.006*lo*np.sin(X*46+.8)      # two or three soft folds in the skirt
    V=np.stack([X,Y,np.repeat(np.asarray(zs)[:,None],cross,1)],-1).reshape(-1,3); F=np.array([[i*cross+j,(i+1)*cross+j,(i+1)*cross+j+1,i*cross+j+1] for i in range(n-1) for j in range(cross-1)])
    sv=np.r_[D_.out['shirt'][0],D_.out['trousers'][0]]; sw=np.r_[D_.out['shirt'][2],D_.out['trousers'][2]]; w=near_w(V,sv,sw,np.arange(len(sv)),16); lg=[i for x_,i in D_.I.items() if 'Leg' in x_]; hp=[i for x_,i in D_.I.items() if x_.endswith('Hips')][0]; ar=[i for x_,i in D_.I.items() if 'Arm' in x_ or 'Shoulder' in x_]; w[:,hp]+=w[:,lg].sum(1); w[:,lg]=0; sp=[i for x_,i in D_.I.items() if x_.endswith('Spine2')][0]; w[:,sp]+=w[:,ar].sum(1); w[:,ar]=0
    w=gf_(w.reshape(n,cross,-1),(2.5,3,0),mode='nearest').reshape(len(V),-1); uu,vv=V[:,0],V[:,2]; D_.put('apron',V,F,w,np.stack([uu[F],vv[F]],-1),np.stack([V[:,2],0*V[:,0],0*V[:,0]],1),kind='cotton',col=col,thick=.0016)
    # the tie round the waist
    tz=D_.waist+.015; P=[]
    for g in (1,-1):
        i=int(np.argmin(np.abs(np.asarray(zs)-tz))); e=V.reshape(n,cross,3)[i,-1 if g>0 else 0]
        q=[e+[0,.004,0]]; c=np.array([0,D_.P('pelvis')[1],0])
        for u in np.linspace(.15,1,9): a0=np.arctan2(e[0],-(e[1]-c[1])); a_=a0+(np.pi*g-a0)*u; h=T.ray_cast(Vector((float(np.sin(a_)*.6),float(c[1]-np.cos(a_)*.6),float(tz))),Vector((float(-np.sin(a_)),float(np.cos(a_)),0))); h[0] is not None and q.append(np.array(h[0]))
        D_.strip('tie_'+('l' if g>0 else 'r'),np.array(q),.024,['shirt','trousers'],off=.0055,cross=5,kind='cotton',col=col,thick=.0012)
def dev(d):
    d.shoes(col=(.10,.085,.07),sole=(.55,.52,.47)); d.trousers(kind='twill',col=(.030,.052,.105))
    d.up=-.004; d.top('tshirt',ease=.0060,sleeve=('upper',.60),neck='crew',arm=.006,hem=d.waist-.105,tuck=False,flare=.02,collide=('trousers',),kind='jersey',col=(.56,.085,.035),thick=.0014); d.up=0.; d.neckband('tshirt',.017)
def rosa(d):
    d.shoes(col=(.012,.010,.009)); d.trousers(kind='wool',col=(.030,.032,.040))
    d.top('shirt',ease=.0055,sleeve=('fore',.38),neck='crew',arm=.006,kind='cotton',col=(.50,.56,.62)); d.shirtcollar(['shirt'],(.50,.56,.62),off=.007,gap=.035,spread=.55); d.placket('shirt'); d.cuffs('shirt',(.50,.56,.62)); tuckin(d)
    zs=np.linspace(d.nk[2]-.165,d.hip-.16,60); AP=(.74,.42,.045); d.braces(['shirt'],AP,w=.026)
    d_apron(d,zs,[.23,.235,.25,.31,.39,.42,.42,.42],AP)
def zuri(d):
    G=(.012,.085,.050); gear(d); slimboots(d); d.info['trousers']['col']=G; coat(d,G,ease=.012)
def bell(d):
    d.shoes(col=(.06,.02,.022)); d.trousers(kind='wool',col=(.10,.095,.11)); d.gap=.0; d.up=.016
    d.top('shirt',ease=.0015,sleeve=('fore',1.02),neck='crew',arm=.0005,kind='cotton',col=(.66,.64,.60),thick=.0010); d.up=0.; d.vee=(d.nk[2]-.085,.060)
    d.top('jumper',ease=.0055,sleeve=('fore',.97),neck='vee',hem=d.waist-.075,tuck=False,flare=.0,arm=.003,collide=('trousers',),kind='wool',col=(.30,.17,.42),drape_=dict(stiff=12,bend=.6),thick=.0026)
    d.beneath('shirt','jumper'); d.beneath('trousers','jumper',.003); d.shirtcollar(['shirt','jumper'],(.66,.64,.60),leaf=(.030,.050),gap=.040,spread=.60); d.trim('shirt','jumper',.030); d.trim('trousers','jumper')
OUTFIT=dict(dev=dev,rosa=rosa,zuri=zuri,bell=bell,argyle=argyle,bald=bald,pink=pink,cutters=cutters,ladder=ladder,chief=chief)
if __name__=='__main__': import time as _t; t0=_t.time(); d=Dress(sys.argv[1]); OUTFIT[sys.argv[1]](d); d.save(); print(sys.argv[1],'dressed',round(_t.time()-t0),'s',list(d.out))
