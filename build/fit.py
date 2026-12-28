"""Step 3 of the base build: the real bones and muscles brought into the new skin.
   python fit.py MH.npz REF.npz OUT.npz
1 the reference takes the stance of the new skin (its own joints, every bone as long as there); 2 its skin is laid onto the new skin by a smooth map that
gets less stiff in steps; 3 that one map carries joints, bones, muscles and teeth. Nothing is scaled by eye."""
import json, sys, os
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refrig import Ref, qrot, qinv, qmat
MH, REF, OUT = sys.argv[1:4]
z = np.load(MH, allow_pickle=True); r = np.load(REF, allow_pickle=True); ref = Ref(r); nv = int(z['nv']); T = z['T']; tn = json.loads(str(z['targets'])); cubes = json.loads(str(z['joints'])); parts = json.loads(str(z['parts']))
# the body the anatomy is measured on: a man of 25, as built as the reference's
def macro(sex=1, muscle=.62, weight=.42, anc='caucasian'):
    X = z['base'].copy(); tri = lambda x: [max(0, 1 - 2 * x), 1 - abs(2 * x - 1), max(0, 2 * x - 1)]; m, w = tri(muscle), tri(weight)
    v = dict(male=sex, female=1 - sex, young=1, old=0, minmuscle=m[0], averagemuscle=m[1], maxmuscle=m[2], minweight=w[0], averageweight=w[1], maxweight=w[2], minheight=0, maxheight=0, uncommonproportions=0, idealproportions=0, caucasian=0, african=0, asian=0, mincup=0, averagecup=1, maxcup=0, minfirmness=0, averagefirmness=1, maxfirmness=0); v[anc] = 1
    for i, n in enumerate(tn):
        f = n.split('/')
        if f[0] not in ('macrodetails', 'breast') or (f[0] == 'breast' and 'female' not in n): continue
        k = 1.
        for p in f[-1].split('-'): k *= 1 if p == 'universal' else v.get(p, 0)
        if k: X += k * T[i]
    return X
FIT = dict(sex=1, muscle=.62, weight=.42); X = macro(**FIT); C = {n: X[nv + i] for i, n in enumerate(cubes)}
for s_ in 'rl':   # the new skin's own thumb cube sits half way up the first hand bone; its real joint lies at the wrist end of it
    a, b, c3 = (C[f'{s_}-finger-1-{k}'] for k in (1, 2, 3)); C[f'{s_}-finger-1-1'] = b + (a - b) / np.linalg.norm(a - b) * np.linalg.norm(c3 - b) * 1.36
F = z['f_body']; tri = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2])]
def vnormals(V, F): n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); o = np.zeros_like(V); [np.add.at(o, F[:, k], n) for k in range(3)]; return o / (np.linalg.norm(o, axis=1)[:, None] + 1e-20)
# ---- 1 the stance. Unknown: the angles of one side and the middle; known: where the joints of the new body lie
P = ref.P; I = ref.id; un = lambda a: a / np.linalg.norm(a)
c = lambda n: C['r-' + n]
LINK = [('upper_arm', 'forearm', c('elbow') - c('shoulder'), 3), ('forearm', 'hand', c('hand') - c('elbow'), 3), ('thigh', 'shin', c('knee') - c('upper-leg'), 3), ('shin', 'foot', c('ankle') - c('knee'), 3), ('foot', 'toes', c('foot-1') - c('ankle'), 2)]
fing = {'thumb': 1, 'index': 2, 'middle': 3, 'ring': 4, 'little': 5}
for f, k in fing.items():
    LINK.append(('hand', f'{f}_01', c(f'finger-{k}-1') - c('hand'), .7 if f == 'thumb' else 1.5))
    for a in (1, 2): LINK.append((f'{f}_0{a}', f'{f}_0{a + 1}', c(f'finger-{k}-{a + 1}') - c(f'finger-{k}-{a}'), 1))
    LINK.append((f'{f}_03', None, c(f'finger-{k}-4') - c(f'finger-{k}-3'), 1))
RV, RS = r['V_bones'], r['S_bones']; st = ref.m['structures']
dof = [('upper_arm', 'flexion', 0), ('upper_arm', 'abduction', 40), ('upper_arm', 'rotation', 0), ('forearm', 'flexion', 20), ('radius', 'supination', -70), ('hand', 'flexion', 0), ('hand', 'deviation', 0), ('thigh', 'flexion', 0), ('thigh', 'abduction', 8), ('thigh', 'rotation', 0), ('shin', 'flexion', 3), ('foot', 'dorsiflexion', 0), ('foot', 'inversion', 0)]
dof += [(f'{f}_0{a}', 'flexion', 15) for f in fing for a in (1, 2, 3)] + [('thumb_01', 'abduction', 10), ('thumb_01', 'rotation', 0)] + [(f'{f}_01', 'spread', 0) for f in ('index', 'middle', 'ring', 'little')]
# fingers also spread sideways: an axis square to the palm, which the reference leaves out
def norm3(a): return a / np.linalg.norm(a)
for s, sg in (('_r', 1), ('_l', -1)):
    pn = norm3(np.cross(P[I['index_01' + s]] - P[I['hand' + s]], P[I['little_01' + s]] - P[I['hand' + s]]))
    for f in ('index', 'middle', 'ring', 'little'): ref.ax[I[f'{f}_01{s}']].insert(0, ('spread', pn if s == '_r' else pn * 1))
    globals()['PALM' + s] = pn
def angles(x): a = {}; [a.update({f'{j}_r.{d}': v, f'{j}_l.{d}': v * (1 if True else 1)}) for (j, d, _), v in zip(dof, x)]; return a
mir = np.array([1., -1, -1])
# mirrored axes: what a positive angle does on the right it does on the left
for j, ax in ref.ax.items():
    if ref.names[j].endswith('_l'): right = ref.ax[I[ref.names[j][:-2] + '_r']]; ref.ax[j] = [(d, a * mir) for d, a in right]
palm_t = norm3(np.cross(c('finger-2-1') - c('hand'), c('finger-5-1') - c('hand')))
def tips(W):
    out = {}
    for f in fing: j = I[f'{f}_03_r']; p = I[f'{f}_02_r']; out[f] = qrot(W[j], norm3(P[j] - P[p]))
    return out
def res(x):
    W, Q, _ = ref.world(angles(x)); e = []
    for a, b, t, w in LINK:
        if b is None: d = tips(W)[a[:-3]]
        else: d = Q[I[b + '_r']] - Q[I[a + '_r']]
        e += list((norm3(d) - norm3(t)) * w)
    e += list((qrot(W[I['hand_r']], PALM_r) - palm_t) * 3); lat = qrot(W[I['foot_r']], np.array([1., 0, 0])); e += [lat[1] * 1.5]
    knee = qrot(W[I['shin_r']], ref.ax[I['shin_r']][0][1]); fd = norm3(c('foot-1') - c('ankle')); e += [knee @ np.array([fd[0], 0, fd[2]]) * 1.]       # the kneecap looks where the foot points
    return np.array(e + list((x - x0) * np.where(reg, .004, .0008)))
x0 = np.array([d[2] for d in dof], float); reg = np.array([j.startswith(('thumb', 'index', 'middle', 'ring', 'little')) for j, _, _ in dof]); s = least_squares(res, x0, method='trf', max_nfev=200); ang = angles(s.x)
print('stance:', {f'{j}.{d}': round(float(v), 1) for (j, d, _), v in zip(dof, s.x)}, 'left over', round(float(np.abs(res(s.x)[:3 * len(LINK)]).max()), 3))
# lengths: every bone as long as between the new body's joints; the trunk by the height of the hips, the base of the neck and the skull
S = {}; L = lambda a, b: np.linalg.norm(P[I[a]] - P[I[b]]); d = lambda a, b: np.linalg.norm(a - b)
seg = {'upper_arm': ('forearm', 'shoulder', 'elbow'), 'thigh': ('shin', 'upper-leg', 'knee'), 'shin': ('foot', 'knee', 'ankle')}
k_all = (C['neck'][1] - c('upper-leg')[1]) / (P[I['neck_01']][1] - P[I['thigh_r']][1])
for side in ('_r', '_l'):
    for a, (b, p, q) in seg.items(): S[I[a + side]] = (d(c(p), c(q)) / L(a + '_r', b + '_r'), k_all)
    f = d(c('elbow'), c('hand')) / (L('forearm_r', 'hand_r')); S[I['forearm' + side]] = (f, k_all); S[I['radius' + side]] = (f, k_all); S[I['foot' + side]] = (d(c('ankle'), c('foot-1')) / L('foot_r', 'toes_r'), k_all); S[I['toes' + side]] = (k_all, k_all)
    hk = np.mean([sum(d(c(a), c(b)) for a, b in (('hand', f'finger-{k}-1'), (f'finger-{k}-1', f'finger-{k}-2'), (f'finger-{k}-2', f'finger-{k}-3'))) / (L('hand_r', f + '_01_r') + L(f + '_01_r', f + '_02_r') + L(f + '_02_r', f + '_03_r')) for f, k in fing.items() if k > 1]); hp = np.mean([d(c(f'finger-{k}-1'), c('hand')) / L('hand_r', f + '_01_r') for f, k in fing.items() if k > 1]); S[I['hand' + side]] = (hp, hk)
    for f, k in fing.items():
        for a in (1, 2): S[I[f'{f}_0{a}{side}']] = (d(c(f'finger-{k}-{a}'), c(f'finger-{k}-{a + 1}')) / L(f'{f}_0{a}_r', f'{f}_0{a + 1}_r'), hk)
        S[I[f'{f}_03{side}']] = (hk, hk)
kh = 1.0
for n in ref.names:
    if I[n] not in S: S[I[n]] = (k_all, k_all)
print('sizes:', {ref.names[j]: tuple(round(float(v), 2) for v in w) for j, w in S.items() if ref.names[j][-4:] in ('01_r', 'hin_r'[-4:], 'and_r'[-4:], 'arm_r', 'igh_r'[-4:]) or ref.names[j] == 'pelvis'})
def put(x):   # trunk, neck, hips and shoulders: tilt of the pelvis, bend of the back and the neck, shoulders up, where the hips are
    a = dict(ang); f = a.get; hip, back, neck, nod, up, y, zz, tf, ab, fl = x
    a['pelvis.flexion'] = hip
    for k in range(1, 6): a[f'spine_0{k}.flexion'] = back / 5
    for k in (1, 2): a[f'neck_0{k}.flexion'] = neck / 2
    a['head.flexion'] = nod
    for q in ('_r', '_l'): a['shoulder' + q + '.elevation'] = up; a[f'thigh{q}.flexion'] = f(f'thigh{q}.flexion') + tf; a[f'upper_arm{q}.abduction'] = f(f'upper_arm{q}.abduction') + ab; a[f'upper_arm{q}.flexion'] = f(f'upper_arm{q}.flexion') + fl
    return a, np.array([0, y, zz])
def outer0(V, F): return vnormals(V, F)
_rs = np.random.default_rng(1); _V, _J, _w = r['V_skin'].astype(float), r['J_skin'], r['W_skin']; _hand = np.array([any(t in n for t in ('hand', 'thumb', 'index', 'middle', 'ring', 'little', 'toes', 'foot')) for n in ref.names]); _pick = _rs.choice(np.nonzero(~_hand[_J[np.arange(len(_J)), _w.argmax(1)]] & (_V[:, 0] < .02))[0], 2600, replace=False)
_mn = vnormals(X[:nv], tri); _t = cKDTree(X[np.arange(parts['body'][1])])
_rn = vnormals(_V, r['F_skin'])
def far(x):
    a, ro = put(x); W, Q, Ls = ref.world(a, S, ro); V = ref.skin(_V[_pick], _J[_pick], _w[_pick], W, Q, Ls); d, k = _t.query(V); e = ((V - X[k]) * _mn[k]).sum(1); ok = d < .16; e = np.where(ok, e, .03)
    up = norm3(Q[I['forearm_r']] - Q[I['upper_arm_r']]) - norm3(LINK[0][2]); th = norm3(Q[I['shin_r']] - Q[I['thigh_r']]) - norm3(LINK[2][2]); sh = Q[I['upper_arm_r']] - c('shoulder'); el = Q[I['forearm_r']] - c('elbow'); kn = Q[I['shin_r']] - c('knee')
    return np.r_[np.arctan(e / .03) * .03, np.r_[up, th] * 1.2, sh * 1.5, el * 1.5, kn * 1.5, np.array(x) * np.array([1, .6, .6, .6, 1.5, 0, 0, 1, 1, 1]) * .002]
_, Q, _ = ref.world(ang, S); x1 = np.array([0, 0, 0, 0, 0, c('upper-leg')[1] - Q[I['thigh_r']][1], c('upper-leg')[2] - Q[I['thigh_r']][2], 0, 0, 0]); s2 = least_squares(far, x1, x_scale=[5, 5, 5, 5, 5, .01, .01, 5, 5, 5], diff_step=1e-3, max_nfev=40); ang, root = put(s2.x); print('trunk:', np.round(s2.x, 3), 'skin off', round(float(np.abs(far(x1)[:2600]).mean() * 1000), 1), '->', round(float(np.abs(far(s2.x)[:2600]).mean() * 1000), 1), 'mm')
W, Q, Ls = ref.world(ang, S, root)
posed = {}
for n in [k[2:] for k in r.files if k.startswith('V_')]: posed[n] = ref.skin(r['V_' + n].astype(float), r['J_' + n], r['W_' + n], W, Q, Ls)
np.savez(OUT + '.stance.npz', X=X, ang=json.dumps(ang), Q=Q, W=np.array(W), **{'P_' + n: v for n, v in posed.items()})
# ---- 2 skin onto skin
import scipy.ndimage as ndi
def outer(V, F, balls=(), h=.004, close=2):   # which points the outside air reaches (not the mouth's inside, nostrils or folds)
    lo = V.min(0) - .04; n = np.ceil((V.max(0) + .04 - lo) / h).astype(int); g = np.zeros(n, bool); rng = np.random.default_rng(0); t = V[F]; a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; k = np.repeat(np.arange(len(F)), np.ceil(a / (h * h) * 14).astype(int) + 4)
    u = rng.random((len(k), 2)); s = u.sum(1) > 1; u[s] = 1 - u[s]; q = t[k, 0] + (t[k, 1] - t[k, 0]) * u[:, :1] + (t[k, 2] - t[k, 0]) * u[:, 1:]; g[tuple(((q - lo) / h).astype(int).T)] = True
    for b_, r_ in balls: G3 = np.stack(np.meshgrid(*[np.arange(k_) for k_ in n], indexing='ij'), -1)[...] * h + lo; g |= np.linalg.norm(G3 - b_, axis=-1) < r_     # the eyes close the holes in the face
    solid = ndi.binary_closing(np.pad(g, close + 1), iterations=close)[close + 1:-close - 1, close + 1:-close - 1, close + 1:-close - 1]; lab, _ = ndi.label(~solid); air = lab == lab[0, 0, 0]; assert (lab > 0).sum() - air.sum() > .03 / h ** 3, 'the shell leaks'; far = ndi.distance_transform_edt(~air); i = ((V - lo) / h).astype(int); return far[tuple(i.T)] < 2.6
MV = X[:nv].copy(); body = np.arange(parts['body'][1]); Mout = np.zeros(nv, bool); Mout[body] = outer(MV[body], tri, [(C[q + '-eye'], .017) for q in 'rl']); MN = vnormals(MV, tri)
SF = r['F_skin']; Sk = posed['skin']; _ey = [np.concatenate([posed[n][r['S_' + n] == st.index('eyeball_' + q)] for n in posed]).mean(0) for q in 'rl']; Sout = outer(Sk, SF, [(e_, .016) for e_ in _ey])
print('outside: new skin', Mout.sum(), 'of', len(body), ' reference', Sout.sum(), 'of', len(Sk))
names = list(posed) + ['joints']; Y = [posed[n] for n in posed] + [Q]; cut = np.cumsum([len(y) for y in Y])[:-1]; Y = np.concatenate(Y); sk0 = 0 if names[0] == 'skin' else cut[names.index('skin') - 1]; sk = slice(sk0, sk0 + len(Sk))
def structure(pat): return np.concatenate([np.nonzero(r['S_' + n] == st.index(q))[0] + (0 if names[0] == n else cut[names.index(n) - 1]) for q in st if q.startswith(pat) for n in names[:-1]])
eye = {s: structure('eyeball_' + s) for s in 'lr'} if any(q.startswith('eyeball_') for q in st) else {}
def wend(d, R): q = np.clip(1 - d / R, 0, None); return q ** 4 * (4 * d / R + 1)
from scipy.sparse import csr_matrix, identity
from scipy.sparse.linalg import splu
def step(src, dst, w, R, ridge):   # a smooth displacement with bumps of radius R that brings src to dst in the mean, applied to everything
    global Y
    sp = R / 2.6; cell = {}; [cell.setdefault(tuple(q), i) for i, q in enumerate(np.floor(src / sp).astype(int))]; ce = src[list(cell.values())]; t = cKDTree(ce)
    def K(p): m = cKDTree(p).sparse_distance_matrix(t, R, output_type='coo_matrix').tocsr(); m.data = wend(m.data, R); return m
    A = K(src); B = A.T @ A.multiply(w[:, None]); G = (B + ridge * identity(len(ce)) * w.mean() * len(src) / len(ce)).tocsc(); co = splu(G).solve(np.asarray(A.T @ ((dst - src) * w[:, None]))); 
    for a in range(0, len(Y), 60000): Y[a:a + 60000] += K(Y[a:a + 60000]) @ co
def pairs(reach, ang, nw=.02):
    S = Y[sk]; N = vnormals(S, SF); t = cKDTree(np.c_[S[Sout], N[Sout] * nw]); ids = np.nonzero(Sout)[0]; m = np.nonzero(Mout)[0]; dd, k = t.query(np.c_[MV[m], MN[m] * nw]); k = ids[k]
    dv = MV[m] - S[k]; ok = (np.linalg.norm(dv, axis=1) < reach) & ((MN[m] * N[k]).sum(1) > ang); dst = S[k] + MN[m] * (dv * MN[m]).sum(1)[:, None] * .75 + dv * .25   # mostly along the normal: skin may slide
    t2 = cKDTree(np.c_[MV[m], MN[m] * nw]); so = ids[::2]; d2, k2 = t2.query(np.c_[S[so], N[so] * nw]); dv2 = MV[m][k2] - S[so]; ok2 = (np.linalg.norm(dv2, axis=1) < reach) & ((MN[m][k2] * N[so]).sum(1) > ang); dst2 = S[so] + MN[m][k2] * (dv2 * MN[m][k2]).sum(1)[:, None] * .75 + dv2 * .25
    return np.r_[S[k][ok], S[so][ok2]], np.r_[dst[ok], dst2[ok2]], np.r_[np.ones(ok.sum()), np.ones(ok2.sum())]
def land():   # places known on both: joints of the hands, feet, knees, elbows; eyes; tip of the nose, chin, ears
    a, b = [], []; J = Y[cut[-1]:]
    for s in 'rl':
        q = lambda n: C[s + '-' + n]
        for j, t in [('forearm', 'elbow'), ('hand', 'hand'), ('shin', 'knee'), ('foot', 'ankle')] + [(f'{f}_0{k}', f'finger-{n}-{k}') for f, n in fing.items() for k in (1, 2, 3)]: a.append(J[I[f'{j}_{s}']]); b.append(q(t))
        if eye: a.append(Y[eye[s]].mean(0)); b.append(q('eye'))
    S = Y[sk]
    def tip(V, y0, y1): g = np.nonzero((V[:, 1] > y0) & (V[:, 1] < y1) & (np.abs(V[:, 0]) < .012))[0]; return V[g[V[g, 2].argmax()]]
    ey = C['r-eye'][1]; e2 = Y[eye['r']].mean(0)[1] if eye else ey; a.append(tip(S, e2 - .06, e2 - .015)); b.append(tip(MV[:len(body)], ey - .06, ey - .015)); a.append(tip(S, e2 - .125, e2 - .09)); b.append(tip(MV[:len(body)], ey - .125, ey - .09)); return np.array(a), np.array(b)
def err(): S = Y[sk]; d = cKDTree(S[Sout]).query(MV[Mout])[0] * 1000; return f'mean {d.mean():.1f} mm, 95% {np.percentile(d, 95):.1f}, worst {d.max():.1f}'
print('before', err())
for R, reach, a, rg, n in [(.9, .12, .3, .01, 4), (.5, .10, .3, .006, 4), (.3, .08, .35, .004, 5), (.18, .06, .4, .003, 6), (.10, .04, .4, .003, 6), (.06, .03, .45, .003, 6), (.035, .02, .5, .004, 6)]:
    for _ in range(n):
        s_, d_, w_ = pairs(reach, a); la, lb = land(); lw = len(s_) / len(la) * (.6 if R > .15 else .12 if R > .05 else .02); step(np.r_[s_, la], np.r_[d_, lb], np.r_[w_, np.full(len(la), lw)], R, rg)
    la, lb = land(); print('bump', R, err(), ' joints off', np.round(np.linalg.norm(la - lb, axis=1).mean() * 1000, 1), 'mm')
fitted = dict(zip(names, np.split(Y, cut)))
np.savez_compressed(OUT, X=X, ang=json.dumps(ang), joints=fitted['joints'], Mout=Mout, Sout=Sout, fit=json.dumps(FIT), palm=np.array([PALM_r, PALM_l]), **{'V_' + n: fitted[n].astype(np.float32) for n in names[:-1]})
