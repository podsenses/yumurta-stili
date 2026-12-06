// Fıtrat — "Gündem Ailesi" yumurta görünümüyle eklemli karakter (engine/src/yumurta2d.js). Sahne, karakter ve altyazı burada çizilir.
// Karakter anlatıcı değil, hikâyeyi yaşar; ağzı kapalı, ses iç ses gibi akar. Zamanlar sahne.json'dan (kaynak/render.py).
//   ofis  (grup 1-2)  uymayan iş: kare takozu yuvarlak deliğe sokmaya çalışır, ter, yumruk, baş ellerde, pencere, ayna
//   bahçe (grup 3)    akşamüstü yürürken yerde bir kürek ve fide fark eder, akıcı ve neşeyle diker, çiçekler açar
//   tepe  (grup 4)    eller durur, derin nefes, yüzü aydınlanır, başını kaldırıp ufka bakar
//   yol   (grup 5)    dikleşir; bir an omuzları düşer; gülümser; kararlı adımlarla ışıyan yolda ilerler
import { DEFAULT } from '/engine/src/iskelet.js';
import { drawYumurta, PLUM, shade } from '/engine/src/yumurta2d.js';
import { takip, yuru } from '/engine/src/hareket.js';
import { duyguAnahtar, duyguyuIsle as _dI } from '/engine/src/duygu.js';
const duyguyuIsle = P => ({ ..._dI(P), agiz: 0 });          // ağız hep kapalı (iç ses)
const DIR = new URL('.', import.meta.url).pathname;
const S = await (await fetch(DIR + 'sahne.json')).json();
export const NAME = 'fitrat', FPS = S.FPS, DUR = S.DUR;
const { T, C, E, FLOOR } = S;
const cl = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), seg = (t, a, b) => b > a ? cl((t - a) / (b - a)) : +(t >= a);
const ease = x => (x = cl(x), x * x * (3 - 2 * x)), lerp = (a, b, x) => a + (b - a) * x;
const an = (L, t) => { if (t <= L[0][0]) return L[0][1]; for (let i = 1; i < L.length; i++) if (t <= L[i][0]) return lerp(L[i - 1][1], L[i][1], ease((t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]))); return L[L.length - 1][1]; };
const rng = seed => { let s = (Math.abs(Math.floor(seed)) * 7919 + 13) % 2147483647 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647 - .5; };

export async function setup() {
  const f = new FontFace('Nunito', `url(${DIR}kaynak/fonts/Nunito.ttf)`, { weight: '200 1000' });
  document.fonts.add(await f.load());
}

// ---------------- kahraman ----------------
const LOOK = { cloth: '#2f7a6a', shirt: '#f4efe6', tie: '#c2453c', buttons: '#e7c56a', hairStyle: 'sides', hairColor: '#4a3128' };
const DK = duyguAnahtar((S.DUYGU || []).filter(([, d]) => d !== 'notr').map(([t, d]) => [t - .3, d, .85]), .6);
const duygular = t => Object.fromEntries(Object.entries(DK).map(([k, L]) => [k, an(L, t)]));

// ofis olayları (grup 0-1)
const B = { x0: -140, x1: 545 };
const BOY = { olcek: 1.15, uylukBoy: .62, baldirBoy: .62 };
const BAS_Y = FLOOR - 560;                                        // başın yaklaşık yüksekliği (eller başa giderken)                                   // giriş yürüyüşü
const OF = {
  yuru: [.2, T[0] + 1.3], it: [T[0] + 1.5, C[0][1] + 2.4], ter: C[0][1] + 2.5, terSil: [C[0][1] + 2.6, C[0][1] + 3.4], egil: [E[0] - .2, E[0] + .6],
  yumruk: C[1][0], kafa: C[1][1], pencere: C[1][2], ayna: C[1][3], cevir: C[1][3] + .9,
};
const TAKOZ = [705, 1188];                                         // takozun durduğu yer (tezgâhın üstü)
const bx = t => lerp(B.x0, B.x1, ease(seg(t, ...OF.yuru)));
function ofisPoz(t) {
  const x = bx(t), v = (bx(t + .05) - bx(t - .05)) / .1;
  const it = seg(t, ...OF.it), itme = it > 0 && it < 1 ? Math.max(0, Math.sin(it * Math.PI * 5)) : 0;   // takozu tekrar tekrar bastırır
  const tut = ease(seg(t, OF.it[0] - .4, OF.it[0])) * (1 - ease(seg(t, OF.terSil[0] - .2, OF.terSil[0] + .2)));
  const sil = seg(t, ...OF.terSil), silme = Math.sin(sil * Math.PI);
  const egil = ease(seg(t, ...OF.egil)) * (1 - ease(seg(t, OF.yumruk - .35, OF.yumruk)));
  const yum = ease(seg(t, OF.yumruk - .1, OF.yumruk + .25)) * (1 - ease(seg(t, OF.kafa - .3, OF.kafa)));
  const kafa = ease(seg(t, OF.kafa - .15, OF.kafa + .35)) * (1 - ease(seg(t, OF.pencere - .3, OF.pencere + .1)));
  const pen = ease(seg(t, OF.pencere - .2, OF.pencere + .5)) * (1 - ease(seg(t, OF.ayna - .3, OF.ayna + .1)));
  const ayn = ease(seg(t, OF.ayna - .2, OF.ayna + .4)), cev = ease(seg(t, OF.cevir, OF.cevir + .35));
  const yorgun = 1 - .5 * ease(seg(t, OF.it[0], OF.it[0] + .5));
  const P = { ...DEFAULT, ...BOY, x: x - 60 * ayn, y: FLOOR, yereBas: 1, nefes: .7, nefesHiz: .22,
    govde: 6 * yorgun + 8 * itme * tut + 10 * egil - 4 * pen + 4 * kafa, boyun: 10 * yorgun + 14 * egil + 16 * kafa,
    bas: 4 * yorgun + 12 * egil + 6 * kafa - 8 * pen,
    yuzYon: lerp(.5, .2, kafa) + .3 * pen - lerp(0, 1.15, ayn) + lerp(0, 1.4, cev) * ayn, bakisX: .5 * pen - .8 * ayn * (1 - cev) + .7 * cev * ayn,
    bakisY: .5 * egil + .6 * kafa - .3 * pen,
    kolSolOmuz: 10 + 28 * yum, kolSolDirsek: -10 - 120 * yum, kolSagOmuz: -10 - 28 * yum, kolSagDirsek: 10 + 120 * yum,
    // iki el takozda (itme) ya da başın iki yanında
    kolSagIK: tut, kolSagHX: TAKOZ[0] - 34 + 16 * itme, kolSagHY: TAKOZ[1] - 10, kolSagBukum: 1,
    kolSolIK: Math.max(tut, silme), kolSolHX: lerp(TAKOZ[0] - 66 + 16 * itme, x + 70, silme), kolSolHY: lerp(TAKOZ[1] + 10, BAS_Y - 60, silme), kolSolBukum: -1,
    elBasa: kafa,
    ter: ease(seg(t, OF.ter - .3, OF.ter)) * (1 - ease(seg(t, OF.terSil[0] + .3, OF.terSil[1]))),
    ...duygular(t), d_dusunceli: 0 };
  return yuru(P, (x - B.x0) / 120, cl(Math.abs(v) / 260) * .8, 1);
}

// ---------------- çizim yardımcıları ----------------
function glow(g, x, y, r, col, a = 1) {                              // ışık veren şeylerin geniş ve düz halesi
  const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, col); gr.addColorStop(1, 'rgba(0,0,0,0)');
  g.save(); g.globalCompositeOperation = 'lighter'; g.globalAlpha = a; g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2); g.restore();
}
function box(g, x, y, w, h, fill, r = 10, lw = 6) { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); g.strokeStyle = PLUM; g.lineWidth = lw; g.stroke(); }
function vgrad(g, y0, y1, stops) { const gr = g.createLinearGradient(0, y0, 0, y1); stops.forEach(([o, c]) => gr.addColorStop(o, c)); return gr; }

// ---------------- ofis (gece, tek ana ışık: tezgâhın üstündeki lamba) ----------------
function sehir(g, x, y, w, h, t, insanlar) {                       // pencereden gece şehri; karşı binada neşeyle çalışan insanlar
  g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip();
  g.fillStyle = vgrad(g, y, y + h, [[0, '#1c2160'], [.6, '#3a3f9a'], [1, '#6d5fb8']]); g.fillRect(x, y, w, h);
  glow(g, x + w * .78, y + h * .2, 120, 'rgba(255,250,220,.55)'); g.fillStyle = '#fffbea'; g.beginPath(); g.arc(x + w * .78, y + h * .2, 26, 0, 6.29); g.fill();
  const r = rng(7);
  for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(255,255,255,${.4 + r() * .6})`; g.fillRect(x + (r() + .5) * w, y + (r() + .5) * h * .5, 3, 3); }
  g.fillStyle = '#26245a';                                          // uzak siluet
  for (let i = 0; i < 9; i++) { const bw = 40 + 30 * (r() + .5), bh = 80 + 120 * (r() + .5), bx0 = x + i * w / 8 - 20; g.fillRect(bx0, y + h - bh, bw, bh); }
  // karşı bina: sıcak pencerelerde küçük yumurta kafalar
  const by = y + h * .46; box(g, x + 10, by, w - 20, h, '#55306a', 4, 4);
  for (let k = 0; k < 3; k++) for (let j = 0; j < 2; j++) {
    const wx = x + 34 + k * (w - 68) / 3, wy = by + 30 + j * 120, ww = (w - 68) / 3 - 22, wh = 92;
    g.fillStyle = '#ffcf6e'; g.fillRect(wx, wy, ww, wh); glow(g, wx + ww / 2, wy + wh / 2, 80, 'rgba(255,190,90,.35)');
    if (insanlar > 0) {
      const hx = wx + ww / 2 + 8 * Math.sin(t * 4 + k * 2 + j), hy = wy + wh - 22 + 4 * Math.abs(Math.sin(t * 6 + k + j * 3));
      g.globalAlpha = insanlar; g.fillStyle = ['#c2453c', '#3f7fc9', '#e29a3a'][(k + j) % 3]; g.beginPath(); g.roundRect(hx - 16, hy + 2, 32, 30, 10); g.fill();
      g.fillStyle = '#fff'; g.strokeStyle = PLUM; g.lineWidth = 3; g.beginPath(); g.ellipse(hx, hy - 14, 18, 17, 0, 0, 6.29); g.fill(); g.stroke();
      g.strokeStyle = PLUM; g.lineWidth = 3; g.beginPath(); g.arc(hx, hy - 12, 7, .2, Math.PI - .2); g.stroke();   // gülen ağız
      g.lineWidth = 5; g.beginPath(); g.moveTo(hx + 12, hy + 8); g.lineTo(hx + 26, hy - 6 - 8 * Math.abs(Math.sin(t * 5 + k))); g.stroke();   // çalışan kol
      g.globalAlpha = 1;
    }
  }
  g.restore();
}
function ofis(g, t) {
  // duvar: soğuk mor-lacivert, eşkenar dörtgen desen
  g.fillStyle = vgrad(g, 0, FLOOR, [[0, '#2a2758'], [.55, '#3d3a7c'], [1, '#4c4590']]); g.fillRect(0, 0, 1080, FLOOR);
  g.save(); g.globalAlpha = .18; g.fillStyle = '#8f86d6';
  for (let y = 60; y < FLOOR - 120; y += 120) for (let x = (y / 120 % 2) * 60; x < 1080; x += 120) { g.beginPath(); g.moveTo(x, y - 16); g.lineTo(x + 10, y); g.lineTo(x, y + 16); g.lineTo(x - 10, y); g.closePath(); g.fill(); }
  g.restore();
  g.fillStyle = '#2b2350'; g.fillRect(0, FLOOR - 150, 1080, 150);   // lambri
  g.strokeStyle = PLUM; g.lineWidth = 5; g.beginPath(); g.moveTo(0, FLOOR - 150); g.lineTo(1080, FLOOR - 150); g.stroke();
  // zemin: sıcak kiremit, yıldız karolar
  g.fillStyle = vgrad(g, FLOOR, 1920, [[0, '#7a3d3c'], [1, '#4a2236']]); g.fillRect(0, FLOOR, 1080, 1920 - FLOOR);
  g.save(); g.globalAlpha = .5; g.fillStyle = '#a5504a';
  for (let j = 0; j < 5; j++) for (let i = -1; i < 7; i++) { const yy = FLOOR + 40 + j * j * 22 + j * 60, xx = 540 + (i * 180 - 540 + (j % 2) * 90) * (1 + j * .25), s = 14 + j * 7;
    g.beginPath(); for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, rr = k % 2 ? s * .45 : s; g.lineTo(xx + Math.cos(a) * rr * 1.6, yy + Math.sin(a) * rr * .6); } g.closePath(); g.fill(); }
  g.restore();
  // pencere (sağ üst)
  const insan = ease(seg(t, OF.pencere - .4, OF.pencere + .4));
  sehir(g, 640, 330, 380, 470, t, .25 + .75 * insan);
  g.strokeStyle = PLUM; g.lineWidth = 14; g.strokeRect(640, 330, 380, 470); g.lineWidth = 9; g.beginPath(); g.moveTo(830, 330); g.lineTo(830, 800); g.moveTo(640, 560); g.lineTo(1020, 560); g.stroke();
  box(g, 620, 795, 420, 26, '#8a5a8a', 6, 6);
  // ayna (sol): altın çerçeve, içinde soluk yansıma
  const ay = [190, 640];
  g.save(); g.beginPath(); g.ellipse(...ay, 112, 160, 0, 0, 6.29); g.fillStyle = vgrad(g, ay[1] - 160, ay[1] + 160, [[0, '#9fb4e6'], [1, '#5b68a8']]); g.fill(); g.clip();
  g.globalAlpha = .35 + .4 * ease(seg(t, OF.ayna - .3, OF.ayna + .3)); g.fillStyle = '#fff'; g.beginPath(); g.ellipse(ay[0] + 10, ay[1] + 30, 56, 52, 0, 0, 6.29); g.fill();
  g.fillStyle = LOOK.cloth; g.beginPath(); g.roundRect(ay[0] - 36, ay[1] + 82, 92, 120, 30); g.fill();
  g.globalAlpha = .5; g.strokeStyle = '#fff'; g.lineWidth = 10; g.beginPath(); g.moveTo(ay[0] - 60, ay[1] - 70); g.lineTo(ay[0] - 20, ay[1] - 120); g.stroke();
  g.restore();
  g.lineWidth = 22; g.strokeStyle = '#d6a64a'; g.beginPath(); g.ellipse(...ay, 120, 168, 0, 0, 6.29); g.stroke();
  g.lineWidth = 5; g.strokeStyle = PLUM; g.beginPath(); g.ellipse(...ay, 131, 179, 0, 0, 6.29); g.stroke(); g.beginPath(); g.ellipse(...ay, 109, 157, 0, 0, 6.29); g.stroke();
  // lamba: tezgâhın üstünde sarkan, sıcak
  const lx = 800, ly = 940 + 6 * Math.sin(t * 1.3);
  g.strokeStyle = PLUM; g.lineWidth = 5; g.beginPath(); g.moveTo(lx, 0); g.lineTo(lx, ly - 50); g.stroke();
  g.fillStyle = '#e8763a'; g.beginPath(); g.moveTo(lx - 22, ly - 52); g.lineTo(lx + 22, ly - 52); g.lineTo(lx + 78, ly + 4); g.lineTo(lx - 78, ly + 4); g.closePath(); g.fill(); g.lineWidth = 6; g.stroke();
  g.save(); g.globalCompositeOperation = 'lighter'; g.globalAlpha = .22 + .03 * Math.sin(t * 9);
  g.fillStyle = vgrad(g, ly, FLOOR, [[0, '#ffd27a'], [1, 'rgba(255,170,80,0)']]);
  g.beginPath(); g.moveTo(lx - 70, ly + 4); g.lineTo(lx + 70, ly + 4); g.lineTo(lx + 330, FLOOR + 60); g.lineTo(lx - 330, FLOOR + 60); g.closePath(); g.fill(); g.restore();
  glow(g, lx, ly + 10, 260, 'rgba(255,200,110,.55)'); g.fillStyle = '#fff6d0'; g.beginPath(); g.ellipse(lx, ly + 6, 38, 12, 0, 0, 6.29); g.fill();
}
// tezgâh ve takoz: karakterin önünde değil yanında (karakterden önce çizilir); yuvarlak delikli tahta, kare kırmızı takoz
function tezgah(g, t) {
  const x0 = 590, y0 = 1210;
  box(g, x0, y0, 440, 40, '#a8673e', 8, 6);
  for (const x of [x0 + 30, x0 + 380]) box(g, x, y0 + 40, 30, FLOOR - y0 - 40, '#7a4a2e', 4, 5);
  box(g, x0 + 150, y0 - 70, 250, 70, '#c98a4e', 10, 6);                // delikli tahta
  g.fillStyle = '#2a1a2c'; g.beginPath(); g.ellipse(x0 + 275, y0 - 38, 46, 20, 0, 0, 6.29); g.fill();
  const it = seg(t, ...OF.it), itme = it > 0 && it < 1 ? Math.max(0, Math.sin(it * Math.PI * 5)) : 0;
  const tx = TAKOZ[0] + 10 * itme, ty = TAKOZ[1] - 64, sars = itme * 3 * Math.sin(t * 60);
  g.save(); g.translate(tx + 30 + sars, ty + 26); g.rotate(-.05 + .04 * itme);
  g.fillStyle = '#d24a3e'; g.beginPath(); g.roundRect(-46, -46, 92, 92, 8); g.fill(); g.fillStyle = '#ef7a62'; g.beginPath(); g.roundRect(-46, -46, 92, 30, [8, 8, 0, 0]); g.fill();
  g.strokeStyle = PLUM; g.lineWidth = 6; g.beginPath(); g.roundRect(-46, -46, 92, 92, 8); g.stroke();
  g.restore();
  if (itme > .6) { g.strokeStyle = PLUM; g.lineWidth = 5; g.lineCap = 'round'; for (const a of [-.5, 0, .5]) { g.beginPath(); g.moveTo(tx + 100 + 10 * Math.cos(a), ty + 20 + 30 * Math.sin(a)); g.lineTo(tx + 124 + 14 * Math.cos(a), ty + 20 + 40 * Math.sin(a)); g.stroke(); } }
}

// ---------------- açık hava ortakları ----------------
function gok(g, stops, sun, sunR, sunCol) {
  g.fillStyle = vgrad(g, 0, FLOOR, stops); g.fillRect(0, 0, 1080, FLOOR + 10);
  if (sun) { glow(g, sun[0], sun[1], sunR * 5, sunCol, .8); g.fillStyle = '#fff3c4'; g.beginPath(); g.arc(sun[0], sun[1], sunR, 0, 6.29); g.fill(); }
}
function tepeler(g, katlar) {                                        // [y, genlik, renk, faz]
  for (const [y, a, col, f] of katlar) {
    g.fillStyle = col; g.beginPath(); g.moveTo(0, FLOOR + 10);
    for (let x = 0; x <= 1080; x += 20) g.lineTo(x, y - a * (.6 * Math.sin(x / 210 + f) + .4 * Math.sin(x / 97 + 2 * f)));
    g.lineTo(1080, FLOOR + 10); g.closePath(); g.fill(); g.strokeStyle = PLUM; g.lineWidth = 4; g.stroke();
  }
}
function bulut(g, x, y, k, col = '#f6d6e6') {
  g.fillStyle = col; g.strokeStyle = PLUM; g.lineWidth = 4; g.beginPath();
  for (const [dx, dy, r] of [[0, 0, 40], [44, -18, 48], [92, 0, 38], [46, 14, 40]]) g.moveTo(x + dx * k + r * k, y + dy * k), g.arc(x + dx * k, y + dy * k, r * k, 0, 6.29);
  g.fill();
}
function cimen(g, top, bot) {
  g.fillStyle = vgrad(g, FLOOR, 1920, [[0, top], [1, bot]]); g.fillRect(0, FLOOR, 1080, 1920 - FLOOR);
  g.strokeStyle = PLUM; g.lineWidth = 5; g.beginPath(); g.moveTo(0, FLOOR); g.lineTo(1080, FLOOR); g.stroke();
  const r = rng(3); g.strokeStyle = shade(top, .7); g.lineWidth = 4; g.lineCap = 'round';
  for (let k = 0; k < 60; k++) { const x = (r() + .5) * 1080, y = FLOOR + 30 + (r() + .5) * 440; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 6, y - 16); g.moveTo(x, y); g.lineTo(x + 6, y - 14); g.stroke(); }
}
function kurek(g, h, aci, s = 1) {                                     // bahçe küreği: elde ya da toprakta
  g.save(); g.translate(...h); g.rotate(aci); g.scale(s, s);
  g.fillStyle = '#9a6a3a'; g.strokeStyle = PLUM; g.lineWidth = 6; g.beginPath(); g.roundRect(-9, -40, 18, 62, 7); g.fill(); g.stroke();
  g.fillStyle = '#b8bcc8'; g.beginPath(); g.moveTo(-24, 20); g.lineTo(24, 20); g.quadraticCurveTo(22, 70, 0, 96); g.quadraticCurveTo(-22, 70, -24, 20); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = '#e6e8ef'; g.beginPath(); g.moveTo(-10, 30); g.lineTo(-4, 30); g.lineTo(-4, 70); g.closePath(); g.fill();
  g.restore();
}
function cicek(g, x, y, k, col, t) {                                   // k: 0..1 büyüme (biraz taşar)
  if (k <= 0) return; const h = 120 * k, sw = Math.sin(t * 2 + x) * 4 * k;
  g.strokeStyle = '#2f6a3a'; g.lineWidth = 9; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x - 10, y - h * .5, x + sw, y - h); g.stroke();
  g.fillStyle = '#4f9a4a'; g.strokeStyle = PLUM; g.lineWidth = 4; g.beginPath(); g.ellipse(x + 14, y - h * .4, 18 * k, 8 * k, -.5, 0, 6.29); g.fill(); g.stroke();
  const r = 30 * Math.min(1.15, k * 1.15) * (k > .9 ? 1 - (k - .9) * .5 : 1);
  g.fillStyle = col; for (let j = 0; j < 5; j++) { const a = j * 1.2566 + t * .3; g.beginPath(); g.ellipse(x + sw + Math.cos(a) * r * .7, y - h + Math.sin(a) * r * .7, r * .55, r * .4, a, 0, 6.29); g.fill(); g.stroke(); }
  g.fillStyle = '#ffd35a'; g.beginPath(); g.arc(x + sw, y - h, r * .34, 0, 6.29); g.fill(); g.stroke();
}
const KUREK = [640, 1278];                                              // toprakta duran kürek (saksı kenarı)
const SAKSI = [560, 1290, 470, 140];                                    // yükseltilmiş bahçe yatağı x, y, w, h
const CICEK = [[690, '#e2554a', 0], [760, '#6fb6ff', .35], [830, '#ffb84d', .7], [900, '#e77ac8', 1.05], [620, '#ffffff', 1.4]];

// ---------------- bahçe (grup 2): akşamüstü ----------------
const BA = { yuru: [T[2] - .3, C[2][0] + .8], fark: C[2][0] + .5, al: [C[2][1] + .7, C[2][1] + 1.4], kaz: [C[2][2] - .1, E[2] + 1.6], cicek0: C[2][3] + .1 };
const bax = t => lerp(-160, 470, ease(seg(t, ...BA.yuru)));
function bahcePoz(t) {
  const x = bax(t), v = (bax(t + .05) - bax(t - .05)) / .1;
  const fark = ease(seg(t, BA.fark - .2, BA.fark + .4)), al = ease(seg(t, ...BA.al)), kaz = seg(t, ...BA.kaz), kazar = kaz > 0 && kaz < 1 ? 1 : 0;
  // akıcı kazma: el saksının üstünde yumuşak elipsler çizer, çiçekten çiçeğe kayar
  const ph = (t - BA.kaz[0]) * 2 * Math.PI * .9, cx = lerp(690, 880, .5 + .5 * Math.sin((t - BA.kaz[0]) * .7 - 1.4));
  const hx = lerp(lerp(KUREK[0] - 10, x + 120, ease(seg(t, BA.al[1], BA.al[1] + .5))), cx + 40 * Math.cos(ph), ease(seg(t, BA.kaz[0], BA.kaz[0] + .6)));
  const hy = lerp(lerp(KUREK[1] - 70, 1180, ease(seg(t, BA.al[1], BA.al[1] + .5))), 1240 + 34 * Math.sin(ph), ease(seg(t, BA.kaz[0], BA.kaz[0] + .6)));
  const nes = Math.max(0, Math.sin(ph * 2)) * seg(t, BA.cicek0, BA.cicek0 + .5);
  const P = { ...DEFAULT, ...BOY, x, y: FLOOR, yereBas: 1, nefes: .6, nefesHiz: .26,
    govde: 4 + 12 * fark * (1 - al) + 10 * al * (1 - ease(seg(t, BA.al[1], BA.al[1] + .6))) + 8 * kazar * (.6 + .4 * Math.sin(ph)) - 3 * nes,
    boyun: 8 * fark * (1 - al), bas: 6 * fark - 4 * nes,
    yuzYon: .55, bakisX: .5, bakisY: lerp(.1, .7, fark) * (1 - .6 * kazar),
    kolSagIK: Math.max(al, ease(seg(t, BA.al[0] - .4, BA.al[0]))), kolSagHX: hx, kolSagHY: hy, kolSagBukum: 1,
    kolSolOmuz: 14 + 30 * nes, kolSolDirsek: -8 - 40 * nes,
    kir: ease(seg(t, BA.kaz[0] + 1, BA.kaz[1])),
    ...duygular(t), d_dusunceli: 0 };
  return yuru(P, (x + 160) / 120, cl(Math.abs(v) / 260), 1);
}
function bahce(g, t) {
  gok(g, [[0, '#3b3f9a'], [.55, '#c8708e'], [1, '#f4b57a']], [880, FLOOR - 250], 70, 'rgba(255,190,120,.5)');
  bulut(g, 120, 420, 1.1, '#f0b5c8'); bulut(g, 640, 300, .8, '#e9a6c2');
  tepeler(g, [[FLOOR - 200, 60, '#5a5aa8', 0], [FLOOR - 110, 50, '#3f7f86', 2], [FLOOR - 40, 30, '#3f8a5e', 4]]);
  cimen(g, '#4f8a4a', '#2c5136');
  const [sx, sy, sw, sh] = SAKSI;                                         // yükseltilmiş bahçe yatağı
  box(g, sx, sy, sw, sh, '#a8673e', 10, 6); g.fillStyle = '#5a3a2a'; g.beginPath(); g.roundRect(sx + 14, sy + 10, sw - 28, 34, 8); g.fill();
  for (let x = sx + 50; x < sx + sw; x += 90) { g.strokeStyle = shade('#a8673e', .7); g.lineWidth = 4; g.beginPath(); g.moveTo(x, sy + 54); g.lineTo(x, sy + sh - 10); g.stroke(); }
  CICEK.forEach(([x, col, d], i) => { const k = seg(t, BA.cicek0 + d * 1.6, BA.cicek0 + d * 1.6 + .5); cicek(g, x, sy + 14, k < 1 ? ease(k) * 1.08 : 1, col, t);
    if (k > 0 && k < 1) for (let j = 0; j < 6; j++) { const a = j * 1.05, rr = 40 + 60 * k; g.fillStyle = '#fff3b0'; g.globalAlpha = 1 - k; g.beginPath(); g.arc(x + Math.cos(a) * rr, sy - 100 + Math.sin(a) * rr, 7, 0, 6.29); g.fill(); g.globalAlpha = 1; } });
  // fide: kürek alınınca toprağa
  const fx = 700;
  g.strokeStyle = '#2f6a3a'; g.lineWidth = 7; g.beginPath(); g.moveTo(fx - 40, sy + 12); g.lineTo(fx - 40, sy - 30); g.stroke();
  g.fillStyle = '#5fae4f'; g.strokeStyle = PLUM; g.lineWidth = 4; for (const sg of [-1, 1]) { g.beginPath(); g.ellipse(fx - 40 + sg * 16, sy - 34, 18, 9, sg * .5, 0, 6.29); g.fill(); g.stroke(); }
  if (t < BA.al[0] + .35) {                                               // fark edilmeden önce parıldar
    kurek(g, KUREK, -.35);
    const p = ease(seg(t, BA.fark - .3, BA.fark + .3)) * (.6 + .4 * Math.sin(t * 8)); glow(g, KUREK[0], KUREK[1] - 10, 120, 'rgba(255,240,170,.6)', p);
  }
}

// ---------------- tepe (grup 3): durur, nefes, aydınlanma, ufka bakar ----------------
const TE = { dur: C[3][0] - .1, nefes: [C[3][0] + .2, C[3][0] + 1.6], isik: C[3][0] + .9, bak: C[3][2] - .2, yol: [C[3][2] - .2, C[3][2] + 2.2] };
function tepePoz(t) {
  const n = seg(t, ...TE.nefes), nefes = Math.sin(n * Math.PI), bak = ease(seg(t, TE.bak, TE.bak + .8)), dur = ease(seg(t, TE.dur - .3, TE.dur + .4));
  const ph = (t - T[3]) * 2 * Math.PI * .9 * (1 - dur);
  return { ...DEFAULT, ...BOY, x: 380, y: FLOOR, yereBas: 1, nefes: .5, nefesHiz: .22,
    govde: 6 * (1 - dur) - 5 * nefes - 3 * bak, boyun: -6 * bak, bas: -10 * bak - 4 * nefes,
    kolSolOmuz: 14 + 18 * nefes, kolSagOmuz: -14 - 18 * nefes - 40 * (1 - dur), kolSagDirsek: 8 + 50 * (1 - dur) + 20 * Math.sin(ph) * (1 - dur),
    yuzYon: .5 + .2 * bak, bakisX: .6, bakisY: lerp(.2, -.75, bak), goz: 1 - .9 * nefes * (1 - bak),
    d_dusunceli: an([[T[3], 0], [C[3][1], .6], [TE.bak, .3]], t) * 0, ...duygular(t), d_dusunceli: an([[T[3] - .3, 0], [C[3][0] + 1.2, 0], [C[3][1], .5], [TE.bak, 0]], t) };
}
function tepe(g, t) {
  gok(g, [[0, '#2f3a8f'], [.5, '#d77a7a'], [1, '#ffcf7a']], [860, FLOOR - 330], 80, 'rgba(255,200,120,.55)');
  bulut(g, 80, 360, 1, '#f3b9c2'); bulut(g, 700, 520, .7, '#f6c6b2');
  tepeler(g, [[FLOOR - 260, 40, '#6a5fb0', 1], [FLOOR - 160, 60, '#4a7f9a', 3], [FLOOR - 60, 34, '#4a8f5e', 5]]);
  cimen(g, '#5a9450', '#2c5136');
  // ufka uzanan yol: ayağının dibinden güneşe doğru kıvrılarak çizilir
  const k = ease(seg(t, ...TE.yol)); if (k > 0) {
    const pts = []; for (let i = 0; i <= 40; i++) { const u = i / 40; pts.push([lerp(470, 860, u) + 90 * Math.sin(u * 5) * (1 - u), lerp(FLOOR + 200, FLOOR - 190, Math.pow(u, .7)), lerp(170, 14, u)]); }
    const n = Math.max(2, Math.round(pts.length * k));
    g.fillStyle = '#f2d08a'; g.strokeStyle = PLUM; g.lineWidth = 4; g.beginPath();
    for (let i = 0; i < n; i++) g.lineTo(pts[i][0] - pts[i][2] / 2, pts[i][1]);
    for (let i = n - 1; i >= 0; i--) g.lineTo(pts[i][0] + pts[i][2] / 2, pts[i][1]);
    g.closePath(); g.fill(); g.stroke();
    glow(g, pts[n - 1][0], pts[n - 1][1], 90, 'rgba(255,240,190,.6)', k < 1 ? 1 : .4);
  }
}
function aydinlanma(g, J, t) {                                         // başın çevresinde yumuşak ışık halkası
  const a = ease(seg(t, TE.isik - .2, TE.isik + .6)) * (1 - .6 * ease(seg(t, TE.isik + 1.5, TE.isik + 3)));
  if (a <= 0) return; const [x, y] = J.basMerkez;
  glow(g, x, y, 300, 'rgba(255,236,170,.75)', a);
  g.save(); g.strokeStyle = '#fff1b8'; g.lineWidth = 6; g.lineCap = 'round'; g.globalAlpha = a;
  for (let i = 0; i < 10; i++) { const an_ = i * .628 + t * .4, r0 = 170 + 10 * Math.sin(t * 3 + i), r1 = r0 + 40; g.beginPath(); g.moveTo(x + Math.cos(an_) * r0, y + Math.sin(an_) * r0); g.lineTo(x + Math.cos(an_) * r1, y + Math.sin(an_) * r1); g.stroke(); }
  g.restore();
}

// ---------------- yol (grup 4): gün doğumu, ışıyan taşlar ----------------
const YO = { dik: [T[4] - .2, T[4] + .5], dus: [C[4][1], C[4][1] + .6], gul: C[4][2], yuru: [C[4][3] - .2, DUR - .6] };
const yox = t => lerp(250, 300, ease(seg(t, C[4][1] + .3, C[4][2]))) + (t > YO.yuru[0] ? (t - YO.yuru[0]) * 112 * ease(seg(t, YO.yuru[0], YO.yuru[0] + .6)) : 0);
function yolPoz(t) {
  const x = yox(t), v = (yox(t + .05) - yox(t - .05)) / .1, dus = ease(seg(t, ...YO.dus)) * (1 - ease(seg(t, YO.gul - .4, YO.gul + .3)));
  const dik = ease(seg(t, ...YO.dik)), kar = ease(seg(t, YO.gul, YO.gul + .6));
  const P = { ...DEFAULT, ...BOY, x, y: FLOOR, yereBas: 1, nefes: .55, nefesHiz: .25,
    govde: 6 * (1 - dik) - 3 * dik + 10 * dus - 2 * kar, boyun: 14 * dus, bas: 8 * dus - 5 * kar,
    kolSolOmuz: 14 - 6 * dus, kolSagOmuz: -14 + 6 * dus, kolSolDirsek: -8 + 4 * dus, kolSagDirsek: 8 - 4 * dus,
    yuzYon: .55, bakisX: .6, bakisY: .5 * dus - .2 * kar,
    ...duygular(t) };
  return yuru(P, (x - 250) / 130, cl(Math.abs(v) / 200) * (1 - .4 * dus), 1);
}
function yol(g, t) {
  const sun = [860, FLOOR - 160 - 260 * ease(seg(t, T[4], DUR))];
  gok(g, [[0, '#4a64c0'], [.55, '#e99aa8'], [1, '#ffd89a']], sun, 74, 'rgba(255,215,150,.6)');
  bulut(g, 160, 380, 1, '#fbd2d8'); bulut(g, 620, 560, .8, '#ffe0c8');
  tepeler(g, [[FLOOR - 230, 46, '#7a74c4', 2], [FLOOR - 130, 50, '#5a9aa6', 4], [FLOOR - 50, 30, '#5aa06a', 6]]);
  cimen(g, '#63a058', '#305a3a');
  const gri = ease(seg(t, ...YO.dus)) * (1 - ease(seg(t, YO.gul - .4, YO.gul + .3)));
  // taş yol: zemin boyunca, adamın önünde birer birer ışır
  const x = yox(t);
  for (let i = 0; i < 12; i++) {
    const tx = 40 + i * 92, ty = FLOOR + 40 + (i % 2) * 8, on = t > YO.gul ? ease(seg(x + 260 * ease(seg(t, YO.gul, YO.yuru[0])), tx - 120, tx)) : 0;
    g.fillStyle = on > 0 ? `rgb(${lerp(200, 255, on)},${lerp(190, 228, on)},${lerp(170, 140, on)})` : '#c8bea8'; g.strokeStyle = PLUM; g.lineWidth = 4;
    g.beginPath(); g.ellipse(tx, ty, 40, 15, 0, 0, 6.29); g.fill(); g.stroke();
    if (on > 0) glow(g, tx, ty, 70, 'rgba(255,225,140,.45)', on);
  }
  return gri;
}

// ---------------- altyazı: tek tek kelime, beyaz, kalın mor kontur, ekranın ~%80'i ----------------
const KEY = new Set(S.KEY);
function altyazi(g, t) {
  const W = S.KELIME; let i = -1;
  for (let k = 0; k < W.length; k++) if (W[k][0] - .05 <= t) i = k;
  if (i < 0) return; const [a, b, w, gr] = W[i]; const next = W[i + 1];
  const bitis = next && next[3] === gr ? next[0] : b + .6; if (t > bitis) return;
  const kelime = w.replace(/\*/g, ''), key = KEY.has(kelime.replace(/[,.;:!?]/g, '').toLocaleLowerCase('tr'));
  const k = ease(seg(t, a - .05, a + .08)), sc = .85 + .15 * k;
  g.save(); g.translate(540, 1610); g.scale(sc, sc); g.globalAlpha = k * (1 - seg(t, bitis - .08, bitis));
  g.font = '900 84px Nunito'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  g.shadowColor = 'rgba(20,10,30,.55)'; g.shadowBlur = 18; g.shadowOffsetY = 6;
  g.strokeStyle = PLUM; g.lineWidth = 16; g.strokeText(kelime, 0, 0); g.shadowColor = 'transparent';
  g.fillStyle = key ? '#8fd3ff' : '#ffffff'; g.fillText(kelime, 0, 0);
  g.restore();
}

// ---------------- kare ----------------
const KATMAN = [];
function katman(i) { if (!KATMAN[i]) { const c = document.createElement('canvas'); c.width = 1080; c.height = 1920; KATMAN[i] = c; } const k = KATMAN[i].getContext('2d'); k.setTransform(1, 0, 0, 1, 0, 0); k.clearRect(0, 0, 1080, 1920); return k; }
function kahraman(g, poz, now, t, lit, rim) {
  const p = takip(s => duyguyuIsle(poz(s)), t), n = poz(t);
  for (const k of ['kolSagHX', 'kolSagHY', 'kolSolHX', 'kolSolHY']) p[k] = n[k];
  return drawYumurta(g, p, { t, look: { ...LOOK, rim }, lit });
}
const SAHNE = [
  { a: 0, b: T[2], kam: [0, T[2]], ciz(g, t) { ofis(g, t); tezgah(g, t); kahraman(g, s => ofisPoz(Math.max(0, s)), null, t, 1, 'rgba(255,190,110,1)'); } },
  { a: T[2], b: T[3], kam: [T[2], T[3]], ciz(g, t) { bahce(g, t); const J = kahraman(g, s => bahcePoz(Math.max(T[2] - 1, s)), null, t, 1, 'rgba(255,170,120,1)');
      if (t >= BA.al[0] + .35) kurek(g, J.elSag, (J.kolSagAltAci + 180) * Math.PI / 180, 1); } },
  { a: T[3], b: T[4], kam: [T[3], T[4]], ciz(g, t) { tepe(g, t); const J = kahraman(g, s => tepePoz(Math.max(T[3] - 1, s)), null, t, 1, 'rgba(255,200,130,1)');
      kurek(g, J.elSag, (J.kolSagAltAci + 180) * Math.PI / 180, 1); aydinlanma(g, J, t); } },
  { a: T[4], b: DUR + 1, kam: [T[4], DUR], ciz(g, t) { const gri = yol(g, t); kahraman(g, s => yolPoz(Math.max(T[4] - 1, s)), null, t, 1, 'rgba(255,210,150,1)');
      if (gri > 0) { g.save(); g.globalCompositeOperation = 'saturation'; g.globalAlpha = .75 * gri; g.fillStyle = '#808080'; g.fillRect(0, 0, 1080, 1920); g.restore();
        g.fillStyle = `rgba(40,40,80,${.25 * gri})`; g.fillRect(0, 0, 1080, 1920); } } },
];
function sahneCiz(g, sc, t) {
  const kam = 1 + .04 * seg(t, ...sc.kam);                               // kamera hiç durmaz: yavaş itme
  g.save(); g.translate(540, 1050); g.scale(kam, kam); g.translate(-540, -1050); sc.ciz(g, t); g.restore();
}
export async function frame(g, t) {
  const i = SAHNE.findIndex(s => t >= s.a && t < s.b), sc = SAHNE[Math.max(0, i)], X = .6;
  if (i > 0 && t < sc.a + X) {                                           // sahne geçişi: yumuşak karışım
    const a = katman(0), b = katman(1); sahneCiz(a, SAHNE[i - 1], t); sahneCiz(b, sc, t);
    g.drawImage(a.canvas, 0, 0); g.save(); g.globalAlpha = ease((t - sc.a) / X); g.drawImage(b.canvas, 0, 0); g.restore();
  } else sahneCiz(g, sc, t);
  altyazi(g, t);
  if (t < .4) { g.fillStyle = `rgba(20,14,40,${1 - t / .4})`; g.fillRect(0, 0, 1080, 1920); }
  if (t > DUR - 1.2) { g.fillStyle = `rgba(20,14,40,${ease(seg(t, DUR - 1.2, DUR - .1))})`; g.fillRect(0, 0, 1080, 1920); }
}
