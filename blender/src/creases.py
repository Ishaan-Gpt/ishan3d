"""The lines a face makes when it works, one picture for everybody (float, 0 = flat, in the same picture layout as the skin):
red = frown and wrinkled nose, green = raised brows, blue = smile, squint, crow's feet. Each is faded in by the face shapes that cause it.
python3 creases.py  -> ../mh/creases.exr"""
import sys; from where import WORK,SRC; from skin import *; from scipy.spatial import cKDTree; from scipy.interpolate import CubicSpline; import bpy
w=2048; a=np.load(WORK+'/mh/atlas.npz')['a0']; P=up(a[...,:3],w); sm3=P[::4,::4].reshape(-1,3); ok=np.abs(sm3).sum(1)>1e-3; surf=cKDTree(sm3[ok]); pts=sm3[ok]; flat=P.reshape(-1,3); mir=np.array([-1,1,1]); mm=1e-3
lm=S['mean'][S['li']]; L=dict(zip(["eoR","eiR","eiL","eoL","euR","elR","euL","elL","mcR","mcL","ulTop","llBot","ulEdge","llEdge","tip","wingR","wingL","subn","chin","nas"],lm)); v=lambda *x:np.array(x)*mm
H=np.zeros((w,w,3),np.float32)
def crease(ch,pt,depth,width,ends=(.2,.25),lip=.35,both=True,asym=0.):
    """a groove with soft raised skin on both sides; pt in metres on the average face; it is laid on the surface first"""
    pt=np.array(pt,float); c=CubicSpline(np.linspace(0,1,len(pt)),pt)(np.linspace(0,1,160)); c=pts[surf.query(c,6)[1]].mean(1)
    for f in ((1,mir) if both else (1,)):
        t_=cKDTree(c*f); near=np.zeros(len(flat),bool); lo,hi=(c*f).min(0)-.012,(c*f).max(0)+.012; near=((flat>lo)&(flat<hi)).all(1); i=np.where(near)[0]; d,k=t_.query(flat[i],workers=-1); t=k/159.; e=sm(t,0,ends[0])*sm(1-t,0,ends[1]); wd=width*mm; h=(-depth*np.exp(-(d/wd)**2)+depth*lip*np.exp(-((d-2.4*wd)/(1.6*wd))**2))*e; H.reshape(-1,3)[i,ch]+=h.astype(np.float32)
def bulge(ch,c,r,h,both=True):
    for f in ((1,mir) if both else (1,)): H[...,ch]+=(h*np.exp(-(((P-c*f)/np.array(r))**2).sum(-1))).astype(np.float32)
n=L['nas']; o,i,A,B=L['eoL'],L['eiL'],L['wingL'],L['mcL']
# frown: the two lines between the brows, the skin bunched between them, lines across the bridge and down the sides of the nose
crease(0,[n+v(5,0,3),n+v(6.2,0,9),n+v(6.0,0,16),n+v(8.5,2,24)],.34,.95,(.25,.35)); crease(0,[n+v(9.5,2,12),n+v(11.5,3,18),n+v(14,4,24)],.13,.8); bulge(0,n+v(0,0,13),v(4.5,20,9),.10,False); bulge(0,n+v(12,2,11),v(6,20,5),.10)
for dz,dp in ((-3.5,.17),(-7.5,.22),(-11.5,.16)): crease(0,[n+v(-7,4,dz+1.6),n+v(-3.5,1,dz),n+v(0,0,dz-.5),n+v(3.5,1,dz),n+v(7,4,dz+1.6)],dp,.75,(.25,.25),both=False)
for k,(x0,z0,x1,z1,dp) in enumerate(((5,-13,13,-9,.22),(6,-18,14.5,-14,.20),(7,-23,15,-20,.15))): crease(0,[n+v(x0,2,z0),n+v((x0+x1)/2,5,(z0+z1)/2+.8),n+v(x1,9,z1)],dp,.75,(.25,.35))
crease(0,[A+v(1.5,3,7),A+v(6,7,2),A+v(9,9,-6)],.24,1.0,(.2,.5))
# raised brows: long lines across the forehead, a little broken and never quite level
rng=np.random.default_rng(4)
for z0,dp,xw in ((31,.20,40),(39,.27,44),(47.5,.27,43),(56,.18,36)):
    x=np.linspace(-xw,xw,9); z=z0+3.2*np.cos(x/xw*np.pi*1.0)*-.6-2.2*(np.abs(x)/xw)**2+rng.normal(size=9)*.55; crease(1,[n+v(x_,16*(abs(x_)/45)**2,z_) for x_,z_ in zip(x,z)],dp,.95,(.18,.18),.4,False)
for z0 in (43.,52.): crease(1,[n+v(x_,16*(x_/45)**2,z0+.4*np.sin(x_)) for x_ in (8,18,30)],.10,.6,(.4,.4),.3)
# smile and squint
crease(2,[A+v(2.5,4,5),A+v(7,7,-3),(A+B)/2+v(9.5,6,-1),B+v(8.5,6,3),B+v(9,8,-6)],.38,1.05,(.12,.25)); crease(2,[(A+B)/2+v(17,12,-1),B+v(17,12,2),B+v(17.5,14,-9)],.15,1.2,(.3,.3)); crease(2,[B+v(2.5,1.5,2.5),B+v(4,2.5,0),B+v(4.2,3,-3)],.20,.7)
crease(2,[i+v(1,-2,-6),(o+i)/2+v(-2,-3,-9.5),o+v(-2,0,-8)],.20,.9); crease(2,[i+v(3,-2,-9.5),(o+i)/2+v(-1,-3,-14),o+v(-4,0,-13)],.13,1.0); 
for a0,a1,ln,dp in ((3.,8.,15,.17),(1.,2.5,18,.22),(-1.5,-3.,18,.20),(-4.,-9.5,16,.16)): crease(2,[o+v(3.5,2,a0*.5),o+v(3.5+ln*.5,6,(a0+a1)/2),o+v(3.5+ln,13,a1)],dp,.65,(.15,.45),.3)
bulge(2,(o+i)/2+v(0,0,-7),v(11,14,2.6),.09)
im=bpy.data.images.new('creases',w,w,float_buffer=True,alpha=False); im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(np.concatenate([H,np.ones((w,w,1),np.float32)],-1)[::-1].ravel()); im.filepath_raw=WORK+'/mh/creases.exr'; im.file_format='OPEN_EXR'; im.save(); print('creases',H.min((0,1)).round(2),H.max((0,1)).round(2))
