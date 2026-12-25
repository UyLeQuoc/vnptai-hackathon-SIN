// Real screenshots of prototype/index.html for the slides: node proposal/build/shots.mjs <outdir>
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const out = path.resolve(process.argv[2] ?? 'proposal/dist/shots'), page = 'file://' + path.resolve('prototype/index.html');
fs.mkdirSync(out, { recursive: true });
const port = 9500 + Math.floor(Math.random() * 400), prof = fs.mkdtempSync(path.join(os.tmpdir(), 'st-shots-'));
const chrome = spawn(process.env.CHROME_BIN ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ['--headless=new', '--no-first-run', '--hide-scrollbars', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
const wait = (ms) => new Promise((r) => setTimeout(r, ms)); let tab;
for (let i = 0; i < 60 && !tab; i++) { await wait(150); try { tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page'); } catch {} }
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; }); let id = 0; const pend = new Map();
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { pend.get(d.id)(d.result ?? d.error); pend.delete(d.id); } };
const send = (method, params = {}) => new Promise((r) => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (e) => { const r = await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(e.slice(0, 80) + ' :: ' + r.exceptionDetails.exception?.description); return r.result.value; };
const open = async (w) => {
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: 1000, deviceScaleFactor: 2.5, mobile: false });
  await send('Page.navigate', { url: page }); await wait(700);
  await ev(`(()=>{const s=document.createElement('style');s.textContent='.top,.steps{display:none!important}*{animation:none!important;transition:none!important}.frame{zoom:1!important;box-shadow:0 0 0 1.5px #39444c!important}';document.head.append(s)})()`);
};
// Union of the boxes of every element found, plus a margin.
const shot = async (name, js, pad = 0) => {
  await wait(250);
  const b = await ev(`(()=>{const e=[${js}].flat().filter(Boolean);if(!e.length)return null;const r=e.map(x=>x.getBoundingClientRect());const x=Math.min(...r.map(a=>a.left)),y=Math.min(...r.map(a=>a.top)),X=Math.max(...r.map(a=>a.right)),Y=Math.max(...r.map(a=>a.bottom));return{x:x+scrollX,y:y+scrollY,width:X-x,height:Y-y}})()`);
  if (!b) throw new Error('nothing to capture for ' + name);
  const clip = { x: b.x - pad, y: b.y - pad, width: b.width + 2 * pad, height: b.height + 2 * pad, scale: 1 };
  const s = await send('Page.captureScreenshot', { format: 'png', clip, captureBeyondViewport: true });
  fs.writeFileSync(path.join(out, name + '.png'), Buffer.from(s.data, 'base64')); console.log(name, Math.round(b.width), 'x', Math.round(b.height));
};
await send('Page.enable'); await send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } }); await open(1440);
await ev(`document.body.style.background='transparent'`);
const step = (i, js = '') => ev(`(ST_APP.go('story'),ST_APP.step(${i}),${js || 0},0)`), frame = (i) => `document.querySelectorAll('.frame')[${i}]`;
await step(0); await shot('phone-hoa', frame(0), 2); await shot('phone-lan', frame(1), 2);
await step(1); await shot('phone-script', frame(0), 2); await step(1, `document.querySelector('[data-act=told]').click()`); await shot('phone-told', frame(0), 2);
await step(2); await shot('phone-paper', frame(0), 2);
await step(3); await shot('evidence', `document.querySelector('.desk')`);
await step(4); await shot('phone-handed', frame(0), 2);
// "Try to beat it": lie, switch the wait off, deny, split the money. The result only goes up.
await ev(`(ST_APP.go('try'),document.querySelector('[data-sw=wait]').click(),document.querySelectorAll('[data-quick]')[2].click(),document.querySelector('[data-sw=split]').click())`);
await ev(`document.body.style.background='var(--bg)'`); await shot('sandbox', `document.querySelector('.try')`, 28);
ws.close(); chrome.kill(); await wait(200); fs.rmSync(prof, { recursive: true, force: true }); process.exit(0);
