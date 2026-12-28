"""rows = people, columns = seeds, clay with eyes: python3 facesheet.py OUT.jpg '{"argyle":[1,2]}'"""
import sys; from where import WORK,SRC
from lib import *; from people import *; from PIL import Image; import json
out,jobs=sys.argv[1],json.loads(sys.argv[2]); s=reset(); s.view_settings.view_transform='Standard'; s.cycles.max_bounces=2; ew=simple('ew',(.75,.75,.75),.2); ek=simple('ek',(.03,.025,.02),.1); world((1,1,1),.42); c=Vector((0,-.03,-.012)); area(c+Vector((-.45,-.8,.7)),c,.35,9); area(c+Vector((.9,.2,.3)),c,.35,5)
q=[list(dict.fromkeys(x)) for x in S['q'].tolist()]; W_,H_=250,320; rows=[]
for name,seeds in jobs.items():
    ps=[]; sk=PEOPLE[name]['skin']['melanin']; g=.62*np.exp(-3.2*sk**.6); clay=simple('clay'+name,(g,g*.80,g*.66),.55)
    for sd in seeds:
        p=dict(PEOPLE[name]); sd and p.update(seed=sd); v,a,co=shape(p); m=bpy.data.meshes.new('h'); m.from_pydata(v.tolist(),[],q); o=bpy.data.objects.new('h',m); s.collection.objects.link(o); m.materials.append(clay); o.modifiers.new('s','SUBSURF').render_levels=1; m.polygons.foreach_set('use_smooth',[True]*len(m.polygons)); ob=[o]
        for lo,hi in ((21451,22221),(23021,23791)):
            e=a[lo-11248:hi-11248]; x=np.linalg.lstsq(np.c_[2*e,np.ones(len(e))],(e**2).sum(1),rcond=None)[0]; ce=x[:3]; R=float(np.sqrt(x[3]+ce@ce)); bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=24,radius=R*.996,location=ce.tolist()); b=bpy.context.object; b.data.materials.append(ew); bpy.ops.object.shade_smooth(); ob.append(b)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=24,radius=.0060,location=(ce+np.array([0,-R*.965,0])).tolist()); b=bpy.context.object; b.scale=(1,.22,1); b.data.materials.append(ek); bpy.ops.object.shade_smooth(); ob.append(b)
        for vw,d in (('f',(0,-1.2,0)),('q',(.8,-.9,0))): camera(c+Vector(d),c,150,0); f=f'{WORK}/out/fs_{name}_{sd}_{vw}.png'; render(f,W_,H_,8); ps.append(f)
        [bpy.data.objects.remove(b) for b in ob]
    rows.append(ps)
k=max(map(len,rows)); im=Image.new('RGB',(W_*k,H_*len(rows)),(40,40,40)); [im.paste(Image.open(f).convert('RGB'),(W_*i,H_*j)) for j,r in enumerate(rows) for i,f in enumerate(r)]; im.save(out,quality=90)
