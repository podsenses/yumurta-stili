// Tel Anne — karakter katmanı (eklemli iskelet). Arka plan, eşyalar ve altyazı: kaynak/render.py (arka/%05d.jpg).
// Karakterler anlatıcı değil, hikâyeyi yaşar; ağızlar kapalı, ses iç ses gibi akar.
//   kapi  (g1-3)    anne kapının altından sızan mavi ışığa bakar; her hediyeyi sayarken eli yığına uzanır
//   oda   (g4, 14)  çocuk yatağın kenarında, parlayan tableti göğsüne bastırmış; ikinci kez ekranın ışığı bez gibi yumuşar
//   kafes (g5-11)   Harlow not alır; yavru tel anneden emer, bez anneye sarılır; oyuncak korkutunca süte değil beze koşar
//   punch (g12-13)  telefon ekranında yavru Punch peluş orangutana sarılı
//   kapi  (g15-16)  anne düşünür: balondaki küçük kıza kimse sarılmıyor; balon silinir
//   oda   (g17-20)  anne kapıda, gölgesi çocuğa uzanır; parmağıyla emreder; sonra gidip yanına oturur ve sarılır, çocuk döner
import { drawIskelet, inkLine, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguyuIsle as _dI } from '/engine/src/duygu.js';
const duyguyuIsle = P => ({ ..._dI(P), agiz: 0 });          // ağız hep kapalı (iç ses)
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'tel-anne', FPS = S.FPS, DUR = S.DUR;
const { T, C, E, OY, FLOOR, OLAY: O } = S;
const BLUE = '#2f6db5', BROWN = '#6b4a32', CLOTH = '#e2c4a0';
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const an = (L, t) => { if (t <= L[0][0]) return L[0][1]; for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], ease((t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]))); return L[L.length - 1][1]; };
const anL = (L, t) => { if (t <= L[0][0]) return L[0][1]; for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], (t - L[i - 1][0]) / (L[i][0] - L[i - 1][0])); return L[L.length - 1][1]; };
const rng = seed => { let s = (Math.abs(Math.floor(seed)) * 7919 + 13) % 2147483647 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };
const R = Math.PI / 180;
const gorun = (t, a, b) => (a <= 0 ? 1 : ease(seg(t, a, a + .5))) * (b == null ? 1 : 1 - ease(seg(t, b, b + .5)));
const tepe = (t, s, a = .35, b = .9) => ease(seg(t, s - a, s)) * (1 - ease(seg(t, s + b, s + b + .5)));   // s anında uzan, sonra geri çek
const [P_ODA1, P_KAFES, P_ODA2, P_KAPI2, P_ODA3] = O.pencere;
const OTUR = { bacakSolKalca: -90, bacakSagKalca: -86, bacakSolDiz: 90, bacakSagDiz: 86, ayakSol: -180, ayakSag: 0 };
const AYAK = { bacakSolKalca: 10, bacakSagKalca: -10, bacakSolDiz: 0, bacakSagDiz: 0, ayakSol: 0, ayakSag: 0 };
const bacak = k => Object.fromEntries(Object.keys(OTUR).map(p => [p, lerp(AYAK[p], OTUR[p], k)]));

// ---------------- eşyalar ----------------
function topuz(g, J, yuz) {                                // annenin saç topuzu
  const s = J.olcek; g.save(); g.translate(...J.bas); g.rotate(J.basAci * R);
  g.scale(s, s); g.beginPath(); g.arc(-yuz * 30, -72, 30, 0, 6.29); g.fillStyle = '#5a463a'; g.fill(); g.strokeStyle = INK; g.lineWidth = 6; g.stroke(); g.restore();
}
function etek(g, J, a = 1) {
  if (a <= 0) return; const s = J.olcek, k = J.kalca, o = J.omuz, m = [lerp(k[0], o[0], .25), lerp(k[1], o[1], .25)];
  g.save(); g.globalAlpha *= a; g.beginPath(); g.moveTo(m[0] - 34 * s, m[1]); g.lineTo(m[0] + 34 * s, m[1]); g.lineTo(k[0] + 82 * s, k[1] + 120 * s); g.lineTo(k[0] - 82 * s, k[1] + 120 * s); g.closePath();
  g.fillStyle = '#b5584a'; g.fill(); g.strokeStyle = INK; g.lineWidth = 7 * s; g.lineJoin = 'round'; g.stroke(); g.restore();
}
function kulak(g, J, yuz) {                                 // yavru maymun: yanlarda kulaklar, ten rengi yüz maskesi
  const s = J.olcek; g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.scale(s, s);
  for (const sd of [-1, 1]) { g.beginPath(); g.arc(sd * 72 + yuz * 10, -6, 24, 0, 6.29); g.fillStyle = '#c9a47e'; g.fill(); g.strokeStyle = BROWN; g.lineWidth = 7; g.stroke(); }
  g.restore();
}
function kuyruk(g, J, yon, t) {
  const s = J.olcek, k = J.kalca, w = Math.sin(t * 2.3) * 20;
  g.strokeStyle = BROWN; g.lineWidth = 11 * s * 1.6; g.lineCap = 'round'; g.beginPath(); g.moveTo(...k);
  g.bezierCurveTo(k[0] - yon * 90 * s, k[1] + 40 * s, k[0] - yon * (170 + w) * s, k[1] - 40 * s, k[0] - yon * (120 + w) * s, k[1] - 130 * s); g.stroke();
}
function gozluk(g, J, yuz) {
  g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); const sx = 1 - .35 * Math.abs(yuz);
  g.strokeStyle = INK; g.lineWidth = 5;
  for (const sd of [-1, 1]) { g.beginPath(); g.arc(sd * 21 * sx + yuz * 24, -14, 17, 0, 6.29); g.stroke(); }
  g.beginPath(); g.moveTo(-4 * sx + yuz * 24, -16); g.lineTo(4 * sx + yuz * 24, -16); g.stroke(); g.restore();
}
function pano(g, el) {                                     // Harlow'un not panosu
  g.save(); g.translate(el[0] + 10, el[1] - 30); g.rotate(-.2);
  g.fillStyle = '#c9a571'; g.strokeStyle = INK; g.lineWidth = 5; g.fillRect(-35, -45, 70, 90); g.strokeRect(-35, -45, 70, 90);
  g.fillStyle = '#f6f0e3'; g.fillRect(-26, -32, 52, 68); g.strokeStyle = 'rgba(43,38,34,.6)'; g.lineWidth = 3;
  for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(-20, -20 + i * 14); g.lineTo(20, -20 + i * 14); g.stroke(); }
  g.restore();
}
function orgu(g, J) {                                      // küçük kızın örgüleri
  g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.strokeStyle = INK; g.lineWidth = 9; g.lineCap = 'round';
  for (const sd of [-1, 1]) { g.beginPath(); g.moveTo(sd * 58, -20); g.quadraticCurveTo(sd * 95, 20, sd * 80, 70); g.stroke(); g.beginPath(); g.arc(sd * 80, 74, 9, 0, 6.29); g.fillStyle = '#b5584a'; g.fill(); }
  g.restore();
}
function tablet(g, c, ang, isik, t, halka = 0) {
  const f = isik * (.8 + .12 * Math.sin(t * 7.3) + .08 * Math.sin(t * 17.1));
  if (f > 0) { const gr = g.createRadialGradient(...c, 0, ...c, 260); gr.addColorStop(0, `rgba(120,170,225,${.5 * f})`); gr.addColorStop(1, 'rgba(120,170,225,0)'); g.fillStyle = gr; g.beginPath(); g.arc(...c, 260, 0, 6.29); g.fill(); }
  if (halka > 0) {                                          // ekranın ışığı bez gibi: yumuşak, havlu dokulu bir sarılma
    g.save(); g.globalAlpha *= halka; const rr = rng(3);
    g.beginPath(); for (let i = 0; i <= 40; i++) { const u = i / 40 * 6.283, r = 1 + .05 * Math.sin(u * 7 + t * 2); const p = [c[0] - 40 + Math.cos(u) * 170 * r, c[1] - 40 + Math.sin(u) * 220 * r]; i ? g.lineTo(...p) : g.moveTo(...p); }
    g.closePath(); g.fillStyle = 'rgba(226,196,160,.35)'; g.fill(); g.strokeStyle = 'rgba(160,120,80,.7)'; g.lineWidth = 7; g.stroke();
    g.strokeStyle = 'rgba(120,90,60,.45)'; g.lineWidth = 3;
    for (let i = 0; i < 18; i++) { const u = i * 2.4, r = 60 + (i * 37 % 120); g.beginPath(); g.arc(c[0] - 40 + Math.cos(u) * r, c[1] - 40 + Math.sin(u) * r * 1.2, 7, 3.6, 6); g.stroke(); }
    g.restore();
  }
  g.save(); g.translate(...c); g.rotate(ang * R);
  g.fillStyle = '#3c3a40'; g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.roundRect(-36, -52, 72, 104, 8); g.fill(); g.stroke();
  g.fillStyle = `rgba(150,195,240,${.35 + .65 * f})`; g.fillRect(-28, -44, 56, 88); g.restore();
}

// ---------------- anne ----------------
const ANNE_X = 380;
function annePoz(t) {
  const P = { ...DEFAULT, x: ANNE_X, y: FLOOR, yereBas: 1, olcek: .8, kalinlik: 12, nefes: .6, nefesHiz: .22, yuzYon: .6, bakisX: .6 };
  if (t < P_KAPI2 - 1) {                                    // kapı önü (gece)
    const H = O.hediye, uz = Math.max(...H.map(h => tepe(t, h)));
    const say = H.findIndex((h, i) => t < (H[i + 1] ?? 1e9)), hy = [FLOOR - 120, FLOOR - 150, FLOOR - 220, FLOOR - 300][Math.max(0, say)];
    return { ...P, bakisY: .5 - .4 * seg(t, H[0] - .5, H[0]), bas: 6,
      kolSolOmuz: 30, kolSolDirsek: 95,                     // kol önde kavuşuk gibi
      kolSagIK: uz, kolSagHX: 480, kolSagHY: hy, kolSagBukum: 1,
      d_dusunceli: t < T[1] ? .7 : 0, d_uzgun: t >= T[1] - .3 && t < T[2] ? .7 : 0, d_kizgin: t >= T[2] - .3 ? .45 : 0 };
  }
  if (t < P_ODA3 - .5) {                                    // anı: balondaki çocukluğuna bakar, hatırlayamaz
    const u = ease(seg(t, O.sil[0], O.sil[0] + .8));
    return { ...P, bakisX: .2, bakisY: -.8 * (1 - u) + .7 * u, bas: -8 * (1 - u) + 12 * u, yuzYon: .35,
      d_dusunceli: .9 * (1 - u), d_uzgun: .95 * u, nefes: .4 };
  }
  // oda: kapıda durur → emir → yürüyüp yanına oturur ve sarılır
  const [w0, w1] = O.yur3, x = lerp(185, 470, ease(seg(t, w0, w1))), ot = ease(seg(t, w1 - .1, O.otur)), sar = ease(seg(t, O.otur - .2, O.sarilma + .3));
  const emir = ease(seg(t, O.emir - .3, O.emir + .2)) * (1 - ease(seg(t, w0 - .3, w0 + .2)));
  let Q = { ...P, x, yuzYon: .7, bakisX: .5, bakisY: .3,
    kolSolOmuz: 30, kolSolDirsek: -82, kolSagOmuz: -30, kolSagDirsek: 82,      // eller belde
    kolSagIK: Math.max(emir, sar), kolSagHX: emir > sar ? 470 : 670, kolSagHY: emir > sar ? 820 : 930, kolSagBukum: 1,
    kolSolIK: sar, kolSolHX: 640, kolSolHY: 1000, kolSolBukum: 1,
    govde: 8 * sar, bas: 10 * sar,
    d_kizgin: .5 * emir, d_dusunceli: t < w0 ? .5 * (1 - emir) : 0, d_mutlu: .9 * sar, d_uzgun: 0 };
  if (t > w0 && t < w1) Q = yuru(Q, (x - 185) / 95, 1 - seg(t, w1 - .3, w1), 1);
  if (ot > 0) Q = { ...Q, ...bacak(ot), yereBas: ot > .5 ? 0 : 1, y: ot > .5 ? 1080 : FLOOR, baldirBoy: lerp(1, 1.45, ot) };
  return Q;
}
function anne(g, t, boil) {
  const a = gorun(t, 0, P_ODA1) + gorun(t, P_KAPI2, P_ODA3) + gorun(t, P_ODA3, null) * +(t >= P_ODA3);
  if (a <= 0) return;
  const poz = takip(s => duyguyuIsle(annePoz(Math.max(0, s))), t);
  g.save(); g.globalAlpha = Math.min(1, a) * (1 - .85 * seg(t, DUR - 1, DUR - .2));
  const ot = ease(seg(t, O.yur3[1] - .1, O.otur));
  const J = drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t });
  etek(g, J, 1 - ot); topuz(g, J, poz.yuzYon);
  g.restore();
}

// ---------------- çocuk ----------------
const COC_X = 660;
function cocukPoz(t) {
  const sar = ease(seg(t, O.sarilma - .1, O.sarilma + .7)), don = ease(seg(t, O.otur - .4, O.sarilma + .2));
  const golge = ease(seg(t, O.golge[0], O.golge[1])) * (1 - don);
  return { ...DEFAULT, ...OTUR, x: COC_X, y: 1080, yereBas: 0, olcek: .6, baldirBoy: 1.75, kalinlik: 12, nefes: .5, nefesHiz: .3,
    yuzYon: lerp(.6, -.7, don), bakisX: lerp(.4, -.6, don), bakisY: lerp(.6, 0, don),
    govde: lerp(18, -14, don) + 4 * golge, bas: lerp(12, -4, don), boyun: lerp(8, 0, don),
    kolSolIK: 1, kolSolHX: lerp(700, 560, sar), kolSolHY: lerp(955, 960, sar), kolSolBukum: 1,
    kolSagIK: 1, kolSagHX: lerp(712, 540, sar), kolSagHY: lerp(1030, 1010, sar), kolSagBukum: -1,
    d_uzgun: .55 * (1 - sar) + .3 * golge, d_mutlu: .95 * sar };
}
function cocuk(g, t, boil) {
  const a = gorun(t, P_ODA1, P_KAFES) + gorun(t, P_ODA2, P_KAPI2) + (t >= P_ODA3 ? gorun(t, P_ODA3, null) : 0);
  if (a <= 0) return;
  const poz = takip(s => duyguyuIsle(cocukPoz(Math.max(0, s))), t);
  g.save(); g.globalAlpha = Math.min(1, a) * (1 - .85 * seg(t, DUR - 1, DUR - .2));
  const birak = ease(seg(t, O.otur - .3, O.sarilma)), halka = t < P_KAPI2 + .5 ? ease(seg(t, O.halka - .2, O.halka + .8)) : 0;
  const c = [lerp(712, 830, birak), lerp(990, 1072, birak)];
  if (birak < 1) tablet(g, c, lerp(-14, 90, birak), 1 - .85 * birak, t, halka);
  drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t });
  if (birak >= 1) tablet(g, c, 90, .15, t);
  g.restore();
}

// ---------------- yavru maymun (kafes) ----------------
const TEL_X = 330, BEZ_X = 770;
function yavruX(t) {
  return anL([[O.yur1 - .6, 590], [O.yur1, 590], [O.yur1 + 1.4, 455], [O.yur2, 455], [O.yur2 + 1.6, 672], [O.gez, 672], [O.gez + .9, 595], [O.kork, 595], [O.kork + .45, 672]], t);
}
function yavruPoz(t) {
  const x = yavruX(t), dx = (yavruX(t + .05) - x) / .05, yur = cl(Math.abs(dx) / 80), yon = dx < -1 ? -1 : 1;
  const em = ease(seg(t, O.em - .4, O.em)) * (1 - ease(seg(t, O.yur2 - .2, O.yur2 + .2)));
  const sar = ease(seg(t, O.sar1 - .3, O.sar1)) * (1 - ease(seg(t, O.gez - .2, O.gez + .2))) + ease(seg(t, O.sar2 - .25, O.sar2));
  const kork = ease(seg(t, O.kork - .1, O.kork + .1)) * (1 - ease(seg(t, O.sar2 + .6, O.sar2 + 1.6)));
  const zip = Math.max(0, Math.sin(cl((t - O.kork) / .35) * Math.PI)) * 60;
  let yz = em > .1 ? -.75 : sar > .1 ? .75 : t > O.gez && t < O.kork ? -.4 : yon * .7;
  if (t > O.oyuncak && t < O.kork + .1) yz = -.7;
  let P = { ...DEFAULT, x, y: FLOOR - zip, yereBas: 1, olcek: .36, kalinlik: 15, nefes: .6, nefesHiz: .5, yuzYon: yz,
    uylukBoy: .8, baldirBoy: .8, govdeBoy: .85,
    govde: 18 * sar - 14 * em, bas: -10 * em + 8 * sar,
    kolSolIK: Math.max(em, sar), kolSolHX: em > sar ? TEL_X + 84 : BEZ_X - 70, kolSolHY: em > sar ? 1018 : 1090, kolSolBukum: -1,
    kolSagIK: Math.max(em, sar), kolSagHX: em > sar ? TEL_X + 92 : BEZ_X - 60, kolSagHY: em > sar ? 1036 : 1040, kolSagBukum: 1,
    d_mutlu: .9 * sar * (1 - kork), d_korkmus: kork, d_dusunceli: em * .4 };
  if (yur > .05) P = yuru(P, x / 55, yur, yon);
  return P;
}
function maymunCiz(g, poz, t, boil) {
  const J0 = drawIskelet(g, { ...poz, kalinlik: 0.01 }, { seed: boil, t, col: 'rgba(0,0,0,0)' });  // eklem yerleri (kulak/kuyruk arkada kalsın)
  kuyruk(g, J0, Math.sign(poz.yuzYon || 1), t); kulak(g, J0, poz.yuzYon);
  drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t, col: BROWN });
}
function yavru(g, t, boil) {
  const a = gorun(t, O.yur1 - .8, P_ODA1 > 0 ? T[11] - .1 : null);
  if (a <= 0 || t > T[11] + .5) return;
  const poz = takip(s => duyguyuIsle(yavruPoz(Math.max(0, s))), t);
  g.save(); g.globalAlpha = a; maymunCiz(g, poz, t, boil); g.restore();
}
// Punch: telefon ekranında peluş orangutana sarılı
function punchPoz(t) {
  const sal = Math.sin(t * 1.4);
  return { ...DEFAULT, x: 490, y: 1060, yereBas: 1, olcek: .38, kalinlik: 16, uylukBoy: .8, baldirBoy: .8, govdeBoy: .85, nefes: .6, nefesHiz: .45,
    yuzYon: .75, govde: 16 + 3 * sal, bas: 10 + 3 * sal,
    kolSolIK: 1, kolSolHX: 560, kolSolHY: 1000, kolSolBukum: -1, kolSagIK: 1, kolSagHX: 575, kolSagHY: 960, kolSagBukum: 1,
    d_mutlu: .5, d_uzgun: t > T[12] ? .3 : 0, gozMutlu: 0 };
}
function punch(g, t, boil) {
  const a = gorun(t, T[11], P_ODA2); if (a <= 0) return;
  const poz = takip(s => duyguyuIsle(punchPoz(Math.max(0, s))), t);
  g.save(); g.globalAlpha = a; maymunCiz(g, poz, t, boil); g.restore();
}

// ---------------- Harlow ----------------
function harlowPoz(t) {
  const yaz = Math.sin(t * 9) * 6 * seg(t, T[5] + 1, T[5] + 1.3);
  return { ...DEFAULT, x: 190, y: FLOOR, yereBas: 1, olcek: .78, kalinlik: 12, yuzYon: .55, bakisX: .5, bakisY: .3, nefes: .5,
    kolSolIK: 1, kolSolHX: 250, kolSolHY: 880, kolSolBukum: -1, kolSagIK: 1, kolSagHX: 262 + yaz, kolSagHY: 860 + yaz * .5, kolSagBukum: 1,
    bas: 8, d_dusunceli: .6 };
}
function harlow(g, t, boil) {
  const a = gorun(t, T[5] - .2, O.tel + .4); if (a <= 0) return;
  const poz = takip(s => duyguyuIsle(harlowPoz(Math.max(0, s))), t);
  g.save(); g.globalAlpha = a; const J = drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t }); gozluk(g, J, poz.yuzYon); pano(g, J.elSol); g.restore();
}

// ---------------- balondaki küçük kız ----------------
function kiz(g, t, boil) {
  const a = ease(seg(t, O.ani + .2, O.ani + 1)) * (1 - ease(seg(t, O.sil[0], O.sil[0] + 1.1)));
  if (a <= 0 || t > P_ODA3) return;
  const poz = { ...DEFAULT, x: 640, y: 540, yereBas: 1, olcek: .3, kalinlik: 14, yuzYon: -.2, bakisY: .6,
    kolSolOmuz: 26 + 8 * Math.sin(t * 1.3), kolSagOmuz: -26 - 8 * Math.sin(t * 1.3), kolSolDirsek: -10, kolSagDirsek: 10, d_uzgun: .8 };
  g.save(); g.globalAlpha = a; const J = drawIskelet(g, duyguyuIsle(poz), { seed: boil, t }); orgu(g, J); g.restore();
}

// ---------------- kare ----------------
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1), boil = 0;   // çizgi titremesi kapalı (Mehmet, 2026-12-19): her karede aynı kalem izi
  g.drawImage(await arka(i), 0, 0);
  g.save(); g.translate(0, OY);
  if (t >= T[4] - .1 && t < T[11] + .6) { harlow(g, t, boil); yavru(g, t, boil); }
  if (t >= T[11] - .1 && t < P_ODA2 + .6) punch(g, t, boil);
  cocuk(g, t, boil);
  anne(g, t, boil);
  kiz(g, t, boil);
  g.restore();
  if (t < O.kapak[1] || t > DUR - 1.4) { g.save(); g.globalAlpha = t < O.kapak[1] ? 1 - ease(seg(t, O.kapak[0], O.kapak[1])) : ease(seg(t, DUR - 1.4, DUR - .3)); g.drawImage(await arka(i), 0, 0); g.restore(); }   // kapak + kanca karakterlerin üstünde
}
