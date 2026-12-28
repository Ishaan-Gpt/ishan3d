"""The reference's skeleton rules in numpy: angles -> joint turns and places, with a length of its own for every bone. Used to bring its body
into the stance of the new skin; kit/src/rig.js follows the same rules in the kit."""
import json
import numpy as np
D = np.pi / 180
def qaxis(a, d): a = np.asarray(a, float); a = a / np.linalg.norm(a); s = np.sin(d * D / 2); return np.array([*(a * s), np.cos(d * D / 2)])
def qmul(a, b): x, y, z, w = a; X, Y, Z, W = b; return np.array([w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W, w * W - x * X - y * Y - z * Z])
def qinv(q): return np.array([-q[0], -q[1], -q[2], q[3]])
def qrot(q, v): u = q[:3]; t = 2 * np.cross(u, v); return v + q[3] * t + np.cross(u, t)
def qmat(q): return np.stack([qrot(q, e) for e in np.eye(3)], 1)
def slerp1(q, t):
    q = q if q[3] >= 0 else -q; h = np.arccos(min(1, q[3])); s = np.sin(h)
    return np.array([0, 0, 0, 1.]) if s < 1e-9 else np.array([*(q[:3] * np.sin(h * t) / s), np.cos(h * t)])
def arc(a, b): c = np.cross(a, b); w = 1 + a @ b; q = np.array([*c, w]); return q / np.linalg.norm(q)
class Ref:
    def __init__(self, z):
        m = self.m = json.loads(str(z['meta'])); self.names = m['names']; self.id = {n: i for i, n in enumerate(self.names)}; self.P = z['P'].astype(float); self.par = m['parents']; self.n = len(self.par)
        self.ax = {self.id[j]: [(d, np.array(a)) for d, a in ax.items()] for j, ax in m['axes'].items()}; self.ease = {int(k): v for k, v in m['eases'].items()}; self.keeps = {int(k): v for k, v in m['keeps'].items()}; self.fol = {int(k): v for k, v in m['follows'].items()}
        self.child = {}; helpers = set(self.ease) | set(self.keeps)
        for j, p in enumerate(self.par):
            if p >= 0 and j not in helpers and p not in self.child: self.child[p] = j
        self.off = np.array([self.P[j] - (self.P[p] if p >= 0 else 0) for j, p in enumerate(self.par)]); self.kids = {j: [k for k, p in enumerate(self.par) if p == j] for j in range(self.n)}
    def turns(self, ang):
        I = np.array([0, 0, 0, 1.]); q = [I] * self.n
        for j, ax in self.ax.items():
            r = I
            for d, a in ax:
                v = ang.get(self.names[j] + '.' + d, 0)
                if v: r = qmul(r, qaxis(a, v))
            q[j] = r
        R = self.m['drivers']['shoulder_rhythm']
        for s in ('_r', '_l'):
            a = self.id['upper_arm' + s]; b = self.P[self.child[a]] - self.P[a]; b = b / np.linalg.norm(b); d = qrot(q[a], b); f = lambda x: np.clip((x - R['from']) * R['share'], 0, R['limit'])
            t = f(np.arccos(np.clip(b @ d, -1, 1)) / D) - 2 * f(np.arcsin(np.clip(-d[2], 0, 1)) / D); g = [self.id[n + s] for n in ('girdle', 'shoulder', 'acromion', 'scapula')]
            q[g[0]] = qaxis(self.ax[g[0]][0][1], t * R['split']['girdle.lift']); el = ang.get('shoulder' + s + '.elevation', 0); ac = self.ax[g[2]]; q[g[2]] = qmul(qaxis(ac[0][1], -.85 * el), qaxis(ac[1][1], t * R['split']['acromion.turn']))
            c = I
            for j in g: c = qmul(c, q[j])
            q[a] = qmul(qinv(c), q[a])
        for j, (l, w) in self.fol.items():
            up = self.par[j]
            def to(q):
                v = np.array(w) - self.P[l]; k = l
                while k != up: v = qrot(q[k], v) + self.off[k]; k = self.par[k]
                return v - self.off[j]
            a, b = to([I] * self.n), to(q); q[j] = arc(a / np.linalg.norm(a), b / np.linalg.norm(b))
        for j, (k, sh) in self.ease.items(): q[j] = slerp1(q[k], sh)
        return q
    def world(self, ang, S=None, root=None):
        """S[j] = (length, width) of what hangs on joint j, along and across its bone"""
        q = self.turns(ang); W = [None] * self.n; P = np.zeros((self.n, 3)); L = [np.eye(3)] * self.n
        for j in range(self.n):
            k = self.ease[j][0] if j in self.ease else j
            if S is not None and k in S:
                l, w = S[k]; c = self.child.get(k); a = self.P[c] - self.P[k] if c is not None else np.array([0, 1., 0]); a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([0, 1., 0]); L[j] = w * np.eye(3) + (l - w) * np.outer(a, a)
        for j in range(self.n):
            p = self.par[j]
            if j not in self.keeps: W[j] = q[j] if p < 0 else qmul(W[p], q[j])
        for j, k in self.keeps.items(): W[j] = W[k]
        for j in range(self.n):
            p = self.par[j]; P[j] = self.off[j] + (root if root is not None else 0) if p < 0 else P[p] + qmat(W[p]) @ (L[p] @ self.off[j])
        for j, k in self.keeps.items(): L[j] = L[self.par[j]]
        return W, P, L
    def skin(self, V, J, w, W, P, L):
        out = np.zeros((len(V), 3)); M = np.array([qmat(W[j]) @ L[j] for j in range(self.n)])
        for k in range(J.shape[1]): j = J[:, k]; out += w[:, k:k + 1] * (np.einsum('nab,nb->na', M[j], V - self.P[j]) + P[j])
        return out
