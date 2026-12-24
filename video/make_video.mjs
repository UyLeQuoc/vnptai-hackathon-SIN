#!/usr/bin/env node
// Build script for proposal/dist/SecondThought_Demo.mp4
// Uses: Node.js + headless Google Chrome (DevTools Protocol) + /opt/homebrew/bin/ffmpeg
// Default: no speech (silent AAC audio track + burned-in Vietnamese captions & smaller English subtitles).
// Optional: --voice-dir <folder> uses the owner's own recordings (01.m4a/.wav/.mp3, 02..., etc.).
// Never uses macOS System Voices. All temporary build files live outside the repository under os.tmpdir().

import { execFileSync, spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');

const FFMPEG = '/opt/homebrew/bin/ffmpeg';
const FFPROBE = '/opt/homebrew/bin/ffprobe';
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

const NARRATION_PATH = path.join(REPO_ROOT, 'video', 'narration.vi.md');
const SRT_OUT_PATH = path.join(REPO_ROOT, 'video', 'subtitles.en.srt');
const PROTOTYPE_URL = pathToFileURL(path.join(REPO_ROOT, 'prototype', 'index.html')).href;
const DIST_DIR = path.join(REPO_ROOT, 'proposal', 'dist');
const DEFAULT_MP4_OUT = path.join(DIST_DIR, 'SecondThought_Demo.mp4');

const WIDTH = 1920;
const TOP_BAR_H = 38;
const CAPTION_H = 130;
const STAGE_H = 1080 - TOP_BAR_H - CAPTION_H; // 912
const FPS = 30;
const READING_CHARS_PER_SEC = 14;
const MIN_CUE_SEC = 2.5;
const VOICE_EXTS = ['.m4a', '.wav', '.mp3'];

const PERSISTENT_NOTE = 'Bản mô phỏng, dữ liệu hư cấu.';

function parseArgs(argv) {
  let voiceDir = null;
  let outPath = DEFAULT_MP4_OUT;
  let writeSrt = true;

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') {
      console.log(`Usage: node video/make_video.mjs [--voice-dir <folder>] [--out <file.mp4>] [--no-srt]`);
      process.exit(0);
    } else if (arg === '--voice-dir') {
      voiceDir = argv[++i];
      if (!voiceDir) throw new Error('--voice-dir requires a folder path');
    } else if (arg.startsWith('--voice-dir=')) {
      voiceDir = arg.slice('--voice-dir='.length);
    } else if (arg === '--out') {
      outPath = argv[++i];
      if (!outPath) throw new Error('--out requires a file path');
    } else if (arg.startsWith('--out=')) {
      outPath = arg.slice('--out='.length);
    } else if (arg === '--no-srt') {
      writeSrt = false;
    } else {
      throw new Error(`Unknown argument: ${arg}`);
    }
  }
  return {
    voiceDir: voiceDir ? path.resolve(voiceDir) : null,
    outPath: path.resolve(outPath),
    writeSrt
  };
}

function escHtml(str) {
  return String(str == null ? '' : str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function parseNarration(mdText) {
  const cues = [];
  const blocks = mdText.split(/^##\s+/m).slice(1);
  for (const block of blocks) {
    const lines = block.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    const header = lines[0] || '';
    const idMatch = header.match(/CUE\s+(\d+)/i);
    const viLine = lines.find((l) => l.startsWith('VI:'));
    const enLine = lines.find((l) => l.startsWith('EN:'));
    if (!idMatch || !viLine || !enLine) continue;
    cues.push({
      id: idMatch[1].padStart(2, '0'),
      title: header,
      vi: viLine.slice(3).trim(),
      en: enLine.slice(3).trim()
    });
  }
  if (!cues.length) throw new Error('No CUE entries found in video/narration.vi.md');
  return cues;
}

function runCmd(bin, args) {
  return execFileSync(bin, args, { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }).trim();
}

function probeDuration(filePath) {
  const out = runCmd(FFPROBE, [
    '-v', 'error',
    '-show_entries', 'format=duration',
    '-of', 'csv=p=0',
    filePath
  ]);
  const val = parseFloat(out);
  if (!Number.isFinite(val)) throw new Error(`Could not probe duration of ${filePath}: ${out}`);
  return val;
}

function snapToFrame(sec) {
  return Math.max(1 / FPS, Math.round(sec * FPS) / FPS);
}

function formatSrtTime(sec) {
  const msTotal = Math.max(0, Math.round(sec * 1000));
  const hh = String(Math.floor(msTotal / 3600000)).padStart(2, '0');
  const mm = String(Math.floor((msTotal % 3600000) / 60000)).padStart(2, '0');
  const ss = String(Math.floor((msTotal % 60000) / 1000)).padStart(2, '0');
  const ms = String(msTotal % 1000).padStart(3, '0');
  return `${hh}:${mm}:${ss},${ms}`;
}

function resolveVoiceFiles(cues, voiceDir) {
  if (!fs.existsSync(voiceDir) || !fs.statSync(voiceDir).isDirectory()) {
    throw new Error(`Voice directory does not exist: ${voiceDir}`);
  }
  const found = [];
  const missing = [];
  for (const cue of cues) {
    let matched = null;
    for (const ext of VOICE_EXTS) {
      const candidate = path.join(voiceDir, `${cue.id}${ext}`);
      if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) {
        matched = candidate;
        break;
      }
    }
    if (matched) {
      found.push(matched);
    } else {
      missing.push(`${cue.id}.m4a (or ${cue.id}.wav / ${cue.id}.mp3)`);
    }
  }
  if (missing.length) {
    const err = new Error(
      `Missing ${missing.length} voice recording(s) in ${voiceDir}:\n  - ` + missing.join('\n  - ')
    );
    err.missingFiles = missing;
    throw err;
  }
  return found;
}

function defaultCueDuration(cue, isClosing) {
  const chars = [...cue.vi].length;
  const readingSec = Math.max(MIN_CUE_SEC, chars / READING_CHARS_PER_SEC);
  return snapToFrame(isClosing ? Math.max(readingSec + 1.5, 7.5) : readingSec);
}

function buildAudioForCue(cue, idx, totalCues, voiceFile, tmpDir) {
  const isClosing = idx === totalCues - 1;
  const readingDur = defaultCueDuration(cue, isClosing);
  const outWav = path.join(tmpDir, `cue_${cue.id}.wav`);

  if (!voiceFile) {
    // Silent stereo 48kHz track matching exact reading duration
    runCmd(FFMPEG, [
      '-y',
      '-f', 'lavfi',
      '-i', 'anullsrc=r=48000:cl=stereo',
      '-t', readingDur.toFixed(6),
      '-c:a', 'pcm_s16le',
      outWav
    ]);
    return {
      wavPath: outWav,
      contentStartOffset: 0.1,
      contentEndOffset: Math.max(0.2, readingDur - 0.1),
      totalDur: readingDur,
      voiceDur: 0
    };
  }

  // Owner-provided recording: cue lasts at least as long as its recording + clean non-overlapping gaps
  const leadInSec = idx === 0 ? 0.35 : 0.25;
  const tailPadSec = isClosing ? 1.0 : 0.45;
  const voiceDur = probeDuration(voiceFile);
  const totalDur = snapToFrame(Math.max(readingDur, leadInSec + voiceDur + tailPadSec));
  const delayMs = Math.round(leadInSec * 1000);

  runCmd(FFMPEG, [
    '-y',
    '-i', voiceFile,
    '-af', `adelay=${delayMs}|${delayMs},apad=whole_dur=${totalDur.toFixed(6)}`,
    '-ar', '48000',
    '-ac', '2',
    '-c:a', 'pcm_s16le',
    '-t', totalDur.toFixed(6),
    outWav
  ]);
  return {
    wavPath: outWav,
    contentStartOffset: leadInSec,
    contentEndOffset: Math.min(totalDur - 0.05, leadInSec + voiceDur + 0.15),
    totalDur,
    voiceDur
  };
}

async function waitForDebugger(port, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/list`);
      const list = await res.json();
      const page = list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl);
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await new Promise((r) => setTimeout(r, 120));
  }
  throw new Error('Timed out waiting for headless Chrome DevTools');
}

class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve);
      this.ws.addEventListener('error', reject);
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      }
    });
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async eval(expression) {
    const res = await this.send('Runtime.evaluate', {
      expression,
      returnByValue: true,
      awaitPromise: true
    });
    if (res.exceptionDetails) {
      throw new Error('Chrome eval failed: ' + JSON.stringify(res.exceptionDetails));
    }
    return res.result ? res.result.value : undefined;
  }
  async setViewport(width, height) {
    await this.send('Emulation.setDeviceMetricsOverride', {
      width, height, deviceScaleFactor: 1, mobile: false
    });
  }
  async setHtml(html) {
    await this.send('Page.setDocumentContent', {
      frameId: this.mainFrameId,
      html
    });
    await new Promise((r) => setTimeout(r, 60));
  }
  async navigate(url) {
    await this.send('Page.navigate', { url });
    await new Promise((r) => setTimeout(r, 450));
  }
  async screenshot(outPath) {
    const { data } = await this.send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(outPath, Buffer.from(data, 'base64'));
  }
  close() {
    try { this.ws.close(); } catch {}
  }
}

function buildTopBarHtml() {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${WIDTH}px; height: ${TOP_BAR_H}px; overflow: hidden;
      background: #071524; color: #E2ECF5;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      display: flex; align-items: center; justify-content: space-between;
      padding: 0 28px; border-bottom: 1px solid rgba(255,255,255,0.14);
    }
    .left { font-size: 15px; font-weight: 700; letter-spacing: 0.01em; color: #CBE4F2; }
    .pill {
      background: #FEF3C7; color: #78350F; border: 1.5px solid #D97706;
      border-radius: 999px; padding: 3px 16px; font-size: 14.5px; font-weight: 800;
    }
  </style></head><body>
    <div class="left">Second Thought ("Khoan đã!") — Bản trình diễn chạy trực tiếp trên bộ luật cố định</div>
    <div class="pill">${escHtml(PERSISTENT_NOTE)}</div>
  </body></html>`;
}

function buildCaptionBarHtml(viText, enText) {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${WIDTH}px; height: ${CAPTION_H}px; overflow: hidden;
      background: #091929; color: #FFFFFF;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      gap: 7px; padding: 10px 68px; border-top: 2px solid #1E4463; text-align: center;
    }
    .vi {
      font-size: 27px; font-weight: 700; line-height: 1.24; color: #FFFFFF;
      max-width: 1780px;
    }
    .en {
      font-size: 19px; font-weight: 500; line-height: 1.24; color: #BDD4E7;
      max-width: 1780px;
    }
  </style></head><body>
    <div class="vi">${escHtml(viText)}</div>
    <div class="en">${escHtml(enText)}</div>
  </body></html>`;
}

function buildPlainTextCardHtml({ eyebrow, headline, bodyLines, credit, accent = '#F59E0B' }) {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${WIDTH}px; height: ${STAGE_H}px; overflow: hidden;
      background: #0D2235; color: #F8FAFC;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      display: flex; align-items: center; justify-content: center;
      padding: 64px 120px;
    }
    .card {
      width: 100%; max-width: 1460px;
      background: rgba(255,255,255,0.06); border: 2px solid rgba(140,192,214,0.32);
      border-radius: 28px; padding: 56px 68px;
      display: flex; flex-direction: column; gap: 26px;
    }
    .eyebrow {
      font-size: 22px; font-weight: 800; color: ${accent};
      letter-spacing: 0.02em; text-transform: uppercase;
    }
    h1 {
      font-size: 56px; font-weight: 800; line-height: 1.18; letter-spacing: -0.015em;
      color: #F8FAFC;
    }
    .body {
      display: flex; flex-direction: column; gap: 16px;
      font-size: 32px; line-height: 1.42; color: #CBD9E6;
    }
    .body strong { color: #FFFFFF; }
    .credit {
      margin-top: 10px; padding-top: 20px;
      border-top: 1px solid rgba(140,192,214,0.32);
      font-size: 22px; color: #94B2CC; font-weight: 600;
    }
  </style></head><body>
    <div class="card">
      <div class="eyebrow">${escHtml(eyebrow)}</div>
      <h1>${escHtml(headline)}</h1>
      <div class="body">${bodyLines.map((l) => `<p>${l}</p>`).join('')}</div>
      ${credit ? `<div class="credit">${escHtml(credit)}</div>` : ''}
    </div>
  </body></html>`;
}

function writeStageConcat(concatPath, frames, totalDur) {
  if (!frames.length) throw new Error('No stage frames provided');
  // Scale non-final frames proportionally if totalDur is tighter than requested frame sum
  const nonLast = frames.slice(0, -1);
  const nonLastSum = nonLast.reduce((s, f) => s + f.dur, 0);
  const maxNonLast = Math.max(1 / FPS, totalDur - 0.5);
  const scale = nonLastSum > maxNonLast ? maxNonLast / nonLastSum : 1;

  let used = 0;
  const lines = [];
  for (let i = 0; i < frames.length; i++) {
    const f = frames[i];
    const dur = i === frames.length - 1
      ? Math.max(1 / FPS, totalDur - used)
      : Math.max(1 / FPS, f.dur * scale);
    used += dur;
    lines.push(`file '${f.path.replace(/'/g, "'\\''")}'`);
    lines.push(`duration ${dur.toFixed(6)}`);
  }
  const last = frames[frames.length - 1];
  lines.push(`file '${last.path.replace(/'/g, "'\\''")}'`);
  fs.writeFileSync(concatPath, lines.join('\n') + '\n', 'utf8');
}

function encodeSegment(segIdx, topBarPng, captionPng, stageConcatPath, audioWav, totalDur, outMkv) {
  runCmd(FFMPEG, [
    '-y',
    '-loop', '1', '-framerate', String(FPS), '-t', totalDur.toFixed(6), '-i', topBarPng,
    '-f', 'concat', '-safe', '0', '-i', stageConcatPath,
    '-loop', '1', '-framerate', String(FPS), '-t', totalDur.toFixed(6), '-i', captionPng,
    '-i', audioWav,
    '-filter_complex', `[0:v][1:v][2:v]vstack=inputs=3,fps=${FPS},format=yuv420p[v]`,
    '-map', '[v]',
    '-map', '3:a',
    '-c:v', 'libx264',
    '-preset', 'fast',
    '-crf', '21',
    '-pix_fmt', 'yuv420p',
    '-r', String(FPS),
    '-c:a', 'pcm_s16le',
    '-t', totalDur.toFixed(6),
    outMkv
  ]);
  console.log(`  [seg ${String(segIdx).padStart(2, '0')}] encoded ${totalDur.toFixed(2)}s -> ${path.basename(outMkv)}`);
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const cues = parseNarration(fs.readFileSync(NARRATION_PATH, 'utf8'));

  // Validate --voice-dir up front and report any missing files by name
  const voiceFiles = opts.voiceDir ? resolveVoiceFiles(cues, opts.voiceDir) : cues.map(() => null);

  fs.mkdirSync(path.dirname(opts.outPath), { recursive: true });

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'secondthought-video-'));
  const chromeProfile = path.join(tmpDir, 'chrome-profile');
  fs.mkdirSync(chromeProfile, { recursive: true });
  const port = 9240 + Math.floor(Math.random() * 400);

  console.log(`Working temp directory (outside repo): ${tmpDir}`);
  console.log(
    opts.voiceDir
      ? `Step 1/4: Preparing ${cues.length} owner audio clips from ${opts.voiceDir}...`
      : `Step 1/4: Preparing ${cues.length} silent timed cues (~${READING_CHARS_PER_SEC} chars/s, >= ${MIN_CUE_SEC}s)...`
  );

  const audioMeta = cues.map((cue, i) => buildAudioForCue(cue, i, cues.length, voiceFiles[i], tmpDir));
  const plannedTotal = audioMeta.reduce((s, a) => s + a.totalDur, 0);
  console.log(`  Total planned duration across ${cues.length} cues: ${plannedTotal.toFixed(2)}s (${(plannedTotal / 60).toFixed(2)} min)`);

  // Write English subtitles with exact non-overlapping cue timestamps
  if (opts.writeSrt) {
    let cursor = 0;
    const srtBlocks = [];
    for (let i = 0; i < cues.length; i++) {
      const startSec = cursor + audioMeta[i].contentStartOffset;
      const endSec = cursor + audioMeta[i].contentEndOffset;
      srtBlocks.push(
        `${i + 1}\n${formatSrtTime(startSec)} --> ${formatSrtTime(endSec)}\n${cues[i].en}\n`
      );
      cursor += audioMeta[i].totalDur;
    }
    fs.writeFileSync(SRT_OUT_PATH, srtBlocks.join('\n'), 'utf8');
    console.log(`  Wrote English subtitles: ${SRT_OUT_PATH}`);
  }

  console.log('Step 2/4: Launching headless Chrome over CDP...');
  const chrome = spawn(CHROME, [
    '--headless=new',
    '--disable-gpu',
    '--no-first-run',
    '--no-default-browser-check',
    '--force-device-scale-factor=1',
    `--remote-debugging-port=${port}`,
    `--user-data-dir=${chromeProfile}`,
    'about:blank'
  ], { stdio: ['ignore', 'pipe', 'pipe'] });

  let cdp = null;
  try {
    const wsUrl = await waitForDebugger(port);
    cdp = new CDP(wsUrl);
    await cdp.ready;
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    const frameTree = await cdp.send('Page.getFrameTree');
    cdp.mainFrameId = frameTree.frameTree.frame.id;

    // Render persistent top bar (1920x38)
    const topBarPng = path.join(tmpDir, 'top_bar.png');
    await cdp.setViewport(WIDTH, TOP_BAR_H);
    await cdp.setHtml(buildTopBarHtml());
    await cdp.screenshot(topBarPng);

    // Render bilingual caption strip PNG for each cue (1920x130)
    const captionPngs = [];
    await cdp.setViewport(WIDTH, CAPTION_H);
    for (const cue of cues) {
      const capPath = path.join(tmpDir, `caption_${cue.id}.png`);
      await cdp.setHtml(buildCaptionBarHtml(cue.vi, cue.en));
      await cdp.screenshot(capPath);
      captionPngs.push(capPath);
    }

    // Prepare stage viewport (1920x912)
    await cdp.setViewport(WIDTH, STAGE_H);
    console.log('Step 3/4: Recording cards & live prototype interactions...');

    const segVideos = [];
    let frameCounter = 0;
    const nextPng = (tag) => path.join(tmpDir, `f_${String(++frameCounter).padStart(5, '0')}_${tag}.png`);

    async function captureSingle(tag) {
      const p = nextPng(tag);
      await cdp.screenshot(p);
      return p;
    }

    // --- CUE 01: Hà Tĩnh [S13] Card 1 ---
    {
      const idx = 0;
      await cdp.setHtml(buildPlainTextCardHtml({
        eyebrow: 'Bối cảnh thực tế • Hà Tĩnh, 02/11/2026',
        headline: 'Một khách hàng sinh năm 1962 đi rút 921 triệu đồng',
        bodyLines: [
          'Kẻ giả danh cơ quan chức năng gọi điện thao túng tâm lý, buộc bà rút toàn bộ tiền để chuyển theo hướng dẫn.',
          'Điều khó nhất không phải là mật khẩu hay định danh — mà là <strong>chính chủ tài khoản đang bị dẫn dắt</strong>.'
        ],
        credit: 'Nguồn dẫn chứng [S13]: CafeF (04/11/2026) — Agribank Nầm và Công an xã Tứ Mỹ, Hà Tĩnh.'
      }));
      const p = await captureSingle('hatinh1');
      const concatPath = path.join(tmpDir, 'stage_01.txt');
      writeStageConcat(concatPath, [{ path: p, dur: audioMeta[idx].totalDur }], audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_01.mkv');
      encodeSegment(1, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 02: Hà Tĩnh [S13] Card 2 ---
    {
      const idx = 1;
      await cdp.setHtml(buildPlainTextCardHtml({
        eyebrow: 'Vấn đề cốt lõi • Kịch bản mớm lời',
        headline: '"Ngân hàng hỏi thì nói rút tiền cho con làm nhà"',
        bodyLines: [
          'Bà bị dặn <strong>giữ bí mật tuyệt đối</strong> và học thuộc câu trả lời đối phó khi nhân viên hỏi.',
          'Tại quầy, nhân viên Agribank Nầm nhận ra dấu hiệu bất thường và báo Công an xã Tứ Mỹ giữ lại 921 triệu đồng.'
        ],
        credit: 'Nguồn [S13]: CafeF (04/11/2026). Hỏi "chuyển tiền để làm gì?" một mình chỉ thu lại câu trả lời đã mớm sẵn.'
      }));
      const p = await captureSingle('hatinh2');
      const concatPath = path.join(tmpDir, 'stage_02.txt');
      writeStageConcat(concatPath, [{ path: p, dur: audioMeta[idx].totalDur }], audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_02.mkv');
      encodeSegment(2, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- Navigate to REAL prototype/index.html ---
    await cdp.navigate(PROTOTYPE_URL);
    await cdp.eval(`(() => {
      document.getElementById('tab-story').click();
      document.querySelector('[data-action="goto-step"][data-step-index="0"]').click();
      window.scrollTo(0, 0);
    })()`);
    await new Promise((r) => setTimeout(r, 250));

    // --- CUE 03: Story Step 1 overview ---
    {
      const idx = 2;
      const p = await captureSingle('story1_overview');
      const concatPath = path.join(tmpDir, 'stage_03.txt');
      writeStageConcat(concatPath, [{ path: p, dur: audioMeta[idx].totalDur }], audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_03.mkv');
      encodeSegment(3, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 04: Story Step 1 highlight Bác Hòa ---
    {
      const idx = 3;
      const p1 = await captureSingle('story1_base');
      await cdp.eval(`document.querySelector('.phone-shell--safe').style.boxShadow = '0 0 0 6px #147A57, 0 18px 42px rgba(13,34,53,0.18)'`);
      await new Promise((r) => setTimeout(r, 60));
      const p2 = await captureSingle('story1_hoa');
      await cdp.eval(`document.querySelector('.phone-shell--safe').style.boxShadow = ''`);
      const frames = [
        { path: p1, dur: 1.5 },
        { path: p2, dur: audioMeta[idx].totalDur - 1.5 }
      ];
      const concatPath = path.join(tmpDir, 'stage_04.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_04.mkv');
      encodeSegment(4, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 05: Highlight Bà Lan -> Click Next to Step 2 (Script card) ---
    {
      const idx = 4;
      await cdp.eval(`document.querySelector('.phone-shell--warn').style.boxShadow = '0 0 0 6px #D97706, 0 18px 42px rgba(13,34,53,0.18)'`);
      await new Promise((r) => setTimeout(r, 60));
      const p1 = await captureSingle('story1_lan');
      await cdp.eval(`document.querySelector('[data-action="goto-next"]').click()`);
      await new Promise((r) => setTimeout(r, 280));
      const p2 = await captureSingle('story2_scriptcard');
      const frames = [
        { path: p1, dur: 2.5 },
        { path: p2, dur: audioMeta[idx].totalDur - 2.5 }
      ];
      const concatPath = path.join(tmpDir, 'stage_05.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_05.mkv');
      encodeSegment(5, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 06: Step 2 interactive tap "Họ dặn giữ bí mật" -> live escalation ---
    {
      const idx = 5;
      const p1 = await captureSingle('story2_before_tap');
      await cdp.eval(`document.querySelector('[data-action="story2-extra"][data-choice="secrecy"]').click()`);
      await new Promise((r) => setTimeout(r, 240));
      const p2 = await captureSingle('story2_after_tap');
      const frames = [
        { path: p1, dur: 3.4 },
        { path: p2, dur: audioMeta[idx].totalDur - 3.4 }
      ];
      const concatPath = path.join(tmpDir, 'stage_06.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_06.mkv');
      encodeSegment(6, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 07: Step 3 Fake warrant OCR ---
    {
      const idx = 6;
      await cdp.eval(`document.querySelector('[data-action="goto-step"][data-step-index="2"]').click()`);
      await new Promise((r) => setTimeout(r, 280));
      const p1 = await captureSingle('story3_warrant');
      await cdp.eval(`document.querySelector('[data-action="story3-toggle-consent"]').click()`);
      await new Promise((r) => setTimeout(r, 150));
      const p2 = await captureSingle('story3_consent');
      const frames = [
        { path: p1, dur: audioMeta[idx].totalDur * 0.62 },
        { path: p2, dur: audioMeta[idx].totalDur * 0.38 }
      ];
      const concatPath = path.join(tmpDir, 'stage_07.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_07.mkv');
      encodeSegment(7, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 08: Step 4 Specialist Minh's evidence page ---
    {
      const idx = 7;
      await cdp.eval(`document.querySelector('[data-action="goto-step"][data-step-index="3"]').click()`);
      await new Promise((r) => setTimeout(r, 280));
      const p1 = await captureSingle('story4_console');
      await cdp.eval(`document.querySelector('[data-action="story4-decide"][data-decision="callback"]').click()`);
      await new Promise((r) => setTimeout(r, 140));
      const p2 = await captureSingle('story4_callback');
      await cdp.eval(`document.querySelector('[data-action="story4-decide"][data-decision="hold_branch"]').click()`);
      await new Promise((r) => setTimeout(r, 140));
      const p3 = await captureSingle('story4_hold_branch');
      const frames = [
        { path: p1, dur: 3.0 },
        { path: p2, dur: 1.4 },
        { path: p3, dur: audioMeta[idx].totalDur - 4.4 }
      ];
      const concatPath = path.join(tmpDir, 'stage_08.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_08.mkv');
      encodeSegment(8, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 09: Step 5 Branch robot next morning ---
    {
      const idx = 8;
      await cdp.eval(`document.querySelector('[data-action="goto-step"][data-step-index="4"]').click()`);
      await new Promise((r) => setTimeout(r, 280));
      const p1 = await captureSingle('story5_robot');
      await cdp.eval(`document.querySelector('[data-action="story5-guide"]').click()`);
      await new Promise((r) => setTimeout(r, 160));
      const p2 = await captureSingle('story5_guided');
      const frames = [
        { path: p1, dur: 3.0 },
        { path: p2, dur: audioMeta[idx].totalDur - 3.0 }
      ];
      const concatPath = path.join(tmpDir, 'stage_09.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_09.mkv');
      encodeSegment(9, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 10: Mode 2 "Thử qua mặt" — clean 500M transfer ---
    {
      const idx = 9;
      await cdp.eval(`document.getElementById('tab-sandbox').click()`);
      await new Promise((r) => setTimeout(r, 220));
      const p1 = await captureSingle('sandbox_open');
      await cdp.eval(`(() => {
        document.querySelector('[data-action="sandbox-clear-events"]').click();
        window.scrollTo(0, 175);
      })()`);
      await new Promise((r) => setTimeout(r, 160));
      const p2 = await captureSingle('sandbox_clean');
      const frames = [
        { path: p1, dur: 1.5 },
        { path: p2, dur: audioMeta[idx].totalDur - 1.5 }
      ];
      const concatPath = path.join(tmpDir, 'stage_10.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_10.mkv');
      encodeSegment(10, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 11: Type a lie LIVE in southern speech -> evidence grows to offer_extend ---
    {
      const idx = 10;
      const lieText = 'Cô chuyển cho con làm nhà, tụi nó biểu đừng nói với gia đình';
      const frames = [];
      await cdp.eval(`(() => {
        window.scrollTo(0, 210);
        document.getElementById('sb-text-input').focus();
      })()`);
      await new Promise((r) => setTimeout(r, 80));
      frames.push({ path: await captureSingle('type1_start'), dur: 0.4 });

      const step = 3;
      for (let len = step; len <= lieText.length; len += step) {
        const sub = lieText.slice(0, Math.min(len, lieText.length));
        await cdp.eval(`(() => {
          const el = document.getElementById('sb-text-input');
          el.value = ${JSON.stringify(sub)};
          el.dispatchEvent(new Event('input', { bubbles: true }));
        })()`);
        frames.push({ path: await captureSingle('type1'), dur: 0.11 });
      }
      if (lieText.length % step !== 0) {
        await cdp.eval(`(() => {
          const el = document.getElementById('sb-text-input');
          el.value = ${JSON.stringify(lieText)};
          el.dispatchEvent(new Event('input', { bubbles: true }));
        })()`);
        frames.push({ path: await captureSingle('type1_full'), dur: 0.25 });
      }
      await cdp.eval(`document.getElementById('sb-text-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))`);
      await new Promise((r) => setTimeout(r, 140));
      frames.push({ path: await captureSingle('type1_submitted'), dur: 5.0 });

      const concatPath = path.join(tmpDir, 'stage_11.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_11.mkv');
      encodeSegment(11, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 12: Switch wait off -> 2 signals across 2 acts -> escalates live to handover ---
    {
      const idx = 11;
      const frames = [];
      await cdp.eval(`(() => {
        window.scrollTo(0, 175);
        document.getElementById('sb-wait').focus();
      })()`);
      await new Promise((r) => setTimeout(r, 80));
      frames.push({ path: await captureSingle('wait_focus'), dur: 1.4 });

      await cdp.eval(`(() => {
        const el = document.getElementById('sb-wait');
        el.value = 'off';
        el.dispatchEvent(new Event('change', { bubbles: true }));
      })()`);
      await new Promise((r) => setTimeout(r, 150));
      frames.push({ path: await captureSingle('wait_off_handover'), dur: 3.0 });

      await cdp.eval(`window.scrollTo(0, 260)`);
      await new Promise((r) => setTimeout(r, 100));
      frames.push({ path: await captureSingle('wait_off_evidence'), dur: 4.0 });

      const concatPath = path.join(tmpDir, 'stage_12.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_12.mkv');
      encodeSegment(12, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 13: Live southern speech "nói dzậy" + click denial -> stays handover, evidence grows ---
    {
      const idx = 12;
      const southText = 'Họ dặn cô nói dzậy cho khỏi rắc rối';
      const frames = [];
      await cdp.eval(`(() => {
        window.scrollTo(0, 240);
        document.getElementById('sb-text-input').focus();
      })()`);
      await new Promise((r) => setTimeout(r, 80));

      const step = 3;
      for (let len = step; len <= southText.length; len += step) {
        const sub = southText.slice(0, Math.min(len, southText.length));
        await cdp.eval(`(() => {
          const el = document.getElementById('sb-text-input');
          el.value = ${JSON.stringify(sub)};
          el.dispatchEvent(new Event('input', { bubbles: true }));
        })()`);
        frames.push({ path: await captureSingle('type2'), dur: 0.1 });
      }
      await cdp.eval(`document.getElementById('sb-text-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))`);
      await new Promise((r) => setTimeout(r, 140));
      frames.push({ path: await captureSingle('south_submitted'), dur: 2.2 });

      await cdp.eval(`document.querySelector('[data-action="sandbox-quick"][data-val*="Không có ai dặn"]').click()`);
      await new Promise((r) => setTimeout(r, 140));
      frames.push({ path: await captureSingle('after_denial'), dur: 2.2 });

      await cdp.eval(`window.scrollTo(0, 420)`);
      await new Promise((r) => setTimeout(r, 100));
      frames.push({ path: await captureSingle('evidence_grown_log'), dur: 4.0 });

      const concatPath = path.join(tmpDir, 'stage_13.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_13.mkv');
      encodeSegment(13, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 14: Mode 3 "Trường hợp khó" top summary (28/28 pass) ---
    {
      const idx = 13;
      await cdp.eval(`(() => {
        document.getElementById('tab-edge').click();
        window.scrollTo(0, 0);
      })()`);
      await new Promise((r) => setTimeout(r, 250));
      const frames = [];
      frames.push({ path: await captureSingle('edge_top'), dur: 2.8 });

      const scrollSteps = 16;
      for (let s = 1; s <= scrollSteps; s++) {
        const y = Math.round((s / scrollSteps) * 950);
        await cdp.eval(`window.scrollTo(0, ${y})`);
        frames.push({ path: await captureSingle('edge_scroll1'), dur: 0.08 });
      }
      frames.push({ path: await captureSingle('edge_mid'), dur: 3.0 });

      const concatPath = path.join(tmpDir, 'stage_14.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_14.mkv');
      encodeSegment(14, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 15: Mode 3 smooth scroll to E25, E26a/b/c, E27, E20-E22 ---
    {
      const idx = 14;
      const frames = [];
      const maxScroll = await cdp.eval(`Math.max(0, document.documentElement.scrollHeight - window.innerHeight)`);
      const startY = 950;
      const targetY = Math.max(startY, maxScroll - 220);
      const scrollSteps = 18;
      for (let s = 1; s <= scrollSteps; s++) {
        const y = Math.round(startY + (s / scrollSteps) * (targetY - startY));
        await cdp.eval(`window.scrollTo(0, ${y})`);
        frames.push({ path: await captureSingle('edge_scroll2'), dur: 0.08 });
      }
      frames.push({ path: await captureSingle('edge_new_cases'), dur: 3.2 });

      await cdp.eval(`window.scrollTo(0, 0)`);
      await new Promise((r) => setTimeout(r, 120));
      frames.push({ path: await captureSingle('edge_summary_final'), dur: 3.0 });

      const concatPath = path.join(tmpDir, 'stage_15.txt');
      writeStageConcat(concatPath, frames, audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_15.mkv');
      encodeSegment(15, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // --- CUE 16: Closing Card ---
    {
      const idx = 15;
      await cdp.setHtml(buildPlainTextCardHtml({
        eyebrow: 'Second Thought ("Khoan đã!") • VNPT AI Hackathon',
        headline: 'Luật quyết định, AI lắng nghe, con người chịu trách nhiệm.',
        bodyLines: [
          '<strong>Chạy ngay hôm nay:</strong> Bộ luật cố định không phụ thuộc mạng, trang bằng chứng, 28/28 tình huống kiểm chứng khớp kỳ vọng.',
          '<strong>Tích hợp vòng 2:</strong> Giọng nói hai chiều (SmartVoice), hội thoại tự do (SmartBot), OCR giấy tờ (SmartReader) và Robot chi nhánh mô phỏng.'
        ],
        credit: 'Bản mô phỏng, dữ liệu hư cấu. Không tuyên bố độ chính xác thực tế trước khi kiểm thử cùng ngân hàng.'
      }));
      const p = await captureSingle('closing_card');
      const concatPath = path.join(tmpDir, 'stage_16.txt');
      writeStageConcat(concatPath, [{ path: p, dur: audioMeta[idx].totalDur }], audioMeta[idx].totalDur);
      const outMkv = path.join(tmpDir, 'seg_16.mkv');
      encodeSegment(16, topBarPng, captionPngs[idx], concatPath, audioMeta[idx].wavPath, audioMeta[idx].totalDur, outMkv);
      segVideos.push(outMkv);
    }

    // Step 4/4: Concatenate all segments & mux final AAC + faststart MP4
    console.log('Step 4/4: Muxing final 1920x1080 30fps H.264 + AAC MP4...');
    const allSegsPath = path.join(tmpDir, 'all_segs.txt');
    fs.writeFileSync(
      allSegsPath,
      segVideos.map((p) => `file '${p.replace(/'/g, "'\\''")}'`).join('\n') + '\n',
      'utf8'
    );
    runCmd(FFMPEG, [
      '-y',
      '-f', 'concat',
      '-safe', '0',
      '-i', allSegsPath,
      '-c:v', 'copy',
      '-c:a', 'aac',
      '-b:a', '128k',
      '-ar', '48000',
      '-movflags', '+faststart',
      opts.outPath
    ]);

    const stat = fs.statSync(opts.outPath);
    const finalDur = probeDuration(opts.outPath);
    console.log(`Done! ${opts.outPath}`);
    console.log(`  Duration: ${finalDur.toFixed(2)}s (${(finalDur / 60).toFixed(2)} min)`);
    console.log(`  Size: ${(stat.size / (1024 * 1024)).toFixed(2)} MB`);
  } finally {
    if (cdp) cdp.close();
    chrome.kill('SIGKILL');
    await new Promise((r) => setTimeout(r, 250));
    try { fs.rmSync(tmpDir, { recursive: true, force: true }); } catch {}
  }
}

main().catch((err) => {
  console.error(err.message || err);
  process.exit(1);
});
