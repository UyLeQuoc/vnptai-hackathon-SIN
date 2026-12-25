#!/usr/bin/env node
// Photographs the film frame by frame in headless Chrome, at twice the size, and encodes it with ffmpeg.
//   node video/pitch/render.mjs still 1.5,7.6,20 [--dsf 1]            pictures in <work>/stills
//   node video/pitch/render.mjs film out.mp4 [--fps 60] [--jobs 6] [--dsf 2] [--from 0 --to 20] [--silent]
// --sub 4 takes four exposures over half a frame and averages them, which gives the motion blur of a real shutter.
//   node video/pitch/render.mjs marks                                  writes <work>/assets/marks.json for score.py
// ST_PITCH is the work folder (assets/timeline.json, assets/mix.wav); ST_THREE is the folder of the three package.
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import http from 'node:http'; import os from 'node:os'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.resolve(HERE, '../..'), WORK = process.env.ST_PITCH ?? path.join(os.tmpdir(), 'st-pitch'), THREE = process.env.ST_THREE ?? path.join(os.tmpdir(), 'st-film/node_modules/three'), [mode, arg] = process.argv.slice(2);
const opt = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : process.argv[i + 1]; }, has = (k) => process.argv.includes('--' + k), FPS = +opt('fps', 60), DSF = +opt('dsf', mode === 'film' ? 2 : 1), wait = (ms) => new Promise((r) => setTimeout(r, ms));
const TYPE = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2' }; fs.mkdirSync(path.join(WORK, 'stills'), { recursive: true });
const server = http.createServer((req, res) => { const u = decodeURIComponent(new URL(req.url, 'http://x').pathname), f = u.startsWith('/three/') ? path.join(THREE, u.slice(7)) : u.startsWith('/assets/') ? path.join(WORK, u) : /^\/(prototype|engine)\//.test(u) ? path.join(ROOT, u) : path.join(HERE, u === '/' ? 'index.html' : u); fs.readFile(f, (e, d) => { res.writeHead(e ? 404 : 200, { 'content-type': TYPE[path.extname(f)] ?? 'application/octet-stream', 'cache-control': 'no-store' }); res.end(e ? '' : d); }); });
await new Promise((r) => server.listen(0, '127.0.0.1', r)); const port = server.address().port;
const open = async () => {
  const dbg = 9700 + Math.floor(Math.random() * 9000), prof = fs.mkdtempSync(path.join(os.tmpdir(), 'st-p-')), c = spawn(process.env.CHROME_BIN ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--no-first-run', '--hide-scrollbars', '--enable-gpu', '--use-angle=metal', '--ignore-gpu-blocklist', '--disable-gpu-vsync', '--disable-frame-rate-limit', '--disable-lcd-text', '--force-color-profile=srgb', `--remote-debugging-port=${dbg}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' }); let tab;
  for (let i = 0; i < 100 && !tab; i++) { await wait(120); try { tab = (await (await fetch(`http://127.0.0.1:${dbg}/json`)).json()).find((t) => t.type === 'page'); } catch {} }
  const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; }); let id = 0; const pend = new Map();
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { pend.get(d.id)(d.result ?? { error: d.error }); pend.delete(d.id); } else if (d.method === 'Runtime.exceptionThrown') console.log('page:', d.params.exceptionDetails.exception?.description?.slice(0, 600) ?? d.params.exceptionDetails.text); else if (d.method === 'Runtime.consoleAPICalled') console.log('page:', d.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 400)); };
  const send = (method, params = {}) => new Promise((r) => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); }), ev = async (e) => { const r = await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? 'page error'); return r.result.value; };
  await send('Runtime.enable'); await send('Page.enable'); await send('Emulation.setDeviceMetricsOverride', { width: 1920, height: 1080, deviceScaleFactor: DSF, mobile: false }); await send('Page.navigate', { url: `http://127.0.0.1:${port}/` });
  for (let i = 0; i < 300; i++) { await wait(100); const r = await ev('window.ready').catch(() => null); if (r) break; if (i === 299) throw new Error('the page never got ready'); }
  const shot = async (t, format = 'jpeg') => { await ev(`draw(${t})`); const r = await send('Page.captureScreenshot', { format, ...(format === 'jpeg' ? { quality: 96 } : {}), optimizeForSpeed: true }); return Buffer.from(r.data, 'base64'); };
  return { ev, shot, close: async () => { ws.close(); c.kill(); await wait(200); fs.rmSync(prof, { recursive: true, force: true, maxRetries: 5 }); } };
};
try {
  if (mode === 'marks') { const p = await open(), m = await p.ev('window.marks'); fs.writeFileSync(path.join(WORK, 'assets/marks.json'), JSON.stringify(m, null, 1)); console.log(JSON.stringify(m)); await p.close(); }
  else if (mode === 'still') { const p = await open(); for (const t of arg.split(',')) { const t0 = Date.now(), b = await p.shot(+t, opt('format', 'jpeg')); fs.writeFileSync(path.join(WORK, 'stills', (+t).toFixed(2).padStart(6, '0') + '.jpg'), b); if (has('time')) console.log(t, Date.now() - t0, 'ms', b.length); } await p.close(); }
  else {
    const jobs = +opt('jobs', 6), end = JSON.parse(fs.readFileSync(path.join(WORK, 'assets/timeline.json'), 'utf8')).duration, a = Math.round(+opt('from', 0) * FPS), b = Math.round(+opt('to', end) * FPS), size = Math.ceil((b - a) / jobs), t0 = Date.now(), parts = [], [w, h] = opt('size', '1920x1080').split('x'), sub = +opt('sub', 1); let done = 0;
    await Promise.all([...Array(jobs).keys()].map(async (j) => {
      const f0 = a + j * size, f1 = Math.min(b, f0 + size); if (f0 >= f1) return; const out = path.join(WORK, `part${j}.mkv`); parts[j] = out;
      const enc = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(FPS * sub), '-i', '-', '-vf', `scale=${w}:${h}:flags=lanczos:in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p${sub > 1 ? `,tmix=frames=${sub},select='eq(mod(n,${sub}),${sub - 1})',setpts=N/${FPS}/TB` : ''}`, '-r', String(FPS), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '6', out], { stdio: ['pipe', 'inherit', 'inherit'] }), p = await open();
      for (let f = f0; f < f1; f++) { for (let q = 0; q < sub; q++) { const pic = await p.shot((f + q / sub / 2) / FPS); if (!enc.stdin.write(pic)) await new Promise((r) => enc.stdin.once('drain', r)); } if (++done % 600 === 0) console.log(done, 'of', b - a, Math.round((Date.now() - t0) / 1000), 's'); }
      enc.stdin.end(); await new Promise((r) => enc.on('close', r)); await p.close();
    }));
    const list = path.join(WORK, 'parts.txt'); fs.writeFileSync(list, parts.filter(Boolean).map((p) => `file '${p}'`).join('\n')); const audio = path.join(WORK, 'assets/mix.wav'), snd = fs.existsSync(audio) && !has('silent');
    const e = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, ...(snd ? ['-ss', String(a / FPS), '-i', audio] : []), '-c:v', 'libx264', '-preset', opt('preset', 'slow'), '-crf', opt('crf', '16'), '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', ...(snd ? ['-c:a', 'aac', '-b:a', '256k', '-shortest'] : []), '-movflags', '+faststart', arg], { stdio: 'inherit' }); await new Promise((r) => e.on('close', r)); console.log('done', Math.round((Date.now() - t0) / 1000), 's', arg);
  }
} finally { server.close(); setTimeout(() => process.exit(0), 400); }
