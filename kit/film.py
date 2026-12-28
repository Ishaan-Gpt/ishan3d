"""Draws a film from films/NAME.js, in parts that can be stopped and taken up again, and gives it its sound.
  python film.py bee                         the whole film, 1280x720, into out/bee.mp4
  python film.py bee --preview               small and rough, within a minute or two
  python film.py bee --only room2 --size 1920x1080 --slices 12
Pictures already drawn are kept in out/NAME_frames; delete that folder (or give --fresh) after changing a scene."""
import argparse, concurrent.futures as cf, glob, json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from page import Page
def part(a):
    q, jobs, folder, tag = a; done = 0; t0 = time.time()
    with Page(quiet=True) as p:
        for i, t in jobs:
            f = os.path.join(folder, '%05d.jpg' % i)
            if os.path.exists(f): continue
            p.run('play', 'frame', {**q, 't': t}); p.save(f + '.part.jpg', .96); os.replace(f + '.part.jpg', f); done += 1
            if done % 20 == 0: print('%s  frame %d  %.1f s each' % (tag, i, (time.time() - t0) / done), flush=True)
    return done
def borrowed(info, sound):
    """A clip cut out of another film keeps that film's sound; a slowed shot has it slowed, and so deeper, too."""
    import numpy as np, wave
    SR = sound.SR; mix = np.zeros((int(info['dur'] * SR), 2), np.float32); src = {}
    for s, o in zip(info['shots'], info['soundOf']):
        if o['film'] not in src:
            with Page(quiet=True) as p: i2 = p.run('play', 'info', {'film': o['film']})
            i2['music'] = None; src[o['film']] = sound.build(i2, 'films/' + o['film'])[0]
        x = src[o['film']]; n = int(s['dur'] * SR); at = (o['at'] + np.arange(n) / SR * s['rate']) * SR; at = np.minimum(at, len(x) - 2); a = at.astype(int); f = (at - a)[:, None]; y = x[a] * (1 - f) + x[a + 1] * f
        ramp = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (.12 * SR)); b = int(s['start'] * SR); m = min(n, len(mix) - b); mix[b:b + m] += (y * ramp[:, None])[:m]
    return mix, {'from': sorted(src)}
def main():
    a = argparse.ArgumentParser(); a.add_argument('film'); a.add_argument('--size', default='1280x720'); a.add_argument('--slices', type=int, default=8); a.add_argument('--jobs', type=int, default=0); a.add_argument('--only'); a.add_argument('--preview', action='store_true'); a.add_argument('--fresh', action='store_true'); a.add_argument('--every', type=int, default=1); a.add_argument('--out'); a.add_argument('--voices'); a.add_argument('--sound-only', action='store_true'); a.add_argument('--crf', type=int, default=17); o = a.parse_args()
    if o.preview: o.size, o.slices, o.every = '480x270', 2, 2
    w, h = map(int, o.size.split('x')); name = o.film + ('_preview' if o.preview else '') + ('_' + o.only.replace(',', '_') if o.only else ''); folder = 'out/' + name + '_frames'; voices = o.voices or 'films/' + o.film
    if o.fresh and os.path.isdir(folder): shutil.rmtree(folder)
    os.makedirs(folder, exist_ok=True)
    with Page(quiet=True) as p: info = p.run('play', 'info', {'film': o.film})
    fps = info['fps']; json.dump(info, open('out/' + name + '_info.json', 'w')); n = round(info['dur'] * fps); groups = {}; idx = []
    for s in info['shots']:
        if o.only and s['id'] not in o.only.split(','): continue
        for i in range(round(s['start'] * fps), round((s['start'] + s['dur']) * fps)):
            if i % o.every == 0: groups.setdefault(s['act'], []).append((i, (i + 1e-4) / fps)); idx.append(i)
    J = o.jobs or max(1, min(4, os.cpu_count() or 2)) if os.name != 'nt' else o.jobs or 2; parts = []; t0 = time.time()
    if not o.sound_only:
        for k, g in groups.items():   # each process stays with one scene, because people have to be dressed only once
            g = [x for x in g if not os.path.exists(os.path.join(folder, '%05d.jpg' % x[0]))]; size = 60 if not o.preview else 40
            for c in range(0, len(g), size): parts.append(({'film': o.film, 'w': w, 'h': h, 'N': o.slices}, g[c:c + size], folder, k))
        if parts:
            with cf.ProcessPoolExecutor(J) as ex: print('drew', sum(ex.map(part, parts)), 'pictures in %.0f s' % (time.time() - t0), flush=True)
    import sound
    x, rep = borrowed(info, sound) if info.get('soundOf') else sound.build(info, voices); wav = 'out/' + name + '.wav'
    if o.only: a0 = min(s['start'] for s in info['shots'] if s['id'] in o.only.split(',')); x = x[int(a0 * sound.SR):int((a0 + len(idx) * o.every / fps) * sound.SR)]
    sound.write(wav, x); print('sound', json.dumps(rep))
    if o.sound_only: return print(wav)
    lst = 'out/' + name + '.txt'; open(lst, 'w').write(''.join("file '%s'\nduration %.6f\n" % (os.path.abspath(os.path.join(folder, '%05d.jpg' % i)), o.every / fps) for i in idx if os.path.exists(os.path.join(folder, '%05d.jpg' % i))))
    out = o.out or 'out/' + name + '.mp4'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-r', str(fps / o.every), '-c:v', 'libx264', '-preset', 'slow' if not o.preview else 'fast', '-crf', str(o.crf), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True); print(out, '%.1f MB' % (os.path.getsize(out) / 1e6), '%.1f s of film' % (len(idx) * o.every / fps))
if __name__ == '__main__': main()
