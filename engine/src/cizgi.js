// cizgi.js — "çizgi yumurta": the egg head of toon.js on a line-drawn body.
// Between the two styles of the project:
//   yumurta  big white egg head, deadpan lidded eyes, plum ink, soft cel shade  -> kept as is (same face code)
//   çizgi    stick body, bending knees and elbows, hand-drawn boiling line        -> limbs, joints, walk
//   between  a slim coloured capsule torso (a third of the egg style's pill), short sleeves, and a hand-made line
//            that "boils" ten times a second.
// Design space: origin = the ground point between the feet, y up is negative, 1 unit = 1 px of a 1080 x 1920 frame
// at scale 1. An adult is about 3.3 heads (≈ 760 units) tall.
import { headPath, face, hairFront, hat, shaded, under, ink, variation, mitten, shade, PROPS, PLUM } from './toon.js';

const D2R = Math.PI / 180;
const LIMB = 12, OUTL = 7;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

// ---- the boiling line: a small seeded wobble that changes 10 times a second (on "twos" of a 20 fps drawing)
let BOIL = 0;
export function boilAt(t) { BOIL = Math.floor(t * 10); }
function jit(seed, amp = 1.3) {
  const s = Math.sin(seed * 127.1 + BOIL * 311.7) * 43758.5453; const r = s - Math.floor(s);
  const u = Math.sin(seed * 269.5 + BOIL * 183.3) * 43758.5453; const q = u - Math.floor(u);
  return [(r - .5) * 2 * amp, (q - .5) * 2 * amp];
}
const V = a => [Math.sin(a * D2R), Math.cos(a * D2R)];          // angle from straight down
const add = (p, v, k = 1) => [p[0] + v[0] * k, p[1] + v[1] * k];
const rot = (v, a) => { const c = Math.cos(a * D2R), s = Math.sin(a * D2R); return [v[0] * c - v[1] * s, v[0] * s + v[1] * c]; };

function stroke(g, pts, w, col = PLUM, seed = 1) {
  const P = pts.map((p, i) => add(p, jit(seed + i * 3.7)));
  g.strokeStyle = col; g.lineWidth = w; g.lineCap = 'round'; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(...P[0]);
  if (P.length === 3) {                                          // through the joint, slightly rounded
    const m1 = [(P[0][0] + P[1][0]) / 2, (P[0][1] + P[1][1]) / 2], m2 = [(P[1][0] + P[2][0]) / 2, (P[1][1] + P[2][1]) / 2];
    g.lineTo(...m1); g.quadraticCurveTo(P[1][0], P[1][1], m2[0], m2[1]); g.lineTo(...P[2]);
  } else for (let i = 1; i < P.length; i++) g.lineTo(...P[i]);
  g.stroke();
}

// ---- default proportions; a look may override any of them
const BASE = { headW: 232, headH: 216, torso: 236, thigh: 150, shin: 148, upper: 112, fore: 106, bodyW: 64, cloth: '#5b7bd6' };
export const FAMILY = {
  baba:     { cloth: '#4f7bd0', tie: '#e0503a', collar: '#f5f1ea', glasses: true, mustache: '#3b2a24', hairStyle: 'sides', hairColor: '#4b3a33', headW: 244, headH: 222, bodyW: 74 },
  anne:     { cloth: '#d2456a', dress: '#d2456a', hairStyle: 'bob', hairColor: '#7a3a1d', earrings: true, headW: 228, headH: 214, bodyW: 60 },
  kiz:      { cloth: '#8e5bd8', skirt: '#2f9d8c', hairStyle: 'bob', pony: true, hairColor: '#2e2a33', headW: 218, headH: 206, bodyW: 54, torso: 214, thigh: 138, shin: 136, upper: 104, fore: 98 },
  ogul:     { cloth: '#2f9d5c', stripe: '#f4f4f4', hairStyle: 'spiky', hairColor: '#6a3d1d', headW: 222, headH: 208, bodyW: 58, torso: 220, thigh: 142, shin: 140, upper: 106, fore: 100 },
  bebek:    { cloth: '#f2c94c', bib: '#ffffff', curl: '#6a3d1d', headW: 186, headH: 172, bodyW: 62, torso: 96, thigh: 54, shin: 52, upper: 52, fore: 48 },
  babaanne: { cloth: '#7d5a9e', dress: '#7d5a9e', shawl: '#c9a36a', hairStyle: 'bob', bun: true, hairColor: '#c8c4cf', glasses: true, headW: 230, headH: 214, bodyW: 62, torso: 220, stoop: 7 },
  dede:     { cloth: '#7a6a58', vest: '#4a4a52', hat: 'kasket', hatColor: '#6c6f7a', mustache: '#e8e6ee', hair: '#d8d4de', headW: 240, headH: 220, bodyW: 70, torso: 228, stoop: 5 },
};

// p: { look, lookY, gazeX, gazeY, expr, mouth, blink, lid, brow, lean, tilt, bob, aLa, aLb, aRa, aRb, lLa, lLb, lRa, lRb,
//      walk (phase, 1 = one full step cycle), walkAmp (0..1), propL, propR, laughMarks, sweat, lit, wave }
// arm angles: a = upper arm from straight down (+ = away from the body), b = elbow bend (+ = forearm swings up/in)
// leg angles: a = thigh from straight down (+ = outward), b = knee bend (+ = shin goes back)
export function drawCizgi(g, look, p = {}, seed = 1) {
  const L = { ...BASE, ...look }, lit = p.lit ?? -1, turn = clamp(p.look || 0, -1, 1), dir = turn < -.15 ? -1 : turn > .15 ? 1 : 0;
  const hw = L.headW, hh = L.headH, bw = L.bodyW;
  // walking: a sine cycle on top of the keyed pose
  const ph = (p.walk || 0) * Math.PI * 2, wa = p.walkAmp || 0;
  const sw = Math.sin(ph) * 24 * wa, lift = Math.max(0, Math.cos(ph)) * 26 * wa, lift2 = Math.max(0, -Math.cos(ph)) * 26 * wa;
  const wd = dir || 1, swing = [sw * wd, -sw * wd];                // screen-space swing of the left / right leg
  const legA = [p.lLa ?? 6, p.lRa ?? 6], legB = [(p.lLb ?? 0) + lift, (p.lRb ?? 0) + lift2];
  const lean = (p.lean || 0) + (L.stoop || 0) * (dir || 1) + wa * 4 * (dir || 0);
  // skeleton, hip at the origin for now
  const hip = [0, 0], hipW = bw * .26;
  const legs = [-1, 1].map((s, i) => {
    const top = [s * hipW, 0], th = s * legA[i] + swing[i];        // a thigh angle is "outward" on its own side
    const knee = add(top, V(th), L.thigh);
    const kb = (dir ? -dir : s) * legB[i];                          // the knee bends toward his back (or outward, facing us)
    const foot = add(knee, V(th + kb), L.shin);
    return { top, knee, foot, s };
  });
  const groundY = Math.max(...legs.map(l => l.foot[1]));
  const bob = (p.bob || 0) - Math.abs(Math.sin(ph)) * 7 * wa;
  const O = [0, -groundY - bob];                                   // shift: lowest foot on the ground
  const T = q => [q[0] + O[0], q[1] + O[1]];
  const up = rot([0, -L.torso], lean), neck = add(hip, up);
  const side = rot([1, 0], lean);
  const sh = s => add(add(neck, side, s * bw * .38), rot([0, 1], lean), 30);
  // soft shadow
  g.save(); g.fillStyle = 'rgba(42,26,44,.18)'; g.beginPath(); g.ellipse(0, 4, 70 + bw * .6, 14, 0, 0, 6.29); g.fill(); g.restore();
  // arms (computed first: the far one is drawn behind the body)
  const armP = s => {
    const k = s < 0 ? 'L' : 'R', a = p['a' + k + 'a'] ?? 10, b = p['a' + k + 'b'] ?? 8;
    const asw = -swing[s < 0 ? 0 : 1] * .9;                          // arms swing against the leg on their side
    const sp = sh(s), el = add(sp, V(s * a + asw), L.upper), hd = add(el, V(s * (a + b) + asw * 1.2), L.fore);
    return { s, sp, el, hd, k };
  };
  const arms = [armP(-1), armP(1)];
  const far = dir ? arms.find(a => a.s === -dir) : null;
  const drawArm = A => {
    stroke(g, [T(A.sp), T(A.el), T(A.hd)], LIMB, PLUM, seed * 10 + A.s * 5);
    const sl = add(A.sp, [(A.el[0] - A.sp[0]) * .45, (A.el[1] - A.sp[1]) * .45]);      // a short sleeve in the shirt colour
    stroke(g, [T(A.sp), T(sl)], 30, PLUM, seed * 10 + A.s * 5); stroke(g, [T(A.sp), T(sl)], 30 - OUTL * 2 + 2, L.cloth, seed * 10 + A.s * 5);
    const prop = A.s < 0 ? p.propL : p.propR;
    const H = T(A.hd);
    if (prop === 'phone') phone(g, H[0], H[1], A.s, p.phoneText);
    else if (prop && PROPS[prop]) PROPS[prop](g, H[0], H[1], A.s, p);
    g.save(); g.translate(...H); g.scale(.82, .82); mitten(g, 0, 0, A.s); g.restore();
  };
  // legs
  for (const l of legs) {
    stroke(g, [T(l.top), T(l.knee), T(l.foot)], LIMB + 1, PLUM, seed * 7 + l.s);
    const f = T(l.foot), fd = dir || l.s * .5;
    g.fillStyle = PLUM; g.beginPath(); g.ellipse(f[0] + fd * 14, f[1] - 6, 25, 11, 0, 0, 6.29); g.fill();
  }
  if (far) drawArm(far);
  // skirt / dress under the torso line
  if (L.dress || L.skirt) {
    const col = L.dress || L.skirt, top = add(hip, up, L.dress ? .55 : .1), wT = L.dress ? bw * .5 : bw * .55, wB = L.dress ? bw * 1.55 : bw * 1.2, len = L.dress ? 190 : 92;
    const d = rot([0, 1], lean * .4), sd = rot([1, 0], lean * .4);
    const A = T(add(top, sd, -wT)), B = T(add(top, sd, wT)), C = T(add(add(top, d, len), sd, wB)), D = T(add(add(top, d, len), sd, -wB));
    const jj = (q, k) => add(q, jit(seed * 31 + k, 1.2));
    const pth = () => { g.beginPath(); g.moveTo(...jj(A, 1)); g.lineTo(...jj(B, 2)); g.quadraticCurveTo(...jj([(B[0] + C[0]) / 2 + 8, (B[1] + C[1]) / 2], 3), ...jj(C, 4));
      g.quadraticCurveTo(...jj([(C[0] + D[0]) / 2, C[1] + 14], 5), ...jj(D, 6)); g.quadraticCurveTo(...jj([(D[0] + A[0]) / 2 - 8, (D[1] + A[1]) / 2], 7), ...jj(A, 1)); g.closePath(); };
    shaded(g, pth, { cx: (A[0] + C[0]) / 2, cy: (A[1] + C[1]) / 2, w: wB * 2.1, h: len }, col, shade(col, .72), { lit, blur: 14, push: .18, lift: .1 });
    g.lineWidth = OUTL; g.strokeStyle = PLUM; g.lineJoin = 'round'; pth(); g.stroke();
  }
  // torso: a slim capsule along the spine
  const t0 = T(add(hip, up, .02)), t1 = T(add(hip, up, .9));
  stroke(g, [t0, t1], bw + OUTL * 2, PLUM, seed * 3);
  stroke(g, [t0, t1], bw, L.cloth, seed * 3);
  const sdx = rot([1, 0], lean);
  g.save(); g.globalAlpha = .55; stroke(g, [add(t0, sdx, -lit * bw * .28), add(t1, sdx, -lit * bw * .28)], bw * .3, shade(L.cloth, .78), seed * 3); g.restore();
  g.save(); g.globalAlpha = .5; stroke(g, [add(t0, sdx, lit * bw * .22), add(t1, sdx, lit * bw * .22)], bw * .18, shade(L.cloth, 1.2), seed * 3); g.restore();
  const along = k => T(add(hip, up, k));
  if (L.stripe) { for (const k of [.35, .5, .65]) { const c = along(k); stroke(g, [add(c, sdx, -bw * .46), add(c, sdx, bw * .46)], 8, L.stripe, seed + k * 10); } }
  if (L.vest) { const a = along(.25), b = along(.85); for (const s of [-1, 1]) stroke(g, [add(a, sdx, s * bw * .3), add(b, sdx, s * bw * .3)], bw * .32, L.vest, seed + s); }
  if (L.collar) { const c = along(.9); g.fillStyle = L.collar; g.strokeStyle = PLUM; g.lineWidth = 4;
    for (const s of [-1, 1]) { g.beginPath(); g.moveTo(...c); g.lineTo(...add(c, sdx, s * bw * .42)); g.lineTo(...add(along(.8), sdx, s * bw * .14)); g.closePath(); g.fill(); g.stroke(); } }
  if (L.tie) { const a = along(.86), b = along(.42); g.fillStyle = L.tie; g.strokeStyle = PLUM; g.lineWidth = 4;
    g.beginPath(); g.moveTo(...add(a, sdx, -8)); g.lineTo(...add(a, sdx, 8)); g.lineTo(...add(b, sdx, 13)); g.lineTo(...add(along(.36), sdx, 0)); g.lineTo(...add(b, sdx, -13)); g.closePath(); g.fill(); g.stroke(); }
  if (L.bib) { const c = along(.62); g.fillStyle = L.bib; g.strokeStyle = PLUM; g.lineWidth = 4; g.beginPath(); g.ellipse(c[0], c[1], bw * .36, bw * .42, lean * D2R, 0, 6.29); g.fill(); g.stroke(); }
  if (L.shawl) { const c = along(.88); g.fillStyle = L.shawl; g.strokeStyle = PLUM; g.lineWidth = 5;
    g.beginPath(); g.moveTo(...add(c, sdx, -bw * .75)); g.quadraticCurveTo(...add(along(.5), sdx, 0), ...add(c, sdx, bw * .75)); g.quadraticCurveTo(...add(along(.98), sdx, 0), ...add(c, sdx, -bw * .75)); g.fill(); g.stroke(); }
  // near arm(s)
  for (const A of arms) if (A !== far) drawArm(A);
  // neck stub + head
  const hc = T(add(neck, rot([0, -1], lean + (p.tilt || 0)), hh * .47 - 4));
  stroke(g, [T(add(neck, up, -.02)), T(add(neck, up, .08))], LIMB, PLUM, seed);
  g.save(); g.translate(...hc); g.rotate((lean + (p.tilt || 0)) * D2R);
  drawHead(g, L, p, lit, turn, seed, ph * wa);
  g.restore();
  return { hands: { L: T(arms[0].hd), R: T(arms[1].hd) }, head: hc, top: hc[1] - hh * .55 };
}

function drawHead(g, L, p, lit, turn, seed, swing = 0) {
  const hw = L.headW, hh = L.headH, asym = turn * .08, hv = L._hv ||= variation(L);
  const hp = () => headPath(g, hw, hh, asym, hv);
  const col = L.hairColor;
  if (L.pony) {                                    // a ponytail behind, swinging the other way to the turn and with each step
    const s = turn > .1 ? -1 : 1, sg = Math.sin(swing) * 8 - turn * 10;
    g.save(); g.translate(s * hw * .42, -hh * .28); g.rotate((s * 28 + sg) * D2R);
    const pt = () => { g.beginPath(); g.moveTo(-18, 0); g.bezierCurveTo(-46, 70, 10, 140, s * 20, 170); g.bezierCurveTo(40, 120, 36, 40, 18, 0); g.closePath(); };
    under(g, pt, lit, .5); shaded(g, pt, { cx: 0, cy: 80, w: 70, h: 170 }, col, shade(col, .68), { lit, blur: 10 }); ink(g, pt);
    g.fillStyle = '#f2c044'; g.strokeStyle = PLUM; g.lineWidth = 4; g.beginPath(); g.ellipse(0, 4, 20, 12, 0, 0, 6.29); g.fill(); g.stroke();
    g.restore();
  } else if (L.hairStyle === 'bob') {              // hair falling behind the head to the jaw (as in toon.js)
    const bk = () => { g.beginPath(); g.moveTo(-hw * .62, hh * .38); g.bezierCurveTo(-hw * .74, -hh * .2, -hw * .5, -hh * .66, 0, -hh * .66); g.bezierCurveTo(hw * .5, -hh * .66, hw * .74, -hh * .2, hw * .62, hh * .38); g.quadraticCurveTo(0, hh * .5, -hw * .62, hh * .38); g.closePath(); };
    if (L.bun) { const bn = () => { g.beginPath(); g.ellipse(0, -hh * .66, hw * .2, hh * .16, 0, 0, 6.29); }; under(g, bn, lit, .5); shaded(g, bn, { cx: 0, cy: -hh * .66, w: hw * .4, h: hh * .32 }, col, shade(col, .75), { lit, blur: 8 }); ink(g, bn); }
    under(g, bk, lit, .8); shaded(g, bk, { cx: 0, cy: 0, w: hw * 1.3, h: hh * 1.1 }, col, shade(col, .68), { lit, blur: 14 }); ink(g, bk);
  }
  if (L.ears) for (const s of [-1, 1]) {           // cat ears
    const e = () => { g.beginPath(); g.moveTo(s * hw * .18, -hh * .4); g.lineTo(s * hw * .44, -hh * .78); g.lineTo(s * hw * .48, -hh * .2); g.closePath(); };
    under(g, e, lit, .4); g.fillStyle = L.fur || '#fff'; e(); g.fill(); ink(g, e);
    g.fillStyle = '#f4a6b8'; g.beginPath(); g.moveTo(s * hw * .26, -hh * .4); g.lineTo(s * hw * .42, -hh * .64); g.lineTo(s * hw * .43, -hh * .32); g.closePath(); g.fill();
  }
  under(g, hp, lit, .8);
  shaded(g, hp, { cx: 0, cy: 0, w: hw, h: hh }, L.fur || '#ffffff', L.shade || '#e6e1f4', { lit, blur: 15, push: .09, lift: .08, grow: 1.02 });
  if (L.hair) {                                    // under a cap: a grey patch at the back of the head
    const sgn = turn < 0 ? 1 : -1; g.save(); hp(); g.clip(); g.fillStyle = L.hair; g.strokeStyle = PLUM; g.lineWidth = 7;
    g.beginPath(); g.ellipse(sgn * hw * .56, -hh * .1, hw * .22, hh * .4, sgn * .12, 0, 6.29); g.fill(); g.stroke(); g.restore();
  }
  // the head outline boils with the rest of the drawing
  g.save(); g.translate(...jit(seed * 13, .9)); ink(g, hp); g.restore();
  if (L.curl) { g.strokeStyle = L.curl; g.lineWidth = 9; g.lineCap = 'round'; g.beginPath(); g.moveTo(0, -hh * .48); g.bezierCurveTo(-30, -hh * .7, 30, -hh * .78, 14, -hh * .6); g.stroke(); }
  if (L.hairStyle) hairFront(g, hw, hh, L, lit, turn);
  if (L.hat) hat(g, L.hat, hw, hh, L, lit);
  L._turn = turn;
  face(g, hw, hh, p, L);
  if (L.whiskers) {
    const fx = turn * hw * .1, my = hh * .14; g.fillStyle = '#e9809a'; g.strokeStyle = PLUM; g.lineWidth = 3;
    g.beginPath(); g.moveTo(fx - 12, my - 8); g.lineTo(fx + 12, my - 8); g.lineTo(fx, my + 4); g.closePath(); g.fill(); g.stroke();
    g.lineWidth = 3.5; for (const s of [-1, 1]) for (const k of [-1, 0, 1]) { g.beginPath(); g.moveTo(fx + s * hw * .16, my + k * 10); g.lineTo(fx + s * hw * .42, my + k * 18 - 4); g.stroke(); }
  }
  if (p.sweat) { g.globalAlpha = Math.min(1, p.sweat); g.fillStyle = '#9fd4ff'; g.strokeStyle = PLUM; g.lineWidth = 5; g.beginPath(); g.moveTo(hw * .44, -hh * .3); g.quadraticCurveTo(hw * .58, -hh * .08, hw * .47, -hh * .04); g.quadraticCurveTo(hw * .35, -hh * .08, hw * .44, -hh * .3); g.fill(); g.stroke(); g.globalAlpha = 1; }
  if (p.laughMarks) { g.strokeStyle = PLUM; g.lineWidth = 6; g.lineCap = 'round'; g.globalAlpha = clamp(p.laughMarks, 0, 1);
    for (const s of [-1, 1]) for (let k = 0; k < 3; k++) { const a = (-40 + k * 25) * D2R; g.beginPath(); g.moveTo(s * (hw * .62 + 6), -hh * .1 + Math.sin(a) * 60); g.lineTo(s * (hw * .62 + 36), -hh * .1 + Math.sin(a) * 80); g.stroke(); }
    g.globalAlpha = 1; }
}

function phone(g, x, y, s, text = ['#trend', '']) {
  g.save(); g.translate(x, y); g.rotate(.12 * s); g.strokeStyle = PLUM; g.lineWidth = 6; g.fillStyle = '#2a2a3a';
  g.beginPath(); g.roundRect(-30, -108, 60, 104, 10); g.fill(); g.stroke();
  g.fillStyle = '#7fd0ff'; g.beginPath(); g.roundRect(-22, -99, 44, 84, 5); g.fill();
  g.fillStyle = '#ff4f6d'; g.beginPath(); g.moveTo(-6, -72); g.lineTo(10, -62); g.lineTo(-6, -52); g.closePath(); g.fill();
  g.fillStyle = '#fff'; g.font = '700 12px "Patrick Hand", sans-serif'; g.textAlign = 'center'; (Array.isArray(text) ? text : [text]).forEach((l, i) => g.fillText(l, 0, -32 + i * 14));
  g.restore();
}

// The cat: same egg head with ears and whiskers on a horizontal capsule with four stick legs and a curling tail.
// p: { look, expr, walk, walkAmp, tail (0..1 wag), blink }
export function drawKedi(g, p = {}, seed = 9) {
  const L = { headW: 150, headH: 132, fur: '#ffffff', ears: true, whiskers: true, cloth: '#f0a04b' };
  const dir = (p.look || 0) < 0 ? -1 : 1, ph = (p.walk || 0) * Math.PI * 2, wa = p.walkAmp || 0;
  const bodyY = -96, len = 150;
  g.save(); g.fillStyle = 'rgba(42,26,44,.18)'; g.beginPath(); g.ellipse(0, 4, 110, 12, 0, 0, 6.29); g.fill(); g.restore();
  // tail
  const wag = Math.sin((p.tail || 0) * Math.PI * 2) * 22;
  const tb = [-dir * len * .5, bodyY - 6];
  g.strokeStyle = PLUM; g.lineWidth = 26; g.lineCap = 'round'; g.beginPath(); g.moveTo(...tb); g.bezierCurveTo(tb[0] - dir * 60, tb[1] - 10, tb[0] - dir * 40 + wag, tb[1] - 110, tb[0] - dir * 80 + wag, tb[1] - 140); g.stroke();
  g.strokeStyle = L.cloth; g.lineWidth = 13; g.stroke();
  // legs
  for (const [k, x] of [[0, -.38], [1, -.22], [2, .26], [3, .42]]) {
    const sw = Math.sin(ph + (k % 2 ? Math.PI : 0)) * 16 * wa, top = [dir * x * len, bodyY + 10];
    stroke(g, [top, [top[0] + sw, -40], [top[0] + sw * 1.4 + dir * 4, -6]], 11, PLUM, seed + k);
    g.fillStyle = PLUM; g.beginPath(); g.ellipse(top[0] + sw * 1.4 + dir * 10, -6, 15, 8, 0, 0, 6.29); g.fill();
  }
  // body capsule (orange tabby)
  const a = [-len * .52, bodyY], b = [len * .52, bodyY];
  stroke(g, [a, b], 74 + OUTL * 2, PLUM, seed * 3); stroke(g, [a, b], 74, L.cloth, seed * 3);
  g.save(); g.globalAlpha = .6; for (const x of [-.2, 0, .2]) stroke(g, [[x * len, bodyY - 34], [x * len - 10, bodyY - 10]], 9, shade(L.cloth, .72), seed + x * 10); g.restore();
  // head at the front end, a little up
  g.save(); g.translate(dir * len * .55, bodyY - 70 + Math.sin(ph * 2) * 3 * wa);
  drawHead(g, L, { ...p, look: (p.look ?? dir * .5) }, -1, clamp(p.look ?? dir * .5, -1, 1), seed);
  g.restore();
}

// A hand-drawn speech bubble that pops in: k = 0..1 (pop), tail toward (tx, ty).
export function bubble(g, x, y, text, k, tx, ty, { size = 62, maxW = 760, fill = '#fffdf7' } = {}) {
  if (k <= 0) return;
  g.save(); g.font = `${size}px "Patrick Hand", "DejaVu Sans", sans-serif`;
  const words = text.split(' '), lines = []; let cur = '';
  for (const w of words) { const t = cur ? cur + ' ' + w : w; if (g.measureText(t).width > maxW - 80 && cur) { lines.push(cur); cur = w; } else cur = t; }
  lines.push(cur);
  const W = Math.max(...lines.map(l => g.measureText(l).width)) + 84, H = lines.length * size * 1.08 + 56;
  const pop = k < 1 ? 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2 : 1;
  g.translate(x, y); g.scale(pop, pop);
  const shp = () => { g.beginPath(); g.roundRect(-W / 2, -H / 2, W, H, 46); };
  const tail = () => { const bx = (tx - x) * .35, by = H / 2 - 4; g.beginPath(); g.moveTo(bx - 26, by - 10); g.lineTo((tx - x) / pop * .62, (ty - y) / pop * .62); g.lineTo(bx + 26, by - 10); g.closePath(); };
  g.fillStyle = PLUM; g.save(); g.translate(5, 9); shp(); g.fill(); tail(); g.fill(); g.restore();
  g.fillStyle = fill; shp(); g.fill(); tail(); g.fill();
  g.strokeStyle = PLUM; g.lineWidth = 7; g.lineJoin = 'round'; g.save(); g.translate(...jit(77, 1.2)); shp(); g.stroke(); g.restore(); tail(); g.stroke();
  g.fillStyle = fill; g.beginPath(); g.roundRect(-W / 2 + 6, -H / 2 + 6, W - 12, H - 12, 40); g.fill();
  g.fillStyle = PLUM; g.textAlign = 'center'; g.textBaseline = 'middle';
  lines.forEach((l, i) => g.fillText(l, 0, (i - (lines.length - 1) / 2) * size * 1.08 + 2));
  g.restore();
}
