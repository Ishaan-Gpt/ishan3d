window.run = async (mod, fn, q) => { const m = await import('./' + mod + '.js'); return await m[fn](q || {}); };
window.up = true;
