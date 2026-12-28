// Small vector, quaternion and matrix helpers on plain arrays. Quaternions are [x,y,z,w]; matrices are column-major 4x4.
export const D = Math.PI / 180;
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const mix = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const smoother = x => { x = clamp(x); return x * x * x * (x * (x * 6 - 15) + 10); };
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
export const mad = (a, b, s) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = a => Math.hypot(a[0], a[1], a[2]);
export const norm = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
export const lerp3 = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];
export const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
// ---- quaternions
export const Q1 = [0, 0, 0, 1];
export const qaxis = (a, deg) => { const h = deg * D / 2, s = Math.sin(h); return [a[0] * s, a[1] * s, a[2] * s, Math.cos(h)]; };
export const qmul = (a, b) => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
export const qinv = q => [-q[0], -q[1], -q[2], q[3]];
export const qnorm = q => { const l = Math.hypot(q[0], q[1], q[2], q[3]) || 1; return [q[0] / l, q[1] / l, q[2] / l, q[3] / l]; };
export const qrot = (q, v) => { const [x, y, z, w] = q, tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
  return [v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx]; };
export const slerp = (a, b, t) => { let c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], s = 1; if (c < 0) { c = -c; s = -1; }
  if (c > .9995) return qnorm([0, 1, 2, 3].map(i => a[i] + (s * b[i] - a[i]) * t));
  const o = Math.acos(c), so = Math.sin(o), p = Math.sin((1 - t) * o) / so, r = s * Math.sin(t * o) / so; return [0, 1, 2, 3].map(i => a[i] * p + b[i] * r); };
export const qfromto = (a, b) => { a = norm(a); b = norm(b); const d = dot(a, b); if (d < -.99999) { const p = Math.abs(a[0]) < .8 ? cross(a, [1, 0, 0]) : cross(a, [0, 1, 0]); return [...norm(p), 0]; }
  const c = cross(a, b); return qnorm([c[0], c[1], c[2], 1 + d]); };
// rotation whose columns are the axes x,y,z
export const qbasis = (x, y, z) => { const t = x[0] + y[1] + z[2]; let q;
  if (t > 0) { const s = Math.sqrt(t + 1) * 2; q = [(y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s, s / 4]; }
  else if (x[0] > y[1] && x[0] > z[2]) { const s = Math.sqrt(1 + x[0] - y[1] - z[2]) * 2; q = [s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s, (y[2] - z[1]) / s]; }
  else if (y[1] > z[2]) { const s = Math.sqrt(1 + y[1] - x[0] - z[2]) * 2; q = [(y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s, (z[0] - x[2]) / s]; }
  else { const s = Math.sqrt(1 + z[2] - x[0] - y[1]) * 2; q = [(z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4, (x[1] - y[0]) / s]; }
  return qnorm(q); };
export const qangle = q => 2 * Math.acos(clamp(Math.abs(q[3]))) / D;
// turn of q about axis a, in degrees
export const qtwist = (q, a) => { let t = 2 * Math.atan2(q[0] * a[0] + q[1] * a[1] + q[2] * a[2], q[3]) / D; return t > 180 ? t - 360 : t < -180 ? t + 360 : t; };
export const qexp = v => { const l = len(v); return l < 1e-9 ? [0, 0, 0, 1] : qaxis(mul(v, 1 / l), l); };           // rotation vector in degrees
export const qlog = q => { if (q[3] < 0) q = q.map(x => -x); const s = Math.hypot(q[0], q[1], q[2]); if (s < 1e-9) return [0, 0, 0]; const a = 2 * Math.atan2(s, q[3]) / D / s; return [q[0] * a, q[1] * a, q[2] * a]; };
// ---- 4x4
export const persp = (fy, asp, n, f) => { const t = 1 / Math.tan(fy / 2); return [t / asp, 0, 0, 0, 0, t, 0, 0, 0, 0, (f + n) / (n - f), -1, 0, 0, 2 * f * n / (n - f), 0]; };
export const ortho = (l, r, b, t, n, f) => [2 / (r - l), 0, 0, 0, 0, 2 / (t - b), 0, 0, 0, 0, -2 / (f - n), 0, -(r + l) / (r - l), -(t + b) / (t - b), -(f + n) / (f - n), 1];
export const look = (e, c, up = [0, 1, 0]) => { const z = norm(sub(e, c)), x = norm(cross(up, z)), y = cross(z, x); return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, e), -dot(y, e), -dot(z, e), 1]; };
export const mm = (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; };
export const inv4 = m => { const [a, b, c, d, e, f, g, h, i, j, k, l, n, o, p, q] = m, A = a * f - b * e, B = a * g - c * e, C = a * h - d * e, E = b * g - c * f, F = b * h - d * f, G = c * h - d * g,
  H = i * o - j * n, I = i * p - k * n, J = i * q - l * n, K = j * p - k * o, L = j * q - l * o, M = k * q - l * p, t = 1 / (A * M - B * L + C * K + E * J - F * I + G * H);
  return [(f * M - g * L + h * K) * t, (c * L - b * M - d * K) * t, (o * G - p * F + q * E) * t, (k * F - j * G - l * E) * t, (g * J - e * M - h * I) * t, (a * M - c * J + d * I) * t, (p * C - n * G - q * B) * t, (i * G - k * C + l * B) * t,
    (e * L - f * J + h * H) * t, (b * J - a * L - d * H) * t, (n * F - o * C + q * A) * t, (j * C - i * F - l * A) * t, (f * I - e * K - g * H) * t, (a * K - b * I + c * H) * t, (o * B - n * E - p * A) * t, (i * E - j * B + k * A) * t]; };
export const xf = (m, v) => { const w = m[3] * v[0] + m[7] * v[1] + m[11] * v[2] + m[15]; return [(m[0] * v[0] + m[4] * v[1] + m[8] * v[2] + m[12]) / w, (m[1] * v[0] + m[5] * v[1] + m[9] * v[2] + m[13]) / w, (m[2] * v[0] + m[6] * v[1] + m[10] * v[2] + m[14]) / w]; };
// ---- repeatable randomness: everything in the kit is a function of time and a seed, never of the frame before
export const hash = n => { let x = Math.imul((n | 0) ^ 0x9E3779B9, 0x85EBCA6B); x ^= x >>> 13; x = Math.imul(x, 0xC2B2AE35); x ^= x >>> 16; return (x >>> 0) / 4294967296; };
export const hash2 = (a, b) => hash(Math.imul(a | 0, 73856093) ^ Math.imul(b | 0, 19349663));
export const rng = s => { let a = (s * 7919 + 13) >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
// smooth 1-D noise in -1..1 (value noise with a quintic blend)
export const wob = (t, s = 0) => { const i = Math.floor(t), f = t - i, a = hash2(i, s) * 2 - 1, b = hash2(i + 1, s) * 2 - 1; return a + (b - a) * smoother(f); };
export const wob2 = (t, s = 0) => .67 * wob(t, s) + .33 * wob(t * 2.17 + 5.3, s + 71);
export const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
