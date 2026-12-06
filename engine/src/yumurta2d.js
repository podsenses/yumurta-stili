// yumurta2d.js — "Gündem Ailesi" yumurta görünümü, eklemli iskelet üstünde (Canvas 2D, three.js gerekmez).
// İskelet, IK, nefes ve duygular iskelet.js / hareket.js / duygu.js'den gelir (aynı poz sayıları); yalnız çizim farklı:
//   baş   beyaz yumurta (üstü hafif sivri, çenesi dolgun), uzak kenarda lavanta gölge, mor kontur (altta ve gölge yanında kalın)
//   göz   kapak çizgisinden sarkan koyu yarım disk (toon.js'deki "deadpan" bakış), kaşlar fırça darbesi
//   gövde kumaş renginde hap, yumuşak hücre gölgesi; kollar ve bacaklar kontur kalınlığında mor çubuk, eldiven eller
// Ölçüler toon.js'den (STIL_KITABI §5) alındı; iskeletin birimlerine göre küçültüldü.
//   import { drawYumurta } from '/engine/src/yumurta2d.js';
//   const J = drawYumurta(g, poz, { t, look: { cloth: '#5b6478', hairStyle: 'sides', hairColor: '#3a2a26' } });
import { solve, DEFAULT } from './iskelet.js';
import { nefesUygula } from './hareket.js';
import { duyguUygula } from './duygu.js';

export const PLUM = '#2a1a2c';
const THIN = 6.5, HEAVY = 9, LIMB = 15;
const lerp = (a, b, x) => a + (b - a) * x;
const R = Math.PI / 180, clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const dir = a => [Math.sin(a * R), -Math.cos(a * R)];

export function shade(hex, k) {
  const n = parseInt(hex.slice(1), 16), c = [n >> 16, (n >> 8) & 255, n & 255].map(v => clamp(Math.round(v * k), 0, 255));
  return '#' + c.map(v => v.toString(16).padStart(2, '0')).join('');
}
export function under(g, path, lit = -1, k = 1) {
  g.save(); g.translate(-lit * HEAVY * .55 * k, HEAVY * .83 * k);
  g.fillStyle = PLUM; g.strokeStyle = PLUM; g.lineWidth = THIN; g.lineJoin = 'round'; path(); g.fill(); g.stroke(); g.restore();
}
export function ink(g, path, w = THIN) { g.strokeStyle = PLUM; g.lineWidth = w; g.lineJoin = 'round'; path(); g.stroke(); }
// yumuşak hücre gölgesi: şekli gölge rengiyle doldur, ışık yanına kaydırılmış bulanık bir elipsle aydınlat
export function shaded(g, path, b, base, dark, { lit = -1, blur = 14, push = .1, lift = .07, grow = 1 } = {}) {
  path(); g.save(); g.clip();
  g.fillStyle = dark; g.fill();
  g.filter = `blur(${blur}px)`; g.fillStyle = base;
  g.beginPath(); g.ellipse(b.cx + lit * b.w * push, b.cy - b.h * lift, b.w * .5 * grow, b.h * .5 * grow, 0, 0, 6.29); g.fill();
  g.filter = 'none'; g.restore();
}
// yumurta baş: süperelips, tepe hafif sivri (n<2), çene dolgun (n>2), yüzün döndüğü yana şişkin
export function headPath(g, w, h, asym = 0, v = {}) {
  const a = w / 2, b = h / 2, egg = v.egg ?? -.11, nT = v.nT ?? 1.75, nB = v.nB ?? 2.3, N = 64, P = [];
  for (let i = 0; i < N; i++) {
    const t = i / N * Math.PI * 2, c = Math.cos(t), sn = Math.sin(t), n = sn < 0 ? nT : nB;
    let X = Math.sign(c) * Math.abs(c) ** (2 / n); const Y = Math.sign(sn) * Math.abs(sn) ** (2 / n);
    X *= (1 + egg * Y) * (1 + asym * X * (.55 + .45 * Y));
    P.push([a * X, b * Y]);
  }
  g.beginPath();
  for (let i = 0; i <= N; i++) { const p = P[i % N], q = P[(i + 1) % N], m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; i ? g.quadraticCurveTo(p[0], p[1], m[0], m[1]) : g.moveTo(m[0], m[1]); }
  g.closePath();
}

// yüz: duygu.js'nin yüz sayılarından (göz, kaş, gülüş, bakış, yanak) yumurta yüzüne. Ağız hep kapalı (iç ses).
function face(g, w, h, P, L) {
  const turn = clamp(P.yuzYon || 0, -1, 1), tv = clamp(P.bakisY * .5, -1, 1);
  const fx = turn * w * .1, fy = tv * h * .045;
  const gx = clamp(P.bakisX + turn, -1, 1) * w * .014, gy = clamp(P.bakisY, -1, 1) * w * .014;
  const lw = w * .038, ey = fy - h * .045;
  const acik = clamp(P.goz, 0, 1), shut = acik < .2, mutluG = P.gozMutlu || 0;
  const yuvarlak = P.kas > .5 && P.kasY > .6;                       // şaşkın/korkmuş: kapaksız yuvarlak gözler
  const lid = clamp(.3 + (1 - acik) * .55 + Math.max(0, -P.kasAci) * .08 - Math.max(0, P.kasY) * .12, 0, .95);
  const lt = -P.kasAci * .2;                                          // kızgın: kapak iç ucu aşağı, üzgün: yukarı
  g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = PLUM; g.fillStyle = PLUM;
  if (P.yanak > .02) { g.fillStyle = `rgba(232,110,120,${.35 * P.yanak})`; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(fx + s * w * .25, fy + h * .1, w * .07, w * .04, 0, 0, 6.29); g.fill(); } g.fillStyle = PLUM; }
  for (const s of [-1, 1]) {
    const far = Math.max(0, s * turn), q = 1 - .2 * far, x = fx + s * w * (.14 - .02 * far);
    // kaş
    const bt = -P.kasAci * .38, bc = .5 + Math.max(0, P.gulus) * .4;
    const by = fy + h * (-.27 - .08 * P.kasY * (P.kas || .5)), bl = w * .09 * q;
    const xi = x - s * bl, xo = x + s * bl, yi = by + bt * bl * 1.1, yo = by - bt * bl * .5;
    const cxm = (xi + xo) / 2, cym = (yi + yo) / 2 - w * .024 * bc;
    const Q = t => [(1 - t) * (1 - t) * xi + 2 * t * (1 - t) * cxm + t * t * xo, (1 - t) * (1 - t) * yi + 2 * t * (1 - t) * cym + t * t * yo];
    g.lineWidth = lw * .75; g.beginPath(); g.moveTo(xi, yi); g.quadraticCurveTo(cxm, cym, xo, yo); g.stroke();
    g.lineWidth = lw * 1.3; g.beginPath(); for (let k = 0; k <= 6; k++) { const p = Q(.12 + k * .11); k ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]); } g.stroke();
    // göz
    if (mutluG > .5) {
      g.lineWidth = lw; g.beginPath(); g.moveTo(x - w * .062 * q, ey + w * .014); g.quadraticCurveTo(x, ey - w * .07, x + w * .062 * q, ey + w * .014); g.stroke();
    } else if (yuvarlak && !shut) {
      const r = w * .1 * (1 - .1 * far), xr = fx + s * r * .98 + turn * w * .01;
      g.fillStyle = '#ffffff'; g.lineWidth = lw * .8; g.beginPath(); g.arc(xr, ey, r, 0, 6.29); g.fill(); g.stroke();
      g.fillStyle = PLUM; g.beginPath(); g.arc(xr + gx * 1.8, ey + gy * 1.8, w * .03, 0, 6.29); g.fill();
    } else {
      const hl = w * .086 * q, rx = w * .066 * q, ry = w * (.125 - .1 * lid);
      g.save(); g.translate(x, ey - w * .03); g.rotate(-s * lt);
      if (shut) { g.lineWidth = lw; g.beginPath(); g.moveTo(-hl, w * .03); g.quadraticCurveTo(0, w * .055, hl, w * .03); g.stroke(); }
      else {
        g.save(); g.beginPath(); g.rect(-rx * 3, 0, rx * 6, ry * 3); g.clip();
        g.beginPath(); g.ellipse(gx * q * 1.4, gy * .5, rx, ry, 0, 0, 6.29); g.fill(); g.restore();
        g.lineWidth = lw; g.beginPath(); g.moveTo(-hl, 0); g.lineTo(hl, 0); g.stroke();
      }
      g.restore();
    }
  }
  // ağız: kapalı, tek eğri. gülüş + gülümser, − somurtur
  const mx = fx + turn * w * .03, my = fy + h * .2, sm = clamp(P.gulus, -1.2, 1), mw = w * (.06 + .02 * Math.abs(sm));
  g.lineWidth = lw * .95; g.beginPath();
  g.moveTo(mx - mw, my - sm * w * .012); g.quadraticCurveTo(mx, my + sm * w * .06, mx + mw, my - sm * w * .012); g.stroke();
  if (L.mustache) {
    const y = my - h * .085; g.fillStyle = L.hairColor || '#2e2026'; g.lineWidth = lw * .5;
    for (const s of [-1, 1]) {
      g.beginPath(); g.moveTo(mx, y - w * .014);
      g.bezierCurveTo(mx + s * w * .06, y - w * .05, mx + s * w * .12, y - w * .02, mx + s * w * .14, y - w * .03);
      g.bezierCurveTo(mx + s * w * .13, y + w * .03, mx + s * w * .06, y + w * .036, mx, y + w * .016); g.closePath(); g.fill(); g.stroke();
    }
  }
}
function hairFront(g, w, h, L, lit) {
  const col = L.hairColor || '#3a2a26'; let shp;
  if (L.hairStyle === 'sides') shp = () => { g.beginPath(); for (const s of [-1, 1]) { g.moveTo(s * w * .5, h * .06); g.bezierCurveTo(s * w * .58, -h * .12, s * w * .54, -h * .3, s * w * .38, -h * .38); g.quadraticCurveTo(s * w * .42, -h * .14, s * w * .36, h * .04); g.closePath(); } };
  else if (L.hairStyle === 'tuft') shp = () => { g.beginPath(); g.moveTo(-w * .2, -h * .44); g.quadraticCurveTo(-w * .1, -h * .66, w * .04, -h * .58); g.quadraticCurveTo(w * .1, -h * .7, w * .22, -h * .6); g.quadraticCurveTo(w * .12, -h * .5, w * .2, -h * .44); g.quadraticCurveTo(0, -h * .5, -w * .2, -h * .44); g.closePath(); };
  if (!shp) return;
  under(g, shp, lit, .4);
  shaded(g, shp, { cx: 0, cy: -h * .3, w: w * 1.1, h: h * .6 }, col, shade(col, .66), { lit, blur: 10, push: .12, lift: .1 });
  ink(g, shp);
}
function mitten(g, x, y, s) { g.fillStyle = PLUM; g.beginPath(); g.arc(x, y, 18, 0, 6.29); g.fill(); g.beginPath(); g.arc(x - s * 12, y - 13, 9, 0, 6.29); g.fill(); }

// çizim: g sahne koordinatında (1080×1920). look: { cloth, clothDark, buttons, tie, hairStyle, hairColor, mustache, shade }
// pozda ek: ter (0..1, alında damla). Dönüş: eklemlerin sahnedeki konumları (drawIskelet ile aynı).
export function drawYumurta(g, pose = {}, { t = null, look = {}, lit = -1 } = {}) {
  const P0 = nefesUygula(duyguUygula({ ...DEFAULT, ...pose }), t);
  const s = P0.olcek; let ox = P0.x, oy = P0.y;
  if (P0.yereBas >= .5) { const j = solve(P0).J; oy = P0.y - Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1] + 6, j.ayakUcuSag[1] + 6) * s - 12 * s; }
  const L = look;
  if (P0.elBasa > 0) {                                                       // eller başın iki yanına (baş ellerin arasında)
    const { J: J1, A: A1 } = solve(P0), kt = L.basEgim ?? .4, ab = A1.boyun * kt, hh = L.headH || 220, hw = L.headW || 236, d = dir(ab);
    const c = [ox + (J1.boyun[0] + d[0] * hh * .42) * s, oy + (J1.boyun[1] + d[1] * hh * .42) * s], m = P0.elBasa;
    P0.kolSagIK = Math.max(P0.kolSagIK, m); P0.kolSolIK = Math.max(P0.kolSolIK, m);
    P0.kolSagHX = lerp(P0.kolSagHX, c[0] + hw * .5 * s, m); P0.kolSagHY = lerp(P0.kolSagHY, c[1] + 10 * s, m); P0.kolSagBukum = 1;
    P0.kolSolHX = lerp(P0.kolSolHX, c[0] - hw * .5 * s, m); P0.kolSolHY = lerp(P0.kolSolHY, c[1] + 10 * s, m); P0.kolSolBukum = -1;
  }
  const { J, A, P } = solve(P0, q => [(q[0] - ox) / s, (q[1] - oy) / s]);
  const W = {}; for (const k in J) W[k] = [ox + J[k][0] * s, oy + J[k][1] * s];
  const bw = L.bodyW || 196, cloth = L.cloth || '#5b6478';
  const ga = A.govde, up = dir(ga), side = [-up[1], up[0]];               // gövde ekseni ve ona dik (ekranda sağ)
  const at = (o, u, v) => [o[0] + up[0] * u + side[0] * v, o[1] + up[1] * u + side[1] * v];
  g.save(); g.translate(ox, oy); g.scale(s, s);
  g.lineCap = 'round'; g.lineJoin = 'round';
  // bacaklar (gövdenin arkasında)
  for (const k of ['Sol', 'Sag']) {
    const sg = k === 'Sol' ? -1 : 1, hip = at(J.kalca, 30, sg * 30);
    g.strokeStyle = PLUM; g.lineWidth = LIMB; g.beginPath(); g.moveTo(...hip); g.lineTo(...J['diz' + k]); g.lineTo(...J['bilek' + k]); g.stroke();
    const b = J['bilek' + k], u = J['ayakUcu' + k], m = [(b[0] * .45 + u[0] * .55), (b[1] * .45 + u[1] * .55) - 4];
    g.fillStyle = PLUM; g.beginPath(); g.ellipse(m[0], m[1], 30, 14, Math.atan2(u[1] - b[1], u[0] - b[0]), 0, 6.29); g.fill();
  }
  // gövde: hap
  const len = 230 * (P.govdeBoy ?? 1), tw = bw * .84;
  const bodyPath = () => {
    const p = (u, v) => at(J.kalca, u, v); g.beginPath();
    g.moveTo(...p(len - 30, -tw / 2));
    g.quadraticCurveTo(...p(len + 6, -tw / 2), ...p(len + 6, 0)); g.quadraticCurveTo(...p(len + 6, tw / 2), ...p(len - 30, tw / 2));
    g.bezierCurveTo(...p(len - 140, bw / 2), ...p(40, bw / 2 + 4), ...p(-10, bw / 2 - 12));
    g.quadraticCurveTo(...p(-34, 0), ...p(-10, -bw / 2 + 12));
    g.bezierCurveTo(...p(40, -bw / 2 - 4), ...p(len - 140, -bw / 2), ...p(len - 30, -tw / 2));
    g.closePath();
  };
  const bc = at(J.kalca, len / 2, 0), bb = { cx: bc[0], cy: bc[1], w: bw * 1.02, h: len + 40 };
  under(g, bodyPath, lit, .8);
  shaded(g, bodyPath, bb, cloth, L.clothDark || shade(cloth, .62), { lit, blur: 16, push: .2, lift: .1 });
  g.save(); bodyPath(); g.clip();
  if (L.shirt) { g.fillStyle = L.shirt; g.beginPath(); g.moveTo(...at(J.kalca, len + 10, -tw * .3)); g.lineTo(...at(J.kalca, len - 70, 0)); g.lineTo(...at(J.kalca, len + 10, tw * .3)); g.closePath(); g.fill(); }
  if (L.tie) { g.fillStyle = L.tie; g.strokeStyle = shade(L.tie, .6); g.lineWidth = 3; g.beginPath(); g.moveTo(...at(J.kalca, len - 4, -9)); g.lineTo(...at(J.kalca, len - 4, 9)); g.lineTo(...at(J.kalca, len - 110, 12)); g.lineTo(...at(J.kalca, len - 128, 0)); g.lineTo(...at(J.kalca, len - 110, -12)); g.closePath(); g.fill(); g.stroke(); }
  g.strokeStyle = shade(cloth, .5); g.lineWidth = 5;                         // V yaka
  g.beginPath(); g.moveTo(...at(J.kalca, len + 2, -tw * .34)); g.lineTo(...at(J.kalca, len - 62, 0)); g.lineTo(...at(J.kalca, len + 2, tw * .34)); g.stroke();
  if (L.buttons) { g.fillStyle = L.buttons; g.strokeStyle = shade(L.buttons, .55); g.lineWidth = 3; for (let u = len - 90; u > 30; u -= 46) { const q = at(J.kalca, u, L.tie ? 22 : 2); g.beginPath(); g.arc(q[0], q[1], 7, 0, 6.29); g.fill(); g.stroke(); } }
  if (P.kir > 0) { g.globalAlpha = .3 * P.kir; g.fillStyle = '#5a3a20'; for (let k = 0; k < 6; k++) { const q = at(J.kalca, 20 + (k * 53) % 170, -50 + (k * 37) % 100); g.beginPath(); g.ellipse(q[0], q[1], 18, 11, k, 0, 6.29); g.fill(); } g.globalAlpha = 1; }
  g.restore();
  ink(g, bodyPath);
  // kollar (gövdenin üstünde, başın arkasında)
  const eller = {};
  for (const k of ['Sol', 'Sag']) {
    const sg = k === 'Sol' ? -1 : 1, sh = at(J.omuz, -4, sg * bw * .34), el = J['el' + k], ds = J['dirsek' + k];
    g.strokeStyle = PLUM; g.lineWidth = LIMB; g.beginPath(); g.moveTo(...sh); g.quadraticCurveTo(...ds, ...el); g.stroke();
    eller[k] = el;
  }
  // kafa
    // baş: yumurta kafa çok az eğilir (iskeletin baş/boyun açısının bir kısmı), boyun gövdenin içinde kalır
  const kt = L.basEgim ?? .4, ab = (ga + (A.boyun - ga)) * kt, hw = L.headW || 236, hh = L.headH || 220, hd = dir(ab);
  const hc = [J.boyun[0] + hd[0] * hh * .42, J.boyun[1] + hd[1] * hh * .42];
  g.save(); g.translate(...hc); g.rotate((ab + (A.bas - A.boyun) * kt) * R);   // kt: 1 = iskelet gibi tam eğim
  const asym = clamp(P.yuzYon || 0, -1, 1) * .08, hp = () => headPath(g, hw, hh, asym);
  under(g, hp, lit);
  shaded(g, hp, { cx: 0, cy: 0, w: hw, h: hh }, '#ffffff', L.shade || '#e6e1f4', { lit, blur: 14, push: .09, lift: .08, grow: 1.02 });
  if (L.rim) { g.save(); hp(); g.clip(); const gr = g.createLinearGradient(hw * .5, 0, hw * .1, 0); gr.addColorStop(0, L.rim); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.globalAlpha = .55; g.fillStyle = gr; g.fillRect(-hw, -hh, hw * 2, hh * 2); g.restore(); }
  ink(g, hp);
  hairFront(g, hw, hh, L, lit);
  face(g, hw, hh, P, L);
  if (P.ter > .02) {                                                          // alında ter damlası
    g.globalAlpha = Math.min(1, P.ter); g.fillStyle = '#9fd4ff'; g.strokeStyle = PLUM; g.lineWidth = 5;
    const x0 = hw * .4, y0 = -hh * .3 + (1 - P.ter) * 10;
    g.beginPath(); g.moveTo(x0, y0); g.quadraticCurveTo(x0 + hw * .12, y0 + hh * .22, x0 + hw * .03, y0 + hh * .26); g.quadraticCurveTo(x0 - hw * .09, y0 + hh * .22, x0, y0); g.fill(); g.stroke(); g.globalAlpha = 1;
  }
  g.restore();
  for (const k of ['Sol', 'Sag']) if (!(L.elYok || {})[k]) mitten(g, eller[k][0], eller[k][1], k === 'Sol' ? 1 : -1);
  g.restore();
  W.basAci = A.bas; W.poz = P; W.kolSagAltAci = A.kolSagAlt; W.kolSolAltAci = A.kolSolAlt; W.olcek = s;
  W.basMerkez = [ox + hc[0] * s, oy + hc[1] * s];
  return W;
}
