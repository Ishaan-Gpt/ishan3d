// The picture. One deferred WebGL2 renderer for every look: photoreal skin and flat drawing can stand in the same frame.
// A frame is the average of N thin slices of time; each slice has its own sub-pixel, lens and light position, which gives smooth edges,
// motion blur, depth of field and soft shadows together. Nothing is kept from the frame before.
import { mm, inv4, persp, ortho, look, norm, sub, add, mul, cross, halton, dot, D, xf } from './mathx.js';
export const KIND = { plain: 0, skin: 1, hair: 2, eye: 3, cel: 4, glow: 5, clay: 6, wet: 7 };
const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
#define PI 3.14159265
float h11(float n){return fract(sin(n)*43758.5453);} float h21(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
vec3 h33(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+7.1;a*=.5;}return s;}
vec3 srgb(vec3 c){return pow(c,vec3(2.2));}
// what lies behind a moving plane dissolves (skin and clothes over the muscles, muscles over the bones)
bool gone(vec3 p,vec4 w,float soft,float i,vec2 fc){float k=(dot(w.xyz,p)+w.w+(vn(p*26.)-.5)*soft*1.2)/soft+.5;return clamp(k,0.,1.)<=fract(h21(fc)*.999+.0005+i*.61803399);}
`;
const VS_MESH = HEAD + `
layout(location=0) in vec3 aP0; layout(location=1) in vec3 aP1; layout(location=2) in vec3 aN; layout(location=3) in vec2 aUV; layout(location=4) in vec3 aR; layout(location=5) in vec4 aM; layout(location=6) in vec4 aC;
uniform mat4 uVP; uniform float uS; uniform float uGrow,uNearer; uniform vec3 uEye; out vec3 vP; out vec3 vN; out vec2 vUV; out vec3 vR; out vec4 vM; out vec4 vC;
void main(){vP=mix(aP0,aP1,uS);vN=aN;vUV=aUV;vR=aR;vM=aM;vC=aC;vec3 p=vP+aN*uGrow;gl_Position=uVP*vec4(p,1);if(uNearer>0.){vec4 q=uVP*vec4(p+normalize(uEye-p)*uNearer,1);gl_Position.z=q.z/q.w*gl_Position.w;}}`;   // uNearer: what is worn outermost wins against the folds below it
// strands: one instance per segment; the two ends are read from one buffer of points (x,y,z,width), a negative width ends a strand
const VS_HAIR = HEAD + `
layout(location=0) in vec4 aA0; layout(location=1) in vec4 aB0; layout(location=2) in vec4 aA1; layout(location=3) in vec4 aB1;
uniform mat4 uVP; uniform float uS; uniform vec3 uEye; uniform float uPx; uniform int uK; uniform int uId0; uniform float uSlice,uDense; out vec3 vP; out vec3 vT; out vec2 vUV; flat out float vId; out float vA; out float vX;
void main(){vec4 a=mix(aA0,aA1,uS),b=mix(aB0,aB1,uS);int k=gl_InstanceID%uK;vId=float(uId0+gl_InstanceID/uK);float e=float(gl_VertexID>>1),sd=float(gl_VertexID&1)*2.-1.;
if(k==uK-1||a.w<=0.){gl_Position=vec4(2,2,2,1);return;}
vec3 p=mix(a.xyz,b.xyz,e),t=normalize(b.xyz-a.xyz+1e-7);vec3 v=normalize(uEye-p),s=normalize(cross(t,v));float d=length(uEye-p),w=max(mix(a.w,max(b.w,0.),e),1e-6),px=uPx*d;float W=max(w,px);vA=min(w/W*max(uDense,1.),1.);vX=sd;
vP=p+s*sd*W*.5;vT=t;vUV=vec2((float(k)+e)/float(uK-1),sd);gl_Position=uVP*vec4(vP,1);}`;
const FS_OUT = `
layout(location=0) out vec4 o0; layout(location=1) out vec4 o1; layout(location=2) out vec4 o2;
uniform float uMat; uniform float uTime; uniform vec3 uEye;
struct S{vec3 alb;vec3 n;float rough;float a;float b;float cav;};   // a: strength of soft light under the surface or of the coat, b: free per kind, cav: small shadow
uniform vec4 uWipe; uniform float uWipeS,uSlice;
void put(S s){if(uWipeS>0.&&gone(vP,uWipe,uWipeS,uSlice,gl_FragCoord.xy))discard;if(uWipeS>0.)s.alb=mix(s.alb,s.alb*.35,1.-smoothstep(0.,1.4,(dot(uWipe.xyz,vP)+uWipe.w)/uWipeS));o0=vec4(sqrt(clamp(s.alb,0.,1.)),uMat/255.);o1=vec4(s.n,s.rough);o2=vec4(s.a,s.b,s.cav,1.);}`;
const FS_MESH = HEAD + `in vec3 vP; in vec3 vN; in vec2 vUV; in vec3 vR; in vec4 vM; in vec4 vC;` + FS_OUT + `
vec3 bump(vec3 n,float h,float k){vec3 dx=dFdx(vP),dy=dFdy(vP);vec3 r1=cross(dy,n),r2=cross(n,dx);float d=dot(dx,r1);vec3 g=sign(d)*(dFdx(h)*r1+dFdy(h)*r2);return normalize(abs(d)*n-k*g+1e-12*n);}
`;
const FS_HAIR = HEAD + `in vec3 vP; in vec3 vT; in vec2 vUV; flat in float vId; in float vA; in float vX;` + FS_OUT + `
void cut(float a){if(a<fract(h31(vec3(gl_FragCoord.xy,vId*.37))+uSlice*.61803399))discard;}
`;
const VS_FULL = HEAD + `out vec2 uv;void main(){vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1)*2.;uv=p;gl_Position=vec4(p*2.-1.,0,1);}`;
// ---- light
const LIGHT = HEAD + `in vec2 uv; layout(location=0) out vec4 oD; layout(location=1) out vec4 oS;
uniform sampler2D g0,g1,g2,gz,sh0,sh1,uTab; uniform mat4 uIVP,uL0,uL1; uniform vec3 uEye; uniform vec2 uRes; uniform float uSlice,uPx;
uniform vec3 uKD,uKC,uRD,uRC,uKM; uniform vec4 uSh; uniform vec3 uAmb[6]; uniform vec4 uPt[4]; uniform vec3 uPtC[4]; uniform vec4 uFog; uniform vec3 uFogC; uniform float uAO; uniform float uTime;
vec4 tab(float m,int k){return texelFetch(uTab,ivec2(k,int(m+.5)),0);}
vec3 wpos(vec2 q){float z=texture(gz,q).r;vec4 p=uIVP*vec4(vec3(q,z)*2.-1.,1);return p.xyz/p.w;}
//ENV
vec3 amb(vec3 n){vec3 s=n*n;return s.x*(n.x>0.?uAmb[0]:uAmb[1])+s.y*(n.y>0.?uAmb[2]:uAmb[3])+s.z*(n.z>0.?uAmb[4]:uAmb[5]);}
float shade(sampler2D sh,mat4 L,vec3 p,float soft,float r,out float thick){vec4 q=L*vec4(p,1);vec3 c=q.xyz*.5+.5;thick=0.;if(c.x<0.||c.y<0.||c.x>1.||c.y>1.||c.z>1.)return 1.;float s=0.,k=6.2831*r;
for(int i=0;i<4;i++){float a=k+float(i)*1.5708;vec2 o=vec2(cos(a),sin(a))*soft*(.35+.65*fract(r*7.+float(i)*.37));float z=texture(sh,c.xy+o).r;s+=step(c.z,z);thick+=max(c.z-z,0.);}thick*=.25;return s*.25;}
float ggx(vec3 n,vec3 v,vec3 l,float r){vec3 h=normalize(v+l);float a=r*r,nh=max(dot(n,h),0.),d=nh*nh*(a*a-1.)+1.,nl=max(dot(n,l),1e-3),nv=max(dot(n,v),1e-3);float k=(r+1.)*(r+1.)/8.;return a*a/(PI*d*d)/(4.*(nl*(1.-k)+k)*(nv*(1.-k)+k));}
float fre(float f0,float c){return f0+(1.-f0)*pow(clamp(1.-c,0.,1.),5.);}
vec3 cel(vec3 c){c=clamp(c,0.,.985);vec3 a=2.51-c*2.43,b=.03-c*.59,d=-c*.14;return (-b+sqrt(max(b*b-4.*a*d,0.)))/(2.*a);}   // the inverse of the film curve, so a drawn colour arrives as chosen
void main(){
 float z=texture(gz,uv).r;vec3 far=wpos(uv);vec3 V=normalize(uEye-far);float r=fract(h21(gl_FragCoord.xy)+uSlice*.61803399);
 if(z>=1.){oD=vec4(0);oS=vec4(env(-V,0.),0);return;}
 vec4 a0=texture(g0,uv),a1=texture(g1,uv),a2=texture(g2,uv);float m=floor(a0.a*255.+.5);vec4 T0=tab(m,0),T1=tab(m,1),T2=tab(m,2),T3=tab(m,3),T4=tab(m,4);int kind=int(T0.x+.5);
 vec3 P=far,alb=a0.rgb*a0.rgb,N=a1.xyz;float nl0=length(N);N/=max(nl0,1e-4);float rough=clamp(a1.w,.04,1.);float d=length(uEye-P);
 if(kind==5){oD=vec4(0);oS=vec4(alb*T0.y,0);return;}
 vec3 Ng=kind==2?normalize(V-N*dot(V,N)):N;
 // small shadows of the air round it, with the colour of what is near
 float occ=0.,wsum=0.;vec3 bl=vec3(0);float R0=.02,R1=.34;
 for(int i=0;i<7;i++){float f=(float(i)+r)/7.,rr=mix(R0,R1,f*f),an=6.2831*(r+f*2.618*3.);vec2 q=uv+vec2(cos(an),sin(an))*vec2(uRes.y/uRes.x,1.)*rr/(d*uPx*uRes.y);if(q.x<0.||q.y<0.||q.x>1.||q.y>1.)continue;
  vec3 w=wpos(q)-P;float l=length(w);float c=max(dot(w/max(l,1e-4),Ng)-.08,0.)*smoothstep(rr*2.6,rr*.7,l);occ+=c;vec3 ab=texture(g0,q).rgb;bl+=c*ab*ab;wsum+=1.;}
 occ=clamp(occ/max(wsum,1.)*1.7*uAO,0.,.95);bl*=1.7*uAO/max(wsum,1.);float ao=1.-occ;vec3 aoc=vec3(ao)+bl*.55*(1.-ao*.5);aoc=min(aoc,1.);
 float thick,thick1;vec3 off=Ng*(uSh.z*(1.5-dot(Ng,uKD)));float s0=shade(sh0,uL0,P+off,uSh.x,r,thick),s1=dot(uRC,vec3(1))>0.?shade(sh1,uL1,P+off,uSh.x,r,thick1):0.;
 thick*=uSh.w;thick1*=uSh.w;vec3 dif=vec3(0),spc=vec3(0);float nv=max(dot(N,V),0.);
 if(kind==4){   // drawn: two flat tones and a rim, no gradients
  float nl=dot(N,uKD);float t=smoothstep(T0.y-.015,T0.y+.015,nl*(a2.b*2.))*smoothstep(.35,.65,s0+ (1.-T0.z));vec3 lit=alb*T4.rgb,sh=alb*T1.rgb;vec3 c=mix(sh,lit,t);
  c=mix(c,c*T1.rgb*1.06+.0,T0.w*smoothstep(.32,.36,occ));float rim=smoothstep(.62,.66,1.-nv)*smoothstep(-.1,.25,dot(N,uRD));c=mix(c,T3.rgb,rim*T3.w*step(a2.g,.5));
  oD=vec4(0);oS=vec4(cel(c),1);return;}
 if(kind==2){   // hair: light runs along the strand: a sharp white glint, a coloured one, and light passing through from behind
  vec3 Tn=N;float dens=T0.y;float tr0=exp(-thick*dens),tr1=exp(-thick1*dens);float shf=a2.a;
  for(int k=0;k<2;k++){vec3 L=k==0?uKD:uRD,C=k==0?uKC:uRC;float tr=k==0?tr0:tr1;float tl=dot(Tn,L),tv=dot(Tn,V);float sl=sqrt(max(1.-tl*tl,0.)),sv=sqrt(max(1.-tv*tv,0.));float thd=asin(clamp(tl,-1.,1.))+asin(clamp(tv,-1.,1.));float j=a2.g*.10-.05;
   float R=exp(-pow((thd+.10+j)/(2.*T0.z),2.)),TRT=exp(-pow((thd-.14+j)/(3.2*T0.z),2.)),TT=exp(-pow((thd-.04+j)/(2.6*T0.z),2.));vec3 lp=normalize(L-Tn*tl+1e-5),vp=normalize(V-Tn*tv+1e-5);float cp=dot(lp,vp);
   float back=pow(clamp(.5-.5*cp,0.,1.),3.);vec3 thr=pow(max(alb,vec3(.003)),vec3(.55));
   vec3 f=vec3(R)*T0.w*(.35+.65*sqrt(max(.5+.5*cp,0.)))+TRT*thr*alb*T1.x*(.5+.5*cp)+TT*back*thr*T1.y;float wrap=clamp((dot(normalize(P-T2.xyz),L)+.55)/1.55,0.,1.);
   vec3 mult=pow(max(alb,vec3(.003)),vec3(1.)+(1.-tr)*.6);spc+=C*tr*(f*sl)+C*mult*T1.z*tr*sl*mix(1.,wrap,.7);}
  vec3 up=normalize(P-T2.xyz);spc+=alb*amb(normalize(up+Ng*.6))*(ao*ao)*T1.w*a2.b*.9;spc+=env(reflect(-V,Ng),.6)*ao*ao*.05*T0.w;oD=vec4(0);oS=vec4(spc,2);}
 else{
  float f0=kind==1?.028:kind==3?.03:mix(.04,.5,T0.w);float wrap=kind==1?.16:kind==6?.12:T2.w;
  for(int k=0;k<2;k++){vec3 L=k==0?uKD:uRD,C=k==0?uKC:uRC;float s=k==0?s0:s1,nl=dot(N,L);float w=max((nl+wrap)/(1.+wrap),0.);dif+=C*s*(kind==1?w*w*.35+max(nl,0.)*.65:w)/PI;vec3 h=normalize(L+V);float F=fre(f0,max(dot(h,V),0.));
   if(kind==1){spc+=C*s*max(nl,0.)*F*(ggx(N,V,L,rough)*.7+ggx(N,V,L,min(rough*1.7,1.))*.3)*a2.g*1.25;float th=k==0?thick:thick1;dif+=C*T3.rgb*exp(-th*T3.w)*max(.35-nl,0.)*a2.r*.55*step(.0005,th);}
   else{spc+=C*s*max(nl,0.)*F*(kind==3?(k==0?0.:ggx(N,V,L,.13)):ggx(N,V,L,rough)*a2.g*2.);if(T1.w>0.)spc+=C*s*max(nl+.25,0.)*pow(1.-nv,3.)*T1.rgb*T1.w;if(kind==7)spc+=C*s*max(nl,0.)*fre(.04,max(dot(h,V),0.))*ggx(N,V,L,.16)*a2.b*a2.b*a2.b;}}
  if(kind==3){vec3 rk=reflect(-V,N);float sp=smoothstep(.950,.968,dot(rk,normalize(V*1.15+uKM*.75+vec3(0.,.30,0.))));spc+=(uKC*.34+.10)*sp*mix(.55,1.,s0)*a2.g;}   // one soft patch of light on the eye, where the light is
  for(int i=0;i<4;i++){if(uPt[i].w<=0.)continue;vec3 l=uPt[i].xyz-P;float dd=dot(l,l);l/=sqrt(dd);vec3 C=uPtC[i]/(dd+uPt[i].w*uPt[i].w);float nl=dot(N,l);dif+=C*max((nl+wrap)/(1.+wrap),0.)/PI*ao;spc+=C*max(nl,0.)*fre(f0,max(dot(normalize(l+V),V),0.))*ggx(N,V,l,max(rough,.12))*ao*a2.g*(kind==1?1.25:2.);}
  dif+=amb(N)*aoc*a2.b;vec3 rl=reflect(-V,N);float so=clamp(pow(nv+ao,2.)-1.+ao,0.,1.);spc+=(rough>.45&&kind!=1?amb(rl):env(rl,rough))*(f0+(max(1.-rough,f0)-f0)*pow(1.-nv,5.))*so*(1.-rough*.6)*(kind==1?a2.g*1.12:kind==3?1.:a2.g*2.);
  if(T1.w>0.)spc+=amb(N)*ao*pow(1.-nv,3.)*T1.rgb*T1.w*.8;if(kind==7)spc+=env(rl,.15)*fre(.04,nv)*so*a2.b*a2.b*a2.b;
  
  if(kind==1||kind==6){oD=vec4(dif,1);oS=vec4(spc,1);}
  else{oD=vec4(0);oS=vec4(alb*dif*(1.-T0.w*.9)+spc*mix(vec3(1),alb*2.,T0.w),1);}
 }
 float fg=1.-exp(-max(d-uFog.y,0.)*uFog.x);fg*=uFog.w;if(fg>0.){oD.rgb*=1.-fg;oS.rgb=mix(oS.rgb,uFogC,fg);}
}`;
// ---- light that travels under the skin: a few random neighbours per slice, averaged over the slices; also the drawn lines
const FINISH = HEAD + `in vec2 uv; out vec4 o; uniform sampler2D g0,g1,g2,gz,lD,lS,uTab; uniform vec2 uRes; uniform float uSlice,uPx,uNear,uFar,uWeight; uniform vec4 uLine;
vec4 tab(float m,int k){return texelFetch(uTab,ivec2(k,int(m+.5)),0);}
float lin(vec2 q){float z=texture(gz,q).r*2.-1.;return 2.*uNear*uFar/(uFar+uNear-z*(uFar-uNear));}
void main(){vec4 s=texture(lS,uv);vec3 c=s.rgb;vec4 a0=texture(g0,uv);float m=floor(a0.a*255.+.5);float z=lin(uv);
 vec4 dd=texture(lD,uv);
 if(dd.a>.5){vec4 T3=tab(m,3),T4=tab(m,4);vec3 alb=a0.rgb*a0.rgb;vec3 sum=dd.rgb*.0001,w=vec3(.0001);float r=fract(h21(gl_FragCoord.xy+3.7)+uSlice*.61803399);
  for(int i=0;i<6;i++){float f=(float(i)+fract(r*5.3+float(i)*.41))/6.,an=6.2831*(r+f*4.236);float rad=-log(1.-f*.96);vec3 prof=exp(-rad*(1./max(T4.rgb,vec3(.02))-1.));float px=T4.w*rad*.42/(z*uPx);vec2 q=uv+vec2(cos(an),sin(an))*px/uRes;vec4 e=texture(lD,q);float dz=abs(lin(q)-z);float k=e.a*exp(-dz/(T4.w*1.5+1e-5));sum+=e.rgb*prof*k;w+=prof*k;}
  vec3 irr=sum/w;c+=mix(dd.rgb,irr,.92)*alb;}
 if(uLine.x>0.){   // lines are found where depth, facing or material breaks, on drawn things only
  float L=0.;vec3 lc=vec3(0);vec3 n0=texture(g1,uv).xyz;bool sky=texture(gz,uv).r>=1.;if(sky)m=-1.;vec4 T0=sky?vec4(0):tab(m,0);float me=T0.x==4.?1.:0.;vec4 T2=sky?vec4(0):tab(m,2);float best=1e9;
  for(int i=0;i<8;i++){float an=float(i)*.7854;vec2 q=uv+vec2(cos(an),sin(an))*uLine.x*1.0/uRes;vec4 b0=texture(g0,q);float mb=floor(b0.a*255.+.5);float hit=texture(gz,q).r<1.?1.:0.;vec4 B0=hit>0.?tab(mb,0):vec4(0),B2=hit>0.?tab(mb,2):vec4(0);if(me<.5&&B0.x!=4.)continue;float zb=lin(q);
   float e=0.;float dz=(zb-z)/z;if(abs(dz)>.02*uLine.y)e=1.;if(mb!=m||hit<.5||texture(gz,uv).r>=1.)e=max(e,max(T2.w,B2.w));if(mb==m&&hit>.5){vec3 nb=texture(g1,q).xyz;e=max(e,T1W(m)*smoothstep(uLine.z,uLine.z+.12,1.-dot(n0,nb)));}
   if(e>L){L=e;}if(zb<best){best=zb;lc=B0.x==4.?B2.rgb:lc;}}
  if(me>.5&&z<=best)lc=T2.rgb;L*=uLine.w;c=mix(c,CEL(lc),clamp(L,0.,1.));}
 float kd=m<0.?0.:tab(m,0).x,fine=kd==2.||tab(max(m,0.),0).y==9.?1.:0.;o=vec4(c,texture(gz,uv).r>=1.?0.:fine)*uWeight;}   // alpha: how much of the pixel is hair or veil`.replace('void main', `float T1W(float m){return tab(m,1).w;}
vec3 CEL(vec3 c){c=clamp(c,0.,.985);vec3 a=2.51-c*2.43,b=.03-c*.59,d=-c*.14;return (-b+sqrt(max(b*b-4.*a*d,0.)))/(2.*a);}
void main`);
const BLUR = HEAD + `in vec2 uv;out vec4 o;uniform sampler2D t;uniform vec2 uD;uniform float uCut;void main(){vec3 s=vec3(0);float w=0.;for(int i=-6;i<=6;i++){float k=exp(-float(i*i)/14.);vec3 c=texture(t,uv+uD*float(i)).rgb;if(uCut>0.){float l=max(c.r,max(c.g,c.b));c*=smoothstep(uCut,uCut*2.2,l);c=min(c,vec3(12));}s+=c*k;w+=k;}o=vec4(s/w,1);}`;
const FILM = HEAD + `in vec2 uv;out vec4 o;uniform sampler2D t,b1,b2;uniform vec2 uRes;uniform float uExp,uGrain,uVig,uBloom,uFrame,uSat,uFade;uniform vec3 uLift,uGain,uTint;uniform vec4 uSheet;
void main(){vec4 c0=texture(t,uv);vec3 c=c0.rgb;
 {float a=0.,W=0.;vec3 s=vec3(0);for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){vec4 q=texture(t,uv+vec2(i,j)/uRes);float k=(i==0?1.:.55)*(j==0?1.:.55);q.rgb/=1.+max(q.r,max(q.g,q.b));s+=q.rgb*k;a+=q.a*k;W+=k;}a/=W;s/=W;s/=max(1.-max(s.r,max(s.g,s.b)),.05);float e=smoothstep(.0,.10,a)*mix(1.,.40,smoothstep(.7,.98,a));c=mix(c,s,e);}   // hairs are finer than a pixel: where they thin out, neighbours share their grain
 c+=(texture(b1,uv).rgb*.55+texture(b2,uv).rgb*.45)*uBloom;vec2 q=uv-.5;c*=1.-uVig*dot(q,q)*1.7;c*=uExp*uGain;c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);c=clamp(c,0.,1.);float l=dot(c,vec3(.3,.6,.1));c=mix(vec3(l),c,uSat);c=c*(1.-uLift)+uLift*(1.-c)*0.+uLift;
 vec3 e=pow(c,vec3(1./2.2));e=mix(e,uTint,uFade);float g=(h31(vec3(gl_FragCoord.xy,uFrame))+h31(vec3(gl_FragCoord.xy+7.,uFrame+3.))-1.);e+=g*uGrain*(.35+.65*(1.-l));o=vec4(e+(h21(gl_FragCoord.xy+uFrame)-.5)/255.,1);}`;
export class Renderer {
  constructor(canvas, w, h, opt = {}) {
    this.c = canvas; canvas.width = w; canvas.height = h; this.w = w; this.h = h; this.opt = { shadow: 1536, ...opt };
    const g = this.g = canvas.getContext('webgl2', { antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); if (!g) throw Error('this browser has no WebGL2');
    if (!g.getExtension('EXT_color_buffer_float')) throw Error('float pictures are not supported here'); g.getExtension('OES_texture_float_linear'); g.getExtension('EXT_float_blend');
    this.progs = {}; this.mats = []; this.tabData = new Float32Array(8 * 256 * 4); this.surf = {}; this.env = 'vec3 env(vec3 d,float r){return amb(d);}';
    const tex = (f, w, h, filt = g.NEAREST) => { const t = g.createTexture(); g.bindTexture(g.TEXTURE_2D, t); g.texStorage2D(g.TEXTURE_2D, 1, f, w, h); for (const k of [g.TEXTURE_MIN_FILTER, g.TEXTURE_MAG_FILTER]) g.texParameteri(g.TEXTURE_2D, k, filt); for (const k of [g.TEXTURE_WRAP_S, g.TEXTURE_WRAP_T]) g.texParameteri(g.TEXTURE_2D, k, g.CLAMP_TO_EDGE); return t; };
    const fbo = (cols, z) => { const f = g.createFramebuffer(); g.bindFramebuffer(g.FRAMEBUFFER, f); cols.forEach((t, i) => g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0 + i, g.TEXTURE_2D, t, 0)); if (z) g.framebufferTexture2D(g.FRAMEBUFFER, g.DEPTH_ATTACHMENT, g.TEXTURE_2D, z, 0); g.drawBuffers(cols.length ? cols.map((_, i) => g.COLOR_ATTACHMENT0 + i) : [g.NONE]); const s = g.checkFramebufferStatus(g.FRAMEBUFFER); if (s != g.FRAMEBUFFER_COMPLETE) throw Error('framebuffer ' + s); return f; };
    const T = this.T = { g0: tex(g.RGBA8, w, h), g1: tex(g.RGBA16F, w, h), g2: tex(g.RGBA8, w, h), gz: tex(g.DEPTH_COMPONENT24, w, h), lD: tex(g.RGBA16F, w, h), lS: tex(g.RGBA16F, w, h), acc: tex(g.RGBA32F, w, h, g.LINEAR), tab: tex(g.RGBA32F, 8, 256),
      sh0: tex(g.DEPTH_COMPONENT24, this.opt.shadow, this.opt.shadow), sh1: tex(g.DEPTH_COMPONENT24, this.opt.shadow, this.opt.shadow) };
    const W = w >> 2, H = h >> 2, W2 = w >> 4, H2 = h >> 4; for (const [n, a, b] of [['b0', W, H], ['b1', W, H], ['b3', W2, H2], ['b2', W2, H2]]) T[n] = tex(g.RGBA16F, a, b, g.LINEAR); this.bl = [W, H, W2, H2];
    this.F = { g: fbo([T.g0, T.g1, T.g2], T.gz), l: fbo([T.lD, T.lS]), acc: fbo([T.acc]), s0: fbo([], T.sh0), s1: fbo([], T.sh1), b0: fbo([T.b0]), b1: fbo([T.b1]), b2: fbo([T.b2]), b3: fbo([T.b3]) };
    this.empty = g.createVertexArray();
  }
  prog(key, vs, fs) { if (this.progs[key]) return this.progs[key]; const g = this.g, p = g.createProgram(); for (const [t, s] of [[g.VERTEX_SHADER, vs], [g.FRAGMENT_SHADER, fs]]) { const h = g.createShader(t); g.shaderSource(h, s); g.compileShader(h); g.attachShader(p, h); if (!g.getShaderParameter(h, g.COMPILE_STATUS)) { const m = g.getShaderInfoLog(h), n = +(m.match(/0:(\d+)/) || [])[1]; throw Error(key + ' ' + m + '\n' + s.split('\n').slice(n - 2, n + 1).join('\n')); } }
    g.linkProgram(p); if (!g.getProgramParameter(p, g.LINK_STATUS)) throw Error(key + ' link ' + g.getProgramInfoLog(p)); const u = {}; for (let i = 0; i < g.getProgramParameter(p, g.ACTIVE_UNIFORMS); i++) { const a = g.getActiveUniform(p, i); u[a.name.replace('[0]', '')] = [g.getUniformLocation(p, a.name), a.type, a.size]; } return this.progs[key] = { p, u }; }
  use(P, vals) { const g = this.g; g.useProgram(P.p); this.unit = 0; this.set(P, vals); }
  set(P, vals) { const g = this.g; for (const k in vals) { const e = P.u[k]; if (!e) continue; const [l, t] = e, v = vals[k]; switch (t) { case g.FLOAT: v.length !== undefined ? g.uniform1fv(l, v) : g.uniform1f(l, v); break; case g.INT: g.uniform1i(l, v); break; case g.FLOAT_VEC2: g.uniform2fv(l, v); break; case g.FLOAT_VEC3: g.uniform3fv(l, v); break; case g.FLOAT_VEC4: g.uniform4fv(l, v); break; case g.FLOAT_MAT4: g.uniformMatrix4fv(l, false, v); break; case g.SAMPLER_2D: g.activeTexture(g.TEXTURE0 + this.unit); g.bindTexture(g.TEXTURE_2D, v); g.uniform1i(l, this.unit++); break; } } }
  // a material is one row of numbers the light reads. t0 [kind, .. ], t1.. see LIGHT
  mat(name, kind, t = {}) { let i = this.mats.findIndex(m => m.name === name); if (i < 0) { i = this.mats.length; this.mats.push({ name }); if (i > 254) throw Error('too many materials'); } const d = this.tabData; const put = (k, v) => v && v.forEach((x, j) => d[(i * 8 + k) * 4 + j] = x); put(0, [KIND[kind], ...(t.t0 || [0, 0, 0])]); put(1, t.t1 || [0, 0, 0, 0]); put(2, t.t2 || [0, 0, 0, 0]); put(3, t.t3 || [0, 0, 0, 0]); put(4, t.t4 || [0, 0, 0, 0]); this.tabDirty = true; return i; }
  surface(name, code, hair = false) { this.surf[name] = { code, hair }; }
  mesh({ index, uv, rest, mask, col, n, pos }) { const g = this.g, m = { vao: g.createVertexArray(), b: {}, n, count: index.length }; g.bindVertexArray(m.vao);
    const buf = (k, loc, size, data, type = g.FLOAT, nrm = false) => { const b = m.b[k] = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, data, typeof data === 'number' ? g.DYNAMIC_DRAW : g.STATIC_DRAW); g.enableVertexAttribArray(loc); g.vertexAttribPointer(loc, size, type, nrm, 0, 0); };
    buf('p0', 0, 3, n * 12); buf('p1', 1, 3, n * 12); buf('n', 2, 3, n * 12); if (uv) buf('uv', 3, 2, uv); if (rest) buf('r', 4, 3, rest); if (mask) buf('m', 5, 4, mask, mask instanceof Uint8Array ? g.UNSIGNED_BYTE : g.FLOAT, true); if (col) buf('c', 6, 4, col, g.UNSIGNED_BYTE, true); else { g.disableVertexAttribArray(6); }
    m.i = g.createBuffer(); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, m.i); g.bufferData(g.ELEMENT_ARRAY_BUFFER, index instanceof Uint32Array ? index : new Uint32Array(index), g.STATIC_DRAW); g.bindVertexArray(null); if (pos) this.move(m, pos[0], pos[0], pos[1]); return m; }
  reindex(m, index) { const g = this.g; g.bindVertexArray(m.vao); g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, m.i); g.bufferData(g.ELEMENT_ARRAY_BUFFER, index, g.STATIC_DRAW); g.bindVertexArray(null); m.count = index.length; }
  move(m, p0, p1, nrm) { const g = this.g; for (const [k, d] of [['p0', p0], ['p1', p1], ['n', nrm]]) { g.bindBuffer(g.ARRAY_BUFFER, m.b[k]); g.bufferSubData(g.ARRAY_BUFFER, 0, d); } }
  strands(points, K) { const g = this.g, m = { vao: g.createVertexArray(), hair: true, K, n: points }; g.bindVertexArray(m.vao); m.b0 = g.createBuffer(); m.b1 = g.createBuffer(); [[m.b0, 0], [m.b1, 2]].forEach(([b, l]) => { g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, points * 16 + 16, g.DYNAMIC_DRAW); for (let e = 0; e < 2; e++) { g.enableVertexAttribArray(l + e); g.vertexAttribPointer(l + e, 4, g.FLOAT, false, 16, e * 16); g.vertexAttribDivisor(l + e, 1); } }); g.bindVertexArray(null); return m; }
  moveStrands(m, a, b) { const g = this.g; g.bindBuffer(g.ARRAY_BUFFER, m.b0); g.bufferSubData(g.ARRAY_BUFFER, 0, a); g.bindBuffer(g.ARRAY_BUFFER, m.b1); g.bufferSubData(g.ARRAY_BUFFER, 0, b); }
  draw(it, vals, shadow) { if (it.hide) return; const g = this.g, m = it.mesh, sf = this.surf[it.surf], cut = it.u && it.u.uWipeS > 0, W = cut ? 'uniform vec4 uWipe;uniform float uWipeS;' : ''; let P;
    if (shadow) { if (it.noShadow) return; P = m.hair ? this.prog('zh' + !!cut, VS_HAIR, HEAD + 'in vec3 vP;in vec2 vUV;flat in float vId;in float vA;in float vX;uniform float uSlice;' + W + 'void main(){' + (cut ? 'if(gone(vP,uWipe,uWipeS,uSlice,gl_FragCoord.xy))discard;' : '') + 'if(vA<fract(h31(vec3(gl_FragCoord.xy,vId*.37))+uSlice*.61803399))discard;}') : it.cut ? this.prog('zc' + it.surf, VS_MESH, FS_MESH + sf.code.replace(/void main\s*\(\)/, 'void main_()') + 'void main(){main_();}') : cut ? this.prog('zw', VS_MESH, HEAD + 'in vec3 vP;uniform float uSlice;' + W + 'void main(){if(gone(vP,uWipe,uWipeS,uSlice,gl_FragCoord.xy))discard;}') : this.prog('z', VS_MESH, HEAD + 'void main(){}'); }
    else P = this.prog('s' + it.surf, m.hair ? VS_HAIR : VS_MESH, (m.hair ? FS_HAIR : FS_MESH) + sf.code);
    // hairs are far thinner than a pixel: each slice draws one share of them, that much denser, and the slices together show them all
    let k = 1, i0 = 0, cnt = m.hair ? it.count || m.n - 1 : 0; if (m.hair && it.thin && !it.count) { const S = Math.floor(m.n / m.K), px = vals.uPx * (shadow ? 40 : vals.far || 3); k = Math.max(1, Math.min(shadow ? 10 : 4, Math.floor(.5 * px / it.thin))); const part = Math.floor(S / k); i0 = part * ((vals.uSlice * (shadow ? 3 : 1)) % k); cnt = part * m.K; }
    this.use(P, { ...vals, uId0: i0, uDense: k, uMat: it.mat, uK: m.K || 1, uGrow: shadow ? 0 : it.grow || 0, uNearer: shadow ? 0 : it.near || 0, uWipeS: 0, ...(it.u || {}) }); if (it.cull) { g.enable(g.CULL_FACE); g.cullFace(it.cull === 'front' ? g.FRONT : g.BACK); } else g.disable(g.CULL_FACE);
    g.bindVertexArray(m.vao); if (m.hair) { if (m.first !== i0) { m.first = i0; for (const [b, l] of [[m.b0, 0], [m.b1, 2]]) { g.bindBuffer(g.ARRAY_BUFFER, b); for (let e = 0; e < 2; e++) g.vertexAttribPointer(l + e, 4, g.FLOAT, false, 16, (i0 * m.K + e) * 16); } } g.drawArraysInstanced(g.TRIANGLE_STRIP, 0, 4, cnt); } else g.drawElements(g.TRIANGLES, it.count || m.count, g.UNSIGNED_INT, (it.first || 0) * 4); }
  full(P) { this.g.bindVertexArray(this.empty); this.g.drawArrays(this.g.TRIANGLES, 0, 3); }
  // sc: {items, cam:{eye,at,up,fov,focus,lens}, key:{dir,col,size}, rim:{dir,col,size}, amb[6], points, fog, env, bounds:{c,r}, line, film}
  frame(sc, N = 8, seed = 0) { const g = this.g, { w, h, T, F } = this, near = sc.cam.near || .08, far = sc.cam.far || 120;
    if (this.tabDirty) { g.bindTexture(g.TEXTURE_2D, T.tab); g.texSubImage2D(g.TEXTURE_2D, 0, 0, 0, 8, 256, g.RGBA, g.FLOAT, this.tabData); this.tabDirty = false; }
    g.bindFramebuffer(g.FRAMEBUFFER, F.acc); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT);
    const cam = sc.cam, fy = cam.fov * D, dir = norm(sub(cam.at, cam.eye)), rt = norm(cross(dir, cam.up || [0, 1, 0])), up = cross(rt, dir), foc = cam.focus || Math.hypot(...sub(cam.at, cam.eye)), px = 2 * Math.tan(fy / 2) / h;
    const envKey = 'L' + (sc.envKey || 'd'), PL = this.prog(envKey, VS_FULL, LIGHT.replace('//ENV', 'vec3 amb(vec3 n);' + (sc.env || this.env))), PF = this.prog('fin', VS_FULL, FINISH);
    for (let i = 0; i < N; i++) { const q = i + 1 + seed % 97 * 0, jx = halton(q, 2) - .5, jy = halton(q, 3) - .5, a = 6.2831 * halton(q, 5), rr = Math.sqrt(halton(q, 7)) * (cam.lens || 0), s = N > 1 ? (halton(q, 2)) : .5;
      const e = add(cam.eye, add(mul(rt, Math.cos(a) * rr), mul(up, Math.sin(a) * rr))), V = look(e, add(e, dir), cam.up || [0, 1, 0]), P = persp(fy, w / h, near, far); P[8] = Math.cos(a) * rr / foc / (Math.tan(fy / 2) * w / h) * -1 + jx * 2 / w; P[9] = -Math.sin(a) * rr / foc / Math.tan(fy / 2) + jy * 2 / h; const VP = mm(P, V), IVP = inv4(VP);
      const B = sc.bounds, SR = B.r, lights = [[sc.key, F.s0], [sc.rim, F.s1]].map(([L, f], k) => { if (!L || !(L.col[0] + L.col[1] + L.col[2])) return { d: [0, 1, 0], c: [0, 0, 0], m: mm(ortho(-1, 1, -1, 1, 0, 1), look([0, 1, 0], [0, 0, 0], [0, 0, 1])) }; const d0 = norm(L.dir), x = norm(cross(Math.abs(d0[1]) > .95 ? [0, 0, 1] : [0, 1, 0], d0)), y = cross(d0, x), aa = 6.2831 * halton(q, 3 + k * 8), r2 = Math.sqrt((i + .5) / N) * (L.size || .02), d = norm(add(d0, add(mul(x, Math.cos(aa) * r2), mul(y, Math.sin(aa) * r2))));
        const M = mm(ortho(-SR, SR, -SR, SR, 0, SR * 4), look(add(B.c, mul(d, SR * 2)), B.c, Math.abs(d[1]) > .95 ? [0, 0, 1] : [0, 1, 0])); g.bindFramebuffer(g.FRAMEBUFFER, f); g.viewport(0, 0, this.opt.shadow, this.opt.shadow); g.enable(g.DEPTH_TEST); g.disable(g.BLEND); g.depthMask(true); g.clear(g.DEPTH_BUFFER_BIT); if (L.shadow !== false) for (const it of sc.items) this.draw(it, { uVP: M, uS: s, uEye: add(B.c, mul(d, 40)), uPx: SR * 2 / this.opt.shadow / 40, uSlice: i, uTime: sc.time || 0 }, true); return { d, c: L.col, m: M }; });
      g.bindFramebuffer(g.FRAMEBUFFER, F.g); g.viewport(0, 0, w, h); g.enable(g.DEPTH_TEST); g.disable(g.BLEND); g.clearColor(0, 0, 0, 0); g.clear(g.COLOR_BUFFER_BIT | g.DEPTH_BUFFER_BIT); const vals = { far: foc, uVP: VP, uS: s, uEye: e, uPx: px, uSlice: i, uTime: sc.time || 0 }; for (const it of sc.items) if (!it.shadowOnly) this.draw(it, vals, false);
      g.disable(g.DEPTH_TEST); g.disable(g.CULL_FACE); g.bindFramebuffer(g.FRAMEBUFFER, F.l); const pts = (sc.points || []), P4 = new Float32Array(16), C4 = new Float32Array(12); pts.forEach((p, k) => { P4.set([...p.pos, p.size || .1], k * 4); C4.set(p.col, k * 3); });
      this.use(PL, { g0: T.g0, g1: T.g1, g2: T.g2, gz: T.gz, sh0: T.sh0, sh1: T.sh1, uTab: T.tab, uIVP: IVP, uL0: lights[0].m, uL1: lights[1].m, uEye: e, uRes: [w, h], uSlice: i, uPx: px, uKD: lights[0].d, uKC: lights[0].c, uKM: sc.key ? norm(sc.key.dir) : [0, 1, 0], uRD: lights[1].d, uRC: lights[1].c, uSh: [1.2 / this.opt.shadow, 0, SR * 2 / this.opt.shadow * 1.4, SR * 4], uAmb: sc.amb.flat(), uPt: P4, uPtC: C4, uFog: sc.fog ? [sc.fog.k, sc.fog.from || 0, 0, 1] : [0, 0, 0, 0], uFogC: sc.fog ? sc.fog.col : [0, 0, 0], uAO: sc.ao === undefined ? 1 : sc.ao, uTime: sc.time || 0, ...(sc.envU || {}) }); this.full();
      g.bindFramebuffer(g.FRAMEBUFFER, F.acc); g.enable(g.BLEND); g.blendFunc(g.ONE, g.ONE); const ln = sc.line; this.use(PF, { g0: T.g0, g1: T.g1, g2: T.g2, gz: T.gz, lD: T.lD, lS: T.lS, uTab: T.tab, uRes: [w, h], uSlice: i, uPx: px, uNear: near, uFar: far, uWeight: 1 / N, uLine: ln ? [ln.width * h / 720, ln.depth || 1, ln.crease || .35, ln.strength || 1] : [0, 0, 0, 0] }); this.full(); g.disable(g.BLEND); }
    this.film(sc, seed); }
  film(sc, seed = 0) { const g = this.g, { T, F, w, h } = this, [W, H, W2, H2] = this.bl, f = { exp: 1, grain: .012, vig: .35, bloom: .12, sat: 1, lift: [0, 0, 0], gain: [1, 1, 1], cut: 1.1, fade: 0, tint: [0, 0, 0], ...(sc.film || {}) }, B = this.prog('blur', VS_FULL, BLUR);
    const pass = (fb, vw, vh, t, d, cut) => { g.bindFramebuffer(g.FRAMEBUFFER, fb); g.viewport(0, 0, vw, vh); this.use(B, { t, uD: d, uCut: cut }); this.full(); }; g.disable(g.DEPTH_TEST); g.disable(g.BLEND);
    pass(F.b0, W, H, T.acc, [1.5 / w * 2, 0], f.cut); pass(F.b1, W, H, T.b0, [0, 1 / H], 0); pass(F.b3, W2, H2, T.b1, [1 / W2, 0], 0); pass(F.b2, W2, H2, T.b3, [0, 1 / H2], 0);
    g.bindFramebuffer(g.FRAMEBUFFER, null); g.viewport(0, 0, w, h); this.use(this.prog('film', VS_FULL, FILM), { t: T.acc, b1: T.b1, b2: T.b2, uRes: [w, h], uExp: f.exp, uGrain: f.grain, uVig: f.vig, uBloom: f.bloom, uFrame: seed % 1000, uSat: f.sat, uLift: f.lift, uGain: f.gain, uFade: f.fade, uTint: f.tint }); this.full(); }
}
