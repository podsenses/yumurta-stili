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
const YURU = [0, 3.5], OT = [3.6, 4.3];
function poz(t) {
  if (t < OT[0]) {
    const u = seg(t, ...YURU), x = lerp(-20, 330, ease(u));
    return yere(yuru({ ...DEFAULT, x, y: 0, yereBas: 0, olcek: .72, kalinlik: 12.5, yuzYon: .75, bakisX: .6, d_dusunceli: .5, nefes: .5 }, (x + 20) / 95, Math.sin(Math.PI * u) * .9 + .1, 1));
  }
  const a = yere({ ...DEFAULT, x: 330, y: 0, yereBas: 0, olcek: .72, kalinlik: 12.5, yuzYon: .75 }), k = ease(seg(t, ...OT)), P = { ...DEFAULT, ...OTUR };
  for (const key in P) if (typeof P[key] === 'number' && typeof a[key] === 'number') P[key] = lerp(a[key], P[key], k);
  P.kolSolIK = k; P.kolSagIK = k; return P;
}
function bere(g, J) {
  const s = J.olcek, r = 64 * s, ba = (J.basAci || 0) * Math.PI / 180, up = [Math.sin(ba), -Math.cos(ba)];
  g.save(); g.translate(J.bas[0] + up[0] * r * .78 - 6 * s, J.bas[1] + up[1] * r * .78); g.rotate(ba - .22);
  g.fillStyle = '#2b3a67'; g.beginPath(); g.ellipse(0, 0, r * 1.02, r * .4, 0, 0, 6.29); g.fill(); g.strokeStyle = INK; g.lineWidth = 7 * s; g.stroke(); g.restore();
}
let BG; export async function setup() { BG = new Image(); BG.src = '/stories/kamera-deneme/arka/studio.jpg'; await BG.decode(); }
export async function frame(g, t) {
  g.drawImage(BG, 0, 0); g.save(); g.translate(0, OY);
  const P = duyguyuIsle(poz(t)); P.eller = 1; P.gozBoy = 1.2; P.kas = Math.max(P.kas || 0, .75);
  const J = drawIskelet(g, P, { seed: Math.floor(t * 8), t }); bere(g, J); g.restore();
}
