#!/usr/bin/env node
// Draws the film in headless Chrome and encodes it with ffmpeg.
//   node video/film3d/render.mjs still 1.5,7.6,20   [--w 960] [--n 16] [--clean]   pictures in <work>/stills
//   node video/film3d/render.mjs plates plates.json --w 1920 --clean             clean pictures for the slides
//   node video/film3d/render.mjs film out.mp4       [--fps 30] [--n 20] [--jobs 3] [--from 0 --to 90]
// ST_FILM is the work folder: node_modules/three and assets/ live there, outside the repository.
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import http from 'node:http'; import os from 'node:os'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), WORK = process.env.ST_FILM ?? path.join(os.tmpdir(), 'st-film'), [mode, arg] = process.argv.slice(2);
const opt = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : process.argv[i + 1]; }, has = (k) => process.argv.includes('--' + k);
const W = +opt('w', mode === 'film' ? 1920 : 960), H = W * 9 / 16, N = +opt('n', mode === 'film' ? 20 : 12), FPS = +opt('fps', 30), CH = process.env.CHROME_BIN ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const wait = (ms) => new Promise((r) => setTimeout(r, ms)), TYPE = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.png': 'image/png' }, enc = {};
fs.mkdirSync(path.join(WORK, 'stills'), { recursive: true });
const body = (req) => new Promise((ok) => { const a = []; req.on('data', (d) => a.push(d)); req.on('end', () => ok(Buffer.concat(a))); });
const server = http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x');
  if (u.pathname === '/frame') { const b = await body(req), p = enc[u.searchParams.get('job')]; if (!p.stdin.write(b)) await new Promise((r) => p.stdin.once('drain', r)); return res.end(); }
  if (u.pathname === '/still') { const b = await body(req), f = path.join(WORK, 'stills', u.searchParams.get('name') + '.png'), p = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${u.searchParams.get('w')}x${u.searchParams.get('h')}`, '-i', '-', '-vf', 'vflip', '-frames:v', '1', f], { stdio: ['pipe', 'inherit', 'inherit'] }); p.stdin.end(b); await new Promise((r) => p.on('close', r)); return res.end(); }
  const f = u.pathname.startsWith('/three/') ? path.join(WORK, 'node_modules', u.pathname) : u.pathname.startsWith('/assets/') ? path.join(WORK, u.pathname) : path.join(HERE, u.pathname === '/' ? 'index.html' : u.pathname);
  fs.readFile(f, (e, d) => { res.writeHead(e ? 404 : 200, { 'content-type': TYPE[path.extname(f)] ?? 'application/octet-stream', 'cache-control': 'no-store' }); res.end(e ? '' : d); });
}); await new Promise((r) => server.listen(0, '127.0.0.1', r)); const port = server.address().port;
const open = async () => {
  const dbg = 9700 + Math.floor(Math.random() * 2000), prof = fs.mkdtempSync(path.join(os.tmpdir(), 'st-3d-')), c = spawn(CH, ['--headless=new', '--no-first-run', '--enable-gpu', '--use-angle=metal', '--ignore-gpu-blocklist', '--disable-gpu-vsync', '--disable-frame-rate-limit', `--remote-debugging-port=${dbg}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' }); let tab;
  for (let i = 0; i < 80 && !tab; i++) { await wait(120); try { tab = (await (await fetch(`http://127.0.0.1:${dbg}/json`)).json()).find((t) => t.type === 'page'); } catch {} }
  const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; }); let id = 0; const pend = new Map();
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { pend.get(d.id)(d.result ?? d.error); pend.delete(d.id); } else if (d.method === 'Runtime.exceptionThrown') console.log('page:', d.params.exceptionDetails.exception?.description?.slice(0, 600)); else if (d.method === 'Runtime.consoleAPICalled' && d.params.type !== 'log') console.log('page:', d.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 600)); };
  const send = (method, params = {}) => new Promise((r) => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); }), ev = async (e) => { const r = await send('Runtime.evaluate', { expression: e, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? 'page error'); return r.result.value; };
  await send('Runtime.enable'); await send('Page.enable'); await send('Page.navigate', { url: `http://127.0.0.1:${port}/?w=${W}${has('clean') ? '&clean' : ''}` });
  for (let i = 0; i < 400; i++) { await wait(100); const r = await ev('window.ready').catch(() => null); if (r === 'yes') break; if (r) throw new Error(r); }
  return { ev, close: async () => { ws.close(); c.kill(); await wait(150); fs.rmSync(prof, { recursive: true, force: true, maxRetries: 5 }); } };
};
try {
  if (mode === 'still') { const p = await open(); if (has('marks')) console.log(JSON.stringify(await p.ev('window.marks'))); for (const t of arg.split(',')) { const t0 = Date.now(); await p.ev(`still(${+t}, ${N}, '${(+t).toFixed(2).padStart(6, '0')}')`); if (has('time')) console.log(t, Date.now() - t0, 'ms'); } await p.close(); }
  else if (mode === 'plates') { const p = await open(); for (const [name, ...a] of JSON.parse(fs.readFileSync(arg, 'utf8'))) await p.ev(`plate('${name}', ${a.join(', ')})`); await p.close(); }
  else {
    const jobs = +opt('jobs', 3), probe = JSON.parse(fs.readFileSync(path.join(WORK, 'assets/timeline.json'), 'utf8')).duration, a = Math.round(+opt('from', 0) * FPS), b = Math.round(+opt('to', probe) * FPS), size = Math.ceil((b - a) / jobs), t0 = Date.now(), parts = [];
    await Promise.all([...Array(jobs).keys()].map(async (j) => { const f0 = a + j * size, f1 = Math.min(b, f0 + size); if (f0 >= f1) return; const out = path.join(WORK, `part${j}.mkv`); parts[j] = out; enc[j] = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${W}x${H}`, '-r', String(FPS), '-i', '-', '-vf', 'vflip', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '8', '-pix_fmt', 'yuv444p', out], { stdio: ['pipe', 'inherit', 'inherit'] }); const p = await open(), ms = await p.ev(`run(${f0}, ${f1}, ${FPS}, ${N}, ${j})`); enc[j].stdin.end(); await new Promise((r) => enc[j].on('close', r)); await p.close(); console.log(`job ${j}: ${f1 - f0} frames, ${ms.toFixed(0)} ms each`); }));
    const list = path.join(WORK, 'parts.txt'); fs.writeFileSync(list, parts.filter(Boolean).map((p) => `file '${p}'`).join('\n')); const audio = path.join(WORK, 'assets/mix.wav'), snd = fs.existsSync(audio) && !has('silent');
    const e = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, ...(snd ? ['-ss', String(a / FPS), '-i', audio] : []), '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'slow', '-crf', opt('crf', '17'), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', ...(snd ? ['-c:a', 'aac', '-b:a', '256k', '-shortest'] : []), '-movflags', '+faststart', arg], { stdio: 'inherit' }); await new Promise((r) => e.on('close', r)); parts.filter(Boolean).forEach((p) => fs.rmSync(p)); console.log('film', ((b - a) / FPS).toFixed(1), 's in', ((Date.now() - t0) / 1000).toFixed(0), 's,', (fs.statSync(arg).size / 1e6).toFixed(1), 'MB');
  }
} finally { server.close(); setTimeout(() => process.exit(0), 300); }
