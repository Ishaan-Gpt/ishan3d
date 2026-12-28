// Turns the clothes and hair of a settings file into pieces on a figure.
import { Hair } from './hair.js'; import { Brows, Lashes, MouthLine } from './brows.js'; import { Shell, collar } from './cloth.js'; import { shoes, dungarees, scarf, coat, Hoops } from './garments.js';
export const KINDS = { shell: (f, g) => new Shell(f, g, g.name || 'shell'), collar: (f, g) => collar(f, g, g.name || 'collar'), shoes, dungarees, scarf, coat, hoops: (f, g) => new Hoops(f, g),
  trousers: (f, g) => new Shell(f, { even: 14, hug: .3, folds: 1.3, drape: 1.6, ease: 5, ...g, cover: { torso: [-.7, g.waist ?? .16], leg: g.leg ?? 1.9 }, loose: { torso: 8, leg: 22, ...(g.loose || {}) } }, g.name || 'trousers') };
const outer = { trousers: .007, dungarees: .004 };   // what is worn over another piece is drawn a little nearer, so nothing tucked in shows through
export function dress(f, p) {
  const worn = []; for (const g of p.clothes || []) { const k = KINDS[g.kind]; if (!k) throw Error('no kind of garment ' + g.kind + ': ' + Object.keys(KINDS).join(' ')); const x = k(f, g); for (const one of [].concat(x)) { if (one.item && outer[g.kind]) one.item.near = Math.max(one.item.near || 0, outer[g.kind]); worn.push(one); f.extra.push(one); } }
  // skin that is surely covered is not drawn, so nothing can poke through
  const hide = new Uint8Array(f.base.nv); let any = false; for (const g of worn) if (g.covers && !(g.g && g.g.sheer)) for (const v of g.covers()) { hide[v] = 1; any = true; } if (any) { const T = f.tri, n = T.length, s = f.sub, hf = new Uint8Array(s.n); for (let i = 0; i < s.n; i++) { let a = 1; for (let k = s.off[i]; k < s.off[i + 1]; k++) if (!hide[s.idx[k]]) { a = 0; break; } hf[i] = a; } const t = []; for (let i = 0; i < n; i += 3) if (!(hf[T[i]] && hf[T[i + 1]] && hf[T[i + 2]])) t.push(T[i], T[i + 1], T[i + 2]); f.R.reindex(f.skin, Uint32Array.from(t)); }
  if (p.hair) for (const h of [].concat(p.hair)) { const x = new Hair(f, h); f.hair = x; f.extra.push(x); }
  if (p.brows !== null) f.extra.push(new Brows(f, p.brows || {})); if (p.lashes !== null) f.extra.push(new Lashes(f, p.lashes || {})); if (p.mouth || p.look.kind === 'cel') f.extra.push(new MouthLine(f, { root: p.look.line, ...p.mouth }));
  return f; }
