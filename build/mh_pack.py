"""Step 1 of the base build: MakeHuman's CC0 body, its helper parts, joint cubes and adult shape sliders, packed.
   python mh_pack.py MAKEHUMAN/makehuman/data OUT.npz      (only numpy)"""
import json, os, re, sys
import numpy as np
D, OUT = sys.argv[1], sys.argv[2]
V, UV, groups, cur = [], [], {}, None
for line in open(os.path.join(D, '3dobjs/base.obj')):
    p = line.split()
    if not p: continue
    if p[0] == 'v': V.append([float(x) for x in p[1:4]])
    elif p[0] == 'vt': UV.append([float(x) for x in p[1:3]])
    elif p[0] == 'g': cur = groups.setdefault(p[1], [])
    elif p[0] == 'f': cur.append([[int(a) - 1 for a in q.split('/')[:2]] for q in p[1:]])
V = np.array(V, np.float64); UV = np.array(UV, np.float64)
KEEP = ['body', 'helper-l-eye', 'helper-r-eye', 'helper-upper-teeth', 'helper-lower-teeth', 'helper-tongue', 'helper-l-eyelashes-1', 'helper-l-eyelashes-2',
        'helper-r-eyelashes-1', 'helper-r-eyelashes-2', 'helper-tights']
print({g: (len(f), len({c[0] for q in f for c in q})) for g, f in groups.items() if not g.startswith('joint')})
new = -np.ones(len(V), int); order = []; parts = {}; faces = {}; uvs = {}
for g in KEEP:
    ids = sorted({c[0] for q in groups[g] for c in q if new[c[0]] < 0}); start = len(order)
    for i in ids: new[i] = len(order); order.append(i)
    parts[g] = (start, len(order)); f = np.array([[c[0] for c in (q if len(q) == 4 else q + [q[2]])] for q in groups[g]])
    faces[g] = new[f]; uvs[g] = np.array([[c[1] for c in (q if len(q) == 4 else q + [q[2]])] for q in groups[g]])
cubes = {g[6:]: sorted({c[0] for q in f for c in q}) for g, f in groups.items() if g.startswith('joint-')}
names = sorted(cubes); order = np.array(order); nv = len(order)
def full(delta_idx, delta):                       # kept vertices, then joint means
    a = np.zeros((len(V), 3)); a[delta_idx] = delta
    return np.vstack([a[order], [a[cubes[n]].mean(0) for n in names]])
base = np.vstack([V[order], [V[cubes[n]].mean(0) for n in names]])
def read(path):
    i, d = [], []
    for l in open(path):
        if l[0] in '#\n' or not l.strip(): continue
        p = l.split(); i.append(int(p[0])); d.append([float(x) for x in p[1:4]])
    return full(np.array(i, int), np.array(d).reshape(-1, 3)) if i else None
T, drop = {}, re.compile(r'(child|baby|genital|penis|images)')
for root, _, fs in os.walk(os.path.join(D, 'targets')):
    for f in sorted(fs):
        rel = os.path.relpath(os.path.join(root, f), os.path.join(D, 'targets')).replace('\\', '/')[:-7]
        if not f.endswith('.target') or drop.search(rel): continue
        if rel.startswith('macrodetails/') and '-old-' in rel and ('height/' in rel or 'proportions/' in rel) and 'averagemuscle-averageweight' not in rel: continue
        if rel.startswith('breast/') and '-old-' in rel and 'averagemuscle-averageweight' not in rel: continue
        t = read(os.path.join(root, f))
        if t is not None and np.abs(t).max() > 1e-4: T[rel] = t
print(len(T), 'targets', nv, 'vertices', len(names), 'joint cubes', parts)
W = json.load(open(os.path.join(D, 'rigs/default_weights.mhw')))['weights']; back = {o: n for n, o in enumerate(order)}
w = {b: np.array([[back[i], v] for i, v in l if i in back]) for b, l in W.items()}
sk = json.load(open(os.path.join(D, 'rigs/default.mhskel')))
np.savez_compressed(OUT, base=base * .1, nv=nv, uv=UV, targets=json.dumps(list(T)), T=np.stack(list(T.values())).astype(np.float32) * .1, parts=json.dumps(parts), joints=json.dumps(names),
    skel=json.dumps(sk['bones']), skj=json.dumps(sk['joints']), wn=json.dumps(list(w)), order=order, **{'w_%d' % i: a for i, a in enumerate(w.values())},
    **{'f_' + g: a for g, a in faces.items()}, **{'t_' + g: a for g, a in uvs.items()})
