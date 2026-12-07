// cizgi.mjs — çizgi animasyon sahnelerini kare kare yakalar (Playwright Chromium; yoksa puppeteer-core + CHROME_PATH).
import { createRequire } from 'node:module';
import fs from 'node:fs'; import path from 'node:path'; import { spawn, execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { startServer } from './serve.mjs';
const require = createRequire(import.meta.url);
const here = path.dirname(fileURLToPath(import.meta.url));
const args = Object.fromEntries(process.argv.slice(3).map(a => a.replace(/^--/, '').split(/=(.*)/s)).map(([k, v]) => [k, v ?? '1']));
const story = process.argv[2];
const SD = path.join(here, '..', 'stories', story), OUT = path.join(SD, 'out'); fs.mkdirSync(OUT, { recursive: true });
const scale = +(args.scale || 1);
const { server, port } = await startServer();
// Theatre.js çekirdeğini tarayıcı için tek dosyaya paketle (bir kere)
if (!fs.existsSync(path.join(here, 'vendor', 'theatre-core.js'))) execFileSync('npx', ['esbuild', 'vendor/theatre-entry.js', '--bundle', '--format=esm', '--minify', '--outfile=vendor/theatre-core.js'], { cwd: here, stdio: 'inherit' });
let browser, page;
try {                                   // önce Playwright (bulut ortamı), yoksa puppeteer-core + Chrome
  const { chromium } = require('playwright');
  browser = await chromium.launch({ args: ['--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'] });
  page = await browser.newPage({ viewport: { width: 540, height: 960 } });
} catch (e) {
  const { findChrome } = await import('./chrome.mjs'); const puppeteer = (await import('puppeteer-core')).default;
  browser = await puppeteer.launch({ executablePath: findChrome(), headless: true }); page = await browser.newPage(); await page.setViewport({ width: 540, height: 960 });
}
page.on('pageerror', e => console.log('PAGEERROR', e.message));
page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('CONSOLE', m.text()); });
await page.goto(`http://127.0.0.1:${port}/engine/cizgi.html?story=${story}&capture=1&scale=${scale}${args.q ? '&' + args.q : ''}`, { waitUntil: 'load' });
await page.waitForFunction(() => window.__ready, null, { timeout: 300000 });
const meta = await page.evaluate(() => window.__meta);
fs.mkdirSync(path.join(SD, 'audio'), { recursive: true });
fs.writeFileSync(path.join(SD, 'audio', 'cues.json'), JSON.stringify({ DUR: meta.DUR, cues: meta.CUES }, null, 1));
if (args.cues) { console.log('cues written'); await browser.close(); server.close(); process.exit(0); }
const grab = async t => {
  const url = await page.evaluate(async t => { await window.render(t); return document.getElementById('out').toDataURL('image/png'); }, t);
  return Buffer.from(url.slice(url.indexOf(',') + 1), 'base64');
};
if (args.stills) {
  const times = args.stills.split(',').map(Number);
  const dir = path.join(OUT, 'stills'); fs.mkdirSync(dir, { recursive: true });
  const files = [];
  for (const t of times) { const f = path.join(dir, `s_${t.toFixed(2)}.png`); fs.writeFileSync(f, await grab(t)); files.push(f); }
  const sheet = path.join(OUT, args.name || 'stills.jpg');
  const ins = files.flatMap(f => ['-i', f]);
  const filt = files.length === 1 ? 'scale=360:640' : files.map((_, i) => `[${i}:v]scale=360:640[v${i}]`).join(';') + ';' + files.map((_, i) => `[v${i}]`).join('') + `hstack=inputs=${files.length}`;
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...ins, '-filter_complex', filt, '-q:v', '3', sheet]);
  console.log('sheet', sheet);
} else {
  const FPS = meta.FPS, from = +(args.from || 0), to = +(args.to || meta.DUR), N = Math.round((to - from) * FPS);
  const name = args.name || meta.NAME + (scale !== 1 ? `_x${scale}` : '');
  const silent = path.join(OUT, name + '_video.mp4');
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'png', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', String(args.crf || 18), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', silent], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t1 = Date.now();
  for (let i = 0; i < N; i++) {
    const buf = await grab(from + i / FPS);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 60 === 0) console.log(`frame ${i}/${N}  ${((Date.now() - t1) / 1000).toFixed(0)} s`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r));
  const mix = path.join(SD, 'audio', 'mix.wav'); const final = path.join(OUT, name + '.mp4');
  if (fs.existsSync(mix)) { execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', silent, '-ss', String(from), '-t', String(to - from), '-i', mix, '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', final]); fs.unlinkSync(silent); }
  else fs.renameSync(silent, final);
  console.log('->', final, ((Date.now() - t1) / 1000).toFixed(0), 's');
}
await browser.close(); server.close();
