# Acting and films

A person gets a list of actions in time. Steps, balance, breathing, blinking, eyes before head and small delays come by themselves. The same list works on any body.
Any moment can be computed from its time alone, so frames may be drawn in any order.

## The script

```js
{ who: 'nina', script: { at: [x, z], face: degrees, seed: 3, mood: { smile: .2 }, do: [ { t: 0, do: 'walk', to: [0, 1] }, ... ] } }
```

Metres and seconds. y is up, the camera usually stands at +z; `face: 0` looks to +z, positive turns to the person's left.
A place is `[x, y, z]`, a name from the act's `stage`, or a function of time.

| `do` | Takes |
|---|---|
| `walk` | `to` ([x, z] or the name of a seat), `speed` m/s, `face` at the end, `curve`, `beat`, `first` (l or r) |
| `turn` | `to` degrees, `beat` |
| `steps` | `list` of `[foot, sideways, forward, turn, seconds, {lift}]` |
| `sit`, `stand` | `on` (a seat), `dur` |
| `look` | `at`, `head` 0..1, `chest` 0..1, `for`, `quick` |
| `say` | `id` of a voice line, `k` strength |
| `face` | `set: {word: strength}`, `for`, `in`, `out` |
| `laugh`, `flinch` | `for`, `k`, and `from` for flinch |
| `bend` | `set: {flex, side, turn, crouch}`, `for`, `in`, `out` |
| `reach` `pick` `point` `touch` `hold` | `hand` l/r, `at`, `for`, `in`, `out`, `palm` and `fing` (directions), `grip`, `lift`, `elbow` |
| `wave`, `gesture` | `kind`, `hand` (l, r, lr), `for`, `k`, `rate` |
| `pose` | `set: {'spine_03.flexion': 8, ...}` in degrees, `for`, `in`, `out` |

A word an action does not know is an error, never passed over.

- **Gestures**: `wave open_palm both_open small big chest belly mouth cheeks chop hands_up balance swat hair think hips`
- **Hands**: `relaxed open flat rest fist point grip pinch hug spread cup`
- **Face**: `smile grin frown sad pucker funnel press lips_wide upper lower sneer squint wide brow_up brow_in brow_out brow_down nostril platysma`, 0..1; `jaw` in degrees (4 a little open, 10 wide)
- **Angles** for `pose`: a joint and a direction, such as `forearm_l.flexion`, `neck_01.rotation`, `thigh_r.abduction`. What a body cannot do is brought back to its limit.

## The film file

`films/NAME.js` exports `film({voices})` and returns `{ fps, music, acts, shots }`. Copy `films/hello.js`.

- **act**: `set` (`rooftop room garden tiles together`), `stage` (named places), `people`, and if wanted `wind(p, t)`, `ground` (`wood tile stone grass`), `air`, `bee`, `move` (things that move), `sound: [{t, id|fx, gain, pan}]`.
- **shot**: `id`, `act`, `from`, `to`, `cam: t => ({eye, at, fov})`, and if wanted `lens` (blur of what is out of focus), `shutter` (.5; less for fast moves), `rate` (slow motion), `hand` (camera shake), `wipe` (what to dissolve).
- **wipe**: `{ skin: [nx, ny, nz, w], meat: [...], soft }` is a sheet through space; what lies behind it dissolves, skin and clothes first, then muscles, down to the bone.
- **new place**: a function in `src/scenes.js` that returns `items` and `look` (sun, sky light, film). Copy `room`.

## Voices

`lines.json`: `{"hello": {"text": "Oh, hello!", "voice": "af_heart", "speed": 1.0}}`, then `python voice.py lines.json films/NAME` (needs `onnxruntime`; the model is fetched once, free, Apache 2.0).
It writes the sound and the time of every sound in the word; the mouth follows those.

## Commands

| | |
|---|---|
| `python film.py NAME --preview` | small and rough |
| `python film.py NAME` | 1280x720, 8 slices for each frame |
| `--only SHOT` `--size 1920x1080` `--slices 12` `--jobs 4` `--fresh` `--sound-only` | |

More slices: softer shadows and smoother hair and movement, in proportion slower.
