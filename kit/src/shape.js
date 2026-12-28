// From one plain settings file to one body at rest: sliders first, then lengths and sizes along the real joints, then free sculpting.
// Every step is a smooth map of the whole space the body stands in, so skin, joints, bones, muscles and clothes all go through the same one.
import { clamp, norm, sub, add, mul, dot, cross, dist } from './mathx.js';
const tri = (x, a, m, b) => [Math.max(0, 1 - 2 * x), 1 - Math.abs(2 * x - 1), Math.max(0, 2 * x - 1)];   // min, average, max shares of a 0..1 slider
export function macroWeights(s) {
  const g = clamp(s.sex ?? .5), male = g, female = 1 - g, age = clamp(((s.age ?? 25) - 25) / 65), A = { old: age, young: 1 - age }, M = tri(clamp(s.muscle ?? .5)), W = tri(clamp(s.weight ?? .5)), H = tri(clamp(s.tall ?? .5)), P = tri(clamp(s.proportions ?? .5)), C = tri(clamp(s.bust ?? .5)), F = tri(clamp(s.firmness ?? .6));
  const r = s.ancestry || { caucasian: 1 }, rs = (r.african || 0) + (r.asian || 0) + (r.caucasian || 0) || 1;
  return { male, female, ...A, minmuscle: M[0], averagemuscle: M[1], maxmuscle: M[2], minweight: W[0], averageweight: W[1], maxweight: W[2], minheight: H[0], maxheight: H[2], uncommonproportions: P[0], idealproportions: P[2], african: (r.african || 0) / rs, asian: (r.asian || 0) / rs, caucasian: (r.caucasian || 0) / rs, mincup: C[0], averagecup: C[1], maxcup: C[2], minfirmness: F[0], averagefirmness: F[1], maxfirmness: F[2] };
}
// plain words for the settings file -> the sliders behind them (minus side, plus side). l- entries are mirrored to r-.
export const WORDS = {
  'shoulders.width': ['measure/measure-shoulder-dist'], 'chest.width': ['torso/torso-scale-horiz'], 'chest.depth': ['torso/torso-scale-depth'], 'chest.muscle': ['torso/torso-muscle-pectoral'], 'back.muscle': ['torso/torso-muscle-dorsi'], 'torso.v_shape': ['torso/torso-vshape'], 'waist.width': ['measure/measure-waist-circ'],
  'hips.width': ['hip/hip-scale-horiz'], 'hips.depth': ['hip/hip-scale-depth'], 'hips.round': ['measure/measure-hips-circ'], 'neck.width': ['measure/measure-neck-circ'], 'neck.length': ['measure/measure-neck-height'],
  'belly.fat': ['stomach/stomach-tone', -1], 'belly.pregnant': ['stomach/stomach-pregnant'], 'buttocks.fat': ['buttocks/buttocks-volume'], 'upper_arm.fat': ['armslegs/l-upperarm-fat'], 'forearm.fat': ['armslegs/l-lowerarm-fat'], 'thigh.fat': ['armslegs/l-upperleg-fat'], 'calf.fat': ['armslegs/l-lowerleg-fat'],
  'shoulder.muscle': ['armslegs/l-upperarm-shoulder-muscle'], 'upper_arm.muscle': ['armslegs/l-upperarm-muscle'], 'forearm.muscle': ['armslegs/l-lowerarm-muscle'], 'thigh.muscle': ['armslegs/l-upperleg-muscle'], 'calf.muscle': ['armslegs/l-lowerleg-muscle'], 'wrist.width': ['measure/measure-wrist-circ'], 'ankle.width': ['measure/measure-ankle-circ'], 'fingers.spread': ['armslegs/l-hand-fingers-distance'],
  'bust.size': ['measure/measure-bust-circ'], 'face.fat': ['head/head-fat'], 'face.age': ['head/head-age'], 'chin.double': ['neck/neck-double'],
};
// words that are whole sliders of the source: "nose.hump" -> nose/nose-hump-decr|incr and so on; built from the list itself
export function sliderNames(targets) { const m = {}; for (const t of targets) { let k = t.replace(/\/(l|r)-/, '/'); const p = k.match(/^(.*?)-(decr|incr|down|up|in|out|backward|forward|concave|convex|compress|uncompress)$/); const b = p ? p[1] : k; const neg = p && ['decr', 'down', 'in', 'backward', 'concave', 'uncompress'].includes(p[2]); (m[b] = m[b] || { neg: [], pos: [] })[neg ? 'neg' : 'pos'].push(t); } return m; }
export class Shaper {
  constructor(base) { this.b = base; this.names = base.targets; this.id = new Map(base.targets.map((n, i) => [n, i])); this.sl = sliderNames(base.targets); this.nall = base.nall; }
  addTarget(out, name, w) { const i = typeof name === 'number' ? name : this.id.get(name); if (i === undefined) throw Error('no slider ' + name); if (!w) return; const { A } = this.b, a = A.tOff[i], b = A.tOff[i + 1], k = w * A.tScale[i], I = A.tIdx, V = A.tVal; for (let j = a; j < b; j++) { const v = I[j] * 3, q = j * 3; out[v] += V[q] * k; out[v + 1] += V[q + 1] * k; out[v + 2] += V[q + 2] * k; } }
  slider(out, key, v, list) { if (!v) return; let k = key, s = v; if (WORDS[key]) { k = WORDS[key][0].replace(/\/(l|r)-/, '/'); s = v * (WORDS[key][1] || 1); } else k = key.includes('/') ? key : (() => { const [a, b] = key.split('.'); for (const c of [`${a}/${a}-${b}`, `${a}/${b}`]) if (this.sl[c]) return c; return key; })();
    const e = this.sl[k]; if (!e) throw Error(`no slider "${key}". Near: ` + Object.keys(this.sl).filter(n => n.includes(key.split('.')[0])).slice(0, 40).join(', ')); for (const t of s < 0 ? e.neg : e.pos) if (!list || list.test(t)) this.addTarget(out, t, Math.abs(s)); }
  sliders(s) {   // everything that is a sum of offsets
    const out = new Float32Array(this.b.A.base), w = macroWeights(s);
    this.names.forEach((n, i) => { const f = n.split('/'); if (f[0] !== 'macrodetails' && f[0] !== 'breast') return; const parts = f[f.length - 1].split('-'); if (f[0] === 'breast' && !/female/.test(n)) return; let k = 1; for (const p of parts) { if (p === 'universal') continue; if (w[p] === undefined) { k = 0; break; } k *= w[p]; } if (k > 1e-5) this.addTarget(out, i, k); });
    for (const [k, v] of Object.entries(s.sliders || {})) this.slider(out, k, v); for (const [k, v] of Object.entries(s.raw || {})) this.addTarget(out, k, v); for (const [k, v] of Object.entries(s.left || {})) this.slider(out, k, v, /\/l-|-l$/); for (const [k, v] of Object.entries(s.right || {})) this.slider(out, k, v, /\/r-|-r$/); return out;
  }
}
