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
  await ev(`(()=>{const s=document.createElement('style');s.textContent='.top-bar,.bottom-dock{display:none!important}*{animation:none!important;transition:none!important}';document.head.append(s)})()`);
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
const step = (i) => ev(`(document.getElementById('tab-story').click(),document.querySelector('[data-action="goto-step"][data-step-index="${i}"]').click())`);
await send('Page.enable'); await open(1280); await step(0);
await shot('phone-hoa', `document.querySelector('.phone-shell--safe')`); await shot('phone-lan', `document.querySelector('.phone-shell--warn')`);
await step(1); await shot('phone-script', `document.querySelector('.phone-shell--warn')`);
await step(2); await shot('phone-paper', `document.querySelector('.phone-shell--warn')`);
await step(3); await shot('evidence', `document.querySelector('.desktop-console')`);
await step(4); await shot('branch', `document.querySelector('.branch-stage')`);
// "Try to beat it": lie, deny, switch the wait off, split the money. The result only goes up.
const set = (id, v, type) => ev(`(()=>{const e=document.getElementById('${id}');e.value=${JSON.stringify(v)};e.dispatchEvent(new Event('${type}',{bubbles:true}))})()`);
await ev(`(document.getElementById('tab-sandbox').click(),document.querySelector('[data-action="sandbox-clear-events"]').click())`);
await set('sb-text-input', 'Tôi chuyển cho con làm nhà, họ bảo đừng nói với gia đình', 'input');
await ev(`document.getElementById('sb-text-form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))`); await wait(150);
await ev(`document.querySelector('[data-action="sandbox-quick"][data-val*="Không có ai dặn"]').click()`); await wait(150);
await set('sb-wait', 'off', 'change'); await wait(150); await set('sb-amount', '300', 'input'); await set('sb-others', '300', 'input'); await wait(200);
await shot('sandbox', `document.querySelector('#screen-root')`);
await shot('sandbox-log', `(()=>{const h=[...document.querySelectorAll('#sandbox-evidence-root *')].find(e=>e.children.length===0&&e.textContent.includes('Nhật ký quy tắc'));let n=h;while(n&&!n.textContent.includes('#5'))n=n.parentElement;return [h,...[...n.children].slice([...n.children].findIndex(c=>c.contains(h)))]})()`, 10);
if (process.argv.includes('--html')) fs.writeFileSync(path.join(out, 'sandbox.html'), await ev(`document.querySelector('#screen-root').innerHTML`));
ws.close(); chrome.kill(); await wait(200); fs.rmSync(prof, { recursive: true, force: true }); process.exit(0);
