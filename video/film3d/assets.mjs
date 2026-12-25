// Real prototype screens for the 3D film, at 3x: node video/film3d/assets.mjs <outdir>
import { spawn } from 'node:child_process'; import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const out = path.resolve(process.argv[2]), page = 'file://' + path.resolve('prototype/index.html'); fs.mkdirSync(out, { recursive: true });
const port = 9100 + Math.floor(Math.random() * 300), prof = fs.mkdtempSync(path.join(os.tmpdir(), 'st-a-'));
const chrome = spawn(process.env.CHROME_BIN ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  ['--headless=new', '--no-first-run', '--hide-scrollbars', `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
const wait = (ms) => new Promise((r) => setTimeout(r, ms)); let tab;
for (let i = 0; i < 60 && !tab; i++) { await wait(150); try { tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === 'page'); } catch {} }
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; }); let id = 0; const pend = new Map();
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { pend.get(d.id)(d.result ?? d.error); pend.delete(d.id); } };
const send = (method, params = {}) => new Promise((r) => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (e) => { const r = await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw new Error(e.slice(0, 90) + ' :: ' + r.exceptionDetails.exception?.description); return r.result.value; };
const css = `.top-bar,.bottom-dock{display:none!important}*{animation:none!important;transition:none!important}
 body.film .phone-shell{width:436px!important;max-width:none!important;border:0!important;border-radius:44px!important;box-shadow:none!important;padding:0!important}
 body.film .phone-screen{border-radius:44px!important;border:0!important} body.film .phone-body{min-height:VHpx}`;
const open = async (w, film, vh = 0) => {
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: 1100, deviceScaleFactor: 3, mobile: false });
  await send('Page.navigate', { url: page }); await wait(700);
  await ev(`(()=>{const s=document.createElement('style');s.textContent=${JSON.stringify(css.replace('VH', vh))};document.head.append(s);${film ? "document.body.classList.add('film')" : ''}})()`);
};
const shot = async (name, js) => {
  await wait(250);
  const b = await ev(`(()=>{const e=${js};if(!e)return null;const r=e.getBoundingClientRect();return{x:r.left+scrollX,y:r.top+scrollY,width:r.width,height:r.height}})()`);
  if (!b) throw new Error('nothing to capture for ' + name);
  const s = await send('Page.captureScreenshot', { format: 'png', clip: { ...b, scale: 1 }, captureBeyondViewport: true });
  fs.writeFileSync(path.join(out, name + '.png'), Buffer.from(s.data, 'base64')); console.log(name, Math.round(b.width), 'x', Math.round(b.height));
};
const q = (s) => `document.querySelector('${s}')`;
const step = (i) => ev(`(document.getElementById('tab-story').click(),document.querySelector('[data-action="goto-step"][data-step-index="${i}"]').click())`);
await send('Page.enable'); await open(1280, true, 760); await step(0);
await shot('phone-hoa', q('.phone-shell--safe .phone-screen')); await shot('phone-lan', q('.phone-shell--warn .phone-screen'));
await step(1); await shot('phone-script', q('.phone-shell--warn .phone-screen')); await shot('card-script', q('.script-card-phone'));
await open(1280, false); await step(3); await shot('evidence', q('.desktop-console'));
// "Try to beat it": the same moves as in the film, through the real rule engine
await ev(`(document.getElementById('tab-sandbox').click(),document.querySelector('[data-action="sandbox-clear-events"]').click())`);
const set = (i, v, t) => ev(`(()=>{const e=document.getElementById('${i}');e.value=${JSON.stringify(v)};e.dispatchEvent(new Event('${t}',{bubbles:true}))})()`);
const count = async (n) => { const c = await ev(`[...document.querySelectorAll('#sandbox-evidence-root *')].map(e=>e.children.length?'':e.textContent).find(t=>/Dấu hiệu đã ghi nhận/.test(t))`); const r = await ev(`document.querySelector('#sandbox-evidence-root').innerText.match(/Kết quả do bộ luật cố định tính trực tiếp\\s+(.*)/)[1]`); console.log(n, '->', c, '|', r); };
await set('sb-text-input', 'Tôi chuyển cho con làm nhà, họ bảo đừng nói với gia đình', 'input');
await ev(`document.getElementById('sb-text-form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))`); await wait(150); await count('lie');
await ev(`document.querySelector('[data-action="sandbox-quick"][data-val*="Không có ai dặn"]').click()`); await wait(150); await count('deny');
await set('sb-wait', 'off', 'change'); await wait(150); await count('wait off');
await set('sb-amount', '300', 'input'); await set('sb-others', '300', 'input'); await wait(200); await count('split');
for (const [n, t] of [['sig-secret', 'Được yêu cầu giữ bí mật'], ['sig-off', 'Vừa tắt thời gian chờ'], ['sig-split', 'Chia nhỏ tiền cho người nhận mới']])
  await shot(n, `(()=>{let e=[...document.querySelectorAll('#sandbox-evidence-root *')].find(x=>x.children.length===0&&x.textContent.includes('${t}'));while(e&&!(e.innerText.includes('Hồi')&&e.innerText.includes('Nguồn')))e=e.parentElement;return e})()`);
ws.close(); chrome.kill(); await wait(200); fs.rmSync(prof, { recursive: true, force: true }); process.exit(0);
