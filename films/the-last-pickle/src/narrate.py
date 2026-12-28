"""Voice: Kokoro-82M v1.0 (weights Apache-2.0) through the kokoro-onnx package (MIT). python narrate.py VOICE SPEED OUTDIR
Writes narration.wav (24 kHz mono) and words.json [{id,text,t0,t1,words:[[word,from,to]]}] in film seconds.
KOKORO: the folder with kokoro-v1.0.fp16.onnx and voices-v1.0.bin, from the releases of github.com/thewh1teagle/kokoro-onnx."""
import sys,json,os,re,numpy as np,onnx,onnxruntime as ort,soundfile as sf
from kokoro_onnx import Kokoro
H=os.environ.get('KOKORO','kokoro'); voice,speed,out=sys.argv[1],float(sys.argv[2]),sys.argv[3]
p=f'{H}/kokoro-dur.onnx'
if not os.path.exists(p):
    m=onnx.load(f'{H}/kokoro-v1.0.fp16.onnx'); m.graph.output.append(onnx.helper.make_empty_tensor_value_info('/encoder/Clip_output_0')); onnx.save(m,p)
k=Kokoro(f'{H}/kokoro-v1.0.fp16.onnx',f'{H}/voices-v1.0.bin'); s=ort.InferenceSession(p,providers=['CPUExecutionProvider']); SR=24000
S=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/script.json')); t=.10; buf=np.zeros(SR*60,np.float32); res=[]
for l in S:
    V=k.get_voice_style(l.get('voice',voice)); lang='en-gb' if l.get('voice','a')[0]=='b' else 'en-us'
    ph=k.tokenizer.phonemize(l['text'],lang).replace('fɚɹə','fɚ ɐ').replace('æzbiːn','æz biːn').replace('fɚðə','fɚ ðə').replace('ɪnðə','ɪn ðə').replace('wʌzɐ','wʌz ɐ').replace('ʌvðə','ʌv ðə');  ids=k.tokenizer.tokenize(ph); ph=''.join(c for c in ph if k.tokenizer.vocab.get(c) is not None); assert len(ph)==len(ids)
    a,d=s.run(None,{'tokens':[[0,*ids,0]],'style':np.array(V[len(ids)],np.float32).reshape(1,-1),'speed':np.array([speed*l.get('speed',1)],np.float32)})
    a=np.asarray(a,np.float32).ravel(); d=np.asarray(d,float).ravel(); T=np.r_[0,np.cumsum(d)]*(len(a)/SR/d.sum())
    e=np.convolve(np.abs(a),np.ones(240)/240,'same'); on=np.where(e>.012*max(1,e.max()/.3))[0]; i0,i1=max(0,on[0]-240),min(len(a),on[-1]+1200); 
    words=re.findall(r"[A-Za-z][A-Za-z']*",l['text']); W=[];cur=None
    for i,c in enumerate(ph):
        if c in ' .,!?': 
            if cur: W.append(cur);cur=None
            continue
        cur=[T[i+1],T[i+2]] if cur is None else [cur[0],T[i+2]]
    PH=[[c,float(T[i+1]),float(T[i+2])] for i,c in enumerate(ph)]
    if cur: W.append(cur)
    assert len(W)==len(words),(l['id'],len(W),words,ph)
    x=a[i0:i1].copy(); x[:120]*=np.linspace(0,1,120); x[-800:]*=np.linspace(1,0,800); n=int(t*SR); buf[n:n+len(x)]+=x
    f=lambda q:round(max(t,min(t+(i1-i0)/SR,q-i0/SR+t)),3)
    res.append(dict(id=l['id'],text=l['text'],t0=round(t,3),t1=round(t+(i1-i0)/SR,3),words=[[w,f(p0),f(p1)] for w,(p0,p1) in zip(words,W)],phones=[[c,f(a_),f(b_)] for c,a_,b_ in PH])); t+=(i1-i0)/SR+l['gap']
buf=buf[:int((t+.9)*SR)]; os.makedirs(out,exist_ok=True); sf.write(f'{out}/narration.wav',buf/np.abs(buf).max()*.89,SR); json.dump(res,open(f'{out}/words.json','w'),indent=0)
print(voice,speed,'total',round(t,2)); [print(r['id'],r['t0'],r['t1'],' '.join(f'{w}@{a}' for w,a,b in r['words'])) for r in res] if len(sys.argv)>4 else None
