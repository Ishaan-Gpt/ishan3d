"""The sound of a film, all of it made here from numbers (only the voices are files): air of each place, steps, cloth, the bee, a small plucked tune that follows it.
build(info, folder of voices) -> stereo float array at 48 kHz."""
import json, os, wave
import numpy as np
SR = 48000
def rng(s): return np.random.default_rng(s)
def noise(n, s): return rng(s).standard_normal(n).astype(np.float32)
def band(x, lo, hi, soft=.25):
    """keeps lo..hi Hz, with soft shoulders"""
    F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); f[0] = 1e-3; a = 1 / (1 + (lo / f) ** (2 / soft * .5)) if lo else 1; b = 1 / (1 + (f / hi) ** (2 / soft * .5)); return np.fft.irfft(F * a * b, len(x)).astype(np.float32)
def norm(x, p=1.): m = np.abs(x).max(); return x / m * p if m > 0 else x
def smooth_noise(n, hz, s):
    k = max(4, int(n / SR * hz) + 4); return np.interp(np.linspace(0, k - 3, n), np.arange(k), rng(s).uniform(-1, 1, k)).astype(np.float32)
def pan(x, p): a = (np.clip(p, -1, 1) + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1)
def room(x, secs, bright, wet, s=5, pre=.008):
    """echo of a place: noise that dies away, darker as it dies"""
    n = int(secs * 1.3 * SR); t = np.arange(n) / SR; ir = np.stack([band(noise(n, s + k), 180, bright) * np.exp(-6.9 * t / secs) for k in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); m = len(x) + n; X = np.fft.rfft(x.mean(1) if x.ndim > 1 else x, m); w = np.stack([np.fft.irfft(X * np.fft.rfft(ir[:, k], m), m) for k in (0, 1)], 1)[:len(x)]; o = x.copy() if x.ndim > 1 else np.stack([x, x], 1) * .707; d = int(pre * SR); o[d:] += w[:-d] * wet; return o.astype(np.float32)
def read(path):
    w = wave.open(path); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; r = w.getframerate(); return np.interp(np.arange(int(len(x) * SR / r)) * r / SR, np.arange(len(x)), x).astype(np.float32)
def line(path):
    """a spoken line, brought to the same loudness as all others"""
    x = read(path); e = np.sqrt(np.convolve(x ** 2, np.ones(1200) / 1200, 'same')); on = e > e.max() * .2; return np.tanh(x * (.125 / max(1e-4, np.sqrt((x[on] ** 2).mean()))) * 1.1) / 1.1
def step(kind, s, hard=1.):
    n = int(.22 * SR); t = np.arange(n) / SR; lo, hi, thud, tail = {'wood': (120, 1500, 95, .030), 'tile': (500, 5200, 140, .016), 'stone': (300, 3200, 110, .022), 'grass': (1200, 7000, 0, .055)}[kind]
    a = band(noise(n, s), lo, hi) * np.exp(-t / tail) * (1 - np.exp(-t / .0012)); a = norm(a) * .7
    if thud: a += np.sin(2 * np.pi * thud * t * (1 - .5 * t)) * np.exp(-t / .035) * .8
    g = int(.045 * SR); b = np.roll(a, g) * .45; b[:g] = 0; return (a + b) * hard
def pluck(f, secs=1.1, s=1, bright=.5):
    """a plucked string: a burst of noise going round in a loop that slowly softens"""
    p = int(SR / f); n = int(secs * SR); b = band(noise(p * 4, s), 60, 900 + 5200 * bright)[:p]; b = b - b.mean(); y = np.empty(n + p, np.float32); y[:p] = b; k = .4 + .1 * bright; dec = .9965
    for i in range(p, n + p, p - 1):
        m = min(p - 1, n + p - i); y[i:i + m] = dec * ((1 - k) * y[i - p:i - p + m] + k * y[i - p + 1:i - p + 1 + m])
    y = y[p:]; t = np.arange(n) / SR; return norm(y) * np.exp(-t / (secs * .33)) * np.minimum(1, (secs - t) / .05)
def bird(s):
    r = rng(s); out = np.zeros(int(1.2 * SR), np.float32); t0 = 0; f = r.uniform(3200, 5200)
    for i in range(r.integers(3, 7)):
        d = r.uniform(.05, .13); n = int(d * SR); t = np.arange(n) / n; w = f * (1 + r.uniform(-.18, .18)) * (1 + r.uniform(-.25, .25) * t + .05 * np.sin(t * 40)); a = int(t0 * SR)
        if a + n > len(out): break
        out[a:a + n] += np.sin(2 * np.pi * np.cumsum(w) / SR) * np.sin(np.pi * t) ** 1.5; t0 += d + r.uniform(.02, .07)
    return out
def bee(path, fps, size=1.):
    """wing beat of a small fat bee, bent by its speed towards and away from the ear, loud when near"""
    p = np.array(path, np.float32); n = int(len(p) / fps * SR); x = np.linspace(0, len(p) - 1, n); d = np.interp(x, np.arange(len(p)), p[:, 1]); q = np.interp(x, np.arange(len(p)), p[:, 2]); on = np.interp(x, np.arange(len(p)), p[:, 3]); k = np.ones(int(.05 * SR)) / int(.05 * SR); v = np.convolve(np.gradient(d) * SR, k, 'same'); on = np.convolve(on, k, 'same')
    f = 196 * (1 - v / 60) * (1 + .035 * smooth_noise(n, 7, 3) + .02 * smooth_noise(n, 23, 4)); ph = 2 * np.pi * np.cumsum(f) / SR; y = sum(np.sin(ph * h + h) * a for h, a in [(1, .55), (2, 1), (3, .62), (4, .42), (5, .22), (6, .16), (8, .07)]); y *= 1 + .22 * smooth_noise(n, 31, 8); return pan(y * on * np.minimum(2.4, .55 / (d + .12)) , np.clip(q * 1.8, -.9, .9))
def tune(info, T):
    """a small walking tune on plucked strings; it goes quiet when the bee sits down, and ends with it"""
    out = np.zeros((int(T * SR) + SR * 2, 2), np.float32); m = info.get('music') or {}; bpm = m.get('bpm', 104); b = 60 / bpm; stop = m.get('stop', 1e9); again = m.get('again', 1e9); end = m.get('end', T); hz = lambda k: 440 * 2 ** ((k - 69) / 12)
    bars = [(50, [62, 66, 69]), (55, [62, 67, 71]), (52, [64, 67, 71]), (57, [61, 64, 69])]; mel = [[(0, 74), (.75, 78), (1.5, 81), (2.5, 78), (3, 76)], [(0, 79), (1, 78), (1.5, 76), (2.5, 74)], [(0, 76), (.75, 79), (1.5, 83), (2.5, 81), (3.5, 79)], [(0, 81), (1, 76), (2, 73), (3, 76)]]; r = rng(3); cache = {}
    def put(t, k, g, p, sec=1.1, br=.5):
        if t < 0 or t > end or stop - .02 < t < again: return
        key = (k, sec, br); y = cache.get(key); y = cache[key] = y if y is not None else pluck(hz(k), sec, k, br); a = int((t + r.uniform(-.006, .006) + .006) * SR); s = pan(y * g * r.uniform(.85, 1.1), p)[:max(0, len(out) - a)]; out[a:a + len(s)] += s
    i = 0; t = m.get('from', 0)
    while t < end:
        root, ch = bars[i % 4]; put(t, root - 12, .50, -.1, 1.6, .25); put(t + 2 * b, root - 5, .38, -.1, 1.4, .25)
        for q in (1, 3): [put(t + q * b + .008 * j, c, .17, .25, .5, .4) for j, c in enumerate(ch)]
        if i % 8 >= m.get('sing', 2): [put(t + q * b, c, .30, -.3 if i % 2 else .1, 1.2, .7) for q, c in mel[i % 4]]
        i += 1; t += 4 * b
    if 'end' in m: [put(end - .001 - .0, k, g, 0, 1.8, .5) for k, g in ((38, .7), (50, .6), (62, .5), (66, .35), (69, .35), (74, .4))]
    return room(out, .9, 5000, .22, 41)
def build(info, folder, tail=.0):
    fps, T = info['fps'], info['dur']; N = int((T + tail) * SR); mix = np.zeros((N, 2), np.float32); report = {}
    def lay(x, t, g=1.):
        a = int(t * SR); s = 0
        if a < 0: s = -a; a = 0
        x = x[s:s + N - a]; mix[a:a + len(x)] += x * g
    by = {}
    for s in info['shots']: by.setdefault(s['act'], []).append(s)
    for ai, (name, shots) in enumerate(by.items()):
        A = info['acts'][name]; t0 = shots[0]['start']; f0 = shots[0]['from']; dur = shots[-1]['start'] + shots[-1]['dur'] - t0; n = int((dur + .5) * SR); at = lambda t: t0 + (t - f0); ramp = np.minimum(1, np.minimum(np.arange(n) / (.10 * SR), (n - np.arange(n)) / (.30 * SR)))[:, None]; bus = np.zeros((n, 2), np.float32)
        def on(x, t, g=1., b=bus, f0=f0, n=n):
            a = int((t - f0) * SR); x = x if x.ndim > 1 else np.stack([x, x], 1) * .707
            if a < 0: x = x[-a:]; a = 0
            x = x[:max(0, n - a)]; b[a:a + len(x)] += x * g
        air = A['air']; w = [noise(n, 100 + ai * 7 + k) for k in (0, 1)]
        if air == 'roof':
            gust = np.interp(np.arange(n), np.linspace(0, len(A['gust']) / fps * SR, len(A['gust'])), A['gust']); g = np.convolve(gust, np.ones(4800) / 4800, 'same'); lay(np.stack([band(x, 90, 520) * .10 * g ** 1.4 + band(x, 500, 1700) * .022 * g ** 2.3 for x in w], 1) * ramp, t0); lay(np.stack([band(x, 40, 160) * .06 for x in w], 1) * ramp, t0)
            fl = band(noise(n, 9), 250, 2600) * np.maximum(0, np.sin(2 * np.pi * np.cumsum(5 + 5 * g) / SR)) ** 6 * np.clip(g - .7, 0, 1) ** 1.3; lay(pan(fl * .30, .25) * ramp, t0)
        elif air == 'room': lay(np.stack([band(x, 40, 300) * .030 for x in w], 1) * ramp, t0); [on(pan(band(noise(int(.03 * SR), 70 + k % 2), 1800, 5200) * np.exp(-np.arange(int(.03 * SR)) / SR / .004), .5), f0 + .3 + k, .035) for k in range(int(dur))]
        elif air == 'garden':
            lay(np.stack([band(x, 900, 5200) * .012 * (1 + .6 * smooth_noise(n, .8, 33 + k)) for k, x in enumerate(w)], 1) * ramp, t0); r = rng(12); [on(pan(bird(200 + k), r.uniform(-.9, .9)), f0 + r.uniform(0, dur), r.uniform(.012, .045)) for k in range(int(dur * 1.1))]
        elif air == 'tiles': lay(np.stack([band(x, 50, 240) * .024 for x in w], 1) * ramp, t0); [on(pan(np.sin(2 * np.pi * np.cumsum(1500 + 900 * np.exp(-np.arange(4800) / 700.)) / SR) * np.exp(-np.arange(4800) / 900.), -.6), f0 + x, .035) for x in (.6, 2.3, 4.9, 7.1)]
        else: lay(np.stack([band(x, 60, 420) * .016 for x in w], 1) * ramp, t0)
        for p in A['people']:
            for k, s in enumerate(p['steps']):
                kind = A['ground'] if A['ground'] != 'mixed' else 'wood'; on(step(kind, 300 + k, 1), s['t'] - .01, (.085 + .11 * min(1, s['len'] / .7)) * (1.5 if s['lift'] > .2 else 1)); on(band(noise(int(.16 * SR), 340 + k), 1500, 5000) * np.hanning(int(.16 * SR)), s['t'] - .2, .010)
            for s in p['seats']: on(band(noise(int(.35 * SR), 390), 300, 2600) * np.hanning(int(.35 * SR)), s - .15, .05); x = np.arange(int(.16 * SR)) / SR; on(np.sign(np.sin(2 * np.pi * np.cumsum(150 + 260 * x) / SR)) * np.hanning(len(x)) * .5 + 0, s + .06, .010)
            for d in p['says']: on(line(os.path.join(folder, d['id'] + '.wav')), d['t'], 1.25)
        for e in A['sound']:
            g = e.get('gain', 1.)
            if 'id' in e: x = line(os.path.join(folder, e['id'] + '.wav')); x = room(pan(band(x, 160, 5200), e.get('pan', 0)), .5, 3500, .30) if e.get('room') else pan(x, e.get('pan', 0)); on(x, e['t'], 1.25 * g)
            elif e['fx'] == 'crate': q = np.arange(int(.35 * SR)) / SR; on(sum(np.sin(2 * np.pi * f * q) * np.exp(-q / d) * a for f, d, a in ((210, .035, 1), (395, .025, .6), (760, .014, .5))) + band(noise(len(q), 5), 500, 4000) * np.exp(-q / .012), e['t'], .30 * g); on(band(noise(int(.25 * SR), 6), 300, 1800) * np.hanning(int(.25 * SR)), e['t'] + .03, .08 * g); on(np.sin(2 * np.pi * 240 * q) * np.exp(-q / .03), e['t'] + .33, .14 * g)
            elif e['fx'] == 'apple': q = np.arange(int(.15 * SR)) / SR; on(np.sin(2 * np.pi * 165 * q) * np.exp(-q / .022) + .4 * band(noise(len(q), 8), 300, 1500) * np.exp(-q / .008), e['t'], .22 * g)
        if air == 'tiles': bus = room(bus, .75, 6500, .42, 11)
        elif air == 'room': bus = room(bus, .38, 4200, .26, 12)
        elif air == 'still': bus = room(bus, .30, 4500, .12, 13)
        elif air == 'roof': bus = room(bus, .5, 2500, .06, 14)
        if A['bee']: b = bee(A['bee'], fps)[:n]; bb = np.zeros_like(bus); bb[:len(b)] = b; bus += (room(bb, .7, 6000, .3, 15) if air == 'tiles' else bb) * .055
        lay(bus * ramp, t0); report[name] = dict(level=float(np.sqrt((bus ** 2).mean())), peak=float(np.abs(bus).max()))
    if info.get('music'):
        m = tune(info, T)[:N]; v = np.abs(mix).mean(1); talk = np.zeros(N, np.float32)
        for name, shots in by.items():
            for p in info['acts'][name]['people']:
                for d in p['says']: a = shots[0]['start'] + d['t'] - shots[0]['from']; w = len(read(os.path.join(folder, d['id'] + '.wav'))) / SR; talk[max(0, int((a - .15) * SR)):int((a + w + .1) * SR)] = 1
        k = int(.25 * SR); talk = np.convolve(talk, np.hanning(k) / np.hanning(k).sum(), 'same'); mix += m * (info['music'].get('gain', .20) * (1 - .55 * talk))[:, None]
    mix = np.tanh(mix * 1.05) / 1.05; fade = int(.05 * SR); mix[:fade // 4] *= np.linspace(0, 1, fade // 4)[:, None]; mix[-fade:] *= np.linspace(1, 0, fade)[:, None]; return mix, report
def write(path, x):
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
