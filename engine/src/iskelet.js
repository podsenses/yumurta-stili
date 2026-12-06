// iskelet.js — Ressam stilinde eklemli çöp adam (Canvas 2D).
// İskelet veri olarak tanımlı: her kemiğin bir ebeveyni, uzunluğu ve dinlenme açısı var; poz yalnızca sayılardan oluşur.
// Açılar derece, ekranda saat yönü (+). Her kemiğin mutlak açısı = ebeveynin mutlak açısı + dinlenme + poz değeri (ileri kinematik).
// 0° yukarıyı gösterir; 180° aşağıyı. 'Sol' ve 'sağ' ekrandaki taraftır (adam bize bakıyor). Böylece pozdaki her değer 0 iken adam dik ve kolları yanında durur.
//
//   import { drawIskelet, PARAMS, DEFAULT } from '/engine/src/iskelet.js';
//   const J = drawIskelet(g, { ...DEFAULT, kolSagOmuz: -60 }, { seed: 3 });   // J = eklemlerin ekran konumları (sahne eşyası takmak için)

import { nefesUygula, ik2, wrap, NEFES_PARAMS, NEFES_DEFAULT } from './hareket.js';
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
  ['x', 'konum x', 0, 1080, 1], ['y', 'zemin y', 600, 1900, 1], ['olcek', 'ölçek', .3, 2, .01],
  ['govde', 'gövde eğimi', -60, 60, 1], ['boyun', 'boyun', -45, 45, 1], ['bas', 'baş eğimi', -40, 40, 1], ...NEFES_PARAMS,
  ['kolSolOmuz', 'sol omuz', -180, 180, 1], ['kolSolDirsek', 'sol dirsek', -160, 160, 1],
  ['kolSagOmuz', 'sağ omuz', -180, 180, 1], ['kolSagDirsek', 'sağ dirsek', -160, 160, 1],
  ['bacakSolKalca', 'sol kalça', -120, 120, 1], ['bacakSolDiz', 'sol diz', -150, 150, 1], ['ayakSol', 'sol ayak', -60, 60, 1],
  ['bacakSagKalca', 'sağ kalça', -120, 120, 1], ['bacakSagDiz', 'sağ diz', -150, 150, 1], ['ayakSag', 'sağ ayak', -60, 60, 1],
  ['gulus', 'gülüş', -1, 1, .01], ['goz', 'göz açıklığı', 0, 1, .01], ['bakisX', 'bakış x', -1, 1, .01], ['bakisY', 'bakış y', -1, 1, .01],
  ['kolSagIK', 'sağ kol IK (0..1)', 0, 1, .01], ['kolSagHX', 'sağ el hedef x', 0, 1080, 1], ['kolSagHY', 'sağ el hedef y', 0, 1920, 1],
  ['kolSagBukum', 'sağ dirsek yönü (−1/1)', -1, 1, 2], ['kolSagUzanti', 'sağ eldeki araç boyu', 0, 200, 1],
  ['kolSolIK', 'sol kol IK (0..1)', 0, 1, .01], ['kolSolHX', 'sol el hedef x', 0, 1080, 1], ['kolSolHY', 'sol el hedef y', 0, 1920, 1],
  ['kolSolBukum', 'sol dirsek yönü (−1/1)', -1, 1, 2], ['kolSolUzanti', 'sol eldeki araç boyu', 0, 200, 1],
  ['kalinlik', 'çizgi kalınlığı', 4, 24, .5], ['titreme', 'çizgi titremesi', 0, 5, .1], ['yereBas', 'ayağı yere bastır (0/1)', 0, 1, 1],
];
export const DEFAULT = {
  x: 540, y: 1500, olcek: 1, govde: 0, boyun: 0, bas: 0,
  kolSolOmuz: 14, kolSolDirsek: -8, kolSagOmuz: -14, kolSagDirsek: 8,
  bacakSolKalca: 10, bacakSolDiz: 0, ayakSol: 0, bacakSagKalca: -10, bacakSagDiz: 0, ayakSag: 0,
  gulus: .8, goz: 1, bakisX: 0, bakisY: 0, kalinlik: 11, titreme: 1.6, yereBas: 1, govdeBoy: 1, ...NEFES_DEFAULT,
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
    const L = b === 'govde' ? len * (P.govdeBoy ?? 1) : len;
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

// yüz: nokta gözler, gülüş eğrisi, üç saç teli (örnek görseldeki duygu)
function face(g, P, w, amp, r) {
  const gx = P.bakisX * 9, gy = P.bakisY * 7, open = Math.max(0, Math.min(1, P.goz));
  for (const s of [-1, 1]) {
    const ex = s * 21 + gx, ey = -14 + gy;
    if (open > .15) { g.fillStyle = INK; g.beginPath(); g.ellipse(ex, ey, 6.5, 9 * open, 0, 0, 6.29); g.fill(); }
    else inkLine(g, [[ex - 8, ey], [ex + 8, ey]], w * .45, amp * .3, r);
  }
  const sm = P.gulus, mw = 30 + 6 * Math.abs(sm), my = 18 + gy * .5;
  g.strokeStyle = INK; g.lineWidth = w * .55; g.lineCap = 'round';
  g.beginPath(); g.moveTo(-mw + gx, my - sm * 6); g.quadraticCurveTo(gx, my + sm * 26, mw + gx, my - sm * 6); g.stroke();
  for (const [x0, a] of [[-18, -22], [0, 0], [18, 22]]) {       // saç telleri
    const b = [x0, -BAS_R + 2], d = dir(a);
    inkLine(g, [b, [b[0] + d[0] * 30, b[1] + d[1] * 30]], w * .5, amp * .4, r);
  }
}

// çizim: g zaten sahne koordinatında (1080×1920). t verilirse nefes eklenir. Dönüş: eklemlerin sahnedeki konumları.
export function drawIskelet(g, pose = {}, { seed = 1, col = INK, t = null } = {}) {
  const P0 = nefesUygula({ ...DEFAULT, ...pose }, t);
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
  const L = (pts) => inkLine(g, pts.map(k => J[k]), w, amp, r, col);
  L(['kalca', 'dizSol', 'bilekSol', 'ayakUcuSol']);
  L(['kalca', 'dizSag', 'bilekSag', 'ayakUcuSag']);
  L(['kalca', 'omuz', 'boyun', 'basAlt']);
  L(['omuz', 'dirsekSol', 'elSol']);
  L(['omuz', 'dirsekSag', 'elSag']);
  g.save(); g.translate(...J.bas); g.rotate(A.bas * R);
  inkCircle(g, [0, 0], BAS_R, w, amp, r, col);
  face(g, P, w, amp, r);
  g.restore(); g.restore();
  W.basAci = A.bas; W.poz = P; W.kolSagAltAci = A.kolSagAlt; W.kolSolAltAci = A.kolSolAlt; W.olcek = s;
  return W;
}
