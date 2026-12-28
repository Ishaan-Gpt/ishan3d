"""Everything about one person on one sheet: eight sides, faces from four sides, hands, and the bones and muscles underneath.
  python sheet.py maya            out/maya_sheet.jpg
  python sheet.py maya --quick    one picture, standing"""
import argparse, concurrent.futures as cf, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from page import Page
HERE = os.path.dirname(os.path.abspath(__file__))
LIGHT = {'key': {'dir': [-.62, .62, .62], 'col': [3.6, 3.35, 3.0], 'size': .12}, 'rim': {'dir': [.62, .5, -.72], 'col': [2.0, 1.9, 1.75], 'size': .2}, 'amb': [[.46, .46, .47], [.36, .36, .37], [.60, .60, .61], [.24, .23, .22], [.44, .43, .42], [.40, .40, .41]], 'ao': 1.2, 'line': {'width': 1.1, 'depth': 1, 'crease': .35, 'strength': .95}, 'bounds': {'c': [0, .95, 0], 'r': 1.5}, 'film': {'grain': .004, 'vig': .12, 'bloom': .05, 'exp': .96}}
FACES = [('at rest', {}), ('laughing', {'smile': 1, 'grin': .75, 'jaw': 9, 'squint': .5}), ('startled', {'wide': .9, 'brow_up': .95, 'jaw': 8, 'funnel': .3}), ('cross', {'brow_down': .95, 'brow_in': .35, 'press': .55, 'frown': .75, 'squint': .3})]
ON, OFF = [0, 0, 0, 9], [0, 0, 0, -9]
def part(L):
    out = []
    with Page(quiet=True) as p:
        for i, q in L: p.run('stage', 'still', q); out.append((i, p.shot(.95)))
    return out
def main():
    a = argparse.ArgumentParser(); a.add_argument('name'); a.add_argument('--quick', action='store_true'); a.add_argument('--slices', type=int, default=8); a.add_argument('--jobs', type=int, default=0); a.add_argument('--out'); o = a.parse_args(); from PIL import Image
    per = json.load(open(os.path.join(HERE, 'people', o.name + '.json'), encoding='utf8')); per.pop('clothRoom', None); H = per['body'].get('height_cm', 170) / 100; cel = per['look'].get('kind') == 'cel'; Q = []; N = o.slices
    big = per['body'].get('sizes', {}).get('head', 1); face = lambda f: {**per, 'script': {'at': [0, 0], 'face': 0, 'seed': 3, 'do': [{'t': -3, 'do': 'face', 'set': f, 'for': 12}]} if f else {'at': [0, 0], 'face': 0, 'seed': 3, 'do': []}, 't': 1.13}; import math
    def add(x, y, w, h, q): Q.append(((x, y), {'w': w, 'h': h, 'N': N, 'scene': LIGHT, 'bounds': LIGHT['bounds'], **q}))
    turn = lambda d, y, r: {'eye': [math.sin(math.radians(d)) * r, y, math.cos(math.radians(d)) * r]}
    if o.quick: add(0, 0, 720, 1080, {'who': [face({'smile': .3})], 'cam': {**turn(18, H * .56, H * 3.0), 'at': [0, H * .50, 0], 'fov': 22}}); W, HH = 720, 1080
    else:
        W = 1920
        for i in range(8): add(i * 240, 0, 240, 540, {'who': [face({})], 'cam': {**turn(i * 45, H * .60, H * 3.1), 'at': [0, H * .50, 0], 'fov': 20.5}})
        for r, (_, f) in enumerate(FACES):
            for c, d in enumerate((0, 35, 90, -140)):
                if d == -140 and r not in (0, 1): continue
                x = (r * 4 + c) if r < 2 else 8 + (r - 2) * 3 + c; x, y = x % 8, r // 2
                if r >= 2: x = (r - 2) * 3 + c
                add(x * 240, 540 + y * 280, 240, 280, {'who': [face(f)], 'cam': {'on': 'head', 'shift': [0, .055 * H / 1.7, .0], 'off': [math.sin(math.radians(d)) * 1.55 * H / 1.7, .03, math.cos(math.radians(d)) * 1.55 * H / 1.7], 'fov': 13.5 * big ** .75}})
        g = {**per, 'script': {'at': [0, 0], 'face': 0, 'seed': 3, 'do': [{'t': -2, 'do': 'gesture', 'kind': 'hands_up', 'for': 9}]}, 't': 1.2}
        for k, s in enumerate(('_r', '_l')): add(1440 + k * 240, 820, 240, 280, {'who': [g], 'cam': {'on': 'middle_01' + s, 'off': [(-.10, .14)[k], .02, .85 * (1 if k == 0 else .9)], 'fov': 16}})
        wave = {**per, 'script': {'at': [0, 0], 'face': 0, 'seed': 3, 'do': [{'t': -1, 'do': 'gesture', 'kind': 'wave', 'for': 6}, {'t': -1, 'do': 'gesture', 'kind': 'hips', 'hand': 'l', 'for': 6}]}, 't': 1.2}
        for k, w in enumerate((None, {'skin': [1, 0, 0, .02], 'meat': ON, 'soft': .02}, {'skin': OFF, 'meat': ON, 'soft': .02}, {'skin': OFF, 'meat': [1, 0, 0, .02], 'soft': .02}, {'skin': OFF, 'meat': OFF, 'soft': .02})): add(k * 384, 1100, 384, 620, {'who': [{**wave, 'wipe': w}], 'cam': {'eye': [H * .4, H * .60, H * 2.95], 'at': [0, H * .53, 0], 'fov': 22.5}})
        HH = 1720
    J = o.jobs or (2 if os.name == 'nt' else min(4, os.cpu_count() or 2)); L = sorted(enumerate(q for _, q in Q), key=lambda e: json.dumps({**e[1]['who'][0], 'wipe': 0})); n = max(1, -(-len(L) // J)); img = Image.new('RGB', (W, HH), (200, 201, 203))
    with cf.ProcessPoolExecutor(J) as ex:
        for res in ex.map(part, [L[k:k + n] for k in range(0, len(L), n)]):
            for i, b in res: img.paste(Image.open(io.BytesIO(b)), Q[i][0])
    out = o.out or os.path.join(HERE, 'out', o.name + ('_quick' if o.quick else '_sheet') + '.jpg'); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); img.save(out, quality=92); print(out)
if __name__ == '__main__': main()
