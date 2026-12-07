// Ressam — ilk klibin sahneleri aynen (kaynak/render.py, PIL), karakterler eklemli iskeletle (bu dosya).
// Arka plan: REC=1 KARAKTERSIZ=1 KARELER=../arka SAHNE=../sahne.json python3 render.py  (kaynak/ içinde)
// Ses: Mehmet'in hazır kaydı → hizala.py → kaynak/zamanla.py (grupları sahne sürelerine yerleştirir) → music.py + mix.py → audio/mix.wav
// Karakterler kameraya konuşmaz: ressam oturur, düşünür, fırçaya uzanıp vazgeçer, yaşlanır ve silinir; sıradan biri gelip tek darbeyi vurur;
// sonunda ufukta küçük bir ressam fırçasını kaldırır. Bütün pozlar zamanın fonksiyonu (gecikmeli takip bu fonksiyonun geçmişine bakar).
import { drawIskelet, inkLine, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguyuIsle } from '/engine/src/duygu.js';
const S = await (await fetch('/stories/ressam-klasik/sahne.json')).json();
export const NAME = 'ressam-klasik', FPS = S.FPS, DUR = S.DUR;
const { T, C, E, OY, FLOOR } = S, ST = S.STROKE3, LN = S.LINE6;
const BLUE = '#2f6db5', WOOD = '#96683c';
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
// anahtar listesi [[t, değer], …] → yumuşak ara değer
const an = (L, t) => { if (t <= L[0][0]) return L[0][1]; for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], ease((t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]))); return L[L.length - 1][1]; };
const rng = seed => { let s = seed * 7919 + 13; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };

// ---------------- ressam (oturan) ----------------
const yas = t => ease(seg(t, T[1] - .2, C[1][1] + .4));                 // render.py ile aynı
const silin = t => 1 - ease(seg(t, C[1][1] + .3, E[1] + .2));
const UZAN = [[C[0][1] - .2, C[0][1] + .5, C[0][1] + 1.0], [C[0][2] - .1, C[0][2] + .5, C[0][2] + .85]];   // fırçaya uzanıp vazgeçme
function ressamPoz(t) {
  const a = yas(t);
  let uz = 0; for (const [s, m, e] of UZAN) uz = Math.max(uz, t < m ? ease(seg(t, s, m)) * .85 : 1 - ease(seg(t, m, e)));
  const diz = [392, 1052], cene = [356 + 40 * a, 906 + 10 * a];
  const P = { ...DEFAULT, x: 300, y: 1062, yereBas: 0, olcek: .72, kalinlik: 12.5, titreme: 1.6 + a,
    uylukBoy: .85, baldirBoy: 1.76, bacakSolKalca: -90, bacakSagKalca: -86, bacakSolDiz: 90, bacakSagDiz: 86, ayakSol: -180, ayakSag: 0,
    govde: 3 + 17 * a + 4 * uz, boyun: 6 + 20 * a, bas: -4 + 8 * a, yuzYon: .75, bakisX: .7, bakisY: lerp(-.3, .6, a),
    nefes: .55 * (1 - .5 * a), nefesHiz: .28 - .08 * a,
    // sol el çenede (düşünüyor), sağ el dizde; tereddütte sağ el sehpadaki fırçaya uzanır
    kolSolIK: 1, kolSolHX: cene[0], kolSolHY: cene[1], kolSolBukum: 1,
    kolSagIK: 1, kolSagHX: lerp(diz[0], 452, uz), kolSagHY: lerp(diz[1], 1112, uz), kolSagBukum: -1,
    d_dusunceli: (1 - a) * (1 - .6 * uz), d_korkmus: .45 * uz, d_uzgun: a, goz: 1 - .55 * a - .4 * seg(t, C[1][1] + .3, E[1]),
  };
  return P;
}
function ressam(g, t, boil) {
  const f = silin(t); if (f <= 0 || t < .7) return;
  const a = yas(t), poz = takip(s => duyguyuIsle(ressamPoz(s)), t);
  const gri = Math.round(43 + (112 - 43) * a * .6);
  g.save(); g.globalAlpha = f * ease(seg(t, .7, 1.9));
  const J = drawIskelet(g, poz, { seed: boil, t, col: `rgb(${gri},${gri - 5},${gri - 9})` });
  if (a > .2 && t > 1.9) {                                          // sakal: çenenin altında uzar
    const b = seg(a, .2, 1), h = J.bas, r = 46, yy = poz.yuzYon * 16;
    for (let k = 0; k < 5; k++) inkLine(g, [[h[0] - 16 + yy + k * 8, h[1] + r * .72], [h[0] - 12 + yy + k * 7 + 4, h[1] + r * .8 + 30 * b]], 3.5, .6, rng(boil + k), `rgba(150,146,140,${.9 * b})`);
  }
  g.restore();
}

// ---------------- sıradan biri ----------------
const t0 = T[2], s3 = Math.max(C[2][1], t0 + 1.95), d3 = 1.4;
function gencX(t) {
  if (t < t0 + 1.1) return lerp(-80, 432, ease(seg(t, t0, t0 + 1.1)));
  if (t < s3) return lerp(432, 440, ease(seg(t, t0 + 1.4, t0 + 1.9)));
  const k = ease(seg(t, s3, s3 + d3)), back = ease(seg(t, s3 + d3 + .3, s3 + d3 + 1.0));
  return lerp(lerp(440, 530, k), 360, back);
}
const fircaUcu = t => {                                                 // render.py'deki çizgiyle aynı nokta
  const k = ease(seg(t, s3, s3 + d3)), i = Math.floor(k * (ST.length - 1)); return ST[i];
};
function gencPoz(t) {
  const x = gencX(t), v = (gencX(t + .05) - gencX(t - .05)) / .1, hiz = cl(Math.abs(v) / 300);
  const P = { ...DEFAULT, x, y: FLOOR, yereBas: 1, olcek: .56, kalinlik: 16, yuzYon: v < -20 ? -.6 : .7, bakisX: .6, nefes: .5,
    kolSagUzanti: 215, kolSagBukum: 1, kolSagIK: 0, d_neseli: .5, d_mutlu: .3 };
  let tip = null;
  if (t >= t0 + 1.1 && t < s3) {
    const k = Math.sin(Math.PI * seg(t, t0 + 1.1, t0 + 1.4));
    tip = t < t0 + 1.25 ? [lerp(x + 120, 424, k), lerp(1080, 1124, k)] : [x + 110, 960 + 60 * (1 - seg(t, t0 + 1.25, t0 + 1.6))];
    P.govde = 14 * k; P.kolSagIK = 1;
  } else if (t >= s3) {
    const back = ease(seg(t, s3 + d3 + .3, s3 + d3 + 1.0)), u = fircaUcu(t);
    tip = back <= 0 ? [u[0], u[1]] : [lerp(u[0], x + 120, back), lerp(u[1], 940, back)];
    P.kolSagIK = 1; P.govde = 4 * ease(seg(t, s3, s3 + .3)) * (1 - back);
    P.d_neseli = .2 + .6 * seg(t, s3 + d3, s3 + d3 + .5); P.d_mutlu = .6;
    if (back >= 1) { P.yuzYon = .7; P.bakisX = .8; P.bakisY = -.3; }
  }
  if (tip) { P.kolSagHX = tip[0]; P.kolSagHY = tip[1]; }
  return yuru(P, (x + 80) / 95, hiz, v < 0 ? -1 : 1);
}
const elde = t => t >= t0 + 1.25;
function genc(g, t, boil) {
  if (t < t0 || t >= T[3] + .5) return;
  g.save(); g.globalAlpha = 1 - seg(t, T[3], T[3] + .5);           // sahne geçişi (render.py 0.5 sn karıştırır)
  const poz = takip(s => duyguyuIsle(gencPoz(Math.max(t0, s))), t), simdi = gencPoz(t);
  if (simdi.kolSagIK) { poz.kolSagHX = simdi.kolSagHX; poz.kolSagHY = simdi.kolSagHY; }
  const J = drawIskelet(g, poz, { seed: boil + 40, t });
  if (elde(t)) {                                                     // fırça: el → uç (IK hedefi)
    const a = J.kolSagAltAci * Math.PI / 180, d = [Math.sin(a), -Math.cos(a)], h = J.elSag, L = 215 * J.olcek;
    const uc = [h[0] + d[0] * L, h[1] + d[1] * L];
    g.strokeStyle = WOOD; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.moveTo(h[0] - d[0] * 8, h[1] - d[1] * 8); g.lineTo(...uc); g.stroke();
    g.fillStyle = BLUE; g.beginPath(); g.arc(uc[0], uc[1], 6, 0, 6.29); g.fill();
  }
  g.restore();
}

// ---------------- ufuktaki küçük ressam ----------------
const ls = C[5][1] + .1, le = ls + 2.3;
const hor = x => { for (let i = 1; i < LN.length; i++) if (LN[i][0] >= x) { const [a, b] = [LN[i - 1], LN[i]]; return lerp(a[1], b[1], (x - a[0]) / (b[0] - a[0])); } return LN[LN.length - 1][1]; };
function kucuk(g, t, boil) {
  const fa = ease(seg(t, le + 1.4, le + 2.4)); if (fa <= 0) return;
  const fy = hor(330), sal = Math.sin((t - le - 1.4) * 5) * ease(seg(t, le + 2.2, le + 2.8));
  const P = { ...DEFAULT, x: 330, y: fy, yereBas: 1, olcek: .27, kalinlik: 22, yuzYon: .5, bakisX: .6, bakisY: -.5, nefes: .6,
    d_neseli: .9, kolSagIK: 1, kolSagHX: 372 + 6 * sal, kolSagHY: fy - 128 - 4 * sal, kolSagBukum: 1, kolSolOmuz: 20 };
  g.save(); g.globalAlpha = fa * (1 - .85 * seg(t, DUR - 1, DUR - .2));
  const J = drawIskelet(g, duyguyuIsle(P), { seed: boil + 70, t });
  const a = J.kolSagAltAci * Math.PI / 180, d = [Math.sin(a), -Math.cos(a)], h = J.elSag, uc = [h[0] + d[0] * 30, h[1] + d[1] * 30];
  g.strokeStyle = WOOD; g.lineWidth = 4; g.beginPath(); g.moveTo(...h); g.lineTo(...uc); g.stroke();
  g.fillStyle = BLUE; g.beginPath(); g.arc(uc[0], uc[1], 4, 0, 6.29); g.fill();
  g.restore();
}

// ---------------- kare ----------------
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `/stories/ressam-klasik/arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1), boil = Math.floor(t * 8);
  g.drawImage(await arka(i), 0, 0);
  g.save(); g.translate(0, OY);                                       // render.py çizimi OY kadar aşağı kaydırır
  if (t < T[3] + .5) { ressam(g, t, boil); genc(g, t, boil); }
  if (t >= T[5]) kucuk(g, t, boil);
  g.restore();
}
