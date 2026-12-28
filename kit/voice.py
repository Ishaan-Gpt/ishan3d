"""Spoken lines with the exact time of every sound, made offline. Model: Kokoro-82M v1.0 (Apache-2.0), dictionary: misaki (Apache-2.0).
    python voice.py lines.json OUTDIR     lines.json: {"id": {"text": "...", "voice": "af_heart", "speed": 1.0}, ...}
Writes OUTDIR/<id>.wav and OUTDIR/voices.json ({id: {dur, phones:[[sound, from, to, stressed]], words:[[from, to, word, stress]], file}}).
A word can be spelled in sounds between slashes: /hˈɛlO/. Needs: pip install onnxruntime numpy   (models are fetched once into ~/.cache/human-mesh)"""
import json, os, re, sys, urllib.request, wave, zipfile, io
import numpy as np
HOME = os.environ.get('HUMAN_MESH_VOICE') or os.path.join(os.path.expanduser('~'), '.cache', 'human-mesh', 'voice'); HF = 'https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX-timestamped/resolve/main/'
LAG = .055   # the model's own times run this much behind its sound (measured: loudness against the sounds that should be loud, checks/voice)
def need(name, url=None):
    p = os.path.join(HOME, os.path.basename(name))
    if not os.path.exists(p):
        os.makedirs(HOME, exist_ok=True); print('fetching', name); tmp = p + '.part'; urllib.request.urlretrieve(url or HF + name, tmp); os.replace(tmp, p)
    return p
def lexicon():
    out = {}
    for n in ('us_silver.json', 'us_gold.json'):
        p = os.path.join(HOME, n)
        if not os.path.exists(p):
            info = json.load(urllib.request.urlopen('https://pypi.org/pypi/misaki/0.9.4/json')); u = next(f['url'] for f in info['urls'] if f['filename'].endswith('.whl')); z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(u).read())); os.makedirs(HOME, exist_ok=True)
            for m in ('us_silver.json', 'us_gold.json'): open(os.path.join(HOME, m), 'wb').write(z.read('misaki/data/' + m))
        out.update(json.load(open(p, encoding='utf8')))
    return out
WEAK = {'a': 'ɐ', 'the': 'ðə', 'to': 'tə', 'and': 'ænd', 'of': 'ʌv', 'for': 'fɔɹ', 'an': 'ɐn', 'i': 'I', "i'm": 'Im', 'you': 'ju', 'it': 'ɪt', 'is': 'ɪz', 'at': 'æt', 'in': 'ɪn', 'on': 'ɔn', 'he': 'hi', 'she': 'ʃi', 'my': 'mI', 'was': 'wʌz', 'that': 'ðæt', 'so': 'sˌO', 'me': 'mi', 'we': 'wi', 'your': 'jʊɹ'}
def spell(word, lex):
    w = word.lower()
    if w in WEAK: return WEAK[w]
    for c in (word, w, w.capitalize()):
        if c in lex: v = lex[c]; return v if isinstance(v, str) else (v.get('DEFAULT') or next(x for x in v.values() if x))
    if w.endswith("'s") or w.endswith('s'):
        r = spell(w[:-2] if w.endswith("'s") else w[:-1], lex); return r + ('ɪz' if r[-1] in 'szʃʒʧʤ' else 's' if r[-1] in 'ptkfθ' else 'z')
    if w.endswith('ed'): r = spell(w[:-1] if w[:-1] in lex else w[:-2], lex); return r + ('ᵻd' if r[-1] in 'td' else 't' if r[-1] in 'pkfθsʃʧ' else 'd')
    if w.endswith('ing'): return spell(w[:-3] if w[:-3] in lex else w[:-3] + 'e', lex) + 'ɪŋ'
    raise SystemExit(f'no sounds for "{word}": write it as /sounds/')
def phonemes(text, lex):   # [(sounds, word)] with punctuation kept
    return [(t[1:-1], t) if t[0] == '/' else (spell(t, lex), t) if re.match(r"[\w']", t) else (t, '') for t in re.findall(r"/[^/]+/|[A-Za-z][A-Za-z']*|[.,!?;:—…]", text)]
def make(lines, out):
    import onnxruntime as ort
    lex = lexicon(); vocab = json.load(open(need('tokenizer.json'), encoding='utf8'))['model']['vocab']; o = ort.SessionOptions(); o.intra_op_num_threads = os.cpu_count() or 4
    s = ort.InferenceSession(need('onnx/model_fp16.onnx'), o, providers=['CPUExecutionProvider']); names = [i.name for i in s.get_inputs()]; os.makedirs(out, exist_ok=True); res = {}; path = os.path.join(out, 'voices.json')
    if os.path.exists(path): res = json.load(open(path, encoding='utf8'))
    for id_, l in lines.items():
        ws, chars, owner = phonemes(l['text'], lex), [], []
        for k, (p, w) in enumerate(ws):
            if chars and w: chars.append(' '); owner.append(-1)
            for c in p:
                if c in vocab: chars.append(c); owner.append(k)
        ids = [0] + [vocab[c] for c in chars] + [0]; v = np.fromfile(need('voices/' + l.get('voice', 'af_heart') + '.bin'), np.float32).reshape(-1, 1, 256)[len(ids) - 2]
        feed = dict(zip(names, [np.array([ids], np.int64), v.astype(np.float32), np.array([l.get('speed', 1.0)], np.float32)])); got = s.run(None, feed); wavs = np.asarray(got[0]).reshape(-1).astype(np.float32); d = np.asarray(got[1]).reshape(-1).astype(float)
        t = np.concatenate([[0], np.cumsum(d)]) * (len(wavs) / 24000 / d.sum()); lead = t[1]; a0 = max(0, int((lead - .03 - LAG) * 24000)); wavs = wavs[a0:]; t = np.maximum(0, t - a0 / 24000 - LAG)
        ph, words, stress, held = [], {}, 0, None
        for i, c in enumerate(chars):
            a, b = float(t[i + 1]), float(t[i + 2])
            if c in 'ˈˌ': stress = 2 if c == 'ˈ' else 1; held = a; continue   # the time of a stress mark is part of the vowel after it
            if held is not None: a, held = held, None
            vowel = c in 'ɑɐaæʌɔoOQʊuɛeAIWYiɪᵻəɜɚ'; ph.append([c, round(a, 4), round(b, 4), 1 if stress == 2 and vowel else 0])
            if owner[i] >= 0 and ws[owner[i]][1]:
                w = words.setdefault(owner[i], [a, b, ws[owner[i]][1], .22]); w[1] = b
                if stress and vowel: w[3] = 1. if stress == 2 else .5
            if vowel: stress = 0
        ph = [p for p in ph if p[0]]; end = max([p[2] for p in ph if p[0] not in '.,!?;:—… '] or [0]); cut = wavs[:int((end + .35) * 24000)]; k = min(len(cut), 2400); cut[-k:] *= np.linspace(1, 0, k); peak = np.abs(cut).max() or 1
        with wave.open(os.path.join(out, id_ + '.wav'), 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(24000); f.writeframes((np.clip(cut / peak * .8, -1, 1) * 32767).astype('<i2').tobytes())
        res[id_] = {'dur': round(end, 3), 'phones': ph, 'words': [[round(w[0], 3), round(w[1], 3), w[2], w[3]] for w in words.values()], 'file': id_ + '.wav', 'text': l['text']}; print(id_, round(end, 2), 's', ''.join(chars))
    json.dump(res, open(path, 'w', encoding='utf8'), ensure_ascii=False); return res
if __name__ == '__main__': make(json.load(open(sys.argv[1], encoding='utf8')), sys.argv[2])
