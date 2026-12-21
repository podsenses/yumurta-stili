// Beş Yıl Önce Bugün — karakter katmanı (eklemli iskelet). Arka plan, eşyalar ve altyazı: kaynak/render.py (arka/%05d.jpg).
// Karakterler anlatıcı değil, hikâyeyi yaşar; ağızlar kapalı, ses iç ses gibi akar.
//   otobus  (g0-1, g6-9)  kadın koltukta; telefon anıyı açar, fotoğrafa bakar; "ne kadar da güzelmişim"; tartı balonu
//   foto    (g2-5)        telefondaki tatil fotoğrafı: havluya sarınamadan gülen kadın; kollar, karın, gözler kırmızıyla çizilir
//   atolye  (g10-15)      Rembrandt, 1669: borç senetleri, satılan ev, duvardaki otoportreler, tuvalde yalnız yüzü
//   otobus  (g22-32)      otobüs durur; balonda anne; beş yıl sonrası; güneş; uykulu yüzüyle bir fotoğraf çeker, silmez
import { drawIskelet, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguyuIsle as _dI } from '/engine/src/duygu.js';
const duyguyuIsle = P => ({ ..._dI(P), agiz: 0 });          // ağız hep kapalı (iç ses)
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'bes-yil', FPS = S.FPS, DUR = S.DUR;
const { T, C, OY, FLOOR, OLAY: O } = S;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const R = Math.PI / 180;
const gorun = (t, a, b) => (a <= 0 ? 1 : ease(seg(t, a, a + .5))) * (b == null ? 1 : 1 - ease(seg(t, b, b + .5)));
const SH = O.sahne;
const OTUR = { bacakSolKalca: -90, bacakSagKalca: -86, bacakSolDiz: 90, bacakSagDiz: 86, ayakSol: -180, ayakSag: 0 };
const RED = '#c43c30';

// ---------------- eşyalar ----------------
function telefon(g, el, ang, isik = 1) {
  g.save(); g.translate(...el); g.rotate(ang * R);
  g.fillStyle = '#3c3a40'; g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.roundRect(-18, -32, 36, 64, 6); g.fill(); g.stroke();
  g.fillStyle = `rgba(150,195,240,${.3 + .6 * isik})`; g.fillRect(-13, -26, 26, 50); g.restore();
}
function sac(g, J, yuz, renk = '#3c2c24', islak = 0) {            // kadın: saç ve topuz
  const s = J.olcek; g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.scale(s, s);
  g.strokeStyle = renk; g.fillStyle = renk; g.lineCap = 'round'; g.lineWidth = 16;
  g.beginPath(); g.arc(0, 0, 70, Math.PI * 1.05, Math.PI * 1.95); g.stroke();
  const arka = yuz >= 0 ? -1 : 1;
  g.lineWidth = 12;
  for (const k of [0, 1]) { g.beginPath(); g.moveTo(arka * (60 + 8 * k), -20); g.quadraticCurveTo(arka * (78 + 6 * k), 40, arka * (62 + 10 * k), 90 + 20 * islak); g.stroke(); }
  if (!islak) { g.beginPath(); g.arc(arka * 62, -52, 22, 0, 6.29); g.fill(); }
  g.restore();
}
function havlu(g, J) {
  g.save(); g.fillStyle = '#ec7860'; g.strokeStyle = INK; g.lineWidth = 4;
  const [x, y] = J.elSag, [kx, ky] = J.kalca;
  g.beginPath(); g.moveTo(x - 6, y - 8); g.lineTo(x + 22, y); g.lineTo(kx + 46, ky + 50); g.lineTo(kx + 14, ky + 46); g.closePath(); g.fill(); g.stroke();
  g.strokeStyle = '#fff3e0'; g.lineWidth = 4; for (const f of [.3, .6]) { g.beginPath(); g.moveTo(lerp(x, kx + 14, f), lerp(y - 4, ky + 46, f)); g.lineTo(lerp(x + 22, kx + 46, f), lerp(y, ky + 50, f)); g.stroke(); }
  g.restore();
}
function kirmizi(g, c, r, f) {                                      // kendini eleştiren kırmızı kalem halkası
  if (f <= 0) return;
  g.save(); g.strokeStyle = RED; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath();
  g.ellipse(c[0], c[1], r, r * .8, -.2, -1.2, -1.2 + 6.6 * f); g.stroke(); g.restore();
}
function bere(g, J) {
  const s = J.olcek; g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.scale(s, s);
  g.strokeStyle = '#d9d4cc'; g.lineWidth = 10; g.lineCap = 'round';
  for (const sd of [-1, 1]) { g.beginPath(); g.arc(0, 0, 70, sd < 0 ? 2.5 : -.1, sd < 0 ? 3.3 : .65); g.stroke(); }
  g.fillStyle = '#2a2420'; g.strokeStyle = INK; g.lineWidth = 5;
  g.beginPath(); g.ellipse(-8, -62, 84, 30, -.08, 0, 6.29); g.fill(); g.stroke(); g.restore();
}
function firca(g, el, ang) {
  g.save(); g.translate(...el); g.rotate(ang * R); g.lineCap = 'round';
  g.strokeStyle = '#6b4a32'; g.lineWidth = 6; g.beginPath(); g.moveTo(0, 14); g.lineTo(0, -70); g.stroke();
  g.strokeStyle = '#8a3a2a'; g.lineWidth = 9; g.beginPath(); g.moveTo(0, -70); g.lineTo(0, -86); g.stroke(); g.restore();
}
function tulbent(g, J) {
  const s = J.olcek; g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.scale(s, s);
  g.fillStyle = '#cdb8d8'; g.strokeStyle = INK; g.lineWidth = 8;
  g.beginPath(); g.arc(0, 0, 86, Math.PI * .92, Math.PI * 2.08); g.lineTo(72, 74); g.lineTo(0, 112); g.lineTo(-72, 74); g.closePath();
  g.moveTo(68, 0); g.arc(0, 0, 68, 0, 6.29); g.fill('evenodd'); g.stroke(); g.restore();
}

// ---------------- kadın: otobüs ----------------
function otobusPoz(t) {
  const P = { ...DEFAULT, ...OTUR, x: 360, y: 1050, yereBas: 0, olcek: .8, baldirBoy: 1.5, kalinlik: 12, nefes: .5, nefesHiz: .25, yuzYon: .6, bakisX: .6 };
  const kucak = { kolSagIK: 1, kolSagHX: 470, kolSagHY: 1040, kolSagBukum: 1, kolSolIK: 1, kolSolHX: 440, kolSolHY: 1046, kolSolBukum: 1 };
  const elde = (k = 1) => ({ kolSagIK: 1, kolSagHX: lerp(470, 520, k), kolSagHY: lerp(1040, 900, k), kolSagBukum: 1, kolSolIK: 1, kolSolHX: lerp(440, 490, k), kolSolHY: lerp(1046, 920, k), kolSolBukum: 1 });
  if (t < SH.foto) {
    const al = ease(seg(t, O.telAl - .3, O.telAl + .6));
    return { ...P, ...elde(al), govde: 6 + 4 * al, bas: 4 + 12 * al, yuzYon: lerp(.2, .6, al), bakisX: lerp(.1, .6, al), bakisY: lerp(-.3, .4, al), d_dusunceli: .5 };
  }
  if (t < SH.atolye) {
    const g = ease(seg(t, O.guzel - .2, O.guzel + .5)), r = ease(seg(t, O.rakam, O.rakam + .6));
    return { ...P, ...elde(1 - .5 * r), govde: 10, bas: 14 - 20 * r, bakisY: lerp(.4, -.5, r), bakisX: lerp(.6, .3, r),
      d_saskin: .6 * g * (1 - r), d_mutlu: .5 * g * (1 - r), d_uzgun: .6 * r * (1 - ease(seg(t, O.deniz, O.deniz + 1))), d_dusunceli: .3 + .5 * ease(seg(t, O.deniz, O.deniz + 1)) };
  }
  // otobus3
  const lurch = Math.sin(cl((t - O.dur) / .7) * Math.PI) * (t > O.dur ? 1 : 0);
  const ust = ease(seg(t, O.anne - .2, O.anne + .5)) * (1 - ease(seg(t, O.bukadin - .2, O.bukadin + .3)));
  const biz = ease(seg(t, O.bukadin - .1, O.bukadin + .5)) * (1 - ease(seg(t, O.kadim, O.kadim + .8)));
  const gun = ease(seg(t, O.kadim + .3, O.kadim + 1.5)) * (1 - ease(seg(t, O.kamera - .2, O.kamera + .4)));
  const kam = ease(seg(t, O.kamera - .1, O.kamera + .8)), cek = ease(seg(t, O.cek - .1, O.cek + .4)), sil = ease(seg(t, O.silme - .2, O.silme + .6));
  return { ...P, ...kucak,
    kolSagHX: lerp(470, 560, kam), kolSagHY: lerp(1040, 760, kam), kolSolHX: lerp(440, 470, kam), kolSolHY: lerp(1046, 1000, kam),
    govde: 8 + 12 * lurch - 4 * gun, bas: 6 - 14 * ust - 18 * gun + 6 * biz - 4 * kam,
    yuzYon: lerp(lerp(lerp(.5, .35, ust), 0, biz), .45, Math.max(gun, kam)), bakisX: lerp(lerp(.4, .3, ust), 0, biz) + .4 * kam,
    bakisY: -.6 * ust - .5 * gun + .1 * biz,
    d_saskin: .4 * lurch, d_dusunceli: .6 * ust * (1 - ease(seg(t, O.gelecek, O.gelecek + .8))) + .5 * gun * (1 - ease(seg(t, T[30], T[30] + 1))),
    d_uzgun: .6 * ease(seg(t, O.gelecek, O.gelecek + .8)) * (1 - ease(seg(t, O.kadim, O.kadim + 1.5))),
    d_mutlu: .35 * ease(seg(t, T[30], T[30] + 1)) + .25 * cek + .4 * sil, goz: 1 - .25 * kam * (1 - cek) };
}
function kadinOtobus(g, t, boil) {
  const a = gorun(t, 0, T[2]) + (t >= SH.otobus2 - .2 && t < SH.atolye + .6 ? gorun(t, SH.otobus2, SH.atolye) : 0) + (t >= SH.otobus3 - .2 ? gorun(t, SH.otobus3, null) : 0);
  if (a <= 0) return;
  const poz = takip(s => duyguyuIsle(otobusPoz(Math.max(0, s))), t);
  g.save(); g.globalAlpha = Math.min(1, a);
  const J = drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t });
  sac(g, J, poz.yuzYon);
  const kam = t >= SH.otobus3 ? ease(seg(t, O.kamera - .1, O.kamera + .8)) : 0;
  const telde = t < SH.foto ? t >= O.telAl - .2 : true;
  if (telde) telefon(g, J.elSag, lerp(-20, -90, kam), t < SH.otobus3 || kam > .5 ? 1 : .15);
  g.restore();
}

// ---------------- fotoğraftaki kadın (beş yıl önce) ----------------
function kadinFoto(g, t, boil) {
  const a = gorun(t, SH.foto, SH.otobus2 - .5);
  if (a <= 0) return;
  const poz = duyguyuIsle({ ...DEFAULT, x: 520, y: 1090, yereBas: 1, olcek: .62, kalinlik: 13, yuzYon: .15, bakisX: .1, bakisY: 0,
    kolSagIK: 1, kolSagHX: 600, kolSagHY: 760, kolSagBukum: 1, kolSolOmuz: 30, kolSolDirsek: -50, bas: -6,
    d_mutlu: .9, gozMutlu: 1, nefes: .6, nefesHiz: .3 });
  g.save(); g.globalAlpha = a;
  const J = drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t });
  sac(g, J, poz.yuzYon, '#3c2c24', 1); havlu(g, J);
  const m = (u, v, f) => [lerp(u[0], v[0], f), lerp(u[1], v[1], f)];
  kirmizi(g, m(J.dirsekSol, J.elSol, .3), 52, seg(t, O.kol, O.kol + .5));
  kirmizi(g, m(J.omuz, J.kalca, .65), 62, seg(t, O.karin, O.karin + .5));
  kirmizi(g, J.bas, 52, seg(t, O.goz, O.goz + .5));
  g.restore();
}

// ---------------- Rembrandt (atölye) ----------------
function remPoz(t) {
  const borc = ease(seg(t, O.borc - .2, O.borc + .4)) * (1 - ease(seg(t, O.kareler[0] - .6, O.kareler[0])));
  const yuk = ease(seg(t, O.satildi - .2, O.satildi + .5)) * (1 - ease(seg(t, O.kareler[0] - .6, O.kareler[0])));
  const duvar = ease(seg(t, O.kareler[0] - .3, O.kareler[0] + .4)) * (1 - ease(seg(t, T[15] - .4, T[15] + .2)));
  const geri = ease(seg(t, T[15] - .3, T[15] + 1.2));
  const x = lerp(500, 420, geri), boya = Math.sin(t * 5) * (1 - borc) * (1 - duvar) * (1 - geri);
  let P = { ...DEFAULT, x, y: FLOOR, yereBas: 1, olcek: .78, kalinlik: 12, nefes: .4, nefesHiz: .18,
    yuzYon: lerp(.6, -.6, borc), bakisX: lerp(.5, -.4, borc), bakisY: .5 * borc - .6 * duvar + .2 * yuk,
    govde: 6 + 10 * yuk + 4 * borc, bas: 4 + 14 * yuk + 8 * borc - 16 * duvar,
    kolSagIK: 1, kolSagHX: lerp(lerp(700 + 14 * boya, x + 70, Math.max(borc, yuk)), x + 60, geri), kolSagHY: lerp(lerp(700 + 20 * boya, 1000, Math.max(borc, yuk)), 1010, geri), kolSagBukum: 1,
    kolSolIK: 1, kolSolHX: x - 10, kolSolHY: 990, kolSolBukum: -1,
    d_dusunceli: .5 * (1 - duvar) + .3 * geri, d_uzgun: .7 * Math.max(borc, yuk), d_mutlu: .35 * duvar };
  if (geri > .02 && geri < .98) P = yuru(P, x / 60, .5, -1);
  return P;
}
function rembrandt(g, t, boil) {
  const a = gorun(t, SH.atolye, SH.rontgen);
  if (a <= 0) return;
  const poz = takip(s => duyguyuIsle(remPoz(Math.max(SH.atolye, s))), t);
  g.save(); g.globalAlpha = Math.min(1, a);
  const J = drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t });
  bere(g, J); firca(g, J.elSag, J.kolSagAltAci + 90);
  g.restore();
}

// ---------------- anne (düşünce balonunda) ----------------
function anne(g, t, boil) {
  const a = ease(seg(t, O.anne + .3, O.anne + 1)) * (1 - ease(seg(t, O.gelecek - .2, O.gelecek + .3)));
  if (a <= 0) return;
  const kon = ease(seg(t, O.laf, O.laf + .4));
  const poz = duyguyuIsle({ ...DEFAULT, x: 440, y: 600, yereBas: 1, olcek: .38, kalinlik: 15, yuzYon: .5, bakisX: .5, govde: 6, bas: 4,
    kolSagIK: kon, kolSagHX: 520, kolSagHY: 470, kolSagBukum: 1, d_mutlu: .5, d_dusunceli: .3, nefes: .4 });
  g.save(); g.globalAlpha = a;
  const J = drawIskelet(g, { ...poz, titreme: .8 }, { seed: boil, t });
  tulbent(g, J);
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
  kadinOtobus(g, t, boil); kadinFoto(g, t, boil); rembrandt(g, t, boil); anne(g, t, boil);
  g.restore();
  if (t < O.kapak[1] || t > DUR - 1.4) { g.save(); g.globalAlpha = t < O.kapak[1] ? 1 - ease(seg(t, O.kapak[0], O.kapak[1])) : ease(seg(t, DUR - 1.4, DUR - .3)); g.drawImage(await arka(i), 0, 0); g.restore(); }   // kapak + kanca karakterlerin üstünde
}
