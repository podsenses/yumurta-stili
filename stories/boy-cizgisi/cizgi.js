// Boy Çizgisi — karakter katmanı (eklemli iskelet). Arka plan, eşyalar ve altyazı: kaynak/render.py (arka/%05d.jpg).
// Karakterler anlatıcı değil, hikâyeyi yaşar; ağızlar kapalı, ses iç ses gibi akar.
//   ofis  (g1-2)    adam masada; telefon titrer, alır, eski komşunun fotoğrafına bakar
//   ofis  (g9-11)   akşam; telefon dizinde, başı önde; düşünce balonunda kollarını kavuşturmuş bir çocuk
//   gol   (g12-19)  Jung taş taşır, kuyudan su çeker, odun kırar; Emma'dan sonra eğilir; ortadaki alçak bölüme bakar, anlar
//   gol   (g25)     akşam, Jung yeni katın yanan penceresine bakar
//   ev    (g26-29)  adam kiradaki evine gelir, kapıya sırtını yaslar, başının üstüne bir çizgi çeker
import { drawIskelet, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguyuIsle as _dI } from '/engine/src/duygu.js';
const duyguyuIsle = P => ({ ..._dI(P), agiz: 0 });          // ağız hep kapalı (iç ses)
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'boy-cizgisi', FPS = S.FPS, DUR = S.DUR;
const { T, C, OY, FLOOR, OLAY: O } = S;
const BLUE = '#2f6db5';
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const R = Math.PI / 180;
const gorun = (t, a, b) => (a <= 0 ? 1 : ease(seg(t, a, a + .5))) * (b == null ? 1 : 1 - ease(seg(t, b, b + .5)));
const SH = O.sahne;
const OTUR = { bacakSolKalca: -90, bacakSagKalca: -86, bacakSolDiz: 90, bacakSagDiz: 86, ayakSol: -180, ayakSag: 0 };

// ---------------- eşyalar ----------------
function telefon(g, el, ang, isik = 1) {
  g.save(); g.translate(...el); g.rotate(ang * R);
  g.fillStyle = '#3c3a40'; g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.roundRect(-18, -32, 36, 64, 6); g.fill(); g.stroke();
  g.fillStyle = `rgba(150,195,240,${.3 + .6 * isik})`; g.fillRect(-13, -26, 26, 50); g.restore();
}
function gozluk(g, J, yuz) {
  g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); const sx = 1 - .35 * Math.abs(yuz);
  g.strokeStyle = INK; g.lineWidth = 5;
  for (const sd of [-1, 1]) { g.beginPath(); g.arc(sd * 21 * sx + yuz * 24, -14, 17, 0, 6.29); g.stroke(); }
  g.beginPath(); g.moveTo(-4 * sx + yuz * 24, -16); g.lineTo(4 * sx + yuz * 24, -16); g.stroke(); g.restore();
}
function pipo(g, J, yuz, t) {                                // Jung'un piposu ve ince duman
  g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); const sd = yuz >= 0 ? 1 : -1;
  g.strokeStyle = INK; g.lineWidth = 6; g.lineCap = 'round';
  g.beginPath(); g.moveTo(yuz * 26 + sd * 8, 30); g.lineTo(yuz * 26 + sd * 46, 40); g.stroke();
  g.fillStyle = '#6b4a32'; g.beginPath(); g.roundRect(yuz * 26 + sd * 40 - 9, 22, 18, 24, 4); g.fill(); g.stroke();
  g.strokeStyle = 'rgba(43,38,34,.25)'; g.lineWidth = 4; g.beginPath();
  for (let i = 0; i <= 10; i++) { const y = 18 - i * 9, x = yuz * 26 + sd * 40 + 8 * Math.sin(i * .9 + t * 2); i ? g.lineTo(x, y) : g.moveTo(x, y); }
  g.stroke(); g.restore();
}
function sacBeyaz(g, J) {                                     // yaşlı Jung: beyaz saç kenarları
  g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.strokeStyle = '#d9d4cc'; g.lineWidth = 9; g.lineCap = 'round';
  for (const sd of [-1, 1]) { g.beginPath(); g.arc(0, 0, 66, sd < 0 ? 2.6 : -.2, sd < 0 ? 3.4 : .55); g.stroke(); }
  g.restore();
}
function tas(g, el) { g.save(); g.translate(el[0], el[1] + 20); g.fillStyle = '#c4baa8'; g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.roundRect(-40, -28, 80, 56, 10); g.fill(); g.stroke(); g.restore(); }
function balta(g, el, ang) {
  g.save(); g.translate(...el); g.rotate(ang * R); g.strokeStyle = '#6b4a32'; g.lineWidth = 8; g.lineCap = 'round';
  g.beginPath(); g.moveTo(0, 10); g.lineTo(0, -80); g.stroke(); g.fillStyle = '#9aa0a8'; g.strokeStyle = INK; g.lineWidth = 4;
  g.beginPath(); g.moveTo(0, -80); g.lineTo(30, -92); g.lineTo(30, -56); g.lineTo(0, -64); g.closePath(); g.fill(); g.stroke(); g.restore();
}
function kalem(g, el, ang) {
  g.save(); g.translate(...el); g.rotate(ang * R); g.lineCap = 'round';
  g.strokeStyle = INK; g.lineWidth = 12; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -46); g.stroke();
  g.strokeStyle = '#e4b234'; g.lineWidth = 7; g.beginPath(); g.moveTo(0, -2); g.lineTo(0, -40); g.stroke(); g.restore();
}

// ---------------- adam: ofis ----------------
function ofisPoz(t) {
  const ofis2 = t >= SH.ofis2 - .5;
  const P = { ...DEFAULT, ...OTUR, x: 350, y: 1070, yereBas: 0, olcek: .8, baldirBoy: 1.5, kalinlik: 12, nefes: .5, nefesHiz: .25, yuzYon: .6, bakisX: .6 };
  if (!ofis2) {
    const al = ease(seg(t, O.telAl - .5, O.telAl + .5)), bak = ease(seg(t, O.telAl + .3, O.telAl + 1.2)), titre = ease(seg(t, O.titre[0] - .2, O.titre[0] + .2));
    return { ...P, govde: 8 - 6 * bak, bas: 6 + 10 * bak, bakisY: .3 + .4 * bak,
      kolSagIK: 1, kolSagHX: lerp(lerp(740, 610, al), 500, bak), kolSagHY: lerp(lerp(990, 990, al), 900, bak), kolSagBukum: 1,
      kolSolIK: 1, kolSolHX: lerp(790, 470, bak), kolSolHY: lerp(995, 930, bak), kolSolBukum: 1,
      yuzYon: lerp(.6, .45, titre), d_dusunceli: .3, d_saskin: .5 * titre * (1 - bak), d_uzgun: .6 * ease(seg(t, O.mesaj, O.mesaj + 1)) };
  }
  const kiz = ease(seg(t, O.cocuk - .3, O.cocuk + .4));
  return { ...P, govde: 14, bas: 22 - 6 * kiz, boyun: 6, yuzYon: .3, bakisY: .8, nefes: .35,
    kolSagIK: 1, kolSagHX: 470, kolSagHY: 1060, kolSagBukum: 1, kolSolIK: 1, kolSolHX: 440, kolSolHY: 1066, kolSolBukum: 1,
    d_uzgun: .8 * (1 - kiz), d_kizgin: .5 * kiz, d_dusunceli: .3 };
}
function adamOfis(g, t, boil) {
  const a = gorun(t, 0, T[2]) + (t >= SH.ofis2 - .2 ? gorun(t, SH.ofis2, T[11]) : 0);
  if (a <= 0) return;
  const poz = takip(s => duyguyuIsle(ofisPoz(Math.max(0, s))), t);
  g.save(); g.globalAlpha = Math.min(1, a);
  const J = drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t });
  if (t >= O.telAl) {
    const ofis2 = t >= SH.ofis2 - .5;
    telefon(g, J.elSag, ofis2 ? 90 : -20 + 20 * (1 - ease(seg(t, O.telAl, O.telAl + .6))), ofis2 ? .2 : 1);
  }
  g.restore();
}
// düşünce balonundaki çocuk: kollar kavuşuk, küs
function cocuk(g, t, boil) {
  const a = ease(seg(t, O.balon + .3, O.balon + 1)) * (1 - ease(seg(t, T[11] - .4, T[11])));
  if (a <= 0) return;
  const kiz = ease(seg(t, O.cocuk - .2, O.cocuk + .4));
  const poz = duyguyuIsle({ ...DEFAULT, x: 600, y: 560, yereBas: 1, olcek: .3, kalinlik: 15, yuzYon: lerp(-.2, -.6, kiz), bakisY: .2,
    kolSolOmuz: -30, kolSolDirsek: -115, kolSagOmuz: 30, kolSagDirsek: 115, bas: -8 * kiz,
    d_uzgun: .6 * (1 - kiz), d_kizgin: .9 * kiz });
  g.save(); g.globalAlpha = a; drawIskelet(g, poz, { seed: boil, t }); g.restore();
}

// ---------------- Jung (Bollingen) ----------------
function jungX(t) {
  if (t >= SH.gol2 - .3) return 300;
  const L = [[SH.gol1, -80], [O.kule1 - .3, 400], [O.kule1 + 1.6, 400], [O.kuyu - .5, 250], [O.odun - .4, 250], [O.odun + .2, 400], [T[14] + .5, 400], [T[15], 330]];
  if (t <= L[0][0]) return L[0][1];
  for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], (t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]));
  return L[L.length - 1][1];
}
function jungPoz(t) {
  const x = jungX(t), dx = (jungX(t + .05) - x) / .05, yur = cl(Math.abs(dx) / 60), yon = dx < -1 ? -1 : 1;
  const tasi = t < O.kule1 + .6 ? 1 : 0;
  const kuyu = ease(seg(t, O.kuyu - .2, O.kuyu + .2)) * (1 - ease(seg(t, O.odun - .6, O.odun - .3)));
  const odun = ease(seg(t, O.odun + .1, O.odun + .3)) * (1 - ease(seg(t, T[14], T[14] + .4)));
  const yas = ease(seg(t, O.emma - .3, O.seksen + .5));
  const yas2 = t >= SH.gol2 - .3 ? 1 : yas;
  const uz = ease(seg(t, O.emma - .2, O.emma + .6)) * (1 - ease(seg(t, O.orta - .4, O.orta + .3)));
  const bak = ease(seg(t, O.orta - .3, O.orta + .3)), anla = ease(seg(t, O.anla - .3, O.anla + .4));
  const cek = Math.sin((t - O.kuyu) * 5) * kuyu, sal = Math.sin((t - O.odun) * 6);
  let P = { ...DEFAULT, x, y: FLOOR, yereBas: 1, olcek: .74, kalinlik: 12, nefes: lerp(.6, .35, yas2), nefesHiz: lerp(.25, .18, yas2),
    yuzYon: t >= SH.gol2 - .3 ? .7 : yon * .65, bakisX: .5, bakisY: lerp(.2, -.5, bak) + .3 * uz,
    govde: 10 * tasi + 12 * yas2 + 8 * uz - 6 * bak, bas: 8 * uz - 10 * bak + 6 * yas2,
    kolSolIK: Math.max(tasi, kuyu), kolSolHX: tasi ? x + 20 : 205, kolSolHY: tasi ? FLOOR - 360 : 1090 + 40 * cek, kolSolBukum: -1,
    kolSagIK: Math.max(tasi, kuyu, odun), kolSagHX: tasi ? x + 80 : kuyu ? 205 : x + 60 + 40 * sal, kolSagHY: tasi ? FLOOR - 360 : kuyu ? 1120 - 40 * cek : 1000 - 120 * Math.max(0, sal), kolSagBukum: 1,
    d_dusunceli: .5 * (1 - yas) + .4 * bak * (1 - anla), d_uzgun: .8 * uz, d_saskin: .5 * anla * (1 - seg(t, O.anla + 1, O.anla + 2)), d_mutlu: .5 * seg(t, O.anla + .8, O.anla + 2) + (t >= SH.gol2 - .3 ? .5 : 0) };
  if (yur > .05) P = yuru(P, x / 60, yur, yon);
  return P;
}
function jung(g, t, boil) {
  const a = (t < T[19] + .5 ? gorun(t, SH.gol1, T[19]) : 0) + (t >= SH.gol2 - .2 ? gorun(t, SH.gol2, SH.ev) : 0);
  if (a <= 0) return;
  const poz = takip(s => duyguyuIsle(jungPoz(Math.max(0, s))), t);
  g.save(); g.globalAlpha = Math.min(1, a);
  const J = drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t });
  gozluk(g, J, poz.yuzYon); pipo(g, J, poz.yuzYon, t);
  if (t > O.emma - .5 || t >= SH.gol2 - .3) { g.save(); g.globalAlpha *= t >= SH.gol2 - .3 ? 1 : ease(seg(t, O.emma - .3, O.seksen + .5)); sacBeyaz(g, J); g.restore(); }
  if (t < O.kule1 + .6) tas(g, [(J.elSol[0] + J.elSag[0]) / 2, (J.elSol[1] + J.elSag[1]) / 2]);
  const odun = seg(t, O.odun + .1, O.odun + .3) * (1 - seg(t, T[14], T[14] + .4));
  if (odun > 0) balta(g, J.elSag, 20 - 70 * Math.max(0, Math.sin((t - O.odun) * 6)));
  g.restore();
}

// ---------------- adam: akşam, kiradaki ev ----------------
const KAPI_X = 660, CIZGI_Y = 680, KX0 = 600, KX1 = 720;
function evPoz(t) {
  const [w0, w1] = O.yur, x = lerp(-90, KAPI_X, ease(seg(t, w0, w1)));
  const yasla = ease(seg(t, w1 - .2, O.yasla + .6));
  const al = ease(seg(t, O.kalem - .3, O.kalem + .4)), kalk = ease(seg(t, O.ciz[0] - .9, O.ciz[0] - .1));
  const f = seg(t, ...O.ciz), bit = ease(seg(t, O.ciz[1] + .3, O.ciz[1] + 1.2));
  let Q = { ...DEFAULT, x, y: FLOOR, yereBas: 1, olcek: .8, kalinlik: 12, nefes: .55, nefesHiz: .22,
    yuzYon: lerp(.7, 0, yasla), bakisX: lerp(.6, 0, yasla), bakisY: lerp(.2, -.2, yasla) - .4 * kalk * (1 - bit),
    govde: -4 * yasla, bas: -6 * yasla - 6 * kalk * (1 - bit),
    kolSagIK: Math.max(al, kalk) * (1 - bit * .8), kolSagHX: kalk > 0 ? lerp(x + 70, lerp(KX0, KX1, f) + 8, kalk) : x + 70, kolSagHY: kalk > 0 ? lerp(1000, CIZGI_Y + 40, kalk) : 1000, kolSagBukum: 1, kolSagUzanti: 40 * kalk,
    d_dusunceli: .6 * (1 - kalk), d_uzgun: .3 * (1 - yasla), d_mutlu: .7 * bit };
  if (t > w0 && t < w1) Q = yuru(Q, (x + 90) / 95, 1 - seg(t, w1 - .3, w1), 1);
  return Q;
}
function adamEv(g, t, boil) {
  if (t < SH.ev - .1) return;
  const poz = takip(s => duyguyuIsle(evPoz(Math.max(SH.ev, s))), t);
  g.save(); g.globalAlpha = gorun(t, SH.ev, null);
  const J = drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t });
  if (t > O.kalem - .1) { const kalk = ease(seg(t, O.ciz[0] - .9, O.ciz[0] - .1)); kalem(g, J.elSag, lerp(30, -70, kalk)); }
  g.restore();
}

// ---------------- kare ----------------
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1), boil = 0;   // çizgi titremesi kapalı (Mehmet, 2026-12-19)
  g.drawImage(await arka(i), 0, 0);
  g.save(); g.translate(0, OY);
  adamOfis(g, t, boil); cocuk(g, t, boil); jung(g, t, boil); adamEv(g, t, boil);
  g.restore();
  if (t < O.kapak[1] || t > DUR - 1.4) { g.save(); g.globalAlpha = t < O.kapak[1] ? 1 - ease(seg(t, O.kapak[0], O.kapak[1])) : ease(seg(t, DUR - 1.4, DUR - .3)); g.drawImage(await arka(i), 0, 0); g.restore(); }   // kapak + kanca karakterlerin üstünde
}
