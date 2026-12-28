"""Step 2 of the base build: bones, muscles, skin and joints of human-muscle-rig as plain arrays. Runs inside that project after its own
stages `fetch` and `geometry`:   cd human-muscle-rig && uv run --no-dev python THIS OUT.npz     (its data: CC BY 4.0, see NOTICE.md)"""
import json, sys
import numpy as np
sys.path.insert(0, '.')
from pipeline import cover, model
m = model.build(print); c = cover.build(print); s = m.skeleton; out = {}; cells = {}
for i in m.instances + c.instances: cells[i.cell] = (i.id, i.structure.id, i.structure.layer, i.side)
names, layers = [], []
for name, l in {**m.layers, **c.layers}.items():
    ids = np.zeros(len(l.V), np.int32)
    for k in np.unique(l.cell):
        if int(k) not in cells: print('no structure for cell', k, name); continue
        ident = cells[int(k)][0]
        if ident not in names: names.append(ident); layers.append(name)
        ids[l.cell == k] = names.index(ident)
    for key, a in {'V': l.V, 'F': l.F, 'J': l.joints, 'W': l.weights, 'S': ids}.items(): out[f'{key}_{name}'] = a
    print(name, len(l.V), len(l.F))
eases = {}
for j, list_ in s.eases.items():
    for k, e in enumerate(list_): eases[int(e)] = [int(j), (k + 1) / (len(list_) + 1)]
meta = dict(names=list(s.names), parents=[int(p) for p in s.parents], axes={j: {d: [float(x) for x in a] for d, a in ax.items()} for j, ax in s.axes.items()}, chains={k: list(v) for k, v in s.chains.items()}, eases=eases,
            follows={int(k): [int(v[0]), [float(x) for x in v[1]]] for k, v in s.follows.items()}, keeps={int(k): int(v) for k, v in s.keeps.items()}, mirror=[int(x) for x in s.mirror], drivers=s.config.get('drivers'), driven=list(s.driven), structures=names, layers=layers)
np.savez_compressed(sys.argv[1], P=s.positions, meta=json.dumps(meta), **out)
print(len(names), 'structures', len(s.names), 'joints')
