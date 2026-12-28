// Reads the packed base (one gzip file: a JSON header, then plain number arrays). Works in the browser and in node.
const TY = { f4: Float32Array, i2: Int16Array, u2: Uint16Array, u4: Uint32Array, u1: Uint8Array, i1: Int8Array };
export async function loadBase(url) {
  let raw; if (typeof window === 'undefined') { const fs = await import('fs'), z = await import('zlib'); raw = z.gunzipSync(fs.readFileSync(url)); raw = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length); }
  else { const r = await fetch(url); if (!r.ok) throw Error(url + ' ' + r.status); raw = await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); }
  return unpack(raw);
}
export function unpack(raw) { const n = new Uint32Array(raw, 0, 1)[0], H = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, n))), o0 = 4 + n + (4 - n % 4) % 4 + 0, A = {}; for (const a of H.arrays) A[a.name] = new TY[a.type](raw, o0 + a.at, a.count); return { ...H.meta, A }; }
