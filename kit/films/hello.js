// The short film to copy: one person comes in, sees us, waves and says hello with their hands. Change WHO to anybody in people/.
import { move } from '../src/play.js';
const WHO = 'maya';
export function film({ voices }) {
  const us = [.1, 1.5, 4];
  const room = { set: 'room', ground: 'wood', air: 'room', stage: { us }, people: [{ who: WHO, script: { at: [2.0, .9], face: -90, seed: 3, mood: { smile: .15 }, do: [
    { t: 0, do: 'walk', to: [.55, .7], face: 0, speed: 1.2 }, { t: 1.5, do: 'look', at: 'us' },
    { t: 2.3, do: 'gesture', kind: 'wave', hand: 'r', for: 1.7 }, { t: 2.2, do: 'face', set: { smile: .8, grin: .4, brow_up: .3 }, for: 2.6 },
    // { t: 2.4, do: 'say', id: 'hello' },     a line made with: python voice.py lines.json films/hello
    { t: 4.2, do: 'gesture', kind: 'both_open', for: 1.6 }] } }] };
  return { fps: 24, acts: { room }, shots: [{ id: 'one', act: 'room', from: 0, to: 6, cam: t => move(t, [[0, [.4, 1.15, 4.4], [.6, .95, 0], 28], [6, [.45, 1.25, 3.3], [.5, 1.15, 0], 28]]) }] };
}
