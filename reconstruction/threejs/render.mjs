// Deterministik kare kare Three.js render: headless Chromium (SwiftShader WebGL2) -> PNG -> ffmpeg.
// Kullanım: node render.mjs [--frames a-b|f1,f2,...] [--png DIR] [--out output/render_three_silent.mp4] [--no-mux] [--override JSON]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const TL = JSON.parse(fs.readFileSync(path.join(HERE, 'timeline.json'), 'utf8'));
const NF = TL.video.frame_count, FPS = TL.video.fps;
let frames = [...Array(NF).keys()];
const fr = opt('--frames');
if (fr) frames = fr.includes('-') && !fr.includes(',') ? (([a, b]) => { const o = []; for (let i = a; i <= b; i++) o.push(i); return o; })(fr.split('-').map(Number)) : fr.split(',').map(Number);
const pngDir = opt('--png');
const outSilent = path.resolve(ROOT, opt('--out', 'output/render_three_silent.mp4'));
const full = !fr;

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.otf': 'font/otf' };
const routes = (u) => {
  if (u === '/' || u === '/index.html') return path.join(HERE, 'index.html');
  if (u === '/params.json') return path.join(ROOT, 'reconstruction/scenes/params.json');
  if (u === '/font/caption.otf') return TL.font_file;
  if (u.startsWith('/three/')) return path.join(HERE, 'node_modules/three/build', path.basename(u));
  const p = path.join(HERE, path.normalize(u).replace(/^([/\\])+/, ''));
  return p.startsWith(HERE) ? p : null;
};
const server = http.createServer((req, res) => {
  const p = routes(decodeURIComponent(req.url.split('?')[0]));
  if (!p || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 720, height: 1280 } });
page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.error('[page]', m.text()); });
page.on('pageerror', e => console.error('[pageerror]', e.message));
await page.goto(`http://127.0.0.1:${port}/`);
const info = await page.evaluate(() => window.READY);
if (opt('--override')) await page.evaluate((o) => { window.R.overrides = o; }, JSON.parse(opt('--override'))); // yalnız ölçüm denemeleri
const gl = await page.evaluate(() => { const g = R.renderer.getContext(); const d = g.getExtension('WEBGL_debug_renderer_info'); return { version: g.getParameter(g.VERSION), renderer: d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER) }; });
console.log('hazır', info, gl);

let ff = null;
if (!pngDir) {
  ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-c:v', 'png', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', String(FPS), outSilent], { stdio: ['pipe', 'inherit', 'inherit'] });
} else fs.mkdirSync(pngDir, { recursive: true });
const t0 = Date.now();
const shotLog = [];
for (const [i, f] of frames.entries()) {
  const url = await page.evaluate(([f, mk]) => mk ? R.renderMask(f) : R.renderFrame(f), [f, args.includes('--mask')]);
  const buf = Buffer.from(url.slice(url.indexOf(',') + 1), 'base64');
  if (pngDir) fs.writeFileSync(path.join(pngDir, `t_${String(f).padStart(6, '0')}.png`), buf);
  else if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
  const si = await page.evaluate(() => R.shotInfo());
  if (!shotLog.length || shotLog[shotLog.length - 1].si !== si.si) shotLog.push({ ...si, first_frame: f });
  if (i % 100 === 0) console.log(`kare ${f} (${i + 1}/${frames.length}) ${((Date.now() - t0) / 1000).toFixed(1)}s`);
}
const tRender = (Date.now() - t0) / 1000;
if (ff) { ff.stdin.end(); await new Promise(r => ff.on('close', r)); }
await browser.close(); server.close();
console.log(`render ${frames.length} kare ${tRender.toFixed(1)}s`);
if (full && !args.includes('--no-mux')) {
  const outAv = outSilent.replace('_silent', '');
  await new Promise((res, rej) => spawn('ffmpeg', ['-y', '-v', 'error', '-i', outSilent, '-i', path.join(ROOT, 'input/reference.mp4'), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'copy', '-shortest', outAv], { stdio: 'inherit' }).on('close', c => c ? rej(c) : res()));
  const three = JSON.parse(fs.readFileSync(path.join(HERE, 'node_modules/three/package.json'), 'utf8')).version;
  const log = { renderer: 'three.js', three_version: three, browser: 'playwright chromium (headless)', webgl: gl, frames: frames.length,
    render_seconds: +tRender.toFixed(1), sec_per_frame: +(tRender / frames.length).toFixed(3),
    outputs: { silent: path.relative(ROOT, outSilent), with_reference_audio: path.relative(ROOT, outAv) }, shots: shotLog };
  fs.writeFileSync(path.join(HERE, 'render_log.json'), JSON.stringify(log, null, 1));
  console.log('yazıldı', log.outputs);
}
