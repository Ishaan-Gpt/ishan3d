"""The film's chair, second look: thin pale frame, light net of small squares. Same solver, names and handles as world/chair.py, which stays as it is.
  import chair2; ch=chair2.build()"""
import sys,os,types,numpy as np
W=os.environ.get('WORLD',__import__('os').environ.get('NOSE','.')+'/world'); sys.path.insert(0,W)
src=open(W+'/chair_net.py').read().replace('range(6)','range(4)').replace('(q+1)%6','(q+1)%4').replace('R=6*(K+1)','R=4*(K+1)').replace('np.tile(ex,6)','np.tile(ex,4)').replace('cn=np.zeros((nc,3)); p=Q[C]','cn=np.zeros((nc,3)); p=Q[C]')
a=src.index("        a=cell/np.sqrt(3); s.a=a"); b=src.index("        s.X2=np.array(nodes)")
src=src[:a]+"""        s.a=cell; ids={}; nodes=[]; cells=[]
        def nid(i,j):
            if (i,j) not in ids: ids[(i,j)]=len(nodes); nodes.append((hook[0]+cell*(i-.5),hook[1]+cell*j))
            return ids[(i,j)]
        n=int(.6/cell)
        for i in range(-n,n):
            for j in range(-n,n):
                q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; Q=np.array([(hook[0]+cell*(u-.5),hook[1]+cell*v) for u,v in q])
                if min(outline_sd(Q))<-.0062 and np.mean(outline_sd(Q)<.004)==1: cells.append([nid(*p) for p in q])
"""+src[b:]
src=src.replace("s.pin=sd>-.0045","s.pin=sd>-.0068")
net=types.ModuleType('chair_net2'); exec(compile(src,'chair_net2','exec'),net.__dict__); sys.modules['chair_net2']=net
c=open(W+'/chair.py').read().replace('import wl, chair_net','import wl, chair_net2 as chair_net').replace("FR=.0125","FR=.0078")
c=c.replace("wl.ell(.0118,FR,28,2.7)","wl.ell(.0085,FR,28,2.4)").replace("O2=outline(300,-.0128); wl.sweep(name+'_lip',surf(O2),wl.ell(.0032,.0042,14,2.6),snorm(O2),soft","O2=outline(300,-.0074); wl.sweep(name+'_lip',surf(O2),wl.ell(.0020,.0026,14,2.6),snorm(O2),frame")
c=c.replace("frame=M('chair_frame','#2b2e33',.52,bump=.5,scale=900,rvar=.06,mscale=30)","frame=M('chair_frame2','#ece7dc',.42,bump=.15,scale=900,coat=.15)").replace("alu=M('chair_alu','#c4c7cb',.3,1)","alu=M('chair_pale','#e4dfd4',.40,coat=.15)").replace("fab=M('chair_fabric','#3a4046'","fab=M('chair_fabric2','#c9573a'")
# the back leans less, so the rail stays in front of her chin
c=c.replace('y=.215+.10*t+.055*t*t','y=.215+.078*t+.045*t*t')
# one slim cross bar low down in place of the wide pad
c=c.replace("w=np.interp(np.abs(x),[0,.12,.193],[1,1,.45]); wl.sweep(name+'_lumbar',q,wl.ell(.024,.0045,24,3.2)","w=np.interp(np.abs(x),[0,.12,.193],[1,1,.7]); q[:,2]-=.045; wl.sweep(name+'_lumbar',q,wl.ell(.0085,.0060,24,2.4)")
c=c.replace("cx=1","cx=1").replace("net=ch.net=chair_net.Net(surf,sd,hook=hook,bounds=(-.26,.26,.57,1.1),**kw)","net=ch.net=chair_net.Net(surf,sd,cell=CELL,rw=.00072,rn=.00066,fillet=.0014,hook=hook,bounds=(-.26,.26,.57,1.1),**kw)").replace("m=bpy.data.materials.new('chair_net')","m=bpy.data.materials.new('chair_net2')")
CELL=.0082
g=globals(); g['__file__']=W+'/chair.py'; exec(compile(c,'chair2_body','exec'),g)

NV=os.environ.get('NETV','0,1.5,10,.6').split(',')
_b0=build
def build(name='chair',detail='std',hook=(0,1.044),**k):
    """the top edge of the net is only tucked behind the rail, so a hard pull draws it over the rail as a tent"""
    ch=_b0(name,detail,hook,**k); N=ch.net; X=N.X2; free=np.append((X[:,1]>1.045)&(np.abs(X[:,0])<float(NV[0])),False); N.pin=N.pin&~free; s0=N.setup
    N.setup=lambda h=1/120: s0(h=h,lock=float(NV[1]),stiff=float(NV[2]),bend=float(NV[3])); N.setup(); return ch
