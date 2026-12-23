// Üç Günlük Işık — karakter katmanı (eklemli iskelet). Arka plan, giriş kareleri, eşyalar ve altyazı: kaynak/render.py (arka/%05d.jpg).
// Karakterler anlatıcı değil, hikâyeyi yaşar; ağızlar kapalı.
//   ates (g6-9) adam kâğıdına yazar, annesinde durur, başını çevirir · gece (g11) prens eşiğe yürür, dönüp bakar, gider
//   donus (g12-13) Buda şehre girer · oda (g14, g16) Yaşodhara bekler; sonra karşısında ağlar · golge (g25) adam ışıktan gölgesine döner
import { drawIskelet, DEFAULT, INK } from '/engine/src/iskelet.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguyuIsle as _dI } from '/engine/src/duygu.js';
const duyguyuIsle = P => ({ ..._dI(P), agiz: 0 });          // ağız hep kapalı (iç ses)
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'uc-gunluk-isik', FPS = S.FPS, DUR = S.DUR;
const { T, C, OY, FLOOR, OLAY: O } = S, SH = O.sahne;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const R = Math.PI / 180, gec = (t, a, s = .5) => ease(seg(t, a, a + s));
const gorun = (t, a, b) => (a <= 0 ? 1 : gec(t, a)) * (b == null ? 1 : 1 - gec(t, b));

// kafanın içi kâğıt rengi: arkadaki deniz, duvar ya da sur yüzden görünmesin
function iskelet(g, poz, t, renk = '#f6eee0') {
  const P = { ...poz, titreme: .8 }, J = drawIskelet(g, P, { seed: 0, t });
  g.save(); g.fillStyle = renk; g.beginPath(); g.arc(...J.bas, 62 * J.olcek, 0, 6.29); g.fill(); g.restore();
  return drawIskelet(g, P, { seed: 0, t });
}

const bas = (g, J, f) => { g.save(); g.translate(...J.bas); g.rotate(J.basAci * R); g.scale(J.olcek, J.olcek); g.lineCap = 'round'; g.lineJoin = 'round'; f(); g.restore(); };
const cok = (g, pts, renk, w = 6) => { g.fillStyle = renk; g.strokeStyle = INK; g.lineWidth = w; g.lineJoin = 'round'; g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath(); g.fill(); g.stroke(); };
function ip(g, J, el = 'elSag', dir = 'dirsekSag') {                // bilekteki beyaz kamp ipi
  const e = J[el], d = J[dir], x = lerp(e[0], d[0], .16), y = lerp(e[1], d[1], .16), a = Math.atan2(d[1] - e[1], d[0] - e[0]) + Math.PI / 2, c = Math.cos(a) * 13, s = Math.sin(a) * 13;
  g.save(); g.lineCap = 'round'; for (const [w, r] of [[17, INK], [10, '#fffef8']]) { g.strokeStyle = r; g.lineWidth = w; g.beginPath(); g.moveTo(x - c, y - s); g.lineTo(x + c, y + s); g.stroke(); } g.restore();
}
function siyahSac(g, J, tur) {
  bas(g, J, () => {
    g.fillStyle = g.strokeStyle = '#30241f';
    if (tur === 'uzun') { g.lineWidth = 20; g.beginPath(); g.arc(0, 0, 68, Math.PI * .98, Math.PI * 2.02); g.stroke(); g.lineWidth = 24; for (const q of [-1, 1]) { g.beginPath(); g.moveTo(q * 66, -4); g.quadraticCurveTo(q * 84, 60, q * 62, 132); g.stroke(); } }
    else { g.beginPath(); g.arc(0, -4, 72, Math.PI * 1.04, Math.PI * 1.96); g.quadraticCurveTo(0, -58, -70, -14); g.fill(); g.beginPath(); g.arc(0, -84, 26, 0, 6.29); g.fill(); }
  });
}
// ---------------- ateş başı ----------------
function atesPoz(t) {
  const yaz = gec(t, O.ortak - .2) * (1 - gec(t, O.birak)), dur = gec(t, O.birak), don = gec(t, O.ayri - .1, .5), w = t * 9;
  return { ...DEFAULT, x: 190, y: 1185, yereBas: 0, olcek: .8, kalinlik: 13, bacakSolKalca: -78, bacakSagKalca: -62, bacakSolDiz: 88, bacakSagDiz: 60, ayakSol: -180, ayakSag: 0, uylukBoy: .85, baldirBoy: .75,
    govde: 12 - 14 * don, bas: 12 - 4 * dur - 16 * don, yuzYon: lerp(.6, -.65, don), bakisX: lerp(.4, -.5, don), bakisY: .7 * (1 - don),
    kolSagIK: 1, kolSagHX: lerp(330 + 8 * yaz * Math.sin(w), 250, don), kolSagHY: lerp(1080 + 4 * yaz * Math.sin(w * 1.6), 1070, don), kolSagBukum: 1, kolSolIK: 1, kolSolHX: lerp(290, 262, don), kolSolHY: lerp(1100, 1052, don), kolSolBukum: 1,
    nefes: .5, nefesHiz: .22, d_mutlu: .35 * (1 - dur) * (1 - gec(t, O.anne)), d_uzgun: .55 * dur * (1 - don), d_kizgin: .65 * don };
}
function ates(g, t) {
  const a = gorun(t, SH.ates, SH.saray); if (a <= 0 || t > SH.saray + .6) return;
  const poz = takip(s => duyguyuIsle(atesPoz(Math.max(SH.ates, s))), t); g.save(); g.globalAlpha = a;
  cok(g, [[70, 1206], [300, 1200], [306, 1250], [66, 1256]], '#6a4632');
  const J = iskelet(g, poz, t); if (t < O.ayri) cok(g, [[J.elSol[0] - 26, J.elSol[1] - 14], [J.elSol[0] + 62, J.elSol[1] - 24], [J.elSol[0] + 70, J.elSol[1] + 4], [J.elSol[0] - 20, J.elSol[1] + 14]], '#faf7ee', 4);
  ip(g, J); g.restore();
}
// ---------------- cübbeli figürler ----------------
function cubbe(g, x, y0, y1, renk, s = 1, sal = 0) { cok(g, [[x - 34 * s, y0], [x + 34 * s, y0], [x + (62 + sal) * s, y1], [x - (62 - sal) * s, y1]], renk, 6); }
function ayakta(g, t, P, renk, sac, kusak) {
  const J = iskelet(g, P, t), [ox, oy] = J.omuz, y1 = P.y - 26;
  cubbe(g, ox, oy + 2, y1, renk, J.olcek); g.strokeStyle = kusak; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.moveTo(ox - 28 * J.olcek, oy + 8); g.quadraticCurveTo(ox + 4, oy + 90, ox + 46 * J.olcek, oy + 150 * J.olcek); g.stroke();
  g.strokeStyle = INK; g.lineWidth = P.kalinlik * J.olcek; g.lineJoin = 'round'; for (const k of ['Sol', 'Sag']) { g.beginPath(); g.moveTo(ox, oy + 6); g.lineTo(...J['dirsek' + k]); g.lineTo(...J['el' + k]); g.stroke(); }
  siyahSac(g, J, sac); return J;
}
function geceSahne(g, t) {
  const a = gorun(t, SH.gece, SH.donus); if (a <= 0 || t > SH.donus + .6) return;
  const f = s => { const y1 = ease(seg(s, SH.gece, O.bak + .2)), y2 = ease(seg(s, O.git + .1, O.git + 1.9)), x = 560 + 210 * y1 + 110 * y2, b = gec(s, O.bak, .6) * (1 - gec(s, O.git, .4));
    let P = { ...DEFAULT, x, y: 1262, yereBas: 1, olcek: .92, kalinlik: 13, yuzYon: lerp(.6, -.65, b), bakisX: lerp(.4, -.6, b), bakisY: .7 * b, bas: -6 * b, d_uzgun: .7 * Math.max(b, .5) };
    return (y1 > .01 && y1 < .99) || (y2 > .01 && y2 < .99) ? yuru(P, x / 80, .7, 1) : P; };
  const son = 1 - ease(seg(t, O.git + 1.1, O.git + 1.9)); g.save(); g.globalAlpha = a * son; if (son > 0) ayakta(g, t, takip(s => duyguyuIsle(f(Math.max(SH.gece, s))), t), '#5a78a8', 'topuz', '#e4b234'); g.restore();
}
function donusSahne(g, t) {
  const a = gorun(t, SH.donus, SH.oda); if (a <= 0 || t > SH.oda + .6) return;
  const f = s => { const y = seg(s, SH.donus, O.karsi + .6), e = y * (2 - y), x = lerp(-60, 420, e), p = gec(s, O.pencere, .7), P = { ...DEFAULT, x, y: 1330, yereBas: 1, olcek: 1.08, kalinlik: 13, yuzYon: .5, bakisX: .3, bakisY: -.9 * p, bas: -8 * p, d_mutlu: .3 * (1 - p), d_uzgun: .3 * p };
    return e < .985 ? yuru(P, x / 90, .6, 1) : P; };
  g.save(); g.globalAlpha = a; ayakta(g, t, takip(s => duyguyuIsle(f(Math.max(SH.donus, s))), t), '#de8c32', 'topuz', '#b06220'); g.restore();
}
function yasPoz(t, iki) {
  const k = iki ? gec(t, O.agla - .2, .7) : 0, soz = iki ? 0 : gec(t, C[14][1] - .1, .6);
  return { ...DEFAULT, x: 300, y: 1068, yereBas: 0, olcek: .9, kalinlik: 13, bacakSolKalca: -80, bacakSagKalca: -70, bacakSolDiz: 84, bacakSagDiz: 72, uylukBoy: .8, baldirBoy: .8,
    govde: 2 + 14 * k + 1.2 * k * Math.sin(t * 5), bas: 4 + 20 * k - 8 * soz, yuzYon: .55, bakisX: .5, bakisY: .5 * k, kolSagIK: 1, kolSagHX: lerp(390, 392, k), kolSagHY: lerp(1050, 850, k), kolSagBukum: 1, kolSolIK: 1, kolSolHX: 350, kolSolHY: lerp(1052, 1046, k), kolSolBukum: 1,
    nefes: .6, nefesHiz: .22, d_uzgun: iki ? .9 : .35, d_dusunceli: iki ? 0 : .3 };
}
function odaSahne(g, t) {
  const iki = t >= SH.oda2 - .001 || t > SH.koridor + .6, a = iki ? gorun(t, SH.oda2, SH.kapilar) : gorun(t, SH.oda, SH.koridor); if (a <= 0 || t < SH.oda || t > SH.kapilar + .6) return;
  g.save(); g.globalAlpha = a; const poz = takip(s => duyguyuIsle(yasPoz(Math.max(iki ? SH.oda2 : SH.oda, s), iki)), t);
  const J = iskelet(g, poz, t), s = J.olcek, [ox, oy] = J.omuz, [kx, ky] = J.kalca;
  cok(g, [[ox - 34, oy + 2], [ox + 30, oy + 8], [kx + 60, ky - 26], [kx + 150, ky - 12], [kx + 168, ky + 158], [kx + 66, ky + 160], [kx + 40, ky + 34], [kx - 44, ky + 26]], '#c4707c');
  g.strokeStyle = INK; g.lineWidth = 12; g.lineCap = g.lineJoin = 'round'; for (const k of ['Sol', 'Sag']) { g.beginPath(); g.moveTo(ox, oy + 8); g.lineTo(...J['dirsek' + k]); g.lineTo(...J['el' + k]); g.stroke(); }
  siyahSac(g, J, 'uzun');
  if (iki) {
    bas(g, J, () => { const d = gec(t, O.agla, .4); for (const [q, f] of [[2, 0], [36, .5]]) { const u = ((t * .8 + f) % 1); g.globalAlpha = a * d * (1 - u * .6); g.fillStyle = '#60a0d6'; g.beginPath(); g.ellipse(q, 4 + 60 * u, 6, 10, 0, 0, 6.29); g.fill(); } }); g.globalAlpha = a;
    const f = s => { const y = ease(seg(s, SH.oda2 - .1, SH.oda2 + 1.6)), x = lerp(860, 640, y), P = { ...DEFAULT, x, y: 1300, yereBas: 1, olcek: 1, kalinlik: 13, yuzYon: -.55, bakisX: -.5, bakisY: .6, bas: -6, d_uzgun: .3, d_dusunceli: .2 }; return y > .01 && y < .99 ? yuru(P, x / 80, .6, -1) : P; };
    ayakta(g, t, takip(s => duyguyuIsle(f(Math.max(SH.oda2, s))), t), '#de8c32', 'topuz', '#b06220');
  }
  g.restore();
}
// ---------------- gölge ----------------
function golge(g, t) {
  const a = gorun(t, SH.golge, SH.kitap); if (a <= 0 || t > SH.kitap + .6) return;
  const f = s => { const k = gec(s, O.karanlik, .7), y = gec(s, O.aydin, .8), is = gec(s, O.isik, .5) * (1 - k); return { ...DEFAULT, x: 330, y: FLOOR, yereBas: 1, olcek: 1, kalinlik: 13, yuzYon: .6, bakisX: .6, bakisY: -1 * is, bas: -12 * is, kolSagIK: 1, kolSagHX: 400 + 90 * is + 130 * y, kolSagHY: 1010 - 260 * is - 190 * y, kolSagBukum: 1, d_mutlu: .5 * is + .3 * y, d_korkmus: .5 * k * (1 - y) }; };
  g.save(); g.globalAlpha = a; const J = iskelet(g, takip(s => duyguyuIsle(f(Math.max(SH.golge, s))), t), t); ip(g, J); g.restore();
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
  ates(g, t); geceSahne(g, t); donusSahne(g, t); odaSahne(g, t); golge(g, t);
  g.restore();
  if (t < O.kapak[1] || t > DUR - 1.4) { g.save(); g.globalAlpha = t < O.kapak[1] ? 1 - ease(seg(t, O.kapak[0], O.kapak[1])) : ease(seg(t, DUR - 1.4, DUR - .3)); g.drawImage(await arka(i), 0, 0); g.restore(); }   // kapak + kanca karakterlerin üstünde
}
