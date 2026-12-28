"""Closed eyes that look closed: the thin lids stop letting light through, and the pink rim of the lower lid takes the colour of the skin beside it."""
import bpy,numpy as np
def fix(n,V,fr):
    from build import key
    o=bpy.data.objects.get(n+'_body'); 
    if not o or not o.data.shape_keys: return
    me=o.data; N=len(me.vertices); K=me.shape_keys.key_blocks; g=lambda k:(lambda a:(k.data.foreach_get('co',a),a.reshape(-1,3))[1])(np.empty(N*3,'f')); B=g(K[0]); lid=np.zeros(N); low=np.zeros(N); ring=np.zeros(N,bool)
    for s in 'LR':
        d=g(K['eyeBlink_'+s])-B; m=np.linalg.norm(d,axis=1); q=B[m>.45*m.max()]; e=np.array([(q[:,0].min()+q[:,0].max())/2,(q[:,2].min()+q[:,2].max())/2-.001]); u=(B[:,0]-e[0])/.021; w=(B[:,2]-e[1])/.015; r=np.sqrt(u*u+w*w)*(B[:,1]<q[:,1].min()+.035)+9*(B[:,1]>=q[:,1].min()+.035)
        ring|=(r>1.2)&(r<2.)&(w<-.9)
        lid=np.maximum(lid,np.clip((1.25-r)/.5,0,1)); up=d[:,2]>.00005; low=np.maximum(low,np.clip((1.1-r)/.4,0,1)*np.clip((e[1]+.001-B[:,2])/.0025,0,1))
    for nm,v in(('lid',lid),('lidlow',low)): (me.attributes.get(nm) or me.attributes.new(nm,'FLOAT','POINT')).data.foreach_set('value',v.astype('f'))
    shut=np.clip((np.mean([np.broadcast_to(np.asarray(V.get('eyeBlink_'+s,0.),float),(len(fr),))+.3*np.broadcast_to(np.asarray(V.get('eyeSquint_'+s,0.),float),(len(fr),)) for s in 'LR'],0)-.45)/.4,0,1)
    for m in me.materials:
        if not m or not m.name.startswith('skin_'+n+'_0'): continue
        t=m.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); A=lambda k:(lambda x:(setattr(x,'attribute_name',k),x.outputs['Fac'])[1])(t.nodes.new('ShaderNodeAttribute')); sh=t.nodes.new('ShaderNodeValue'); sh.name='shut'
        def mul(a,c,op='MULTIPLY'):
            x=t.nodes.new('ShaderNodeMath'); x.operation=op
            for i,v in enumerate((a,c)):
                if isinstance(v,(int,float)): x.inputs[i].default_value=v
                else: t.links.new(v,x.inputs[i])
            return x.outputs[0]
        im=next((x.image for x in t.nodes if x.type=='TEX_IMAGE' and '_col' in x.image.name),None); uv=me.uv_layers['skin'].data; li=[(l.index,l.vertex_index) for l in me.loops]; r=ring
        if im is None: continue
        W,H=im.size; px=np.empty(W*H*4,'f'); im.pixels.foreach_get(px); px=px.reshape(H,W,4); c=np.array([px[int(uv[i].uv[1]*H)%H,int(uv[i].uv[0]*W)%W,:3] for i,v in li if r[v]]); c=np.median(c,0); c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4) if im.colorspace_settings.name=='sRGB' else c
        src=b.inputs['Base Color'].links[0].from_socket; mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; t.links.new(mul(mul(A('lidlow'),sh.outputs[0]),.92),mx.inputs[0]); t.links.new(src,mx.inputs[6]); mx.inputs[7].default_value=(*[float(x) for x in c],1); t.links.new(mx.outputs[2],b.inputs['Base Color'])
        k=b.inputs['Subsurface Weight']; w0=k.links[0].from_socket if k.is_linked else k.default_value; t.links.new(mul(w0,mul(1.,mul(A('lid'),mul(mul(sh.outputs[0],.6),.35,'ADD')),'SUBTRACT')),k)
        key(t,'nodes["shut"].outputs[0].default_value',fr,shut,'NODETREE')
