"""Step 5: the inside, made light enough to draw.   python anatomy.py REF.npz FIT.npz OUT.hm.gz
Every structure is thinned on its own (so it keeps its name), stored where it lies in the fitted body, with the joints that carry it."""
import json, os, sys
import numpy as np, fast_simplification as fs
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packing import pack
r = np.load(sys.argv[1], allow_pickle=True); f = np.load(sys.argv[2], allow_pickle=True); m = json.loads(str(r['meta'])); st = m['structures']; X = f['X']
keep = {'bones': .5, 'muscles': .42, 'connective': .42, 'shell': .6}; SKIP = ('eyeball', 'pupil', 'iris', 'eyebrows', 'eye_front', 'eyelash', 'hair', 'nail', 'skin')
V, F, J, W, S, names, layer = [], [], [], [], [], [], []; n = 0
for li, (ln, k) in enumerate(keep.items()):
    P, T, jj, ww, ss = f['V_' + ln].astype(np.float32), r['F_' + ln], r['J_' + ln], r['W_' + ln], r['S_' + ln]
    for s in np.unique(ss):
        nm = st[s]
        if nm.startswith(SKIP): continue
        ids = np.nonzero(ss == s)[0]; loc = np.full(len(P), -1); loc[ids] = np.arange(len(ids)); t = loc[T[(ss[T] == s).all(1)]]
        if len(t) < 4: continue
        q = P[ids]
        if len(t) > 160: q2, t2 = fs.simplify(q, t.astype(np.int32), target_reduction=1 - max(k, 120 / len(t)))
        else: q2, t2 = q, t
        nn = cKDTree(q).query(q2)[1]; V.append(q2); F.append(t2 + n); J.append(jj[ids][nn]); W.append(ww[ids][nn]); S.append(np.full(len(q2), len(names))); names.append(nm); layer.append(li); n += len(q2)
V, F, J, W, S = np.concatenate(V), np.concatenate(F), np.concatenate(J), np.concatenate(W), np.concatenate(S); J = J[:, :4]; W = W[:, :4] / W[:, :4].sum(1, keepdims=True)
lo = V.min(0); hi = V.max(0); q = np.round((V - lo) / (hi - lo) * 65535).astype(np.uint16)
pack(sys.argv[3], {'names': names, 'layer': layer, 'layers': list(keep), 'lo': lo.tolist(), 'hi': hi.tolist(), 'n': len(V), 'jaw': [n for n in names if n.startswith(('mandible', 'lower_teeth', 'tongue'))], 'credit': 'Bones and muscles: adapted from human-muscle-rig (c) 2026 Robin Neubauer, CC BY 4.0, adapted from BodyParts3D (c) The Database Center for Life Science, CC BY 4.0.'},
     {'v': q, 'f': F.astype(np.uint32), 'j': J.astype(np.uint8), 'w': np.round(W * 255).astype(np.uint8), 's': S.astype(np.uint16)})
print(len(V), 'points', len(F), 'triangles', len(names), 'structures', round(os.path.getsize(sys.argv[3]) / 1e6, 2), 'MB')
