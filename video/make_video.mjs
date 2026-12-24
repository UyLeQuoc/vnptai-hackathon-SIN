#!/usr/bin/env node
// Build script for proposal/dist/SecondThought_Demo.mp4
// Follows video/script.md line by line (lines 1 to 17).
// Uses: Node.js + headless Google Chrome (DevTools Protocol) + /opt/homebrew/bin/ffmpeg
//
// - Lines 1 to 3: from --film-dir (default video/film) 01.mp4..03.mp4 when all three exist
//   (own sound, 1920x1080 @ 30fps, burned-in VI caption, EN subtitle & "Cảnh dựng bằng AI, nhân vật hư cấu");
//   otherwise three plain white-on-black cards, one sentence each.
// - Line 4: 0.5 s of black, then "Khoan đã!" alone, held for at least a full second in silence.
// - Lines 5 to 7: credited real-case and regulation cards [S13], [S24], [S1].
// - Lines 8 to 13: live high-DPI zoomed prototype views (key UI text >= 28 px in 1080p) with calm cuts/pans;
//   Lines 12 & 13 type and click for real in "Thử qua mặt" (lie -> denial -> wait off -> split transfer).
// - Line 14: bar chart card comparing 5/29 vs 21/29 on unseen simulated cases ("dữ liệu giả lập").
// - Line 15: "Today / Round 2" card explaining fixed rules today vs SmartBot & SmartVoice in round 2.
// - Line 16: 04.mp4 if it exists in --film-dir (1920x1080 @ 30fps, own sound or mixed with 16.m4a,
//   burned-in VI/EN captions & AI note); otherwise a calm closing-thought card.
// - Line 17: closing card ("Second Thought. Khoan đã!") with silent line:
//   "Luật quyết định. AI lắng nghe. Con người chịu trách nhiệm."
// - Optional --voice-dir <folder>: owner's own recordings for lines 04..17 (04.m4a/.wav/.mp3 .. 17.m4a).
// - Never uses macOS System Voices. All temporary files live under os.tmpdir().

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
const DEFAULT_FILM_DIR = path.join(REPO_ROOT, 'video', 'film');
const DIST_DIR = path.join(REPO_ROOT, 'proposal', 'dist');
const DEFAULT_MP4_OUT = path.join(DIST_DIR, 'SecondThought_Demo.mp4');

const WIDTH = 1920;
const HEIGHT = 1080;
const TOP_BAR_H = 40;
const CAPTION_H = 136;
const STAGE_H = HEIGHT - TOP_BAR_H - CAPTION_H; // 904
const STAGE_ASPECT = WIDTH / STAGE_H; // 2.12389...
const FPS = 30;
const READING_CHARS_PER_SEC = 13.2;
const VOICE_EXTS = ['.m4a', '.wav', '.mp3'];

const PERSISTENT_NOTE = 'Bản mô phỏng, dữ liệu hư cấu';
const FILM_AI_NOTE = 'Cảnh dựng bằng AI, nhân vật hư cấu';

// Exact lines 1 to 3 from video/script.md
const OPENING_LINES = [
  {
    id: '01',
    vi: 'Ngân hàng hỏi thì bác cứ nói chuyển cho con làm nhà nhé.',
    en: "If the bank asks, just say it is for your child's house.",
    cardDur: 5.2
  },
  {
    id: '02',
    vi: 'Đừng kể với ai trong nhà.',
    en: "Don't tell anyone at home.",
    cardDur: 3.8
  },
  {
    id: '03',
    vi: 'Tôi chuyển cho con làm nhà.',
    en: "It is for my child's house.",
    cardDur: 4.2
  }
];

const BLACK_DUR = 0.5;

const COMMON_X264_ARGS = [
  '-c:v', 'libx264',
  '-profile:v', 'high',
  '-level', '4.1',
  '-preset', 'fast',
  '-crf', '20',
  '-pix_fmt', 'yuv420p',
  '-r', String(FPS),
  '-g', String(FPS * 2),
  '-video_track_timescale', '30000'
];

function parseArgs(argv) {
  let voiceDir = null;
  let filmDir = DEFAULT_FILM_DIR;
  let outPath = DEFAULT_MP4_OUT;
  let writeSrt = true;

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') {
      console.log(
        'Usage: node video/make_video.mjs [--film-dir <folder>] [--voice-dir <folder>] [--out <file.mp4>] [--no-srt]'
      );
      process.exit(0);
    } else if (arg === '--film-dir') {
      filmDir = argv[++i];
      if (!filmDir) throw new Error('--film-dir requires a folder path');
    } else if (arg.startsWith('--film-dir=')) {
      filmDir = arg.slice('--film-dir='.length);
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
    filmDir: path.resolve(filmDir),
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
  const cues = new Map();
  const blocks = mdText.split(/^##\s+/m).slice(1);
  for (const block of blocks) {
    const lines = block.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    const header = lines[0] || '';
    const idMatch = header.match(/CUE\s+(\d+)/i);
    const viLine = lines.find((l) => l.startsWith('VI:'));
    const enLine = lines.find((l) => l.startsWith('EN:'));
    if (!idMatch || !viLine || !enLine) continue;
    const id = idMatch[1].padStart(2, '0');
    cues.set(id, {
      id,
      title: header,
      vi: viLine.slice(3).trim(),
      en: enLine.slice(3).trim()
    });
  }
  for (let n = 4; n <= 17; n++) {
    const id = String(n).padStart(2, '0');
    if (!cues.has(id)) throw new Error(`Missing CUE ${id} in video/narration.vi.md`);
  }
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

function hasAudioStream(filePath) {
  const out = runCmd(FFPROBE, [
    '-v', 'error',
    '-select_streams', 'a',
    '-show_entries', 'stream=codec_type',
    '-of', 'csv=p=0',
    filePath
  ]);
  return out.trim().length > 0;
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

function resolveFilmClips(filmDir) {
  const exists = (name) => {
    const p = path.join(filmDir, name);
    return fs.existsSync(p) && fs.statSync(p).isFile() ? p : null;
  };
  const c01 = exists('01.mp4');
  const c02 = exists('02.mp4');
  const c03 = exists('03.mp4');
  const c04 = exists('04.mp4');
  const hasOpening = Boolean(c01 && c02 && c03);
  if (!hasOpening && (c01 || c02 || c03)) {
    console.warn(
      `Warning: partial opening film clips in ${filmDir} (need all of 01.mp4, 02.mp4, 03.mp4). Falling back to white-on-black text cards.`
    );
  }
  return {
    hasOpening,
    opening: hasOpening ? [
      { id: '01', path: c01, dur: snapToFrame(probeDuration(c01)), hasAudio: hasAudioStream(c01) },
      { id: '02', path: c02, dur: snapToFrame(probeDuration(c02)), hasAudio: hasAudioStream(c02) },
      { id: '03', path: c03, dur: snapToFrame(probeDuration(c03)), hasAudio: hasAudioStream(c03) }
    ] : [],
    closing: c04
      ? { id: '04', path: c04, dur: snapToFrame(probeDuration(c04)), hasAudio: hasAudioStream(c04) }
      : null
  };
}

function resolveVoiceFiles(cuesMap, voiceDir) {
  if (!fs.existsSync(voiceDir) || !fs.statSync(voiceDir).isDirectory()) {
    throw new Error(`Voice directory does not exist: ${voiceDir}`);
  }
  const found = new Map();
  const missing = [];
  for (const id of cuesMap.keys()) {
    let matched = null;
    for (const ext of VOICE_EXTS) {
      const candidate = path.join(voiceDir, `${id}${ext}`);
      if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) {
        matched = candidate;
        break;
      }
    }
    if (matched) found.set(id, matched);
    else missing.push(`${id}.m4a (or ${id}.wav / ${id}.mp3)`);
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

// Minimum calm reading & visual-action durations for lines 04..17
const MIN_LINE_DUR = {
  '04': 2.4, // Line 4 ("Khoan đã!") held alone in silence for >= 1 full second
  '05': 9.8,
  '06': 8.2,
  '07': 9.6,
  '08': 10.6,
  '09': 8.4,
  '10': 7.8,
  '11': 8.6,
  '12': 9.6, // 4 real live actions: lie, denial, wait off, split transfer
  '13': 8.2,
  '14': 10.2,
  '15': 9.2,
  '16': 5.8,
  '17': 6.4 // Silent reading of "Luật quyết định. AI lắng nghe. Con người chịu trách nhiệm."
};

function defaultCueDuration(cue) {
  const chars = [...cue.vi].length;
  const readingSec = chars / READING_CHARS_PER_SEC;
  return snapToFrame(Math.max(MIN_LINE_DUR[cue.id] || 4.0, readingSec));
}

function buildAudioForCue(cue, voiceFile, tmpDir) {
  const readingDur = defaultCueDuration(cue);
  const outWav = path.join(tmpDir, `cue_${cue.id}.wav`);

  if (!voiceFile) {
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

  // Rule for line 4: hold alone for a full second in silence after the word
  // Rule for line 17: silent pause for reading the closing tagline
  const leadInSec = cue.id === '04' ? 0.15 : 0.25;
  const tailPadSec = cue.id === '04' ? 1.25 : cue.id === '17' ? 3.2 : 0.45;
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
    this.consoleErrors = [];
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
      } else if (msg.method === 'Runtime.consoleAPICalled' && msg.params.type === 'error') {
        const text = (msg.params.args || []).map((a) => a.value || a.description || '').join(' ');
        this.consoleErrors.push(`console.error: ${text}`);
      } else if (msg.method === 'Runtime.exceptionThrown') {
        const d = msg.params.exceptionDetails || {};
        this.consoleErrors.push(`exception: ${d.text || ''} ${(d.exception && d.exception.description) || ''}`);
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
  async setViewport(width, height, deviceScaleFactor = 1) {
    await this.send('Emulation.setDeviceMetricsOverride', {
      width, height, deviceScaleFactor, mobile: false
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
  async screenshot(outPath, opts = {}) {
    const params = { format: 'png' };
    if (opts.clip) params.clip = opts.clip;
    if (opts.captureBeyondViewport) params.captureBeyondViewport = true;
    if (opts.omitBackground) {
      await this.send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
    }
    const { data } = await this.send('Page.captureScreenshot', params);
    if (opts.omitBackground) {
      await this.send('Emulation.setDefaultBackgroundColorOverride');
    }
    fs.writeFileSync(outPath, Buffer.from(data, 'base64'));
  }
  close() {
    try { this.ws.close(); } catch {}
  }
}

// ================= HTML CARD & OVERLAY BUILDERS =================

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
    .left { font-size: 16px; font-weight: 700; letter-spacing: 0.01em; color: #CBE4F2; }
    .pill {
      background: #FEF3C7; color: #78350F; border: 1.5px solid #D97706;
      border-radius: 999px; padding: 3px 16px; font-size: 15px; font-weight: 800;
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
      gap: 7px; padding: 10px 64px; border-top: 2px solid #1E4463; text-align: center;
    }
    .vi {
      font-size: 29px; font-weight: 700; line-height: 1.24; color: #FFFFFF;
      max-width: 1792px;
    }
    .en {
      font-size: 20px; font-weight: 500; line-height: 1.22; color: #BDD4E7;
      max-width: 1792px;
    }
  </style></head><body>
    <div class="vi">${escHtml(viText)}</div>
    <div class="en">${escHtml(enText)}</div>
  </body></html>`;
}

// Rule from video/script.md: "Without film clips, lines 1 to 3 appear as three plain cards,
// one sentence each, white on black." + Always on screen: "Bản mô phỏng, dữ liệu hư cấu".
function buildWhiteOnBlackCardHtml(viSentence, enSubtitle) {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${WIDTH}px; height: ${HEIGHT}px; overflow: hidden;
      background: #000000; color: #FFFFFF;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      position: relative;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      padding: 80px 140px; text-align: center;
    }
    .sim-pill {
      position: absolute; top: 26px; right: 32px;
      background: rgba(254, 243, 199, 0.14);
      color: #FDE68A;
      border: 1.5px solid rgba(245, 158, 11, 0.65);
      border-radius: 999px;
      padding: 6px 18px;
      font-size: 18px; font-weight: 700;
    }
    .sentence {
      font-size: 56px; font-weight: 700; line-height: 1.32; color: #FFFFFF;
      max-width: 1480px;
    }
    .en {
      position: absolute; left: 80px; right: 80px; bottom: 48px;
      font-size: 24px; font-weight: 500; color: #A8B8C8;
      text-align: center;
    }
  </style></head><body>
    <div class="sim-pill">${escHtml(PERSISTENT_NOTE)}</div>
    <div class="sentence">“${escHtml(viSentence)}”</div>
    <div class="en">${escHtml(enSubtitle)}</div>
  </body></html>`;
}

// Line 4: "Black, then the word alone" — "Khoan đã!" / "Hold on!"
function buildKhoanDaAloneHtml(viText, enText) {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${WIDTH}px; height: ${HEIGHT}px; overflow: hidden;
      background: #000000; color: #FFFFFF;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      position: relative;
      display: flex; align-items: center; justify-content: center;
      text-align: center;
    }
    .sim-pill {
      position: absolute; top: 26px; right: 32px;
      background: rgba(254, 243, 199, 0.14);
      color: #FDE68A;
      border: 1.5px solid rgba(245, 158, 11, 0.65);
      border-radius: 999px;
      padding: 6px 18px;
      font-size: 18px; font-weight: 700;
    }
    h1 {
      font-size: 132px; font-weight: 900; color: #FBBF24;
      letter-spacing: -0.02em; line-height: 1.05;
    }
    .en {
      position: absolute; left: 80px; right: 80px; bottom: 48px;
      font-size: 26px; font-weight: 600; color: #CBD5E1;
      text-align: center;
    }
  </style></head><body>
    <div class="sim-pill">${escHtml(PERSISTENT_NOTE)}</div>
    <h1>${escHtml(viText)}</h1>
    <div class="en">${escHtml(enText)}</div>
  </body></html>`;
}

function buildFilmOverlayHtml(viText, enText) {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: ${WIDTH}px; height: ${HEIGHT}px; overflow: hidden;
      background: transparent;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      position: relative;
    }
    .ai-note {
      position: absolute; top: 26px; right: 32px;
      background: rgba(7, 21, 36, 0.88);
      color: #FEF3C7;
      border: 2px solid #F59E0B;
      border-radius: 999px;
      padding: 8px 22px;
      font-size: 22px; font-weight: 800;
      letter-spacing: 0.01em;
      box-shadow: 0 6px 20px rgba(0,0,0,0.45);
    }
    .sub-wrap {
      position: absolute; left: 0; right: 0; bottom: 0;
      padding: 28px 76px 26px;
      background: linear-gradient(180deg, rgba(7,21,36,0) 0%, rgba(7,21,36,0.82) 28%, rgba(7,21,36,0.95) 100%);
      display: flex; flex-direction: column; align-items: center; gap: 8px;
      text-align: center;
    }
    .vi {
      font-size: 32px; font-weight: 800; line-height: 1.25; color: #FFFFFF;
      text-shadow: 0 2px 10px rgba(0,0,0,0.85);
      max-width: 1760px;
    }
    .en {
      font-size: 22px; font-weight: 600; line-height: 1.24; color: #D4E4F2;
      text-shadow: 0 2px 8px rgba(0,0,0,0.85);
      max-width: 1760px;
    }
  </style></head><body>
    <div class="ai-note">${escHtml(FILM_AI_NOTE)}</div>
    <div class="sub-wrap">
      <div class="vi">${escHtml(viText)}</div>
      <div class="en">${escHtml(enText)}</div>
    </div>
  </body></html>`;
}

function buildPlainTextCardHtml({ eyebrow, headline, bodyLines, credit, accent = '#F59E0B', centered = false }) {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${WIDTH}px; height: ${STAGE_H}px; overflow: hidden;
      background: #0D2235; color: #F8FAFC;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      display: flex; align-items: center; justify-content: center;
      padding: 56px 110px;
    }
    .card {
      width: 100%; max-width: 1520px;
      background: rgba(255,255,255,0.06); border: 2px solid rgba(140,192,214,0.34);
      border-radius: 28px; padding: 54px 68px;
      display: flex; flex-direction: column; gap: 24px;
      text-align: ${centered ? 'center' : 'left'};
      align-items: ${centered ? 'center' : 'stretch'};
    }
    .eyebrow {
      font-size: 24px; font-weight: 800; color: ${accent};
      letter-spacing: 0.02em; text-transform: uppercase;
    }
    h1 {
      font-size: ${centered ? '64px' : '56px'}; font-weight: 800; line-height: 1.18;
      letter-spacing: -0.015em; color: #F8FAFC;
    }
    .body {
      display: flex; flex-direction: column; gap: 16px;
      font-size: 33px; line-height: 1.42; color: #D4E2EE;
    }
    .body strong { color: #FFFFFF; }
    .credit {
      margin-top: 8px; padding-top: 20px; width: 100%;
      border-top: 1px solid rgba(140,192,214,0.34);
      font-size: 24px; color: #9BB8D1; font-weight: 600;
    }
  </style></head><body>
    <div class="card">
      ${eyebrow ? `<div class="eyebrow">${escHtml(eyebrow)}</div>` : ''}
      <h1>${escHtml(headline)}</h1>
      ${bodyLines.length ? `<div class="body">${bodyLines.map((l) => `<p>${l}</p>`).join('')}</div>` : ''}
      ${credit ? `<div class="credit">${escHtml(credit)}</div>` : ''}
    </div>
  </body></html>`;
}

// Line 14: Bar chart comparing 5/29 and 21/29, marked "dữ liệu giả lập"
// All numbers verbatim from eval/README.md ("Second set", cases-b.jsonl)
function buildBarChartCardHtml() {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${WIDTH}px; height: ${STAGE_H}px; overflow: hidden;
      background: #0D2235; color: #F8FAFC;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      display: flex; align-items: center; justify-content: center;
      padding: 40px 100px;
    }
    .card {
      width: 100%; max-width: 1580px;
      background: rgba(255,255,255,0.06); border: 2px solid rgba(140,192,214,0.34);
      border-radius: 28px; padding: 44px 58px;
      display: flex; flex-direction: column; gap: 22px;
    }
    .top-row {
      display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
    }
    .eyebrow {
      font-size: 23px; font-weight: 800; color: #FBBF24;
      letter-spacing: 0.02em; text-transform: uppercase;
    }
    .sim-tag {
      background: #FEF3C7; color: #78350F; border: 2px solid #D97706;
      border-radius: 999px; padding: 5px 18px; font-size: 21px; font-weight: 800;
    }
    h1 {
      font-size: 48px; font-weight: 800; line-height: 1.18; color: #FFFFFF;
    }
    .bars { display: flex; flex-direction: column; gap: 18px; margin-top: 6px; }
    .row {
      background: rgba(255,255,255,0.05); border: 1.5px solid rgba(140,192,214,0.25);
      border-radius: 16px; padding: 18px 24px;
      display: flex; flex-direction: column; gap: 11px;
    }
    .row--main {
      background: rgba(20, 122, 87, 0.24); border: 2px solid #34D399;
    }
    .row-head {
      display: flex; justify-content: space-between; align-items: baseline; gap: 16px;
    }
    .label { font-size: 31px; font-weight: 800; color: #F8FAFC; }
    .stat { font-size: 34px; font-weight: 900; color: #FBBF24; font-variant-numeric: tabular-nums; }
    .row--main .stat { color: #6EE7B7; }
    .track {
      height: 26px; border-radius: 999px; background: rgba(255,255,255,0.12); overflow: hidden;
    }
    .fill { height: 100%; border-radius: 999px; background: #64748B; }
    .fill--amber { background: #F59E0B; }
    .fill--green { background: #10B981; }
    .credit {
      padding-top: 16px; border-top: 1px solid rgba(140,192,214,0.32);
      font-size: 23px; color: #9BB8D1; font-weight: 600; line-height: 1.38;
    }
  </style></head><body>
    <div class="card">
      <div class="top-row">
        <div class="eyebrow">Bộ tình huống giả lập chưa từng thấy • 120 ca do AI tạo</div>
        <div class="sim-tag">Dữ liệu giả lập</div>
      </div>
      <h1>Nạn nhân bị dặn lời: chỉ hỏi mục đích 5/29 — Second Thought 21/29</h1>
      <div class="bars">
        <div class="row">
          <div class="row-head">
            <span class="label">Chỉ chờ 24 giờ</span>
            <span class="stat">0 / 29</span>
          </div>
          <div class="track"><div class="fill" style="width:1%;"></div></div>
        </div>
        <div class="row">
          <div class="row-head">
            <span class="label">Chỉ hỏi mục đích chuyển tiền</span>
            <span class="stat">5 / 29 (17,2%)</span>
          </div>
          <div class="track"><div class="fill fill--amber" style="width:17.2%;"></div></div>
        </div>
        <div class="row row--main">
          <div class="row-head">
            <span class="label">Second Thought (bộ luật từ khóa hôm nay)</span>
            <span class="stat">21 / 29 (72,4%)</span>
          </div>
          <div class="track"><div class="fill fill--green" style="width:72.4%;"></div></div>
        </div>
      </div>
      <div class="credit">
        Bộ thử tổng hợp chưa từng thấy (60 ca lừa đảo gồm 29 ca bị dặn lời, 60 giao dịch thật; 100% dữ liệu giả lập). Không phải độ chính xác thực tế.
      </div>
    </div>
  </body></html>`;
}

// Line 15: "Today / Round 2" card
function buildTodayRound2CardHtml() {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${WIDTH}px; height: ${STAGE_H}px; overflow: hidden;
      background: #0D2235; color: #F8FAFC;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      display: flex; align-items: center; justify-content: center;
      padding: 40px 92px;
    }
    .wrap {
      width: 100%; max-width: 1620px;
      display: flex; flex-direction: column; gap: 22px;
    }
    .eyebrow {
      font-size: 23px; font-weight: 800; color: #7CC4E0;
      letter-spacing: 0.02em; text-transform: uppercase;
    }
    h1 {
      font-size: 48px; font-weight: 800; line-height: 1.18; color: #FFFFFF;
    }
    .cols {
      display: grid; grid-template-columns: 1fr 1fr; gap: 26px;
    }
    .col {
      background: rgba(255,255,255,0.06); border: 2px solid rgba(140,192,214,0.34);
      border-radius: 24px; padding: 34px 38px;
      display: flex; flex-direction: column; gap: 18px;
    }
    .col--today { border-color: #34D399; background: rgba(20, 122, 87, 0.16); }
    .col--r2 { border-color: #F59E0B; background: rgba(217, 119, 6, 0.12); }
    .badge {
      display: inline-block; width: fit-content;
      border-radius: 999px; padding: 6px 18px; font-size: 22px; font-weight: 800;
    }
    .col--today .badge { background: #10B981; color: #052E1E; }
    .col--r2 .badge { background: #F59E0B; color: #3D1F00; }
    ul {
      list-style: none; display: flex; flex-direction: column; gap: 16px;
      font-size: 29px; line-height: 1.38; color: #E2ECF5;
    }
    li strong { color: #FFFFFF; }
    .credit {
      font-size: 23px; color: #9BB8D1; font-weight: 600;
    }
  </style></head><body>
    <div class="wrap">
      <div class="eyebrow">Phạm vi trung thực • Xây theo tầng</div>
      <h1>Hôm nay chạy bộ luật cố định — Vòng 2 nối VNPT AI</h1>
      <div class="cols">
        <div class="col col--today">
          <div class="badge">Hôm nay • Đang chạy ngay</div>
          <ul>
            <li><strong>Bộ luật cố định</strong> chạy không cần mạng — <strong>27 tình huống, 28 lượt kiểm</strong> đều khớp.</li>
            <li><strong>Thẻ kịch bản</strong> đọc trước lời kẻ gian &amp; <strong>trang bằng chứng</strong> cho chuyên viên.</li>
            <li><strong>Giới hạn đo được:</strong> luật từ khóa chỉ nghe được 79/155 (51,0%) tín hiệu trong lời nói tự do.</li>
          </ul>
        </div>
        <div class="col col--r2">
          <div class="badge">Vòng 2 • Dự kiến tích hợp VNPT AI</div>
          <ul>
            <li><strong>SmartBot:</strong> hiểu lời nói tự do để điền đúng danh sách tín hiệu cố định.</li>
            <li><strong>SmartVoice:</strong> hội thoại giọng nói hai chiều &amp; tóm tắt cho chuyên viên.</li>
            <li><strong>SmartReader &amp; GenAI Robot:</strong> đọc giấy tờ thật và tiếp nối hồ sơ tại chi nhánh.</li>
          </ul>
        </div>
      </div>
      <div class="credit">
        Số đo 79/155 (51,0%) đến từ cùng bộ thử tổng hợp chưa từng thấy (dữ liệu giả lập). Quy tắc quyết định vẫn cố định ở cả hai vòng.
      </div>
    </div>
  </body></html>`;
}

// Line 17: Closing card with silent line "Luật quyết định. AI lắng nghe. Con người chịu trách nhiệm."
function buildClosingCardHtml() {
  return `<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      width: ${WIDTH}px; height: ${STAGE_H}px; overflow: hidden;
      background: #0D2235; color: #F8FAFC;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      display: flex; align-items: center; justify-content: center;
      padding: 56px 110px; text-align: center;
    }
    .card {
      width: 100%; max-width: 1500px;
      background: rgba(255,255,255,0.06); border: 2px solid rgba(140,192,214,0.34);
      border-radius: 28px; padding: 68px 72px;
      display: flex; flex-direction: column; align-items: center; gap: 28px;
    }
    .brand {
      font-size: 76px; font-weight: 900; color: #FBBF24; letter-spacing: -0.02em; line-height: 1.1;
    }
    .tagline {
      font-size: 42px; font-weight: 800; color: #FFFFFF; line-height: 1.32;
    }
    .credit {
      margin-top: 12px; padding-top: 22px; width: 100%;
      border-top: 1px solid rgba(140,192,214,0.32);
      font-size: 24px; color: #9BB8D1; font-weight: 600;
    }
  </style></head><body>
    <div class="card">
      <div class="brand">Second Thought. Khoan đã!</div>
      <div class="tagline">Luật quyết định. AI lắng nghe. Con người chịu trách nhiệm.</div>
      <div class="credit">Bản mô phỏng, dữ liệu hư cấu. Không tuyên bố độ chính xác thực tế trước khi kiểm thử cùng ngân hàng.</div>
    </div>
  </body></html>`;
}

// ================= DOM CAMERA HELPERS =================

async function getDocMetrics(cdp) {
  return cdp.eval(`(() => ({
    width: document.documentElement.scrollWidth,
    height: document.documentElement.scrollHeight
  }))()`);
}

async function getElRect(cdp, selector) {
  const r = await cdp.eval(`(() => {
    const el = document.querySelector(${JSON.stringify(selector)});
    if (!el) return null;
    const b = el.getBoundingClientRect();
    return {
      x: b.left + window.scrollX,
      y: b.top + window.scrollY,
      width: b.width,
      height: b.height
    };
  })()`);
  if (!r) throw new Error(`Element not found for camera target: ${selector}`);
  return r;
}

async function setDimSelectors(cdp, selectors, opacity = 0.08) {
  await cdp.eval(`(() => {
    const sels = ${JSON.stringify(selectors)};
    for (const s of sels) {
      document.querySelectorAll(s).forEach((el) => { el.style.opacity = '${opacity}'; });
    }
  })()`);
}

async function clearDimSelectors(cdp, selectors) {
  await cdp.eval(`(() => {
    const sels = ${JSON.stringify(selectors)};
    for (const s of sels) {
      document.querySelectorAll(s).forEach((el) => { el.style.opacity = ''; });
    }
  })()`);
}

function makeCamRect({ centerX, topY, camW, docW, docH }) {
  const w = Math.min(camW, docW);
  const h = w / STAGE_ASPECT;
  let x = centerX - w / 2;
  if (x < 0) x = 0;
  if (x + w > docW) x = Math.max(0, docW - w);
  let y = topY;
  if (y < 0) y = 0;
  if (docH > h && y + h > docH) y = Math.max(0, docH - h);
  return { x, y, w, h, zoom: WIDTH / w };
}

async function captureCameraStill(cdp, cam, outPath, label, refFontPx = 18) {
  await cdp.screenshot(outPath, {
    captureBeyondViewport: true,
    clip: {
      x: cam.x,
      y: cam.y,
      width: cam.w,
      height: cam.h,
      scale: WIDTH / cam.w
    }
  });
  const effPx = (refFontPx * cam.zoom).toFixed(1);
  console.log(`    shot ${label}: camW=${Math.round(cam.w)} zoom=${cam.zoom.toFixed(2)}x (~${effPx}px text @ ${refFontPx}px CSS)`);
  return outPath;
}

async function capturePanMaster(cdp, camStart, camEnd, outPath, label, refFontPx = 18) {
  const camW = camStart.w;
  const masterScale = WIDTH / camW;
  const minX = Math.min(camStart.x, camEnd.x);
  const minY = Math.min(camStart.y, camEnd.y);
  const maxX = Math.max(camStart.x + camStart.w, camEnd.x + camEnd.w);
  const maxY = Math.max(camStart.y + camStart.h, camEnd.y + camEnd.h);
  const bw = maxX - minX;
  const bh = maxY - minY;

  await cdp.screenshot(outPath, {
    captureBeyondViewport: true,
    clip: {
      x: minX,
      y: minY,
      width: bw,
      height: bh,
      scale: masterScale
    }
  });
  const effPx = (refFontPx * masterScale).toFixed(1);
  console.log(`    pan  ${label}: camW=${Math.round(camW)} zoom=${masterScale.toFixed(2)}x (~${effPx}px text @ ${refFontPx}px CSS)`);
  return {
    png: outPath,
    x0: (camStart.x - minX) * masterScale,
    y0: (camStart.y - minY) * masterScale,
    x1: (camEnd.x - minX) * masterScale,
    y1: (camEnd.y - minY) * masterScale
  };
}

// ================= FFMPEG SEGMENT ENCODERS =================

function writeStageConcat(concatPath, frames, totalDur) {
  if (!frames.length) throw new Error('No stage frames provided');
  const nonLast = frames.slice(0, -1);
  const nonLastSum = nonLast.reduce((s, f) => s + f.dur, 0);
  const maxNonLast = Math.max(1 / FPS, totalDur - 0.35);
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

function encodeComposedSegment(segLabel, topBarPng, captionPng, stageItems, audioWav, totalDur, outMkv, tmpDir) {
  const fixedSum = stageItems.slice(0, -1).reduce((s, it) => s + it.dur, 0);
  const scaleRatio = fixedSum > totalDur - 0.25 ? (totalDur - 0.25) / fixedSum : 1;
  const items = stageItems.map((it, idx) => ({
    ...it,
    dur: idx === stageItems.length - 1
      ? Math.max(1 / FPS, totalDur - stageItems.slice(0, -1).reduce((s, x) => s + Math.max(1 / FPS, x.dur * scaleRatio), 0))
      : Math.max(1 / FPS, it.dur * scaleRatio)
  }));

  const inputs = [
    '-loop', '1', '-framerate', String(FPS), '-t', totalDur.toFixed(6), '-i', topBarPng,
    '-loop', '1', '-framerate', String(FPS), '-t', totalDur.toFixed(6), '-i', captionPng,
    '-i', audioWav
  ];
  const filterParts = [];
  const stageStreamLabels = [];

  for (let i = 0; i < items.length; i++) {
    const it = items[i];
    const inIdx = 3 + i;
    const lbl = `s${i}`;
    if (it.type === 'still') {
      inputs.push('-loop', '1', '-framerate', String(FPS), '-t', it.dur.toFixed(6), '-i', it.png);
      filterParts.push(
        `[${inIdx}:v]scale=${WIDTH}:${STAGE_H}:flags=lanczos,setsar=1,fps=${FPS},trim=duration=${it.dur.toFixed(6)},setpts=PTS-STARTPTS[${lbl}]`
      );
    } else if (it.type === 'pan') {
      const holdIn = Math.min(it.holdIn ?? 0.5, it.dur * 0.28);
      const holdOut = Math.min(it.holdOut ?? 0.6, it.dur * 0.28);
      const moveDur = Math.max(0.2, it.dur - holdIn - holdOut);
      const dx = it.x1 - it.x0;
      const dy = it.y1 - it.y0;
      const easeExpr = `(0.5-0.5*cos(PI*clip((t-${holdIn.toFixed(4)})/${moveDur.toFixed(4)},0,1)))`;
      const xExpr = `max(0,min(iw-${WIDTH},${it.x0.toFixed(2)}+(${dx.toFixed(2)})*${easeExpr}))`;
      const yExpr = `max(0,min(ih-${STAGE_H},${it.y0.toFixed(2)}+(${dy.toFixed(2)})*${easeExpr}))`;
      inputs.push('-loop', '1', '-framerate', String(FPS), '-t', it.dur.toFixed(6), '-i', it.png);
      filterParts.push(
        `[${inIdx}:v]pad=iw+8:ih+8:0:0:color=#EEF3F7,` +
        `crop=w=${WIDTH}:h=${STAGE_H}:x='${xExpr}':y='${yExpr}',setsar=1,fps=${FPS},trim=duration=${it.dur.toFixed(6)},setpts=PTS-STARTPTS[${lbl}]`
      );
    } else if (it.type === 'concat') {
      const concatPath = path.join(tmpDir, `stage_${segLabel.replace(/\s+/g, '_')}_${i}.txt`);
      writeStageConcat(concatPath, it.frames, it.dur);
      inputs.push('-f', 'concat', '-safe', '0', '-i', concatPath);
      filterParts.push(
        `[${inIdx}:v]scale=${WIDTH}:${STAGE_H}:flags=lanczos,setsar=1,fps=${FPS},trim=duration=${it.dur.toFixed(6)},setpts=PTS-STARTPTS[${lbl}]`
      );
    } else {
      throw new Error(`Unknown stage item type: ${it.type}`);
    }
    stageStreamLabels.push(`[${lbl}]`);
  }

  let stageOut = '[s0]';
  if (stageStreamLabels.length > 1) {
    filterParts.push(`${stageStreamLabels.join('')}concat=n=${stageStreamLabels.length}:v=1:a=0[stage]`);
    stageOut = '[stage]';
  }

  filterParts.push(
    `[0:v]scale=${WIDTH}:${TOP_BAR_H},setsar=1[top]`,
    `[1:v]scale=${WIDTH}:${CAPTION_H},setsar=1[cap]`,
    `[top]${stageOut}[cap]vstack=inputs=3,fps=${FPS},format=yuv420p[v]`
  );

  runCmd(FFMPEG, [
    '-y',
    ...inputs,
    '-filter_complex', filterParts.join(';'),
    '-map', '[v]',
    '-map', '2:a',
    ...COMMON_X264_ARGS,
    '-ar', '48000',
    '-ac', '2',
    '-c:a', 'pcm_s16le',
    '-t', totalDur.toFixed(6),
    outMkv
  ]);
  console.log(`  [${segLabel}] encoded ${totalDur.toFixed(2)}s -> ${path.basename(outMkv)}`);
}

function encodeFullFrameStillSegment(segLabel, pngPath, audioWav, durSec, outMkv) {
  const args = [
    '-y',
    '-loop', '1', '-framerate', String(FPS), '-t', durSec.toFixed(6), '-i', pngPath
  ];
  if (audioWav) {
    args.push('-i', audioWav);
  } else {
    args.push('-f', 'lavfi', '-t', durSec.toFixed(6), '-i', 'anullsrc=r=48000:cl=stereo');
  }
  args.push(
    '-vf', `scale=${WIDTH}:${HEIGHT}:flags=lanczos,setsar=1,fps=${FPS},format=yuv420p`,
    '-map', '0:v',
    '-map', '1:a',
    ...COMMON_X264_ARGS,
    '-ar', '48000',
    '-ac', '2',
    '-c:a', 'pcm_s16le',
    '-t', durSec.toFixed(6),
    outMkv
  );
  runCmd(FFMPEG, args);
  console.log(`  [${segLabel}] encoded ${durSec.toFixed(2)}s -> ${path.basename(outMkv)}`);
}

function encodeBlackSegment(segLabel, durSec, outMkv) {
  runCmd(FFMPEG, [
    '-y',
    '-f', 'lavfi', '-t', durSec.toFixed(6), '-i', `color=c=black:s=${WIDTH}x${HEIGHT}:r=${FPS}`,
    '-f', 'lavfi', '-t', durSec.toFixed(6), '-i', 'anullsrc=r=48000:cl=stereo',
    '-map', '0:v',
    '-map', '1:a',
    ...COMMON_X264_ARGS,
    '-ar', '48000',
    '-ac', '2',
    '-c:a', 'pcm_s16le',
    '-t', durSec.toFixed(6),
    outMkv
  ]);
  console.log(`  [${segLabel}] encoded ${durSec.toFixed(2)}s black -> ${path.basename(outMkv)}`);
}

// Encode a film clip scaled to 1920x1080 @ 30fps with transparent overlay PNG.
// If optional voiceWav is passed (e.g. narrator on silent/ambient clip 04), mixes clip audio + voiceWav.
function encodeFilmClipSegment(clip, overlayPng, outMkv, voiceMeta = null) {
  const targetDur = voiceMeta ? snapToFrame(Math.max(clip.dur, voiceMeta.totalDur)) : clip.dur;
  const padTail = Math.max(0, targetDur - clip.dur);
  const args = [
    '-y',
    '-i', clip.path,
    '-loop', '1', '-framerate', String(FPS), '-t', targetDur.toFixed(6), '-i', overlayPng
  ];

  const vChain =
    `[0:v]scale=${WIDTH}:${HEIGHT}:force_original_aspect_ratio=decrease,` +
    `pad=${WIDTH}:${HEIGHT}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps=${FPS}` +
    (padTail > 0.02 ? `,tpad=stop_mode=clone:stop_duration=${padTail.toFixed(4)}` : '') +
    `,format=rgba[bg];[bg][1:v]overlay=0:0:format=auto,format=yuv420p[v]`;

  let filterComplex = vChain;
  let audioMap = '0:a:0';

  if (voiceMeta && voiceMeta.voiceDur > 0) {
    args.push('-i', voiceMeta.wavPath);
    if (clip.hasAudio) {
      filterComplex +=
        `;[0:a:0]aresample=48000,aformat=channel_layouts=stereo,volume=0.4,apad=whole_dur=${targetDur.toFixed(6)}[fa]` +
        `;[2:a:0]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur=${targetDur.toFixed(6)}[va]` +
        `;[fa][va]amix=inputs=2:duration=longest:normalize=0[a]`;
      audioMap = '[a]';
    } else {
      audioMap = '2:a:0';
    }
  } else if (!clip.hasAudio) {
    args.push('-f', 'lavfi', '-t', targetDur.toFixed(6), '-i', 'anullsrc=r=48000:cl=stereo');
    audioMap = '2:a:0';
  } else if (padTail > 0.02) {
    filterComplex += `;[0:a:0]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur=${targetDur.toFixed(6)}[a]`;
    audioMap = '[a]';
  }

  args.push(
    '-filter_complex', filterComplex,
    '-map', '[v]',
    '-map', audioMap,
    ...COMMON_X264_ARGS,
    '-ar', '48000',
    '-ac', '2',
    '-c:a', 'pcm_s16le',
    '-t', targetDur.toFixed(6),
    outMkv
  );
  runCmd(FFMPEG, args);
  const soundNote = voiceMeta && voiceMeta.voiceDur > 0
    ? (clip.hasAudio ? 'own sound + narrator' : 'narrator')
    : (clip.hasAudio ? 'own sound' : 'silent fallback');
  console.log(`  [film ${clip.id}] encoded ${targetDur.toFixed(2)}s (${soundNote}) -> ${path.basename(outMkv)}`);
  return targetDur;
}

// ================= MAIN BUILD PIPELINE =================

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const cuesMap = parseNarration(fs.readFileSync(NARRATION_PATH, 'utf8'));
  const film = resolveFilmClips(opts.filmDir);
  const voiceMap = opts.voiceDir ? resolveVoiceFiles(cuesMap, opts.voiceDir) : new Map();

  fs.mkdirSync(path.dirname(opts.outPath), { recursive: true });

  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'secondthought-video-'));
  const chromeProfile = path.join(tmpDir, 'chrome-profile');
  fs.mkdirSync(chromeProfile, { recursive: true });
  const port = 9240 + Math.floor(Math.random() * 400);

  console.log(`Working temp directory (outside repo): ${tmpDir}`);
  console.log(
    `Film directory: ${opts.filmDir} -> opening 01-03: ${film.hasOpening ? 'FOUND' : 'absent'}, closing 04: ${film.closing ? 'FOUND' : 'absent'}`
  );
  console.log(
    opts.voiceDir
      ? `Step 1/4: Preparing 14 narrator audio clips (04..17) from ${opts.voiceDir}...`
      : `Step 1/4: Preparing 14 silent timed narrator cues (04..17) from video/narration.vi.md...`
  );

  const audioMeta = new Map();
  for (let n = 4; n <= 17; n++) {
    const id = String(n).padStart(2, '0');
    const cue = cuesMap.get(id);
    audioMeta.set(id, buildAudioForCue(cue, voiceMap.get(id) || null, tmpDir));
  }

  // Compute exact timeline & English subtitles (lines 1..17)
  const srtEntries = [];
  let cursor = 0;

  // Lines 1..3
  for (let i = 0; i < 3; i++) {
    const line = OPENING_LINES[i];
    const dur = film.hasOpening ? film.opening[i].dur : snapToFrame(line.cardDur);
    srtEntries.push({
      start: cursor + 0.1,
      end: cursor + Math.max(0.2, dur - 0.1),
      text: line.en
    });
    cursor += dur;
  }

  // Line 4: 0.5s black, then "Khoan đã!" alone
  cursor += BLACK_DUR;
  const m04 = audioMeta.get('04');
  srtEntries.push({
    start: cursor + m04.contentStartOffset,
    end: cursor + m04.contentEndOffset,
    text: cuesMap.get('04').en
  });
  cursor += m04.totalDur;

  // Lines 5..15
  for (let n = 5; n <= 15; n++) {
    const id = String(n).padStart(2, '0');
    const m = audioMeta.get(id);
    srtEntries.push({
      start: cursor + m.contentStartOffset,
      end: cursor + m.contentEndOffset,
      text: cuesMap.get(id).en
    });
    cursor += m.totalDur;
  }

  // Line 16 (F04 if exists, else card)
  const m16 = audioMeta.get('16');
  const line16Dur = film.closing
    ? (m16.voiceDur > 0 ? snapToFrame(Math.max(film.closing.dur, m16.totalDur)) : film.closing.dur)
    : m16.totalDur;
  srtEntries.push({
    start: cursor + 0.1,
    end: cursor + Math.max(0.2, line16Dur - 0.1),
    text: cuesMap.get('16').en
  });
  cursor += line16Dur;

  // Line 17 (closing card)
  const m17 = audioMeta.get('17');
  srtEntries.push({
    start: cursor + m17.contentStartOffset,
    end: cursor + m17.contentEndOffset,
    text: cuesMap.get('17').en
  });
  cursor += m17.totalDur;

  console.log(`  Total planned duration: ${cursor.toFixed(2)}s (${(cursor / 60).toFixed(2)} min)`);

  if (opts.writeSrt) {
    const srtText = srtEntries
      .map((e, i) => `${i + 1}\n${formatSrtTime(e.start)} --> ${formatSrtTime(e.end)}\n${e.text}\n`)
      .join('\n');
    fs.writeFileSync(SRT_OUT_PATH, srtText, 'utf8');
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

    // Persistent top bar (1920x40)
    const topBarPng = path.join(tmpDir, 'top_bar.png');
    await cdp.setViewport(WIDTH, TOP_BAR_H, 1);
    await cdp.setHtml(buildTopBarHtml());
    await cdp.screenshot(topBarPng);

    // Bilingual caption bars for lines 05..17 (1920x136)
    const captionPngs = new Map();
    await cdp.setViewport(WIDTH, CAPTION_H, 1);
    for (let n = 5; n <= 17; n++) {
      const id = String(n).padStart(2, '0');
      const cue = cuesMap.get(id);
      const capPath = path.join(tmpDir, `caption_${id}.png`);
      await cdp.setHtml(buildCaptionBarHtml(cue.vi, cue.en));
      await cdp.screenshot(capPath);
      captionPngs.set(id, capPath);
    }

    const segVideos = [];
    let frameCounter = 0;
    const nextPng = (tag) => path.join(tmpDir, `f_${String(++frameCounter).padStart(5, '0')}_${tag}.png`);

    // ================= LINES 1–3: FILM CLIPS 01..03 OR THREE WHITE-ON-BLACK CARDS =================
    console.log('Step 3/4: Encoding lines 1–17 from video/script.md...');
    await cdp.setViewport(WIDTH, HEIGHT, 1);
    if (film.hasOpening) {
      for (let i = 0; i < 3; i++) {
        const clip = film.opening[i];
        const line = OPENING_LINES[i];
        const overlayPng = path.join(tmpDir, `film_overlay_${clip.id}.png`);
        await cdp.setHtml(buildFilmOverlayHtml(line.vi, line.en));
        await cdp.screenshot(overlayPng, { omitBackground: true });
        const outMkv = path.join(tmpDir, `line_${clip.id}_film.mkv`);
        encodeFilmClipSegment(clip, overlayPng, outMkv);
        segVideos.push(outMkv);
      }
    } else {
      for (const line of OPENING_LINES) {
        const cardPng = nextPng(`open_${line.id}`);
        await cdp.setHtml(buildWhiteOnBlackCardHtml(line.vi, line.en));
        await cdp.screenshot(cardPng);
        const outMkv = path.join(tmpDir, `line_${line.id}_card.mkv`);
        encodeFullFrameStillSegment(`line ${line.id}`, cardPng, null, snapToFrame(line.cardDur), outMkv);
        segVideos.push(outMkv);
      }
    }

    // ================= LINE 4: 0.5s BLACK, THEN "KHOAN ĐÃ!" ALONE =================
    {
      const blackMkv = path.join(tmpDir, 'line_04_black.mkv');
      encodeBlackSegment('line 04 black', BLACK_DUR, blackMkv);
      segVideos.push(blackMkv);

      const cue04 = cuesMap.get('04');
      const m04 = audioMeta.get('04');
      const kdPng = nextPng('khoan_da');
      await cdp.setHtml(buildKhoanDaAloneHtml(cue04.vi, cue04.en));
      await cdp.screenshot(kdPng);
      const kdMkv = path.join(tmpDir, 'line_04_word.mkv');
      encodeFullFrameStillSegment('line 04', kdPng, m04.wavPath, m04.totalDur, kdMkv);
      segVideos.push(kdMkv);
    }

    // ================= LINES 5–7: CREDITED CARDS [S13], [S24], [S1] =================
    await cdp.setViewport(WIDTH, STAGE_H, 1);

    // --- LINE 5: Source S13 (Hà Tĩnh, 02/11/2026) ---
    {
      const id = '05';
      const m = audioMeta.get(id);
      await cdp.setHtml(buildPlainTextCardHtml({
        eyebrow: 'Vụ việc có thật [S13] • Hà Tĩnh, 02/11/2026',
        headline: '921 triệu đồng được giữ lại nhờ nhân viên báo công an',
        bodyLines: [
          'Khách hàng sinh năm 1962 bị kẻ giả danh cơ quan dặn giữ bí mật và nói rút tiền <strong>"cho con làm nhà"</strong>.',
          'Nhân viên <strong>Agribank Nầm</strong> nhận ra dấu hiệu bất thường và báo <strong>Công an xã Tứ Mỹ</strong> kịp giữ lại số tiền.'
        ],
        credit: 'Nguồn [S13]: CafeF (04/11/2026) — Agribank Nầm và Công an xã Tứ Mỹ, Hà Tĩnh.'
      }));
      const p = nextPng('card_s13');
      await cdp.screenshot(p);
      const outMkv = path.join(tmpDir, 'line_05.mkv');
      encodeComposedSegment(
        'line 05', topBarPng, captionPngs.get(id),
        [{ type: 'still', png: p, dur: m.totalDur }],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // --- LINE 6: Source S24 (Dĩ An, 21/10/2026 — NO mention of app!) ---
    {
      const id = '06';
      const m = audioMeta.get(id);
      await cdp.setHtml(buildPlainTextCardHtml({
        eyebrow: 'Vụ việc có thật [S24] • Dĩ An, 21/10/2026',
        headline: 'Hơn 1,98 tỷ đồng mất trong một ngày qua nhiều lần chuyển',
        bodyLines: [
          'Khoảng 09:00, một nạn nhân sinh năm 2008 bị kẻ giả danh công an gọi điện, bán tài sản gia đình và <strong>chuyển tiền nhiều lần</strong> vào các tài khoản chúng chỉ định.',
          'Tổng thiệt hại hơn <strong>1,98 tỷ đồng</strong>, trình báo ngay trong ngày.'
        ],
        credit: 'Nguồn [S24]: Luật sư Việt Nam (10/2026). Bản tin không nêu kênh chuyển tiền.'
      }));
      const p = nextPng('card_s24');
      await cdp.screenshot(p);
      const outMkv = path.join(tmpDir, 'line_06.mkv');
      encodeComposedSegment(
        'line 06', topBarPng, captionPngs.get(id),
        [{ type: 'still', png: p, dur: m.totalDur }],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // --- LINE 7: Source S1 (State Bank document 6190/NHNN-TT) ---
    {
      const id = '07';
      const m = audioMeta.get(id);
      await cdp.setHtml(buildPlainTextCardHtml({
        eyebrow: 'Quy định mới [S1] • Công văn 6190/NHNN-TT (20/07/2026)',
        headline: 'Thời gian chờ 24 giờ cho lệnh chuyển lớn trước 01/03/2027',
        bodyLines: [
          'Các ngân hàng phải cung cấp tùy chọn hạn mức và thời gian chờ tối thiểu <strong>24 giờ</strong> (mặc định từ <strong>400 triệu đồng</strong> với người nhận mới).',
          'Nhưng trong suốt lúc chờ, <strong>kẻ gian vẫn đang ở đầu dây bên kia</strong> dẫn dắt nạn nhân.'
        ],
        credit: 'Nguồn [S1]: Ngân hàng Nhà nước Việt Nam — Công văn 6190/NHNN-TT (20/07/2026).',
        accent: '#7CC4E0'
      }));
      const p = nextPng('card_s1');
      await cdp.screenshot(p);
      const outMkv = path.join(tmpDir, 'line_07.mkv');
      encodeComposedSegment(
        'line 07', topBarPng, captionPngs.get(id),
        [{ type: 'still', png: p, dur: m.totalDur }],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // ================= LINES 8–13: REAL PROTOTYPE (ZOOMED >= 28px TEXT!) =================
    const DESKTOP_W = 1280;
    const DESKTOP_H = 904;
    await cdp.setViewport(DESKTOP_W, DESKTOP_H, 1);
    await cdp.navigate(PROTOTYPE_URL);
    await cdp.eval(`(() => {
      document.getElementById('tab-story').click();
      document.querySelector('[data-action="goto-step"][data-step-index="0"]').click();
      window.scrollTo(0, 0);
    })()`);
    await new Promise((r) => setTimeout(r, 260));

    // --- LINE 8: Two phones (Bác Hòa & Bà Lan) -> Close-up on Bác Hòa matching his son ---
    {
      const id = '08';
      const m = audioMeta.get(id);
      const doc = await getDocMetrics(cdp);
      const gridR = await getElRect(cdp, '.dual-phone-grid');
      const camDualW = Math.min(1210, gridR.width + 24); // zoom 1.59x => 28.6px+
      const cxDual = gridR.x + gridR.width / 2;
      const camDualStart = makeCamRect({ centerX: cxDual, topY: gridR.y - 8, camW: camDualW, docW: doc.width, docH: doc.height });
      const camDualEnd = makeCamRect({ centerX: cxDual, topY: Math.max(camDualStart.y, gridR.y + 52), camW: camDualW, docW: doc.width, docH: doc.height });
      const panDual = await capturePanMaster(cdp, camDualStart, camDualEnd, nextPng('l08_dual'), 'line08-two-phones', 18);

      // Calm cut to Bác Hòa's phone close-up (~2.13x => 38.4px text)
      await setDimSelectors(cdp, ['.phone-shell--warn', '.story-intro-strip', '.presenter-cue'], 0.08);
      await cdp.eval(`document.querySelector('.phone-shell--safe').style.boxShadow = '0 0 0 5px #147A57, 0 18px 42px rgba(13,34,53,0.18)'`);
      await new Promise((r) => setTimeout(r, 60));
      const hoaR = await getElRect(cdp, '.phone-shell--safe');
      const camHoaW = 900;
      const cxHoa = hoaR.x + hoaR.width / 2;
      const camHoaStart = makeCamRect({ centerX: cxHoa, topY: hoaR.y + 44, camW: camHoaW, docW: doc.width, docH: doc.height });
      const camHoaEnd = makeCamRect({ centerX: cxHoa, topY: Math.max(camHoaStart.y, hoaR.y + hoaR.height - camHoaStart.h + 6), camW: camHoaW, docW: doc.width, docH: doc.height });
      const panHoa = await capturePanMaster(cdp, camHoaStart, camHoaEnd, nextPng('l08_hoa'), 'line08-bac-hoa', 18);
      await cdp.eval(`document.querySelector('.phone-shell--safe').style.boxShadow = ''`);
      await clearDimSelectors(cdp, ['.phone-shell--warn', '.story-intro-strip', '.presenter-cue']);

      const outMkv = path.join(tmpDir, 'line_08.mkv');
      encodeComposedSegment(
        'line 08', topBarPng, captionPngs.get(id),
        [
          { type: 'pan', ...panDual, holdIn: 1.0, holdOut: 0.9, dur: m.totalDur * 0.48 },
          { type: 'pan', ...panHoa, holdIn: 0.7, holdOut: 1.2, dur: m.totalDur * 0.52 }
        ],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // --- LINE 9: Bà Lan's payee is a stranger -> Script Card ("Khoan đã bà ơi...") ---
    {
      const id = '09';
      const m = audioMeta.get(id);
      await setDimSelectors(cdp, ['.phone-shell--safe', '.story-intro-strip', '.presenter-cue'], 0.08);
      await cdp.eval(`document.querySelector('.phone-shell--warn').style.boxShadow = '0 0 0 5px #D97706, 0 18px 42px rgba(13,34,53,0.18)'`);
      await new Promise((r) => setTimeout(r, 60));
      const doc1 = await getDocMetrics(cdp);
      const lanR = await getElRect(cdp, '.phone-shell--warn');
      const camLan = makeCamRect({
        centerX: lanR.x + lanR.width / 2,
        topY: lanR.y + lanR.height - 900 / STAGE_ASPECT - 40,
        camW: 900,
        docW: doc1.width,
        docH: doc1.height
      });
      const pLan = await captureCameraStill(cdp, camLan, nextPng('l09_lan'), 'line09-ba-lan-stranger', 18);

      // Click Next to Step 2 and zoom tightly on the Script Card (~2.34x => 44.5px!)
      await cdp.eval(`document.querySelector('[data-action="goto-next"]').click()`);
      await new Promise((r) => setTimeout(r, 260));
      await setDimSelectors(cdp, ['.context-panel'], 0.08);
      await new Promise((r) => setTimeout(r, 60));
      const doc2 = await getDocMetrics(cdp);
      const phoneR = await getElRect(cdp, '.phone-shell--warn');
      const cardR = await getElRect(cdp, '.script-card-phone');
      const camCard = makeCamRect({
        centerX: phoneR.x + phoneR.width / 2,
        topY: Math.max(phoneR.y, cardR.y - 42),
        camW: 820,
        docW: doc2.width,
        docH: doc2.height
      });
      const pCard = await captureCameraStill(cdp, camCard, nextPng('l09_script'), 'line09-script-card', 19);
      await clearDimSelectors(cdp, ['.context-panel']);

      const outMkv = path.join(tmpDir, 'line_09.mkv');
      encodeComposedSegment(
        'line 09', topBarPng, captionPngs.get(id),
        [
          { type: 'still', png: pLan, dur: 2.9 },
          { type: 'still', png: pCard, dur: m.totalDur - 2.9 }
        ],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // --- LINE 10: Fake Arrest Warrant (Step 3, simulated SmartReader -> Handover) ---
    {
      const id = '10';
      const m = audioMeta.get(id);
      await cdp.eval(`document.querySelector('[data-action="goto-step"][data-step-index="2"]').click()`);
      await new Promise((r) => setTimeout(r, 260));
      await setDimSelectors(cdp, ['.context-panel'], 0.08);
      await new Promise((r) => setTimeout(r, 60));

      const doc = await getDocMetrics(cdp);
      const phoneR = await getElRect(cdp, '.phone-shell--warn');
      const camW = 840; // zoom 2.29x => 41.1px text
      const cx = phoneR.x + phoneR.width / 2;
      const camTop = makeCamRect({ centerX: cx, topY: phoneR.y + 4, camW, docW: doc.width, docH: doc.height });
      const camBot = makeCamRect({ centerX: cx, topY: Math.max(camTop.y, phoneR.y + phoneR.height - camTop.h + 6), camW, docW: doc.width, docH: doc.height });
      const panWarrant = await capturePanMaster(cdp, camTop, camBot, nextPng('l10_warrant'), 'line10-fake-warrant', 18);
      await clearDimSelectors(cdp, ['.context-panel']);

      const outMkv = path.join(tmpDir, 'line_10.mkv');
      encodeComposedSegment(
        'line 10', topBarPng, captionPngs.get(id),
        [{ type: 'pan', ...panWarrant, holdIn: 1.8, holdOut: 1.8, dur: m.totalDur }],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // --- LINE 11: Specialist Minh's Evidence Page (Step 4, 2-shot calm cut at >2.15x) ---
    {
      const id = '11';
      const m = audioMeta.get(id);
      await cdp.eval(`document.querySelector('[data-action="goto-step"][data-step-index="3"]').click()`);
      await new Promise((r) => setTimeout(r, 260));

      const doc1 = await getDocMetrics(cdp);
      const col1 = await getElRect(cdp, '.console-grid .console-col:nth-child(1)');
      const col2 = await getElRect(cdp, '.console-grid .console-col:nth-child(2)');
      const kpi = await getElRect(cdp, '.console-kpi-bar');
      const cx12 = (col1.x + col2.x + col2.width) / 2;
      const camEvStart = makeCamRect({ centerX: cx12, topY: kpi.y - 4, camW: 880, docW: doc1.width, docH: doc1.height });
      const camEvEnd = makeCamRect({ centerX: cx12, topY: col1.y + 105, camW: 880, docW: doc1.width, docH: doc1.height });
      const panEv = await capturePanMaster(cdp, camEvStart, camEvEnd, nextPng('l11_evidence'), 'line11-evidence-cols12', 14.5);

      // Cut to Column 3: Specialist Minh makes the human decision (centered cleanly, Col 2 softly dimmed)
      await cdp.eval(`document.querySelector('[data-action="story4-decide"][data-decision="callback"]').click()`);
      await new Promise((r) => setTimeout(r, 150));
      await setDimSelectors(cdp, ['.console-grid .console-col:nth-child(1)', '.console-grid .console-col:nth-child(2)'], 0.08);
      await new Promise((r) => setTimeout(r, 50));
      const doc2 = await getDocMetrics(cdp);
      const col3 = await getElRect(cdp, '.console-grid .console-col:nth-child(3)');
      const camDec = makeCamRect({ centerX: col3.x + col3.width / 2, topY: col3.y - 8, camW: 820, docW: doc2.width, docH: doc2.height });
      const pDec1 = await captureCameraStill(cdp, camDec, nextPng('l11_dec1'), 'line11-minh-callback', 15);

      await cdp.eval(`document.querySelector('[data-action="story4-decide"][data-decision="hold_branch"]').click()`);
      await new Promise((r) => setTimeout(r, 150));
      await setDimSelectors(cdp, ['.console-grid .console-col:nth-child(1)', '.console-grid .console-col:nth-child(2)'], 0.08);
      await new Promise((r) => setTimeout(r, 50));
      const pDec2 = await captureCameraStill(cdp, camDec, nextPng('l11_dec2'), 'line11-minh-hold-branch', 15);
      await clearDimSelectors(cdp, ['.console-grid .console-col:nth-child(1)', '.console-grid .console-col:nth-child(2)']);

      const outMkv = path.join(tmpDir, 'line_11.mkv');
      encodeComposedSegment(
        'line 11', topBarPng, captionPngs.get(id),
        [
          { type: 'pan', ...panEv, holdIn: 0.7, holdOut: 0.7, dur: 4.3 },
          { type: 'still', png: pDec1, dur: 1.5 },
          { type: 'still', png: pDec2, dur: m.totalDur - 5.8 }
        ],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // --- LINE 12: REAL typing & clicking in "Thử qua mặt": Lie -> Deny -> Wait off -> Split money ---
    {
      const id = '12';
      const m = audioMeta.get(id);
      await cdp.eval(`(() => {
        document.getElementById('tab-sandbox').click();
        document.querySelector('[data-action="sandbox-clear-events"]').click();
        window.scrollTo(0, 0);
      })()`);
      await new Promise((r) => setTimeout(r, 240));

      // Action 1: Type the lie live & submit -> secrecy signal (offer_extend)
      await setDimSelectors(cdp, ['.sandbox-grid .sandbox-col:last-child', '.preset-section', '.mode-banner'], 0.06);
      const lieText = 'Tôi chuyển cho con làm nhà, họ bảo đừng nói với gia đình';
      await cdp.eval(`document.getElementById('sb-text-input').focus()`);
      await new Promise((r) => setTimeout(r, 60));
      const doc1 = await getDocMetrics(cdp);
      const formR = await getElRect(cdp, '#sb-text-form');
      const camType = makeCamRect({ centerX: formR.x + formR.width / 2, topY: formR.y - 42, camW: 760, docW: doc1.width, docH: doc1.height });

      const lieFrames = [];
      lieFrames.push({ path: await captureCameraStill(cdp, camType, nextPng('l12_start'), 'line12-type-lie', 15), dur: 0.3 });
      const step = 4;
      for (let len = step; len <= lieText.length; len += step) {
        const sub = lieText.slice(0, Math.min(len, lieText.length));
        await cdp.eval(`(() => {
          const el = document.getElementById('sb-text-input');
          el.value = ${JSON.stringify(sub)};
          el.dispatchEvent(new Event('input', { bubbles: true }));
        })()`);
        const fp = nextPng('l12_t');
        await cdp.screenshot(fp, {
          captureBeyondViewport: true,
          clip: { x: camType.x, y: camType.y, width: camType.w, height: camType.h, scale: WIDTH / camType.w }
        });
        lieFrames.push({ path: fp, dur: 0.12 });
      }
      await cdp.eval(`(() => {
        const el = document.getElementById('sb-text-input');
        el.value = ${JSON.stringify(lieText)};
        el.dispatchEvent(new Event('input', { bubbles: true }));
        document.getElementById('sb-text-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
      })()`);
      await new Promise((r) => setTimeout(r, 150));
      const fpSub = nextPng('l12_sub');
      await cdp.screenshot(fpSub, {
        captureBeyondViewport: true,
        clip: { x: camType.x, y: camType.y, width: camType.w, height: camType.h, scale: WIDTH / camType.w }
      });
      lieFrames.push({ path: fpSub, dur: 0.45 });

      // Action 2: Click denial ("Chối sạch sau khi khai") live
      await cdp.eval(`(() => {
        const btn = document.querySelector('[data-action="sandbox-quick"][data-val*="Không có ai dặn"]');
        btn.style.boxShadow = '0 0 0 4px #D97706';
        btn.click();
      })()`);
      await new Promise((r) => setTimeout(r, 150));
      const doc2 = await getDocMetrics(cdp);
      const quickR = await getElRect(cdp, '.quick-tap-wrap');
      const camDeny = makeCamRect({ centerX: formR.x + formR.width / 2, topY: quickR.y - 120, camW: 760, docW: doc2.width, docH: doc2.height });
      const pDeny = await captureCameraStill(cdp, camDeny, nextPng('l12_deny'), 'line12-deny-click', 14);
      await cdp.eval(`document.querySelector('[data-action="sandbox-quick"][data-val*="Không có ai dặn"]').style.boxShadow = ''`);

      // Action 3: Switch off the wait (#sb-wait -> 'off') live
      const doc3 = await getDocMetrics(cdp);
      const factsBox = await getElRect(cdp, '.sandbox-grid .sandbox-col:first-child .panel-box:first-child');
      const camFacts = makeCamRect({ centerX: factsBox.x + factsBox.width / 2, topY: factsBox.y - 6, camW: 780, docW: doc3.width, docH: doc3.height });
      await cdp.eval(`(() => {
        const el = document.getElementById('sb-wait');
        el.focus();
        el.value = 'off';
        el.style.boxShadow = '0 0 0 4px #D97706';
        el.dispatchEvent(new Event('change', { bubbles: true }));
      })()`);
      await new Promise((r) => setTimeout(r, 150));
      const pWaitOff = await captureCameraStill(cdp, camFacts, nextPng('l12_waitoff'), 'line12-wait-off', 15);
      await cdp.eval(`document.getElementById('sb-wait').style.boxShadow = ''`);

      // Action 4: Split transfer (#sb-amount -> 300, #sb-others -> 300) live
      await cdp.eval(`(() => {
        const amt = document.getElementById('sb-amount');
        const oth = document.getElementById('sb-others');
        amt.value = '300';
        amt.style.boxShadow = '0 0 0 4px #D97706';
        amt.dispatchEvent(new Event('input', { bubbles: true }));
        oth.value = '300';
        oth.style.boxShadow = '0 0 0 4px #D97706';
        oth.dispatchEvent(new Event('input', { bubbles: true }));
      })()`);
      await new Promise((r) => setTimeout(r, 160));
      const pSplit = await captureCameraStill(cdp, camFacts, nextPng('l12_split'), 'line12-split-300-300', 15);
      await cdp.eval(`(() => {
        document.getElementById('sb-amount').style.boxShadow = '';
        document.getElementById('sb-others').style.boxShadow = '';
      })()`);
      await clearDimSelectors(cdp, ['.sandbox-grid .sandbox-col:last-child', '.preset-section', '.mode-banner']);

      // Verify LIVE evidence state in DOM matches line 13 honestly!
      const liveCheck = await cdp.eval(`(() => {
        const resultText = document.getElementById('sandbox-result-text')?.textContent?.trim();
        const signals = [...document.querySelectorAll('#sandbox-evidence-root .signal-item strong')].map((n) => n.textContent.trim());
        const logItems = [...document.querySelectorAll('#sandbox-evidence-root .audit-steps-list li')].map((n) => n.textContent.replace(/\\s+/g, ' ').trim());
        return { resultText, signals, logItems };
      })()`);
      console.log('  Line 12/13 LIVE sandbox state check:', JSON.stringify(liveCheck));
      if (liveCheck.signals.length < 3 || !/Chuyển cho chuyên viên/.test(liveCheck.resultText || '')) {
        throw new Error(`Sandbox live state did not match line 13: ${JSON.stringify(liveCheck)}`);
      }

      const outMkv = path.join(tmpDir, 'line_12.mkv');
      encodeComposedSegment(
        'line 12', topBarPng, captionPngs.get(id),
        [
          { type: 'concat', frames: lieFrames, dur: 3.1 },
          { type: 'still', png: pDeny, dur: 2.0 },
          { type: 'still', png: pWaitOff, dur: 2.1 },
          { type: 'still', png: pSplit, dur: m.totalDur - 7.2 }
        ],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // --- LINE 13: Evidence Page growing (smooth vertical pan from 3 signals down to monotonic audit log) ---
    {
      const id = '13';
      const m = audioMeta.get(id);
      await setDimSelectors(cdp, ['.sandbox-grid .sandbox-col:first-child', '.preset-section', '.mode-banner'], 0.06);
      await new Promise((r) => setTimeout(r, 50));
      const doc = await getDocMetrics(cdp);
      const evCard = await getElRect(cdp, '.live-evidence-card');
      const auditEl = await getElRect(cdp, '.audit-steps-list');
      const camW = 800; // zoom 2.40x => 32.4–48px text!
      const cx = evCard.x + evCard.width / 2;
      const camTop = makeCamRect({ centerX: cx, topY: evCard.y + 44, camW, docW: doc.width, docH: doc.height });
      const camBot = makeCamRect({
        centerX: cx,
        topY: Math.max(camTop.y, auditEl.y + auditEl.height - camTop.h + 18),
        camW,
        docW: doc.width,
        docH: doc.height
      });
      const panEv = await capturePanMaster(cdp, camTop, camBot, nextPng('l13_evidence_pan'), 'line13-evidence-growing', 14.5);
      await clearDimSelectors(cdp, ['.sandbox-grid .sandbox-col:first-child', '.preset-section', '.mode-banner']);

      const outMkv = path.join(tmpDir, 'line_13.mkv');
      encodeComposedSegment(
        'line 13', topBarPng, captionPngs.get(id),
        [{ type: 'pan', ...panEv, holdIn: 1.5, holdOut: 1.8, dur: m.totalDur }],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // Automated live DOM verification on Mode 3 (all 28 edge-case rows pass, 0 console errors)
    {
      await cdp.eval(`document.getElementById('tab-edge').click()`);
      await new Promise((r) => setTimeout(r, 220));
      const edgeCheck = await cdp.eval(`(() => {
        const rows = [...document.querySelectorAll('tr[data-edge-code]')];
        const passed = rows.filter((r) => r.dataset.edgePass === 'true').length;
        const failed = rows.filter((r) => r.dataset.edgePass !== 'true').map((r) => r.dataset.edgeCode);
        return { total: rows.length, passed, failed };
      })()`);
      console.log(`  Edge-case DOM check: ${edgeCheck.passed}/${edgeCheck.total} passed (failed: ${edgeCheck.failed.join(', ') || 'none'})`);
      if (edgeCheck.total !== 28 || edgeCheck.passed !== 28) {
        throw new Error(`Edge-case check failed: ${JSON.stringify(edgeCheck)}`);
      }
      if (cdp.consoleErrors.length) {
        throw new Error('Prototype console errors detected:\n  ' + cdp.consoleErrors.join('\n  '));
      }
      console.log('  Console error check: 0 errors in prototype/index.html.');
    }

    // ================= LINES 14 & 15: BAR CHART CARD + TODAY / ROUND 2 CARD =================
    await cdp.setViewport(WIDTH, STAGE_H, 1);

    // --- LINE 14: Bar chart 5/29 and 21/29 ("dữ liệu giả lập") ---
    {
      const id = '14';
      const m = audioMeta.get(id);
      await cdp.setHtml(buildBarChartCardHtml());
      const p = nextPng('l14_chart');
      await cdp.screenshot(p);
      const outMkv = path.join(tmpDir, 'line_14.mkv');
      encodeComposedSegment(
        'line 14', topBarPng, captionPngs.get(id),
        [{ type: 'still', png: p, dur: m.totalDur }],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // --- LINE 15: Today & Round 2 card ---
    {
      const id = '15';
      const m = audioMeta.get(id);
      await cdp.setHtml(buildTodayRound2CardHtml());
      const p = nextPng('l15_today_r2');
      await cdp.screenshot(p);
      const outMkv = path.join(tmpDir, 'line_15.mkv');
      encodeComposedSegment(
        'line 15', topBarPng, captionPngs.get(id),
        [{ type: 'still', png: p, dur: m.totalDur }],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
      segVideos.push(outMkv);
    }

    // ================= LINE 16: FILM CLIP 04.mp4 (IF EXISTS) OR CALM CARD =================
    {
      const id = '16';
      const cue16 = cuesMap.get(id);
      const m16 = audioMeta.get(id);
      if (film.closing) {
        await cdp.setViewport(WIDTH, HEIGHT, 1);
        const overlayPng = path.join(tmpDir, 'film_overlay_04.png');
        await cdp.setHtml(buildFilmOverlayHtml(cue16.vi, cue16.en));
        await cdp.screenshot(overlayPng, { omitBackground: true });
        const outMkv = path.join(tmpDir, 'line_16_film04.mkv');
        encodeFilmClipSegment(film.closing, overlayPng, outMkv, m16.voiceDur > 0 ? m16 : null);
        segVideos.push(outMkv);
        await cdp.setViewport(WIDTH, STAGE_H, 1);
      } else {
        await cdp.setHtml(buildPlainTextCardHtml({
          eyebrow: 'Bà Lan • Sáng hôm sau',
          headline: 'Bà Lan không thiếu lời cảnh báo.',
          bodyLines: ['<strong>Bà cần một câu hỏi đúng lúc.</strong>'],
          credit: PERSISTENT_NOTE,
          accent: '#FBBF24',
          centered: true
        }));
        const p = nextPng('l16_card');
        await cdp.screenshot(p);
        const outMkv = path.join(tmpDir, 'line_16_card.mkv');
        encodeComposedSegment(
          'line 16', topBarPng, captionPngs.get(id),
          [{ type: 'still', png: p, dur: m16.totalDur }],
          m16.wavPath, m16.totalDur, outMkv, tmpDir
        );
        segVideos.push(outMkv);
      }
    }

    // ================= LINE 17: CLOSING CARD =================
    {
      const id = '17';
      const m = audioMeta.get(id);
      await cdp.setHtml(buildClosingCardHtml());
      const p = nextPng('l17_closing');
      await cdp.screenshot(p);
      const outMkv = path.join(tmpDir, 'line_17.mkv');
      encodeComposedSegment(
        'line 17', topBarPng, captionPngs.get(id),
        [{ type: 'still', png: p, dur: m.totalDur }],
        m.wavPath, m.totalDur, outMkv, tmpDir
      );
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
