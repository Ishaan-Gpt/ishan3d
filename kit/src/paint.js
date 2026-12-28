// What every surface looks like, worked out from where a point lies on the base body (vR, metres, the same place on every person) and a few masks. No pictures.
// masks vM: lips, head, thin parts (ears, tip of the nose), scalp   vC: soles, knuckles and joints, inside, lid rims
const BLOB = `float blob(vec3 c,vec3 r){vec3 d=(vR-c)/r;return exp(-dot(d,d));} float blob2(vec3 c,vec3 r){vec3 q=vec3(abs(vR.x),vR.yz);vec3 d=(q-c)/r;return exp(-dot(d,d));}
vec2 cell(vec3 p){vec3 i=floor(p),f=fract(p);float a=9.,b=9.;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){vec3 g=vec3(x,y,z),o=h33(i+g);vec3 d=g+o-f;float l=dot(d,d);if(l<a){b=a;a=l;}else if(l<b)b=l;}return sqrt(vec2(a,b));}
`;
// uniforms of the skin: uTone base colour (linear), uRed how much blood shows, uLip colour, uLipK, uFreck [amount, size, darkness], uPore, uOil, uMake [blush, eye shadow, liner, -], uSpot small marks, uDark under the eyes, uBeard, uHairC, uSmooth 0 real..1 simple
import { HAND } from './hands.js';
export const SKIN = BLOB + HAND + `uniform vec3 uTone,uLip,uHairC,uBlush; uniform float uRed,uLipK,uPore,uOil,uSpot,uDark,uBeard,uSmooth,uFlush; uniform vec3 uFreck; uniform vec4 uMake; uniform vec4 uBrowA,uBrowB; uniform vec3 uBrowC;
void main(){S s;vec3 n=normalize(gl_FrontFacing?vN:-vN);float head=vM.y;vec3 c=uTone;float real=1.-uSmooth;
 float big=fbm(vR*22.)-.47,mid=fbm(vR*95.+3.)-.47,fine=vn(vR*900.)-.5;
 // blood: cheeks, nose, ears, chin, eyelids, fingers, knees; yellower forehead; cooler jaw and temples
 float cheek=blob2(vec3(.040,.683,.128),vec3(.022,.018,.03)),nose=blob(vec3(0.,.686,.165),vec3(.013,.013,.02)),chin=blob(vec3(0.,.630,.150),vec3(.016,.010,.02)),ear=vM.z*step(.5,vM.y),lids=vC.w;vec4 hl=handLines();
 float red=cheek*.55+nose*.55+chin*.25+ear*.5+lids*.45+vC.y*.40+vC.x*.55+uFlush*(cheek+nose*.6+ear*.7);red+=big*.55+mid*.35*real;
 vec3 blood=vec3(1.10,.74,.72);c*=mix(vec3(1),blood,clamp(red*uRed,-.4,1.1));c*=1.+real*(mid*.13+fine*.03+big*.08);
 float fore=blob(vec3(0.,.775,.12),vec3(.05,.022,.05))*head;c*=mix(vec3(1),vec3(1.03,1.,.9),fore*.6*real);float jawz=blob2(vec3(.055,.645,.07),vec3(.03,.02,.05))*head;c*=mix(vec3(1),vec3(.94,.98,1.0),jawz*.5*real);
 float dark=blob2(vec3(.030,.7085,.142),vec3(.0125,.0045,.012))*uDark;c*=mix(vec3(1),vec3(.76,.68,.74),dark);
 // freckles and small marks
 if(uFreck.x>0.){float z=(cheek*1.2+nose*1.1+blob(vec3(0.,.70,.15),vec3(.045,.013,.03))*.9+.10*head+.05)*uFreck.x;vec3 q=vR*vec3(1.,1.,1.)*uFreck.y;vec2 w=cell(q);float k=h31(floor(q*.999+vec3(3.1)));float sz=.16+.22*vn(q*.6+9.);float d=smoothstep(sz,sz*.45,w.x)*smoothstep(1.-clamp(z,0.,.95),1.02-clamp(z,0.,.95)*.75,vn(q*1.7+4.)+.28);c=mix(c,c*vec3(.72,.50,.38),clamp(d*uFreck.z,0.,1.));}
 if(uSpot>0.){vec2 w=cell(vR*31.+uSpot*13.7);float id=h31(floor(vR*31.+uSpot*13.7+.5));c=mix(c,c*vec3(.42,.30,.25),smoothstep(.055,.03,w.x)*.8);}
 // the soft shade that brow hairs throw on the skin
 if(uBrowB.w>0.&&head>.5){float bx=(abs(vR.x)-uBrowA.x)/(uBrowB.x-uBrowA.x),bm=(uBrowA.z-uBrowA.x)/(uBrowB.x-uBrowA.x);float by=bx<bm?mix(uBrowA.y,uBrowA.w,sin(clamp(bx/bm,0.,1.)*1.5708)):mix(uBrowB.y,uBrowA.w,cos(clamp((bx-bm)/(1.-bm),0.,1.)*1.5708));float bt=uBrowB.z*mix(1.,.3,smoothstep(.45,1.,bx))*.62;float k=smoothstep(1.,.15,abs(vR.y-by)/bt)*smoothstep(-.06,.16,bx)*smoothstep(1.05,.9,bx);c=mix(c,uBrowC*.5+c*.25,k*uBrowB.w*(.7+.6*vn(vR*1100.)));}
 // lips
 float lip=smoothstep(.10,.34,vM.x+real*(vn(vR*700.)-.5)*.05)*uLipK;float lines=(vn(vec3(vR.x*1500.,vR.y*260.,vR.z*200.))-.5);vec3 lc=uLip*(1.+real*lines*.22);c=mix(c,lc,lip);c=mix(c,vec3(.32,.085,.075),smoothstep(.4,.9,vC.z)*head);
 // make-up
 c=mix(c,uBlush,clamp(cheek*uMake.x,0.,1.)*.6);float sh=lids*smoothstep(.722,.734,vR.y);c=mix(c,c*vec3(.70,.52,.50),clamp(sh*uMake.y,0.,1.));c=mix(c,vec3(.012,.008,.007),smoothstep(.62,.92,lids)*smoothstep(.724,.731,vR.y)*uMake.z);
 // beard shadow and shaved scalp under the hair
 float bz=smoothstep(.672,.655,vR.y-abs(vR.x)*.28)*smoothstep(.585,.61,vR.y)*smoothstep(.02,.06,vR.z)*head*(1.-lip)+blob(vec3(0.,.6755,.155),vec3(.022,.0045,.02))*.8;c=mix(c,mix(c,vec3(.10,.09,.09),.45),clamp(bz*uBeard,0.,1.)*(.7+.6*vn(vR*1400.)));c=mix(c,uHairC*.7+c*.08,smoothstep(.40,.85,vM.w+(fbm(vR*90.)-.47)*.6)*.9);
 // pores, fine lines, lip folds
 float h=0.;if(uPore>0.){vec2 w=cell(vR*mix(1150.,1500.,vn(vR*40.)));float where=clamp(nose*1.3+cheek*.9+fore*.7+chin*.8+.30,0.,1.4);h+=-smoothstep(.42,.05,w.x)*.00007*where*(1.-lip);h+=(vn(vR*520.)-.5)*.00005*(1.-lip);h+=lines*.00022*lip;vec2 w2=cell(vR*420.);h+=smoothstep(.0,.25,w2.y-w2.x)*.00003*(1.-head)*(1.-lip);h*=uPore;s.n=bump(n,h,1.);}else s.n=n;
 c=mix(c,c*mix(vec3(.74,.55,.48),vec3(.80,.62,.56),uSmooth),hl.x*mix(.62,.55,uSmooth));if(hl.y>0.||hl.z>0.){vec3 nc=mix(c*vec3(1.10,.98,.98)+vec3(.03,.012,.012),vec3(.78,.70,.64),hl.w*.55);c=mix(c,nc,hl.y);c*=1.-.30*hl.z;h=mix(h,0.,hl.y);}h-=hl.x*.00032;h+=hl.y*.00030-hl.z*.00015;if(hl.x+hl.y+hl.z>0.)s.n=bump(n,h,1.);
 s.alb=c;float oil=(fore*.5+nose*.8+blob2(vec3(.045,.70,.128),vec3(.018,.010,.03))*.55+chin*.4)*uOil;s.rough=mix(.52,.36,clamp(oil,0.,1.))+real*(vn(vR*300.)-.5)*.10;s.rough=mix(s.rough,.30,lip*.8);s.b=mix(.75,1.25,clamp(oil,0.,1.));s.b=mix(s.b,1.15,lip);s.a=clamp(.22+ear*.9+lids*.35+vC.x*0.+blob2(vec3(.0125,.682,.158),vec3(.006,.006,.012))*.7,0.,1.);s.b*=.8;s.rough=mix(s.rough,.24,hl.y);s.b=mix(s.b,1.1,hl.y);s.cav=1.-.35*hl.x;put(s);}`;
// clay: skin, hair and cloth of one stuff: fingerprints, small dents, no two places alike
export const CLAY = BLOB + HAND + `uniform vec3 uTone,uLip; uniform float uLipK,uFrame; uniform vec3 uTint;
float prints(vec3 p){float h=0.;for(int k=0;k<2;k++){vec3 q=p*(k==0?46.:71.)+float(k)*17.+uFrame*vec3(.07,.05,.09);vec3 i=floor(q);vec3 o=h33(i);vec3 f=fract(q)-.5-(o-.5)*.5;float on=step(.62,h31(i+3.));float r=length(f.xy*vec2(1.,.72)+f.z*.3);h+=on*smoothstep(.42,.25,r)*sin(r*62.+vn(q*3.)*4.)*.5;}return h;}
void main(){S s;vec3 n=normalize(gl_FrontFacing?vN:-vN);vec3 c=uTone*uTint;float lip=smoothstep(.25,.4,vM.x)*uLipK;c=mix(c,uLip,lip);c*=1.+(fbm(vR*30.)-.47)*.16;c=mix(c,c*vec3(1.08,.86,.82),.5*blob2(vec3(.040,.683,.128),vec3(.022,.018,.03))*vM.y);
 float h=(fbm(vR*60.+uFrame*.13)-.47)*.0024+(vn(vR*24.+uFrame*.2)-.5)*.0034+prints(vR)*.00026;vec4 hl=handLines();h+=hl.y*.0006-hl.x*.0007-hl.z*.0006;c*=1.-.25*max(hl.x,hl.z);s.n=bump(n,h,.9);s.alb=c;s.rough=.55;s.a=.2;s.b=.45;s.cav=1.;put(s);}`;
// eyes: vR is the place on the ball (unit sphere, z to the front). The iris lies behind a clear dome and shifts as you look past it.
// the shade of the lids on the ball: their edges as they stand at this moment, five places each
const LIDS = `uniform vec3 uHx,uHy,uHz;uniform float uLU[5],uLL[5];
float lidAt(int k,float a){float f=clamp((a+50.)/25.,0.,3.999);int i=int(f);float t=f-float(i);return k==0?mix(uLU[i],uLU[i+1],t):mix(uLL[i],uLL[i+1],t);}
vec2 lidShade(vec3 n){vec3 d=vec3(dot(n,uHx),dot(n,uHy),dot(n,uHz));float a=degrees(atan(d.x,max(d.z,.01))),e=degrees(asin(clamp(d.y,-1.,1.)));return vec2(lidAt(0,a)-e,e-lidAt(1,a));}
`;
export const EYE = LIDS + `uniform vec3 uEx,uEy,uEz,uI1,uI2,uI3,uWhite,uLd,uLid; uniform float uShut; uniform float uIris,uPupil,uVeins,uSimple,uSeed;
void main(){S s;vec3 p=normalize(vR),v=normalize(uEye-vP);vec3 vl=vec3(dot(v,uEx),dot(v,uEy),dot(v,uEz)),l=vec3(dot(uLd,uEx),dot(uLd,uEy),dot(uLd,uEz));float ri=sin(uIris),z0=cos(uIris)-.02;vec3 d=refract(-vl,normalize(p*vec3(1.35,1.35,1.)),1./1.336);vec3 h=p+d*((z0-p.z)/min(d.z,-.05));float r=length(h.xy)/ri,rs=length(p.xy)/ri;float a=atan(h.y,h.x);
 vec3 w=uWhite;float vein=0.;if(uVeins>0.){vec2 q=vec2(atan(p.y,p.x)*3.,acos(p.z)*5.);float side=smoothstep(.55,1.3,acos(clamp(p.z,-1.,1.)));float n1=abs(vn(vec3(q*3.+vn(vec3(q*4.,2.)),uSeed))-.5);vein=smoothstep(.045,.0,n1)*side;w=mix(w,w*vec3(.98,.70,.66),vein*uVeins*.6);w=mix(w,w*vec3(1.,.86,.80),side*.5*uVeins);}
 w*=1.-.10*smoothstep(1.35,1.,rs);
 float fib=vn(vec3(cos(a)*22.,sin(a)*22.,r*2.2+uSeed))*.6+vn(vec3(cos(a)*52.,sin(a)*52.,r*3.))*.4;float crypt=vn(vec3(cos(a)*7.,sin(a)*7.,r*4.+uSeed*3.));vec3 ir=mix(uI1,uI2,smoothstep(.35,.95,r+.25*(fib-.5)*(1.-uSimple)));ir=mix(ir,uI3,smoothstep(.62,.38,r+(fib-.5)*.3*(1.-uSimple))*.85);ir*=mix(.62+.85*fib,1.,uSimple);ir*=mix(1.-.35*smoothstep(.6,.8,crypt),1.,uSimple);
 float caus=.75+.9*clamp(dot(normalize(vec3(h.xy/ri,.35)),normalize(vec3(-l.xy,.5))),0.,1.)*max(l.z,.0);ir*=caus;ir*=1.-.72*smoothstep(.80,1.02,r);ir=mix(ir,vec3(.004),smoothstep(uPupil+.045,uPupil-.02,r));
 float k=smoothstep(1.06,.94,rs);vec3 c=mix(w,ir,k);c*=1.-.35*smoothstep(1.02,1.0,rs)*smoothstep(.9,1.,rs);s.alb=c;vec3 n=normalize(vN);vec3 dome=normalize(vec3(p.xy*mix(1.,1.55,smoothstep(1.1,.85,rs)),p.z));n=normalize(uEx*dome.x+uEy*dome.y+uEz*dome.z);s.n=n;s.rough=mix(.12,.05,k);s.a=0.;s.b=1.;s.cav=1.;vec2 ls=lidShade(normalize(vN));float sh=mix(.30,1.,smoothstep(-2.,13.,ls.x))*mix(.62,1.,smoothstep(-1.,6.,ls.y));vec3 tint=mix(vec3(.86,.60,.52),vec3(1.),smoothstep(-1.,5.,min(ls.x,ls.y)));s.alb*=sh*tint;s.b*=mix(.25,1.,smoothstep(0.,6.,ls.x));s.cav=mix(.4,1.,sh);s.alb=mix(s.alb,uLid,uShut);s.b*=1.-uShut;s.rough=mix(s.rough,.6,uShut);put(s);}`;
// drawn eyes: flat shapes; light spots stay where the light is, not where the eye turns
export const EYE_CEL = `uniform vec3 uLid; uniform float uShut; uniform vec3 uEx,uEy,uEz,uI1,uI2,uI3,uWhite; uniform float uIris,uPupil,uTall; uniform vec2 uHi;
void main(){S s;vec3 p=normalize(vR);float ri=sin(uIris);vec2 q=p.xy/ri/vec2(1.,uTall);float r=length(q);vec3 c=uWhite;c=mix(c,uWhite*vec3(.66,.60,.76),smoothstep(.30,.36,p.y-.02*0.));if(r<1.){float g=q.y*.5+.5;c=mix(uI3,uI1,smoothstep(.05,.75,1.-g));float a=atan(q.y,q.x);float ray=smoothstep(.35,.65,vn(vec3(cos(a)*9.,sin(a)*9.,2.)));c=mix(c,mix(c,uI3,.55),ray*smoothstep(.45,.95,r)*step(-.2,q.y));c=mix(c,uI3*.55,smoothstep(.84,.88,r));vec2 pq=q/vec2(uPupil,uPupil*1.15);c=mix(c,uI3*.28,smoothstep(1.04,.96,length(pq)));float low=smoothstep(.42,.46,length(q-vec2(0.,-.95))*.62);c=mix(uI2,c,low);vec2 h=q-uHi*vec2(1.,1.);float h1=length(h*vec2(1.15,.95));c=mix(c,vec3(1.),smoothstep(.31,.28,h1));vec2 h2=q+uHi*vec2(.75,.95);c=mix(c,vec3(.93,1.,.95),smoothstep(.13,.10,length(h2)));}
 s.alb=mix(c,uLid,uShut);s.n=normalize(vN);s.rough=.5;s.a=0.;s.b=.5;s.cav=1.;put(s);}`;
export const TEETH = `uniform vec3 uTone,uLipP,uFwd;uniform float uGum,uDeep;void main(){S s;vec3 q=vP-uLipP;float dq=dot(q,uFwd),side=length(q-uFwd*dq),deep=max(-dq,0.),far=uDeep>0.?clamp((side-.015*uDeep)/(.012*uDeep),0.,1.):0.;float dk=mix(1.,mix(.14,1.,exp(-max(deep-.016*uDeep,0.)/(.030*uDeep))),step(.001,uDeep));s.n=normalize(gl_FrontFacing?vN:-vN);s.alb=mix(uTone,vec3(.55,.18,.17),uGum)*mix(pow(vec3(dk),vec3(.7,1.35,1.35)),vec3(.62,.25,.19),far*.85);   // back teeth stand in the red light of the mouth, not in the daylight
 s.rough=mix(.27,.85,far);s.a=.0;s.b=.6*dk*dk*(1.-far);s.cav=max(dk,far*.8);put(s);}`;
// hair: root to tip colour, a shade of its own for every strand
export const HAIR = `uniform vec3 uRoot,uTip,uGlint; uniform float uVary,uSeedH;
void main(){cut(vA);S s;float k=h11(vId*.731+uSeedH),e=vUV.x;vec3 c=mix(uRoot,uTip,smoothstep(.05,.95,e+(k-.5)*.4));c*=1.+uVary*(k-.5);c=mix(c,c*uGlint,step(.86,h11(vId*1.7+3.)));s.alb=c;s.n=normalize(vT);s.rough=.4;s.a=0.;s.b=k;s.cav=1.;put(s);}`;
export const LASH = `uniform vec3 uRoot;void main(){cut(vA);S s;s.alb=uRoot;s.n=normalize(vT);s.rough=.5;s.a=0.;s.b=.5;s.cav=1.;put(s);}`;
export const FLAT = `uniform vec3 uTone;uniform float uRg;void main(){S s;s.alb=uTone;s.n=normalize(gl_FrontFacing?vN:-vN);s.rough=uRg>0.?uRg:.6;s.a=0.;s.b=.5;s.cav=1.;put(s);}`;
// drawn skin: one colour, blush and lips as flat shapes
export const SKIN_CEL = BLOB + HAND + `uniform vec3 uTone,uLip,uBlush,uHairC,uInk,uShade,uHx,uHy,uHz; uniform float uLipK,uFlush,uEgg;void main(){S s;vec3 n=normalize(gl_FrontFacing?vN:-vN);vec3 c=uTone;float ck=blob2(vec3(.040,.692,.13),vec3(.014,.0095,.05));c=mix(c,uBlush,smoothstep(.15,.95,ck)*.42*uFlush*vM.y);c=mix(c,uLip,smoothstep(.22,.34,vM.x)*uLipK);c=mix(c,vec3(.40,.09,.10),smoothstep(.4,.8,vC.z)*vM.y);c=mix(c,uHairC,smoothstep(.45,.55,vM.w));float f=vM.y*smoothstep(.05,.09,vR.z)*step(.600,vR.y);
 vec3 e=normalize(vec3(vR.x*.95,(vR.y-.712)*.55,vR.z-.045));vec3 en=normalize(uHx*e.x+uHy*e.y+uHz*e.z);n=normalize(mix(n,en,clamp(f*uEgg,0.,1.)));
 // nose: a small wedge of shade on one side, and the point under it
 {vec2 q=vR.xy-vec2(0.,.6865);float w=smoothstep(.0008,.0,max(max(-q.y-.0040,q.y-.0062+abs(q.x-.0012)*1.0),max(-q.x+.0006,q.x-.0042+(q.y+.0040)*.40)))*step(.13,vR.z);c=mix(c,uShade,w*.9*f*uEgg);float dt=smoothstep(.0011,.0006,length((vR.xy-vec2(.0006,.6842))*vec2(.55,1.4)));c=mix(c,uInk,dt*f*.75*uEgg);}
 {vec4 hl=handLines();c=mix(c,uShade,hl.x*.75);c=mix(c,mix(c,vec3(1.,.93,.90),.55),hl.y);c=mix(c,uInk*.5+c*.5,hl.z*.55);}
 s.alb=c;s.n=n;s.rough=.6;s.a=0.;s.b=.4;s.cav=.5;put(s);}`;
