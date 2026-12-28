"""One small container for the kit's data: JSON header, then arrays; gzip outside. Read by kit/src/base.js."""
import gzip, json
import numpy as np
def pack(path, meta, arrays):
    head, blob, at = [], [], 0
    for name, a in arrays.items():
        a = np.ascontiguousarray(a); t = {'float32': 'f4', 'int16': 'i2', 'uint16': 'u2', 'uint32': 'u4', 'uint8': 'u1', 'int8': 'i1'}[a.dtype.name]; b = a.tobytes(); b += b'\0' * (-len(b) % 4)
        head.append({'name': name, 'type': t, 'at': at, 'count': int(a.size)}); blob.append(b); at += len(b)
    h = json.dumps({'meta': meta, 'arrays': head}, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
    with open(path, 'wb') as raw, gzip.GzipFile('', 'wb', 9, raw, mtime=0) as f: f.write(np.uint32(len(h)).tobytes()); f.write(h); [f.write(b) for b in blob]
