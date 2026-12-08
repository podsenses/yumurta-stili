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

// belirgin karakter: eller (nesne tutar), biraz büyük göz, hep görünen kaş; limonda yarı kapalı göz kapağı (bıkkın, okunur bakış)
const belirgin = P => ({ ...P, eller: 1, gozBoy: (P.gozBoy ?? 1) * 1.2, kas: Math.max(P.kas || 0, .75),
  gozKapak: Math.max(P.gozKapak || 0, KAR === 'limon' ? .4 : 0, .3 * (P.d_dusunceli || 0)) });
const isle = P => belirgin(duyguyuIsle(P));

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
    elSagPoz: uz > .3 ? 'acik' : 'tut',
    d_dusunceli: (1 - a) * (1 - .6 * uz), d_korkmus: .45 * uz, d_uzgun: a, goz: 1 - .55 * a - .4 * seg(t, C[1][1] + .3, E[1]),
  };
  return P;
}
function ressam(g, t, boil) {
  const f = silin(t); if (f <= 0) return;
  const a = yas(t), poz = takip(s => isle(ressamPoz(s)), t);
  const gri = Math.round(43 + (112 - 43) * a * .6);
  g.save(); g.globalAlpha = f;
  const J = drawIskelet(g, poz, { seed: boil, t, col: `rgb(${gri},${gri - 5},${gri - 9})` });
  bere(g, J, 'bas');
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
  const poz = takip(s => isle(gencPoz(Math.max(t0, s))), t), simdi = gencPoz(t);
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
  const J = drawIskelet(g, isle(P), { seed: boil + 70, t });
  const a = J.kolSagAltAci * Math.PI / 180, d = [Math.sin(a), -Math.cos(a)], h = J.elSag, uc = [h[0] + d[0] * 30, h[1] + d[1] * 30];
  g.strokeStyle = WOOD; g.lineWidth = 4; g.beginPath(); g.moveTo(...h); g.lineTo(...uc); g.stroke();
  g.fillStyle = BLUE; g.beginPath(); g.arc(uc[0], uc[1], 4, 0, 6.29); g.fill();
  g.restore();
}

// ---------------- açılış: canlı yayın kameraları, kameraya tıklatan ressam, tabureye oturma ----------------
// Arka plan kaynak/acilis.py'de aynı plan ve kamera hesabıyla kırpılır (acilis.json → planlar). Karakter yalnız "karakter" planlarında.
const yere = P => { const j = solve({ ...P, y: 0 }).J, low = Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]); return { ...P, y: FLOOR - low * P.olcek }; };
const ayakta = (x, ek = {}) => yere({ ...DEFAULT, karakter: KAR, x, y: 0, yereBas: 0, olcek: .72, kalinlik: 12.5, titreme: 1.6, nefes: .5, ...ek });
const plan = t => AC.planlar.find(p => p.t[0] <= t && t < p.t[1]) || AC.planlar[AC.planlar.length - 1];
function sarsinti(t, el) {                                             // acilis.py: sarsinti() ile aynı
  let dx = el * (5 * Math.sin(2.1 * t) + 3 * Math.sin(3.7 * t + 1)), dy = el * (4 * Math.sin(1.7 * t + 2) + 2 * Math.sin(4.3 * t));
  for (const ti of AC.dokun) if (t > ti) { const k = Math.exp(-(t - ti) * 14); dx += 9 * k * Math.sin(70 * (t - ti)); dy += 6 * k * Math.cos(55 * (t - ti)); }
  return [dx, dy];
}
function kam(t) {                                                      // → yakınlaşma ve kırpmanın sol üst köşesi (acilis.py: kamera())
  const p = plan(t), u = ease(seg(t, ...p.t)), [dx, dy] = sarsinti(t, p.el);
  const z = Math.max(1, lerp(...p.z, u)), cx = lerp(p.c[0][0], p.c[1][0], u) + dx, cy = lerp(p.c[0][1], p.c[1][1], u) + dy;
  const w = 1080 / z, h = 1920 / z;
  return { p, z, x0: z === 1 ? 0 : cl(cx - w / 2, 0, 1080 - w), y0: z === 1 ? 0 : cl(cy - h / 2, 0, 1920 - h) };
}
// bere: oyuncu role girerken takar (ressam hikâyede de takar). nerede: 'el' (elde) | 'bas' (başta)
function bere(g, J, nerede) {
  const s = J.olcek, r = 64 * s;
  let c, a;
  if (nerede === 'el') { c = [J.elSag[0], J.elSag[1] - 10 * s]; a = -.2; }
  else { const ba = (J.basAci || 0) * Math.PI / 180, up = [Math.sin(ba), -Math.cos(ba)]; c = [J.bas[0] + up[0] * r * .78 - 6 * s, J.bas[1] + up[1] * r * .78]; a = ba - .22; }
  g.save(); g.translate(...c); g.rotate(a);
  g.fillStyle = '#2b3a67'; g.beginPath(); g.ellipse(0, 0, r * 1.02, r * .4, 0, 0, 6.29); g.fill();
  g.strokeStyle = INK; g.lineWidth = 7 * s; g.stroke();
  g.beginPath(); g.moveTo(0, -r * .38); g.lineTo(4 * s, -r * .62); g.stroke();
  g.restore();
}
const omuz = P => { const j = solve(P).J; return [P.x + j.omuz[0] * P.olcek, P.y + j.omuz[1] * P.olcek]; };
const basUst = P => { const j = solve(P).J; return [P.x + j.bas[0] * P.olcek, P.y + (j.bas[1] - 64) * P.olcek]; };
const KX = 520, BERE_MASA = [660, 1000];                               // kulis: oyuncunun yeri, masadaki bere
function kulisPoz(t) {
  const K = AC.kulis, [d0, d1] = K.dokun;
  const fark = ease(seg(t, K.fark, K.fark + .25));
  const yak = ease(seg(t, K.yak[0], K.yak[1])) * (1 - ease(seg(t, K.geri[0], K.geri[1])));
  let it = 0; for (const ti of K.dokun) it = Math.max(it, Math.exp(-(((t - ti) / .07) ** 2)));
  const boyun = seg(t, ...K.boyun), bu = seg(t, ...K.bere);
  let P = ayakta(lerp(KX, 560, yak), { olcek: lerp(.72, 1.5, yak), yuzYon: lerp(.35 + .5 * Math.sin(boyun * 6.28) * (boyun > 0 && boyun < 1), 0, fark), bakisX: lerp(.3, 0, fark),
    bas: 12 * Math.sin(boyun * 6.28 * 1.5) * Math.sin(Math.PI * boyun), d_dusunceli: .4 * (1 - fark),
    d_saskin: .9 * fark * (1 - seg(t, K.yak[0], K.yak[0] + .3)), d_neseli: .6 * seg(t, d1, d1 + .3) + .3 * seg(t, K.bere[1] - .2, K.bere[1]) * (1 - fark),
    govde: -3 * it, elSagPoz: (t > K.yak[1] - .1 && t < K.geri[0] + .2) ? 'isaret' : bu > 0 && bu < .4 ? 'acik' : 'tut' });
  const ad = (t > K.yak[0] && t < K.yak[1]) || (t > K.geri[0] && t < K.geri[1]);
  if (ad) P = yuru(P, t * 2.2, .5, 1);
  P = yere(P);
  { const b = basUst(P)[1] + 64 * P.olcek; P.y += (800 - b) * yak; }   // kameraya yaklaşınca baş kadraj ortasında, ayaklar aşağıda
  const om = omuz(P), s = P.olcek;
  const esne = Math.sin(Math.PI * seg(t, ...K.esne));                 // iki kolu başının üstüne uzatıp gerinir
  if (esne > 0) { P.kolSolIK = P.kolSagIK = esne; P.kolSolHX = om[0] - 70 * s; P.kolSagHX = om[0] + 70 * s; P.kolSolHY = P.kolSagHY = om[1] - 210 * s; P.kolSolBukum = -1; P.kolSagBukum = 1; P.govde = -4 * esne; }
  if (bu > 0 && bu < 1) {                                             // masadan bereyi alıp başına takar
    const bh = basUst(P), tgt = bu < .45 ? BERE_MASA : [bh[0] + 20 * s, bh[1] - 10 * s];
    P.kolSagIK = Math.sin(Math.PI * Math.min(1, bu / .95)) > .02 ? Math.min(1, Math.sin(Math.PI * bu) * 2) : 0;
    P.kolSagHX = tgt[0]; P.kolSagHY = tgt[1]; P.kolSagBukum = 1; P.govde = 6 * Math.sin(Math.PI * seg(bu, 0, .5));
  }
  const kol = ease(seg(t, K.yak[1] - .15, d0 - .05)) * (1 - ease(seg(t, d1 + .15, K.geri[0] + .2)));
  if (kol > 0) { P.kolSagIK = kol; P.kolSagHX = om[0] + 115 * s; P.kolSagHY = om[1] - 40 * s - 8 * it; P.kolSagBukum = 1; }
  P._bere = t < K.bere[0] + .4 * (K.bere[1] - K.bere[0]) ? null : bu < .85 ? 'el' : 'bas';
  return P;
}
function girisPoz(t) {                                                 // atölyeye giriş: arkadan görülür, pencereye ve tuvale bakar, tabureye oturur
  const G = AC.giris;
  let P;
  if (t < G.yuru1[1]) {
    const u = seg(t, ...G.yuru1), x = lerp(-90, 190, ease(u));
    P = yere(yuru(ayakta(x, { yuzYon: .75, bakisX: .6 }), (x + 90) / 95, Math.sin(Math.PI * u) * .9 + .1, 1));
  } else if (t < G.yuru2[0]) {
    const u = ease(seg(t, ...G.bak1));
    P = ayakta(190, { yuzYon: lerp(.75, 0, u), arkadan: u > .4 ? 1 : 0, bas: -14 * u, d_dusunceli: .5 });
  } else if (t < G.yuru2[1]) {
    const u = seg(t, ...G.yuru2), x = lerp(190, 440, ease(u));
    P = yere(yuru(ayakta(x, { yuzYon: .6, arkadan: u < .15 ? 1 : 0 }), (x - 190) / 95, Math.sin(Math.PI * u) * .9 + .1, 1));
  } else if (t < G.yuru3[0]) {                                        // tuvale uzanır ama dokunamaz, sonra palete bakar
    const u = seg(t, ...G.tuval);
    P = ayakta(440, { arkadan: 1, yuzYon: 0, bas: u < .6 ? -6 : 16 * seg(u, .6, .8), elSagPoz: 'acik' });
    const om = omuz(P), k = Math.sin(Math.PI * Math.min(1, u / .7));
    P.kolSagIK = k; P.kolSagHX = om[0] + 120 * P.olcek; P.kolSagHY = om[1] - 30 * P.olcek; P.kolSagBukum = 1;
  } else if (t < G.otur[0]) {
    const u = seg(t, ...G.yuru3), x = lerp(440, 330, ease(u));
    P = yere(yuru(ayakta(x, { yuzYon: -.7, bakisX: -.5 }), (440 - x) / 95, Math.sin(Math.PI * u) * .9 + .1, -1));
  } else {
    const a = ayakta(330, { yuzYon: .7 }), b = ressamPoz(0), k = ease(seg(t, ...G.otur));
    P = { ...b }; for (const key in b) if (typeof b[key] === 'number' && typeof a[key] === 'number') P[key] = lerp(a[key], b[key], k);
    P.kolSolIK = k; P.kolSagIK = k;
  }
  P._bere = 'bas';
  return P;
}
const acilisPoz = t => t < AC.planlar[1].t[0] ? kulisPoz(t) : girisPoz(t);
function halkalar(g, t, S) {                                          // camda tıklama halkaları (ekran koordinatı, parmak ucunda)
  for (const ti of AC.dokun) if (t > ti && t < ti + .4) {
    const u = (t - ti) / .4;
    for (const k of [0, .25]) { const v = cl(u - k); if (v <= 0) continue;
      g.strokeStyle = `rgba(255,255,255,${.9 * (1 - v)})`; g.lineWidth = 8 * (1 - v) + 1; g.beginPath(); g.ellipse(S[0], S[1], 20 + 260 * v, 18 + 230 * v, 0, 0, 6.29); g.stroke(); }
  }
}
function yayin(g, t, p) {                                              // canlı yayın göstergesi: köşeler, REC, kamera adı, zaman kodu
  if (t < AC.dalis[1]) return;
  const a = 1;
  g.save(); g.globalAlpha = a; g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = 6;
  for (const [x, y, sx, sy] of [[60, 140, 1, 1], [1020, 140, -1, 1], [60, 1780, 1, -1], [1020, 1780, -1, -1]]) {
    g.beginPath(); g.moveTo(x, y + sy * 70); g.lineTo(x, y); g.lineTo(x + sx * 70, y); g.stroke();
  }
  g.font = '800 44px Nunito, sans-serif'; g.textBaseline = 'middle';
  const aw = g.measureText(p.ad).width; g.fillStyle = 'rgba(30,28,26,.55)'; g.fillRect(84, 166, 200, 64); g.fillRect(996 - aw - 40, 166, aw + 40, 64);
  if (Math.floor(t * 2) % 2 === 0) { g.fillStyle = '#d23c2c'; g.beginPath(); g.arc(116, 198, 14, 0, 6.29); g.fill(); }
  g.fillStyle = '#fff'; g.fillText('CANLI', 142, 200); g.fillText(p.ad, 996 - aw - 20, 200);
  const s = t - AC.dalis[1], tc = `00:00:${String(Math.floor(s)).padStart(2, '0')}:${String(Math.floor((s % 1) * 24)).padStart(2, '0')}`;
  g.font = '700 34px monospace'; g.fillStyle = 'rgba(255,255,255,.85)'; g.fillText(tc, 96, 1740);
  g.restore();
}
function dimmer(g, t, J, K) {                                         // ışık yavaşça açılır (dimmer); ressamın üstünde hafif spot
  const [a0, a1] = AC.isik; if (t < a0 || t >= a1) return;
  const k = 1 - ease(seg(t, a0, a1)), d = .78 * k;
  const c = [(J.bas[0] - K.x0) * K.z, (J.bas[1] + OY - K.y0) * K.z + 200 * K.z];
  const gr = g.createRadialGradient(c[0], c[1], 60 * K.z, c[0], c[1], 520 * K.z);
  gr.addColorStop(0, `rgba(18,14,12,${d * .35})`); gr.addColorStop(1, `rgba(18,14,12,${d})`);
  g.fillStyle = gr; g.fillRect(0, 0, 1080, 1920);
}
function acilis(g, t, boil) {
  if (t < AC.dalis[1]) return;
  const K = kam(t);
  let poz = takip(s => isle(acilisPoz(Math.max(K.p.t[0], s))), t);
  const simdi = acilisPoz(t);
  for (const key of ['y', 'x', 'olcek', 'kolSagIK', 'kolSagHX', 'kolSagHY', 'kolSolIK', 'kolSolHX', 'kolSolHY', 'arkadan', 'elSagPoz']) if (key in simdi) poz[key] = simdi[key];
  g.save(); g.scale(K.z, K.z); g.translate(-K.x0, -K.y0 + OY);
  const J = drawIskelet(g, poz, { seed: boil, t });
  if (simdi._bere) bere(g, J, simdi._bere);
  g.restore();
  if (J.parmakSag) halkalar(g, t, [(J.parmakSag[0] - K.x0) * K.z, (J.parmakSag[1] + OY - K.y0) * K.z]);
  dimmer(g, t, J, K);
  if (t < AC.dalis[1] + .12) { g.fillStyle = `rgba(250,247,238,${1 - seg(t, AC.dalis[1], AC.dalis[1] + .12)})`; g.fillRect(0, 0, 1080, 1920); }
  yayin(g, t, K.p);
}

// ---------------- kare ----------------
export async function setup() {                                       // yayın göstergesi yazısı (yoksa sistem fontu)
  try { const f = new FontFace('Nunito', 'url(/stories/ressam-defter/kaynak/fonts/Nunito.ttf)'); document.fonts.add(await f.load()); } catch (e) {}
}
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `/stories/ressam-defter/arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, T0) {
  const i = Math.min(Math.round(T0 * FPS), Math.floor(DUR * FPS) - 1), boil = Math.floor(T0 * 8);
  g.drawImage(await arka(i), 0, 0);
  if (T0 < PRE) { acilis(g, T0, boil); return; }
  g.save(); g.translate(0, OY);
  const t = T0 - PRE;                                       // render.py çizimi OY kadar aşağı kaydırır
  if (t < T[3] + .5) { ressam(g, t, boil); genc(g, t, boil); }
  if (t >= T[5]) kucuk(g, t, boil);
  g.restore();
}
