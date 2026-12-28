import sys; from where import WORK,SRC
from figure import *
who,mode,out,w,h,spp=sys.argv[1:7]; ex=json.loads(sys.argv[7]) if len(sys.argv)>7 else None; vw=sys.argv[8] if len(sys.argv)>8 else 'front'
s=reset(); s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [l.identifier for l in s.view_settings.bl_rna.properties['look'].enum_items] else 'None'
clay=simple('clay',(.6,.55,.5),.55) if mode=='clay' else None
H=Head(who,clay=clay,hair=mode!='clay',expr={**PEOPLE[who].get('rest',{}),**(ex or {})})
c=Vector((0,-.03,.012)); world((.75,.78,.80),.30)
area(c+Vector((-.42,-1.05,.62)),c,.55,18,(1,.98,.95)); fl_=area(c+Vector((.8,-.7,.1)),c,.8,5.5,(.95,.97,1)); fl_.visible_glossy=False; area(c+Vector((.3,.9,.6)),c,.5,5)
if vw=='front': cam=camera(c+Vector((0,-1.25,.0)),c,120,0)
elif vw=='q': cam=camera(c+Vector((.72,-1.02,.02)),c,120,0)
elif vw=='side': cam=camera(c+Vector((1.25,-.05,.0)),c,120,0)
elif vw=='cheek': cam=camera(c+Vector((-.35,-.8,.0)),(-.025,-.08,-.005),330,0)
elif vw=='eye': cam=camera(c+Vector((-.03,-.8,.03)),H.now[S['li'][[4,5]]].mean(0).tolist(),330,0)
elif vw=='mid': cam=camera(c+Vector((-.1,-.9,.0)),c+Vector((0,0,-.012)),190,0)
render(out,int(w),int(h),int(spp))

from PIL import Image; import numpy as np
a=np.asarray(Image.open(out).convert('RGB')).astype(float)/255; l=a.mean(2,keepdims=True); a=l+(a-l)*1.05; a=np.clip(a,0,1); a=a+.12*np.sin((a-.5)*2*np.pi*.5)*np.cos((a-.5)*np.pi)*1.0; Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(out)
