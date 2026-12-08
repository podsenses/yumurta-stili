// "Nokta" karakter katmanı: arka plan kareleri kaynak/nokta.py'den (arka/). İnsan yalnız krem dünyada (sahne 9-11) çizilir:
// nokta düşer ve insanın başı olur, gövde yukarıdan aşağı çizilerek belirir; pencereyi açar, masaya oturur, zaman akarken orada yaşar.
// Zamanlar sahne.json'da (EY), nokta.py ile ortak.
import { drawIskelet, solve, DEFAULT, INK } from '/engine/src/iskelet.js';
import { yuru } from '/engine/src/hareket.js';
import { duyguyuIsle } from '/engine/src/duygu.js';
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'nokta', FPS = 24, DUR = S.DUR;
const { EY, FLOOR, T } = S;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const OL = .72, X0 = 540, XP = 470, XT = S.TABURE[0];
const yere = P => { const j = solve({ ...P, y: 0 }).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]); return { ...P, y: FLOOR - low * P.olcek }; };
const temel = ek => ({ ...DEFAULT, x: X0, y: 0, yereBas: 0, olcek: OL, kalinlik: 12.5, titreme: 1.6, nefes: .5, eller: 1, ...ek });
const OTUR = { uylukBoy: .85, baldirBoy: 1.76, bacakSolKalca: -90, bacakSagKalca: -86, bacakSolDiz: 90, bacakSagDiz: 86, ayakSol: -180, ayakSag: 0, govde: 3, boyun: 6, bas: -4 };

function oturPoz(t, s = 1) {
  const o = temel({ ...OTUR, x: XT, y: S.TABURE[1] - 4, yuzYon: .75 * s, bakisX: .7 * s });
  for (const k of ['bacakSolKalca', 'bacakSagKalca', 'bacakSolDiz', 'bacakSagDiz', 'ayakSol', 'ayakSag']) o[k] = OTUR[k] * s;
  if (t >= T[10]) {                                                   // zaman akar: duruşu yavaşça değişir, ara ara pencereye bakar
    const u = (t - T[10]) / (T[11] - T[10]), dalga = Math.sin(u * Math.PI * 4);
    o.govde = 3 + 6 * Math.sin(u * Math.PI * 2); o.bas = -4 + 10 * dalga; o.yuzYon = lerp(.75, -.55, ease(seg(Math.abs(dalga), .3, .9)));
    o.bakisX = o.yuzYon; o.d_dusunceli = .7; o.d_huzunlu = .25 * (1 - Math.abs(dalga));
  } else o.d_neseli = .4;
  const sc = OL / .72;
  o.kolSagIK = 1; o.kolSagHX = S.MASA[0] + 120; o.kolSagHY = S.MASA[2] - 30; o.kolSagBukum = -1;     // eli bardakta
  o.kolSolIK = 1; o.kolSolHX = XT + 50 * sc; o.kolSolHY = S.TABURE[1] - 70 * sc; o.kolSolBukum = 1;
  return o;
}

function poz(t) {
  if (t < EY.masaya[0]) {                                              // ayakta: belirir, pencereye yürür, pencereyi açar
    const w = seg(t, ...EY.pencereye), x = lerp(X0, XP, ease(w)), yurur = w > 0 && w < 1;
    let P = temel({ x, yuzYon: t > EY.pencereye[0] - .3 ? -.7 : 0, bakisX: t > EY.pencereye[0] - .3 ? -.7 : 0, d_saskin: .5 * (1 - seg(t, EY.ciz[1], EY.ciz[1] + 1)), d_neseli: .4 * seg(t, EY.ac[1], EY.ac[1] + .4) });
    if (yurur) P = yuru(P, t * 1.8, .9, -1);
    P = yere(P);
    const ac = Math.sin(Math.PI * seg(t, EY.ac[0] - .2, EY.ac[1] + .2));
    if (ac > 0) { P.kolSolIK = ac; P.kolSolHX = S.PENCERE[2] - 30; P.kolSolHY = (S.PENCERE[1] + S.PENCERE[3]) / 2 + 40; P.kolSolBukum = -1; }
    return P;
  }
  const w = seg(t, ...EY.masaya);
  let P = temel({ x: lerp(XP, XT, ease(w)), yuzYon: .7, bakisX: .7, d_neseli: .3 });
  if (w < 1) P = yuru(P, t * 1.8, .9, 1);
  P = yere(P);
  const o = seg(t, ...EY.otur);
  if (o <= 0) return P;
  const Q = oturPoz(t), a = ease(o), R = { ...Q };
  for (const k in Q) if (typeof Q[k] === 'number' && typeof P[k] === 'number') R[k] = lerp(P[k], Q[k], a);
  R.kolSagIK = Q.kolSagIK * a; R.kolSolIK = Q.kolSolIK * a;
  return R;
}

export async function setup() {}
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1);
  g.drawImage(await arka(i), 0, 0);
  if (t < EY.belir[0] || t >= T[11]) return;
  let P = duyguyuIsle(poz(t)); P.gozBoy = 1.2; P.kas = Math.max(P.kas || 0, .6);
  const J0 = solve(P).J, bas = [P.x + J0.bas[0] * P.olcek, P.y + J0.bas[1] * P.olcek], r = 64 * P.olcek;
  const c = seg(t, ...EY.ciz);
  if (t < EY.ciz[0] + .25) {                                           // nokta düşer, başın yerinde durur, sonra halkaya açılır
    const d = ease(seg(t, ...EY.belir)), yy = lerp(S.DOT0[1], bas[1], d * d), zip = Math.abs(Math.sin(seg(t, EY.belir[1], EY.ciz[0]) * Math.PI)) * 12;
    const rr = lerp(16, r * .9, ease(seg(t, EY.ciz[0] - .1, EY.ciz[0] + .25)));
    g.save(); g.globalAlpha = 1 - seg(t, EY.ciz[0] + .05, EY.ciz[0] + .25); g.fillStyle = INK; g.beginPath(); g.arc(S.DOT0[0], yy - zip, rr, 0, 6.29); g.fill(); g.restore();
    if (t < EY.ciz[0]) return;
  }
  const ust = bas[1] - r - 20, kes = c >= 1 ? 1920 : lerp(bas[1] + r * .6, FLOOR + 30, ease(c));   // yukarıdan aşağı çizilerek belirir
  g.save(); g.beginPath(); g.rect(0, ust - 400, 1080, kes - ust + 400); g.clip();
  if (c < 1) g.globalAlpha = Math.min(1, .4 + c * 2);
  drawIskelet(g, P, { seed: Math.floor(t * 8), t });
  g.restore();
}
