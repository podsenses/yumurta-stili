// Çember — karakter katmanı (eklemli iskelet). Arka plan, eşyalar ve altyazı: kaynak/render.py (arka/%05d.jpg).
// Karakterler anlatıcı değil, hikâyeyi yaşar; ağızlar kapalı, ses iç ses gibi akar.
//   mutfak    (g0-4, g29-31) kadın masada listesini yazar; sonda anahtar döner, başını kaldırmaz
//   sirakuza  (g9-17)        Arşimet tozun üstüne çember çizer; asker gelir; tozu elleriyle kapatır; geriye çember kalır
//   ayna      (g25)          parmakla gösterdiği adam, aynada kendisine dönüşür
import { drawIskelet, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguyuIsle as _dI } from '/engine/src/duygu.js';
const duyguyuIsle = P => ({ ..._dI(P), agiz: 0 });          // ağız hep kapalı (iç ses)
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'cember', FPS = S.FPS, DUR = S.DUR;
const { T, C, OY, FLOOR, OLAY: O } = S, SH = O.sahne;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const R = Math.PI / 180, gec = (t, a, s = .5) => ease(seg(t, a, a + s));
const gorun = (t, a, b) => (a <= 0 ? 1 : gec(t, a)) * (b == null ? 1 : 1 - gec(t, b));

// ---------------- eşyalar ----------------
const bas = (g, J, f) => { g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.scale(J.olcek, J.olcek); g.lineCap = 'round'; g.lineJoin = 'round'; f(); g.restore(); };
function sac(g, J, yuz) {
  bas(g, J, () => {
    g.strokeStyle = g.fillStyle = '#3c2c24'; g.lineWidth = 18; g.beginPath(); g.arc(0, 0, 70, Math.PI * 1.02, Math.PI * 1.98); g.stroke();
    const k = yuz >= 0 ? -1 : 1; g.lineWidth = 13;
    for (const s of [-1, 1]) { g.beginPath(); g.moveTo(s * 68, -8); g.quadraticCurveTo(s * 80, 30, s * 66, 74); g.stroke(); }
    g.beginPath(); g.arc(k * 40, -78, 24, 0, 6.29); g.fill();
  });
}
function kurukalem(g, el) {
  g.save(); g.translate(...el); g.rotate(24 * R); g.lineCap = 'butt'; g.strokeStyle = INK; g.lineWidth = 13; g.beginPath(); g.moveTo(0, 14); g.lineTo(0, -58); g.stroke();
  g.strokeStyle = '#e4b234'; g.lineWidth = 7; g.beginPath(); g.moveTo(0, 6); g.lineTo(0, -54); g.stroke(); g.restore();
}
function masa(g) {
  const y = 985; g.save(); g.lineJoin = 'round'; g.strokeStyle = INK; g.lineWidth = 7;
  g.fillStyle = '#a4744e'; g.beginPath(); g.rect(130, y + 24, 590, 70); g.fill(); g.stroke();
  for (const x of [160, 660]) { g.beginPath(); g.rect(x, y + 94, 30, FLOOR - y - 94); g.fill(); g.stroke(); }
  g.fillStyle = '#c08c60'; g.beginPath(); g.roundRect(105, y, 640, 28, 6); g.fill(); g.stroke();
  g.fillStyle = '#faf7ee'; g.lineWidth = 4; g.beginPath(); g.moveTo(330, y - 8); g.lineTo(560, y - 10); g.lineTo(566, y - 1); g.lineTo(324, y - 1); g.closePath(); g.fill(); g.stroke();
  // ince belli bardak
  const x = 640; g.fillStyle = 'rgba(164,74,34,.92)'; g.beginPath(); g.moveTo(x - 24, y - 72); g.quadraticCurveTo(x - 10, y - 42, x - 24, y - 10); g.lineTo(x + 24, y - 10); g.quadraticCurveTo(x + 10, y - 42, x + 24, y - 72); g.closePath(); g.fill();
  g.lineWidth = 4; g.beginPath(); g.moveTo(x - 28, y - 88); g.quadraticCurveTo(x - 10, y - 42, x - 26, y - 6); g.lineTo(x + 26, y - 6); g.quadraticCurveTo(x + 10, y - 42, x + 28, y - 88); g.stroke();
  g.beginPath(); g.ellipse(x, y - 3, 44, 5, 0, 0, 6.29); g.fillStyle = '#f2ead8'; g.fill(); g.stroke(); g.restore();
}

// kafanın içi kâğıt rengi: arkadaki deniz, duvar ya da sur yüzden görünmesin
function iskelet(g, poz, t, renk = '#f6eee0') {
  const P = { ...poz, titreme: .8 }, J = drawIskelet(g, P, { seed: 0, t });
  g.save(); g.fillStyle = renk; g.beginPath(); g.arc(...J.bas, 62 * J.olcek, 0, 6.29); g.fill(); g.restore();
  return drawIskelet(g, P, { seed: 0, t });
}
// ---------------- kadın: mutfak ----------------
function mutfakPoz(t) {
  const iki = t >= SH.mutfak2 - .3, yazma = iki ? 1 - .0 : gec(t, O.yaz - .5) * (1 - gec(t, T[2] - .2)), w = t * 9;
  const P = { ...DEFAULT, x: 400, y: 1110, yereBas: 0, olcek: .85, kalinlik: 12, nefes: .5, nefesHiz: .25, bacakSolKalca: 0, bacakSagKalca: 0,
    kolSagIK: 1, kolSagHX: 480 + yazma * (10 * Math.sin(w) + 14 * Math.sin(t * .9)), kolSagHY: 966 + yazma * 4 * Math.sin(w * 1.7), kolSagBukum: 1,
    kolSolIK: 1, kolSolHX: 340, kolSolHY: 972, kolSolBukum: -1, govde: 5, bas: 8, yuzYon: .3, bakisX: .4, bakisY: .8 };
  if (!iki) {
    const prova = gec(t, T[2]) * (1 - gec(t, O.kapi - .2)), kapi = gec(t, O.kapi - .1) * (1 - gec(t, O.balon - .1)), bal = gec(t, O.balon);
    const say = seg(t, C[3][1], C[3][1] + 1.6) > 0 && seg(t, C[3][1], C[3][1] + 1.6) < 1 ? Math.abs(Math.sin((t - C[3][1]) * 7)) : 0;
    return { ...P, bas: 8 - 12 * prova - 12 * bal - 4 * kapi + 3 * Math.sin(t * 4) * prova, yuzYon: .3 + .4 * kapi, bakisX: .4 + .5 * kapi, bakisY: .8 - .9 * Math.max(prova, kapi) - 1.4 * bal,
      kolSolHX: 340 - 30 * kapi, kolSolHY: 972 - 60 * kapi * say, d_kizgin: .75 * (1 - bal), d_uzgun: .7 * bal };
  }
  const dk = gec(t, O.dakika - .1, .5);
  return { ...P, d_mutlu: .3 + .4 * gec(t, O.bitir), kolSolHX: lerp(340, 262, dk), kolSolHY: lerp(972, 800, dk), kolSolBukum: -1 };
}
function kadinMutfak(g, t) {
  const iki = t >= SH.mutfak2 - .3, a = iki ? gorun(t, SH.mutfak2, null) : gorun(t, 0, SH.liste1);
  if (a <= 0) return;
  const poz = takip(s => duyguyuIsle(mutfakPoz(iki ? Math.max(SH.mutfak2, s) : Math.max(0, s))), t);
  g.save(); g.globalAlpha = a;
  g.save(); g.beginPath(); g.rect(0, 0, 1080, 1000); g.clip();             // bacaklar masanın arkasında
  const J = iskelet(g, poz, t); sac(g, J, poz.yuzYon); g.restore();
  masa(g); kurukalem(g, J.elSag);
  const dk = iki ? gec(t, O.dakika + .2, .4) : 0;                        // "bir dakika" parmağı
  if (dk > 0) { g.strokeStyle = INK; g.lineWidth = 8; g.lineCap = 'round'; g.beginPath(); g.moveTo(...J.elSol); g.lineTo(J.elSol[0] - 3, J.elSol[1] - 34 * dk); g.stroke(); }
  g.restore();
}

// ---------------- Arşimet ----------------
const [CX, CY, RX, RY] = [560, 1290, 170, 46];
function arsPoz(t) {
  const eg = gec(t, O.egil - .3, 1), f = ease(seg(t, ...O.ciz)), u = -Math.PI / 2 + 2 * Math.PI * f, ka = gec(t, O.kapat - .2, .6), ri = gec(t, O.rica - .1, .5), bak = gec(t, O.asker + 1.6, .5) * (1 - gec(t, T[14], .4));
  const el = lerp(500, 1230, 0);
  return { ...DEFAULT, x: 340, y: 1165, yereBas: 0, olcek: .74, kalinlik: 12, bacakSolKalca: -78, bacakSagKalca: -62, bacakSolDiz: 88, bacakSagDiz: 60, ayakSol: -180, ayakSag: 0, uylukBoy: .85, baldirBoy: .75,
    govde: 14 + 26 * eg + 16 * ka, bas: 4 + 8 * eg - 40 * ri, yuzYon: .6, bakisX: .6, bakisY: .8 * eg - 1.4 * ri - .3 * bak,
    kolSagIK: 1, kolSagHX: lerp(lerp(470, CX - 40 + 60 * Math.cos(u), eg), CX + 40, ka), kolSagHY: lerp(lerp(1120, 1170 + 14 * Math.sin(u), eg), CY - 34, ka), kolSagBukum: 1,
    kolSolIK: 1, kolSolHX: lerp(420, CX - 60, ka), kolSolHY: lerp(1130, CY - 24, ka), kolSolBukum: 1, nefes: .4, nefesHiz: .2,
    d_dusunceli: .6 * (1 - ri), d_mutlu: .25 * eg * (1 - gec(t, O.asker)), d_uzgun: .7 * ri };
}
function arsimet(g, t) {
  const a = gorun(t, SH.sirakuza, null) * (1 - gec(t, O.son, 1.4));
  if (a <= 0 || t > SH.kitap) return;
  const poz = takip(s => duyguyuIsle(arsPoz(Math.max(SH.sirakuza, s))), t);
  g.save(); g.globalAlpha = a;
  const J = iskelet(g, poz, t), s = J.olcek;
  g.strokeStyle = INK; g.lineWidth = 4; g.fillStyle = '#f4efe2'; g.lineJoin = 'round';                       // tunik
  const [ox, oy] = J.omuz, [kx, ky] = J.kalca; g.beginPath(); g.moveTo(ox - 22, oy + 2); g.lineTo(ox + 22, oy + 10); g.lineTo(kx + 74, ky + 6); g.lineTo(kx + 66, ky + 44); g.lineTo(kx - 26, ky + 14); g.closePath(); g.fill(); g.stroke();
  bas(g, J, () => {                                                                                          // ak saç ve sakal
    g.fillStyle = '#e6e2da'; g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.moveTo(-30, 44); g.quadraticCurveTo(-10, 62, 10, 34); g.quadraticCurveTo(34, 56, 62, 26); g.quadraticCurveTo(70, 100, 26, 128); g.quadraticCurveTo(-20, 104, -30, 44); g.fill(); g.stroke();
    g.strokeStyle = '#d9d4cc'; g.lineWidth = 13; g.beginPath(); g.arc(0, 0, 70, Math.PI * .8, Math.PI * 1.35); g.stroke();
  });
  const eg = gec(t, O.egil - .3, 1), ka = gec(t, O.kapat - .3, .4);
  if (ka < 1) {                                                                                              // çubuk: ucu çizginin üstünde
    const f = ease(seg(t, ...O.ciz)), u = -Math.PI / 2 + 2 * Math.PI * f, uc = [lerp(J.elSag[0] + 50, CX + RX * Math.cos(u), eg), lerp(J.elSag[1] + 90, CY + RY * Math.sin(u), eg)], e = J.elSag;
    g.globalAlpha = a * (1 - ka); g.strokeStyle = '#6b4a32'; g.lineWidth = 8; g.lineCap = 'round'; g.beginPath(); g.moveTo(e[0] - (uc[0] - e[0]) * .25, e[1] - (uc[1] - e[1]) * .25); g.lineTo(...uc); g.stroke();
  }
  g.restore();
}

// ---------------- asker ----------------
function askerPoz(t) {
  const y = ease(seg(t, O.asker - .1, O.asker + 1.8)), git = gec(t, O.iz - .6, 1.2), x = lerp(1180, 900, y) + 330 * git, kil = gec(t, O.kilic - .2, .6), sor = gec(t, C[13][2], .5);
  let P = { ...DEFAULT, x, y: 1235, yereBas: 1, olcek: .92, kalinlik: 13, yuzYon: git > .3 ? .5 : -.6, bakisX: -.6 * (1 - git), bakisY: .7 * (1 - git), govde: -5 * sor * (1 - git), bas: -10 * sor * (1 - git),
    kolSolIK: 1, kolSolHX: x - lerp(50, 120, kil * (1 - git)), kolSolHY: lerp(1060, 950, kil * (1 - git)), kolSolBukum: 1, d_kizgin: .7 * (1 - git) };
  if ((y > .01 && y < .99) || (git > .01 && git < .99)) { const h = [P.kolSolHX, P.kolSolHY]; P = { ...yuru(P, x / 80, .8, git > 0 ? 1 : -1), kolSolHX: h[0], kolSolHY: h[1] }; }
  return P;
}
function asker(g, t) {
  if (t < O.asker - .1 || t > O.iz + 1) return;
  const poz = takip(s => duyguyuIsle(askerPoz(Math.max(O.asker - .1, s))), t);
  g.save(); g.lineJoin = 'round';
  const J0 = askerPoz(t), px = J0.x;                                                                          // pelerin (arkada)
  g.fillStyle = '#c43c30'; g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.moveTo(px - 10, 800); g.lineTo(px + 40, 800); g.lineTo(px + 96, 1130); g.lineTo(px + 20, 1140); g.closePath(); g.fill(); g.stroke();
  const J = iskelet(g, poz, t), yon = poz.yuzYon < 0 ? -1 : 1;
  bas(g, J, () => {
    g.fillStyle = '#b8923c'; g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.arc(0, -6, 74, Math.PI, 0); g.lineTo(74, 6); g.lineTo(-74, 6 - 12); g.closePath(); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(-yon * 74, -10); g.lineTo(-yon * 80, 52); g.lineTo(-yon * 44, 44); g.lineTo(-yon * 48, -8); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = '#c43c30'; g.beginPath(); g.moveTo(-70, -66); g.quadraticCurveTo(0, -150, 70, -66); g.quadraticCurveTo(0, -104, -70, -66); g.fill(); g.stroke();
  });
  const e = J.elSol, k = gec(t, O.kilic - .2, .6) * (1 - gec(t, O.iz - .6, .6)), a = lerp(186, 212, k) * R, d = [Math.sin(a), -Math.cos(a)], n = [-d[1], d[0]];   // kılıç
  g.fillStyle = '#d6dade'; g.lineWidth = 4; g.beginPath(); g.moveTo(e[0] + n[0] * 10, e[1] + n[1] * 10); g.lineTo(e[0] + d[0] * 130 + n[0] * 8, e[1] + d[1] * 130 + n[1] * 8); g.lineTo(e[0] + d[0] * 156, e[1] + d[1] * 156); g.lineTo(e[0] + d[0] * 130 - n[0] * 8, e[1] + d[1] * 130 - n[1] * 8); g.lineTo(e[0] - n[0] * 10, e[1] - n[1] * 10); g.closePath(); g.fill(); g.stroke();
  g.lineWidth = 9; g.beginPath(); g.moveTo(e[0] + n[0] * 24, e[1] + n[1] * 24); g.lineTo(e[0] - n[0] * 24, e[1] - n[1] * 24); g.stroke(); g.restore();
}

// ---------------- ayna ----------------
function aynaSahne(g, t) {
  const a = gorun(t, SH.ayna, SH.daire); if (a <= 0 || t > SH.daire + .6) return;
  const kiz = d => { const p = gec(d, O.parmak, .6), in_ = gec(d, O.ayna + .8, .8); return { ...DEFAULT, x: 330, y: FLOOR, yereBas: 1, olcek: .92, yuzYon: .6, bakisX: .6, kolSagIK: 1, kolSagHX: lerp(390, 520, p * (1 - in_)), kolSagHY: lerp(1050, 850, p * (1 - in_)), kolSagBukum: 1, d_kizgin: .8 * p * (1 - in_), d_saskin: .5 * gec(d, O.ayna + .3) * (1 - .5 * in_), d_uzgun: .4 * in_ }; };
  const poz = takip(s => duyguyuIsle(kiz(Math.max(SH.ayna, s))), t), m = gec(t, O.ayna, 1);
  g.save(); g.globalAlpha = a; const J = iskelet(g, poz, t); sac(g, J, .6); g.restore();
  g.save(); g.beginPath(); g.rect(628, 398, 324, 800); g.clip();
  if (m < 1) { g.globalAlpha = a * (1 - m); const K = iskelet(g, duyguyuIsle({ ...DEFAULT, x: 800, y: 1190, yereBas: 1, olcek: .92, yuzYon: -.5, bakisX: -.4, d_uzgun: .5, bas: 8 }), t);
    bas(g, K, () => { g.strokeStyle = '#4a4440'; g.lineWidth = 16; g.beginPath(); g.arc(0, 0, 70, Math.PI * 1.12, Math.PI * 1.88); g.stroke(); g.lineWidth = 9; g.beginPath(); g.moveTo(-34, 10); g.quadraticCurveTo(-14, 0, 6, 10); g.stroke(); }); }
  if (m > 0) { g.globalAlpha = a * m; g.translate(1130, -60); g.scale(-1, 1); const K = iskelet(g, poz, t); sac(g, K, .6); }
  g.restore();
}

// ---------------- kare ----------------
const ARKA = new Map();
async function arka(i) {
  if (!ARKA.has(i)) { const im = new Image(); im.src = `${DIR}arka/${String(i).padStart(5, '0')}.jpg`; await im.decode(); ARKA.set(i, im); }
  const im = ARKA.get(i); ARKA.delete(i - 2); return im;
}
export async function frame(g, t) {
  const i = Math.min(Math.round(t * FPS), Math.floor(DUR * FPS) - 1);     // çizgi titremesi kapalı (Mehmet, 2026-12-19)
  g.drawImage(await arka(i), 0, 0);
  g.save(); g.translate(0, OY);
  kadinMutfak(g, t); arsimet(g, t); asker(g, t); aynaSahne(g, t);
  g.restore();
  if (t < O.kapak[1] || t > DUR - 1.4) { g.save(); g.globalAlpha = t < O.kapak[1] ? 1 - ease(seg(t, O.kapak[0], O.kapak[1])) : ease(seg(t, DUR - 1.4, DUR - .3)); g.drawImage(await arka(i), 0, 0); g.restore(); }   // kapak + kanca karakterlerin üstünde
}
