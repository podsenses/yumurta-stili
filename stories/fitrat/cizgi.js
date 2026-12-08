// Fıtrat — karakter katmanı (eklemli iskelet, Ressam/Hükümdar stili). Arka plan ve altyazı: kaynak/render.py (arka/%05d.jpg).
// Karakter anlatıcı değil, hikâyeyi yaşar; ağzı kapalı, ses iç ses gibi akar.
//   ofis  (grup 1-2)  uymayan iş: kare takozu yuvarlak deliğe bastırır, ter, terini siler, başı düşer; yumruk, baş ellerde, pencere, ayna
//   bahçe (grup 3)    yürürken duraksar, toprağa saplı küreği fark eder, alır, akıcı kazar; çiçekler açar
//   tepe  (grup 4)    eller durur, derin nefes, başında ışık; başını kaldırır, ufka uzanan yol çizilir
//   yol   (grup 5)    dikleşir; omuzları düşer (güneş bulutlanır); gülümser; ışıyan taşlarda kararlı yürür
// Karakterin katmanı g.translate(0, OY) içinde çizilir; sahne noktaları render.py ile aynı düzlemde.
import { drawIskelet as _cizIskelet, inkLine, solve, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguAnahtar, duyguyuIsle as _dI } from '/engine/src/duygu.js';
// Titreme yok (Mehmet 2026-12-08): iskelet çizgisi sabit (titreme 0), tohum sabit; ?kaynama=1 eski kaynayan çizgi
const KAYNAMA = new URLSearchParams(location.search).get('kaynama') === '1';
const drawIskelet = (g, p, o) => _cizIskelet(g, KAYNAMA ? p : { ...p, titreme: 0 }, o);
const duyguyuIsle = P => ({ ..._dI(P), agiz: 0 });          // ağız hep kapalı (iç ses)
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'fitrat', FPS = S.FPS, DUR = S.DUR;
const { T, C, E, OY, FLOOR, EV, TAKOZ, KUREK, SAKSI } = S;
const O = EV.ofis, BA = EV.bahce, TE = EV.tepe, YO = EV.yol;
const GOLD = '#cda037', RED = '#c85042', STEEL = '#8d99a5', WOOD = '#966c46';
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const an = (L, t) => { if (t <= L[0][0]) return L[0][1]; for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], ease((t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]))); return L[L.length - 1][1]; };
const rng = seed => { let s = (Math.abs(Math.floor(seed)) * 7919 + 13) % 2147483647 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };
const R = Math.PI / 180;
// sahne görünürlüğü: render.py sahneleri 0.5 sn karıştırır, karakter de aynı anda solar
const gorun = (t, a, b) => (a <= 0 ? 1 : ease(seg(t, a, a + .5))) * (b == null ? 1 : 1 - ease(seg(t, b, b + .5)));

const DK = duyguAnahtar((S.DUYGU || []).filter(([, d]) => d !== 'notr').map(([t, d]) => [t - .3, d, .85]), .6);
const duygular = t => Object.fromEntries(Object.entries(DK).map(([k, L]) => [k, an(L, t)]));
const BOY = { olcek: .74, kalinlik: 13, yereBas: 1, y: FLOOR };

// eller başın iki yanına (baş ellerin arasında): başın yeri iskeletten hesaplanır
function elBasa(P, m) {
  if (m <= 0) return P;
  const s = P.olcek, j = solve(P).J, oy = P.y - Math.max(j.bilekSol[1], j.bilekSag[1], j.ayakUcuSol[1], j.ayakUcuSag[1]) * s;
  const b = [P.x + j.bas[0] * s, oy + j.bas[1] * s], r = 62 * s;
  return { ...P, kolSagIK: Math.max(P.kolSagIK, m), kolSagHX: lerp(P.kolSagHX, b[0] + r, m), kolSagHY: lerp(P.kolSagHY, b[1] + 6, m), kolSagBukum: 1,
    kolSolIK: Math.max(P.kolSolIK, m), kolSolHX: lerp(P.kolSolHX, b[0] - r, m), kolSolHY: lerp(P.kolSolHY, b[1] + 6, m), kolSolBukum: -1 };
}

// ---------------- ofis ----------------
const ofX = t => lerp(-140, 470, ease(seg(t, ...O.yuru)));
const itme = t => { const u = seg(t, ...O.it); return u > 0 && u < 1 ? Math.max(0, Math.sin(u * Math.PI * 5)) : 0; };
function ofisPoz(t) {
  const x = ofX(t), v = (ofX(t + .05) - ofX(t - .05)) / .1, it = itme(t);
  const tut = ease(seg(t, O.it[0] - .4, O.it[0])) * (1 - ease(seg(t, O.terSil[0] - .2, O.terSil[0] + .2)));
  const silme = Math.sin(seg(t, ...O.terSil) * Math.PI);
  const egil = ease(seg(t, ...O.egil)) * (1 - ease(seg(t, O.yumruk - .35, O.yumruk)));
  const yum = ease(seg(t, O.yumruk - .1, O.yumruk + .25)) * (1 - ease(seg(t, O.kafa - .3, O.kafa)));
  const kafa = ease(seg(t, O.kafa - .15, O.kafa + .35)) * (1 - ease(seg(t, O.pencere - .3, O.pencere + .1)));
  const pen = ease(seg(t, O.pencere - .2, O.pencere + .5)) * (1 - ease(seg(t, O.ayna - .3, O.ayna + .1)));
  const ayn = ease(seg(t, O.ayna - .2, O.ayna + .4)), cev = ease(seg(t, O.cevir, O.cevir + .35));
  const yorgun = 1 - .5 * ease(seg(t, O.it[0], O.it[0] + .5));
  const P = { ...DEFAULT, ...BOY, x: x - 90 * ayn, nefes: .7, nefesHiz: .22,
    govde: 6 * yorgun + 8 * it * tut + 12 * egil - 3 * pen + 4 * kafa, boyun: 10 * yorgun + 14 * egil + 12 * kafa - 8 * pen,
    bas: 4 * yorgun + 10 * egil + 6 * kafa - 8 * pen,
    // pencere sol üstte, ayna solda: bakış oraya döner; aynadan öfkeyle sağa çevrilir
    yuzYon: lerp(.6, .1, kafa) - .9 * pen - 1.3 * ayn * (1 - cev) + .7 * cev * ayn, bakisX: .6 - .9 * pen - 1.4 * ayn * (1 - cev) + .5 * cev * ayn,
    bakisY: .5 * egil + .6 * kafa - .6 * pen,
    kolSolOmuz: 14 + 26 * yum, kolSolDirsek: -10 - 125 * yum, kolSagOmuz: -14 - 26 * yum, kolSagDirsek: 10 + 125 * yum,
    kolSagIK: tut, kolSagHX: TAKOZ[0] - 30 + 14 * it, kolSagHY: TAKOZ[1] - 10, kolSagBukum: 1,
    kolSolIK: Math.max(tut, silme), kolSolHX: lerp(TAKOZ[0] - 52 + 14 * it, x + 40, silme), kolSolHY: lerp(TAKOZ[1] + 12, FLOOR - 440, silme), kolSolBukum: -1,
    ...duygular(t), d_dusunceli: 0 };
  return elBasa(yuru(P, (x + 140) / 92, cl(Math.abs(v) / 260) * .8, 1), kafa);
}
function takoz(g, t, boil) {                                    // kare takoz, yuvarlak deliğe bastırılır ama girmez
  const it = itme(t), r = rng(boil + 4), x = TAKOZ[0] + 14 * it + it * 2 * Math.sin(t * 60), y = TAKOZ[1];
  g.save(); g.translate(x, y); g.rotate(-.04 + .05 * it);
  g.save(); g.globalAlpha *= .85; g.fillStyle = RED; g.fillRect(-34, -34, 68, 68); g.restore();
  inkLine(g, [[-34, -34], [34, -34], [34, 34], [-34, 34], [-34, -34]], 6, 1, r);
  g.restore();
  if (it > .6) for (const a of [-.5, 0, .5]) inkLine(g, [[x + 50 + 8 * Math.cos(a), y - 20 + 26 * Math.sin(a)], [x + 70 + 12 * Math.cos(a), y - 20 + 36 * Math.sin(a)]], 4, .5, r);
}
function ter(g, J, a) {                                          // alında ter damlası
  if (a <= .02) return; const [x, y] = J.bas, s = J.olcek;
  g.save(); g.globalAlpha *= a; g.fillStyle = '#9fc6ea'; g.strokeStyle = INK; g.lineWidth = 4;
  const x0 = x + 50 * s, y0 = y - 40 * s + (1 - a) * 8;
  g.beginPath(); g.moveTo(x0, y0); g.quadraticCurveTo(x0 + 16 * s, y0 + 26 * s, x0 + 3 * s, y0 + 32 * s); g.quadraticCurveTo(x0 - 12 * s, y0 + 26 * s, x0, y0); g.fill(); g.stroke();
  g.restore();
}
function ofis(g, t, boil) {
  const al = gorun(t, 0, T[2]); if (al <= 0) return;
  g.save(); g.globalAlpha = al * ease(seg(t, .3, 1.1));
  takoz(g, t, boil);
  const p = takip(s => duyguyuIsle(ofisPoz(Math.max(0, s))), t), n = ofisPoz(t);
  for (const k of ['kolSagHX', 'kolSagHY', 'kolSolHX', 'kolSolHY']) p[k] = n[k];
  const J = drawIskelet(g, p, { seed: boil + 1, t });
  ter(g, J, ease(seg(t, O.ter - .3, O.ter)) * (1 - ease(seg(t, O.terSil[0] + .3, O.terSil[1]))));
  g.restore();
}

// ---------------- bahçe ----------------
const baX = t => lerp(-160, 450, ease(seg(t, ...BA.yuru)));
function bahcePoz(t) {
  const x = baX(t), v = (baX(t + .05) - baX(t - .05)) / .1;
  const fark = ease(seg(t, BA.fark - .2, BA.fark + .4)), al = ease(seg(t, ...BA.al)), kaz = seg(t, ...BA.kaz), kazar = kaz > 0 && kaz < 1 ? 1 : 0;
  const ph = (t - BA.kaz[0]) * 2 * Math.PI * .9, cx = lerp(690, 900, .5 + .5 * Math.sin((t - BA.kaz[0]) * .7 - 1.4));
  const kalk = ease(seg(t, BA.al[1], BA.al[1] + .5)), basla = ease(seg(t, BA.kaz[0], BA.kaz[0] + .6));
  const hx = lerp(lerp(KUREK[0] - 6, x + 110, kalk), cx + 40 * Math.cos(ph), basla);
  const hy = lerp(lerp(KUREK[1] - 70, 1040, kalk), SAKSI[2] - 40 + 30 * Math.sin(ph), basla);
  const nes = Math.max(0, Math.sin(ph * 2)) * seg(t, BA.cicek0, BA.cicek0 + .5);
  const P = { ...DEFAULT, ...BOY, x, nefes: .6, nefesHiz: .26,
    govde: 4 + 10 * fark * (1 - al) + 16 * al * (1 - kalk) + 8 * kazar * (.6 + .4 * Math.sin(ph)) - 3 * nes,
    boyun: 10 * fark * (1 - al), bas: 6 * fark - 4 * nes,
    yuzYon: .6, bakisX: .6, bakisY: lerp(.1, .7, fark) * (1 - .6 * kazar),
    kolSagIK: Math.max(al, ease(seg(t, BA.al[0] - .4, BA.al[0]))), kolSagHX: hx, kolSagHY: hy, kolSagBukum: 1,
    kolSolOmuz: 14 + 30 * nes, kolSolDirsek: -8 - 40 * nes,
    ...duygular(t), d_dusunceli: 0 };
  return yuru(P, (x + 160) / 92, cl(Math.abs(v) / 260), 1);
}
function kurek(g, uc, aci, boil, s = 1) {                       // bahçe küreği: uc = ağzın ucu, aci = ağızdan sapa yön (derece)
  const r = rng(boil + 7), d = [Math.sin(aci * R), -Math.cos(aci * R)], n = [-d[1], d[0]];
  const p = k => [uc[0] + d[0] * k * s, uc[1] + d[1] * k * s], q = (k, w) => [p(k)[0] + n[0] * w * s, p(k)[1] + n[1] * w * s];
  g.save(); g.fillStyle = STEEL; g.beginPath(); g.moveTo(...p(0)); g.lineTo(...q(34, 18)); g.lineTo(...q(46, 14)); g.lineTo(...q(46, -14)); g.lineTo(...q(34, -18)); g.closePath(); g.fill(); g.restore();
  inkLine(g, [p(0), q(34, 18), q(46, 14), q(46, -14), q(34, -18), p(0)], 5, .6, r);
  inkLine(g, [p(46), p(96)], 11, .5, r, WOOD); inkLine(g, [p(46), p(96)], 3, .4, r);
}
// eldeki kürek: el sapın ortasında, ağız ön kolun devamında
function eldeKurek(g, J, boil, salla = 0) {
  const a = J.kolSagAltAci + salla, d = [Math.sin(a * R), -Math.cos(a * R)], uc = [J.elSag[0] + d[0] * 72, J.elSag[1] + d[1] * 72];
  kurek(g, uc, a + 180, boil);
}
function bahce(g, t, boil) {
  const al = gorun(t, T[2], T[3]); if (al <= 0) return;
  g.save(); g.globalAlpha = al;
  const p = takip(s => duyguyuIsle(bahcePoz(Math.max(T[2] - 1, s))), t), n = bahcePoz(t);
  p.kolSagHX = n.kolSagHX; p.kolSagHY = n.kolSagHY;
  if (t < BA.al[0] + .3) {                                   // toprağa saplı kürek; fark edilince parıldar
    kurek(g, KUREK, -25, boil);
    const pr = ease(seg(t, BA.fark - .3, BA.fark + .3)) * (.6 + .4 * Math.sin(t * 8)), r = rng(boil + 11);
    if (pr > .05) for (let i = 0; i < 6; i++) { const a = i * 1.05; g.save(); g.globalAlpha *= pr; inkLine(g, [[KUREK[0] + 20 + 60 * Math.cos(a), KUREK[1] - 60 + 60 * Math.sin(a)], [KUREK[0] + 20 + 80 * Math.cos(a), KUREK[1] - 60 + 80 * Math.sin(a)]], 4, .4, r, GOLD); g.restore(); }
  }
  const J = drawIskelet(g, p, { seed: boil + 1, t });
  if (t >= BA.al[0] + .3) eldeKurek(g, J, boil, 20 * Math.sin((t - BA.kaz[0]) * 5.6) * seg(t, BA.kaz[0], BA.kaz[0] + .6));
  g.restore();
}

// ---------------- tepe ----------------
function tepePoz(t) {
  const nf = Math.sin(seg(t, ...TE.nefes) * Math.PI), bak = ease(seg(t, TE.bak, TE.bak + .8)), dur = ease(seg(t, TE.dur - .3, TE.dur + .4));
  const ph = (t - T[3]) * 2 * Math.PI * .9 * (1 - dur);
  return { ...DEFAULT, ...BOY, x: 380, nefes: .5, nefesHiz: .22,
    govde: 6 * (1 - dur) - 5 * nf - 3 * bak, boyun: -6 * bak, bas: -10 * bak - 4 * nf,
    kolSolOmuz: 14 + 18 * nf, kolSagOmuz: -14 - 18 * nf - 40 * (1 - dur), kolSagDirsek: 8 + 50 * (1 - dur) + 20 * Math.sin(ph) * (1 - dur),
    yuzYon: .55 + .15 * bak, bakisX: .6, bakisY: lerp(.2, -.75, bak), goz: 1 - .9 * nf * (1 - bak),
    ...duygular(t), d_dusunceli: an([[T[3] - .3, 0], [C[3][0] + 1.2, 0], [C[3][1], .5], [TE.bak, 0]], t) };
}
function isik(g, J, t, boil) {                                   // başın çevresinde ışık çizgileri (aydınlanma)
  const a = ease(seg(t, TE.isik - .2, TE.isik + .6)) * (1 - .6 * ease(seg(t, TE.isik + 1.5, TE.isik + 3))); if (a <= .02) return;
  const [x, y] = J.bas, r = rng(boil + 13);
  g.save(); g.globalAlpha *= a;
  for (let i = 0; i < 12; i++) { const q = i * .5236 + t * .3, r0 = 72 + 6 * Math.sin(t * 3 + i), r1 = r0 + 34; inkLine(g, [[x + Math.cos(q) * r0, y + Math.sin(q) * r0], [x + Math.cos(q) * r1, y + Math.sin(q) * r1]], 5, .5, r, GOLD); }
  g.restore();
}
function tepe(g, t, boil) {
  const al = gorun(t, T[3], T[4]); if (al <= 0) return;
  g.save(); g.globalAlpha = al;
  const J = drawIskelet(g, takip(s => duyguyuIsle(tepePoz(Math.max(T[3] - 1, s))), t), { seed: boil + 1, t });
  eldeKurek(g, J, boil);
  isik(g, J, t, boil);
  g.restore();
}

// ---------------- yol ----------------
function yolX(t) {                                               // render.py yol_x ile aynı
  let x = lerp(YO.x0, YO.x0 + 50, ease(seg(t, C[4][1] + .3, C[4][2])));
  if (t > YO.yuru[0]) x += (t - YO.yuru[0]) * YO.hiz * ease(seg(t, YO.yuru[0], YO.yuru[0] + .6));
  return x;
}
function yolPoz(t) {
  const x = yolX(t), v = (yolX(t + .05) - yolX(t - .05)) / .1, dus = ease(seg(t, ...YO.dus)) * (1 - ease(seg(t, YO.gul - .4, YO.gul + .3)));
  const dik = ease(seg(t, ...YO.dik)), kar = ease(seg(t, YO.gul, YO.gul + .6));
  const P = { ...DEFAULT, ...BOY, x, nefes: .55, nefesHiz: .25,
    govde: 6 * (1 - dik) - 3 * dik + 10 * dus - 2 * kar, boyun: 14 * dus, bas: 8 * dus - 5 * kar,
    kolSolOmuz: 14 - 6 * dus, kolSagOmuz: -14 + 6 * dus,
    yuzYon: .55, bakisX: .6, bakisY: .5 * dus - .2 * kar, ...duygular(t) };
  return yuru(P, (x - YO.x0) / 92, cl(Math.abs(v) / 200) * (1 - .4 * dus), 1);
}
function yol(g, t, boil) {
  const al = gorun(t, T[4]); if (al <= 0) return;
  g.save(); g.globalAlpha = al * (1 - .85 * seg(t, DUR - 1, DUR - .2));
  drawIskelet(g, takip(s => duyguyuIsle(yolPoz(Math.max(T[4] - 1, s))), t), { seed: boil + 1, t });
  g.restore();
}

// ---------------- kare ----------------
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1), boil = KAYNAMA ? Math.floor(t * 8) : 0;   // titreme yok: çizgiler her karede aynı
  g.drawImage(await arka(i), 0, 0);
  g.save(); g.translate(0, OY);
  ofis(g, t, boil); bahce(g, t, boil); tepe(g, t, boil); yol(g, t, boil);
  g.restore();
}
