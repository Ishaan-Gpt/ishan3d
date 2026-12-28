// "Inside": the trip over the crate again, slowly, while clothes and skin and then the muscles dissolve; then all four laugh with everything showing. One rig, no second model.
import { film as bee } from './bee.js'; import { move } from '../src/play.js'; import { smoother, smooth, mix } from '../src/mathx.js';
const ON = [0, 0, 0, 9], OFF = [0, 0, 0, -9];
export const voicesOf = 'bee';
export function film(ctx) {
  const f = bee(ctx), up = y => [0, 1, 0, -y], level = (t, a, b, y0, y1) => up(mix(y0, y1, smoother((t - a) / (b - a))));   // everything above the level stays
  const S = f.shots, at = (id, t) => { let q = 0; for (const s of S) { if (s.id === id) return q + t - s.from; q += s.to - s.from; } };
  // slow: from the first step back, over the crate, to standing again.  skin goes from the feet up while he backs away; muscles go in mid-stumble; all comes back at the end
  const wipe = t => ({ soft: .09, skin: t < 6.55 ? level(t, 2.95, 3.95, -.12, 2.05) : level(t, 6.75, 7.55, 2.05, -.12), meat: t < 5.6 ? level(t, 4.35, 5.05, -.12, 2.05) : level(t, 5.75, 6.55, 2.05, -.12) });
  // the four together: a sheet of light passes from the left; behind it muscles, and behind those the bones
  const side = (t, a, b) => [1, 0, 0, -mix(-2.2, 2.2, smooth(a, b, t))];
  return { ...f, soundOf: [{ film: 'bee', at: at('bath2', 2.9) }, { film: 'bee', at: at('all3', 5.75) }], shots: [
    { id: 'slow', act: 'bath', from: 2.9, to: 7.6, rate: .47, wipe, cam: t => move(t, [[2.9, [.14, 1.02, 4.25], [.56, .92, 0], 27], [4.1, [.48, .98, 4.15], [.86, .91, 0], 27], [5.2, [1.05, .98, 4.05], [1.40, .91, 0], 27], [7.6, [1.30, 1.02, 3.95], [1.50, .92, 0], 27]]) },
    { id: 'four', act: 'all', from: 5.75, to: 9.15, rate: 1, wipe: t => ({ soft: .10, skin: side(t, 5.95, 7.35), meat: side(t, 7.0, 8.6) }), cam: S.find(s => s.id === 'all3').cam }] }; }
