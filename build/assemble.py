"""Step 4 of the base build: one file with everything the kit needs.   python assemble.py MH.npz REF.npz FIT.npz LIMITS.yaml OUT.hm.gz ANATOMY.hm.gz
Skin weights from the reference's volumetric field, joints measured from the skin round them (so they follow every slider), muscles as lines with a map of
which skin lies over them, bone points where the skin is held, masks for colour. Everything is made for the right side and mirrored."""
import json, os, sys
import numpy as np, yaml
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from packing import pack
from refrig import Ref, qrot, qmat
MH, REF, FIT, LIM, OUT, ANA = sys.argv[1:7]
z = np.load(MH, allow_pickle=True); r = np.load(REF, allow_pickle=True); f = np.load(FIT, allow_pickle=True); ref = Ref(r); nv = int(z['nv']); T = z['T']; tn = json.loads(str(z['targets'])); parts = json.loads(str(z['parts'])); cubes = json.loads(str(z['joints'])); X = f['X']; B = z['base']; nb = parts['body'][1]
V = X[:nv]; Fq = z['f_body']; tri = np.concatenate([Fq[:, [0, 1, 2]], Fq[:, [0, 2, 3]]]); tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]; nall = len(X)
def vn(V, F): n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); o = np.zeros_like(V); [np.add.at(o, F[:, k], n) for k in range(3)]; return o / (np.linalg.norm(o, axis=1)[:, None] + 1e-20)
N = vn(V, tri); mirV = cKDTree(B[:nb] * [1, 1, 1]).query(B[:nb] * [-1, 1, 1]); assert np.percentile(mirV[0], 99) < 2e-3; mirV = mirV[1]
e = np.concatenate([Fq[:, [a, (a + 1) % 4]] for a in range(4)]); e = e[e[:, 0] != e[:, 1]]; A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr(); A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel(); Avg = csr_matrix(A.multiply(1 / np.maximum(deg, 1)[:, None]))
def even(x, n, k=.5, keep=None):
    for _ in range(n):
        y = Avg @ x; y = np.where((deg > 0)[:, None] if x.ndim > 1 else deg > 0, y, x); x2 = x * (1 - k) + y * k; x = x2 if keep is None else np.where(keep[:, None] if x.ndim > 1 else keep, x, x2)
    return x
C = {n: X[nv + i] for i, n in enumerate(cubes)}; eyeD = np.linalg.norm(C['l-eye'] - C['r-eye'])
# ---- joints: the reference's, plus eyes, jaw and single toes
names = list(ref.names); par = list(ref.par); J = [p for p in f['joints']]; axes = {ref.names[j]: [(d, list(a)) for d, a in ax] for j, ax in ref.ax.items()}; ease = {ref.names[k]: [ref.names[a], s] for k, (a, s) in ref.ease.items()}; keeps = {ref.names[k]: ref.names[v] for k, v in ref.keeps.items()}
palm = {'_r': f['palm'][0], '_l': f['palm'][1]}
mir = np.array([1., -1, -1])
for fi in ('index', 'middle', 'ring', 'little'): axes[fi + '_01_r'].insert(0, ('spread', list(palm['_r']))); axes[fi + '_01_l'].insert(0, ('spread', list(palm['_r'] * mir)))
st = ref.m['structures']
def verts(sid): return np.concatenate([f['V_' + n][r['S_' + n] == st.index(sid)] for n in ('bones', 'muscles', 'connective', 'shell') if (r['S_' + n] == st.index(sid)).any()])
man = verts('mandible'); up = man[man[:, 1] > np.percentile(man[:, 1], 97)]; back = up[up[:, 2] < np.median(up[:, 2])]; cond = np.array([0, back[:, 1].mean(), back[:, 2].mean()])
def addj(n, p, at, ax): names.append(n); par.append(names.index(p)); J.append(np.asarray(at, float)); axes[n] = ax
addj('jaw', 'head', cond, [('open', [1., 0, 0]), ('side', [0, 1., 0])])
for s in ('_r', '_l'):
    sg = 1 if s == '_l' else -1; q = lambda n: C[('l-' if s == '_l' else 'r-') + n]; addj('eye' + s, 'head', X[slice(*parts['helper-%s-eye' % s[1]])].mean(0), [('turn', [0, 1., 0]), ('lift', [-1., 0, 0])])
    for k in range(1, 6): addj(f'toe_{k}{s}', 'toes' + s, q(f'toe-{k}-1') if k == 1 else q(f'toe-{k}-2'), [('extension', dict(axes['toes' + s])['extension']), ('spread', [0, 1. * sg, 0])])
J = np.array(J); I = {n: i for i, n in enumerate(names)}; nj = len(names)
mirJ = np.array([I[n[:-2] + {'_r': '_l', '_l': '_r'}[n[-2:]]] if n[-2:] in ('_r', '_l') else i for i, n in enumerate(names)]); J = (J + J[mirJ] * [-1, 1, 1]) / 2
child = {}
for i, p in enumerate(par):
    if p >= 0 and names[i] not in ease and names[i] not in keeps and names[p] not in child and names[i] not in ('jaw', 'eye_r', 'eye_l'): child[names[p]] = i
for s in ('_r', '_l'): child['hand' + s] = I['middle_01' + s]; child['spine_05'] = I['neck_01']
L = yaml.safe_load(open(LIM, encoding='utf8')); lims = {}
chains = {k: list(v) for k, v in ref.m['chains'].items()}
def targets(k): return chains.get(k) or ([k] if k in I else [k + '_r', k + '_l'])
for key, dofs in sorted(L['limits'].items(), key=lambda kv: kv[0] not in chains):
    for n in targets(key):
        for d, v in dofs.items(): lims.setdefault(n, {})[d] = [*v['limit'], *v.get('easy', v['limit'])]
for s in ('_r', '_l'):
    for fi in ('index', 'middle', 'ring', 'little'): lims[fi + '_01' + s]['spread'] = [-22, 22, -12, 12]
    lims['eye' + s] = {'turn': [-42, 42, -30, 30], 'lift': [-32, 28, -22, 20]}
    for k in range(1, 6): lims[f'toe_{k}{s}'] = {'extension': [-40, 60, -20, 30], 'spread': [-12, 12, -6, 6]}
lims['jaw'] = {'open': [0, 32, 0, 20], 'side': [-7, 7, -4, 4]}
rules = [{'name': k, **v} for k, v in L['together'].items()]
at = None
follow = []
for k, (l, w) in ref.fol.items(): follow.append({'joint': names[k], 'of': names[l], 'point': 'acromion' + names[k][-2:]})
def flip(n):
    if n not in child: return 1
    b = ref.P[I[names[child[n]]]] - ref.P[I[n]] if child[n] < ref.n and I[n] < ref.n else None; return b
spec = []
for i, n in enumerate(names):
    dof = []; fl = 1
    for d, a in axes.get(n, []):
        a = np.array(a, float); b = flip(n)
        if isinstance(b, np.ndarray) and np.linalg.norm(b) > 1e-6 and abs(a @ b / np.linalg.norm(b)) > 1 - 1e-4: fl = 1 if a @ b > 0 else -1; dof.append([d, 'bone'])
        else: dof.append([d, [round(float(x), 5) for x in a]])
    o = {'name': n, 'parent': par[i], 'dof': dof}
    if n in child: o['child'] = int(child[n])
    if fl < 0: o['flip'] = -1
    if n in ease: o['ease'] = [I[ease[n][0]], ease[n][1]]
    if n in keeps: o['keeps'] = I[keeps[n]]
    if n in lims: o['limits'] = lims[n]
    spec.append(o)
ang = json.loads(str(f['ang'])); rest = {}
# standing at ease is how the new skin stands, so its trunk starts from nothing; what the fit bent there goes into the hips and shoulders, which hang straight
_a = lambda n, d: np.array(dict(axes[n])[d]); _p = ang.pop('pelvis.flexion', 0); _b = sum(ang.pop(f'spine_0{k}.flexion', 0) for k in range(1, 6)); [ang.pop(k, 0) for k in ('neck_01.flexion', 'neck_02.flexion', 'head.flexion', 'shoulder_r.elevation', 'shoulder_l.elevation')]
for s in ('_r', '_l'): ang[f'thigh{s}.flexion'] += _p * np.sign(_a('pelvis', 'flexion') @ _a('thigh' + s, 'flexion')); ang[f'upper_arm{s}.flexion'] += (_p + _b) * np.sign(_a('pelvis', 'flexion') @ _a('upper_arm' + s, 'flexion'))
print('hips and shoulders start at', {k: round(v, 1) for k, v in ang.items() if k in ('thigh_r.flexion', 'upper_arm_r.flexion')})
for k, v in ang.items(): j, d = k.rsplit('.', 1); rest.setdefault(j, {})[d] = round(float(v), 3)
R = ref.m['drivers']['shoulder_rhythm']; rig = {'joints': spec, 'chains': chains, 'rest': rest, 'follow': follow, 'rhythm': {'from': R['from'], 'share': R['share'], 'limit': R['limit'], 'split': R['split']}, 'rules': rules}
# ---- joints follow the skin round them: rays from the joint meet the skin; weights nearest to 1/distance that give exactly its place
body_t = V[tri]
def hits(p, D):   # first skin met from p along every direction D
    a = body_t[:, 0]; e1 = body_t[:, 1] - a; e2 = body_t[:, 2] - a; out = []
    for d in D:
        h = np.cross(d, e2); det = (e1 * h).sum(1); ok = np.abs(det) > 1e-14; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = p - a; u = (s * h).sum(1) * inv; q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv; g = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-5); out.append((None, 9.) if not g.any() else (np.nonzero(g)[0][t[g].argmin()], t[g].min()))
    return out
g = (1 + 5 ** .5) / 2; k = np.arange(40) + .5; ph = np.arccos(1 - 2 * k / 40); th = 2 * np.pi * k / g; DIR = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]
jO, jI, jW = [0], [], []; cache = {}
def regress(p, fixed=None):
    if fixed is not None: ids = np.asarray(fixed); w0 = np.ones(len(ids))
    else:
        h = hits(p, DIR); t = np.array([x[1] for x in h]); m = np.median(t); near = [x for x in h if x[0] is not None and x[1] < 2.2 * m]; w = {}
        for q, tt in near:
            for v in tri[q]: w[v] = w.get(v, 0) + 1 / max(tt, 1e-3)
        ids = np.array(list(w)); w0 = np.array(list(w.values()))
    w0 = w0 / w0.sum(); G = np.c_[np.ones(len(ids)), (V[ids] - p) / .1]; b = np.array([1, 0, 0, 0.]); D = w0 + 1e-3 / len(ids); M = G.T @ (D[:, None] * G); lam = np.linalg.lstsq(M, b - G.T @ w0, rcond=None)[0]; w = w0 + D * (G @ lam); return ids, w
for i, n in enumerate(names):
    if n in ease: a, b = jO[I[ease[n][0]]], jO[I[ease[n][0]] + 1]; ids, w = np.concatenate(jI)[a:b], np.concatenate(jW)[a:b]
    elif n.startswith('eye'): ids, w = regress(J[i], range(*parts['helper-%s-eye' % n[-1]]))
    elif n == 'root': ids, w = regress(J[I['pelvis']]); 
    else: ids, w = regress(J[i])
    jI.append(ids); jW.append(w); jO.append(jO[-1] + len(ids))
J[0] = J[I['pelvis']] * 1.; J[0] = (jW[0][:, None] * V[jI[0]]).sum(0)
for i in range(nj): J[i] = (jW[i][:, None] * V[jI[i]]).sum(0)
print('joints', nj, 'skin points a joint', np.mean([len(x) for x in jI]).round(1), 'largest weight', max(np.abs(w).max() for w in jW).round(2))
# ---- skin weights: from the nearest place of the fitted reference skin, then evened out over the new one
RS, RF, RJ, RW = f['V_skin'], r['F_skin'], r['J_skin'], r['W_skin']; RN = vn(RS, RF); Mout = f['Mout'][:nb]
W = np.zeros((nv, nj)); tr = cKDTree(np.c_[RS, RN * .03]); dq, kq = tr.query(np.c_[V[:nb], N[:nb] * .03], k=4)
for a in range(4):
    w = 1 / (dq[:, a] + 1e-3)
    for c in range(RJ.shape[1]): np.add.at(W, (np.arange(nb), RJ[kq[:, a], c].astype(int)), w * RW[kq[:, a], c])
W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
H = I['head']; inside = ~Mout; headish = V[:nb, 1] > C['jaw'][1] - .02
W[:nb][inside & headish] = 0; W[:nb][inside & headish, H] = 1; W[nb:] = 0; W[nb:, H] = 1
def symm(W): Wb = W[:nb]; Wm = Wb[mirV][:, mirJ]; W = W.copy(); W[:nb] = (Wb + Wm) / 2; return W
W = symm(W); W = even(W, 3, .5)
# single toes and fingers: beyond the reference's one toe joint each toe has its own; between fingers no weight may leak
for s in ('_r', '_l'):
    tj = I['toes' + s]; P0 = np.array([C[('l-' if s == '_l' else 'r-') + f'toe-{k}-1'] for k in range(1, 6)]); P1 = np.array([C[('l-' if s == '_l' else 'r-') + (f'toe-{k}-3' if k == 1 else f'toe-{k}-4')] for k in range(1, 6)]); side = (V[:, 0] > 0) == (s == '_l'); g = np.nonzero(side & (W[:, tj] > .3) & (np.arange(nv) < nb))[0]
    q = V[g]; dd = []; tt = []
    for k in range(5): ax = P1[k] - P0[k]; t = np.clip(((q - P0[k]) @ ax) / (ax @ ax), 0, 1); dd.append(np.linalg.norm(q - P0[k] - t[:, None] * ax, axis=1)); tt.append(((q - P0[k]) @ ax) / (ax @ ax))
    dd = np.array(dd); best = dd.argmin(0); t = np.array(tt)[best, np.arange(len(g))]; w = np.clip((t - .15) / .45, 0, 1); w = w * w * (3 - 2 * w) * W[g, tj]
    W[g, tj] -= w; W[g, [I[f'toe_{k + 1}{s}'] for k in best]] += w
W = even(W, 1, .3); W = symm(W)
K = 6; o = np.argsort(-W, axis=1)[:, :K]; wv = np.take_along_axis(W, o, 1); wv[wv < .004] = 0; wv /= wv.sum(1, keepdims=True); print('weights: influences', (wv > 0).sum(1).mean().round(2), 'lost by keeping six', (1 - np.sort(W, axis=1)[:, -K:].sum(1)).max().round(4))
# ---- where fine form is put back: trunk and limbs fully, hands and feet partly, head and ears not
Wn = lambda *ns: W[:, [I[n] for n in names if n.startswith(ns)]].sum(1); mush = np.clip(1.15 - 1.3 * W[:, H] - 1.0 * Wn('index', 'middle', 'ring', 'little', 'thumb') - 1.0 * Wn('toe'), 0, 1); mush[nb:] = 0; fing = np.clip(Wn('index', 'middle', 'ring', 'little', 'thumb') * 1.0, 0, 1); mush = np.maximum(mush, .42 * fing); mush = even(mush, 3); mush[~np.r_[Mout, np.zeros(nv - nb, bool)]] *= 0
# ---- muscles: a line of 8 points along each one's fibres, and the skin that lies over it
MS, MV, MF, MJ, MW = r['S_muscles'], f['V_muscles'], r['F_muscles'], r['J_muscles'], r['W_muscles']; skip = ('tongue', 'orbicularis', 'zygom', 'levator_lab', 'levator_ang', 'nasalis', 'frontalis', 'occip', 'corrug', 'procerus', 'depressor', 'mentalis', 'risorius', 'buccinator', 'auricular', 'extraocular', 'suprahyoid', 'pterygoid', 'intercostals', 'deep_spinal', 'pelvic_floor', 'temporalis', 'transversus', 'interossei', 'lumbricals')
mus = [n for n in st if (MS == st.index(n)).any() and not n.startswith(skip)]; mn = 8; nodes, nw, thick, mv, mkeep = [], [], [], [], []
from scipy.sparse.csgraph import connected_components
for n in mus:
    ids = np.nonzero(MS == st.index(n))[0]; loc = -np.ones(len(MV), int); loc[ids] = np.arange(len(ids)); q = MV[ids]; fc = loc[MF[(MS[MF[:, 0]] == st.index(n))]]; ed = np.concatenate([fc[:, [0, 1]], fc[:, [1, 2]], fc[:, [2, 0]]]); wl = np.linalg.norm(q[ed[:, 0]] - q[ed[:, 1]], axis=1) + 1e-6
    G = coo_matrix((wl, (ed[:, 0], ed[:, 1])), shape=(len(q), len(q))).tocsr(); nc, lab = connected_components(G, False)
    c = q - q.mean(0); ax = np.linalg.svd(c, full_matrices=False)[2][0]; a = (c @ ax).argmin(); d = dijkstra(G, False, a); b = np.where(np.isfinite(d), d, -1).argmax(); d2 = dijkstra(G, False, b); t = np.where(np.isfinite(d) & np.isfinite(d2), d / np.maximum(d + d2, 1e-9), np.nan)
    pr = c @ ax; pr = (pr - pr.min()) / (np.ptp(pr) + 1e-9); t = np.where(np.isfinite(t), t, pr); t = (t - t.min()) / (np.ptp(t) + 1e-9); P, Wt = [], []
    for k in range(mn): w = np.exp(-((t - (k + .5) / mn) / (.45 / mn)) ** 2) + 1e-6; w /= w.sum(); P.append(w @ q); ww = np.zeros(nj); [np.add.at(ww, MJ[ids, c2].astype(int), w * MW[ids, c2]) for c2 in range(4)]; Wt.append(ww)
    nodes.append(P); nw.append(Wt); thick.append((ids, t)); mkeep.append(n)
nodes = np.array(nodes); nw = np.array(nw).reshape(-1, nj); nm = len(mkeep); K2 = 4; o2 = np.argsort(-nw, 1)[:, :K2]; nv2 = np.take_along_axis(nw, o2, 1); nv2 /= nv2.sum(1, keepdims=True)
mnI, mnW = [], []
import multiprocessing as mp
with mp.get_context('fork').Pool(4) as pool: _rg = pool.map(regress, list(nodes.reshape(-1, 3)), 16)
for p, (ids, w) in zip(nodes.reshape(-1, 3), _rg): k = np.argsort(-np.abs(w))[:16]; ids = ids[k]; w0 = np.abs(w[k]); w0 /= w0.sum(); G = np.c_[np.ones(len(ids)), (V[ids] - p) / .1]; M = G.T @ (w0[:, None] * G); w = w0 + w0 * (G @ np.linalg.lstsq(M, np.array([1, 0, 0, 0.]) - G.T @ w0, rcond=None)[0]); ids = np.r_[ids, np.zeros(16 - len(ids), int)]; w = np.r_[w, np.zeros(16 - len(w))]; mnI.append(ids); mnW.append(w)
mnI = np.array(mnI); mnW = np.array(mnW); print('muscle lines', nm, 'off their place', np.linalg.norm((V[mnI] * mnW[..., None]).sum(1) - nodes.reshape(-1, 3), axis=1).max().round(4))
# thickness under each skin point: along the way inward, how much of each muscle is met first (12 steps to 45 mm)
own = np.zeros(len(MV), int) - 1
for k, (ids, t) in enumerate(thick): own[ids] = k
g = own >= 0; mt = cKDTree(MV[g]); og = own[g]; mvn = vn(MV, MF)[g]; bt = cKDTree(f['V_bones']); bone_d = np.full(nb, .2); bI = np.zeros((nv, 3), int); bV = np.zeros((nv, 3)); depth = np.linspace(.002, .05, 13); met = np.zeros((nb, nm), np.float32); free = np.ones(nb, bool)
for h in depth:
    p = V[:nb] - N[:nb] * h; d, k = mt.query(p); db, _ = bt.query(p); inside_m = ((p - MV[g][k]) * mvn[k]).sum(1) < .001; ok = free & (d < .012) & inside_m & (h < .045); np.add.at(met, (np.nonzero(ok)[0], og[k[ok]]), np.float32((depth[1] - depth[0]) * np.exp(-h / .035))); bone_d = np.where(free & (db < .0035), np.minimum(bone_d, h), bone_d); free &= ~(db < .0035)
met[~Mout] = 0; met[W[:nb, H] > .5] = 0; full = np.zeros((nv, nm), np.float32); full[:nb] = met; full = even(full, 5, .5); fm = full[:nb][mirV]; mm = np.array([mkeep.index(n[:-2] + {'_r': '_l', '_l': '_r'}[n[-2:]]) if n[-2:] in ('_r', '_l') else i for i, n in enumerate(mkeep)]); full[:nb] = (full[:nb] + fm[:, mm]) / 2
bI = np.argsort(-full, 1)[:, :3]; bV = np.take_along_axis(full, bI, 1); bV[bV < 3e-4] = 0; print('skin over muscle', (bV[:, 0] > 0).sum(), 'thickest', bV.max().round(3))
# ---- where bone lies right under the skin the skin keeps its distance to it
BS, BV, BJ, BW = r['S_bones'], f['V_bones'], r['J_bones'], r['W_bones']; d, k = cKDTree(BV).query(V[:nb]); jb = BJ[k, BW[k].argmax(1)].astype(int); nameb = np.array([st[s] for s in BS])[k]; hold = np.clip((.0125 - d) / .0065, 0, 1); hold[~Mout] = 0; bad = np.array([q.startswith(('rib', 'costal', 'sternum', 'cervical', 'thoracic', 'lumbar', 'skull', 'mandible', 'upper_teeth', 'lower_teeth', 'scapula', 'hyoid', 'hand_bones', 'foot_bones', 'hip', 'sacrum', 'inter')) for q in nameb]); hold[bad] = 0
hold = hold * (1 - np.clip(bV[:nb, 0] / .006, 0, 1)); hf = np.zeros(nv); hf[:nb] = hold; hf = even(hf, 2); hf[:nb] = (hf[:nb] + hf[:nb][mirV]) / 2; hv = np.nonzero(hf > .03)[0]; hj = jb[hv]; hw = hf[hv] * .85
# the held skin follows one bone; where that joint has little of the skin's own weight the hold would tear, so it is weakened there
hw *= np.clip(W[hv, hj] * 2.2, 0, 1); print('held on bone', len(hv), sorted(set(nameb[hv[hv < nb]])))
# ---- the face: soft regions of its own joints from MakeHuman's weights
wn = json.loads(str(z['wn'])); G = {}
for i, n in enumerate(wn):
    a = z['w_%d' % i]
    if a.size: q = np.zeros(nv); q[a[:, 0].astype(int)] = a[:, 1]; G[n] = q
xs = B[:nv, 0]; ex = B[nv + cubes.index('l-eye')][0]; ramp = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1); FJ = {'jaw': G['jaw'] + sum(v for k, v in G.items() if k.startswith(('tongue', 'oris01', 'oris02', 'oris06', 'oris07', 'special04'))) + .22 * sum(v for k, v in G.items() if k.startswith('risorius'))}   # the lower lip, its corners and part of the cheek ride on the jaw
for s, S in (('_l', '.L'), ('_r', '.R')):
    sg = 1 if s == '_l' else -1; FJ['lid_up' + s] = G['orbicularis03' + S]; FJ['lid_lo' + s] = G['orbicularis04' + S]; br = G['oculi01' + S] / G['oculi01' + S].max(); u = xs * sg / ex; a, b = ramp(u, .45, .95), ramp(u, 1.0, 1.55); FJ['brow_in' + s] = br * (1 - a); FJ['brow_mid' + s] = br * a * (1 - b); FJ['brow_out' + s] = br * b
    FJ['cheek' + s] = G['risorius03' + S] / .71; FJ['cheek_up' + s] = G['levator05' + S] / .53; FJ['nostril' + s] = G['levator06' + S] * (xs * sg > 0.001); FJ['lip_up' + s] = G['oris03' + S]; FJ['lip_corner' + s] = G['oris07' + S] / .43
FJ['lip_up'] = G['oris05']; FJ['lip_lo'] = G['oris01']
for k, a in enumerate(['tongue01', 'tongue02', 'tongue03', 'tongue04']): FJ[f'tongue_{k + 1}'] = sum((v for n, v in G.items() if n.startswith(a)), np.zeros(nv)) + (sum(v for n, v in G.items() if n.startswith(('tongue05', 'tongue06', 'tongue07'))) * .5 if k > 1 else 0)
lt = slice(*parts['helper-lower-teeth']); FJ['jaw'][lt] = 1; tg = slice(*parts['helper-tongue']); FJ['jaw'][tg] = 1; FJ['jaw'] = np.clip(FJ['jaw'], 0, 1); fjO, fjV, fjW = [0], [], []
for n, w in FJ.items(): k = np.nonzero(w > .004)[0]; fjV.append(k); fjW.append(np.clip(w[k], 0, 1)); fjO.append(fjO[-1] + len(k))
headV = np.nonzero((W[:, H] > .02) | (np.arange(nv) >= nb))[0]; headV = headV[headV < parts['helper-tights'][0]]
lids = [np.nonzero((FJ['lid_up' + s] > .25) | (FJ['lid_lo' + s] > .25))[0] for s in ('_l', '_r')]; ll = max(map(len, lids)); lidV = np.full(ll * 2, 65535, np.uint16); lidV[0::2][:len(lids[0])] = lids[0]; lidV[1::2][:len(lids[1])] = lids[1]
# breath: ribs and belly
y0, y1, y2 = J[I['spine_01']][1], J[I['spine_04']][1], J[I['neck_01']][1]; tr_ = 1 - Wn('upper_arm', 'forearm', 'radius', 'hand', 'thigh', 'shin', 'index', 'thumb', 'middle', 'ring', 'little'); front = np.clip(N[:, 2] * .7 + .45, 0, 1); ch = np.zeros((nv, 2)); yy = V[:, 1]; ch[:, 0] = np.exp(-((yy - (y1 * .45 + y2 * .55)) / .085) ** 2) * front * tr_; ch[:, 1] = np.exp(-((yy - y0 - .05) / .075) ** 2) * front * tr_; ch[nb:] = 0
# ---- places with names
lo = np.arange(nb); r_ = lambda s: lo[(V[:nb, 0] > 0) == (s == 'l')]; marks = {}
def far(ids, d): return int(ids[(V[ids] @ np.array(d, float)).argmax()])
hd = lo[(W[:nb, H] > .6) & Mout]; ey = C['l-eye'][1]; mid = hd[(np.abs(V[hd, 0]) < .004) & (V[hd, 2] > .09)]; yb = lambda a, b: mid[(V[mid, 1] > ey + a) & (V[mid, 1] < ey + b)]
marks['nose_tip'] = far(yb(-.055, -.015), [0, 0, 1]); lm = yb(-.09, -.055); marks['lip_mid'] = far(lm, [0, 0, 1]); marks['chin'] = far(yb(-.13, -.095), [0, -.35, 1]); marks['brow_mid'] = far(yb(.005, .03), [0, 0, 1]); marks['crown'] = far(hd, [0, 1, 0]); marks['nose_root'] = int(yb(-.01, .012)[V[yb(-.01, .012), 2].argmin()]); marks['forehead'] = int(mid[np.argmin(np.abs(V[mid, 1] - ey - .05) + (V[mid, 2] < .05))])
ty = lambda n, s: np.abs(T[tn.index(n)][:nb]).max(1); 
lipT = {k: ty(f'mouth/mouth-{k}lip-volume-incr', 0) for k in ('upper', 'lower')}; lip = np.zeros(nv); lip[:nb] = np.maximum(lipT['upper'] / lipT['upper'].max(), lipT['lower'] / lipT['lower'].max())
for s in 'lr':
    ids = r_(s); a = ids[(W[ids, I['foot_' + s]] + W[ids, I['toes_' + s]] + sum(W[ids, I[f'toe_{k}_{s}']] for k in range(1, 6))) > .6]; marks['heel_' + s] = far(a, [0, -.3, -1]); marks['toe_tip_' + s] = far(a, [0, -.2, 1]); sx = 1 if s == 'l' else -1; h = ids[np.isin(ids, hd)]
    marks['ear_' + s] = far(h[(V[h, 1] < ey + .02) & (V[h, 1] > ey - .05)], [sx, 0, -.2]); c = C[s + '-eye']; near = h[(np.linalg.norm(V[h] - c, axis=1) < .045) & (V[h, 2] > c[2])]; marks['eye_out_' + s] = far(near[np.abs(V[near, 1] - c[1]) < .008], [sx, 0, -.6]); marks['cheekbone_' + s] = int(h[np.linalg.norm(V[h] - (c + [sx * .016, -.03, .012]), axis=1).argmin()]); marks['jaw_corner_' + s] = int(h[np.linalg.norm(V[h] - [sx * .062, C['jaw'][1] + .012, .045], axis=1).argmin()])
    cp = np.nonzero((lip > .25) & ((V[:, 0] > 0) == (s == 'l')))[0]; marks['mouth_' + s] = int(cp[(V[cp, 0] * sx + V[cp, 2] * .4).argmax()]); marks['fingertip_' + s] = far(ids[W[ids, I['index_03_' + s]] > .7], list((J[I['index_03_' + s]] - J[I['index_02_' + s]]))); marks['nostril_' + s] = int(h[np.linalg.norm(V[h] - (V[marks['nose_tip']] + [sx * .015, -.004, -.014]), axis=1).argmin()])
marks['seat'] = int(lo[(np.abs(V[:nb, 0] - J[I['thigh_l']][0]) < .02) & (V[:nb, 2] < J[I['thigh_l']][2] - .02) & (Wn('hand', 'forearm', 'radius', 'thumb', 'index', 'middle', 'ring', 'little')[:nb] < .1)][0]); q = lo[(np.abs(V[:nb, 0] - J[I['thigh_l']][0]) < .025) & (V[:nb, 2] < J[I['thigh_l']][2]) & (V[:nb, 1] > J[I['thigh_l']][1] - .13) & (V[:nb, 1] < J[I['thigh_l']][1] + .1) & (N[:nb, 1] < -.25) & Mout]; marks['seat'] = int(q[V[q, 1].argmin()] if len(q) else marks['seat'])
q = lo[(np.abs(V[:nb, 1] - J[I['thigh_l']][1]) < .05) & Mout & (Wn('hand', 'forearm', 'radius', 'upper_arm', 'thumb', 'index', 'middle', 'ring', 'little')[:nb] < .1)]; marks['hip_side'] = far(q, [1, 0, 0]); print('marks', {k: V[v].round(3).tolist() for k, v in marks.items()})
# ---- colour masks: lips, nails, ear-and-nose thinness, scalp   and: soles/palms, knuckles-elbows-knees, areola-free chest, lid rims
m1 = np.zeros((nv, 4)); m1[:, 0] = lip; nail = np.zeros(nv)
for s in ('_r', '_l'):
    for fi in ('thumb', 'index', 'middle', 'ring', 'little'):
        a, b = J[I[fi + '_02' + s]], J[I[fi + '_03' + s]]; tp = C[('l-' if s == '_l' else 'r-') + f"finger-{1 + ('thumb', 'index', 'middle', 'ring', 'little').index(fi)}-4"]; d = tp - b; l = np.linalg.norm(d); d = d / l; m = (b - a) / np.linalg.norm(b - a); curl = d - m; curl -= d * (curl @ d); back_ = -curl / np.linalg.norm(curl)
        q = V - b; al = q @ d / l; sd = q @ np.cross(d, back_) / l; up_ = N @ back_; nail = np.maximum(nail, ((al > .36) & (al < 1.25) & (up_ > .45) & (np.abs(sd) < .36) & (W[:, I[fi + '_03' + s]] > .5)) * 1.)
print('nail points', int(nail.sum()))
ear = np.zeros(nv)
for s in 'lr': d = np.linalg.norm(V - V[marks['ear_' + s]], axis=1); ear = np.maximum(ear, np.clip(1.25 - d / .032, 0, 1))
ear[nb:] = 0; tip = np.clip(1.3 - np.linalg.norm(V - V[marks['nose_tip']], axis=1) / .02, 0, 1) * .7; m1[:, 2] = np.clip(np.maximum(np.maximum(ear, tip), nail), 0, 1); hair = np.zeros(nv); h = V - (C['l-eye'] * [0, 1, 1])
# the scalp: above a line from the forehead over the temples, round the ears, to the nape
az = np.arctan2(np.abs(h[:, 0]), h[:, 2] + .075); line = np.interp(az, [0, .55, .85, 1.1, 1.45, 1.75, 2.1, 2.6, 3.15], [.062, .060, .044, .018, .006, .020, -.030, -.062, -.070]); hair = np.clip((h[:, 1] - line) / .012 + .5, 0, 1) * (W[:, H] > .15); hair[nb:] = 0; earz = ear > .15; hair[earz] = 0; m1[:, 3] = even(hair, 1)
m2 = np.zeros((nv, 4)); sole = np.zeros(nv)
for s in ('_r', '_l'): ft = Wn('foot' + s, 'toes' + s) + sum(W[:, I[f'toe_{k}{s}']] for k in range(1, 6)); sole += ft * np.clip(-N[:, 1] * 1.6 - .4, 0, 1)
kn = np.zeros(nv)
for s in ('_r', '_l'):
    for j, rd in (('forearm', .05), ('shin', .06)) + tuple((f'{fi}_0{k}', .011) for fi in ('index', 'middle', 'ring', 'little') for k in (1, 2, 3)): kn = np.maximum(kn, np.clip(1.4 - np.linalg.norm(V - J[I[j + s]], axis=1) / rd, 0, 1))
rim = np.maximum.reduce([np.minimum(FJ['lid_up' + s], 1) + np.minimum(FJ['lid_lo' + s], 1) for s in ('_l', '_r')]); m2[:, 0] = sole; m2[:, 1] = kn; m2[:, 2] = (~np.r_[Mout, np.zeros(nv - nb, bool)]) * 1.; m2[:, 3] = np.clip(rim, 0, 1); m1[:, 1] = np.clip(W[:, H] * 1.2, 0, 1)
# ---- targets
off, idx, val, sc = [0], [], [], []
for t in T: k = np.nonzero(np.abs(t).max(1) > 2e-5)[0]; s = np.abs(t).max() / 32000; idx.append(k); val.append(np.round(t[k] / s)); sc.append(s); off.append(off[-1] + len(k))
F = {g_: z['f_' + g_] for g_ in parts}
meta = {'made': 'human-mesh', 'targets': tn, 'nall': nall, 'nv': nv, 'parts': parts, 'cubes': cubes, 'K': K, 'eyeDist': float(eyeD), 'nm': nm, 'mn': mn, 'muscles': mkeep, 'marks': marks, 'rig': rig, 'faceJoints': list(FJ), 'fit': json.loads(str(f['fit'])),
        'credit': 'Skin and shape sliders: MakeHuman base mesh and targets, CC0. Joints, limits, skin weights, bones and muscles: adapted from human-muscle-rig (c) 2026 Robin Neubauer, CC BY 4.0, itself adapted from BodyParts3D (c) The Database Center for Life Science, CC BY 4.0.'}
u16 = lambda a: np.asarray(a).astype(np.uint16); f4 = lambda a: np.asarray(a).astype(np.float32); u8 = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
pack(OUT, meta, {'base': f4(B), 'tOff': np.array(off, np.uint32), 'tIdx': u16(np.concatenate(idx)), 'tVal': np.concatenate(val).astype(np.int16), 'tScale': f4(sc), **{'f:' + g_: u16(a) for g_, a in F.items()}, 'jOff': np.array(jO, np.uint32), 'jIdx': u16(np.concatenate(jI)), 'jW': f4(np.concatenate(jW)),
    'wI': o.astype(np.uint8), 'wV': f4(wv), 'mush': f4(mush), 'mnIdx': u16(mnI), 'mnW': f4(mnW), 'mnJ': u16(o2), 'mnV': f4(nv2), 'bI': u8(bI / 255.), 'bV': f4(bV), 'hV': u16(hv), 'hJ': u16(hj), 'hW': f4(hw), 'lidV': lidV, 'chest': u8(ch), 'fjOff': np.array(fjO, np.uint32), 'fjV': u16(np.concatenate(fjV)), 'fjW': f4(np.concatenate(fjW)), 'headV': u16(headV), 'm1': u8(m1), 'm2': u8(m2), 'fitX': f4(V), 'plain': u16(np.nonzero(np.abs(T[tn.index('breast/nipple-size-decr')][:nb]).max(1) > 1e-5)[0])})
print(OUT, round(os.path.getsize(OUT) / 1e6, 2), 'MB'); np.savez_compressed(os.path.splitext(FIT)[0] + '.dbg.npz', W=W.astype(np.float32), J=J, mush=mush, full=full, hold=hf, m1=m1, m2=m2)
