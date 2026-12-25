// A small film engine on three.js. Every frame is a function of time only, so frames can be drawn in any order.
// One output frame is the average of many draws. Each draw moves the time (motion blur), the lens (depth of
// field), the lamp (soft shadows) and the pixel grid (smooth edges) by a little.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
export { THREE };

export const HEX = { navy: '#0B2236', deep: '#071826', ink: '#10283C', teal: '#0F4F6E', sky: '#7CC4E0', amber: '#E6A517', gold: '#D99A1C', day: '#E9EFF3', white: '#F4F6F8', red: '#C23A26', green: '#1E8A5B', grey: '#9DB0BE' };

// ---------- time ----------
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const span = (t, a, b) => clamp((t - a) / (b - a));
export const mix = (a, b, k) => a + (b - a) * k;
export const E = {
  io: (k) => k * k * (3 - 2 * k), io5: (k) => (k < .5 ? 16 * k ** 5 : 1 - (-2 * k + 2) ** 5 / 2),
  out: (k) => 1 - (1 - k) ** 3, out5: (k) => 1 - (1 - k) ** 5, in: (k) => k ** 3, in2: (k) => k * k,
};
/** 0 before, passes 1, settles at 1. hz = swings a second, d = damping. */
export const spring = (dt, hz = 2, d = .45) => {
  if (dt <= 0) return 0;
  const w = 2 * Math.PI * hz, wd = w * Math.sqrt(1 - d * d);
  return 1 - Math.exp(-d * w * dt) * (Math.cos(wd * dt) + (d * w / wd) * Math.sin(wd * dt));
};
/** Rings and dies after a hit. */
export const knock = (dt, hz = 5, decay = 5) => (dt <= 0 ? 0 : Math.exp(-decay * dt) * Math.sin(2 * Math.PI * hz * dt));
export const rnd = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

// ---------- camera path: smooth through every key; `stop` makes it rest there ----------
export const path = (keys) => {
  const F = ['x', 'y', 'z', 'lx', 'ly', 'lz', 'fov', 'roll', 'ap', 'fd'];
  const K = keys.map((k) => ({ t: k.t, stop: k.stop, v: [...k.p, ...k.l, k.fov ?? 30, k.roll ?? 0, k.ap ?? .03, k.fd ?? 0] }));
  const slope = (i, j) => {
    if (K[i].stop || i === 0 || i === K.length - 1) return 0;
    const a = K[i - 1], b = K[i], c = K[i + 1], h0 = b.t - a.t, h1 = c.t - b.t, s0 = (b.v[j] - a.v[j]) / h0, s1 = (c.v[j] - b.v[j]) / h1;
    return s0 * s1 <= 0 ? 0 : 3 * (h0 + h1) / ((2 * h1 + h0) / s0 + (h1 + 2 * h0) / s1); // monotone: never overshoots
  };
  return (t) => {
    let i = 0; while (i < K.length - 2 && t > K[i + 1].t) i++;
    const a = K[i], b = K[i + 1], h = b.t - a.t, k = clamp((t - a.t) / h), k2 = k * k, k3 = k2 * k, o = {};
    F.forEach((f, j) => { o[f] = (2 * k3 - 3 * k2 + 1) * a.v[j] + (k3 - 2 * k2 + k) * h * slope(i, j) + (3 * k2 - 2 * k3) * b.v[j] + (k3 - k2) * h * slope(i + 1, j); });
    return o;
  };
};

// ---------- materials ----------
export const lacquer = (hex, o = {}) => new THREE.MeshPhysicalMaterial({ color: hex, roughness: .32, metalness: 0, clearcoat: .8, clearcoatRoughness: .18, ...o });
export const metal = (hex, o = {}) => new THREE.MeshPhysicalMaterial({ color: hex, roughness: .28, metalness: .85, clearcoat: .4, clearcoatRoughness: .2, ...o });
export const matte = (hex, o = {}) => new THREE.MeshStandardMaterial({ color: hex, roughness: .85, ...o });
export const glow = (hex, k = 1, o = {}) => new THREE.MeshBasicMaterial({ color: new THREE.Color(hex).multiplyScalar(k), ...o });

export const mesh = (g, m, cast = true) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = cast; return o; };
export const box = (w, h, d, r = .08, seg = 5) => new RoundedBoxGeometry(w, h, d, seg, Math.min(r, w / 2.01, h / 2.01, d / 2.01));

// ---------- type: solid letters from the outlines in assets/inter.json ----------
let FONT; const shapeCache = new Map(), geoCache = new Map(), CAP = .727;
export const loadFont = async (url) => { FONT = await (await fetch(url)).json(); };
const shapesOf = (c, face) => {
  const key = face + c; if (shapeCache.has(key)) return shapeCache.get(key);
  const g = FONT[face][c]; if (!g) throw new Error('no glyph for ' + c);
  const sp = new THREE.ShapePath(); let cur = [0, 0];
  for (const [op, a] of g.p) {
    if (op === 'moveTo') { sp.moveTo(...a[0]); cur = a[0]; }
    else if (op === 'lineTo') { sp.lineTo(...a[0]); cur = a[0]; }
    else if (op === 'qCurveTo') {
      let pts = a;
      if (pts[pts.length - 1] === null) { // a contour with no point on the curve
        const off = pts.slice(0, -1), s = [(off[0][0] + off.at(-1)[0]) / 2, (off[0][1] + off.at(-1)[1]) / 2]; sp.moveTo(...s); pts = [...off, s];
      }
      for (let i = 0; i < pts.length - 1; i++) {
        const q = pts[i], e = i === pts.length - 2 ? pts[i + 1] : [(q[0] + pts[i + 1][0]) / 2, (q[1] + pts[i + 1][1]) / 2];
        sp.quadraticCurveTo(q[0], q[1], e[0], e[1]); cur = e;
      }
    }
  }
  const s = sp.toShapes(); shapeCache.set(key, s); return s;
};
export const glyphShapes = (c, face = 'heavy') => ({ shapes: shapesOf(c, face), w: FONT[face][c].w });
/** One solid letter; its origin is the middle of its cap height. */
export const glyphGeo = (c, em, depth, face = 'heavy') => {
  const key = [c, em, depth, face].join('|'); if (geoCache.has(key)) return geoCache.get(key);
  const b = Math.min(.022, depth / em * .2);
  const g = new THREE.ExtrudeGeometry(shapesOf(c, face), { depth: depth / em - 2 * b, bevelEnabled: true, bevelThickness: b, bevelSize: b * .55, bevelOffset: -b * .2, bevelSegments: 3, curveSegments: 7 });
  g.translate(-FONT[face][c].w / 2, -CAP / 2, -(depth / em - 2 * b) / 2); g.scale(em, em, em); geoCache.set(key, g); return g;
};
/** A word on the baseline y = 0. align: 0 left, .5 centre, 1 right. */
export const word = (text, em, depth, mat, { face = 'heavy', align = .5, track = 0 } = {}) => {
  const node = new THREE.Group(), glyphs = []; let x = 0;
  for (const c of text) {
    const w = FONT[face][c].w * em;
    if (c !== ' ') { const m = mesh(glyphGeo(c, em, depth, face), mat); m.position.set(x + w / 2, CAP * em / 2, 0); node.add(m); glyphs.push({ m, c, i: glyphs.length, x: x + w / 2, w }); }
    x += w + track * em;
  }
  const width = x - track * em; for (const g of glyphs) { g.x -= width * align; g.m.position.x = g.x; }
  return { node, glyphs, width, em, y0: CAP * em / 2, cap: CAP * em };
};

// ---------- pictures ----------
export const picture = async (url) => { const t = await new THREE.TextureLoader().loadAsync(url); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; t.generateMipmaps = true; return t; };
/** Draws text on a canvas. lines: [{ s, px, w, c }] */
export const label = (lines, { w, h, bg = null, r = 0, pad = 0, align = 'center', gap = 1.28, px = 200 } = {}) => {
  const c = document.createElement('canvas'), k = px; c.width = Math.round(w * k); c.height = Math.round(h * k); const g = c.getContext('2d');
  if (bg) { g.fillStyle = bg; g.beginPath(); g.roundRect(0, 0, c.width, c.height, r * k); g.fill(); }
  const H = lines.reduce((a, l) => a + l.px * gap, 0); let y = h / 2 - H / 2; g.textBaseline = 'middle'; g.textAlign = align;
  for (const l of lines) { g.font = `${l.w ?? 700} ${l.px * k}px Inter`; g.fillStyle = l.c; g.fillText(l.s, (align === 'center' ? w / 2 : align === 'right' ? w - pad : pad) * k, (y + l.px * gap / 2) * k); y += l.px * gap; }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; return t;
};
export const flat = (map, w, h) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false })); return m; };
const roundedFace = (w, h, r) => {
  const s = new THREE.Shape(), x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0); s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2);
  s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI); s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, 1.5 * Math.PI);
  const g = new THREE.ShapeGeometry(s, 12), p = g.attributes.position, uv = g.attributes.uv; for (let i = 0; i < p.count; i++) uv.setXY(i, (p.getX(i) - x) / w, (p.getY(i) - y) / h); return g;
};
/** A real screenshot as a thick slab. rim = how much of the body shows round the picture. */
export const slab = (map, w, h, { d = .22, r = .16, rim = .06, body = HEX.navy, lit = .6 } = {}) => {
  const node = new THREE.Group(), b = mesh(box(w + 2 * rim, h + 2 * rim, d, Math.min(r + rim, d * .49)), lacquer(body));
  // a rounded slab: wide corner radius needs an extrusion, not a rounded box
  const s = new THREE.Shape(), W = w + 2 * rim, H = h + 2 * rim, R = r + rim, x = -W / 2, y = -H / 2;
  s.moveTo(x + R, y); s.lineTo(x + W - R, y); s.absarc(x + W - R, y + R, R, -Math.PI / 2, 0); s.lineTo(x + W, y + H - R); s.absarc(x + W - R, y + H - R, R, 0, Math.PI / 2);
  s.lineTo(x + R, y + H); s.absarc(x + R, y + H - R, R, Math.PI / 2, Math.PI); s.lineTo(x, y + R); s.absarc(x + R, y + R, R, Math.PI, 1.5 * Math.PI);
  const bv = Math.min(.035, d * .2), g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * bv, bevelEnabled: true, bevelThickness: bv, bevelSize: bv, bevelOffset: -bv, bevelSegments: 4, curveSegments: 14 }); g.translate(0, 0, -(d - 2 * bv) / 2); b.geometry = g; node.add(b);
  const mat = new THREE.MeshPhysicalMaterial({ map, emissiveMap: map, emissive: 0xffffff, emissiveIntensity: lit + .16, color: new THREE.Color(1, 1, 1).multiplyScalar(.2), roughness: .5, clearcoat: .16, clearcoatRoughness: .1, envMapIntensity: .3 });
  const f = mesh(roundedFace(w, h, r), mat); f.castShadow = false; f.position.z = d / 2 + .004; node.add(f);
  return { node, face: f, mat, body: b, w, h, d, show(m) { if (mat.map !== m) { mat.map = mat.emissiveMap = m; } } };
};

// ---------- people ----------
const personGeo = () => {
  const pts = [[0, 0], [.4, 0], [.44, .04], [.44, .1], [.4, .5], [.31, .82], [.17, .98], [0, 1.02]].map((p) => new THREE.Vector2(...p));
  const curve = new THREE.SplineCurve(pts.slice(2)), prof = [...pts.slice(0, 2), ...curve.getPoints(24)]; return new THREE.LatheGeometry(prof, 40);
};
let PG; const HG = new THREE.SphereGeometry(.27, 40, 28);
export const person = (mat) => { PG ??= personGeo(); const node = new THREE.Group(), b = mesh(PG, mat), h = mesh(HG, mat); h.position.y = 1.27; node.add(b, h); return { node, body: b, head: h, mat }; };

// ---------- studio ----------
const envs = new Map();
const studio = (renderer, kind) => {
  if (envs.has(kind)) return envs.get(kind);
  const s = new THREE.Scene(), day = kind === 'day', wall = day ? '#dfe7ec' : '#0a1a28';
  s.add(new THREE.Mesh(new THREE.SphereGeometry(50, 32, 16), new THREE.MeshBasicMaterial({ color: wall, side: THREE.BackSide })));
  const lamp = (x, y, z, w, h, hex, k) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(hex).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
  if (day) { lamp(0, 30, 6, 34, 22, '#ffffff', 3.2); lamp(-30, 9, 14, 9, 26, '#ffffff', 3); lamp(30, 6, 10, 5, 24, '#fff3dc', 2.4); lamp(0, -30, 0, 60, 60, '#c9d5dd', .7); lamp(0, 6, -34, 40, 6, '#5b7486', .8); }
  else { lamp(-22, 22, 16, 8, 22, '#bfe2ff', 5); lamp(26, 10, -14, 5, 30, '#ff6a4a', 2.6); lamp(0, 34, -6, 30, 5, '#dcecff', 3.5); lamp(24, 16, 20, 4, 14, '#ffd99a', 2.2); }
  const p = new THREE.PMREMGenerator(renderer), t = p.fromScene(s, .02).texture; p.dispose(); envs.set(kind, t); return t;
};
/** A backdrop: a soft gradient that stays with the frame. */
export const backdrop = (inner, outer, cy = .46, reach = .75) => { const c = document.createElement('canvas'); c.width = 960; c.height = 540; const g = c.getContext('2d'); g.scale(1, .5625); const q = g.createRadialGradient(480, 960 * cy, 0, 480, 960 * cy, 960 * reach); q.addColorStop(0, inner); q.addColorStop(1, outer); g.fillStyle = q; g.fillRect(0, 0, 960, 960); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
/** A set: background, floor that takes shadows, one key lamp. */
export const makeSet = (rig, { bg, kind, sun = [-7, 13, 9], power = 2.6, tint = '#ffffff', size = 1.1, reach = 13, shade = .3, envPower = .75, fog }) => {
  const s = new THREE.Scene(); s.background = new THREE.Color(bg); s.environment = studio(rig.gl, kind); s.environmentIntensity = envPower;
  if (fog) s.fog = new THREE.Fog(bg, ...fog);
  const L = new THREE.DirectionalLight(tint, power); L.castShadow = true; L.shadow.mapSize.set(2048, 2048); Object.assign(L.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 70 });
  L.shadow.bias = -.0006; L.shadow.normalBias = .03; L.shadow.radius = 1.5; s.add(L, L.target);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.ShadowMaterial({ color: '#0b2236', opacity: shade })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; s.add(floor);
  s.userData = { sun: L, off: new THREE.Vector3(...sun), size, floor, at: new THREE.Vector3() }; return s;
};

// ---------- the camera, the average, the grade ----------
const VERT = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
const quad = (frag, uniforms, o = {}) => { const m = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, ...o }), s = new THREE.Scene(), q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m); q.frustumCulled = false; s.add(q); return { s, u: uniforms }; };
export class Rig {
  constructor(canvas, w, h) {
    this.w = w; this.h = h; canvas.width = w; canvas.height = h;
    const gl = this.gl = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    gl.setSize(w, h, false); gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFShadowMap; gl.localClippingEnabled = true; gl.autoClear = true;
    gl.getContext().getExtension('EXT_float_blend'); gl.getContext().getExtension('EXT_color_buffer_float');
    const rt = (W, H, type, depth = false) => new THREE.WebGLRenderTarget(W, H, { type, depthBuffer: depth, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    this.one = rt(w, h, THREE.HalfFloatType, true); this.sum = rt(w, h, THREE.FloatType); this.b1 = rt(w >> 2, h >> 2, THREE.HalfFloatType); this.b2 = rt(w >> 2, h >> 2, THREE.HalfFloatType);
    this.cam = new THREE.PerspectiveCamera(30, w / h, .05, 220); this.flat = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    this.add = quad('uniform sampler2D a;uniform float k;varying vec2 v;void main(){gl_FragColor=vec4(min(texture2D(a,v).rgb,vec3(12.))*k,1.);}', { a: { value: this.one.texture }, k: { value: 1 } }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation, transparent: true });
    this.blur = quad(`uniform sampler2D a;uniform vec2 d;uniform float th;varying vec2 v;void main(){vec3 s=vec3(0.);float w=0.;for(int i=-10;i<=10;i++){float f=float(i),g=exp(-f*f/36.);vec3 c=texture2D(a,v+d*f).rgb;c=max(c-th,0.);s+=c*g;w+=g;}gl_FragColor=vec4(s/w,1.);}`, { a: { value: null }, d: { value: new THREE.Vector2() }, th: { value: 0 } });
    this.grade = quad(`uniform sampler2D a,b,o;uniform float bloom,vig,seed,expo;varying vec2 v;
      vec3 neutral(vec3 c){float S=.76;float x=min(c.r,min(c.g,c.b));float f=x<.08?x-6.25*x*x:.04;c-=f;float p=max(c.r,max(c.g,c.b));if(p<S)return c;float d=1.-S;float n=1.-d*d/(p+d-S);c*=n/p;float g=1.-1./(.15*(p-n)+1.);return mix(c,vec3(n),g);}
      vec3 srgb(vec3 c){return mix(12.92*c,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c));}
      float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+seed)*43758.5453);}
      void main(){vec3 c=texture2D(a,v).rgb*expo+texture2D(b,v).rgb*bloom;vec2 q=v-.5;c*=1.-vig*smoothstep(.25,.95,length(q*vec2(1.,.82))*1.25);
        c=srgb(neutral(c));c+=(h(gl_FragCoord.xy)-.5)*.014;vec4 t=texture2D(o,v);c=mix(c,t.rgb/max(t.a,1e-4),t.a);gl_FragColor=vec4(clamp(c,0.,1.),1.);}`,
      { a: { value: this.sum.texture }, b: { value: this.b2.texture }, o: { value: null }, bloom: { value: .5 }, vig: { value: .2 }, seed: { value: 0 }, expo: { value: 1 } });
  }
  /** view = { x, y, zoom }: slide a still sideways (fractions of the frame) to leave room for text. */
  view = null;
  /** Points the camera for one draw. L: lens offset, P: pixel offset. */
  aim(c, L = [0, 0], P = [0, 0]) {
    const cam = this.cam, eye = new THREE.Vector3(c.x, c.y, c.z), at = new THREE.Vector3(c.lx, c.ly, c.lz), f = at.clone().sub(eye), dist = f.length(); f.normalize();
    const right = new THREE.Vector3().crossVectors(f, Math.abs(f.y) > .985 ? new THREE.Vector3(0, 0, -1) : new THREE.Vector3(0, 1, 0)).normalize(), up = new THREE.Vector3().crossVectors(right, f);
    if (c.roll) { const r = right.clone(); right.multiplyScalar(Math.cos(c.roll)).addScaledVector(up, Math.sin(c.roll)); up.multiplyScalar(Math.cos(c.roll)).addScaledVector(r, -Math.sin(c.roll)); }
    const sharp = eye.clone().addScaledVector(f, c.fd || dist);
    cam.position.copy(eye); cam.up.copy(up); cam.fov = c.fov; cam.lookAt(at); cam.updateMatrixWorld();
    this.eye = { position: cam.position.clone(), quaternion: cam.quaternion.clone(), f, right, up, fov: c.fov };
    cam.position.addScaledVector(right, L[0] * c.ap).addScaledVector(up, L[1] * c.ap); cam.lookAt(sharp); const V = this.view; if (V) { cam.fov = 2 * Math.atan(Math.tan(c.fov * Math.PI / 360) / V.zoom) * 180 / Math.PI; } cam.setViewOffset(this.w, this.h, P[0] - (V ? V.x * this.w : 0), P[1] - (V ? V.y * this.h : 0), this.w, this.h); cam.updateProjectionMatrix();
  }
  /** Average n draws of film.draw(t). shutter is in seconds. */
  frame(film, t, { n = 16, shutter = 1 / 60, overlay = null, seed = 0 } = {}) {
    const gl = this.gl, A = [.8566749, .7338919, .6287067, .5385973, .4614029, .3952722, .3386198]; // Kronecker steps, seven independent directions
    gl.setRenderTarget(this.sum); gl.setClearColor(0, 1); gl.clear(); let look;
    for (let i = 0; i < n; i++) {
      const u = A.map((a) => (.5 + a * (i + 1)) % 1), disc = (a, b) => { const r = Math.sqrt(a), q = 2 * Math.PI * b; return [r * Math.cos(q), r * Math.sin(q)]; };
      const { scene, cam, look: lk } = film.draw(t + (u[0] - .5) * shutter); look = lk;
      this.aim(cam, disc(u[1], u[2]), [u[3] - .5, u[4] - .5]); film.after?.(this);
      const S = scene.userData, s = disc(u[5], u[6]);
      S.sun.target.position.copy(S.at); S.sun.position.copy(S.at).add(S.off).add(new THREE.Vector3(s[0] * S.size, s[1] * S.size * .4, -s[0] * S.size * .5 + s[1] * S.size));
      gl.setRenderTarget(this.one); gl.render(scene, this.cam);
      gl.autoClear = false; this.add.u.k.value = 1 / n; gl.setRenderTarget(this.sum); gl.render(this.add.s, this.flat); gl.autoClear = true;
    }
    const pass = (src, dst, dx, dy, th) => { this.blur.u.a.value = src; this.blur.u.d.value.set(dx, dy); this.blur.u.th.value = th; gl.setRenderTarget(dst); gl.render(this.blur.s, this.flat); };
    pass(this.sum.texture, this.b1, 2.2 / (this.w >> 2), 0, look?.threshold ?? 1.05); pass(this.b1.texture, this.b2, 0, 2.2 / (this.h >> 2), 0);
    const g = this.grade.u; g.o.value = overlay; g.bloom.value = look?.bloom ?? .5; g.vig.value = look?.vignette ?? .18; g.expo.value = look?.exposure ?? 1; g.seed.value = seed % 97;
    gl.setRenderTarget(null); gl.render(this.grade.s, this.flat);
  }
}
