// Ressam (defter açılışlı): önce sabit açılış (kaynak/acilis.py: günlük açılır, yazı, karikatür, defterden çıkış, 360° kamera),
// sonra ilk Ressam klibinin sahneleri (ressam-klasik'in kopyası). Karakter görünümü ?karakter=limon|patates ile değişir (varsayılan çizgi).
// Eski not: ilk klibin sahneleri aynen (kaynak/render.py, PIL), karakterler eklemli iskeletle (bu dosya).
// Arka plan: REC=1 KARAKTERSIZ=1 KARELER=../arka SAHNE=../sahne.json python3 render.py  (kaynak/ içinde)
// Ses: Mehmet'in hazır kaydı → hizala.py → kaynak/zamanla.py (grupları sahne sürelerine yerleştirir) → music.py + mix.py → audio/mix.wav
// Karakterler kameraya konuşmaz: ressam oturur, düşünür, fırçaya uzanıp vazgeçer, yaşlanır ve silinir; sıradan biri gelip tek darbeyi vurur;
// sonunda ufukta küçük bir ressam fırçasını kaldırır. Bütün pozlar zamanın fonksiyonu (gecikmeli takip bu fonksiyonun geçmişine bakar).
import { drawIskelet, inkLine, solve, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguyuIsle } from '/engine/src/duygu.js';
const S = await (await fetch('/stories/ressam-defter/sahne.json')).json();
const AC = await (await fetch('/stories/ressam-defter/acilis.json')).json(), PRE = AC.PRE;
const KAR = (typeof location !== 'undefined' && new URLSearchParams(location.search).get('karakter')) || 'cizgi';
export const NAME = 'ressam-defter' + (KAR !== 'cizgi' ? '-' + KAR : ''), FPS = S.FPS, DUR = PRE + S.DUR;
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
  const P = { ...DEFAULT, karakter: KAR, x: 300, y: 1062, yereBas: 0, olcek: .72, kalinlik: 12.5, titreme: 1.6 + a,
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
  const f = silin(t); if (f <= 0) return;
  const a = yas(t), poz = takip(s => duyguyuIsle(ressamPoz(s)), t);
  const gri = Math.round(43 + (112 - 43) * a * .6);
  g.save(); g.globalAlpha = f;
  const J = drawIskelet(g, poz, { seed: boil, t, col: `rgb(${gri},${gri - 5},${gri - 9})` });
  if (a > .2 && KAR === 'cizgi') {                                          // sakal: çenenin altında uzar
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
  const P = { ...DEFAULT, karakter: KAR, x, y: FLOOR, yereBas: 1, olcek: .56, kalinlik: 16, yuzYon: v < -20 ? -.6 : .7, bakisX: .6, nefes: .5,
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
  const P = { ...DEFAULT, karakter: KAR, x: 330, y: fy, yereBas: 1, olcek: .27, kalinlik: 22, yuzYon: .5, bakisX: .6, bakisY: -.5, nefes: .6,
    d_neseli: .9, kolSagIK: 1, kolSagHX: 372 + 6 * sal, kolSagHY: fy - 128 - 4 * sal, kolSagBukum: 1, kolSolOmuz: 20 };
  g.save(); g.globalAlpha = fa * (1 - .85 * seg(t, DUR - 1, DUR - .2));
  const J = drawIskelet(g, duyguyuIsle(P), { seed: boil + 70, t });
  const a = J.kolSagAltAci * Math.PI / 180, d = [Math.sin(a), -Math.cos(a)], h = J.elSag, uc = [h[0] + d[0] * 30, h[1] + d[1] * 30];
  g.strokeStyle = WOOD; g.lineWidth = 4; g.beginPath(); g.moveTo(...h); g.lineTo(...uc); g.stroke();
  g.fillStyle = BLUE; g.beginPath(); g.arc(uc[0], uc[1], 4, 0, 6.29); g.fill();
  g.restore();
}

// ---------------- açılış: defterden çıkan ressam, 360° kamera, tabureye yürüyüp oturma ----------------
// Kamera karakterin çevresinde döner (arka plan kaynak/acilis.py'de aynı açıyla döner): önden → yandan → ARKADAN → yandan → önden.
const yere = P => { const j = solve({ ...P, y: 0 }).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]); return { ...P, y: FLOOR - low * P.olcek }; };
const ayakta = (x, ek = {}) => {                                       // yere basan poz, kalça y'si hesaplanmış (oturmaya yumuşak geçiş için)
  const P = { ...DEFAULT, karakter: KAR, x, y: 0, yereBas: 0, olcek: .72, kalinlik: 12.5, titreme: 1.6, nefes: .5, d_dusunceli: .4, ...ek };
  const j = solve(P).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]);
  P.y = FLOOR - low * P.olcek; return P;
};
function acilisPoz(t) {
  const [o0, o1] = AC.orbit, [y0, y1] = AC.yuru, [s0, s1] = AC.otur;
  if (t < o1) {                                                       // yerinde yürür, kamera döner
    const th = 2 * Math.PI * ease(seg(t, o0, o1)), yz = Math.sin(th), arkadan = Math.cos(th) < -.2 ? 1 : 0;
    const gen = .85 * seg(t, o0, o0 + .4) * (1 - seg(t, o1 - .3, o1));
    return yere(yuru(ayakta(540, { yuzYon: .85 * yz, arkadan, bakisX: .6 * yz, d_saskin: .35 * Math.abs(yz), d_neseli: .3 }), (t - o0) * 1.7, gen, yz < 0 ? -1 : 1));
  }
  if (t < s0) {                                                       // tabureye yürür
    const u = ease(seg(t, y0, y1)), x = lerp(540, 330, u);
    return yere(yuru(ayakta(x, { yuzYon: -.7, bakisX: -.6 }), (540 - x) / 95, .8 * Math.sin(Math.PI * seg(t, y0, y1)), -1));
  }
  const a = ayakta(330, { yuzYon: -.2 }), b = duyguyuIsle(ressamPoz(0)), k = ease(seg(t, s0, s1)), P = { ...b };
  for (const key in b) if (typeof b[key] === 'number' && typeof a[key] === 'number') P[key] = lerp(a[key], b[key], k);
  P.kolSolIK = k; P.kolSagIK = k;
  return P;
}
function acilisKarakter(g, t, boil) {
  const g0 = AC.cikis[0] + (AC.cikis[1] - AC.cikis[0]) * .45;
  if (t < g0) return;
  let poz = takip(s => duyguyuIsle(acilisPoz(Math.max(g0, s))), t);
  if (t < AC.otur[0]) poz = yere(poz);                              // takip açıları geciktirir: ayağı yeniden yere bastır
  g.save(); g.globalAlpha = ease(seg(t, g0, AC.cikis[1]));
  drawIskelet(g, poz, { seed: boil, t });
  g.restore();
}

// ---------------- kare ----------------
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `/stories/ressam-defter/arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, T0) {
  const i = Math.min(Math.round(T0 * FPS), Math.floor(DUR * FPS) - 1), boil = Math.floor(T0 * 8);
  g.drawImage(await arka(i), 0, 0);
  g.save(); g.translate(0, OY);
  if (T0 < PRE) { acilisKarakter(g, T0, boil); g.restore(); return; }
  const t = T0 - PRE;                                       // render.py çizimi OY kadar aşağı kaydırır
  if (t < T[3] + .5) { ressam(g, t, boil); genc(g, t, boil); }
  if (t >= T[5]) kucuk(g, t, boil);
  g.restore();
}
