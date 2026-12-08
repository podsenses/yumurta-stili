// Kamera denemesi (güvenlik kamerası / yayın masası): ressam atölyeye yürüyerek girer ve taburesine oturur. Dünya katmanı;
// kameralar ve 2x2 monitör ızgarası sonra Python'da bu karelerden kırpılır (bkz. kamera.py).
import { drawIskelet, solve, DEFAULT, INK } from '/engine/src/iskelet.js';
import { yuru } from '/engine/src/hareket.js';
import { duyguyuIsle } from '/engine/src/duygu.js';
export const NAME = 'kamera-deneme', FPS = 24, DUR = 5;
const OY = 70, FLOOR = 1250;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => cl((t - a) / (b - a)), ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const yere = P => { const j = solve({ ...P, y: 0 }).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]); return { ...P, y: FLOOR - low * P.olcek }; };
const OTUR = { x: 300, y: 1062, yereBas: 0, olcek: .72, kalinlik: 12.5, uylukBoy: .85, baldirBoy: 1.76, bacakSolKalca: -90, bacakSagKalca: -86, bacakSolDiz: 90, bacakSagDiz: 86,
  ayakSol: -180, ayakSag: 0, govde: 3, boyun: 6, bas: -4, yuzYon: .75, bakisX: .7, bakisY: -.3, kolSolIK: 1, kolSolHX: 356, kolSolHY: 906, kolSolBukum: 1,
  kolSagIK: 1, kolSagHX: 392, kolSagHY: 1052, kolSagBukum: -1, d_dusunceli: 1 };
// üç gerçek bakış noktası: 1 pencereden (ters açı, aydınlık), 2 ressamın arkasından (oturana kadar), 3 normal açı
const PLAN = [{ ad: 'KAM 1 · PENCERE', t: 0, bg: 'pencere' }, { ad: 'KAM 2 · ARKA', t: 2.0, bg: 'arka' }, { ad: 'KAM 3', t: 4.0, bg: 'normal' }];
const plan = t => PLAN.reduce((a, p) => t >= p.t ? p : a, PLAN[0]);
const ust = (P, y) => { const j = solve({ ...P, y: 0 }).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]); return { ...P, y: y - low * P.olcek }; };
const temel = ek => ({ ...DEFAULT, y: 0, yereBas: 0, olcek: .72, kalinlik: 12.5, nefes: .5, d_dusunceli: .5, ...ek });
function poz(t) {
  if (t < 2.0) {                                                    // pencereden: perdenin arkasından çıkıp sola, taburesine doğru yürür
    const u = seg(t, .2, 2.0), x = lerp(1010, 790, u);
    return [ust(yuru(temel({ x, yuzYon: -.75, bakisX: -.6 }), (1010 - x) / 70, .9, -1), 1320), false];
  }
  if (t < 4.0) {                                                    // arkasından: tabureye yürür ve oturur
    const u = seg(t, 2.0, 3.0), x = lerp(250, 520, ease(u)), sc = lerp(1.15, 1.05, u), k = ease(seg(t, 3.05, 3.7));
    let P = temel({ x, olcek: sc, arkadan: 1, yuzYon: 0, kalinlik: 13 });
    if (k <= 0) return [ust(yuru(P, (x - 250) / 110, Math.sin(Math.PI * u) * .9 + .1, 1), lerp(1900, 1820, u)), false];
    P = ust(P, 1820);                                               // oturma: kalça tabureye iner, bacaklar ileri (kameradan uzağa) gizlenir
    const otur = { ...P, uylukBoy: .3, baldirBoy: .55, y: 1560, govde: 4, bas: -4, kolSolIK: 0, kolSagIK: 0 };
    const Q = { ...P }; for (const key in otur) if (typeof otur[key] === 'number' && typeof P[key] === 'number') Q[key] = lerp(P[key], otur[key], k);
    return [Q, false];
  }
  return [{ ...DEFAULT, ...OTUR }, true];
}
function bere(g, J) {
  const s = J.olcek, r = 64 * s, ba = (J.basAci || 0) * Math.PI / 180, up = [Math.sin(ba), -Math.cos(ba)];
  g.save(); g.translate(J.bas[0] + up[0] * r * .78 - 6 * s, J.bas[1] + up[1] * r * .78); g.rotate(ba - .22);
  g.fillStyle = '#2b3a67'; g.beginPath(); g.ellipse(0, 0, r * 1.02, r * .4, 0, 0, 6.29); g.fill(); g.strokeStyle = INK; g.lineWidth = 7 * s; g.stroke(); g.restore();
}
const BG = {};
export async function setup() { for (const ad of ['pencere', 'arka', 'normal']) { const im = new Image(); im.src = `/stories/kamera-deneme/arka/${ad}.jpg`; await im.decode(); BG[ad] = im; } }
export async function frame(g, t) {
  const p = plan(t); g.drawImage(BG[p.bg], 0, 0);
  const [P0, oy] = poz(t); g.save(); if (oy) g.translate(0, OY);
  if (p.bg === 'arka' && t > 3.35) { g.beginPath(); g.rect(0, 0, 1080, 1566); g.clip(); }       // oturunca bacaklar oturağın ardında kalır
  const P = duyguyuIsle(P0); P.eller = 1; P.gozBoy = 1.2; P.kas = Math.max(P.kas || 0, .75);
  const J = drawIskelet(g, P, { seed: Math.floor(t * 8), t }); bere(g, J); g.restore();
  if (p.bg === 'pencere') {                                         // pencere kasası kameranın önünde kalır (ressamın da önünde)
    g.fillStyle = '#de786e'; g.strokeStyle = INK; g.lineWidth = 5; g.beginPath();              // perde
    for (const [x, y] of [[1020, 70], [880, 70], [910, 900], [850, 1850], [1020, 1850]]) g.lineTo(x, y); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#ece8de'; g.strokeStyle = INK; g.lineWidth = 6;
    for (const [x, y, w, h] of [[0, 300, 1080, 30], [1020, 0, 60, 1920]]) { g.fillRect(x, y, w, h); g.strokeRect(x, y, w, h); }
  }
  g.font = '800 44px sans-serif'; const aw = g.measureText(p.ad).width;
  g.fillStyle = 'rgba(30,28,26,.55)'; g.fillRect(84, 166, aw + 40, 64); g.fillStyle = '#fff'; g.fillText(p.ad, 104, 214);
}
