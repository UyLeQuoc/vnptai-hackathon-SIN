// The film. Read treatment.md first: every chapter below follows its motion prompt.
// All times come from the spoken words in the timeline, so the picture lands on the voice.
import { THREE, HEX, clamp, span, mix, E, spring, knock, rnd, path, lacquer, metal, matte, glow, mesh, box, word, glyphShapes, picture, label, flat, slab, person, makeSet, backdrop } from './engine.js';

const V = (x, y, z) => new THREE.Vector3(x, y, z), PI = Math.PI, UP = V(0, 1, 0);
const BAR = { w: 1.15, h: 9.5, d: 1.15, gap: 1.38 };

export async function build(rig, TL, A) {
  const L = TL.lines, at = (id, i = 0) => L[id].words[Math.min(i, L[id].words.length - 1)], end = (id) => L[id].at + L[id].dur;
  const tex = Object.fromEntries(await Promise.all(['phone-hoa', 'phone-lan', 'phone-script', 'card-script', 'evidence', 'sig-secret', 'sig-off', 'sig-split'].map(async (n) => [n, await picture(`${A}/${n}.png`)])));

  // ---------- shared pieces ----------
  const amber = () => lacquer(HEX.amber, { roughness: .26, emissive: HEX.amber, emissiveIntensity: .1 });
  const bars = (scene, x = 0, z = 0, k = 1, gap = BAR.gap) => {
    const g = box(BAR.w * k, BAR.h * k, BAR.d * k, .26 * k, 8), m = amber(), b = [-1, 1].map((s) => { const o = mesh(g, m); o.position.set(x + s * gap * k, 0, z); scene.add(o); return o; });
    return { b, m, /** lands bar i at time h, leaves at time out */ set(t, h1, h2, out = 1e9) { [h1, h2].forEach((h, i) => { const kk = span(t, h - .24, h), o = b[i]; o.position.y = BAR.h * k / 2 + 26 * (1 - kk * kk) + .16 * Math.abs(knock(t - h, 4, 9)) + 26 * E.in(span(t, out + i * .06, out + .5 + i * .06)); o.visible = t > h - .24 && t < out + .6; o.rotation.z = .012 * (i ? 1 : -1) * knock(t - h, 5, 6); }); } };
  };
  const thread = (scene, mat) => { const m = mesh(new THREE.CylinderGeometry(.011, .011, 1, 5), mat, false); scene.add(m); return m; };
  const tie = (m, a, b) => { const d = b.clone().sub(a), l = d.length(); m.position.copy(a).addScaledVector(d, .5); m.scale.set(1, Math.max(l, .001), 1); m.quaternion.setFromUnitVectors(UP, d.normalize()); };
  const shake = (t, hits, k = 1) => hits.reduce((a, h) => { const q = t - h; if (q > 0 && q < 1.2) { const e = Math.exp(-6 * q) * k; a[0] += e * .16 * Math.sin(q * 61); a[1] += e * .24 * Math.sin(q * 47 + 1); } return a; }, [0, 0]);
  const drift = (t, c, k = 1) => { c.x += k * .06 * Math.sin(t * .7); c.y += k * .045 * Math.sin(t * .9 + 1); c.roll += k * .003 * Math.sin(t * .6 + 2); return c; };
  const jolt = (c, s) => { c.x += s[0]; c.y += s[1]; c.ly += s[1] * .6; return c; };
  /** A wall of light (or night) that runs out from a point: we see its far side only, so what stands inside stays visible. */
  const wave = (scene, hex, x, z) => {
    const m = new THREE.MeshBasicMaterial({ color: hex, side: THREE.BackSide, fog: false }), s = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 40), m), f = new THREE.Mesh(new THREE.CircleGeometry(1, 96), new THREE.MeshBasicMaterial({ color: hex, fog: false }));
    f.rotation.x = -PI / 2; f.position.set(x, -.012, z); s.position.set(x, 0, z); scene.add(s, f); return (r) => { s.visible = f.visible = r > .01; s.scale.setScalar(Math.max(r, .01)); f.scale.setScalar(Math.max(r, .01)); };
  };
  const pool = (scene, x, z, r, hex, a) => { const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'), q = g.createRadialGradient(256, 256, 0, 256, 256, 256); q.addColorStop(0, hex); q.addColorStop(1, hex + '00'); g.fillStyle = q; g.fillRect(0, 0, 512, 512); const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; const m = flat(tx, 2 * r, 2 * r); m.material.opacity = a; m.material.fog = false; m.rotation.x = -PI / 2; m.position.set(x, -.006, z); scene.add(m); return m; };
  /** Letters that jump up from the floor. */
  const pop = (w, t, t0, step = .045, hz = 2.6, d = .42) => w.glyphs.forEach((g, i) => { const k = spring(t - t0 - i * step, hz, d); g.m.visible = k > .002; g.m.scale.set(1, Math.max(k, .001), 1); g.m.position.y = w.y0 * k; g.m.rotation.x = -.5 * (1 - clamp(k)); });
  /** Holds an object in front of the lens: x, y in half-frames, dist in units. */
  const inLens = (o, eye, x, y, dist, turn = [0, 0, 0]) => { const hh = dist * Math.tan(eye.fov * PI / 360), hw = hh * rig.w / rig.h; o.position.copy(eye.position).addScaledVector(eye.f, dist).addScaledVector(eye.right, x * hw).addScaledVector(eye.up, y * hh); o.quaternion.copy(eye.quaternion).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...turn))); return [hw, hh]; };
  const BG = { night: backdrop('#14415a', '#04101a', .42), day: backdrop('#f4f7f9', '#cfdbe3', .5, .8), tide: backdrop('#0f4a63', '#041a28', .5, .8), navy: backdrop('#16405a', '#071a29', .42, .8) };
  const doorSet = (scene) => {
    const m = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(HEX.amber).multiplyScalar(.35), emissive: HEX.amber, emissiveIntensity: .72, roughness: .35, clearcoat: .5, envMapIntensity: .35, fog: false }), ink = new THREE.MeshPhysicalMaterial({ color: HEX.navy, roughness: .4, clearcoat: .6, envMapIntensity: .5, fog: false });
    const d = [-1, 1].map((s) => { const g = new THREE.Group(), b = mesh(box(1, 1, .3, .02), m, false); g.add(b); const w = word(s < 0 ? 'Second' : 'Thought', 1, .16, ink, { align: s < 0 ? 1 : 0 }); w.glyphs.forEach((q) => { q.m.castShadow = q.m.receiveShadow = false; }); g.add(w.node); scene.add(g); return { g, b, w, s }; });
    return (eye, open, t, t0) => d.forEach(({ g, b, w, s }) => {
      g.visible = open < .999; const D = 3, hh = D * Math.tan(eye.fov * PI / 360), hw = hh * rig.w / rig.h; inLens(g, eye, s * open * 1.1, 0, D + .15);
      b.scale.set(hw * 1.1, hh * 2.3, 1); b.position.x = s * hw * .55; const em = hh * .36; w.node.scale.setScalar(em); w.node.position.set(s * em * .2, -em * .34, .16);
      w.glyphs.forEach((q, i) => { const k = spring(t - t0 - (s < 0 ? 0 : .28) - i * .035, 2.4, .5); q.m.position.z = (1 - k) * 1.6; q.m.scale.setScalar(Math.max(.001, clamp(k * 1.5))); q.m.rotation.y = (1 - k) * 1.2; });
    });
  };

  // ====================================================================== SET A: the strings, KHOAN ĐÃ!, and 921
  const a = makeSet(rig, { bg: HEX.deep, kind: 'night', sun: [-5, 15, 8], power: 5, tint: '#dcebff', reach: 15, shade: .55, envPower: .8 });
  const envDay = makeSet(rig, { bg: HEX.day, kind: 'day' }).environment, envNight = a.environment;
  const h1 = at('hold', 0), h2 = Math.max(at('hold', 1), h1 + .26), freeze = h1 - .5, TOP = 13.6;
  const white = lacquer('#dfe5ea', { roughness: .3 }), stringMat = new THREE.MeshStandardMaterial({ color: '#e8d9c8', roughness: .6, emissive: '#ff8a6a', emissiveIntensity: .22 });
  const rows = [['CHUYỂN', 6.35, [0]], ['CHO CON', 4.3, [1, 2]], ['LÀM NHÀ', 2.25, [3, 4]]], letters = [];
  const scamW = [at('scam', 8), at('scam', 9), at('scam', 10), at('scam', 11), at('scam', 12)], lanW = [1, 2, 3, 4, 5].map((i) => at('lan', i));
  rows.forEach(([s, y, ws], r) => { let wi = 0; const w = word(s, 1.8, .5, white, { track: .035 }); let k = 0; for (const c of s) { if (c === ' ') { wi++; continue; } const g = w.glyphs[k++]; a.add(g.m); letters.push({ m: g.m, x: g.x + (s.includes(' ') ? (wi ? .36 : -.36) : 0), y: y + w.y0 - .6, r, wd: ws[wi], n: letters.length, up: /[ỂÀ]/.test(c) ? 1.25 : .66, th: thread(a, stringMat), seq: k }); } });
  const cross = new THREE.Group(), wood = lacquer('#8a5a34', { roughness: .45 }); [[11.5, .34, .5, 0, 0], [.5, .34, 7, 0, .05], [6, .3, .44, 0, -.02]].forEach(([w, h, d, x, y], i) => { const m = mesh(box(w, h, d, .1), wood); m.position.set(x, y, i === 2 ? -2.2 : 0); cross.add(m); }); cross.position.y = TOP + .2; a.add(cross);
  const poolA = pool(a, 0, 0, 13, '#1f5f80', .55), dayWave = wave(a, HEX.day, 0, 0), barA = bars(a);
  // where the letters come to rest: never on top of one another, never under the bars
  { const slots = []; let n = 1; while (slots.length < letters.length) { const x = mix(-8.6, 8.6, rnd(n++)), z = mix(-4.4, 1.9, rnd(n++)), R = slots.length < 12 ? 1.75 : 1.5; if (Math.abs(x) < 2.7 && z > -1.9) continue; if (n > 60000 || slots.every((q) => Math.hypot(q.x - x, q.z - z) > R)) slots.push({ x, z }); } slots.sort((p, q) => p.x - q.x); [...letters].sort((p, q) => p.x - q.x).forEach((l, i) => { l.to = slots[i]; l.yaw = (rnd(l.n + 9) - .5) * 2.4; l.cut = (l.x < 0 ? h1 : h2) + .03 + .07 * rnd(l.n + 40); }); }
  const title = word('KHOAN ĐÃ!', 1.95, .55, lacquer(HEX.navy, { roughness: .3 })); title.node.position.set(0, 0, 4.5); a.add(title.node);

  // 921 tiles, one for each million đồng
  const Z = -42, tiles = (() => {
    const em = 5.6, ys = 1.95; let pts, lo = .05, hi = .4;
    const fill = (d) => { const out = []; let x = -glyphShapes('9').w * em * 1.5; for (const c of '921') { const g = glyphShapes(c), polys = g.shapes.map((s) => s.extractPoints(24)); const inside = (p, poly) => { let q = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) if ((poly[i].y > p.y) !== (poly[j].y > p.y) && p.x < (poly[j].x - poly[i].x) * (p.y - poly[i].y) / (poly[j].y - poly[i].y) + poly[i].x) q = !q; return q; };
      for (let gy = d / 2; gy < .75 * em; gy += d) for (let gx = d / 2; gx < g.w * em; gx += d) { const p = { x: gx / em, y: gy / em }; if (polys.some((s) => inside(p, s.shape) && !s.holes.some((h) => inside(p, h)))) out.push([x + gx, ys + gy]); } x += g.w * em; } return out; };
    for (let i = 0; i < 24; i++) { const d = (lo + hi) / 2; pts = fill(d); if (pts.length >= 921) lo = d; else hi = d; } pts = fill(lo); const step = lo;
    while (pts.length > 921) pts.splice(Math.floor(rnd(pts.length) * pts.length), 1); return { pts, step };
  })();
  if (tiles.pts.length !== 921) throw new Error('need 921 tiles, have ' + tiles.pts.length);
  const inst = new THREE.InstancedMesh(box(tiles.step * .92, tiles.step * .92, .42, .035, 2), metal(HEX.gold, { roughness: .3, metalness: .72 }), 921); inst.castShadow = inst.receiveShadow = true; inst.frustumCulled = false; a.add(inst);
  const HOLE = V(7.6, 0, Z + 6), stream = new THREE.CatmullRomCurve3([V(-19, 8.5, Z - 1), V(-12, 5.4, Z + 1.5), V(-5.5, 2.7, Z + 3.4), V(.5, 1.7, Z + 4.6), V(5, 2.1, Z + 5.6), V(7.4, 1.5, Z + 6), V(7.6, -.9, Z + 6)]), LUT = stream.getSpacedPoints(400);
  const along = (u) => { const q = clamp(u) * 400, i = Math.min(399, Math.floor(q)); return LUT[i].clone().lerp(LUT[i + 1], q - i); };
  const hole = new THREE.Mesh(new THREE.CircleGeometry(1.5, 72), glow(HEX.navy, 1, { fog: false })); hole.rotation.x = -PI / 2; hole.position.set(HOLE.x, .012, HOLE.z); a.add(hole);
  const rim = mesh(new THREE.TorusGeometry(1.55, .1, 16, 80), lacquer(HEX.red)); rim.rotation.x = -PI / 2; rim.position.copy(hole.position); a.add(rim);
  const clipA = new THREE.Plane(UP, 0), staffMat = lacquer(HEX.teal, { clippingPlanes: [clipA], clipShadows: true }), staff = person(staffMat); staff.node.scale.setScalar(2); a.add(staff.node);
  const deskMat = lacquer('#dfe6eb', { clippingPlanes: [clipA], clipShadows: true }), desk = new THREE.Group(), dk = mesh(box(3.9, 1.7, 1.1, .16), deskMat); dk.position.y = .85; desk.add(dk);
  const sign = flat(label([{ s: 'QUẦY GIAO DỊCH', px: .34, c: HEX.navy, w: 800 }], { w: 3.4, h: .6 }), 3.4, .6); sign.position.set(0, .9, .56); sign.material.clippingPlanes = [clipA]; desk.add(sign); desk.position.set(-7.1, 0, Z + 3.2); a.add(desk);
  const trieu = word('triệu đồng', 1.3, .4, lacquer(HEX.navy)); trieu.node.position.set(0, .12, Z + .4); a.add(trieu.node);
  const stop = at('kept', 4), form = at('kept', 6) - .35, away = at('nobody', 4), drain = at('nobody', 5) + .1, dive = end('nobody') - .15, tC = dive + 1.15, enterB = end('real') + .15;
  const camA = path([
    { t: 0, p: [2.2, 5.4, 6.2], l: [0, 13.2, -.6], fov: 40, ap: .05 }, { t: scamW[0] - .5, p: [1.2, 4.9, 9.5], l: [0, 10.4, 0], fov: 38, ap: .07 },
    { t: scamW[2], p: [-.5, 4.5, 13.5], l: [0, 5.6, 0], fov: 34, ap: .1 }, { t: L.lan.at - .15, p: [-1.6, 3.9, 17.4], l: [0, 4.35, 0], ap: .1 },
    { t: freeze, p: [.9, 3.3, 15.2], l: [0, 4.4, 0], ap: .12, stop: 1 }, { t: h1, p: [.95, 3.2, 15.1], l: [0, 4.4, 0], ap: .12, stop: 1 },
    { t: h2 + .5, p: [.4, 2.6, 20.4], l: [0, 2.35, 0], ap: .1 }, { t: at('real', 0), p: [-4.6, 2.9, 19.4], l: [0, 2.3, .4], ap: .12 }, { t: end('real'), p: [-6.2, 4.1, 15.5], l: [-.2, 2.9, 0], ap: .1 },
    { t: enterB + .75, p: [-.2, 4.3, 5], l: [0, 4.1, -8], ap: .03 }, { t: enterB + 1.35, p: [-.6, 4.4, -12], l: [-1.5, 3.4, Z], ap: .02 },
    { t: at('hatinh', 7), p: [-5.4, 3.9, Z + 17], l: [-3.4, 2.5, Z + 3], ap: .08 }, { t: stop, p: [-4.2, 3.3, Z + 16.4], l: [-3, 2.6, Z + 3], ap: .08 },
    { t: form + 1.5, p: [-.4, 3.9, Z + 23.6], l: [-.7, 3, Z], ap: .08 }, { t: at('nobody', 0), p: [1.4, 4.3, Z + 23], l: [-.5, 2.95, Z], ap: .08 },
    { t: dive - .1, p: [5.4, 8.4, Z + 18], l: [3.2, 1.4, Z + 3.5], ap: .05 }, { t: dive + .65, p: [7.5, 6.4, Z + 7.2], l: [7.6, 0, Z + 6], fov: 34, ap: .02 }, { t: tC, p: [7.6, .3, Z + 6.03], l: [7.6, -2, Z + 6], fov: 44, ap: 0 },
  ]);
  const dummy = new THREE.Object3D(), tmpA = V(0, 0, 0), qv = V(0, 0, 0);
  const drawA = (t) => {
    const s = Math.min(t, freeze), lit = t > h1 + .1, day = E.out(span(t, h1, h1 + .75));
    a.environment = lit ? envDay : envNight; a.environmentIntensity = lit ? .8 : .85; a.background = t > h1 + .8 ? BG.day : BG.night; white.color.set(lit ? '#a9bbc8' : '#e6ebef'); dayWave(t > h1 && t < h1 + .82 ? .1 + 70 * E.in2(span(t, h1, h1 + .75)) : 0);
    const S = a.userData; S.sun.color.set(lit ? '#fff6ea' : '#cfe6ff'); S.sun.intensity = lit ? 2.5 : 5; S.off.set(lit ? -7 : -5, 15, lit ? 9 : 8); S.floor.material.opacity = lit ? .34 : .55; poolA.visible = !lit;
    cross.visible = letters[0].th.visible = t < h1 + 1.4; const pull = lanW.reduce((q, w, i) => q + (i % 2 ? -1 : 1) * knock(s - w, 1.5, 3), 0); cross.rotation.z = .05 * Math.sin(s * 1.1) + .1 * pull; cross.rotation.y = .12 * Math.sin(s * .7) + .06 * pull; cross.position.y = TOP + .2 + 9 * E.in2(span(t, h2 + .1, h2 + 1));
    for (const l of letters) {
      const go = scamW[l.wd] - .12 + l.seq * .035, f = spring(s - go, 1.05, .42), q = Math.max(0, s - go), n = l.n, sw = .1 * Math.exp(-.9 * q) * Math.sin(4.2 * q + n) + .007 * Math.sin(s * 1.6 + n * 1.7) * clamp(q), tug = .55 * Math.max(0, Math.sin(clamp((s - lanW[l.wd] + .04) / .42) * PI)), len = TOP - l.y - tug - 13 * (1 - f) * (f < 1 && q < .5 ? 1 : 1);
      const X = l.x + len * Math.sin(sw), Y = TOP - len * Math.cos(sw), ry = 1.5 * Math.exp(-1.1 * q) * Math.cos(2.7 * q + n) * clamp(1 - q / 4) + .05 * Math.sin(s * .9 + n);
      if (t <= l.cut) { l.m.position.set(X, Y, 0); l.m.rotation.set(0, ry, sw); }
      else { // falls, bounces twice, lies down
        const G = 34, rest = .27, d = t - l.cut, H = Y - rest, tf = Math.sqrt(2 * H / G), v = [.34, .13]; let y = Y - G * d * d / 2; if (d > tf) { let e = d - tf; y = rest; for (const k of v) { const T = 2 * k * tf; if (e < T) { y = rest + G * e * (T - e) / 2; break; } e -= T; } }
        const m = E.out(span(d, 0, tf * 1.75)), lie = clamp(spring(d - tf * .15, 1.15, .6), 0, 1.06); l.m.position.set(mix(X, l.to.x, m), y, mix(0, l.to.z, m)); l.m.rotation.set(-PI / 2 * lie, ry * (1 - m), mix(sw, l.yaw, m));
      }
      l.m.visible = s > go - .05; l.th.visible = t < h1 + 1.3; // the thread: tied to the letter, then it whips upwards
      const c = t - l.cut; tmpA.set(l.x, TOP, 0); if (c <= 0) { qv.set(X, Y + l.up, 0); if (!l.m.visible) qv.set(l.x + .1 * Math.sin(s * 2 + n), mix(TOP, 5 + 3 * rnd(n), E.io(span(s, .1 + rnd(n), 1.5 + rnd(n)))), 0); } else { const k = E.out(span(c, 0, .55)); qv.set(X + .9 * Math.sin(c * 19 + n) * (1 - k), mix(Y + l.up, TOP - 1.2, k), .8 * Math.cos(c * 15 + n) * (1 - k)); } tie(l.th, tmpA, qv);
    }
    barA.set(t, h1, h2); title.node.visible = t > h1 && t < enterB + 1.2; title.glyphs.forEach((g, i) => { const t0 = i < 5 ? h1 + .06 + i * .04 : h2 + .08 + (i - 5) * .05, k = spring(t - t0, 2.7, .4); g.m.scale.set(1, Math.max(k, .001), 1); g.m.position.y = title.y0 * k; g.m.visible = k > .002; g.m.rotation.x = -.6 * (1 - clamp(k)); });
    // ---- 921
    const on = t > h2 + .6; [inst, hole, rim, staff.node, desk, trieu.node].forEach((o) => { o.visible = on; }); if (rig.bare) trieu.node.visible = false;
    if (on) {
      const run = .085 * (Math.min(t, stop) - h1) + .03 * E.out(span(t, stop, stop + .4)), gone = away;
      for (let i = 0; i < 921; i++) {
        const [px, py] = tiles.pts[i], u = (i / 921 + run) % 1, r1 = rnd(i), r2 = rnd(i + 2000), w = .62 * Math.min(1, (1 - u) * 5) * (u > .82 ? .5 : 1); const p = along(u); p.x += (r1 - .5) * w; p.y += (r2 - .5) * w; p.z += (rnd(i + 4000) - .5) * w * 1.4; if (t > stop) p.y += .12 * knock(t - stop, 2.4, 3);
        const dl = .95 * (px + 5.5) / 11 + .22 * r1, k = E.io(span(t, form + dl, form + dl + .8)), f2 = drain + .75 * (5.5 - px) / 11 + .35 * r2, z = span(t, f2, f2 + .85), zi = E.in2(z);
        dummy.position.set(mix(p.x, px, k), mix(p.y, py, k) + 1.6 * Math.sin(k * PI) * (.4 + r2), mix(p.z, Z, k) + 2.4 * Math.sin(k * PI)); const turn = (1 - k) * (4 + 5 * r1); dummy.rotation.set(turn + 2.2 * Math.min(t, stop) * (1 - k), turn * .7, turn * .4); let sc = mix(1.55, 1, k) * (1 + .4 * Math.sin(z * PI));
        if (z > 0) { dummy.position.x = mix(px, HOLE.x + (r1 - .5) * 1.2, E.io(z)); dummy.position.y = py * (1 - zi) + 1.1 * Math.sin(z * PI) * (1 - z) - 1.2 * span(z, .86, 1); dummy.position.z = mix(Z, HOLE.z + (r2 - .5) * 1.2, E.io(z)); dummy.rotation.set(z * 5 * r1, z * 4, z * 6 * r2); if (z > .97) sc = 0; }
        if (z <= 0 && k <= 0 && u > .972) sc = 0; dummy.scale.setScalar(sc || .0001); dummy.updateMatrix(); inst.setMatrixAt(i, dummy.matrix);
      } inst.instanceMatrix.needsUpdate = true;
      const j = t - stop, hop = j > 0 && j < .5 ? 1.2 * Math.sin(j / .5 * PI) : 0, sink = E.in2(span(t, gone, gone + .7)); staff.node.position.set(-7.1, hop - 4.2 * sink, Z + 1.9); staff.node.rotation.z = .1 * knock(j, 2.6, 3); staff.node.scale.set(2 - .16 * knock(j - .5, 4, 7), 2 + .22 * knock(j - .5, 4, 7), 2 - .16 * knock(j - .5, 4, 7)); desk.position.y = -2.4 * E.in2(span(t, gone + .25, gone + .95));
      pop(trieu, t < drain ? t : 0, form + 1.15, .03); if (t >= drain) { const k = 1 - E.in2(span(t, drain, drain + .45)); trieu.glyphs.forEach((g) => { g.m.visible = k > .01; g.m.scale.y = Math.max(k, .001); g.m.position.y = trieu.y0 * k; }); }
    }
    const c = drift(t, camA(t), t > freeze && t < h1 ? 0 : 1); jolt(c, shake(t, [h1, h2], 1.5)); const sz = t > enterB + .9; S.at.set(sz ? 0 : 0, 0, sz ? Z + 4 : 0); if (t > dive) c.roll += .5 * E.in2(span(t, dive, tC));
    return { scene: a, cam: c, look: { bloom: lit ? .22 : .7, vignette: lit ? .1 * day : .34, threshold: lit ? 1.15 : .7, exposure: 1 + .5 * Math.exp(-7 * Math.max(0, t - h1)) * (t > h1 ? 1 : 0) } };
  };

  // ====================================================================== SET C: twenty-four hours and the line
  const c3 = makeSet(rig, { bg: '#082434', kind: 'night', sun: [-6, 16, 7], power: 3.6, tint: '#e8f3ff', reach: 13, shade: .55, envPower: .75, fog: [30, 70] });
  pool(c3, 0, 0, 17, '#1d6a8c', .8); const poolP = pool(c3, 36, 3, 9, '#7a2418', .5);
  const RR = 6.6, hours = [...Array(24)].map((_, i) => { const m = lacquer(HEX.teal, { emissive: HEX.amber, emissiveIntensity: 0 }), g = mesh(box(.95, 1, .55, .1), m), q = i / 24 * 2 * PI; g.position.set(RR * Math.sin(q), 0, -RR * Math.cos(q)); g.rotation.y = -q; c3.add(g); return { g, m, q }; });
  const date = word('Trước 01/03/2027', .98, .2, lacquer('#e9eef2')); date.node.rotation.x = -PI / 2; date.node.position.set(0, .1, .3); c3.add(date.node);
  const g24 = word('24 GIỜ', 2.7, .7, lacquer('#eef2f5')); g24.node.position.set(0, 0, -1.5); c3.add(g24.node);
  const order = slab(label([{ s: 'LỆNH ĐANG CHỜ', px: .27, c: '#7a5200', w: 800 }, { s: '500.000.000 đ', px: .56, c: HEX.navy, w: 800 }], { w: 4.2, h: 1.7, bg: '#f6d27c', px: 260 }), 4.2, 1.7, { d: .42, r: .2, body: HEX.gold, lit: .42 }); c3.add(order.node);
  // the telephone cord: a coil along a curve
  const line = new THREE.CatmullRomCurve3([V(2.1, .6, 1.7), V(4, .55, 2.6), V(8.5, .4, 3.4), V(14, .5, 2.2), V(20, .75, 3.8), V(26, .5, 2.6), V(31, .7, 3.4), V(34.1, 1.05, 3.1)]);
  class Coil extends THREE.Curve { constructor(n, r) { super(); this.n = n; this.r = r; this.f = line.computeFrenetFrames(600); } getPoint(u, o = V(0, 0, 0)) { const i = Math.min(600, Math.round(u * 600)), p = line.getPointAt(u), q = u * this.n * 2 * PI, e = Math.min(1, u * 30, (1 - u) * 30); return o.copy(p).addScaledVector(this.f.normals[i], this.r * e * Math.cos(q)).addScaledVector(this.f.binormals[i], this.r * e * Math.sin(q)); } }
  const cordMat = lacquer('#8e1f12', { roughness: .35 }), pulse = { value: 0 }, alarm = { value: 0 }; cordMat.onBeforeCompile = (s) => { s.uniforms.uP = pulse; s.uniforms.uA = alarm; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vU;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvU=uv.x;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vU;uniform float uP,uA;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nfloat w=fract(vU*3.+uP);totalEmissiveRadiance+=vec3(1.,.16,.07)*uA*(.12+1.7*exp(-pow((w-.5)*9.,2.)));'); };
  const cord = mesh(new THREE.TubeGeometry(new Coil(92, .21), 2600, .062, 7), cordMat); c3.add(cord);
  const phone = new THREE.Group(), black = lacquer('#12171d', { roughness: .22 }); phone.add(mesh(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(V(-2.1, 0, 0), V(0, 1.7, 0), V(2.1, 0, 0)), 60, .36, 24), black)); for (const s of [-1, 1]) { const e = mesh(new THREE.CylinderGeometry(.62, .78, .7, 48), black); e.position.set(s * 2.15, -.3, 0); e.rotation.z = s * .32; phone.add(e); const r = mesh(new THREE.TorusGeometry(.72, .07, 12, 48), lacquer(HEX.red, { emissive: HEX.red, emissiveIntensity: .5 })); r.rotation.x = PI / 2; r.position.set(s * 2.27, -.6, 0); r.rotation.y = s * .32; phone.add(r); } phone.position.set(36.2, 2.1, 3); phone.rotation.set(.1, -.25, -.12); c3.add(phone);
  const waves = [0, 1, 2, 3].map(() => { const m = new THREE.Mesh(new THREE.TorusGeometry(1, .022, 8, 90), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ff5a3c').multiplyScalar(1.6), transparent: true, fog: false })); c3.add(m); return m; });
  const doorsC = doorSet(c3), shut = L.speak.at - .2, tD = shut + .42, open = end('speak') + .1;
  const up = at('wait24', 13), full = at('wait24', 20), camC = path([
    { t: tC - .05, p: [0, 27, .4], l: [0, 0, 0], fov: 44, ap: .02 }, { t: tC + 1.5, p: [0, 17.5, 5], l: [0, 0, .3], fov: 36, ap: .05 }, { t: at('wait24', 7), p: [5, 12.4, 15], l: [0, .3, 0], fov: 32, ap: .08 }, { t: full, p: [-2.8, 8.6, 18], l: [0, .55, 0], fov: 32, ap: .1 }, { t: L.line.at - .2, p: [-.6, 7, 16.8], l: [.6, .7, 0], fov: 32, ap: .1 },
    { t: L.line.at + .7, p: [8.4, 1.9, 10.6], l: [10.5, .6, 3], fov: 38, ap: .1 }, { t: L.line.at + 1.45, p: [22, 1.7, 10], l: [25, .8, 3], fov: 42, ap: .08 }, { t: end('line') - .3, p: [34, 2.3, 13.2], l: [36, 1.75, 3], fov: 32, ap: .12 }, { t: shut + .5, p: [35.4, 2.2, 11.6], l: [36.1, 1.8, 3], fov: 31, ap: .12 },
  ]);
  let doorK = 1;
  const drawC = (t) => {
    const n = hours.length; hours.forEach(({ g, m }, i) => { const t0 = mix(up, full + .35, i / n), k = spring(t - t0, 2.6, .4), h = .22 + 1.75 * k; g.scale.y = h; g.position.y = h / 2; m.color.lerpColors(new THREE.Color(HEX.teal), new THREE.Color(HEX.amber), clamp(k)); m.emissiveIntensity = clamp(k) * (.12 + .7 * Math.exp(-2.4 * Math.max(0, t - t0))); });
    date.glyphs.forEach((g, i) => { const k = spring(t - tC - .35 - i * .03, 2, .5); g.m.position.z = -6 * (1 - k); g.m.visible = k > .02; g.m.scale.setScalar(clamp(k, .001, 1.2)); }); const od = at('wait24', 7), fall = span(t, od - .1, od + .28); date.node.visible = t < od + .3;
    order.node.visible = t > od - .1; order.node.rotation.set(-1.02, 0, 0); order.node.position.set(0, .72 + 15 * (1 - fall * fall) + .1 * Math.abs(knock(t - od - .28, 3.4, 6)), 2.1); pop(g24, t, full - .05, .05);
    const ring = t > L.line.at - .5; alarm.value = E.io(span(t, L.line.at - .5, L.line.at + .2)); pulse.value = t * 1.35; cord.visible = t > od + .2; const pr = 1.4 * alarm.value; poolP.material.opacity = .25 + .3 * alarm.value;
    phone.position.y = 2.1 + .12 * Math.sin(t * 2.1); phone.rotation.z = -.12 + .035 * Math.sin(t * 31) * alarm.value * (Math.sin(t * 5) > 0 ? 1 : .1); waves.forEach((w, i) => { const k = ((t * .75 + i / 4) % 1); w.visible = ring; w.position.set(34 - .5 * k, 1.45 - .8 * k, 3 + .2 * k); w.rotation.set(PI / 2 + .1, -.35, 0); w.scale.setScalar(.6 + 2.6 * k); w.material.opacity = (1 - k) ** 2 * pr * .5; });
    const c = drift(t, camC(t)), far = t > L.line.at + .6; c3.userData.at.set(far ? c.lx : 0, 0, far ? 3 : 0); jolt(c, shake(t, [od + .28], .8)); doorK = 1 - E.in2(span(t, shut, shut + .34)); c.ap *= doorK; film.after = () => doorsC(rig.eye, doorK, t, shut + .3);
    return { scene: c3, cam: c, look: { bloom: .42, vignette: .3 * doorK, threshold: .8 } };
  };
  c3.background = BG.tide;

  // ====================================================================== SET D: two people, one sentence
  const d4 = makeSet(rig, { bg: HEX.day, kind: 'day', reach: 14, shade: .36, power: 2.4 }), doorsD = doorSet(d4), PH = 6.35, PW = PH * 436 / 839, X1 = -5.2, X2 = 5.2; d4.background = BG.day;
  const mk = (map, x, ry) => { const s = slab(map, PW, PH, { d: .42, r: .34, rim: .12 }); s.node.position.set(x, PH / 2 + .14, 0); s.node.rotation.y = ry; d4.add(s.node); return s; }, pHoa = mk(tex['phone-hoa'], X1, .16), pLan = mk(tex['phone-lan'], X2, -.16);
  const say = (x) => { const m = lacquer(HEX.navy), w1 = word('Chuyển cho con', .66, .26, m), w2 = word('làm nhà', .66, .26, m), n = new THREE.Group(); w1.node.position.y = .8; n.add(w1.node, w2.node); n.position.set(x, PH + .55, 0); d4.add(n); return { n, m, all: [...w1.glyphs.map((g) => ({ ...g, y: .8 + w1.y0, n: w1.node })), ...w2.glyphs.map((g) => ({ ...g, y: w2.y0, n: w2.node }))], w1, w2 }; };
  const sayH = say(X1), sayL = say(X2), redThread = new THREE.MeshStandardMaterial({ color: '#8c4a3c', roughness: .7 }), strings = sayL.all.map((g) => ({ g, m: thread(d4, redThread) }));
  const plate = (head, name, hex, ink = '#ffffff') => { const s = slab(label([{ s: head, px: .25, c: ink, w: 600 }, { s: name, px: .42, c: ink, w: 800 }], { w: 4.9, h: 1.12, bg: hex, px: 240, gap: 1.24 }), 4.9, 1.12, { d: .3, r: .14, rim: .03, body: hex, lit: .45 }); d4.add(s.node); return s; };
  const nH1 = plate('Tên con bác khai', 'Nguyễn Văn Nam', '#ffffff', HEX.navy), nH2 = plate('Chủ tài khoản nhận', 'NGUYEN VAN NAM', HEX.green), nL1 = plate('Tên con bà khai', 'Nguyễn Văn Tuấn', '#ffffff', HEX.navy), nL2 = plate('Chủ tài khoản nhận', 'TRAN VAN HUNG', HEX.red);
  const barD = bars(d4, X2, .1, 1, 2.6), aH1 = at('ask', 0), aH2 = Math.max(at('ask', 1), aH1 + .24), cardK = PW / 436, card = slab(tex['card-script'], 408 * cardK, 268 * cardK, { d: .14, r: .1, rim: .02, body: '#d77a06', lit: .62 }); d4.add(card.node);
  const lift = aH2 + .35, tE = end('ask') + .62, dockH = at('hoa', 3), hitL = at('stranger', 6);
  const camD = path([
    { t: tD, p: [0, 5, 22], l: [0, 4.1, 0], ap: .02 }, { t: open + .7, p: [-.6, 4.6, 20.4], l: [0, 4, 0], ap: .08 }, { t: L.hoa.at - .15, p: [-1.6, 4.4, 19], l: [-.8, 3.95, 0], ap: .1 }, { t: dockH, p: [-1.4, 4.7, 18.6], l: [-2.6, 4.3, 0], ap: .1 }, { t: end('hoa') - .2, p: [-.8, 4.6, 18.1], l: [-2.5, 4.3, 0], ap: .1 },
    { t: L.stranger.at + .35, p: [1.3, 4.6, 18.6], l: [2.5, 4.3, 0], ap: .1 }, { t: aH1 - .1, p: [2.8, 4.4, 18.1], l: [3, 4.3, 0], ap: .1 }, { t: aH2 + .5, p: [5, 4.2, 18.6], l: [5, 4.1, 0], ap: .1 }, { t: tE - .5, p: [4.7, 4, 15.4], l: [5.2, 3.8, 0], ap: .06 }, { t: tE, p: [4.7, 4, 15], l: [5.2, 3.8, 0], ap: 0 },
  ]);
  const dockAt = (s, x, y, z, ry) => { s.node.position.set(x, y, z); s.node.rotation.set(0, ry, 0); };
  const drawD = (t) => {
    const s0 = at('same', 0) - .3; [pHoa, pLan].forEach((p, i) => { const k = spring(t - open + .1 - i * .12, 1.7, .5); p.node.position.y = PH / 2 + .14 - 1.4 * (1 - k) * 0 + .0; p.node.rotation.y = (i ? -.16 : .16) + (1 - k) * (i ? 1.4 : -1.4); });
    // the sentence: on the left it stands on the phone, on the right it hangs
    sayH.all.forEach((g, i) => { const k = spring(t - at('same', 3) + .1 - i * .02, 2.4, .42); g.m.scale.setScalar(Math.max(k, .001)); g.m.position.y = g.y - (g.n === sayH.w1.node ? .8 : 0); });
    sayL.all.forEach((g, i) => {
      const k = spring(t - at('same', 3) - .1 - i * .02, 1.2, .4), q = Math.min(t, aH1), sw = .02 * Math.sin(q * 1.9 + i * .8), base = g.y - (g.n === sayL.w1.node ? .8 : 0), cut = (i % 2 ? aH1 : aH2) + .05 * rnd(i), d = t - cut; let y = base + 7 * (1 - k), x = g.x, z = 0, rx = 0, rz = sw; g.m.scale.setScalar(1);
      if (d > 0) { const G = 30, H = PH + .55 + g.y - .15, tf = Math.sqrt(2 * H / G), T = .5 * tf, e = d - tf; const drop = d < tf ? G * d * d / 2 : H - (e < T ? G * e * (T - e) / 2 : 0); y -= drop; z = (1.3 + 3.2 * rnd(i + 3)) * E.out(span(d, 0, tf * 1.6)); x += (rnd(i + 11) - .5) * 5 * E.out(span(d, 0, tf * 1.6)); rx = -PI / 2 * clamp(spring(d - .1, 1.2, .6), 0, 1); rz = (rnd(i + 5) - .5) * 3 * E.out(span(d, 0, tf * 1.5)); }
      g.m.position.set(x, y, z); g.m.rotation.set(rx, 0, rz); g.m.visible = t > at('same', 3) - .15 + i * .02;
      const st = strings[i], wx = X2 + x, wy = PH + .55 + (g.n === sayL.w1.node ? .8 : 0) + y + .3; st.m.visible = g.m.visible && d < .6; tie(st.m, V(X2 + g.x * 1.04, 17, 0), d <= 0 ? V(wx, wy, 0) : V(X2 + g.x + .7 * Math.sin(d * 20 + i) * (1 - span(d, 0, .5)), mix(PH + 1.8, 14, E.out(span(d, 0, .5))), 0));
    });
    sayH.m.color.set(HEX.navy); sayL.m.color.set(HEX.navy);
    // the names: one locks, one is thrown back
    const PZ = 1.05, y1 = 4.6, P1 = -.75, P2 = .75, inH = spring(t - L.hoa.at - .1, 1.8, .5), inL = spring(t - L.stranger.at + .05, 1.8, .5), outAll = E.in2(span(t, aH1 - .05, aH1 + .3));
    dockAt(nH1, P1, y1 + 8 * (1 - inH), PZ, -.12); const kd = E.in2(span(t, dockH - .3, dockH)); const offH = E.in2(span(t, L.stranger.at - .35, L.stranger.at + .1)); dockAt(nH2, P1, mix(-1.6, y1 - 1.2, kd) - .05 * knock(t - dockH, 6, 8) - 8 * offH, PZ, -.12); nH2.node.visible = t > dockH - .32 && offH < 1; nH1.node.visible = t > L.hoa.at && offH < 1; nH1.node.position.y += .09 * knock(t - dockH, 6, 8) - 8 * offH;
    dockAt(nL1, P2, y1 + 8 * (1 - inL), PZ, .12); nL1.node.visible = t > L.stranger.at - .1 && outAll < .98; const kl = E.in2(span(t, hitL - .3, hitL)), b = t - hitL, back = b > 0 ? 1 : 0; dockAt(nL2, P2 - back * .5 * E.out(span(b, 0, .4)), mix(-1.6, y1 - 1.2, kl) - back * (.7 * spring(b, 1.6, .5)), PZ + back * .55 * E.out(span(b, 0, .4)), .12); nL2.node.rotation.z = back * -.17 * spring(b, 2, .35); nL2.node.visible = t > hitL - .32 && outAll < .98; nL1.node.position.y += .12 * knock(b, 6, 7);
    if (outAll > 0) for (const s of [nL1, nL2]) { s.node.position.z += 3 * outAll; s.node.position.y -= 5 * outAll; s.node.rotation.x = 1.6 * outAll; }
    barD.set(t, aH1, aH2); const flip = t > aH1 + .02; pLan.show(flip ? tex['phone-script'] : tex['phone-lan']); pLan.node.rotation.y = -.16 * (1 - E.io(span(t, aH1, aH1 + .3))) + (1 - spring(t - open - .02, 1.7, .5)) * 1.4; pLan.node.position.z = .25 * knock(t - aH1, 4, 6);
    const c = drift(t, camD(t)); jolt(c, shake(t, [aH1, aH2], 1.1)); c.fd = t > lift ? mix(Math.hypot(c.x - c.lx, c.y - c.ly, c.z - c.lz), 4.75, E.io(span(t, lift, lift + .4))) : 0; if (t > lift + .4) c.fd = mix(4.75, 3.02, E.in(span(t, tE - .62, tE))); const dk = E.io5(span(t, open, open + .75)), fill = E.in(span(t, tE - .62, tE)); if (t < open + .8) c.ap *= dk;
    card.node.visible = t > lift; const k = spring(t - lift, 1.15, .62), y0 = PH / 2 + .14 + PH * (.5 - 505 / 839);
    film.after = () => { doorsD(rig.eye, dk, t, shut + .3); const eye = rig.eye, q0 = new THREE.Quaternion(), p0 = V(X2, y0, .24); if (card.node.visible) { const D = mix(4.75, 3.02, fill); inLens(card.node, eye, mix(-.02, 0, fill), mix(.13, 0, fill), D, [0, .06 * Math.sin(t * 1.3) * (1 - fill), 0]); const pt = card.node.position.clone(), qt = card.node.quaternion.clone(), kk = clamp(k, 0, 1.03); card.node.position.lerpVectors(p0, pt, kk); card.node.position.y += .25 * Math.sin(clamp(k) * PI); card.node.quaternion.slerpQuaternions(q0, qt, clamp(k)); } };
    return { scene: d4, cam: c, look: { bloom: .2, vignette: .1 * dk, threshold: 1.15 } };
  };

  // ====================================================================== SET E: every way round, twenty-nine, and the name
  const e5 = makeSet(rig, { bg: HEX.day, kind: 'day', reach: 14, shade: .37, power: 2.4 }), CX = -.7, CW = 7.4, sH = [122, 103, 103].map((h) => h / 564 * CW), sy = [sH[0] / 2 + .05, sH[0] + .14 + sH[1] / 2, sH[0] + sH[1] + .22 + sH[2] / 2];
  const card2 = slab(tex['card-script'], 408 * cardK, 268 * cardK, { d: .14, r: .1, rim: .02, body: '#d77a06', lit: .62 }); e5.add(card2.node);
  const sig = ['sig-secret', 'sig-off', 'sig-split'].map((n, i) => { const s = slab(tex[n], CW, sH[i], { d: .5, r: .16, rim: .02, body: '#d98a1a', lit: .55 }); e5.add(s.node); return s; });
  const s1 = tE + .55, s2 = at('off', 4), s3 = at('split', 4), land = [s1, s2, s3], digits = ['1', '2', '3'].map((d) => { const w = word(d, 4.3, .8, lacquer(HEX.teal)); w.node.position.set(-6.55, .72, .2); e5.add(w.node); return w; }), dl = word('bằng chứng', .62, .22, lacquer(HEX.navy)); dl.node.position.set(-6.55, 0, .9); e5.add(dl.node);
  const no = word('KHÔNG!', 1.35, .42, lacquer('#55656f')); e5.add(no.node); const bang = at('deny', 0) + .24;
  const TX = 6.1, sw = new THREE.Group(), swBody = mesh(box(3.6, 1.75, .7, .34, 8), lacquer(HEX.teal)), knob = mesh(new THREE.CylinderGeometry(.68, .68, .5, 56), lacquer('#f3f5f7')); knob.rotation.x = PI / 2; sw.add(swBody, knob); const swL = word('Chờ 24 giờ', .56, .2, lacquer(HEX.navy)); swL.node.position.y = 1.2; sw.add(swL.node); e5.add(sw); const flipT = at('off', 0) + .12;
  const gold = [-1, 1].map((s) => { const g = slab(label([{ s: '300 triệu', px: .4, c: HEX.navy, w: 800 }], { w: 2.1, h: 1.2, bg: '#f2c14e', px: 260 }), 2.1, 1.2, { d: .7, r: .1, rim: .02, body: HEX.gold, lit: .4 }); e5.add(g.node); return { ...g, s }; }), cutT = at('split', 1), goldIn = Math.max(L.split.at - .45, s2 + .35);
  const PGW = 10.6, PGH = PGW * 1021 / 1240, page = slab(tex.evidence, PGW, PGH, { d: .36, r: .2, rim: .08, lit: .6 }); const pagePivot = new THREE.Group(); page.node.position.y = PGH / 2 + .12; pagePivot.add(page.node); pagePivot.position.set(0, 0, -3.4); e5.add(pagePivot); const pg = L.page.at - .35, fly = L.page.at + .15;
  // three solids: microphone, scales, person
  const GX = 30, TRI = [GX - 9.6, GX - 4.8, GX], steel = metal('#c3ced6', { roughness: .22 }), tealL = lacquer(HEX.teal), amberL = amber(), mic = new THREE.Group(); { const cap = mesh(new THREE.CapsuleGeometry(.52, .85, 12, 40), tealL); cap.position.y = 2.15; const yoke = mesh(new THREE.TorusGeometry(.86, .085, 14, 60, PI), amberL); yoke.rotation.z = PI; yoke.position.y = 2; const pole = mesh(new THREE.CylinderGeometry(.085, .085, .85, 16), amberL); pole.position.y = .75; const foot = mesh(new THREE.CylinderGeometry(.62, .7, .16, 48), amberL); foot.position.y = .3; mic.add(cap, yoke, pole, foot); for (let i = 0; i < 4; i++) { const r = mesh(new THREE.TorusGeometry(.53, .022, 8, 48), steel); r.rotation.x = PI / 2; r.position.y = 1.95 + i * .2; mic.add(r); } }
  const scale = new THREE.Group(), beam = new THREE.Group(), pans = []; { const post = mesh(new THREE.CylinderGeometry(.09, .11, 2.4, 20), amberL); post.position.y = 1.45; const foot = mesh(new THREE.CylinderGeometry(.75, .85, .18, 48), amberL); foot.position.y = .3; const b = mesh(box(3, .13, .13, .06), tealL); beam.add(b); beam.position.y = 2.65; const tip = mesh(new THREE.SphereGeometry(.17, 24, 18), amberL); tip.position.y = 2.7; scale.add(post, foot, beam, tip); for (const s of [-1, 1]) { const g = new THREE.Group(), bowl = mesh(new THREE.SphereGeometry(.6, 40, 16, 0, 2 * PI, PI / 2, PI / 2), new THREE.MeshPhysicalMaterial({ color: HEX.teal, roughness: .3, clearcoat: .7, side: THREE.DoubleSide })); bowl.scale.y = .45; bowl.position.y = -.95; g.add(bowl); for (const a2 of [0, 2.1, 4.2]) { const th = thread(g, steel); tie(th, V(0, 0, 0), V(.58 * Math.cos(a2), -.95, .58 * Math.sin(a2))); } scale.add(g); pans.push({ g, s }); } }
  const tags = [['AI', 'lắng nghe'], ['Luật', 'chọn bước đi'], ['Con người', 'quyết định']].map(([p, q], i) => { const a1 = word(p, .74, .24, lacquer(HEX.navy)), a2 = word(q, .52, .2, lacquer(i === 2 ? '#9a6400' : HEX.teal)); a1.node.position.set(TRI[i], .74, 2.35); a2.node.position.set(TRI[i], .02, 2.35); e5.add(a1.node, a2.node); return [a1, a2]; });
  const PD = 1.45, plinth = TRI.map((x) => { const m = mesh(new THREE.CylinderGeometry(1.75, 1.9, PD, 72), lacquer('#d3dee6')); m.position.x = x; e5.add(m); return m; }); mic.position.set(TRI[0], PD, 0); scale.position.set(TRI[1], PD, 0); e5.add(mic, scale); const popT = [at('trio', 0), at('trio', 3), at('trio', 7)];
  // 29 people: three rows of 10, 9, 10. The person who decides is the one in the middle.
  const SP = 1.72, crowd = []; [[10, -2.1], [9, 0], [10, 2.1]].forEach(([n, z]) => { for (let i = 0; i < n; i++) { const m = lacquer('#aebcc6'), p = person(m), col = mesh(new THREE.CylinderGeometry(.56, .56, 1, 40), lacquer('#cfd9df')); e5.add(p.node, col); crowd.push({ p, m, col, x: GX + (i - (n - 1) / 2) * SP, z, hero: n === 9 && i === 4 }); } });
  const order29 = crowd.map((_, i) => i).sort((p, q) => rnd(p + 71) - rnd(q + 71)), in5 = new Set(order29.slice(0, 5)), in21 = new Set(order29.slice(0, 21)), greyC = new THREE.Color('#aebcc6'), tealC = new THREE.Color(HEX.teal), amberC = new THREE.Color(HEX.amber), blueC = new THREE.Color('#6d93aa'), lightC = new THREE.Color('#e8eef2');
  const f0 = end('trio') + .15, sweep1 = [at('five', 0), at('five', 5)], sit = L.twentyone.at - .45, sweep2 = [at('twentyone', 0) - .05, at('twentyone', 3) + .1], g0 = end('rest') + .1;
  const wand = mesh(box(.16, 3.4, 8.4, .07), new THREE.MeshPhysicalMaterial({ color: '#7f95a3', transparent: true, opacity: .55, roughness: .2 })); wand.castShadow = false; e5.add(wand); const barE = [0, 1].map(() => { const m = mesh(box(.42, 3.6, 8.6, .16), amberL); e5.add(m); return m; });
  const num = (s, hex) => { const w = word(s, 2.7, .6, lacquer(hex)); w.node.position.set(GX + 4.7, 3.95, -5.2); e5.add(w.node); return w; }, shelf = mesh(box(20, .34, 1.7, .14), lacquer('#dbe4ea')), n5 = num('5/29', '#5c7f94'), n21 = num('21/29', HEX.teal), m5 = word('Chỉ hỏi mục đích', 1.12, .34, lacquer(HEX.navy)), m21 = word('Second Thought', 1.12, .34, lacquer(HEX.navy)); [m5, m21].forEach((w) => { w.node.position.set(GX - 3.9, 3.95, -5); e5.add(w.node); }); e5.add(shelf);
  const r2 = word('8 người còn lại: SmartBot + SmartVoice, Vòng 2', .5, .14, lacquer('#9a6400')); r2.node.position.set(GX, .12, 4.5); r2.node.rotation.x = -.5; e5.add(r2.node);
  // the logo: a speech bubble round two bars
  const K = .24, lx = (x) => (x - 24) * K, ly = (y) => (22 - y) * K, bs = new THREE.Shape(); bs.moveTo(lx(24), ly(5)); bs.bezierCurveTo(lx(12.6), ly(5), lx(4), ly(12.4), lx(4), ly(22)); bs.bezierCurveTo(lx(4), ly(27.6), lx(6.9), ly(32.3), lx(11.5), ly(35.3)); bs.lineTo(lx(9.5), ly(43)); bs.lineTo(lx(18.8), ly(38.5)); bs.bezierCurveTo(lx(20.5), ly(38.8), lx(22.2), ly(39), lx(24), ly(39)); bs.bezierCurveTo(lx(35.4), ly(39), lx(44), ly(31.6), lx(44), ly(22)); bs.bezierCurveTo(lx(44), ly(12.4), lx(35.4), ly(5), lx(24), ly(5));
  const bubG = new THREE.ExtrudeGeometry(bs, { depth: .7, bevelEnabled: true, bevelThickness: .16, bevelSize: .14, bevelSegments: 6, curveSegments: 40 }); bubG.translate(0, 0, -.86); const logo = new THREE.Group(), bub = mesh(bubG, lacquer('#edf1f4', { roughness: .28 })); logo.add(bub); e5.add(logo); const lb = [-1, 1].map((s) => { const m = mesh(box(5 * K, 19 * K, .8, .5, 10), amberL); m.position.set(s * 5 * K, 0, .3); logo.add(m); return m; });
  const ring = bs.getSpacedPoints(29).slice(0, 29).map((p) => ({ x: GX + p.x * 1.17, z: -p.y * 1.17 })), used = new Set(); [...crowd].sort((p, q) => p.x - q.x).forEach((c) => { let best = -1, bd = 1e9; ring.forEach((r, i) => { const d = Math.hypot(r.x - c.x, r.z - c.z); if (!used.has(i) && d < bd) { bd = d; best = i; } }); used.add(best); c.to = ring[best]; });
  const nightWave = wave(e5, HEX.navy, GX, 0), envE = e5.environment, tilt = end('need') + .15, fillB = at('need', 8), b1 = at('need', 12), b2 = Math.max(at('need', 13), b1 + .24), LY = 6.75;
  const nameW = word('Second Thought', 1.75, .5, lacquer('#eef2f5')), tag = word('Khoan đã, trước khi tiền đi.', .78, .24, lacquer(HEX.amber, { emissive: HEX.amber, emissiveIntensity: .25 })); nameW.node.position.set(GX, .2, 1.2); tag.node.position.set(GX, -1.25, 1.5); e5.add(nameW.node, tag.node);
  const camE = path([
    { t: tE - .05, p: [0, 4, 16], l: [-.4, 2.6, 0], ap: 0 }, { t: tE + .6, p: [-1.6, 4.3, 21.4], l: [-.6, 2.5, 0], ap: .06 }, { t: bang, p: [-.6, 4.1, 20.9], l: [-.2, 2.45, 0], ap: .1 }, { t: L.off.at, p: [1.6, 4.2, 21], l: [.1, 2.45, 0], ap: .1 }, { t: s2 + .3, p: [.8, 4.1, 21.2], l: [0, 2.55, 0], ap: .1 }, { t: L.split.at, p: [2.4, 4.3, 21.2], l: [.3, 2.55, 0], ap: .1 }, { t: s3 + .3, p: [.8, 4.3, 21.6], l: [.1, 2.8, 0], ap: .1 },
    { t: fly + .8, p: [-1.4, 4.9, 16.2], l: [-.3, 4.6, -3.4], ap: .08 }, { t: end('page') + .25, p: [-.6, 5, 13.2], l: [.2, 4.8, -3.4], ap: .08 }, { t: popT[0] - .05, p: [17, 4.2, 17], l: [21.2, 2.35, 0], ap: .1 }, { t: popT[1], p: [23, 4, 18], l: [23.6, 2.3, 0], ap: .1 }, { t: popT[2] + .5, p: [26, 3.8, 18.2], l: [25.4, 2.3, 0], ap: .1 }, { t: f0, p: [27.2, 3.8, 16.4], l: [27.2, 2.3, 0], ap: .1 },
    { t: f0 + 1.3, p: [GX - 1.8, 8.8, 20.5], l: [GX, 1.75, -1.6], fov: 34, ap: .1 }, { t: sit, p: [GX + 1, 8.2, 19.6], l: [GX, 1.85, -1.7], fov: 34, ap: .1 }, { t: end('twentyone') + .2, p: [GX + 2.2, 7.6, 20], l: [GX, 1.9, -1.6], fov: 34, ap: .1 }, { t: g0, p: [GX - .6, 8, 20.8], l: [GX, 1.6, -.8], fov: 34, ap: .1 },
    { t: at('need', 3), p: [GX, 25, 3], l: [GX, 0, .15], fov: 32, ap: .06 }, { t: tilt, p: [GX, 22.5, 1.2], l: [GX, 0, .1], fov: 32, ap: .06 }, { t: tilt + 1.25, p: [GX, 5.4, 27.5], l: [GX, 4.25, 0], fov: 32, ap: .1 }, { t: TL.duration + .1, p: [GX, 4.7, 25.2], l: [GX, 4.3, 0], fov: 32, ap: .1 },
  ]);
  const drawE = (t) => {
    const S = e5.userData, nightT = g0 + .35, isNight = t > nightT + .95; nightWave(t > nightT && t < nightT + .97 ? .1 + 75 * E.in2(span(t, nightT, nightT + .9)) : 0); e5.background = isNight ? BG.navy : BG.day; { const f = E.io(span(t, tilt, tilt + 1)); S.off.set(mix(-7, -5, f), mix(13, 9, f), mix(9, 17, f)); } const nk = t > nightT + .3; e5.environment = nk ? envNight : envE; e5.environmentIntensity = nk ? .85 : .75; S.floor.material.opacity = nk ? .5 : .37; S.sun.color.set(nk ? '#fff0da' : '#ffffff'); S.sun.intensity = nk ? 3 : 2.4;
    const early = t < f0 + .8, late = t > end('page') - .2; [pagePivot, dl.node, no.node, sw, ...sig.map((s) => s.node), ...digits.map((d) => d.node), ...gold.map((g) => g.node)].forEach((o) => { o.visible = early; }); [mic, scale, ...plinth].forEach((o) => { o.visible = late && t < f0 + 1; }); plinth.forEach((m, i) => { const k = spring(t - popT[i] + .12, 2.2, .5) * (1 - E.io(span(t, f0 + (i < 2 ? 0 : .1), f0 + .6))); m.scale.y = Math.max(k, .001); m.position.y = PD * k / 2; if (k < .003) m.visible = false; }); tags.flat().forEach((w) => { w.node.visible = late && t < f0 + 1; });
    if (early) {
      sig.forEach((s, i) => { const h = land[i], k = span(t, h - .26, h), later = land.slice(i + 1).reduce((q, x) => q + knock(t - x, 6, 9), 0); s.node.position.set(CX, sy[i] + 13 * (1 - k * k) + .1 * Math.abs(knock(t - h, 5, 8)) - .03 * later, 0); s.node.rotation.set(-.04, .02 * knock(t - h, 4, 6) * (i % 2 ? -1 : 1), .02 * knock(t - h, 4, 6)); s.node.scale.setScalar(1); s.node.visible = k > 0;
        const q = t - bang; if (i === 0 && q > 0) { s.node.position.x -= .35 * knock(q, 3, 5); s.node.rotation.z += .03 * knock(q, 5, 5); }
        const f = E.io5(span(t, fly + (2 - i) * .13, fly + .75 + (2 - i) * .13)); if (f > 0) { const rowsY = [.352, .60, .80][i], tx = PGW * (.1825 - .5), ty = .12 + PGH * (1 - rowsY), sc = PGW * .305 / CW; s.node.position.lerp(V(tx, ty, -3.1), f); s.node.position.z += 2.6 * Math.sin(f * PI); s.node.scale.setScalar(mix(1, sc, f)); s.node.rotation.y = .5 * Math.sin(f * PI); s.node.visible = f < .995; } });
      digits.forEach((d, i) => { const k0 = spring(t - land[i] - .02, 2.4, .42), k1 = i < 2 ? E.in2(span(t, land[i + 1] - .12, land[i + 1] + .02)) : 0, out = E.in2(span(t, pg, pg + .4)), k = k0 * (1 - k1) * (1 - out), g = d.glyphs[0].m; g.visible = k > .003; g.scale.set(1, Math.max(k, .001), 1); g.position.y = d.y0 * k; g.rotation.y = .5 * (1 - clamp(k0)) + .05 * Math.sin(t * 1.4); if (i === 0) g.rotation.z = .05 * knock(t - bang, 5, 5); });
      pop(dl, t < pg ? t : 0, s1 + .1, .02);
      no.glyphs.forEach((g, i) => { const k = E.in2(span(t, bang - .38, bang)), q = t - bang; let x = mix(15, CX + CW / 2 + .9, k) + g.x + no.width / 2 - .4 * k * 0, y = .95 + .5 * Math.sin(k * PI) + g.m.geometry.userData.o * 0 || 0, z = 1.1, r = [0, 0, 0]; y = .85 + .5 * Math.sin(k * PI); if (q > 0) { const vx = 3.5 + 6 * rnd(i + 1), vy = 6 + 6 * rnd(i + 21), vz = 1.5 + 5 * rnd(i + 31), G = 30, tf = (vy + Math.sqrt(vy * vy + 2 * G * .6)) / G, e = Math.min(q, tf); x += vx * Math.min(q, tf * 1.3); z += vz * Math.min(q, tf * 1.2); y += vy * e - G * e * e / 2; if (q > tf) { const u = q - tf, T = .3; y = .23 + (u < T ? G * u * (T - u) / 2 : 0); } const s = E.out(span(q, 0, tf * 1.3)); r = [-PI / 2 * s, 2 * s * (1 - s), (rnd(i + 7) - .5) * 5 * s]; } const gone = E.in2(span(t, flipT - .5, flipT - .1)); g.m.position.set(x + 9 * gone, y, z); g.m.rotation.set(...r); g.m.visible = k > .01 && gone < .98; });
      const si = spring(t - (L.off.at - .42), 2, .5), so = E.in2(span(t, goldIn - .15, goldIn + .2)); sw.visible = si > .002 && so < .98; sw.position.set(TX + 9 * so, .98 + 5 * (1 - si) * 0, .8); sw.scale.setScalar(Math.max(si, .001)); const kf = spring(t - flipT, 3, .5); knob.position.set(mix(.9, -.9, kf), 0, .42); swBody.material.color.lerpColors(tealC, new THREE.Color('#8b979f'), clamp(kf)); sw.rotation.y = -.22 + .1 * knock(t - flipT, 4, 5);
      gold.forEach((g) => { const k = spring(t - goldIn, 2, .5), c = spring(t - cutT, 2.2, .45), out = E.in2(span(t, pg, pg + .4)); g.node.visible = k > .002 && out < .98; g.node.position.set(TX + g.s * (1.06 + .5 * c) + 9 * out, .64 + .9 * (1 - clamp(k)) * 0 + .35 * Math.abs(knock(t - cutT, 2.6, 4)), 1); g.node.scale.setScalar(Math.max(k, .001)); g.node.rotation.set(0, -.15 + g.s * -.25 * c, -g.s * .06 * c); });
      const pr = spring(t - pg, 1.15, .55); pagePivot.rotation.x = -PI / 2 * (1 - pr) - .03; pagePivot.visible = pr > .003;
    }
    if (late) {
      [mic, scale].forEach((o, i) => { const k = spring(t - popT[i], 2.1, .42) * (1 - E.in2(span(t, f0, f0 + .5))); o.visible = k > .003; o.scale.set(1, Math.max(k, .001), 1).multiplyScalar(.62 + .38 * clamp(k)); o.rotation.y = -.35 + .5 * (1 - clamp(k)) + .1 * Math.sin(t); }); beam.rotation.z = .2 * knock(t - popT[1], 1.1, 1.3); pans.forEach(({ g, s }) => { g.position.set(s * 1.42 * Math.cos(beam.rotation.z), 2.62 + s * 1.42 * Math.sin(beam.rotation.z), 0); });
      tags.forEach(([p, q], i) => { const t1 = t < f0 && !rig.bare ? t : 0; pop(p, t1, popT[i] + .08, .025); pop(q, t1, popT[i] + .2, .018); });
    }
    // the crowd
    const go = t > popT[2] - .1, dn = t - f0, p1 = mix(GX - 10.5, GX + 10.5, E.io(span(t, ...sweep1))), p2 = mix(GX - 11, GX + 11, E.io(span(t, ...sweep2)));
    crowd.forEach((c, i) => {
      const { p, m, col } = c; p.node.visible = go && t < fillB + .75; col.visible = false; if (!p.node.visible) return;
      const born = c.hero ? popT[2] : f0 + .12 + .045 * Math.hypot(c.x - GX, c.z), k = spring(t - born, 2, .48), big = c.hero ? mix(1.72, 1.12, E.io(span(dn, 0, .9))) : 1.12, passed1 = p1 > c.x && t < sit + .4 && t > sweep1[0], passed2 = p2 > c.x && t > sweep2[0]; const T1 = sweep1[0] + (sweep1[1] - sweep1[0]) * inv((c.x - GX + 10.5) / 21), T2 = sweep2[0] + (sweep2[1] - sweep2[0]) * inv((c.x - GX + 11) / 22);
      const u1 = in5.has(i) ? spring(t - T1, 2, .45) * (1 - E.io(span(t, sit, sit + .3))) : 0, u2 = in21.has(i) ? spring(t - T2, 2, .42) : 0, walk = E.io(span(t, g0 + .15 + .25 * rnd(i), g0 + 1.25 + .25 * rnd(i))), h = (1.25 * u1 + 1.55 * u2) * (1 - walk), left = !in21.has(i) && t > L.rest.at, sink = E.in2(span(t, fillB, fillB + .5));
      const hop = walk > 0 && walk < 1 ? .25 * Math.abs(Math.sin(walk * 5 * PI)) : 0; p.node.visible = k > .004; const lift3 = c.hero ? PD * (1 - E.io(span(t, f0 + .1, f0 + .6))) : 0; p.node.position.set(mix(c.x, c.to.x, walk), h + hop - 2.4 * sink + lift3, mix(c.z, c.to.z, walk)); p.node.scale.set(big, big * Math.max(k, .001), big); p.node.rotation.z = passed1 || passed2 ? .1 * knock(t - (passed2 ? T2 : T1), 3, 4) : 0; col.visible = h > .02; col.position.set(p.node.position.x, h / 2, p.node.position.z); col.scale.y = Math.max(h, .001);
      const pul = left ? .5 + .5 * Math.sin((t - L.rest.at) * 7) : 0; m.color.copy(greyC); if (c.hero) m.color.lerpColors(tealC, greyC, E.io(span(dn, .2, .9))); if (u1 > .01) m.color.lerp(blueC, clamp(u1)); if (u2 > .01) m.color.lerp(tealC, clamp(u2)); if (left) m.color.lerp(amberC, pul * .9 * (1 - walk)); if (walk > 0) m.color.lerp(lightC, walk); col.material.color.set(u2 > .01 ? '#7fa9bd' : '#cfd9df');
    });
    { const k = spring(t - f0 - .5, 1.6, .55) * (1 - E.in2(span(t, g0 + .05, g0 + .55))); shelf.visible = k > .003; shelf.position.set(GX, mix(-1, 3.76, k), -5.1); shelf.scale.x = Math.max(clamp(k), .001); }
    wand.visible = t > sweep1[0] - .02 && t < sweep1[1] + .15; wand.position.set(p1, 1.72, 0); barE.forEach((b, i) => { b.visible = t > sweep2[0] - .02 && t < sweep2[1] + .2; b.position.set(p2 + (i ? .55 : -.55), 1.82, 0); });
    const shown = go && t < g0 + .5, leave = E.in2(span(t, g0, g0 + .4)); [[m5, sweep1[0], sit], [m21, sweep2[0], 1e9]].forEach(([w, i, o]) => { w.node.visible = shown; pop(w, t > o ? 0 : t, i, .02); w.node.scale.y = Math.max(.001, 1 - leave); }); [[n5, at('five', 6) - .05, sit], [n21, at('twentyone', 4) - .05, 1e9]].forEach(([w, i, o]) => { w.node.visible = shown; pop(w, t > o ? 0 : t, i, .06, 2.4, .38); w.node.scale.y = Math.max(.001, 1 - leave); }); r2.node.visible = shown; pop(r2, t, L.rest.at + .15, .012); r2.node.scale.y = Math.max(.001, 1 - leave);
    // the logo rises where they stood
    const up2 = E.io5(span(t, tilt, tilt + 1.2)), g3 = spring(t - fillB, 1.5, .55); logo.visible = t > fillB; logo.position.set(GX, mix(.4 - 1.3 * (1 - clamp(g3)), LY, up2), 0); logo.rotation.x = -PI / 2 * (1 - up2); logo.scale.setScalar(mix(1, .92, up2)); bub.scale.set(clamp(g3, .001, 1.08), clamp(g3, .001, 1.08), 1); lb.forEach((b, i) => { const h = i ? b2 : b1, k = span(t, h - .24, h); b.visible = k > 0; b.position.z = .3 + 16 * (1 - k * k) + .1 * Math.abs(knock(t - h, 5, 8)); });
    const nm = at('end', 0); nameW.node.visible = t > nm - .1; nameW.glyphs.forEach((g, i) => { const k = spring(t - nm - i * .035, 1.9, .5); g.m.position.y = nameW.y0 - 3 * (1 - k) * 0; g.m.scale.set(1, Math.max(k, .001), 1); g.m.rotation.x = -1.2 * (1 - clamp(k)); }); tag.node.visible = t > at('end', 2) - .1; tag.glyphs.forEach((g, i) => { const k = spring(t - at('end', 2) - i * .022, 2, .5); g.m.scale.set(1, Math.max(k, .001), 1); g.m.rotation.x = -1.2 * (1 - clamp(k)); });
    const c = drift(t, camE(t), t > tilt + 1 ? .7 : 1); jolt(c, shake(t, [s1, bang, s2, s3], .75)); jolt(c, shake(t, [b1, b2], 1)); S.at.set(t < end('page') + .2 ? 0 : t < f0 ? 25 : GX, 0, 0);
    const jk = E.io(span(t, tE - .02, tE + .75)); film.after = () => { card2.node.visible = t < s1 + 1.2 || t < pg + .4; if (jk < 1) { inLens(card2.node, rig.eye, 0, 0, 3.02, [0, 0, 0]); const p0 = card2.node.position.clone(), q0 = card2.node.quaternion.clone(); card2.node.position.lerpVectors(p0, V(CX, .1, 3), jk); card2.node.position.y += 1.6 * Math.sin(jk * PI); card2.node.quaternion.slerpQuaternions(q0, new THREE.Quaternion().setFromEuler(new THREE.Euler(-PI / 2, 0, 0)), jk); } else { card2.node.position.set(CX, .1, 3); card2.node.rotation.set(-PI / 2, 0, 0); } card2.node.scale.setScalar(mix(1, 2.35, jk)); if (t > pg) card2.node.position.x -= 14 * E.in2(span(t, pg, pg + .5)); };
    return { scene: e5, cam: c, look: { bloom: nk ? .5 : .2, vignette: nk ? .26 : .1, threshold: nk ? .8 : 1.15 } };
  };
  /** inverse of E.io, so that people stand up exactly when the bar reaches them */
  const inv = (y) => { let lo = 0, hi = 1; for (let i = 0; i < 18; i++) { const m = (lo + hi) / 2; if (E.io(m) < y) lo = m; else hi = m; } return (lo + hi) / 2; };

  const film = {
    after: null, marks: { h1, h2, freeze, stop, form, away, drain, tC, up, full, shut, open, tD, dockH, hitL, aH1, aH2, lift, tE, s1, s2, s3, bang, flipT, cutT, pg, fly, popT, f0, sweep1, sweep2, sit, g0, fillB, b1, b2, tilt, scamW, lanW, enterB, dive, duration: TL.duration },
    draw(t) { film.after = null; return t < tC ? drawA(t) : t < tD ? drawC(t) : t < tE ? drawD(t) : drawE(t); },
  };
  return film;
}
