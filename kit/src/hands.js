// The lines of a hand, found once on the base: where each finger folds, where its nail sits, and the three folds of the palm.
import { add, sub, mul, mad, norm, cross, dot, lerp3, qrot } from './mathx.js';
export function handLines(B, rig) {
  if (B.handLines) return B.handLines; const A = B.A, K = B.K, X = A.base, nb = B.parts.body[1], id = {}; B.rig.joints.forEach((j, i) => { id[j.name] = i; }); const W = v => { const o = {}; for (let k = 0; k < K; k++) o[A.wI[v * K + k]] = (o[A.wI[v * K + k]] || 0) + A.wV[v * K + k]; return o; };
  const hand = []; for (let v = 0; v < nb; v++) if (X[v * 3] > .4) hand.push([v, W(v)]); const at = v => [X[v * 3], X[v * 3 + 1], X[v * 3 + 2]];
  const between = (a, b) => { let s = [0, 0, 0], q = 0; for (const [v, w] of hand) { const k = (w[a] || 0) * (w[b] || 0); if (k > 0) { s = mad(s, at(v), k); q += k; } } return mul(s, 1 / q); };
  const all = a => { const o = []; for (const [v, w] of hand) if ((w[a] || 0) > .5) o.push(at(v)); return o; };
  const c = [], d = [], n = [], P = {}, Nc = [], Nd = [], Nn = []; for (const f of ['thumb', 'index', 'middle', 'ring', 'little']) { const j = [1, 2, 3].map(k => id[`${f}_0${k}_l`]), p = [between(id.hand_l, j[0]), between(j[0], j[1]), between(j[1], j[2])], end = all(j[2]), ax0 = norm(sub(mul(end.reduce((s, x) => add(s, x), [0, 0, 0]), 1 / end.length), p[2])); let far = -9; for (const x of end) far = Math.max(far, dot(sub(x, p[2]), ax0));
    // the palm side is where the finger goes when it bends about its own axis
    const flex = qrot(rig.R0[j[1]], B.rig.joints[j[1]].dof[0][1]); let pm = cross(flex, ax0); pm = norm(mad(pm, ax0, -dot(pm, ax0))); const tip = mad(p[2], ax0, far), D = [norm(sub(p[1], p[0])), norm(sub(p[2], p[1])), ax0], sd = norm(cross(ax0, pm)); P[f] = { p, up: mul(pm, -1), tip };
    let hw = 0; for (const x of end) { const q = sub(x, p[2]), a = dot(q, ax0); if (a > far * .5 && a < far * .9) hw = Math.max(hw, Math.abs(dot(q, sd))); } const hl = far * .27; Nc.push(...mad(mad(p[2], ax0, far * .72), pm, -hw * .5), hw * .80); Nd.push(...ax0, hl); Nn.push(...mul(pm, -1));
    for (let k = f === 'thumb' ? 1 : 0; k < 3; k++) { const dd = k ? norm(add(D[k - 1], D[k])) : D[0]; c.push(...(k ? p[k] : mad(p[0], D[0], f === 'little' ? .010 : .014)), k === 0 ? .014 : k === 1 ? .0115 : .0100); d.push(...dd); n.push(...norm(mad(pm, dd, -dot(pm, dd)))); } }
  // palm: heart, head and life line, each through four points between the finger roots, the wrist and the root of the thumb
  const wrist = between(id.hand_l, id.radius_ease2_l ?? id.radius_l), I = P.index.p[0], M = P.middle.p[0], R = P.ring.p[0], L = P.little.p[0], g = lerp3; const E = [g(L, wrist, .16), g(R, wrist, .20), g(M, wrist, .13), g(g(I, M, .55), wrist, -.02), g(I, wrist, .16), g(M, wrist, .30), g(R, wrist, .40), g(L, wrist, .50), g(I, wrist, .13), g(g(I, M, .35), wrist, .40), g(g(I, M, .50), wrist, .60), g(g(I, M, .6), wrist, .76)];
  const palmN = norm(mul(add(P.middle.up, P.ring.up), -1)), la = [], lb = []; for (const e of [0, 4, 8]) for (let i = 0; i < 3; i++) { la.push(...E[e + i]); lb.push(...E[e + i + 1]); } const F = x => Float32Array.from(x);
  return B.handLines = { uHc: F(c), uHd: F(d), uHn: F(n), uPa: F(la), uPb: F(lb), uPn: palmN, uPm: mad(lerp3(M, wrist, .5), palmN, -.004), uNc: F(Nc), uNd: F(Nd), uNn: F(Nn), uHandX: wrist[0] - .01, P }; }
// in the shader: x = how deep a fold (0..1), y = nail (0..1), z = the groove round the nail, w = white edge of the nail
export const HAND = `uniform vec4 uHc[14],uNc[5],uNd[5];uniform vec3 uHd[14],uHn[14],uPa[9],uPb[9],uNn[5],uPn,uPm;uniform float uHandX;
vec4 handLines(){vec4 o=vec4(0.);if(abs(vR.x)<uHandX||vM.y>.5)return o;vec3 p=vec3(abs(vR.x),vR.yz);float wob=(vn(vR*330.)-.5)*.0016;
 for(int i=0;i<14;i++){vec3 q=p-uHc[i].xyz;float R=uHc[i].w;if(dot(q,q)>R*R*3.)continue;float a=dot(q,uHd[i])+wob;float s=dot(q,uHn[i])/R;float pa=smoothstep(-.05,.35,s);o.x=max(o.x,(exp(-pow(a/.00085,2.))+.55*exp(-pow((a-.0024)/.0007,2.)))*pa);float bk=smoothstep(-.25,-.6,s);if(i!=2&&i!=5&&i!=8&&i!=11)o.x=max(o.x,.5*bk*(exp(-pow(a/.0007,2.))+exp(-pow((a-.0026)/.0006,2.))+exp(-pow((a+.0026)/.0006,2.))));}
 float dp=1.,ds=0.;for(int i=0;i<9;i++){vec3 ab=uPb[i]-uPa[i],q=p-uPa[i];q-=uPn*dot(q,uPn);ab-=uPn*dot(ab,uPn);float t=clamp(dot(q,ab)/dot(ab,ab),0.,1.);float dd=length(q-ab*t);if(dd<dp){dp=dd;float w=(float(i-(i/3)*3)+t)/3.;ds=smoothstep(0.,.12,w)*smoothstep(1.,.70,w);}}
 o.x=max(o.x,exp(-pow((dp+wob)/.0010,2.))*.62*ds*smoothstep(.002,.010,dot(p-uPm,uPn)));
 for(int i=0;i<5;i++){vec3 q=p-uNc[i].xyz;if(dot(q,q)>.0009)continue;float a=dot(q,uNd[i].xyz)/uNd[i].w,s=dot(q,cross(uNd[i].xyz,uNn[i]))/uNc[i].w,z=dot(q,uNn[i]);if(z<0.)continue;float f=pow(abs(a*mix(1.,.86,step(0.,a))),2.6)+pow(abs(s),2.6);o.y=max(o.y,smoothstep(1.08,.92,f));o.z=max(o.z,smoothstep(.75,1.02,f)*smoothstep(1.5,1.1,f)*smoothstep(.95,.5,a));o.w=max(o.w,smoothstep(.80,.92,a)*smoothstep(1.08,.92,f));}
 return o;}
`;
