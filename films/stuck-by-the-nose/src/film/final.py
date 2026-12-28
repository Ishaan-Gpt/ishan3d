"""python final.py OUT.mp4 [--size 720x1280] [--dirs a,b,..] [--audio wav] [--crf 17] [--from F --to F] : the whole film from finished pictures: joins between takes, captions, sound. First folder that has a picture wins."""
import sys,os,json,subprocess,numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); A=sys.argv; opt=lambda k,d:A[A.index('--'+k)+1] if '--'+k in A else d; F0=H+'/../'
OUT=A[1]; W,Hh=map(int,opt('size','720x1280').split('x')); D=opt('dirs',F0+'frames_whole,'+F0+'frames_b06_b09').split(','); C=json.load(open(F0+'captions.json')); a0,b0=int(opt('from',0)),int(opt('to',980)); N=b0-a0+1; au=opt('audio',H+'/../audio/mix3.wav')
src=open(H+'/cut.py').read(); FONT='/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'; exec(src[src.index('JOINS='):src.index('def load')])
def load(i,last=[None]):
    for d in D:
        p=f'{d}/{i:04d}.jpg'
        if os.path.exists(p): last[0]=np.asarray(Image.open(p).convert('RGB').resize((W,Hh),Image.LANCZOS),'f'); return last[0],True
    return (last[0] if last[0] is not None else np.zeros((Hh,W,3),'f')),False
caps={c[2]:caption(c[2]) for c in C}; miss=[]
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{Hh}','-r','30','-i','-','-ss',f'{a0/30:.4f}','-t',f'{N/30:.4f}','-i',au,'-c:v','libx264','-crf',opt('crf','17'),'-preset','slow','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
for i in range(a0,b0+1):
    a,ok=load(i); miss+=[] if ok else [i]
    q=f'{F0}frames_shadow/{i:04d}.jpg'
    if 242<i<255 and os.path.exists(q): k=(i-242)/13; k=k*k*(3-2*k); a=a*(1-k)+k*np.asarray(Image.open(q).convert('RGB').resize((W,Hh),Image.LANCZOS),'f')   # the net's shadow comes in softly
    for j,(dx,dy,n) in JOINS.items():
        if j-n<=i<j: u=(i-(j-n)+1)/(n+.5); a=smear(a,dx,dy,u**2.2*.9,.55*u**1.5)
        elif j<=i<j+n: u=1-(i-j+.5)/n; a=smear(a,dx,dy,-u**2.2*.9,.55*u**1.5)
    im=Image.fromarray(a.clip(0,255).astype('u1')); t=i/30+.001
    for x,y,c in C:
        if x<=t<y: k=caps[c]; s=min(1,.86+.14*min(1,(t-x)/.09)); q=k.resize((round(k.width*s),round(k.height*s)),Image.LANCZOS) if s<1 else k; im.paste(q,((W-q.width)//2,int(Hh*.775-q.height/2)),q)
    p.stdin.write(im.tobytes())
p.stdin.close(); p.wait(); print(OUT,N,'missing',len(miss),miss[:40])
