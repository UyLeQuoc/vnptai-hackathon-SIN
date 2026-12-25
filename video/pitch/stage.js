// The stage: easing, a phone lit by three.js with a live HTML screen on it, soft backgrounds, words that arrive on the voice.
// Everything is a pure function of time, so any frame can be drawn on its own.
import * as THREE from 'three'; import { CSS3DRenderer, CSS3DObject } from 'three/addons/renderers/CSS3DRenderer.js';
export const W = 1920, H = 1080, U = window.STUI, clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k;
export const E = { lin: (x) => x, out3: (x) => 1 - (1 - x) ** 3, out5: (x) => 1 - (1 - x) ** 5, in3: (x) => x ** 3, io3: (x) => (x < .5 ? 4 * x ** 3 : 1 - (2 - 2 * x) ** 3 / 2), io5: (x) => (x < .5 ? 16 * x ** 5 : 1 - (2 - 2 * x) ** 5 / 2) };
export const go = (t, a, d, f = E.out5) => f(clamp((t - a) / d));
export const spring = (t, a, hz = 1.7, z = .62) => { if (t <= a) return 0; const w = 2 * Math.PI * hz, d = w * Math.sqrt(1 - z * z), s = t - a; return 1 - Math.exp(-z * w * s) * (Math.cos(d * s) + (z * w / d) * Math.sin(d * s)); };
export const key = (t, list, f = E.io3) => { // [[time, value], ...]; a value is a number or a list of numbers
  if (t <= list[0][0]) return list[0][1]; for (let i = 1; i < list.length; i++) if (t < list[i][0]) { const [a, u] = list[i - 1], [b, v, g] = list[i], k = (g || f)((t - a) / (b - a)); return Array.isArray(u) ? u.map((x, j) => mix(x, v[j], k)) : mix(u, v, k); } return list[list.length - 1][1];
};
export const noise = (x, s = 0) => { const h = (n) => { const v = Math.sin(n * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); }, i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return mix(h(i), h(i + 1), u); };

// ---------- DOM ----------
export const el = (html, cls = '', parent) => { const d = document.createElement('div'); d.className = cls; d.innerHTML = html; if (parent) parent.append(d); return d; };
export const css = (e, k, v) => { const c = e._c ||= {}; if (c[k] !== v) { c[k] = v; e.style.setProperty(k, v); } };
export const put = (e, { x = 0, y = 0, z = 0, s = 1, sx = 1, sy = 1, r = 0, rx = 0, ry = 0, o = 1, b = 0 } = {}) => {
  if (o <= .002) { css(e, 'visibility', 'hidden'); return css(e, 'opacity', '0'); } css(e, 'visibility', 'inherit');
  css(e, 'transform', (z || rx || ry ? `translate3d(${x.toFixed(2)}px,${y.toFixed(2)}px,${z.toFixed(2)}px)` : `translate(${x.toFixed(2)}px,${y.toFixed(2)}px)`) + (rx ? ` rotateX(${rx.toFixed(3)}deg)` : '') + (ry ? ` rotateY(${ry.toFixed(3)}deg)` : '') + (r ? ` rotate(${r.toFixed(3)}deg)` : '') + ` scale(${(s * sx).toFixed(4)},${(s * sy).toFixed(4)})`);
  css(e, 'opacity', o.toFixed(3)); css(e, 'filter', b > .05 ? `blur(${b.toFixed(2)}px)` : 'none');
};
export const text = (e, v) => { if (e._t !== v) { e._t = v; e.textContent = v; } };
export const cls = (e, c, on) => { if ((e['_' + c] ?? null) !== on) { e['_' + c] = on; e.classList.toggle(c, on); } };
export const box = (e) => { let x = 0, y = 0, n = e; while (n && n.id !== 'film') { x += n.offsetLeft; y += n.offsetTop; n = n.offsetParent; } return { x, y, w: e.offsetWidth, h: e.offsetHeight }; };

// Words: *starred* ones get the accent. Each arrives when the voice says it.
export const type = (parent, s, c = '') => { const d = el(s.split('|').map((l) => `<span class="ln">${l.trim().split(/\s+/).map((w) => { const m = /^\*(.*)\*(.*)$/.exec(w); return `<span class="w${m ? ' em' : ''}">${m ? m[1] + m[2] : w}</span>`; }).join(' ')}</span>`).join(''), 'ty ' + c, parent); d.w = [...d.querySelectorAll('.w')]; return d; };
export const speak = (d, t, times, { d: dur = .6, y = .42, b = 10, out = 1e9, od = .4, oy = -30 } = {}) => {
  const k = go(t, out, od, E.in3), seen = t > (times[0] ?? 0) - .2 && k < 1; css(d, 'display', seen ? '' : 'none'); if (!seen) return;
  d.w.forEach((w, i) => { const a = (times[Math.min(i, times.length - 1)] ?? 0) - .08, q = go(t, a, dur); put(w, { y: (1 - q) * y * (d.fs ||= parseFloat(getComputedStyle(d).fontSize)), o: clamp((t - a) / (dur * .5)), b: (1 - q) * b }); });
  css(d, 'opacity', (1 - k).toFixed(3)); css(d, 'filter', k ? `blur(${(k * 12).toFixed(1)}px)` : 'none'); css(d, 'translate', `0 ${(k * oy).toFixed(1)}px`);
};

// ---------- background: a base colour with three soft lights ----------
const LOOK = {
  night: [[5, 14, 22], [[960, 1180, 1100, 15, 79, 110, .62], [240, -80, 760, 14, 58, 84, .5], [1720, 180, 640, 18, 46, 66, .4]]],
  day: [[238, 243, 246], [[180, 60, 980, 196, 222, 235, .95], [1760, 1010, 940, 255, 226, 160, .62], [1080, 300, 900, 255, 255, 255, .95]]],
  dusk: [[222, 231, 237], [[1500, 160, 980, 168, 203, 221, .9], [260, 980, 860, 255, 229, 176, .5], [760, 420, 900, 246, 250, 252, .9]]],
  deep: [[8, 24, 36], [[1480, 260, 1040, 18, 88, 120, .7], [260, 1000, 940, 12, 62, 90, .75], [960, 540, 700, 10, 38, 56, .5]]],
  sun: [[246, 181, 44], [[400, 120, 1000, 255, 207, 92, .9], [1700, 1000, 900, 240, 160, 22, .6], [1000, 500, 700, 250, 190, 60, .5]]],
};
export const backdrop = (e, t, list) => { // [[time, look, seconds]]
  let i = 0; while (i + 1 < list.length && t >= list[i + 1][0]) i++; const [a, n, d = .8] = list[i], k = i ? go(t, a, d, E.io3) : 1, A = LOOK[i ? list[i - 1][1] : n], B = LOOK[n], m = (u, v) => mix(u, v, k), c = A[0].map((v, j) => Math.round(m(v, B[0][j])));
  css(e, 'background', B[1].map((q, j) => { const p = A[1][j], sw = (s) => 46 * Math.sin(t * .22 + j * 2.1 + s), [x, y, r, R, G, L, o] = q.map((v, z) => m(p[z], v)); return `radial-gradient(circle ${r | 0}px at ${(x + sw(0)).toFixed(1)}px ${(y + sw(1.6)).toFixed(1)}px, rgba(${R | 0},${G | 0},${L | 0},${o.toFixed(3)}), rgba(${R | 0},${G | 0},${L | 0},0))`; }).join(',') + `, rgb(${c})`);
  return (c[0] * .3 + c[1] * .6 + c[2] * .1) / 255;
};

// ---------- the phone ----------
const FOV = 28, DIST = H / 2 / Math.tan(FOV * Math.PI / 360);
const round = (w, h, r) => { const s = new THREE.Shape(), x = w / 2, y = h / 2; s.moveTo(-x + r, -y); s.lineTo(x - r, -y); s.absarc(x - r, -y + r, r, -Math.PI / 2, 0); s.lineTo(x, y - r); s.absarc(x - r, y - r, r, 0, Math.PI / 2); s.lineTo(-x + r, y); s.absarc(-x + r, y - r, r, Math.PI / 2, Math.PI); s.lineTo(-x, -y + r); s.absarc(-x + r, -y + r, r, Math.PI, Math.PI * 1.5); return s; };
export class Stage {
  constructor(canvas, layer, ratio) {
    this.gl = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true }); this.gl.setPixelRatio(ratio); this.gl.setSize(W, H, false); this.gl.toneMapping = THREE.ACESFilmicToneMapping; this.gl.toneMappingExposure = 1.05;
    this.css = new CSS3DRenderer({ element: layer }); this.css.setSize(W, H); this.cam = new THREE.PerspectiveCamera(FOV, W / H, 10, 9000); this.scene = new THREE.Scene(); this.flat = new THREE.Scene(); this.phones = [];
    const room = new THREE.Scene(); room.background = new THREE.Color('#0d151b'); const lamp = (x, y, z, w, h, c, p) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(p), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); room.add(m); };
    lamp(0, 9, 2, 12, 5, '#ffffff', 7); lamp(-10, 1, 3, 2.4, 12, '#d8f0ff', 9); lamp(10, 2, 1, 2.2, 12, '#ffe9c4', 8); lamp(0, -9, 3, 12, 3, '#8fc4dd', 2); lamp(4, 3, 10, 3, 5, '#ffffff', 2.2); lamp(-6, 6, -9, 9, 5, '#bfe3f5', 4);
    this.scene.environment = new THREE.PMREMGenerator(this.gl).fromScene(room, .02).texture;
    const c = document.createElement('canvas'); c.width = 512; c.height = 1024; const g = c.getContext('2d'); g.filter = 'blur(44px)'; g.fillStyle = '#04121c'; g.beginPath(); g.roundRect(150, 150, 212, 724, 40); g.fill(); const px = g.getImageData(0, 0, 512, 1024); for (let i = 3, s = 7; i < px.data.length; i += 4) { s = (s * 16807) % 2147483647; if (px.data[i]) px.data[i] = clamp(px.data[i] + (s % 13) - 6, 0, 255); } g.putImageData(px, 0, 0); /* a little noise, or the soft shadow shows steps */ this.soft = new THREE.CanvasTexture(c);
  }
  phone(screens) {
    const g = new THREE.Group(), metal = new THREE.MeshPhysicalMaterial({ color: '#aab4bb', metalness: 1, roughness: .2, clearcoat: .4, clearcoatRoughness: .2 }), dark = new THREE.MeshPhysicalMaterial({ color: '#020406', metalness: .2, roughness: .18, clearcoat: 1, clearcoatRoughness: .06 });
    const body = new THREE.Mesh(new THREE.ExtrudeGeometry(round(404, 858, 56), { depth: 34, bevelThickness: 6, bevelSize: 6, bevelSegments: 10, curveSegments: 40 }), metal); body.position.z = -40; g.add(body);
    const face = new THREE.Mesh(new THREE.ShapeGeometry(round(408, 862, 58), 40), dark); face.position.z = .6; g.add(face);
    for (const [x, y, h] of [[-208, 210, 34], [-208, 130, 66], [-208, 50, 66], [208, 110, 104]]) { const b = new THREE.Mesh(new THREE.ExtrudeGeometry(round(6, h, 3), { depth: 10, bevelThickness: 2, bevelSize: 2, bevelSegments: 4 }), metal); b.position.set(x, y, -24); g.add(b); }
    const sh = new THREE.Mesh(new THREE.PlaneGeometry(990, 1222), new THREE.MeshBasicMaterial({ map: this.soft, transparent: true, depthWrite: false, toneMapped: false })); sh.renderOrder = -1;
    const wrap = el('', 'screen'); screens = Object.fromEntries(Object.entries(screens).map(([k, h]) => { const d = el(h, 'scr', wrap); return [k, d]; })); const glare = el('', 'glare', wrap), css3 = new CSS3DObject(wrap); css3.position.z = 1.6; const h = new THREE.Group(); h.add(css3); this.flat.add(h); this.scene.add(sh, g);
    const p = { g, h, sh, wrap, glare, scr: screens }; p.k = (s, n) => (p['$' + s + n] ||= screens[s].querySelector(`[data-k="${n}"]`)); this.phones.push(p); return p;
  }
  pose(p, q) { // null hides it
    const on = !!q; p.g.visible = p.h.visible = on; p.sh.visible = on && q.sh !== 0; css(p.wrap, 'display', on ? '' : 'none'); if (!on) return; const { x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s = 1, sh = .5 } = q, D = Math.PI / 180;
    for (const o of [p.g, p.h]) { o.position.set(x, -y, z); o.rotation.set(rx * D, ry * D, rz * D); o.scale.setScalar(s); }
    p.sh.position.set(x + 16 * s, -y - 46 * s, z - 130); p.sh.rotation.z = rz * D; p.sh.scale.set(s * (1 - Math.abs(ry) * .004), s, 1); p.sh.material.opacity = sh;
    css(p.glare, 'transform', `translateX(${(-60 + ry * 5.5 + rx * 2).toFixed(1)}%) skewX(-18deg)`);
  }
  screen(p, name, fn) { for (const k in p.scr) { const d = p.scr[k], on = Array.isArray(name) ? name.includes(k) : k === name; css(d, 'display', on ? '' : 'none'); } fn && fn(p.scr); }
  look({ x = 0, y = 0, zoom = 1, rx = 0, ry = 0 }) { const d = DIST / zoom, a = ry * Math.PI / 180, b = rx * Math.PI / 180; this.cam.position.set(x + Math.sin(a) * d, -y + Math.sin(b) * d, Math.cos(a) * Math.cos(b) * d); this.cam.lookAt(x, -y, 0); }
  draw() { const on = this.phones.some((p) => p.g.visible); css(this.gl.domElement, 'visibility', on ? 'visible' : 'hidden'); this.gl.render(this.scene, this.cam); this.css.render(this.flat, this.cam); }
}
