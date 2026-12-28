// The body under the clothes, from plain sliders (sex, age, muscle, weight, ancestry, ...): node bodies.mjs KITDIR JOBS.json OUTDIR   writes OUTDIR/sh_NAME.f32
import { pathToFileURL } from 'url'; import fs from 'fs'; import path from 'path';
const [kit, jobs, out] = process.argv.slice(2), u = f => pathToFileURL(path.resolve(kit, f)).href;
const { loadBase } = await import(u('src/base.js')), { Shaper } = await import(u('src/shape.js'));
const s = new Shaper(await loadBase(path.resolve(kit, 'base/human.hm.gz')));
for (const [name, body] of Object.entries(JSON.parse(fs.readFileSync(jobs === "-" ? 0 : jobs)))) fs.writeFileSync(path.join(out, 'sh_' + name + '.f32'), Buffer.from(s.sliders(body).buffer));
