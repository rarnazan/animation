import { createRequire } from 'node:module'; import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path';
const require = createRequire(import.meta.url); const { chromium } = require('playwright');
const HERE = path.dirname(new URL(import.meta.url).pathname), ROOT = path.resolve(HERE, '../..');
const TL = JSON.parse(fs.readFileSync(path.join(HERE, 'timeline.json')));
const P = JSON.parse(fs.readFileSync(path.join(ROOT, 'reconstruction/scenes/params.json')));
const srv = http.createServer((q, s) => { let u = decodeURIComponent(q.url.split('?')[0]); let p = u === '/' ? path.join(HERE, 'index.html') : u === '/params.json' ? path.join(ROOT, 'reconstruction/scenes/params.json') : u === '/font/caption.otf' ? TL.font_file : u.startsWith('/three/') ? path.join(HERE, 'node_modules/three/build', path.basename(u)) : path.join(HERE, u); if (!fs.existsSync(p)) { s.writeHead(404); return s.end(); } s.writeHead(200, { 'Content-Type': p.endsWith('.js') ? 'text/javascript' : p.endsWith('.html') ? 'text/html' : 'application/octet-stream' }); fs.createReadStream(p).pipe(s); });
await new Promise(r => srv.listen(0, r));
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const pg = await b.newPage(); await pg.goto(`http://127.0.0.1:${srv.address().port}/`); await pg.evaluate(() => window.READY);
for (const s of P.shots) { await pg.evaluate(f => R.renderFrame(f, { raw: true }), s.start_frame); const i = await pg.evaluate(() => R.shotInfo()); console.log(s.id, s.proxy_kind, i.gain.map(x => x.toFixed(2)).join(','), 'Dc', i.Dc.toFixed(2), 'Dsph', i.Dsph.toFixed(1), 'yF', i.yFloor.toFixed(2)); }
await b.close(); srv.close();
