"""python final.py OUT.mp4 [--from F --to F] [--crf 17] [--raw DIR] [--plain] : colours, a little motion blur from the exact motion, joins, grain, captions, sound."""
import sys,os,json,subprocess,numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter; from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__)); A=sys.argv; opt=lambda k,d:A[A.index('--'+k)+1] if '--'+k in A else d; OUT=A[1]; W,Hh=720,1280; D=opt('raw',H+'/raw'); a0,b0=int(opt('from',0)),int(opt('to',1007)); N=b0-a0+1; C=json.load(open(H+'/captions.json'))
sys.path.insert(0,H); src=open(H+'/cut.py').read(); FONT=H+'/Inter-ExtraBold.otf'; exec(src[src.index('def caption'):src.index('def load')].replace('n=9;','n=48;')); import fill
s=open(H+'/draw.py').read(); exec(s[s.index('def grade'):s.index('def shot')])
JOINS={129:(0,1,4),243:(1,0,4),324:(-1,0,3),445:(1,0,4),554:(0,-1,3),621:(1,0,3),774:(-1,0,4),913:(0,1,4)}
caps={c[2]:caption(c[2]) for c in C}; miss=[]; EV={int(k):v for k,v in json.load(open(D+'/even.json')).items()} if os.path.exists(D+'/even.json') else {}; from scipy.ndimage import gaussian_filter as gf
def one(i):
    p=f'{D}/{i:04d}.jpg'
    if not os.path.exists(p):
        miss.append(i); j=next((k for d in range(1,1008) for k in(i-d,i+d) if os.path.exists(f'{D}/{k:04d}.jpg')),None); p=f'{D}/{j:04d}.jpg'
    a=np.asarray(Image.open(p).convert('RGB')).astype('f')/255; k=EV.get(i,0); a=a+k*(a-gf(a,(.8,.8,0))) if k else a; m=f'{D}/mv/{i:04d}.npy'
    if os.path.exists(m) and '--noblur' not in A: v=np.load(m).astype(np.float64).repeat(2,0).repeat(2,1); o=np.empty(a.shape); fill.smear(a.astype(np.float64),v,.42,o); a=o.astype('f')
    a=grade(a,i,W,Hh)*255
    for j,(dx,dy,n) in JOINS.items():
        if j-n<=i<j: u=(i-(j-n)+1)/(n+.5); a=smear(a,dx,dy,u**2.2*.9,.55*u**1.5)
        elif j<=i<j+n: u=1-(i-j+.5)/n; a=smear(a,dx,dy,-u**2.2*.9,.55*u**1.5)
    a=a+np.random.default_rng(i).normal(size=(Hh,W,1))*.9; im=Image.fromarray(a.clip(0,255).astype('u1')); t=i/30+.001
    if '--plain' not in A:
        for x,y,c in C:
            if x<=t<y: k=caps[c]; z=min(1,.86+.14*min(1,(t-x)/.09)); q=k.resize((round(k.width*z),round(k.height*z)),Image.LANCZOS) if z<1 else k; im.paste(q,((W-q.width)//2,int(Hh*.775-q.height/2)),q)
    return im
if __name__=='__main__':
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{Hh}','-r','30','-i','-','-ss',f'{a0/30:.4f}','-t',f'{N/30:.4f}','-i',H+'/audio/mix.wav','-c:v','libx264','-crf',opt('crf','17'),'-preset','medium','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
    with ThreadPoolExecutor(int(opt('jobs',2))) as ex:
        for k in range(a0,b0+1,16):
            for im in ex.map(one,range(k,min(k+16,b0+1))): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); print(OUT,N,'missing',len(miss),sorted(miss)[:40])
