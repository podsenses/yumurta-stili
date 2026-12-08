// iskelet.js — Ressam stilinde eklemli çöp adam (Canvas 2D).
// İskelet veri olarak tanımlı: her kemiğin bir ebeveyni, uzunluğu ve dinlenme açısı var; poz yalnızca sayılardan oluşur.
// Açılar derece, ekranda saat yönü (+). Her kemiğin mutlak açısı = ebeveynin mutlak açısı + dinlenme + poz değeri (ileri kinematik).
// 0° yukarıyı gösterir; 180° aşağıyı. 'Sol' ve 'sağ' ekrandaki taraftır (adam bize bakıyor). Böylece pozdaki her değer 0 iken adam dik ve kolları yanında durur.
//
//   import { drawIskelet, PARAMS, DEFAULT } from '/engine/src/iskelet.js';
//   const J = drawIskelet(g, { ...DEFAULT, kolSagOmuz: -60 }, { seed: 3 });   // J = eklemlerin ekran konumları (sahne eşyası takmak için)

import { nefesUygula, ik2, wrap, NEFES_PARAMS, NEFES_DEFAULT } from './hareket.js';
import { duyguUygula, YUZ_PARAMS, YUZ_DEFAULT, DUYGU_PARAMS, DUYGU_DEFAULT } from './duygu.js';
export const INK = '#2b2622', PAPER = '#efe7d7';

// kemikler: ad → [ebeveyn, uzunluk, dinlenme açısı, poz anahtarı]. Ebeveynin ucundan başlar (kökler kalçadan).
// 'omuz' kökü: gövdenin ucundan biraz aşağıda (omuz payı), kollar oradan çıkar.
export const BONES = {
  govde:       [null,      230,   0, 'govde'],
  boyun:       ['govde',    34,   0, 'boyun'],
  kolSolUst:   ['omuz',    125, 180, 'kolSolOmuz'],
  kolSolAlt:   ['kolSolUst', 115,  0, 'kolSolDirsek'],
  kolSagUst:   ['omuz',    125, 180, 'kolSagOmuz'],
  kolSagAlt:   ['kolSagUst', 115,  0, 'kolSagDirsek'],
  bacakSolUst: [null,      150, 180, 'bacakSolKalca'],
  bacakSolAlt: ['bacakSolUst', 150, 0, 'bacakSolDiz'],
  ayakSol:     ['bacakSolAlt', 42, 90, 'ayakSol'],
  bacakSagUst: [null,      150, 180, 'bacakSagKalca'],
  bacakSagAlt: ['bacakSagUst', 150, 0, 'bacakSagDiz'],
  ayakSag:     ['bacakSagAlt', 42, -90, 'ayakSag'],
};
const OMUZ_PAYI = 26, BAS_R = 64;

// arayüz ve anahtar kareler için parametre listesi: [anahtar, Türkçe ad, min, max, adım]
export const PARAMS = [
  ['x', 'konum x', 0, 1080, 1], ['y', 'zemin y', 600, 1900, 1], ['olcek', 'ölçek', .3, 2, .01], ['uylukBoy', 'uyluk boyu', .5, 2, .01], ['baldirBoy', 'baldır boyu', .5, 2, .01],
  ['govde', 'gövde eğimi', -60, 60, 1], ['boyun', 'boyun', -45, 45, 1], ['bas', 'baş eğimi', -40, 40, 1], ['yuzYon', 'yüz yönü (− sola, + sağa)', -1, 1, .01], ...NEFES_PARAMS,
  ['kolSolOmuz', 'sol omuz', -180, 180, 1], ['kolSolDirsek', 'sol dirsek', -160, 160, 1],
  ['kolSagOmuz', 'sağ omuz', -180, 180, 1], ['kolSagDirsek', 'sağ dirsek', -160, 160, 1],
  ['bacakSolKalca', 'sol kalça', -120, 120, 1], ['bacakSolDiz', 'sol diz', -150, 150, 1], ['ayakSol', 'sol ayak', -60, 60, 1],
  ['bacakSagKalca', 'sağ kalça', -120, 120, 1], ['bacakSagDiz', 'sağ diz', -150, 150, 1], ['ayakSag', 'sağ ayak', -60, 60, 1],
  ...DUYGU_PARAMS, ...YUZ_PARAMS,
  ['kolSagIK', 'sağ kol IK (0..1)', 0, 1, .01], ['kolSagHX', 'sağ el hedef x', 0, 1080, 1], ['kolSagHY', 'sağ el hedef y', 0, 1920, 1],
  ['kolSagBukum', 'sağ dirsek yönü (−1/1)', -1, 1, 2], ['kolSagUzanti', 'sağ eldeki araç boyu', 0, 200, 1],
  ['kolSolIK', 'sol kol IK (0..1)', 0, 1, .01], ['kolSolHX', 'sol el hedef x', 0, 1080, 1], ['kolSolHY', 'sol el hedef y', 0, 1920, 1],
  ['kolSolBukum', 'sol dirsek yönü (−1/1)', -1, 1, 2], ['kolSolUzanti', 'sol eldeki araç boyu', 0, 200, 1],
  ['kalinlik', 'çizgi kalınlığı', 4, 24, .5], ['titreme', 'çizgi titremesi', 0, 5, .1], ['yereBas', 'ayağı yere bastır (0/1)', 0, 1, 1],
];
export const DEFAULT = {
  x: 540, y: 1500, olcek: 1, yuzYon: 0, uylukBoy: 1, baldirBoy: 1, govde: 0, boyun: 0, bas: 0,
  kolSolOmuz: 14, kolSolDirsek: -8, kolSagOmuz: -14, kolSagDirsek: 8,
  bacakSolKalca: 10, bacakSolDiz: 0, ayakSol: 0, bacakSagKalca: -10, bacakSagDiz: 0, ayakSag: 0,
  ...YUZ_DEFAULT, ...DUYGU_DEFAULT, kalinlik: 11, titreme: 1.6, yereBas: 1, govdeBoy: 1, ...NEFES_DEFAULT,
  kolSagIK: 0, kolSagHX: 760, kolSagHY: 1000, kolSagBukum: 1, kolSagUzanti: 0,
  kolSolIK: 0, kolSolHX: 320, kolSolHY: 1000, kolSolBukum: -1, kolSolUzanti: 0,
};

const R = Math.PI / 180;
const dir = a => [Math.sin(a * R), -Math.cos(a * R)];          // 0° yukarı, saat yönü +

// ileri kinematik: poz → eklem konumları (kalça orijinde) ve kemiklerin mutlak açıları.
// yerel(p): sahne noktasını kalça-orijinli koordinata çevirir; verilirse kollarda IK karıştırılır (kolSagIK / kolSolIK).
export function solve(p, yerel = null) {
  const P = { ...DEFAULT, ...p }, J = { kalca: [0, 0] }, A = {};
  const tip = { kalca: [0, 0] };
  const order = Object.keys(BONES);
  for (const b of order) {
    const [par, len, rest, key] = BONES[b];
    let start, pa;
    if (par === null) { start = [0, 0]; pa = 0; }
    else if (par === 'omuz') { start = J.omuz; pa = A.govde; }
    else { start = tip[par]; pa = A[par]; }
    const kol = yerel && /^kol(Sol|Sag)Ust$/.exec(b);
    if (kol && P[`kol${kol[1]}IK`] > 0) {                   // IK: hedefe göre omuz ve dirsek açısı, FK değeriyle karıştırılır
      const k = kol[1], m = P[`kol${k}IK`], l2 = BONES[`kol${k}Alt`][1] + (P[`kol${k}Uzanti`] || 0);
      const r = ik2(start, yerel([P[`kol${k}HX`], P[`kol${k}HY`]]), len, l2, P[`kol${k}Bukum`] >= 0 ? 1 : -1);
      const om = wrap(r.ust - pa - rest), di = wrap(r.alt - r.ust);
      P[`kol${k}Omuz`] += wrap(om - P[`kol${k}Omuz`]) * m; P[`kol${k}Dirsek`] += wrap(di - P[`kol${k}Dirsek`]) * m;
    }
    A[b] = pa + rest + (P[key] || 0);
    const L = len * (b === 'govde' ? P.govdeBoy ?? 1 : /^bacak(Sol|Sag)Ust$/.test(b) ? P.uylukBoy ?? 1 : /^bacak(Sol|Sag)Alt$/.test(b) ? P.baldirBoy ?? 1 : 1);
    const d = dir(A[b]); tip[b] = [start[0] + d[0] * L, start[1] + d[1] * L];
    if (b === 'govde') { const back = dir(A.govde); J.omuz = [tip.govde[0] - back[0] * OMUZ_PAYI, tip.govde[1] - back[1] * OMUZ_PAYI]; }
  }
  Object.assign(J, {
    boyun: tip.govde, basAlt: tip.boyun,
    dirsekSol: tip.kolSolUst, elSol: tip.kolSolAlt, dirsekSag: tip.kolSagUst, elSag: tip.kolSagAlt,
    dizSol: tip.bacakSolUst, bilekSol: tip.bacakSolAlt, ayakUcuSol: tip.ayakSol,
    dizSag: tip.bacakSagUst, bilekSag: tip.bacakSagAlt, ayakUcuSag: tip.ayakSag,
  });
  A.bas = A.boyun + (P.bas || 0);
  const hd = dir(A.boyun); J.bas = [J.basAlt[0] + hd[0] * BAS_R, J.basAlt[1] + hd[1] * BAS_R];
  return { J, A, P };
}

// titreyen kalem: aynı tohumla aynı titreme; tohum saniyede 8 kez değişir (Ressam'daki kaynayan çizgi)
function rng(seed) { let s = (Math.abs(Math.floor(seed)) * 7919 + 13) % 2147483647 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; }
function gauss(r) { return (r() + r() + r()) * 1.15; }
export function inkLine(g, pts, w, amp, r, col = INK) {
  if (pts.length < 2) return;
  const q = [];                                                  // uzun kemiklere ara nokta: çizgi hafif kavis yapar
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1];
    q.push(a); q.push([(a[0] + b[0]) / 2 + gauss(r) * amp * .8, (a[1] + b[1]) / 2 + gauss(r) * amp * .8]);
  }
  q.push(pts[pts.length - 1]);
  const j = q.map(p => [p[0] + gauss(r) * amp, p[1] + gauss(r) * amp]);
  g.strokeStyle = col; g.lineWidth = w; g.lineCap = 'round'; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(...j[0]);
  for (let i = 1; i < j.length - 1; i += 2) g.quadraticCurveTo(...j[i], ...j[i + 1]);
  g.stroke();
}
function inkCircle(g, c, rad, w, amp, r, col = INK) {
  const n = 36, k = [gauss(r), gauss(r), gauss(r)], start = r() * 6.28, pts = [];
  for (let i = 0; i <= n + 2; i++) {                             // biraz fazla dönüp üst üste biner, elle çizilmiş gibi
    const a = start + i / n * Math.PI * 2, rr = rad * (1 + .018 * k[0] * Math.sin(2 * a + k[1]) + .012 * k[2] * Math.sin(3 * a));
    pts.push([c[0] + Math.cos(a) * rr, c[1] + Math.sin(a) * rr]);
  }
  g.strokeStyle = col; g.lineWidth = w; g.lineCap = 'round'; g.lineJoin = 'round';
  g.beginPath(); pts.forEach((p, i) => { const q = [p[0] + gauss(r) * amp * .35, p[1] + gauss(r) * amp * .35]; i ? g.lineTo(...q) : g.moveTo(...q); }); g.stroke();
}

// yüz: nokta gözler, kaşlar, ağız, yanak, üç saç teli (örnek görseldeki duygu). Bütün değerler duygu.js'deki yüz parametreleri.
function face(g, P, w, amp, r) {
  if (P._yuzsuz) {                                               // arkadan: yalnız üç saç teli
    for (const [x0, a] of [[-18, -22], [0, 0], [18, 22]]) { const b = [x0, -BAS_R + 2], d = dir(a); inkLine(g, [b, [b[0] + d[0] * 30, b[1] + d[1] * 30]], w * .5, amp * .4, r); }
    return;
  }
  const yy = P.yuzYon || 0, sx = 1 - .35 * Math.abs(yy);          // yüz yönü: yüz parçaları yana kayar, aralar daralır (yarım profil)
  const gx = P.bakisX * 9 + yy * 24, gy = P.bakisY * 7, open = Math.max(0, Math.min(1, P.goz)), gb = P.gozBoy ?? 1, gm = P.gozMutlu ?? 0;
  if (P.yanak > 0) { g.fillStyle = `rgba(222,120,120,${.32 * P.yanak})`; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(s * 36 * sx + yy * 22, 14, 15 * sx, 9, 0, 0, 6.29); g.fill(); } }
  for (const s of [-1, 1]) {
    const ex = s * 21 * sx + gx, ey = -14 + gy;
    const ry = 9 * gb * open * (1 - gm), rx = 6.5 * (1 + (gb - 1) * .7);
    const kp = Math.max(0, Math.min(.85, P.gozKapak || 0));            // göz kapağı: gözün üstünü keser, çizgisi belirgin (bıkkın / dalgın bakış)
    if (ry > 1.2) {
      g.save(); if (kp > 0) { g.beginPath(); g.rect(ex - rx - 2, ey - ry + 2 * ry * kp, 2 * rx + 4, 2 * ry); g.clip(); }
      g.fillStyle = INK; g.beginPath(); g.ellipse(ex, ey, rx, ry, 0, 0, 6.29); g.fill(); g.restore();
      if (kp > 0) inkLine(g, [[ex - rx - 5, ey - ry + 2 * ry * kp + s * 1.5], [ex + rx + 5, ey - ry + 2 * ry * kp - s * 1.5]], w * .4, amp * .2, r);
    }
    else if (gm < .3) inkLine(g, [[ex - 8, ey], [ex + 8, ey]], w * .45, amp * .3, r);
    if (gm > 0) {                                                // gülen göz: ters U
      g.strokeStyle = INK; g.lineWidth = w * .45 * Math.min(1, gm * 1.5); g.lineCap = 'round';
      g.beginPath(); g.moveTo(ex - 9, ey + 4); g.quadraticCurveTo(ex, ey - 12 * gm, ex + 9, ey + 4); g.stroke();
    }
    if (P.kas > .02) {                                           // kaş: iç uç (burun tarafı) kasAci ile kalkar/iner
      const k = P.kas, by = Math.max(-49, -34 - (gb - 1) * 5 - P.kasY * 11) + gy * .5, ic = [s * 9 * sx + gx, by - P.kasAci * 9], dis = [s * 33 * sx + gx, by + P.kasAci * 4];
      const m = [(ic[0] + dis[0]) / 2, (ic[1] + dis[1]) / 2];
      inkLine(g, [[m[0] + (ic[0] - m[0]) * k, m[1] + (ic[1] - m[1]) * k], [m[0] + (dis[0] - m[0]) * k, m[1] + (dis[1] - m[1]) * k]], w * .45, amp * .3, r);
    }
  }
  const sm = P.gulus, ag = P.agiz || 0, mw = (30 + 6 * Math.abs(sm)) * (1 + .45 * (P.agizGenis || 0)) * (1 - .3 * Math.abs(yy)), my = 18 + gy * .5;
  const kenar = my - sm * 6 * (1 - ag * .5), alt = my + sm * 26;
  g.strokeStyle = INK; g.fillStyle = INK; g.lineWidth = w * .55; g.lineCap = 'round'; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(-mw + gx, kenar); g.quadraticCurveTo(gx, ag > .02 ? my + sm * 10 - ag * 10 : alt, mw + gx, kenar);
  if (ag > .02) { g.quadraticCurveTo(gx, alt + ag * 46, -mw + gx, kenar); g.closePath(); g.fill(); }
  g.stroke();
  if (P._sacsiz) return;
  for (const [x0, a] of [[-18, -22], [0, 0], [18, 22]]) {       // saç telleri (kaş kalkınca biraz dikleşir)
    const b = [x0 + yy * 8, -BAS_R + 2], d = dir(a * (1 + .4 * Math.max(0, P.kasY) * P.kas));
    inkLine(g, [b, [b[0] + d[0] * 30, b[1] + d[1] * 30]], w * .5, amp * .4, r);
  }
}

// eller (P.eller = 1 ise): kolun ucunda küçük el. elSolPoz / elSagPoz: 'tut' (yumruk, nesne tutar), 'isaret' (işaret parmağı), 'acik' (açık el).
// Kol uzamaz; el, ön kolun doğrultusunda durur. Dönüş: işaret parmağının ucu (yerel koordinat).
function el(g, c, aci, poz, w, amp, r, col, dolgu) {
  const d = dir(aci), n = [-d[1], d[0]], R0 = w * 1.25;
  const m = [c[0] + d[0] * R0 * .6, c[1] + d[1] * R0 * .6];
  let uc = m;
  if (poz === 'acik') for (const k of [-1.1, -.4, .3, 1]) { const a = dir(aci + k * 28); inkLine(g, [m, [m[0] + a[0] * R0 * 2.1, m[1] + a[1] * R0 * 2.1]], w * .42, amp * .3, r, col); }
  g.fillStyle = dolgu; g.beginPath(); g.arc(m[0], m[1], R0, 0, 6.29); g.fill();
  g.strokeStyle = col; g.lineWidth = w * .5; g.beginPath(); g.arc(m[0], m[1], R0, 0, 6.29); g.stroke();
  inkLine(g, [[m[0] + n[0] * R0 * .2, m[1] + n[1] * R0 * .2], [m[0] + n[0] * R0 * 1.25 + d[0] * R0 * .3, m[1] + n[1] * R0 * 1.25 + d[1] * R0 * .3]], w * .45, amp * .2, r, col);   // başparmak
  if (poz === 'isaret') { uc = [m[0] + d[0] * R0 * 2.6, m[1] + d[1] * R0 * 2.6]; inkLine(g, [[m[0] + d[0] * R0 * .8, m[1] + d[1] * R0 * .8], uc], w * .5, amp * .2, r, col); }
  return uc;
}

// nesne gövdeli karakterler: gövde + baş tek bir nesne (limon, patates), kol ve bacaklar ince çizgi.
// İskelet ve bütün pozlar aynı; yalnız görünüm değişir. Yeni nesne eklemek için GOVDE'ye bir satır yeter.
const GOVDE = {
  limon: { dolgu: '#f1c232', en: .34, uc: .13, putur: 0, uzuv: .5 },
  patates: { dolgu: '#c79a62', en: .42, uc: 0, putur: .07, uzuv: .5, benek: 1 },
};
function nesneGovde(g, J, A, P, tip, w, amp, r, col, L) {
  const lw = w * tip.uzuv;
  L(['kalca', 'dizSol', 'bilekSol', 'ayakUcuSol'], lw);
  L(['kalca', 'dizSag', 'bilekSag', 'ayakUcuSag'], lw);
  L(['omuz', 'dirsekSol', 'elSol'], lw);
  L(['omuz', 'dirsekSag', 'elSag'], lw);
  const k = J.kalca, top = [J.bas[0] + (J.bas[0] - J.basAlt[0]), J.bas[1] + (J.bas[1] - J.basAlt[1])];
  const ax = [top[0] - k[0], top[1] - k[1]], Lb = Math.hypot(...ax) + 30, u = [ax[0] / (Lb - 30), ax[1] / (Lb - 30)], v = [-u[1], u[0]];
  const c = [k[0] + u[0] * (Lb / 2 - 22), k[1] + u[1] * (Lb / 2 - 22)], hu = Lb / 2, hv = Lb * tip.en;
  const pts = [], n = 64;
  for (let i = 0; i < n; i++) {
    const t = i / n * 6.2832, ct = Math.cos(t), st = Math.sin(t);
    let a = hu * ct * (1 + tip.uc * Math.pow(Math.abs(ct), 14)), b = hv * st * (1 - .1 * ct);  // limon: iki uçta çıkıntı
    const p = 1 + tip.putur * (Math.sin(3 * t + 1.3) * .6 + Math.sin(5 * t + .4) * .4);           // patates: yumrulu
    pts.push([c[0] + (u[0] * a + v[0] * b) * p, c[1] + (u[1] * a + v[1] * b) * p]);
  }
  g.fillStyle = tip.dolgu; g.beginPath(); pts.forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q)); g.closePath(); g.fill();
  inkLine(g, [...pts, pts[0], pts[1]], w * .8, amp * .5, r, col);
  if (tip.benek) for (const [du, dv] of [[-.35, .5], [.1, -.55], [-.6, -.3], [.45, .45]]) {
    const q = [c[0] + u[0] * hu * du + v[0] * hv * dv, c[1] + u[1] * hu * du + v[1] * hv * dv];
    inkLine(g, [[q[0] - 6, q[1]], [q[0] + 6, q[1] + 2]], w * .35, amp * .3, r, col);
  }
  const fc = [c[0] + u[0] * hu * .38, c[1] + u[1] * hu * .38], ang = Math.atan2(u[0], -u[1]);
  g.save(); g.translate(...fc); g.rotate(ang);
  if ((P.arkadan || 0) < .5) face(g, { ...P, _sacsiz: 1 }, w * .9, amp, r);
  g.restore();
}


// organik figür (karakter = 'organik', 2026-12-08 palet testi): aynı iskelet, çizgi yerine kütleler.
// Bacak: sivrilen grafit kütle, gövde: soluk yeşil palto (kambur sırt, eteği kalçanın altında), kol: kenarlı yeşil kol,
// el: eldiven biçimi, baş: yumurta oval + profil burun. Titreme yok (kusurlar bilinçli, gürültü yok).
export const ORG = { kagit: '#e9e5db', grafit: '#343431', yesil: '#78817a', oksit: '#a65d48', grafitA: '#c9c6bd', yesilK: '#6c756f' };
function kutle(g, pts, w0, w1, dolgu, cizgi, lw) {           // pts boyunca w0→w1 genişlikte dolgu, kenar çizgisi
  const n = pts.length, L = [], Rr = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], m = Math.hypot(dx, dy) || 1;
    const u = i / (n - 1), w = (w0 + (w1 - w0) * u) / 2, nx = -dy / m * w, ny = dx / m * w;
    L.push([pts[i][0] + nx, pts[i][1] + ny]); Rr.push([pts[i][0] - nx, pts[i][1] - ny]);
  }
  g.beginPath(); L.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p));
  const e = pts[n - 1], d0 = pts[0];
  g.arc(e[0], e[1], w1 / 2, Math.atan2(L[n - 1][1] - e[1], L[n - 1][0] - e[0]), Math.atan2(Rr[n - 1][1] - e[1], Rr[n - 1][0] - e[0]), true);
  Rr.reverse().forEach(p => g.lineTo(...p));
  g.arc(d0[0], d0[1], w0 / 2, Math.atan2(Rr[n - 1][1] - d0[1], Rr[n - 1][0] - d0[0]), Math.atan2(L[0][1] - d0[1], L[0][0] - d0[0]), true);
  g.closePath(); g.fillStyle = dolgu; g.fill();
  if (lw) { g.strokeStyle = cizgi; g.lineWidth = lw; g.lineJoin = 'round'; g.stroke(); }
}
function egri(a, b, c, n = 10) { const o = []; for (let i = 0; i <= n; i++) { const t = i / n; o.push([(1 - t) * (1 - t) * a[0] + 2 * t * (1 - t) * b[0] + t * t * c[0], (1 - t) * (1 - t) * a[1] + 2 * t * (1 - t) * b[1] + t * t * c[1]]); } return o; }
function organik(g, J, A, P, w) {
  const C = { ...ORG, ...(P.renk || {}) }, lw = w * .5, yy = P.yuzYon || 0, arka = (P.arkadan || 0) >= .5;
  const yon = Math.abs(yy) < .12 ? 0 : Math.sign(yy);
  const bacak = (k, d, b, u, renk) => {
    kutle(g, [J.kalca, J[d]], 58, 46, renk, C.grafit, 0);
    kutle(g, [J[d], J[b]], 46, 34, renk, C.grafit, 0);
    g.fillStyle = C.grafit; g.beginPath();
    const ax = J[u][0] - J[b][0], ay = J[u][1] - J[b][1], m = Math.hypot(ax, ay) || 1;
    g.ellipse((J[b][0] + J[u][0]) / 2 + ax / m * 6, (J[b][1] + J[u][1]) / 2 + ay / m * 2 + 6, m / 2 + 14, 15, Math.atan2(ay, ax), 0, 6.29); g.fill();
  };
  // uzak bacak açık, yakın bacak koyu (yüz yönüne göre)
  const sira = yy > 0 ? [['Sol', '#4a4a45'], ['Sag', C.grafit]] : [['Sag', '#4a4a45'], ['Sol', C.grafit]];
  for (const [k, r] of sira) bacak(k, 'diz' + k, 'bilek' + k, 'ayakUcu' + k, r);
  const kol = (k, renk) => {
    const p = [J.omuz, J['dirsek' + k], J['el' + k]];
    kutle(g, [p[0], p[1]], 46, 40, C.grafit, 0, 0); kutle(g, [p[1], p[2]], 40, 34, C.grafit, 0, 0);
    kutle(g, [p[0], p[1]], 36, 30, renk, 0, 0); kutle(g, [p[1], p[2]], 30, 25, renk, 0, 0);
  };
  const uzakKol = yy > 0 ? 'Sol' : 'Sag', yakinKol = uzakKol === 'Sol' ? 'Sag' : 'Sol';
  kol(uzakKol, C.yesilK);
  // gövde: kalçadan omuza, sırt tarafı kamburlu
  const k = J.kalca, o = J.omuz, ax = o[0] - k[0], ay = o[1] - k[1], m = Math.hypot(ax, ay) || 1, u = [ax / m, ay / m], v = [-u[1], u[0]];
  const sirt = yon === 0 ? 0 : -yon, P2 = (a, b) => [k[0] + u[0] * a + v[0] * b, k[1] + u[1] * a + v[1] * b];
  const yar = 58, kb = 16 * Math.abs(sirt);
  const sag = [P2(-28, yar + 4), P2(m * .5, yar + 8 + (sirt > 0 ? kb : 0)), P2(m + 14, yar - 6)];
  const sol = [P2(-28, -yar - 4), P2(m * .5, -yar - 8 - (sirt < 0 ? kb : 0)), P2(m + 14, -yar + 6)];
  g.beginPath();
  egri(sol[0], sol[1], sol[2]).forEach((q, i) => i ? g.lineTo(...q) : g.moveTo(...q));
  egri(sol[2], P2(m + 34, 0), sag[2]).forEach(q => g.lineTo(...q));
  egri(sag[2], sag[1], sag[0]).forEach(q => g.lineTo(...q));
  egri(sag[0], P2(-36, 0), sol[0]).forEach(q => g.lineTo(...q));
  g.closePath(); g.fillStyle = C.yesil; g.fill(); g.strokeStyle = C.grafit; g.lineWidth = lw; g.lineJoin = 'round'; g.stroke();
  // boyun
  kutle(g, [J.boyun, J.basAlt], 22, 20, C.grafitA, 0, 0);
  // baş: yumurta oval (üstü geniş), profilde burun
  g.save(); g.translate(...J.bas); g.rotate(A.bas * R);
  const rx = 58, ry = 68;
  g.beginPath();
  for (let i = 0; i <= 48; i++) {
    const t = i / 48 * 6.2832, c = Math.cos(t), s2 = Math.sin(t);
    let x = rx * c * (1 - .1 * s2), y = ry * s2 + 4;
    if (!arka && yon && c * yon > .55 && s2 > -.1 && s2 < .5) x += yon * 10 * Math.exp(-Math.pow((s2 - .2) / .12, 2));   // burun
    i ? g.lineTo(x, y) : g.moveTo(x, y);
  }
  g.closePath(); g.fillStyle = C.kagit; g.fill(); g.strokeStyle = C.grafit; g.lineWidth = lw * 1.1; g.stroke();
  if (!arka) { g.save(); g.scale(.82, .82); g.translate(0, 4); face(g, { ...P, _sacsiz: 1, yanak: 0 }, w * 1.05, 0, () => 0); g.restore(); }
  if (!P.bereli) {                                                // saç: başın üstünde ve ensede düz grafit kütle
    g.fillStyle = C.grafit; g.beginPath();
    g.ellipse(-yon * 12, -ry * .62, rx * .92, ry * .42, 0, Math.PI, 0); g.fill();
    if (yon) { g.beginPath(); g.ellipse(-yon * rx * .7, -ry * .3, 16, 30, 0, 0, 6.29); g.fill(); }
    if (arka) { g.beginPath(); g.ellipse(0, -ry * .35, rx * .9, ry * .45, 0, 0, 6.29); g.fill(); }
  }
  g.restore();
  kol(yakinKol, C.yesil);
}

// çizim: g zaten sahne koordinatında (1080×1920). t verilirse nefes eklenir. Dönüş: eklemlerin sahnedeki konumları.
export function drawIskelet(g, pose = {}, { seed = 1, col = INK, t = null } = {}) {
  const P0 = nefesUygula(duyguUygula({ ...DEFAULT, ...pose }), t);
  const s = P0.olcek;
  let ox = P0.x, oy = P0.y;
  if (P0.yereBas >= .5) {                                        // en alttaki ayak kalça y'sine göre değil, zemine (P.y) bassın
    const j = solve(P0).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]);
    oy = P0.y - low * s;
  }
  const { J, A, P } = solve(P0, q => [(q[0] - ox) / s, (q[1] - oy) / s]);
  const w = P.kalinlik, amp = P.titreme, r = rng(seed);
  const W = {}; for (const k in J) W[k] = [ox + J[k][0] * s, oy + J[k][1] * s];
  g.save(); g.translate(ox, oy); g.scale(s, s);
  const L = (pts, ww = w) => inkLine(g, pts.map(k => J[k]), ww, amp, r, col);
  const karakter = P.karakter || globalThis.KARAKTER;
  const tip = GOVDE[karakter];                                   // karakter: 'cizgi' (varsayılan) | 'limon' | 'patates' | 'organik'
  if (karakter === 'organik') organik(g, J, A, P, w);
  else if (!tip) {
    L(['kalca', 'dizSol', 'bilekSol', 'ayakUcuSol']);
    L(['kalca', 'dizSag', 'bilekSag', 'ayakUcuSag']);
    L(['kalca', 'omuz', 'boyun', 'basAlt']);
    L(['omuz', 'dirsekSol', 'elSol']);
    L(['omuz', 'dirsekSag', 'elSag']);
    g.save(); g.translate(...J.bas); g.rotate(A.bas * R);
    inkCircle(g, [0, 0], BAS_R, w, amp, r, col);
    if ((P.arkadan || 0) < .5) face(g, P, w, amp, r);               // arkadan görünüş: yüz yok, yalnız saç telleri
    else face(g, { ...P, goz: 0, gozMutlu: 0, kas: 0, gulus: 0, agiz: 0, yanak: 0, _yuzsuz: 1 }, w, amp, r);
    g.restore();
  } else nesneGovde(g, J, A, P, tip, w, amp, r, col, L);
  if (P.eller) {
    const org = karakter === 'organik';
    const lw = tip ? w * tip.uzuv : (org ? w * 1.25 : w), dolgu = tip ? tip.dolgu : (org ? ORG.grafitA : (P.elDolgu || '#efe7d7'));
    const uS = el(g, J.elSol, A.kolSolAlt, P.elSolPoz || 'tut', lw * 1.3, org ? 0 : amp, r, org ? ORG.grafit : col, dolgu);
    const uR = el(g, J.elSag, A.kolSagAlt, P.elSagPoz || 'tut', lw * 1.3, org ? 0 : amp, r, org ? ORG.grafit : col, dolgu);
    W.parmakSol = [ox + uS[0] * s, oy + uS[1] * s]; W.parmakSag = [ox + uR[0] * s, oy + uR[1] * s];
  }
  g.restore();
  W.basAci = A.bas; W.poz = P; W.kolSagAltAci = A.kolSagAlt; W.kolSolAltAci = A.kolSolAlt; W.olcek = s;
  return W;
}
