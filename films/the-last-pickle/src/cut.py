"""python cut.py FRAMES OUT.mp4 [--size WxH] [--audio mix.wav] : joins, captions, sound. Frames are FILMFRAME.jpg, missing ones hold the last."""
import sys,os,json,subprocess,numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); A=sys.argv; opt=lambda k,d:A[A.index('--'+k)+1] if '--'+k in A else d
D,OUT=A[1:3]; W,Hh=map(int,opt('size','720x1280').split('x')); C=json.load(open(H+'/../captions.json')); N=981
FONT=next(f for f in ('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') if os.path.exists(f))
JOINS={83:(0,1,4),537:(1,0,4),641:(0,-1,3),888:(-1,0,4)}   # first frame of the new picture: direction the picture runs, frames each side
def caption(t):
    s=round(W*.074); f=ImageFont.truetype(FONT,s); im=Image.new('RGBA',(W,round(s*2)),(0,0,0,0)); d=ImageDraw.Draw(im)
    while d.textlength(t,font=f)>W*.88: s-=1; f=ImageFont.truetype(FONT,s)
    o=(W/2,im.height/2); sh=Image.new('RGBA',im.size,(0,0,0,0)); ImageDraw.Draw(sh).text((o[0],o[1]+s*.06),t,font=f,anchor='mm',fill=(0,0,0,170),stroke_width=round(s*.08),stroke_fill=(0,0,0,170)); im=Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(s*.12)),im); ImageDraw.Draw(im).text(o,t,font=f,anchor='mm',fill='white',stroke_width=max(1,round(s*.05)),stroke_fill=(12,12,16,255)); return im
def smear(a,dx,dy,off,blur):
    """run the picture off by off (share of its size), mirrored at the edges, blurred along the way it runs"""
    n=9; h,w=a.shape[:2]; out=np.zeros(a.shape,'f')
    for k in range(n):
        o=off+blur*(k/(n-1)-.5); 
        ix=np.arange(w)-round(dx*o*w); iy=np.arange(h)-round(dy*o*h); f=lambda i,m:np.where((i//m)%2==0,i%m,m-1-i%m); out+=a[f(iy,h)][:,f(ix,w)]
    return out/n
def load(i,last=[None]):
    p=f'{D}/{i:04d}.jpg'
    if os.path.exists(p): last[0]=np.asarray(Image.open(p).convert('RGB').resize((W,Hh),Image.LANCZOS),'f')
    return last[0]
caps={c[2]:caption(c[2]) for c in C}; au=opt('audio',H+'/../audio/mix.wav')
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{Hh}','-r','30','-i','-','-i',au,'-c:v','libx264','-crf',opt('crf','19'),'-preset','medium','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',OUT],stdin=subprocess.PIPE); miss=0
for i in range(N):
    miss+=not os.path.exists(f'{D}/{i:04d}.jpg'); a=load(i)
    for j,(dx,dy,n) in JOINS.items():
        if j-n<=i<j: u=(i-(j-n)+1)/(n+.5); a=smear(a,dx,dy,u**2.2*.9,.55*u**1.5)
        elif j<=i<j+n: u=1-(i-j+.5)/n; a=smear(a,dx,dy,-u**2.2*.9,.55*u**1.5)
    im=Image.fromarray(a.clip(0,255).astype('u1')); t=i/30+.001
    for x,y,c in C:
        if x<=t<y and '--plain' not in A: q=caps[c]; im.paste(q,(0,round(Hh*.755)-q.height//2),q); break
    p.stdin.write(im.tobytes())
p.stdin.close(); p.wait(); print(OUT,'missing',miss)
